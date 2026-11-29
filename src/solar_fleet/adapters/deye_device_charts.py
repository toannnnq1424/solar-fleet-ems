"""Device-scoped, on-demand power history from Deye OpenAPI."""

import asyncio
import math
import re
import time
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo

from ..device_charts import (
    MAX_OPERATION_DEVICES,
    DeviceChart,
    DeviceChartCatalog,
    DeviceChartGroup,
    DeviceChartSeries,
    DeviceOperationReport,
)
from ..domain import VendorError, utcnow
from ..transport_guard import guarded_read
from ..vendor_clock import monitoring_zone

# Keep each demand-driven history request within the verified three-point size.
GROUPS = {
    "operation_summary": {
        "TotalInverterOutputPower": ("TotalInverterOutputPower", "W"),
        # This native point has its own scope and can differ from the phase sum.
        "TotalActiveACOutputPower": ("TotalActiveACOutputPower", "W"),
        "UPSLoadPower": ("backup_load_power", "W"),
    },
    "power_flows": {
        "TotalSolarPower": ("TotalSolarPower", "W"),
        "TotalConsumptionPower": ("TotalConsumptionPower", "W"),
        "TotalGridPower": ("TotalGridPower", "W"),
    },
    "battery_measurements": {
        "BatteryPower": ("BatteryPower", "W"),
        "SOC": ("SOC", "%"),
        "BatteryVoltage": ("BatteryVoltage", "V"),
    },
    "inverter_output_phases": {
        "InverterOutputPowerL1": ("InverterOutputPowerL1", "W"),
        "InverterOutputPowerL2": ("InverterOutputPowerL2", "W"),
        "InverterOutputPowerL3": ("InverterOutputPowerL3", "W"),
    },
    "battery2_measurements": {
        "BatteryPower2": ("BatteryPower2", "W"),
        "SoC2": ("SoC2", "%"),
        "BatteryVoltage2": ("BatteryVoltage2", "V"),
    },
    "battery_daily_counters": {
        "DailyChargingEnergy": ("DailyChargingEnergy", "kWh"),
        "DailyDischargingEnergy": ("DailyDischargingEnergy", "kWh"),
    },
    "grid_power_phases": {
        "GridPowerL1": ("GridPowerL1", "W"),
        "GridPowerL2": ("GridPowerL2", "W"),
        "GridPowerL3": ("GridPowerL3", "W"),
    },
}
KNOWN_POINTS = frozenset(key for points in GROUPS.values() for key in points)
MAX_DAYS = 31
MAX_ROWS = 1500  # Shared chart limit. Never return a silently truncated day.
REFRESH_SECONDS = 300
DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?")


@dataclass(frozen=True)
class Route:
    station_id: int
    device_id: int
    kind: str
    timezone: str
    zone: tzinfo


class DeviceCharts:
    def __init__(self, adapter):
        self.adapter = adapter
        self.lock = asyncio.Lock()
        self.reset_inventory()

    def reset_inventory(self):
        self.devices: dict[int, dict[str, tuple[int, str] | None]] = {}
        self.pending: dict[int, object] = {}
        self.invalidate_reads()

    def invalidate_reads(self):
        self.revision = object()
        self.point_cache = {}
        self.chart_cache = {}

    def begin_discovery(self, station_id):
        if type(station_id) is int and station_id in self.adapter._station_inventory:
            ticket = object()
            self.pending[station_id] = ticket
            return ticket
        return None

    def complete_discovery(self, station_id, ticket, devices):
        if ticket is None or self.pending.get(station_id) is not ticket:
            return
        del self.pending[station_id]
        if self.devices.get(station_id) != devices:
            self.devices[station_id] = devices
            self.invalidate_reads()

    def route(self, serial):
        if not self.adapter.inventory_ready:
            raise VendorError("device_discovery_required")
        if not isinstance(serial, str) or not 0 < len(serial) <= 200 or serial.strip() != serial:
            raise VendorError("vendor_device_identity_invalid")
        stations = self.adapter._station_inventory
        matches = [(station_id, devices[serial]) for station_id, devices in self.devices.items()
                   if station_id in stations and serial in devices]
        if not matches and set(stations) - self.devices.keys():
            raise VendorError("device_discovery_required")
        if len(matches) != 1 or matches[0][1] is None:
            raise VendorError("vendor_device_identity_invalid")
        station_id, (device_id, kind) = matches[0]
        timezone = stations[station_id].get("regionTimezone")
        zone = monitoring_zone(timezone) if isinstance(timezone, str) and len(timezone) <= 100 else None
        if zone is None:
            raise VendorError("device_chart_timezone_unavailable")
        return Route(station_id, device_id, kind, timezone, zone)

    def station_timezone(self, serial):
        try:
            route = self.route(serial)
        except VendorError:
            return None
        return route.timezone if route.kind == "INVERTER" else None

    def check_route(self, serial, route, revision):
        if self.revision is not revision or self.route(serial) != route:
            raise VendorError("vendor_device_identity_invalid")

    async def read_points(self, serial, route, revision):
        if route.kind != "INVERTER":
            return frozenset()
        cached = self.point_cache.get(serial)
        if cached is not None and cached[0] > time.monotonic():
            return cached[1]
        data = await guarded_read(
            lambda: self.check_route(serial, route, revision), self.adapter.read,
            "/v1.0/device/measurePoints", {"deviceSn": serial, "deviceType": route.kind},
        )
        check_identity(data, serial, route)
        if not same_calendar(route, data.get("timeZone", route.timezone), utcnow()):
            raise VendorError("device_chart_timezone_unavailable")
        listed = data.get("measurePoints")
        if not isinstance(listed, list) or len(listed) > 4096:
            raise VendorError("vendor_invalid_device_chart_catalog")
        # The catalogue advertises keys only. Unit evidence comes from each raw item.
        points = frozenset(key for key in listed if isinstance(key, str) and key in KNOWN_POINTS)
        self.remember(self.point_cache, serial, (time.monotonic() + 900, points), 32)
        return points

    async def catalog(self, serial):
        async with self.lock:
            route = self.route(serial)
            points = await self.read_points(serial, route, self.revision)
            groups = [DeviceChartGroup(id=group, label=group, kind="operation")
                      for group, channels in GROUPS.items() if not points.isdisjoint(channels)]
            return DeviceChartCatalog(
                serial=serial, timezone=route.timezone, today=utcnow().astimezone(route.zone).date().isoformat(),
                max_days=MAX_DAYS, refresh_interval_seconds=REFRESH_SECONDS if groups else None, groups=groups,
            )

    async def chart(self, serial, group, day, period):
        if not isinstance(group, str) or group not in GROUPS or period != "day":
            raise VendorError("device_chart_group_unavailable")
        async with self.lock:
            route, revision = self.route(serial), self.revision
            now = utcnow()
            start, end = day_bounds(day, route.zone, now)
            listed = await self.read_points(serial, route, revision)
            points = {key: spec for key, spec in GROUPS[group].items() if key in listed}
            if not points:
                raise VendorError("device_chart_group_unavailable")
            key = (serial, group, day, tuple(points))
            cached = self.chart_cache.get(key)
            if cached is not None and cached[0] > time.monotonic():
                return cached[1].model_copy(deep=True)

            samples = {}
            # Deye accepts at most 24 elapsed hours. A fall-back day may be longer.
            split = start + 43200
            windows = [(start, split - 1), (split, end)] if end - start >= 86400 else [(start, end)]
            for first, last in windows:
                if first >= last:
                    continue
                data = await guarded_read(
                    lambda: self.check_route(serial, route, revision), self.adapter.history,
                    serial, first, last, list(points),
                )
                check_identity(data, serial, route)
                read_samples(data, points, first, last, samples)

            result = make_chart(serial, group, day, route.timezone, points, samples)
            if cached is not None:
                current = last_samples(result)
                if any(current.get(key, "") < stamp for key, stamp in last_samples(cached[1]).items()):
                    raise VendorError("vendor_invalid_device_chart")
            self.remember(self.chart_cache, key, (time.monotonic() + REFRESH_SECONDS, result), 16)
            return result.model_copy(deep=True)

    async def operation_report(self, serials, day, interval_minutes):
        """Build an operation report from the inverter's original Deye history."""
        if interval_minutes != 5:
            raise VendorError("adapter_feature_not_implemented")
        if not 1 <= len(serials) <= MAX_OPERATION_DEVICES or len(set(serials)) != len(serials):
            raise VendorError("vendor_invalid_request")
        revision = self.revision
        routes = {serial: self.route(serial) for serial in serials}
        if (any(route.kind != "INVERTER" for route in routes.values())
                or len({(route.station_id, route.timezone) for route in routes.values()}) != 1):
            raise VendorError("operation_report_same_plant_required")
        zone = routes[serials[0]].zone
        now = utcnow()
        day = day or now.astimezone(zone).date().isoformat()
        start, _ = day_bounds(day, zone, now)
        reports = []
        for serial, route in routes.items():
            self.check_route(serial, route, revision)
            catalogue = await self.catalog(serial)
            available = {group.id for group in catalogue.groups}
            frames = []
            for group in ("operation_summary", "power_flows", "battery_measurements", "battery2_measurements"):
                if group in available:
                    self.check_route(serial, route, revision)
                    frames.append(await self.chart(serial, group, day, "day"))
            reports.append(merge_operation_frames(serial, day, route.timezone, start, frames))
        for serial, route in routes.items():
            self.check_route(serial, route, revision)
        return DeviceOperationReport(day=day, interval_minutes=5, charts=reports,
                                     sample_policy="LATEST_NATIVE_PER_SLOT")

    @staticmethod
    def remember(cache, key, value, capacity):
        cache.pop(key, None)
        if len(cache) >= capacity:
            cache.pop(next(iter(cache)))
        cache[key] = value


def check_identity(data, serial, route):
    if (not isinstance(data, dict) or data.get("deviceSn") != serial
            or data.get("deviceType", route.kind) != route.kind):
        raise VendorError("vendor_device_identity_invalid")
    for field, expected in (("stationId", route.station_id), ("deviceId", route.device_id)):
        if field in data and (type(data[field]) is not int or data[field] != expected):
            raise VendorError("vendor_device_identity_invalid")


def midnight(day, zone):
    return datetime.combine(day, datetime.min.time(), tzinfo=zone)


def same_calendar(route, name, now):
    if name == route.timezone:
        return True
    other = monitoring_zone(name) if isinstance(name, str) and len(name) <= 100 else None
    if other is None:
        return False
    # Only the selectable day boundaries need to agree. IANA names can differ
    # even when their calendar boundaries agree throughout the readable window.
    first = now.astimezone(route.zone).date() - timedelta(days=MAX_DAYS - 1)
    days = (first + timedelta(days=offset) for offset in range(MAX_DAYS + 1))
    return all(midnight(day, route.zone).timestamp() == midnight(day, other).timestamp() for day in days)


def day_bounds(day, zone, now):
    try:
        anchor = date.fromisoformat(day)
        if anchor.isoformat() != day or not 0 <= (now.astimezone(zone).date() - anchor).days < MAX_DAYS:
            raise ValueError
    except (ValueError, TypeError):
        raise VendorError("device_chart_day_out_of_range") from None
    start = midnight(anchor, zone)
    next_day = midnight(anchor + timedelta(days=1), zone)
    return int(start.timestamp()), min(int(next_day.timestamp()) - 1, int(now.timestamp()))


def read_samples(data, points, first, last, samples):
    rows = data.get("dataList")
    if not isinstance(rows, list) or len(rows) + len(samples) > MAX_ROWS:
        raise VendorError("vendor_invalid_device_chart")
    for row in rows:
        if not isinstance(row, dict) or not isinstance(items := row.get("itemList"), list):
            raise VendorError("vendor_invalid_device_chart")
        clock = row.get("time")
        if isinstance(clock, str) and re.fullmatch(r"[0-9]{1,10}", clock):
            clock = int(clock)
        if type(clock) is not int or not first <= clock <= last or clock in samples:
            raise VendorError("vendor_invalid_device_chart_clock")
        values = {}
        for item in items:
            if not isinstance(item, dict) or not isinstance(key := item.get("key"), str) or key not in points:
                continue
            # Ambiguous duplicates invalidate this measurement, leaving other points readable.
            values[key] = (number(item.get("value"))
                           if key not in values and item.get("unit") == points[key][1] else None)
        samples[clock] = values


def number(value):
    if type(value) not in (int, float, str):
        return None
    if isinstance(value, str) and (len(value) > 40 or not DECIMAL.fullmatch(value)):
        return None
    try:
        result = float(value)
    except (ValueError, OverflowError):
        return None
    return result if math.isfinite(result) and abs(result) <= 1e9 else None


def make_chart(serial, group, day, timezone, points, samples):
    clocks = sorted(samples)
    series = []
    for key, (label, unit) in points.items():
        values = [samples[clock].get(key) for clock in clocks]
        if any(value is not None for value in values):
            series.append(DeviceChartSeries(id=key, label=label, unit=unit, values=values))
    return DeviceChart(
        serial=serial, group=group, day=day, start_day=day, end_day=day, timezone=timezone,
        received_at=utcnow().isoformat(), series=series,
        timestamps=[datetime.fromtimestamp(clock, UTC).isoformat() for clock in clocks] if series else [],
        evidence_ids=["DEYE_API_001"],
    )


def merge_operation_frames(serial, day, timezone, start, frames):
    source_clocks = {stamp for chart in frames for stamp in chart.timestamps}
    slots = {}
    for stamp in sorted(source_clocks):
        slot = (int(datetime.fromisoformat(stamp).timestamp()) - start) // 300
        slots[slot] = stamp
    # Keep each chosen source timestamp. Channels from different snapshots
    # in the same five-minute window are not presented as one reading.
    if min(slots, default=0) < 0 or len(slots) > 288:
        raise VendorError("vendor_invalid_device_chart_clock")
    clocks = list(slots.values())
    series = []
    for chart in frames:
        for metric in chart.series:
            values = dict(zip(chart.timestamps, metric.values, strict=True))
            series.append(metric.model_copy(update={"values": [values.get(stamp) for stamp in clocks]}))
    return DeviceChart(
        serial=serial, group="device_operation_report", day=day, start_day=day, end_day=day,
        timezone=timezone, timestamps=clocks, series=series,
        received_at=min((chart.received_at for chart in frames), default=None), evidence_ids=["DEYE_API_001"],
    )


def last_samples(chart):
    return {
        series.id: next(stamp for stamp, value in zip(reversed(chart.timestamps), reversed(series.values), strict=True)
                        if value is not None)
        for series in chart.series
    }
