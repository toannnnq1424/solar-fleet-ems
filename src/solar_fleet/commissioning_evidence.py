"""Sanitized, read-only summaries of durable commissioning trial records.

These are recorded software evidence, never acceptance or restored authority.
The caller authenticates the reader; both explicit scope arguments are checked
before returning any evidence. No adapter, trial service or runtime is invoked.

Live polling examines only the newest 200 audit sequence positions (plus one
overflow sentinel), using the existing sequence index. An older/incomplete trial
therefore stays UNKNOWN. Selected row hashes and predecessor links are checked;
this is not certification of the whole chain or of physical device behavior.
Only the explicit export callable scans/verifies the complete audit chain and
then retrieves up to 200 matching events from all history. Even that cannot
reconstruct process-local acquisition proof or establish hardware acceptance.
No native values, identities, calls or digests leave this module.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
from datetime import datetime

from .configuration_acquisition import configuration_binding_digest
from .control import fingerprint
from .control_receipts import call_digest, recorded_receipts
from .domain import CommandPurpose, CommandStatus, Device, SafetyError, VendorCall, utcnow
from .storage import encoded

AUDIT_LIMIT = 200
_ROW_KEYS = {"grant", "forward", "restore", "forward_dispatched", "restore_dispatched", "revoked", "closed"}
_GRANT_KEYS = {"id", "site_id", "device_id", "operator", "operator_revision", "binding_digest",
    "contract_id", "definition_digest", "integration", "revisions", "baseline", "target",
    "forward_calls", "restore_calls", "expires_at"}
_HASH = re.compile(r"[0-9a-f]{64}")


class _Incomplete(ValueError):
    pass


def _require(condition):
    if not condition:
        raise _Incomplete


def _time(value):
    stamp = datetime.fromisoformat(value)
    _require(stamp.tzinfo is not None and stamp.utcoffset() is not None)
    return stamp


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _same(actual, expected):
    if _number(expected):
        return _number(actual) and actual == expected
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(_same(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(_same(a, e) for a, e in zip(actual, expected))
    return actual == expected


def _empty(reason="incomplete_evidence"):
    # Every outward string is a literal. In particular, do not echo even scope
    # IDs: legacy IDs and malformed records can themselves contain identifiers.
    return {"status": "UNKNOWN", "reason": reason, "audit_chain_verified": False,
        "restoration_proven": False, "phases": {
            "baseline": {"acquired_read": False},
            "forward": {"protocol_receipt": False, "independent_readback": False},
            "restore": {"explicit_restore": False, "protocol_receipt": False, "independent_readback": False}}}


def _scope(store, trial_id, device_id, site_id):
    if not all(type(v) is str and 0 < len(v) <= 256 for v in (trial_id, device_id, site_id)):
        raise SafetyError("trial_evidence_unavailable")
    try:
        row = store.get("control_trial", trial_id)
        grant = row["grant"]
        if (grant["id"] != trial_id or grant["site_id"] != site_id or grant["device_id"] != device_id):
            raise ValueError
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError, RecursionError, sqlite3.Error):
        raise SafetyError("trial_evidence_unavailable") from None
    return row


def _events(store, grant, row, *, historical=False):
    upper = store.db.execute("SELECT coalesce(max(seq),0) FROM audit").fetchone()[0]
    lower = 1 if historical else max(1, upper - AUDIT_LIMIT)
    # For live reads a primary-key range bounds work, including unrelated rows.
    # Only export, after a successful full-chain check, searches all history.
    # No audit_rows(), schema/index mutation or live full scan.
    rows = store.db.execute("""
        SELECT a.*, (SELECT hash FROM audit p WHERE p.seq<a.seq ORDER BY p.seq DESC LIMIT 1) AS predecessor
        FROM audit a WHERE a.seq BETWEEN ? AND ? AND a.category='control' AND a.site_id=?
        AND CASE WHEN json_valid(a.body) THEN
            json_extract(a.body,'$.trial_id')=? OR json_extract(a.body,'$.command_id') IN (?,?)
            OR json_extract(a.body,'$.plan_id') IN (?,?) ELSE 0 END
        ORDER BY a.seq LIMIT ?
        """, (lower, upper, grant["site_id"], grant["id"], row["forward"], row["restore"],
              row["forward"], row["restore"], AUDIT_LIMIT + 1)).fetchall()
    _require(len(rows) <= AUDIT_LIMIT)
    result = []
    previous_time = None
    for raw in rows:
        _require(raw["previous_hash"] == (raw["predecessor"] or "0" * 64))
        _require(hashlib.sha256((raw["previous_hash"] + raw["body"]).encode()).hexdigest() == raw["hash"])
        event = json.loads(raw["body"])
        _require(event["site_id"] == grant["site_id"] and event["category"] == "control")
        stamp = _time(event["timestamp"])
        _require(stamp <= utcnow() and (previous_time is None or previous_time <= stamp))
        previous_time = stamp
        result.append({"seq": raw["seq"], "at": stamp, "body": event})
    return result


def _one(events, name, **identifiers):
    matches = [e for e in events if e["body"].get("event") == name
        and all(e["body"].get(k) == v for k, v in identifiers.items())]
    _require(len(matches) == 1)
    return matches[0]


def _observation(event, contract=None):
    obs = event["body"]["observation"]
    _require(set(obs) == {"kind", "observed_at", "contract_id"} and obs["kind"] == "ACQUIRED_TRANSACTION")
    _require(type(obs["contract_id"]) is str and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}", obs["contract_id"]))
    _require(contract is None or obs["contract_id"] == contract)
    stamp = _time(obs["observed_at"])
    _require(stamp <= event["at"])
    return obs["contract_id"], stamp


def _grant(row, device):
    _require(set(row) == _ROW_KEYS)
    _require(all(type(row[k]) is bool for k in ("forward_dispatched", "restore_dispatched", "closed", "revoked")))
    for phase in ("forward", "restore"):
        _require(row[phase] is None or (type(row[phase]) is str and 0 < len(row[phase]) <= 256))
        _require(row[phase] is not None or not row[phase + "_dispatched"])
    _require(row["restore"] is None or (row["forward"] is not None and row["forward"] != row["restore"]))
    grant = row["grant"]
    cloud = grant.get("delivery_mode") == "CORRELATED_CLOUD_ORDER_V1"
    _require(set(grant) == (_GRANT_KEYS | {"delivery_mode", "cloud_contract_id"} if cloud else _GRANT_KEYS))
    if cloud:
        _require(type(grant["cloud_contract_id"]) is str and
            re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}", grant["cloud_contract_id"]))
    encoded(grant)  # Reject nonfinite or unserializable nested data as well.
    _require(grant["binding_digest"] == configuration_binding_digest(device))
    _require(all(type(grant[k]) is str and _HASH.fullmatch(grant[k]) for k in ("binding_digest", "definition_digest")))
    _require(type(grant["contract_id"]) is str and bool(grant["contract_id"]))
    _require(type(grant["baseline"]) is dict and bool(grant["baseline"]) and _number(grant["target"]))
    _require(type(grant["operator"]) is dict and type(grant["operator"]["id"]) is str)
    _require(type(grant["operator_revision"]) is int and type(grant["revisions"]) is dict)
    for phase in ("forward", "restore"):
        calls = grant[phase + "_calls"]
        _require(type(calls) is list and len(calls) == 1)
        VendorCall.model_validate(calls[0])
    _time(grant["expires_at"])
    return grant


def _plan(store, grant, row, device, phase, issued, events):
    plan = store.plan(row[phase])
    command = store.command(row[phase])
    _require(plan is not None and command is not None)
    purpose = CommandPurpose.COMMISSIONING_FORWARD if phase == "forward" else CommandPurpose.COMMISSIONING_RESTORE
    _require(plan.id == row[phase] == command["id"] == command["plan_id"])
    _require(plan.site_id == grant["site_id"] == command["site_id"])
    _require(plan.device_id == grant["device_id"] == command["device_id"])
    _require(plan.operator_id == grant["operator"]["id"] == command["operator_id"])
    _require(plan.purpose == purpose and plan.trial_id == grant["id"])
    _require(plan.digest == fingerprint(plan) and plan.binding_digest == grant["binding_digest"])
    _require(plan.capability.identity == device.identity and plan.capability.intent == plan.intent)
    _require(plan.capability.semantic_match == "exact" and len(plan.capability.readback_fields) == 1)
    _require(plan.operator_revision == grant["operator_revision"] and plan.authority_revisions == grant["revisions"])
    _require(plan.revision_scope == "selected_objects_v1")
    _require(issued["at"] <= plan.created_at < plan.expires_at <= _time(grant["expires_at"]))
    field = plan.capability.readback_fields[0]
    baseline, target = grant["baseline"][field], grant["target"]
    _require(_number(baseline) and baseline != target)
    value = target if phase == "forward" else baseline
    previous = dict(grant["baseline"])
    if phase == "restore":
        previous[field] = target
    _require(_same(plan.parameters, {"value": value}) and _same(plan.expected, {field: value}))
    _require(_same(plan.previous, previous))
    _require(encoded([c.model_dump(mode="json") for c in plan.calls]) == encoded(grant[phase + "_calls"]))
    preview = _one(events, "dry_run", plan_id=plan.id)
    body = preview["body"]
    _require(issued["seq"] < preview["seq"] and plan.created_at <= preview["at"] <= plan.expires_at)
    _require(all(body[k] == v for k, v in {"purpose": purpose, "trial_id": grant["id"],
        "plan_digest": plan.digest, "operator": plan.operator_id, "device_id": plan.device_id,
        "intent": plan.intent}.items()))
    _require(_same(body["before"], plan.previous) and _same(body["expected"], plan.expected))
    statuses = [e for e in events if e["body"].get("event") == "command_status"
        and e["body"].get("command_id") == plan.id]
    _require(bool(statuses))
    for event in statuses:
        _require(preview["seq"] < event["seq"])
        _require(all(event["body"][k] == v for k, v in {"purpose": purpose, "trial_id": grant["id"],
            "operator": plan.operator_id, "device_id": plan.device_id, "intent": plan.intent}.items()))
        CommandStatus(event["body"]["status"])
    _require(statuses[-1]["body"]["status"] == command["status"])
    _require(plan.created_at <= _time(command["updated_at"]) <= statuses[-1]["at"])
    return plan, command, statuses, preview


def _phase(store, plan, command, statuses, events, contract, dispatched, proof, grant):
    receipts = recorded_receipts(store, plan)
    sending = _one(statuses, "command_status", status="SENDING")
    cloud = grant.get("delivery_mode") == "CORRELATED_CLOUD_ORDER_V1"
    if cloud:
        _require(not receipts and not any(e["body"].get("event") == "protocol_confirmed"
            and e["body"].get("command_id") == plan.id for e in events))
        matching = [e for e in events if e["body"].get("event") == "cloud_order_confirmed"
            and e["body"].get("command_id") == plan.id]
        if not matching:
            return None
        delivered = _one(events, "cloud_order_confirmed", command_id=plan.id)
        body = delivered["body"]
        orders = json.loads(command["order_ids"])
        _require(type(orders) is list and len(orders) == 1 and type(orders[0]) is str
            and 1 <= len(orders[0]) <= 256 and orders[0] == orders[0].strip()
            and all(c.isprintable() for c in orders[0]))
        _require(type(body["call_index"]) is int and body["call_index"] == 0)
        _require(all(body[k] == v for k, v in {"trial_id": grant["id"],
            "contract_id": grant["cloud_contract_id"], "order_id": orders[0],
            "request_digest": call_digest(plan.calls[0]), "binding_digest": plan.binding_digest,
            "plan_digest": plan.digest, "delivery_mode": "CORRELATED_CLOUD_ORDER_V1"}.items()))
        accepted = _one(statuses, "command_status", status="ACCEPTED")
        waiting = _one(statuses, "command_status", status="WAITING_DEVICE")
        confirmed = _time(body["observed_at"])
        bound = _time(body["readback_after"])
        _require(sending["seq"] < accepted["seq"] < waiting["seq"] < delivered["seq"])
        _require(waiting["at"] <= confirmed <= bound <= delivered["at"])
        proof["cloud_confirmation"] = True
    else:
        if not receipts:
            return None
        _require(len(receipts) == 1)
        receipt = receipts[0]
        delivered = _one(events, "protocol_confirmed", command_id=plan.id)
        body = delivered["body"]
        _require(type(body["call_index"]) is int and body["call_index"] == 0)
        _require(body["request_digest"] == receipt.request_digest and _time(body["confirmed_at"]) == receipt.confirmed_at)
        _require(sending["seq"] < delivered["seq"] and sending["at"] <= receipt.confirmed_at <= delivered["at"])
        bound = receipt.confirmed_at
        proof["protocol_receipt"] = True
    _require(dispatched)
    # TIMEOUT (including restart recovery) remains unknown even if a DB row or
    # a later value echo claims success. Nothing here reconciles or mutates it.
    if command["status"] != "VERIFIED":
        return None
    _require(not any(e["body"]["status"] in {"TIMEOUT", "FAILED", "CANCELLED", "UNSUPPORTED"} for e in statuses))
    accepted = _one(statuses, "command_status", status="ACCEPTED")
    verifying = _one(statuses, "command_status", status="VERIFYING")
    verified = _one(statuses, "command_status", status="VERIFIED")
    if not any(e["body"].get("event") == "configuration_readback_verified"
            and e["body"].get("command_id") == plan.id for e in events):
        return None
    read = _one(events, "configuration_readback_verified", command_id=plan.id)
    if not cloud:
        _require(delivered["seq"] < accepted["seq"])
    _require(accepted["seq"] < verifying["seq"] < verified["seq"] < read["seq"] and delivered["seq"] < verifying["seq"])
    _, observed = _observation(read, contract)
    _require(bound < observed <= verified["at"])
    _require(command["error"] is None and (cloud or json.loads(command["order_ids"]) == []))
    _require(_same(json.loads(command["readback"]), plan.expected))
    _require(_same(verified["body"]["readback"], plan.expected))
    proof["independent_readback"] = True
    return read


def _project(store, row, device_id, site_id, *, historical=False):
    device = Device.model_validate(store.get("device", device_id))
    _require(device.id == device_id and device.site_id == site_id)
    grant = _grant(row, device)
    events = _events(store, grant, row, historical=historical)
    # A cleared phase pointer cannot hide a command already audited for this
    # trial. Unconsumed previews are allowed; dispatched/status events are not.
    _require(all(e["body"].get("command_id") in {row["forward"], row["restore"]}
        for e in events if e["body"].get("event") in {"command_status", "commissioning_trial_restored"}))
    issued = _one(events, "commissioning_trial_issued", trial_id=grant["id"])
    _require(issued["body"]["definition_digest"] == grant["definition_digest"])
    _require(issued["body"]["operator"] == grant["operator"]["id"])
    _require(0 < (_time(grant["expires_at"]) - issued["at"]).total_seconds() <= 600)
    contract, observed = _observation(issued)
    _require(0 <= (issued["at"] - observed).total_seconds() < 60)
    result = _empty()
    if grant.get("delivery_mode") == "CORRELATED_CLOUD_ORDER_V1":
        for phase in ("forward", "restore"):
            result["phases"][phase]["cloud_confirmation"] = False
    result["phases"]["baseline"]["acquired_read"] = True
    result.update(status="BASELINE_RECORDED", reason="baseline_only")
    plans, reads = {}, {}
    for phase in ("forward", "restore"):
        if row[phase] is None:
            continue
        plan, command, statuses, preview = _plan(store, grant, row, device, phase, issued, events)
        plans[phase] = plan
        if phase == "restore":
            _require(reads.get("forward") is not None and reads["forward"]["seq"] < preview["seq"])
            _require(plan.capability == plans["forward"].capability and plan.intent == plans["forward"].intent)
            result["phases"][phase]["explicit_restore"] = True
        reads[phase] = _phase(store, plan, command, statuses, events, contract,
            row[phase + "_dispatched"], result["phases"][phase], grant)
        if reads[phase] is None:
            result.update(status="UNKNOWN", reason="phase_outcome_unknown")
            return result
        result.update(status="FORWARD_RECORDED", reason="restore_not_proven")
    if reads.get("restore") is not None:
        restored = _one(events, "commissioning_trial_restored", trial_id=grant["id"], command_id=row["restore"])
        _require(row["closed"] and reads["restore"]["seq"] < restored["seq"])
        _require(restored["body"]["operator"] == grant["operator"]["id"])
        result.update(status="RESTORATION_RECORDED", reason="explicit_restore_and_readback_recorded",
            restoration_proven=True)
    elif row["closed"]:
        result.update(status="UNKNOWN", reason="closure_is_not_restoration")
    return result


def trial_evidence(store, trial_id: str, *, device_id: str, site_id: str) -> dict:
    """Read a scoped DTO; caller must supply an authenticated, authorized scope.

    Scope mismatch/missing trial raises a single sanitized SafetyError. Malformed,
    incomplete or out-of-window evidence returns UNKNOWN without record content.
    """
    with store.lock:
        row = _scope(store, trial_id, device_id, site_id)
        try:
            return _project(store, row, device_id, site_id)
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError, RecursionError, SafetyError, sqlite3.Error):
            return _empty()


def export_trial_evidence(store, trial_id: str, *, device_id: str, site_id: str) -> dict:
    """Full-chain check followed by an all-history, bounded target projection.

    More than 200 matching events fails closed. A valid chain does not certify
    entity/plan tables, grant authority, or turn a timeout into a known state.
    """
    with store.lock:
        row = _scope(store, trial_id, device_id, site_id)
        try:
            valid = store.verify_audit()
        except (ValueError, TypeError, sqlite3.Error):
            valid = False
        if not valid:
            return _empty("audit_chain_invalid")
        try:
            result = _project(store, row, device_id, site_id, historical=True)
        except (KeyError, ValueError, TypeError, AttributeError, OverflowError, RecursionError, SafetyError, sqlite3.Error):
            result = _empty()
        result["audit_chain_verified"] = True
        return result
