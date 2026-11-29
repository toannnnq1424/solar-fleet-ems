"""Synthetic catalogue disclosure contracts; no private browser or vendor calls."""

import copy

import pytest
from playwright.sync_api import expect


def mount(page, origin, *, language='en', theme='light'):
    page.route('**/catalogue-entries-fixture', lambda route: route.fulfill(
        content_type='text/html', body='''
        <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
        <link rel="stylesheet" href="/static/app.css"></head>
        <body><main class="card"></main></body></html>'''))
    page.goto(origin + '/catalogue-entries-fixture')
    page.evaluate('''async ({language,theme}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.dataset.theme=theme;
      const {configurationInspection}=await import('/static/configuration-inspection.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      window.catalogueReads=[];
      const ui={e,div,p:(text,cls)=>e('p',text,cls),
        btn:(text,fn,cls)=>{const n=e('button',text,cls);n.onclick=fn;return n;},
        table:()=>{throw new Error('Catalogue entries must use group cards');},
        api:(path,body)=>new Promise((resolve,reject)=>window.catalogueReads.push({path,body,resolve,reject}))};
      document.querySelector('main').append(configurationInspection(ui,'fixture/device','inverter'));
    }''', {'language': language, 'theme': theme})
    return page.locator('.configuration-inspection')


def payload():
    return {'available': True, 'source': 'VENDOR_CATALOGUE', 'source_timestamp': None,
        'control_eligible': False, 'categories': [
            {'number': 1, 'kind': 'general', 'state': 'read', 'parameter_count': 3, 'entries': [
                {'number': 1, 'kind': 'charge_start', 'state': 'listed'},
                {'number': 2, 'kind': 'charge_end_soc', 'state': 'listed'},
                {'number': 3, 'kind': 'other', 'state': 'listed'}]},
            {'number': 2, 'kind': 'work_mode', 'state': 'read', 'parameter_count': 0, 'entries': []},
            {'number': 3, 'kind': 'other', 'state': 'unavailable', 'parameter_count': None,
             'reason': 'not_attempted', 'entries': None},
        ]}


@pytest.mark.parametrize('width,language,theme', [
    (1440, 'en', 'light'), (390, 'vi', 'dark'),
])
def test_group_cards_disclose_localized_functions_without_any_setter(browser_page, width, language, theme):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    requests = []
    page.on('request', lambda request: requests.append(request.url))
    panel = mount(page, origin, language=language, theme=theme)
    button = panel.get_by_role('button')
    button.click()
    expect(button).to_be_disabled()
    expect(panel.get_by_role('combobox')).to_be_disabled()
    assert page.evaluate('window.catalogueReads.length') == 1
    assert page.evaluate('window.catalogueReads[0].path') == '/devices/fixture%2Fdevice/configuration-catalogue'
    assert page.evaluate('window.catalogueReads[0].body') == {}
    result = payload()
    # Defense in depth: unprojected fields must never be rendered even if an old
    # or intercepted response includes native metadata alongside a known kind.
    result['categories'][0]['entries'][0].update(
        functionKey='PRIVATE_CANARY', address='881122', alias='<img src=x onerror=alert(1)>',
        range='PRIVATE_CANARY', value='PRIVATE_CANARY')
    page.evaluate('data=>window.catalogueReads[0].resolve(data)', result)
    expect(button).to_be_enabled()
    groups = panel.locator('.configuration-catalogue-group')
    expect(groups).to_have_count(3)
    assert all('card' in group.get_attribute('class').split() for group in groups.all())
    expect(groups.nth(0).get_by_role('heading')).to_have_text(
        'General functions · 1' if language == 'en' else 'Chức năng chung · 1')
    expect(groups.nth(1).get_by_role('heading')).to_have_text(
        'Work modes · 2' if language == 'en' else 'Chế độ làm việc · 2')
    expect(groups.nth(2)).to_contain_text('No automatic retry' if language == 'en' else 'Không tự thử lại')
    details = groups.nth(0).locator('.configuration-catalogue-functions')
    assert details.get_attribute('open') is None
    known = details.locator('li')
    expect(known).to_have_count(2)
    expect(known.first).not_to_be_visible()
    summary = details.locator('summary')
    summary.focus()
    summary.press('Enter')
    expect(details).to_have_attribute('open', '')
    expect(known.nth(0)).to_have_text(
        '1. Start immediate charging' if language == 'en' else '1. Bắt đầu sạc ngay')
    expect(known.nth(1)).to_have_text(
        '2. End-of-charge SOC' if language == 'en' else '2. SOC kết thúc sạc')
    expect(details.locator('.configuration-catalogue-unmapped')).to_have_text(
        'Other functions without verified mapping: 1.' if language == 'en' else
        '1 chức năng khác chưa có ánh xạ được xác minh.')
    expect(details).to_contain_text('no values read or commands sent' if language == 'en' else
        'chưa đọc giá trị hoặc gửi lệnh')
    assert page.evaluate('window.catalogueReads.length') == 1
    summary.press('Enter')
    assert details.get_attribute('open') is None
    assert page.evaluate('window.catalogueReads.length') == 1
    empty = groups.nth(1).locator('.configuration-catalogue-functions')
    empty.locator('summary').click()
    expect(empty).to_contain_text('empty function list' if language == 'en' else 'danh sách chức năng rỗng')
    expect(groups.nth(2).locator('.configuration-catalogue-functions')).to_have_count(0)
    expect(panel.locator('input, [role="switch"], [role="spinbutton"], table, img')).to_have_count(0)
    expect(panel.get_by_role('button')).to_have_count(1)
    assert not any(token in panel.text_content() for token in (
        'PRIVATE_CANARY', '881122', 'charge_start', 'charge_end_soc', '<img'))
    assert not any('setDevice' in url or '/commands' in url or '/configuration-read' in url for url in requests)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    # A failed explicit reread clears every old function and never leaks errors.
    button.click()
    expect(groups).to_have_count(0)
    page.evaluate("window.catalogueReads[1].reject(new Error('PRIVATE_CANARY'))")
    expect(button).to_be_enabled()
    expect(panel).to_contain_text('could not be read' if language == 'en' else 'Không đọc được cấu hình')
    assert 'PRIVATE_CANARY' not in panel.text_content()


def test_legacy_missing_null_and_explicit_empty_lists_stay_distinct(browser_page):
    page, origin = browser_page
    panel = mount(page, origin)
    legacy = {'available': True, 'categories': [
        {'number': 1, 'kind': 'general', 'state': 'read', 'parameter_count': 7},
        {'number': 2, 'kind': 'work_mode', 'state': 'read', 'parameter_count': 0, 'entries': None},
        {'number': 3, 'kind': 'other', 'state': 'read', 'parameter_count': 0, 'entries': []},
    ]}
    panel.get_by_role('button').click()
    page.evaluate('data=>window.catalogueReads[0].resolve(data)', legacy)
    groups = panel.locator('.configuration-catalogue-group')
    expect(groups).to_have_count(3)
    for index in (0, 1):
        details = groups.nth(index).locator('.configuration-catalogue-functions')
        details.locator('summary').click()
        expect(details).to_contain_text('counts only; function details were not returned')
        expect(details.locator('li')).to_have_count(0)
    details = groups.nth(2).locator('.configuration-catalogue-functions')
    details.locator('summary').click()
    expect(details).to_contain_text('empty function list')
    expect(details).not_to_contain_text('counts only')
    expect(groups.nth(0)).to_contain_text('Parameter entries: 7')
    assert page.evaluate('window.catalogueReads.length') == 1


def test_unknown_only_group_reports_count_without_inventing_names(browser_page):
    page, origin = browser_page
    panel = mount(page, origin)
    result = payload()
    result['categories'] = [{'number': 1, 'kind': 'other', 'state': 'read', 'parameter_count': 2,
        'entries': [{'number': n, 'kind': 'other', 'state': 'listed', 'alias': 'PRIVATE_CANARY',
                     'functionKey': 'Wake battery', 'address': '887766'} for n in (1, 2)]}]
    panel.get_by_role('button').click()
    page.evaluate('data=>window.catalogueReads[0].resolve(data)', result)
    details = panel.locator('.configuration-catalogue-functions')
    assert details.get_attribute('open') is None
    details.locator('summary').click()
    expect(details.locator('li')).to_have_count(0)
    expect(details.locator('.configuration-catalogue-unmapped')).to_have_text(
        'Other functions without verified mapping: 2.')
    assert not any(token in panel.text_content() for token in ('PRIVATE_CANARY', 'Wake battery', '887766'))
    expect(panel.get_by_role('button')).to_have_count(1)
    assert page.evaluate('window.catalogueReads.length') == 1


@pytest.mark.parametrize('mutation', [
    'count', 'duplicate', 'state', 'kind', 'ordinal', 'limit', 'unavailable', 'authority',
])
def test_inconsistent_entries_clear_all_cards_without_exposing_native_data(browser_page, mutation):
    page, origin = browser_page
    panel = mount(page, origin)
    button = panel.get_by_role('button')
    button.click()
    page.evaluate('data=>window.catalogueReads[0].resolve(data)', payload())
    expect(panel.locator('.configuration-catalogue-group')).to_have_count(3)
    result = copy.deepcopy(payload())
    category = result['categories'][0]
    if mutation == 'count':
        category['parameter_count'] = 1
    if mutation == 'duplicate':
        category['entries'][1]['number'] = 1
    if mutation == 'state':
        category['entries'][0]['state'] = 'applied'
    if mutation == 'kind':
        category['entries'][0]['kind'] = 'PRIVATE_CANARY'
    if mutation == 'ordinal':
        category['entries'][0]['number'] = True
    if mutation == 'limit':
        category['parameter_count'] = 201
        category['entries'] = [{'number': n, 'kind': 'other', 'state': 'listed'} for n in range(1, 202)]
    if mutation == 'unavailable':
        result['categories'][2]['entries'] = []
    if mutation == 'authority':
        result['control_eligible'] = True
    button.click()
    page.evaluate('data=>window.catalogueReads[1].resolve(data)', result)
    expect(button).to_be_enabled()
    expect(panel).to_contain_text('Settings could not be read')
    expect(panel.locator('.configuration-catalogue-group, .settings-coverage')).to_have_count(0)
    assert 'PRIVATE_CANARY' not in panel.text_content()
    assert page.evaluate('window.catalogueReads.length') == 2


@pytest.mark.parametrize('outcome', ['resolved', 'rejected'])
@pytest.mark.parametrize('change', ['scope', 'detach'])
def test_late_catalogue_reply_cannot_repopulate_a_changed_scope(browser_page, outcome, change):
    page, origin = browser_page
    panel = mount(page, origin)
    button = panel.get_by_role('button')
    button.click()
    # Ordinary selection is disabled while pending. Simulate a route/scope
    # owner invalidating the selection before the earlier read finishes.
    if change == 'scope':
        panel.get_by_role('combobox').evaluate("node=>{node.value='battery';node.dispatchEvent(new Event('change'));}")
    else:
        panel.evaluate('node=>{window.detachedCatalogue=node;node.remove()}')
    if outcome == 'resolved':
        page.evaluate('data=>window.catalogueReads[0].resolve(data)', payload())
    else:
        page.evaluate("window.catalogueReads[0].reject(new Error('PRIVATE_CANARY'))")
    if change == 'detach':
        assert page.evaluate('detachedCatalogue.querySelectorAll(".configuration-catalogue-group").length') == 0
        assert 'PRIVATE_CANARY' not in page.evaluate('detachedCatalogue.textContent')
        return
    expect(button).to_be_enabled()
    expect(panel.locator('.configuration-catalogue-group, .settings-result-meta, .settings-reading-help')).to_have_count(0)
    expect(panel).not_to_contain_text('Settings could not be read')
    assert 'PRIVATE_CANARY' not in panel.text_content()
    assert page.evaluate('window.catalogueReads.length') == 1
