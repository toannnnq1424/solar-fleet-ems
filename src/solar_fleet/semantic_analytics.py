"""Fixed semantic queries; no SQL, commands, prompts, or network execution from users."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import Field, model_validator

from .data_policy import policy_status
from .domain import Model, Role, SafetyError, utcnow
from .observation_history import instant

INTENTS = ("freshness", "coverage", "power", "change_history")
POWER_METRICS = ("pv_power_w", "pv_w", "load_w", "grid_import_w", "grid_export_w",
                 "battery_charge_w", "battery_discharge_w", "ac_power_w")
SCAN_LIMIT = 5000
PROVIDER_STATUS = {"state": "UNCONFIGURED", "enabled": False, "external_calls": False,
                   "execution": "internal_rules", "model": None, "version": "semantic-v1"}


class AnalyticsQuery(Model):
    intent: Literal["freshness", "coverage", "power", "change_history"]
    start: datetime | None = None
    end: datetime | None = None
    device_id: str | None = Field(default=None, min_length=1, max_length=200)
    metric: str | None = Field(default=None, min_length=1, max_length=150, pattern=r"^[a-zA-Z0-9_.:-]+$")
    limit: int = Field(default=100, ge=1, le=200, strict=True)

    @model_validator(mode="after")
    def window_valid(self):
        for value in (self.start, self.end):
            if value is not None and value.tzinfo is None:
                raise ValueError("timezone_required")
        end = self.end or utcnow()
        start = self.start or end - timedelta(days=1)
        if not timedelta(0) < end - start <= timedelta(days=31):
            raise ValueError("query_window_must_be_between_zero_and_31_days")
        if end > utcnow() + timedelta(seconds=5):
            raise ValueError("future_query_window")
        if self.intent == "power" and self.metric and self.metric not in POWER_METRICS:
            raise ValueError("canonical_power_metric_required")
        return self


@contextmanager
def analytical_reader(store, *, payloads=False):
    """Separate connection with DB-enforced read-only/table and VM/time budgets.

    Query-only plus authorizer also applies to shared in-memory test databases.
    Never install connection-global guards on the controller's write connection.
    """
    db = sqlite3.connect(store.analytics_uri, uri=True, timeout=0, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA query_only=ON")
    db.execute("PRAGMA trusted_schema=OFF")
    allowed = {"observation_rows", "observation_receipts", "entities"}
    if payloads:
        allowed.add('observation_payloads')

    def authorize(action, arg1, arg2, database, trigger):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ and arg1 in allowed:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and arg2 in {"json_extract", "count", "min", "max"}:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    deadline = time.monotonic() + 0.25
    steps = 0

    def progress():
        nonlocal steps
        steps += 1000
        return steps > 500_000 or time.monotonic() > deadline

    db.execute("BEGIN")
    db.set_authorizer(authorize)
    db.set_progress_handler(progress, 1000)
    try:
        yield db
    except sqlite3.DatabaseError:
        raise SafetyError("analytics_query_budget_or_busy") from None
    finally:
        db.close()


class AnalyticsService:
    def __init__(self, store):
        self.store = store
        self.slots = threading.BoundedSemaphore(2)

    @staticmethod
    def scope(db, site_id, who, device_id=None):
        if not who.can_access(site_id):
            raise SafetyError("site_access_denied")
        site = db.execute("SELECT body FROM entities WHERE kind='site' AND id=?", (site_id,)).fetchone()
        if not site:
            raise SafetyError("site_not_found")
        if device_id:
            device = db.execute("SELECT body FROM entities WHERE kind='device' AND id=?", (device_id,)).fetchone()
            if not device or json.loads(device[0]).get("site_id") != site_id:
                raise SafetyError("site_access_denied")
        return json.loads(site[0])

    def status(self, site_id, who):
        # Status is scoped too; no global counts or other tenants' capacity figures.
        with analytical_reader(self.store) as db:
            self.scope(db, site_id, who)
            rows = db.execute("SELECT id FROM observation_receipts WHERE site_id=? LIMIT ?",
                              (site_id, SCAN_LIMIT + 1)).fetchall()
            gaps = [json.loads(r[0]) for r in db.execute(
                "SELECT body FROM entities WHERE kind='archive_gap' AND json_extract(body,'$.site_id')=?",
                (site_id,)).fetchall()]
        capacity = None
        # Capacity is global operational information, never leaked to site-only users.
        if who.role == Role.ADMIN and '*' in who.site_ids:
            with self.store.lock:
                usage = dict(self.store.db.execute('SELECT * FROM observation_budget WHERE id=1').fetchone())
                maintenance = self.store.db.execute('SELECT saved_bytes FROM archive_maintenance WHERE id=1').fetchone()
            limits = self.store.archive_limits
            capacity = {'used_bytes': usage['bytes'], 'limit_bytes': limits.bytes,
                        'receipts': usage['receipts'], 'receipt_limit': limits.receipts,
                        'observations': usage['observations'], 'observation_limit': limits.observations,
                        'saved_bytes': maintenance[0], 'encoding': 'json-or-zlib-sha256',
                        'warning': any(used >= limit * 0.8 for used, limit in (
                            (usage['bytes'], limits.bytes), (usage['receipts'], limits.receipts),
                            (usage['observations'], limits.observations)))}
        return {"schema_version": 1, "provider": dict(PROVIDER_STATUS), "intents": list(INTENTS),
                "archive": {"state": "BOUNDED_LOCAL" if self.store.history_enabled else "DISABLED",
                            "data_policy": policy_status(self.store),
                            "receipts_observed": min(len(rows), SCAN_LIMIT),
                            "count_truncated": len(rows) > SCAN_LIMIT, "automatic_history_purge": False,
                            "legacy_history_backfilled": False, "gaps": gaps, 'capacity': capacity},
                "limits": {"max_days": 31, "max_rows": 200, "max_scan_rows": SCAN_LIMIT}}

    def query(self, site_id, who, query: AnalyticsQuery):
        if not self.slots.acquire(blocking=False):
            raise SafetyError("analytics_busy")
        try:
            with analytical_reader(self.store) as db:
                site = self.scope(db, site_id, who, query.device_id)
                return self._query(db, site_id, site, query)
        finally:
            self.slots.release()

    def _query(self, db, site_id, site, query):
        now = utcnow()
        end = (query.end or now).astimezone(UTC)
        start = (query.start or end - timedelta(days=1)).astimezone(UTC)
        # Server-side historical ACL: the current device must still belong to the
        # archived site/integration. No cached query results survive a move/revoke.
        clauses = ["o.site_id=?", "o.received_at>=?", "o.received_at<?",
                   "EXISTS (SELECT 1 FROM entities d WHERE d.kind='device' AND d.id=o.device_id "
                   "AND json_extract(d.body,'$.site_id')=o.site_id "
                   "AND json_extract(d.body,'$.integration_id')=r.integration_id)"]
        args = [site_id, instant(start), instant(end)]
        if query.device_id:
            clauses.append("o.device_id=?")
            args.append(query.device_id)
        if query.metric:
            clauses.append("o.metric=?")
            args.append(query.metric)
        rows = db.execute(
            "SELECT o.*,r.integration_id,r.payload_hash,r.received_at AS receipt_at "
            "FROM observation_rows o JOIN observation_receipts r ON r.id=o.receipt_id WHERE "
            + " AND ".join(clauses) + " ORDER BY o.received_at DESC,o.rowid DESC LIMIT ?",
            (*args, SCAN_LIMIT + 1),
        ).fetchall()
        scan_truncated = len(rows) > SCAN_LIMIT
        data = [dict(r) for r in rows[:SCAN_LIMIT]]
        for row in data:
            row.pop("projection_hash")
            row["evidence_ids"] = json.loads(row.pop("evidence"))
            row["time_basis"] = "source_event" if row["source_timestamp"] else "receipt_only"
            age = (now - datetime.fromisoformat(row["source_timestamp"])).total_seconds() if row["source_timestamp"] else None
            row["source_age_seconds"] = age
            row["receipt_age_seconds"] = (now - datetime.fromisoformat(row["received_at"])).total_seconds()
            row["freshness"] = ("UNKNOWN" if age is None else "INVALID_CLOCK" if age < -5
                                else "STALE" if age > 300 else "FRESH")
        channels = {}
        for row in data:
            channels.setdefault((row["device_id"], row["binding_id"], row["source"], row["metric"]), row)
        selected = list(channels.values()) if query.intent in ("freshness", "coverage") else data
        if query.intent == "power":
            selected = [r for r in selected if r["metric"] in POWER_METRICS and r["unit"] == "W"]
        if query.intent == "change_history":
            selected = [r for r in selected if r["change_kind"] in ("first", "changed", "correction")]
        table_rows = selected[:query.limit]
        unknown = sum(r["source_timestamp"] is None for r in data)
        limitations = ["Receipt-window query; received_at is not measurement time.",
                       "History starts when archive ingestion is enabled; overwritten legacy values cannot be recovered.",
                       "No expected cadence denominator: receipt coverage is not measurement completeness.",
                       "Changes are observed value revisions, not physical transition times or configuration changes.",
                       "Power rows are individual observations in W; no site sum, energy integration or source fusion."]
        if unknown:
            limitations.append("Missing source timestamps: measurement freshness cannot be established.")
        if scan_truncated:
            limitations.append("Scan budget reached; counts and results describe only the newest scanned observations.")
        if not data:
            limitations.append("No accessible observations in this window; this does not establish normal operation.")
        return {"schema_version": 1, "intent": query.intent, "site_id": site_id,
                "provider": dict(PROVIDER_STATUS), "dataset_version": "observation-history-v1",
                "window": {"start": instant(start), "end": instant(end), "basis": "received_at",
                           "timezone": site.get("timezone"), "bounds": "start_inclusive_end_exclusive"},
                "table": {"columns": list(table_rows[0]) if table_rows else ["device_id", "metric", "value", "unit",
                            "source_timestamp", "received_at", "freshness"], "rows": table_rows},
                "sources": [{"table": "observation_rows", "receipt_table": "observation_receipts",
                             "schema_version": 1, "scope": site_id}],
                "freshness": {"evaluated_at": instant(now), "threshold_seconds": 300,
                              "max_source_timestamp": max((r["source_timestamp"] for r in data if r["source_timestamp"]), default=None),
                              "max_received_at": max((r["received_at"] for r in data), default=None),
                              "unknown_source_count": unknown,
                              "stale_source_count": sum(r["freshness"] == "STALE" for r in data)},
                "coverage": {"observations_scanned": len(data), "channels_observed": len(channels),
                             "receipts_observed": len({r["receipt_id"] for r in data}),
                             "expected_observations": None, "measurement_completeness": None,
                             "scope": "scanned_rows", "scan_truncated": scan_truncated},
                "truncated": scan_truncated or len(selected) > query.limit, "limitations": limitations}
