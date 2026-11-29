"""Reusable definitions and device-scoped acceptance; synthetic contracts only."""

from datetime import timedelta

import pytest
from test_capability_profiles import profile_for
from test_control import Simulator, settle

from solar_fleet.capability_profiles import ControlBinding, ControlDefinition, ProfileRegistry
from solar_fleet.control import CommandEngine
from solar_fleet.domain import DeviceIdentity, Role, SafetyError, VendorCall, utcnow
from solar_fleet.integration import IntegrationPlugin, IntegrationRegistry

PIN = {"vendor": "SIMULATOR", "adapter_version": "test.1"}


def definition_for(device):
    data = profile_for(device).model_dump(exclude={"acceptance"})
    return ControlDefinition.model_validate({**data, "id": "shared-fixture"})


def binding_for(device, definition, id="binding-1"):
    return ControlBinding(id=id, version="1", definition_id=definition.id,
                          definition_version=definition.version, definition_digest=definition.digest,
                          acceptance=profile_for(device).acceptance)


def two_devices(device):
    return device, device.model_copy(update={"id": "second", "vendor_id": "second-sn"})


def reusable(device):
    registry = ProfileRegistry()
    definition = definition_for(device)
    registry.register_definition(definition, **PIN)
    registry.bind(binding_for(device, definition), **PIN)
    return registry, definition


def test_definition_alone_grants_nothing_and_bindings_share_one_contract(device):
    registry = ProfileRegistry()
    definition = definition_for(device)
    registry.register_definition(definition, **PIN)
    assert registry.resolve(device, "SET_RESERVE_SOC") is None
    for index, target in enumerate(two_devices(device)):
        registry.bind(binding_for(target, definition, f"b{index}"), **PIN)
        result = registry.resolve(target, "SET_RESERVE_SOC")
        assert result.state == "VERIFIED" and result.profile_id == f"b{index}"
    assert registry.counts() == {"definitions": 1, "bindings": 2}


def test_legacy_profiles_intern_without_changing_public_identity(device):
    registry = ProfileRegistry()
    for index, target in enumerate(two_devices(device)):
        registry.register(profile_for(target, id=f"legacy-{index}"), **PIN)
        cap = registry.resolve(target, "SET_RESERVE_SOC")
        assert cap.profile_id == f"legacy-{index}"
        assert cap.profile_version == "1"
        assert registry.candidates(target)[0].matches(target)
    assert registry.counts() == {"definitions": 1, "bindings": 2}


@pytest.mark.parametrize("field,value", [
    ("id", "different"), ("vendor_id", "different"), ("integration_id", "different"),
])
def test_reuse_keeps_device_and_connection_scope(device, field, value):
    registry, _ = reusable(device)
    assert registry.resolve(device.model_copy(update={field: value}), "SET_RESERVE_SOC") is None


@pytest.mark.parametrize("field", list(DeviceIdentity.model_fields))
def test_reuse_does_not_widen_any_identity_field(device, field):
    registry, _ = reusable(device)
    other = device.model_copy(update={"identity": device.identity.model_copy(update={field: "changed"})})
    assert registry.resolve(other, "SET_RESERVE_SOC") is None


def test_binding_and_definition_revocation_have_distinct_scope(device):
    registry, definition = reusable(device)
    other = two_devices(device)[1]
    registry.bind(binding_for(other, definition, "binding-2"), **PIN)
    registry.revoke("binding-1")
    assert registry.resolve(device, "SET_RESERVE_SOC").reason == "control_profile_revoked"
    assert registry.resolve(other, "SET_RESERVE_SOC").state == "VERIFIED"
    registry.revoke_definition(definition.id, definition.version)
    assert registry.resolve(other, "SET_RESERVE_SOC").reason == "control_definition_revoked"
    with pytest.raises(SafetyError):
        registry.revoke_definition("missing", "1")


def test_definition_upgrade_never_migrates_existing_acceptance(device):
    registry, old = reusable(device)
    updated = old.model_copy(deep=True, update={"version": "2"})
    updated.contracts[0].constraints["value"].max = 80
    registry.register_definition(updated, **PIN)
    assert registry.resolve(device, "SET_RESERVE_SOC").constraints["value"].max == 90
    wrong = binding_for(two_devices(device)[1], old, "new")
    wrong.definition_version = "2"
    with pytest.raises(ValueError, match="digest_mismatch"):
        registry.bind(wrong, **PIN)
    assert registry.counts() == {"definitions": 2, "bindings": 1}


@pytest.mark.parametrize("change,reason", [
    ({"definition_id": "missing"}, "not_found"),
    ({"definition_version": "missing"}, "not_found"),
    ({"definition_digest": "0" * 64}, "digest_mismatch"),
])
def test_bad_binding_cannot_partially_register(device, change, reason):
    registry, definition = reusable(device)
    binding = binding_for(two_devices(device)[1], definition, "new").model_copy(update=change)
    with pytest.raises(ValueError, match=reason):
        registry.bind(binding, **PIN)
    assert registry.counts() == {"definitions": 1, "bindings": 1}


def test_owned_snapshots_cannot_be_mutated_via_inputs_views_or_capability(device):
    registry, definition = reusable(device)
    definition.contracts[0].constraints["value"].max = 100
    candidate = registry.candidates(device)[0]
    candidate.contracts[0].constraints["value"].max = 100
    candidate.acceptance.expires_at = utcnow() + timedelta(days=100)
    cap = registry.resolve(device, "SET_RESERVE_SOC")
    cap.constraints["value"].max = 100
    cap.readback_fields.append("injected")
    cap.evidence_ids.append("injected")
    assert registry.resolve(device, "SET_RESERVE_SOC").constraints["value"].max == 90
    assert registry.resolve(device, "SET_RESERVE_SOC").readback_fields == ["reserve"]
    assert "injected" not in registry.resolve(device, "SET_RESERVE_SOC").evidence_ids
    assert registry.resolve(device, "SET_RESERVE_SOC", now=utcnow() + timedelta(days=2)).state == "UNKNOWN"


def plugin(definition, bindings):
    return IntegrationPlugin(id="SIMULATOR", version="test.1", factory=lambda *a, **kw: None,
                             plant=lambda x: None, device=lambda x: None, measurement=lambda x: None,
                             namespace="fixture", evidence_ids=("FIXTURE",), authentication="FIXTURE",
                             control_definitions=(definition,), control_bindings=tuple(bindings))


def test_plugin_registration_is_atomic_and_preserves_revocations(device):
    registry, old = reusable(device)
    registry.revoke("binding-1")
    integrations = IntegrationRegistry(profiles=registry)
    definition = old.model_copy(update={"id": "new-def"})
    valid = binding_for(two_devices(device)[1], definition, "b2")
    bad = valid.model_copy(update={"id": "b3", "definition_digest": "0" * 64})
    with pytest.raises(ValueError, match="digest_mismatch"):
        integrations.register(plugin(definition, [valid, bad]))
    assert integrations.find("SIMULATOR") is None
    assert integrations.profiles.counts() == {"definitions": 1, "bindings": 1}
    integrations.register(plugin(definition, [valid]))
    assert integrations.profiles.resolve(device, "SET_RESERVE_SOC").reason == "control_profile_revoked"
    assert integrations.profiles.resolve(two_devices(device)[1], "SET_RESERVE_SOC").state == "VERIFIED"
    # Staged dictionaries do not add registrations to the original registry.
    assert registry.counts() == {"definitions": 1, "bindings": 1}


def test_duplicate_and_cross_vendor_contracts_rejected(device):
    registry, definition = reusable(device)
    with pytest.raises(ValueError, match="duplicate_control_definition"):
        registry.register_definition(definition, **PIN)
    with pytest.raises(ValueError, match="adapter_version_mismatch"):
        registry.bind(binding_for(device, definition, "b2"), vendor="OTHER", adapter_version="test.1")
    with pytest.raises(ValueError, match="adapter_version_mismatch"):
        registry.bind(binding_for(device, definition, "b2"), vendor="SIMULATOR", adapter_version="test.2")


def test_ambiguous_reusable_bindings_and_expired_acceptance_remain_locked(device):
    registry, definition = reusable(device)
    registry.bind(binding_for(device, definition, "duplicate-target"), **PIN)
    assert registry.resolve(device, "SET_RESERVE_SOC").reason == "ambiguous_control_profile"
    registry, _ = reusable(device)
    assert registry.resolve(device, "SET_RESERVE_SOC", now=utcnow() + timedelta(days=2)).state == "UNKNOWN"
    assert registry.resolve(device, "SET_RESERVE_SOC", now=utcnow() - timedelta(days=2)).state == "UNKNOWN"


def test_constructed_invalid_acceptance_is_revalidated(device):
    registry, definition = reusable(device)
    invalid = binding_for(two_devices(device)[1], definition, "invalid")
    invalid.acceptance = invalid.acceptance.model_copy(update={"readback_verified": False})
    with pytest.raises(ValueError):
        registry.bind(invalid, **PIN)
    assert registry.counts() == {"definitions": 1, "bindings": 1}


def test_ten_thousand_bindings_do_not_scan_unrelated_devices(device):
    registry, definition = reusable(device)
    template = binding_for(device, definition)
    for index in range(1, 10000):
        acceptance = template.acceptance.model_copy(update={
            "device_id": f"fixture-{index}", "vendor_device_id": f"sn-{index}"})
        registry.bind(template.model_copy(update={"id": f"b-{index}", "acceptance": acceptance}), **PIN)
    assert registry.counts() == {"definitions": 1, "bindings": 10000}

    class IndexedOnly(dict):
        def values(self):
            pytest.fail("Full-fleet scan during a single device lookup")

        def items(self):
            pytest.fail("Full-fleet scan during a single device lookup")

        def __iter__(self):
            pytest.fail("Full-fleet scan during a single device lookup")

    registry._bindings = IndexedOnly(registry._bindings)
    registry._definitions = IndexedOnly(registry._definitions)
    target = device.model_copy(update={"id": "fixture-9999", "vendor_id": "sn-9999"})
    assert registry.resolve(target, "SET_RESERVE_SOC").state == "VERIFIED"
    assert len(registry.candidates(target)) == 1
    assert len(registry.explain(target)) == 1


@pytest.mark.parametrize("revoked", [False, True])
async def test_engine_executes_shared_contract_and_rechecks_revocation(store, device, operator, revoked):
    registry = ProfileRegistry()
    definition = definition_for(device)
    definition.contracts[0].required_role = Role.OPERATOR
    definition.contracts[0].readback_fields = ["maxChargeCurrent"]
    registry.register_definition(definition, **PIN)
    registry.bind(binding_for(device, definition), **PIN)
    sim = Simulator()
    engine = CommandEngine(store, lambda _: device, lambda _: sim, registry.resolve,
                           lambda _: operator, writes_enabled=True, poll_seconds=.001, timeout_seconds=.25,
                           compiler=lambda d, i, p: ([VendorCall(path="/fixture", body=p)],
                                                     {"maxChargeCurrent": p["value"]}))
    plan = await engine.preview(operator, device.id, "SET_RESERVE_SOC", {"value": 30})
    if revoked:
        registry.revoke_definition(definition.id, definition.version)
        with pytest.raises(SafetyError, match="capability_or_parameter_unverified"):
            await engine.confirm(operator, plan.id, plan.digest, "fixture-shared-contract")
    else:
        await engine.confirm(operator, plan.id, plan.digest, "fixture-shared-contract")
    await settle(engine)
    assert sim.sent == (0 if revoked else 1)
    if not revoked:
        assert store.command(plan.id)["status"] == "VERIFIED"
    assert store.verify_audit()
