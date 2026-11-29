"""Read-only inverter catalogue, independently derived from pinned SEMS+ client.

No parameter values, control permission, remote identity guesses or cache readback.
GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016; proprietary client not copied/executed.
"""

from ..configuration_inspection import (
    MAX_CATALOGUE_TOTAL_ENTRIES,
    ConfigurationCatalogue,
    ConfigurationCatalogueEntry,
    ConfigurationCategory,
)
from ..domain import VendorError
from .goodwe_settings import KINDS, MENU, functions, invalid, native_id

RELATED = "/web/sems/sems-remote/api/v2/address/remote/get-related-sn"
TABS = "/web/sems/sems-remote/api/v2/address/remote/getAllDeviceFunctionTabs"
# Presentation only. Unknown vendor identifiers never become UI strings.
CATEGORY_NAMES = {
    "general_functions": "general", "work_mode": "work_mode",
}
FAILURES = {"goodwe_plus_request_rejected": "request_rejected",
            "vendor_rate_limited": "rate_limited", "vendor_backoff_active": "backoff"}


async def catalogue(adapter, serial):
    route = adapter.device_routes.get(serial)
    if not route or route[0] not in adapter.plant_ids:
        raise VendorError("device_discovery_required")
    if route[1] != "INVERTER":
        raise VendorError("adapter_feature_not_implemented")

    def check():
        if adapter.device_routes.get(serial) != route or route[0] not in adapter.plant_ids:
            raise VendorError("vendor_device_identity_invalid")

    async def read(path, body):
        check()
        adapter.settings_read_permit = (path, body)
        try:
            result = await adapter.read(path, body=body)
        finally:
            adapter.settings_read_permit = None
        check()
        return result

    # Official INVERTER menuCode is 0, unlike battery general settings (1).
    # No fallback when resolution fails; no following a different/virtual SN
    # until its exact association has an independently verified contract.
    identity = await read(RELATED, {"sn": serial, "menuCode": 0})
    if not isinstance(identity, dict) or not isinstance(identity.get("sn"), str):
        invalid("catalogue_remote_identity_shape")
    if identity["sn"] != serial:
        return ConfigurationCatalogue(serial=serial, reason="remote_identity_unverified")
    tabs = await read(TABS, {"sn": serial, "menuCode": 0})
    if not isinstance(tabs, list) or len(tabs) > 24:
        invalid("catalogue_tab_limit_or_shape")
    selections, seen = [], set()
    for tab in tabs:
        if not isinstance(tab, dict):
            invalid("catalogue_tab_shape")
        # Only explicitly visible entries. Missing visibility is unknown.
        if type(tab.get("visible")) is not int or tab["visible"] != 0:
            continue
        # Quick access is a shortcut rather than a configuration category.
        if tab.get("funcKey") == "quick_access":
            continue
        menu_id = native_id(tab.get("menuId"), "catalogue_menu_id")
        if menu_id in seen:
            invalid("catalogue_duplicate_tab")
        seen.add(menu_id)
        key = tab.get("funcKey")
        kind = CATEGORY_NAMES.get(key, "other") if isinstance(key, str) else "other"
        selections.append((menu_id, kind))
    categories, stopped, total = [], False, 0
    for number, (menu_id, kind) in enumerate(selections, 1):
        if stopped:
            categories.append(ConfigurationCategory(number=number, kind=kind,
                state="unavailable", reason="not_attempted"))
            continue
        try:
            result = await read(MENU, {"sn": serial, "menuId": menu_id, "menuCode": 0})
            rows = functions(result)
            total += len(rows)
            if total > MAX_CATALOGUE_TOTAL_ENTRIES:
                invalid("catalogue_total_limit")
            # Only already-reviewed semantic names leave the adapter. A native
            # function key, address, alias, value or range never becomes a DTO.
            entries = [ConfigurationCatalogueEntry(number=ordinal,
                kind=KINDS.get(row["translateKey"], "other")
                if isinstance(row.get("translateKey"), str) else "other")
                for ordinal, row in enumerate(rows, 1)]
            categories.append(ConfigurationCategory(number=number, kind=kind,
                parameter_count=len(rows), entries=entries))
        except VendorError as error:
            check()
            reason = FAILURES.get(str(error))
            if reason is None:
                raise
            categories.append(ConfigurationCategory(number=number, kind=kind, state="unavailable", reason=reason))
            stopped = reason in ("rate_limited", "backoff")
    check()
    reason = "empty_catalogue" if not categories else (
        "partial_read" if any(category.state != "read" for category in categories) else None)
    return ConfigurationCatalogue(serial=serial, categories=categories, reason=reason)
