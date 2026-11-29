"""Direct protocol confirmation is not a successful device readback. Isolated UI."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
@pytest.mark.parametrize('valid', [True, False])
def test_journal_explains_direct_confirmations_without_promoting_success(browser_page, language, width, valid):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 950})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    command = {'id': 'SIMULATOR-PROTOCOL', 'device_id': 'SIM-DEVICE', 'site_id': 'sim-site',
        'status': 'TIMEOUT', 'raw_status': 'TIMEOUT', 'verification_level': 'warn',
        'command_name': 'Điều chỉnh giới hạn', 'command_name_en': 'Adjust limit', 'device_name': 'SIM-DEVICE'}
    page.route('**/api/journal/commands?*', lambda route: route.fulfill(json={
        'items': [command], 'total_items': 1, 'total_pages': 1, 'current_page': 1}))
    delivery = {'protocol_confirmations': 1, 'steps': 1} if valid else {
        'protocol_confirmations': 'SECRET_CANARY', 'steps': '<script>SECRET_CANARY</script>'}
    page.route('**/api/journal/commands/SIMULATOR-PROTOCOL', lambda route: route.fulfill(json={
        'command': command, 'stages': [], 'delivery': delivery}))
    page.goto(origin + '/#operations/main/journal')
    page.reload()
    drawer = page.locator('.journal-detail-card')
    expect(drawer.locator('.drawer-header .badge')).to_contain_text(
        'chưa rõ kết quả' if language == 'vi' else 'outcome unknown')
    message = 'Thiết bị đã phản hồi trực tiếp 1/1' if language == 'vi' else 'equipment directly confirmed 1/1'
    if valid:
        expect(drawer).to_contain_text(message)
        expect(drawer).to_contain_text('cấu hình mới' if language == 'vi' else 'fresh configuration')
    else:
        expect(drawer).not_to_contain_text('phản hồi trực tiếp' if language == 'vi' else 'directly confirmed')
    expect(drawer.get_by_text('SECRET_CANARY', exact=False)).not_to_be_visible()
    assert drawer.locator('.drawer-header .badge.good').count() == 0
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []
    messages = page.evaluate('''async () => {
      const {errorText}=await import('/static/i18n.js');
      return ['reconciliation_time_unverified','command_delivery_evidence_incomplete',
        'protocol_receipt_context_changed','protocol_receipt_invalid_outcome_unknown',
        'device_configuration_values_unverified'].map(errorText);
    }''')
    assert all('SECRET_CANARY' not in message and '_' not in message for message in messages)
