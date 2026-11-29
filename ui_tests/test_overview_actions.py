"""Overview presentation contracts in an isolated, outbound-blocked browser."""

from datetime import datetime, timedelta, timezone

from conftest import login
from playwright.sync_api import expect


def test_attributed_energy_is_not_duplicated_and_source_rows_are_compact(browser_page):
    page, origin = browser_page

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {
            'vendor': 'SIMULATOR', 'power': {}, 'received_at': datetime.now(timezone.utc).isoformat(),
            'daily_energy': [{'start_date': '2026-11-20', 'end_date': '2026-11-20', 'generation_kwh': 8}],
            'periods': {'today': {'distribution': {
                'ac_generation': {'status': 'REPORTED', 'total_kwh': 100, 'parts_kwh': {'load': 90, 'grid': 10}},
                'consumption': {'status': 'REPORTED', 'total_kwh': 150, 'parts_kwh': {'pv_storage': 90, 'grid': 60}},
            }}},
        }
        body['history_gaps'] = [{'active': False}]
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/telemetry-timeseries?*', lambda route: route.fulfill(json={'samples': [
        {'source_timestamp': '2026-11-28T05:00:00+07:00', 'value': 1, 'unit': 'W'},
        {'source_timestamp': '2026-11-28T06:00:00+07:00', 'value': 1000, 'unit': 'W'},
    ]}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    expect(page.locator('[data-distribution="ac_generation"]')).to_have_count(1)
    expect(page.locator('[data-distribution="consumption"]')).to_have_count(1)
    expect(page.locator('.dashboard-usage')).to_have_count(0)
    expect(page.locator('.dashboard-summary-stack .dashboard-chart')).to_have_count(0)
    expect(page.locator('.dashboard-summary-stack .dashboard-plant-status')).to_be_visible()
    expect(page.locator('.dashboard-chart .chart-point')).to_have_count(2)
    assert page.locator('.overview-provenance').evaluate_all('els=>els.every(el=>getComputedStyle(el).paddingTop==="0px")')
    for width in (1600, 1126, 860, 430):
        page.set_viewport_size({'width': width, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert page.locator('.site-masthead > .plant-workspace-nav').evaluate(
            'el => getComputedStyle(el).borderBlockStartWidth') == '0px'
        assert page.locator('.dashboard-summary-stack .site-metric-group + .site-metric-group').evaluate(
            'el => getComputedStyle(el).borderBlockStartWidth') == '0px'
        assert page.locator('.dashboard-status > .fact').first.evaluate(
            'el => getComputedStyle(el).borderBlockEndWidth') == '0px'
        expect(page.locator('.plant-workspace-nav [aria-selected=true]')).to_be_visible()
        flow = page.locator('.dashboard-flow').bounding_box()
        series = page.locator('.dashboard-summary-stack').bounding_box()
        chart = page.locator('.dashboard-chart').bounding_box()
        trends = page.locator('.plant-trends').bounding_box()
        totals = page.locator('.dashboard-analysis .dashboard-energy').bounding_box()
        assert trends['y'] >= max(flow['y'] + flow['height'], series['y'] + series['height']) - 1
        assert page.locator('.dashboard-flow .power-flow-stage').bounding_box()['width'] <= 441
        assert trends['y'] < page.locator('.dashboard-equipment').bounding_box()['y']
        if page.locator('.site-dashboard-grid').bounding_box()['width'] < 880:
            assert abs(flow['width'] - chart['width']) < 2
            assert totals['y'] >= trends['y'] + trends['height'] - 1
        else:
            assert abs(flow['y'] - series['y']) < 2
            assert abs(flow['x'] - trends['x']) < 2
            assert abs(series['x'] - totals['x']) < 2
            assert abs(trends['y'] - totals['y']) < 2
    tabs = page.get_by_role('tablist', name='Operating history')
    power = tabs.get_by_role('tab', name='Power', exact=True)
    power.focus()
    power.press('ArrowRight')
    expect(tabs.get_by_role('tab', name='Energy', exact=True)).to_be_focused()
    expect(page.locator('.dashboard-chart')).to_be_hidden()
    expect(page.locator('.dashboard-energy-history')).to_be_visible()
    chart = page.locator('.dashboard-energy-history .daily-energy-chart')
    expect(chart).to_be_visible()
    page.wait_for_function("""() => {
      const panel = document.querySelector('.dashboard-energy-history');
      const chart = panel?.querySelector('.daily-energy-chart');
      const bar = panel?.querySelector('.energy-bar.generation');
      const key = panel?.querySelector('.calendar-chart-legend .generation');
      return !!chart && !!bar && !!key &&
        Math.abs(chart.viewBox.baseVal.width - chart.getBoundingClientRect().width) < 2 &&
        getComputedStyle(bar).fill === getComputedStyle(key, '::before').backgroundColor;
    }""", timeout=5000)
    expect(page.locator('.dashboard-energy-history .energy-total')).to_have_count(1)
    expect(page.locator('.dashboard-energy-history')).to_contain_text('Readings unavailable for')
    page.keyboard.press('End')
    expect(tabs.get_by_role('tab', name='Heatmap', exact=True)).to_be_focused()
    expect(page.locator('.energy-calendar-grid')).to_be_visible()
    page.goto(origin + '/#overview/main/data')
    expect(tabs.get_by_role('tab', name='Heatmap', exact=True)).to_have_attribute('aria-selected', 'true')
    expect(page.locator('.energy-calendar-grid')).to_be_visible()


def test_overview_inline_actions_periods_and_compact_missing_history(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {
            'vendor': 'SIMULATOR', 'power': {}, 'received_at': now.isoformat(),
            'receipt_valid_until': (now + timedelta(seconds=120)).isoformat(),
            'receipt_expired': False,
            'periods': {
                'today': {'generation_kwh': 0, 'consumption_kwh': 17},
                'month': {'generation_kwh': 250, 'consumption_kwh': 600},
                'year': {'generation_kwh': 1000, 'consumption_kwh': None},
            },
        }
        body['comparison_yield_load'] = {}
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/sites/*/telemetry-timeseries?*', lambda route: route.fulfill(
        json={'samples': [], 'reason': 'AMBIGUOUS_SOURCE'}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    initial_url = page.url
    chart = page.locator('.dashboard-chart')
    expect(chart).to_contain_text('A representative measurement source is required')
    expect(chart.locator('svg.measurement-chart')).to_have_count(0)
    energy = page.locator('.dashboard-energy')
    assert abs(chart.bounding_box()['width'] - energy.bounding_box()['width']) < 2
    expect(energy).to_contain_text('0 kWh')
    energy.get_by_role('button', name='Month', exact=True).click()
    expect(energy).to_contain_text('250 kWh')
    expect(energy).to_contain_text('600 kWh')
    energy.get_by_role('button', name='Year', exact=True).click()
    expect(energy).to_contain_text('1,000 kWh')
    expect(energy).to_contain_text('No aggregate for this period')
    actions = page.locator('.dashboard-actions')
    expect(actions).to_be_hidden()
    page.locator('.dashboard-supporting > summary').press('Enter')
    actions.get_by_role('button', name='Schedules', exact=True).click()
    expect(actions).to_contain_text('Schedules saved in SolarOne')
    actions.get_by_role('button', name='Checks', exact=True).click()
    expect(actions).to_contain_text('Recorded attestations')
    actions.get_by_role('button', name='Controls', exact=True).click()
    expect(actions.get_by_label('Device to inspect')).to_be_visible()
    expect(actions.get_by_label('Action to inspect')).to_be_visible()
    expect(actions.locator('.overview-control-state')).to_contain_text('Control capability')
    assert page.url == initial_url
    actions.get_by_role('button', name='Inspect device controls', exact=True).click()
    expect(page.get_by_role('dialog')).to_be_visible()
    assert page.url == initial_url
    page.get_by_role('dialog').get_by_role('button', name='Close', exact=True).click()
    assert page.request.get(origin + '/api/commands').json() == []
    expect(page.locator('.overview-cloud-receipt')).to_contain_text('Recently received')
    actions.get_by_role('button', name='Schedules', exact=True).click()
    # Invoke the existing render path with new API data, retaining only UI choices.
    with page.expect_response('**/api/sites/SIM-SITE-0/overview-summary'):
        page.get_by_role('tab', name='Overview', exact=True).click()
    expect(actions.get_by_role('button', name='Schedules', exact=True)).to_have_attribute('aria-pressed', 'true')
    expect(energy.get_by_role('button', name='Year', exact=True)).to_have_attribute('aria-pressed', 'true')
    page.clock.install()
    page.clock.fast_forward(121000)
    expect(page.locator('.overview-cloud-receipt')).to_contain_text('Receipt expired')
    for width in (1600, 1024, 430):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.set_viewport_size({'width': 1600, 'height': 1000})
    assert chart.bounding_box()['height'] < 430
    assert page.locator('.dashboard-equipment').bounding_box()['width'] > 600


def test_inline_control_error_is_retryable_without_navigation(browser_page):
    page, origin = browser_page
    page.route('**/api/control/device-state/*', lambda route: route.fulfill(
        status=503, json={'detail': 'fixture_control_unavailable'}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    initial_url = page.url
    page.locator('.dashboard-supporting > summary').press('Enter')
    preview = page.locator('.overview-control-preview')
    expect(preview).to_contain_text('Could not complete the action.')
    expect(preview).not_to_contain_text('fixture_control_unavailable')
    expect(preview.get_by_role('button', name='Retry', exact=True)).to_be_visible()
    page.unroute('**/api/control/device-state/*')
    preview.get_by_role('button', name='Retry', exact=True).click()
    expect(preview.get_by_label('Action to inspect')).to_be_visible()
    assert page.url == initial_url
    assert page.request.get(origin + '/api/commands').json() == []


def test_history_pressure_warning_does_not_claim_live_refresh_failed(browser_page):
    page, origin = browser_page

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['history_gaps'] = [{'reason': 'archive_capacity_exceeded', 'skipped_receipts': 3}]
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    page.route('**/api/readings/refresh', lambda route: route.fulfill(
        json={'state': 'UPDATED_HISTORY_PAUSED', 'updated': 1}))
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    page.get_by_text('History has recording gaps', exact=True).click()
    expect(page.locator('.overview-provenance')).to_contain_text('Latest readings still update')
    page.get_by_role('button', name='Fetch latest readings', exact=True).click()
    expect(page.get_by_text('Latest readings updated. Historical archiving is paused because its storage budget is full.', exact=True)).to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []


def test_overview_failed_reads_are_not_empty_success_and_weather_explains_prerequisite(browser_page):
    page, origin = browser_page
    page.route('**/api/sites/*/telemetry-timeseries?*', lambda route: route.fulfill(
        status=503, json={'detail': 'fixture_measurements_unavailable'}))
    page.route('**/api/sites/*/diagnostics-checklist', lambda route: route.fulfill(
        status=503, json={'detail': 'fixture_checks_unavailable'}))

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['weather'] = {'status': 'no_coordinates'}
        body['recent_commands'] = []
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    page.locator('.dashboard-supporting > summary').press('Enter')
    chart = page.locator('.dashboard-chart')
    expect(chart).to_contain_text('Measurements unavailable.')
    expect(chart.get_by_role('button', name='Retry', exact=True)).to_be_visible()
    expect(chart).not_to_contain_text('fixture_measurements_unavailable')
    expect(page.locator('.overview-history-empty')).to_have_count(0)
    page.locator('.dashboard-flow-weather').press('Enter')
    expect(page.get_by_role('dialog', name='Site weather')).to_contain_text('Plant coordinates are required')
    expect(page.get_by_role('button', name='Add coordinates', exact=True)).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('.dashboard-commands')).to_contain_text('No commands in this plant')
    actions = page.locator('.dashboard-actions')
    actions.get_by_role('button', name='Checks', exact=True).click()
    expect(actions).to_contain_text('Could not complete the action.')
    expect(actions).not_to_contain_text('fixture_checks_unavailable')
    expect(actions).not_to_contain_text('Recorded attestations')
    assert page.request.get(origin + '/api/commands').json() == []


def test_overview_weather_keeps_real_zero_source_and_stale_warning(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    hours = [
        {"hour": (now + timedelta(hours=offset)).strftime("%Y-%m-%dT%H:%M"),
         "temperature_c": 0 if offset == 1 else offset}
        for offset in range(1, 6)
    ]

    def overview(route):
        response = route.fetch()
        body = response.json()
        body['weather'] = {'status': 'ok', 'temperature_c': 0, 'humidity_pct': 0,
                           'wind_speed_ms': 0, 'condition': 'SIMULATOR weather',
                           'hourly_forecast': hours,
                           'meta': {'source': 'SIMULATOR provider', 'stale': True, 'timezone': 'GMT',
                                    'fetched_at': '2026-10-09T00:00:00Z'}}
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    page.set_viewport_size({'width': 390, 'height': 800})
    trigger = page.locator('.dashboard-flow-weather')
    weather = page.get_by_role('dialog', name='Site weather')
    expect(weather).not_to_be_visible()
    trigger.press('Enter')
    expect(trigger).to_have_attribute('aria-expanded', 'true')
    for value in ('0 °C', '0 %', '0 m/s', 'SIMULATOR provider', 'Stale weather snapshot'):
        expect(weather).to_contain_text(value)
    expect(weather.locator('.site-weather-hours b')).to_have_text(['0 °C', '2 °C', '3 °C', '4 °C'])
    box = weather.bounding_box()
    assert box['x'] >= 0 and box['x'] + box['width'] <= 391
    page.keyboard.press('Escape')
    expect(weather).not_to_be_visible()
    expect(trigger).to_be_focused()
