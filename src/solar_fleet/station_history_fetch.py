"""Explicit one-day historical reads with unchanged live projection and quotas."""

import json
import time
import uuid
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from math import ceil

from fastapi import HTTPException
from pydantic import ValidationError

from .budgets import LocalRateBudgetExhausted
from .configuration_acquisition import digest
from .domain import Role, SafetyError, utcnow
from .observation_history import ArchiveBackpressure
from .reported_tariffs import TariffReport
from .security import require_session_principal
from .station_history_contract import (
    StationEnergyReport,
    StationHistoryQuery,
    StationHistoryReport,
    history_days,
)
from .transport_guard import guarded_read
from .vendor_clock import monitoring_zone


@dataclass(frozen=True)
class StationEnergyContext:
    signature: str
    serials: tuple[str, ...]
    available: bool
    zone: str | None
    station_id: str


class StationHistoryFetch:
    def __init__(self, controller):
        self.controller = controller
        self.active = set()
        self.cooldowns = {}
        self.tariff_cache = {}
        self.energy_cache = {}

    @contextmanager
    def permit(self, site_id, key, *, defer_on_local_budget=False):
        now = time.monotonic()
        self.cooldowns = {k: expiry for k, expiry in self.cooldowns.items() if expiry > now}
        if site_id in self.active or len(self.active) >= 2:
            raise SafetyError("station_history_read_busy")
        if key in self.cooldowns:
            if defer_on_local_budget:
                retry_after = ceil(self.cooldowns[key] - now)
                raise HTTPException(409, "station_history_read_cooldown", headers={"Retry-After": str(retry_after)})
            raise SafetyError("station_history_read_cooldown")
        if len(self.cooldowns) >= 256:
            raise SafetyError("station_history_read_busy")
        # Failure spends the same claim. Direct vendor reads are never replayed.
        self.cooldowns[key] = now + 300
        self.active.add(site_id)
        try:
            yield
        except SafetyError as error:
            if defer_on_local_budget and str(error) == "local_rate_budget_exhausted":
                delay = max(5, error.retry_after) if isinstance(error, LocalRateBudgetExhausted) else 60
                self.cooldowns[key] = time.monotonic() + delay
            raise
        finally:
            self.active.discard(site_id)

    def energy_context(self, site_id, report, who, *, devices=None, monitoring=False):
        if not who.can_access(site_id) or (not monitoring and not report):
            return None
        from .controller import entity_id

        ctl, store = self.controller, self.controller.store
        site = store.get("site", site_id) or {}
        integration = site.get("integration_id")
        config = store.get("integration", integration) or {}
        station_id = str(site.get("vendor_id"))
        zone = (report or {}).get("source_timezone")
        if (site.get("source") != "VENDOR_CLOUD" or site.get("vendor_id") is None
                or not config.get("enabled") or config.get("vendor") != site.get("vendor")
                or report and report["station_id"] != station_id):
            return None
        try:
            adapter = ctl.integration_adapter(integration, cached_only=True)
        except SafetyError:
            return None
        discovery_zone = getattr(adapter, "station_energy_timezone", None)
        if monitoring and callable(discovery_zone):
            # An adapter may attest its current discovered station calendar
            # before the independent rotating station snapshot has arrived.
            native_zone = discovery_zone(station_id)
            if native_zone is None or zone is not None and native_zone != zone:
                return None
            zone = native_zone
        supports = getattr(adapter, "supports_station_energy_period", None)
        devices = sorted((device.id, device.vendor_id) for device in (ctl.devices() if devices is None else devices)
                         if device.site_id == site_id and device.integration_id == integration
                         and not device.metadata.get("discovery_missing"))
        if not devices:
            return None
        bindings = [entity_id(integration, "binding", serial) for _, serial in devices]
        for (device_id, serial), binding_id in zip(devices, bindings, strict=True):
            binding = store.get("binding", binding_id) or {}
            expected = {"site_id": site_id, "device_id": device_id, "integration_id": integration,
                        "vendor_device_sn": serial, "source": "VENDOR_CLOUD", "telemetry_enabled": True}
            if any(binding.get(field) != value for field, value in expected.items()):
                return None
        revisions = store.object_revisions({"site": [site_id], "integration": [integration], "binding": bindings})
        available = (who.role == Role.ADMIN and "*" in who.site_ids and callable(supports) and supports()
                     and monitoring_zone(zone) is not None)
        return StationEnergyContext(digest([id(adapter), revisions, devices, zone]),
                                    tuple(serial for _, serial in devices), available, zone, station_id)

    def energy_days(self, site_id, context, now):
        if not context:
            return {}
        zone = monitoring_zone(context.zone)
        if zone is None:
            return {}
        today = now.astimezone(zone).date().isoformat()
        tick = time.monotonic()
        with self.controller.store.lock:
            return {row.start_date: row.generation_kwh
                    for (cached_site, *_), (expiry, signature, read_day, daily) in self.energy_cache.items()
                    if cached_site == site_id and expiry > tick and signature == context.signature
                    for row in daily if row.generation_kwh is not None
                    and (row.start_date < read_day or read_day == today)}

    async def fetch_energy(self, site_id, period, who, request, *, monitoring=False):
        ctl, store = self.controller, self.controller.store

        def authorize():
            require_session_principal(store, request.cookies.get("solar_session"), who)
            if not who.can_access(site_id):
                raise HTTPException(403, "site_access_denied")
            if who.role != Role.ADMIN or "*" not in who.site_ids:
                raise HTTPException(403, "global_admin_required")

        def check_dates(zone, now):
            today = now.astimezone(zone).date()
            end = today if monitoring else today - timedelta(days=1)
            if not (today - timedelta(days=62) <= date.fromisoformat(period.start_day)
                    <= date.fromisoformat(period.end_day) <= end):
                raise SafetyError("station_energy_period_invalid")
            return today.isoformat()

        authorize()
        report = ctl.reported_station(site_id)
        context = self.energy_context(site_id, report, who, monitoring=monitoring)
        if not context or not context.available:
            raise SafetyError("station_energy_period_unavailable")
        site = store.get("site", site_id)
        source_timezone = context.zone
        zone = monitoring_zone(source_timezone)
        read_day = check_dates(zone, utcnow())
        adapter = ctl.adapters[site["integration_id"]]

        def guard():
            authorize()
            if self.energy_context(site_id, ctl.reported_station(site_id), who, monitoring=monitoring) != context:
                raise SafetyError("vendor_read_context_changed")

        with self.permit(site_id, (site_id, "energy", period.start_day, period.end_day)):
            result = await guarded_read(guard, adapter.station_energy_period,
                                        context.station_id, period, source_timezone, context.serials)
            try:
                if not isinstance(result, StationEnergyReport):
                    raise ValueError
                result = StationEnergyReport.model_validate(result)
                if (result.station_id != context.station_id or result.source_timezone != source_timezone
                        or result.start_day != period.start_day or result.end_day != period.end_day):
                    raise ValueError
            except (ValidationError, ValueError, TypeError, OverflowError):
                raise SafetyError("vendor_invalid_station_energy_period") from None
            received = utcnow()
            if check_dates(zone, received) != read_day and period.end_day == read_day:
                raise SafetyError("station_energy_period_invalid")
            with store.transaction():
                guard()
                store.audit("station_energy_period_read", {"site_id": site_id, "operator": who.id,
                    "start_day": period.start_day, "end_day": period.end_day, "days": len(result.daily_energy)})
            with store.lock:
                guard()
                key = site_id, period.start_day, period.end_day
                now = time.monotonic()
                self.energy_cache = {k: v for k, v in self.energy_cache.items() if v[0] > now and k != key}
                if len(self.energy_cache) >= 128:
                    self.energy_cache.pop(next(iter(self.energy_cache)))
                self.energy_cache[key] = now + 300, context.signature, read_day, tuple(result.daily_energy)
            return {**result.model_dump(mode="json", exclude={"station_id"}), "context": context.signature,
                    "received_at": received.isoformat(), "quality": "VENDOR_REPORTED", "control_eligible": False}

    @staticmethod
    def day_bounds(zone, now, tariffs=False):
        low, high = history_days(zone, now)
        return low, (date.fromisoformat(high) + timedelta(days=1)).isoformat() if tariffs else high

    def history_source(self, site, config, adapter, who, *, tariffs):
        """Use a verified discovery calendar when the adapter can attest one."""
        if not tariffs and callable(getattr(adapter, "station_energy_timezone", None)):
            context = self.energy_context(site["id"], None, who, monitoring=True)
            return (context.zone, context.signature) if context and context.available else None
        current = self.controller.store.get("station_report", site["id"]) or {}
        report = current.get("report", {})
        if (current.get("integration_id") == config["id"]
                and current.get("credential_revision") == config.get("credential_revision")
                and report.get("station_id") == str(site["vendor_id"])):
            return report.get("source_timezone"), None
        return None

    def capability(self, site_id, who, *, tariffs=False):
        """Local only: do not open a connection/secret merely to show a picker."""
        store = self.controller.store
        site = store.get("site", site_id) or {}
        config = store.get("integration", site.get("integration_id", "")) or {}
        adapter = self.controller.adapters.get(config.get("id"))
        allowed = (who.role == Role.ADMIN and "*" in who.site_ids and who.can_access(site_id)
                   and site.get("source") == "VENDOR_CLOUD" and config.get("enabled")
                   and config.get("vendor") == site.get("vendor")
                   and site.get("vendor_id") is not None
                   and callable(getattr(adapter, "station_tariffs" if tariffs else "station_history", None)))
        source = self.history_source(site, config, adapter, who, tariffs=tariffs) if allowed else None
        if source:
            try:
                low, high = self.day_bounds(source[0], utcnow(), tariffs)
                return {"fetch_available": True, "fetch_min_day": low, "fetch_max_day": high}
            except (ValueError, TypeError):
                pass
        return {"fetch_available": False}

    def tariff_context(self, site_id):
        from .controller import entity_id
        ctl, store = self.controller, self.controller.store
        report = ctl.reported_station(site_id)
        site = store.get('site', site_id) or {}
        if not report:
            return None
        integration = site.get('integration_id')
        devices = [d for d in ctl.devices() if d.site_id == site_id and d.integration_id == integration]
        return {'revisions':store.object_revisions({'site':[site_id], 'integration':[integration],
            'binding':[entity_id(integration,'binding',d.vendor_id) for d in devices]}),
            'devices':sorted((d.id,d.vendor_id,d.type,d.metadata.get('discovery_missing',False)) for d in devices),
            'adapter':id(ctl.adapters.get(integration)), 'zone':report.get('source_timezone')}

    def tariffs(self, site_id, day, who):
        """Bounded RAM only. A local read never opens transport or renews expiry."""
        now = time.monotonic()
        self.tariff_cache = {k:v for k,v in self.tariff_cache.items() if v[0] > now}
        capability = self.capability(site_id, who, tariffs=True)
        current = self.controller.reported_station(site_id) or {}
        if not day:
            try:
                _,day = self.day_bounds(current.get('source_timezone'), utcnow(), True)
            except (ValueError,TypeError):
                day = None
        if day:
            StationHistoryQuery(day=day)
        cached = self.tariff_cache.get((site_id,day))
        curve = None
        if cached and cached[2] == self.tariff_context(site_id):
            curve = deepcopy(cached[1])
        return {'day':day,'tariff_curve':curve,**capability}

    async def fetch(self, site_id, day, who, request, *, tariffs=False):
        ctl, store = self.controller, self.controller.store

        def authorize():
            require_session_principal(store, request.cookies.get("solar_session"), who)
            if who.role != Role.ADMIN or "*" not in who.site_ids:
                raise HTTPException(403, "global_admin_required")
            if not who.can_access(site_id):
                raise HTTPException(403, "site_access_denied")

        authorize()
        site = store.get("site", site_id)
        if not site:
            raise HTTPException(404, "site_not_found")
        config = store.get("integration", site.get("integration_id", ""))
        if (site.get("source") != "VENDOR_CLOUD" or not config or not config.get("enabled")
                or site.get("vendor") != config.get("vendor") or not site.get("vendor_id")):
            raise SafetyError("station_history_source_unavailable")
        adapter = ctl.integration_adapter(config["id"])
        reader = getattr(adapter, "station_tariffs" if tariffs else "station_history", None)
        if not callable(reader):
            raise SafetyError("adapter_feature_not_implemented")
        source = self.history_source(site, config, adapter, who, tariffs=tariffs)
        if source is None:
            raise SafetyError("station_history_source_unavailable")
        zone = source[0]
        try:
            StationHistoryQuery(day=day)
            low, high = self.day_bounds(zone, utcnow(), tariffs)
            if not low <= day <= high:
                raise ValueError()
        except (TypeError, ValueError):
            raise SafetyError("station_history_day_outside_window") from None
        revisions = store.object_revisions({"site": [site_id], "integration": [config["id"]]})
        tariff_context = self.tariff_context(site_id) if tariffs else None
        if tariffs and tariff_context is None:
            raise SafetyError('station_history_source_unavailable')

        def guard():
            authorize()
            if (store.object_revisions(revisions) != revisions
                    or store.get("site", site_id) != site
                    or store.get("integration", config["id"]) != config
                    or ctl.adapters.get(config["id"]) is not adapter
                    or self.history_source(site, config, adapter, who, tariffs=tariffs) != source
                    or tariffs and self.tariff_context(site_id) != tariff_context):
                raise SafetyError("vendor_read_context_changed")

        guard()
        key = (site_id, day, 'tariff') if tariffs else (site_id,day)
        with self.permit(site_id, key):
            payload = await guarded_read(guard, reader, str(site["vendor_id"]), day)
            try:
                model = TariffReport if tariffs else StationHistoryReport
                if not isinstance(payload, model):
                    raise ValueError()
                result = model.model_validate_json(json.dumps(
                    payload.model_dump(mode="json"), allow_nan=False))
            except (ValidationError, ValueError, TypeError, OverflowError):
                raise SafetyError("vendor_invalid_station_history") from None
            guard()
            if (result.station_id != str(site["vendor_id"]) or result.day != day or result.source_timezone != zone):
                raise SafetyError("vendor_invalid_station_history")
            received = utcnow()
            # A request crossing local midnight must still satisfy the same
            # completed-day window. Never renew observation times to receipt time.
            low, high = self.day_bounds(zone, received, tariffs)
            if not low <= day <= high or (not tariffs and any(datetime.fromisoformat(p.timestamp) > received for p in result.power_curve)):
                raise SafetyError("station_history_day_outside_window")
            if tariffs:
                response = {**result.model_dump(mode='json', exclude={'station_id'}),
                    'received_at':received.isoformat(), 'receipt_valid_until':(received+timedelta(seconds=300)).isoformat(),
                    'receipt_expired':False,'state':'REPORTED' if result.points else 'EMPTY'}
                with store.transaction():
                    guard()
                    store.audit('station_tariff_read', {'site_id':site_id,'operator':who.id,'day':day,'points':len(result.points)})
                guard()
                self.tariff_cache = {k:v for k,v in self.tariff_cache.items() if v[0] > time.monotonic()}
                while len(self.tariff_cache) >= 8:
                    self.tariff_cache.pop(next(iter(self.tariff_cache)))
                self.tariff_cache[(site_id,day)] = (time.monotonic()+300,deepcopy(response),tariff_context)
                return response
            archived, archive_state = False, "EMPTY"
            with store.transaction():
                guard()
                if result.power_curve:
                    try:
                        receipt = store.archive_receipt(site_id=site_id, device_id=None, integration_id=config["id"],
                            binding_id=config["id"], source="VENDOR_CLOUD", kind="station_power_curve",
                            received_at=received, payload={"station_id": result.station_id,
                                "source_timezone": zone, "points": [p.model_dump() for p in result.power_curve],
                                "quality": "VENDOR_REPORTED", "request_day": day},
                            receipt_id="history:" + uuid.uuid4().hex)
                        archived = receipt is not None
                        archive_state = "STORED" if archived else "DISABLED"
                    except ArchiveBackpressure:
                        archive_state = "BACKPRESSURE"
                store.audit("station_history_read", {"site_id": site_id, "operator": who.id,
                    "day": day, "points": len(result.power_curve), "archived": archived})
            guard()
            return {**result.model_dump(mode="json", exclude={"station_id"}), "source": "VENDOR_CLOUD",
                    "day": day, "available_dates": [day] if archived else [], "source_clock": day,
                    "state": "REPORTED" if result.power_curve else "EMPTY", "truncated": False,
                    "coverage_complete": False, "archived": archived, "archive_state": archive_state,
                    "received_at": received.isoformat(), **self.capability(site_id, who)}
