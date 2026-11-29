"""Exercise the SVE adapter's native display output in the isolated inspector."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from conftest import login
from playwright.sync_api import expect
from test_native_readings import open_native_panel

from solar_fleet.adapters.sve import present_native
from solar_fleet.adapters.sve_normalize import normalize_latest


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_sve_ct_and_bms_native_display(browser_page, language, width):
    page, _ = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    result = present_native(normalize_latest("SYNTHETIC-SVE", info={
        "rawl1": -120, "rawl2": 0, "gridCurrpac": [90],
        "BMS_Status": "00064", "BMS_Status2": 0, "BMS_version": "V1.2.3",
        "BMS_temp": "-30", "BMS_temp2": 0,
        "ACDCInfo": {"Vac": [228], "Iac": [None]},
    }))
    panel = open_native_panel(browser_page, result["dataList"], nativeMetadata=result["nativeMetadata"])
    if language == "vi":
        page.get_by_role("button", name="Close", exact=True).click()
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
        page.get_by_role("button", name="Chi tiết & thông số gốc", exact=True).first.click()
        page.get_by_role("button", name="Thông số hãng", exact=True).click()
    grid = panel.locator('[data-group-id="grid_parameters"]')
    expect(grid.locator("h3")).to_have_text("Lưới điện" if language == "vi" else "Grid")
    for name, value in (("CT L1", "-120"), ("CT L2", "0")):
        card = grid.locator(".native-metric-card").filter(has=page.get_by_text(name, exact=True))
        expect(card.locator(".native-reading-value")).to_have_text(value)
        expect(card.locator(".native-reading-unit")).to_have_text("W")
    battery = panel.locator('[data-group-id="battery_parameters"]')
    status = ("Trạng thái · Pin 1", "Trạng thái · Pin 2") if language == "vi" else (
        "Status · Battery 1", "Status · Battery 2",
    )
    temperature = ("Nhiệt độ pin · Pin 1", "Nhiệt độ pin · Pin 2") if language == "vi" else (
        "Battery temperature · Battery 1", "Battery temperature · Battery 2",
    )
    for name, value in zip(status + temperature, ("00064", "0", "—", "0"), strict=True):
        card = battery.locator(".native-metric-card").filter(has=page.get_by_text(name, exact=True))
        expect(card.locator(".native-reading-value")).to_have_text(value)
    expect(battery.get_by_text("V1.2.3", exact=True)).to_be_visible()
    ac = panel.locator('[data-group-id="ac_parameters"]')
    expect(ac.locator(".native-reading-value")).to_have_text(["228", "—"])

    search = panel.get_by_role("searchbox")
    search.focus()
    page.keyboard.type("rawl1")
    expect(panel.locator(".native-metric-card")).to_have_count(1)
    panel.get_by_label("Hiện mã kỹ thuật" if language == "vi" else "Show technical codes").check()
    expect(panel.get_by_text("InverterDetailInfoNewone.rawl1", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_sve_secondary_battery_zero_appears_in_inverter_summary(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    login(page, origin, "ui-admin")

    def detail(route):
        response = route.fetch()
        body = response.json()
        received = datetime.now(UTC)
        result = normalize_latest(body["device"]["vendor_id"], info={
            "connectType": 2, "SOC": 99, "SOC2": "0", "volt2": 52, "gridCurrpac": [-120],
        })
        body["latest"].update(
            reported=result["reported"], received_at=received.isoformat(),
            receipt_valid_until=(received + timedelta(minutes=5)).isoformat(), receipt_expired=False,
        )
        route.fulfill(response=response, json=body)

    page.route(re.compile(r"/api/devices/[^/?]+$"), detail)
    page.goto(origin + "/#devices/main")
    if language == "vi":
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    page.get_by_role(
        "button", name="Chi tiết & thông số gốc" if language == "vi" else "Detail & native readings", exact=True,
    ).first.click()
    summary = page.locator(".device-report-panel")
    title = "SOC pin 2" if language == "vi" else "Battery 2 SOC"
    tile = summary.locator(".metric-copy").filter(has=page.get_by_text(title, exact=True))
    expect(tile.locator("strong")).to_have_text("0 %")
    expect(summary.get_by_text("99 %", exact=True)).to_have_count(0)
    expect(summary.get_by_text("Pin thứ hai" if language == "vi" else "Second battery", exact=True)).to_be_visible()
    expect(summary.get_by_text("52 V", exact=True)).to_be_visible()
    expect(summary.get_by_role("row").filter(has_text="L1")).to_contain_text("-120 W")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
