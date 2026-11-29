"""Synthetic topology visuals, truthful links, keyboard and narrow layouts."""

from datetime import datetime, timedelta, timezone

from conftest import login
from playwright.sync_api import expect


def open_topology(page, origin, edges=None):
    now = datetime.now(timezone.utc)
    nodes = [
        {"id": "sim-a", "name": "SIM Inverter A", "type": "INVERTER", "serial": "SIM-A",
         "model": "SIM Hybrid", "brand": "SIMULATOR", "status": "UNKNOWN", "power_kw": None},
        {"id": "sim-b", "name": "SIM Meter B", "type": "METER", "serial": "SIM-B",
         "model": "SIM Meter", "brand": "SIMULATOR", "status": "UNKNOWN", "power_kw": 0,
         "reading_channels": {"power_kw": {"quality": "GOOD", "source_timestamp": now.isoformat(),
                                           "valid_until": (now + timedelta(seconds=300)).isoformat()}}},
        {"id": "sim-c", "name": "SIM Battery C", "type": "BATTERY", "serial": "SIM-C",
         "status": "UNKNOWN", "power_kw": None},
    ]
    page.route("**/topology-detail", lambda route: route.fulfill(json={
        "site": {"name": "SIM Plant"}, "nodes": nodes, "edges": edges or [], "records": [],
    }))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#topology/main")
    expect(page.locator(".system-topology")).to_be_visible()
    expect(page.locator('[role="tablist"]:empty')).to_have_count(0)


def test_equipment_inventory_selection_search_and_missing_links(browser_page):
    page, origin = browser_page
    open_topology(page, origin)
    expect(page.locator(".system-equipment-card")).to_have_count(3)
    page.locator('.system-equipment-card[data-device-id="sim-b"]').press("Space")
    expect(page.locator(".system-topology-inspector h3")).to_have_text("SIM Meter B")
    expect(page.locator(".system-topology-inspector")).to_contain_text("0 kW")
    page.get_by_label("Find equipment", exact=True).fill("SIM-A")
    expect(page.locator(".system-equipment-card")).to_have_count(1)
    expect(page.locator(".system-topology-inspector h3")).to_have_text("SIM Inverter A")
    page.get_by_role("button", name="Connections", exact=True).click()
    expect(page.get_by_role("heading", name="No recorded connections", exact=True)).to_be_visible()
    expect(page.locator(".system-link-path")).to_have_count(0)
    for width in (1126, 430):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []


def test_recorded_links_have_separate_lanes_no_assumed_ac_or_direction(browser_page):
    page, origin = browser_page
    open_topology(page, origin, [
        {"source": "sim-a", "target": "sim-b"},
        {"source": "sim-c", "target": "sim-a", "connection": "DC"},
        {"source": "foreign-site", "target": "sim-a", "connection": "AC"},
    ])
    page.get_by_role("button", name="Connections", exact=True).click()
    expect(page.locator(".system-link-path")).to_have_count(2)
    expect(page.locator(".system-link-diagram")).to_contain_text("Type not recorded")
    expect(page.locator(".system-link-diagram")).not_to_contain_text("AC")
    assert page.locator(".system-link-path").evaluate_all("els => new Set(els.map(el => el.getAttribute('d'))).size") == 2
    assert page.locator(".system-link-path").evaluate_all("els => els.every(el => !el.hasAttribute('marker-end'))")
    svg = page.locator(".system-link-diagram")
    page.get_by_role("button", name="Zoom in diagram", exact=True).click()
    assert float(svg.get_attribute("width")) > 760
    page.get_by_role("button", name="Fit diagram", exact=True).click()
    assert float(svg.get_attribute("width")) <= 760
    page.locator('.system-link-node[data-device-id="sim-c"]').press("Space")
    expect(page.locator(".system-topology-inspector h3")).to_have_text("SIM Battery C")
    expect(page.locator(".system-link-path")).to_have_count(1)
    page.set_viewport_size({"width": 430, "height": 900})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_topology_equipment_details_remain_reachable(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#topology/main")
    expect(page.locator(".system-equipment-card").first).to_be_visible()
    page.get_by_role("button", name="Open equipment details", exact=True).click()
    expect(page.get_by_role("dialog")).to_be_visible()


def test_saved_record_dialog_reuses_separate_connection_lanes(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    fleet = page.request.get(origin + "/api/fleet").json()
    first = fleet["devices"][0]
    peer = {**first, "id": "SIM-PEER", "name": "SIM peer device"}
    fleet["devices"].append(peer)
    page.route("**/api/fleet", lambda route: route.fulfill(json=fleet))

    def workbench(route):
        body = route.fetch().json()
        body["topology"] = [{"id": "SIM-LINK", "name": "SIM wiring record", "site_id": first["site_id"],
                             "edges": [{"source": first["id"], "target": peer["id"], "connection": "RS485"}], "notes": ""}]
        route.fulfill(json=body)

    page.route("**/api/workbench", workbench)
    page.goto(origin + "/#devices/topology")
    page.reload()
    page.get_by_role("row").filter(has_text="SIM wiring record").get_by_role("button", name="View details", exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog.locator(".system-link-path")).to_have_count(1)
    expect(dialog.locator(".system-link-node")).to_have_count(2)
    expect(dialog.locator(".system-link-diagram")).to_contain_text("RS485")
    expect(dialog.locator(".topology-svg")).to_have_count(0)
