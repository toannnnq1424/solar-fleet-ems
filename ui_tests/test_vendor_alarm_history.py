"""Isolated native alarm page UI; no customer session or vendor request."""

import csv
import re
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


def mount(page, origin, language='en', plant_fixture=False, transition_fixture=False):
    page.route('**/vendor-alarm-fixture', lambda route: route.fulfill(content_type='text/html', body='''
      <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
      <link rel="stylesheet" href="/static/app.css"></head><body><main class="card"></main></body></html>'''))
    page.goto(origin + '/vendor-alarm-fixture')
    page.evaluate('''async ({language,plantFixture,transitionFixture})=>{
      const {vendorAlarmHistory}=await import('/static/vendor-alarm-history.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children.filter(Boolean));return n;};
      const input=type=>{const n=e('input');n.type=type;return n;};
      const select=(choices,value)=>{const n=e('select');for(const [key,label]of choices){const option=e('option',label);option.value=key;n.append(option);}n.value=value;return n;};
      const field=(label,n)=>{const root=e('label','','field');root.append(e('span',label),n);return root;};
      window.alarmCalls=[];
      const state={site:'',me:{user:{id:'fixture-user'}},fleet:{sites:[{id:'site',name:'Fixture plant'}],
        devices:['first','second'].map(id=>({id,site_id:'site',integration_id:'connection',vendor_id:'SN-'+id,type:'INVERTER',name:id}))}};
      if (transitionFixture) {
        state.providers = [{id:'SVE', alarm_history_mode:'transitions', native_current_alarms:true}];
        state.fleet.devices[1].identity = {vendor:'SVE'};
      }
      if(plantFixture) {
        state.fleet.sites.push({id:'other',name:'Other plant'});
        for(const id of ['third','fourth','fifth','sixth','foreign']){
          state.fleet.devices.push({id,site_id:id==='foreign'?'other':'site',integration_id:'connection',
            vendor_id:'SN-'+id,type:'INVERTER',name:id});
        }
      }
      window.alarmState=state;
      const ui={state,e,div,p:(text,cls)=>e('p',text,cls),input,select,field,
        btn:(text,handler,cls)=>{const n=e('button',text,cls);n.onclick=handler;return n;},
        table:(headings,rows)=>{const t=e('table');for(const [i,row]of [headings,...rows].entries()){
          const tr=e('tr');for(const value of row){const cell=e(i?'td':'th');if(typeof value==='string')cell.textContent=value;else cell.append(value);tr.append(cell);}t.append(tr);}return div('table-wrap',t);},
        api:(path,body)=>new Promise((resolve,reject)=>alarmCalls.push({path,body,resolve,reject}))};
      document.querySelector('main').append(vendorAlarmHistory(ui));
    }''', {'language': language, 'plantFixture': plant_fixture, 'transitionFixture': transition_fixture})
    return page.locator('.vendor-alarm-history')


def choose(page, root):
    root.get_by_role('button', name=re.compile(r'^(By equipment|Theo thiết bị)$')).click()
    root.locator('.vendor-alarm-scope select').first.select_option('first')
    choose_dates(root)


def choose_dates(root):
    advanced = root.locator('.vendor-alarm-advanced')
    if not advanced.evaluate('node => node.open'):
        advanced.locator('summary').click()
    root.locator('input[type=date]').nth(0).fill('2026-10-01')
    root.locator('input[type=date]').nth(1).fill('2026-10-28')
    root.locator('input[type=date]').nth(1).blur()


def test_transition_log_does_not_send_previously_selected_recovery_filter(browser_page):
    page, origin = browser_page
    root = mount(page, origin, transition_fixture=True)
    choose(page, root)
    basis = root.get_by_label('Date basis', exact=True)
    basis.select_option('recovery')
    equipment = root.get_by_label('Equipment for vendor alarms', exact=True)
    equipment.select_option('second')
    root.get_by_role('button', name='History', exact=True).click()
    expect(basis).to_be_hidden()
    expect(root.get_by_text('Log dates refer to when each event occurred.', exact=True)).to_be_visible()
    root.get_by_role('button', name='Read alarms', exact=True).click()
    assert page.evaluate('alarmCalls[0].body') == {
        'start_day': '2026-10-01', 'end_day': '2026-10-28', 'status': 'all', 'page': 1,
    }
    page.evaluate('result => alarmCalls[0].resolve(result)', page_result(device='second', total=0))
    expect(root.get_by_text('The vendor returned no records for this selection.', exact=True)).to_be_visible()
    equipment.select_option('first')
    expect(basis).to_have_value('recovery')
    expect(basis).to_be_visible()



@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_current_alarms_follow_equipment_and_leave_history_filters_intact(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 950})
    root = mount(page, origin, language, transition_fixture=True)
    choose(page, root)
    equipment = root.locator(".vendor-alarm-scope select")
    current = root.get_by_role("button", name="Đọc cảnh báo hiện hành" if language == "vi" else "Read current alarms")
    expect(current).to_be_hidden()
    equipment.select_option("second")
    current.click()
    assert page.evaluate("alarmCalls[0].path") == "/devices/second/vendor-current-alarms"
    equipment.select_option("first")
    result = {"device_id": "second", "available": True, "source": "VENDOR_CURRENT_ALARMS",
              "received_at": "2026-10-28T00:00:00Z",
              "entries": [{"code": "50", "event": "low_battery", "occurred_text": "2026-10-28 06:00:00"}]}
    label = "Pin yếu" if language == "vi" else "Low battery"
    page.evaluate("result => alarmCalls[0].resolve(result)", result)
    expect(root.get_by_text(label, exact=True)).to_have_count(0)
    equipment.select_option("second")
    current.click()
    page.evaluate("result => alarmCalls[1].resolve(result)", result)
    expect(root.get_by_text(label, exact=True)).to_be_visible()
    history_view = root.get_by_role("button", name="Lịch sử" if language == "vi" else "History", exact=True)
    history_view.click()
    choose_dates(root)
    root.get_by_role("button", name="Hiện hành" if language == "vi" else "Current", exact=True).click()
    expect(root.get_by_text(label, exact=True)).to_be_visible()
    expect(current).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def page_result(device='first', page=1, total=16, **changes):
    count = min(15, max(0, total - (page - 1) * 15))
    return {'device_id': device, 'available': True, 'source': 'VENDOR_ALARM_HISTORY',
        'source_timestamp': None, 'control_eligible': False, 'received_at': '2026-10-28T00:00:00Z',
        'query': {'start_day': '2026-10-01', 'end_day': '2026-10-28', 'status': 'all', 'page': page},
        'page_size': 15, 'total': total, 'entries': [
            {'number': i + 1, 'title': 'Grid voltage alarm', 'state': 'recovered', 'level': 'fault',
             'occurred_text': '2026-10-02 13:00:00', 'recovered_text': '2026-10-02 13:01:00'}
            for i in range(count)], **changes}


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
def test_explicit_vendor_pages_dates_and_no_local_incident_mutation(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    root = mount(page, origin, language)
    choose(page, root)
    read = root.get_by_role('button', name='Read alarms' if language == 'en' else 'Đọc cảnh báo', exact=True)
    assert page.evaluate('alarmCalls.length') == 0
    read.click()
    expect(read).to_be_disabled()
    assert page.evaluate('alarmCalls[0].path') == '/devices/first/vendor-alarm-history'
    assert page.evaluate('alarmCalls[0].body') == page_result()['query']
    page.evaluate('result=>alarmCalls[0].resolve(result)', page_result())
    expect(root.locator('.record-row')).to_have_count(15)
    expect(root).to_contain_text('Grid voltage alarm')
    expect(root).to_contain_text('Recovered' if language == 'en' else 'Đã phục hồi')
    alarm = root.get_by_role('button', name='Grid voltage alarm', exact=True).first
    alarm.click()
    detail = root.locator('.vendor-alarm-detail')
    expect(detail.get_by_role('heading', name='Alarm details' if language == 'en' else 'Chi tiết báo động')).to_be_focused()
    expect(detail).to_contain_text('Grid voltage alarm')
    detail.get_by_role('button', name='Close details' if language == 'en' else 'Đóng chi tiết').click()
    expect(alarm).to_be_focused()
    expect(detail).to_be_hidden()
    expect(root.locator('.reading-details:not(.vendor-alarm-advanced)')).not_to_have_attribute('open', '')
    next_button = root.get_by_role('button', name='Next page' if language == 'en' else 'Trang sau', exact=True)
    next_button.click()
    assert page.evaluate('alarmCalls[1].body.page') == 2
    page.evaluate('result=>alarmCalls[1].resolve(result)', page_result(page=2))
    expect(root.locator('.record-row')).to_have_count(1)
    expect(next_button).to_be_disabled()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    # Field changes invalidate both old records and paging, without another read.
    root.get_by_label(re.compile(r'^(Vendor alarm status|Trạng thái cảnh báo hãng)$')).select_option('occurring')
    expect(root.locator('table')).to_have_count(0)
    expect(root.locator('.vendor-alarm-pagination')).to_be_hidden()
    assert page.evaluate('alarmCalls.length') == 2


def test_failed_alarm_page_retries_same_page_and_access_loss_clears_results(browser_page):
    page, origin = browser_page
    root = mount(page, origin)
    choose(page, root)
    root.get_by_role('button', name='Read alarms', exact=True).click()
    page.evaluate('result => alarmCalls[0].resolve(result)', page_result())
    expect(root.locator('.record-row')).to_have_count(15)
    root.get_by_role('button', name='Next page', exact=True).click()
    page.evaluate("alarmCalls[1].reject(Object.assign(new Error('vendor failure'), {status:502}))")
    expect(root.get_by_role('alert')).to_have_text('Could not read page 2.')
    expect(root.locator('.record-row')).to_have_count(0)
    retry = root.get_by_role('button', name='Retry this page', exact=True)
    expect(retry).to_be_focused()
    retry.click()
    assert page.evaluate('alarmCalls[2].body') == page_result(page=2)['query']
    page.evaluate('result => alarmCalls[2].resolve(result)', page_result(page=2))
    expect(root.locator('.vendor-alarm-page-info')).to_have_text('Page 2 · 16 records')
    expect(root.locator('.record-row')).to_have_count(1)
    root.get_by_role('button', name='Previous page', exact=True).click()
    page.evaluate("alarmCalls[3].reject(Object.assign(new Error('access revoked'), {status:403}))")
    expect(root.get_by_role('alert')).to_contain_text('Equipment access changed')
    expect(retry).to_have_count(0)
    expect(root.locator('.record-row')).to_have_count(0)


@pytest.mark.parametrize('change', ['target', 'date', 'scope', 'binding', 'remove'])
def test_late_alarm_pages_do_not_cross_ui_scope(browser_page, change):
    page, origin = browser_page
    root = mount(page, origin)
    choose(page, root)
    root.get_by_role('button', name='Read alarms', exact=True).click()
    if change == 'target':
        root.locator('.vendor-alarm-scope select').first.select_option('second')
    elif change == 'date':
        root.locator('input[type=date]').first.fill('2026-10-03')
        root.locator('input[type=date]').first.blur()
    elif change == 'scope':
        page.evaluate('alarmState.site="another-site"')
    elif change == 'binding':
        page.evaluate('alarmState.fleet.devices[0].vendor_id="replacement"')
    else:
        root.evaluate('node=>{window.removedAlarm=node;node.remove()}')
    page.evaluate('result=>alarmCalls[0].resolve(result)', page_result())
    assert page.evaluate('alarmCalls.length') == 1
    if change == 'remove':
        assert page.evaluate('removedAlarm.querySelectorAll(".record-row").length') == 0
    else:
        expect(root.locator('.record-row')).to_have_count(0)


@pytest.mark.parametrize('change', [{'device_id': 'another'}, {'control_eligible': True}, {'available': False},
    {'query': {'start_day': '2026-10-01', 'end_day': '2026-10-28', 'status': 'all', 'page': 2}},
    {'entries': [{'number': 1, 'title': '<script>PRIVATE_CANARY</script>', 'state': 'recovered',
                  'level': 'fault', 'occurred_text': None, 'recovered_text': None}]},
    {'entries': [{'number': 1, 'title': 'Alarm', 'state': 'recovered', 'level': 'fault',
                  'occurred_text': '2026-02-31 13:00:00', 'recovered_text': None}]},
])
def test_invalid_native_receipts_never_render_old_values_or_technical_payload(browser_page, change):
    page, origin = browser_page
    root = mount(page, origin)
    choose(page, root)
    root.get_by_role('button', name='Read alarms', exact=True).click()
    page.evaluate('result=>alarmCalls[0].resolve(result)', page_result(**change))
    expect(root.get_by_role('alert')).to_be_visible()
    expect(root.locator('table')).to_have_count(0)
    expect(root).not_to_contain_text('PRIVATE_CANARY')


def test_empty_unsupported_error_and_long_window_remain_distinct(browser_page):
    page, origin = browser_page
    root = mount(page, origin)
    choose(page, root)
    read = root.get_by_role('button', name='Read alarms', exact=True)
    read.click()
    page.evaluate('result=>alarmCalls[0].resolve(result)', page_result(total=0))
    expect(root).to_contain_text('no records for this selection')
    read.click()
    page.evaluate('alarmCalls[1].resolve({device_id:"first",available:false,reason:"adapter_feature_not_implemented"})')
    expect(root).to_contain_text('does not support')
    read.click()
    page.evaluate('alarmCalls[2].reject(new Error("PRIVATE_CANARY"))')
    expect(root.get_by_role('alert')).to_be_visible()
    expect(root).not_to_contain_text('PRIVATE_CANARY')
    root.locator('input[type=date]').first.fill('2026-09-01')
    root.locator('input[type=date]').first.blur()
    expect(read).to_be_disabled()
    assert page.evaluate('alarmCalls.length') == 3


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_native_alarm_resource_labels_are_translated_or_disclosed(browser_page, language):
    page, origin = browser_page
    root = mount(page, origin, language)
    choose(page, root)
    read = root.get_by_role('button', name='Đọc cảnh báo' if language == 'vi' else 'Read alarms', exact=True)
    read.click()
    body = page_result(total=1)
    body['entries'][0]['title'] = 'E-G3-0-0_warning'
    page.evaluate('result=>alarmCalls[0].resolve(result)', body)
    expect(root.locator('.record-row')).to_contain_text('Mất điện lưới' if language == 'vi' else 'Grid loss')
    expect(root.locator('.record-row')).not_to_contain_text('E-G3-0-0_warning')
    read.click()
    body['entries'][0]['title'] = 'UNREVIEWED_alarm_key'
    page.evaluate('result=>alarmCalls[1].resolve(result)', body)
    title = root.locator('.record-row > td').first
    expect(title.get_by_text('UNREVIEWED_alarm_key', exact=True)).not_to_be_visible()
    title.locator('summary').click()
    expect(title.get_by_text('UNREVIEWED_alarm_key', exact=True)).to_be_visible()


def test_incident_owner_and_device_alarm_tab_share_same_explicit_reader(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-viewer')
    calls = []
    page.on('request', lambda request: calls.append(request.url) if '/vendor-alarm-history' in request.url else None)
    page.goto(origin + '/#incidents')
    page.get_by_role('button', name='Vendor alarms', exact=True).click()
    expect(page.locator('dialog.side-panel .vendor-alarm-history')).to_be_visible()
    assert calls == []
    page.keyboard.press('Escape')
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.get_by_role('tab', name='Journal & Alarms', exact=True).click()
    expect(page.locator('.device-vendor-alarm-history > summary')).to_have_count(0)
    expect(page.locator('.device-vendor-alarm-history .vendor-alarm-history')).to_be_visible()
    assert calls == []
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language,width', [('en', 1600), ('vi', 390)])
def test_plant_overview_opens_scoped_alarms_and_reads_single_sve_inverter_on_demand(browser_page, language, width):
    page, origin = browser_page
    vi = language == 'vi'
    current_path = '/api/devices/SIM-DEVICE-0/vendor-current-alarms'
    calls = []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for device in body['devices']:
            if device['site_id'] in {'SIM-SITE-0', 'SIM-SITE-1'}:
                device['identity']['vendor'] = 'SVE'
        inverter = next(device for device in body['devices'] if device['id'] == 'SIM-DEVICE-0')
        body['devices'].append({**inverter, 'id': 'SIM-METER-0', 'type': 'SMART_METER',
                                'name': 'Fixture meter', 'vendor_id': 'FIXTURE-METER-0'})
        route.fulfill(response=response, json=body)

    def vendor_read(route):
        method = route.request.method
        path = urlsplit(route.request.url).path
        calls.append((method, path))
        if method == 'GET' and path == current_path:
            route.fulfill(json={'device_id': 'SIM-DEVICE-0', 'available': True,
                                'source': 'VENDOR_CURRENT_ALARMS', 'received_at': '2026-10-28T00:00:00Z',
                                'entries': [{'code': '50', 'event': 'low_battery',
                                             'occurred_text': '2026-10-28 06:00:00'}]})
        else:
            route.abort()

    page.route('**/api/fleet', fleet)
    page.route(re.compile(r'/api/(?:devices/[^/]+/vendor-(?:current-alarms|alarm-history|alarm-curve)'
                          r'|incidents/vendor-alarm-scope|readings/refresh)(?:\?|$)'), vendor_read)
    login(page, origin, 'ui-viewer' if vi else 'ui-admin')
    if vi:
        page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.set_viewport_size({'width': width, 'height': 900})
    scope = page.get_by_label('Phạm vi nhà máy' if vi else 'Plant scope', exact=True)
    scope.select_option('SIM-SITE-0')
    page.get_by_role('button', name='Mở báo động hãng' if vi else 'Open vendor alarms', exact=True).click()

    root = page.locator('.vendor-alarm-history')
    tabs = page.get_by_role('tablist', name='Màn nhà máy' if vi else 'Plant pages', exact=True)
    expect(tabs.get_by_role('tab', name='Báo động' if vi else 'Alarms', exact=True)).to_have_attribute(
        'aria-selected', 'true')
    expect(page.get_by_role('heading', name='SIMULATOR plant 1', level=1)).to_be_visible()
    expect(scope).to_have_value('SIM-SITE-0')
    expect(root.get_by_label('Nhà máy' if vi else 'Plant', exact=True)).to_have_count(0)
    by_plant = root.get_by_role('button', name='Theo nhà máy' if vi else 'By plant', exact=True)
    expect(by_plant).to_have_attribute('aria-pressed', 'true')
    history = root.get_by_role('button', name='Đọc cảnh báo nhà máy' if vi else 'Read plant alarms', exact=True)
    current = root.get_by_role('button', name='Đọc cảnh báo hiện hành' if vi else 'Read current alarms', exact=True)
    current_view = root.get_by_role('button', name='Hiện hành' if vi else 'Current', exact=True)
    history_view = root.get_by_role('button', name='Lịch sử' if vi else 'History', exact=True)
    expect(history).to_have_count(0)
    expect(current).to_be_enabled()
    expect(root.get_by_text('Chưa đọc từ hãng.' if vi else 'Not yet read from vendor.', exact=True)).to_be_visible()
    history_view.click()
    choose_dates(root)
    current_view.click()
    assert calls == []

    current.click()
    current_row = root.locator('.vendor-alarm-current-row')
    expect(current_row).to_contain_text('Pin yếu' if vi else 'Low battery')
    expect(current_row).to_contain_text('2026-10-28 06:00:00')
    if vi:
        expect(current_row.get_by_role('button')).to_have_count(0)
    else:
        followup = current_row.get_by_role('button', name='Draft SolarOne follow-up', exact=True)
        followup.click()
        form = page.get_by_role('dialog', name='Record alert', exact=True)
        expect(form.locator('textarea')).to_have_value(re.compile('Alarm code · 50'))
        page.keyboard.press('Escape')
        expect(form).to_have_count(0)
        expect(followup).to_be_focused()
    expect(history).to_have_count(0)
    history_view.click()
    expect(root.locator('input[type=date]').nth(0)).to_have_value('2026-10-01')
    expect(root.locator('input[type=date]').nth(1)).to_have_value('2026-10-28')
    expect(history).to_be_enabled()
    current_view.click()
    expect(current_row).to_contain_text('Pin yếu' if vi else 'Low battery')
    expect(root.locator('.record-row')).to_have_count(0)
    assert calls == [('GET', current_path)]
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')

    root.get_by_role('button', name='Theo thiết bị' if vi else 'By equipment', exact=True).click()
    equipment = root.get_by_role('combobox', name='Thiết bị' if vi else 'Equipment', exact=True)
    expect(equipment).to_be_visible()
    assert set(equipment.locator('option').evaluate_all('options => options.map(option => option.value)')) == {
        '', 'SIM-DEVICE-0', 'SIM-METER-0',
    }
    expect(equipment).to_have_value('SIM-DEVICE-0')
    expect(current_row).to_contain_text('Pin yếu' if vi else 'Low battery')
    equipment.select_option('SIM-METER-0')
    expect(current_row).to_have_count(0)
    by_plant.click()
    expect(root.get_by_label('Nhà máy' if vi else 'Plant', exact=True)).to_have_count(0)
    expect(scope).to_have_value('SIM-SITE-0')
    expect(current).to_be_enabled()

    scope.select_option('SIM-SITE-2')
    expect(page.get_by_role('heading', name='SIMULATOR plant 3', level=1)).to_be_visible()
    expect(history).to_be_enabled()
    expect(current).to_be_hidden()
    assert calls == [('GET', current_path)]


@pytest.mark.parametrize("available_day", [True, False])
def test_alarm_can_open_the_same_vendor_calendar_day_without_polling(browser_page, available_day):
    page, origin = browser_page
    root = mount(page, origin)
    choose(page, root)
    root.get_by_role("button", name="Read alarms", exact=True).click()
    page.evaluate("result=>alarmCalls[0].resolve(result)", page_result(total=1))
    root.get_by_role("button", name="Grid voltage alarm", exact=True).click()
    assert page.evaluate("alarmCalls.length") == 1
    detail = root.locator(".vendor-alarm-detail")
    detail.get_by_role("button", name="Load alarm-day chart", exact=True).click()
    assert page.evaluate("alarmCalls[1].path") == "/devices/first/charts"
    page.evaluate("""today=>alarmCalls[1].resolve({available:true, device_id:'first', today,
      max_days:31, timezone:'UTC+07:00', refresh_interval_seconds:60,
      groups:[{id:'mppt_curve',kind:'mppt'},{id:'operation_area',kind:'operation'}]})""",
                  "2026-10-08" if available_day else "2026-11-10")
    if not available_day:
        expect(detail).to_contain_text("The alarm day is outside the readable history window.")
        assert page.evaluate("alarmCalls.length") == 2
        return
    expect(detail.get_by_text("Loading chart…", exact=True)).to_be_visible()
    assert page.evaluate("alarmCalls[2].body") == {"day": "2026-10-02", "group": "operation_area"}
    page.evaluate("""()=>alarmCalls[2].resolve({device_id:'first', group:'operation_area', day:'2026-10-02',
      timezone:'UTC+07:00', quality:'VENDOR_REPORTED', control_eligible:false,
      timestamps:['2026-10-02T07:00:00+07:00','2026-10-02T07:05:00+07:00'],
      series:[{id:'pAc',label:'Active power',unit:'kW',values:[-2,3]}]})""")
    expect(detail.locator('.power-chart-trace[data-series="pAc"]')).to_have_count(1)
    expect(detail).to_contain_text("Spaced 5 min")
    expect(detail.get_by_label("Chart day")).to_be_hidden()
    page.clock.install()
    page.clock.fast_forward(65_000)
    assert page.evaluate("alarmCalls.length") == 3


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
def test_plant_alarm_group_reports_partial_coverage_and_pages_one_device(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    root = mount(page, origin, language, plant_fixture=True)
    plant = root.locator('.vendor-alarm-scope select').first
    plant.select_option('site')
    choose_dates(root)
    read = root.get_by_role('button', name=re.compile(r'^(Read plant alarms|Đọc cảnh báo nhà máy)$'))
    read.click()
    assert page.evaluate('alarmCalls.length') == 1
    group_ids = page.evaluate("new URLSearchParams(alarmCalls[0].path.split('?')[1]).getAll('device_id')")
    assert len(group_ids) == 4 and 'foreign' not in group_ids
    first, second, *_ = group_ids
    scope = {'site_id': 'site', 'site_revision': 1, 'devices': dict.fromkeys(group_ids, 1)}
    page.evaluate('result=>alarmCalls[0].resolve(result)', scope)
    page.evaluate('result=>alarmCalls[1].resolve(result)', page_result(device=first))
    assert page.evaluate('alarmCalls.length') == 3
    assert page.evaluate('alarmCalls[2].path') == f'/devices/{second}/vendor-alarm-history'
    page.evaluate('alarmCalls[2].reject(Object.assign(new Error("PRIVATE_CANARY"),{code:"vendor_rate_limited"}))')
    assert page.evaluate('alarmCalls[3].path') == page.evaluate('alarmCalls[0].path')
    page.evaluate('result=>alarmCalls[3].resolve(result)', scope)
    expect(root.locator('.record-row')).to_have_count(15)
    expect(root).to_contain_text('1 / 4')
    expect(root).to_contain_text('Paused at request limit' if language == 'en' else 'Tạm dừng do giới hạn đọc')
    expect(root).not_to_contain_text('PRIVATE_CANARY')
    assert page.evaluate('alarmCalls.length') == 4
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')

    root.get_by_role('button', name=re.compile(r'^(Next page|Trang sau)$')).click()
    page.evaluate('result=>alarmCalls[4].resolve(result)', scope)
    assert page.evaluate('alarmCalls[5].path') == f'/devices/{first}/vendor-alarm-history'
    assert page.evaluate('alarmCalls[5].body.page') == 2
    page.evaluate('result=>alarmCalls[5].resolve(result)', page_result(device=first, page=2))
    page.evaluate('result=>alarmCalls[6].resolve(result)', scope)
    expect(root.locator('.record-row')).to_have_count(1)
    root.get_by_role('button', name='Grid voltage alarm', exact=True).click()
    expect(root.locator('.vendor-alarm-detail .vendor-alarm-fact').filter(has_text=first).first).to_be_visible()
    page.keyboard.press('Escape')

    retry = root.get_by_role('button', name='Retry read' if language == 'en' else 'Thử lại lần đọc', exact=True)
    retry.click()
    assert page.evaluate('alarmCalls[7].path') == page.evaluate('alarmCalls[0].path')
    page.evaluate('alarmCalls[7].reject(Object.assign(new Error(), {status:502}))')
    expect(root.get_by_role('alert')).to_be_visible()
    expect(root.locator('.record-row')).to_have_count(0)
    expect(retry).to_be_focused()

    page.keyboard.press('Enter')
    page.evaluate('result=>alarmCalls[8].resolve(result)', scope)
    for index, device in enumerate(group_ids[1:], start=9):
        assert page.evaluate('index=>alarmCalls[index].path', index) == f'/devices/{device}/vendor-alarm-history'
        assert page.evaluate('index=>alarmCalls[index].body.page', index) == 1
        page.evaluate('([index,result])=>alarmCalls[index].resolve(result)', [index, page_result(device=device, total=0)])
    assert page.evaluate('alarmCalls[12].path') == page.evaluate('alarmCalls[0].path')
    page.evaluate('result=>alarmCalls[12].resolve(result)', scope)
    expect(root).to_contain_text('4 / 4')
    expect(root.locator('.record-row')).to_have_count(1)
    expect(root).to_contain_text('Page 2 · 16 records for this device' if language == 'en'
                                  else 'Trang 2 · 16 bản ghi theo thiết bị')
    expect(read).to_be_enabled()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')

    root.get_by_label(re.compile(r'^(Inverter group|Nhóm biến tần)$')).select_option('1')
    expect(root.locator('.record-row')).to_have_count(0)
    assert page.evaluate('alarmCalls.length') == 13


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 860), ('vi', 390)])
def test_alarm_drawer_keeps_table_width_and_inspects_native_curve(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 900})
    root = mount(page, origin, language)
    choose(page, root)
    root.get_by_role('button', name=re.compile(r'^(Read alarms|Đọc cảnh báo)$')).click()
    body = page_result(total=1)
    entry = body['entries'][0]
    entry.update(acknowledged=False, guidance='residual_current', curve_reference='b' * 32)
    page.evaluate('result=>alarmCalls[0].resolve(result)', body)
    table = root.locator('.wide-table')
    alarm = root.get_by_role('button', name=re.compile(r'(Residual current protection|Bảo vệ dòng rò)'))
    table_width = table.evaluate('node=>node.clientWidth')
    assert table.evaluate('node=>node.scrollWidth<=node.clientWidth+1')
    alarm.click()
    detail = root.get_by_role('dialog', name=re.compile(r'^(Alarm details|Chi tiết báo động)$'))
    expect(detail).to_be_visible()
    assert table.evaluate('node=>node.clientWidth') == table_width
    assert page.evaluate('alarmCalls.length') == 1
    expect(detail).to_contain_text('Unacknowledged' if language == 'en' else 'Chưa xác nhận')
    detail.get_by_role('button', name=re.compile(r'^(Load chart|Tải đồ thị)$')).click()
    assert page.evaluate('alarmCalls[1].body') == {'reference': entry['curve_reference']}
    curve = {'device_id': 'first', 'available': True, 'reference': entry['curve_reference'],
             'occurred_text': entry['occurred_text'], 'points': [
                 {'time': f'2026-10-02 {time}:00', 'power_kw': value}
                 for time, value in [('12:58', -2), ('12:59', 0), ('13:00', None), ('13:01', 3), ('13:02', 4)]
             ]}
    page.evaluate('result=>alarmCalls[1].resolve(result)', curve)
    trace = detail.locator('.power-chart-trace path')
    expect(trace).to_be_visible()
    assert trace.get_attribute('d').count(' M') == 2
    expect(detail.locator('.alarm-event-marker title')).to_have_text(entry['occurred_text'])
    assert detail.evaluate('node=>node.scrollWidth<=node.clientWidth+1')
    slider = detail.get_by_role('slider')
    slider.press('ArrowRight')
    expect(slider).to_have_attribute('aria-valuetext', re.compile(r'12:59:00.*0 kW'))
    slider.press('ArrowRight')
    expect(slider).to_have_attribute('aria-valuetext', re.compile(r'13:00:00.*—'))
    detail.get_by_role('button', name=re.compile(r'^(Close details|Đóng chi tiết)$')).click()
    expect(alarm).to_be_focused()
    expect(detail).to_be_hidden()


@pytest.mark.parametrize('language,width', [('vi',390), ('en',1440)])
def test_recovery_basis_and_acknowledgement_filter_export_only_visible_rows(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width':width, 'height':900})
    root = mount(page, origin, language)
    choose(page, root)
    basis = root.get_by_label(re.compile(r'^(Date basis|Lọc ngày theo)$'))
    basis.select_option('recovery')
    status = root.get_by_label(re.compile(r'^(Vendor alarm status|Trạng thái cảnh báo hãng)$'))
    expect(status).to_have_value('recovered')
    expect(status).to_be_disabled()
    root.get_by_role('button', name=re.compile(r'^(Read alarms|Đọc cảnh báo)$')).click()
    query = page.evaluate('alarmCalls[0].body')
    assert query == {**page_result()['query'], 'status':'recovered', 'date_basis':'recovery'}
    data = page_result(total=3, query=query)
    for entry, title, ack in zip(data['entries'], ['Confirmed', '=Pending', 'Not supplied'], [True, False, None], strict=True):
        entry.update(title=title, acknowledged=ack)
    page.evaluate('result=>alarmCalls[0].resolve(result)', data)
    picker = root.get_by_label(re.compile(r'^(Acknowledgement on loaded pages|Xác nhận trên các trang đã đọc)$'))
    expect(root.locator('.record-row')).to_have_count(3)
    picker.select_option('unknown')
    expect(root.locator('.record-row')).to_contain_text('Not supplied')
    picker.select_option('no')
    expect(root.locator('.record-row')).to_contain_text('=Pending')
    search = root.get_by_role('searchbox', name=re.compile(r'^(Search loaded alarms|Tìm trong báo động đã đọc)$'))
    search.fill('Not supplied')
    expect(root.locator('.record-row')).to_have_count(0)
    search.fill('Fixture plant')
    expect(root.locator('.record-row')).to_contain_text('=Pending')
    with page.expect_download() as download:
        root.get_by_role('button', name=re.compile(r'^(Download visible alarms CSV|Tải CSV danh sách hiển thị)$')).click()
    with Path(download.value.path()).open(encoding='utf-8-sig', newline='') as handle:
        records = list(csv.reader(handle))
    assert len(records) == 2 and records[1][0] == "'=Pending"
    assert records[1][-1] == 'SN-first'
    assert 'Confirmed' not in records[1]
    assert page.evaluate('alarmCalls.length') == 1
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    basis.select_option('occurrence')
    expect(status).to_have_value('all')
    expect(root.locator('.record-row')).to_have_count(0)
