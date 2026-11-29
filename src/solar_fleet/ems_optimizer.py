"""Rule-based EVN dispatch advisory and energy-bounded inverter fleet allocation."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
from typing import Any, Literal
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

from .domain import Device, utcnow
from .ems_inputs import POWER_METRICS, current_soc, hourly_inputs
from .planning_configuration import BatteryParameters
from .tariff_engine import EVN_TARIFF_TABLES, TariffTierSchedule


@dataclass
class InverterFleetMember:
    """State and capability of an individual inverter in a multi-inverter plant."""

    device_id: str
    rated_power_kw: float
    battery_capacity_kwh: float
    current_soc_pct: float
    min_soc_pct: float = 10.0
    max_soc_pct: float = 100.0
    max_charge_kw: float = 5.0
    max_discharge_kw: float = 5.0
    online: bool = True
    charge_efficiency: float = 1.0
    discharge_efficiency: float = 1.0


@dataclass
class FleetBalanceResult:
    """Result of multi-inverter power allocation."""

    total_target_kw: float
    mode: Literal["charge", "discharge", "idle"]
    allocations: dict[str, float]  # {device_id: allocated_power_kw}
    projected_socs: dict[str, float]  # {device_id: estimated SOC after dispatch duration}
    message: str = "ok"


class FleetInverterBalancer:
    """Balances power across multiple parallel inverters to equalize battery wear.

    Derived from batpred/inverter.py:
    - On CHARGE: Inverters with LOWER SOC receive higher charging power to catch up.
    - On DISCHARGE: Inverters with HIGHER SOC deliver higher discharging power.
    - Obeys individual inverter rated power, max charge/discharge rates, and SOC limits.
    """

    @staticmethod
    def balance_fleet(
        members: list[InverterFleetMember],
        target_total_kw: float,
        mode: Literal["charge", "discharge", "idle"],
        duration_hours: float = 1.0,
    ) -> FleetBalanceResult:
        if (mode not in ("charge", "discharge", "idle")
                or not positive_rating(duration_hours)
                or isinstance(target_total_kw, bool) or not math.isfinite(target_total_kw)
                or target_total_kw < 0 or len({m.device_id for m in members}) != len(members)):
            raise ValueError("invalid_fleet_allocation_inputs")
        for m in members:
            if (not all(positive_rating(v) for v in (m.rated_power_kw, m.battery_capacity_kwh,
                                                    m.max_charge_kw, m.max_discharge_kw))
                    or any(isinstance(v, bool) or not math.isfinite(v)
                           for v in (m.current_soc_pct, m.min_soc_pct, m.max_soc_pct))
                    or not 0 <= m.current_soc_pct <= 100
                    or not 0 <= m.min_soc_pct < m.max_soc_pct <= 100):
                raise ValueError("invalid_fleet_member")
        allocations = {member.device_id: 0.0 for member in members}
        projected = {member.device_id: member.current_soc_pct for member in members}
        if mode == "idle" or not any(member.online for member in members) or target_total_kw == 0:
            return FleetBalanceResult(0.0, "idle", allocations, projected)
        charging = mode == "charge"
        headroom = {}
        limits = {}
        for member in members:
            efficiency = member.charge_efficiency if charging else member.discharge_efficiency
            if not positive_rating(efficiency) or efficiency > 1:
                raise ValueError("invalid_fleet_member_efficiency")
            if not member.online:
                continue
            soc_room = (member.max_soc_pct - member.current_soc_pct if charging
                        else member.current_soc_pct - member.min_soc_pct)
            energy = member.battery_capacity_kwh * max(soc_room, 0) / 100
            if energy == 0:
                continue
            available_kw = energy / duration_hours
            available_kw = available_kw / efficiency if charging else available_kw * efficiency
            power_limit = member.max_charge_kw if charging else member.max_discharge_kw
            headroom[member.device_id] = energy
            limits[member.device_id] = min(available_kw, power_limit, member.rated_power_kw)

        # Saturated members leave the pool, so every subsequent pass allocates
        # the remaining target among members that can still accept or supply it.
        remaining = min(target_total_kw, sum(limits.values()))
        while headroom and remaining > 0:
            weight = sum(headroom.values())
            shares = {id: remaining * (energy / weight) for id, energy in headroom.items()}
            capped = [id for id, share in shares.items() if share >= limits[id]]
            if not capped:
                allocations.update(shares)
                break
            for id in capped:
                allocations[id] = limits[id]
                remaining -= limits[id]
                del headroom[id]

        for member in members:
            terminal_kwh = allocations[member.device_id] * duration_hours
            delta = (terminal_kwh * member.charge_efficiency if charging
                     else -terminal_kwh / member.discharge_efficiency)
            projected[member.device_id] += 100 * delta / member.battery_capacity_kwh
        return FleetBalanceResult(sum(allocations.values()), mode, allocations, projected)


@dataclass
class OptimizationPlanResult:
    """24-hour EVN-aware dispatch plan with cost savings and inverter TOU schedule."""

    site_id: str
    tariff_category: str
    voltage_level: str
    total_baseline_cost_vnd: float
    total_optimized_cost_vnd: float
    net_savings_vnd: float
    savings_pct: float
    slots_24h: list[dict[str, Any]]
    tou_programme: list[dict[str, Any]]
    battery_degradation_cost_vnd: float = 0.0
    net_profit_vnd: float = 0.0


class EVNTOUOptimizer:
    """Simulate rule-based dispatch with explicit battery and tariff assumptions."""

    def __init__(
        self,
        tariff_category: str = "MANUFACTURING",
        voltage_level: str | None = None,
        battery_capacity_kwh: float = 15.0,
        max_charge_kw: float = 6.0,
        max_discharge_kw: float = 6.0,
        battery_deg_cost_vnd_per_kwh: float = 500.0,  # ~0.02 USD/kWh cycle aging
        roundtrip_efficiency: float = 0.92,  # Typical LFP round-trip efficiency
        max_c_rate: float = 0.5,  # Safe continuous C-rate (0.5C)
        weekend_load_factor: float = 1.0,  # Optional scenario adjustment; observed load is kept by default.
        min_soc_pct: float = 10.0,
        max_soc_pct: float = 95.0,
        reserve_soc_pct: float = 20.0,
        charge_efficiency: float | None = None,
        discharge_efficiency: float | None = None,
    ):
        self.tariff_category = tariff_category
        self.voltage_level, self.rates = evn_rate_schedule(tariff_category, voltage_level)
        self.battery_capacity_kwh = battery_capacity_kwh
        self.max_charge_kw = max_charge_kw
        self.max_discharge_kw = max_discharge_kw
        self.battery_deg_cost_vnd = battery_deg_cost_vnd_per_kwh
        self.roundtrip_efficiency = roundtrip_efficiency
        self.max_c_rate = max_c_rate
        self.weekend_load_factor = weekend_load_factor
        self.min_soc_pct = min_soc_pct
        self.max_soc_pct = max_soc_pct
        self.reserve_soc_pct = reserve_soc_pct
        self.charge_efficiency = math.sqrt(roundtrip_efficiency) if charge_efficiency is None else charge_efficiency
        self.discharge_efficiency = (
            math.sqrt(roundtrip_efficiency) if discharge_efficiency is None else discharge_efficiency
        )

    def get_rate_for_dt(self, dt: datetime) -> float:
        tier = TariffTierSchedule.classify_hour(dt)
        if tier == "PEAK":
            return self.rates["peak"]
        elif tier == "OFF_PEAK":
            return self.rates["off_peak"]
        return self.rates["normal"]

    def optimize_24h(
        self,
        site_id: str,
        solar_kw_24h: list[float],
        load_kw_24h: list[float],
        start_hour: int = 0,
        initial_soc_pct: float = 50.0,
        *,
        start_at: datetime | None = None,
    ) -> OptimizationPlanResult:
        """Simulate hourly dispatch; keep all power at the AC boundary."""
        if len(solar_kw_24h) != 24 or len(load_kw_24h) != 24:
            raise ValueError("Full 24-hour solar and load profiles required")
        scalars = [initial_soc_pct, self.min_soc_pct, self.max_soc_pct, self.reserve_soc_pct,
                   self.weekend_load_factor, self.battery_deg_cost_vnd, *solar_kw_24h, *load_kw_24h]
        if (not all(positive_rating(v) for v in (self.battery_capacity_kwh, self.max_charge_kw,
                                                self.max_discharge_kw, self.roundtrip_efficiency, self.max_c_rate,
                                                self.charge_efficiency, self.discharge_efficiency))
                or any(isinstance(v, bool) or not math.isfinite(v) or v < 0 for v in scalars)
                or max(self.roundtrip_efficiency, self.charge_efficiency, self.discharge_efficiency) > 1
                or not 0 <= initial_soc_pct <= 100
                or not self.min_soc_pct <= self.reserve_soc_pct < self.max_soc_pct <= 100):
            raise ValueError("invalid_dispatch_assumptions")
        if start_at is None:
            zone = ZoneInfo("Asia/Ho_Chi_Minh")
            start_at = datetime.combine(datetime.now(zone).date(), time(start_hour), zone)
        if start_at.utcoffset() is None:
            raise ValueError("dispatch_start_timezone_required")
        start_utc = start_at.astimezone(UTC)
        capacity = self.battery_capacity_kwh
        energy_kwh = initial_soc_pct / 100 * capacity
        ceiling = self.max_soc_pct / 100 * capacity
        floor = self.reserve_soc_pct / 100 * capacity
        safe_chg_kw = min(self.max_charge_kw, capacity * self.max_c_rate)
        safe_dis_kw = min(self.max_discharge_kw, capacity * self.max_c_rate)
        baseline_cost_vnd = optimized_cost_vnd = discharged_kwh = 0.0
        slots = []
        tou_programme = []

        for h in range(24):
            slot_utc = start_utc + timedelta(hours=h)
            slot_dt = slot_utc.astimezone(start_at.tzinfo)
            mid = (slot_utc + timedelta(minutes=30)).astimezone(start_at.tzinfo)
            end = (slot_utc + timedelta(hours=1)).astimezone(start_at.tzinfo)
            first_tier = TariffTierSchedule.classify_hour(slot_dt)
            second_tier = TariffTierSchedule.classify_hour(mid)
            tier = first_tier if first_tier == second_tier else "MIXED"
            rate = (self.get_rate_for_dt(slot_dt) + self.get_rate_for_dt(mid)) / 2
            solar = solar_kw_24h[h]
            load = load_kw_24h[h] * (self.weekend_load_factor if slot_dt.weekday() >= 5 else 1.0)
            net = solar - load
            charge_room = max(0.0, ceiling - energy_kwh) / self.charge_efficiency
            discharge_room = max(0.0, energy_kwh - floor) * self.discharge_efficiency
            charge_kw = min(safe_chg_kw, charge_room, safe_chg_kw if tier == "OFF_PEAK" else max(net, 0.0))
            discharge_kw = 0.0 if charge_kw else min(safe_dis_kw, discharge_room, max(-net, 0.0))
            energy_kwh += charge_kw * self.charge_efficiency - discharge_kw / self.discharge_efficiency
            soc = energy_kwh / capacity * 100
            grid_import_kw = max(0.0, -net + charge_kw - discharge_kw)
            slot_cost = grid_import_kw * rate
            baseline_cost_vnd += max(0.0, -net) * rate
            optimized_cost_vnd += slot_cost
            discharged_kwh += discharge_kw
            grid_charge = charge_kw > max(net, 0.0)
            action = "SELF_CONSUMPTION"
            if charge_kw:
                action = "GRID_CHARGE" if grid_charge else "PV_CHARGE"
            elif discharge_kw:
                action = "PEAK_DISCHARGE" if tier == "PEAK" else "BATTERY_DISCHARGE"
            slots.append({
                "hour": slot_dt.hour, "start_at": slot_dt.isoformat(), "end_at": end.isoformat(),
                "tier": tier, "rate_vnd": rate, "solar_kw": solar, "load_kw": load,
                "action": action, "charge_kw": charge_kw, "discharge_kw": discharge_kw,
                "grid_import_kw": grid_import_kw, "battery_soc_pct": soc, "cost_vnd": round(slot_cost, 0),
            })
            # This interval list is an exact view of the advice, not a vendor programme.
            mode = "charge" if charge_kw else "discharge" if discharge_kw else "idle"
            state = {"mode": mode, "power_w": (charge_kw or discharge_kw) * 1000,
                     "grid_charge": grid_charge, "force_discharge": False}
            previous = tou_programme[-1] if tou_programme else None
            if previous and all(previous[key] == value for key, value in state.items()):
                previous.update(end_at=end.isoformat(), target_soc=soc)
            else:
                tou_programme.append({**state, "time": slot_dt.strftime("%H:%M"),
                                      "start_at": slot_dt.isoformat(), "end_at": end.isoformat(),
                                      "target_soc": soc})

        baseline_cost_vnd = round(baseline_cost_vnd, 0)
        optimized_cost_vnd = round(optimized_cost_vnd, 0)
        net_savings_vnd = baseline_cost_vnd - optimized_cost_vnd
        savings_pct = net_savings_vnd / baseline_cost_vnd * 100 if baseline_cost_vnd > 0 else 0.0
        degradation_cost_vnd = round(discharged_kwh * self.battery_deg_cost_vnd, 0)
        net_profit_vnd = net_savings_vnd - degradation_cost_vnd

        return OptimizationPlanResult(
            site_id=site_id,
            tariff_category=self.tariff_category,
            voltage_level=self.voltage_level,
            total_baseline_cost_vnd=round(baseline_cost_vnd, 0),
            total_optimized_cost_vnd=round(optimized_cost_vnd, 0),
            net_savings_vnd=round(net_savings_vnd, 0),
            savings_pct=round(savings_pct, 1),
            battery_degradation_cost_vnd=degradation_cost_vnd,
            net_profit_vnd=net_profit_vnd,
            slots_24h=slots,
            tou_programme=tou_programme,
        )

    def optimize_scenarios(
        self,
        site_id: str,
        solar_kw_24h: list[float],
        load_kw_24h: list[float],
        start_hour: int = 0,
        initial_soc_pct: float = 50.0,
        *,
        start_at: datetime | None = None,
    ) -> dict[str, Any]:
        """Compute multi-scenario projections (Low Solar -55% / Nominal / High Solar +35%).

        These are deterministic sensitivity scenarios (Low / Nominal / High solar generation),
        not empirical probabilistic quantiles.
        """
        nominal = self.optimize_24h(site_id, solar_kw_24h, load_kw_24h, start_hour, initial_soc_pct, start_at=start_at)
        solar_low = [max(0.0, s * 0.45) for s in solar_kw_24h]
        low_scenario = self.optimize_24h(site_id, solar_low, load_kw_24h, start_hour, initial_soc_pct, start_at=start_at)
        solar_high = [s * 1.35 for s in solar_kw_24h]
        high_scenario = self.optimize_24h(site_id, solar_high, load_kw_24h, start_hour, initial_soc_pct, start_at=start_at)
        return {
            "nominal": nominal,
            "low_solar_scenario": low_scenario,
            "high_solar_scenario": high_scenario,
            "p10_gloomy": low_scenario,
            "p90_sunny": high_scenario,
            "robust_savings_vnd": min(p.net_savings_vnd for p in (nominal, low_scenario, high_scenario)),
        }


class FleetBalanceRequest(BaseModel):
    target_total_kw: float = Field(..., ge=0, allow_inf_nan=False, strict=True)
    mode: Literal["charge", "discharge", "idle"] = "charge"
    duration_hours: float = Field(default=1.0, ge=0.1, le=24.0, allow_inf_nan=False, strict=True)


def positive_rating(value):
    return (not isinstance(value, bool) and isinstance(value, (int, float))
            and math.isfinite(value) and value > 0)


def evn_rate_schedule(category: str, voltage: str | None) -> tuple[str, dict[str, float]]:
    schedules = EVN_TARIFF_TABLES.get(category, {})
    if voltage is None:
        voltage = "LOW_VOLTAGE" if category == "ADMINISTRATIVE" else "LOW_VOLTAGE_UNDER_22KV"
    if voltage not in schedules:
        raise ValueError("evn_tariff_selection_invalid")
    return voltage, schedules[voltage]


def independent_batteries_for_allocation(store, site_id, inverter_ids, eligible_ids):
    """Use declared DC links solely to bound this advisory calculation."""
    battery_ids = {
        row["id"] for row in store.list("device")
        if row.get("site_id") == site_id
        and row.get("type", "").upper() in {"BATTERY", "BATTERY_BANK", "BAT_SYS", "BMS"}
        and not (row.get("metadata") or {}).get("discovery_missing")
    }
    batteries_by_inverter, inverters_by_battery = defaultdict(set), defaultdict(set)
    for topology in store.list("topology"):
        if topology.get("site_id") != site_id or topology.get("archived"):
            continue
        for edge in topology.get("edges", []):
            if not isinstance(edge, dict) or edge.get("connection") != "DC":
                continue
            inverter, battery = edge.get("source"), edge.get("target")
            if not isinstance(inverter, str) or not isinstance(battery, str):
                continue
            if inverter in battery_ids:
                inverter, battery = battery, inverter
            if inverter in inverter_ids and battery in battery_ids:
                batteries_by_inverter[inverter].add(battery)
                inverters_by_battery[battery].add(inverter)
    assigned = {}
    for inverter in eligible_ids:
        batteries = batteries_by_inverter[inverter]
        if len(batteries) != 1:
            raise HTTPException(422, "fleet_battery_topology_required")
        battery, = batteries
        if len(inverters_by_battery[battery]) != 1:
            raise HTTPException(422, "fleet_battery_topology_required")
        assigned[inverter] = battery
    return assigned


def install_ems_optimizer(app, controller, user):
    """Register EMS optimization and multi-inverter balancing endpoints."""

    @app.get("/api/sites/{site_id}/ems-optimization")
    async def get_site_ems_optimization(
        site_id: str,
        category: str = "MANUFACTURING",
        voltage: str | None = None,
        battery_kwh: float | None = None,
        max_charge_kw: float | None = None,
        max_discharge_kw: float | None = None,
        who=Depends(user) if user else None,
    ):
        if who and hasattr(who, "can_access") and not who.can_access(site_id):
            raise HTTPException(403, "site_access_denied")

        site = controller.store.get("site", site_id)
        if not site:
            raise HTTPException(404, "site_not_found")
        try:
            voltage, _ = evn_rate_schedule(category, voltage)
        except ValueError:
            raise HTTPException(422, "evn_tariff_selection_invalid") from None

        # Retrieve active inverters and real battery SOC from telemetry store
        devices = [
            d for d in controller.store.list("device")
            if d.get("site_id") == site_id and d.get("type", "").lower() in ("inverter", "hybrid")
        ]
        if not devices:
            raise HTTPException(422, "site_has_no_inverter_devices")

        # Reuse the site's explicit measurement boundary; never borrow another
        # inverter's SOC or mix its history with this battery's configuration.
        selected = site.get("dispatch_device_id")
        primary_dev = next((d for d in devices if d["id"] == selected), None) if selected else (
            devices[0] if len(devices) == 1 else None)
        if primary_dev is None:
            raise HTTPException(422, "site_dispatch_device_required")
        if not controller.store.history_enabled:
            raise HTTPException(422, "ems_local_history_unavailable")
        dev_obj = Device.model_validate(primary_dev)
        latest = controller.latest(dev_obj) or {}
        now = utcnow()
        soc = current_soc(latest, dev_obj.id, now)
        if soc is None:
            raise HTTPException(422, "fresh_verified_battery_soc_required")

        # The saved planning configuration describes this selected battery.
        # Metadata and caller inputs are advisory when no site-specific model is supplied.
        battery = None
        raw_config = site.get("dispatch_config")
        if selected and isinstance(raw_config, dict):
            try:
                battery = BatteryParameters.model_validate({
                    key: raw_config[key] for key in BatteryParameters.model_fields
                })
            except (KeyError, ValueError):
                raise HTTPException(422, "invalid_battery_specifications") from None
        requested_ratings = any(v is not None for v in (battery_kwh, max_charge_kw, max_discharge_kw))
        if battery:
            battery_kwh = battery.capacity_kwh if battery_kwh is None else battery_kwh
            max_charge_kw = battery.max_charge_kw if max_charge_kw is None else max_charge_kw
            max_discharge_kw = battery.max_discharge_kw if max_discharge_kw is None else max_discharge_kw
        primary_meta = primary_dev.get("metadata") if isinstance(primary_dev.get("metadata"), dict) else {}
        if battery_kwh is None:
            bat_wh = primary_meta.get("battery_capacity_wh", primary_dev.get("battery_capacity_wh"))
            if positive_rating(bat_wh):
                battery_kwh = bat_wh / 1000.0
        if max_charge_kw is None:
            max_charge_kw = primary_meta.get("max_charge_kw", primary_dev.get("max_charge_kw"))
        if max_discharge_kw is None:
            max_discharge_kw = primary_meta.get("max_discharge_kw", primary_dev.get("max_discharge_kw"))

        if not all(positive_rating(v) for v in (battery_kwh, max_charge_kw, max_discharge_kw)):
            raise HTTPException(
                422,
                "insufficient_device_configuration: battery_kwh, max_charge_kw, max_discharge_kw "
                "must be configured in device/BMS metadata or provided explicitly in request parameters",
            )

        try:
            rows = controller.store.dispatch_observations(
                site_id, dev_obj.id, soc.binding_id, soc.source, tuple(POWER_METRICS),
                now - timedelta(days=7), now,
            )
            profiles = hourly_inputs(rows, soc, site.get("timezone"), now)
        except (ValueError, TypeError, KeyError):
            raise HTTPException(422, "site_timezone_required") from None
        if profiles is None:
            raise HTTPException(422, "complete_verified_hourly_profile_required")
        solar_kw, load_kw = profiles

        battery_options = {} if battery is None else {
            "charge_efficiency": battery.charge_efficiency, "discharge_efficiency": battery.discharge_efficiency,
            "roundtrip_efficiency": battery.charge_efficiency * battery.discharge_efficiency,
            "min_soc_pct": battery.min_soc_pct, "max_soc_pct": battery.max_soc_pct,
            "reserve_soc_pct": battery.reserve_soc_pct,
        }
        optimizer = EVNTOUOptimizer(
            tariff_category=category,
            voltage_level=voltage,
            battery_capacity_kwh=battery_kwh,
            max_charge_kw=max_charge_kw,
            max_discharge_kw=max_discharge_kw,
            **battery_options,
        )

        zone = ZoneInfo(site["timezone"])
        local_now = now.astimezone(zone)
        remaining_in_hour = timedelta(hours=1, minutes=-local_now.minute,
                                      seconds=-local_now.second, microseconds=-local_now.microsecond)
        start_at = (now.astimezone(UTC) + remaining_in_hour).astimezone(zone)
        hours = [(start_at.astimezone(UTC) + timedelta(hours=h)).astimezone(zone).hour for h in range(24)]
        scenarios = optimizer.optimize_scenarios(
            site_id=site_id,
            solar_kw_24h=[solar_kw[hour] for hour in hours],
            load_kw_24h=[load_kw[hour] for hour in hours],
            initial_soc_pct=soc.value,
            start_at=start_at,
        )
        plan = scenarios["nominal"]

        return {
            "site_id": site_id,
            "device_id": dev_obj.id,
            "source_timestamp": soc.source_timestamp.isoformat(),
            "status": "ESTIMATED",
            "dispatch_enabled": False,
            "dispatch_method": "RULE_BASED_ADVISORY",
            "timezone": site["timezone"],
            "battery_assumptions": {
                "source": "REQUEST_INPUTS" if requested_ratings else (
                    "SITE_PLANNING_CONFIGURATION" if battery else "DEVICE_METADATA_WITH_ESTIMATES"
                ),
                "initial_soc_pct": soc.value,
                "capacity_kwh": battery_kwh,
                "max_charge_kw": max_charge_kw,
                "max_discharge_kw": max_discharge_kw,
                "roundtrip_efficiency": optimizer.roundtrip_efficiency,
                "charge_efficiency": optimizer.charge_efficiency,
                "discharge_efficiency": optimizer.discharge_efficiency,
                "max_c_rate": optimizer.max_c_rate,
                "min_soc_pct": optimizer.min_soc_pct,
                "reserve_soc_pct": optimizer.reserve_soc_pct,
                "max_soc_pct": optimizer.max_soc_pct,
                "wear_vnd_per_kwh": optimizer.battery_deg_cost_vnd,
            },
            "history_method": "PAIRED_OBSERVED_HOURLY_MEAN",
            "tariff_category": plan.tariff_category,
            "voltage_level": plan.voltage_level,
            "total_baseline_cost_vnd": plan.total_baseline_cost_vnd,
            "total_optimized_cost_vnd": plan.total_optimized_cost_vnd,
            "net_savings_vnd": plan.net_savings_vnd,
            "savings_pct": plan.savings_pct,
            "battery_degradation_cost_vnd": plan.battery_degradation_cost_vnd,
            "net_profit_after_wear_vnd": plan.net_profit_vnd,
            "scenarios": {
                "nominal_savings_vnd": scenarios["nominal"].net_savings_vnd,
                "low_solar_savings_vnd": scenarios["low_solar_scenario"].net_savings_vnd,
                "high_solar_savings_vnd": scenarios["high_solar_scenario"].net_savings_vnd,
                "p10_gloomy_savings_vnd": scenarios["p10_gloomy"].net_savings_vnd,
                "p90_sunny_savings_vnd": scenarios["p90_sunny"].net_savings_vnd,
                "lowest_scenario_savings_vnd": scenarios["robust_savings_vnd"],
            },
            "slots_24h": plan.slots_24h,
            "tou_programme": {
                "deployable": False,
                "active_slots": len(plan.tou_programme),
                "slots": [dict(slot, index=index) for index, slot in enumerate(plan.tou_programme, 1)],
            },
        }

    @app.post("/api/sites/{site_id}/fleet-balance")
    async def post_site_fleet_balance(
        site_id: str,
        body: FleetBalanceRequest,
        who=Depends(user) if user else None,
    ):
        if who and hasattr(who, "can_access") and not who.can_access(site_id):
            raise HTTPException(403, "site_access_denied")
        if not controller.store.get("site", site_id):
            raise HTTPException(404, "site_not_found")

        devices = [
            d for d in controller.store.list("device")
            if d.get("site_id") == site_id and d.get("type", "").lower() in ("inverter", "hybrid")
        ]

        members = []
        source_times = {}
        now = utcnow()
        for d in devices:
            dev_dict = dict(d)
            meta = dev_dict.get("metadata") if isinstance(dev_dict.get("metadata"), dict) else {}
            rated_w = meta.get("rated_power_w", dev_dict.get("rated_power_w"))
            bat_wh = meta.get("battery_capacity_wh", dev_dict.get("battery_capacity_wh"))
            max_chg = meta.get("max_charge_kw", dev_dict.get("max_charge_kw"))
            max_dis = meta.get("max_discharge_kw", dev_dict.get("max_discharge_kw"))
            if (not all(positive_rating(v) for v in (rated_w, bat_wh, max_chg, max_dis))
                    or d.get("online") is not True):
                # Do not infer battery charge/discharge limits from inverter rated AC power
                continue
            clean_d = {k: v for k, v in dev_dict.items() if k in Device.model_fields}
            dev_obj = Device.model_validate(clean_d)
            latest = controller.latest(dev_obj) or {}
            soc = current_soc(latest, dev_obj.id, now)
            if soc is None:
                continue
            source_times[d["id"]] = soc.source_timestamp.isoformat()

            members.append(
                InverterFleetMember(
                    device_id=d["id"],
                    rated_power_kw=float(rated_w) / 1000.0,
                    battery_capacity_kwh=float(bat_wh) / 1000.0,
                    current_soc_pct=soc.value,
                    max_charge_kw=float(max_chg),
                    max_discharge_kw=float(max_dis),
                    online=bool(d.get("online", False)),
                )
            )

        if not members:
            raise HTTPException(
                422,
                "insufficient_device_configuration: active fleet members require verified rated_power_w, battery_capacity_wh, and battery_soc"
            )

        battery_devices = {}
        if len(members) > 1:
            battery_devices = independent_batteries_for_allocation(
                controller.store, site_id, {d["id"] for d in devices}, [m.device_id for m in members],
            )
        res = FleetInverterBalancer.balance_fleet(
            members=members,
            target_total_kw=body.target_total_kw,
            mode=body.mode,
            duration_hours=body.duration_hours,
        )

        return {
            "site_id": site_id,
            "dispatch_enabled": False,
            "battery_topology": "DECLARED_INDEPENDENT" if battery_devices else "SINGLE_MEMBER",
            "battery_devices": battery_devices,
            "source_timestamps": source_times,
            "eligible_members": len(members),
            "excluded_members": len(devices) - len(members),
            "target_total_kw": res.total_target_kw,
            "mode": res.mode,
            "allocations": res.allocations,
            "projected_socs": res.projected_socs,
            "message": res.message,
        }
