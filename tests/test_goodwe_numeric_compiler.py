"""Synthetic reviewed mappings only; no shipped address/profile or hardware I/O."""

import pytest
from test_capability_profiles import profile_for

from solar_fleet.adapters.goodwe_control import (
    NUMERIC_SEMANTICS,
    NumericAddress,
    NumericCompiler,
    NumericMapping,
    ParameterTarget,
    compile_goodwe,
    parameter_call_snapshot,
)
from solar_fleet.capability_profiles import ControlBinding, ControlDefinition
from solar_fleet.domain import Constraint, DeviceIdentity, SafetyError
from solar_fleet.integration import IntegrationPlugin, IntegrationRegistry


def fixture_mapping(device, kind="end_charge_soc"):
    device = device.model_copy(deep=True)
    device.identity.vendor = "GoodWe"
    profile = profile_for(device)
    contract = profile.contracts[0]
    contract.intent, field = NUMERIC_SEMANTICS[kind]
    contract.readback_fields = [field]
    address = NumericAddress(kind=kind, address="123", function_id="456")
    definition = ControlDefinition.model_validate({
        **profile.model_dump(exclude={"acceptance"}), "transport": "SEMS_PLUS",
        "compilation_digest": NumericMapping.address_digest([address]),
    })
    return device, NumericMapping(definition=definition, addresses=[address])


def compiler_for(mapping, target=None):
    return NumericCompiler([mapping], target or (lambda d: ParameterTarget(d.site_id, "Synthetic inverter")))


def registered(device, mapping, *, compiled_mapping=None, accepted=True):
    definition = mapping.definition
    binding = ControlBinding(id="fixture-binding", version="1", definition_id=definition.id,
        definition_version=definition.version, definition_digest=definition.digest,
        acceptance=profile_for(device).acceptance)
    registry = IntegrationRegistry()
    registry.register(IntegrationPlugin(id="GoodWe", version="test.1", factory=lambda *a: None,
        plant=lambda x: x, device=lambda x: x, measurement=lambda x: x, namespace="synthetic",
        evidence_ids=("SYNTHETIC_ONLY",), authentication="TEST",
        compile_intent=compiler_for(compiled_mapping or mapping), control_definitions=(definition,),
        control_bindings=(binding,) if accepted else ()))
    return registry


@pytest.mark.parametrize("kind", NUMERIC_SEMANTICS)
def test_exact_numeric_semantics_with_owned_parameters_and_no_scaling(device, kind):
    device, mapping = fixture_mapping(device, kind)
    compiler = compiler_for(mapping)
    intent, field = NUMERIC_SEMANTICS[kind]
    params = {"value": 30}
    calls, expected = compiler(device, intent, params)
    params["value"] = 90
    assert len(calls) == 1 and parameter_call_snapshot(calls[0]) == calls[0]
    assert calls[0].body == {
        "sn": device.vendor_id, "plantId": device.site_id, "deviceName": "Synthetic inverter",
        "waitingForDevice": True, "addressMap": {"123": 30}, "addrFuncMap": {"123": "456"},
        "controlItemLogs": {kind: 30},
    }
    assert expected == {field: 30}
    for unrelated in ("SET_RESERVE_SOC", "SET_MAX_CHARGE_POWER", "SET_MAX_CHARGE_CURRENT", "FORCE_CHARGE"):
        with pytest.raises(SafetyError, match="intent_mapping_unknown"):
            compiler(device, unrelated, {"value": 30})


@pytest.mark.parametrize("value", [9, 91, 30.5, True, "30", None, float("inf"), float("nan")])
def test_invalid_value_never_resolves_target(device, value):
    device, mapping = fixture_mapping(device)
    def forbidden(_):
        pytest.fail("invalid parameters must stop before inventory resolution")
    with pytest.raises(SafetyError, match="goodwe_control_parameters_invalid"):
        compiler_for(mapping, forbidden)(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": value})


@pytest.mark.parametrize("parameters", [{}, {"value": 30, "address": "999"}, {"value": 30, "plantId": "other"}])
def test_request_cannot_supply_native_address_or_route(device, parameters):
    device, mapping = fixture_mapping(device)
    with pytest.raises(SafetyError, match="parameters_invalid"):
        compiler_for(mapping)(device, "SET_IMMEDIATE_CHARGE_END_SOC", parameters)


@pytest.mark.parametrize("field", DeviceIdentity.model_fields)
def test_mapping_requires_full_identity_not_just_model(device, field):
    device, mapping = fixture_mapping(device)
    compiler = compiler_for(mapping)
    setattr(device.identity, field, "DIFFERENT")
    with pytest.raises(SafetyError, match="intent_mapping_unknown"):
        compiler(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})


def test_one_compiler_serves_different_serials_without_name_based_branching(device):
    device, mapping = fixture_mapping(device)
    compiler = compiler_for(mapping)
    for index in range(1000):
        target = device.model_copy(update={"id": f"id-{index}", "vendor_id": f"sn-{index}",
                                           "site_id": f"plant-{index}", "name": f"Inverter {1000-index}"})
        calls, _ = compiler(target, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})
        assert calls[0].body["sn"] == target.vendor_id
        assert calls[0].body["plantId"] == target.site_id
    assert len(compiler._index) == 1
    with pytest.raises(SafetyError):
        compiler(device.model_copy(update={"type": "BATTERY"}), "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})


def test_definition_and_wire_map_are_owned_and_digest_pinned(device):
    device, mapping = fixture_mapping(device)
    compiler = compiler_for(mapping)
    original = compiler.definition_digest(device, "SET_IMMEDIATE_CHARGE_END_SOC")
    mapping.addresses[0].address = "999"
    mapping.definition.contracts[0].constraints["value"].max = 100
    calls, _ = compiler(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})
    assert calls[0].body["addressMap"] == {"123": 30}
    assert compiler.definition_digest(device, "SET_IMMEDIATE_CHARGE_END_SOC") == original
    with pytest.raises(ValueError, match="compilation_digest_mismatch"):
        compiler_for(mapping)
    with pytest.raises(ValueError, match="ambiguous"):
        device, fresh = fixture_mapping(device)
        NumericCompiler([fresh, fresh])


@pytest.mark.parametrize("change", ["unit", "range", "step", "enum", "readback", "intent", "group"])
def test_rejects_conflated_or_incomplete_contracts(device, change):
    _, mapping = fixture_mapping(device)
    contract = mapping.definition.contracts[0]
    if change == "unit":
        contract.constraints["value"].unit = "W"
    elif change == "range":
        contract.constraints["value"].max = 101
    elif change == "step":
        contract.constraints["value"].step = None
    elif change == "enum":
        contract.constraints["value"] = Constraint(enum=[30], unit="%")
    elif change == "readback":
        contract.readback_fields = ["reserve"]
    elif change == "intent":
        contract.intent = "SET_RESERVE_SOC"
    else:
        contract.group = "basic"
    with pytest.raises(ValueError):
        compiler_for(mapping)


def test_registry_requires_same_active_accepted_definition_before_compilation(device):
    device, mapping = fixture_mapping(device)
    intent = "SET_IMMEDIATE_CHARGE_END_SOC"
    registry = registered(device, mapping)
    calls, _ = registry.compile(device, intent, {"value": 30})
    assert calls[0].body["addressMap"] == {"123": 30}
    registry.profiles.revoke("fixture-binding")
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registry.compile(device, intent, {"value": 30})
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registered(device, mapping, accepted=False).compile(device, intent, {"value": 30})
    changed = mapping.model_copy(deep=True)
    changed.addresses[0].address = "999"
    changed.definition.compilation_digest = NumericMapping.address_digest(changed.addresses)
    assert changed.definition.digest != mapping.definition.digest
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registered(device, mapping, compiled_mapping=changed).compile(device, intent, {"value": 30})


def test_default_has_no_production_maps_or_target_fallback(device):
    device, mapping = fixture_mapping(device)
    with pytest.raises(SafetyError, match="intent_mapping_unknown"):
        compile_goodwe(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})
    with pytest.raises(SafetyError, match="target_unavailable"):
        NumericCompiler([mapping])(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})
    for target in (None, {}, ParameterTarget("", "unknown")):
        with pytest.raises(SafetyError):
            compiler_for(mapping, lambda _: target)(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})


@pytest.mark.parametrize("digest", [None, "", True, "not-a-digest", "A" * 64])
def test_malformed_compiler_pin_cannot_match_absent_acceptance(device, digest):
    device, mapping = fixture_mapping(device)
    registry = registered(device, mapping, accepted=False)
    registry.require("GoodWe").compile_intent.definition_digest = lambda *_: digest
    with pytest.raises(SafetyError, match="control_compilation_definition_mismatch"):
        registry.compile(device, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})


async def test_shared_engine_uses_compiler_but_does_not_promote_envelope_success(store, device, operator):
    from test_control import settle
    from test_goodwe_control_transport import envelope, make, reply

    from solar_fleet.adapters.goodwe_control import PARAMETER_WRITE
    from solar_fleet.control import CommandEngine
    from solar_fleet.domain import Configuration, utcnow

    device, mapping = fixture_mapping(device)
    registry = registered(device, mapping)
    seen = []
    adapter = make(lambda r: seen.append(r.url.path) or (envelope(None) if r.url.path == PARAMETER_WRITE else reply(r)))
    adapter.plant_ids = {device.site_id}
    adapter.device_routes = {device.vendor_id: (device.site_id, "INVERTER")}
    field = "immediate_charge_end_soc_pct"

    async def configuration(_):
        # Isolated readback fixture only. Production SEMS+ freshness is unknown.
        return Configuration(values={field: 20}, device_timestamp=utcnow(), freshness_verified=True)

    adapter.configuration = configuration
    engine = CommandEngine(store, lambda _: device, lambda _: adapter, registry.profiles.resolve,
        lambda _: operator, writes_enabled=True, timeout_seconds=2, compiler=registry.compile)
    try:
        plan = await engine.preview(operator, device.id, "SET_IMMEDIATE_CHARGE_END_SOC", {"value": 30})
        assert plan.expected == {field: 30}
        await engine.confirm(operator, plan.id, plan.digest, "synthetic-numeric-map")
        await settle(engine)
        assert store.command(plan.id)["status"] == "TIMEOUT"
        assert store.command(plan.id)["error"] == "vendor_missing_order_outcome_unknown"
        await engine.confirm(operator, plan.id, plan.digest, "synthetic-numeric-map")
        await settle(engine)
        assert seen.count(PARAMETER_WRITE) == 1
        assert store.verify_audit()
    finally:
        await engine.close()
        await adapter.close()
