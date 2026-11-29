"""Independent, read-only projection of the public SEMS+ warranty-detail caller.

openPdfUrl.7ea80bf0.js (export f) posts {sn} to the plant namespace's
/v1/web/warranty/detail. index.2f47e142.js consumes the two alias/expiry pairs.
No proprietary implementation is copied. Aliases do not establish period kinds;
the client's permissive date renderer does not establish epoch units/timezones.
Only exact ISO calendar dates are normalized. No PDF/share/redirect is followed.
"""

import asyncio
import math
import re
from contextvars import ContextVar
from datetime import date

from ..device_warranty import DeviceWarranty, WarrantyPeriod
from ..domain import VendorError
from ..transport_guard import guarded_read

DETAIL = "/web/sems/sems-plant/api/v1/web/warranty/detail"
MAX_DETAIL_FIELDS = 32
MAX_ALIAS_LENGTH = 120
MAX_DATE_LENGTH = 64
FAILURES = {"goodwe_plus_request_rejected": "request_rejected",
            "vendor_rate_limited": "rate_limited", "vendor_backoff_active": "backoff"}
_permit: ContextVar[tuple | None] = ContextVar("goodwe_warranty_read", default=None)


def consume_permit(adapter, body, params):
    permit = _permit.get()
    if permit is None or permit[0] is not adapter or permit[1] is not asyncio.current_task():
        raise VendorError("read_endpoint_not_allowed")
    _permit.set(None)  # Consume even a malformed attempt, before any await.
    _, _, serial, check = permit
    if (type(body) is not dict or params is not None or body != {"sn": serial}
            or adapter.client.follow_redirects):
        raise VendorError("read_endpoint_not_allowed")
    check()
    return serial


def reported_expiry(value):
    if value is None:
        return None
    if isinstance(value, str):
        if len(value) > MAX_DATE_LENGTH:
            raise VendorError("vendor_invalid_device_warranty")
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            try:
                return date.fromisoformat(value)
            except ValueError:
                pass
        return None
    # Numeric epochs and other date formats have no reviewed unit/zone contract.
    if type(value) is int and value.bit_length() <= 64:
        return None
    if type(value) is float and math.isfinite(value):
        return None
    raise VendorError("vendor_invalid_device_warranty")


def parse_warranty(data, serial):
    if (type(data) is not dict or len(data) > MAX_DETAIL_FIELDS
            or any(not isinstance(key, str) or len(key) > 120 for key in data)):
        raise VendorError("vendor_invalid_device_warranty")
    if "sn" in data and data["sn"] != serial:
        raise VendorError("vendor_device_identity_invalid")
    periods, aliases = [], set()
    for number, (alias_key, date_key) in enumerate(
            (("aliasKey", "endTime"), ("attachAliasKey", "attachEndTime")), 1):
        alias, raw_date = data.get(alias_key), data.get(date_key)
        expiry = reported_expiry(raw_date)
        if alias is None or alias == "":
            if raw_date is not None and raw_date != "":
                raise VendorError("vendor_invalid_device_warranty")
            continue
        if (not isinstance(alias, str) or len(alias) > MAX_ALIAS_LENGTH
                or alias != alias.strip() or any(not c.isprintable() for c in alias)
                or alias in aliases):
            raise VendorError("vendor_invalid_device_warranty")
        aliases.add(alias)
        # Retain the declared slot with an unknown expiry if missing/unsupported;
        # neither the alias nor an expiry asserts legal coverage or service rights.
        periods.append(WarrantyPeriod(number=number, expires_on=expiry))
    return DeviceWarranty(serial=serial, warranty_read=True, periods=periods)


async def warranty(adapter, serial):
    if (not isinstance(serial, str) or not serial or len(serial) > 200
            or serial != serial.strip() or any(not c.isprintable() for c in serial)):
        raise VendorError("device_discovery_required")
    route = adapter.device_routes.get(serial)
    if not route or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    routes, plants, client = adapter.device_routes, adapter.plant_ids, adapter.client

    def check():
        if (adapter.device_routes is not routes or adapter.plant_ids is not plants
                or adapter.device_routes.get(serial) != route or route[0] not in adapter.plant_ids):
            raise VendorError("vendor_device_identity_invalid")
        if adapter.client is not client or client.follow_redirects:
            raise VendorError("read_endpoint_not_allowed")

    async def read():
        token = _permit.set((adapter, asyncio.current_task(), serial, check))
        try:
            try:
                data = await adapter.read(DETAIL, body={"sn": serial})
            except VendorError as error:
                check()
                reason = FAILURES.get(str(error))
                if reason is None:
                    raise
                return DeviceWarranty(serial=serial, warranty_read=False, reason=reason)
            check()
            return parse_warranty(data, serial)
        finally:
            _permit.reset(token)

    return await guarded_read(check, read)
