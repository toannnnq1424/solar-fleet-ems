"""Optional vendor-neutral display observation, separate from editable settings."""

from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .domain import utcnow

OperatingMode = Literal[
    "ai",
    "self_use",
    "pv_priority_charging",
    "pv_priority_export",
    "priority_import",
    "priority_export",
    "energy_saving",
    "off_grid",
    "battery_standby",
    "import",
    "export",
    "battery_charging",
    "battery_discharging",
    "backup",
    "tou",
    "delayed_charge",
    "peak_shaving",
    "pv_priority_export_power",
    "forced_shutdown_standby",
]


class OperatingModeReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str = Field(min_length=1, max_length=200)
    mode: OperatingMode | None = None
    received_at: datetime = Field(default_factory=utcnow)
    source_timestamp: None = None
    quality: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    control_eligible: Literal[False] = False

    @field_validator("received_at")
    @classmethod
    def aware_receipt(cls, stamp):
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("operating_mode_receipt_clock_invalid")
        return stamp


class OperatingModeReader(Protocol):
    operating_mode_types: frozenset[str]

    async def operating_mode(self, serial: str) -> OperatingModeReport: ...
