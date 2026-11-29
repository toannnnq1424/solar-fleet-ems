"""Synthetic acceptance of operational display boundaries; no vendor or hardware IO."""

import csv
import io
import json
from datetime import timedelta

from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow

CANARY = "SYNTHETIC-SECRET-ONLY"


def create(local, kind, **values):
    response = local[0].post(
        f"/api/records/{kind}",
        headers=login(local, "engineer"),
        json={"site_id": "sim-site", "title": "Synthetic inspection", **values},
    )
    assert response.status_code == 201, response.text
    assert CANARY not in response.text
    return response.json()


def test_incident_filter_export_privacy_and_scope(local):
    client, controller = local
    one = create(
        local,
        "incident",
        title=f"=Inspection api_key={CANARY}",
        description=f"Authorization: Bearer {CANARY}",
    )
    create(local, "incident", title="Other synthetic alert")
    headers = login(local, "engineer")
    response = client.post(
        f"/api/incidents/{one['id']}/notes",
        headers=headers,
        json={"revision": one["revision"], "text": f"password={CANARY}"},
    )
    assert response.status_code == 200
    assert CANARY not in response.text
    for path in (
        "/api/incidents",
        f"/api/incidents/{one['id']}/detail",
        f"/api/incidents/{one['id']}/history",
        "/api/operations",
    ):
        result = client.get(path)
        assert result.status_code == 200
        assert CANARY not in result.text
    for query in (
        {"q": "Inspection"},
        {"unassigned": "true"},
        {"source": "MANUAL"},
        {"assigned_to": "nobody"},
        {"only_breached": "true"},
        {"severity": "high"},
    ):
        listing = client.get("/api/incidents", params=query).json()
        exported = client.get("/api/incidents/export", params=query)
        assert exported.status_code == 200
        assert CANARY not in exported.text
        rows = list(csv.DictReader(io.StringIO(exported.text.lstrip("\ufeff"))))
        assert [r["ID"] for r in rows] == [r["id"] for r in listing["items"]]
        for row in rows:
            if row["ID"] == one["id"]:
                assert row["Title"].startswith("'=Inspection")
    original = controller.store.get("incident", one["id"])
    assert CANARY in original["description"]
    assert CANARY in json.dumps(original)
    login(local, "other")
    for path in (
        f"/api/incidents/{one['id']}/detail",
        f"/api/incidents/{one['id']}/history",
        "/api/incidents/export?site_id=sim-site",
    ):
        result = client.get(path)
        assert result.status_code in {403, 409}
        assert "site_access_denied" in result.text
    assert client.get("/api/incidents/export").text.count(one["id"]) == 0


def test_unknown_incident_vendor_is_not_invented(local):
    client, controller = local
    controller.store.put("site", "sim-site", {"id": "sim-site", "name": "Synthetic", "timezone": "UTC"})
    row = create(local, "incident")
    shown = client.get(f"/api/incidents/{row['id']}/detail").json()["incident"]
    assert shown["vendor"] == ""
    assert client.get("/api/incidents?vendor=Deye").json()["total"] == 0


def test_work_order_notes_plan_and_history_are_display_copies(local):
    client, controller = local
    row = create(local, "work_order", description=f"api_key={CANARY}")
    response = client.post(
        f"/api/maintenance/work-orders/{row['id']}/plan",
        headers=login(local, "engineer"),
        json={
            "revision": row["revision"],
            "steps": [{"id": "inspect", "title": "Inspection", "instructions": f"password={CANARY}"}],
            "safety_note": f"token={CANARY}",
            "note": f"api_key={CANARY}",
            "team": ["engineer"],
        },
    )
    assert response.status_code == 200, response.text
    assert CANARY not in response.text
    for path in (
        "/api/maintenance/work-orders",
        f"/api/maintenance/work-orders/{row['id']}",
        f"/api/maintenance/work-orders/{row['id']}/events",
        "/api/operations",
        "/api/reports/records/work_order",
    ):
        response = client.get(path)
        assert response.status_code == 200
        assert CANARY not in response.text
    assert CANARY in controller.store.get("work_execution", row["id"])["safety_note"]
    assert CANARY in controller.store.get("work_order", row["id"])["description"]
    login(local, "other")
    assert client.get(f"/api/maintenance/work-orders/{row['id']}").status_code == 403
    assert client.get(f"/api/maintenance/work-orders/{row['id']}/events").status_code == 403


def test_maintenance_plan_and_firmware_no_dispatch(local):
    client, controller = local
    headers = login(local, "engineer")
    plan = client.post(
        "/api/workbench/maintenance_plan",
        headers=headers,
        json={
            "data": {
                "site_id": "sim-site",
                "name": "Synthetic plan",
                "interval_days": 30,
                "next_due": "2099-01-01",
                "instructions": f"api_key={CANARY}",
            }
        },
    )
    assert plan.status_code == 200, plan.text
    assert CANARY not in plan.text
    plan_id = plan.json()["id"]
    enabled_path = f"/api/maintenance/plans/{plan_id}/enabled"
    paused = client.post(enabled_path, headers=headers, json={"revision": 1, "enabled": False})
    assert paused.status_code == 200
    assert paused.json()["enabled"] is False
    assert CANARY not in paused.text
    assert controller.store.get("maintenance_plan", plan_id)["instructions"] == f"api_key={CANARY}"
    assert (
        client.post(enabled_path, headers=headers, json={"revision": 1, "enabled": True}).status_code == 409
    )
    device_id = next(d["id"] for d in controller.store.list("device") if d["site_id"] == "sim-site")
    response = client.post(
        "/api/maintenance/firmware/stage",
        headers=headers,
        json={
            "site_id": "sim-site",
            "device_id": device_id,
            "target_version": "synthetic-v2",
            "sha256": "a" * 64,
            "release_reference": "SIMULATOR-NO-BINARY",
            "maintenance_window": (utcnow() + timedelta(days=1)).isoformat(),
            "notes": f"token={CANARY}",
        },
    )
    assert response.status_code == 201, response.text
    assert response.json()["applied_to_device"] is False
    assert CANARY not in response.text
    assert not controller.store.commands()
    for path in ("/api/maintenance/plans", "/api/maintenance/firmware", "/api/workbench"):
        result = client.get(path)
        assert result.status_code == 200
        assert CANARY not in result.text
    assert CANARY in controller.store.get("firmware_request", response.json()["id"])["notes"]
    headers = login(local, "viewer")
    assert (
        client.post(enabled_path, headers=headers, json={"revision": 2, "enabled": True}).status_code == 403
    )
    assert client.post("/api/maintenance/firmware/stage", headers=headers, json={}).status_code == 403
    assert (
        client.post("/api/workbench/maintenance_plan", headers=headers, json={"data": {}}).status_code == 403
    )
    headers = login(local, "other")
    assert (
        client.post(enabled_path, headers=headers, json={"revision": 2, "enabled": True}).status_code == 403
    )


def test_work_order_export_matches_filters_and_scope(local):
    client, _ = local
    row = create(
        local,
        "work_order",
        title="=Synthetic inspection",
        due_date="2000-01-01",
        description=f"api_key={CANARY}",
    )
    create(local, "work_order", title="Different future work", due_date="2099-01-01")
    for query in ({"q": "inspection"}, {"status": "open"}, {"overdue": "true"}, {"q": "nothing"}):
        listing = client.get("/api/maintenance/work-orders", params=query).json()
        result = client.get("/api/maintenance/work-orders/export", params=query)
        assert result.status_code == 200
        assert CANARY not in result.text
        rows = list(csv.DictReader(io.StringIO(result.text.lstrip("\ufeff"))))
        assert [r["id"] for r in rows] == [r["id"] for r in listing["items"]]
        for item in rows:
            if item["id"] == row["id"]:
                assert item["title"].startswith("'=")
    login(local, "other")
    assert row["id"] not in client.get("/api/maintenance/work-orders/export").text
    assert client.get("/api/maintenance/work-orders/export?site_id=sim-site").status_code == 403
