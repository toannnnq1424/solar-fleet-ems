"""Synthetic connection/measurement boundaries; never contacts a vendor account."""

from datetime import datetime, timedelta, timezone

import pytest
from test_workspaces import login

from solar_fleet.data_workspace import connection_status
from solar_fleet.domain import utcnow
from solar_fleet.operational_views import OperationalViews

NOW = datetime(2026, 11, 11, 8, tzinfo=timezone.utc)


def integration(ctl, id="sim-account", **fields):
    row = {"id": id, "vendor": "SOLARMAN", "name": "SIMULATOR account", "enabled": True, **fields}
    ctl.store.put("integration", id, row)
    ctl.store.put("collection_policy", id, {"interval_seconds": 300})
    return row


@pytest.mark.parametrize("state,age,enabled,expected", [
    ("CONNECTED", 0, True, "CONNECTED"),
    ("PILOT_CAPACITY_EXCEEDED", 0, True, "PILOT_CAPACITY_EXCEEDED"),
    ("CONNECTED", 720, True, "CONNECTED"),
    ("CONNECTED", 720.001, True, "STALE"),
    ("CONNECTED", -5, True, "CONNECTED"),
    ("CONNECTED", -5.001, True, "STALE"),
    ("CONNECTED", 0, False, "DISABLED"),
    ("ERROR", 0, True, "ERROR"),
])
def test_account_projection_reuses_backend_expiry_and_never_renews(local, monkeypatch, state, age, enabled, expected):
    _, ctl = local
    monkeypatch.setattr("solar_fleet.data_workspace.utcnow", lambda: NOW)
    config = integration(ctl, enabled=enabled)
    observed = {"state": state, "last_success": (NOW - timedelta(seconds=age)).isoformat()}
    ctl.store.put("integration_state", config["id"], observed)
    views = OperationalViews(ctl)
    first = views.connection(config["id"])
    assert first == views.connection(config["id"])
    assert first["state"] == expected == connection_status(config, observed, 300, NOW)
    assert first["connection_valid_until"] == (NOW - timedelta(seconds=age) + timedelta(seconds=720)).isoformat()
    assert ctl.store.get("integration_state", config["id"]) == observed
    assert not ctl.store.commands()


@pytest.mark.parametrize("stamp", [None, "invalid", "2026-11-11T08:00:00"])
def test_missing_or_naive_success_is_unknown_even_after_old_pass(local, stamp):
    _, ctl = local
    integration(ctl)
    ctl.store.put("integration_state", "sim-account", {"state": "CONNECTED", "last_success": stamp})
    ctl.store.put("connection_check", "sim-account", {"state": "PASS", "checks": [
        {"key": "authentication", "state": "PASS"}]})
    assert OperationalViews(ctl).connection("sim-account")["state"] == "UNKNOWN"


def test_current_auth_failure_overrides_historical_pass_and_redacts_native_errors(local):
    _, ctl = local
    integration(ctl)
    ctl.store.put("connection_check", "sim-account", {"state": "PASS"})
    ctl.store.put("integration_state", "sim-account", {
        "state": "ERROR", "error": "vendor_auth_or_permission_denied", "native": "SIM-PRIVATE-NOT-PUBLIC"})
    row = OperationalViews(ctl).connection("sim-account")
    assert row["state"] == "AUTH_REQUIRED"
    assert "SIM-PRIVATE" not in str(row)
    assert row["last_success"] is None and row["connection_valid_until"] is None


def test_admin_projection_and_scoped_views_keep_existing_acl(local):
    client, ctl = local
    integration(ctl)
    integration(ctl, "sim-foreign")
    foreign = ctl.device("other-device").model_copy(update={"integration_id": "sim-foreign"})
    ctl.store.put("device", foreign.id, foreign.model_dump(mode="json"))
    login(local, "viewer")
    assert client.get("/api/accounts/connection-states").status_code == 403
    health = client.get("/api/sync/health").json()
    assert [row["integration_id"] for row in health["connections"]] == ["sim-account"]
    plants = client.get("/api/fleet/map-data").json()["plants"]
    assert [row["id"] for row in plants] == ["sim-site"]
    assert [row["integration_id"] for row in plants[0]["cloud_connections"]] == ["sim-account"]
    assert "sim-foreign" not in str(plants)
    login(local, "scoped-admin")
    assert client.get("/api/accounts/connection-states").status_code == 403
    login(local)
    assert {row["integration_id"] for row in client.get("/api/accounts/connection-states").json()["connections"]} == {
        "sim-account", "sim-foreign"}


def test_sync_health_does_not_report_connected_rotation_as_failure(local):
    client, ctl = local
    integration(ctl)
    ctl.store.put("integration_state", "sim-account", {
        "state": "PILOT_CAPACITY_EXCEEDED", "last_success": utcnow().isoformat()})
    login(local, "viewer")
    body = client.get("/api/sync/health").json()
    assert body["total_connections"] == 1
    assert body["connections"][0]["state"] == "PILOT_CAPACITY_EXCEEDED"
    assert body["issues"] == []


def test_vendor_zero_and_device_online_remain_separate_from_canonical_acceptance(local, monkeypatch):
    client, ctl = local
    integration(ctl)
    now = utcnow()
    receipt = {"received_at": now.isoformat(), "receipt_expired": False,
               "receipt_valid_until": (now + timedelta(seconds=300)).isoformat()}
    latest = {"samples": [], "reported": {"ac_kw": 0}, **receipt}
    monkeypatch.setattr(ctl, "latest", lambda device: latest)
    report = {"measurement_fresh": True, "power": {"pv_w": 0}, **receipt,
              "source_timestamp": now.isoformat(), "measurement_valid_until": receipt["receipt_valid_until"],
              "source_clock_state": "CURRENT", "display_valid_until": receipt["receipt_valid_until"],
              "operating_status": {"state": "WAITING", "received_at": receipt["received_at"],
                                   "receipt_valid_until": receipt["receipt_valid_until"]}}
    monkeypatch.setattr(ctl, "reported_station", lambda site_id, devices=None: report)
    login(local, "viewer")
    equipment = client.get("/api/fleet/devices-overview").json()["devices"][0]
    assert equipment["online"] is True and equipment["status"] == "ONLINE"
    assert equipment["power_kw"] is None
    assert equipment["reading_channels"]["power_kw"]["quality"] == "MISSING"
    assert equipment["vendor_report"]["ac_kw"] == 0
    assert equipment["account_connection"]["state"] == "UNKNOWN"
    plant = client.get("/api/fleet/map-data").json()["plants"][0]
    assert plant["current_power_kw"] == 0 and plant["power_source"] == "VENDOR_REPORTED"
    assert plant["measurement_status"] == "VENDOR_REPORTED" and plant["status"] == "NORMAL"
    assert plant["operating_status"]["state"] == "WAITING"
    ctl.store.put("incident", "sim-warning", {"id": "sim-warning", "site_id": "sim-site", "status": "open"})
    assert client.get("/api/fleet/map-data").json()["plants"][0]["status"] == "WARNING"
    latest["receipt_expired"] = True
    latest["receipt_valid_until"] = (now - timedelta(seconds=1)).isoformat()
    report["receipt_expired"] = True
    assert client.get("/api/fleet/devices-overview").json()["devices"][0]["status"] == "UNKNOWN"
    plant = client.get("/api/fleet/map-data").json()["plants"][0]
    assert plant["current_power_kw"] is None and plant["measurement_status"] == "AWAITING_DATA"
    assert plant["status"] == "WARNING"
    assert not ctl.store.commands()
