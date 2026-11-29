"""Independent mapping of the pinned official INVCurrentWorkMode read.

No remote/set, default self-use, firmware scheme inference or command readback.
"""

import re

from ..domain import VendorError
from ..operating_mode import OperatingModeReport

MODE_READ = "/web/sems/sems-remote/api/v1/remote/get"
FUNCTION = "INVCurrentWorkMode"
MODES = {
    -1: "ai",
    1: "self_use",
    2: "pv_priority_charging",
    3: "pv_priority_export",
    4: "priority_import",
    5: "priority_export",
    6: "energy_saving",
    7: "off_grid",
    8: "battery_standby",
    9: "import",
    10: "export",
    11: "battery_charging",
    12: "battery_discharging",
    100: "backup",
    101: "tou",
    102: "tou",
    103: "delayed_charge",
    104: "delayed_charge",
    105: "peak_shaving",
    106: "peak_shaving",
    107: "pv_priority_export_power",
    255: "forced_shutdown_standby",
}


def decode(data, serial):
    def invalid():
        raise VendorError("vendor_invalid_operating_mode")

    if not isinstance(data, dict) or ("sn" in data and data["sn"] != serial):
        invalid()
    items = data.get("items")
    if not isinstance(items, list) or len(items) > 1:
        invalid()
    value = None
    if items:
        item = items[0]
        if (
            not isinstance(item, dict)
            or item.get("functionName") != FUNCTION
            or not isinstance(item.get("value"), dict)
        ):
            invalid()
        value = item["value"].get(FUNCTION)
        if isinstance(value, str) and re.fullmatch(r"-?[0-9]{1,5}", value):
            value = int(value)
        if value is not None and type(value) is not int:
            invalid()
    return OperatingModeReport(serial=serial, mode=MODES.get(value))


async def read_mode(adapter, serial):
    route = adapter.device_routes.get(serial)
    if not route or not adapter.inventory_ready or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] not in adapter.operating_mode_types:
        raise VendorError("adapter_feature_not_implemented")

    def check():
        if (
            not adapter.inventory_ready
            or adapter.device_routes.get(serial) != route
            or route[0] not in adapter.plant_ids
        ):
            raise VendorError("vendor_device_identity_invalid")

    check()
    body = {"sn": serial, "functionName": [FUNCTION]}
    adapter.settings_read_permit = (MODE_READ, body)
    try:
        result = await adapter.read(MODE_READ, body=body)
    finally:
        adapter.settings_read_permit = None
    check()
    return decode(result, serial)
