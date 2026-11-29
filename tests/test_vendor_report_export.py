"""Vendor snapshot export is scoped, labelled and independent of metered history."""
import copy
import csv
import io
import zipfile

import pytest
from fastapi import HTTPException
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.vendor_report_snapshot import vendor_snapshot


def report():
    energy = {'start_date': '2026-10-01', 'end_date': '2026-10-23',
              'generation_kwh': 0.0, 'consumption_kwh': 100.0, 'import_kwh': None}
    return {'quality': 'VENDOR_REPORTED', 'control_eligible': False, 'vendor': 'GoodWe',
        'source_clock': '2026-10-23T16:00:00', 'source_timezone': 'UTC+07:00',
        'received_at': '2026-10-23T09:00:10+00:00', 'receipt_expired': False,
        'periods': {'month': energy, 'today': {**energy, 'start_date': '2026-10-23'},
                    'year': {**energy, 'start_date': '2026-01-01'}},
        'daily_energy': [
            {'start_date': day, 'end_date': day, 'generation_kwh': value,
             'consumption_kwh': None if day == '2026-10-22' else 5.0}
            for day, value in [('2026-10-16', 100.0), ('2026-10-17', 1.0),
                               ('2026-10-22', 0.0), ('2026-10-23', 3.0), ('2026-10-24', 999.0)]]}


@pytest.mark.parametrize('period,first', [('day', '2026-10-23'), ('month', '2026-10-01'), ('year', '2026-01-01')])
def test_vendor_snapshot_uses_exact_period_zero_null_and_provenance(period, first):
    source = report()
    before = copy.deepcopy(source)
    data, rows = vendor_snapshot({'id': 'sim-site', 'name': 'Fixture plant'}, source, period)
    assert source == before
    assert data['start'] == first and data['end'] == '2026-10-23'
    assert data['values']['generation_kwh'] == 0 and data['values']['import_kwh'] is None
    assert data['quality'] == 'VENDOR_REPORTED' and data['control_eligible'] is False
    assert data['coverage_complete'] is False and data['calendar_end_inclusive'] is True
    assert data['source_timezone'] == 'UTC+07:00'
    assert 'Not for billing or command verification' in data['executive_summary']
    assert not {'station_id', 'power_curve', 'power', 'station_address'} & data.keys()
    assert len(rows) < 30


def test_seven_days_never_fills_gaps_or_averages_ratios():
    data, _ = vendor_snapshot({'id': 'sim-site', 'name': 'Fixture'}, report(), 'week')
    assert data['start'] == '2026-10-17' and data['end'] == '2026-10-23'
    assert data['values']['generation_kwh'] == 4.0
    assert data['observed_days']['generation_kwh'] == 3
    assert data['observed_days']['consumption_kwh'] == 2
    assert data['values']['import_kwh'] is None and data['observed_days']['import_kwh'] == 0
    assert data['aggregation'] == 'received_daily_buckets' and data['coverage_complete'] is False


def test_vendor_reporting_calendar_day_owns_week_over_measurement_clock():
    source = report() | {'calendar_day': '2026-10-24', 'source_clock': '2026-10-22T18:00:00Z'}
    data, _ = vendor_snapshot({'id': 'sim-site', 'name': 'Fixture'}, source, 'week')
    assert data['end'] == '2026-10-24' and data['start'] == '2026-10-18'
    assert data['observed_days']['generation_kwh'] == 3
    assert data['values']['generation_kwh'] == 1002.0


@pytest.mark.parametrize('change', ['missing', 'quality', 'control', 'period', 'nan', 'negative', 'clock', 'duplicates', 'empty_week'])
def test_bad_or_unavailable_vendor_data_never_falls_back(change):
    source = report()
    period = 'month'
    if change == 'missing':
        source = None
    elif change == 'quality':
        source['quality'] = 'GOOD'
    elif change == 'control':
        source['control_eligible'] = True
    elif change == 'period':
        source['periods'] = {}
    elif change in ('nan', 'negative'):
        source['periods']['month']['generation_kwh'] = float('nan') if change == 'nan' else -1.0
    else:
        period = 'week'
        if change == 'clock':
            source['source_clock'] = 'not a clock'
        elif change == 'duplicates':
            source['daily_energy'] *= 2
        else:
            source['daily_energy'] = []
    with pytest.raises(HTTPException) as error:
        vendor_snapshot({'id': 'sim-site', 'name': 'Fixture'}, source, period)
    assert error.value.status_code == 409


@pytest.mark.parametrize('fmt', ['csv', 'excel', 'html'])
def test_export_pipeline_uses_vendor_source_without_local_archive_or_calls(local, monkeypatch, fmt):
    client, ctl = local
    headers = login(local)
    ctl.store.put('data_policy', 'global', {'mode': 'VENDOR_ON_DEMAND'})
    source = report()
    source['vendor'] = '=SIMULATOR_FORMULA()'
    monkeypatch.setattr(ctl, 'reported_station', lambda site_id: source if site_id == 'sim-site' else None)
    response = client.post('/api/reports/generate', headers=headers, json={
        'site_id': 'sim-site', 'period': 'month', 'data_basis': 'VENDOR_REPORTED', 'format': fmt,
        'title': '<script>SIMULATOR</script>'})
    assert response.status_code == 201, response.text
    record = response.json()
    assert record['data_basis'] == record['snapshot']['quality'] == 'VENDOR_REPORTED'
    assert record['storage'] == 'TEMPORARY' and record['snapshot']['values']['generation_kwh'] == 0.0
    assert 'artifact_base64' not in record
    content = client.get(record['download_url'])
    assert content.status_code == 200
    if fmt == 'csv':
        rows = list(csv.DictReader(io.StringIO(content.content.decode('utf-8-sig'))))
        values = {row['Metric']: row['Value'] for row in rows}
        assert values['PV Generation'] == '0.0' and values['Grid Import'] == ''
        assert values['Vendor'] == "'=SIMULATOR_FORMULA()"
    elif fmt == 'excel':
        with zipfile.ZipFile(io.BytesIO(content.content)) as archive:
            sheet = archive.read('xl/worksheets/sheet1.xml').decode()
        assert '<f>' not in sheet and 'VENDOR_REPORTED' in sheet
    else:
        assert '<script>' not in content.text and '&lt;script&gt;' in content.text
        assert 'Not for billing or command verification' in content.text
    assert ctl.store.db.execute("SELECT count(*) FROM entities WHERE kind='report_archive'").fetchone()[0] == 0
    assert ctl.store.db.execute('SELECT count(*) FROM observation_rows').fetchone()[0] == 0
    assert ctl.store.commands() == []
    # An already-downloaded snapshot is immutable if the live source changes.
    source['periods']['month']['generation_kwh'] = 999.0
    assert client.get(record['download_url']).content == content.content
    ctl.store.db.execute("UPDATE users SET sites=? WHERE id=?", ('["other-site"]', 'admin'))
    assert client.get(record['download_url']).status_code == 403


@pytest.mark.parametrize('extra', [{}, {'start': '2026-10-01T00:00:00+00:00'}, {'include_import_estimate': True}])
def test_vendor_export_requires_exact_single_calendar_scope(local, extra):
    client, ctl = local
    headers = login(local)
    body = {'period': 'month', 'data_basis': 'VENDOR_REPORTED', 'format': 'csv', **extra}
    if extra:
        body['site_id'] = 'sim-site'
    response = client.post('/api/reports/generate', headers=headers, json=body)
    assert response.status_code == 422
    assert ctl.store.list('report_archive') == [] and ctl.store.commands() == []


def test_missing_vendor_snapshot_and_wrong_scope_reject_not_replace_with_measurements(local):
    client, ctl = local
    headers = login(local, 'engineer')
    for site_id, code in [('sim-site', 409), ('other-site', 403)]:
        response = client.post('/api/reports/generate', headers=headers, json={
            'site_id': site_id, 'data_basis': 'VENDOR_REPORTED', 'format': 'csv'})
        assert response.status_code == code
    assert ctl.store.list('report_archive') == []
    # Existing default remains metered and does not pull vendor aggregates.
    normal = client.post('/api/reports/generate', headers=headers, json={'site_id': 'sim-site', 'format': 'csv'})
    assert normal.status_code == 201 and normal.json()['snapshot']['pv_generation_kwh'] is None
    assert normal.json()['data_basis'] == 'VERIFIED_MEASUREMENTS'
