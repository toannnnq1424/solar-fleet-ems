"""Mounted equipment views expire without requests or inferred vendor clocks."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_topology_power_soc_expire_while_focused_without_losing_selection(browser_page, language, width):
    page, origin = browser_page
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){this.onclose?.({code:1000});}};")
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    now = datetime.now(timezone.utc)
    measured = now - timedelta(seconds=25)
    channel = {"quality": "GOOD", "source_timestamp": measured.isoformat(),
               "valid_until": (now + timedelta(seconds=5)).isoformat()}
    nodes = [{"id": "SIM-EXPIRE", "site_id": "SIM-SITE-0", "vendor_id": "SIM-001",
              "name": "SIM measurement", "type": "INVERTER", "status": "UNKNOWN", "power_kw": 0,
              "soc_pct": 42, "reading_channels": {"power_kw": channel, "soc_pct": channel}}]
    requests = []
    page.route("**/topology-detail", lambda route: route.fulfill(json={
        "site": {"id": "SIM-SITE-0", "name": "SIM Plant"}, "nodes": nodes, "edges": [], "records": []}))
    page.on("request", lambda request: requests.append((request.method, request.url)))
    page.clock.install(time=now)
    page.goto(origin + "/#topology/main")
    card = page.locator('.system-equipment-card[data-device-id="SIM-EXPIRE"]')
    inspector = page.locator(".system-topology-inspector")
    expect(card).to_contain_text("0 kW")
    expect(inspector).to_contain_text("42 %")
    search = page.get_by_label("Tìm thiết bị" if language == "vi" else "Find equipment", exact=True)
    search.fill("SIM-001")
    count = len(requests)
    page.set_viewport_size({"width": width, "height": 950})
    page.clock.run_for(7000)
    expect(card).not_to_contain_text("0 kW")
    expect(inspector).not_to_contain_text("42 %")
    expect(card).to_contain_text("đã cũ" if language == "vi" else "expired")
    expect(search).to_have_value("SIM-001")
    expect(card).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert len(requests) == count
    assert not [method for method, _ in requests if method == "POST"]
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("metadata", [None, {"quality": "UNVERIFIED"},
                                     {"quality": "GOOD", "source_timestamp": "2026-10-23T12:00:00", "valid_until": "2999-10-23T12:00:00Z"}])
def test_equipment_requires_measurement_deadline_not_just_numeric_value(browser_page, metadata):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.route("**/topology-detail", lambda route: route.fulfill(json={
        "site": {"id": "SIM-SITE-0", "name": "SIM Plant"}, "edges": [], "records": [], "nodes": [
            {"id": "SIM-MISSING", "site_id": "SIM-SITE-0", "name": "SIM missing clock", "type": "INVERTER",
             "power_kw": 999, "soc_pct": 99, "reading_channels": {"power_kw": metadata, "soc_pct": metadata}}]}))
    page.goto(origin + "/#topology/main")
    expect(page.locator(".system-equipment-card")).not_to_contain_text("999 kW")
    expect(page.locator(".system-topology-inspector")).not_to_contain_text("99 %")
    expect(page.locator(".system-equipment-card")).to_contain_text("measurement time missing")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("source", ["CANONICAL", "VENDOR_REPORTED"])
def test_map_power_expires_without_resetting_focused_filter_or_map(browser_page, source):
    page, origin = browser_page
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){this.onclose?.({code:1000});}};")
    login(page, origin, "ui-admin")
    now = datetime.now(timezone.utc)
    meta = {"quality": "GOOD", "source_timestamp": now.isoformat(),
            "valid_until": (now + timedelta(seconds=5)).isoformat()}
    if source == "VENDOR_REPORTED":
        meta.update(measurement_fresh=True, source_clock_state="CURRENT", received_at=now.isoformat(),
                    measurement_valid_until=(now + timedelta(seconds=5)).isoformat(),
                    receipt_valid_until=(now + timedelta(seconds=10)).isoformat(), receipt_expired=False)
    requests = []

    def data(route):
        requests.append(route.request)
        route.fulfill(json={"plants": [{"id": "SIM-SITE-0", "name": "SIM map expiry", "vendor": "SIMULATOR",
            "latitude": 10.5, "longitude": 106.5, "current_power_kw": 0, "power_source": source,
            "power_reading": meta, "status": "UNKNOWN"}]})

    page.route("**/fleet/map-data", data)
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider": "offline", "configured": False}))
    page.clock.install(time=now)
    page.goto(origin + "/#plants/map")
    expect(page.locator(".map-detail-metrics")).to_contain_text("0 kW")
    search = page.get_by_label("Find a plant", exact=True)
    search.fill("map expiry")
    viewport = page.locator(".geographic-map").get_attribute("viewBox")
    count = len(requests)
    page.clock.run_for(7000)
    expect(page.locator(".map-detail-metrics")).not_to_contain_text("0 kW")
    expect(page.locator(".map-site-reading")).not_to_contain_text("0 kW")
    expect(search).to_have_value("map expiry")
    expect(search).to_be_focused()
    expect(page.locator(".geographic-map")).to_have_attribute("viewBox", viewport)
    assert len(requests) == count
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
@pytest.mark.parametrize('has_battery_values', [True, False])
def test_own_battery_inventory_values_expire_without_ac_or_parent_fallback(
    browser_page, language, width, has_battery_values,
):
    page, origin = browser_page
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){}};")
    login(page, origin, 'ui-admin')
    page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
    page.set_viewport_size({'width': width, 'height': 1000})
    now = datetime.now(timezone.utc)
    page.clock.install(time=now)
    reading = {'ac_kw': 999, 'battery_soc_pct': 0 if has_battery_values else None,
               'battery_power_kw': -1.23 if has_battery_values else None}
    receipt = {'received_at': now.isoformat(), 'receipt_expired': False,
               'receipt_valid_until': (now + timedelta(seconds=5)).isoformat()}
    requests = []
    page.route('**/topology-detail', lambda r: r.fulfill(json={
        'site': {'id': 'SIM-SITE-0', 'name': 'Synthetic plant'}, 'edges': [], 'records': [],
        'nodes': [{'id': 'SIM-BAT', 'name': 'Synthetic battery', 'type': 'BAT_SYS',
                   'site_id': 'SIM-SITE-0', 'vendor_id': 'SYNTHETIC-PORT',
                   'vendor_report': reading, 'vendor_receipt': receipt,
                   'power_kw': None, 'soc_pct': None}],
    }))
    page.on('request', lambda req: requests.append((req.method, req.url)))
    page.goto(origin + '/#topology/main')
    card = page.locator('.system-equipment-card[data-device-id="SIM-BAT"]')
    inspector = page.locator('.system-topology-inspector')
    expect(card).not_to_contain_text('999')
    if has_battery_values:
        expect(card).to_contain_text('-1.23 kW')  # Browser region remains en-GB.
        expect(inspector).to_contain_text('0 %')
        expect(card).to_contain_text('Pin · hãng báo cáo' if language == 'vi' else 'Battery · vendor reported')
    else:
        expect(card.locator('.system-equipment-card-foot')).to_contain_text('—')
        expect(inspector).not_to_contain_text('0 %')
    count = len(requests)
    page.clock.run_for(7001)
    expect(card).not_to_contain_text('-1.23 kW')
    expect(card).not_to_contain_text('-1.23 kW')
    expect(inspector).not_to_contain_text('0 %')
    expect(card).not_to_contain_text('999')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert len(requests) == count
    assert not [method for method, _ in requests if method == 'POST']
    assert page.request.get(origin + '/api/commands').json() == []
