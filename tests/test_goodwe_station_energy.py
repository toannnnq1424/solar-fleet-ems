"""Synthetic statistics contracts; no vendor sessions, production DB or hardware."""

import json
from datetime import UTC, datetime

import httpx
import pytest
from pydantic import ValidationError
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_plus import (
    ENERGY_ITEMS,
    FLOW,
    INVERTER_WIRING,
    LOGIN,
    POWER_CURVE,
    STATION_INFO,
    STATION_PAGE,
    STATISTICS,
    GoodWePlus,
    energy_rows,
    period_energy,
)
from solar_fleet.domain import VendorError
from solar_fleet.integration import ReportedEnergy, StationReport

NEW_ENERGIES = {
    "proCharStats": ("charge_kwh", 0.0),
    "proDischarStats": ("discharge_kwh", 2.5),
    "proSelfConsumStats": ("self_use_kwh", 4.0),
}


def extended_reply(req):
    if req.url.path != STATISTICS:
        return reply(req)
    body = json.loads(req.content)
    bucket = body["endTime"][:{"day": 10, "month": 7, "year": 4}[body["dimension"]]]
    return envelope({
        "proSelfConsumRate": 37.0, "contributionRate": 51.0,
        # Conflicting flat values must never overwrite unit-bearing dated rows.
        "proChar": 91.0, "proSelfConsum": 92.0, "production": 93.0,
        "dataList": [
            {"item": item, "unit": "kWh", "statisticsList": [{"date": bucket, "val": value}]}
            for item, value in (("proSystemTotalStats", 10.0),
                                *((key, value) for key, (_, value) in NEW_ENERGIES.items()))
        ],
    })


async def test_seven_item_request_all_periods_daily_without_extra_reads():
    calls = []

    def handler(req):
        calls.append(req)
        if req.url.path == FLOW:
            payload = json.loads(reply(req).content)["data"]
            payload["flows"] = {"pGrid": ["pConsum", "pBat", "pBat", "pAc"], "pAc": ["pConsum"]}
            return envelope(payload)
        return extended_reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    stats = [json.loads(call.content) for call in calls if call.url.path == STATISTICS]
    assert len(stats) == 4
    assert all(set(body["items"]) == set(ENERGY_ITEMS) and len(body["items"]) == 7 for body in stats)
    assert all(body["stationId"] == "fixture-plant" and body["isReport"] is False for body in stats)
    assert set(report.periods) == {"today", "month", "year"}
    assert report.unavailable_periods == []
    assert [link.model_dump() for link in report.flow_links] == [
        {"source": "grid", "target": "load"}, {"source": "grid", "target": "battery"},
    ]
    assert sum(call.url.path == FLOW for call in calls) == 1
    for period in report.periods.values():
        for field, value in NEW_ENERGIES.values():
            assert getattr(period, field) == value
        assert period.generation_kwh == 10.0
        assert period.self_use_percent == 37.0  # deliberately differs from 4 / 10
        assert period.contribution_percent == 51.0
        assert period.consumption_kwh is None and period.import_kwh is None
    assert report.daily_energy_status == "REPORTED"
    assert len(report.daily_energy) == 1
    assert report.daily_energy[0].start_date == "2026-10-08"
    assert report.daily_energy[0].charge_kwh == 0.0
    assert report.daily_energy[0].self_use_kwh == 4.0
    # Range-wide summary rates must not be assigned to every day.
    assert report.daily_energy[0].self_use_percent is None
    assert report.daily_energy[0].contribution_percent is None


@pytest.mark.parametrize("item", list(NEW_ENERGIES))
@pytest.mark.parametrize("dimension,bucket", [("day", "2026-10-08"), ("month", "2026-10"), ("year", "2026")])
def test_new_energy_items_accept_one_dated_bucket_and_require_unique_kwh(item, dimension, bucket):
    field, _ = NEW_ENERGIES[item]
    row = {"item": item, "unit": "kWh", "statisticsList": [{"date": bucket, "val": "0"}]}
    data = {"dataList": [row]}
    result = period_energy(data, "2026-01-01", "2026-10-08", dimension)
    assert getattr(result, field) == 0.0
    row["unit"] = "Wh"
    with pytest.raises(VendorError, match="vendor_invalid_statistics"):
        period_energy(data, "2026-01-01", "2026-10-08", dimension)
    row["unit"] = "kWh"
    data["dataList"].append(row.copy())
    with pytest.raises(VendorError, match="vendor_invalid_statistics"):
        period_energy(data, "2026-01-01", "2026-10-08", dimension)


@pytest.mark.parametrize("bad", [None, True, -1, "NaN", "Infinity", {}, [], ""])
def test_invalid_new_energy_values_remain_missing(bad):
    data = {"dataList": [
        {"item": item, "unit": "kWh", "statisticsList": [{"date": "2026-10-08", "val": bad}]}
        for item in NEW_ENERGIES
    ]}
    for result in (period_energy(data, "2026-10-08", "2026-10-08", "day"),
                   *energy_rows(data, "2026-10-01", "2026-10-08")):
        assert all(getattr(result, field) is None for field, _ in NEW_ENERGIES.values())


@pytest.mark.parametrize("value,expected", [(0, 0.0), (100, 100.0), ("50.5", 50.5), (101, None),
                                           (-1, None), (True, None), ("NaN", None), (None, None)])
def test_rates_are_bounded_reported_percentages(value, expected):
    result = period_energy({"dataList": [], "proSelfConsumRate": value, "contributionRate": value},
                           "2026-10-01", "2026-10-08", "month")
    assert result.self_use_percent == result.contribution_percent == expected


@pytest.mark.parametrize("clock", ["2026-10-08", "20261008", "2026-W41-4T10:00:00",
                                   "2026-10-08X10:00:00", "2026-02-29T10:00:00", None, 1791424800])
async def test_invalid_or_date_only_clock_never_manufactures_midnight_or_uses_host_date(clock):
    stats = []

    def handler(req):
        if req.url.path == FLOW:
            return envelope({"pSystem": 1.0, "refreshTime": clock})
        if req.url.path == STATISTICS:
            stats.append(req)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    assert report.power == {"pv_w": 1000.0}
    assert report.source_clock is None and report.periods == {}
    assert report.calendar_day is None
    assert report.unavailable_periods == ["today", "month", "year"]
    assert report.daily_energy_status == "UNAVAILABLE" and stats == []


@pytest.mark.parametrize("clock,timespan", [
    (None, -7), ("2026-11-28T22:55:00", -7), ("2026-11-28T22:55:00", 7),
])
async def test_station_calendar_uses_explicit_hk_zone_independently_of_flow(monkeypatch, clock, timespan):
    monkeypatch.setattr("solar_fleet.adapters.goodwe_plus.utcnow",
                        lambda: datetime(2026, 11, 28, 18, 30, tzinfo=UTC))
    stats, curves = [], []

    def handler(req):
        if req.url.path == FLOW:
            return envelope({"pSystem": 0, "refreshTime": clock})
        if req.url.path == STATION_INFO:
            assert req.url.params["stationId"] == "fixture-plant" and json.loads(req.content) == {}
            return envelope({"stationId": "fixture-plant", "timeZone": "Asia/Ho_Chi_Minh", "timespan": timespan})
        if req.url.path == POWER_CURVE:
            curves.append(json.loads(req.content))
            return envelope({"dataList": [{"item": "pSystem", "unit": "kW",
                                          "powerData": [{"tp": "2026-11-29 00:05:00", "power": 0}]}]})
        if req.url.path == STATISTICS:
            stats.append(json.loads(req.content))
        return extended_reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")

    assert report.source_clock == clock and report.power == {"pv_w": 0}
    assert report.source_timezone == "Asia/Ho_Chi_Minh" and report.calendar_day == "2026-11-29"
    assert [(body["dimension"], body["startTime"]) for body in stats] == [
        ("day", "2026-11-29 00:00:00"), ("month", "2026-11-01 00:00:00"),
        ("year", "2026-01-01 00:00:00"), ("day", "2026-11-01 00:00:00"),
    ]
    assert all(body["endTime"] == "2026-11-29 23:59:59" and "timeZone" not in body for body in stats)
    assert report.periods["today"].generation_kwh == 10
    assert report.daily_energy[0].start_date == "2026-11-29"
    assert "GOODWE_SEMSPLUS_HK_HISTORY_20261010" in report.evidence_ids
    if timespan == -7:
        assert [(body["startTime"], body["endTime"], body["timeZone"]) for body in curves] == [
            ("2026-11-29 00:00:00", "2026-11-29 23:59:59", -7),
        ]
        assert report.power_curve[0].timestamp == "2026-11-28T17:05:00+00:00"
        assert report.power_curve[0].values == {"pv_w": 0}
    else:
        assert not curves and report.power_curve_status == "UNAVAILABLE"


@pytest.mark.parametrize("region,info", [
    ("hk", {"stationId": "other", "timeZone": "UTC+07:00"}),
    ("hk", {"stationId": "fixture-plant", "timeZone": "unknown/zone"}),
    ("hk", {"stationId": "fixture-plant"}),
    ("eu", {"stationId": "fixture-plant", "timeZone": "UTC+07:00"}),
])
async def test_unqualified_detail_cannot_use_directory_zone_for_current_calendar(region, info):
    def handler(req):
        if req.url.path == LOGIN:
            return envelope({"uid": "fixture-user", "token": "fixture-token"})
        if req.url.path == FLOW:
            return envelope({"pSystem": 1})
        if req.url.path == STATION_PAGE:
            return envelope({"dataList": [{"id": "fixture-plant", "timeZone": "UTC+07:00"}]})
        if req.url.path == STATION_INFO:
            return envelope(info)
        assert req.url.path not in (STATISTICS, POWER_CURVE)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus({**CONFIG, "region": region}, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    assert report.power == {"pv_w": 1000} and report.source_clock is None
    assert report.calendar_day is None and report.periods == {}
    assert report.unavailable_periods == ["today", "month", "year"]


@pytest.mark.parametrize("clock", ["2026-01-01T00:15:00+14:00", "2026-01-01 00:15:00",
                                   "2026-01-01T00:15:00.123Z"])
async def test_vendor_clock_is_verbatim_and_calendar_does_not_shift_to_utc(clock):
    bodies = []

    def handler(req):
        if req.url.path == FLOW:
            return envelope({"refreshTime": clock})
        if req.url.path == STATISTICS:
            bodies.append(json.loads(req.content))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    assert report.source_clock == clock
    assert report.calendar_day is None
    assert len(bodies) == 4
    assert all(body["startTime"] == "2026-01-01 00:00:00" for body in bodies)
    assert all(body["endTime"] == "2026-01-01 23:59:59" for body in bodies)
    assert all("timeZone" not in body for body in bodies)


@pytest.mark.parametrize("broken", [None, {}, {"dataList": None}, {"dataList": [None]},
                                     {"dataList": [{"item": "proCharStats", "unit": "kWh"}]}])
async def test_malformed_optional_statistics_preserves_flow_and_marks_unavailable(broken):
    def handler(req):
        return envelope(broken) if req.url.path == STATISTICS else reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    assert report.power["load_w"] == 1200
    assert report.periods == {} and report.unavailable_periods == ["today", "month", "year"]
    assert report.daily_energy_status == "UNAVAILABLE"


async def test_empty_statistics_differs_from_unavailable_and_no_allocation_is_inferred():
    def handler(req):
        if req.url.path == STATISTICS:
            return envelope({"dataList": [], "production": 100, "proSelfConsum": 50,
                             "proPurchaseLoad": 30, "proPvStoreContribution": 70})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        report = await adapter.station_report("fixture-plant")
    assert report.periods == {} and report.daily_energy == []
    assert report.daily_energy_status == "EMPTY"
    assert report.unavailable_periods == ["today", "month", "year"]
    assert "proPurchaseLoad" not in report.model_dump_json()


@pytest.mark.parametrize("status", [401, 403, 429, 500])
async def test_fatal_statistics_errors_stop_followup_calls(status):
    count = 0

    def handler(req):
        nonlocal count
        if req.url.path == STATISTICS:
            count += 1
            return httpx.Response(status)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        with pytest.raises(VendorError):
            await adapter.station_report("fixture-plant")
    assert count == 1


@pytest.mark.parametrize("field", ["charge_kwh", "discharge_kwh", "self_use_kwh",
                                    "self_use_percent", "contribution_percent"])
@pytest.mark.parametrize("bad", [-1.0, float("inf"), float("nan"), True, "2.5"])
def test_shared_persisted_contract_rejects_bad_extended_values(field, bad):
    with pytest.raises(ValidationError):
        ReportedEnergy(start_date="2026-10-08", end_date="2026-10-08", **{field: bad})


@pytest.mark.parametrize("start,end", [("2026-10-09", "2026-10-08"), ("2026-02-29", "2026-03-01"),
                                       ("20261008", "2026-10-08")])
def test_persisted_period_calendar_bounds_are_validated(start, end):
    with pytest.raises(ValidationError):
        StationReport(station_id="synthetic", periods={"today": {"start_date": start, "end_date": end}})


def test_older_reports_remain_readable_without_claiming_request_status():
    report = StationReport(station_id="synthetic", periods={"today": {
        "start_date": "2026-10-08", "end_date": "2026-10-08", "generation_kwh": 1.0}})
    assert report.periods["today"].charge_kwh is None
    assert report.daily_energy_status is None
    assert report.flow_links is None


async def test_station_status_remains_bound_to_directory_receipt():
    calls = []

    def handle(req):
        calls.append(req.url.path)
        if req.url.path == STATION_PAGE:
            return envelope({"dataList": [{"id": "fixture-plant", "status": 1},
                                          {"id": "unrelated", "status": 0}]})
        if req.url.path.endswith("/basic/info"):
            return envelope({"stationId": "fixture-plant", "status": 0})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        first = await adapter.station_report("fixture-plant")
        second = await adapter.station_report("fixture-plant")
        assert first.operating_status.state == "WORKING"
        assert first.operating_status == second.operating_status
        assert list(adapter.station_operating_statuses) == ["fixture-plant"]
        assert calls.count(STATION_PAGE) == 1
        assert StationReport.model_validate(first.model_dump(mode="json")) == first


async def test_iv_status_binds_target_and_excludes_unqualified_rows():
    calls = []
    rows = [{"inverterSN": "fixture-inverter", "status": 0, "modifyBy": "PRIVATE"}]

    def handle(req):
        if req.url.path != INVERTER_WIRING:
            return reply(req)
        calls.append(json.loads(req.content))
        return envelope({"list": rows, "total": len(rows)})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        adapter.inventory_ready = True
        with pytest.raises(VendorError, match="device_discovery_required"):
            await adapter.inverter_wiring_status("foreign")
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(INVERTER_WIRING, body={"inverterSN": "fixture-inverter"})
        assert not calls
        result = await adapter.inverter_wiring_status("fixture-inverter")
        assert result.model_dump() == {"serial": "fixture-inverter", "state": "NOT_CONFIGURED"}
        assert calls == [{"inverterSN": "fixture-inverter", "status": "0", "pageIndex": 1, "pageSize": 10}]
        rows[0]["inverterSN"] = "fixture-inverter-sibling"
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.inverter_wiring_status("fixture-inverter")
