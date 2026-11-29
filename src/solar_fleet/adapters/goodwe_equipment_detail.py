"""Read-only HK SEMS+ equipment details with no device measurement clock.

GoodWe public client index.a74887a9.js (797a74fdbd1ce1ab8bfd874f0be95804bc816596d5d358106a14c5456a82245b)
renders the exact bank row's soc (%) and pbat (kW) when its REST fallback is
used. The same client reads the logger's updateTime via /information.
"""

from urllib.parse import quote

from ..domain import VendorError
from ..transport_guard import guarded_read
from .cloud import records
from .goodwe_plus import (
    EQUIPMENT,
    OPTIONAL_DETAIL_BACKOFF,
    OPTIONAL_DETAIL_ERRORS,
    reported_number,
    station_clock,
)


def _fill_bank(row, related):
    matches = [item for item in related if item.get("sn") == row["deviceSn"]]
    if len(matches) != 1:
        return
    bank = matches[0]
    # GoodWe hides the card readings for disconnected/offline banks and may
    # hide SOC independently. Child rows never participate in this fallback.
    if bank.get("type") != "BATTERY_BANK" or bank.get("isConnected") is not True:
        return
    status = bank.get("status")
    if type(status) is not int or status not in range(1, 10):
        return
    for code, field, unit, title in (
        ("soc", "battery_soc_pct", "%", "soc"),
        ("pbat", "battery_power_kw", "kW", "power"),
    ):
        if row["reported"][field] is not None or (code == "soc" and bank.get("hideSoc", False) is not False):
            continue
        raw = bank.get(code)
        if code == "pbat" and type(raw) not in (int, float):
            continue
        value = reported_number(raw, nonnegative=code == "soc")
        if value is None or (code == "soc" and value > 100):
            continue
        row["reported"][field] = value
        row["dataList"].append({
            "key": f"relatedDevices:BATTERY_BANK:{code}", "value": raw, "unit": unit,
            "title": title, "group_id": "BATTERY_BANK", "group": "battery_parameters",
        })
        row["reading_state"] = "NATIVE_RESPONSE"


def _fill_logger(row, information):
    serials = [item.get("data") for item in information if item.get("code") == "sn"]
    if serials and serials != [row["deviceSn"]]:
        return
    updates = [item.get("data") for item in information if item.get("code") == "updateTime"]
    if len(updates) == 1 and station_clock(updates[0]) is not None:
        # This is the vendor's device update label. It supplies neither the
        # measurement timestamp of other points nor evidence of connectivity.
        row["dataList"].append({
            "key": "information:system_parameters:updateTime", "value": updates[0],
            "unit": None, "title": "updateTime", "group_id": "system_parameters",
        })
        row["reading_state"] = "NATIVE_RESPONSE"


async def fill_equipment_details(adapter, routes, plants, banks, pending_banks, pending_loggers):
    async def read(serial, suffix, *, params):
        expected_route = (params["pwId"], params["deviceType"])

        def check():
            if (adapter.device_routes is not routes or adapter.plant_ids is not plants
                    or adapter.battery_bank_parents is not banks or not adapter.inventory_ready
                    or adapter.region != "hk" or routes.get(serial) != expected_route
                    or expected_route[0] not in plants):
                raise VendorError("vendor_device_identity_invalid")

        path = EQUIPMENT + quote(serial, safe="") + "/" + suffix
        try:
            response = await guarded_read(check, adapter.read, path, params=params)
            return records(response) if response is not None else []
        except VendorError as exc:
            if str(exc) not in OPTIONAL_DETAIL_ERRORS:
                raise
            return []

    try:
        for parent, rows in pending_banks.items():
            plant, kind = routes[parent]
            related = await read(parent, "relatedDevices", params={"sn": parent, "deviceType": kind, "pwId": plant})
            for row in rows:
                _fill_bank(row, related)
        for row in pending_loggers:
            serial = row["deviceSn"]
            plant, kind = routes[serial]
            info = await read(serial, "information", params={"deviceType": kind, "pwId": plant, "metrics": "updateTime"})
            _fill_logger(row, info)
    except VendorError as exc:
        if str(exc) not in OPTIONAL_DETAIL_BACKOFF:
            raise
