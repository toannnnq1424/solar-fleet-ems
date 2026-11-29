"""Explicit read requests: isolated responses, never hardware or cache readback."""

import asyncio
import copy
import json

import httpx
import pytest
from test_configuration_inspection import discovered, handler, menu
from test_device_charts import setup_reader
from test_goodwe_plus import envelope
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_settings import CACHE, MENU, PARAMETERS
from solar_fleet.configuration_inspection import ConfigurationInspection, SettingObservation, SettingsSection
from solar_fleet.domain import VendorError


def requested_handler(calls, *, result=None, code='00000', menus=None):
    base = handler(calls, menus=menus)
    def handle(req):
        if req.url.path == PARAMETERS:
            calls.append(req)
            assert json.loads(req.content) == {
                'sn': 'fixture-inverter', 'addresses': ['12', '13'],
                'addrFuncMap': {'12': '993', '13': '994'}, 'bitAddresses': [],
            }
            return envelope(result if result is not None else {
                'resultValues': {'fixture-inverter': {'12': [{'value': 0}], '13': [{'value': 65}]}},
                'data': {'password': 'SECRET_CANARY'},
            }, code)
        assert req.url.path != CACHE
        return base(req)
    return handle


@pytest.mark.asyncio
async def test_requested_values_have_distinct_provenance_and_no_cache_or_command():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls))) as client:
        adapter = await discovered(client)
        result = await adapter.request_configuration_read('fixture-inverter')
        assert result.source == 'VENDOR_REQUEST'
        assert result.source_timestamp is None and not result.control_eligible
        assert [s.state for s in result.sections[0].settings] == [
            'action', 'action', 'reported', 'reported', 'unavailable']
        assert result.sections[0].settings[2].value == 0
        assert result.sections[0].settings[3].unit is None
        assert 'SECRET_CANARY' not in result.model_dump_json()
        assert adapter.settings_read_permit is None
        before = len(calls)
        with pytest.raises(VendorError, match='read_endpoint_not_allowed'):
            await adapter.read(PARAMETERS, body={'sn': 'fixture-inverter'})
        for serial in ('foreign', 'fixture-logger'):
            with pytest.raises(VendorError):
                await adapter.request_configuration_read(serial)
        with pytest.raises(VendorError):
            await adapter.send(None)
        assert len(calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('result', [
    {'sn': 'fixture-inverter', 'data': {'12': 55}},  # no legacy cache fallback
    {'resultValues': {'foreign': {'12': 55}}},
    {'resultValues': {'fixture-inverter': {'12': True}}},
    {'resultValues': {'fixture-inverter': {'12': [{'value': 1, 'bitAddress': 0}]}}},
    {'resultValues': {'fixture-inverter': {'12': [{'value': 1}, {'value': 2}]}}},
    {'resultValues': {'fixture-inverter': {'12': 'NaN'}}},
])
async def test_requested_values_reject_unverified_shapes_without_fallback(result):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls, result=result))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError):
            await adapter.request_configuration_read('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert sum(r.url.path == PARAMETERS for r in calls) == 1
        assert not any(r.url.path == CACHE for r in calls)


@pytest.mark.asyncio
async def test_requested_rejection_does_not_retry_or_report_cached_values():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls, code='denied'))) as client:
        adapter = await discovered(client)
        result = await adapter.request_configuration_read('fixture-inverter')
        assert result.source == 'VENDOR_REQUEST' and result.reason == 'partial_read'
        assert result.sections[0].state == 'unavailable' and not result.sections[0].settings
        assert sum(r.url.path == PARAMETERS for r in calls) == 1


@pytest.mark.asyncio
async def test_ambiguous_parameters_are_not_requested():
    calls, menus = [], copy.deepcopy(menu())
    rows = menus['functionMenus']['children'][0]['functions']
    rows[2]['bitAddress'] = 0
    rows[3]['dataIndex'] = 1
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls, menus=menus))) as client:
        adapter = await discovered(client)
        result = await adapter.request_configuration_read('fixture-inverter')
        assert [x.state for x in result.sections[0].settings[2:4]] == ['ambiguous', 'ambiguous']
        assert not any(r.url.path == PARAMETERS for r in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('failure', ['route', 'cancel'])
async def test_requested_read_cleanup_and_identity_recheck(failure):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def read(path, **kwargs):
            if path == PARAMETERS and failure == 'cancel':
                raise asyncio.CancelledError()
            value = await original(path, **kwargs)
            if path == PARAMETERS:
                adapter.device_routes['fixture-inverter'] = ('foreign', 'INVERTER')
            return value
        adapter.read = read
        with pytest.raises(asyncio.CancelledError if failure == 'cancel' else VendorError):
            await adapter.request_configuration_read('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert not adapter.settings_inspection_lock.locked()


def observation(serial):
    return ConfigurationInspection(serial=serial, source='VENDOR_REQUEST', sections=[
        SettingsSection(number=1, settings=[SettingObservation(kind='charge_end_soc', value=0, state='reported')])])


def test_request_api_uses_optional_interface_auth_csrf_scope_without_commands(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial):
        return observation(serial)
    adapter.request_configuration_read = read
    path = '/api/devices/sim-device/configuration-read'
    assert c.post(path, json={}).status_code in (401, 403)
    h = login(local, 'viewer')
    assert c.post(path, json={}).status_code == 403
    result = c.post(path, json={}, headers=h)
    assert result.status_code == 200 and result.json()['source'] == 'VENDOR_REQUEST'
    assert 'serial' not in result.json() and not result.json()['control_eligible']
    assert c.post(path, json={}, headers=login(local, 'other')).status_code in (403, 404)
    del adapter.request_configuration_read
    result = c.post(path, json={}, headers=login(local, 'viewer'))
    assert result.status_code == 200 and not result.json()['available']
    assert not ctl.store.commands()


@pytest.mark.parametrize('mutation', ['identity', 'source', 'state', 'timestamp', 'eligibility', 'binding', 'session', 'adapter'])
def test_request_api_revalidates_provenance_and_authority(local, monkeypatch, mutation):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    async def read(serial):
        if mutation == 'binding':
            ctl.store.put('binding', binding, {**ctl.store.get('binding', binding), 'telemetry_enabled': False})
        if mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        if mutation == 'adapter':
            ctl.adapters.clear()
        value = observation('foreign' if mutation == 'identity' else serial)
        if mutation == 'state':
            value.sections[0].settings[0].state = 'cached'
        updates = {'source': {'source': 'VENDOR_CACHE'},
                   'timestamp': {'source_timestamp': '2026-10-16T00:00:00Z'},
                   'eligibility': {'control_eligible': True}}.get(mutation, {})
        return value.model_copy(update=updates)
    adapter.request_configuration_read = read
    result = c.post('/api/devices/sim-device/configuration-read', json={}, headers=login(local))
    assert result.status_code in (401, 409)
    assert not ctl.store.commands()


def test_cache_api_cannot_present_requested_values_as_cache(local, monkeypatch):
    c, _, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial):
        return observation(serial)
    adapter.inspect_configuration = read
    assert c.post('/api/devices/sim-device/configuration-inspection', json={}, headers=login(local)).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
async def test_battery_groups_reusing_addresses_keep_their_advertised_functions_and_values(requested):
    """GW42 shape: same addresses, different per-group function identities."""
    calls = []
    cabinets = [{'sn': f'synthetic-battery-{index}', 'type': 'BAT_SYS', 'isConnected': True, 'no': index}
                for index in (7, 8)]
    base = handler(calls, cabinets=cabinets, discovery=cabinets)
    target = PARAMETERS if requested else CACHE
    group, menus, reads = None, [], []

    def handle(req):
        nonlocal group
        if req.url.path == MENU:
            calls.append(req)
            body = json.loads(req.content)
            group = body['batIndex']
            menus.append(body)
            assert group in ('7', '8')
            catalogue = {'sn': body['sn'], **copy.deepcopy(menu())}
            rows = catalogue['functionMenus']['children'][0]['functions']
            if group == '8':
                for row in rows:
                    row['id'] = str(int(row['id']) + 1000)
            return envelope(catalogue)
        if req.url.path == target:
            calls.append(req)
            body = json.loads(req.content)
            reads.append(body)
            offset = 0 if group == '7' else 1000
            expected = {'sn': 'fixture-inverter', 'addresses': ['12', '13'],
                        'addrFuncMap': {'12': str(993 + offset), '13': str(994 + offset)}}
            if requested:
                expected['bitAddresses'] = []
            assert body == expected
            values = {'12': [{'value': '0'}], '13': [{'value': 65}]} if group == '7' else {
                '13': [{'value': '0'}]}
            # Conflicting companion values must not fill the second group's
            # missing SOC or displace either group's authoritative zero.
            return envelope({'sn': body['sn'], 'data': {'12': 99, '13': 99},
                             'resultValues': {body['sn']: values}})
        assert req.url.path not in (CACHE, PARAMETERS)
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read('fixture-inverter')

    assert [body['batIndex'] for body in menus] == ['7', '8']
    assert len(reads) == 2 and reads[0]['addrFuncMap'] != reads[1]['addrFuncMap']
    first, second = [section.settings[2:4] for section in result.sections]
    state = 'reported' if requested else 'cached'
    assert [(row.state, row.value) for row in first] == [(state, 0), (state, 65)]
    assert [(row.state, row.value) for row in second] == [('unavailable', None), (state, 0)]
    assert [section.number for section in result.sections] == [1, 2]
    assert result.source == ('VENDOR_REQUEST' if requested else 'VENDOR_CACHE')
    assert result.source_timestamp is None and result.control_eligible is False
    assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()
    assert not any('setDevice' in req.url.path for req in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('requested', [False, True])
@pytest.mark.parametrize('stage', ['related', 'second_menu', 'second_values'])
async def test_scope_loss_during_group_reads_never_returns_partial_observations(requested, stage):
    calls = []
    cabinets = [{'sn': f'synthetic-battery-{index}', 'type': 'BAT_SYS', 'isConnected': True, 'no': index}
                for index in (7, 8)]
    base = handler(calls, cabinets=cabinets, discovery=cabinets)
    target = PARAMETERS if requested else CACHE

    def handle(req):
        if req.url.path == target:
            calls.append(req)
            return envelope({'resultValues': {json.loads(req.content)['sn']: {'12': [{'value': 0}]}}})
        assert req.url.path not in (CACHE, PARAMETERS)
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original = adapter.read
        menu_count, value_count = 0, 0

        async def revoked(path, **kwargs):
            nonlocal menu_count, value_count
            response = await original(path, **kwargs)
            menu_count += path == MENU
            value_count += path == target
            if ((stage == 'related' and path.endswith('/relatedDevices')) or
                    (stage == 'second_menu' and path == MENU and menu_count == 2) or
                    (stage == 'second_values' and path == target and value_count == 2)):
                adapter.plant_ids.clear()
            return response

        adapter.read = revoked
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
            await read('fixture-inverter')

    expected = {'related': (0, 0), 'second_menu': (2, 1), 'second_values': (2, 2)}
    assert (menu_count, value_count) == expected[stage]
    assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()
    assert not any('setDevice' in req.url.path for req in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('result', [
    {'sn': 'foreign', 'resultValues': {'fixture-inverter': {'12': [{'value': 0}]}}},
    {'sn': 'fixture-inverter', 'resultValues': {'foreign': {'12': [{'value': 0}]}}},
    {'sn': 'fixture-inverter', 'resultValues': {'fixture-inverter': {}, 'foreign': {}}},
    {'sn': 'fixture-inverter', 'resultValues': {'fixture-inverter': []}},
    {'sn': 'fixture-inverter', 'resultValues': None},
])
async def test_nested_requested_identity_conflicts_cannot_fall_back_to_companion_values(result):
    calls = []
    result = {**result, 'data': {'12': 0, '13': 0}}
    async with httpx.AsyncClient(transport=httpx.MockTransport(requested_handler(calls, result=result))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match='vendor_invalid_configuration_inspection'):
            await adapter.request_configuration_read('fixture-inverter')
    assert sum(req.url.path == PARAMETERS for req in calls) == 1
    assert not any(req.url.path == CACHE or 'setDevice' in req.url.path for req in calls)
    assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()
