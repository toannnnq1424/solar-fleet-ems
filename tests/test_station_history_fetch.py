"""Explicit historical reads are fixture-only; never dispatch or renew live data."""

import asyncio
import copy
from dataclasses import replace
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import VendorError
from solar_fleet.station_history_contract import StationHistoryQuery, StationHistoryReport, history_days

NOW = datetime(2026, 10, 23, 0, 30, tzinfo=UTC)
PATH = "/api/sites/sim-site/station-history/fetch"


async def close_adapter():
    pass


def report(day="2026-10-22"):
    return StationHistoryReport(station_id="P", day=day, source_timezone="UTC+07:00", power_curve=[
        {"timestamp": day + "T00:00:00+07:00", "values": {"pv_w": 0.0, "grid_w": -1200.0}},
        {"timestamp": day + "T00:01:00+07:00", "values": {"pv_w": None}}])


def setup(local, monkeypatch):
    client, ctl = local
    monkeypatch.setattr("solar_fleet.station_history_fetch.utcnow", lambda: NOW)
    site = ctl.store.get("site", "sim-site")
    ctl.store.put("site", "sim-site", {**site, "integration_id": "I", "vendor_id": "P", "source": "VENDOR_CLOUD"})
    ctl.store.put("integration", "I", {"id": "I", "enabled": True, "vendor": "SIMULATOR", "credential_revision": "A"})
    ctl.store.put("station_report", "sim-site", {"integration_id": "I", "credential_revision": "A",
        "report": {"station_id": "P", "source_timezone": "UTC+07:00", "source_clock": "2026-10-23 07:00:00",
                   "power": {"pv_w": 999.0}}})
    calls = []

    async def reader(station, day):
        calls.append((station, day))
        return report(day)

    adapter = SimpleNamespace(station_history=reader, close=close_adapter)
    ctl.adapters["I"] = adapter
    return client, ctl, adapter, calls


def test_one_day_stored_without_mutating_live_or_command_state(local, monkeypatch):
    client, ctl, _, calls = setup(local, monkeypatch)
    headers = login(local)
    before = copy.deepcopy(ctl.store.get("station_report", "sim-site"))
    capability = client.get("/api/sites/sim-site/station-history").json()
    assert capability["fetch_available"] and capability["fetch_max_day"] == "2026-10-22"
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=headers)
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["archived"] and data["archive_state"] == "STORED"
    assert data["source"] == "VENDOR_CLOUD" and not data["control_eligible"]
    assert data["power_curve"][0]["values"] == {"pv_w": 0, "grid_w": -1200}
    assert data["power_curve"][1]["values"]["pv_w"] is None
    assert "station_id" not in data and data["source_clock"] == "2026-10-22"
    assert ctl.store.get("station_report", "sim-site") == before
    saved = client.get("/api/sites/sim-site/station-history?day=2026-10-22").json()
    assert saved["power_curve"] == data["power_curve"]
    assert calls == [("P", "2026-10-22")]
    assert ctl.store.commands() == [] and ctl.store.verify_audit()
    # No transparent refetch on another identical request or GET.
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 409
    assert calls == [("P", "2026-10-22")]


@pytest.mark.parametrize("account", ["viewer", "operator", "engineer", "scoped-admin", "other"])
def test_fetch_requires_global_refresh_authority_not_control_role(local, monkeypatch, account):
    client, _, _, calls = setup(local, monkeypatch)
    headers = login(local, account)
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 403
    if account != "other":
        assert client.get("/api/sites/sim-site/station-history").json()["fetch_available"] is False
    assert not calls


def test_session_csrf_and_unknown_source_cannot_call_adapter(local, monkeypatch):
    client, ctl, _, calls = setup(local, monkeypatch)
    assert client.post(PATH, json={"day": "2026-10-22"}).status_code in (401, 403)
    login(local)
    assert client.post(PATH, json={"day": "2026-10-22"}).status_code == 403
    headers = login(local)
    config = ctl.store.get("integration", "I")
    ctl.store.put("integration", "I", {**config, "enabled": False})
    assert not client.get("/api/sites/sim-site/station-history").json()["fetch_available"]
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 409
    assert not calls


def test_no_optional_reader_does_not_offer_or_open_vendor_history(local, monkeypatch):
    client, ctl, _, calls = setup(local, monkeypatch)
    ctl.adapters["I"] = SimpleNamespace(close=close_adapter)
    headers = login(local)
    assert client.get("/api/sites/sim-site/station-history").json()["fetch_available"] is False
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 409
    assert not calls


def test_regular_collection_during_fetch_is_not_replaced_or_retimestamped(local, monkeypatch):
    client, ctl, adapter, _ = setup(local, monkeypatch)
    async def reader(station, day):
        row = ctl.store.get("station_report", "sim-site")
        row["report"].update(power={"pv_w": 1001.0}, source_clock="2026-10-23 07:01:00")
        ctl.store.put("station_report", "sim-site", row)
        return report(day)
    adapter.station_history = reader
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=login(local))
    assert response.status_code == 200
    live = ctl.store.get("station_report", "sim-site")["report"]
    assert live["power"] == {"pv_w": 1001.0} and live["source_clock"] == "2026-10-23 07:01:00"


def test_empty_vendor_day_is_not_marked_saved_or_complete(local, monkeypatch):
    client, ctl, adapter, _ = setup(local, monkeypatch)
    async def empty(station, day):
        return StationHistoryReport(station_id=station, day=day, source_timezone="UTC+07:00", power_curve=[])
    adapter.station_history = empty
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=login(local))
    assert response.status_code == 200
    value = response.json()
    assert value["state"] == "EMPTY" and value["archive_state"] == "EMPTY"
    assert not value["archived"] and value["available_dates"] == [] and not value["coverage_complete"]
    assert ctl.store.db.execute("SELECT count(*) FROM observation_receipts").fetchone()[0] == 0


@pytest.mark.parametrize("day", ["2026-10-23", "2026-10-24", "2026-09-21", "2026-02-30", "bad", "x" * 200])
def test_bounded_completed_day_only_before_network(local, monkeypatch, day):
    client, _, _, calls = setup(local, monkeypatch)
    assert client.post(PATH, json={"day": day}, headers=login(local)).status_code in (409, 422)
    assert not calls


@pytest.mark.parametrize("change", ["site", "site_aba", "credentials_aba", "disabled", "adapter", "session", "zone"])
def test_authority_fence_across_await_and_aba(local, monkeypatch, change):
    client, ctl, adapter, _ = setup(local, monkeypatch)
    async def reader(station, day):
        if change in ("site", "site_aba"):
            row = ctl.store.get("site", "sim-site")
            ctl.store.put("site", "sim-site", {**row, "vendor_id": "foreign"})
            if change == "site_aba":
                ctl.store.put("site", "sim-site", row)
        elif change == "credentials_aba":
            row = ctl.store.get("integration", "I")
            ctl.store.put("integration", "I", {**row, "credential_revision": "B"})
            ctl.store.put("integration", "I", row)
        elif change == "disabled":
            ctl.store.put("integration", "I", {**ctl.store.get("integration", "I"), "enabled": False})
        elif change == "adapter":
            ctl.adapters["I"] = SimpleNamespace(close=close_adapter)
        elif change == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        elif change == "zone":
            row = ctl.store.get("station_report", "sim-site")
            row["report"]["source_timezone"] = "UTC+08:00"
            ctl.store.put("station_report", "sim-site", row)
        await asyncio.sleep(0)
        return report(day)
    adapter.station_history = reader
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=login(local))
    assert response.status_code in (401, 403, 409)
    assert ctl.store.db.execute("SELECT count(*) FROM observation_receipts").fetchone()[0] == 0
    assert not ctl.store.commands()


@pytest.mark.parametrize("mutation", ["day", "station", "zone", "control", "quality", "nan", "duplicate", "naive"])
def test_mutated_result_revalidated_no_archival(local, monkeypatch, mutation):
    client, ctl, adapter, _ = setup(local, monkeypatch)
    async def reader(station, day):
        value = report(day)
        if mutation == "day":
            value.day = "2026-10-21"
        elif mutation == "station":
            value.station_id = "foreign"
        elif mutation == "zone":
            value.source_timezone = "UTC+08:00"
        elif mutation == "control":
            value.control_eligible = True
        elif mutation == "quality":
            value.quality = "GOOD"
        elif mutation == "nan":
            value.power_curve[0].values["pv_w"] = float("nan")
        elif mutation == "duplicate":
            value.power_curve.append(value.power_curve[0])
        elif mutation == "naive":
            value.power_curve[0].timestamp = "2026-10-22T00:00:00"
        return value
    adapter.station_history = reader
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=login(local))
    assert response.status_code == 409
    assert ctl.store.db.execute("SELECT count(*) FROM observation_receipts").fetchone()[0] == 0


def test_backpressure_returns_unsaved_data_without_raising_quota_or_changing_latest(local, monkeypatch):
    client, ctl, _, _ = setup(local, monkeypatch)
    before = ctl.store.get("station_report", "sim-site")
    ctl.store.archive_limits = replace(ctl.store.archive_limits, receipts=0)
    response = client.post(PATH, json={"day": "2026-10-22"}, headers=login(local))
    assert response.status_code == 200, response.text
    assert response.json()["archive_state"] == "BACKPRESSURE" and not response.json()["archived"]
    assert response.json()["power_curve"]
    assert ctl.store.get("station_report", "sim-site") == before
    assert ctl.store.db.execute("SELECT count(*) FROM observation_receipts").fetchone()[0] == 0
    assert ctl.store.archive_limits.receipts == 0


def test_failed_read_not_retried_and_slot_released(local, monkeypatch):
    client, ctl, adapter, calls = setup(local, monkeypatch)
    async def reader(station, day):
        calls.append((station, day))
        raise VendorError("vendor_rate_limited")
    adapter.station_history = reader
    headers = login(local)
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 409
    assert client.post(PATH, json={"day": "2026-10-22"}, headers=headers).status_code == 409
    async def success(station, day):
        return report(day)
    adapter.station_history = success
    assert client.post(PATH, json={"day": "2026-10-21"}, headers=headers).status_code == 200
    assert len(calls) == 1 and not ctl.store.commands()


def test_concurrent_day_fetch_is_rejected_and_cancel_releases_slot(local, monkeypatch):
    from solar_fleet.domain import SafetyError
    from solar_fleet.security import session_user
    from solar_fleet.station_history_fetch import StationHistoryFetch

    client, ctl, adapter, calls = setup(local, monkeypatch)
    login(local)
    token = client.cookies.get("solar_session")
    who = session_user(ctl.store, token)[0]
    request = SimpleNamespace(cookies={"solar_session": token})
    service = StationHistoryFetch(ctl)

    async def run():
        entered, release = asyncio.Event(), asyncio.Event()
        async def wait(station, day):
            calls.append((station, day))
            entered.set()
            await release.wait()
            return report(day)
        adapter.station_history = wait
        first = asyncio.create_task(service.fetch("sim-site", "2026-10-22", who, request))
        await entered.wait()
        with pytest.raises(SafetyError, match="station_history_read_busy"):
            await service.fetch("sim-site", "2026-10-21", who, request)
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        assert service.active == set()
        release.set()
        second = await service.fetch("sim-site", "2026-10-21", who, request)
        assert second["archived"]
    asyncio.run(run())
    assert calls == [("P", "2026-10-22"), ("P", "2026-10-21")]


@pytest.mark.parametrize("payload", [{"day": "2026-10-22", "force": True}, {"day": True}, {"day": "20261022"}])
def test_query_shape_cannot_escape_bounds(payload):
    with pytest.raises(ValueError):
        StationHistoryQuery.model_validate(payload)


def test_window_uses_station_not_host_calendar():
    assert history_days("UTC-07:00", NOW) == ("2026-09-21", "2026-10-21")
    assert history_days("UTC+07:00", NOW) == ("2026-09-22", "2026-10-22")
    for zone in (None, "UTC+14:01", "x" * 5000):
        with pytest.raises(ValueError):
            history_days(zone, NOW)
