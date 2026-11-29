"""Fullscreen/fallback contracts, isolated snapshots only; no vendor session."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def receipt_meta():
    now = datetime.now(timezone.utc)
    return {'quality': 'VENDOR_REPORTED', 'sources': [], 'received_at': now.isoformat(),
            'receipt_valid_until': (now + timedelta(seconds=300)).isoformat(), 'receipt_expired': False}


def open_flow(page, origin, fallback=False):
    if fallback:
        page.add_init_script("Element.prototype.requestFullscreen = async () => { throw new Error('fixture fallback'); };")
    login(page, origin, 'ui-admin')
    state = {'watts': 1250, 'fail': False, 'generator': False, 'reads': 0}

    def snapshot(route):
        state['reads'] += 1
        if state['fail']:
            route.fulfill(status=403, json={'detail': 'isolated fixture denies scope'})
            return
        response = route.fetch()
        body = response.json()
        values = {'pv_w': state['watts'], 'battery_w': -250, 'battery_soc': 80, 'grid_w': 0}
        if state['generator']:
            values['generator_w'] = 500
        body['vendor_report'] = None
        body['energy_flow'] = values | {'channels': {
            key: receipt_meta() for key in values}}
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/SIM-SITE-0/overview-summary', snapshot)
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    flow = page.locator('solar-energy-flow')
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('1.25 kW')
    page.get_by_role('button', name='Expand: Energy flow', exact=True).click()
    panel = page.locator('.energy-flow-card')
    expect(panel).to_have_attribute('data-expanded', 'true')
    return state, flow, panel


@pytest.mark.parametrize('fallback', [False, True])
def test_expanded_flow_refreshes_without_replacing_choices_and_clears_denied_scope(browser_page, fallback):
    page, origin = browser_page
    state, flow, panel = open_flow(page, origin, fallback)
    expect(flow.locator('.flow-receipt-status')).to_contain_text('Snapshot checked at')
    flow.get_by_role('button', name='Plant diagram', exact=True).click()
    flow.get_by_role('button', name='Pause motion', exact=True).click()
    flow.evaluate("el => el.dataset.identityMarker = 'retained'")
    state['watts'] = 2250
    state['generator'] = True
    page.clock.install()
    page.clock.fast_forward(16000)
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('2.25 kW')
    expect(flow.locator('.node-generator')).to_be_visible()
    expect(flow.locator('.node-generator .power-value')).to_have_text('500 W')
    expect(flow).to_have_attribute('data-identity-marker', 'retained')
    expect(flow).to_have_attribute('data-view', 'circuit')
    expect(flow.get_by_role('button', name='Resume motion', exact=True)).to_have_attribute('aria-pressed', 'true')
    expect(flow.locator('.power-branch.is-active')).to_have_count(0)
    expect(flow.locator('.flow-motion-status')).to_contain_text('vendor measurement time is unverified')
    assert flow.locator('[data-metric="pv_w"] .power-wire-track').evaluate(
        'el => getComputedStyle(el).stroke') == flow.locator('.flow-motion-status').evaluate(
        'el => getComputedStyle(el).color')
    assert flow.locator('[data-metric="pv_w"] .power-wire-motion').evaluate(
        'el => getComputedStyle(el).animationName') == 'none'
    expect(flow.locator('.flow-receipt-status')).to_have_attribute('title',
        'Snapshot retrieval time, not the vendor measurement time.')
    state['fail'] = True
    flow.get_by_role('button', name='Read latest snapshot', exact=True).click()
    expect(flow.locator('.flow-receipt-status')).to_contain_text('previous values have been cleared')
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('—')
    expect(flow.locator('.node-generator')).not_to_be_visible()
    state['fail'] = False
    state['generator'] = False
    state['watts'] = 3250
    flow.get_by_role('button', name='Read latest snapshot', exact=True).click()
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('3.25 kW')
    expect(flow.locator('.node-generator')).not_to_be_visible()
    state['watts'] = 104060
    flow.get_by_role('button', name='Read latest snapshot', exact=True).click()
    reading = flow.locator('.node-solar .power-value')
    expect(reading).to_have_text('104.06 kW')
    assert reading.locator('small').evaluate('el => getComputedStyle(el).fontSize') != reading.evaluate(
        'el => getComputedStyle(el).fontSize')
    assert reading.locator('small').bounding_box()['y'] < reading.bounding_box()['y'] + reading.bounding_box()['height']
    panel.get_by_role('button', name='Collapse: Energy flow', exact=True).click()
    expect(panel).not_to_have_attribute('data-expanded', 'true')
    assert page.request.get(origin + '/api/commands').json() == []


def test_fallback_isolates_background_traps_focus_and_restores_on_escape_or_removal(browser_page):
    page, origin = browser_page
    _, flow, panel = open_flow(page, origin, True)
    expect(panel).to_have_attribute('role', 'dialog')
    expect(panel).to_have_attribute('aria-modal', 'true')
    collapse = panel.get_by_role('button', name='Collapse: Energy flow', exact=True)
    expect(collapse).to_be_focused()
    # Close icon precedes chart controls in DOM: Shift+Tab wraps to the last node.
    page.keyboard.press('Shift+Tab')
    assert panel.evaluate('el => el.contains(document.activeElement)')
    page.keyboard.press('Tab')
    expect(collapse).to_be_focused()
    assert page.locator('[inert]').count() > 0
    page.keyboard.press('Escape')
    expect(panel).not_to_have_attribute('role', 'dialog')
    expect(page.locator('[inert]:visible')).to_have_count(0)
    expect(panel.get_by_role('button', name='Expand: Energy flow', exact=True)).to_be_focused()
    panel.get_by_role('button', name='Expand: Energy flow', exact=True).click()
    expect(panel).to_have_attribute('role', 'dialog')
    panel.evaluate('el => el.remove()')
    expect(page.locator('[inert]:visible')).to_have_count(0)
    page.goto(origin + '/#devices/main')
    expect(page.get_by_role('button', name='Detail & native readings', exact=True).first).to_be_enabled()


def test_expansion_ignores_native_fullscreen_events_and_keeps_close_reachable(browser_page):
    page, origin = browser_page
    page.add_init_script("""window.fullscreenRequests=0;
      Element.prototype.requestFullscreen=async()=>{window.fullscreenRequests++;};""")
    _, flow, panel = open_flow(page, origin)
    assert page.evaluate('window.fullscreenRequests') == 0
    expect(panel).to_have_attribute('aria-modal', 'true')
    flow.get_by_role('button', name='Plant diagram', exact=True).click()
    flow.evaluate("el=>el.dataset.identityMarker='same-card'")
    page.evaluate("document.dispatchEvent(new Event('fullscreenchange'))")
    expect(panel).to_have_attribute('data-expanded', 'true')
    for width in (1440, 390):
        page.set_viewport_size({'width': width, 'height': 700})
        bounds = panel.bounding_box()
        assert abs(bounds['x']) < 1 and abs(bounds['y']) < 1
        assert abs(bounds['width']-width) < 1
        assert abs(bounds['height']-700) < 1
        panel.evaluate('el=>el.scrollTop=el.scrollHeight')
        close = panel.get_by_role('button', name='Collapse: Energy flow', exact=True)
        assert close.evaluate("""el=>{const b=el.getBoundingClientRect();
          return b.top>=0 && b.bottom<=innerHeight &&
            el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));}""")
        expect(flow).to_have_attribute('data-identity-marker', 'same-card')
    page.keyboard.press('Escape')
    expect(panel).not_to_have_attribute('aria-modal', 'true')
    expect(page.locator('[inert]:visible')).to_have_count(0)
    assert page.evaluate('window.fullscreenRequests') == 0


def test_expanded_diagram_labels_fit_actual_stage_not_window(browser_page):
    page, origin = browser_page
    _, flow, panel = open_flow(page, origin)
    output = Path('work/qa-in-app-expansion')
    output.mkdir(parents=True, exist_ok=True)
    for width, height in ((1440, 700), (390, 800)):
        page.set_viewport_size({'width': width, 'height': height})
        for view in ('Power flow', 'Plant diagram', 'Perspective model'):
            flow.get_by_role('button', name=view, exact=True).click()
            if view == 'Power flow':
                circle = flow.locator('.node-battery').bounding_box()
                assert abs(circle['width']-circle['height']) < 1
            overflow = flow.locator('.power-node').evaluate_all("""nodes=>nodes.flatMap(node=>{
              const bounds=node.getBoundingClientRect(); if(!bounds.height) return [];
              return [...node.children].flatMap(child=>{
                const rect=child.getBoundingClientRect();
                return rect.height && (rect.top<bounds.top-1 || rect.bottom>bounds.bottom+1)
                  ? [{node:node.className, child:child.className, room:bounds.height,
                      above:bounds.top-rect.top, below:rect.bottom-bounds.bottom}] : [];
              });
            })""")
            assert not overflow, (width, height, view, overflow)
            page.screenshot(path=str(output / f'{view.replace(" ", "-")}-{width}.png'))
    panel.get_by_role('button', name='Collapse: Energy flow', exact=True).click()


@pytest.mark.parametrize('surface', ['dialog', 'journal'])
def test_device_monitor_keeps_expanded_flow_mounted(browser_page, surface):
    page, origin = browser_page
    page.add_init_script("Element.prototype.requestFullscreen = async () => { throw new Error('fixture fallback'); };")
    login(page, origin, 'ui-admin')
    watts = [1250]

    def realtime(route):
        response = route.fetch()
        body = response.json()
        body['energy_flow'] = {'pv_w': watts[0], 'channels': {'pv_w': receipt_meta()}}
        route.fulfill(response=response, json=body)

    page.route('**/api/journal/realtime/*', realtime)
    if surface == 'dialog':
        page.goto(origin + '/#devices/main')
        page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    else:
        page.goto(origin + '/#operations/main/journal')
        page.get_by_role('button', name='Equipment', exact=True).click()
    # The compact monitor intentionally keeps technical plots collapsed.
    page.locator('.device-monitor-navigation').get_by_role('button', name='Charts & diagnostics', exact=True).click()
    flow = page.locator('.device-live-monitor solar-energy-flow')
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('1.25 kW')
    page.get_by_role('button', name='Expand: Energy flow', exact=True).click()
    expect(flow.locator('.flow-receipt-status')).to_contain_text('Snapshot checked at')
    flow.evaluate("el => el.dataset.identityMarker = 'kept'")
    watts[0] = 2250
    page.clock.install()
    page.clock.fast_forward(16000)
    expect(flow.get_by_role('button', name='Solar PV', exact=True)).to_contain_text('2.25 kW')
    expect(flow).to_have_attribute('data-identity-marker', 'kept')
    page.keyboard.press('Escape')
    expect(page.locator('[inert]')).to_have_count(0)
    expect(flow).not_to_have_attribute('data-identity-marker', 'kept')
    assert page.request.get(origin + '/api/commands').json() == []
