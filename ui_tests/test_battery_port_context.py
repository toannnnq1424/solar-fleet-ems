"""Reported branch identity, not serial arithmetic or hardware acceptance."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


def fixture_devices(base):
    now = datetime.now(timezone.utc)
    def device(key, kind, serial, name=None, parent=None, port=None):
        values = {'B1P1': 0.52839, 'B1P2': 0.52704, 'B2P1': 0, 'B2P2': -0.00275}
        return {**base, 'id': key, 'type': kind, 'vendor_id': serial, 'serial': serial,
                'serial_number': serial, 'name': name, 'reported_information': None,
                'vendor_report': {'battery_power_kw': values.get(key)},
                'vendor_receipt': {'received_at': now.isoformat(), 'receipt_expired': False,
                                   'receipt_valid_until': (now + timedelta(minutes=5)).isoformat()},
                'reported_relationship': None if parent is None else {
                    'parent_id': parent, 'port': port, 'quality': 'VENDOR_REPORTED', 'control_eligible': False}}
    return [device('B2P2', 'BAT_SYS', 'UNRELATED-Z', parent='B2', port='2'),
            device('I2', 'INVERTER', 'INV-SECOND', 'Inverter 2'),
            device('B1P1', 'BAT_SYS', 'UNRELATED-C', parent='B1', port='1'),
            device('B2', 'BATTERY_BANK', 'BANK-FIRST', parent='I2'),
            device('B1P2', 'BAT_SYS', 'UNRELATED-A', parent='B1', port='2'),
            device('I1', 'INVERTER', 'INV-FIRST', 'Inverter 1'),
            device('B1', 'BATTERY_BANK', 'BANK-SECOND', parent='I1'),
            device('B2P1', 'BAT_SYS', 'UNRELATED-B', parent='B2', port='1')]


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
def test_catalog_and_picker_group_two_ports_under_each_original_inverter(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    rows = []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        body['devices'] = fixture_devices(body['devices'][0])
        rows[:] = body['devices']
        route.fulfill(response=response, json=body)

    def inventory(route):
        response = route.fetch()
        body = response.json()
        body['devices'] = fixture_devices(body['devices'][0])
        body['summary']['total_devices'] = len(body['devices'])
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet', fleet)
    page.route('**/api/fleet/devices-overview*', inventory)
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.goto(origin + '/#devices/main')
    page.reload()
    expect(page.locator('.device-workspace-container')).to_be_visible()
    vi = language == 'vi'
    page.get_by_role('button', name='Dạng bảng' if vi else 'Table', exact=True).click()
    expected = [f"{'Pin cổng' if vi else 'Battery port'} {port} · Inverter {inverter}"
                for inverter in (1, 2) for port in (1, 2)]
    names = page.locator('.equipment-inventory-identity b')
    expect(names).to_contain_text(['Inverter 1', 'Inverter 2',
        ('Cụm pin' if vi else 'Battery bank') + ' · Inverter 1',
        ('Cụm pin' if vi else 'Battery bank') + ' · Inverter 2', *expected])
    search = page.get_by_label('Tìm thiết bị' if vi else 'Find equipment', exact=True)
    search.fill('UNRELATED-A')
    expect(names).to_have_count(1)
    expect(names).to_have_text(expected[1])
    search.fill('')
    result = page.evaluate('''async rows => {
      const {equipmentCatalog}=await import('/static/equipment-labels.js');
      const before=JSON.stringify(rows), view=equipmentCatalog(rows);
      const simple=items=>equipmentCatalog(items).map(r=>[r.device.id,r.title,r.serial]);
      return {unchanged:before===JSON.stringify(rows), normal:simple(rows),reverse:simple([...rows].reverse()),
              ids:view.map(r=>r.device.id)};
    }''', rows)
    assert result['unchanged'] and result['normal'] == result['reverse']
    assert result['ids'] == ['I1', 'I2', 'B1', 'B2', 'B1P1', 'B1P2', 'B2P1', 'B2P2']
    power_cells = page.locator('.equipment-inventory-results tbody [data-column="power"] b')
    expect(power_cells).to_have_text(['—', '—', '—', '—',
        '0.52839 kW', '0.52704 kW', '0 kW', '-0.00275 kW'])
    page.get_by_label('Loại thiết bị' if vi else 'Equipment type', exact=True).select_option('BAT_SYS')
    page.get_by_role('button', name='Dạng thẻ' if vi else 'Cards', exact=True).click()
    cards = page.locator('.equipment-inventory-card')
    expect(cards).to_have_count(4)
    expect(cards.locator('.plant-card-title')).to_have_text(expected)
    expect(cards.locator('.equipment-card-serial-value')).to_have_text([
        'UNRELATED-C', 'UNRELATED-A', 'UNRELATED-B', 'UNRELATED-Z'])
    expect(cards.locator('.equipment-card-readings b')).to_have_text([
        '0.52839 kW', '0.52704 kW', '0 kW', '-0.00275 kW'])
    for card_width in (390, 1067, 1440):
        page.set_viewport_size({'width': card_width, 'height': 1000})
        page.evaluate('document.fonts.ready')
        for power in cards.locator('.equipment-card-readings b').all():
            assert power.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.goto(origin + '/#operations/main/control')
    picker = page.get_by_label('Thiết bị điều khiển' if vi else 'Control device', exact=True)
    expect(picker.locator('option')).to_have_count(8)
    options = picker.locator('option').all_text_contents()
    assert all(label.startswith(title) for label, title in zip(options[4:], expected, strict=True))
    picker.select_option('B1P2')
    expect(picker).to_have_value('B1P2')
    assert page.request.get(origin + '/api/commands').json() == []
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')


def test_relation_labels_never_infer_ports_or_cross_scope_and_keep_operator_alias(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate('''async () => {
      const {equipmentCatalog}=await import('/static/equipment-labels.js');
      const base={site_id:'s',integration_id:'account'};
      const link=(parent,port)=>({parent_id:parent,port,quality:'VENDOR_REPORTED',control_eligible:false});
      const rows=[{...base,id:'i',type:'INVERTER',vendor_id:'i',name:'Plant inverter'},
        {...base,id:'named',type:'BAT_SYS',vendor_id:'named',name:'Workshop bank',reported_relationship:link('i','1')},
        {...base,id:'unknown',type:'BAT_SYS',vendor_id:'BAT2-looking-SN'},
        {...base,id:'foreign',type:'BAT_SYS',vendor_id:'foreign',site_id:'other',reported_relationship:link('i','2')},
        {...base,id:'grant',type:'BAT_SYS',vendor_id:'grant',reported_relationship:{...link('i','3'),control_eligible:true}},
        {...base,id:'cycle-a',type:'BAT_SYS',vendor_id:'a',reported_relationship:link('cycle-b','1')},
        {...base,id:'cycle-b',type:'BAT_SYS',vendor_id:'b',reported_relationship:link('cycle-a','2')}];
      return Object.fromEntries(equipmentCatalog(rows).map(r=>[r.device.id,{title:r.title,context:r.contextLabel||null,label:r.label}]));
    }''')
    assert result['named']['title'] == 'Workshop bank'
    assert result['named']['context'] == 'Plant inverter'
    assert 'Plant inverter' in result['named']['label']
    for key in ('unknown', 'foreign', 'grant', 'cycle-a', 'cycle-b'):
        assert result[key]['context'] is None
        assert 'port' not in result[key]['title'].lower()
