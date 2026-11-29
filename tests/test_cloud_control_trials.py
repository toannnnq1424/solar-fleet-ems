"""Reviewed asynchronous trial contracts using synthetic producers only."""

import asyncio
import copy
import json
from dataclasses import FrozenInstanceError, replace
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from test_control import settle
from test_control_trials import (
    FORWARD,
    RESTORE,
    TrialSimulator,
    cancel_unclaimed,
    confirm,
    execute,
    issue,
    preview,
    recovery_administrator,
    trial_engine,
)

from solar_fleet.configuration_acquisition import configuration_binding_digest, readback_bound
from solar_fleet.control_receipts import (
    CloudOrderReceipt,
    SynchronousReceipt,
    call_digest,
    record_cloud_order_confirmation,
)
from solar_fleet.control_trials import CORRELATED_CLOUD_ORDER, ControlTrials, TrialRecovery
from solar_fleet.dispatch_attempt import declare_before_dispatch, mark_dispatch_started
from solar_fleet.domain import Ack, CommandStatus, OrderResult, SafetyError, utcnow
from solar_fleet.storage import Store

CONTRACT = "SIMULATOR_CORRELATED_CLOUD_V1"


class CloudTrialSimulator(TrialSimulator):
    """Synthetic native parser, including pending -> terminal propagation."""

    def __init__(self, device):
        super().__init__()
        self.device = device
        self.orders = {}
        self.polls = []
        self.receipt = None
        self.online = True
        self.pause_poll = False
        self.clock = None

    async def send(self, call, *, before_send):
        declare_before_dispatch()
        before_send()
        mark_dispatch_started()
        self.sent += 1
        reference = f"SIMULATOR-CLOUD-{self.sent}"
        self.orders[reference] = (call_digest(call), configuration_binding_digest(self.device), call.body["value"])
        if self.bad == "pre_poll":
            self.receipt = self.confirmation(reference)
        if self.bad == "sync_submission":
            return SynchronousReceipt(request_digest=call_digest(call), confirmed_at=utcnow(), online=True)
        return Ack(order_id=reference, online=self.online)

    def confirmation(self, reference):
        request, binding, _ = self.orders[reference]
        context = dict(contract_id=CONTRACT, order_id=reference, request_digest=request, binding_digest=binding)
        changes = {"contract": {"contract_id": "SIMULATOR_OTHER_CONTRACT"},
            "order": {"order_id": "SIMULATOR-UNRELATED-ORDER"}, "request": {"request_digest": "0" * 64},
            "binding": {"binding_digest": "0" * 64}}
        context.update(changes.get(self.bad, {}))
        if self.bad == "unproved":
            return CloudOrderReceipt(**context, bound=readback_bound())
        if self.clock:
            bound = readback_bound()
            changes = {
                "old_wall": {"at": bound.at - timedelta(seconds=1)},
                "future_wall": {"at": bound.at + timedelta(seconds=10)},
                "naive_wall": {"at": bound.at.replace(tzinfo=None)},
                "old_monotonic": {"monotonic_ns": 0},
                "future_monotonic": {"monotonic_ns": bound.monotonic_ns + 10_000_000_000},
                "boolean_monotonic": {"monotonic_ns": True},
                "epoch": {"epoch": object()},
            }
            with patch("solar_fleet.control_receipts.readback_bound", return_value=replace(bound, **changes[self.clock])):
                return record_cloud_order_confirmation(**context)
        return record_cloud_order_confirmation(**context)

    async def order(self, reference):
        self.polls.append(reference)
        if self.pause_poll:
            self.entered.set()
            await self.release.wait()
        if self.bad == "pending" or self.polls.count(reference) == 1:
            return OrderResult(state="PENDING", vendor_status="SIMULATOR")
        if self.bad in {"FAILED", "CANCELLED"}:
            return OrderResult(state=self.bad, vendor_status="SIMULATOR")
        if self.bad == "bare_success":
            return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")
        if self.bad == "bare_ack":
            return Ack(order_id=reference, online=True)
        if self.bad in {"pre_poll", "replay"}:
            return self.receipt
        if self.bad != "mismatch":
            self.value = self.orders[reference][2]
        if self.bad == "child_task":
            async def child():
                return self.confirmation(reference)
            self.receipt = await asyncio.create_task(child())
        else:
            self.receipt = self.confirmation(reference)
        if self.bad == "copy":
            return copy.copy(self.receipt)
        if self.bad == "deepcopy":
            return copy.deepcopy(self.receipt)
        if self.bad == "dict":
            return {"kind": "CLOUD_ORDER_CONFIRMED", "state": "SUCCEEDED", "order_id": reference}
        if self.bad == "unrelated":
            return SimpleNamespace(kind="CLOUD_ORDER_CONFIRMED", state="SUCCEEDED", order_id=reference)
        if self.bad == "state":
            object.__setattr__(self.receipt, "state", "FAILED")
        return self.receipt


def cloud_case(store, device, operator, capability):
    case = trial_engine(store, device, operator, capability)
    case.sim = CloudTrialSimulator(device)
    case.contract = replace(case.contract, adapter=case.sim,
        acquisition_policy=case.sim.configuration_acquisition_policy(device),
        delivery_mode=CORRELATED_CLOUD_ORDER, cloud_contract_id=CONTRACT)
    case.trials = ControlTrials(store, (case.contract,))
    case.engine.trial_service = case.trials
    case.engine.adapter = lambda _: case.sim
    return case


def assert_reserved(case, grant):
    assert case.store.get("control_trial_device", case.device.id) == {"trial_id": grant.id, "closed": False}
    assert case.store.get("control_trial", grant.id)["closed"] is False
    assert not case.trials._cloud_completions and not case.trials._verifications
    with pytest.raises(SafetyError, match="device_has_unresolved_command"):
        case.engine.assert_clear(case.device.id)


async def test_reviewed_cloud_forward_and_explicit_restoration_require_independent_acquisitions(
    store, device, operator, capability,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    assert store.command(forward.id)["status"] == "VERIFIED"
    assert case.sim.value == 11 and case.sim.sent == 1
    assert case.sim.reads == 4  # Grant, preview, pre-send and independent post-terminal read.
    assert not case.trials._cloud_completions and not case.trials._verifications
    assert store.get("control_trial_device", device.id)["closed"] is False
    receipt = case.sim.receipt
    with pytest.raises(FrozenInstanceError):
        receipt.order_id = "SIMULATOR-MUTATED"
    restore = await execute(case, grant, RESTORE)
    assert store.command(restore.id)["status"] == "VERIFIED"
    assert case.sim.value == 10 and case.sim.sent == 2 and case.sim.reads == 7
    assert case.sim.polls == ["SIMULATOR-CLOUD-1"] * 2 + ["SIMULATOR-CLOUD-2"] * 2
    assert store.get("control_trial_device", device.id)["closed"] is True
    assert store.get("control_trial", grant.id)["closed"] is True
    for plan, reference in [(forward, "SIMULATOR-CLOUD-1"), (restore, "SIMULATOR-CLOUD-2")]:
        assert json.loads(store.command(plan.id)["order_ids"]) == [reference]
        assert store.get("command_protocol_receipts", plan.id) is None
        assert plan.capability.state == "UNKNOWN" and not plan.capability.hardware_verified
        assert plan.capability.acceptance_id is None
    events = [r["body"] for r in store.audit_rows("control")]
    confirmations = [e for e in events if e.get("event") == "cloud_order_confirmed"]
    assert {e["command_id"]: e["request_digest"] for e in confirmations} == {
        p.id: call_digest(p.calls[0]) for p in (forward, restore)}
    assert all(e["contract_id"] == CONTRACT and e["binding_digest"] == forward.binding_digest for e in confirmations)
    assert all(e["delivery_mode"] == CORRELATED_CLOUD_ORDER and e["observed_at"] <= e["readback_after"] <= e["timestamp"]
               for e in confirmations)
    assert {e["command_id"]: e["plan_digest"] for e in confirmations} == {p.id: p.digest for p in (forward, restore)}
    assert sum(e.get("event") == "configuration_readback_verified" for e in events) == 2
    assert "_proof" not in json.dumps(events) and store.verify_audit()
    with pytest.raises(SafetyError, match="trial_internal_verification_required"):
        case.engine.transition(restore, CommandStatus.VERIFIED, readback={"maxChargeCurrent": 10})
    await confirm(case, grant, restore, "SIMULATOR-TRIAL-KEY-" + RESTORE.value)
    assert case.sim.sent == 2


@pytest.mark.parametrize("bad", ["contract", "order", "request", "binding", "unproved", "copy", "deepcopy",
    "dict", "unrelated", "state", "child_task", "pre_poll", "bare_success", "bare_ack", "sync_submission"])
async def test_unreviewed_or_uncorrelated_delivery_never_confirms_or_replays_a_phase(
    store, device, operator, capability, bad,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.bad = bad
    await confirm(case, grant, plan)
    await settle(case.engine)
    row = store.command(plan.id)
    assert row["status"] == "TIMEOUT" and row["readback"] is None
    assert case.sim.sent == 1 and case.sim.reads == 3
    assert_reserved(case, grant)
    with pytest.raises(SafetyError, match="trial_forward_not_verified"):
        await preview(case, grant, RESTORE)
    await confirm(case, grant, plan)
    await settle(case.engine)
    assert case.sim.sent == 1
    assert not any(r["body"].get("event") == "cloud_order_confirmed" for r in store.audit_rows("control"))
    assert store.verify_audit()


@pytest.mark.parametrize("clock", ["old_wall", "future_wall", "naive_wall", "old_monotonic",
    "future_monotonic", "boolean_monotonic", "epoch"])
async def test_terminal_receipt_requires_current_poll_clocks_and_process_epoch(
    store, device, operator, capability, clock,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    case.sim.clock = clock
    plan = await execute(case, grant)
    assert store.command(plan.id)["error"] == "cloud_order_receipt_invalid_outcome_unknown"
    assert case.sim.sent == 1 and case.sim.reads == 3
    assert_reserved(case, grant)


async def test_receipt_from_forward_cannot_confirm_restoration(store, device, operator, capability):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    assert store.command(forward.id)["status"] == "VERIFIED"
    case.sim.bad = "replay"
    restore = await execute(case, grant, RESTORE)
    assert store.command(restore.id)["status"] == "TIMEOUT"
    assert store.command(restore.id)["error"] == "cloud_order_receipt_invalid_outcome_unknown"
    assert case.sim.sent == 2
    assert_reserved(case, grant)


@pytest.mark.parametrize("problem", ["cached", "json_copy", "missing_proof", "clock_only", "partial", "mismatch"])
async def test_terminal_success_still_requires_fresh_complete_acquisition_and_exact_values(
    store, device, operator, capability, problem,
):
    case = cloud_case(store, device, operator, capability)
    # Keep the synthetic verification path independent of a short dispatch budget.
    case.engine.timeout_seconds = 2
    grant = await issue(case)
    if problem == "mismatch":
        case.sim.bad = "mismatch"
    else:
        case.sim.readback_bad = problem
    plan = await execute(case, grant)
    receipt = store.command(plan.id)
    assert receipt["status"] == "TIMEOUT", (receipt["error"], case.sim.sent, case.sim.polls)
    assert receipt["readback"] is None and case.sim.sent == 1
    assert any(r["body"].get("event") == "cloud_order_confirmed" for r in store.audit_rows("control"))
    assert_reserved(case, grant)


@pytest.mark.parametrize("state", ["pending", "FAILED", "CANCELLED"])
async def test_pending_and_unsuccessful_native_orders_keep_the_claimed_reservation(
    store, device, operator, capability, state,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    case.sim.bad = state
    # Terminal orders should reach their reported state even on a loaded runner.
    case.engine.timeout_seconds = 0.5 if state == "pending" else 2
    plan = await execute(case, grant)
    receipt = store.command(plan.id)
    assert receipt["status"] == "TIMEOUT", (receipt["error"], case.sim.sent, case.sim.polls)
    assert receipt["error"] == ("command_timeout_outcome_unknown" if state == "pending" else
                                "vendor_order_failed_reconcile_required")
    assert case.sim.sent == 1 and case.sim.reads == 3
    assert_reserved(case, grant)


async def test_reviewed_cloud_submission_cannot_infer_online_from_an_order_id(store, device, operator, capability):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    case.sim.online = False
    plan = await execute(case, grant)
    assert store.command(plan.id)["error"] == "vendor_accepted_while_device_offline"
    assert not case.sim.polls and case.sim.sent == 1
    assert_reserved(case, grant)


async def test_synchronous_default_does_not_promote_a_cloud_submission(store, device, operator, capability):
    case = cloud_case(store, device, operator, capability)
    case.contract = replace(case.contract, delivery_mode="SYNCHRONOUS", cloud_contract_id=None)
    case.trials = ControlTrials(store, (case.contract,))
    case.engine.trial_service = case.trials
    grant = await issue(case)
    plan = await execute(case, grant)
    assert store.command(plan.id)["error"] == "trial_protocol_receipt_required_outcome_unknown"
    assert case.sim.sent == 1 and not case.sim.polls
    assert_reserved(case, grant)


async def test_changed_safety_context_blocks_restoration_before_another_dispatch(store, device, operator, capability):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    assert store.command(forward.id)["status"] == "VERIFIED"
    case.sim.mode = "SIMULATOR_EXTERNAL_CHANGE"
    with pytest.raises(SafetyError, match="trial_baseline_changed"):
        await preview(case, grant, RESTORE)
    assert case.sim.sent == 1 and store.get("control_trial_device", device.id)["closed"] is False


@pytest.mark.parametrize("phase,event", [
    (FORWARD, "cloud_order_confirmed"),
    (FORWARD, "configuration_readback_verified"),
    (RESTORE, "cloud_order_confirmed"),
    (RESTORE, "configuration_readback_verified"),
    (RESTORE, "commissioning_trial_restored"),
])
async def test_audit_persistence_failure_cannot_confirm_or_close_a_cloud_trial(
    store, device, operator, capability, monkeypatch, phase, event,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    if phase == RESTORE:
        forward = await execute(case, grant)
        assert store.command(forward.id)["status"] == "VERIFIED"
    plan = await preview(case, grant, phase)
    audit = store.audit

    def fail_selected_audit(category, body, *args, **kwargs):
        if body.get("command_id") == plan.id and body.get("event") == event:
            raise RuntimeError("SIMULATOR_AUDIT_FAILURE")
        return audit(category, body, *args, **kwargs)

    monkeypatch.setattr(store, "audit", fail_selected_audit)
    key = "SIMULATOR-AUDIT-FAILURE-" + phase.value
    await confirm(case, grant, plan, key)
    await settle(case.engine)
    row = store.command(plan.id)
    assert row["status"] == "TIMEOUT" and row["error"] == "internal_control_error" and row["readback"] is None
    assert case.sim.sent == (1 if phase == FORWARD else 2)
    assert case.sim.value == (11 if phase == FORWARD else 10)  # Effect alone cannot confirm the trial.
    assert case.sim.receipt._proof.consumed is True
    assert_reserved(case, grant)
    phase_events = [r["body"] for r in store.audit_rows("control") if r["body"].get("command_id") == plan.id]
    assert not any(e.get("status") == "VERIFIED" or e.get("event") in {
        "configuration_readback_verified", "commissioning_trial_restored"} for e in phase_events)
    assert any(e.get("event") == "cloud_order_confirmed" for e in phase_events) == (event != "cloud_order_confirmed")
    await confirm(case, grant, plan, key)
    await settle(case.engine)
    assert case.sim.sent == (1 if phase == FORWARD else 2) and store.verify_audit()


@pytest.mark.parametrize("change", ["operator", "session", "writes", "binding", "order"])
async def test_authority_and_reviewed_producer_rechecked_after_a_cloud_poll_await(
    store, device, operator, capability, change,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.pause_poll = True
    allowed = True

    def guard():
        if not allowed:
            raise SafetyError("SIMULATOR_SESSION_REVOKED")

    await case.engine.confirm_trial(operator, plan.id, plan.digest, "SIMULATOR-CLOUD-GUARDED", trial_id=grant.id,
        execution_guard=guard)
    try:
        await asyncio.wait_for(case.sim.entered.wait(), 2)
        if change == "operator":
            case.engine.principal = lambda _: None
        elif change == "session":
            allowed = False
        elif change == "writes":
            case.engine.writes_enabled = False
        elif change == "binding":
            device.vendor_id = "SIMULATOR-REPLACEMENT"
        else:
            async def unreviewed(reference):
                return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")
            case.sim.order = unreviewed
    finally:
        case.sim.release.set()
        await settle(case.engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert case.sim.sent == 1 and case.sim.reads == 3
    assert_reserved(case, grant)


@pytest.mark.parametrize("producer", ["send", "order"])
async def test_send_and_order_pins_are_rechecked_after_configuration_acquisition(
    store, device, operator, capability, producer,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    plan = await preview(case, grant)
    case.sim.block_at = case.sim.reads + 1
    await confirm(case, grant, plan)
    try:
        await asyncio.wait_for(case.sim.entered.wait(), 2)

        async def replacement(*args, **kwargs):
            raise AssertionError("Unreviewed producer must never execute")

        setattr(case.sim, producer, replacement)
    finally:
        case.sim.release.set()
        await settle(case.engine)
    assert store.command(plan.id)["status"] == "FAILED"
    assert store.command(plan.id)["error"] == "trial_reviewed_context_changed"
    assert case.sim.sent == 0
    row = store.get("control_trial", grant.id)
    assert row["forward"] == plan.id and not row["forward_dispatched"] and not row["closed"]
    assert store.get("control_trial_device", device.id)["closed"] is False
    assert not case.trials._cloud_completions and not case.trials._verifications


@pytest.mark.parametrize("phase", [FORWARD, RESTORE])
async def test_cancellation_of_pending_forward_or_restoration_retains_unknown_outcome(
    store, device, operator, capability, phase,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    if phase == RESTORE:
        assert store.command((await execute(case, grant)).id)["status"] == "VERIFIED"
    case.sim.pause_poll = True
    plan = await preview(case, grant, phase)
    await confirm(case, grant, plan, "SIMULATOR-CLOUD-CANCEL-" + phase.value)
    try:
        await asyncio.wait_for(case.sim.entered.wait(), 2)
    finally:
        await case.engine.close()
    assert store.command(plan.id)["error"] == "controller_stopped_outcome_unknown"
    assert case.sim.sent == (1 if phase == FORWARD else 2)
    assert_reserved(case, grant)


@pytest.mark.parametrize("changes", [
    {"delivery_mode": "AUTOMATIC"},
    {"delivery_mode": "CORRELATED_CLOUD_ORDER_V1", "cloud_contract_id": None},
    {"delivery_mode": "CORRELATED_CLOUD_ORDER_V1", "cloud_contract_id": "invalid contract"},
    {"delivery_mode": "SYNCHRONOUS", "cloud_contract_id": CONTRACT},
])
def test_cloud_mode_requires_a_named_explicit_trusted_review(store, device, operator, capability, changes):
    case = cloud_case(store, device, operator, capability)
    with pytest.raises(ValueError, match="trial_reviewed_delivery_required"):
        ControlTrials(store, (replace(case.contract, **changes),))
    assert not store.list("control_trial") and case.sim.sent == 0


def test_cloud_mode_requires_an_asynchronous_order_producer(store, device, operator, capability):
    case = cloud_case(store, device, operator, capability)
    case.sim.order = lambda _: OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")
    with pytest.raises(ValueError, match="trial_reviewed_delivery_required"):
        ControlTrials(store, (case.contract,))
    assert case.sim.sent == 0 and not store.list("control_trial")


async def test_delivery_mode_or_contract_replacement_cannot_change_an_issued_grant(
    store, device, operator, capability,
):
    case = cloud_case(store, device, operator, capability)
    grant = await issue(case)
    reviewed = case.trials._contracts[case.definition.id]
    case.trials._contracts[case.definition.id] = replace(reviewed, cloud_contract_id="SIMULATOR-REPLACED")
    with pytest.raises(SafetyError, match="trial_binding_or_authority_changed"):
        await preview(case, grant)
    assert case.sim.sent == 0


@pytest.mark.parametrize("history", [0, 501])
@pytest.mark.parametrize("same_trial", [True, False])
async def test_audit_only_cloud_claim_blocks_recovery_and_revocation_for_its_exact_trial(
    store, device, operator, capability, history, same_trial,
):
    case = cloud_case(store, device, operator, capability)
    administrator = recovery_administrator(store, device)
    grant = await issue(case)
    plan = await preview(case, grant)
    # A residual event is claim evidence even when its proof details were lost.
    # It cannot establish delivery, but must prevent an "unused" cancellation.
    store.audit("control", {"event": "cloud_order_confirmed",
        "command_id": plan.id if same_trial else "SIMULATOR-OTHER-COMMAND",
        "trial_id": grant.id if same_trial else "SIMULATOR-OTHER-TRIAL"}, device.site_id)
    row = store.get("control_trial", grant.id)
    row.update(forward=None, restore=None, forward_dispatched=False, restore_dispatched=False,
        closed=True, revoked=True)
    store.put("control_trial", grant.id, row)
    with store.transaction():
        for _ in range(history):
            store.audit("control", {"event": "SIMULATOR-unrelated"}, device.site_id)
    if history:
        assert not any(r["body"].get("event") == "cloud_order_confirmed" for r in store.audit_rows("control"))
    assert not store.commands()  # No command/status/protocol event can mask this regression.
    reads = case.sim.reads
    restarted = ControlTrials(store, ())
    result = cancel_unclaimed(restarted, grant, administrator, device)
    expected = ("RECOVERY_REQUIRED", "trial_durable_claim_evidence") if same_trial else (
        "CANCELLED_UNCLAIMED", "unclaimed_cancelled")
    assert result == TrialRecovery(grant.id, *expected)
    assert store.get("control_trial", grant.id) == row
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": not same_trial}
    case.trials.revoke(grant.id)
    assert store.get("control_trial_device", device.id) == {"trial_id": grant.id, "closed": not same_trial}
    assert not restarted._live and not restarted._cloud_completions
    assert case.sim.sent == 0 and case.sim.reads == reads and store.verify_audit()


async def test_restart_cannot_restore_cloud_trial_authority_from_durable_audit(
    tmp_path, device, operator, capability,
):
    path = tmp_path / "SIMULATOR-cloud-trial.db"
    with_store = Store(path)
    try:
        case = cloud_case(with_store, device, operator, capability)
        grant = await issue(case)
        forward = await execute(case, grant)
        assert with_store.command(forward.id)["status"] == "VERIFIED"
        assert with_store.get("control_trial_device", device.id)["closed"] is False
    finally:
        with_store.close()
    reopened = Store(path)
    try:
        restarted = cloud_case(reopened, device, operator, capability)
        with pytest.raises(SafetyError, match="trial_authority_unavailable"):
            await preview(restarted, grant, RESTORE)
        assert restarted.sim.sent == 0 and not restarted.trials._live and not restarted.trials._cloud_completions
        assert reopened.get("control_trial_device", device.id)["closed"] is False
        assert reopened.command(forward.id)["status"] == "VERIFIED" and reopened.verify_audit()
    finally:
        reopened.close()
