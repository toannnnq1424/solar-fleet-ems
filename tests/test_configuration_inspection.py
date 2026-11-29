"""Synthetic settings contracts. No real network, credentials, or hardware writes."""

import copy
import json

import httpx
import pytest
from pydantic import ValidationError
from test_device_charts import setup_reader
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.adapters.goodwe_settings import (
    CACHE,
    MENU,
    PARAMETERS,
    battery_groups,
    cached_values,
    declared_range_dependency,
    functions,
    numeric_value,
    parameter_value,
)
from solar_fleet.configuration_inspection import ConfigurationInspection, SettingObservation, SettingsSection
from solar_fleet.domain import VendorError


def menu():
    return {"functionMenus": {"children": [{"functions": [
        {"translateKey": "immediate_charge", "id": "991", "address": "11"},
        {"translateKey": "stop_charging", "id": "992", "address": "11"},
        {"translateKey": "end_charge_soc", "id": "993", "address": "12", "unit": "%"},
        {"translateKey": "bat_immediate_charge_power", "id": "994", "address": "13"},
        {"translateKey": "password=SECRET_CANARY", "address": "14", "id": "995"},
    ]}]}}


def handler(calls, *, menus=None, cached=None, cabinets=None, discovery=None, reject=False):
    related_reads = 0
    def handle(req):
        nonlocal related_reads
        calls.append(req)
        if req.url.path.endswith('/relatedDevices'):
            related_reads += 1
            assert req.url.params.get('deviceType') == 'INVERTER'
            if related_reads == 1 and discovery is not None:
                return envelope(discovery)
            if related_reads > 1:  # first call is inventory discovery
                return envelope(cabinets if cabinets is not None else [{
                    "no": "7", "sn": "fixture-battery", "type": "BAT_SYS", "isConnected": True}])
        if req.url.path == MENU:
            target = json.loads(req.content)["sn"]
            assert target == "fixture-inverter"
            catalogue = copy.deepcopy(menus if menus is not None else menu())
            catalogue.setdefault("sn", target)
            return envelope(catalogue, "denied" if reject else "00000")
        if req.url.path == CACHE:
            return envelope(cached if cached is not None else {"sn": json.loads(req.content)["sn"], "data": {"12": 0, "13": 65}})
        return reply(req)
    return handle


async def discovered(client):
    adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
    await adapter.stations()
    await adapter.devices('fixture-plant')
    return adapter


@pytest.mark.asyncio
async def test_dynamic_catalogue_cache_zero_and_no_engine_eligibility():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        rows = result.sections[0].settings
        assert [row.state for row in rows] == ['action', 'action', 'cached', 'cached', 'unavailable']
        assert rows[2].value == 0 and rows[2].unit == '%'
        assert rows[3].value == 65 and rows[3].unit is None
        assert result.control_eligible is False and result.source_timestamp is None
        assert 'SECRET_CANARY' not in result.model_dump_json()
        assert 'address' not in result.model_dump_json()
        body = json.loads(next(r for r in calls if r.url.path == CACHE).content)
        assert body == {'sn': 'fixture-inverter', 'addresses': ['12', '13'], 'addrFuncMap': {'12': '993', '13': '994'}}
        assert json.loads(next(r for r in calls if r.url.path == MENU).content)['batIndex'] == '7'
        assert adapter.settings_read_permit is None
        with pytest.raises(VendorError, match='control_authority_guard_required'):
            await adapter.send(None)
        before = len(calls)
        for path in (MENU, CACHE, '/web/sems/sems-remote/api/v1/address/remote/setDeviceFunctionParameters'):
            with pytest.raises(VendorError):
                await adapter.read(path, body=body)
        for serial in ('foreign', 'fixture-logger'):
            with pytest.raises(VendorError):
                await adapter.inspect_configuration(serial)
        assert len(calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('mutation', ['identity', 'string', 'boolean', 'container', 'malformed', 'many'])
async def test_reject_invalid_configuration(mutation):
    menus = menu()
    cached = {'sn': 'fixture-inverter', 'data': {'12': 1}}
    if mutation == 'identity':
        cached['sn'] = 'foreign'
    if mutation in ('string', 'boolean', 'container'):
        cached['data']['12'] = {'string': 'token=CANARY', 'boolean': True, 'container': {'value': 4}}[mutation]
    if mutation == 'malformed':
        menus = {'functionMenus': []}
    if mutation == 'many':
        menus['functionMenus']['children'] *= 51
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, menus=menus, cached=cached, reject=mutation == 'denied'))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError):
            await adapter.inspect_configuration('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert not any('setDevice' in r.url.path for r in calls)


@pytest.mark.asyncio
async def test_missing_battery_index_is_not_invented_and_no_unadvertised_reads():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, cabinets=[{'sn': 'fixture-battery', 'type': 'BAT_SYS', 'isConnected': True}]))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        assert len(result.sections) == 1
        assert result.sections[0].reason == 'selection_missing'
        assert result.sections[0].settings == []
        assert result.reason == 'battery_index_unavailable' and result.skipped_groups == 1
        assert not any(r.url.path in (MENU, CACHE) for r in calls)


@pytest.mark.asyncio
async def test_official_nested_bank_recursive_functions_result_values():
    nested = {'functionMenus': {'children': [{'children': [{'functions': [
        {'translateKey': 'end_charge_soc', 'address': '21', 'id': '51', 'unit': '%',
         'relationFuncs': [{'translateKey': 'bat_immediate_charge_power', 'address': '22', 'id': '52', 'unit': 'kW'}]},
    ]}]}]}}
    cabinets = [{'sn': 'fixture-bank', 'type': 'BATTERY_BANK', 'relatedDevices': [
        {'sn': 'fixture-battery', 'type': 'BAT_SYS', 'isConnected': True, 'no': 3},
        {'sn': 'fixture-offline', 'type': 'BAT_SYS', 'isConnected': False, 'no': 4},
    ]}, {'sn': 'fixture-related-meter', 'type': 'SMART_METER', 'isConnected': True, 'no': 99}]
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, menus=nested,
            cabinets=cabinets, discovery=cabinets, cached={'resultValues': {'fixture-inverter': {'21': '0', '22': '12.50'}}}))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        assert len(result.sections) == 2
        assert result.sections[1].reason == 'connection_unconfirmed'
        assert result.reason == 'battery_connection_unavailable'
        assert [row.value for row in result.sections[0].settings] == [0, 12.5]
        assert [row.unit for row in result.sections[0].settings] == ['%', 'kW']
        assert result.control_eligible is False and result.source_timestamp is None
        menus_sent = [json.loads(r.content) for r in calls if r.url.path == MENU]
        assert menus_sent == [{'sn': 'fixture-inverter', 'batIndex': '3', 'menuCode': 1, 'module': 'GENERAL_FUNCTIONS'}]
        query = json.loads(next(r.content for r in calls if r.url.path == CACHE))
        assert query['addrFuncMap'] == {'21': '51', '22': '52'}


@pytest.mark.parametrize('value', ['', ' 0 ', '0%', '1,2', 'NaN', '1e3', True, [], {}, float('inf'), 10**1000])
def test_cache_numeric_rejects_unsafe_representations(value):
    with pytest.raises(VendorError):
        numeric_value(value)


@pytest.mark.parametrize('value,expected', [([], None), ([{}], None), ([{'value': None}], None),
    ([{'value': '0'}], 0), ([{'value': '12.5', 'bitAddress': '', 'dataIndex': ''}], 12.5)])
def test_official_address_value_rows(value, expected):
    assert parameter_value(value) == expected


@pytest.mark.parametrize('value', [[{'value': 1}, {'value': 2}], [3],
    [{'value': 2, 'bitAddress': 0}], [{'value': 2, 'dataIndex': '0'}],
    [{'value': 'SECRET_CANARY'}], [{'value': True}], [{'value': {'value': 2}}]])
def test_address_value_rows_reject_ambiguity_or_non_numeric(value):
    with pytest.raises(VendorError):
        parameter_value(value)


@pytest.mark.parametrize('data', [
    {'resultValues': {}}, {'resultValues': {'foreign': {'12': 1}}},
    {'resultValues': {'fixture': {}, 'foreign': {}}},
    {'resultValues': {'fixture': []}},
    {'resultValues': {'fixture': {}}, 'sn': 'foreign'},
    {'resultValues': None, 'sn': 'fixture', 'data': {'12': 99}},
    {'resultValues': {'foreign': {}}, 'sn': 'fixture', 'data': {'12': 99}},
])
def test_cache_result_identity_must_be_unambiguous(data):
    with pytest.raises(VendorError):
        cached_values(data, 'fixture')


def test_official_cache_redundant_serial_must_agree():
    assert cached_values({'sn': 'fixture', 'resultValues': {'fixture': {'12': '0'}}}, 'fixture') == {'12': '0'}
    assert cached_values({'sn': 'fixture', 'data': None, 'resultValues': {'fixture': {'12': '0'}}}, 'fixture') == {'12': '0'}


@pytest.mark.parametrize('companion', [None, {}, {'opaque': 'SECRET_CANARY'},
    {'12': 999, '13': 88}, {'sn': 'foreign', 'data': {'12': 999}}, ['opaque'], 'opaque'])
def test_official_cache_never_merges_or_interprets_companion_data(companion):
    response = {'data': companion, 'resultValues': {'fixture': {'12': '0'}}}
    original = copy.deepcopy(response)
    assert cached_values(response, 'fixture') == {'12': '0'}
    assert response == original
    for identity in [None, {}, {'foreign': {'12': '0'}}, {'fixture': {}, 'foreign': {}}]:
        wrong = {**response, 'resultValues': identity}
        with pytest.raises(VendorError):
            cached_values(wrong, 'fixture')


@pytest.mark.asyncio
async def test_official_cache_companion_is_not_a_setting_source():
    calls = []
    cached = {'data': {'12': 99, '13': 'SECRET_CANARY'},
              'resultValues': {'fixture-inverter': {'12': [{'value': '0', 'bitAddress': '', 'dataIndex': ''}]}}}
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, cached=cached))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        assert [row.value for row in result.sections[0].settings][2:4] == [0, None]
        assert result.sections[0].settings[3].state == 'unavailable'
        assert 'SECRET_CANARY' not in result.model_dump_json()
        assert result.control_eligible is False and result.source_timestamp is None
        assert adapter.settings_read_permit is None
        assert not any('setDevice' in r.url.path for r in calls)


@pytest.mark.parametrize('mutation', ['depth', 'functions', 'relation', 'children'])
def test_nested_menu_bounds_and_shapes(mutation):
    node = {'functions': []}
    if mutation == 'depth':
        for _ in range(10):
            node = {'children': [node]}
    elif mutation == 'functions':
        node = {'functions': [{}] * 201}
    elif mutation == 'relation':
        node = {'functions': [{'relationFuncs': 'bad'}]}
    else:
        node = {'children': [None]}
    with pytest.raises(VendorError):
        functions({'functionMenus': node})


def test_nested_battery_bounds_and_no_prefix_inference():
    assert battery_groups([{'type': 'SMART_METER', 'sn': 'BAT_SYS-not-a-type'}]) == []
    for rows in ([{'type': 'BATTERY_BANK', 'relatedDevices': {}}],
                 [{'type': 'BATTERY_BANK', 'relatedDevices': [None]}],
                 [{'type': 'BATTERY_BANK', 'relatedDevices': [{'type': 'BAT_SYS'}] * 9}]):
        with pytest.raises(VendorError):
            battery_groups(rows)


@pytest.mark.asyncio
@pytest.mark.parametrize('cabinets', [
    [{'sn': 'fixture-battery', 'type': 'BAT_SYS', 'isConnected': True, 'no': 7}] * 2,
    [{'sn': 'fixture-battery', 'type': 'BAT_SYS', 'isConnected': True, 'no': True}],
])
async def test_duplicate_or_boolean_selector_never_silently_routed(cabinets):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, cabinets=cabinets))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError):
            await adapter.inspect_configuration('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert not any(r.url.path in (MENU, CACHE) for r in calls)


@pytest.mark.asyncio
async def test_related_request_checks_station_type_serial_before_network():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls))) as client:
        adapter = await discovered(client)
        before = len(calls)
        correct = {'sn': 'fixture-inverter', 'deviceType': 'INVERTER', 'pwId': 'fixture-plant'}
        for key in correct:
            with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
                await adapter.read('/web/sems/sems-plant/api/equipments/fixture-inverter/relatedDevices',
                                   params={**correct, key: 'foreign'})
        assert len(calls) == before


@pytest.mark.asyncio
async def test_address_collision_not_read_missing_not_zero():
    menus = menu()
    menus['functionMenus']['children'][0]['functions'][4]['address'] = '12'
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls, menus=menus, cached={'sn': 'fixture-inverter', 'data': {}}))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        assert result.sections[0].settings[2].state == 'ambiguous'
        assert result.sections[0].settings[3].value is None
        assert json.loads(next(r for r in calls if r.url.path == CACHE).content)['addresses'] == ['13']


def inspection(serial):
    return ConfigurationInspection(serial=serial, sections=[SettingsSection(number=1, settings=[
        SettingObservation(kind='charge_end_soc', value=0.0, state='cached')])])


def test_api_auth_scope_csrf_and_no_control_side_effects(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial):
        return inspection(serial)
    adapter.inspect_configuration = read
    path = '/api/devices/sim-device/configuration-inspection'
    assert c.post(path, json={}).status_code in (401, 403)
    h = login(local, 'viewer')
    assert c.post(path, json={}).status_code == 403
    result = c.post(path, json={}, headers=h)
    assert result.status_code == 200
    assert result.json()['device_id'] == 'sim-device' and 'serial' not in result.json()
    assert result.json()['control_eligible'] is False
    h = login(local, 'other')
    assert c.post(path, json={}, headers=h).status_code in (403, 404)
    assert not ctl.store.commands()


def test_api_rejects_adapter_claiming_control_or_fresh_device_timestamp(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    h = login(local)
    for patch in ({'control_eligible': True}, {'source_timestamp': '2026-10-15T00:00:00Z'}):
        async def read(serial):
            return inspection(serial).model_copy(update=patch)
        adapter.inspect_configuration = read
        assert c.post('/api/devices/sim-device/configuration-inspection', json={}, headers=h).status_code == 409
    assert not ctl.store.commands()


def test_api_unimplemented_inspector_is_not_false_support(local, monkeypatch):
    c, ctl, _, _ = setup_reader(local, monkeypatch)
    result = c.post('/api/devices/sim-device/configuration-inspection', json={}, headers=login(local))
    assert result.status_code == 200
    assert result.json() == {'available': False, 'reason': 'adapter_feature_not_implemented', 'sections': []}
    assert not ctl.store.commands()


@pytest.mark.asyncio
@pytest.mark.parametrize('stage', [MENU, CACHE])
@pytest.mark.parametrize('code,expected', [('denied', 'request_rejected'), ('GY0429', 'rate_limited')])
async def test_group_failure_preserves_prior_results_without_retry(stage, code, expected):
    calls = []
    cabinets = [{'sn': f'fixture-battery-{index}', 'type': 'BAT_SYS', 'isConnected': True, 'no': index}
                for index in (7, 8, 9)]
    base = handler(calls, cabinets=cabinets, discovery=cabinets)
    current = None
    def selective(req):
        nonlocal current
        if req.url.path == MENU:
            current = json.loads(req.content)['batIndex']
        if current == '8' and req.url.path == stage:
            calls.append(req)
            return envelope({}, code)
        if req.url.path == MENU:
            calls.append(req)
            catalogue = menu()
            for row in catalogue['functionMenus']['children'][0]['functions']:
                row['id'] = str(int(row['id']) + 1000 * int(current))
            catalogue['sn'] = 'fixture-inverter'
            return envelope(catalogue)
        return base(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(selective)) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
        assert [s.number for s in result.sections] == [1, 2, 3]
        assert result.sections[0].settings[2].value == 0
        assert result.sections[1].reason == expected and result.sections[1].settings == []
        assert result.sections[2].state == ('read' if code == 'denied' else 'unavailable')
        assert result.sections[2].reason == (None if code == 'denied' else 'not_attempted')
        assert len([r for r in calls if r.url.path == MENU]) == (3 if code == 'denied' else 2)
        assert result.reason == 'partial_read' and result.control_eligible is False
        assert adapter.settings_read_permit is None
        assert not any('setDevice' in r.url.path for r in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('failure', ['vendor_invalid_token', 'vendor_invalid_configuration_inspection',
    'vendor_device_identity_invalid', 'unknown_secret_canary'])
async def test_integrity_auth_and_unknown_failures_never_become_partial_success(failure):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def fail(path, **kwargs):
            if path == MENU:
                raise VendorError(failure)
            return await original(path, **kwargs)
        adapter.read = fail
        with pytest.raises(VendorError, match=failure):
            await adapter.inspect_configuration('fixture-inverter')
        assert adapter.settings_read_permit is None


@pytest.mark.asyncio
async def test_route_change_after_menu_stops_cache_before_network():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def change(path, **kwargs):
            value = await original(path, **kwargs)
            if path == MENU:
                adapter.device_routes['fixture-inverter'] = ('foreign', 'INVERTER')
            return value
        adapter.read = change
        with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
            await adapter.inspect_configuration('fixture-inverter')
        assert not any(r.url.path == CACHE for r in calls)
        assert adapter.settings_read_permit is None


def test_api_all_failed_is_unavailable_and_rejects_inconsistent_groups(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    h = login(local)
    value = ConfigurationInspection(serial='sim-device', sections=[SettingsSection(
        number=1, state='unavailable', reason='request_rejected')])
    async def read(serial):
        return value.model_copy(update={'serial': serial})
    adapter.inspect_configuration = read
    path = '/api/devices/sim-device/configuration-inspection'
    response = c.post(path, json={}, headers=h)
    assert response.status_code == 200 and response.json()['available'] is False
    value.sections[0].settings = [SettingObservation(kind='charge_power', value=1.0, state='cached')]
    assert c.post(path, json={}, headers=h).status_code == 409
    assert not ctl.store.commands()


@pytest.mark.parametrize('mutation', ['binding', 'session', 'adapter', 'serial'])
def test_api_revalidates_after_io(local, monkeypatch, mutation):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    async def read(serial):
        if mutation == 'binding':
            ctl.store.put('binding', binding, {**ctl.store.get('binding', binding), 'telemetry_enabled': False})
        if mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        if mutation == 'adapter':
            ctl.adapters.clear()
        return inspection('foreign' if mutation == 'serial' else serial)
    adapter.inspect_configuration = read
    h = login(local)
    assert c.post('/api/devices/sim-device/configuration-inspection', json={}, headers=h).status_code in (401, 409)
    assert not ctl.store.commands()


SOC_KINDS = ('charge_soc_upper', 'ongrid_soc_lower', 'offgrid_soc_lower')


def soc_menu(offset=0):
    """Synthetic identities deliberately differ from native device observations."""
    catalogue = menu()
    rows = catalogue['functionMenus']['children'][0]['functions']
    rows[2].update(control=3, gain=1, range='[1,100]', rangeType=2, upperLimit='900001')
    rows[3].update(control=3, gain=1, range='[0,100]', rangeType=0)
    for index, key in enumerate(('soc_upper_limit', 'on_soc_lower', 'off_grid_soc_lower_limit')):
        rows.append({'translateKey': key, 'address': str(71 + index + offset),
                     'id': str(801 + index + offset), 'control': 3, 'gain': 1,
                     'range': '[0,100]', 'rangeType': 0 if index == 0 else 2,
                     'upperLimit': '900001', 'unit': '%', 'dataType': 'U16'})
    # A referenced function must not be fetched just to interpret a display bound.
    rows.append({'translateKey': 'PRIVATE_REFERENCE_CANARY', 'id': '900001', 'address': '97',
                 'control': 3, 'gain': 1, 'range': '[0,100]', 'rangeType': 0})
    return catalogue


def soc_handler(calls, *, menus=None, values=None):
    result = {'resultValues': {'fixture-inverter': values if values is not None else {
        '12': [{'value': 0}], '13': [{'value': 65}],
        '71': [{'value': 100}], '72': [{'value': 15}], '73': [{'value': 40}],
        '97': [{'value': 'PRIVATE_VALUE_CANARY'}],
    }}}
    base = handler(calls, menus=menus if menus is not None else soc_menu(), cached=result)
    def handle(req):
        if req.url.path == PARAMETERS:
            calls.append(req)
            return envelope(result)
        return base(req)
    return handle


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
@pytest.mark.parametrize('offset', [0, 200])
async def test_known_soc_observations_use_exact_discovered_scope_and_display_ranges(requested, offset):
    calls = []
    values = {'12': [{'value': 0}], '13': [{'value': 65}],
              **{str(71 + index + offset): [{'value': value}]
                 for index, value in enumerate((100, 15, 40))},
              '97': [{'value': 'PRIVATE_VALUE_CANARY'}]}
    async with httpx.AsyncClient(transport=httpx.MockTransport(
            soc_handler(calls, menus=soc_menu(offset), values=values))) as client:
        adapter = await discovered(client)
        before = len(calls)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read('fixture-inverter')
        reads = calls[before:]
        target = PARAMETERS if requested else CACHE
        assert [r.url.path for r in reads] == [
            '/web/sems/sems-plant/api/equipments/fixture-inverter/relatedDevices', MENU, target]
        assert json.loads(reads[1].content) == {
            'sn': 'fixture-inverter', 'batIndex': '7', 'menuCode': 1, 'module': 'GENERAL_FUNCTIONS'}
        expected = {'sn': 'fixture-inverter', 'addresses': ['12', '13', *[str(71 + i + offset) for i in range(3)]],
                    'addrFuncMap': {'12': '993', '13': '994',
                                    **{str(71 + i + offset): str(801 + i + offset) for i in range(3)}}}
        if requested:
            expected['bitAddresses'] = []
        assert json.loads(reads[2].content) == expected
        settings = result.sections[0].settings
        soc = settings[5:8]
        assert [s.kind for s in soc] == list(SOC_KINDS)
        assert [s.value for s in soc] == [100, 15, 40]
        assert [s.unit for s in soc] == ['%'] * 3
        assert [s.state for s in soc] == ['reported' if requested else 'cached'] * 3
        assert [s.range_dependency for s in soc] == ['none', 'other_setting', 'other_setting']
        assert settings[2].range_dependency == 'other_setting'
        assert settings[3].range_dependency == 'none'
        for setting in soc:
            assert [i.model_dump() for i in setting.declared_range] == [{
                'minimum': 0., 'maximum': 100., 'minimum_inclusive': True, 'maximum_inclusive': True}]
        assert result.source == ('VENDOR_REQUEST' if requested else 'VENDOR_CACHE')
        assert result.source_timestamp is None and result.control_eligible is False
        dumped = result.model_dump_json()
        assert not any(token in dumped for token in ('PRIVATE_', '900001', 'upperLimit', 'address', 'addrFuncMap'))
        assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
async def test_known_soc_zero_null_and_missing_metadata_remain_distinct(requested):
    calls, menus = [], soc_menu()
    rows = menus['functionMenus']['children'][0]['functions']
    for row in rows[5:8]:
        row.pop('rangeType')
    rows[7].pop('range')
    async with httpx.AsyncClient(transport=httpx.MockTransport(soc_handler(
            calls, menus=menus, values={'71': [{'value': 0}], '72': [{'value': None}]}))) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read('fixture-inverter')
    soc = result.sections[0].settings[5:8]
    assert [(s.value, s.state) for s in soc] == [
        (0, 'reported' if requested else 'cached'), (None, 'unavailable'), (None, 'unavailable')]
    assert [s.range_dependency for s in soc] == ['unknown'] * 3
    assert [s.declared_range[0].maximum for s in soc[:2]] == [100, 100]
    assert soc[2].declared_range is None


@pytest.mark.parametrize('value,expected', [
    (0, 'none'), (2, 'other_setting'), (None, 'unknown'), (1, 'unknown'), (-1, 'unknown'),
    (True, 'unknown'), (False, 'unknown'), ('0', 'unknown'), ('2', 'unknown'),
    (0.0, 'unknown'), (2.0, 'unknown'), ([], 'unknown'), ({}, 'unknown'),
])
def test_range_dependency_requires_recognized_integer_metadata(value, expected):
    assert declared_range_dependency({'rangeType': value, 'upperLimit': 'PRIVATE_CANARY'}) == expected
    assert declared_range_dependency({}) == 'unknown'


@pytest.mark.parametrize('kind', SOC_KINDS)
def test_shared_soc_dto_validates_numeric_values_ranges_and_states(kind):
    interval = {'minimum': 0., 'maximum': 100., 'minimum_inclusive': True, 'maximum_inclusive': True}
    setting = SettingObservation(kind=kind, value=0., state='cached', unit='%', declared_range=[interval])
    assert setting.value == 0. and setting.range_dependency == 'unknown'
    assert SettingObservation(kind=kind).value is None
    assert SettingObservation.model_validate(setting.model_dump()) == setting
    for change in ({'value': None}, {'value': True}, {'value': float('nan')}, {'value': '15'},
                   {'state': 'action'}, {'unit': 'percent'}, {'declared_range': []},
                   {'range_dependency': 'PRIVATE_REFERENCE'}, {'range_dependency': False}):
        with pytest.raises(ValidationError):
            SettingObservation.model_validate({**setting.model_dump(), **change})


@pytest.mark.asyncio
@pytest.mark.parametrize('unit', [None, '', 'percent', 'PRIVATE_UNIT_CANARY', True, [], {}])
async def test_soc_unknown_units_are_not_assumed_or_exposed(unit):
    calls, menus = [], soc_menu()
    for row in menus['functionMenus']['children'][0]['functions'][5:8]:
        row['unit'] = unit
    async with httpx.AsyncClient(transport=httpx.MockTransport(soc_handler(calls, menus=menus))) as client:
        adapter = await discovered(client)
        result = await adapter.inspect_configuration('fixture-inverter')
    soc = result.sections[0].settings[5:8]
    assert [s.unit for s in soc] == [None] * 3
    assert [s.value for s in soc] == [100, 15, 40]
    assert 'PRIVATE_' not in result.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
@pytest.mark.parametrize('mutation', ['invalid_address', 'invalid_id', 'boolean_value', 'indexed_value'])
async def test_soc_invalid_identity_or_value_fails_without_fallback(requested, mutation):
    calls, menus = [], soc_menu()
    rows = menus['functionMenus']['children'][0]['functions']
    values = {'71': [{'value': 100}]}
    if mutation in ('invalid_address', 'invalid_id'):
        rows[5]['address' if mutation == 'invalid_address' else 'id'] = 'PRIVATE_CANARY'
    elif mutation == 'boolean_value':
        values['71'] = [{'value': True}]
    else:
        values['71'] = [{'value': 100, 'dataIndex': 0}]
    async with httpx.AsyncClient(transport=httpx.MockTransport(
            soc_handler(calls, menus=menus, values=values))) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        with pytest.raises(VendorError, match='vendor_invalid_configuration_inspection'):
            await read('fixture-inverter')
        assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()
    target = PARAMETERS if requested else CACHE
    assert sum(r.url.path == target for r in calls) == (1 if mutation.endswith('value') else 0)
    assert not any(r.url.path == (CACHE if requested else PARAMETERS) or 'setDevice' in r.url.path for r in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
@pytest.mark.parametrize('mutation', [
    'address_collision', 'id_collision', 'bit_index', 'data_index', 'duplicate_kind', 'duplicate_exact',
])
async def test_soc_ambiguous_catalogue_rows_are_never_requested(requested, mutation):
    calls, menus = [], soc_menu()
    rows = menus['functionMenus']['children'][0]['functions']
    if mutation == 'address_collision':
        rows[-1]['address'] = rows[5]['address']
    elif mutation == 'id_collision':
        rows[-1]['id'] = rows[5]['id']
    elif mutation == 'duplicate_kind':
        rows.append({**rows[5], 'address': '81', 'id': '811'})
    elif mutation == 'duplicate_exact':
        rows.append(copy.deepcopy(rows[5]))
    else:
        rows[5]['bitAddress' if mutation == 'bit_index' else 'dataIndex'] = 0
    async with httpx.AsyncClient(transport=httpx.MockTransport(soc_handler(calls, menus=menus))) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read('fixture-inverter')
    setting = result.sections[0].settings[5]
    assert setting.kind == 'charge_soc_upper' and setting.state == 'ambiguous' and setting.value is None
    assert sum(row.kind == 'charge_soc_upper' for row in result.sections[0].settings) == 1
    assert result.sections[0].settings[6].value == 15
    assert result.control_eligible is False and result.source_timestamp is None
    body = json.loads(next(r.content for r in calls if r.url.path == (PARAMETERS if requested else CACHE)))
    expected = {'sn': 'fixture-inverter', 'addresses': ['12', '13', '72', '73'],
                'addrFuncMap': {'12': '993', '13': '994', '72': '802', '73': '803'}}
    if requested:
        expected['bitAddresses'] = []
    assert body == expected


def test_api_projects_soc_dependency_metadata_and_revalidates_invalid_values(local, monkeypatch):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)
    value = ConfigurationInspection(serial='sim-device', sections=[SettingsSection(number=1, settings=[
        SettingObservation(kind=kind, value=float(number), state='cached', unit='%', range_dependency='other_setting')
        for number, kind in enumerate(SOC_KINDS)])])
    async def read(serial):
        return value.model_copy(update={'serial': serial})
    adapter.inspect_configuration = read
    path = '/api/devices/sim-device/configuration-inspection'
    headers = login(local, 'viewer')
    response = client.post(path, json={}, headers=headers)
    assert response.status_code == 200
    result = response.json()
    assert [s['kind'] for s in result['sections'][0]['settings']] == list(SOC_KINDS)
    assert [s['range_dependency'] for s in result['sections'][0]['settings']] == ['other_setting'] * 3
    assert result['control_eligible'] is False and result['source_timestamp'] is None
    assert 'serial' not in result
    value.sections[0].settings[0].range_dependency = 'PRIVATE_CANARY'
    assert client.post(path, json={}, headers=headers).status_code == 409
    assert not controller.store.commands()


def test_configuration_options_follow_bound_reader_and_never_read_automatically(local, monkeypatch):
    client, ctl, adapter, binding = setup_reader(local, monkeypatch)
    path = "/api/devices/sim-device/configuration-options"
    assert client.get(path).status_code == 401
    login(local, "viewer")

    async def unsupported_stub(*args):
        pytest.fail("listing options must not contact the vendor")

    adapter.device_information = unsupported_stub
    assert client.get(path).json() == {"scopes": ["identity"], "reason": None}
    adapter.inspect_configuration = unsupported_stub
    adapter.request_configuration_read = unsupported_stub
    adapter.configuration_catalogue = unsupported_stub
    expected = ["identity", "battery", "requested", "inverter"]
    assert client.get(path).json()["scopes"] == expected
    del adapter.device_information, adapter.inspect_configuration, adapter.request_configuration_read
    del adapter.configuration_catalogue
    adapter.configuration_read_groups = ("system", "battery", "tou")
    assert client.get(path).json()["scopes"] == ["cloud-system", "cloud-battery", "cloud-tou"]

    device = ctl.store.get("device", "sim-device")
    device["metadata"]["configuration_on_parent"] = True
    ctl.store.put("device", "sim-device", device)
    assert client.get(path).json() == {"scopes": [], "reason": "adapter_feature_not_implemented"}
    current_binding = ctl.store.get("binding", binding)
    ctl.store.put("binding", binding, {**current_binding, "telemetry_enabled": False})
    assert client.get(path).json() == {"scopes": [], "reason": "vendor_connection_unavailable"}
    login(local, "other")
    assert client.get(path).status_code == 403
