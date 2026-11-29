"""New source receipts reach mounted read-only UI without losing user inputs.

Only owned fixtures/local GETs and synthetic scoped invalidations. No vendor
calls, credentials, writes, archives or invented measurement timestamps.
"""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect
from test_native_readings import open_native_panel
from test_panel_expansion import open_flow
from test_vendor_energy_refresh import resolve, setup


def signal(page, site='SIM-SITE-0', topic='telemetry', kind='changes'):
    page.evaluate('''packet=>document.dispatchEvent(new CustomEvent('solar-readings-ready',{detail:packet}))''',
                  {'type': kind, 'changes': [{'site_id': site, 'topic': topic}]})


def test_device_receipt_updates_native_values_without_blurring_search(browser_page):
    page, origin = browser_page
    points = [{'key': 'SIM-POWER', 'title': 'AC power', 'group_id': 'ac',
               'group': 'AC', 'value': 100, 'unit': 'W'}]
    panel = open_native_panel(browser_page, points)
    search = panel.get_by_label('Find parameters', exact=True)
    search.fill('power')
    search.focus()
    page.evaluate('window.savedSearch=document.activeElement')
    posts = []
    page.on('request', lambda r: posts.append(r.url) if r.method == 'POST' else None)
    points[0]['value'] = 235
    signal(page)
    expect(panel.locator('.native-reading-value')).to_have_text('235')
    expect(search).to_have_value('power')
    expect(search).to_be_focused()
    assert page.evaluate('window.savedSearch===document.activeElement')
    points[0]['value'] = 0
    signal(page)
    expect(panel.locator('.native-reading-value')).to_have_text('0')
    assert not posts
    assert page.request.get(origin + '/api/commands').json() == []


def test_device_summary_updates_while_period_picker_stays_focused(browser_page):
    page, origin = browser_page
    state = {'value': 1.25}

    def detail(route):
        response = route.fetch()
        body = response.json()
        now = datetime.now(timezone.utc)
        body['latest'].update(received_at=now.isoformat(),
            receipt_valid_until=(now + timedelta(minutes=5)).isoformat(), receipt_expired=False,
            reported={'serial': body['device']['vendor_id'], 'ac_kw': state['value'],
                      'periods': {'month': {'generation_kwh': state['value'] * 10}}})
        route.fulfill(response=response, json=body)

    page.route('**/api/devices/*', detail)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    panel = page.locator('.device-report-panel')
    period = panel.get_by_label('Device energy period', exact=True)
    period.select_option('month')
    period.focus()
    state['value'] = 3.5
    signal(page)
    expect(panel.locator('.device-report-power')).to_contain_text('3.5 kW')
    expect(panel.locator('.device-energy-metrics')).to_contain_text('35 kWh')
    expect(period).to_have_value('month')
    expect(period).to_be_focused()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('expanded', [False, True])
def test_flow_changes_on_scoped_receipt_without_resetting_view_or_waiting_15s(browser_page, expanded):
    page, origin = browser_page
    state, flow, panel = open_flow(page, origin)
    if not expanded:
        page.keyboard.press('Escape')
        # Collapse intentionally refreshes the rest of the overview. Measure
        # receipt updates after that navigation/render has finished.
        page.wait_for_load_state('networkidle')
    flow.get_by_role('button', name='Perspective model', exact=True).click()
    page.evaluate("window.savedFlow=document.querySelector('solar-energy-flow')")
    count = state['reads']
    signal(page, site='OTHER-SITE')
    signal(page, topic='maintenance')
    assert state['reads'] == count
    state['watts'] = 3750
    signal(page)
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('3.75 kW')
    expect(flow).to_have_attribute('data-view', 'isometric')
    assert page.evaluate("window.savedFlow===document.querySelector('solar-energy-flow')")
    state['watts'] = 0
    signal(page)
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('0 W')
    assert page.request.get(origin + '/api/commands').json() == []


def test_energy_panel_updates_on_event_while_period_button_keeps_focus(browser_page):
    page, panel = setup(browser_page)
    page.evaluate("window.energyUI.state={page:'overview',tab:'overview'};document.querySelector('.card').dataset.expanded='false'")
    month = panel.get_by_role('button', name='Month', exact=True)
    month.focus()
    signal(page, site='S')
    page.clock.run_for(5)
    assert page.evaluate('window.requests.length') == 1
    resolve(page, 42)
    expect(panel.locator('.energy-total.generation strong')).to_have_text('42')
    expect(month).to_be_focused()
    expect(month).to_have_attribute('aria-pressed','true')
    assert page.evaluate('window.originalPanel===document.querySelector(".card")')


def test_flow_restores_latest_choice_when_async_render_mounts_late(browser_page):
    from test_energy_views_extended import open_views

    page, _ = open_views(browser_page)
    page.evaluate('''async()=>{
      const {energyFlowCard}=await import('/static/energy-flow.js');
      localStorage.setItem('solar-energy-flow-view','compass');
      const ui={...window.energyUI,badge:(text,cls)=>window.energyUI.e('span',text,cls),p:(text,cls)=>window.energyUI.e('p',text,cls)};
      const card=energyFlowCard(ui,{},()=>{});
      // A user changes the old mounted view while a new render is waiting.
      localStorage.setItem('solar-energy-flow-view','isometric');
      document.body.replaceChildren(card);
    }''')
    flow = page.locator('solar-energy-flow')
    expect(flow).to_have_attribute('data-view','isometric')
    expect(flow.get_by_role('button',name='Perspective model',exact=True)).to_have_attribute('aria-pressed','true')
