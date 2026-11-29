"""Dispatch boundary tests use synthetic transport/configuration, never hardware."""
import asyncio
import time

import httpx
import pytest
from test_control import settle
from test_control import setup as simulator_setup
from test_goodwe_control_transport import call, make
from test_goodwe_plus import envelope
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.control import CommandEngine
from solar_fleet.dispatch_attempt import (
    DispatchAttempt,
    declare_before_dispatch,
    mark_dispatch_started,
    track_dispatch,
)
from solar_fleet.domain import Ack, CommandStatus, Configuration, SafetyError, VendorError, utcnow


def engine_for(store, device, operator, capability, adapter):
    capability.readback_fields = ['endSoc']

    async def configuration(target, *, dynamic_read=True):
        return Configuration(values={'endSoc': 10}, device_timestamp=utcnow(), freshness_verified=True)

    adapter.configuration = configuration
    adapter.access_token = {'uid': 'SIMULATOR_UID', 'token': 'SIMULATOR_TOKEN'}
    adapter.expires_at = time.monotonic() + 3600
    return CommandEngine(store, lambda _: device, lambda _: adapter, lambda d, i: capability,
        lambda _: operator, writes_enabled=True, timeout_seconds=0.5,
        compiler=lambda d, i, p: ([call(p['value'])], {'endSoc': p['value']}))


def test_legacy_unknown_monotonic_markers_and_nested_scope_restore():
    first, second = DispatchAttempt(), DispatchAttempt()
    assert not first.definitely_not_started
    with track_dispatch(first):
        declare_before_dispatch()
        assert first.definitely_not_started
        with track_dispatch(second):
            declare_before_dispatch()
            mark_dispatch_started()
            declare_before_dispatch()
            assert second.may_have_sent and not second.definitely_not_started
        assert first.definitely_not_started
        mark_dispatch_started()
    orphan = DispatchAttempt()
    declare_before_dispatch()
    mark_dispatch_started()
    assert not orphan.declared and not orphan.may_have_sent
    assert first.may_have_sent


async def test_attempts_are_task_local_and_restore_after_cancellation():
    left, right = DispatchAttempt(), DispatchAttempt()
    entered, release = asyncio.Event(), asyncio.Event()

    async def paused():
        with track_dispatch(left):
            declare_before_dispatch()
            entered.set()
            await release.wait()

    task = asyncio.create_task(paused())
    await entered.wait()
    with track_dispatch(right):
        declare_before_dispatch()
        mark_dispatch_started()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert left.definitely_not_started and not right.definitely_not_started
    declare_before_dispatch()
    assert left.definitely_not_started


@pytest.mark.parametrize('failure', ['auth', 'budget', 'timeout', 'binding', 'internal'])
async def test_proven_pre_dispatch_failure_is_not_unknown_quarantine(
        store, device, operator, capability, failure):
    seen = []
    adapter = make(lambda request: seen.append(request.url.path) or envelope(None))
    engine = engine_for(store, device, operator, capability, adapter)

    async def fail(*args):
        if failure == 'binding':
            adapter.device_routes.clear()
            return
        if failure == 'timeout':
            raise TimeoutError()
        if failure == 'internal':
            raise RuntimeError('SIMULATOR_PRIVATE_CANARY')
        raise VendorError('vendor_auth_or_permission_denied')

    if failure == 'auth':
        adapter.authenticate = fail
    else:
        adapter.budgets.acquire = fail
    try:
        plan = await engine.preview(operator, device.id, capability.intent, {'value': 30})
        await engine.confirm(operator, plan.id, plan.digest, 'fixture-pre-dispatch')
        await settle(engine)
        row = store.command(plan.id)
        assert row['status'] == 'FAILED' and row['error'] == 'command_not_dispatched'
        assert not seen and row['order_ids'] == '[]'
        # Same approval is idempotent, never automatically retried.
        await engine.confirm(operator, plan.id, plan.digest, 'fixture-pre-dispatch')
        assert not seen
        # A new preview may be created; there was no ambiguous physical outcome.
        await engine.preview(operator, device.id, capability.intent, {'value': 31})
        assert store.verify_audit()
    finally:
        await engine.close()
        await adapter.close()


@pytest.mark.parametrize('stage', ['auth', 'budget', 'io_lock'])
async def test_cancellation_before_physical_dispatch_is_cancelled_not_timeout(
        store, device, operator, capability, stage):
    seen, entered, release = [], asyncio.Event(), asyncio.Event()
    adapter = make(lambda request: seen.append(request.url.path) or envelope(None))
    engine = engine_for(store, device, operator, capability, adapter)

    async def pause(*args):
        entered.set()
        await release.wait()
        return adapter.access_token

    if stage == 'auth':
        adapter.authenticate = pause
    elif stage == 'budget':
        adapter.budgets.acquire = pause
    else:
        await adapter.io_lock.acquire()
        original = adapter.authenticate

        async def authenticated():
            value = await original()
            entered.set()
            return value

        adapter.authenticate = authenticated
    try:
        plan = await engine.preview(operator, device.id, capability.intent, {'value': 30})
        await engine.confirm(operator, plan.id, plan.digest, 'fixture-cancel-before-dispatch')
        await entered.wait()
        await engine.close()
        row = store.command(plan.id)
        assert row['status'] == 'CANCELLED' and row['error'] == 'command_cancelled_before_dispatch'
        assert not seen
        await engine.preview(operator, device.id, capability.intent, {'value': 31})
    finally:
        if adapter.io_lock.locked():
            adapter.io_lock.release()
        await engine.close()
        await adapter.close()


@pytest.mark.parametrize('failure', ['network', 'http', 'business', 'receipt', 'cancel'])
async def test_after_dispatch_boundary_remains_unknown_and_quarantined(
        store, device, operator, capability, failure):
    seen, entered, release = [], asyncio.Event(), asyncio.Event()

    async def handler(request):
        seen.append(request.url.path)
        entered.set()
        if failure == 'network':
            raise httpx.ReadTimeout('SIMULATOR_PRIVATE_CANARY')
        if failure == 'http':
            return httpx.Response(401)
        if failure == 'business':
            return httpx.Response(200, json={'code': 'FAILED', 'description': 'SIMULATOR_PRIVATE_CANARY'})
        if failure == 'cancel':
            await release.wait()
        return envelope({'orderId': 'UNPROVEN-SIMULATOR-RECEIPT'})

    adapter = make(handler)
    engine = engine_for(store, device, operator, capability, adapter)
    try:
        plan = await engine.preview(operator, device.id, capability.intent, {'value': 30})
        await engine.confirm(operator, plan.id, plan.digest, 'fixture-after-dispatch')
        if failure == 'cancel':
            await entered.wait()
            await engine.close()
        else:
            await settle(engine)
        assert store.command(plan.id)['status'] == 'TIMEOUT'
        assert 'SIMULATOR_PRIVATE_CANARY' not in store.command(plan.id)['error']
        assert len(seen) == 1
        await engine.confirm(operator, plan.id, plan.digest, 'fixture-after-dispatch')
        assert len(seen) == 1
        with pytest.raises(SafetyError, match='unresolved_command'):
            await engine.preview(operator, device.id, capability.intent, {'value': 31})
    finally:
        await engine.close()
        await adapter.close()


@pytest.mark.parametrize('first_receipt', [False, True])
async def test_legacy_and_partial_multi_call_cannot_be_declared_unsent(
        store, device, operator, capability, first_receipt):
    engine, adapter = simulator_setup(store, device, operator, capability)
    attempts = 0
    original_compiler = engine.compiler
    if first_receipt:
        def compiler(*args):
            calls, expected = original_compiler(*args)
            return calls * 2, expected
        engine.compiler = compiler

    async def send(call, *, before_send):
        nonlocal attempts
        before_send()
        attempts += 1
        if first_receipt:
            declare_before_dispatch()
            if attempts == 1:
                mark_dispatch_started()
                return Ack(order_id='SIMULATOR_FIRST', online=True)
        # No marker for legacy; second opt-in call has no transmission.
        raise VendorError('SIMULATOR_FAILED')

    adapter.send = send
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 30})
    await engine.confirm(operator, plan.id, plan.digest, 'fixture-legacy-partial')
    await settle(engine)
    assert store.command(plan.id)['status'] == 'TIMEOUT'
    assert attempts == (2 if first_receipt else 1)
    await engine.close()


async def test_cancelled_presentation_is_not_pending_or_verified(local, device, operator, capability):
    client, ctl = local
    engine, _ = simulator_setup(ctl.store, device, operator, capability)
    plan = await engine.preview(operator, device.id, capability.intent, {'value': 30})
    ctl.store.claim_command(plan, 'fixture-journal-cancelled')
    ctl.store.update_command(plan.id, CommandStatus.CANCELLED, error='command_cancelled_before_dispatch')
    login(local)
    rows = client.get('/api/journal/commands?site_id=sim-site').json()['items']
    assert rows[0]['raw_status'] == 'CANCELLED'
    assert rows[0]['status'] == rows[0]['verification_status'] == 'Đã hủy'
    assert rows[0]['verification_level'] == 'muted'
    summary = client.get('/api/journal/summary?site_id=sim-site').json()
    assert summary['pending_count'] == summary['success_count'] == summary['need_readback_count'] == 0
    assert client.get('/api/journal/commands/' + plan.id).json()['command']['error'] == 'command_cancelled_before_dispatch'
    await engine.close()
