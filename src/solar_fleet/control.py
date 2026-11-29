from __future__ import annotations

import asyncio
import hashlib
import hmac
import math
import re
import uuid
from collections import defaultdict
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Callable

from .adapters.base import ControlAdapter
from .configuration_acquisition import (
    configuration_binding_digest,
    observation_audit,
    readback_bound,
    verified_configuration,
)
from .configuration_read import read_configuration
from .control_ownership import ControlOwnership
from .control_receipts import (
    CloudOrderReceipt,
    SynchronousReceipt,
    remember_receipt,
    validate_cloud_ack,
    validate_cloud_result,
    validate_receipt,
)
from .control_trials import (
    CORRELATED_CLOUD_ORDER,
    SYNCHRONOUS,
    TRIAL_PURPOSES,
    ControlTrials,
    same_account_authority,
)
from .dispatch_attempt import DispatchAttempt, track_dispatch
from .domain import (
    Capability,
    CommandPlan,
    CommandPurpose,
    CommandStatus,
    Configuration,
    Device,
    Principal,
    SafetyError,
    utcnow,
)
from .integration import no_mapping
from .security import authorize_control
from .storage import Store, encoded
from .transport_guard import guarded_read


@dataclass(frozen=True)
class ReadbackRule:
    abs_tolerance: float = 0.0
    rel_tolerance: float = 0.0
    is_boolean: bool = False
    is_tou: bool = False


DEFAULT_READBACK_RULES: dict[str, ReadbackRule] = {
    # Power and limits: +/- 50W or 2%
    "export_limit": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    "active_power_limit": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    "power_limit": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    "max_charge_power": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    "max_discharge_power": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    "maxSellPower": ReadbackRule(abs_tolerance=50.0, rel_tolerance=0.02),
    # Currents: +/- 1.0 A
    "max_charge_current": ReadbackRule(abs_tolerance=1.0),
    "max_discharge_current": ReadbackRule(abs_tolerance=1.0),
    "charge_current_limit": ReadbackRule(abs_tolerance=1.0),
    "discharge_current_limit": ReadbackRule(abs_tolerance=1.0),
    "maxChargeCurrent": ReadbackRule(abs_tolerance=1.0),
    "maxDischargeCurrent": ReadbackRule(abs_tolerance=1.0),
    # SOC: +/- 1.0 %
    "target_soc": ReadbackRule(abs_tolerance=1.0),
    "min_soc": ReadbackRule(abs_tolerance=1.0),
    "max_soc": ReadbackRule(abs_tolerance=1.0),
    "battery_soc": ReadbackRule(abs_tolerance=1.0),
    # Boolean switches
    "grid_charge_enabled": ReadbackRule(is_boolean=True),
    "zero_export_enabled": ReadbackRule(is_boolean=True),
    "tou_enabled": ReadbackRule(is_boolean=True),
    "gridChargeAction": ReadbackRule(is_boolean=True),
    "touAction": ReadbackRule(is_boolean=True),
    # System settings
    "systemWorkMode": ReadbackRule(),
    "touDays": ReadbackRule(),
    # TOU schedules
    "tou_schedule": ReadbackRule(is_tou=True),
    "touList": ReadbackRule(is_tou=True),
    "timeUseSettingItems": ReadbackRule(is_tou=True),
    "timeUseSchedule": ReadbackRule(is_tou=True),
    "timeUseItems": ReadbackRule(is_tou=True),
}


def _normalize_bool(val: Any) -> bool | None:
    if isinstance(val, str):
        v = val.strip().lower()
        if v in ("true", "1", "on", "enable", "enabled"):
            return True
        if v in ("false", "0", "off", "disable", "disabled"):
            return False
    elif isinstance(val, (int, float)):
        if val == 1:
            return True
        if val == 0:
            return False
    elif isinstance(val, bool):
        return val
    return None


def _compare_tou_slots(exp_slots: Any, rb_slots: Any) -> bool:
    """Semantically compares two lists of TOU schedule slots."""
    if not isinstance(exp_slots, list) or not isinstance(rb_slots, list):
        return False
    if len(exp_slots) != len(rb_slots):
        return False
    for exp_s, rb_s in zip(exp_slots, rb_slots):
        exp_d = exp_s if isinstance(exp_s, dict) else getattr(exp_s, "__dict__", {})
        rb_d = rb_s if isinstance(rb_s, dict) else getattr(rb_s, "__dict__", {})
        if not exp_d or not rb_d:
            return False

        # Unknown requested fields still need exact readback; never silently
        # verify a schedule whose vendor-specific fields were ignored.
        aliases = (
            ("time", "timePoint", "start_hm"),
            ("target_soc", "soc", "capValue"),
            ("power_w", "power", "chargePower"),
            ("grid_charge", "gridCharge"),
        )
        known = {key for group in aliases for key in group}
        if any(key not in rb_d or not _same_value(value, rb_d[key])
               for key, value in exp_d.items() if key not in known):
            return False
        # Multiple aliases in one slot could disagree; do not select one by
        # precedence and accidentally hide the other requested value.
        if any(sum(key in row for key in group) > 1
               for row in (exp_d, rb_d) for group in aliases):
            return False

        # Time matching
        exp_time = exp_d.get("time") or exp_d.get("timePoint") or exp_d.get("start_hm")
        rb_time = rb_d.get("time") or rb_d.get("timePoint") or rb_d.get("start_hm")
        if exp_time is not None:
            if rb_time is None or str(exp_time).strip() != str(rb_time).strip():
                return False

        # Target SOC matching (tolerance ±1.0%)
        exp_soc = exp_d.get("target_soc") if "target_soc" in exp_d else (exp_d.get("soc") if "soc" in exp_d else exp_d.get("capValue"))
        rb_soc = rb_d.get("target_soc") if "target_soc" in rb_d else (rb_d.get("soc") if "soc" in rb_d else rb_d.get("capValue"))
        if exp_soc is not None:
            if rb_soc is None:
                return False
            try:
                if not _within_numeric(exp_soc, rb_soc, 1.0):
                    return False
            except (ValueError, TypeError):
                if exp_soc != rb_soc:
                    return False

        # Power matching (tolerance ±50W)
        exp_p = exp_d.get("power_w") if "power_w" in exp_d else (exp_d.get("power") if "power" in exp_d else exp_d.get("chargePower"))
        rb_p = rb_d.get("power_w") if "power_w" in rb_d else (rb_d.get("power") if "power" in rb_d else rb_d.get("chargePower"))
        if exp_p is not None:
            if rb_p is None:
                return False
            try:
                if not _within_numeric(exp_p, rb_p, 50.0):
                    return False
            except (ValueError, TypeError):
                if exp_p != rb_p:
                    return False

        # Grid charge boolean matching
        exp_gc = exp_d.get("grid_charge") if "grid_charge" in exp_d else exp_d.get("gridCharge")
        rb_gc = rb_d.get("grid_charge") if "grid_charge" in rb_d else rb_d.get("gridCharge")
        if exp_gc is not None:
            if rb_gc is None:
                return False
            norm_exp = _normalize_bool(exp_gc)
            norm_rb = _normalize_bool(rb_gc)
            if norm_exp is not None and norm_rb is not None:
                if norm_exp != norm_rb:
                    return False
            elif exp_gc != rb_gc:
                return False
    return True


def _within_numeric(expected, actual, tolerance):
    if isinstance(expected, bool) or isinstance(actual, bool):
        return False
    try:
        left, right = float(expected), float(actual)
        return math.isfinite(left) and math.isfinite(right) and abs(left - right) <= tolerance
    except (ValueError, TypeError, OverflowError):
        return False


def _valid_readback_value(value):
    if value is None:
        return False
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_valid_readback_value(v) for v in value.values())
    if isinstance(value, list):
        return all(_valid_readback_value(v) for v in value)
    return type(value) in (str, int, bool)


def _same_value(left, right):
    if isinstance(left, bool) != isinstance(right, bool):
        return False
    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(_same_value(v, right[k]) for k, v in left.items())
    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(_same_value(a, b) for a, b in zip(left, right))
    return left == right


def valid_readback_observation(readback: dict, expected: dict) -> bool:
    """A usable observation can differ from the desired value, but not its type.

    Boolean aliases and TOU slot aliases follow the existing semantic rules.
    Invalid/missing measurements cannot release an unknown-outcome quarantine.
    """
    if not expected or not _valid_readback_value(expected):
        return False
    for field, wanted in expected.items():
        if field not in readback or not _valid_readback_value(actual := readback[field]):
            return False
        rule = DEFAULT_READBACK_RULES.get(field, ReadbackRule())
        if rule.is_boolean:
            if _normalize_bool(actual) is None:
                return False
        elif rule.is_tou:
            if not _compare_tou_slots(actual, actual):
                return False
        elif type(wanted) in (int, float):
            if type(actual) not in (int, float):
                return False
        elif type(actual) is not type(wanted):
            return False
    return True


def verify_semantic_readback(
    readback: dict[str, Any],
    expected: dict[str, Any],
    intent: str,
) -> bool:
    """Semantic and tolerant readback comparison per intent and field."""
    if not valid_readback_observation(readback, expected):
        return False
    # Verify intent congruence if specified
    if intent:
        norm_intent = intent.upper()
        if "CHARGE_CURRENT" in norm_intent:
            if not any(k in expected for k in ("max_charge_current", "max_discharge_current", "maxChargeCurrent", "maxDischargeCurrent", "charge_current_limit", "discharge_current_limit")):
                return False
        elif "EXPORT" in norm_intent:
            if not any(k in expected for k in ("export_limit", "maxSellPower")):
                return False
        elif norm_intent == "SET_TOU":
            if not any(k in expected for k in ("tou_schedule", "touList", "timeUseSettingItems", "timeUseItems")):
                return False

    for field, exp_val in expected.items():
        if field not in readback:
            return False
        rb_val = readback[field]
        if not _valid_readback_value(rb_val):
            return False

        rule = DEFAULT_READBACK_RULES.get(field, ReadbackRule())
        if rule.is_tou:
            if _compare_tou_slots(exp_val, rb_val):
                continue
            return False

        if rule.is_boolean:
            rb_b = _normalize_bool(rb_val)
            exp_b = _normalize_bool(exp_val)
            if rb_b is not None and exp_b is not None and rb_b == exp_b:
                continue
            return False

        if _same_value(rb_val, exp_val):
            continue
        if isinstance(exp_val, bool) or isinstance(rb_val, bool):
            return False

        if isinstance(exp_val, (int, float)) and isinstance(rb_val, (int, float)):
            diff = abs(float(rb_val) - float(exp_val))
            allowed = max(rule.abs_tolerance, abs(float(exp_val)) * rule.rel_tolerance)
            if allowed <= 0.0:
                allowed = 1e-4
            if diff <= allowed:
                continue
            return False

        return False
    return True


def fingerprint(plan: CommandPlan) -> str:
    excluded = {"digest"}
    # New explicit trial purposes must not change existing normal-plan digests.
    if plan.purpose == CommandPurpose.CONTROL and plan.trial_id is None:
        excluded.update({"purpose", "trial_id"})
    # Preserve the pre-scope digest of persisted kind-wide plans exactly.
    if plan.revision_scope == "kind_wide":
        excluded.add("revision_scope")
    return hashlib.sha256(encoded(plan.model_dump(mode="json", exclude=excluded)).encode()).hexdigest()


def command_selection(device: Device) -> dict[str, list[str]]:
    # Same primary binding identity used by discovery and vendor read contexts.
    binding_id = hashlib.sha256(
        f"{device.integration_id}|binding|{device.vendor_id}".encode()
    ).hexdigest()[:24]
    return {"integration": [device.integration_id], "device": [device.id],
            "site": [device.site_id], "binding": [binding_id]}


def binding_fingerprint(device: Device) -> str:
    return configuration_binding_digest(device)


MAX_CONFIG_AGE_SECONDS = 60.0
READBACK_MAX_ATTEMPTS = 4
READBACK_MAX_INTERVAL_SECONDS = 8.0


def fresh(config: Configuration, *, after=None, device=None):
    return verified_configuration(config, after=after, now=utcnow(),
        device_id=device.id if device else None,
        binding=binding_fingerprint(device) if device else None, max_age=MAX_CONFIG_AGE_SECONDS)



class CommandEngine:
    def __init__(
        self,
        store: Store,
        device: Callable[[str], Device],
        adapter: Callable[[Device], ControlAdapter],
        capability: Callable[[Device, str], Capability],
        principal: Callable[[str], Principal | None],
        *,
        writes_enabled=False,
        compiler=no_mapping,
        poll_seconds=2.0,
        timeout_seconds=90.0,
        trial_service: ControlTrials | None = None,
    ):
        self.store, self.device, self.adapter = store, device, adapter
        self.capability, self.principal = capability, principal
        self.writes_enabled = writes_enabled
        self.compiler = compiler
        self.poll_seconds, self.timeout_seconds = poll_seconds, timeout_seconds
        self.locks = defaultdict(asyncio.Lock)
        self.tasks = set()
        self._stopping = False
        self.ownership = ControlOwnership()
        if trial_service is not None and trial_service.store is not store:
            raise ValueError("trial_store_mismatch")
        self.trial_service = trial_service

    def _trials(self) -> ControlTrials:
        if self.trial_service is None:
            raise SafetyError("commissioning_trials_disabled")
        return self.trial_service

    def _capability_for(self, user, device, intent, parameters, purpose, trial_id, *, plan_id=None):
        if purpose == CommandPurpose.CONTROL:
            if trial_id is not None:
                raise SafetyError("command_purpose_mismatch")
            capability = self.capability(device, intent).model_copy(deep=True)
            self.validate(user, device, capability, parameters)
            return capability
        if purpose not in TRIAL_PURPOSES or trial_id is None:
            raise SafetyError("command_purpose_mismatch")
        capability = self._trials().validate(trial_id, purpose, device, user, self.adapter(device),
            parameters, plan_id=plan_id)
        if capability.intent != intent:
            raise SafetyError("trial_intent_changed")
        self._validate_online(device)
        return capability

    def _compile_for(self, device, intent, parameters, purpose, trial_id):
        if purpose == CommandPurpose.CONTROL:
            return self.compiler(device, intent, parameters)
        return self._trials().compile(trial_id, purpose, device, parameters)

    async def issue_trial(self, user, device_id, contract_id, *, baseline, target, ttl_seconds=300,
                          revalidate: Callable[[], None] | None = None):
        """Trusted internal entry point; a fresh acquisition precedes any grant.

        No service is installed by the controller or HTTP application by default.
        A grant is authority to perform a bounded experiment, never acceptance.
        """
        trials = self._trials()
        user = user.model_copy(deep=True)
        device = self.device(device_id).model_copy(deep=True)
        adapter = self.adapter(device)
        reviewed = trials.reviewed(contract_id, device, adapter)
        integration = self.store.get("integration", device.integration_id)
        revisions = self.store.object_revisions(command_selection(device))

        def guard():
            if revalidate is not None:
                revalidate()
            current_user = self.principal(user.id)
            current = self.device(device_id)
            if current_user is None:
                raise SafetyError("operator_revoked")
            if not same_account_authority(current_user, user) or binding_fingerprint(current) != binding_fingerprint(device):
                raise SafetyError("trial_binding_or_authority_changed")
            if (self.store.object_revisions(revisions) != revisions
                    or self.store.get("integration", device.integration_id) != integration
                    or (integration is not None and not integration.get("enabled"))):
                raise SafetyError("trial_binding_or_authority_changed")
            trials.reviewed(contract_id, current, self.adapter(current))
            authorize_control(current_user, current.site_id, trials.candidate(reviewed))
            self._validate_online(current)
            self.assert_clear(device_id)

        async with self.locks[device_id]:
            guard()
            config = await self._read_config(guard, adapter, device, dynamic_read=True)
            guard()
            fresh(config, device=device)
            if not valid_readback_observation(config.values, config.values):
                raise SafetyError("device_configuration_values_unverified")
            return trials.issue(contract_id, device, user, adapter, config, baseline=baseline, target=target,
                ttl_seconds=ttl_seconds, revisions=revisions, integration=integration)

    async def preview_trial(self, user, trial_id, *, purpose: CommandPurpose,
                            revalidate: Callable[[], None] | None = None):
        """Read-only internal preview of FORWARD or RESTORE; never dispatch.

        RESTORE is available only after verified forward application and a new
        acquisition matching the expected changed configuration. Both phases
        still require explicit digest/idempotency confirmation by the operator.
        """
        device_id, intent, parameters = self._trials().request(trial_id, purpose)
        return await self._preview(user, device_id, intent, parameters, revalidate=revalidate,
            purpose=purpose, trial_id=trial_id)

    async def confirm_trial(self, user, plan_id, digest, key, *, trial_id: str,
                            execution_guard: Callable[[], None] | None = None):
        """Claim one phase and queue the shared engine; return is not application.

        Inspect the durable command outcome after execution. VERIFIED means the
        phase's receipt and independent acquisition/readback succeeded, never
        that hardware acceptance was created. Expiry/restart/unknown outcome
        does not authorize replay or automatic restoration. A failed claimed
        forward phase retains its reservation; only a proven-unclaimed grant
        has a separate internal administrative cancellation path. Callers with a
        session must supply its normal revocation guard at each API boundary.
        """
        return await self._confirm(user, plan_id, digest, key, trial_id=trial_id, execution_guard=execution_guard)

    async def _read_config(
        self, guard: Callable[[], None], adapter: ControlAdapter, device: Device, *, dynamic_read: bool = True
    ) -> Configuration:
        return await read_configuration(guard, adapter, device, dynamic_read=dynamic_read)

    async def _verify_readback(self, guard, adapter, device, plan, sent_at):
        """Wait for propagation without ever resending the physical command.

        Bounded backoff informed by Predbat's Inverter._poll_after_write;
        independently implemented with SolarOne freshness and authority gates.
        The caller's command timeout covers every read and sleep. A cached
        match, missing freshness proof or transport failure is not success.
        """
        for attempt in range(READBACK_MAX_ATTEMPTS):
            guard()
            after = await self._read_config(guard, adapter, device, dynamic_read=True)
            guard()
            try:
                observation = fresh(after, after=sent_at, device=device)
            except SafetyError as exc:
                # Only a proven but older observation can be polled again.
                # Missing proof/clock-invalid data must not become evidence.
                if (str(exc) != "device_readback_stale" or
                        (after.device_timestamp is not None and after.device_timestamp > utcnow())):
                    raise
                pending = "device_readback_stale"
            else:
                readback = {key: after.values.get(key) for key in plan.expected}
                matches = verify_semantic_readback(readback, plan.expected, plan.intent)
                if plan.purpose in TRIAL_PURPOSES:
                    matches = matches and self._trials().observe(plan.trial_id, plan.purpose, after, device,
                        readback=True)
                if matches:
                    if plan.purpose in TRIAL_PURPOSES:
                        self._trials().prepare_verification(plan, after, device, sent_at)
                    return readback, observation
                pending = "readback_mismatch_reconcile_required"
            if attempt + 1 == READBACK_MAX_ATTEMPTS:
                raise SafetyError(pending)
            await asyncio.sleep(min(self.poll_seconds * (2 ** attempt), READBACK_MAX_INTERVAL_SECONDS))
            guard()

    def validate(self, user: Principal, device: Device, capability: Capability, parameters: dict):
        authorize_control(user, device.site_id, capability)
        try:
            capability.validate_for(device, parameters)
        except ValueError:
            raise SafetyError("capability_or_parameter_unverified") from None
        self._validate_online(device)

    @staticmethod
    def _validate_online(device):
        if (
            not device.online
            or device.last_seen is None
            or (utcnow() - device.last_seen).total_seconds() > 120
        ):
            raise SafetyError("device_offline_or_stale")
        if (utcnow() - device.last_seen).total_seconds() < -5:
            raise SafetyError("device_clock_invalid")

    def assert_clear(self, device_id: str, excluding: str = "", *, trial_id: str | None = None):
        # TIMEOUT means physical outcome unknown; another write must wait for reconciliation.
        row = self.store.db.execute(
            "SELECT id FROM commands WHERE device_id=? AND id<>? AND status IN "
            "('SENDING','ACCEPTED','WAITING_DEVICE','VERIFYING','TIMEOUT') LIMIT 1",
            (device_id, excluding),
        ).fetchone()
        if row:
            raise SafetyError("device_has_unresolved_command")
        reservation = self.store.get("control_trial_device", device_id)
        if reservation and not reservation["closed"] and reservation["trial_id"] != trial_id:
            raise SafetyError("device_has_open_trial")

    async def preview(
        self, user: Principal, device_id: str, intent: str, parameters: dict,
        *, revalidate: Callable[[], None] | None = None, persist: bool = True,
    ) -> CommandPlan:
        return await self._preview(user, device_id, intent, parameters, revalidate=revalidate, persist=persist)

    async def _preview(self, user, device_id, intent, parameters, *, revalidate=None, persist=True,
                       purpose=CommandPurpose.CONTROL, trial_id=None):
        with self.store.transaction():
            device = self.device(device_id)
            capability = self._capability_for(user, device, intent, parameters, purpose, trial_id)
            binding_digest = binding_fingerprint(device)
            integration = self.store.get("integration", device.integration_id)
            revisions = self.store.object_revisions(command_selection(device))
        adapter = self.adapter(device)

        def check_context():
            if self.store.object_revisions(revisions) != revisions:
                raise SafetyError("authority_revision_changed")
            if revalidate is not None:
                revalidate()
            current_user = self.principal(user.id)
            if current_user is None:
                raise SafetyError("operator_revoked")
            if current_user._authority_revision != user._authority_revision:
                raise SafetyError("operator_authority_changed")
            current = self.device(device_id)
            current_capability = self._capability_for(current_user, current, intent, parameters, purpose, trial_id)
            if binding_fingerprint(current) != binding_digest:
                raise SafetyError("device_binding_changed")
            if current_capability != capability:
                raise SafetyError("capability_profile_changed")
            if self.store.get("integration", device.integration_id) != integration or (
                integration is not None and not integration.get("enabled")
            ):
                raise SafetyError("integration_context_changed")
            if self.adapter(current) is not adapter:
                raise SafetyError("control_adapter_changed")
            self.assert_clear(device.id, trial_id=trial_id)

        async with self.locks[device.id]:
            check_context()
            before = await self._read_config(check_context, adapter, device, dynamic_read=True)
            check_context()
            fresh(before, device=device)
            if purpose in TRIAL_PURPOSES and not self._trials().observe(trial_id, purpose, before, device):
                raise SafetyError("trial_baseline_changed")
            changes = self.ownership.observe(device.id, binding_digest, before, utcnow())
            if changes:
                self.store.audit("control", {"event": "control_setting_change_detected",
                    "device_id": device.id, "fields": changes, "operator": user.id}, device.site_id)
            calls, expected = self._compile_for(device, intent, parameters, purpose, trial_id)
            if not calls:
                raise SafetyError("intent_mapping_unknown")
            if set(expected) != set(capability.readback_fields) or not set(expected) <= set(before.values):
                raise SafetyError("readback_fields_incomplete")
            if not valid_readback_observation(before.values, expected):
                raise SafetyError("device_configuration_values_unverified")
            # Other settings (work mode, solar sell, meter, TOU) can change an intent's safety context.
            previous = dict(before.values)
            now = utcnow()
            plan = CommandPlan(
                id=uuid.uuid4().hex,
                device_id=device.id,
                site_id=device.site_id,
                operator_id=user.id,
                purpose=purpose,
                trial_id=trial_id,
                intent=intent,
                parameters=parameters,
                previous=previous,
                expected=expected,
                calls=calls,
                capability=capability,
                binding_digest=binding_digest,
                authority_revisions=revisions,
                revision_scope="selected_objects_v1",
                operator_revision=user._authority_revision,
                created_at=now,
                expires_at=min(now + timedelta(seconds=120), self._trials().expires_at(trial_id))
                if purpose in TRIAL_PURPOSES else now + timedelta(seconds=120),
                risks=[
                    "Thay đổi hành vi năng lượng tại thiết bị.",
                    "Không tự rollback; cần đọc lại nếu lệnh hết hạn hoặc kết quả không rõ.",
                ],
            )
            plan.digest = fingerprint(plan)
            if persist:
                self.persist_preview(plan)
            return plan

    def persist_preview(self, plan: CommandPlan):
        """Persist a freshly revalidated preview; callers must not await before saving."""
        with self.store.transaction():
            self.store.save_plan(plan)
            self.store.audit(
                "control",
                {
                    "event": "dry_run",
                    "plan_id": plan.id,
                    "operator": plan.operator_id,
                    "device_id": plan.device_id,
                    "intent": plan.intent,
                    "before": plan.previous,
                    "expected": plan.expected,
                    "plan_digest": plan.digest,
                    **({"purpose": plan.purpose, "trial_id": plan.trial_id}
                       if plan.purpose in TRIAL_PURPOSES else {}),
                },
                plan.site_id,
            )

    async def confirm(
        self, user: Principal, plan_id: str, digest: str, key: str,
        *, execution_guard: Callable[[], None] | None = None,
        claim_guard: Callable[[], None] | None = None,
    ) -> dict:
        return await self._confirm(
            user, plan_id, digest, key, execution_guard=execution_guard, claim_guard=claim_guard
        )

    async def _confirm(self, user, plan_id, digest, key, *, execution_guard=None, claim_guard=None, trial_id=None):
        if not self.writes_enabled:
            raise SafetyError("controller_is_read_only")
        plan = self.store.plan(plan_id)
        if plan is None or plan.operator_id != user.id or not user.can_access(plan.site_id):
            raise SafetyError("plan_access_denied")
        if ((trial_id is None and (plan.purpose != CommandPurpose.CONTROL or plan.trial_id is not None))
                or (trial_id is not None and (plan.purpose not in TRIAL_PURPOSES or plan.trial_id != trial_id))):
            raise SafetyError("command_purpose_mismatch")
        if not hmac.compare_digest(plan.digest, digest) or not hmac.compare_digest(
            plan.digest, fingerprint(plan)
        ):
            raise SafetyError("plan_digest_mismatch")
        if not re.fullmatch(r"[A-Za-z0-9_-]{16,128}", key):
            raise SafetyError("idempotency_key_invalid")
        device = self.device(plan.device_id)
        current = self._capability_for(user, device, plan.intent, plan.parameters, plan.purpose, plan.trial_id,
            plan_id=plan.id)
        if current != plan.capability:
            raise SafetyError("capability_profile_changed")
        existing = self.store.command(plan_id)
        # An authorized idempotent replay retrieves its existing outcome; it does
        # not authorize another send under a stale revision.
        if not existing:
            if self._stopping:
                raise SafetyError("controller_stopped")
            self.validate_revisions(plan)
        if not existing and utcnow() > plan.expires_at:
            raise SafetyError("plan_expired")
        try:
            with self.store.transaction():
                authorize_claim = claim_guard if claim_guard is not None else execution_guard
                if authorize_claim is not None:
                    authorize_claim()
                row, created = self.store.claim_command(plan, key)
                if created and plan.purpose in TRIAL_PURPOSES:
                    self._trials().claim(plan)
        except ValueError:
            raise SafetyError("idempotency_conflict") from None
        if created:
            self.transition(plan, CommandStatus.CREATED)
            task = asyncio.create_task(self._execute(plan, execution_guard=execution_guard))
            self.tasks.add(task)
            task.add_done_callback(self.tasks.discard)
        return row

    def transition(self, plan: CommandPlan, status: CommandStatus, *, orders=None, error=None, readback=None):
        if status == CommandStatus.VERIFIED and plan.purpose in TRIAL_PURPOSES:
            self._trials().consume_verification(plan, readback)
        if status in (CommandStatus.SENDING, CommandStatus.TIMEOUT):
            self.ownership.clear(plan.device_id)
        self.store.update_command(plan.id, status, order_ids=orders, error=error, readback=readback)
        self.store.audit(
            "control",
            {
                "event": "command_status",
                "command_id": plan.id,
                "operator": plan.operator_id,
                "device_id": plan.device_id,
                "intent": plan.intent,
                "status": status,
                "order_ids": orders,
                "error": error,
                "readback": readback,
                **({"purpose": plan.purpose, "trial_id": plan.trial_id}
                   if plan.purpose in TRIAL_PURPOSES else {}),
            },
            plan.site_id,
        )

    def validate_revisions(self, plan: CommandPlan):
        user = self.principal(plan.operator_id)
        if user is None:
            raise SafetyError("operator_revoked")
        if plan.operator_revision != user._authority_revision:
            raise SafetyError("operator_authority_changed")
        current = (
            self.store.object_revisions(plan.authority_revisions)
            if plan.revision_scope == "selected_objects_v1"
            else self.store.revisions(*plan.authority_revisions)
        )
        if not plan.authority_revisions or current != plan.authority_revisions:
            raise SafetyError("authority_revision_changed")

    def validate_before_send(self, plan: CommandPlan, snapshot: Device):
        # No await between this check and adapter.send: the single-controller
        # event loop must not reuse authority cached before network I/O.
        if not self.writes_enabled or utcnow() > plan.expires_at:
            raise SafetyError("write_disabled_or_plan_expired")
        self.validate_revisions(plan)
        user = self.principal(plan.operator_id)
        if user is None:
            raise SafetyError("operator_revoked")
        device = self.device(plan.device_id)
        capability = self._capability_for(user, device, plan.intent, plan.parameters, plan.purpose, plan.trial_id,
            plan_id=plan.id)
        if not plan.binding_digest or binding_fingerprint(device) != plan.binding_digest:
            raise SafetyError("device_binding_changed")
        if capability != plan.capability or device.site_id != plan.site_id:
            raise SafetyError("device_or_capability_changed")
        # Heartbeats and display names may change during I/O; routing, identity
        # and metadata must still describe the device used for configuration.
        excluded = {"last_seen", "online", "name"}
        if device.model_dump(exclude=excluded) != snapshot.model_dump(exclude=excluded):
            raise SafetyError("device_binding_changed")
        calls, expected = self._compile_for(device, plan.intent, plan.parameters, plan.purpose, plan.trial_id)
        if calls != plan.calls or expected != plan.expected:
            raise SafetyError("compiled_plan_changed")
        self.assert_clear(plan.device_id, plan.id, trial_id=plan.trial_id)

    async def _execute(self, plan: CommandPlan, *, execution_guard: Callable[[], None] | None = None):
        sent = False
        attempt = None
        orders = []
        completed_dispatch = False
        loop, task = asyncio.get_running_loop(), asyncio.current_task()
        deadline = None

        def check_execution():
            # Cancellation is cooperative: a callback can catch CancelledError,
            # and blocked callbacks can return before the timeout handler runs.
            # Neither can regain admission to a stopped or expired execution.
            if self._stopping:
                raise asyncio.CancelledError
            if deadline is not None and loop.time() >= deadline:
                raise TimeoutError
            if task.cancelling():
                raise asyncio.CancelledError

        def known_not_dispatched():
            # A later call that never started cannot erase an earlier write.
            return (sent and not completed_dispatch and not orders and attempt is not None
                    and attempt.definitely_not_started)

        try:
            async with self.locks[plan.device_id]:
                check_execution()
                if execution_guard is not None:
                    execution_guard()
                check_execution()
                self.transition(plan, CommandStatus.VALIDATING)
                self.assert_clear(plan.device_id, plan.id, trial_id=plan.trial_id)
                if not self.writes_enabled or utcnow() > plan.expires_at:
                    raise SafetyError("write_disabled_or_plan_expired")
                user = self.principal(
                    plan.operator_id
                )  # Re-check role/site revocation while waiting in the queue.
                if user is None:
                    raise SafetyError("operator_revoked")
                device = self.device(plan.device_id)
                capability = self._capability_for(user, device, plan.intent, plan.parameters, plan.purpose,
                    plan.trial_id, plan_id=plan.id)
                if capability != plan.capability or device.site_id != plan.site_id:
                    raise SafetyError("device_or_capability_changed")
                snapshot = device.model_copy(deep=True)
                adapter = self.adapter(device)

                def before_send():
                    check_execution()
                    if execution_guard is not None:
                        execution_guard()
                    self.validate_before_send(plan, snapshot)
                    if self.adapter(self.device(plan.device_id)) is not adapter:
                        raise SafetyError("control_adapter_changed")
                    check_execution()

                deadline = loop.time() + self.timeout_seconds
                async with asyncio.timeout_at(deadline):
                    before = await self._read_config(before_send, adapter, device, dynamic_read=True)
                before_send()
                fresh(before, device=device)
                if (plan.purpose in TRIAL_PURPOSES
                        and not self._trials().observe(plan.trial_id, plan.purpose, before, device)):
                    raise SafetyError("trial_baseline_changed")
                if not valid_readback_observation(before.values, plan.expected):
                    raise SafetyError("device_configuration_values_unverified")
                if any(before.values.get(k) != v for k, v in plan.previous.items()):
                    raise SafetyError("configuration_changed_since_preview")
                calls, expected = self._compile_for(device, plan.intent, plan.parameters, plan.purpose, plan.trial_id)
                if calls != plan.calls or expected != plan.expected:
                    raise SafetyError("compiled_plan_changed")
                self.transition(plan, CommandStatus.READY)
                readback_after = None
                delivery_mode, _ = (self._trials().delivery(plan) if plan.purpose in TRIAL_PURPOSES
                                    else (None, None))
                async with asyncio.timeout_at(deadline):
                    for index, call in enumerate(calls):
                        before_send()
                        if plan.purpose in TRIAL_PURPOSES:
                            self._trials().dispatch(plan)
                        self.transition(plan, CommandStatus.SENDING, orders=orders)
                        sent = True
                        attempt = DispatchAttempt()
                        dispatch_started = readback_bound()
                        with track_dispatch(attempt):
                            ack = await adapter.send(call, before_send=before_send)
                        # A queued/authenticating send can outlive the snapshot
                        # taken before this loop. Require observation after the
                        # last completed dispatch, including multi-call plans.
                        readback_after = readback_bound()
                        # Any returned receipt claims a dispatch, even if an opt-in
                        # adapter forgot its marker or returned a malformed receipt.
                        attempt.may_have_sent = True
                        completed_dispatch = True
                        if delivery_mode == SYNCHRONOUS and not isinstance(ack, SynchronousReceipt):
                            raise SafetyError("trial_protocol_receipt_required_outcome_unknown")
                        if delivery_mode == CORRELATED_CLOUD_ORDER and isinstance(ack, SynchronousReceipt):
                            raise SafetyError("trial_cloud_submission_required_outcome_unknown")
                        if isinstance(ack, SynchronousReceipt):
                            receipt = validate_receipt(ack, call, dispatch_started.at, readback_after.at)
                            before_send()
                            remember_receipt(self.store, plan, index, receipt)
                            self.store.audit("control", {"event": "protocol_confirmed",
                                "command_id": plan.id, "call_index": index,
                                "request_digest": receipt.request_digest,
                                "confirmed_at": receipt.confirmed_at.isoformat()}, plan.site_id)
                            self.transition(plan, CommandStatus.ACCEPTED, orders=orders)
                            continue  # No cloud order exists; do not fabricate or poll one.
                        ack = validate_cloud_ack(ack)
                        order_id = ack.order_id
                        if order_id in orders:
                            raise SafetyError("vendor_order_reference_reused_outcome_unknown")
                        orders.append(order_id)
                        before_send()
                        self.transition(plan, CommandStatus.ACCEPTED, orders=orders)
                        if not ack.online:
                            raise SafetyError("vendor_accepted_while_device_offline")
                        self.transition(plan, CommandStatus.WAITING_DEVICE, orders=orders)
                        while True:
                            poll_started = readback_bound()
                            result = await guarded_read(before_send, adapter.order, order_id)
                            before_send()
                            completed = readback_bound()
                            if delivery_mode == CORRELATED_CLOUD_ORDER and type(result) is CloudOrderReceipt:
                                before_send()
                                self._trials().confirm_cloud_delivery(plan, index, result,
                                    dispatch_started=dispatch_started, poll_started=poll_started, completed=completed)
                                readback_after = completed
                                break
                            result = validate_cloud_result(result)
                            if result.state in ("FAILED", "CANCELLED"):
                                # A failed order does not prove that an earlier part of a multi-step write did not apply.
                                raise SafetyError("vendor_order_failed_reconcile_required")
                            if result.state == "SUCCEEDED":
                                if delivery_mode == CORRELATED_CLOUD_ORDER:
                                    raise SafetyError("trial_cloud_receipt_required_outcome_unknown")
                                # Values observed while a cloud order was pending
                                # cannot prove its completed application. Fence
                                # independent readback after terminal completion.
                                readback_after = readback_bound()
                                break
                            await asyncio.sleep(self.poll_seconds)
                            before_send()
                    before_send()
                    self.transition(plan, CommandStatus.VERIFYING, orders=orders)
                    readback, observed_at = await self._verify_readback(
                        before_send, adapter, device, plan, readback_after)
                    before_send()
                    with self.store.transaction():
                        before_send()
                        self.transition(plan, CommandStatus.VERIFIED, orders=orders, readback=readback)
                        self.store.audit("control", {"event": "configuration_readback_verified",
                            "command_id": plan.id, "observation": observation_audit(observed_at)}, plan.site_id)
                        if plan.purpose in TRIAL_PURPOSES:
                            self._trials().completed(plan)
                    tolerances = {key: max(rule.abs_tolerance, rule.rel_tolerance * abs(value))
                        for key, value in readback.items()
                        if type(value) in (int, float) and (rule := DEFAULT_READBACK_RULES.get(key))}
                    self.ownership.confirmed(device.id, plan.binding_digest, readback, observed_at, tolerances)
        except asyncio.CancelledError:
            not_dispatched = known_not_dispatched()
            self.transition(
                plan,
                CommandStatus.TIMEOUT if sent and not not_dispatched else CommandStatus.CANCELLED,
                orders=orders,
                error="command_cancelled_before_dispatch" if not_dispatched else
                    "controller_stopped_outcome_unknown" if sent else "controller_stopped",
            )
            raise
        except (TimeoutError, SafetyError) as exc:
            not_dispatched = known_not_dispatched()
            self.transition(
                plan,
                CommandStatus.TIMEOUT if sent and not not_dispatched else CommandStatus.FAILED,
                orders=orders,
                error="command_not_dispatched" if not_dispatched or (not sent and isinstance(exc, TimeoutError)) else
                    "command_timeout_outcome_unknown" if isinstance(exc, TimeoutError) else str(exc),
            )
        except Exception:
            # Do not log arbitrary exception strings: network libraries may include auth or raw bodies.
            not_dispatched = known_not_dispatched()
            self.transition(
                plan,
                CommandStatus.TIMEOUT if sent and not not_dispatched else CommandStatus.FAILED,
                orders=orders,
                error="command_not_dispatched" if not_dispatched else "internal_control_error",
            )
        finally:
            if plan.purpose in TRIAL_PURPOSES and self.trial_service is not None:
                self.trial_service.discard_verification(plan)

    async def close(self):
        self._stopping = True
        tasks = list(self.tasks)
        # Let queued coroutines enter their cancellation handler with the stop
        # fence already closed. Cancelling a never-started task skips that
        # handler and would leave its proven-unsent command stuck at CREATED.
        await asyncio.sleep(0)
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
