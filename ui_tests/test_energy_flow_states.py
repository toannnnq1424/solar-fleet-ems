"""Power directions are tested on isolated fixtures, not customer observations."""

from conftest import login
from playwright.sync_api import expect


def test_flow_state_never_animates_unknown_clock_or_missing_values(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    rows = page.evaluate('''async () => {
      const {flowState} = await import('/static/energy-flow.js');
      const now = Date.parse('2026-01-01T00:00:00Z');
      const cases = [
        [2800, 'GOOD', '2026-01-01T00:01:00Z'],
        [-2800, 'GOOD', '2026-01-01T00:01:00Z'],
        [0, 'GOOD', '2026-01-01T00:01:00Z'],
        [null, 'GOOD', '2026-01-01T00:01:00Z'],
        [2800, 'GOOD', '2025-12-31T23:59:00Z'],
        [2800, 'GOOD', null],
        [2800, 'VENDOR_REPORTED', null],
        [2800, 'UNKNOWN', '2026-01-01T00:01:00Z'],
      ];
      return cases.map(([battery_w, quality, valid_until]) => flowState('battery_w', {
        battery_w, channels:{battery_w:{quality, valid_until}}
      }, now));
    }''')
    assert rows[0]['active'] and not rows[0]['reverse']
    assert rows[1]['active'] and rows[1]['reverse']
    assert rows[2]['value'] == 0 and not rows[2]['active']
    assert all(not row['active'] for row in rows[3:])
    assert all(rows[i]['value'] is None for i in (3, 4, 5, 6, 7))
    assert rows[6]['status'] == 'RECEIPT_EXPIRED'
    assert page.request.get(origin + '/api/commands').json() == []


def test_vendor_receipt_expiry_never_promotes_to_verified_measurement(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    result = page.evaluate('''async () => {
      const {flowState} = await import('/static/energy-flow.js');
      const {reportedFlow} = await import('/static/vendor-report.js');
      const now = Date.parse('2026-01-01T00:00:00Z');
      const report = {power:{pv_w:0, battery_w:-2800}, received_at:'2026-01-01T00:00:00Z',
        receipt_valid_until:'2026-01-01T00:05:00Z', source_clock:'2026-01-01T07:00:00'};
      const base = {channels:{}};
      const snapshot = reportedFlow(base, report);
      const cases = [{}, {receipt_expired:true}, {receipt_valid_until:null},
        {receipt_valid_until:'2026-01-01T00:05:00'}, {received_at:'2026-01-01T00:00:06Z'},
        {received_at:null}, {receipt_valid_until:'invalid'}];
      const canonical = {pv_w:750, channels:{pv_w:{quality:'GOOD', valid_until:'2026-01-01T00:01:00Z'}}};
      return {cases:cases.map(patch => flowState('battery_w', reportedFlow(base,{...report,...patch}),now)),
        zero:flowState('pv_w',snapshot,now), expired:flowState('battery_w',snapshot,now+300000),
        repeated:flowState('battery_w',reportedFlow(base,report),now+301000),
        preserved:reportedFlow(canonical,report), original:base};
    }''')
    assert result['cases'][0] == {'value': -2800, 'active': False, 'reverse': False, 'status': 'VENDOR_REPORTED'}
    assert all(row['value'] is None and not row['active'] for row in result['cases'][1:])
    assert result['zero']['value'] == 0
    assert result['expired']['value'] is None and result['repeated']['value'] is None
    assert result['preserved']['pv_w'] == 750
    assert result['preserved']['channels']['pv_w']['quality'] == 'GOOD'
    assert result['original'] == {'channels': {}}


def test_explicit_vendor_clock_enables_only_fresh_monitoring_motion(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    results = page.evaluate('''async () => {
      const {flowState} = await import('/static/energy-flow.js');
      const {reportedFlow} = await import('/static/vendor-report.js');
      const now = Date.parse('2026-10-10T02:00:00Z');
      const report = {power:{battery_w:-1200,pv_w:0}, received_at:'2026-10-10T02:00:00Z',
        receipt_valid_until:'2026-10-10T02:05:00Z',source_timestamp:'2026-10-10T02:00:00Z',
        source_timezone:'UTC+07:00',measurement_valid_until:'2026-10-10T02:05:00Z',measurement_fresh:true};
      const cases=[{}, {measurement_fresh:false}, {source_timestamp:null},
        {source_timestamp:'2026-10-10T02:00:06Z'}, {measurement_valid_until:'2026-10-10T01:59:00Z'},
        {receipt_expired:true}];
      return {rows:cases.map(patch=>flowState('battery_w',reportedFlow({channels:{}},{...report,...patch}),now)),
        zero:flowState('pv_w',reportedFlow({channels:{}},report),now),
        stale:flowState('battery_w',reportedFlow({channels:{}},report),now+300000)};
    }''')
    assert results['rows'][0] == {'value': -1200, 'active': True, 'reverse': True, 'status': 'VENDOR_MONITORING'}
    assert all(not row['active'] for row in results['rows'][1:])
    assert results['zero']['value'] == 0 and not results['zero']['active']
    assert not results['stale']['active']
    assert page.request.get(origin + '/api/commands').json() == []


def test_separate_scope_ports_and_travelling_arrows_without_inferred_allocation(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    result = page.evaluate('''async () => {
      const {reportedFlow} = await import('/static/vendor-report.js');
      const now=Date.now(), stamp=new Date(now).toISOString(), until=new Date(now+300000).toISOString();
      const report={power:{pv_w:180022,grid_w:8847,battery_w:-20586,load_w:209455,battery_soc:94},
        received_at:stamp, receipt_valid_until:until, source_timestamp:stamp,
        source_timezone:'UTC+07:00',measurement_valid_until:until,measurement_fresh:true};
      const flow=reportedFlow({channels:{}},report);
      return {flow};
    }''')

    def snapshot(route):
        response=route.fetch()
        body=response.json()
        body['vendor_report']=None
        body['energy_flow']=result['flow']
        route.fulfill(response=response,json=body)

    page.route('**/api/sites/SIM-SITE-0/overview-summary',snapshot)
    page.get_by_label('Plant scope',exact=True).select_option('SIM-SITE-0')
    page.goto(origin+'/#overview/main/overview')
    root=page.locator('solar-energy-flow')
    root.get_by_role('button',name='Power flow',exact=True).click()
    expect(root.get_by_role('button',name='Read latest snapshot',exact=True)).to_be_visible()
    expect(root.locator('.flow-sample-time')).to_be_visible()
    expect(root.locator('.flow-sample-time')).to_have_attribute('datetime', result['flow']['channels']['pv_w']['source_timestamp'])
    page.get_by_role('button',name='Expand: Energy flow',exact=True).click()
    expect(root).to_have_attribute('data-routing','scope-ports')
    expect(root.locator('.power-hub')).to_have_count(0)
    expect(root.locator('[data-metric="load_w"]')).not_to_have_attribute('hidden','')
    assert root.locator('[data-metric="pv_w"] .power-wire-track').get_attribute('d') == 'M300 168 V240'
    assert root.locator('[data-metric="grid_w"] .power-wire-track').get_attribute('d') == 'M168 300 H240'
    expect(root.locator('[data-metric="battery_w"]')).to_have_attribute('data-direction','reverse')
    expect(root.locator('[data-metric="grid_w"]')).to_have_attribute('data-direction','forward')
    arrow=root.locator('[data-metric="pv_w"] .power-wire-arrow')
    before=arrow.get_attribute('transform')
    page.wait_for_timeout(400)
    assert arrow.get_attribute('transform')!=before
    # Deterministic progress verifies a slow full-path traversal, not just a
    # fixed arrow with a faster dash pattern underneath it.
    movement=root.evaluate('''el => {
      const arrow=el.querySelector('[data-metric="pv_w"] .power-wire-arrow');
      const reduced=matchMedia('(prefers-reduced-motion: reduce)');
      const before=arrow.transform.baseVal.consolidate().matrix;
      const x=before.e,y=before.f;el.advanceMotion(1000);
      const after=arrow.transform.baseVal.consolidate().matrix;
      const distance=Math.hypot(after.e-x,after.f-y);
      return Math.min(distance,72-distance);
    }''')
    assert 9 < movement < 12
    root.get_by_role('button',name='Pause motion',exact=True).click()
    before=arrow.get_attribute('transform')
    page.wait_for_timeout(250)
    assert arrow.get_attribute('transform')==before
    root.get_by_role('button',name='Resume motion',exact=True).click()
    page.emulate_media(reduced_motion='reduce')
    page.wait_for_timeout(100)
    before=arrow.get_attribute('transform')
    page.wait_for_timeout(250)
    assert arrow.get_attribute('transform')==before
    assert page.request.get(origin+'/api/commands').json()==[]


def test_flow_switches_live_direction_and_drops_idle_branch(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    stamp = page.evaluate("new Date(Date.now() + 300000).toISOString()")
    power = {"pv_w": 0, "grid_w": 2983, "battery_w": -69605, "load_w": 72588}

    def snapshot(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = None
        body['energy_flow'] = {**power, 'channels': {
            key: {'quality': 'GOOD', 'valid_until': stamp} for key in power}}
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/SIM-SITE-0/overview-summary', snapshot)
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    root = page.locator('solar-energy-flow')
    root.get_by_role('button', name='Power flow', exact=True).click()
    expect(root.locator('[data-metric="pv_w"] .power-wire-track')).to_have_css('opacity', '0')
    expect(root.locator('[data-metric="battery_w"]')).to_have_attribute('data-direction', 'reverse')
    expect(root.locator('.node-solar')).to_have_css('background-image', 'none')
    expect(root.locator('.node-battery.is-transferring')).to_be_visible()
    assert root.locator('.node-battery').evaluate('node => getComputedStyle(node).backgroundImage').startswith(
        'radial-gradient(')
    root.evaluate('element => { window.originalFlow = element; }')
    power.update(battery_w=3500, grid_w=-1000)
    page.evaluate("""() => document.dispatchEvent(new CustomEvent('solar-readings-ready', {
      detail:{type:'changes',changes:[{site_id:'SIM-SITE-0',topic:'telemetry'}]}
    }))""")
    expect(root.locator('[data-metric="battery_w"]')).to_have_attribute('data-direction', 'forward')
    expect(root.locator('[data-metric="grid_w"]')).to_have_attribute('data-direction', 'reverse')
    assert root.evaluate('element => element === window.originalFlow')


def test_station_vendor_routes_follow_reported_edges_and_freshness(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.clock.install()
    now, until = page.evaluate('''() => [new Date().toISOString(), new Date(Date.now()+120000).toISOString()]''')
    report = {
        'vendor':'GoodWe', 'power':{'pv_w':0, 'battery_w':-1684, 'grid_w':2992, 'load_w':4676},
        'received_at':now, 'receipt_valid_until':until, 'source_timestamp':now,
        'measurement_valid_until':until, 'measurement_fresh':True,
        'flow_links':[{'source':'battery','target':'load'}, {'source':'grid','target':'load'},
                      {'source':'solar','target':'load'}],
    }

    def snapshot(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = report
        body['energy_flow'] = {'load_w': 9100, 'channels': {'load_w': {
            'quality': 'GOOD', 'source_timestamp': now, 'valid_until': until}}}
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/SIM-SITE-0/overview-summary', snapshot)
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    flow = page.locator('solar-energy-flow')
    flow.get_by_role('button', name='Power flow', exact=True).click()
    paths = flow.locator('.power-reported-graph [data-source]')
    expect(flow).to_have_attribute('data-routing', 'vendor-paths')
    expect(paths).to_have_count(2)
    expect(flow.locator('.node-load .power-value')).to_have_text('4.676 kW')
    expect(flow.locator('.node-battery.is-transferring')).to_be_visible()
    expect(flow.locator('.node-solar.is-transferring')).to_have_count(0)
    expect(flow.locator('.flow-reported-paths')).to_contain_text('Grid → Site load')
    expect(flow.locator('.flow-reported-paths')).to_contain_text('Battery / BMS → Site load')
    expect(flow.locator('.power-converter')).not_to_be_visible()
    expect(flow.locator('.power-reported-graph [data-source="solar"]')).to_have_count(0)
    report['power'].update(pv_w=2400, grid_w=0, battery_w=200)
    report['flow_links'] = [{'source':'solar','target':'battery'}, {'source':'battery','target':'load'}]
    flow.get_by_role('button', name='Read latest snapshot', exact=True).click()
    expect(flow.locator('.power-reported-graph [data-source="solar"][data-target="battery"]')).to_be_visible()
    expect(flow.locator('.power-reported-graph [data-source="grid"]')).to_have_count(0)
    flow.get_by_role('button', name='Plant diagram', exact=True).click()
    expect(flow).to_have_attribute('data-routing', 'scope-ports')
    expect(flow.locator('.power-converter')).to_be_visible()
    expect(flow.locator('.node-load .power-value')).to_have_text('9.1 kW')
    flow.get_by_role('button', name='Power flow', exact=True).click()
    page.clock.fast_forward(121000)
    expect(paths).to_have_count(0)
    expect(flow.locator('.node-battery.is-transferring')).to_have_count(0)
    expect(flow.locator('.flow-reported-paths')).to_contain_text('Waiting for a fresh reading')
    assert page.request.get(origin + '/api/commands').json() == []
