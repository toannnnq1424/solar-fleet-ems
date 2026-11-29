"""Vendor-neutral tariff observations, separate from measured power and billing."""

import math
from datetime import UTC, date, datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .vendor_clock import monitoring_zone


class TariffPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timestamp: str = Field(max_length=64)
    values: dict[Literal["buy", "sell"], float | None]

    @field_validator("values")
    @classmethod
    def finite_prices(cls, values):
        if any(value is not None and not math.isfinite(value) for value in values.values()):
            raise ValueError("invalid_tariff_value")
        return values


class TariffReport(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    station_id: str = Field(min_length=1, max_length=200)
    day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    source_timezone: str = Field(min_length=1, max_length=100)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    points: list[TariffPoint] = Field(max_length=1500)
    quality: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    control_eligible: Literal[False] = False
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def exact_local_day(self):
        try:
            if date.fromisoformat(self.day).isoformat() != self.day:
                raise ValueError
            zone = monitoring_zone(self.source_timezone)
            if zone is None or self.points and self.currency is None:
                raise ValueError
            previous = None
            for point in self.points:
                stamp = datetime.fromisoformat(point.timestamp)
                if stamp.tzinfo is None or abs(stamp.utcoffset().total_seconds()) > 14 * 3600:
                    raise ValueError
                stamp = stamp.astimezone(UTC)
                if (
                    stamp.astimezone(zone).date().isoformat() != self.day
                    or previous is not None
                    and stamp <= previous
                ):
                    raise ValueError
                previous = stamp
        except (ValueError, TypeError, OverflowError, OSError):
            raise ValueError("invalid_tariff_day_grid") from None
        return self


class StationTariffReader(Protocol):
    async def station_tariffs(self, station_id: str, day: str) -> TariffReport: ...
