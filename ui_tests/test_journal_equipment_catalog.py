"""Journal presentation uses shared inventory, never rewrites command targets."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('lang,width', [('en', 1440), ('vi', 390)])
def test_journal_equipment_names_scope_exact_ids_and_export(browser_page, lang, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{lang}')")
    a10 = 'SIM-A10&scope=other+/#'

    def fleet(route):
        response = route.fetch()
        body = response.json()
        base, site = body['devices'][0], body['sites'][0]
        body['sites'] = [{**site, 'id': 'SIM-SITE-0', 'name': 'Plant A'},
                         {**site, 'id': 'SIM-SITE-1', 'name': 'Plant B'}]
        body['devices'] = [{**base, 'id': key, 'type': kind, 'vendor_id': serial,
            'name': serial, 'site_id': plant} for key, kind, serial, plant in [
                ('SIM-LOGGER', 'LOGGER', 'VD3001', 'SIM-SITE-0'),
                (a10, 'INVERTER', 'INV10', 'SIM-SITE-0'),
                ('SIM-B2', 'INVERTER', 'INV2', 'SIM-SITE-1'),
                ('SIM-BANK', 'BATTERY_BANK', 'VD2007', 'SIM-SITE-0'),
                ('SIM-A2', 'INVERTER', 'INV2', 'SIM-SITE-0'),
            ]]
        route.fulfill(response=response, json=body)

    commands = [
        {'id': 'SIM-CMD-A', 'device_id': a10, 'device_name': 'INV10', 'site_id': 'SIM-SITE-0'},
        {'id': 'SIM-CMD-B', 'device_id': 'SIM-B2', 'device_name': 'INV2', 'site_id': 'SIM-SITE-1'},
        {'id': 'SIM-CMD-OLD', 'device_id': 'REMOVED', 'device_name': 'Retired fixture', 'site_id': 'SIM-SITE-0'},
    ]
    queries, exports = [], []

    def listing(route):
        query = parse_qs(urlsplit(route.request.url).query)
        queries.append(query)
        rows = [{**row, 'command_name': 'Lệnh thử', 'command_name_en': 'Fixture command',
                 'raw_status': 'FAILED'} for row in commands
                if all(not query.get(key) or row[key] == query[key][0] for key in ('site_id', 'device_id'))]
        route.fulfill(json={'items': rows, 'total_items': len(rows), 'total_pages': 1, 'current_page': 1})

    def detail(route):
        command = next(row for row in commands if route.request.url.endswith(row['id']))
        route.fulfill(json={'command': {**command, 'status': 'FAILED', 'command_name': 'Lệnh thử',
                                       'command_name_en': 'Fixture command'}, 'stages': []})

    def export(route):
        exports.append(parse_qs(urlsplit(route.request.url).query))
        route.fulfill(body='id\nSIM-CMD-A\n', content_type='text/csv')

    page.route('**/api/fleet', fleet)
    page.route('**/api/journal/commands?*', listing)
    page.route('**/api/journal/commands/SIM-CMD-*', detail)
    page.route('**/api/journal/export?*', export)
    page.goto(origin + '/#operations/main/journal')
    page.reload()
    device = page.get_by_label('Lọc nhật ký theo thiết bị' if lang == 'vi' else 'Journal device filter', exact=True)
    plant = page.get_by_label('Lọc nhật ký theo nhà máy' if lang == 'vi' else 'Journal plant filter', exact=True)
    all_devices = 'Tất cả thiết bị' if lang == 'vi' else 'All Devices'
    inverter = 'Biến tần' if lang == 'vi' else 'Inverter'
    bank = 'Cụm pin' if lang == 'vi' else 'Battery bank'
    logger = 'Bộ ghi dữ liệu' if lang == 'vi' else 'Data logger'
    labels = [all_devices, f'{inverter} 1 · INV2', f'{inverter} 2 · INV10',
              f'{bank} 1 · VD2007', f'{logger} 1 · VD3001', f'{inverter} 1 · INV2']
    expect(device.locator('option')).to_have_text(labels)
    expect(device.locator('optgroup')).to_have_count(4)
    expect(page.locator('.journal-table tbody')).to_contain_text(f'{inverter} 2 · INV10')
    expect(page.locator('.journal-table tbody')).to_contain_text('Retired fixture')
    expect(page.locator('.journal-detail-card .drawer-header')).to_contain_text(f'{inverter} 2 · INV10')
    device.select_option(a10)
    expect(page.locator('.journal-table tbody tr')).to_have_count(1)
    assert queries[-1]['device_id'] == [a10]
    assert 'scope' not in queries[-1]
    with page.expect_download():
        page.get_by_role('button', name='Xuất dữ liệu CSV' if lang == 'vi' else 'Export CSV', exact=True).click()
    assert exports[-1]['device_id'] == [a10] and 'scope' not in exports[-1]
    plant.select_option('SIM-SITE-1')
    expect(device).to_have_value('ALL')
    expect(device.locator('option')).to_have_text([all_devices, f'{inverter} 1 · INV2'])
    expect(page.locator('.journal-table tbody tr')).to_have_count(1)
    assert queries[-1]['site_id'] == ['SIM-SITE-1'] and 'device_id' not in queries[-1]
    page.get_by_role('button', name='Xóa bộ lọc' if lang == 'vi' else 'Clear Filters', exact=True).click()
    expect(device.locator('option')).to_have_text(labels)
    page.set_viewport_size({'width': width, 'height': 1000})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    output = Path(__file__).resolve().parents[1] / 'work' / 'qa-audit'
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output / f'journal-catalog-{lang}-{width}.png'), full_page=True)
    # A global plant scope is not silently widened by the local Clear button.
    page.get_by_label('Phạm vi nhà máy' if lang == 'vi' else 'Plant scope', exact=True).select_option('SIM-SITE-0')
    expect(plant.locator('option')).to_have_text(['Plant A'])
    expect(device.locator('option')).to_have_text(labels[:-1])
    device.select_option(a10)
    expect(page.locator('.journal-table tbody tr')).to_have_count(1)
    page.get_by_role('button', name='Xóa bộ lọc' if lang == 'vi' else 'Clear Filters', exact=True).click()
    expect(device).to_have_value('ALL')
    expect(plant).to_have_value('SIM-SITE-0')
    expect(page.locator('.journal-table tbody tr')).to_have_count(2)
    assert queries[-1]['site_id'] == ['SIM-SITE-0'] and 'device_id' not in queries[-1]
    assert page.request.get(origin + '/api/commands').json() == []
