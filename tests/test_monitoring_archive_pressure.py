"""History saturation must not freeze live monitoring; physical guards remain."""

from datetime import timedelta

from test_goodwe_connection import BODY, transport
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow
from solar_fleet.observation_history import ArchiveBackpressure, ArchiveLimits


def test_logical_history_full_keeps_latest_and_exposes_durable_gap(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    account = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    ctl.store.archive_limits = ArchiveLimits(receipts=0)
    result = client.post('/api/readings/refresh', json={}, headers=headers)
    assert result.status_code == 200
    assert result.json()['state'] == 'UPDATED_HISTORY_PAUSED'
    state = ctl.store.get('integration_state', account)
    assert state['state'] == 'CONNECTED' and state['archive_state'] == 'BACKPRESSURE'
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == account)
    report = ctl.store.get('station_report', site['id'])
    assert report['report']['power']['load_w'] == 1200
    assert report['curve_checkpoint'] == {}
    devices = [d for d in ctl.devices() if d.integration_id == account]
    assert any(ctl.store.get('latest', d.id) for d in devices)
    assert ctl.store.db.execute('SELECT receipts FROM observation_budget').fetchone()[0] == 0
    assert len(ctl.store.list('archive_gap')) == 1
    status = client.get(f'/api/sites/{site["id"]}/analytics/status').json()
    assert status['archive']['gaps'][0]['skipped_receipts'] > 0
    assert client.get('/api/sites/sim-site/analytics/status').json()['archive']['gaps'] == []
    # An explicit empty checkpoint means no curve minutes were archived. Never
    # reconstruct it from the live report on a later saturated poll.
    old = (utcnow() - timedelta(minutes=10)).isoformat()
    ctl.store.put('station_report', site['id'], {
        **report, 'received_at': old,
        'report': {**report['report'], 'power_curve': [{'timestamp': old, 'pv_w': 1}]},
    })
    ctl.store.put('integration_state', account, {**state, 'last_attempt': old})
    ctl.budgets.events.clear()
    ctl.last_poll = 0
    assert client.post('/api/readings/refresh', json={}, headers=headers).json()['state'] == 'UPDATED_HISTORY_PAUSED'
    report = ctl.store.get('station_report', site['id'])
    assert report['curve_checkpoint'] == {}
    # Recover only the capacity in the fixture: production never raises it.
    ctl.store.archive_limits = ArchiveLimits()
    old = (utcnow() - timedelta(minutes=10)).isoformat()
    ctl.store.put('integration_state', account, {**state, 'last_attempt': old})
    ctl.store.put('station_report', site['id'], {**report, 'received_at': old})
    ctl.budgets.events.clear()
    ctl.last_poll = 0
    assert client.post('/api/readings/refresh', json={}, headers=headers).json()['state'] == 'UPDATED'
    assert ctl.store.db.execute('SELECT receipts FROM observation_budget').fetchone()[0] > 0
    assert len(ctl.store.list('archive_gap')) == 1  # Recovery does not erase the gap.
    assert ctl.store.list('archive_gap')[0]['active'] is False
    assert ctl.store.list('archive_gap')[0]['resumed_at']
    assert not ctl.store.commands()


def test_physical_disk_guard_still_blocks_ingest_when_logical_history_is_full(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    account = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    ctl.store.archive_limits = ArchiveLimits(receipts=0)
    # This controller fixture is in-memory; exercise propagation separately
    # from the on-disk capacity check covered in test_observation_archive.
    def full_disk(*args, **kwargs):
        raise ArchiveBackpressure('archive_database_high_water')
    monkeypatch.setattr('solar_fleet.observation_history.check_disk_headroom', full_disk)
    result = client.post('/api/readings/refresh', json={}, headers=headers).json()
    assert result['state'] == 'FAILED'
    assert ctl.store.get('integration_state', account)['error'] == 'archive_database_high_water'
    assert not ctl.store.list('archive_gap')
    assert not ctl.store.list('station_report')
    assert not ctl.store.commands()
