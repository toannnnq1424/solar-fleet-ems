"""Synthetic bounded device chart contracts; no live account or network."""

import copy
import json
from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_device_charts import parse_chart
from solar_fleet.adapters.goodwe_plus import STATION_INFO, GoodWePlus
from solar_fleet.controller import entity_id
from solar_fleet.device_charts import DeviceChartCatalog, DeviceChartGroup
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.vendor_clock import monitoring_zone


def payload(day="2026-10-13"):
    return {
        "xAxis": [{"xAxi": day + " 00:00:00"}, {"xAxi": day + " 00:05:00"}, {"xAxi": day + " 00:10:00"}],
        "yAxis": [
            {"code": "MPPT-1:Ppv", "alias": "Power", "unit": "kW", "data": [0, None, 2.5]},
            {"code": "MPPT-1:Ipv", "unit": "A", "data": [0, None, 4]},
            {"code": "MPPT-1:Vpv", "unit": "V", "data": [0, None, 600]},
        ],
    }


def parse(data):
    return parse_chart(
        data, serial="fixture-inverter", group="mppt_curve", day="2026-10-13", zone="UTC+07:00"
    )


def test_native_chart_keeps_units_missing_zero_source_clock_and_no_control():
    chart = parse(payload())
    assert chart.timestamps[0] == "2026-10-12T17:00:00+00:00"
    assert chart.series[0].values == [0, None, 2.5]
    assert [s.unit for s in chart.series] == ["kW", "A", "V"]
    assert chart.quality == "VENDOR_REPORTED" and chart.control_eligible is False
    assert chart.received_at and chart.received_at != chart.timestamps[0]


def test_observed_extrema_keep_signed_zero_first_tie_and_no_phantom_samples():
    native = payload()
    native["yAxis"] = [
        {"code": "pAc", "unit": "kW", "data": [0, None, -2]},
        {"code": "pBat1", "unit": "kW", "data": [3, 3, None]},
        {"code": "soc1", "unit": "%", "data": [None, None, None]},
    ]
    chart = parse_chart(native, serial="fixture", group="operation_area", day="2026-10-13", zone="UTC+07:00")
    assert chart.read_response("local-id")["observed_extrema"] == [
        {"series_id": "pAc", "samples": 2, "min_index": 2, "max_index": 0},
        {"series_id": "pBat1", "samples": 2, "min_index": 0, "max_index": 0},
    ]
    assert chart.series[0].values == [0, None, -2]


@pytest.mark.parametrize(
    "invalid", [True, "1", float("nan"), float("inf"), -1, {}, [], pytest.param(10**400, id="overflow")]
)
def test_reject_bad_native_values(invalid):
    data = payload()
    data["yAxis"][0]["data"][0] = invalid
    with pytest.raises(VendorError):
        parse(data)


@pytest.mark.parametrize(
    "change", ["unit", "length", "duplicate", "clock", "reversed", "outside", "oversize"]
)
def test_reject_ambiguous_axes(change):
    data = payload()
    if change == "unit":
        data["yAxis"][0]["unit"] = "W"
    if change == "length":
        data["yAxis"][0]["data"].pop()
    if change == "duplicate":
        data["yAxis"].append(copy.deepcopy(data["yAxis"][0]))
    if change == "clock":
        data["xAxis"][0]["xAxi"] = "00:00"
    if change == "reversed":
        data["xAxis"].reverse()
    if change == "outside":
        data["xAxis"][0]["xAxi"] = "2026-10-12 00:00:00"
    if change == "oversize":
        data["xAxis"] *= 501
    with pytest.raises(VendorError):
        parse(data)


def test_signed_operation_not_reversed_or_mapped_and_unknown_channels_ignored():
    data = payload()
    data["yAxis"] = [
        {"code": "pBat1", "unit": "kW", "data": [-2, None, 0]},
        {"code": "invented", "unit": "kW", "data": [200, 0, 0]},
    ]
    result = parse_chart(data, serial="fixture", group="operation_area", day="2026-10-13", zone="UTC+07:00")
    assert len(result.series) == 1 and result.series[0].values == [-2, None, 0]


def test_clock_missing_and_dst_ambiguity_rejected():
    for zone in (None, "", "UTC+14:30", "invented"):
        with pytest.raises(VendorError):
            parse_chart(payload(), serial="fixture", group="mppt_curve", day="2026-10-13", zone=zone)
    data = {"xAxis": [{"xAxi": "2026-11-01 01:30:00"}], "yAxis": []}
    with pytest.raises(VendorError):
        parse_chart(data, serial="fixture", group="mppt_curve", day="2026-11-01", zone="America/New_York")


@pytest.mark.parametrize("code", ["pAc", "pBat1", "pBat2"])
def test_operation_preserves_signed_power_and_gaps(code):
    data = payload()
    data["yAxis"] = [{"code": code, "unit": "kW", "data": [-2, None, 0]}]
    result = parse_chart(
        data, serial="fixture", group="operation_area", day="2026-10-13", zone="UTC+07:00"
    )
    assert result.series[0].values == [-2, None, 0]
    assert not result.control_eligible


@pytest.mark.parametrize("code", ["soc1", "soc2"])
def test_operation_soc_bounds_are_native_percent(code):
    data = payload()
    row = {"code": code, "unit": "%", "data": [0, None, 100]}
    data["yAxis"] = [row]
    kwargs = dict(serial="fixture", group="operation_area", day="2026-10-13", zone="UTC+07:00")
    assert parse_chart(data, **kwargs).series[0].values == [0, None, 100]
    for value in (-0.1, 100.1):
        row["data"][0] = value
        with pytest.raises(VendorError, match="^vendor_invalid_device_chart_value$"):
            parse_chart(data, **kwargs)


@pytest.mark.parametrize("raw", ["2026-10-13 00:00:00", "2026-10-12T17:00:00Z"])
def test_duplicate_instants_rejected_even_with_different_clock_encodings(raw):
    data = payload()
    data["xAxis"][1]["xAxi"] = raw
    with pytest.raises(VendorError, match="^vendor_invalid_device_chart_clock$"):
        parse(data)


def test_only_evidenced_mppt_codes_get_semantics_regardless_of_alias():
    data = payload()
    data["yAxis"] += [
        {"code": code, "alias": "MPPT-1:Ppv", "unit": "kW", "data": [99, 99, 99]}
        for code in ("MPPT-9:Ppv", "MPPT-32:Ppv", "MPPT-01:Ppv", "mppt-1:Ppv", "pAc")
    ]
    data["yAxis"].append({"code": "MPPT-8:Ppv", "unit": "kW", "data": [None, 0, 1]})
    result = parse(data)
    assert [s.id for s in result.series] == ["MPPT-1:Ppv", "MPPT-1:Ipv", "MPPT-1:Vpv", "MPPT-8:Ppv"]


@pytest.mark.parametrize(
    "changes",
    [
        {"group": "work_status_pie"},
        {"period": "week"},
        {"day": "2026-02-31"},
        {"day": "20261013"},
        {"start_day": "2026-10-13"},
        {"start_day": "", "end_day": ""},
        {"start_day": "2026-10-12", "end_day": "2026-10-14"},
    ],
)
def test_invalid_chart_query_rejected_before_model_validation(changes):
    kwargs = dict(serial="fixture", group="mppt_curve", day="2026-10-13", zone="UTC+07:00")
    with pytest.raises(VendorError):
        parse_chart(payload(), **{**kwargs, **changes})


@pytest.mark.parametrize("field", ["day", "serial", "zone"])
def test_invalid_chart_metadata_errors_do_not_include_private_input(field):
    private = "SYNTHETIC-private-identifier-" * 12
    kwargs = dict(serial="fixture", group="mppt_curve", day="2026-10-13", zone="UTC+07:00")
    with pytest.raises(VendorError) as error:
        parse_chart(payload(), **{**kwargs, field: private})
    assert "SYNTHETIC-private" not in str(error.value)
    assert "input_value" not in str(error.value)


async def test_transport_advertised_scope_cache_range_and_rejected_writes():
    calls = []
    today = utcnow().astimezone(monitoring_zone("UTC+07:00")).date().isoformat()

    def handler(req):
        calls.append(req)
        if req.url.path == STATION_INFO:
            return envelope({"stationId": "fixture-plant", "timeZone": "UTC+07:00"})
        if req.url.path.endswith("/getMetricConfig"):
            assert req.url.params["pwId"] == "fixture-plant"
            return envelope({"groups": [{"code": "mppt_curve", "alias": "MPPT"}, {"code": "unknown"}]})
        if req.url.path.endswith("/timeSeriesData"):
            body = json.loads(req.content)
            assert body["sn"] == "fixture-inverter" and body["stationId"] == "fixture-plant"
            assert body["timeGranularity"] == "1"
            return envelope(payload(today))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        info = await adapter.device_chart_catalog("fixture-inverter")
        assert [g.id for g in info.groups] == ["mppt_curve"]
        first = await adapter.device_chart("fixture-inverter", "mppt_curve", today)
        second = await adapter.device_chart("fixture-inverter", "mppt_curve", today)
        assert first == second and first is not second
        assert sum(r.url.path.endswith("/timeSeriesData") for r in calls) == 1
        second.series[0].values[0] = 99
        assert (await adapter.device_chart("fixture-inverter", "mppt_curve", today)).series[0].values[0] == 0
        for day in ("bad", (utcnow().date() + timedelta(days=2)).isoformat(), "2020-01-01"):
            with pytest.raises(VendorError):
                await adapter.device_chart("fixture-inverter", "mppt_curve", day)
        with pytest.raises(VendorError):
            await adapter.device_chart("fixture-inverter", "unadvertised", today)
        with pytest.raises(VendorError):
            await adapter.device_chart_catalog("foreign")
        with pytest.raises(VendorError):
            await adapter.read(
                "/web/sems/sems-plant/api/equipments/fixture-inverter/getMetricConfig",
                params={"sn": "fixture-inverter", "deviceType": "INVERTER", "pwId": "foreign"},
            )
        with pytest.raises(VendorError):
            await adapter.send("anything")


async def test_catalog_and_chart_caches_follow_exact_station_and_do_not_share_models():
    requests = []
    reading = 0
    day = utcnow().astimezone(monitoring_zone("UTC+07:00")).date().isoformat()

    def handler(req):
        requests.append(req)
        if req.url.path == STATION_INFO:
            return envelope({"stationId": req.url.params["stationId"], "timeZone": "UTC+07:00"})
        if req.url.path.endswith("/getMetricConfig"):
            return envelope({"groups": [{"code": "mppt_curve"}]})
        if req.url.path.endswith("/timeSeriesData"):
            data = payload(day)
            data["yAxis"][0]["data"][0] = reading
            if json.loads(req.content)["stationId"] == "fixture-second-plant":
                data["yAxis"][0]["data"][0] = 7
            return envelope(data)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        info = await adapter.device_chart_catalog("fixture-inverter")
        info.groups[0].id = "operation_area"
        info.groups[0].periods.append("week")
        fresh = await adapter.device_chart_catalog("fixture-inverter")
        assert fresh.groups[0].id == "mppt_curve" and fresh.groups[0].periods == ["day"]
        assert (await adapter.device_chart("fixture-inverter", "mppt_curve", day)).series[0].values[0] == 0
        # Discovery may clear caches before awaiting I/O, then replace inventory.
        # A cache repopulated in that gap must not survive even an unchanged route.
        adapter.device_routes = dict(adapter.device_routes)
        reading = 5
        assert (await adapter.device_chart("fixture-inverter", "mppt_curve", day)).series[0].values[0] == 5
        # Simulate rebinding the same serial while both stations remain discovered.
        adapter.plant_ids.add("fixture-second-plant")
        adapter.device_routes["fixture-inverter"] = ("fixture-second-plant", "INVERTER")
        result = await adapter.device_chart("fixture-inverter", "mppt_curve", day)
        assert result.series[0].values[0] == 7
        assert sum(r.url.path == STATION_INFO for r in requests) == 3
        assert sum(r.url.path.endswith("/timeSeriesData") for r in requests) == 3


@pytest.mark.parametrize("stage", ["info", "config", "series", "status"])
@pytest.mark.parametrize("change", ["binding", "inventory"])
async def test_discovery_changes_during_reads_are_rejected_and_not_cached(stage, change):
    day = utcnow().astimezone(monitoring_zone("UTC+07:00")).date().isoformat()
    chart_reads = []

    def handler(req):
        current = None
        if req.url.path == STATION_INFO:
            current, result = "info", {"stationId": "fixture-plant", "timeZone": "UTC+07:00"}
        elif req.url.path.endswith("/getMetricConfig"):
            current, result = "config", {"groups": [{"code": "mppt_curve"}, {"code": "work_status_pie"}]}
        elif req.url.path.endswith("/timeSeriesData"):
            current, result = "series", payload(day)
        elif req.url.path.endswith("/work-status-chart"):
            current, result = "status", []
        if current is None:
            return reply(req)
        chart_reads.append(current)
        if current == stage:
            if change == "binding":
                adapter.plant_ids.add("fixture-second-plant")
                adapter.device_routes["fixture-inverter"] = ("fixture-second-plant", "INVERTER")
            else:
                adapter.device_routes = dict(adapter.device_routes)
                adapter.device_chart_catalog_cache.clear()
                adapter.device_chart_cache.clear()
        return envelope(result)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("fixture-plant")
        group = "work_status_pie" if stage == "status" else "mppt_curve"
        with pytest.raises(VendorError, match="^vendor_device_identity_invalid$"):
            await adapter.device_chart("fixture-inverter", group, day)
        assert chart_reads[-1] == stage
        assert not adapter.device_chart_cache
        if stage in ("info", "config") or change == "inventory":
            assert not adapter.device_chart_catalog_cache


@pytest.mark.parametrize("change", ["region", "kind", "station", "serial"])
async def test_unsupported_device_scope_is_rejected_without_network(change):
    def denied(req):
        raise AssertionError("Rejected scope must not authenticate or issue a vendor request")

    async with httpx.AsyncClient(transport=httpx.MockTransport(denied)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        adapter.plant_ids = {"fixture-plant"}
        adapter.device_routes = {"fixture-inverter": ("fixture-plant", "INVERTER")}
        if change == "region":
            adapter.region = "eu"
        elif change == "kind":
            adapter.device_routes["fixture-inverter"] = ("fixture-plant", "SMART_METER")
        elif change == "station":
            adapter.plant_ids.clear()
        else:
            adapter.device_routes.clear()
        with pytest.raises(VendorError):
            await adapter.device_chart_catalog("fixture-inverter")
        with pytest.raises(VendorError):
            await adapter.device_chart("fixture-inverter", "mppt_curve", "2026-10-13")


def setup_reader(local, monkeypatch):
    client, ctl = local
    device = ctl.device("sim-device")
    binding = entity_id(device.integration_id, "binding", device.vendor_id)
    ctl.store.put(
        "integration",
        device.integration_id,
        {"id": device.integration_id, "vendor": "SIMULATOR", "enabled": True},
    )
    ctl.store.put(
        "binding",
        binding,
        {
            "id": binding,
            "device_id": device.id,
            "site_id": device.site_id,
            "integration_id": device.integration_id,
            "vendor_device_sn": device.vendor_id,
            "source": "VENDOR_CLOUD",
            "telemetry_enabled": True,
        },
    )

    async def catalog(serial):
        return DeviceChartCatalog(
            serial=serial,
            timezone="UTC+07:00",
            today="2026-10-13",
            groups=[DeviceChartGroup(id="mppt_curve", kind="mppt", label="MPPT")],
        )

    async def chart(serial, group, day):
        return parse(payload()).model_copy(update={"serial": serial})

    async def close():
        pass

    adapter = SimpleNamespace(device_chart_catalog=catalog, device_chart=chart, close=close)
    ctl.adapters[device.integration_id] = adapter
    monkeypatch.setattr(ctl, "adapter", lambda _: adapter)
    return client, ctl, adapter, binding


def test_shared_api_auth_scope_csrf_and_native_identity(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    assert c.get("/api/devices/sim-device/charts").status_code == 401
    h = login(local, "viewer")
    assert c.get("/api/devices/sim-device/charts").json()["available"] is True
    body = {"group": "mppt_curve", "day": "2026-10-13"}
    assert c.post("/api/devices/sim-device/charts", json=body).status_code == 403
    response = c.post("/api/devices/sim-device/charts", json=body, headers=h)
    assert response.status_code == 200
    assert response.json()["device_id"] == "sim-device" and "serial" not in response.json()
    assert response.json()["control_eligible"] is False and not ctl.store.commands()
    assert response.json()["observed_extrema"][0] == {
        "series_id": "MPPT-1:Ppv", "samples": 2, "min_index": 0, "max_index": 2,
    }
    assert (
        c.post("/api/devices/sim-device/charts", json={**body, "day": "2026-02-31"}, headers=h).status_code
        == 422
    )
    login(local, "other")
    assert c.get("/api/devices/sim-device/charts").status_code in (403, 404)


@pytest.mark.parametrize("mutation", ["binding", "serial", "day", "period", "adapter", "session"])
def test_chart_revalidates_after_read(local, monkeypatch, mutation):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    h = login(local)

    async def changed(serial, group, day):
        if mutation == "binding":
            ctl.store.put(
                "binding", binding, {**ctl.store.get("binding", binding), "telemetry_enabled": False}
            )
        if mutation == "adapter":
            ctl.adapters.clear()
        if mutation == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        return parse(payload()).model_copy(
            update={
                "serial": "foreign" if mutation == "serial" else serial,
                "day": "2026-10-12" if mutation == "day" else day,
                "period": "month" if mutation == "period" else "day",
            }
        )

    adapter.device_chart = changed
    assert c.post(
        "/api/devices/sim-device/charts", headers=h, json={"group": "mppt_curve", "day": "2026-10-13"}
    ).status_code in (401, 409)
    assert not ctl.store.commands()
