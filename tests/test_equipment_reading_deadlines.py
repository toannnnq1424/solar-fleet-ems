"""Equipment display deadlines derive from selected measurements, never receipts."""

from datetime import datetime, timedelta

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import Sample, Source, utcnow


def observations(ctl, monkeypatch, *, age=0, quality="GOOD", unit="W", source=Source.SIMULATOR):
    measured = utcnow() - timedelta(seconds=age)
    rows = {}
    for device in ctl.devices():
        samples = [Sample(device_id=device.id, binding_id="SIM-READING", source=source,
                          source_timestamp=measured, received_at=utcnow(), quality=quality,
                          metric=metric, value=value, unit=units, stale=False).model_dump(mode="json")
                   for metric, value, units in (("pv_w", 0, unit), ("soc_pct", 42, "%"))]
        rows[device.id] = {"samples": samples, "received_at": utcnow().isoformat(),
                           "state": "HAS_DATA"}
    monkeypatch.setattr(ctl, "latest", lambda device: rows[device.id])
    return measured, rows


@pytest.mark.parametrize("age_limit", [30, 300])
def test_equipment_and_topology_share_source_deadlines_without_renewal(local, monkeypatch, age_limit):
    client, ctl = local
    login(local)
    ctl.store.put("source_policy", "sim-policy", {
        "id": "sim-policy", "site_id": "sim-site", "max_age_seconds": age_limit})
    measured, rows = observations(ctl, monkeypatch)
    saved = [dict(row) for row in rows.values()]
    path = "/api/fleet/devices-overview?site_id=sim-site"
    first = client.get(path).json()["devices"][0]
    second = client.get(path).json()["devices"][0]
    topology = client.get("/api/sites/sim-site/topology-detail").json()["nodes"][0]
    assert first["power_kw"] == 0 and first["soc_pct"] == 42
    assert first["reading_channels"] == second["reading_channels"] == topology["reading_channels"]
    map_row = next(row for row in client.get('/api/fleet/map-data').json()['plants'] if row['id'] == 'sim-site')
    assert map_row['current_power_kw'] == 0 and map_row['power_source'] == 'CANONICAL'
    assert datetime.fromisoformat(map_row['power_reading']['source_timestamp']) == measured
    for field, unit in (("power_kw", "W"), ("soc_pct", "%")):
        channel = first["reading_channels"][field]
        assert datetime.fromisoformat(channel['source_timestamp']) == measured
        assert channel == {"quality": "GOOD", "source": Source.SIMULATOR,
                           "binding_id": "SIM-READING", "source_timestamp": channel['source_timestamp'],
                           "metric": "pv_w" if field == "power_kw" else "soc_pct", "unit": unit,
                           "valid_until": (measured + timedelta(seconds=age_limit)).isoformat()}
        assert channel["source_timestamp"] != first["reading_summary"]["received_at"]
    assert saved == list(rows.values())
    assert not ctl.store.commands()


@pytest.mark.parametrize("change", [{"age": 301}, {"age": -6}, {"quality": "UNVERIFIED"},
                                    {"quality": "INVALID"}, {"quality": "MISSING"}, {"unit": "kW"}])
def test_absent_invalid_or_wrong_unit_power_has_no_display_deadline(local, monkeypatch, change):
    client, ctl = local
    login(local)
    observations(ctl, monkeypatch, **change)
    row = client.get("/api/fleet/devices-overview?site_id=sim-site").json()["devices"][0]
    assert row["power_kw"] is None
    assert row["reading_channels"]["power_kw"] == {
        "quality": "MISSING", "source_timestamp": None, "valid_until": None}
    assert not ctl.store.commands()


def test_selected_policy_source_and_archived_policy_control_display_deadline(local, monkeypatch):
    client, ctl = local
    login(local)
    measured, rows = observations(ctl, monkeypatch, source=Source.CLOUD)
    ctl.store.put("source_policy", "sim-policy", {
        "id": "sim-policy", "site_id": "sim-site", "priority": [Source.AGENT], "max_age_seconds": 50})
    row = client.get("/api/fleet/devices-overview?site_id=sim-site").json()["devices"][0]
    assert row["power_kw"] is None
    ctl.store.put("source_policy", "sim-policy", {
        "id": "sim-policy", "site_id": "sim-site", "archived": True, "max_age_seconds": 50})
    row = client.get("/api/fleet/devices-overview?site_id=sim-site").json()["devices"][0]
    assert row["power_kw"] == 0
    assert row["reading_channels"]["power_kw"]["valid_until"] == (measured + timedelta(seconds=300)).isoformat()
    for saved in rows.values():
        for sample in saved["samples"]:
            sample["source_timestamp"] = None
    row = client.get("/api/fleet/devices-overview?site_id=sim-site").json()["devices"][0]
    assert row["power_kw"] is None and row["soc_pct"] is None
    assert not ctl.store.commands()


def test_source_provenance_stays_site_scoped_and_vendor_report_not_promoted(local, monkeypatch):
    client, ctl = local
    login(local, "viewer")
    observations(ctl, monkeypatch, quality="UNVERIFIED")
    public = client.get("/api/fleet/devices-overview").json()
    assert {row["site_id"] for row in public["devices"]} == {"sim-site"}
    assert all(row["power_kw"] is None and row["soc_pct"] is None for row in public["devices"])
    assert client.get("/api/sites/other-site/topology-detail").status_code == 403
    assert client.get("/api/fleet/devices-overview?site_id=other-site").status_code == 403
    assert not ctl.store.commands()


@pytest.mark.parametrize("metric,bad", [("pv_w", -1), ("soc_pct", -1), ("soc_pct", 101)])
def test_invalid_canonical_display_values_not_shown_or_relabelled_zero(local, monkeypatch, metric, bad):
    client, ctl = local
    login(local)
    _, rows = observations(ctl, monkeypatch)
    for row in rows.values():
        next(sample for sample in row['samples'] if sample['metric'] == metric)['value'] = bad
    result = client.get('/api/fleet/devices-overview?site_id=sim-site').json()['devices'][0]
    field = 'power_kw' if metric == 'pv_w' else 'soc_pct'
    assert result[field] is None
    assert result['reading_channels'][field] == {
        'quality': 'INVALID', 'source_timestamp': None, 'valid_until': None}
    assert not ctl.store.commands()
