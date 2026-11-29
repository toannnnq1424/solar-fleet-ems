"""Explicit one-day SEMS+ reads using synthetic transports only; no live account."""

import asyncio
import json
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta

import httpx
import pytest

from solar_fleet.adapters import goodwe_station_history as history
from solar_fleet.adapters.goodwe_plus import (
    LOGIN,
    PHASE_ITEMS,
    POWER_CURVE,
    POWER_ITEMS,
    STATION_INFO,
    STATIONS,
    GoodWePlus,
)
from solar_fleet.domain import VendorError
from solar_fleet.station_history_contract import StationHistoryReport

STATION = "synthetic-station"
DAY = "2026-10-22"
NOW = datetime(2026, 10, 23, 12, tzinfo=UTC)
CONFIG = {"platform": "sems_plus", "region": "hk"}
CREDENTIALS = {"account": "history@example.invalid", "password": "synthetic-only", "vendor_terms_accepted": True}


def metadata(**changes):
    return {"stationId": STATION, "timeZone": "UTC+07:00", "timespan": -7,
            "chartMap": {"power_chart": ",".join(PHASE_ITEMS)}, **changes}


def curve(day=DAY):
    return {"dataList": [
        {"item": item, "unit": unit, "powerData": [
            {"tp": day + " 00:01:00", "power": None},
            {"tp": day + " 00:00:00", "power": value},
        ]}
        for item, unit, value in (
            ("pSystem", "kW", 0), ("pConsum", "kW", 2.5), ("pBat", "kW", -1),
            ("pGrid", "kW", 3.5), ("soc", "%", 41),
            ("pConsumPhA", "kW", 0), ("pConsumPhB", "kW", 1), ("pConsumPhC", "kW", 1.5),
            ("pPhAGrid", "kW", -1), ("pPhBGrid", "kW", 3), ("pPhCGrid", "kW", .5),
        )
    ]}


@pytest.fixture
def make_adapter(monkeypatch):
    monkeypatch.setattr(history, "utcnow", lambda: NOW)

    @asynccontextmanager
    async def build(*, info=None, data=None, on_request=None, budgets=None):
        calls = []

        async def handler(request):
            calls.append(request)
            if on_request is not None:
                intercepted = await on_request(request)
                if intercepted is not None:
                    return intercepted
            if request.url.path == STATION_INFO:
                payload = metadata() if info is None else info
            elif request.url.path == POWER_CURVE:
                payload = curve() if data is None else data
            elif request.url.path == LOGIN:
                payload = {"uid": "synthetic-user", "token": "synthetic-token"}
            elif request.url.path == STATIONS:
                payload = {"dataList": [{"id": STATION}]}
            else:
                raise AssertionError(request.url.path)
            return httpx.Response(200, json={"code": "00000", "data": payload})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = GoodWePlus(dict(CONFIG), dict(CREDENTIALS), client=client, budgets=budgets)
            adapter.access_token = {"uid": "synthetic-user", "token": "synthetic-token"}
            adapter.expires_at = time.monotonic() + 3600
            adapter.plant_ids = {STATION}
            adapter.device_routes = {"synthetic-device": (STATION, "INVERTER")}
            adapter.inventory_ready = True
            yield adapter, calls

    return build


async def test_single_completed_day_contract_units_signs_nulls_and_provenance(make_adapter):
    async with make_adapter() as (adapter, calls):
        result = await adapter.station_history(STATION, DAY)
        assert isinstance(result, StationHistoryReport)
        assert result.station_id == STATION and result.day == DAY
        assert result.source_timezone == "UTC+07:00"
        assert result.quality == "VENDOR_REPORTED" and result.control_eligible is False
        assert "GOODWE_SEMSPLUS_HK_HISTORY_20261010" in result.evidence_ids
        assert result.phase_curve_status == "REPORTED"
        assert result.power_curve[0].timestamp == "2026-10-21T17:00:00+00:00"
        assert result.power_curve[0].values == {
            "pv_w": 0, "load_w": 2500, "battery_w": 1000, "grid_w": -3500, "battery_soc": 41,
            "load_a_w": 0, "load_b_w": 1000, "load_c_w": 1500,
            "grid_a_w": 1000, "grid_b_w": -3000, "grid_c_w": -500,
        }
        assert all(value is None for value in result.power_curve[1].values.values())
        assert [request.url.path for request in calls] == [STATION_INFO, POWER_CURVE]
        info_request, power_request = calls
        assert info_request.method == "POST" and json.loads(info_request.content) == {}
        assert dict(info_request.url.params) == {"stationId": STATION}
        assert power_request.method == "POST" and not power_request.url.query
        assert json.loads(power_request.content) == {
            "stationId": STATION, "items": [*POWER_ITEMS, *PHASE_ITEMS], "timeScale": 1,
            "timeZone": -7, "startTime": DAY + " 00:00:00", "endTime": DAY + " 23:59:59",
        }
        assert adapter.info_cache == {} and adapter.curve_cache == {}


async def test_repeated_explicit_reads_do_not_reuse_or_mutate_current_curve_cache(make_adapter):
    async with make_adapter() as (adapter, calls):
        info_cache, curve_cache = {STATION: (0, {"stationId": "foreign"})}, {STATION: ("sentinel",)}
        adapter.info_cache, adapter.curve_cache = info_cache, curve_cache
        first = await adapter.station_history(STATION, DAY)
        first.power_curve[0].values["pv_w"] = 999
        second = await adapter.station_history(STATION, DAY)
        assert second.power_curve[0].values["pv_w"] == 0
        assert len(calls) == 4
        assert adapter.info_cache is info_cache and adapter.curve_cache is curve_cache
        assert curve_cache == {STATION: ("sentinel",)}


async def test_today_trend_reads_pv_only_with_vendor_clock_and_unit(make_adapter):
    timestamp = NOW - timedelta(hours=19)
    today = "2026-10-23"
    raw = {"dataList": [{"item": "pSystem", "unit": "kW", "powerData": [
        {"tp": today + " 00:00:00", "power": 0},
        {"tp": today + " 09:15:00", "power": 2.5},
        {"tp": today + " 23:00:00", "power": 999},
    ]}]}
    async with make_adapter(data=raw) as (adapter, calls):
        result = await adapter.read_station_trend(STATION, timestamp, NOW)
        assert result.station_id == STATION and result.scale == "W"
        assert [point.value for point in result.points] == [0, 2500]
        assert result.points[0].timestamp == timestamp
        assert [request.url.path for request in calls] == [STATION_INFO, POWER_CURVE]
        assert json.loads(calls[-1].content)["items"] == ["pSystem"]


@pytest.mark.parametrize("day", [None, True, 20261022, [], "", "20261022", "2026-1-01",
                                      "2026-02-30", "2026-10-22T00:00:00", " 2026-10-22", "private-input"])
async def test_invalid_day_has_zero_outbound_and_fixed_error(make_adapter, day):
    async with make_adapter() as (adapter, calls):
        with pytest.raises(VendorError) as error:
            await adapter.station_history(STATION, day)
        assert str(error.value) == "station_history_day_invalid"
        assert not calls


@pytest.mark.parametrize("station", [None, True, [], {}, "", " ", "x" * 201, "foreign"])
async def test_invalid_or_undiscovered_station_has_zero_outbound(make_adapter, station):
    async with make_adapter() as (adapter, calls):
        with pytest.raises(VendorError):
            await adapter.station_history(station, DAY)
        assert not calls


async def test_incomplete_discovery_has_zero_outbound(make_adapter):
    async with make_adapter() as (adapter, calls):
        adapter.inventory_ready = False
        with pytest.raises(VendorError, match="^station_discovery_required$"):
            await adapter.station_history(STATION, DAY)
        assert not calls


@pytest.mark.parametrize("day,allowed", [("2026-09-22", True), (DAY, True), ("2026-09-21", False),
                                            ("2026-10-23", False), ("2026-10-24", False)])
async def test_last_31_completed_station_local_days(make_adapter, day, allowed):
    async with make_adapter(data=curve(day)) as (adapter, calls):
        if allowed:
            result = await adapter.station_history(STATION, day)
            assert result.day == day
        else:
            with pytest.raises(VendorError, match="^station_history_day_out_of_range$"):
                await adapter.station_history(STATION, day)
        assert len(calls) == (2 if allowed else 1)


@pytest.mark.parametrize("now,zone,timespan,day,allowed", [
    (datetime(2026, 10, 23, 20, tzinfo=UTC), "UTC+07:00", -7, "2026-10-23", True),
    (datetime(2026, 10, 23, 1, tzinfo=UTC), "UTC-07:00", 7, "2026-10-22", False),
    (datetime(2026, 10, 23, 1, tzinfo=UTC), "UTC-07:00", 7, "2026-10-21", True),
])
async def test_date_bounds_use_station_date_not_utc(make_adapter, monkeypatch, now, zone, timespan, day, allowed):
    monkeypatch.setattr(history, "utcnow", lambda: now)
    async with make_adapter(info=metadata(timeZone=zone, timespan=timespan), data=curve(day)) as (adapter, calls):
        if allowed:
            assert (await adapter.station_history(STATION, day)).day == day
        else:
            with pytest.raises(VendorError, match="^station_history_day_out_of_range$"):
                await adapter.station_history(STATION, day)
        assert len(calls) == (2 if allowed else 1)


@pytest.mark.parametrize("zone", [None, "", True, [], "private-invalid-zone", "UTC+14:01", "UTC+07:99", "x" * 101])
async def test_missing_or_invalid_explicit_zone_refuses_before_curve(make_adapter, zone):
    async with make_adapter(info=metadata(timeZone=zone)) as (adapter, calls):
        with pytest.raises(VendorError, match="^station_history_timezone_unavailable$"):
            await adapter.station_history(STATION, DAY)
        assert [request.url.path for request in calls] == [STATION_INFO]


@pytest.mark.parametrize("timespan", [None, True, False, "-7", "private-offset", [], {}, -15, 15, 7, -7.001])
async def test_timespan_is_finite_numeric_not_bool_and_matches_zone(make_adapter, timespan):
    async with make_adapter(info=metadata(timespan=timespan)) as (adapter, calls):
        with pytest.raises(VendorError, match="^station_history_timezone_unavailable$"):
            await adapter.station_history(STATION, DAY)
        assert [request.url.path for request in calls] == [STATION_INFO]


@pytest.mark.parametrize("timespan", [float("nan"), float("inf"), float("-inf"), 10**1000])
async def test_nonfinite_or_overflowing_timespan_is_fixed_error(make_adapter, monkeypatch, timespan):
    async with make_adapter() as (adapter, calls):
        async def read(path, **kwargs):
            assert path == STATION_INFO
            return metadata(timespan=timespan)
        monkeypatch.setattr(adapter, "read", read)
        with pytest.raises(VendorError, match="^station_history_timezone_unavailable$"):
            await adapter.station_history(STATION, DAY)
        assert not calls


@pytest.mark.parametrize("now,day,timespan", [
    (datetime(2026, 3, 15, 12, tzinfo=UTC), "2026-03-08", 4),  # requested DST transition
    (datetime(2026, 3, 15, 12, tzinfo=UTC), "2026-03-01", 4),  # historical offset differs
    (datetime(2026, 3, 8, 5, tzinfo=UTC), "2026-03-07", 5),  # current day transition still ahead
    (datetime(2026, 11, 2, 12, tzinfo=UTC), "2026-11-01", 5),  # requested overlap
])
async def test_dst_transition_or_offset_mismatch_refuses_before_curve(make_adapter, monkeypatch, now, day, timespan):
    monkeypatch.setattr(history, "utcnow", lambda: now)
    async with make_adapter(info=metadata(timeZone="America/New_York", timespan=timespan)) as (adapter, calls):
        with pytest.raises(VendorError, match="^station_history_timezone_unavailable$"):
            await adapter.station_history(STATION, day)
        assert [request.url.path for request in calls] == [STATION_INFO]


@pytest.mark.parametrize("zone,timespan", [("Asia/Ho_Chi_Minh", -7), ("Asia/Kathmandu", -5.75), ("UTC", 0)])
async def test_explicit_iana_and_fractional_offsets(make_adapter, zone, timespan):
    async with make_adapter(info=metadata(timeZone=zone, timespan=timespan)) as (adapter, calls):
        result = await adapter.station_history(STATION, DAY)
        assert result.source_timezone == zone
        assert json.loads(calls[-1].content)["timeZone"] == timespan


@pytest.mark.parametrize("info", [[], {}, {"stationId": "private-foreign-station"}, metadata(stationId=None)])
async def test_info_must_report_exact_station_identity(make_adapter, info):
    async with make_adapter(info=info) as (adapter, calls):
        with pytest.raises(VendorError, match="^vendor_station_identity_invalid$"):
            await adapter.station_history(STATION, DAY)
        assert [request.url.path for request in calls] == [STATION_INFO]


@pytest.mark.parametrize("problem", ["unit", "duplicate_item", "duplicate_time", "other_day", "offset",
                                         "malformed_list", "malformed_point", "foreign", "foreign_item", "oversize"])
async def test_malformed_or_foreign_core_is_fixed_error(make_adapter, problem):
    data = curve()
    item = data["dataList"][0]
    if problem == "unit":
        item["unit"] = "W"
    elif problem == "duplicate_item":
        data["dataList"].append(item)
    elif problem == "duplicate_time":
        item["powerData"].append(item["powerData"][0])
    elif problem == "other_day":
        item["powerData"][0]["tp"] = "2026-10-21 00:01:00"
    elif problem == "offset":
        item["powerData"][0]["tp"] = DAY + "T12:01:00+08:00"
    elif problem == "malformed_list":
        data["dataList"] = "private-invalid-list"
    elif problem == "malformed_point":
        item["powerData"][0] = {"tp": "private-invalid-clock", "power": 1}
    elif problem == "foreign":
        data["stationId"] = "private-foreign-station"
    elif problem == "foreign_item":
        item["stationId"] = "private-foreign-station"
    elif problem == "oversize":
        item["powerData"] *= 751
    async with make_adapter(data=data) as (adapter, calls):
        with pytest.raises(VendorError, match="^vendor_invalid_station_history$"):
            await adapter.station_history(STATION, DAY)
        assert len(calls) == 2


@pytest.mark.parametrize("problem", ["unit", "duplicate", "clock", "offset", "oversize"])
async def test_bad_optional_phase_preserves_core(make_adapter, problem):
    data = curve()
    phase = data["dataList"][5]
    if problem == "unit":
        phase["unit"] = "W"
    elif problem == "duplicate":
        data["dataList"].append(phase)
    elif problem == "clock":
        phase["powerData"][0]["tp"] = "private-invalid-clock"
    elif problem == "offset":
        phase["powerData"][0]["tp"] = DAY + "T12:01:00+08:00"
    elif problem == "oversize":
        phase["powerData"] *= 751
    async with make_adapter(data=data) as (adapter, _):
        result = await adapter.station_history(STATION, DAY)
        assert result.phase_curve_status == "UNAVAILABLE"
        assert len(result.power_curve) == 2
        assert set(result.power_curve[0].values) == {item[0] for item in POWER_ITEMS.values()}


@pytest.mark.parametrize("advertised,expected", [("", "UNAVAILABLE"), ("pConsumPhB", "REPORTED"),
                                                   ("pConsumPhB,private-unknown", "REPORTED")])
async def test_only_allowlisted_advertised_phases_requested(make_adapter, advertised, expected):
    async with make_adapter(info=metadata(chartMap={"power_chart": advertised})) as (adapter, calls):
        result = await adapter.station_history(STATION, DAY)
        assert result.phase_curve_status == expected
        items = json.loads(calls[-1].content)["items"]
        assert items == [*POWER_ITEMS, *(["pConsumPhB"] if advertised else [])]
        assert "load_a_w" not in result.power_curve[0].values


async def test_empty_history_and_empty_advertised_phase_are_honest(make_adapter):
    async with make_adapter(data={"dataList": []}) as (adapter, _):
        result = await adapter.station_history(STATION, DAY)
        assert result.power_curve == [] and result.phase_curve_status == "EMPTY"
    data = curve()
    data["dataList"] = data["dataList"][:5]
    async with make_adapter(data=data) as (adapter, _):
        result = await adapter.station_history(STATION, DAY)
        assert result.phase_curve_status == "EMPTY" and len(result.power_curve) == 2


async def test_curve_bound_is_1500_ordered_instants(make_adapter):
    start = datetime.fromisoformat(DAY)
    for count in (1500, 1501):
        data = {"dataList": [{"item": "pSystem", "unit": "kW", "powerData": [
            {"tp": (start + timedelta(seconds=i)).isoformat(), "power": 1} for i in range(count)
        ]}]}
        async with make_adapter(data=data) as (adapter, _):
            if count == 1500:
                assert len((await adapter.station_history(STATION, DAY)).power_curve) == 1500
            else:
                with pytest.raises(VendorError, match="^vendor_invalid_station_history$"):
                    await adapter.station_history(STATION, DAY)


async def test_series_envelope_is_bounded_before_decoding(make_adapter, monkeypatch):
    def unexpected_decode(*args, **kwargs):
        raise AssertionError("oversized envelope reached decoder")

    monkeypatch.setattr("solar_fleet.adapters.goodwe_plus.station_power_curves", unexpected_decode)
    data = {"dataList": [{"item": "unknown", "powerData": []}] * (history.MAX_SERIES + 1)}
    async with make_adapter(data=data) as (adapter, _):
        with pytest.raises(VendorError, match="^vendor_invalid_station_history$"):
            await adapter.station_history(STATION, DAY)


def test_unrequested_point_arrays_are_not_iterated():
    from solar_fleet.vendor_clock import monitoring_zone

    class UninspectedPoints(list):
        def __iter__(self):
            raise AssertionError("unrequested points were inspected")

    data = curve()
    for key in ("unknown", "pConsumPhA"):
        data["dataList"].append({"item": key, "powerData": UninspectedPoints([None] * 1501)})
    points, status = history.curve_points(data, STATION, DAY, "UTC+07:00", monitoring_zone("UTC+07:00"), {})
    assert len(points) == 2 and status == "UNAVAILABLE"


def test_oversized_optional_phase_is_not_iterated_and_keeps_core():
    from solar_fleet.vendor_clock import monitoring_zone

    class UninspectedPoints(list):
        def __iter__(self):
            raise AssertionError("oversized optional points were inspected")

    data = curve()
    data["dataList"][5]["powerData"] = UninspectedPoints([None] * 1501)
    points, status = history.curve_points(data, STATION, DAY, "UTC+07:00", monitoring_zone("UTC+07:00"), PHASE_ITEMS)
    assert len(points) == 2 and status == "UNAVAILABLE"
    assert set(points[0].values) == {item[0] for item in POWER_ITEMS.values()}


def change_context(adapter, change):
    if change == "plants_container":
        adapter.plant_ids = set(adapter.plant_ids)
    elif change == "routes_container":
        adapter.device_routes = dict(adapter.device_routes)
    elif change == "route_value":
        adapter.device_routes["synthetic-device"] = ("foreign-station", "INVERTER")
    elif change == "station_removed":
        adapter.plant_ids.clear()
    elif change == "inventory_ready":
        adapter.inventory_ready = False
    elif change == "credentials_container":
        adapter.credentials = dict(adapter.credentials)
    elif change == "credentials_value":
        adapter.credentials["account"] = "another@example.invalid"
    elif change == "integration_container":
        adapter.integration = dict(adapter.integration)
    elif change == "integration_value":
        adapter.integration["region"] = "eu"
    elif change == "gateway":
        adapter.gateway = "https://eu-gateway.semsportal.com"


@pytest.mark.parametrize("path", [STATION_INFO, POWER_CURVE])
@pytest.mark.parametrize("change", ["plants_container", "routes_container", "route_value", "station_removed",
                                        "inventory_ready", "credentials_container", "credentials_value",
                                        "integration_container", "integration_value", "gateway"])
async def test_discovery_context_rechecked_after_every_read(make_adapter, path, change):
    async def on_request(request):
        if request.url.path == path:
            change_context(adapter, change)
    async with make_adapter(on_request=on_request) as (adapter, calls):
        with pytest.raises(VendorError, match="^vendor_station_identity_invalid$"):
            await adapter.station_history(STATION, DAY)
        assert len(calls) == (1 if path == STATION_INFO else 2)


async def test_rediscovery_aba_identical_contents_still_refuses_late_response(make_adapter):
    async def on_request(request):
        if request.url.path == POWER_CURVE:
            old_plants, old_routes = adapter.plant_ids, adapter.device_routes
            # Complete a staged rediscovery while the original response waits:
            # A -> empty inventory -> equivalent A with different containers.
            adapter.inventory_ready = False
            adapter.plant_ids, adapter.device_routes = set(), {}
            adapter.plant_ids = set(old_plants)
            adapter.device_routes = dict(old_routes)
            adapter.inventory_ready = True
            assert adapter.plant_ids == old_plants and adapter.device_routes == old_routes
    async with make_adapter(on_request=on_request) as (adapter, _):
        with pytest.raises(VendorError, match="^vendor_station_identity_invalid$"):
            await adapter.station_history(STATION, DAY)


@pytest.mark.parametrize("wait_at", ["auth", "io", "budget"])
async def test_queued_context_revocation_has_zero_outbound(make_adapter, monkeypatch, wait_at):
    reached, release = asyncio.Event(), asyncio.Event()

    class PausedBudget:
        async def acquire(self, *args):
            reached.set()
            await release.wait()

    async with make_adapter(budgets=PausedBudget() if wait_at == "budget" else None) as (adapter, calls):
        if wait_at == "auth":
            async def authenticate():
                reached.set()
                await release.wait()
                return adapter.access_token
            monkeypatch.setattr(adapter, "authenticate", authenticate)
        if wait_at == "io":
            await adapter.io_lock.acquire()
        task = asyncio.create_task(adapter.station_history(STATION, DAY))
        try:
            if wait_at == "io":
                await asyncio.sleep(0)
            else:
                await asyncio.wait_for(reached.wait(), timeout=2)
            change_context(adapter, "routes_container")
            release.set()
            if wait_at == "io":
                adapter.io_lock.release()
            with pytest.raises(VendorError, match="^vendor_station_identity_invalid$"):
                await task
            assert not calls
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)


async def test_nested_rediscovery_rejection_restores_transport_guard(make_adapter):
    async def on_request(request):
        if request.url.path == STATION_INFO and len(calls) == 1:
            change_context(adapter, "plants_container")
    async with make_adapter(on_request=on_request) as (adapter, calls):
        with pytest.raises(VendorError):
            await adapter.station_history(STATION, DAY)
        result = await adapter.station_history(STATION, DAY)
        assert result.day == DAY and len(calls) == 3


async def test_queued_curve_context_revocation_sends_no_curve(make_adapter):
    reached, release = asyncio.Event(), asyncio.Event()

    class CurveBudget:
        count = 0

        async def acquire(self, *args):
            self.count += 1
            if self.count == 2:
                reached.set()
                await release.wait()

    async with make_adapter(budgets=CurveBudget()) as (adapter, calls):
        task = asyncio.create_task(adapter.station_history(STATION, DAY))
        try:
            await asyncio.wait_for(reached.wait(), timeout=2)
            change_context(adapter, "route_value")
            release.set()
            with pytest.raises(VendorError, match="^vendor_station_identity_invalid$"):
                await task
            assert [request.url.path for request in calls] == [STATION_INFO]
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)


async def test_waiting_at_midnight_cannot_escape_completed_day_bound(make_adapter, monkeypatch):
    now = [NOW]
    monkeypatch.setattr(history, "utcnow", lambda: now[0])

    class MidnightBudget:
        count = 0

        async def acquire(self, *args):
            self.count += 1
            if self.count == 2:
                now[0] += timedelta(days=1)

    async with make_adapter(budgets=MidnightBudget()) as (adapter, calls):
        with pytest.raises(VendorError, match="^station_history_day_out_of_range$"):
            await adapter.station_history(STATION, "2026-09-22")
        assert [request.url.path for request in calls] == [STATION_INFO]


@pytest.mark.parametrize("status,code,error", [
    (429, "00000", "vendor_rate_limited"),
    (403, "00000", "vendor_auth_or_permission_denied"),
    (200, "private-vendor-error", "goodwe_plus_request_rejected"),
])
async def test_vendor_refusal_propagates_without_retry_or_extra_endpoints(make_adapter, status, code, error):
    async def on_request(request):
        if request.url.path == POWER_CURVE:
            return httpx.Response(status, json={"code": code, "description": "private-customer-payload"})
    async with make_adapter(on_request=on_request) as (adapter, calls):
        with pytest.raises(VendorError) as caught:
            await adapter.station_history(STATION, DAY)
        assert str(caught.value) == error
        assert [request.url.path for request in calls] == [STATION_INFO, POWER_CURVE]


async def test_outer_service_guard_is_composed(make_adapter):
    from solar_fleet.transport_guard import guarded_read

    allowed = True

    def check():
        if not allowed:
            raise VendorError("synthetic_authority_revoked")

    async def on_request(request):
        nonlocal allowed
        if request.url.path == STATION_INFO:
            allowed = False

    async with make_adapter(on_request=on_request) as (adapter, calls):
        with pytest.raises(VendorError, match="^synthetic_authority_revoked$"):
            await guarded_read(check, adapter.station_history, STATION, DAY)
        assert [request.url.path for request in calls] == [STATION_INFO]
