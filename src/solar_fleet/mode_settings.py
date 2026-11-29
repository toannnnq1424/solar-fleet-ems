"""Reported configured modes, independent of actual operating state or commands."""

from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .domain import utcnow

ModeKind = Literal["self_use", "backup", "tou", "peak_shaving", "delayed_charge", "off_grid"]


class ModeConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: ModeKind
    state: Literal["enabled", "disabled", "unknown", "default"] = "unknown"
    grid_charge_enabled: bool | None = None
    grid_charge_power_pct: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)

    @model_validator(mode="after")
    def distinct_parameters(self):
        if self.kind != "backup" and (
            self.grid_charge_enabled is not None or self.grid_charge_power_pct is not None
        ):
            raise ValueError("mode_parameter_scope_invalid")
        if self.state == "default" and self.kind != "self_use":
            raise ValueError("mode_default_scope_invalid")
        return self


class ConfiguredSlot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["tou", "peak_shaving", "delayed_charge"]
    number: int = Field(ge=1, le=12)
    enabled: bool | None = None
    configured: bool | None = None
    start: str | None = Field(default=None, pattern=r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")
    end: str | None = Field(default=None, pattern=r"^(?:(?:[01][0-9]|2[0-3]):[0-5][0-9]|24:00)$")
    weekdays: list[int] | None = Field(default=None, max_length=7)
    months: list[int] | None = Field(default=None, max_length=12)
    direction: Literal["charge", "discharge"] | None = None
    power_pct: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    import_limit_kw: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    soc_pct: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    power_basis: Literal["battery", "export"] | None = None

    @model_validator(mode="after")
    def scoped_values(self):
        for values, limit in ((self.weekdays, 7), (self.months, 12)):
            if values is not None and (
                len(values) != len(set(values)) or any(not 0 <= x < limit for x in values)
            ):
                raise ValueError("mode_calendar_invalid")
        if self.kind != "peak_shaving" and self.import_limit_kw is not None:
            raise ValueError("mode_import_limit_scope_invalid")
        if self.kind != "tou" and (self.direction is not None or self.power_basis is not None):
            raise ValueError("mode_direction_scope_invalid")
        return self


class ModeSettingsReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str = Field(min_length=1, max_length=200)
    modes: list[ModeConfiguration] = Field(default_factory=list, max_length=6)
    slots: list[ConfiguredSlot] = Field(default_factory=list, max_length=14)
    reason: Literal["scheme_unverified", "remote_target_unverified", "no_visible_modes"] | None = None
    received_at: datetime = Field(default_factory=utcnow)
    source_timestamp: None = None
    quality: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    control_eligible: Literal[False] = False

    @field_validator("received_at")
    @classmethod
    def aware_receipt(cls, stamp):
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("mode_settings_clock_invalid")
        return stamp

    @model_validator(mode="after")
    def unique_scoped_rows(self):
        kinds = [m.kind for m in self.modes]
        if len(kinds) != len(set(kinds)) or len({(s.kind, s.number) for s in self.slots}) != len(self.slots):
            raise ValueError("duplicate_mode_settings")
        if any(s.kind not in kinds for s in self.slots) or (
            self.reason is not None and (self.modes or self.slots)
        ):
            raise ValueError("mode_settings_scope_invalid")
        return self


class ModeSettingsReader(Protocol):
    mode_settings_types: frozenset[str]

    async def mode_settings(self, serial: str) -> ModeSettingsReport: ...
