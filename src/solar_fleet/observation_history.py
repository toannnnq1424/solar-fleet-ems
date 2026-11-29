"""Bounded, local receipt archive owned by Store's existing ingest transaction.

No retention deletion, network sink, scheduler, or migration of invented history.
Budgets account UTF-8 payloads plus conservative row/index overhead; physical
database/WAL and free-disk guards are separate from that logical accounting.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import zlib
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from .domain import SafetyError, utcnow
from .security import redact


@dataclass(frozen=True)
class ArchiveLimits:
    receipts: int = 100_000
    observations: int = 1_000_000
    bytes: int = 256 * 1024 * 1024
    receipt_bytes: int = 2 * 1024 * 1024
    batch_points: int = 2000
    database_bytes: int = 1024 * 1024 * 1024
    free_disk_bytes: int = 64 * 1024 * 1024


class ArchiveBackpressure(SafetyError):
    pass


def compact(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def unpack_payload(body, expected_hash, *, limit=2 * 1024 * 1024):
    """Read legacy JSON or bounded lossless zlib; hashes always cover original JSON."""
    if isinstance(body, bytes):
        decoder = zlib.decompressobj()
        try:
            raw = decoder.decompress(body, limit + 1)
        except zlib.error:
            raise SafetyError("archive_payload_corrupt") from None
        if len(raw) > limit or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
            raise SafetyError("archive_payload_corrupt")
        try:
            text = raw.decode("utf-8")
        except UnicodeError:
            raise SafetyError("archive_payload_corrupt") from None
    else:
        text = body
    if not isinstance(text, str) or len(text.encode()) > limit or digest(text) != expected_hash:
        raise SafetyError("archive_payload_corrupt")
    return text


def pack_payload(text):
    raw = text.encode()
    packed = zlib.compress(raw, level=6)
    return packed if len(packed) < len(raw) else text


def compact_payloads(store, *, batch_size=128):
    """Bounded, transactional migration. No receipt, row or original byte is lost.

    SQLite accepts BLOB values in the legacy TEXT-affinity column. Readers distinguish
    storage type, so references and immutable SHA-256 identifiers remain unchanged.
    The budget retains its row/index allowance and subtracts only exact byte savings.
    No VACUUM, purge, re-timestamping, external file or increased quota.
    """
    if not isinstance(batch_size, int) or not 1 <= batch_size <= 128:
        raise SafetyError('archive_maintenance_batch_limit')
    saved = 0
    with store.transaction() as db:
        cursor = db.execute("SELECT cursor FROM archive_maintenance WHERE id=1").fetchone()[0]
        candidates = db.execute(
            "SELECT rowid,site_id,hash,body FROM observation_payloads "
            "WHERE typeof(body)='text' AND length(body)>512 AND rowid>? ORDER BY rowid LIMIT ?",
            (cursor, batch_size),
        )
        rows, raw_bytes = [], 0
        for row in candidates:
            size = len(row['body'].encode())
            if rows and raw_bytes + size > 8 * 1024 * 1024:
                break
            rows.append(row)
            raw_bytes += size
        candidates.close()
        check_disk_headroom(store, 2 * raw_bytes)
        for row in rows:
            cursor = row['rowid']
            original = unpack_payload(row['body'], row['hash'], limit=store.archive_limits.receipt_bytes)
            packed = pack_payload(original)
            if not isinstance(packed, bytes):
                continue
            # Verify the actual representation before replacing it.
            if unpack_payload(packed, row['hash'], limit=store.archive_limits.receipt_bytes) != original:
                raise SafetyError("archive_payload_corrupt")
            db.execute("UPDATE observation_payloads SET body=? WHERE site_id=? AND hash=?",
                       (packed, row['site_id'], row['hash']))
            saved += len(original.encode()) - len(packed)
        if saved:
            db.execute("UPDATE observation_budget SET bytes=bytes-? WHERE id=1 AND bytes>=?", (saved, saved))
            if db.execute('SELECT changes()').fetchone()[0] != 1:
                raise SafetyError('archive_budget_inconsistent')
        db.execute('UPDATE archive_maintenance SET cursor=?,saved_bytes=saved_bytes+? WHERE id=1', (cursor, saved))
    return saved


def instant(value):
    value = datetime.fromisoformat(value) if isinstance(value, str) else value
    if value.tzinfo is None:
        raise SafetyError("archive_timezone_required")
    return value.astimezone(UTC).isoformat()


def check_disk_headroom(store, added_bytes):
    """Physical safety applies to live ingestion even when history is saturated."""
    db, limits = store.db, store.archive_limits
    path = db.execute("PRAGMA database_list").fetchone()[2]
    if not path:
        return
    wal = Path(path + "-wal")
    physical = db.execute("PRAGMA page_count").fetchone()[0] * db.execute("PRAGMA page_size").fetchone()[0]
    physical += wal.stat().st_size if wal.exists() else 0
    if physical + added_bytes > limits.database_bytes:
        raise ArchiveBackpressure("archive_database_high_water")
    if shutil.disk_usage(Path(path).parent).free < limits.free_disk_bytes + added_bytes:
        raise ArchiveBackpressure("archive_disk_headroom")


def initialize_archive(db):
    # Independent additive migration ledger; do not downgrade legacy user_version.
    db.executescript("""
        CREATE TABLE IF NOT EXISTS data_platform_migrations(version INTEGER PRIMARY KEY,applied_at TEXT);
        CREATE TABLE IF NOT EXISTS observation_payloads(
            site_id TEXT NOT NULL,hash TEXT NOT NULL,body TEXT NOT NULL,
            PRIMARY KEY(site_id,hash));
        CREATE TABLE IF NOT EXISTS observation_receipts(
            id TEXT PRIMARY KEY,site_id TEXT NOT NULL,device_id TEXT,integration_id TEXT NOT NULL,
            binding_id TEXT NOT NULL,source TEXT NOT NULL,kind TEXT NOT NULL,
            received_at TEXT NOT NULL,persisted_at TEXT NOT NULL,payload_hash TEXT NOT NULL,
            fingerprint TEXT NOT NULL,point_count INTEGER NOT NULL,
            FOREIGN KEY(site_id,payload_hash) REFERENCES observation_payloads(site_id,hash));
        CREATE INDEX IF NOT EXISTS observation_receipts_scope
            ON observation_receipts(site_id,received_at DESC,id);
        CREATE INDEX IF NOT EXISTS observation_receipts_station_curve
            ON observation_receipts(site_id,kind,integration_id,received_at DESC,id);
        CREATE TABLE IF NOT EXISTS observation_rows(
            id TEXT PRIMARY KEY,receipt_id TEXT NOT NULL REFERENCES observation_receipts(id),
            site_id TEXT NOT NULL,device_id TEXT NOT NULL,binding_id TEXT NOT NULL,source TEXT NOT NULL,
            metric TEXT NOT NULL,value REAL,unit TEXT,source_timestamp TEXT,received_at TEXT NOT NULL,
            quality TEXT NOT NULL,evidence TEXT NOT NULL,previous_id TEXT,change_kind TEXT NOT NULL,
            projection_hash TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS observation_rows_projection ON observation_rows(projection_hash);
        CREATE INDEX IF NOT EXISTS observation_rows_scope
            ON observation_rows(site_id,received_at DESC,id);
        CREATE INDEX IF NOT EXISTS observation_rows_event
            ON observation_rows(site_id,device_id,binding_id,source,metric,source_timestamp,received_at DESC);
        CREATE INDEX IF NOT EXISTS observation_rows_channel
            ON observation_rows(site_id,device_id,binding_id,source,metric,received_at DESC);
        CREATE TABLE IF NOT EXISTS observation_budget(
            id INTEGER PRIMARY KEY CHECK(id=1),receipts INTEGER NOT NULL,
            observations INTEGER NOT NULL,bytes INTEGER NOT NULL);
        INSERT OR IGNORE INTO observation_budget VALUES(1,0,0,0);
        INSERT OR IGNORE INTO data_platform_migrations VALUES(1,strftime('%Y-%m-%dT%H:%M:%fZ','now'));
        CREATE TABLE IF NOT EXISTS archive_maintenance(
            id INTEGER PRIMARY KEY CHECK(id=1),cursor INTEGER NOT NULL,saved_bytes INTEGER NOT NULL);
        INSERT OR IGNORE INTO archive_maintenance VALUES(1,0,0);
        INSERT OR IGNORE INTO data_platform_migrations VALUES(2,strftime('%Y-%m-%dT%H:%M:%fZ','now'));
    """)


def append_receipt(store, *, site_id, device_id, integration_id, binding_id, source,
                   received_at, samples=(), payload=None, kind="telemetry", receipt_id=None):
    """Replay key is a receipt identity, never value or source time alone.

    Sample received_at participates in fallback identity for existing agent/local
    callers. Controller supplies one collector receive time and a receipt UUID.
    """
    limits = store.archive_limits
    if len(samples) > limits.batch_points:
        raise ArchiveBackpressure("archive_batch_point_limit")
    received_at = instant(received_at)
    bodies = [s.model_dump(mode="json") for s in samples]
    content = compact(redact({"schema_version": 1, "samples": [
        {k: v for k, v in s.items() if k not in ("received_at", "latency_ms", "stale")}
        for s in bodies
    ], "native": payload}))
    payload_hash = digest(content)
    stored_content = pack_payload(content)
    envelope = [site_id, device_id, integration_id, binding_id, str(source), kind,
                received_at, payload_hash, [s["received_at"] for s in bodies]]
    fingerprint = digest(compact(envelope))
    receipt_id = digest(compact([site_id, receipt_id])) if receipt_id else fingerprint
    if len(content.encode()) > limits.receipt_bytes:
        raise ArchiveBackpressure("archive_receipt_byte_limit")
    with store.transaction() as db:
        prior = db.execute("SELECT fingerprint FROM observation_receipts WHERE id=?", (receipt_id,)).fetchone()
        if prior:
            if prior[0] != fingerprint:
                raise SafetyError("archive_receipt_identity_conflict")
            return receipt_id
        rows = []
        # A repeated channel inside one batch is invalid, not an accidental overwrite.
        channels = set()
        for s in samples:
            if s.device_id != device_id or s.binding_id != binding_id or str(s.source) != str(source):
                raise SafetyError("archive_sample_scope_mismatch")
            source_at = instant(s.source_timestamp) if s.source_timestamp else None
            key = (s.metric, source_at)
            if key in channels:
                raise SafetyError("archive_duplicate_channel")
            channels.add(key)
            scope = (site_id, device_id, binding_id, str(source), s.metric)
            previous = db.execute(
                "SELECT id,value,unit,quality,source_timestamp FROM observation_rows "
                "WHERE site_id=? AND device_id=? AND binding_id=? AND source=? AND metric=? "
                "AND source_timestamp IS ? ORDER BY received_at DESC,rowid DESC LIMIT 1",
                (*scope, source_at),
            ).fetchone() if source_at else None
            same_event = previous is not None
            if previous is None:
                previous = db.execute(
                    "SELECT id,value,unit,quality,source_timestamp FROM observation_rows "
                    "WHERE site_id=? AND device_id=? AND binding_id=? AND source=? AND metric=? "
                    "ORDER BY received_at DESC,rowid DESC LIMIT 1", scope,
                ).fetchone()
            changed = previous is not None and tuple(previous)[1:4] != (s.value, s.unit, s.quality)
            change = ("correction" if same_event and changed else "repeated_event" if same_event
                      else "changed" if changed else "unchanged" if previous else "first")
            rows.append((digest(compact([receipt_id, s.metric, source_at])), receipt_id,
                         *scope[:4], s.metric, s.value, s.unit, source_at, instant(s.received_at),
                         s.quality, compact(s.evidence_ids), previous["id"] if previous else None, change,
                         digest(s.model_dump_json())))
        existing_payload = db.execute(
            "SELECT 1 FROM observation_payloads WHERE site_id=? AND hash=?", (site_id, payload_hash)
        ).fetchone()
        payload_bytes = len(stored_content) if isinstance(stored_content, bytes) else len(stored_content.encode())
        added_bytes = (0 if existing_payload else payload_bytes + 256)
        added_bytes += len(compact(envelope).encode()) + 1024
        added_bytes += sum(len(compact(row).encode()) + 1024 for row in rows)
        usage = db.execute("SELECT * FROM observation_budget WHERE id=1").fetchone()
        check_disk_headroom(store, added_bytes)
        # Gradually migrate legacy payloads before the budget fills; a saturated
        # store gets a bounded recovery batch on each collector attempt.
        if usage['bytes'] + added_bytes > limits.bytes * 0.8:
            compact_payloads(store)
            usage = db.execute("SELECT * FROM observation_budget WHERE id=1").fetchone()
        if (usage["receipts"] + 1 > limits.receipts
                or usage["observations"] + len(rows) > limits.observations
                or usage["bytes"] + added_bytes > limits.bytes):
            raise ArchiveBackpressure("archive_capacity_exceeded")
        db.execute("INSERT OR IGNORE INTO observation_payloads VALUES(?,?,?)", (site_id, payload_hash, stored_content))
        db.execute("INSERT INTO observation_receipts VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                   (receipt_id, site_id, device_id, integration_id, binding_id, str(source), kind,
                    received_at, utcnow().isoformat(), payload_hash, fingerprint, len(rows)))
        db.executemany("INSERT INTO observation_rows VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)
        db.execute("UPDATE observation_budget SET receipts=receipts+1,observations=observations+?,"
                   "bytes=bytes+? WHERE id=1", (len(rows), added_bytes))
        return receipt_id
