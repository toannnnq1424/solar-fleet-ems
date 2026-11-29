"""Synthetic SEMS+ write envelopes; no real credentials, profiles or equipment."""

import asyncio
import copy
import json

import httpx
import pytest
from test_control import settle
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_control import PARAMETER_WRITE, compile_goodwe, parameter_call_snapshot
from solar_fleet.adapters.goodwe_plus import LOGIN, GoodWePlus
from solar_fleet.control import CommandEngine
from solar_fleet.domain import Configuration, SafetyError, VendorCall, VendorError, utcnow
from solar_fleet.transport_guard import check_transport_guard


def call(value=30):
    return VendorCall(path=PARAMETER_WRITE, body={
        "sn": "fixture-inverter", "plantId": "fixture-plant", "deviceName": "Synthetic inverter",
        "waitingForDevice": True, "addressMap": {"123": value},
        "addrFuncMap": {"123": "456"}, "controlItemLogs": {"end_charge_soc": value},
    })


def make(handler):
    adapter = GoodWePlus(CONFIG, CREDENTIALS, client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    adapter.inventory_ready = True
    adapter.plant_ids = {"fixture-plant"}
    adapter.device_routes = {"fixture-inverter": ("fixture-plant", "INVERTER")}
    return adapter


@pytest.mark.parametrize("key,value", [
    ("waitingForDevice", False), ("waitingForDevice", 1), ("sn", "../escape"),
    ("plantId", ""), ("deviceName", "\nsecret"), ("deviceName", "a" * 201),
    ("virtualSn", "unreviewed-child"), ("bitAddresses", []), ("extra", "secret"),
    ("addressMap", {}), ("addressMap", {"123": True}), ("addressMap", {"123": "30"}),
    ("addressMap", {"123": float("nan")}), ("addressMap", {"123": float("inf")}),
    ("addressMap", {"123": 30, "124": 30}), ("addrFuncMap", {"123": 456}),
    ("addrFuncMap", {"124": "456"}), ("controlItemLogs", {"end_charge_soc": True}),
    ("controlItemLogs", {"end_charge_soc": 31}), ("controlItemLogs", {"shutdown": 30}),
])
def test_parameter_envelope_rejects_unsafe_shapes(key, value):
    candidate = call()
    candidate.body[key] = value
    with pytest.raises(SafetyError, match="^goodwe_control_payload_invalid$"):
        parameter_call_snapshot(candidate)


def test_snapshot_and_uncommissioned_compiler(device):
    original = call()
    frozen = parameter_call_snapshot(original)
    original.body["addressMap"]["123"] = 90
    assert frozen.body["addressMap"] == {"123": 30}
    with pytest.raises(SafetyError, match="intent_mapping_unknown"):
        compile_goodwe(device, "SET_RESERVE_SOC", {"value": 30})
    with pytest.raises(SafetyError, match="payload_invalid"):
        parameter_call_snapshot(call().model_copy(update={"path": "https://attacker.invalid"}))


@pytest.mark.parametrize("response", [None, True, {}, {"orderId": "UNVERIFIED-ID"},
                                    {"resultValues": {"fixture-inverter": {"123": [{"value": 30}]}}}])
async def test_success_envelope_is_not_ack_or_fresh_readback(response):
    seen = []

    def handler(request):
        seen.append(request)
        return envelope(response) if request.url.path == PARAMETER_WRITE else reply(request)

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="vendor_missing_order_outcome_unknown"):
            await adapter.send(call(), before_send=lambda: None)
        assert [r.url.path for r in seen] == [LOGIN, PARAMETER_WRITE]
        assert seen[-1].url.host == "hk-gateway.semsportal.com"
        assert json.loads(seen[-1].content) == call().body
        assert not adapter.settings_read_permit
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(PARAMETER_WRITE, body=call().body)
        with pytest.raises(VendorError, match="read_only_adapter"):
            await adapter.order("UNVERIFIED-ID")
        assert len(seen) == 2
    finally:
        await adapter.close()


@pytest.mark.parametrize("failure", ["timeout", "auth", "rate", "business", "invalid_json", "redirect"])
async def test_failed_dispatch_never_reauthenticates_retries_or_falls_back(failure):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path != PARAMETER_WRITE:
            return reply(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("SECRET-CANARY", request=request)
        if failure == "invalid_json":
            return httpx.Response(200, text="SECRET-CANARY")
        if failure == "business":
            return httpx.Response(200, json={"code": "REJECTED", "message": "SECRET-CANARY"})
        return httpx.Response({"auth": 401, "rate": 429, "redirect": 302}[failure],
                              headers={"Location": "https://attacker.invalid"})

    adapter = make(handler)
    try:
        with pytest.raises(VendorError) as error:
            await adapter.send(call(), before_send=lambda: None)
        assert "SECRET" not in str(error.value)
        assert seen == [LOGIN, PARAMETER_WRITE]
    finally:
        await adapter.close()


@pytest.mark.parametrize("case", ["guard", "inventory", "plant", "type", "route"])
async def test_no_network_without_authority_and_discovered_target(case):
    seen = []
    adapter = make(lambda r: seen.append(r) or reply(r))
    if case == "inventory":
        adapter.inventory_ready = False
    elif case == "plant":
        adapter.plant_ids.clear()
    elif case in ("route", "type"):
        adapter.device_routes["fixture-inverter"] = (
            "other" if case == "route" else "fixture-plant", "DATA_LOGGER" if case == "type" else "INVERTER")
    try:
        with pytest.raises(VendorError):
            await adapter.send(call(), before_send=None if case == "guard" else lambda: None)
        assert seen == []
    finally:
        await adapter.close()


@pytest.mark.parametrize("boundary", ["auth", "budget", "lock"])
@pytest.mark.parametrize("change", ["revoke", "route", "unchanged"])
async def test_authority_is_rechecked_after_every_wait(boundary, change):
    entered, release = asyncio.Event(), asyncio.Event()
    allowed, seen = True, []

    def guard():
        if not allowed:
            raise SafetyError("fixture_revoked")

    async def handler(request):
        seen.append(request.url.path)
        if boundary == "auth" and request.url.path == LOGIN:
            entered.set()
            await release.wait()
        return envelope(None) if request.url.path == PARAMETER_WRITE else reply(request)

    adapter = make(handler)
    if boundary in ("budget", "lock"):
        await adapter.authenticate()
    if boundary == "budget":
        async def acquire(account, serials):
            assert serials == ["fixture-inverter"]
            entered.set()
            await release.wait()
        adapter.budgets.acquire = acquire
    if boundary == "lock":
        await adapter.io_lock.acquire()
    task = asyncio.create_task(adapter.send(call(), before_send=guard))
    try:
        if boundary == "lock":
            await asyncio.sleep(0)
        else:
            await asyncio.wait_for(entered.wait(), 2)
        if change == "revoke":
            allowed = False
        elif change == "route":
            adapter.device_routes.clear()
        release.set()
        if boundary == "lock":
            adapter.io_lock.release()
        with pytest.raises(SafetyError):
            await task
        assert seen.count(PARAMETER_WRITE) == (1 if change == "unchanged" else 0)
        check_transport_guard()  # Task-local authority must not leak to caller.
    finally:
        release.set()
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await adapter.close()


async def test_engine_quarantines_missing_receipt_and_idempotent_confirm_never_resends(store, device, operator, capability):
    """Synthetic compiler/configuration only; not a production GoodWe profile."""
    seen = []
    adapter = make(lambda r: seen.append(r.url.path) or (envelope(None) if r.url.path == PARAMETER_WRITE else reply(r)))
    capability.intent = "SET_RESERVE_SOC"
    capability.constraints["value"].unit = "%"
    capability.readback_fields = ["endSoc"]

    async def configuration(target):
        return Configuration(values={"endSoc": 10}, device_timestamp=utcnow(), freshness_verified=True)

    adapter.configuration = configuration
    engine = CommandEngine(store, lambda _: device, lambda _: adapter, lambda d, i: capability,
                           lambda _: operator, writes_enabled=True, timeout_seconds=2,
                           compiler=lambda d, i, p: ([call(p["value"])], {"endSoc": p["value"]}))
    try:
        plan = await engine.preview(operator, device.id, capability.intent, {"value": 30})
        await engine.confirm(operator, plan.id, plan.digest, "fixture-no-receipt")
        await settle(engine)
        row = store.command(plan.id)
        assert row["status"] == "TIMEOUT"
        assert row["error"] == "vendor_missing_order_outcome_unknown"
        assert json.loads(row["order_ids"]) == []
        previous = copy.deepcopy(seen)
        await engine.confirm(operator, plan.id, plan.digest, "fixture-no-receipt")
        await settle(engine)
        assert seen == previous and seen.count(PARAMETER_WRITE) == 1
        with pytest.raises(SafetyError, match="device_has_unresolved_command"):
            await engine.preview(operator, device.id, capability.intent, {"value": 31})
        assert store.verify_audit()
    finally:
        await engine.close()
        await adapter.close()


async def test_cancellation_releases_locks_and_does_not_send_queued_payload():
    seen = []
    adapter = make(lambda r: seen.append(r.url.path) or reply(r))
    await adapter.authenticate()
    await adapter.io_lock.acquire()
    task = asyncio.create_task(adapter.send(call(), before_send=lambda: None))
    try:
        await asyncio.sleep(0)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        adapter.io_lock.release()
        check_transport_guard()
        assert seen == [LOGIN]
        assert not adapter.io_lock.locked()
    finally:
        if adapter.io_lock.locked():
            adapter.io_lock.release()
        await adapter.close()


async def test_payload_is_frozen_before_budget_wait_and_response_cannot_bypass_revocation():
    payload, allowed, sent = call(), True, []

    def guard():
        if not allowed:
            raise SafetyError("fixture_revoked_after_response")

    def handler(request):
        nonlocal allowed
        if request.url.path == PARAMETER_WRITE:
            sent.append(json.loads(request.content))
            allowed = False
            return envelope(None)
        return reply(request)

    adapter = make(handler)
    await adapter.authenticate()

    async def acquire(account, serials):
        payload.body["addressMap"]["123"] = 99
        payload.path = "/different"

    adapter.budgets.acquire = acquire
    try:
        with pytest.raises(SafetyError, match="fixture_revoked_after_response"):
            await adapter.send(payload, before_send=guard)
        assert sent == [call().body]
        check_transport_guard()
    finally:
        await adapter.close()
