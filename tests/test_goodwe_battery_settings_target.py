"""Synthetic parent-plus-battery-index contracts; no customer, network or hardware access."""

import asyncio
import copy
import json
from contextlib import asynccontextmanager
from contextvars import copy_context
from dataclasses import replace

import httpx
import pytest
from test_configuration_inspection import menu
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.adapters.goodwe_settings import (
    CACHE,
    MENU,
    PARAMETERS,
    _battery_permit,
    consume_battery_permit,
)
from solar_fleet.adapters.goodwe_settings_catalogue import RELATED, TABS
from solar_fleet.domain import VendorError
from solar_fleet.transport_guard import guarded_read

PARENT, PLANT = 'fixture-inverter', 'fixture-plant'
A, B = 'synthetic-cabinet-a', 'synthetic-cabinet-b'
PATHS = (MENU, CACHE, PARAMETERS)


def cabinets():
    return [{'sn': A, 'type': 'BAT_SYS', 'no': '1', 'isConnected': True},
            {'sn': B, 'type': 'BAT_SYS', 'no': 2, 'isConnected': True}]


@asynccontextmanager
async def reader(*, selection=None, menu_patch=None, values_patch=None, legacy=False, shared_pair=False):
    calls, count, group = [], 0, None
    selected = cabinets() if selection is None else selection

    def handle(request):
        nonlocal count, group
        calls.append(request)
        if request.url.path.endswith('/relatedDevices'):
            count += 1
            return envelope(cabinets() if count == 1 else selected)
        if request.url.path == MENU:
            body = json.loads(request.content)
            target = body['sn']
            assert target == PARENT
            group = body['batIndex']
            assert group in ('1', '2')
            assert body == {'sn': PARENT, 'batIndex': group,
                            'module': 'GENERAL_FUNCTIONS', 'menuCode': 1}
            catalogue = {'sn': target, **menu()}
            if group == '2':
                for row in catalogue['functionMenus']['children'][0]['functions']:
                    if shared_pair and row.get('address') == '12':
                        continue
                    row['id'] = str(int(row['id']) + 1000)
            if menu_patch:
                menu_patch(catalogue)
            return envelope(catalogue)
        if request.url.path in (CACHE, PARAMETERS):
            body = json.loads(request.content)
            target = body['sn']
            assert target == PARENT
            offset = 0 if group == '1' else 1000
            expected = {'sn': target, 'addresses': ['12', '13'],
                        'addrFuncMap': {'12': str(993 if shared_pair else 993 + offset),
                                       '13': str(994 + offset)}}
            if request.url.path == PARAMETERS:
                expected['bitAddresses'] = []
            assert body == expected
            values = {'12': 0, '13': 65} if group == '1' else {'13': 0}
            data = {'sn': target, 'data': values} if legacy else {
                'sn': target, 'data': {'12': 99},
                'resultValues': {target: {key: [{'value': value}] for key, value in values.items()}}}
            if values_patch:
                values_patch(data)
            return envelope(data)
        return reply(request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = GoodWePlus(copy.deepcopy(CONFIG), copy.deepcopy(CREDENTIALS), client=client)
        await adapter.stations()
        await adapter.devices(PLANT)
        calls.clear()
        yield adapter, calls, selected


@pytest.mark.parametrize('requested,legacy', [(False, False), (False, True), (True, False)])
async def test_native_parent_wire_with_exact_child_selector_and_no_missing_zero(requested, legacy):
    async with reader(legacy=legacy) as (adapter, calls, _):
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read(PARENT)
        assert result.serial == PARENT and [s.number for s in result.sections] == [1, 2]
        first, second = [section.settings[2:4] for section in result.sections]
        state = 'reported' if requested else 'cached'
        assert [(v.value, v.state) for v in first] == [(0, state), (65, state)]
        assert [(v.value, v.state) for v in second] == [(None, 'unavailable'), (0, state)]
        assert result.source_timestamp is None and result.control_eligible is False
        assert result.source == ('VENDOR_REQUEST' if requested else 'VENDOR_CACHE')
        assert [r.url.path for r in calls] == [
            '/web/sems/sems-plant/api/equipments/fixture-inverter/relatedDevices',
            MENU, PARAMETERS if requested else CACHE, MENU, PARAMETERS if requested else CACHE]
        assert [json.loads(r.content)['sn'] for r in calls if r.url.path in PATHS] == [PARENT] * 4
        assert adapter.settings_read_permit is None and _battery_permit.get() is None
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.parametrize('requested', [False, True])
async def test_parent_value_response_cannot_distinguish_a_pair_shared_by_battery_groups(requested):
    async with reader(shared_pair=True) as (adapter, _, _):
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read(PARENT)

    first, second = [section.settings[2:4] for section in result.sections]
    assert [(group[0].state, group[0].value) for group in (first, second)] == [
        ('ambiguous', None), ('ambiguous', None),
    ]
    assert [group[1].value for group in (first, second)] == [65, 0]
    assert result.control_eligible is False


@pytest.mark.parametrize('mutation', [
    'missing_sn', 'empty_sn', 'parent_sn', 'unknown_sn', 'duplicate_sn', 'duplicate_offline_sn',
    'duplicate_index', 'duplicate_offline_index', 'bool_index', 'leading_zero_index',
    'float_index', 'container_index', 'bool_connection', 'child_plant', 'child_kind'])
async def test_complete_child_set_is_checked_before_any_menu(mutation):
    selected = cabinets()
    if mutation == 'missing_sn':
        selected[1].pop('sn')
    elif mutation == 'empty_sn':
        selected[1]['sn'] = ''
    elif mutation == 'parent_sn':
        selected[1]['sn'] = PARENT
    elif mutation == 'unknown_sn':
        selected[1]['sn'] = 'unrelated-cabinet'
    elif mutation.startswith('duplicate'):
        selected[1]['sn' if mutation.endswith('sn') else 'no'] = selected[0][
            'sn' if mutation.endswith('sn') else 'no']
        if 'offline' in mutation:
            selected[1]['isConnected'] = False
    elif mutation.endswith('index'):
        selected[1]['no'] = {'bool_index': True, 'leading_zero_index': '01',
                             'float_index': 2.0, 'container_index': []}[mutation]
    elif mutation == 'bool_connection':
        selected[1]['isConnected'] = 1
    async with reader(selection=selected) as (adapter, calls, _):
        if mutation in ('child_plant', 'child_kind'):
            adapter.device_routes[B] = ('other-plant', 'BAT_SYS') if mutation == 'child_plant' else (PLANT, 'BATTERY_RACK')
        with pytest.raises(VendorError):
            await adapter.inspect_configuration(PARENT)
        assert not any(r.url.path in PATHS for r in calls)
        assert _battery_permit.get() is None and adapter.settings_read_permit is None


async def test_offline_and_missing_index_keep_ordinals_without_parent_fallback():
    selected = cabinets()
    selected[0]['isConnected'] = False
    selected[1].pop('no')
    async with reader(selection=selected) as (adapter, calls, _):
        result = await adapter.inspect_configuration(PARENT)
        assert [s.number for s in result.sections] == [1, 2]
        assert [s.reason for s in result.sections] == ['connection_unconfirmed', 'selection_missing']
        assert not any(r.url.path in PATHS for r in calls)


async def test_battery_rack_is_not_inferred_to_be_a_battery_system():
    selected = [{**row, 'type': 'BATTERY_RACK'} for row in cabinets()]
    async with reader(selection=selected) as (adapter, calls, _):
        result = await adapter.inspect_configuration(PARENT)
        assert result.sections == [] and result.reason == 'no_related_batteries'
        assert not any(r.url.path in PATHS for r in calls)


@pytest.mark.parametrize('identity', [None, A, 'unrelated-cabinet'])
async def test_menu_must_echo_the_native_parent_target(identity):
    def change(data):
        if identity is None:
            data.pop('sn')
        else:
            data['sn'] = identity
    async with reader(menu_patch=change) as (adapter, calls, _):
        with pytest.raises(VendorError, match='vendor_invalid_configuration_inspection'):
            await adapter.inspect_configuration(PARENT)
        assert sum(r.url.path == MENU for r in calls) == 1
        assert not any(r.url.path in (CACHE, PARAMETERS) for r in calls)


@pytest.mark.parametrize('requested', [False, True])
@pytest.mark.parametrize('identity', [A, B])
async def test_values_never_use_child_or_sibling_response(requested, identity):
    def change(data):
        data['sn'] = identity
    async with reader(values_patch=change) as (adapter, _, _):
        with pytest.raises(VendorError, match='vendor_invalid_configuration_inspection'):
            await (adapter.request_configuration_read if requested else adapter.inspect_configuration)(PARENT)


@pytest.mark.parametrize('mutation', [
    'parent_route', 'child_route', 'routes_object', 'plants_object', 'credentials', 'integration',
    'budget', 'gateway', 'host', 'account', 'metadata', 'credential_type', 'selector', 'redirects'])
@pytest.mark.parametrize('stage', ['after_menu', 'budget'])
async def test_parent_child_and_transport_context_guard_every_io_boundary(mutation, stage):
    async with reader() as (adapter, calls, _):
        related_payload = None
        original_read = adapter.read
        async def track_related(path, **kwargs):
            nonlocal related_payload
            result = await original_read(path, **kwargs)
            if path.endswith('/relatedDevices'):
                related_payload = result
            return result
        adapter.read = track_related

        def change():
            if mutation == 'parent_route':
                adapter.device_routes[PARENT] = ('other-plant', 'INVERTER')
            elif mutation == 'child_route':
                adapter.device_routes[B] = (PLANT, 'BATTERY_RACK')
            elif mutation == 'routes_object':
                adapter.device_routes = dict(adapter.device_routes)
            elif mutation == 'plants_object':
                adapter.plant_ids = set(adapter.plant_ids)
            elif mutation in ('credentials', 'integration'):
                getattr(adapter, mutation)['changed'] = True
            elif mutation == 'budget':
                adapter.budgets = object()
            elif mutation == 'gateway':
                adapter.gateway = 'https://untrusted.invalid'
            elif mutation == 'host':
                adapter.host = 'https://untrusted.invalid'
            elif mutation == 'credential_type':
                adapter.credentials['vendor_terms_accepted'] = 1
            elif mutation == 'account':
                adapter.account_key = 'another-account'
            elif mutation == 'metadata':
                adapter.station_metadata[PLANT] = {'changed': True}
            elif mutation == 'selector':
                related_payload[1]['no'] = 3
            else:
                adapter.client.follow_redirects = True

        if stage == 'after_menu':
            original = adapter.read
            async def read(path, **kwargs):
                result = await original(path, **kwargs)
                if path == MENU:
                    change()
                return result
            adapter.read = read
        else:
            acquire = adapter.budgets.acquire
            async def budget(account, serials):
                await acquire(account, serials)
                if serials == [PARENT]:
                    change()
            adapter.budgets.acquire = budget
        with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
            await adapter.inspect_configuration(PARENT)
        assert not any(r.url.path in (CACHE, PARAMETERS) for r in calls)
        if stage == 'budget':
            assert not any(r.url.path == MENU for r in calls)
        assert _battery_permit.get() is None and not adapter.settings_inspection_lock.locked()


async def test_battery_permit_is_task_owned_and_consumed_once():
    async with reader() as (adapter, _, _):
        original = adapter.read
        async def read(path, **kwargs):
            if path == MENU:
                with pytest.raises(VendorError, match='read_endpoint_not_allowed'):
                    await asyncio.create_task(original(path, **kwargs))
            result = await original(path, **kwargs)
            if path in PATHS:
                with pytest.raises(VendorError, match='read_endpoint_not_allowed'):
                    await original(path, **kwargs)
            return result
        adapter.read = read
        assert (await adapter.inspect_configuration(PARENT)).serial == PARENT
        assert _battery_permit.get() is None


@pytest.mark.parametrize('attack', ['copied_context', 'bad_callback', 'body_mutation', 'cancel'])
async def test_invalid_battery_permit_attempts_do_not_leave_authority(attack):
    async with reader() as (adapter, calls, _):
        original = adapter.read
        async def read(path, **kwargs):
            if path == MENU:
                permit = _battery_permit.get()
                if attack == 'copied_context':
                    copy_context().run(consume_battery_permit, adapter, path, kwargs['body'], None)
                elif attack == 'bad_callback':
                    _battery_permit.set(replace(permit, check=None))
                elif attack == 'body_mutation':
                    kwargs['body']['sn'] = B
                else:
                    raise asyncio.CancelledError()
            return await original(path, **kwargs)
        adapter.read = read
        with pytest.raises(asyncio.CancelledError if attack == 'cancel' else VendorError):
            await adapter.inspect_configuration(PARENT)
        assert not any(r.url.path in PATHS for r in calls)
        assert _battery_permit.get() is None and adapter.settings_read_permit is None
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.parametrize('path', [MENU, CACHE, PARAMETERS, RELATED, TABS,
    '/web/sems/sems-remote/api/v1/remote/get',
    '/web/sems/sems-remote/api/v1/address/remote/setDeviceFunctionParameters'])
async def test_legacy_tuple_never_grants_arbitrary_child_reads(path):
    async with reader() as (adapter, calls, _):
        body = {'sn': A}
        adapter.settings_read_permit = (path, body)
        with pytest.raises(VendorError):
            await adapter.read(path, body=body)
        assert calls == []


async def test_outer_authority_guard_is_composed_and_rechecked_after_budget():
    async with reader() as (adapter, calls, _):
        revoked = False
        acquire = adapter.budgets.acquire
        async def budget(account, serials):
            nonlocal revoked
            await acquire(account, serials)
            if serials == [PARENT]:
                revoked = True
        adapter.budgets.acquire = budget
        def check():
            if revoked:
                raise VendorError('synthetic_scope_revoked')
        with pytest.raises(VendorError, match='synthetic_scope_revoked'):
            await guarded_read(check, adapter.inspect_configuration, PARENT)
        assert not any(r.url.path in PATHS for r in calls)


async def test_encoded_child_request_cannot_be_retargeted_during_authentication():
    async with reader() as (adapter, calls, _):
        read, authenticate = adapter.read, adapter.authenticate
        pending = None
        async def inspect_read(path, **kwargs):
            nonlocal pending
            pending = kwargs.get('body') if path in PATHS else None
            return await read(path, **kwargs)
        async def auth():
            if pending is not None:
                pending['sn'] = 'unrelated-cabinet'
                pending['module'] = 'UNTRUSTED'
            return await authenticate()
        adapter.read, adapter.authenticate = inspect_read, auth
        result = await adapter.inspect_configuration(PARENT)
        assert result.serial == PARENT
        bodies = [json.loads(request.content) for request in calls if request.url.path in PATHS]
        assert [body['sn'] for body in bodies] == [PARENT] * 4
        assert not any(body.get('module') == 'UNTRUSTED' for body in bodies)
