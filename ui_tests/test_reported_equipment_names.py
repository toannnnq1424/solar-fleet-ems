"""Reported aliases label existing targets; isolated fixtures, never vendor requests."""

from urllib.parse import unquote, urlsplit

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['en', 'vi'])
def test_shared_catalog_name_precedence_natural_order_search_and_identity(browser_page, language):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate('''async language => {
      const {equipmentCatalog}=await import('/static/equipment-labels.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      const info=name=>({source:'VENDOR_REPORTED',control_eligible:false,
        information_read:true,reported_name:name,reported_model:'MODEL100-TEST'});
      const d=(id,serial,name,reported)=>({id,site_id:'plant',type:'INVERTER',
        vendor_id:serial,name,reported_information:reported,identity:{model:null}});
      const devices=[d('serial-first','SN2','SN2',info('Array 10')),
        d('native-first','SN10',null,info('Array 2')),
        d('same-name','SN20','INVERTER',info('Array 2')),
        d('operator','SN1','Mái xưởng Đông',info('Array 1')),
        d('fallback','SN4','INVERTER',null),
        d('operator-ordinal','SN5','Inverter 1',info('Reported roof')),
        d('bad-raw-name','SN6',{unexpected:'PRIVATE_CANARY'},info('Roof West'))];
      const before=JSON.stringify(devices);
      const sites=[{id:'plant',name:'Synthetic plant'}];
      const project=rows=>rows.map(row=>({id:row.device.id,title:row.title,
        serial:row.serial,label:row.label,generated:row.generated}));
      const catalog=equipmentCatalog(devices,sites);
      return {rows:project(catalog),reverse:project(equipmentCatalog([...devices].reverse(),sites)),
        nativeSearch:catalog.filter(row=>row.search.includes('array 1')).map(row=>row.device.id),
        serialSearch:catalog.filter(row=>row.search.includes('sn10')).map(row=>row.device.id),
        unchanged:before===JSON.stringify(devices)};
    }''', language)
    assert result['unchanged'] and result['rows'] == result['reverse']
    rows = {row['id']: row for row in result['rows']}
    assert rows['operator']['title'] == 'Mái xưởng Đông'
    assert rows['operator-ordinal']['title'] == 'Inverter 1'  # Preserve operator-supplied ordinals too.
    assert rows['native-first']['label'] == 'Array 2 · SN10'
    assert rows['serial-first']['label'] == 'Array 10 · SN2'
    assert rows['same-name']['label'] == 'Array 2 · SN20'  # An alias is not an identity key.
    assert rows['bad-raw-name']['title'] == 'Roof West'
    assert rows['fallback']['title'] == ('Inverter 2' if language == 'en' else 'Biến tần 1')
    assert rows['fallback']['generated'] and not rows['native-first']['generated']
    order = [row['id'] for row in result['rows']]
    assert order.index('native-first') < order.index('same-name') < order.index('serial-first')
    assert 'operator' in result['nativeSearch']  # Search includes the reported alias beneath an operator name.
    assert result['serialSearch'] == ['native-first']
    assert 'PRIVATE_CANARY' not in str(result)


def test_reported_name_requires_same_provenance_and_read_context_as_model(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate('''async () => {
      const {reportedName,reportedModel,reportedIdentity}=await import('/static/reported-identity.js');
      const {equipmentCatalog}=await import('/static/equipment-labels.js');
      const valid={source:'VENDOR_REPORTED',control_eligible:false,information_read:true,
        reported_name:'Roof East',reported_model:'MODEL100-TEST',received_at:'2026-10-24T00:00:00Z'};
      const badContext=[null,{}, {...valid,source:'SIMULATOR'}, {...valid,control_eligible:true},
        {...valid,control_eligible:null}, {...valid,information_read:false},
        {...valid,information_read:'true'}];
      const badValues=['https://PRIVATE_CANARY.example/path','operator@example.invalid',
        'www.example.invalid','example.invalid','屋顶.example','Bearer PRIVATE_CANARY',
        'Basic PRIVATE_CANARY','token123','password=PRIVATE_CANARY','<b>PRIVATE_CANARY</b>',
        ' Roof East','Roof East ','Roof\\nEast','Roof\\u202eEast','A'.repeat(81),
        {name:'PRIVATE_CANARY'},['PRIVATE_CANARY'],true,1];
      const ui={p:(text,cls)=>{const el=document.createElement('p');el.textContent=text;el.className=cls||'';return el;},
        div:cls=>{const el=document.createElement('div');el.className=cls;return el;},
        e:(tag,text='',cls='')=>{const el=document.createElement(tag);el.textContent=text;el.className=cls;return el;}};
      const view=reportedIdentity(ui,valid);
      const before=view.root.textContent;
      view.update({...valid,information_read:false,reported_model:null});
      const cleared=view.root.querySelector('.reported-identity-name')===null;
      const unsafe=[...badContext,...badValues.map(reported_name=>({...valid,reported_name}))];
      const catalog=equipmentCatalog(unsafe.map((reported_information,i)=>({id:String(i),
        type:'INVERTER',vendor_id:'SN'+i,reported_information})),[]);
      return {valid:reportedName(valid),model:reportedModel(valid),before,cleared,
        invalid:unsafe.map(reportedName),titles:catalog.map(row=>row.title),
        allGenerated:catalog.every(row=>row.generated),
        contexts:badContext.map(info=>[reportedName(info),reportedModel(info)])};
    }''')
    assert result['valid'] == 'Roof East' and result['model'] == 'MODEL100-TEST'
    assert 'Roof East' in result['before'] and result['cleared']
    assert all(value == '' for value in result['invalid'])
    assert all(pair == ['', ''] for pair in result['contexts'])
    assert 'PRIVATE_CANARY' not in str(result)
    assert result['allGenerated']


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
def test_control_selector_vendor_alias_keeps_exact_serial_and_target_id(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    devices = {}
    selected = []
    posts = []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        base = body['devices'][0]
        body['devices'] = []
        for key, serial, name in [('target-serial-first', 'SN2', 'Native 2'),
                                  ('target-native-first', 'SN10', 'Native 1')]:
            reported = {'source': 'VENDOR_REPORTED', 'control_eligible': False,
                'information_read': True, 'firmware_read': True, 'firmware': [],
                'reported_name': name, 'received_at': '2026-10-24T00:00:00Z'}
            device = {**base, 'id': key, 'type': 'INVERTER', 'vendor_id': serial,
                'name': serial, 'model': None, 'reported_information': reported,
                'identity': {**(base.get('identity') or {}), 'model': None}}
            devices[key] = device
            body['devices'].append(device)
        route.fulfill(response=response, json=body)

    def control(route):
        key = unquote(urlsplit(route.request.url).path.rsplit('/', 1)[-1])
        if key not in devices:
            route.continue_()  # Initial mounted fixture may still use its previous fleet before reload.
            return
        device = devices[key]
        selected.append(key)
        route.fulfill(json={'device': {'brand': 'Fixture vendor', 'status': 'UNKNOWN',
            'serial_number': device['vendor_id'], 'reported_information': device['reported_information']},
            'control_implementation': 'partial', 'telemetry': {},
            'intent_capabilities': [{'intent': 'SET_EXPORT_LIMIT', 'state': 'UNVERIFIED',
                                     'semantic_match': 'unknown'}]})

    page.route('**/api/fleet', fleet)
    page.route('**/api/control/device-state/*', control)
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#operations/main/control')
    page.reload()
    picker = page.get_by_label('Control device' if language == 'en' else 'Thiết bị điều khiển', exact=True)
    expect(picker.locator('option')).to_have_count(2)
    options = picker.locator('option')
    expect(options.nth(0)).to_contain_text('Native 1 · SN10')
    expect(options.nth(0)).to_have_attribute('value', 'target-native-first')
    expect(options.nth(1)).to_contain_text('Native 2 · SN2')
    expect(options.nth(1)).to_have_attribute('value', 'target-serial-first')
    expect(page.locator('.control-identity')).to_contain_text('SN10')
    expect(page.locator('.control-equipment-copy h2')).to_have_text('Native 1')
    picker.select_option('target-serial-first')
    expect(page.locator('.control-identity')).to_contain_text('SN2')
    expect(page.locator('.control-equipment-copy h2')).to_have_text('Native 2')
    assert selected[-1] == 'target-serial-first'
    select_control_function(page, 'SET_EXPORT_LIMIT')
    expect(page.get_by_role('button', name='Preview change' if language == 'en' else 'Xem trước thay đổi', exact=True)).to_have_count(0)
    assert not [url for url in posts if '/information-inspection' in url or '/commands' in url]
    assert page.request.get(origin + '/api/commands').json() == []
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
