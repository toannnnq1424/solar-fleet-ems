"""Local synthetic API execution/authority tests, without vendor calls."""
import asyncio

import pytest
from test_workspaces import local as local
from test_workspaces import login

CASES = [
    ('GET', '/analytics/status', 'solar_fleet.analytics_api.AnalyticsService.status'),
    ('POST', '/analytics/query', 'solar_fleet.analytics_api.AnalyticsService.query'),
    ('POST', '/analytics/assistant', 'solar_fleet.analytics_api.answer'),
    ('GET', '/station-history', 'solar_fleet.analytics_api.StationHistory.read'),
]


@pytest.mark.parametrize('method,path,target', CASES)
@pytest.mark.parametrize('revoke', [False, True])
def test_analytics_uses_worker_and_rechecks_session_after_read(local, monkeypatch, method, path, target, revoke):
    client, ctl = local
    headers = login(local, 'viewer')
    calls = []

    def work(*args, **kwargs):
        # CPU/SQLite work must not run on the feed's asyncio loop.
        with pytest.raises(RuntimeError, match='no running event loop'):
            asyncio.get_running_loop()
        calls.append(True)
        if revoke:
            with ctl.store.lock:
                ctl.store.db.execute('DELETE FROM sessions')
        return {'private_fixture': 'must-not-leak-after-revocation'}

    monkeypatch.setattr(target, work)
    kwargs = {'json': {'intent':'freshness'}} if method == 'POST' else {}
    response = client.request(method, '/api/sites/sim-site' + path, headers=headers, **kwargs)
    assert calls == [True]
    if revoke:
        assert response.status_code == 409
        assert 'private_fixture' not in response.text
        assert response.json()['error'] == 'session_authority_changed'
    else:
        assert response.status_code == 200
    assert ctl.store.commands() == []
