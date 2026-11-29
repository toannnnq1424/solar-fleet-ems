"""SEMS+ battery settings inspection, never a device readback or write compiler.

Contract adapted from TimSoethout/goodwe-sems-home-assistant at 72c06c72
(MIT; packaged notice). Native function/address IDs are discovered, not constants.
Only numeric cache observations for known setting keys leave this module.
Nested selection/menu/result contracts independently implemented from the public
SEMS+ client (GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016); no vendor code copied.
"""

import asyncio
import copy
import json
import logging
import math
import re
from collections import Counter
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Callable
from urllib.parse import quote

from ..configuration_inspection import (
    ConfigurationInspection,
    SettingInterval,
    SettingObservation,
    SettingsSection,
)
from ..domain import VendorError
from ..transport_guard import guarded_read

MENU = "/web/sems/sems-remote/api/v2/address/remote/getDeviceFunctionTabMenus"
CACHE = "/web/sems/sems-remote/api/v1/address/remote/get-cache-device-function-parameters"
PARAMETERS = "/web/sems/sems-remote/api/v1/address/remote/getDeviceFunctionParameters"
KINDS = {"immediate_charge": "charge_start", "stop_charging": "charge_stop",
         "end_charge_soc": "charge_end_soc", "bat_immediate_charge_power": "charge_power",
         "soc_upper_limit": "charge_soc_upper", "on_soc_lower": "ongrid_soc_lower",
         "off_grid_soc_lower_limit": "offgrid_soc_lower"}
log = logging.getLogger(__name__)


@dataclass
class _PermitUse:
    consumed: bool = False


@dataclass(frozen=True)
class _BatteryReadPermit:
    adapter: object
    task: object
    path: str
    body: bytes
    serial: str
    check: Callable[[], None]
    usage: _PermitUse = field(default_factory=_PermitUse)


_battery_permit: ContextVar[_BatteryReadPermit | None] = ContextVar("goodwe_battery_settings_read", default=None)


def _encoded_body(body):
    try:
        if type(body) is not dict:
            raise ValueError
        return json.dumps(body, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    except (TypeError, ValueError, OverflowError, RecursionError):
        raise VendorError("read_endpoint_not_allowed") from None


def consume_battery_permit(adapter, path, body, params):
    """Battery selector inspection; consume once, before any await.

    An inherited ContextVar does not authorize a different asyncio task. The
    encoded request is owned here so later caller mutation cannot retarget I/O.
    """
    permit = _battery_permit.get()
    if permit is None:
        return None
    _battery_permit.set(None)
    if (type(permit) is not _BatteryReadPermit or permit.adapter is not adapter
            or permit.task is not asyncio.current_task()):
        raise VendorError("read_endpoint_not_allowed")
    if type(permit.usage) is not _PermitUse or permit.usage.consumed:
        raise VendorError("read_endpoint_not_allowed")
    permit.usage.consumed = True
    if (not callable(permit.check)
            or path not in (MENU, CACHE, PARAMETERS) or permit.path != path
            or params is not None or _encoded_body(body) != permit.body
            or body.get("sn") != permit.serial):
        raise VendorError("read_endpoint_not_allowed")
    permit.check()
    return permit


def _selector_binding(cabinet):
    if type(cabinet) is not dict:
        raise VendorError("vendor_device_identity_invalid")
    return tuple(part for key in ("sn", "type", "no", "isConnected")
                 for part in (type(cabinet.get(key)), cabinet.get(key)))


def invalid(reason):
    # Only implementation-owned reason codes, never response bodies or identities.
    log.warning("Settings inspection rejected: %s", reason)
    raise VendorError("vendor_invalid_configuration_inspection")


async def read_snapshot(adapter, path, **kwargs):
    try:
        return await adapter.read(path, **kwargs)
    except VendorError:
        stage = {MENU: "menu", CACHE: "cache", PARAMETERS: "requested"}.get(path, "related_devices")
        log.warning("Settings inspection read failed: %s", stage)
        raise


def native_id(value, reason):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{1,32}", value):
        invalid(reason)
    return value


def functions(data):
    if not isinstance(data, dict) or not isinstance(data.get("functionMenus"), dict):
        invalid("menu_root")
    result, menu_count = [], 0

    def walk(node, depth=0, is_function=False):
        nonlocal menu_count
        if not isinstance(node, dict) or depth > 8:
            invalid("menu_depth_or_node")
        if is_function:
            result.append(node)
            if len(result) > 200:
                invalid("menu_function_limit")
        else:
            menu_count += 1
            if menu_count > 51:  # root plus 50 menu nodes
                invalid("menu_node_limit")
        for key in ("functions", "children", "relationFuncs"):
            children = node.get(key, [])
            if not isinstance(children, list):
                invalid("menu_children_shape")
            for child in children:
                walk(child, depth + 1, is_function or key in ("functions", "relationFuncs"))

    walk(data["functionMenus"])
    return result


def battery_groups(data):
    """One explicit BANK layer, matching the vendor's selector, never SN inference."""
    if not isinstance(data, list) or len(data) > 8:
        invalid("related_devices_shape_or_limit")
    groups = []
    for row in data:
        if not isinstance(row, dict):
            invalid("related_device_shape")
        children = row.get("relatedDevices", []) if row.get("type") == "BATTERY_BANK" else [row]
        if not isinstance(children, list) or len(children) > 8:
            invalid("battery_bank_children_shape_or_limit")
        for child in children:
            if not isinstance(child, dict):
                invalid("battery_child_shape")
            if child.get("type") == "BAT_SYS":
                groups.append(child)
                if len(groups) > 8:
                    invalid("battery_group_limit")
    return groups


def cached_values(result, serial):
    if not isinstance(result, dict):
        invalid("cache_root")
    if "resultValues" in result:
        # Official client selects resultValues[sn]. Its companion data is not
        # the legacy sn/data schema. Never merge it, inspect it as settings, or
        # fall back to it if the authoritative resultValues shape is invalid.
        if "sn" in result and result["sn"] != serial:
            invalid("cache_identity_conflict")
        values = result["resultValues"]
        if not isinstance(values, dict) or set(values) != {serial} or not isinstance(values[serial], dict):
            invalid("cache_identity_or_values")
        return values[serial]
    if result.get("sn") != serial or not isinstance(result.get("data"), dict):
        invalid("cache_legacy_identity_or_values")
    return result["data"]


def numeric_value(value):
    if isinstance(value, str):
        # Plain decimal only: no bools, units, expressions, locale commas or NaN.
        if not re.fullmatch(r"-?[0-9]{1,16}(?:\.[0-9]{1,16})?", value):
            invalid("numeric_string")
        value = float(value)
    if type(value) not in (int, float):
        invalid("numeric_type_" + type(value).__name__)
    try:
        value = float(value)
    except (ValueError, OverflowError):
        invalid("numeric_overflow")
    if not math.isfinite(value):
        invalid("numeric_nonfinite")
    return value


def parameter_value(value):
    """Only whole-address values; bit/index selections need their own contract."""
    if not isinstance(value, list):
        return numeric_value(value) if value is not None else None
    if not value:
        return None
    if len(value) != 1 or not isinstance(value[0], dict):
        invalid("cache_address_rows")
    row = value[0]
    if any(row.get(key, "") not in (None, "") for key in ("bitAddress", "dataIndex")):
        invalid("cache_indexed_value")
    return numeric_value(row["value"]) if row.get("value") is not None else None


def declared_range_dependency(row):
    """Expose only the dependency kind, never inspect or resolve native references."""
    range_type = row.get("rangeType")
    if type(range_type) is not int:
        return "unknown"
    return {0: "none", 2: "other_setting"}.get(range_type, "unknown")


def declared_numeric_range(row):
    """Independent bounded parser of client control=3 range/gain display metadata.

    The client divides range endpoints by gain, NOT returned parameter values.
    This is the outer display interval even when bounds depend on other settings.
    No default range/gain, expression evaluation, model safety or write authority.
    Unsupported metadata remains unknown without hiding a readable value.
    """
    if type(row.get("control")) is not int or row["control"] != 3:
        return None
    gain, raw = row.get("gain"), row.get("range")
    if type(gain) not in (int, float) or not isinstance(raw, str) or len(raw) > 512:
        return None
    try:
        if not math.isfinite(gain) or gain <= 0:
            return None
        decimal = r"-?[0-9]{1,16}(?:\.[0-9]{1,16})?"
        pattern = re.compile(rf"\s*([\[(])\s*({decimal})\s*,\s*({decimal})\s*([\])])\s*")
        intervals, pos = [], 0
        while pos < len(raw):
            match = pattern.match(raw, pos)
            if match is None or len(intervals) >= 8:
                return None
            lower, upper = float(match[2]) / gain, float(match[3]) / gain
            if not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
                return None
            inclusive = (match[1] == "[", match[4] == "]")
            if lower == upper and not all(inclusive):
                return None
            intervals.append(SettingInterval(minimum=lower, maximum=upper,
                minimum_inclusive=inclusive[0], maximum_inclusive=inclusive[1]))
            pos = match.end()
            if pos == len(raw):
                return intervals
            if raw[pos] != "," or pos + 1 == len(raw):
                return None
            pos += 1
    except (ValueError, OverflowError, ZeroDivisionError):
        return None
    return None


async def inspect(adapter, serial, *, requested=False):
    if type(serial) is not str or not serial or len(serial) > 200:
        raise VendorError("device_discovery_required")
    route = adapter.device_routes.get(serial)
    if type(route) is not tuple or len(route) != 2 or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] != "INVERTER":
        raise VendorError("adapter_feature_not_implemented")
    station = route[0]
    routes, plants, owner = adapter.device_routes, adapter.plant_ids, asyncio.current_task()
    objects = {name: getattr(adapter, name) for name in (
        "client", "budgets", "integration", "credentials", "station_metadata", "settings_inspection_lock",
        "auth_lock", "io_lock")}
    values = {name: copy.deepcopy(getattr(adapter, name)) for name in (
        "integration", "credentials", "account_key", "gateway", "login_host", "region", "inventory_ready")}
    value_binding = _encoded_body(values)
    metadata_binding = _encoded_body({"station": adapter.station_metadata.get(station)})
    children, selectors = (), ()
    cabinets = []

    def check_route():
        if (asyncio.current_task() is not owner or adapter.device_routes is not routes
                or adapter.plant_ids is not plants or routes.get(serial) != route or station not in plants
                or any(getattr(adapter, name) is not value for name, value in objects.items())
                or _encoded_body({name: getattr(adapter, name) for name in values}) != value_binding
                or _encoded_body({"station": adapter.station_metadata.get(station)}) != metadata_binding
                or adapter.host not in (values["login_host"], values["gateway"])
                or adapter.client.follow_redirects
                or any(routes.get(child) != (station, "BAT_SYS") for child in children)
                or tuple(_selector_binding(c) for c in cabinets) != selectors):
            raise VendorError("vendor_device_identity_invalid")

    async def perform():
        nonlocal cabinets, children, selectors
        related = await read_snapshot(adapter,
            "/web/sems/sems-plant/api/equipments/" + quote(serial, safe="") + "/relatedDevices",
            params={"sn": serial, "deviceType": route[1], "pwId": station})
        check_route()
        cabinets = battery_groups(related)
        # No await between complete validation and the immutable selection snapshot.
        result = await inspect_cabinets(adapter, serial, station, cabinets, check_route,
                                        bind, requested=requested)
        return result

    def bind(targets):
        nonlocal children, selectors
        children = tuple(targets)
        selectors = tuple(_selector_binding(c) for c in cabinets)
        check_route()

    return await guarded_read(check_route, perform)


async def inspect_cabinets(adapter, serial, station, cabinets, check_route, bind, *, requested):
    indices, children, sections, selections, skipped, disconnected = set(), set(), [], [], 0, 0
    # Validate the complete selector set before sending any menu/cache request.
    # Section ordinals follow this response, including unavailable groups; they
    # are not physical battery IDs and must not shift when an earlier read fails.
    for number, cabinet in enumerate(cabinets, 1):
        child = cabinet.get("sn")
        if (type(child) is not str or not child or len(child) > 200 or child != child.strip()
                or not all(c.isprintable() for c in child) or child == serial or child in children
                or adapter.device_routes.get(child) != (station, "BAT_SYS")):
            invalid("battery_target_identity")
        children.add(child)
        raw_index = cabinet.get("no")
        index = None
        if raw_index is not None:
            if (type(raw_index) not in (str, int)
                    or type(raw_index) is int and raw_index.bit_length() > 106):
                invalid("battery_index")
            index = str(raw_index)
            if not re.fullmatch(r"0|[1-9][0-9]{0,31}", index) or index in indices:
                invalid("battery_index")
            indices.add(index)
        if cabinet.get("isConnected") is not None and type(cabinet["isConnected"]) is not bool:
            invalid("battery_connection")
        section = SettingsSection(number=number)
        sections.append(section)
        if cabinet.get("isConnected") is not True:
            disconnected += 1
            section.state, section.reason = "unavailable", "connection_unconfirmed"
            selections.append(None)
            continue
        # No default battery index: absent metadata is not battery 0 or 1.
        # translateCode is merely a label, not an identity prerequisite.
        if index is None:
            skipped += 1
            section.state, section.reason = "unavailable", "selection_missing"
            selections.append(None)
            continue
        selections.append((child, index))
    bind(sorted(children))
    stopped = False
    failures = {
        "goodwe_plus_request_rejected": "request_rejected",
        "vendor_rate_limited": "rate_limited",
        "vendor_backoff_active": "backoff",
    }
    advertised_pairs = Counter()
    observations = []

    async def read_group(path, body):
        check_route()
        if body.get("sn") != serial:
            raise VendorError("read_endpoint_not_allowed")
        token = _battery_permit.set(_BatteryReadPermit(adapter, asyncio.current_task(), path,
            _encoded_body(body), body["sn"], check_route))
        try:
            result = await read_snapshot(adapter, path, body=body)
        except VendorError:
            check_route()
            raise
        finally:
            _battery_permit.reset(token)
        check_route()
        return result

    for section, selection in zip(sections, selections, strict=True):
        if selection is None:
            continue
        if stopped:
            section.state, section.reason = "unavailable", "not_attempted"
            continue
        try:
            _, index = selection
            # Native BAT_SYS route.deviceSn is the child; route.batterySn is
            # the owning inverter. The wire addresses that parent plus batIndex.
            # Do not infer these roles from the misleading route field names.
            section.settings, readable = await inspect_group(
                serial, index, read_group, advertised_pairs, requested=requested)
            observations.extend(((address, function_id), item)
                                for address, (function_id, item) in readable.items())
        except VendorError as error:
            check_route()
            reason = failures.get(str(error))
            if reason is None:
                # Identity, malformed payloads, authentication and unknown
                # failures must never be downgraded to partial success.
                raise
            section.state, section.reason = "unavailable", reason
            stopped = reason in ("rate_limited", "backoff")
    check_route()
    # Both value endpoints address the parent and omit the battery index.
    # The same pair in two catalogues cannot identify one of those batteries.
    for pair, item in observations:
        if advertised_pairs[pair] > 1:
            item.value = None
            item.state = "ambiguous"
    reason = None
    if skipped:
        reason = "battery_index_unavailable"
    elif disconnected:
        reason = "battery_connection_unavailable"
    elif not cabinets:
        reason = "no_related_batteries"
    elif any(section.state != "read" for section in sections):
        reason = "partial_read"
    elif not any(section.settings for section in sections):
        reason = "empty_function_catalogue"
    return ConfigurationInspection(serial=serial, sections=sections, skipped_groups=skipped, reason=reason,
                                   source="VENDOR_REQUEST" if requested else "VENDOR_CACHE")


async def inspect_group(serial, index, read_group, advertised_pairs, *, requested=False):
    menu_body = {"sn": serial, "batIndex": index, "menuCode": 1, "module": "GENERAL_FUNCTIONS"}
    menu = await read_group(MENU, menu_body)
    if type(menu) is not dict or menu.get("sn") != serial:
        invalid("menu_parent_identity")
    rows = functions(menu)
    addresses, function_ids = {}, {}
    pairs = set()
    setting_keys = Counter(
        key for row in rows if isinstance(key := row.get("translateKey"), str) and key in KINDS
    )
    for row in rows:
        address = row.get("address")
        if isinstance(address, str):
            addresses[address] = addresses.get(address, 0) + 1
        function_id = row.get("id")
        if isinstance(function_id, str):
            function_ids[function_id] = function_ids.get(function_id, 0) + 1
            if isinstance(address, str):
                pairs.add((address, function_id))
    advertised_pairs.update(pairs)
    settings, readable, seen = [], {}, set()
    for row in rows:
        key = row.get("translateKey")
        kind = KINDS.get(key, "other") if isinstance(key, str) else "other"
        item = SettingObservation(kind=kind)
        if kind != "other":
            if key in seen:
                continue
            seen.add(key)
            if setting_keys[key] > 1:
                # An alias repeated in the vendor menu cannot select a unique
                # parameter. Isolate that field so independent fields stay readable.
                item.state = "ambiguous"
                settings.append(item)
                continue
        if kind in ("charge_start", "charge_stop"):
            item.state = "action"
        elif kind != "other":
            item.declared_range = declared_numeric_range(row)
            item.range_dependency = declared_range_dependency(row)
            address = native_id(row.get("address"), "menu_setting_address")
            function_id = native_id(row.get("id"), "menu_setting_function_id")
            # A whole-address observation needs an unambiguous function as well
            # as an unambiguous address. Reusing one function ID for two rows
            # cannot identify which advertised setting its value represents.
            # No multi-address/function or indexed-value contract is inferred.
            if (addresses[address] != 1 or function_ids[function_id] != 1 or
                    any(row.get(key, "") not in (None, "") for key in ("bitAddress", "dataIndex"))):
                item.state = "ambiguous"
            else:
                readable[address] = (function_id, item)
            # Units are display metadata only; never assume %, kW, or scaling.
            unit = row.get("unit")
            if unit in ("%", "W", "kW", "A", "V"):
                item.unit = unit
        settings.append(item)
    if readable:
        body = {"sn": serial, "addresses": list(readable),
                "addrFuncMap": {addr: row[0] for addr, row in readable.items()}}
        if requested:
            # Official explicit-read call includes bitAddresses, even when empty.
            # Do not fall back to the cache endpoint or its legacy response shape.
            body["bitAddresses"] = []
        result = await read_group(PARAMETERS if requested else CACHE, body)
        if requested and (not isinstance(result, dict) or "resultValues" not in result):
            invalid("requested_values_missing")
        values = cached_values(result, serial)
        for address, (_, item) in readable.items():
            value = values.get(address)
            if value is not None:
                item.value = parameter_value(value)
                if item.value is not None:
                    item.state = "reported" if requested else "cached"
    return settings, readable
