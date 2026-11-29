"""Synthetic contracts for device energy and native status; no live credentials."""

import copy
import json
from datetime import datetime, timezone

import httpx
import pytest
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_device_charts import parse_chart, parse_status
from solar_fleet.adapters.goodwe_plus import STATION_INFO, GoodWePlus
from solar_fleet.domain import VendorError


def energy():
    return {
        "xAxis": [{"xAxi": "2026-10-12"}, {"xAxi": "2026-10-13"}],
        "yAxis": [
            {"code": "proPvStats", "unit": "kWh", "data": [0, 20]},
            {"code": "proCharStats", "unit": "kWh", "data": [None, 5]},
            {"code": "proDischarStats", "unit": "kWh", "data": [0, 2]},
        ],
    }


def parse(data):
    return parse_chart(
        data,
        serial="fixture",
        group="electricity_histogram",
        day="2026-10-13",
        zone="UTC+07:00",
        period="week",
        start_day="2026-10-12",
        end_day="2026-10-18",
    )


def test_energy_daily_buckets_and_native_totals_not_power_integration():
    result = parse(energy())
    assert result.period == "week" and result.start_day == "2026-10-12"
    assert result.timestamps[0] == "2026-10-11T17:00:00+00:00"
    assert result.series[0].values == [0, 20] and result.series[1].values == [None, 5]
    assert all(s.unit == "kWh" for s in result.series)
    assert result.control_eligible is False and not result.segments


@pytest.mark.parametrize(
    "bad", [True, "4", -1, float("inf"), float("nan"), pytest.param(10**400, id="overflow")]
)
def test_energy_invalid_values(bad):
    data = energy()
    data["yAxis"][0]["data"][0] = bad
    with pytest.raises(VendorError):
        parse(data)


@pytest.mark.parametrize(
    "mutation", ["unit", "duplicate", "duplicate_date", "outside", "timestamp", "length", "reversed"]
)
def test_energy_bad_shapes(mutation):
    data = energy()
    if mutation == "unit":
        data["yAxis"][0]["unit"] = "MWh"
    if mutation == "duplicate":
        data["yAxis"].append(copy.deepcopy(data["yAxis"][0]))
    if mutation == "duplicate_date":
        data["xAxis"][1] = copy.deepcopy(data["xAxis"][0])
    if mutation == "outside":
        data["xAxis"][0]["xAxi"] = "2026-10-11"
    if mutation == "timestamp":
        data["xAxis"][0]["xAxi"] += " 00:00:00"
    if mutation == "length":
        data["yAxis"][0]["data"].pop()
    if mutation == "reversed":
        data["xAxis"].reverse()
    with pytest.raises(VendorError):
        parse(data)


@pytest.mark.parametrize(
    "changes",
    [
        {"start_day": "2026-09-01", "end_day": "2026-10-13"},
        {"start_day": "2026-10-14", "end_day": "2026-10-18"},
        {"start_day": "2026-10-18", "end_day": "2026-10-12"},
        {"start_day": "20261012"},
        {"end_day": "2026-02-31"},
        {"period": "year"},
        {"period": "day"},
    ],
)
def test_energy_requires_canonical_bounded_range_containing_anchor(changes):
    kwargs = dict(
        serial="fixture", group="electricity_histogram", day="2026-10-13", zone="UTC+07:00",
        period="week", start_day="2026-10-12", end_day="2026-10-18",
    )
    with pytest.raises(VendorError):
        parse_chart(energy(), **{**kwargs, **changes})


def test_missing_energy_days_and_unknown_metrics_are_not_filled_or_promoted():
    data = energy()
    data["xAxis"][1]["xAxi"] = "2026-10-14"
    data["yAxis"].append({"code": "unknown", "alias": "proPvStats", "unit": "kWh", "data": [1, 2]})
    result = parse(data)
    assert len(result.timestamps) == 2 and len(result.series) == 3
    assert result.series[1].values == [None, 5]
    assert [s.label for s in result.series] == ["generated_energy", "charging_energy", "discharging_energy"]


def status(rows):
    return parse_status(rows, serial="fixture", day="2026-10-12", zone="UTC+07:00")


def test_status_gaps_unknown_codes_and_midnight_are_not_extrapolated():
    result = status(
        [{"start": "22:00", "end": "00:00", "type": 5}, {"start": "01:00", "end": "02:15", "type": 99}]
    )
    assert result.segments[0].state == "unknown" and result.segments[0].native_code == "99"
    assert result.segments[1].end_minute == 1440
    assert sum(s.end_minute - s.start_minute for s in result.segments) == 195
    assert not result.timestamps and not result.series and not result.control_eligible
    assert status([]).segments == []


@pytest.mark.parametrize(
    "rows",
    [
        [{"start": "00:00", "end": "01:00", "type": True}],
        [{"start": "00:00", "end": "01:00", "type": 5.0}],
        [{"start": "00:00", "end": "01:00", "type": "5"}],
        [{"start": "00:00", "end": "01:00"}],
        [{"start": "0:00", "end": "01:00", "type": 5}],
        [{"start": "24:00", "end": "01:00", "type": 5}],
        [{"start": "02:00", "end": "01:00", "type": 5}],
        [{"start": "02:00", "end": "02:00", "type": 5}],
        [{"start": "00:00", "end": "01:00", "type": 5}] * 2,
        [{"start": "00:00", "end": "02:00", "type": 5}, {"start": "01:00", "end": "03:00", "type": 0}],
        [{"start": "00:00", "end": "01:00", "type": 5}] * 1501,
        {},
        [None],
    ],
)
def test_invalid_status_rejected(rows):
    with pytest.raises(VendorError):
        status(rows)


@pytest.mark.parametrize("zone", [None, "", "invented", "UTC+14:30"])
def test_status_requires_explicit_source_zone_even_when_empty(zone):
    with pytest.raises(VendorError, match="^device_chart_timezone_unavailable$"):
        parse_status([], serial="fixture", day="2026-10-12", zone=zone)


@pytest.mark.parametrize("day", ["2026-03-08", "2025-11-02"])
def test_status_dst_day_is_rejected_without_inventing_fold_or_duration(day):
    with pytest.raises(VendorError, match="^vendor_invalid_device_status_clock$"):
        parse_status(
            [{"start": "00:00", "end": "00:00", "type": 5}],
            serial="fixture", day=day, zone="America/New_York",
        )


@pytest.mark.parametrize("field", ["day", "serial", "zone"])
def test_invalid_status_metadata_does_not_expose_input(field):
    kwargs = dict(serial="fixture", day="2026-10-12", zone="UTC+07:00")
    private = "SYNTHETIC-private-identifier-" * 12
    with pytest.raises(VendorError) as error:
        parse_status([], **{**kwargs, field: private})
    assert "SYNTHETIC-private" not in str(error.value)


def test_status_client_enums_adjacent_intervals_and_zero_code_preserved():
    result = status([
        {"start": f"{hour:02d}:00", "end": f"{hour + 1:02d}:00", "type": hour}
        for hour in range(10)
    ])
    assert [s.state for s in result.segments] == [
        "offline", "online", "fault", "standby", "shutdown", "running", "charging", "discharging",
        "idle", "maintenance",
    ]
    assert [s.native_code for s in result.segments] == [str(n) for n in range(10)]
    full_day = status([{"start": "00:00", "end": "00:00", "type": -1}])
    assert full_day.segments[0].end_minute == 1440 and full_day.segments[0].state == "unknown"


async def test_period_requests_use_discovered_device_bounds_and_cache(monkeypatch):
    import solar_fleet.adapters.goodwe_device_charts as charts

    monkeypatch.setattr(charts, "utcnow", lambda: datetime(2026, 10, 14, 5, tzinfo=timezone.utc))
    calls = []

    def handler(req):
        calls.append(req)
        if req.url.path == STATION_INFO:
            return envelope({"stationId": "fixture-plant", "timeZone": "UTC+07:00"})
        if req.url.path.endswith("/getMetricConfig"):
            return envelope({"groups": [{"code": "electricity_histogram"}, {"code": "work_status_pie"}]})
        if req.url.path.endswith("/timeSeriesData"):
            body = json.loads(req.content)
            assert body["timeGranularity"] == "2" and body["stationId"] == "fixture-plant"
            assert body["startDateTime"] == "2026-10-12 00:00:00"
            assert body["endDateTime"] == "2026-10-14 23:59:59"
            return envelope(energy())
        if req.url.path.endswith("/work-status-chart"):
            assert req.method == "GET" and dict(req.url.params) == {
                "stationId": "fixture-plant",
                "date": "2026-10-13",
            }
            return envelope([{"start": "00:00", "end": "01:30", "type": 5}])
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        result = await adapter.device_chart("fixture-inverter", "electricity_histogram", "2026-10-13", "week")
        assert result.end_day == "2026-10-14"
        await adapter.device_chart("fixture-inverter", "electricity_histogram", "2026-10-13", "week")
        assert sum(r.url.path.endswith("/timeSeriesData") for r in calls) == 1
        result = await adapter.device_chart("fixture-inverter", "work_status_pie", "2026-10-13")
        assert result.segments[0].state == "running"
        for group, day, period in [
            ("work_status_pie", "2026-10-13", "month"),
            ("electricity_histogram", "2026-10-15", "day"),
        ]:
            with pytest.raises(VendorError):
                await adapter.device_chart("fixture-inverter", group, day, period)
        with pytest.raises(VendorError):
            await adapter.read(
                "/web/sems/sems-plant/api/equipments/fixture-inverter/work-status-chart",
                params={"stationId": "foreign", "date": "2026-10-13"},
            )


def test_today_status_cannot_claim_future_time(monkeypatch):
    import solar_fleet.adapters.goodwe_device_charts as charts

    monkeypatch.setattr(charts, "utcnow", lambda: datetime(2026, 10, 12, 0, tzinfo=timezone.utc))
    with pytest.raises(VendorError):
        status([{"start": "00:00", "end": "08:00", "type": 5}])
    with pytest.raises(VendorError):
        parse_status([], serial="fixture", day="2026-10-13", zone="UTC+07:00")


@pytest.mark.parametrize("period", ["week", "month"])
async def test_energy_cache_range_expands_at_station_midnight(monkeypatch, period):
    import solar_fleet.adapters.goodwe_device_charts as charts

    current = datetime(2026, 10, 13, 16, 59, 59, tzinfo=timezone.utc)
    monkeypatch.setattr(charts, "utcnow", lambda: current)
    requests = []

    def handler(req):
        requests.append(req)
        if req.url.path == STATION_INFO:
            return envelope({"stationId": "fixture-plant", "timeZone": "UTC+07:00"})
        if req.url.path.endswith("/getMetricConfig"):
            return envelope({"groups": [{"code": "electricity_histogram"}]})
        if req.url.path.endswith("/timeSeriesData"):
            body = json.loads(req.content)
            data = energy()
            if body["endDateTime"].startswith("2026-10-14"):
                data["xAxis"].append({"xAxi": "2026-10-14"})
                for row in data["yAxis"]:
                    row["data"].append(0)
            return envelope(data)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        first = await adapter.device_chart("fixture-inverter", "electricity_histogram", "2026-10-13", period)
        assert first.end_day == "2026-10-13"
        current = datetime(2026, 10, 13, 17, 0, 1, tzinfo=timezone.utc)
        second = await adapter.device_chart("fixture-inverter", "electricity_histogram", "2026-10-13", period)
        assert second.end_day == "2026-10-14" and len(second.timestamps) == 3
        assert sum(r.url.path.endswith("/timeSeriesData") for r in requests) == 2


async def test_status_transport_rejects_post_even_with_correct_identity():
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(
                "/web/sems/sems-plant/api/equipments/fixture-inverter/work-status-chart",
                body={
                    "sn": "fixture-inverter",
                    "deviceType": "INVERTER",
                    "stationId": "fixture-plant",
                    "date": "2026-10-13",
                },
            )
