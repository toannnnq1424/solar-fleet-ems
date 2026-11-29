"""EMHASS numerical reuse, without its HA/web/solver runtime or any hardware."""

from copy import deepcopy
from datetime import timedelta

import pytest

from solar_fleet.domain import Sample, Source, utcnow
from solar_fleet.forecast_feedback import load_feedback
from solar_fleet.vendor.emhass.forecast_feedback import mix_first_slot


@pytest.mark.parametrize('live', [None, True, float('nan'), float('inf'), -1, 10**1000])
def test_invalid_feedback_leaves_forecast_and_input_untouched(live):
    values = [1000, None, 0]
    output, applied = mix_first_slot(values, live, .5)
    assert output == values and not applied and output is not values


def test_explicit_feedback_weight_and_only_first_slot():
    values = [1000, None, 0]
    assert mix_first_slot(values, 2000, .25) == ([1750., None, 0], True)
    assert values == [1000, None, 0]
    assert mix_first_slot(values, 0, .5, ignore_feedback=True) == (values, False)
    for weight in (-1, 2, True, float('nan')):
        assert mix_first_slot(values, 2000, weight) == (values, False)


@pytest.mark.parametrize('change', ['valid', 'stale', 'future', 'receipt', 'unverified', 'foreign',
                                   'binding', 'conflict', 'next_hour', 'cold', 'zero'])
def test_load_nowcast_requires_current_same_binding_source(change):
    now = utcnow().replace(minute=20, second=0, microsecond=0)
    sample = Sample(device_id='sim', binding_id='binding', metric='load_w', value=2000,
        unit='W', source=Source.CLOUD, source_timestamp=now, received_at=now, quality='GOOD', stale=False)
    history = [{'metric': 'load_w', 'quality': 'GOOD', 'binding_id': 'binding'}]
    start = now.replace(minute=0)
    result = {'metrics': {'load_w': {'status': 'BASELINE_ONLY', 'points': [
        {'timestamp': start.isoformat(), 'value_w': 1000, 'method': 'WEEKDAY_HOUR'},
        {'timestamp': (start + timedelta(hours=1)).isoformat(), 'value_w': 1200}]},
        'pv_w': {'points': [{'value_w': 20}]}}}
    if change == 'stale':
        sample.source_timestamp -= timedelta(minutes=6)
    elif change == 'future':
        sample.source_timestamp += timedelta(minutes=1)
    elif change == 'receipt':
        sample.received_at -= timedelta(minutes=6)
    elif change == 'unverified':
        sample.quality = 'UNVERIFIED'
    elif change == 'foreign':
        sample.device_id = 'other'
    elif change == 'binding':
        sample.binding_id = 'other'
    elif change == 'next_hour':
        result['metrics']['load_w']['points'][0]['timestamp'] = (start + timedelta(hours=1)).isoformat()
    elif change == 'cold':
        result['metrics']['load_w']['status'] = 'COLD_START'
    elif change == 'zero':
        sample.value = 0
    latest = {'samples': [sample.model_dump(mode='json')]}
    if change == 'conflict':
        latest['samples'].append({**latest['samples'][0], 'value': 2500})
    before = deepcopy(result)
    output = load_feedback(result, history, latest, 'sim', now)
    assert output['feedback_applied'] == (change in ('valid', 'zero'))
    assert output['metrics']['load_w']['points'][0]['value_w'] == (
        1500 if change == 'valid' else 500 if change == 'zero' else 1000)
    assert result == before
    assert output['metrics']['pv_w'] == result['metrics']['pv_w']
