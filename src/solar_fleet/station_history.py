"""Read-only reconstruction of archived station minutes, never hardware telemetry."""
import json
import re
import threading
from datetime import UTC, date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import ValidationError

from .domain import SafetyError, utcnow
from .integration import ReportedPowerPoint
from .observation_history import unpack_payload
from .semantic_analytics import AnalyticsService, analytical_reader

MAX_RECEIPTS = 512
MAX_BYTES = 16 * 1024 * 1024
MAX_POINTS = 50000


def station_zone(value):
    if not isinstance(value, str) or not value or len(value) > 100:
        return None
    fixed = re.fullmatch(r'UTC([+-])(\d{2}):(\d{2})', value)
    try:
        if fixed:
            hours, minutes = int(fixed[2]), int(fixed[3])
            if hours > 14 or minutes > 59 or (hours == 14 and minutes):
                return None
            return timezone(timedelta(minutes=(60 * hours + minutes) * (1 if fixed[1] == '+' else -1)))
        return ZoneInfo(value)
    except (ValueError, OSError, ZoneInfoNotFoundError):
        return None


class StationHistory:
    def __init__(self, store):
        self.store = store
        self.slots = threading.BoundedSemaphore(2)

    def read(self, site_id, who, day=None):
        if day is not None:
            try:
                if date.fromisoformat(day).isoformat() != day:
                    raise ValueError()
            except (TypeError, ValueError):
                raise SafetyError('invalid_history_day') from None
        if not self.slots.acquire(blocking=False):
            raise SafetyError('analytics_query_budget_or_busy')
        try:
            if not self.store.history_enabled:
                with self.store.lock:
                    if not who.can_access(site_id) or not self.store.get('site', site_id):
                        raise SafetyError('site_access_denied')
                    current = self.store.get('station_report', site_id) or {}
                    return {'day': day, 'available_dates': [], 'power_curve': [],
                            'source_timezone': current.get('report', {}).get('source_timezone'),
                            'source_clock': day, 'quality': 'VENDOR_REPORTED', 'control_eligible': False,
                            'coverage_complete': False, 'truncated': False, 'receipts_scanned': 0,
                            'state': 'EMPTY', 'source': 'VENDOR_ON_DEMAND', 'archive_state': 'DISABLED'}
            with analytical_reader(self.store, payloads=True) as db:
                AnalyticsService.scope(db, site_id, who)
                row = db.execute("SELECT body FROM entities WHERE kind='station_report' AND id=?", (site_id,)).fetchone()
                current = json.loads(row[0]) if row else {}
                report = current.get('report', {})
                zone_name = report.get('source_timezone')
                zone = station_zone(zone_name)
                result = {'day': day, 'available_dates': [], 'power_curve': [],
                          'source_timezone': zone_name, 'source_clock': day,
                          'quality': 'VENDOR_REPORTED', 'control_eligible': False,
                          'coverage_complete': False, 'truncated': False, 'receipts_scanned': 0,
                          'state': 'EMPTY', 'source': 'LOCAL_ARCHIVE'}
                if zone is None or not current.get('integration_id') or not report.get('station_id'):
                    result['state'] = 'SOURCE_UNAVAILABLE'
                    return result
                rows = db.execute('''SELECT r.received_at,r.payload_hash,p.body FROM observation_receipts r
                    JOIN observation_payloads p ON p.site_id=r.site_id AND p.hash=r.payload_hash
                    WHERE r.site_id=? AND r.kind='station_power_curve' AND r.integration_id=?
                    ORDER BY r.received_at DESC,r.id DESC LIMIT ?''',
                    (site_id, current['integration_id'], MAX_RECEIPTS + 1))
                points, dates, used, examined = {}, set(), 0, 0
                now = utcnow()
                for receipt in rows:
                    if result['receipts_scanned'] >= MAX_RECEIPTS:
                        result['truncated'] = True
                        break
                    raw = unpack_payload(receipt['body'], receipt['payload_hash'])
                    used += len(raw.encode())
                    if used > MAX_BYTES:
                        result['truncated'] = True
                        break
                    result['receipts_scanned'] += 1
                    payload = json.loads(raw).get('native')
                    if not isinstance(payload, dict) or not isinstance(payload.get('points'), list):
                        raise SafetyError('archive_station_curve_invalid')
                    if payload.get('station_id') != report['station_id'] or payload.get('source_timezone') != zone_name:
                        continue
                    for item in payload.get('points', []):
                        examined += 1
                        if examined > MAX_POINTS:
                            result['truncated'] = True
                            break
                        try:
                            point = ReportedPowerPoint.model_validate(item)
                            stamp = datetime.fromisoformat(point.timestamp).astimezone(UTC)
                            local_day = stamp.astimezone(zone).date().isoformat()
                        except (ValidationError, ValueError, OverflowError):
                            raise SafetyError('archive_station_curve_invalid') from None
                        if stamp > now + timedelta(seconds=5):
                            continue
                        dates.add(local_day)
                        # Newest received correction wins, including explicit nulls.
                        points.setdefault(stamp.isoformat(), point.model_dump())
                    if examined > MAX_POINTS:
                        break
                result['available_dates'] = sorted(dates, reverse=True)
                result['day'] = day or (max(dates) if dates else None)
                result['source_clock'] = result['day']
                selected = [point for stamp, point in sorted(points.items())
                            if datetime.fromisoformat(stamp).astimezone(zone).date().isoformat() == result['day']]
                if len(selected) > 1500:
                    result['truncated'] = True
                result['power_curve'] = selected[:1500]
                result['state'] = 'REPORTED' if selected else 'EMPTY'
                return result
        finally:
            self.slots.release()
