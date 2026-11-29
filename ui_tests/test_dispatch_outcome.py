"""Synthetic journal outcomes; these tests never send a hardware command."""
import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['vi', 'en'])
@pytest.mark.parametrize('status,error', [
    ('FAILED', 'command_not_dispatched'), ('CANCELLED', 'command_cancelled_before_dispatch'),
    ('TIMEOUT', 'command_not_dispatched'),
])
def test_journal_distinguishes_proven_unsent_from_unknown(browser_page, language, status, error):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.add_init_script("localStorage.setItem('solar-fleet-language', '" + language + "');")
    command = {'id': 'SIMULATOR-NOT-DISPATCHED', 'raw_status': status, 'status': status,
               'command_name': 'Đổi giới hạn sạc', 'command_name_en': 'Change charge limit',
               'device_name': 'SIMULATOR inverter', 'error': error, 'verification_level': 'muted'}
    page.route('**/api/journal/commands?*', lambda route: route.fulfill(json={
        'items': [command], 'total_items': 1, 'total_pages': 1, 'current_page': 1}))
    page.route('**/api/journal/commands/SIMULATOR-NOT-DISPATCHED', lambda route: route.fulfill(json={
        'command': command, 'stages': [{'status': status, 'timestamp': '2026-10-23T00:00:00Z',
                                       'description': 'SIMULATOR_PRIVATE_CANARY'}]}))
    page.goto(origin + '/#operations/main/journal')
    page.reload()  # Hash navigation alone does not run the language init script.
    drawer = page.locator('.journal-detail-card')
    if status == 'FAILED':
        expect(drawer).to_contain_text('Lệnh chưa được gửi tới hãng' if language == 'vi' else 'not dispatched to the vendor')
    elif status == 'CANCELLED':
        expect(drawer.locator('.drawer-header .badge')).to_have_text('Đã hủy' if language == 'vi' else 'Cancelled')
        expect(drawer).to_contain_text('Đã hủy trước khi gửi' if language == 'vi' else 'Cancelled before vendor dispatch')
    else:
        expect(drawer.locator('.drawer-header .badge')).to_contain_text('chưa rõ kết quả' if language == 'vi' else 'outcome unknown')
        expect(drawer).not_to_contain_text('not dispatched to the vendor')
        expect(drawer).not_to_contain_text('Lệnh chưa được gửi tới hãng')
    expect(drawer.locator('.drawer-header')).not_to_contain_text(error)
    expect(drawer.get_by_text('SIMULATOR_PRIVATE_CANARY', exact=False)).not_to_be_visible()
    if status in ('CANCELLED', 'TIMEOUT'):
        status_filter = page.locator('select').filter(has=page.locator('option[value="CANCELLED"]'))
        with page.expect_request('**/api/journal/commands?*') as requested:
            status_filter.select_option(status)
        assert 'status=' + status in requested.value.url
    page.set_viewport_size({'width': 390, 'height': 950})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert page.request.get(origin + '/api/commands').json() == []
