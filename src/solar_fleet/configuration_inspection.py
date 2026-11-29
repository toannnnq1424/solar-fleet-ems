"""Read-only vendor settings observations, deliberately not engine Configuration."""

from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .domain import utcnow


class SettingInterval(BaseModel):
    """Vendor-declared display interval, not commissioned operating limits."""
    model_config = ConfigDict(extra="forbid", strict=True)
    minimum: float = Field(allow_inf_nan=False)
    maximum: float = Field(allow_inf_nan=False)
    minimum_inclusive: bool
    maximum_inclusive: bool

    @model_validator(mode="after")
    def ordered_interval(self):
        if self.minimum > self.maximum or (self.minimum == self.maximum and
                not (self.minimum_inclusive and self.maximum_inclusive)):
            raise ValueError("empty_setting_interval")
        return self


class SettingObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["charge_start", "charge_stop", "charge_end_soc", "charge_power",
                  "charge_soc_upper", "ongrid_soc_lower", "offgrid_soc_lower", "other"]
    value: float | None = Field(default=None, allow_inf_nan=False)
    unit: Literal["%", "W", "kW", "A", "V"] | None = None
    state: Literal["cached", "reported", "unavailable", "action", "ambiguous"] = "unavailable"
    declared_range: list[SettingInterval] | None = Field(default=None, min_length=1, max_length=8)
    # Dependency metadata does not resolve or narrow the vendor display interval.
    range_dependency: Literal["unknown", "none", "other_setting"] = "unknown"

    @model_validator(mode="after")
    def numeric_range_only(self):
        numeric = self.kind in ("charge_end_soc", "charge_power", "charge_soc_upper",
                                "ongrid_soc_lower", "offgrid_soc_lower")
        if self.declared_range is not None and not numeric:
            raise ValueError("non_numeric_setting_range")
        if (self.value is not None) != (self.state in ("cached", "reported")):
            raise ValueError("setting_value_state_mismatch")
        if not numeric and (self.value is not None or self.unit is not None):
            raise ValueError("non_numeric_setting_value")
        if self.state == "action" and self.kind not in ("charge_start", "charge_stop"):
            raise ValueError("non_action_setting_kind")
        return self


class SettingsSection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    # Ordinal within this response, not a physical battery identifier.
    number: int = Field(ge=1, le=8)
    settings: list[SettingObservation] = Field(default_factory=list, max_length=200)
    state: Literal["read", "unavailable"] = "read"
    reason: Literal["selection_missing", "connection_unconfirmed", "request_rejected",
                    "rate_limited", "backoff", "not_attempted"] | None = None

    @model_validator(mode="after")
    def consistent_outcome(self):
        if (self.state == "read") != (self.reason is None):
            raise ValueError("inconsistent_settings_outcome")
        if self.state != "read" and self.settings:
            raise ValueError("unavailable_settings_have_values")
        return self


class ConfigurationInspection(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str
    received_at: datetime = Field(default_factory=utcnow)
    source: Literal["VENDOR_CACHE", "VENDOR_REQUEST"] = "VENDOR_CACHE"
    source_timestamp: None = None
    control_eligible: Literal[False] = False
    scope: Literal["battery_general_settings"] = "battery_general_settings"
    reason: Literal["no_related_batteries", "battery_index_unavailable", "battery_connection_unavailable", "empty_function_catalogue", "partial_read"] | None = None
    skipped_groups: int = Field(default=0, ge=0, le=8)
    sections: list[SettingsSection] = Field(default_factory=list, max_length=8)

    @model_validator(mode="after")
    def unique_sections(self):
        if len({section.number for section in self.sections}) != len(self.sections):
            raise ValueError("duplicate_settings_section")
        forbidden = "reported" if self.source == "VENDOR_CACHE" else "cached"
        if any(setting.state == forbidden for section in self.sections for setting in section.settings):
            raise ValueError("settings_source_mismatch")
        return self


class SettingsInspector(Protocol):
    async def inspect_configuration(self, serial: str) -> ConfigurationInspection: ...


class RequestedSettingsReader(Protocol):
    """An explicit parameter-read response, not a fresh engine Configuration."""
    async def request_configuration_read(self, serial: str) -> ConfigurationInspection: ...


MAX_CATALOGUE_ENTRIES = 200
MAX_CATALOGUE_TOTAL_ENTRIES = 1200


class ConfigurationCatalogueEntry(BaseModel):
    """A listed function, without vendor identity, values or write semantics."""

    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    # Ordinal within this category's response, never a native function ID.
    number: int = Field(ge=1, le=MAX_CATALOGUE_ENTRIES)
    kind: Literal["charge_start", "charge_stop", "charge_end_soc", "charge_power",
                  "charge_soc_upper", "ongrid_soc_lower", "offgrid_soc_lower", "other"] = "other"
    state: Literal["listed"] = "listed"


class ConfigurationCategory(BaseModel):
    """Presentation-only category; never a capability or register schema."""
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    number: int = Field(ge=1, le=24)
    kind: Literal["general", "work_mode", "basic", "advanced", "battery", "grid", "other"] = "other"
    parameter_count: int | None = Field(default=None, ge=0, le=200)
    # None preserves legacy count-only responses; [] means explicitly read empty.
    entries: list[ConfigurationCatalogueEntry] | None = Field(default=None, max_length=MAX_CATALOGUE_ENTRIES)
    state: Literal["read", "unavailable"] = "read"
    reason: Literal["request_rejected", "rate_limited", "backoff", "not_attempted"] | None = None

    @model_validator(mode="after")
    def consistent_category(self):
        if self.state == "read":
            if self.reason is not None or self.parameter_count is None:
                raise ValueError("incomplete_catalogue_category")
            if self.entries is not None:
                if len(self.entries) != self.parameter_count:
                    raise ValueError("inconsistent_catalogue_entry_count")
                if len({entry.number for entry in self.entries}) != len(self.entries):
                    raise ValueError("duplicate_catalogue_entry")
        elif self.reason is None or self.parameter_count is not None or self.entries is not None:
            raise ValueError("unavailable_catalogue_category")
        return self


class ConfigurationCatalogue(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    serial: str
    source: Literal["VENDOR_CATALOGUE"] = "VENDOR_CATALOGUE"
    received_at: datetime = Field(default_factory=utcnow)
    source_timestamp: None = None
    control_eligible: Literal[False] = False
    scope: Literal["inverter_catalogue"] = "inverter_catalogue"
    reason: Literal["remote_identity_unverified", "empty_catalogue", "partial_read"] | None = None
    categories: list[ConfigurationCategory] = Field(default_factory=list, max_length=24)

    @field_validator("control_eligible", mode="before")
    @classmethod
    def catalogue_only(cls, value):
        if value is not False:
            raise ValueError("catalogue_is_not_control_authority")
        return value

    @model_validator(mode="after")
    def unique_categories(self):
        if len({category.number for category in self.categories}) != len(self.categories):
            raise ValueError("duplicate_catalogue_category")
        if sum(len(category.entries or []) for category in self.categories) > MAX_CATALOGUE_TOTAL_ENTRIES:
            raise ValueError("catalogue_entry_limit")
        return self


class ConfigurationCatalogueReader(Protocol):
    async def configuration_catalogue(self, serial: str) -> ConfigurationCatalogue: ...
