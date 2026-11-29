"""Read models shared by site, map, device and report screens.

Only reviewed canonical channels enter KPIs. An absent or ambiguous measurement
is null, never an estimate based on nameplate capacity or a fabricated zero.
"""

from collections import defaultdict
from datetime import datetime, time, timedelta
from hashlib import sha256
from zoneinfo import ZoneInfo

from .analytics import counter_delta
from .data_workspace import connection_status
from .domain import SafetyError, Sample, utcnow
from .equipment_relationships import EquipmentRelationships
from .integration import configuration_read_scopes
from .storage import encoded
from .telemetry import select_source
from .vendor_clock import monitoring_instant, monitoring_zone

POWER_FIELDS = {
    "pv_w": "pv_w",
    "load_w": "load_w",
    "generator_w": "generator_w",
    "eps_w": "eps_w",
    "battery_soc": "soc_pct",
}


def period_bounds(site, period, now=None):
    now = now or utcnow()
    local = now.astimezone(ZoneInfo(site.get("timezone") or "UTC"))
    start = local.replace(hour=0, minute=0, second=0, microsecond=0)
    if period in {"today", "day"}:
        pass
    elif period == "week":
        start -= timedelta(days=6)
    elif period == "month":
        start = start.replace(day=1)
    elif period == "year":
        start = start.replace(month=1, day=1)
    else:
        raise SafetyError("invalid_period")
    return start, now


def device_source_policy(controller, device):
    return next((p for p in controller.store.list("source_policy")
                 if p["site_id"] == device.site_id and not p.get("archived")), {})


def device_values(controller, device, *, latest=None, policy=None):
    groups = defaultdict(list)
    latest = controller.latest(device) if latest is None else latest
    for raw in latest["samples"]:
        sample = Sample.model_validate(raw)
        groups[sample.metric].append(sample)
    result = {}
    policy = device_source_policy(controller, device) if policy is None else policy
    for metric, samples in groups.items():
        selected = select_source(
            samples, policy.get("max_age_seconds", 300), priority_order=policy.get("priority")
        )
        if selected:
            result[metric] = selected.model_dump(mode="json")
    return result


def value(channels, metric, unit):
    row = channels.get(metric)
    return row["value"] if row and row["unit"] == unit else None


def difference(left, right):
    return left - right if left is not None and right is not None else None


def flow_snapshot(channels, max_age_seconds=300, now=None):
    """Attach source/freshness to each branch; net pairs must share a boundary.

    Separate inverter and PCC meters may overlap: no site summation or invented
    PV-to-load allocation. Five-second pairing tolerance matches discrepancy().
    """
    now = now or utcnow()
    result, metadata = {}, {}

    def select(metric, unit):
        candidates = [c[metric] for c in channels if value(c, metric, unit) is not None]
        if len(candidates) != 1:
            return None, "AMBIGUOUS" if candidates else "MISSING"
        row = candidates[0]
        stamp = datetime.fromisoformat(row["source_timestamp"]) if row.get("source_timestamp") else None
        if not stamp or stamp.tzinfo is None or row.get("quality") != "GOOD":
            return None, "UNVERIFIED"
        age = (now - stamp).total_seconds()
        if age < -5 or age > max_age_seconds:
            return None, "STALE"
        if row["value"] < 0:
            return None, "INVALID"
        return row, "GOOD"

    def record(key, rows, reason, reading):
        result[key] = reading
        metadata[key] = {
            "quality": reason,
            "sources": [
                {k: row.get(k) for k in ("device_id", "binding_id", "source", "metric", "source_timestamp")}
                for row in rows
            ],
            "valid_until": min(
                (datetime.fromisoformat(row["source_timestamp"]) + timedelta(seconds=max_age_seconds))
                for row in rows
            ).isoformat()
            if rows
            else None,
        }

    for key, metric in POWER_FIELDS.items():
        row, reason = select(metric, "%" if key == "battery_soc" else "W")
        record(key, [row] if row else [], reason, row["value"] if row else None)
    for key, left, right in (
        ("grid_w", "grid_import_w", "grid_export_w"),
        ("battery_w", "battery_charge_w", "battery_discharge_w"),
    ):
        a, ar = select(left, "W")
        b, br = select(right, "W")
        reason = ar if not a else br
        if a and b:
            if any(a.get(k) != b.get(k) for k in ("device_id", "binding_id", "source")):
                reason = "SOURCE_MISMATCH"
            elif (
                abs(
                    (
                        datetime.fromisoformat(a["source_timestamp"])
                        - datetime.fromisoformat(b["source_timestamp"])
                    ).total_seconds()
                )
                > 5
            ):
                reason = "TIME_SKEW"
            else:
                reason = "GOOD"
        record(
            key,
            [a, b] if reason == "GOOD" else [],
            reason,
            a["value"] - b["value"] if reason == "GOOD" else None,
        )
    result["has_readings"] = any(v is not None for v in result.values())
    result["quality"] = "PARTIAL" if result["has_readings"] else "MISSING"
    return result | {"channels": metadata, "generated_at": now.isoformat(), "topology_verified": False}


class OperationalViews:
    def __init__(self, controller):
        self.controller, self.store = controller, controller.store

    def connection(self, integration_id):
        """Current account collection state, never a cached diagnostic/auth claim.

        Keep the same cadence/expiry as data sources. Only bounded presentation
        fields cross this boundary; native error bodies and credentials do not.
        """
        config = self.store.get("integration", integration_id)
        result = {"integration_id": integration_id, "state": "UNKNOWN", "enabled": None,
                  "last_success": None, "connection_valid_until": None,
                  "collection_interval_seconds": None}
        if not config:
            return result
        state = self.store.get("integration_state", integration_id) or {}
        interval = self.controller.collection_cadence(config)
        result.update(enabled=config.get("enabled") is True, collection_interval_seconds=interval)
        try:
            result["state"] = connection_status(config, state, interval)
            stamp = datetime.fromisoformat(state["last_success"])
            if stamp.utcoffset() is None:
                raise ValueError("connection_timezone_missing")
            result.update(last_success=stamp.isoformat(), connection_valid_until=(
                stamp + timedelta(seconds=max(300, interval * 2 + 120))).isoformat())
        except (KeyError, ValueError, TypeError, OverflowError):
            if result["state"] in {"CONNECTED", "PILOT_CAPACITY_EXCEEDED"}:
                result["state"] = "UNKNOWN"
        return result

    def site_connections(self, site_id, devices=None):
        devices = self.devices(site_id) if devices is None else devices
        ids = {d.integration_id for d in devices if d.site_id == site_id}
        site = self.site(site_id)
        if site.get("source") == "VENDOR_CLOUD" and site.get("integration_id"):
            ids.add(site["integration_id"])
        return [self.connection(id) for id in sorted(ids) if self.store.get("integration", id)]

    def site_collection_coverage(self, site_id, devices=None):
        devices = self.devices(site_id) if devices is None else devices
        scoped = [device for device in devices if device.site_id == site_id]
        result = {"eligible": 0, "received": 0, "with_values": 0}
        for integration_id in {device.integration_id for device in scoped}:
            for key, value in self.controller.collection_coverage(integration_id, scoped).items():
                result[key] += value
        return result

    def site(self, id):
        return {
            "capacity_kwp": None,
            "latitude": None,
            "longitude": None,
            **(self.store.get("site", id) or {}),
            **(self.store.get("site_profile", id) or {}),
        }

    def display_site(self, id, report=None):
        """Read-only metadata fallback for UI; never changes operational profiles."""
        site = self.site(id)
        report = report if report is not None else self.controller.reported_station(id)
        sources = {}
        if report:
            if not site.get("address") and report.get("station_address"):
                site["address"] = report["station_address"]
                sources["address"] = "VENDOR_REPORTED"
            # Coordinates form a pair. Do not mix a locally entered latitude
            # with a vendor longitude or overwrite an operator's location.
            if site.get("latitude") is None and site.get("longitude") is None:
                if report.get("latitude") is not None and report.get("longitude") is not None:
                    for key in ("latitude", "longitude"):
                        site[key] = report[key]
                        sources[key] = "VENDOR_REPORTED"
        location = site.get("discovered_location")
        if site.get("source") == "VENDOR_CLOUD" and location:
            config = self.store.get("integration", site.get("integration_id")) or {}
            if (config.get("enabled") and config.get("vendor") == site.get("vendor")
                    and config.get("credential_revision") == location.get("credential_revision")):
                if not site.get("address") and location.get("address"):
                    site["address"] = location["address"]
                    sources["address"] = "VENDOR_REPORTED"
                if site.get("latitude") is None and site.get("longitude") is None and location.get("coordinates"):
                    site["latitude"], site["longitude"] = location["coordinates"]
                    sources.update(latitude="VENDOR_REPORTED", longitude="VENDOR_REPORTED")
                capacity = location.get("pv_capacity_kwp")
                if site.get("capacity_kwp") is None and type(capacity) in (int, float) and 0 <= capacity <= 1e9:
                    site["capacity_kwp"] = capacity
                    sources["capacity_kwp"] = "VENDOR_REPORTED"
        return site | {"metadata_sources": sources}

    @staticmethod
    def vendor_today(report):
        if not report or report.get("receipt_expired"):
            return None
        day = report.get("calendar_day") if report.get("receipt_expired") is False else None
        if day is None:
            if not report.get("measurement_fresh"):
                return None
            day = (report.get("source_clock") or "")[:10]
        today = report.get("periods", {}).get("today", {})
        if day and today.get("start_date") == today.get("end_date") == day:
            return today.get("generation_kwh")
        return None

    def devices(self, site_id):
        return [d for d in self.controller.devices() if d.site_id == site_id]

    @staticmethod
    def inverter_energy(site, equipment, now):
        """Expose inverter counters independently of the station accounting boundary."""
        native = site.get("native") or {}
        timezone = monitoring_zone(native.get("regionTimezone"))
        if site.get("vendor") != "Deye" or timezone is None:
            return None
        inverters = [device for device in equipment if device.get("type") == "INVERTER"
                     and device.get("integration_id") == site.get("integration_id")
                     and not (device.get("metadata") or {}).get("discovery_missing")]
        day = now.astimezone(timezone).date()
        midnight = datetime.combine(day + timedelta(days=1), time.min, timezone)
        rows = []
        for device in inverters:
            report = device.get("vendor_report") or {}
            receipt = device.get("vendor_receipt") or {}
            observed = monitoring_instant(report.get("source_clock"), None)
            received = monitoring_instant(receipt.get("received_at"), None)
            valid_until = monitoring_instant(receipt.get("receipt_valid_until"), None)
            if (report.get("serial") != device.get("vendor_id") or receipt.get("receipt_expired") is not False
                    or not received or not valid_until or not received < valid_until
                    or not now < valid_until or received > now + timedelta(seconds=5)
                    or not observed or observed > min(received, now) + timedelta(seconds=5)):
                continue
            periods = report.get("periods") or {}
            today = periods.get("today") if observed.astimezone(timezone).date() == day else None
            totals = periods.get("total")
            if today or totals:
                rows.append({"device_id": device["id"], "measured_at": observed.isoformat(),
                             "today": today, "total": totals,
                             "today_valid_until": min(midnight, valid_until).isoformat(),
                             "valid_until": valid_until.isoformat()})
        return {"day": day.isoformat(), "inverter_count": len(inverters), "rows": rows} if rows else None

    def flow(self, site_id, device_id=None, *, devices=None):
        # Without an accepted aggregation topology, multiple measurement devices
        # may represent the same PCC. Do not sum them and double-count energy.
        policy = next((p for p in self.store.list("source_policy")
                       if p["site_id"] == site_id and not p.get("archived")), {})
        channels = [
            device_values(self.controller, d, policy=policy)
            for d in (self.devices(site_id) if devices is None else devices)
            if device_id is None or d.id == device_id
        ]
        return flow_snapshot(channels, policy.get("max_age_seconds", 300))

    def energy_metric(self, metric, devices, site_id, start, end):
        rows = []
        for device in devices:
            if device.site_id != site_id:
                continue
            rows.extend(self.store.report_samples(device.id, start, end, metric + "_total_wh", 10001))
            if len(rows) > 10000:
                return {"wh": None, "reason": "EXPORT_LIMIT"}
        return counter_delta(rows, start, end)

    def energy(self, site_id, start, end, *, devices=None,
               metrics=("pv", "load", "grid_import", "grid_export", "battery_charge", "battery_discharge")):
        devices = self.devices(site_id) if devices is None else devices
        return {metric: self.energy_metric(metric, devices, site_id, start, end) for metric in metrics}

    def device_monitoring_flow(self, device):
        """Device-only display values; never substitute station totals or AC for load."""
        latest = self.controller.latest(device)
        policy = device_source_policy(self.controller, device)
        points = device_values(self.controller, device, latest=latest, policy=policy)
        flow = flow_snapshot([points], policy.get("max_age_seconds", 300))
        flow["scope"] = {"kind": "device", "device_id": device.id, "site_id": device.site_id}
        ac = flow_snapshot([{**points, "load_w": points.get("inverter_ac_w")}]) if points.get("inverter_ac_w") else None
        flow["inverter_ac_w"] = ac["load_w"] if ac else None
        flow["channels"]["inverter_ac_w"] = ac["channels"]["load_w"] if ac else {"quality": "MISSING", "sources": [], "valid_until": None}
        report = latest.get("reported") or {}
        ports = report.get("received_ports") or {}
        # This is pack 1 only. Two positive directional counters do not prove a
        # single direction; leave the net unavailable for such a snapshot.
        charge, discharge = ports.get("battery1_charge_w"), ports.get("battery1_discharge_w")
        reported = {**report, **ports}
        if charge is not None and discharge is not None and not (charge and discharge):
            reported["battery1_net_w"] = charge - discharge
        for native, key, scale in (("load_w", "inverter_load_w", 1), ("backup_w", "eps_w", 1),
                                   ("grid_magnitude_w", "grid_magnitude_w", 1),
                                   ("battery1_soc", "battery_soc", 1), ("battery1_net_w", "battery_w", 1),
                                   ("pv_dc_kw", "pv_w", 1000), ("ac_kw", "inverter_ac_w", 1000),
                                   ("received_pv_input_w", "pv_w", 1)):
            reading = reported.get(native)
            if flow.get(key) is not None or reading is None or latest.get("receipt_expired") is not False:
                continue
            # Reviewed per-inverter report values; the station's verified clock
            # must not be inherited by these native readings.
            flow[key] = reading * scale
            flow["channels"][key] = {
                "quality": "VENDOR_REPORTED", "sources": [], "valid_until": None,
                "received_at": latest.get("received_at"),
                "receipt_valid_until": latest.get("receipt_valid_until"),
                "receipt_expired": latest.get("receipt_expired"),
                "measurement_fresh": False, "source_timestamp": None,
            }
        if ports:
            flow["reported_port_scope"] = "inverter"
        # Recompute display availability after adding device-only report values.
        # Zero is a reading; metadata dictionaries are not. Channel freshness and
        # provenance remain unchanged, so availability never grants control.
        flow["has_readings"] = any(flow.get(key) is not None for key in flow["channels"])
        flow["quality"] = "PARTIAL" if flow["has_readings"] else "MISSING"
        return flow

    def equipment(self, device, relationships=None):
        latest = self.controller.latest(device)
        policy = device_source_policy(self.controller, device)
        channels = device_values(self.controller, device, latest=latest, policy=policy)
        recent = [s for s in latest["samples"] if not s["stale"]]
        caps = self.controller.capabilities(device)
        # A current, scoped vendor receipt can report online/offline even when
        # canonical measurements are unverified. Zero power is not disconnection.
        online = device.online if recent or latest.get("receipt_expired") is False else None
        # A mounted inventory/diagram can outlive this HTTP snapshot (focus,
        # fullscreen or loss of connection). Preserve the selected source's
        # deadline so display values expire without another request. This is
        # presentation provenance, not a new command-authority channel.
        max_age = policy.get("max_age_seconds", 300)
        reading_channels, display_values = {}, {}
        for field, metric, unit in (("power_kw", "pv_w", "W"), ("soc_pct", "soc_pct", "%")):
            row = channels.get(metric)
            reading = value(channels, metric, unit)
            invalid = reading is not None and (reading < 0 or (metric == "soc_pct" and reading > 100))
            display_values[field] = None if invalid else self.kw(reading) if field == "power_kw" else reading
            if reading is None or invalid:
                reading_channels[field] = {"quality": "INVALID" if invalid else "MISSING",
                                           "source_timestamp": None, "valid_until": None}
            else:
                reading_channels[field] = {**{key: row.get(key) for key in (
                    "quality", "source", "binding_id", "source_timestamp", "metric", "unit")},
                    "valid_until": (datetime.fromisoformat(row["source_timestamp"]) +
                                    timedelta(seconds=max_age)).isoformat()}
        return {
            **device.model_dump(mode="json"),
            "vendor": device.identity.vendor,
            "brand": device.metadata.get("declared_equipment_brand")
            or device.metadata.get("equipment_brand")
            or device.identity.vendor,
            "model": device.identity.model,
            "serial": device.vendor_id,
            "serial_number": device.vendor_id,
            "firmware_version": device.identity.firmware,
            "reported_information": self.controller.reported_information(device),
            "reported_relationship": (relationships or {}).get(device.id),
            "online": online,
            "status": "ONLINE" if online is True else "OFFLINE" if online is False else "UNKNOWN",
            "account_connection": self.connection(device.integration_id),
            "collection_receipt": self.controller.collection_receipt(device),
            "reading_summary": {
                "sample_count": len(latest["samples"]),
                "verified_recent_count": sum(s["quality"] == "GOOD" and s["value"] is not None for s in recent),
                "received_at": latest.get("received_at"),
            },
            "vendor_report": latest.get("reported"),
            "vendor_receipt": {key: latest.get(key) for key in (
                "received_at", "receipt_valid_until", "receipt_expired", "collection_interval_seconds")},
            "reading_channels": reading_channels,
            **display_values,
            "temp_c": value(channels, "inverter_temperature_c", "°C"),
            "today_kwh": None,
            "health_score": None,
            "commissioned": self.accepted_control(device, caps),
        }

    @staticmethod
    def accepted_control(device, capabilities):
        for capability in capabilities:
            try:
                capability.validate_acceptance(device)
            except (ValueError, TypeError):
                continue
            if capability.readback_fields:
                return True
        return False

    @staticmethod
    def kw(val):
        return val / 1000 if val is not None else None

    def series(self, site_id, metric, period):
        metric = {"pv_power": "pv_w", "load_power": "load_w"}.get(metric, metric)
        start, end = period_bounds(self.site(site_id), period)
        rows = [
            s
            for d in self.devices(site_id)
            for s in self.store.report_samples(d.id, start, end, metric, 10001)
        ]
        rows = [
            r for r in rows if r["quality"] == "GOOD" and r["value"] is not None and r["source_timestamp"]
        ]
        # Curves must refer to a single meter/binding until topology is accepted.
        ambiguous = len({(r["device_id"], r["binding_id"], r["unit"]) for r in rows}) > 1
        truncated = len(rows) > 10000
        if ambiguous or truncated:
            rows = []
        rows.sort(key=lambda r: r["source_timestamp"])
        return {
            "site_id": site_id,
            "metric": metric,
            "period": period,
            "total_points": len(rows),
            "downsampled_points": len(rows),
            "samples": rows,
            "reason": "AMBIGUOUS_SOURCE"
            if ambiguous
            else "EXPORT_LIMIT"
            if truncated
            else "STORED_TELEMETRY",
        }

    def overview(self, site_id, fleet_operations=None):
        site, devices, now = self.site(site_id), self.devices(site_id), utcnow()
        flow = self.flow(site_id, devices=devices)
        periods, status = (
            {},
            {"status": "ONLINE" if flow["has_readings"] else "UNKNOWN", "total_yield_kwh": None},
        )
        for period in ("today", "month", "year"):
            energy = self.energy(site_id, *period_bounds(site, period, now), devices=devices, metrics=("pv", "load"))
            gen, load = self.kw(energy["pv"]["wh"]), self.kw(energy["load"]["wh"])
            status[period + "_yield_kwh"], status[period + "_consumption_kwh"] = gen, load
            periods[period] = {"yield_kwh": gen, "consumption_kwh": load, "self_use_kwh": None}
        relationships = EquipmentRelationships(self.controller).display_links(devices)
        connections = self.site_connections(site_id, devices)
        station_adapter = self.controller.adapters.get(site.get("integration_id"))
        chart_contexts = {}
        for device in devices:
            if device.type != "INVERTER":
                continue
            adapter = self.controller.adapters.get(device.integration_id)
            if (callable(getattr(adapter, "device_chart_catalog", None))
                    and callable(getattr(adapter, "device_chart", None))
                    and getattr(adapter, "inventory_ready", True)
                    and (context := self.controller._information_context(device)) is not None):
                chart_contexts[device.id] = context

        agents = [
            {k: a.get(k) for k in ("id", "name", "site_id", "enabled", "last_seen")}
            for a in self.store.list("agent")
            if a.get("site_id") == site_id
        ]
        incidents = sorted(
            (r for r in self.store.list("incident") if r.get("site_id") == site_id),
            key=lambda r: r.get("updated_at", ""),
            reverse=True,
        )
        commands = [r for r in self.store.commands() if r.get("site_id") == site_id]
        presets = [
            {
                "id": "self_consumption",
                "label": "Tự dùng tối đa",
                "can_actuate": False,
                "status": "LOCKED_UNKNOWN",
                "reason": "Yêu cầu nghiệm thu phần cứng và giao thức thiết bị.",
            },
            {
                "id": "zero_export",
                "label": "Chống phát ngược",
                "can_actuate": False,
                "status": "LOCKED_UNKNOWN",
                "reason": "Yêu cầu nghiệm thu phần cứng và giao thức thiết bị.",
            },
            {
                "id": "battery_first",
                "label": "Ưu tiên pin",
                "can_actuate": False,
                "status": "LOCKED_UNKNOWN",
                "reason": "Yêu cầu nghiệm thu phần cứng và giao thức thiết bị.",
            },
            {
                "id": "backup_eps",
                "label": "Dự phòng mất điện",
                "can_actuate": False,
                "status": "LOCKED_UNKNOWN",
                "reason": "Yêu cầu nghiệm thu phần cứng và giao thức thiết bị.",
            },
        ]
        vendor_report = self.controller.reported_station(site_id, devices)
        items = [self.equipment(device, relationships) for device in devices]
        vendor_facts = {}
        if fleet_operations is not None:
            selected, available = fleet_operations.station_overview(site_id, items, now)
            if selected:
                vendor_report = selected["report"]
            refresh_after = (selected["refresh_after"] if selected else
                             fleet_operations.collected_overview_refresh_after(vendor_report, now) if available else None)
            vendor_facts = {"plant_connection": fleet_operations.connection(site_id, items, now),
                            "vendor_overview_prior": selected.get("prior") if selected else None,
                            "vendor_overview_read": {"available": available,
                                                     "refresh_after": refresh_after}}
        return {
            **vendor_facts,
            "site": site,
            "history_gaps": [g for g in self.store.list("archive_gap") if g.get("site_id") == site_id],
            "vendor_report": vendor_report,
            "vendor_power_report": self.controller.reported_station_power(site_id, devices),
            "inverter_energy": self.inverter_energy(site, items, now),
            "energy_flow": flow,
            "vendor_station_history_available": callable(getattr(station_adapter, "station_history", None)),
            "vendor_inverter_chart_ids": list(chart_contexts),
            "vendor_inverter_chart_revision": sha256(encoded(chart_contexts).encode()).hexdigest() if chart_contexts else None,
            "plant_status": status,
            "collection_coverage": self.site_collection_coverage(site_id, devices),
            "quick_presets": presets,
            "generation_chart_24h": [],
            "comparison_yield_load": periods,
            "self_consumption": {"self_consumption_pct": None, "self_sufficiency_pct": None},
            "weather": {
                "temperature_c": None,
                "irradiance_wm2": None,
                "condition": "UNKNOWN",
                "hourly_forecast": [],
                "forecast_24h": [],
            },
            "equipment": {"total": len(devices), "items": items},
            "connectivity": {
                "local_agent": {
                    "status": "ENROLLED" if agents else "NOT_ENROLLED",
                    "label": "Local Agent",
                    "agents": agents,
                },
                "cloud_api": {"status": connections[0]["state"] if len(connections) == 1 else "UNKNOWN",
                              "label": "Cloud", "states": connections},
                "direct_modbus": {"status": "UNKNOWN", "label": "Modbus"},
            },
            "recent_alerts": incidents[:5],
            "recent_commands": commands[:5],
            "location_info": {
                k: site.get(k)
                for k in ("address", "latitude", "longitude", "customer", "capacity_kwp", "timezone")
            },
        }

    def map_data(self, sites):
        from .gis_engine import cluster_plants

        equipment = defaultdict(list)
        now = utcnow().isoformat()
        site_ids = {site["id"] for site in sites}
        for device in self.controller.devices():
            if device.site_id in site_ids:
                equipment[device.site_id].append(device)
        alerts = defaultdict(int)
        for incident in self.store.list("incident"):
            if incident.get("status") not in {"closed", "resolved"}:
                alerts[incident.get("site_id")] += 1
        clock_fields = (
            "source_timestamp", "measurement_valid_until", "measurement_fresh", "source_clock_state",
            "received_at", "receipt_valid_until", "receipt_expired", "display_valid_until", "power_origin",
        )
        rows = []
        for site in sites:
            site_id = site["id"]
            scoped = equipment[site_id]
            report = self.controller.reported_station(site_id, scoped) or {}
            latest = self.controller.reported_station_power(site_id, scoped)
            site = self.display_site(site_id, report)
            flow = self.flow(site_id, devices=scoped)
            dated = [rec for rec in (latest, report)
                     if rec and rec.get("power", {}).get("pv_w") is not None
                     and rec.get("source_clock_state") in {"CURRENT", "STALE", "RECEIPT_STALE"}
                     and rec.get("source_timestamp") and rec["display_valid_until"] > now]
            recent = max(dated, key=lambda rec: (
                rec["source_timestamp"], rec["measurement_fresh"], rec["received_at"],
            ), default=None)
            vendor_power = ({key: recent.get(key) for key in clock_fields} |
                            {"kw": self.kw(recent["power"]["pv_w"])} if recent else None)
            power = self.kw(flow["pv_w"])
            power_source = "CANONICAL" if power is not None else None
            channel = flow["channels"]["pv_w"]
            power_reading = {"quality": channel["quality"], "valid_until": channel["valid_until"],
                             "source_timestamp": (channel["sources"][0].get("source_timestamp")
                                                  if channel["sources"] else None)}
            if (power is None and vendor_power and vendor_power["measurement_fresh"]
                    and not vendor_power["receipt_expired"]):
                power = vendor_power["kw"]
                power_source = "VENDOR_REPORTED"
                power_reading = vendor_power
            today_yield = self.vendor_today(report)
            rows.append(
                {
                    **site,
                    "current_power_kw": power,
                    "power_source": power_source,
                    "power_reading": power_reading,
                    "vendor_power_reading": vendor_power,
                    "vendor_reading": {key: report.get(key) for key in clock_fields},
                    "today_yield_kwh": today_yield,
                    "yield_calendar_day": report.get("calendar_day") if today_yield is not None and report else None,
                    "yield_source": "VENDOR_REPORTED" if today_yield is not None else None,
                    "performance_ratio_pct": None,
                    "cloud_connections": self.site_connections(site["id"]),
                    "operating_status": (report or {}).get("operating_status"),
                    "measurement_status": "CANONICAL" if power_source == "CANONICAL" else (
                        "VENDOR_REPORTED" if power is not None or today_yield is not None
                        else "AWAITING_DATA"),
                    # Legacy availability field; connection/operation remain
                    # explicit above. A current vendor zero is still data.
                    "status": "WARNING" if alerts[site_id] else "NORMAL" if (
                        power is not None or today_yield is not None
                    ) else "UNKNOWN",
                    "region": "UNKNOWN",
                    "weather": {"condition": "UNKNOWN", "irradiance_w_per_m2": None, "temperature_c": None},
                    "alert_count": alerts[site_id],
                }
            )
        known = sum(r.get("latitude") is not None and r.get("longitude") is not None for r in rows)
        power = [r["current_power_kw"] for r in rows]
        return {
            "plants": rows,
            "clusters": cluster_plants(rows),
            "summary": {
                "total_plants": len(rows),
                "geocoded_plants": known,
                "missing_gps_plants": len(rows) - known,
                "total_mwp": sum(r.get("capacity_kwp") or 0 for r in rows) / 1000,
                "current_mw": sum(power) / 1000 if power and all(v is not None for v in power) else None,
                "active_warnings": sum(r["alert_count"] for r in rows),
            },
        }

    def device_documentation(self, device, info=None, *, source_urls=None):
        from .catalog import data

        if source_urls is None:
            source_urls = {row["id"]: row.get("url") for row in data("source-registry.json")}
        if info is None:
            info = self.controller.reported_information(device) or {}
        model, reported_model = device.identity.model, info.get("reported_model")
        exact_model = None if model and reported_model and model != reported_model else model or reported_model
        config = self.store.get("integration", device.integration_id) or {}
        platform = config.get("platform") if config.get("vendor") == device.identity.vendor else None
        return [
            doc for doc in self.controller.registry.describe(device.identity.vendor)["documentation"]
            if doc.get("device_type", device.type) == device.type
            and (not doc.get("model") or doc["model"] == exact_model)
            and (not doc.get("platform") or doc["platform"] == platform)
            and doc.get("url", "").startswith("https://")
            and source_urls.get(doc.get("source_id")) == doc["url"]
        ]

    def control_state(self, device, who):
        channels = device_values(self.controller, device)
        site = self.site(device.site_id)
        telemetry = {}
        for field, metric in {
            "p_ac_kw": "inverter_ac_w",
            "p_pv_kw": "pv_w",
            "p_charge_kw": "battery_charge_w",
            "p_discharge_kw": "battery_discharge_w",
            "p_grid_kw": "grid_import_w",
        }.items():
            telemetry[field] = self.kw(value(channels, metric, "W"))
        telemetry.update(
            soc_pct=value(channels, "soc_pct", "%"),
            v_grid_v=value(channels, "grid_voltage_v", "V"),
            f_grid_hz=value(channels, "grid_frequency_hz", "Hz"),
            temp_c=value(channels, "inverter_temperature_c", "°C"),
            status="UNKNOWN",
            work_mode=None,
        )
        caps = self.controller.capabilities(device)
        intent_capabilities = []
        accepted_count = 0
        for capability in caps:
            accepted = False
            if capability.readback_fields:
                try:
                    capability.validate_acceptance(device)
                except (ValueError, TypeError):
                    pass
                else:
                    accepted = True
                    accepted_count += 1
            intent_capabilities.append({**capability.model_dump(mode="json"), "acceptance_valid": accepted})
        mode_reader = self.controller.adapters.get(device.integration_id)
        scopes = configuration_read_scopes(mode_reader, device)
        equipment = self.equipment(device)
        telemetry["status"] = equipment["status"]
        return {
            "device": {
                **equipment,
                "site_name": site.get("name"),
                "location": site.get("address"),
                "connection_type": device.identity.protocol_version,
                "cloud_connected": None,
                "latency_sec": None,
            },
            "telemetry": telemetry,
            "parameters": {},
            "configuration_read_scopes": scopes,
            "operating_mode_available": callable(getattr(mode_reader, "operating_mode", None))
            and device.type in getattr(mode_reader, "operating_mode_types", ()),
            "mode_settings_available": callable(getattr(mode_reader, "mode_settings", None))
            and device.type in getattr(mode_reader, "mode_settings_types", ()),
            "capabilities": {
                key: {"status": "UNKNOWN", "code": "UNKNOWN"}
                for key in ("read_params", "write_params", "custom_cmd", "grid_setting", "firmware_ota")
            },
            "intent_capabilities": intent_capabilities,
            "control_implementation": self.controller.registry.describe(device.identity.vendor).get(
                "control_implementation", "unverified"
            ),
            "safety": {
                "hardware_accepted": bool(accepted_count),
                "missing_identity_fields": device.identity.missing_control_fields(),
                "readback_contract_count": sum(bool(c.readback_fields) for c in caps),
                "accepted_intent_count": accepted_count,
                "controller_writes_enabled": self.controller.engine.writes_enabled,
                "can_write": False,
                "lock_reason": "PREVIEW_AND_CONFIRM_REQUIRED",
                "role_tier": who.role,
                "readback_timeout_sec": self.controller.engine.timeout_seconds,
            },
        }

    def topology(self, site_id):
        with self.store.transaction():
            return self._topology(site_id)

    def _topology(self, site_id):
        devices = self.devices(site_id)
        relationships = EquipmentRelationships(self.controller).display_links(devices)
        device_ids = {d.id for d in devices}
        records = [
            r for r in self.store.list("topology") if r.get("site_id") == site_id and not r.get("archived")
        ]
        # Imported/old records may refer to removed equipment or another site.
        # Never draw those links or expose their foreign endpoint IDs in this scope.
        visible_records, edges, unresolved = [], [], 0
        for record in records:
            valid = []
            for edge in record.get("edges", []):
                if (not isinstance(edge, dict)
                        or edge.get("source") not in device_ids
                        or edge.get("target") not in device_ids
                        or edge.get("source") == edge.get("target")):
                    unresolved += 1
                    continue
                valid.append(edge)
            visible_records.append({**record, "edges": valid})
            edges.extend(valid)
        return {
            "site": self.site(site_id),
            "records": visible_records,
            "nodes": [self.equipment(d, relationships) for d in devices],
            "equipment_hierarchy": EquipmentRelationships(self.controller).forest(site_id, devices),
            "edges": edges,
            "connection_source": "DECLARED",
            "unresolved_connection_count": unresolved,
            "electrical": {
                "pv_strings": [],
                "pv_total_power_kw": self.kw(self.flow(site_id)["pv_w"]),
                **{k: {} for k in ("bess", "inverter", "ac_panel", "meter", "eps_backup", "grid")},
            },
            "validation": {
                k: {"status": "UNKNOWN", "reason": "MEASUREMENTS_REQUIRED"}
                for k in ("dc_ac_ratio", "rs485_bus", "phase_balance")
            },
            "hierarchy": {
                "name": self.site(site_id).get("name"),
                "type": "SITE",
                "children": [{"id": d.id, "name": d.name or d.vendor_id, "type": d.type} for d in devices],
            },
        }
