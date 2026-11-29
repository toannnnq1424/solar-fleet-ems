"""Capacity policy tests use only synthetic local stores."""
from dataclasses import replace

import pytest
from test_observation_archive import archive as archive
from test_observation_archive import reading
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.archive_capacity import MIB, CapacityChange, capacity_status, change_capacity
from solar_fleet.domain import SafetyError
from solar_fleet.observation_history import ArchiveBackpressure, ArchiveLimits
from solar_fleet.storage import Store


def change(limit=512 * MIB, revision=0, confirmed=True):
    return CapacityChange(limit_bytes=limit, expected_revision=revision, confirmed=confirmed)


def test_policy_persists_without_changing_data_guards_or_gaps(archive):
    archive.add_samples([reading()])
    archive.put('archive_gap', 'fixture', {'active': True})
    before = {table: [tuple(row) for row in archive.db.execute('SELECT * FROM ' + table)]
              for table in ('observation_rows', 'observation_receipts', 'observation_payloads', 'observation_budget')}
    old = archive.archive_limits
    result = change_capacity(archive, change(), 'fixture-admin')
    assert result['revision'] == 1 and result['limit_bytes'] == 512 * MIB
    assert archive.archive_limits == replace(old, bytes=512 * MIB)
    assert archive.get('archive_gap', 'fixture')['active'] is True
    for table, rows in before.items():
        assert rows == [tuple(row) for row in archive.db.execute('SELECT * FROM ' + table)]
    assert len(archive.audit_rows('archive_capacity_changed')) == 1
    assert archive.verify_audit()
    path = archive.db.execute('PRAGMA database_list').fetchone()[2]
    reopened = Store(path)
    assert reopened.archive_limits.bytes == 512 * MIB
    reopened.close()
    explicit = Store(path, archive_limits=ArchiveLimits(bytes=123))
    assert explicit.archive_limits.bytes == 123
    explicit.close()
    with pytest.raises(SafetyError, match='archive_capacity_changed'):
        change_capacity(archive, change(), 'fixture-admin')
    change_capacity(archive, change(revision=1), 'fixture-admin')
    assert len(archive.audit_rows('archive_capacity_changed')) == 1


def test_no_confirmation_invalid_limit_or_full_disk_never_mutates(archive, monkeypatch):
    for request in [change(confirmed=False), change(limit=10), change(limit=1024*MIB)]:
        with pytest.raises(SafetyError):
            change_capacity(archive, request, 'fixture')
    monkeypatch.setattr('solar_fleet.archive_capacity.check_disk_headroom',
                        lambda *args: (_ for _ in ()).throw(ArchiveBackpressure('archive_disk_headroom')))
    with pytest.raises(ArchiveBackpressure):
        change_capacity(archive, change(), 'fixture')
    assert archive.get('archive_policy', 'global') is None
    assert archive.archive_limits.bytes == 256 * MIB
    assert not archive.audit_rows('archive_capacity_changed')


def test_audit_failure_rolls_back_policy_and_memory(archive, monkeypatch):
    monkeypatch.setattr(archive, 'audit', lambda *args: (_ for _ in ()).throw(RuntimeError('fixture')))
    with pytest.raises(RuntimeError):
        change_capacity(archive, change(), 'fixture')
    assert archive.get('archive_policy', 'global') is None
    assert archive.archive_limits.bytes == 256 * MIB


def test_reduction_below_usage_and_nested_transaction_are_rejected(archive):
    change_capacity(archive, change(), 'fixture')
    archive.db.execute('UPDATE observation_budget SET bytes=? WHERE id=1', (300*MIB,))
    with pytest.raises(SafetyError, match='below_usage'):
        change_capacity(archive, change(limit=256*MIB, revision=1), 'fixture')
    with archive.transaction(), pytest.raises(SafetyError, match='nested_transaction'):
        change_capacity(archive, change(limit=768*MIB, revision=1), 'fixture')
    assert capacity_status(archive)['revision'] == 1


@pytest.mark.parametrize('account', ['viewer', 'operator', 'engineer', 'scoped-admin', 'other'])
def test_only_global_admin_can_read_or_change_capacity(local, account):
    client, ctl = local
    headers = login(local, account)
    assert client.get('/api/archive/capacity').status_code == 403
    assert client.post('/api/archive/capacity', json=change().model_dump(), headers=headers).status_code == 403
    assert ctl.store.get('archive_policy', 'global') is None


def test_admin_api_csrf_schema_revision_and_no_commands(local):
    client, ctl = local
    headers = login(local)
    assert client.get('/api/archive/capacity').json()['revision'] == 0
    body = change().model_dump()
    assert client.post('/api/archive/capacity', json=body).status_code == 403
    assert client.post('/api/archive/capacity', json={**body, 'purge': True}, headers=headers).status_code == 422
    assert client.post('/api/archive/capacity', json={**body, 'confirmed': 'true'}, headers=headers).status_code == 422
    result = client.post('/api/archive/capacity', json=body, headers=headers)
    assert result.status_code == 200 and result.json()['limit_bytes'] == 512*MIB
    assert client.post('/api/archive/capacity', json=body, headers=headers).status_code == 409
    assert not ctl.store.commands()
