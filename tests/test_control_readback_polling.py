"""Bounded propagation waits; every adapter and order here is synthetic."""

import asyncio
from datetime import timedelta

import pytest
from test_control import settle, setup

from solar_fleet.control import READBACK_MAX_ATTEMPTS
from solar_fleet.domain import Configuration, SafetyError, utcnow


async def start(engine, device, operator, capability):
    plan = await engine.preview(operator, device.id, capability.intent, {"value": 20})
    await engine.confirm(operator, plan.id, plan.digest, "sim-delayed-readback-001")
    return plan


@pytest.mark.parametrize("lag", ["value", "timestamp"])
async def test_eventually_fresh_match_without_resend(store, device, operator, capability, lag):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    reads = []
    before_write = utcnow()

    async def configuration(device):
        result = await original(device)
        if sim.sent:
            reads.append(result)
            if len(reads) < 3:
                if lag == "value":
                    result.values["maxChargeCurrent"] = 10
                else:
                    result.device_timestamp = before_write
        return result

    sim.configuration = configuration
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert store.command(plan.id)["status"] == "VERIFIED"
    assert len(reads) == 3 and sim.sent == 1
    assert store.verify_audit()
    await engine.confirm(operator, plan.id, plan.digest, "sim-delayed-readback-001")
    assert sim.sent == 1


@pytest.mark.parametrize("lag,error", [
    ("value", "readback_mismatch_reconcile_required"),
    ("stale", "device_readback_stale"),
    ("missing", "readback_mismatch_reconcile_required"),
    ("boolean", "readback_mismatch_reconcile_required"),
])
async def test_attempts_bounded_and_unknown_stays_quarantined(
    store, device, operator, capability, lag, error,
):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    reads = []

    async def configuration(device):
        result = await original(device)
        if sim.sent:
            reads.append(result)
            if lag == "stale":
                result.device_timestamp = utcnow() - timedelta(seconds=61)
            else:
                result.values = {"maxChargeCurrent": {"value": 10, "missing": None, "boolean": True}[lag]}
        return result

    sim.configuration = configuration
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert len(reads) == READBACK_MAX_ATTEMPTS and sim.sent == 1
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert store.command(plan.id)["error"] == error
    with pytest.raises(SafetyError, match="device_has_unresolved_command"):
        await engine.preview(operator, device.id, capability.intent, {"value": 21})
    await engine.confirm(operator, plan.id, plan.digest, "sim-delayed-readback-001")
    assert sim.sent == 1


@pytest.mark.parametrize("problem", ["unverified", "no_timestamp", "future", "transport"])
async def test_unproven_or_failed_read_is_not_polled_or_accepted(
    store, device, operator, capability, problem,
):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    reads = []

    async def configuration(device):
        result = await original(device)
        if sim.sent:
            reads.append(result)
            if problem == "unverified":
                result.freshness_verified = False
            elif problem == "no_timestamp":
                result.device_timestamp = None
            elif problem == "future":
                result.device_timestamp = utcnow() + timedelta(seconds=60)
            else:
                raise SafetyError("fixture_read_failed")
        return result

    sim.configuration = configuration
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert len(reads) == 1 and sim.sent == 1


@pytest.mark.parametrize("change", ["disable", "revoke", "identity"])
async def test_authority_rechecked_between_readback_attempts(
    store, device, operator, capability, monkeypatch, change,
):
    engine, sim = setup(store, device, operator, capability)
    sim.mismatch = True
    original = sim.configuration
    sleep = asyncio.sleep
    reads = []

    async def configuration(device):
        result = await original(device)
        if sim.sent:
            reads.append(result)
        return result

    async def pause(delay):
        if reads:
            if change == "disable":
                engine.writes_enabled = False
            elif change == "revoke":
                engine.principal = lambda _: None
            else:
                device.vendor_id = "SIM-CHANGED"
        await sleep(delay)

    sim.configuration = configuration
    monkeypatch.setattr(asyncio, "sleep", pause)
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert len(reads) == 1 and sim.sent == 1


@pytest.mark.parametrize("stop", ["deadline", "cancel"])
async def test_readback_wait_obeys_whole_command_deadline_and_cancel(
    store, device, operator, capability, stop,
):
    engine, sim = setup(store, device, operator, capability)
    engine.timeout_seconds = 0.08
    original = sim.configuration
    entered = asyncio.Event()

    async def configuration(device):
        if sim.sent:
            entered.set()
            await asyncio.Event().wait()
        return await original(device)

    sim.configuration = configuration
    plan = await start(engine, device, operator, capability)
    await asyncio.wait_for(entered.wait(), 1)
    if stop == "cancel":
        await engine.close()
    else:
        await settle(engine)
    row = store.command(plan.id)
    assert row["status"] == "TIMEOUT" and sim.sent == 1
    assert row["error"] == ("controller_stopped_outcome_unknown" if stop == "cancel"
                            else "command_timeout_outcome_unknown")


@pytest.mark.parametrize("swallow_cancel", [False, True])
async def test_deadline_before_dispatch_never_sends_or_quarantines(
    store, device, operator, capability, swallow_cancel,
):
    engine, sim = setup(store, device, operator, capability)
    engine.timeout_seconds = 0.08
    plan = await engine.preview(operator, device.id, capability.intent, {"value": 20})
    original = sim.configuration
    entered = asyncio.Event()

    async def slow_configuration(device):
        entered.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            if not swallow_cancel:
                raise
        return await original(device)

    sim.configuration = slow_configuration
    await engine.confirm(operator, plan.id, plan.digest, "sim-delayed-predispatch-001")
    await asyncio.wait_for(entered.wait(), 1)
    await asyncio.wait_for(settle(engine), 1)

    row = store.command(plan.id)
    assert row["status"] == "FAILED" and row["error"] == "command_not_dispatched"
    assert sim.sent == 0
    sim.configuration = original
    assert await engine.preview(operator, device.id, capability.intent, {"value": 21})


async def test_exponential_read_spacing_and_immediate_success(
    store, device, operator, capability, monkeypatch,
):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    sleep = asyncio.sleep
    reads, delays = [], []

    async def configuration(device):
        result = await original(device)
        if sim.sent:
            reads.append(result)
            if len(reads) < 4:
                result.values["maxChargeCurrent"] = 10
        return result

    async def pause(delay):
        if reads:
            delays.append(delay)
        await sleep(delay)

    sim.configuration = configuration
    monkeypatch.setattr(asyncio, "sleep", pause)
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert delays == [.001, .002, .004]
    assert store.command(plan.id)["status"] == "VERIFIED"
    assert sim.sent == 1


async def test_matching_receipt_time_cannot_replace_old_device_time(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    old = utcnow() - timedelta(seconds=5)

    async def configuration(device):
        if sim.sent:
            return Configuration(values={"maxChargeCurrent": 20}, freshness_verified=True,
                                 device_timestamp=old, received_at=utcnow())
        return await original(device)

    sim.configuration = configuration
    plan = await start(engine, device, operator, capability)
    await settle(engine)
    assert store.command(plan.id)["status"] == "TIMEOUT"
    assert store.command(plan.id)["error"] == "device_readback_stale"
    assert sim.sent == 1
