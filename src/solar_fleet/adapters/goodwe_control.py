"""Bounded SEMS+ parameter compilers, not commissioned production mappings.

Wire envelope independently implemented from the public SEMS+ client. Native
addresses/function IDs must come from a reviewed compiler, never inferred here.
No production mapping, receipt parser or fresh-readback proof is packaged.
"""

import hashlib
import json
import math
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from ..capability_profiles import ControlDefinition
from ..domain import Device, SafetyError, VendorCall

PARAMETER_WRITE = "/web/sems/sems-remote/api/v1/address/remote/setDeviceFunctionParameters"
MODE_WRITE = "/web/sems/sems-remote/api/v1/remote/set"
NUMERIC_KEYS = frozenset({"end_charge_soc", "bat_immediate_charge_power"})
TOU_SWITCHES = {"ENABLE_TOU": True, "DISABLE_TOU": False}


def mode_call_snapshot(call: VendorCall) -> VendorCall:
    """One V3 TOU switch only; no schedule, mode alias or virtual battery target."""
    try:
        snapshot = VendorCall.model_validate(call.model_dump(mode="json"))
        body = snapshot.body
        if snapshot.path != MODE_WRITE or set(body) != {
            "sn", "plantId", "deviceName", "virtualSn", "waitingForDevice",
            "functionName", "data", "controlItemLogs",
        }:
            raise ValueError
        if body["waitingForDevice"] is not True or body["functionName"] != "TOUModeEnable":
            raise ValueError
        for key in ("sn", "plantId"):
            if not isinstance(body[key], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", body[key]):
                raise ValueError
        if body["virtualSn"] != body["sn"]:
            raise ValueError
        if (not isinstance(body["deviceName"], str) or not 1 <= len(body["deviceName"]) <= 200
                or any(ord(c) < 32 for c in body["deviceName"])):
            raise ValueError
        data = body["data"]
        if type(data) is not dict or set(data) != {"TOUModeEnable"}:
            raise ValueError
        value = data["TOUModeEnable"]
        if type(value) is not int or value not in (0, 1):
            raise ValueError
        expected = {"TOU": "remote_Switch_on" if value else "remote_Switch_off"}
        if body["controlItemLogs"] != expected:
            raise ValueError
        return snapshot
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("goodwe_control_payload_invalid") from None


def control_call_snapshot(call: VendorCall) -> VendorCall:
    if getattr(call, "path", None) == MODE_WRITE:
        return mode_call_snapshot(call)
    return parameter_call_snapshot(call)


def parameter_call_snapshot(call: VendorCall) -> VendorCall:
    """Freeze one numeric whole-address update. No raw/bit/mode/bulk writes.

    This is shape validation only. Range, meaning, applicability and acceptance
    remain the responsibility of the reviewed intent contract and shared engine.
    """
    try:
        snapshot = VendorCall.model_validate(call.model_dump(mode="json"))
        body = snapshot.body
        if snapshot.path != PARAMETER_WRITE or set(body) != {
            "sn", "plantId", "deviceName", "waitingForDevice", "addressMap", "addrFuncMap", "controlItemLogs",
        }:
            raise ValueError
        if body["waitingForDevice"] is not True:
            raise ValueError
        for key in ("sn", "plantId"):
            if not isinstance(body[key], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,160}", body[key]):
                raise ValueError
        if (not isinstance(body["deviceName"], str) or not 1 <= len(body["deviceName"]) <= 200
                or any(ord(c) < 32 for c in body["deviceName"])):
            raise ValueError
        values, funcs, logs = (body[k] for k in ("addressMap", "addrFuncMap", "controlItemLogs"))
        if any(not isinstance(v, dict) or len(v) != 1 for v in (values, funcs, logs)):
            raise ValueError
        if values.keys() != funcs.keys() or not set(logs) <= NUMERIC_KEYS:
            raise ValueError
        address, value = next(iter(values.items()))
        for identifier in (address, funcs[address]):
            if not isinstance(identifier, str) or not re.fullmatch(r"[0-9]{1,32}", identifier):
                raise ValueError
        logged = next(iter(logs.values()))
        if (type(value) not in (int, float) or not math.isfinite(value)
                or type(logged) is not type(value) or logged != value):
            raise ValueError
        return snapshot
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("goodwe_control_payload_invalid") from None

CONTROL_PATHS = {}


# These names describe distinct purposes, not aliases for reserve SOC/current
# limits. This table contains no addresses, model profiles or operating ranges.
NUMERIC_SEMANTICS = {
    "end_charge_soc": ("SET_IMMEDIATE_CHARGE_END_SOC", "immediate_charge_end_soc_pct"),
    "bat_immediate_charge_power": ("SET_IMMEDIATE_CHARGE_POWER_PERCENT", "immediate_charge_power_pct"),
}


class NumericAddress(BaseModel):
    """Packaged reviewed address binding, never accepted from a UI request."""
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["end_charge_soc", "bat_immediate_charge_power"]
    address: str = Field(pattern=r"^[0-9]{1,32}$")
    function_id: str = Field(pattern=r"^[0-9]{1,32}$")


class NumericMapping(BaseModel):
    """One reusable exact-identity definition with explicit percent semantics.

    Passing validation is not commissioning. The engine still resolves separate
    per-device acceptance, roles, fresh configuration, preview and readback.
    """
    model_config = ConfigDict(extra="forbid")
    definition: ControlDefinition
    addresses: list[NumericAddress] = Field(min_length=1, max_length=2)

    @staticmethod
    def address_digest(addresses: Iterable[NumericAddress]) -> str:
        rows = sorted((a.model_dump(mode="json") for a in addresses), key=lambda row: row["kind"])
        return hashlib.sha256(json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    @model_validator(mode="after")
    def consistent_contract(self):
        definition = self.definition
        if definition.compilation_digest != self.address_digest(self.addresses):
            raise ValueError("goodwe_numeric_compilation_digest_mismatch")
        contracts = {c.intent: c for c in definition.contracts}
        intents = [NUMERIC_SEMANTICS[a.kind][0] for a in self.addresses]
        if (definition.identity.vendor != "GoodWe" or definition.transport != "SEMS_PLUS"
                or set(contracts) != set(intents) or len(set(intents)) != len(intents)
                or len({a.address for a in self.addresses}) != len(self.addresses)):
            raise ValueError("goodwe_numeric_mapping_mismatch")
        for address in self.addresses:
            intent, readback = NUMERIC_SEMANTICS[address.kind]
            contract = contracts[intent]
            if (contract.semantics != "exact" or contract.group != "battery"
                    or set(contract.constraints) != {"value"} or contract.readback_fields != [readback]):
                raise ValueError("goodwe_numeric_semantics_mismatch")
            constraint = contract.constraints["value"]
            if (constraint.unit != "%" or constraint.enum is not None or constraint.json_schema is not None
                    or constraint.min is None or constraint.max is None
                    or not 0 <= constraint.min <= constraint.max <= 100 or constraint.step is None):
                raise ValueError("goodwe_numeric_percent_contract_required")
        return self


@dataclass(frozen=True)
class ParameterTarget:
    """Routing supplied by the integration's inventory, not command parameters."""
    plant_id: str
    device_name: str
    mode_scheme: str | None = None


class NumericCompiler:
    """Shared compiler callable for IntegrationPlugin.compile_intent.

    Index by complete identity and intent, not serial or display name. Own
    snapshots at installation; mutation of the source definition cannot alter
    an already-previewed command. No production mappings ship until reviewed.
    """

    def __init__(self, mappings: Iterable[NumericMapping],
                 target: Callable[[Device], ParameterTarget] | None = None):
        self._target = target
        self._index = {}
        for mapping in mappings:
            owned = NumericMapping.model_validate(mapping.model_dump(mode="json"))
            identity = owned.definition.identity.model_dump_json()
            for address in owned.addresses:
                intent, readback = NUMERIC_SEMANTICS[address.kind]
                key = (identity, intent)
                if key in self._index:
                    raise ValueError("ambiguous_goodwe_numeric_mapping")
                contract = next(c for c in owned.definition.contracts if c.intent == intent)
                self._index[key] = (address, contract.constraints["value"], readback, owned.definition.digest)

    def definition_digest(self, device: Device, intent: str) -> str:
        binding = self._index.get((device.identity.model_dump_json(), intent))
        if binding is None or device.type != "INVERTER":
            raise SafetyError("intent_mapping_unknown")
        return binding[3]

    def __call__(self, device: Device, intent: str, parameters: dict) -> tuple[list[VendorCall], dict]:
        binding = self._index.get((device.identity.model_dump_json(), intent))
        if binding is None or device.type != "INVERTER":
            raise SafetyError("intent_mapping_unknown")
        address, constraint, readback, _ = binding
        try:
            if not isinstance(parameters, dict) or set(parameters) != {"value"}:
                raise ValueError
            value = parameters["value"]
            constraint.validate_value(value)
        except (ValueError, TypeError, OverflowError):
            raise SafetyError("goodwe_control_parameters_invalid") from None
        if self._target is None:
            raise SafetyError("goodwe_control_target_unavailable")
        target = self._target(device.model_copy(deep=True))
        if not isinstance(target, ParameterTarget):
            raise SafetyError("goodwe_control_target_unavailable")
        call = parameter_call_snapshot(VendorCall(path=PARAMETER_WRITE, body={
            "sn": device.vendor_id, "plantId": target.plant_id, "deviceName": target.device_name,
            "waitingForDevice": True, "addressMap": {address.address: value},
            "addrFuncMap": {address.address: address.function_id}, "controlItemLogs": {address.kind: value},
        }))
        return [call], {readback: value}


class TouSwitchMapping(BaseModel):
    """Reusable exact V3 definition, separate from individual device acceptance."""
    model_config = ConfigDict(extra="forbid")
    definition: ControlDefinition

    @staticmethod
    def compilation_digest() -> str:
        return hashlib.sha256(json.dumps({
            "path": MODE_WRITE, "scheme": "3.0", "function": "TOUModeEnable",
            "enabled": 1, "disabled": 0, "readback": "tou_enabled", "target": "self",
            "data_key": "TOUModeEnable", "waitingForDevice": True,
            "log_key": "TOU", "log_on": "remote_Switch_on", "log_off": "remote_Switch_off",
            "intents": TOU_SWITCHES,
        }, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    @model_validator(mode="after")
    def consistent_contract(self):
        d = self.definition
        if (d.identity.vendor != "GoodWe" or d.transport != "SEMS_PLUS"
                or d.vendor_api_version != "3.0" or d.compilation_digest != self.compilation_digest()
                or len({c.intent for c in d.contracts}) != len(d.contracts)):
            raise ValueError("goodwe_tou_mapping_mismatch")
        for c in d.contracts:
            if (c.intent not in TOU_SWITCHES or c.semantics != "exact" or c.group != "tou"
                    or c.readback_fields != ["tou_enabled"] or set(c.constraints) != {"enabled"}):
                raise ValueError("goodwe_tou_semantics_mismatch")
            constraint = c.constraints["enabled"]
            allowed = constraint.enum
            if (constraint.json_schema is not None or not isinstance(allowed, list) or len(allowed) != 1
                    or type(allowed[0]) is not bool or allowed[0] is not TOU_SWITCHES[c.intent]):
                raise ValueError("goodwe_tou_explicit_switch_required")
        return self


class TouSwitchCompiler:
    def __init__(self, mappings: Iterable[TouSwitchMapping],
                 target: Callable[[Device], ParameterTarget] | None = None):
        self._target, self._index = target, {}
        for mapping in mappings:
            owned = TouSwitchMapping.model_validate(mapping.model_dump(mode="json"))
            d = owned.definition
            for contract in d.contracts:
                key = (d.identity.model_dump_json(), contract.intent)
                if key in self._index:
                    raise ValueError("ambiguous_goodwe_tou_mapping")
                self._index[key] = (contract.constraints["enabled"], d.digest)

    def definition_digest(self, device: Device, intent: str) -> str:
        binding = self._index.get((device.identity.model_dump_json(), intent))
        if binding is None or device.type != "INVERTER":
            raise SafetyError("intent_mapping_unknown")
        return binding[1]

    def __call__(self, device: Device, intent: str, parameters: dict) -> tuple[list[VendorCall], dict]:
        self.definition_digest(device, intent)
        constraint = self._index[(device.identity.model_dump_json(), intent)][0]
        try:
            if type(parameters) is not dict or set(parameters) != {"enabled"}:
                raise ValueError
            enabled = parameters["enabled"]
            constraint.validate_value(enabled)
        except (ValueError, TypeError, OverflowError):
            raise SafetyError("goodwe_control_parameters_invalid") from None
        target = self._target(device.model_copy(deep=True)) if self._target else None
        if not isinstance(target, ParameterTarget) or target.mode_scheme != "3.0":
            raise SafetyError("goodwe_control_target_unavailable")
        call = mode_call_snapshot(VendorCall(path=MODE_WRITE, body={
            "sn": device.vendor_id, "plantId": target.plant_id, "deviceName": target.device_name,
            "virtualSn": device.vendor_id, "waitingForDevice": True, "functionName": "TOUModeEnable",
            "data": {"TOUModeEnable": int(enabled)},
            "controlItemLogs": {"TOU": "remote_Switch_on" if enabled else "remote_Switch_off"},
        }))
        return [call], {"tou_enabled": enabled}


class GoodWeCompiler:
    """Compose reviewed families behind the existing DefinitionPinnedCompiler API."""
    def __init__(self, numeric: Iterable[NumericMapping] = (), tou: Iterable[TouSwitchMapping] = (),
                 target: Callable[[Device], ParameterTarget] | None = None):
        self._numeric, self._tou = NumericCompiler(numeric, target), TouSwitchCompiler(tou, target)

    def _compiler(self, intent):
        return self._tou if intent in TOU_SWITCHES else self._numeric

    def definition_digest(self, device, intent):
        return self._compiler(intent).definition_digest(device, intent)

    def __call__(self, device, intent, parameters):
        return self._compiler(intent)(device, intent, parameters)


# Empty by design: a reported menu/scheme never installs a reviewed definition
# or active acceptance. No physical command is enabled by these compilers.
compile_goodwe = GoodWeCompiler()
