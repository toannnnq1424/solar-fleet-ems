"""GW48 real tree interactions and mounted lifecycle, isolated synthetic fixture.

Executed in the main consolidated phase; see GW48 evidence for receipts.
"""

import copy
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect
from test_system_mounted_refresh import assert_local_gets, deliver, drain, emit, open_view, read_count

SITE = "SIM-SITE-0"
LONG_NAME = "Workshop storage bank " + "Long equipment name " * 12


def payload():
    base = {"site_id": SITE, "status": "UNKNOWN", "power_kw": None, "soc_pct": None}
    nodes = [
        {**base, "id": "sim-inv1", "type": "INVERTER", "serial": "INV1"},
        {**base, "id": "sim-inv2", "type": "INVERTER", "serial": "INV10"},
        {**base, "id": "sim-bank", "type": "BATTERY_BANK", "serial": "BANK1", "name": LONG_NAME},
        {**base, "id": "sim-port-one", "type": "BAT_SYS", "serial": "PACK-Z", "reported_information": {
            "source": "VENDOR_REPORTED", "control_eligible": False, "information_read": True,
            "reported_model": "Synthetic pack model",
        }},
        {**base, "id": "sim-port-two", "type": "BAT_SYS", "serial": "PACK-A"},
        {**base, "id": "sim-logger", "type": "LOGGER", "serial": "LOG1", "logger_id": "sim-inv1"},
        {**base, "id": "sim-meter", "type": "METER", "serial": "MTR1"},
    ]
    tree = {"id": "sim-inv1", "parent_id": None, "port": None, "children": [{
        "id": "sim-bank", "parent_id": "sim-inv1", "port": None, "children": [
            {"id": "sim-port-two", "parent_id": "sim-bank", "port": "2", "children": []},
            {"id": "sim-port-one", "parent_id": "sim-bank", "port": "1", "children": []},
        ],
    }]}
    return {
        "site": {"id": SITE, "name": "Synthetic hierarchy plant"}, "nodes": nodes,
        "edges": [{"source": "sim-inv1", "target": "sim-meter", "connection": "RS485"}],
        "records": [{"id": "SIM-DECLARED"}], "validation": {},
        "equipment_hierarchy": {
            "site_id": SITE, "quality": "VENDOR_REPORTED", "control_eligible": False,
            "roots": [tree], "unlinked_ids": ["sim-inv2", "sim-logger", "sim-meter"],
            "omitted_ids": [], "truncated": False,
        },
    }


def words(lang):
    return ({"hierarchy": "Phân cấp được báo cáo", "tree": "Phân cấp thiết bị được báo cáo",
             "unlinked": "Thiết bị chưa liên kết", "find": "Tìm thiết bị", "type": "Loại thiết bị",
             "connections": "Kết nối", "equipment": "Thiết bị", "port": "Cổng được báo cáo",
             "inv1": "Biến tần 1", "inv2": "Biến tần 2", "pack1": "Pin 2", "pack2": "Pin 1",
             "context": "Thiết bị cha · ngữ cảnh bộ lọc", "no_links": "Chưa có quan hệ được báo cáo còn hiệu lực."}
            if lang == "vi" else
            {"hierarchy": "Reported hierarchy", "tree": "Reported equipment hierarchy",
             "unlinked": "Unlinked equipment", "find": "Find equipment", "type": "Equipment type",
             "connections": "Connections", "equipment": "Equipment", "port": "Reported port",
             "inv1": "Inverter 1", "inv2": "Inverter 2", "pack1": "Battery 2", "pack2": "Battery 1",
             "context": "Parent equipment · filter context", "no_links": "No current reported associations."})


def item(page, device_id):
    return page.locator(f'.system-hierarchy-item[data-device-id="{device_id}"]')


def header(page, device_id):
    return item(page, device_id).locator(":scope > .system-equipment-card")


def open_shell(browser_page, lang="en", width=1440, body=None):
    page, origin = browser_page
    body = body or payload()
    page.set_viewport_size({"width": width, "height": 1000})
    page.route("**/topology-detail", lambda route: route.fulfill(json=body))
    login(page, origin, "ui-admin")
    page.add_init_script(f"localStorage.setItem('solar-fleet-language', '{lang}')")
    page.goto(origin + "/#topology/main")
    page.reload()
    expect(page.locator(".system-equipment-card")).to_have_count(7)
    names = page.locator(".system-equipment-card > strong").all_text_contents()
    page.get_by_role("button", name=words(lang)["hierarchy"], exact=True).click()
    expect(page.get_by_role("tree", name=words(lang)["tree"], exact=True)).to_be_visible()
    return page, origin, names


def open_mounted(browser_page, lang="en", width=1440):
    page, _, _ = open_view(browser_page, lang=lang, width=width)
    page.evaluate("""async body=>{
      const {renderTopologyWorkspace}=await import('/static/topology-view.js');
      const ui=window.systemUI;ui.state.fleet.devices=body.nodes;
      const pending=renderTopologyWorkspace(ui);
      window.systemRequests.at(-1).resolve(structuredClone(body));
      const root=await pending;window.systemRoot=root;document.body.replaceChildren(root);
      window.initialSystemReads=window.systemRequests.length;
    }""", payload())
    page.get_by_role("button", name=words(lang)["hierarchy"], exact=True).click()
    return page, page.locator(".system-topology")


@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_real_shell_keyboard_tree_catalog_names_filter_context_and_mobile(browser_page, lang, width):
    page, origin, names = open_shell(browser_page, lang, width)
    text = words(lang)
    tree = page.get_by_role("tree", name=text["tree"], exact=True)
    expect(tree.locator('[role="treeitem"]')).to_have_count(4)
    expect(item(page, "sim-inv1")).to_have_accessible_name(text["inv1"] + " · INV1")
    expect(header(page, "sim-bank").locator("strong")).to_have_text(LONG_NAME)
    expect(header(page, "sim-port-one").locator("strong")).to_have_text(text["pack1"])
    expect(header(page, "sim-port-two").locator("strong")).to_have_text(text["pack2"])
    assert tree.locator('[role="treeitem"]').evaluate_all("els=>els.map(el=>el.dataset.deviceId)") == [
        "sim-inv1", "sim-bank", "sim-port-one", "sim-port-two",
    ]
    expect(header(page, "sim-port-one").locator('.system-hierarchy-port')).to_have_attribute("title", text["port"] + " · 1")
    expect(header(page, "sim-port-two").locator('.system-hierarchy-port')).to_have_attribute("title", text["port"] + " · 2")
    expect(item(page, "sim-bank")).to_have_attribute("aria-level", "2")
    expect(item(page, "sim-port-one")).to_have_attribute("aria-level", "3")
    unlinked = page.get_by_role("tree", name=text["unlinked"], exact=True)
    assert unlinked.locator('[role="treeitem"]').evaluate_all("els=>els.map(el=>el.dataset.deviceId)") == [
        "sim-inv2", "sim-logger", "sim-meter",
    ]
    expect(page.locator(".sidebar")).to_have_count(1)
    expect(page.locator(".system-link-path")).to_have_count(0)
    source = page.locator(".system-topology-canvas .system-topology-source")
    expect(source).not_to_have_attribute("open", "")
    expect(source.locator("p")).to_contain_text("đấu dây" if lang == "vi" else "wiring")
    # A long operator alias stays searchable/readable in the inspector without
    # expanding the hierarchy into a wall of text. Images are type illustrations,
    # never an inferred status/model/power value.
    title = header(page, 'sim-bank').locator('strong')
    expect(title).to_have_attribute('title', LONG_NAME.strip())
    assert title.evaluate("el=>getComputedStyle(el).whiteSpace==='nowrap' && el.scrollWidth>el.clientWidth")
    assert title.bounding_box()['height'] <= 24
    expect(page.locator('.system-hierarchy-visual')).to_have_count(7)
    expect(header(page, 'sim-bank').locator('svg.equipment-illustration')).to_have_count(1)
    expect(header(page, 'sim-port-one').locator('svg.equipment-illustration .equipment-module')).to_have_count(3)
    assert page.locator('.system-hierarchy-visual').evaluate_all("els=>els.every(el=>el.getAttribute('aria-hidden')==='true')")
    assert page.locator('.system-hierarchy-item > .system-equipment-card').evaluate_all("els=>els.every(el=>el.getBoundingClientRect().height<=120 && el.scrollWidth<=el.clientWidth+1)")
    output = Path('work/qa-gw48')
    output.mkdir(parents=True, exist_ok=True)
    for theme in ('light', 'dark'):
        page.evaluate("theme=>document.documentElement.setAttribute('data-theme',theme)", theme)
        assert page.locator('.system-hierarchy-copy > strong').evaluate_all("els=>els.every(el=>el.getBoundingClientRect().height<=24)")
        contrast = page.locator('.system-hierarchy-copy strong,.system-hierarchy-facts small,.system-topology-source summary').evaluate_all(r"""els=>els.map(el=>{
          const rgb=s=>s.match(/[\d.]+/g).map(Number);
          const lum=c=>{const v=c.slice(0,3).map(n=>{const x=n/255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4});return v[0]*.2126+v[1]*.7152+v[2]*.0722};
          let ancestor=el,bg;
          while(ancestor){bg=rgb(getComputedStyle(ancestor).backgroundColor);if(bg.length===3||bg[3]===1)break;ancestor=ancestor.parentElement;}
          const a=lum(bg),b=lum(rgb(getComputedStyle(el).color));return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
        })""")
        assert min(contrast) >= 4.5, (theme, page.locator('.system-hierarchy-copy strong,.system-hierarchy-facts small,.system-topology-source summary').evaluate_all("""(els, ratios)=>els.map((el,i)=>({ratio:ratios[i],text:el.textContent.slice(0,60),fg:getComputedStyle(el).color,bg:getComputedStyle(el).backgroundColor,parent:getComputedStyle(el.parentElement).backgroundColor})).filter(row=>row.ratio<4.5)""", contrast))
        suffix = '-dark' if theme == 'dark' else ''
        page.locator('.system-topology-body').screenshot(path=str(output / f'hierarchy-{lang}-{width}{suffix}.png'))
    page.evaluate("document.documentElement.setAttribute('data-theme','light')")

    item(page, "sim-inv1").focus()
    item(page, "sim-inv1").press("ArrowRight")
    expect(item(page, "sim-bank")).to_be_focused()
    item(page, "sim-bank").press("ArrowRight")
    expect(item(page, "sim-port-one")).to_be_focused()
    item(page, "sim-port-one").press("Space")
    expect(item(page, "sim-port-one")).to_be_focused()
    expect(item(page, "sim-port-one")).to_have_attribute("aria-selected", "true")
    expect(page.locator(".system-topology-inspector h3")).to_have_text(text["pack1"])
    item(page, "sim-port-one").press("ArrowDown")
    expect(item(page, "sim-port-two")).to_be_focused()
    item(page, "sim-port-two").press("ArrowLeft")
    expect(item(page, "sim-bank")).to_be_focused()
    item(page, "sim-bank").press("ArrowLeft")
    expect(item(page, "sim-bank")).to_have_attribute("aria-expanded", "false")
    expect(item(page, "sim-port-one")).to_be_hidden()
    item(page, "sim-bank").press("ArrowRight")
    item(page, "sim-bank").press("End")
    expect(item(page, "sim-port-two")).to_be_focused()
    item(page, "sim-port-two").press("Home")
    expect(item(page, "sim-inv1")).to_be_focused()
    item(page, "sim-inv1").press("ArrowDown")
    item(page, "sim-bank").press("Enter")
    expect(item(page, "sim-bank")).to_have_attribute("aria-selected", "true")
    expect(page.locator('.system-topology-inspector h3')).to_have_text(LONG_NAME)

    search = page.get_by_label(text["find"], exact=True)
    search.fill("PACK-Z")
    expect(search).to_be_focused()
    expect(tree.locator('[role="treeitem"]')).to_have_count(3)
    expect(header(page, "sim-inv1")).to_contain_text(text["context"])
    expect(header(page, "sim-port-one").locator("strong")).to_have_text(text["pack1"])
    expect(page.locator(".system-topology-counts")).to_contain_text("1 / 7")
    search.fill("Synthetic pack model")
    expect(header(page, "sim-port-one")).to_be_visible()
    search.fill("")
    page.get_by_label(text["type"], exact=True).select_option("logger")
    expect(item(page, "sim-logger")).to_be_visible()
    expect(item(page, "sim-inv1")).to_have_count(0)
    search.fill("no such synthetic equipment")
    expect(page.get_by_role("treeitem")).to_have_count(0)
    expect(search).to_be_focused()
    search.fill("")
    page.get_by_label(text["type"], exact=True).select_option("")
    # Tab moves to the next tree rather than through every collapsed descendant.
    item(page, "sim-port-one").focus()
    item(page, "sim-port-one").press("Enter")
    item(page, "sim-port-one").press("Tab")
    expect(item(page, "sim-inv2")).to_be_focused()
    item(page, "sim-inv2").press("Enter")
    expect(page.locator(".system-topology-inspector h3")).to_have_text(text["inv2"])
    page.get_by_role("button", name=text["equipment"], exact=True).click()
    expect(page.locator(".system-equipment-card > strong")).to_have_text(names)
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.request.get(origin + "/api/commands").json() == []


def test_reported_tree_does_not_create_connections_or_render_private_relation_payload(browser_page):
    body = payload()
    body["equipment_hierarchy"]["context"] = {"token": "SIM_PRIVATE_HIERARCHY"}
    body["equipment_hierarchy"]["roots"][0]["name"] = "SIM_PRIVATE_HIERARCHY"
    body["equipment_hierarchy"]["roots"][0]["children"].append({
        "id": "FOREIGN-SITE-DEVICE", "parent_id": "sim-inv1", "port": "3", "children": [],
        "name": "SIM_PRIVATE_FOREIGN", "reading": {"soc_pct": 99},
    })
    page, origin, _ = open_shell(browser_page, body=body)
    expect(page.locator("#content")).not_to_contain_text("SIM_PRIVATE")
    expect(page.locator(".system-link-path")).to_have_count(0)
    expect(item(page, "sim-logger")).to_be_visible()
    assert item(page, "sim-logger").get_attribute("aria-level") == "1"
    page.get_by_role("button", name="Connections", exact=True).click()
    expect(page.locator(".system-link-path")).to_have_count(1)
    expect(page.locator(".system-link-diagram")).to_contain_text("RS485")
    assert page.locator(".system-link-path").evaluate_all("els=>els.every(el=>!el.hasAttribute('marker-end'))")
    assert page.request.get(origin + "/api/commands").json() == []


def test_filter_context_selection_and_shared_detail_callback_keep_exact_device_id(browser_page):
    page, _ = open_mounted(browser_page)
    search = page.get_by_label("Find equipment", exact=True)
    search.fill("PACK-Z")
    item(page, "sim-inv1").press("Enter")
    expect(search).to_have_value("")
    expect(item(page, "sim-inv1")).to_be_focused()
    expect(page.locator(".system-topology-inspector h3")).to_have_text("Inverter 1")
    item(page, "sim-inv1").press("ArrowRight")
    item(page, "sim-bank").press("ArrowRight")
    item(page, "sim-port-one").press("Space")
    page.get_by_role("button", name="Open equipment details", exact=True).click()
    assert page.evaluate("window.detailIds") == ["sim-port-one"]
    assert read_count(page) == 0


@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_mounted_refresh_preserves_filter_focus_expansion_and_retires_invalid_association(browser_page, lang, width):
    page, panel = open_mounted(browser_page, lang, width)
    text = words(lang)
    item(page, "sim-bank").press("ArrowLeft")
    expect(item(page, "sim-bank")).to_have_attribute("aria-expanded", "false")
    item(page, "sim-bank").focus()
    page.evaluate("window.treeBefore=document.querySelector('[role=tree]')")
    emit(page, {"type": "ready"})
    drain(page)
    deliver(page, payload())
    assert page.evaluate("window.treeBefore===document.querySelector('[role=tree]')")
    expect(item(page, "sim-bank")).to_be_focused()
    expect(item(page, "sim-bank")).to_have_attribute("aria-expanded", "false")
    search = page.get_by_label(text["find"], exact=True)
    search.fill("PACK-Z")
    page.get_by_label(text["type"], exact=True).select_option("battery")
    item(page, "sim-port-one").focus()
    emit(page, {"type": "reset"})
    drain(page)
    retired = payload()
    retired["equipment_hierarchy"]["roots"][0]["children"][0]["children"].pop()
    deliver(page, retired)
    expect(item(page, "sim-port-one")).to_be_focused()
    expect(item(page, "sim-port-one")).to_have_attribute("aria-level", "1")
    expect(search).to_have_value("PACK-Z")
    expect(page.get_by_label(text["type"], exact=True)).to_have_value("battery")
    expect(panel).not_to_contain_text(text["port"] + " · 1")
    assert read_count(page) == 2
    assert_local_gets(page, "topology")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


@pytest.mark.parametrize("change", ["scope_aba", "authority", "revoked", "disconnect"])
def test_late_tree_response_cannot_restore_private_relationships_after_scope_change(browser_page, change):
    page, panel = open_mounted(browser_page)
    emit(page)
    drain(page)
    if change == "scope_aba":
        page.evaluate("""()=>{const s=window.systemUI.state,prior=s.site;
          s.site='FOREIGN-SCOPE';++s.epoch;s.site=prior;++s.epoch;}""")
    elif change == "authority":
        page.evaluate("window.systemUI.state.me.user.role='Viewer'")
    elif change == "disconnect":
        page.evaluate("document.body.replaceChildren(document.createElement('main'))")
    if change == "revoked":
        page.evaluate("""window.systemRequests.at(-1).reject(Object.assign(new Error('SIM_PRIVATE_ERROR'),
          {status:409,code:'session_authority_changed'}))""")
    else:
        deliver(page, payload())
    expect(panel).to_be_hidden()
    emit(page, {"type": "reset"})
    page.clock.run_for(30001)
    assert read_count(page) == 1
    expect(page.locator("body")).not_to_contain_text("SIM_PRIVATE_ERROR")


def test_foreign_event_burst_and_invalid_snapshot_do_not_mutate_tree(browser_page):
    page, panel = open_mounted(browser_page)
    emit(page, {"type": "changes", "changes": [{"site_id": "FOREIGN-SITE", "topic": "devices"}]})
    drain(page)
    assert read_count(page) == 0
    item(page, "sim-port-one").focus()
    page.evaluate("window.treeBefore=document.querySelector('[role=tree]')")
    for _ in range(5):
        emit(page)
    drain(page)
    assert read_count(page) == 1
    invalid = payload()
    invalid["nodes"][0]["site_id"] = "FOREIGN-SITE"
    deliver(page, invalid)
    expect(item(page, "sim-port-one")).to_be_focused()
    assert page.evaluate("window.treeBefore===document.querySelector('[role=tree]')")
    expect(panel).not_to_contain_text("invalid_topology_snapshot")
    expect(panel).to_contain_text("Readings could not update")
    emit(page)
    drain(page)
    none = copy.deepcopy(payload())
    none["equipment_hierarchy"]["site_id"] = "FOREIGN-SITE"
    deliver(page, none)
    expect(panel).to_contain_text("No current reported associations.")
    expect(item(page, "sim-port-one")).to_have_attribute("aria-level", "1")
    expect(item(page, "sim-port-one")).to_be_focused()
    assert_local_gets(page, "topology")


def test_replaced_identity_drops_old_tree_until_explicit_inventory_reload(browser_page):
    page, panel = open_mounted(browser_page)
    item(page, "sim-port-one").focus()
    emit(page)
    drain(page)
    changed = payload()
    changed["nodes"][0]["serial"] = "SIM-REPLACED-INVERTER"
    deliver(page, changed)
    expect(panel).to_contain_text("No current reported associations.")
    expect(item(page, "sim-port-one")).to_have_attribute("aria-level", "1")
    expect(item(page, "sim-port-one")).to_be_focused()
    expect(panel).not_to_contain_text("SIM-REPLACED-INVERTER")
    expect(panel.get_by_role("button", name="Reload inventory")).to_be_visible()
    emit(page)
    drain(page)
    deliver(page, changed)
    expect(panel).not_to_contain_text("SIM-REPLACED-INVERTER")
    expect(item(page, "sim-port-one")).to_have_attribute("aria-level", "1")


def test_dongle_downlinks_use_shared_tree_labels_and_keep_each_battery_parent(browser_page):
    body = payload()
    logger = next(node for node in body['nodes'] if node['id'] == 'sim-logger')
    logger['type'] = 'DONGLE'
    tree = body['equipment_hierarchy']['roots'][0]
    tree['parent_id'] = logger['id']
    body['equipment_hierarchy']['roots'] = [{
        'id': logger['id'], 'parent_id': None, 'port': None, 'children': [tree],
    }]
    body['equipment_hierarchy']['unlinked_ids'] = ['sim-inv2', 'sim-meter']
    page, origin, _ = open_shell(browser_page, body=body)
    expect(header(page, 'sim-logger').locator('strong')).to_have_text('Data logger 1')
    expect(header(page, 'sim-inv1').locator('strong')).to_have_text('Inverter 1')
    expect(item(page, 'sim-logger')).to_have_attribute('aria-level', '1')
    expect(item(page, 'sim-inv1')).to_have_attribute('aria-level', '2')
    expect(item(page, 'sim-bank')).to_have_attribute('aria-level', '3')
    expect(item(page, 'sim-port-one')).to_have_attribute('aria-level', '4')
    item(page, 'sim-logger').focus()
    item(page, 'sim-logger').press('ArrowRight')
    expect(item(page, 'sim-inv1')).to_be_focused()
    item(page, 'sim-inv1').press('Enter')
    expect(page.locator('.system-topology-inspector h3')).to_have_text('Inverter 1')
    expect(page.locator('.system-link-path')).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []
