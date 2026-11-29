"""Advisory input regressions. Synthetic data only, no equipment calls."""

from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from test_ems_optimizer import BINDING, _auth_headers, publish_current

from solar_fleet.domain import Sample, Source, utcnow
from solar_fleet.ems_inputs import current_soc, hourly_inputs
from solar_fleet.ems_optimizer import FleetInverterBalancer, InverterFleetMember


def sample(now, **changes):
    return Sample(device_id="sim-device", binding_id=BINDING, metric="battery_soc",
                  value=45, unit="%", source=Source.CLOUD, source_timestamp=now,
                  received_at=now, quality="GOOD", stale=False).model_dump(mode="json") | changes


@pytest.mark.parametrize("change", [
    {"value": True}, {"value": float("nan")}, {"value": -1}, {"value": 101},
    {"value": None}, {"quality": "UNVERIFIED"}, {"quality": "DISAGREEMENT"},
    {"stale": True}, {"unit": "kWh"}, {"source_timestamp": None},
    {"source_timestamp": "2026-10-18T00:00:00"}, {"device_id": "other-device"},
    {"binding_id": ""},
])
def test_current_soc_rejects_unverified_or_mismatched_observations(change):
    now = utcnow()
    assert current_soc({"samples": [sample(now, **change)]}, "sim-device", now) is None


@pytest.mark.parametrize("age", [-60, 301, 3600])
def test_new_receipt_never_renews_source_clock(age):
    now = utcnow()
    raw = sample(now, source_timestamp=(now - timedelta(seconds=age)).isoformat())
    assert current_soc({"samples": [raw]}, "sim-device", now) is None


def test_future_at_receipt_never_becomes_valid_later_and_conflicts_rejected():
    now = utcnow()
    raw = sample(now, received_at=(now - timedelta(minutes=1)).isoformat())
    assert current_soc({"samples": [raw]}, "sim-device", now) is None
    assert current_soc({"samples": [sample(now), sample(now, value=70)]}, "sim-device", now) is None
    assert current_soc({"samples": [sample(now, value=0)]}, "sim-device", now).value == 0


def history(now):
    return [sample(now, metric=metric, unit="W", value=0 if metric == "pv_w" else 1000,
                   source_timestamp=(now - timedelta(hours=h)).isoformat())
            for h in range(1, 25) for metric in ("pv_w", "load_w")]


@pytest.mark.parametrize("change", [
    {"value": None}, {"value": True}, {"value": -1}, {"unit": "kW"},
    {"quality": "UNVERIFIED"}, {"binding_id": "revoked"}, {"device_id": "foreign"},
    {"source_timestamp": None}, {"source": "SITE_AGENT"}, {"metric": "ppv"},
])
def test_missing_history_hour_cannot_be_filled_with_unverified_row(change):
    now = utcnow()
    rows = history(now)
    rows[0].update(change)
    assert hourly_inputs(rows, Sample.model_validate(sample(now)), "Asia/Ho_Chi_Minh", now) is None


def test_complete_zero_pv_history_is_valid_and_conflicting_alias_is_not():
    now = utcnow()
    rows = history(now)
    soc = Sample.model_validate(sample(now))
    assert hourly_inputs(rows, soc, "Asia/Ho_Chi_Minh", now) == ([0] * 24, [1] * 24)
    rows.append(rows[0] | {"metric": "pv_power", "value": 100})
    assert hourly_inputs(rows, soc, "Asia/Ho_Chi_Minh", now) is None


def test_profile_requires_paired_power_and_uses_equal_hour_weights():
    now = utcnow().replace(minute=30, second=0, microsecond=0)
    soc = Sample.model_validate(sample(now))
    rows = history(now)
    older = now - timedelta(hours=25)
    rows[1]["source_timestamp"] = older.isoformat()
    assert hourly_inputs(rows, soc, "Asia/Ho_Chi_Minh", now) is None

    rows[1]["source_timestamp"] = (now - timedelta(hours=1)).isoformat()
    rows.extend(
        rows[channel] | {"source_timestamp": (older + timedelta(minutes=offset)).isoformat(), "value": watts}
        for offset in (-10, -5, 0, 5, 10)
        for channel, watts in enumerate((4000, 7000))
    )
    pv, load = hourly_inputs(rows, soc, "Asia/Ho_Chi_Minh", now)
    hour = older.astimezone(ZoneInfo("Asia/Ho_Chi_Minh")).hour
    assert pv[hour] == 2
    assert load[hour] == 4


def configure(ctl):
    now = utcnow()
    soc = Sample.model_validate(sample(now))
    publish_current(ctl, [soc])
    device = ctl.store.get("device", "sim-device")
    device["metadata"] = {"battery_capacity_wh": 10000, "rated_power_w": 5000,
                          "max_charge_kw": 5, "max_discharge_kw": 5}
    ctl.store.put("device", "sim-device", device)
    ctl.store.add_samples([soc] + [Sample.model_validate(s) for s in history(now)])


def test_history_keeps_full_day_when_newer_unrelated_metrics_fill_generic_limit(local):
    client, ctl = local
    configure(ctl)
    now = utcnow().replace(minute=0, second=0, microsecond=0)
    telemetry = sample(now, metric="inverter_temp_c", unit="°C", value=35)
    ctl.store.add_samples([
        Sample.model_validate(telemetry | {"source_timestamp": now - timedelta(milliseconds=index)})
        for index in range(5001)
    ])

    response = client.get("/api/sites/sim-site/ems-optimization", headers=_auth_headers(client))

    assert response.status_code == 200, response.json()
    assert len(response.json()["slots_24h"]) == 24


def test_dispatch_reads_archived_history_and_respects_newer_quality_corrections(local):
    client, ctl = local
    configure(ctl)
    store = ctl.store
    rows = store.history("sim-device")
    old = next(row for row in rows if row["metric"] == "load_w")
    corrected = Sample.model_validate(old | {"quality": "INVALID", "received_at": utcnow()})
    # Emulate a pruned projection and keep the durable receipts.
    store.db.execute("DELETE FROM samples WHERE device_id=? AND metric IN (?,?)",
                     ("sim-device", "load_w", "pv_w"))
    headers = _auth_headers(client)
    path = "/api/sites/sim-site/ems-optimization"
    initial = client.get(path, headers=headers)
    assert initial.status_code == 200

    def archive_correction(point, site_id):
        store.archive_receipt(site_id=site_id, device_id=point.device_id,
                              integration_id="sim-account", binding_id=point.binding_id,
                              source=point.source, received_at=point.received_at, samples=[point])

    archive_correction(corrected, "other-site")
    store.add_samples([corrected.model_copy(update={
        "value": 999_000, "quality": "GOOD", "received_at": utcnow(),
    })], archive=False)
    scoped = client.get(path, headers=headers)
    assert scoped.status_code == 200
    assert [hour["load_kw"] for hour in scoped.json()["slots_24h"]] == [
        hour["load_kw"] for hour in initial.json()["slots_24h"]
    ]
    archive_correction(corrected, "sim-site")
    result = client.get(path, headers=headers)
    assert result.status_code == 422
    assert result.json()["detail"] == "complete_verified_hourly_profile_required"
    archive_correction(corrected.model_copy(update={"quality": "GOOD", "received_at": utcnow()}), "sim-site")
    assert client.get(path, headers=headers).status_code == 200


def test_advisory_respects_vendor_on_demand_history_policy(local):
    client, ctl = local
    configure(ctl)
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    assert current_soc(ctl.latest(ctl.device("sim-device")), "sim-device", utcnow()) is None

    response = client.get("/api/sites/sim-site/ems-optimization", headers=_auth_headers(client))

    assert response.status_code == 422
    assert response.json()["detail"] == "ems_local_history_unavailable"
    assert ctl.store.history("sim-device")


@pytest.mark.parametrize("mutation", ["binding", "integration", "latest", "quality", "source_time", "stale"])
def test_api_does_not_resurrect_history_when_current_source_invalid(local, mutation):
    client, ctl = local
    configure(ctl)
    if mutation == "binding":
        row = ctl.store.get("binding", BINDING)
        ctl.store.put("binding", BINDING, row | {"telemetry_enabled": False})
    elif mutation == "integration":
        row = ctl.store.get("integration", "sim-account")
        ctl.store.put("integration", "sim-account", row | {"enabled": False})
    else:
        row = ctl.store.get("latest", "sim-device")
        if mutation == "latest":
            row["samples"] = []
        elif mutation == "quality":
            row["samples"][0]["quality"] = "UNVERIFIED"
        elif mutation == "source_time":
            row["samples"][0]["source_timestamp"] = None
        else:
            row["samples"][0]["source_timestamp"] = (utcnow() - timedelta(hours=2)).isoformat()
        ctl.store.put("latest", "sim-device", row)
    headers = _auth_headers(client)
    assert client.get("/api/sites/sim-site/ems-optimization", headers=headers).status_code == 422
    assert client.post("/api/sites/sim-site/fleet-balance", json={"target_total_kw": 1}, headers=headers).status_code == 422
    assert not ctl.store.commands()


def test_explicit_device_boundary_provenance_and_no_cross_site_access(local):
    client, ctl = local
    configure(ctl)
    device = ctl.store.get("device", "sim-device")
    ctl.store.put("device", "second", device | {"id": "second", "vendor_id": "SECOND"})
    headers = _auth_headers(client)
    path = "/api/sites/sim-site/ems-optimization"
    assert client.get(path, headers=headers).json()["detail"] == "site_dispatch_device_required"
    site = ctl.store.get("site", "sim-site")
    ctl.store.put("site", "sim-site", site | {"dispatch_device_id": "other-device"})
    assert client.get(path, headers=headers).status_code == 422
    ctl.store.put("site", "sim-site", site | {"dispatch_device_id": "sim-device"})
    response = client.get(path, headers=headers)
    assert response.status_code == 200
    assert response.json()["device_id"] == "sim-device"
    assert response.json()["source_timestamp"] and response.json()["dispatch_enabled"] is False
    balanced = client.post("/api/sites/sim-site/fleet-balance", json={"target_total_kw": 1}, headers=headers).json()
    assert balanced["eligible_members"] == 1 and balanced["excluded_members"] == 1
    assert balanced["source_timestamps"].keys() == {"sim-device"}
    assert client.get(path, headers=_auth_headers(client, "other")).status_code == 403
    assert not ctl.store.commands()


def test_multi_inverter_allocation_requires_independent_declared_batteries(local, monkeypatch):
    client, ctl = local
    configure(ctl)
    base = ctl.store.get("device", "sim-device")
    for id, kind in (("second", "INVERTER"), ("battery-a", "BATTERY_BANK"), ("battery-b", "BATTERY")):
        ctl.store.put("device", id, base | {"id": id, "vendor_id": id, "type": kind})
    measured_at = utcnow()
    monkeypatch.setattr(ctl, "latest", lambda device: {"samples": [
        sample(measured_at, device_id=device.id, value=98),
    ]})
    headers = _auth_headers(client)
    path = "/api/sites/sim-site/fleet-balance"

    def allocate():
        return client.post(path, headers=headers, json={"target_total_kw": 5})

    def link(source, target):
        return {"source": source, "target": target, "connection": "DC"}

    for edges in (
        [],
        [link("sim-device", "battery-a"), link("second", "battery-a")],
        [link("sim-device", "battery-a"), link("second", "another-site-battery")],
    ):
        ctl.store.put("topology", "declared", {"site_id": "sim-site", "edges": edges})
        response = allocate()
        assert response.status_code == 422
        assert response.json()["detail"] == "fleet_battery_topology_required"

    ctl.store.put("topology", "declared", {
        "site_id": "sim-site", "edges": [link("sim-device", "battery-a"), link("battery-b", "second")],
    })
    response = allocate()
    assert response.status_code == 200, response.text
    assert response.json()["target_total_kw"] == pytest.approx(0.4)
    assert response.json()["battery_topology"] == "DECLARED_INDEPENDENT"
    assert response.json()["battery_devices"] == {"sim-device": "battery-a", "second": "battery-b"}
    assert response.json()["dispatch_enabled"] is False


@pytest.mark.parametrize("value", [0, -1, True, "NaN", "bad"])
def test_invalid_metadata_never_becomes_finite_rating(local, value):
    client, ctl = local
    configure(ctl)
    device = ctl.store.get("device", "sim-device")
    device["metadata"]["max_charge_kw"] = value
    ctl.store.put("device", "sim-device", device)
    headers = _auth_headers(client)
    assert client.get("/api/sites/sim-site/ems-optimization", headers=headers).status_code == 422
    assert client.post("/api/sites/sim-site/fleet-balance", json={"target_total_kw": 1}, headers=headers).status_code == 422


@pytest.mark.parametrize("mode,soc", [("charge", 99), ("discharge", 11)])
def test_allocation_respects_duration_energy_not_just_display_clamp(mode, soc):
    member = InverterFleetMember("one", 10, 10, soc)
    result = FleetInverterBalancer.balance_fleet([member], 10, mode, duration_hours=4)
    assert result.allocations["one"] <= 0.025
    assert result.total_target_kw == sum(result.allocations.values())
    assert 10 <= result.projected_socs["one"] <= 100


def test_idle_and_outside_floor_zero_power_does_not_invent_soc_energy():
    member = InverterFleetMember("one", 10, 10, 0)
    result = FleetInverterBalancer.balance_fleet([member], 10, "discharge")
    assert result.total_target_kw == 0 and result.projected_socs["one"] == 0
    assert FleetInverterBalancer.balance_fleet([member], 10, "idle").total_target_kw == 0
