"""First-trial engine contracts against explicit SIMULATOR producers, never hardware."""

import asyncio
import hashlib
import json
import math
import time
from dataclasses import replace
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest
from test_control import settle, setup

from solar_fleet import control_trials
from solar_fleet.capability_profiles import ControlDefinition, IntentContract
from solar_fleet.configuration_acquisition import (
    AcquisitionPolicy,
    FieldAcquisition,
    configuration_binding_digest,
    digest,
    record_configuration_acquisition,
)
from solar_fleet.control import CommandEngine, fingerprint
from solar_fleet.control_receipts import SynchronousReceipt, call_digest
from solar_fleet.control_trials import ControlTrials, TrialContract, TrialRecovery
from solar_fleet.dispatch_attempt import declare_before_dispatch, mark_dispatch_started
from solar_fleet.domain import (
    Ack,
    CommandPlan,
    CommandPurpose,
    CommandStatus,
    Configuration,
    Constraint,
    Principal,
    Role,
    SafetyError,
    VendorCall,
    utcnow,
)
from solar_fleet.security import create_user, new_session, principal, require_session_principal, session_user
from solar_fleet.storage import Store, encoded

FORWARD = CommandPurpose.COMMISSIONING_FORWARD
RESTORE = CommandPurpose.COMMISSIONING_RESTORE


class TrialSimulator:
    version = "SIMULATOR-TRIAL-1"

    def __init__(self):
        self.value = 10
        self.mode = "SIMULATOR_NORMAL"
        self.sent = 0
        self.reads = 0
        self.bad = None
        self.readback_bad = None
        self.saved = None
        self.block_at = None
        self.entered, self.release = asyncio.Event(), asyncio.Event()

    def configuration_acquisition_policy(self, device):
        return AcquisitionPolicy(device.id, configuration_binding_digest(device), "SIMULATOR_TRIAL_ACQUISITION",
            (("maxChargeCurrent", "sim:limit"), ("mode", "sim:mode")))

    async def configuration(self, device, *, dynamic_read=False):
        assert dynamic_read is True
        self.reads += 1
        started = time.monotonic_ns()
        if self.reads == self.block_at:
            self.entered.set()
            await self.release.wait()
        bad = self.readback_bad if self.sent and self.readback_bad is not None else self.bad
        if bad == "cached" and self.saved:
            return self.saved
        values = {"maxChargeCurrent": float(self.value) if bad == "float_values" else self.value, "mode": self.mode}
        config = Configuration(values=values)
        if bad == "json_copy":
            return Configuration.model_validate_json(self.saved.model_dump_json())
        if bad == "missing_proof":
            return config
        if bad == "clock_only":
            return Configuration(values=values, device_timestamp=utcnow(), freshness_verified=True)
        fields = [FieldAcquisition(field, address, digest({"read": address}), digest({"value": values[field]}),
            "SIMULATOR-TRANSACTION", started, time.monotonic_ns())
            for field, address in self.configuration_acquisition_policy(device).field_addresses]
        if bad == "partial":
            fields = fields[:-1]
        self.saved = record_configuration_acquisition(config, fields)
        return self.saved

    async def send(self, call, *, before_send):
        declare_before_dispatch()
        before_send()
        if self.bad == "not_started":
            raise SafetyError("SIMULATOR_FAILED_BEFORE_WIRE")
        mark_dispatch_started()
        self.sent += 1
        if self.bad == "timeout":
            raise SafetyError("SIMULATOR_OUTCOME_UNKNOWN")
        if self.bad != "mismatch":
            self.value = call.body["value"]
        if self.bad == "context_readback":
            self.mode = "SIMULATOR_CHANGED"
        if self.bad == "ack":
            return Ack(order_id="SIMULATOR-ORDER", online=True)
        envelopes = {"http_success": {"code": "00000", "success": True},
            "result_status": {"data": {"result": "SUCCESS", "status": "SUCCESS"}},
            "receipt_dict": {"kind": "PROTOCOL_CONFIRMED", "request_digest": call_digest(call),
                "confirmed_at": utcnow(), "online": True}, "none": None, "boolean": True}
        if self.bad in envelopes:
            return envelopes[self.bad]
        receipt = SynchronousReceipt(request_digest=call_digest(call), confirmed_at=utcnow(), online=True)
        if self.bad == "receipt":
            return receipt.model_copy(update={"request_digest": "0" * 64})
        if self.bad == "receipt_old":
            return receipt.model_copy(update={"confirmed_at": utcnow() - timedelta(seconds=10)})
        if self.bad == "receipt_future":
            return receipt.model_copy(update={"confirmed_at": utcnow() + timedelta(seconds=10)})
        if self.bad == "receipt_offline":
            return receipt.model_copy(update={"online": False})
        return receipt


class TrialCompiler:
    def __init__(self, definition):
        self.definition = definition
        self.address = "SIMULATOR-SET-LIMIT"
        self.calls = 1

    def definition_digest(self, device, intent):
        if device.identity != self.definition.identity or intent != self.definition.contracts[0].intent:
            raise SafetyError("SIMULATOR_MAPPING_UNAVAILABLE")
        return self.definition.digest

    def __call__(self, device, intent, parameters):
        return ([VendorCall(path="/simulator-trial", body={"sn": device.vendor_id,
            "address": self.address, **parameters})] * self.calls, {"maxChargeCurrent": parameters["value"]})


def trial_engine(store, device, operator, capability, *, step=1, minimum=0, maximum=50):
    sim = TrialSimulator()
    definition = ControlDefinition(id="SIMULATOR-REVIEWED-SETTER", version="1", adapter_version=sim.version,
        vendor_api_version="SIMULATOR-1", identity=device.identity, transport="SIMULATOR",
        compilation_digest=digest({"address": "SIMULATOR-SET-LIMIT"}), contracts=[IntentContract(
            intent="SET_MAX_CHARGE_CURRENT", group="battery", explanation_vi="SIMULATOR ONLY",
            explanation_en="SIMULATOR ONLY", constraints={"value": Constraint(min=minimum, max=maximum, step=step, unit="A")},
            readback_fields=["maxChargeCurrent"], required_permission="battery_settings")])
    compiler = TrialCompiler(definition)
    contract = TrialContract(definition, compiler, sim, sim.configuration_acquisition_policy(device), step)
    trials = ControlTrials(store, (contract,))
    operator.permissions = ["battery_settings"]
    unknown = capability.model_copy(update={"state": "UNKNOWN", "hardware_verified": False,
        "evidence_ids": [], "evidence_grade": "F"})
    engine = CommandEngine(store, lambda id: device, lambda d: sim, lambda d, i: unknown, lambda id: operator,
        writes_enabled=True, poll_seconds=0.001, timeout_seconds=0.3, trial_service=trials)
    return SimpleNamespace(engine=engine, sim=sim, compiler=compiler, definition=definition,
        contract=contract, trials=trials, unknown=unknown, user=operator, device=device, store=store)


async def issue(case, **kwargs):
    return await case.engine.issue_trial(case.user, case.device.id, case.definition.id,
        baseline=kwargs.pop("baseline", 10), target=kwargs.pop("target", 11), **kwargs)


async def preview(case, grant, purpose=FORWARD):
    return await case.engine.preview_trial(case.user, grant.id, purpose=purpose)


async def confirm(case, grant, plan, key="SIMULATOR-TRIAL-KEY-001"):
    return await case.engine.confirm_trial(case.user, plan.id, plan.digest, key, trial_id=grant.id)


async def execute(case, grant, purpose=FORWARD, *, key=None):
    plan = await preview(case, grant, purpose)
    await confirm(case, grant, plan, key or "SIMULATOR-TRIAL-KEY-" + purpose.value)
    await settle(case.engine)
    return plan


async def test_real_shared_preview_confirm_forward_and_explicit_restoration(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    with pytest.raises(SafetyError, match="capability_or_parameter_unverified"):
        await case.engine.preview(operator, device.id, capability.intent, {"value": 11})
    grant = await issue(case)
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)
    plan = await preview(case, grant)
    assert case.sim.sent == 0
    assert plan.purpose == FORWARD and plan.trial_id == grant.id
    assert plan.capability.state == "UNKNOWN" and not plan.capability.hardware_verified
    assert plan.capability.acceptance_id is None and plan.capability.evidence_ids == []
    assert plan.expires_at <= grant.expires_at
    with pytest.raises(SafetyError, match="command_purpose_mismatch"):
        await case.engine.confirm(operator, plan.id, plan.digest, "SIMULATOR-ORDINARY-CONFIRM")
    await confirm(case, grant, plan)
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "VERIFIED"
    assert case.sim.sent == 1 and case.sim.value == 11
    restore = await execute(case, grant, RESTORE)
    assert store.command(restore.id)["status"] == "VERIFIED"
    assert case.sim.sent == 2 and case.sim.value == 10
    assert store.get("control_trial", grant.id)["closed"] is True
    assert store.get("control_trial_device", device.id)["closed"] is True
    assert not case.unknown.hardware_verified and case.unknown.state == "UNKNOWN"
    assert case.sim.reads == 7 and store.verify_audit()


async def test_phase_claim_atomic_idempotent_and_cannot_use_second_preview(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    first, second = await preview(case, grant), await preview(case, grant)
    replies = await asyncio.gather(*(confirm(case, grant, first) for _ in range(8)))
    await settle(case.engine)
    assert len({r["id"] for r in replies}) == 1 and case.sim.sent == 1
    with pytest.raises(SafetyError, match="trial_phase_consumed"):
        await confirm(case, grant, second, "SIMULATOR-SECOND-PREVIEW")
    assert store.command(second.id) is None
    with pytest.raises(SafetyError, match="idempotency_conflict"):
        await confirm(case, grant, first, "SIMULATOR-DIFFERENT-KEY")
    restore = await execute(case, grant, RESTORE)
    await confirm(case, grant, restore, "SIMULATOR-TRIAL-KEY-" + RESTORE.value)
    await confirm(case, grant, first)
    assert case.sim.sent == 2
    with pytest.raises(SafetyError, match="trial_phase_consumed"):
        await preview(case, grant, RESTORE)


@pytest.mark.parametrize("bad", ["timeout", "mismatch", "receipt", "ack", "context_readback"])
async def test_unknown_outcome_never_retries_or_restores(store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.bad = bad
    await confirm(case, grant, plan)
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert case.sim.sent == 1 and not store.get("control_trial", grant.id)["closed"]
    await confirm(case, grant, plan)
    assert case.sim.sent == 1
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)
    with pytest.raises(SafetyError, match="device_has_unresolved_command"):
        await issue(case)
    assert store.verify_audit()


async def test_readback_must_distinguish_small_delta_despite_normal_tolerance(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability, step=0.1)
    grant = await issue(case, target=10.1)
    case.sim.bad = "mismatch"
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "TIMEOUT" and case.sim.sent == 1


@pytest.mark.parametrize("bad", ["missing_proof", "clock_only", "cached"])
async def test_cached_or_unproven_baseline_is_not_trial_authority(store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability)
    if bad == "cached":
        grant = await issue(case)
        case.sim.bad = bad
        with pytest.raises(SafetyError, match="configuration_acquisition_unverified"):
            await preview(case, grant)
    else:
        case.sim.bad = bad
        with pytest.raises(SafetyError, match="configuration_acquisition_unverified"):
            await issue(case)
        assert not store.list("control_trial")
    assert case.sim.sent == 0


@pytest.mark.parametrize("values", [dict(target=True), dict(target="11"), dict(target=12), dict(target=10),
    dict(target=float("inf")), dict(target=float("nan")), dict(baseline=True), dict(baseline=9),
    dict(target=10.5), dict(ttl_seconds=601), dict(ttl_seconds=0), dict(ttl_seconds=True)])
async def test_only_bounded_finite_reviewed_numeric_step(store, device, operator, capability, values):
    case = trial_engine(store, device, operator, capability)
    with pytest.raises(SafetyError):
        await issue(case, **values)
    assert case.sim.sent == 0 and not store.list("control_trial")


@pytest.mark.parametrize("gate", ["readonly", "admin", "viewer", "scope", "permission", "offline", "stale"])
async def test_normal_authority_and_write_gates_still_apply(store, device, operator, capability, gate):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    if gate == "readonly":
        case.engine.writes_enabled = False
    elif gate == "admin":
        operator.role = Role.ADMIN
    elif gate == "viewer":
        operator.role = Role.VIEWER
    elif gate == "scope":
        operator.site_ids = []
    elif gate == "permission":
        operator.permissions = []
    elif gate == "offline":
        device.online = False
    else:
        device.last_seen = utcnow() - timedelta(seconds=121)
    with pytest.raises(SafetyError):
        await confirm(case, grant, plan)
    assert case.sim.sent == 0 and store.command(plan.id) is None


@pytest.mark.parametrize("mutation", ["account", "identity", "compiler", "wire", "adapter", "producer",
    "revision", "operator", "revoked", "expiry", "monotonic"])
async def test_pinned_grant_context_and_revocation(store, device, operator, capability, monkeypatch, mutation):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    if mutation == "account":
        device.integration_id = "SIMULATOR-OTHER-ACCOUNT"
    elif mutation == "identity":
        device.identity.firmware = "SIMULATOR-NEW-FIRMWARE"
    elif mutation == "compiler":
        case.definition.version = "2"
    elif mutation == "wire":
        case.compiler.address = "SIMULATOR-OTHER-ADDRESS"
    elif mutation == "adapter":
        case.engine.adapter = lambda d: TrialSimulator()
    elif mutation == "producer":
        case.sim.configuration = lambda d: None
    elif mutation == "revision":
        store.put("site", device.site_id, {"name": "SIMULATOR-CHANGED"})
    elif mutation == "operator":
        operator._authority_revision += 1
    elif mutation == "revoked":
        case.trials.revoke(grant.id)
    elif mutation == "expiry":
        monkeypatch.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
    else:
        case.trials._live[grant.id] = replace(case.trials._live[grant.id], deadline=0)
    if mutation == "wire":
        # Calls are checked again inside the same execution task before dispatch.
        await confirm(case, grant, plan)
        await settle(case.engine)
        assert store.command(plan.id)["status"] == "FAILED"
    else:
        with pytest.raises(SafetyError):
            await confirm(case, grant, plan)
    assert case.sim.sent == 0


@pytest.mark.parametrize("stage", ["issue", "preview", "execute"])
async def test_authority_change_during_acquisition_blocks_dispatch(store, device, operator, capability, stage):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case) if stage != "issue" else None
    plan = await preview(case, grant) if stage == "execute" else None
    case.sim.block_at = case.sim.reads + 1
    if stage == "execute":
        await confirm(case, grant, plan)
        task = None
    else:
        task = asyncio.create_task(issue(case) if stage == "issue" else preview(case, grant))
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    operator._authority_revision += 1
    case.sim.release.set()
    if task:
        with pytest.raises(SafetyError):
            await task
    else:
        await settle(case.engine)
        assert store.command(plan.id)["status"] == "FAILED"
    assert case.sim.sent == 0


async def test_baseline_and_full_safety_context_rechecked_before_send(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.mode = "SIMULATOR_CHANGED"
    await confirm(case, grant, plan)
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "FAILED" and case.sim.sent == 0
    assert store.command(plan.id)["error"] == "trial_baseline_changed"


@pytest.mark.parametrize("phase", ["unclaimed", "failed_forward", "verified_forward"])
async def test_restart_durable_reservation_cannot_recreate_authority(tmp_path, device, operator, capability, phase):
    path = tmp_path / "SIMULATOR-ONLY.db"
    store = Store(path)
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    if phase != "unclaimed":
        if phase == "failed_forward":
            case.sim.bad = "not_started"
        plan = await execute(case, grant)
        assert store.command(plan.id)["status"] == ("FAILED" if phase == "failed_forward" else "VERIFIED")
    store.close()
    restored = Store(path)
    try:
        new_case = trial_engine(restored, device, operator, capability)
        with pytest.raises(SafetyError, match="trial_authority_unavailable"):
            await preview(new_case, grant, RESTORE)
        with pytest.raises(SafetyError, match="device_has_open_trial"):
            await issue(new_case)
        with pytest.raises(SafetyError, match="device_has_open_trial"):
            new_case.engine.assert_clear(device.id)
        with pytest.raises(SafetyError, match="trial_authority_unavailable"):
            new_case.trials.revoke(grant.id)
        assert restored.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
        assert new_case.sim.sent == 0
    finally:
        restored.close()


async def test_no_default_service_or_data_only_grant_can_enable_trial(store, device, operator, capability):
    normal, _ = setup(store, device, operator, capability)
    with pytest.raises(SafetyError, match="commissioning_trials_disabled"):
        await normal.issue_trial(operator, device.id, "SIMULATOR-FAKE", baseline=10, target=11)
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    case.trials._live.clear()
    with pytest.raises(SafetyError, match="trial_authority_unavailable"):
        await preview(case, grant)
    assert case.sim.sent == 0


@pytest.mark.parametrize("bad", ["unpinned", "large_delta", "boolean", "unreviewed_compiler", "missing_producer"])
def test_reviewed_contract_prerequisites_are_not_inferred(store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability)
    contract = case.contract
    if bad == "unpinned":
        contract = replace(contract, definition=case.definition.model_copy(update={"compilation_digest": None}))
    elif bad == "large_delta":
        contract = replace(contract, max_delta=5)
    elif bad == "boolean":
        contract = replace(contract, max_delta=True)
    elif bad == "unreviewed_compiler":
        contract = replace(contract, compiler=lambda *a: None)
    else:
        contract = replace(contract, adapter=SimpleNamespace(configuration=None, send=None))
    with pytest.raises(ValueError):
        ControlTrials(store, (contract,))


async def test_regular_plan_digest_and_execution_remain_compatible(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    plan = await engine.preview(operator, device.id, capability.intent, {"value": 20})
    for revision_scope in ("kind_wide", "selected_objects_v1"):
        legacy = plan.model_copy(update={"revision_scope": revision_scope})
        excluded = {"digest", "purpose", "trial_id"}
        if revision_scope == "kind_wide":
            excluded.add("revision_scope")
        expected = hashlib.sha256(encoded(legacy.model_dump(mode="json", exclude=excluded)).encode()).hexdigest()
        assert fingerprint(legacy) == expected
        payload = json.loads(legacy.model_dump_json())
        payload.pop("purpose")
        payload.pop("trial_id")
        assert fingerprint(CommandPlan.model_validate(payload)) == expected
    await engine.confirm(operator, plan.id, plan.digest, "SIMULATOR-NORMAL-COMPATIBILITY")
    await settle(engine)
    assert store.command(plan.id)["status"] == "VERIFIED" and sim.sent == 1


async def test_trial_compiler_does_not_change_normal_registry_acceptance_gate(store, device, operator, capability):
    from solar_fleet.integration import IntegrationPlugin, IntegrationRegistry

    case = trial_engine(store, device, operator, capability)
    registry = IntegrationRegistry()
    registry.register(IntegrationPlugin(id=device.identity.vendor, version=case.sim.version,
        factory=lambda *a: case.sim, plant=lambda x: x, device=lambda x: x, measurement=lambda x: x,
        namespace="simulator", evidence_ids=("SIMULATOR-ONLY",), authentication="TEST",
        compile_intent=case.compiler, control_definitions=(case.definition,)))
    case.engine.compiler = registry.compile
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registry.compile(device, capability.intent, {"value": 11})
    grant = await issue(case)
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "VERIFIED"
    assert registry.profiles.resolve(device, capability.intent) is None
    with pytest.raises(SafetyError, match="capability_or_parameter_unverified"):
        await case.engine.preview(operator, device.id, capability.intent, {"value": 11})


async def test_failed_restoration_stays_quarantined_and_cannot_be_reissued(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    await execute(case, grant)
    case.sim.bad = "mismatch"
    restore = await execute(case, grant, RESTORE)
    assert store.command(restore.id)["status"] == "TIMEOUT"
    assert case.sim.sent == 2 and not store.get("control_trial", grant.id)["closed"]
    with pytest.raises(SafetyError, match="trial_phase_consumed"):
        await preview(case, grant, RESTORE)
    with pytest.raises(SafetyError, match="device_has_unresolved_command"):
        case.engine.assert_clear(device.id)


async def test_normal_accepted_plan_is_blocked_while_trial_requires_restoration(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    case.engine.capability = lambda d, i: capability
    # Obtain a normal plan before the device is reserved for commissioning.
    case.engine.compiler = lambda d, i, p: ([VendorCall(path="/simulator", body=p)], {"maxChargeCurrent": p["value"]})
    normal = await case.engine.preview(operator, device.id, capability.intent, {"value": 20})
    grant = await issue(case)
    await execute(case, grant)
    with pytest.raises(SafetyError, match="device_has_open_trial"):
        await case.engine.preview(operator, device.id, capability.intent, {"value": 20})
    await case.engine.confirm(operator, normal.id, normal.digest, "SIMULATOR-PREEXISTING-NORMAL")
    await settle(case.engine)
    assert store.command(normal.id)["error"] == "device_has_open_trial" and case.sim.sent == 1


async def test_revoke_unused_expired_grant_releases_only_unused_reservation(store, device, operator, capability, monkeypatch):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    with monkeypatch.context() as scoped:
        scoped.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
        case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id)["closed"] is True
    with pytest.raises(SafetyError, match="trial_revoked"):
        await confirm(case, grant, plan)
    another = await issue(case)
    case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id) == {"trial_id": another.id, "closed": False}
    await execute(case, another)
    case.trials.revoke(another.id)
    assert store.get("control_trial_device", device.id)["closed"] is False


async def test_global_idempotency_conflict_does_not_consume_trial_phase(store, device, operator, capability):
    first = trial_engine(store, device, operator, capability)
    first_grant = await issue(first)
    await execute(first, first_grant)
    other = device.model_copy(deep=True, update={"id": "SIMULATOR-SECOND-DEVICE", "vendor_id": "SIMULATOR-SECOND"})
    second = trial_engine(store, other, operator, capability)
    grant = await issue(second)
    plan = await preview(second, grant)
    with pytest.raises(SafetyError, match="idempotency_conflict"):
        await confirm(second, grant, plan, "SIMULATOR-TRIAL-KEY-" + FORWARD.value)
    assert store.get("control_trial", grant.id)["forward"] is None
    assert store.command(plan.id) is None
    await confirm(second, grant, plan, "SIMULATOR-INDEPENDENT-KEY")
    await settle(second.engine)
    assert second.sim.sent == 1 and store.command(plan.id)["status"] == "VERIFIED"


async def test_cancellation_after_dispatch_retains_quarantine(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.block_at = case.sim.reads + 2  # Pre-send config, then independent readback.
    await confirm(case, grant, plan)
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    await case.engine.close()
    assert case.sim.sent == 1 and store.command(plan.id)["status"] == "TIMEOUT"
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)


async def test_digest_and_purpose_cannot_be_changed_to_reuse_normal_confirmation(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    with pytest.raises(SafetyError, match="plan_digest_mismatch"):
        await case.engine.confirm_trial(operator, plan.id, "0" * 64, "SIMULATOR-TAMPERED-DIGEST", trial_id=grant.id)
    altered = plan.model_copy(update={"purpose": CommandPurpose.CONTROL, "trial_id": None})
    altered.digest = fingerprint(altered)
    store.db.execute("UPDATE plans SET body=? WHERE id=?", (altered.model_dump_json(), plan.id))
    with pytest.raises(SafetyError, match="capability_or_parameter_unverified"):
        await case.engine.confirm(operator, plan.id, altered.digest, "SIMULATOR-ALTERED-PURPOSE")
    assert case.sim.sent == 0


async def test_exact_numeric_representation_is_not_a_different_baseline(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    case.sim.bad = "float_values"
    grant = await issue(case, baseline=10, target=11)
    forward = await execute(case, grant)
    assert store.command(forward.id)["status"] == "VERIFIED"
    restore = await execute(case, grant, RESTORE)
    assert store.command(restore.id)["status"] == "VERIFIED" and case.sim.sent == 2


async def test_boolean_safety_context_cannot_equal_a_numeric_context(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    case.sim.mode = 1
    grant = await issue(case)
    case.sim.mode = True
    with pytest.raises(SafetyError, match="trial_baseline_changed"):
        await preview(case, grant)
    assert case.sim.sent == 0


async def test_out_of_range_zero_cannot_be_a_restoration_baseline(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability, minimum=1, maximum=100)
    case.sim.value = 0
    # Compiler need not even construct a forward call when restoration is invalid.
    case.compiler.calls = 0
    with pytest.raises(SafetyError, match="trial_baseline_outside_reviewed_range"):
        await issue(case, baseline=0, target=1)
    assert not store.list("control_trial") and not store.commands() and case.sim.sent == 0


async def test_legitimate_zero_is_preserved_for_both_application_and_restoration(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability, minimum=0, maximum=100)
    case.sim.value = 0
    grant = await issue(case, baseline=0, target=1)
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "VERIFIED" and case.sim.value == 1
    restore = await preview(case, grant, RESTORE)
    assert restore.parameters == {"value": 0} and restore.expected == {"maxChargeCurrent": 0}
    await confirm(case, grant, restore, "SIMULATOR-RESTORE-ZERO")
    await settle(case.engine)
    assert store.command(restore.id)["status"] == "VERIFIED" and case.sim.value == 0
    assert case.sim.sent == 2 and store.get("control_trial", grant.id)["closed"] is True


@pytest.mark.parametrize("bad", ["missing_proof", "clock_only", "partial"])
async def test_in_range_zero_still_requires_real_acquisition(store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability, minimum=0, maximum=100)
    case.sim.value = 0
    case.sim.bad = bad
    with pytest.raises(SafetyError, match="configuration_acquisition_unverified"):
        await issue(case, baseline=0, target=1)
    assert case.sim.sent == 0 and not store.list("control_trial")


@pytest.mark.parametrize("bad", ["http_success", "result_status", "receipt_dict", "none", "boolean",
    "receipt_old", "receipt_future", "receipt_offline"])
async def test_envelope_and_invalid_receipts_do_not_create_confirmation_or_readback(
        store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.bad = bad
    await confirm(case, grant, plan)
    await settle(case.engine)
    command = store.command(plan.id)
    assert command["status"] == "TIMEOUT" and command["readback"] is None
    assert json.loads(command["order_ids"]) == []
    assert case.sim.sent == 1 and case.sim.reads == 3  # No admitted receipt, no post-write success read.
    assert store.get("command_protocol_receipts", plan.id) is None
    assert not any(row["body"].get("event") in {"protocol_confirmed", "configuration_readback_verified"}
        for row in store.audit_rows("control"))
    await confirm(case, grant, plan)
    assert case.sim.sent == 1


@pytest.mark.parametrize("bad", ["cached", "json_copy", "missing_proof", "clock_only", "partial"])
async def test_valid_receipt_never_substitutes_for_independent_post_write_acquisition(
        store, device, operator, capability, bad):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.readback_bad = bad
    await confirm(case, grant, plan)
    await settle(case.engine)
    command = store.command(plan.id)
    assert command["status"] == "TIMEOUT" and command["readback"] is None
    # Delivery evidence stays honest: one real simulator receipt, no readback claim.
    assert len(store.get("command_protocol_receipts", plan.id)["receipts"]) == 1
    assert not any(row["body"].get("event") == "configuration_readback_verified"
        for row in store.audit_rows("control"))
    assert case.sim.value == 11 and case.sim.sent == 1
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)


async def test_confirmation_queues_only_and_requires_actual_completion_before_restoration(
        store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.block_at = case.sim.reads + 1
    accepted = await confirm(case, grant, plan)
    assert accepted["status"] == "CREATED" and case.sim.sent == 0
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    try:
        with pytest.raises(SafetyError, match="trial_forward_not_verified"):
            await preview(case, grant, RESTORE)
    finally:
        case.sim.release.set()
        await settle(case.engine)
    assert store.command(plan.id)["status"] == "VERIFIED" and case.sim.sent == 1


@pytest.mark.parametrize("when", ["before_preview", "after_preview"])
async def test_explicit_restore_does_not_overwrite_a_new_external_value(
        store, device, operator, capability, when):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    await execute(case, grant)
    if when == "before_preview":
        case.sim.value = 12
        with pytest.raises(SafetyError, match="trial_baseline_changed"):
            await preview(case, grant, RESTORE)
    else:
        restore = await preview(case, grant, RESTORE)
        case.sim.value = 12
        await confirm(case, grant, restore, "SIMULATOR-RESTORE-EXTERNAL-DRIFT")
        await settle(case.engine)
        assert store.command(restore.id)["status"] == "FAILED"
        assert store.command(restore.id)["error"] == "trial_baseline_changed"
        with pytest.raises(SafetyError, match="trial_phase_consumed"):
            await preview(case, grant, RESTORE)
    assert case.sim.sent == 1 and case.sim.value == 12
    assert not store.get("control_trial_device", device.id)["closed"]


async def test_internal_caller_guard_is_rechecked_during_execution(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    active = True

    def caller_guard():
        if not active:
            raise SafetyError("SIMULATOR_CALLER_REVOKED")

    grant = await case.engine.issue_trial(operator, device.id, case.definition.id,
        baseline=10, target=11, revalidate=caller_guard)
    plan = await case.engine.preview_trial(operator, grant.id, purpose=FORWARD, revalidate=caller_guard)
    case.sim.block_at = case.sim.reads + 1
    await case.engine.confirm_trial(operator, plan.id, plan.digest, "SIMULATOR-CALLER-GUARD",
        trial_id=grant.id, execution_guard=caller_guard)
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    active = False
    case.sim.release.set()
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "FAILED"
    assert store.command(plan.id)["error"] == "SIMULATOR_CALLER_REVOKED" and case.sim.sent == 0


async def test_grant_expiry_during_post_send_read_cannot_claim_application(
        store, device, operator, capability, monkeypatch):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.block_at = case.sim.reads + 2
    await confirm(case, grant, plan)
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    with monkeypatch.context() as scoped:
        scoped.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
        case.sim.release.set()
        await settle(case.engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert store.command(plan.id)["error"] == "trial_expired" and case.sim.sent == 1
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)


async def test_per_device_lock_serializes_concurrent_grant_issuance(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    results = await asyncio.gather(issue(case), issue(case), return_exceptions=True)
    assert len([r for r in results if isinstance(r, SafetyError)]) == 1
    error = next(r for r in results if isinstance(r, SafetyError))
    assert str(error) == "device_has_open_trial"
    assert case.sim.reads == 1 and case.sim.sent == 0 and len(store.list("control_trial")) == 1


async def test_generic_completion_cannot_relabel_an_uncertain_trial_as_applied(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability, step=0.1)
    grant = await issue(case, target=10.1)
    case.sim.bad = "mismatch"
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "TIMEOUT" and case.sim.value == 10
    # Legacy reconciliation uses the engine's transition hook. Its normal
    # numeric tolerance must not provide a shortcut around the trial verifier.
    with pytest.raises(SafetyError, match="trial_internal_verification_required"):
        case.engine.transition(plan, CommandStatus.VERIFIED, readback={"maxChargeCurrent": 10.1})
    assert store.command(plan.id)["status"] == "TIMEOUT"
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)


async def test_issuance_audits_only_the_durable_baseline_observation_summary(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    events = [row["body"] for row in store.audit_rows("control")
        if row["body"].get("event") == "commissioning_trial_issued"]
    assert len(events) == 1
    event = events[0]
    assert event["trial_id"] == grant.id and event["definition_digest"] == case.definition.digest
    assert set(event["observation"]) == {"kind", "observed_at", "contract_id"}
    assert event["observation"]["kind"] == "ACQUIRED_TRANSACTION"
    assert event["observation"]["contract_id"] == case.contract.acquisition_policy.contract_id
    assert datetime.fromisoformat(event["observation"]["observed_at"]) <= datetime.fromisoformat(event["timestamp"])
    assert "SIMULATOR-TRANSACTION" not in json.dumps(events)
    assert not any(key in json.dumps(events) for key in ("request_digest", "response_digest", "started_ns", "completed_ns"))
    record = store.get("control_trial", grant.id)
    assert record["grant"]["id"] == grant.id
    assert set(record) == {"grant", "forward", "restore", "forward_dispatched", "restore_dispatched", "revoked", "closed"}
    assert set(record["grant"]) == {"id", "site_id", "device_id", "operator", "operator_revision",
        "binding_digest", "contract_id", "definition_digest", "integration", "revisions", "baseline",
        "target", "forward_calls", "restore_calls", "expires_at"}
    assert store.verify_audit() and case.sim.sent == 0


@pytest.mark.parametrize("mutation", ["plan_purpose", "plan_trial", "command_device", "command_operator", "grant_id"])
async def test_durable_plan_command_and_generated_grant_id_must_agree_before_dispatch(
        store, device, operator, capability, mutation):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    async with case.engine.locks[device.id]:
        await confirm(case, grant, plan)
        if mutation in {"plan_purpose", "plan_trial"}:
            changes = {"purpose": RESTORE} if mutation == "plan_purpose" else {"trial_id": "SIMULATOR-OTHER-GRANT"}
            changed = plan.model_copy(update=changes)
            changed.digest = fingerprint(changed)
            store.db.execute("UPDATE plans SET body=? WHERE id=?", (changed.model_dump_json(), plan.id))
        elif mutation == "command_device":
            store.db.execute("UPDATE commands SET device_id=? WHERE id=?", ("SIMULATOR-OTHER-DEVICE", plan.id))
        elif mutation == "command_operator":
            store.db.execute("UPDATE commands SET operator_id=? WHERE id=?", ("SIMULATOR-OTHER-OPERATOR", plan.id))
        else:
            record = store.get("control_trial", grant.id)
            record["grant"]["id"] = "SIMULATOR-OTHER-GRANT"
            store.put("control_trial", grant.id, record)
    await settle(case.engine)
    assert case.sim.sent == 0 and store.command(plan.id)["status"] == "FAILED"
    assert store.command(plan.id)["error"] == (
        "trial_authority_unavailable" if mutation == "grant_id" else "trial_plan_context_changed")
    assert store.get("control_trial", grant.id)["forward_dispatched"] is False


async def test_successful_trial_completion_token_cannot_be_reused(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    plan = await execute(case, grant)
    assert store.command(plan.id)["status"] == "VERIFIED"
    with pytest.raises(SafetyError, match="trial_internal_verification_required"):
        case.engine.transition(plan, CommandStatus.VERIFIED, readback={"maxChargeCurrent": 11})
    assert case.trials._verifications == {} and case.sim.sent == 1


@pytest.mark.parametrize("failure", ["baseline_drift", "not_started"])
async def test_failed_forward_keeps_reservation_even_with_proven_no_wire_dispatch(
        store, device, operator, capability, failure):
    case = trial_engine(store, device, operator, capability)
    unchanged_capability = case.unknown.model_dump(mode="json")
    grant = await issue(case)
    plan = await preview(case, grant)
    if failure == "baseline_drift":
        case.sim.mode = "SIMULATOR_EXTERNAL_CHANGE"
    else:
        case.sim.bad = failure
    await confirm(case, grant, plan)
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "FAILED"
    assert case.sim.sent == 0 and store.get("command_protocol_receipts", plan.id) is None
    record = store.get("control_trial", grant.id)
    assert record["forward"] == plan.id and record["closed"] is False
    assert record["forward_dispatched"] is (failure == "not_started")
    case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    with pytest.raises(SafetyError, match="device_has_open_trial"):
        await issue(case)
    with pytest.raises(SafetyError, match="device_has_open_trial"):
        case.engine.assert_clear(device.id)
    assert case.unknown.model_dump(mode="json") == unchanged_capability
    assert not any(row["body"].get("event") == "commissioning_trial_restored" for row in store.audit_rows("control"))


@pytest.mark.parametrize("forward_verified", [False, True])
async def test_expiry_does_not_close_reservation_or_renew_restoration_authority(
        store, device, operator, capability, monkeypatch, forward_verified):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    if forward_verified:
        await execute(case, grant)
    with monkeypatch.context() as scoped:
        scoped.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
        with pytest.raises(SafetyError, match="trial_expired"):
            await preview(case, grant, RESTORE if forward_verified else FORWARD)
        with pytest.raises(SafetyError, match="device_has_open_trial"):
            await issue(case)
        assert store.get("control_trial", grant.id)["closed"] is False
        assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert case.sim.sent == (1 if forward_verified else 0)
    assert not case.unknown.hardware_verified and case.unknown.acceptance_id is None


async def test_complete_restored_trial_never_promotes_normal_hardware_acceptance(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    unchanged_capability = case.unknown.model_dump(mode="json")
    grant = await issue(case)
    forward = await execute(case, grant)
    restore = await execute(case, grant, RESTORE)
    assert all(store.command(plan.id)["status"] == "VERIFIED" for plan in (forward, restore))
    assert all(plan.capability.state == "UNKNOWN" and not plan.capability.hardware_verified
        and plan.capability.acceptance_id is None for plan in (forward, restore))
    assert case.unknown.model_dump(mode="json") == unchanged_capability
    with pytest.raises(SafetyError, match="capability_or_parameter_unverified"):
        await case.engine.preview(operator, device.id, capability.intent, {"value": 11})
    assert case.sim.value == 10 and case.sim.sent == 2


def authenticated_trial_case(store, device, capability):
    """Use real isolated account/session helpers; never forge revision metadata."""
    create_user(store, "SIMULATOR-session-installer", "SIMULATOR-isolated-session-password", Role.INSTALLER,
        [device.site_id], ["battery_settings"])
    token, _ = new_session(store, "SIMULATOR-session-installer")
    who, _ = session_user(store, token)
    case = trial_engine(store, device, who, capability)
    case.engine.principal = lambda id: principal(store, id)
    case.token = token
    case.guard = lambda: require_session_principal(store, token, who)
    return case


async def test_real_session_principal_can_issue_and_execute_trial(store, device, capability):
    case = authenticated_trial_case(store, device, capability)
    account = principal(store, case.user.id)
    assert case.user._session_revision > 0 and account._session_revision == 0
    assert case.user != account  # Session metadata must not be mistaken for changed account authority.
    grant = await case.engine.issue_trial(case.user, device.id, case.definition.id,
        baseline=10, target=11, revalidate=case.guard)
    for purpose in (FORWARD, RESTORE):
        plan = await case.engine.preview_trial(case.user, grant.id, purpose=purpose, revalidate=case.guard)
        await case.engine.confirm_trial(case.user, plan.id, plan.digest, "SIMULATOR-SESSION-" + purpose.value,
            trial_id=grant.id, execution_guard=case.guard)
        await settle(case.engine)
        assert store.command(plan.id)["status"] == "VERIFIED"
    assert case.sim.sent == 2 and case.sim.value == 10


async def test_invalid_session_guard_rejects_before_claiming_trial_phase(store, device, capability):
    case = authenticated_trial_case(store, device, capability)
    # This account-only caller lets the independent pre-claim regression reach
    # confirm even before the session/account equality bug is fixed.
    case.user = principal(store, case.user.id)
    grant = await case.engine.issue_trial(case.user, device.id, case.definition.id,
        baseline=10, target=11, revalidate=case.guard)
    plan = await case.engine.preview_trial(case.user, grant.id, purpose=FORWARD, revalidate=case.guard)
    store.db.execute("DELETE FROM sessions WHERE token_hash=?", (hashlib.sha256(case.token.encode()).hexdigest(),))
    try:
        with pytest.raises(SafetyError, match="session_authority_changed"):
            await case.engine.confirm_trial(case.user, plan.id, plan.digest, "SIMULATOR-REVOKED-SESSION",
                trial_id=grant.id, execution_guard=case.guard)
    finally:
        await settle(case.engine)
    record = store.get("control_trial", grant.id)
    assert record["forward"] is None and record["forward_dispatched"] is False
    assert store.command(plan.id) is None and case.sim.sent == 0 and not case.engine.tasks
    replacement_token, _ = new_session(store, case.user.id)
    renewed_user, _ = session_user(store, replacement_token)
    await case.engine.confirm_trial(renewed_user, plan.id, plan.digest, "SIMULATOR-REVOKED-SESSION",
        trial_id=grant.id, execution_guard=lambda: require_session_principal(store, replacement_token, renewed_user))
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "VERIFIED" and case.sim.sent == 1


@pytest.mark.parametrize("mutation", ["role", "permissions", "site", "control_scope"])
async def test_real_session_authority_changes_during_issuance_still_fail_closed(store, device, capability, mutation):
    from solar_fleet.site_sharing import SHARE

    case = authenticated_trial_case(store, device, capability)
    if mutation == "control_scope":
        store.put("site", device.site_id, {"id": device.site_id, "name": "SIMULATOR-ONLY"})
        store.db.execute("UPDATE users SET sites='[]' WHERE id=?", (case.user.id,))
        share = {"id": "SIMULATOR-CONTROL-GRANT", "site_id": device.site_id,
            "recipient_type": "user", "recipient_id": case.user.id, "permission": "CONTROL",
            "expires_at": None, "revoked_at": None}
        store.put(SHARE, share["id"], share)
        case.user, _ = session_user(store, case.token)
        assert case.user._control_site_ids == frozenset({device.site_id})
    snapshot = case.user.model_copy(deep=True)

    def session_guard():
        require_session_principal(store, case.token, snapshot)

    case.sim.block_at = case.sim.reads + 1
    pending = asyncio.create_task(case.engine.issue_trial(snapshot, device.id, case.definition.id,
        baseline=10, target=11, revalidate=session_guard))
    await asyncio.wait_for(case.sim.entered.wait(), 2)
    if mutation == "role":
        store.db.execute("UPDATE users SET role=? WHERE id=?", (Role.VIEWER, snapshot.id))
    elif mutation == "permissions":
        store.db.execute("UPDATE users SET permissions='[]' WHERE id=?", (snapshot.id,))
    elif mutation == "site":
        store.db.execute("UPDATE users SET sites='[]' WHERE id=?", (snapshot.id,))
    else:
        store.put(SHARE, share["id"], {**share, "permission": "VIEW"})
        current = principal(store, snapshot.id)
        assert current.site_ids == snapshot.site_ids
        assert current._control_site_ids == frozenset() and not current.can_control(device.site_id)
    case.sim.release.set()
    with pytest.raises(SafetyError, match="session_authority_changed"):
        await pending
    assert not store.list("control_trial") and not store.commands() and case.sim.sent == 0


@pytest.mark.parametrize(("baseline", "target"), [(10.2, 10.3), (10.3, 10.2)])
async def test_exact_reviewed_decimal_step_is_valid_in_both_directions(store, device, operator, capability, baseline, target):
    case = trial_engine(store, device, operator, capability, step=0.1)
    case.sim.value = baseline
    grant = await issue(case, baseline=baseline, target=target)
    forward = await execute(case, grant)
    restore = await execute(case, grant, RESTORE)
    assert all(store.command(plan.id)["status"] == "VERIFIED" for plan in (forward, restore))
    assert case.sim.sent == 2 and case.sim.value == baseline


@pytest.mark.parametrize(("baseline", "target"), [
    (10.2, math.nextafter(10.3, math.inf)), (10.3, math.nextafter(10.2, -math.inf)),
    (0, math.nextafter(0.1, math.inf)), (0.1, math.nextafter(0, -math.inf)),
])
async def test_decimal_step_bound_has_no_epsilon_allowing_larger_delta(store, device, operator, capability, baseline, target):
    case = trial_engine(store, device, operator, capability, step=0.1)
    case.sim.value = baseline
    with pytest.raises(SafetyError, match="trial_delta_invalid"):
        await issue(case, baseline=baseline, target=target)
    assert not store.list("control_trial") and not store.commands() and case.sim.sent == 0


class FleetTrialSimulator(TrialSimulator):
    """One reusable fixture producer for arbitrary explicitly supplied devices."""

    def __init__(self, devices):
        super().__init__()
        self.values = {device.vendor_id: 10 for device in devices}
        self.saved_devices = {}
        self.policy_changes = {}
        self.borrow_policy = None
        self.borrow_proof = None
        self.borrow_after_send = False
        self.sent_serials = []

    def configuration_acquisition_policy(self, device):
        policy = self.borrow_policy or super().configuration_acquisition_policy(device)
        return replace(policy, **self.policy_changes)

    async def configuration(self, device, *, dynamic_read=False):
        if self.borrow_proof is not None and (not self.borrow_after_send or self.sent):
            return self.saved_devices[self.borrow_proof]
        self.value = self.values[device.vendor_id]
        config = await super().configuration(device, dynamic_read=dynamic_read)
        self.saved_devices[device.id] = config
        return config

    async def send(self, call, *, before_send):
        receipt = await super().send(call, before_send=before_send)
        serial = call.body["sn"]
        self.values[serial] = self.value
        self.sent_serials.append(serial)
        return receipt


def fleet_trial_case(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    second = device.model_copy(deep=True, update={"id": "SIMULATOR-FLEET-SECOND", "vendor_id": "SIMULATOR-SERIAL-SECOND"})
    devices = {current.id: current for current in (device, second)}
    sim = FleetTrialSimulator(devices.values())
    contract = replace(case.contract, adapter=sim, acquisition_policy=sim.configuration_acquisition_policy(device))
    trials = ControlTrials(store, (contract,))
    case.engine.device = lambda id: devices[id]
    case.engine.adapter = lambda d: sim
    case.engine.trial_service = trials
    case.sim, case.trials, case.contract = sim, trials, contract
    case.devices = tuple(devices.values())
    return case


async def test_one_reviewed_policy_shape_serves_two_devices_with_independent_trial_budgets(
        store, device, operator, capability):
    case = fleet_trial_case(store, device, operator, capability)
    grants = [await case.engine.issue_trial(operator, current.id, case.definition.id, baseline=10, target=11)
        for current in case.devices]
    assert len(case.trials._contracts) == 1
    assert len({grant.id for grant in grants}) == 2
    forward_plans = []
    for current, grant in zip(case.devices, grants):
        plan = await execute(case, grant, key="SIMULATOR-FLEET-" + grant.id + "-FORWARD")
        forward_plans.append(plan)
        assert plan.device_id == current.id and plan.calls[0].body["sn"] == current.vendor_id
        assert plan.binding_digest == configuration_binding_digest(current)
        assert store.command(plan.id)["status"] == "VERIFIED"
    assert case.sim.values == {current.vendor_id: 11 for current in case.devices}
    for index, (current, grant) in enumerate(zip(case.devices, grants)):
        plan = await execute(case, grant, RESTORE, key="SIMULATOR-FLEET-" + grant.id + "-RESTORE")
        assert store.command(plan.id)["status"] == "VERIFIED"
        assert store.get("control_trial", grant.id)["closed"] is True
        assert case.sim.values[current.vendor_id] == 10
        if index == 0:
            assert not store.get("control_trial", grants[1].id)["closed"]
            assert case.sim.values[case.devices[1].vendor_id] == 11
    assert case.sim.sent == 4
    assert case.sim.sent_serials == [current.vendor_id for current in case.devices] * 2
    assert all(store.get("control_trial", grant.id)["grant"]["definition_digest"] == case.definition.digest
        for grant in grants)
    assert all(plan.capability.state == "UNKNOWN" and not plan.capability.hardware_verified for plan in forward_plans)
    assert store.verify_audit()


@pytest.mark.parametrize("stage", ["issue", "confirm"])
@pytest.mark.parametrize("mutation", ["fields", "contract", "semantics", "device_id", "binding"])
async def test_reusable_reviewed_policy_rejects_changed_shape_or_wrong_selected_binding(
        store, device, operator, capability, mutation, stage):
    case = fleet_trial_case(store, device, operator, capability)
    if stage == "confirm":
        grant = await case.engine.issue_trial(operator, case.devices[1].id, case.definition.id, baseline=10, target=11)
        plan = await preview(case, grant)
    reads = case.sim.reads
    changes = {"fields": {"field_addresses": (("maxChargeCurrent", "SIMULATOR-UNREVIEWED"), ("mode", "sim:mode"))},
        "contract": {"contract_id": "SIMULATOR_UNREVIEWED_CONTRACT"}, "semantics": {"semantics": "CACHED_VALUE"},
        "device_id": {"device_id": device.id}, "binding": {"binding_digest": configuration_binding_digest(device)}}
    case.sim.policy_changes = changes[mutation]
    with pytest.raises(SafetyError, match="trial_reviewed_context_changed"):
        if stage == "issue":
            await case.engine.issue_trial(operator, case.devices[1].id, case.definition.id, baseline=10, target=11)
        else:
            await confirm(case, grant, plan)
    assert case.sim.reads == reads and case.sim.sent == 0 and not store.commands()


@pytest.mark.parametrize("borrow", ["policy", "proof"])
async def test_second_device_cannot_borrow_first_device_policy_or_acquisition_proof(
        store, device, operator, capability, borrow):
    case = fleet_trial_case(store, device, operator, capability)
    first = await issue(case)
    if borrow == "policy":
        case.sim.borrow_policy = case.contract.acquisition_policy
    else:
        case.sim.borrow_proof = device.id
    with pytest.raises(SafetyError, match="trial_reviewed_context_changed" if borrow == "policy"
            else "configuration_acquisition_unverified"):
        await case.engine.issue_trial(operator, case.devices[1].id, case.definition.id, baseline=10, target=11)
    assert len(store.list("control_trial")) == 1 and store.get("control_trial", first.id)["forward"] is None
    assert case.sim.sent == 0


async def test_cross_device_borrowed_readback_keeps_only_genuine_second_device_receipt(
        store, device, operator, capability):
    case = fleet_trial_case(store, device, operator, capability)
    first = await issue(case)
    second = await case.engine.issue_trial(operator, case.devices[1].id, case.definition.id, baseline=10, target=11)
    plan = await preview(case, second)
    case.sim.borrow_proof = device.id
    case.sim.borrow_after_send = True
    await confirm(case, second, plan)
    await settle(case.engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert store.command(plan.id)["error"] == "configuration_acquisition_unverified"
    assert case.sim.sent_serials == [case.devices[1].vendor_id]
    assert len(store.get("command_protocol_receipts", plan.id)["receipts"]) == 1
    assert store.command(plan.id)["readback"] is None
    assert store.get("control_trial", first.id)["forward"] is None
    assert not store.get("control_trial", second.id)["closed"]


def recovery_administrator(store, device, *, role=Role.ADMIN, sites=None):
    """A persisted isolated account; never grant authority from a supplied DTO."""
    create_user(store, "SIMULATOR-recovery-admin", "SIMULATOR-recovery-password", role,
        [device.site_id] if sites is None else sites)
    store.put("device", device.id, device.model_dump(mode="json"))
    return principal(store, "SIMULATOR-recovery-admin")


def cancel_unclaimed(service, grant, administrator, device, **kwargs):
    return service.cancel_unclaimed(grant.id, administrator, device_id=device.id, site_id=device.site_id,
        reason=kwargs.pop("reason", "SIMULATOR manual review of unused trial"),
        evidence_ids=kwargs.pop("evidence_ids", ("SIMULATOR-review-001",)), **kwargs)


def recovery_events(store):
    return [row["body"] for row in store.audit_rows("control")
        if row["body"].get("event") == "commissioning_trial_recovery"]


@pytest.mark.parametrize("expiry", ["live", "wall", "monotonic"])
async def test_manual_unclaimed_cancellation_requires_no_write_or_current_contract(
        store, device, operator, capability, monkeypatch, expiry):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    before = store.get("control_trial", grant.id)
    reads = case.sim.reads
    case.engine.writes_enabled = False
    if expiry == "wall":
        monkeypatch.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
    elif expiry == "monotonic":
        live = case.trials._live[grant.id]
        case.trials._live[grant.id] = replace(live, deadline=time.monotonic() - 1)
    # Empty trusted composition can cancel; it cannot recreate send authority.
    service = case.trials if expiry == "monotonic" else ControlTrials(store, ())
    result = cancel_unclaimed(service, grant, administrator, device)
    assert result == TrialRecovery(grant.id, "CANCELLED_UNCLAIMED", "unclaimed_cancelled")
    after = store.get("control_trial", grant.id)
    assert after == before | {"revoked": True, "closed": True}
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": True}
    case.engine.writes_enabled = True
    with pytest.raises(SafetyError, match="trial_revoked"):
        await confirm(case, grant, plan)
    assert store.command(plan.id) is None and case.sim.sent == 0 and case.sim.reads == reads
    assert not case.engine.tasks and not case.unknown.hardware_verified and case.unknown.acceptance_id is None
    event, = recovery_events(store)
    assert event["outcome"] == result.outcome and event["decision_reason"] == result.reason
    assert event["trial_id"] == grant.id and event["device_id"] == device.id
    assert event["site_id"] == device.site_id and event["operator"] == administrator.id
    assert event["operator_revision"] == administrator._authority_revision
    assert event["evidence_ids"] == ["SIMULATOR-review-001"] and len(event["state_digest"]) == 64
    assert not set(event) & {"baseline", "target", "forward_calls", "restore_calls", "grant"}
    assert store.verify_audit()
    from solar_fleet.commissioning_evidence import trial_evidence

    proof = trial_evidence(store, grant.id, device_id=device.id, site_id=device.site_id)
    assert proof["restoration_proven"] is False


async def test_unclaimed_cancellation_survives_actual_database_close_and_restart(
        tmp_path, device, operator, capability):
    path = tmp_path / "SIMULATOR-recovery.db"
    with_store = Store(path)
    try:
        case = trial_engine(with_store, device, operator, capability)
        administrator = recovery_administrator(with_store, device)
        grant = await issue(case)
        plan = await preview(case, grant)
    finally:
        with_store.close()
    restored = Store(path)
    try:
        service = ControlTrials(restored, ())
        result = cancel_unclaimed(service, grant, administrator, device)
        assert result.outcome == "CANCELLED_UNCLAIMED"
        assert not service._live and not service._contracts
        assert restored.get("control_trial", grant.id)["revoked"] is True
        assert restored.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": True}
        assert restored.command(plan.id) is None and restored.verify_audit()
        assert case.sim.sent == 0
        with pytest.raises(SafetyError, match="trial_authority_unavailable"):
            service.request(grant.id, FORWARD)
        replacement = trial_engine(restored, device, operator, capability)
        assert (await issue(replacement)).id != grant.id
        assert replacement.sim.sent == 0
    finally:
        restored.close()


async def test_repeated_cancellation_never_closes_another_trials_reservation(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    service = ControlTrials(store, ())
    for _ in range(2):
        assert cancel_unclaimed(service, grant, administrator, device).outcome == "CANCELLED_UNCLAIMED"
    replacement = await issue(case)
    before = store.get("control_trial", replacement.id)
    result = cancel_unclaimed(service, grant, administrator, device)
    assert result == TrialRecovery(grant.id, "RECOVERY_REQUIRED", "trial_reservation_ownership_unavailable")
    assert store.get("control_trial", replacement.id) == before
    assert store.get("control_trial_device", device.id) == {"trial_id": replacement.id, "closed": False}
    assert len(recovery_events(store)) == 3 and store.verify_audit() and case.sim.sent == 0


@pytest.mark.parametrize("phase", ["baseline_drift", "not_started", "timeout", "forward_verified",
    "restore_failed", "restore_verified"])
@pytest.mark.parametrize("lost_authority", ["expiry", "restart"])
async def test_claimed_phases_always_require_recovery_without_restoration_or_release(
        store, device, operator, capability, monkeypatch, phase, lost_authority):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    if phase == "baseline_drift":
        case.sim.mode = "SIMULATOR-CHANGED"
    elif phase in {"not_started", "timeout"}:
        case.sim.bad = phase
    await confirm(case, grant, plan)
    await settle(case.engine)
    if phase.startswith("restore_"):
        if phase == "restore_failed":
            case.sim.bad = "timeout"
        await execute(case, grant, RESTORE)
    if lost_authority == "expiry":
        monkeypatch.setattr(control_trials, "utcnow", lambda: grant.expires_at + timedelta(seconds=1))
    service = case.trials if lost_authority == "expiry" else ControlTrials(store, ())
    before = store.get("control_trial", grant.id)
    reservation = store.get("control_trial_device", device.id)
    commands = store.commands()
    sent, reads = case.sim.sent, case.sim.reads
    result = cancel_unclaimed(service, grant, administrator, device)
    assert result == TrialRecovery(grant.id, "RECOVERY_REQUIRED", "trial_phase_claimed_or_dispatched")
    assert store.get("control_trial", grant.id) == before
    assert store.get("control_trial_device", device.id) == reservation
    assert store.commands() == commands and case.sim.sent == sent and case.sim.reads == reads
    assert not case.engine.tasks and store.verify_audit()
    assert not case.unknown.hardware_verified and case.unknown.acceptance_id is None
    if phase != "restore_verified":
        with pytest.raises(SafetyError, match="device_has_open_trial|device_has_unresolved_command"):
            case.engine.assert_clear(device.id)


@pytest.mark.parametrize("mutation", ["forward_claimed", "restore_claimed", "forward_dispatched",
    "restore_dispatched", "missing_flag", "non_boolean", "unknown_field"])
async def test_incomplete_or_claimed_trial_cannot_be_released_by_closed_database_flags(
        store, device, operator, capability, mutation):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    row = store.get("control_trial", grant.id)
    row["closed"] = row["revoked"] = True
    if mutation.endswith("_claimed"):
        row[mutation.removesuffix("_claimed")] = "SIMULATOR-CLAIMED-PHASE"
    elif mutation.endswith("_dispatched"):
        row[mutation] = True
    elif mutation == "missing_flag":
        del row["restore_dispatched"]
    elif mutation == "non_boolean":
        row["forward_dispatched"] = 0
    else:
        row["unreviewed_state"] = "SIMULATOR"
    store.put("control_trial", grant.id, row)
    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    assert result.outcome == "RECOVERY_REQUIRED"
    assert store.get("control_trial", grant.id) == row
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    # The legacy issuing-process revocation path must apply the same safeguard.
    case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert case.sim.sent == 0


@pytest.mark.parametrize("evidence", ["command", "audit_only"])
async def test_cleared_phase_pointers_cannot_hide_a_durable_claim(store, device, operator, capability, evidence):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    if evidence == "command":
        # Simulate a durable command with an absent entity pointer. A CREATED
        # command already consumes the phase; dispatch need not be proved.
        store.claim_command(plan, "SIMULATOR-PARTIAL-CLAIM")
    else:
        case.sim.bad = "not_started"
        await confirm(case, grant, plan)
        await settle(case.engine)
        store.db.execute("DELETE FROM commands WHERE id=?", (plan.id,))
    row = store.get("control_trial", grant.id)
    row.update(forward=None, restore=None, forward_dispatched=False, restore_dispatched=False,
        closed=True, revoked=True)
    store.put("control_trial", grant.id, row)
    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    assert result == TrialRecovery(grant.id, "RECOVERY_REQUIRED", "trial_durable_claim_evidence")
    case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert case.sim.sent == 0 and store.verify_audit()


@pytest.mark.parametrize("reservation", [None, {"trial_id": "SIMULATOR-OTHER", "closed": False},
    {"trial_id": "SIMULATOR-OTHER", "closed": True}, {}, {"closed": False}])
async def test_reservation_ownership_must_be_present_and_exact(
        store, device, operator, capability, reservation):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    before = store.get("control_trial", grant.id)
    if reservation is None:
        store.db.execute("DELETE FROM entities WHERE kind='control_trial_device' AND id=?", (device.id,))
    else:
        store.put("control_trial_device", device.id, reservation)
    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    assert result.reason == "trial_reservation_ownership_unavailable" and result.outcome == "RECOVERY_REQUIRED"
    assert store.get("control_trial", grant.id) == before
    assert store.get("control_trial_device", device.id) == reservation and case.sim.sent == 0


@pytest.mark.parametrize("role", [Role.VIEWER, Role.OPERATOR, Role.INSTALLER, Role.ENGINEER])
async def test_cancellation_is_administrative_and_grants_no_control_role(
        store, device, operator, capability, role):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    who = recovery_administrator(store, device, role=role)
    with pytest.raises(SafetyError, match="trial_recovery_administrator_required"):
        cancel_unclaimed(ControlTrials(store, ()), grant, who, device)
    assert not store.get("control_trial", grant.id)["closed"]
    assert not recovery_events(store) and case.sim.sent == 0


@pytest.mark.parametrize("mutation", ["disabled", "deleted", "role", "scope", "permission", "aba", "forged"])
async def test_stale_or_forged_administrative_snapshots_are_rejected(
        store, device, operator, capability, mutation):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    who = recovery_administrator(store, device)
    if mutation == "deleted":
        store.db.execute("DELETE FROM users WHERE id=?", (who.id,))
    elif mutation == "forged":
        who = Principal(id="SIMULATOR-UNREGISTERED", role=Role.ADMIN, site_ids=["*"])
    elif mutation == "disabled":
        store.db.execute("UPDATE users SET active=0 WHERE id=?", (who.id,))
    elif mutation == "role":
        store.db.execute("UPDATE users SET role=? WHERE id=?", (Role.VIEWER, who.id))
    elif mutation == "scope":
        store.db.execute("UPDATE users SET sites='[]' WHERE id=?", (who.id,))
    else:
        store.db.execute("UPDATE users SET permissions='[\"battery_settings\"]' WHERE id=?", (who.id,))
        if mutation == "aba":
            store.db.execute("UPDATE users SET permissions='[]' WHERE id=?", (who.id,))
    with pytest.raises(SafetyError, match="trial_recovery_authority_changed"):
        cancel_unclaimed(ControlTrials(store, ()), grant, who, device)
    assert not store.get("control_trial", grant.id)["closed"]
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert not recovery_events(store) and case.sim.sent == 0


@pytest.mark.parametrize("scope", ["different_site", "view_share"])
async def test_current_site_control_scope_is_required(store, device, operator, capability, scope):
    from solar_fleet.site_sharing import SHARE

    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    who = recovery_administrator(store, device, sites=["SIMULATOR-OTHER-SITE"])
    if scope == "view_share":
        store.put("site", device.site_id, {"id": device.site_id})
        store.put(SHARE, "SIMULATOR-view", {"id": "SIMULATOR-view", "site_id": device.site_id,
            "recipient_type": "user", "recipient_id": who.id, "permission": "VIEW",
            "expires_at": None, "revoked_at": None})
        who = principal(store, who.id)
        assert who.can_access(device.site_id) and not who.can_control(device.site_id)
    with pytest.raises(SafetyError, match="site_control_denied|site_access_denied"):
        cancel_unclaimed(ControlTrials(store, ()), grant, who, device)
    assert not store.get("control_trial", grant.id)["closed"] and not recovery_events(store)


@pytest.mark.parametrize("scope", ["device", "site", "grant_id", "missing_device", "device_moved"])
async def test_explicit_trial_and_current_device_scopes_are_checked(
        store, device, operator, capability, scope):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    who = recovery_administrator(store, device, sites=["*"])
    selected = device
    if scope in {"device", "site"}:
        selected = device.model_copy(update={"id" if scope == "device" else "site_id": "SIMULATOR-OTHER"})
    elif scope == "grant_id":
        row = store.get("control_trial", grant.id)
        row["grant"]["id"] = "SIMULATOR-OTHER"
        store.put("control_trial", grant.id, row)
    elif scope == "missing_device":
        store.db.execute("DELETE FROM entities WHERE kind='device' AND id=?", (device.id,))
    else:
        store.put("device", device.id, device.model_dump(mode="json") | {"site_id": "SIMULATOR-OTHER"})
    with pytest.raises(SafetyError, match="trial_recovery_scope_mismatch|trial_recovery_device_scope_changed"):
        cancel_unclaimed(ControlTrials(store, ()), grant, who, selected)
    assert not store.get("control_trial", grant.id)["closed"]
    assert not store.get("control_trial_device", device.id)["closed"] and not recovery_events(store)


@pytest.mark.parametrize("session", ["unguarded", "revoked", "valid"])
async def test_cancellation_revalidates_session_without_confusing_account_revisions(
        store, device, operator, capability, session):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    administrator = recovery_administrator(store, device)
    token, _ = new_session(store, administrator.id)
    who, _ = session_user(store, token)
    assert who != administrator and control_trials.same_account_authority(who, administrator)

    def guard():
        require_session_principal(store, token, who)

    if session == "revoked":
        store.db.execute("DELETE FROM sessions WHERE user_id=?", (who.id,))
    if session == "valid":
        assert cancel_unclaimed(ControlTrials(store, ()), grant, who, device, revalidate=guard).outcome == (
            "CANCELLED_UNCLAIMED")
    else:
        with pytest.raises(SafetyError, match="trial_recovery_session_guard_required|session_authority_changed"):
            cancel_unclaimed(ControlTrials(store, ()), grant, who, device,
                revalidate=guard if session == "revoked" else None)
        assert not store.get("control_trial_device", device.id)["closed"] and not recovery_events(store)
    assert case.sim.sent == 0


@pytest.mark.parametrize("review", [{"reason": ""}, {"reason": " "}, {"reason": "x" * 501},
    {"evidence_ids": ()}, {"evidence_ids": ("x",) * 9}, {"evidence_ids": ("x", "x")},
    {"evidence_ids": ("https://SIMULATOR.invalid/raw",)}, {"evidence_ids": ("raw\npayload",)},
    {"evidence_ids": (["not-a-reference"],)}])
async def test_manual_review_inputs_are_required_and_bounded(store, device, operator, capability, review):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    administrator = recovery_administrator(store, device)
    with pytest.raises(SafetyError, match="trial_recovery_review_required"):
        cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device, **review)
    assert not store.get("control_trial_device", device.id)["closed"]
    assert not recovery_events(store) and case.sim.sent == 0


async def test_cancellation_audit_is_redacted_and_atomic(store, device, operator, capability, monkeypatch):
    case = trial_engine(store, device, operator, capability)
    grant = await issue(case)
    administrator = recovery_administrator(store, device)
    before = store.get("control_trial", grant.id)
    original_audit = store.audit

    def failed_audit(category, body, site_id=None):
        original_audit(category, body, site_id)
        raise RuntimeError("SIMULATOR audit commit failure")

    with monkeypatch.context() as scoped:
        scoped.setattr(store, "audit", failed_audit)
        with pytest.raises(RuntimeError, match="SIMULATOR audit commit failure"):
            cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    assert store.get("control_trial", grant.id) == before
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert not recovery_events(store) and store.verify_audit()
    cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device,
        reason="SIMULATOR review password=SIMULATOR-secret-value")
    event, = recovery_events(store)
    assert "SIMULATOR-secret-value" not in json.dumps(event) and "[REDACTED]" in event["reason"]
    assert store.verify_audit() and case.sim.sent == 0


async def test_claim_at_administrative_guard_is_observed_before_cancellation(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)

    def claim_at_guard():
        store.claim_command(plan, "SIMULATOR-GUARD-CLAIM")
        case.trials.claim(plan)

    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device, revalidate=claim_at_guard)
    assert result.outcome == "RECOVERY_REQUIRED"
    assert store.get("control_trial", grant.id)["forward"] == plan.id
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": False}
    assert store.command(plan.id)["status"] == "CREATED" and case.sim.sent == 0


@pytest.mark.parametrize("history", ["commands", "audit"])
async def test_old_claim_evidence_is_not_hidden_by_recent_history_windows(
        store, device, operator, capability, history):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    if history == "commands":
        store.claim_command(plan, "SIMULATOR-OLD-CLAIM")
    else:
        store.audit("control", {"event": "command_status", "trial_id": grant.id,
            "command_id": plan.id, "status": "CREATED"}, device.site_id)
    with store.transaction():
        for i in range(501):
            if history == "commands":
                unrelated = plan.model_copy(update={"id": f"SIMULATOR-unrelated-{i}",
                    "trial_id": None, "purpose": CommandPurpose.CONTROL})
                store.save_plan(unrelated)
                store.claim_command(unrelated, f"SIMULATOR-UNRELATED-KEY-{i}")
            else:
                store.audit("control", {"event": "SIMULATOR-unrelated"}, device.site_id)
    if history == "commands":
        assert plan.id not in {row["id"] for row in store.commands()}
    else:
        assert not any(row["body"].get("event") == "command_status" for row in store.audit_rows("control"))
    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    assert result == TrialRecovery(grant.id, "RECOVERY_REQUIRED", "trial_durable_claim_evidence")
    assert not store.get("control_trial", grant.id)["closed"]
    assert not store.get("control_trial_device", device.id)["closed"] and case.sim.sent == 0


@pytest.mark.parametrize("mutation", ["authority", "reservation"])
async def test_cancellation_checks_guard_changes_in_its_own_transaction(
        store, device, operator, capability, mutation):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)

    def change_at_guard():
        if mutation == "authority":
            store.db.execute("UPDATE users SET active=0 WHERE id=?", (administrator.id,))
        else:
            store.put("control_trial_device", device.id, {"trial_id": "SIMULATOR-NEW-OWNER", "closed": False})

    if mutation == "authority":
        with pytest.raises(SafetyError, match="trial_recovery_authority_changed"):
            cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device, revalidate=change_at_guard)
        assert principal(store, administrator.id) is not None  # Guard mutation rolled back too.
    else:
        result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device, revalidate=change_at_guard)
        assert result.reason == "trial_reservation_ownership_unavailable"
        assert store.get("control_trial_device", device.id) == {"trial_id": "SIMULATOR-NEW-OWNER", "closed": False}
    assert not store.get("control_trial", grant.id)["closed"] and case.sim.sent == 0


@pytest.mark.parametrize("command_device", ["same", "other"])
async def test_an_unrelated_unknown_dispatch_on_the_same_device_blocks_cancellation(
        store, device, operator, capability, command_device):
    case = trial_engine(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    unrelated = plan.model_copy(update={"id": "SIMULATOR-unrelated-timeout", "trial_id": None,
        "purpose": CommandPurpose.CONTROL,
        "device_id": device.id if command_device == "same" else "SIMULATOR-OTHER-DEVICE"})
    store.save_plan(unrelated)
    store.claim_command(unrelated, "SIMULATOR-UNRELATED-TIMEOUT")
    store.update_command(unrelated.id, CommandStatus.TIMEOUT, error="SIMULATOR-outcome-unknown")
    command_before = store.command(unrelated.id)
    result = cancel_unclaimed(ControlTrials(store, ()), grant, administrator, device)
    if command_device == "same":
        assert result == TrialRecovery(grant.id, "RECOVERY_REQUIRED", "trial_device_command_unresolved")
        assert not store.get("control_trial", grant.id)["closed"]
        assert not store.get("control_trial_device", device.id)["closed"]
        case.trials.revoke(grant.id)
        assert not store.get("control_trial_device", device.id)["closed"]
    else:
        assert result.outcome == "CANCELLED_UNCLAIMED"
    assert store.command(unrelated.id) == command_before and case.sim.sent == 0
