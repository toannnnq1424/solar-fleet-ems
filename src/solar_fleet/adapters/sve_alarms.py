"""SVE log transitions, kept separate from a current alarm occurrence state."""

from datetime import datetime

from ..domain import VendorError
from ..vendor_alarm_history import (
    PAGE_SIZE,
    VendorAlarmHistory,
    VendorAlarmHistoryEntry,
    VendorCurrentAlarm,
    VendorCurrentAlarms,
    calendar_text,
)

MAX_LOG_ROWS = 3000
_CURRENT_CATEGORIES = {"": "inverter", "BMS": "battery", "BMS2": "battery"}


def parse_history(payload, serial, query):
    total, rows = payload.get("total_error_num"), payload.get("infoerror")
    if (type(total) not in (str, int) or not str(total).isascii() or not str(total).isdigit()
            or len(str(total)) > len(str(MAX_LOG_ROWS)) or not isinstance(rows, list) or len(rows) > MAX_LOG_ROWS or int(total) != len(rows)):
        raise VendorError("vendor_invalid_alarm_history")
    parsed = []
    for row in rows:
        if not isinstance(row, dict) or row.get("GoodsID") != serial:
            raise VendorError("vendor_device_identity_invalid")
        clock, code, status = row.get("Time"), row.get("ErrorCode"), row.get("status")
        try:
            if (not isinstance(clock, str) or datetime.strptime(clock, "%Y-%m-%d %H:%M:%S").strftime(
                    "%Y-%m-%d %H:%M:%S") != clock or not query.start_day <= clock[:10] <= query.end_day
                    or type(code) not in (str, int) or not str(code).isascii()
                    or not str(code).isdigit() or len(str(code)) > 5):
                raise ValueError
        except (ValueError, TypeError):
            raise VendorError("vendor_invalid_alarm_history") from None
        # Native UI maps status 0 to Active and 1 to Inactive. These are log
        # transitions; an old Active row is not proof an alarm remains open.
        transition = {"0": "activated", "1": "deactivated"}.get(str(status))
        parsed.append((clock, str(code), transition))
    parsed.sort(key=lambda item: item[0], reverse=True)
    selected = parsed[(query.page - 1) * PAGE_SIZE:query.page * PAGE_SIZE]
    entries = [VendorAlarmHistoryEntry(number=i, title="SVE · " + code, occurred_text=clock,
                                       transition=transition) for i, (clock, code, transition) in enumerate(selected, 1)]
    return VendorAlarmHistory(serial=serial, query=query, total=len(parsed), entries=entries)


async def history(adapter, serial, query):
    if query.status != "all" or query.date_basis != "occurrence":
        # This endpoint cannot establish a current/recovered alarm occurrence.
        raise VendorError("adapter_feature_not_implemented")
    route = adapter.route(serial)
    response = await adapter.device_read(serial, "logsearch", {
        "MemberID": adapter.member_id, "selectType": 2, "SDate": query.start_day, "EDate": query.end_day,
    })
    adapter.check_route(serial, route)
    return parse_history(response, serial, query)

async def current_alarms(adapter, serial):
    response = await adapter.device_read(serial, "getPvierrorRealtime")
    rows = response.get("data")
    # In the current-alarm endpoint a successful empty response can explicitly
    # carry null. An omitted envelope is still invalid.
    if "data" in response and rows is None:
        rows = []
    if not isinstance(rows, list) or len(rows) > 200:
        raise VendorError("vendor_invalid_alarm_history")
    entries = []
    for row in rows:
        if not isinstance(row, dict) or row.get("GoodsID") != serial:
            raise VendorError("vendor_device_identity_invalid")
        code = row.get("ErrorCode")
        if type(code) not in (str, int) or not str(code).isascii() or not str(code).isdigit() or len(str(code)) > 5:
            raise VendorError("vendor_invalid_alarm_history")
        alarm_type = row.get("Type")
        # DeviceInfo filters this current feed for the two battery interfaces.
        category = _CURRENT_CATEGORIES.get(alarm_type, "unknown") if isinstance(alarm_type, str) else "unknown"
        try:
            clock = calendar_text(row.get("Time") or None)
        except (TypeError, ValueError):
            raise VendorError("vendor_invalid_alarm_history") from None
        entries.append(VendorCurrentAlarm(code=str(code), category=category, occurred_text=clock,
                                          event="low_battery" if category == "inverter" and str(code) == "50" else None))
    entries.sort(key=lambda entry: entry.occurred_text or "", reverse=True)
    return VendorCurrentAlarms(serial=serial, entries=entries)
