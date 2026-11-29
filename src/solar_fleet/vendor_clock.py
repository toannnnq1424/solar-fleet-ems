"""Resolve vendor-local monitoring clocks only with explicit vendor timezone metadata."""

import re
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def monitoring_zone(zone: str | None):
    """Explicit vendor timezone only; never fall back to the host timezone."""
    if not isinstance(zone, str) or not zone:
        return None
    offset = re.fullmatch(r"UTC([+-])(\d{2}):(\d{2})", zone)
    if offset:
        hours, minutes = int(offset[2]), int(offset[3])
        if hours > 14 or minutes > 59 or (hours == 14 and minutes):
            return None
        delta = timedelta(hours=hours, minutes=minutes) * (1 if offset[1] == "+" else -1)
        return timezone(delta)
    try:
        return ZoneInfo(zone)
    except (ValueError, ZoneInfoNotFoundError):
        return None


def monitoring_instant(clock: str | None, zone: str | None) -> datetime | None:
    if not isinstance(clock, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?",
        clock,
    ):
        return None
    try:
        explicit = re.search(r'([+-])(\d{2}):(\d{2})$', clock)
        if explicit and (int(explicit[2]) > 14 or int(explicit[3]) > 59
                         or int(explicit[2]) == 14 and int(explicit[3]) != 0):
            return None
        local = datetime.fromisoformat(clock)
        if local.tzinfo is not None:
            if abs(local.utcoffset()) > timedelta(hours=14):
                return None
            return local.astimezone(timezone.utc)
        if not isinstance(zone, str) or not zone:
            return None
        offset = re.fullmatch(r"UTC([+-])(\d{2}):(\d{2})", zone)
        if offset:
            hours, minutes = int(offset[2]), int(offset[3])
            if hours > 14 or minutes > 59 or (hours == 14 and minutes):
                return None
            delta = timedelta(hours=hours, minutes=minutes) * (1 if offset[1] == "+" else -1)
            return local.replace(tzinfo=timezone(delta)).astimezone(timezone.utc)
        tz = ZoneInfo(zone)
        candidates = set()
        for fold in (0, 1):
            aware = local.replace(tzinfo=tz, fold=fold).astimezone(timezone.utc)
            if aware.astimezone(tz).replace(tzinfo=None) == local:
                candidates.add(aware)
        # DST overlap/gap: never choose one possible instant implicitly.
        return candidates.pop() if len(candidates) == 1 else None
    except (ValueError, TypeError, OverflowError, ZoneInfoNotFoundError):
        return None


def monitoring_clock_status(clock, zone, received, now, cadence, receipt_expired):
    """Assess one stored vendor report without renewing its source deadline.

    A source clock ahead of its original receipt stays invalid even when wall
    time catches up. This is monitoring provenance, never command readback.
    """
    instant = monitoring_instant(clock, zone)
    deadline = None
    state = 'UNAVAILABLE'
    if instant is not None:
        try:
            deadline = instant + timedelta(seconds=max(300, cadence * 2 + 120))
            if instant > received + timedelta(seconds=5) or instant > now + timedelta(seconds=5):
                state = 'FUTURE'
            elif receipt_expired:
                state = 'RECEIPT_STALE'
            elif now >= deadline:
                state = 'STALE'
            else:
                state = 'CURRENT'
        except (ValueError, TypeError, OverflowError):
            state, deadline = 'UNAVAILABLE', None
    return {'source_timestamp': instant.isoformat() if instant else None,
            'measurement_valid_until': deadline.isoformat() if deadline else None,
            'source_clock_state': state, 'measurement_fresh': state == 'CURRENT'}
