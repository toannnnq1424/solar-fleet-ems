"""Declared topology read model stays site-scoped and does not invent wiring."""

from test_workspaces import login


def test_topology_filters_foreign_removed_and_self_endpoints(local, device):
    client, ctl = local
    peer = device.model_copy(update={"id": "sim-peer", "vendor_id": "SIM-PEER"})
    ctl.store.put("device", peer.id, peer.model_dump(mode="json"))
    links = [
        {"source": device.id, "target": peer.id},
        {"source": device.id, "target": "other-device", "connection": "AC"},
        {"source": "removed", "target": peer.id},
        {"source": device.id, "target": device.id},
    ]
    ctl.store.put("topology", "sim-links", {"id": "sim-links", "site_id": device.site_id, "edges": links})
    ctl.store.put("topology", "sim-archived", {"id": "sim-archived", "site_id": device.site_id,
                                             "edges": links, "archived": True})
    body = client.get("/api/sites/sim-site/topology-detail", headers=login(local)).json()
    assert body["edges"] == [links[0]]
    assert "connection" not in body["edges"][0]
    assert body["unresolved_connection_count"] == 3
    assert body["connection_source"] == "DECLARED"
    assert len(body["records"]) == 1
    assert body["records"][0]["edges"] == [links[0]]
    assert "other-device" not in str(body)


def test_topology_inventory_does_not_imply_links_or_live_status(local):
    client, _ = local
    body = client.get("/api/sites/sim-site/topology-detail", headers=login(local)).json()
    assert body["nodes"]
    assert body["edges"] == []
    assert body["unresolved_connection_count"] == 0
    assert all(node["status"] == "UNKNOWN" and node["power_kw"] is None for node in body["nodes"])


def test_topology_other_site_is_forbidden(local):
    client, _ = local
    response = client.get("/api/sites/other-site/topology-detail", headers=login(local, "viewer"))
    assert response.status_code == 403
