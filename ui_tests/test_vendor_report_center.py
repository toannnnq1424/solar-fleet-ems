"""Route, in-place update and source-granularity checks in an isolated browser."""

import csv
import io
import zipfile
from xml.etree import ElementTree

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_station_comparison_setup_persists_and_restores_without_loading_reports(browser_page, language, width):
    page, origin = browser_page
    vi = language == "vi"
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 880})
    page.goto(origin + "/#reports/station-report")
    assert page.locator('.vendor-report-command-bar').evaluate(
        'el => getComputedStyle(el).borderBlockEndWidth') == '0px'

    def open_comparison():
        page.get_by_role("button", name="So sánh nhà máy" if vi else "Compare plants", exact=True).click()
        setup = page.locator(".multi-report-preference")
        setup.locator("summary").click()
        return setup

    setup = open_comparison()
    choice = page.locator('.multi-report-choices input[value="SIM-SITE-2"]')
    choice.check()
    page.get_by_label("Khoảng báo cáo" if vi else "Report interval", exact=True).select_option("week")
    page.get_by_label("Cột tổng hợp" if vi else "Summary column", exact=True).select_option("average")
    setup.get_by_role("button", name="Lưu thiết lập hiện tại" if vi else "Save current setup", exact=True).click()
    expect(setup.get_by_role('status')).to_have_text("Đã lưu thiết lập vào tài khoản." if vi else "Setup saved to your account.")

    page.reload()
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    setup = open_comparison()
    expect(choice).not_to_be_checked()
    setup.get_by_role("button", name="Dùng thiết lập đã lưu" if vi else "Use saved setup", exact=True).click()
    expect(choice).to_be_checked()
    expect(page.get_by_label("Khoảng báo cáo" if vi else "Report interval", exact=True)).to_have_value("week")
    expect(page.get_by_label("Cột tổng hợp" if vi else "Summary column", exact=True)).to_have_value("average")
    expect(page.locator('.multi-report-output')).to_be_empty()
    setup.get_by_role("button", name="Bỏ thiết lập đã lưu" if vi else "Clear saved setup", exact=True).click()
    expect(setup.get_by_role('status')).to_have_text("Đã bỏ thiết lập đã lưu." if vi else "Saved setup cleared.")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


@pytest.mark.parametrize("language,width", [("vi",390),("en",1440)])
def test_saved_vendor_reports_load_explicitly_and_follow_plant_selection(browser_page, language, width):
    page, origin = browser_page
    calls = []
    fail_next_page = True
    forbidden = False

    def reports(route):
        nonlocal fail_next_page
        target = route.request.url.split("/")[-2]
        body = route.request.post_data_json
        calls.append((target, body))
        if forbidden:
            route.fulfill(status=403, json={"detail": "forbidden"})
            return
        if body["page"] == 2 and fail_next_page:
            fail_next_page = False
            route.fulfill(status=502, json={"detail": "request_failed"})
            return
        route.fulfill(json={"device_id":target, "available":True,"page":body["page"],"has_more":body["page"]==1,"reports":[
            {"name":"Fixture vendor XLSX", "created_text":"2026-11-11 15:00:00","state":"READY",
             "download_url":"https://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/reports/fixture.xlsx"},
        ]})

    page.route("**/api/devices/*/station-saved-reports",reports)

    def fleet(route):
        response = route.fetch()
        data = response.json()
        first = data["devices"][0]
        data["sites"][0]["integration_id"] = first["integration_id"]
        data["devices"] += [
            {**first,"id":"removed-inverter","name":"A removed","metadata":{"discovery_missing":True}},
            {**first,"id":"manual-inverter","name":"A manual","integration_id":"manual-asset"},
        ]
        route.fulfill(response=response,json=data)

    page.route("**/api/fleet",fleet)
    login(page,origin,"ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width":width,"height":900})
    page.goto(origin+"/#reports/station-report")
    root = page.locator(".vendor-saved-reports")
    root.locator("summary").click()
    assert not calls
    root.get_by_role("button",name="Đọc báo cáo đã lưu" if language=="vi" else "Read saved reports").click()
    expect(root).to_contain_text("Fixture vendor XLSX")
    download = root.get_by_role("link",name="Tải XLSX" if language=="vi" else "Download XLSX")
    expect(download).to_have_attribute("rel","noopener noreferrer")
    expect(download).to_have_attribute("href", "https://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/reports/fixture.xlsx")
    assert len(calls)==1 and calls[0][1]=={"page":1}
    assert calls[0][0]=="SIM-DEVICE-0"
    previous = root.get_by_role("button",name="Trang trước" if language=="vi" else "Previous page")
    next_page = root.get_by_role("button",name="Trang sau" if language=="vi" else "Next page")
    expect(previous).to_be_disabled()
    next_page.click()
    expect(root.get_by_role("status")).to_contain_text(
        "Đang hiển thị trang 1" if language == "vi" else "Showing page 1"
    )
    expect(download).to_be_visible()
    expect(previous).to_be_disabled()
    root.get_by_role("button", name="Thử lại trang báo cáo" if language == "vi" else "Retry report page").click()
    expect(next_page).to_be_disabled()
    expect(previous).to_be_enabled()
    previous.click()
    expect(previous).to_be_disabled()
    assert [body["page"] for _,body in calls]==[1,2,2,1]
    forbidden = True
    root.get_by_role("button", name="Đọc báo cáo đã lưu" if language == "vi" else "Read saved reports").click()
    expect(root.get_by_role("status")).to_contain_text(
        "Phạm vi đã thay đổi" if language == "vi" else "The scope changed"
    )
    expect(download).to_have_count(0)
    expect(root.get_by_role("button", name="Đọc báo cáo đã lưu" if language == "vi" else "Read saved reports")).to_be_disabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    chooser = page.get_by_label("Chọn nhà máy" if language=="vi" else "Choose plant")
    chooser.select_option(index=1)
    expect(page.locator(".vendor-saved-reports")).not_to_contain_text("Fixture vendor XLSX")
    assert len(calls)==5


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_station_report_uses_calendar_day_independently_of_measurement_clock(browser_page, language, width):
    page, origin = browser_page
    window = {"end": "2026-11-03", "total": 3}

    def overview(route):
        response = route.fetch()
        body = response.json()
        body["vendor_report"] = {
            "vendor": "SVE", "source_clock": "2026-11-01T23:58:00", "calendar_day": "2026-11-03",
            "daily_energy": [
                {"start_date": f"2026-11-0{day}", "end_date": f"2026-11-0{day}",
                 "generation_kwh": day - 1, "consumption_kwh": 3 if day != 2 else None}
                for day in range(1, 4)
            ],
            "periods": {"month": {"start_date": "2026-11-01", "end_date": window["end"],
                                  "generation_kwh": window["total"], "aggregation": "complete_daily_buckets"}},
        }
        route.fulfill(response=response, json=body)

    def fleet(route):
        response = route.fetch()
        data = response.json()
        for site in data["sites"]:
            site.update(name="SVE test plant", vendor="SVE")
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    page.route("**/api/sites/*/overview-summary", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 820})
    page.goto(origin + "/#reports/station-report")
    grid = page.get_by_role("region", name="Bảng điện năng theo ngày" if language == "vi" else "Daily energy table")
    generation = grid.get_by_role("row").filter(
        has=page.get_by_role("rowheader", name="Sản lượng" if language == "vi" else "Generation", exact=True))
    consumption = grid.get_by_role("row").filter(
        has=page.get_by_role("rowheader", name="Tiêu thụ" if language == "vi" else "Consumption", exact=True))
    if width < 700:
        back = page.get_by_role("button", name="Ngày trước" if language == "vi" else "Earlier dates", exact=True)
        forward = page.get_by_role("button", name="Ngày sau" if language == "vi" else "Later dates", exact=True)
        expect(generation.get_by_role("cell")).to_have_text(["3", "0"])
        expect(consumption.get_by_role("cell")).to_have_text(["—", "3"])
        assert grid.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
        forward.click()
        expect(generation.get_by_role("cell")).to_have_text(["3", "1"])
        expect(consumption.get_by_role("cell")).to_have_text(["—", "—"])
        forward.click()
        expect(generation.get_by_role("cell")).to_have_text(["3", "2"])
        expect(consumption.get_by_role("cell")).to_have_text(["—", "3"])
        back.click()
        back.click()
    else:
        expect(generation.get_by_role("cell")).to_have_text(["3", "0", "1", "2"])
        expect(consumption.get_by_role("cell")).to_have_text(["—", "3", "—", "3"])
    total = page.locator('.station-report-matrix [data-metric="generation_kwh"]')
    expect(total).to_contain_text("3/3 ngày có số liệu" if language == "vi" else "3/3 days with readings")
    # The browser region is en-GB in both UI languages.
    expect(page.get_by_role("option", name="November 2026", exact=True)).to_have_count(1)
    total.focus()
    expect(total.get_by_role("tooltip")).to_contain_text(
        "Cộng đủ các ngày" if language == "vi" else "Sum of all calendar days")
    window.update(end="2026-11-30", total=999)
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'reset'}}))""")
    # A full-month vendor total cannot stand in for the visible three days.
    expect(total.get_by_role("tooltip", include_hidden=True)).to_contain_text(
        "Cộng các ngày đã nhận" if language == "vi" else "Sum of received days")
    expect(generation.get_by_role("cell")).to_have_text(["3", "0"] if width < 700 else ["3", "0", "1", "2"])
    plant = page.get_by_label("Chọn nhà máy" if language == "vi" else "Choose plant").input_value()
    with page.expect_download() as download:
        page.get_by_role("button", name="Tải CSV" if language == "vi" else "Download CSV", exact=True).click()
    with download.value.path().open(encoding="utf-8-sig") as source:
        headers, *rows = csv.reader(source)
    assert headers[:3] == (["Nhà máy", "Hãng", "Mã nhà máy"] if language == "vi" else ["Plant", "Vendor", "Plant ID"])
    assert headers[-3:] == ["2026-11-01", "2026-11-02", "2026-11-03"]
    assert rows[0] == ["SVE test plant", "SVE", plant, "Sản lượng (kWh)" if language == "vi" else "Generation (kWh)",
                       "3", "0", "1", "2"]
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.unroute_all(behavior="wait")


def test_station_matrix_keeps_scope_date_window_and_missing_days(browser_page):
    page, origin = browser_page
    live = {"value": 0}

    def overview(route):
        response = route.fetch()
        body = response.json()
        body["vendor_report"] = {
            "source_clock": "2026-11-15T13:00:00",
            "daily_energy": [
                {"start_date": "2026-11-01", "end_date": "2026-11-01", "generation_kwh": live["value"]},
                {"start_date": "2026-11-03", "end_date": "2026-11-03", "generation_kwh": 12},
            ],
            "periods": {"month": {"start_date": "2026-11-01", "end_date": "2026-11-15", "generation_kwh": 41}},
        }
        route.fulfill(response=response, json=body)

    page.route("**/api/sites/*/overview-summary", overview)
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": 1024, "height": 768})
    page.goto(origin + "/#reports/comparison")
    page.get_by_role("tab", name="Station report", exact=True).click()
    grid = page.get_by_role("region", name="Daily energy table")
    expect(grid).to_be_visible()
    generation = grid.get_by_role("row").filter(has=page.get_by_role("rowheader", name="Generation", exact=True))
    expect(generation.get_by_role("cell").nth(0)).to_have_text("41")
    expect(generation.get_by_role("cell").nth(1)).to_have_text("0")
    expect(generation.get_by_role("cell").nth(2)).to_have_text("—")
    assert grid.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    next_dates = page.get_by_role("button", name="Later dates", exact=True)
    back_dates = page.get_by_role("button", name="Earlier dates", exact=True)
    next_dates.click()
    heads = grid.get_by_role("columnheader").all_text_contents()
    page.evaluate("window.reportScope = document.querySelector('.vendor-report-scope')")
    live["value"] = 3
    with page.expect_response(lambda response: "/overview-summary" in response.url and response.ok):
        page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'reset'}}))""")
    expect(grid.get_by_role("columnheader")).to_have_text(heads)
    back_dates.click()
    expect(generation.get_by_role("cell").nth(1)).to_have_text("3")
    assert page.evaluate("window.reportScope === document.querySelector('.vendor-report-scope')")
    page.get_by_role("checkbox", name="Show totals").uncheck()
    expect(grid.get_by_role("columnheader", name="Total", exact=True)).to_have_count(0)
    with page.expect_download() as export:
        page.get_by_role("button", name="Download CSV").click()
    csv = export.value.path().read_text(encoding="utf-8-sig")
    assert '"2026-11-01","2026-11-02","2026-11-03"' in csv
    assert '"Generation (kWh)",3,,12' in csv
    page.get_by_role("button", name="Operation report", exact=True).click()
    expect(page.locator("solar-station-history")).to_be_visible()
    expect(grid).to_be_hidden()


def test_inverter_report_opens_metric_rows_and_keeps_source_spacing(browser_page):
    page, origin = browser_page
    calls = []

    def chart(route):
        device_id = route.request.url.split("/")[-2]
        common = {"device_id": device_id, "timezone": "UTC+07:00"}
        if route.request.method == "GET":
            route.fulfill(json={**common, "available": True, "today": "2026-11-10", "groups": [
                {"id": "operating", "kind": "operation"},
                {"id": "energy", "kind": "energy", "periods": ["day", "week", "month"]},
            ]})
            return
        body = route.request.post_data_json
        calls.append(body)
        day = body["day"]
        timestamps = [day + "T12:00:00+07:00", day + "T12:05:00+07:00"]
        route.fulfill(json={**common, **body, "quality": "VENDOR_REPORTED", "control_eligible": False,
                           "timestamps": timestamps, "series": [
                               {"id": "ac", "unit": "kW", "label": "AC", "values": [0, None]}]})

    page.route("**/api/devices/*/charts", chart)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#reports/inverter-report")
    expect(page.get_by_label("Choose inverter", exact=True)).to_be_visible()
    expect(page.locator(".vendor-report-subject-context")).to_contain_text("SIMULATOR plant 1 · Deye")
    assert not calls
    page.get_by_role("button", name="Load report", exact=True).click()
    grid = page.get_by_role("region", name="Operation monitoring")
    expect(grid.get_by_role("columnheader", name="12:05", exact=True)).to_be_visible()
    expect(grid.get_by_role("columnheader", name="12:01", exact=True)).to_have_count(0)
    expect(grid.get_by_role("cell").nth(0)).to_have_text("0 kW")
    expect(grid.get_by_role("cell").nth(1)).to_have_text("—")
    for width in (390, 1024, 1440):
        page.set_viewport_size({"width": width, "height": 768})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.get_by_role("button", name="Statistical report", exact=True).click()
    page.get_by_role("button", name="Load report", exact=True).click()
    expect(page.get_by_label("Chart period", exact=True)).to_have_value("month")
    expect(page.get_by_role("region", name="Energy monitoring")).to_be_visible()
    with page.expect_download() as download:
        page.get_by_role("button", name="Download SolarOne Excel", exact=True).click()
    assert download.value.suggested_filename == "solarone-inverter-2026-11-10.xlsx"
    assert calls == [{"group": "operating", "day": "2026-11-10"},
                     {"group": "energy", "day": "2026-11-10", "period": "month"}]


def test_inverter_report_switches_vendor_capabilities_with_the_selection(browser_page):
    page, origin = browser_page

    def fleet(route):
        response = route.fetch()
        data = response.json()
        first, second = data["devices"][:2]
        second.update(site_id=first["site_id"], integration_id="other-connection",
                      identity={**second["identity"], "vendor": "SVE"},
                      name="SVE inverter " + second["vendor_id"])
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#reports/inverter-report")
    subject = page.get_by_label("Choose inverter", exact=True)
    subject.select_option("SIM-DEVICE-1")
    assert " · " not in subject.locator("option:checked").inner_text()
    expect(page.locator(".vendor-report-subject-context")).to_contain_text("SIMULATOR plant 1 · SVE")
    minutes = page.get_by_role("button", name="Minute interval report", exact=True)
    expect(minutes).to_be_visible()
    expect(page.get_by_role("button", name="Compare by time", exact=True)).to_be_hidden()
    minutes.click()
    options = page.get_by_label("Report interval", exact=True).locator("option")
    expect(options).to_have_count(1)
    expect(options).to_have_text("5 min")
    page.get_by_role("button", name="Back to device chart", exact=True).click()
    original = page.get_by_role("link", name="Open SVE Monitoring for the original Excel file", exact=True)
    expect(original).to_have_count(0)
    page.get_by_role("button", name="Statistical report", exact=True).click()
    expect(original).to_have_attribute("href", "https://monitoring.sve.vn/dist/")
    expect(original).to_have_attribute("rel", "noopener noreferrer")
    subject.select_option("SIM-DEVICE-0")
    expect(original).to_have_count(0)
    page.get_by_role("button", name="Operation report", exact=True).click()
    expect(page.get_by_role("button", name="Minute interval report", exact=True)).to_be_visible()


def test_compare_inverters_aligns_actual_instants_and_preserves_gaps(browser_page):
    page, origin = browser_page
    page.route("**/api/devices/*/report-context", lambda route: route.fulfill(json={"context": "fixture-context"}))
    chart_targets = []
    unavailable = set()

    def fleet(route):
        response = route.fetch()
        body = response.json()
        first = body["devices"][0]
        body["devices"].append({**first, "id": "inverter-b", "vendor_id": "TEST-INVERTER-B",
                                "name": "Inverter B"})
        route.fulfill(response=response, json=body)

    def chart(route):
        target = route.request.url.split("/")[-2]
        shared = {"device_id": target, "timezone": "UTC+07:00"}
        if route.request.method == "GET":
            route.fulfill(json={**shared, "available": True, "today": "2026-11-10", "max_days": 15,
                                "groups": [{"id": "op", "kind": "operation"}]})
            return
        chart_targets.append(target)
        if target in unavailable:
            route.fulfill(status=503, json={"detail": "fixture unavailable"})
            return
        if target == "inverter-b":
            stamps = ["2026-11-10T05:00:00.000102Z", "2026-11-10T05:02:00Z"]
            values = [8, 9]
        else:
            stamps = ["2026-11-10T12:00:00.000101+07:00", "2026-11-10T12:00:00.000102+07:00"]
            values = [0, 2]
        route.fulfill(json={**shared, **route.request.post_data_json, "quality": "VENDOR_REPORTED", "context": "fixture-context",
                           "control_eligible": False, "timestamps": stamps,
                           "series": [{"id": "ac", "label": "AC", "unit": "kW", "values": values}]})

    page.route("**/api/fleet", fleet)
    page.route("**/api/devices/*/charts", chart)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#reports/inverter-report")
    page.get_by_role("button", name="Compare by time", exact=True).click()
    expect(page.get_by_role("checkbox", name="Inverter B", exact=False)).to_be_checked()
    assert not chart_targets
    page.get_by_role("button", name="Load report", exact=True).click()
    grid = page.get_by_role("region", name="Multi-inverter operation table")
    expect(grid.get_by_role("columnheader", name="12:00:00.000101", exact=True)).to_be_visible()
    expect(grid.get_by_role("columnheader", name="12:00:00.000102", exact=True)).to_be_visible()
    assert len(chart_targets) == 2
    assert "inverter-b" in chart_targets
    cells = grid.get_by_role("row").filter(has=page.get_by_role("rowheader", name="AC (kW)", exact=True))
    values = [row.get_by_role("cell").all_text_contents() for row in cells.all()]
    assert sorted(values) == sorted([["—", "8", "9"], ["0", "2", "—"]])
    with page.expect_download() as exported:
        page.get_by_role("button", name="Download CSV", exact=True).click()
    csv = exported.value.path().read_text(encoding="utf-8-sig")
    assert '"2026-11-10T05:00:00.000101000Z","2026-11-10T05:00:00.000102000Z"' in csv
    assert '"AC","kW",0,2,' in csv
    assert '"AC","kW",,8,9' in csv
    with page.expect_download() as exported_bundle:
        page.get_by_role("button", name="Download ZIP by inverter", exact=True).click()
    with zipfile.ZipFile(exported_bundle.value.path()) as archive:
        assert len(archive.namelist()) == 2
        assert archive.testzip() is None
        entries = [archive.read(name).decode("utf-8-sig") for name in archive.namelist()]
        assert sum('TEST-INVERTER-B' in entry for entry in entries) == 1
        assert all('"Plant","Vendor","Inverter","Serial number","Timezone"' in entry for entry in entries)
        assert any('2026-11-10T12:00:00.000101+07:00' in entry for entry in entries)
    blocked = []
    page.on("download", lambda download: blocked.append(download.suggested_filename))

    def scope_changed(route):
        if route.request.url.endswith("inverter-b/report-context"):
            route.fulfill(json={"context": "changed-context"})
        else:
            route.fulfill(json={"context": "fixture-context"})

    page.route("**/api/devices/*/report-context", scope_changed)
    page.get_by_role("button", name="Download CSV", exact=True).click()
    expect(grid).to_have_count(0)
    expect(page.locator(".multi-report-export-status")).to_contain_text("Inverter access or source changed.")
    assert blocked == [] and len(chart_targets) == 2
    unavailable.add("inverter-b")
    page.get_by_role("button", name="Load report", exact=True).click()
    expect(page.get_by_text("1 / 2 inverters with readings", exact=True)).to_be_visible()
    expect(page.get_by_text("Readings unavailable for Inverter B.", exact=True)).to_be_visible()
    expect(grid.get_by_role("columnheader", name="12:02", exact=True)).to_have_count(0)
    page.set_viewport_size({"width": 390, "height": 820})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.get_by_role("checkbox", name="Inverter B", exact=False).uncheck()
    expect(grid).to_have_count(0)
    expect(page.get_by_role("button", name="Load report", exact=True)).to_be_disabled()
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize(("vendor", "step", "policy"), [
    ("GoodWe", 1, "VENDOR_GRID"), ("Deye", 5, "LATEST_NATIVE_PER_SLOT"),
])
def test_minute_interval_report_is_batched_and_keeps_zero_and_null(browser_page, vendor, step, policy):
    page, origin = browser_page
    page.route("**/api/devices/*/report-context", lambda route: route.fulfill(json={"context": "fixture-context"}))
    calls = []

    if vendor == "GoodWe":
        def fleet(route):
            response = route.fetch()
            data = response.json()
            first = data["devices"][0]
            first["identity"]["vendor"] = vendor
            route.fulfill(response=response, json=data)
        page.route("**/api/fleet", fleet)

    def batch(route):
        body = route.request.post_data_json
        calls.append(body)
        day = body["day"] or "2026-11-10"
        route.fulfill(json={"day":day, "interval_minutes":body["interval_minutes"], "source":"VENDOR_CLOUD",
            "sample_policy":policy,
            "charts":[{"device_id":body["device_ids"][0], "group":"device_operation_report", "day":day,
                       "timezone":"UTC+07:00", "quality":"VENDOR_REPORTED","context":"fixture-context", "control_eligible":False,
                       "timestamps":[day+"T12:00:00+07:00",day+f"T12:{step:02d}:00+07:00"],
                       "series":[{"id":"qAc","label":"reactive_power","unit":"kVar","values":[0,None]}]}]})

    page.route("**/api/reports/device-operation",batch)
    login(page,origin,"ui-admin")
    page.goto(origin+"/#reports/inverter-report")
    page.get_by_role("button",name="Minute interval report",exact=True).click()
    page.get_by_label("Report interval",exact=True).select_option(str(step))
    assert not calls
    page.get_by_role("button",name="Load report",exact=True).click()
    grid = page.get_by_role("region",name="Minute interval operation table")
    expect(grid.get_by_role("columnheader",name=f"12:{step:02d}",exact=True)).to_be_visible()
    if vendor == "Deye":
        expect(page.get_by_label("Report interval",exact=True).locator("option")).to_have_text(["5 min"])
        expect(page.get_by_text("Last native sample per interval", exact=False)).to_be_visible()
    expect(grid.get_by_role("rowheader",name="Reactive power (kVar)")).to_be_visible()
    expect(grid.get_by_role("cell").nth(0)).to_have_text("0")
    expect(grid.get_by_role("cell").nth(1)).to_have_text("—")
    assert len(calls) == 1 and calls[0]["interval_minutes"] == step and calls[0]["day"] is None
    with page.expect_download() as download:
        page.get_by_role("button", name="Download SolarOne Excel", exact=True).click()
    assert download.value.suggested_filename == f"solarone-inverters-2026-11-10-{step}min.xlsx"
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(download.value.path()) as workbook:
        assert workbook.testzip() is None
        sheet = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
        assert sheet.findtext(".//s:c[@r='I2']/s:v", namespaces=ns) == "0"
        assert sheet.find(".//s:c[@r='J2']", ns) is None
        assert sheet.findtext(".//s:c[@r='G2']/s:is/s:t", namespaces=ns) == "Reactive power"
        assert sheet.findtext(".//s:c[@r='J1']/s:is/s:t", namespaces=ns) == f"2026-11-10T12:{step:02d}:00+07:00"
    assert len(calls) == 1
    page.set_viewport_size({"width":390,"height":820})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    if vendor == "GoodWe":
        page.get_by_label("Report interval",exact=True).select_option("5")
    else:
        date_input = page.get_by_label("Report date", exact=True)
        date_input.fill("2026-11-09")
        date_input.blur()
    expect(grid).to_have_count(0)


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_station_batch_uses_calendar_and_discloses_partial_average(browser_page, language, width):
    page, origin = browser_page
    vi = language == "vi"

    def overview(route):
        first = route.request.url.split("/")[-2].endswith("-0")
        cutoff = "2026-11-03" if first else "2026-11-02"
        days = [0, 2, 48] if first else [4, 3]
        route.fulfill(json={"vendor_report": {
            "source_clock": "2026-11-03 12:00:00",
            "calendar_day": cutoff,
            "daily_energy": [{"start_date": f"2026-11-0{day}", "end_date": f"2026-11-0{day}",
                              "generation_kwh": value, "consumption_kwh": 2 if day == 1 else None}
                             for day, value in enumerate(days, 1)],
            "periods": {"month": {"start_date": "2026-11-01", "end_date": cutoff,
                                 "generation_kwh": 50 if first else 8}},
        }})

    def fleet(route):
        response = route.fetch()
        data = response.json()
        for site in data["sites"]:
            site.update(name="Duplicate plant – Điện", vendor="SVE")
        route.fulfill(response=response, json=data)

    page.route("**/api/fleet", fleet)
    page.route("**/api/sites/*/station-energy-period", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 820})
    page.goto(origin + "/#reports/station-report")
    plant_id = "Mã nhà máy" if vi else "Plant ID"
    name_prefix = f"Duplicate plant – Điện · SVE · {plant_id}"
    expect(page.get_by_label("Chọn nhà máy" if vi else "Choose plant")
           .get_by_role("option", name=name_prefix, exact=False)).to_have_count(3)
    page.get_by_role("button", name="So sánh nhà máy" if vi else "Compare plants", exact=True).click()
    page.get_by_role("button", name="Tải báo cáo" if vi else "Load report", exact=True).click()
    grid = page.get_by_role("region", name="So sánh báo cáo trạm" if vi else "Station report comparison")
    expect(grid).to_be_visible()
    sections = grid.locator(".time-matrix-group")
    expect(sections).to_have_count(2)
    labels = sections.all_text_contents()
    assert len(set(labels)) == 2 and all(name_prefix in label for label in labels)
    generation = "Sản lượng" if vi else "Generation"
    rows = grid.get_by_role("row").filter(has=page.get_by_role("rowheader", name=generation, exact=True))
    expect(rows.nth(0).get_by_role("cell")).to_have_text(["2", "0", "2"])
    expect(rows.nth(1).get_by_role("cell")).to_have_text(["8", "4", "3"])
    consumption = "Tiêu thụ" if vi else "Consumption"
    incomplete = grid.get_by_role("row").filter(has=page.get_by_role("rowheader", name=consumption, exact=True))
    expect(incomplete.nth(0).get_by_role("cell")).to_have_text(["—", "2", "—"])
    with page.expect_download() as download:
        page.get_by_role("button", name="Tải CSV" if vi else "Download CSV", exact=True).click()
    with download.value.path().open(encoding="utf-8-sig") as csv_file:
        header, *data = csv.reader(csv_file)
    assert header[:3] == (["Nhà máy", "Hãng", plant_id] if vi else ["Plant", "Vendor", plant_id])
    assert header[-2:] == ["2026-11-01", "2026-11-02"]
    assert [(row[4], row[-2:]) for row in data if row[3] == generation] == [
        ("2", ["0", "2"]), ("8", ["4", "3"]),
    ]
    with page.expect_download() as zipped:
        page.get_by_role("button", name="Tải ZIP theo nhà máy" if vi else "Download ZIP by plant", exact=True).click()
    assert zipped.value.suggested_filename == "station-comparison-2026-11-01.zip"
    with zipfile.ZipFile(zipped.value.path()) as archive:
        assert archive.testzip() is None
        names = archive.namelist()
        assert names == [f"{number}-Duplicate-plant-Điện-SVE-2026-11-01.csv" for number in (1, 2)]
        for name, site_id in zip(names, ("SIM-SITE-0", "SIM-SITE-1"), strict=True):
            with io.TextIOWrapper(archive.open(name), encoding="utf-8-sig", newline="") as source:
                assert list(csv.reader(source)) == [header, *(row for row in data if row[2] == site_id)]
    expect(page.get_by_text("2 / 2 nhà máy có báo cáo" if vi else "2 / 2 plants with reports",
                            exact=True)).to_be_visible()
    summary = page.get_by_label("Cột tổng hợp" if vi else "Summary column", exact=True)
    summary.select_option("average")
    name = "Trung bình có mẫu" if vi else "Observed average"
    expect(grid.get_by_role("columnheader", name=name, exact=True)).to_be_visible()
    assert ("2 ngày" if vi else "2 days") in grid.inner_text()
    summary.select_option("off")
    expect(grid.get_by_role("columnheader", name=name, exact=True)).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_station_comparison_refreshes_selected_sites_and_clears_revoked_rows(browser_page):
    page, origin = browser_page
    value, revoked = 1, False
    calls = []

    def overview(route):
        site = route.request.url.split("/")[-2]
        calls.append(site)
        if revoked and site == "SIM-SITE-0":
            route.fulfill(status=403, json={"detail": "site_access_denied"})
            return
        reading = value if site == "SIM-SITE-0" else 3
        route.fulfill(json={"vendor_report": {
            "calendar_day": "2026-11-20",
            "daily_energy": [{"start_date": f"2026-11-{day:02}", "end_date": f"2026-11-{day:02}",
                              "generation_kwh": reading} for day in range(1, 21)],
        }})

    page.route("**/api/sites/*/station-energy-period", overview)
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": 1024, "height": 780})
    page.goto(origin + "/#reports/station-report")
    page.get_by_role("button", name="Compare plants", exact=True).click()
    page.get_by_role("button", name="Load report", exact=True).click()
    grid = page.get_by_role("region", name="Station report comparison")
    generation = grid.get_by_role("row").filter(
        has=page.get_by_role("rowheader", name="Generation", exact=True))
    expect(generation.nth(0).get_by_role("cell").first).to_have_text("20")
    expect(generation.nth(1).get_by_role("cell").first).to_have_text("60")
    period = page.get_by_label("Comparison dates", exact=True)
    selected_period = period.input_value()
    grid.focus()
    grid.evaluate("el => { el.scrollLeft = 225; }")
    assert grid.evaluate("el => el.scrollLeft") == 225

    def signal(site):
        page.evaluate("""site => document.dispatchEvent(new CustomEvent('solar-readings-ready', {
          detail:{type:'changes', changes:[{site_id:site, topic:'telemetry'}]}
        }))""", site)

    value = 7
    calls.clear()
    signal("SIM-SITE-2")
    page.wait_for_timeout(150)
    assert not calls
    signal("SIM-SITE-0")
    expect(generation.nth(0).get_by_role("cell").first).to_have_text("140")
    assert set(calls) == {"SIM-SITE-0", "SIM-SITE-1"}
    assert period.input_value() == selected_period
    assert grid.evaluate("el => el.scrollLeft") == 225
    expect(grid).to_be_focused()

    revoked = True
    signal("SIM-SITE-0")
    expect(page.get_by_text("1 / 2 plants with reports · 1 plant access unavailable", exact=True)).to_be_visible()
    expect(generation).to_have_count(1)
    expect(generation.first.get_by_role("cell").first).to_have_text("60")
    expect(grid).not_to_contain_text("140")
    with page.expect_download() as download:
        page.get_by_role("button", name="Download CSV", exact=True).click()
    with download.value.path().open(encoding="utf-8-sig") as source:
        _, *rows = csv.reader(source)
    assert {row[2] for row in rows} == {"SIM-SITE-1"}
    expect(page.get_by_text("1 / 2 plants have data for Excel or ZIP export", exact=True)).to_be_visible()
    bundle = page.get_by_role("button", name="Download ZIP by plant", exact=True)
    with page.expect_download() as zipped:
        bundle.click()
    with zipfile.ZipFile(zipped.value.path()) as archive:
        name, = archive.namelist()
        with io.TextIOWrapper(archive.open(name), encoding="utf-8-sig", newline="") as source:
            _, *zipped_rows = csv.reader(source)
        assert zipped_rows == rows
    coverage = page.locator('.multi-report-coverage')
    coverage.locator('summary').click()
    expect(coverage.locator('.multi-report-coverage-row')).to_have_count(1)
    expect(coverage).to_contain_text('Generation · 20/20 days with readings')
    expect(coverage).not_to_contain_text('SIMULATOR plant 1')


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1024)])
def test_station_comparison_retries_one_plant_without_changing_loaded_period(browser_page, language, width):
    page, origin = browser_page
    vi = language == "vi"
    missing = None
    calls = []

    def overview(route):
        site = route.request.url.split("/")[-2]
        calls.append(site)
        if site == "SIM-SITE-0" and missing == "error":
            route.fulfill(status=503, json={"detail": "FIXTURE_TEMPORARY_ERROR"})
            return
        if site == "SIM-SITE-0" and missing == "empty":
            route.fulfill(json={"vendor_report": None})
            return
        end = 10 if site == "SIM-SITE-0" else 12
        route.fulfill(json={"vendor_report": {
            "calendar_day": f"2026-11-{end}",
            "daily_energy": [{"start_date": f"2026-11-{day:02}", "end_date": f"2026-11-{day:02}",
                              "generation_kwh": 0 if site == "SIM-SITE-0" else 2} for day in range(1, end + 1)],
        }})

    page.route("**/api/sites/*/station-energy-period", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(origin + "/#reports/station-report")
    page.get_by_role("button", name="So sánh nhà máy" if vi else "Compare plants", exact=True).click()
    load = page.get_by_role("button", name="Tải báo cáo" if vi else "Load report", exact=True)
    load.click()
    period = page.get_by_label("Khoảng ngày so sánh" if vi else "Comparison dates", exact=True)
    grid = page.get_by_role("region", name="So sánh báo cáo trạm" if vi else "Station report comparison")
    generation = grid.get_by_role("row").filter(has=page.get_by_role("rowheader",
        name="Sản lượng" if vi else "Generation", exact=True))
    expect(generation.nth(0).get_by_role("cell").first).to_have_text("0")
    expect(generation.nth(1).get_by_role("cell").first).to_have_text("20")
    dates = period.locator("option:checked").inner_text()
    missing = "error"
    load.click()
    coverage = page.locator(".multi-report-coverage")
    expect(coverage).to_have_attribute("open", "")
    failed = coverage.locator('[data-coverage-site="SIM-SITE-0"]')
    expect(failed).to_contain_text("Đang hiện số liệu lần trước" if vi else "Showing previous readings")
    expect(generation.first.get_by_role("cell").first).to_have_text("0")
    expect(generation.nth(1).get_by_role("cell").first).to_have_text("20")
    page.get_by_role("button", name="Tải CSV" if vi else "Download CSV", exact=True).click()
    expect(page.locator(".multi-report-export-status")).to_contain_text(
        "Thử lại các nhà máy" if vi else "Retry plants showing previous readings")
    assert period.locator("option:checked").inner_text() == dates

    missing = "empty"
    calls.clear()
    failed.get_by_role("button").click()
    expect(failed).to_contain_text("Chưa nhận báo cáo" if vi else "No report received")
    assert calls == ["SIM-SITE-0"]
    expect(generation.first.get_by_role("cell").first).to_have_text("20")

    missing = None
    calls.clear()
    failed.get_by_role("button").click()
    expect(failed.get_by_role("button")).to_have_count(0)
    expect(generation.nth(0).get_by_role("cell").first).to_have_text("0")
    expect(generation.nth(1).get_by_role("cell").first).to_have_text("20")
    assert calls == ["SIM-SITE-0"]
    assert period.locator("option:checked").inner_text() == dates
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_inverter_statistics_only_totals_complete_calendar_days(browser_page):
    page, origin = browser_page
    page.route("**/api/devices/*/report-context", lambda route: route.fulfill(json={"context": "fixture-context"}))

    def fleet(route):
        response = route.fetch()
        body = response.json()
        first = body["devices"][0]
        body["devices"].append({**first,"id":"inverter-b","vendor_id":"TEST-STAT-B","name":"Inverter B"})
        route.fulfill(response=response,json=body)

    def chart(route):
        target = route.request.url.split("/")[-2]
        common = {"device_id":target,"timezone":"Asia/Ho_Chi_Minh"}
        if route.request.method == "GET":
            route.fulfill(json={**common,"available":True,"today":"2026-11-02","max_days":31,
                               "groups":[{"id":"energy","kind":"energy","periods":["day","week","month"]}]})
            return
        query = route.request.post_data_json
        route.fulfill(json={**common,**query,"start_day":"2026-11-01","end_day":"2026-11-02",
                           "quality":"VENDOR_REPORTED","context":"fixture-context","control_eligible":False,
                           "timestamps":["2026-10-31T17:00:00Z","2026-11-01T17:00:00Z"],
                           "series":[{"id":"generation","label":"generated_energy","unit":"kWh",
                                      "values":[0,None] if target == "inverter-b" else [0,5]}]})

    page.route("**/api/fleet",fleet)
    page.route("**/api/devices/*/charts",chart)
    login(page,origin,"ui-admin")
    page.goto(origin+"/#reports/inverter-report")
    page.get_by_role("button",name="Statistical report",exact=True).click()
    page.get_by_role("button",name="Compare statistics",exact=True).click()
    page.get_by_role("button",name="Load report",exact=True).click()
    grid = page.get_by_role("region",name="Multi-inverter statistics table")
    expect(grid).to_be_visible()
    rows = grid.get_by_role("row").filter(has=page.get_by_role("rowheader",name="Generated energy (kWh)"))
    expect(rows).to_have_count(2)
    cells = [row.get_by_role("cell").all_text_contents() for row in rows.all()]
    assert sorted(cells) == sorted([["—","0","—"],["5","0","5"]])
    with page.expect_download() as download:
        page.get_by_role("button", name="Download SolarOne Excel", exact=True).click()
    assert download.value.suggested_filename == "solarone-inverter-statistics-2026-11-01_2026-11-02.xlsx"
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(download.value.path()) as workbook:
        summary = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
        assert [sheet.get("name") for sheet in summary.findall(".//s:sheet", ns)] == ["Inverter 1", "Inverter 2"]
        readings = [ElementTree.fromstring(workbook.read(f"xl/worksheets/sheet{index}.xml")) for index in (1, 2)]
        assert [sheet.findtext(".//s:c[@r='I2']/s:v", namespaces=ns) for sheet in readings] == ["0", "0"]
        assert sorted(sheet.findtext(".//s:c[@r='J2']/s:v", default="", namespaces=ns) for sheet in readings) == ["", "5"]


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_statistics_discovers_periods_and_exports_native_year_buckets(browser_page, language, width):
    page, origin = browser_page
    page.route("**/api/devices/*/report-context", lambda route: route.fulfill(json={"context": "fixture-context"}))
    vi = language == "vi"
    calls = []
    supported = {"default": ["week", "month", "year"], "inverter-b": ["month", "year"]}

    def fleet(route):
        response = route.fetch()
        body = response.json()
        first = body["devices"][0]
        body["devices"].append({**first, "id": "inverter-b", "vendor_id": "YEAR-B", "name": "Inverter B"})
        route.fulfill(response=response, json=body)

    def chart(route):
        device = route.request.url.split("/")[-2]
        profile = "inverter-b" if device == "inverter-b" else "default"
        common = {"device_id": device, "timezone": "Asia/Ho_Chi_Minh"}
        if route.request.method == "GET":
            route.fulfill(json={**common, "available": True, "today": "2026-03-15", "max_days": 31,
                                "groups": [{"id": "energy", "kind": "energy", "periods": supported[profile]}]})
            return
        query = route.request.post_data_json
        calls.append(query)
        months = range(1, 13) if query["day"].startswith("2025") else range(1, 4)
        local_starts = [f'{query["day"][:4]}-{month:02d}-01T00:00:00+07:00' for month in months]
        values = [0 if month == 1 else 2 for month in months]
        if profile == "inverter-b":
            local_starts.pop(1)
            values.pop(1)
        route.fulfill(json={**common, **query, "start_day": query["day"],
                           "end_day": "2025-12-31" if query["day"].startswith("2025") else "2026-03-15",
                           "quality": "VENDOR_REPORTED", "context": "fixture-context", "control_eligible": False,
                           "timestamps": local_starts,
                           "series": [{"id": "generation", "label": "generated_energy", "unit": "kWh", "values": values}]})

    page.route("**/api/fleet", fleet)
    page.route("**/api/devices/*/charts", chart)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 850})
    page.goto(origin + "/#reports/inverter-report")
    page.get_by_role("button", name="Báo cáo thống kê" if vi else "Statistical report", exact=True).click()
    page.get_by_role("button", name="So sánh thống kê" if vi else "Compare statistics", exact=True).click()
    interval = page.get_by_label("Khoảng báo cáo" if vi else "Report interval", exact=True)
    interval.select_option("week")
    load = page.get_by_role("button", name="Tải báo cáo" if vi else "Load report", exact=True)
    load.click()
    expect(page.locator(".multi-inverter-report")).to_contain_text(
        "Kỳ vừa chọn chưa được hỗ trợ chung" if vi else "The selected period is unavailable")
    expect(interval).to_have_value("month")
    expect(interval.locator("option[value=week]")).to_have_attribute("disabled", "")
    assert not calls

    interval.select_option("year")
    year = page.get_by_label("Năm báo cáo" if vi else "Report year", exact=True)
    expect(year).to_be_visible()
    year.fill("2025")
    load.click()
    matrix = page.get_by_role("region", name="Bảng thống kê nhiều biến tần" if vi else "Multi-inverter statistics table")
    expect(matrix).to_be_visible()
    expect(page.locator(".multi-report-result-scope")).to_contain_text("2025-01-01 – 2025-12-31 · Asia/Ho_Chi_Minh")
    expect(matrix.locator("td.matrix-total")).to_have_count(2)
    assert sorted(matrix.locator("td.matrix-total").all_text_contents()) == ["22", "—"]
    assert calls == [{"group": "energy", "period": "year", "day": "2025-01-01"}] * 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    with page.expect_download() as download:
        page.get_by_role("button", name="Tải Excel SolarOne" if vi else "Download SolarOne Excel", exact=True).click()
    assert download.value.suggested_filename == "solarone-inverter-statistics-2025-01-01_2025-12-31.xlsx"
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(download.value.path()) as workbook:
        sheets = [ElementTree.fromstring(workbook.read(f"xl/worksheets/sheet{index}.xml")) for index in (1, 2)]
        sheet = next(item for item in sheets if item.findtext(".//s:c[@r='D2']/s:is/s:t", namespaces=ns) == "YEAR-B")
        assert sheet.findtext(".//s:c[@r='T1']/s:is/s:t", namespaces=ns) == "2025-12"
        assert sheet.findtext(".//s:c[@r='I2']/s:v", namespaces=ns) == "0"
        assert sheet.find(".//s:c[@r='J2']", ns) is None
        assert sheet.findtext(".//s:c[@r='H2']/s:v", namespaces=ns) == "11"

    year.fill("2026")
    load.click()
    expect(page.locator(".multi-report-result-scope")).to_contain_text("2026-01-01 – 2026-03-15")
    expect(page.locator(".multi-report-output")).to_contain_text("Tháng cuối kỳ có thể chưa đủ" if vi else "The last month may be partial")
    assert page.request.get(origin + "/api/commands").json() == []
