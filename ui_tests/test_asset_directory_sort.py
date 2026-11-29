"""Asset sorting against isolated Chromium and an in-memory fixture."""

from datetime import UTC, datetime, timedelta

import pytest
from conftest import login
from playwright.sync_api import expect

NOW = datetime(2026, 11, 28, 12, tzinfo=UTC)


def timestamp(seconds):
    return (NOW + timedelta(seconds=seconds)).isoformat()


def receipt(seconds=600):
    return {"received_at": timestamp(-20), "receipt_valid_until": timestamp(seconds), "receipt_expired": False}


def expect_order(rows, ids, attribute):
    expect(rows).to_have_count(len(ids))
    for index, value in enumerate(ids):
        expect(rows.nth(index)).to_have_attribute(attribute, value)


def assert_fits(control):
    expect(control).to_be_visible()
    assert control.evaluate("""node => {
      const {left, right, width} = node.getBoundingClientRect();
      return width > 0 && left >= 0 && right <= innerWidth;
    }""")


@pytest.mark.parametrize(("language", "width"), [("en", 1440), ("vi", 390)])
def test_plant_directories_sort_the_authorized_assets(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 900})
    page.clock.set_fixed_time(NOW)
    vi = language == "vi"
    a, b, c, d = ("SIM-SITE-0", "SIM-SITE-1", "SIM-SITE-2", "SIM-SITE-3")

    def fleet(route):
        response = route.fetch()
        data = response.json()
        base = data["sites"][0]
        rows = [
            (a, "Solar 2", "Solis", 0, 0, True),
            (b, "Solar 10", "GoodWe", 12.5, 2500, True),
            (c, "Solar 3", None, None, 9000, False),
            (d, "Solar 1", "", 0, 0, True),
        ]
        data["sites"] = [
            {**base, "id": site, "name": name, "vendor": vendor, "account_label": "A fixture account",
             "capacity_kwp": capacity, "display_metadata": {"capacity_kwp": 15} if site == a else {},
             "vendor_report": {**receipt(), "power": {"pv_w": watts}, "source_timestamp": timestamp(-30),
                               "source_clock_state": "CURRENT" if fresh else "STALE",
                               "measurement_valid_until": timestamp(300 if fresh else -1), "measurement_fresh": fresh}}
            for site, name, vendor, capacity, watts, fresh in rows
        ]
        base_device = data["devices"][0]
        data["devices"] = [{**base_device, "id": f"SIM-LINK-{index}", "site_id": site}
                           for index, site in enumerate([a, a, b])]
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    fleet_list = page.locator(".fleet-directory-section")
    fleet_rows = fleet_list.locator("[data-fleet-plant]")
    expect_order(fleet_rows, [d, a, c, b], "data-fleet-plant")
    if not vi:
        capacity = fleet_list.get_by_role("button", name="Installed capacity (kWp)", exact=True)
        capacity.focus()
        capacity.press("Enter")
        expect(capacity).to_be_focused()
        expect(fleet_list.locator('[aria-sort="descending"]')).to_have_attribute("data-fleet-column", "capacity")
        expect_order(fleet_rows, [b, d, a, c], "data-fleet-plant")
        expect(fleet_rows.locator('[data-fleet-column="capacity"]')).to_have_text(["12.5", "0", "0", "—"])
    fleet_list.get_by_label("Cách xem" if vi else "View", exact=True).select_option("cards")
    fleet_sort = fleet_list.get_by_label("Sắp xếp" if vi else "Sort plants", exact=True)
    assert_fits(fleet_sort)
    expect(fleet_sort.locator('option[value="vendor:ascending"]')).to_have_text(
        "Hãng · Tăng dần" if vi else "Vendor · Ascending"
    )
    for choice, order in [
        ("vendor:ascending", [b, a, d, c]), ("vendor:descending", [a, b, d, c]),
        ("capacity:ascending", [d, a, b, c]), ("pv:descending", [b, d, a, c]),
        ("deviceCount:ascending", [d, c, b, a]),
    ]:
        fleet_sort.select_option(choice)
        expect_order(fleet_rows, order, "data-fleet-plant")

    page.goto(origin + "/#plants/main")
    portfolio = page.locator(".plant-portfolio")
    plants = portfolio.locator(".plant-portfolio-row")
    plant_sort = portfolio.get_by_label("Sắp xếp nhà máy" if vi else "Sort plants", exact=True)
    assert_fits(plant_sort)
    expect(plant_sort.locator('option[value="pv:descending"]')).to_have_text(
        "Công suất PV mới (kW) · Giảm dần" if vi else "Fresh PV power (kW) · Descending"
    )
    for choice, order in [
        ("vendor:ascending", [b, a, d, c]), ("vendor:descending", [a, b, d, c]),
        ("capacity:descending", [b, d, a, c]), ("capacity:ascending", [d, a, b, c]),
        ("pv:ascending", [d, a, b, c]), ("pv:descending", [b, d, a, c]),
        ("equipment:ascending", [d, c, b, a]),
    ]:
        plant_sort.select_option(choice)
        expect_order(plants, order, "data-site-id")
    expect(plants.locator('td[data-column="equipment"]')).to_have_text(["0", "0", "1", "2"])
    if not vi:
        equipment = portfolio.get_by_role("button", name="Equipment", exact=True)
        equipment.press("Space")
        expect(equipment).to_be_focused()
        expect(portfolio.locator('th[data-column="equipment"]')).to_have_attribute("aria-sort", "descending")
        expect_order(plants, [a, b, d, c], "data-site-id")
    else:
        expect(portfolio.locator("thead .asset-sort-button:visible")).to_have_count(0)
    group = portfolio.get_by_label("Phân nhóm nhà máy" if vi else "Group plants", exact=True)
    group.select_option("vendor")
    plant_sort.select_option("vendor:descending")
    expect_order(plants, [a, b, d, c], "data-site-id")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


@pytest.mark.parametrize(("language", "width"), [("en", 1440), ("vi", 390)])
def test_inventory_sort_uses_displayed_power_and_reorders_existing_rows(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 900})
    page.clock.install(time=NOW)
    vi = language == "vi"
    a, b, c, d = ("SIM-POWER-A", "SIM-POWER-B", "SIM-POWER-C", "SIM-POWER-D")

    def devices(route):
        response = route.fetch()
        data = response.json()
        base = {**data["devices"][0], "reported_information": None, "reported_relationship": None,
                "power_kw": None, "reading_channels": {}, "vendor_receipt": receipt(), "collection_receipt": None}
        data["devices"] = [
            {**base, "id": a, "name": "Solar 2", "vendor": "Solis", "brand": "Z Brand", "type": "INVERTER",
             "online": None, "status": "UNKNOWN",
             "power_kw": 0, "reading_channels": {"power_kw": {"quality": "GOOD", "source_timestamp": timestamp(-10),
                                                            "valid_until": timestamp(45)}},
             "vendor_report": {"ac_kw": 12}},
            {**base, "id": b, "name": "Solar 10", "vendor": "GoodWe", "brand": None, "type": "BATTERY",
             "vendor_report": {"battery_power_kw": -2}, "online": False, "status": "OFFLINE"},
            {**base, "id": c, "name": "Solar 3", "vendor": None, "brand": " ", "type": None,
             "vendor_report": {"ac_kw": 99}, "vendor_receipt": receipt(-1), "online": None, "status": "UNKNOWN"},
            {**base, "id": d, "name": "Solar 1", "vendor": "Deye", "brand": None, "type": "METER",
             "vendor_report": {"received_pv_input_w": 8000, "pv_dc_kw": 9}},
        ]
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet/devices-overview*", devices)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#devices/main")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    root = page.locator(".equipment-inventory-directory")
    sorting = root.get_by_label("Sắp xếp thiết bị" if vi else "Sort equipment", exact=True)
    assert_fits(sorting)
    expect(sorting.locator('option[value="power:ascending"]')).to_have_text(
        "Công suất thực tế (kW) · Tăng dần" if vi else "Actual power (kW) · Ascending"
    )
    for device, tone, label in [
        (a, "good", "Có số đo chuẩn hóa" if vi else "Normalized readings available"),
        (b, "bad", "Mất kết nối" if vi else "Disconnected"),
        (c, "warn", "Chưa có bản đo mới" if vi else "No recent readings"),
    ]:
        expect(root.locator(f'[data-inventory-device="{device}"] .badge.{tone}')).to_have_text(label)
    rows = root.locator("[data-inventory-device]")
    for choice, order in [
        ("name:ascending", [d, a, c, b]), ("vendor:descending", [a, b, d, c]),
        ("type:ascending", [a, d, b, c] if vi else [b, a, d, c]), ("power:ascending", [b, a, d, c]),
    ]:
        sorting.select_option(choice)
        expect_order(rows, order, "data-inventory-device")
    zero = root.locator(f'[data-inventory-device="{a}"]')
    value = zero.locator(".equipment-card-readings b").first if vi else zero.locator('td[data-column="power"] b')
    expect(value).to_have_text("0 kW")
    zero.evaluate("node => { window.originalEquipmentRow = node; }")
    if vi:
        sorting.select_option("power:descending")
    else:
        power = root.get_by_role("button", name="Power (kW)", exact=True)
        power.press("Enter")
        expect(power).to_be_focused()
        expect(root.locator('th[data-column="power"]')).to_have_attribute("aria-sort", "descending")
    expect_order(rows, [d, a, b, c], "data-inventory-device")
    page.clock.fast_forward(46_000)
    expect_order(rows, [a, d, b, c], "data-inventory-device")
    expect(value).to_have_text("12 kW")
    assert zero.evaluate("node => node === window.originalEquipmentRow")
    root.get_by_role("button", name="Dạng bảng" if vi else "Cards", exact=True).click()
    expect(sorting).to_have_value("power:descending")
    expect_order(rows, [a, d, b, c], "data-inventory-device")
    if vi:
        assert sorting.evaluate("node => node.clientWidth >= 270")
        assert rows.first.evaluate("row => row.offsetHeight < 120")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
