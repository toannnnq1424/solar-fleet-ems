"""Scoped sidebar contracts; all local-agent writes are intercepted, never polled live."""

import pytest
from conftest import login
from playwright.sync_api import expect


def test_inventory_filters_survive_tab_return_and_clear_in_both_views(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#devices/main")
    search = page.get_by_label("Find equipment", exact=True)
    search.fill("not-a-fixture-device")
    expect(page.locator("#content")).to_contain_text("No devices match your filters.")
    page.get_by_role("button", name="Cards", exact=True).click()
    expect(page.get_by_role("button", name="Cards", exact=True)).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="Equipment software", exact=True).click()
    expect(page.get_by_role("button", name="Open maintenance records", exact=True)).to_be_visible()
    page.get_by_role("button", name="Device Inventory", exact=True).click()
    expect(search).to_have_value("not-a-fixture-device")
    expect(page.get_by_role("button", name="Cards", exact=True)).to_have_attribute("aria-pressed", "true")
    page.get_by_role("button", name="Clear filters", exact=True).click()
    expect(search).to_have_value("")
    expect(page.locator(".plant-visual-card")).to_have_count(1)
    page.get_by_role("button", name="Table", exact=True).click()
    expect(page.get_by_role("button", name="Cards", exact=True)).to_have_attribute("aria-pressed", "false")
    expect(page.locator("#content tbody tr")).to_have_count(1)
    search.fill("not-a-fixture-device")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-1")
    expect(search).to_have_value("")
    expect(page.locator("#content")).not_to_contain_text("No devices match your filters.")


def test_empty_inventory_distinguishes_unknown_counts_and_has_source_action(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.route("**/api/fleet/devices-overview*", lambda route: route.fulfill(json={
        "devices": [], "summary": {"total_devices": 0, "warning_count": 0},
    }))
    page.goto(origin + "/#devices/main")
    kpis = page.locator(".overview-kpis")
    expect(kpis.locator(".fact").filter(has_text="Connected Online")).to_contain_text("—")
    expect(kpis.locator(".fact").filter(has_text="Active Warnings")).to_contain_text("0")
    expect(page.locator("#content")).to_contain_text("No devices in the selected scope.")
    page.get_by_role("button", name="Open data sources", exact=True).click()
    expect(page.get_by_role("tab", name="Sources", exact=True)).to_have_attribute("aria-selected", "true")


def test_health_failure_is_visible_and_retry_preserves_measured_zero(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    endpoint = "**/api/devices/*/battery-health"
    page.route(endpoint, lambda route: route.fulfill(status=503, json={"detail": "fixture_health_unavailable"}))
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Health & Reliability", exact=True).click()
    expect(page.locator("#content [role=alert]")).to_contain_text("Could not load equipment health.")
    page.unroute(endpoint)
    page.route(endpoint, lambda route: route.fulfill(json={
        "soh_percent": 0, "operating_temp_c": 0, "observed_window_equivalent_cycles": 0,
        "window_start": "2026-10-01T00:00:00Z", "window_end": "2026-10-08T00:00:00Z",
        "source_timestamps": {"soh_percent": "2026-10-08T00:00:00Z"},
        "warranty_status": "UNVERIFIED",
    }))
    page.get_by_role("button", name="Retry", exact=True).click()
    health = page.locator(".equipment-health-item")
    expect(health.locator(".fact").filter(has_text="Battery health (SOH)").locator("b")).to_have_text("0 %")
    expect(health.locator(".fact").filter(has_text="Cycles in observed window").locator("b")).to_have_text("0")
    expect(health).not_to_contain_text("Expired")
    expect(page.locator("#content [role=alert]")).to_have_count(0)
    expect(page.locator("#content")).not_to_contain_text("Arrhenius")


def test_parameter_failure_keeps_picker_and_recovers_to_explicit_empty_state(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    endpoint = "**/api/devices/*/native-config-groups"
    page.route(endpoint, lambda route: route.fulfill(status=503, json={"detail": "fixture_parameters_unavailable"}))
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Device parameters", exact=True).click()
    expect(page.get_by_label("Equipment parameters to inspect", exact=True)).to_be_visible()
    expect(page.locator("#content [role=alert]")).to_contain_text("Could not load equipment parameters.")
    page.unroute(endpoint)
    page.route(endpoint, lambda route: route.fulfill(json={"groups": []}))
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(page.locator("#content")).to_contain_text("No parameter groups are available for this equipment.")


def test_agent_scope_disabled_state_and_disable_confirmation(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    records = [
        {"device_id": "fixture-disabled", "site_id": "SIM-SITE-0", "enabled": False},
        {"device_id": "fixture-active", "site_id": "SIM-SITE-0", "enabled": True},
        {"device_id": "fixture-other-site", "site_id": "SIM-SITE-1", "enabled": True},
    ]
    writes = []

    def agent(route):
        if route.request.method != "GET":
            writes.append(route.request.url)
            records[1]["enabled"] = False
            route.fulfill(json={"status": "ok"})
        else:
            route.fulfill(json=records)

    page.route("**/api/agent/devices**", agent)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#reports/main/agent")
    expect(page.locator("#content")).not_to_contain_text("fixture-other-site")
    disabled = page.locator("#content tbody tr").filter(has_text="fixture-disabled")
    expect(disabled).to_contain_text("Polling disabled")
    expect(disabled.get_by_role("button", name="Poll now", exact=True)).to_be_disabled()
    page.get_by_role("button", name="Disable polling", exact=True).click()
    expect(page.locator("#dialog")).to_contain_text("Its record and collected data are retained.")
    page.get_by_role("button", name="Cancel", exact=True).click()
    assert writes == []
    page.get_by_role("button", name="Disable polling", exact=True).click()
    page.locator("#dialog").get_by_role("button", name="Disable polling", exact=True).click()
    expect(page.locator("#dialog")).not_to_be_visible()
    expect(page.locator("#content tbody tr").filter(has_text="fixture-active")).to_contain_text("Polling disabled")
    assert len(writes) == 1 and writes[0].endswith("/fixture-active/delete")


@pytest.mark.parametrize("transport,port", [("goodwe_udp", "8899"), ("solarman_v5", "8899")])
def test_local_transport_form_matches_existing_api_without_hardware(browser_page, transport, port):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    writes = []

    def agent(route):
        if route.request.method == "POST":
            writes.append(route.request.post_data_json)
            route.fulfill(json={"status": "ok"})
        else:
            route.fulfill(json=[])

    page.route("**/api/agent/devices", agent)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#reports/main/agent")
    page.get_by_role("button", name="Add Local Inverter", exact=True).click()
    dialog = page.locator("#dialog")
    dialog.get_by_label("Device ID", exact=True).fill("fixture-config-only")
    dialog.get_by_label("IP Address / Host", exact=True).fill("192.0.2.1")
    dialog.get_by_label("Transport Protocol", exact=True).select_option(transport)
    expect(dialog.get_by_label("Network Port", exact=True)).to_have_value(port)
    serial = dialog.get_by_label("SOLARMAN logger serial", exact=True)
    if transport == "solarman_v5":
        expect(serial).to_be_visible()
        dialog.get_by_role("button", name="Save", exact=True).click()
        assert writes == []
        serial.fill("12345678")
    else:
        expect(serial).to_be_hidden()
    dialog.get_by_role("button", name="Save", exact=True).click()
    expect(dialog).not_to_be_visible()
    assert len(writes) == 1
    assert writes[0]["transport"] == transport
    assert writes[0]["site_id"] == "SIM-SITE-0"
    assert writes[0]["port"] == int(port)
    assert writes[0]["logger_serial"] == (12345678 if transport == "solarman_v5" else None)


def test_data_source_failure_keeps_navigation_and_recovers(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    endpoint = "**/api/data-sources?**"
    page.route(endpoint, lambda route: route.fulfill(status=503, json={"detail": "fixture_sources_unavailable"}))
    page.goto(origin + "/#reports/main/sources")
    expect(page.get_by_role("tab", name="Sources", exact=True)).to_have_attribute("aria-selected", "true")
    expect(page.locator("#content [role=alert]")).to_contain_text("Could not load data sources.")
    page.unroute(endpoint)
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(page.get_by_role("heading", name="Configured data sources", exact=True)).to_be_visible()
    page.get_by_role("tab", name="Sync log", exact=True).click()
    expect(page.locator("#content")).to_contain_text("An empty list does not confirm a successful sync.")


def test_network_empty_profiles_unknown_enrollment_and_shortcuts(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.route("**/api/sites/*/network-status", lambda route: route.fulfill(json={
        "agents": [{"id": "fixture-collector", "enabled": None}], "profiles": [],
    }))
    page.goto(origin + "/#overview/main/network")
    network = page.locator(".network-reference")
    expect(network.get_by_label("Connection profile", exact=True)).to_be_disabled()
    expect(network.locator(".network-topology")).to_contain_text("No connection profiles at this site.")
    expect(network.locator(".network-declared-link")).to_have_count(0)
    row = network.locator("tbody tr").filter(has_text="fixture-collector")
    expect(row).to_contain_text("Unknown")
    expect(row).not_to_contain_text("Disabled")
    expect(network).not_to_contain_text("0 ms")
    network.get_by_role("button", name="Manage vendor accounts", exact=True).click()
    expect(page).to_have_url(origin + "/#settings/main/connections")
    page.goto(origin + "/#overview/main/network")
    network.get_by_role("button", name="Open journal", exact=True).click()
    expect(page).to_have_url(origin + "/#operations/main/journal")
    assert page.request.get(origin + "/api/commands").json() == []


def test_data_sources_use_semantic_connection_colors(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")

    def sources(route):
        response = route.fetch()
        result = response.json()
        result["sources"] = [
            {"name": "Fixture connected cloud", "type": "Cloud", "status": "CONNECTED", "permissions": "READ_ONLY"},
            {"name": "Fixture expired cloud", "type": "Cloud", "status": "STALE", "permissions": "READ_ONLY"},
        ]
        route.fulfill(response=response, json=result)

    page.route("**/api/data-sources?**", sources)
    page.goto(origin + "/#reports/main/sources")
    connected = page.get_by_role("row", name="Fixture connected cloud", exact=False).locator(".badge")
    expired = page.get_by_role("row", name="Fixture expired cloud", exact=False).locator(".badge")
    expect(connected).to_have_class("badge good")
    expect(expired).to_have_class("badge warn")
