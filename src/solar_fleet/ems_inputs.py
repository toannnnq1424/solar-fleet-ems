"""Vendor-neutral observation gates for advisory EMS calculations.

Current state comes only from Controller.latest's authorized binding snapshot.
Historical receipt times never stand in for measurement times.
"""

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from statistics import mean
from zoneinfo import ZoneInfo

from .domain import Sample, Source
from .telemetry import select_source

SOC_METRICS = {"soc_pct", "battery_soc"}
POWER_METRICS = {"pv_w": "pv_w", "pv_power": "pv_w", "load_w": "load_w", "load_power": "load_w"}


def observation(raw, device_id):
    if not isinstance(raw, dict) or isinstance(raw.get("value"), bool):
        return None
    try:
        sample = Sample.model_validate(raw)
    except (ValueError, TypeError):
        return None
    if (sample.device_id != device_id or sample.quality != "GOOD" or sample.source is Source.SIMULATOR
            or sample.value is None or sample.source_timestamp is None
            or not sample.binding_id
            or (sample.received_at - sample.source_timestamp).total_seconds() < -5):
        return None
    return sample


def current_soc(latest, device_id: str, now: datetime) -> Sample | None:
    """No history fallback: a revoked/latest-invalid source cannot be resurrected."""
    candidates = []
    seen = {}
    for raw in (latest or {}).get("samples", []):
        sample = observation(raw, device_id)
        if (sample is None or sample.metric not in SOC_METRICS or sample.unit != "%"
                or sample.stale or not 0 <= sample.value <= 100
                or not 0 <= (now - sample.source_timestamp).total_seconds() <= 300
                or not 0 <= (now - sample.received_at).total_seconds() <= 300):
            continue
        key = (sample.source, sample.binding_id, sample.source_timestamp)
        if key in seen and seen[key] != sample.value:
            return None
        seen[key] = sample.value
        candidates.append(sample.model_copy(update={"metric": "soc_pct"}))
    return select_source(candidates, 300, now) if candidates else None


def hourly_inputs(rows, soc: Sample, timezone: str, now: datetime):
    """Build a 24-hour profile from paired PV and load hours on one binding.

    Average each actual hour first so a different polling cadence on another
    day cannot give that day extra weight.
    """
    zone = ZoneInfo(timezone)
    metrics = ("pv_w", "load_w")
    first = now - timedelta(days=7)
    seen = {}
    for raw in rows:
        sample = observation(raw, soc.device_id)
        if (sample is None or sample.metric not in POWER_METRICS or sample.unit != "W"
                or sample.value < 0 or sample.binding_id != soc.binding_id
                or sample.source != soc.source
                or not first <= sample.source_timestamp <= now
                or sample.received_at > now):
            continue
        metric = POWER_METRICS[sample.metric]
        key = (metric, sample.source_timestamp)
        if key in seen and seen[key] != sample.value:
            return None
        seen[key] = sample.value
    by_timestamp = defaultdict(lambda: defaultdict(list))
    for (metric, stamp), value in seen.items():
        local_hour = stamp.astimezone(zone).replace(minute=0, second=0, microsecond=0)
        by_timestamp[local_hour.astimezone(UTC)][metric].append(value)
    by_hour = {metric: [[] for _ in range(24)] for metric in metrics}
    for timestamp, readings in by_timestamp.items():
        if not all(metric in readings for metric in metrics):
            continue
        hour = timestamp.astimezone(zone).hour
        for metric in metrics:
            by_hour[metric][hour].append(mean(readings[metric]))
    if any(not values for values in by_hour["pv_w"]):
        return None
    return tuple([mean(values) / 1000 for values in by_hour[metric]] for metric in metrics)
