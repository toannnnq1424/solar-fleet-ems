"""Explicit SEMS+ DONGLE downlinks; group containers are not equipment.

Official device caller JC/Kt and portal/equipments/{sn}/downlinked/{stationId}.
No logger/inverter association is inferred from names, serials or station totals.
"""

from urllib.parse import quote

from ..domain import VendorError

DOWNLINK = "/web/sems/sems-plant/api/portal/equipments/"
EVIDENCE = "GOODWE_DONGLE_DOWNLINKS_20261025"


def path(serial, station):
    return DOWNLINK + quote(serial, safe="") + "/downlinked/" + quote(station, safe="")


def downlinks(payload):
    if (
        not isinstance(payload, dict)
        or not isinstance(payload.get("data"), list)
        or len(payload["data"]) > 20
    ):
        raise VendorError("vendor_relationship_invalid")
    seen, count = set(), 0

    def device(raw, depth):
        nonlocal count
        count += 1
        if depth > 3 or count > 200 or not isinstance(raw, dict):
            raise VendorError("vendor_relationship_invalid")
        serial, kind = raw.get("sn"), raw.get("type")
        if (
            any(not isinstance(x, str) or not x.strip() or len(x) > 200 for x in (serial, kind))
            or serial in seen
        ):
            raise VendorError("vendor_relationship_invalid")
        seen.add(serial)
        children = raw.get("children", [])
        if not isinstance(children, list) or len(children) > 200:
            raise VendorError("vendor_relationship_invalid")
        return {
            "sn": serial,
            "type": kind,
            "relatedDevices": [device(child, depth + 1) for child in children],
        }

    result = []
    for group in payload["data"]:
        if (
            not isinstance(group, dict)
            or not isinstance(group.get("type"), str)
            or not isinstance(group.get("children"), list)
            or len(group["children"]) > 200
        ):
            raise VendorError("vendor_relationship_invalid")
        # The official tree has type groups, then actual sn/type children.
        # Neither group type nor count supplies a missing child's identity.
        result.extend(device(child, 0) for child in group["children"])
    return result
