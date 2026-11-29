"""Monitoring comparison uses synthetic accounts/transport, never live sessions."""

from datetime import timedelta

import pytest
from test_goodwe_connection import BODY, transport
from test_workspaces import PASSWORD, login
from test_workspaces import local as local

from solar_fleet.controller import entity_id
from solar_fleet.device_information import DeviceInformation
from solar_fleet.domain import Role, utcnow
from solar_fleet.security import create_user


def connected(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    calls, _ = transport(monkeypatch, ctl)
    iid = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    device = next(d for d in ctl.devices() if d.integration_id == iid and d.type == "INVERTER")
    return client, ctl, headers, calls, device


def values(response):
    assert response.status_code == 200, response.text
    return {r["id"]: r["cells"] for g in response.json()["groups"] for r in g["rows"]}


def test_catalog_is_scoped_bounded_searchable_and_viewer_readable(local):
    client, ctl = local
    login(local, "viewer")
    result = client.get("/api/comparison/catalog?kind=device&limit=1").json()
    assert result["total"] == 1 and result["targets"][0]["id"] == "sim-device"
    assert {g["id"] for g in result["groups"]} == {"basic", "latest", "energy"}
    assert result["groups"][0]["label_en"] == "Basic information"
    assert client.get("/api/comparison/catalog?kind=site&site_id=other-site").status_code == 403
    assert client.get("/api/comparison/catalog?kind=device&q=no-match").json()["targets"] == []
    assert client.get("/api/comparison/catalog?kind=device&offset=1").json()["targets"] == []
    assert client.get("/api/comparison/catalog?kind=device&limit=201").status_code == 422
    assert client.get("/api/comparison/catalog?kind=unknown").status_code == 422
    assert not ctl.store.commands()


def test_device_exact_projection_zero_missing_clock_and_no_extra_io(local, monkeypatch):
    client, ctl, headers, calls, device = connected(local, monkeypatch)
    before_calls, before_rows = len(calls), len(ctl.store.list("latest"))
    payload = dict(
        kind="device",
        target_ids=[device.id],
        metric_ids=["ac_kw", "pv_dc_kw", "generation_kwh", "model", "name"],
    )
    result = client.post("/api/comparison/query", json=payload, headers=headers)
    data = values(result)
    assert data["ac_kw"][0]["value"] == 0
    assert data["ac_kw"][0]["source"] == "VENDOR_REPORTED"
    assert data["ac_kw"][0]["source_timestamp"] is None
    assert data["generation_kwh"][0]["value"] == 7.5
    assert data["ac_kw"][0]["receipt_valid_until"]
    assert result.json()["control_eligible"] is False
    assert len(calls) == before_calls and len(ctl.store.list("latest")) == before_rows
    assert not ctl.store.commands()


def test_site_watts_are_scaled_once_and_not_replaced_by_inverter_ac(local, monkeypatch):
    client, ctl, headers, calls, device = connected(local, monkeypatch)
    before = len(calls)
    payload = dict(
        kind="site",
        target_ids=[device.site_id],
        metric_ids=["pv_w", "load_w", "battery_soc", "consumption_kwh"],
    )
    data = values(client.post("/api/comparison/query", json=payload, headers=headers))
    assert data["pv_w"][0]["value"] == 0
    assert data["load_w"][0]["value"] == 1.2
    assert data["battery_soc"][0]["value"] == 40
    assert data["consumption_kwh"][0]["value"] is None
    assert len(calls) == before
    assert not ctl.store.commands()


@pytest.mark.parametrize("period", ["today", "month", "year"])
def test_period_selects_only_its_own_counter_group(local, monkeypatch, period):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    row = ctl.store.get("latest", device.id)
    report = {
        **row["reported"],
        "periods": {"today": {"generation_kwh": 0.0}, "month": {"generation_kwh": 12.0}},
    }
    ctl.store.put("latest", device.id, {**row, "reported": report})
    data = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(
                kind="device",
                target_ids=[device.id],
                metric_ids=["generation_kwh", "charge_kwh"],
                period=period,
            ),
        )
    )
    assert data["generation_kwh"][0]["value"] == {"today": 0, "month": 12, "year": None}[period]
    assert data["charge_kwh"][0]["value"] is None


@pytest.mark.parametrize("kind", ["device", "site"])
def test_expired_receipt_cannot_supply_current_value(local, monkeypatch, kind):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    store_kind, key = ("latest", device.id) if kind == "device" else ("station_report", device.site_id)
    row = ctl.store.get(store_kind, key)
    ctl.store.put(store_kind, key, {**row, "received_at": (utcnow() - timedelta(hours=2)).isoformat()})
    metric = "ac_kw" if kind == "device" else "pv_w"
    cell = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(kind=kind, target_ids=[key], metric_ids=[metric]),
        )
    )[metric][0]
    assert cell["value"] is None and cell["state"] == "EXPIRED"
    assert cell["received_at"] == ctl.store.get(store_kind, key)["received_at"]


@pytest.mark.parametrize("kind", ["device", "site"])
def test_integration_disable_invalidates_projection_without_identity_fallback(local, monkeypatch, kind):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    row = ctl.store.get("integration", device.integration_id)
    ctl.store.put("integration", device.integration_id, {**row, "enabled": False})
    metric = "ac_kw" if kind == "device" else "pv_w"
    cell = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(
                kind=kind, target_ids=[device.id if kind == "device" else device.site_id], metric_ids=[metric]
            ),
        )
    )[metric][0]
    assert cell["state"] == "UNAVAILABLE" and cell["value"] is None


@pytest.mark.parametrize("restore", [False, True])
def test_query_revalidates_site_binding_after_projection(local, monkeypatch, restore):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    read = ctl.reported_station

    def revoke(site):
        result = read(site)
        key = entity_id(device.integration_id, "binding", device.vendor_id)
        binding = ctl.store.get("binding", key)
        ctl.store.put("binding", key, {**binding, "telemetry_enabled": False})
        if restore:
            ctl.store.put("binding", key, binding)
        return result

    monkeypatch.setattr(ctl, "reported_station", revoke)
    response = client.post(
        "/api/comparison/query",
        headers=headers,
        json=dict(kind="site", target_ids=[device.site_id], metric_ids=["pv_w"]),
    )
    assert response.status_code == 409 and response.json()["error"] == "comparison_context_changed"
    assert "columns" not in response.json()


def test_viewer_query_and_all_or_nothing_foreign_site(local, monkeypatch):
    client, ctl, _, _, device = connected(local, monkeypatch)
    create_user(ctl.store, "comparison-reader", PASSWORD, Role.VIEWER, [device.site_id])
    headers = login(local, "comparison-reader")
    body = dict(kind="device", target_ids=[device.id], metric_ids=["serial", "ac_kw"])
    assert client.post("/api/comparison/query", headers=headers, json=body).status_code == 200
    denied = client.post(
        "/api/comparison/query", headers=headers, json={**body, "target_ids": [device.id, "other-device"]}
    )
    assert denied.status_code == 403 and "columns" not in denied.json()
    assert (
        client.post(
            "/api/comparison/query", headers=headers, json={**body, "site_id": "other-site"}
        ).status_code
        == 403
    )
    assert not ctl.store.commands()


@pytest.mark.parametrize(
    "changes",
    [
        {"target_ids": []},
        {"target_ids": ["sim-device"] * 2},
        {"target_ids": ["x"] * 6},
        {"target_ids": [True]},
        {"target_ids": ["x" * 129]},
        {"metric_ids": []},
        {"metric_ids": ["name"] * 2},
        {"metric_ids": ["consumption_kwh"]},
        {"metric_ids": ["raw_payload"]},
        {"period": "week"},
        {"hardware_verified": True},
        {"metric_ids": [1]},
    ],
)
def test_strict_bounded_selection_rejects_without_persistence(local, changes):
    client, ctl = local
    headers = login(local, "viewer")
    body = dict(kind="device", target_ids=["sim-device"], metric_ids=["name"])
    assert client.post("/api/comparison/query", headers=headers, json={**body, **changes}).status_code == 422
    assert not ctl.store.commands()


def test_revoked_originating_session_cannot_release_projected_values(local, monkeypatch):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    read = ctl.reported_station

    def revoke(site):
        result = read(site)
        ctl.store.db.execute("DELETE FROM sessions")
        return result

    monkeypatch.setattr(ctl, "reported_station", revoke)
    response = client.post(
        "/api/comparison/query",
        headers=headers,
        json=dict(kind="site", target_ids=[device.site_id], metric_ids=["pv_w"]),
    )
    assert response.status_code == 409
    assert response.json()["error"] == "session_authority_changed"
    assert "columns" not in response.json()


def test_vendor_clock_is_verbatim_and_never_receipt_time(local, monkeypatch):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    row = ctl.store.get("latest", device.id)
    ctl.store.put(
        "latest", device.id, {**row, "reported": {**row["reported"], "source_clock": "2026-10-25 08:12:00"}}
    )
    data = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(kind="device", target_ids=[device.id], metric_ids=["ac_kw"]),
        )
    )["ac_kw"][0]
    assert data["source_timestamp"] == "2026-10-25 08:12:00"
    assert data["received_at"] == row["received_at"]
    assert data["source_timestamp"] != data["received_at"]
    assert data["value"] == 0


def test_alias_search_and_name_cell_share_qualified_identity_without_changing_device(local, monkeypatch):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    original = ctl.store.get("device", device.id)
    ctl.store.put("device", device.id, {**original, "name": device.vendor_id})
    device = ctl.device(device.id)
    ctl.remember_information(
        device,
        DeviceInformation(
            serial=device.vendor_id, reported_name="Biến tần 1", information_read=True, firmware_read=True
        ),
    )
    choices = client.get(
        "/api/comparison/catalog", params={"kind": "device", "site_id": device.site_id, "q": "Biến tần 1"}
    ).json()
    assert [d["id"] for d in choices["targets"]] == [device.id]
    cell = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(kind="device", target_ids=[device.id], metric_ids=["name"]),
        )
    )["name"][0]
    assert cell["value"] == "Biến tần 1" and cell["source"] == "VENDOR_REPORTED"
    assert ctl.store.get("device", device.id)["name"] == device.vendor_id
    unnamed = device.model_copy(
        update={"id": "unnamed-inverter", "vendor_id": "SYNTHETIC-UNNAMED", "name": None}
    )
    ctl.store.put("device", unnamed.id, unnamed.model_dump(mode="json"))
    choices = client.get("/api/comparison/catalog", params={"kind": "device", "q": "Biến tần 2"}).json()
    assert [d["id"] for d in choices["targets"]] == [unnamed.id]
    assert choices["targets"][0]["label_generated"] is True
    first = client.get(
        "/api/comparison/catalog", params={"kind": "device", "site_id": device.site_id, "limit": 1}
    ).json()["targets"][0]
    assert first["id"] == device.id and first["label_generated"] is False
    ctl.store.put("device", device.id, {**original, "name": "Operator roof"})
    cell = values(
        client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(kind="device", target_ids=[device.id], metric_ids=["name"]),
        )
    )["name"][0]
    assert cell["value"] == "Operator roof" and cell["source"] == "DECLARED"


def test_catalog_orders_equipment_families_and_numbers_before_pagination(local):
    client, ctl = local
    login(local)
    original = ctl.device("sim-device")
    ctl.store.put("device", original.id, {**original.model_dump(mode="json"), "name": "Inverter 20"})
    for suffix in ["10", "2"]:
        d = original.model_copy(
            update={"id": "sim-" + suffix, "name": "Inverter " + suffix, "vendor_id": "SN-" + suffix}
        )
        ctl.store.put("device", d.id, d.model_dump(mode="json"))
    result = client.get(
        "/api/comparison/catalog", params={"kind": "device", "site_id": "sim-site", "limit": 1}
    ).json()
    assert result["total"] == 3 and result["targets"][0]["id"] == "sim-2"
    result = client.get(
        "/api/comparison/catalog", params={"kind": "device", "site_id": "sim-site", "offset": 1, "limit": 1}
    ).json()
    assert result["targets"][0]["id"] == "sim-10"


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_reassigned_inventory_cannot_release_foreign_alias_or_column(local, monkeypatch, method):
    client, ctl = local
    headers = login(local, "viewer")
    inventory = ctl.devices

    def move_after_capture():
        result = inventory()
        row = ctl.store.get("device", "sim-device")
        ctl.store.put("device", "sim-device", {**row, "site_id": "other-site"})
        return result

    monkeypatch.setattr(ctl, "devices", move_after_capture)
    if method == "GET":
        response = client.get("/api/comparison/catalog?kind=device")
    else:
        response = client.post(
            "/api/comparison/query",
            headers=headers,
            json=dict(kind="device", target_ids=["sim-device"], metric_ids=["name"]),
        )
    assert response.status_code in (403, 409)
    assert "targets" not in response.json() and "columns" not in response.json()


def test_order_and_missing_targets_do_not_partially_succeed(local):
    client, _ = local
    headers = login(local)
    body = dict(kind="device", target_ids=["other-device", "sim-device"], metric_ids=["name", "model"])
    result = client.post("/api/comparison/query", headers=headers, json=body)
    assert [r["id"] for r in result.json()["columns"]] == body["target_ids"]
    assert (
        client.post(
            "/api/comparison/query", headers=headers, json={**body, "target_ids": ["sim-device", "absent"]}
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/api/comparison/query", headers=headers, json={**body, "site_id": "sim-site"}
        ).status_code
        == 404
    )
