"""Vendor-neutral integration extension contracts. Registration happens at composition time."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Callable, Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .capability_profiles import ControlBinding, ControlDefinition, ProfileRegistry
from .device_charts import DeviceChart, DeviceChartCatalog, DeviceOperationReport
from .domain import Device, SafetyError, VendorCall
from .energy_allocation import EnergyAllocation
from .energy_distribution import EnergyDistribution
from .equipment_relationships import RelationshipObservation


@dataclass(frozen=True)
class PlantObservation:
    external_id: str | int
    name: str
    timezone: str | None = None
    address: str | None = None
    coordinates: tuple[float, float] | None = None
    connection_state: Literal["ONLINE", "OFFLINE", "PARTIAL_OFFLINE", "INCOMPLETE"] | None = None
    pv_capacity_kwp: float | None = None


@dataclass(frozen=True)
class DeviceObservation:
    serial: str
    type: str
    model: str | None
    online: bool | None
    timestamp: datetime | None
    product_id: str | int | None = None
    relationship: RelationshipObservation | None = None
    reported_name: str | None = None
    configuration_on_parent: bool = False
    inventory_clock_reported: bool = False


@dataclass(frozen=True)
class MeasurementObservation:
    serial: str
    online: bool | None
    timestamp: datetime | None
    points: list[dict]
    reported: DeviceReport | None = None
    point_timestamps: dict[str, datetime | None] | None = None


class DeviceEnergyReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    generation_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    active_production_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    consumption_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    import_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    export_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    charge_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    discharge_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)


class InverterPortReadings(BaseModel):
    """Independent display readings at the inverter, never a whole-site balance."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    load_w: float | None = Field(default=None, ge=0)
    backup_w: float | None = Field(default=None, ge=0)
    grid_magnitude_w: float | None = Field(default=None, ge=0)
    battery1_soc: float | None = Field(default=None, ge=0, le=100)
    battery2_soc: float | None = Field(default=None, ge=0, le=100)
    battery1_charge_w: float | None = Field(default=None, ge=0)
    battery1_discharge_w: float | None = Field(default=None, ge=0)


class BatteryElectricalReadings(BaseModel):
    """Vendor points reported at an inverter, without a plant battery boundary."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    voltage_v: float | None = Field(default=None, ge=0)
    reported_power_w: float | None = None
    bms_soc_pct: float | None = Field(default=None, ge=0, le=100)
    bms_soh_pct: float | None = Field(default=None, ge=0, le=100)
    temperature_c: float | None = None


class ElectricalPhaseReadings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    voltage_v: float | None = Field(default=None, ge=0)
    current_a: float | None = None
    reported_power_w: float | None = None
    reported_reactive_var: float | None = None


class InverterElectricalReadings(BaseModel):
    """Vendor electrical totals with their original sign and equipment scope."""

    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)
    consumption_w: float | None = Field(default=None, ge=0)
    reported_grid_w: float | None = None
    solar_w: float | None = Field(default=None, ge=0)
    grid_frequency_hz: float | None = Field(default=None, ge=0)
    grid_phases: dict[Literal["L1", "L2", "L3"], ElectricalPhaseReadings] = Field(default_factory=dict)
    battery: BatteryElectricalReadings | None = None
    battery2: BatteryElectricalReadings | None = None


class DeviceReport(BaseModel):
    """Per-device monitoring values; never copied from a station aggregate."""

    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str
    ac_kw: float | None = Field(default=None, allow_inf_nan=False)
    meter_ac_kw: float | None = Field(default=None, allow_inf_nan=False)
    pv_dc_kw: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    rated_kw: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    temperature_c: float | None = Field(default=None, allow_inf_nan=False)
    battery_soc_pct: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    battery_power_kw: float | None = Field(default=None, allow_inf_nan=False)
    electrical: InverterElectricalReadings | None = None
    # A receipt-only PV input value has no verified device measurement clock.
    received_ports: InverterPortReadings | None = None
    received_pv_input_w: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    periods: dict[Literal["today", "week", "month", "year", "total"], DeviceEnergyReport] = Field(default_factory=dict)
    counters_available: bool = False
    source_clock: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)


def configuration_read_scopes(adapter, device: Device) -> list[str]:
    scopes = ["identity"] if callable(getattr(adapter, "device_information", None)) else []
    if device.type == "INVERTER" and not device.metadata.get("configuration_on_parent"):
        for scope, method in (
            ("battery", "inspect_configuration"), ("requested", "request_configuration_read"),
            ("inverter", "configuration_catalogue"),
        ):
            if callable(getattr(adapter, method, None)):
                scopes.append(scope)
        groups_for = getattr(adapter, "configuration_groups_for", None)
        groups = groups_for(device) if callable(groups_for) else getattr(adapter, "configuration_read_groups", ())
        scopes.extend(f"cloud-{group}" for group in groups)
        if callable(getattr(adapter, "configuration_by_request", None)):
            scopes.append("requested-device")
    return scopes


class ReadAdapter(Protocol):
    async def stations(self) -> list[dict]: ...
    async def devices(self, station_id: str | int) -> list[dict]: ...
    async def latest(self, serials: list[str]) -> list[dict]: ...
    async def close(self): ...


class ReportedEnergy(BaseModel):
    """Vendor calendar totals, not locally integrated/billing-grade counters."""

    model_config = ConfigDict(extra="forbid", strict=True)
    start_date: str
    end_date: str
    generation_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    consumption_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    import_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    export_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    charge_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    discharge_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    # Vendor-defined self-use; does not establish a PV-to-load allocation.
    self_use_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    self_use_percent: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    contribution_percent: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    distribution: EnergyDistribution | None = None
    allocation: EnergyAllocation | None = None
    aggregation: Literal["complete_daily_buckets"] | None = None

    @model_validator(mode="after")
    def valid_calendar_range(self):
        if (date.fromisoformat(self.start_date).isoformat() != self.start_date
                or date.fromisoformat(self.end_date).isoformat() != self.end_date
                or self.start_date > self.end_date):
            raise ValueError("invalid_reported_energy_range")
        return self


class ReportedPowerPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timestamp: str = Field(max_length=64)
    values: dict[Literal["pv_w", "load_w", "battery_w", "grid_w", "battery_soc",
                         "load_a_w", "load_b_w", "load_c_w", "grid_a_w", "grid_b_w", "grid_c_w"], float | None]

    @field_validator("timestamp")
    @classmethod
    def aware_timestamp(cls, value):
        if datetime.fromisoformat(value).tzinfo is None:
            raise ValueError("source_timezone_required")
        return value

    @field_validator("values")
    @classmethod
    def valid_values(cls, values):
        if any(v is not None and (not math.isfinite(v) or (k in (
                "pv_w", "load_w", "battery_soc", "load_a_w", "load_b_w", "load_c_w") and v < 0)
                                  or (k == "battery_soc" and v > 100)) for k, v in values.items()):
            raise ValueError("invalid_reported_curve")
        return values


class InverterWiringStatus(BaseModel):
    """Vendor I–V catalogue status for one discovered inverter."""

    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    serial: str = Field(min_length=1, max_length=200)
    state: Literal["NOT_CONFIGURED", "NOT_LISTED", "UNRECOGNIZED"]


class InverterWiringStatusReader(Protocol):
    async def inverter_wiring_status(self, serial: str) -> InverterWiringStatus: ...


class SavedVendorReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: str = Field(min_length=1, max_length=200)
    created_text: str = Field(min_length=19, max_length=19)
    state: Literal["RECORDED", "READY", "UNKNOWN"]
    download_url: str | None = Field(default=None, max_length=2048)

    @field_validator("created_text")
    @classmethod
    def vendor_calendar_time(cls, value):
        datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
        return value


class SavedVendorReportPage(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    station_id: str = Field(min_length=1, max_length=200)
    page: int = Field(ge=1, le=50)
    has_more: bool
    reports: list[SavedVendorReport] = Field(max_length=15)


class SavedVendorReportQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    page: int = Field(default=1, ge=1, le=50)


class SavedVendorReportReader(Protocol):
    async def station_saved_reports(self, serial: str, page: int) -> SavedVendorReportPage: ...


class DirectoryReceipt(BaseModel):
    """A state reported by the vendor's plant directory with its own receipt window."""

    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    received_at: str = Field(max_length=64)
    receipt_valid_until: str = Field(max_length=64)

    @model_validator(mode="after")
    def valid_receipt_window(self):
        received = datetime.fromisoformat(self.received_at)
        deadline = datetime.fromisoformat(self.receipt_valid_until)
        if received.utcoffset() is None or deadline.utcoffset() is None or deadline <= received:
            raise ValueError("invalid_station_status_receipt_window")
        return self


class StationOperatingStatus(DirectoryReceipt):
    state: Literal["WORKING", "WAITING", "OFFLINE", "BUILDING"]


class StationLifetimeGeneration(DirectoryReceipt):
    generation_kwh: float = Field(ge=0, allow_inf_nan=False)


class DirectoryInverterCounts(DirectoryReceipt):
    counts: dict[Literal["normal", "abnormal", "standby", "offline"], int] = Field(min_length=1)

    @field_validator("counts")
    @classmethod
    def valid_counts(cls, counts):
        if any(not 0 <= value <= 10000 for value in counts.values()):
            raise ValueError("invalid_inverter_count")
        return counts


FlowPort = Literal["solar", "grid", "battery", "load", "backup", "generator"]


class ReportedFlowLink(BaseModel):
    """A vendor-reported direction without an allocated power value."""

    model_config = ConfigDict(extra="forbid", strict=True)
    source: FlowPort
    target: FlowPort

    @model_validator(mode="after")
    def distinct_ports(self):
        if self.source == self.target:
            raise ValueError("flow_link_must_connect_distinct_ports")
        return self


class StationReport(BaseModel):
    """Optional shared monitoring contract. Never an input to command gates.

    Source clock stays verbatim: a vendor-local clock without an offset must not
    acquire the server/browser timezone. The controller records receipt separately.
    """

    model_config = ConfigDict(extra="forbid", strict=True)
    station_id: str
    source_clock: str | None = Field(default=None, max_length=64)
    source_timezone: str | None = Field(default=None, max_length=100)
    # Day of the vendor-calendar query, independent of telemetry freshness.
    calendar_day: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    # Metadata belongs to the vendor station, not a commissioned device profile.
    station_address: str | None = Field(default=None, max_length=1000)
    inverter_status_counts: DirectoryInverterCounts | None = None
    operating_status: StationOperatingStatus | None = None
    lifetime_generation: StationLifetimeGeneration | None = None
    installed_kw: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    pv_capacity_kw: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    battery_capacity_kwh: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    power_curve: list[ReportedPowerPoint] = Field(default_factory=list, max_length=1500)
    power_curve_status: Literal["UNAVAILABLE", "EMPTY", "REPORTED"] = "UNAVAILABLE"
    monitoring_read_deferred: bool = False
    phase_curve_status: Literal["UNAVAILABLE", "EMPTY", "REPORTED"] = "UNAVAILABLE"
    power: dict[Literal["pv_w", "load_w", "battery_w", "grid_w", "grid_magnitude_w", "battery_soc"], float] = Field(
        default_factory=dict)
    power_origin: Literal["STATION_LATEST", "INVERTER_TREND"] | None = None
    # None means no graph contract. An empty list is an explicitly empty graph.
    flow_links: list[ReportedFlowLink] | None = Field(default=None, max_length=30)
    periods: dict[Literal["today", "month", "year"], ReportedEnergy] = Field(default_factory=dict)
    daily_energy: list[ReportedEnergy] = Field(default_factory=list, max_length=31)
    # None identifies older stored reports that did not record request status.
    daily_energy_status: Literal["UNAVAILABLE", "EMPTY", "REPORTED"] | None = None
    evidence_ids: list[str] = Field(default_factory=list)
    unavailable_periods: list[Literal["today", "month", "year"]] = Field(default_factory=list)

    @field_validator("calendar_day")
    @classmethod
    def valid_calendar_day(cls, value):
        if value is not None and date.fromisoformat(value).isoformat() != value:
            raise ValueError("invalid_calendar_day")
        return value

    @field_validator("daily_energy")
    @classmethod
    def unique_calendar_days(cls, rows):
        seen = set()
        for row in rows:
            if (date.fromisoformat(row.start_date).isoformat() != row.start_date
                    or row.end_date != row.start_date or row.start_date in seen):
                raise ValueError("invalid_or_duplicate_daily_bucket")
            seen.add(row.start_date)
        return rows

    @field_validator("power")
    @classmethod
    def finite_power(cls, values):
        if any(not math.isfinite(value) for value in values.values()):
            raise ValueError("nonfinite_reported_power")
        if (any(values.get(key, 0) < 0 for key in ("pv_w", "load_w", "grid_magnitude_w", "battery_soc"))
                or values.get("battery_soc", 0) > 100):
            raise ValueError("invalid_reported_power_range")
        return values


class StationReportReader(Protocol):
    """Opt-in; adapters without a supported station aggregate need not implement."""

    async def station_report(self, station_id: str) -> StationReport: ...


class StationPowerReader(Protocol):
    """Optional low-cost station sample with its own measurement and receipt clocks."""

    async def station_power_report(self, station_id: str) -> StationReport: ...


class DeviceChartReader(Protocol):
    """Optional, bounded monitoring charts; never a capability to command devices."""

    async def device_chart_catalog(self, serial: str) -> DeviceChartCatalog: ...
    async def device_chart(self, serial: str, group: str, day: str, period: str = "day") -> DeviceChart: ...


class DeviceOperationReportReader(Protocol):
    """Optional interval reports; adapter validates site, source clock and scoped identities."""

    async def device_operation_report(
        self, serials: tuple[str, ...], day: str | None, interval_minutes: int
    ) -> DeviceOperationReport: ...


Compiler = Callable[[Device, str, dict], tuple[list[VendorCall], dict]]


def no_mapping(device: Device, intent: str, parameters: dict):
    raise SafetyError("intent_mapping_unknown")


@runtime_checkable
class DefinitionPinnedCompiler(Protocol):
    """Optional shared extension for compiled wire maps pinned by acceptance."""
    def definition_digest(self, device: Device, intent: str) -> str: ...
    def __call__(self, device: Device, intent: str, parameters: dict) -> tuple[list[VendorCall], dict]: ...


@dataclass(frozen=True)
class IntegrationPlugin:
    id: str
    version: str
    factory: Callable[..., ReadAdapter]
    plant: Callable[[dict], PlantObservation]
    device: Callable[[dict], DeviceObservation]
    measurement: Callable[[dict], MeasurementObservation]
    namespace: str
    evidence_ids: tuple[str, ...]
    authentication: str
    features: frozenset[str] = frozenset()
    compile_intent: Compiler = no_mapping
    native_groups: tuple[dict, ...] = ()
    documentation: tuple[dict, ...] = ()
    telemetry_profiles: tuple = ()
    control_profiles: tuple = ()
    decode_alarm: Callable[[dict], object] | None = None
    compile_schedule: Callable[[Device, object], object] | None = None
    registration: dict = field(default_factory=dict)
    prepare_credentials: Callable[[dict, dict], dict] | None = None
    # Informational software coverage only. Never used as a write permission or
    # device acceptance: a declared implementation cannot bypass the engine.
    control_implementation: Literal["not_implemented", "partial", "unverified", "implemented"] = "unverified"
    control_definitions: tuple[ControlDefinition, ...] = ()
    control_bindings: tuple[ControlBinding, ...] = ()

    def describe(self):
        return {
            "id": self.id,
            "version": self.version,
            "authentication": self.authentication,
            "features": sorted(self.features),
            "groups": list(self.native_groups),
            "documentation": list(self.documentation),
            "evidence_ids": list(self.evidence_ids),
            "hardware_accepted": False,
            "control_implementation": self.control_implementation,
        }


@dataclass
class IntegrationRegistry:
    _plugins: dict[str, IntegrationPlugin] = field(default_factory=dict)
    profiles: ProfileRegistry = field(default_factory=ProfileRegistry)

    def register(self, plugin: IntegrationPlugin):
        if not plugin.id or plugin.id in self._plugins:
            raise ValueError("duplicate_or_empty_integration_plugin")
        if not plugin.namespace or not plugin.evidence_ids:
            raise ValueError("integration_provenance_required")
        # Stage profile registration so a malformed plugin cannot register half its contracts.
        staged = self.profiles.fork()
        for definition in plugin.control_definitions:
            staged.register_definition(definition, vendor=plugin.id, adapter_version=plugin.version)
        for binding in plugin.control_bindings:
            staged.bind(binding, vendor=plugin.id, adapter_version=plugin.version)
        for profile in plugin.control_profiles:
            staged.register(profile, vendor=plugin.id, adapter_version=plugin.version)
        self.profiles = staged
        self._plugins[plugin.id] = plugin

    def find(self, id: str) -> IntegrationPlugin | None:
        return self._plugins.get(id)

    def require(self, id: str) -> IntegrationPlugin:
        plugin = self.find(id)
        if plugin is None:
            raise SafetyError("adapter_not_implemented")
        return plugin

    def create(self, config: dict, credentials: dict, budgets):
        return self.require(config["vendor"]).factory(config, credentials, budgets=budgets)

    def registration_catalog(self):
        return [
            dict(p.registration, id=p.id, implemented=True) for p in self._plugins.values() if p.registration
        ]

    def credentials(self, id: str, values: dict, options: dict):
        plugin = self.require(id)
        if plugin.prepare_credentials is None:
            raise SafetyError("registration_contract_not_implemented")
        return plugin.prepare_credentials(values, options)

    def compile(self, device: Device, intent: str, parameters: dict):
        compiler = self.require(device.identity.vendor).compile_intent
        if isinstance(compiler, DefinitionPinnedCompiler):
            digest = compiler.definition_digest(device, intent)
            if (not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest)
                    or self.profiles.definition_digest_for(device, intent) != digest):
                raise SafetyError("control_compilation_definition_mismatch")
        return compiler(device, intent, parameters)

    def describe(self, id: str):
        plugin = self.find(id)
        return (
            plugin.describe()
            if plugin
            else {
                "id": id,
                "version": None,
                "authentication": "UNKNOWN",
                "features": [],
                "groups": [],
                "documentation": [],
                "evidence_ids": [],
                "hardware_accepted": False,
            }
        )
