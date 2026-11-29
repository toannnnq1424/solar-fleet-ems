"""Synchronous device confirmations use isolated simulators, never hardware."""

import json
from datetime import timedelta

import pytest
from test_control import Simulator, settle, setup
from test_workspaces import login

from solar_fleet.control_receipts import SynchronousReceipt, call_digest, remember_receipt
from solar_fleet.dispatch_attempt import declare_before_dispatch
from solar_fleet.domain import CommandStatus, Configuration, SafetyError, VendorCall, utcnow


class DirectSimulator(Simulator):
    def __init__(self):
        super().__init__()
        self.bad = None
        self.stamp = None
        self.order_reads = 0

    async def send(self, call, *, before_send):
        before_send()
        self.sent += 1
        if not self.mismatch:
            self.value = call.body['value']
        self.stamp = self.stamp or utcnow()
        receipt = SynchronousReceipt(request_digest=call_digest(call), confirmed_at=utcnow(), online=True)
        changes = {'digest': {'request_digest': '0' * 64}, 'offline': {'online': False},
                   'old': {'confirmed_at': utcnow() - timedelta(seconds=2)},
                   'future': {'confirmed_at': utcnow() + timedelta(seconds=2)},
                   'kind': {'kind': 'HTTP_SUCCESS'}}
        if self.bad in ('dict', 'bool', 'none'):
            return {'dict': {'code': '00000'}, 'bool': True, 'none': None}[self.bad]
        return receipt.model_copy(update=changes.get(self.bad, {}))

    async def order(self, order_id):
        self.order_reads += 1
        raise AssertionError('Synchronous replies must not create or poll a fake cloud order')


def direct_engine(store, device, operator, capability):
    engine, _ = setup(store, device, operator, capability)
    sim = DirectSimulator()
    engine.adapter = lambda d: sim
    return engine, sim


async def execute(engine, operator, device, capability, value=20):
    plan = await engine.preview(operator, device.id, capability.intent, {'value': value})
    await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-SYNCHRONOUS-KEY')
    await settle(engine)
    return plan


async def test_correlated_protocol_reply_still_requires_independent_readback(store, device, operator, capability):
    engine, sim = direct_engine(store, device, operator, capability)
    plan = await execute(engine, operator, device, capability)
    command = store.command(plan.id)
    assert command['status'] == 'VERIFIED' and json.loads(command['order_ids']) == []
    assert json.loads(command['readback']) == {'maxChargeCurrent': 20}
    assert sim.sent == 1 and sim.order_reads == 0
    row = store.get('command_protocol_receipts', plan.id)
    assert row['plan_digest'] == plan.digest and row['receipts'][0]['index'] == 0
    assert row['receipts'][0]['request_digest'] == call_digest(plan.calls[0])
    assert any(r['body'].get('event') == 'protocol_confirmed' for r in store.audit_rows('control'))
    assert store.verify_audit()
    await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-SYNCHRONOUS-KEY')
    assert sim.sent == 1


@pytest.mark.parametrize('bad', ['digest', 'offline', 'old', 'future', 'kind', 'dict', 'bool', 'none'])
async def test_unverified_envelope_or_wrong_reply_does_not_become_device_confirmation(
        store, device, operator, capability, bad):
    engine, sim = direct_engine(store, device, operator, capability)
    sim.bad = bad
    plan = await execute(engine, operator, device, capability)
    assert store.command(plan.id)['status'] == 'TIMEOUT'
    assert store.get('command_protocol_receipts', plan.id) is None
    assert sim.sent == 1 and sim.order_reads == 0
    with pytest.raises(SafetyError, match='device_has_unresolved_command'):
        await engine.preview(operator, device.id, capability.intent, {'value': 21})


@pytest.mark.parametrize('bad', ['cached', 'mismatch', 'pre_reply_clock'])
async def test_protocol_reply_cannot_replace_fresh_configuration(store, device, operator, capability, bad):
    engine, sim = direct_engine(store, device, operator, capability)
    original = sim.configuration

    async def configuration(target):
        result = await original(target)
        if sim.sent:
            if bad == 'cached':
                result.freshness_verified = False
            elif bad == 'pre_reply_clock':
                result.device_timestamp = sim.stamp
        return result

    sim.configuration = configuration
    sim.mismatch = bad == 'mismatch'
    plan = await execute(engine, operator, device, capability)
    assert store.command(plan.id)['status'] == 'TIMEOUT'
    assert sim.sent == 1 and sim.order_reads == 0
    assert len(store.get('command_protocol_receipts', plan.id)['receipts']) == 1


async def test_mixed_async_and_sync_calls_keep_only_actual_vendor_order_ids(store, device, operator, capability):
    engine, sim = direct_engine(store, device, operator, capability)
    async_send, async_order = Simulator.send, Simulator.order
    direct_send = sim.send
    ordered = []

    async def send(call, *, before_send):
        if not sim.sent:
            return await async_send(sim, call, before_send=before_send)
        return await direct_send(call, before_send=before_send)

    async def order(order_id):
        ordered.append(order_id)
        return await async_order(sim, order_id)

    sim.send, sim.order = send, order
    engine.compiler = lambda d, i, p: ([VendorCall(path='/simulator/a', body=p),
                                       VendorCall(path='/simulator/b', body=p)], {'maxChargeCurrent': p['value']})
    plan = await execute(engine, operator, device, capability)
    assert store.command(plan.id)['status'] == 'VERIFIED'
    assert json.loads(store.command(plan.id)['order_ids']) == ordered == ['SIM-ORDER-1']
    assert store.get('command_protocol_receipts', plan.id)['receipts'][0]['index'] == 1
    assert sim.sent == 2


async def test_later_unsent_step_cannot_erase_an_earlier_protocol_confirmed_write(store, device, operator, capability):
    engine, sim = direct_engine(store, device, operator, capability)
    original = sim.send

    async def send(call, *, before_send):
        if sim.sent:
            declare_before_dispatch()
            raise SafetyError('SIMULATOR_PRE_DISPATCH_FAILURE')
        return await original(call, before_send=before_send)

    sim.send = send
    engine.compiler = lambda d, i, p: ([VendorCall(path='/simulator/a', body=p),
                                       VendorCall(path='/simulator/b', body=p)], {'maxChargeCurrent': p['value']})
    plan = await execute(engine, operator, device, capability)
    assert store.command(plan.id)['status'] == 'TIMEOUT'
    assert store.command(plan.id)['error'] != 'command_not_dispatched'
    assert sim.sent == 1 and len(store.get('command_protocol_receipts', plan.id)['receipts']) == 1


def quarantined(local, device, capability, *, direct=False, value=20, calls=1):
    client, ctl = local
    headers = login(local, 'engineer')
    sim = Simulator()

    async def close():
        pass

    sim.close = close
    ctl.store.put('integration', device.integration_id, {'id': device.integration_id,
        'vendor': 'SIMULATOR', 'enabled': True})
    ctl.adapters[device.integration_id] = sim
    ctl.capability = lambda d, i: capability
    ctl.engine.capability = ctl.capability
    ctl.engine.writes_enabled = True
    ctl.engine.compiler = lambda d, i, p: ([VendorCall(path='/simulator/' + str(n), body=p)
        for n in range(calls)], {'maxChargeCurrent': p['value']})

    async def prepare():
        plan = await ctl.engine.preview(ctl.engine.principal('engineer'), device.id,
                                        capability.intent, {'value': value})
        ctl.store.claim_command(plan, 'SIMULATOR-RECEIPT-RECONCILE')
        if direct:
            remember_receipt(ctl.store, plan, 0, SynchronousReceipt(
                request_digest=call_digest(plan.calls[0]), confirmed_at=utcnow(), online=True))
        ctl.engine.transition(plan, CommandStatus.TIMEOUT, orders=[] if direct else ['SIM-ORDER'])
        return plan

    plan = client.portal.call(prepare)
    sim.value = value
    return client, ctl, sim, plan, headers


@pytest.mark.parametrize('direct', [False, True])
def test_reconcile_requires_observation_after_timeout_not_preview(local, device, capability, direct):
    client, ctl, sim, plan, headers = quarantined(local, device, capability, direct=direct)
    original = sim.configuration

    async def configuration(target):
        result = await original(target)
        result.device_timestamp = plan.created_at
        return result

    sim.configuration = configuration
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == 409 and ctl.store.command(plan.id)['status'] == 'TIMEOUT'
    assert sim.sent == 0 and ctl.store.verify_audit()


@pytest.mark.parametrize('mutation', ['none', 'digest', 'binding', 'index', 'future', 'incomplete'])
def test_reconcile_validates_durable_protocol_receipt_without_fake_order(local, device, capability, mutation):
    client, ctl, sim, plan, headers = quarantined(local, device, capability, direct=True,
                                                calls=2 if mutation == 'incomplete' else 1)
    polled = []

    async def order(order_id):
        polled.append(order_id)
        raise AssertionError('No cloud order exists')

    sim.order = order
    if mutation not in ('none', 'incomplete'):
        row = ctl.store.get('command_protocol_receipts', plan.id)
        if mutation == 'digest':
            row['receipts'][0]['request_digest'] = '0' * 64
        elif mutation == 'binding':
            row['binding_digest'] = '0' * 64
        elif mutation == 'index':
            row['receipts'][0]['index'] = True
        else:
            row['receipts'][0]['confirmed_at'] = (utcnow() + timedelta(seconds=20)).isoformat()
        ctl.store.put('command_protocol_receipts', plan.id, row)
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == (200 if mutation == 'none' else 409), response.text
    assert ctl.store.command(plan.id)['status'] == ('VERIFIED' if mutation == 'none' else 'TIMEOUT')
    assert not polled and sim.sent == 0
    if mutation == 'none':
        detail = client.get('/api/journal/commands/' + plan.id).json()
        assert detail['delivery'] == {'protocol_confirmations': 1, 'steps': 1}
        assert 'request_digest' not in detail['delivery']


@pytest.mark.parametrize('observed', [True, None, float('nan'), '20'])
def test_invalid_configuration_does_not_release_reconciliation(local, device, capability, observed):
    client, ctl, sim, plan, headers = quarantined(local, device, capability, value=1 if observed is True else 20)

    async def configuration(target):
        return Configuration(values={'maxChargeCurrent': observed}, freshness_verified=True, device_timestamp=utcnow())

    sim.configuration = configuration
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == 409 and ctl.store.command(plan.id)['status'] == 'TIMEOUT'
    assert sim.sent == 0


def test_reconciliation_uses_semantic_tolerance_and_persists_only_expected_fields(local, device, capability):
    client, ctl, sim, plan, headers = quarantined(local, device, capability)

    async def configuration(target):
        return Configuration(values={'maxChargeCurrent': 20.5, 'private_extra': 'SECRET_CANARY'},
                             freshness_verified=True, device_timestamp=utcnow())

    sim.configuration = configuration
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == 200 and ctl.store.command(plan.id)['status'] == 'VERIFIED'
    assert json.loads(ctl.store.command(plan.id)['readback']) == {'maxChargeCurrent': 20.5}
    assert 'SECRET_CANARY' not in response.text
    assert 'SECRET_CANARY' not in json.dumps(ctl.store.audit_rows('control'))
    assert sim.sent == 0


@pytest.mark.parametrize('value', ['not-a-clock', '2026-10-24T01:00:00', '2999-01-01T00:00:00Z'])
def test_missing_or_invalid_dispatch_clock_stops_before_vendor_reads(local, device, capability, value):
    client, ctl, sim, plan, headers = quarantined(local, device, capability)
    ctl.store.db.execute('UPDATE commands SET updated_at=? WHERE id=?', (value, plan.id))
    seen = []

    async def order(order_id):
        seen.append(order_id)
        raise AssertionError('Invalid dispatch evidence must stop before I/O')

    sim.order = order
    response = client.post('/api/commands/' + plan.id + '/reconcile', json={}, headers=headers)
    assert response.status_code == 409 and not seen and sim.sent == 0


async def test_empty_compiler_and_invalid_pre_read_never_send(store, device, operator, capability):
    engine, sim = direct_engine(store, device, operator, capability)
    engine.compiler = lambda d, i, p: ([], {'maxChargeCurrent': p['value']})
    with pytest.raises(SafetyError, match='intent_mapping_unknown'):
        await engine.preview(operator, device.id, capability.intent, {'value': 20})
    engine.compiler = lambda d, i, p: ([VendorCall(path='/simulator', body=p)], {'maxChargeCurrent': p['value']})
    sim.value = True
    with pytest.raises(SafetyError, match='device_configuration_values_unverified'):
        await engine.preview(operator, device.id, capability.intent, {'value': 20})
    assert sim.sent == 0


async def test_invalid_type_after_preview_stops_before_dispatch(store, device, operator, capability):
    engine, sim = direct_engine(store, device, operator, capability)
    sim.value = 1
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 20})
    sim.value = True
    await engine.confirm(operator, plan.id, plan.digest, 'SIMULATOR-TYPE-DRIFT')
    await settle(engine)
    assert store.command(plan.id)['status'] == 'FAILED' and sim.sent == 0
