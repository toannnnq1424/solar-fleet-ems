"""Shared equipment visuals, metadata and control surfaces. Isolated fixture only."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width,theme', [('en', 1440, 'light'), ('vi', 390, 'dark')])
def test_metadata_drawer_preserves_monitor_context_and_does_not_fetch_vendor(browser_page, language, width, theme):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    posts = []

    def detail(route):
        response = route.fetch()
        body = response.json()
        body['device']['identity'].update(model=None, firmware=None)
        body['device']['metadata'] = {'private_blob': 'PRIVATE_CANARY_DO_NOT_DISPLAY'}
        body['reported_information'] = {'source': 'VENDOR_REPORTED', 'control_eligible': False,
            'information_read': True, 'firmware_read': True, 'reported_model': 'MODEL100-TEST',
            'reported_device_version': '010101',
            'reported_name': 'Fixture roof', 'firmware': [{'number': 1, 'version': 'V1.2.3'}],
            'received_at': now.isoformat()}
        body['latest'].update(received_at=now.isoformat(), receipt_expired=False,
            receipt_valid_until=(now + timedelta(minutes=5)).isoformat(), reported={
                'serial': body['device']['vendor_id'], 'rated_kw': 10, 'ac_kw': 5.25, 'pv_dc_kw': 0,
                'periods': {'month': {'generation_kwh': 82, 'charge_kwh': 0}}})
        route.fulfill(response=response, json=body)

    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.set_viewport_size({'width': width, 'height': 1000})
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#devices/main')
    page.reload()
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    page.get_by_role('button', name='Detail & native readings' if language == 'en' else 'Chi tiết & thông số gốc', exact=True).first.click()
    report = page.locator('.device-report-panel')
    expect(page.locator('.device-identity-details')).not_to_have_attribute('open', '')
    if width > 760:
        expect(report.locator('.equipment-power-dial')).to_be_visible()
        assert report.locator('.equipment-power-dial').bounding_box()['y'] < 500
    period = report.get_by_label('Device energy period' if language == 'en' else 'Kỳ điện năng thiết bị', exact=True)
    period.select_option('month')
    expect(report.locator('.power-dial-needle')).to_have_count(1)
    expect(report.locator('.device-report-current')).to_have_text('5.25 kW')
    report.get_by_role('button', name='Equipment information' if language == 'en' else 'Thông tin thiết bị', exact=True).click()
    panel = page.locator('dialog.side-panel')
    expect(panel).to_be_visible()
    expect(panel).to_contain_text('MODEL100-TEST')
    expect(panel).not_to_contain_text('PRIVATE_CANARY')
    versions = panel.locator('.equipment-firmware-details')
    expect(versions).not_to_have_attribute('open', '')
    expect(panel.get_by_text('V1.2.3', exact=True)).not_to_be_visible()
    versions.locator('summary').click()
    expect(versions).to_contain_text('V1.2.3')
    expect(versions).to_contain_text('Component 1' if language == 'en' else 'Thành phần 1')
    # A component is visible on request without inventing ARM/DSP/BMS identity.
    fields = panel.locator('.equipment-metadata-field')
    expect(fields).to_have_count(6)
    expect(fields.filter(has_text='Firmware version' if language == 'en' else 'Phiên bản vi chương trình')).to_contain_text('010101')
    expect(fields.filter(has_text='Rated output' if language == 'en' else 'Công suất định mức')).to_contain_text('10 kW')
    geometry = panel.bounding_box()
    assert abs(geometry['x'] + geometry['width'] - width) <= 2
    assert geometry['height'] >= 998
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    folder = Path('work/qa-gw43')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'metadata-{language}-{theme}-{width}.png'), full_page=True)
    page.keyboard.press('Escape')
    expect(panel).to_have_count(0)
    expect(page.locator('#dialog')).to_be_visible()
    expect(period).to_have_value('month')
    expect(report.locator('.device-energy-metrics')).to_contain_text('82 kWh')
    assert not [url for url in posts if '/information-inspection' in url or '/commands' in url or '/plans' in url]
    assert not [url for url in posts if '/warranty-inspection' in url]
    assert page.request.get(origin + '/api/commands').json() == []
    page.get_by_role('button', name='Basic information' if language == 'en' else 'Thông tin cơ bản', exact=True).click()
    expect(page.locator('dialog.side-panel')).to_be_visible()
    page.get_by_role('button', name='Close information panel' if language == 'en' else 'Đóng bảng thông tin', exact=True).click()
    expect(page.locator('#dialog')).to_be_visible()


def test_both_metadata_entries_use_latest_snapshot_and_clear_after_access_revocation(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    version, denied = ['V1.0'], [False]
    def detail(route):
        if denied[0]:
            route.fulfill(status=403, json={'detail': 'scope denied'})
            return
        response = route.fetch()
        body = response.json()
        body['device']['identity'].update(model=None, firmware=None)
        body['reported_information'] = {'source': 'VENDOR_REPORTED', 'control_eligible': False,
            'information_read': True, 'firmware_read': True, 'reported_model': 'MODEL100-TEST',
            'firmware': [{'number': 1, 'version': version[0]}],
            'received_at': datetime.now(timezone.utc).isoformat()}
        body['latest'].update(receipt_expired=False, reported={
            'serial': body['device']['vendor_id'], 'ac_kw': 5.25, 'rated_kw': 10, 'periods': {}})
        route.fulfill(response=response, json=body)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    basic = page.get_by_role('button', name='Basic information', exact=True)
    basic.click()
    panel = page.locator('dialog.side-panel')
    expect(panel).to_contain_text('V1.0')
    page.keyboard.press('Escape')
    version[0] = 'V2.0'
    monitor = page.locator('.device-live-monitor')
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(page.locator('.reported-identity-versions')).to_contain_text('V2.0')
    for entry in (basic, page.get_by_role('button', name='Equipment information', exact=True)):
        entry.click()
        expect(panel).to_contain_text('V2.0')
        expect(panel).not_to_contain_text('V1.0')
        page.keyboard.press('Escape')
    denied[0] = True
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(basic).to_be_disabled()
    expect(page.locator('.device-identity-details')).not_to_be_visible()
    expect(page.locator('.device-report-panel')).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []


def test_advanced_configuration_exposes_shared_catalogue_without_automatic_vendor_call(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    calls = []
    def catalogue(route):
        calls.append(route.request.post_data_json)
        route.fulfill(json={'device_id': 'fixture', 'available': True,
            'source': 'VENDOR_CATALOGUE', 'control_eligible': False,
            'categories': [{'number': 1, 'kind': 'general', 'state': 'read',
                'parameter_count': 1, 'entries': [{'number': 1, 'kind': 'charge_stop', 'state': 'listed'}]}]})
    page.route('**/api/devices/*/configuration-catalogue', catalogue)
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['inverter'], 'reason': None}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.get_by_role('tab', name='Advanced Config', exact=True).click()
    page.get_by_role('button', name='Vendor settings catalogue', exact=True).click()
    panel = page.locator('dialog.side-panel')
    expect(panel.get_by_role('combobox')).to_have_value('inverter')
    assert not calls
    panel.get_by_role('button', name='Read settings', exact=True).click()
    expect(panel.locator('.configuration-catalogue-group')).to_have_count(1)
    panel.locator('.configuration-catalogue-functions > summary').click()
    expect(panel).to_contain_text('Stop immediate charging')
    assert calls == [{}]
    page.keyboard.press('Escape')
    expect(panel).to_have_count(0)
    expect(page.locator('#dialog')).to_be_visible()
    expect(page.get_by_role('tab', name='Advanced Config', exact=True)).to_have_attribute('aria-selected', 'true')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('implementation,hardware,account', [
    ('complete', True, 'ui-admin'), ('complete', False, 'ui-admin'),
    ('partial', True, 'ui-admin'), ('not_implemented', True, 'ui-admin'),
    ('complete', True, 'ui-viewer'),
])
def test_main_and_device_control_share_the_same_guarded_task_card(browser_page, implementation, hardware, account):
    page, origin = browser_page
    login(page, origin, account)

    def state(route):
        response = route.fetch()
        data = response.json()
        data['control_implementation'] = implementation
        for cap in data['intent_capabilities']:
            cap['state'], cap['semantic_match'], cap['hardware_verified'] = 'VERIFIED', 'exact', hardware
        route.fulfill(response=response, json=data)

    page.route('**/api/control/device-state/*', state)
    page.goto(origin + '/#operations/main/control')
    card = page.locator('.control-primary')
    expect(card.locator('.control-group-card').first).to_be_visible()
    options = card.locator('.control-group-card').evaluate_all('nodes=>nodes.flatMap(n=>n.dataset.intents.split(" "))')
    enabled = implementation == 'complete' and hardware and account == 'ui-admin'
    may_review = account == 'ui-admin' and not enabled
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT', card)
    review = panel.get_by_role('button', name='Create control review work order', exact=True)
    preview = panel.get_by_role('button', name='Preview change', exact=True)
    if may_review:
        expect(review).to_be_enabled()
        expect(preview).to_have_count(0)
    else:
        assert preview.is_enabled() is enabled
    page.keyboard.press('Escape')
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.locator('#dialog').get_by_role('tab', name='Remote Control', exact=True).click()
    card = page.locator('#dialog .control-primary')
    expect(card).to_be_visible()
    assert card.locator('.control-group-card').evaluate_all('nodes=>nodes.flatMap(n=>n.dataset.intents.split(" "))') == options
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT', card)
    preview = panel.get_by_role('button', name='Preview change', exact=True)
    expect(page.locator('#dialog .configuration-inspection')).not_to_be_visible()
    expect(card.locator('table')).to_have_count(0)
    if enabled:
        preview.click()
        expect(page.locator('#dialog form')).to_be_visible()
        expect(page.locator('.control-settings-panel')).to_have_count(0)
    elif may_review:
        expect(preview).to_have_count(0)
        panel.get_by_role('button', name='Create control review work order', exact=True).click()
        expect(page.locator('#dialog form')).to_be_visible()
        assert page.locator('#dialog textarea').input_value().startswith("Setting to review")
    else:
        expect(preview).to_be_disabled()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('power,rating,needle,shown', [
    (0, 10, True, '0 kW'), (5, 10, True, '5 kW'), (10, 10, True, '10 kW'),
    (11, 10, False, '11 kW'), (-1, 10, False, '-1 kW'),
    (2, None, False, '2 kW'), (2, 0, False, '2 kW'),
    (None, 10, False, '—'), (True, 10, False, '—'),
])
def test_power_dial_never_fakes_zero_rating_or_out_of_scale_needle(browser_page, power, rating, needle, shown):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate('''async ({power,rating})=>{
      const {powerDial}=await import('/static/equipment-visuals.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage('en');
      const node=powerDial(power,rating);
      return {text:node.querySelector('.device-report-current').textContent,
        needle:node.querySelectorAll('.power-dial-needle').length,
        active:node.querySelectorAll('.power-dial-tick.is-active').length,
        overflow:node.querySelectorAll('.power-dial-overflow').length};
    }''', {'power': power, 'rating': rating})
    assert result['text'] == shown and result['needle'] == int(needle)
    if not needle:
        assert result['active'] == 0
    if isinstance(power, (int, float)) and not isinstance(power, bool) and rating and (power < 0 or power > rating):
        assert result['overflow'] == 1
