"""Synthetic, outbound-blocked station aggregate contracts; no real accounts."""

from datetime import timedelta

import httpx
import pytest
from pydantic import ValidationError
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_goodwe_station_energy import extended_reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import FLOW, STATISTICS, GoodWePlus, energy_rows, period_energy
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.integration import StationReport


async def test_station_report_scope_sign_units_clock_and_totals():
    calls = []
    def handler(req):
        calls.append(req)
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        a = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match='station_discovery_required'):
            await a.station_report('unrelated')
        assert calls == []
        await a.stations()
        r = await a.station_report('fixture-plant')
        assert r.power == {'pv_w': 0, 'load_w': 1200, 'battery_w': 500, 'grid_w': 1700, 'battery_soc': 40}
        assert r.source_clock == '2026-10-08T06:45:00'
        assert r.periods['today'].export_kwh is None
        assert r.periods['month'].start_date == '2026-10-01'
        assert r.daily_energy[0].generation_kwh == 12
        assert len([c for c in calls if c.url.path == STATISTICS]) == 4


@pytest.mark.parametrize('dimension,bucket,start', [('day', '2026-10-08', '2026-10-08'),
                                                  ('month', '2026-10', '2026-10-01'),
                                                  ('year', '2026', '2026-01-01')])
def test_unit_bearing_calendar_bucket_wins_over_different_flat_summary(dimension, bucket, start):
    data = {'production': 99, 'dataList': [{'item': 'proSystemTotalStats', 'unit': 'kWh',
                                           'statisticsList': [{'date': bucket, 'val': 0}]}]}
    r = period_energy(data, start, '2026-10-08', dimension)
    assert r.generation_kwh == 0 and r.consumption_kwh is None
    data['dataList'][0]['statisticsList'].append({'date': bucket, 'val': 5})
    with pytest.raises(VendorError, match='vendor_invalid_statistics'):
        period_energy(data, start, '2026-10-08', dimension)


@pytest.mark.parametrize('bad', [None, '', 'NaN', 'Infinity', True, [], {}, -1])
async def test_invalid_pv_never_falls_back_to_inverter_ac(bad):
    def handler(req):
        if req.url.path == FLOW:
            return envelope({'pSystem': bad, 'pAc': 123, 'soc': 101, 'refreshTime': 'invalid'})
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        a = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await a.stations()
        r = await a.station_report('fixture-plant')
        assert 'pv_w' not in r.power and 'battery_soc' not in r.power
        assert r.source_clock is None and r.periods == {}


async def test_statistics_failure_is_partial_but_quota_stops_reads():
    count = 0
    def handler(req):
        nonlocal count
        if req.url.path == STATISTICS:
            count += 1
            return envelope(None, code='unavailable' if count < 2 else 'GY0429')
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        a = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await a.stations()
        with pytest.raises(VendorError, match='vendor_rate_limited'):
            await a.station_report('fixture-plant')
        assert count == 2


@pytest.mark.parametrize('unit,dates', [('Wh', ['2026-10-01']), ('kWh', ['2026-10-01', '2026-10-01']),
                                      ('kWh', ['2026-09-30']), ('kWh', ['2026-10-32'])])
def test_energy_rejects_wrong_units_duplicates_and_out_of_range(unit, dates):
    data = {'dataList': [{'item': 'proSystemTotalStats', 'unit': unit,
                         'statisticsList': [{'date': d, 'val': 1} for d in dates]}]}
    with pytest.raises(VendorError, match='vendor_invalid_statistics'):
        energy_rows(data, '2026-10-01', '2026-10-08')


@pytest.mark.parametrize('power', [{'pv_w': float('nan')}, {'grid_w': float('inf')}, {'battery_soc': 101.0}, {'pv_w': -1.0}])
def test_common_contract_rejects_nonfinite_and_invalid_ranges(power):
    with pytest.raises(ValidationError):
        StationReport(station_id='synthetic', power=power)


def test_report_reader_rechecks_scope_binding_credentials_and_failure(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    integration_id = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration_id)
    url = '/api/sites/' + site['id'] + '/vendor-report'
    assert client.get(url).json()['report']['power']['pv_w'] == 0
    # New optional interfaces must survive database JSON (arrays are lists),
    # without hiding the whole station report during strict validation.
    receipt = ctl.store.get('station_report', site['id'])
    receipt['report']['periods']['today']['allocation'] = {
        'status':'REPORTED', 'edges':[{'source':'solar','target':'load','energy_kwh':12.0}],
        'sources_kwh':{'solar':12.0},'targets_kwh':{'load':12.0}}
    ctl.store.put('station_report', site['id'], receipt)
    assert client.get(url).json()['report']['periods']['today']['allocation']['edges'][0]['energy_kwh']==12.0
    config = ctl.store.get('integration', integration_id)
    ctl.store.put('integration', integration_id, {**config, 'enabled': False})
    assert client.get(url).json()['report'] is None
    ctl.store.put('integration', integration_id, {**config, 'credential_revision': 'changed'})
    assert client.get(url).json()['report'] is None
    ctl.store.put('integration', integration_id, config)
    assert ctl.reported_station(site['id']) is not None
    record = ctl.store.get('station_report', site['id'])
    ctl.store.put('station_report', site['id'], {**record, 'report': {**record['report'], 'station_id': 'other-site'}})
    assert ctl.reported_station(site['id']) is None
    ctl.store.put('station_report', site['id'], record)
    for binding in ctl.store.list('binding'):
        if binding['integration_id'] == integration_id:
            ctl.store.put('binding', binding['id'], {**binding, 'telemetry_enabled': False})
    assert ctl.reported_station(site['id']) is None
    assert client.get('/api/sites/unrelated/vendor-report').status_code in (403, 404)
    assert ctl.store.commands() == []


def test_semsplus_hk_overview_automatically_reads_when_collector_receipt_is_missing(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    integration_id = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration_id)
    ctl.store.put('station_report', site['id'], {})

    path = f"/api/sites/{site['id']}/overview"
    snapshot = client.get(path + "-summary").json()
    assert snapshot["vendor_report"] is None and snapshot["vendor_overview_read"]["available"]
    selected = client.post(path + "-reading", headers=headers, json={})
    assert selected.status_code == 200
    report = selected.json()["report"]
    assert report["power"]["pv_w"] == 0
    assert report["control_eligible"] is False
    assert client.get(path + "-summary").json()["vendor_report"] == report
    assert client.post(path + "-reading", headers=headers, json={}).json() == selected.json()
    assert ctl.store.commands() == []


def test_bad_optional_station_payload_keeps_good_device_receipt(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    integration_id = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']

    async def invalid_report(_adapter, station_id, *, current=None):
        return StationReport(station_id=station_id, power={'battery_soc': 200.0})

    monkeypatch.setattr(GoodWePlus, 'station_report', invalid_report)
    result = client.post('/api/readings/refresh', json={}, headers=headers)
    assert result.status_code == 200 and result.json()['state'] == 'PARTIAL'
    status = ctl.store.get('integration_state', integration_id)
    assert status['station_report_error'] == 'vendor_station_report_unavailable'
    assert status['requested'] >= status['received'] > 0
    equipment = next(x for x in ctl.devices() if x.integration_id == integration_id and x.type == 'INVERTER')
    assert ctl.collection_receipt(equipment)['has_values'] is True
    assert status['batch_devices']['INVERTER']['with_values'] >= 1
    for key in ('requested', 'received'):
        assert sum(group[key] for group in status['batch_devices'].values()) == status[key]
    assert ctl.reported_station(equipment.site_id) is None
    assert ctl.store.commands() == []


def test_station_refreshes_at_account_cadence_not_fifteen_minutes(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    calls, _ = transport(monkeypatch, ctl)
    integration_id = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    assert client.post('/api/sync', json={}, headers=headers).status_code == 200
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration_id)
    report = ctl.store.get('station_report', site['id'])
    state = ctl.store.get('integration_state', integration_id)
    age = (utcnow() - timedelta(seconds=301)).isoformat()
    ctl.store.put('station_report', site['id'], {**report, 'received_at': age})
    ctl.store.put('integration_state', integration_id, {**state, 'last_attempt': age})
    ctl.last_poll = 0
    before = len([c for c in calls if c.url.path == FLOW])
    assert client.post('/api/sync', json={}, headers=headers).status_code == 200
    assert len([c for c in calls if c.url.path == FLOW]) == before + 1
    assert ctl.reported_station(site['id'])['collection_interval_seconds'] == 60
    ctl.last_poll = 0
    assert client.post('/api/sync', json={}, headers=headers).status_code == 200
    assert len([c for c in calls if c.url.path == FLOW]) == before + 1  # no quota bypass
    device = next(d for d in ctl.devices() if d.integration_id == integration_id)
    assert ctl.latest(device)['collection_interval_seconds'] == 60
    assert ctl.store.commands() == []


def test_receipt_deadline_is_fixed_and_distinct_from_vendor_clock(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    calls, _ = transport(monkeypatch, ctl)
    integration_id = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration_id)
    record = ctl.store.get('station_report', site['id'])
    received = utcnow()
    ctl.store.put('station_report', site['id'], {**record, 'received_at': received.isoformat()})
    before = len(calls)
    for age, expired in [(-6, True), (-5, False), (0, False), (299, False), (300, True), (360, True)]:
        monkeypatch.setattr('solar_fleet.controller.utcnow', lambda: received + timedelta(seconds=age))
        report = ctl.reported_station(site['id'])
        assert report['receipt_valid_until'] == (received + timedelta(seconds=300)).isoformat()
        assert report['receipt_expired'] is expired
        assert report['received_at'] == received.isoformat()
        assert report['source_clock'] == record['report']['source_clock']
        assert report['source_timezone'] is None and not report['control_eligible']
        assert report['periods'] == record['report']['periods']  # history is not instantaneous power
    assert len(calls) == before  # local reads cannot poll the vendor or renew freshness
    assert ctl.store.commands() == []


@pytest.mark.parametrize('dates', [
    [('2026-02-29', '2026-02-29')], [('2026-10-01', '2026-10-02')],
    [('2026-10-01', '2026-10-01'), ('2026-10-01', '2026-10-01')],
    [('20261001', '20261001')], [('bad', 'bad')],
])
def test_daily_contract_rejects_invalid_dates_ranges_and_duplicates(dates):
    with pytest.raises(ValidationError):
        StationReport(station_id='synthetic', daily_energy=[
            {'start_date': start, 'end_date': end, 'generation_kwh': 0.0} for start, end in dates])


def test_daily_contract_preserves_zero_missing_and_leap_day():
    report = StationReport(station_id='synthetic', daily_energy=[
        {'start_date': '2024-02-29', 'end_date': '2024-02-29', 'generation_kwh': 0.0}])
    assert report.daily_energy[0].generation_kwh == 0.0
    assert report.daily_energy[0].consumption_kwh is None


def test_extended_station_energy_survives_ingestion_storage_and_scoped_api(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    calls, _ = transport(monkeypatch, ctl, extended_reply)
    linked = client.post('/api/connections/goodwe', json=BODY, headers=headers)
    assert linked.status_code == 201
    integration_id = linked.json()['id']
    assert client.post('/api/sync', json={}, headers=headers).status_code == 200
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration_id)
    saved = ctl.store.get('station_report', site['id'])['report']
    url = '/api/sites/' + site['id'] + '/vendor-report'
    before = len(calls)
    report = client.get(url).json()['report']
    assert report['periods'] == saved['periods']
    for period in report['periods'].values():
        assert period['charge_kwh'] == 0.0 and period['discharge_kwh'] == 2.5
        assert period['self_use_kwh'] == 4.0 and period['self_use_percent'] == 37.0
        assert period['contribution_percent'] == 51.0 and period['import_kwh'] is None
    assert report['daily_energy_status'] == 'REPORTED'
    assert report['daily_energy'][0]['self_use_kwh'] == 4.0
    assert report['daily_energy'][0]['contribution_percent'] is None
    assert report['source_timezone'] is None and report['control_eligible'] is False
    overview = client.get('/api/sites/' + site['id'] + '/overview-summary').json()
    assert overview['vendor_report']['periods'] == report['periods']
    assert len(calls) == before  # local API reads cannot trigger another vendor poll
    assert ctl.store.commands() == []
    login(local, 'viewer')
    assert client.get(url).status_code == 403


@pytest.mark.parametrize("binding_changed", [False, True])
def test_closed_energy_period_preserves_calendar_and_revalidates_binding(local, monkeypatch, binding_changed):
    from datetime import datetime, timezone
    from json import loads

    client, ctl = local
    headers = login(local)
    monkeypatch.setattr("solar_fleet.station_history_fetch.utcnow",
                        lambda: datetime(2026, 11, 3, tzinfo=timezone.utc))
    interval = {"start_day": "2026-10-26", "end_day": "2026-11-01"}
    queries = []

    def handler(req):
        if req.url.path == STATISTICS:
            body = loads(req.content)
            if body.get("startTime") == interval["start_day"] + " 00:00:00":
                queries.append(body)
                if binding_changed:
                    binding = next(row for row in ctl.store.list("binding") if row["site_id"] == site["id"])
                    ctl.store.put("binding", binding["id"], {**binding, "telemetry_enabled": False})
                return envelope({"dataList": [{"item": "proSystemTotalStats", "unit": "kWh",
                    "statisticsList": [{"date": "2026-11-01", "val": 2}, {"date": "2026-10-26", "val": 0}]}]})
        return reply(req)

    calls, _ = transport(monkeypatch, ctl, handler)
    integration_id = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    site = next(row for row in ctl.store.list("site") if row.get("integration_id") == integration_id)
    record = ctl.store.get("station_report", site["id"])
    record["report"]["source_timezone"] = "UTC+07:00"
    ctl.store.put("station_report", site["id"], record)
    path = f"/api/sites/{site['id']}/station-energy-period"
    before = len(calls)
    metadata = client.get(path).json()
    assert metadata["fetch_available"] and metadata["context"]
    assert "power" not in metadata["vendor_report"]
    assert client.post(path, headers=headers, json={"start_day": "2026-11-03", "end_day": "2026-11-03"}).json()[
        "error"] == "station_energy_period_invalid"
    assert client.post(path, headers=headers, json={"start_day": "2026-09-30", "end_day": "2026-11-01"}).status_code == 422
    assert len(calls) == before

    fetched = client.post(path, headers=headers, json=interval)
    assert len(queries) == 1 and queries[0]["dimension"] == "day"
    assert queries[0]["startTime"] == "2026-10-26 00:00:00" and queries[0]["endTime"] == "2026-11-01 23:59:59"
    if binding_changed:
        assert fetched.status_code == 409 and fetched.json()["error"] == "vendor_read_context_changed"
        assert not ctl.store.audit_rows("station_energy_period_read")
        return
    assert fetched.status_code == 200, fetched.json()
    result = fetched.json()
    assert result["context"] == metadata["context"]
    assert result["quality"] == "VENDOR_REPORTED" and result["control_eligible"] is False
    assert [(row["start_date"], row["generation_kwh"], row["consumption_kwh"]) for row in result["daily_energy"]] == [
        ("2026-10-26", 0, None), ("2026-11-01", 2, None)]
    assert ctl.store.get("station_report", site["id"]) == record
    assert client.post(path, headers=headers, json=interval).json()["error"] == "station_history_read_cooldown"
    assert len(queries) == 1
    assert len(ctl.store.audit_rows("station_energy_period_read")) == 1
    assert not ctl.store.commands()
    viewer = login(local, "viewer")
    assert client.get(path).status_code == 403
    assert client.post(path, headers=viewer, json=interval).status_code == 403
