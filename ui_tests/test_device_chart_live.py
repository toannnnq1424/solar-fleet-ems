"""Mounted chart follows optional shared read cadence; isolated in-memory API."""

import pytest
from playwright.sync_api import expect
from test_energy_views_extended import open_views


def mount(browser_page, interval=60):
    page, _ = open_views(browser_page)
    page.clock.install()
    page.evaluate('''async interval=>{
      const {deviceVendorChart}=await import('/static/device-vendor-chart.js');
      const ui=window.energyUI;
      window.chartState={interval,today:'2026-10-13',value:2,requests:[],hold:false,waiting:[],code:0};
      const s=window.chartState;
      const api=async(path,body)=>{
        s.requests.push(body ? {...body} : null);
        if(s.code) throw Object.assign(new Error('Unavailable'),{status:s.code});
        if(!body) return {available:true,device_id:'D',timezone:'UTC+07:00',today:s.today,max_days:31,
          refresh_interval_seconds:s.interval,
          groups:[{id:'power',kind:'operation',label:'Power'},
            {id:'energy',kind:'energy',label:'Energy',periods:['day','week','month']}]};
        const data={device_id:'D',...body,timezone:'UTC+07:00',quality:'VENDOR_REPORTED',control_eligible:false,
          start_day:body.day,end_day:body.day,received_at:'2026-10-13T05:00:00Z',
          timestamps:[body.day+'T12:00:00+07:00'],
          series:[{id:'ac',label:'AC',unit:'kW',values:[s.value]},
            {id:'dc',label:'DC',unit:'kW',values:[10]}]};
        if(s.hold) return new Promise(resolve=>s.waiting.push(()=>resolve(data)));
        return data;
      };
      document.body.replaceChildren(deviceVendorChart({...ui,api},'D',{siteId:'S'}));
    }''', interval)
    panel = page.locator('.device-vendor-chart-panel')
    panel.get_by_role('button', name='Load chart', exact=True).click()
    expect(panel.get_by_role('button', name='Data table', exact=True)).to_be_visible()
    return page, panel


def signal(page, site='S'):
    page.evaluate('''site=>document.dispatchEvent(new CustomEvent('solar-readings-ready',
      {detail:{type:'changes',changes:[{site_id:site,topic:'telemetry'}]}}))''', site)


def reads(page):
    return page.evaluate('chartState.requests.filter(Boolean).length')


def test_live_chart_updates_zero_preserves_table_series_and_focused_date(browser_page):
    page, panel = mount(browser_page)
    panel.get_by_role('button', name='DC (kW)', exact=True).click()
    panel.get_by_role('button', name='Data table', exact=True).click()
    date = panel.get_by_label('Chart day', exact=True)
    date.focus()
    page.evaluate('window.savedDate=document.activeElement;chartState.value=0')
    for _ in range(5):
        signal(page)
    assert reads(page) == 1
    page.clock.run_for(65001)
    expect(panel.locator('tbody tr td').nth(1)).to_have_text('0 kW')
    expect(panel.get_by_role('button', name='DC (kW)', exact=True)).to_have_attribute('aria-pressed', 'false')
    expect(panel.get_by_role('columnheader')).to_have_count(2)
    expect(date).to_be_focused()
    assert page.evaluate('window.savedDate===document.activeElement')
    assert reads(page) == 2
    expect(panel.locator('.device-chart-provenance')).to_contain_text('Received 2026-10-13 12:00:00')


def test_live_chart_coalesces_inflight_signals_and_discards_after_selection(browser_page):
    page, panel = mount(browser_page)
    page.evaluate('chartState.hold=true;chartState.value=7')
    page.clock.run_for(65001)
    page.wait_for_function('chartState.waiting.length===1')
    for _ in range(8):
        signal(page)
    page.clock.run_for(120000)
    assert reads(page) == 2
    # A deliberate day change wins over the pending current-day response.
    page.evaluate('chartState.hold=false;chartState.value=3')
    panel.get_by_label('Chart day', exact=True).fill('2026-10-12')
    panel.get_by_label('Chart day', exact=True).dispatch_event('change')
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('tbody')).to_contain_text('3 kW')
    page.evaluate('chartState.waiting.shift()()')
    expect(panel.locator('tbody')).not_to_contain_text('7 kW')
    assert reads(page) == 3
    page.clock.run_for(180000)
    assert reads(page) == 3  # Historical day stays manual.


@pytest.mark.parametrize('period', ['week','month'])
def test_current_period_updates_keeps_period_choice_and_honors_slower_policy(browser_page, period):
    page, panel = mount(browser_page)
    panel.get_by_role('button', name='Energy monitoring', exact=True).click()
    picker = panel.get_by_label('Chart period', exact=True)
    picker.select_option(period)
    picker.focus()
    count = reads(page)
    page.evaluate('chartState.value=5;chartState.interval=240')
    page.clock.run_for(65001)
    assert reads(page) == count
    page.clock.run_for(245001)
    expect(picker).to_have_value(period)
    expect(picker).to_be_focused()
    assert reads(page) == count + 1
    expect(panel.locator('.device-energy-total').first).to_contain_text('5 kW')


def test_no_optional_cadence_means_no_auto_reads(browser_page):
    page, _ = mount(browser_page, None)
    page.clock.run_for(600000)
    signal(page)
    assert reads(page) == 1


def test_transient_read_failure_keeps_last_chart_and_recovers_at_cadence(browser_page):
    page, panel = mount(browser_page)
    panel.get_by_role('button', name='Data table', exact=True).click()
    panel.get_by_label('Chart day', exact=True).focus()
    page.evaluate('chartState.code=503')
    page.clock.run_for(65001)
    expect(panel.get_by_role('status')).to_have_text('Chart update unavailable. Retrying later.')
    expect(panel.locator('tbody')).to_contain_text('2 kW')
    assert reads(page) == 1
    page.evaluate('chartState.code=0;chartState.value=4')
    page.clock.run_for(65001)
    expect(panel.locator('tbody')).to_contain_text('4 kW')
    expect(panel.get_by_role('status')).to_contain_text('Auto updating')
    expect(panel.get_by_role('button', name='Retry', exact=True)).to_be_hidden()
    assert reads(page) == 2


def test_inspector_focus_is_preserved_until_blur_and_station_midnight_follows_today(browser_page):
    page, panel = mount(browser_page)
    hit = panel.get_by_role('slider', name='Inspect readings · kW', exact=True)
    hit.focus()
    page.evaluate('window.savedHit=document.activeElement;chartState.value=8')
    page.set_viewport_size({'width': 1100, 'height': 900})
    page.clock.run_for(65001)
    assert reads(page) == 2
    expect(hit).to_be_focused()
    assert page.evaluate('window.savedHit===document.activeElement')
    panel.get_by_label('Chart day', exact=True).focus()
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('tbody')).to_contain_text('8 kW')
    page.evaluate("document.activeElement.blur();chartState.today='2026-10-14';chartState.value=9")
    page.clock.run_for(65001)
    expect(panel.get_by_label('Chart day', exact=True)).to_have_value('2026-10-14')
    expect(panel.locator('tbody')).to_contain_text('9 kW')
    expect(panel.get_by_role('button', name='Next day', exact=True)).to_be_disabled()
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')


def test_authority_revocation_stops_auto_and_disconnect_discards_pending_data(browser_page):
    page, panel = mount(browser_page)
    page.evaluate('chartState.code=403')
    page.clock.run_for(65001)
    expect(panel.locator('.device-vendor-chart-content')).to_be_empty()
    count = page.evaluate('chartState.requests.length')
    page.clock.run_for(180000)
    signal(page)
    assert page.evaluate('chartState.requests.length') == count
    page.evaluate('chartState.code=0')
    panel.get_by_role('button', name='Retry', exact=True).click()
    page.evaluate('chartState.hold=true')
    page.clock.run_for(65001)
    page.wait_for_function('chartState.waiting.length===1')
    page.evaluate("window.oldChart=document.querySelector('solar-device-vendor-chart');oldChart.remove()")
    page.evaluate('chartState.waiting.shift()()')
    assert page.evaluate("oldChart.querySelector('.device-vendor-chart-content').childElementCount") == 0
    count = reads(page)
    page.clock.run_for(180000)
    signal(page)
    assert reads(page) == count
