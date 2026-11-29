"""Offline maintenance against disposable simulator databases, never live data."""
import hashlib
import json
import shutil
import sqlite3
from datetime import timedelta
from types import SimpleNamespace

import pytest

from solar_fleet import cli, data_maintenance
from solar_fleet.data_maintenance import (
    COLLECTED_ENTITY_KINDS,
    COLLECTED_TABLES,
    DataMaintenanceIncomplete,
    migrate_vendor_on_demand,
)
from solar_fleet.data_policy import LOCAL_ARCHIVE, VENDOR_ON_DEMAND
from solar_fleet.domain import Role, SafetyError, Sample, Source, utcnow
from solar_fleet.storage import Store, encoded


def fingerprint(db, sql, parameters=()):
    """Assertions expose only counts/digests, including for simulator credentials."""
    rows = [tuple(row) for row in db.execute(sql, parameters)]
    return len(rows), hashlib.sha256(repr(rows).encode()).hexdigest()


def state(store):
    tables = [row[0] for row in store.db.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )]
    return {table: fingerprint(store.db, f'SELECT * FROM "{table}" ORDER BY rowid') for table in tables}


def deletion_counts(store):
    counts = {table: store.db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
              for table in COLLECTED_TABLES}
    counts.update({f"entities.{kind}": store.db.execute(
        "SELECT COUNT(*) FROM entities WHERE kind=?", (kind,)
    ).fetchone()[0] for kind in COLLECTED_ENTITY_KINDS})
    return counts


@pytest.fixture
def archive(tmp_path):
    store = Store(tmp_path / "solar.db")
    store.put("site", "sim-site", {"id": "sim-site", "timezone": "UTC"})
    store.put("device", "sim-device", {"id": "sim-device", "site_id": "sim-site",
                                      "integration_id": "sim-integration"})
    for kind in ("auth", "config", "integration", "collection_policy", "device_information",
                 "incident", "native_alarm", "latest_extra", "report_archive_extra", "archive_gap_extra"):
        store.put(kind, "sim-protected", {"simulator_only": True, "value": "SIMULATOR_PRIVATE_FIXTURE"})
    with store.transaction() as db:
        db.execute("INSERT INTO secrets VALUES(?,?)", ("sim-secret", b"SIMULATOR_CIPHERTEXT_ONLY"))
        db.execute("INSERT INTO users VALUES(?,?,?,?,?,?)",
                   ("sim-admin", "SIMULATOR_HASH_ONLY", Role.ADMIN, '["*"]', "[]", 1))
        db.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                   ("sim-session", "sim-admin", "SIMULATOR_CSRF_ONLY", "2099-01-01T00:00:00+00:00"))
        db.execute("INSERT INTO plans VALUES(?,?)", ("sim-plan", '{"simulator_only":true}'))
        db.execute("INSERT INTO commands VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                   ("sim-command", "sim-key", "sim-plan", "sim-device", "sim-site", "sim-admin",
                    "TIMEOUT", "[]", utcnow().isoformat(), None, '{"simulator_only":true}'))
    now = utcnow()
    for offset in (0, 1):
        store.add_samples([Sample(
            device_id="sim-device", metric="pv_power_w", value=offset, unit="W", source=Source.CLOUD,
            binding_id="sim-binding", source_timestamp=None,
            received_at=now + timedelta(seconds=offset), quality="UNVERIFIED",
        )])
    for kind in COLLECTED_ENTITY_KINDS:
        store.put(kind, "sim-collected", {"site_id": "sim-site", "simulator_only": True})
    store.db.execute("UPDATE archive_maintenance SET cursor=99,saved_bytes=1234 WHERE id=1")
    store.audit("security", {"event": "simulator_fixture"})
    # Populate process-local data as well as SQL to verify both are cleared.
    store.display_cache.put(("latest", "sim-ram"), encoded({"simulator_only": True}))
    yield store
    store.close()


def test_purge_preserves_protected_rows_audit_and_integrity(archive):
    before = state(archive)
    expected = deletion_counts(archive)
    audit_prefix = archive.db.execute("SELECT MAX(seq) FROM audit").fetchone()[0]
    protected = data_maintenance._protected_state(archive.db, audit_prefix)
    limits = archive.archive_limits
    statements = []
    archive.db.set_trace_callback(lambda sql: statements.append(sql) if sql.startswith(
        ("DELETE FROM", "COMMIT", "VACUUM", "PRAGMA wal_checkpoint")
    ) else None)

    result = migrate_vendor_on_demand(archive)

    archive.db.set_trace_callback(None)
    assert result["deleted_counts"] == expected
    assert result["preserved"] is True
    assert result["preserved_counts"] == {table: count for table, (count, _) in protected.items()}
    assert data_maintenance._protected_state(archive.db, audit_prefix) == protected
    assert result["committed"] and result["maintenance_complete"]
    assert result["integrity_check"] == result["foreign_key_check"] == "ok"
    assert all(count == 0 for count in deletion_counts(archive).values())
    assert archive.get("data_policy", "global") == {"mode": VENDOR_ON_DEMAND}
    assert archive.history_enabled is False
    assert archive.archive_limits == limits
    assert tuple(archive.db.execute("SELECT * FROM observation_budget").fetchone()) == (1, 0, 0, 0)
    assert tuple(archive.db.execute("SELECT * FROM archive_maintenance").fetchone()) == (1, 0, 0)
    assert not archive.display_cache.rows and archive.display_cache.used_bytes == 0
    for table in ("secrets", "users", "sessions", "security_revisions", "plans", "commands",
                  "ui_events", "data_platform_migrations"):
        assert fingerprint(archive.db, f'SELECT * FROM "{table}" ORDER BY rowid') == before[table]
    assert archive.verify_audit()
    audit = json.loads(archive.db.execute("SELECT body FROM audit ORDER BY seq DESC LIMIT 1").fetchone()[0])
    assert set(audit) == {"event", "deleted_counts", "timestamp", "category", "site_id"}
    assert audit["deleted_counts"] == expected
    assert "SIMULATOR_PRIVATE_FIXTURE" not in json.dumps(result)
    assert all("hash" not in key for key in result)
    assert statements[:4] == [f"DELETE FROM {table}" for table in COLLECTED_TABLES]
    assert statements.index("COMMIT") < statements.index("PRAGMA wal_checkpoint(TRUNCATE)")
    assert statements.index("PRAGMA wal_checkpoint(TRUNCATE)") < statements.index("VACUUM")
    assert statements[-1] == "PRAGMA wal_checkpoint(TRUNCATE)"
    assert archive.db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert archive.db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_idempotent_purge_clears_new_volatile_snapshots(archive):
    migrate_vendor_on_demand(archive)
    for kind in ("latest", "station_report", "agent_latest", "report_archive"):
        archive.put(kind, "sim-cached", {"simulator_only": True})
    assert archive.display_cache.rows
    cache = archive.display_cache
    cache_limits = cache.max_bytes, cache.max_entries, cache.ttl, cache.clock
    result = migrate_vendor_on_demand(archive)
    assert result["preserved"] and result["maintenance_complete"]
    assert all(count == 0 for count in result["deleted_counts"].values())
    assert not archive.display_cache.rows
    assert (cache.max_bytes, cache.max_entries, cache.ttl, cache.clock) == cache_limits
    assert archive.verify_audit()
    assert archive.db.execute("SELECT COUNT(*) FROM audit WHERE category='data_maintenance'").fetchone()[0] == 2


def test_vacuum_reclaims_files_and_policy_survives_reopen(archive, tmp_path):
    # A valid legacy TEXT payload makes reclaimed physical space measurable.
    body = encoded({"simulator_only": "x" * (512 * 1024)})
    archive.db.execute("INSERT INTO observation_payloads VALUES(?,?,?)",
                       ("sim-site", hashlib.sha256(body.encode()).hexdigest(), body))
    result = migrate_vendor_on_demand(archive)
    assert 0 < result["after_file_bytes"] < result["before_file_bytes"]
    assert result["after_file_bytes"] == data_maintenance._file_bytes(archive.db)
    assert (tmp_path / "solar.db-wal").stat().st_size == 0
    assert archive.db.execute("PRAGMA freelist_count").fetchone()[0] == 0
    archive.close()
    reopened = Store(tmp_path / "solar.db")
    try:
        assert not reopened.history_enabled
        assert reopened.get("device_information", "sim-protected") is not None
        assert all(count == 0 for count in deletion_counts(reopened).values())
        assert reopened.verify_audit()
    finally:
        reopened.close()


@pytest.mark.parametrize("raw_transaction", [False, True])
def test_external_transaction_refused_without_touching_it(archive, raw_transaction):
    before = state(archive)
    archive.db.execute("BEGIN" if raw_transaction else "BEGIN IMMEDIATE")
    try:
        with pytest.raises(SafetyError, match="data_maintenance_requires_no_transaction"):
            migrate_vendor_on_demand(archive)
        assert archive.db.in_transaction
        assert state(archive) == before
    finally:
        archive.db.rollback()


@pytest.mark.parametrize("failure", ["put", "audit"])
def test_transaction_failure_rolls_back_purge_policy_audit_and_ram(archive, monkeypatch, failure):
    before = state(archive)
    cache_before = fingerprint_cache(archive)
    original = getattr(archive, failure)

    def fail(*args, **kwargs):
        original(*args, **kwargs)
        raise SafetyError("simulator_transaction_failure")

    monkeypatch.setattr(archive, failure, fail)
    with pytest.raises(SafetyError, match="simulator_transaction_failure"):
        migrate_vendor_on_demand(archive)
    assert not archive.db.in_transaction
    assert state(archive) == before
    assert fingerprint_cache(archive) == cache_before
    assert archive.history_enabled


def fingerprint_cache(store):
    return hashlib.sha256(repr(store.display_cache.snapshot()).encode()).hexdigest()


def test_insufficient_vacuum_space_refuses_before_deletion(archive, monkeypatch):
    before = state(archive)
    cache_before = fingerprint_cache(archive)
    monkeypatch.setattr(data_maintenance.shutil, "disk_usage", lambda path: shutil._ntuple_diskusage(1, 1, 0))
    with pytest.raises(SafetyError, match="data_maintenance_insufficient_vacuum_space"):
        migrate_vendor_on_demand(archive)
    assert state(archive) == before
    assert fingerprint_cache(archive) == cache_before


def test_protected_data_change_rolls_back(archive, monkeypatch):
    before = state(archive)
    original = archive.put

    def change_protected(*args, **kwargs):
        original(*args, **kwargs)
        archive.db.execute("UPDATE secrets SET ciphertext=?", (b"SIMULATOR_MUTATION_ONLY",))

    monkeypatch.setattr(archive, "put", change_protected)
    with pytest.raises(SafetyError, match="data_maintenance_protected_data_changed"):
        migrate_vendor_on_demand(archive)
    assert state(archive) == before


def test_bad_audit_chain_refuses_before_deletion(archive):
    archive.db.execute("INSERT INTO audit(category,site_id,body,previous_hash,hash) VALUES(?,?,?,?,?)",
                       ("simulator", None, '{"event":"simulator_invalid_chain"}', "0" * 64, "0" * 64))
    before = state(archive)
    with pytest.raises(SafetyError, match="data_maintenance_audit_chain_invalid"):
        migrate_vendor_on_demand(archive)
    assert state(archive) == before


def test_foreign_key_violation_rolls_back(archive):
    archive.db.execute("PRAGMA foreign_keys=OFF")
    archive.db.execute("INSERT INTO sessions VALUES(?,?,?,?)",
                       ("sim-invalid", "sim-missing-user", "SIMULATOR_ONLY", "2099-01-01"))
    archive.db.execute("PRAGMA foreign_keys=ON")
    before = state(archive)
    with pytest.raises(SafetyError, match="data_maintenance_foreign_key_failed"):
        migrate_vendor_on_demand(archive)
    assert state(archive) == before


def test_foreign_keys_must_be_enabled(archive):
    archive.db.execute("PRAGMA foreign_keys=OFF")
    before = state(archive)
    with pytest.raises(SafetyError, match="data_maintenance_requires_foreign_keys"):
        migrate_vendor_on_demand(archive)
    assert state(archive) == before


def test_incomplete_checkpoint_reports_committed_state_and_can_retry(archive, tmp_path):
    reader = sqlite3.connect(tmp_path / "solar.db", isolation_level=None)
    reader.execute("BEGIN")
    reader.execute("SELECT COUNT(*) FROM observation_rows").fetchone()
    archive.db.execute("PRAGMA busy_timeout=1")
    try:
        with pytest.raises(DataMaintenanceIncomplete) as caught:
            migrate_vendor_on_demand(archive)
        result = caught.value.result
        assert result["committed"] and result["preserved"]
        assert not result["maintenance_complete"]
        assert result["after_file_bytes"] is not None
        assert not archive.history_enabled
        assert all(count == 0 for count in deletion_counts(archive).values())
        assert not archive.display_cache.rows
        assert archive.verify_audit()
    finally:
        reader.close()
    assert migrate_vendor_on_demand(archive)["maintenance_complete"]


def test_cli_requires_explicit_flag_before_opening_data_directory(tmp_path, monkeypatch):
    directory = tmp_path / "not-created"
    with pytest.raises(SystemExit) as caught:
        cli.parser().parse_args(["--data-dir", str(directory), "use-vendor-data"])
    assert caught.value.code == 2
    monkeypatch.setattr(cli, "Store", lambda *a, **k: pytest.fail("Store opened without confirmation"))
    with pytest.raises(SafetyError, match="confirm_delete_collected_data_required"):
        cli.run(SimpleNamespace(command="use-vendor-data", data_dir=directory))
    assert not directory.exists()


def test_cli_refuses_runtime_lock_before_opening_database(archive, tmp_path, monkeypatch):
    before = state(archive)
    args = cli.parser().parse_args(["--data-dir", str(tmp_path), "use-vendor-data",
                                   "--confirm-delete-collected-data"])
    monkeypatch.setattr(cli, "Store", lambda *a, **k: pytest.fail("Store opened while runtime lock held"))
    with cli.instance_lock(tmp_path / "controller.lock"):
        with pytest.raises(SafetyError, match="another_controller_or_admin_process"):
            cli.run(args)
    assert state(archive) == before


def test_cli_maintenance_is_offline_and_returns_only_sanitized_summary(archive, tmp_path, monkeypatch, capsys):
    expected = deletion_counts(archive)
    archive.close()

    def forbidden(*args, **kwargs):
        pytest.fail("Offline maintenance reached credentials or runtime")

    for name in ("master_key", "ask_password", "Vault"):
        monkeypatch.setattr(cli, name, forbidden)
    monkeypatch.setattr(cli.uvicorn, "run", forbidden)
    cli.run(cli.parser().parse_args(["--data-dir", str(tmp_path), "use-vendor-data",
                                    "--confirm-delete-collected-data"]))
    result = json.loads(capsys.readouterr().out)
    assert result["deleted_counts"] == expected
    assert result["preserved"] and result["maintenance_complete"]
    assert "SIMULATOR_PRIVATE_FIXTURE" not in json.dumps(result)
    with cli.instance_lock(tmp_path / "controller.lock"):
        pass  # The CLI released the lock after closing its Store.


def test_cli_maintenance_refuses_missing_database(tmp_path):
    directory = tmp_path / "does-not-exist"
    args = cli.parser().parse_args(["--data-dir", str(directory), "use-vendor-data",
                                   "--confirm-delete-collected-data"])
    with pytest.raises(SafetyError, match="data_maintenance_requires_existing_database"):
        cli.run(args)
    assert not directory.exists()


@pytest.mark.parametrize("existing", ["new", "absent_policy", LOCAL_ARCHIVE, VENDOR_ON_DEMAND])
def test_cli_init_defaults_only_brand_new_database(tmp_path, monkeypatch, existing):
    before = None
    if existing != "new":
        store = Store(tmp_path / "solar.db")
        store.put("latest", "sim-existing", {"simulator_only": True})
        if existing != "absent_policy":
            store.put("data_policy", "global", {"mode": existing})
        before = deletion_counts(store)
        store.close()
    monkeypatch.setattr(cli, "master_key", lambda *a, **k: b"SIMULATOR_ONLY")
    monkeypatch.setattr(cli, "ask_password", lambda: "SIMULATOR-password-never-used-live")
    cli.run(cli.parser().parse_args(["--data-dir", str(tmp_path), "init", "--username", "sim-admin"]))
    store = Store(tmp_path / "solar.db")
    try:
        policy = store.get("data_policy", "global")
        if existing in ("new", VENDOR_ON_DEMAND):
            assert policy == {"mode": VENDOR_ON_DEMAND}
            assert not store.history_enabled
        elif existing == "absent_policy":
            assert policy is None and store.history_enabled
        else:
            assert policy == {"mode": LOCAL_ARCHIVE} and store.history_enabled
        if before is not None:
            assert deletion_counts(store) == before
        assert store.db.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
    finally:
        store.close()


def test_serve_does_not_change_existing_policy_or_delete_data(archive, tmp_path, monkeypatch):
    before = state(archive)
    archive.close()
    called = []
    from solar_fleet import app, controller

    monkeypatch.setattr(cli, "master_key", lambda *a, **k: b"SIMULATOR_ONLY")
    monkeypatch.setattr(cli, "Vault", lambda *a, **k: object())
    monkeypatch.setattr(controller, "Controller", lambda *a, **k: object())
    monkeypatch.setattr(app, "create_app", lambda *a, **k: object())
    monkeypatch.setattr(cli.uvicorn, "run", lambda *a, **k: called.append(True))
    cli.run(cli.parser().parse_args(["--data-dir", str(tmp_path), "serve"]))
    reopened = Store(tmp_path / "solar.db")
    try:
        assert called == [True]
        assert state(reopened) == before
        assert reopened.get("data_policy", "global") is None and reopened.history_enabled
    finally:
        reopened.close()
