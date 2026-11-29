"""Synthetic station-day fetch UI; no hardware, vendor credentials or live sessions."""

from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import expect

SAVED_DAYS = ['2020-01-30', '2020-01-29']
FETCH_DAY = '2020-01-28'


def history(day, pv=27000, **extra):
    return {
        'day': day, 'available_dates': SAVED_DAYS,
        'source_clock': day, 'source_timezone': 'UTC+07:00',
        'source': 'LOCAL_ARCHIVE', 'truncated': False,
        'power_curve': [{'timestamp': day + 'T00:00:00Z', 'values': {'pv_w': pv}}],
        **extra,
    }


def vendor_day(archived=True, archive_state='STORED'):
    # A response containing only the new day must not discard older picker days.
    return history(
        FETCH_DAY, 31000, available_dates=[FETCH_DAY] if archived else [],
        source='VENDOR_CLOUD', archived=archived, archive_state=archive_state,
        received_at='2020-02-01T01:00:00Z',
    )


def open_backfill(browser_page, language='en', theme='light', capability=True,
                  role='Administrator', site_ids=None, saved_days=None):
    page, origin = browser_page
    calls, pending = [], []
    saved_days = SAVED_DAYS if saved_days is None else saved_days

    def station_history(route):
        request = route.request
        calls.append({'method': request.method, 'url': request.url,
                      'body': request.post_data_json if request.method == 'POST' else None})
        if request.method == 'POST':
            pending.append(route)
            return
        day = parse_qs(urlsplit(request.url).query).get('day', [None])[0]
        day = day or (saved_days[0] if saved_days else None)
        body = history(day or FETCH_DAY, available_dates=saved_days)
        if day not in saved_days:
            body['power_curve'] = []
        body['day'] = day
        body.update(fetch_min_day='2020-01-01', fetch_max_day='2020-01-31')
        if capability != 'missing':
            body['fetch_available'] = capability
        route.fulfill(json=body)

    page.route('**/api/sites/*/station-history*', station_history)
    page.route('**/api/sites/*/station-history/fetch', station_history)
    page.route('**/api/sites/*/overview-summary', lambda route: route.fulfill(
        json={'vendor_report': history('2020-02-01', 9000)}))
    page.route('**/station-backfill-fixture', lambda route: route.fulfill(
        content_type='text/html', body='''<!doctype html><html lang="en"><head>
        <meta name="viewport" content="width=device-width,initial-scale=1">
        <link rel="stylesheet" href="/static/app.css"></head><body>
        <main class="content-wrap"><section class="card">
        <h2>Station monitoring</h2><p class="panel-snapshot-note"></p>
        </section></main></body></html>'''))
    page.goto(origin + '/station-backfill-fixture')
    page.clock.install()
    page.evaluate("""async ({language,theme,role,siteIds}) => {
      const {setLanguage,errorText}=await import('/static/i18n.js');setLanguage(language);
      const {vendorPowerHistory}=await import('/static/vendor-power-chart.js');
      document.documentElement.dataset.theme=theme;
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children.filter(child=>child!=null));return n;};
      let sequence=0;
      const field=(text,n)=>{const label=e('span',text);label.id='fixture-field-'+(++sequence);
        n.setAttribute('aria-labelledby',label.id);const host=e('label','','field');host.append(label,n);return host;};
      window.finishedFetches=0;
      window.backfillState={page:'overview',section:'main',tab:'overview',site:'fixture',
        me:{user:{id:'fixture-user',role,site_ids:siteIds}}};
      const report={source_clock:'2020-02-01',source_timezone:'UTC+07:00',power_curve:[
        {timestamp:'2020-02-01T00:00:00Z',values:{pv_w:9000}}]};
      const ui={state:window.backfillState,e,div,field,select:()=>e('select'),
        btn:(text,fn,cls)=>{const n=e('button',text,cls);n.type='button';
          n.onclick=async()=>{n.disabled=true;try{await fn();}finally{n.disabled=false;}};return n;},
        table:(headers,rows)=>{const t=e('table');for(const row of [headers,...rows]){
          const tr=e('tr');tr.append(...row.map(v=>e('td',v)));t.append(tr);}return t;},
        api:async(path,body)=>{const options={credentials:'omit'};
          if(body!==undefined){options.method='POST';options.headers={'Content-Type':'application/json'};
            options.body=JSON.stringify(body);}
          const response=await fetch('/api'+path,options),result=await response.json();
          if(path.endsWith('/station-history/fetch'))window.finishedFetches++;
          if(!response.ok)throw Object.assign(new Error(errorText(result.detail||result.error)),
            {status:response.status,code:result.detail||result.error});
          return result;}};
      window.mountBackfill=()=>vendorPowerHistory(ui,report,'fixture');
      window.remountBackfill=()=>document.querySelector('.station-history-panel').replaceWith(window.mountBackfill());
      document.querySelector('.card').append(window.mountBackfill());
    }""", {'language': language, 'theme': theme, 'role': role,
            'siteIds': ['*'] if site_ids is None else site_ids})
    return page, page.locator('.station-history-panel'), calls, pending


def open_fetch(panel, language='en'):
    panel.get_by_role('button', name='Lịch sử đã lưu' if language == 'vi' else 'Saved history', exact=True).click()
    disclosure = panel.locator('.station-history-fetch')
    expect(disclosure).to_be_visible()
    expect(disclosure).not_to_have_attribute('open', '')
    disclosure.locator('summary').click()
    return panel.get_by_label('Ngày cần tải' if language == 'vi' else 'Day to fetch', exact=True), panel.get_by_role(
        'button', name='Tải từ hãng' if language == 'vi' else 'Fetch from vendor', exact=True)


def start_fetch(page, panel):
    day, button = open_fetch(panel)
    day.fill(FETCH_DAY)
    with page.expect_request('**/station-history/fetch'):
        button.click()
    expect(button).to_be_disabled()
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'true')
    return day, button


def posts(calls):
    return [call for call in calls if call['method'] == 'POST']


def test_fetch_is_collapsed_explicit_and_keeps_saved_dates_and_latest(browser_page):
    page, panel, calls, pending = open_backfill(browser_page)
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    expect(panel.get_by_role('button', name='Fetch from vendor', exact=True)).to_have_count(0)
    assert calls == []
    day, button = open_fetch(panel)
    expect(day).to_have_attribute('min', '2020-01-01')
    expect(day).to_have_attribute('max', '2020-01-31')
    day.fill(FETCH_DAY)
    page.clock.run_for(60001)
    assert posts(calls) == []
    with page.expect_request('**/station-history/fetch'):
        # Same-tick double clicks must issue only one POST, also with minimal UIs.
        button.evaluate('(el)=>{el.click();el.click();}')
    expect(button).to_be_disabled()
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    expect(panel.locator('table')).to_have_count(0)
    expect(panel.get_by_role('status')).to_contain_text(FETCH_DAY)
    assert len(posts(calls)) == 1
    assert posts(calls)[0]['body'] == {'day': FETCH_DAY}
    assert posts(calls)[0]['url'].endswith('/api/sites/fixture/station-history/fetch')
    pending[0].fulfill(json=vendor_day())
    expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    expect(button).to_be_enabled()
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'false')
    expect(panel.get_by_label('Archived day', exact=True)).to_have_value(FETCH_DAY)
    assert panel.locator('select option').evaluate_all('(items)=>items.map(n=>n.value)') == [*SAVED_DAYS, FETCH_DAY]
    expect(panel.get_by_role('button', name='Latest', exact=True)).to_have_attribute('aria-pressed', 'false')
    expect(panel.get_by_role('status')).to_contain_text('saved to history')
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    expect(panel.locator('.station-history-fetch')).to_be_hidden()
    panel.get_by_role('button', name='Saved history', exact=True).click()
    expect(panel.get_by_label('Selected day', exact=True)).to_have_value(FETCH_DAY)
    assert len(posts(calls)) == 1
    assert calls[-1]['url'].endswith('?day=' + FETCH_DAY)


def test_late_fetch_cannot_replace_latest_or_restart_on_remount(browser_page):
    page, panel, calls, pending = open_backfill(browser_page)
    start_fetch(page, panel)
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    pending[0].fulfill(json=vendor_day())
    page.wait_for_function('window.finishedFetches===1')
    page.clock.run_for(1)
    expect(panel.get_by_role('button', name='Latest', exact=True)).to_have_attribute('aria-pressed', 'true')
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    # Empty statuses are hidden by the shared stylesheet and absent from ARIA.
    assert panel.locator('[role="status"]').evaluate_all("els=>els.every(el=>!el.textContent.trim())")
    page.evaluate('window.remountBackfill()')
    page.clock.run_for(60001)
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    assert len(posts(calls)) == 1


def test_expanded_fetch_keeps_draft_and_focus_on_collector_remount_without_post(browser_page):
    page, panel, calls, pending = open_backfill(browser_page)
    day, _button = open_fetch(panel)
    day.fill(FETCH_DAY)
    expect(day).to_be_focused()
    page.evaluate("""() => {window.backfillState.me=structuredClone(window.backfillState.me);
      window.remountBackfill();}""")
    disclosure = panel.locator('.station-history-fetch')
    expect(disclosure).to_have_attribute('open', '')
    expect(day).to_be_visible()
    expect(day).to_have_value(FETCH_DAY)
    expect(day).to_be_focused()
    # A replacement must not take focus back if the user has moved elsewhere.
    heading = page.get_by_role('heading', name='Station monitoring', exact=True)
    heading.evaluate('(el)=>{el.tabIndex=0;el.focus();}')
    page.evaluate('window.remountBackfill()')
    expect(disclosure).to_have_attribute('open', '')
    expect(day).to_have_value(FETCH_DAY)
    expect(heading).to_be_focused()
    disclosure.locator('summary').click()
    page.evaluate('window.remountBackfill()')
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'false')
    expect(disclosure).not_to_have_attribute('open', '')
    expect(day).to_have_value(FETCH_DAY)
    expect(day).to_be_hidden()
    assert len(calls) == 4
    assert posts(calls) == []
    assert pending == []


@pytest.mark.parametrize('change', ['fetch_day', 'saved_day', 'site', 'route', 'unmount'])
def test_fetch_response_is_fenced_when_view_or_day_changes(browser_page, change):
    page, panel, calls, pending = open_backfill(browser_page)
    day, _button = start_fetch(page, panel)
    if change == 'fetch_day':
        day.fill('2020-01-27')
    elif change == 'saved_day':
        panel.get_by_label('Selected day', exact=True).select_option(SAVED_DAYS[1])
        expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    elif change == 'site':
        page.evaluate("window.backfillState.site='other-fixture'")
    elif change == 'route':
        # Fence the route even before the shared shell removes the old DOM.
        page.evaluate("history.replaceState(null,'','#reports/main');window.backfillState.page='reports'")
    else:
        page.evaluate("window.oldBackfill=document.querySelector('.station-history-panel');window.oldBackfill.remove()")
    with page.expect_response('**/station-history/fetch'):
        pending[0].fulfill(json=vendor_day())
    page.wait_for_function('window.finishedFetches===1')
    page.clock.run_for(1)
    if change == 'saved_day':
        expect(panel.get_by_label('Archived day', exact=True)).to_have_value(SAVED_DAYS[1])
        expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    elif change == 'unmount':
        assert page.evaluate("window.oldBackfill.querySelectorAll('.vendor-power-chart').length") == 0
    else:
        expect(panel.locator('.vendor-power-chart')).to_have_count(0)
        expect(panel).not_to_contain_text('saved to history')
    assert len(posts(calls)) == 1


@pytest.mark.parametrize(('capability', 'role', 'site_ids'), [
    (False, 'Administrator', ['*']),
    (None, 'Administrator', ['*']),
    ('missing', 'Administrator', ['*']),
    ('true', 'Administrator', ['*']),
    (True, 'Viewer', ['*']),
    (True, 'Operator', ['*']),
    (True, 'Administrator', ['fixture']),
])
def test_only_explicit_capability_and_global_admin_show_fetch(browser_page, capability, role, site_ids):
    page, panel, calls, _pending = open_backfill(
        browser_page, capability=capability, role=role, site_ids=site_ids)
    page.evaluate("""() => {Object.values(window.backfillState.stationHistoryPrefs)[0].fetchOpen=true;
      window.remountBackfill();}""")
    panel.get_by_role('button', name='Saved history', exact=True).click()
    expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    expect(panel.locator('.station-history-fetch')).to_be_hidden()
    expect(panel.get_by_role('button', name='Fetch from vendor', exact=True)).to_have_count(0)
    assert posts(calls) == []


@pytest.mark.parametrize(('status', 'code'), [
    (429, 'station_history_read_cooldown'),
    (409, 'station_history_read_busy'),
    (503, 'fixture_private_vendor_failure'),
])
def test_failed_fetch_uses_human_error_and_retry_never_posts(browser_page, status, code):
    page, panel, calls, pending = open_backfill(browser_page)
    _day, button = start_fetch(page, panel)
    pending[0].fulfill(status=status, json={'detail': code})
    expect(button).to_be_enabled()
    expect(panel.get_by_role('status')).to_contain_text('Vendor fetch unavailable')
    expect(panel.get_by_role('status')).to_contain_text(FETCH_DAY)
    expect(panel).not_to_contain_text(code)
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    page.clock.run_for(60001)
    assert len(posts(calls)) == 1
    with page.expect_request('**/station-history?day=' + FETCH_DAY):
        panel.get_by_role('button', name='Retry', exact=True).click()
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'false')
    assert len(posts(calls)) == 1
    page.evaluate("""() => {window.backfillState.me=structuredClone(window.backfillState.me);
      window.remountBackfill();}""")
    expect(panel.get_by_label('Selected day', exact=True)).to_have_value(FETCH_DAY)
    page.clock.run_for(60001)
    assert len(posts(calls)) == 1
    expect(panel.locator('.station-history-fetch')).to_have_attribute('open', '')
    expect(panel.get_by_label('Day to fetch', exact=True)).to_have_value(FETCH_DAY)
    with page.expect_request('**/station-history/fetch'):
        panel.get_by_role('button', name='Fetch from vendor', exact=True).click()
    expect(panel.get_by_role('button', name='Fetch from vendor', exact=True)).to_be_disabled()
    assert len(posts(calls)) == 2
    pending[1].fulfill(json=vendor_day())
    expect(panel.locator('.power-peak.generation strong')).to_have_text('31')


@pytest.mark.parametrize('status', [401, 403])
def test_fetch_denial_hides_action_and_clears_latest_cache(browser_page, status):
    page, panel, calls, pending = open_backfill(browser_page)
    start_fetch(page, panel)
    pending[0].fulfill(status=status, json={'detail': 'vendor_auth_or_permission_denied'})
    expect(panel.locator('.station-history-fetch')).to_be_hidden()
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-peak.generation')).to_have_count(0)
    assert len(posts(calls)) == 1


@pytest.mark.parametrize('archive_state', ['BACKPRESSURE', 'EMPTY'])
def test_unsaved_vendor_day_stays_visible_and_is_not_claimed_as_archived(browser_page, archive_state):
    page, panel, calls, pending = open_backfill(browser_page)
    start_fetch(page, panel)
    result = vendor_day(archived=False, archive_state=archive_state)
    result['reason'] = 'fixture_private_archive_reason'
    if archive_state == 'EMPTY':
        result['power_curve'] = []
    pending[0].fulfill(json=result)
    expect(panel.get_by_role('status')).to_have_text('Fetched from vendor · not saved to history.')
    expect(panel.get_by_label('Selected day', exact=True)).to_have_value(FETCH_DAY)
    expect(panel.locator('select option:checked')).to_contain_text('not saved')
    expect(page.locator('.panel-snapshot-note')).not_to_contain_text('archived')
    expect(panel).not_to_contain_text('fixture_private_archive_reason')
    expect(panel).not_to_contain_text(archive_state)
    assert panel.locator('select option').evaluate_all('(items)=>items.map(n=>n.value)') == [*SAVED_DAYS, FETCH_DAY]
    if archive_state == 'BACKPRESSURE':
        expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    else:
        expect(panel.locator('.vendor-power-chart')).to_contain_text('No vendor power history yet.')
    page.evaluate("""() => {window.backfillState.me=structuredClone(window.backfillState.me);
      window.remountBackfill();}""")
    expect(panel.get_by_label('Selected day', exact=True)).to_have_value(FETCH_DAY)
    expect(panel.get_by_role('status')).to_contain_text('not saved to history')
    if archive_state == 'BACKPRESSURE':
        expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    expect(page.locator('.panel-snapshot-note')).to_have_text('Updates automatically from the collector.')
    panel.get_by_role('button', name='Saved history', exact=True).click()
    expect(panel.get_by_label('Selected day', exact=True)).to_have_value(FETCH_DAY)
    expect(panel.get_by_role('status')).to_contain_text('not saved to history')
    assert len(posts(calls)) == 1


def test_empty_archive_still_offers_explicit_fetch_and_date_bounds_block_posts(browser_page):
    page, panel, calls, pending = open_backfill(browser_page, saved_days=[])
    day, button = open_fetch(panel)
    for invalid in ('', '2019-12-31', '2020-02-01'):
        day.fill(invalid)
        button.click()
        assert posts(calls) == []
    day.fill(FETCH_DAY)
    with page.expect_request('**/station-history/fetch'):
        button.click()
    expect(button).to_be_disabled()
    pending[0].fulfill(json=vendor_day())
    expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    expect(panel.get_by_label('Archived day', exact=True)).to_have_value(FETCH_DAY)
    assert len(posts(calls)) == 1


@pytest.mark.parametrize('language', ['vi', 'en'])
@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_fetch_uses_shared_styles_and_fits_mobile_in_both_languages(browser_page, language, theme):
    page, panel, calls, _pending = open_backfill(browser_page, language=language, theme=theme)
    day, button = open_fetch(panel, language)
    day.fill(FETCH_DAY)
    for width in (1280, 390):
        page.set_viewport_size({'width': width, 'height': 1000})
        expect(day).to_be_visible()
        expect(button).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert panel.locator('.station-history-fetch .energy-history-controls').count() == 1
        assert panel.locator('.station-history-fetch [style], style').count() == 0
        field_box, button_box = day.bounding_box(), button.bounding_box()
        assert field_box['height'] >= 40 and button_box['height'] >= 40
        assert min(field_box['x'], button_box['x']) >= 0
        assert max(field_box['x'] + field_box['width'], button_box['x'] + button_box['width']) <= width
        assert (button_box['x'] >= field_box['x'] + field_box['width'] or
                button_box['y'] >= field_box['y'] + field_box['height'])
    assert posts(calls) == []
