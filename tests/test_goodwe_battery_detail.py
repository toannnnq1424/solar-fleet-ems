"""Exact SEMS+ battery child details using synthetic inventory and readings."""

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import DEVICES, EQUIPMENT, envelope, reply
from test_workspaces import local as local
from test_workspaces import login


def group(code, *factors):
    return {"code": code, "factors": [{"code": key, "data": value, "unit": unit} for key, value, unit in factors]}


@pytest.mark.parametrize("detail", ["qualified", "empty_primary", "wrong_unit", "ambiguous", "throttled"])
def test_bank_detail_reads_only_each_childs_own_qualified_battery_factors(local, monkeypatch, detail):
    client, controller = local
    headers = login(local)
    controller.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})

    def respond(req):
        path = req.url.path
        if path == DEVICES:
            return envelope({"deviceDetailList": [
                {"deviceType": kind, "statusDetailList": [{"detailMap": {serial: {"sn": serial}}}]}
                for kind, serial in (("INVERTER", "fixture-inverter"), ("DATA_LOGGER", "fixture-logger"))
            ]})
        if path == EQUIPMENT + "fixture-inverter/relatedDevices":
            return envelope([{"sn": "fixture-bank", "type": "BATTERY_BANK", "soc": 93, "pbat": 19,
                              "relatedDevices": [
                                  {"sn": "fixture-child-a", "type": "BAT_SYS", "no": 1},
                                  {"sn": "fixture-child-b", "type": "BAT_SYS", "no": 2},
                              ]}])
        if path in (EQUIPMENT + "fixture-bank/telemetry", EQUIPMENT + "fixture-logger/telemetry"):
            return httpx.Response(200, json={"code": "00000"})
        if path == EQUIPMENT + "fixture-child-a/telemetry":
            return envelope(None if detail == "empty_primary" else [group("battery", ("soc", 0, "%"))])
        if path == EQUIPMENT + "fixture-child-b/telemetry":
            return envelope([group("battery", ("soc", 81, "%"), ("pBat", 0, "kW"))])
        if path == EQUIPMENT + "fixture-child-a/telecounting":
            assert req.method == "GET" and not req.content
            assert dict(req.url.params) == {"deviceType": "BAT_SYS", "pwId": "fixture-plant"}
            if detail == "throttled":
                return envelope(None, "GY0429")
            groups = [
                group("runtime", ("pBat", 99, "kW")),
                group("telecounting_real", ("soc", 39, "%"),
                      ("pBat", -1.25, "W" if detail == "wrong_unit" else "kW"), ("pAc", 77, "kW")),
            ]
            if detail == "ambiguous":
                groups.append(group("telecounting_real", ("pBat", 35, "kW")))
            return envelope(groups)
        return reply(req)

    calls, _ = transport(monkeypatch, controller, respond)
    connection = client.post("/api/connections/goodwe", json=BODY, headers=headers)
    assert connection.status_code == 201
    integration = connection.json()["id"]
    assert client.post("/api/sync", headers=headers, json={}).status_code == 200
    devices = {d.vendor_id: d for d in controller.devices() if d.integration_id == integration}
    detail_calls = [req.url.path for req in calls if req.url.path.endswith("/telecounting")]
    assert detail_calls == [EQUIPMENT + "fixture-inverter/telecounting", EQUIPMENT + "fixture-child-a/telecounting"]
    assert max(i for i, req in enumerate(calls) if req.url.path.endswith("/telemetry")) < next(
        i for i, req in enumerate(calls) if req.url.path == EQUIPMENT + "fixture-child-a/telecounting"
    )
    call_count = len(calls)

    def equipment(serial):
        response = client.get(f"/api/devices/{devices[serial].id}")
        assert response.status_code == 200
        return response.json()

    bank = equipment("fixture-bank")
    assert bank["latest"]["samples"] == equipment("fixture-logger")["latest"]["samples"] == []
    assert bank["latest"].get("reported") is None
    inverter_bank = equipment("fixture-inverter")["related_equipment"]["children"][0]
    assert inverter_bank["reading"]["soc_pct"] is inverter_bank["reading"]["power_kw"] is None
    assert inverter_bank["children"] == bank["related_equipment"]["children"]

    children = {child["port"]: child for child in inverter_bank["children"]}
    first, second = children["1"]["reading"], children["2"]["reading"]
    expected_soc = 39 if detail == "empty_primary" else 0
    expected_power = -1.25 if detail in ("qualified", "empty_primary") else None
    assert (first["soc_pct"], first["power_kw"]) == (expected_soc, expected_power)
    assert (second["soc_pct"], second["power_kw"]) == (81, 0)
    assert first["received_at"] and not first["receipt_expired"] and not first["control_eligible"]
    own = equipment("fixture-child-a")["latest"]
    assert (own["reported"]["battery_soc_pct"], own["reported"]["battery_power_kw"]) == (expected_soc, expected_power)
    assert own["reported"]["source_clock"] is own["reported"]["ac_kw"] is None
    extra = {point["metric"]: point for point in own["samples"] if ".telecounting:" in point["metric"]}
    expected_samples = {}
    if expected_power is not None:
        expected_samples["goodwe.telecounting:telecounting_real:pBat"] = (-1.25, "kW")
    if detail == "empty_primary":
        expected_samples["goodwe.telecounting:telecounting_real:soc"] = (39, "%")
    assert {key: (point["value"], point["unit"]) for key, point in extra.items()} == expected_samples
    assert all(point["source_timestamp"] is None and point["quality"] == "UNVERIFIED" for point in extra.values())
    assert len(calls) == call_count
    assert not controller.store.commands()


@pytest.mark.parametrize("bank_detail", ["own", "partial", "offline", "hidden", "duplicate", "wrong_scope", "http_error"])
def test_reads_fresh_exact_bank_and_logger_details_in_controller(local, monkeypatch, bank_detail):
    client, controller = local
    headers = login(local)
    controller.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    bank_reads = 0
    update_time = "2026-11-29 08:00:00"

    def respond(req):
        nonlocal bank_reads
        path = req.url.path
        if path == EQUIPMENT + "fixture-inverter/relatedDevices":
            assert req.method == "GET" and not req.content
            assert dict(req.url.params) == {
                "sn": "fixture-inverter", "deviceType": "INVERTER", "pwId": "fixture-plant",
            }
            bank_reads += 1
            bank = {"sn": "fixture-bank", "type": "BATTERY_BANK", "soc": 91, "pbat": 20,
                    "isConnected": True, "status": 1, "relatedDevices": [
                        {"sn": "fixture-child", "type": "BAT_SYS", "soc": 88, "pbat": 17},
                    ]}
            if bank_reads == 1:
                return envelope([bank])
            bank.update(soc=0, pbat=-1.75)
            if bank_detail == "offline":
                bank.update(status=0)
            elif bank_detail == "hidden":
                bank.update(hideSoc=True, pbat="1.75")
            elif bank_detail == "duplicate":
                return envelope([bank, {**bank, "type": "BAT_SYS"}])
            elif bank_detail == "wrong_scope":
                return envelope([{**bank, "sn": "other-bank", "relatedDevices": [bank]}])
            elif bank_detail == "http_error":
                return httpx.Response(502)
            return envelope([bank])
        if path == EQUIPMENT + "fixture-bank/telemetry":
            return envelope([group("battery", ("soc", 42, "%"))] if bank_detail == "partial" else [])
        if path == EQUIPMENT + "fixture-logger/telemetry":
            return envelope(None)
        if path == EQUIPMENT + "fixture-logger/information":
            assert req.method == "GET" and not req.content
            assert dict(req.url.params) == {"deviceType": "DATA_LOGGER", "pwId": "fixture-plant", "metrics": "updateTime"}
            return envelope([
                {"code": "sn", "data": "fixture-logger"},
                {"code": "updateTime", "data": update_time},
                {"code": "simCardNo", "data": "fixture-private-field"},
            ])
        if path == EQUIPMENT + "fixture-child/telemetry":
            return envelope([group("battery", ("soc", 80, "%"), ("pBat", 2, "kW"))])
        return reply(req)

    calls, _ = transport(monkeypatch, controller, respond)
    linked = client.post("/api/connections/goodwe", json=BODY, headers=headers)
    assert linked.status_code == 201
    assert client.post("/api/sync", headers=headers, json={}).status_code == 200
    devices = {d.vendor_id: d for d in controller.devices() if d.integration_id == linked.json()["id"]}
    bank = client.get(f"/api/devices/{devices['fixture-bank'].id}").json()
    logger = client.get(f"/api/devices/{devices['fixture-logger'].id}").json()["latest"]
    child = bank["related_equipment"]["children"][0]["reading"]
    assert bank_reads == 2
    paths = [req.url.path for req in calls]
    assert paths.index(EQUIPMENT + "fixture-child/telemetry") < max(
        i for i, path in enumerate(paths) if path.endswith("/relatedDevices")
    ) < paths.index(EQUIPMENT + "fixture-logger/information")
    assert (child["soc_pct"], child["power_kw"]) == (80, 2)
    expected = {"own": (0, -1.75), "partial": (42, -1.75)}.get(bank_detail)
    latest = bank["latest"]
    if expected is None:
        assert latest["samples"] == [] and latest.get("reported") is None
    else:
        assert (latest["reported"]["battery_soc_pct"], latest["reported"]["battery_power_kw"]) == expected
        assert latest["reported"]["source_clock"] is None
        assert all(point["source_timestamp"] is None and point["quality"] == "UNVERIFIED" for point in latest["samples"])
        assert [point["key"] for point in latest["native"]["dataList"] if point["key"].startswith("relatedDevices:")] == (
            ["relatedDevices:BATTERY_BANK:soc", "relatedDevices:BATTERY_BANK:pbat"] if bank_detail == "own" else
            ["relatedDevices:BATTERY_BANK:pbat"]
        )
    assert logger["native"]["collectionTime"] is None and logger["native"]["deviceState"] is None
    assert [point["value"] for point in logger["native"]["dataList"]] == [update_time]
    assert all(point["value"] is None and point["source_timestamp"] is None for point in logger["samples"])
    assert "fixture-private-field" not in str(logger)
    assert not controller.store.commands()
