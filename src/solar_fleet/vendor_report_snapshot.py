"""Monitoring-only export from the shared vendor report, never canonical energy.

No vendor calls, local-history fallback, billing, control or inferred allocation.
Calendar labels come from the vendor; missing buckets/metrics stay missing.
"""
from datetime import date, timedelta

from fastapi import HTTPException
from pydantic import ValidationError

from .integration import ReportedEnergy

METRICS = (
    ('generation_kwh', 'PV Generation'), ('consumption_kwh', 'Consumption'),
    ('import_kwh', 'Grid Import'), ('export_kwh', 'Grid Export'),
    ('charge_kwh', 'Battery Charge'), ('discharge_kwh', 'Battery Discharge'),
    ('self_use_kwh', 'Vendor-defined Self Use'),
)
DISCLAIMER = ('Hãng báo cáo / Vendor reported. Chưa xác minh đo đếm hoặc độ phủ đầy đủ / '
              'Not verified metering or complete coverage. Không dùng để tính tiền hoặc xác minh lệnh / '
              'Not for billing or command verification.')


def vendor_snapshot(site, report, period):
    if not report or report.get('quality') != 'VENDOR_REPORTED' or report.get('control_eligible') is not False:
        raise HTTPException(409, 'vendor_report_unavailable')
    observed = None
    try:
        if period == 'week':
            # The existing report toolbar says "7 days", not ISO calendar week.
            calendar_day = report.get('calendar_day')
            raw_day = calendar_day if calendar_day is not None else (report.get('source_clock') or '')[:10]
            last = date.fromisoformat(raw_day)
            if last.isoformat() != raw_day:
                raise ValueError('invalid_vendor_report_day')
            first = last - timedelta(days=6)
            days = [ReportedEnergy.model_validate(row) for row in report.get('daily_energy', [])]
            if len(days) > 31 or len({row.start_date for row in days}) != len(days):
                raise ValueError()
            days = [row for row in days if row.start_date == row.end_date and
                    first.isoformat() <= row.start_date <= last.isoformat()]
            values, observed = {}, {}
            for key, _ in METRICS:
                numbers = [getattr(row, key) for row in days if getattr(row, key) is not None]
                values[key] = sum(numbers) if numbers else None
                observed[key] = len(numbers)
            energy = ReportedEnergy(start_date=first.isoformat(), end_date=last.isoformat(), **values)
        else:
            key = {'day': 'today', 'today': 'today', 'month': 'month', 'year': 'year'}.get(period)
            if key is None:
                raise HTTPException(422, 'invalid_period')
            energy = ReportedEnergy.model_validate(report.get('periods', {}).get(key))
    except (ValidationError, TypeError, ValueError, OverflowError):
        raise HTTPException(409, 'vendor_report_period_unavailable') from None
    values = {key: getattr(energy, key) for key, _ in METRICS}
    if not any(value is not None for value in values.values()):
        raise HTTPException(409, 'vendor_report_period_unavailable')
    data = {
        'data_basis': 'VENDOR_REPORTED', 'quality': 'VENDOR_REPORTED', 'control_eligible': False,
        'period': period, 'start': energy.start_date, 'end': energy.end_date,
        'calendar_end_inclusive': True, 'source_timezone': report.get('source_timezone'),
        'source_clock': report.get('source_clock'), 'received_at': report.get('received_at'),
        'receipt_expired': report.get('receipt_expired') is True,
        'coverage_complete': False, 'observed_days': observed,
        'aggregation': 'received_daily_buckets' if observed is not None else 'vendor_period_total',
        'scope': {'site_ids': [site['id']], 'site_id': site['id'], 'site_name': site['name'], 'sites_count': 1},
        'values': values, 'executive_summary': DISCLAIMER,
    }
    rows = [{'Metric': label, 'Value': values[key], 'Unit': 'kWh'} for key, label in METRICS]
    rows.extend({'Metric': label, 'Value': value, 'Unit': ''} for label, value in (
        ('Data basis', 'VENDOR_REPORTED'), ('Limitations', DISCLAIMER),
        ('Plant', site['name']), ('Vendor', report.get('vendor')),
        ('Calendar start (inclusive)', energy.start_date), ('Calendar end (inclusive)', energy.end_date),
        ('Vendor timezone', report.get('source_timezone')), ('Vendor clock', report.get('source_clock')),
        ('Received at (not measurement time)', report.get('received_at')),
        ('Receipt expired', data['receipt_expired']), ('Aggregation', data['aggregation']),
        ('Coverage verified', False),
    ))
    if observed is not None:
        rows.append({'Metric': 'Requested calendar days', 'Value': 7, 'Unit': 'days'})
        rows.extend({'Metric': label + ' observed days', 'Value': observed[key], 'Unit': 'days'}
                    for key, label in METRICS)
    return data, rows
