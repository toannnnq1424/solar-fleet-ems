"""Shared transaction-observation contracts; synthetic transports, no device I/O."""

import asyncio
import json
import time
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace

import pytest
from test_control import Simulator, settle, setup
from test_synchronous_control_receipts import DirectSimulator, quarantined

from solar_fleet import configuration_acquisition as acquisition
from solar_fleet.configuration_acquisition import (
    AcquisitionPolicy,
    FieldAcquisition,
    configuration_binding_digest,
    digest,
    readback_bound,
    record_configuration_acquisition,
)
from solar_fleet.configuration_read import read_configuration
from solar_fleet.control import fresh
from solar_fleet.domain import Configuration, SafetyError, utcnow


class AcquiredReader:
    def __init__(self):
        self.value = 10
        self.saved = None
        self.reads = 0
        self.bad = None

    def configuration_acquisition_policy(self, device):
        policy = AcquisitionPolicy(device.id, configuration_binding_digest(device),
                                   'SIMULATOR_UNCACHED_READ_V1', (('maxChargeCurrent', 'test:limit:1'),))
        changes = {'device': {'device_id': 'different-device'}, 'binding': {'binding_digest': '0' * 64},
                   'semantics': {'semantics': 'CACHED_VALUE'}, 'fields': {'field_addresses': ()}}
        return replace(policy, **changes.get(self.bad, {}))

    async def configuration(self, device, *, dynamic_read=False):
        self.reads += 1
        if self.bad == 'cached' and self.saved:
            return self.saved
        started = time.monotonic_ns()
        await asyncio.sleep(0)
        config = Configuration(values={'maxChargeCurrent': self.value})
        field = FieldAcquisition('maxChargeCurrent', 'test:limit:1',
                                 digest({'read': 1}), digest({'reply': self.value}),
                                 'SIMULATOR-TRANSACTION', started, time.monotonic_ns())
        if self.bad == 'no_proof':
            return config
        changes = {'address': {'address': 'test:other:1'}, 'digest': {'response_digest': 'HTTP_SUCCESS'},
                   'correlation': {'correlation': ''}, 'pre_read': {'started_ns': 0},
                   'future': {'completed_ns': time.monotonic_ns() + 100000000000}}
        field = replace(field, **changes.get(self.bad, {}))
        fields = [] if self.bad == 'missing' else [field, field] if self.bad == 'duplicate' else [field]
        if self.bad == 'partial':
            config.values['uncovered_safety_context'] = 1
        self.saved = record_configuration_acquisition(config, fields)
        return self.saved


async def observed(reader, device):
    return await read_configuration(lambda: None, reader, device)


async def test_current_guarded_transaction_is_fresh_without_invented_source_clock(device):
    reader = AcquiredReader()
    before = readback_bound()
    config = await observed(reader, device)
    stamp = fresh(config, device=device, after=before)
    assert stamp.kind == 'ACQUIRED_TRANSACTION'
    assert stamp.observed_at >= before.at
    assert config.device_timestamp is None and config.freshness_verified is False
    assert set(config.model_dump()) == {'values', 'device_timestamp', 'received_at', 'freshness_verified'}
    assert '_acquisition' not in config.model_dump_json()
    assert reader.reads == 1


@pytest.mark.parametrize('bad', ['device', 'binding', 'semantics', 'fields'])
async def test_invalid_read_contract_stops_before_transport(device, bad):
    reader = AcquiredReader()
    reader.bad = bad
    with pytest.raises(SafetyError, match='configuration_acquisition_unverified'):
        await observed(reader, device)
    assert reader.reads == 0


@pytest.mark.parametrize('bad', ['address', 'digest', 'correlation', 'pre_read', 'future',
                               'missing', 'duplicate', 'partial', 'no_proof'])
async def test_missing_or_unscoped_transactions_never_become_fresh_settings(device, bad):
    reader = AcquiredReader()
    reader.bad = bad
    with pytest.raises(SafetyError, match='configuration_acquisition_unverified'):
        await observed(reader, device)
    assert reader.reads == 1


@pytest.mark.parametrize('mutation', ['values', 'copy', 'json', 'device', 'binding', 'epoch', 'ttl', 'after'])
async def test_evidence_cannot_be_reused_outside_its_configuration_and_process(device, monkeypatch, mutation):
    config = await observed(AcquiredReader(), device)
    target, bound = device, None
    if mutation == 'values':
        config.values['maxChargeCurrent'] = 22
    elif mutation == 'copy':
        config = config.model_copy(deep=True)
    elif mutation == 'json':
        config = Configuration.model_validate_json(config.model_dump_json())
    elif mutation == 'device':
        target = device.model_copy(update={'id': 'different-device'})
    elif mutation == 'binding':
        target = device.model_copy(update={'vendor_id': 'different-hardware'})
    elif mutation == 'epoch':
        monkeypatch.setattr(acquisition, '_EPOCH', object())
    elif mutation == 'ttl':
        later = time.monotonic_ns() + 61_000_000_000
        monkeypatch.setattr(acquisition.time, 'monotonic_ns', lambda: later)
    else:
        bound = readback_bound()
    with pytest.raises(SafetyError):
        fresh(config, device=target, after=bound)


async def test_plain_receipt_and_source_clock_flags_do_not_downgrade_acquisition_policy(device):
    reader = AcquiredReader()

    async def cached(target, *, dynamic_read=False):
        return Configuration(values={'maxChargeCurrent': 10}, device_timestamp=utcnow(), freshness_verified=True)

    reader.configuration = cached
    with pytest.raises(SafetyError, match='configuration_acquisition_unverified'):
        await observed(reader, device)


async def test_cached_mode_and_cached_return_do_not_reuse_a_valid_previous_read(device):
    reader = AcquiredReader()
    with pytest.raises(SafetyError):
        await read_configuration(lambda: None, reader, device, dynamic_read=False)
    assert reader.reads == 0
    await observed(reader, device)
    reader.bad = 'cached'
    with pytest.raises(SafetyError):
        await observed(reader, device)


async def test_recording_requires_current_guarded_task_and_completed_authority_check(device):
    reader = AcquiredReader()
    with pytest.raises(SafetyError):
        record_configuration_acquisition(Configuration(values={}), [])

    original = reader.configuration

    async def child(target, *, dynamic_read=False):
        return await asyncio.create_task(original(target, dynamic_read=dynamic_read))

    reader.configuration = child
    with pytest.raises(SafetyError):
        await observed(reader, device)
    reader.configuration = original

    def revoke_after_read():
        if reader.saved is not None:
            raise SafetyError('SIMULATOR_REVOKED')

    with pytest.raises(SafetyError, match='SIMULATOR_REVOKED'):
        await read_configuration(revoke_after_read, reader, device)
    with pytest.raises(SafetyError):
        fresh(reader.saved, device=device)


@pytest.mark.parametrize('direct', [False, True])
async def test_engine_verifies_acquired_readback_and_ownership_without_fake_clock_or_order(
        store, device, operator, capability, direct):
    engine, _ = setup(store, device, operator, capability)
    sim = DirectSimulator() if direct else Simulator()
    reader = AcquiredReader()
    sim.configuration_acquisition_policy = reader.configuration_acquisition_policy

    async def configuration(target, *, dynamic_read=False):
        reader.value = sim.value
        return await reader.configuration(target, dynamic_read=dynamic_read)

    sim.configuration = configuration
    engine.adapter = lambda d: sim
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-ACQUISITION')
    await settle(engine)
    command = store.command(plan.id)
    assert command['status'] == 'VERIFIED', command
    assert json.loads(command['order_ids']) == ([] if direct else ['SIM-ORDER-1'])
    assert sim.sent == 1 and reader.reads == 3
    assert list(engine.ownership._records) == [(device.id, plan.binding_digest, 'maxChargeCurrent')]
    sim.value = 9
    await engine.preview(operator, device.id, capability.intent, {'value': 21})
    assert not engine.ownership._records
    assert sim.sent == 1
    assert reader.saved.device_timestamp is None
    proof_events = [row['body'] for row in store.audit_rows('control')
                    if row['body'].get('event') == 'configuration_readback_verified']
    assert len(proof_events) == 1
    assert proof_events[0]['observation']['kind'] == 'ACQUIRED_TRANSACTION'
    assert proof_events[0]['observation']['contract_id'] == 'SIMULATOR_UNCACHED_READ_V1'
    assert 'SIMULATOR-TRANSACTION' not in json.dumps(proof_events)
    assert store.verify_audit()


@pytest.mark.parametrize('direct', [False, True])
def test_reconciliation_can_read_current_transaction_without_replaying_a_write(local, device, capability, direct):
    client, ctl, sim, plan, headers = quarantined(local, device, capability, direct=direct)
    reader = AcquiredReader()
    reader.value = 20
    sim.configuration_acquisition_policy = reader.configuration_acquisition_policy
    sim.configuration = reader.configuration
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == 200, response.text
    assert ctl.store.command(plan.id)['status'] == 'VERIFIED'
    assert sim.sent == 0 and reader.reads == 1
    event = next(row['body'] for row in ctl.store.audit_rows('control')
                 if row['body'].get('event') == 'command_reconciled')
    assert event['observation']['kind'] == 'ACQUIRED_TRANSACTION'
    assert ctl.store.verify_audit()


async def test_unreviewed_adapters_cannot_transport_existing_acquisition(device):
    config = await observed(AcquiredReader(), device)

    async def cached(target):
        return config

    with pytest.raises(SafetyError):
        await read_configuration(lambda: None, SimpleNamespace(configuration=cached), device)


async def test_acquisition_and_device_clock_generations_are_not_compared(device):
    from solar_fleet.control_ownership import ControlOwnership

    reader = AcquiredReader()
    config = await observed(reader, device)
    owner = ControlOwnership()
    binding = configuration_binding_digest(device)
    owner.confirmed(device.id, binding, config.values, fresh(config, device=device))
    clock = Configuration(values={'maxChargeCurrent': 1}, device_timestamp=utcnow(), freshness_verified=True)
    assert owner.observe(device.id, binding, clock, utcnow()) == []
    reader.value = 8
    next_config = await observed(reader, device)
    assert owner.observe(device.id, binding, next_config, utcnow()) == ['maxChargeCurrent']


async def test_read_started_before_last_dispatch_completion_is_not_accepted(device):
    config = await observed(AcquiredReader(), device)
    bound = readback_bound()
    # Even if wall-clock labels overlap, monotonic acquisition ordering must
    # reject a response from before the last completed dispatch.
    bound = replace(bound, at=bound.at - timedelta(seconds=1))
    with pytest.raises(SafetyError, match='device_readback_stale'):
        fresh(config, device=device, after=bound)


def test_public_configuration_input_cannot_supply_private_acquisition():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Configuration.model_validate({'values': {}, '_acquisition': {'kind': 'ACQUIRED_TRANSACTION'}})


async def test_source_clock_control_audit_remains_explicit(store, device, operator, capability):
    engine, _ = setup(store, device, operator, capability)
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-SOURCE-CLOCK')
    await settle(engine)
    assert store.command(plan.id)['status'] == 'VERIFIED'
    event = next(row['body'] for row in store.audit_rows('control')
                 if row['body'].get('event') == 'configuration_readback_verified')
    assert set(event['observation']) == {'kind', 'observed_at'}
    assert event['observation']['kind'] == 'DEVICE_CLOCK'
    assert store.verify_audit()
