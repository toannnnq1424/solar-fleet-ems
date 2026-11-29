"""Local receipt notifications for power/SOC charts; synthetic snapshots only."""

import pytest
from playwright.sync_api import expect
from test_station_history_recovery import open_history


def signal(page, site='fixture'):
    page.evaluate('''site=>document.dispatchEvent(new CustomEvent('solar-readings-ready',
      {detail:{type:'changes',changes:[{site_id:site,topic:'telemetry'}]}}))''', site)
    page.clock.run_for(5)


def resolve(page, watts, index=-1):
    page.evaluate('''({watts,index})=>window.reads.at(index).resolve({vendor_report:
      window.sample('2020-01-03',watts)})''', {'watts':watts,'index':index})


@pytest.mark.parametrize('page_name', ['overview','reports'])
def test_normal_power_chart_updates_on_local_source_event_without_page_render(browser_page, page_name):
    page, panel = open_history(browser_page, page_name=page_name)
    page.evaluate("window.savedHistory=document.querySelector('solar-station-history')")
    signal(page, 'OTHER')
    assert page.evaluate('window.reads.length') == 0
    signal(page)
    assert page.evaluate('window.reads.length') == 1
    resolve(page, 33000)
    expect(panel.locator('.power-peak.generation strong')).to_have_text('33')
    signal(page)
    resolve(page, 0)
    expect(panel.locator('.power-peak.generation strong')).to_have_text('0')
    assert page.evaluate("savedHistory===document.querySelector('solar-station-history')")
    assert all(path.endswith('/overview-summary') for path in page.evaluate('window.reads.map(r=>r.path)'))


def test_power_chart_keeps_history_selection_and_active_inspection_on_source_event(browser_page):
    page, panel = open_history(browser_page)
    panel.get_by_role('button', name='Saved history', exact=True).click()
    page.evaluate("window.reads[0].resolve(window.sample('2020-01-02',27000))")
    signal(page)
    assert page.evaluate('window.reads.length') == 1
    expect(panel.locator('.power-peak.generation strong')).to_have_text('27')
    panel.get_by_role('button', name='Latest', exact=True).click()
    resolve(page, 9000)
    panel.get_by_role('button', name='Data table', exact=True).click()
    page.evaluate('window.savedInspection=document.activeElement')
    signal(page)
    assert page.evaluate('window.reads.length') == 2
    assert page.evaluate('savedInspection===document.activeElement')
    page.locator('#outside').focus()
    page.clock.run_for(5)
    resolve(page, 42000)
    expect(panel.locator('.power-peak.generation strong')).to_have_text('42')
    expect(panel.locator('table')).to_contain_text('42 kW')


def test_inflight_source_events_coalesce_and_unmount_retires_reply_and_listener(browser_page):
    page, panel = open_history(browser_page)
    signal(page)
    for _ in range(8):
        signal(page)
    assert page.evaluate('window.reads.length') == 1
    resolve(page, 55000)
    page.clock.run_for(5)
    assert page.evaluate('window.reads.length') == 2
    expect(panel.locator('.power-peak.generation strong')).to_have_text('9')
    page.evaluate("window.oldHistory=document.querySelector('solar-station-history');oldHistory.remove()")
    resolve(page, 88000)
    signal(page)
    page.clock.run_for(30001)
    assert page.evaluate('window.reads.length') == 2
    assert page.evaluate("oldHistory.querySelector('.power-peak.generation strong').textContent") == '9'
