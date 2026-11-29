from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import uuid
from collections.abc import Iterable
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from .data_policy import VOLATILE_KINDS, DisplayCache, history_enabled
from .domain import CommandPlan, CommandStatus, Sample, utcnow
from .observation_history import (
    ArchiveBackpressure,
    ArchiveLimits,
    append_receipt,
    digest,
    initialize_archive,
)
from .streams import initialize_events, invalidation

DEFAULT_RETENTION_DAYS = int(os.environ.get("TELEMETRY_RETENTION_DAYS", "30"))
DEFAULT_MAX_POINTS = int(os.environ.get("MAX_TELEMETRY_POINTS", "1000000"))


def encoded(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


class Store:
    """Single-controller pilot store; explicit schema and bounded telemetry retention."""

    def __init__(self, path: Path | str, *, archive_limits: ArchiveLimits | None = None):
        self.display_cache = DisplayCache()
        self.archive_limits = archive_limits or ArchiveLimits()
        memory = str(path) == ":memory:"
        connection_path = f"file:solar-{uuid.uuid4().hex}?mode=memory&cache=shared" if memory else str(path)
        self.analytics_uri = connection_path if memory else Path(path).resolve().as_uri() + "?mode=ro"
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        # CPython 3.12/3.13 statement-cache reuse can corrupt concurrent read results
        # on a shared connection (python/cpython#118172). This pilot has one controller.
        self.db = sqlite3.connect(
            connection_path, uri=memory, check_same_thread=False, isolation_level=None, timeout=10,
            cached_statements=0
        )
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.db.executescript("""
            PRAGMA journal_mode=WAL;
            PRAGMA foreign_keys=ON;
            CREATE TABLE IF NOT EXISTS entities(kind TEXT,id TEXT,body TEXT NOT NULL,PRIMARY KEY(kind,id));
            CREATE TABLE IF NOT EXISTS entity_revisions(
                kind TEXT,id TEXT,revision INTEGER NOT NULL,PRIMARY KEY(kind,id));
            CREATE TRIGGER IF NOT EXISTS entity_revision_insert AFTER INSERT ON entities
                BEGIN INSERT INTO entity_revisions VALUES(NEW.kind,NEW.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            DROP TRIGGER IF EXISTS entity_revision_update;
            CREATE TRIGGER entity_revision_update AFTER UPDATE ON entities
                WHEN OLD.body IS NOT NEW.body OR OLD.kind IS NOT NEW.kind OR OLD.id IS NOT NEW.id
                BEGIN
                INSERT INTO entity_revisions VALUES(OLD.kind,OLD.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1;
                INSERT INTO entity_revisions(kind,id,revision)
                SELECT NEW.kind,NEW.id,1
                WHERE OLD.kind IS NOT NEW.kind OR OLD.id IS NOT NEW.id
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS entity_revision_delete AFTER DELETE ON entities
                BEGIN INSERT INTO entity_revisions VALUES(OLD.kind,OLD.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS device_read_revision_insert AFTER INSERT ON entities
                WHEN NEW.kind='device'
                BEGIN INSERT INTO entity_revisions VALUES('device_read_identity',NEW.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS device_read_revision_update AFTER UPDATE ON entities
                WHEN (OLD.kind='device' OR NEW.kind='device') AND (
                    OLD.kind IS NOT NEW.kind OR OLD.id IS NOT NEW.id OR
                    CASE WHEN json_valid(OLD.body) AND json_valid(NEW.body) THEN
                        json_remove(OLD.body,'$.last_seen','$.online') IS NOT
                        json_remove(NEW.body,'$.last_seen','$.online')
                    ELSE OLD.body IS NOT NEW.body END)
                BEGIN
                INSERT INTO entity_revisions SELECT 'device_read_identity',OLD.id,1 WHERE OLD.kind='device'
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1;
                INSERT INTO entity_revisions SELECT 'device_read_identity',NEW.id,1 WHERE NEW.kind='device'
                    AND (OLD.kind IS NOT NEW.kind OR OLD.id IS NOT NEW.id)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS device_read_revision_delete AFTER DELETE ON entities
                WHEN OLD.kind='device'
                BEGIN INSERT INTO entity_revisions VALUES('device_read_identity',OLD.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TABLE IF NOT EXISTS secrets(id TEXT PRIMARY KEY,ciphertext BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,password_hash TEXT NOT NULL,
                role TEXT NOT NULL,sites TEXT NOT NULL,permissions TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 1);
            CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL,
                csrf TEXT NOT NULL,expires TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id));
            CREATE TABLE IF NOT EXISTS security_revisions(
                kind TEXT,id TEXT,revision INTEGER NOT NULL,PRIMARY KEY(kind,id));
            CREATE TRIGGER IF NOT EXISTS user_revision_insert AFTER INSERT ON users
                BEGIN INSERT INTO security_revisions VALUES('user',NEW.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS user_revision_update AFTER UPDATE ON users
                WHEN OLD.id IS NOT NEW.id OR OLD.password_hash IS NOT NEW.password_hash
                OR OLD.role IS NOT NEW.role OR OLD.sites IS NOT NEW.sites
                OR OLD.permissions IS NOT NEW.permissions OR OLD.active IS NOT NEW.active
                BEGIN
                INSERT INTO security_revisions VALUES('user',OLD.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1;
                INSERT INTO security_revisions SELECT 'user',NEW.id,1 WHERE OLD.id IS NOT NEW.id
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS user_revision_delete AFTER DELETE ON users
                BEGIN INSERT INTO security_revisions VALUES('user',OLD.id,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS session_revision_insert AFTER INSERT ON sessions
                BEGIN INSERT INTO security_revisions VALUES('session',NEW.token_hash,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS session_revision_update AFTER UPDATE ON sessions
                WHEN OLD.token_hash IS NOT NEW.token_hash OR OLD.user_id IS NOT NEW.user_id
                OR OLD.csrf IS NOT NEW.csrf OR OLD.expires IS NOT NEW.expires
                BEGIN
                INSERT INTO security_revisions VALUES('session',OLD.token_hash,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1;
                INSERT INTO security_revisions SELECT 'session',NEW.token_hash,1
                WHERE OLD.token_hash IS NOT NEW.token_hash
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TRIGGER IF NOT EXISTS session_revision_delete AFTER DELETE ON sessions
                BEGIN INSERT INTO security_revisions VALUES('session',OLD.token_hash,1)
                ON CONFLICT(kind,id) DO UPDATE SET revision=revision+1; END;
            CREATE TABLE IF NOT EXISTS plans(id TEXT PRIMARY KEY,body TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS commands(id TEXT PRIMARY KEY,idempotency_key TEXT NOT NULL UNIQUE,
                plan_id TEXT NOT NULL UNIQUE,device_id TEXT NOT NULL,site_id TEXT NOT NULL,operator_id TEXT NOT NULL,
                status TEXT NOT NULL,order_ids TEXT NOT NULL,updated_at TEXT NOT NULL,error TEXT,
                readback TEXT, FOREIGN KEY(plan_id) REFERENCES plans(id));
            CREATE TABLE IF NOT EXISTS audit(seq INTEGER PRIMARY KEY AUTOINCREMENT,category TEXT NOT NULL,
                site_id TEXT,body TEXT NOT NULL,previous_hash TEXT NOT NULL,hash TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS audit_category_seq ON audit(category,seq DESC);
            CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
                BEGIN SELECT RAISE(ABORT,'audit is append only'); END;
            CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
                BEGIN SELECT RAISE(ABORT,'audit is append only'); END;
            CREATE TABLE IF NOT EXISTS samples(device_id TEXT,metric TEXT,binding_id TEXT,source_ts TEXT,
                received_at TEXT NOT NULL,body TEXT NOT NULL,
                PRIMARY KEY(device_id,metric,binding_id,source_ts));
            CREATE INDEX IF NOT EXISTS samples_time ON samples(received_at);
            CREATE INDEX IF NOT EXISTS samples_lookup ON samples(device_id,metric,received_at DESC);
        """)

        initialize_events(self.db)
        initialize_archive(self.db)
        if archive_limits is None:
            from .archive_capacity import load_capacity
            load_capacity(self)
        if self.db.execute("PRAGMA user_version").fetchone()[0] < 1:
            self.db.execute("PRAGMA user_version=1")
        history_enabled(self)  # Reject corrupt/unknown policies, never silently record.

    @property
    def history_enabled(self):
        return history_enabled(self)

    @contextmanager
    def transaction(self):
        """Atomic synchronous work, including audit writes. Never await inside this scope."""
        with self.lock:
            cache_snapshot = self.display_cache.snapshot()
            if self.db.in_transaction:
                savepoint = "sf_" + uuid.uuid4().hex
                self.db.execute(f"SAVEPOINT {savepoint}")
                try:
                    yield self.db
                    self.db.execute(f"RELEASE SAVEPOINT {savepoint}")
                except BaseException:
                    self.db.execute(f"ROLLBACK TO SAVEPOINT {savepoint}")
                    self.db.execute(f"RELEASE SAVEPOINT {savepoint}")
                    self.display_cache.restore(cache_snapshot)
                    raise
                return
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield self.db
                self.db.commit()
            except BaseException:
                self.db.rollback()
                self.display_cache.restore(cache_snapshot)
                raise

    def close(self):
        self.db.close()

    def put(self, kind: str, id: str, body: dict):
        with self.transaction():
            if kind == 'data_policy' and (id != 'global' or body.get('mode') not in (
                    'VENDOR_ON_DEMAND', 'LOCAL_ARCHIVE')):
                from .domain import SafetyError
                raise SafetyError('data_policy_invalid')
            if kind in VOLATILE_KINDS and not self.history_enabled:
                self.display_cache.put((kind, id), encoded(body))
                invalidation(self, kind, id, body)
                return
            self.db.execute(
                "INSERT INTO entities VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET body=excluded.body",
                (kind, id, encoded(body)),
            )
            invalidation(self, kind, id, body)

    def get(self, kind: str, id: str) -> dict | None:
        if kind in VOLATILE_KINDS:
            with self.lock:
                if not self.history_enabled:
                    body = self.display_cache.get((kind, id))
                    return json.loads(body) if body else None
        row = self.db.execute("SELECT body FROM entities WHERE kind=? AND id=?", (kind, id)).fetchone()
        return json.loads(row[0]) if row else None

    def revisions(self, *kinds: str) -> dict[str, dict[str, int]]:
        """Durable tombstones catch ABA, including SQL deletes; rollback is atomic.

        Kind-wide fences deliberately invalidate unrelated concurrent changes too.
        This is a safety fence, not a multiprocess command serialization mechanism.
        """
        with self.lock:
            self.display_cache.expire()
            return {kind: ({id: self.display_cache.epoch for k, id in self.display_cache.rows if k == kind}
                          if kind in VOLATILE_KINDS and not self.history_enabled else dict(self.db.execute(
                "SELECT id,revision FROM entity_revisions WHERE kind=? ORDER BY id", (kind,)
            ).fetchall())) for kind in kinds}

    def object_revisions(self, selection: dict[str, Iterable[str]]) -> dict[str, dict[str, int]]:
        """Capture only selected identities, including absent rows and tombstones.

        Mapping values are iterables of IDs (snapshot dictionaries work too).
        A returned snapshot can itself be passed here to revalidate the same set.
        Full-body revisions retain heartbeat/write-conflict fencing. The
        device_read_identity projection excludes telemetry-only pulse updates.
        """
        with self.transaction():
            result = {}
            for kind, ids in selection.items():
                keys = tuple(dict.fromkeys(ids))
                if kind in VOLATILE_KINDS and not self.history_enabled:
                    self.display_cache.expire()
                    result[kind] = dict.fromkeys(keys, self.display_cache.epoch)
                    continue
                revisions = result[kind] = dict.fromkeys(keys, 0)
                for offset in range(0, len(keys), 500):
                    chunk = keys[offset:offset + 500]
                    marks = ",".join("?" for _ in chunk)
                    revisions.update(self.db.execute(
                        f"SELECT id,revision FROM entity_revisions WHERE kind=? AND id IN ({marks})",
                        (kind, *chunk),
                    ))
            return result

    def security_revision(self, kind: str, id: str) -> int:
        row = self.db.execute(
            "SELECT revision FROM security_revisions WHERE kind=? AND id=?", (kind, id)
        ).fetchone()
        return row[0] if row else 0

    def list(self, kind: str) -> list[dict]:
        if kind in VOLATILE_KINDS:
            with self.lock:
                if not self.history_enabled:
                    self.display_cache.expire()
                    return [json.loads(row[1]) for (k, _), row in sorted(self.display_cache.rows.items()) if k == kind]
        return [
            json.loads(r[0])
            for r in self.db.execute("SELECT body FROM entities WHERE kind=? ORDER BY id", (kind,))
        ]

    def save_plan(self, plan: CommandPlan):
        self.db.execute("INSERT INTO plans VALUES(?,?)", (plan.id, plan.model_dump_json()))

    def plan(self, id: str) -> CommandPlan | None:
        row = self.db.execute("SELECT body FROM plans WHERE id=?", (id,)).fetchone()
        return CommandPlan.model_validate_json(row[0]) if row else None

    def claim_command(self, plan: CommandPlan, key: str) -> tuple[dict, bool]:
        with self.transaction() as db:
            row = db.execute(
                "SELECT * FROM commands WHERE idempotency_key=? OR plan_id=?", (key, plan.id)
            ).fetchone()
            if row:
                if row["plan_id"] != plan.id or row["idempotency_key"] != key:
                    raise ValueError("idempotency key or plan already used")
                return dict(row), False
            db.execute(
                "INSERT INTO commands VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                (
                    plan.id,
                    key,
                    plan.id,
                    plan.device_id,
                    plan.site_id,
                    plan.operator_id,
                    CommandStatus.CREATED,
                    "[]",
                    utcnow().isoformat(),
                    None,
                    None,
                ),
            )
            return dict(db.execute("SELECT * FROM commands WHERE id=?", (plan.id,)).fetchone()), True

    def command(self, id: str) -> dict | None:
        row = self.db.execute("SELECT * FROM commands WHERE id=?", (id,)).fetchone()
        return dict(row) if row else None

    def update_command(
        self,
        id: str,
        status: CommandStatus,
        *,
        order_ids: list[str] | None = None,
        error: str | None = None,
        readback: dict | None = None,
    ):
        with self.transaction() as db:
            current = db.execute("SELECT order_ids FROM commands WHERE id=?", (id,)).fetchone()
            db.execute(
                "UPDATE commands SET status=?,order_ids=?,updated_at=?,error=?,readback=? WHERE id=?",
                (
                    status,
                    encoded(order_ids) if order_ids is not None else current[0],
                    utcnow().isoformat(),
                    error,
                    encoded(readback) if readback is not None else None,
                    id,
                ),
            )

    def commands(self) -> list[dict]:
        return [dict(r) for r in self.db.execute("SELECT * FROM commands ORDER BY updated_at DESC LIMIT 500")]

    def recover_commands(self):
        # Restart does not mean the inverter did not receive an earlier request.
        inflight = {"CREATED", "VALIDATING", "READY", "SENDING", "ACCEPTED", "WAITING_DEVICE", "VERIFYING"}
        for row in self.commands():
            if row["status"] in inflight:
                self.update_command(
                    row["id"], CommandStatus.TIMEOUT, error="controller_restarted_outcome_unknown"
                )
                self.audit("control", {"command_id": row["id"], "event": "recovery_timeout"}, row["site_id"])

    def audit(self, category: str, body: dict, site_id: str | None = None):
        from .security import redact

        payload = encoded(
            {**redact(body), "timestamp": utcnow().isoformat(), "category": category, "site_id": site_id}
        )
        with self.transaction() as db:
            last = db.execute("SELECT hash FROM audit ORDER BY seq DESC LIMIT 1").fetchone()
            previous = last[0] if last else "0" * 64
            digest = hashlib.sha256((previous + payload).encode()).hexdigest()
            db.execute(
                "INSERT INTO audit(category,site_id,body,previous_hash,hash) VALUES(?,?,?,?,?)",
                (category, site_id, payload, previous, digest),
            )

    def audit_rows(self, category: str) -> list[dict]:
        from .security import redact

        return [
            # Reapply the current display policy to older records; never rewrite
            # the signed payload used by verify_audit().
            dict(r) | {"body": redact(json.loads(r["body"]))}
            for r in self.db.execute(
                "SELECT * FROM audit WHERE category=? ORDER BY seq DESC LIMIT 500", (category,)
            )
        ]

    def verify_audit(self) -> bool:
        previous = "0" * 64
        for r in self.db.execute("SELECT * FROM audit ORDER BY seq"):
            if (
                r["previous_hash"] != previous
                or hashlib.sha256((previous + r["body"]).encode()).hexdigest() != r["hash"]
            ):
                return False
            previous = r["hash"]
        return True

    def add_samples(
        self,
        samples: list[Sample],
        retention_days: int | None = None,
        max_points: int | None = None,
        *,
        archive: bool = True,
    ):
        if not self.history_enabled:
            from .observation_history import check_disk_headroom
            check_disk_headroom(self, 0)
            return  # Current values live in the bounded latest snapshot, not a second time series.
        r_days = retention_days if retention_days is not None else DEFAULT_RETENTION_DAYS
        m_points = max_points if max_points is not None else DEFAULT_MAX_POINTS
        with self.transaction() as db:
            if archive:
                groups = {}
                for s in samples:
                    groups.setdefault((s.device_id, s.binding_id, s.source), {})[s.model_dump_json()] = s
                for (device_id, binding_id, source), unique in groups.items():
                    batch = list(unique.values())
                    device = self.get("device", device_id) or self.get("local_device", device_id) or {}
                    # Historical imports may contain more than one collection batch.
                    # Split bounded receipts inside this same atomic transaction;
                    # capacity failure still rolls back the entire import.
                    for offset in range(0, len(batch), self.archive_limits.batch_points):
                        chunk = batch[offset:offset + self.archive_limits.batch_points]
                        self.archive_receipt(
                            site_id=device.get("site_id", "__unscoped__"), device_id=device_id,
                            integration_id=device.get("integration_id", ""), binding_id=binding_id,
                            source=source, received_at=max(s.received_at for s in chunk), samples=chunk,
                        )
            for s in samples:
                # Current projection only. Durable receipt history above preserves UNKNOWN revisions.
                timestamp = s.source_timestamp.isoformat() if s.source_timestamp else "UNKNOWN"
                db.execute(
                    "INSERT INTO samples VALUES(?,?,?,?,?,?) ON CONFLICT(device_id,metric,binding_id,source_ts) "
                    "DO UPDATE SET received_at=excluded.received_at,body=excluded.body",
                    (
                        s.device_id,
                        s.metric,
                        s.binding_id,
                        timestamp,
                        s.received_at.isoformat(),
                        s.model_dump_json(),
                    ),
                )
            cutoff = (utcnow() - timedelta(days=r_days)).isoformat()
            candidates = db.execute(
                "SELECT rowid,body FROM samples WHERE received_at < ? OR rowid IN "
                "(SELECT rowid FROM samples ORDER BY received_at DESC LIMIT -1 OFFSET ?) LIMIT 2000",
                (cutoff, m_points),
            ).fetchall()
            for row in candidates:
                # Never purge legacy history which has not been durably archived.
                if db.execute("SELECT 1 FROM observation_rows WHERE projection_hash=? LIMIT 1",
                              (digest(row["body"]),)).fetchone():
                    db.execute("DELETE FROM samples WHERE rowid=?", (row["rowid"],))
            if db.execute("SELECT COUNT(*) FROM samples").fetchone()[0] > m_points:
                raise ArchiveBackpressure("sample_projection_capacity_unarchived_history")

    def archive_receipt(self, **envelope):
        if not self.history_enabled:
            from .observation_history import check_disk_headroom
            check_disk_headroom(self, 0)
            return None
        return append_receipt(self, **envelope)

    def history(self, device_id: str, limit: int = 1000) -> list[dict]:
        return [
            json.loads(r[0])
            for r in self.db.execute(
                "SELECT body FROM samples WHERE device_id=? ORDER BY source_ts DESC LIMIT ?",
                (device_id, min(limit, 5000)),
            )
        ]

    def dispatch_observations(self, site_id, device_id, binding_id, source, metrics, start, end):
        """Select the most recent receipt per event, including quality corrections."""
        placeholders = ",".join("?" for _ in metrics)
        bounds = (start.isoformat(), end.isoformat())
        latest = {}

        def consider(row, excluded_events=()):
            try:
                measured_at = datetime.fromisoformat(row["source_timestamp"])
                received_at = datetime.fromisoformat(row["received_at"])
                if not start <= measured_at <= end or received_at > end:
                    return
                key = (row["metric"], measured_at)
                if key in excluded_events:
                    return
                previous = latest.get(key)
                if previous is None or datetime.fromisoformat(previous["received_at"]) <= received_at:
                    latest[key] = row
            except (KeyError, TypeError, ValueError):
                return

        with self.transaction() as db:
            if not self.history_enabled:
                return []
            # Projection rows omit site identity. Exclude known observations
            # from a prior site assignment before considering legacy rows.
            foreign_events = {
                (metric, datetime.fromisoformat(stamp)) for metric, stamp in db.execute(
                    "SELECT metric,source_timestamp FROM observation_rows "
                    "WHERE site_id<>? AND device_id=? AND binding_id=? AND source=? "
                    f"AND metric IN ({placeholders}) "
                    "AND julianday(source_timestamp) BETWEEN julianday(?) AND julianday(?)",
                    (site_id, device_id, binding_id, source, *metrics, *bounds),
                )
            }
            # Legacy and backpressure rows may exist only in the projection.
            for (body,) in db.execute(
                "SELECT body FROM samples WHERE device_id=? AND binding_id=? "
                f"AND metric IN ({placeholders}) "
                "AND julianday(source_ts) BETWEEN julianday(?) AND julianday(?) "
                "AND json_extract(body,'$.source')=? ORDER BY rowid",
                (device_id, binding_id, *metrics, *bounds, source),
            ):
                consider(json.loads(body), foreign_events)
            # Durable rows survive projection pruning and win an equal receipt time.
            for row in db.execute(
                "SELECT device_id,binding_id,source,metric,value,unit,source_timestamp,received_at,quality,"
                "evidence AS evidence_ids FROM observation_rows "
                "WHERE site_id=? AND device_id=? AND binding_id=? AND source=? "
                f"AND metric IN ({placeholders}) "
                "AND julianday(source_timestamp) BETWEEN julianday(?) AND julianday(?) ORDER BY rowid",
                (site_id, device_id, binding_id, source, *metrics, *bounds),
            ):
                point = dict(row)
                point["evidence_ids"] = json.loads(point["evidence_ids"])
                consider(point)
        return [row for row in latest.values() if row.get("quality") == "GOOD"]

    def report_samples(self, device_id, start=None, end=None, metric=None, limit=10001):
        # Filter before limiting; julianday handles timezone offsets rather than lexicographic ISO ordering.
        moment = "julianday(CASE WHEN source_ts='UNKNOWN' THEN received_at ELSE source_ts END)"
        where, parameters = ["device_id=?"], [device_id]
        for bound, op in ((start, ">="), (end, "<")):
            if bound is not None:
                where.append(f"{moment} {op} julianday(?)")
                parameters.append(bound.isoformat())
        if metric is not None:
            where.append("metric=?")
            parameters.append(metric)
        parameters.append(min(limit, 10001))
        return [
            json.loads(r[0])
            for r in self.db.execute(
                f"SELECT body FROM samples WHERE {' AND '.join(where)} ORDER BY {moment} DESC LIMIT ?",
                parameters,
            )
        ]
