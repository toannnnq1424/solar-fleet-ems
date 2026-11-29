"""Lossless storage migration: synthetic databases only, no vendor calls."""
import importlib.util
import sqlite3
import zlib
from dataclasses import replace
from pathlib import Path

import pytest
from test_observation_archive import archive as archive
from test_observation_archive import reading

from solar_fleet.domain import Principal, Role, SafetyError
from solar_fleet.observation_history import (
    ArchiveBackpressure,
    compact_payloads,
    digest,
    pack_payload,
    unpack_payload,
)
from solar_fleet.semantic_analytics import AnalyticsService
from solar_fleet.storage import Store


def legacy_payloads(store):
    """Reconstruct v1 TEXT storage and its exact budget for upgrade tests."""
    for row in store.db.execute('SELECT site_id,hash,body FROM observation_payloads').fetchall():
        if not isinstance(row['body'], bytes):
            continue
        text = unpack_payload(row['body'], row['hash'])
        store.db.execute('UPDATE observation_payloads SET body=? WHERE site_id=? AND hash=?',
                         (text, row['site_id'], row['hash']))
        store.db.execute('UPDATE observation_budget SET bytes=bytes+? WHERE id=1',
                         (len(text.encode()) - len(row['body']),))


def test_compaction_preserves_every_payload_hash_row_receipt_and_restart(archive):
    for n in range(3):
        archive.archive_receipt(site_id='S', device_id='D', integration_id='I', binding_id='B',
                               source='VENDOR_CLOUD', received_at=reading().received_at,
                               payload={'large': 'điện mặt trời ' * 3000, 'n': n})
    legacy_payloads(archive)
    originals = {r['hash']: r['body'] for r in archive.db.execute('SELECT hash,body FROM observation_payloads')}
    receipts = [tuple(r) for r in archive.db.execute('SELECT * FROM observation_receipts')]
    before = archive.db.execute('SELECT bytes FROM observation_budget').fetchone()[0]
    saved = compact_payloads(archive, batch_size=2)
    assert saved > 0
    assert archive.db.execute("SELECT count(*) FROM observation_payloads WHERE typeof(body)='text'").fetchone()[0] == 1
    saved += compact_payloads(archive, batch_size=2)
    assert compact_payloads(archive) == 0
    assert archive.db.execute('SELECT bytes FROM observation_budget').fetchone()[0] == before - saved
    assert receipts == [tuple(r) for r in archive.db.execute('SELECT * FROM observation_receipts')]
    path = archive.db.execute('PRAGMA database_list').fetchone()[2]
    reopened = Store(path)
    try:
        assert {r['hash']: unpack_payload(r['body'], r['hash']) for r in
                reopened.db.execute('SELECT hash,body FROM observation_payloads')} == originals
        assert reopened.db.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
        assert reopened.db.execute('PRAGMA foreign_key_check').fetchall() == []
    finally:
        reopened.close()


def test_saturated_legacy_budget_recovers_without_increasing_limit(archive):
    archive.archive_receipt(site_id='S', device_id='D', integration_id='I', binding_id='B',
                           source='VENDOR_CLOUD', received_at=reading().received_at,
                           payload={'large': 'repeat' * 15000})
    legacy_payloads(archive)
    used = archive.db.execute('SELECT bytes FROM observation_budget').fetchone()[0]
    archive.archive_limits = replace(archive.archive_limits, bytes=used + 1)
    archive.add_samples([reading(42)])
    assert archive.history('D')[0]['value'] == 42
    assert archive.db.execute('SELECT bytes FROM observation_budget').fetchone()[0] < used
    assert archive.archive_limits.bytes == used + 1


def test_outer_transaction_failure_rolls_back_compaction_too(archive):
    archive.add_samples([reading()])
    legacy_payloads(archive)
    before = [tuple(r) for r in archive.db.execute('SELECT * FROM observation_payloads')]
    budget = tuple(archive.db.execute('SELECT * FROM observation_budget').fetchone())
    with pytest.raises(RuntimeError):
        with archive.transaction():
            compact_payloads(archive)
            raise RuntimeError('fixture aborted ingest')
    assert before == [tuple(r) for r in archive.db.execute('SELECT * FROM observation_payloads')]
    assert budget == tuple(archive.db.execute('SELECT * FROM observation_budget').fetchone())


@pytest.mark.parametrize('body', [b'broken', zlib.compress(b'x' * 5000), zlib.compress(b'valid') + b'extra'])
def test_payload_decoder_rejects_corrupt_bombs_and_trailing_bytes(body):
    with pytest.raises(SafetyError, match='archive_payload_corrupt'):
        unpack_payload(body, digest('valid'), limit=1000)


def test_both_storage_encodings_validate_original_hash():
    for text in ('x', 'điện' * 500):
        assert unpack_payload(pack_payload(text), digest(text)) == text
        with pytest.raises(SafetyError, match='archive_payload_corrupt'):
            unpack_payload(pack_payload(text), digest('different'))


def test_disk_guard_and_corruption_cannot_be_hidden_by_compression(archive):
    archive.add_samples([reading()])
    legacy_payloads(archive)
    archive.archive_limits = replace(archive.archive_limits, database_bytes=1)
    with pytest.raises(ArchiveBackpressure, match='archive_database_high_water'):
        compact_payloads(archive)
    archive.archive_limits = replace(archive.archive_limits, database_bytes=1024**3)
    archive.db.execute("UPDATE observation_payloads SET body=?", ('bad' * 1000,))
    with pytest.raises(SafetyError, match='archive_payload_corrupt'):
        compact_payloads(archive)


def test_global_capacity_is_admin_only_and_gap_not_erased(archive):
    service = AnalyticsService(archive)
    viewer = Principal(id='v', role=Role.VIEWER, site_ids=['S'])
    scoped_admin = Principal(id='a', role=Role.ADMIN, site_ids=['S'])
    admin = Principal(id='a', role=Role.ADMIN, site_ids=['*'])
    assert service.status('S', viewer)['archive']['capacity'] is None
    assert service.status('S', scoped_admin)['archive']['capacity'] is None
    assert service.status('S', admin)['archive']['capacity']['limit_bytes'] == archive.archive_limits.bytes


def test_readonly_archive_verifier_detects_changed_immutable_records(archive, tmp_path):
    spec = importlib.util.spec_from_file_location('archive_verify', Path(__file__).resolve().parents[1] / 'scripts/verify_observation_archive.py')
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    archive.add_samples([reading()])
    baseline = tmp_path / 'baseline.sqlite'
    with sqlite3.connect(baseline) as backup:
        archive.db.backup(backup)
    path = archive.db.execute('PRAGMA database_list').fetchone()[2]
    result = verifier.verify(path, baseline)
    assert result['state'] == 'PASS'
    assert result['baseline_immutable_records_verified']['observation_receipts'] == 1
    readonly = verifier.connect(path)
    try:
        with pytest.raises(sqlite3.OperationalError, match='readonly'):
            readonly.execute('DELETE FROM observation_rows')
    finally:
        readonly.close()
    archive.db.execute("UPDATE observation_receipts SET kind='tampered-fixture'")
    with pytest.raises(RuntimeError, match='archive_immutable_record_changed'):
        verifier.verify(path, baseline)
