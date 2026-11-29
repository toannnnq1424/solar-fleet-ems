"""Compact report hierarchy on isolated fixtures; no live sessions or vendor calls."""

import pytest
from conftest import login
from playwright.sync_api import expect


def open_report(browser_page, *, language="en", summary=None, series=None, account="ui-admin", archive=None):
    page, origin = browser_page
    login(page, origin, account)

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for site in body["sites"]:
            site["vendor_report"] = None
            if site["id"] == "SIM-SITE-0":
                site["source"] = "VENDOR_CLOUD"
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet", fleet)
    page.route("**/api/sites/SIM-SITE-0/overview-summary", lambda route: route.fulfill(json={"vendor_report": None}))
    page.route("**/api/reports/analytics/summary?*", lambda route: route.fulfill(
        json={"storage_mode": "VENDOR_ON_DEMAND", **(summary or {})}))
    page.route("**/api/reports/analytics/timeseries?*", lambda route: route.fulfill(
        json=series or {"main_chart": []}))
    page.route("**/api/reports/recent*", lambda route: route.fulfill(json=archive or []))
    page.goto(origin + "/#reports/analytics")
    page.reload()
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    expect(page.locator(".report-workspace-root")).to_be_visible()
    return page, origin


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_report_compact_copy_keeps_controls_visible_and_details_keyboard_accessible(browser_page, language, width):
    page, _ = open_report(browser_page, language=language)
    vi = language == "vi"
    page.set_viewport_size({"width": width, "height": 1000})
    root = page.locator(".report-workspace-root")
    expect(root.locator(":scope > h2")).to_have_count(0)
    analysis = root.locator(".report-analysis")
    expect(analysis.locator(":scope > summary")).to_contain_text(
        "Số đo đã xác minh" if vi else "Verified measurements")
    expect(analysis.locator(".report-analysis-body")).to_be_hidden()

    waiting = root.locator(".report-vendor-region").first
    expect(waiting.get_by_text("Đang chờ dữ liệu hãng." if vi else "Waiting for vendor data.", exact=True)).to_be_visible()
    update_details = waiting.locator(".report-source-details")
    expect(update_details).not_to_have_attribute("open", "")
    expect(update_details.locator("p")).to_be_hidden()
    update_details.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(update_details.locator("p")).to_be_visible()
    expect(update_details).to_contain_text("không gửi thêm yêu cầu tới hãng" if vi else "without additional vendor requests")
    # A local collector update must preserve the open disclosure and its focus.
    with page.expect_response("**/api/sites/SIM-SITE-0/overview-summary") as refreshed:
        page.evaluate("document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: {type: 'ready'}}))")
    refreshed.value.finished()
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    expect(update_details).to_have_attribute("open", "")
    expect(update_details.locator("summary")).to_be_focused()
    page.keyboard.press("Enter")
    expect(update_details.locator("p")).to_be_hidden()

    source = root.get_by_label("Nguồn tệp xuất" if vi else "Export data source", exact=True)
    estimate = root.get_by_label("Kèm chi phí mua điện ước tính" if vi else "Include estimated import cost", exact=True)
    generate = root.get_by_role("button", name="Tạo báo cáo" if vi else "Generate report", exact=True)
    expect(source).to_be_visible()
    expect(root.get_by_label("Định dạng" if vi else "Format", exact=True)).to_be_visible()
    expect(estimate).to_be_visible()
    expect(generate).to_be_enabled()
    expect(source).to_have_attribute("aria-describedby", "report-export-source-help")
    expect(estimate).to_have_attribute("aria-describedby", "report-estimate-help")

    export_details = root.locator(".report-aside > .card").first.locator(".report-source-details")
    expect(export_details).not_to_have_attribute("open", "")
    limits = export_details.locator("p").last
    expect(limits).to_be_hidden()
    export_details.locator("summary").focus()
    page.keyboard.press("Space")
    expect(limits).to_be_visible()
    for text in (["công tơ tính tiền", "giá điện", "30 ngày", "20 nhà máy", "10.000"] if vi else
                 ["billing meter", "electricity rates", "30 days", "20 plants", "10,000"]):
        expect(limits).to_contain_text(text)
    expect(export_details).to_contain_text("không thay bằng tổng hợp hãng" if vi else "never substituted with vendor aggregates")
    expect(root.locator("#report-estimate-help")).to_contain_text("không phải hóa đơn" if vi else "not a utility bill")

    source.select_option("VENDOR_REPORTED")
    expect(generate).to_be_disabled()
    expect(estimate).to_be_hidden()
    expect(estimate).to_be_disabled()
    expect(limits).to_be_hidden()
    expect(root.locator("#report-export-source-help")).to_contain_text("thanh đầu trang" if vi else "topbar")
    for text in (["không gọi hãng thêm", "lịch hãng", "7 ngày", "từng chỉ số", "Không phải báo cáo đo đếm/tính tiền"] if vi else
                 ["without additional vendor calls", "vendor calendar", "7 days", "per-metric coverage", "Not a metering or billing report"]):
        expect(export_details).to_contain_text(text)
    page.get_by_label("Phạm vi nhà máy" if vi else "Plant scope", exact=True).select_option("SIM-SITE-0")
    expect(source).to_have_value("VENDOR_REPORTED")
    expect(generate).to_be_enabled()
    expect(root.locator("#report-export-source-help")).to_contain_text("chưa xác minh đo đếm" if vi else "not verified metering")

    source.select_option("VERIFIED_MEASUREMENTS")
    expect(estimate).to_be_visible()
    expect(estimate).to_be_enabled()
    # Detailed explanations remain optional after a scope change/remount.
    expect(export_details).not_to_have_attribute("open", "")
    expect(limits).to_be_hidden()
    availability = root.locator(".report-aside > .card").last.locator(".report-source-details")
    expect(availability).not_to_have_attribute("open", "")
    availability.locator("summary").click()
    expect(availability.locator("p")).to_be_visible()
    for text in (["không lưu kho báo cáo", "10 phút", "bộ nhớ đầy"] if vi else
                 ["does not retain a report archive", "10 minutes", "cache is full"]):
        expect(availability).to_contain_text(text)
    expect(root.get_by_text("Tải tệp về máy để giữ lại." if vi else "Download files to keep them.", exact=True)).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


@pytest.mark.parametrize("generation,expected,is_open", [(None, "—", False), (0, "0 kWh", True)])
def test_compact_verified_analysis_preserves_missing_and_measured_zero(browser_page, generation, expected, is_open):
    page, _ = open_report(browser_page, summary={"pv_generation_kwh": generation})
    analysis = page.locator(".report-analysis")
    expect(analysis).to_have_js_property("open", is_open)
    if not is_open:
        analysis.locator(":scope > summary").click()
    metrics = analysis.locator(".report-metrics .metric-copy strong")
    expect(metrics.first).to_have_text(expected)
    expect(metrics.nth(1)).to_have_text("—")
    requirements = analysis.locator(".report-source-details")
    expect(requirements).not_to_have_attribute("open", "")
    requirements.locator("summary").click()
    expect(requirements).to_contain_text("A dash means insufficient measurement evidence")
    expect(requirements).to_contain_text("battery energy sources")
    expect(requirements).to_contain_text("This analysis uses verified SolarOne measurements only.")


def test_compact_export_keeps_estimate_selection_out_of_vendor_payload(browser_page):
    page, origin = open_report(browser_page)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.get_by_label("Include estimated import cost", exact=True).select_option("yes")
    page.get_by_label("Export data source", exact=True).select_option("VENDOR_REPORTED")
    requests = []

    def generate(route):
        requests.append(route.request.post_data_json)
        route.fulfill(status=201, json={
            "id": "compact-fixture", "title": "SIMULATOR report", "extension": "csv", "format": "CSV",
            "size_bytes": 32, "data_basis": "VENDOR_REPORTED", "storage": "TEMPORARY",
            "download_url": "/api/reports/download/compact-fixture"})

    page.route("**/api/reports/generate", generate)
    page.route("**/api/reports/download/compact-fixture", lambda route: route.fulfill(
        body="Metric,Value,Unit\nFixture,0,kWh\n", content_type="text/csv"))
    with page.expect_download():
        page.get_by_role("button", name="Generate report", exact=True).click()
    assert requests == [{"site_id": "SIM-SITE-0", "period": "month", "format": "csv", "report_type": "energy",
                         "data_basis": "VENDOR_REPORTED", "include_import_estimate": False}]
    expect(page.locator(".report-archive-list")).to_contain_text("Vendor data · not verified metering")
    expect(page.locator(".report-archive-list")).to_contain_text("Temporary copy · up to 10 minutes.")
    page.get_by_label("Export data source", exact=True).select_option("VERIFIED_MEASUREMENTS")
    expect(page.get_by_label("Include estimated import cost", exact=True)).to_have_value("yes")
    assert page.request.get(origin + "/api/commands").json() == []


def test_compact_reports_preserve_read_only_archive_download_access(browser_page):
    page, origin = open_report(browser_page, account="ui-viewer", archive=[{
        "id": "compact-readonly", "title": "SIMULATOR shared report", "extension": "csv", "format": "CSV",
        "size_bytes": 32, "data_basis": "VERIFIED_MEASUREMENTS", "storage": "TEMPORARY",
        "download_url": "/api/reports/download/compact-readonly"}])
    expect(page.get_by_role("button", name="Generate report", exact=True)).to_have_count(0)
    expect(page.get_by_label("Export data source", exact=True)).to_have_count(0)
    expect(page.locator(".report-aside")).to_contain_text("Operator access is required")
    page.route("**/api/reports/download/compact-readonly", lambda route: route.fulfill(
        body="Metric,Value\nFixture,0\n", content_type="text/csv"))
    with page.expect_download():
        page.get_by_role("button", name="Download · SIMULATOR shared report", exact=True).click()
    assert page.request.get(origin + "/api/commands").json() == []
