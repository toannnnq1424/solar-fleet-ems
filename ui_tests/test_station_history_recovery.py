"""Synthetic mounted station history: no customer data, credentials or vendor calls."""

from pathlib import Path

import pytest
from playwright.sync_api import expect


def open_history(browser_page, language='en', theme='light', page_name='reports'):
    page, origin = browser_page
    page.route('**/station-history-fixture', lambda route: route.fulfill(
        content_type='text/html', body='''<html lang="en"><head>
        <link rel="stylesheet" href="/static/app.css"></head><body>
        <main><section class="card"><h2>Station monitoring</h2></section>
        <button id="outside">Outside chart</button></main></body></html>'''))
    page.goto(origin + '/station-history-fixture')
    page.clock.install()
    page.evaluate("""async ({language,theme,pageName}) => {
      const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
      document.documentElement.dataset.theme=theme;
      const {vendorPowerHistory}=await import('/static/vendor-power-chart.js');
      const e=(tag,text='',cls='')=>{const n=document.createElement(tag);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children);return n;};
      window.sample=(day,pv=9000)=>({day,available_dates:['2020-01-02','2020-01-01'],
        source_clock:day,source_timezone:'UTC+07:00',power_curve:[
          {timestamp:day+'T00:00:00Z',values:{pv_w:pv,load_a_w:0,battery_soc:80}}]});
      window.reads=[];
      const ui={state:{page:pageName},e,div,
        btn:(text,fn,cls)=>{const n=e('button',text,cls);n.onclick=fn;return n;},
        select:()=>e('select'),field:(text,n)=>{n.setAttribute('aria-label',text);return div('field',e('span',text),n);},
        table:(headers,rows)=>{const t=e('table');for(const row of [headers,...rows]){
          const tr=e('tr');tr.append(...row.map(v=>e('td',v)));t.append(tr);}return t;},
        api:path=>path.includes('/tariff-curve')?Promise.resolve({fetch_available:false,tariff_curve:null}):
          new Promise((resolve,reject)=>window.reads.push({path,resolve,reject}))};
      window.mountHistory=()=>vendorPowerHistory(ui,window.sample('2020-01-03'),'fixture');
      window.historyUI=ui;
      document.querySelector('.card').append(window.mountHistory());
    }""", {'language': language, 'theme': theme, 'pageName': page_name})
    return page, page.locator('.station-history-panel')


def settle(page, index, day, pv=27000):
    page.evaluate('([i,day,pv])=>window.reads[i].resolve(window.sample(day,pv))', [index, day, pv])


def test_pending_failure_retry_and_day_races_never_relabel_old_values(browser_page):
    page, panel = open_history(browser_page)
    panel.get_by_role('button', name='Saved history', exact=True).click()
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'true')
    settle(page, 0, '2020-01-02')
    expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    panel.get_by_role('button', name='Data table', exact=True).click()
    panel.get_by_label('Archived day').select_option('2020-01-01')
    expect(panel.locator('table')).to_have_count(0)
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    page.evaluate("window.reads[1].reject(new Error('Connection interrupted.'))")
    expect(panel.get_by_role('status')).to_contain_text('2020-01-01')
    expect(panel.locator('.station-history-content')).to_have_attribute('aria-busy', 'false')
    expect(panel.get_by_role('button', name='Retry', exact=True)).to_be_visible()
    panel.get_by_role('button', name='Retry', exact=True).click()
    assert page.evaluate('window.reads[2].path').endswith('?day=2020-01-01')
    # A newer day wins even if the previous retry completes later.
    panel.get_by_label('Archived day').select_option('2020-01-02')
    settle(page, 3, '2020-01-02', 31000)
    expect(panel.locator('table')).to_contain_text('31 kW')
    settle(page, 2, '2020-01-01', 19000)
    expect(panel.get_by_label('Archived day')).to_have_value('2020-01-02')
    expect(panel.locator('table')).to_contain_text('31 kW')
    expect(panel.get_by_role('button', name='Retry', exact=True)).to_be_hidden()


def test_restore_is_empty_until_archive_arrives_and_expansion_does_not_cancel_it(browser_page):
    page, panel = open_history(browser_page)
    panel.get_by_role('button', name='Saved history', exact=True).click()
    settle(page, 0, '2020-01-02')
    page.evaluate("document.querySelector('.station-history-panel').replaceWith(window.mountHistory())")
    expect(panel.locator('.vendor-power-chart')).to_have_count(0)
    page.evaluate("document.dispatchEvent(new Event('panel-expansion-change'))")
    settle(page, 1, '2020-01-02')
    expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    assert page.evaluate('window.reads.length') == 2


@pytest.mark.parametrize('status', [401, 403, 409])
def test_denial_clears_live_cache_before_return_from_archive(browser_page, status):
    page, panel = open_history(browser_page)
    panel.get_by_role('button', name='Saved history', exact=True).click()
    page.evaluate("""status=>window.reads[0].reject(Object.assign(new Error('Access denied.'),
      {status,code:status===409?'session_authority_changed':''}))""", status)
    expect(panel.get_by_role('status')).to_contain_text('Access denied.')
    panel.get_by_role('button', name='Latest', exact=True).click()
    expect(panel.locator('.power-chart-peaks')).to_have_count(0)
    expect(panel.get_by_role('button', name='Retry', exact=True)).to_be_hidden()


def test_focus_recovery_inert_visibility_and_unmount_fence(browser_page):
    page, panel = open_history(browser_page)
    panel.get_by_role('button', name='Phase breakdown', exact=True).click()
    page.clock.run_for(15001)
    assert page.evaluate('window.reads.length') == 0
    page.locator('#outside').click()
    page.clock.run_for(1)
    assert page.evaluate('window.reads.length') == 1
    # An expansion makes this chart inert while a read is pending.
    page.evaluate("""() => {document.querySelector('.card').inert=true;
      document.dispatchEvent(new Event('panel-expansion-change'));}""")
    page.evaluate("window.reads[0].resolve({vendor_report:window.sample('2020-01-03',55000)})")
    page.clock.run_for(30001)
    assert page.evaluate('window.reads.length') == 1
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    page.evaluate("""() => {document.querySelector('.card').inert=false;
      document.dispatchEvent(new Event('panel-expansion-change'));}""")
    page.clock.run_for(1)
    assert page.evaluate('window.reads.length') == 2
    page.evaluate("window.reads[1].resolve({vendor_report:window.sample('2020-01-03',33000)})")
    expect(panel.locator('.power-peak.generation strong')).to_have_text('33')
    expect(panel.get_by_role('button', name='Phase breakdown', exact=True)).to_have_attribute('aria-pressed', 'true')
    page.clock.run_for(15001)
    count = page.evaluate('window.reads.length')
    page.evaluate("document.querySelector('.station-history-panel').remove()")
    page.evaluate("window.reads.at(-1).resolve({vendor_report:window.sample('2020-01-03',77000)})")
    page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
    page.clock.run_for(30001)
    assert page.evaluate('window.reads.length') == count


def test_return_to_latest_during_pending_read_recovers_without_waiting_for_timer(browser_page):
    page, panel = open_history(browser_page)
    page.clock.run_for(15001)
    assert page.evaluate('window.reads.length') == 1
    panel.get_by_role('button', name='Saved history', exact=True).click()
    panel.get_by_role('button', name='Latest', exact=True).click()
    page.evaluate("window.reads[0].resolve({vendor_report:window.sample('2020-01-03',55000)})")
    page.clock.run_for(1)
    assert page.evaluate('window.reads.length') == 3
    page.evaluate("window.reads[2].resolve({vendor_report:window.sample('2020-01-03',33000)})")
    expect(panel.locator('.power-peak.generation strong')).to_have_text('33')
    settle(page, 1, '2020-01-02')
    expect(panel.locator('.power-peak.generation strong')).to_have_text('33')


@pytest.mark.parametrize('language', ['vi', 'en'])
@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_history_toolbar_contrast_responsive_and_selected_day(browser_page, language, theme):
    page, panel = open_history(browser_page, language, theme)
    panel.get_by_role('button', name='Lịch sử đã lưu' if language == 'vi' else 'Saved history', exact=True).click()
    settle(page, 0, '2020-01-02')
    expect(panel.locator('select')).to_have_value('2020-01-02')
    output = Path('work/qa-station-history')
    output.mkdir(parents=True, exist_ok=True)
    for width in (1280, 390):
        page.set_viewport_size({'width': width, 'height': 1000})
        selected = panel.locator('.station-history-toolbar button[aria-pressed="true"]')
        contrast = selected.evaluate("""el=>{
          const s=getComputedStyle(el),lum=c=>c.match(/[0-9.]+/g).slice(0,3).map(Number)
            .map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
            .reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
          const a=lum(s.color),b=lum(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
        }""")
        assert contrast >= 4.5
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
        assert selected.bounding_box()['height'] >= 44
        if width == 390:
            boxes = [item.bounding_box() for item in panel.locator('.station-history-toolbar button').all()]
            assert abs(boxes[0]['width'] - boxes[1]['width']) < 1
            assert abs(boxes[0]['y'] - boxes[1]['y']) < 1
        panel.screenshot(path=str(output / f'{language}-{theme}-{width}.png'))
