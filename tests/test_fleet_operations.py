"""Fleet Overview API contract against isolated, synthetic monitoring data."""

from datetime import UTC, datetime, timedelta

import pytest
from test_workspaces import login

from solar_fleet.budgets import LocalRateBudgetExhausted
from solar_fleet.controller import entity_id
from solar_fleet.domain import Sample, Source
from solar_fleet.fleet_operations import MAX_TREND_POINTS, MAX_TREND_SITES, FleetOperations
from solar_fleet.integration import ReportedEnergy, StationReport
from solar_fleet.operational_views import OperationalViews
from solar_fleet.station_history_contract import StationTrendPoint, StationTrendRead
from solar_fleet.vendor_alarm_history import AlarmCalendarWindow, StationOpenAlarmCount

NOW = datetime(2026, 11, 28, 11, tzinfo=UTC)
TRENDS = "/api/fleet/overview-trends"


@pytest.fixture(autouse=True)
def fixed_clock(monkeypatch):
    monkeypatch.setattr("solar_fleet.app.utcnow", lambda: NOW)
    monkeypatch.setattr("solar_fleet.controller.utcnow", lambda: NOW)
    monkeypatch.setattr("solar_fleet.fleet_operations.utcnow", lambda: NOW)
    monkeypatch.setattr("solar_fleet.workspaces.utcnow", lambda: NOW)
    monkeypatch.setattr("solar_fleet.operational_views.utcnow", lambda: NOW)
    monkeypatch.setattr("solar_fleet.analytics_api.utcnow", lambda: NOW)


def cloud_site(ctl, site_id, device_id, vendor):
    store = ctl.store
    site = store.get("site", site_id)
    account = {"id": f"sim-{vendor}-account", "name": "SIMULATOR account", "vendor": vendor,
               "enabled": True, "credential_revision": 1}
    store.put("integration", account["id"], account)
    site.update(vendor=vendor, integration_id=account["id"], vendor_id=site_id,
                source=Source.CLOUD, discovered_at=NOW.isoformat())
    store.put("site", site_id, site)
    device = ctl.device(device_id)
    device = device.model_copy(update={"integration_id": account["id"], "identity": device.identity.model_copy(
        update={"vendor": vendor}), "last_seen": NOW})
    bind(ctl, device)
    return site, account, device


def bind(ctl, device):
    store = ctl.store
    binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
    store.put("device", device.id, device.model_dump(mode="json"))
    store.put("binding", binding_id, {"id": binding_id, "integration_id": device.integration_id,
              "site_id": device.site_id, "device_id": device.id, "vendor_device_sn": device.vendor_id,
              "source": Source.CLOUD, "telemetry_enabled": True})
    return binding_id


def collection_receipt(ctl, device, received=NOW):
    binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
    # The same current context applied by the collector. No vendor request is made.
    ctl.store.put("latest", device.id, {"device_id": device.id, "site_id": device.site_id,
                  "binding_id": binding_id, "source": Source.CLOUD, "received_at": received.isoformat(),
                  "samples": [], "collection_context": ctl._collection_context(device),
                  "collection_has_values": False})


def fleet_site(client, site_id="sim-site"):
    response = client.get("/api/fleet")
    assert response.status_code == 200
    return next(row for row in response.json()["sites"] if row["id"] == site_id)


def trend(client, site_id="sim-site"):
    response = client.get(TRENDS, params={"site_id": site_id})
    assert response.status_code == 200
    return response.json()["trends"][site_id]


def test_selected_overview_reuses_exact_station_read_without_persisting(local):
    client, ctl = local
    site, account, device = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    secondary = ctl.device("other-device").model_copy(update={"vendor_id": "SIMULATOR-SECOND"})
    ctl.store.put("device", secondary.id, secondary.model_dump(mode="json"))
    other, _, _ = cloud_site(ctl, "other-site", "other-device", "Deye")
    calls = []

    class Reader:
        async def close(self):
            pass

        async def station_overview_report(self, station_id):
            calls.append(station_id)
            return StationReport(station_id=station_id, power={"pv_w": 0},
                                 source_clock=NOW.isoformat(), source_timezone="Asia/Ho_Chi_Minh",
                                 calendar_day="2026-11-28", periods={"year": ReportedEnergy(
                                     start_date="2026-01-01", end_date="2026-11-28", generation_kwh=150,
                                 )})

    ctl.adapters[account["id"]] = Reader()
    headers = login(local, "viewer")
    path = f"/api/sites/{site['id']}/overview"
    assert client.post(f"/api/sites/{other['id']}/overview-reading", headers=headers, json={}).status_code == 403
    before = client.get(path + "-summary").json()
    assert before["vendor_report"] is None and before["vendor_overview_read"]["available"]
    first = client.post(path + "-reading", headers=headers, json={})
    assert first.status_code == 200
    assert first.json()["report"]["power"] == {"pv_w": 0}
    assert first.json()["report"]["control_eligible"] is False
    assert client.get(path + "-summary").json()["vendor_report"] == first.json()["report"]
    assert fleet_site(client)["vendor_report"] == first.json()["report"]
    native = client.get(f"/api/sites/{site['id']}/station-energy-period").json()["vendor_report"]
    assert native["periods"]["year"]["generation_kwh"] == 150
    benchmark = client.get("/api/fleet/plants-benchmarking?period=year").json()
    row = next(row for row in benchmark["plants"] if row["id"] == site["id"])
    assert row["period_yield_kwh"] == 150
    assert client.post(path + "-reading", headers=headers, json={}).json() == first.json()
    assert calls == [site["vendor_id"]]
    assert ctl.store.get("station_report", site["id"]) is None
    binding_id = entity_id(account["id"], "binding", device.vendor_id)
    binding = ctl.store.get("binding", binding_id)
    ctl.store.put("binding", binding_id, {**binding, "telemetry_enabled": False})
    assert client.get(path + "-summary").json()["vendor_report"] is None
    assert client.post(path + "-reading", headers=headers, json={}).status_code == 409


def test_overview_returns_budget_retry_delay_without_repeating_read(local):
    client, ctl = local
    site, account, _ = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    calls = []

    class Reader:
        async def close(self):
            pass

        async def station_overview_report(self, station_id):
            calls.append(station_id)
            raise LocalRateBudgetExhausted(17)

    ctl.adapters[account["id"]] = Reader()
    headers = login(local, "viewer")
    path = f"/api/sites/{site['id']}/overview-reading"
    response = client.post(path, headers=headers, json={})
    assert response.status_code == 409
    assert response.json() == {"error": "local_rate_budget_exhausted"}
    assert response.headers["Retry-After"] == "17"
    repeated = client.post(path, headers=headers, json={})
    assert repeated.json() == {"detail": "station_history_read_cooldown"}
    assert 0 < int(repeated.headers["Retry-After"]) <= 17
    assert calls == [site["vendor_id"]]


def test_overview_keeps_same_day_snapshot_during_refresh_without_renewing_it(local, monkeypatch):
    client, ctl = local
    site, account, device = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    clock = NOW
    defer = False
    for module in ("controller", "fleet_operations", "operational_views", "workspaces"):
        monkeypatch.setattr(f"solar_fleet.{module}.utcnow", lambda: clock)

    class Reader:
        async def close(self):
            pass

        async def station_overview_report(self, station_id):
            day = "2026-11-28"
            energy = ReportedEnergy(start_date=day, end_date=day, generation_kwh=0)
            return StationReport(station_id=station_id, source_clock=clock.isoformat(),
                                 source_timezone="Asia/Ho_Chi_Minh", calendar_day=day,
                                 power={"pv_w": 380 if defer else 0}, monitoring_read_deferred=defer,
                                 periods={} if defer else {"today": energy},
                                 daily_energy_status="UNAVAILABLE" if defer else "REPORTED")

    ctl.adapters[account["id"]] = Reader()
    headers = login(local, "viewer")
    path = f"/api/sites/{site['id']}/overview"
    first = client.post(path + "-reading", headers=headers, json={}).json()["report"]
    assert first["measurement_fresh"] and first["power"] == {"pv_w": 0}
    clock += timedelta(seconds=361)
    expiring = client.get(path + "-summary").json()
    assert expiring["vendor_report"]["received_at"] == first["received_at"]
    assert expiring["vendor_report"]["measurement_fresh"] is False
    assert expiring["vendor_report"]["receipt_expired"] is True
    defer = True
    ctl.station_reads.cooldowns.clear()
    partial = client.post(path + "-reading", headers=headers, json={}).json()
    assert partial["report"]["periods"] == {}
    assert partial["prior"]["periods"]["today"]["generation_kwh"] == 0
    assert partial["prior"]["received_at"] == first["received_at"]
    assert client.get(path + "-summary").json()["vendor_overview_prior"] == partial["prior"]
    clock += timedelta(seconds=240)
    assert client.get(path + "-summary").json()["vendor_overview_prior"] is None
    binding_id = entity_id(account["id"], "binding", device.vendor_id)
    ctl.store.put("binding", binding_id, {**ctl.store.get("binding", binding_id), "telemetry_enabled": False})
    invalidated = client.get(path + "-summary").json()
    assert invalidated["vendor_report"] is None and invalidated["vendor_overview_prior"] is None


def test_selected_overview_reads_new_vendor_day_during_previous_day_cooldown(local, monkeypatch):
    client, ctl = local
    site, account, _ = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    ctl.store.put("site", site["id"], {**site, "timezone": "Asia/Ho_Chi_Minh"})
    clock = datetime(2026, 11, 28, 16, 59, 40, tzinfo=UTC)
    calls = []
    for module in ("controller", "fleet_operations", "operational_views", "workspaces"):
        monkeypatch.setattr(f"solar_fleet.{module}.utcnow", lambda: clock)

    class Reader:
        async def close(self):
            pass

        async def station_overview_report(self, station_id):
            day = (clock + timedelta(hours=7)).date().isoformat()
            calls.append(day)
            return StationReport(station_id=station_id, source_clock=clock.isoformat(),
                                 source_timezone="Asia/Ho_Chi_Minh", calendar_day=day, power={"pv_w": 0},
                                 periods={"today": ReportedEnergy(start_date=day, end_date=day, generation_kwh=0)})

    ctl.adapters[account["id"]] = Reader()
    headers = login(local, "viewer")
    path = f"/api/sites/{site['id']}/overview-reading"
    assert client.post(path, headers=headers, json={}).json()["report"]["calendar_day"] == "2026-11-28"
    clock += timedelta(seconds=31)
    response = client.post(path, headers=headers, json={})
    assert response.status_code == 200
    assert response.json()["report"]["periods"]["today"]["start_date"] == "2026-11-29"
    assert calls == ["2026-11-28", "2026-11-29"]


def test_overview_reuses_recent_collector_report_only_for_the_current_vendor_day():
    received = NOW - timedelta(minutes=1)
    report = {"received_at": received.isoformat(), "receipt_valid_until": (NOW + timedelta(minutes=5)).isoformat(),
              "calendar_day": "2026-11-28", "source_timezone": "Asia/Ho_Chi_Minh", "measurement_fresh": True,
              "power": {"pv_w": 0},
              "power_curve_status": "REPORTED", "periods": {"today": {"generation_kwh": 0}}}
    refresh = FleetOperations.collected_overview_refresh_after
    assert refresh(report, NOW) == (received + timedelta(minutes=5)).isoformat()
    assert refresh({**report, "vendor": "Deye"}, NOW) is None
    deye = {**report, "vendor": "Deye", "periods": {key: {"generation_kwh": 0} for key in ("today", "month", "year")}}
    assert refresh(deye, NOW) == (received + timedelta(minutes=5)).isoformat()
    assert refresh({**report, "calendar_day": "2026-11-27"}, NOW) is None
    assert refresh({**report, "power_curve_status": "UNAVAILABLE"}, NOW) is None
    assert refresh(report, NOW + timedelta(minutes=4)) is None


def test_inverter_counter_projection_checks_scope_clock_and_local_day():
    now = datetime(2026, 11, 28, 17, 0, 30, tzinfo=UTC)
    site = {"vendor": "Deye", "integration_id": "sim", "native": {"regionTimezone": "UTC+07:00"}}

    def inverter(id, at=now, **fields):
        return {"id": id, "type": "INVERTER", "integration_id": "sim", "vendor_id": id,
                "vendor_report": {"serial": id, "source_clock": at.isoformat(),
                                  "periods": {"today": {"generation_kwh": 0}, "total": {"generation_kwh": 1}}},
                "vendor_receipt": {"received_at": now.isoformat(), "receipt_expired": False,
                                   "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()},
                **fields}

    result = OperationalViews.inverter_energy(site, [
        inverter("current"),
        inverter("yesterday", now - timedelta(minutes=2)),
        inverter("future", now + timedelta(minutes=1)),
        inverter("foreign", integration_id="other"),
        inverter("retired", metadata={"discovery_missing": True}),
    ], now)
    assert result["day"] == "2026-11-29"
    assert result["inverter_count"] == 3
    assert [row["device_id"] for row in result["rows"]] == ["current", "yesterday"]
    assert result["rows"][0]["today"] == {"generation_kwh": 0}
    assert result["rows"][1]["today"] is None and result["rows"][1]["total"] == {"generation_kwh": 1}
    assert OperationalViews.inverter_energy(site, [inverter("old", vendor_receipt={})], now) is None


def test_connection_uses_scoped_directory_then_current_equipment(local):
    client, ctl = local
    site, account, inverter = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    logger = inverter.model_copy(update={"id": "sim-logger", "vendor_id": "SIMULATOR-LOGGER",
                                         "type": "COLLECTOR", "online": False})
    bind(ctl, logger)
    collection_receipt(ctl, inverter)
    collection_receipt(ctl, logger)
    login(local, "viewer")
    assert fleet_site(client)["operations"]["connection"] == {
        "state": "PARTIAL_OFFLINE", "source": "COLLECTION_RECEIPTS", "online": 1, "offline": 1,
        "unknown": 0, "valid_until": (NOW + timedelta(seconds=360)).isoformat(),
    }

    site["reported_connection"] = {"state": "OFFLINE", "received_at": NOW.isoformat(),
                                   "credential_revision": account["credential_revision"]}
    ctl.store.put("site", site["id"], site)
    returned = fleet_site(client)
    assert "reported_connection" not in returned
    assert returned["operations"]["connection"] == {
        "state": "OFFLINE", "source": "VENDOR_DIRECTORY", "online": None, "offline": None,
        "unknown": None, "valid_until": (NOW + timedelta(hours=1)).isoformat(),
    }

    stale = (NOW - timedelta(hours=2)).isoformat()
    site["discovered_at"] = site["reported_connection"]["received_at"] = stale
    ctl.store.put("site", site["id"], site)
    collection_receipt(ctl, inverter)
    collection_receipt(ctl, logger, NOW - timedelta(hours=1))
    assert fleet_site(client)["operations"]["connection"]["state"] == "INCOMPLETE"

    site["discovered_at"] = site["reported_connection"]["received_at"] = NOW.isoformat()
    ctl.store.put("site", site["id"], site)
    account["credential_revision"] += 1
    ctl.store.put("integration", account["id"], account)
    state = fleet_site(client)["operations"]["connection"]
    assert state["state"] == "INCOMPLETE" and state["valid_until"] is None


def test_alert_counts_require_evidence_and_do_not_expose_incident_details(local):
    client, ctl = local
    for id, site, state, severity in (
        ("open", "sim-site", "open", "critical"),
        ("ack", "sim-site", "acknowledged", "low"),
        ("resolved", "sim-site", "resolved", "high"),
        ("foreign", "other-site", "open", "critical"),
    ):
        ctl.store.put("incident", id, {"id": id, "site_id": site, "status": state,
                                      "severity": severity, "description": "SIMULATOR-private"})
    login(local, "viewer")
    fleet = client.get("/api/fleet").json()
    assert [row["id"] for row in fleet["sites"]] == ["sim-site"]
    assert fleet["sites"][0]["operations"]["alerts"] == {
        "count": 2, "by_severity": {"critical": 1, "low": 1}, "source": "SOLARONE_INCIDENTS",
        "can_read": False, "auto_read": False, "context": None,
    }
    assert "SIMULATOR-private" not in str(fleet)
    for id in ("open", "ack"):
        row = ctl.store.get("incident", id)
        ctl.store.put("incident", id, {**row, "status": "closed"})
    assert fleet_site(client)["operations"]["alerts"] == {
        "count": None, "by_severity": None, "source": None, "can_read": False, "auto_read": False, "context": None,
    }


def write_station_curve(ctl, site, account, observations):
    report = StationReport.model_validate({"station_id": str(site["vendor_id"]),
        "source_timezone": "Asia/Ho_Chi_Minh", "power_curve_status": "REPORTED",
        "power_curve": [{"timestamp": stamp.isoformat(), "values": {"pv_w": watts}}
                        for stamp, watts in observations]})
    ctl.store.put("station_report", site["id"], {
        "site_id": site["id"], "integration_id": account["id"], "credential_revision": account["credential_revision"],
        "vendor": account["vendor"], "source": Source.CLOUD, "received_at": NOW.isoformat(),
        "report": report.model_dump(mode="json"),
    })


def test_trends_are_scope_limited_and_keep_actual_zero_and_gaps_without_history(local):
    client, ctl = local
    first, first_account, _ = cloud_site(ctl, "sim-site", "sim-device", "GoodWe")
    second, second_account, _ = cloud_site(ctl, "other-site", "other-device", "SVE")
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    write_station_curve(ctl, first, first_account, [
        (NOW - timedelta(days=1), 999), (NOW - timedelta(hours=2), 0), (NOW - timedelta(hours=1), None),
        (NOW, 800), (NOW + timedelta(minutes=1), 999),
    ])
    write_station_curve(ctl, second, second_account, [(NOW, 700)])
    assert client.get(TRENDS, params={"site_id": "sim-site"}).status_code == 401
    login(local, "viewer")
    assert client.get(TRENDS, params=[("site_id", "sim-site"), ("site_id", "other-site")]).status_code == 403
    assert client.get(TRENDS).status_code == 422
    assert client.get(TRENDS, params={"site_id": ""}).status_code == 422
    assert client.get(TRENDS, params=[("site_id", "sim-site")] * (MAX_TREND_SITES + 1)).status_code == 422
    body = trend(client)
    assert (body["state"], body["source"], body["day"], body["timezone"], body["unit"]) == (
        "AVAILABLE", "VENDOR_REPORTED", "2026-11-28", "Asia/Ho_Chi_Minh", "W")
    assert [row["value"] for row in body["points"]] == [0, None, None, None, 800]
    assert body["points"][0]["timestamp"] == (NOW - timedelta(hours=2)).isoformat()
    assert body["points"][-1]["timestamp"] == NOW.isoformat()
    assert "trend" not in fleet_site(client)["operations"]
    login(local)
    response = client.get(TRENDS, params=[("site_id", "sim-site"), ("site_id", "other-site")])
    assert set(response.json()["trends"]) == {"sim-site", "other-site"}
    assert client.get(TRENDS, params={"site_id": "sim-unknown"}).status_code == 404
    assert not ctl.store.commands()


def test_dense_curve_is_bounded_and_contract_does_not_use_revoked_report(local):
    client, ctl = local
    site, account, _ = cloud_site(ctl, "sim-site", "sim-device", "SVE")
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    write_station_curve(ctl, site, account, [(NOW - timedelta(minutes=i), i) for i in range(1440)])
    login(local, "viewer")
    points = trend(client)["points"]
    assert 2 <= len(points) <= MAX_TREND_POINTS
    stamps = [datetime.fromisoformat(point["timestamp"]) for point in points]
    assert stamps == sorted(set(stamps)) and all(stamp.utcoffset() == timedelta() for stamp in stamps)
    assert points[-1]["value"] == 0
    ctl.store.put("integration", account["id"], {**account, "credential_revision": 2})
    body = trend(client)
    assert body["state"] == "UNAVAILABLE" and body["points"] == [] and body["reason"] == "HISTORY_DISABLED"


def test_explicit_vendor_trend_is_scoped_time_bounded_and_relative_without_unit(local):
    client, ctl = local
    site, account, equipment = cloud_site(ctl, "sim-site", "sim-device", "Deye")
    site["timezone"] = "UTC+07:00"
    ctl.store.put("site", site["id"], site)
    seen = []

    class ScopedReader:
        async def close(self):
            pass

        async def read_station_trend(self, station_id, start, end):
            seen.append((station_id, start, end))
            return StationTrendRead(station_id=station_id, scale="relative", points=[
                StationTrendPoint(timestamp=start, value=0),
                StationTrendPoint(timestamp=start + timedelta(hours=1), value=100),
                StationTrendPoint(timestamp=start + timedelta(hours=2), value=200),
            ])

        async def read_station_open_alarms(self, station_id, stamp):
            assert stamp == NOW
            return StationOpenAlarmCount(station_id=station_id, coverage="opened_last_31_days", count=0)

    ctl.adapters[account["id"]] = ScopedReader()
    headers = login(local, "viewer")
    assert trend(client)["can_read"] and not seen
    assert client.post(TRENDS + "/other-site/read", json={}, headers=headers).status_code == 403
    assert client.post(TRENDS + "/sim-site/read").status_code == 403
    response = client.post(TRENDS + "/sim-site/read", json={}, headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert (body["metric"], body["unit"], body["source"]) == ("pv_relative", "%", "VENDOR_TREND")
    assert [point["value"] for point in body["points"]] == [0, None, 50, None, 100]
    assert seen == [("sim-site", datetime(2026, 11, 27, 17, tzinfo=UTC), NOW)]
    retry = client.post(TRENDS + "/sim-site/read", json={}, headers=headers)
    assert retry.status_code == 409 and len(seen) == 1
    changed = ctl.store.get("device", equipment.id)
    ctl.store.put("device", equipment.id, {**changed, "last_seen": (NOW + timedelta(seconds=1)).isoformat()})
    assert trend(client)["points"] == body["points"]
    cached = client.post(TRENDS + "/sim-site/read", json={"reuse": True}, headers=headers)
    assert cached.json() == body and len(seen) == 1
    alarms = fleet_site(client)["operations"]["alerts"]
    assert alarms["count"] is None and alarms["can_read"]
    path = "/api/fleet/overview-alarms/sim-site/read"
    result = client.post(path, json={}, headers=headers)
    assert result.status_code == 200
    assert result.json() == {"count": 0, "coverage": "opened_last_31_days", "source": "VENDOR_ALARMS",
                             "context": alarms["context"], "valid_until": (NOW + timedelta(minutes=5)).isoformat()}
    assert fleet_site(client)["operations"]["alerts"]["cached_read"] == result.json()
    ctl.store.put("integration", account["id"], {**account, "enabled": False})
    assert "cached_read" not in fleet_site(client)["operations"]["alerts"]
    assert trend(client)["state"] == "UNAVAILABLE"
    assert client.post(path, json={}, headers=headers).json()["error"] == "station_alarms_unavailable"
    assert not ctl.store.commands()


@pytest.mark.parametrize("panel", ["trends", "alarms"])
@pytest.mark.parametrize("change", ["session_revoked", "integration_aba", "stale_credentials", "binding_disabled"])
def test_explicit_station_reads_fence_current_authority(local, panel, change):
    client, ctl = local
    site, account, device = cloud_site(ctl, "sim-site", "sim-device", "SVE")
    integration_id = account["id"]
    calls = []

    def change_authority():
        calls.append(site["id"])
        if change == "session_revoked":
            with ctl.store.transaction() as db:
                db.execute("DELETE FROM sessions WHERE user_id=?", ("viewer",))
        elif change == "integration_aba":
            ctl.store.put("integration", integration_id, {**account, "enabled": False})
            ctl.store.put("integration", integration_id, account)
        elif change == "binding_disabled":
            binding_id = entity_id(integration_id, "binding", device.vendor_id)
            binding = ctl.store.get("binding", binding_id)
            ctl.store.put("binding", binding_id, {**binding, "telemetry_enabled": False})

    class ScopedReader:
        async def close(self):
            pass

        async def read_station_trend(self, station_id, start, end):
            change_authority()
            return StationTrendRead(station_id=station_id, scale="W", points=[
                StationTrendPoint(timestamp=start, value=250),
            ])

        async def read_station_open_alarms(self, station_id, stamp):
            change_authority()
            return StationOpenAlarmCount(station_id=station_id, coverage="current", count=1)

    ctl.adapters[integration_id] = ScopedReader()
    ctl.integration_adapter(integration_id)
    if change == "stale_credentials":
        ctl.vault.put(integration_id, {"password": "synthetic-replacement"})

    headers = login(local, "viewer")
    response = client.post(f"/api/fleet/overview-{panel}/{site['id']}/read", json={}, headers=headers)
    if change == "stale_credentials":
        assert calls == [], "a cached reader was called after its credential revision changed"
    else:
        assert calls == [site["id"]]
    assert response.status_code == 409, response.text
    if change in {"session_revoked", "integration_aba"}:
        assert response.json()["error"] == (
            "session_authority_changed" if change == "session_revoked" else "vendor_read_context_changed"
        )


def archive_sample(ctl, device, minutes, watts, *, quality="GOOD", site_id=None, receipt_offset=0, unit="W"):
    stamp = NOW - timedelta(minutes=minutes)
    received = stamp + timedelta(seconds=receipt_offset)
    binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
    sample = Sample(device_id=device.id, binding_id=binding_id, metric="pv_w", unit=unit,
                    quality=quality, source=Source.CLOUD, value=watts, source_timestamp=stamp, received_at=received)
    ctl.store.archive_receipt(site_id=site_id or device.site_id, device_id=device.id,
                              integration_id=device.integration_id, binding_id=binding_id,
                              source=Source.CLOUD, received_at=received, samples=[sample])


@pytest.mark.parametrize("vendor", ["Deye", "SVE"])
def test_archive_uses_reviewed_binding_qualified_pv_and_keeps_corrections(local, vendor):
    client, ctl = local
    _, _, device = cloud_site(ctl, "sim-site", "sim-device", vendor)
    archive_sample(ctl, device, 180, 0)
    archive_sample(ctl, device, 120, 100)
    archive_sample(ctl, device, 120, None, quality="MISSING", receipt_offset=1)
    archive_sample(ctl, device, 60, 0.3, unit="kW")
    archive_sample(ctl, device, 30, 300)
    archive_sample(ctl, device, 0, 700, site_id="other-site")
    login(local, "viewer")
    body = trend(client)
    assert (body["state"], body["source"], body["reason"]) == ("AVAILABLE", "STORED_TELEMETRY", None)
    assert [point["value"] for point in body["points"]] == [0, None, None, None, None, 300]

    extra = device.model_copy(update={"id": "sim-extra", "vendor_id": "SIMULATOR-EXTRA"})
    binding_id = bind(ctl, extra)
    archive_sample(ctl, extra, 30, 1)
    body = trend(client)
    assert body["reason"] == "AMBIGUOUS_SOURCE" and body["points"] == []
    current_binding = ctl.store.get("binding", binding_id)
    ctl.store.put("binding", binding_id, {**current_binding, "telemetry_enabled": False})
    assert trend(client)["source"] == "STORED_TELEMETRY"


@pytest.mark.parametrize("mismatch", [None, "window", "inverters"])
def test_station_alarm_calendar_window_is_explicit_and_validates_returned_coverage(local, mismatch):
    client, ctl = local
    site, account, inverter = cloud_site(ctl, "sim-site", "sim-device", "SEMS_PLUS")
    second = inverter.model_copy(update={"id": "sim-inverter-b", "vendor_id": "SIMULATOR-2"})
    bind(ctl, second)
    calls = []

    class ScopedReader:
        async def close(self):
            pass

        def station_read_inverters(self, method, station_id):
            assert (method, station_id) == ("read_station_open_alarms_window", "sim-site")
            return {inverter.vendor_id, second.vendor_id}

        async def read_station_open_alarms_window(self, station_id, window):
            calls.append(window)
            return StationOpenAlarmCount(
                station_id=station_id, coverage="inverter_calendar_window", count=0,
                inverter_count=1 if mismatch == "inverters" else 2,
                window=AlarmCalendarWindow(start_day=window.end_day, end_day=window.end_day)
                if mismatch == "window" else window,
            )

    ctl.adapters[account["id"]] = ScopedReader()
    headers = login(local, "viewer")
    alarms = fleet_site(client)["operations"]["alerts"]
    assert alarms["can_read"] and alarms["calendar_window"] and not calls
    path = "/api/fleet/overview-alarms/sim-site/read"
    missing = client.post(path, json={}, headers=headers)
    assert missing.status_code == 409 and not calls
    invalid = client.post(path, json={"window": {"start_day": "2026-10-01", "end_day": "2026-11-01"}}, headers=headers)
    assert invalid.status_code == 422 and not calls
    dates = {"start_day": "2026-10-01", "end_day": "2026-10-11"}
    result = client.post(path, json={"window": dates}, headers=headers)
    assert calls == [AlarmCalendarWindow(**dates)]
    if mismatch:
        assert result.status_code == 409 and result.json()["error"] == "vendor_invalid_station_alert_page"
    else:
        assert result.status_code == 200
        assert result.json() == {"count": 0, "coverage": "inverter_calendar_window", "window": dates,
                                 "inverter_count": 2, "source": "VENDOR_ALARMS", "context": alarms["context"],
                                 "valid_until": (NOW + timedelta(minutes=5)).isoformat()}
    assert not ctl.store.commands()
