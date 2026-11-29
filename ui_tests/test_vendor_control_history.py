"""Explicit vendor-history interface, isolated transport and fixture identities."""

import pytest
from conftest import login
from playwright.sync_api import expect


def open_history(page, origin, language="en"):
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#operations/main/journal")
    root = page.locator(".vendor-control-history")
    expect(root).to_be_visible()
    root.locator("summary").first.click()
    return root


def payload(device, page=1, total=16):
    return {"device_id": device, "available": True, "source": "VENDOR_CONTROL_HISTORY",
            "control_eligible": False, "source_timestamp": None, "received_at": "2026-10-23T12:00:00Z",
            "page": page, "page_size": 15, "total": total, "entries": [{
                "issued_at": "2026-10-23 17:00:00", "channel": "WEB", "vendor_status": "SIM_UNMAPPED_STATUS",
                "items": [{"label": "SIM vendor operation <script>", "value": "0"}]}]}


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_explicit_bounded_pages_and_unverified_vendor_status_never_commands(browser_page, language, width):
    page, origin = browser_page
    calls, pending = [], []
    page.route("**/vendor-control-history", lambda route: (calls.append(route.request), pending.append(route)))
    root = open_history(page, origin, language)
    expect(root).to_contain_text("15")
    picker = root.locator("select")
    read = root.get_by_role("button", name="Đọc lịch sử hãng" if language == "vi" else "Read vendor history", exact=True)
    next_page = root.get_by_role("button", name="Trang hãng sau" if language == "vi" else "Next vendor page", exact=True)
    previous = root.get_by_role("button", name="Trang hãng trước" if language == "vi" else "Previous vendor page", exact=True)
    expect(read).to_be_disabled()
    assert calls == []
    picker.select_option("SIM-DEVICE-0")
    assert calls == []
    read.click()
    expect(read).to_be_disabled()
    assert len(calls) == 1 and calls[0].method == "POST" and calls[0].post_data_json == {"page": 1}
    pending.pop().fulfill(json=payload("SIM-DEVICE-0"))
    expect(root.locator("table")).to_contain_text("SIM vendor operation <script>")
    expect(root.locator("table")).to_contain_text("0")
    expect(root.locator("table")).to_contain_text("2026-10-23 17:00:00")
    expect(root.locator("table")).not_to_contain_text("Đã xác minh" if language == "vi" else "Verified at device")
    expect(root.get_by_text("SIM_UNMAPPED_STATUS", exact=False)).not_to_be_visible()
    expect(root.locator("script")).to_have_count(0)
    expect(next_page).to_be_enabled()
    expect(previous).to_be_disabled()
    next_page.click()
    assert len(calls) == 2 and calls[-1].post_data_json == {"page": 2}
    pending.pop().fulfill(json=payload("SIM-DEVICE-0", page=2))
    expect(next_page).to_be_disabled()
    expect(previous).to_be_enabled()
    page.set_viewport_size({"width": width, "height": 950})
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    if width == 390:
        cells = root.locator('.record-row > td')
        expect(cells).to_have_count(4)
        assert cells.evaluate_all("cells => cells.every(cell => getComputedStyle(cell).display === 'grid' && cell.dataset.label)")
        assert root.locator('.responsive-record-table').evaluate('node => node.scrollWidth <= node.clientWidth + 1')
    assert page.request.get(origin + "/api/commands").json() == []


def test_switching_target_discards_late_vendor_response_and_clears_old_values(browser_page):
    page, origin = browser_page
    pending = []
    page.route("**/vendor-control-history", lambda route: pending.append(route))
    root = open_history(page, origin)
    picker, read = root.locator("select"), root.get_by_role("button", name="Read vendor history", exact=True)
    picker.select_option("SIM-DEVICE-0")
    read.click()
    expect(root).to_have_attribute("aria-busy", "true")
    picker.select_option("SIM-DEVICE-1")
    expect(read).to_be_enabled()
    pending.pop().fulfill(json=payload("SIM-DEVICE-0"))
    expect(root.locator("table")).to_have_count(0)
    read.click()
    pending.pop().fulfill(json=payload("SIM-DEVICE-1", total=1))
    expect(root.locator("table")).to_be_visible()
    picker.select_option("")
    expect(read).to_be_disabled()
    expect(root.locator("table")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


def test_vendor_history_error_is_masked_retryable_and_not_retained(browser_page):
    page, origin = browser_page
    calls = []

    def history(route):
        calls.append(route.request)
        if len(calls) == 1:
            route.fulfill(status=503, json={"error": "SIM_INTERNAL_SECRET_CANARY"})
        else:
            route.fulfill(json=payload("SIM-DEVICE-0", total=1))

    page.route("**/vendor-control-history", history)
    root = open_history(page, origin)
    root.locator("select").select_option("SIM-DEVICE-0")
    read = root.get_by_role("button", name="Read vendor history", exact=True)
    read.click()
    expect(root.get_by_role("alert")).to_be_visible()
    expect(root).not_to_contain_text("SIM_INTERNAL_SECRET_CANARY")
    expect(read).to_be_enabled()
    read.click()
    expect(root.locator("table")).to_be_visible()
    page.reload()
    root = page.locator(".vendor-control-history")
    expect(root.locator("table")).to_have_count(0)
    assert len(calls) == 2
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize('code,copy', [('goodwe_plus_request_rejected', 'GoodWe did not return a valid result'),
                                      ('vendor_device_identity_invalid', 'no longer matches this equipment')])
def test_known_vendor_failure_explains_reason_without_exposing_internal_code(browser_page, code, copy):
    page, origin = browser_page
    calls = []
    page.route('**/vendor-control-history', lambda route: (
        calls.append(route.request), route.fulfill(status=409, json={'error': code})))
    root = open_history(page, origin)
    root.locator('select').select_option('SIM-DEVICE-0')
    root.get_by_role('button', name='Read vendor history', exact=True).click()
    expect(root.get_by_role('alert')).to_contain_text(copy)
    expect(root).not_to_contain_text(code)
    expect(root.locator('table')).to_have_count(0)
    assert len(calls) == 1


@pytest.mark.parametrize("change", [{"device_id": "FOREIGN"}, {"control_eligible": True},
                                    {"source_timestamp": "2026-10-23T12:00:00Z"}])
def test_vendor_history_response_cannot_promote_or_cross_device(browser_page, change):
    page, origin = browser_page
    page.route("**/vendor-control-history", lambda route: route.fulfill(json={**payload("SIM-DEVICE-0"), **change}))
    root = open_history(page, origin)
    root.locator("select").select_option("SIM-DEVICE-0")
    root.get_by_role("button", name="Read vendor history", exact=True).click()
    expect(root.get_by_role("alert")).to_be_visible()
    expect(root.locator("table")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


def test_viewer_has_no_vendor_operation_history_reader(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-viewer")
    page.goto(origin + "/#operations/main/journal")
    expect(page.get_by_role('heading', name='Command history', exact=True)).to_be_visible()
    expect(page.locator(".vendor-control-history")).to_have_count(0)


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
@pytest.mark.parametrize('response', ['matched', 'unavailable', 'conflict'])
def test_callback_evidence_is_visible_but_never_a_solarone_command_result(browser_page, language, width, response):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    body = payload('SIM-DEVICE-0', total=1)
    body['entries'][0]['callback_evidence'] = {
        'callback_observed': True, 'scope_correlation': 'matched', 'response_correlation': response,
        'callback_correlation': 'matched', 'vendor_result': 'unknown' if response == 'conflict' else 'reported_success'}
    calls = []
    page.route('**/vendor-control-history', lambda route: (calls.append(route.request), route.fulfill(json=body)))
    root = open_history(page, origin, language)
    root.locator('select').select_option('SIM-DEVICE-0')
    root.get_by_role('button', name='Read vendor history' if language == 'en' else 'Đọc lịch sử hãng', exact=True).click()
    row = root.locator('.record-row')
    summary = row.locator('details > summary')
    expect(summary).to_have_text(('Response needs review' if language == 'en' else 'Cần đối chiếu phản hồi')
        if response == 'conflict' else ('Vendor-reported success' if language == 'en' else 'Hãng báo thành công'))
    expect(row.locator('.vendor-callback-facts')).not_to_be_visible()
    summary.click()
    expect(row.locator('.vendor-callback-facts')).to_be_visible()
    expect(row).to_contain_text('not matched to a SolarOne command' if language == 'en' else 'chưa đối soát với lệnh SolarOne')
    if response == 'unavailable':
        expect(row).to_contain_text('Insufficient data' if language == 'en' else 'Chưa đủ dữ liệu')
    assert not any(key in row.inner_text() for key in ('requestId', 'batchId', 'callbackReq'))
    assert len(calls) == 1
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('change', [
    {'callback_observed': 1}, {'vendor_result': 'SUCCEEDED'}, {'scope_correlation': 'conflict'},
    {'callback_correlation': 'unavailable'}, {'raw': 'PRIVATE_CANARY'},
])
def test_malformed_callback_cannot_be_shown_as_a_success(browser_page, change):
    page, origin = browser_page
    body = payload('SIM-DEVICE-0', total=1)
    body['entries'][0]['callback_evidence'] = {'callback_observed': True, 'scope_correlation': 'matched',
        'response_correlation': 'matched', 'callback_correlation': 'matched',
        'vendor_result': 'reported_success', **change}
    page.route('**/vendor-control-history', lambda route: route.fulfill(json=body))
    root = open_history(page, origin)
    root.locator('select').select_option('SIM-DEVICE-0')
    root.get_by_role('button', name='Read vendor history', exact=True).click()
    expect(root.get_by_role('alert')).to_be_visible()
    expect(root.locator('.record-row')).to_have_count(0)
    expect(root).not_to_contain_text('PRIVATE_CANARY')
    expect(root).not_to_contain_text('Vendor-reported success')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize("language", ["vi", "en"])
def test_native_resource_keys_are_localized_or_collapsed_not_primary_labels(browser_page, language):
    page, origin = browser_page
    data = payload("SIM-DEVICE-0", total=1)
    data["entries"][0]["items"] = [
        {"label": "peak_shave", "value": "remote_Switch_off"},
        {"label": "unknown_native_parameter", "value": "unknown_native_enum"},
        {"label": "start_t", "value": "22:01"},
        {"label": "wkly_rep", "value": "sun、mon、tue"},
        {"label": "monthly_repetition", "value": "jan_1、feb_1"},
        {"label": "import_power_soc", "value": "50"}]
    page.route("**/vendor-control-history", lambda route: route.fulfill(json=data))
    root = open_history(page, origin, language)
    root.locator("select").select_option("SIM-DEVICE-0")
    root.get_by_role("button", name="Đọc lịch sử hãng" if language == "vi" else "Read vendor history", exact=True).click()
    row = root.locator(".record-row")
    expect(row.get_by_text("Cắt đỉnh công suất" if language == "vi" else "Peak shaving", exact=True)).to_be_visible()
    expect(row.get_by_text("Tắt" if language == "vi" else "Off", exact=True)).to_be_visible()
    expect(row.get_by_text("22:01", exact=True).first).to_be_visible()
    expect(row.get_by_text("CN · T2 · T3" if language == "vi" else "Sun · Mon · Tue", exact=True)).to_be_visible()
    expect(row.get_by_text("Tháng 1 · Tháng 2" if language == "vi" else "Jan · Feb", exact=True)).to_be_visible()
    expect(row.get_by_text("SOC dừng sạc từ lưới" if language == "vi" else "Grid charge stop SOC", exact=True)).to_be_visible()
    for raw in ("peak_shave", "remote_Switch_off", "unknown_native_parameter", "unknown_native_enum"):
        expect(row.get_by_text(raw, exact=True)).not_to_be_visible()
    row.locator("details summary").click()
    expect(row.get_by_text("unknown_native_parameter", exact=True)).to_be_visible()
    expect(row.get_by_text("unknown_native_enum", exact=True)).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []
