"""Journal search/display contracts use in-memory SIMULATOR fixtures only."""

import csv
import io
import json

import pytest
from test_journal_and_realtime_workspace import (
    auth_headers,
    insert_test_command,
)
from test_journal_and_realtime_workspace import (
    journal_app as journal_app,
)

ROOT = "/api/journal"
DEVICE_COMMANDS = {"sim-mode", "sim-cancel", "sim-timeout"}
VISIBLE_COMMANDS = DEVICE_COMMANDS | {"sim-secondary"}
CANARIES = (
    "SIMULATOR-NOTES-SECRET",
    "SIMULATOR-PLAN-SECRET",
    "SIMULATOR-READBACK-SECRET",
    "SIMULATOR-ERROR-SECRET",
    "SIMULATOR-NATIVE-PRIVATE",
)


@pytest.fixture
def search_journal(journal_app, monkeypatch):
    client, _, store = journal_app
    device = store.get("device", "dev-deye-1")
    device.update(name="SIMULATOR Rooftop inverter", vendor_id="SIMULATOR-VENDOR-001")
    device["metadata"] = {
        "serial": "SIMULATOR-SERIAL-001",
        "native": {"opaque": "SIMULATOR-NATIVE-PRIVATE"},
    }
    store.put("device", device["id"], device)
    secondary = {**device, "id": "sim-secondary-device", "name": "SIMULATOR Backup inverter",
                 "vendor_id": "SIMULATOR-VENDOR-002", "metadata": {"serial": "SIMULATOR-SERIAL-002"}}
    store.put("device", secondary["id"], secondary)

    definitions = [
        ("sim-mode", "site-deye", device["id"], "FAILED", "SET_WORK_MODE", "admin", "command_not_dispatched"),
        ("sim-cancel", "site-deye", device["id"], "CANCELLED", "SET_RESERVE_SOC", "engineer",
         "command_cancelled_before_dispatch"),
        ("sim-timeout", "site-deye", device["id"], "TIMEOUT", "REBOOT", "admin", "command_timeout_outcome_unknown"),
        ("sim-secondary", "site-deye", secondary["id"], "ACCEPTED", "SET_EXPORT_LIMIT", "engineer", None),
        ("sim-other", "site-solis", "dev-solis-1", "VERIFIED", "SET_WORK_MODE", "admin", None),
    ]
    for index, (id, site_id, device_id, status, intent, operator, error) in enumerate(definitions):
        insert_test_command(
            store, id=id, plan_id="plan-" + id, site_id=site_id, device_id=device_id,
            status=status, intent=intent, operator_id=operator, error=error,
            parameters={"mode": "Self-use", "api_key": "SIMULATOR-PLAN-SECRET"},
            readback={"api-key": "SIMULATOR-READBACK-SECRET"},
            updated_at=f"2026-10-23T01:00:0{index}+00:00",
        )

    # The legacy SQLite schema has no notes/source columns. Project these fixture
    # fields at the store boundary without migrating or changing production data.
    overrides = {
        "sim-mode": {"source": "WEB", "notes": "SIMULATOR rooftop inspection; token=SIMULATOR-NOTES-SECRET"},
        "sim-cancel": {"source": "WEB"},
        "sim-timeout": {"source": "SCHEDULE"},
        "sim-secondary": {"source": "EMS"},
        "sim-other": {"source": "WEB", "notes": "SIMULATOR rooftop inspection; private site"},
    }
    commands, command = store.commands, store.command
    monkeypatch.setattr(store, "commands", lambda: [{**row, **overrides.get(row["id"], {})} for row in commands()])

    def projected_command(id):
        row = command(id)
        return {**row, **overrides.get(id, {})} if row else None

    monkeypatch.setattr(store, "command", projected_command)
    auth_headers(client, "viewer")
    return client, store, overrides


def list_and_export(client, params):
    listed = client.get(ROOT + "/commands", params={"limit": 100, **params})
    exported = client.get(ROOT + "/export", params=params)
    assert listed.status_code == exported.status_code == 200
    assert "text/csv" in exported.headers["content-type"]
    data = listed.json()
    rows = list(csv.DictReader(io.StringIO(exported.text)))
    assert [row["Mã lệnh"] for row in rows] == [row["id"] for row in data["items"]]
    assert data["total_items"] == len(rows)
    for secret in CANARIES:
        assert secret not in listed.text
        assert secret not in exported.text
    return data["items"]


@pytest.mark.parametrize(("query", "expected"), [
    ("  rOoFtOp InVeRtEr  ", DEVICE_COMMANDS),
    ("simulator-vendor-001", DEVICE_COMMANDS),
    ("SiMuLaToR-SeRiAl-001", DEVICE_COMMANDS),
    ("sim-mode", {"sim-mode"}),
    ("rooftop inspection", {"sim-mode"}),
    ("SET_WORK_MODE", {"sim-mode"}),
    ("đổi chế độ vận hành", {"sim-mode"}),
    ("set work mode", {"sim-mode"}),
    ("Reboot", {"sim-timeout"}),
    ("Nhà anh Minh", VISIBLE_COMMANDS),
    ("engineer", {"sim-cancel", "sim-secondary"}),
    ("hủy lệnh trước khi gửi", {"sim-cancel"}),
    ("chưa rõ kết quả", {"sim-timeout"}),
    ("SIMULATOR-SERIAL-002", {"sim-secondary"}),
    ("no such simulator command", set()),
    ("   ", VISIBLE_COMMANDS),
])
def test_search_matches_public_strings_and_displayed_notes(search_journal, query, expected):
    client, _, _ = search_journal
    assert {row["id"] for row in list_and_export(client, {"q": query})} == expected


@pytest.mark.parametrize(("params", "expected"), [
    ({}, VISIBLE_COMMANDS),
    ({"q": "inspection", "site_id": "site-deye", "device_id": "dev-deye-1", "status": "FAILED",
      "operator_id": "admin", "source": "WEB", "command_type": "SET_WORK_MODE"}, {"sim-mode"}),
    ({"q": "rooftop", "source": "SCHEDULE"}, {"sim-timeout"}),
    ({"q": "SIMULATOR-SERIAL-001", "status": "CANCELLED"}, {"sim-cancel"}),
    ({"operator_id": "engineer"}, {"sim-cancel", "sim-secondary"}),
    ({"q": "rooftop", "command_type": "REBOOT"}, {"sim-timeout"}),
    ({"status": "ALL", "source": "ALL", "operator_id": "ALL", "command_type": "ALL",
      "device_id": "ALL"}, VISIBLE_COMMANDS),
    ({"device_id": "dev-solis-1"}, set()),
    ({"q": "solis-001"}, set()),
    ({"q": "private site"}, set()),
])
def test_list_export_keep_identical_combined_filters_and_scope(search_journal, params, expected):
    client, _, _ = search_journal
    assert {row["id"] for row in list_and_export(client, params)} == expected


def test_export_matches_all_filtered_pages(search_journal):
    client, _, _ = search_journal
    ids = []
    for page in range(1, 4):
        response = client.get(ROOT + "/commands", params={"q": "SIMULATOR-SERIAL-001", "page": page, "limit": 1})
        assert response.status_code == 200
        assert response.json()["total_items"] == response.json()["total_pages"] == 3
        ids.extend(row["id"] for row in response.json()["items"])
    exported = client.get(ROOT + "/export", params={"q": "SIMULATOR-SERIAL-001"})
    assert exported.status_code == 200
    assert [row["Mã lệnh"] for row in csv.DictReader(io.StringIO(exported.text))] == ids


def test_cross_site_denial_and_authorized_admin_search(search_journal):
    client, _, _ = search_journal
    for path in ("/commands", "/export"):
        denied = client.get(ROOT + path, params={"site_id": "site-solis", "q": "inspection"})
        assert denied.status_code == 403
        assert denied.json()["detail"] == "site_access_denied"
    assert client.get(ROOT + "/commands/sim-other").status_code == 403
    assert client.get(ROOT + "/commands/does-not-exist").status_code == 404
    auth_headers(client, "admin")
    assert {row["id"] for row in list_and_export(client, {"q": "inspection"})} == {"sim-mode", "sim-other"}


@pytest.mark.parametrize(("status", "error", "phrase"), [
    ("FAILED", "command_not_dispatched", "chưa được gửi"),
    ("CANCELLED", "command_cancelled_before_dispatch", "trước khi gửi"),
    ("CANCELLED", "controller_stopped", "trước khi gửi"),
    ("CANCELLED", None, "chưa xác minh"),
    ("TIMEOUT", "command_timeout_outcome_unknown", "chưa rõ kết quả"),
    ("TIMEOUT", "controller_stopped_outcome_unknown", "chưa rõ kết quả"),
    ("TIMEOUT", "controller_restarted_outcome_unknown", "chưa rõ kết quả"),
    ("TIMEOUT", "vendor_order_failed_reconcile_required", "chưa rõ kết quả"),
    ("TIMEOUT", None, "chưa rõ kết quả"),
    ("FAILED", "internal_control_error", "chưa xác minh"),
    ("COMPLETED", None, "chưa được xác minh"),
    ("ACCEPTED", None, "Cần đọc lại"),
])
def test_fallback_notes_are_human_truthful_and_shared_with_detail(search_journal, status, error, phrase):
    client, store, overrides = search_journal
    overrides["sim-mode"].update(status=status, error=error, notes=None)
    # A preview's previous value is not a verified historical observation.
    plan = json.loads(store.db.execute("SELECT body FROM plans WHERE id='plan-sim-mode'").fetchone()[0])
    plan["previous"] = {"mode": "SIMULATOR-UNPROVEN-PREVIOUS"}
    store.db.execute("UPDATE plans SET body=? WHERE id='plan-sim-mode'", (json.dumps(plan),))
    row = list_and_export(client, {"q": "sim-mode"})[0]
    detail = client.get(ROOT + "/commands/sim-mode")
    assert detail.status_code == 200
    command = detail.json()["command"]
    assert row["notes"] == command["notes"]
    assert phrase in row["notes"]
    assert row["raw_status"] == command["status"] == status
    assert row["verification_level"] != "good"
    assert row["old_value"] == "—"
    assert "SIMULATOR-UNPROVEN-PREVIOUS" not in json.dumps(row)
    assert "SIMULATOR-UNPROVEN-PREVIOUS" not in detail.text
    assert error is None or error not in row["notes"]
    assert "thanh ghi" not in row["notes"]
    if status in ("CANCELLED", "FAILED", "TIMEOUT"):
        assert "đã được đọc lại" not in row["notes"]
    assert [item["id"] for item in list_and_export(client, {"q": row["notes"], "device_id": "dev-deye-1"})].count("sim-mode") == 1


@pytest.mark.parametrize("field", ["notes", "name", "vendor_id", "serial", "metadata_serial", "intent"])
def test_search_never_stringifies_structured_fields(search_journal, field):
    client, store, overrides = search_journal
    payload = {"opaque": "SIMULATOR-STRUCTURED-PRIVATE"}
    if field == "notes":
        overrides["sim-mode"]["notes"] = payload
    elif field == "intent":
        body = json.loads(store.db.execute("SELECT body FROM plans WHERE id='plan-sim-mode'").fetchone()[0])
        body["intent"] = payload
        store.db.execute("UPDATE plans SET body=? WHERE id='plan-sim-mode'", (json.dumps(body),))
    else:
        device = store.get("device", "dev-deye-1")
        if field == "metadata_serial":
            device["metadata"]["serial"] = payload
        else:
            device[field] = payload
        store.put("device", device["id"], device)
    assert list_and_export(client, {"q": "SIMULATOR-STRUCTURED-PRIVATE"}) == []
    if field in ("notes", "intent"):
        for path in ("/commands?q=sim-mode", "/commands/sim-mode", "/export?q=sim-mode"):
            response = client.get(ROOT + path)
            assert response.status_code == 200
            assert "SIMULATOR-STRUCTURED-PRIVATE" not in response.text


@pytest.mark.parametrize("metadata", [None, 0, [], "SIMULATOR-UNINDEXED-METADATA"])
def test_legacy_serial_and_invalid_metadata_are_handled_as_text_only(search_journal, metadata):
    client, store, _ = search_journal
    device = store.get("device", "dev-deye-1")
    device.update(serial="SIMULATOR-LEGACY-SERIAL", metadata=metadata)
    store.put("device", device["id"], device)
    assert {row["id"] for row in list_and_export(client, {"q": "simulator-legacy-serial"})} == DEVICE_COMMANDS
    assert list_and_export(client, {"q": "SIMULATOR-UNINDEXED-METADATA"}) == []


def test_search_and_detail_redact_secrets_without_mutating_stored_data(search_journal):
    client, store, overrides = search_journal
    overrides["sim-mode"]["error"] = "request failed: api_key=SIMULATOR-ERROR-SECRET"
    before_command = store.command("sim-mode")
    before_plan = store.db.execute("SELECT body FROM plans WHERE id='plan-sim-mode'").fetchone()[0]
    before_device = store.get("device", "dev-deye-1")
    row = list_and_export(client, {"q": "inspection"})[0]
    assert row["notes"] == "SIMULATOR rooftop inspection; token=[REDACTED]"
    detail = client.get(ROOT + "/commands/sim-mode")
    assert detail.status_code == 200
    assert detail.json()["command"]["notes"] == row["notes"]
    assert detail.json()["command"]["parameters"]["mode"] == "Self-use"
    for secret in CANARIES:
        assert secret not in detail.text
        # Redacted values must not be discoverable through a search-count oracle.
        assert list_and_export(client, {"q": secret}) == []
    assert store.command("sim-mode") == before_command
    assert store.db.execute("SELECT body FROM plans WHERE id='plan-sim-mode'").fetchone()[0] == before_plan
    assert store.get("device", "dev-deye-1") == before_device
