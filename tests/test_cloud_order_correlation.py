"""Asynchronous order safety with isolated SIMULATOR contracts; no vendor I/O."""

import asyncio
import json
import time
import warnings
from dataclasses import replace
from types import SimpleNamespace

import pytest
from test_control import settle, setup
from test_control_trials import RESTORE, confirm, issue, preview, trial_engine

from solar_fleet.configuration_acquisition import configuration_binding_digest
from solar_fleet.control_receipts import call_digest, record_cloud_order_confirmation
from solar_fleet.control_trials import ControlTrials
from solar_fleet.dispatch_attempt import declare_before_dispatch, mark_dispatch_started
from solar_fleet.domain import Ack, Configuration, OrderResult, SafetyError, VendorCall, utcnow


async def queued(engine, operator, device, capability):
    plan = await engine.preview(operator, device.id, capability.intent, {"value": 20})
    await engine.confirm(operator, plan.id, plan.digest, "SIMULATOR-CLOUD-CORRELATION")
    return plan


async def quarantined_without_replay(engine, store, plan, operator, device, capability, sim):
    assert store.command(plan.id)["status"] == "TIMEOUT"
    with pytest.raises(SafetyError, match="device_has_unresolved_command"):
        await engine.preview(operator, device.id, capability.intent, {"value": 21})
    sent = sim.sent
    await engine.confirm(operator, plan.id, plan.digest, "SIMULATOR-CLOUD-CORRELATION")
    await settle(engine)
    assert sim.sent == sent
    assert store.verify_audit()


@pytest.mark.parametrize("calls", [1, 2])
@pytest.mark.parametrize("propagates", [False, True])
async def test_pending_order_observation_cannot_verify_until_new_readback(
    store, device, operator, capability, calls, propagates,
):
    engine, sim = setup(store, device, operator, capability)
    engine.compiler = lambda d, i, p: (
        [VendorCall(path="/simulator", body=p)] * calls, {"maxChargeCurrent": p["value"]},
    )
    polls, readbacks = [], []
    observed_while_pending = None

    async def order(order_id):
        nonlocal observed_while_pending
        polls.append(order_id)
        pending = polls.count(order_id) == 1
        if pending:
            observed_while_pending = utcnow()
        return OrderResult(state="PENDING" if pending else "SUCCEEDED", vendor_status="SIMULATOR")

    async def configuration(d):
        # This is a device-clock observation made after submission but before
        # terminal completion, even though its value matches the request.
        stamp = utcnow()
        if sim.sent:
            readbacks.append(sim.sent)
            if not propagates or len(readbacks) == 1:
                stamp = observed_while_pending
        return Configuration(values={"maxChargeCurrent": sim.value},
            device_timestamp=stamp, freshness_verified=True)

    sim.order, sim.configuration = order, configuration
    plan = await queued(engine, operator, device, capability)
    await settle(engine)
    row = store.command(plan.id)
    assert sim.sent == calls
    assert polls == [f"SIM-ORDER-{n}" for n in range(1, calls + 1) for _ in range(2)]
    if propagates:
        assert row["status"] == "VERIFIED"
        assert json.loads(row["readback"]) == {"maxChargeCurrent": 20}
        assert readbacks == [calls, calls]
    else:
        assert row["error"] == "device_readback_stale"
        assert row["readback"] is None
        await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)
    assert store.verify_audit()


async def test_adapter_mutation_cannot_switch_the_polled_order(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    send = sim.send
    shared_ack = None
    polls = []

    async def send_shared(call, *, before_send):
        nonlocal shared_ack
        shared_ack = await send(call, before_send=before_send)
        return shared_ack

    async def order(order_id):
        polls.append(order_id)
        if len(polls) == 1:
            shared_ack.order_id = "SIMULATOR-UNRELATED-ORDER"
            return OrderResult(state="PENDING", vendor_status="SIMULATOR")
        return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")

    sim.send, sim.order = send_shared, order
    plan = await queued(engine, operator, device, capability)
    await settle(engine)
    assert store.command(plan.id)["status"] == "VERIFIED"
    assert json.loads(store.command(plan.id)["order_ids"]) == ["SIM-ORDER-1"]
    assert polls == ["SIM-ORDER-1", "SIM-ORDER-1"]
    assert sim.sent == 1 and store.verify_audit()


async def test_legacy_command_cannot_automatically_promote_a_trial_cloud_receipt(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    send = sim.send
    request_digest = None

    async def remember_dispatch(call, *, before_send):
        nonlocal request_digest
        request_digest = call_digest(call)
        return await send(call, before_send=before_send)

    async def order(order_id):
        return record_cloud_order_confirmation(contract_id="SIMULATOR_UNREVIEWED_CLOUD",
            order_id=order_id, request_digest=request_digest, binding_digest=configuration_binding_digest(device))

    sim.send, sim.order = remember_dispatch, order
    plan = await queued(engine, operator, device, capability)
    await settle(engine)
    row = store.command(plan.id)
    assert row["error"] == "vendor_order_result_invalid_outcome_unknown" and row["readback"] is None
    assert sim.sent == 1
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


@pytest.mark.parametrize("ack", [
    Ack(order_id="", online=True),
    Ack(order_id=" \t", online=True),
    Ack(order_id=" SIM-ORDER-1", online=True),
    Ack(order_id="SIM-ORDER-1\n", online=True),
    Ack(order_id="x" * 257, online=True),
    Ack.model_construct(order_id=False, online=True),
    Ack.model_construct(order_id="SIM-ORDER-1", online="false"),
    Ack.model_construct(order_id={"native": "SIMULATOR-PRIVATE-REPLY"}, online=True),
    SimpleNamespace(order_id="SIM-ORDER-1", online=True),
    {"order_id": "SIM-ORDER-1", "online": True},
    None,
], ids=["empty", "blank", "padded", "control-character", "oversized", "boolean-id", "string-online",
        "native-object", "duck-reply", "json", "missing"])
async def test_malformed_ack_is_unknown_and_never_polled(
    store, device, operator, capability, ack,
):
    engine, sim = setup(store, device, operator, capability)
    send = sim.send
    polls = []

    async def invalid_ack(call, *, before_send):
        await send(call, before_send=before_send)
        return ack

    async def order(order_id):
        polls.append(order_id)
        return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")

    sim.send, sim.order = invalid_ack, order
    with warnings.catch_warnings(record=True) as diagnostics:
        warnings.simplefilter("always")
        plan = await queued(engine, operator, device, capability)
        await settle(engine)
    assert not diagnostics
    assert store.command(plan.id)["error"] == "vendor_ack_invalid_outcome_unknown"
    assert store.command(plan.id)["readback"] is None
    assert polls == [] and sim.sent == 1
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


@pytest.mark.parametrize("result", [
    SimpleNamespace(state="SUCCEEDED", vendor_status="SIMULATOR-PRIVATE-REPLY"),
    {"state": "SUCCEEDED", "vendor_status": "SIMULATOR-PRIVATE-REPLY"},
    OrderResult.model_construct(state="UNKNOWN", vendor_status="SIMULATOR-PRIVATE-REPLY"),
    OrderResult.model_construct(state="SUCCEEDED", vendor_status=True),
    OrderResult.model_construct(state="SUCCEEDED", vendor_status={"native": "SIMULATOR-PRIVATE-REPLY"}),
    OrderResult(state="SUCCEEDED", vendor_status=""),
    OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR\nPRIVATE-REPLY"),
    None,
], ids=["duck-success", "json", "invalid-state", "invalid-status", "native-object", "empty-status",
        "control-character", "missing"])
async def test_malformed_result_cannot_become_success_or_an_endless_pending_order(
    store, device, operator, capability, result,
):
    engine, sim = setup(store, device, operator, capability)
    polls = []

    async def order(order_id):
        polls.append(order_id)
        return result

    sim.order = order
    with warnings.catch_warnings(record=True) as diagnostics:
        warnings.simplefilter("always")
        plan = await queued(engine, operator, device, capability)
        await settle(engine)
    assert not diagnostics
    row = store.command(plan.id)
    assert row["error"] == "vendor_order_result_invalid_outcome_unknown"
    assert row["readback"] is None
    assert json.loads(row["order_ids"]) == ["SIM-ORDER-1"]
    assert polls == ["SIM-ORDER-1"] and sim.sent == 1
    assert "SIMULATOR-PRIVATE-REPLY" not in json.dumps(store.audit_rows("control"))
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


async def test_reused_order_reference_cannot_confirm_a_second_dispatch(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    engine.compiler = lambda d, i, p: (
        [VendorCall(path="/simulator", body=p)] * 2, {"maxChargeCurrent": p["value"]},
    )
    send = sim.send
    polls = []

    async def duplicate_ack(call, *, before_send):
        await send(call, before_send=before_send)
        return Ack(order_id="SIMULATOR-REUSED-ORDER", online=True)

    async def order(order_id):
        polls.append(order_id)
        return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")

    sim.send, sim.order = duplicate_ack, order
    plan = await queued(engine, operator, device, capability)
    await settle(engine)
    row = store.command(plan.id)
    assert row["error"] == "vendor_order_reference_reused_outcome_unknown"
    assert row["readback"] is None and sim.sent == 2
    assert json.loads(row["order_ids"]) == ["SIMULATOR-REUSED-ORDER"]
    assert polls == ["SIMULATOR-REUSED-ORDER"]
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


async def test_success_returned_after_operator_revocation_cannot_start_readback(
    store, device, operator, capability,
):
    engine, sim = setup(store, device, operator, capability)
    configuration = sim.configuration
    reads = []
    entered, release = asyncio.Event(), asyncio.Event()

    async def read(d):
        reads.append(sim.sent)
        return await configuration(d)

    async def order(order_id):
        entered.set()
        await release.wait()
        return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")

    sim.order, sim.configuration = order, read
    plan = await queued(engine, operator, device, capability)
    try:
        await asyncio.wait_for(entered.wait(), 2)
        engine.principal = lambda _: None
    finally:
        release.set()
        await settle(engine)
    row = store.command(plan.id)
    assert row["status"] == "TIMEOUT" and row["error"] == "operator_revoked"
    assert row["readback"] is None and sim.sent == 1
    assert reads == [0, 0]  # Preview and pre-send only.
    engine.principal = lambda _: operator
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


@pytest.mark.parametrize("calls", [1, 2])
async def test_cancelling_pending_cloud_order_keeps_all_dispatched_orders_quarantined(
    store, device, operator, capability, calls,
):
    engine, sim = setup(store, device, operator, capability)
    engine.compiler = lambda d, i, p: (
        [VendorCall(path="/simulator", body=p)] * calls, {"maxChargeCurrent": p["value"]},
    )
    entered = asyncio.Event()
    release = asyncio.Event()

    async def order(order_id):
        if sim.sent == calls:
            entered.set()
            await release.wait()
        return OrderResult(state="SUCCEEDED", vendor_status="SIMULATOR")

    sim.order = order
    plan = await queued(engine, operator, device, capability)
    try:
        await asyncio.wait_for(entered.wait(), 2)
    finally:
        await engine.close()
    row = store.command(plan.id)
    assert row["error"] == "controller_stopped_outcome_unknown"
    assert row["readback"] is None
    assert json.loads(row["order_ids"]) == [f"SIM-ORDER-{n}" for n in range(1, calls + 1)]
    assert sim.sent == calls
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


@pytest.mark.parametrize("state", ["FAILED", "CANCELLED"])
async def test_unsuccessful_terminal_order_does_not_release_an_earlier_write(
    store, device, operator, capability, state,
):
    engine, sim = setup(store, device, operator, capability)
    engine.compiler = lambda d, i, p: (
        [VendorCall(path="/simulator", body=p)] * 2, {"maxChargeCurrent": p["value"]},
    )

    async def order(order_id):
        return OrderResult(state="SUCCEEDED" if sim.sent == 1 else state, vendor_status="SIMULATOR")

    sim.order = order
    plan = await queued(engine, operator, device, capability)
    await settle(engine)
    row = store.command(plan.id)
    assert row["error"] == "vendor_order_failed_reconcile_required"
    assert row["readback"] is None and sim.sent == 2
    assert json.loads(row["order_ids"]) == ["SIM-ORDER-1", "SIM-ORDER-2"]
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)


def late_case(store, device, operator, capability, delivery):
    if delivery == 'legacy':
        engine, sim = setup(store, device, operator, capability)
        configuration = sim.configuration
        async def legacy_configuration(device, *, dynamic_read=False):
            assert dynamic_read is True
            return await configuration(device)
        sim.configuration = legacy_configuration
        return SimpleNamespace(engine=engine, sim=sim, trial=None, user=operator, device=device, store=store)
    if delivery == 'synchronous':
        case = trial_engine(store, device, operator, capability)
    else:
        from test_cloud_control_trials import cloud_case
        case = cloud_case(store, device, operator, capability)
    return SimpleNamespace(engine=case.engine, sim=case.sim, trial=case,
        user=operator, device=device, store=store)


async def queue_late(case, capability):
    if case.trial is None:
        return await queued(case.engine, case.user, case.device, capability)
    # Review the synthetic wrappers before issuance; changing a pinned callback
    # after issuance must continue to fail for the independent producer fence.
    trial = case.trial
    trial.trials = ControlTrials(case.store, (replace(trial.contract, adapter=case.sim),))
    case.engine.trial_service = trial.trials
    case.grant = await issue(trial)
    plan = await preview(trial, case.grant)
    await confirm(trial, case.grant, plan)
    return plan


async def assert_late_quarantined(case, plan):
    row = case.store.command(plan.id)
    assert row['status'] == 'TIMEOUT' and row['readback'] is None
    events = [r['body'] for r in case.store.audit_rows('control')]
    assert not any(e.get('status') == 'VERIFIED' or
                   e.get('event') == 'configuration_readback_verified' for e in events)
    sent = case.sim.sent
    if case.trial is not None:
        assert case.store.get('control_trial_device', case.device.id) == {
            'trial_id': case.grant.id, 'closed': False}
        assert not case.trial.trials._cloud_completions and not case.trial.trials._verifications
        with pytest.raises(SafetyError, match='trial_forward_not_verified'):
            await preview(case.trial, case.grant, RESTORE)
        await confirm(case.trial, case.grant, plan)
    else:
        with pytest.raises(SafetyError, match='device_has_unresolved_command'):
            case.engine.assert_clear(case.device.id)
        await case.engine.confirm(case.user, plan.id, plan.digest, 'SIMULATOR-CLOUD-CORRELATION')
    await settle(case.engine)
    assert case.sim.sent == sent and case.store.verify_audit()


async def stall_past_deadline(behavior):
    if behavior == 'blocked_loop':
        time.sleep(0.04)
    else:
        try:
            await asyncio.sleep(1)
        except asyncio.CancelledError:
            # Deliberately adversarial callback; the engine must retain its
            # independent deadline even if the callback also clears the counter.
            asyncio.current_task().uncancel()


@pytest.mark.parametrize('delivery', ['legacy', 'synchronous', 'correlated'])
@pytest.mark.parametrize('stage', ['send', 'readback'])
@pytest.mark.parametrize('behavior', ['suppressed_cancel', 'blocked_loop'])
async def test_callback_success_after_deadline_never_confirms_or_verifies(
    store, device, operator, capability, delivery, stage, behavior,
):
    case = late_case(store, device, operator, capability, delivery)
    case.engine.timeout_seconds = 0.02
    send, configuration = case.sim.send, case.sim.configuration
    if stage == 'send':
        async def delayed_send(call, *, before_send):
            result = await send(call, before_send=before_send)
            await stall_past_deadline(behavior)
            return result
        case.sim.send = delayed_send
    else:
        async def delayed_read(*args, **kwargs):
            if case.sim.sent:
                await stall_past_deadline(behavior)
            return await configuration(*args, **kwargs)
        case.sim.configuration = delayed_read
    plan = await queue_late(case, capability)
    await settle(case.engine)
    assert case.sim.sent == 1
    assert store.command(plan.id)['error'] == 'command_timeout_outcome_unknown'
    if stage == 'send':
        assert store.get('command_protocol_receipts', plan.id) is None
        assert not any(r['body'].get('event') == 'cloud_order_confirmed' for r in store.audit_rows('control'))
    await assert_late_quarantined(case, plan)


@pytest.mark.parametrize('delivery', ['legacy', 'correlated'])
@pytest.mark.parametrize('behavior', ['suppressed_cancel', 'blocked_loop'])
async def test_late_terminal_order_cannot_start_independent_readback(
    store, device, operator, capability, delivery, behavior,
):
    case = late_case(store, device, operator, capability, delivery)
    case.engine.timeout_seconds = 0.02
    reads = []
    configuration = case.sim.configuration
    async def observed_read(*args, **kwargs):
        reads.append(case.sim.sent)
        return await configuration(*args, **kwargs)
    async def order(reference):
        await stall_past_deadline(behavior)
        if delivery == 'correlated':
            case.sim.value = case.sim.orders[reference][2]
            return case.sim.confirmation(reference)
        return OrderResult(state='SUCCEEDED', vendor_status='SIMULATOR')
    case.sim.configuration, case.sim.order = observed_read, order
    plan = await queue_late(case, capability)
    await settle(case.engine)
    assert store.command(plan.id)['error'] == 'command_timeout_outcome_unknown'
    assert all(sent == 0 for sent in reads)
    assert not any(r['body'].get('event') == 'cloud_order_confirmed' for r in store.audit_rows('control'))
    await assert_late_quarantined(case, plan)


@pytest.mark.parametrize('delivery', ['legacy', 'synchronous', 'correlated'])
@pytest.mark.parametrize('stage', ['send', 'readback', 'pre_send'])
async def test_close_remains_a_stop_after_callbacks_swallow_and_clear_cancellation(
    store, device, operator, capability, delivery, stage,
):
    case = late_case(store, device, operator, capability, delivery)
    case.engine.timeout_seconds = 5
    entered, suppressed = asyncio.Event(), []
    send, configuration = case.sim.send, case.sim.configuration
    async def pause():
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            suppressed.append(True)
            asyncio.current_task().uncancel()
    if stage == 'send':
        async def delayed_send(call, *, before_send):
            result = await send(call, before_send=before_send)
            await pause()
            return result
        case.sim.send = delayed_send
    else:
        async def delayed_read(*args, **kwargs):
            is_execution_read = store.db.execute('SELECT 1 FROM commands LIMIT 1').fetchone() is not None
            should_pause = bool(case.sim.sent) if stage == 'readback' else is_execution_read
            if should_pause:
                await pause()
            return await configuration(*args, **kwargs)
        case.sim.configuration = delayed_read
    plan = await queue_late(case, capability)
    await asyncio.wait_for(entered.wait(), 2)
    await case.engine.close()
    assert suppressed == [True]
    if stage == 'pre_send':
        row = store.command(plan.id)
        assert row['status'] == 'CANCELLED' and row['error'] == 'controller_stopped'
        assert case.sim.sent == 0
        if case.trial:
            reservation = store.get('control_trial', case.grant.id)
            assert reservation['forward'] == plan.id and not reservation['forward_dispatched']
            assert store.get('control_trial_device', device.id)['closed'] is False
    else:
        assert store.command(plan.id)['error'] == 'controller_stopped_outcome_unknown'
        await assert_late_quarantined(case, plan)


@pytest.mark.parametrize('delivery', ['legacy', 'correlated'])
async def test_close_rejects_terminal_order_after_swallowed_cancel(store, device, operator, capability, delivery):
    case = late_case(store, device, operator, capability, delivery)
    entered = asyncio.Event()
    async def order(reference):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            asyncio.current_task().uncancel()
        if delivery == 'correlated':
            case.sim.value = case.sim.orders[reference][2]
            return case.sim.confirmation(reference)
        return OrderResult(state='SUCCEEDED', vendor_status='SIMULATOR')
    case.sim.order = order
    plan = await queue_late(case, capability)
    await asyncio.wait_for(entered.wait(), 2)
    await case.engine.close()
    assert store.command(plan.id)['error'] == 'controller_stopped_outcome_unknown'
    assert not any(r['body'].get('event') == 'cloud_order_confirmed' for r in store.audit_rows('control'))
    await assert_late_quarantined(case, plan)


@pytest.mark.parametrize('stop', ['deadline', 'close'])
async def test_proven_unsent_callback_failure_stays_unsent(store, device, operator, capability, stop):
    engine, sim = setup(store, device, operator, capability)
    engine.timeout_seconds = 0.02 if stop == 'deadline' else 5
    entered = asyncio.Event()
    async def never_sent(call, *, before_send):
        declare_before_dispatch()
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            asyncio.current_task().uncancel()
        before_send()  # A real transport must recheck before crossing the wire.
        mark_dispatch_started()
        sim.sent += 1
        return Ack(order_id='SIMULATOR-MUST-NOT-EXIST', online=True)
    sim.send = never_sent
    plan = await queued(engine, operator, device, capability)
    if stop == 'close':
        await asyncio.wait_for(entered.wait(), 2)
        await engine.close()
    else:
        await settle(engine)
    row = store.command(plan.id)
    assert sim.sent == 0 and json.loads(row['order_ids']) == []
    assert row['status'] == ('FAILED' if stop == 'deadline' else 'CANCELLED')
    assert row['error'] == ('command_not_dispatched' if stop == 'deadline' else 'command_cancelled_before_dispatch')


async def test_closed_engine_cannot_claim_a_new_command(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    await engine.close()
    with pytest.raises(SafetyError, match='controller_stopped'):
        await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-STOPPED-ENGINE')
    assert store.command(plan.id) is None and sim.sent == 0


@pytest.mark.parametrize('delivery', ['legacy', 'synchronous', 'correlated'])
async def test_close_before_execution_task_starts_records_unsent_cancellation(
    store, device, operator, capability, delivery,
):
    case = late_case(store, device, operator, capability, delivery)
    plan = await queue_late(case, capability)
    # queued() and confirm() return without yielding to the newly created task.
    await case.engine.close()
    row = store.command(plan.id)
    assert row['status'] == 'CANCELLED' and row['error'] == 'controller_stopped'
    assert row['readback'] is None and json.loads(row['order_ids']) == [] and case.sim.sent == 0
    if case.trial is not None:
        trial = store.get('control_trial', case.grant.id)
        assert trial['forward'] == plan.id and not trial['forward_dispatched']
        assert store.get('control_trial_device', device.id)['closed'] is False


async def test_pending_task_cancellation_is_checked_without_engine_close(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    entered = asyncio.Event()
    async def order(reference):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass  # The task's cancellation counter remains set.
        return OrderResult(state='SUCCEEDED', vendor_status='SIMULATOR')
    sim.order = order
    plan = await queued(engine, operator, device, capability)
    await asyncio.wait_for(entered.wait(), 2)
    task = next(iter(engine.tasks))
    task.cancel()
    assert await asyncio.gather(task, return_exceptions=True)
    assert store.command(plan.id)['error'] == 'controller_stopped_outcome_unknown'
    await quarantined_without_replay(engine, store, plan, operator, device, capability, sim)
