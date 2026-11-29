"""Native device-type codes stay query values, never inventory captions."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['en', 'vi'])
def test_inventory_native_families_keep_friendly_labels_and_exact_filter_ids(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def inventory(route):
        response = route.fetch()
        body = response.json()
        template = body['devices'][0]
        body['devices'] = [{**template, 'id': key, 'serial': key, 'vendor_id': key,
                            'name': name, 'type': kind} for key, kind, name in [
            ('SIM-PORT', 'BAT_SYS', 'Port fixture'),
            ('SIM-LOGGER', 'DONGLE', 'Logger fixture'),
            ('SIM-RACK', 'BATTERY_RACK', 'Rack fixture'),
        ]]
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet/devices-overview*', inventory)
    page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
    page.goto(origin + '/#devices/main')
    picker = page.get_by_label('Loại thiết bị' if language == 'vi' else 'Equipment type', exact=True)
    captions = picker.locator('option').all_text_contents()
    assert 'BAT_SYS' not in captions and 'DONGLE' not in captions and 'BATTERY_RACK' not in captions
    picker.select_option('BAT_SYS')
    rows = page.locator('#content tbody tr')
    expect(rows).to_have_count(1)
    expect(rows).to_contain_text('Port fixture')
    expect(rows).to_contain_text('Pin' if language == 'vi' else 'Battery')
    expect(rows).not_to_contain_text('BAT_SYS')
    picker.select_option('DONGLE')
    expect(rows).to_contain_text('Bộ ghi dữ liệu' if language == 'vi' else 'Data logger')
    expect(rows).not_to_contain_text('DONGLE')
    expect(picker).to_have_value('DONGLE')
    assert page.request.get(origin + '/api/commands').json() == []
