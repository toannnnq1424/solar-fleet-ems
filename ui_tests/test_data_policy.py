"""Vendor-on-demand UI uses isolated fixtures, never live accounts or databases."""
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect
from test_station_backfill import FETCH_DAY, open_backfill, open_fetch, posts, start_fetch, vendor_day

POLICY = {'mode': 'VENDOR_ON_DEMAND', 'persistent_history': False,
          'cache': {'max_bytes': 16777216, 'ttl_seconds': 600, 'max_entries': 256}}


@pytest.mark.parametrize('language,theme,width', [('vi', 'light', 390), ('en', 'dark', 390), ('vi', 'light', 1440)])
def test_policy_hides_quota_actions_and_analytics_does_not_query_deleted_history(browser_page, language, theme, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 900})
    page.route('**/policy-fixture', lambda route: route.fulfill(content_type='text/html', body='''
      <html><head><meta name="viewport" content="width=device-width,initial-scale=1">
      <link rel="stylesheet" href="/static/app.css"></head><body>
      <main class="content-wrap"><section class="card" id="policy"></section><section id="analytics"></section></main></body></html>'''))
    page.goto(origin + '/policy-fixture')
    page.evaluate('''async ({language,theme,policy}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.dataset.theme=theme;
      const {archiveCapacity}=await import('/static/archive-capacity.js');
      const {analyticsWorkspace}=await import('/static/analytics-workspace.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      const card=(title,...children)=>{const n=e('section','','card');n.append(e('h2',title),...children);return n;};
      window.policyCalls=[];
      const ui={e,div,card,p:(text,cls)=>e('p',text,cls),api:async(path,body)=>{
        window.policyCalls.push({path,body});
        if(path==='/archive/capacity')return {data_policy:policy};
        if(path.endsWith('/analytics/status'))return {archive:{state:'DISABLED',data_policy:policy,receipts_observed:0}};
        throw new Error('Unexpected fixture request');}};
      document.querySelector('#policy').append(await archiveCapacity(ui));
      document.querySelector('#analytics').append(await analyticsWorkspace(ui,'fixture'));
    }''', {'language': language, 'theme': theme, 'policy': POLICY})
    expect(page.locator('#policy')).to_contain_text('Đọc từ hãng theo nhu cầu' if language == 'vi' else 'Read from vendor on demand')
    for value in ('16 MiB', '600', '256'):
        expect(page.locator('#policy')).to_contain_text(value)
    expect(page.locator('select,input,button')).to_have_count(0)
    expect(page.locator('#analytics')).to_contain_text('Tổng quan' if language == 'vi' else 'Overview')
    assert page.evaluate('window.policyCalls') == [
        {'path': '/archive/capacity', 'body': None}, {'path': '/sites/fixture/analytics/status', 'body': None}]
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    folder = Path('work/qa-data-policy')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'{language}-{theme}-{width}.png'), full_page=True)


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_temporary_vendor_day_survives_remount_expires_without_post_or_persistence(browser_page, language):
    page, panel, calls, pending = open_backfill(browser_page, language=language)
    day, button = open_fetch(panel, language=language)
    day.fill(FETCH_DAY)
    with page.expect_request('**/station-history/fetch'):
        button.click()
    pending[0].fulfill(json=vendor_day(archived=False, archive_state='DISABLED'))
    expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    expect(panel.get_by_role('status')).to_contain_text('Dữ liệu tạm từ hãng' if language == 'vi' else 'Temporary vendor data')
    expect(panel.get_by_role('button', name='Lịch sử từ hãng' if language == 'vi' else 'Vendor history', exact=True)).to_be_visible()
    expect(panel).to_contain_text('10 phút' if language == 'vi' else '10 minutes')
    page.clock.run_for(300000)
    page.evaluate('window.remountBackfill()')
    expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    assert len(posts(calls)) == 1
    # Reads/remounts do not extend the ten-minute deadline.
    page.clock.run_for(315001)
    expect(panel.get_by_role('status')).to_contain_text('hết hạn' if language == 'vi' else 'expired')
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    assert len(posts(calls)) == 1
    stored = page.evaluate('JSON.stringify({...localStorage,...sessionStorage})')
    assert FETCH_DAY not in stored and 'power_curve' not in stored


def test_browser_history_cache_evicts_oldest_view_without_automatic_refetch(browser_page):
    page, panel, calls, pending = open_backfill(browser_page)
    for index in range(9):
        if index:
            page.evaluate('(tab)=>{window.backfillState.tab=tab;window.remountBackfill();}', 'view-' + str(index))
        start_fetch(page, panel)
        pending[index].fulfill(json=vendor_day(archived=False, archive_state='DISABLED'))
        expect(panel.locator('.power-peak.generation strong')).to_have_text('31')
    page.evaluate("window.backfillState.tab='overview';window.remountBackfill()")
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'false')
    # The shared chart preserves the empty metric-card layout. Eviction must
    # remove the old reading, never turn absence into zero or refetch it.
    expect(panel.locator('.power-peak.generation strong')).to_have_text('—')
    expect(panel.locator('.power-peak.generation strong')).not_to_have_text('31')
    assert len(posts(calls)) == 9


def test_temporary_report_copy_is_not_described_as_saved_archive(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def summary(route):
        response = route.fetch()
        route.fulfill(json={**response.json(), 'storage_mode': 'VENDOR_ON_DEMAND'})

    page.route('**/api/reports/analytics/summary?*', summary)
    page.route('**/api/reports/generate', lambda route: route.fulfill(status=201, json={
        'download_url': '/api/reports/download/temporary-fixture', 'extension': 'html', 'storage': 'TEMPORARY'}))
    page.route('**/api/reports/download/temporary-fixture', lambda route: route.fulfill(
        body='SIMULATOR REPORT', content_type='text/html', headers={'Content-Disposition': 'attachment; filename=fixture.html'}))
    page.goto(origin + '/#reports/analytics')
    expect(page.get_by_role('heading', name='Recent downloads', exact=True)).to_be_visible()
    expect(page.get_by_text('Download files to keep them.', exact=False)).to_be_visible()
    with page.expect_download():
        page.get_by_role('button', name='Generate report', exact=True).click()
    expect(page.get_by_text('File downloaded. SolarOne keeps a temporary copy', exact=False)).to_be_visible()
    expect(page.get_by_text('Report saved and downloaded.', exact=True)).to_have_count(0)
