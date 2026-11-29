"""Optional metadata lookup, isolated UI only; never a real vendor session."""

import pytest
from playwright.sync_api import expect

MOUNT = '''async ({result,language,width}) => {
  const {warrantyInspection}=await import('/static/warranty-inspection.js');
  const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
  const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
  const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
  window.warrantyCalls=[];window.warrantyResult=result;
  const ui={e,div,btn:(text,click,cls)=>{const n=e('button',text,cls);n.onclick=click;return n;},
    api:async(path,body)=>{window.warrantyCalls.push({path,body});
      if(window.warrantyPending)await window.warrantyPending;
      if(window.warrantyReject)throw new Error('PRIVATE_CANARY');return window.warrantyResult;}};
  document.body.replaceChildren(warrantyInspection(ui,'fixture-device'));
  document.body.className='';document.documentElement.dataset.theme=width===390?'dark':'light';
}'''


def receipt(**changes):
    return {'device_id': 'fixture-device', 'source': 'VENDOR_REPORTED', 'control_eligible': False,
            'source_timestamp': None, 'available': True, 'warranty_read': True,
            'received_at': '2026-10-28T00:00:00Z',
            'periods': [{'number': 1, 'kind': 'unknown', 'expires_on': '2032-02-08'}], **changes}


def isolated_page(page, origin):
    # Do not tear down the real workspace DOM while its async login boot is
    # active. This component-only harness imports the same shipped modules/CSS.
    page.route('**/warranty-fixture', lambda route: route.fulfill(content_type='text/html', body='''
      <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
      <link rel="stylesheet" href="/static/app.css"></head><body></body></html>'''))
    page.goto(origin + '/warranty-fixture')


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
def test_explicit_lookup_calendar_date_and_unknown_periods(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    isolated_page(page, origin)
    page.evaluate(MOUNT, {'result': receipt(), 'language': language, 'width': width})
    root = page.locator('.equipment-warranty')
    button = root.get_by_role('button')
    assert page.evaluate('warrantyCalls') == []
    expect(root.locator('[role=status]')).to_be_empty()
    button.click()
    expect(root).to_contain_text('08/02/2032')
    expect(root).to_contain_text('Warranty period 1' if language == 'en' else 'Kỳ bảo hành 1')
    expect(root).not_to_contain_text('Standard')
    assert page.evaluate('warrantyCalls') == [{'path': '/devices/fixture-device/warranty-inspection', 'body': {}}]
    page.evaluate('warrantyResult.periods=[{number:2,kind:"unknown",expires_on:null}]')
    button.click()
    expect(root).not_to_contain_text('2032')
    expect(root).to_contain_text('End date unavailable' if language == 'en' else 'Chưa có ngày kết thúc')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    # Busy guard forbids duplicate requests; detaching the owner ignores late replies.
    page.evaluate('()=>{window.warrantyPending=new Promise(resolve=>window.finishWarranty=resolve)}')
    button.click()
    expect(button).to_be_disabled()
    assert len(page.evaluate('warrantyCalls')) == 3
    page.evaluate('document.querySelector(".equipment-warranty").remove();finishWarranty()')
    expect(root).to_have_count(0)


@pytest.mark.parametrize('bad', [
    {'device_id': 'another'}, {'control_eligible': True}, {'source': 'ENGINE'},
    {'source_timestamp': '2026-10-28T00:00:00Z'}, {'available': False},
    {'periods': [{'number': 1, 'kind': 'standard', 'expires_on': '2032-02-08'}]},
    {'periods': [{'number': 1, 'kind': 'unknown', 'expires_on': '2032-02-31'}]},
    {'periods': [{'number': 1, 'kind': 'unknown', 'expires_on': 'PRIVATE_CANARY'}]},
    {'periods': [{'number': 1, 'kind': 'unknown', 'expires_on': 1960000000}]},
    {'periods': [{'number': 1, 'kind': 'unknown', 'expires_on': '2032-02-08'}] * 2},
])
def test_invalid_or_wrong_target_receipt_never_shows_expiry(browser_page, bad):
    page, origin = browser_page
    isolated_page(page, origin)
    page.evaluate(MOUNT, {'result': receipt(**bad), 'language': 'en', 'width': 1440})
    root = page.locator('.equipment-warranty')
    root.get_by_role('button').click()
    expect(root).to_contain_text('Warranty lookup failed')
    expect(root).not_to_contain_text('2032')
    expect(root).not_to_contain_text('PRIVATE_CANARY')


@pytest.mark.parametrize('case', ['unsupported', 'empty', 'denied', 'error'])
def test_unavailable_lookup_clears_old_data_without_saying_no_coverage(browser_page, case):
    page, origin = browser_page
    isolated_page(page, origin)
    page.evaluate(MOUNT, {'result': receipt(), 'language': 'en', 'width': 1440})
    root = page.locator('.equipment-warranty')
    root.get_by_role('button').click()
    expect(root).to_contain_text('2032')
    result = {'unsupported': {'device_id': 'fixture-device', 'available': False,
                             'reason': 'adapter_feature_not_implemented', 'periods': []},
              'empty': receipt(periods=[]),
              'denied': receipt(available=False, warranty_read=False, reason='request_rejected', periods=[]),
              'error': receipt()}[case]
    page.evaluate('result=>{window.warrantyResult=result}', result)
    if case == 'error':
        page.evaluate('window.warrantyReject=true')
    root.get_by_role('button').click()
    expected = {'unsupported': 'not available for this connection', 'empty': 'no warranty periods',
                'denied': 'information is unavailable', 'error': 'lookup failed'}[case]
    expect(root).to_contain_text(expected)
    expect(root).not_to_contain_text('2032')
    expect(root).not_to_contain_text('PRIVATE_CANARY')
    expect(root).not_to_contain_text('Expired')


def test_reported_firmware_requires_valid_context_and_preserves_component_identity(browser_page):
    page, origin = browser_page
    isolated_page(page, origin)
    result = page.evaluate('''async()=>{
      const {reportedFirmware}=await import('/static/reported-identity.js');
      const valid={source:'VENDOR_REPORTED',control_eligible:false,firmware_read:true,
        firmware:[{number:2,version:'010101'},{number:1,version:null}]};
      const bad=[{source:'ENGINE'},{control_eligible:true},{firmware_read:'true'},
        {firmware:[{number:1,version:'Bearer PRIVATE_CANARY1'}]},
        {firmware:[{number:1,version:'V1'}, {number:1,version:'V2'}]},
        {firmware:[{number:33,version:'V1'}]}, {firmware:[{number:1,version:{raw:'PRIVATE_CANARY'}}]}];
      const before=JSON.stringify(valid);
      return {valid:reportedFirmware(valid),bad:bad.map(change=>reportedFirmware({...valid,...change})),
        unchanged:before===JSON.stringify(valid)};
    }''')
    assert result['valid'] == [{'number': 2, 'version': '010101'}, {'number': 1, 'version': None}]
    assert all(value == [] for value in result['bad']) and result['unchanged']


def test_reported_device_version_is_separate_from_component_versions_and_engine_identity(browser_page):
    page, origin = browser_page
    isolated_page(page, origin)
    result = page.evaluate('''async()=>{
      const {reportedDeviceVersion,reportedFirmware}=await import('/static/reported-identity.js');
      const valid={source:'VENDOR_REPORTED',control_eligible:false,information_read:true,
        reported_device_version:'010101',firmware_read:true,firmware:[{number:1,version:'03.310'}]};
      const bad=[{source:'ENGINE'},{control_eligible:true},{information_read:false},
        {reported_device_version:true},{reported_device_version:'Bearer PRIVATE_CANARY1'},
        {reported_device_version:'010101\\n'},{reported_device_version:'MODEL'},
        {reported_device_version:{data:'PRIVATE_CANARY'}}];
      return {version:reportedDeviceVersion(valid),components:reportedFirmware(valid),
        bad:bad.map(change=>reportedDeviceVersion({...valid,...change})),identityUnchanged:!valid.identity};
    }''')
    assert result['version'] == '010101'
    assert result['components'] == [{'number': 1, 'version': '03.310'}]
    assert result['bad'] == [''] * 8 and result['identityUnchanged']
