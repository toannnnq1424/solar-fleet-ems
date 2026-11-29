"""Bounded read of the SEMS+ HK inverter operation report, not the device chart."""

import math
import re
import time
from datetime import date
from decimal import Decimal, InvalidOperation

from ..device_charts import (
    MAX_OPERATION_DEVICES,
    OPERATION_INTERVALS,
    DeviceChart,
    DeviceChartSeries,
    DeviceOperationReport,
)
from ..domain import VendorError, utcnow
from ..transport_guard import guarded_read
from ..vendor_clock import monitoring_instant
from .goodwe_device_charts import calendar_day, chart_zone, inventory_token, revalidate_route, route
from .goodwe_station_history import constant_day_offset

PATH = "/sems/sems-report/api/report/inverter/real-time"
EVIDENCE = "GOODWE_SEMSPLUS_OPERATION_REPORT_20261111"
GROUP = "device_operation_report"
REPORT_CLOCK = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
CHANNELS = {
    "pAc": ("kW", "active_power", 1010, "ac"),
    "qAc": ("kVar", "reactive_power", 1050, "ac"),
    "pf": ("", "power_factor", 1340, "ac"),
    "pBat1": ("kW", "battery1_power", 2010, "bms1"),
    "soc1": ("%", "battery1_soc", 2020, "bms1"),
    "pBat2": ("kW", "battery2_power", 3010, "bms2"),
    "soc2": ("%", "battery2_soc", 3020, "bms2"),
    "pDiesel": ("kW", "generator_power", 4010, "power"),
}


def report_headers():
    base = [
        dict(field=key, translateKey=label, position=position, sortable=False)
        for key, label, position in (
            ("stationName", "station_name", 10), ("stationAddress", "station_address", 20),
            ("inverterSn", "inverter_sn", 40), ("inverterName", "inverter_name", 50),
        )
    ]
    groups = {}
    for key, (unit, label, position, group) in CHANNELS.items():
        groups.setdefault(group, []).append(
            dict(field=key, unit=unit, translateKey=label, position=position, sortable=False)
        )
    return [
        dict(field="base", sortable=False, includeFields=base),
        dict(field="real_time", sortable=False, includeFields=[
            dict(field=key, sortable=False, includeFields=values) for key, values in groups.items()
        ]),
    ]


def request_body(station, serials, day, interval):
    return {
        "reportCategorize": "INVERTER",
        "reportType": "REAL_TIME",
        "reportingPeriod": "day",
        "timeScale": interval,
        "startTime": day + " 00:00:00",
        "endTime": day + " 23:59:59",
        "sns": [{"stationId": station, "inverterSns": list(serials)}],
        "reportIndex": {"userTableHeaders": report_headers()},
    }


def valid_targets(adapter, serials, interval):
    if (type(interval) is not int or interval not in OPERATION_INTERVALS
            or not adapter.inventory_ready or not 1 <= len(serials) <= MAX_OPERATION_DEVICES
            or any(not isinstance(serial, str) for serial in serials) or len(set(serials)) != len(serials)):
        raise VendorError("invalid_operation_report_request")
    station, kind = route(adapter, serials[0])
    if any(route(adapter, serial) != (station, kind) for serial in serials):
        raise VendorError("vendor_device_identity_invalid")
    return station, kind


def authorize_read(adapter, body, params):
    """Pin the route to its one observed payload, rejecting direct arbitrary calls."""
    if params is not None or not isinstance(body, dict):
        raise VendorError("read_endpoint_not_allowed")
    target = body.get("sns")
    if (not isinstance(target, list) or len(target) != 1 or not isinstance(target[0], dict)
            or not isinstance(target[0].get("inverterSns"), list)):
        raise VendorError("read_endpoint_not_allowed")
    serials = tuple(target[0]["inverterSns"])
    interval = body.get("timeScale")
    station, kind = valid_targets(adapter, serials, interval)
    start = body.get("startTime")
    day = start[:10] if isinstance(start, str) else None
    anchor = calendar_day(day, "device_chart_day_out_of_range")
    # Validate the full site-local window in report(); cap the wire route too.
    if abs((utcnow().date() - anchor).days) > 31 or body != request_body(station, serials, day, interval):
        raise VendorError("read_endpoint_not_allowed")
    plants, routes = adapter.plant_ids, adapter.device_routes

    def check():
        for serial in serials:
            revalidate_route(adapter, serial, (station, kind), plants, routes)

    return check, serials


def validate_span(value, anchor, zone):
    if not isinstance(value, str) or not re.fullmatch(r"[+-]?[0-9]{1,2}(?:\.[0-9]{1,4})?", value):
        raise VendorError("device_chart_timezone_unavailable")
    try:
        seconds = Decimal(value) * -3600
        if not -50400 <= seconds <= 50400:
            raise InvalidOperation
        constant_day_offset(anchor, chart_zone(zone), float(seconds))
    except (InvalidOperation, VendorError, OverflowError):
        raise VendorError("device_chart_timezone_unavailable") from None


def parse_report(payload, *, station, serials, day, zone, interval):
    if not isinstance(payload, dict):
        raise VendorError("vendor_invalid_device_chart")
    rows, units = payload.get("pointData"), payload.get("metricUnitMap")
    if (not isinstance(rows, list) or len(rows) > len(serials)
            or not isinstance(units, dict) or len(units) > 96):
        raise VendorError("vendor_invalid_device_chart")
    seen, charts = set(), []
    anchor = date.fromisoformat(day)
    receipt = utcnow().isoformat()
    qualified_spans, clock_index = set(), {}
    for row in rows:
        identity = row.get("inverterBaseInfo") if isinstance(row, dict) else None
        serial = identity.get("inverterSn") if isinstance(identity, dict) else None
        if not isinstance(serial, str) or serial not in serials or serial in seen or identity.get("stationId") != station:
            raise VendorError("vendor_device_identity_invalid")
        seen.add(serial)
        span = identity.get("timeSpan")
        if not isinstance(span, str) or span not in qualified_spans:
            validate_span(span, anchor, zone)
            qualified_spans.add(span)
        points = row.get("metricPointData")
        if not isinstance(points, dict) or len(points) > 96:
            raise VendorError("vendor_invalid_device_chart")
        accepted, axis = {}, set()
        for code, (unit, label, _, _) in CHANNELS.items():
            if code not in points:
                continue
            cells = points[code]
            if not isinstance(cells, dict) or len(cells) > 1440 // interval:
                raise VendorError("vendor_invalid_device_chart_series")
            if (unit and units.get(code) != unit
                    and not (code not in units and all(value is None for value in cells.values()))):
                raise VendorError("vendor_invalid_device_chart_series")
            if not unit and units.get(code, "") != "":
                raise VendorError("vendor_invalid_device_chart_series")
            for clock, value in cells.items():
                if (not isinstance(clock, str) or not REPORT_CLOCK.fullmatch(clock)
                        or (int(clock[:2]) * 60 + int(clock[3:])) % interval):
                    raise VendorError("vendor_invalid_device_chart_clock")
                if value is not None and (
                    type(value) not in (int, float) or abs(value) > 1e15 or not math.isfinite(value)
                    or (unit == "%" and not 0 <= value <= 100)
                ):
                    raise VendorError("vendor_invalid_device_chart_value")
            axis.update(cells)
            accepted[code] = (cells, label, unit or "1")
        clock_keys = sorted(axis)
        for clock in clock_keys:
            if clock not in clock_index:
                stamp = monitoring_instant(f"{day} {clock}:00", zone)
                if stamp is None:
                    raise VendorError("vendor_invalid_device_chart_clock")
                clock_index[clock] = stamp.isoformat()
        charts.append(DeviceChart(
            serial=serial, group=GROUP, day=day, timezone=zone,
            timestamps=[clock_index[clock] for clock in clock_keys],
            series=[DeviceChartSeries(id=key, label=label, unit=unit, values=[cells.get(clock) for clock in clock_keys])
                    for key, (cells, label, unit) in accepted.items()],
            received_at=receipt, evidence_ids=[EVIDENCE],
        ))
    return DeviceOperationReport(day=day, interval_minutes=interval, charts=charts)


async def report(adapter, serials, day, interval):
    from .goodwe_plus import STATION_INFO

    station, kind = valid_targets(adapter, serials, interval)
    requested = calendar_day(day, "device_chart_day_out_of_range") if day is not None else None
    plants, routes = adapter.plant_ids, adapter.device_routes
    token = inventory_token(adapter)
    cache = adapter.device_operation_report_cache

    def check():
        for serial in serials:
            revalidate_route(adapter, serial, (station, kind), plants, routes)

    async def fetch():
        info_entry = adapter.info_cache.get(station)
        info = info_entry[1] if info_entry is not None and info_entry[0] > time.monotonic() else None
        zone = info.get("timeZone") if isinstance(info, dict) and info.get("stationId") == station else None
        for serial in serials:
            chart_info = adapter.device_chart_catalog_cache.get((serial, station, kind))
            if chart_info is not None and chart_info[0] > time.monotonic() and chart_info[3] is token:
                zone = chart_info[1]
                break
        if zone is None:
            info = await adapter.read(STATION_INFO, body={}, params={"stationId": station})
            if not isinstance(info, dict) or info.get("stationId") != station:
                raise VendorError("vendor_device_identity_invalid")
            zone = info.get("timeZone")
        today = utcnow().astimezone(chart_zone(zone)).date()
        anchor = requested or today
        if not 0 <= (today - anchor).days < 31:
            raise VendorError("device_chart_day_out_of_range")
        local_day = anchor.isoformat()
        key = (station, tuple(sorted(serials)), local_day, interval, zone)
        cached = cache.get(key)
        if cached is not None and cached[0] > time.monotonic() and cached[1] is token:
            return cached[2].model_copy(deep=True)
        payload = await adapter.read(PATH, body=request_body(station, serials, local_day, interval))
        result = parse_report(payload, station=station, serials=serials, day=local_day, zone=zone, interval=interval)
        check()
        if len(cache) >= 8:
            cache.pop(next(iter(cache)))
        cache[key] = (time.monotonic() + (60 if anchor == today else 300), token, result)
        return result.model_copy(deep=True)

    return await guarded_read(check, fetch)
