"""Independent SEMS+ public-client information reads; no profile promotion.

Sources: index.2fc714af.js, index.module.1256c523.js, index.8033c0b5.js.
Only modelType, deviceName, safetyVersion and bounded component versions are retained.
"""

from urllib.parse import quote

from ..device_information import DeviceInformation, FirmwareObservation, identity_text, reported_name_text
from ..domain import VendorError

FAILURES = {"goodwe_plus_request_rejected": "request_rejected",
            "vendor_rate_limited": "rate_limited", "vendor_backoff_active": "backoff"}


def information_rows(data, maximum):
    if not isinstance(data, list) or len(data) > maximum:
        raise VendorError("vendor_invalid_device_information")
    seen = set()
    for row in data:
        if not isinstance(row, dict) or not isinstance(row.get("code"), str) or not row["code"] or len(row["code"]) > 120 or row["code"] in seen:
            raise VendorError("vendor_invalid_device_information")
        seen.add(row["code"])
    return data


async def information(adapter, serial):
    from .goodwe_plus import EQUIPMENT
    route = adapter.device_routes.get(serial)
    if not route or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")

    def check():
        if adapter.device_routes.get(serial) != route or route[0] not in adapter.plant_ids:
            raise VendorError("vendor_device_identity_invalid")

    values = {"serial": serial}
    stopped = False
    for suffix, key in [("information", "information"), ("version/firmware", "firmware")]:
        if stopped:
            values[key + "_reason"] = "not_attempted"
            continue
        check()
        try:
            rows = information_rows(await adapter.read(EQUIPMENT + quote(serial, safe="") + "/" + suffix,
                params={"deviceType": route[1], "pwId": route[0]}), 100 if key == "information" else 32)
            check()
            values[key + "_read"] = True
            if key == "information":
                for row in rows:
                    if row["code"] == "sn" and row.get("data") != serial:
                        raise VendorError("vendor_device_identity_invalid")
                    if row["code"] == "modelType" and identity_text(row.get("data")):
                        values["reported_model"] = row["data"]
                    if row["code"] == "deviceName" and reported_name_text(row.get("data")):
                        values["reported_name"] = row["data"]
                    # Observed native Basic information display version. This
                    # safetyVersion code supplies no protocol/control semantics.
                    if row["code"] == "safetyVersion" and identity_text(row.get("data")):
                        values["reported_device_version"] = row["data"]
            else:
                # Component rows have no verified component dictionary.
                # Preserve order; do not guess ARM/DSP/BMS labels.
                values["firmware"] = [FirmwareObservation(number=i,
                    version=row["data"] if identity_text(row.get("data")) else None)
                    for i, row in enumerate(rows, 1)]
        except VendorError as error:
            check()
            reason = FAILURES.get(str(error))
            if reason is None:
                raise
            values[key + "_reason"] = reason
            stopped = reason in ("rate_limited", "backoff")
    check()
    return DeviceInformation(**values)
