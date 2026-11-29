"""Pure parser for SEMS+ stations/sanki explicit links; no transport or totals inference.

Public-client evidence: docs/evidence/goodwe-allocation-contract-2026-10-12.md.
Generic models live in energy_allocation; this file owns vendor field translation.
"""

from __future__ import annotations

import math
import re

from .energy_allocation import AllocationSource, AllocationTarget, EnergyAllocation, EnergyAllocationEdge

SOURCES: dict[str, AllocationSource] = {
    "proPvStats": "solar",
    "proDischarStats": "battery",
    "proPurchaseStats": "grid",
    "proThirdStats": "third_party",
    "proDieselStats": "generator",
}
TARGETS: dict[str, AllocationTarget] = {
    "proCharStats": "battery",
    "proConsumStats": "load",
    "proGridStats": "grid",
}
_ITEMS = (*SOURCES, *TARGETS)
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def advertised_allocation_items(metadata: object) -> list[str]:
    """Allowlist the station's chartMap.generate_flow_snaki, preserving its spelling.

    Missing/malformed advertisement yields no request items. Unknown future items
    cannot authorize parsing unknown edges. No default full-node advertisement.
    """
    if not isinstance(metadata, dict):
        return []
    charts = metadata.get("chartMap")
    value = charts.get("generate_flow_snaki") if isinstance(charts, dict) else None
    if not isinstance(value, str) or len(value) > 2000:
        return []
    advertised = set(value.split(","))
    result = [item for item in _ITEMS if item in advertised]
    if not any(item in SOURCES for item in result) or not any(item in TARGETS for item in result):
        return []
    return result


def _energy_kwh(value: object) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    if isinstance(value, str) and (len(value) > 100 or not _DECIMAL.fullmatch(value)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and number >= 0 else None


def parse_energy_allocation(data: object, *, items: list[str] | tuple[str, ...]) -> EnergyAllocation:
    """Parse unwrapped successful sanki data with the exact advertised request items.

    Missing payload/links or no advertisement is UNAVAILABLE; an explicit empty
    links object is EMPTY. Any malformed/unsupported edge makes the whole result
    INVALID, without leaking a plausible partial diagram. Transport errors and
    vendor P0360 are handled by the caller, never passed here as successful data.
    """
    if not isinstance(items, (list, tuple)) or len(items) > len(_ITEMS):
        return EnergyAllocation(status="INVALID")
    if any(not isinstance(item, str) or item not in _ITEMS for item in items):
        return EnergyAllocation(status="INVALID")
    if len(set(items)) != len(items):
        return EnergyAllocation(status="INVALID")
    if not any(item in SOURCES for item in items) or not any(item in TARGETS for item in items):
        return EnergyAllocation(status="UNAVAILABLE")
    if data is None:
        return EnergyAllocation(status="UNAVAILABLE")
    if not isinstance(data, dict):
        return EnergyAllocation(status="INVALID")
    links = data.get("links")
    if links is None:
        return EnergyAllocation(status="UNAVAILABLE")
    if not isinstance(links, dict) or len(links) > len(SOURCES) * len(TARGETS):
        return EnergyAllocation(status="INVALID")
    if not links:
        return EnergyAllocation(status="EMPTY")
    edges = []
    for key, value in links.items():
        if not isinstance(key, str) or key.count(":") != 1:
            return EnergyAllocation(status="INVALID")
        source, target = key.split(":")
        if source not in SOURCES or target not in TARGETS or source not in items or target not in items:
            return EnergyAllocation(status="INVALID")
        energy = _energy_kwh(value)
        if energy is None:
            return EnergyAllocation(status="INVALID")
        edges.append(EnergyAllocationEdge(source=SOURCES[source], target=TARGETS[target], energy_kwh=energy))
    return EnergyAllocation(status="REPORTED", edges=tuple(edges),
        sources_kwh={SOURCES[key]: _energy_kwh(data.get(key)) for key in items if key in SOURCES},
        targets_kwh={TARGETS[key]: _energy_kwh(data.get(key)) for key in items if key in TARGETS})
