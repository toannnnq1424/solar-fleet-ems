"""SolarOne ownership diagnostics exercised with synthetic configurations."""

from datetime import timedelta

import pytest
from test_control import settle, setup

from solar_fleet import control_ownership
from solar_fleet.control_ownership import ControlOwnership
from solar_fleet.domain import Configuration, SafetyError, utcnow


@pytest.mark.parametrize('case', ['newer', 'same_time', 'older', 'missing', 'nan', 'unverified',
                                   'no_timestamp', 'naive_timestamp', 'stale', 'future',
                                   'binding', 'device', 'same_value', 'tolerance'])
def test_only_fresh_newer_same_binding_difference_is_detected(case):
    owner = ControlOwnership()
    now = utcnow()
    stamp = now - timedelta(seconds=2)
    owner.confirmed('a', 'binding-a', {'limit': 20}, stamp, {'limit': 1})
    config = Configuration(values={'limit': 10}, freshness_verified=True, device_timestamp=now)
    device, binding = 'a', 'binding-a'
    if case == 'same_time':
        config.device_timestamp = stamp
    elif case == 'older':
        config.device_timestamp = stamp - timedelta(milliseconds=100)
    elif case == 'missing':
        config.values = {}
    elif case == 'nan':
        config.values['limit'] = float('nan')
    elif case == 'unverified':
        config.freshness_verified = False
    elif case == 'no_timestamp':
        config.device_timestamp = None
    elif case == 'naive_timestamp':
        config.device_timestamp = now.replace(tzinfo=None)
    elif case == 'stale':
        now += timedelta(seconds=60)
    elif case == 'future':
        config.device_timestamp += timedelta(minutes=2)
    elif case == 'binding':
        binding = 'new-binding'
    elif case == 'device':
        device = 'other'
    elif case in ('same_value', 'tolerance'):
        config.values['limit'] = 20 if case == 'same_value' else 21
    assert owner.observe(device, binding, config, now) == (['limit'] if case == 'newer' else [])
    assert owner.observe(device, binding, config, now) == []
    assert bool(owner._records) is (case != 'newer')


def test_reports_changed_fields_once_in_confirmation_order():
    owner = ControlOwnership()
    written = utcnow()
    owner.confirmed('a', 'binding', {'second': 20, 'first': True, 'third': 30, 'invalid': float('inf')}, written)
    observed = written + timedelta(seconds=1)
    config = Configuration(values={'first': False, 'second': 19, 'Third': 0, 'invalid': 1},
                           freshness_verified=True, device_timestamp=observed)
    assert owner.observe('a', 'binding', config, observed) == ['second', 'first']
    assert list(owner._records) == [('a', 'binding', 'third')]
    config.device_timestamp = observed + timedelta(seconds=1)
    config.values['third'] = 31
    assert owner.observe('a', 'binding', config, config.device_timestamp) == ['third']
    assert not owner._records


def test_matching_observation_advances_generation_only_for_observed_fields():
    owner = ControlOwnership()
    written = utcnow()
    owner.confirmed('a', 'binding', {'enabled': True, 'limit': 20}, written)
    now = written + timedelta(seconds=3)
    config = Configuration(values={'enabled': 1}, freshness_verified=True, device_timestamp=now)
    assert owner.observe('a', 'binding', config, now) == []
    config.values = {'enabled': False, 'limit': 19}
    assert owner.observe('a', 'binding', config, now) == ['limit']
    config.device_timestamp = now - timedelta(seconds=1)
    assert owner.observe('a', 'binding', config, now) == []
    config.device_timestamp = now + timedelta(seconds=1)
    assert owner.observe('a', 'binding', config, config.device_timestamp) == ['enabled']


def test_confirmation_replaces_ownership_and_clear_is_device_scoped():
    owner = ControlOwnership()
    written = utcnow()
    for device_id in ('a', 'b', 'c'):
        owner.confirmed(device_id, 'binding', {'limit': 20}, written)
    owner.clear('a')
    owner.confirmed('b', 'new-binding', {'target': 30}, written)
    assert list(owner._records) == [('c', 'binding', 'limit'), ('b', 'new-binding', 'target')]
    now = written + timedelta(seconds=1)
    config = Configuration(values={'limit': 10, 'target': 40}, freshness_verified=True, device_timestamp=now)
    assert owner.observe('a', 'binding', config, now) == []
    assert owner.observe('b', 'binding', config, now) == []
    assert owner.observe('b', 'new-binding', config, now) == ['target']
    assert owner.observe('c', 'binding', config, now) == ['limit']


def test_tracking_limit_applies_to_fields_in_the_current_batch(monkeypatch):
    monkeypatch.setattr(control_ownership, '_TRACKING_LIMIT', 2)
    owner = ControlOwnership()
    written = utcnow()
    owner.confirmed('a', 'binding', {'limit': 20}, written)
    owner.confirmed('b', 'binding', {'first': 1, 'second': 2, 'third': 3}, written)
    assert list(owner._records) == [('b', 'binding', 'second'), ('b', 'binding', 'third')]


async def test_verified_write_tracks_change_without_rewriting_device(store, device, operator, capability):
    engine, sim = setup(store, device, operator, capability)
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    await engine.confirm(operator, plan.id, plan.digest, 'sim-ownership-001')
    await settle(engine)
    assert store.command(plan.id)['status'] == 'VERIFIED'
    assert list(engine.ownership._records) == [(device.id, plan.binding_digest, 'maxChargeCurrent')]
    sim.value = 10

    def revoked():
        raise SafetyError('operator_revoked')

    with pytest.raises(SafetyError, match='operator_revoked'):
        await engine.preview(operator, device.id, capability.intent, {'value': 21}, revalidate=revoked)
    sim.stale = True
    with pytest.raises(SafetyError, match='device_readback_stale'):
        await engine.preview(operator, device.id, capability.intent, {'value': 21})
    sim.stale = False
    assert len(engine.ownership._records) == 1

    await engine.preview(operator, device.id, capability.intent, {'value': 21})
    await engine.preview(operator, device.id, capability.intent, {'value': 21})
    events = [row['body'] for row in store.audit_rows('control')
              if row['body'].get('event') == 'control_setting_change_detected']
    assert len(events) == 1 and events[0]['fields'] == ['maxChargeCurrent']
    assert events[0]['site_id'] == device.site_id and events[0]['operator'] == operator.id
    assert sim.sent == 1
    assert not engine.ownership._records
    assert store.verify_audit()


@pytest.mark.parametrize('failure', ['pending', 'mismatch', 'network_timeout'])
async def test_unknown_or_failed_command_never_confers_ownership(store, device, operator, capability, failure):
    engine, sim = setup(store, device, operator, capability)
    setattr(sim, failure, True)
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    await engine.confirm(operator, plan.id, plan.digest, 'sim-ownership-unknown')
    await settle(engine)
    assert not engine.ownership._records
    assert store.command(plan.id)['status'] == 'TIMEOUT'
