"""Durable evidence projections using isolated SIMULATOR trial producers only."""

import hashlib
import json
from datetime import timedelta

import pytest
from test_control_trials import RESTORE, execute, issue, trial_engine

from solar_fleet.commissioning_evidence import export_trial_evidence, trial_evidence
from solar_fleet.control import fingerprint
from solar_fleet.domain import CommandPurpose, CommandStatus, SafetyError
from solar_fleet.storage import Store, encoded


def project(case, grant, **scope):
    return trial_evidence(case.store, grant.id, device_id=scope.get("device_id", case.device.id),
        site_id=scope.get("site_id", case.device.site_id))


def make(store, device, operator, capability):
    store.put("device", device.id, device.model_dump(mode="json"))
    return trial_engine(store, device, operator, capability)


async def completed(store, device, operator, capability):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    restore = await execute(case, grant, RESTORE)
    return case, grant, forward, restore


def audit_body(store, event, command_id=None):
    for row in store.db.execute("SELECT seq,body FROM audit ORDER BY seq"):
        body = json.loads(row["body"])
        if body.get("event") == event and (command_id is None or body.get("command_id") == command_id):
            return row["seq"], body
    raise AssertionError("SIMULATOR audit event missing")


def replace_audit(store, seq, body, *, rechain=False):
    # Adversarial isolated database damage; never bypass append-only audit in
    # production. Normal polling must fail closed without a full-chain scan.
    store.db.execute("DROP TRIGGER audit_no_update")
    store.db.execute("UPDATE audit SET body=? WHERE seq=?", (encoded(body), seq))
    if rechain:
        previous = "0" * 64
        for row in store.db.execute("SELECT seq,body FROM audit ORDER BY seq").fetchall():
            digest = hashlib.sha256((previous + row["body"]).encode()).hexdigest()
            store.db.execute("UPDATE audit SET previous_hash=?,hash=? WHERE seq=?", (previous, digest, row["seq"]))
            previous = digest
        assert store.verify_audit()


def delete_event(store, name, command_id=None):
    seq, _ = audit_body(store, name, command_id)
    store.db.execute("DROP TRIGGER audit_no_delete")
    store.db.execute("DELETE FROM audit WHERE seq=?", (seq,))


async def test_baseline_forward_and_explicit_restoration_have_distinct_proofs(store, device, operator, capability):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    baseline = project(case, grant)
    assert baseline["status"] == "BASELINE_RECORDED"
    assert baseline["phases"]["baseline"] == {"acquired_read": True}
    assert baseline["phases"]["forward"] == {"protocol_receipt": False, "independent_readback": False}
    assert not baseline["restoration_proven"]
    await execute(case, grant)
    forward = project(case, grant)
    assert forward["status"] == "FORWARD_RECORDED"
    assert forward["phases"]["forward"] == {"protocol_receipt": True, "independent_readback": True}
    assert not forward["phases"]["restore"]["explicit_restore"]
    assert not forward["restoration_proven"]
    await execute(case, grant, RESTORE)
    restored = project(case, grant)
    assert restored["status"] == "RESTORATION_RECORDED" and restored["restoration_proven"]
    assert all(restored["phases"]["restore"].values())
    assert not restored["audit_chain_verified"]
    assert store.verify_audit()


async def test_projection_and_export_are_readonly_and_do_not_recreate_authority(
        store, device, operator, capability, monkeypatch):
    case, grant, _, _ = await completed(store, device, operator, capability)
    case.trials._live.clear()
    before = list(store.db.iterdump())
    reads, sends = case.sim.reads, case.sim.sent

    def forbidden(*args, **kwargs):
        raise AssertionError("Projection must not invoke runtime or authority producers")

    monkeypatch.setattr(case.sim, "configuration", forbidden)
    monkeypatch.setattr(case.sim, "send", forbidden)
    monkeypatch.setattr(case.trials, "issue", forbidden)
    live = project(case, grant)
    exported = export_trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
    assert exported == live | {"audit_chain_verified": True}
    assert exported["restoration_proven"]
    assert list(store.db.iterdump()) == before
    assert (case.sim.reads, case.sim.sent) == (reads, sends)
    assert case.trials._live == {} and case.trials._verifications == {}
    assert case.unknown.state == "UNKNOWN" and not case.unknown.hardware_verified


@pytest.mark.parametrize("scope", [{"site_id": "other-site"}, {"device_id": "other-device"},
    {"site_id": ""}, {"device_id": None}, {"site_id": ["sim-site"]}])
async def test_scope_is_checked_before_plans_or_audit_are_read(store, device, operator, capability, monkeypatch, scope):
    case = make(store, device, operator, capability)
    grant = await issue(case)

    def forbidden(*args):
        raise AssertionError("Foreign scope must not load plans, commands or audit")

    monkeypatch.setattr(store, "plan", forbidden)
    monkeypatch.setattr(store, "command", forbidden)
    monkeypatch.setattr(store, "verify_audit", forbidden)
    statements = []
    store.db.set_trace_callback(statements.append)
    try:
        with pytest.raises(SafetyError, match="^trial_evidence_unavailable$"):
            project(case, grant, **scope)
        with pytest.raises(SafetyError, match="^trial_evidence_unavailable$"):
            export_trial_evidence(store, grant.id, device_id=scope.get("device_id", device.id),
                site_id=scope.get("site_id", device.site_id))
    finally:
        store.db.set_trace_callback(None)
    assert not any("FROM audit" in sql for sql in statements)


async def test_missing_trial_and_cross_scope_use_the_same_sanitized_error(store, device):
    with pytest.raises(SafetyError, match="^trial_evidence_unavailable$"):
        trial_evidence(store, "SIMULATOR-MISSING", device_id=device.id, site_id=device.site_id)


@pytest.mark.parametrize("damage", ["missing", "clock", "contract", "duplicate", "digest", "stale"])
async def test_baseline_requires_one_valid_acquired_issuance_audit(store, device, operator, capability, damage):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    seq, body = audit_body(store, "commissioning_trial_issued")
    if damage == "missing":
        delete_event(store, "commissioning_trial_issued")
    elif damage == "duplicate":
        store.audit("control", {k: v for k, v in body.items() if k not in {"timestamp", "category", "site_id"}}, device.site_id)
    else:
        if damage == "clock":
            body["observation"] = {"kind": "DEVICE_CLOCK", "observed_at": body["timestamp"]}
        elif damage == "contract":
            del body["observation"]["contract_id"]
        elif damage == "stale":
            body["observation"]["observed_at"] = (grant.expires_at - timedelta(seconds=1000)).isoformat()
        else:
            body["definition_digest"] = "0" * 64
        replace_audit(store, seq, body, rechain=True)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["phases"]["baseline"]["acquired_read"]


@pytest.mark.parametrize("bad", ["timeout", "http_success", "result_status", "receipt_dict", "none", "boolean",
    "ack", "receipt", "receipt_old", "receipt_future", "receipt_offline", "clock_only", "context_readback", "mismatch"])
async def test_ack_echo_http_success_and_unknown_outcome_are_never_proof(store, device, operator, capability, bad):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    if bad == "clock_only":
        case.sim.readback_bad = bad
    else:
        case.sim.bad = bad
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert not result["phases"]["forward"]["independent_readback"]
    assert not any(result["phases"]["restore"].values())
    if bad in {"clock_only", "context_readback", "mismatch"}:
        assert result["phases"]["forward"]["protocol_receipt"]


async def test_missing_independent_readback_does_not_erase_a_real_receipt(store, device, operator, capability):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    delete_event(store, "configuration_readback_verified", forward.id)
    assert store.verify_audit()  # The missing final event is not a broken-row-hash test.
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert result["phases"]["baseline"]["acquired_read"]
    assert result["phases"]["forward"] == {"protocol_receipt": True, "independent_readback": False}


async def test_verified_database_and_value_echo_cannot_mint_receipt_or_readback(store, device, operator, capability):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    case.sim.bad = "http_success"
    plan = await execute(case, grant)
    store.update_command(plan.id, CommandStatus.VERIFIED, readback=plan.expected)
    store.audit("control", {"event": "command_status", "command_id": plan.id, "status": "VERIFIED",
        "device_id": plan.device_id, "operator": plan.operator_id, "intent": plan.intent,
        "purpose": plan.purpose, "trial_id": grant.id, "readback": plan.expected}, device.site_id)
    assert store.verify_audit() and store.command(plan.id)["status"] == "VERIFIED"
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert result["phases"]["forward"] == {"protocol_receipt": False, "independent_readback": False}


@pytest.mark.parametrize("damage", ["request", "index", "confirmation_clock"])
async def test_protocol_audit_must_match_real_stored_receipt_even_in_valid_chain(
        store, device, operator, capability, damage):
    case, grant, forward, _ = await completed(store, device, operator, capability)
    seq, body = audit_body(store, "protocol_confirmed", forward.id)
    if damage == "request":
        body["request_digest"] = "0" * 64
    elif damage == "index":
        body["call_index"] = True
    else:
        body["confirmed_at"] = (forward.created_at - timedelta(seconds=1)).isoformat()
    replace_audit(store, seq, body, rechain=True)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]


async def test_cleared_phase_pointers_do_not_hide_already_audited_dispatch(store, device, operator, capability):
    case, grant, _, _ = await completed(store, device, operator, capability)
    row = store.get("control_trial", grant.id)
    row.update(forward=None, restore=None, forward_dispatched=False, restore_dispatched=False, closed=False)
    store.put("control_trial", grant.id, row)
    assert project(case, grant)["status"] == "UNKNOWN"


@pytest.mark.parametrize("damage", ["receipt_missing", "receipt_digest", "receipt_binding", "receipt_site",
    "read_missing", "read_clock", "read_contract", "read_before_receipt", "read_duplicate", "closed_only"])
async def test_verified_row_and_closed_flag_cannot_replace_correlated_proof(store, device, operator, capability, damage):
    case, grant, forward, restore = await completed(store, device, operator, capability)
    if damage.startswith("receipt"):
        receipt = store.get("command_protocol_receipts", forward.id)
        if damage == "receipt_missing":
            store.db.execute("DELETE FROM entities WHERE kind='command_protocol_receipts' AND id=?", (forward.id,))
        else:
            if damage == "receipt_digest":
                receipt["receipts"][0]["request_digest"] = "0" * 64
            elif damage == "receipt_binding":
                receipt["binding_digest"] = "0" * 64
            else:
                receipt["site_id"] = "other-site"
            store.put("command_protocol_receipts", forward.id, receipt)
    elif damage == "closed_only":
        row = store.get("control_trial", grant.id)
        row.update(restore=None, restore_dispatched=False)
        store.put("control_trial", grant.id, row)
    elif damage == "read_missing":
        delete_event(store, "configuration_readback_verified", restore.id)
    else:
        seq, body = audit_body(store, "configuration_readback_verified", forward.id)
        if damage == "read_duplicate":
            store.audit("control", {"event": body["event"], "command_id": forward.id,
                "observation": body["observation"]}, device.site_id)
        else:
            if damage == "read_clock":
                body["observation"]["kind"] = "DEVICE_CLOCK"
            elif damage == "read_contract":
                body["observation"]["contract_id"] = "SIMULATOR-OTHER-ACQUISITION"
            else:
                receipt = store.get("command_protocol_receipts", forward.id)["receipts"][0]
                body["observation"]["observed_at"] = receipt["confirmed_at"]
            replace_audit(store, seq, body, rechain=True)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]


@pytest.mark.parametrize("damage", ["purpose", "trial", "plan_id", "plan_site", "plan_device", "plan_operator",
    "plan_binding", "plan_digest", "plan_calls", "plan_previous", "plan_expected", "identity", "command_id",
    "command_plan", "command_site", "command_device", "command_operator", "command_readback", "command_status",
    "definition", "baseline", "target", "forward_id", "restore_id", "dispatched", "boolean_flag"])
async def test_tampered_plan_command_or_grant_fails_closed(store, device, operator, capability, damage):
    case, grant, forward, _ = await completed(store, device, operator, capability)
    if damage in {"purpose", "trial"} or damage.startswith("plan_") or damage == "identity":
        plan = store.plan(forward.id)
        if damage == "purpose":
            plan.purpose = CommandPurpose.CONTROL
        elif damage == "trial":
            plan.trial_id = "SIMULATOR-OTHER-TRIAL"
        elif damage == "identity":
            plan.capability.identity.firmware = "SIMULATOR-OTHER-FIRMWARE"
        elif damage == "plan_calls":
            plan.calls[0].body["value"] = 12
        elif damage == "plan_previous":
            plan.previous["mode"] = "SIMULATOR-OTHER-MODE"
        elif damage == "plan_expected":
            plan.expected["maxChargeCurrent"] = True
        elif damage == "plan_digest":
            plan.digest = "0" * 64
        else:
            field = {"plan_site": "site_id", "plan_device": "device_id", "plan_operator": "operator_id",
                "plan_binding": "binding_digest"}.get(damage, damage.removeprefix("plan_"))
            setattr(plan, field, "SIMULATOR-OTHER")
        if damage != "plan_digest":
            plan.digest = fingerprint(plan)  # Recomputed hashes still require the matching audited preview.
        store.db.execute("UPDATE plans SET body=? WHERE id=?", (plan.model_dump_json(), forward.id))
    elif damage.startswith("command_"):
        column = {"command_plan": "plan_id", "command_readback": "readback", "command_site": "site_id",
            "command_device": "device_id", "command_operator": "operator_id"}.get(damage, damage.removeprefix("command_"))
        value = encoded({"maxChargeCurrent": True}) if column == "readback" else "SIMULATOR-OTHER"
        if column == "plan_id":
            store.db.execute("INSERT INTO plans VALUES(?,?)", (value, store.plan(forward.id).model_dump_json()))
        # Columns are selected exclusively from the fixed test parametrization.
        store.db.execute(f"UPDATE commands SET {column}=? WHERE id=?", (value, forward.id))
    else:
        row = store.get("control_trial", grant.id)
        if damage in {"definition", "baseline", "target"}:
            if damage == "definition":
                row["grant"]["definition_digest"] = "0" * 64
            elif damage == "baseline":
                row["grant"]["baseline"]["maxChargeCurrent"] = 9
            else:
                row["grant"]["target"] = 12
        elif damage in {"forward_id", "restore_id"}:
            row[damage.removesuffix("_id")] = "SIMULATOR-OTHER-PLAN"
        elif damage == "dispatched":
            row["forward_dispatched"] = False
        else:
            row["closed"] = 1
        store.put("control_trial", grant.id, row)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]


async def test_timeout_status_cannot_be_promoted_by_preexisting_success_proof(store, device, operator, capability):
    case, grant, forward, _ = await completed(store, device, operator, capability)
    store.db.execute("UPDATE commands SET status='TIMEOUT' WHERE id=?", (forward.id,))
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]


async def test_outward_schema_contains_only_fixed_states_and_booleans(store, device, operator, capability):
    operator.id = "SIMULATOR-private-user@example.invalid"
    device.vendor_id = "SIMULATOR-PRIVATE-SERIAL"
    case, grant, _, _ = await completed(store, device, operator, capability)
    result = project(case, grant)
    assert result["status"] == "RESTORATION_RECORDED"
    assert set(result) == {"status", "reason", "phases", "restoration_proven", "audit_chain_verified"}
    assert set(result["phases"]) == {"baseline", "forward", "restore"}
    assert all(type(v) is bool for phase in result["phases"].values() for v in phase.values())
    serialized = encoded(result)
    grant_row = store.get("control_trial", grant.id)["grant"]
    for secret in (operator.id, device.vendor_id, grant.id, grant_row["binding_digest"], grant_row["definition_digest"],
            "maxChargeCurrent", "SIMULATOR-SET-LIMIT", "SIMULATOR-TRANSACTION", "SIMULATOR-TRIAL-KEY",
            "hardware_verified", "acceptance_id", "native", "token"):
        assert secret not in serialized


async def test_live_queries_are_bounded_and_old_evidence_is_unknown(store, device, operator, capability, monkeypatch):
    case, grant, _, _ = await completed(store, device, operator, capability)
    for _ in range(600):
        store.audit("unrelated", {"event": "SIMULATOR-NOISE"}, "other-site")

    def forbidden(*args):
        raise AssertionError("Live polling must never enumerate/verify all audit history")

    monkeypatch.setattr(store, "audit_rows", forbidden)
    monkeypatch.setattr(store, "verify_audit", forbidden)
    statements = []
    store.db.set_trace_callback(statements.append)
    try:
        result = project(case, grant)
    finally:
        store.db.set_trace_callback(None)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    audit_queries = [sql for sql in statements if "FROM audit" in sql]
    assert len(audit_queries) == 2
    assert "max(seq)" in audit_queries[0]
    assert "a.seq BETWEEN" in audit_queries[1] and "LIMIT 201" in audit_queries[1]
    plan = store.db.execute("EXPLAIN QUERY PLAN " + audit_queries[1]).fetchall()
    assert any("SEARCH a" in row[3] and ("INTEGER PRIMARY KEY" in row[3] or
        ("audit_category_seq" in row[3] and "seq>? AND seq<?" in row[3])) for row in plan)


async def test_duplicate_event_overflow_is_unknown(store, device, operator, capability):
    case = make(store, device, operator, capability)
    grant = await issue(case)
    for _ in range(200):
        store.audit("control", {"event": "SIMULATOR-EXCESS", "trial_id": grant.id}, device.site_id)
    assert project(case, grant)["status"] == "UNKNOWN"


async def test_explicit_export_recovers_old_target_events_after_full_chain_check(
        store, device, operator, capability, monkeypatch):
    case, grant, _, _ = await completed(store, device, operator, capability)
    expected = project(case, grant)
    for _ in range(600):
        store.audit("unrelated", {"event": "SIMULATOR-NOISE"}, "other-site")
    assert project(case, grant)["status"] == "UNKNOWN"
    verified = []
    check = store.verify_audit

    def verify():
        verified.append(True)
        return check()

    monkeypatch.setattr(store, "verify_audit", verify)
    before = list(store.db.iterdump())
    result = export_trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
    assert verified == [True]
    assert result == expected | {"audit_chain_verified": True}
    assert list(store.db.iterdump()) == before


async def test_export_target_overflow_is_unknown_even_with_valid_full_chain(store, device, operator, capability):
    case, grant, _, _ = await completed(store, device, operator, capability)
    for _ in range(201):
        store.audit("control", {"event": "SIMULATOR-TARGET-NOISE", "trial_id": grant.id}, device.site_id)
    result = export_trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert result["audit_chain_verified"]


async def test_export_checks_entire_chain_but_live_does_not_claim_it(store, device, operator, capability):
    store.audit("unrelated", {"event": "SIMULATOR-UNRELATED"}, "other-site")
    case, grant, _, _ = await completed(store, device, operator, capability)
    seq, body = audit_body(store, "SIMULATOR-UNRELATED")
    body["event"] = "SIMULATOR-DAMAGED"
    replace_audit(store, seq, body)
    live = project(case, grant)
    assert live["status"] == "RESTORATION_RECORDED" and not live["audit_chain_verified"]
    exported = export_trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
    assert exported["status"] == "UNKNOWN" and exported["reason"] == "audit_chain_invalid"
    assert not exported["restoration_proven"] and not exported["audit_chain_verified"]


async def test_durable_projection_survives_restart_without_runtime_or_new_grant(tmp_path, device, operator, capability):
    path = tmp_path / "SIMULATOR-EVIDENCE.db"
    store = Store(path)
    try:
        case, grant, _, _ = await completed(store, device, operator, capability)
        expected = project(case, grant)
    finally:
        store.close()
    store = Store(path)
    try:
        result = trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
        assert result == expected and result["restoration_proven"]
        assert len(store.list("control_trial")) == 1
    finally:
        store.close()


@pytest.mark.parametrize("damage", ["malformed_plan", "malformed_receipt", "naive_clock", "nonfinite", "malformed_device"])
async def test_malformed_records_do_not_escape_or_leak(store, device, operator, capability, damage):
    case, grant, forward, _ = await completed(store, device, operator, capability)
    if damage == "malformed_plan":
        store.db.execute("UPDATE plans SET body='[]' WHERE id=?", (forward.id,))
    elif damage == "malformed_receipt":
        store.put("command_protocol_receipts", forward.id, {"receipts": "SIMULATOR-PRIVATE-TOKEN"})
    elif damage == "malformed_device":
        store.put("device", device.id, {"vendor_id": "SIMULATOR-PRIVATE-TOKEN"})
    else:
        row = store.get("control_trial", grant.id)
        if damage == "naive_clock":
            row["grant"]["expires_at"] = (grant.expires_at + timedelta(seconds=1)).replace(tzinfo=None).isoformat()
            store.put("control_trial", grant.id, row)
        else:
            raw = json.dumps(row).replace('"target": 11', '"target": NaN')
            store.db.execute("UPDATE entities SET body=? WHERE kind='control_trial' AND id=?", (raw, grant.id))
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert "SIMULATOR-PRIVATE-TOKEN" not in encoded(result)
