"""Bounded RAM snapshots and vendor-on-demand use synthetic stores only."""
from dataclasses import replace

import pytest
from test_goodwe_connection import BODY, transport
from test_observation_archive import reading
from test_station_history_fetch import setup
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.archive_capacity import capacity_status
from solar_fleet.data_policy import VOLATILE_KINDS, DisplayCache
from solar_fleet.domain import SafetyError
from solar_fleet.observation_history import ArchiveBackpressure
from solar_fleet.storage import Store


@pytest.fixture
def demand(tmp_path):
    store = Store(tmp_path / 'fixture.sqlite')
    store.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    yield store
    store.close()


@pytest.mark.parametrize('kind', sorted(VOLATILE_KINDS))
def test_snapshot_never_hits_disk_and_restart_clears_it(demand, kind):
    demand.put(kind, 'D', {'value': 0, 'nested': {'value': 1}})
    value = demand.get(kind, 'D')
    value['nested']['value'] = 2
    assert demand.get(kind, 'D')['nested']['value'] == 1
    assert demand.list(kind) == [{'value': 0, 'nested': {'value': 1}}]
    assert not demand.db.execute('SELECT 1 FROM entities WHERE kind=?', (kind,)).fetchone()
    assert not demand.db.execute('SELECT 1 FROM entity_revisions WHERE kind=?', (kind,)).fetchone()
    reopened = Store(demand.db.execute('PRAGMA database_list').fetchone()[2])
    assert reopened.get(kind, 'D') is None and not reopened.history_enabled
    reopened.close()


def test_reads_do_not_extend_ttl_and_expiry_fences_revisions(demand):
    clock = [0.0]
    demand.display_cache = DisplayCache(ttl=10, clock=lambda: clock[0])
    demand.put('latest', 'D', {'value': 0, 'source_timestamp': '2000-01-01T00:00:00Z'})
    revisions = demand.object_revisions({'latest': ['D']})
    clock[0] = 9
    assert demand.get('latest', 'D')['source_timestamp'].startswith('2000-01-01')
    clock[0] = 10
    assert demand.get('latest', 'D') is None and not demand.list('latest')
    assert demand.object_revisions(revisions) != revisions
    assert demand.display_cache.used_bytes == 0


def test_combined_entry_byte_limits_and_oversize_never_spill(demand):
    demand.display_cache = DisplayCache(max_bytes=80, max_entries=2)
    for kind, key in [('latest', 'A'), ('station_report', 'B'), ('agent_latest', 'C')]:
        demand.put(kind, key, {'value': 0})
    assert demand.get('latest', 'A') is None
    assert len(demand.display_cache.rows) <= 2
    demand.put('latest', 'huge', {'value': 'x' * 81})
    assert demand.get('latest', 'huge') is None
    assert demand.display_cache.used_bytes <= 80
    assert not demand.db.execute("SELECT 1 FROM entities WHERE kind='latest'").fetchone()


def test_savepoint_and_outer_rollback_restore_sql_ram_and_events(demand):
    demand.put('site', 'S', {'id': 'S'})
    demand.put('latest', 'D', {'site_id': 'S', 'value': 1})
    before = demand.display_cache.snapshot()
    events = demand.db.execute('SELECT COUNT(*) FROM ui_events').fetchone()[0]
    with pytest.raises(RuntimeError), demand.transaction():
        demand.put('latest', 'D', {'site_id': 'S', 'value': 2})
        demand.put('site', 'S', {'id': 'S', 'name': 'rollback'})
        raise RuntimeError('fixture')
    assert demand.display_cache.snapshot() == before
    assert demand.get('site', 'S') == {'id': 'S'}
    assert demand.db.execute('SELECT COUNT(*) FROM ui_events').fetchone()[0] == events
    with demand.transaction():
        demand.put('latest', 'D', {'value': 3})
        with pytest.raises(RuntimeError), demand.transaction():
            demand.put('latest', 'D', {'value': 4})
            raise RuntimeError('nested')
        assert demand.get('latest', 'D') == {'value': 3}
    assert demand.get('latest', 'D') == {'value': 3}


def test_poll_samples_receipts_do_not_grow_history_or_bypass_disk_guard(demand):
    demand.add_samples([reading()])
    assert demand.archive_receipt() is None
    assert not demand.history('D')
    for table in ('samples', 'observation_rows', 'observation_receipts', 'observation_payloads'):
        assert demand.db.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0] == 0
    demand.archive_limits = replace(demand.archive_limits, database_bytes=1)
    with pytest.raises(ArchiveBackpressure, match='archive_database_high_water'):
        demand.archive_receipt()


def test_switch_does_not_expose_old_sql_snapshots_or_delete_without_authority(demand):
    demand.put('data_policy', 'global', {'mode': 'LOCAL_ARCHIVE'})
    demand.put('latest', 'D', {'value': 7})
    demand.add_samples([reading()])
    demand.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    assert demand.get('latest', 'D') is None
    assert demand.db.execute("SELECT 1 FROM entities WHERE kind='latest'").fetchone()
    assert demand.db.execute('SELECT COUNT(*) FROM observation_receipts').fetchone()[0] == 1
    assert capacity_status(demand)['data_policy']['persistent_history'] is False
    with pytest.raises(SafetyError, match='data_policy_invalid'):
        demand.put('data_policy', 'global', {'mode': 'unexpected'})
    assert not demand.history_enabled


def test_vendor_day_stays_temporary_keeps_latest_and_never_dispatches(local, monkeypatch):
    client, ctl, _, calls = setup(local, monkeypatch)
    current = ctl.store.get('station_report', 'sim-site')
    ctl.store.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    ctl.store.put('station_report', 'sim-site', current)
    response = client.post('/api/sites/sim-site/station-history/fetch', json={'day': '2026-10-22'}, headers=login(local))
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['power_curve'] and result['archive_state'] == 'DISABLED'
    assert not result['archived'] and not result['control_eligible'] and not result['coverage_complete']
    assert ctl.store.get('station_report', 'sim-site') == current
    assert not ctl.store.db.execute('SELECT 1 FROM observation_receipts').fetchone()
    saved = client.get('/api/sites/sim-site/station-history').json()
    assert saved['source'] == 'VENDOR_ON_DEMAND' and saved['archive_state'] == 'DISABLED'
    assert saved['fetch_available'] and not saved['power_curve'] and not saved['available_dates']
    assert len(calls) == 1 and not ctl.store.commands() and ctl.store.verify_audit()
    assert client.get('/api/archive/capacity').json()['data_policy']['mode'] == 'VENDOR_ON_DEMAND'
    status = client.get('/api/sites/sim-site/analytics/status').json()
    assert status['archive']['state'] == 'DISABLED'


def test_cloud_collection_keeps_display_without_history_or_false_gap(local, monkeypatch):
    client, ctl = local
    ctl.store.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    headers = login(local)
    transport(monkeypatch, ctl)
    account = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    ctl.store.archive_limits = replace(ctl.store.archive_limits, receipts=0)
    response = client.post('/api/readings/refresh', json={}, headers=headers)
    assert response.status_code == 200 and response.json()['state'] == 'UPDATED'
    state = ctl.store.get('integration_state', account)
    assert state['state'] == 'CONNECTED' and state['archive_state'] == 'DISABLED'
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == account)
    assert ctl.reported_station(site['id'])['power']['load_w'] == 1200
    assert ctl.reported_station(site['id'])['persistent_history'] is False
    devices = [d for d in ctl.devices() if d.integration_id == account]
    assert any(ctl.store.get('latest', d.id) for d in devices)
    assert not ctl.store.list('archive_gap') and not ctl.store.commands()
    for table in ('samples', 'observation_rows', 'observation_receipts', 'observation_payloads'):
        assert ctl.store.db.execute('SELECT COUNT(*) FROM ' + table).fetchone()[0] == 0
    assert not ctl.store.db.execute("SELECT 1 FROM entities WHERE kind IN ('latest','station_report')").fetchone()


def test_generated_report_is_labelled_temporary_and_never_persisted(local):
    client, ctl = local
    ctl.store.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    response = client.post('/api/reports/generate', json={'site_id': 'sim-site', 'format': 'html'}, headers=login(local))
    assert response.status_code == 201, response.text
    record = response.json()
    assert record['storage'] == 'TEMPORARY' and record['expires_at']
    assert client.get(record['download_url']).status_code == 200
    assert not ctl.store.db.execute("SELECT 1 FROM entities WHERE kind='report_archive'").fetchone()
    summary = client.get('/api/reports/analytics/summary?site_id=sim-site').json()
    assert summary['storage_mode'] == 'VENDOR_ON_DEMAND'
    ctl.store.display_cache.rows.clear()
    assert client.get(record['download_url']).status_code == 404
