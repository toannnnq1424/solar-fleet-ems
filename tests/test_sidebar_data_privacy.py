"""Synthetic canaries only: shared log/native-payload redaction boundaries."""
import json

import pytest

from solar_fleet.security import redact


@pytest.mark.parametrize('message', [
    'request failed: api_key=SIM-SECRET-CANARY, status=401',
    'password="SIM-SECRET-CANARY with spaces"; power=12.3',
    "client-secret='SIM-SECRET-CANARY'; timeout=30",
    'Authorization: Bearer SIM-SECRET-CANARY',
    'Authorization: Basic SIM-SECRET-CANARY',
    'Cookie: session=SIM-SECRET-CANARY; another=hidden\nstatus=401',
    'Set-Cookie: vendor=SIM-SECRET-CANARY; HttpOnly',
    'https://SIM-SECRET-CANARY:pass@vendor.invalid/data?site=SIM-SITE',
    'https://vendor.invalid/data?api%5Fkey=SIM-SECRET-CANARY&site=SIM-SITE',
    'https://vendor.invalid/data?key=SIM-SECRET-CANARY&day=2026-10-14',
    'https://vendor.invalid/data?X-Amz-Signature=SIM-SECRET-CANARY',
    '{"dataList":[{"key":"api_key","value":"SIM-SECRET-CANARY"}]}',
    '-----BEGIN RSA PRIVATE KEY-----\nSIM-SECRET-CANARY\n-----END RSA PRIVATE KEY-----',
])
def test_recognizable_secrets_in_text_are_masked_idempotently(message):
    safe = redact({'reason': message})
    assert 'SIM-SECRET-CANARY' not in json.dumps(safe)
    assert 'REDACTED' in str(safe)
    assert redact(safe) == safe


@pytest.mark.parametrize('identifier', ['key', 'name', 'parameter', 'field'])
def test_native_key_value_records_are_masked_without_mutating_input(identifier):
    original = {identifier: 'GoodWe:API-Key', 'value': 'SIM-CANARY', 'unit': None}
    assert redact(original)['value'] == '[REDACTED]'
    assert original['value'] == 'SIM-CANARY'


def test_text_redaction_keeps_measurements_identifiers_and_public_links():
    original = {'reason': 'power=-12.5 kW; SOC=0%; error=401',
                'url': 'https://vendor.invalid/help?site=SIM-SITE&day=2026-10-14',
                'dataList': [{'key': 'GoodWe:MPPT-1:power', 'value': '0.00', 'unit': 'kW'}]}
    assert redact(original) == original


def test_legacy_native_and_diagnostics_api_read_masking(local, store, device):
    from cloud_fixture import cloud_latest
    from conftest import ORIGIN, PASSWORD

    from solar_fleet.domain import Sample, utcnow

    client, ctl = local
    record = store.get('device', device.id)
    record['metadata'] = {'discovery': {'api-key': 'SIM-LEGACY-CANARY'}}
    store.put('device', device.id, record)
    sample = Sample(device_id=device.id, metric='vendor.power', value=0, unit='W',
                    source='VENDOR_CLOUD', source_timestamp=None, quality='UNVERIFIED',
                    binding_id='SIM-BINDING').model_dump(mode='json')
    cloud_latest(store, device.id, {'samples': [sample], 'received_at': utcnow().isoformat(),
                                 'native': {'dataList': [{'key': 'api_key', 'value': 'SIM-LEGACY-CANARY'}],
                                            'reason': 'Bearer SIM-LEGACY-CANARY'}})
    before = store.get('latest', device.id)
    store.audit('telemetry', {'event': 'collection_error', 'reason': 'api-key=SIM-ERROR-CANARY'}, device.site_id)
    response = client.post('/api/login', json={'username': 'viewer', 'password': PASSWORD}, headers={'Origin': ORIGIN})
    assert response.status_code == 200
    for path in ('/api/fleet', f'/api/devices/{device.id}', f'/api/data-sources?site_id={device.site_id}'):
        response = client.get(path)
        assert response.status_code == 200, response.text
        assert 'SIM-LEGACY-CANARY' not in response.text
        assert 'SIM-ERROR-CANARY' not in response.text
    latest = ctl.latest(ctl.device(device.id))
    assert latest['samples'][0]['value'] == 0
    assert latest['native']['dataList'][0]['value'] == '[REDACTED]'
    assert store.get('latest', device.id) == before
    assert client.get('/api/devices/other-device').status_code == 403


def test_export_redacts_credentials_and_preserves_formula_protection():
    from solar_fleet.journal_api import csv_safe
    from solar_fleet.workspaces import csv_text

    assert csv_safe('=SUM(1,2)') == "'=SUM(1,2)"
    assert csv_safe('power=12.3; token=SIM-CANARY') == 'power=12.3; token=[REDACTED]'
    exported = csv_text([{'notes': {'api-key': 'SIM-CANARY'}, 'name': '=SUM(1,2)'}], ['notes', 'name'])
    assert 'SIM-CANARY' not in exported
    assert '[REDACTED]' in exported and "'=SUM(1,2)" in exported


@pytest.mark.parametrize('typed', [False, True])
def test_configuration_read_masks_nested_secrets_but_preserves_transport_input(local, store, device, monkeypatch, typed):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    from cloud_fixture import cloud_latest
    from conftest import ORIGIN, PASSWORD

    from solar_fleet.domain import Configuration

    client, ctl = local
    cloud_latest(store, device.id, {'samples': []})
    payload = {'api-key': 'SIM-CONFIG-CANARY', 'reserve_soc': 25,
               'fields': [{'name': 'wifi_password', 'value': 'SIM-CONFIG-CANARY'}]}
    result = Configuration(values=payload) if typed else payload
    adapter = SimpleNamespace(configuration=AsyncMock(return_value=result), close=AsyncMock())
    ctl.adapters[device.integration_id] = adapter
    monkeypatch.setattr(ctl.registry, 'describe', lambda vendor: {'features': ['configuration']})
    response = client.post('/api/login', json={'username': 'viewer', 'password': PASSWORD}, headers={'Origin': ORIGIN})
    headers = {'Origin': ORIGIN, 'X-CSRF-Token': response.json()['csrf']}
    response = client.post(f'/api/devices/{device.id}/configuration', json={}, headers=headers)
    assert response.status_code == 200, response.text
    assert 'SIM-CONFIG-CANARY' not in response.text
    assert (response.json()['values'] if typed else response.json())['reserve_soc'] == 25
    assert payload['api-key'] == 'SIM-CONFIG-CANARY'
    adapter.configuration.assert_awaited_once()
    assert client.post('/api/devices/other-device/configuration', json={}, headers=headers).status_code == 403


@pytest.mark.parametrize('key', [
    'api_key', 'API-Key', 'X-Api-Key', 'private.key', 'signingKey',
    'Set-Cookie', 'session-id', 'client secret', 'credentials',
    'Access.Token', 'Authorization', 'password_sha256',
])
def test_sensitive_field_variants_are_redacted_in_nested_payload_and_audit(store, key):
    payload = {'devices': [{'metadata': {key: 'SIM-SECRET-CANARY', 'power': 12.3}}]}
    safe = redact(payload)
    assert 'SIM-SECRET-CANARY' not in json.dumps(safe)
    assert safe['devices'][0]['metadata']['power'] == 12.3
    assert payload['devices'][0]['metadata'][key] == 'SIM-SECRET-CANARY'
    store.audit('security', payload)
    assert 'SIM-SECRET-CANARY' not in json.dumps(store.audit_rows('security'))


def test_redactor_preserves_authorized_measurements_and_handles_tuple():
    assert redact({'serial': 'SIM-DEVICE', 'site_id': 'SIM-SITE', 'power': 0}) == {
        'serial': 'SIM-DEVICE', 'site_id': 'SIM-SITE', 'power': 0,
    }
    assert redact(({'api-key': 'SIM-SECRET'},)) == [{'api-key': '[REDACTED]'}]


def test_legacy_audit_is_redacted_on_read_without_changing_signed_history(store, monkeypatch):
    # Simulate a signed row created before the expanded key policy existed.
    with monkeypatch.context() as old_policy:
        old_policy.setattr('solar_fleet.security.redact', lambda value: value)
        store.audit('security', {'api-key': 'SIM-LEGACY-CANARY', 'event': 'legacy'})
    before = tuple(store.db.execute('SELECT body,hash FROM audit').fetchone())
    assert 'SIM-LEGACY-CANARY' not in json.dumps(store.audit_rows('security'))
    assert store.verify_audit()
    assert tuple(store.db.execute('SELECT body,hash FROM audit').fetchone()) == before
