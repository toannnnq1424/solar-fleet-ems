"""Downloads from isolated local fixtures; no signed-in browser or vendor access."""

import base64
import csv
import io
import zipfile

import pytest
from conftest import login
from playwright.sync_api import expect


def choose_result(page, origin, language="en", account="ui-viewer"):
    login(page, origin, account)
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.goto(origin + "/#reports/comparison")
    page.reload()
    scope = page.get_by_label("Phạm vi nhà máy" if language == "vi" else "Plant scope", exact=True)
    scope.select_option("SIM-SITE-0")
    root = page.locator(".comparison-workspace")
    root.get_by_role("tab", name="So sánh thiết bị" if language == "vi" else "Equipment comparison", exact=True).click()
    root.locator(".comparison-target").first.get_by_role("checkbox").check()
    for label in (["Tên", "Công suất AC", "Lượng điện năng phát"] if language == "vi" else ["Name", "AC output power", "Generation"]):
        root.get_by_label(label, exact=True).check()
    with page.expect_request("**/api/comparison/query") as query:
        root.get_by_role("button", name="Tạo kết quả" if language == "vi" else "Create results", exact=True).click()
    expect(root.locator(".comparison-table")).to_be_visible()
    return root, query.value.post_data_json, scope


@pytest.mark.parametrize("fmt,language,width", [("csv", "en", 1440), ("excel", "vi", 390)])
def test_comparison_downloads_use_shared_csrf_transport_and_keep_selection(browser_page, tmp_path, fmt, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    root, query, scope = choose_result(page, origin, language)
    caption = ("Tải CSV" if fmt == "csv" else "Tải Excel") if language == "vi" else ("Download CSV" if fmt == "csv" else "Download Excel")
    with page.expect_request("**/api/comparison/export") as request, page.expect_download() as download:
        root.get_by_role("button", name=caption, exact=True).click()
    export = request.value
    assert export.method == "POST" and export.header_value("x-csrf-token")
    assert export.header_value("content-type") == "application/json"
    assert export.post_data_json == {**query, "format": fmt, "language": language}
    assert query["site_id"] == "SIM-SITE-0" and len(query["target_ids"]) == 1
    file = download.value
    extension = "csv" if fmt == "csv" else "xlsx"
    assert file.suggested_filename == "solarone-comparison." + extension
    destination = tmp_path / file.suggested_filename
    file.save_as(destination)
    if fmt == "csv":
        rows = list(csv.DictReader(io.StringIO(destination.read_text(encoding="utf-8-sig"))))
        assert len(rows) == 3
        assert rows[0]["Target"] == "SIMULATOR Deye"
        assert rows[0]["Value source"] == "Declared information"
        assert rows[1]["Value"] == "" and rows[1]["Unit"] == "kW"
        assert rows[1]["Availability"] == "Unavailable"
        assert "may differ from displayed results" in rows[0]["Read basis"]
        assert rows[0]["Exported at (UTC)"] and rows[0]["Received at"] == ""
        assert "target_id" not in rows[0] and "binding_id" not in rows[0]
    else:
        with zipfile.ZipFile(destination) as archive:
            xml = archive.read("xl/worksheets/sheet1.xml").decode()
        assert "<f>" not in xml and "Xuất lúc (UTC)" in xml
        assert "SIMULATOR Deye" in xml and "Thông tin khai báo" in xml
        assert "Hãng báo cáo" not in xml  # Synthetic readings are not vendor proof.
    expect(root.get_by_role("status")).to_contain_text("Đã tải" if language == "vi" else "Downloaded")
    expect(root.locator(".comparison-table")).to_be_visible()
    expect(scope).to_have_value("SIM-SITE-0")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    root.get_by_role("button", name="Đổi lựa chọn" if language == "vi" else "Edit selection", exact=True).click()
    expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    expect(root.locator(".comparison-metric-list input:checked")).to_have_count(3)
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.locator("style").count() == 0 and page.locator("link[rel=stylesheet]").count() == 1


@pytest.mark.parametrize("failure", ["server", "malformed"])
def test_comparison_export_failure_preserves_result_and_recovers_on_retry(browser_page, failure):
    page, origin = browser_page
    root, query, scope = choose_result(page, origin)
    pending = []
    page.route("**/api/comparison/export", lambda route: pending.append(route))
    csv_button = root.get_by_role("button", name="Download CSV", exact=True)
    excel_button = root.get_by_role("button", name="Download Excel", exact=True)
    with page.expect_request("**/api/comparison/export"):
        csv_button.click()
    expect(csv_button).to_be_disabled()
    expect(excel_button).to_be_disabled()
    expect(root.get_by_role("status")).to_have_text("Exporting…")
    assert len(pending) == 1 and pending[0].request.post_data_json == {**query, "format": "csv", "language": "en"}
    if failure == "server":
        pending.pop().fulfill(status=503, json={"detail": "PRIVATE_FIXTURE_ERROR"})
    else:
        pending.pop().fulfill(json={"artifact_base64": "!malformed!", "mime_type": "text/csv"})
    expect(root.get_by_role("alert")).to_contain_text("Could not download the file")
    assert "PRIVATE_FIXTURE" not in root.inner_text() and "malformed" not in root.inner_text()
    expect(csv_button).to_be_enabled()
    expect(excel_button).to_be_enabled()
    expect(root.locator(".comparison-table")).to_be_visible()
    expect(scope).to_have_value("SIM-SITE-0")
    page.unroute("**/api/comparison/export")
    with page.expect_download():
        csv_button.click()
    expect(root.locator('[role="alert"]')).to_be_empty()
    expect(root.get_by_role("status")).to_contain_text("Downloaded")
    root.get_by_role("button", name="Edit selection", exact=True).click()
    expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    expect(root.locator(".comparison-metric-list input:checked")).to_have_count(3)
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("change", ["edit", "kind", "period", "scope", "refresh", "route"])
def test_obsolete_export_cannot_download_after_context_or_selection_changes(browser_page, change):
    page, origin = browser_page
    root, _, scope = choose_result(page, origin)
    pending, downloads = [], []
    page.on("download", lambda download: downloads.append(download))
    page.route("**/api/comparison/export", lambda route: pending.append(route))
    with page.expect_request("**/api/comparison/export"):
        root.get_by_role("button", name="Download CSV", exact=True).click()
    if change == "edit":
        root.get_by_role("button", name="Edit selection", exact=True).click()
        expect(root.locator(".comparison-target input:checked")).to_have_count(1)
    elif change == "kind":
        root.get_by_role("tab", name="Plant comparison", exact=True).click()
    elif change == "period":
        root.get_by_label("Energy period", exact=True).select_option("month")
    elif change == "scope":
        scope.select_option("SIM-SITE-1")
    elif change == "refresh":
        with page.expect_response("**/api/comparison/query"):
            root.get_by_role("button", name="Refresh results", exact=True).click()
    else:
        page.goto(origin + "/#reports/analytics")
        expect(root).to_have_count(0)
    with page.expect_response("**/api/comparison/export") as response:
        pending.pop().fulfill(json={
            "filename": "obsolete-comparison.csv", "mime_type": "text/csv",
            "artifact_base64": base64.b64encode(b"Metric,Value\nObsolete,0\n").decode(),
            "exported_at": "2026-10-25T00:00:00+00:00", "control_eligible": False,
        })
    response.value.finished()
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    assert downloads == []
    assert page.request.get(origin + "/api/commands").json() == []
