"""Read-only PV comparison with an explicit station calendar and coverage."""

from datetime import date, timedelta
from math import isfinite

from fastapi import HTTPException

from .vendor_clock import monitoring_zone


def calendar_date(value):
    try:
        day = date.fromisoformat(value)
        return day if day.isoformat() == value else None
    except (TypeError, ValueError):
        return None


def custom_period(start_day, end_day):
    start, end = calendar_date(start_day), calendar_date(end_day)
    if start is None or end is None or not 0 <= (end - start).days < 366:
        raise HTTPException(422, "plant_benchmark_invalid_period")
    return start, end


def generation(row):
    value = row.get("generation_kwh")
    return value if type(value) in (int, float) and isfinite(value) and value >= 0 else None


def benchmark_energy(report, cached_days, local_now, period, custom, *, source_zone=None):
    """Prefer an exact period, else sum distinct days of the same station."""
    report_day = calendar_date(report.get("calendar_day")) or calendar_date((report.get("source_clock") or "")[:10])
    zone = monitoring_zone(source_zone or report.get("source_timezone"))
    today = local_now.astimezone(zone).date() if zone is not None else local_now.date()
    start, end = custom or ({
        "today": today,
        "week": today - timedelta(days=today.weekday()),
        "month": today.replace(day=1),
        "year": today.replace(month=1, day=1),
    }[period], today)
    expected = (end - start).days + 1

    # A receipt from before midnight may still be valid as a receipt but its
    # in-progress day cannot stand in for the subsequent closed calendar day.
    allow_report = report_day is not None and report_day <= today
    native = report.get("periods", {}) if allow_report else {}
    total = None
    source = None
    days = {}
    for key in ("today", "month", "year"):
        row = native.get(key, {})
        if (allow_report and end <= today and (end < report_day or report_day == today)
                and row.get("start_date") == start.isoformat() and row.get("end_date") == end.isoformat()
                and generation(row) is not None):
            total, source = generation(row), "VENDOR_REPORTED"
            break
    if total is None:
        duplicates = set()
        for row in report.get("daily_energy", ()) if allow_report else ():
            day = calendar_date(row.get("start_date"))
            if (day is None or row.get("end_date") != row.get("start_date")
                    or not start <= day <= end or day > report_day or day == report_day < today):
                continue
            if day in days:
                duplicates.add(day)
            days[day] = generation(row)
        for duplicate in duplicates:
            days.pop(duplicate)
        for raw_day, value in cached_days.items():
            day = calendar_date(raw_day)
            if day is not None and start <= day <= end and day <= today:
                days[day] = value
        current = native.get("today", {})
        if (report_day == today and start <= today <= end
                and current.get("start_date") == current.get("end_date") == today.isoformat()
                and generation(current) is not None):
            days[today] = generation(current)
        days = {day: value for day, value in days.items() if value is not None}
        if days:
            total = sum(days.values())
            if isfinite(total):
                source = "DAILY_BUCKETS"
            else:
                total = None
                days.clear()
    observed = expected if source == "VENDOR_REPORTED" else len(days)
    return {
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "period_in_progress": start <= today <= end,
        "requested_days": expected,
        "observed_days": observed,
        "period_yield_kwh": total,
        "yield_source": source,
        "history_request": history_request(today, start, end, days) if observed < expected else None,
    }


def history_request(today, start, end, days):
    """One bounded window to recover missing daily buckets."""
    last = min(end, today)
    oldest = today - timedelta(days=62)
    if last < oldest:
        return None
    first = max(start, oldest, last - timedelta(days=30))
    if first > last:
        return None
    missing = [day for offset in range((last - first).days + 1)
               if (day := first + timedelta(days=offset)) not in days]
    return {"start_day": missing[0].isoformat(), "end_day": missing[-1].isoformat()} if missing else None
