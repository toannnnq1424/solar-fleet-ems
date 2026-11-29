"""Tests for Plant Workspace: Benchmarking, Regions, Portfolio, and Onboarding."""

from datetime import UTC, datetime, timedelta

import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_plus import FLOW, STATION_INFO
from solar_fleet.domain import Sample, Source, utcnow


def test_fleet_plants_benchmarking_api(local):
    """Verify GET /api/fleet/plants-benchmarking returns ranking, PR, and specific yield."""
    client, _ = local
    headers = login(local, "admin")

    resp = client.get("/api/fleet/plants-benchmarking", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    assert "total_plants" in data
    assert "fleet_avg_pr_pct" in data
    assert "fleet_avg_specific_yield" in data
    assert "plants" in data
    assert "top_performers" in data

    assert data["fleet_avg_pr_pct"] is None
    assert data["fleet_avg_specific_yield"] is None
    assert data["coverage"] == {"with_capacity": 0, "with_daily_yield": 0, "with_specific_yield": 0}

    for plant in data["plants"]:
        assert "id" in plant
        assert "name" in plant
        assert "capacity_kwp" in plant
        assert "today_yield_kwh" in plant
        assert "specific_yield_kwh_per_kwp" in plant
        assert "performance_ratio_pct" in plant
        assert plant["status"] == "IRRADIANCE_REFERENCE_REQUIRED"


@pytest.fixture
def benchmark_station(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    source_clock = utcnow().replace(tzinfo=None).isoformat()

    def handler(request):
        if request.url.path == FLOW:
            # The Fleet report carries a vendor-local date, without a verified instant.
            return envelope({"id": "fixture-plant", "refreshTime": source_clock})
        if request.url.path == STATION_INFO:
            return envelope({"stationId": "fixture-plant", "pvInstallP": 20.0, "installedPower": 6.0})
        return reply(request)

    calls, _ = transport(monkeypatch, ctl, handler)
    connection = client.post("/api/connections/goodwe", json=BODY, headers=headers)
    assert connection.status_code == 201
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    site_id = next(site["id"] for site in ctl.store.list("site") if site.get("integration_id") == connection.json()["id"])
    report = ctl.reported_station(site_id)
    assert report["receipt_expired"] is False and report["measurement_fresh"] is False
    return site_id, calls


@pytest.mark.parametrize(("declared", "reported", "generation", "capacity", "source", "specific"), [
    (None, 20.0, 12.0, 20.0, "VENDOR_REPORTED", 0.6),
    (60.0, 20.0, 12.0, 60.0, "DECLARED", 0.2),
    (0.0, 20.0, 0.0, 20.0, "VENDOR_REPORTED", 0.0),
    (None, None, 12.0, None, None, None),
    (None, 0.0, 12.0, 0.0, "VENDOR_REPORTED", None),
    (None, 20.0, None, 20.0, "VENDOR_REPORTED", None),
    (None, 1e-300, 1e300, 1e-300, "VENDOR_REPORTED", None),
])
def test_benchmark_uses_fleet_pv_capacity_and_daily_yield(
    local, benchmark_station, declared, reported, generation, capacity, source, specific,
):
    client, ctl = local
    site_id, calls = benchmark_station
    if declared is not None:
        ctl.store.put("site_profile", site_id, {"capacity_kwp": declared})
    snapshot = ctl.store.get("station_report", site_id)
    report = snapshot["report"]
    day = report["source_clock"][:10]
    report["pv_capacity_kw"] = reported
    report["periods"]["today"]["generation_kwh"] = generation
    ctl.store.put("station_report", site_id, snapshot)
    before = len(calls)

    response = client.get("/api/fleet/plants-benchmarking")
    assert response.status_code == 200
    data = response.json()
    plant = next(plant for plant in data["plants"] if plant["id"] == site_id)
    assert plant["capacity_kwp"] == capacity
    assert plant["capacity_source"] == source
    assert plant["today_yield_kwh"] == generation
    assert plant["yield_day"] == (day if generation is not None else None)
    assert plant["yield_source"] == ("VENDOR_REPORTED" if generation is not None else None)
    assert plant["specific_yield_kwh_per_kwp"] == specific
    assert plant["performance_ratio_pct"] is None
    assert data["fleet_avg_specific_yield"] == specific
    assert data["coverage"] == {
        "with_capacity": int(capacity is not None and capacity > 0),
        "with_daily_yield": int(generation is not None),
        "with_specific_yield": int(specific is not None),
    }
    assert len(calls) == before
    assert (ctl.store.get("site_profile", site_id) or {}).get("capacity_kwp") == declared
    assert ctl.store.get("station_report", site_id) == snapshot


@pytest.mark.parametrize(("condition", "capacity", "generation"), [
    ("explicit_calendar", 20.0, 12.0),
    ("mismatched_bucket", 20.0, None),
    ("expired", None, None),
    ("wrong_station", None, None),
    ("old_credentials", None, None),
    ("out_of_scope", None, None),
])
def test_benchmark_qualifies_receipt_day_and_site_scope(local, benchmark_station, condition, capacity, generation):
    client, ctl = local
    site_id, _ = benchmark_station
    snapshot = ctl.store.get("station_report", site_id)
    report = snapshot["report"]
    day = report["source_clock"][:10]
    if condition == "explicit_calendar":
        report.update(calendar_day=day, source_clock=None)
    elif condition == "mismatched_bucket":
        yesterday = (datetime.fromisoformat(day).date() - timedelta(days=1)).isoformat()
        report["periods"]["today"].update(start_date=yesterday, end_date=yesterday)
    elif condition == "expired":
        snapshot["received_at"] = (utcnow() - timedelta(hours=1)).isoformat()
    elif condition == "wrong_station":
        report["station_id"] = "fixture-unrelated"
    elif condition == "old_credentials":
        snapshot["credential_revision"] = "fixture-old-revision"
    ctl.store.put("station_report", site_id, snapshot)
    if condition == "out_of_scope":
        login(local, "viewer")

    data = client.get("/api/fleet/plants-benchmarking").json()
    if condition == "out_of_scope":
        assert [plant["id"] for plant in data["plants"]] == ["sim-site"]
    else:
        plant = next(plant for plant in data["plants"] if plant["id"] == site_id)
        assert plant["capacity_kwp"] == capacity
        assert plant["today_yield_kwh"] == generation
    assert data["coverage"] == {
        "with_capacity": int(capacity is not None),
        "with_daily_yield": int(generation is not None),
        "with_specific_yield": int(generation is not None),
    }


def test_benchmark_keeps_qualified_canonical_yield_and_averages_only_comparable_plants(
    local, benchmark_station, monkeypatch,
):
    client, ctl = local
    site_id, _ = benchmark_station
    device = next(device for device in ctl.devices() if device.site_id == site_id)
    now = datetime(2026, 11, 28, 12, tzinfo=UTC)
    monkeypatch.setattr("solar_fleet.workspaces.utcnow", lambda: now)
    monkeypatch.setattr("solar_fleet.operational_views.utcnow", lambda: now)
    ctl.store.put("site_profile", site_id, {"timezone": "UTC"})
    ctl.store.put("site_profile", "sim-site", {"timezone": "UTC", "capacity_kwp": 10.0})
    for device_id, generation_wh in ((device.id, 30_000), ("sim-device", 5_000)):
        ctl.store.add_samples([
            Sample(device_id=device_id, binding_id="synthetic-counter", metric="pv_total_wh", value=value, unit="Wh",
                   source=Source.CLOUD, source_timestamp=stamp, received_at=now, quality="GOOD")
            for stamp, value in ((now.replace(hour=0), 1000), (now - timedelta(minutes=1), 1000 + generation_wh))
        ], archive=False)

    data = client.get("/api/fleet/plants-benchmarking").json()
    plant = next(plant for plant in data["plants"] if plant["id"] == site_id)
    assert plant["today_yield_kwh"] == 30.0
    assert plant["yield_source"] == "CANONICAL"
    assert plant["yield_day"] == "2026-11-28"
    assert plant["specific_yield_kwh_per_kwp"] == 1.5
    assert data["total_plants"] == 3
    assert data["coverage"] == {"with_capacity": 2, "with_daily_yield": 2, "with_specific_yield": 2}
    assert data["fleet_avg_specific_yield"] == 1.0


def test_fleet_regions_summary_api(local):
    """Verify GET /api/fleet/regions-summary aggregates plants by geographical regions."""
    client, _ = local
    headers = login(local, "admin")

    resp = client.get("/api/fleet/regions-summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    assert "total_sites" in data
    assert "regions" in data
    regions = data["regions"]
    assert "north" in regions
    assert "central" in regions
    assert "south" in regions

    for r_key, r_info in regions.items():
        assert "name" in r_info
        assert "plants_count" in r_info
        assert "total_kwp" in r_info
        assert "today_kwh" in r_info
        assert "sites" in r_info


def test_plant_onboarding_and_profile_lifecycle(local):
    """Verify onboarding a new plant with capacity, coordinates and timezone."""
    client, _ = local
    headers = login(local, "admin")

    # Create new plant via onboarding payload
    payload = {
        "name": "Binh Duong Logistics Hub Solar",
        "customer": "Logistics Corp Vietnam",
        "address": "VSIP II, Binh Duong",
        "timezone": "Asia/Ho_Chi_Minh",
        "capacity_kwp": 250.0,
        "latitude": 11.0542,
        "longitude": 106.6668,
    }
    resp = client.post("/api/sites", json=payload, headers=headers)
    assert resp.status_code in (200, 201)
    new_site = resp.json()
    assert new_site["name"] == "Binh Duong Logistics Hub Solar"
    assert new_site["capacity_kwp"] == 250.0
    site_id = new_site["id"]

    # Verify site appears in regions summary
    resp_regions = client.get("/api/fleet/regions-summary", headers=headers)
    assert resp_regions.status_code == 200
    south_sites = [s["id"] for s in resp_regions.json()["regions"]["south"]["sites"]]
    assert site_id in south_sites

    # Update plant profile
    update_payload = dict(new_site)
    update_payload["capacity_kwp"] = 300.0
    resp_update = client.post(f"/api/sites/{site_id}/profile", json=update_payload, headers=headers)
    assert resp_update.status_code == 200
    updated_site = resp_update.json()
    assert updated_site["capacity_kwp"] == 300.0


@pytest.mark.parametrize(("period", "query", "expected_days", "value", "covered", "specific"), [
    ("today", {}, 1, 0, 1, 0),
    ("week", {}, 7, 12, 2, None),
    ("month", {}, 29, 125, 29, 6.25),
    ("year", {}, 333, 800, 333, 40),
    ("custom", {"start_day": "2026-11-28", "end_day": "2026-11-29"}, 2, 12, 2, 0.6),
    ("custom", {"start_day": "2026-11-27", "end_day": "2026-11-27"}, 1, None, 0, None),
])
def test_benchmark_same_calendar_period_keep_zero_and_coverage(
    local, benchmark_station, monkeypatch, period, query, expected_days, value, covered, specific,
):
    client, ctl = local
    site_id, calls = benchmark_station
    now = datetime(2026, 11, 28, 20, tzinfo=UTC)
    monkeypatch.setattr("solar_fleet.operational_views.utcnow", lambda: now)
    monkeypatch.setattr("solar_fleet.controller.utcnow", lambda: now)
    snapshot = ctl.store.get("station_report", site_id)
    today = "2026-11-29"
    snapshot["received_at"] = now.isoformat()
    snapshot["report"].update(
        calendar_day=today, source_timezone="UTC+07:00",
        periods={key: {"start_date": start, "end_date": today, "generation_kwh": amount}
                 for key, start, amount in [("today", today, 0), ("month", "2026-11-01", 125),
                                            ("year", "2026-01-01", 800)]},
        daily_energy=[{"start_date": "2026-11-28", "end_date": "2026-11-28", "generation_kwh": 12}],
    )
    ctl.store.put("station_report", site_id, snapshot)
    before = len(calls)

    resp = client.get("/api/fleet/plants-benchmarking", params={"period": period, **query})
    assert resp.status_code == 200, resp.json()
    row = next(plant for plant in resp.json()["plants"] if plant["id"] == site_id)
    assert (row["requested_days"], row["observed_days"], row["period_yield_kwh"]) == (expected_days, covered, value)
    assert row["specific_yield_kwh_per_kwp"] == specific
    assert len(calls) == before
    assert ctl.store.commands() == []


@pytest.mark.parametrize("params", [
    {"period": "custom", "start_day": "20261128", "end_day": "2026-11-29"},
    {"period": "custom", "start_day": "2026-11-28", "end_day": "2026-11-27"},
    {"period": "custom", "start_day": "2024-11-28", "end_day": "2026-11-27"},
    {"period": "week", "start_day": "2026-11-28"},
])
def test_benchmark_rejects_invalid_comparison_dates(local, params):
    client, _ = local
    login(local)
    assert client.get("/api/fleet/plants-benchmarking", params=params).status_code == 422


def test_comparison_drops_yesterdays_in_progress_bucket_after_local_midnight():
    from solar_fleet.plant_benchmark import benchmark_energy, custom_period

    report = {
        "calendar_day": "2026-11-28",
        "source_timezone": "UTC+07:00",
        "periods": {"today": {"start_date": "2026-11-28", "end_date": "2026-11-28", "generation_kwh": 50}},
        "daily_energy": [
            {"start_date": "2026-11-27", "end_date": "2026-11-27", "generation_kwh": 0},
            {"start_date": "2026-11-28", "end_date": "2026-11-28", "generation_kwh": 50},
        ],
    }
    now = datetime(2026, 11, 28, 18, tzinfo=UTC)
    selected = custom_period("2026-11-27", "2026-11-28")
    partial = benchmark_energy(report, {}, now, "custom", selected)
    assert partial["period_yield_kwh"] == 0 and partial["observed_days"] == 1
    assert partial["history_request"] == {"start_day": "2026-11-28", "end_day": "2026-11-28"}
    complete = benchmark_energy(report, {"2026-11-28": 60}, now, "custom", selected)
    assert complete["period_yield_kwh"] == 60 and complete["observed_days"] == 2
    assert complete["history_request"] is None
