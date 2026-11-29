"""Independent V3 named-setting projection from pinned official SEMS+ client.

No copied client, register arithmetic, virtual-target fallback or remote setter.
"""

import math
import re

from ..domain import VendorError
from ..mode_settings import ConfiguredSlot, ModeConfiguration, ModeSettingsReport
from .goodwe_operating_mode import MODE_READ
from .goodwe_settings import MENU
from .goodwe_settings_catalogue import RELATED

SCHEME = "/web/sems/sems-remote/api/v2/address/remote/get-work-mode"
FEATURES = {
    "selfUseMode": "self_use",
    "backupMode": "backup",
    "TOUMode": "tou",
    "peakShaveMode": "peak_shaving",
    "delayMode": "delayed_charge",
    "offGridMode": "off_grid",
}
NAMES = {
    "self_use": "SelfConsumption",
    "backup": "Backup",
    "tou": "TOUModeEnable",
    "off_grid": "OffGridEnable",
}
FUNCTION_NAMES = frozenset(
    {*NAMES.values(), "DemandOrDelayed1", "DemandOrDelayed2", *[f"TOU{i}" for i in range(1, 13)]}
)


def invalid():
    raise VendorError("vendor_invalid_mode_settings")


def integer(value):
    return value if type(value) is int else None


def number(value, *, low=0, high=None):
    if type(value) not in (int, float):
        return None
    try:
        value = float(value)
    except (ValueError, OverflowError):
        return None
    return value if math.isfinite(value) and value >= low and (high is None or value <= high) else None


def flag(value):
    return {0: False, 1: True}.get(integer(value))


def clock(value, end=False):
    pattern = r"(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]|24:00)" if end else r"(?:[01][0-9]|2[0-3]):[0-5][0-9]"
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def calendar(value, bound):
    if (
        not isinstance(value, list)
        or len(value) > bound
        or any(type(v) is not int or not 0 <= v < bound for v in value)
    ):
        return None
    return value if len(value) == len(set(value)) else None


def configured(start, end, days):
    return bool(days or start != end) if start is not None and end is not None and days is not None else None


def visible_modes(data):
    if not isinstance(data, dict) or not isinstance(data.get("functionMenus"), dict):
        invalid()
    children = data["functionMenus"].get("children")
    if not isinstance(children, list) or len(children) > 24 or any(not isinstance(c, dict) for c in children):
        invalid()
    modes = []
    for child in children:
        key = child.get("funcKey")
        if (
            type(child.get("visible")) is int
            and child["visible"] == 0
            and isinstance(key, str)
            and key in FEATURES
        ):
            kind = FEATURES[key]
            if kind in modes:
                invalid()
            modes.append(kind)
    return modes


def values(data, serial, names):
    if not isinstance(data, dict) or ("sn" in data and data["sn"] != serial):
        invalid()
    items = data.get("items")
    if not isinstance(items, list) or len(items) > len(names):
        invalid()
    result = {}
    for item in items:
        if not isinstance(item, dict):
            invalid()
        name = item.get("functionName")
        if (
            not isinstance(name, str)
            or name not in names
            or name in result
            or not isinstance(item.get("value"), dict)
        ):
            invalid()
        result[name] = item["value"]
    return result


def decode(data, serial, kinds, names):
    source = values(data, serial, names)
    modes = []
    slots = []
    for kind in kinds:
        state = "unknown"
        row = source.get(NAMES.get(kind), {})
        field = {"backup": "BackupModeEnable", "tou": "TOUModeEnable", "off_grid": "OffGridEnable"}.get(kind)
        if kind == "self_use":
            state = "default"  # Advertised V3 base mode, not actual operating state.
        elif field:
            enabled = flag(row.get(field))
            state = "unknown" if enabled is None else "enabled" if enabled else "disabled"
        elif kind in ("peak_shaving", "delayed_charge"):
            codes = [
                integer(source.get(f"DemandOrDelayed{i}", {}).get(f"DemandOrDelayedWeekEnable{i}"))
                for i in (1, 2)
            ]
            on = 252 if kind == "peak_shaving" else 250
            if on in codes:
                state = "enabled"
            elif all(c in (252, 3, 250, 5) for c in codes):
                state = "disabled"
        modes.append(
            ModeConfiguration(
                kind=kind,
                state=state,
                **(
                    {
                        "grid_charge_enabled": flag(row.get("BackupChargeModelEnable")),
                        "grid_charge_power_pct": number(row.get("BackupPChargeP"), high=100),
                    }
                    if kind == "backup"
                    else {}
                ),
            )
        )
    if "tou" in kinds:
        for i in range(1, 13):
            row = source.get(f"TOU{i}")
            if row is None:
                continue
            start, end = clock(row.get(f"TOUStart{i}")), clock(row.get(f"TOUEnd{i}"), True)
            days = calendar(row.get(f"TOUWeek{i}"), 7)
            rawmonths = calendar(row.get(f"TOUMonth{i}"), 13)
            months = [m for m in rawmonths if m != 12] if rawmonths is not None else None
            power = number(row.get(f"ChargeDischargePW{i}"), low=-1000, high=1000)
            direction = None if power is None else "charge" if power <= 0 else "discharge"
            basis = (
                None
                if rawmonths is None or direction is None
                else "export"
                if direction == "discharge" and 12 in rawmonths
                else "battery"
            )
            slots.append(
                ConfiguredSlot(
                    kind="tou",
                    number=i,
                    enabled={249: True, 6: False}.get(integer(row.get(f"TOUWeekEnable{i}"))),
                    configured=configured(start, end, days),
                    start=start,
                    end=end,
                    weekdays=days,
                    months=months,
                    direction=direction,
                    power_pct=abs(power) / 10 if power is not None else None,
                    soc_pct=number(row.get(f"ChargeCutOffSet{i}"), high=100),
                    power_basis=basis,
                )
            )
    for i in (1, 2):
        row = source.get(f"DemandOrDelayed{i}", {})
        code = integer(row.get(f"DemandOrDelayedWeekEnable{i}"))
        kind = "peak_shaving" if code in (252, 3) else "delayed_charge" if code in (250, 5) else None
        if kind not in kinds or kind is None:
            continue
        start, end = (
            clock(row.get(f"DemandOrDelayedStart{i}")),
            clock(row.get(f"DemandOrDelayedEnd{i}"), True),
        )
        days = calendar(row.get(f"DemandOrDelayedWeek{i}"), 7)
        limit = number(
            row.get(f"DemandOrDelayedPowerLimit{i}"), high=1000 if kind == "delayed_charge" else None
        )
        slots.append(
            ConfiguredSlot(
                kind=kind,
                number=i,
                enabled=code in (252, 250),
                configured=configured(start, end, days),
                start=start,
                end=end,
                weekdays=days,
                months=calendar(row.get(f"DemandOrDelayedMonth{i}"), 12),
                soc_pct=number(row.get(f"DemandOrDelayedSOC{i}"), high=100),
                import_limit_kw=limit if kind == "peak_shaving" else None,
                power_pct=limit / 10 if kind == "delayed_charge" and limit is not None else None,
            )
        )
    return ModeSettingsReport(serial=serial, modes=modes, slots=slots)


async def read_settings(adapter, serial):
    route = adapter.device_routes.get(serial)
    if not route or not adapter.inventory_ready or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] not in adapter.mode_settings_types:
        raise VendorError("adapter_feature_not_implemented")

    def check():
        if (
            not adapter.inventory_ready
            or adapter.device_routes.get(serial) != route
            or route[0] not in adapter.plant_ids
        ):
            raise VendorError("vendor_device_identity_invalid")

    async def read(path, body=None, params=None):
        check()
        adapter.settings_read_permit = (path, params if path == SCHEME else body)
        try:
            result = await adapter.read(path, body=body, params=params)
        finally:
            adapter.settings_read_permit = None
        check()
        return result

    identity = await read(RELATED, {"sn": serial, "menuCode": 0})
    if not isinstance(identity, dict) or not isinstance(identity.get("sn"), str):
        invalid()
    if identity["sn"] != serial:
        return ModeSettingsReport(serial=serial, reason="remote_target_unverified")
    scheme = await read(SCHEME, params={"sn": serial})
    if not isinstance(scheme, dict):
        invalid()
    if scheme.get("workMode") != "3.0":
        return ModeSettingsReport(serial=serial, reason="scheme_unverified")
    kinds = visible_modes(await read(MENU, {"sn": serial, "module": "WORK_MODE", "menuCode": 0}))
    if not kinds:
        return ModeSettingsReport(serial=serial, reason="no_visible_modes")
    names = [name for kind, name in NAMES.items() if kind in kinds and kind != "self_use"]
    if any(k in kinds for k in ("peak_shaving", "delayed_charge")):
        names.extend(["DemandOrDelayed1", "DemandOrDelayed2"])
    if "tou" in kinds:
        names.extend(f"TOU{i}" for i in range(1, 13))
    if not names:
        return ModeSettingsReport(serial=serial, modes=[ModeConfiguration(kind="self_use", state="default")])
    adapter.mode_settings_functions = tuple(names)
    try:
        result = await read(MODE_READ, {"sn": serial, "functionName": names})
    finally:
        adapter.mode_settings_functions = None
    return decode(result, serial, kinds, names)
