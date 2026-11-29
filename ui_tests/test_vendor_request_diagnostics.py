"""Read failures stay actionable and private, never imply vendor permissions."""

import pytest
from playwright.sync_api import expect
from test_vendor_control_history import open_history


@pytest.mark.parametrize("language,width,operation", [
    ("vi", 390, "CONTROL_HISTORY"), ("en", 1440, "CONTROL_HISTORY"),
    ("vi", 390, "AUTHENTICATION"), ("en", 840, "AUTHENTICATION"),
])
def test_safe_failure_details_are_closed_distinguish_auth_and_do_not_retry(browser_page, language, width, operation):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    calls = []
    def failure(route):
        calls.append(route.request)
        route.fulfill(status=409, json={"error": "goodwe_plus_request_rejected", "diagnostic": {
            "operation": operation, "stage": "BUSINESS_RESPONSE", "http_status": 200,
            "vendor_code": "GY10001"}})
    page.route("**/vendor-control-history", failure)
    root = open_history(page, origin, language)
    root.locator("select").select_option("SIM-DEVICE-0")
    read = root.get_by_role("button", name="Đọc lịch sử hãng" if language == "vi" else "Read vendor history", exact=True)
    read.click()
    expect(root.get_by_role("alert")).to_be_visible()
    detail = root.locator(".vendor-request-diagnostic")
    expect(detail).to_be_visible()
    expect(detail).not_to_have_attribute("open", "")
    expect(detail.get_by_text("GY10001", exact=True)).not_to_be_visible()
    detail.locator("summary").click()
    expect(detail).to_contain_text("GY10001")
    expect(detail).to_contain_text("200")
    if operation == "AUTHENTICATION":
        expect(root.get_by_role("alert")).to_contain_text("chưa gọi được trang lịch sử" if language == "vi" else "history page was not requested")
    else:
        expect(root.get_by_role("alert")).to_contain_text("Chưa xác định nguyên nhân" if language == "vi" else "cause is not yet established")
    assert len(calls) == 1
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    expect(read).to_be_enabled()
    root.locator("select").select_option("SIM-DEVICE-1")
    expect(root.locator(".vendor-request-diagnostic")).to_have_count(0)
    assert len(calls) == 1


@pytest.mark.parametrize("change", [
    {"vendor_code": "<script>SECRET_CANARY</script>"}, {"operation": "SECRET_CANARY"},
    {"http_status": "200 SECRET_CANARY"}, {"message": "SECRET_CANARY"},
])
def test_malformed_or_freeform_diagnostic_is_not_rendered(browser_page, change):
    page, origin = browser_page
    page.route("**/vendor-control-history", lambda route: route.fulfill(status=409, json={
        "error": "goodwe_plus_request_rejected", "diagnostic": {
            "operation": "CONTROL_HISTORY", "stage": "BUSINESS_RESPONSE", "http_status": 200,
            "vendor_code": "GY10001", **change}}))
    root = open_history(page, origin)
    root.locator("select").select_option("SIM-DEVICE-0")
    root.get_by_role("button", name="Read vendor history", exact=True).click()
    expect(root.get_by_role("alert")).to_be_visible()
    expect(root.locator(".vendor-request-diagnostic")).to_have_count(0)
    expect(root).not_to_contain_text("SECRET_CANARY")
    expect(root.locator("script")).to_have_count(0)
