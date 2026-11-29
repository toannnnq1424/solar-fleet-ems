from __future__ import annotations

import asyncio
import hashlib
import json
import time
import uuid
from datetime import datetime, timedelta

from pydantic import ValidationError

from .adapters.plugins import builtins
from .budgets import Budgets
from .catalog import capabilities
from .control import CommandEngine
from .data_policy import CACHE_TTL
from .data_workspace import accepted_profile, apply_profile, collection_due, minimum_collection_interval
from .device_information import DeviceInformation, identity_text, reported_name_text
from .deye_connection import require_managed_application
from .domain import Device, DeviceIdentity, SafetyError, Sample, Source, VendorError, utcnow
from .equipment_relationships import EquipmentRelationships
from .incidents import IncidentService
from .integration import DeviceReport, ReadAdapter, StationReport
from .observation_history import ArchiveBackpressure
from .security import Vault, principal, redact
from .station_history_fetch import StationHistoryFetch
from .storage import Store
from .telemetry import normalize_points, refresh_quality
from .transport_guard import guarded_read
from .vendor_clock import monitoring_clock_status, monitoring_instant
from .vendor_errors import VendorRequestError

STATION_RATE_LIMITS = frozenset({
    "local_rate_budget_exhausted", "vendor_rate_limited", "vendor_backoff_active",
    "vendor_auth_or_permission_denied",
})


def entity_id(*parts) -> str:
    return hashlib.sha256("|".join(str(x) for x in parts).encode()).hexdigest()[:24]


class Controller:
    """One local process. No fake integrations, vendor switching or writable protocol fallbacks."""

    def __init__(self, store: Store, vault: Vault, *, writes_enabled=False, registry=None):
        self.store, self.vault = store, vault
        self.incidents = IncidentService(store)
        self.adapters = {}
        self.adapter_credentials = {}
        self.station_report_attempts = {}
        self.station_power_attempts = {}
        self.station_reads = StationHistoryFetch(self)
        self.registry = registry if registry is not None else builtins()
        self.budgets = Budgets()
        self.poll_lock = asyncio.Lock()
        self.poll_task = None
        self.last_poll = 0.0
        self.engine = CommandEngine(
            store,
            self.device,
            self.adapter,
            self.capability,
            lambda id: principal(store, id),
            writes_enabled=writes_enabled,
            compiler=self.registry.compile,
        )

    def device(self, id: str) -> Device:
        row = self.store.get("device", id)
        if not row:
            raise SafetyError("device_not_found")
        return Device.model_validate(row)

    def devices(self) -> list[Device]:
        return [Device.model_validate(d) for d in self.store.list("device")]

    def _information_context(self, device: Device):
        """Scope a last-read observation, never a commissioned identity/profile."""
        binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
        config = self.store.get("integration", device.integration_id)
        binding = self.store.get("binding", binding_id)
        expected = {"device_id": device.id, "site_id": device.site_id,
                    "integration_id": device.integration_id, "vendor_device_sn": device.vendor_id,
                    "source": "VENDOR_CLOUD"}
        if (device.metadata.get("discovery_missing") or not config or not config.get("enabled") or config.get("vendor") != device.identity.vendor
                or not binding or not binding.get("telemetry_enabled")
                or any(binding.get(key) != value for key, value in expected.items())
                or not self.store.get("site", device.site_id)):
            return None
        return {**expected, "identity": device.identity.model_dump(mode="json"), "type": device.type,
                "revisions": self.store.object_revisions({"integration": [device.integration_id],
                    "binding": [binding_id], "site": [device.site_id]})}

    def remember_information(self, device: Device, result: DeviceInformation):
        context = self._information_context(device)
        if context is None or result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        # Replace the complete last read, including partial/empty outcomes. Never
        # carry older fields forward under a newer response time.
        self.store.put("device_information", device.id, {"site_id": device.site_id,
            "context": context, "observation": result.model_dump(mode="json")})

    def reported_information(self, device: Device):
        row = self.store.get("device_information", device.id)
        context = self._information_context(device) if row else None
        if not row or context is None or row.get("context") != context:
            return None
        try:
            result = DeviceInformation.model_validate_json(json.dumps(row["observation"], allow_nan=False))
            if (result.serial != device.vendor_id or result.received_at.tzinfo is None
                    or result.received_at > utcnow()):
                return None
        except (KeyError, TypeError, ValueError):
            return None
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": device.id,
                "available": result.information_read or result.firmware_read}

    def adapter(self, device: Device) -> ReadAdapter:
        return self.integration_adapter(device.integration_id)

    def create_integration_adapter(self, config, credentials) -> ReadAdapter:
        return self.registry.create(config, credentials, self.budgets.for_vendor(config["vendor"]))

    def integration_adapter(self, id: str, *, cached_only=False) -> ReadAdapter | None:
        config = self.store.get("integration", id)
        if not config or not config.get("enabled"):
            raise SafetyError("integration_not_available")
        require_managed_application(self.store, config)
        revision = config.get("credential_revision")
        if id in self.adapters:
            cached = self.adapter_credentials.get(id)
            if cached is not None and cached[0] is self.adapters[id] and cached[1] != revision:
                # Fail closed until explicitly evicted/reopened. Do not close an
                # in-flight transport from this synchronous accessor.
                raise SafetyError("integration_credentials_changed")
        if id not in self.adapters:
            if cached_only:
                return None
            self.adapters[id] = self.create_integration_adapter(config, self.vault.get(id))
        self.adapter_credentials[id] = (self.adapters[id], revision)
        return self.adapters[id]

    def capability(self, device: Device, intent: str):
        commissioned = self.registry.profiles.resolve(device, intent)
        if commissioned is not None:
            return commissioned
        candidate = next((c for c in capabilities(device) if c.intent == intent), None)
        if candidate is None:
            raise SafetyError("intent_unknown")
        return candidate

    def capabilities(self, device: Device):
        intents = dict.fromkeys(c.intent for c in capabilities(device))
        for profile in self.registry.profiles.candidates(device):
            intents.update(dict.fromkeys(c.intent for c in profile.contracts))
        return [self.capability(device, intent) for intent in intents]

    async def start(self):
        self.store.recover_commands()
        self.poll_task = asyncio.create_task(self._loop())

    async def close(self):
        if self.poll_task:
            self.poll_task.cancel()
            await asyncio.gather(self.poll_task, return_exceptions=True)
        await self.engine.close()
        await asyncio.gather(*(a.close() for a in self.adapters.values()), return_exceptions=True)

    async def _loop(self):
        while True:
            try:
                await self.poll()
            except asyncio.CancelledError:
                raise
            except Exception:
                self.store.audit("system", {"event": "poll_failed", "reason": "internal_poll_error"})
            # Check due accounts often; collection_due still enforces each
            # provider/policy interval. A 120s scheduler rounded 300s up to 360s.
            await asyncio.sleep(15)

    async def discover(self, config: dict, adapter: ReadAdapter):
        plugin = self.registry.require(config["vendor"])
        # Stage network reads without mutating inventory. Conservative snapshots
        # also protect shared devices/sites discovered through another account.
        with self.store.transaction():
            snapshot = {kind: self.store.list(kind) for kind in ("site", "device", "binding", "discovery", "equipment_relationship")}
            revisions = self.store.revisions(*snapshot)
            # Transport identity is known before I/O, unlike discovered inventory.
            integration_revisions = self.store.object_revisions({"integration": [config["id"]]})

        def check_context():
            if (
                not config.get("enabled")
                or self.store.revisions(*revisions) != revisions
                or self.store.object_revisions(integration_revisions) != integration_revisions
                or self.store.get("integration", config["id"]) != config
                or self.adapters.get(config["id"]) is not adapter
                or any(self.store.list(kind) != rows for kind, rows in snapshot.items())
            ):
                raise SafetyError("discovery_context_changed")

        check_context()
        stations = await guarded_read(check_context, adapter.stations)
        check_context()
        inventory = []
        for station in stations:
            vendor_id = plugin.plant(station).external_id
            if type(vendor_id) not in (int, str) or str(vendor_id).strip() == "":
                raise SafetyError("station_identity_invalid")
            rows = await guarded_read(check_context, adapter.devices, vendor_id)
            check_context()
            inventory.append((station, rows))
        with self.store.transaction():
            check_context()
            self._persist_discovery(config, inventory)
        if hasattr(adapter, "inventory_ready"):
            adapter.inventory_ready = True

    def _persist_discovery(self, config: dict, inventory: list):
        """Synchronous, atomic inventory update; never await inside its transaction."""
        plugin = self.registry.require(config["vendor"])
        vendor = config["vendor"]
        # Carry only observations valid immediately before this atomic discovery.
        # Routine discovered_at/site/binding rewrites otherwise invalidate every
        # model/version receipt. Never revive an observation invalidated by a
        # prior credential/scope/ABA change, and never retimestamp the observation.
        information = {}
        for row in self.store.list("device"):
            if row.get("integration_id") == config["id"]:
                current = Device.model_validate(row)
                if self.reported_information(current) is not None:
                    information[current.id] = self.store.get("device_information", current.id)
        discovered, relationships = [], []
        for station, rows in inventory:
            observed_plant = plugin.plant(station)
            vendor_id = observed_plant.external_id
            if type(vendor_id) not in (int, str) or str(vendor_id).strip() == "":
                raise SafetyError("station_identity_invalid")
            site_id = entity_id(vendor, config["region"], "station", vendor_id)
            site = {
                "id": site_id,
                "integration_id": config["id"],
                "vendor_id": vendor_id,
                "name": observed_plant.name,
                "vendor": vendor,
                "timezone": observed_plant.timezone,
                "source": "VENDOR_CLOUD",
                "discovered_at": utcnow().isoformat(),
                "native": redact(station),
            }
            if observed_plant.address or observed_plant.coordinates or observed_plant.pv_capacity_kwp is not None:
                site["discovered_location"] = {
                    "credential_revision": config.get("credential_revision"),
                    "address": observed_plant.address,
                    "coordinates": observed_plant.coordinates,
                    "pv_capacity_kwp": observed_plant.pv_capacity_kwp,
                }
            if observed_plant.connection_state:
                site["reported_connection"] = {
                    "state": observed_plant.connection_state,
                    "received_at": site["discovered_at"],
                    "credential_revision": config.get("credential_revision"),
                }
            self.store.put("site", site_id, site)
            for raw in rows:
                observed = plugin.device(raw)
                serial = observed.serial
                if not isinstance(serial, str) or not serial:
                    raise SafetyError("device_identity_invalid")
                # A serial seen through two accounts must not create two independent command queues.
                id = entity_id(vendor, "device", serial)
                binding_id = entity_id(config["id"], "binding", serial)
                if id in discovered:
                    raise SafetyError("ambiguous_device_site_binding")
                previous = self.store.get("device", id)
                device = Device(
                    id=id,
                    site_id=site_id,
                    integration_id=config["id"],
                    vendor_id=serial,
                    type=observed.type,
                    identity=DeviceIdentity(
                        vendor=vendor,
                        model=observed.model,
                        region=config["region"],
                        account_type=config.get("account_type"),
                        privilege=config.get("privilege"),
                    ),
                    last_seen=observed.timestamp,
                    online=observed.online,
                    metadata={
                        "discovery": redact(raw),
                        "product_id": observed.product_id,
                        "identity_state": "UNKNOWN",
                        "declared_equipment_brand": config.get("equipment_brand"),
                    },
                )
                if previous:
                    if previous["site_id"] != site_id or previous["type"] != device.type:
                        raise SafetyError("ambiguous_device_site_or_type_binding")
                    # Discovery is not commissioning; do not convert productId into a claimed model number.
                    device.last_seen = Device.model_validate(previous).last_seen
                    device.name = previous.get("name")
                    if previous["integration_id"] != config["id"]:
                        # Keep one explicit primary transport; additional account paths remain separate bindings.
                        device = Device.model_validate(previous)
                if device.integration_id == config["id"]:
                    if reported_name_text(observed.reported_name):
                        device.metadata["reported_inventory_name"] = observed.reported_name
                    if observed.configuration_on_parent:
                        device.metadata["configuration_on_parent"] = True
                    if observed.inventory_clock_reported and observed.timestamp:
                        device.metadata["inventory_observation"] = {
                            "source_timestamp": observed.timestamp.isoformat(),
                            "received_at": site["discovered_at"],
                            "credential_revision": config.get("credential_revision"),
                        }
                self.store.put("device", id, device.model_dump(mode="json"))
                previous_binding = self.store.get("binding", binding_id) or {}
                self.store.put(
                    "binding",
                    binding_id,
                    {
                        "id": binding_id,
                        "device_id": id,
                        "site_id": site_id,
                        "source": "VENDOR_CLOUD",
                        "integration_id": config["id"],
                        "vendor_device_sn": serial,
                        "telemetry_enabled": previous_binding.get("telemetry_enabled", True),
                        "control_enabled": False,
                        "evidence_ids": list(plugin.evidence_ids),
                    },
                )
                discovered.append(id)
                relationships.append((device,observed.relationship))
        EquipmentRelationships(self).reconcile(config,relationships)
        for old in self.store.list("device"):
            if old["integration_id"] == config["id"] and old["id"] not in discovered:
                old["online"] = None
                old["metadata"]["discovery_missing"] = True
                self.store.put("device", old["id"], old)
        for id, row in information.items():
            if id not in discovered:
                continue
            context = self._information_context(self.device(id))
            if context is not None and {k: v for k, v in context.items() if k != "revisions"} == {
                k: v for k, v in row["context"].items() if k != "revisions"
            }:
                self.store.put("device_information", id, {**row, "context": context})
        self.store.put("discovery", config["id"], {"last_success": utcnow().isoformat()})

    async def poll(self, *, integration_ids=None, preferred_device_id=None, preferred_site_id=None):
        if self.poll_lock.locked():
            raise SafetyError("poll_already_running")
        if time.monotonic() - self.last_poll < 15:
            raise SafetyError("poll_cooldown")
        async with self.poll_lock:
            results = []
            for config in self.store.list("integration"):
                if integration_ids is not None and config["id"] not in integration_ids:
                    continue
                plugin = self.registry.find(config["vendor"])
                minimum = minimum_collection_interval(config, plugin.registration if plugin else {})
                if not config.get("enabled") or not collection_due(
                    self.store, config, minimum_interval=minimum
                ):
                    continue
                self.last_poll = time.monotonic()
                state = {"id": config["id"], "last_attempt": utcnow().isoformat(), "state": "CONNECTING"}
                target_read = None
                read_stage = "DISCOVERY"
                def archive_monitoring(**envelope):
                    try:
                        receipt = self.store.archive_receipt(**envelope)
                        if receipt is None:
                            state['archive_state'] = 'DISABLED'
                            return False
                        return True
                    except ArchiveBackpressure as exc:
                        # A saturated logical history budget must not freeze the
                        # latest display. Disk, payload and identity failures still
                        # abort atomically. append_receipt checked disk first.
                        if str(exc) != "archive_capacity_exceeded":
                            raise
                        state["archive_state"] = "BACKPRESSURE"
                        state["archive_error"] = str(exc)
                        state["archive_skipped_receipts"] = state.get("archive_skipped_receipts", 0) + 1
                        gap_id = entity_id(config["id"], "archive_gap", envelope["site_id"])
                        previous = self.store.get("archive_gap", gap_id) or {}
                        self.store.put("archive_gap", gap_id, {
                            "id": gap_id, "site_id": envelope["site_id"], "integration_id": config["id"],
                            "first_seen": previous.get("first_seen", state["last_attempt"]),
                            "last_seen": state["last_attempt"], "reason": str(exc),
                            "active": True,
                            "skipped_receipts": previous.get("skipped_receipts", 0) + 1,
                        })
                        return False
                try:
                    adapter = self.integration_adapter(config["id"])
                    plugin = self.registry.require(config["vendor"])
                    discovery = self.store.get("discovery", config["id"])
                    if (
                        not discovery
                        or not getattr(adapter, "inventory_ready", True)
                        or (utcnow() - datetime.fromisoformat(discovery["last_success"])).total_seconds()
                        > 900
                    ):
                        await self.discover(config, adapter)
                    # Capture models, provenance and revisions from one database
                    # state; a newer snapshot must never authorize an older body.
                    # Release the lock before any transport await.
                    with self.store.transaction():
                        devices = [
                            Device.model_validate(d)
                            for d in self.store.list("device")
                            if d["integration_id"] == config["id"] and not d["metadata"].get("discovery_missing")
                            and (self.store.get("binding", entity_id(config["id"], "binding", d["vendor_id"])) or {}).get(
                                "telemetry_enabled", False
                            )
                        ]
                        for device in devices:
                            site = self.store.get("site", device.site_id)
                            if (
                                device.identity.vendor != config["vendor"]
                                or not site
                                or site.get("id") != device.site_id
                                or site.get("vendor") != config["vendor"]
                                or site.get("source") != "VENDOR_CLOUD"
                            ):
                                raise SafetyError("poll_site_vendor_identity_mismatch")
                            binding_id = entity_id(config["id"], "binding", device.vendor_id)
                            binding = self.store.get("binding", binding_id)
                            expected = {
                                "id": binding_id,
                                "device_id": device.id,
                                "site_id": device.site_id,
                                "integration_id": config["id"],
                                "vendor_device_sn": device.vendor_id,
                                "source": "VENDOR_CLOUD",
                            }
                            if any(binding.get(key) != value for key, value in expected.items()):
                                raise SafetyError("poll_binding_identity_mismatch")
                        # Account policy and the adapter both bound each request.
                        # Devices above that limit are read in successive batches.
                        rotation = self.store.get("poll_cursor", config["id"]) or {}
                        cursor = rotation.get("offset", 0) % max(1, len(devices))
                        batch = min(
                            getattr(adapter, "per_poll", 50),
                            (self.store.get("collection_policy", config["id"]) or {}).get(
                                "max_devices_per_poll", 50
                            ),
                        )
                        queue = devices[cursor:] + devices[:cursor]
                        selected = queue[:batch]
                        advanced = len(selected)
                        priority_deferred = False
                        preferred = next((d for d in devices if d.id == preferred_device_id), None)
                        if preferred and preferred not in selected:
                            # Priority reads use the same limited slots. Advance
                            # only past the rotating devices actually requested,
                            # otherwise a repeated preference permanently skips
                            # the displaced last member of each batch.
                            if batch > 1:
                                selected = [preferred, *selected[:batch - 1]]
                                advanced = batch - 1
                            elif not rotation.get("priority_deferred", False):
                                # With one slot, alternate a priority request
                                # with its displaced rotating device. Repeated
                                # clicks cannot starve the rest of the fleet.
                                selected, advanced = [preferred], 0
                                priority_deferred = True
                        wanted = {d.vendor_id: d for d in selected}
                        selected_ids = {d.id for d in selected}
                        selected_sites = {d.site_id for d in selected}
                        # Station reads cover the whole bound site even when the
                        # equipment request rotates through a smaller batch.
                        power_scope = (devices if plugin.registration.get("station_power_reads_per_poll")
                                       and callable(getattr(adapter, "station_power_report", None)) else selected)
                        device_snapshot = {d.id: self.store.get("device", d.id) for d in power_scope}
                        site_snapshot = {site_id: self.store.get("site", site_id)
                                         for site_id in {d.site_id for d in power_scope}}
                        binding_snapshot = {
                            entity_id(config["id"], "binding", d.vendor_id): self.store.get(
                                "binding", entity_id(config["id"], "binding", d.vendor_id)
                            ) for d in power_scope
                        }
                        revisions = self.store.object_revisions({
                            "integration": [config["id"]], "device": device_snapshot,
                            "binding": binding_snapshot, "site": site_snapshot,
                            "collection_policy": [config["id"]],
                        })

                    def check_poll():
                        if (
                            self.store.object_revisions(revisions) != revisions
                            or self.store.get("integration", config["id"]) != config
                            or self.adapters.get(config["id"]) is not adapter
                            or any(self.store.get("device", k) != v for k, v in device_snapshot.items())
                            or any(self.store.get("binding", k) != v for k, v in binding_snapshot.items())
                            or any(self.store.get("site", k) != v for k, v in site_snapshot.items())
                        ):
                            raise SafetyError("poll_context_changed")

                    read_stage = "LATEST"
                    rows = await guarded_read(check_poll, adapter.latest, list(wanted)) if wanted else []
                    batch_received_at = utcnow()
                    batch_receipt_id = uuid.uuid4().hex
                    power_reads, power_snapshots, power_blocked = await self.collect_station_power(
                        adapter, plugin.registration, config, site_snapshot, power_scope, preferred_site_id, check_poll,
                    )
                    if power_blocked:
                        state["station_report_error"] = "vendor_station_report_unavailable"
                    station_reports = {}
                    report_reader = getattr(adapter, "station_report", None)
                    if report_reader and not power_blocked:
                        # Order attempts independently of the expiring report cache.
                        # Failed stations make progress through the same rotation.
                        integration_key = (config["id"], config.get("credential_revision"))
                        attempts = self.station_report_attempts
                        candidates = sorted(((key, site_snapshot[key]) for key in selected_sites), key=lambda pair: (
                            pair[0] != preferred_site_id, attempts.get((*integration_key, pair[0]), 0),
                            pair[0],
                        ))
                        remaining = 1 if preferred_site_id else plugin.registration.get("station_reports_per_poll", 1)
                        report_interval = self.collection_cadence(config)
                        for site_id, site in candidates:
                            if not remaining:
                                break
                            previous = self.store.get("station_report", site_id) or {}
                            received = previous.get("received_at")
                            if (received and previous.get("contract_version") == 1
                                    and previous.get("credential_revision") == config.get("credential_revision")
                                    and 0 <= (utcnow() - datetime.fromisoformat(received)).total_seconds() < report_interval):
                                continue
                            remaining -= 1
                            key = (*integration_key, site_id)
                            self.record_station_attempt(attempts, key)
                            try:
                                options = ({"current": power_reads[site_id]}
                                           if plugin.registration.get("station_report_reuses_power")
                                           and site_id in power_reads else {})
                                report = await guarded_read(check_poll, report_reader, str(site["vendor_id"]), **options)
                                if not isinstance(report, StationReport) or report.station_id != str(site["vendor_id"]):
                                    raise SafetyError("station_report_identity_mismatch")
                                station_reports[site_id] = self.station_snapshot(site_id, config, report)
                                if report.monitoring_read_deferred:
                                    state["station_report_error"] = "vendor_station_report_unavailable"
                                    break
                            except (VendorError, ValidationError) as error:
                                # Device reads already succeeded. Expose partial
                                # failure separately, never label old totals fresh.
                                state["station_report_error"] = "vendor_station_report_unavailable"
                                if str(error) in STATION_RATE_LIMITS:
                                    break
                    check_poll()
                    with self.store.transaction():
                        # Revalidate after acquiring the write lock as another SQLite
                        # connection can commit between the preflight check and BEGIN.
                        check_poll()
                        for site_id, snapshot in power_snapshots.items():
                            self.store.put("station_power", site_id, snapshot)
                        for site_id, report in station_reports.items():
                            prior = self.store.get("station_report", site_id) or {}
                            def point_hash(point):
                                return hashlib.sha256(json.dumps(point, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

                            prior_points = prior.get("curve_checkpoint")
                            if prior_points is None:
                                prior_points = {p["timestamp"]: point_hash(p)
                                                for p in prior.get("report", {}).get("power_curve", [])}
                            if (prior.get("integration_id") != config["id"] or
                                    prior.get("credential_revision") != config.get("credential_revision")):
                                prior_points = {}
                            changed_points, changed_hashes = [], {}
                            for point in report["report"].get("power_curve", []):
                                stamp, fingerprint = point["timestamp"], point_hash(point)
                                if prior_points.get(stamp) != fingerprint:
                                    changed_points.append(point)
                                    changed_hashes[stamp] = fingerprint
                            # A temporary missing curve must not erase the archive
                            # cursor. Keep only bounded hashes, never an unbounded
                            # second history or a stale curve exposed as current.
                            checkpoints = {**prior_points, **changed_hashes}
                            report["curve_checkpoint"] = {
                                key: checkpoints[key] for key in sorted(checkpoints)[-1500:]}
                            # Archive only new/corrected minutes, not an entire growing
                            # day on every refresh. Immutable deltas retain corrections.
                            if changed_points:
                                curve_archived = archive_monitoring(
                                    site_id=site_id, device_id=None, integration_id=config["id"],
                                    binding_id=config["id"], source="VENDOR_CLOUD", kind="station_power_curve",
                                    received_at=report["received_at"], payload={
                                        "station_id": report["report"]["station_id"],
                                        "source_timezone": report["report"].get("source_timezone"),
                                        "points": changed_points, "quality": "VENDOR_REPORTED"},
                                    receipt_id=batch_receipt_id + ":curve:" + site_id,
                                )
                                if not curve_archived:
                                    # Do not advance the durable-history cursor for
                                    # minutes that were never archived. A later
                                    # successful read can recover the current day.
                                    report["curve_checkpoint"] = prior_points
                            archive_monitoring(
                                site_id=site_id, device_id=None, integration_id=config["id"],
                                binding_id=config["id"], source="VENDOR_CLOUD", kind="station_report",
                                received_at=report["received_at"], payload={
                                    k: v for k, v in report["report"].items() if k != "power_curve"},
                                receipt_id=batch_receipt_id + ":station:" + site_id,
                            )
                            self.store.put("station_report", site_id, report)
                        seen = set()
                        values_received = set()
                        inverter_fields = set()
                        for raw in rows:
                            observed = plugin.measurement(raw)
                            device = wanted.get(observed.serial)
                            if device is None:
                                raise SafetyError("latest_response_device_mismatch")
                            if device.id in seen:
                                raise SafetyError("latest_response_duplicate_device")
                            if observed.reported is not None and observed.reported.serial != device.vendor_id:
                                raise SafetyError("reported_device_identity_mismatch")
                            seen.add(device.id)
                            timestamp = observed.timestamp
                            device.last_seen = timestamp
                            device.online = observed.online
                            points = observed.points
                            binding_id = entity_id(config["id"], "binding", device.vendor_id)
                            samples = normalize_points(
                                device.id,
                                binding_id,
                                points,
                                timestamp,
                                namespace=plugin.namespace,
                                evidence_ids=list(plugin.evidence_ids),
                                point_timestamps=observed.point_timestamps,
                            )
                            samples = apply_profile(accepted_profile(plugin.telemetry_profiles, device), samples)
                            samples = [s.model_copy(update={"received_at": batch_received_at}) for s in samples]
                            if any(sample.value is not None for sample in samples):
                                values_received.add(device.id)
                            archive_monitoring(
                                site_id=device.site_id, device_id=device.id, integration_id=config["id"],
                                binding_id=binding_id, source="VENDOR_CLOUD", received_at=batch_received_at,
                                samples=samples, payload=redact(raw),
                                receipt_id=batch_receipt_id + ":device:" + device.id,
                            )
                            if samples and device.type == "INVERTER" and observed.reported:
                                if observed.reported.received_pv_input_w is not None or observed.reported.pv_dc_kw is not None:
                                    inverter_fields.add("pv_w")
                                if observed.reported.received_ports:
                                    inverter_fields.update(observed.reported.received_ports.model_dump(exclude_none=True))
                            self.store.add_samples(samples, archive=False)
                            self.store.put(
                                "latest",
                                device.id,
                                {
                                    "device_id": device.id,
                                    "site_id": device.site_id,
                                    "binding_id": binding_id,
                                    "received_at": batch_received_at.isoformat(),
                                    "source": "VENDOR_CLOUD",
                                    "collection_context": self._collection_context(device),
                                    "collection_has_values": device.id in values_received,
                                    "reported": observed.reported.model_dump(mode="json") if observed.reported else None,
                                    "samples": [s.model_dump(mode="json") for s in samples],
                                    "native": redact(raw),
                                },
                            )
                            self.store.put("device", device.id, device.model_dump(mode="json"))
                        for device in selected:
                            if device.id not in seen:
                                device.online = None
                                self.store.put("device", device.id, device.model_dump(mode="json"))
                        self.store.put(
                            "poll_cursor", config["id"], {
                                "offset": (cursor + advanced) % max(1, len(devices)),
                                "priority_deferred": priority_deferred,
                            }
                        )
                    batch_devices = {}
                    for device in selected:
                        kind = device.type if device.type in {
                            "INVERTER", "COLLECTOR", "DATA_LOGGER", "SMART_METER", "BATTERY_BANK", "BAT_SYS",
                        } else "OTHER"
                        counts = batch_devices.setdefault(kind, {"requested": 0, "received": 0, "with_values": 0})
                        counts["requested"] += 1
                        counts["received"] += device.id in seen
                        counts["with_values"] += device.id in values_received
                    state.update(
                        state="PILOT_CAPACITY_EXCEEDED" if len(devices) > batch else "CONNECTED",
                        last_success=utcnow().isoformat(),
                        devices=len(devices),
                        batch_limit=batch,
                        requested=len(wanted),
                        received=len(seen),
                        batch_devices=batch_devices,
                        inverter_fields=sorted(inverter_fields),
                        station_day_fields=sorted({key for snapshot in station_reports.values()
                            for key, value in (snapshot["report"]["periods"].get("today") or {}).items()
                            if key.endswith("_kwh") and value is not None}),
                    )
                    if callable(getattr(adapter, "station_power_report", None)):
                        state["station_power_received"] = len(power_snapshots)
                    if preferred_device_id is not None:
                        if preferred is None:
                            target_read = "NOT_COLLECTED"
                        elif preferred_device_id not in selected_ids:
                            target_read = "DEFERRED"
                        elif preferred_device_id not in seen:
                            target_read = "NO_RESPONSE"
                        else:
                            target_read = "WITH_VALUES" if preferred_device_id in values_received else "NO_VALUES"
                    if state.get('archive_state') != 'BACKPRESSURE' and not state.get('station_report_error'):
                        for gap in self.store.list('archive_gap'):
                            if gap.get('integration_id') == config['id'] and gap.get('active', True):
                                self.store.put('archive_gap', gap['id'], {
                                    **gap, 'active': False, 'resumed_at': state['last_success'],
                                })
                except ArchiveBackpressure as exc:
                    state.update(state="ERROR", error=str(exc), archive_state="BACKPRESSURE",
                                 archive_rejected_batches=state.get("archive_rejected_batches", 0) + 1)
                except VendorRequestError as exc:
                    # Retain the bounded diagnostic, never URLs, credentials or response bodies.
                    state.update(state="ERROR", error=str(exc), read_stage=read_stage,
                                 vendor_diagnostic=exc.diagnostic.model_dump(mode="json"))
                except SafetyError as exc:
                    state.update(state="ERROR", error=str(exc))
                except Exception:
                    state.update(state="ERROR", error="invalid_vendor_response_or_internal_error")
                self.store.put("integration_state", config["id"], state)
                results.append({**state, "target_read": target_read} if target_read else state)
            return results

    @staticmethod
    def record_station_attempt(attempts, key):
        attempts.pop(key, None)
        attempts[key] = time.monotonic()
        if len(attempts) > 4096:
            attempts.pop(next(iter(attempts)))

    @staticmethod
    def station_snapshot(site_id, config, report):
        return {
            "site_id": site_id, "integration_id": config["id"], "contract_version": 1,
            "credential_revision": config.get("credential_revision"), "vendor": config["vendor"],
            "source": "VENDOR_CLOUD", "received_at": utcnow().isoformat(),
            "report": report.model_dump(mode="json"),
        }

    async def collect_station_power(self, adapter, registration, config, sites, devices, preferred, check_poll):
        reader = getattr(adapter, "station_power_report", None)
        limit = registration.get("station_power_reads_per_poll", 0)
        if not callable(reader) or not limit:
            return {}, {}, False
        attempts = self.station_power_attempts
        key = (config["id"], config.get("credential_revision"))
        candidates = sorted(sites, key=lambda site_id: (
            site_id != preferred, attempts.get((*key, site_id), 0), site_id,
        ))
        inverters = {}
        for device in devices:
            if device.type == "INVERTER":
                inverters.setdefault(device.site_id, set()).add(device.vendor_id)
        readings, snapshots = {}, {}
        for site_id in candidates[:limit]:
            self.record_station_attempt(attempts, (*key, site_id))
            station_id = str(sites[site_id]["vendor_id"])
            try:
                if registration.get("station_power_requires_inverters"):
                    required = adapter.station_read_inverters("station_power_report", station_id)
                    if not required or required != inverters.get(site_id):
                        continue
                report = await guarded_read(check_poll, reader, station_id)
                if not isinstance(report, StationReport) or report.station_id != station_id:
                    raise SafetyError("station_power_identity_mismatch")
            except (VendorError, ValidationError) as error:
                if str(error) in STATION_RATE_LIMITS:
                    return readings, snapshots, True
                continue
            readings[site_id] = report
            measured = monitoring_instant(report.source_clock, report.source_timezone)
            if not report.power or measured is None or measured > utcnow() + timedelta(seconds=5):
                continue
            previous = self.store.get("station_power", site_id) or {}
            old = previous.get("report") or {}
            old_clock = monitoring_instant(old.get("source_clock"), old.get("source_timezone"))
            same_context = (previous.get("integration_id") == config["id"]
                            and previous.get("credential_revision") == config.get("credential_revision")
                            and old.get("station_id") == station_id)
            if same_context and old_clock is not None and measured < old_clock:
                continue
            snapshots[site_id] = self.station_snapshot(site_id, config, report)
        return readings, snapshots, False

    def reported_station(self, site_id, devices=None):
        """Monitoring only, scoped to the active discovered account and binding."""
        return self._station_snapshot_view("station_report", site_id, devices)

    def reported_station_power(self, site_id, devices=None):
        report = self._station_snapshot_view("station_power", site_id, devices)
        if report:
            return {key: report[key] for key in (
                "power", "source_clock", "source_timezone", "source_timestamp", "source_clock_state",
                "received_at", "receipt_valid_until", "receipt_expired", "measurement_fresh",
                "measurement_valid_until", "display_valid_until", "vendor", "quality",
                "control_eligible", "evidence_ids", "flow_links", "power_origin",
            )}
        return None

    def _station_snapshot_view(self, kind, site_id, devices):
        row = self.store.get(kind, site_id)
        site = self.store.get("site", site_id) or {}
        if not row or row.get("site_id") != site_id or row.get("source") != "VENDOR_CLOUD":
            return None
        config = self.store.get("integration", row.get("integration_id")) or {}
        if not (config.get("enabled") and config.get("vendor") == site.get("vendor") == row.get("vendor")
                and site.get("source") == "VENDOR_CLOUD" and site.get("integration_id") == config.get("id")
                and config.get("credential_revision") == row.get("credential_revision")):
            return None
        devices = self.devices() if devices is None else devices
        bound = any(
            d.site_id == site_id and d.integration_id == config["id"] and not d.metadata.get("discovery_missing")
            and (b := self.store.get("binding", entity_id(config["id"], "binding", d.vendor_id)))
            and b.get("site_id") == site_id and b.get("device_id") == d.id
            and b.get("integration_id") == config["id"] and b.get("telemetry_enabled")
            for d in devices
        )
        if not bound:
            return None
        try:
            report = StationReport.model_validate(row.get("report"))
            received = datetime.fromisoformat(row["received_at"])
            if report.station_id != str(site.get("vendor_id")) or received.tzinfo is None:
                return None
        except (ValidationError, ValueError, KeyError, TypeError):
            return None
        return self.station_report_view(report, row["received_at"], config)

    def station_report_view(self, report, received_at, config):
        """Project a station report that has passed account and station scope checks."""
        cadence = self.collection_cadence(config)
        receipt = self.receipt_window(received_at, cadence)
        received = datetime.fromisoformat(received_at)
        # Station monitoring only. Never creates GOOD samples or control authority.
        clock = monitoring_clock_status(report.source_clock, report.source_timezone,
                                        received, utcnow(), cadence, receipt['receipt_expired'])
        data = report.model_dump(mode="json")
        if config["vendor"] == "SVE":
            from .adapters.sve import SVE_STATION_DIRECTORY_EVIDENCE
            if SVE_STATION_DIRECTORY_EVIDENCE not in report.evidence_ids:
                data["pv_capacity_kw"] = None
        return {**data, "received_at": received_at,
                "vendor": config["vendor"], "quality": "VENDOR_REPORTED", "control_eligible": False,
                "persistent_history": self.store.history_enabled,
                "collection_interval_seconds": cadence,
                "display_valid_until": (received + timedelta(seconds=CACHE_TTL)).isoformat(),
                **receipt, **clock}

    @staticmethod
    def receipt_window(received_at, cadence):
        """Read-only cache validity, never measurement freshness or command authority."""
        try:
            received = datetime.fromisoformat(received_at)
            if received.tzinfo is None:
                raise ValueError("receipt_timezone_missing")
            deadline = received + timedelta(seconds=max(300, cadence * 2 + 120))
            now = utcnow()
            return {"receipt_valid_until": deadline.isoformat(),
                    "receipt_expired": (now - received).total_seconds() < -5 or now >= deadline}
        except (ValueError, TypeError, OverflowError):
            return {"receipt_valid_until": None, "receipt_expired": True}

    def collection_cadence(self, config):
        """Configured minimum between account reads, not a vendor real-time SLA."""
        plugin = self.registry.find(config.get("vendor"))
        minimum = minimum_collection_interval(config, plugin.registration if plugin else {})
        policy = self.store.get("collection_policy", config.get("id")) or {}
        return max(minimum, policy.get("interval_seconds", minimum))

    def _collection_context(self, device):
        context = self._information_context(device)
        site = self.store.get("site", device.site_id)
        if (context is None or not site or site.get("vendor") != device.identity.vendor
                or site.get("source") != "VENDOR_CLOUD" or site.get("id") != device.site_id):
            return None
        # Inventory discovery rewrites station presentation metadata. Fence
        # receipts on the station identity plus the account and binding revisions.
        return {**context, "station": site.get("vendor_id"),
                "revisions": {key: context["revisions"][key] for key in ("integration", "binding")}}

    def inventory_observation(self, device):
        """Present the collector catalogue clock separately from live telemetry."""
        saved = device.metadata.get("inventory_observation")
        if not saved or self._collection_context(device) is None:
            return None
        config = self.store.get("integration", device.integration_id)
        site = self.store.get("site", device.site_id)
        if (not config or not site or saved.get("credential_revision") != config.get("credential_revision")
                or saved.get("received_at") != site.get("discovered_at")
                or self.store.get("device", device.id) != device.model_dump(mode="json")):
            return None
        try:
            received = datetime.fromisoformat(saved["received_at"])
            observed = datetime.fromisoformat(saved["source_timestamp"])
            if observed > received + timedelta(seconds=5) or received > utcnow():
                return None
        except (KeyError, TypeError, ValueError, OverflowError):
            return None
        result = {"source": "VENDOR_INVENTORY", "source_timestamp": saved["source_timestamp"],
                  "received_at": saved["received_at"]}
        product = device.metadata.get("product_id")
        if identity_text(product):
            result["product_code"] = product
        return result

    def collection_receipt(self, device):
        """Return bounded receipt metadata for the exact current cloud binding."""
        return self._collection_receipt(device, self._collection_context(device))

    def _collection_receipt(self, device, context):
        row = self.store.get("latest", device.id)
        if (not context or not row or row.get("collection_context") != context
                or row.get("device_id") != device.id or row.get("site_id") != device.site_id
                or row.get("source") != "VENDOR_CLOUD"
                or row.get("binding_id") != entity_id(device.integration_id, "binding", device.vendor_id)
                or type(row.get("collection_has_values")) is not bool):
            return None
        config = self.store.get("integration", device.integration_id) or {}
        window = self.receipt_window(row.get("received_at"), self.collection_cadence(config))
        if window["receipt_expired"]:
            return None
        return {"received_at": row["received_at"], "has_values": row["collection_has_values"], **window}

    def collection_coverage(self, integration_id, devices=None):
        """Summarize current device receipts across batches, within the caller's scope."""
        result = {"eligible": 0, "received": 0, "with_values": 0}
        for device in self.devices() if devices is None else devices:
            if device.integration_id != integration_id:
                continue
            context = self._collection_context(device)
            if context is None:
                continue
            result["eligible"] += 1
            if (receipt := self._collection_receipt(device, context)) is not None:
                result["received"] += 1
                result["with_values"] += int(receipt["has_values"])
        return result

    def latest(self, device: Device) -> dict:
        current = self.store.get("device", device.id)
        if current is None or Device.model_validate(current) != device:
            # A caller's authorized snapshot must not read through an old binding.
            # Do not silently substitute the newly assigned device/site here.
            return {"device_id": device.id, "samples": [], "state": "NO_DATA"}
        row = self.store.get("latest", device.id)
        binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
        binding = self.store.get("binding", binding_id) or {}
        config = self.store.get("integration", device.integration_id) or {}
        site = self.store.get("site", device.site_id) or {}
        expected_binding = {
            "id": binding_id, "device_id": device.id, "site_id": device.site_id,
            "integration_id": device.integration_id, "vendor_device_sn": device.vendor_id,
            "source": "VENDOR_CLOUD",
        }
        if not (
            isinstance(row, dict)
            and row.get("device_id") == device.id
            and row.get("site_id") == device.site_id
            and row.get("binding_id") == binding_id
            and row.get("source") == "VENDOR_CLOUD"
            and config.get("enabled")
            and config.get("vendor") == device.identity.vendor
            and site.get("id") == device.site_id
            and site.get("vendor") == device.identity.vendor
            and site.get("source") == "VENDOR_CLOUD"
            and binding.get("telemetry_enabled")
            and all(binding.get(key) == value for key, value in expected_binding.items())
            and isinstance(row.get("samples"), list)
        ):
            # Legacy snapshots lack provenance: do not relabel them using today's binding.
            # Drop native payload too; valid agent observations can still be added below.
            row = None
        if row is not None:
            samples = []
            for raw in row["samples"]:
                if not (
                    isinstance(raw, dict) and raw.get("device_id") == device.id
                    and raw.get("binding_id") == binding_id and raw.get("source") == Source.CLOUD
                ):
                    continue
                try:
                    sample = Sample.model_validate(raw)
                except ValidationError:
                    continue
                samples.append(sample.model_dump(mode="json"))
            # Invalid-only observations cannot advertise HAS_DATA or expose native payload.
            row = (row | {"samples": samples}) if samples else None
            if row is not None:
                row.pop("collection_context", None)
                row.pop("collection_has_values", None)
        row = row or {
            "device_id": device.id,
            "samples": [],
            "state": "NO_DATA",
        }
        if row.get('reported') is not None:
            try:
                reported = DeviceReport.model_validate(row['reported'])
                if reported.serial != device.vendor_id:
                    raise ValueError('reported_device_identity_mismatch')
                row['reported'] = reported.model_dump(mode='json')
            except (ValidationError, ValueError):
                row = {**row, 'reported': None}
        for source in self.store.list("agent_latest"):
            if (
                isinstance(source, dict)
                and source.get("device_id") == device.id
                and isinstance(source.get("agent_id"), str)
                and isinstance(source.get("samples"), list)
            ):
                agent = self.store.get("agent", source["agent_id"])
                if agent and agent.get("local_collector"):
                    config = self.store.get("local_device", device.id)
                    if (not config or not config.get("enabled", True) or config["site_id"] != device.site_id
                            or source.get("local_revision") != config.get("revision")):
                        continue
                elif source["agent_id"] == "local-daemon" and agent and not agent.get("token_hash"):
                    # Legacy in-process snapshots had no site/endpoint revision.
                    continue
                if (
                    agent
                    and agent["enabled"]
                    and agent["site_id"] == device.site_id
                    and device.id in agent.get("device_ids", [])
                    and source.get("site_id") == device.site_id
                ):
                    samples = []
                    for raw in source["samples"]:
                        if not (
                            isinstance(raw, dict)
                            and raw.get("device_id") == device.id
                            and raw.get("binding_id") == source["agent_id"]
                            and raw.get("source") == Source.AGENT
                        ):
                            continue
                        try:
                            sample = Sample.model_validate(raw)
                        except ValidationError:
                            # Persisted observations are untrusted. Do not promote,
                            # repair, log or expose a malformed sample.
                            continue
                        samples.append(sample.model_dump(mode="json"))
                    row["samples"].extend(samples)
                    if samples:
                        row["state"] = "HAS_DATA"
        row["samples"] = [
            refresh_quality(Sample.model_validate(s), 300).model_dump(mode="json") for s in row["samples"]
        ]
        if row.get("received_at") or row.get("reported"):
            cadence = self.collection_cadence(config)
            row["collection_interval_seconds"] = cadence
            row.update(self.receipt_window(row.get("received_at"), cadence))
        if "native" in row:
            # Legacy snapshots predate current masking; protect reads without
            # rewriting stored observations or touching canonical sample values.
            row["native"] = redact(row["native"])
        return row

    def collect_alarms(self, device: Device, rows: list[dict]):
        from .incident_models import AlarmObservation

        plugin = self.registry.require(device.identity.vendor)
        if plugin.decode_alarm is None:
            return {"state": "NATIVE_ONLY", "correlated": 0}
        # Validate the whole response before changing the incident store. An empty
        # response is never evidence that previously active alarms recovered.
        observations = [AlarmObservation.model_validate(plugin.decode_alarm(row)) for row in rows]
        if any(
            o.namespace != plugin.namespace or not set(o.evidence_ids) <= set(plugin.evidence_ids)
            for o in observations
        ):
            raise SafetyError("alarm_mapping_provenance_invalid")
        binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
        with self.store.transaction():
            results = [
                self.incidents.apply_alarm(device, binding_id, o)
                for o in sorted(observations, key=lambda o: o.source_timestamp)
            ]
        return {"state": "CORRELATED", "correlated": len(results), "results": results}
