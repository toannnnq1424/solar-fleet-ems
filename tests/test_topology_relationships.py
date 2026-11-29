"""GW48 scoped structural forests; synthetic discovery only, no live services.

Executed in the main consolidated phase; see GW48 evidence for receipts.
"""

import copy
import json

import pytest
from test_equipment_relationships import inventory, setup
from test_workspaces import PASSWORD, login

from solar_fleet.controller import entity_id
from solar_fleet.domain import Principal, Role, utcnow
from solar_fleet.equipment_relationships import EquipmentRelationships
from solar_fleet.operational_views import OperationalViews
from solar_fleet.security import create_user


def flatten(roots):
    return [node for root in roots for node in [root, *flatten(root["children"])]]


def topology(client, site_id):
    response = client.get(f"/api/sites/{site_id}/topology-detail")
    assert response.status_code == 200
    return response.json()


def add_unlinked(ctl, parent):
    for kind in ("LOGGER", "METER"):
        device = parent.model_copy(update={
            "id": f"sim-unlinked-{kind}", "vendor_id": f"SIM-{kind}", "name": kind, "type": kind,
            "logger_id": parent.id,  # Metadata alone never creates an equipment parent.
        })
        ctl.store.put("device", device.id, device.model_dump(mode="json"))


def test_scoped_forest_keeps_explicit_bank_ports_and_unlinked_inventory_separate(local, monkeypatch):
    client, ctl, _, _, devices, calls = setup(local, monkeypatch, nested=True)
    parent = devices["parent-a"]
    add_unlinked(ctl, parent)
    before_calls = len(calls)
    body = topology(client, parent.site_id)
    forest = body["equipment_hierarchy"]
    nodes = {row["id"]: row for row in flatten(forest["roots"])}
    assert forest["site_id"] == parent.site_id
    assert forest["quality"] == "VENDOR_REPORTED" and forest["control_eligible"] is False
    assert forest["omitted_ids"] == [] and forest["truncated"] is False
    bank = nodes[devices["battery-z"].id]
    assert bank["parent_id"] == parent.id and bank["port"] is None
    assert [(row["id"], row["port"]) for row in bank["children"]] == [
        (devices["battery-port-one"].id, "1"), (devices["battery-port-two"].id, "2"),
    ]
    assert set(forest["unlinked_ids"]) == {"sim-unlinked-LOGGER", "sim-unlinked-METER"}
    assert all(set(row) == {"id", "parent_id", "port", "children"} for row in nodes.values())
    assert body["edges"] == [] and body["records"] == [] and body["connection_source"] == "DECLARED"
    assert all(row["status"] == "UNKNOWN" for row in body["validation"].values())
    assert len(calls) == before_calls and not ctl.store.commands()


def test_electrical_records_are_not_equipment_parents_and_reported_ports_are_not_batindex(local, monkeypatch):
    client, ctl, _, _, devices, calls = setup(local, monkeypatch, nested=True)
    parent, bank = devices["parent-a"], devices["battery-z"]
    add_unlinked(ctl, parent)
    edge = {"source": "sim-unlinked-LOGGER", "target": parent.id, "connection": "RS485"}
    ctl.store.put("topology", "sim-declared", {"id": "sim-declared", "site_id": parent.site_id, "edges": [edge]})
    row = ctl.store.get("equipment_relationship", bank.id)
    ctl.store.put("equipment_relationship", bank.id, {**row, "raw": "SIM_PRIVATE_RELATION", "batIndex": 8})
    body = topology(client, parent.site_id)
    assert body["edges"] == [edge]
    assert "sim-unlinked-LOGGER" in body["equipment_hierarchy"]["unlinked_ids"]
    encoded = json.dumps(body["equipment_hierarchy"])
    assert all(key not in encoded for key in ("context", "credential_revision", "SIM_PRIVATE_RELATION", "batIndex", "connection", "reading", "evidence_ids"))
    assert ctl.store.db.execute("SELECT count(*) FROM samples").fetchone()[0] == 0
    assert ctl.store.db.execute("SELECT count(*) FROM entities WHERE kind='latest'").fetchone()[0] == 0
    assert not ctl.store.commands()


@pytest.mark.parametrize("change", [
    "binding_aba", "integration_aba", "site_aba", "credentials_aba", "primary", "disabled",
    "telemetry_disabled", "identity", "missing", "cold_inventory", "retired", "corrupt_id",
])
def test_projection_reuses_current_primary_and_aba_qualification(local, monkeypatch, change):
    client, ctl, _, iid, devices, calls = setup(local, monkeypatch, nested=True)
    parent, child = devices["parent-a"], devices["battery-port-one"]
    count = len(calls)
    if change in {"binding_aba", "telemetry_disabled"}:
        key = entity_id(iid, "binding", child.vendor_id)
        before = ctl.store.get("binding", key)
        ctl.store.put("binding", key, {**before, "telemetry_enabled": False})
        if change.endswith("aba"):
            ctl.store.put("binding", key, before)
    elif change in {"integration_aba", "credentials_aba", "disabled"}:
        before = ctl.store.get("integration", iid)
        delta = {"credential_revision": "SIM-CHANGED"} if change == "credentials_aba" else {"enabled": False}
        ctl.store.put("integration", iid, {**before, **delta})
        if change.endswith("aba"):
            ctl.store.put("integration", iid, before)
    elif change == "site_aba":
        before = ctl.store.get("site", parent.site_id)
        ctl.store.put("site", parent.site_id, {**before, "integration_id": "SIM-OTHER-PRIMARY"})
        ctl.store.put("site", parent.site_id, before)
    elif change == "cold_inventory":
        ctl.adapters[iid].inventory_ready = False
    elif change in {"retired", "corrupt_id"}:
        row = ctl.store.get("equipment_relationship", child.id)
        ctl.store.put("equipment_relationship", child.id, {**row, **(
            {"active": False} if change == "retired" else {"id": {"SIM_PRIVATE_CORRUPTION": 1}}
        )})
    else:
        row = ctl.store.get("device", child.id)
        if change == "primary":
            row["integration_id"] = "SIM-OTHER-PRIMARY"
        elif change == "identity":
            row["identity"]["model"] = "SIM-OTHER-MODEL"
        else:
            row["metadata"]["discovery_missing"] = True
        ctl.store.put("device", child.id, row)
    forest = topology(client, parent.site_id)["equipment_hierarchy"]
    assert child.id not in {row["id"] for row in flatten(forest["roots"])}
    assert child.id in forest["unlinked_ids"]
    assert "SIM_PRIVATE_CORRUPTION" not in json.dumps(forest)
    assert len(calls) == count and not ctl.store.commands()


def test_poll_receipts_do_not_retire_membership_but_discovery_removal_does(local, monkeypatch):
    client, ctl, _, iid, devices, calls = setup(local, monkeypatch, nested=True)
    child, parent = devices["battery-port-one"], devices["parent-a"]
    row = ctl.store.get("device", child.id)
    ctl.store.put("device", child.id, {**row, "last_seen": utcnow().isoformat(), "online": False})
    assert child.id in {r["id"] for r in flatten(topology(client, parent.site_id)["equipment_hierarchy"]["roots"])}
    data = inventory(ctl, iid)
    for row in data[0][1]:
        row.pop("reportedRelationship", None)
    with ctl.store.transaction():
        ctl._persist_discovery(ctl.store.get("integration", iid), data)
    forest = topology(client, parent.site_id)["equipment_hierarchy"]
    assert forest["roots"] == [] and child.id in forest["unlinked_ids"]


def test_foreign_scope_cannot_enter_forest_or_relationship_metadata(local, monkeypatch):
    client, ctl, _, _, devices, calls = setup(local, monkeypatch, nested=True)
    parent, child = devices["parent-a"], devices["battery-z"]
    row = ctl.store.get("equipment_relationship", child.id)
    ctl.store.put("equipment_relationship", "sim-foreign", {**row, "id": "other-device", "site_id": "other-site"})
    login(local, "viewer")
    assert client.get(f"/api/sites/{parent.site_id}/topology-detail").status_code == 403
    login(local, "admin")
    own = topology(client, parent.site_id)
    assert "other-device" not in json.dumps(own) and "other-site" not in json.dumps(own)
    create_user(ctl.store, "sim-hierarchy-viewer", PASSWORD, Role.VIEWER, [parent.site_id])
    login(local, "sim-hierarchy-viewer")
    assert topology(client, parent.site_id)["equipment_hierarchy"]["roots"]
    assert client.get("/api/sites/other-site/topology-detail").status_code == 403
    # A correctly authorized projection still never consults out-of-scope IDs.
    forest = EquipmentRelationships(ctl).forest(parent.site_id, [parent])
    assert forest["roots"] == [] and forest["unlinked_ids"] == [parent.id]


def test_cycles_invalid_ports_and_duplicate_parent_records_fail_closed(local, monkeypatch):
    client, ctl, _, iid, devices, calls = setup(local, monkeypatch)
    parent, child = devices["parent-a"], devices["battery-z"]
    relationships = EquipmentRelationships(ctl)
    saved = ctl.store.get("equipment_relationship", child.id)
    ctl.store.put("equipment_relationship", parent.id, {
        **saved, "id": parent.id, "parent_id": child.id, "port": None,
        "context": relationships.context(child.id, parent.id),
    })
    forest = relationships.forest(parent.site_id, [parent, child])
    assert forest["roots"] == [] and set(forest["unlinked_ids"]) == {parent.id, child.id}
    ctl.store.put("equipment_relationship", parent.id, {**ctl.store.get("equipment_relationship", parent.id), "active": False})
    ctl.store.put("equipment_relationship", child.id, {**saved, "port": "BAT1"})
    assert relationships.forest(parent.site_id, [parent, child])["roots"] == []
    ctl.store.put("equipment_relationship", child.id, saved)
    other = devices["parent-b"]
    ctl.store.put("equipment_relationship", "sim-duplicate", {
        **saved, "parent_id": other.id, "context": relationships.context(other.id, child.id),
    })
    assert child.id in relationships.forest(parent.site_id, [parent, child, other])["unlinked_ids"]


def test_one_bounded_index_without_per_device_fleet_scans_readings_or_writes(local, monkeypatch):
    _, ctl, _, _, devices, _ = setup(local, monkeypatch, nested=True)
    parent = devices["parent-a"]
    relationships = EquipmentRelationships(ctl)
    scoped = list(devices.values())
    template = ctl.store.get("equipment_relationship", devices["battery-z"].id)
    for i in range(205):
        child = parent.model_copy(update={"id": f"SIM-MANY-{i:03d}", "vendor_id": f"SIM-MANY-{i:03d}"})
        ctl.store.put("device", child.id, child.model_dump(mode="json"))
        binding = ctl.store.get("binding", entity_id(parent.integration_id, "binding", parent.vendor_id))
        ctl.store.put("binding", entity_id(parent.integration_id, "binding", child.vendor_id), {
            **binding, "device_id": child.id, "vendor_device_sn": child.vendor_id,
        })
        ctl.store.put("equipment_relationship", child.id, {
            **template, "id": child.id, "parent_id": parent.id, "port": None,
            "context": relationships.context(parent.id, child.id),
        })
        scoped.append(child)
    before = copy.deepcopy(ctl.store.list("equipment_relationship"))
    original = ctl.store.list
    scans = []

    def listed(kind):
        scans.append(kind)
        return original(kind)

    def forbidden(*args, **kwargs):
        raise AssertionError("Forest must not scan the fleet per device or read telemetry")

    monkeypatch.setattr(ctl.store, "list", listed)
    for method in ("devices", "latest", "reported_information"):
        monkeypatch.setattr(ctl, method, forbidden)
    forest = relationships.forest(parent.site_id, scoped)
    assert scans == ["equipment_relationship"]
    assert len(flatten(forest["roots"])) == 200
    assert forest["truncated"] is True and forest["omitted_ids"]
    displayed = {r["id"] for r in flatten(forest["roots"])}
    assert displayed | set(forest["unlinked_ids"]) | set(forest["omitted_ids"]) == {d.id for d in scoped}
    assert original("equipment_relationship") == before and not ctl.store.commands()


def test_corrupt_over_depth_chain_is_bounded_without_hiding_inventory(local, monkeypatch):
    _, ctl, _, _, devices, _ = setup(local, monkeypatch)
    parent = devices["parent-a"]
    relationships = EquipmentRelationships(ctl)
    template = ctl.store.get("equipment_relationship", devices["battery-z"].id)
    scoped, previous = [parent], parent
    for depth in range(1, 7):
        child = parent.model_copy(update={"id": f"SIM-DEPTH-{depth}", "vendor_id": f"SIM-DEPTH-{depth}"})
        ctl.store.put("device", child.id, child.model_dump(mode="json"))
        binding = ctl.store.get("binding", entity_id(parent.integration_id, "binding", parent.vendor_id))
        ctl.store.put("binding", entity_id(parent.integration_id, "binding", child.vendor_id), {
            **binding, "device_id": child.id, "vendor_device_sn": child.vendor_id,
        })
        ctl.store.put("equipment_relationship", child.id, {
            **template, "id": child.id, "parent_id": previous.id, "port": None,
            "context": relationships.context(previous.id, child.id),
        })
        scoped.append(child)
        previous = child
    forest = relationships.forest(parent.site_id, scoped)
    assert len(flatten(forest["roots"])) == 5  # root plus at most four explicit levels
    assert set(forest["unlinked_ids"]) == {"SIM-DEPTH-5", "SIM-DEPTH-6"}
    assert not ctl.store.commands()


def test_topology_addition_preserves_gw47_operating_mode_availability(local, monkeypatch):
    _, ctl, _, iid, devices, _ = setup(local, monkeypatch, nested=True)
    adapter, device = ctl.adapters[iid], devices["parent-a"]
    monkeypatch.setattr(adapter, "operating_mode", lambda *args: None, raising=False)
    monkeypatch.setattr(adapter, "operating_mode_types", ("INVERTER",), raising=False)
    monkeypatch.setattr(adapter, "mode_settings", lambda *args: None, raising=False)
    monkeypatch.setattr(adapter, "mode_settings_types", frozenset({"INVERTER"}), raising=False)
    view = OperationalViews(ctl)
    who = Principal(id="SIM-USER", role=Role.VIEWER, site_ids=[device.site_id])
    assert view.control_state(device, who)["operating_mode_available"] is True
    assert view.control_state(device, who)["mode_settings_available"] is True
    assert view.control_state(devices["battery-z"], who)["operating_mode_available"] is False
    assert view.control_state(devices["battery-z"], who)["mode_settings_available"] is False
    ctl.adapters.pop(iid)
    assert view.control_state(device, who)["operating_mode_available"] is False
    assert view.control_state(device, who)["mode_settings_available"] is False
