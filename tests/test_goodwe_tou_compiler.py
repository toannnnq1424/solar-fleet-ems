"""Synthetic V3 contracts only; no installed hardware mapping or real traffic."""

import asyncio
import copy
import json

import pytest
from test_capability_profiles import profile_for
from test_control import settle
from test_goodwe_control_transport import make
from test_goodwe_plus import envelope, reply

from solar_fleet.adapters.goodwe_control import (
    MODE_WRITE,
    TOU_SWITCHES,
    GoodWeCompiler,
    ParameterTarget,
    TouSwitchCompiler,
    TouSwitchMapping,
    compile_goodwe,
    control_call_snapshot,
    mode_call_snapshot,
)
from solar_fleet.adapters.goodwe_plus import LOGIN
from solar_fleet.capability_profiles import ControlBinding, ControlDefinition
from solar_fleet.control import CommandEngine
from solar_fleet.domain import (
    Configuration,
    Constraint,
    DeviceIdentity,
    SafetyError,
    VendorCall,
    VendorError,
    utcnow,
)
from solar_fleet.integration import IntegrationPlugin, IntegrationRegistry


def mapping_for(device):
    device = device.model_copy(deep=True)
    device.identity.vendor = "GoodWe"
    profile = profile_for(device)
    contracts = [
        profile.contracts[0].model_copy(
            update={
                "intent": intent,
                "group": "tou",
                "readback_fields": ["tou_enabled"],
                "constraints": {"enabled": Constraint(enum=[enabled])},
            },
            deep=True,
        )
        for intent, enabled in TOU_SWITCHES.items()
    ]
    definition = ControlDefinition.model_validate(
        {
            **profile.model_dump(exclude={"acceptance"}),
            "transport": "SEMS_PLUS",
            "vendor_api_version": "3.0",
            "contracts": contracts,
            "compilation_digest": TouSwitchMapping.compilation_digest(),
        }
    )
    return device, TouSwitchMapping(definition=definition)


def compiler_for(mapping, target=None):
    return GoodWeCompiler(
        tou=[mapping],
        target=target or (lambda d: ParameterTarget(d.site_id, d.name or "Synthetic inverter", "3.0")),
    )


def payload(enabled=True):
    return VendorCall(
        path=MODE_WRITE,
        body={
            "sn": "fixture-inverter",
            "plantId": "fixture-plant",
            "deviceName": "Synthetic inverter",
            "virtualSn": "fixture-inverter",
            "waitingForDevice": True,
            "functionName": "TOUModeEnable",
            "data": {"TOUModeEnable": int(enabled)},
            "controlItemLogs": {"TOU": "remote_Switch_on" if enabled else "remote_Switch_off"},
        },
    )


@pytest.mark.parametrize("intent,enabled", TOU_SWITCHES.items())
def test_exact_wire_and_independent_bool_readback(device, intent, enabled):
    device, mapping = mapping_for(device)
    compiler = compiler_for(mapping)
    calls, expected = compiler(device, intent, {"enabled": enabled})
    assert len(calls) == 1 and mode_call_snapshot(calls[0]) == calls[0]
    assert control_call_snapshot(calls[0]) == calls[0]
    assert calls[0].body["data"] == {"TOUModeEnable": int(enabled)}
    assert calls[0].body["virtualSn"] == device.vendor_id
    assert expected == {"tou_enabled": enabled} and type(expected["tou_enabled"]) is bool
    assert compiler.definition_digest(device, intent) == mapping.definition.digest
    assert not any("TOUStart" in key or "Backup" in key for key in calls[0].body["data"])


@pytest.mark.parametrize("value", [0, 1, "true", "false", None, [], {}, False, float("nan")])
def test_invalid_parameters_stop_before_inventory_callback(device, value):
    device, mapping = mapping_for(device)

    def forbidden(_):
        pytest.fail("invalid input reached target callback")

    with pytest.raises(SafetyError, match="parameters_invalid"):
        compiler_for(mapping, forbidden)(device, "ENABLE_TOU", {"enabled": value})


@pytest.mark.parametrize("parameters", [{}, {"enabled": True, "sn": "other"}, {"enabled": True, "slots": []}])
def test_caller_cannot_supply_route_schedule_or_native_function(device, parameters):
    device, mapping = mapping_for(device)
    with pytest.raises(SafetyError, match="parameters_invalid"):
        compiler_for(mapping)(device, "ENABLE_TOU", parameters)


@pytest.mark.parametrize("field", DeviceIdentity.model_fields)
def test_every_identity_field_is_pinned(device, field):
    device, mapping = mapping_for(device)
    compiler = compiler_for(mapping)
    setattr(device.identity, field, "DIFFERENT")
    with pytest.raises(SafetyError, match="intent_mapping_unknown"):
        compiler(device, "ENABLE_TOU", {"enabled": True})


@pytest.mark.parametrize(
    "target", [None, {}, ParameterTarget("site", "name"), ParameterTarget("site", "name", "2.0")]
)
def test_no_mode_scheme_fallback(device, target):
    device, mapping = mapping_for(device)
    with pytest.raises(SafetyError, match="target_unavailable"):
        GoodWeCompiler(tou=[mapping], target=lambda _: target)(device, "ENABLE_TOU", {"enabled": True})


def test_reuse_for_thousands_of_serials_and_immutable_definition(device):
    device, mapping = mapping_for(device)
    compiler = compiler_for(mapping)
    original = compiler.definition_digest(device, "ENABLE_TOU")
    mapping.definition.contracts[0].constraints["enabled"].enum[0] = False
    for index in range(1000):
        target = device.model_copy(
            update={"id": f"unit-{index}", "vendor_id": f"SN-{index}", "name": f"Unit {999 - index}"}
        )
        assert compiler(target, "ENABLE_TOU", {"enabled": True})[0][0].body["sn"] == target.vendor_id
    assert len(compiler._tou._index) == 2 and compiler.definition_digest(device, "ENABLE_TOU") == original
    with pytest.raises(ValueError):
        compiler_for(mapping)
    with pytest.raises(SafetyError):
        compiler(device.model_copy(update={"type": "BATTERY"}), "ENABLE_TOU", {"enabled": True})


@pytest.mark.parametrize(
    "change",
    [
        "digest",
        "api",
        "vendor",
        "transport",
        "readback",
        "group",
        "intent",
        "semantics",
        "enum",
        "bool",
        "extra",
        "duplicate",
    ],
)
def test_mapping_cannot_conflate_controls(device, change):
    _, mapping = mapping_for(device)
    d, c = mapping.definition, mapping.definition.contracts[0]
    if change == "digest":
        d.compilation_digest = "0" * 64
    elif change == "api":
        d.vendor_api_version = "2.0"
    elif change == "vendor":
        d.identity.vendor = "Other"
    elif change == "transport":
        d.transport = "MODBUS"
    elif change == "readback":
        c.readback_fields = ["reserve"]
    elif change == "group":
        c.group = "battery"
    elif change == "intent":
        c.intent = "SET_WORK_MODE"
    elif change == "semantics":
        c.semantics = "partial"
    elif change == "enum":
        c.constraints["enabled"] = Constraint(enum=[True, False])
    elif change == "bool":
        c.constraints["enabled"] = Constraint(enum=[1])
    elif change == "extra":
        c.constraints["power"] = Constraint(min=0, max=100, unit="%")
    else:
        d.contracts.append(c.model_copy(deep=True))
    with pytest.raises(ValueError):
        compiler_for(mapping)


def test_duplicate_and_uncommissioned_definitions_stay_closed(device):
    device, mapping = mapping_for(device)
    with pytest.raises(ValueError, match="ambiguous"):
        TouSwitchCompiler([mapping, mapping])
    with pytest.raises(SafetyError, match="intent_mapping_unknown"):
        compile_goodwe(device, "ENABLE_TOU", {"enabled": True})
    registry = IntegrationRegistry()
    d = mapping.definition
    binding = ControlBinding(
        id="fixture-tou-binding",
        version="1",
        definition_id=d.id,
        definition_version=d.version,
        definition_digest=d.digest,
        acceptance=profile_for(device).acceptance,
    )
    registry.register(
        IntegrationPlugin(
            id="GoodWe",
            version="test.1",
            factory=lambda *a: None,
            plant=lambda x: x,
            device=lambda x: x,
            measurement=lambda x: x,
            namespace="synthetic",
            evidence_ids=("SYNTHETIC_ONLY",),
            authentication="TEST",
            compile_intent=compiler_for(mapping),
            control_definitions=(d,),
            control_bindings=(binding,),
        )
    )
    assert registry.compile(device, "ENABLE_TOU", {"enabled": True})[1] == {"tou_enabled": True}
    registry.profiles.revoke(binding.id)
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registry.compile(device, "ENABLE_TOU", {"enabled": True})


@pytest.mark.parametrize(
    "key,value",
    [
        ("sn", "../escape"),
        ("plantId", ""),
        ("deviceName", "\nprivate"),
        ("virtualSn", "other-child"),
        ("waitingForDevice", 1),
        ("functionName", "Backup"),
        ("data", {"TOUModeEnable": True}),
        ("data", {"TOUModeEnable": "1"}),
        ("data", {"TOUModeEnable": 2}),
        ("data", {"TOUModeEnable": 1, "TOU1": {}}),
        ("controlItemLogs", {"TOU": "remote_Switch_off"}),
        ("extra", "private"),
    ],
)
def test_sender_snapshot_rejects_extra_or_conflated_controls(key, value):
    call = payload()
    call.body[key] = value
    with pytest.raises(SafetyError, match="payload_invalid"):
        control_call_snapshot(call)


@pytest.mark.parametrize(
    "data", [None, {}, {"orderId": "UNVERIFIED"}, {"success": True, "traceId": "PRIVATE"}]
)
async def test_http_success_stays_one_unknown_dispatch(data):
    seen = []

    def handler(request):
        seen.append(request.url.path)
        if request.url.path == MODE_WRITE:
            assert json.loads(request.content) == payload().body
            return envelope(data)
        return reply(request)

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="vendor_missing_order_outcome_unknown"):
            await adapter.send(payload(), before_send=lambda: None)
        assert seen == [LOGIN, MODE_WRITE]
    finally:
        await adapter.close()


@pytest.mark.parametrize("change", ["authority", "route", "inventory", "unchanged"])
async def test_queued_dispatch_scope_fence(change):
    entered, release = asyncio.Event(), asyncio.Event()
    allowed, seen = True, []

    def guard():
        if not allowed:
            raise SafetyError("fixture_revoked")

    async def handler(request):
        seen.append(request.url.path)
        if request.url.path == LOGIN:
            entered.set()
            await release.wait()
        return envelope(None) if request.url.path == MODE_WRITE else reply(request)

    adapter = make(handler)
    task = asyncio.create_task(adapter.send(payload(), before_send=guard))
    try:
        await entered.wait()
        if change == "authority":
            allowed = False
        elif change == "route":
            adapter.device_routes["fixture-inverter"] = ("other", "INVERTER")
        elif change == "inventory":
            adapter.inventory_ready = False
        release.set()
        with pytest.raises((SafetyError, VendorError)):
            await task
        assert seen.count(MODE_WRITE) == (1 if change == "unchanged" else 0)
    finally:
        release.set()
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await adapter.close()


async def test_engine_quarantines_mode_outcome_and_confirmation_is_idempotent(
    store, device, operator, capability
):
    seen = []
    adapter = make(
        lambda r: seen.append(r.url.path) or (envelope(None) if r.url.path == MODE_WRITE else reply(r))
    )
    capability.intent = "ENABLE_TOU"
    capability.constraints = {"enabled": Constraint(enum=[True])}
    capability.readback_fields = ["tou_enabled"]

    async def configuration(target):
        return Configuration(
            values={"tou_enabled": False}, device_timestamp=utcnow(), freshness_verified=True
        )

    adapter.configuration = configuration
    engine = CommandEngine(
        store,
        lambda _: device,
        lambda _: adapter,
        lambda d, i: capability,
        lambda _: operator,
        writes_enabled=True,
        timeout_seconds=2,
        compiler=lambda d, i, p: ([payload(p["enabled"])], {"tou_enabled": p["enabled"]}),
    )
    try:
        plan = await engine.preview(operator, device.id, capability.intent, {"enabled": True})
        await engine.confirm(operator, plan.id, plan.digest, "fixture-tou-once")
        await settle(engine)
        row = store.command(plan.id)
        assert row["status"] == "TIMEOUT" and row["error"] == "vendor_missing_order_outcome_unknown"
        assert json.loads(row["order_ids"]) == []
        previous = copy.deepcopy(seen)
        await engine.confirm(operator, plan.id, plan.digest, "fixture-tou-once")
        await settle(engine)
        assert seen == previous and seen.count(MODE_WRITE) == 1
        with pytest.raises(SafetyError, match="device_has_unresolved_command"):
            await engine.preview(operator, device.id, capability.intent, {"enabled": True})
        assert store.verify_audit()
    finally:
        await engine.close()
        await adapter.close()
