"""Synthetic read-only configuration UI. No customer sessions or vendor calls."""

from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def payload():
    return {'available': True, 'source': 'VENDOR_CACHE', 'received_at': '2026-10-18T07:30:00Z',
      'control_eligible': False, 'sections': [{'number': 1, 'settings': [
        {'kind': 'charge_start', 'value': None, 'unit': None, 'state': 'action'},
        {'kind': 'charge_end_soc', 'value': 0, 'unit': '%', 'state': 'cached', 'declared_range': [
            {'minimum': 0, 'maximum': 100, 'minimum_inclusive': True, 'maximum_inclusive': True}]},
        {'kind': 'charge_power', 'value': 65, 'unit': None, 'state': 'cached', 'declared_range': [
            {'minimum': 0, 'maximum': 60, 'minimum_inclusive': True, 'maximum_inclusive': False}]},
        {'kind': 'other', 'value': None, 'unit': None, 'state': 'ambiguous'},
    ]}]}


@pytest.mark.parametrize('width,language,theme', [(1440, 'en', 'light'), (390, 'vi', 'light'), (1440, 'vi', 'dark'), (390, 'en', 'dark')])
def test_read_only_settings_states_layout_and_no_native_codes(browser_page, width, language, theme):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    page.route('**/settings-fixture', lambda route: route.fulfill(content_type='text/html', body='''
      <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
      <link rel="stylesheet" href="/static/app.css"></head><body><main class="card"></main></body></html>'''))
    page.goto(origin + '/settings-fixture')
    page.evaluate('''async ({language,theme}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.dataset.theme=theme;
      const {configurationInspection}=await import('/static/configuration-inspection.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      window.reads=[];
      const ui={e,div,p:(text,cls)=>e('p',text,cls),
        btn:(text,fn,cls)=>{const n=e('button',text,cls);n.onclick=fn;return n;},
        table:(headers,rows)=>{const t=e('table');for(const row of [headers,...rows]){
          const tr=e('tr');tr.append(...row.map(v=>e('td',v)));t.append(tr);}return div('table-wrap',t);},
        api:(path,body)=>new Promise((resolve,reject)=>window.reads.push({path,body,resolve,reject}))};
      document.querySelector('main').append(configurationInspection(ui,'fixture/device'));
    }''', {'language': language, 'theme': theme})
    panel = page.locator('.configuration-inspection')
    button = panel.get_by_role('button')
    button.click()
    expect(button).to_be_disabled()
    expect(panel).to_have_attribute('aria-busy', 'true')
    assert page.evaluate('window.reads[0].path') == '/devices/fixture%2Fdevice/configuration-inspection'
    page.evaluate('data=>window.reads[0].resolve(data)', payload())
    expect(panel.locator('tr')).to_have_count(4)
    expect(panel.locator('.reading-details')).to_contain_text('1 other vendor catalogue entries' if language == 'en' else '1 mục khác trong danh mục hãng')
    expect(panel).to_contain_text('0 %')
    expect(panel).to_contain_text('[0 – 100] %')
    expect(panel).to_contain_text('[0 – 60)')
    expect(panel.locator('.settings-value-coverage')).to_contain_text('2/2')
    expect(panel.locator('.settings-value-coverage')).not_to_be_visible()
    expect(panel.locator('.settings-coverage')).not_to_be_visible()
    expect(panel.locator('.settings-received-at')).not_to_be_visible()
    expect(panel.locator('.settings-result-meta')).to_be_visible()
    expect(panel.locator('.settings-inspection-toolbar')).to_be_visible()
    expect(panel.locator('.settings-received-at')).to_contain_text(
        'Not the device measurement time' if language == 'en' else 'Không phải thời điểm đo tại thiết bị')
    expect(panel).to_contain_text('outside the declared range' if language == 'en' else 'nằm ngoài khoảng khai báo')
    expect(panel).to_contain_text('not commissioned safe operating limits' if language == 'en' else 'chưa phải giới hạn vận hành an toàn')
    help_block = panel.locator('.settings-reading-help')
    assert help_block.get_attribute('open') is None
    help_block.locator('summary').press('Enter')
    expect(help_block).to_have_attribute('open', '')
    expect(panel.locator('.settings-value-coverage')).to_be_visible()
    help_block.locator('summary').press('Enter')
    assert help_block.get_attribute('open') is None
    assert panel.locator('.setting-observation-row').count() == 3
    assert panel.locator('.setting-observation-row').first.locator('td').nth(2).get_attribute('data-label') == (
        'Vendor-declared range' if language == 'en' else 'Khoảng do hãng khai báo')
    if width == 390:
        assert panel.locator('.setting-observation-row').first.locator('td').first.evaluate('n=>getComputedStyle(n).display') == 'grid'
    expect(panel).to_contain_text('unit unknown' if language == 'en' else 'chưa rõ đơn vị')
    expect(panel).to_contain_text('no command sent' if language == 'en' else 'chưa gửi lệnh')
    assert panel.get_by_role('button').count() == 1
    assert '47546' not in panel.inner_text() and 'charge_end_soc' not in panel.inner_text()
    contrast = button.evaluate('''node => {
      const style=getComputedStyle(node);
      const lum=s=>{const v=s.match(/[\\d.]+/g).slice(0,3).map(Number).map(x=>{
        x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;});return v[0]*.2126+v[1]*.7152+v[2]*.0722;};
      const a=lum(style.color),b=lum(style.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    }''')
    assert contrast >= 4.5
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    folder = Path('work/qa-configuration-inspection')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'{language}-{theme}-{width}.png'), full_page=True)
    button.click()
    expect(panel.locator('table')).to_have_count(0)
    page.evaluate("window.reads[1].reject(new Error('token=SECRET_CANARY'))")
    expect(button).to_be_enabled()
    expect(panel.locator('table')).to_have_count(0)
    assert 'SECRET_CANARY' not in panel.inner_text()
    button.click()
    page.evaluate("window.reads[2].resolve({available:false,sections:[],reason:'adapter_feature_not_implemented'})")
    expect(panel).to_contain_text('does not implement' if language == 'en' else 'chưa triển khai')
    button.click()
    page.evaluate("window.reads[3].resolve({available:false,sections:[],reason:'battery_index_unavailable'})")
    expect(panel).to_contain_text('without a settings selection index' if language == 'en' else 'thiếu chỉ số chọn cấu hình')
    button.click()
    page.evaluate("window.reads[4].resolve({available:false,sections:[],reason:'battery_connection_unavailable'})")
    expect(panel).to_contain_text('not confirmed connected' if language == 'en' else 'chưa được hãng xác nhận đang kết nối')
    button.click()
    page.evaluate("window.reads[5].reject(Object.assign(new Error('CANARY'),{code:'device_discovery_required'}))")
    expect(panel).to_contain_text('waiting for its next sync' if language == 'en' else 'đang chờ lượt đồng bộ tiếp theo')
    assert 'CANARY' not in panel.inner_text()
    for index, code, message in [
        (6, 'vendor_rate_limited', 'limiting read requests' if language == 'en' else 'giới hạn tần suất đọc'),
        (7, 'vendor_backoff_active', 'backing off' if language == 'en' else 'đang tạm nghỉ'),
        (8, 'goodwe_plus_request_rejected', 'SEMS+ rejected' if language == 'en' else 'SEMS+ từ chối'),
    ]:
        button.click()
        page.evaluate('({index,code})=>window.reads[index].reject(Object.assign(new Error("SECRET_CANARY"),{code}))',
                      {'index': index, 'code': code})
        expect(panel).to_contain_text(message)
        assert 'SECRET_CANARY' not in panel.inner_text()
    partial = payload()
    partial['sections'] += [
        {'number': 2, 'state': 'unavailable', 'reason': 'request_rejected', 'settings': []},
        {'number': 3, 'state': 'unavailable', 'reason': 'connection_unconfirmed', 'settings': []},
        {'number': 4, 'state': 'unavailable', 'reason': 'selection_missing', 'settings': []},
        {'number': 5, 'state': 'unavailable', 'reason': 'rate_limited', 'settings': []},
        {'number': 6, 'state': 'unavailable', 'reason': 'not_attempted', 'settings': []},
    ]
    button.click()
    page.evaluate('data=>window.reads[9].resolve(data)', partial)
    expect(panel.locator('.settings-coverage')).to_contain_text('1/6')
    expect(panel.locator('.settings-inspection-group')).to_have_count(6)
    expect(panel.locator('table')).to_have_count(1)
    expect(panel).to_contain_text('0 %')
    expect(panel).to_contain_text('No automatic retry' if language == 'en' else 'Không tự thử lại')
    assert page.evaluate('window.reads.length') == 10
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.screenshot(path=str(folder / f'partial-{language}-{theme}-{width}.png'), full_page=True)
    button.click()
    page.evaluate('data=>window.reads[10].resolve(data)', {
        'available': False, 'sections': partial['sections'][1:]})
    expect(panel.locator('.settings-coverage')).to_contain_text('0/5')
    expect(panel.locator('table')).to_have_count(0)
    assert '0 %' not in panel.inner_text()
    scope = panel.get_by_role('combobox')
    scope.select_option('inverter')
    expect(panel.locator('.settings-coverage')).to_have_count(0)
    button.click()
    expect(scope).to_be_disabled()
    assert page.evaluate('window.reads[11].path').endswith('/configuration-catalogue')
    page.evaluate('data=>window.reads[11].resolve(data)', {'available': True, 'categories': [
        {'number': 1, 'kind': 'general', 'parameter_count': 0, 'state': 'read'},
        {'number': 2, 'kind': 'work_mode', 'parameter_count': 18, 'state': 'read'},
        {'number': 3, 'kind': 'other', 'parameter_count': None, 'state': 'unavailable', 'reason': 'request_rejected'},
    ]})
    expect(scope).to_be_enabled()
    expect(panel.locator('.settings-coverage')).to_contain_text('2/3')
    expect(panel).to_contain_text('values have not been read' if language == 'en' else 'Chưa đọc giá trị các tham số')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.screenshot(path=str(folder / f'catalogue-{language}-{theme}-{width}.png'), full_page=True)
    button.click()
    page.evaluate("window.reads[12].resolve({available:false,categories:[],reason:'remote_identity_unverified'})")
    expect(panel.locator('table')).to_have_count(0)
    expect(panel).to_contain_text('different remote-control identity' if language == 'en' else 'định danh điều khiển khác')
    scope.select_option('battery')
    expect(panel.locator('table')).to_have_count(0)
    scope.select_option('requested')
    button.click()
    expect(scope).to_be_disabled()
    assert page.evaluate('window.reads[13].path').endswith('/configuration-read')
    requested = payload()
    requested['source'] = 'VENDOR_REQUEST'
    for setting in requested['sections'][0]['settings']:
        if setting['state'] == 'cached':
            setting['state'] = 'reported'
    page.evaluate('data=>window.reads[13].resolve(data)', requested)
    expect(panel).to_contain_text('0 %')
    expect(panel).to_contain_text('cannot verify commands' if language == 'en' else 'chưa dùng để xác minh lệnh')
    expect(panel).to_contain_text('Returned value' if language == 'en' else 'Giá trị trả về')
    expect(scope).to_be_enabled()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.screenshot(path=str(folder / f'requested-{language}-{theme}-{width}.png'), full_page=True)
    button.click()
    page.evaluate('data=>window.reads[14].resolve(data)', payload())
    expect(panel.locator('table')).to_have_count(0)
    expect(panel).to_contain_text('could not be read' if language == 'en' else 'Không đọc được cấu hình')


@pytest.mark.parametrize('language,leave', [('en', False), ('vi', True)])
def test_automatic_settings_read_retries_after_budget_window_only_while_mounted(browser_page, language, leave):
    page, origin = browser_page
    page.route('**/settings-retry-fixture', lambda route: route.fulfill(
        content_type='text/html', body='<html><body><main></main></body></html>'))
    page.goto(origin + '/settings-retry-fixture')
    page.clock.install()
    page.evaluate('''async ({language, response}) => {
      const {setLanguage}=await import('/static/i18n.js');
      setLanguage(language);
      const {configurationInspection}=await import('/static/configuration-inspection.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      window.reads=[];
      const ui={e,div,p:(text,cls)=>e('p',text,cls),
        btn:(text,fn,cls)=>{const n=e('button',text,cls);n.onclick=fn;return n;},
        table:()=>e('div'),
        api:async path=>{
          if(path.endsWith('configuration-options')) return {scopes:['battery','requested']};
          window.reads.push(path);
          if(window.reads.length===1) throw Object.assign(new Error('throttled'),{
            code:'local_rate_budget_exhausted',retryAfterSeconds:12});
          return response;
        }};
      document.querySelector('main').append(configurationInspection(
        ui,'fixture','battery',null,{id:'fixture'},{autoRead:true}));
    }''', {'language': language, 'response': payload()})
    panel = page.locator('.configuration-inspection')
    expect(panel.get_by_role('status')).to_contain_text(
        'Waiting for the next read window' if language == 'en' else 'Đang chờ lượt đọc tiếp theo')
    page.clock.run_for(10_000)
    assert page.evaluate('window.reads.length') == 1
    if leave:
        panel.evaluate('node=>node.remove()')
    page.clock.run_for(2_100)
    assert page.evaluate('window.reads') == ['/devices/fixture/configuration-inspection'] * (1 if leave else 2)
    if not leave:
        expect(panel.locator('.settings-result-meta')).to_contain_text('Last saved values')
        panel.get_by_role('combobox').select_option('requested')
        assert page.evaluate('window.reads.length') == 2


def test_real_control_workspace_mounts_shared_read_only_component(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity', 'battery', 'requested', 'inverter'], 'reason': None}))
    page.route('**/api/devices/*/configuration-inspection', lambda route: route.fulfill(json=payload()))
    page.goto(origin + '/#operations/main')
    page.locator('.control-diagnostics > summary').click()
    panel = page.locator('.configuration-inspection')
    panel.get_by_role('button', name='Read settings').click()
    expect(panel).to_contain_text('0 %')
    assert page.request.get(origin + '/api/commands').json() == []
    response = payload()
    response['source'] = 'VENDOR_REQUEST'
    for setting in response['sections'][0]['settings']:
        if setting['state'] == 'cached':
            setting['state'] = 'reported'
    page.route('**/api/devices/*/configuration-read', lambda route: route.fulfill(json=response))
    panel.get_by_role('combobox').select_option('requested')
    expect(panel.locator('table')).to_have_count(0)
    panel.get_by_role('button').click()
    expect(panel).to_contain_text('Returned value')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
def test_battery_port_offers_identity_and_points_to_parent_configuration(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity', 'battery', 'requested', 'inverter'], 'reason': None}))
    page.set_viewport_size({'width': width, 'height': 900})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")

    def fleet(route):
        response = route.fetch()
        body = response.json()
        device = body['devices'][0]
        device['type'] = 'BAT_SYS'
        device['metadata']['configuration_on_parent'] = True
        device['name'] = None
        device['metadata']['reported_inventory_name'] = 'Fixture reported name'
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet', fleet)
    page.goto(origin + '/#operations/main/control')
    page.reload()
    picker = page.get_by_role('combobox', name='Thiết bị điều khiển' if language == 'vi' else 'Control device')
    target = picker.locator('option').filter(has_text='Fixture reported name')
    picker.select_option(target.get_attribute('value'))
    page.locator('.control-diagnostics > summary').click()
    panel = page.locator('.configuration-inspection')
    expect(panel.get_by_role('combobox').locator('option')).to_have_count(1)
    expect(panel.get_by_role('combobox')).to_have_value('identity')
    expect(panel).to_contain_text('Mở biến tần quản lý pin' if language == 'vi' else 'Open the parent inverter')
    expect(page.locator('.control-equipment-copy')).to_contain_text('Fixture reported name')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
def test_soc_limits_keep_read_source_and_linked_bounds_without_unlocking_controls(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity', 'battery', 'requested', 'inverter'], 'reason': None}))
    page.set_viewport_size({'width': width, 'height': 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    data = payload()
    interval = [{'minimum': 0, 'maximum': 100, 'minimum_inclusive': True, 'maximum_inclusive': True}]
    for kind, value, dependency in [('charge_soc_upper', 100, 'none'),
            ('ongrid_soc_lower', 15, 'other_setting'), ('offgrid_soc_lower', 40, 'other_setting')]:
        data['sections'][0]['settings'].append({'kind': kind, 'value': value, 'unit': '%',
            'state': 'cached', 'declared_range': interval, 'range_dependency': dependency})
    page.route('**/api/devices/*/configuration-inspection', lambda route: route.fulfill(json=data))
    page.goto(origin + '/#operations/main/control')
    page.reload()
    page.locator('.control-diagnostics > summary').click()
    panel = page.locator('.configuration-inspection')
    panel.get_by_role('button', name='Đọc thông số' if language == 'vi' else 'Read settings').click()
    expect(panel.locator('.settings-result-meta')).to_contain_text('Bản lưu gần nhất' if language == 'vi' else 'Last saved values')
    expect(panel).to_contain_text('Giới hạn trên của SOC' if language == 'vi' else 'SOC upper limit')
    expect(panel).to_contain_text('15 %')
    expect(panel).to_contain_text('40 %')
    expect(panel).to_contain_text('100 %')
    expect(panel).to_contain_text('Phụ thuộc thiết lập khác' if language == 'vi' else 'Depends on another setting')
    expect(panel.locator('.settings-value-coverage')).to_contain_text('5/5')
    expect(panel.locator('.settings-range-dependency')).not_to_be_visible()
    panel.locator('.settings-reading-help > summary').click()
    expect(panel.locator('.settings-range-dependency')).to_contain_text(
        'chưa đủ để xác nhận giá trị có thể ghi' if language == 'vi' else 'does not establish a writable value')
    expect(panel.locator('input, [role="switch"], [role="spinbutton"]')).to_have_count(0)
    assert panel.get_by_role('button').count() == 1
    assert 'ongrid_soc_lower' not in panel.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []


def test_device_information_scope_does_not_promote_control_or_keep_old_values(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity', 'battery', 'requested', 'inverter'], 'reason': None}))
    response = {'available': True, 'source': 'VENDOR_REPORTED', 'control_eligible': False,
        'information_read': True, 'firmware_read': True, 'reported_model': 'GW100K-ET',
        'firmware': [{'number': 1, 'version': 'V1.2.3'}, {'number': 2, 'version': None}]}
    page.route('**/api/devices/*/information-inspection', lambda route: route.fulfill(json=response))
    page.goto(origin + '/#operations/main')
    page.locator('.control-diagnostics > summary').click()
    panel = page.locator('.configuration-inspection')
    panel.get_by_role('combobox').select_option('identity')
    panel.get_by_role('button').click()
    expect(panel).to_contain_text('GW100K-ET')
    expect(panel).to_contain_text('V1.2.3')
    expect(panel).to_contain_text('not a commissioned compatibility profile')
    expect(panel).to_contain_text('Component version 2')
    panel.get_by_role('combobox').select_option('battery')
    expect(panel.locator('table')).to_have_count(0)
    panel.get_by_role('combobox').select_option('identity')
    response.update(available=False, information_read=False, firmware_read=False, reported_model=None,
        firmware=[], information_reason='rate_limited', firmware_reason='not_attempted')
    panel.get_by_role('button').click()
    expect(panel).to_contain_text('rate limit')
    expect(panel).not_to_contain_text('GW100K-ET')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('requested', [False, True])
def test_invalid_observation_never_displays_value_or_private_unit(browser_page, requested):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['identity', 'battery', 'requested', 'inverter'], 'reason': None}))
    response = payload()
    if requested:
        response['source'] = 'VENDOR_REQUEST'
        for row in response['sections'][0]['settings']:
            if row['state'] == 'cached':
                row['state'] = 'reported'
    route = 'configuration-read' if requested else 'configuration-inspection'
    page.route('**/api/devices/*/' + route, lambda intercepted: intercepted.fulfill(json=response))
    page.goto(origin + '/#operations/main')
    page.locator('.control-diagnostics > summary').click()
    panel = page.locator('.configuration-inspection')
    if requested:
        panel.get_by_role('combobox').select_option('requested')
    button = panel.get_by_role('button')
    button.click()
    expect(panel.locator('.settings-value-coverage')).to_contain_text('2/2')
    row = response['sections'][0]['settings'][2]
    state = 'reported' if requested else 'cached'
    for changes in [
        {'state': 'unavailable', 'value': 987654},
        {'state': 'ambiguous', 'value': 987654},
        {'state': state, 'value': 0, 'unit': 'PRIVATE_CANARY'},
        {'state': state, 'value': None, 'unit': None},
        {'state': 'action', 'value': None, 'unit': None},
    ]:
        row.update(changes)
        button.click()
        expect(panel).to_contain_text('Settings could not be read')
        expect(panel.locator('table')).to_have_count(0)
        expect(panel.locator('.settings-value-coverage')).to_have_count(0)
        assert 'PRIVATE_CANARY' not in panel.inner_text() and '987654' not in panel.inner_text()
    row.update(state='unavailable', value=None, unit=None)
    button.click()
    expect(panel.locator('.settings-value-coverage')).to_contain_text('1/2')
    expect(panel).to_contain_text('No readable value')
    assert page.request.get(origin + '/api/commands').json() == []


def test_cloud_reads_follow_the_selected_group_and_preserve_zero(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/devices/*/configuration-options', lambda route: route.fulfill(
        json={'scopes': ['cloud-system', 'cloud-battery', 'cloud-tou', 'requested-device'], 'reason': None}))
    requests = []

    def read_group(route):
        group = route.request.url.rsplit('=', 1)[-1]
        requests.append(group)
        values = {'timeUseSettingItems': [{'time': '05:30', 'power': 0, 'enableGridCharge': False}]} if group == 'tou' else {
            'maxChargeCurrent': 0, 'apiKey': '[REDACTED]'}
        route.fulfill(json={'values': values, 'freshness_verified': False})

    page.route('**/api/devices/*/configuration?group=*', read_group)
    page.goto(origin + '/#devices/main/native_config')
    panel = page.locator('.configuration-inspection')
    select = panel.get_by_role('combobox')
    expect(select).to_have_value('cloud-system')
    expect(select.locator('option')).to_have_count(4)
    expect(panel).to_contain_text("Maximum charge current")
    assert requests == ["system"]
    select.select_option('cloud-battery')
    expect(panel).to_contain_text('Maximum charge current')
    expect(panel.get_by_role('cell', name='0', exact=True)).to_be_visible()
    expect(panel).not_to_contain_text('apiKey')
    assert requests == ['system', 'battery']
    select.select_option('cloud-tou')
    expect(panel.get_by_role('heading', name='Time slots')).to_be_visible()
    expect(panel.get_by_role('cell', name='05:30', exact=True)).to_be_visible()
    expect(panel.get_by_role('cell', name='No', exact=True)).to_be_visible()
    assert requests == ['system', 'battery', 'tou']
    select.select_option('requested-device')
    expect(panel.locator('.settings-result-meta')).to_have_count(0)
    assert requests == ['system', 'battery', 'tou']
    panel.get_by_role('button', name='Read settings').click()
    expect(panel.locator('.settings-result-meta')).to_contain_text('Requested read')
    expect(panel.get_by_role('cell', name='0', exact=True)).to_be_visible()
    assert requests == ['system', 'battery', 'tou', 'device']
    assert page.request.get(origin + '/api/commands').json() == []
