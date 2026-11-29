"""Synthetic SVE monthly chart contracts; no accounts, transport or controller."""

from copy import deepcopy
from datetime import date, datetime
from types import SimpleNamespace

import pytest

from solar_fleet.adapters import sve_charts
from solar_fleet.device_charts import DeviceChart
from solar_fleet.domain import VendorError

SN = "SYNTHETIC-MONTH-INVERTER"


class MonthlyAdapter:
    """Only the discovered timezone and an in-memory monthly response."""

    def __init__(self, rows, timezone="UTC+07:00"):
        self.rows = rows
        self.calls = []
        self.source_route = SimpleNamespace(timezone=timezone)

    def route(self, serial):
        assert serial == SN
        return self.source_route

    async def device_read(self, serial, endpoint, extra, *, version3=False):
        self.calls.append((serial, endpoint, extra, version3))
        return {"Data": self.rows}


def fixed_now(monkeypatch, value):
    instant = datetime.fromisoformat(value)
    monkeypatch.setattr(sve_charts, "utcnow", lambda: instant)


@pytest.mark.parametrize(
    "now,anchor,start,end,last",
    [
        ("2026-11-12T12:00:00+00:00", "2026-10-13", "2026-10-01", "2026-10-31", 31),
        ("2026-12-05T12:00:00+00:00", "2026-11-15", "2026-11-01", "2026-11-30", 30),
        ("2027-03-03T12:00:00+00:00", "2027-02-15", "2027-02-01", "2027-02-28", 28),
        ("2028-03-03T12:00:00+00:00", "2028-02-15", "2028-02-01", "2028-02-29", 29),
        ("2027-01-03T12:00:00+00:00", "2026-12-15", "2026-12-01", "2026-12-31", 31),
    ],
)
async def test_previous_month_has_calendar_bounds_and_only_reported_days(
    monkeypatch, now, anchor, start, end, last
):
    fixed_now(monkeypatch, now)
    adapter = MonthlyAdapter([{"day": last, "Production": "9.5"}, {"day": "01", "Production": 0}])

    result = await sve_charts.chart(adapter, SN, "energy_summary", anchor, "month")

    assert result.day == anchor and result.period == "month"
    assert (result.start_day, result.end_day) == (start, end)
    assert result.timestamps == [start + "T00:00:00+07:00", end + "T00:00:00+07:00"]
    assert result.series[0].values == [0, 9.5]
    assert adapter.calls == [(SN, "monthProductionAndConsumptionArea", {"date": anchor[:7]}, True)]
    assert result.timezone == "UTC+07:00" and not result.control_eligible
    assert DeviceChart.model_validate(result.model_dump()).start_day == start


async def test_complete_current_month_covers_today_even_when_anchor_is_earlier(monkeypatch):
    # UTC is still the 11th; the device's reporting date is the 12th.
    fixed_now(monkeypatch, "2026-11-11T18:00:00+00:00")
    adapter = MonthlyAdapter(
        [{"day": day, "Production": 0 if day == 1 else 2} for day in range(1, 13)]
        + [{"day": 13, "Production": 900}, {"day": 30, "Production": 900, "powerToBattery2": 99}]
    )

    result = await sve_charts.chart(adapter, SN, "energy_summary", "2026-11-05", "month")

    assert (result.start_day, result.end_day) == ("2026-11-01", "2026-11-12")
    assert result.timestamps == [f"2026-11-{day:02d}T00:00:00+07:00" for day in range(1, 13)]
    (generation,) = result.series
    assert (generation.id, generation.label, generation.unit) == ("Production", "generated_energy", "kWh")
    assert generation.values == [0] + [2] * 11
    # The consumer can establish full daily coverage before showing this total.
    span = date.fromisoformat(result.end_day) - date.fromisoformat(result.start_day)
    assert len(result.timestamps) == span.days + 1
    assert sum(generation.values) == 22


async def test_sparse_month_keeps_calendar_coverage_missing_values_and_real_zero(monkeypatch):
    fixed_now(monkeypatch, "2026-11-12T12:00:00+00:00")
    rows = [
        {"day": 11, "Production": None, "Consumption": "3.5"},
        {"day": "03", "Production": 0, "Consumption": "", "powerFromGrid": 0},
        {"day": 5, "Consumption": 2, "powerToBattery": "--"},
        {"day": 13, "Production": 100, "powerToBattery2": 99},
    ]
    original = deepcopy(rows)

    result = await sve_charts.chart(MonthlyAdapter(rows), SN, "energy_summary", "2026-11-08", "month")

    assert (result.start_day, result.end_day) == ("2026-11-01", "2026-11-12")
    assert result.timestamps == [f"2026-11-{day:02d}T00:00:00+07:00" for day in (3, 5, 11)]
    assert {series.id: series.values for series in result.series} == {
        "Production": [0, None, None],
        "Consumption": [None, 2, 3.5],
        "powerFromGrid": [0, None, None],
        "powerToBattery": [None, None, None],
    }
    assert rows == original


@pytest.mark.parametrize("rows", [[], [{"day": 13, "Production": 0}]])
async def test_empty_month_still_reports_coverage_without_fabricating_zero(monkeypatch, rows):
    fixed_now(monkeypatch, "2026-11-12T12:00:00+00:00")

    result = await sve_charts.chart(MonthlyAdapter(rows), SN, "energy_summary", "2026-11-08", "month")

    assert (result.start_day, result.end_day) == ("2026-11-01", "2026-11-12")
    assert result.timestamps == [] and result.series == []


@pytest.mark.parametrize(
    "now,timezone,anchor,start,end,stamps",
    [
        (
            "2026-11-01T00:30:00+00:00", "UTC-05:00", "2026-10-31", "2026-10-01", "2026-10-31",
            ["2026-10-01T00:00:00-05:00", "2026-10-02T00:00:00-05:00"],
        ),
        (
            "2026-10-31T18:00:00+00:00", "UTC+07:00", "2026-11-01", "2026-11-01", "2026-11-01",
            ["2026-11-01T00:00:00+07:00"],
        ),
        (
            "2026-12-31T18:00:00+00:00", "UTC+07:00", "2027-01-01", "2027-01-01", "2027-01-01",
            ["2027-01-01T00:00:00+07:00"],
        ),
    ],
)
async def test_month_and_year_rollover_use_source_calendar(monkeypatch, now, timezone, anchor, start, end, stamps):
    fixed_now(monkeypatch, now)
    adapter = MonthlyAdapter([{"day": 1, "Production": 0}, {"day": 2, "Production": 4}], timezone)

    result = await sve_charts.chart(adapter, SN, "energy_summary", anchor, "month")

    assert (result.start_day, result.end_day) == (start, end)
    assert result.timezone == timezone and result.timestamps == stamps
    assert adapter.calls == [(SN, "monthProductionAndConsumptionArea", {"date": anchor[:7]}, True)]


@pytest.mark.parametrize("anchor", ["2026-11-13", "2026-10-12", "2026-11-1", "2026-02-29", "20261112"])
async def test_month_request_preserves_canonical_day_and_history_window(monkeypatch, anchor):
    fixed_now(monkeypatch, "2026-11-12T12:00:00+00:00")
    adapter = MonthlyAdapter([])

    with pytest.raises(VendorError, match="^vendor_invalid_device_chart_range$"):
        await sve_charts.chart(adapter, SN, "energy_summary", anchor, "month")

    assert adapter.calls == []


@pytest.mark.parametrize(
    "month,rows",
    [
        ("2026-11-01", [{"day": 0}]),
        ("2026-11-01", [{"day": -1}]),
        ("2026-11-01", [{"day": 31}]),
        ("2027-02-01", [{"day": 29}]),
        ("2028-02-01", [{"day": 30}]),
        ("2026-11-01", [{"day": True}]),
        ("2026-11-01", [{"day": 1.5}]),
        ("2026-11-01", [{"day": "١"}]),
        ("2026-11-01", [{"day": " 1"}]),
        ("2026-11-01", [{"day": 1}, {"day": "01"}]),
        ("2026-11-01", [{}]),
        ("2026-11-01", [None]),
        ("2026-11-01", {}),
        ("2026-11-01", [{"day": 1}] * 32),
    ],
)
def test_monthly_rows_reject_invalid_calendar_days_and_ambiguous_buckets(month, rows):
    with pytest.raises(VendorError, match="^vendor_invalid_station_report$"):
        sve_charts.monthly_rows(rows, date.fromisoformat(month), date(2028, 3, 1))
