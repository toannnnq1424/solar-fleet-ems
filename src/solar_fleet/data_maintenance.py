"""Explicit offline removal of collected measurements and report caches.

Callers must hold the controller's exclusive instance lock and stop its runtime.
Deletion, policy and count-only audit commit together. Disk reclamation follows
that commit; a reclamation failure cannot roll the deletion back.
"""
from __future__ import annotations

import hashlib
import shutil
import sqlite3
from pathlib import Path

from .data_policy import VENDOR_ON_DEMAND
from .domain import SafetyError
from .storage import Store

# Explicit allowlists: adding a new cache kind requires reviewing its contents.
COLLECTED_TABLES = ("observation_rows", "observation_receipts", "observation_payloads", "samples")
COLLECTED_ENTITY_KINDS = ("latest", "station_report", "agent_latest", "report_archive", "archive_gap")
_PROTECTED_TABLE_KEYS = {
    "secrets": "id", "users": "id", "sessions": "token_hash", "security_revisions": "kind,id",
    "plans": "id", "commands": "id",
}


class DataMaintenanceIncomplete(SafetyError):
    """The purge committed, but subsequent reclamation/verification failed."""

    def __init__(self, result: dict):
        super().__init__("vendor_on_demand_committed_maintenance_incomplete")
        self.result = result


def _database_path(db: sqlite3.Connection) -> Path | None:
    filename = next(row[2] for row in db.execute("PRAGMA database_list") if row[1] == "main")
    return Path(filename) if filename else None


def _file_bytes(db: sqlite3.Connection) -> int:
    """Measure the main database, WAL and shared-memory files without returning paths."""
    path = _database_path(db)
    if path is None:  # In-memory fixture/embedded Store.
        return 0
    total = 0
    for path in (path, Path(str(path) + "-wal"), Path(str(path) + "-shm")):
        try:
            total += path.stat().st_size
        except FileNotFoundError:
            pass  # A successful checkpoint can remove an empty WAL.
    return total


def _require_vacuum_space(db: sqlite3.Connection):
    path = _database_path(db)
    if path is None:
        return
    allocated = db.execute("PRAGMA page_count").fetchone()[0] * db.execute("PRAGMA page_size").fetchone()[0]
    # Conservatively reserve two full copies, including the existing WAL, before
    # deleting anything. VACUUM's temporary database and journal need headroom.
    required = 2 * max(allocated, _file_bytes(db))
    if shutil.disk_usage(path.parent).free < required:
        raise SafetyError("data_maintenance_insufficient_vacuum_space")


def _fingerprint(rows) -> tuple[int, str]:
    digest = hashlib.sha256()
    count = 0
    for row in rows:
        digest.update(repr(tuple(row)).encode("utf-8"))
        digest.update(b"\0")
        count += 1
    return count, digest.hexdigest()


def _protected_state(db: sqlite3.Connection, audit_prefix: int) -> dict[str, tuple[int, str]]:
    placeholders = ",".join("?" for _ in COLLECTED_ENTITY_KINDS)
    state = {"entities": _fingerprint(db.execute(
        f"SELECT * FROM entities WHERE kind NOT IN ({placeholders}) AND kind<>'data_policy' ORDER BY kind,id",
        COLLECTED_ENTITY_KINDS,
    ))}
    for table, keys in _PROTECTED_TABLE_KEYS.items():
        state[table] = _fingerprint(db.execute(f"SELECT * FROM {table} ORDER BY {keys}"))
    state["audit_prefix"] = _fingerprint(db.execute(
        "SELECT * FROM audit WHERE seq<=? ORDER BY seq", (audit_prefix,)
    ))
    return state


def _check_preserved(store: Store, before: dict, audit_prefix: int):
    if _protected_state(store.db, audit_prefix) != before:
        raise SafetyError("data_maintenance_protected_data_changed")
    if not store.verify_audit():
        raise SafetyError("data_maintenance_audit_chain_invalid")


def _check_integrity(db: sqlite3.Connection):
    if [row[0] for row in db.execute("PRAGMA integrity_check")] != ["ok"]:
        raise SafetyError("data_maintenance_integrity_failed")
    if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise SafetyError("data_maintenance_foreign_key_failed")


def _checkpoint(db: sqlite3.Connection):
    busy, frames, checkpointed = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()
    if busy or frames != checkpointed:
        raise SafetyError("data_maintenance_checkpoint_busy")


def migrate_vendor_on_demand(store: Store) -> dict:
    """Purge only collected data; return counts and before/after physical bytes.

No caller-owned transaction is allowed: VACUUM/checkpoint require a real commit.
The CLI owns the OS lock; this lock also excludes work on the same Store. No
backup, network call, archive quota change or filesystem deletion is performed.
"""
    with store.lock:
        if store.db.in_transaction:
            raise SafetyError("data_maintenance_requires_no_transaction")
        if not store.db.execute("PRAGMA foreign_keys").fetchone()[0]:
            raise SafetyError("data_maintenance_requires_foreign_keys")
        before = _file_bytes(store.db)
        with store.transaction() as db:
            _require_vacuum_space(db)
            if not store.verify_audit():
                raise SafetyError("data_maintenance_audit_chain_invalid")
            audit_prefix = db.execute("SELECT COALESCE(MAX(seq),0) FROM audit").fetchone()[0]
            protected = _protected_state(db, audit_prefix)
            deleted = {table: db.execute(f"DELETE FROM {table}").rowcount for table in COLLECTED_TABLES}
            for kind in COLLECTED_ENTITY_KINDS:
                deleted[f"entities.{kind}"] = db.execute(
                    "DELETE FROM entities WHERE kind=?", (kind,)
                ).rowcount
            db.execute("UPDATE observation_budget SET receipts=0,observations=0,bytes=0 WHERE id=1")
            db.execute("UPDATE archive_maintenance SET cursor=0,saved_bytes=0 WHERE id=1")
            store.put("data_policy", "global", {"mode": VENDOR_ON_DEMAND})
            store.audit("data_maintenance", {"event": "use_vendor_data", "deleted_counts": deleted})
            _check_preserved(store, protected, audit_prefix)
            _check_integrity(db)

        # Clear after commit, so a policy/audit failure leaves both SQL and RAM intact.
        cache = store.display_cache
        cache.rows.clear()
        cache.used_bytes = 0
        cache.epoch += 1
        result = {
            "mode": VENDOR_ON_DEMAND,
            "committed": True,
            "maintenance_complete": False,
            "deleted_counts": deleted,
            "before_file_bytes": before,
            "after_file_bytes": None,
            "preserved": True,
            "preserved_counts": {table: count for table, (count, _) in protected.items()},
        }
        try:
            # Truncate first to avoid carrying the old archive into VACUUM's WAL.
            _checkpoint(store.db)
            store.db.execute("VACUUM")
            _checkpoint(store.db)
            _check_integrity(store.db)
            _check_preserved(store, protected, audit_prefix)
            result["after_file_bytes"] = _file_bytes(store.db)
        except (sqlite3.Error, SafetyError, OSError):
            # Recheck even on an incomplete VACUUM/checkpoint, without returning hashes.
            try:
                _check_preserved(store, protected, audit_prefix)
            except (sqlite3.Error, SafetyError):
                result["preserved"] = False
            try:
                result["after_file_bytes"] = _file_bytes(store.db)
            except OSError:
                pass
            raise DataMaintenanceIncomplete(result) from None
        result.update(maintenance_complete=True, integrity_check="ok", foreign_key_check="ok")
        return result
