"""Per-inverter reports: synthetic-only identifiers and transport."""

from datetime import datetime, timedelta, timezone

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import GoodWePlus, device_report
from solar_fleet.controller import Controller


def point(code, value, unit, group='ac'):
    return {'key': 'telemetry:' + group + ':' + code, 'value': value, 'unit': unit}


def test_device_report_separates_ac_dc_and_rejects_ambiguous_units_missing_zero():
    report = device_report('fixture', [point('pAc', 5, 'kW'), point('pDc', 0, 'kW'),
                                      point('Temperature', 34, '℃')],
                           [point('proPvStatsToday', '12.5', 'kWh'), point('proCharStatsToday', 0, 'kWh'),
                            point('proDischarStatsToday', 1, 'Wh'), point('ratedPower', 10, 'kW')], counters_available=True)
    assert report.ac_kw == 5 and report.pv_dc_kw == 0 and report.rated_kw == 10
    assert report.periods['today'].charge_kwh == 0 and report.periods['today'].discharge_kwh is None
    assert report.source_clock is None and report.temperature_c == 34
    bad = device_report('fixture', [point('pAc', 5, 'kW'), point('pAc', 2, 'kW', 'other')], [], counters_available=False)
    assert bad.ac_kw is None and bad.pv_dc_kw is None and bad.periods == {}


async def test_counter_error_keeps_telemetry_without_reusing_previous_counts():
    def handler(req):
        if req.url.path.endswith('/telecounting'):
            return envelope(None, 'DENIED')
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        a = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await a.stations()
        await a.devices('fixture-plant')
        rows = await a.latest(['fixture-inverter'])
        assert rows[0]['reported']['ac_kw'] == 0
        assert rows[0]['reported']['periods'] == {}
        assert rows[0]['reported']['counters_available'] is False


def test_device_scoped_report_persists_without_becoming_good_sample(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    iid = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    device = next(d for d in ctl.devices() if d.integration_id == iid and d.type == 'INVERTER')
    report = ctl.latest(device)['reported']
    assert report['serial'] == device.vendor_id and report['periods']['today']['generation_kwh'] == 7.5
    assert all(s['quality'] != 'GOOD' for s in ctl.latest(device)['samples'])
    inventory = client.get('/api/fleet/devices-overview').json()['devices']
    assert next(d for d in inventory if d['id'] == device.id)['vendor_report'] == report
    device_flow = client.get('/api/journal/realtime/' + device.id).json()['energy_flow']
    assert device_flow['scope']['device_id'] == device.id
    assert device_flow['inverter_ac_w'] == report['ac_kw'] * 1000
    assert device_flow['load_w'] is None
    assert device_flow['channels']['inverter_ac_w']['quality'] == 'VENDOR_REPORTED'
    assert device_flow['channels']['inverter_ac_w']['measurement_fresh'] is False
    assert device_flow['channels']['inverter_ac_w']['source_timestamp'] is None
    assert device_flow['has_readings'] is True
    assert device_flow['quality'] == 'PARTIAL'
    row = ctl.store.get('latest', device.id)
    received = datetime.fromisoformat(row['received_at'])
    cadence = ctl.latest(device)['collection_interval_seconds']
    deadline = received + timedelta(seconds=max(300, cadence * 2 + 120))
    for now, expired in ((deadline - timedelta(seconds=1), False), (deadline, True)):
        monkeypatch.setattr('solar_fleet.controller.utcnow', lambda: now)
        detail = ctl.latest(device)
        assert detail['receipt_valid_until'] == deadline.isoformat()
        assert detail['receipt_expired'] is expired
        assert detail['reported'] == report  # Historical counters are still available.
        flow = client.get('/api/journal/realtime/' + device.id).json()['energy_flow']
        assert flow['inverter_ac_w'] == (None if expired else report['ac_kw'] * 1000)
        assert flow['load_w'] is None
        assert flow['has_readings'] is not expired
        assert flow['quality'] == ('MISSING' if expired else 'PARTIAL')
        inventory = client.get('/api/fleet/devices-overview').json()['devices']
        meta = next(d for d in inventory if d['id'] == device.id)['vendor_receipt']
        assert meta['received_at'] == row['received_at'] and meta['receipt_expired'] is expired
        assert meta['receipt_valid_until'] == detail['receipt_valid_until']
        assert 'receipt_valid_until' not in ctl.store.get('latest', device.id)
    for invalid in (None, '2026-10-09T00:00:00', 'invalid'):
        ctl.store.put('latest', device.id, {**row, 'received_at': invalid})
        assert ctl.latest(device)['receipt_expired'] is True
        assert ctl.latest(device)['reported'] == report
    ctl.store.put('latest', device.id, {**row, 'reported': {**report, 'serial': 'unrelated'}})
    assert ctl.latest(device)['reported'] is None
    assert ctl.store.commands() == []


@pytest.mark.parametrize('ac_kw,pv_kw,pv_receipt_w', [
    (0, 0, 900), (2.5, None, None), (None, 0, None), (None, None, None),
    (None, None, 0), (None, None, 412.5),
])
def test_device_report_flow_availability_counts_zero_not_metadata(local, monkeypatch, ac_kw, pv_kw, pv_receipt_w):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    iid = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    device = next(d for d in ctl.devices() if d.integration_id == iid and d.type == 'INVERTER')
    row = ctl.store.get('latest', device.id)
    ctl.store.put('latest', device.id, {**row, 'reported': {
        **row['reported'], 'ac_kw': ac_kw, 'pv_dc_kw': pv_kw,
        'received_pv_input_w': pv_receipt_w}})
    flow = client.get('/api/journal/realtime/' + device.id).json()['energy_flow']
    assert flow['pv_w'] == (pv_kw * 1000 if pv_kw is not None else pv_receipt_w)
    present = any(value is not None for value in (ac_kw, pv_kw, pv_receipt_w))
    assert flow['has_readings'] is present
    assert flow['quality'] == ('PARTIAL' if present else 'MISSING')
    assert flow['topology_verified'] is False
    for key in ('inverter_ac_w', 'pv_w'):
        if flow[key] is not None:
            assert flow['channels'][key]['quality'] == 'VENDOR_REPORTED'
            assert flow['channels'][key]['measurement_fresh'] is False
            assert flow['channels'][key]['source_timestamp'] is None
    assert all(flow[key] is None for key in ('grid_w', 'battery_w', 'battery_soc', 'eps_w', 'load_w'))
    assert ctl.store.commands() == []


@pytest.mark.parametrize('received', [None, True, 'bad', '2026-10-09T00:00:00',
                                     '9999-12-31T23:59:59+00:00'])
def test_receipt_window_rejects_invalid_timestamp_without_raising(received):
    assert Controller.receipt_window(received, 300) == {'receipt_valid_until': None, 'receipt_expired': True}


def test_receipt_window_future_tolerance_and_cadence(monkeypatch):
    now = datetime(2026, 10, 9, tzinfo=timezone.utc)
    monkeypatch.setattr('solar_fleet.controller.utcnow', lambda: now)
    assert Controller.receipt_window((now + timedelta(seconds=6)).isoformat(), 300)['receipt_expired']
    assert not Controller.receipt_window((now + timedelta(seconds=5)).isoformat(), 300)['receipt_expired']
    assert Controller.receipt_window(now.isoformat(), 300)['receipt_valid_until'] == (now + timedelta(seconds=720)).isoformat()


@pytest.mark.parametrize('value', ['NaN', 'Infinity', -1, None, True])
def test_invalid_device_counters_stay_missing(value):
    report = device_report('fixture', [], [point('proPvStatsToday', value, 'kWh')], counters_available=True)
    assert report.periods == {}
