"""Synthetic-only day rollover, correction, identity and scope acceptance."""
from datetime import UTC, datetime, timedelta

import pytest
from test_observation_archive import archive as archive
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import Principal, Role, SafetyError
from solar_fleet.station_history import StationHistory, station_zone

WHO = Principal(id='viewer', role=Role.VIEWER, site_ids=['S'])


def current(store, site='S', zone='UTC+07:00'):
    store.put('station_report', site, {'id': site, 'integration_id': 'I',
              'report': {'station_id': 'P', 'source_timezone': zone}})


def receipt(store, *, n=0, site='S', integration='I', station='P', zone='UTC+07:00', points=None):
    store.archive_receipt(site_id=site, device_id=None, integration_id=integration,
        binding_id=integration, source='VENDOR_CLOUD', kind='station_power_curve',
        received_at=datetime(2020, 1, 3, tzinfo=UTC) + timedelta(seconds=n),
        payload={'station_id': station, 'source_timezone': zone, 'points': points or [
            {'timestamp': '2020-01-01T17:00:00Z', 'values': {'pv_w': 0.0, 'battery_w': -20.0}}]})


def test_rollover_uses_station_day_and_last_correction_including_null(archive):
    current(archive)
    receipt(archive, points=[
        {'timestamp': '2020-01-01T16:59:00Z', 'values': {'pv_w': 5.0}},
        {'timestamp': '2020-01-01T17:00:00Z', 'values': {'pv_w': 10.0}}])
    receipt(archive, n=1, points=[
        {'timestamp': '2020-01-01T17:00:00+00:00', 'values': {'pv_w': None, 'battery_w': -20.0}}])
    service = StationHistory(archive)
    data = service.read('S', WHO)
    assert data['day'] == '2020-01-02'
    assert data['available_dates'] == ['2020-01-02', '2020-01-01']
    assert data['power_curve'][0]['values'] == {'pv_w': None, 'battery_w': -20.0}
    assert not data['coverage_complete'] and not data['control_eligible']
    assert service.read('S', WHO, '2020-01-01')['power_curve'][0]['values']['pv_w'] == 5
    assert service.read('S', WHO, '2020-01-03')['state'] == 'EMPTY'


def test_different_station_integration_zone_and_site_are_not_merged(archive):
    current(archive)
    for args in ({'station':'OTHER'}, {'integration':'OTHER'}, {'zone':'UTC'}, {'site':'OTHER'}):
        receipt(archive, **args)
    assert StationHistory(archive).read('S', WHO)['state'] == 'EMPTY'
    with pytest.raises(SafetyError, match='site_access_denied'):
        StationHistory(archive).read('OTHER', WHO)


@pytest.mark.parametrize('day', ['20200101', '2020-02-30', "2020-01-01' OR 1=1", ''])
def test_invalid_dates_fail_explicitly(archive, day):
    with pytest.raises(SafetyError, match='invalid_history_day'):
        StationHistory(archive).read('S', WHO, day)


def test_query_budget_is_visible_and_does_not_write(archive, monkeypatch):
    current(archive)
    receipt(archive)
    receipt(archive, n=1)
    monkeypatch.setattr('solar_fleet.station_history.MAX_RECEIPTS', 1)
    before = archive.db.total_changes
    data = StationHistory(archive).read('S', WHO)
    assert data['truncated'] and data['receipts_scanned'] == 1
    assert archive.db.total_changes == before


def test_bad_payload_not_disguised_as_empty_history(archive):
    current(archive)
    receipt(archive)
    archive.db.execute("UPDATE observation_payloads SET body='corrupt'")
    with pytest.raises(SafetyError, match='archive_payload_corrupt'):
        StationHistory(archive).read('S', WHO)


@pytest.mark.parametrize('zone', ['UTC+15:00', 'UTC+14:01', 'UTC+07:99', 'unknown', None])
def test_missing_invalid_timezone_never_uses_server_timezone(archive, zone):
    current(archive, zone=zone)
    assert station_zone(zone) is None
    assert StationHistory(archive).read('S', WHO)['state'] == 'SOURCE_UNAVAILABLE'


def test_api_requires_session_and_scope_and_stays_readonly(local):
    client, ctl = local
    assert client.get('/api/sites/sim-site/station-history').status_code == 401
    login(local, 'viewer')
    current(ctl.store, 'sim-site')
    receipt(ctl.store, site='sim-site')
    response = client.get('/api/sites/sim-site/station-history?day=2020-01-02')
    assert response.status_code == 200 and len(response.json()['power_curve']) == 1
    assert client.get('/api/sites/other-site/station-history').status_code == 403
    assert client.get('/api/sites/sim-site/station-history?day=wrong').status_code >= 400
    assert ctl.store.commands() == []


def test_iana_day_dst_and_future_points_remain_separate(archive):
    current(archive, zone='America/New_York')
    receipt(archive, zone='America/New_York', points=[
        {'timestamp':'2020-03-08T04:59:00Z', 'values':{'pv_w':1.0}},
        {'timestamp':'2020-03-08T05:00:00Z', 'values':{'pv_w':2.0}},
        {'timestamp':'2020-03-09T03:59:00Z', 'values':{'pv_w':3.0}},
        {'timestamp':'2099-03-09T03:59:00Z', 'values':{'pv_w':99.0}},
    ])
    result = StationHistory(archive).read('S', WHO, '2020-03-08')
    assert result['available_dates'] == ['2020-03-08','2020-03-07']
    assert [p['values']['pv_w'] for p in result['power_curve']] == [2,3]


def test_byte_budget_returns_partial_marker_and_slots_recover(archive, monkeypatch):
    current(archive)
    receipt(archive)
    service = StationHistory(archive)
    monkeypatch.setattr('solar_fleet.station_history.MAX_BYTES', 1)
    assert service.read('S', WHO)['truncated']
    assert service.slots.acquire(blocking=False)
    assert service.slots.acquire(blocking=False)
    with pytest.raises(SafetyError, match='analytics_query_budget_or_busy'):
        service.read('S', WHO)
    service.slots.release()
    service.slots.release()
