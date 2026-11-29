"""Read-only SEMS+ device alarm page qualified by authorized IAB on 28 October.

The native inverter alarm icon sends timeType=1 and explicit vendor calendar
start/end labels to /web/sems/sems-alarm/api/v2/alarm/page. Status 0/1 is the
occurring/recovered tab; the current public caller omits status for all. The
native 90-day UI window is not a retention claim: this reader permits 31 days.
SEMS+ HK also uses timeType=2 when the recovery-date filter is applied.

Only plural happentimes/recoverytimes are calendar display labels. The singular
13-digit fields and stationTimeSpan do not establish epoch units, zone or source
time. Detail hints and acknowledgement are bounded projections from the page.
"""

import asyncio
import time
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4

from pydantic import ValidationError

from ..domain import VendorError
from ..transport_guard import guarded_read
from ..vendor_alarm_history import (
    MAX_CURVE_POINTS,
    MAX_TITLE,
    MAX_TOTAL,
    PAGE_SIZE,
    VendorAlarmCurve,
    VendorAlarmHistory,
    VendorAlarmHistoryEntry,
    VendorAlarmHistoryQuery,
    safe_title,
)

HISTORY = "/web/sems/sems-alarm/api/v2/alarm/page"
CURVE = "/web/sems/sems-alarm/api/alarm/point/statistics"
MAX_FIELDS = 64
MAX_ID = 160
REFERENCE_TTL = 600
MAX_REFERENCES = 240
# Bound a single explicit count to five existing 15-row requests under the shared rate budget.
MAX_COUNT_PAGES = 5
GUIDANCE = {"E-G3-0-2-0201": "grid_undervoltage", "E-G3-2-0": "residual_current"}
_permit: ContextVar[tuple | None] = ContextVar("goodwe_alarm_history_read", default=None)


@dataclass(frozen=True)
class CurveSelection:
    serial: str
    plant: str
    native_id: str
    occurred_text: str
    expires_at: float


def request_body(serial, query):
    body = {"timeType": 2 if query.date_basis == "recovery" else 1, "sn": serial, "startTime": query.start_day + " 00:00:00",
            "endTime": query.end_day + " 23:59:59", "pageIndex": query.page, "pageSize": PAGE_SIZE}
    if query.status != "all":
        body["status"] = {"occurring": 0, "recovered": 1}[query.status]
    return body


def consume_permit(adapter, path, body, params):
    permit = _permit.get()
    if permit is None or permit[0] is not adapter or permit[1] is not asyncio.current_task():
        raise VendorError("read_endpoint_not_allowed")
    _permit.set(None)  # A malformed attempt also consumes the task's permit.
    _, _, permitted_path, serial, expected, check = permit
    if (path != permitted_path or type(body) is not dict or params is not None or body != expected
            or any(type(body[key]) is not type(value) for key, value in expected.items())):
        raise VendorError("read_endpoint_not_allowed")
    check()
    return serial, check


def bounded_object(value):
    return (type(value) is dict and len(value) <= MAX_FIELDS
            and all(type(key) is str and len(key) <= 128 for key in value))


def title_from_row(row, *, private):
    selected = None
    for key in ("warningname", "warningNameEn"):
        value = row.get(key)
        if value is not None and (type(value) is not str or len(value) > MAX_TITLE):
            raise VendorError("vendor_invalid_alarm_history")
        candidate = safe_title(value) if value is not None else None
        if selected is None and candidate is not None and not any(value in candidate for value in private):
            selected = candidate
    return selected


def parse_history(data, *, serial, plant, query):
    """Project only bounded public display fields; never return a native ID."""
    if (not bounded_object(data) or type(data.get("dataList")) is not list
            or len(data["dataList"]) > PAGE_SIZE
            or type(data.get("size")) is not int or data["size"] != PAGE_SIZE
            or type(data.get("current")) is not int or data["current"] != query.page
            or type(data.get("total")) is not int or not 0 <= data["total"] <= MAX_TOTAL):
        raise VendorError("vendor_invalid_alarm_history")
    entries, seen = [], set()
    try:
        for number, row in enumerate(data["dataList"], 1):
            if not bounded_object(row):
                raise VendorError("vendor_invalid_alarm_history")
            if row.get("devicesn") != serial or row.get("stationId") != plant:
                raise VendorError("vendor_device_identity_invalid")
            native_id = row.get("warningid")
            if (type(native_id) is not str or not 0 < len(native_id) <= MAX_ID
                    or native_id != native_id.strip() or not all(c.isprintable() for c in native_id)
                    or native_id in seen):
                raise VendorError("vendor_invalid_alarm_history")
            seen.add(native_id)
            status, level = row.get("status"), row.get("alarmLevel")
            if ((status is not None and (type(status) is not int or status.bit_length() > 32))
                    or (level is not None and (type(level) is not str or len(level) > 160))):
                raise VendorError("vendor_invalid_alarm_history")
            code = row.get("warningname")
            code = code.removesuffix("_warning") if isinstance(code, str) else ""
            hint = GUIDANCE.get(code) if (
                row.get("cause") == code + "_reason" and row.get("solution") == code + "_solution"
            ) else None
            confirmed = row.get("confirmed")
            entries.append(VendorAlarmHistoryEntry(
                number=number, title=title_from_row(row, private=(serial, plant, native_id)),
                state={0: "occurring", 1: "recovered"}.get(status, "unknown"),
                level="fault" if level == "Total_FaultLevel_Fault" else "unknown",
                occurred_text=row.get("happentimes"), recovered_text=row.get("recoverytimes"),
                acknowledged=confirmed if type(confirmed) is bool else None, guidance=hint,
            ))
        return VendorAlarmHistory(serial=serial, query=query, total=data["total"], entries=entries)
    except (ValidationError, ValueError):
        raise VendorError("vendor_invalid_alarm_history") from None


def valid_alarm_serial(serial):
    return type(serial) is str and 0 < len(serial) <= 200 and serial == serial.strip() and serial.isprintable()


def alarm_context(adapter, serial):
    if not valid_alarm_serial(serial):
        raise VendorError("device_discovery_required")
    route = adapter.device_routes.get(serial)
    if not route or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] != "INVERTER":
        raise VendorError("adapter_feature_not_implemented")
    routes, plants, client = adapter.device_routes, adapter.plant_ids, adapter.client
    lock, integration, credentials = adapter.alarm_history_lock, adapter.integration, adapter.credentials
    context = (adapter.region, adapter.gateway, adapter.login_host, adapter.account_key)

    def check():
        if (not adapter.inventory_ready or adapter.device_routes is not routes or adapter.plant_ids is not plants
                or adapter.device_routes.get(serial) is not route or route[0] not in adapter.plant_ids
                or adapter.integration is not integration or adapter.credentials is not credentials
                or (adapter.region, adapter.gateway, adapter.login_host, adapter.account_key) != context):
            raise VendorError("vendor_device_identity_invalid")
        if adapter.client is not client or client.follow_redirects or adapter.alarm_history_lock is not lock:
            raise VendorError("read_endpoint_not_allowed")

    return route[0], lock, check


async def read_alarm(adapter, path, serial, expected, check):
    token = _permit.set((adapter, asyncio.current_task(), path, serial, expected.copy(), check))
    try:
        data = await adapter.read(path, body=expected)
        check()
        return data
    finally:
        _permit.reset(token)


async def history(adapter, serial, query):
    try:
        query = VendorAlarmHistoryQuery.model_validate(query).model_copy(deep=True)
    except ValidationError:
        raise VendorError("vendor_invalid_alarm_history_query") from None
    if query.date_basis == "recovery" and adapter.region != "hk":
        raise VendorError("adapter_feature_not_implemented")
    plant, lock, check = alarm_context(adapter, serial)

    async def read():
        async with lock:
            check()
            data = await read_alarm(adapter, HISTORY, serial, request_body(serial, query), check)
            result = parse_history(data, serial=serial, plant=plant, query=query)
            if adapter.region == "hk":
                refs = adapter.alarm_curve_references
                now = time.monotonic()
                for row, raw in zip(result.entries, data["dataList"], strict=True):
                    if row.occurred_text:
                        ref = uuid4().hex
                        refs[ref] = CurveSelection(serial, plant, raw["warningid"], row.occurred_text, now + REFERENCE_TTL)
                        row.curve_reference = ref
                for ref in list(refs)[:max(0, len(refs) - MAX_REFERENCES)]:
                    del refs[ref]
            return result

    return await guarded_read(check, read)


async def open_count(adapter, serial, *, start_day, end_day):
    """Count occurring records for one inverter and explicit SEMS+ calendar days."""
    if adapter.region != "hk":
        raise VendorError("adapter_feature_not_implemented")
    try:
        query = VendorAlarmHistoryQuery(start_day=start_day, end_day=end_day, status="occurring")
    except ValidationError:
        raise VendorError("vendor_invalid_alarm_history_query") from None
    plant, lock, check = alarm_context(adapter, serial)

    async def read():
        async with lock:
            check()
            total = None
            seen = set()
            for page in range(1, MAX_COUNT_PAGES + 1):
                selected = query.model_copy(update={"page": page})
                data = await read_alarm(adapter, HISTORY, serial, request_body(serial, selected), check)
                result = parse_history(data, serial=serial, plant=plant, query=selected)
                if result.total > MAX_COUNT_PAGES * PAGE_SIZE or total not in (None, result.total):
                    raise VendorError("vendor_invalid_alarm_history")
                total = result.total
                for entry, raw in zip(result.entries, data["dataList"], strict=True):
                    native_id = raw["warningid"]
                    if (native_id in seen or not entry.occurred_text or entry.recovered_text is not None
                            or not query.start_day <= entry.occurred_text[:10] <= query.end_day):
                        raise VendorError("vendor_invalid_alarm_history")
                    seen.add(native_id)
                if len(seen) == total:
                    return len(seen)
            raise VendorError("vendor_invalid_alarm_history")

    return await guarded_read(check, read)


def parse_curve(data, *, serial, reference, occurred_text):
    if not bounded_object(data) or type(data.get("dataList")) is not list or len(data["dataList"]) > 1:
        raise VendorError("vendor_invalid_alarm_curve")
    points = []
    for series in data["dataList"]:
        if (not bounded_object(series) or series.get("item") != "pAc" or series.get("unit") != "kW"
                or type(series.get("powerData")) is not list or len(series["powerData"]) > MAX_CURVE_POINTS):
            raise VendorError("vendor_invalid_alarm_curve")
        for point in series["powerData"]:
            if not bounded_object(point) or not {"tp", "power"} <= point.keys():
                raise VendorError("vendor_invalid_alarm_curve")
            points.append({"time": point["tp"], "power_kw": point["power"]})
    try:
        return VendorAlarmCurve(serial=serial, reference=reference, occurred_text=occurred_text, points=points)
    except (ValidationError, ValueError):
        raise VendorError("vendor_invalid_alarm_curve") from None


async def curve(adapter, serial, query):
    if adapter.region != "hk":
        raise VendorError("adapter_feature_not_implemented")
    plant, lock, check_context = alarm_context(adapter, serial)
    reference = query.reference
    selection = adapter.alarm_curve_references.get(reference)

    def check():
        check_context()
        if (selection is None or selection.serial != serial or selection.plant != plant
                or adapter.alarm_curve_references.get(reference) is not selection
                or time.monotonic() >= selection.expires_at):
            raise VendorError("vendor_alarm_selection_expired")

    async def read():
        async with lock:
            check()
            event = datetime.fromisoformat(selection.occurred_text)
            try:
                body = {"warningId": selection.native_id,
                        "startTime": (event - timedelta(hours=1)).isoformat(sep=" "),
                        "endTime": (event + timedelta(hours=1)).isoformat(sep=" ")}
            except OverflowError:
                raise VendorError("vendor_invalid_alarm_curve") from None
            data = await read_alarm(adapter, CURVE, serial, body, check)
            return parse_curve(data, serial=serial, reference=reference, occurred_text=selection.occurred_text)

    return await guarded_read(check, read)
