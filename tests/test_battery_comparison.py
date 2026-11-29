"""Own child battery comparison/export; no parent/station fallback or new I/O."""

from datetime import timedelta

import pytest
from test_comparison_api import values
from test_comparison_exports import exported
from test_equipment_relationships import setup
from test_workspaces import local as local

from solar_fleet.domain import utcnow


@pytest.mark.parametrize("output", ["query", "csv", "excel"])
def test_child_battery_comparison_preserves_own_zero_signed_power_and_units(local, monkeypatch, output):
    client, ctl, headers, _, devices, calls = setup(local, monkeypatch)
    zero, signed = devices["battery-z"], devices["battery-a"]
    before = len(calls)
    body = {
        "kind": "device",
        "target_ids": [zero.id, signed.id],
        "metric_ids": ["battery_soc_pct", "battery_power_kw"],
    }
    if output == "query":
        response = client.post("/api/comparison/query", json=body, headers=headers)
        data = values(response)
        assert [c["value"] for c in data["battery_soc_pct"]] == [0, 75]
        assert [c["value"] for c in data["battery_power_kw"]] == [0, -1.23]
        rows = {r["id"]: r for group in response.json()["groups"] for r in group["rows"]}
        assert rows["battery_soc_pct"]["unit"] == "%" and rows["battery_power_kw"]["unit"] == "kW"
        assert all(
            c["state"] == "AVAILABLE" and c["source_timestamp"] is None for row in data.values() for c in row
        )
    else:
        body.update(format=output, language="en")
        response = client.post("/api/comparison/export", json=body, headers=headers)
        _, rows = exported(response, output)
        soc = [r for r in rows if r["Metric"] == "Battery SOC"]
        power = [r for r in rows if r["Metric"] == "Battery power"]
        assert [float(r["Value"]) for r in soc] == [0, 75]
        assert [float(r["Value"]) for r in power] == [0, -1.23]
        assert all(r["Unit"] == "%" for r in soc) and all(r["Unit"] == "kW" for r in power)
        assert all(r["Measurement time (UTC)"] == "" for r in rows)
    assert len(calls) == before and not ctl.store.commands()
    assert ctl.store.list("report_archive") == []
    assert ctl.store.db.execute("select count(*) from entities where kind='latest'").fetchone()[0] == 0


def test_child_expiry_and_absence_do_not_borrow_fresh_parent_or_station_values(local, monkeypatch):
    client, ctl, headers, _, devices, calls = setup(local, monkeypatch)
    child, parent = devices["battery-z"], devices["parent-a"]
    row = ctl.store.get("latest", child.id)
    ctl.store.put("latest", child.id, {**row, "received_at": (utcnow() - timedelta(hours=1)).isoformat()})
    body = {
        "kind": "device",
        "target_ids": [child.id, parent.id],
        "metric_ids": ["battery_soc_pct", "battery_power_kw"],
    }
    before = len(calls)
    data = values(client.post("/api/comparison/query", json=body, headers=headers))
    for cells in data.values():
        assert cells[0]["value"] is None and cells[0]["state"] == "EXPIRED"
        assert cells[1]["state"] == "AVAILABLE"  # Parent's own report is separate.
    source = ctl.store.get("latest", parent.id)
    report = {**source["reported"], "battery_soc_pct": None, "battery_power_kw": None}
    ctl.store.put("latest", parent.id, {**source, "reported": report})
    data = values(client.post("/api/comparison/query", json=body, headers=headers))
    assert all(cells[1]["state"] == "UNAVAILABLE" and cells[1]["value"] is None for cells in data.values())
    assert len(calls) == before and not ctl.store.commands()
