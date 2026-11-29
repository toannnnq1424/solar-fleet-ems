"""Optional vendor-reported warranty metadata; never coverage or control authority."""

from datetime import date, datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .domain import utcnow

MAX_WARRANTY_PERIODS = 8


class WarrantyPeriod(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    # Response ordinal, not a vendor translation key or a physical component.
    number: int = Field(ge=1, le=MAX_WARRANTY_PERIODS)
    kind: Literal["unknown"] = "unknown"
    expires_on: date | None = None


class DeviceWarranty(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str = Field(min_length=1, max_length=200)
    source: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    received_at: datetime = Field(default_factory=utcnow)
    source_timestamp: None = None
    control_eligible: Literal[False] = False
    warranty_read: bool
    reason: Literal["request_rejected", "rate_limited", "backoff"] | None = None
    periods: list[WarrantyPeriod] = Field(default_factory=list, max_length=MAX_WARRANTY_PERIODS)

    @field_validator("serial")
    @classmethod
    def bounded_serial(cls, value):
        if value != value.strip() or any(not c.isprintable() for c in value):
            raise ValueError("invalid_warranty_serial")
        return value

    @field_validator("received_at")
    @classmethod
    def aware_observation(cls, value):
        if value.utcoffset() is None:
            raise ValueError("warranty_observation_clock_required")
        return value

    @field_validator("control_eligible", mode="before")
    @classmethod
    def metadata_only(cls, value):
        if value is not False:
            raise ValueError("warranty_is_not_control_authority")
        return value

    @model_validator(mode="after")
    def consistent_observation(self):
        if self.warranty_read == (self.reason is not None):
            raise ValueError("inconsistent_warranty_outcome")
        if not self.warranty_read and self.periods:
            raise ValueError("unread_warranty_has_periods")
        numbers = [row.number for row in self.periods]
        if len(numbers) != len(set(numbers)) or numbers != sorted(numbers):
            raise ValueError("ambiguous_warranty_periods")
        return self


class DeviceWarrantyReader(Protocol):
    async def device_warranty(self, serial: str) -> DeviceWarranty: ...
