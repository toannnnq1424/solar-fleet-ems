"""Corrupt/stale saved wave previews reject atomically before any dispatch."""

from copy import deepcopy
from datetime import timedelta

import pytest
from test_rollout_authorization import prepare

from solar_fleet.domain import utcnow
from solar_fleet.runtime import pending_preview_current


@pytest.mark.parametrize('corruption', [
    'missing', 'text', 'empty', 'invalid_expiry', 'naive_expiry', 'expired',
    'missing_id', 'empty_digest', 'not_ready',
])
def test_bad_second_preview_blocks_entire_wave_without_dispatch(local, device, capability, corruption):
    client, ctl = local
    headers, sim, row = prepare(local, device, capability)
    response = client.post(f"/api/rollouts/{row['id']}/preview", headers=headers, json={})
    assert response.status_code == 200, response.text
    row = response.json()
    second = row['targets'][1]
    if corruption == 'missing':
        second.pop('plan')
    elif corruption == 'text':
        second['plan'] = 'SIMULATOR invalid plan'
    elif corruption == 'empty':
        second['plan'] = {}
    elif corruption == 'missing_id':
        second['plan'].pop('id')
    elif corruption == 'empty_digest':
        second['plan']['digest'] = ''
    elif corruption == 'not_ready':
        second['status'] = 'NOT_PREVIEWED'
    else:
        second['plan']['expires_at'] = {
            'invalid_expiry': 'PRIVATE_INVALID_TIME',
            'naive_expiry': (utcnow() + timedelta(minutes=1)).replace(tzinfo=None).isoformat(),
            'expired': (utcnow() - timedelta(seconds=1)).isoformat(),
        }[corruption]
    ctl.store.put('rollout', row['id'], row)
    ctl.engine.writes_enabled = True
    response = client.post(f"/api/rollouts/{row['id']}/confirm", headers=headers,
                           json={'digest': row['digest'], 'stage': 'canary'})
    assert response.status_code == 409, response.text
    assert response.json()['error'] == 'rollout_preview_required_for_all_targets'
    assert 'PRIVATE_INVALID_TIME' not in response.text
    assert sim.sent == 0 and not ctl.store.commands()
    assert ctl.store.get('rollout', row['id']) == row


def test_pending_preview_uses_explicit_timezone_and_original_deadline():
    now = utcnow()
    plan = {'id': 'SIMULATOR', 'digest': 'SIMULATOR', 'expires_at': (now + timedelta(seconds=1)).isoformat()}
    target = {'status': 'READY', 'plan': plan}
    assert pending_preview_current(target, now)
    assert not pending_preview_current(target, now + timedelta(seconds=1))
    assert not pending_preview_current(target, now + timedelta(seconds=2))
    plan['expires_at'] = 99
    assert not pending_preview_current(target, now)


@pytest.mark.parametrize('change_while_waiting', [False, True])
def test_readonly_confirmation_preserves_reviewed_wave_and_never_dispatches(
        local, device, capability, change_while_waiting):
    client, ctl = local
    headers, sim, row = prepare(local, device, capability)
    response = client.post(f"/api/rollouts/{row['id']}/preview", headers=headers, json={})
    assert response.status_code == 200, response.text
    row = response.json()
    snapshot = deepcopy(row)
    before = {table: ctl.store.db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
              for table in ('plans', 'commands', 'audit')}
    runtime = client.app.state.operations_runtime
    real_lock = runtime.lock
    ctl.engine.writes_enabled = change_while_waiting

    class Gate:
        async def __aenter__(self):
            await real_lock.acquire()
            ctl.engine.writes_enabled = False

        async def __aexit__(self, *args):
            real_lock.release()

    if change_while_waiting:
        runtime.lock = Gate()
    try:
        response = client.post(f"/api/rollouts/{row['id']}/confirm", headers=headers,
                               json={'digest': row['digest'], 'stage': 'canary'})
        assert response.status_code == 409, response.text
        assert response.json()['error'] == 'controller_is_read_only'
        assert ctl.store.get('rollout', row['id']) == snapshot
        assert before == {table: ctl.store.db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
                          for table in before}
        assert sim.sent == 0 and not ctl.store.commands()
    finally:
        runtime.lock = real_lock
