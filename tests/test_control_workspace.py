"""UI entry points must use the shared command engine; previews are not writes."""

import pytest
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import Capability


def test_control_state_has_no_invented_readback(local):
    c, ctl = local
    h = login(local)
    state = c.get("/api/control/device-state/sim-device", headers=h).json()
    assert state["parameters"] == {}
    assert state["telemetry"]["v_grid_v"] is None
    assert state["telemetry"]["work_mode"] is None
    assert state["safety"]["can_write"] is False
    assert state["safety"]["accepted_intent_count"] == 0
    assert state["safety"]["readback_contract_count"] == 0
    assert state["safety"]["missing_identity_fields"] == ctl.device("sim-device").identity.missing_control_fields()
    assert ctl.store.commands() == []
    assert state['control_implementation'] == 'unverified'


def test_goodwe_control_gap_is_implementation_not_missing_user_permission(local):
    client, ctl = local
    device = ctl.device('sim-device')
    device.identity.vendor = 'GoodWe'
    ctl.store.put('device', device.id, device.model_dump(mode='json'))
    response = client.get('/api/control/device-state/sim-device', headers=login(local))
    assert response.status_code == 200
    state = response.json()
    assert state['control_implementation'] == 'partial'
    assert state['safety']['can_write'] is False
    assert not ctl.adapters and not ctl.store.commands()
    assert client.get('/api/control/device-state/sim-device', headers=login(local, 'other')).status_code == 403


def test_software_coverage_does_not_grant_write_or_device_acceptance(local):
    from dataclasses import replace

    client, ctl = local
    device = ctl.device('sim-device')
    device.identity.vendor = 'GoodWe'
    ctl.store.put('device', device.id, device.model_dump(mode='json'))
    plugin = ctl.registry.require('GoodWe')
    ctl.registry._plugins['GoodWe'] = replace(plugin, control_implementation='implemented')
    headers = login(local)
    state = client.get('/api/control/device-state/sim-device', headers=headers).json()
    assert state['control_implementation'] == 'implemented'
    assert not state['safety']['hardware_accepted'] and not state['safety']['can_write']
    result = client.post('/api/control/execute', headers=headers,
        json={'device_id': 'sim-device', 'intent': 'SET_WORK_MODE', 'parameters': {'mode': 'test'}})
    assert result.status_code == 409
    assert not ctl.store.commands()


def test_non_exact_capability_is_not_presented_as_hardware_accepted(local, monkeypatch):
    client, ctl = local
    monkeypatch.setattr(ctl, 'capabilities', lambda device: [Capability(
        intent='SET_WORK_MODE', state='VERIFIED', semantic_match='approximate', identity=device.identity,
        transport='SIMULATOR', reason='SIMULATOR approximate mapping')])
    state = client.get('/api/control/device-state/sim-device', headers=login(local)).json()
    assert not state['safety']['hardware_accepted']


@pytest.mark.parametrize("role", ["admin", "operator"])
def test_unknown_intent_cannot_simulate_verified_write(local, role):
    c, ctl = local
    h = login(local, role)
    r = c.post(
        "/api/control/execute",
        headers=h,
        json={"device_id": "sim-device", "intent": "SET_GRID_PROTECTION", "parameters": {"v_nominal": 240}},
    )
    assert r.status_code == 409
    assert "readback_verified" not in r.json()
    assert ctl.store.commands() == []


def test_control_journal_only_contains_recorded_events(local):
    c, ctl = local
    h = login(local)
    assert c.get("/api/control/journal/sim-device", headers=h).json()["journal"] == []
    ctl.store.audit(
        "control", {"device_id": "sim-device", "event": "preview_rejected", "operator": "admin"}, "sim-site"
    )
    row = c.get("/api/control/journal/sim-device", headers=h).json()["journal"][0]
    assert row["action"] == "preview_rejected"
    assert row["time"] == row["details"]["timestamp"]


def test_batch_requires_shared_preview_even_for_known_device(local):
    c, ctl = local
    h = login(local)
    r = c.post(
        "/api/control/batch-dispatch",
        headers=h,
        json={"device_ids": ["sim-device"], "action": "SET_ZERO_EXPORT"},
    )
    assert r.status_code == 409
    assert r.json()["error"] == "use_rollout_preview_and_confirm"
    assert ctl.store.commands() == []


def test_quarantine_policy_and_site_access(local):
    c, _ = local
    h = login(local)
    q = c.get("/api/control/safety-quarantine", headers=h).json()
    assert q["quarantined_count"] == 0
    assert q["safety_policy"]["mode"] == "UNKNOWN_OUTCOME_BLOCKS_RETRY"
    h = login(local, "other")
    assert c.get("/api/control/device-state/sim-device", headers=h).status_code == 403


def test_unknown_device_cannot_be_created_by_control(local):
    c, ctl = local
    h = login(local)
    r = c.post(
        "/api/control/execute",
        headers=h,
        json={"device_id": "missing", "intent": "SET_WORK_MODE", "parameters": {"mode": "Zero-export"}},
    )
    assert r.status_code == 409
    assert ctl.store.get("device", "missing") is None
    assert ctl.store.commands() == []


@pytest.mark.parametrize('case', ['hardware_flag', 'missing_evidence', 'grade', 'expired', 'identity', 'profile', 'readback'])
def test_control_acceptance_badge_requires_current_complete_device_proof(local, capability, monkeypatch, case):
    from datetime import timedelta

    from solar_fleet.domain import utcnow

    client, ctl = local
    candidate = capability.model_copy(deep=True)
    if case == 'hardware_flag':
        candidate.hardware_verified = False
    elif case == 'missing_evidence':
        candidate.evidence_ids = []
    elif case == 'grade':
        candidate.evidence_grade = 'F'
    elif case == 'expired':
        candidate.acceptance_expires_at = utcnow() - timedelta(seconds=1)
    elif case == 'identity':
        candidate.identity.firmware = 'SIMULATOR-other-firmware'
    elif case == 'profile':
        candidate.identity.logger_model = None
    else:
        candidate.readback_fields = []
    monkeypatch.setattr(ctl, 'capabilities', lambda device: [candidate])
    state = client.get('/api/control/device-state/sim-device', headers=login(local)).json()
    assert state['intent_capabilities'][0]['state'] == 'VERIFIED'
    assert state['intent_capabilities'][0]['acceptance_valid'] is False
    assert state['safety']['hardware_accepted'] is False
    assert state['safety']['controller_writes_enabled'] is False
    assert state['safety']['can_write'] is False
    inventory = client.get('/api/fleet/devices-overview', headers=login(local)).json()
    assert inventory['summary']['commissioned_count'] == 0
    assert all(row['commissioned'] is False for row in inventory['devices'])
    assert not ctl.store.commands() and not ctl.adapters


def test_control_acceptance_and_controller_write_mode_are_independent(local, capability, monkeypatch):
    client, ctl = local
    monkeypatch.setattr(ctl, 'capabilities', lambda device: [capability])
    headers = login(local)
    state = client.get('/api/control/device-state/sim-device', headers=headers).json()
    assert state['safety']['hardware_accepted'] is True
    assert state['intent_capabilities'][0]['acceptance_valid'] is True
    assert state['safety']['accepted_intent_count'] == state['safety']['readback_contract_count'] == 1
    assert state['safety']['missing_identity_fields'] == []
    assert state['safety']['controller_writes_enabled'] is False
    ctl.engine.writes_enabled = True  # Owned simulator controller only.
    state = client.get('/api/control/device-state/sim-device', headers=headers).json()
    assert state['safety']['hardware_accepted'] is True
    assert state['safety']['controller_writes_enabled'] is True
    assert state['safety']['can_write'] is False  # Preview/confirmation still mandatory.
    assert not ctl.store.commands() and not ctl.adapters
