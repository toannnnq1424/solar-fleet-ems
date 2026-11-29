"""Unit and API tests for EMS Optimizer and Multi-Inverter Fleet Balancer."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from random import Random

import pytest

from solar_fleet.controller import entity_id
from solar_fleet.ems_optimizer import (
    EVNTOUOptimizer,
    FleetInverterBalancer,
    InverterFleetMember,
)

ORIGIN = "http://127.0.0.1:8765"
PASSWORD = "SIMULATOR-workspace-password-only"
BINDING = entity_id("sim-account", "binding", "SIMULATOR-ONLY")


def publish_current(ctl, samples):
    """Exercise the real Controller.latest provenance gate with fixture data."""
    ctl.store.put("integration", "sim-account", {"id": "sim-account", "enabled": True, "vendor": "SIMULATOR"})
    site = ctl.store.get("site", "sim-site")
    ctl.store.put("site", "sim-site", site | {"source": "VENDOR_CLOUD"})
    ctl.store.put("binding", BINDING, {
        "id": BINDING, "device_id": "sim-device", "site_id": "sim-site",
        "integration_id": "sim-account", "vendor_device_sn": "SIMULATOR-ONLY",
        "source": "VENDOR_CLOUD", "telemetry_enabled": True,
    })
    ctl.store.put("latest", "sim-device", {
        "device_id": "sim-device", "site_id": "sim-site", "binding_id": BINDING,
        "source": "VENDOR_CLOUD", "samples": [s.model_dump(mode="json") for s in samples],
    })


def _auth_headers(client, username="admin"):
    res = client.post(
        "/api/login",
        json={"username": username, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert res.status_code == 200
    csrf = res.json()["csrf"]
    return {"Origin": ORIGIN, "X-CSRF-Token": csrf, "Content-Type": "application/json"}


class TestFleetInverterBalancer:
    def test_energy_limit_and_redistribution(self):
        nearly_full = InverterFleetMember("full", 5, 10, 98)
        constrained = InverterFleetMember("limited", 1, 10, 10)
        flexible = InverterFleetMember("flexible", 5, 10, 20)
        result = FleetInverterBalancer.balance_fleet([nearly_full, constrained, flexible], 6.2, "charge")
        assert result.allocations == pytest.approx({"full": 0.2, "limited": 1, "flexible": 5})
        assert result.projected_socs["full"] == pytest.approx(100)
        result = FleetInverterBalancer.balance_fleet(
            [InverterFleetMember("near-floor", 5, 10, 11, discharge_efficiency=0.8)],
            5, "discharge", duration_hours=2,
        )
        assert result.allocations["near-floor"] == pytest.approx(0.04)
        assert result.projected_socs["near-floor"] == pytest.approx(10)

    def test_charge_allocation_favors_empty_battery(self):
        """Inverter with 20% SOC should get more charge power than one with 80% SOC."""
        inv1 = InverterFleetMember("inv-01", rated_power_kw=10.0, battery_capacity_kwh=10.0, current_soc_pct=20.0, max_charge_kw=6.0)
        inv2 = InverterFleetMember("inv-02", rated_power_kw=10.0, battery_capacity_kwh=10.0, current_soc_pct=80.0, max_charge_kw=6.0)

        res = FleetInverterBalancer.balance_fleet([inv1, inv2], target_total_kw=8.0, mode="charge")
        assert res.mode == "charge"
        assert res.allocations["inv-01"] > res.allocations["inv-02"]
        # inv1 had 80% headroom, inv2 had 20% headroom -> 4:1 ratio
        assert res.allocations["inv-01"] >= 5.0
        assert res.allocations["inv-02"] <= 3.0

    def test_discharge_allocation_favors_full_battery(self):
        """Inverter with 90% SOC should discharge more power than one with 25% SOC."""
        inv1 = InverterFleetMember("inv-01", rated_power_kw=10.0, battery_capacity_kwh=10.0, current_soc_pct=90.0, max_discharge_kw=6.0)
        inv2 = InverterFleetMember("inv-02", rated_power_kw=10.0, battery_capacity_kwh=10.0, current_soc_pct=25.0, max_discharge_kw=6.0)

        res = FleetInverterBalancer.balance_fleet([inv1, inv2], target_total_kw=6.0, mode="discharge")
        assert res.mode == "discharge"
        assert res.allocations["inv-01"] > res.allocations["inv-02"]

    def test_offline_member_gets_zero_allocation(self):
        inv1 = InverterFleetMember("inv-01", rated_power_kw=5.0, battery_capacity_kwh=10.0, current_soc_pct=50.0, online=True)
        inv2 = InverterFleetMember("inv-02", rated_power_kw=5.0, battery_capacity_kwh=10.0, current_soc_pct=50.0, online=False)

        res = FleetInverterBalancer.balance_fleet([inv1, inv2], target_total_kw=4.0, mode="charge")
        assert res.allocations["inv-02"] == 0.0
        assert res.allocations["inv-01"] == 4.0


class TestEVNTOUOptimizer:
    def test_administrative_tariff_uses_its_own_rates(self):
        optimizer = EVNTOUOptimizer(tariff_category="ADMINISTRATIVE", voltage_level="MEDIUM_VOLTAGE")
        assert optimizer.voltage_level == "MEDIUM_VOLTAGE"
        assert set(optimizer.rates.values()) == {1806.0}
        assert EVNTOUOptimizer(tariff_category="ADMINISTRATIVE").voltage_level == "LOW_VOLTAGE"

    def test_dispatch_invariants_across_battery_specs_and_hourly_profiles(self):
        generator = Random(2811)
        start = datetime(2026, 11, 27, 20, tzinfo=timezone.utc)
        for _ in range(100):
            capacity = generator.uniform(1, 80)
            floor = generator.uniform(5, 30)
            ceiling = generator.uniform(75, 100)
            soc = generator.uniform(floor, ceiling)
            charge_efficiency = generator.uniform(0.65, 1)
            discharge_efficiency = generator.uniform(0.65, 1)
            max_charge, max_discharge = (generator.uniform(0.5, 20) for _ in range(2))
            optimizer = EVNTOUOptimizer(
                battery_capacity_kwh=capacity, reserve_soc_pct=floor, min_soc_pct=0,
                max_soc_pct=ceiling, max_charge_kw=max_charge, max_discharge_kw=max_discharge,
                charge_efficiency=charge_efficiency, discharge_efficiency=discharge_efficiency,
            )
            plan = optimizer.optimize_24h(
                "fixture", [generator.uniform(0, 20) for _ in range(24)],
                [generator.uniform(0, 20) for _ in range(24)], initial_soc_pct=soc, start_at=start,
            )
            for slot in plan.slots_24h:
                charge, discharge = slot["charge_kw"], slot["discharge_kw"]
                assert 0 <= charge <= max_charge and 0 <= discharge <= max_discharge
                assert not (charge and discharge)
                soc += 100 * (charge * charge_efficiency - discharge / discharge_efficiency) / capacity
                assert slot["battery_soc_pct"] == pytest.approx(soc, abs=1e-8)
                assert floor - 1e-8 <= soc <= ceiling + 1e-8

    def test_energy_conservation_and_tou_matches_dispatch(self, monkeypatch):
        from solar_fleet.ems_optimizer import TariffTierSchedule

        monkeypatch.setattr(TariffTierSchedule, "classify_hour", lambda _: "NORMAL")
        optimizer = EVNTOUOptimizer(battery_capacity_kwh=10, max_soc_pct=100)
        start = datetime(2026, 11, 27, 20, tzinfo=timezone.utc)
        loads = [5, 0, 4] + [0] * 21
        solar = [0, 10] + [0] * 22
        res = optimizer.optimize_24h("fixture", solar, loads, initial_soc_pct=30, start_at=start)
        eff = math.sqrt(0.92)
        assert res.slots_24h[0]["discharge_kw"] == pytest.approx(eff)
        assert res.slots_24h[0]["battery_soc_pct"] == pytest.approx(20)
        energy = 3.0
        for slot in res.slots_24h:
            energy += slot["charge_kw"] * eff - slot["discharge_kw"] / eff
            assert slot["battery_soc_pct"] == pytest.approx(energy * 10)
            assert 2 - 1e-9 <= energy <= 10 + 1e-9
            window = next(w for w in res.tou_programme
                          if w["start_at"] <= slot["start_at"] < w["end_at"])
            assert window["power_w"] == pytest.approx(1000 * (slot["charge_kw"] or slot["discharge_kw"]))
        assert res.slots_24h[4]["start_at"].startswith("2026-11-28T00:00")
        no_load = optimizer.optimize_24h("fixture", [0]*24, [0]*24, start_at=start)
        assert no_load.tou_programme[0]["mode"] == "idle"
        assert len(no_load.tou_programme) == 1

    def test_fractional_vnd_totals_reconcile_before_savings_and_profit(self, monkeypatch):
        from solar_fleet.ems_optimizer import TariffTierSchedule

        monkeypatch.setattr(TariffTierSchedule, "classify_hour", lambda dt: "NORMAL")
        optimizer = EVNTOUOptimizer(
            battery_capacity_kwh=1, roundtrip_efficiency=1, max_c_rate=1,
            min_soc_pct=0, reserve_soc_pct=0, weekend_load_factor=1,
        )
        monkeypatch.setattr(optimizer, "get_rate_for_dt", lambda dt: 1.5)
        # Exact scenario: raw baseline 2.4, optimized 1.6, raw savings 0.8.
        # Independent rounding wrongly reports 1 VND despite returned 2 - 2.
        result = optimizer.optimize_24h(
            "rounding-fixture", [0.0] * 24, [1.6] + [0.0] * 23,
            initial_soc_pct=100 * (0.8 / 1.5),
        )
        assert result.total_baseline_cost_vnd == 2
        assert result.total_optimized_cost_vnd == 2
        assert result.net_savings_vnd == 0
        assert result.savings_pct == 0
        assert result.net_profit_vnd == -result.battery_degradation_cost_vnd

    def test_monetary_identities_for_losses_zero_and_savings(self, monkeypatch):
        from solar_fleet.ems_optimizer import TariffTierSchedule

        for tier in ("NORMAL", "OFF_PEAK", "PEAK"):
            monkeypatch.setattr(TariffTierSchedule, "classify_hour", lambda dt, tier=tier: tier)
            for load in (0, 0.0002, 0.7, 1.2345, 8.12345):
                optimizer = EVNTOUOptimizer(weekend_load_factor=1)
                result = optimizer.optimize_24h("rounding-fixture", [0.0] * 24, [load] * 24)
                assert result.net_savings_vnd == result.total_baseline_cost_vnd - result.total_optimized_cost_vnd
                assert result.net_profit_vnd == result.net_savings_vnd - result.battery_degradation_cost_vnd
                expected_pct = round(result.net_savings_vnd / result.total_baseline_cost_vnd * 100, 1) if result.total_baseline_cost_vnd else 0
                assert result.savings_pct == expected_pct

    def test_optimizer_achieves_net_savings_on_manufacturing_tariff(self):
        optimizer = EVNTOUOptimizer(
            tariff_category="MANUFACTURING",
            voltage_level="LOW_VOLTAGE_UNDER_22KV",
            battery_capacity_kwh=15.0,
            max_charge_kw=6.0,
            max_discharge_kw=6.0,
        )
        typical_solar = [
            0.0, 0.0, 0.0, 0.0, 0.0, 0.2, 0.8, 2.0, 4.2, 6.5, 7.8, 8.5,
            8.2, 7.1, 5.2, 3.1, 1.2, 0.3, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
        ]
        typical_load = [
            1.5, 1.5, 1.5, 1.5, 2.0, 3.5, 5.0, 6.5, 7.0, 7.2, 7.0, 6.0,
            6.2, 7.1, 7.3, 6.8, 6.5, 7.0, 6.8, 5.5, 3.5, 2.5, 2.0, 1.8,
        ]

        res = optimizer.optimize_24h("site-01", typical_solar, typical_load, initial_soc_pct=40.0)
        assert res.total_baseline_cost_vnd > res.total_optimized_cost_vnd
        assert res.net_savings_vnd > 0.0
        assert res.savings_pct > 0.0  # Net positive savings via off-peak charge & peak shave
        assert len(res.slots_24h) == 24
        assert res.battery_degradation_cost_vnd >= 0.0
        assert res.net_profit_vnd == round(res.net_savings_vnd - res.battery_degradation_cost_vnd, 0)


    def test_optimizer_scenarios_p10_p90(self):
        optimizer = EVNTOUOptimizer(tariff_category="MANUFACTURING")
        solar = [0.0]*6 + [2.0, 5.0, 8.0, 9.0, 7.0, 3.0] + [0.0]*12
        load = [2.0]*24
        scenarios = optimizer.optimize_scenarios("site-01", solar, load)
        assert "nominal" in scenarios
        assert "p10_gloomy" in scenarios
        assert "p90_sunny" in scenarios
        assert scenarios["robust_savings_vnd"] <= scenarios["nominal"].net_savings_vnd

    def test_optimizer_configurable_soc_bounds(self):
        optimizer = EVNTOUOptimizer(
            tariff_category="MANUFACTURING",
            min_soc_pct=15.0,
            max_soc_pct=90.0,
            reserve_soc_pct=25.0,
        )
        solar = [0.0]*6 + [5.0]*6 + [0.0]*12
        load = [3.0]*24
        res = optimizer.optimize_24h("site-01", solar, load, initial_soc_pct=25.0)
        for slot in res.slots_24h:
            assert slot["battery_soc_pct"] >= 15.0
            assert slot["battery_soc_pct"] <= 90.0


class TestEMSAPI:
    def test_api_rejects_unavailable_tariff_combination(self, local):
        client, _ = local
        response = client.get(
            "/api/sites/sim-site/ems-optimization",
            params={"category": "ADMINISTRATIVE", "voltage": "HIGH_VOLTAGE_110KV"},
            headers=_auth_headers(client),
        )
        assert response.status_code == 422
        assert response.json()["detail"] == "evn_tariff_selection_invalid"

    def test_ems_optimization_route(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo

        from solar_fleet.domain import Sample, Source

        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        samples = [
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="soc_pct",
                value=45.0,
                unit="%",
                source=Source.CLOUD,
                source_timestamp=now,
                received_at=now,
                quality="GOOD",
            ),
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="pv_w",
                value=4500.0,
                unit="W",
                source=Source.CLOUD,
                source_timestamp=now - timedelta(hours=2),
                received_at=now - timedelta(hours=2),
                quality="GOOD",
            ),
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="load_w",
                value=6500.0,
                unit="W",
                source=Source.CLOUD,
                source_timestamp=now - timedelta(hours=2),
                received_at=now - timedelta(hours=2),
                quality="GOOD",
            ),
        ]
        publish_current(ctl, samples[:1])
        # Complete observed profile: one PV and load sample for each local hour.
        for hour in range(24):
            stamp = (now - timedelta(days=1)).replace(hour=hour)
            samples.extend(s.model_copy(update={"source_timestamp": stamp, "received_at": stamp})
                           for s in samples[1:3])
        ctl.store.add_samples(samples)

        resp = client.get(
            "/api/sites/sim-site/ems-optimization?category=MANUFACTURING&battery_kwh=15.0&max_charge_kw=6.0&max_discharge_kw=6.0",
            headers=headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["site_id"] == "sim-site"
        assert data["total_baseline_cost_vnd"] > 0
        assert data["net_savings_vnd"] == data["total_baseline_cost_vnd"] - data["total_optimized_cost_vnd"]
        assert len(data["slots_24h"]) == 24

        assert data["tou_programme"]["deployable"] is False
        assert data["tou_programme"]["slots"][0]["start_at"] == data["slots_24h"][0]["start_at"]
        assert data["tou_programme"]["slots"][-1]["end_at"] == data["slots_24h"][-1]["end_at"]

    def test_ems_optimization_fails_without_battery_specs(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        from datetime import datetime
        from zoneinfo import ZoneInfo

        from solar_fleet.domain import Sample, Source

        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        ctl.store.add_samples([
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="battery_soc",
                value=50.0,
                unit="%",
                source=Source.CLOUD,
                source_timestamp=now,
                received_at=now,
                quality="GOOD",
            ),
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="pv_power",
                value=3000.0,
                unit="W",
                source=Source.CLOUD,
                source_timestamp=now,
                received_at=now,
                quality="GOOD",
            ),
        ])

        # Missing battery_kwh, max_charge_kw, max_discharge_kw without device metadata -> 422
        publish_current(ctl, [Sample.model_validate(s) for s in ctl.store.history("sim-device") if s["metric"] == "battery_soc"])
        resp = client.get("/api/sites/sim-site/ems-optimization?category=MANUFACTURING", headers=headers)
        assert resp.status_code == 422
        assert "insufficient_device_configuration" in resp.json()["detail"]


    def test_ems_optimization_fails_without_battery_soc(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        from datetime import datetime, timedelta
        from zoneinfo import ZoneInfo

        from solar_fleet.domain import Sample, Source

        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))
        samples = [
            Sample(
                device_id="sim-device",
                binding_id="bind-01",
                metric="pv_power",
                value=4500.0,
                unit="W",
                source=Source.CLOUD,
                source_timestamp=now - timedelta(hours=2),
                received_at=now - timedelta(hours=2),
                quality="GOOD",
            ),
        ]
        ctl.store.add_samples(samples)

        resp = client.get("/api/sites/sim-site/ems-optimization?category=MANUFACTURING", headers=headers)
        assert resp.status_code == 422
        assert resp.json()["detail"] == "fresh_verified_battery_soc_required"

    def test_fleet_balance_route(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        from datetime import datetime
        from zoneinfo import ZoneInfo

        from solar_fleet.domain import Sample, Source

        now = datetime.now(ZoneInfo("Asia/Ho_Chi_Minh"))

        # Explicitly configure device with real physical ratings
        dev = ctl.store.get("device", "sim-device")
        dev.setdefault("metadata", {})
        dev["metadata"]["rated_power_w"] = 5000
        dev["metadata"]["battery_capacity_wh"] = 10000
        dev["metadata"]["max_charge_kw"] = 5.0
        dev["metadata"]["max_discharge_kw"] = 5.0
        dev["online"] = True
        ctl.store.put("device", "sim-device", dev)

        ctl.store.add_samples([
            Sample(
                device_id="sim-device",
                binding_id=BINDING,
                metric="battery_soc",
                value=45.0,
                unit="%",
                source=Source.CLOUD,
                source_timestamp=now,
                received_at=now,
                quality="GOOD",
            )
        ])

        publish_current(ctl, [Sample.model_validate(s) for s in ctl.store.history("sim-device") if s["metric"] == "battery_soc"])
        payload = {
            "target_total_kw": 12.0,
            "mode": "charge",
            "duration_hours": 1.0,
        }
        resp = client.post("/api/sites/sim-site/fleet-balance", json=payload, headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["target_total_kw"] == 5.0  # Clamped by single device max_charge_kw = 5.0
        assert data["mode"] == "charge"
        assert len(data["allocations"]) > 0

    def test_fleet_balance_fails_when_members_lack_configuration(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        # sim-device without rated_power_w / battery_capacity_wh
        payload = {
            "target_total_kw": 12.0,
            "mode": "charge",
            "duration_hours": 1.0,
        }
        resp = client.post("/api/sites/sim-site/fleet-balance", json=payload, headers=headers)
        assert resp.status_code == 422
        assert "insufficient_device_configuration" in resp.json()["detail"]
