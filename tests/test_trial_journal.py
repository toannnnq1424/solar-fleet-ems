"""Scoped evidence downloads use SIMULATOR trials, never vendor or hardware."""

import json

import pytest
from test_control import settle
from test_control_trials import FORWARD, RESTORE, execute, issue, trial_engine
from test_workspaces import login

from solar_fleet.control import fingerprint
from solar_fleet.domain import Principal, Role


async def trial(local, device, capability, *, restore=True):
    client, ctl = local
    operator = Principal(id='operator', role=Role.INSTALLER, site_ids=[device.site_id])
    case = trial_engine(ctl.store, device, operator, capability)
    grant = await issue(case)
    forward = await execute(case, grant)
    restored = await execute(case, grant, RESTORE) if restore else None
    return case, grant, forward, restored


async def test_scoped_journal_exposes_proof_stages_and_explicit_safe_download(local, device, capability):
    case, grant, forward, restored = await trial(local, device, capability)
    client, ctl = local
    headers = login(local, 'viewer')
    before = ctl.store.db.total_changes
    detail = client.get('/api/journal/commands/' + forward.id, headers=headers)
    assert detail.status_code == 200
    proof = detail.json()['trial']
    assert proof['phase'] == 'forward' and proof['status'] == 'RESTORATION_RECORDED'
    assert proof['phases']['forward'] == {'protocol_receipt': True, 'independent_readback': True}
    assert proof['restoration_proven'] and not proof['audit_chain_verified']
    restored_detail = client.get('/api/journal/commands/' + restored.id, headers=headers)
    assert restored_detail.json()['trial']['phase'] == 'restore'
    response = client.get('/api/journal/commands/' + forward.id + '/trial-evidence', headers=headers)
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'no-store'
    assert 'attachment;' in response.headers['content-disposition']
    assert response.json()['audit_chain_verified'] is True
    assert response.json()['restoration_proven'] is True
    assert all(value not in json.dumps(response.json()) for value in (
        grant.id, forward.id, case.device.vendor_id, case.user.id, 'maxChargeCurrent', 'request_digest',
        'forward_calls', 'definition_digest', 'hardware_verified', 'acceptance_id'))
    assert ctl.store.db.total_changes == before and case.sim.sent == 2


async def test_unknown_outcome_stays_unknown_in_journal_and_download(local, device, capability):
    client, ctl = local
    operator = Principal(id='operator', role=Role.INSTALLER, site_ids=[device.site_id])
    case = trial_engine(ctl.store, device, operator, capability)
    grant = await issue(case)
    case.sim.bad = 'mismatch'
    forward = await execute(case, grant)
    headers = login(local, 'viewer')
    detail = client.get('/api/journal/commands/' + forward.id, headers=headers).json()
    assert detail['command']['status'] == 'TIMEOUT'
    assert detail['trial']['status'] == 'UNKNOWN' and not detail['trial']['restoration_proven']
    exported = client.get('/api/journal/commands/' + forward.id + '/trial-evidence', headers=headers)
    assert exported.status_code == 200 and exported.json()['status'] == 'UNKNOWN'
    assert case.sim.sent == 1 and not ctl.store.get('control_trial', grant.id)['closed']


@pytest.mark.parametrize('path_suffix', ['', '/trial-evidence'])
async def test_trial_detail_and_export_enforce_auth_and_site_before_evidence(local, device, capability, path_suffix):
    client, ctl = local
    _, _, forward, _ = await trial(local, device, capability)
    path = '/api/journal/commands/' + forward.id + path_suffix
    assert client.get(path).status_code == 401
    assert client.get(path, headers=login(local, 'other')).status_code == 403
    assert client.get('/api/journal/commands/SIMULATOR-MISSING' + path_suffix,
        headers=login(local, 'viewer')).status_code == 404
    assert ctl.store.command(forward.id)['status'] == 'VERIFIED'


async def test_missing_or_corrupted_trial_does_not_break_command_journal(local, device, capability):
    client, ctl = local
    _, grant, forward, _ = await trial(local, device, capability)
    ctl.store.db.execute("DELETE FROM entities WHERE kind='control_trial' AND id=?", (grant.id,))
    headers = login(local, 'viewer')
    response = client.get('/api/journal/commands/' + forward.id, headers=headers)
    assert response.status_code == 200
    assert 'trial' not in response.json()
    exported = client.get('/api/journal/commands/' + forward.id + '/trial-evidence', headers=headers)
    assert exported.status_code == 404
    assert 'trial_evidence_unavailable' not in exported.text or 'SIMULATOR' not in exported.text


@pytest.mark.parametrize('recompute_digest', [False, True])
async def test_command_cannot_borrow_a_different_completed_trials_evidence(
        local, device, capability, recompute_digest):
    client, ctl = local
    case, first_grant, _, _ = await trial(local, device, capability)
    second_grant = await issue(case)
    case.sim.bad = 'mismatch'
    wrong = await case.engine.preview_trial(case.user, second_grant.id, purpose=FORWARD)
    await case.engine.confirm_trial(case.user, wrong.id, wrong.digest, 'SIMULATOR-SECOND-TRIAL-KEY', trial_id=second_grant.id)
    await settle(case.engine)
    assert ctl.store.command(wrong.id)['status'] == 'TIMEOUT'
    plan = ctl.store.plan(wrong.id)
    plan.trial_id = first_grant.id
    if recompute_digest:
        plan.digest = fingerprint(plan)
    ctl.store.db.execute('UPDATE plans SET body=? WHERE id=?', (plan.model_dump_json(), wrong.id))
    headers = login(local, 'viewer')
    detail = client.get('/api/journal/commands/' + wrong.id, headers=headers)
    assert detail.status_code == 200 and 'trial' not in detail.json()
    response = client.get('/api/journal/commands/' + wrong.id + '/trial-evidence', headers=headers)
    assert response.status_code == 404 and 'RESTORATION_RECORDED' not in response.text
    assert case.sim.sent == 3


def test_control_audit_lookup_uses_category_index_even_with_unrelated_history(store):
    for _ in range(50):
        store.audit('control', {'event': 'SIMULATOR_COMMAND'}, 'sim-site')
    for _ in range(1000):
        store.audit('SIMULATOR_UNRELATED', {'event': 'SIMULATOR_OTHER'}, 'other-site')
    query_plan = [tuple(row) for row in store.db.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM audit WHERE category=? ORDER BY seq DESC LIMIT 500", ('control',))]
    assert any('audit_category_seq' in str(row) for row in query_plan)
    steps = []
    store.db.set_progress_handler(lambda: steps.append(1) or 0, 100)
    try:
        rows = store.audit_rows('control')
    finally:
        store.db.set_progress_handler(None, 0)
    assert len(rows) == 50 and len(steps) < 50
