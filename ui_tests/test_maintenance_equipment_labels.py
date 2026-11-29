"""Shared maintenance names/types; isolated fixtures, no live account or writes."""

from conftest import login
from playwright.sync_api import expect
from test_battery_port_context import fixture_devices


def test_maintenance_reuses_ordered_port_names_and_family_filter(browser_page):
    page, origin = browser_page
    rows = []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        body["devices"] = fixture_devices(body["devices"][0])
        rows[:] = body["devices"]
        route.fulfill(response=response, json=body)

    def health(route):
        response = route.fetch()
        body = response.json()
        body["items"] = [{"device_id": row["id"], "site_id": row["site_id"],
            "name": row["vendor_id"], "type": row["type"], "state": "NEEDS_ATTENTION",
            "reasons": ["connectivity_or_data_stale", "no_verified_telemetry"],
            "fresh_channels": 0, "verified_channels": 0, "open_incidents": 0,
            "open_work_orders": 0, "firmware": None, "last_seen": None}
            for row in rows]
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet", fleet)
    page.route("**/api/maintenance/health**", health)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#incidents/health")
    cells = page.locator(".maintenance-workspace-root table").first.locator("tbody tr td:first-child button")
    expected = ["Inverter 1", "Inverter 2", "Battery bank · Inverter 1", "Battery bank · Inverter 2",
        "Battery port 1 · Inverter 1", "Battery port 2 · Inverter 1",
        "Battery port 1 · Inverter 2", "Battery port 2 · Inverter 2"]
    expect(cells).to_have_text(expected)
    expect(page.locator("#content")).not_to_contain_text("SQLite")
    expect(page.locator("#content")).not_to_contain_text("Offline or stale data")
    page.get_by_label("Device type", exact=True).select_option("BATTERY")
    expect(cells).to_have_text(expected[2:])
    page.get_by_role("button", name="+ Work order", exact=True).first.click()
    dialog = page.get_by_role("dialog")
    options = dialog.locator("select").filter(has=page.locator('option[value="I1"]')).locator("option")
    expect(options).to_have_count(9)
    labels = options.all_text_contents()
    assert all(labels[index + 1].startswith(name + " · ") for index, name in enumerate(expected))
    page.get_by_role("button", name="Close", exact=True).click()
    assert page.request.get(origin + "/api/commands").json() == []
