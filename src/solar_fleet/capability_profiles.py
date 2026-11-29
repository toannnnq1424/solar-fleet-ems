"""Commissioned control contracts, installed with adapter code, never promoted by a UI flag.

An acceptance is tied to one connection and physical device. Sharing a model is not
proof that another account has write grants or that its logger has the same semantics.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator, model_validator

from .domain import Capability, Constraint, Device, DeviceIdentity, Model, Role, SafetyError, utcnow


class AcceptanceRecord(Model):
    id: str = Field(min_length=1, max_length=160)
    device_id: str = Field(min_length=1)
    integration_id: str = Field(min_length=1)
    vendor_device_id: str = Field(min_length=1)
    tested_by: str = Field(min_length=1)
    reviewed_by: str = Field(min_length=1)
    accepted_at: datetime
    expires_at: datetime
    evidence_ids: list[str] = Field(min_length=1)
    evidence_grade: Literal["A", "B"]
    test_artifact_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    write_grant_verified: Literal[True]
    readback_verified: Literal[True]

    @field_validator("accepted_at", "expires_at")
    @classmethod
    def timezone_required(cls, value):
        if value.tzinfo is None:
            raise ValueError("acceptance_timezone_required")
        return value

    @model_validator(mode="after")
    def chronology(self):
        if self.tested_by == self.reviewed_by:
            raise ValueError("independent_acceptance_review_required")
        if self.expires_at <= self.accepted_at:
            raise ValueError("acceptance_expiry_invalid")
        return self


class IntentContract(Model):
    intent: str = Field(pattern=r"^[A-Z][A-Z0-9_]{1,99}$")
    semantics: Literal["exact", "equivalent", "partial", "unsupported"] = "exact"
    explanation_vi: str = Field(min_length=1, max_length=2000)
    explanation_en: str = Field(min_length=1, max_length=2000)
    constraints: dict[str, Constraint]
    readback_fields: list[str] = Field(default_factory=list)
    required_role: Role = Role.INSTALLER
    required_permission: str | None = None
    group: Literal["basic", "battery", "tou", "meter", "export", "generator", "grid", "advanced", "native"]

    @model_validator(mode="after")
    def complete(self):
        if self.required_role not in {Role.OPERATOR, Role.INSTALLER, Role.ENGINEER}:
            raise ValueError("technical_control_role_required")
        if self.group in {"grid", "native"} and not self.required_permission:
            raise ValueError("sensitive_native_permission_required")
        if self.semantics == "exact" and (not self.readback_fields or not self.constraints):
            raise ValueError("exact_contract_schema_and_readback_required")
        if len(set(self.readback_fields)) != len(self.readback_fields):
            raise ValueError("duplicate_readback_field")
        for constraint in self.constraints.values():
            if constraint.json_schema is not None:
                from jsonschema import Draft7Validator

                Draft7Validator.check_schema(constraint.json_schema)

                # References may not resolve arbitrary URLs during command validation.
                def check(value):
                    if isinstance(value, dict):
                        if "$ref" in value and not str(value["$ref"]).startswith("#/"):
                            raise ValueError("external_schema_reference_forbidden")
                        for item in value.values():
                            check(item)
                    elif isinstance(value, list):
                        for item in value:
                            check(item)

                check(constraint.json_schema)
            elif constraint.enum is not None:
                if not constraint.enum:
                    raise ValueError("empty_parameter_enum")
            elif constraint.min is None or constraint.max is None or constraint.min > constraint.max:
                raise ValueError("commissioned_parameter_range_required")
            elif not constraint.unit or (constraint.step is not None and constraint.step <= 0):
                raise ValueError("commissioned_unit_and_step_required")
        return self


class ControlDefinition(Model):
    """Versioned, reusable compatibility contract; grants no device access."""
    id: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=1, max_length=80)
    adapter_version: str = Field(min_length=1)
    vendor_api_version: str = Field(min_length=1)
    identity: DeviceIdentity
    transport: str = Field(min_length=1)
    contracts: list[IntentContract] = Field(min_length=1)
    # Optional pin for adapter-specific wire mappings. Included in the shared
    # definition digest so changing addresses also invalidates old acceptance.
    compilation_digest: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")

    @model_validator(mode="after")
    def exact_identity(self):
        for key in (
            "vendor",
            "model",
            "logger_model",
            "firmware",
            "protocol_version",
            "account_type",
            "privilege",
            "region",
        ):
            value = getattr(self.identity, key)
            if not value or value.strip().upper() in {"*", "UNKNOWN", "ANY"}:
                raise ValueError("exact_profile_identity_required")
        if len({c.intent for c in self.contracts}) != len(self.contracts):
            raise ValueError("duplicate_profile_intent")
        return self

    @property
    def digest(self) -> str:
        encoded = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(encoded.encode()).hexdigest()


class ControlBinding(Model):
    """Per-device acceptance pinned to the exact shared definition contents."""

    id: str = Field(min_length=1, max_length=160)
    version: str = Field(min_length=1, max_length=80)
    definition_id: str = Field(min_length=1, max_length=160)
    definition_version: str = Field(min_length=1, max_length=80)
    definition_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    acceptance: AcceptanceRecord


class ControlProfile(ControlDefinition):
    """Backward-compatible packaged profile and defensive resolved view."""

    acceptance: AcceptanceRecord

    def matches(self, device: Device) -> bool:
        return (
            device.identity == self.identity
            and device.id == self.acceptance.device_id
            and device.integration_id == self.acceptance.integration_id
            and device.vendor_id == self.acceptance.vendor_device_id
        )


@dataclass
class ProfileRegistry:
    _definitions: dict[tuple[str, str], ControlDefinition] = field(default_factory=dict)
    _bindings: dict[str, ControlBinding] = field(default_factory=dict)
    _by_device: dict[tuple[str, str, str], tuple[str, ...]] = field(default_factory=dict)
    _revoked: set[str] = field(default_factory=set)
    _revoked_definitions: set[tuple[str, str]] = field(default_factory=set)

    def fork(self) -> ProfileRegistry:
        """Stage atomically; owned snapshots are never exposed or mutated."""
        return ProfileRegistry(dict(self._definitions), dict(self._bindings), dict(self._by_device),
                               set(self._revoked), set(self._revoked_definitions))

    def counts(self) -> dict[str, int]:
        return {"definitions": len(self._definitions), "bindings": len(self._bindings)}

    def register_definition(self, definition: ControlDefinition, *, vendor: str, adapter_version: str):
        definition = ControlDefinition.model_validate(definition.model_dump(mode="json"))
        key = (definition.id, definition.version)
        if key in self._definitions:
            raise ValueError("duplicate_control_definition")
        if definition.identity.vendor != vendor or definition.adapter_version != adapter_version:
            raise ValueError("profile_adapter_version_mismatch")
        self._definitions[key] = definition

    def bind(self, binding: ControlBinding, *, vendor: str, adapter_version: str):
        binding = ControlBinding.model_validate(binding.model_dump(mode="json"))
        if binding.id in self._bindings:
            raise ValueError("duplicate_control_profile")
        definition = self._definitions.get((binding.definition_id, binding.definition_version))
        if definition is None:
            raise ValueError("control_definition_not_found")
        if definition.identity.vendor != vendor or definition.adapter_version != adapter_version:
            raise ValueError("profile_adapter_version_mismatch")
        if definition.digest != binding.definition_digest:
            raise ValueError("control_definition_digest_mismatch")
        acceptance = binding.acceptance
        key = (acceptance.device_id, acceptance.integration_id, acceptance.vendor_device_id)
        self._bindings[binding.id] = binding
        self._by_device[key] = (*self._by_device.get(key, ()), binding.id)

    def register(self, profile: ControlProfile, *, vendor: str, adapter_version: str):
        """Import legacy profile without duplicating its contract per serial."""
        profile = ControlProfile.model_validate(profile.model_dump(mode="json"))
        if profile.id in self._bindings:
            raise ValueError("duplicate_control_profile")
        if profile.identity.vendor != vendor or profile.adapter_version != adapter_version:
            raise ValueError("profile_adapter_version_mismatch")
        payload = profile.model_dump(mode="json", exclude={"id", "acceptance"})
        fingerprint = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        definition = ControlDefinition(id=f"legacy-{fingerprint}", **payload)
        key = (definition.id, definition.version)
        binding = ControlBinding(
            id=profile.id, version=profile.version, definition_id=definition.id,
            definition_version=definition.version, definition_digest=definition.digest,
            acceptance=profile.acceptance,
        )
        if key in self._definitions and self._definitions[key] != definition:
            raise ValueError("control_definition_conflict")
        self._definitions.setdefault(key, definition)
        self.bind(binding, vendor=vendor, adapter_version=adapter_version)

    def revoke(self, profile_id: str):
        if profile_id not in self._bindings:
            raise SafetyError("control_profile_not_found")
        self._revoked.add(profile_id)

    def revoke_definition(self, definition_id: str, version: str):
        key = (definition_id, version)
        if key not in self._definitions:
            raise SafetyError("control_definition_not_found")
        self._revoked_definitions.add(key)

    def _candidates(self, device: Device):
        key = (device.id, device.integration_id, device.vendor_id)
        for binding_id in self._by_device.get(key, ()):
            binding = self._bindings[binding_id]
            definition = self._definitions[(binding.definition_id, binding.definition_version)]
            if device.identity == definition.identity:
                yield binding, definition

    def candidates(self, device: Device):
        # Compatibility views cannot mutate registered contracts or acceptances.
        return [ControlProfile.model_validate({**definition.model_dump(mode="json"),
                    "id": binding.id, "version": binding.version,
                    "acceptance": binding.acceptance.model_dump(mode="json")})
                for binding, definition in self._candidates(device)]

    def resolve(self, device: Device, intent: str, *, now=None) -> Capability | None:
        now = now or utcnow()
        matches = [(b, d, c) for b, d in self._candidates(device) for c in d.contracts if c.intent == intent]
        if not matches:
            return None
        if len(matches) != 1:
            return Capability(
                intent=intent,
                identity=device.identity,
                semantic_match="requires_manual_configuration",
                transport="UNKNOWN",
                reason="ambiguous_control_profile",
            )
        binding, definition, contract = matches[0]
        acceptance = binding.acceptance
        reason = "commissioned_exact_contract"
        active = True
        if binding.id in self._revoked:
            active, reason = False, "control_profile_revoked"
        elif (definition.id, definition.version) in self._revoked_definitions:
            active, reason = False, "control_definition_revoked"
        elif not acceptance.accepted_at <= now < acceptance.expires_at:
            active, reason = False, "control_acceptance_expired_or_future"
        elif contract.semantics != "exact":
            active, reason = False, "non_exact_mapping_requires_explicit_policy"
        return Capability(
            intent=intent,
            state="VERIFIED"
            if active
            else "UNSUPPORTED"
            if contract.semantics == "unsupported"
            else "UNKNOWN",
            identity=device.identity.model_copy(deep=True),
            semantic_match="exact"
            if contract.semantics == "exact"
            else "unsupported"
            if contract.semantics == "unsupported"
            else "approximate",
            evidence_ids=list(acceptance.evidence_ids),
            evidence_grade=acceptance.evidence_grade,
            constraints={k: v.model_copy(deep=True) for k, v in contract.constraints.items()},
            required_role=contract.required_role,
            required_permission=contract.required_permission,
            hardware_verified=active,
            transport=definition.transport,
            reason=reason,
            readback_fields=list(contract.readback_fields),
            adapter_version=definition.adapter_version,
            vendor_api_version=definition.vendor_api_version,
            last_verified_date=acceptance.accepted_at.isoformat(),
            profile_id=binding.id,
            profile_version=binding.version,
            acceptance_id=acceptance.id,
            acceptance_expires_at=acceptance.expires_at,
        )

    def definition_digest_for(self, device: Device, intent: str) -> str | None:
        """Exact active accepted definition, without exposing mutable internals."""
        capability = self.resolve(device, intent)
        if capability is None or capability.state != "VERIFIED":
            return None
        binding = self._bindings[capability.profile_id]
        return self._definitions[(binding.definition_id, binding.definition_version)].digest

    def explain(self, device: Device):
        rows = []
        for profile in self.candidates(device):
            for contract in profile.contracts:
                cap = self.resolve(device, contract.intent)
                rows.append(
                    {
                        "profile_id": profile.id,
                        "profile_version": profile.version,
                        "intent": contract.intent,
                        "group": contract.group,
                        "semantics": contract.semantics,
                        "explanation": {"vi": contract.explanation_vi, "en": contract.explanation_en},
                        "state": cap.state,
                        "reason": cap.reason,
                        "acceptance_id": profile.acceptance.id,
                        "expires_at": profile.acceptance.expires_at.isoformat(),
                        "evidence_ids": profile.acceptance.evidence_ids,
                    }
                )
        return rows
