"""Reported model persistence presentation, isolated fixture only."""

from pathlib import Path

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize('language,theme,width', [('vi', 'light', 390), ('en', 'dark', 1440)])
def test_reported_model_updates_identity_without_unlocking_control(browser_page, language, theme, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 980})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    saved = None
    reads = []

    def state(route):
        response = route.fetch()
        data = response.json()
        data['control_implementation'] = 'partial'
        data['device']['reported_information'] = saved
        route.fulfill(response=response, json=data)

    def inspect(route):
        nonlocal saved
        reads.append(route.request.url)
        saved = {'available': True, 'source': 'VENDOR_REPORTED', 'source_timestamp': None,
            'control_eligible': False, 'received_at': '2026-10-19T05:00:00Z',
            'reported_model': 'MODEL100-TEST', 'reported_name': 'Workshop roof',
            'information_read': True, 'firmware_read': True,
            'firmware': [{'number': 1, 'version': 'V1.2.3'}, {'number': 2, 'version': None}]}
        route.fulfill(json=saved)

    page.route('**/api/control/device-state/*', state)
    page.route('**/api/devices/*/information-inspection', inspect)
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity'], 'reason': None}))
    page.goto(origin + '/#operations/main/control')
    page.reload()
    page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
    identity = page.locator('.control-identity')
    expect(identity.locator('.reported-identity-model')).to_have_count(0)
    expect(identity.locator('.reported-identity-name')).to_have_count(0)
    identity.locator('.control-device-information > summary').click()
    page.locator('.control-diagnostics > summary').click()
    page.locator('.configuration-inspection select').select_option('identity')
    page.locator('.configuration-inspection button').click()
    expect(identity.locator('.reported-identity-model')).to_contain_text('MODEL100-TEST')
    expect(identity.locator('.reported-identity-name')).to_contain_text('Workshop roof')
    expect(identity).to_contain_text('không phải xác nhận quyền điều khiển' if language == 'vi' else 'not control approval')
    expect(identity.locator('.reported-identity-versions')).not_to_have_attribute('open', '')
    select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    expect(page.get_by_role('button', name='Xem trước thay đổi' if language == 'vi' else 'Preview change', exact=True)).to_have_count(0)
    page.reload()
    page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
    identity.locator('.control-device-information > summary').click()
    expect(identity.locator('.reported-identity-model')).to_contain_text('MODEL100-TEST')
    expect(identity.locator('.reported-identity-name')).to_contain_text('Workshop roof')
    assert len(reads) == 1  # Reload uses stored observation, not vendor quota.
    expect(page.locator('.control-diagnostics')).not_to_have_attribute('open', '')
    identity.locator('.reported-identity-versions summary').click()
    expect(identity).to_contain_text('V1.2.3')
    expect(identity).to_contain_text('2: —')
    identity.locator('.reported-identity-versions summary').click()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []
    folder = Path('work/qa-reported-identity')
    folder.mkdir(parents=True, exist_ok=True)
    identity.screenshot(path=str(folder / f'identity-{language}-{width}.png'))
    # A new scoped response must clear the old model, not retain stale UI.
    saved = None
    page.reload()
    expect(identity.locator('.reported-identity-model')).to_have_count(0)
    expect(identity.locator('.reported-identity-name')).to_have_count(0)
    assert len(reads) == 1


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
def test_inventory_search_and_cards_use_labelled_reported_model(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    def inventory(route):
        response = route.fetch()
        data = response.json()
        for i, device in enumerate(data['devices']):
            device['model'] = None
            device['identity']['model'] = None
            device['reported_information'] = {'source': 'VENDOR_REPORTED',
                'control_eligible': False, 'information_read': True,
                'reported_model': f'REPORTED{i}-TEST'}
        route.fulfill(response=response, json=data)
    page.route('**/api/fleet/devices-overview*', inventory)
    posts = []
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#devices/main')
    page.reload()
    page.get_by_label('Tìm thiết bị' if language == 'vi' else 'Find equipment', exact=True).fill('reported0-test')
    label = 'Hãng báo cáo' if language == 'vi' else 'Vendor-reported'
    expect(page.locator('.equipment-model')).to_have_count(1)
    expect(page.locator('.equipment-model')).to_contain_text('REPORTED0-TEST')
    expect(page.locator('.equipment-model')).to_contain_text(label)
    page.get_by_role('button', name='Dạng thẻ' if language == 'vi' else 'Cards', exact=True).click()
    expect(page.locator('.plant-visual-card .equipment-model')).to_contain_text(label)
    assert not [url for url in posts if '/information-inspection' in url or '/commands' in url]
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
