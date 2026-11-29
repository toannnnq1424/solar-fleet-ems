"""Independently implemented HK SEMS+ device chart read contract, 2026-10-13.

Native units/signs are retained. This is not a canonical telemetry mapping.
"""

import math
import re
import time
from datetime import date, timedelta
from urllib.parse import quote

from ..device_charts import (
    DeviceChart,
    DeviceChartCatalog,
    DeviceChartGroup,
    DeviceChartSeries,
    DeviceStatusSegment,
)
from ..domain import VendorError, utcnow
from ..vendor_clock import monitoring_instant, monitoring_zone

EVIDENCE = "GOODWE_SEMSPLUS_DEVICE_CHART_20261013"
GROUPS = {
    "operation_area": "operation",
    "mppt_curve": "mppt",
    "electricity_histogram": "energy",
    "work_status_pie": "status",
}
ENERGY = {
    "proPvStats": "generated_energy",
    "proCharStats": "charging_energy",
    "proDischarStats": "discharging_energy",
}
STATES = [
    "offline",
    "online",
    "fault",
    "standby",
    "shutdown",
    "running",
    "charging",
    "discharging",
    "idle",
    "maintenance",
]
PERIOD_EVIDENCE = "GOODWE_SEMSPLUS_DEVICE_PERIOD_20261014"
OPERATION_UNITS = {"pAc": "kW", "pDc": "kW", "pBat1": "kW", "pBat2": "kW", "soc1": "%", "soc2": "%"}
PREFIX = "/web/sems/sems-plant/api/"
CURRENT_PERIOD_CACHE_SECONDS = 60  # Local account pacing, not a vendor freshness SLA.


def route(adapter, serial):
    validate_serial(serial)
    item = adapter.device_routes.get(serial)
    if not item or item[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if adapter.region != "hk" or item[1] != "INVERTER":
        raise VendorError("adapter_feature_not_implemented")
    return item


def validate_serial(serial):
    if not isinstance(serial, str) or not serial.strip() or len(serial) > 200:
        raise VendorError("vendor_device_identity_invalid")


def calendar_day(value, error="vendor_invalid_device_chart_range"):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    # Never expose Pydantic's input-bearing validation errors to callers.
    raise VendorError(error)


def chart_zone(zone):
    if not isinstance(zone, str) or not zone or len(zone) > 100:
        raise VendorError("device_chart_timezone_unavailable")
    try:
        tz = monitoring_zone(zone)
    except OSError:
        tz = None
    if tz is None:
        raise VendorError("device_chart_timezone_unavailable")
    return tz


def revalidate_route(adapter, serial, expected, plants, routes):
    if (
        adapter.plant_ids is not plants
        or adapter.device_routes is not routes
        or route(adapter, serial) != expected
    ):
        raise VendorError("vendor_device_identity_invalid")


def inventory_token(adapter):
    current = getattr(adapter, "_device_chart_inventory", None)
    if current is None or current[0] is not adapter.plant_ids or current[1] is not adapter.device_routes:
        current = (adapter.plant_ids, adapter.device_routes, object())
        adapter._device_chart_inventory = current
    # Cache entries keep only the token, not up to 32 old fleet inventories.
    return current[2]


async def catalog(adapter, serial):
    station, kind = route(adapter, serial)
    plants, routes = adapter.plant_ids, adapter.device_routes
    token = inventory_token(adapter)
    cache_key = (serial, station, kind)
    cached = adapter.device_chart_catalog_cache.get(cache_key)
    if (
        cached is None
        or cached[0] <= time.monotonic()
        or cached[3] is not token
    ):
        info = await adapter.read(
            PREFIX + "portal/stations/basic/info", body={}, params={"stationId": station}
        )
        revalidate_route(adapter, serial, (station, kind), plants, routes)
        if not isinstance(info, dict) or info.get("stationId") != station:
            raise VendorError("vendor_device_identity_invalid")
        zone = info.get("timeZone")
        chart_zone(zone)
        config = await adapter.read(
            PREFIX + "equipments/" + quote(serial, safe="") + "/getMetricConfig",
            params={"sn": serial, "deviceType": kind, "pwId": station, "module": "chart"},
        )
        revalidate_route(adapter, serial, (station, kind), plants, routes)
        if (
            not isinstance(config, dict)
            or not isinstance(config.get("groups"), list)
            or len(config["groups"]) > 50
        ):
            raise VendorError("vendor_invalid_device_chart_catalog")
        groups, seen = [], set()
        for group in config["groups"]:
            if not isinstance(group, dict):
                raise VendorError("vendor_invalid_device_chart_catalog")
            key = group.get("code")
            if not isinstance(key, str) or key not in GROUPS:
                continue
            if key in seen:
                raise VendorError("vendor_invalid_device_chart_catalog")
            seen.add(key)
            label = group.get("alias")
            groups.append(
                DeviceChartGroup(
                    id=key,
                    kind=GROUPS[key],
                    periods=["day", "week", "month"] if key == "electricity_histogram" else ["day"],
                    label=label[:200] if isinstance(label, str) and label.strip() else key,
                )
            )
        cached = (time.monotonic() + 900, zone, groups, token)
        # Bounded independently of the potentially larger inventory.
        if len(adapter.device_chart_catalog_cache) >= 32:
            adapter.device_chart_catalog_cache.pop(next(iter(adapter.device_chart_catalog_cache)))
        adapter.device_chart_catalog_cache[cache_key] = cached
    return DeviceChartCatalog(
        serial=serial,
        timezone=cached[1],
        today=utcnow().astimezone(chart_zone(cached[1])).date().isoformat(),
        groups=cached[2],
        refresh_interval_seconds=CURRENT_PERIOD_CACHE_SECONDS,
    ).model_copy(deep=True)


def parse_chart(data, *, serial, group, day, zone, period="day", start_day=None, end_day=None):
    validate_serial(serial)
    if group not in ("operation_area", "mppt_curve", "electricity_histogram") or period not in (
        ("day", "week", "month") if group == "electricity_histogram" else ("day",)
    ):
        raise VendorError("device_chart_group_unavailable")
    anchor = calendar_day(day)
    if (start_day is None) != (end_day is None):
        raise VendorError("vendor_invalid_device_chart_range")
    start = calendar_day(start_day) if start_day is not None else anchor
    end = calendar_day(end_day) if end_day is not None else anchor
    if (
        not start <= anchor <= end
        or (end - start).days > 30
        or (period == "day" and (start != anchor or end != anchor))
    ):
        raise VendorError("vendor_invalid_device_chart_range")
    if (
        not isinstance(data, dict)
        or not isinstance(data.get("xAxis"), list)
        or not isinstance(data.get("yAxis"), list)
    ):
        raise VendorError("vendor_invalid_device_chart")
    if len(data["xAxis"]) > 1500 or len(data["yAxis"]) > 96:
        raise VendorError("vendor_invalid_device_chart")
    tz = chart_zone(zone)
    timestamps, previous = [], None
    energy = group == "electricity_histogram"
    start_day, end_day = start.isoformat(), end.isoformat()
    for row in data["xAxis"]:
        raw = row.get("xAxi") if isinstance(row, dict) else None
        if energy and isinstance(raw, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            raw += " 00:00:00"
        elif energy:
            raise VendorError("vendor_invalid_device_chart_clock")
        stamp = monitoring_instant(raw, zone)
        if (
            stamp is None
            or not start_day <= stamp.astimezone(tz).date().isoformat() <= end_day
            or (previous is not None and stamp <= previous)
        ):
            raise VendorError("vendor_invalid_device_chart_clock")
        timestamps.append(stamp.isoformat())
        previous = stamp
    series, seen = [], set()
    for row in data["yAxis"]:
        if not isinstance(row, dict):
            raise VendorError("vendor_invalid_device_chart")
        code = row.get("code")
        if not isinstance(code, str):
            raise VendorError("vendor_invalid_device_chart")
        # Only channels 1..8 are established by the scoped chart evidence.
        match = re.fullmatch(r"MPPT-([1-8]):(Ppv|Vpv|Ipv)", code)
        unit = (
            ("kWh" if code in ENERGY else None)
            if energy
            else (
                OPERATION_UNITS.get(code)
                if group == "operation_area"
                else ({"Ppv": "kW", "Vpv": "V", "Ipv": "A"}[match[2]] if match else None)
            )
        )
        if unit is None:
            continue  # Unknown factors do not gain semantics through their aliases.
        values = row.get("data")
        if (
            code in seen
            or row.get("unit") != unit
            or not isinstance(values, list)
            or len(values) != len(timestamps)
        ):
            raise VendorError("vendor_invalid_device_chart_series")
        seen.add(code)
        for value in values:
            if value is None:
                continue
            try:
                finite = type(value) in (int, float) and math.isfinite(value)
            except OverflowError:
                finite = False
            if (
                not finite
                or (unit == "%" and not 0 <= value <= 100)
                or ((energy or group == "mppt_curve" or code == "pDc") and value < 0)
            ):
                raise VendorError("vendor_invalid_device_chart_value")
        label = row.get("alias")
        series.append(
            DeviceChartSeries(
                id=code,
                label=ENERGY[code]
                if energy
                else (label[:200] if isinstance(label, str) and label.strip() else code),
                unit=unit,
                values=values,
            )
        )
    return DeviceChart(
        serial=serial,
        group=group,
        day=day,
        period=period,
        start_day=start_day,
        end_day=end_day,
        timezone=zone,
        timestamps=timestamps,
        series=series,
        evidence_ids=[PERIOD_EVIDENCE if energy else EVIDENCE],
        received_at=utcnow().isoformat(),
    )


def parse_status(data, *, serial, day, zone):
    validate_serial(serial)
    anchor = calendar_day(day)
    tz = chart_zone(zone)
    if not isinstance(data, list) or len(data) > 1500:
        raise VendorError("vendor_invalid_device_status")
    segments = []
    for row in data:
        if not isinstance(row, dict):
            raise VendorError("vendor_invalid_device_status")
        minutes = []
        for key in ("start", "end"):
            value = row.get(key)
            if not isinstance(value, str) or not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", value):
                raise VendorError("vendor_invalid_device_status_clock")
            hour, minute = map(int, value.split(":"))
            minutes.append(hour * 60 + minute)
        start, end = minutes
        end = end or 1440  # Official client represents midnight end as 00:00.
        code = row.get("type")
        if type(code) is not int or not -1 <= code <= 9999 or start >= end:
            raise VendorError("vendor_invalid_device_status")
        segments.append(
            DeviceStatusSegment(
                start_minute=start,
                end_minute=end,
                state=STATES[code] if 0 <= code < len(STATES) else "unknown",
                native_code=str(code),
            )
        )
    segments.sort(key=lambda item: item.start_minute)
    previous = 0
    now = utcnow().astimezone(tz)
    if anchor > now.date():
        raise VendorError("vendor_invalid_device_status_clock")
    midnight = monitoring_instant(day + " 00:00:00", zone)
    next_midnight = monitoring_instant((anchor + timedelta(days=1)).isoformat() + " 00:00:00", zone)
    # HH:mm intervals cannot identify a DST fold or represent a 23/25-hour day.
    # The evidenced status contract and shared minute grid cover 24-hour days only.
    if midnight is None or next_midnight is None or next_midnight - midnight != timedelta(days=1):
        raise VendorError("vendor_invalid_device_status_clock")
    for segment in segments:
        if segment.start_minute < previous or (
            day == now.date().isoformat() and segment.end_minute > now.hour * 60 + now.minute + 5
        ):
            raise VendorError("vendor_invalid_device_status_clock")
        previous = segment.end_minute
    return DeviceChart(
        serial=serial,
        group="work_status_pie",
        day=day,
        timezone=zone,
        timestamps=[],
        series=[],
        segments=segments,
        start_day=day,
        end_day=day,
        evidence_ids=[PERIOD_EVIDENCE],
        received_at=utcnow().isoformat(),
    )


async def chart(adapter, serial, group, day, period="day"):
    station, kind = route(adapter, serial)
    plants, routes = adapter.plant_ids, adapter.device_routes
    token = inventory_token(adapter)
    anchor = calendar_day(day, "device_chart_day_out_of_range")
    info = await catalog(adapter, serial)
    revalidate_route(adapter, serial, (station, kind), plants, routes)
    age = (date.fromisoformat(info.today) - anchor).days
    if not 0 <= age < info.max_days:
        raise VendorError("device_chart_day_out_of_range")
    selected = next((g for g in info.groups if g.id == group), None)
    if selected is None or period not in selected.periods:
        raise VendorError("device_chart_group_unavailable")
    start = (
        anchor - timedelta(days=anchor.weekday())
        if period == "week"
        else anchor.replace(day=1)
        if period == "month"
        else anchor
    )
    end = (
        min(date.fromisoformat(info.today), start + timedelta(days=6))
        if period == "week"
        else min(
            date.fromisoformat(info.today),
            (start.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1),
        )
        if period == "month"
        else anchor
    )
    key = (serial, station, kind, group, day, period, info.timezone, start, end)
    cached = adapter.device_chart_cache.get(key)
    if (
        cached is not None
        and cached[0] > time.monotonic()
        and cached[2] is token
    ):
        return cached[1].model_copy(deep=True)
    if group == "work_status_pie":
        payload = await adapter.read(
            PREFIX + "equipments/" + quote(serial, safe="") + "/work-status-chart",
            params={"stationId": station, "date": day},
        )
        result = parse_status(payload, serial=serial, day=day, zone=info.timezone)
    else:
        result = await read_series(
            adapter, serial, station, kind, group, day, period, start, end, info.timezone
        )
    revalidate_route(adapter, serial, (station, kind), plants, routes)
    if len(adapter.device_chart_cache) >= 16:
        adapter.device_chart_cache.pop(next(iter(adapter.device_chart_cache)))
    ttl = CURRENT_PERIOD_CACHE_SECONDS if end.isoformat() == info.today else 300
    adapter.device_chart_cache[key] = (time.monotonic() + ttl, result, token)
    return result.model_copy(deep=True)


async def read_series(adapter, serial, station, kind, group, day, period, start, end, zone):
    payload = await adapter.read(
        PREFIX + "portal/equipments/" + quote(serial, safe="") + "/timeSeriesData",
        body={
            "sn": serial,
            "deviceType": kind,
            "stationId": station,
            "group": group,
            "module": "chart",
            "startDateTime": start.isoformat() + " 00:00:00",
            "endDateTime": end.isoformat() + " 23:59:59",
            "timeGranularity": "2" if group == "electricity_histogram" else "1",
        },
    )
    return parse_chart(
        payload,
        serial=serial,
        group=group,
        day=day,
        zone=zone,
        period=period,
        start_day=start.isoformat(),
        end_day=end.isoformat(),
    )
