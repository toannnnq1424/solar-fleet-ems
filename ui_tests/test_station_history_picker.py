"""Isolated UI fixtures; historical navigation never issues vendor/control writes."""
from conftest import login
from playwright.sync_api import expect


def test_saved_day_chart_table_nulls_and_return_to_latest(browser_page):
    page, origin = browser_page

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {'source_clock':'2020-01-03T07:00:00', 'source_timezone':'UTC+07:00',
            'power_curve':[{'timestamp':'2020-01-03T00:00:00Z', 'values':{'pv_w':9000}}]}
        route.fulfill(response=response, json=body)

    requests = []
    def history(route):
        requests.append(route.request.url)
        day = '2020-01-01' if 'day=2020-01-01' in route.request.url else '2020-01-02'
        route.fulfill(json={'day':day, 'available_dates':['2020-01-02','2020-01-01'],
            'source_clock':day, 'source_timezone':'UTC+07:00', 'truncated':False,
            'power_curve':[{'timestamp':day+'T00:00:00Z', 'values':{'pv_w':None,'grid_w':-1200}}]})

    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/station-history*', history)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    panel = page.locator('.station-history-panel')
    panel.get_by_role('button', name='Saved history', exact=True).click()
    expect(panel.get_by_label('Archived day', exact=True)).to_have_value('2020-01-02')
    panel.get_by_label('Archived day', exact=True).select_option('2020-01-01')
    expect(panel.locator('.vendor-power-chart .power-chart-toolbar')).to_contain_text('2020-01-01')
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('table')).to_contain_text('-1.2 kW')
    expect(panel.locator('table')).to_contain_text('—')
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-chart-peaks')).to_contain_text('9')
    expect(panel.get_by_label('Archived day', exact=True)).not_to_be_visible()
    expect(panel.locator('.station-power-svg')).to_contain_text('24:00')
    expect(panel.locator('.power-isolated-point')).to_have_count(1)
    assert 'day=2020-01-01' in requests[-1]
    assert page.request.get(origin + '/api/commands').json() == []


def test_station_day_axis_handles_dst_and_never_uses_browser_zone(browser_page):
    page, origin = browser_page
    page.goto(origin)
    result = page.evaluate("""async () => {
      const {stationDayBounds: bounds} = await import('/static/vendor-power-chart.js');
      const length = (day,zone) => {const b=bounds(day,zone); return b && (b[1]-b[0])/3600000;};
      return {spring:length('2026-03-08','America/New_York'),
        autumn:length('2026-11-01','America/New_York'),
        fixed:bounds('2026-10-12','UTC+07:00').map(t=>new Date(t).toISOString()),
        invalid:bounds('2026-02-30','UTC'), missing:bounds('2026-10-12',null),
        bad:bounds('2026-10-12','UTC+14:01')};
    }""")
    assert result == {'spring':23, 'autumn':25,
                      'fixed':['2026-10-11T17:00:00.000Z','2026-10-12T17:00:00.000Z'],
                      'invalid':None, 'missing':None, 'bad':None}


def test_empty_live_curve_keeps_archive_access_and_failed_read_visible(browser_page):
    page, origin = browser_page
    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {'source_clock':'2020-01-03T07:00:00',
                                 'source_timezone':'UTC+07:00', 'power_curve':[]}
        route.fulfill(response=response, json=body)
    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/station-history*', lambda route: route.fulfill(status=503, json={'detail':'fixture_archive_busy'}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    panel = page.locator('.station-history-panel')
    panel.get_by_role('button', name='Saved history', exact=True).click()
    # Unknown backend details must stay private while the failed read remains visible.
    expect(panel.get_by_role('status')).to_contain_text('Could not complete the action.')
    expect(panel).not_to_contain_text('fixture_archive_busy')
    expect(panel.get_by_role('button', name='Saved history', exact=True)).to_be_enabled()
    page.get_by_role('tab', name='Data', exact=True).click()
    expect(page.get_by_role('button', name='Saved history', exact=True)).to_be_visible()


def test_pending_history_does_not_replace_return_to_latest(browser_page):
    page, origin = browser_page
    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {'source_clock':'2020-01-03T07:00:00', 'source_timezone':'UTC+07:00',
            'power_curve':[{'timestamp':'2020-01-03T00:00:00Z', 'values':{'pv_w':9000}}]}
        route.fulfill(response=response, json=body)
    pending = []
    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/station-history*', lambda route: pending.append(route))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    panel = page.locator('.station-history-panel')
    with page.expect_request('**/station-history'):
        panel.get_by_role('button', name='Saved history', exact=True).click()
    panel.get_by_role('button', name='Latest', exact=True).click()
    pending[0].fulfill(json={'day':'2020-01-01','available_dates':['2020-01-01'],
                           'source_clock':'2020-01-01','source_timezone':'UTC+07:00','power_curve':[]})
    expect(panel.get_by_role('button', name='Latest', exact=True)).to_have_attribute('aria-pressed','true')
    expect(panel.locator('.power-chart-peaks')).to_contain_text('9')


def test_mount_restore_and_chart_preferences_survive_workspace_replacement(browser_page):
    page, origin = browser_page
    page.route('**/history-mount-fixture', lambda route: route.fulfill(
        content_type='text/html', body='<html lang="en"><body></body></html>'))
    page.goto(origin + '/history-mount-fixture')
    page.evaluate("""async () => {
      const {vendorPowerHistory} = await import('/static/vendor-power-chart.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      const state={page:'reports',stationHistoryPrefs:{'test:reports:':{mode:'history',day:'2020-01-02'}}};
      const report={source_clock:'2020-01-02',source_timezone:'UTC+07:00',
        power_curve:[{timestamp:'2020-01-02T00:00:00Z',values:{pv_w:9000,load_a_w:0}}]};
      const ui={state,e,div,btn:(text,fn,cls)=>{const n=e('button',text,cls);n.onclick=fn;return n;},
        select:()=>e('select'),field:(text,n)=>{n.setAttribute('aria-label',text);return div('field',n);},
        table:()=>e('table'),api:async(path)=>{
          if(path.includes('/tariff-curve'))return {fetch_available:false,tariff_curve:null};
          if(path.endsWith('/overview-summary')){window.liveReads++;return {vendor_report:report};}
          window.reads++;return {...report,day:'2020-01-02',available_dates:['2020-01-02']};}};
      window.reads=0;window.liveReads=0;
      window.buildHistory=()=>vendorPowerHistory(ui,report,'test');
      window.detachedHistory=window.buildHistory();
      document.body.replaceChildren();
    }""")
    # Cached responses used to settle before the report card was attached.
    assert page.evaluate('window.reads') == 0
    page.evaluate('document.body.append(window.detachedHistory)')
    panel = page.locator('.station-history-panel')
    expect(panel.get_by_label('Archived day')).to_have_value('2020-01-02')
    panel.get_by_role('button', name='Phase breakdown', exact=True).click()
    panel.get_by_role('button', name='Solar PV', exact=True).click()
    panel.get_by_role('button', name='Data table', exact=True).click()
    page.evaluate('document.body.replaceChildren(window.buildHistory())')
    expect(panel.get_by_label('Archived day')).to_have_value('2020-01-02')
    expect(panel.get_by_role('button', name='Phase breakdown', exact=True)).to_have_attribute('aria-pressed','true')
    expect(panel.get_by_role('button', name='Solar PV', exact=True)).to_have_attribute('aria-pressed','false')
    expect(panel.get_by_role('button', name='Chart', exact=True)).to_be_visible()
    panel.get_by_role('button', name='Latest', exact=True).click()
    page.evaluate('document.body.replaceChildren(window.buildHistory())')
    expect(panel.get_by_role('button', name='Latest', exact=True)).to_have_attribute('aria-pressed','true')
    expect(panel.get_by_label('Archived day')).not_to_be_visible()
    assert page.evaluate('window.reads') == 2
    assert page.evaluate('window.liveReads') == 1


def test_expanded_latest_chart_reads_new_receipts_but_archive_stays_selected(browser_page):
    page, origin = browser_page
    reads = []
    def overview(route):
        response = route.fetch()
        body = response.json()
        reads.append(route.request.url)
        body['vendor_report'] = {'source_clock':'2020-01-03T07:00:00', 'source_timezone':'UTC+07:00',
            'power_curve':[{'timestamp':'2020-01-03T00:00:00Z', 'values':{'pv_w':1000*len(reads)}}]}
        route.fulfill(response=response, json=body)
    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/station-history*', lambda route: route.fulfill(json={
        'day':'2020-01-02','available_dates':['2020-01-02'],
        'source_clock':'2020-01-02','source_timezone':'UTC+07:00',
        'power_curve':[{'timestamp':'2020-01-02T00:00:00Z','values':{'pv_w':27000}}]}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    panel = page.locator('.dashboard-chart')
    page.clock.install()
    with page.expect_response('**/overview-summary'):
        page.get_by_role('button',name='Expand: Power today',exact=True).click()
    expect(panel.locator('.panel-snapshot-note')).to_have_text('Updates automatically from the collector.')
    count = len(reads)
    with page.expect_response('**/overview-summary'):
        page.clock.run_for(15001)
    assert len(reads) > count
    expect(panel.locator('.power-peak.generation strong')).to_have_text(str(len(reads)))
    panel.get_by_role('button',name='Saved history',exact=True).click()
    expect(panel.get_by_label('Archived day')).to_have_value('2020-01-02')
    count = len(reads)
    page.clock.run_for(30001)
    assert len(reads) == count
    expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    expect(panel.locator('.panel-snapshot-note')).to_have_text('Viewing an archived day.')
    page.get_by_role('button',name='Collapse: Power today',exact=True).click()
    page.get_by_role('tab',name='Data',exact=True).click()
    chart = page.locator('.station-history-panel')
    expect(chart.get_by_role('button',name='Saved history',exact=True)).to_have_attribute('aria-pressed','true')
    expect(chart.get_by_label('Archived day')).to_have_value('2020-01-02')
    chart.get_by_role('button',name='Latest',exact=True).click()
    expect(chart.get_by_role('button',name='Latest',exact=True)).to_have_attribute('aria-pressed','true')
    count = len(reads)
    with page.expect_response('**/overview-summary'):
        page.clock.run_for(15001)
    assert len(reads) > count
    expect(chart.locator('.power-peak.generation strong')).to_have_text(str(len(reads)))
    assert page.request.get(origin + '/api/commands').json() == []
