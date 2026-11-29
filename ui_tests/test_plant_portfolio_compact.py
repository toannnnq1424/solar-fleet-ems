"""Compact plant directory contracts on isolated fixtures, never live UI acceptance."""

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect

LONG_SERIAL = "SIM-SN-" + "0123456789" * 12
PLANT_IDS = [f"SIM-SITE-{index}" for index in range(3)]


def open_portfolio(browser_page, *, language="en", account="ui-admin", scoped_admin=False,
                   empty=False, vendors=True):
    page, origin = browser_page
    login(page, origin, account)
    observed = {"writes": [], "shares": []}
    long_name = ("SIMULATOR Nhà máy điện mặt trời mái nhà xưởng khu công nghiệp mở rộng giai đoạn hai"
                 if language == "vi" else
                 "SIMULATOR Industrial rooftop solar plant expansion phase two with a very long name")
    address = ("SIMULATOR Khu công nghiệp, đường nội bộ mở rộng, tỉnh Đồng Nai"
               if language == "vi" else "SIMULATOR Industrial park, extended service road, Dong Nai")

    def read_only(route):
        if route.request.method not in ("GET", "HEAD"):
            observed["writes"].append(urlsplit(route.request.url).path)
            route.abort()
        else:
            route.fallback()

    def fleet(route):
        response = route.fetch()
        data = response.json()
        if empty:
            data.update(sites=[], devices=[])
        else:
            for index, site in enumerate(data["sites"]):
                site.update(
                    name=long_name if index < 2 else "SIMULATOR spare plant",
                    vendor=["GoodWe", "Solis", None][index] if vendors else None,
                    customer=["SIMULATOR owner Alpha", "SIMULATOR owner Beta", None][index],
                    capacity_kwp=[12.5, 0, None][index],
                    address=address if index == 1 else "",
                    display_metadata={"address": address if index == 0 else ""},
                    declared_specs={"plant_type": "RESIDENTIAL"} if index == 0 else {},
                )
            # Two linked devices, one linked device and an actual empty inventory.
            data["devices"][1]["vendor_id"] = LONG_SERIAL
            data["devices"][2]["site_id"] = PLANT_IDS[0]
        route.fulfill(response=response, json=data)

    def sharing(route):
        if route.request.method != "GET":
            observed["writes"].append(urlsplit(route.request.url).path)
            route.abort()
            return
        site_id = unquote(urlsplit(route.request.url).path.split("/")[3])
        observed["shares"].append(site_id)
        route.fulfill(json={"site_id": site_id, "grants": [],
                            "recipients": {"users": [], "organizations": []}})

    def account_scope(route):
        response = route.fetch()
        data = response.json()
        data["user"]["site_ids"] = [PLANT_IDS[0]]
        route.fulfill(response=response, json=data)

    page.route("**/api/**", read_only)
    page.route("**/api/fleet", fleet)
    page.route("**/api/sites/*/shares", sharing)
    if scoped_admin:
        page.route("**/api/me", account_scope)
    page.goto(origin + "/#plants/main")
    page.reload()
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    root = page.locator(".plant-portfolio")
    expect(root).to_be_visible()
    return page, origin, root, observed, long_name, address


@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize("width", [1440, 390])
def test_compact_rows_keep_identity_truth_and_fit_long_names(browser_page, language, width):
    page, _, root, observed, long_name, address = open_portfolio(browser_page, language=language)
    page.set_viewport_size({"width": width, "height": 1000})
    vi = language == "vi"
    expect(page.locator(".plant-workspace > .card")).to_have_count(1)
    expect(root.get_by_role("table")).to_have_count(1)
    expect(root.locator("thead th")).to_have_text([
        "Nhà máy" if vi else "Plant", "Hãng / nền tảng" if vi else "Manufacturer / platform",
        "Khách hàng" if vi else "Customer", "Thiết bị" if vi else "Equipment", "Thao tác" if vi else "Actions",
    ])
    rows = root.locator(".plant-portfolio-row")
    expect(rows).to_have_count(3)
    for index, site_id in enumerate(PLANT_IDS):
        row = root.locator(f'.plant-portfolio-row[data-site-id="{site_id}"]')
        expect(row.locator("td")).to_have_count(5)
        expect(row.locator("td").nth(3)).to_have_text(str([2, 1, 0][index]))
        expect(row.locator("td").nth(2)).to_have_attribute("data-label", "Khách hàng" if vi else "Customer")
        expect(row.get_by_role("button", name="Chia sẻ" if vi else "Share", exact=True)).to_be_visible()
        capacity = row.locator(".plant-portfolio-identity .plant-portfolio-capacity")
        if index == 2:
            expect(capacity).to_have_count(0)
        else:
            expect(capacity).to_have_text(["12.5 kWp", "0 kWp"][index])
    first = rows.first
    expect(first.locator(".plant-portfolio-name")).to_have_text(long_name)
    expect(first.locator(".plant-portfolio-name")).to_have_attribute("title", long_name)
    expect(first.locator(".plant-portfolio-address")).to_have_text(address)
    expect(first.locator(".plant-portfolio-identity img")).to_have_count(1)
    expect(rows.nth(1).locator(".plant-portfolio-identity .site-emblem")).to_have_count(1)
    expect(rows.last.locator("td").nth(1)).to_have_text("—")
    expect(root.locator(".plant-portfolio-count")).to_have_text("3 / 3 " + ("nhà máy" if vi else "plants"))
    for label in (["Kết nối tài khoản hãng", "Tổ chức", "+ Thêm nhà máy"] if vi else
                  ["Connect vendor account", "Organizations", "+ Add plant"]):
        expect(root.get_by_role("button", name=label, exact=True)).to_be_enabled()
    for absent in ("kWh", "Online", "Offline", "Đang trực tuyến", "undefined", "null"):
        expect(root.get_by_role("table")).not_to_contain_text(absent)

    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    for node in root.locator(".plant-portfolio-toolbar input:visible, .plant-portfolio-toolbar select:visible, "
                             ".plant-portfolio-actions button, .plant-portfolio-name, "
                             ".plant-share-action").all():
        assert node.evaluate("""node => {
          const r = node.getBoundingClientRect();
          return r.width > 0 && r.left >= -1 && r.right <= innerWidth + 1;
        }""")
    bounds = root.locator('.plant-portfolio-toolbar > select:visible').evaluate_all(
        'nodes=>nodes.map(n=>{const r=n.getBoundingClientRect();return {left:r.left,right:r.right,top:r.top,bottom:r.bottom};})')
    for left, right in zip(bounds, bounds[1:]):
        assert left['right'] + 4 <= right['left'] or left['bottom'] + 4 <= right['top']
    # The combined first cell stays usable instead of becoming five narrow columns.
    if width < 700:
        assert first.locator("td").first.evaluate("node => node.getBoundingClientRect().width >= 250")
    folder = Path('work/qa-gw57')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'portfolio-{language}-{width}.png'), full_page=True)
    assert observed == {"writes": [], "shares": []}


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_filters_grouping_and_share_keep_the_exact_plant_target(browser_page, language, width):
    page, _, root, observed, long_name, address = open_portfolio(browser_page, language=language)
    page.set_viewport_size({"width": width, "height": 1000})
    vi = language == "vi"
    query = root.get_by_role("searchbox", name="Tìm nhà máy" if vi else "Search plants", exact=True)
    vendor = root.get_by_role("combobox", name="Hãng" if vi else "Vendor", exact=True)
    grouping = root.get_by_role("combobox", name="Phân nhóm nhà máy" if vi else "Group plants", exact=True)
    expect(vendor.locator("option")).to_have_text(["Tất cả hãng" if vi else "All vendors", "GoodWe", "Solis"])
    expect(grouping.locator("option")).to_have_count(2)  # No fabricated online/offline grouping.
    rows = root.locator(".plant-portfolio-row")
    # Address fallback, exact owner, long serial and name all use returned data.
    for term, expected_ids in [(address, PLANT_IDS[:2]), ("owner Beta", [PLANT_IDS[1]]),
                               (LONG_SERIAL.lower(), [PLANT_IDS[1]]), (long_name, PLANT_IDS[:2])]:
        query.fill(term)
        expect(rows).to_have_count(len(expected_ids))
        assert rows.evaluate_all("rows => rows.map(row => row.dataset.siteId)") == expected_ids
        expect(query).to_be_focused()

    vendor.select_option("GoodWe")
    query.fill(LONG_SERIAL)
    expect(rows).to_have_count(0)
    expect(root.locator(".table-empty")).to_have_text(
        "Không có nhà máy phù hợp. Thử đổi bộ lọc hoặc từ khóa." if vi else
        "No matching plants. Try another filter or search.")
    expect(root.locator(".plant-portfolio-count")).to_have_text("0 / 3 " + ("nhà máy" if vi else "plants"))
    query.fill("")
    vendor.select_option("")
    grouping.select_option("vendor")
    expect(root.locator(".plant-portfolio-group")).to_have_text([
        ("Chưa khai báo hãng" if vi else "Vendor not recorded") + " · 1 " + ("nhà máy" if vi else "plants"),
        "GoodWe · 1 " + ("nhà máy" if vi else "plants"), "Solis · 1 " + ("nhà máy" if vi else "plants"),
    ])
    expect(root.get_by_role("table")).to_have_count(1)
    # Duplicate plant names and regrouped order must still open the selected ID.
    for index, site_id in enumerate(PLANT_IDS[:2]):
        vendor.select_option(["GoodWe", "Solis"][index])
        target = root.locator(f'.plant-portfolio-row[data-site-id="{site_id}"]')
        target.get_by_role("button", name="Chia sẻ" if vi else "Share", exact=True).click()
        panel = page.locator("dialog.plant-sharing-panel")
        expect(panel.locator(".sharing-plant-heading strong")).to_have_text(long_name)
        expect(panel).to_contain_text("Chưa có chia sẻ" if vi else "No sharing yet")
        assert observed["shares"] == PLANT_IDS[:index + 1]
        expect(page.get_by_label("Phạm vi nhà máy" if vi else "Plant scope", exact=True)).to_have_value("")
        page.keyboard.press("Escape")
        expect(panel).to_have_count(0)
    assert observed["writes"] == []


@pytest.mark.parametrize("account,scoped_admin", [("ui-viewer", False), ("ui-admin", True)])
def test_only_global_admin_can_manage_portfolio_sharing(browser_page, account, scoped_admin):
    _, _, root, observed, _, _ = open_portfolio(browser_page, account=account, scoped_admin=scoped_admin)
    expect(root.get_by_role("button", name="Share", exact=True)).to_have_count(0)
    expect(root.get_by_role("button", name="Organizations", exact=True)).to_have_count(0)
    expect(root.get_by_role("button", name="+ Add plant", exact=True)).to_have_count(0)
    expect(root.locator("thead th")).to_have_count(4)
    expect(root.get_by_role("button", name="Connect vendor account", exact=True)).to_be_enabled()
    assert observed == {"writes": [], "shares": []}


@pytest.mark.parametrize("language,empty", [("en", True), ("vi", False)])
def test_missing_vendor_and_empty_directory_do_not_invent_groups(browser_page, language, empty):
    _, _, root, observed, _, _ = open_portfolio(browser_page, language=language, empty=empty, vendors=False)
    expect(root.locator(".plant-portfolio-group")).to_have_count(0)
    expect(root.get_by_role("combobox", name="Group plants" if language == "en" else "Phân nhóm nhà máy",
                            exact=True)).to_have_count(0)
    expect(root.locator(".plant-portfolio-count")).to_have_text("0 / 0 plants" if empty else "3 / 3 nhà máy")
    if empty:
        expect(root.locator(".table-empty")).to_have_text(
            "No plants yet. Connect a vendor account or add a plant.")
        expect(root.get_by_role("button", name="+ Add plant", exact=True)).to_be_enabled()
    assert observed == {"writes": [], "shares": []}


def test_portfolio_actions_and_other_tabs_keep_existing_workflows(browser_page):
    page, _, root, observed, _, _ = open_portfolio(browser_page)
    expect(page.get_by_role("tablist", name="Plant sections").get_by_role("tab")).to_have_count(5)
    root.get_by_role("button", name="Organizations", exact=True).click()
    organizations = page.locator("dialog.plant-sharing-panel")
    expect(organizations.get_by_label("Organization name", exact=True)).to_be_visible()
    page.keyboard.press("Escape")
    expect(organizations).to_have_count(0)
    root.get_by_role("button", name="+ Add plant", exact=True).click()
    wizard = page.get_by_role("dialog")
    expect(wizard.get_by_label("Plant name", exact=True)).to_be_visible()
    expect(wizard.locator(".step-item")).to_have_count(4)
    wizard.get_by_role("button", name="Cancel", exact=True).click()
    expect(wizard).not_to_be_visible()
    page.get_by_role("tab", name="Customers & Ownership", exact=True).click()
    expect(page.locator("#content")).to_contain_text("SIMULATOR owner Beta")
    page.get_by_role("tab", name="Benchmarking", exact=True).click()
    expect(page.get_by_text("Plant Data Comparison", exact=True)).to_be_visible()
    page.get_by_role("tab", name="Plant Portfolio", exact=True).click()
    root.get_by_role("button", name="Connect vendor account", exact=True).click()
    expect(page).to_have_url(re.compile(r"/#settings/main/connections$"))
    assert observed == {"writes": [], "shares": []}


def test_split_view_has_aligned_columns_and_unclipped_plant_tabs(browser_page):
    browser_page[0].set_viewport_size({"width": 860, "height": 900})
    page, _, root, _, _, _ = open_portfolio(browser_page)
    strip = page.get_by_role('tablist', name='Plant sections')
    expect(strip.get_by_role('tab')).to_have_count(5)
    assert strip.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    table = root.locator(".wide-table")
    assert table.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    for cell in root.locator('th[data-column="equipment"],td[data-column="equipment"]').all():
        expect(cell).to_have_css("text-align", "end")


def test_portfolio_keeps_filter_and_table_while_vendor_values_change(browser_page):
    page, origin = browser_page
    value = [3500]
    site_id = PLANT_IDS[0]

    def fleet(route):
        response = route.fetch()
        data = response.json()
        site = next(site for site in data["sites"] if site["id"] == site_id)
        site["vendor_report"] = {
            "received_at": "2020-01-01T00:00:00Z", "receipt_valid_until": "2100-01-01T00:00:00Z",
            "power": {"pv_w": value[0]}, "source_clock": "2026-11-10T12:00:00",
            "periods": {"today": {"start_date": "2026-11-10", "end_date": "2026-11-10", "generation_kwh": 0}},
        }
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    root = page.locator(".plant-portfolio")
    query = root.get_by_role("searchbox", name="Search plants")
    query.fill(site_id)
    row = root.locator(".plant-portfolio-row")
    expect(row.locator(".plant-portfolio-reading")).to_have_text(["3.5", "0"])
    row.evaluate("node => { window.originalPlant = node; }")
    value[0] = None
    page.evaluate("""site => document.dispatchEvent(new CustomEvent('solar-readings-ready', {
      detail:{type:'changes',changes:[{site_id:site,topic:'telemetry'}]}
    }))""", site_id)
    expect(row.locator(".plant-portfolio-reading")).to_have_text(["—", "0"])
    expect(query).to_be_focused()
    expect(query).to_have_value(site_id)
    assert row.evaluate("node => node === window.originalPlant")


def test_portfolio_live_power_supersedes_history_then_expires_as_last_reading(browser_page):
    page, origin = browser_page
    tick = datetime.now(timezone.utc)
    page.clock.install(time=tick)
    site_id = PLANT_IDS[0]

    def stamp(seconds):
        return (tick + timedelta(seconds=seconds)).isoformat()

    def fleet(route):
        response = route.fetch()
        data = response.json()
        site = next(site for site in data["sites"] if site["id"] == site_id)
        site["vendor_report"] = {"received_at": stamp(-120), "receipt_valid_until": stamp(120),
            "source_timestamp": stamp(-180), "measurement_valid_until": stamp(60), "measurement_fresh": True,
            "display_valid_until": stamp(120), "power": {"pv_w": 3700}}
        site["vendor_power_report"] = {"received_at": stamp(-2), "receipt_valid_until": stamp(90),
            "source_timestamp": stamp(-5), "measurement_valid_until": stamp(81), "measurement_fresh": True,
            "display_valid_until": stamp(120), "power": {"pv_w": 0}}
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    root = page.locator(".plant-portfolio")
    root.get_by_role("searchbox", name="Search plants").fill(site_id)
    row = root.locator(".plant-portfolio-row")
    expect(row).to_contain_text("Current power data")
    expect(row.locator('.plant-portfolio-reading').first).to_have_text("0")
    page.clock.fast_forward(85_000)
    expect(row).to_contain_text("Last power reading")
    expect(row.locator('.plant-portfolio-reading').first).to_have_text("0")
    page.clock.fast_forward(40_000)
    expect(row).to_contain_text("No current power data")
    expect(row.locator('.plant-portfolio-reading').first).to_have_text("—")


@pytest.mark.parametrize("vendor", ["SVE", "GoodWe"])
def test_first_plant_updates_open_portfolio_and_global_scope(browser_page, vendor):
    page, origin = browser_page
    page.add_init_script("""window.fixtureSocket = null; window.WebSocket = class {
      constructor(){window.fixtureSocket=this;queueMicrotask(()=>this.onopen?.({}));}
      close(){} send(){}
    };""")
    plant = {"id": "new-plant", "name": "New solar plant", "vendor": vendor, "source": "VENDOR_CLOUD"}
    visible = []
    reads = []

    def fleet(route):
        reads.append(route.request.method)
        route.fulfill(json={"sites": visible, "devices": []})

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    root = page.locator(".plant-portfolio")
    query = root.get_by_role("searchbox", name="Search plants")
    query.fill("New solar")
    query.focus()
    scope = page.get_by_label("Plant scope", exact=True)
    expect(scope.locator("option")).to_have_count(1)
    before = len(reads)
    visible.append(plant)
    page.evaluate("""()=>window.fixtureSocket.onmessage({data:JSON.stringify({
      type:'changes',cursor:1,changes:[{site_id:'new-plant',topic:'plants'}]})})""")
    expect(root.locator(".plant-portfolio-row")).to_contain_text("New solar plant")
    expect(scope.locator('option[value="new-plant"]')).to_have_text(f"New solar plant · {vendor}")
    expect(root.get_by_label("Vendor", exact=True).locator(f'option[value="{vendor}"]')).to_have_count(1)
    expect(query).to_be_focused()
    expect(query).to_have_value("New solar")
    assert reads[before:] == ["GET"]


def test_column_picker_keeps_identity_and_actions_and_restores_defaults(browser_page):
    page, _, root, observed, _, _ = open_portfolio(browser_page)
    root.get_by_text("Visible columns", exact=True).click()
    root.get_by_role("checkbox", name="Customer", exact=True).uncheck()
    expect(root.get_by_role("columnheader", name="Customer", exact=True)).to_have_count(0)
    expect(root.get_by_role("columnheader", name="Plant", exact=True)).to_be_visible()
    expect(root.get_by_role("columnheader", name="Actions", exact=True)).to_be_visible()
    root.get_by_role("checkbox", name="Equipment", exact=True).press("Escape")
    expect(root.locator(".table-column-picker summary")).to_be_focused()
    root.get_by_text("Visible columns", exact=True).click()
    root.get_by_role("button", name="Reset columns", exact=True).click()
    expect(root.get_by_role("columnheader", name="Customer", exact=True)).to_be_visible()
    assert not observed["writes"]


def test_operating_state_filter_expires_independently_of_power(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    page.clock.install(time=now)

    def fleet(route):
        response = route.fetch()
        data = response.json()
        data["sites"][0]["vendor_report"] = {"operating_status": {
            "state":"WORKING", "received_at":now.isoformat(),
            "receipt_valid_until":(now + timedelta(seconds=45)).isoformat(),
        }}
        route.fulfill(response=response,json=data)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    root = page.locator(".plant-portfolio")
    operating = root.get_by_label("Vendor operating status", exact=True)
    expect(operating).to_be_visible()
    operating.select_option("WORKING")
    row = root.locator(".plant-portfolio-row")
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Working")
    expect(row).to_contain_text("No current power data")
    page.clock.fast_forward(60_000)
    expect(row).to_have_count(0)
    operating.select_option("")
    expect(row).to_have_count(3)
    expect(row.first.get_by_text("Working",exact=True)).to_have_count(0)
