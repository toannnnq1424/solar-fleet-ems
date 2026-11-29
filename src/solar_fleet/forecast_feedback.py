"""Optional current-hour load feedback through the shared observation boundary."""

from copy import deepcopy
from datetime import datetime, timedelta

from .ems_inputs import observation
from .vendor.emhass.forecast_feedback import mix_first_slot


def load_feedback(result, history, latest, device_id, now):
    output = deepcopy(result)
    output['feedback_applied'] = False
    series = output.get('metrics', {}).get('load_w', {})
    points = series.get('points', [])
    if series.get('status') != 'BASELINE_ONLY' or not points:
        return output
    candidates = []
    for raw in (latest or {}).get('samples', []):
        sample = observation(raw, device_id)
        if (sample is not None and sample.metric == 'load_w' and sample.unit == 'W'
                and sample.value >= 0 and not sample.stale
                and 0 <= (now - sample.source_timestamp).total_seconds() <= 300
                and 0 <= (now - sample.received_at).total_seconds() <= 300):
            candidates.append(sample)
    if not candidates or len({(s.binding_id, s.source) for s in candidates}) != 1:
        return output
    bindings = {row.get('binding_id') for row in history
                if row.get('metric') == 'load_w' and row.get('quality') == 'GOOD'}
    sample = max(candidates, key=lambda s: s.source_timestamp)
    if bindings != {sample.binding_id}:
        return output
    if any(s.source_timestamp == sample.source_timestamp and s.value != sample.value for s in candidates):
        return output
    try:
        start = datetime.fromisoformat(points[0]['timestamp'])
        if start.tzinfo is None or not start <= sample.source_timestamp < start + timedelta(hours=1):
            return output
    except (KeyError, TypeError, ValueError):
        return output
    mixed, applied = mix_first_slot([point.get('value_w') for point in points], sample.value, .5)
    if applied:
        points[0]['value_w'] = mixed[0]
        points[0]['method'] = 'LIVE_LOAD_BLEND'
        output['feedback_applied'] = True
    return output
