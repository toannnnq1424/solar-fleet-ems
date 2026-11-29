import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import (
    PHASE_ITEMS,
    POWER_CURVE,
    POWER_ITEMS,
    STATION_INFO,
    GoodWePlus,
    advertised_phase_items,
    power_curve_rows,
    station_power_curves,
)
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.integration import ReportedPowerPoint
from solar_fleet.observation_history import unpack_payload


@pytest.fixture
def station_calendar(monkeypatch):
    monkeypatch.setattr("solar_fleet.adapters.goodwe_plus.utcnow", lambda: datetime(2026, 10, 8, tzinfo=UTC))


def curve_response():
    return {
        "dataList": [
            {
                "item": item,
                "unit": unit,
                "powerData": [
                    {"tp": "2026-10-08 00:00:00", "power": value},
                    {"tp": "2026-10-08 00:01:00", "power": None},
                ],
            }
            for item, unit, value in (
                ("pSystem", "kW", 0),
                ("pConsum", "kW", 2.5),
                ("pBat", "kW", -1),
                ("pGrid", "kW", -3.5),
                ("soc", "%", 41),
            )
        ]
    }


def curve_reply(req):
    if req.url.path == STATION_INFO:
        return envelope(
            {
                "stationId": "fixture-plant",
                "timeZone": "UTC+07:00",
                "timespan": -7.0,
                "latitude": "10.0",
                "longitude": "106.0",
            }
        )
    if req.url.path == POWER_CURVE:
        body = json.loads(req.content)
        assert body["timeZone"] == -7 and body["timeScale"] == 1
        return envelope(curve_response())
    return reply(req)


def phase_response():
    body = curve_response()
    for item, value in zip(PHASE_ITEMS, (0, 1, 1.5, -1, -3, .5), strict=True):
        body["dataList"].append({"item": item, "unit": "kW", "powerData": [
            {"tp": "2026-10-08 00:00:00", "power": value},
            {"tp": "2026-10-08 00:01:00", "power": None}]})
    return body


def test_phase_rows_units_signs_no_total_replacement():
    rows, status = station_power_curves(phase_response(), "2026-10-08", "UTC+07:00", PHASE_ITEMS)
    assert status == "REPORTED"
    assert rows[0]["values"]["load_a_w"] == 0
    assert rows[0]["values"]["load_c_w"] == 1500
    assert rows[0]["values"]["grid_b_w"] == 3000
    assert rows[0]["values"]["grid_c_w"] == -500
    assert all(v is None for v in rows[1]["values"].values())
    assert ReportedPowerPoint.model_validate(rows[0]).values["grid_c_w"] == -500
    only_phase = {"dataList": phase_response()["dataList"][5:]}
    rows, _ = station_power_curves(only_phase, "2026-10-08", "UTC+07:00", PHASE_ITEMS)
    assert "load_w" not in rows[0]["values"] and "grid_w" not in rows[0]["values"]


@pytest.mark.parametrize("error", ["unit", "duplicate_item", "duplicate_time", "outside_day", "oversize"])
def test_bad_optional_phase_keeps_valid_core(error):
    body = phase_response()
    item = body["dataList"][5]
    if error == "unit":
        item["unit"] = "W"
    if error == "duplicate_item":
        body["dataList"].append(item)
    if error == "duplicate_time":
        item["powerData"].append(item["powerData"][0])
    if error == "outside_day":
        item["powerData"][0]["tp"] = "2026-10-07 00:00:00"
    if error == "oversize":
        item["powerData"] *= 751
    rows, status = station_power_curves(body, "2026-10-08", "UTC+07:00", PHASE_ITEMS)
    assert status == "UNAVAILABLE"
    assert rows == power_curve_rows(curve_response(), "2026-10-08", "UTC+07:00")


def test_no_advertisement_no_phase_and_no_fake_zero():
    for meta in ({}, {"chartMap": []}, {"chartMap": {"power_chart": []}},
                 {"chartMap": {"power_chart": "pPhAGrid" * 1000}}):
        assert advertised_phase_items(meta) == {}
    assert list(advertised_phase_items({"chartMap": {"power_chart": "pPhAGrid,unknown,soc"}})) == ["pPhAGrid"]
    rows, status = station_power_curves(phase_response(), "2026-10-08", "UTC+07:00", {})
    assert status == "UNAVAILABLE" and len(rows[0]["values"]) == 5
    rows, status = station_power_curves(curve_response(), "2026-10-08", "UTC+07:00", PHASE_ITEMS)
    assert status == "EMPTY" and "load_a_w" not in rows[0]["values"]


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1])
def test_phase_model_rejects_nonfinite_and_negative_load(value):
    with pytest.raises(ValueError):
        ReportedPowerPoint(timestamp="2026-10-08T00:00:00Z", values={"load_a_w": value})


async def test_only_advertised_phase_requested_and_cache_invalidates_on_metadata_change(station_calendar):
    requested = []

    def handler(req):
        if req.url.path == STATION_INFO:
            assert json.loads(req.content) == {} and req.url.params["stationId"] == "fixture-plant"
            return envelope({"stationId": "fixture-plant", "timeZone": "UTC+07:00", "timespan": -7,
                             "chartMap": {"power_chart": "pPhAGrid,unrecognizedCode"}})
        if req.url.path == POWER_CURVE:
            requested.append(json.loads(req.content)["items"])
            return envelope(phase_response())
        return curve_reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        first = await adapter.station_report("fixture-plant")
        assert first.phase_curve_status == "REPORTED"
        assert list(first.power_curve[0].values) == [v[0] for v in POWER_ITEMS.values()] + ["grid_a_w"]
        assert requested == [[*POWER_ITEMS, "pPhAGrid"]]
        adapter.info_cache["fixture-plant"][1]["chartMap"]["power_chart"] = "pConsumPhB"
        second = await adapter.station_report("fixture-plant")
        assert requested[-1] == [*POWER_ITEMS, "pConsumPhB"]
        assert "grid_a_w" not in second.power_curve[0].values
        assert second.power_curve[0].values["load_b_w"] == 1000


def test_curve_units_signs_zero_missing_and_timestamp():
    rows = power_curve_rows(curve_response(), "2026-10-08", "UTC+07:00")
    assert rows[0]["timestamp"] == "2026-10-07T17:00:00+00:00"
    assert rows[0]["values"] == {
        "pv_w": 0,
        "load_w": 2500,
        "battery_w": 1000,
        "grid_w": 3500,
        "battery_soc": 41,
    }
    assert all(value is None for value in rows[1]["values"].values())


@pytest.mark.parametrize(
    "error", ["unit", "duplicate_item", "duplicate_time", "outside_day", "no_zone", "oversize"]
)
def test_curve_rejects_ambiguous_or_wrong_contract(error):
    body = curve_response()
    zone = "UTC+07:00"
    if error == "unit":
        body["dataList"][0]["unit"] = "W"
    if error == "duplicate_item":
        body["dataList"].append(body["dataList"][0])
    if error == "duplicate_time":
        body["dataList"][0]["powerData"].append(body["dataList"][0]["powerData"][0])
    if error == "outside_day":
        body["dataList"][0]["powerData"][0]["tp"] = "2026-10-07 23:59:00"
    if error == "no_zone":
        zone = None
    if error == "oversize":
        body["dataList"][0]["powerData"] *= 751
    with pytest.raises(VendorError, match="vendor_invalid_power_curve"):
        power_curve_rows(body, "2026-10-08", zone)


async def test_curve_cached_and_metadata_scoped(station_calendar):
    calls = []

    def handler(req):
        calls.append(req.url.path)
        return curve_reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match="station_discovery_required"):
            await adapter.read(POWER_CURVE, body={"stationId": "other"})
        await adapter.stations()
        first = await adapter.station_report("fixture-plant")
        second = await adapter.station_report("fixture-plant")
        assert first.power_curve == second.power_curve and len(first.power_curve) == 2
        assert calls.count(POWER_CURVE) == calls.count(STATION_INFO) == 1
        assert first.latitude == 10 and first.longitude == 106


def test_curve_archive_and_scoped_projection(local, monkeypatch, station_calendar):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl, curve_reply)
    account = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    client.post("/api/sync", json={}, headers=headers)
    site = next(s for s in ctl.store.list("site") if s.get("integration_id") == account)
    report = client.get("/api/sites/" + site["id"] + "/vendor-report").json()["report"]
    assert report["power_curve_status"] == "REPORTED" and len(report["power_curve"]) == 2
    assert report["control_eligible"] is False
    receipts = ctl.store.db.execute(
        "SELECT kind,body,p.hash FROM observation_receipts r JOIN observation_payloads p "
        "ON p.site_id=r.site_id AND p.hash=r.payload_hash WHERE r.site_id=? AND r.kind LIKE 'station_%'",
        (site["id"],),
    ).fetchall()
    assert len([r for r in receipts if r["kind"] == "station_power_curve"]) == 1
    assert all("power_curve" not in json.loads(unpack_payload(r["body"], r['hash']))["native"] for r in receipts if r["kind"] == "station_report")
    assert ctl.store.commands() == []


def test_curve_archive_deltas_survive_missing_response(local, monkeypatch, station_calendar):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl, curve_reply)
    original = GoodWePlus.station_report
    mode = "initial"

    async def station_report(adapter, station_id, *, current=None):
        report = await original(adapter, station_id, current=current)
        if mode == "missing":
            return report.model_copy(update={"power_curve": [], "power_curve_status": "UNAVAILABLE"})
        if mode == "corrected":
            points = [p.model_copy(deep=True) for p in report.power_curve]
            points[0].values["load_w"] = 2600
            points.append(points[0].model_copy(update={"timestamp": "2026-10-07T17:02:00+00:00"}))
            return report.model_copy(update={"power_curve": points})
        return report

    monkeypatch.setattr(GoodWePlus, "station_report", station_report)
    account = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    site = next(s for s in ctl.store.list("site") if s.get("integration_id") == account)

    def sync():
        age = (utcnow() - timedelta(seconds=301)).isoformat()
        row = ctl.store.get("station_report", site["id"])
        state = ctl.store.get("integration_state", account)
        ctl.store.put("station_report", site["id"], {**row, "received_at": age})
        ctl.store.put("integration_state", account, {**state, "last_attempt": age})
        # This synthetic cycle represents >5 minutes later. Expire its in-memory
        # one-minute call budget as well, without weakening production limits.
        ctl.budgets.events.clear()
        ctl.last_poll = 0
        assert client.post("/api/sync", json={}, headers=headers).status_code == 200
        assert ctl.store.get("integration_state", account)["state"] == "CONNECTED"

    def curves():
        rows = ctl.store.db.execute(
            "SELECT body,p.hash FROM observation_receipts r JOIN observation_payloads p "
            "ON p.site_id=r.site_id AND p.hash=r.payload_hash "
            "WHERE r.site_id=? AND r.kind='station_power_curve' ORDER BY r.rowid",
            (site["id"],),
        ).fetchall()
        return [json.loads(unpack_payload(row["body"], row['hash']))["native"]["points"] for row in rows]

    sync()  # unchanged
    assert len(curves()) == 1
    mode = "missing"
    sync()
    assert ctl.reported_station(site["id"])["power_curve"] == []
    mode = "initial"
    sync()  # recovered: do not re-archive the entire day
    assert len(curves()) == 1
    mode = "corrected"
    sync()
    snapshots = curves()
    assert [len(points) for points in snapshots] == [2, 2]
    assert snapshots[0][0]["values"]["load_w"] == 2500  # immutable original
    assert snapshots[1][0]["values"]["load_w"] == 2600
    assert snapshots[1][1]["timestamp"] == "2026-10-07T17:02:00+00:00"
    sync()
    assert len(curves()) == 2
    assert "curve_checkpoint" not in ctl.reported_station(site["id"])
    assert len(ctl.store.get("station_report", site["id"])["curve_checkpoint"]) == 3
    assert ctl.store.commands() == []
