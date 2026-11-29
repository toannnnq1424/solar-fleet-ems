"""Bounded SVE monitoring charts. Native signs/intervals are never resampled."""

import math
import re
from calendar import monthrange
from datetime import date, datetime, timedelta

from ..device_charts import (
    MAX_OPERATION_DEVICES,
    DeviceChart,
    DeviceChartCatalog,
    DeviceChartGroup,
    DeviceChartSeries,
    DeviceOperationReport,
)
from ..domain import VendorError, utcnow
from ..integration import ReportedEnergy, StationReport
from ..station_history_contract import StationTrendPoint, StationTrendRead
from ..vendor_clock import monitoring_zone
from ..vendor_errors import VendorRequestError

EVIDENCE = "SVE_MONITORING_UI_20261111"
OPERATION = {
    "Production": ("pv_power", "W"), "powerGrid": ("grid_power", "W"),
    "Consumption": ("load_power", "W"), "epsload": ("backup_load_power", "W"),
    "genload": ("generator_power", "W"), "couple": ("ac_coupling_power", "W"),
    "powerBattery": ("battery1_power", "W"), "powerBattery2": ("battery2_power", "W"),
    "SOC": ("battery1_soc", "%"), "SOC2": ("battery2_soc", "%"),
}
GROUPS = {
    "operation_summary": ("operation", "operation_summary"),
    "energy_summary": ("energy", "energy_summary"),
    "mppt_curve": ("mppt", "mppt_curve"),
    "grid_measurements": ("operation", "grid_measurements"),
    "load_measurements": ("operation", "load_measurements"),
    "backup_measurements": ("operation", "backup_measurements"),
    "generator_measurements": ("operation", "generator_measurements"),
    "battery1_measurements": ("operation", "battery1_measurements"),
    "battery2_measurements": ("operation", "battery2_measurements"),
    "temperature": ("operation", "temperature"),
}
STATION_ENERGY = ("generation_kwh", "consumption_kwh", "import_kwh", "export_kwh",
                  "charge_kwh", "discharge_kwh")
ENERGY_COLUMNS = {
    "Production": ("generated_energy", "kWh"), "Consumption": ("consumed_energy", "kWh"),
    "powerFromGrid": ("imported_energy", "kWh"), "powerToGrid": ("exported_energy", "kWh"),
    "powerToBattery": ("battery1_charge_energy", "kWh"),
    "powerFromBattery": ("battery1_discharge_energy", "kWh"),
    "powerToBattery2": ("battery2_charge_energy", "kWh"),
    "powerFromBattery2": ("battery2_discharge_energy", "kWh"),
}


def number(value):
    if value is None or value in ("", "--", "—"):
        return None
    if type(value) not in (int, float, str) or isinstance(value, str) and len(value) > 64:
        raise VendorError("vendor_invalid_device_chart")
    try:
        result = float(value)
    except (ValueError, OverflowError):
        raise VendorError("vendor_invalid_device_chart") from None
    if not math.isfinite(result):
        raise VendorError("vendor_invalid_device_chart")
    return result


def zone(adapter, serial):
    name = adapter.route(serial).timezone
    result = monitoring_zone(name)
    if result is None:
        raise VendorError("device_chart_timezone_unavailable")
    return name, result


def catalog(adapter, serial):
    name, tz = zone(adapter, serial)
    return DeviceChartCatalog(serial=serial, timezone=name, today=utcnow().astimezone(tz).date().isoformat(),
                              refresh_interval_seconds=300,
                              groups=[DeviceChartGroup(id=key, kind=kind, label=label,
                                                       periods=["month", "year"] if key == "energy_summary" else ["day"])
                                      for key, (kind, label) in GROUPS.items()])


def fields(group):
    if group == "operation_summary":
        return OPERATION
    if group == "temperature":
        return {"Tntc": ("temperature", "°C")}
    if group == "mppt_curve":
        return {f"mppt{i}{tail}": (f"MPPT-{i}:{semantic}", unit)
                for i in range(1, 17) for tail, semantic, unit in (
                    ("Vdc", "voltage", "V"), ("Idc", "current", "A"), ("Pdc", "power", "W"))}
    prefix = {"grid_measurements": "grid", "load_measurements": "load", "backup_measurements": "eps",
              "generator_measurements": "gen"}.get(group)
    if prefix:
        return {f"{prefix}{tail}{i}": (f"PHASE-{chr(64+i)}:{semantic}", unit)
                for i in range(1, 4) for tail, semantic, unit in (
                    ("Vac", "voltage", "V"), ("Iac", "current", "A"), ("Pac", "power", "W"))}
    if group in ("battery1_measurements", "battery2_measurements"):
        prefix = "bat" if group == "battery1_measurements" else "bat2"
        return {prefix + tail: (semantic, unit) for tail, semantic, unit in (
            ("Vac", "voltage", "V"), ("Iac", "current", "A"), ("Pac", "power", "W"))}
    raise VendorError("adapter_feature_not_implemented")


def requested_day(value, tz):
    try:
        parsed = date.fromisoformat(value)
        today = utcnow().astimezone(tz).date()
        if parsed.isoformat() != value or not 0 <= (today - parsed).days <= 30:
            raise ValueError
        return parsed
    except (ValueError, TypeError):
        raise VendorError("vendor_invalid_device_chart_range") from None


def decode_chart(serial, group, day, timezone, rows, columns):
    tz = monitoring_zone(timezone)
    if not isinstance(rows, list) or len(rows) > 1500 or any(not isinstance(row, dict) for row in rows):
        raise VendorError("vendor_invalid_device_chart")
    stamps, previous = [], None
    for row in rows:
        if (row.get("GoodsID", serial) != serial or row.get("inDate", day) != day
                or not isinstance(row.get("inTime"), str)):
            raise VendorError("vendor_invalid_device_chart")
        if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9](?::[0-5][0-9])?", row["inTime"]):
            raise VendorError("vendor_invalid_device_chart")
        stamp = datetime.fromisoformat(day + "T" + row["inTime"]).replace(tzinfo=tz)
        if previous is not None and stamp <= previous:
            raise VendorError("vendor_invalid_device_chart")
        previous = stamp
        stamps.append(stamp.isoformat())
    # Absent channels are absent. Never materialize a different model's MPPTs,
    # second battery, phases or generator from the request column list alone.
    series = []
    for key, (label, unit) in columns.items():
        if any(key in row for row in rows):
            series.append(DeviceChartSeries(id=key, label=label, unit=unit,
                                            values=[number(row.get(key)) for row in rows]))
    return DeviceChart(serial=serial, group=group, day=day, timezone=timezone, timestamps=stamps,
                       series=series, received_at=utcnow().isoformat(), evidence_ids=[EVIDENCE])


async def operation_day_rows(adapter, serial, day):
    response = await adapter.device_read(serial, "dayProductionAndConsumptionAreaTime", {"date": day})
    return response.get("Data")


async def chart(adapter, serial, group, day, period):
    name, tz = zone(adapter, serial)
    if group == "energy_summary" and period == "year":
        return await year_chart(adapter, serial, day, name, tz)
    anchor = requested_day(day, tz)
    if group == "energy_summary" and period == "month":
        start = anchor.replace(day=1)
        end = min(anchor.replace(day=monthrange(anchor.year, anchor.month)[1]),
                  utcnow().astimezone(tz).date())
        response = await adapter.device_read(serial, "monthProductionAndConsumptionArea",
                                             {"date": anchor.strftime("%Y-%m")}, version3=True)
        rows = monthly_rows(response.get("Data"), anchor, end)
        dates = sorted(rows)
        # Calendar coverage is independent of returned rows: missing days stay
        # missing so consumers cannot mistake a partial month for a full total.
        return DeviceChart(serial=serial, group=group, day=day, period="month", timezone=name,
                           start_day=start.isoformat(), end_day=end.isoformat(),
                           timestamps=[datetime.combine(date.fromisoformat(stamp), datetime.min.time(),
                                                        tzinfo=tz).isoformat() for stamp in dates],
                           series=[DeviceChartSeries(id=key, label=label, unit=unit,
                                                      values=[number(rows[stamp].get(key)) for stamp in dates])
                                   for key, (label, unit) in ENERGY_COLUMNS.items()
                                   if any(key in row for row in rows.values())],
                           received_at=utcnow().isoformat(), evidence_ids=[EVIDENCE])
    if period != "day" or group not in GROUPS:
        raise VendorError("adapter_feature_not_implemented")
    route = adapter.route(serial)
    columns = fields(group)
    if group == "operation_summary":
        rows = await operation_day_rows(adapter, serial, day)
    else:
        # Source UI exposes its actual MPPT count. Query only channels seen in
        # current detail metadata rather than all 16 possible model channels.
        if group == "mppt_curve":
            info = await adapter.device_read(serial, "InverterDetailInfoNewone")
            dc = info.get("data") if isinstance(info.get("data"), dict) else info.get("ACDCInfo")
            count = len(dc["Idc"]) if isinstance(dc, dict) and isinstance(dc.get("Idc"), list) else 0
            if count > 16:
                raise VendorError("vendor_invalid_device_chart")
            columns = {key: val for key, val in columns.items()
                       if int(re.fullmatch(r"mppt([0-9]+).+", key)[1]) <= count}
            if not columns:
                return decode_chart(serial, group, day, name, [], {})
        response = await adapter.device_read(serial, "getHybridCompareData", {"Type": list(columns), "inDate": day})
        rows = response.get("data")
    adapter.check_route(serial, route)
    return decode_chart(serial, group, day, name, rows, columns)



async def year_chart(adapter, serial, day, timezone, tz):
    today = utcnow().astimezone(tz).date()
    try:
        anchor = date.fromisoformat(day)
        if anchor.isoformat() != day or anchor > today:
            raise ValueError
    except (TypeError, ValueError):
        raise VendorError("vendor_invalid_device_chart_range") from None
    response = await adapter.device_read(
        serial, "yearProductionAndConsumptionArea", {"date": day[:4]},
    )
    rows = response.get("Data")
    if not isinstance(rows, list) or len(rows) > 12:
        raise VendorError("vendor_invalid_device_chart")
    values = {}
    for row in rows:
        month = row.get("month") if isinstance(row, dict) else None
        if type(month) is not int or not 1 <= month <= 12 or month in values:
            raise VendorError("vendor_invalid_device_chart")
        values[month] = row
    end = min(date(anchor.year, 12, 31), today)
    # SVE supplies numbered calendar buckets, including future placeholders.
    # Keep real zeros, and leave omitted or empty buckets unknown.
    months = range(1, end.month + 1) if rows else ()
    return DeviceChart(
        serial=serial, group="energy_summary", day=day, period="year",
        timezone=timezone, start_day=date(anchor.year, 1, 1).isoformat(), end_day=end.isoformat(),
        timestamps=[datetime(anchor.year, month, 1, tzinfo=tz).isoformat() for month in months],
        series=[DeviceChartSeries(id=key, label=label, unit=unit,
                                   values=[number(values.get(month, {}).get(key)) for month in months])
                for key, (label, unit) in ENERGY_COLUMNS.items()
                if any(key in values.get(month, {}) for month in months)],
        received_at=utcnow().isoformat(), evidence_ids=[EVIDENCE],
    )


async def operation_report(adapter, serials, day, interval_minutes):
    """Project SVE's native day grid into the shared report without resampling."""
    if interval_minutes != 5:
        raise VendorError("adapter_feature_not_implemented")
    if not 1 <= len(serials) <= MAX_OPERATION_DEVICES or len(set(serials)) != len(serials):
        raise VendorError("vendor_invalid_request")
    routes = {serial: adapter.route(serial) for serial in serials}
    if len({(route.station, route.timezone) for route in routes.values()}) != 1:
        raise VendorError("operation_report_same_plant_required")
    _, tz = zone(adapter, serials[0])
    day = day or utcnow().astimezone(tz).date().isoformat()
    requested_day(day, tz)
    charts = []
    for serial in serials:
        adapter.check_route(serial, routes[serial])
        readings = await chart(adapter, serial, "operation_summary", day, "day")
        stamps = [datetime.fromisoformat(stamp) for stamp in readings.timestamps]
        if len(stamps) > 288 or any((right - left).total_seconds() < 300
                                    for left, right in zip(stamps, stamps[1:])):
            raise VendorError("vendor_invalid_device_chart")
        charts.append(readings.model_copy(update={"group": "device_operation_report"}))
    for serial, route in routes.items():
        adapter.check_route(serial, route)
    return DeviceOperationReport(day=day, interval_minutes=5, charts=charts)


def monthly_rows(rows, month, today):
    if not isinstance(rows, list) or len(rows) > 31 or any(not isinstance(row, dict) for row in rows):
        raise VendorError("vendor_invalid_station_report")
    buckets = {}
    for row in rows:
        raw = row.get("day")
        try:
            if type(raw) not in (str, int) or not str(raw).isascii() or not str(raw).isdigit():
                raise ValueError
            day = int(raw)
            if not 1 <= day <= monthrange(month.year, month.month)[1]:
                raise ValueError
            anchor = month.replace(day=day)
        except (TypeError, ValueError):
            raise VendorError("vendor_invalid_station_report") from None
        if anchor > today:
            continue
        if anchor.isoformat() in buckets:
            raise VendorError("vendor_invalid_station_report")
        buckets[anchor.isoformat()] = row
    return buckets


def station_quantity(value):
    # Station reports track coverage per metric, so a malformed quantity is a gap in that metric.
    try:
        parsed = number(value)
    except VendorError:
        return None
    return parsed if parsed is not None and parsed >= 0 else None


def energy_row(raw, day, *, include_shared_metrics):
    def battery_total(field):
        primary = station_quantity(raw.get(field))
        secondary = station_quantity(raw.get(field + "2"))
        if primary is None or secondary is None:
            return None
        total = primary + secondary
        return total if math.isfinite(total) else None

    generation = station_quantity(raw.get("Production"))
    if not include_shared_metrics:
        return ReportedEnergy(start_date=day, end_date=day, generation_kwh=generation)

    return ReportedEnergy(start_date=day, end_date=day, generation_kwh=generation,
                          consumption_kwh=station_quantity(raw.get("Consumption")),
                          import_kwh=station_quantity(raw.get("powerFromGrid")),
                          export_kwh=station_quantity(raw.get("powerToGrid")), charge_kwh=battery_total("powerToBattery"),
                          discharge_kwh=battery_total("powerFromBattery"))


def station_routes(adapter, key):
    if key not in adapter.plants:
        raise VendorError("station_discovery_required")
    routes = [(sn, route) for sn, route in adapter.device_routes.items() if route.station == key]
    if not routes or len(routes) > 4 or any(route.timezone != routes[0][1].timezone for _, route in routes):
        raise VendorError("vendor_station_report_unavailable")
    return routes


async def station_trend(adapter, station_id, start, end):
    from .sve import external_id

    key = external_id(station_id)
    plants, inventory = adapter.plants, adapter.device_routes
    routes = station_routes(adapter, key)
    name, timezone = zone(adapter, routes[0][0])
    day = start.astimezone(timezone).date().isoformat()
    if day != end.astimezone(timezone).date().isoformat():
        raise VendorError("vendor_invalid_station_trend_range")
    requested_day(day, timezone)

    def check():
        if adapter.plants is not plants or adapter.device_routes is not inventory:
            raise VendorError("discovery_context_changed")

    per_device = []
    timestamps = set()
    # Only PV production contributes to this trend. Other chart channels can
    # fail validation independently of the production readings.
    columns = {"Production": OPERATION["Production"]}
    for serial, route in routes:
        check()
        adapter.check_route(serial, route)
        rows = await operation_day_rows(adapter, serial, day)
        check()
        result = decode_chart(serial, "operation_summary", day, name, rows, columns)
        series = next(iter(result.series), None)
        readings = {}
        if series is not None:
            for raw_stamp, value in zip(result.timestamps, series.values, strict=True):
                stamp = datetime.fromisoformat(raw_stamp)
                if start <= stamp <= end:
                    readings[stamp] = value if value is None or value >= 0 else None
        per_device.append(readings)
        timestamps.update(readings)
        if len(timestamps) > 1500:
            raise VendorError("vendor_invalid_station_trend")
    points = []
    for stamp in sorted(timestamps):
        values = [series.get(stamp) for series in per_device]
        # Each inverter reports its own Production. Sum only co-timed readings
        # with complete coverage. A missing device value makes the slot unknown.
        value = sum(values) if all(v is not None for v in values) else None
        points.append(StationTrendPoint(timestamp=stamp, value=value if value is None or math.isfinite(value) else None))
    return StationTrendRead(station_id=key, scale="W", points=points,
                            aggregation="inverter_production", inverter_count=len(routes))


async def station_power_report(adapter, station_id):
    from .sve import external_id

    routes = station_routes(adapter, external_id(station_id))
    name, tz = zone(adapter, routes[0][0])
    now = utcnow()
    midnight = datetime.combine(now.astimezone(tz).date(), datetime.min.time(), tzinfo=tz)
    trend = await station_trend(adapter, station_id, max(midnight, now - timedelta(minutes=15)), now)
    latest = next((point for point in reversed(trend.points) if point.value is not None), None)
    return StationReport(station_id=trend.station_id, source_timezone=name,
                         source_clock=latest.timestamp.isoformat() if latest else None,
                         power={"pv_w": latest.value} if latest else {}, power_origin="INVERTER_TREND",
                         evidence_ids=[EVIDENCE])


async def station_daily_energy(adapter, routes, start, end):
    months = [start.replace(day=1)]
    if (start.year, start.month) != (end.year, end.month):
        months.append(end.replace(day=1))
    # Only production is additive across inverters with an unverified meter topology.
    include_shared_metrics = len(routes) == 1
    per_device = []
    for sn, route in routes:
        buckets = {}
        for month in months:
            adapter.check_route(sn, route)
            response = await adapter.device_read(sn, "monthProductionAndConsumptionArea",
                                                 {"date": month.strftime("%Y-%m")}, version3=True)
            buckets.update({day: energy_row(row, day, include_shared_metrics=include_shared_metrics)
                for day, row in monthly_rows(response.get("Data"), month, end).items()
                if day >= start.isoformat()})
        per_device.append(buckets)
    for sn, route in routes:
        adapter.check_route(sn, route)
    metrics = STATION_ENERGY if include_shared_metrics else ("generation_kwh",)
    daily = []
    for day in sorted(set.intersection(*(set(rows) for rows in per_device))):
        values = {}
        for metric in metrics:
            readings = [getattr(rows[day], metric) for rows in per_device]
            if all(value is not None for value in readings):
                total = sum(readings)
                if math.isfinite(total):
                    values[metric] = total
        daily.append(ReportedEnergy(start_date=day, end_date=day, **values))
    return daily, metrics


async def station_energy_period(adapter, station_id, period, source_timezone, serials):
    from ..station_history_contract import StationEnergyReport
    from .sve import external_id

    key = external_id(station_id)
    plants = adapter.plants
    routes = station_routes(adapter, key)
    name, _ = zone(adapter, routes[0][0])
    if name != source_timezone or {sn for sn, _ in routes} != set(serials):
        raise VendorError("discovery_context_changed")
    daily, _ = await station_daily_energy(adapter, routes, date.fromisoformat(period.start_day),
                                         date.fromisoformat(period.end_day))
    if plants is not adapter.plants:
        raise VendorError("discovery_context_changed")
    return StationEnergyReport(**period.model_dump(), station_id=key, source_timezone=name, daily_energy=daily)


async def station_year_generation(adapter, routes, today, name, tz, month):
    """Only PV generation is additive at this scope. Use closed native months."""
    first = today.replace(month=1, day=1).isoformat()
    amounts = [month.generation_kwh]
    if today.month > 1:
        for serial, route in routes:
            adapter.check_route(serial, route)
            result = await year_chart(adapter, serial, today.isoformat(), name, tz)
            adapter.check_route(serial, route)
            production = next((series for series in result.series
                               if series.id == "Production" and series.unit == "kWh"), None)
            if production is None or len(production.values) < today.month - 1:
                return None
            closed = production.values[:today.month - 1]
            if any(value is None or value < 0 for value in closed):
                return None
            amounts.extend(closed)
    total = sum(amounts)
    return ReportedEnergy(start_date=first, end_date=today.isoformat(), generation_kwh=total) if math.isfinite(total) else None


async def station_report(adapter, station_id):
    from .sve import MONITOR, SVE_STATION_DIRECTORY_EVIDENCE, external_id, is_transient_read_error
    key = external_id(station_id)
    plants = adapter.plants
    routes = station_routes(adapter, key)
    name, tz = zone(adapter, routes[0][0])
    today = utcnow().astimezone(tz).date()
    raw = await adapter.read(MONITOR + "GroupDetail", {"MemberAutoID": adapter.member_id, "GroupAutoId": key})
    if plants is not adapter.plants or any(adapter.route(sn) is not route for sn, route in routes):
        raise VendorError("discovery_context_changed")
    current = ReportedEnergy(start_date=today.isoformat(), end_date=today.isoformat(),
                             generation_kwh=station_quantity(raw.get("EPDay")),
                             import_kwh=station_quantity(raw.get("EFDay")),
                             consumption_kwh=station_quantity(raw.get("ELDay")))
    try:
        daily, station_metrics = await station_daily_energy(adapter, routes, today.replace(day=1), today)
    except VendorRequestError as error:
        # GroupDetail has independent station-day counters. Keep those when the
        # inverter history is temporarily unreachable and its scope is still valid.
        if not is_transient_read_error(error) or not any(
            getattr(current, metric) is not None for metric in STATION_ENERGY
        ):
            raise
        daily, station_metrics = [], ()
        daily_status = "UNAVAILABLE"
    else:
        daily_status = "REPORTED" if daily else "EMPTY"
    if plants is not adapter.plants or any(adapter.device_routes.get(sn) is not route for sn, route in routes):
        raise VendorError("discovery_context_changed")
    # The station and inverter kWh agreed for the single-inverter site in the
    # SVE station-calendar evidence. Keep any reported plant counter, including zero.
    current_bucket = next((row for row in daily if row.start_date == today.isoformat()), None)
    if current_bucket is not None and len(routes) == 1:
        for metric in STATION_ENERGY:
            if getattr(current, metric) is None:
                setattr(current, metric, getattr(current_bucket, metric))
    periods = {"today": current}
    unavailable = ["month", "year"]
    # Counts match the elapsed dates because monthly_rows already validates
    # unique days in the requested calendar month and drops future buckets.
    if len(daily) == today.day:
        totals = {}
        for metric in station_metrics:
            values = [getattr(row, metric) for row in daily]
            if all(value is not None for value in values):
                total = sum(values)
                if math.isfinite(total):
                    totals[metric] = total
        if totals:
            periods["month"] = ReportedEnergy(
                start_date=today.replace(day=1).isoformat(), end_date=today.isoformat(),
                aggregation="complete_daily_buckets", **totals,
            )
            unavailable.remove("month")
    month = periods.get("month")
    if month is not None and month.generation_kwh is not None:
        try:
            year = await station_year_generation(adapter, routes, today, name, tz, month)
        except VendorError:
            year = None
        if plants is not adapter.plants or any(adapter.route(sn) is not route for sn, route in routes):
            raise VendorError("discovery_context_changed")
        if year is not None:
            periods["year"] = year
            unavailable.remove("year")
    inventory = plants[key]
    capacity_wp = station_quantity(raw.get("GoodsKWP"))
    # Directory LastUpdate belongs to that directory snapshot. Do not renew it
    # using report receipt time; current measured flow remains a separate read.
    return StationReport(station_id=key, source_timezone=name, source_clock=inventory.get("LastUpdate"),
                         inverter_status_counts=inventory.get("_display_counts"), calendar_day=today.isoformat(),
                         station_address=raw.get("Address") if isinstance(raw.get("Address"), str) else None,
                         pv_capacity_kw=capacity_wp / 1000 if capacity_wp is not None else None,
                         lifetime_generation=inventory.get("_lifetime_generation"), periods=periods,
                         daily_energy=daily, daily_energy_status=daily_status,
                         monitoring_read_deferred=daily_status == "UNAVAILABLE",
                         unavailable_periods=unavailable, evidence_ids=[EVIDENCE, SVE_STATION_DIRECTORY_EVIDENCE])
