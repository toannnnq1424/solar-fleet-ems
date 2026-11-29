"""Synthetic readers only: select their call contract before executing any I/O."""

import asyncio
from types import SimpleNamespace

import pytest
from test_control import settle, setup

from solar_fleet.configuration_read import read_configuration
from solar_fleet.domain import Configuration, SafetyError, utcnow
from solar_fleet.transport_guard import check_transport_guard


@pytest.mark.parametrize("kind", ["legacy", "dynamic", "kwargs", "callable"])
@pytest.mark.parametrize("dynamic", [True, False])
async def test_supported_reader_executes_once(device, kind, dynamic):
    calls, guards = [], []
    result = Configuration(values={}, freshness_verified=True, device_timestamp=utcnow())

    async def legacy(target):
        check_transport_guard()
        calls.append((target, None))
        return result

    async def modern(target, *, dynamic_read=False):
        check_transport_guard()
        calls.append((target, dynamic_read))
        return result

    async def keywords(target, **kwargs):
        return await modern(target, **kwargs)

    class Reader:
        async def __call__(self, target, *, dynamic_read=False):
            return await modern(target, dynamic_read=dynamic_read)

    reader = {"legacy": legacy, "dynamic": modern, "kwargs": keywords, "callable": Reader()}[kind]
    assert await read_configuration(
        lambda: guards.append(True), SimpleNamespace(configuration=reader), device, dynamic_read=dynamic,
    ) is result
    assert calls == [(device, None if kind == "legacy" else dynamic)]
    assert len(guards) >= 3


@pytest.mark.parametrize("kind", ["dynamic", "kwargs", "legacy"])
async def test_internal_typeerror_never_retries_or_exposes_response(device, kind):
    calls = []

    async def reader(target, **kwargs):
        calls.append(kwargs)
        raise TypeError("PRIVATE_RESPONSE_CANARY")

    async def legacy(target):
        return await reader(target)

    async def dynamic(target, *, dynamic_read=False):
        return await reader(target, dynamic_read=dynamic_read)

    adapter = SimpleNamespace(configuration={"dynamic": dynamic, "kwargs": reader, "legacy": legacy}[kind])
    with pytest.raises(SafetyError, match="^configuration_read_failed$"):
        await read_configuration(lambda: None, adapter, device)
    assert len(calls) == 1
    check_transport_guard()  # Failed read must not leave task-local guards behind.


@pytest.mark.parametrize("kind", ["required", "positional_mode", "opaque"])
async def test_invalid_signature_fails_before_io(device, kind):
    calls = []

    async def required(target, missing):
        calls.append(target)

    async def positional(target, dynamic_read=False, /):
        calls.append(target)

    class Opaque:
        __signature__ = "PRIVATE_SIGNATURE_CANARY"

        async def __call__(self, *args, **kwargs):
            calls.append(args)

    reader = {"required": required, "positional_mode": positional, "opaque": Opaque()}[kind]
    with pytest.raises(SafetyError, match="^configuration_reader_contract_invalid$"):
        await read_configuration(lambda: None, SimpleNamespace(configuration=reader), device)
    assert calls == []


@pytest.mark.parametrize("failure", ["authority", "typeerror", "cancel"])
async def test_post_read_failure_does_not_issue_second_read(device, failure):
    calls = []

    def guard():
        if calls:
            if failure == "authority":
                raise SafetyError("fixture_authority_changed")
            if failure == "typeerror":
                raise TypeError("PRIVATE_GUARD_CANARY")
            raise asyncio.CancelledError

    async def reader(target, *, dynamic_read=False):
        calls.append(dynamic_read)
        return Configuration(values={})

    with pytest.raises(asyncio.CancelledError if failure == "cancel" else SafetyError):
        await read_configuration(guard, SimpleNamespace(configuration=reader), device)
    assert calls == [True]
    check_transport_guard()


@pytest.mark.parametrize("stage", ["preview", "before_send", "readback"])
async def test_engine_failure_cannot_downgrade_to_cached_match(store, device, operator, capability, stage):
    engine, sim = setup(store, device, operator, capability)
    original = sim.configuration
    modes = []

    async def reader(target, *, dynamic_read=False):
        modes.append(dynamic_read)
        if dynamic_read and ((stage == "preview") or
                             (stage == "before_send" and len(modes) == 2) or
                             (stage == "readback" and sim.sent)):
            raise TypeError("PRIVATE_ADAPTER_CANARY")
        return await original(target)

    sim.configuration = reader
    if stage == "preview":
        with pytest.raises(SafetyError, match="^configuration_read_failed$"):
            await engine.preview(operator, device.id, capability.intent, {"value": 20})
        assert modes == [True] and sim.sent == 0
        return
    plan = await engine.preview(operator, device.id, capability.intent, {"value": 20})
    await engine.confirm(operator, plan.id, plan.digest, "sim-read-contract-001")
    await settle(engine)
    command = store.command(plan.id)
    assert command["status"] == ("TIMEOUT" if stage == "readback" else "FAILED")
    assert command["error"] == "configuration_read_failed"
    assert modes == [True] * (3 if stage == "readback" else 2)
    assert sim.sent == (1 if stage == "readback" else 0)
    if stage == "readback":
        with pytest.raises(SafetyError, match="device_has_unresolved_command"):
            await engine.preview(operator, device.id, capability.intent, {"value": 21})
        await engine.confirm(operator, plan.id, plan.digest, "sim-read-contract-001")
        assert sim.sent == 1
    assert store.verify_audit()
