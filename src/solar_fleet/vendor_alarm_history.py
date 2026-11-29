"""Bounded vendor alarm pages, separate from canonical incident ingestion.

Days and event text are vendor calendar labels, never UTC or source clocks.
The aware local receipt does not establish when the device generated an alarm.
"""

import math
import re
from datetime import date, datetime
from html import unescape
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer, model_validator

from .domain import utcnow
from .security import redact_text, secret_key

PAGE_SIZE = 15
MAX_PAGE = 100
MAX_TITLE = 200
MAX_TOTAL = 2**53 - 1
PLANT_BATCH_SIZE = 4
MAX_CURVE_POINTS = 125
ALARM_REFERENCE = r"^[a-f0-9]{32}$"
CALENDAR_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
CALENDAR_TEXT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2} (?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]")


class AlarmHistoryModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")


def calendar_day(value):
    if type(value) is not str or not CALENDAR_DAY.fullmatch(value):
        raise ValueError("invalid_alarm_calendar_day")
    return date.fromisoformat(value)


def calendar_text(value):
    if value is None:
        return None
    if type(value) is not str or not CALENDAR_TEXT.fullmatch(value):
        raise ValueError("invalid_alarm_calendar_text")
    datetime.fromisoformat(value)  # Calendar validity only; never returned as an instant.
    return value


def safe_title(value):
    """Reject recognizable private/HTML content rather than returning fragments."""
    if (not value or value != value.strip() or not all(c.isprintable() for c in value)
            or any(c in value for c in "<>@") or unescape(value) != value
            or re.search(r"(?i)(?:[a-z][a-z0-9+.-]*://|www\.|mailto:)", value)
            or re.search(r"\+?[0-9][0-9 ()-]{6,}[0-9]", value)
            or secret_key(value) or redact_text(value) != value):
        return None
    return value


class VendorCurrentAlarm(AlarmHistoryModel):
    code: str = Field(pattern=r"^[0-9]{1,5}$")
    category: Literal["inverter", "battery", "unknown"] = "unknown"
    event: Literal["low_battery"] | None = None
    occurred_text: str | None = Field(default=None, max_length=19)

    @field_validator("occurred_text")
    @classmethod
    def vendor_calendar_only(cls, value):
        return calendar_text(value)


class VendorCurrentAlarms(AlarmHistoryModel):
    serial: str = Field(min_length=1, max_length=200)
    source: Literal["VENDOR_CURRENT_ALARMS"] = "VENDOR_CURRENT_ALARMS"
    entries: list[VendorCurrentAlarm] = Field(max_length=200)
    received_at: datetime = Field(default_factory=utcnow)


class AlarmCalendarWindow(AlarmHistoryModel):
    start_day: str = Field(min_length=10, max_length=10)
    end_day: str = Field(min_length=10, max_length=10)

    @model_validator(mode="after")
    def bounded_calendar_window(self):
        start, end = calendar_day(self.start_day), calendar_day(self.end_day)
        if not 0 <= (end - start).days <= 30:
            raise ValueError("alarm_calendar_window_exceeds_31_days")
        return self


class StationAlarmRead(AlarmHistoryModel):
    window: AlarmCalendarWindow | None = None


class StationOpenAlarmCount(AlarmHistoryModel):
    station_id: str = Field(min_length=1, max_length=200)
    coverage: Literal["current", "opened_last_31_days", "inverter_current",
                      "inverter_opened_last_31_days", "inverter_calendar_window"]
    count: int = Field(ge=0, le=250)
    inverter_count: Literal[1, 2] | None = None
    window: AlarmCalendarWindow | None = None

    @model_validator(mode="after")
    def match_coverage(self):
        explicit_window = self.coverage == "inverter_calendar_window"
        if (explicit_window != (self.window is not None)
                or self.coverage.startswith("inverter_") != (self.inverter_count is not None)
                or (not explicit_window and self.inverter_count == 2)):
            raise ValueError("station_alarm_count_invalid_coverage")
        return self


class VendorAlarmHistoryQuery(AlarmCalendarWindow):
    status: Literal["all", "occurring", "recovered"] = "all"
    date_basis: Literal["occurrence", "recovery"] = "occurrence"
    page: int = Field(default=1, ge=1, le=MAX_PAGE)

    @model_validator(mode="after")
    def validate_date_basis(self):
        if self.date_basis == "recovery" and self.status != "recovered":
            raise ValueError("alarm_recovery_basis_requires_recovered_status")
        return self


class VendorAlarmHistoryEntry(AlarmHistoryModel):
    number: int = Field(ge=1, le=PAGE_SIZE)
    title: str | None = Field(default=None, max_length=MAX_TITLE)
    state: Literal["occurring", "recovered", "unknown"] = "unknown"
    level: Literal["fault", "warning", "unknown"] = "unknown"
    occurred_text: str | None = Field(default=None, max_length=19)
    recovered_text: str | None = Field(default=None, max_length=19)
    acknowledged: bool | None = None
    guidance: Literal["grid_undervoltage", "residual_current"] | None = None
    curve_reference: str | None = Field(default=None, pattern=ALARM_REFERENCE)
    # Some vendors return activation/deactivation log rows, not the current
    # lifecycle state of one alarm occurrence. Never pair them by code alone.
    transition: Literal["activated", "deactivated"] | None = None

    @model_serializer(mode="wrap")
    def optional_transition(self, handler):
        result = handler(self)
        if self.transition is None:
            result.pop("transition", None)
        return result

    @field_validator("title")
    @classmethod
    def safe_display_title(cls, value):
        return safe_title(value) if value is not None else None

    @field_validator("occurred_text", "recovered_text")
    @classmethod
    def vendor_calendar_only(cls, value):
        return calendar_text(value)


class VendorAlarmHistory(AlarmHistoryModel):
    # Internal scope identity; the HTTP owner excludes this from its projection.
    serial: str = Field(min_length=1, max_length=200)
    query: VendorAlarmHistoryQuery
    source: Literal["VENDOR_ALARM_HISTORY"] = "VENDOR_ALARM_HISTORY"
    control_eligible: Literal[False] = False
    source_timestamp: None = None
    received_at: datetime = Field(default_factory=utcnow)
    page_size: Annotated[int, Field(ge=PAGE_SIZE, le=PAGE_SIZE)] = PAGE_SIZE
    total: int = Field(ge=0, le=MAX_TOTAL)
    entries: list[VendorAlarmHistoryEntry] = Field(default_factory=list, max_length=PAGE_SIZE)

    @field_validator("serial")
    @classmethod
    def bounded_identity(cls, value):
        if value != value.strip() or not all(c.isprintable() for c in value):
            raise ValueError("invalid_alarm_history_identity")
        return value

    @field_validator("control_eligible", mode="before")
    @classmethod
    def observation_only(cls, value):
        if value is not False:
            raise ValueError("alarm_history_is_not_control_authority")
        return value

    @field_validator("received_at")
    @classmethod
    def aware_local_receipt(cls, value):
        if value.utcoffset() is None:
            raise ValueError("alarm_history_receipt_clock_required")
        return value

    @model_validator(mode="after")
    def consistent_page(self):
        expected = min(PAGE_SIZE, max(0, self.total - (self.query.page - 1) * PAGE_SIZE))
        if len(self.entries) != expected or [row.number for row in self.entries] != list(range(1, expected + 1)):
            raise ValueError("inconsistent_alarm_history_page")
        if self.query.status != "all" and any(row.state != self.query.status for row in self.entries):
            raise ValueError("inconsistent_alarm_history_status")
        if self.query.date_basis == "recovery" and any(
            not row.recovered_text or not self.query.start_day <= row.recovered_text[:10] <= self.query.end_day
            for row in self.entries
        ):
            raise ValueError("inconsistent_alarm_recovery_date")
        return self


class VendorAlarmHistoryReader(Protocol):
    """Optional explicit page read; no canonical alarm feature or persistence."""

    async def vendor_alarm_history(self, serial: str, query: VendorAlarmHistoryQuery) -> VendorAlarmHistory: ...


class VendorAlarmCurveQuery(AlarmHistoryModel):
    reference: str = Field(pattern=ALARM_REFERENCE)


class VendorAlarmCurvePoint(AlarmHistoryModel):
    time: str
    power_kw: float | None

    @field_validator("time")
    @classmethod
    def valid_clock(cls, value):
        return calendar_text(value)

    @field_validator("power_kw", mode="before")
    @classmethod
    def finite_power(cls, value):
        if value is not None and (type(value) not in (float, int) or abs(value) > 1e9 or not math.isfinite(value)):
            raise ValueError("invalid_alarm_curve_power")
        return value


class VendorAlarmCurve(AlarmHistoryModel):
    serial: str = Field(min_length=1, max_length=200)
    reference: str = Field(pattern=ALARM_REFERENCE)
    occurred_text: str
    points: list[VendorAlarmCurvePoint] = Field(max_length=MAX_CURVE_POINTS)

    @model_validator(mode="after")
    def validate_points(self):
        event = datetime.fromisoformat(calendar_text(self.occurred_text))
        previous = ""
        for point in self.points:
            # The vendor may floor the requested seconds to the minute.
            if point.time <= previous or abs((datetime.fromisoformat(point.time) - event).total_seconds()) >= 3660:
                raise ValueError("invalid_alarm_curve_time_range")
            previous = point.time
        return self


class VendorAlarmCurveReader(Protocol):
    async def vendor_alarm_curve(self, serial: str, query: VendorAlarmCurveQuery) -> VendorAlarmCurve: ...


def plant_alarm_scope(store, site_id: str, device_ids: list[str]) -> dict:
    """Local membership fence for a small batch. The device reader still owns vendor access."""
    with store.transaction():
        scoped = []
        for id in device_ids:
            row = store.get("device", id)
            if row and row["site_id"] == site_id and row["type"] == "INVERTER":
                scoped.append(id)
        revisions = store.object_revisions({"site": [site_id], "device": scoped})
        return {
            "site_id": site_id,
            "site_revision": revisions["site"][site_id],
            "devices": revisions["device"],
        }
