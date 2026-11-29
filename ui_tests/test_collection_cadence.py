"""Collection policy UI honors adapter floors and hides internal state codes."""

from datetime import datetime, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,state,enabled,label', [
    ('en', 'PILOT_CAPACITY_EXCEEDED', True, 'Connected · rotating reads'),
    ('vi', 'PRIVATE_INTERNAL_STATE', True, 'Chưa có trạng thái kết nối'),
    ('vi', 'PILOT_CAPACITY_EXCEEDED', False, 'Tạm dừng'),
])
def test_collection_floor_and_state_presentation(browser_page, language, state, enabled, label):
    page, origin = browser_page
    page.route('**/api/collection', lambda route: route.fulfill(json={'connections': [{
        'integration_id': 'SYNTHETIC-CADENCE', 'name': 'Synthetic sixty-second connection',
        'minimum_interval_seconds': 60, 'enabled': enabled,
        'policy': {'interval_seconds': 60, 'max_devices_per_poll': 5, 'revision': 0},
        'state': {'state': state, 'last_success': datetime.now(timezone.utc).isoformat(),
                  'last_attempt': None, 'requested': 5, 'received': 5, 'batch_limit': 5,
                  'station_power_received': 3},
        'coverage': {'eligible': 10, 'received': 10, 'with_values': 7}, 'cursor': None}]}))
    login(page, origin, 'ui-admin')
    if language == 'vi':
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        page.set_viewport_size({'width': 390, 'height': 900})
    page.goto(origin + '/#reports/main/collection')
    content = page.locator('#content')
    expect(content.get_by_role('heading', name='Collection policies' if language == 'en' else 'Chính sách thu thập', exact=True)).to_be_visible()
    expect(content.get_by_text(label, exact=True)).to_be_visible()
    expect(content).not_to_contain_text(state)
    expect(content).to_contain_text('10/10')
    expect(content).to_contain_text('7/10')
    expect(content).to_contain_text('5/5')
    expect(content).to_contain_text('3 plants with a power reading' if language == 'en' else '3 nhà máy nhận số công suất')
    if language == 'vi':
        assert content.locator('.responsive-record-table').evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    content.get_by_role('button', name='Edit' if language == 'en' else 'Chỉnh sửa', exact=True).click()
    dialog = page.get_by_role('dialog')
    interval = dialog.get_by_label('Interval (seconds)' if language == 'en' else 'Chu kỳ (giây)', exact=True)
    expect(interval).to_have_value('60')
    expect(interval).to_have_attribute('min', '60')
    expect(interval).to_have_attribute('max', '3600')
    page.get_by_role('button', name='Close' if language == 'en' else 'Đóng', exact=True).click()
    assert page.request.get(origin + '/api/commands').json() == []
