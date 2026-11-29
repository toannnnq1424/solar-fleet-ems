"""SVE Monitoring read connector, independently implemented from observed contracts.

The public client's signature is wire encoding, not an authorization grant.
Only the configured Monitoring credentials authenticate; no browser state is used.
Source: SVE_MONITORING_PUBLIC_CLIENT_20261111. Hardware writes are not implemented.
"""

import asyncio
import base64
import json
import re
import time
from dataclasses import dataclass
from datetime import timedelta

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from ..device_information import DeviceInformation, FirmwareObservation, identity_text, reported_name_text
from ..domain import Configuration, Device, VendorError, utcnow
from ..integration import DirectoryInverterCounts, StationLifetimeGeneration
from ..operating_mode import OperatingModeReport
from ..vendor_errors import VendorRequestError
from .cloud import ReadCloud, compact, records
from .sve_normalize import _number, normalize_device, normalize_latest, normalize_station

PREFIX = "/dist/server/api/CodeIgniter/index.php/"
MONITOR = PREFIX + "Senergytec/web/v2/Inverterapi/"
VERSION3 = PREFIX + "version3/v2/Inverterapi/"
SHADOW_SETTINGS = PREFIX + "Aliyuniotapi/iot/getDeviceShadow_v2"
LEGACY_SETTINGS = PREFIX + "v2/operationAes256/getInverterSeting_v2"
SETTINGS_STATUS = {
    SHADOW_SETTINGS: PREFIX + "Aliyuniotapi/iot/getDeviceShadowStatus_v2",
    LEGACY_SETTINGS: PREFIX + "v2/operationAes256/setingStatus_v2",
}
# Display-only subset of the hybrid Remote Setting view. Never sent to a
# device with its own command transport or used as accepted register evidence.
SHADOW_FIELDS = ("2100", "2115", "2117", "2124", "2148", "214C", "1A18")
LOGIN = MONITOR + "UserLogin_v1"
READS = {
    MONITOR + name for name in (
        "GroupList", "GroupDetail", "GroupDetailList", "InverterDetail",
        "InverterDetailInfoNewone", "getHybridFlowgraph", "getHybridCompareData",
        "getPvierrorRealtime", "logsearch", "dayProductionAndConsumptionAreaTime", "yearProductionAndConsumptionArea",
    )
} | {VERSION3 + name for name in (
    "monthProductionAndConsumptionArea", "yearProductionAndConsumptionArea",
)}
MAX_INVENTORY = 1000
SVE_STATION_DIRECTORY_EVIDENCE = "SVE_MONITORING_STATION_DIRECTORY_20261128"


def is_transient_read_error(error: VendorRequestError) -> bool:
    return error.diagnostic.operation == "VENDOR_REQUEST" and (
        str(error) == "vendor_network_outcome_unknown" or error.diagnostic.http_status in (500, 502, 504)
    )


def shadow_settings(fields):
    values = {}
    version = fields.get("1A18")
    mode = fields.get("2100")
    legacy_schedule = version is not None and version < 1047
    modes = {0: "self_use", 1: "priority_export", 3: "backup"}
    if legacy_schedule:
        modes[2] = "tou"
    if mode in modes:
        values["configuredOperatingMode"] = modes[mode]
    if version is not None:
        schedule = (mode == 2 if mode in modes else None) if legacy_schedule else fields.get("214C")
        if schedule in (0, 1):
            values["touAction"] = bool(schedule)
    charging = fields.get("2115")
    if charging in (0, 1):
        values["gridChargeAction"] = bool(charging)
    threshold = fields.get("2124")
    if version is not None and version >= 1049 and threshold in (0, 1):
        values["chargeThresholdMode"] = "voltage" if threshold else "soc"
    if charging == 1:
        soc, voltage = fields.get("2117"), fields.get("2148")
        if threshold == 0 and soc is not None and soc <= 100:
            values["gridChargeEndSocPct"] = soc
        elif threshold == 1 and version is not None and version >= 1049 and voltage is not None:
            values["gridChargeEndVoltageV"] = voltage / 10
    return values


def decode_settings(payload, serial, *, status=False):
    """Decode a cloud snapshot. For a ready status, return None to select the value read."""
    if payload.get("GoodsID", serial) != serial:
        raise VendorError("vendor_device_identity_invalid")
    if status:
        ready = payload.get("status")
        if ready is True:
            return None
        if ready is not False:
            raise VendorError("vendor_invalid_configuration_inspection")
    rows = payload.get("data")
    if rows is None and (status or "data" in payload):
        return {}
    if not isinstance(rows, list) or len(rows) > (200 if status else len(SHADOW_FIELDS)):
        raise VendorError("vendor_invalid_configuration_inspection")
    fields = {}
    for row in rows:
        if not isinstance(row, dict) or len(row) != 1:
            raise VendorError("vendor_invalid_configuration_inspection")
        key, value = next(iter(row.items()))
        if status and key not in SHADOW_FIELDS:
            continue
        if key not in SHADOW_FIELDS or key in fields:
            raise VendorError("vendor_invalid_configuration_inspection")
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,5}", value):
            value = int(value)
        fields[key] = value if type(value) is int and 0 <= value <= 65535 else None
    return shadow_settings(fields)


def settings_endpoint(route):
    if route is None:
        return None
    hybrid = route.inventory.get("isHybrid")
    if not (hybrid is True or type(hybrid) is int and hybrid == 1 or hybrid in ("1", "true")):
        return None
    flag = route.inventory.get("isAliyun")
    if flag is True or type(flag) is int and flag == 1 or flag in ("1", "true"):
        return SHADOW_SETTINGS
    if flag is None or flag is False or type(flag) is int and flag == 0:
        return LEGACY_SETTINGS
    return None


def present_native(row):
    """Shared display vocabulary; native keys/values/provenance stay unchanged."""
    labels = {
        "CurrPac": "power", "TotalDCpower": "dc_input_total_power", "Tntc": "chamber_temperature",
        "EToday": "generated_energy_today", "ETotal": "generated_energy_total", "Htotal": "total_worke_time",
        "SOC": "soc", "SOC2": "soc", "SOH": "soh", "SOH2": "soh", "BMS_temp": "batt_temp",
        "BMS_temp2": "batt_temp", "volt": "volt", "volt2": "volt", "cur": "cur", "cur2": "cur",
        "toPbat": "charging_power", "toPbat2": "charging_power", "fromPbat": "discharging_power",
        "fromPbat2": "discharging_power", "capacity": "battery_capacity_ah", "capacity2": "battery_capacity_ah",
        "Peackpower": "peak_pv_power", "Dailyself_userate": "self_consumption_ratio",
        "Dailyself_sufficiencyrate": "self_sufficiency_ratio",
        "ETDay": "export_energy_today", "ETTotal": "export_energy_total",
        "EFDay": "import_energy_today", "EFTotal": "import_energy_total",
        "ELDay": "consumption_energy_today", "ELTotal": "consumption_energy_total",
        "EPSDay": "consumption_energy_today", "EPSTotal": "consumption_energy_total",
        "GENDay": "generated_energy_today", "GENTotal": "generated_energy_total",
        "coupleDay": "generated_energy_today", "coupleTotal": "generated_energy_total",
        "batChrg": "charge_energy_today", "batDischrg": "discharge_energy_today",
        "Etotal_batChrg": "charge_energy_total", "Etotal_batDischrg": "discharge_energy_total",
        "batChrg2": "charge_energy_today", "batDischrg2": "discharge_energy_today",
        "Etotal_batChrg2": "charge_energy_total", "Etotal_batDischrg2": "discharge_energy_total",
        "bmsChargeVolLimit": "charge_voltage_limit", "bmsChargeCurLimit": "chargecur_limit",
        "bmsDischargeVolLimit": "discharge_voltage_limit", "bmsDishargeCurLimit": "discharge_current_limit",
        "bms2ChargeVolLimit": "charge_voltage_limit", "bms2ChargeCurLimit": "chargecur_limit",
        "bms2DischargeVolLimit": "discharge_voltage_limit", "bms2DishargeCurLimit": "discharge_current_limit",
    }
    for point in row["dataList"]:
        key = point["key"].split(".", 1)[-1]
        point["group"] = "operating_param"
        if key in labels:
            point["title"] = labels[key]
        if key in {"SOC", "SOH", "BMS_temp", "volt", "cur", "toPbat", "fromPbat", "capacity",
                   "batChrg", "batDischrg", "Etotal_batChrg", "Etotal_batDischrg",
                   "bmsChargeVolLimit", "bmsChargeCurLimit", "bmsDischargeVolLimit", "bmsDishargeCurLimit"}:
            point["group"], point["channel"] = "battery_parameters", "BATTERY-1"
        elif key in {"SOC2", "SOH2", "BMS_temp2", "volt2", "cur2", "toPbat2", "fromPbat2", "capacity2",
                     "batChrg2", "batDischrg2", "Etotal_batChrg2", "Etotal_batDischrg2",
                     "bms2ChargeVolLimit", "bms2ChargeCurLimit", "bms2DischargeVolLimit", "bms2DishargeCurLimit"}:
            point["group"], point["channel"] = "battery_parameters", "BATTERY-2"
        if key in ("BMS_Status", "BMS_Status2", "BMS_version", "BMS_version2"):
            point["group"] = "battery_parameters"
            point["channel"] = "BATTERY-2" if key.endswith("2") else "BATTERY-1"
            point["title"] = "status" if key.startswith("BMS_Status") else key
        if key in ("rawl1", "rawl2", "rawl3"):
            point["group"], point["title"] = "grid_parameters", "CT L" + key[-1]
        for prefix, group in (("ET", "grid_parameters"), ("EF", "grid_parameters"),
                              ("EL", "load_parameters"), ("EPS", "backup_parameters"),
                              ("GEN", "generator_parameters"), ("couple", "coupling_parameters")):
            if key in (prefix + "Day", prefix + "Total"):
                point["group"] = group
        frequency = re.fullmatch(r"(grid|load|eps|gen|couple)Fac", key)
        if frequency:
            point["group"] = {"grid": "grid_parameters", "load": "load_parameters", "eps": "backup_parameters",
                              "gen": "generator_parameters", "couple": "coupling_parameters"}[frequency[1]]
            point["title"] = "frequency"
        mppt = re.fullmatch(r"(?:ACDCInfo|data)\.(Vdc|Idc|Pdc)\[([0-9]+)\]", key)
        if mppt:
            point["group"], point["channel"] = "pv_parameters", f"MPPT-{int(mppt[2])+1}"
            point["title"] = {"Vdc": "volt", "Idc": "cur", "Pdc": "power"}[mppt[1]]
        ac = re.fullmatch(r"ACDCInfo\.(Vac|Iac)(?:\[([0-2])\])?", key)
        if ac:
            point["group"], point["title"] = "ac_parameters", {"Vac": "volt", "Iac": "cur"}[ac[1]]
            if ac[2] is not None:
                point["channel"] = "PHASE-" + "ABC"[int(ac[2])]
        if key == "ACDCInfo.Pac[0]":
            point["group"], point["title"] = "ac_parameters", "power"
        phase = re.fullmatch(r"(grid|load|eps|gen|couple)(Vac|Iac|Currpac)(?:\[([0-9]+)\])?", key)
        if phase:
            point["group"] = {"grid": "grid_parameters", "load": "load_parameters", "eps": "backup_parameters",
                              "gen": "generator_parameters", "couple": "coupling_parameters"}[phase[1]]
            point["title"] = {"Vac": "volt", "Iac": "cur", "Currpac": "power"}[phase[2]]
            if phase[3] is not None and int(phase[3]) < 3:
                point["channel"] = "PHASE-" + chr(65 + int(phase[3]))
    return row


def signature(body):
    """Encode reviewed public SVE request grammar without retaining input text."""
    def scalar(value):
        if isinstance(value, list):
            return "Array"
        if type(value) is int or isinstance(value, str):
            return str(value)
        raise VendorError("vendor_invalid_request")

    parts = [key + "=" + scalar(body[key]) for key in sorted(body)
             if body[key] is not None and body[key] != "" and type(body[key]) is not bool]
    plain = ("&".join(parts) + "&05469137076236813460585715952089").encode()
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plain) + padder.finalize()
    encryptor = Cipher(algorithms.AES(b"05469137076236813460585715952089"),
                       modes.CBC(b"5161557162012237")).encryptor()
    return base64.b64encode(encryptor.update(padded) + encryptor.finalize()).decode("ascii")


def external_id(value):
    if type(value) is int and value > 0:
        return str(value)
    if isinstance(value, str) and value.isascii() and value.isdigit() and 0 < len(value) <= 20:
        return value
    raise VendorError("station_identity_invalid")


def serial_text(value):
    if (not isinstance(value, str) or not value.strip() or value != value.strip() or len(value) > 200
            or not all(c.isprintable() for c in value)):
        raise VendorError("vendor_device_identity_invalid")
    return value


@dataclass(frozen=True)
class SVERoute:
    station: str
    timezone: str | None
    inventory: dict


class SVE(ReadCloud):
    version = "0.1.0"
    evidence_ids = ["SVE_MONITORING_UI_20261111", "SVE_MONITORING_PUBLIC_CLIENT_20261111"]
    per_poll = 3
    operating_mode_types = frozenset({"INVERTER"})

    def __init__(self, integration, credentials, **kwargs):
        if integration.get("region", "vn") != "vn":
            raise VendorError("unsupported_data_center")
        if (set(credentials) != {"account", "password"}
                or any(not isinstance(v, str) or not v or len(v) > 4096 for v in credentials.values())):
            raise VendorError("credentials_incomplete")
        self.host = "https://monitoring.sve.vn"
        super().__init__(integration, credentials, **kwargs)
        self.access_token, self.member_id, self.expires_at = None, None, 0
        self.auth_lock = asyncio.Lock()
        self.read_lock = asyncio.Lock()
        self.plants, self.device_routes = {}, {}
        self.inventory_ready = False

    def invalidate_auth(self):
        super().invalidate_auth()
        self.inventory_ready = False

    def validate_response(self, payload):
        # Native list/detail reads have no common success envelope. Reject the
        # error envelope; individual decoders still require their exact shape.
        if payload.get("status") in ("error", "fail", "failed") or payload.get("code") in (401, 403):
            self.invalidate_auth()
            raise VendorError("vendor_auth_or_permission_denied")

    async def authenticate(self):
        async with self.auth_lock:
            if self.access_token and time.monotonic() < self.expires_at:
                return self.access_token
            body = {"MemberID": self.credentials["account"], "Password": self.credentials["password"], "type": "1"}
            try:
                result = await self.http(LOGIN, compact({"sign": signature(body), **body}),
                                         headers={"Content-Type": "application/json"})
            except VendorError as exc:
                if str(exc) == "vendor_auth_or_permission_denied":
                    self.cooldown_until = time.monotonic() + 300
                if isinstance(exc, VendorRequestError):
                    raise exc.contextualized(operation="AUTHENTICATION") from None
                raise
            if result.get("status") != "ok":
                # Do not loop credentials or attempt CAPTCHA handling in a poll.
                self.cooldown_until = time.monotonic() + 300
                raise VendorError("vendor_auth_or_permission_denied")
            token = result.get("token")
            if not isinstance(token, str) or not token or len(token) > 8192 or any(ord(c) < 32 for c in token):
                raise VendorError("vendor_invalid_token")
            member = external_id(result.get("MemberAutoID"))
            if self.member_id is not None and member != self.member_id:
                self.plants, self.device_routes = {}, {}
                self.invalidate_auth()
                self.cooldown_until = time.monotonic() + 300
                raise VendorError("discovery_context_changed")
            self.member_id, self.access_token = member, token
            # Local renewal interval only; the native token has no expiry claim.
            self.expires_at = time.monotonic() + 900
            return token

    async def read(self, path, body, *, serial=None):
        settings_read = False
        if isinstance(serial, str) and (endpoint := settings_endpoint(self.device_routes.get(serial))):
            if path == endpoint or path == SETTINGS_STATUS[endpoint]:
                settings_read = (path, body) == self.settings_request(serial, status=path != endpoint) and (
                    endpoint != SHADOW_SETTINGS or type(body["pageFlage"]) is int
                )
        if path not in READS and not settings_read:
            raise VendorError("read_endpoint_not_allowed")
        token = await self.authenticate()
        return await self.http(path, compact({"sign": signature(body), **body}),
                               headers={"Content-Type": "application/json", "Authorization": token}, serial=serial,
                               accept_array=settings_read and path in SETTINGS_STATUS)

    def settings_request(self, serial, *, status=False):
        path = settings_endpoint(self.route(serial))
        keys = json.dumps(SHADOW_FIELDS, separators=(",", ":"))
        if path == SHADOW_SETTINGS:
            body = {"GoodsID": serial, "pageFlage": 1}
            if not status:
                body["ModbusArr"] = keys
            return SETTINGS_STATUS[path] if status else path, body
        if path == LEGACY_SETTINGS:
            field = "ModbusArr" if status else "Modbus"
            return SETTINGS_STATUS[path] if status else path, {
                "GoodsID": serial, "MemberID": self.credentials["account"], field: keys,
            }
        raise VendorError("configuration_contract_not_commissioned")

    def configuration_groups_for(self, device: Device):
        if device.type != "INVERTER" or not settings_endpoint(self.device_routes.get(device.vendor_id)):
            return ()
        return ("system",)

    async def configuration(self, device: Device, *, group=None):
        if not isinstance(device, Device) or group not in (None, "system") or device.type != "INVERTER":
            raise VendorError("adapter_feature_not_implemented")
        serial = device.vendor_id
        async with self.read_lock:
            route = self.route(serial)
            # The portal checks status first. A pending status may contain a
            # saved snapshot. Read status once, with no polling or device request.
            path, body = self.settings_request(serial, status=True)
            payload = await self.read(path, body, serial=serial)
            self.check_route(serial, route)
            values = decode_settings(payload, serial, status=True)
            if values is None:
                path, body = self.settings_request(serial)
                payload = await self.read(path, body, serial=serial)
                self.check_route(serial, route)
                values = decode_settings(payload, serial)
        # Neither cloud response correlates a device sample or supplies its clock.
        return Configuration(values=values)

    async def stations(self):
        await self.authenticate()
        result = await self.read(MONITOR + "GroupList", {"MemberAutoID": self.member_id, "inputValue": ""})
        rows = records(result.get("AllGroupList"))
        if len(rows) > MAX_INVENTORY:
            raise VendorError("vendor_discovery_incomplete")
        plants, output = {}, []
        received = utcnow()
        for raw in rows:
            key = external_id(raw.get("AutoID"))
            if key in plants:
                raise VendorError("vendor_repeated_or_missing_identity")
            try:
                decoded = normalize_station(raw)
            except (ValueError, TypeError):
                raise VendorError("vendor_invalid_list") from None
            decoded["id"] = key
            plants[key] = dict(raw)
            plants[key].pop("_display_counts", None)
            plants[key].pop("_lifetime_generation", None)
            # The station list renders this cumulative field in Wh.
            total_wh, _ = _number(raw.get("ETotal"))
            if total_wh is not None and total_wh >= 0:
                plants[key]["_lifetime_generation"] = StationLifetimeGeneration(
                    generation_kwh=total_wh / 1000, received_at=received.isoformat(),
                    receipt_valid_until=(received + timedelta(minutes=15)).isoformat(),
                )
            raw_counts = raw.get("InverterStatus")
            if isinstance(raw_counts, dict):
                counts = {}
                for native, state in (("Green", "normal"), ("red", "abnormal"), ("yellow", "standby"), ("gray", "offline")):
                    value = raw_counts.get(native)
                    if type(value) is str and re.fullmatch(r"[0-9]{1,5}", value):
                        value = int(value)
                    if type(value) is int and 0 <= value <= 10000:
                        counts[state] = value
                if counts:
                    plants[key]["_display_counts"] = DirectoryInverterCounts(
                        counts=counts, received_at=received.isoformat(),
                        receipt_valid_until=(received + timedelta(minutes=5)).isoformat(),
                    )
            output.append(decoded)
        self.plants, self.device_routes, self.inventory_ready = plants, {}, False
        return output

    async def devices(self, station_id):
        key = external_id(station_id)
        plants = self.plants
        if key not in plants:
            raise VendorError("station_discovery_required")
        result = await self.read(MONITOR + "GroupDetailList", {"MemberAutoID": self.member_id, "GroupAutoID": key})
        if plants is not self.plants:
            raise VendorError("discovery_context_changed")
        rows = records(result.get("AllInverterList"))
        if len(rows) > MAX_INVENTORY:
            raise VendorError("vendor_discovery_incomplete")
        routes, output = {}, []
        for raw in rows:
            sn = serial_text(raw.get("GoodsID"))
            if sn in routes or sn in self.device_routes and self.device_routes[sn].station != key:
                raise VendorError("vendor_repeated_or_missing_identity")
            try:
                decoded = normalize_device(raw)
                zone = normalize_station({"AutoID": key, "Timezone": raw.get("Timezone")})["regionTimezone"]
            except (ValueError, TypeError):
                raise VendorError("vendor_invalid_list") from None
            routes[sn] = SVERoute(key, zone, dict(raw))
            output.append(decoded)
        self.device_routes = {**{sn: route for sn, route in self.device_routes.items() if route.station != key}, **routes}
        return output

    def route(self, serial):
        serial_text(serial)
        route = self.device_routes.get(serial)
        if route is None or route.station not in self.plants:
            raise VendorError("device_discovery_required")
        return route

    def check_route(self, serial, expected):
        if self.route(serial) is not expected:
            raise VendorError("discovery_context_changed")

    async def device_read(self, serial, endpoint, extra=None, *, version3=False):
        route = self.route(serial)
        body = {"GoodsID": serial, **(extra or {})}
        if endpoint in ("InverterDetail", "InverterDetailInfoNewone", "getHybridFlowgraph"):
            body["MemberAutoID"] = self.member_id
        result = await self.read((VERSION3 if version3 else MONITOR) + endpoint, body, serial=serial)
        self.check_route(serial, route)
        if "GoodsID" in result and result["GoodsID"] != serial:
            raise VendorError("vendor_device_identity_invalid")
        return result

    async def latest(self, serials):
        if len(serials) > self.per_poll or len(set(serials)) != len(serials):
            raise VendorError("vendor_invalid_request")
        output = []
        async with self.read_lock:
            for serial in serials:
                route = self.route(serial)
                sources, failures = {}, {}
                for source, endpoint in (("detail", "InverterDetail"), ("info", "InverterDetailInfoNewone")):
                    try:
                        sources[source] = await self.device_read(serial, endpoint)
                    except VendorRequestError as error:
                        # Only isolate transient measurement failures. Login, auth,
                        # quota and contract failures still abort the read.
                        if not is_transient_read_error(error):
                            raise
                        self.check_route(serial, route)
                        failures[endpoint] = error
                self.check_route(serial, route)
                try:
                    result = normalize_latest(serial, **sources, source_timezone=route.timezone)
                except (ValueError, TypeError):
                    raise VendorError("vendor_invalid_measurements") from None
                if failures:
                    if not any(point["value"] is not None for point in result["dataList"]):
                        raise next(iter(failures.values()))
                    result["nativeMetadata"]["readErrors"] = {
                        endpoint: {"code": str(error), **error.diagnostic.model_dump(mode="json", exclude_none=True)}
                        for endpoint, error in failures.items()
                    }
                output.append(present_native(result))
        return output

    async def device_information(self, serial):
        route = self.route(serial)
        model, name = route.inventory.get("ModelName"), route.inventory.get("GoodsName")
        firmware = [FirmwareObservation(number=i, version=str(value))
                    for i, value in enumerate((route.inventory.get("MDSPVersion"), route.inventory.get("CSBVersion")), 1)
                    if value is not None and identity_text(str(value))]
        return DeviceInformation(serial=serial, reported_model=model if identity_text(model) else None,
                                 reported_name=name if reported_name_text(name) else None,
                                 information_read=True, firmware_read=True, firmware=firmware)

    async def operating_mode(self, serial):
        # The Chart view uses hybridWorkMode with its own enum. The packed
        # Mode field and the Information page's Operatingmode are different.
        async with self.read_lock:
            reading = await self.device_read(serial, "getHybridFlowgraph")
        raw = reading.get("hybridWorkMode")
        modes = {"0": "self_use", "1": "priority_export", "2": "tou",
                 "3": "backup", "4": "battery_discharging"}
        mode = modes.get(str(raw)) if type(raw) in (int, str) else None
        return OperatingModeReport(serial=serial, mode=mode)

    async def device_chart_catalog(self, serial):
        from .sve_charts import catalog
        return catalog(self, serial)

    async def device_chart(self, serial, group, day, period="day"):
        from .sve_charts import chart
        return await chart(self, serial, group, day, period)

    async def device_operation_report(self, serials, day, interval_minutes):
        from .sve_charts import operation_report
        async with self.read_lock:
            return await operation_report(self, serials, day, interval_minutes)

    def supports_station_energy_period(self):
        return True

    async def station_energy_period(self, station_id, period, source_timezone, serials):
        from .sve_charts import station_energy_period
        async with self.read_lock:
            return await station_energy_period(self, station_id, period, source_timezone, serials)

    async def station_report(self, station_id):
        from .sve_charts import station_report
        return await station_report(self, station_id)

    async def station_power_report(self, station_id):
        from .sve_charts import station_power_report
        async with self.read_lock:
            return await station_power_report(self, station_id)

    async def read_station_trend(self, station_id, start, end):
        from .sve_charts import station_trend
        async with self.read_lock:
            return await station_trend(self, station_id, start, end)

    def station_read_inverters(self, method, station_id):
        from .sve_charts import station_routes

        routes = station_routes(self, external_id(station_id))
        if method == "read_station_open_alarms" and len(routes) != 1:
            return None
        return {serial for serial, _ in routes}

    async def vendor_alarm_history(self, serial, query):
        from .sve_alarms import history
        return await history(self, serial, query)

    async def vendor_current_alarms(self, serial):
        from .sve_alarms import current_alarms
        return await current_alarms(self, serial)

    async def read_station_open_alarms(self, station_id, _now):
        from ..vendor_alarm_history import StationOpenAlarmCount
        from .sve_charts import station_routes

        key = external_id(station_id)
        plants = self.plants
        routes = station_routes(self, key)
        if len(routes) != 1:
            raise VendorError("station_alarms_multiple_inverters")
        serial, route = routes[0]
        async with self.read_lock:
            result = await self.vendor_current_alarms(serial)
        if self.plants is not plants or self.route(serial) is not route or result.serial != serial:
            raise VendorError("discovery_context_changed")
        return StationOpenAlarmCount(station_id=key, count=len(result.entries),
                                     coverage="inverter_current", inverter_count=1)
