"""Optional device-scoped vendor chart contract, independent of canonical telemetry."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

OperationInterval = Literal[1, 5, 10, 30, 60]
OPERATION_INTERVALS = (1, 5, 10, 30, 60)
MAX_OPERATION_DEVICES = 4


class ChartModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DeviceChartGroup(ChartModel):
    id: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")
    kind: Literal["operation", "mppt", "energy", "status"]
    label: str = Field(min_length=1, max_length=200)
    periods: list[Literal["day", "week", "month", "year"]] = Field(default_factory=lambda: ["day"], max_length=4)


class DeviceChartCatalog(ChartModel):
    serial: str = Field(min_length=1, max_length=200)
    timezone: str = Field(min_length=1, max_length=100)
    today: str
    max_days: int = Field(default=31, ge=1, le=31)
    # Optional local read cadence; never a claim about measurement frequency.
    refresh_interval_seconds: int | None = Field(default=None, ge=60)
    groups: list[DeviceChartGroup] = Field(max_length=20)

    @field_validator("today")
    @classmethod
    def calendar_day(cls, value):
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("invalid_chart_day")
        return value

    @field_validator("groups")
    @classmethod
    def unique_groups(cls, groups):
        if len({g.id for g in groups}) != len(groups):
            raise ValueError("duplicate_chart_group")
        return groups


class DeviceChartSeries(ChartModel):
    id: str = Field(min_length=1, max_length=150)
    label: str = Field(min_length=1, max_length=200)
    unit: str = Field(min_length=1, max_length=32)
    values: list[float | None] = Field(max_length=1500)

    @field_validator("values")
    @classmethod
    def finite_values(cls, values):
        import math

        if any(v is not None and not math.isfinite(v) for v in values):
            raise ValueError("invalid_chart_value")
        return values


class DeviceChartExtrema(ChartModel):
    series_id: str
    samples: int
    min_index: int
    max_index: int


class DeviceStatusSegment(ChartModel):
    start_minute: int = Field(ge=0, lt=1440)
    end_minute: int = Field(gt=0, le=1440)
    state: Literal[
        "offline",
        "online",
        "fault",
        "standby",
        "shutdown",
        "running",
        "charging",
        "discharging",
        "idle",
        "maintenance",
        "unknown",
    ]
    native_code: str = Field(min_length=1, max_length=32)


class DeviceChart(ChartModel):
    serial: str = Field(min_length=1, max_length=200)
    group: str = Field(min_length=1, max_length=100)
    day: str
    period: Literal["day", "week", "month", "year"] = "day"
    start_day: str | None = None
    end_day: str | None = None
    segments: list[DeviceStatusSegment] = Field(default_factory=list, max_length=1500)
    timezone: str = Field(min_length=1, max_length=100)
    received_at: str | None = None
    timestamps: list[str] = Field(max_length=1500)
    series: list[DeviceChartSeries] = Field(max_length=96)
    quality: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    control_eligible: Literal[False] = False
    evidence_ids: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def valid_grid(self):
        if self.start_day is not None or self.end_day is not None:
            if self.start_day is None or self.end_day is None:
                raise ValueError("incomplete_chart_range")
            start, end = date.fromisoformat(self.start_day), date.fromisoformat(self.end_day)
            max_span = 365 if self.period == "year" else 30
            if (not start <= date.fromisoformat(self.day) <= end or (end - start).days > max_span
                    or (self.period == "year" and (start.month != 1 or start.day != 1 or start.year != end.year))):
                raise ValueError("invalid_chart_range")
        previous_end = 0
        for segment in self.segments:
            if segment.start_minute < previous_end or segment.start_minute >= segment.end_minute:
                raise ValueError("invalid_status_interval")
            previous_end = segment.end_minute
        if self.segments and (self.series or self.timestamps or self.period != "day"):
            raise ValueError("invalid_status_grid")
        if self.received_at is not None and datetime.fromisoformat(self.received_at).tzinfo is None:
            raise ValueError("chart_receipt_timezone_required")
        if date.fromisoformat(self.day).isoformat() != self.day:
            raise ValueError("invalid_chart_day")
        previous = None
        for value in self.timestamps:
            stamp = datetime.fromisoformat(value)
            if stamp.tzinfo is None or (previous is not None and stamp <= previous):
                raise ValueError("chart_clock_not_ordered_or_aware")
            previous = stamp
        if len({s.id for s in self.series}) != len(self.series) or any(
            len(s.values) != len(self.timestamps) for s in self.series
        ):
            raise ValueError("chart_series_grid_mismatch")
        return self

    def observed_extrema(self) -> list[DeviceChartExtrema]:
        """Indices into the original grid. Ties refer to the earliest observation."""
        extrema = []
        for series in self.series:
            samples = 0
            minimum = maximum = None
            min_index = max_index = 0
            for index, value in enumerate(series.values):
                if value is None:
                    continue
                samples += 1
                if minimum is None or value < minimum:
                    minimum, min_index = value, index
                if maximum is None or value > maximum:
                    maximum, max_index = value, index
            if samples:
                extrema.append(DeviceChartExtrema(
                    series_id=series.id, samples=samples, min_index=min_index, max_index=max_index,
                ))
        return extrema

    def read_response(self, device_id: str) -> dict:
        return {
            **self.model_dump(exclude={"serial"}),
            "device_id": device_id,
            "observed_extrema": [entry.model_dump() for entry in self.observed_extrema()],
        }


class DeviceChartQuery(ChartModel):
    group: str = Field(min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_-]+$")
    day: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    period: Literal["day", "week", "month", "year"] = "day"

    @field_validator("day")
    @classmethod
    def calendar_day(cls, value):
        if date.fromisoformat(value).isoformat() != value:
            raise ValueError("invalid_chart_day")
        return value

class OperationReportQuery(ChartModel):
    """One explicit local calendar day across a bounded set of local devices."""

    device_ids: list[str] = Field(min_length=1, max_length=MAX_OPERATION_DEVICES)
    day: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    interval_minutes: OperationInterval

    @field_validator("device_ids")
    @classmethod
    def valid_targets(cls, values):
        if len(set(values)) != len(values) or any(not value.strip() or len(value) > 200 for value in values):
            raise ValueError("invalid_operation_devices")
        return values

    @field_validator("day")
    @classmethod
    def valid_day(cls, value):
        if value is not None and date.fromisoformat(value).isoformat() != value:
            raise ValueError("invalid_chart_day")
        return value

    @field_validator("interval_minutes", mode="before")
    @classmethod
    def integer_interval(cls, value):
        if type(value) is not int:
            raise ValueError("invalid_operation_interval")
        return value


class DeviceOperationReport(ChartModel):
    day: str
    interval_minutes: OperationInterval
    charts: list[DeviceChart] = Field(max_length=MAX_OPERATION_DEVICES)
    sample_policy: Literal["VENDOR_GRID", "LATEST_NATIVE_PER_SLOT"] = "VENDOR_GRID"

    @model_validator(mode="after")
    def consistent_batch(self):
        if len({row.serial for row in self.charts}) != len(self.charts) or len(
            {row.timezone for row in self.charts}
        ) > 1 or any(
            row.day != self.day or row.group != "device_operation_report" or row.period != "day"
            or row.segments or len(row.timestamps) > 1440 // self.interval_minutes
            for row in self.charts
        ):
            raise ValueError("invalid_operation_report_batch")
        return self
