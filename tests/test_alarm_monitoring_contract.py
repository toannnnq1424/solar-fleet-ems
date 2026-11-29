"""Alarm monitoring presentation stays separate from response workflow and IO.

Synthetic in-memory stores only. Authored for consolidated verification; no
customer configuration, vendor adapter calls or physical commands are used.
"""

import csv
import io
from datetime import datetime, timedelta

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.controller import entity_id
from solar_fleet.device_information import DeviceInformation
from solar_fleet.domain import utcnow
from solar_fleet.incident_models import AlarmObservation


def manual(local, **values):
    client, _ = local
    response = client.post(
        "/api/records/incident", headers=login(local, "engineer"),
        json={"site_id": "sim-site", "title": "Synthetic inspection", **values},
    )
    assert response.status_code == 201, response.text
    return response.json()


def observed(local, *, code="GRID_TEST", at=None, title="Synthetic grid alert", device_id="sim-device"):
    _, controller = local
    device = controller.device(device_id)
    binding = f"fixture-{device_id}"
    controller.store.put("binding", binding, {
        "id": binding, "device_id": device.id, "telemetry_enabled": True,
    })
    moment = at or utcnow() - timedelta(minutes=2)
    observation = AlarmObservation(
        namespace="simulator", code=code, source_event_id=f"{code}-start",
        title=title, description="Synthetic alarm only", severity="high", active=True,
        source_timestamp=moment, evidence_ids=["SIMULATOR-ALARM-CONTRACT"],
    )
    result = controller.incidents.apply_alarm(device, binding, observation)
    return controller.incidents.get(result["incident_id"]), device, binding, observation


def export_ids(response):
    assert response.status_code == 200, response.text
    return [row["ID"] for row in csv.DictReader(io.StringIO(response.text.lstrip("\ufeff")))]


def test_fault_state_counts_filters_csv_and_acknowledgement_are_independent(local):
    client, controller = local
    active, _, _, _ = observed(local)
    recovered, device, binding, observation = observed(local, code="BAT_TEST")
    controller.incidents.apply_alarm(device, binding, observation.model_copy(update={
        "source_event_id": "recovery", "active": False,
        "source_timestamp": observation.source_timestamp + timedelta(seconds=1),
    }))
    unknown = manual(local)
    headers = login(local, "operator")
    response = client.post(f"/api/incidents/{active['id']}/acknowledge", headers=headers, json={})
    assert response.status_code == 200
    assert response.json()["status"] == "acknowledged"
    assert response.json()["equipment_state"] == "ACTIVE"
    before = controller.incidents.get(active["id"])
    rejected = client.post(f"/api/incidents/{active['id']}/transition", headers=headers, json={
        "revision": before["revision"], "status": "resolved", "note": "Operator acknowledgement only",
    })
    assert rejected.status_code == 409
    assert controller.incidents.get(active["id"]) == before

    summary = client.get("/api/incidents/summary").json()
    assert summary["total"] == 3
    assert summary["by_equipment_state"] == {"ACTIVE": 1, "RECOVERED": 1, "UNKNOWN": 1}
    for state, row in [("ACTIVE", active), ("RECOVERED", recovered), ("UNKNOWN", unknown)]:
        query = {"equipment_state": state}
        listing = client.get("/api/incidents", params=query).json()
        assert [item["id"] for item in listing["items"]] == [row["id"]]
        assert export_ids(client.get("/api/incidents/export", params=query)) == [row["id"]]
        filtered = client.get("/api/incidents/summary", params=query).json()
        assert filtered["total"] == 1 and filtered["by_equipment_state"] == {state: 1}
    assert not controller.store.commands()


def test_occurrence_period_uses_aware_source_time_not_assignment_time(local):
    client, controller = local
    # Local calendar 15 October, UTC calendar 14 October: explicitly UTC date inputs.
    source_time = datetime.fromisoformat("2026-10-15T00:20:00+07:00")
    row, _, _, _ = observed(local, at=source_time)
    headers = login(local, "operator")
    changed = client.post(f"/api/incidents/{row['id']}/notes", headers=headers, json={
        "revision": row["revision"], "text": "Synthetic later investigation",
    })
    assert changed.status_code == 200
    shown = client.get(f"/api/incidents/{row['id']}/detail").json()["incident"]
    assert shown["occurred_at"] == "2026-10-14T17:20:00+00:00"
    assert shown["occurred_at"] != shown["updated_at"]
    assert controller.store.get("incident", row["id"])["first_observed_at"] == row["first_observed_at"]
    for day, expected in [("2026-10-14", [row["id"]]), ("2026-10-15", [])]:
        query = {"observed_from": day, "observed_to": day}
        listing = client.get("/api/incidents", params=query).json()
        assert [item["id"] for item in listing["items"]] == expected
        assert export_ids(client.get("/api/incidents/export", params=query)) == expected
        assert client.get("/api/incidents/summary", params=query).json()["total"] == len(expected)


@pytest.mark.parametrize("query", [
    {"equipment_state": "resolved"}, {"observed_from": "nonsense"},
    {"observed_from": "2026-10-16", "observed_to": "2026-10-14"},
])
def test_invalid_monitoring_filters_are_rejected_consistently(local, query):
    client, _ = local
    login(local)
    for path in ("/api/incidents", "/api/incidents/summary", "/api/incidents/export"):
        assert client.get(path, params=query).status_code == 422


def test_search_reuses_scoped_reported_name_and_invalidates_changed_context(local):
    client, controller = local
    row, device, _, _ = observed(local)
    controller.store.put("integration", device.integration_id, {
        "id": device.integration_id, "vendor": device.identity.vendor, "enabled": True,
    })
    key = entity_id(device.integration_id, "binding", device.vendor_id)
    controller.store.put("binding", key, {
        "id": key, "device_id": device.id, "site_id": device.site_id,
        "integration_id": device.integration_id, "vendor_device_sn": device.vendor_id,
        "source": "VENDOR_CLOUD", "telemetry_enabled": True,
    })
    controller.remember_information(device, DeviceInformation(
        serial=device.vendor_id, information_read=True, firmware_read=True,
        reported_name="Mái xưởng Đông", reported_model="FIXTURE100",
    ))
    login(local)
    for value in ("mái XƯỞNG", device.id, device.vendor_id, "GRID_TEST"):
        query = {"q": value}
        assert client.get("/api/incidents", params=query).json()["total"] == 1
        assert client.get("/api/incidents/summary", params=query).json()["total"] == 1
        assert export_ids(client.get("/api/incidents/export", params=query)) == [row["id"]]
    config = controller.store.get("integration", device.integration_id)
    controller.store.put("integration", device.integration_id, {**config, "enabled": False})
    assert client.get("/api/incidents?q=m%C3%A1i").json()["total"] == 0
    assert not controller.store.commands()


def test_scoped_sources_affected_counts_and_names_do_not_expand_alarm_authority(local):
    client, controller = local
    row, device, _, _ = observed(local, title="GRID_TEST")
    foreign = controller.store.get("device", "other-device")
    row.update(affected_devices=[device.id, device.id, foreign["id"]])
    real_key = row["alarm_sources"][0]
    real_source = controller.store.get("alarm_source", real_key)
    row["alarm_sources"] += ["wrong-incident", "foreign-source"]
    controller.store.put("incident", row["id"], row)
    controller.store.put("alarm_source", "wrong-incident", {
        **real_source, "id": "wrong-incident", "incident_id": "unrelated",
        "binding_id": "PRIVATE-UNRELATED-CONNECTION",
    })
    controller.store.put("alarm_source", "foreign-source", {
        **real_source, "id": "foreign-source", "site_id": "other-site",
        "binding_id": "PRIVATE-FOREIGN-CONNECTION",
    })
    login(local, "viewer")
    detail = client.get(f"/api/incidents/{row['id']}/detail")
    assert detail.status_code == 200
    shown = detail.json()["incident"]
    assert shown["title"] == "GRID_TEST"  # Stored evidence is not rewritten as a guessed translation.
    assert shown["display_title"] == "Báo động thiết bị"
    assert shown["display_title_en"] == "Equipment alert"
    assert shown["affected_devices"] == [device.id] and shown["affected_count"] == 1
    assert shown['alarm_sources'] == [real_key]
    assert [s["id"] for s in detail.json()["sources"]] == [real_key]
    assert "PRIVATE-" not in detail.text
    assert client.get("/api/incidents?site_id=other-site").status_code == 403
    assert client.get("/api/incidents/summary?site_id=other-site").status_code == 403
    assert client.get("/api/incidents/export?site_id=other-site").status_code == 403
    assert client.post(f"/api/incidents/{row['id']}/acknowledge", headers=login(local, "viewer"), json={}).status_code == 403


def test_unknown_device_state_is_not_inferred_from_closed_manual_workflow(local):
    client, controller = local
    row = manual(local)
    row.update(status="closed", equipment_state="unexpected", device_id="other-device",
               affected_devices=["other-device"], resolved_at=utcnow().isoformat())
    controller.store.put("incident", row["id"], row)
    shown = client.get(f"/api/incidents/{row['id']}/detail").json()["incident"]
    assert shown["status"] == "closed" and shown["equipment_state"] == "UNKNOWN"
    assert shown["device_id"] is None and shown["affected_count"] == 0
    assert shown["affected_devices"] == []
    assert client.get("/api/incidents?equipment_state=RECOVERED").json()["total"] == 0
    assert client.get("/api/incidents?q=other-device").json()["total"] == 0
    assert not controller.store.commands()


def test_device_vendor_precedes_site_brand_without_inventing_alarm_cause(local):
    client, controller = local
    row, _, _, _ = observed(local)
    site = controller.store.get("site", "sim-site")
    controller.store.put("site", "sim-site", {**site, "vendor": "Other site brand"})
    row["category"] = "connectivity"
    controller.store.put("incident", row["id"], row)
    login(local)
    assert client.get("/api/incidents?vendor=SIMULATOR").json()["total"] == 1
    assert client.get("/api/incidents?vendor=Other%20site%20brand").json()["total"] == 0
    categories = client.get("/api/incidents/summary").json()["root_causes"]
    assert next(item for item in categories if item["category"] == "connectivity")["name"] == "Kết nối"
    assert "Internet" not in str(categories)
