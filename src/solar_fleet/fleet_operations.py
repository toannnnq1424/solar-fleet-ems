"""Read-only fleet Overview facts and bounded intraday PV series."""

from collections import Counter, OrderedDict, defaultdict
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from math import ceil, isfinite
from time import monotonic

from pydantic import ValidationError

from .configuration_acquisition import digest
from .controller import entity_id
from .data_policy import CACHE_TTL
from .domain import Device, SafetyError, Source, utcnow
from .incident_models import RANK
from .integration import StationReport
from .semantic_analytics import analytical_reader
from .station_history_contract import StationTrendRead
from .transport_guard import guarded_read
from .vendor_alarm_history import StationOpenAlarmCount
from .vendor_clock import monitoring_clock_status, monitoring_zone

MAX_TREND_SITES = 50
MAX_TREND_POINTS = 48
MAX_ARCHIVE_ROWS = 2048
MAX_OVERVIEW_READS_PER_CACHE = 128
OVERVIEW_READ_AGE = timedelta(minutes=5)
OVERVIEW_DISPLAY_AGE = timedelta(seconds=CACHE_TTL)
DIRECTORY_VALIDITY = timedelta(hours=1)
CLOCK_TOLERANCE = timedelta(seconds=5)
ALARM_READER = "read_station_open_alarms"
ALARM_WINDOW_READER = "read_station_open_alarms_window"
OVERVIEW_READER = "station_overview_report"
CONNECTION_STATES = {"ONLINE", "OFFLINE", "PARTIAL_OFFLINE", "INCOMPLETE"}
CONNECTION_EQUIPMENT = {"INVERTER", "COLLECTOR", "DATA_LOGGER"}
ACTIVE_INCIDENTS = {"open", "acknowledged", "in_progress"}


@dataclass(frozen=True)
class OverviewReadReceipt:
    requested_at: datetime
    expires_at: float
    reader: Callable
    result: dict


def instant(raw):
    try:
        stamp = datetime.fromisoformat(raw)
        return stamp.astimezone(UTC) if stamp.utcoffset() is not None else None
    except (TypeError, ValueError, OverflowError):
        return None


def current_window(receipt, now):
    received = instant(receipt.get("received_at"))
    deadline = instant(receipt.get("receipt_valid_until"))
    if received and deadline and received <= now + CLOCK_TOLERANCE and received < deadline and now < deadline:
        return deadline
    return None


def power_w(value):
    return value if type(value) in (int, float) and 0 <= value and isfinite(value) else None


def bucket_points(observations, start, width):
    """Use the latest observation in each bucket and leave elapsed gaps explicit."""
    buckets = {}
    for stamp, value in sorted(observations.items()):
        index = int((stamp - start).total_seconds() // width)
        if 0 <= index < MAX_TREND_POINTS:
            buckets[index] = {"timestamp": stamp.isoformat(), "value": value}
    if not any(point["value"] is not None for point in buckets.values()):
        return []
    return [buckets.get(index) or {
        "timestamp": (start + timedelta(seconds=index * width)).isoformat(), "value": None,
    } for index in range(min(buckets), max(buckets) + 1)]


class FleetOperations:
    def __init__(self, controller):
        self.controller = controller
        self.store = controller.store
        self.station_reads = controller.station_reads
        self.trend_reads = OrderedDict()
        self.alarm_reads = OrderedDict()
        self.overview_reads = OrderedDict()

    def source_zone(self, site, report):
        source = report.get("source_timezone")
        profile = self.store.get("site_profile", site["id"]) or {}
        return source if monitoring_zone(source) is not None else profile.get("timezone") or site.get("timezone")

    def station_read_context(self, site, method, devices=None):
        if not site or site.get("source") != Source.CLOUD or site.get("vendor_id") is None:
            return None
        site_id, integration_id = site["id"], site.get("integration_id")
        config = self.store.get("integration", integration_id) or {}
        state = self.store.get("integration_state", integration_id) or {}
        if not config.get("enabled") or config.get("vendor") != site.get("vendor"):
            return None
        try:
            adapter = self.controller.integration_adapter(integration_id, cached_only=True)
        except SafetyError:
            return None
        reader = getattr(adapter, method, None)
        if (not callable(reader) or getattr(adapter, "inventory_ready", True) is False
                or state.get("state") == "AUTH_REQUIRED" or state.get("error") == "vendor_auth_or_permission_denied"):
            return None
        devices = self.store.list("device") if devices is None else devices
        equipment = {
            d["id"]: d for d in devices
            if d.get("site_id") == site_id and d.get("integration_id") == integration_id
            and d.get("type") == "INVERTER" and not (d.get("metadata") or {}).get("discovery_missing")
        }
        if not equipment:
            return None
        bindings = []
        for device_id, device in equipment.items():
            serial = device.get("vendor_id")
            if not serial or (device.get("identity") or {}).get("vendor") != config.get("vendor"):
                return None
            binding_id = entity_id(integration_id, "binding", serial)
            binding = self.store.get("binding", binding_id) or {}
            expected = {"device_id": device_id, "site_id": site_id, "integration_id": integration_id,
                        "vendor_device_sn": serial, "source": Source.CLOUD, "telemetry_enabled": True}
            if any(binding.get(key) != value for key, value in expected.items()):
                return None
            bindings.append(binding_id)
        native_scope = getattr(adapter, "station_read_inverters", None)
        if callable(native_scope):
            try:
                participants = native_scope(method, str(site["vendor_id"]))
            except SafetyError:
                return None
            if participants != {device["vendor_id"] for device in equipment.values()}:
                return None
        revisions = self.store.object_revisions({"site": [site_id], "site_profile": [site_id],
                                                 "integration": [integration_id], "binding": bindings})
        # Device heartbeat and online changes are data, not route changes.
        # Fence exact participants, identity, site and binding independently.
        participants = {device_id: (device["vendor_id"], device["identity"])
                        for device_id, device in equipment.items()}
        return reader, revisions, participants

    def station_read_guard(self, site, method, context, authorize):
        _, revisions, _ = context

        def guard():
            authorize()
            current = self.store.get("site", site["id"])
            if (current != site or self.store.object_revisions(revisions) != revisions
                    or self.station_read_context(current, method) != context):
                raise SafetyError("vendor_read_context_changed")

        return guard

    def project_station_read(self, cache, key, now, reader, context_id, *, max_age=OVERVIEW_READ_AGE):
        with self.store.lock:
            receipt = cache.get(key)
            if receipt is None:
                return None
            if (monotonic() >= receipt.expires_at
                    or not receipt.requested_at <= now < receipt.requested_at + max_age
                    or receipt.reader != reader or receipt.result["context"] != context_id):
                del cache[key]
                return None
        return deepcopy(receipt.result)

    def reuse_station_read(self, cache, key, now, reader, context_id, guard, *, max_age=OVERVIEW_READ_AGE):
        cached = self.project_station_read(cache, key, now, reader, context_id, max_age=max_age)
        if cached is not None:
            if key[0] in self.station_reads.active:
                raise SafetyError("station_history_read_busy")
            guard()
        return cached

    def remember_station_read(self, cache, key, now, expires_at, reader, result):
        if monotonic() >= expires_at:
            return
        receipt = OverviewReadReceipt(now, expires_at, reader, deepcopy(result))
        with self.store.lock:
            cache[key] = receipt
            cache.move_to_end(key)
            if len(cache) > MAX_OVERVIEW_READS_PER_CACHE:
                cache.popitem(last=False)

    def station_overview(self, site_id, devices, now, *, only_cached=False):
        if only_cached and (site_id,) not in self.overview_reads:
            return None, False
        site = self.store.get("site", site_id)
        context = self.station_read_context(site, OVERVIEW_READER, devices)
        if context is None:
            return None, False
        cached = self.project_station_read(self.overview_reads, (site_id,), now, context[0], digest(context[1:]),
                                           max_age=OVERVIEW_DISPLAY_AGE)
        return self.overview_presentation(cached, now), True

    @staticmethod
    def overview_presentation(cached, now):
        if cached is None:
            return None
        report = cached["report"]
        report["receipt_expired"] = current_window(report, now) is None
        report.update(monitoring_clock_status(report["source_clock"], report["source_timezone"],
                                              instant(report["received_at"]), now,
                                              report["collection_interval_seconds"], report["receipt_expired"]))
        prior = cached.get("prior")
        if prior and not now < instant(prior["display_valid_until"]):
            cached.pop("prior")
        return cached

    def overview_budget_key(self, site, report, now):
        zone = monitoring_zone(self.source_zone(site, report or {}))
        day = now.astimezone(zone).date().isoformat() if zone is not None else None
        return site["id"], "overview_report", day

    def monitoring_station_report(self, site_id, now, *, devices=None, inventory=None):
        selected, _ = self.station_overview(site_id, inventory, now, only_cached=True)
        return selected["report"] if selected else self.controller.reported_station(site_id, devices)

    @staticmethod
    def collected_overview_refresh_after(report, now):
        """Reuse a current complete collector receipt before requesting a selected read."""
        if not report or not report.get("power") or not report.get("measurement_fresh"):
            return None
        deadline = current_window(report, now)
        zone = monitoring_zone(report.get("source_timezone"))
        if (deadline is None or zone is None or report.get("calendar_day") != now.astimezone(zone).date().isoformat()
                or report.get("power_curve_status") not in {"REPORTED", "EMPTY"}
                or not report.get("periods", {}).get("today")):
            return None
        if report.get("vendor") == "Deye" and not {"month", "year"} <= report["periods"].keys():
            return None
        ends_at = instant(report.get("received_at")) + OVERVIEW_READ_AGE
        valid_until = min(deadline, ends_at, instant(report.get("measurement_valid_until")) or ends_at)
        return valid_until.isoformat() if now < valid_until else None

    async def read_station_overview(self, site_id, now, authorize):
        authorize()
        site = self.store.get("site", site_id)
        context = self.station_read_context(site, OVERVIEW_READER)
        if context is None:
            raise SafetyError("vendor_station_report_unavailable")
        reader = context[0]
        key, context_id = (site_id,), digest(context[1:])
        guard = self.station_read_guard(site, OVERVIEW_READER, context, authorize)
        cached = self.reuse_station_read(self.overview_reads, key, now, reader, context_id, guard,
                                         max_age=OVERVIEW_DISPLAY_AGE)
        if cached is not None and now < instant(cached["refresh_after"]):
            report = cached["report"]
            day = self.overview_budget_key(site, report, now)[-1]
            if day is None or report["calendar_day"] in (None, day):
                return self.overview_presentation(cached, now)
        collected = self.controller.reported_station(site_id)
        if refresh_after := self.collected_overview_refresh_after(collected, now):
            guard()
            return {"context": context_id, "report": collected, "refresh_after": refresh_after}
        budget_key = self.overview_budget_key(site, cached["report"] if cached else collected, now)
        with self.station_reads.permit(site_id, budget_key, defer_on_local_budget=True):
            expires_at = monotonic() + CACHE_TTL
            station_id = str(site["vendor_id"])
            try:
                received = await guarded_read(guard, reader, station_id)
            except SafetyError as error:
                code = str(error)
                if code in {"vendor_read_context_changed", "discovery_context_changed"}:
                    self.station_reads.cooldowns[budget_key] = monotonic() + 15
                elif code in {"vendor_network_outcome_unknown", "vendor_rate_limited", "vendor_backoff_active"}:
                    self.station_reads.cooldowns[budget_key] = monotonic() + 60
                raise
            try:
                if not isinstance(received, StationReport) or received.station_id != station_id:
                    raise ValueError("station identity mismatch")
                report = StationReport.model_validate(received.model_dump())
            except (ValueError, ValidationError):
                raise SafetyError("vendor_invalid_station_flow") from None
            config = self.store.get("integration", site["integration_id"])
            received_at = utcnow()
            refresh_after = now + OVERVIEW_READ_AGE
            if report.monitoring_read_deferred:
                self.station_reads.cooldowns[budget_key] = monotonic() + 60
                refresh_after = received_at + timedelta(seconds=60)
            result = {"context": context_id,
                      "report": self.controller.station_report_view(report, received_at.isoformat(), config),
                      "refresh_after": refresh_after.isoformat()}
            if (cached and report.monitoring_read_deferred and report.calendar_day is not None
                    and (prior := cached.get("prior") or cached["report"])
                    and report.calendar_day == prior["calendar_day"] and report.source_timezone == prior["source_timezone"]
                    and received_at < instant(prior["display_valid_until"])):
                # Only present an earlier snapshot alongside a deferred refresh.
                # The current read, calculations and freshness keep their own data.
                result["prior"] = {key: prior[key] for key in (
                    "calendar_day", "source_timezone", "received_at", "display_valid_until",
                    "periods", "daily_energy", "power_curve", "power_curve_status", "phase_curve_status")}
            self.remember_station_read(self.overview_reads, key, now, expires_at, reader, result)
        return result

    async def read_open_alarms(self, site_id, now, authorize, window=None, *, reuse=False):
        method = ALARM_WINDOW_READER if window else ALARM_READER
        authorize()
        site = self.store.get("site", site_id)
        context = self.station_read_context(site, method)
        if context is None:
            raise SafetyError("station_alarms_unavailable")
        reader, _, participants = context
        context_id = digest(context[1:])
        vendor_id = str(site["vendor_id"])
        guard = self.station_read_guard(site, method, context, authorize)
        key = (site_id, window.start_day, window.end_day) if window else (site_id,)
        if reuse and (cached := self.reuse_station_read(self.alarm_reads, key, now, reader, context_id, guard)):
            return cached
        with self.station_reads.permit(site_id, (site_id, "open_alarms"), defer_on_local_budget=reuse):
            expires_at = monotonic() + OVERVIEW_READ_AGE.total_seconds()
            received = await guarded_read(guard, reader, vendor_id, window if window else now)
            guard()
            try:
                if not isinstance(received, StationOpenAlarmCount) or received.station_id != vendor_id:
                    raise ValueError("station identity mismatch")
                result = StationOpenAlarmCount.model_validate(received)
                if result.window != window:
                    raise ValueError("calendar window mismatch")
                if result.inverter_count is not None and result.inverter_count != len(participants):
                    raise ValueError("inverter coverage mismatch")
            except (ValueError, ValidationError):
                raise SafetyError("vendor_invalid_station_alert_page") from None
        response = {**result.model_dump(exclude={"station_id"}, exclude_none=True), "source": "VENDOR_ALARMS",
                    "context": context_id, "valid_until": (now + OVERVIEW_READ_AGE).isoformat()}
        self.remember_station_read(self.alarm_reads, key, now, expires_at, reader, response)
        return response

    async def read_trend(self, site_id, now, authorize, *, reuse=False):
        method = "read_station_trend"
        authorize()
        site = self.store.get("site", site_id)
        context = self.station_read_context(site, method)
        if context is None:
            raise SafetyError("station_trend_unavailable")
        reader, _, participants = context
        context_id = digest(context[1:])
        zone_name = self.source_zone(site, self.controller.reported_station(site_id) or {})
        zone = monitoring_zone(zone_name)
        if zone is None:
            raise SafetyError("station_trend_timezone_unavailable")
        local = now.astimezone(zone)
        midnight = local.replace(hour=0, minute=0, second=0, microsecond=0, fold=0)
        start = midnight.astimezone(UTC)
        end = now.astimezone(UTC).replace(microsecond=0)
        if start >= end:
            raise SafetyError("station_trend_unavailable")
        vendor_id = str(site["vendor_id"])

        guard = self.station_read_guard(site, method, context, authorize)
        key = (site_id, zone_name, start)
        if reuse and (cached := self.reuse_station_read(self.trend_reads, key, now, reader, context_id, guard)):
            return cached
        with self.station_reads.permit(site_id, (site_id, "trend", local.date().isoformat()), defer_on_local_budget=reuse):
            expires_at = monotonic() + OVERVIEW_READ_AGE.total_seconds()
            report = await guarded_read(guard, reader, vendor_id, start, end)
            guard()
            if self.source_zone(site, self.controller.reported_station(site_id) or {}) != zone_name:
                raise SafetyError("vendor_read_context_changed")
            try:
                if not isinstance(report, StationTrendRead) or report.station_id != vendor_id:
                    raise ValueError("station identity mismatch")
                report = StationTrendRead.model_validate(report)
                if report.inverter_count is not None and report.inverter_count != len(participants):
                    raise ValueError("inverter coverage mismatch")
                readings = {}
                for point in report.points:
                    stamp = point.timestamp
                    if stamp.utcoffset() is None or not start <= stamp <= end or stamp in readings:
                        raise ValueError("sample time outside the requested interval")
                    readings[stamp.astimezone(UTC)] = point.value
            except (TypeError, ValueError, OverflowError, ValidationError):
                raise SafetyError("vendor_invalid_station_trend") from None
        relative = report.scale == "relative"
        if relative:
            peak = max((value for value in readings.values() if value is not None), default=0)
            if peak:
                readings = {stamp: (value / peak * 100 if value is not None else None)
                            for stamp, value in readings.items()}
        tomorrow = (midnight + timedelta(days=1)).astimezone(UTC)
        width = ceil((tomorrow - start).total_seconds() / MAX_TREND_POINTS)
        points = bucket_points(readings, start, width)
        response = {
            "state": "AVAILABLE" if points else "UNAVAILABLE", "source": "VENDOR_TREND",
            "reason": None if points else "NO_INTRADAY_POWER", "can_read": True, "auto_read": True,
            "day": local.date().isoformat(), "timezone": zone_name, "points": points,
            "context": context_id,
            "aggregation": report.aggregation, "inverter_count": report.inverter_count,
            "metric": "pv_relative" if relative else "pv_w", "unit": "%" if relative else "W",
        }
        day_energy = report.daily_generation
        if day_energy and day_energy.start_date == day_energy.end_date == response["day"]:
            response["daily_generation_kwh"] = day_energy.generation_kwh
            response["daily_generation_valid_until"] = (now + OVERVIEW_READ_AGE).isoformat()
        self.remember_station_read(self.trend_reads, key, now, expires_at, reader, response)
        return response

    def directory_connection(self, site_id, now):
        site = self.store.get("site", site_id) or {}
        reported = site.get("reported_connection")
        if (site.get("source") != Source.CLOUD or not isinstance(reported, dict)
                or reported.get("state") not in CONNECTION_STATES):
            return None
        integration_id = site.get("integration_id")
        config = self.store.get("integration", integration_id) or {}
        state = self.store.get("integration_state", integration_id) or {}
        received = instant(reported.get("received_at"))
        if (not config.get("enabled") or config.get("id") != integration_id
                or config.get("vendor") != site.get("vendor")
                or "credential_revision" not in reported
                or reported["credential_revision"] != config.get("credential_revision")
                or state.get("error") == "vendor_auth_or_permission_denied"
                or state.get("state") == "AUTH_REQUIRED"
                or received is None or received != instant(site.get("discovered_at"))
                or not now - DIRECTORY_VALIDITY < received <= now + CLOCK_TOLERANCE):
            return None
        return {"state": reported["state"], "source": "VENDOR_DIRECTORY",
                "valid_until": (received + DIRECTORY_VALIDITY).isoformat(),
                "online": None, "offline": None, "unknown": None}

    def connection(self, site_id, devices, now):
        directory = self.directory_connection(site_id, now)
        if directory:
            return directory
        counts, deadlines = Counter(), []
        for device in devices:
            if device["type"] not in CONNECTION_EQUIPMENT or device.get("metadata", {}).get("discovery_missing"):
                continue
            deadline = current_window(device.get("collection_receipt") or {}, now)
            if deadline is None or type(device.get("online")) is not bool:
                counts["unknown"] += 1
                continue
            counts["online" if device["online"] else "offline"] += 1
            deadlines.append(deadline)
        online, offline, unknown = (counts[key] for key in ("online", "offline", "unknown"))
        if online and offline:
            state = "PARTIAL_OFFLINE"
        elif unknown:
            state = "INCOMPLETE"
        else:
            state = "ONLINE" if online else "OFFLINE" if offline else "INCOMPLETE"
        return {"state": state, "source": "COLLECTION_RECEIPTS" if deadlines else None,
                "valid_until": min(deadlines).isoformat() if deadlines else None,
                "online": online, "offline": offline, "unknown": unknown}

    def attach_site_facts(self, sites, devices, now):
        by_site = {site["id"]: [] for site in sites}
        alerts = defaultdict(Counter)
        for device in devices:
            if device["site_id"] in by_site:
                by_site[device["site_id"]].append(device)
        for incident in self.store.list("incident") if by_site else ():
            if incident.get("site_id") in by_site and incident.get("status") in ACTIVE_INCIDENTS:
                severity = incident.get("severity")
                alerts[incident["site_id"]][severity if severity in RANK else "unknown"] += 1
        for site in sites:
            site_id = site["id"]
            site.pop("reported_connection", None)
            counts = dict(alerts[site_id])
            read = self.station_read_context(site, ALARM_READER, by_site[site_id])
            window_read = None if read else self.station_read_context(site, ALARM_WINDOW_READER, by_site[site_id])
            calendar = {}
            if window_read:
                calendar["calendar_window"] = True
                report = site.get("vendor_report") or {}
                zone = monitoring_zone(report.get("source_timezone"))
                if zone is not None and current_window(report, now):
                    today = now.astimezone(zone).date()
                    calendar["default_window"] = {"start_day": (today - timedelta(days=30)).isoformat(),
                                                  "end_day": today.isoformat()}
            auto_read = read is not None or "default_window" in calendar
            read = read or window_read
            context_id = digest(read[1:]) if read else None
            default_window = calendar.get("default_window")
            key = (site_id, default_window["start_day"], default_window["end_day"]) if default_window else (site_id,)
            cached = self.project_station_read(self.alarm_reads, key, now, read[0], context_id) if auto_read else None
            if cached is not None:
                calendar["cached_read"] = cached
            site["operations"] = {
                "connection": self.connection(site_id, by_site[site_id], now),
                # Incident correlation has no whole-plant alarm coverage receipt.
                "alerts": {"count": sum(counts.values()) if counts else None,
                           "by_severity": counts if counts else None,
                           "source": "SOLARONE_INCIDENTS" if counts else None,
                           "can_read": read is not None, "auto_read": auto_read,
                           "context": context_id, **calendar},
            }

    def trends(self, sites, now):
        results, pending = {}, {}
        archive_enabled = self.store.history_enabled
        by_site = {site["id"]: [] for site in sites}
        for device in self.store.list("device"):
            if device["site_id"] in by_site:
                by_site[device["site_id"]].append(device)
        for site in sites:
            site_id = site["id"]
            selected, _ = self.station_overview(site_id, by_site[site_id], now, only_cached=True)
            report = (selected["report"] if selected and selected["report"].get("power_curve")
                      else self.controller.reported_station(
                site_id, [Device.model_validate(d) for d in by_site[site_id]],
            )) or (selected["report"] if selected else {})
            zone_name = self.source_zone(site, report)
            zone = monitoring_zone(zone_name)
            read = self.station_read_context(site, "read_station_trend", by_site[site_id]) if zone is not None else None
            result = {"state": "UNAVAILABLE", "source": None, "reason": "TIMEZONE_UNAVAILABLE",
                      "day": None, "timezone": None, "metric": "pv_w", "unit": "W", "points": [],
                      "can_read": read is not None, "auto_read": read is not None,
                      "context": digest(read[1:]) if read else None}
            results[site_id] = result
            if zone is None:
                continue
            local_now = now.astimezone(zone)
            midnight = local_now.replace(hour=0, minute=0, second=0, microsecond=0, fold=0)
            start = midnight.astimezone(UTC)
            end = (midnight + timedelta(days=1)).astimezone(UTC)
            width = ceil((end - start).total_seconds() / MAX_TREND_POINTS)
            result.update(day=local_now.date().isoformat(), timezone=zone_name,
                          reason="NO_INTRADAY_POWER" if archive_enabled else "HISTORY_DISABLED")
            received = instant(report.get("received_at"))
            readings = {}
            if received is not None and received <= now + CLOCK_TOLERANCE:
                for point in report.get("power_curve", []):
                    stamp = instant(point["timestamp"])
                    if (stamp and start <= stamp <= min(now, received + CLOCK_TOLERANCE)
                            and "pv_w" in point["values"]):
                        readings[stamp] = power_w(point["values"]["pv_w"])
            points = bucket_points(readings, start, width)
            if points:
                result.update(state="AVAILABLE", source="VENDOR_REPORTED", reason=None, points=points)
            else:
                cached = (self.project_station_read(self.trend_reads, (site_id, zone_name, start), now,
                                                    read[0], result["context"]) if read else None)
                if cached and (cached["state"] == "AVAILABLE" or "daily_generation_kwh" in cached):
                    result.update(cached)
                elif archive_enabled:
                    result["reason"] = "HISTORY_BUSY"
                    pending[site_id] = (start, width)
        if pending:
            self.add_archived_trends(results, pending, now)
        return results

    def add_archived_trends(self, results, pending, now):
        try:
            # One read-only SQLite time/VM budget for the entire visible page.
            with analytical_reader(self.store) as db:
                for site_id, (start, width) in pending.items():
                    readings, reason = self.archived_readings(db, site_id, start, now)
                    points = bucket_points(readings, start, width)
                    if points:
                        results[site_id].update(state="AVAILABLE", source="STORED_TELEMETRY",
                                                reason=None, points=points)
                    else:
                        results[site_id]["reason"] = reason
        except SafetyError as error:
            if str(error) != "analytics_query_budget_or_busy":
                raise

    def archived_readings(self, db, site_id, start, now):
        rows = db.execute(
            "SELECT o.device_id, o.binding_id, o.source, o.source_timestamp, o.received_at,"
            " o.value, o.unit, o.quality, r.integration_id"
            " FROM observation_rows o JOIN observation_receipts r ON r.id=o.receipt_id"
            " WHERE o.site_id=? AND o.received_at>=? AND o.received_at<=? AND o.metric='pv_w'"
            " AND o.source_timestamp IS NOT NULL AND r.site_id=o.site_id AND r.device_id=o.device_id"
            " AND r.source=o.source AND r.binding_id=o.binding_id"
            " ORDER BY o.received_at DESC, o.rowid DESC LIMIT ?",
            (site_id, start.isoformat(), now.isoformat(), MAX_ARCHIVE_ROWS + 1),
        ).fetchall()
        if len(rows) > MAX_ARCHIVE_ROWS:
            return {}, "HISTORY_LIMIT"
        eligible, channels = {}, defaultdict(dict)
        for row in rows:
            key = (row["device_id"], row["integration_id"], row["binding_id"], row["source"])
            if key not in eligible:
                eligible[key] = self.active_archive_channel(site_id, *key)
            if not eligible[key]:
                continue
            stamp, receipt = instant(row["source_timestamp"]), instant(row["received_at"])
            if stamp and receipt and start <= stamp <= min(now, receipt + CLOCK_TOLERANCE):
                value = power_w(row["value"]) if row["quality"] == "GOOD" and row["unit"] == "W" else None
                channels[key].setdefault(stamp, value)
        usable = [series for series in channels.values() if any(value is not None for value in series.values())]
        # One reviewed measurement boundary; never merge overlapping inverter or meter curves.
        if len(usable) == 1:
            return usable[0], None
        return {}, "AMBIGUOUS_SOURCE" if usable else "NO_INTRADAY_POWER"

    def active_archive_channel(self, site_id, device_id, integration_id, binding_id, source):
        raw = self.store.get("device", device_id)
        if (not raw or raw.get("site_id") != site_id or raw.get("integration_id") != integration_id
                or raw.get("metadata", {}).get("discovery_missing")):
            return False
        device = Device.model_validate(raw)
        if source == Source.CLOUD:
            return (binding_id == entity_id(integration_id, "binding", device.vendor_id)
                    and self.controller._collection_context(device) is not None)
        if source == Source.AGENT:
            return any(sample["binding_id"] == binding_id and sample["source"] == Source.AGENT
                       for sample in self.controller.latest(device)["samples"])
        return False
