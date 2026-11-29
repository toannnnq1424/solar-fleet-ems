from datetime import timedelta

from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow


def test_network_projects_authenticated_batch_receipts_without_inference(local, monkeypatch):
    client, ctl = local
    network = "/api/sites/sim-site/network-status"
    received_at = utcnow() - timedelta(hours=6)
    monkeypatch.setattr("solar_fleet.agent.utcnow", lambda: received_at)
    headers = login(local)
    agent = client.post("/api/agents", headers=headers, json={
        "site_id": "sim-site", "name": "Fixture agent", "device_ids": ["sim-device"],
    }).json()
    agent_id = agent["id"]
    auth = {"Authorization": "Bearer " + agent["token"]}
    store = ctl.store
    store.put("agent", "legacy", {"id": "legacy", "site_id": "sim-site", "enabled": True,
                                "last_seen": received_at.isoformat(), "last_heartbeat": received_at.isoformat()})
    store.put("agent", "internal", {"id": "internal", "site_id": "sim-site",
                                  "enabled": True, "local_collector": True})

    def status():
        response = client.get(network)
        assert response.status_code == 200
        assert response.json()["local_agent"]["connected"] is None
        assert "token_hash" not in response.text and "last_digest" not in response.text
        assert agent["token"] not in response.text
        return {row["id"]: row for row in response.json()["agents"]}

    assert status()[agent_id]["last_upload_received_at"] is None
    payload = {
        "agent_id": agent_id, "sequence": 1, "version": "FIXTURE",
        "points": [{"device_id": "sim-device", "key": "pv_w", "value": 10, "unit": "W",
                    "timestamp": (received_at - timedelta(days=8)).isoformat()}],
    }
    batch = client.post("/api/agent/inbox", headers=auth, json=payload).json()
    assert batch["accepted"] and batch["dropped_expired"] == 1

    rows = status()
    assert rows[agent_id]["last_upload_received_at"] == received_at.isoformat()
    assert rows["legacy"]["last_upload_received_at"] is None
    assert rows["internal"]["local_collector"] and rows["internal"]["last_upload_received_at"] is None
    old_receipt = received_at
    received_at = utcnow()
    duplicate = client.post("/api/agent/inbox", headers=auth, json=payload).json()
    assert duplicate["duplicate"]
    assert status()[agent_id]["last_upload_received_at"] == old_receipt.isoformat()
    batch = client.post("/api/agent/inbox", headers=auth, json={**payload, "sequence": 2}).json()
    assert batch["accepted"] and not batch["duplicate"]
    assert status()[agent_id]["last_upload_received_at"] == received_at.isoformat()

    assert client.post(f"/api/agents/{agent_id}/revoke", headers=headers, json={}).status_code == 200
    row = status()[agent_id]
    assert row["enabled"] is False and row["last_upload_received_at"] == received_at.isoformat()
    assert client.get("/api/sites/other-site/network-status").json()["agents"] == []
    login(local, "other")
    assert client.get(network).status_code == 403
