"""Presentation fallbacks do not mutate profiles or confer control authority."""

from datetime import timedelta

from test_goodwe_connection import BODY, transport
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow
from solar_fleet.operational_views import OperationalViews


def test_shared_map_and_portfolio_use_scoped_vendor_metadata(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    transport(monkeypatch, ctl)
    account = client.post('/api/connections/goodwe', json=BODY, headers=headers).json()['id']
    client.post('/api/sync', json={}, headers=headers)
    site = next(s for s in ctl.store.list('site') if s.get('integration_id') == account)
    row = ctl.store.get('station_report', site['id'])
    now = utcnow()
    report = {**row['report'], 'source_clock': now.isoformat(), 'source_timezone': 'UTC',
              'station_address': 'Synthetic vendor location', 'latitude': 10.1, 'longitude': 106.2,
              'power': {'pv_w': 12300.0}, 'operating_status': None, 'periods': {'today': {
                  'start_date': now.date().isoformat(), 'end_date': now.date().isoformat(),
                  'generation_kwh': 45.0}}}
    ctl.store.put('station_report', site['id'], {**row, 'received_at': now.isoformat(), 'report': report})
    views = OperationalViews(ctl)
    assert views.site(site['id']).get('latitude') is None
    assert views.display_site(site['id'])['latitude'] == 10.1
    assert not ctl.store.get('site_profile', site['id'])
    fleet = client.get('/api/fleet').json()
    projected = next(s for s in fleet['sites'] if s['id'] == site['id'])
    assert projected.get('latitude') is None
    assert projected['display_metadata']['address'] == 'Synthetic vendor location'
    mapped = next(s for s in client.get('/api/fleet/map-data').json()['plants'] if s['id'] == site['id'])
    assert mapped['latitude'] == 10.1 and mapped['longitude'] == 106.2
    assert mapped['power_source'] == 'VENDOR_REPORTED' and mapped['current_power_kw'] == 12.3
    assert mapped['today_yield_kwh'] == 45.0
    assert mapped['measurement_status'] == 'VENDOR_REPORTED'
    assert mapped['operating_status'] is None
    # The fast station sample has its own clock and does not change daily energy.
    next_clock = (now + timedelta(seconds=1)).isoformat()
    ctl.store.put('station_power', site['id'], {**row, 'received_at': now.isoformat(),
                  'report': {**report, 'source_clock': next_clock, 'power': {'pv_w': 0}}})
    mapped = next(s for s in client.get('/api/fleet/map-data').json()['plants'] if s['id'] == site['id'])
    assert mapped['power_source'] == 'VENDOR_REPORTED' and mapped['current_power_kw'] == 0
    assert mapped['vendor_power_reading']['source_timestamp'] == next_clock
    assert mapped['today_yield_kwh'] == 45.0
    benchmark = client.get('/api/fleet/plants-benchmarking').json()['plants']
    item = next(s for s in benchmark if s['id'] == site['id'])
    assert item['today_yield_kwh'] == 45.0 and item['yield_source'] == 'VENDOR_REPORTED'
    assert item['performance_ratio_pct'] is None and item['specific_yield_kwh_per_kwp'] is None
    regions = client.get('/api/fleet/regions-summary').json()['regions']
    assert site['id'] in [s['id'] for s in regions['south']['sites']]
    # Operator location wins atomically, even when only one coordinate exists.
    ctl.store.put('site_profile', site['id'], {'latitude': 20.0, 'address': 'Operator address'})
    display = views.display_site(site['id'])
    assert display['latitude'] == 20.0 and display['longitude'] is None
    assert display['address'] == 'Operator address'
    # Expiration removes current power/day totals, not last-known static metadata.
    old = (now - timedelta(hours=1)).isoformat()
    ctl.store.put('station_power', site['id'], {**row, 'received_at': old,
                  'report': {**report, 'source_clock': old, 'power': {'pv_w': 0}}})
    ctl.store.put('station_report', site['id'], {**row, 'received_at': old,
                   'report': {**report, 'source_clock': old}})
    mapped = next(s for s in client.get('/api/fleet/map-data').json()['plants'] if s['id'] == site['id'])
    assert mapped['current_power_kw'] is None and mapped['today_yield_kwh'] is None
    # Revoking the account removes all its fallback data.
    config = ctl.store.get('integration', account)
    ctl.store.put('integration', account, {**config, 'enabled': False})
    assert not views.display_site(site['id'])['metadata_sources']
    assert ctl.store.commands() == []


def test_vendor_today_rejects_other_day_and_expired_receipt():
    today = {'generation_kwh': 0, 'start_date': '2026-10-11', 'end_date': '2026-10-11'}
    report = {'measurement_fresh': True, 'source_clock': '2026-10-11T12:00:00', 'periods': {'today': today}}
    assert OperationalViews.vendor_today(report) == 0
    assert OperationalViews.vendor_today({**report, 'receipt_expired': True}) is None
    assert OperationalViews.vendor_today({**report, 'source_clock': '2026-10-12T12:00:00'}) is None
    calendar_report = {**report, 'calendar_day': '2026-10-11', 'receipt_expired': False,
                       'measurement_fresh': False, 'source_clock': '2026-10-10T23:55:00'}
    assert OperationalViews.vendor_today(calendar_report) == 0
    assert OperationalViews.vendor_today({**calendar_report, 'receipt_expired': True}) is None
    assert OperationalViews.vendor_today({**calendar_report, 'calendar_day': '2026-10-12'}) is None
