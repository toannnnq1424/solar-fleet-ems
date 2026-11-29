"""Independent bounded SEMS+ log reader from the official public client contract.

2026-10-23 primary assets (inspected as text, never executed/copied):
https://semsplus.goodwe.com/config.js
SHA256 b0d87f3eec3625464db0e172c581a0a2cb151193ff67ca156e7b76bc8bbbd0d2
semsAdminPrefix=/web; the following module derives /sems/sems-remote/api/v1:
https://semsplus.goodwe.com/assets/js/user.e67670c1.js
SHA256 183a0cde2a3bd70abdd15105a00347f7ec1e87d66d935b3ad8bd2959328386f2
https://semsplus.goodwe.com/assets/js/device.c39cb337.js
SHA256 8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d
https://semsplus.goodwe.com/assets/js/index.2f47e142.js (Gh caller)
SHA256 bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb
https://semsplus.goodwe.com/assets/js/index.0154b875.js (pagination)
SHA256 0d435634d19b76f028c1b0ef41d765bc6d5fc0a68abc4ab30e45e4d2bd4995b3

No station timezone is invented. Route timespan is supplied from the discovered
station's explicit vendor metadata, not the host clock or a default. BAT_SYS
requires a distinct batterySn in the official caller and is unsupported here.
"""

import asyncio
import json
import math
import time
from contextvars import ContextVar

from pydantic import ValidationError

from ..domain import VendorError
from ..transport_guard import guarded_read
from ..vendor_control_history import (
    MAX_ITEMS,
    MAX_VALUE,
    PAGE_SIZE,
    VendorCallbackEvidence,
    VendorControlHistory,
    VendorControlHistoryEntry,
    VendorControlHistoryItem,
    VendorControlHistoryQuery,
)

HISTORY = "/web/sems/sems-remote/api/v1/address/remote/operator-log/page"
_permit: ContextVar[tuple | None] = ContextVar("goodwe_control_history_read", default=None)
MAX_EVIDENCE_JSON = 65_536
MAX_EVIDENCE_NODES = 2048
MAX_EVIDENCE_DEPTH = 12


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_evidence_key")
        result[key] = value
    return result


def _evidence_integer(value):
    if len(value) > 78:
        raise ValueError("oversized_evidence_integer")
    return int(value)


def _invalid_constant(value):
    raise ValueError("invalid_evidence_number")


def _evidence_object(value, *, encoded=False):
    """Bound work before parsing/walking; never stringify or retain raw fields."""
    if encoded:
        if type(value) is not str or len(value) > MAX_EVIDENCE_JSON:
            return None
        try:
            value = json.loads(value, object_pairs_hook=_unique_pairs, parse_int=_evidence_integer,
                               parse_constant=_invalid_constant)
        except (ValueError, RecursionError):
            return None
    if type(value) is not dict:
        return None
    pending, nodes, characters = [(value, 0)], 0, 0
    while pending:
        item, depth = pending.pop()
        nodes += 1
        if nodes > MAX_EVIDENCE_NODES or depth > MAX_EVIDENCE_DEPTH:
            return None
        if type(item) is dict:
            if len(item) > 256:
                return None
            for key, child in item.items():
                if type(key) is not str:
                    return None
                characters += len(key)
                pending.append((child, depth + 1))
        elif type(item) is list:
            if len(item) > 256:
                return None
            pending.extend((child, depth + 1) for child in item)
        elif type(item) is str:
            characters += len(item)
        elif type(item) is int:
            if item.bit_length() > 256:
                return None
        elif type(item) is float:
            if not math.isfinite(item):
                return None
        elif item is not None and type(item) is not bool:
            return None
        if characters > MAX_EVIDENCE_JSON:
            return None
    return value


def _identifier(value, lengths):
    # Only the observed bounded identifier shapes; never coerce numbers/bools.
    return value if (type(value) is str and len(value) in lengths
                     and value.isascii() and value.isalnum()) else None


def _scope_identity(value):
    return value if type(value) is str and 0 < len(value) <= 200 else None


def _correlation(*values):
    known = [value for value in values if value is not None]
    if known and any(value != known[0] for value in known[1:]):
        return "conflict"
    return "matched" if len(known) == len(values) else "unavailable"


def _combined(*states):
    if "conflict" in states:
        return "conflict"
    return "matched" if all(state == "matched" for state in states) else "unavailable"


def callback_evidence(row, *, serial, plant, duplicate_request=False):
    """Compare only fields inside this log row; never join or look up commands.

    The 28 October authorized operator-log observation established these fields
    and exact numeric-zero/status-success reports, not terminal device semantics.
    Numeric replies omit a response request ID: callback matching cannot fill it.
    """
    if not any(key in row for key in ("req", "resp", "callbackReq", "requestId", "batchId")):
        return None
    request = _evidence_object(row.get("req"), encoded=True) or {}
    response = _evidence_object(row.get("resp")) or {}
    callback = _evidence_object(row.get("callbackReq")) or {}
    request_id = _identifier(row.get("requestId"), (32,))
    batch_id = _identifier(row.get("batchId"), (8, 32))
    scope = _combined(
        _correlation(serial, _scope_identity(request.get("sn")), _scope_identity(callback.get("sn"))),
        _correlation(plant, _scope_identity(request.get("plant_id"))),
    )
    response_match = _correlation(request_id, _identifier(response.get("requestId"), (32,)))
    callback_match = _combined(
        _correlation(request_id, _identifier(callback.get("requestId"), (32,))),
        _correlation(batch_id, _identifier(callback.get("batchId"), (8, 32))),
    )
    if duplicate_request:
        # Duplicate rows cannot make an unambiguous historical request reference.
        # Preserve actual conflicts, but do not promote duplicated matches.
        response_match = "conflict" if response_match == "conflict" else "unavailable"
        callback_match = "conflict" if callback_match == "conflict" else "unavailable"
    numeric_keys = ("addr_func_map", "address_map", "bit_addresses")
    named = (type(request.get("function_name")) is str and 0 < len(request["function_name"]) <= 200
             and not any(key in request for key in numeric_keys))
    numeric = ("function_name" not in request and type(request.get("addr_func_map")) is dict
               and type(request.get("address_map")) is dict
               and type(request.get("bit_addresses")) in (dict, list))
    response_bound = response_match == "matched" or (
        numeric and "requestId" not in response and not duplicate_request
    )
    reported_success = (
        (named or numeric) and scope == "matched" and callback_match == "matched" and response_bound
        and type(response.get("code")) is int and response["code"] == 0
        and type(callback.get("rspCode")) is int and callback["rspCode"] == 0
        and row.get("recordStatus") == "success"
    )
    return VendorCallbackEvidence(
        callback_observed=True if callback else None, scope_correlation=scope,
        response_correlation=response_match, callback_correlation=callback_match,
        vendor_result="reported_success" if reported_success else "unknown",
    )


def request_body(serial, plant, page, timespan=None):
    """Fixed scope and page size, with no caller-supplied filters or clocks."""
    body = {
        "current": page,
        "size": PAGE_SIZE,
        "queryConditions": [
            {"column": "plantId", "matchType": "EQ", "matchValue": plant},
            {"column": "deviceSn", "matchType": "EQ", "matchValue": serial},
        ],
    }
    if timespan is not None:
        body["timespan"] = timespan
    return body


def reported_timespan(meta):
    value = meta.get("timespan") if isinstance(meta, dict) else None
    return value if type(value) in (int, float) and -14 <= value <= 14 and math.isfinite(value) else None


def consume_permit(adapter, body, params):
    permit = _permit.get()
    if permit is None or permit[0] is not adapter or permit[1] is not asyncio.current_task():
        raise VendorError("read_endpoint_not_allowed")
    # Consume before validation/await; even a malformed attempt cannot reuse it.
    _permit.set(None)
    _, _, serial, route, page, span = permit
    if (params is not None or type(body) is not dict
            or type(body.get("current")) is not int or type(body.get("size")) is not int
            or type(body.get("timespan")) not in (int, float)
            or body != request_body(serial, route[0], page, span)):
        raise VendorError("read_endpoint_not_allowed")
    check_scope(adapter, serial, route)
    return serial


def check_scope(adapter, serial, route):
    if (not adapter.inventory_ready or adapter.device_routes.get(serial) != route
            or route[1] != "INVERTER" or route[0] not in adapter.plant_ids):
        raise VendorError("vendor_device_identity_invalid")


def scalar_text(value):
    if value is None or isinstance(value, str):
        return value
    if type(value) is bool:
        return "true" if value else "false"
    if type(value) is int:
        # Avoid converting arbitrarily large native integers into text.
        if value.bit_length() > MAX_VALUE * 3:
            raise VendorError("vendor_invalid_control_history")
        return str(value)
    if type(value) is float and math.isfinite(value):
        return str(value)
    raise VendorError("vendor_invalid_control_history")


def parse_history(data, *, serial, plant, page):
    """Project allowed display fields only; require identity on every row."""
    if not isinstance(data, dict) or not isinstance(data.get("dataList"), list):
        raise VendorError("vendor_invalid_control_history")
    rows = data["dataList"]
    if len(rows) > PAGE_SIZE:
        raise VendorError("vendor_invalid_control_history")
    request_ids = [_identifier(row.get("requestId"), (32,)) for row in rows if isinstance(row, dict)]
    entries = []
    try:
        for row in rows:
            if (not isinstance(row, dict) or row.get("deviceSn") != serial
                    or ("plantId" in row and row["plantId"] != plant)):
                raise VendorError("vendor_device_identity_invalid")
            controls = row.get("controlItemLog")
            if controls is None:
                controls = {}
            if not isinstance(controls, dict) or len(controls) > MAX_ITEMS:
                raise VendorError("vendor_invalid_control_history")
            entries.append(VendorControlHistoryEntry(
                issued_at=row.get("operatorTime"),
                channel=row.get("channel"),
                vendor_status=row.get("recordStatus"),
                items=[VendorControlHistoryItem(label=label, value=scalar_text(value))
                       for label, value in controls.items()],
                callback_evidence=callback_evidence(
                    row, serial=serial, plant=plant,
                    duplicate_request=(request_id := _identifier(row.get("requestId"), (32,))) is not None
                    and request_ids.count(request_id) > 1,
                ),
            ))
        return VendorControlHistory(serial=serial, page=page, total=data.get("total"), entries=entries)
    except ValidationError:
        raise VendorError("vendor_invalid_control_history") from None


async def history(adapter, serial, page):
    try:
        page = VendorControlHistoryQuery(page=page).page
    except ValidationError:
        raise VendorError("vendor_invalid_control_history_query") from None
    if not isinstance(serial, str) or not serial or len(serial) > 200:
        raise VendorError("device_discovery_required")
    route = adapter.device_routes.get(serial)
    if not route or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] != "INVERTER":
        raise VendorError("vendor_control_history_unavailable")

    span, span_owner = None, None

    def check():
        check_scope(adapter, serial, route)
        if span_owner == "station":
            current = adapter.station_metadata.get(route[0])
        elif span_owner == "information":
            current = adapter.info_cache.get(route[0], (None, None))[1]
        else:
            return
        if reported_timespan(current) != span:
            raise VendorError("vendor_device_identity_invalid")

    async def read():
        nonlocal span, span_owner
        span = reported_timespan(adapter.station_metadata.get(route[0]))
        if span is not None:
            span_owner = "station"
        else:
            cached = adapter.info_cache.get(route[0])
            if cached is None or time.monotonic() >= cached[0] or reported_timespan(cached[1]) is None:
                from .goodwe_plus import STATION_INFO
                info = await adapter.read(STATION_INFO, body={}, params={"stationId": route[0]})
                check()
                if not isinstance(info, dict) or info.get("stationId") != route[0]:
                    raise VendorError("vendor_device_identity_invalid")
                cached = (time.monotonic() + 900, info)
                adapter.info_cache[route[0]] = cached
            if not isinstance(cached[1], dict) or cached[1].get("stationId") != route[0]:
                raise VendorError("vendor_device_identity_invalid")
            span = reported_timespan(cached[1])
            if span is None:
                raise VendorError("vendor_control_history_timespan_required")
            span_owner = "information"
        check()
        token = _permit.set((adapter, asyncio.current_task(), serial, route, page, span))
        try:
            data = await adapter.read(HISTORY, body=request_body(serial, route[0], page, span))
        finally:
            _permit.reset(token)
        check()
        return parse_history(data, serial=serial, plant=route[0], page=page)

    return await guarded_read(check, read)
