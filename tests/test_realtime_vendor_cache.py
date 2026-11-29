"""Synthetic SEMS+ changing values -> shared cache -> scoped invalidations.

The source clock is preserved, never replaced by receipt/browser time. No
production connections, devices, quota changes or durable history are used.
"""

import time
from datetime import timedelta
from types import SimpleNamespace

from test_goodwe_connection import BODY, transport
from test_goodwe_plus import FLOW, envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow
from solar_fleet.security import principal
from solar_fleet.streams import events_since


def test_changing_vendor_receipts_publish_values_without_archiving_or_promoting_clock(local, monkeypatch):
    client, ctl = local
    ctl.store.put('data_policy','global',{'mode':'VENDOR_ON_DEMAND'})
    state = {'power': 1.25, 'clock': '2026-10-08T06:45:00'}
    budget_clock = {'now': time.monotonic()}
    # Move only the budget's clock through real-shaped minute windows. Keep
    # every configured limit and queue; do not clear/bypass rate protections.
    monkeypatch.setattr('solar_fleet.budgets.time', SimpleNamespace(monotonic=lambda: budget_clock['now']))

    def handler(request):
        if request.url.path == FLOW:
            return envelope({'id':'fixture-plant','pSystem':state['power'],'pConsum':1.2,
                             'pBat':-.5,'pGrid':-1.7,'soc':40,'refreshTime':state['clock']})
        return reply(request)

    transport(monkeypatch,ctl,handler)
    headers = login(local)
    connected = client.post('/api/connections/goodwe',json=BODY,headers=headers)
    assert connected.status_code == 201
    integration = connected.json()['id']
    assert client.post('/api/readings/refresh',json={},headers=headers).json()['state'] == 'UPDATED'
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == integration)
    who = principal(ctl.store,'admin')
    packet = events_since(ctl.store,who,0)
    cursor = packet['cursor']
    for power, clock in [(2.5,state['clock']),(0,'2026-10-08T06:46:00')]:
        budget_clock['now'] += 61
        state.update(power=power,clock=clock)
        past = (utcnow()-timedelta(seconds=61)).isoformat()
        status = ctl.store.get('integration_state',integration)
        ctl.store.put('integration_state',integration,{**status,'last_attempt':past})
        old = ctl.store.get('station_report',site['id'])
        ctl.store.put('station_report',site['id'],{**old,'received_at':past})
        ctl.last_poll = 0
        result = client.post('/api/readings/refresh',json={'site_id':site['id']},headers=headers)
        assert result.status_code == 200 and result.json()['state'] == 'UPDATED', ctl.store.get('integration_state',integration)
        report = client.get(f"/api/sites/{site['id']}/overview-summary").json()['vendor_report']
        assert report['power']['pv_w'] == power*1000
        assert report['source_clock'] == clock
        assert report['control_eligible'] is False
        packet = events_since(ctl.store,who,cursor)
        assert packet['type'] == 'changes'
        assert {'site_id':site['id'],'topic':'telemetry'} in packet['changes']
        assert all('power' not in change for change in packet['changes'])
        cursor = packet['cursor']
    assert ctl.store.db.execute("SELECT COUNT(*) FROM entities WHERE kind IN ('latest','station_report')").fetchone()[0] == 0
    assert ctl.store.db.execute('SELECT COUNT(*) FROM samples').fetchone()[0] == 0
    assert ctl.store.db.execute('SELECT COUNT(*) FROM observation_payloads').fetchone()[0] == 0
    assert not ctl.store.commands()
