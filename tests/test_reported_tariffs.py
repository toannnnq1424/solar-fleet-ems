"""Typed tariff observations and scoped RAM-only reads; synthetic accounts only."""

import asyncio
import copy
from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_station_backfill import DAY, STATION
from test_goodwe_station_backfill import make_adapter as make_adapter
from test_workspaces import PASSWORD, login
from test_workspaces import local as local

from solar_fleet.adapters.goodwe_tariffs import TARIFF_CURVE, tariff_rows
from solar_fleet.controller import entity_id
from solar_fleet.domain import Role, VendorError, utcnow
from solar_fleet.reported_tariffs import TariffReport
from solar_fleet.security import create_user, session_user
from solar_fleet.station_history_fetch import StationHistoryFetch


def raw_prices(day=DAY):
    return {
        "stationId": STATION,
        "dataList": [
            {
                "item": item,
                "currency": "EUR",
                "powerData": [
                    {"tp": day + " 00:00:00", "price": first},
                    {"tp": day + " 00:05:00", "price": second},
                ],
            }
            for item, first, second in [("buy", "0", "0.21"), ("sell", "-0.15", None)]
        ],
    }


def test_exact_units_currency_signs_missing_and_independent_clock():
    result = tariff_rows(raw_prices(), STATION, DAY, "UTC+07:00", ZoneInfo("Asia/Ho_Chi_Minh"))
    assert result.currency == "EUR" and result.control_eligible is False
    assert result.points[0].timestamp == "2026-10-21T17:00:00+00:00"
    assert result.points[0].values == {"buy": 0, "sell": -0.15}
    assert result.points[1].values == {"buy": 0.21, "sell": None}


@pytest.mark.parametrize(
    "case",
    [
        "missing_list",
        "huge_series",
        "duplicate_series",
        "duplicate_point",
        "mixed_currency",
        "bad_currency",
        "missing_currency",
        "foreign_root",
        "foreign_series",
        "foreign_point",
        "wrong_day",
        "offset",
        "bad_clock",
        "object_point",
        "unknown_only",
        "unscoped_clock",
    ],
)
def test_parser_rejects_ambiguous_or_foreign_contract_without_echo(case):
    data = raw_prices()
    zone = "UTC+07:00"
    if case == "missing_list":
        data = {}
    elif case == "huge_series":
        data["dataList"] *= 33
    elif case == "duplicate_series":
        data["dataList"].append(copy.deepcopy(data["dataList"][0]))
    elif case == "duplicate_point":
        data["dataList"][0]["powerData"] *= 2
    elif case == "mixed_currency":
        data["dataList"][1]["currency"] = "USD"
    elif case == "bad_currency":
        data["dataList"][0]["currency"] = "PRIVATE_CANARY"
    elif case == "missing_currency":
        data["dataList"][0].pop("currency")
    elif case == "foreign_root":
        data["stationId"] = "foreign"
    elif case == "foreign_series":
        data["dataList"][0]["stationId"] = "foreign"
    elif case == "foreign_point":
        data["dataList"][0]["powerData"][0]["stationId"] = "foreign"
    elif case == "wrong_day":
        data["dataList"][0]["powerData"][0]["tp"] = "2026-10-21 23:59:00"
    elif case == "offset":
        data["dataList"][0]["powerData"][0]["tp"] = DAY + " 00:00:00+08:00"
    elif case == "bad_clock":
        data["dataList"][0]["powerData"][0]["tp"] = "PRIVATE_CANARY"
    elif case == "object_point":
        data["dataList"][0]["powerData"][0] = {}
    elif case == "unknown_only":
        data["dataList"] = [{"item": "forecast", "powerData": []}]
    elif case == "unscoped_clock":
        zone = "Unknown/Zone"
    with pytest.raises(VendorError) as error:
        tariff_rows(data, STATION, DAY, zone, ZoneInfo("Asia/Ho_Chi_Minh"))
    assert str(error.value) == "vendor_invalid_tariff_curve"


def test_empty_is_distinct_from_zero_and_nonfinite_is_missing():
    assert tariff_rows({"dataList": []}, STATION, DAY, "UTC+07:00", ZoneInfo("Asia/Ho_Chi_Minh")).points == []
    data = raw_prices()
    data["dataList"][0]["powerData"][0]["price"] = "NaN"
    result = tariff_rows(data, STATION, DAY, "UTC+07:00", ZoneInfo("Asia/Ho_Chi_Minh"))
    assert result.points[0].values["buy"] is None
    data["dataList"][0]["powerData"][0]["price"] = True
    assert (
        tariff_rows(data, STATION, DAY, "UTC+07:00", ZoneInfo("Asia/Ho_Chi_Minh")).points[0].values["buy"]
        is None
    )


@pytest.mark.parametrize("day", [DAY, "2026-10-23"])
async def test_explicit_reader_uses_official_price_request_and_no_power_request(make_adapter, day):
    async def response(request):
        if request.url.path == TARIFF_CURVE:
            assert __import__("json").loads(request.content) == {
                "stationId": STATION,
                "startTime": day + " 00:00:00",
                "endTime": day + " 23:59:59",
                "timeScale": 5,
            }
            return httpx.Response(200, json={"code": "00000", "data": raw_prices(day)})

    async with make_adapter(on_request=response) as (adapter, calls):
        result = await adapter.station_tariffs(STATION, day)
        assert isinstance(result, TariffReport) and result.day == day
        assert [c.url.path for c in calls] == [
            "/web/sems/sems-plant/api/portal/stations/basic/info",
            TARIFF_CURVE,
        ]


@pytest.mark.parametrize("stage", ["info", "prices"])
async def test_reader_fences_discovery_aba_during_both_reads(make_adapter, stage):
    async def response(request):
        if (stage == "info" and request.url.path.endswith("/basic/info")) or (
            stage == "prices" and request.url.path == TARIFF_CURVE
        ):
            adapter.device_routes = dict(adapter.device_routes)
        if request.url.path == TARIFF_CURVE:
            return httpx.Response(200, json={"code": "00000", "data": raw_prices()})

    async with make_adapter(on_request=response) as (adapter, calls):
        with pytest.raises(VendorError, match="vendor_station_identity_invalid"):
            await adapter.station_tariffs(STATION, DAY)


def setup(local, monkeypatch):
    client, ctl = local
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    headers = login(local)
    transport(monkeypatch, ctl)
    iid = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    d = next(d for d in ctl.devices() if d.integration_id == iid and d.type == "INVERTER")
    row = ctl.store.get('station_report', d.site_id)
    ctl.store.put('station_report', d.site_id, {**row, 'report':{**row['report'], 'source_timezone':'UTC+07:00'}})
    adapter = ctl.adapters[iid]
    calls = []

    async def reader(station, day):
        calls.append((station, day))
        return TariffReport(
            station_id=station,
            day=day,
            source_timezone="UTC+07:00",
            currency="EUR",
            points=[{"timestamp": day + "T00:00:00+07:00", "values": {"buy": 0.0, "sell": -0.15}}],
        )

    monkeypatch.setattr(adapter, "station_tariffs", reader)
    day = utcnow().astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
    return client, ctl, headers, d, adapter, calls, day


def test_scoped_get_never_calls_vendor_and_explicit_read_is_ram_only(local, monkeypatch):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    path = f"/api/sites/{d.site_id}/tariff-curve"
    empty = client.get(path, params={"day": day}).json()
    assert empty["tariff_curve"] is None and empty["fetch_available"] is True and calls == []
    result = client.post(path + "/fetch", headers=headers, json={"day": day})
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["points"][0]["values"] == {"buy": 0, "sell": -0.15}
    assert "station_id" not in data and data["control_eligible"] is False
    again = client.get(path, params={"day": day}).json()["tariff_curve"]
    assert (
        again["received_at"] == data["received_at"]
        and again["receipt_valid_until"] == data["receipt_valid_until"]
    )
    assert len(calls) == 1
    retry = client.post(path + "/fetch", headers=headers, json={"day": day})
    assert retry.status_code == 409 and retry.json()["error"] == "station_history_read_cooldown"
    assert len(calls) == 1 and ctl.store.commands() == []
    assert ctl.store.db.execute("SELECT count(*) FROM samples").fetchone()[0] == 0
    assert (
        ctl.store.db.execute(
            "SELECT count(*) FROM entities WHERE kind IN ('observation_receipt','vendor_payload','tariff_curve')"
        ).fetchone()[0]
        == 0
    )
    assert len(ctl.store.audit_rows("station_tariff_read")) == 1


@pytest.mark.parametrize("change", ["binding", "credentials_aba", "session"])
def test_changed_authority_during_read_cannot_release_or_cache_prices(local, monkeypatch, change):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    original = adapter.station_tariffs

    async def revoke(station, day):
        result = await original(station, day)
        if change == "binding":
            key = entity_id(d.integration_id, "binding", d.vendor_id)
            row = ctl.store.get("binding", key)
            ctl.store.put("binding", key, {**row, "telemetry_enabled": False})
        elif change == "credentials_aba":
            row = ctl.store.get("integration", d.integration_id)
            ctl.store.put("integration", d.integration_id, {**row, "credential_revision": "CHANGED"})
            ctl.store.put("integration", d.integration_id, row)
        else:
            ctl.store.db.execute("DELETE FROM sessions")
        return result

    monkeypatch.setattr(adapter, "station_tariffs", revoke)
    result = client.post(f"/api/sites/{d.site_id}/tariff-curve/fetch", headers=headers, json={"day": day})
    assert result.status_code == 409 and "points" not in result.json()
    assert not ctl.store.commands()


def test_viewer_reads_only_own_cached_curve_and_cannot_fetch(local, monkeypatch):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    path = f"/api/sites/{d.site_id}/tariff-curve"
    assert client.post(path + "/fetch", headers=headers, json={"day": day}).status_code == 200
    create_user(ctl.store, "tariff-viewer", PASSWORD, Role.VIEWER, [d.site_id])
    viewer = login(local, "tariff-viewer")
    own = client.get(path, params={"day": day}).json()
    assert own["tariff_curve"]["points"][0]["values"]["buy"] == 0 and own["fetch_available"] is False
    assert client.post(path + "/fetch", headers=viewer, json={"day": day}).status_code == 403
    assert client.get("/api/sites/other-site/tariff-curve").status_code == 403
    assert len(calls) == 1


@pytest.mark.parametrize("delta", [-32, 1])
def test_outside_day_window_and_extra_fields_do_not_read(local, monkeypatch, delta):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    out = (datetime.fromisoformat(day).date() + timedelta(days=delta)).isoformat()
    assert (
        client.post(
            f"/api/sites/{d.site_id}/tariff-curve/fetch", headers=headers, json={"day": out}
        ).status_code
        == 409
    )
    assert (
        client.post(
            f"/api/sites/{d.site_id}/tariff-curve/fetch",
            headers=headers,
            json={"day": day, "currency": "USD"},
        ).status_code
        == 422
    )
    assert (
        client.get(f"/api/sites/{d.site_id}/tariff-curve", params={"day": "PRIVATE_CANARY"}).status_code
        == 422
    )
    assert calls == []


def service_context(local, monkeypatch):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    token = client.cookies.get("solar_session")
    return (
        ctl,
        d,
        adapter,
        calls,
        day,
        StationHistoryFetch(ctl),
        session_user(ctl.store, token)[0],
        SimpleNamespace(cookies={"solar_session": token}),
    )


def test_ram_cache_is_bounded_copied_expires_without_read_or_renewal(local, monkeypatch):
    ctl, d, adapter, calls, day, service, who, request = service_context(local, monkeypatch)
    clock = [1000.0]
    monkeypatch.setattr("solar_fleet.station_history_fetch.time", SimpleNamespace(monotonic=lambda: clock[0]))

    async def fill():
        for offset in range(10):
            selected = (datetime.fromisoformat(day).date() - timedelta(days=offset)).isoformat()
            await service.fetch(d.site_id, selected, who, request, tariffs=True)

    asyncio.run(fill())
    assert len(service.tariff_cache) == 8 and len(calls) == 10
    newest = next(reversed(service.tariff_cache))[1]
    first = service.tariffs(d.site_id, newest, who)["tariff_curve"]
    first["points"][0]["values"]["buy"] = 123
    second = service.tariffs(d.site_id, newest, who)["tariff_curve"]
    assert second["points"][0]["values"]["buy"] == 0
    assert second["received_at"] == first["received_at"]
    clock[0] += 301
    assert service.tariffs(d.site_id, newest, who)["tariff_curve"] is None
    assert service.tariff_cache == {} and len(calls) == 10 and not ctl.store.commands()


def test_successful_cache_is_invalidated_by_binding_aba(local, monkeypatch):
    ctl, d, adapter, calls, day, service, who, request = service_context(local, monkeypatch)
    asyncio.run(service.fetch(d.site_id, day, who, request, tariffs=True))
    key = entity_id(d.integration_id, "binding", d.vendor_id)
    row = ctl.store.get("binding", key)
    ctl.store.put("binding", key, {**row, "telemetry_enabled": False})
    ctl.store.put("binding", key, row)
    assert service.tariffs(d.site_id, day, who)["tariff_curve"] is None
    assert len(calls) == 1


@pytest.mark.parametrize("case", ["failure", "foreign", "wrong_day", "wrong_type"])
def test_failed_or_misrouted_result_is_not_cached_or_replayed(local, monkeypatch, case):
    client, ctl, headers, d, adapter, calls, day = setup(local, monkeypatch)
    original = adapter.station_tariffs

    async def invalid(station, day):
        result = await original(station, day)
        if case == "failure":
            raise VendorError("vendor_rate_limited")
        if case == "foreign":
            result.station_id = "foreign"
        if case == "wrong_day":
            result.day = "2000-01-01"
        return {} if case == "wrong_type" else result

    monkeypatch.setattr(adapter, "station_tariffs", invalid)
    path = f"/api/sites/{d.site_id}/tariff-curve"
    assert client.post(path + "/fetch", headers=headers, json={"day": day}).status_code == 409
    assert client.post(path + "/fetch", headers=headers, json={"day": day}).status_code == 409
    assert client.get(path, params={"day": day}).json()["tariff_curve"] is None
    assert len(calls) == 1 and not ctl.store.commands()
