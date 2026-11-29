"""Mounted system reading refresh; synthetic APIs/frames/socket, no live services.

Authored for the consolidated run. Import actual view modules with controlled
local GET promises, then cover the real shared workspace READY bridge separately.
"""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import login
from playwright.sync_api import expect


def snapshots(power=0, soc=54, vendor_power=2.5):
    now = datetime.now(UTC)
    source = (now - timedelta(seconds=2)).isoformat()
    deadline = (now + timedelta(seconds=300)).isoformat()
    channel = {"quality": "GOOD", "source_timestamp": source, "valid_until": deadline}
    receipt = {"received_at": now.isoformat(), "receipt_valid_until": deadline,
               "receipt_expired": False, "source_timestamp": source,
               "measurement_valid_until": deadline, "measurement_fresh": True,
               "source_clock_state": "CURRENT"}
    topology = {
        "site": {"id": "SIM-SITE-0", "name": "Synthetic plant"},
        "nodes": [
            {"id": "sim-inv1", "site_id": "SIM-SITE-0", "type": "INVERTER",
             "name": "SIM inverter one", "serial": "INV1", "status": "UNKNOWN",
             "power_kw": power, "soc_pct": soc,
             "reading_channels": {"power_kw": channel, "soc_pct": channel}},
            {"id": "sim-inv2", "site_id": "SIM-SITE-0", "type": "INVERTER",
             "name": "SIM inverter two", "serial": "INV2", "status": "UNKNOWN",
             "power_kw": None, "soc_pct": soc,
             "reading_channels": {"soc_pct": channel},
             "vendor_report": {"ac_kw": vendor_power}, "vendor_receipt": receipt},
            {"id": "sim-bat", "site_id": "SIM-SITE-0", "type": "BATTERY",
             "name": "SIM battery", "serial": "BAT1", "status": "UNKNOWN"},
        ],
        "edges": [{"source": "sim-inv1", "target": "sim-inv2", "connection": "RS485"},
                  {"source": "sim-bat", "target": "sim-inv2", "connection": "DC"}],
        "records": [{"id": "SIM-REC"}], "validation": {},
    }
    map_data = {"plants": [
        {"id": "SIM-SITE-0", "name": "SIM North", "vendor": "SIMULATOR", "status": "NORMAL",
         "latitude": 21.03, "longitude": 105.85, "current_power_kw": power,
         "power_source": "CANONICAL", "power_reading": channel,
         "today_yield_kwh": 12, "yield_source": "CANONICAL", "alert_count": 0},
        {"id": "SIM-SITE-1", "name": "SIM South", "vendor": "SIMULATOR", "status": "NORMAL",
         "latitude": 10.78, "longitude": 106.7, "current_power_kw": vendor_power,
         "power_source": "VENDOR_REPORTED", "power_reading": receipt,
         "today_yield_kwh": 24, "yield_source": "VENDOR_REPORTED", "vendor_reading": dict(receipt),
         "alert_count": 1},
    ]}
    return {"topology": topology, "map": map_data}


def words(lang):
    return ({"find": "Tìm thiết bị", "type": "Loại thiết bị", "connections": "Kết nối",
             "viewing": "Thiết bị đang xem", "plant": "Tìm nhà máy", "vendor": "Hãng",
             "status": "Trạng thái", "zoom": "Phóng to bản đồ", "background": "Nền bản đồ"}
            if lang == "vi" else
            {"find": "Find equipment", "type": "Equipment type", "connections": "Connections",
             "viewing": "Viewing equipment", "plant": "Find a plant", "vendor": "Vendor",
             "status": "Status", "zoom": "Zoom in map", "background": "Map background"})


def open_view(browser_page, kind="topology", lang="en", width=1440, provider="offline"):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    page.route("**/system-mounted-fixture", lambda route: route.fulfill(
        content_type="text/html", body='<!doctype html><html><head><meta name="viewport" '
        'content="width=device-width, initial-scale=1"><link rel="stylesheet" '
        'href="/static/app.css"></head><body></body></html>'))
    frame_loads = []

    def frame(route):
        frame_loads.append(route.request.url)
        route.fulfill(content_type="text/html", body="<!doctype html><p>SIMULATED MAP FRAME</p>")

    page.route("https://www.google.com/maps/embed/**", frame)
    page.route("https://www.openstreetmap.org/export/embed.html?**", frame)
    page.goto(origin + "/system-mounted-fixture")
    page.set_default_timeout(5000)
    page.clock.install()
    page.evaluate("""async ({kind,lang,provider,snapshots}) => {
      const {setLanguage} = await import('/static/i18n.js');setLanguage(lang);
      document.documentElement.lang=lang;
      const {renderTopologyWorkspace}=await import('/static/topology-view.js');
      const {renderGisMapWorkspace}=await import('/static/gis-map.js');
      const e=(tag,text='',cls='')=>{
        const n=document.createElement(tag);if(text instanceof Node)n.append(text);else n.textContent=text;
        n.className=cls;return n;
      };
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children.filter(c=>c!=null));return n;};
      const ui={e,div,p:(text,cls='muted')=>e('p',text,cls),
        btn:(text,action,cls='')=>{const n=e('button',text,cls);n.type='button';n.onclick=action;return n;},
        badge:text=>e('span',text,'badge'),card:(title,...children)=>div('card',e('h2',title),...children),
        input:(type='text',value='')=>{const n=e('input');n.type=type;n.value=value;return n;},
        select:(options,value)=>{const n=e('select');options.forEach(([id,label])=>{
          const o=e('option',label);o.value=id;n.append(o);
        });if(value!=null)n.value=value;return n;},
        field:(label,control)=>{control.setAttribute('aria-label',label);const n=e('label','','field');n.append(e('span',label),control);return n;},
        table:(headers,rows)=>{const n=e('table'),head=e('thead'),body=e('tbody'),tr=e('tr');
          tr.append(...headers.map(h=>e('th',h)));head.append(tr);rows.forEach(values=>{
            const row=e('tr');row.append(...values.map(v=>e('td',v)));body.append(row);
          });n.append(head,body);return div('table-scroll',n);},
        admin:()=>true,deviceDetail:id=>window.detailIds.push(id),siteForm:()=>{},go:()=>{},
        render:()=>{throw new Error('Mounted refresh must not render the workspace');},
      };
      ui.state={epoch:1,site:kind==='topology'?'SIM-SITE-0':'',page:kind==='topology'?'topology':'plants',
        section:kind==='topology'?'main':'map',tab:'',me:{user:{id:'SIM-USER',role:'admin',site_ids:['*']}},
        fleet:{sites:snapshots.map.plants,devices:snapshots.topology.nodes}};
      ui.sites=()=>ui.state.fleet.sites.filter(s=>!ui.state.site||s.id===ui.state.site);
      window.systemUI=ui;window.systemSnapshots=snapshots;window.systemRequests=[];window.detailIds=[];
      let boot=true;
      ui.api=(path,body)=>{
        const call={path,method:body===undefined?'GET':'POST'};window.systemRequests.push(call);
        if(boot){
          if(path==='/maps/config')return Promise.resolve({provider,configured:true,browser_key:'SIMULATED-KEY'});
          return Promise.resolve(structuredClone(path.endsWith('/topology-detail')?snapshots.topology:snapshots.map));
        }
        return new Promise((resolve,reject)=>{call.resolve=resolve;call.reject=reject;});
      };
      const root=await(kind==='topology'?renderTopologyWorkspace(ui):renderGisMapWorkspace(ui));
      window.systemRoot=root;document.body.replaceChildren(root);boot=false;
      window.initialSystemReads=window.systemRequests.length;
      window.emitSystem=packet=>document.dispatchEvent(new CustomEvent('solar-readings-ready',{detail:packet}));
      window.resolveSystem=({value,index=-1})=>window.systemRequests.at(index).resolve(structuredClone(value));
      window.saveMounted=()=>{window.mountedNodes={root,search:root.querySelector('input[type=search]'),
        body:root.querySelector('.system-topology-body'),inspector:root.querySelector('.system-topology-inspector'),
        source:root.querySelector('.system-topology-source'),records:root.querySelector('.system-topology-records'),
        directory:root.querySelector('.map-site-list'),selected:root.querySelector('.map-site-button[aria-pressed=true]'),
        provenance:root.querySelector('.map-provenance'),map:root.querySelector('.map-canvas > *'),
        frame:root.querySelector('.map-canvas iframe'),diagram:root.querySelector('.system-link-diagram')};};
    }""", {"kind": kind, "lang": lang, "provider": provider, "snapshots": snapshots()})
    return page, page.locator(".system-topology" if kind == "topology" else ".map-workspace-root"), frame_loads


def emit(page, packet=None):
    page.evaluate("packet=>window.emitSystem(packet)", packet or {
        "type": "changes", "changes": [{"site_id": "SIM-SITE-0", "topic": "telemetry"}]})


def drain(page):
    page.clock.run_for(1001)


def read_count(page):
    return page.evaluate("window.systemRequests.length-window.initialSystemReads")


def deliver(page, value, index=-1):
    page.evaluate("window.resolveSystem", {"value": value, "index": index})


def assert_local_gets(page, kind):
    requests = page.evaluate("window.systemRequests.slice(window.initialSystemReads).map(({path,method})=>({path,method}))")
    path = "/sites/SIM-SITE-0/topology-detail" if kind == "topology" else "/fleet/map-data"
    assert all(call == {"path": path, "method": "GET"} for call in requests)


@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_topology_ready_updates_normalized_and_vendor_values_without_teardown(browser_page, lang, width):
    page, panel, _ = open_view(browser_page, lang=lang, width=width)
    text = words(lang)
    page.get_by_label(text["type"], exact=True).select_option("inverter")
    search = page.get_by_label(text["find"], exact=True)
    search.fill("INV")
    page.locator('.system-equipment-card[data-device-id="sim-inv2"]').click()
    panel.locator(".system-topology-source summary").click()
    panel.locator(".system-topology-records summary").first.click()
    search.focus()
    page.evaluate("window.saveMounted()")
    emit(page, {"type": "ready"})
    drain(page)
    assert read_count(page) == 1
    deliver(page, snapshots(power=7, soc=66, vendor_power=0)["topology"])
    expect(panel.locator(".system-topology-inspector")).to_contain_text("66 %")
    expect(panel.locator('.system-equipment-card[data-device-id="sim-inv1"]')).to_contain_text("7 kW")
    selected = panel.locator('.system-equipment-card[data-device-id="sim-inv2"]')
    expect(selected).to_contain_text("0 kW")
    expect(selected).to_have_attribute("aria-pressed", "true")
    expect(search).to_have_value("INV")
    expect(search).to_be_focused()
    expect(page.get_by_label(text["type"], exact=True)).to_have_value("inverter")
    assert page.evaluate("""Object.entries({root:'.system-topology',body:'.system-topology-body',
      inspector:'.system-topology-inspector',source:'.system-topology-source',records:'.system-topology-records'})
      .every(([key,selector])=>window.mountedNodes[key]===document.querySelector(selector))""")
    assert panel.locator(".system-topology-source").evaluate("n=>n.open")
    assert panel.locator(".system-topology-records").first.evaluate("n=>n.open")
    page.clock.run_for(30001)
    assert read_count(page) == 1
    assert_local_gets(page, "topology")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


def test_topology_connections_zoom_selector_and_keyboard_focus_stay_mounted(browser_page):
    page, panel, _ = open_view(browser_page)
    page.locator('.system-equipment-card[data-device-id="sim-inv2"]').click()
    page.get_by_role("button", name="Connections", exact=True).click()
    page.get_by_role("button", name="Zoom in diagram", exact=True).click()
    diagram = panel.locator(".system-link-diagram")
    width = diagram.get_attribute("width")
    node = panel.locator('.system-link-node[data-device-id="sim-inv2"]').first
    node.focus()
    page.evaluate("window.saveMounted()")
    emit(page)
    drain(page)
    deliver(page, snapshots(power=8)["topology"])
    expect(page.get_by_label("Viewing equipment", exact=True)).to_have_value("sim-inv2")
    expect(diagram).to_have_attribute("width", width)
    expect(node).to_be_focused()
    expect(panel.locator(".system-link-path")).to_have_count(2)
    assert page.evaluate("window.mountedNodes.diagram===document.querySelector('.system-link-diagram')")
    assert_local_gets(page, "topology")


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_ready_scope_bursts_and_superseded_response_are_bounded(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    for packet in [{"type": "heartbeat"}, {"type": "changes", "changes": [
        {"site_id": "FOREIGN-SITE", "topic": "telemetry"}]},
        {"type": "changes", "changes": [{"site_id": "SIM-SITE-0", "topic": "schedules"}]}]:
        emit(page, packet)
    drain(page)
    assert read_count(page) == 0
    page.evaluate("""()=>{for(let i=0;i<30;i++)window.emitSystem({type:'changes',
      changes:[{site_id:'SIM-SITE-0',topic:'telemetry'}]});}""")
    drain(page)
    assert read_count(page) == 1
    emit(page, {"type": "reset"})
    deliver(page, snapshots(power=99)[kind])
    expect(panel).not_to_contain_text("99 kW")
    drain(page)
    assert read_count(page) == 2
    deliver(page, snapshots(power=6)[kind])
    expect(panel).to_contain_text("6 kW")
    page.clock.run_for(45001)
    assert read_count(page) == 2
    assert_local_gets(page, kind)


@pytest.mark.parametrize("provider", ["offline", "google", "osm"])
@pytest.mark.parametrize("lang,width", [("en", 1440), ("vi", 390)])
def test_map_readings_keep_provider_camera_filters_directory_and_disclosures(browser_page, provider, lang, width):
    page, panel, frame_loads = open_view(browser_page, kind="map", lang=lang, width=width, provider=provider)
    text = words(lang)
    panel.locator('.map-site-button[data-site-id="SIM-SITE-1"]').click()
    search = page.get_by_label(text["plant"], exact=True)
    search.fill("South")
    page.get_by_label(text["vendor"], exact=True).select_option("SIMULATOR")
    page.get_by_label(text["status"], exact=True).select_option("WARNING")
    panel.locator(".map-provenance summary").click()
    panel.locator(".map-workspace-help summary").click()
    if provider == "offline":
        page.get_by_role("button", name=text["zoom"], exact=True).click()
        panel.locator(".geographic-map").press("ArrowRight")
        panel.locator(".map-layers summary").click()
        camera = panel.locator(".geographic-map").get_attribute("viewBox")
    else:
        if provider == "google":
            page.get_by_label(text["background"], exact=True).select_option("satellite")
        panel.locator(".google-map-help summary").click()
        camera = panel.locator("iframe").get_attribute("src")
        expect(panel.locator("iframe")).to_be_visible()
        expect(page.frame_locator(".map-canvas iframe").get_by_text("SIMULATED MAP FRAME", exact=True)).to_be_visible()
    page.evaluate("window.saveMounted()")
    search.fill("South ")
    # A local keystroke with the same map target must not reload the provider.
    assert page.evaluate("window.mountedNodes.map===document.querySelector('.map-canvas > *')")
    panel.locator(".map-provenance summary").click()
    search.focus()
    page.evaluate("window.saveMounted()")
    loads_before = len(frame_loads)
    emit(page, {"type": "changes", "changes": [{"site_id": "SIM-SITE-1", "topic": "telemetry"}]})
    drain(page)
    assert read_count(page) == 1
    deliver(page, snapshots(vendor_power=9)["map"])
    expect(panel.locator(".map-detail-metrics")).to_contain_text("9 kW")
    expect(panel.locator(".map-detail-metrics")).to_contain_text("24 kWh")
    expect(panel.locator(".map-site-reading")).to_contain_text("9 kW")
    expect(search).to_have_value("South ")
    expect(search).to_be_focused()
    expect(page.get_by_label(text["vendor"], exact=True)).to_have_value("SIMULATOR")
    expect(page.get_by_label(text["status"], exact=True)).to_have_value("WARNING")
    expect(panel.locator('.map-site-button[data-site-id="SIM-SITE-1"]')).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("""Object.entries({root:'.map-workspace-root',directory:'.map-site-list',
      selected:'.map-site-button[aria-pressed=true]',provenance:'.map-provenance',map:'.map-canvas > *'})
      .every(([key,selector])=>window.mountedNodes[key]===document.querySelector(selector))""")
    assert panel.locator(".map-provenance").evaluate("n=>n.open")
    assert panel.locator(".map-workspace-help").evaluate("n=>n.open")
    if provider == "offline":
        expect(panel.locator(".geographic-map")).to_have_attribute("viewBox", camera)
        assert panel.locator(".map-layers").evaluate("n=>n.open")
    else:
        expect(panel.locator("iframe")).to_have_attribute("src", camera)
        assert page.evaluate("window.mountedNodes.frame===document.querySelector('.map-canvas iframe')")
        assert panel.locator(".google-map-help").evaluate("n=>n.open")
        assert len(frame_loads) == loads_before
    page.clock.run_for(30001)
    assert read_count(page) == 1
    assert_local_gets(page, "map")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_mounted_refresh_retires_on_scope_aba_and_disconnect(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    emit(page, {"type": "ready"})
    drain(page)
    page.evaluate("""()=>{const s=window.systemUI.state,site=s.site;
      s.site='OTHER-SCOPE';++s.epoch;s.site=site;++s.epoch;}""")
    deliver(page, snapshots(power=99, vendor_power=99)[kind])
    expect(panel).to_be_hidden()
    expect(panel).not_to_contain_text("99 kW")
    emit(page, {"type": "ready"})
    page.clock.run_for(30001)
    assert read_count(page) == 1
    page.evaluate("document.body.replaceChildren(document.createElement('main'))")
    emit(page, {"type": "reset"})
    page.clock.run_for(30001)
    assert read_count(page) == 1
    assert_local_gets(page, kind)


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_disconnected_route_discards_inflight_response_and_owns_no_listener(browser_page, kind):
    page, _, _ = open_view(browser_page, kind=kind)
    emit(page)
    drain(page)
    page.evaluate("""()=>{const next=document.createElement('main');next.textContent='SIM NEXT ROUTE';
      document.body.replaceChildren(next);}""")
    deliver(page, snapshots(power=99, vendor_power=99)[kind])
    emit(page, {"type": "ready"})
    page.clock.run_for(60001)
    expect(page.locator("body")).to_have_text("SIM NEXT ROUTE")
    assert read_count(page) == 1
    assert_local_gets(page, kind)


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_transport_error_is_human_and_recovery_is_event_driven_not_polling(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    emit(page)
    drain(page)
    page.evaluate("window.systemRequests.at(-1).reject(Object.assign(new Error('SIM_PRIVATE_NATIVE_CODE'),{status:503}))")
    expect(panel).to_contain_text("Readings could not update")
    expect(panel).not_to_contain_text("SIM_PRIVATE_NATIVE_CODE")
    expect(panel).to_contain_text("0 kW")
    page.clock.run_for(45001)
    assert read_count(page) == 1
    emit(page, {"type": "ready"})
    drain(page)
    deliver(page, snapshots(power=4)[kind])
    expect(panel).to_contain_text("4 kW")
    expect(panel).not_to_contain_text("Readings could not update")
    assert read_count(page) == 2
    assert_local_gets(page, kind)


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_authority_revocation_hides_private_snapshot_and_stops_refresh(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    emit(page)
    drain(page)
    page.evaluate("""window.systemRequests.at(-1).reject(Object.assign(new Error('SIM_AUTHORITY'),
      {status:409,code:'session_authority_changed'}))""")
    expect(panel).to_be_hidden()
    emit(page)
    page.clock.run_for(30001)
    assert read_count(page) == 1


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_visibility_recovery_discards_hidden_response_and_keeps_focused_filter(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    search = panel.locator('input[type="search"]')
    search.fill("SIM")
    search.focus()
    page.evaluate("window.saveMounted()")
    emit(page)
    drain(page)
    page.evaluate("""Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});
      document.dispatchEvent(new Event('visibilitychange'));""")
    deliver(page, snapshots(power=99)[kind])
    expect(panel).not_to_contain_text("99 kW")
    page.clock.run_for(30001)
    assert read_count(page) == 1
    page.evaluate("""Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});
      document.dispatchEvent(new Event('visibilitychange'));""")
    drain(page)
    assert read_count(page) == 2
    deliver(page, snapshots(power=3)[kind])
    expect(panel).to_contain_text("3 kW")
    expect(search).to_be_focused()
    expect(search).to_have_value("SIM")
    assert page.evaluate("window.mountedNodes.search===document.activeElement")
    assert_local_gets(page, kind)


@pytest.mark.parametrize("kind", ["topology", "map"])
def test_received_snapshot_does_not_renew_source_deadline_or_retain_missing_power(browser_page, kind):
    page, panel, _ = open_view(browser_page, kind=kind)
    # Deliver the original source clock, with a short source deadline. Neither
    # the local GET nor receipt display may grant another freshness interval.
    value = snapshots(power=5)[kind]
    short_deadline = page.evaluate("new Date(Date.now()+4000).toISOString()")
    if kind == "topology":
        value["nodes"][0]["reading_channels"]["power_kw"]["valid_until"] = short_deadline
    else:
        value["plants"][0]["power_reading"]["valid_until"] = short_deadline
    emit(page)
    drain(page)
    deliver(page, value)
    expect(panel.get_by_text("5 kW", exact=True).first).to_be_visible()
    page.clock.run_for(5001)
    # Another independent device still reports 2.5 kW. Substring matching that
    # value must not falsely report a failure of the 5 kW source deadline.
    expect(panel.get_by_text("5 kW", exact=True)).to_have_count(0)
    assert read_count(page) == 1
    missing = snapshots()[kind]
    if kind == "topology":
        missing["nodes"][0].update(power_kw=None, reading_channels={}, vendor_report=None, vendor_receipt=None)
    else:
        missing["plants"][0].update(current_power_kw=None, power_reading=None)
    emit(page)
    drain(page)
    deliver(page, missing)
    expect(panel).not_to_contain_text("0 kW")
    assert read_count(page) == 2
    assert_local_gets(page, kind)


def test_map_missing_authorized_site_retires_instead_of_retaining_old_private_directory(browser_page):
    page, panel, _ = open_view(browser_page, kind="map")
    emit(page)
    drain(page)
    deliver(page, {"plants": []})
    expect(panel).to_be_hidden()
    emit(page, {"type": "reset"})
    page.clock.run_for(30001)
    assert read_count(page) == 1


def test_map_accepts_new_vendor_discovery_without_resetting_search(browser_page):
    page, panel, _ = open_view(browser_page, kind="map")
    search = panel.locator('input[type="search"]')
    search.fill("Solar")
    search.focus()
    emit(page, {"type": "changes", "changes": [{"site_id": "SVE-PLANT", "topic": "plants"}]})
    drain(page)
    next_snapshot = snapshots()["map"]
    next_snapshot["plants"].append({"id": "SVE-PLANT", "name": "Solar SVE", "vendor": "SVE"})
    deliver(page, next_snapshot)
    expect(panel.locator('.map-site-button[data-site-id="SVE-PLANT"]')).to_be_visible()
    expect(panel.get_by_label("Vendor", exact=True).locator('option[value="SVE"]')).to_have_count(1)
    expect(search).to_have_value("Solar")
    expect(search).to_be_focused()


def test_map_does_not_treat_receipt_clock_as_generation_source_clock(browser_page):
    page, panel, _ = open_view(browser_page, kind="map")
    panel.locator('.map-site-button[data-site-id="SIM-SITE-1"]').click()
    metrics = panel.locator(".map-detail-metrics")
    expect(metrics).to_contain_text("24 kWh")
    next_snapshot = snapshots()["map"]
    next_snapshot["plants"][1]["vendor_reading"].pop("source_timestamp")
    emit(page, {"type": "changes", "changes": [{"site_id": "SIM-SITE-1", "topic": "telemetry"}]})
    drain(page)
    deliver(page, next_snapshot)
    expect(metrics).not_to_contain_text("24 kWh")
    expect(metrics).to_contain_text("2.5 kW")


def test_topology_discovery_adds_equipment_without_replacing_search(browser_page):
    page, panel, _ = open_view(browser_page)
    search = panel.locator('input[type="search"]')
    search.fill("INV")
    search.focus()
    next_snapshot = snapshots()["topology"]
    next_snapshot["nodes"].append({**next_snapshot["nodes"][0], "id": "new-inverter", "serial": "INV3"})
    emit(page, {"type": "changes", "changes": [{"site_id": "SIM-SITE-0", "topic": "devices"}]})
    drain(page)
    deliver(page, next_snapshot)
    expect(panel.locator('[data-device-id="new-inverter"]')).to_be_visible()
    expect(search).to_have_value("INV")
    expect(search).to_be_focused()


@pytest.mark.parametrize("packet", [
    {"type": "ready", "cadence_seconds": 2},
    {"type": "changes", "cursor": 2, "changes": [{"site_id": "SIM-SITE-0", "topic": "telemetry"}]},
    {"type": "reset", "cursor": 2, "reason": "client_catchup_required"},
])
def test_workspace_socket_ready_bridge_reaches_mounted_topology_without_render(browser_page, packet):
    page, origin = browser_page
    page.add_init_script("""window.fixtureSockets=[];window.WebSocket=class {
      constructor(url){this.url=String(url);window.fixtureSockets.push(this);
        queueMicrotask(()=>this.onopen?.({}));}
      close(){this.onclose?.({code:1000});}send(){}
    };""")
    current = [snapshots()["topology"]]
    reads = []

    def topology(route):
        reads.append(route.request.method)
        route.fulfill(json=current[0])

    page.route("**/topology-detail", topology)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#topology/main")
    panel = page.locator(".system-topology")
    expect(panel).to_be_visible()
    search = page.get_by_label("Find equipment", exact=True)
    search.fill("INV1")
    search.focus()
    page.evaluate("window.originalTopology=document.querySelector('.system-topology');window.originalSearch=document.activeElement")
    page.clock.install()
    count = len(reads)
    current[0] = snapshots(power=11)["topology"]
    page.evaluate("""window.fixtureSockets.at(-1).onmessage({data:JSON.stringify({type:'heartbeat',cursor:1})})""")
    drain(page)
    assert len(reads) == count
    page.evaluate("packet=>window.fixtureSockets.at(-1).onmessage({data:JSON.stringify(packet)})", packet)
    drain(page)
    expect(panel.locator(".system-equipment-card")).to_contain_text("11 kW")
    expect(search).to_be_focused()
    expect(search).to_have_value("INV1")
    assert len(reads) == count + 1 and all(method == "GET" for method in reads)
    assert page.evaluate("window.originalTopology===document.querySelector('.system-topology')&&window.originalSearch===document.activeElement")
    page.clock.run_for(30001)
    assert len(reads) == count + 1
    assert page.request.get(origin + "/api/commands").json() == []
