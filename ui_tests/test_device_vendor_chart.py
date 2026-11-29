"""Synthetic vendor chart responses only, isolated outbound-blocked UI fixture."""

import pytest
from conftest import login
from playwright.sync_api import expect


def open_chart(browser_page, mode="ok"):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    if mode == "throttled":
        page.clock.install()
    calls = []

    def charts(route):
        calls.append(route.request.method)
        device_id = route.request.url.split("/")[-2]
        if route.request.method == "GET":
            if mode == "await-inventory" and calls.count("GET") == 1:
                route.fulfill(status=409, json={"error": "device_discovery_required"})
                return
            if mode == "throttled" and calls.count("GET") == 1:
                route.fulfill(status=409, headers={"Retry-After": "20"}, json={"error": "local_rate_budget_exhausted"})
                return
            route.fulfill(
                json={
                    "available": mode != "unsupported",
                    "reason": "PRIVATE_SIMULATOR_PROVIDER_CODE" if mode == "unsupported" else None,
                    "device_id": device_id,
                    "timezone": "UTC+07:00",
                    "today": "2026-10-13",
                    "max_days": 31,
                    "groups": [
                        {"id": "operation_summary" if mode == "sve-extrema" else "operation_area",
                         "kind": "operation", "label": "Operation"},
                        {"id": "mppt_curve", "kind": "mppt", "label": "MPPT"},
                        *(
                            [
                                {
                                    "id": "electricity_histogram",
                                    "kind": "energy",
                                    "label": "Energy",
                                    "periods": (["month", "year"] if mode == "year" else ["month"] if mode == "month-only"
                                                else ["day", "week", "month"]),
                                },
                                {"id": "work_status_pie", "kind": "status", "label": "Status"},
                            ]
                            if mode in ("periods", "month-only", "year")
                            else []
                        ),
                    ],
                }
            )
            return
        body = route.request.post_data_json
        if mode == "throttled" and calls.count("POST") == 1:
            route.fulfill(status=429, headers={"Retry-After": "30"}, json={"error": "vendor_rate_limited"})
            return
        if mode == "error":
            route.fulfill(status=403, json={"error": "Forbidden"})
            return
        series = (
            [
                {"id": "pAc", "label": "AC", "unit": "kW", "values": [0, None, -2, -3]},
                {"id": "soc1", "label": "SOC", "unit": "%", "values": [40, None, 50, 51]},
            ]
            if body["group"] == "operation_area"
            else [
                {"id": "MPPT-1:Ppv", "label": "Power", "unit": "kW", "values": [0, None, 2, 3]},
                {"id": "MPPT-1:Vpv", "label": "Voltage", "unit": "V", "values": [0, None, 600, 610]},
                {"id": "MPPT-1:Ipv", "label": "Current", "unit": "A", "values": [0, None, 4, 5]},
            ]
        )
        data = {
            "device_id": device_id,
            "group": body["group"],
            "day": body["day"],
            "timezone": "UTC+07:00",
            "timestamps": [
                body["day"] + suffix
                for suffix in ["T00:00:00+07:00", "T00:05:00+07:00", "T00:10:00+07:00", "T00:30:00+07:00"]
            ],
            "series": series,
            "quality": "VENDOR_REPORTED",
            "control_eligible": False,
            "received_at": "2026-10-13T05:00:00Z",
        }
        if mode == "sve-extrema" and body["group"] == "operation_summary":
            data["series"] = [{"id": "powerGrid", "label": "grid_power", "unit": "W", "values": [0, None, -250, 0]}]
            data["observed_extrema"] = [{"series_id": "powerGrid", "samples": 3, "min_index": 2, "max_index": 0}]
        if mode == "many" and body["group"] == "mppt_curve":
            data["series"] = [
                {**item, "id": item["id"].replace("MPPT-1", f"MPPT-{channel}")}
                for item in series
                for channel in range(1, 9)
            ]
        if mode == "wrong-device":
            data["device_id"] = "different-device"
        if mode == "bad-clock":
            data["timestamps"][1] = data["timestamps"][0]
        if mode == "empty":
            data["timestamps"], data["series"] = [], []
        if body["group"] == "electricity_histogram":
            if mode == "month-only" and body.get("period") != "month":
                route.fulfill(status=422)
                return
            data.update(
                period=body.get("period", "day"),
                start_day=body["day"],
                end_day=body["day"],
                timestamps=[body["day"] + "T00:00:00+07:00"],
                series=[
                    {"id": "proPvStats", "label": "generated_energy", "unit": "kWh", "values": [10]},
                    {"id": "proCharStats", "label": "charging_energy", "unit": "kWh", "values": [None]},
                    {"id": "proDischarStats", "label": "discharging_energy", "unit": "kWh", "values": [0]},
                ],
            )
        if body.get("period") == "year":
            year = body["day"][:4]
            months = 10 if year == "2026" else 12
            data.update(start_day=year + "-01-01", end_day=year + ("-10-13" if months == 10 else "-12-31"),
                        timestamps=[f"{year}-{month:02d}-01T00:00:00+07:00" for month in range(1, months+1)],
                        series=[{"id": "proPvStats", "label": "generated_energy", "unit": "kWh",
                                 "values": [0, None, 18] + [None] * (months-3)}])
        if body["group"] == "work_status_pie":
            data.update(
                timestamps=[],
                series=[],
                segments=[
                    {"start_minute": 0, "end_minute": 60, "state": "running", "native_code": "5"},
                    {"start_minute": 120, "end_minute": 150, "state": "offline", "native_code": "0"},
                ],
            )
        route.fulfill(json=data)

    page.route("**/api/devices/*/charts", charts)
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
    panel = page.locator(".device-vendor-chart-panel")
    expect(panel).to_be_visible()
    expect(panel.get_by_role("button", name="Load chart", exact=True)).to_have_count(0)
    return page, origin, panel, calls


def test_sve_observations_use_same_device_chart_and_keep_signed_readings(browser_page):
    page, _, panel, calls = open_chart(browser_page, "sve-extrema")
    page.set_viewport_size({"width": 390, "height": 850})
    expect(panel.locator(".chart-observed-peak")).to_contain_text("0 W")
    panel.get_by_text("Extrema and sample coverage", exact=True).first.click()
    details = panel.locator(".device-chart-observations")
    expect(details.get_by_role("cell", name="Grid power")).to_be_visible()
    expect(details).to_contain_text("-250 W")
    expect(details).to_contain_text("00:10:00")
    expect(details).to_contain_text("3 / 4")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert calls == ["GET", "POST"]


def test_device_chart_uses_the_advertised_fixed_month_period(browser_page):
    _, _, panel, _ = open_chart(browser_page, "month-only")
    panel.get_by_role("button", name="Energy monitoring", exact=True).click()
    expect(panel.get_by_label("Day in report month", exact=True)).to_have_value("2026-10-13")
    expect(panel.get_by_label("Chart period", exact=True)).to_be_hidden()
    expect(panel.locator(".device-energy-total").first).to_contain_text("10 kWh")
    panel.get_by_role("button", name="Previous period", exact=True).click()
    expect(panel.get_by_label("Day in report month", exact=True)).to_have_value("2026-09-13")
    expect(panel.locator(".device-energy-total").first).to_contain_text("10 kWh")
    panel.get_by_role("button", name="Operation", exact=True).click()
    expect(panel.get_by_label("Chart day", exact=True)).to_have_value("2026-09-13")
    expect(panel.locator(".power-chart-key").first).to_contain_text("AC")


def test_device_energy_and_status_tabs_periods_missing_values_and_keyboard(browser_page):
    page, origin, panel, _ = open_chart(browser_page, "periods")
    panel.get_by_role("button", name="Energy monitoring", exact=True).click()
    expect(panel.get_by_label("Chart period", exact=True)).to_be_visible()
    expect(panel.locator(".device-energy-total")).to_have_count(3)
    expect(panel.locator(".device-energy-total").nth(0)).to_contain_text("10 kWh")
    expect(panel.locator(".device-energy-total").nth(1)).to_contain_text("—")
    expect(panel.locator(".device-energy-total").nth(2)).to_contain_text("0 kWh")
    expect(panel.locator(".device-energy-bar")).to_have_count(2)
    panel.get_by_label("Chart period", exact=True).select_option("month")
    expect(panel.locator(".device-energy-bar")).to_have_count(2)
    hit = panel.get_by_role("slider", name="Inspect readings · kWh", exact=True)
    hit.focus()
    expect(panel.get_by_role("tooltip").filter(visible=True)).to_contain_text("Generated energy")
    panel.get_by_role("button", name="Operating status", exact=True).click()
    expect(panel.get_by_label("Chart period", exact=True)).to_be_hidden()
    expect(panel.locator(".device-status-arc")).to_have_count(2)
    expect(panel.locator(".device-status-totals")).to_contain_text("22 h 30 m")
    panel.get_by_role("button", name="Running 00:00 – 01:00", exact=True).focus()
    expect(panel.locator(".device-status-inspected")).to_contain_text("Running")
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.locator("tbody tr")).to_have_count(2)
    expect(panel.locator("tbody tr").nth(1)).to_contain_text("Offline")
    for width in [390, 768, 1280]:
        page.set_viewport_size({"width": width, "height": 900})
        assert panel.evaluate("el=>el.scrollWidth<=el.clientWidth+2")
    assert page.request.get(origin + "/api/commands").json() == []


def test_device_chart_units_gaps_dates_inspector_table_and_no_commands(browser_page):
    page, origin, panel, calls = open_chart(browser_page)
    expect(panel.locator(".device-vendor-unit")).to_have_count(2)
    expect(panel.locator(".vendor-series-heading")).to_contain_text("Timestamp spacing varies")
    paths = panel.locator('.power-chart-trace[data-series="pAc"] path').get_attribute("d")
    assert paths.count("M") == 3 and "L" not in paths
    hit = panel.get_by_role("slider", name="Inspect readings · kW", exact=True)
    hit.focus()
    expect(panel.get_by_role("tooltip").filter(visible=True)).to_contain_text("0 kW")
    hit.press("ArrowRight")
    expect(panel.get_by_role("tooltip").filter(visible=True)).to_contain_text("—")
    hit.press("ArrowRight")
    expect(panel.get_by_role("tooltip").filter(visible=True)).to_contain_text("-2 kW")
    hit.press("Escape")
    expect(panel.get_by_role("tooltip").filter(visible=True)).to_have_count(0)
    panel.get_by_role("button", name="MPPT", exact=True).click()
    expect(panel.locator(".device-vendor-unit")).to_have_count(3)
    assert panel.locator(".device-vendor-unit").evaluate_all("els=>els.map(e=>e.dataset.unit)") == [
        "kW",
        "V",
        "A",
    ]
    expect(panel.locator('.power-chart-legend')).not_to_contain_text('MPPT-1:Ppv')
    panel.get_by_role("button", name="Power · MPPT-1 (kW)", exact=True).click()
    expect(panel.locator(".device-vendor-unit")).to_have_count(2)
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.locator("tbody tr")).to_have_count(4)
    expect(panel.locator("tbody tr").nth(1)).to_contain_text("—")
    panel.get_by_role("button", name="Metric rows", exact=True).click()
    expect(panel.get_by_role("rowheader")).to_have_count(2)
    panel.get_by_role("button", name="Time rows", exact=True).click()
    panel.get_by_role("button", name="Previous day", exact=True).click()
    expect(panel.get_by_label("Chart day", exact=True)).to_have_value("2026-10-12")
    expect(panel.locator("caption")).to_contain_text("2026-10-12")
    panel.get_by_role("button", name="Next day", exact=True).click()
    expect(panel.get_by_role("button", name="Next day", exact=True)).to_be_disabled()
    assert calls.count("GET") == 1
    panel.get_by_role("button", name="Refresh chart", exact=True).click()
    expect(panel.locator("caption")).to_contain_text("2026-10-13")
    assert calls.count("GET") == 2
    assert page.request.get(origin + "/api/commands").json() == []


def test_many_mppt_channels_use_compact_unit_filters(browser_page):
    page, _, panel, _ = open_chart(browser_page, "many")
    panel.get_by_role("button", name="MPPT", exact=True).click()
    expect(panel.locator(".device-vendor-unit")).to_have_count(3)
    expect(panel.locator(".device-chart-series-picker")).to_have_count(3)
    expect(panel.locator(".power-chart-key").filter(visible=True)).to_have_count(0)
    panel.get_by_text("Power (kW) · 8/8", exact=True).click()
    panel.get_by_role("button", name="Power · MPPT-1 (kW)", exact=True).click()
    expect(panel.get_by_text("Power (kW) · 7/8", exact=True)).to_be_visible()
    expect(panel.locator('.power-chart-trace[data-series="MPPT-1:Ppv"]')).to_have_count(0)
    panel.get_by_text("Power (kW) · 7/8", exact=True).click()
    for width in (390, 768, 1280):
        page.set_viewport_size({"width": width, "height": 900})
        assert panel.evaluate("el=>el.scrollWidth<=el.clientWidth+2")


@pytest.mark.parametrize(
    "mode,text",
    [
        ("unsupported", "not supported"),
        ("error", "Chart unavailable"),
        ("wrong-device", "Invalid chart response"),
        ("bad-clock", "Invalid chart response"),
        ("empty", "No readings for this day"),
    ],
)
def test_device_chart_empty_unsupported_and_errors(browser_page, mode, text):
    _, _, panel, _ = open_chart(browser_page, mode)
    expect(panel).to_contain_text(text)
    expect(panel.locator(".power-chart-trace")).to_have_count(0)
    expect(panel).not_to_contain_text("PRIVATE_SIMULATOR_PROVIDER_CODE")


def test_device_chart_expansion_and_responsive_layout(browser_page):
    page, _, panel, _ = open_chart(browser_page)
    expect(panel.locator(".device-vendor-unit")).to_have_count(2)
    panel.get_by_role("button", name="Expand: Device vendor history", exact=True).click()
    expect(panel.get_by_role("button", name="Collapse: Device vendor history", exact=True)).to_be_visible()
    assert panel.evaluate("el => el.classList.contains('panel-expanded-fallback')")
    box = panel.bounding_box()
    assert box and box["x"] <= 1 and box["y"] <= 1 and box["width"] >= page.viewport_size["width"] - 2
    expect(panel.locator(".device-vendor-unit")).to_have_count(2)
    page.keyboard.press("Escape")
    plot = panel.locator("solar-device-history-plot").first
    for width in [390, 768, 860, 1280]:
        page.set_viewport_size({"width": width, "height": 900})
        expect(panel.get_by_label("Chart day", exact=True)).to_be_visible()
        assert panel.evaluate("el=>el.scrollWidth<=el.clientWidth+2")
        geometry = plot.evaluate("""async host => {
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const svg = host.querySelector('svg');
            return [svg.getBoundingClientRect().width, svg.viewBox.baseVal.width];
        }""")
        assert abs(geometry[0] - geometry[1]) <= 2, (width, geometry)


def test_device_chart_request_race_and_removal(browser_page):
    page, _, panel, _ = open_chart(browser_page)
    expect(panel.locator(".device-vendor-unit")).to_have_count(2)
    pending = []
    page.route("**/api/devices/*/charts", lambda route: pending.append(route))
    panel.get_by_role("button", name="Previous day", exact=True).click()
    expect(panel.locator(".power-chart-trace")).to_have_count(0)
    panel.get_by_role("button", name="MPPT", exact=True).click()
    expect(panel.get_by_role("button", name="MPPT", exact=True)).to_have_attribute("aria-pressed", "true")
    # Wait for the two intercepted requests without any production session.
    page.wait_for_timeout(50)
    assert len(pending) == 2
    for route in reversed(pending):
        body = route.request.post_data_json
        route.fulfill(
            json={
                "device_id": route.request.url.split("/")[-2],
                **body,
                "timezone": "UTC+07:00",
                "timestamps": [],
                "series": [],
                "quality": "VENDOR_REPORTED",
                "control_eligible": False,
            }
        )
    expect(panel).to_contain_text("MPPT curves")
    expect(panel).not_to_contain_text("Operation · operation_area")
    panel.get_by_role("button", name="Previous day", exact=True).click()
    page.get_by_role("button", name="Close", exact=True).click()
    expect(panel).to_have_count(0)
    for route in pending[2:]:
        route.fulfill(status=403, json={"error": "Forbidden"})

def test_annual_chart_navigates_years_and_displays_month_buckets(browser_page):
    page, _, panel, _ = open_chart(browser_page, "year")
    panel.get_by_role("button", name="Energy monitoring", exact=True).click()
    panel.get_by_label("Chart period", exact=True).select_option("year")
    expect(panel.get_by_text("Energy by month", exact=True)).to_be_visible()
    expect(panel.get_by_label("Chart year", exact=True)).to_have_value("2026")
    expect(panel.get_by_role("button", name="Next period", exact=True)).to_be_disabled()
    panel.get_by_role("button", name="Previous period", exact=True).click()
    expect(panel.get_by_label("Chart year", exact=True)).to_have_value("2025")
    expect(panel.get_by_text("12 months in range", exact=True)).to_be_visible()
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.get_by_role("columnheader", name="Month", exact=True)).to_be_visible()
    expect(panel.get_by_role("cell", name="Jan 2025", exact=True)).to_be_visible()
    expect(panel.get_by_role("cell", name="0 kWh", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

def test_open_chart_recovers_after_the_plant_inventory_updates(browser_page):
    page, _, panel, calls = open_chart(browser_page, "await-inventory")
    expect(panel.get_by_text("Waiting for inventory.", exact=False)).to_be_visible()
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
      detail: {type:'changes', changes:[{site_id:'outside-scope', topic:'collection'}]},
    }))""")
    assert calls == ["GET"]
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
      detail: {type:'ready'},
    }))""")
    expect(panel.locator(".power-chart-key").first).to_be_visible()
    assert calls == ["GET", "GET", "POST"]


def test_chart_automatically_retries_the_throttled_step_after_retry_after(browser_page):
    page, _, panel, calls = open_chart(browser_page, "throttled")
    deferred = panel.get_by_text("Chart data is temporarily unavailable.", exact=False)
    expect(deferred).to_be_visible()
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'ready'}}))""")
    page.clock.run_for(14000)
    assert calls == ["GET"]
    page.clock.run_for(13000)
    page.wait_for_function("document.querySelector('.device-vendor-chart-panel input[type=date]').value")
    expect(deferred).to_be_visible()
    assert calls == ["GET", "GET", "POST"]
    page.clock.run_for(15000)
    assert calls == ["GET", "GET", "POST"]
    page.clock.run_for(22000)
    expect(panel.locator(".power-chart-key").first).to_be_visible()
    assert calls == ["GET", "GET", "POST", "POST"]
