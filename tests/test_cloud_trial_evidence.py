"""Read-only projection of synthetic correlated cloud trials; no account I/O."""

import json

import pytest
from test_cloud_control_trials import CONTRACT, cloud_case
from test_commissioning_evidence import audit_body, delete_event, replace_audit
from test_control_trials import RESTORE, execute, issue

from solar_fleet.commissioning_evidence import export_trial_evidence, trial_evidence


def project(case, grant):
    return trial_evidence(case.store, grant.id, device_id=case.device.id, site_id=case.device.site_id)


async def completed(store, device, operator, capability):
    store.put("device", device.id, device.model_dump(mode="json"))
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    restore = await execute(case, grant, RESTORE)
    return case, grant, forward, restore


async def test_cloud_proof_is_distinct_from_protocol_receipt_and_does_not_restore_authority(
        store, device, operator, capability):
    case, grant, _, _ = await completed(store, device, operator, capability)
    case.trials._live.clear()
    before = list(store.db.iterdump())
    sends, reads = case.sim.sent, case.sim.reads
    result = project(case, grant)
    assert result["status"] == "RESTORATION_RECORDED" and result["restoration_proven"]
    for phase in ("forward", "restore"):
        assert result["phases"][phase]["protocol_receipt"] is False
        assert result["phases"][phase]["cloud_confirmation"] is True
        assert result["phases"][phase]["independent_readback"] is True
    assert export_trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id) == (
        result | {"audit_chain_verified": True})
    assert list(store.db.iterdump()) == before and (case.sim.sent, case.sim.reads) == (sends, reads)
    assert not case.trials._live and not case.trials._cloud_completions
    assert CONTRACT not in json.dumps(result) and "SIMULATOR-CLOUD" not in json.dumps(result)
    assert not case.unknown.hardware_verified


@pytest.mark.parametrize("damage", ["missing", "duplicate", "order", "request", "binding", "plan",
    "contract", "mode", "trial", "index", "bound", "early", "mixed", "readback"])
async def test_missing_mismatched_or_mixed_cloud_audit_cannot_claim_restoration(
        store, device, operator, capability, damage):
    case, grant, forward, _ = await completed(store, device, operator, capability)
    seq, body = audit_body(store, "cloud_order_confirmed", forward.id)
    if damage == "missing":
        delete_event(store, "cloud_order_confirmed", forward.id)
    elif damage == "duplicate":
        store.audit("control", {k: v for k, v in body.items() if k not in {"timestamp", "category", "site_id"}}, device.site_id)
    elif damage == "mixed":
        store.audit("control", {"event": "protocol_confirmed", "command_id": forward.id}, device.site_id)
    elif damage == "readback":
        seq, body = audit_body(store, "configuration_readback_verified", forward.id)
        body["observation"]["observed_at"] = grant.expires_at.isoformat()
        replace_audit(store, seq, body, rechain=True)
    else:
        fields = {"order": "order_id", "request": "request_digest", "binding": "binding_digest",
            "plan": "plan_digest", "contract": "contract_id", "mode": "delivery_mode", "trial": "trial_id"}
        if damage in fields:
            body[fields[damage]] = "SIMULATOR-UNRELATED"
        elif damage == "index":
            body["call_index"] = False
        elif damage == "bound":
            body["readback_after"] = grant.expires_at.isoformat()
        elif damage == "early":
            body["observed_at"] = "2000-01-01T00:00:00+00:00"
        replace_audit(store, seq, body, rechain=True)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]


async def test_cloud_confirmation_without_fresh_readback_remains_incomplete(store, device, operator, capability):
    store.put("device", device.id, device.model_dump(mode="json"))
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    case.sim.readback_bad = "missing_proof"
    await execute(case, grant)
    result = project(case, grant)
    assert result["status"] == "UNKNOWN" and not result["restoration_proven"]
    assert result["phases"]["forward"]["cloud_confirmation"]
    assert not result["phases"]["forward"]["independent_readback"]
