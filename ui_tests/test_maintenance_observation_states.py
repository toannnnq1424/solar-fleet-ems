"""Observation gaps must not become equipment faults or healthy verdicts."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_unknown_alert_and_observable_states_remain_distinct(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 900})
    base = {"site_id": "s1", "type": "INVERTER", "fresh_channels": 0,
            "verified_channels": 0, "open_incidents": 0, "open_work_orders": 0,
            "firmware": None, "last_seen": None, "state": "NEEDS_ATTENTION"}
    rows = [
        {**base, "device_id": "unknown", "name": "Missing observations", "reasons": ["no_verified_telemetry"]},
        {**base, "device_id": "observed", "name": "Observed equipment", "state": "OBSERVABLE",
         "fresh_channels": 2, "verified_channels": 2, "reasons": []},
        {**base, "device_id": "alarm", "name": "Open incident", "open_incidents": 1,
         "reasons": ["open_incidents", "no_verified_telemetry"]},
        {**base, "device_id": "stale", "name": "Stale observations", "verified_channels": 2,
         "reasons": ["connectivity_or_data_stale", "UNRECOGNIZED_INTERNAL_CODE"]},
        {**base, "device_id": "disconnected", "name": "Disconnected equipment", "online": False,
         "reasons": ["connectivity_or_data_stale", "no_verified_telemetry"]},
    ]
    page.route("**/api/maintenance/health**", lambda route: route.fulfill(json={"items": rows}))
    page.route("**/api/maintenance/summary**", lambda route: route.fulfill(json={
        "devices": {"total": 5, "attention": 4, "healthy": 1, "fresh": 1}}))
    login(page, origin, "ui-admin")
    if language == "vi":
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    page.goto(origin + "/#incidents/health")
    content = page.locator("#content")
    table = content.locator("table").first
    labels = (['Awaiting data', 'Observable', 'Open alerts', 'Review data', 'Check connection'] if language == 'en' else
              ['Chưa đủ dữ liệu', 'Có dữ liệu quan sát', 'Có cảnh báo', 'Kiểm tra dữ liệu', 'Kiểm tra kết nối'])
    for name, label in zip([r['name'] for r in rows], labels, strict=True):
        row = table.get_by_role('row').filter(has_text=name)
        expect(row.get_by_text(label, exact=True)).to_be_visible()
    expect(content).not_to_contain_text('UNRECOGNIZED_INTERNAL_CODE')
    expect(table).not_to_contain_text('Bình thường')
    expect(content.get_by_text('3 to review' if language == 'en' else '3 cần kiểm tra', exact=True)).to_be_visible()
    unknown = table.get_by_role('row').filter(has_text='Missing observations')
    reason = unknown.get_by_text('No verified measurements' if language == 'en' else 'Chưa có dữ liệu đã xác minh', exact=True)
    expect(reason).not_to_be_visible()
    inspect = unknown.locator('summary')
    assert inspect.evaluate("""node => {
      const label = document.createRange();
      label.selectNodeContents(node);
      return new Set([...label.getClientRects()].map(rect => rect.top)).size === 1;
    }""")
    if width == 390:
        viewport = table.locator('..')
        expect(viewport).to_have_attribute('tabindex', '0')
        expect(viewport).to_have_attribute('aria-label', 'Bảng cuộn ngang')
        viewport.focus()
        page.keyboard.press('ArrowRight')
        page.wait_for_function("() => document.activeElement.scrollLeft > 0")
    inspect.click()
    expect(reason).to_be_visible()
    state_filter = page.get_by_label('Status' if language == 'en' else 'Trạng thái', exact=True)
    state_filter.select_option('UNASSESSED')
    expect(table.locator('tbody tr')).to_have_count(1)
    expect(table).to_contain_text('Missing observations')
    state_filter.select_option('NEEDS_ATTENTION')
    expect(table.locator('tbody tr')).to_have_count(3)
    expect(table).not_to_contain_text('Missing observations')
    scope = content.get_by_text('Assessment scope' if language == 'en' else 'Phạm vi đánh giá', exact=True)
    scope.click()
    expect(content.get_by_text('Resistance and SOH are not inferred.', exact=False) if language == 'en' else
           content.get_by_text('Không suy đoán nội trở hoặc SOH.', exact=False)).to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []
