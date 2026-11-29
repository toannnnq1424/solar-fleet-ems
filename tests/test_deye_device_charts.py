"""Synthetic Deye device inventories and power history via MockTransport."""

import asyncio
import json
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from test_device_charts import setup_reader
from test_deye import auth, make, ok
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters import deye_device_charts as charts
from solar_fleet.domain import VendorError

SERIAL = "fixture-inverter"
DAY = "2026-11-28"
NOW = datetime(2026, 11, 29, 2, 0, tzinfo=UTC)
ZONE = "Asia/Krasnoyarsk"
GROUP = "operation_summary"
AC, UPS = "TotalInverterOutputPower", "UPSLoadPower"
ACTIVE_AC = "TotalActiveACOutputPower"


def inventory_device(serial=SERIAL, device_id=91, kind="INVERTER"):
    return {"deviceId": device_id, "deviceSn": serial, "deviceType": kind}


def point(key, value, unit="W"):
    return {"key": key, "value": value, "unit": unit}


def sample(timestamp, *items):
    return {"time": str(timestamp), "itemList": list(items)}


def make_vendor(monkeypatch, serial=SERIAL):
    monkeypatch.setattr(charts, "utcnow", lambda: NOW)
    state = SimpleNamespace(
        zone=ZONE, stations=[7], devices={7: [inventory_device(serial), inventory_device("collector", 92, "COLLECTOR")]},
        catalogue={"deviceSn": serial, "deviceType": "INVERTER", "stationId": 7, "timeZone": ZONE,
                   "measurePoints": [UPS, AC, "FutureVendorKey", None, {"key": "ExtraMetadata"}]},
        history_identity={"deviceSn": serial, "deviceType": "INVERTER", "deviceId": 91},
        samples=lambda _body: [],
        calls=[],
    )

    def handler(request):
        if (response := auth(request)) is not None:
            return response
        path = request.url.path.removeprefix("/v1.0")
        body = json.loads(request.content)
        state.calls.append((path, body))
        if path == "/station/list":
            return ok(stationList=[{"id": station, "regionTimezone": state.zone} for station in state.stations])
        if path == "/station/device":
            devices = state.devices[body["stationIds"][0]]
            return ok(deviceListItems=devices, total=len(devices))
        if path == "/device/measurePoints":
            assert body == {"deviceSn": serial, "deviceType": "INVERTER"}
            return ok(**state.catalogue)
        if path == "/device/historyRaw":
            assert body["deviceSn"] == serial
            return ok(**state.history_identity, dataList=state.samples(body))
        pytest.fail(f"unexpected request: {path}")

    return make(handler), state


async def discover(adapter):
    for station in await adapter.stations():
        await adapter.devices(station["id"])


async def test_catalogue_and_raw_history_qualify_only_requested_watt_points(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.samples = lambda body: [
        sample(body["startTimestamp"] + 240, point(AC, "-3.25"), point(UPS, "20")),
        sample(body["startTimestamp"] + 120, point("FutureVendorKey", "500"), point(["malformed"], "5"),
               point(AC, "2", "kW"), point(UPS, "20"), point(UPS, "90")),
        sample(body["startTimestamp"], point(AC, "0"), point(UPS, "NaN")),
        sample(body["startTimestamp"] + 60, point("FutureVendorKey", "12")),
        sample(body["startTimestamp"] + 180, point(AC, "1_000"), point(UPS, "20", None)),
    ]
    try:
        assert adapter.device_station_timezone(SERIAL) is None
        await discover(adapter)
        assert adapter.device_station_timezone(SERIAL) == ZONE
        assert adapter.device_station_timezone("collector") is None
        assert not (await adapter.device_chart_catalog("collector")).groups
        catalog = await adapter.device_chart_catalog(SERIAL)
        assert catalog.timezone == ZONE and catalog.today == "2026-11-29"
        assert [(group.id, group.label, group.kind, group.periods) for group in catalog.groups] == [
            (GROUP, GROUP, "operation", ["day"]),
        ]
        chart = await adapter.device_chart(SERIAL, GROUP, DAY)
        start = int(datetime(2026, 11, 27, 17, tzinfo=UTC).timestamp())
        assert state.calls[-2:] == [
            ("/device/measurePoints", {"deviceSn": SERIAL, "deviceType": "INVERTER"}),
            ("/device/historyRaw", {"deviceSn": SERIAL, "measurePoints": [AC, UPS],
                                   "startTimestamp": start, "endTimestamp": start + 86399}),
        ]
        assert chart.timestamps == [datetime.fromtimestamp(start + minute * 60, UTC).isoformat()
                                    for minute in range(5)]
        assert [(s.id, s.unit, s.values) for s in chart.series] == [
            (AC, "W", [0, None, None, None, -3.25]), (UPS, "W", [None, None, None, None, 20]),
        ]
        assert chart.received_at == NOW.isoformat() and chart.control_eligible is False
        chart.series[0].values[0] = 99
        again = await adapter.device_chart(SERIAL, GROUP, DAY)
        assert again.series[0].values[0] == 0
        assert sum(path == "/device/historyRaw" for path, _ in state.calls) == 1
    finally:
        await adapter.close()


async def test_empty_day_and_unsupported_keys_are_distinct(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.catalogue["measurePoints"] = ["UnexpectedPower"]
    try:
        await discover(adapter)
        assert not (await adapter.device_chart_catalog(SERIAL)).groups
        with pytest.raises(VendorError, match="^device_chart_group_unavailable$"):
            await adapter.device_chart(SERIAL, GROUP, DAY)
        assert all(path != "/device/historyRaw" for path, _ in state.calls)

        state.catalogue["measurePoints"] = [UPS]
        await discover(adapter)
        assert (await adapter.device_chart_catalog(SERIAL)).groups
        chart = await adapter.device_chart(SERIAL, GROUP, DAY)
        assert chart.timestamps == [] and chart.series == []
        assert chart.day == DAY and chart.timezone == ZONE and chart.received_at == NOW.isoformat()
        assert state.calls[-1][1]["measurePoints"] == [UPS]
    finally:
        await adapter.close()


async def test_distinct_active_ac_point_is_read_with_equivalent_calendar(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.catalogue.update(timeZone="Asia/Bangkok", measurePoints=[ACTIVE_AC, "InverterOutputPowerL1"])
    state.samples = lambda body: [sample(body["startTimestamp"], point(ACTIVE_AC, "222.5"),
                                         point("InverterOutputPowerL1", "100"))]
    try:
        await discover(adapter)
        catalog = await adapter.device_chart_catalog(SERIAL)
        chart = await adapter.device_chart(SERIAL, GROUP, DAY)
        assert catalog.timezone == chart.timezone == ZONE
        assert state.calls[-1][1]["measurePoints"] == [ACTIVE_AC]
        assert [(s.id, s.label, s.unit, s.values) for s in chart.series] == [(ACTIVE_AC, ACTIVE_AC, "W", [222.5])]
    finally:
        await adapter.close()


async def test_extra_groups_read_on_demand_with_native_signs_and_per_point_units(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    extra = {
        "power_flows": [point("TotalSolarPower", "820"), point("TotalConsumptionPower", "300"),
                        point("TotalGridPower", "-50")],
        "battery_measurements": [point("BatteryPower", "-200"), point("SOC", "0", "%"),
                                 point("BatteryVoltage", "51.6", "V")],
        "inverter_output_phases": [point("InverterOutputPowerL1", "300"), point("InverterOutputPowerL2", "0"),
                                   point("InverterOutputPowerL3", "-10")],
        "battery2_measurements": [point("BatteryPower2", "-18"), point("SoC2", "0", "%"),
                                  point("BatteryVoltage2", "51.2", "V")],
        "battery_daily_counters": [point("DailyChargingEnergy", "0", "kWh"),
                                   point("DailyDischargingEnergy", "2.8", "kWh")],
        "grid_power_phases": [point("GridPowerL1", "-25"), point("GridPowerL2", "0"),
                              point("GridPowerL3", "60")],
    }
    values = {item["key"]: item for items in extra.values() for item in items}
    state.catalogue["measurePoints"].extend([*values, ACTIVE_AC])

    def samples(body):
        for item in body["measurePoints"]:
            assert item in values
        return [sample(body["startTimestamp"], point("UnqualifiedPower", "999"),
                       *(values[key] for key in body["measurePoints"]))]

    state.samples = samples
    try:
        await discover(adapter)
        catalog = await adapter.device_chart_catalog(SERIAL)
        assert [group.id for group in catalog.groups] == [GROUP, *extra]
        assert not [path for path, _ in state.calls if path == "/device/historyRaw"]
        for group, items in extra.items():
            chart = await adapter.device_chart(SERIAL, group, DAY)
            assert chart.group == group
            assert state.calls[-1][1]["measurePoints"] == [item["key"] for item in items]
            assert [(s.id, s.label, s.unit, s.values) for s in chart.series] == [
                (item["key"], item["key"], item["unit"], [float(item["value"])]) for item in items
            ]
        assert sum(path == "/device/measurePoints" for path, _ in state.calls) == 1
        assert sum(path == "/device/historyRaw" for path, _ in state.calls) == len(extra)
        assert all(len(points) <= 3 for points in charts.GROUPS.values())
    finally:
        await adapter.close()


async def test_partial_catalogue_and_mixed_units_do_not_create_battery_curves(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.catalogue["measurePoints"] = ["BatteryPower", "SOC"]
    state.samples = lambda body: [
        sample(body["startTimestamp"], point("BatteryPower", "0"), point("SOC", "50", "W"),
               point("BatteryVoltage", "51", "V")),
        sample(body["startTimestamp"] + 60, point("SOC", "20", "%")),
    ]
    try:
        await discover(adapter)
        catalogue = await adapter.device_chart_catalog(SERIAL)
        assert [group.id for group in catalogue.groups] == ["battery_measurements"]
        chart = await adapter.device_chart(SERIAL, "battery_measurements", DAY)
        assert state.calls[-1][1]["measurePoints"] == ["BatteryPower", "SOC"]
        assert [(s.id, s.unit, s.values) for s in chart.series] == [
            ("BatteryPower", "W", [0, None]), ("SOC", "%", [None, 20]),
        ]
    finally:
        await adapter.close()


@pytest.mark.parametrize("day,group,period,error", [
    (DAY, "unknown", "day", "device_chart_group_unavailable"),
    (DAY, GROUP, "month", "device_chart_group_unavailable"),
    ("2026-11-30", GROUP, "day", "device_chart_day_out_of_range"),
    ("2026-10-29", GROUP, "day", "device_chart_day_out_of_range"),
    ("20261128", GROUP, "day", "device_chart_day_out_of_range"),
])
async def test_invalid_chart_selection_never_reads_vendor_history(monkeypatch, day, group, period, error):
    adapter, state = make_vendor(monkeypatch)
    try:
        await discover(adapter)
        with pytest.raises(VendorError, match=f"^{error}$"):
            await adapter.device_chart(SERIAL, group, day, period)
        assert all(not path.startswith("/device/") for path, _ in state.calls)
    finally:
        await adapter.close()


@pytest.mark.parametrize("response,field,value,error", [
    ("catalogue", "deviceSn", "different-inverter", "vendor_device_identity_invalid"),
    ("catalogue", "stationId", 8, "vendor_device_identity_invalid"),
    ("catalogue", "timeZone", "Europe/London", "device_chart_timezone_unavailable"),
    ("history_identity", "deviceSn", None, "vendor_device_identity_invalid"),
    ("history_identity", "deviceId", 92, "vendor_device_identity_invalid"),
    ("history_identity", "deviceType", "METER", "vendor_device_identity_invalid"),
])
async def test_vendor_envelopes_must_match_inventory(monkeypatch, response, field, value, error):
    adapter, state = make_vendor(monkeypatch)
    getattr(state, response)[field] = value
    try:
        await discover(adapter)
        with pytest.raises(VendorError, match=f"^{error}$"):
            await adapter.device_chart(SERIAL, GROUP, DAY)
        assert not adapter._device_chart_inventory.chart_cache
    finally:
        await adapter.close()


@pytest.mark.parametrize("bad_clock", ["milliseconds", "past", "future", "duplicate", "local-time", True])
async def test_history_rejects_unusable_clocks(monkeypatch, bad_clock):
    adapter, state = make_vendor(monkeypatch)

    def samples(body):
        start = body["startTimestamp"]
        clock = {"milliseconds": str(start * 1000), "past": str(start - 1), "future": str(body["endTimestamp"] + 1),
                 "duplicate": str(start), "local-time": "2026-11-29 00:00:00"}.get(bad_clock, bad_clock)
        return [sample(start, point(AC, "0")), {"time": clock, "itemList": [point(AC, "2")]}]

    state.samples = samples
    try:
        await discover(adapter)
        with pytest.raises(VendorError, match="^vendor_invalid_device_chart_clock$"):
            await adapter.device_chart(SERIAL, GROUP, "2026-11-29")
        assert state.calls[-1][1]["endTimestamp"] == int(NOW.timestamp())
    finally:
        await adapter.close()


async def test_fall_back_day_uses_bounded_disjoint_windows(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.zone = state.catalogue["timeZone"] = "America/New_York"
    state.samples = lambda body: [sample(body["startTimestamp"], point(AC, "1"))]
    try:
        await discover(adapter)
        chart = await adapter.device_chart(SERIAL, GROUP, "2026-11-01")
        first, last = [body for path, body in state.calls if path == "/device/historyRaw"]
        assert last["startTimestamp"] == first["endTimestamp"] + 1
        assert last["endTimestamp"] - first["startTimestamp"] + 1 == 25 * 3600
        assert all(body["endTimestamp"] - body["startTimestamp"] < 86400 for body in (first, last))
        assert chart.timestamps == ["2026-11-01T04:00:00+00:00", "2026-11-01T16:00:00+00:00"]
    finally:
        await adapter.close()


async def test_cross_station_duplicate_and_missing_zone_do_not_route(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    state.stations = [7, 8]
    state.devices[8] = [inventory_device(device_id=103)]
    try:
        await discover(adapter)
        assert adapter.device_station_timezone(SERIAL) is None
        with pytest.raises(VendorError, match="^vendor_device_identity_invalid$"):
            await adapter.device_chart_catalog(SERIAL)
        state.devices[8] = []
        state.zone = None
        await discover(adapter)
        assert adapter.device_station_timezone(SERIAL) is None
        with pytest.raises(VendorError, match="^device_chart_timezone_unavailable$"):
            await adapter.device_chart_catalog(SERIAL)
        assert all(not path.startswith("/device/") for path, _ in state.calls)
    finally:
        await adapter.close()


async def test_inflight_history_cannot_publish_after_inventory_rebind(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    started, release = asyncio.Event(), asyncio.Event()
    history = adapter.history

    async def blocked(*args):
        response = await history(*args)
        started.set()
        await release.wait()
        return response

    monkeypatch.setattr(adapter, "history", blocked)
    try:
        await discover(adapter)
        pending = asyncio.create_task(adapter.device_chart(SERIAL, GROUP, DAY))
        await asyncio.wait_for(started.wait(), 2)
        state.devices[7] = [inventory_device(device_id=99)]
        await adapter.devices(7)
        release.set()
        with pytest.raises(VendorError, match="^vendor_device_identity_invalid$"):
            await pending
        assert not adapter._device_chart_inventory.chart_cache
    finally:
        release.set()
        await adapter.close()


async def test_expired_chart_is_not_overwritten_by_older_or_empty_samples(monkeypatch):
    adapter, state = make_vendor(monkeypatch)
    clock = 10.0
    monkeypatch.setattr(charts, "time", SimpleNamespace(monotonic=lambda: clock))
    state.samples = lambda body: [sample(body["startTimestamp"] + 120, point(UPS, "20"), point(AC, "0"))]
    try:
        await discover(adapter)
        complete = await adapter.device_chart(SERIAL, GROUP, DAY)
        clock += charts.REFRESH_SECONDS
        for offset in (None, 60):
            state.samples = lambda body: ([] if offset is None else
                                          [sample(body["startTimestamp"] + offset, point(UPS, "2"), point(AC, "1"))])
            with pytest.raises(VendorError, match="^vendor_invalid_device_chart$"):
                await adapter.device_chart(SERIAL, GROUP, DAY)
        state.samples = lambda body: [sample(body["startTimestamp"] + 180, point(UPS, "24"), point(AC, "0"))]
        newer = await adapter.device_chart(SERIAL, GROUP, DAY)
        assert newer.timestamps > complete.timestamps
    finally:
        await adapter.close()


def test_shared_api_serves_native_daye_series_to_device_chart(local, monkeypatch):
    client, controller, _, _ = setup_reader(local, monkeypatch)
    device = controller.device("sim-device")
    adapter, state = make_vendor(monkeypatch, serial=device.vendor_id)
    state.samples = lambda body: [sample(body["startTimestamp"], point(UPS, "20"), point(AC, "0"))]
    client.portal.call(discover, adapter)
    controller.adapters[device.integration_id] = adapter
    monkeypatch.setattr(controller, "adapter", lambda _: adapter)
    headers = login(local, "viewer")
    endpoint = "/api/devices/sim-device/charts"
    info = client.get(endpoint).json()
    assert info["available"] and info["groups"][0]["id"] == GROUP
    response = client.post(endpoint, headers=headers, json={"group": GROUP, "day": DAY})
    assert response.status_code == 200, response.json()
    chart = response.json()
    assert chart["device_id"] == "sim-device" and "serial" not in chart
    assert chart["source"] == "VENDOR_CLOUD" and chart["control_eligible"] is False
    assert [(s["label"], s["unit"], s["values"]) for s in chart["series"]] == [
        (AC, "W", [0]), ("backup_load_power", "W", [20]),
    ]
    assert not controller.store.commands()


def test_deye_operation_report_reuses_native_channels_in_shared_api(local, monkeypatch):
    client, controller, _, _ = setup_reader(local, monkeypatch)
    device = controller.device("sim-device")
    adapter, state = make_vendor(monkeypatch, serial=device.vendor_id)
    pv = "TotalSolarPower"
    state.catalogue["measurePoints"].append(pv)

    def samples(body):
        start = body["startTimestamp"]
        if pv in body["measurePoints"]:
            return [sample(start + 300, point(pv, "240"))]
        return [sample(start, point(AC, "0")), sample(start + 60, point(AC, "0")), sample(start + 300, point(AC, "-7"))]

    state.samples = samples
    client.portal.call(discover, adapter)
    controller.adapters[device.integration_id] = adapter
    monkeypatch.setattr(controller, "adapter", lambda _: adapter)
    headers = login(local, "viewer")
    endpoint = "/api/reports/device-operation"
    body = {"day": DAY, "interval_minutes": 5, "device_ids": ["sim-device"]}
    response = client.post(endpoint, headers=headers, json=body)
    assert response.status_code == 200, response.json()
    assert response.json()["sample_policy"] == "LATEST_NATIVE_PER_SLOT"
    chart, = response.json()["charts"]
    assert chart["device_id"] == "sim-device" and "serial" not in chart and not chart["control_eligible"]
    assert chart["timestamps"][0] == "2026-11-27T17:01:00+00:00"
    assert [(metric["id"], metric["values"]) for metric in chart["series"]] == [(AC, [0, -7]), (pv, [None, 240])]
    assert sum(path == "/device/historyRaw" for path, _ in state.calls) == 2
    unsupported = client.post(endpoint, headers=headers, json=body | {"interval_minutes": 1})
    assert unsupported.status_code == 409
    assert sum(path == "/device/historyRaw" for path, _ in state.calls) == 2
