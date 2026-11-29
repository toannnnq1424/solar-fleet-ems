"""Optional vendor-neutral monitoring history, never a device command input."""

from datetime import UTC, date, datetime, timedelta
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .integration import ReportedEnergy, ReportedPowerPoint
from .vendor_clock import monitoring_zone


def history_days(zone_name, now):
    if not isinstance(zone_name, str) or len(zone_name) > 100:
        raise ValueError("history_timezone_required")
    try:
        zone = monitoring_zone(zone_name)
        if zone is None or now.tzinfo is None:
            raise ValueError("history_timezone_required")
        today = now.astimezone(zone).date()
        return (today - timedelta(days=31)).isoformat(), (today - timedelta(days=1)).isoformat()
    except (OSError, OverflowError):
        raise ValueError("history_timezone_required") from None


class StationHistoryQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    day: str = Field(min_length=10, max_length=10, pattern=r"^\d{4}-\d{2}-\d{2}$")

    @field_validator("day")
    @classmethod
    def calendar_day(cls, value):
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("invalid_history_day")
        return value


class StationHistoryReport(StationHistoryQuery):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    station_id: str = Field(min_length=1, max_length=200)
    source_timezone: str = Field(min_length=1, max_length=100)
    power_curve: list[ReportedPowerPoint] = Field(max_length=1500)
    phase_curve_status: Literal["UNAVAILABLE", "EMPTY", "REPORTED"] = "UNAVAILABLE"
    quality: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    control_eligible: Literal[False] = False
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def one_ordered_local_day(self):
        try:
            zone = monitoring_zone(self.source_timezone)
        except OSError:
            raise ValueError("history_timezone_required") from None
        if zone is None:
            raise ValueError("history_timezone_required")
        previous = None
        for point in self.power_curve:
            stamp = datetime.fromisoformat(point.timestamp).astimezone(UTC)
            if (stamp.astimezone(zone).date().isoformat() != self.day
                    or (previous is not None and stamp <= previous)):
                raise ValueError("invalid_history_grid")
            previous = stamp
        return self


class StationHistoryReader(Protocol):
    async def station_history(self, station_id: str, day: str) -> StationHistoryReport: ...


class StationTrendPoint(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    timestamp: datetime
    value: float | None = Field(ge=0, allow_inf_nan=False)


class StationTrendRead(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    station_id: str
    scale: Literal["W", "relative"]
    points: list[StationTrendPoint] = Field(max_length=1500)
    aggregation: Literal["station_report", "inverter_production"] = "station_report"
    inverter_count: int | None = Field(default=None, ge=1, le=4)
    daily_generation: ReportedEnergy | None = None

    @model_validator(mode="after")
    def match_aggregation(self):
        if (self.aggregation == "inverter_production") != (self.inverter_count is not None):
            raise ValueError("station_trend_invalid_aggregation")
        return self


class StationTrendReader(Protocol):
    async def read_station_trend(self, station_id: str, start: datetime, end: datetime) -> StationTrendRead: ...


class StationEnergyPeriod(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    start_day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")

    @model_validator(mode="after")
    def calendar_range(self):
        start, end = date.fromisoformat(self.start_day), date.fromisoformat(self.end_day)
        months = (end.year - start.year) * 12 + end.month - start.month
        if not 0 <= (end - start).days < 31 or months > 1:
            raise ValueError("station_energy_period_invalid")
        return self


class StationEnergyReport(StationEnergyPeriod):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")
    station_id: str = Field(min_length=1, max_length=200)
    source_timezone: str = Field(min_length=1, max_length=100)
    daily_energy: list[ReportedEnergy] = Field(max_length=31)

    @model_validator(mode="after")
    def ordered_calendar_rows(self):
        end = None
        for row in self.daily_energy:
            if (row.start_date != row.end_date or not self.start_day <= row.start_date <= self.end_day
                    or end is not None and row.start_date <= end):
                raise ValueError("station_energy_period_invalid")
            end = row.end_date
        return self


class StationEnergyPeriodReader(Protocol):
    def supports_station_energy_period(self) -> bool: ...
    async def station_energy_period(self, station_id: str, period: StationEnergyPeriod,
                                    source_timezone: str, serials: tuple[str, ...]) -> StationEnergyReport: ...
