"""Offline JS lifecycle regressions: no browser, server, poller or vendor transport."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from test_panel_expansion import receipt_meta

ROOT = Path(__file__).resolve().parents[1]

# Exercise the shipped lifecycle code in Node's VM with deterministic DOM events,
# clocks and pending responses. Reuse the panel suite's synthetic receipt fixture.
HARNESS = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const fixture = JSON.parse(process.argv[1]);
class TestEvent {
  constructor(type, options = {}) { this.type = type; Object.assign(this, options); }
  preventDefault() {}
  stopPropagation() { this.stopped = true; }
}
class Events {
  listeners = new Map();
  addEventListener(type, callback) {
    if (!this.listeners.has(type)) this.listeners.set(type, new Set());
    this.listeners.get(type).add(callback);
  }
  removeEventListener(type, callback) { this.listeners.get(type)?.delete(callback); }
  dispatchEvent(event) {
    event.target ??= this;
    for (const callback of this.listeners.get(event.type) || []) callback(event);
    if (event.bubbles && !event.stopped) this.parentElement?.dispatchEvent(event);
    this['on' + event.type]?.(event);
  }
}
class Element extends Events {
  constructor(tag = 'div', text = '', cls = '') {
    super(); this.tagName = tag.toUpperCase(); this.textContent = text;
    this.className = cls; this.children = []; this.attributes = new Map();
    this.dataset = {}; this.value = ''; this.checked = false;
    this.classList = {
      add: name => { this.className += ' ' + name; },
      remove: name => { this.className = this.className.split(' ').filter(x => x !== name).join(' '); }
    };
  }
  get isConnected() { return this === document.body || !!this.parentElement?.isConnected; }
  append(...nodes) { for (const node of nodes.filter(Boolean)) { this.children.push(node); node.parentElement = this; } }
  replaceChildren(...nodes) { for (const node of this.children) node.parentElement = null; this.children = []; this.append(...nodes); }
  remove() { this.parentElement.children = this.parentElement.children.filter(n => n !== this); this.parentElement = null; }
  contains(node) { return node === this || this.children.some(child => child.contains(node)); }
  setAttribute(name, value) { this.attributes.set(name, String(value)); }
  getAttribute(name) { return this.attributes.get(name) ?? null; }
  removeAttribute(name) { this.attributes.delete(name); }
  matches(selector) {
    return selector.split(',').some(part => {
      const s = part.trim();
      if (s.startsWith('.')) return this.className.split(' ').includes(s.slice(1));
      if (s.startsWith('#')) return this.id === s.slice(1);
      if (s.startsWith('[')) return s === '[data-panel-expand]' && Object.hasOwn(this.dataset, 'panelExpand');
      return s.toUpperCase() === this.tagName;
    });
  }
  querySelectorAll(selector) {
    return this.children.flatMap(child => [...(child.matches(selector) ? [child] : []), ...child.querySelectorAll(selector)]);
  }
  querySelector(selector) {
    if (selector === 'button:last-child') return this.querySelectorAll('button').at(-1);
    return this.querySelectorAll(selector)[0] || null;
  }
  closest(selector) { return this.matches(selector) ? this : this.parentElement?.closest(selector); }
  focus() { document.activeElement = this; }
  get options() { return this.children; }
  get selectedOptions() { return this.children.filter(o => o.value === this.value); }
}
const document = new Events();
document.body = new Element('body'); document.documentElement = document.body;
document.hidden = false; document.activeElement = document.body;
document.createElement = tag => new Element(tag);
document.querySelectorAll = selector => document.body.querySelectorAll(selector);
document.querySelector = selector => document.body.querySelector(selector);
document.getElementById = id => document.querySelector('#' + id);
const timers = new Map(), observers = [];
let timerId = 0;
const deferred = () => { let resolve, reject; const promise = new Promise((a, b) => { resolve = a; reject = b; }); return {promise, resolve, reject}; };
const flush = async () => { for (let i = 0; i < 12; ++i) await Promise.resolve(); };
const runTimers = async delay => {
  const due = [...timers].filter(([, t]) => t.delay === delay);
  for (const [id, timer] of due) { timers.delete(id); timer.callback(); }
  await flush();
};
const ui = {
  div: (cls, ...children) => { const el = new Element('div', '', cls); el.append(...children); return el; },
  p: (text, cls) => new Element('p', text, cls),
  btn: (text, action) => { const el = new Element('button', text); el.onclick = action; return el; }
};
let expanded = null, renders = 0, feed;
const sandbox = {
  assert, fixture, document, ui, Element, Event: TestEvent, CustomEvent: TestEvent, HTMLElement: Element,
  URL, location: {href:'http://127.0.0.1:8765/',protocol:'http:'},
  window: new Events(), deferred, flush, runTimers, timers, observers,
  setTimeout: (callback, delay) => { timers.set(++timerId, {callback, delay}); return timerId; },
  clearTimeout: id => timers.delete(id),
  MutationObserver: class {
    constructor(callback) { this.callback = callback; observers.push(this); }
    observe() {} disconnect() { this.disconnected = true; }
  },
  expandedPanel: () => expanded,
  setExpanded: panel => { expanded = panel; document.dispatchEvent(new TestEvent('panel-expansion-change')); },
  visibility: hidden => { document.hidden = hidden; document.dispatchEvent(new TestEvent('visibilitychange')); },
  l: (vi, en) => en,
  sessionStorage: {getItem: () => '', setItem() {}},
  createLiveFeed: callbacks => { feed = callbacks; return {start() {}, stop() {}}; },
  changed: () => feed.changed(),
  ready: packet => feed.ready(packet),
  render: async () => { ++renders; ++sandbox.state.epoch; },
  renderCount: () => renders,
  state: {me: {user: {id: 'SIMULATOR'}}, csrf: '', epoch: 0, site: '', page: 'overview', tab: '', section: 'main'},
  api: async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}, csrf: 'fixture'} : {sites: []},
};
const context = vm.createContext(sandbox);
const staticDir = path.join(process.cwd(), 'src/solar_fleet/static');
const read = name => fs.readFileSync(path.join(staticDir, name), 'utf8');
async function moduleWithMocks(name, exports) {
  const module = new vm.SourceTextModule(read(name), {context});
  await module.link(() => new vm.SyntheticModule(Object.keys(exports), function() {
    for (const [key, value] of Object.entries(exports)) this.setExport(key, value);
  }, {context}));
  await module.evaluate();
  return module.namespace;
}
async function setupMonitor() {
  const nativeReadingsPanel = () => {
    const input = new Element('input'); input.type = 'search'; input.setAttribute('aria-label', 'Find parameters');
    const panel = ui.div('native-readings', input);
    return panel;
  };
  const module = await moduleWithMocks('device-live-monitor.js', {
    l: sandbox.l, deviceReportPanel: () => null, nativeReadingsPanel,
    requestLatestReadings: () => { throw new Error('Vendor reads forbidden'); },
    refreshReadingMessage: () => '', expandedPanel: sandbox.expandedPanel,
    readingAccessRevoked: error => [401,403].includes(error.status) || error.code === 'session_authority_changed',
    readingEventApplies: event => ['ready','reset','changes'].includes(event?.detail?.type),
  });
  sandbox.makeMonitor = api => {
    const root = module.deviceLiveMonitor({...ui, api}, {latest: fixture}, 'SIM-DEVICE-0');
    document.body.append(root);
    for (const observer of observers) if (!observer.disconnected) observer.callback();
    return root;
  };
}
async function setupWorkspace() {
  const source = read('workspace.js');
  vm.runInContext(source.slice(source.indexOf('let livePending ='), source.indexOf('async function go(')), context);
}
async function setupPanel() {
  const module = await moduleWithMocks('panel-expand.js', {l: sandbox.l, icon: () => new Element('svg')});
  sandbox.togglePanelExpansion = module.togglePanelExpansion;
}
async function setupLive() {
  const sockets=[];
  sandbox.sockets=sockets;
  sandbox.WebSocket=class {
    constructor(url) {
      if(sandbox.constructorFails) { sandbox.constructorFails=false; throw new Error('Disconnected'); }
      this.url=String(url); this.closes=0; sockets.push(this);
    }
    close() { ++this.closes; }
    open() { this.onopen?.(); }
    receive(packet) { this.onmessage?.({data:JSON.stringify(packet)}); }
    finish(code=1006) { this.onclose?.({code}); }
  };
  const module=await moduleWithMocks('live.js',{});
  sandbox.makeFeed=module.createLiveFeed;
}
"""


@pytest.fixture
def run_js():
    node = shutil.which("node")
    assert node, "Node is required for offline UI lifecycle tests"

    def run(setup, script):
        program = HARNESS + f"\n(async () => {{ await {setup}();\n"
        program += "await vm.runInContext(" + json.dumps("(async () => {" + script + "})()") + ", context);"
        program += "\n})().catch(error => { console.error(error); process.exitCode = 1; });"
        result = subprocess.run(
            [node, "--experimental-vm-modules", "--no-warnings", "-e", program, json.dumps(receipt_meta())],
            cwd=ROOT, capture_output=True, text=True, timeout=20,
        )
        assert result.returncode == 0, result.stdout + result.stderr

    return run


@pytest.mark.parametrize("change", ["state.site = 'SIM-SITE-1'", "++state.epoch"])
def test_workspace_discards_response_after_scope_or_route_change(run_js, change):
    run_js("setupWorkspace", """
      const response = deferred();
      api = async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}} : response.promise;
      const previous = state.me;
      const pending = load(); await flush();
    """ + change + """;
      response.resolve({sites: []});
      assert.equal(await pending, false);
      assert.equal(state.me, previous);
      assert.equal(state.fleet, undefined);
    """)


def test_workspace_newer_load_wins(run_js):
    run_js("setupWorkspace", """
      const old = deferred();
      api = async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}} : old.promise;
      const first = load(); await flush();
      api = async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}} : {sites: [], marker: 'new'};
      assert.equal(await load(), true);
      old.resolve({sites: [], marker: 'old'});
      assert.equal(await first, false);
      assert.equal(state.fleet.marker, 'new');
    """)


def test_workspace_visibility_refreshes_without_stream_event(run_js):
    run_js("setupWorkspace", """
      visibility(true); visibility(false); await flush();
      assert.equal(renderCount(), 1);
    """)


def test_workspace_reconnect_ready_refreshes_fleet_without_new_change_event(run_js):
    run_js("setupWorkspace", """
      ready({type:'ready',cadence_seconds:2}); await runTimers(1000);
      assert.equal(renderCount(), 1);
      const input = new Element('input'); input.value='unsaved'; document.body.append(input); input.focus();
      ready({type:'ready',cadence_seconds:2}); await runTimers(1000);
      assert.equal(renderCount(), 1); assert.equal(input.value,'unsaved');
      document.activeElement = document.body;
      document.dispatchEvent(new Event('focusout')); await runTimers(1000);
      assert.equal(renderCount(), 2);
    """)


def test_workspace_hidden_response_waits_for_return(run_js):
    run_js("setupWorkspace", """
      const response = deferred();
      api = async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}} : response.promise;
      changed(); await runTimers(1000);
      visibility(true); response.resolve({sites: []}); await flush();
      assert.equal(renderCount(), 0);
      visibility(false); await flush();
      assert.equal(renderCount(), 1);
    """)


@pytest.mark.parametrize("page,tab", [("operations", "control"), ("overview", "diagnostics"), ("settings", "users")])
def test_workspace_recovery_never_replaces_manual_form(run_js, page, tab):
    run_js("setupWorkspace", f"state.page = {json.dumps(page)}; state.tab = {json.dumps(tab)};" + """
      const input = new Element('textarea'); input.value = 'unsaved commissioning notes';
      document.body.append(input); input.focus();
      changed(); visibility(true); visibility(false); await runTimers(1000);
      document.activeElement = document.body;
      document.dispatchEvent(new Event('focusout')); await runTimers(1000);
      assert.equal(renderCount(), 0);
      assert.equal(input.value, 'unsaved commissioning notes');
      assert.ok(input.isConnected);
    """)


def test_workspace_focusout_recovers_pending_refresh(run_js):
    run_js("setupWorkspace", """
      const input = new Element('input'); document.body.append(input); input.focus();
      changed(); await runTimers(1000); assert.equal(renderCount(), 0);
      document.activeElement = document.body;
      document.dispatchEvent(new Event('focusout')); await runTimers(1000);
      assert.equal(renderCount(), 1);
    """)


def test_workspace_pending_event_during_request_is_not_lost(run_js):
    run_js("setupWorkspace", """
      const response = deferred();
      api = async endpoint => endpoint === '/me' ? {user: {id: 'SIMULATOR'}} : response.promise;
      changed(); await runTimers(1000);
      changed(); await runTimers(1000);
      response.resolve({sites: []}); await flush();
      assert.equal(renderCount(), 1);
      await runTimers(1000); assert.equal(renderCount(), 2);
    """)


def test_monitor_returns_from_hidden_tab_preserving_filter(run_js):
    run_js("setupMonitor", """
      let reads = 0;
      const root = makeMonitor(async () => { ++reads; return {latest: fixture}; });
      root.querySelector('input').value = 'MPPT';
      visibility(true); await runTimers(15000); assert.equal(reads, 0);
      visibility(false); await flush();
      assert.equal(reads, 1); assert.equal(root.querySelector('input').value, 'MPPT');
    """)


def test_monitor_waits_for_focusout_then_preserves_input(run_js):
    run_js("setupMonitor", """
      let reads = 0;
      const root = makeMonitor(async () => { ++reads; return {latest: fixture}; });
      const input = root.querySelector('input'); input.value = 'Battery'; input.focus();
      visibility(true); visibility(false); await flush(); assert.equal(reads, 0);
      document.activeElement = document.body;
      input.dispatchEvent(new Event('focusout', {bubbles: true})); await runTimers(0);
      assert.equal(reads, 1); assert.equal(root.querySelector('input').value, 'Battery');
    """)


def test_monitor_collapse_during_request_retries_without_applying_old_response(run_js):
    run_js("setupMonitor", """
      const response = deferred(); let reads = 0;
      const root = makeMonitor(async () => { ++reads; return reads === 1 ? response.promise : {latest: fixture}; });
      const input = root.querySelector('input');
      await runTimers(15000);
      setExpanded(root.querySelector('.native-readings')); setExpanded(null);
      response.resolve({latest: fixture}); await flush();
      assert.equal(root.querySelector('input'), input);
      await runTimers(0); assert.equal(reads, 2);
      assert.notEqual(root.querySelector('input'), input);
    """)


@pytest.mark.parametrize("status", [0, 401, 403])
def test_monitor_transient_error_preserves_filter_but_denial_clears_readings(run_js, status):
    run_js("setupMonitor", f"const status = {status};" + """
      let fail = true;
      const root = makeMonitor(async () => {
        if (fail) throw Object.assign(new Error('fixture failure'), {status});
        return {latest: fixture};
      });
      root.querySelector('input').value = 'PV';
      await runTimers(15000);
      if (status) assert.equal(root.querySelector('input'), null);
      else assert.equal(root.querySelector('input').value, 'PV');
      fail = false; visibility(true); visibility(false); await flush();
      assert.ok(root.querySelector('input'));
      if (!status) assert.equal(root.querySelector('input').value, 'PV');
    """)


def test_monitor_removal_ignores_inflight_result_and_removes_recovery_listeners(run_js):
    run_js("setupMonitor", """
      const response = deferred(); let reads = 0;
      const root = makeMonitor(() => { ++reads; return response.promise; });
      const input = root.querySelector('input');
      await runTimers(15000); root.remove();
      for (const observer of observers) if (!observer.disconnected) observer.callback();
      response.resolve({latest: fixture}); await flush();
      visibility(true); visibility(false); await runTimers(0); await runTimers(15000);
      assert.equal(reads, 1); assert.equal(root.querySelector('input'), input);
      assert.equal(document.listeners.get('visibilitychange').size, 0);
      assert.equal(document.listeners.get('panel-expansion-change').size, 0);
    """)


@pytest.mark.parametrize("fallback", [False, True])
def test_expanded_panel_resumes_its_existing_flow_on_visibility(run_js, fallback):
    run_js("setupPanel", f"const fallback = {str(fallback).lower()};" + """
      const panel = new Element('div', '', 'card'); panel.dataset.panelTitle = 'Energy flow';
      const flow = new Element('solar-energy-flow'); flow.dataset.scope = 'device';
      let refreshes = 0;
      flow.refreshExpanded = force => { assert.equal(force, true); ++refreshes; };
      panel.append(flow); document.body.append(panel);
      if (fallback) await togglePanelExpansion(panel);
      else document.fullscreenElement = panel;
      visibility(true); assert.equal(refreshes, 0);
      visibility(false); assert.equal(refreshes, 1);
      assert.equal(panel.querySelector('solar-energy-flow'), flow);
      assert.equal(flow.dataset.scope, 'device');
      if (fallback) await togglePanelExpansion(panel);
      else document.fullscreenElement = null;
      visibility(true); visibility(false); assert.equal(refreshes, 1);
    """)
