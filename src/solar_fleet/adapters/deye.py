from __future__ import annotations

import asyncio
import hashlib
import json
import math
import re
import time
from collections import Counter, OrderedDict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any
from urllib.parse import quote

import httpx
from jsonschema import Draft7Validator

from ..budgets import Budgets, LocalRateBudgetExhausted
from ..catalog import data
from ..domain import Ack, Configuration, Device, OrderResult, VendorCall, VendorError, utcnow
from ..integration import (
    BatteryElectricalReadings,
    DeviceEnergyReport,
    DeviceReport,
    ElectricalPhaseReadings,
    InverterElectricalReadings,
    InverterPortReadings,
    ReportedEnergy,
    ReportedPowerPoint,
    StationReport,
)
from ..station_history_contract import (
    StationEnergyReport,
    StationHistoryReport,
    StationTrendPoint,
    StationTrendRead,
)
from ..transport_guard import check_transport_guard
from ..vendor_clock import monitoring_instant, monitoring_zone
from ..vendor_errors import VendorRequestError
from .deye_device_charts import DeviceCharts
from .tou_builder import (
    TouSlotProgramme,
    encode_deye_tou,
)

CONTRACTS = {row["path"]: row for row in data("deye-contract.json")}

# ---------------------------------------------------------------------------
# TTL constants (from batpred/deye_const.py)
# ComponentBase ticks run() every 60s, so DEYE_TTL_LIVE of 1 = "every tick".
# Clocks seeded from storage.age() at startup so cadence survives restart.
# ---------------------------------------------------------------------------
DEYE_TTL_STATIC = 8 * 60 * 60    # station/device discovery — 8 hours
DEYE_TTL_CONFIG = 15 * 60         # config/battery — 15 minutes
DEYE_TTL_LIVE = 60                 # telemetry/energy counters — 1 minute

# DEYE executes one control order at a time per device. A second command sent
# while one is still running is rejected with code "2104004" — means "retry
# shortly", not "rejected", so it is logged as back-pressure rather than failure.
# (Source: batpred/deye_const.py DEYE_BUSY_CODES)
DEYE_BUSY_CODES: frozenset[str] = frozenset({"2104004"})
DEYE_BUSY_MARKERS: tuple[str, ...] = (
    "command concurrent running",
    "concurrent running",
    "order is running",
)

# DEYE does NOT answer an expired/invalid bearer token with HTTP 401 — it
# returns HTTP 200 carrying a body-level failure.  Status-code-only handling
# therefore never triggers a refresh, so the transport also checks the body.
# (Source: batpred/deye_const.py DEYE_AUTH_ERROR_MARKERS)
DEYE_AUTH_ERROR_MARKERS: tuple[str, ...] = (
    "auth invalid token",
    "invalid token",
    "token expired",
    "authentication failed",
    "unauthorized",
)

HOSTS = {
    "eu": "https://eu1-developer.deyecloud.com",
    "am": "https://us1-developer.deyecloud.com",
    "india": "https://india-developer.deyecloud.com",
}
TOKEN_PATH = "/v1.0/account/token"
DYNAMIC_READ_PATH = "/v1.0/strategy/dynamicControl/read"
DYNAMIC_RESULT_PATH = "/v1.0/strategy/dynamicControl/readResult"
# One local budget window plus the usual 30 seconds of result polling.
REQUESTED_CONFIGURATION_TIMEOUT_SECONDS = 90
STATION_LATEST_EVIDENCE = "DEYE_STATION_LATEST_20261128"
STATION_DAILY_EVIDENCE = "DEYE_STATION_DAILY_GENERATION_20261129"
STATION_POWER_EVIDENCE = "DEYE_STATION_POWER_OPENAPI_20261129"
STATION_POWER_CACHE_SECONDS = 45
MAX_STATION_POWER_READS = 16
STATION_READ_BUDGET_BLOCKED = frozenset({
    "local_rate_budget_exhausted", "vendor_rate_limited", "vendor_backoff_active",
})
STATION_READ_RETRYABLE = STATION_READ_BUDGET_BLOCKED | {"vendor_network_outcome_unknown"}
DEVICE_AC_EVIDENCE = "DEYE_INVERTER_AC_TOTAL_20261129"
DEVICE_MONITORING_EVIDENCE = "DEYE_INVERTER_UPS_COUNTERS_20261129"
DEVICE_ENERGY_EVIDENCE = "DEYE_INVERTER_ENERGY_COUNTERS_20261129"
DEVICE_SOC_EVIDENCE = "DEYE_INVERTER_SOC_FIELDS_20261129"
DEVICE_ELECTRICAL_EVIDENCE = "DEYE_INVERTER_ELECTRICAL_20261129"
INVERTER_ENERGY_FIELDS = {
    "today": {
        "generation_kwh": "PVDailyPowerGenerationActive",
        "active_production_kwh": "DailyActiveProduction",
        "consumption_kwh": "DailyConsumption",
        "import_kwh": "DailyEnergyPurchased",
        "export_kwh": "DailyGridFeedIn",
        "charge_kwh": "DailyChargingEnergy",
        "discharge_kwh": "DailyDischargingEnergy",
    },
    "total": {
        "generation_kwh": "TotalActiveProduction",
        "consumption_kwh": "TotalConsumption",
        "import_kwh": "TotalEnergyBuy",
        "export_kwh": "TotalEnergySell",
        "charge_kwh": "TotalChargeEnergy",
        "discharge_kwh": "TotalDischargeEnergy",
    },
}
DYNAMIC_SETTINGS = (
    "gridChargeAction", "gridChargeAmpere", "maxChargeCurrent", "maxDischargeCurrent",
    "maxSellPower", "maxSolarPower", "solarSellAction", "timeUseSettingItems", "touAction",
    "touDays", "workMode", "zeroExportPower",
)
STATION_ENERGY_FIELDS = {
    "generationValue": "generation_kwh",
    "consumptionValue": "consumption_kwh",
    "purchaseValue": "import_kwh",
    "gridValue": "export_kwh",
    "chargeValue": "charge_kwh",
    "dischargeValue": "discharge_kwh",
}
# Deliberately explicit: mutations elsewhere in the catalog are NOT accidentally exposed as reads.
READS = {
    "/v1.0/account/info",
    "/v1.0/station/list",
    "/v1.0/station/device",
    "/v1.0/station/listWithDevice",
    "/v1.0/station/latest",
    "/v1.0/station/history",
    "/v1.0/station/history/power",
    "/v1.0/station/alertList",
    "/v1.0/device/list",
    "/v1.0/device/latest",
    "/v1.0/device/history",
    "/v1.0/device/historyRaw",
    "/v1.0/device/measurePoints",
    "/v1.0/device/alertList",
    "/v1.0/config/battery",
    "/v1.0/config/system",
    "/v1.0/config/tou",
    DYNAMIC_READ_PATH,
    DYNAMIC_RESULT_PATH,
}

def request_error(reason, path, http_status=None, payload=None):
    authentication = path == TOKEN_PATH
    configuration = path in READS and (path.startswith("/v1.0/config/")
                                       or path in (DYNAMIC_READ_PATH, DYNAMIC_RESULT_PATH))
    if not authentication and not configuration:
        return VendorError(reason)
    stage = "BUSINESS_RESPONSE" if payload is not None else "HTTP_RESPONSE" if http_status else "TRANSPORT"
    code = {"vendor_code": payload["code"]} if payload is not None and "code" in payload else {}
    return VendorRequestError(reason, stage=stage,
                              operation="AUTHENTICATION" if authentication else "VENDOR_REQUEST",
                              http_status=http_status, **code)


def source_time(value: Any) -> datetime | None:
    # DEYE_API_001 collectionTime is Unix seconds. Ambiguous strings/milliseconds are not guessed.
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return None
    try:
        if not 0 < value < 10_000_000_000:
            return None
        return datetime.fromtimestamp(value, UTC)
    except (OverflowError, ValueError, OSError):
        return None


def finite(value, low, high):
    return value if type(value) in (int, float) and low <= value <= high and math.isfinite(value) else None


def station_power(raw):
    # OpenAPI reports watts. Zero is a measurement and survives projection.
    power = {}
    for source, metric, limit in (
        ("generationPower", "pv_w", 1e9), ("consumptionPower", "load_w", 1e9), ("batterySOC", "battery_soc", 100),
    ):
        value = finite(raw.get(source), 0, limit)
        if value is not None:
            power[metric] = value
    battery = finite(raw.get("batteryPower"), -1e9, 1e9)
    if battery is not None:
        # Deye negative charge / positive discharge. SolarOne uses charge positive.
        power["battery_w"] = -battery
    else:
        # Some responses expose only the two same-sample directional watt fields.
        # An absent direction cannot be assumed to be zero.
        charging = finite(raw.get("chargePower"), 0, 1e9)
        discharging = finite(raw.get("dischargePower"), 0, 1e9)
        if charging is not None and discharging is not None:
            power["battery_w"] = charging - discharging
    wire = finite(raw.get("wirePower"), -1e9, 1e9)
    # Live history confirms wirePower >= 0 on import. Its negative convention
    # is unresolved; use explicit directional fields when both sides are known.
    imported = finite(raw.get("purchasePower"), 0, 1e9)
    exported = finite(raw.get("gridPower"), 0, 1e9)
    if imported is not None and exported is not None:
        power["grid_w"] = imported - exported
    elif wire is not None and wire >= 0 and (imported is None or wire == imported):
        power["grid_w"] = wire
    elif wire is not None:
        power["grid_magnitude_w"] = abs(wire)
    return power


@dataclass(frozen=True)
class StationPowerRead:
    through: datetime
    expires_at: float
    points: tuple[tuple[datetime, ReportedPowerPoint, bool], ...]


class Deye:
    evidence_ids = ["DEYE_API_001"]
    per_poll = 50
    configuration_read_groups = ("system", "battery", "tou")

    version = "0.1.0"

    def __init__(
        self,
        integration: dict,
        credentials: dict,
        *,
        client: httpx.AsyncClient | None = None,
        budgets: Budgets | None = None,
    ):
        if integration.get("region") not in HOSTS:
            raise VendorError("unsupported_data_center")
        self.integration = integration
        self.credentials = credentials
        self.host = HOSTS[integration["region"]]
        account_identity = [
            self.host,
            credentials.get("identity_field"),
            credentials.get("identity_value"),
            credentials.get("company_id"),
        ]
        self.account_budget_key = hashlib.sha256(json.dumps(account_identity).encode()).hexdigest()
        self.client = client or httpx.AsyncClient(
            timeout=httpx.Timeout(20), follow_redirects=False, trust_env=False
        )
        self.budgets = budgets or Budgets()
        self.access_token = None
        self.expires_at = 0.0
        self.auth_lock = asyncio.Lock()
        self.requested_configuration_lock = asyncio.Lock()
        self.cooldown_until = 0.0
        self._station_inventory: dict[int, dict] = {}
        self._device_chart_inventory = DeviceCharts(self)
        self._station_daily_energy: dict[int, tuple[date, float, tuple[ReportedEnergy, ...]]] = {}
        self._station_power_reads = OrderedDict()
        self.inventory_ready = False

        # TTL-based 3-tier cache
        # Each tier tracks the last successful fetch time so callers can skip
        # repeated API requests within the TTL window.
        self._cache_times: dict[str, float] = {
            "static": 0.0,    # station/device list
            "config": 0.0,    # battery/system/tou config
            "live": 0.0,      # telemetry (latest)
        }
        self._cache: dict[str, Any] = {}
        self._busy_until: float = 0.0  # back-off after BUSY_CODE

    async def close(self):
        await self.client.aclose()

    async def _http(self, method: str, path: str, body: dict | None, *, token=None, params=None, before_send=None) -> dict:
        check_transport_guard()
        if time.monotonic() < self.cooldown_until:
            raise VendorError("vendor_backoff_active")
        devices = body.get("deviceList", []) if body else []
        if body and "deviceSn" in body:
            devices = [body["deviceSn"]]
        await self.budgets.acquire(self.account_budget_key, devices)
        check_transport_guard()
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        # Revalidate after authentication and the budget lock, not before them.
        # Once client.request starts, a physical outcome can no longer be ruled out.
        if before_send is not None:
            before_send()
        try:
            # Use a fully allowlisted host and no redirects/proxies; credentials never leave the selected region.
            response = await self.client.request(
                method, self.host + path, json=body, params=params, headers=headers
            )
        except (httpx.TimeoutException, httpx.NetworkError, httpx.ProtocolError):
            raise request_error("vendor_network_outcome_unknown", path) from None
        # Only guarded reads carry this task-local context. Sends retain ACKs
        # before the command engine's post-send authority check.
        check_transport_guard()
        if response.status_code == 429:
            try:
                delay = min(3600, max(60, int(response.headers.get("Retry-After", "60"))))
            except ValueError:
                delay = 60
            self.cooldown_until = time.monotonic() + delay
            raise request_error("vendor_rate_limited", path, response.status_code)
        if response.status_code in (401, 403):
            self.access_token = None
            self.expires_at = 0
            raise request_error("vendor_auth_or_permission_denied", path, response.status_code)
        if response.status_code != 200:
            raise request_error("vendor_http_error", path, response.status_code)
        # Never persist/log raw error bodies: vendors may echo passwords, tokens or private account details.
        if len(response.content) > 10_000_000:
            raise request_error("vendor_response_too_large", path, response.status_code)
        try:
            payload = response.json()
        except ValueError:
            raise request_error("vendor_invalid_json", path, response.status_code) from None
        if not isinstance(payload, dict):
            raise request_error("vendor_request_rejected", path, response.status_code)

        # DEYE returns HTTP 200 even for auth failures — must inspect body.
        # (Source: batpred/deye_const.py DEYE_AUTH_ERROR_MARKERS)
        msg_lower = str(payload.get("msg", "")).lower()
        code_str = str(payload.get("code", ""))
        if any(marker in msg_lower for marker in DEYE_AUTH_ERROR_MARKERS):
            self.access_token = None
            self.expires_at = 0.0
            raise request_error("vendor_auth_or_permission_denied", path, response.status_code, payload)

        # BUSY code: "command concurrent running" — back-pressure, not failure.
        # (Source: batpred/deye_const.py DEYE_BUSY_CODES, DEYE_BUSY_MARKERS)
        if code_str in DEYE_BUSY_CODES or any(m in msg_lower for m in DEYE_BUSY_MARKERS):
            self._busy_until = time.monotonic() + 30  # 30s back-pressure
            raise VendorError("deye_command_busy_retry")

        if payload.get("success") is not True:
            raise request_error("vendor_request_rejected", path, response.status_code, payload)
        # The explicit read submission uses a separate order acceptance
        # code. The caller still requires an order ID and polls its outcome.
        read_order_accepted = path == DYNAMIC_READ_PATH and code_str == "1106000"
        if not read_order_accepted and code_str not in ("", "1000000"):
            raise request_error("vendor_request_rejected", path, response.status_code, payload)
        return payload

    async def authenticate(self) -> str:
        async with self.auth_lock:
            check_transport_guard()
            if self.access_token and time.monotonic() < self.expires_at:
                return self.access_token
            c = self.credentials
            required = ("app_id", "app_secret", "password_sha256", "identity_field", "identity_value")
            if any(not c.get(k) for k in required) or c["identity_field"] not in (
                "email",
                "username",
                "mobile",
            ):
                raise VendorError("credentials_incomplete")
            body = {
                "appSecret": c["app_secret"],
                "password": c["password_sha256"],
                c["identity_field"]: c["identity_value"],
            }
            if c.get("company_id") is not None:
                body["companyId"] = c["company_id"]
            if c.get("country_code"):
                body["countryCode"] = c["country_code"]
            payload = await self._http("POST", TOKEN_PATH, body, params={"appId": c["app_id"]})
            token = payload.get("accessToken")
            token = token.removeprefix("Bearer ").strip() if isinstance(token, str) else None
            lifetime = payload.get("expiresIn")
            # The regional OpenAPI schema permits a decimal string. Keep
            # numeric responses compatible and reject non-finite or malformed TTLs.
            if isinstance(lifetime, str) and 0 < len(lifetime) <= 12 and lifetime.isascii() and lifetime.isdecimal():
                lifetime = int(lifetime)
            if (
                not token or type(lifetime) not in (int, float)
                or not 0 < lifetime <= 10**12
            ):
                raise request_error("vendor_invalid_token_response", TOKEN_PATH, 200, payload)
            self.access_token = token
            self.expires_at = time.monotonic() + max(0, lifetime - 60)
            return self.access_token

    @staticmethod
    def validate(path: str, body: dict):
        if path not in CONTRACTS or not Draft7Validator(CONTRACTS[path]["request_schema"]).is_valid(body):
            raise VendorError("request_outside_official_contract")

    async def read(self, path: str, body: dict) -> dict:
        if path not in READS:
            raise VendorError("read_endpoint_not_allowed")
        self.validate(path, body)
        return await self._http("POST", path, body, token=await self.authenticate())

    async def pages(
        self, path: str, field: str, *, body: dict | None = None, total_field="total", size=100,
        consistent_total: bool = False,
    ) -> list[dict]:
        result = []
        signatures = set()
        expected_total = None
        for page in range(1, 501):
            payload = await self.read(path, {**(body or {}), "page": page, "size": size})
            rows = payload.get(field)
            total = payload.get(total_field)
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                raise VendorError("vendor_invalid_page")
            if consistent_total:
                if total_field in payload:
                    if type(total) is not int or total < 0 or expected_total not in (None, total):
                        raise VendorError("vendor_invalid_page")
                    expected_total = total
                total = expected_total
                if total is not None and len(result) + len(rows) > total:
                    raise VendorError("vendor_invalid_page")
            signature = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
            if rows and signature in signatures:
                raise VendorError("vendor_repeated_page")
            signatures.add(signature)
            result.extend(rows)
            if isinstance(total, int) and len(result) >= total:
                return result
            if not rows:
                if isinstance(total, int) and len(result) < total:
                    raise VendorError("vendor_incomplete_pagination")
                return result
            if not isinstance(total, int) and len(rows) < size:
                return result
        raise VendorError("vendor_pagination_limit")

    async def stations(self) -> list[dict]:
        rows = await self.pages("/v1.0/station/list", "stationList")
        scope = Counter(row["id"] for row in rows if type(row.get("id")) is int and row["id"] > 0)
        self._station_inventory = {row["id"]: row for row in rows
                                   if type(row.get("id")) is int and scope[row["id"]] == 1}
        self._device_chart_inventory.reset_inventory()
        self._station_daily_energy.clear()
        self._station_power_reads.clear()
        self.inventory_ready = True
        return rows

    async def station_daily_energy(self, station_id: int, day: date) -> tuple[ReportedEnergy, ...]:
        inventory = self._station_inventory
        if station_id not in inventory:
            raise VendorError("station_discovery_required")
        cached = self._station_daily_energy.get(station_id)
        if cached and cached[0] == day and time.monotonic() < cached[1]:
            return cached[2]
        result = await self._read_station_generation(station_id, day - timedelta(days=6), day)
        if len(self._station_daily_energy) >= 64 and station_id not in self._station_daily_energy:
            self._station_daily_energy.pop(next(iter(self._station_daily_energy)))
        self._station_daily_energy[station_id] = day, time.monotonic() + 300, result
        return result

    def supports_station_energy_period(self):
        return True

    def station_energy_timezone(self, station_id):
        selected = next((key for key in self._station_inventory if str(key) == station_id), None)
        zone = self._station_inventory.get(selected, {}).get("regionTimezone")
        return zone if self.inventory_ready and monitoring_zone(zone) is not None else None

    async def station_energy_period(self, station_id, period, source_timezone, _serials):
        selected = next((key for key in self._station_inventory if str(key) == station_id), None)
        if selected is None or self._station_inventory[selected].get("regionTimezone") != source_timezone:
            raise VendorError("station_energy_period_unavailable")
        start, end = date.fromisoformat(period.start_day), date.fromisoformat(period.end_day)
        daily = await self._read_station_generation(selected, start, end)
        return StationEnergyReport(**period.model_dump(), station_id=station_id,
                                   source_timezone=source_timezone, daily_energy=list(daily))

    async def _read_station_generation(self, station_id: int, first: date, day: date) -> tuple[ReportedEnergy, ...]:
        inventory = self._station_inventory
        payload = await self.read("/v1.0/station/history", {
            "stationId": station_id, "granularity": 2, "startAt": first.isoformat(),
            "endAt": (day + timedelta(days=1)).isoformat(),
        })
        if inventory is not self._station_inventory:
            raise VendorError("discovery_context_changed")
        rows = payload.get("stationDataItems")
        if (not isinstance(rows, list) or len(rows) > (day - first).days + 1 or
                ("total" in payload and (type(payload["total"]) is not int or payload["total"] != len(rows)))):
            raise VendorError("vendor_invalid_station_daily_energy")
        values = {}
        seen = set()
        try:
            for raw in rows:
                returned = raw.get("stationId", station_id)
                if type(returned) is not int or returned != station_id:
                    raise ValueError("station identity mismatch")
                parts = [raw[key] for key in ("year", "month", "day")]
                if any(type(part) is not int for part in parts):
                    raise ValueError("calendar components must be integers")
                current = date(*parts)
                if not first <= current <= day or current in seen:
                    raise ValueError("invalid or duplicate report day")
                seen.add(current)
                energy = self._station_energy(raw)
                if energy:
                    label = current.isoformat()
                    values[current] = ReportedEnergy(start_date=label, end_date=label, **energy)
        except (AttributeError, KeyError, ValueError, TypeError, OverflowError):
            raise VendorError("vendor_invalid_station_daily_energy") from None
        return tuple(values[day] for day in sorted(values))

    @staticmethod
    def _station_energy(raw):
        energy = {}
        for native, metric in STATION_ENERGY_FIELDS.items():
            value = raw.get(native)
            if value is None:
                continue
            checked = finite(value, 0, 1e12)
            if checked is not None:
                energy[metric] = checked
            elif native == "generationValue":
                raise ValueError("invalid energy value")
        return energy

    async def _station_year(self, selected, day):
        inventory = self._station_inventory
        payload = await self.read("/v1.0/station/history", {
            "stationId": selected, "granularity": 4, "startAt": str(day.year), "endAt": str(day.year),
        })
        if inventory is not self._station_inventory:
            raise VendorError("discovery_context_changed")
        rows = payload.get("stationDataItems")
        if isinstance(rows, list) and not rows and payload.get("total", 0) == 0:
            return None
        try:
            if not isinstance(rows, list) or len(rows) != 1 or payload.get("total", 1) != 1:
                raise ValueError("invalid annual bucket count")
            raw = rows[0]
            year, station = raw["year"], raw.get("stationId", selected)
            if type(year) is not int or year != day.year or type(station) is not int or station != selected:
                raise ValueError("annual bucket identity mismatch")
            energy = self._station_energy(raw)
        except (TypeError, AttributeError, KeyError, ValueError):
            raise VendorError("vendor_invalid_station_daily_energy") from None
        return ReportedEnergy(start_date=day.replace(month=1, day=1).isoformat(),
                              end_date=day.isoformat(), **energy) if energy else None

    async def station_report(self, station_id: str, *, current: StationReport | None = None) -> StationReport:
        return await self._station_report(station_id, month_to_date=False, current=current)

    async def station_overview_report(self, station_id: str) -> StationReport:
        return await self._station_report(station_id, month_to_date=True)

    def _station_id(self, station_id: str) -> int:
        selected = next((item for item in self._station_inventory if str(item) == station_id), None)
        if selected is None:
            raise VendorError("station_discovery_required")
        return selected

    async def station_power_report(self, station_id: str) -> StationReport:
        """Read the instantaneous station channels with one budgeted request."""
        inventory = self._station_inventory
        selected = self._station_id(station_id)
        deferred = False
        try:
            raw = await self.read("/v1.0/station/latest", {"stationId": selected})
        except VendorError as error:
            if str(error) != "vendor_network_outcome_unknown":
                raise
            raw = {}
            deferred = True
        if inventory is not self._station_inventory:
            raise VendorError("discovery_context_changed")
        reported_id = raw.get("stationId", selected)
        if type(reported_id) is not int or reported_id != selected:
            raise VendorError("vendor_invalid_station_flow")

        power = station_power(raw)
        meta = inventory[selected]
        address, timezone = meta.get("locationAddress"), meta.get("regionTimezone")
        raw_clock = raw.get("lastUpdateTime")
        clock = source_time(raw_clock) or monitoring_instant(raw_clock, timezone)
        latitude = finite(meta.get("locationLat"), -90, 90)
        longitude = finite(meta.get("locationLng"), -180, 180)
        return StationReport(
            station_id=station_id, source_clock=clock.isoformat() if clock else None,
            source_timezone=timezone if isinstance(timezone, str) and 0 < len(timezone) <= 100 else None,
            station_address=address if isinstance(address, str) and 0 < len(address) <= 1000 else None,
            pv_capacity_kw=finite(meta.get("installedCapacity"), 0, 1e9),
            latitude=latitude if longitude is not None else None, longitude=longitude if latitude is not None else None,
            power=power, power_origin="STATION_LATEST", monitoring_read_deferred=deferred,
            evidence_ids=[*self.evidence_ids, *([STATION_LATEST_EVIDENCE] if power else [])],
        )

    async def _station_report(self, station_id: str, *, month_to_date: bool,
                              current: StationReport | None = None) -> StationReport:
        inventory = self._station_inventory
        selected = self._station_id(station_id)
        if current is None:
            current = await self.station_power_report(station_id)
        if current.station_id != station_id or inventory is not self._station_inventory:
            raise VendorError("discovery_context_changed")
        power = current.power
        clock = monitoring_instant(current.source_clock, current.source_timezone)
        timezone = current.source_timezone
        deferred = current.monitoring_read_deferred
        zone = monitoring_zone(timezone)
        now = utcnow()
        day = now.astimezone(zone).date() if zone is not None else None
        daily = ()
        daily_status = "UNAVAILABLE"
        budget_blocked = False
        if day is not None:
            try:
                if month_to_date:
                    daily = await self._read_station_generation(selected, day.replace(day=1), day)
                else:
                    daily = await self.station_daily_energy(selected, day)
                daily_status = "REPORTED" if daily else "EMPTY"
            except VendorError as error:
                # A failed calendar read never discards good instantaneous power.
                if (inventory is not self._station_inventory
                        or str(error) == "vendor_auth_or_permission_denied"):
                    raise
                deferred |= str(error) in STATION_READ_RETRYABLE
                budget_blocked = str(error) in STATION_READ_BUDGET_BLOCKED
        label = day.isoformat() if day is not None else None
        today = next((row for row in daily if row.start_date == label), None)
        periods = {"today": today} if today is not None else {}
        if month_to_date and day is not None and daily:
            last = date.fromisoformat(daily[-1].end_date)
            expected_days = last.day
            complete = {}
            for metric in STATION_ENERGY_FIELDS.values():
                buckets = [getattr(row, metric) for row in daily]
                if len(buckets) == expected_days and all(value is not None for value in buckets):
                    complete[metric] = sum(buckets)
            if complete:
                periods["month"] = ReportedEnergy(start_date=day.replace(day=1).isoformat(), end_date=last.isoformat(),
                                                   aggregation="complete_daily_buckets", **complete)
        curve = None
        if day is not None:
            midnight = datetime.combine(day, datetime.min.time(), tzinfo=zone)
            if midnight < now.replace(microsecond=0):
                try:
                    end = now.replace(microsecond=0)
                    if budget_blocked:
                        check_transport_guard()
                        cached = self._cached_station_power(selected, midnight, end)
                        curve = self._reported_power_curve(cached) if cached is not None else None
                    else:
                        curve = self._reported_power_curve(await self._station_power_rows(
                            selected, midnight, end, reuse=True,
                        ))
                except VendorError as error:
                    if inventory is not self._station_inventory or str(error) == "vendor_auth_or_permission_denied":
                        raise
                    deferred |= str(error) in STATION_READ_RETRYABLE
                    budget_blocked = str(error) in STATION_READ_BUDGET_BLOCKED
                if curve:
                    last = curve[-1]
                    measured = datetime.fromisoformat(last.timestamp)
                    if clock == measured:
                        # The two surfaces agree on the exact sample time.
                        power = {**last.values, **power}
                    elif ((clock is None or measured > clock or clock > now + timedelta(seconds=5))
                          and power.keys() <= last.values.keys()):
                        # Use one whole, newer station sample. Do not mix values
                        # from two measurement times or drop an existing channel.
                        power, clock = last.values, measured
            if month_to_date and not budget_blocked:
                try:
                    annual = await self._station_year(selected, day)
                    if annual is not None:
                        periods["year"] = annual
                except VendorError as error:
                    if inventory is not self._station_inventory or str(error) == "vendor_auth_or_permission_denied":
                        raise
                    deferred |= str(error) in STATION_READ_RETRYABLE
        if not power and not daily:
            raise VendorError("vendor_invalid_station_flow")
        return StationReport(
            station_id=station_id, source_clock=clock.isoformat() if clock else None,
            source_timezone=timezone, station_address=current.station_address,
            pv_capacity_kw=current.pv_capacity_kw, latitude=current.latitude, longitude=current.longitude,
            power=power, calendar_day=label, periods=periods,
            power_curve=curve or [], power_curve_status="REPORTED" if curve else "EMPTY" if curve == [] else "UNAVAILABLE",
            monitoring_read_deferred=deferred,
            daily_energy=list(daily), daily_energy_status=daily_status,
            unavailable_periods=[period for period in ("today", "month", "year") if period not in periods],
            evidence_ids=[*current.evidence_ids,
                          *([STATION_DAILY_EVIDENCE] if daily else []), *([STATION_POWER_EVIDENCE] if curve else [])],
        )

    def _cached_station_power(self, selected, start, end):
        cache_key = (selected, start)
        if cached := self._station_power_reads.get(cache_key):
            requested_tail = (end - cached.through).total_seconds()
            if 0 <= requested_tail < STATION_POWER_CACHE_SECONDS and time.monotonic() < cached.expires_at:
                self._station_power_reads.move_to_end(cache_key)
                return cached.points
        return None

    async def _station_power_rows(self, selected, start, end, *, reuse=False):
        check_transport_guard()
        inventory = self._station_inventory
        seconds = int(start.timestamp()), int(end.timestamp())
        if not 0 < seconds[1] - seconds[0] <= 90000:
            raise VendorError("vendor_invalid_station_trend_range")
        if reuse and (cached := self._cached_station_power(selected, start, end)) is not None:
            return cached
        cache_key = (selected, start)
        data = await self.read("/v1.0/station/history/power", {
            "stationId": selected, "startTimestamp": seconds[0], "endTimestamp": seconds[1],
        })
        if inventory is not self._station_inventory:
            raise VendorError("discovery_context_changed")
        rows = data.get("stationDataItems")
        if (not isinstance(rows, list) or len(rows) > 1500 or
                ("total" in data and (type(data["total"]) is not int or data["total"] != len(rows)))):
            raise VendorError("vendor_invalid_station_trend")
        observations = []
        seen = set()
        for row in rows:
            try:
                if not isinstance(row, dict):
                    raise ValueError("invalid station sample")
                reported_id = row.get("stationId", selected)
                if type(reported_id) is not int or reported_id != selected:
                    raise ValueError("station identity mismatch")
                raw_stamp = row.get("timeStamp")
                # The live OpenAPI returns Unix seconds as JSON numbers even
                # though its schema also describes an ISO date-time string.
                stamp = datetime.fromisoformat(raw_stamp) if type(raw_stamp) is str else source_time(raw_stamp)
                if stamp is None or stamp.utcoffset() is None or stamp in seen or not start <= stamp <= end:
                    raise ValueError("invalid station sample time")
                values = station_power(row)
                values.pop("grid_magnitude_w", None)
                invalid_pv = row.get("generationPower") is not None and "pv_w" not in values
                observations.append((stamp, ReportedPowerPoint(timestamp=stamp.isoformat(), values=values),
                                     invalid_pv))
                seen.add(stamp)
            except (KeyError, TypeError, ValueError, OverflowError):
                raise VendorError("vendor_invalid_station_trend") from None
        points = tuple(sorted(observations, key=lambda observation: observation[0]))
        if reuse and points:
            self._station_power_reads[cache_key] = StationPowerRead(
                end, time.monotonic() + STATION_POWER_CACHE_SECONDS, points,
            )
            self._station_power_reads.move_to_end(cache_key)
            if len(self._station_power_reads) > MAX_STATION_POWER_READS:
                self._station_power_reads.popitem(last=False)
        return points

    @staticmethod
    def _reported_power_curve(rows):
        return [point.model_copy(deep=True) for _, point, _ in rows if point.values]

    async def station_history(self, station_id: str, day: str):
        timezone = self.station_energy_timezone(station_id)
        zone = monitoring_zone(timezone)
        if zone is None:
            raise VendorError("station_discovery_required")
        calendar_day = date.fromisoformat(day)
        start = datetime.combine(calendar_day, datetime.min.time(), tzinfo=zone)
        end = datetime.combine(calendar_day + timedelta(days=1), datetime.min.time(), tzinfo=zone) - timedelta(seconds=1)
        observations = await self._station_power_rows(int(station_id), start, end)
        return StationHistoryReport(day=day, station_id=station_id, source_timezone=timezone,
                                    power_curve=self._reported_power_curve(observations),
                                    evidence_ids=[STATION_POWER_EVIDENCE])

    async def read_station_trend(self, station_id: str, start: datetime, end: datetime):
        inventory = self._station_inventory
        selected = next((key for key in inventory if str(key) == station_id), None)
        if selected is None:
            raise VendorError("station_discovery_required")
        rows = await self._station_power_rows(selected, start, end, reuse=True)
        if any(invalid_pv for _, _, invalid_pv in rows):
            raise VendorError("vendor_invalid_station_trend")
        points = [StationTrendPoint(timestamp=stamp, value=point.values.get("pv_w")) for stamp, point, _ in rows]
        zone = monitoring_zone(inventory[selected].get("regionTimezone"))
        generation = None
        if zone is not None:
            today = end.astimezone(zone).date()
            try:
                daily = await self.station_daily_energy(selected, today)
                generation = next((row for row in daily if row.start_date == today.isoformat()), None)
            except VendorError:
                if inventory is not self._station_inventory:
                    raise
        return StationTrendRead(station_id=station_id, scale="W", points=points, daily_generation=generation)

    async def read_station_open_alarms(self, station_id: str, now: datetime):
        from ..vendor_alarm_history import StationOpenAlarmCount

        inventory = self._station_inventory
        selected = next((key for key in inventory if str(key) == station_id), None)
        if selected is None:
            raise VendorError("station_discovery_required")
        end = int(now.timestamp())
        seen = set()
        count = 0
        total = None
        for page in range(1, 6):
            result = await self.read("/v1.0/station/alertList", {
                "stationId": selected, "startTimestamp": end - 31 * 86400, "endTimestamp": end,
                "page": page, "size": 50,
            })
            if inventory is not self._station_inventory:
                raise VendorError("discovery_context_changed")
            rows, received_total = result.get("stationAlertItems"), result.get("total")
            if (type(received_total) is not int or not 0 <= received_total <= 250
                    or total not in (None, received_total) or not isinstance(rows, list)
                    or len(rows) != min(50, received_total - len(seen))):
                raise VendorError("vendor_invalid_station_alert_page")
            total = received_total
            for row in rows:
                if not isinstance(row, dict):
                    raise VendorError("vendor_invalid_station_alert_page")
                key, status = row.get("alertId"), row.get("status")
                if (not isinstance(key, str) or not key.strip() or len(key) > 200 or key in seen
                        or type(status) is not int or status not in (0, 1)
                        or row.get("stationId", selected) != selected):
                    raise VendorError("vendor_invalid_station_alert_page")
                if status == 1:
                    opened = row.get("alertStartTime")
                    if type(opened) is not int or not end - 31 * 86400 <= opened <= end:
                        raise VendorError("vendor_invalid_station_alert_page")
                seen.add(key)
                count += status
            if len(seen) == total:
                return StationOpenAlarmCount(station_id=station_id, count=count, coverage="opened_last_31_days")
        raise VendorError("vendor_invalid_station_alert_page")

    async def devices(self, station_id: int) -> list[dict]:
        chart_ticket = self._device_chart_inventory.begin_discovery(station_id)
        # DEYE_API_001 defines total as the device count for the query. Require
        # a complete inventory before joining devices to their collectors.
        rows = await self.pages(
            "/v1.0/station/device", "deviceListItems", body={"stationIds": [station_id]}, consistent_total=True,
        )
        # This single-station query supplies scope when the optional stationId
        # is absent. A contradictory ID invalidates the discovery snapshot.
        if any(
            "stationId" in row and (type(row["stationId"]) is not int or row["stationId"] != station_id)
            for row in rows
        ):
            raise VendorError("vendor_invalid_page")
        id_counts = Counter(row["deviceId"] for row in rows if type(row.get("deviceId")) is int)
        serial_counts = Counter(row["deviceSn"] for row in rows if isinstance(row.get("deviceSn"), str))

        def eligible(row):
            device_id, serial = row.get("deviceId"), row.get("deviceSn")
            return (
                type(device_id) is int and device_id > 0 and id_counts[device_id] == 1
                and isinstance(serial, str) and 0 < len(serial) <= 200 and serial.strip() == serial
                and serial_counts[serial] == 1
            )

        eligible_ids = {row["deviceId"] for row in rows if eligible(row)}
        collector_serials = {
            row["deviceId"]: row["deviceSn"] for row in rows
            if type(row.get("deviceId")) is int and row["deviceId"] in eligible_ids
            and row.get("deviceType") == "COLLECTOR" and row.get("parentId") is None
        }
        devices = []
        chart_bindings = {}
        for row in rows:
            # Only this adapter can produce the shared relationship observation.
            device = {key: value for key, value in row.items() if key != "reportedRelationship"}
            parent_id = row.get("parentId")
            serial, kind = row.get("deviceSn"), row.get("deviceType")
            valid = eligible(row)
            if isinstance(serial, str) and 0 < len(serial) <= 200 and serial.strip() == serial:
                chart_bindings[serial] = (row["deviceId"], kind) if valid and isinstance(kind, str) else None
            if valid and kind != "COLLECTOR" and type(parent_id) is int:
                parent_serial = collector_serials.get(parent_id)
                if parent_serial:
                    device["reportedRelationship"] = {
                        "parent_serial": parent_serial, "evidence_ids": list(self.evidence_ids),
                    }
            devices.append(device)
        self._device_chart_inventory.complete_discovery(station_id, chart_ticket, chart_bindings)
        return devices

    async def account_devices(self) -> list[dict]:
        return await self.pages("/v1.0/device/list", "deviceList")

    async def latest(self, serials: list[str]) -> list[dict]:
        result = []
        for offset in range(0, len(serials), 10):
            payload = await self.read("/v1.0/device/latest", {"deviceList": serials[offset : offset + 10]})
            rows = payload.get("deviceDataList")
            if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
                raise VendorError("vendor_invalid_latest_data")
            for row in rows:
                report = self._latest_inverter_report(row)
                result.append({**row, "reported": report.model_dump(exclude_none=True)} if report else row)
        return result

    @staticmethod
    def _point(point, unit, *, low=0, high=1e9):
        if point is None or point.get("unit") != unit:
            return None
        value = point.get("value")
        if type(value) not in (int, float, str):
            return None
        if isinstance(value, str) and (
            len(value) > 40 or re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[Ee][+-]?[0-9]+)?", value) is None
        ):
            return None
        try:
            number = float(value)
        except (ValueError, OverflowError):
            return None
        return finite(number, low, high)

    @classmethod
    def _inverter_electrical(cls, points):
        def lookup(key, unit, *, low=0, high=1e9):
            return cls._point(points.get(key), unit, low=low, high=high)

        battery = BatteryElectricalReadings(
            voltage_v=lookup("BatteryVoltage", "V", high=2000),
            reported_power_w=lookup("BatteryPower", "W", low=-1e9),
            bms_soc_pct=lookup("BMSSOC", "%", high=100),
            temperature_c=lookup("Temperature- Battery", "℃", low=-100, high=200),
        )
        battery2 = BatteryElectricalReadings(
            voltage_v=lookup("BatteryVoltage2", "V", high=2000),
            reported_power_w=lookup("BatteryPower2", "W", low=-1e9),
            bms_soc_pct=lookup("BMS2SOC", "%", high=100),
            bms_soh_pct=lookup("LithiumBattery2SOH", "%", high=100),
            temperature_c=lookup("TemperatureBattery2", "℃", low=-100, high=200),
        )
        phases = {}
        for phase, letter in zip(("L1", "L2", "L3"), "ABC", strict=True):
            values = ElectricalPhaseReadings(
                voltage_v=lookup("GridVoltage" + phase, "V", high=2000),
                current_a=lookup("GridCurrent" + phase, "A", low=-1e6, high=1e6),
                reported_power_w=lookup("GridPower" + phase, "W", low=-1e9),
                reported_reactive_var=lookup(letter + "PhaseReactivePowerOfPowerGrid", "Var", low=-1e9),
            )
            if values.model_dump(exclude_none=True):
                phases[phase] = values
        result = InverterElectricalReadings(
            consumption_w=lookup("TotalConsumptionPower", "W"),
            reported_grid_w=lookup("TotalGridPower", "W", low=-1e9),
            solar_w=lookup("TotalSolarPower", "W"),
            grid_frequency_hz=lookup("GridFrequency", "Hz", high=100),
            grid_phases=phases,
            battery=battery if battery.model_dump(exclude_none=True) else None,
            battery2=battery2 if battery2.model_dump(exclude_none=True) else None,
        )
        return result if result.model_dump(exclude_none=True, exclude_defaults=True) else None

    @classmethod
    def _latest_inverter_report(cls, row):
        serial, points = row.get("deviceSn"), row.get("dataList")
        if row.get("deviceType") != "INVERTER" or not isinstance(serial, str) or not isinstance(points, list):
            return None
        by_key = {}
        for point in points:
            key = point.get("key") if isinstance(point, dict) else None
            if isinstance(key, str):
                by_key[key] = None if key in by_key else point
        watts = cls._point(by_key.get("TotalInverterOutputPower"), "W", low=-1e9)
        ups = cls._point(by_key.get("UPSLoadPower"), "W")
        soc = cls._point(by_key.get("SOC"), "%", high=100)
        battery2_soc = cls._point(by_key.get("SoC2"), "%", high=100)
        electrical = cls._inverter_electrical(by_key)
        clock = source_time(row.get("collectionTime"))
        periods = {}
        for period, mapping in INVERTER_ENERGY_FIELDS.items():
            if period == "today" and clock is None:
                continue
            values = {key: value for key, native in mapping.items()
                      if (value := cls._point(by_key.get(native), "kWh", high=1e12)) is not None}
            if values:
                periods[period] = DeviceEnergyReport(**values)
        if all(value is None for value in (watts, ups, soc, battery2_soc, electrical)) and not periods:
            return None
        evidence = ([DEVICE_AC_EVIDENCE] if watts is not None else []) + (
            [DEVICE_MONITORING_EVIDENCE] if ups is not None else []) + (
            [DEVICE_ENERGY_EVIDENCE] if periods else []) + (
            [DEVICE_SOC_EVIDENCE] if soc is not None or battery2_soc is not None else []) + (
            [DEVICE_ELECTRICAL_EVIDENCE] if electrical or any(
                period.active_production_kwh is not None for period in periods.values()) else [])
        ports = InverterPortReadings(backup_w=ups, battery2_soc=battery2_soc)
        return DeviceReport(serial=serial, ac_kw=watts / 1000 if watts is not None else None,
                            battery_soc_pct=soc, electrical=electrical,
                            received_ports=ports if ups is not None or battery2_soc is not None else None,
                            periods=periods, counters_available=bool(periods),
                            source_clock=clock.isoformat() if clock else None,
                            evidence_ids=evidence)

    async def dynamic_control_read(
        self,
        serial: str,
        *,
        poll_interval: float = 1.5,
        max_attempts: int = 20,
        budget_wait_deadline: float | None = None,
    ) -> dict:
        """Trigger an on-demand hardware configuration read via Deye Cloud."""
        if DYNAMIC_READ_PATH not in CONTRACTS or DYNAMIC_RESULT_PATH not in CONTRACTS:
            raise VendorError("dynamic_control_read_not_in_contract")
        payload = await self.read(DYNAMIC_READ_PATH, {"deviceSn": serial})
        order_id = payload.get("orderId")
        if order_id is None:
            raise VendorError("dynamic_read_missing_order_id")
        order_param = self._dynamic_order_number(order_id)
        if payload.get("deviceSn", serial) != serial:
            raise VendorError("vendor_device_identity_invalid")
        unavailable = None
        attempts = 0
        delay = poll_interval
        while attempts < max_attempts:
            if delay > 0:
                await asyncio.sleep(delay)
            try:
                res = await self.read(DYNAMIC_RESULT_PATH, {"orderId": order_param})
            except LocalRateBudgetExhausted as error:
                if budget_wait_deadline is None:
                    raise
                check_transport_guard()
                delay = error.retry_after
                if asyncio.get_running_loop().time() + delay >= budget_wait_deadline:
                    raise
                # No result request reached Deye. Wait for the same order's
                # lookup to be admitted without consuming a poll attempt.
                continue
            except VendorRequestError as error:
                if str(error) != "vendor_request_rejected" or error.diagnostic.vendor_code != "2104013":
                    raise
                # The result endpoint returned no result for this accepted
                # order. Query only this same read order within the deadline.
                unavailable = error
            else:
                unavailable = None
                if (res.get("deviceSn", serial) != serial
                        or self._dynamic_order_number(res.get("orderId", order_param)) != order_param):
                    raise VendorError("vendor_device_identity_invalid")
                status = str(res.get("status", ""))
                if status == "666" or (not status and any(res.get(field) is not None for field in DYNAMIC_SETTINGS)):
                    # Retain the known lookup key even when the reply omits it.
                    return {"orderId": order_param, **res}
                if status in ("400", "500"):
                    raise VendorError("dynamic_read_failed")
                # Pending (100) or executing (300) continues polling.
            attempts += 1
            delay = poll_interval
        if unavailable is not None:
            raise unavailable
        raise VendorError("dynamic_read_timeout")

    @staticmethod
    def _dynamic_order_number(value):
        if isinstance(value, str) and re.fullmatch(r"[0-9]{1,19}", value):
            value = int(value)
        if type(value) is not int or not 0 < value < 2**63:
            raise VendorError("dynamic_read_invalid_order_id")
        return value

    async def configuration_by_request(self, device: Device) -> Configuration:
        """Display only the result of one explicit read request, without Cloud cache values."""
        if self.requested_configuration_lock.locked():
            raise VendorError("dynamic_read_busy")
        async with self.requested_configuration_lock:
            timeout = asyncio.timeout(REQUESTED_CONFIGURATION_TIMEOUT_SECONDS)
            try:
                async with timeout:
                    result = await self.dynamic_control_read(device.vendor_id, budget_wait_deadline=timeout.when())
            except TimeoutError:
                if not timeout.expired():
                    raise
                check_transport_guard()
                raise VendorError("dynamic_read_timeout") from None
        return Configuration(values={key: result[key] for key in DYNAMIC_SETTINGS if key in result})

    async def configuration(
        self,
        device: Device,
        *,
        group: str | None = None,
        dynamic_read: bool = False,
        dynamic_poll_interval: float = 1.5,
        dynamic_max_attempts: int = 20,
    ) -> Configuration:
        if group is not None and group not in self.configuration_read_groups:
            raise VendorError("adapter_feature_not_implemented")
        values = {}
        response_metadata = {"code", "msg", "requestId", "success", "orderId", "status", "deviceSn",
                             "collectionTime", "updateTime", "deviceTime", "timestamp",
                             "readTime", "time", "lastUpdateTime"}
        for name in (group,) if group else self.configuration_read_groups:
            payload = await self.read("/v1.0/config/" + name, {"deviceSn": device.vendor_id})
            if payload.get("deviceSn", device.vendor_id) != device.vendor_id:
                raise VendorError("vendor_device_identity_invalid")
            values.update({key: value for key, value in payload.items() if key not in response_metadata})

        if dynamic_read:
            dynamic = await self.dynamic_control_read(
                device.vendor_id,
                poll_interval=dynamic_poll_interval,
                max_attempts=dynamic_max_attempts,
            )
            values.update({key: value for key, value in dynamic.items() if key not in response_metadata})

        # The Cloud responses supply settings for inspection. The published
        # dynamic result has no device acquisition clock and may cover only a
        # subset of the fields merged above. Controller receipt time cannot
        # verify either the dynamic fields or those read from Cloud cache.
        return Configuration(values=values)

    def device_station_timezone(self, serial: str) -> str | None:
        return self._device_chart_inventory.station_timezone(serial)

    async def device_chart_catalog(self, serial: str):
        return await self._device_chart_inventory.catalog(serial)

    async def device_chart(self, serial: str, group: str, day: str, period: str = "day"):
        return await self._device_chart_inventory.chart(serial, group, day, period)

    async def device_operation_report(self, serials, day, interval_minutes):
        return await self._device_chart_inventory.operation_report(serials, day, interval_minutes)

    async def history(self, serial: str, start: int, end: int, points: list[str]) -> dict:
        if end <= start or end - start > 86400 or not points or len(points) > 100:
            raise VendorError("history_window_or_points_invalid")
        return await self.read(
            "/v1.0/device/historyRaw",
            {"deviceSn": serial, "startTimestamp": start, "endTimestamp": end, "measurePoints": points},
        )

    async def alerts(self, serial: str, start: int, end: int) -> list[dict]:
        if end <= start or end - start > 7 * 86400:
            raise VendorError("alert_window_invalid")
        return await self.pages(
            "/v1.0/device/alertList",
            "alertList",
            body={"deviceSn": serial, "startTimestamp": start, "endTimestamp": end},
            size=100,
        )

    async def send(self, call: VendorCall, *, before_send=None) -> Ack:
        if call.path not in CONTRACTS or CONTRACTS[call.path]["mode"] != "CONTROL":
            raise VendorError("control_endpoint_not_allowed")
        if call.path == "/v1.0/order/customControl":
            raise VendorError("raw_control_locked")
        # BUSY back-pressure gate
        if time.monotonic() < self._busy_until:
            raise VendorError("deye_command_busy_retry")
        self.validate(call.path, call.body)
        # Exactly one request; retrying after a timeout could dispatch a second physical action.
        payload = await self._http(
            "POST", call.path, call.body, token=await self.authenticate(), before_send=before_send
        )
        order_id = payload.get("orderId")
        if not isinstance(order_id, (str, int)) or isinstance(order_id, bool) or not str(order_id):
            raise VendorError("vendor_missing_order_outcome_unknown")
        return Ack(order_id=str(order_id), online=payload.get("connectionStatus") == 1)

    async def order(self, order_id: str) -> OrderResult:
        if not order_id or len(order_id) > 200:
            raise VendorError("invalid_order_id")
        payload = await self._http(
            "GET", "/v1.0/order/" + quote(order_id, safe=""), None, token=await self.authenticate()
        )
        status = str(payload.get("status"))
        # Official registry documents 666=success, 400=terminated, 500=failed; unknown codes keep waiting.
        state = (
            "SUCCEEDED"
            if status == "666"
            else "CANCELLED"
            if status == "400"
            else "FAILED"
            if status == "500"
            else "PENDING"
        )
        return OrderResult(state=state, vendor_status=status)

    # ------------------------------------------------------------------
    # TTL cache helpers
    # ------------------------------------------------------------------
    def _cache_fresh(self, tier: str) -> bool:
        """Return True if the cache for the given tier is still within TTL."""
        ttls = {"static": DEYE_TTL_STATIC, "config": DEYE_TTL_CONFIG, "live": DEYE_TTL_LIVE}
        return time.monotonic() - self._cache_times.get(tier, 0.0) < ttls.get(tier, 0)

    def _cache_set(self, tier: str, key: str, value: Any) -> None:
        self._cache[key] = value
        self._cache_times[tier] = time.monotonic()

    def _cache_get(self, key: str) -> Any:
        return self._cache.get(key)

    async def stations_cached(self) -> list[dict]:
        """Return station list, using static-tier cache (8h TTL)."""
        if self._cache_fresh("static") and self._cache_get("stations") is not None:
            return self._cache_get("stations")
        result = await self.stations()
        self._cache_set("static", "stations", result)
        return result

    async def configuration_cached(self, device: Device) -> Configuration:
        """Return device configuration, using config-tier cache (15min TTL)."""
        cache_key = f"config_{device.vendor_id}"
        if self._cache_fresh("config") and self._cache_get(cache_key) is not None:
            return self._cache_get(cache_key)
        result = await self.configuration(device)
        self._cache_set("config", cache_key, result)
        return result

    async def latest_cached(self, serials: list[str]) -> list[dict]:
        """Return latest telemetry, using live-tier cache (1min TTL)."""
        cache_key = "latest_" + "_".join(sorted(serials))
        if self._cache_fresh("live") and self._cache_get(cache_key) is not None:
            return self._cache_get(cache_key)
        result = await self.latest(serials)
        self._cache_set("live", cache_key, result)
        return result

    # ------------------------------------------------------------------
    # TOU write — requires /v1.0/strategy/dynamicControl to be in CONTRACTS
    # and the account to have the strategy write scope.
    # Source: batpred/deye.py strategy_dynamic_control + tou_schedule.py
    # ------------------------------------------------------------------
    async def set_tou_schedule(
        self,
        device_sn: str,
        slots: list[TouSlotProgramme],
        *,
        before_send=None,
    ) -> Ack:
        """Write a 6-slot TOU programme to the device via Deye Cloud API.

        Validates that slots are chronological and start at 00:00 before
        dispatching (see tou_builder.py _validate_programme).

        Args:
            device_sn: device serial number
            slots: list of TouSlotProgramme (must have <= 6 slots for Deye)
            before_send: optional callback called immediately before network send

        Raises:
            VendorError("tou_write_not_in_contract") if the control endpoint is
            not in CONTRACTS (e.g. account scope not granted).
        """
        TOU_WRITE_PATH = "/v1.0/strategy/dynamicControl"
        if TOU_WRITE_PATH not in CONTRACTS:
            raise VendorError("tou_write_not_in_contract")
        if CONTRACTS[TOU_WRITE_PATH].get("mode") != "CONTROL":
            raise VendorError("control_endpoint_not_allowed")
        encoded = encode_deye_tou(slots[:6])  # Deye firmware has 6 slots
        body = {"deviceSn": device_sn, "touList": encoded}
        call = VendorCall(path=TOU_WRITE_PATH, body=body)
        return await self.send(call, before_send=before_send)
