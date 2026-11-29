"""Shared device labels and rollout targeting; isolated data, never hardware."""

from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def test_plant_overview_reuses_catalog_order_names_serials_and_reported_model(browser_page):
    page, origin = browser_page
    def overview(route):
        response = route.fetch()
        body = response.json()
        base = body['equipment']['items'][0]
        body['equipment']['items'] = [{**base, 'id': key, 'type': kind, 'serial': serial,
            'vendor_id': serial, 'name': serial, 'model': None,
            'identity': {**base.get('identity', {}), 'model': None},
            'reported_information': {'source': 'VENDOR_REPORTED', 'control_eligible': False,
                                     'information_read': True, 'reported_model': 'GW100K-ET'}}
            for key, kind, serial in [('meter', 'SMART_METER', 'M1'), ('inv10', 'INVERTER', 'INV10'),
                                      ('bank', 'BATTERY_BANK', 'B1'), ('inv2', 'INVERTER', 'INV2')]]
        route.fulfill(response=response, json=body)
    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/control/device-state/*', lambda route: route.fulfill(json={'intent_capabilities': []}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    expect(page.get_by_label('Device to inspect').locator('option')).to_have_text([
        'Inverter 1 · INV2', 'Inverter 2 · INV10', 'Battery bank 1 · B1', 'Meter 1 · M1'])
    expect(page.locator('.overview-device-identity button')).to_have_text([
        'Inverter 1', 'Inverter 2', 'Battery bank 1', 'Meter 1'])
    expect(page.locator('.overview-device-identity span')).to_have_text(['INV2', 'INV10', 'B1', 'M1'])
    expect(page.locator('.overview-device-identity').first.locator('..')).to_contain_text('INV2')
    expect(page.locator('.equipment-model').first).to_contain_text('GW100K-ET')
    expect(page.locator('.equipment-model').first).to_contain_text('Vendor-reported')
    assert page.request.get(origin + '/api/commands').json() == []


def test_catalog_stable_order_names_aliases_and_no_mutation(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate('''async () => {
      const {equipmentCatalog}=await import('/static/equipment-labels.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage('vi');
      const d=(id,type,serial,name=null,site_id='a')=>({id,type,vendor_id:serial,name,site_id});
      const rows=[d('meter','SMART_METER','VD3001'),d('inv10','INVERTER','SN10'),
        d('bank','BATTERY_BANK','VD2007'),d('inv2','INVERTER','SN2','SN2'),
        d('logger','LOGGER','LG1'),d('custom','INVERTER','SN1','Biến tần 1'),
        d('otherplant','INVERTER','SN0',null,'b'),d('unknown','UNKNOWN','XX'),
        d('rack','BATTERY_RACK','RA1'),d('bat','BATTERY','BA1'),
        d('custom2','INVERTER','SN3','Mái xưởng'),d('missing','UNKNOWN','')];
      const sites=[{id:'a',name:'Plant A'},{id:'b',name:'Plant B'}];
      const snapshot=JSON.stringify(rows);
      const view=equipmentCatalog(rows,sites);
      const simple=v=>v.map(r=>[r.device.id,r.title,r.serial,r.group]);
      const reordered=equipmentCatalog([...rows].reverse(),sites);
      return {rows:simple(view),reverse:simple(reordered),unchanged:JSON.stringify(rows)===snapshot,
        filtered:simple(view.filter(r=>r.search.includes('sn10'))),
        scoped:simple(equipmentCatalog(rows.filter(d=>d.site_id==='a'),sites)),
        missing:equipmentCatalog(undefined,undefined)};
    }''')
    assert result['unchanged']
    assert result['rows'] == result['reverse']
    names = {row[0]: row[1] for row in result['rows']}
    assert names['custom'] == 'Biến tần 1'
    assert names['custom2'] == 'Mái xưởng'
    assert names['inv2'] == 'Biến tần 2'
    assert names['inv10'] == 'Biến tần 3'
    assert names['otherplant'] == 'Biến tần 1'
    assert names['bank'] == 'Cụm pin 1'
    assert names['meter'] == 'Công tơ 1'
    assert names['logger'] == 'Bộ ghi dữ liệu 1'
    assert names['rack'] == 'Rack pin 1'
    assert result['filtered'] == [['inv10', 'Biến tần 3', 'SN10', 'inverter']]
    assert result['scoped'] == [row for row in result['rows'] if row[0] != 'otherplant']
    assert result['missing'] == []


def test_archive_selector_uses_shared_names_order_and_exact_query_ids(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def fleet(route):
        response = route.fetch()
        data = response.json()
        base = data['devices'][0]
        data['devices'] = [{**base, 'id': key, 'type': kind, 'vendor_id': serial, 'name': None}
                           for key, kind, serial in [('m', 'SMART_METER', 'M1'),
                               ('i10', 'INVERTER', 'INV10'), ('b', 'BATTERY_BANK', 'B1'),
                               ('i2', 'INVERTER', 'INV2')]]
        route.fulfill(response=response, json=data)

    queries = []

    def query(route):
        body = route.request.post_data_json
        queries.append(body)
        route.fulfill(json={'intent': body['intent'], 'window': body,
            'table': {'rows': [{'device_id': 'i10', 'metric': 'power', 'value': 0, 'unit': 'kW',
                'quality': 'UNVERIFIED', 'source_timestamp': None,
                'received_at': body['end'], 'freshness': 'UNKNOWN'}]}, 'sources': [], 'truncated': False})

    page.route('**/api/fleet', fleet)
    page.route('**/analytics/query', query)
    page.goto(origin + '/#reports/main/warehouse')
    page.reload()  # Hash navigation retains the old fleet; load the routed fixture.
    picker = page.get_by_label('Device', exact=True)
    expect(picker.locator('option')).to_have_text(['All devices', 'Inverter 1 · INV2',
        'Inverter 2 · INV10', 'Battery bank 1 · B1', 'Meter 1 · M1'])
    picker.select_option('i10')
    page.get_by_role('button', name='Run analysis', exact=True).click()
    expect(page.locator('.analytics-result')).to_contain_text('Inverter 2 · INV10')
    assert queries[-1]['device_id'] == 'i10'
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('lang,width', [('en', 1440), ('vi', 390)])
def test_ems_names_forecast_states_and_balance_order(browser_page, lang, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{lang}')")

    def fleet(route):
        response = route.fetch()
        data = response.json()
        base = next(d for d in data['devices'] if d['site_id'] == 'SIM-SITE-0')
        data['devices'] = [{**base, 'id': key, 'type': kind, 'vendor_id': serial,
                            'name': None, 'identity': None, 'vendor': None, 'brand': None}
                           for key, kind, serial in [('m', 'SMART_METER', 'M1'),
                               ('i10', 'INVERTER', 'INV10'), ('b', 'BATTERY_BANK', 'B1'),
                               ('i2', 'INVERTER', 'INV2')]]
        route.fulfill(response=response, json=data)

    page.route('**/api/fleet', fleet)
    page.goto(origin + '/#operations/main/rules')
    page.reload()
    picker = page.get_by_label('Thiết bị dự báo' if lang == 'vi' else 'Forecast device', exact=True)
    expect(picker.locator('option')).to_have_count(4)
    options = picker.locator('option').all_text_contents()
    prefixes = ['Biến tần 1 · INV2', 'Biến tần 2 · INV10', 'Cụm pin 1 · B1', 'Công tơ 1 · M1'] if lang == 'vi' else [
        'Inverter 1 · INV2', 'Inverter 2 · INV10', 'Battery bank 1 · B1', 'Meter 1 · M1']
    assert all(label.startswith(prefix) for label, prefix in zip(options, prefixes, strict=True))
    assert all('Solar' not in label for label in options)
    picker.select_option('i10')
    pending = []
    page.route('**/forecast-baseline', lambda route: pending.append(route))
    calculate = page.get_by_role('button', name='Tính dự báo 24 giờ' if lang == 'vi' else 'Calculate 24-hour baseline', exact=True)
    calculate.click()
    expect(picker).to_be_disabled()
    expect(calculate).to_be_disabled()
    assert pending[0].request.url.endswith('/devices/i10/forecast-baseline')
    pending.pop().fulfill(json={'metrics': {
        'pv_w': {'status': 'BASELINE_ONLY', 'training_days': 4, 'training_hours': 48,
                 'points': [{'local_time': '2026-10-18T01:00:00Z', 'value_w': 0, 'method': 'WEEKDAY_HOUR'},
                            {'local_time': '2026-10-18T02:00:00Z', 'value_w': None, 'method': 'constructor'}]},
        'load_w': {'status': 'COLD_START', 'training_days': 1, 'training_hours': 2, 'points': []},
        'PRIVATE_CANARY': {'status': 'PRIVATE_CANARY', 'points': []},
    }})
    content = page.locator('#content')
    expect(content).to_contain_text('Chưa đủ lịch sử để dự báo' if lang == 'vi' else 'Insufficient history for a baseline')
    expect(content).to_contain_text('Chưa xác định cơ sở' if lang == 'vi' else 'Basis unavailable')
    assert not any(code in content.inner_text() for code in ['PRIVATE_CANARY', 'BASELINE_ONLY', 'COLD_START', 'WEEKDAY_HOUR', 'function Object'])
    expect(picker).to_be_enabled()
    picker.select_option('i2')
    expect(content).not_to_contain_text('Chưa đủ lịch sử để dự báo' if lang == 'vi' else 'Insufficient history for a baseline')
    calculate.click()
    pending.pop().fulfill(json={'metrics': {}})
    expect(content).to_contain_text('Chưa có dữ liệu dự báo.' if lang == 'vi' else 'No baseline data available.')

    calls = []
    def balance(route):
        calls.append(route.request.post_data_json)
        if len(calls) == 1:
            route.fulfill(status=422, json={'detail': 'fleet_battery_topology_required'})
            return
        route.fulfill(json={'allocations': {'i10': 2, 'i2': 1}, 'projected_socs': {'i10': 51, 'i2': 52},
                            'target_total_kw': 3, 'eligible_members': 2, 'excluded_members': 2,
                            'battery_topology': 'DECLARED_INDEPENDENT'})
    page.route('**/fleet-balance', balance)
    page.get_by_label('Tổng công suất mục tiêu (kW)' if lang == 'vi' else 'Target Total Power (kW)', exact=True).fill('3')
    balance_button = page.get_by_role('button', name='Phân bổ công suất cân bằng pin' if lang == 'vi' else 'Compute Balanced Allocation', exact=True)
    balance_button.click()
    expect(content).to_contain_text('khai báo kết nối DC' if lang == 'vi' else 'declare a DC connection')
    balance_button.click()
    expect(content).to_contain_text('sơ đồ đã khai báo' if lang == 'vi' else 'declared topology')
    rows = page.locator('tbody tr').filter(has_text='INV')
    expect(rows).to_have_count(2)
    assert [row.split(' · ')[0] for row in rows.all_text_contents()] == (['Biến tần 1', 'Biến tần 2'] if lang == 'vi' else ['Inverter 1', 'Inverter 2'])
    assert calls == [{'target_total_kw': 3, 'mode': 'charge'}] * 2
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('width,lang,theme', [(1440, 'en', 'light'), (390, 'vi', 'light'), (390, 'en', 'dark')])
def test_rollout_grouping_filter_preserves_selection_and_target_ids(browser_page, width, lang, theme):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    # Real shared workspace with a shuffled, sanitized fleet response.
    def fleet(route):
        response = route.fetch()
        data = response.json()
        base = data['devices'][0]
        rows = [('m', 'SMART_METER', 'VD30010000000001'), ('i10', 'INVERTER', 'INV10'),
                ('b', 'BATTERY_BANK', 'VD20070000000001'), ('i2', 'INVERTER', 'INV2'),
                ('l', 'LOGGER', 'LOG000000000001')]
        data['devices'] = [{**base, 'id': key, 'type': kind, 'vendor_id': serial, 'name': None}
                           for key, kind, serial in rows]
        route.fulfill(response=response, json=data)

    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{lang}')")
    page.route('**/api/fleet', fleet)
    page.goto(origin + '/#operations/rollouts')
    page.reload()
    page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
    targets = page.locator('.rollout-target')
    expect(targets).to_have_count(5)
    assert targets.evaluate_all('(nodes)=>nodes.map(n=>n.dataset.deviceId)') == ['i2', 'i10', 'b', 'l', 'm']
    expect(targets.nth(0).locator('b')).to_have_text('Biến tần 1' if lang == 'vi' else 'Inverter 1')
    expect(targets.nth(1).locator('b')).to_have_text('Biến tần 2' if lang == 'vi' else 'Inverter 2')
    expect(page.locator('.equipment-group-heading')).to_have_count(4)
    targets.nth(1).get_by_role('checkbox').check()
    targets.nth(2).get_by_role('checkbox').check()
    search = page.get_by_label('Tìm thiết bị trong phạm vi' if lang == 'vi' else 'Find equipment in scope', exact=True)
    search.fill('INV2')
    expect(targets).to_have_count(1)
    expect(page.locator('.rollout-editor .card-head')).to_contain_text('2 / 20')
    search.fill('INV10')
    expect(targets.locator('b')).to_have_text('Biến tần 2' if lang == 'vi' else 'Inverter 2')
    expect(targets.get_by_role('checkbox')).to_be_checked()
    search.fill('no match')
    expect(targets).to_have_count(0)
    search.fill('')
    expect(page.locator('.rollout-target input:checked')).to_have_count(2)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    contrast = page.locator('.rollout-target:has(input:checked)').first.evaluate('''node => {
      const rgb=s=>s.startsWith('color(srgb')?s.match(/[\\d.]+/g).slice(0,3).map(Number):s.match(/[\\d.]+/g).slice(0,3).map(x=>Number(x)/255);
      const lum=s=>{const v=rgb(s).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return v[0]*.2126+v[1]*.7152+v[2]*.0722;};
      const bg=lum(getComputedStyle(node).backgroundColor);
      return [...node.querySelectorAll('b,small')].map(n=>{const fg=lum(getComputedStyle(n).color);return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);});
    }''')
    assert min(contrast) >= 4.5
    out = Path('work/qa-equipment-labels')
    out.mkdir(parents=True, exist_ok=True)
    page.locator('.rollout-editor-grid > .card').first.screenshot(path=str(out / f'{lang}-{theme}-{width}.png'))
    captured = []

    def save(route):
        captured.append(route.request.post_data_json)
        route.fulfill(status=409, json={'detail': 'revision_conflict'})

    page.route('**/api/rollouts', save)
    page.get_by_label('Tên đợt triển khai' if lang == 'vi' else 'Rollout name', exact=True).fill('Synthetic draft')
    page.get_by_label('Thay đổi' if lang == 'vi' else 'Setting', exact=True).select_option('SET_RESERVE_SOC')
    page.get_by_label('Giá trị theo hồ sơ thiết bị' if lang == 'vi' else 'Value in device profile units', exact=True).fill('20')
    page.get_by_role('button', name='Lưu bản nháp và xem xét' if lang == 'vi' else 'Save draft for review', exact=True).click()
    expect(page.locator('.rollout-editor [role="alert"]')).to_be_visible()
    assert [action['device_id'] for action in captured[0]['actions']] == ['i10', 'b']
    assert page.request.get(origin + '/api/commands').json() == []
