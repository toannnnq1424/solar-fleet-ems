"""Pure SVE monitoring row decoders; no transport, credentials or control.

Inputs are unwrapped rows, never endpoint envelopes. Discovery membership and
request authorization belong to the caller. Only reviewed fields are retained;
arbitrary payload members (including InvRealTimeInfo) are never copied.

Sources: docs/sve-monitoring-integration-plan-vi.md and the public client whose
entry bundle SHA-256 is dc974c2643ccde7b19787cc1235b6d3bbe7057d838959bb4274981a13dc88a90.
Field/unit observations use its GroupDevice, DeviceInfo and DeviceCharts chunks,
plus the sanitized InverterDetail contract documented during integration.
The directory and InverterDetail supply EToday/ETotal in Wh;
InverterDetailInfoNewone supplies kWh. These contracts must not be interchanged.
DeviceInfo ACDCInfo.Pdc is displayed directly as kW, while flow powers are
divided by 1000 to display kW. No direction is inferred from any field name.

dataList keys are endpoint-qualified native paths, not canonical metrics.
Missing fields are omitted; present invalid/missing values become None, never
zero. nativeMetadata records clocks, selected identity/firmware/state fields
and reading validity, not a raw payload. A combined collectionTime is available
only when every supplied nonempty source has the same unambiguous instant.
This prevents an undated flow/info response borrowing a detail timestamp.
DeviceReport keeps clocked counters and inverter-only display readings.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from decimal import Decimal, InvalidOperation
from typing import Any

from ..device_information import identity_text
from ..integration import (
    BatteryElectricalReadings,
    DeviceEnergyReport,
    DeviceReport,
    InverterElectricalReadings,
)
from ..vendor_clock import monitoring_instant, monitoring_zone

__all__ = ["normalize_station", "normalize_device", "normalize_latest", "normalize_timestamp"]

_EVIDENCE = "SVE_MONITORING_PUBLIC_CLIENT_20261111"
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", re.ASCII)
_OFFSET = re.compile(r"([+-])([0-9]{1,2}(?:\.[0-9]+)?)", re.ASCII)
_MAX_ARRAY = 64
_BMS_MIN_TEMPERATURE_C = -28
_BATTERY_1_DISPLAY = (0, 1, 3, 4)
_BATTERY_2_DISPLAY = (2, 3)

_DETAIL_UNITS = {"CurrPac": "W", "EToday": "Wh", "ETotal": "Wh", "Htotal": "Hrs"}
_INFO_UNITS = {
    "TotalDCpower": "W", "Peackpower": "W", "Tntc": "°C",
    "EToday": "kWh", "ETotal": "kWh",
    "Dailyself_userate": "%", "Dailyself_sufficiencyrate": "%",
    "ETDay": "kWh", "ETTotal": "kWh", "EFDay": "kWh", "EFTotal": "kWh",
    "ELDay": "kWh", "ELTotal": "kWh", "EPSDay": "kWh", "EPSTotal": "kWh",
    "GENDay": "kWh", "GENTotal": "kWh", "coupleDay": "kWh", "coupleTotal": "kWh",
    # DeviceInfo adee0e62 displays these as CT L1-L3 in W, separately from gridCurrpac.
    "rawl1": "W", "rawl2": "W", "rawl3": "W",
    "bmsChargeVolLimit": "V", "bmsChargeCurLimit": "A",
    "bmsDischargeVolLimit": "V", "bmsDishargeCurLimit": "A",
    "bms2ChargeVolLimit": "V", "bms2ChargeCurLimit": "A",
    "bms2DischargeVolLimit": "V", "bms2DishargeCurLimit": "A",
}
for _suffix in ("", "2"):
    for _field, _unit in {
        "volt": "V", "cur": "A", "toPbat": "W", "fromPbat": "W",
        "SOC": "%", "SOH": "%", "BMS_temp": "°C", "capacity": "Ah",
        "batChrg": "kWh", "batDischrg": "kWh",
        "Etotal_batChrg": "kWh", "Etotal_batDischrg": "kWh",
    }.items():
        _INFO_UNITS[_field + _suffix] = _unit
for _group in ("grid", "load", "eps", "gen", "couple"):
    for _field, _unit in {"Vac": "V", "Iac": "A", "Currpac": "W", "Fac": "Hz"}.items():
        _INFO_UNITS[_group + _field] = _unit

_ACDC_UNITS = {"Vdc": "V", "Idc": "A", "Pdc": "kW", "Pac": "W", "Vac": "V", "Iac": "A"}
_INFO_ARRAY_FIELDS = frozenset(
    group + field for group in ("grid", "load", "eps", "gen", "couple")
    for field in ("Vac", "Iac", "Currpac")
)
_FLOW_UNITS = {
    "TotalDCpower": "W", "Pbat": "W", "Pbat2": "W", "SOC": "%", "SOC2": "%",
    "epsCurrpac": "W", "gridCurrpac": "W", "loadCurrpac": "W",
    "genCurrpac": "W", "coupleCurrpac": "W",
    # No direct unit presentation was established in the flow chunk for these.
    "volt": None, "volt2": None, "genVac": None,
}
_METADATA_FIELDS = (
    "GoodsID", "GoodsName", "ModelName", "modelName", "ModelType", "Light", "type",
    "MDSPVersion", "CSBVersion", "FirmwareVersion", "CntVersion2", "CntVersion3",
    "BMS_version", "BMS_version2", "BMS_Status", "BMS_Status2", "DRMstatus",
    "protocolVersion", "Operatingstatus", "Operatingmode", "connectType", "Mode",
    "hybridWorkMode", "display", "CapacityMode", "brand", "brand2", "brandType", "brandType2",
    "Batterynum", "Batterynum2", "isHybrid", "isAliyun", "isIgen",
)


def _text(value: object) -> str | None:
    if not isinstance(value, str) or not value.strip() or len(value) > 512:
        return None
    return value


def _identity(value: object, error: str, *, serial: bool = False) -> str | int:
    if type(value) is int and not serial:
        return value
    if _text(value) is not None and value == value.strip():
        return value
    raise ValueError(error)


def _row(value: object) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise ValueError("sve_invalid_row")
    return value


def _zone(value: object) -> str | None:
    """SVE signed decimal-hour offsets are offsets, never timezone IDs."""
    if not isinstance(value, str) or len(value) > 128 or value in ("localtime", "posixrules"):
        return None
    if re.fullmatch(r"[+-][0-9]{2}:[0-9]{2}", value, re.ASCII):
        value = "UTC" + value
    match = _OFFSET.fullmatch(value)
    if match:
        try:
            numerator, denominator = Decimal(match[2]).as_integer_ratio()
            minutes, fraction = divmod(numerator * 60, denominator)
            if minutes > 840 or fraction:
                return None
            hours, remainder = divmod(minutes, 60)
            return f"UTC{match[1]}{hours:02d}:{remainder:02d}"
        except (InvalidOperation, ValueError, OverflowError):
            return None
    return value if monitoring_zone(value) is not None else None


def normalize_timestamp(value: object, *, source_timezone: str | None = None) -> float | None:
    """Return Unix seconds for an explicit ISO source clock, else None.

    Accepts the shared monitoring clock grammar (seconds required). Naive clocks
    need an explicit IANA zone, UTC offset or SVE signed decimal-hour offset.
    DST overlaps/gaps, numeric epochs of unknown units and invalid clocks remain
    unknown. Future clocks are preserved for the controller to flag; no now(),
    host timezone, freshness adjustment or receipt-time fallback is used.
    """
    instant = monitoring_instant(value, _zone(source_timezone))
    if instant is None:
        return None
    try:
        seconds = instant.timestamp()
        # The common measurement decoder accepts positive Unix seconds only.
        return seconds if math.isfinite(seconds) and 0 < seconds < 10_000_000_000 else None
    except (ValueError, OverflowError, OSError):
        return None


def _timezone(row: Mapping[str, object], fallback: str | None) -> object:
    # An explicitly bad/null device zone must not silently inherit another zone.
    return row["Timezone"] if "Timezone" in row else fallback


def _state(value: object) -> int | None:
    if type(value) is int and 0 <= value <= 999:
        return value
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,3}", value, re.ASCII):
        return int(value)
    return None


def normalize_station(
    row: Mapping[str, object], *, source_timezone: str | None = None,
) -> dict[str, Any]:
    """Decode one GroupList.AllGroupList row; reject invalid AutoID.

    GoodsTypeName is the plant name; GoodsName/ModelName are not substitutes.
    No account timezone code, country or host setting is interpreted as a zone.
    """
    row = _row(row)
    station_id = _identity(row.get("AutoID"), "sve_invalid_station_identity")
    return {"id": station_id, "name": _text(row.get("GoodsTypeName")) or str(station_id),
            "regionTimezone": _zone(_timezone(row, source_timezone))}


def normalize_device(
    row: Mapping[str, object], *, source_timezone: str | None = None,
) -> dict[str, Any]:
    """Decode one GroupDetailList.AllInverterList row; keep Light's native enum.

    This endpoint enumerates inverters, so deviceType is INVERTER. ModelType is
    retained as productId, never interpreted as a commissioned device profile.
    The caller's status decoder must preserve unknown Light enums (1 is online
    in the observed contract). Missing/invalid Light is None, never offline.
    """
    row = _row(row)
    serial = _identity(row.get("GoodsID"), "sve_invalid_device_identity", serial=True)
    product = row.get("ModelType")
    return {
        "deviceSn": serial, "deviceType": "INVERTER", "model": _text(row.get("ModelName")),
        "connectStatus": _state(row.get("Light")),
        "collectionTime": normalize_timestamp(row.get("DataTime"),
                                               source_timezone=_timezone(row, source_timezone)),
        "productId": product if type(product) in (str, int) and (type(product) is int or _text(product)) else None,
        "reportedName": _text(row.get("GoodsName")),
    }


def _number(value: object) -> tuple[float | None, str]:
    if value is None or isinstance(value, str) and (not value.strip() or value.strip() in ("-", "--", "—")):
        return None, "MISSING"
    if type(value) not in (str, int, float):
        return None, "INVALID"
    if isinstance(value, str) and (len(value) > 128 or not _NUMBER.fullmatch(value.strip())):
        return None, "INVALID"
    try:
        number = float(value)
        if number == 0 and isinstance(value, str) and Decimal(value.strip()) != 0:
            return None, "UNDERFLOW"
    except (InvalidOperation, ValueError, TypeError, OverflowError):
        return None, "INVALID"
    return (number, "VALID") if math.isfinite(number) else (None, "NONFINITE")


def _scalar_metadata(value: object) -> str | int | float | bool | None:
    if isinstance(value, str):
        return _text(value)
    if type(value) in (int, float, bool):
        return value if type(value) is bool or _number(value)[0] is not None else None
    return None


def _bms_reading(value: object, *, status: bool) -> tuple[str | int | None, str]:
    if value is None or isinstance(value, str) and value.strip() in ("", "-", "--", "—"):
        return None, "MISSING"
    if type(value) not in (str, int):
        return None, "INVALID"
    if status:
        # DeviceInfo renders a 16-bit status word. Keep the source token opaque.
        if type(value) is int and 0 <= value <= 0xffff:
            return value, "VALID"
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,16}", value) and int(value) <= 0xffff:
            return value, "VALID"
    elif type(value) is str and identity_text(value):
        return value, "VALID"
    elif type(value) is int and 0 <= value < 10**16:
        return value, "VALID"
    return None, "INVALID"


def _points(
    source: str, row: Mapping[str, object], units: Mapping[str, str | None],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    points, validity = [], {}

    def add(path, value, unit):
        number, state = _number(value)
        key = f"{source}.{path}"
        point = {"key": key, "value": number, "unit": unit}
        if (source == "InverterDetailInfoNewone" and path in ("BMS_temp", "BMS_temp2")
                and number is not None and number < _BMS_MIN_TEMPERATURE_C):
            # The reviewed SVE Information client displays "--" below this threshold.
            point["sourceValue"] = value
            point["value"] = None
            state = "SOURCE_UNAVAILABLE"
        points.append(point)
        validity[key] = state

    def field(path, value, unit, *, array=False, limit=_MAX_ARRAY):
        if array and isinstance(value, list) and len(value) <= limit:
            for index, item in enumerate(value):
                add(f"{path}[{index}]", item, unit)
            if not value:
                validity[f"{source}.{path}"] = "EMPTY"
        elif array:
            add(path, None, unit)
            validity[f"{source}.{path}"] = "INVALID"
        else:
            add(path, value, unit)

    for key, unit in units.items():
        if key in row:
            array = source == "InverterDetailInfoNewone" and key in _INFO_ARRAY_FIELDS
            field(key, row[key], unit, array=array)
    if source == "InverterDetailInfoNewone":
        for key in ("BMS_Status", "BMS_Status2", "BMS_version", "BMS_version2"):
            if key in row:
                path = f"{source}.{key}"
                value, validity[path] = _bms_reading(row[key], status=key.startswith("BMS_Status"))
                points.append({"key": path, "value": value, "unit": None})
        # The reviewed hybrid UI reads MPPTs from data; other products use
        # ACDCInfo, which also shows up to three AC phases.
        for container in ("ACDCInfo", "data"):
            if container not in row:
                continue
            acdc = row[container]
            if isinstance(acdc, Mapping):
                units = _ACDC_UNITS if container == "ACDCInfo" else {
                    key: _ACDC_UNITS[key] for key in ("Vdc", "Idc", "Pdc")}
                for key, unit in units.items():
                    if key in acdc:
                        field(f"{container}.{key}", acdc[key], unit, array=True,
                              limit=3 if key in ("Vac", "Iac") else _MAX_ARRAY)
            else:
                validity[f"{source}.{container}"] = "INVALID"
    return points, validity


def _ranged_number(raw, *, low=0, high=math.inf):
    value, _ = _number(raw)
    return value if value is not None and low <= value <= high else None


def _inverter_ports(row, connect_type):
    # Device Information displays these arrays as phase readings, in watts.
    # A partial phase set cannot stand in for the measured port total.
    ports = {}
    for native, key in (("loadCurrpac", "load_w"), ("epsCurrpac", "backup_w"),
                        ("gridCurrpac", "grid_magnitude_w")):
        phases = row.get(native)
        if not isinstance(phases, list) or not 1 <= len(phases) <= 3:
            continue
        watts = [_number(item)[0] for item in phases]
        if any(value is None or (key != "grid_magnitude_w" and value < 0) for value in watts):
            continue
        total = abs(sum(watts))
        if math.isfinite(total):
            ports[key] = total
    # Type 2 shows only battery port 2. Keep the legacy port 1 fallback
    # on responses that do not identify a display type.
    if connect_type != 2:
        for native, key in (("SOC", "battery1_soc"), ("toPbat", "battery1_charge_w"),
                            ("fromPbat", "battery1_discharge_w")):
            value = _ranged_number(row.get(native), high=100 if native == "SOC" else math.inf)
            if value is not None:
                ports[key] = value
    if connect_type in _BATTERY_2_DISPLAY:
        soc = _ranged_number(row.get("SOC2"), high=100)
        if soc is not None:
            ports["battery2_soc"] = soc
    return ports


def _battery_electrical(row, suffix):
    battery = BatteryElectricalReadings(
        voltage_v=_ranged_number(row.get(f"volt{suffix}")),
        temperature_c=_ranged_number(row.get(f"BMS_temp{suffix}"), low=_BMS_MIN_TEMPERATURE_C),
        bms_soh_pct=(_ranged_number(row.get(f"SOH{suffix}"), high=100)
                     if row.get(f"brand{suffix}") != "Lead-Acid battery" else None),
    )
    return battery if battery.model_dump(exclude_none=True) else None


def _grid_phases(row):
    # DeviceInfo displays these vectors by index. Raw CT channels have separate
    # keys and the installed metering boundary is outside this response.
    phases = {}
    for native, key, low in (("gridVac", "voltage_v", 0), ("gridIac", "current_a", -math.inf),
                             ("gridCurrpac", "reported_power_w", -math.inf)):
        values = row.get(native)
        if not isinstance(values, list) or len(values) > 3:
            continue
        for index, raw in enumerate(values, 1):
            if (value := _ranged_number(raw, low=low)) is not None:
                phases.setdefault(f"L{index}", {})[key] = value
    return dict(sorted(phases.items()))


def _report(serial: str, sources: list[tuple[str, Mapping[str, object], dict]]) -> dict | None:
    """Do not treat CurrPac as reviewed AC output, or a peak as rated power."""
    values: dict[str, Any] = {}
    periods: dict[str, DeviceEnergyReport] = {}
    conflicts = set()
    used_clocks = set()
    for name, row, meta in sources:
        if name == "InverterDetailInfoNewone":
            # DeviceInfo adee0e62 selects its battery panels from connectType.
            connect_type = _state(row.get("connectType"))
            if ports := _inverter_ports(row, connect_type):
                values["received_ports"] = ports
            pv_input = _ranged_number(row.get("TotalDCpower"))
            if pv_input is not None:
                values["received_pv_input_w"] = pv_input
            electrical = InverterElectricalReadings(
                solar_w=pv_input,
                grid_frequency_hz=_ranged_number(row.get("gridFac")),
                grid_phases=_grid_phases(row),
                battery=_battery_electrical(row, "") if connect_type in _BATTERY_1_DISPLAY else None,
                battery2=_battery_electrical(row, "2") if connect_type in _BATTERY_2_DISPLAY else None,
            )
            if electrical.model_dump(exclude_none=True, exclude_defaults=True):
                values["electrical"] = electrical
        if name == "getHybridFlowgraph" or meta["collectionTime"] is None:
            continue
        candidates = {}
        if name == "InverterDetailInfoNewone":
            temperature, _ = _number(row.get("Tntc"))
            if temperature is not None:
                candidates["temperature_c"] = temperature
        # Detail header uses Wh; InfoNewone's PV counters use kWh.
        for field, period in (("EToday", "today"), ("ETotal", "total")):
            energy, _ = _number(row.get(field))
            if energy is None or energy < 0 or period in conflicts:
                continue
            if name == "InverterDetail":
                energy /= 1000
            # Do not merge a differently dated endpoint into this report.
            if used_clocks and meta["collectionTime"] not in used_clocks:
                continue
            if period in periods:
                if energy != periods[period].generation_kwh:
                    periods.pop(period)
                    conflicts.add(period)
                continue
            periods[period] = DeviceEnergyReport(generation_kwh=energy)
            used_clocks.add(meta["collectionTime"])
        if candidates and (not used_clocks or meta["collectionTime"] in used_clocks):
            values.update(candidates)
            used_clocks.add(meta["collectionTime"])
    if not values and not periods:
        return None
    clock = next((meta["sourceClock"] for _, _, meta in sources if meta["collectionTime"] in used_clocks), None)
    return DeviceReport(serial=serial, **values, periods=periods, counters_available=bool(periods),
                        source_clock=clock, evidence_ids=[_EVIDENCE]).model_dump(mode="json", exclude_none=True)


def normalize_latest(
    device_sn: str, *, detail: Mapping[str, object] | None = None,
    info: Mapping[str, object] | None = None, flow: Mapping[str, object] | None = None,
    source_timezone: str | None = None,
) -> dict[str, Any]:
    """Decode separately unwrapped InverterDetail, InfoNewone and flow rows.

    The caller supplies the already authorized device serial and its explicit
    inventory/account timezone. A present GoodsID must match exactly; a missing
    endpoint identity is permitted only because the caller binds the request.
    Malformed rows/identity mismatches raise sanitized ValueError codes.

    No source clock is filled from another endpoint. nativeMetadata.sources
    retains per-endpoint sourceClock/sourceTimezone/collectionTime, selected
    scalar fields and readingValidity. collectionTime is Unix seconds, or None
    for missing/conflicting clocks. A caller needing one timestamp per source
    can invoke this helper separately. Empty results have no synthetic points.
    """
    serial = _identity(device_sn, "sve_invalid_device_identity", serial=True)
    sources, points, clocks = [], [], []
    device_state = None
    state_seen = False
    for name, raw, units in (
        ("InverterDetail", detail, _DETAIL_UNITS),
        ("InverterDetailInfoNewone", info, _INFO_UNITS),
        ("getHybridFlowgraph", flow, _FLOW_UNITS),
    ):
        if raw is None:
            continue
        row = _row(raw)
        if "GoodsID" in row and _identity(row["GoodsID"], "sve_invalid_device_identity", serial=True) != serial:
            raise ValueError("sve_device_identity_mismatch")
        if not row:
            continue
        source_clock = _text(row.get("DataTime"))
        source_zone = _timezone(row, source_timezone)
        timestamp = normalize_timestamp(row.get("DataTime"), source_timezone=source_zone)
        native_points, validity = _points(name, row, units)
        meta = {
            "sourceClock": source_clock, "sourceTimezone": _text(source_zone),
            "collectionTime": timestamp,
            "fields": {key: _scalar_metadata(row[key]) for key in _METADATA_FIELDS if key in row},
            "readingValidity": validity,
        }
        if "DataTime" in row and source_clock is None:
            # Keep numeric zero/booleans visible as invalid source metadata,
            # without inventing an epoch unit or copying malformed containers.
            meta["sourceClockValue"] = _scalar_metadata(row["DataTime"])
        sources.append((name, row, meta))
        points.extend(native_points)
        clocks.append(timestamp)
        if not state_seen and "Light" in row:
            device_state, state_seen = _state(row["Light"]), True
    common_clock = clocks[0] if clocks and clocks[0] is not None and all(t == clocks[0] for t in clocks) else None
    result = {
        "deviceSn": serial, "deviceState": device_state, "collectionTime": common_clock,
        "dataList": points, "nativeMetadata": {"sources": {name: meta for name, _, meta in sources}},
    }
    report = _report(serial, sources)
    if report is not None:
        result["reported"] = report
    return result
