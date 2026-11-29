"""Commissioning evidence presentation; isolated SIMULATOR UI, no native claims."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
@pytest.mark.parametrize('case', ['restored', 'forward', 'unknown', 'forged', 'cloud_restored', 'cloud_unverified'])
def test_trial_journal_distinguishes_change_from_explicit_restoration(browser_page, language, width, case):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 950})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    command = {'id': 'SIMULATOR-TRIAL-JOURNAL', 'device_id': 'SIM-DEVICE', 'site_id': 'sim-site',
        'status': 'TIMEOUT' if case == 'unknown' else 'VERIFIED', 'device_name': 'SIMULATOR inverter',
        'command_name': 'Thử giới hạn', 'command_name_en': 'Trial limit'}
    restored = case in {'restored', 'cloud_restored'}
    phases = {'baseline': {'acquired_read': True},
        'forward': {'protocol_receipt': True, 'independent_readback': case != 'unknown'},
        'restore': {'explicit_restore': restored, 'protocol_receipt': restored,
            'independent_readback': restored}}
    trial = {'phase': 'forward', 'status': {'restored': 'RESTORATION_RECORDED', 'forward': 'FORWARD_RECORDED',
        'unknown': 'UNKNOWN', 'forged': 'RESTORATION_RECORDED', 'cloud_restored': 'RESTORATION_RECORDED',
        'cloud_unverified': 'UNKNOWN'}[case],
        'restoration_proven': restored, 'phases': phases}
    if case.startswith('cloud_'):
        for phase in ['forward', 'restore']:
            trial['phases'][phase]['protocol_receipt'] = False
            trial['phases'][phase]['cloud_confirmation'] = True
            trial['phases'][phase]['independent_readback'] = restored
    if case == 'forged':
        trial['restoration_proven'] = 'true'
        trial['phases']['restore'] = dict.fromkeys(['explicit_restore', 'protocol_receipt', 'independent_readback'], 'true')
        trial['secret'] = 'SECRET_CANARY_NOT_FOR_PRIMARY_UI'
    page.route('**/api/journal/commands?*', lambda route: route.fulfill(json={
        'items': [command], 'total_items': 1, 'total_pages': 1, 'current_page': 1}))
    page.route('**/api/journal/commands/SIMULATOR-TRIAL-JOURNAL', lambda route: route.fulfill(json={
        'command': command, 'stages': [], 'trial': trial}))
    exports = []

    def export(route):
        exports.append(route.request.method)
        route.fulfill(json={'status': trial['status'], 'restoration_proven': restored},
            headers={'Content-Disposition': 'attachment; filename="commissioning-evidence.json"'})

    page.route('**/api/journal/commands/SIMULATOR-TRIAL-JOURNAL/trial-evidence', export)
    page.goto(origin + '/#operations/main/journal')
    page.reload()
    proof = page.locator('.journal-trial-outcome')
    expect(proof).to_be_visible()
    expect(proof).to_contain_text('Bài thử điều khiển' if language == 'vi' else 'Control trial')
    expect(proof.locator('.badge')).to_have_text(
        ('Đã khôi phục' if language == 'vi' else 'Restored') if restored else
        ('Chờ khôi phục' if language == 'vi' else 'Awaiting restoration') if case == 'forward' else
        ('Chưa hoàn tất' if language == 'vi' else 'Incomplete'))
    expect(proof.locator('.journal-trial-step[data-complete=true]')).to_have_count(
        3 if restored else 2 if case in {'forward', 'forged'} else 1)
    expect(proof.locator('.badge.good')).to_have_count(1 if restored else 0)
    assert not exports
    if case == 'forged':
        expect(proof).not_to_contain_text('SECRET_CANARY')
    with page.expect_download() as receipt:
        proof.get_by_role('button', name='Tải bằng chứng' if language == 'vi' else 'Download evidence').click()
    assert receipt.value.suggested_filename == 'commissioning-evidence.json'
    assert exports == ['GET']
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []
