"""Scoped optional native alarm pages do not become persisted incidents."""

import pytest
from test_device_charts import setup_reader
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.vendor_alarm_history import (
    VendorAlarmCurve,
    VendorAlarmHistory,
    VendorAlarmHistoryEntry,
    VendorCurrentAlarms,
)

PATH = '/api/devices/sim-device/vendor-alarm-history'
SCOPE_PATH = '/api/incidents/vendor-alarm-scope'
CURVE_PATH = '/api/devices/sim-device/vendor-alarm-curve'
QUERY = {'start_day': '2026-10-01', 'end_day': '2026-10-28', 'status': 'all', 'page': 1}


def result(serial, query):
    return VendorAlarmHistory(serial=serial, query=query, total=1, entries=[VendorAlarmHistoryEntry(
        number=1, title='Grid voltage', state='recovered', level='fault',
        occurred_text='2026-10-02 13:00:00', recovered_text='2026-10-02 13:01:00')])


def test_optional_native_alarm_read_has_auth_csrf_scope_and_zero_retention(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    assert client.post(PATH, json=QUERY).status_code in (401, 403)
    headers = login(local, 'viewer')
    assert client.post(PATH, json=QUERY, headers=headers).json()['available'] is False
    calls = []
    async def read(serial, query):
        calls.append((serial, query.model_dump()))
        return result(serial, query)
    adapter.vendor_alarm_history = read
    assert client.post(PATH, json=QUERY).status_code == 403
    kinds = ('alerts', 'incident', 'alarm_receipt', 'alarm_source_state', 'vendor_alarm_history')
    before = {kind: len(ctl.store.list(kind)) for kind in kinds}
    response = client.post(PATH, json=QUERY, headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body['available'] and body['source'] == 'VENDOR_ALARM_HISTORY'
    assert body['control_eligible'] is False and body['source_timestamp'] is None
    assert 'serial' not in body and body['query'] == {**QUERY, 'date_basis': 'occurrence'}
    assert calls == [(ctl.device('sim-device').vendor_id, {**QUERY, 'date_basis': 'occurrence'})]
    assert {kind: len(ctl.store.list(kind)) for kind in kinds} == before
    assert not ctl.store.commands()
    assert client.post(PATH, json=QUERY, headers=login(local, 'other')).status_code in (403, 404)
    assert len(calls) == 1


def test_event_curve_api_checks_scope_and_reference(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    headers = login(local, 'viewer')
    reference = 'e' * 32
    calls = []

    async def read(serial, query):
        calls.append(query.reference)
        return VendorAlarmCurve(serial=serial, reference=reference, occurred_text='2026-10-02 13:00:00',
                                points=[{'time': '2026-10-02 13:01:00', 'power_kw': 0}])

    adapter.vendor_alarm_curve = read
    assert client.post(CURVE_PATH, json={'reference': reference}).status_code == 403
    assert client.post(CURVE_PATH, json={'reference': reference, 'warningId': 'private'},
                       headers=headers).status_code == 422
    assert calls == []
    data = client.post(CURVE_PATH, json={'reference': reference}, headers=headers).json()
    assert data['available'] and 'serial' not in data and data['points'][0]['power_kw'] == 0
    assert client.post(CURVE_PATH, json={'reference': 'f' * 32}, headers=headers).status_code == 409
    assert not ctl.store.commands() and not ctl.store.list('vendor_alarm_curve')


@pytest.mark.parametrize('mutation', ['serial', 'query', 'control', 'source', 'raw', 'naive',
    'binding', 'binding_aba', 'session', 'integration', 'site'])
def test_invalid_page_or_changed_authority_never_returns_private_rows(local, monkeypatch, mutation):
    client, ctl, adapter, binding_id = setup_reader(local, monkeypatch)
    async def read(serial, query):
        page = result(serial, query)
        if mutation == 'serial':
            page.serial = 'another'
        elif mutation == 'query':
            page.query = query.model_copy(update={'status': 'recovered'})
        elif mutation == 'control':
            page.control_eligible = True
        elif mutation == 'source':
            page.source_timestamp = '2026-10-28T00:00:00Z'
        elif mutation == 'raw':
            return {**page.model_dump(), 'raw': 'PRIVATE_CANARY'}
        elif mutation == 'naive':
            page.received_at = page.received_at.replace(tzinfo=None)
        elif mutation in ('binding', 'binding_aba'):
            old = ctl.store.get('binding', binding_id)
            ctl.store.put('binding', binding_id, {**old, 'telemetry_enabled': False})
            if mutation == 'binding_aba':
                ctl.store.put('binding', binding_id, old)
        elif mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        elif mutation == 'integration':
            d = ctl.device('sim-device')
            old = ctl.store.get('integration', d.integration_id)
            ctl.store.put('integration', d.integration_id, {**old, 'enabled': False})
        elif mutation == 'site':
            d = ctl.device('sim-device')
            old = ctl.store.get('site', d.site_id)
            ctl.store.put('site', d.site_id, {**old, 'name': 'Changed'})
        return page
    adapter.vendor_alarm_history = read
    response = client.post(PATH, json=QUERY, headers=login(local))
    assert response.status_code in (401, 403, 409)
    assert 'Grid voltage' not in response.text and 'PRIVATE_CANARY' not in response.text
    assert not ctl.store.list('vendor_alarm_history') and not ctl.store.commands()


@pytest.mark.parametrize('change', [{'start_day': '2026-02-30'}, {'end_day': '2026-09-30'},
    {'start_day': '2026-09-01'}, {'page': True}, {'page': 101}, {'status': 'all;secret'},
    {'sn': 'foreign'}, {'start_day': '2026-10-01T00:00:00Z'}])
def test_client_cannot_expand_native_alarm_query_or_target(local, monkeypatch, change):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    calls = []
    async def read(*args):
        calls.append(args)
        raise AssertionError('Invalid query reached transport')
    adapter.vendor_alarm_history = read
    response = client.post(PATH, json={**QUERY, **change}, headers=login(local))
    assert response.status_code == 422 and not calls and not ctl.store.commands()


def test_plant_scope_projects_only_matching_inverter_revisions(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    inverter = ctl.device("sim-device").model_copy(update={"type": "INVERTER"})
    ctl.store.put("device", inverter.id, inverter.model_dump(mode="json"))
    meter = inverter.model_copy(update={"id": "meter", "type": "METER"})
    ctl.store.put("device", meter.id, meter.model_dump(mode="json"))
    async def unexpected_read(*args):
        raise AssertionError("Checking plant membership must not contact the vendor")
    adapter.vendor_alarm_history = unexpected_read

    request = {"site_id": "sim-site", "device_id": ["sim-device", "other-device", "meter", "absent"]}
    assert client.get(SCOPE_PATH, params=request).status_code == 401
    login(local, "other")
    assert client.get(SCOPE_PATH, params=request).status_code == 403
    login(local)
    response = client.get(SCOPE_PATH, params=request)
    assert response.status_code == 200
    assert set(response.json()) == {"site_id", "site_revision", "devices"}
    assert set(response.json()["devices"]) == {"sim-device"}
    assert inverter.vendor_id not in response.text

    moved = inverter.model_copy(update={"site_id": "other-site"})
    ctl.store.put("device", moved.id, moved.model_dump(mode="json"))
    assert client.get(SCOPE_PATH, params=request).json()["devices"] == {}
    ctl.store.put("device", inverter.id, inverter.model_dump(mode="json"))
    assert client.get(SCOPE_PATH, params=request).json()["devices"] != response.json()["devices"]
    assert not ctl.store.commands()


@pytest.mark.parametrize("params", [
    {"site_id": "sim-site"},
    {"site_id": "sim-site", "device_id": list("abcde")},
    {"site_id": "sim-site", "device_id": ["same", "same"]},
    {"site_id": "sim-site", "device_id": ""},
    {"site_id": "sim-site", "device_id": "x" * 201},
])
def test_plant_scope_rejects_unbounded_or_ambiguous_targets(local, params):
    client, _ = local
    login(local, "viewer")
    assert client.get(SCOPE_PATH, params=params).status_code == 422


def test_iv_wiring_reader_projects_only_authorized_inverter_status(local, monkeypatch):
    client, ctl, adapter, _ = setup_reader(local, monkeypatch)
    inverter = ctl.device("sim-device").model_copy(update={"type": "INVERTER"})
    ctl.store.put("device", inverter.id, inverter.model_dump(mode="json"))
    path = "/api/devices/sim-device/inverter-wiring-status"
    calls = []

    async def read(serial):
        calls.append(serial)
        return {"serial": serial, "state": "NOT_CONFIGURED"}

    adapter.inverter_wiring_status = read
    assert client.post(path, json={}).status_code in (401, 403)
    assert client.post(path, json={}, headers=login(local, "other")).status_code in (403, 404)
    response = client.post(path, json={}, headers=login(local, "viewer"))
    assert response.status_code == 200
    assert response.json() == {"available": True, "device_id": inverter.id, "state": "NOT_CONFIGURED"}
    assert calls == [inverter.vendor_id]
    assert not ctl.store.commands()

def test_current_alarms_recheck_device_binding_and_remain_read_only(local, monkeypatch):
    client, ctl, adapter, binding_id = setup_reader(local, monkeypatch)
    path = "/api/devices/sim-device/vendor-current-alarms"
    assert client.get(path).status_code in (401, 403)
    login(local, "viewer")
    assert client.get(path).json() == {"device_id": "sim-device", "available": False}
    calls = []
    async def read(serial):
        calls.append(serial)
        if len(calls) == 2:
            binding = ctl.store.get("binding", binding_id)
            ctl.store.put("binding", binding_id, {**binding, "telemetry_enabled": False})
        return VendorCurrentAlarms(serial=serial, entries=[{"code": "50", "event": "low_battery"}])
    adapter.vendor_current_alarms = read
    response = client.get(path)
    assert response.status_code == 200
    body = response.json()
    assert body["available"] and body["source"] == "VENDOR_CURRENT_ALARMS"
    assert "serial" not in body and body["entries"][0]["event"] == "low_battery"
    login(local, "other")
    assert client.get(path).status_code in (403, 404)
    assert len(calls) == 1
    login(local, "viewer")
    assert client.get(path).status_code == 409
    assert len(calls) == 2
    assert not ctl.store.commands() and not ctl.store.list("vendor_current_alarms")
