"""SEMS+ read transport and guarded dispatch skeleton in the existing plugin.

Protocol references and MIT attribution: THIRD_PARTY_NOTICES.md. No browser
session reuse, regional fallback or automatic profile promotion. The write
transport has no production intent mapping or accepted result/readback contract.
"""

import asyncio
import base64
import hashlib
import math
import platform
import re
import secrets
import time
import uuid
from datetime import datetime, timedelta
from urllib.parse import quote, urlsplit

from ..device_information import reported_name_text
from ..domain import VendorError, utcnow
from ..energy_allocation import EnergyAllocation
from ..goodwe_energy_allocation import advertised_allocation_items, parse_energy_allocation
from ..integration import (
    DeviceEnergyReport,
    DeviceReport,
    InverterWiringStatus,
    ReportedEnergy,
    ReportedFlowLink,
    ReportedPowerPoint,
    SavedVendorReportPage,
    StationOperatingStatus,
    StationReport,
)
from ..station_history_contract import StationEnergyReport, StationHistoryReport
from ..transport_guard import guarded_call, guarded_read
from ..vendor_clock import monitoring_instant, monitoring_zone
from .cloud import ReadCloud, compact, records
from .goodwe_distribution import consumption_distribution, distribution_items
from .goodwe_downlinks import EVIDENCE as DOWNLINK_EVIDENCE
from .goodwe_downlinks import downlinks
from .goodwe_downlinks import path as downlink_path
from .goodwe_mode_settings import FUNCTION_NAMES, SCHEME, read_settings
from .goodwe_operating_mode import FUNCTION, MODE_READ, read_mode
from .goodwe_tariffs import TARIFF_CURVE

REGIONS = ("hk", "eu", "au", "us", "cn")
PREFIX = "/web/sems"
LOGIN = PREFIX + "/sems-user/api/v1/auth/cross-login"
INTERNATIONAL_LOGIN_HOST = "https://semsplus.goodwe.com"
STATIONS = PREFIX + "/sems-plant/api/stations/simple-query"
STATION_PAGE = PREFIX + "/sems-plant/api/portal/stations/page"
STATION_METADATA_TTL = 900
# SEMS+ HK plant-directory status, qualified against its native tab queries.
STATION_OPERATING_STATES = {0: "OFFLINE", 1: "WORKING", 3: "WAITING", 11: "BUILDING"}
STATION_STATUS_EVIDENCE = "GOODWE_SEMSPLUS_HK_STATION_STATUS_20261111"
INVERTER_WIRING = "/sems/semsportal/api/IVDiagno/QueryInverterWiringConfig"
STATION_INFO = PREFIX + "/sems-plant/api/portal/stations/basic/info"
POWER_CURVE = PREFIX + "/sems-plant/api/v1/hems/power/statisticsAndPreV2"
DEVICES = PREFIX + "/sems-plant/api/stations/device/all-status"
EQUIPMENT = PREFIX + "/sems-plant/api/equipments/"
# The pinned SEMS+ detail client reads BAT_SYS summary values from this group
# on the selected child's own /telecounting endpoint (GOODWE_RELATED_EQUIPMENT_20261025).
BATTERY_DETAIL_FIELDS = {
    "telecounting:telecounting_real:soc": "battery_soc_pct",
    "telecounting:telecounting_real:pBat": "battery_power_kw",
}
OPTIONAL_DETAIL_BACKOFF = {"local_rate_budget_exhausted", "vendor_rate_limited", "vendor_backoff_active"}
OPTIONAL_DETAIL_ERRORS = {
    "goodwe_plus_request_rejected", "vendor_invalid_list", "vendor_identity_invalid",
    "vendor_duplicate_point", "vendor_invalid_measurements", "vendor_http_error",
    "vendor_network_outcome_unknown",
}
FLOW = PREFIX + "/sems-plant/api/stations/flow"
STATISTICS = PREFIX + "/sems-plant/api/stations/statistics"
ALLOCATION = PREFIX + "/sems-plant/api/stations/sanki"
ENERGY_ITEMS = {"proSystemTotalStats": "generation_kwh", "proConsumStats": "consumption_kwh",
                "proPurchaseStats": "import_kwh", "proGridStats": "export_kwh",
                "proCharStats": "charge_kwh", "proDischarStats": "discharge_kwh",
                "proSelfConsumStats": "self_use_kwh"}
ENERGY_RATES = {"proSelfConsumRate": "self_use_percent", "contributionRate": "contribution_percent"}
POWER_ITEMS = {"pSystem": ("pv_w", "kW", 1000), "pConsum": ("load_w", "kW", 1000),
               "pBat": ("battery_w", "kW", -1000), "pGrid": ("grid_w", "kW", -1000),
               "soc": ("battery_soc", "%", 1)}
PHASE_ITEMS = {"pConsumPhA": ("load_a_w", "kW", 1000), "pConsumPhB": ("load_b_w", "kW", 1000),
               "pConsumPhC": ("load_c_w", "kW", 1000), "pPhAGrid": ("grid_a_w", "kW", -1000),
               "pPhBGrid": ("grid_b_w", "kW", -1000), "pPhCGrid": ("grid_c_w", "kW", -1000)}


def power_curve_rows(data, day, zone, *, items=None):
    """HK observed unit-bearing powerData, distinct from upstream statisticsList.

    Keep missing points to break chart traces. Do not plot tariff/forecast fields.
    """
    if not isinstance(data, dict):
        raise VendorError("vendor_invalid_power_curve")
    items = POWER_ITEMS if items is None else items
    result, seen = {}, set()
    for item in statistics_records(data.get("dataList")):
        key = item.get("item")
        if not isinstance(key, str) or key not in items:
            continue
        metric, unit, scale = items[key]
        if key in seen or item.get("unit") != unit:
            raise VendorError("vendor_invalid_power_curve")
        seen.add(key)
        points = statistics_records(item.get("powerData"))
        if len(points) > 1500:
            raise VendorError("vendor_invalid_power_curve")
        times = set()
        for point in points:
            clock = station_clock(point.get("tp"))
            stamp = monitoring_instant(point.get("tp"), zone) if clock else None
            if clock is None or clock.date().isoformat() != day or stamp is None or stamp in times:
                raise VendorError("vendor_invalid_power_curve")
            times.add(stamp)
            value = reported_number(point.get("power"), nonnegative=metric in (
                "pv_w", "load_w", "battery_soc", "load_a_w", "load_b_w", "load_c_w"))
            if value is not None:
                value *= scale
                if not math.isfinite(value) or (metric == "battery_soc" and value > 100):
                    value = None
            result.setdefault(stamp.isoformat(), {})[metric] = value
    if len(result) > 1500:
        raise VendorError("vendor_invalid_power_curve")
    return [{"timestamp": stamp, "values": values} for stamp, values in sorted(result.items())]


def station_power_curves(data, day, zone, phases):
    """Optional advertised phase series cannot invalidate valid total curves.

    HK portal chartMap + unit-bearing response observed 2026-10-11. Phase
    samples stay independent: never sum them into missing totals or allocations.
    """
    core = power_curve_rows(data, day, zone)
    if not phases:
        return core, "UNAVAILABLE"
    try:
        extra = power_curve_rows(data, day, zone, items=phases)
        merged = {p["timestamp"]: dict(p["values"]) for p in core}
        for point in extra:
            merged.setdefault(point["timestamp"], {}).update(point["values"])
        if len(merged) > 1500:
            raise VendorError("vendor_invalid_power_curve")
    except VendorError:
        return core, "UNAVAILABLE"
    status = "REPORTED" if any(v is not None for p in extra for v in p["values"].values()) else "EMPTY"
    return [{"timestamp": stamp, "values": values} for stamp, values in sorted(merged.items())], status


def advertised_phase_items(meta):
    chart_map = meta.get("chartMap")
    codes = chart_map.get("power_chart") if isinstance(chart_map, dict) else None
    if not isinstance(codes, str) or len(codes) > 2000:
        return {}
    advertised = set(codes.split(","))
    return {key: value for key, value in PHASE_ITEMS.items() if key in advertised}


def station_clock(value):
    """Validate a full vendor clock, never manufacture midnight or a timezone."""
    if not isinstance(value, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:\d{2})?", value
    ):
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def statistics_records(value):
    """Malformed optional statistics must not discard a valid station flow."""
    try:
        return records(value)
    except VendorError:
        raise VendorError("vendor_invalid_statistics") from None


def reported_number(value, *, nonnegative=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and (not nonnegative or number >= 0) else None


def energy_rows(data, start, end):
    """Keep the API's dated/unit-bearing series; do not sum overlapping devices."""
    if not isinstance(data, dict):
        raise VendorError("vendor_invalid_statistics")
    dated, seen = {}, set()
    for item in statistics_records(data.get("dataList")):
        key = item.get("item")
        if not isinstance(key, str) or key not in ENERGY_ITEMS:
            continue
        if key in seen or item.get("unit") != "kWh":
            raise VendorError("vendor_invalid_statistics")
        seen.add(key)
        dates = set()
        for row in statistics_records(item.get("statisticsList")):
            day = row.get("date")
            try:
                valid = isinstance(day, str) and datetime.strptime(day, "%Y-%m-%d").date().isoformat() == day
            except ValueError:
                valid = False
            if not valid or not start <= day <= end or day in dates:
                raise VendorError("vendor_invalid_statistics")
            dates.add(day)
            dated.setdefault(day, {})[ENERGY_ITEMS[key]] = reported_number(row.get("val"), nonnegative=True)
    return [ReportedEnergy(start_date=day, end_date=day, **values) for day, values in sorted(dated.items())]


def period_energy(data, start, end, dimension):
    """Read one explicitly dated bucket, never a sum of partial daily series.

    hk observations: dimension=month returns YYYY-MM, year returns YYYY.
    Flat summaries may be omitted depending on requested items, and can differ
    from the unit-bearing series. Use the requested series consistently.
    """
    if not isinstance(data, dict):
        raise VendorError("vendor_invalid_statistics")
    bucket = end[:{"day": 10, "month": 7, "year": 4}[dimension]]
    values, seen = {}, set()
    for item in statistics_records(data.get("dataList")):
        key = item.get("item")
        if not isinstance(key, str) or key not in ENERGY_ITEMS:
            continue
        if key in seen or item.get("unit") != "kWh":
            raise VendorError("vendor_invalid_statistics")
        seen.add(key)
        rows = statistics_records(item.get("statisticsList"))
        if len(rows) > 1 or (rows and rows[0].get("date") != bucket):
            raise VendorError("vendor_invalid_statistics")
        values[ENERGY_ITEMS[key]] = reported_number(rows[0].get("val"), nonnegative=True) if rows else None
    # These are API-reported percentages for this request range, not ratios
    # recomputed from possibly different/incomplete dated energy series.
    for native, key in ENERGY_RATES.items():
        value = reported_number(data.get(native), nonnegative=True)
        values[key] = value if value is not None and value <= 100 else None
    return ReportedEnergy(start_date=start, end_date=end, distribution=consumption_distribution(data), **values)


def device_report(serial, telemetry, counters, *, counters_available):
    """Exact field + unit + unique occurrence. Display evidence, not commissioning."""
    def number(points, code, units, nonnegative=False):
        matches = [p for p in points if p['key'].rsplit(':', 1)[-1] == code]
        if len(matches) != 1 or matches[0].get('unit') not in units:
            return None
        return reported_number(matches[0].get('value'), nonnegative=nonnegative)
    rated = number(counters, 'ratedPower', ('kW',), True)
    soc=number(telemetry,'soc',('%',),True)
    report = DeviceReport(
        serial=serial, ac_kw=number(telemetry, 'pAc', ('kW',)),
        pv_dc_kw=number(telemetry, 'pDc', ('kW',), True),
        rated_kw=rated if rated is not None and rated > 0 else None,
        temperature_c=number(telemetry, 'Temperature', ('℃', '°C')),
        battery_soc_pct=soc if soc is not None and soc <= 100 else None,
        battery_power_kw=number(telemetry,'pBat',('kW',)),
        counters_available=counters_available, evidence_ids=['GOODWE_SEMSPLUS_STATION_001'],
    )
    for period, suffix in (('today', 'Today'), ('week', 'Week'), ('month', 'Month'), ('year', 'Year'), ('total', 'Total')):
        values = {key: number(counters, native + suffix, ('kWh',), True) for key, native in (
            ('generation_kwh', 'proPvStats'), ('charge_kwh', 'proCharStats'), ('discharge_kwh', 'proDischarStats'))}
        if any(value is not None for value in values.values()):
            report.periods[period] = DeviceEnergyReport(**values)
    return report


def identifier(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 200:
        raise VendorError("vendor_identity_invalid")
    return value


def station_flow_links(raw):
    """Project the observed HK flow graph onto known station ports."""
    if not isinstance(raw, dict) or len(raw) > 16:
        return None
    ports = {"pSystem": "solar", "pBat": "battery", "pGrid": "grid", "pConsum": "load"}
    links = {}
    for native_source, targets in raw.items():
        source = ports.get(native_source)
        if source is None:
            continue
        if not isinstance(targets, list) or len(targets) > 16:
            return None
        for native_target in targets:
            target = ports.get(native_target) if isinstance(native_target, str) else None
            if target is not None and target != source:
                links[source, target] = ReportedFlowLink(source=source, target=target)
    return list(links.values()) if links or not raw else None


class GoodWePlus(ReadCloud):
    operating_mode_types = frozenset({"INVERTER"})
    mode_settings_types = frozenset({"INVERTER"})
    version = "0.4.0"
    evidence_ids = ["GOODWE_SEMSPLUS_COMMUNITY_001"]
    per_poll = 5

    def __init__(self, integration, credentials, **kwargs):
        region = integration.get("region")
        if region not in REGIONS:
            raise VendorError("unsupported_data_center")
        if credentials.get("vendor_terms_accepted") is not True:
            raise VendorError("goodwe_terms_confirmation_required")
        if not credentials.get("account") or not credentials.get("password"):
            raise VendorError("credentials_incomplete")
        self.region = region
        # HK login follows the international portal. The read gateway stays HK.
        self.login_host = INTERNATIONAL_LOGIN_HOST if region == "hk" else f"https://{region}-semsplus.goodwe.com"
        self.gateway = f"https://{region}-gateway.semsportal.com"
        self.host = self.login_host
        super().__init__(integration, credentials, http2=region == "hk", **kwargs)
        self.login_client_id = str(uuid.uuid4()) if region == "hk" else None
        self.access_token = None
        self.expires_at = 0
        self.auth_lock = asyncio.Lock()
        self.io_lock = asyncio.Lock()
        self.plant_ids = set()
        self.device_routes = {}
        self.battery_bank_parents = {}
        self.inventory_ready = False
        self.station_metadata = {}
        self.station_operating_statuses = {}
        self.metadata_due = 0
        self.info_cache = {}
        self.curve_cache = {}
        self.allocation_cache = {}
        self.device_chart_catalog_cache = {}
        self.device_chart_cache = {}
        self.device_operation_report_cache = {}
        self.device_chart_lock = asyncio.Lock()
        self.settings_inspection_lock = asyncio.Lock()
        self.settings_read_permit = None
        self.control_history_lock = asyncio.Lock()
        self.alarm_history_lock = asyncio.Lock()
        self.alarm_curve_references = {}

    def validate_response(self, payload):
        from ..vendor_errors import VendorRequestError

        code = str(payload.get("code"))
        if code == "GY0429":
            self.cooldown_until = time.monotonic() + 300
            raise VendorRequestError("vendor_rate_limited", stage="BUSINESS_RESPONSE", vendor_code=code)
        if code not in ("0", "00000"):
            # Unknown business errors are not evidence of token expiry. Do not
            # repeatedly log in or switch regions on an ambiguous error.
            raise VendorRequestError("goodwe_plus_request_rejected", stage="BUSINESS_RESPONSE",
                                     **({"vendor_code": payload["code"]} if "code" in payload else {}))

    async def http(self, path, *args, **kwargs):
        from ..vendor_errors import VendorRequestError
        from .goodwe_control_history import HISTORY

        try:
            return await super().http(path, *args, **kwargs)
        except VendorRequestError as exc:
            operation = ("AUTHENTICATION" if path == LOGIN else
                         "CONTROL_HISTORY" if path == HISTORY else "VENDOR_REQUEST")
            if path == HISTORY and exc.diagnostic.vendor_code == "P0214":
                raise VendorRequestError("vendor_request_missing_parameter",
                    **{**exc.diagnostic.model_dump(), "operation": operation}) from None
            # The current official client requests sign-in for these exact
            # business codes. Do not infer expiry from arbitrary messages/codes,
            # switch regions, or replay this request. A future normal read may
            # establish a new session through the existing authentication owner.
            if path != LOGIN and exc.diagnostic.vendor_code in ("C0602", "C0607", "100002", "A0301"):
                self.invalidate_auth()
                raise VendorRequestError("vendor_session_reauthentication_required",
                    **{**exc.diagnostic.model_dump(), "operation": operation}) from None
            raise exc.contextualized(operation=operation) from None

    def headers(self, session=None):
        session = session or {}
        uid, token = session.get("uid", ""), session.get("token", "")
        stamp = str(int(time.time() * 1000))
        digest = hashlib.sha256(f"{stamp}@{uid}@{token}".encode()).hexdigest()
        signature = base64.b64encode(f"{digest}@{stamp}".encode()).decode()
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": self.login_host,
            "Referer": self.login_host + "/",
            "token": compact({
                "uid": uid, "timestamp": session.get("timestamp", 0), "token": token,
                "client": "semsPlusWeb", "version": "", "language": "en",
                **({"api": self.gateway + PREFIX, "region": self.region} if session else {}),
                **({"uuid": session["uuid"]} if "uuid" in session else {}),
            }).decode(),
            "x-signature": signature,
        }
        if self.login_client_id is not None:
            # Generate local correlation identifiers and identify this client.
            headers.update({
                "Accept": "application/json, text/plain, */*",
                "User-Agent": "SolarOne/0.2",
                "currentLang": "en",
                "neutral": "0",
                "uuid": self.login_client_id,
                "traceparent": f"00-{secrets.token_hex(16)}-{secrets.token_hex(8)}-01",
                "os": f"{platform.system()} {platform.release()} desktop",
                "brand": "SolarOne",
            })
        return headers

    async def authenticate(self):
        async with self.auth_lock:
            if self.access_token and time.monotonic() < self.expires_at:
                return self.access_token
            password = hashlib.md5(self.credentials["password"].encode(), usedforsecurity=False).hexdigest()
            async with self.io_lock:
                self.host = self.login_host
                response = await self.http(LOGIN, compact({
                    "account": self.credentials["account"],
                    "pwd": base64.b64encode(password.encode()).decode(),
                    "agreement": 1,  # Only after explicit user confirmation in the connection form.
                    "isChinese": self.region == "cn", "isLocal": False,
                }), headers=self.headers())
            data = response.get("data")
            if not isinstance(data, dict) or any(
                not isinstance(data.get(k), str) or not data[k] for k in ("uid", "token")
            ):
                raise VendorError("vendor_invalid_token")
            route = response.get("api") or data.get("api")
            if route is not None:
                try:
                    parsed = urlsplit(route)
                    valid = (
                        parsed.scheme == "https"
                        and parsed.hostname == urlsplit(self.gateway).hostname
                        and parsed.port in (None, 443)
                        and not parsed.username and not parsed.password
                        and parsed.path.rstrip("/") in ("/sems", PREFIX)
                        and not parsed.query and not parsed.fragment
                    )
                except (TypeError, ValueError):
                    valid = False
                if not valid:
                    raise VendorError("unrecognized_goodwe_api_route")
            session = {k: data[k] for k in ("uid", "token", "timestamp") if k in data}
            if self.login_client_id is not None and "uuid" in data:
                if data["uuid"] != self.login_client_id:
                    raise VendorError("vendor_invalid_token")
                session["uuid"] = self.login_client_id
            self.access_token = session
            self.expires_at = time.monotonic() + 1800  # local conservative refresh, not vendor TTL
            return self.access_token

    async def read(self, path, *, body=None, params=None):
        # No arbitrary endpoint/URL escape hatch, even for a future caller.
        from .goodwe_alarm_history import CURVE as ALARM_CURVE
        from .goodwe_alarm_history import HISTORY as ALARM_HISTORY
        from .goodwe_alarm_history import consume_permit as consume_alarm_permit
        from .goodwe_control_history import HISTORY, consume_permit
        from .goodwe_operation_report import PATH as OPERATION_REPORT
        from .goodwe_operation_report import authorize_read as authorize_operation_report
        from .goodwe_settings import CACHE, MENU, PARAMETERS, consume_battery_permit
        from .goodwe_settings_catalogue import RELATED, TABS
        from .goodwe_warranty import DETAIL as WARRANTY_DETAIL
        from .goodwe_warranty import consume_permit as consume_warranty_permit
        operation_check, operation_serials = (
            authorize_operation_report(self, body, params) if path == OPERATION_REPORT else (None, ())
        )
        operation_body = compact(body) if operation_check is not None else None
        history_read = path == HISTORY
        history_serial = consume_permit(self, body, params) if history_read else None
        history_body = compact(body) if history_read else None
        warranty_read = path == WARRANTY_DETAIL
        warranty_serial = consume_warranty_permit(self, body, params) if warranty_read else None
        warranty_body = compact(body) if warranty_read else None
        alarm_read = path in (ALARM_HISTORY, ALARM_CURVE)
        alarm_serial, alarm_check = consume_alarm_permit(self, path, body, params) if alarm_read else (None, None)
        alarm_body = compact(body) if alarm_read else None
        battery_settings = consume_battery_permit(self, path, body, params)
        settings_read = path in (MENU, CACHE, PARAMETERS, RELATED, TABS, MODE_READ, SCHEME)
        if settings_read and battery_settings is None:
            permit = self.settings_read_permit
            selection = params if path == SCHEME else body
            if (not isinstance(selection, dict) or type(permit) is not tuple or permit != (path, selection)
                    or (body is not None if path == SCHEME else params is not None)):
                raise VendorError("read_endpoint_not_allowed")
            if path == SCHEME:
                serial = selection.get("sn") if isinstance(selection, dict) else None
                if not isinstance(serial, str) or selection != {"sn": serial}:
                    raise VendorError("read_endpoint_not_allowed")
            if path == MODE_READ:
                serial = body.get("sn") if isinstance(body, dict) else None
                route = self.device_routes.get(serial) if isinstance(serial, str) else None
                configured = getattr(self, "mode_settings_functions", None)
                allowed = body == {"sn": serial, "functionName": [FUNCTION]}
                if (isinstance(configured, tuple) and 1 <= len(configured) <= 17
                        and all(isinstance(name, str) for name in configured)
                        and len(configured) == len(set(configured)) and set(configured) <= FUNCTION_NAMES):
                    allowed = allowed or body == {"sn": serial, "functionName": list(configured)}
                if (not allowed or not route
                        or route[1] not in self.operating_mode_types or route[0] not in self.plant_ids
                        or not self.inventory_ready):
                    raise VendorError("read_endpoint_not_allowed")
            serial = (selection or {}).get("sn")
            route = self.device_routes.get(serial)
            if not route or route[1] != "INVERTER" or route[0] not in self.plant_ids:
                raise VendorError("device_discovery_required")
            # Single-use permit, consumed before any await/auth/network operation.
            self.settings_read_permit = None
        related_device = next((sn for sn in self.device_routes
                               if path == EQUIPMENT + quote(sn, safe="") + "/relatedDevices"), None)
        if related_device is not None:
            station, kind = self.device_routes[related_device]
            if (body is not None or params != {"sn": related_device, "deviceType": kind, "pwId": station}
                    or station not in self.plant_ids):
                raise VendorError("vendor_device_identity_invalid")
        downlink_device = next((sn for sn, (station, kind) in self.device_routes.items()
                                if path == downlink_path(sn, station)), None)
        downlink_context = (self.device_routes, self.plant_ids)
        def check_downlink():
            if downlink_device is None:
                return
            route = self.device_routes.get(downlink_device)
            if (self.device_routes is not downlink_context[0] or self.plant_ids is not downlink_context[1]
                    or route is None or route[1] != 'DONGLE' or route[0] not in self.plant_ids
                    or path != downlink_path(downlink_device, route[0])
                    or body is not None or params is not None):
                raise VendorError('vendor_device_identity_invalid')
        check_downlink()
        detail_routes, detail_plants = self.device_routes, self.plant_ids
        battery_detail = next((sn for sn, (_, kind) in detail_routes.items()
                               if kind == "BAT_SYS" and path == EQUIPMENT + quote(sn, safe="") + "/telecounting"),
                              None)
        detail_route = detail_routes.get(battery_detail)

        def check_battery_detail():
            if battery_detail is None:
                return
            station, kind = detail_route
            if (self.device_routes is not detail_routes or detail_routes.get(battery_detail) != detail_route
                    or self.plant_ids is not detail_plants or station not in detail_plants or body is not None
                    or params != {"deviceType": kind, "pwId": station}):
                raise VendorError("vendor_device_identity_invalid")

        check_battery_detail()
        information_device = next((sn for sn in self.device_routes if path in (
            EQUIPMENT + quote(sn, safe="") + "/information",
            EQUIPMENT + quote(sn, safe="") + "/version/firmware")), None)
        if information_device is not None:
            station, kind = self.device_routes[information_device]
            scope = {"deviceType": kind, "pwId": station}
            if (self.region == "hk" and kind == "DATA_LOGGER" and path.endswith("/information")
                    and params == {**scope, "metrics": "updateTime"}):
                scope["metrics"] = "updateTime"
            if body is not None or params != scope or station not in self.plant_ids:
                raise VendorError("vendor_device_identity_invalid")
        if path in (FLOW, STATISTICS, STATION_INFO, POWER_CURVE, ALLOCATION, TARIFF_CURVE):
            scope = (body or params or {}).get("stationId")
            if scope not in self.plant_ids:
                raise VendorError("station_discovery_required")
        chart_device = next((sn for sn in self.device_routes if path in (
            EQUIPMENT + quote(sn, safe="") + "/getMetricConfig",
            EQUIPMENT + quote(sn, safe="") + "/work-status-chart",
            PREFIX + "/sems-plant/api/portal/equipments/" + quote(sn, safe="") + "/timeSeriesData")), None)
        if chart_device is not None:
            station, kind = self.device_routes[chart_device]
            values = body if body is not None else params or {}
            if path.endswith("/work-status-chart") and (body is not None or kind != "INVERTER" or self.region != "hk"):
                raise VendorError("read_endpoint_not_allowed")
            status_read = path.endswith("/work-status-chart") and body is None
            if ((not status_read and (values.get("sn") != chart_device or values.get("deviceType") != kind))
                    or values.get("stationId", values.get("pwId")) != station
                    or station not in self.plant_ids):
                raise VendorError("vendor_device_identity_invalid")
        if operation_check is None and not alarm_read and not warranty_read and not history_read and not settings_read and downlink_device is None and chart_device is None and information_device is None and path not in (STATIONS, STATION_PAGE, STATION_INFO, POWER_CURVE, DEVICES, FLOW, STATISTICS, ALLOCATION, TARIFF_CURVE) and not any(
            path == EQUIPMENT + quote(sn, safe="") + "/" + suffix
            for sn in self.device_routes for suffix in ("telemetry", "telecounting", "relatedDevices")
        ):
            raise VendorError("read_endpoint_not_allowed")
        token = await self.authenticate()
        async with self.io_lock:
            check_downlink()
            check_battery_detail()
            if operation_check is not None:
                operation_check()
            if alarm_check is not None:
                alarm_check()
            if battery_settings is not None:
                battery_settings.check()
            self.host = self.gateway
            response = await self.http(
                path, operation_body if operation_check is not None else
                alarm_body if alarm_read else history_body if history_read else warranty_body if warranty_read else
                battery_settings.body if battery_settings is not None else
                compact(body) if body is not None else None,
                params=params, method="POST" if body is not None else "GET", headers=self.headers(token),
                **({"serials": operation_serials} if operation_check is not None else
                   {"serial": alarm_serial} if alarm_read else {"serial": history_serial} if history_read else
                   {"serial": warranty_serial} if warranty_read else
                   {"serial": battery_settings.serial} if battery_settings is not None else
                   {"serial": battery_detail} if battery_detail is not None else {}),
            )
        check_downlink()
        check_battery_detail()
        if operation_check is not None:
            operation_check()
        if alarm_check is not None:
            alarm_check()
        if battery_settings is not None:
            battery_settings.check()
        # The authorized hk trial observed code=00000 with data OMITTED on
        # logger/battery-bank telemetry. Scope that exception to the discovered
        # kind and endpoint; missing station/inverter data remains malformed.
        empty_telemetry = any(
            kind in ("DATA_LOGGER", "BATTERY_BANK")
            and path == EQUIPMENT + quote(sn, safe="") + "/telemetry"
            for sn, (_, kind) in self.device_routes.items()
        )
        if "data" not in response and not empty_telemetry:
            raise VendorError("vendor_invalid_list")
        return response.get("data")

    async def send(self, call, *, before_send=None):
        """Single guarded dispatch; an envelope success is not device success.

No production intent compiler can reach this path yet. Do not invent an order
ID, poll a guessed endpoint, retry a write or promote an echoed request value.
"""
        from ..dispatch_attempt import declare_before_dispatch
        from .goodwe_control import control_call_snapshot

        declare_before_dispatch()
        if not callable(before_send):
            raise VendorError("control_authority_guard_required")
        snapshot = control_call_snapshot(call)
        serial, plant = snapshot.body["sn"], snapshot.body["plantId"]
        route = (plant, "INVERTER")
        encoded = compact(snapshot.body)

        def check():
            before_send()
            if (not self.inventory_ready or plant not in self.plant_ids
                    or self.device_routes.get(serial) != route):
                raise VendorError("control_device_binding_changed")

        async def dispatch():
            token = await self.authenticate()
            async with self.io_lock:
                check()
                self.host = self.gateway
                await self.http(snapshot.path, encoded, headers=self.headers(token), serial=serial,
                                _control_dispatch=True)
            # The inspected setter offers no documented durable command result.
            # Even a response containing an unverified orderId stays unknown.
            raise VendorError("vendor_missing_order_outcome_unknown")

        return await guarded_call(check, dispatch)

    async def refresh_station_metadata(self):
        """Bounded portal inventory read; only retain stations already in discovery.

        Pinned MIT community station_list schema and authorized hk observation
        2026-10-10: timeZone is explicitly UTC+07:00, not gateway/server time.
        Optional metadata rejection must not hide otherwise available flow.
        """
        if time.monotonic() < self.metadata_due:
            return
        plants = self.plant_ids
        staged, operating_statuses, seen = {}, {}, set()
        try:
            for page in range(1, 21):
                data = await self.read(STATION_PAGE, body={"current": page, "size": 50})
                if not isinstance(data, dict):
                    raise VendorError("vendor_invalid_list")
                rows = records(data.get("dataList"))
                if len(rows) > 50:
                    raise VendorError("vendor_invalid_list")
                if self.plant_ids is not plants:
                    return
                received = utcnow()
                for row in rows:
                    key = identifier(row.get("id"))
                    if key in seen:
                        raise VendorError("vendor_invalid_list")
                    seen.add(key)
                    if key in self.plant_ids:
                        staged[key] = row
                        raw_status = row.get("status")
                        if self.region == "hk" and type(raw_status) is int and raw_status in STATION_OPERATING_STATES:
                            operating_statuses[key] = StationOperatingStatus(
                                state=STATION_OPERATING_STATES[raw_status],
                                received_at=received.isoformat(),
                                receipt_valid_until=(received + timedelta(seconds=STATION_METADATA_TTL)).isoformat(),
                            )
                if len(rows) < 50:
                    self.station_metadata = staged
                    self.station_operating_statuses = operating_statuses
                    self.metadata_due = time.monotonic() + STATION_METADATA_TTL
                    return
            raise VendorError("vendor_invalid_list")
        except VendorError as exc:
            if str(exc) not in ("vendor_invalid_list", "goodwe_plus_request_rejected"):
                raise
            self.station_metadata = {}
            self.station_operating_statuses = {}
            self.metadata_due = time.monotonic() + STATION_METADATA_TTL

    async def station_history(self, station_id: str, day: str) -> StationHistoryReport:
        from .goodwe_station_history import station_history
        return await station_history(self, station_id, day)

    async def read_station_trend(self, station_id, start, end):
        from .goodwe_station_history import station_history
        return await station_history(self, station_id, None, trend_window=(start, end))

    def station_read_inverters(self, method: str, station_id: str) -> set[str] | None:
        """Return the discovered inverter serials used to fence the requested read."""
        if (method not in ("read_station_trend", "read_station_open_alarms", "read_station_open_alarms_window",
                           "station_overview_report", "station_power_report")
                or not self.inventory_ready
                or type(station_id) is not str or station_id not in self.plant_ids):
            return None
        serials = {serial for serial, route in self.device_routes.items() if route == (station_id, "INVERTER")}
        if method == "read_station_trend":
            return serials or None
        if method in ("station_overview_report", "station_power_report"):
            return serials if self.region == "hk" and serials else None

        from .goodwe_alarm_history import valid_alarm_serial
        maximum = 2 if method == "read_station_open_alarms_window" else 1
        if self.region == "hk" and 1 <= len(serials) <= maximum and all(valid_alarm_serial(serial) for serial in serials):
            return serials
        return None

    async def read_station_open_alarms_window(self, station_id, window):
        from ..vendor_alarm_history import StationOpenAlarmCount

        method = "read_station_open_alarms_window"
        serials = self.station_read_inverters(method, station_id)
        if not serials:
            raise VendorError("station_alarms_unavailable")

        routes, plants = self.device_routes, self.plant_ids
        total = 0
        for serial in sorted(serials):
            total += await self.vendor_open_alarm_count(serial, start_day=window.start_day, end_day=window.end_day)
            if (self.device_routes is not routes or self.plant_ids is not plants
                    or self.station_read_inverters(method, station_id) != serials):
                raise VendorError("vendor_device_identity_invalid")
        return StationOpenAlarmCount(station_id=station_id, coverage="inverter_calendar_window",
                                     count=total, inverter_count=len(serials), window=window)

    async def station_tariffs(self, station_id: str, day: str):
        from .goodwe_station_history import station_history
        return await station_history(self, station_id, day, tariffs=True)

    def supports_station_energy_period(self):
        return self.region == "hk"

    async def station_energy_period(self, station_id, period, source_timezone, _serials):
        if not self.supports_station_energy_period() or station_id not in self.plant_ids:
            raise VendorError("station_energy_period_unavailable")
        data = await self.read(STATISTICS, body={
            "stationId": station_id, "isReport": False, "items": list(ENERGY_ITEMS),
            "dimension": "day", "startTime": period.start_day + " 00:00:00",
            "endTime": period.end_day + " 23:59:59",
        })
        return StationEnergyReport(**period.model_dump(), station_id=station_id,
            source_timezone=source_timezone, daily_energy=energy_rows(data, period.start_day, period.end_day))

    async def station_overview_report(self, station_id):
        if not self.station_read_inverters("station_overview_report", station_id):
            raise VendorError("vendor_station_report_unavailable")
        return await self.station_report(station_id)

    async def station_info(self, station_id):
        cached = self.info_cache.get(station_id)
        if cached is None or time.monotonic() >= cached[0]:
            try:
                info = await self.read(STATION_INFO, body={}, params={"stationId": station_id})
                if not isinstance(info, dict) or info.get("stationId") != station_id:
                    raise VendorError("vendor_invalid_list")
            except VendorError as exc:
                if str(exc) not in ("vendor_invalid_list", "goodwe_plus_request_rejected"):
                    raise
                info = {}
            cached = (time.monotonic() + 900, info)
            self.info_cache[station_id] = cached
        return cached[1]

    async def station_power_report(self, station_id):
        if station_id not in self.plant_ids:
            raise VendorError("station_discovery_required")
        plants, routes = self.plant_ids, self.device_routes
        flow = await self.read(FLOW, params={"stationId": station_id})
        if plants is not self.plant_ids or routes is not self.device_routes:
            raise VendorError("discovery_context_changed")
        if not isinstance(flow, dict) or flow.get("id", station_id) != station_id:
            raise VendorError("vendor_invalid_station_flow")
        power = {}
        for native, key, scale in (("pSystem", "pv_w", 1000), ("pConsum", "load_w", 1000),
                                   ("pBat", "battery_w", -1000), ("pGrid", "grid_w", -1000),
                                   ("soc", "battery_soc", 1)):
            val = reported_number(flow.get(native), nonnegative=key in ("pv_w", "load_w", "battery_soc"))
            if val is not None and (key != "battery_soc" or val <= 100) and math.isfinite(val * scale):
                power[key] = val * scale
        stamp = flow.get("refreshTime")
        clock = station_clock(stamp)
        info = await self.station_info(station_id)
        if plants is not self.plant_ids or routes is not self.device_routes:
            raise VendorError("discovery_context_changed")
        zone = info.get("timeZone")
        report = StationReport(station_id=station_id, source_clock=stamp if clock else None,
                               source_timezone=zone if isinstance(zone, str) and len(zone) <= 100 else None,
                               power=power, power_origin="STATION_LATEST", daily_energy_status="UNAVAILABLE",
                               flow_links=station_flow_links(flow.get("flows")) if self.region == "hk" else None,
                               evidence_ids=["GOODWE_SEMSPLUS_STATION_001", "GOODWE_SEMSPLUS_HK_HISTORY_20261010"])
        if report.flow_links is not None:
            report.evidence_ids.append("GOODWE_SEMSPLUS_HK_FLOW_LINKS_20261119")
        return report

    async def station_report(self, station_id, *, current: StationReport | None = None):
        """Build calendar views around the station's own instantaneous flow."""
        if station_id not in self.plant_ids:
            raise VendorError("station_discovery_required")
        await self.refresh_station_metadata()
        if current is not None and current.station_id != station_id:
            raise VendorError("vendor_invalid_station_flow")
        report = current.model_copy(deep=True) if current else await self.station_power_report(station_id)
        stamp = report.source_clock
        clock = station_clock(stamp)
        operating_status = self.station_operating_statuses.get(station_id)
        if operating_status is not None:
            report.operating_status = operating_status
            report.evidence_ids.append(STATION_STATUS_EVIDENCE)
        meta = self.station_metadata.get(station_id, {})
        info = await self.station_info(station_id)
        meta = {**meta, **info}
        zone, address = meta.get("timeZone"), meta.get("googleAddress")
        report.source_timezone = zone if isinstance(zone, str) and len(zone) <= 100 else None
        report.station_address = address if isinstance(address, str) and len(address) <= 1000 else None
        report.installed_kw = reported_number(meta.get("installedPower"), nonnegative=True)
        report.pv_capacity_kw = reported_number(meta.get("pvInstallP"), nonnegative=True)
        if report.pv_capacity_kw is None:
            report.pv_capacity_kw = reported_number(meta.get("pvCapacity"), nonnegative=True)
        report.battery_capacity_kwh = reported_number(meta.get("batteryCapacity"), nonnegative=True)
        latitude, longitude = reported_number(meta.get("latitude")), reported_number(meta.get("longitude"))
        if latitude is not None and longitude is not None and -90 <= latitude <= 90 and -180 <= longitude <= 180:
            report.latitude, report.longitude = latitude, longitude
        # GOODWE_SEMSPLUS_HK_HISTORY_20261010 qualifies the explicit zone from
        # this station's basic-info response. The flow clock still dates instantaneous power.
        calendar_zone = (monitoring_zone(report.source_timezone) if self.region == "hk"
                         and info.get("stationId") == station_id and "timeZone" in info else None)
        calendar_day = utcnow().astimezone(calendar_zone).date() if calendar_zone is not None else None
        if calendar_day is None and clock is None:
            report.unavailable_periods = ["today", "month", "year"]
            return report
        report.calendar_day = calendar_day.isoformat() if calendar_day is not None else None
        end = report.calendar_day or clock.date().isoformat()
        timespan = reported_number(meta.get("timespan"))
        curve_offset_matches = False
        if timespan is not None and -14 <= timespan <= 14:
            if calendar_day is not None:
                from .goodwe_station_history import constant_day_offset

                try:
                    constant_day_offset(calendar_day, calendar_zone, -timespan * 3600)
                except VendorError:
                    pass
                else:
                    curve_offset_matches = True
            elif (instant := monitoring_instant(stamp, report.source_timezone)) is not None:
                offset_hours = (clock.replace(tzinfo=None) - instant.replace(tzinfo=None)).total_seconds() / 3600
                curve_offset_matches = abs(offset_hours + timespan) < 0.001
        if curve_offset_matches:
            phases = advertised_phase_items(meta)
            signature = (report.source_timezone, timespan, tuple(phases))
            curve = self.curve_cache.get(station_id)
            if curve is None or curve[1] != end or curve[5] != signature or time.monotonic() >= curve[0]:
                try:
                    raw = await self.read(POWER_CURVE, body={"stationId": station_id,
                        "items": [*POWER_ITEMS, *phases], "timeScale": 1, "timeZone": timespan,
                        "startTime": end + " 00:00:00", "endTime": end + " 23:59:59"})
                    points, phase_status = station_power_curves(raw, end, report.source_timezone, phases)
                    curve = (time.monotonic() + 300, end, points, "REPORTED" if points else "EMPTY",
                             phase_status, signature)
                except VendorError as exc:
                    if str(exc) not in ("vendor_invalid_power_curve", "vendor_invalid_statistics",
                                        "vendor_invalid_list", "goodwe_plus_request_rejected"):
                        raise
                    curve = (time.monotonic() + 300, end, [], "UNAVAILABLE", "UNAVAILABLE", signature)
                self.curve_cache[station_id] = curve
            report.power_curve = [ReportedPowerPoint.model_validate(p) for p in curve[2]]
            report.power_curve_status = curve[3]
            report.phase_curve_status = curve[4]
        for period, dimension, start in (("today", "day", end), ("month", "month", end[:8] + "01"),
                                         ("year", "year", end[:5] + "01-01")):
            try:
                data = await self.read(STATISTICS, body={
                    "stationId": station_id, "isReport": False, "items": list(ENERGY_ITEMS) + distribution_items(meta),
                    "dimension": dimension, "startTime": start + " 00:00:00", "endTime": end + " 23:59:59",
                })
                energy = period_energy(data, start, end, dimension)
                allocation_items = advertised_allocation_items(meta)
                if allocation_items:
                    cache_key = (station_id, period)
                    signature = (start, end, tuple(allocation_items))
                    cached_allocation = self.allocation_cache.get(cache_key)
                    if cached_allocation is None or cached_allocation[0] <= time.monotonic() or cached_allocation[1] != signature:
                        try:
                            allocation = await self.read(ALLOCATION, body={
                                "stationId": station_id, "items": allocation_items, "dimension": dimension,
                                "startTime": start + " 00:00:00", "endTime": end + " 23:59:59"})
                            parsed = parse_energy_allocation(allocation, items=allocation_items)
                        except VendorError as exc:
                            if str(exc) not in ("vendor_invalid_list", "goodwe_plus_request_rejected"):
                                raise
                            parsed = EnergyAllocation(status="UNAVAILABLE")
                        cached_allocation = (time.monotonic() + 300, signature, parsed)
                        self.allocation_cache[cache_key] = cached_allocation
                    energy.allocation = cached_allocation[2]
                if (any(getattr(energy, key) is not None for key in ENERGY_ITEMS.values())
                        or (energy.distribution is not None and any(split.status == "REPORTED" for split in
                            (energy.distribution.ac_generation, energy.distribution.consumption)))
                        or (energy.allocation is not None and energy.allocation.status == "REPORTED")):
                    report.periods[period] = energy
                else:
                    report.unavailable_periods.append(period)
            except VendorError as exc:
                if str(exc) not in ("vendor_invalid_statistics", "vendor_invalid_list", "goodwe_plus_request_rejected"):
                    raise  # quota/auth/network failures must stop further requests
                report.unavailable_periods.append(period)
        try:
            start = end[:8] + "01"
            daily = await self.read(STATISTICS, body={
                "stationId": station_id, "isReport": False, "items": list(ENERGY_ITEMS),
                "dimension": "day", "startTime": start + " 00:00:00", "endTime": end + " 23:59:59",
            })
            report.daily_energy = energy_rows(daily, start, end)
            report.daily_energy_status = "REPORTED" if any(
                getattr(row, key) is not None for row in report.daily_energy for key in ENERGY_ITEMS.values()
            ) else "EMPTY"
        except VendorError as exc:
            if str(exc) not in ("vendor_invalid_statistics", "vendor_invalid_list", "goodwe_plus_request_rejected"):
                raise
        return report

    async def stations(self):
        self.inventory_ready = False
        self.plant_ids = set()
        self.device_routes = {}
        self.battery_bank_parents = {}
        self.station_metadata = {}
        self.station_operating_statuses = {}
        self.metadata_due = 0
        self.info_cache = {}
        self.curve_cache = {}
        self.allocation_cache = {}
        self.device_chart_catalog_cache = {}
        self.device_chart_cache = {}
        self.device_operation_report_cache = {}
        result, seen = [], set()
        for page in range(1, 21):
            data = await self.read(STATIONS, body={"pageIndex": page, "pageSize": 50})
            if not isinstance(data, dict):
                raise VendorError("vendor_invalid_list")
            rows = records(data.get("dataList"))
            if len(rows) > 50:
                raise VendorError("vendor_invalid_pagination")
            for row in rows:
                id = identifier(row.get("id"))
                if id in seen:
                    raise VendorError("vendor_duplicate_station")
                seen.add(id)
                result.append({"id": id, "name": row.get("stationName") or row.get("name") or id})
            if len(rows) < 50:
                self.plant_ids = seen
                return result
        raise VendorError("vendor_inventory_limit_exceeded")

    async def devices(self, station_id):
        if station_id not in self.plant_ids:
            raise VendorError("station_discovery_required")
        self.device_chart_catalog_cache.clear()
        self.device_operation_report_cache.clear()
        self.device_chart_cache.clear()
        # Build a complete temporary inventory; never retain a half-discovered tree.
        routes = {k: v for k, v in self.device_routes.items() if v[0] != station_id}
        data = await self.read(DEVICES, params={"stationId": station_id})
        if not isinstance(data, dict):
            raise VendorError("vendor_invalid_list")
        result, by_serial = [], {}
        for group in records(data.get("deviceDetailList")):
            kind = identifier(group.get("deviceType"))
            for status in records(group.get("statusDetailList")):
                detail = status.get("detailMap")
                if not isinstance(detail, dict):
                    raise VendorError("vendor_invalid_list")
                for serial, row in detail.items():
                    identifier(serial)
                    if not isinstance(row, dict) or row.get("sn", serial) != serial:
                        raise VendorError("vendor_device_identity_invalid")
                    if serial in by_serial or serial in routes:
                        raise VendorError("ambiguous_device_site_binding")
                    if len(by_serial) >= 200:
                        raise VendorError("vendor_inventory_limit_exceeded")
                    routes[serial] = (station_id, kind)
                    name = row.get("name")
                    entry = {
                        "deviceSn": serial, "deviceType": kind, "model": row.get("model"),
                        "connectStatus": None, "collectionTime": None, "native": row,
                        "reportedName": name if reported_name_text(name) else None,
                    }
                    result.append(entry)
                    by_serial[serial] = entry
        previous_routes = self.device_routes
        self.device_routes = routes
        bank_parents = {bank: parent for bank, parent in self.battery_bank_parents.items() if bank in routes}
        linked,ports,relation_parents = set(),set(),{}
        def attach(children,parent,depth=0,evidence='GOODWE_RELATED_EQUIPMENT_20261025',merge=False):
            if depth > 3:
                raise VendorError('vendor_relationship_invalid')
            for child in records(children):
                serial,kind=identifier(child.get('sn')),identifier(child.get('type'))
                already=serial in linked
                if serial == parent or (already and (not merge or relation_parents.get(serial) != parent)):
                    raise VendorError('vendor_relationship_invalid')
                cursor=parent
                while True:
                    if cursor == serial:
                        raise VendorError('vendor_relationship_invalid')
                    if cursor not in relation_parents:
                        break
                    cursor=relation_parents[cursor]
                relation_parents[serial]=parent
                linked.add(serial)
                raw_port=child.get('no')
                port=str(int(raw_port)) if (type(raw_port) is int or isinstance(raw_port,str) and 0<len(raw_port)<=2 and raw_port.isascii() and raw_port.isdigit()) and 0<=int(raw_port)<=63 else None
                if port is not None:
                    key=(parent,port)
                    if key in ports and not already:
                        raise VendorError('vendor_relationship_invalid')
                    ports.add(key)
                if serial in routes and routes[serial] != (station_id,kind):
                    raise VendorError('ambiguous_device_site_binding')
                existing=by_serial.get(serial)
                if existing is None:
                    if len(result)>=200:
                        raise VendorError('vendor_inventory_limit_exceeded')
                    routes[serial]=(station_id,kind)
                    # Discovery retains identity only, not transient SOC/power.
                    existing={'deviceSn':serial,'deviceType':kind,'model':None,'connectStatus':None,
                              'collectionTime':None,'native':{'sn':serial,'type':kind}}
                    result.append(existing)
                    by_serial[serial] = existing
                if already:
                    if port is not None and existing['reportedRelationship']['port'] != port:
                        raise VendorError('vendor_relationship_invalid')
                else:
                    existing['parentDeviceSn']=parent
                    existing['reportedRelationship']={'parent_serial':parent,'port':port,
                        'evidence_ids':[evidence]}
                if child.get('relatedDevices') is not None:
                    attach(child['relatedDevices'],serial,depth+1,evidence,merge)
        try:
            # Related batteries may not be present in the station inventory.
            # Read only the explicit relationship returned for discovered inverters.
            for inverter in list(result):
                if inverter["deviceType"] != "INVERTER":
                    continue
                parent = inverter["deviceSn"]
                related = await self.read(
                    EQUIPMENT + quote(parent, safe="") + "/relatedDevices",
                    params={"sn": parent, "deviceType": "INVERTER", "pwId": station_id},
                )
                attach(related,parent)
                bank_parents.update((child["sn"], parent) for child in related if child["type"] == "BATTERY_BANK")
            # DONGLE has its own official downlinked endpoint. DATA_LOGGER,
            # aliases and same-station membership do not substitute for it.
            for logger in list(result):
                if logger['deviceType'] != 'DONGLE':
                    continue
                parent=logger['deviceSn']
                payload=await self.read(downlink_path(parent,station_id))
                attach(downlinks(payload),parent,evidence=DOWNLINK_EVIDENCE,merge=True)
        except BaseException:
            self.device_routes = previous_routes
            raise
        self.battery_bank_parents = bank_parents
        for row in result:
            if row['deviceType'] in ('BAT_SYS', 'BATTERY_BANK'):
                row['configurationOnParent'] = True
        return result

    async def vendor_control_history(self, serial, page):
        from .goodwe_control_history import history
        async with self.control_history_lock:
            return await history(self, serial, page)

    async def vendor_alarm_history(self, serial, query):
        from .goodwe_alarm_history import history
        return await history(self, serial, query)

    async def vendor_open_alarm_count(self, serial: str, *, start_day: str, end_day: str) -> int:
        from .goodwe_alarm_history import open_count
        return await open_count(self, serial, start_day=start_day, end_day=end_day)

    async def vendor_alarm_curve(self, serial, query):
        from .goodwe_alarm_history import curve
        return await curve(self, serial, query)

    async def inverter_wiring_status(self, serial: str) -> InverterWiringStatus:
        if self.region != "hk":
            raise VendorError("adapter_feature_not_implemented")
        if type(serial) is not str or not 0 < len(serial) <= 200 or serial != serial.strip() or not serial.isprintable():
            raise VendorError("device_discovery_required")
        routes, plants, client = self.device_routes, self.plant_ids, self.client
        route = routes.get(serial)
        if not self.inventory_ready or not route or route[1] != "INVERTER" or route[0] not in plants:
            raise VendorError("device_discovery_required")
        credentials, integration, gateway = self.credentials, self.integration, self.gateway

        def check():
            if (not self.inventory_ready or self.device_routes is not routes or self.plant_ids is not plants
                    or routes.get(serial) is not route or route[0] not in plants
                    or self.credentials is not credentials or self.integration is not integration
                    or self.region != "hk" or self.gateway != gateway):
                raise VendorError("vendor_device_identity_invalid")
            if self.client is not client or client.follow_redirects:
                raise VendorError("read_endpoint_not_allowed")

        async def read():
            token = await self.authenticate()
            async with self.io_lock:
                check()
                self.host = gateway
                response = await self.http(INVERTER_WIRING, compact({
                    "inverterSN": serial, "status": "0", "pageIndex": 1, "pageSize": 10,
                }), headers=self.headers(token), serial=serial)
            data = response.get("data")
            if (type(data) is not dict or type(data.get("total")) is not int
                    or not 0 <= data["total"] <= 10 or type(data.get("list")) is not list
                    or len(data["list"]) != data["total"]):
                raise VendorError("vendor_invalid_inverter_wiring_status")
            matches = [row for row in data["list"] if type(row) is dict and row.get("inverterSN") == serial]
            if len(matches) > 1 or (data["list"] and not matches):
                raise VendorError("vendor_device_identity_invalid")
            if not matches:
                return InverterWiringStatus(serial=serial, state="NOT_LISTED")
            raw = matches[0].get("status")
            state = "NOT_CONFIGURED" if type(raw) is int and raw == 0 else "UNRECOGNIZED"
            return InverterWiringStatus(serial=serial, state=state)

        return await guarded_read(check, read)

    async def station_saved_reports(self, serial: str, page: int) -> SavedVendorReportPage:
        """Single-station read from GOODWE_SEMSPLUS_HK_SAVED_REPORTS_20261111."""
        from pydantic import ValidationError

        if self.region != "hk":
            raise VendorError("adapter_feature_not_implemented")
        routes, plants, client = self.device_routes, self.plant_ids, self.client
        route = routes.get(serial)
        if (type(page) is not int or not 1 <= page <= 50 or not self.inventory_ready
                or not route or route[1] != "INVERTER" or route[0] not in plants):
            raise VendorError("device_discovery_required")
        credentials, integration, gateway = self.credentials, self.integration, self.gateway

        def check():
            if (not self.inventory_ready or self.device_routes is not routes or self.plant_ids is not plants
                    or routes.get(serial) is not route or route[0] not in plants
                    or self.credentials is not credentials or self.integration is not integration
                    or self.region != "hk" or self.gateway != gateway):
                raise VendorError("vendor_device_identity_invalid")
            if self.client is not client or client.follow_redirects:
                raise VendorError("read_endpoint_not_allowed")

        async def read():
            token = await self.authenticate()
            async with self.io_lock:
                check()
                self.host = gateway
                reply = await self.http("/sems/sems-report/api/report/records",
                    compact({"currentPage": page, "pageSize": 15}), headers=self.headers(token), serial=serial)
            data = reply.get("data")
            if (type(data) is not dict or type(data.get("dataList")) is not list or len(data["dataList"]) > 15
                    or type(data.get("current")) is not int or data["current"] != page
                    or type(data.get("total")) is not int or not 0 <= data["total"] <= 100000):
                raise VendorError("vendor_invalid_saved_reports")
            reports = []
            for row in data["dataList"]:
                if type(row) is not dict:
                    raise VendorError("vendor_invalid_saved_reports")
                if row.get("stationIds") != [route[0]] or row.get("reportCategorize") != "STATION":
                    continue
                url = None
                raw_url = row.get("reportPath")
                if row.get("status") == "COMPLETED" and isinstance(raw_url, str):
                    try:
                        parts = urlsplit(raw_url)
                        if (parts.scheme == "https" and parts.hostname == "oversea-gops-hk.oss-cn-hongkong.aliyuncs.com"
                                and parts.port in (None, 443) and not parts.username and not parts.password
                                and not parts.query and not parts.fragment and parts.path.endswith(".xlsx")):
                            url = raw_url
                    except ValueError:
                        pass
                reports.append({"name": row.get("reportName"), "created_text": row.get("createTime"),
                    "state": "READY" if url else "RECORDED" if row.get("status") == "NOT_STARTED" else "UNKNOWN",
                    "download_url": url})
            try:
                return SavedVendorReportPage(station_id=route[0], page=page,
                    has_more=page < 50 and page * 15 < data["total"], reports=reports)
            except ValidationError:
                raise VendorError("vendor_invalid_saved_reports") from None

        return await guarded_read(check, read)

    async def device_chart_catalog(self, serial):
        from .goodwe_device_charts import catalog
        async with self.device_chart_lock:
            return await catalog(self, serial)

    async def inspect_configuration(self, serial):
        from .goodwe_settings import inspect
        async with self.settings_inspection_lock:
            try:
                return await inspect(self, serial)
            finally:
                self.settings_read_permit = None

    async def device_information(self, serial):
        from .goodwe_information import information
        async with self.settings_inspection_lock:
            return await information(self, serial)

    async def device_warranty(self, serial):
        from .goodwe_warranty import warranty
        async with self.settings_inspection_lock:
            return await warranty(self, serial)

    async def configuration_catalogue(self, serial):
        from .goodwe_settings_catalogue import catalogue
        async with self.settings_inspection_lock:
            try:
                return await catalogue(self, serial)
            finally:
                self.settings_read_permit = None

    async def operating_mode(self, serial):
        async with self.settings_inspection_lock:
            return await read_mode(self, serial)

    async def mode_settings(self, serial):
        async with self.settings_inspection_lock:
            try:
                return await read_settings(self, serial)
            finally:
                self.settings_read_permit = None
                self.mode_settings_functions = None

    async def request_configuration_read(self, serial):
        from .goodwe_settings import inspect
        async with self.settings_inspection_lock:
            try:
                return await inspect(self, serial, requested=True)
            finally:
                self.settings_read_permit = None

    async def device_chart(self, serial, group, day, period="day"):
        from .goodwe_device_charts import chart
        async with self.device_chart_lock:
            return await chart(self, serial, group, day, period)

    async def device_operation_report(self, serials, day, interval_minutes):
        from .goodwe_operation_report import report
        async with self.device_chart_lock:
            return await report(self, serials, day, interval_minutes)

    @staticmethod
    def points(groups, channel):
        result, seen = [], set()
        for group in records(groups):
            group_id = identifier(group.get("code"))
            for factor in records(group.get("factors")):
                code = identifier(factor.get("code"))
                key = channel + ":" + group_id + ":" + code
                if key in seen:
                    raise VendorError("vendor_duplicate_point")
                seen.add(key)
                value, unit = factor.get("data"), factor.get("unit")
                if value is not None and type(value) not in (str, int, float):
                    raise VendorError("vendor_invalid_measurements")
                point = {"key": key, "value": value, "unit": unit if isinstance(unit, str) else None}
                # Display metadata only; aliases never define canonical semantics.
                for name, label in (("title", factor.get("alias")), ("group", group.get("alias"))):
                    if isinstance(label, str) and label.strip():
                        point[name] = label[:200]
                point["group_id"] = group_id
                result.append(point)
        return result

    async def _fill_battery_details(self, row, params):
        serial = row["deviceSn"]
        data = await self.read(EQUIPMENT + quote(serial, safe="") + "/telecounting", params=params)
        if data is None:
            return
        groups = [group for group in records(data) if group.get("code") == "telecounting_real"]
        if len(groups) != 1:
            return
        points = {point["key"]: point for point in self.points(groups, "telecounting")
                  if point["key"] in BATTERY_DETAIL_FIELDS}
        detail = device_report(serial, list(points.values()), [], counters_available=False)
        for key, field in BATTERY_DETAIL_FIELDS.items():
            value = getattr(detail, field)
            if row["reported"][field] is None and value is not None:
                row["reported"][field] = value
                row["dataList"].append(points[key])
                row["reading_state"] = "NATIVE_RESPONSE"

    async def latest(self, serials):
        from .goodwe_equipment_detail import fill_equipment_details

        result, pending_battery_details = [], []
        pending_banks, pending_loggers = {}, []
        routes = self.device_routes
        banks, plants = self.battery_bank_parents, self.plant_ids
        for serial in serials:
            if serial not in self.device_routes:
                raise VendorError("device_discovery_required")
            plant, kind = self.device_routes[serial]
            params = {"deviceType": kind, "pwId": plant}
            data = await self.read(EQUIPMENT + quote(serial, safe="") + "/telemetry", params=params)
            points = [] if data is None else self.points(data, "telemetry")
            reported, counting = None, None
            if kind == 'INVERTER':
                try:
                    counting = await self.read(EQUIPMENT + quote(serial, safe="") + '/telecounting', params=params)
                    counter_points = self.points(counting, 'telecounting')
                except VendorError as exc:
                    if str(exc) not in ('goodwe_plus_request_rejected', 'vendor_invalid_list'):
                        raise
                    counter_points = []
                reported = device_report(serial, points, counter_points, counters_available=counting is not None)
            elif kind in ('BATTERY','BAT_SYS','BATTERY_SYSTEM','BATTERY_BANK','BATTERY_RACK'):
                battery=device_report(serial,points,[],counters_available=False)
                reported=DeviceReport(serial=serial,battery_soc_pct=battery.battery_soc_pct,
                    battery_power_kw=battery.battery_power_kw,evidence_ids=['GOODWE_RELATED_EQUIPMENT_20261025'])
            elif kind == "SMART_METER":
                # The signed total belongs to the meter's runtime view. It is
                # neither an inverter output nor a commissioned PCC direction.
                total = next((point["value"] for point in points
                              if point["key"] == "telemetry:runtime:totalPac" and point["unit"] == "kW"), None)
                if (active := reported_number(total)) is not None:
                    reported = DeviceReport(serial=serial, meter_ac_kw=active,
                                            evidence_ids=["GOODWE_RELATED_EQUIPMENT_20261025"])
            # Preserve units/factors; no kW -> W or signed-power inference without
            # an accepted profile. Response arrival is NOT the observation time.
            result.append({
                "deviceSn": serial, "deviceState": None, "collectionTime": None,
                "dataList": points,
                "reported": reported.model_dump(mode='json') if reported else None,
                "native_telecounting": counting,
                "reading_state": "NO_VENDOR_TELEMETRY" if not points else "NATIVE_RESPONSE",
                "timestamp_state": "SOURCE_TIME_UNVERIFIED", "native": data,
            })
            if kind == "BAT_SYS" and None in (reported.battery_soc_pct, reported.battery_power_kw):
                pending_battery_details.append((result[-1], params))
            if self.region == "hk" and self.inventory_ready:
                if kind == "BATTERY_BANK" and serial in banks and None in (
                    reported.battery_soc_pct, reported.battery_power_kw
                ):
                    pending_banks.setdefault(banks[serial], []).append(result[-1])
                elif kind == "DATA_LOGGER" and not any(point["value"] is not None for point in points):
                    pending_loggers.append(result[-1])

        # Finish primary reads first so the optional detail cannot starve siblings.
        for row, params in pending_battery_details:
            if self.device_routes is not routes:
                raise VendorError("vendor_device_identity_invalid")
            try:
                await self._fill_battery_details(row, params)
            except VendorError as exc:
                if str(exc) in OPTIONAL_DETAIL_BACKOFF:
                    return result
                if str(exc) not in OPTIONAL_DETAIL_ERRORS:
                    raise
        await fill_equipment_details(self, routes, plants, banks, pending_banks, pending_loggers)
        return result
