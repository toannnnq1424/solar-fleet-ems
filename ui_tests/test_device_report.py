"""Per-device summary presentation; isolated outbound-blocked fixture only."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


def receipt_meta(seconds=720):
    now = datetime.now(timezone.utc)
    return {'received_at': now.isoformat(), 'receipt_valid_until': (now + timedelta(seconds=seconds)).isoformat(),
            'receipt_expired': False}


def test_individual_inverter_overview_period_switch_null_and_no_physical_writes(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    def detail(route):
        response = route.fetch()
        body = response.json()
        body['latest'].update(receipt_meta())
        body['latest']['reported'] = {
            'serial': body['device']['vendor_id'], 'ac_kw': 2.75, 'pv_dc_kw': 0,
            'rated_kw': 10, 'temperature_c': None, 'source_clock': None,
            'periods': {'today': {'generation_kwh': 7.5, 'charge_kwh': 0, 'discharge_kwh': None},
                        'month': {'generation_kwh': 82, 'charge_kwh': 15, 'discharge_kwh': 9}},
        }
        route.fulfill(response=response, json=body)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    panel = page.locator('.device-report-panel')
    expect(panel).to_contain_text('2.75 kW')
    expect(panel).to_contain_text('not station totals')
    expect(panel.locator('.device-energy-metrics')).to_contain_text('7.5 kWh')
    expect(panel.locator('.device-energy-metrics .metric-copy strong').nth(1)).to_have_text('0 kWh')
    expect(panel.locator('.device-energy-metrics .metric-copy strong').nth(2)).to_have_text('—')
    panel.get_by_label('Device energy period', exact=True).select_option('month')
    expect(panel.locator('.device-energy-metrics')).to_contain_text('82 kWh')
    panel.get_by_label('Device energy period', exact=True).select_option('year')
    expect(panel).to_contain_text('No vendor data for this period.')
    for width in (1600, 1024, 430):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.get_by_role('button', name='Close', exact=True).click()
    page.goto(origin + '/#operations/main/journal')
    page.get_by_role('button', name='Equipment', exact=True).click()
    expect(page.locator('.device-report-panel')).to_contain_text('2.75 kW')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('surface', ['dialog', 'journal'])
def test_refresh_updates_all_readonly_panels_and_clears_them_on_failure(browser_page, surface):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    value, fail, requests = [17.25], [False], []

    def detail(route):
        response = route.fetch()
        body = response.json()
        body['latest'].update(receipt_meta())
        body['latest']['reported'] = {
            'serial': body['device']['vendor_id'], 'ac_kw': value[0], 'periods': {}}
        body['latest']['samples'] = [{
            'metric': 'soc_pct', 'value': value[0], 'unit': '%',
            'quality': 'GOOD', 'source_timestamp': '2026-01-01T00:00:00Z'}]
        body['latest']['native'] = {'receipt_marker': f'current-{value[0]}'}
        route.fulfill(response=response, json=body)

    def realtime(route):
        requests.append(route.request.url)
        if fail[0]:
            route.fulfill(status=403, json={'detail': 'scope denied in isolated test'})
            return
        response = route.fetch()
        body = response.json()
        body['connectivity']['firmware_version'] = f'fixture-{value[0]}'
        body['device']['last_seen'] = None
        body['parameters'] = [{'name': 'soc_pct', 'value': value[0], 'unit': '%',
                               'updated_at': '2026-01-01T00:00:00Z', 'quality': 'GOOD'}]
        route.fulfill(response=response, json=body)

    def history(route):
        # Option order changes between receipts; selection must keep its channel.
        metrics = ['soc_pct', 'retained_channel'] if value[0] == 17.25 else ['retained_channel', 'soc_pct']
        route.fulfill(json={'samples': [
            {'device_id': 'fixture-device', 'metric': metric, 'unit': '%', 'value': value[0],
             'binding_id': 'fixture-binding', 'source': 'VENDOR_CLOUD', 'quality': 'GOOD',
             'source_timestamp': '2026-01-01T00:00:00Z'} for metric in metrics]})

    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', history)
    page.route('**/api/journal/realtime/*', realtime)
    if surface == 'dialog':
        page.goto(origin + '/#devices/main')
        page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    else:
        page.goto(origin + '/#operations/main/journal')
        page.get_by_role('button', name='Equipment', exact=True).click()
    monitor = page.locator('.device-live-monitor')
    expect(monitor.locator('.device-report-current')).to_have_text('17.25 kW')
    readings = monitor.locator('.device-live-details')
    monitor.get_by_role('button', name='Charts & diagnostics', exact=True).click()
    expect(readings).to_contain_text('17.25')
    if surface == 'journal':
        expect(readings.locator('.fact').filter(has_text='Last received').locator('b')).not_to_have_text('—')
    picker = monitor.get_by_label('Observed metric', exact=True)
    picker.select_option('1')
    expect(picker.locator('option:checked')).to_contain_text('retained_channel')
    expect(monitor.locator('solar-energy-flow')).to_have_attribute('data-scope', 'device')
    monitor.get_by_role('button', name='Pause motion', exact=True).click()
    monitor.get_by_role('button', name='Table view', exact=True).click()
    value[0] = 73.5
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor.locator('.device-report-current')).to_have_text('73.5 kW')
    expect(readings).to_contain_text('73.5')
    expect(readings).not_to_contain_text('17.25')
    expect(picker.locator('option:checked')).to_contain_text('retained_channel')
    expect(picker).to_have_value('0')
    expect(monitor.locator('solar-energy-flow')).to_have_attribute('data-view', 'inverter')
    expect(monitor.get_by_role('button', name='Diagram view', exact=True)).to_have_attribute('aria-pressed', 'true')
    monitor.get_by_role('button', name='Diagram view', exact=True).click()
    expect(monitor.get_by_role('button', name='Resume motion', exact=True)).to_have_attribute('aria-pressed', 'true')
    if surface == 'dialog':
        monitor.get_by_text('Native data details', exact=True).click()
        expect(readings).to_contain_text('current-73.5')
    else:
        expect(readings).to_contain_text('fixture-73.5')
    assert len(requests) >= 2
    fail[0] = True
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor).to_contain_text('Could not refresh.')
    expect(monitor.locator('.device-live-details')).to_have_count(0)
    expect(monitor.locator('.device-report-panel')).to_have_count(0)
    fail[0] = False
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor.locator('.device-report-current')).to_have_text('73.5 kW')
    assert page.request.get(origin + '/api/commands').json() == []


def test_open_monitor_refreshes_receipts_keeps_period_and_stops_on_close(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.clock.install()
    reads = []
    power = [2.0]
    def detail(route):
        response = route.fetch()
        body = response.json()
        reads.append(route.request.url)
        body['latest'].update(receipt_meta())
        body['latest']['collection_interval_seconds'] = 300
        body['latest']['reported'] = {
            'serial': body['device']['vendor_id'], 'ac_kw': power[0], 'battery_soc_pct': 0,
            'electrical': {'consumption_w': 0, 'reported_grid_w': -3200,
                           'grid_phases': {'L1': {'voltage_v': 235}},
                           'battery2': {'bms_soc_pct': 94, 'voltage_v': 51}},
            'received_ports': {'battery2_soc': 96.5}, 'periods': {
                'month': {'generation_kwh': power[0] * 10}}}
        route.fulfill(response=response, json=body)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    monitor = page.locator('.device-live-monitor')
    expect(monitor).to_contain_text('Vendor collection: at least 5 minutes')
    expect(monitor.locator('.device-report-current')).to_have_text('2 kW')
    monitor_power = monitor.locator('.device-power-metrics').first
    expect(monitor_power).to_contain_text('Inverter-reported SOC')
    expect(monitor_power).to_contain_text('0 %')
    expect(monitor_power).to_contain_text('Battery 2 SOC')
    expect(monitor_power).to_contain_text('96.5 %')
    expect(monitor).to_contain_text('Grid power (vendor sign)')
    expect(monitor.get_by_role('cell', name='235 V', exact=True)).to_be_visible()
    expect(monitor).to_contain_text('94 %')
    monitor.get_by_label('Device energy period', exact=True).select_option('month')
    # Defocus a read-only selector so automatic refresh can safely replace cards.
    power[0] = 3.0
    page.locator('#dialog-title').click()
    # Exercise the 15-second local receipt fallback without wall-clock races.
    page.clock.run_for(15050)
    expect(monitor.locator('.device-report-current')).to_have_text('3 kW', timeout=20000)
    expect(monitor.get_by_label('Device energy period', exact=True)).to_have_value('month')
    expect(monitor.locator('.device-energy-metrics')).to_contain_text('30 kWh')
    power[0] = 4.0
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor.locator('.device-report-current')).to_have_text('4 kW')
    page.get_by_role('button', name='Close', exact=True).click()
    count = len(reads)
    page.clock.fast_forward(31000)
    assert len(reads) == count
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('hold', ['focus', 'expanded'])
def test_device_receipt_expires_without_poll_even_during_interaction(browser_page, hold):
    page, origin = browser_page
    page.add_init_script("Element.prototype.requestFullscreen = async () => { throw new Error('fixture'); };")
    login(page, origin, 'ui-admin')
    page.clock.install()
    reads = []
    meta = receipt_meta(5)
    def detail(route):
        response = route.fetch()
        body = response.json()
        reads.append(route.request.url)
        body['latest'].update(meta)
        body['latest']['reported'] = {
            'serial': body['device']['vendor_id'], 'ac_kw': 2.75, 'pv_dc_kw': 0,
            'temperature_c': 32, 'rated_kw': 10,
            'periods': {'month': {'generation_kwh': 82}}}
        route.fulfill(response=response, json=body)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    panel = page.locator('.device-report-panel')
    expect(panel.locator('.device-report-current')).to_have_text('2.75 kW')
    expect(panel.locator('.device-power-metrics')).to_contain_text('0 kW')
    period = panel.get_by_label('Device energy period', exact=True)
    period.select_option('month')
    if hold == 'focus':
        period.focus()
    else:
        panel.get_by_role('button', name='Expand: Inverter monitoring', exact=True).click()
    count = len(reads)
    page.clock.fast_forward(6000)
    expect(panel.locator('.device-report-current')).to_have_text('—')
    expect(panel.locator('.device-power-metrics .metric-copy strong').nth(0)).to_have_text('—')
    expect(panel.locator('.device-power-metrics .metric-copy strong').nth(1)).to_have_text('—')
    assert len(reads) == count
    if hold == 'expanded':
        expect(panel.locator('[data-expanded="true"]')).to_have_count(1)
        page.keyboard.press('Escape')
    else:
        expect(period).to_be_focused()
    expect(period).to_have_value('month')
    expect(panel.locator('.device-energy-metrics')).to_contain_text('82 kWh')
    expect(panel.locator('.device-report-rating')).to_contain_text('10 kW')
    expect(panel).to_contain_text('Receipt expired / invalid')
    assert page.request.get(origin + '/api/commands').json() == []


def test_equipment_receipt_expires_and_reconnects_without_timer_leak(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.clock.install()
    result = page.evaluate('''async () => {
      const {equipmentPower} = await import('/static/device-report.js');
      const ui = {e: (tag,text='',cls='') => {const e=document.createElement(tag);e.textContent=text;e.className=cls;return e;}};
      const now=Date.now(), meta={received_at:new Date(now).toISOString(), receipt_valid_until:new Date(now+3000).toISOString()};
      const node=equipmentPower(ui,{vendor_report:{ac_kw:0},vendor_receipt:meta});
      node.id='receipt-lifecycle-fixture';document.body.append(node);
      const missing=equipmentPower(ui,{vendor_report:{ac_kw:5}});
      return {fresh:node.textContent, missing:missing.textContent};
    }''')
    assert result['fresh'].startswith('0 kW') and result['missing'].startswith('—')
    assert 'expired / invalid' in result['missing']
    node = page.locator('#receipt-lifecycle-fixture')
    page.clock.fast_forward(4000)
    expect(node).to_contain_text('—')
    page.evaluate('''() => {
      const node=document.querySelector('#receipt-lifecycle-fixture');
      node.remove();node.dataset.calls='0';node.render=()=>{node.dataset.calls=String(+node.dataset.calls+1)};
      node.lastFresh=undefined;window.detachedReceiptFixture=node;
    }''')
    page.clock.fast_forward(4000)
    assert page.evaluate('window.detachedReceiptFixture.dataset.calls') == '0'
    page.evaluate('document.body.append(window.detachedReceiptFixture)')
    assert page.evaluate('window.detachedReceiptFixture.dataset.calls') == '1'
    page.clock.fast_forward(4000)
    assert page.evaluate('window.detachedReceiptFixture.dataset.calls') == '1'


def test_monitor_explains_missing_history_and_collapses_technical_rows(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    def detail(route):
        response = route.fetch()
        body = response.json()
        body['latest'].update(receipt_meta())
        body['latest']['reported'] = {'serial': body['device']['vendor_id'], 'ac_kw': 5, 'periods': {}}
        body['latest']['native'] = {'dataList': [{'key': 'fixture:ac:p', 'title': 'Power', 'value': 5, 'unit': 'kW'}]}
        route.fulfill(response=response, json=body)
    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': [
        {'metric': 'power', 'value': 5, 'unit': 'kW', 'quality': 'UNVERIFIED', 'source_timestamp': None}]}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    monitor = page.locator('.device-live-monitor')
    expect(monitor.locator('.device-report-current')).to_have_text('5 kW')
    expect(monitor.locator('.device-native-disclosure')).not_to_have_attribute('open', '')
    expect(monitor.locator('.native-readings')).not_to_be_visible()
    monitor.get_by_role('button', name='Charts & diagnostics', exact=True).click()
    expect(monitor.locator('.device-live-details')).to_be_focused()
    expect(monitor.locator('.history-availability')).to_contain_text('1 records without a valid measurement time')
    expect(monitor.locator('.device-history .measurement-plot-scroll')).not_to_be_visible()
    expect(monitor.locator('.device-mini-charts .measurement-chart')).to_have_count(0)
    expect(monitor.locator('.device-technical-disclosure')).not_to_have_attribute('open', '')
    monitor.get_by_text('Stored technical readings', exact=True).click()
    expect(monitor.locator('.device-technical-disclosure')).to_have_attribute('open', '')
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor.locator('.device-technical-disclosure')).to_have_attribute('open', '')
    monitor.get_by_role('button', name='Vendor parameters', exact=True).click()
    expect(monitor.locator('.native-readings')).to_be_focused()
    expect(monitor.locator('.native-readings')).to_contain_text('5')
    expect(monitor.locator('.device-native-disclosure')).to_have_attribute('open', '')
    monitor.get_by_role('button', name='Load latest receipt', exact=True).click()
    expect(monitor.locator('.device-native-disclosure')).to_have_attribute('open', '')
    for width in (1600, 1024, 430):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_native_pv_summary_is_not_ac_and_expires_with_receipt(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
    value, expired = [75], [False]

    def detail(route):
        response = route.fetch()
        body = response.json()
        body['latest'].update(receipt_meta(-10 if expired[0] else 720))
        body['latest']['reported'] = {'serial': body['device']['vendor_id'], 'periods': {}, 'source_clock': None}
        body['latest']['native'] = {'collectionTime': None, 'dataList': [
            {'title': 'dc_input_total_power', 'value': value[0], 'unit': 'W'},
            {'title': 'chamber_temperature', 'value': 0, 'unit': '°C'},
        ]}
        route.fulfill(response=response, json=body)

    page.route('**/api/devices/*', detail)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Chi tiết & thông số gốc' if language == 'vi' else 'Detail & native readings', exact=True).first.click()
    panel = page.locator('.device-report-panel')
    expect(panel.locator('.device-primary-reading')).to_contain_text('Đầu vào PV' if language == 'vi' else 'PV input')
    expect(panel.locator('.device-primary-reading strong')).to_have_text('0.075 kW')
    expect(panel.locator('.equipment-power-dial')).to_have_count(0)
    expect(panel.locator('.device-power-metrics strong')).to_have_text('0 °C')
    panel.get_by_label('Kỳ điện năng thiết bị' if language == 'vi' else 'Device energy period', exact=True).select_option('month')
    value[0] = 0
    page.evaluate("document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: {type: 'ready'}}))")
    expect(panel.locator('.device-primary-reading strong')).to_have_text('0 kW')
    expect(panel.get_by_label('Kỳ điện năng thiết bị' if language == 'vi' else 'Device energy period', exact=True)).to_have_value('month')
    for width in (390, 1440):
        page.set_viewport_size({'width': width, 'height': 950})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    expired[0] = True
    page.evaluate("document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: {type: 'ready'}}))")
    expect(panel.locator('.device-primary-reading')).to_have_count(0)
    expect(panel.locator('.device-power-metrics strong')).to_have_text(['—', '—'])
    assert page.request.get(origin + '/api/commands').json() == []
