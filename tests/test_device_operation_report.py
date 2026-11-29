"""Operation report contract. All identities, transports and readings are fixtures."""

import json
import time

import httpx
import pytest
from test_device_charts import setup_reader
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_operation_report import PATH, parse_report, request_body
from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.budgets import Budgets
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.vendor_clock import monitoring_zone


def report_payload(serials=("one", "two"), minute="00:01"):
    return {
        "pointData": [
            {"inverterBaseInfo": {"inverterSn": serial, "stationId": "plant", "timeSpan": "-7.0"},
             "metricPointData": {"pAc": {"00:00": 0, minute: None}, "qAc": {minute: -0.2},
                                 "pf": {minute: 0.9}, "pDiesel": {minute: None}, "unknown": {"00:00": 800}}}
            for serial in serials
        ],
        "metricUnitMap": {"pAc": "kW", "qAc": "kVar"},
    }


def parse(data, interval=1):
    return parse_report(data, station="plant", serials=("one", "two"),
                        day="2026-11-10", zone="UTC+07:00", interval=interval)


def test_report_preserves_source_minutes_units_and_gaps():
    result = parse(report_payload())
    first = result.charts[0]
    assert first.timestamps == ["2026-11-09T17:00:00+00:00", "2026-11-09T17:01:00+00:00"]
    assert [(s.id, s.unit, s.values) for s in first.series] == [
        ("pAc", "kW", [0, None]), ("qAc", "kVar", [None, -0.2]), ("pf", "1", [None, 0.9]),
        ("pDiesel", "kW", [None, None]),
    ]
    assert not first.control_eligible
    assert len(parse(report_payload(("one",))).charts) == 1


@pytest.mark.parametrize("interval,clock", [(1,"00:01"),(5,"00:05"),(10,"00:10"),(30,"00:30"),(60,"01:00")])
def test_all_native_resolutions_require_source_grid(interval, clock):
    assert parse(report_payload(minute=clock), interval).interval_minutes == interval


@pytest.mark.parametrize("mutation", ["foreign", "site", "duplicate", "offset", "clock", "scale", "unit", "bool", "overflow"])
def test_reject_invalid_response_without_exposing_customer_fields(mutation):
    data = report_payload()
    row = data["pointData"][0]
    identity, points = row["inverterBaseInfo"], row["metricPointData"]
    interval = 1
    if mutation == "foreign":
        identity["inverterSn"] = "private-foreign-fixture"
    elif mutation == "site":
        identity["stationId"] = "private-foreign-fixture"
    elif mutation == "duplicate":
        data["pointData"][1] = row
    elif mutation == "offset":
        identity["timeSpan"] = "-8.0"
    elif mutation == "clock":
        points["pAc"]["24:00"] = 0
    elif mutation == "scale":
        interval = 5
    elif mutation == "unit":
        data["metricUnitMap"]["qAc"] = "W"
    elif mutation == "bool":
        points["pAc"]["00:00"] = True
    else:
        points["pAc"]["00:00"] = 10**400
    with pytest.raises(VendorError) as failure:
        parse(data, interval)
    assert "private-foreign-fixture" not in str(failure.value)


async def test_batched_transport_cache_and_per_device_budget():
    reads = []

    def handle(req):
        if req.url.path == PATH:
            reads.append(json.loads(req.content))
            return envelope(report_payload(minute="00:05"))
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client, budgets=Budgets(device_per_minute=1))
        adapter.plant_ids = {"plant"}
        adapter.device_routes = {name: ("plant","INVERTER") for name in ("one","two")}
        adapter.inventory_ready = True
        adapter.info_cache["plant"] = (time.monotonic() + 900, {"stationId":"plant","timeZone":"UTC+07:00"})
        day = utcnow().astimezone(monitoring_zone("UTC+07:00")).date().isoformat()
        with pytest.raises(VendorError):
            await adapter.read(PATH, body={**request_body("plant",("one",),day,5), "batch":True})
        with pytest.raises(VendorError):
            await adapter.device_operation_report(("one","foreign"), day, 5)
        assert not reads
        result = await adapter.device_operation_report(("one","two"), None, 5)
        assert reads == [request_body("plant",("one","two"),day,5)]
        assert result.day == day and len(result.charts) == 2
        result.charts[0].series[0].values[0] = 99
        result = await adapter.device_operation_report(("two","one"), day, 5)
        assert len(reads) == 1 and result.charts[0].series[0].values[0] == 0
        with pytest.raises(VendorError, match="local_rate_budget_exhausted"):
            await adapter.device_operation_report(("two",), day, 10)
        assert len(reads) == 1


def test_operation_api_scope_and_response_identity(local, monkeypatch):
    client, ctl, adapter, binding_id = setup_reader(local, monkeypatch)
    calls = []

    async def read(serials, day, interval):
        calls.append(serials)
        return parse_report(report_payload(serials), station="plant", serials=serials,
                            day=day, zone="UTC+07:00", interval=interval)

    adapter.device_operation_report = read
    url = "/api/reports/device-operation"
    body = {"device_ids":["sim-device"], "day":"2026-11-10", "interval_minutes":1}
    assert client.post(url,json=body).status_code in (401,403)
    viewer = login(local,"viewer")
    assert client.post(url,headers=viewer,json={**body,"device_ids":["sim-device","other-device"]}).status_code == 403
    admin = login(local)
    assert client.post(url,headers=admin,json={**body,"device_ids":["sim-device","other-device"]}).status_code == 409
    for malformed in (True, 1.0, "1", 2):
        assert client.post(url,headers=admin,json={**body,"interval_minutes":malformed}).status_code == 422
    assert not calls
    response = client.post(url,headers=admin,json=body)
    assert response.status_code == 200
    assert response.json()["charts"][0]["device_id"] == "sim-device"
    assert "serial" not in response.json()["charts"][0]
    scope_path = "/api/devices/sim-device/report-context"
    first = client.get(scope_path).json()["context"]
    assert response.json()["charts"][0]["context"] == first
    device = ctl.store.get("device", "sim-device")
    ctl.store.put("device", "sim-device", {**device, "last_seen": "2026-11-11T01:00:00Z"})
    assert client.get(scope_path).json()["context"] == first
    binding = ctl.store.get("binding", binding_id)
    ctl.store.put("binding", binding_id, {**binding, "diagnostic": "updated"})
    assert client.get(scope_path).json()["context"] != first
    assert len(calls) == 1 and not ctl.store.commands()

    async def revoke(serials, day, interval):
        ctl.store.put("binding", binding_id, {**ctl.store.get("binding", binding_id), "telemetry_enabled":False})
        return await read(serials,day,interval)

    adapter.device_operation_report = revoke
    assert client.post(url,headers=admin,json=body).status_code == 409
    assert client.get(scope_path).status_code == 409
    assert client.get("/api/devices/other-device/report-context", headers=login(local, "viewer")).status_code == 403
