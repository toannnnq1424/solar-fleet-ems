"""Plant metadata contracts against an isolated local server; no hardware writes."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("coordinates,capacity", [(None, None), (("0", "0"), "0"), (("10.5", "106.5"), "0.5")])
def test_wizard_preserves_missing_and_explicit_zero_metadata(browser_page, coordinates, capacity):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    page.get_by_role("button", name="+ Add plant", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Plant name", exact=True).fill("SIMULATOR metadata contract")
    dialog.get_by_role("button", name="Next →", exact=True).click()
    if coordinates:
        dialog.get_by_label("Latitude", exact=True).fill(coordinates[0])
        dialog.get_by_label("Longitude", exact=True).fill(coordinates[1])
    dialog.get_by_role("button", name="Next →", exact=True).click()
    if capacity is not None:
        dialog.get_by_label("PV Capacity (kWp)", exact=True).fill(capacity)
        dialog.get_by_label("Battery Capacity (kWh)", exact=True).fill("12.5")
        dialog.get_by_label("Declared export limit (kW)", exact=True).fill("0")
        dialog.get_by_label("Primary Inverter Vendor", exact=True).select_option("Solis")
        dialog.get_by_label("Declared tariff type", exact=True).select_option("FLAT_RATE")
    dialog.get_by_role("button", name="Next →", exact=True).click()
    expect(dialog).not_to_contain_text("null")
    with page.expect_response(lambda r: r.url.endswith("/api/sites") and r.request.method == "POST") as saved:
        dialog.get_by_role("button", name="Finish & Create", exact=True).click()
    assert saved.value.status == 201
    record = saved.value.json()
    assert record["latitude"] == (float(coordinates[0]) if coordinates else None)
    assert record["longitude"] == (float(coordinates[1]) if coordinates else None)
    assert record["capacity_kwp"] == (float(capacity) if capacity is not None else None)
    assert record["declared_specs"]["battery_capacity_kwh"] == (12.5 if capacity is not None else None)
    assert record["declared_specs"]["grid_limit_kw"] == (0 if capacity is not None else None)
    assert record["declared_specs"]["inverter_vendor"] == ("Solis" if capacity is not None else None)
    assert record["declared_specs"]["tariff_type"] == ("FLAT_RATE" if capacity is not None else None)
    fleet = page.request.get(origin + "/api/fleet").json()
    persisted = next(s for s in fleet["sites"] if s["id"] == record["id"])
    assert persisted["latitude"] == record["latitude"]
    assert persisted["capacity_kwp"] == record["capacity_kwp"]
    assert persisted["declared_specs"] == record["declared_specs"]


def test_benchmark_unknown_is_not_a_health_judgement_and_opens_correct_site(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    page.get_by_role("tab", name="Benchmarking", exact=True).click()
    expect(page.get_by_text("Plant Data Comparison", exact=True)).to_be_visible()
    content = page.locator("#content")
    expect(content).not_to_contain_text("null")
    expect(content).not_to_contain_text("undefined")
    expect(content).not_to_contain_text("Inspect")
    expect(content).not_to_contain_text("#1")
    expect(content.get_by_text("Irradiance reference required for PR.", exact=True)).to_have_count(1)
    expect(content.get_by_text("No plants have enough data to compare specific yield.", exact=True)).to_be_visible()
    expect(content.locator(".overview-kpis .fact").last.locator("b")).to_have_text("—")
    page.get_by_role("button", name="SIMULATOR plant 1", exact=True).click()
    expect(page.get_by_label("Plant scope", exact=True)).to_have_value("SIM-SITE-0")


def test_benchmark_bars_stay_inside_chart(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.route("**/api/fleet/plants-benchmarking*", lambda route: route.fulfill(json={
        "plants": [{"name": "SIMULATOR high yield", "specific_yield_kwh_per_kwp": 12.5, "status": "UNKNOWN"}],
    }))
    page.goto(origin + "/#plants/main")
    page.get_by_role("tab", name="Benchmarking", exact=True).click()
    chart = page.locator(".benchmarking-chart-svg")
    expect(chart).to_be_visible()
    bars = chart.locator("rect")
    expect(bars).to_have_count(1)
    assert float(bars.first.get_attribute("y")) >= 20
    assert float(bars.first.get_attribute("height")) <= 160


@pytest.mark.parametrize(("language", "width"), [("en", 1440), ("vi", 390)])
def test_benchmark_displays_coverage_provenance_and_unitless_missing_values(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    plants = [
        {"id": "SIM-SITE-0", "name": "SIMULATOR vendor plant", "capacity_kwp": 20, "capacity_source": "VENDOR_REPORTED",
         "today_yield_kwh": 12, "yield_source": "VENDOR_REPORTED", "specific_yield_kwh_per_kwp": 0.6},
        {"id": "SIM-SITE-1", "name": "SIMULATOR declared plant", "capacity_kwp": 60, "capacity_source": "DECLARED",
         "today_yield_kwh": 0, "yield_source": "CANONICAL", "specific_yield_kwh_per_kwp": 0},
        {"id": "SIM-SITE-2", "name": "SIMULATOR unknown plant", "capacity_kwp": None, "today_yield_kwh": None,
         "specific_yield_kwh_per_kwp": None},
        {"id": "SIM-SITE-3", "name": "SIMULATOR output only", "capacity_kwp": None, "today_yield_kwh": 5,
         "specific_yield_kwh_per_kwp": None},
    ]
    page.route("**/api/fleet/plants-benchmarking*", lambda route: route.fulfill(json={
        "total_plants": 4,
        "coverage": {"with_capacity": 2, "with_daily_yield": 3, "with_specific_yield": 2},
        "fleet_avg_specific_yield": 0.3,
        "plants": [dict(plant, status="IRRADIANCE_REFERENCE_REQUIRED") for plant in plants],
    }))
    page.goto(origin + "/#plants/main")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.set_viewport_size({"width": width, "height": 900})
    vi = language == "vi"
    page.get_by_role("tab", name="So sánh hiệu suất" if vi else "Benchmarking", exact=True).click()

    content = page.locator("#content")
    kpis = content.locator(".overview-kpis .fact")
    expect(kpis.locator("span")).to_have_text(
        ["Nhà máy có công suất PV", "Nhà máy có sản lượng ngày", "Nhà máy có sản lượng riêng",
         "Sản lượng riêng trung bình"] if vi else
        ["Plants with PV capacity", "Plants with daily yield", "Plants with specific yield",
         "Fleet average specific yield"]
    )
    # Keep the browser's en-GB number formatting when the interface is Vietnamese.
    expect(kpis.locator("b")).to_have_text(["2 / 4", "3 / 4", "2 / 4", "0.3 kWh/kWp"])
    table = content.locator(".responsive-record-table")
    expect(table).to_have_count(1)
    rows = table.locator("tbody tr")
    expect(rows).to_have_count(4)
    vendor_cells = rows.nth(0).locator("td")
    expect(vendor_cells.nth(1).locator("b")).to_have_text("20 kWp")
    expect(vendor_cells.nth(1).locator("small")).to_have_text("Do hãng báo cáo" if vi else "Vendor reported")
    expect(vendor_cells.nth(2).locator("small")).to_have_text("Báo cáo ngày từ hãng" if vi else "Vendor daily report")
    expect(vendor_cells.nth(3)).to_have_text("0.6 kWh/kWp")
    declared_cells = rows.nth(1).locator("td")
    expect(declared_cells.nth(1).locator("small")).to_have_text("Theo hồ sơ nhà máy" if vi else "Plant profile")
    expect(declared_cells.nth(2)).to_have_text("0 kWh")
    expect(declared_cells.nth(3)).to_have_text("0 kWh/kWp")
    expect(rows.nth(2).locator("td").nth(1)).to_have_attribute("data-label", "Công suất PV" if vi else "PV capacity")
    expect(rows.nth(2).locator("td")).to_have_text(["SIMULATOR unknown plant", "—", "—", "—"])
    expect(table.locator(".badge")).to_have_count(0)
    expect(content.get_by_text(
        "Cần dữ liệu bức xạ tham chiếu để tính PR." if vi else "Irradiance reference required for PR.", exact=True,
    )).to_have_count(1)
    assert table.evaluate("node => node.scrollWidth <= node.clientWidth + 1")
    chart = content.locator(".benchmarking-chart-svg")
    assert chart.evaluate("node => node.querySelector('line').getBoundingClientRect().width / node.clientWidth") > 0.8


def test_benchmark_changes_period_and_fetches_missing_days_automatically(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    calls = []
    recovered = False

    def benchmark(route):
        nonlocal recovered
        from urllib.parse import parse_qs, urlsplit
        options = parse_qs(urlsplit(route.request.url).query)
        period = options["period"][0]
        calls.append(period)
        row = {"id": "SIM-SITE-0", "name": "SIMULATOR plant", "observed_days": 2 if recovered else 1,
               "requested_days": 2, "period_yield_kwh": 40 if recovered else 0,
               "yield_source": "DAILY_BUCKETS", "specific_yield_kwh_per_kwp": 2 if recovered else None}
        if period == "custom" and not recovered:
            assert options["start_day"] == ["2026-11-01"] and options["end_day"] == ["2026-11-02"]
            row["history_request"] = {"start_day": "2026-11-01", "end_day": "2026-11-02"}
        route.fulfill(json={"plants": [row], "total_plants": 1,
                            "coverage": {"with_full_period": int(recovered)}})

    def history(route):
        nonlocal recovered
        assert route.request.method == "POST"
        assert route.request.post_data_json == {"start_day": "2026-11-01", "end_day": "2026-11-02"}
        recovered = True
        route.fulfill(json={"daily_energy": [{"start_date": "2026-11-02", "generation_kwh": 40}]})

    page.route("**/api/fleet/plants-benchmarking?*", benchmark)
    page.route("**/api/sites/SIM-SITE-0/station-energy-period?*", history)
    page.goto(origin + "/#plants/main")
    page.get_by_role("tab", name="Benchmarking", exact=True).click()
    picker = page.get_by_label("Comparison period", exact=True)
    for period in ("week", "month", "year"):
        picker.select_option(period)
        expect(page.get_by_role("columnheader", name="Period generation")).to_be_visible()
    picker.select_option("custom")
    expect(page.get_by_text("Choose a start and end date.")).to_be_visible()
    page.get_by_label("Start date", exact=True).fill("2026-11-01")
    page.get_by_label("End date", exact=True).fill("2026-11-02")
    expect(page.get_by_text("Data for 2 / 2 days")).to_be_visible()
    expect(page.get_by_text("40 kWh", exact=True)).to_be_visible()
    assert list(dict.fromkeys(calls)) == ["today", "week", "month", "year", "custom"]
    assert calls.count("custom") >= 2


def test_benchmark_loads_when_vendor_inventory_arrives_without_changing_filter(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    ready = False
    reads = []

    def benchmark(route):
        row = {"id": "SIM-SITE-0", "name": "Fixture recovering plant", "observed_days": int(ready),
               "requested_days": 1, "period_yield_kwh": 0 if ready else None,
               "history_request": {"start_day": "2026-11-29", "end_day": "2026-11-29"} if ready else None}
        route.fulfill(json={"plants": [row], "total_plants": 1, "coverage": {"with_daily_yield": int(ready)}})

    def history(route):
        reads.append(route.request.post_data_json)
        route.fulfill(json={"daily_energy": [{"generation_kwh": 0}]})

    page.route("**/api/fleet/plants-benchmarking?*", benchmark)
    page.route("**/api/sites/SIM-SITE-0/station-energy-period?*", history)
    page.goto(origin + "/#plants/main")
    page.get_by_role("tab", name="Benchmarking", exact=True).click()
    picker = page.get_by_label("Comparison period", exact=True)
    picker.focus()
    expect(page.get_by_text("Data for 0 / 1 days")).to_be_visible()
    ready = True
    signal = """() => document.dispatchEvent(new CustomEvent('solar-readings-ready',
      {detail:{type:'changes',changes:[{site_id:'SIM-SITE-0',topic:'collection'}]}}))"""
    page.evaluate(signal)
    expect(page.get_by_text("0 kWh", exact=True)).to_be_visible()
    page.evaluate(signal)
    expect(picker).to_be_focused()
    expect(picker).to_have_value("today")
    assert reads == [{"start_day": "2026-11-29", "end_day": "2026-11-29"}]
