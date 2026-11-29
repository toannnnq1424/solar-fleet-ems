"""Optional warranty reader remains scoped metadata, never an engine write."""

from datetime import date

import pytest
from test_device_charts import setup_reader
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.device_warranty import DeviceWarranty, WarrantyPeriod

PATH = '/api/devices/sim-device/warranty-inspection'


def observation(serial):
    return DeviceWarranty(serial=serial, warranty_read=True,
        periods=[WarrantyPeriod(number=1, expires_on=date(2032, 2, 8))])


def test_optional_read_is_authenticated_scoped_and_never_persisted(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    calls = []
    assert client.post(PATH, json={}).status_code in (401, 403)
    headers = login(local, 'viewer')
    assert client.post(PATH, json={}, headers=headers).json() == {
        'device_id': 'sim-device', 'available': False,
        'reason': 'adapter_feature_not_implemented', 'periods': []}
    async def read(serial):
        calls.append(serial)
        return observation(serial)
    adapter.device_warranty = read
    before = ctl.device('sim-device').model_dump()
    assert client.post(PATH, json={}).status_code == 403  # CSRF still required.
    response = client.post(PATH, json={}, headers=headers)
    assert response.status_code == 200
    result = response.json()
    assert result['periods'] == [{'number': 1, 'kind': 'unknown', 'expires_on': '2032-02-08'}]
    assert result['available'] is True and result['control_eligible'] is False
    assert result['source_timestamp'] is None and 'serial' not in result
    assert calls == [ctl.device('sim-device').vendor_id]
    assert ctl.device('sim-device').model_dump() == before
    assert ctl.store.list('device_warranty') == []
    assert not ctl.store.commands()
    assert client.post(PATH, json={}, headers=login(local, 'other')).status_code in (403, 404)
    assert len(calls) == 1


@pytest.mark.parametrize('mutation', ['serial', 'control', 'raw', 'state', 'naive',
    'session', 'binding', 'binding_aba', 'integration', 'site', 'adapter'])
def test_late_or_malformed_warranty_never_returns_values(local, monkeypatch, mutation):
    client, ctl, adapter, binding = setup_reader(local, monkeypatch)
    async def read(serial):
        result = observation(serial)
        if mutation == 'serial':
            result.serial = 'foreign'
        elif mutation == 'control':
            result.control_eligible = True
        elif mutation == 'raw':
            return {**result.model_dump(), 'raw': 'PRIVATE_CANARY'}
        elif mutation == 'state':
            result.warranty_read = False
        elif mutation == 'naive':
            result.received_at = result.received_at.replace(tzinfo=None)
        elif mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        elif mutation in ('binding', 'binding_aba'):
            original = ctl.store.get('binding', binding)
            ctl.store.put('binding', binding, {**original, 'telemetry_enabled': False})
            if mutation == 'binding_aba':
                ctl.store.put('binding', binding, original)
        elif mutation == 'integration':
            device = ctl.device('sim-device')
            row = ctl.store.get('integration', device.integration_id)
            ctl.store.put('integration', device.integration_id, {**row, 'enabled': False})
        elif mutation == 'site':
            device = ctl.device('sim-device')
            row = ctl.store.get('site', device.site_id)
            ctl.store.put('site', device.site_id, {**row, 'name': 'Changed'})
        elif mutation == 'adapter':
            ctl.adapters[ctl.device('sim-device').integration_id] = object()
        return result
    adapter.device_warranty = read
    integration = ctl.device('sim-device').integration_id
    try:
        response = client.post(PATH, json={}, headers=login(local))
    finally:
        if mutation == 'adapter':
            ctl.adapters[integration] = adapter
    assert response.status_code in (401, 403, 409)
    assert '2032-02-08' not in response.text and 'PRIVATE_CANARY' not in response.text
    assert not ctl.store.commands() and not ctl.store.list('device_warranty')
