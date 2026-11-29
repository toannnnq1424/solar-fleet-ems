"""Bounded vendor identity reads through shared interface, no commissioned identity changes."""

import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError
from test_configuration_inspection import discovered
from test_device_charts import setup_reader
from test_goodwe_plus import envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.device_information import DeviceInformation, FirmwareObservation
from solar_fleet.domain import VendorError


def information_reply(req):
    if req.url.path.endswith('/information'):
        assert dict(req.url.params) == {'deviceType': 'INVERTER', 'pwId': 'fixture-plant'}
        assert req.method == 'GET'
        return envelope([{'code': 'modelType', 'data': 'GW100K-ET'},
                         {'code': 'deviceName', 'alias': 'name_1', 'data': 'Mái xưởng Đông'},
                         {'code': 'safetyVersion', 'data': '010101'},
                         {'code': 'sn', 'data': 'fixture-inverter'},
                         {'code': 'password', 'data': 'PRIVATE_CANARY'}])
    if req.url.path.endswith('/version/firmware'):
        assert dict(req.url.params) == {'deviceType': 'INVERTER', 'pwId': 'fixture-plant'}
        return envelope([{'code': 'opaque_component', 'alias': 'PRIVATE_CANARY', 'data': 'V1.2.3'},
                         {'code': 'second', 'data': 'token=PRIVATE_CANARY'},
                         {'code': 'third', 'data': None}])
    return reply(req)


@pytest.mark.asyncio
async def test_model_versions_only_from_explicit_information_without_identity_promotion():
    calls = []
    def handle(req):
        calls.append(req)
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await adapter.device_information('fixture-inverter')
        assert result.reported_model == 'GW100K-ET'
        assert result.reported_name == 'Mái xưởng Đông'
        assert result.reported_device_version == '010101'
        assert result.information_read and result.firmware_read
        assert [row.version for row in result.firmware] == ['V1.2.3', None, None]
        assert 'PRIVATE_CANARY' not in result.model_dump_json() and 'opaque_component' not in result.model_dump_json()
        assert result.control_eligible is False and result.source_timestamp is None
        assert not any('setDevice' in r.url.path for r in calls)
        before = len(calls)
        for suffix in ('information', 'version/firmware'):
            for params in ({}, {'deviceType': 'INVERTER', 'pwId': 'foreign'},
                           {'deviceType': 'SMART_METER', 'pwId': 'fixture-plant'}):
                with pytest.raises(VendorError):
                    await adapter.read('/web/sems/sems-plant/api/equipments/fixture-inverter/' + suffix, params=params)
        with pytest.raises(VendorError):
            await adapter.device_information('foreign')
        assert len(calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('case', ['duplicate', 'duplicate_name', 'duplicate_version', 'wrong_sn',
                                 'shape', 'oversized', 'route', 'cancel'])
async def test_invalid_information_or_changed_identity_never_falls_back(case):
    def handle(req):
        if req.url.path.endswith('/information'):
            data = {'duplicate': [{'code': 'modelType', 'data': 'GW1'}] * 2,
                    'duplicate_name': [{'code': 'deviceName', 'data': 'Roof A'}] * 2,
                    'duplicate_version': [{'code': 'safetyVersion', 'data': '010101'}] * 2,
                    'wrong_sn': [{'code': 'deviceName', 'data': 'Foreign roof'},
                                 {'code': 'sn', 'data': 'foreign'}], 'shape': {},
                    'oversized': [{'code': str(i), 'data': '1'} for i in range(101)]}
            if case in data:
                return envelope(data[case])
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def read(path, **kwargs):
            value = await original(path, **kwargs)
            if path.endswith('/information'):
                if case == 'route':
                    adapter.device_routes['fixture-inverter'] = ('foreign', 'INVERTER')
                if case == 'cancel':
                    raise asyncio.CancelledError()
            return value
        adapter.read = read
        with pytest.raises(asyncio.CancelledError if case == 'cancel' else VendorError):
            await adapter.device_information('fixture-inverter')
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize('code,reason,firmware_read', [('denied', 'request_rejected', True), ('GY0429', 'rate_limited', False)])
async def test_partial_information_and_rate_limit_stop(code, reason, firmware_read):
    calls = []
    def handle(req):
        calls.append(req)
        if req.url.path.endswith('/information'):
            return envelope({}, code)
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await adapter.device_information('fixture-inverter')
        assert result.information_reason == reason and result.reported_model is None and result.reported_name is None
        assert result.reported_device_version is None
        assert result.firmware_read == firmware_read
        assert sum(r.url.path.endswith('/version/firmware') for r in calls) == int(firmware_read)


def fixture_information(serial):
    return DeviceInformation(serial=serial, information_read=True, firmware_read=True,
        reported_model='GW100K-ET', reported_name='Workshop roof', reported_device_version='010101',
        firmware=[FirmwareObservation(number=1, version='V1.2.3')])


@pytest.mark.parametrize('change', ['unchanged', 'credential_aba', 'binding_aba', 'site_aba',
                                   'model', 'missing', 'corrupt'])
async def test_rediscovery_retains_valid_identity_receipt_without_reviving_invalid_one(store, change):
    from cryptography.fernet import Fernet
    from test_controller import SimulatedDiscovery

    from solar_fleet.controller import Controller
    from solar_fleet.security import Vault

    config = {'id': 'sim', 'vendor': 'Deye', 'enabled': True, 'region': 'eu'}
    store.put('integration', 'sim', config)
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = SimulatedDiscovery()
    ctl.adapters['sim'] = adapter
    await ctl.discover(config, adapter)
    device = ctl.devices()[0]
    ctl.remember_information(device, fixture_information(device.vendor_id))
    before = ctl.reported_information(device)
    row = store.get('device_information', device.id)
    if change.endswith('_aba'):
        kind = {'credential_aba': 'integration', 'binding_aba': 'binding', 'site_aba': 'site'}[change]
        target = store.list(kind)[0]
        store.put(kind, target['id'], {**target, 'test_revision': 1})
        store.put(kind, target['id'], target)
    elif change == 'model':
        previous = adapter.devices
        async def devices(station):
            return [{**value, 'model': 'Different100'} for value in await previous(station)]
        adapter.devices = devices
    elif change == 'missing':
        async def devices(station):
            return []
        adapter.devices = devices
    elif change == 'corrupt':
        row['observation']['control_eligible'] = True
        store.put('device_information', device.id, row)
    await ctl.discover(config, adapter)
    current = ctl.device(device.id)
    if change == 'unchanged':
        assert ctl.reported_information(current) == before
        assert store.get('device_information', device.id)['observation'] == row['observation']
        assert current.identity.model is None
        # Repeated discovery/controller recreation must not spend another vendor
        # information request or turn last-read identity into a fresh receipt.
        await ctl.discover(config, adapter)
        reopened = Controller(store, ctl.vault, registry=ctl.registry)
        assert reopened.reported_information(ctl.device(device.id)) == before
        assert before['reported_name'] == 'Workshop roof'
        assert before['reported_device_version'] == '010101'
    else:
        assert ctl.reported_information(current) is None
    assert not store.commands()


def test_optional_api_scoped_read_remembers_observation_not_identity_or_control(local, monkeypatch):
    from solar_fleet.controller import Controller

    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    path = '/api/devices/sim-device/information-inspection'
    before = ctl.device('sim-device').model_dump()
    assert client.post(path, json={}).status_code in (401, 403)
    headers = login(local, 'viewer')
    assert client.post(path, json={}, headers=headers).json()['available'] is False
    async def read(serial):
        return fixture_information(serial)
    adapter.device_information = read
    assert client.post(path, json={}).status_code == 403
    response = client.post(path, json={}, headers=headers)
    assert response.status_code == 200 and response.json()['reported_model'] == 'GW100K-ET'
    assert response.json()['reported_name'] == 'Workshop roof'
    assert response.json()['reported_device_version'] == '010101'
    assert 'serial' not in response.json() and not response.json()['control_eligible']
    saved = client.get('/api/devices/sim-device').json()['reported_information']
    assert saved == response.json()
    reopened = Controller(ctl.store, ctl.vault, registry=ctl.registry)
    assert reopened.reported_information(ctl.device('sim-device')) == saved
    assert client.get('/api/control/device-state/sim-device').json()['device']['reported_information'] == saved
    assert next(d for d in client.get('/api/fleet/devices-overview').json()['devices']
                if d['id'] == 'sim-device')['reported_information'] == saved
    assert next(d for d in client.get('/api/fleet').json()['devices']
                if d['id'] == 'sim-device')['reported_information'] == saved
    assert client.post(path, json={}, headers=login(local, 'other')).status_code in (403, 404)
    assert client.get('/api/devices/sim-device').status_code in (403, 404)
    assert client.get('/api/control/device-state/sim-device').status_code in (403, 404)
    assert all(d['id'] != 'sim-device' for d in client.get('/api/fleet/devices-overview').json()['devices'])
    assert all(d['id'] != 'sim-device' for d in client.get('/api/fleet').json()['devices'])
    assert ctl.device('sim-device').model_dump() == before
    assert not ctl.store.commands()


def test_legacy_saved_information_without_native_version_remains_readable(local, monkeypatch):
    from solar_fleet.controller import Controller

    client, ctl, _, _ = setup_reader(local, monkeypatch)
    device = ctl.device('sim-device')
    before = device.model_dump()
    ctl.remember_information(device, fixture_information(device.vendor_id))
    row = ctl.store.get('device_information', device.id)
    row['observation'].pop('reported_device_version')
    ctl.store.put('device_information', device.id, row)
    reopened = Controller(ctl.store, ctl.vault, registry=ctl.registry)
    saved = reopened.reported_information(device)
    assert saved['reported_device_version'] is None and saved['reported_model'] == 'GW100K-ET'
    assert saved['firmware'] == [{'number': 1, 'version': 'V1.2.3'}]
    login(local, 'viewer')
    assert client.get('/api/devices/sim-device').json()['reported_information'] == saved
    assert ctl.device(device.id).model_dump() == before and not ctl.store.commands()


@pytest.mark.parametrize('mutation', ['serial', 'control', 'model', 'name', 'device_version',
                                     'version', 'state', 'binding', 'session'])
def test_api_revalidates_information_and_authority(local, monkeypatch, mutation):
    client, ctl, adapter, binding = setup_reader(local, monkeypatch)
    async def read(serial):
        result = fixture_information(serial)
        if mutation == 'serial':
            result.serial = 'foreign'
        if mutation == 'control':
            result.control_eligible = True
        if mutation == 'model':
            result.reported_model = 'password=PRIVATE_CANARY'
        if mutation == 'name':
            result.reported_name = 'https://PRIVATE_CANARY.example/device'
        if mutation == 'device_version':
            result.reported_device_version = 'Bearer PRIVATE_CANARY1'
        if mutation == 'version':
            result.firmware[0].version = 'Bearer PRIVATE_CANARY1'
        if mutation == 'state':
            result.firmware_read = False
        if mutation == 'binding':
            ctl.store.put('binding', binding, {**ctl.store.get('binding', binding), 'telemetry_enabled': False})
        if mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        return result
    adapter.device_information = read
    response = client.post('/api/devices/sim-device/information-inspection', json={}, headers=login(local))
    assert response.status_code in (401, 403, 409)
    assert 'PRIVATE_CANARY' not in response.text and not ctl.store.commands()
    assert ctl.store.get('device_information', 'sim-device') is None


@pytest.mark.parametrize('mutation', ['credential', 'integration_disabled', 'binding', 'binding_aba',
    'site', 'serial', 'model', 'type', 'corrupt', 'secret', 'name_secret', 'name_unread',
    'device_version_secret', 'device_version_unread', 'future', 'naive'])
def test_remembered_information_invalidates_scope_and_never_promotes(local, monkeypatch, mutation):
    from datetime import timedelta

    from solar_fleet.domain import utcnow
    client, ctl, adapter, binding_id = setup_reader(local, monkeypatch)
    async def read(serial):
        return fixture_information(serial)
    adapter.device_information = read
    response = client.post('/api/devices/sim-device/information-inspection', json={}, headers=login(local))
    assert response.status_code == 200
    device = ctl.device('sim-device')
    assert ctl.reported_information(device)['reported_model'] == 'GW100K-ET'
    if mutation in ('credential', 'integration_disabled'):
        row = ctl.store.get('integration', device.integration_id)
        row.update({'credential_revision': 2} if mutation == 'credential' else {'enabled': False})
        ctl.store.put('integration', device.integration_id, row)
    elif mutation in ('binding', 'binding_aba'):
        row = ctl.store.get('binding', binding_id)
        ctl.store.put('binding', binding_id, {**row, 'telemetry_enabled': False})
        if mutation == 'binding_aba':
            ctl.store.put('binding', binding_id, row)
    elif mutation == 'site':
        row = ctl.store.get('site', device.site_id)
        ctl.store.put('site', device.site_id, {**row, 'name': 'Changed scope'})
    elif mutation in ('serial', 'model', 'type'):
        if mutation == 'serial':
            device.vendor_id = 'replacement'
        elif mutation == 'model':
            device.identity.model = 'Different100'
        else:
            device.type = 'BATTERY'
    else:
        row = ctl.store.get('device_information', device.id)
        if mutation == 'corrupt':
            row['observation']['control_eligible'] = True
        elif mutation == 'secret':
            row['observation']['reported_model'] = 'password=PRIVATE_CANARY'
        elif mutation == 'name_secret':
            row['observation']['reported_name'] = 'Bearer PRIVATE_CANARY'
        elif mutation == 'name_unread':
            row['observation'].update(information_read=False, information_reason='request_rejected',
                reported_model=None, reported_device_version=None)
        elif mutation == 'device_version_secret':
            row['observation']['reported_device_version'] = 'password=PRIVATE_CANARY'
        elif mutation == 'device_version_unread':
            row['observation'].update(information_read=False, information_reason='request_rejected',
                reported_model=None, reported_name=None)
        elif mutation == 'future':
            row['observation']['received_at'] = (utcnow() + timedelta(days=1)).isoformat()
        else:
            row['observation']['received_at'] = '2026-10-19T00:00:00'
        ctl.store.put('device_information', device.id, row)
    assert ctl.reported_information(device) is None
    assert not ctl.store.commands()


@pytest.mark.parametrize('reason,firmware_read', [(None, True), ('request_rejected', True),
    ('rate_limited', False), ('backoff', False)])
def test_latest_partial_read_does_not_retimestamp_old_metadata_or_firmware(local, monkeypatch, reason, firmware_read):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    result = fixture_information('SIM-INV-01')
    async def read(serial):
        result.serial = serial
        return result
    adapter.device_information = read
    headers = login(local)
    path = '/api/devices/sim-device/information-inspection'
    assert client.post(path, json={}, headers=headers).status_code == 200
    before = ctl.device('sim-device').model_dump()
    result = DeviceInformation(serial='SIM-INV-01', information_read=reason is None,
        information_reason=reason, firmware_read=firmware_read,
        firmware_reason=None if firmware_read else 'not_attempted', firmware=[])
    assert client.post(path, json={}, headers=headers).status_code == 200
    saved = client.get('/api/devices/sim-device').json()['reported_information']
    assert saved['reported_model'] is None and saved['reported_name'] is None and saved['firmware'] == []
    assert saved['reported_device_version'] is None
    assert saved['information_reason'] == reason
    assert ctl.device('sim-device').model_dump() == before
    assert len(ctl.store.list('device_information')) == 1
    assert not ctl.store.commands()


@pytest.mark.parametrize('value', ['password=CANARY', 'Bearer abc123', 'token123', '<b>GW100</b>', 'x@y.com', 'MODEL', 'a' * 81, '1\n2'])
def test_shared_metadata_text_is_bounded_not_raw_vendor_payload(value):
    with pytest.raises(ValidationError):
        FirmwareObservation(number=1, version=value)


@pytest.mark.parametrize('value', ['Roof East', 'Mái xưởng Đông', '屋顶 2', 'Roof / East (A)', 'A' * 80])
def test_reported_name_accepts_bounded_human_alias_without_requiring_model_digits(value):
    result = DeviceInformation(serial='fixture-inverter', information_read=True,
        firmware_read=True, reported_name=value)
    assert result.reported_name == value and result.reported_model is None
    assert result.control_eligible is False and result.source_timestamp is None


UNSAFE_NAMES = ['', ' ', 'A' * 81, ' Roof A', 'Roof A ', 'Roof\nA', 'Roof\x00A',
    'Roof\u202eA', 'https://example.invalid/path', 'www.example.invalid', 'example.invalid',
    '屋顶.example', 'operator@example.invalid', 'password=PRIVATE_CANARY', 'Bearer PRIVATE_CANARY',
    'Basic PRIVATE_CANARY', 'token123', '<b>Roof</b>', {'name': 'PRIVATE_CANARY'}, ['PRIVATE_CANARY'], 1, True]


@pytest.mark.parametrize('value', UNSAFE_NAMES)
def test_reported_name_dto_rejects_payload_contact_and_credential_text(value):
    with pytest.raises(ValidationError):
        DeviceInformation(serial='fixture-inverter', information_read=True,
            firmware_read=True, reported_name=value)


def test_reported_name_requires_successful_information_read_and_remains_optional():
    with pytest.raises(ValidationError, match='unread_information_has_values'):
        DeviceInformation(serial='fixture-inverter', information_read=False,
            information_reason='request_rejected', firmware_read=True, reported_name='Roof A')
    assert DeviceInformation(serial='fixture-inverter', information_read=True,
        firmware_read=True).reported_name is None  # Existing saved observations remain valid.


@pytest.mark.asyncio
@pytest.mark.parametrize('value', [None, *UNSAFE_NAMES])
async def test_information_reader_drops_unsafe_name_without_extra_requests_or_losing_model(value):
    calls = []
    def handle(req):
        calls.append(req)
        if req.url.path.endswith('/information'):
            return envelope([{'code': 'sn', 'data': 'fixture-inverter'},
                {'code': 'modelType', 'data': 'GW100K-ET'},
                {'code': 'deviceName', 'alias': 'Roof alias cannot replace data', 'data': value},
                {'code': 'name', 'data': 'Wrong key'},
                {'code': 'arbitrary', 'alias': 'name_1', 'data': 'Wrong alias'}])
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        calls.clear()
        result = await adapter.device_information('fixture-inverter')
        assert result.reported_name is None and result.reported_model == 'GW100K-ET'
        assert result.information_read and result.firmware_read
        assert len(calls) == 2
        assert [request.url.path.rsplit('/', 1)[-1] for request in calls] == ['information', 'firmware']
        assert all(request.method == 'GET' for request in calls)
        assert 'PRIVATE_CANARY' not in result.model_dump_json()


UNSAFE_DEVICE_VERSIONS = ['', ' ', '1' * 81, ' 010101', '010101\n', '1\x002', '1\u202e2',
    'password=PRIVATE_CANARY', 'Bearer PRIVATE_CANARY1', 'token123', '<b>010101</b>',
    'operator1@example.invalid', 'https://example.invalid/1', 'VERSION', 'phiên bản 1',
    {'version': 'PRIVATE_CANARY1'}, ['PRIVATE_CANARY1'], 10101, 1.0, True]


@pytest.mark.parametrize('value', [None, '010101', '03.310', 'V1.2.3', '1' * 80])
def test_native_device_version_is_optional_bounded_display_metadata(value):
    result = DeviceInformation(serial='fixture-inverter', information_read=True,
        firmware_read=True, reported_device_version=value)
    assert result.reported_device_version == value
    assert result.model_dump(mode='json')['reported_device_version'] == value
    assert result.firmware == [] and result.control_eligible is False
    assert result.source == 'VENDOR_REPORTED' and result.source_timestamp is None


@pytest.mark.parametrize('value', [*UNSAFE_DEVICE_VERSIONS, b'010101'])
def test_native_device_version_dto_rejects_unsafe_payloads_without_type_coercion(value):
    with pytest.raises(ValidationError):
        DeviceInformation(serial='fixture-inverter', information_read=True,
            firmware_read=True, reported_device_version=value)


def test_native_device_version_requires_information_read_and_accepts_legacy_receipts():
    with pytest.raises(ValidationError, match='unread_information_has_values'):
        DeviceInformation(serial='fixture-inverter', information_read=False,
            information_reason='request_rejected', firmware_read=True, reported_device_version='010101')
    legacy = fixture_information('fixture-inverter').model_dump(mode='json')
    legacy.pop('reported_device_version')
    result = DeviceInformation.model_validate_json(json.dumps(legacy))
    assert result.reported_device_version is None
    assert result.firmware[0].version == 'V1.2.3'
    with pytest.raises(ValidationError):
        DeviceInformation(serial='fixture-inverter', information_read=True,
            firmware_read=True, reported_device_version='010101', protocol_version='010101')


@pytest.mark.asyncio
@pytest.mark.parametrize('code', ['safetyVersion', 'SafetyVersion', 'safety_version', 'firmwareVersion',
                                 'deviceVersion', 'protocolVersion', 'version'])
async def test_native_device_version_uses_exact_information_code_and_data_without_component_fallback(code):
    calls = []
    def handle(req):
        if not req.url.path.endswith(('/information', '/version/firmware')):
            return reply(req)
        calls.append(req)
        assert req.method == 'GET'
        assert dict(req.url.params) == {'deviceType': 'INVERTER', 'pwId': 'fixture-plant'}
        if req.url.path.endswith('/information'):
            return envelope([{'code': 'sn', 'data': 'fixture-inverter'},
                {'code': 'modelType', 'data': 'GW100K-ET'},
                {'code': code, 'data': '010101'},
                {'code': 'other', 'alias': 'safetyVersion', 'data': '020202'}])
        if req.url.path.endswith('/version/firmware'):
            return envelope([{'code': 'safetyVersion' if i == 0 else f'component_{i}',
                              'data': '03.310'} for i in range(8)])
        raise AssertionError('Unexpected information request')
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await adapter.device_information('fixture-inverter')
        assert result.reported_device_version == ('010101' if code == 'safetyVersion' else None)
        assert result.reported_model == 'GW100K-ET'
        assert [row.version for row in result.firmware] == ['03.310'] * 8
        assert [row.number for row in result.firmware] == list(range(1, 9))
        assert result.information_read and result.firmware_read and not result.control_eligible
        prefix = '/web/sems/sems-plant/api/equipments/fixture-inverter/'
        assert [req.url.path for req in calls] == [prefix + 'information', prefix + 'version/firmware']


@pytest.mark.asyncio
@pytest.mark.parametrize('value', [None, *UNSAFE_DEVICE_VERSIONS])
async def test_information_reader_drops_unsafe_native_version_without_alias_fallback_or_extra_requests(value):
    calls = []
    def handle(req):
        calls.append(req)
        if req.url.path.endswith('/information'):
            return envelope([{'code': 'sn', 'data': 'fixture-inverter'},
                {'code': 'modelType', 'data': 'GW100K-ET'},
                {'code': 'deviceName', 'data': 'Roof A'},
                {'code': 'safetyVersion', 'alias': '010101', 'data': value}])
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        calls.clear()
        result = await adapter.device_information('fixture-inverter')
        assert result.reported_device_version is None
        assert result.reported_model == 'GW100K-ET' and result.reported_name == 'Roof A'
        assert result.information_read and result.firmware_read
        assert len(calls) == 2 and all(req.method == 'GET' for req in calls)
        assert 'PRIVATE_CANARY' not in result.model_dump_json()


@pytest.mark.asyncio
async def test_native_version_survives_only_the_current_successful_information_read():
    failure = None
    calls = []
    def handle(req):
        calls.append(req)
        if failure and req.url.path.endswith('/' + failure):
            return envelope({}, 'denied')
        return information_reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        initial = await adapter.device_information('fixture-inverter')
        assert initial.reported_device_version == '010101'
        failure = 'version/firmware'
        calls.clear()
        partial = await adapter.device_information('fixture-inverter')
        assert partial.reported_device_version == '010101' and partial.information_read
        assert not partial.firmware_read and partial.firmware_reason == 'request_rejected'
        assert partial.firmware == [] and len(calls) == 2
        failure = 'information'
        calls.clear()
        latest = await adapter.device_information('fixture-inverter')
        assert latest.reported_device_version is None and not latest.information_read
        assert latest.information_reason == 'request_rejected' and latest.firmware_read
        assert len(calls) == 2
