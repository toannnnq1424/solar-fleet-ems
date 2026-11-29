"""Explicit, bounded SEMS+ station monitoring history; no automatic recovery.

Contract: docs/evidence/goodwe-station-history-2026-10-11.md and the public
HK client index.module.6ad0f92a.js, inspected 2026-10-23. Reuse the existing
station-report endpoint/decoder; no proprietary implementation is copied.
"""

import math
import re
from copy import deepcopy
from datetime import date, datetime, time, timedelta

from ..domain import VendorError, utcnow
from ..integration import ReportedPowerPoint
from ..station_history_contract import StationHistoryReport, StationTrendPoint, StationTrendRead, history_days
from ..transport_guard import guarded_read
from ..vendor_clock import monitoring_zone

EVIDENCE = "GOODWE_SEMSPLUS_HK_HISTORY_20261010"
MAX_SERIES = 64
MAX_POINTS = 1500


def requested_day(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass
    raise VendorError("station_history_day_invalid")


def constant_day_offset(day, zone, seconds):
    # Check the complete minute-clock domain, both folds and the closing
    # boundary. A current numeric timespan cannot select a historical DST
    # offset or describe a day containing a gap/overlap.
    midnight = datetime.combine(day, time.min)
    for minute in range(1441):
        local = midnight + timedelta(minutes=minute)
        for fold in (0, 1):
            offset = local.replace(tzinfo=zone, fold=fold).utcoffset()
            if offset is None or not math.isclose(offset.total_seconds(), seconds, rel_tol=0, abs_tol=1e-6):
                raise VendorError("station_history_timezone_unavailable")


def history_timezone(info, day, *, allow_today=False):
    name, span = info.get("timeZone"), info.get("timespan")
    try:
        if type(span) not in (int, float) or not math.isfinite(span) or not -14 <= span <= 14:
            raise ValueError
        now = utcnow()
        low, high = history_days(name, now)
        zone = monitoring_zone(name)
        today = now.astimezone(zone).date()
        if allow_today:
            high = today.isoformat()
    except (ValueError, TypeError, OSError, OverflowError):
        raise VendorError("station_history_timezone_unavailable") from None
    if not low <= day.isoformat() <= high:
        raise VendorError("station_history_day_out_of_range")
    for anchor in (day, today):
        constant_day_offset(anchor, zone, -span * 3600)
    return name, zone, span, today


def series_clocks(item, day, zone):
    from .goodwe_plus import station_clock

    points = item.get("powerData")
    if not isinstance(points, list) or len(points) > MAX_POINTS:
        raise VendorError("vendor_invalid_station_history")
    for point in points:
        clock = station_clock(point.get("tp")) if isinstance(point, dict) else None
        if clock is None or clock.date().isoformat() != day:
            raise VendorError("vendor_invalid_station_history")
        if clock.tzinfo is not None:
            # tp is a station-local clock. An explicit conflicting offset
            # must not silently relocate that wall clock into the station.
            local = clock.astimezone(zone)
            if local.replace(tzinfo=None) != clock.replace(tzinfo=None) or local.utcoffset() != clock.utcoffset():
                raise VendorError("vendor_invalid_station_history")


def curve_points(raw, station_id, day, name, zone, phases):
    from .goodwe_plus import POWER_ITEMS, station_power_curves

    try:
        if (not isinstance(raw, dict) or not isinstance(raw.get("dataList"), list)
                or len(raw["dataList"]) > MAX_SERIES):
            raise ValueError
        if "stationId" in raw and raw["stationId"] != station_id:
            raise ValueError
        phase_clocks_valid = True
        for item in raw["dataList"]:
            if not isinstance(item, dict) or not isinstance(item.get("item"), str):
                raise ValueError
            if "stationId" in item and item["stationId"] != station_id:
                raise ValueError
            key = item["item"]
            if key not in POWER_ITEMS and key not in phases:
                continue  # Do not inspect unrequested/unknown point arrays.
            points = item.get("powerData")
            if not isinstance(points, list) or len(points) > MAX_POINTS:
                if key in POWER_ITEMS:
                    raise ValueError
                phase_clocks_valid = False
                continue
            for point in points:
                if isinstance(point, dict) and "stationId" in point and point["stationId"] != station_id:
                    raise ValueError
            if key in POWER_ITEMS:
                series_clocks(item, day, zone)
            else:
                try:
                    series_clocks(item, day, zone)
                except VendorError:
                    phase_clocks_valid = False
        rows, status = station_power_curves(raw, day, name, phases if phase_clocks_valid else {})
        return [ReportedPowerPoint.model_validate(row) for row in rows], status
    except (VendorError, ValueError, TypeError, OverflowError):
        # Neither decoder nor Pydantic exceptions may expose vendor payloads.
        raise VendorError("vendor_invalid_station_history") from None


async def station_history(adapter, station_id: str, day: str | None, *, tariffs=False, trend_window=None):
    """Read one source-calendar day using ordinary transport guards/budgets.

    Discovery containers fence rediscovery even when their new contents equal
    the old inventory. Task-local guards also run after auth, lock and budget
    waits, before network I/O; no adapter-global guard, cache or lock is added.
    """
    from .goodwe_plus import POWER_CURVE, POWER_ITEMS, STATION_INFO, advertised_phase_items

    anchor = requested_day(day) if trend_window is None else None
    if not isinstance(station_id, str) or not station_id.strip() or len(station_id) > 200:
        raise VendorError("vendor_station_identity_invalid")
    if not adapter.inventory_ready or station_id not in adapter.plant_ids:
        raise VendorError("station_discovery_required")
    plants, routes = adapter.plant_ids, adapter.device_routes
    plants_snapshot, routes_snapshot = set(plants), deepcopy(routes)
    integration, credentials = adapter.integration, adapter.credentials
    integration_snapshot, credentials_snapshot = deepcopy(integration), deepcopy(credentials)
    routing = (adapter.region, adapter.gateway, adapter.login_host, adapter.account_key)
    transport = (adapter.client, adapter.budgets, adapter.io_lock, adapter.auth_lock)
    source_zone, observed_today = None, None

    def check():
        if (not adapter.inventory_ready or adapter.plant_ids is not plants or adapter.device_routes is not routes
                or plants != plants_snapshot or routes != routes_snapshot
                or adapter.integration is not integration or adapter.credentials is not credentials
                or integration != integration_snapshot or credentials != credentials_snapshot
                or routing != (adapter.region, adapter.gateway, adapter.login_host, adapter.account_key)
                or any(current is not expected for current, expected in zip(
                    (adapter.client, adapter.budgets, adapter.io_lock, adapter.auth_lock), transport, strict=True))):
            raise VendorError("vendor_station_identity_invalid")
        if source_zone is not None and utcnow().astimezone(source_zone).date() != observed_today:
            # A queued read crossing midnight must re-establish its day/offset
            # contract in a new explicit request, including the 31-day bound.
            raise VendorError("station_history_day_out_of_range")

    async def read_day():
        nonlocal source_zone, observed_today
        info = await adapter.read(STATION_INFO, body={}, params={"stationId": station_id})
        check()
        if not isinstance(info, dict) or info.get("stationId") != station_id:
            raise VendorError("vendor_station_identity_invalid")
        requested = anchor
        if trend_window is not None:
            start, end = trend_window
            vendor_zone = monitoring_zone(info.get("timeZone"))
            if vendor_zone is None:
                raise VendorError("station_history_timezone_unavailable")
            first, last = start.astimezone(vendor_zone), end.astimezone(vendor_zone)
            if first.time() != time.min or first.date() != last.date() or not start < end:
                raise VendorError("vendor_invalid_station_trend_range")
            requested = first.date()
        name, source_zone, span, observed_today = history_timezone(
            info, requested, allow_today=tariffs or trend_window is not None)
        if trend_window is not None and requested != observed_today:
            raise VendorError("station_history_day_out_of_range")
        day_text = requested.isoformat()
        if tariffs:
            from .goodwe_tariffs import TARIFF_CURVE, tariff_rows
            raw = await adapter.read(TARIFF_CURVE, body={'stationId':station_id,
                'startTime':day_text+' 00:00:00','endTime':day_text+' 23:59:59','timeScale':5})
            check()
            return tariff_rows(raw, station_id, day_text, name, source_zone)
        phases = advertised_phase_items(info) if trend_window is None else {}
        items = [*POWER_ITEMS, *phases] if trend_window is None else ["pSystem"]
        check()
        raw = await adapter.read(POWER_CURVE, body={
            "stationId": station_id, "items": items, "timeScale": 1,
            "timeZone": span, "startTime": day_text + " 00:00:00", "endTime": day_text + " 23:59:59",
        })
        check()
        points, phase_status = curve_points(raw, station_id, day_text, name, source_zone, phases)
        try:
            if trend_window is not None:
                return StationTrendRead(station_id=station_id, scale="W", points=[
                    StationTrendPoint(timestamp=stamp, value=p.values["pv_w"])
                    for p in points if "pv_w" in p.values
                    and start <= (stamp := datetime.fromisoformat(p.timestamp)) <= end
                ])
            return StationHistoryReport(station_id=station_id, day=day_text, source_timezone=name,
                power_curve=points, phase_curve_status=phase_status, evidence_ids=[EVIDENCE])
        except (ValueError, TypeError, OverflowError):
            raise VendorError("vendor_invalid_station_history") from None

    return await guarded_read(check, read_day)
