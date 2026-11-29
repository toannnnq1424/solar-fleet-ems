"""Inventory refresh contracts: offline VM and isolated Playwright coverage.

Actual inventory, lifecycle, receipt and catalogue modules run in Node's VM.
Two Chromium cases also exercise the real app and in-memory API fixture with
fresh test sessions, local-only snapshots and no customer browser or runtime.
"""

import json
import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect

from solar_fleet.integration import DeviceReport

ROOT = Path(__file__).resolve().parents[1]

HARNESS = r"""
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const fixture = JSON.parse(process.argv[1]);
class TestEvent { constructor(type, options = {}) { this.type = type; Object.assign(this, options); } }
class Events {
  listeners = new Map();
  addEventListener(type, callback) {
    if (!this.listeners.has(type)) this.listeners.set(type, new Set()); this.listeners.get(type).add(callback);
  }
  removeEventListener(type, callback) { this.listeners.get(type)?.delete(callback); }
  dispatchEvent(event) { for (const callback of [...(this.listeners.get(event.type) || [])]) callback(event); }
}
const connect = node => { node.connectedCallback?.(); node.children.forEach(connect); };
const disconnect = node => { node.disconnectedCallback?.(); node.children.forEach(disconnect); };
class Element extends Events {
  constructor(tag = 'div', text = '', cls = '') {
    super(); this.tagName = tag.toUpperCase(); this.ownText = text; this.className = cls;
    this.children = []; this.attributes = new Map(); this.dataset = {}; this.value = '';
    this.classList = {add: name => { this.className += ' ' + name; }};
  }
  get textContent() { return this.ownText + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this.ownText = value; }
  get isConnected() { return this === document.body || !!this.parentElement?.isConnected; }
  append(...nodes) {
    for (const node of nodes.filter(Boolean)) {
      this.children.push(node); node.parentElement = this; if (this.isConnected) connect(node);
    }
  }
  prepend(...nodes) { nodes.forEach(node => { node.parentElement = this; }); this.children.unshift(...nodes); }
  replaceChildren(...nodes) {
    this.children.forEach(node => { if (node.isConnected) disconnect(node); node.parentElement = null; });
    this.children = []; this.append(...nodes);
  }
  replaceWith(next) {
    const parent = this.parentElement, index = parent.children.indexOf(this);
    if (this.isConnected) disconnect(this); this.parentElement = null;
    parent.children[index] = next; next.parentElement = parent; if (parent.isConnected) connect(next);
  }
  contains(node) { return this === node || this.children.some(child => child.contains(node)); }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  toggleAttribute(name, on) { if (on) this.setAttribute(name, ''); else this.attributes.delete(name); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  matches(selector) { return selector.split(',').some(s => {
    s = s.trim();
    if (s.startsWith('.')) return this.className.split(' ').includes(s.slice(1));
    if (s.startsWith('[')) return this.attributes.has(s.slice(1,-1));
    return s.toUpperCase() === this.tagName;
  }); }
  querySelectorAll(selector) {
    if (selector === 'tbody tr') return this.querySelectorAll('tbody').flatMap(body => body.querySelectorAll('tr'));
    return this.children.flatMap(child => [...(child.matches(selector) ? [child] : []), ...child.querySelectorAll(selector)]);
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  focus() { document.activeElement = this; }
  get options() { return this.children; }
}
const document = new Events(); document.body = new Element('body'); document.hidden = false;
document.documentElement = document.body; document.activeElement = document.body;
document.querySelector = selector => document.body.querySelector(selector);
const definitions = new Map(), timers = new Map(), intervals = new Map(); let timerId = 0;
document.createElement = tag => {
  const node = definitions.has(tag) ? new (definitions.get(tag))() : new Element(tag);
  node.tagName = tag.toUpperCase(); return node;
};
const deferred = () => { let resolve, reject; const promise = new Promise((a,b) => {resolve=a;reject=b;}); return {promise,resolve,reject}; };
const flush = async () => { for (let i=0;i<20;++i) await Promise.resolve(); };
const runTimers = async delay => {
  for (const [id,timer] of [...timers].filter(([,timer]) => timer.delay === delay)) {timers.delete(id);timer.callback();}
  await flush();
};
const ui = {btn: (text, action, cls='') => {const node = new Element('button', text, cls);node.onclick=action;return node;}};
let clock = Date.parse(fixture.received_at);
class TestDate extends Date { static now() { return clock; } }
const sandbox = {assert, fixture, document, ui, Element, HTMLElement: Element, Event: TestEvent,
  CustomEvent: TestEvent, Date: TestDate, window: new Events(), deferred, flush, runTimers, timers,
  matchMedia: () => Object.assign(new Events(), {matches:false}), queueMicrotask,
  l: (vi,en) => en, URL, location: {href:'http://invalid.test/',protocol:'http:'},
  sessionStorage: {getItem: () => '', setItem() {}}, expandedPanel: () => null,
  setTimeout: (callback,delay) => {timers.set(++timerId,{callback,delay});return timerId;},
  clearTimeout: id => timers.delete(id),
  setInterval: callback => {intervals.set(++timerId,callback);return timerId;},
  clearInterval: id => intervals.delete(id),
  customElements: {get: name => definitions.get(name), define: (name,ctor) => definitions.set(name,ctor)},
  Option: class extends Element {constructor(text,value) {super('option',text);this.value=value;}},
  advanceTime: ms => {clock+=ms;for(const callback of [...intervals.values()])callback();},
  createLiveFeed: callbacks => {sandbox.feed=callbacks;return {start() {},stop() {}};},
};
const context = vm.createContext(sandbox);
const read = name => fs.readFileSync(path.join(process.cwd(),'src/solar_fleet/static',name),'utf8');
async function moduleWithMocks(name, exports) {
  const module = new vm.SourceTextModule(read(name), {context});
  await module.link(() => new vm.SyntheticModule(Object.keys(exports), function() {
    for (const [key,value] of Object.entries(exports)) this.setExport(key,value);
  }, {context}));
  await module.evaluate(); return module.namespace;
}
async function setupInventory() {
  ui.e = (tag,text='',cls='') => {
    const node=document.createElement(tag);node.className=cls;
    if(text instanceof Element)node.append(text);else node.textContent=String(text);return node;
  };
  ui.div=(cls,...children)=>{const node=ui.e('div','',cls);node.append(...children.filter(Boolean));return node;};
  ui.p=(text,cls='')=>ui.e('p',text,cls); ui.badge=(text,cls='')=>ui.e('span',text,'badge '+cls);
  ui.card=(title,...children)=>ui.div('card',ui.e('h2',title),...children);
  ui.field=(title,control)=>ui.div('field',ui.e('span',title),control);
  ui.select=(options,value)=>{const node=ui.e('select');node.value=value;
    node.append(...options.map(([id,label])=>new sandbox.Option(label,id)));return node;};
  ui.table=(headers,rows)=>{
    const body=ui.e('tbody');
    for(const values of rows) {
      const row=ui.e('tr','','fixture-row');
      row.append(...values.map(value=>value instanceof Element?value:ui.e('span',value??'')));
      body.append(row);
    }
    return ui.div('table-scroll',body);
  };
  ui.state={epoch:1,page:'devices',section:'main',tab:'',deviceTab:'inventory',site:'SIM-SITE',
    me:{user:{id:'SIM-USER',role:'viewer',site_ids:['SIM-SITE']}},fleet:{sites:[{id:'SIM-SITE',name:'Synthetic plant'}]}};
  const forbidden=()=>{throw new Error('Unexpected workflow action');};
  const dialog=new Element('dialog','','fixture-dialog');dialog.hidden=true;sandbox.dialog=dialog;
  Object.assign(ui,{render:forbidden,go:forbidden,deviceDetail:forbidden,
    showDialog:(title,...children)=>{dialog.replaceChildren(...children);dialog.hidden=false;dialog.querySelector('button')?.focus();},
    closeDialog:()=>{dialog.replaceChildren();dialog.hidden=true;}});
  sandbox.text=node=>node.hidden?'':[node.ownText,...node.children.map(sandbox.text)].join(' ');
  sandbox.snapshot=(power,extras={})=>({devices:[{
    id:'SIM-INV',site_id:'SIM-SITE',integration_id:'SIM-INTEGRATION',vendor_id:'SIM-001',
    type:'INVERTER',vendor:'SIMULATOR',name:'SIM inverter',serial:'SIM-001',model:null,
    power_kw:null,online:null,status:'UNKNOWN',vendor_report:{ac_kw:power},vendor_receipt:{...fixture},
  }],summary:{total_devices:1,online_count:0,unknown_connectivity_count:1,commissioned_count:0},...extras});
  const shared={l:sandbox.l,t:value=>value,date:value=>value,number:value=>String(value),language:'en',
    icon:()=>new Element('svg'),powerQuantity:value=>typeof value==='number'?value+' kW':'—'};
  const identity=await moduleWithMocks('reported-identity.js',{...shared,readingDetails:forbidden});
  const labels=await moduleWithMocks('equipment-labels.js',{...shared,...identity});
  const freshness=await moduleWithMocks('vendor-freshness.js',{});
  const accountState=await moduleWithMocks('account-connection-state.js',{...shared,...freshness});
  const report=await moduleWithMocks('device-report.js',{...shared,...labels,...freshness,...accountState,
    metricTiles:forbidden,equipmentIllustration:forbidden,powerDial:forbidden,
    readingDetails:forbidden,comparisonEntry:forbidden,relatedBatteries:forbidden});
  const vendorLive=await moduleWithMocks('vendor-live-panel.js',{...shared,stationDayBounds:forbidden});
  const refresh=await moduleWithMocks('topology-view.js',{...shared,...labels,...report,...identity,...vendorLive,...accountState,
    equipmentIllustration:forbidden});
  const wide=await moduleWithMocks('wide-table.js',shared);
  const directory=await moduleWithMocks('directory-status.js',{...shared,...freshness});
  sandbox.directory=directory;
  const sort=await moduleWithMocks('fleet-plant-directory.js',{...shared,...directory,...freshness,...accountState,
    ...refresh,...wide,...vendorLive,reportCalendarDay:forbidden,plantMedia:forbidden,stationDayBounds:forbidden,
    inverterSource:forbidden,reportedSummary:forbidden,singleInverterDay:forbidden});
  const inventory=await moduleWithMocks('device-workspace.js',{...shared,...labels,...report,...identity,...refresh,...wide,...directory,
    ...sort,...freshness,...accountState,renderModelLibrary:forbidden,configurationInspection:forbidden,
    networkWorkspace:forbidden,vendorDocumentation:forbidden,renderEquipmentFirmwareMatrix:forbidden});
  sandbox.calls=[];sandbox.requests=[];
  ui.api=(endpoint,body)=>{
    assert.equal(body,undefined,'Only local GET snapshots are allowed');sandbox.calls.push(endpoint);
    if(sandbox.calls.length===1)return Promise.resolve(sandbox.initial||sandbox.snapshot(52.42));
    const response=deferred();sandbox.requests.push(response);return response.promise;
  };
  sandbox.mount=async(view='table')=>{
    ui.state.deviceInventory={site:ui.state.site,user:ui.state.me.user.id,viewMode:view};
    const root=await inventory.renderDevicesMainWorkspace(ui);document.body.replaceChildren(root,dialog);return root;
  };
  sandbox.emit=(packet={type:'changes',changes:[{site_id:'SIM-SITE',topic:'telemetry'}]})=>
    document.dispatchEvent(new TestEvent('solar-readings-ready',{detail:packet}));
  sandbox.deliver=async value=>{sandbox.requests.at(-1).resolve(value);await flush();};
  sandbox.setupShell=()=>{
    sandbox.state=ui.state;sandbox.render=forbidden;sandbox.api=forbidden;
    const source=read('workspace.js');
    vm.runInContext(source.slice(source.indexOf('let livePending ='),source.indexOf('async function go(')),context);
  };
}
"""


@pytest.fixture
def run_inventory_js():
    node = shutil.which("node")
    assert node, "Node is required for offline inventory tests"

    def run(script):
        now = datetime.now(UTC)
        receipt = {"received_at": now.isoformat(), "receipt_valid_until": (now + timedelta(seconds=300)).isoformat(),
                   "receipt_expired": False}
        program = HARNESS + "\n(async () => {await setupInventory();\n"
        program += "await vm.runInContext(" + json.dumps("(async () => {" + script + "})()") + ",context);"
        program += "\n})().catch(error=>{console.error(error);process.exitCode=1;});"
        result = subprocess.run(
            [node, "--experimental-vm-modules", "--no-warnings", "-e", program, json.dumps(receipt)],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    return run


def test_inventory_adapts_to_mobile_and_keeps_plant_identity_in_both_views(browser_page):
    page, origin = browser_page
    page.set_viewport_size({"width": 390, "height": 900})
    login(page, origin, "ui-admin")
    page.goto(origin + "/#devices/main")
    root = page.locator(".device-inventory-live-owner")
    results = root.locator(".equipment-inventory-results")
    expect(results.locator(".equipment-inventory-card")).to_have_count(3)
    search = page.get_by_role("textbox", name="Find equipment")
    search.fill("SIMULATOR plant 2")
    expect(results.locator(".equipment-inventory-plant")).to_have_text("SIMULATOR plant 2")
    root.get_by_role("button", name="Table", exact=True).click()
    expect(results.locator("tbody tr")).to_have_count(1)
    expect(results.locator(".equipment-inventory-identity")).to_contain_text("SIMULATOR plant 2")
    page.set_viewport_size({"width": 1440, "height": 900})
    expect(root.get_by_role("button", name="Table", exact=True)).to_have_attribute("aria-pressed", "true")
    expect(search).to_have_value("SIMULATOR plant 2")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


@pytest.mark.parametrize("view", ["table", "card"])
@pytest.mark.parametrize("focus", ["search", "type", "vendor"])
def test_focused_inventory_refresh_keeps_controls_and_action_nodes(run_inventory_js, view, focus):
    run_inventory_js(f"const view={json.dumps(view)}, focus={json.dumps(focus)};" + """
      const root=await mount(view),search=root.querySelector('input'),[type,vendor]=root.querySelectorAll('select');
      search.value='SIM';search.oninput();type.value='INVERTER';type.onchange();vendor.value='SIMULATOR';vendor.onchange();
      const controls={search,type,vendor},actions=root.querySelector('.equipment-row-actions');controls[focus].focus();
      const row=root.querySelector(view==='card'?'.equipment-inventory-card':'.fixture-row');
      assert.match(text(root),/52.42 kW/);emit();await runTimers(1000);assert.equal(calls.length,2);
      const next=snapshot(12.4);next.devices[0].reported_information={source:'VENDOR_REPORTED',control_eligible:false,
        information_read:true,reported_model:'SIM-MODEL-2'};
      await deliver(next);
      assert.match(text(root),/12.4 kW/);assert.doesNotMatch(text(root),/52.42 kW/);assert.match(text(root),/SIM-MODEL-2/);
      assert.equal(document.activeElement,controls[focus]);assert.equal(search.value,'SIM');
      assert.equal(type.value,'INVERTER');assert.equal(vendor.value,'SIMULATOR');
      assert.equal(root.querySelector('.equipment-row-actions'),actions);
      assert.equal(root.querySelector(view==='card'?'.equipment-inventory-card':'.fixture-row'),row);
      assert.equal(ui.state.deviceInventory.viewMode,view);
      assert.ok(calls.every(endpoint=>endpoint==='/fleet/devices-overview?site_id=SIM-SITE'));
      await runTimers(1000);assert.equal(calls.length,2);
    """)


@pytest.mark.parametrize("view", ["table", "card"])
@pytest.mark.parametrize("case", ["expired", "deadline", "missing", "zero"])
def test_latest_receipt_clears_old_power_without_renewing_deadline(run_inventory_js, view, case):
    run_inventory_js(f"const view={json.dumps(view)}, kind={json.dumps(case)};" + """
      const root=await mount(view),search=root.querySelector('input');search.value='SIM';search.oninput();search.focus();
      emit();await runTimers(1000);const next=snapshot(kind==='zero'?0:13);
      if(kind==='expired')next.devices[0].vendor_receipt.receipt_expired=true;
      if(kind==='deadline')next.devices[0].vendor_receipt.receipt_valid_until=new Date(Date.now()-1).toISOString();
      if(kind==='missing'){delete next.devices[0].vendor_report;delete next.devices[0].vendor_receipt;}
      await deliver(next);assert.doesNotMatch(text(root),/52.42 kW/);
      if(kind==='zero')assert.match(text(root),/0 kW/);else assert.doesNotMatch(text(root),/13 kW/);
      if(kind==='zero'){
        advanceTime(300001);assert.doesNotMatch(text(root),/0 kW/);
      }
      assert.equal(document.activeElement,search);await runTimers(1000);assert.equal(calls.length,2);
    """)


@pytest.mark.parametrize("replacement", ["serial", "integration", "removed"])
def test_target_replacement_closes_its_menu_and_discards_old_readings(run_inventory_js, replacement):
    run_inventory_js(f"const replacement={json.dumps(replacement)};" + """
      const root=await mount(),search=root.querySelector('input');search.value='SIM';search.oninput();
      root.querySelector('.equipment-more-actions').onclick();assert.equal(dialog.hidden,false);
      emit();await runTimers(1000);const next=snapshot(null);
      if(replacement==='serial')next.devices[0].serial=next.devices[0].vendor_id='SIM-REPLACEMENT';
      if(replacement==='integration')next.devices[0].integration_id='SIM-OTHER-INTEGRATION';
      if(replacement==='removed'){next.devices=[];next.summary.total_devices=0;}
      await deliver(next);assert.doesNotMatch(text(root),/52.42 kW/);assert.equal(dialog.hidden,true);
      assert.equal(root.querySelector('input'),search);assert.equal(search.value,'SIM');
    """)


def test_same_target_keeps_open_menu_while_numbers_update(run_inventory_js):
    run_inventory_js("""
      const root=await mount('card'),more=root.querySelector('.equipment-more-actions');more.onclick();
      const menu=dialog.querySelector('.equipment-action-grid'),focused=document.activeElement;
      emit();await runTimers(1000);await deliver(snapshot(8.5));
      assert.match(text(root),/8.5 kW/);assert.equal(dialog.hidden,false);
      assert.equal(dialog.querySelector('.equipment-action-grid'),menu);assert.equal(document.activeElement,focused);
      assert.equal(root.querySelector('.equipment-more-actions'),more);
    """)


@pytest.mark.parametrize("change", ["scope", "epoch", "disconnect", "denied"])
def test_retired_scope_or_authority_never_applies_inflight_snapshot(run_inventory_js, change):
    run_inventory_js(f"const change={json.dumps(change)};" + """
      const root=await mount();emit();await runTimers(1000);
      if(change==='scope')ui.state.site='OTHER-SITE';
      if(change==='epoch')++ui.state.epoch;
      if(change==='disconnect')document.body.replaceChildren(new Element('main','NEXT ROUTE'));
      if(change==='denied'){requests.at(-1).reject(Object.assign(new Error('PRIVATE_NATIVE'),{status:403}));await flush();}
      else await deliver(snapshot(99));
      assert.doesNotMatch(text(document.body),/99 kW|52.42 kW|PRIVATE_NATIVE/);
      emit();await runTimers(1000);assert.equal(calls.length,2);
      assert.ok(!root.isConnected||root.hidden);
    """)


def test_bursts_and_superseded_responses_use_bounded_local_reads(run_inventory_js):
    run_inventory_js("""
      const root=await mount();
      emit({type:'changes',changes:[{site_id:'OTHER-SITE',topic:'telemetry'}]});
      emit({type:'changes',changes:[{site_id:'SIM-SITE',topic:'schedules'}]});
      await runTimers(1000);assert.equal(calls.length,1);
      for(let i=0;i<20;i++)emit();await runTimers(1000);assert.equal(calls.length,2);
      emit({type:'reset'});await deliver(snapshot(99));assert.doesNotMatch(text(root),/99 kW/);
      await runTimers(1000);assert.equal(calls.length,3);await deliver(snapshot(8));assert.match(text(root),/8 kW/);
      await runTimers(1000);assert.equal(calls.length,3);
    """)


def test_battery_card_keeps_its_own_power_and_soc_channels(run_inventory_js):
    run_inventory_js("""
      initial=snapshot(999);Object.assign(initial.devices[0],{type:'BAT_SYS',
        vendor_report:{ac_kw:999,battery_power_kw:-1.5,battery_soc_pct:55}});
      const root=await mount('card'),search=root.querySelector('input');search.focus();
      assert.match(text(root),/-1.5 kW/);assert.match(text(root),/55 %/);assert.doesNotMatch(text(root),/999 kW/);
      emit();await runTimers(1000);const next=snapshot(999);
      Object.assign(next.devices[0],{type:'BAT_SYS',vendor_report:{ac_kw:999,battery_power_kw:0,battery_soc_pct:0}});
      await deliver(next);assert.match(text(root),/0 kW/);assert.match(text(root),/0 %/);
      emit();await runTimers(1000);delete next.devices[0].vendor_report;await deliver(next);
      assert.doesNotMatch(text(root),/0 kW|0 %|999 kW|55 %/);assert.equal(document.activeElement,search);
    """)


def test_visibility_and_transport_recovery_preserve_filters_without_polling(run_inventory_js):
    run_inventory_js("""
      const root=await mount(),search=root.querySelector('input');search.value='SIM';search.oninput();search.focus();
      emit();await runTimers(1000);requests.at(-1).reject(Object.assign(new Error('PRIVATE_NATIVE'),{status:503}));
      await flush();assert.match(text(root),/Readings could not update/);assert.doesNotMatch(text(root),/PRIVATE_NATIVE/);
      await runTimers(1000);assert.equal(calls.length,2);
      document.hidden=true;document.dispatchEvent(new Event('visibilitychange'));emit();await runTimers(1000);
      assert.equal(calls.length,2);document.hidden=false;document.dispatchEvent(new Event('visibilitychange'));
      await runTimers(1000);await deliver(snapshot(6));assert.match(text(root),/6 kW/);
      assert.equal(document.activeElement,search);assert.equal(search.value,'SIM');
      assert.doesNotMatch(text(root),/Readings could not update/);assert.equal(calls.length,3);
    """)


@pytest.mark.parametrize("focused", [True, False])
def test_shell_yields_to_inventory_without_duplicate_get_or_rerender(run_inventory_js, focused):
    run_inventory_js(f"const focused={json.dumps(focused)};" + """
      setupShell();const root=await mount();if(focused)root.querySelector('input').focus();
      feed.changed({type:'changes',changes:[{site_id:'SIM-SITE',topic:'telemetry'}]});
      await runTimers(1000);assert.equal(calls.length,2);await deliver(snapshot(7.5));
      assert.match(text(root),/7.5 kW/);assert.equal(document.body.children[0],root);
      await runTimers(1000);assert.equal(calls.length,2);
    """)


@pytest.mark.parametrize("view", ["table", "card"])
def test_browser_focused_inventory_updates_real_receipts_without_replacing_controls(browser_page, view):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    response = page.request.get(origin + "/api/fleet/devices-overview")
    assert response.status == 200
    target = next(device for device in response.json()["devices"] if device["type"] == "INVERTER")
    page.get_by_label("Plant scope", exact=True).select_option(target["site_id"])
    phase = {"power": 52.42, "receipt": True}
    reads, requests = [], []

    def snapshot(route):
        # Preserve the real integration/API shape, scope, summary and identities.
        # Only this local snapshot's selected monitoring value/receipt is varied.
        response = route.fetch()
        assert response.status == 200
        body = response.json()
        device = next(row for row in body["devices"] if row["id"] == target["id"])
        device["power_kw"] = None
        device["vendor_report"] = DeviceReport(serial=device["serial"], ac_kw=phase["power"]).model_dump(mode="json")
        now = datetime.now(UTC)
        receipt = {**(device.get("vendor_receipt") or {}), "received_at": now.isoformat(),
                   "receipt_valid_until": (now + timedelta(seconds=300)).isoformat(), "receipt_expired": False}
        device["vendor_receipt"] = receipt if phase["receipt"] else None
        reads.append({"method": route.request.method, "receipt": device["vendor_receipt"]})
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet/devices-overview*", snapshot)
    page.on("request", lambda request: requests.append((request.method, urlsplit(request.url).path)))
    page.goto(origin + "/#devices/main")
    inventory = page.locator(".device-inventory-live-owner")
    expect(inventory).to_be_visible()
    search = page.get_by_label("Find equipment", exact=True)
    search.fill(target["serial"])
    type_filter = page.get_by_label("Equipment type", exact=True)
    type_filter.select_option(target["type"])
    vendor_filter = page.get_by_label("Equipment vendor", exact=True)
    vendor_filter.select_option(target["vendor"])
    view_button = page.get_by_role("button", name="Cards" if view == "card" else "Table", exact=True)
    view_button.click()
    results = inventory.locator(".equipment-inventory-results")
    expect(results.locator(".equipment-row-actions")).to_have_count(1)
    if view == "card":
        expect(results.locator(".equipment-inventory-card")).to_have_count(1)
    else:
        expect(results.locator("tbody tr")).to_have_count(1)
        page.set_viewport_size({"width": 1024, "height": 820})
        viewport = results.get_by_role("region", name="Equipment list")
        geometry = viewport.evaluate("""element => {
          const row = element.querySelector('tbody tr'), first = row.firstElementChild, last = row.lastElementChild;
          const before = first.getBoundingClientRect().left;
          element.scrollLeft = 190;
          return {scroll: element.scrollLeft, drift: first.getBoundingClientRect().left - before,
            end: getComputedStyle(last).position};
        }""")
        assert geometry["scroll"] > 0 and abs(geometry["drift"]) < 2 and geometry["end"] == "sticky"
    reading = (results.locator(".equipment-card-reading").first if view == "card"
               else results.locator('td[data-column="power"]')).locator("b")
    expect(reading).to_have_text("52.42 kW")
    search.focus()
    search.evaluate("node => window.inventorySearchNode = node")
    inventory.evaluate("node => window.inventoryRootNode = node")
    results.locator(".equipment-row-actions").evaluate("node => window.inventoryActionsNode = node")
    assert inventory.locator("solar-system-reading-refresh").evaluate("node => node.isConnected && typeof node.start === 'function'")

    def signal_and_check(expected):
        before = len(reads)
        page.evaluate("""site => document.dispatchEvent(new CustomEvent('solar-readings-ready', {
          detail: {type: 'changes', changes: [{site_id: site, topic: 'telemetry'}]}
        }))""", target["site_id"])
        expect(reading).to_have_text(expected)
        assert len(reads) == before + 1  # The shell must not issue a second read.
        expect(search).to_be_focused()
        expect(search).to_have_value(target["serial"])
        expect(type_filter).to_have_value(target["type"])
        expect(vendor_filter).to_have_value(target["vendor"])
        expect(view_button).to_have_attribute("aria-pressed", "true")
        assert page.evaluate("""window.inventorySearchNode === document.activeElement &&
          window.inventoryRootNode === document.querySelector('.device-inventory-live-owner') &&
          window.inventoryActionsNode === document.querySelector('.equipment-row-actions')""")

    phase["power"] = 12.4
    signal_and_check("12.4 kW")
    phase["receipt"] = False
    signal_and_check("—")
    assert all(read["method"] == "GET" for read in reads)
    assert not [path for _, path in requests if "/collect" in path or path in ("/api/readings/refresh", "/api/sync")]
