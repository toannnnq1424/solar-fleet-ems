"""SEMS+ explicit consumption-monitor fields, in kWh (client prefixes base Wh)."""
import math

from ..energy_distribution import EnergyDistribution, EnergySplit

DISTRIBUTION_ITEMS = frozenset({"proSelfConsum", "proGrid", "proAcTotal",
    "proPvStoreContribution", "proPurchaseLoad", "proDieselLoad", "proConsum"})


def distribution_items(metadata):
    value = metadata.get("chartMap", {}).get("generate_flow_column") if isinstance(metadata.get("chartMap"), dict) else None
    return sorted(set(value.split(",")) & DISTRIBUTION_ITEMS) if isinstance(value, str) else []


def consumption_distribution(data):
    if not isinstance(data, dict) or not any(key in data for key in DISTRIBUTION_ITEMS):
        return None

    def energy(key):
        value = data.get(key)
        if value is None or isinstance(value, bool) or not isinstance(value, (int, float, str)):
            return None
        try:
            result = float(value)
        except (ValueError, OverflowError):
            return None
        return result if math.isfinite(result) and result >= 0 else None

    def split(parts, total, exception):
        flag = data.get(exception, False)
        status = "INVALID" if flag is not False else "INCOMPLETE"
        if flag is False and total is not None and all(value is not None for value in parts.values()):
            status = "REPORTED" if math.isclose(sum(parts.values()), total, abs_tol=0.02, rel_tol=0.0001) else "INVALID"
        return EnergySplit(status=status, total_kwh=total, parts_kwh=parts)

    ac = {"load": energy("proSelfConsum"), "grid": energy("proGrid")}
    load = {"pv_storage": energy("proPvStoreContribution"), "grid": energy("proPurchaseLoad"), "generator": energy("proDieselLoad")}
    total = sum(load.values()) if all(value is not None for value in load.values()) else None
    return EnergyDistribution(ac_generation=split(ac, energy("proAcTotal"), "proAcException"),
                              consumption=split(load, total, "proConsumException"))
