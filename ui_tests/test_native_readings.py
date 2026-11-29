"""Synthetic native observations only, on an isolated outbound-blocked server."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['en', 'vi'])
def test_battery_native_labels_are_readable_and_codes_remain_optional(browser_page, language):
    page, origin = browser_page
    keys = ['soh', 'soc', 'batt_temp', 'chargecur_limit', 'discharge_current_limit']
    panel = open_native_panel(browser_page, [
        {'key': 'fixture:' + key, 'title': key, 'group_id': 'op', 'group': 'operating_param',
         'value': 0, 'unit': '%' if key in ('soh', 'soc') else '℃' if key == 'batt_temp' else 'A'}
        for key in keys
    ])
    if language == 'vi':
        page.get_by_role('button', name='Close', exact=True).click()
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        page.get_by_role('button', name='Chi tiết & thông số gốc', exact=True).first.click()
        page.get_by_role('button', name='Thông số hãng', exact=True).click()
    expected = ['Sức khỏe pin (SOH)', 'Mức pin (SOC)', 'Nhiệt độ pin', 'Giới hạn dòng sạc', 'Giới hạn dòng xả'] if language == 'vi' else [
        'Battery health (SOH)', 'Battery level (SOC)', 'Battery temperature', 'Charge current limit', 'Discharge current limit']
    expect(panel.locator('.native-reading-group > h3')).to_have_text('Thông số vận hành' if language == 'vi' else 'Operating parameters')
    expect(panel.locator('.native-reading-name b')).to_have_text(expected)
    expect(panel.locator('.native-reading-name small')).to_have_count(0)
    expect(panel.locator('.native-reading-value')).to_have_text(['0'] * 5)
    panel.get_by_label('Hiện mã kỹ thuật' if language == 'vi' else 'Show technical codes', exact=True).check()
    expect(panel.locator('.native-reading-name small')).to_have_text(['fixture:' + key for key in keys])
    assert page.request.get(origin + '/api/commands').json() == []


def open_native_panel(browser_page, points, **native_overrides):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def native(route):
        response = route.fetch()
        body = response.json()
        body['latest'] = {'samples': [], 'source': 'SIMULATOR', 'received_at': '2026-10-07T00:00:00Z',
                          'native': {'collectionTime': None, 'dataList': points, **native_overrides}}
        # Valid JSON numeric overflow exercises actual +/-Infinity after JSON.parse.
        payload = json.dumps(body).replace('"NUMERIC_OVERFLOW"', '1e400')
        payload = payload.replace('"NEGATIVE_NUMERIC_OVERFLOW"', '-1e400')
        route.fulfill(response=response, body=payload, content_type='application/json')

    page.route('**/api/devices/*', native)
    page.route('**/api/devices/*/history', lambda route: route.fulfill(json={'samples': []}))
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.get_by_role('button', name='Vendor parameters', exact=True).click()
    panel = page.locator('.native-readings')
    expect(panel).to_be_visible()
    return panel


def test_native_panel_preserves_zero_null_units_filters_and_escapes_vendor_text(browser_page):
    page, origin = browser_page
    panel = open_native_panel(browser_page, [
        {'key': 'test:ac:power', 'title': 'active_power', 'group_id': 'ac', 'group': 'ac_parameters', 'value': 0, 'unit': 'kW'},
        {'key': 'test:ac:missing', 'title': 'Missing', 'group_id': 'ac', 'group': 'ac_parameters', 'value': None, 'unit': 'V'},
        {'key': 'test:pv:p', 'title': '<img src=x onerror=alert(1)>', 'group_id': 'pv', 'group': 'PV', 'value': '1.23', 'unit': 'kW'},
    ])
    expect(panel.locator('.native-reading-group > h3')).to_have_text(['AC parameters', 'PV'])
    expect(panel.locator('.native-metric-card')).to_have_count(3)
    expect(panel.get_by_role('button', name='Grouped cards', exact=True)).to_have_attribute('aria-pressed', 'true')
    expect(panel.locator('.native-reading-value')).to_have_text(['0', '—', '1.23'])
    expect(panel.locator('.native-reading-unit')).to_have_text(['kW', 'V', 'kW'])
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('tbody tr')).to_have_count(3)
    expect(panel.locator('.native-reading-value').nth(0)).to_have_text('0')
    expect(panel.locator('.native-reading-value').nth(1)).to_have_text('—')
    expect(panel.locator('img')).to_have_count(0)
    expect(panel).to_contain_text('Active power')
    expect(panel.locator('.native-reading-name small')).to_have_count(0)
    panel.get_by_label('Show technical codes', exact=True).check()
    expect(panel.locator('.native-reading-name small')).to_have_count(3)
    panel.get_by_label('Show technical codes', exact=True).uncheck()
    panel.get_by_label('Find parameters', exact=True).fill(' ACTIVE_POWER ')
    expect(panel.locator('tbody tr')).to_have_count(1)
    panel.get_by_label('Find parameters', exact=True).fill('')
    details = panel.locator('.native-readings-details')
    expect(details).not_to_have_attribute('open', '')
    expect(details.get_by_text('Measurement time: —', exact=True)).not_to_be_visible()
    details.locator('summary').focus()
    page.keyboard.press('Enter')
    expect(details.get_by_text('Measurement time: —', exact=True)).to_be_visible()
    expect(details).to_contain_text('Source: SIMULATOR')
    expect(details).to_contain_text('Received by SolarOne:')
    expect(page.locator('.device-history circle')).to_have_count(0)
    panel.get_by_label('Parameter group', exact=True).select_option('pv')
    expect(panel.locator('tbody tr')).to_have_count(1)
    panel.get_by_label('Find parameters', exact=True).fill('missing')
    expect(panel).to_contain_text('No parameters match')
    panel.get_by_label('Parameter group', exact=True).select_option(label='All groups')
    expect(panel.locator('tbody tr')).to_have_count(1)
    panel.get_by_role('button', name='Grouped cards', exact=True).click()
    expect(panel.locator('.native-metric-card')).to_have_count(1)
    expect(panel.locator('.native-reading-value')).to_have_text('—')
    page.get_by_role('button', name='Close', exact=True).click()
    page.goto(origin + '/#operations/main/journal')
    page.get_by_role('button', name='Equipment', exact=True).click()
    expect(page.locator('.native-readings .native-metric-card')).to_have_count(3)
    assert page.request.get(origin + '/api/commands').json() == []


def test_native_groups_keep_ids_order_and_labels_without_channel_inference(browser_page):
    panel = open_native_panel(browser_page, [
        {'key': 'GoodWe:PHASE-A:value', 'title': 'Vendor measurement', 'group_id': 0, 'group': 'Native block', 'value': 0, 'unit': 'native-unit'},
        {'key': 'other:MPPT-2:value', 'title': 'Vendor measurement', 'group_id': '17', 'group': 'Native block', 'value': 1},
        {'key': 'anything:PV-3:value', 'name': 'Next native value', 'group_id': 0, 'group': 'Native block', 'value': 2},
        {'key': 'missing-group', 'title': 'No group', 'value': 3},
        {'key': 'collision', 'title': 'Reserved-looking ID', 'group_id': '__all_native_groups__', 'group': 'As returned', 'value': 4},
        {'key': '__proto__', 'title': 'Untouched label', 'group_id': '__proto__', 'group': '__proto__', 'value': 5},
    ])
    sections = panel.locator('.native-reading-group')
    assert sections.evaluate_all('(els) => els.map(el => el.dataset.groupId)') == [
        '0', '17', '', '__all_native_groups__', '__proto__',
    ]
    expect(sections.locator('h3')).to_have_text(['Native block', 'Native block', 'Ungrouped', 'As returned', '__proto__'])
    expect(sections.nth(0).locator('.native-reading-name b')).to_have_text(['Vendor measurement · Phase A', 'Next native value · PV-3'])
    expect(panel.locator('.native-reading-name small')).to_have_count(0)
    group = panel.get_by_label('Parameter group', exact=True)
    group.select_option('0')
    expect(panel.locator('.native-metric-card')).to_have_count(2)
    expect(panel.get_by_role('status')).to_have_text('2 / 6 parameters')
    panel.get_by_label('Show technical codes', exact=True).check()
    expect(panel.locator('.native-reading-name small')).to_have_text(['GoodWe:PHASE-A:value', 'anything:PV-3:value'])
    panel.get_by_label('Find parameters', exact=True).fill('phase-a')
    expect(panel.locator('.native-metric-card')).to_have_count(1)
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('tbody tr')).to_have_count(1)
    expect(panel.locator('tbody tr td').nth(2)).to_have_text('native-unit')
    expect(panel.locator('.native-reading-name b')).to_have_text('Vendor measurement · Phase A')
    panel.get_by_label('Find parameters', exact=True).fill('')
    group.select_option('17')
    expect(panel.locator('tbody tr')).to_have_count(1)
    group.select_option('')
    expect(panel.locator('.native-reading-name b')).to_have_text('No group')
    group.select_option('__all_native_groups__')
    expect(panel.locator('.native-reading-name b')).to_have_text('Reserved-looking ID')
    group.select_option(label='All groups')
    expect(panel.locator('tbody tr')).to_have_count(6)


def test_native_values_reject_nonfinite_and_preserve_supplied_precision(browser_page):
    values = [0, '0', '0.00', -12.5, '1.2300', 'Running', None, '', '   ', False, {}, [],
              'NaN', '+Infinity', '-Infinity', '1e400', 'NUMERIC_OVERFLOW', 'NEGATIVE_NUMERIC_OVERFLOW']
    expected = ['0', '0', '0.00', '-12.5', '1.2300', 'Running'] + ['—'] * 12
    panel = open_native_panel(browser_page, [
        {'key': f'native:{index}', 'title': f'Value {index}', 'group_id': 'raw', 'group': 'Raw',
         'value': value, 'unit': 'Wh'} for index, value in enumerate(values)
    ])
    expect(panel.locator('.native-reading-value')).to_have_text(expected)
    panel.get_by_role('button', name='Data table', exact=True).click()
    expect(panel.locator('.native-reading-value')).to_have_text(expected)
    expect(panel.locator('tbody tr')).to_have_count(len(values))
    expect(panel.locator('tbody tr').first.locator('td').nth(2)).to_have_text('Wh')


def test_native_vendor_text_stays_inert_in_cards_filters_and_table(browser_page):
    page, origin = browser_page
    injection = '<img src=x onerror="window.nativeInjected=true">'
    panel = open_native_panel(browser_page, [
        {'key': injection, 'title': injection, 'group_id': injection, 'group': injection,
         'value': injection, 'unit': injection},
        {'key': injection + ':code-only', 'group_id': injection, 'group': injection, 'value': 0},
    ])
    expect(panel.locator('.native-reading-name b')).to_have_text([injection, 'Unnamed parameter'])
    expect(panel.locator('.native-reading-value').first).to_have_text(injection)
    expect(panel.locator('.native-reading-unit').first).to_have_text(injection)
    panel.get_by_label('Parameter group', exact=True).select_option(injection)
    panel.get_by_label('Show technical codes', exact=True).check()
    expect(panel.locator('.native-reading-name small')).to_have_text([injection + ':code-only'])
    for view in ('Data table', 'Grouped cards'):
        panel.get_by_role('button', name=view, exact=True).click()
        expect(panel.locator('img, script, [onerror]')).to_have_count(0)
        assert page.evaluate('window.nativeInjected === undefined')
    assert page.request.get(origin + '/api/commands').json() == []


def test_native_cards_and_table_fit_mobile_with_long_vendor_fields(browser_page):
    page, _ = browser_page
    panel = open_native_panel(browser_page, [
        {'key': 'native:' + 'long-code-' * 20, 'title': 'LongVendorLabel' * 16,
         'group_id': 'opaque/17', 'group': 'LongVendorGroup' * 12,
         'value': 'LongVendorStatus' * 16, 'unit': 'NativeUnit' * 12},
        {'key': 'zero', 'title': 'Zero', 'group_id': 'opaque/17', 'group': 'LongVendorGroup' * 12, 'value': 0, 'unit': 'W'},
    ])
    panel.get_by_label('Show technical codes', exact=True).check()
    for width in (1600, 768, 430, 320):
        page.set_viewport_size({'width': width, 'height': 1000})
        for view in ('Data table', 'Grouped cards'):
            panel.get_by_role('button', name=view, exact=True).click()
            expect(panel.locator('.native-reading-value')).to_have_count(2)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
            assert panel.locator('.native-readings-content').evaluate('(el) => el.scrollWidth <= el.clientWidth + 1')
        if width <= 430:
            cards = panel.locator('.native-metric-card')
            first, second = cards.nth(0).bounding_box(), cards.nth(1).bounding_box()
            assert first and second and second['y'] > first['y']
    panel.get_by_label('Show technical codes', exact=True).uncheck()
    page.set_viewport_size({'width': 430, 'height': 1000})


def test_native_empty_snapshot_disables_filters_without_claiming_offline(browser_page):
    panel = open_native_panel(browser_page, [None, False, 'bad point', []])
    expect(panel.get_by_label('Find parameters', exact=True)).to_be_disabled()
    expect(panel.get_by_label('Parameter group', exact=True)).to_be_disabled()
    expect(panel.get_by_label('Show technical codes', exact=True)).to_be_disabled()
    expect(panel.get_by_role('status')).to_have_text('0 / 0 parameters')
    for view in ('Data table', 'Grouped cards'):
        panel.get_by_role('button', name=view, exact=True).click()
        expect(panel.locator('.empty')).to_have_text('No readings for this device yet.')
        expect(panel.locator('.native-metric-card, tbody tr')).to_have_count(0)
    expect(panel.locator('.native-readings-provenance')).not_to_be_visible()


def test_unknown_connectivity_is_not_the_same_as_missing_measurement_quality(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def summary(route):
        response = route.fetch()
        body = response.json()
        body['summary'].update(unknown_count=0, unknown_connectivity_count=6)
        body['devices'][0].update(type='SMART_METER', name=None, online=None)
        body['devices'][1].update(type='DATA_LOGGER', name=None, online=False)
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet/devices-overview*', summary)
    page.goto(origin + '/#devices/main')
    expect(page.locator('.overview-kpis .fact').filter(has_text='Connection unknown')).to_contain_text('6')
    page.get_by_label('Equipment type', exact=True).select_option('SMART_METER')
    expect(page.locator('#content tbody tr')).to_have_count(1)
    expect(page.locator('#content tbody tr').first).to_contain_text('Meter')
    expect(page.get_by_label('Equipment type', exact=True).locator('option:checked')).to_have_text('Meter')
    expect(page.locator('#content tbody tr').first).not_to_contain_text('SMART_METER')
    page.get_by_label('Equipment type', exact=True).select_option('DATA_LOGGER')
    expect(page.locator('#content tbody tr')).to_have_count(1)
    expect(page.locator('#content tbody tr').first).to_contain_text('Disconnected')


def test_provenance_shows_separate_endpoint_clocks_in_browser_locale(browser_page):
    page, _ = browser_page
    instants = [1_791_331_200, 1_791_331_320]
    panel = open_native_panel(browser_page, [],
        nativeMetadata={'sources': {
            'InverterDetail': {'collectionTime': instants[0]},
            'InverterDetailInfoNewone': {'collectionTime': instants[1]},
            'getHybridFlowgraph': {'collectionTime': None},
        }})
    panel.locator('.native-readings-details summary').click()
    formatted = page.evaluate("""times => times.map(time =>
      new Intl.DateTimeFormat(undefined, {dateStyle: 'short', timeStyle: 'short'}).format(time * 1000))
    """, instants)
    proof = panel.locator('.native-readings-provenance')
    expect(proof).to_contain_text('Inverter overview · ' + formatted[0])
    expect(proof).to_contain_text('Electrical and battery readings · ' + formatted[1])
    expect(proof).to_contain_text('Power flow · Measurement time not reported')
    expect(proof).not_to_contain_text('1970')


@pytest.mark.parametrize("device_type,label,language", [
    ("SMART_METER", "Meter monitoring", "en"),
    ("SMART_METER", "Giám sát công tơ", "vi"),
    ("COLLECTOR", "Vendor collector inventory", "en"),
    ("COLLECTOR", "Danh mục bộ thu thập của hãng", "vi"),
])
def test_equipment_monitor_distinguishes_meter_readings_from_collector_inventory(
    browser_page, device_type, label, language,
):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": 390, "height": 820})
    now = datetime.now(UTC)

    def detail(route):
        response = route.fetch()
        body = response.json()
        if "device" not in body:
            return route.fulfill(response=response)
        body["device"]["type"] = device_type
        body["latest"] = {"samples": []}
        if device_type == "SMART_METER":
            body["latest"].update(
                received_at=now.isoformat(), receipt_valid_until=(now + timedelta(minutes=5)).isoformat(),
                receipt_expired=False, reported={"serial": body["device"]["vendor_id"], "meter_ac_kw": -14.5},
            )
        else:
            body["inventory_observation"] = {
                "source": "VENDOR_INVENTORY", "source_timestamp": now.isoformat(),
                "product_code": "PRODUCT-123",
            }
        route.fulfill(response=response, json=body)

    page.route("**/api/devices/*", detail)
    page.goto(origin + "/#devices/main")
    button = "Chi tiết & thông số gốc" if language == "vi" else "Detail & native readings"
    page.get_by_role("button", name=button, exact=True).first.click()
    panel = page.locator(".device-live-monitor")
    expect(panel.get_by_role("heading", name=label, exact=True)).to_be_visible()
    if device_type == "SMART_METER":
        active_power = "Công suất tác dụng (dấu gốc)" if language == "vi" else "Active power (vendor sign)"
        expect(panel).to_contain_text(active_power)
        expect(panel).to_contain_text("-14.5 kW")
        expect(panel).not_to_contain_text("Giám sát biến tần" if language == "vi" else "Inverter monitoring")
    else:
        expect(panel).to_contain_text("PRODUCT-123")
        no_readings = "Chưa nhận số đo riêng." if language == "vi" else "No device readings received."
        expect(panel).to_contain_text(no_readings)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_logger_monitor_exposes_exact_local_read_profile_and_readings(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': 390, 'height': 820})
    observations = []
    fleet_path = '**/api/fleet'
    profile = 'goodwe-sec3000c-v06'

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for device in body['devices']:
            device['identity'].update(vendor='GoodWe', model='SEC3000C')
            device['type'] = 'DATA_LOGGER'
        route.fulfill(response=response, json=body)

    def device(route):
        response = route.fetch()
        body = response.json()
        if 'device' not in body:
            route.fulfill(response=response)
            return
        body['local_model_profile'] = profile
        body['local_model_agent_bound'] = bool(observations)
        body['local_model_readings'] = observations
        route.fulfill(response=response, json=body)

    page.route(fleet_path, fleet)
    page.route('**/api/devices/*', device)
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    panel = page.locator('.device-local-model-readings')
    expect(panel).to_contain_text('not assigned to an enabled Local Agent')
    panel.get_by_role('button', name='Open on-site read profile').click()
    expect(page.locator('.model-profile-detail')).to_contain_text('GoodWe SEC3000C')
    expect(page.get_by_role('checkbox', name='Select System PV active power', exact=True)).to_be_visible()

    pv = {
        'field_id': 'pv_power', 'name': 'System PV active power', 'name_vi': 'Công suất tác dụng PV toàn hệ thống',
        'value': 0, 'unit': 'kW', 'observed_at': '2026-11-28T01:00:00Z',
        'agent_id': 'fixture-agent', 'stale': True,
    }
    observations.extend([
        pv,
        {**pv, 'field_id': 'control_mode', 'name': 'SEC3000C control mode',
         'name_vi': 'Chế độ điều khiển SEC3000C', 'unit': None},
        {**pv, 'field_id': 'ess_reactive_power', 'name': 'System ESS reactive power',
         'name_vi': 'Công suất phản kháng lưu trữ toàn hệ thống', 'unit': None, 'value': 2},
    ])
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    expect(panel).to_contain_text('0 kW')
    expect(panel).to_contain_text('Stale reading')
    expect(panel).to_contain_text('fixture-agent')
    expect(panel).to_contain_text('Local control')
    expect(panel).to_contain_text('Unit pending confirmation from GoodWe')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    assert page.request.get(origin + '/api/commands').json() == []
