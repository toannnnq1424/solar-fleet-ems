"""Internal, opt-in commissioning authority; never hardware acceptance.

Trusted composition code must review the exact compiler AND native acquisition /
delivery producers before constructing a TrialContract. Merely having
methods, HTTP success or a UI observation does not establish that review. No
production contract or HTTP grant endpoint is installed here.

Authority is process-local. Durable records only consume the two dispatch budgets
and reserve the device, including after restart. They cannot recreate authority.

Recovery limit: expiry never releases a reservation. A claimed phase retains it
after FAILED, CANCELLED or TIMEOUT, even when no wire dispatch was proved.
Restart loses live authority and cannot resume a trial. cancel_unclaimed() is a
trusted administrative, local-only closure API, including after expiry/restart.
It checks current account/site authority and reservation ownership atomically,
and records the supplied review references and decision. These references are
administrative attestations, never delivery or restoration proof. Claimed phases,
dispatch evidence and incomplete records return RECOVERY_REQUIRED; a closed flag
alone cannot authorize release. No replay or automatic restoration is provided.
Only verified explicit restoration closes a claimed trial. Within the issuing
process, revoke() may also close a truly unused grant. Closure is not restoration.

Neither a grant, a phase result nor closure registers an acceptance, changes a
capability to VERIFIED, or sets hardware_verified. Default production composition
continues to install no trial service or reviewed GoodWe producer.
"""

from __future__ import annotations

import hashlib
import inspect
import json
import math
import re
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from typing import Any, Literal

from .capability_profiles import ControlDefinition
from .configuration_acquisition import (
    AcquisitionPolicy,
    ReadbackBound,
    configuration_binding_digest,
    observation_audit,
    verified_configuration,
)
from .control_receipts import call_digest, recorded_receipts, validate_cloud_confirmation
from .domain import (
    Capability,
    CommandPlan,
    CommandPurpose,
    Device,
    Principal,
    Role,
    SafetyError,
    VendorCall,
    utcnow,
)
from .integration import DefinitionPinnedCompiler
from .security import authorize_control, authorize_site_write, principal

TRIAL_PURPOSES = {CommandPurpose.COMMISSIONING_FORWARD, CommandPurpose.COMMISSIONING_RESTORE}
MAX_TRIAL_SECONDS = 600
SYNCHRONOUS = "SYNCHRONOUS"
CORRELATED_CLOUD_ORDER = "CORRELATED_CLOUD_ORDER_V1"
_ROW_KEYS = {"grant", "forward", "restore", "forward_dispatched", "restore_dispatched", "revoked", "closed"}


def _json(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _numeric(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def same_account_authority(current: Principal, expected: Principal) -> bool:
    """Compare account authority; session revisions belong to the caller guard.

    Preserve role, permissions, site scope and its private CONTROL subset. A
    session_user snapshot has a session revision while principal() has none;
    that difference alone is not an account-authority change.
    """
    return (current.model_dump(mode="json") == expected.model_dump(mode="json")
        and current._authority_revision == expected._authority_revision
        and current._control_site_ids == expected._control_site_ids)


def _bounded_decimal_delta(baseline, target, maximum):
    """Exact decimal-input bound, with enough precision for subnormal values.

    No epsilon: a representable value beyond the reviewed maximum still fails.
    Derive precision from the entire exponent span so the Decimal context cannot
    round a very small overshoot away when subtracting unlike magnitudes.
    """
    values = [Decimal(str(v)) for v in (baseline, target, maximum)]
    with localcontext() as context:
        context.prec = max(28, max(v.adjusted() for v in values)
            - min(v.as_tuple().exponent for v in values) + 2)
        return Decimal(0) < abs(values[1] - values[0]) <= values[2]


def _same_observation(actual, expected):
    """Exact values, allowing numeric representation but never boolean coercion."""
    if _numeric(expected):
        return _numeric(actual) and actual == expected
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(_same_observation(actual[k], v) for k, v in expected.items())
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(_same_observation(a, e) for a, e in zip(actual, expected))
    return actual == expected


@dataclass(frozen=True)
class TrialContract:
    """An explicit trusted-code review decision, not deserializable grant data.

    Only one numeric setter and at most one reviewed step are eligible. The
    supplied adapter must already implement correlated uncached acquisitions
    and produce validated SynchronousReceipt replies by default. Cloud delivery
    requires an explicit CORRELATED_CLOUD_ORDER_V1 mode and reviewed contract ID;
    its pinned order parser must validate native correlation and produce a
    CloudOrderReceipt. Neither path permits hidden write retries. The service
    pins its actual producer methods, policy shape and
    compiler. acquisition_policy supplies the reviewed contract/fields/semantics;
    its seed device ID/binding are not reusable authority. The policy reader must
    bind every selected device dynamically, while preserving that reviewed shape.
    """

    definition: ControlDefinition
    compiler: DefinitionPinnedCompiler
    adapter: Any
    acquisition_policy: AcquisitionPolicy
    max_delta: float
    delivery_mode: Literal["SYNCHRONOUS", "CORRELATED_CLOUD_ORDER_V1"] = SYNCHRONOUS
    cloud_contract_id: str | None = None


@dataclass(frozen=True)
class TrialGrant:
    id: str
    expires_at: datetime


@dataclass(frozen=True)
class TrialRecovery:
    """A local administrative decision, never evidence of device restoration."""

    trial_id: str
    outcome: Literal["CANCELLED_UNCLAIMED", "RECOVERY_REQUIRED"]
    reason: str


@dataclass(frozen=True)
class _PolicyShape:
    contract_id: str
    field_addresses: tuple[tuple[str, str], ...]
    semantics: str


@dataclass(frozen=True)
class _Reviewed:
    definition_json: str
    compiler: DefinitionPinnedCompiler
    adapter: Any
    policy: _PolicyShape
    max_delta: float
    configuration: Any
    send: Any
    policy_reader: Any
    delivery_mode: str
    cloud_contract_id: str | None
    order: Any

    @property
    def definition(self):
        return ControlDefinition.model_validate_json(self.definition_json)


@dataclass(frozen=True)
class _Live:
    record_json: str
    reviewed: _Reviewed
    deadline: float
    operator: Principal


@dataclass(frozen=True)
class _CloudCompletion:
    plan_digest: str
    binding_digest: str
    request_digest: str
    contract_id: str
    order_id: str
    after: ReadbackBound


class ControlTrials:
    """Inject explicitly into one CommandEngine; empty/default engines stay locked.

    Every delivery mode requires ACQUIRED_TRANSACTION reads. Cloud delivery is
    an explicit trusted-code opt-in; bare ACK/result objects and setter echoes
    cannot replace its correlated terminal receipt or independent acquisition.
    """

    def __init__(self, store, contracts: tuple[TrialContract, ...]):
        self.store = store
        self._contracts: dict[str, _Reviewed] = {}
        self._live: dict[str, _Live] = {}
        self._verifications: dict[str, tuple[str, str]] = {}
        self._cloud_completions: dict[str, _CloudCompletion] = {}
        for contract in contracts:
            definition = ControlDefinition.model_validate_json(contract.definition.model_dump_json())
            if len(definition.contracts) != 1 or definition.compilation_digest is None:
                raise ValueError("trial_single_pinned_definition_required")
            intent = definition.contracts[0]
            if (intent.semantics != "exact" or intent.group not in {"basic", "battery", "export"}
                    or not intent.intent.startswith("SET_") or set(intent.constraints) != {"value"}
                    or len(intent.readback_fields) != 1):
                raise ValueError("trial_numeric_setter_required")
            rule = intent.constraints["value"]
            if (rule.enum is not None or rule.json_schema is not None or not rule.unit
                    or not all(_numeric(v) for v in (rule.min, rule.max, rule.step, contract.max_delta))
                    or not 0 < contract.max_delta <= rule.step < rule.max - rule.min):
                raise ValueError("trial_reviewed_small_delta_required")
            adapter = contract.adapter
            order = getattr(adapter, "order", None)
            if (type(contract.delivery_mode) is not str
                    or contract.delivery_mode not in {SYNCHRONOUS, CORRELATED_CLOUD_ORDER}
                    or (contract.delivery_mode == SYNCHRONOUS and contract.cloud_contract_id is not None)
                    or (contract.delivery_mode == CORRELATED_CLOUD_ORDER
                        and (type(contract.cloud_contract_id) is not str
                            or re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}", contract.cloud_contract_id) is None
                            or not inspect.iscoroutinefunction(order)))):
                raise ValueError("trial_reviewed_delivery_required")
            config = getattr(adapter, "configuration", None)
            send = getattr(adapter, "send", None)
            policy = getattr(adapter, "configuration_acquisition_policy", None)
            if (not isinstance(contract.compiler, DefinitionPinnedCompiler)
                    or not inspect.iscoroutinefunction(config) or not inspect.iscoroutinefunction(send)
                    or not callable(policy) or not isinstance(contract.acquisition_policy, AcquisitionPolicy)):
                raise ValueError("trial_reviewed_producers_required")
            if definition.id in self._contracts:
                raise ValueError("duplicate_trial_contract")
            seed = contract.acquisition_policy
            if (type(seed.field_addresses) is not tuple
                    or any(type(row) is not tuple or len(row) != 2
                        or any(not isinstance(v, str) for v in row) for row in seed.field_addresses)):
                raise ValueError("trial_reviewed_policy_shape_required")
            shape = _PolicyShape(seed.contract_id, seed.field_addresses, seed.semantics)
            self._contracts[definition.id] = _Reviewed(definition.model_dump_json(), contract.compiler,
                adapter, shape, contract.max_delta, config, send, policy,
                contract.delivery_mode, contract.cloud_contract_id,
                order if contract.delivery_mode == CORRELATED_CLOUD_ORDER else None)

    def reviewed(self, contract_id: str, device: Device, adapter) -> _Reviewed:
        reviewed = self._contracts.get(contract_id)
        if reviewed is None:
            raise SafetyError("trial_contract_unavailable")
        definition = reviewed.definition
        if (device.identity != definition.identity or adapter is not reviewed.adapter
                or getattr(adapter, "version", None) != definition.adapter_version
                or getattr(adapter, "configuration", None) != reviewed.configuration
                or getattr(adapter, "send", None) != reviewed.send
                or (reviewed.delivery_mode == CORRELATED_CLOUD_ORDER
                    and getattr(adapter, "order", None) != reviewed.order)
                or getattr(adapter, "configuration_acquisition_policy", None) != reviewed.policy_reader
                or reviewed.policy.semantics != "UNCACHED_DEVICE_TRANSACTION_V1"
                or definition.contracts[0].readback_fields[0] not in dict(reviewed.policy.field_addresses)
                or reviewed.compiler.definition_digest(device, definition.contracts[0].intent) != definition.digest):
            raise SafetyError("trial_reviewed_context_changed")
        policy = reviewed.policy_reader(device)
        if (not isinstance(policy, AcquisitionPolicy)
                or _PolicyShape(policy.contract_id, policy.field_addresses, policy.semantics) != reviewed.policy
                or policy.device_id != device.id
                or policy.binding_digest != configuration_binding_digest(device)):
            raise SafetyError("trial_reviewed_context_changed")
        return reviewed

    @staticmethod
    def candidate(reviewed: _Reviewed) -> Capability:
        definition = reviewed.definition
        contract = definition.contracts[0]
        return Capability(intent=contract.intent, identity=definition.identity, semantic_match="exact",
            constraints=contract.constraints, required_role=contract.required_role,
            required_permission=contract.required_permission, transport=definition.transport,
            readback_fields=contract.readback_fields, adapter_version=definition.adapter_version,
            vendor_api_version=definition.vendor_api_version, reason="commissioning_trial_not_accepted")

    @staticmethod
    def _compile(reviewed, device, value):
        definition = reviewed.definition
        contract = definition.contracts[0]
        try:
            contract.constraints["value"].validate_value(value)
            if not _numeric(value):
                raise ValueError
            calls, expected = reviewed.compiler(device, contract.intent, {"value": value})
            if len(calls) != 1 or _json(expected) != _json({contract.readback_fields[0]: value}):
                raise ValueError
            calls = [VendorCall.model_validate_json(call.model_dump_json()) for call in calls]
            _json([call.model_dump(mode="json") for call in calls])
        except (ValueError, TypeError, OverflowError):
            raise SafetyError("trial_compilation_invalid") from None
        return calls, expected

    def issue(self, contract_id, device, user, adapter, config, *, baseline, target, ttl_seconds, revisions, integration):
        reviewed = self.reviewed(contract_id, device, adapter)
        capability = self.candidate(reviewed)
        authorize_control(user, device.site_id, capability)
        if type(ttl_seconds) is not int or not 1 <= ttl_seconds <= MAX_TRIAL_SECONDS:
            raise SafetyError("trial_expiry_invalid")
        if (not _numeric(baseline) or not _numeric(target)
                or not _bounded_decimal_delta(baseline, target, reviewed.max_delta)):
            raise SafetyError("trial_delta_invalid")
        stamp = verified_configuration(config, device_id=device.id, binding=configuration_binding_digest(device))
        if stamp.kind != "ACQUIRED_TRANSACTION" or stamp.contract_id != reviewed.policy.contract_id:
            raise SafetyError("trial_acquisition_required")
        field = capability.readback_fields[0]
        if not _numeric(config.values.get(field)) or config.values[field] != baseline:
            raise SafetyError("trial_baseline_changed")
        baseline = config.values[field]
        # Validate the original value too: restoration cannot target an invalid
        # cached/default value even when the proposed forward value is in range.
        # Do this before asking the pure compiler to construct either wire call.
        rule = capability.constraints["value"]
        try:
            rule.validate_value(baseline)
        except ValueError:
            raise SafetyError("trial_baseline_outside_reviewed_range") from None
        try:
            rule.validate_value(target)
        except ValueError:
            raise SafetyError("trial_target_outside_reviewed_range") from None
        forward, _ = self._compile(reviewed, device, target)
        restore, _ = self._compile(reviewed, device, baseline)
        now = utcnow()
        grant = TrialGrant(uuid.uuid4().hex, now + timedelta(seconds=ttl_seconds))
        record = {"id": grant.id, "site_id": device.site_id, "device_id": device.id,
            "operator": user.model_dump(mode="json"), "operator_revision": user._authority_revision,
            "binding_digest": configuration_binding_digest(device), "contract_id": contract_id,
            "definition_digest": reviewed.definition.digest, "integration": integration,
            "revisions": revisions, "baseline": config.values, "target": target,
            "forward_calls": [c.model_dump(mode="json") for c in forward],
            "restore_calls": [c.model_dump(mode="json") for c in restore],
            "expires_at": grant.expires_at.isoformat()}
        if reviewed.delivery_mode == CORRELATED_CLOUD_ORDER:
            record.update(delivery_mode=reviewed.delivery_mode, cloud_contract_id=reviewed.cloud_contract_id)
        record_json = _json(record)
        with self.store.transaction():
            active = self.store.get("control_trial_device", device.id)
            if active and not active["closed"]:
                raise SafetyError("device_has_open_trial")
            self.store.put("control_trial", grant.id, {"grant": record, "forward": None, "restore": None,
                "forward_dispatched": False, "restore_dispatched": False, "revoked": False, "closed": False})
            self.store.put("control_trial_device", device.id, {"trial_id": grant.id, "closed": False})
            self.store.audit("control", {"event": "commissioning_trial_issued", "trial_id": grant.id,
                "operator": user.id, "definition_digest": reviewed.definition.digest,
                "observation": observation_audit(stamp)}, device.site_id)
        self._live[grant.id] = _Live(record_json, reviewed, time.monotonic() + ttl_seconds, user.model_copy(deep=True))
        return grant

    def _record(self, trial_id):
        live = self._live.get(trial_id)
        row = self.store.get("control_trial", trial_id) if live else None
        if (not live or not row or row["grant"].get("id") != trial_id
                or _json(row["grant"]) != live.record_json):
            raise SafetyError("trial_authority_unavailable")
        return live, json.loads(live.record_json), row

    def _load(self, trial_id):
        live, record, row = self._record(trial_id)
        if row["revoked"]:
            raise SafetyError("trial_revoked")
        if utcnow() >= datetime.fromisoformat(record["expires_at"]) or time.monotonic() >= live.deadline:
            raise SafetyError("trial_expired")
        return live, record, row

    def _plan_record(self, plan):
        live, record, row = self._load(plan.trial_id)
        phase = self._phase(plan.purpose)
        command = self.store.command(plan.id)
        field = live.reviewed.definition.contracts[0].readback_fields[0]
        value = record["target"] if phase == "forward" else record["baseline"][field]
        if (plan.device_id != record["device_id"] or plan.site_id != record["site_id"]
                or plan.operator_id != record["operator"]["id"] or plan.binding_digest != record["binding_digest"]
                or plan.intent != live.reviewed.definition.contracts[0].intent
                or plan.capability != self.candidate(live.reviewed)
                or _json(plan.parameters) != _json({"value": value})
                or _json(plan.expected) != _json({field: value})
                or _json([c.model_dump(mode="json") for c in plan.calls]) != _json(record[phase + "_calls"])
                or self.store.plan(plan.id) != plan or command is None
                or any(command[key] != getattr(plan, key) for key in ("device_id", "site_id", "operator_id"))
                or command["id"] != plan.id or command["plan_id"] != plan.id):
            raise SafetyError("trial_plan_context_changed")
        return live, record, row

    def expires_at(self, trial_id):
        _, record, _ = self._load(trial_id)
        return datetime.fromisoformat(record["expires_at"])

    @staticmethod
    def _phase(purpose):
        if purpose not in TRIAL_PURPOSES:
            raise SafetyError("trial_purpose_required")
        return "forward" if purpose == CommandPurpose.COMMISSIONING_FORWARD else "restore"

    def request(self, trial_id, purpose):
        live, record, row = self._load(trial_id)
        phase = self._phase(purpose)
        if row["closed"] or row[phase] is not None:
            raise SafetyError("trial_phase_consumed")
        value = record["target"] if phase == "forward" else record["baseline"][live.reviewed.definition.contracts[0].readback_fields[0]]
        return record["device_id"], live.reviewed.definition.contracts[0].intent, {"value": value}

    def validate(self, trial_id, purpose, device, user, adapter, parameters, *, plan_id=None):
        live, record, row = self._load(trial_id)
        phase = self._phase(purpose)
        current_reviewed = self.reviewed(record["contract_id"], device, adapter)
        if (device.id != record["device_id"] or not same_account_authority(user, live.operator)
                or current_reviewed is not live.reviewed
                or configuration_binding_digest(device) != record["binding_digest"]
                or self.store.object_revisions(record["revisions"]) != record["revisions"]
                or self.store.get("integration", device.integration_id) != record["integration"]):
            raise SafetyError("trial_binding_or_authority_changed")
        if row[phase] is not None and row[phase] != plan_id:
            raise SafetyError("trial_phase_consumed")
        if row["closed"] and row[phase] != plan_id:
            raise SafetyError("trial_closed")
        if phase == "restore":
            forward = self.store.command(row["forward"]) if row["forward"] else None
            if not forward or forward["status"] != "VERIFIED":
                raise SafetyError("trial_forward_not_verified")
        field = live.reviewed.definition.contracts[0].readback_fields[0]
        value = record["target"] if phase == "forward" else record["baseline"][field]
        if _json(parameters) != _json({"value": value}):
            raise SafetyError("trial_parameters_changed")
        capability = self.candidate(live.reviewed)
        authorize_control(user, device.site_id, capability)
        return capability

    def compile(self, trial_id, purpose, device, parameters):
        live, record, _ = self._load(trial_id)
        phase = self._phase(purpose)
        calls, expected = self._compile(live.reviewed, device, parameters["value"])
        if _json([c.model_dump(mode="json") for c in calls]) != _json(record[phase + "_calls"]):
            raise SafetyError("trial_compiled_call_changed")
        return calls, expected

    def observe(self, trial_id, purpose, config, device, *, readback=False):
        live, record, _ = self._load(trial_id)
        phase = self._phase(purpose)
        stamp = verified_configuration(config, device_id=device.id, binding=configuration_binding_digest(device))
        if stamp.kind != "ACQUIRED_TRANSACTION" or stamp.contract_id != live.reviewed.policy.contract_id:
            raise SafetyError("trial_acquisition_required")
        values = dict(record["baseline"])
        if (phase == "forward") == readback:
            values[live.reviewed.definition.contracts[0].readback_fields[0]] = record["target"]
        return _same_observation(config.values, values)

    def prepare_verification(self, plan, config, device, after):
        """Arm one completion only from the execution pipeline's real proof.

        This token is never persisted or reconstructed by generic reconciliation.
        It does not grant acceptance or relax TIMEOUT quarantine after restart.
        """
        live, record, row = self._plan_record(plan)
        phase = self._phase(plan.purpose)
        stamp = verified_configuration(config, device_id=device.id,
            binding=configuration_binding_digest(device), after=after)
        receipts = recorded_receipts(self.store, plan)
        if (row[phase] != plan.id or not row[phase + "_dispatched"] or stamp.kind != "ACQUIRED_TRANSACTION"
                or not self.observe(plan.trial_id, plan.purpose, config, device, readback=True)
                or record[phase + "_calls"] != [call.model_dump(mode="json") for call in plan.calls]):
            raise SafetyError("trial_internal_verification_required")
        if live.reviewed.delivery_mode == SYNCHRONOUS:
            if len(receipts) != 1 or receipts[0].confirmed_at > after.at:
                raise SafetyError("trial_internal_verification_required")
        else:
            completion = self._cloud_completions.get(plan.id)
            command = self.store.command(plan.id)
            if (receipts or completion is None or completion.after is not after
                    or completion.plan_digest != plan.digest or completion.binding_digest != plan.binding_digest
                    or completion.request_digest != call_digest(plan.calls[0])
                    or completion.contract_id != live.reviewed.cloud_contract_id
                    or json.loads(command["order_ids"]) != [completion.order_id]):
                raise SafetyError("trial_internal_verification_required")
        self._verifications[plan.id] = (plan.digest, _json({key: config.values[key] for key in plan.expected}))

    def consume_verification(self, plan, readback):
        self._plan_record(plan)
        proof = self._verifications.pop(plan.id, None)
        if proof != (plan.digest, _json(readback)):
            raise SafetyError("trial_internal_verification_required")
        self._cloud_completions.pop(plan.id, None)

    def delivery(self, plan):
        """Pinned mode for this claimed phase, never inferred from an ACK."""
        live, _, _ = self._plan_record(plan)
        return live.reviewed.delivery_mode, live.reviewed.cloud_contract_id

    def confirm_cloud_delivery(self, plan, index, receipt, *, dispatch_started, poll_started, completed):
        """Engine-only completion token; neither the audit nor JSON can restore it."""
        live, _, row = self._plan_record(plan)
        phase = self._phase(plan.purpose)
        command = self.store.command(plan.id)
        if (live.reviewed.delivery_mode != CORRELATED_CLOUD_ORDER or type(index) is not int or index != 0
                or len(plan.calls) != 1 or row[phase] != plan.id or not row[phase + "_dispatched"]
                or plan.id in self._cloud_completions or command["status"] != "WAITING_DEVICE"):
            raise SafetyError("trial_internal_verification_required")
        # The engine has already frozen and persisted the submission's reference.
        try:
            orders = json.loads(command["order_ids"])
            if type(orders) is not list or len(orders) != 1 or type(orders[0]) is not str:
                raise ValueError
        except (ValueError, TypeError):
            raise SafetyError("trial_internal_verification_required") from None
        receipt = validate_cloud_confirmation(receipt, call=plan.calls[index], binding_digest=plan.binding_digest,
            contract_id=live.reviewed.cloud_contract_id, order_id=orders[0], dispatch_started=dispatch_started,
            poll_started=poll_started, completed=completed)
        self.store.audit("control", {"event": "cloud_order_confirmed", "command_id": plan.id,
            "trial_id": plan.trial_id, "call_index": index, "contract_id": receipt.contract_id,
            "order_id": receipt.order_id, "request_digest": receipt.request_digest,
            "binding_digest": receipt.binding_digest, "plan_digest": plan.digest,
            "delivery_mode": CORRELATED_CLOUD_ORDER, "observed_at": receipt.bound.at.isoformat(),
            "readback_after": completed.at.isoformat()}, plan.site_id)
        self._cloud_completions[plan.id] = _CloudCompletion(plan.digest, plan.binding_digest,
            receipt.request_digest, receipt.contract_id, receipt.order_id, completed)

    def discard_verification(self, plan):
        """End-of-execution cleanup; unknown outcomes cannot retain live proof."""
        self._cloud_completions.pop(plan.id, None)
        self._verifications.pop(plan.id, None)

    def claim(self, plan: CommandPlan):
        _, _, row = self._plan_record(plan)
        phase = self._phase(plan.purpose)
        if row[phase] is not None:
            raise SafetyError("trial_phase_consumed")
        row[phase] = plan.id
        self.store.put("control_trial", plan.trial_id, row)

    def dispatch(self, plan):
        """Consume an attempt budget; the durable flag is not delivery proof."""
        with self.store.transaction():
            _, _, row = self._plan_record(plan)
            phase = self._phase(plan.purpose)
            if row[phase] != plan.id or row[phase + "_dispatched"]:
                raise SafetyError("trial_dispatch_consumed")
            row[phase + "_dispatched"] = True
            self.store.put("control_trial", plan.trial_id, row)

    def completed(self, plan):
        if plan.purpose != CommandPurpose.COMMISSIONING_RESTORE:
            return
        _, record, row = self._plan_record(plan)
        if row["restore"] != plan.id or self.store.command(plan.id)["status"] != "VERIFIED":
            raise SafetyError("trial_restore_not_verified")
        row["closed"] = True
        self.store.put("control_trial", plan.trial_id, row)
        self.store.put("control_trial_device", record["device_id"], {"trial_id": plan.trial_id, "closed": True})
        self.store.audit("control", {"event": "commissioning_trial_restored", "trial_id": plan.trial_id,
            "command_id": plan.id, "operator": plan.operator_id}, plan.site_id)

    def _unclaimed_blocker(self, trial_id, row):
        """Check durable claims, not expiry, command success or a closed flag.

        Existence queries cover all history, without the UI's latest-500 window.
        Preview plans alone are harmless. A command or append-only claim event
        prevents closure even if a phase pointer was cleared in the entity row.
        """
        if (set(row) != _ROW_KEYS
                or any(type(row[key]) is not bool for key in (
                    "forward_dispatched", "restore_dispatched", "revoked", "closed"))):
            return "trial_state_incomplete"
        if (row["forward"] is not None or row["restore"] is not None
                or row["forward_dispatched"] or row["restore_dispatched"]):
            return "trial_phase_claimed_or_dispatched"
        command = self.store.db.execute(
            "SELECT 1 FROM commands c LEFT JOIN plans p ON p.id=c.plan_id "
            "WHERE CASE WHEN json_valid(p.body) THEN json_extract(p.body,'$.trial_id')=? "
            "ELSE 1 END LIMIT 1", (trial_id,),
        ).fetchone()
        claimed = self.store.db.execute(
            "SELECT 1 FROM audit WHERE category='control' AND json_extract(body,'$.trial_id')=? "
            "AND json_extract(body,'$.event') IN ('command_status','protocol_confirmed','cloud_order_confirmed',"
            "'commissioning_trial_restored') LIMIT 1", (trial_id,),
        ).fetchone()
        if command or claimed:
            return "trial_durable_claim_evidence"
        unresolved = self.store.db.execute(
            "SELECT 1 FROM commands WHERE device_id=? AND status IN "
            "('CREATED','VALIDATING','READY','SENDING','ACCEPTED','WAITING_DEVICE','VERIFYING','TIMEOUT') LIMIT 1",
            (row["grant"]["device_id"],),
        ).fetchone()
        if unresolved:
            return "trial_device_command_unresolved"
        return None

    def cancel_unclaimed(self, trial_id: str, administrator: Principal, *, device_id: str, site_id: str,
                         reason: str, evidence_ids: tuple[str, ...],
                         revalidate: Callable[[], None] | None = None) -> TrialRecovery:
        """Manually cancel one proven-unclaimed grant; never invoke an adapter.

        Works with no installed contracts or live grant after restart. The caller
        supplies a current Administrator snapshot and bounded review references;
        session callers must also supply their normal session-revocation guard.
        Review input is a 1-500 character reason and 1-8 unique identifier-only
        references of at most 128 characters each; no evidence payload is loaded.
        The stored device must still belong to the explicitly selected site.
        Current account authority, both durable phase budgets, command/audit
        evidence and reservation ownership are checked in the mutation's single
        transaction. A failed audit rolls back closure. Repeated calls recheck
        everything and record each decision; they never touch another trial's
        reservation. RECOVERY_REQUIRED does not repair or release stored flags.

        No contract, grant, command status, receipt, acceptance or recovery write
        is created. Claimed trials require a separately reviewed recovery path.
        """
        if (not all(type(value) is str and 0 < len(value) <= 256
                    for value in (trial_id, device_id, site_id))
                or type(reason) is not str or not 1 <= len(reason.strip()) <= 500
                or len(reason) > 500 or type(evidence_ids) is not tuple or not 1 <= len(evidence_ids) <= 8
                or any(type(value) is not str or re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", value) is None
                       for value in evidence_ids) or len(set(evidence_ids)) != len(evidence_ids)):
            raise SafetyError("trial_recovery_review_required")
        if not isinstance(administrator, Principal):
            raise SafetyError("trial_recovery_authority_changed")
        if administrator._session_revision and revalidate is None:
            raise SafetyError("trial_recovery_session_guard_required")
        with self.store.transaction():
            if revalidate is not None:
                revalidate()
            current = principal(self.store, administrator.id)
            if current is None or not same_account_authority(current, administrator):
                raise SafetyError("trial_recovery_authority_changed")
            if current.role != Role.ADMIN:
                raise SafetyError("trial_recovery_administrator_required")
            authorize_site_write(current, site_id)
            row = self.store.get("control_trial", trial_id)
            grant = row.get("grant") if isinstance(row, dict) else None
            if (not isinstance(grant, dict) or grant.get("id") != trial_id
                    or grant.get("device_id") != device_id or grant.get("site_id") != site_id):
                raise SafetyError("trial_recovery_scope_mismatch")
            device = self.store.get("device", device_id)
            if not device or device.get("id") != device_id or device.get("site_id") != site_id:
                raise SafetyError("trial_recovery_device_scope_changed")
            reservation = self.store.get("control_trial_device", device_id)
            blocker = self._unclaimed_blocker(trial_id, row)
            if (not isinstance(reservation, dict) or set(reservation) != {"trial_id", "closed"}
                    or reservation["trial_id"] != trial_id or type(reservation["closed"]) is not bool):
                blocker = blocker or "trial_reservation_ownership_unavailable"
            result = TrialRecovery(trial_id, "RECOVERY_REQUIRED" if blocker else "CANCELLED_UNCLAIMED",
                blocker or "unclaimed_cancelled")
            state_digest = hashlib.sha256(_json({"trial": row, "reservation": reservation}).encode()).hexdigest()
            if not blocker:
                row["revoked"] = row["closed"] = True
                self.store.put("control_trial", trial_id, row)
                self.store.put("control_trial_device", device_id, {"trial_id": trial_id, "closed": True})
            self.store.audit("control", {"event": "commissioning_trial_recovery", "trial_id": trial_id,
                "device_id": device_id, "operator": current.id, "operator_revision": current._authority_revision,
                "outcome": result.outcome, "decision_reason": result.reason, "reason": reason.strip(),
                "evidence_ids": list(evidence_ids), "state_digest": state_digest}, site_id)
            return result

    def revoke(self, trial_id):
        """Revoke live authority; only an unclaimed forward grant can release.

        An expired but unclaimed grant can still be revoked by its issuing
        process. After restart use cancel_unclaimed() with current administrative
        authority. Unknown outcomes and failed claimed phases stay reserved.
        """
        # Revoking an expired unused grant is safe; it does not revive authority.
        with self.store.transaction():
            _, record, row = self._record(trial_id)
            blocker = self._unclaimed_blocker(trial_id, row)
            row["revoked"] = True
            if blocker is None:
                row["closed"] = True
                reservation = self.store.get("control_trial_device", record["device_id"])
                if reservation and reservation["trial_id"] == trial_id:
                    self.store.put("control_trial_device", record["device_id"], {"trial_id": trial_id, "closed": True})
            self.store.put("control_trial", trial_id, row)
            self.store.audit("control", {"event": "commissioning_trial_revoked", "trial_id": trial_id}, record["site_id"])
