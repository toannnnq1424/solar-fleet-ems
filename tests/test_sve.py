"""Synthetic wire contracts only. Never sign in to a real SVE account."""

import asyncio
import base64
import json
from datetime import datetime, timezone

import httpx
import pytest
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from solar_fleet.adapters.plugins import builtins
from solar_fleet.adapters.sve import (
    LEGACY_SETTINGS,
    LOGIN,
    MONITOR,
    PREFIX,
    SETTINGS_STATUS,
    SHADOW_SETTINGS,
    SVE,
    VERSION3,
)
from solar_fleet.controller import Controller
from solar_fleet.domain import SafetyError, VendorError
from solar_fleet.integration import DeviceReport, configuration_read_scopes
from solar_fleet.providers import provider
from solar_fleet.security import Vault
from solar_fleet.transport_guard import guarded_read
from solar_fleet.vendor_alarm_history import VendorAlarmHistoryQuery
from solar_fleet.vendor_errors import VendorRequestError

CONFIG = {"id": "synthetic-sve", "vendor": "SVE", "region": "vn"}
CREDENTIALS = {"account": "synthetic@example.invalid", "password": "SYNTHETIC-SECRET"}
SN = "SYNTHETIC-INVERTER"
DAY = "2026-11-10"
CLOCK = DAY + " 12:00:00"


def device_row(**changes):
    return {"GoodsID": SN, "GoodsName": "Synthetic inverter", "ModelName": "SYNTHETIC-6K",
            "Light": 1, "DataTime": CLOCK, "Timezone": "+7.0", "MDSPVersion": "340404",
            "CSBVersion": "340403", "ModelType": "2", **changes}


def wire(extra=None):
    calls = []
    def handler(request):
        body = json.loads(request.content)
        assert request.url.host == "monitoring.sve.vn"
        assert request.url.scheme == "https" and not request.url.query
        calls.append((request.url.path, body, dict(request.headers)))
        if extra:
            result = extra(request.url.path, body)
            if result is not None:
                return result if isinstance(result, httpx.Response) else httpx.Response(200, json=result)
        path = request.url.path
        if path == LOGIN:
            return httpx.Response(200, json={"status": "ok", "MemberAutoID": "17", "token": "SYNTHETIC-TOKEN"})
        assert request.headers["Authorization"] == "SYNTHETIC-TOKEN"
        data = {
            MONITOR + "GroupList": {"AllGroupList": [{"AutoID": "41", "GoodsTypeName": "Synthetic plant",
                                                     "LastUpdate": CLOCK, "ETotal": "42000"}]},
            MONITOR + "GroupDetailList": {"AllInverterList": [device_row()]},
            MONITOR + "InverterDetail": {"GoodsID": SN, "DataTime": CLOCK, "Light": 1,
                                         "EToday": "0", "ETotal": "20", "CurrPac": "0"},
            MONITOR + "InverterDetailInfoNewone": {"DataTime": CLOCK, "Tntc": 0, "SOC": 0},
            MONITOR + "GroupDetail": {"EPDay": 0, "EFDay": 3, "ELDay": 2, "GoodsKWP": 9700},
            VERSION3 + "monthProductionAndConsumptionArea": {"Data": [
                {"day": 1, "Production": 0, "Consumption": 2, "powerToGrid": 0, "powerFromGrid": 3}]},
            MONITOR + "yearProductionAndConsumptionArea": {"Data": []},
            MONITOR + "getHybridCompareData": {"data": [{"inDate": DAY, "inTime": "00:04:00", "Tntc": 0},
                                                       {"inDate": DAY, "inTime": "00:09:00", "Tntc": 40}]},
            MONITOR + "dayProductionAndConsumptionAreaTime": {"Data": [
                {"inTime": "00:04:00", "Production": 0, "Consumption": 50, "powerGrid": -10,
                 "powerBattery": -40, "epsload": 50, "SOC": 80}]},
            MONITOR + "logsearch": {"total_error_num": 2, "infoerror": [
                {"GoodsID": SN, "Time": DAY + " 08:00:00", "ErrorCode": "50", "status": "1"},
                {"GoodsID": SN, "Time": DAY + " 07:00:00", "ErrorCode": "50", "status": "0"}]},
        }
        assert path in data, path
        return httpx.Response(200, json=data[path])
    return calls, httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def discover(adapter):
    await adapter.stations()
    await adapter.devices("41")
    adapter.inventory_ready = True


def fixed_now(monkeypatch):
    monkeypatch.setattr("solar_fleet.adapters.sve_charts.utcnow", lambda: datetime(2026, 11, 11, tzinfo=timezone.utc))


@pytest.mark.parametrize("shadow", [True, False])
async def test_remote_settings_read_is_scoped_and_keeps_cloud_provenance(store, shadow):
    mode = [
        {"1A18": "1049"}, {"2100": "1"}, {"214C": 0}, {"2115": 1},
        {"2124": 1}, {"2148": "542"}, {"2117": "99"},
    ]
    value_response = mode
    status_response = {"status": True, "data": [{"2100": 3}, {"2117": 99}]}
    endpoint = SHADOW_SETTINGS if shadow else LEGACY_SETTINGS
    status_endpoint = SETTINGS_STATUS[endpoint]
    expected_keys = {key for row in mode for key in row}

    def native(path, body):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(isAliyun=shadow, isHybrid=1)]}
        if path == endpoint:
            assert body["GoodsID"] == SN
            if shadow:
                keys = body["ModbusArr"]
                assert body["pageFlage"] == 1
            else:
                keys = body["Modbus"]
                assert body["MemberID"] == CREDENTIALS["account"]
            assert set(json.loads(keys)) == expected_keys
            return value_response
        if path == status_endpoint:
            assert body["GoodsID"] == SN
            if shadow:
                assert set(body) == {"GoodsID", "pageFlage", "sign"}
                assert body["pageFlage"] == 1
            else:
                assert set(body) == {"GoodsID", "MemberID", "ModbusArr", "sign"}
                assert body["MemberID"] == CREDENTIALS["account"]
                assert set(json.loads(body["ModbusArr"])) == expected_keys
            return status_response
        return None

    calls, client = wire(native)
    config = {**CONFIG, "enabled": True}
    store.put("integration", config["id"], config)
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    async with client:
        adapter = SVE(config, CREDENTIALS, client=client)
        ctl.adapters[config["id"]] = adapter
        await ctl.discover(config, adapter)
        device, = ctl.devices()
        assert configuration_read_scopes(adapter, device) == ["identity", "cloud-system"]
        result = await adapter.configuration(device, group="system")
        assert result.values == {"configuredOperatingMode": "priority_export", "touAction": False,
                                 "gridChargeAction": True, "chargeThresholdMode": "voltage",
                                 "gridChargeEndVoltageV": 54.2}
        assert result.device_timestamp is None and not result.freshness_verified
        assert [request[0] for request in calls[-2:]] == [status_endpoint, endpoint]

        value_response = {"data": [{"2115": 0}], "GoodsID": SN}
        partial = await adapter.configuration(device, group="system")
        assert partial.values == {"gridChargeAction": False}
        assert [request[0] for request in calls[-2:]] == [status_endpoint, endpoint]

        status_response = {"status": False, "data": [{"FFFF": 65535}, {"2100": 3}]}
        request_count = len(calls)
        retained = await adapter.configuration(device, group="system")
        assert retained.values == {"configuredOperatingMode": "backup"}
        assert retained.device_timestamp is None and not retained.freshness_verified
        assert [request[0] for request in calls[request_count:]] == [status_endpoint]

        status_response = {"status": True}
        value_response = {"GoodsID": "SYNTHETIC-FOREIGN", "data": mode}
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.configuration(device, group="system")
        value_response = [{"2100": 3}, {"2100": 0}]
        with pytest.raises(VendorError, match="vendor_invalid_configuration_inspection"):
            await adapter.configuration(device, group="system")

        status_response = {"status": True, "GoodsID": "SYNTHETIC-FOREIGN"}
        request_count = len(calls)
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.configuration(device, group="system")
        assert [request[0] for request in calls[request_count:]] == [status_endpoint]

        request_count = len(calls)
        for page in (2, True, 1.0):
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await adapter.read(SETTINGS_STATUS[SHADOW_SETTINGS], {"GoodsID": SN, "pageFlage": page}, serial=SN)
        device_request = PREFIX + (
            "Aliyuniotapi/iot/readDeviceShadow" if shadow else "v2/operationAes256/readInverterSeting"
        )
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(device_request, {"GoodsID": SN}, serial=SN)
        adapter.device_routes[SN].inventory.update(isHybrid=False)
        assert configuration_read_scopes(adapter, device) == ["identity"]
        with pytest.raises(VendorError, match="configuration_contract_not_commissioned"):
            await adapter.configuration(device, group="system")
        assert len(calls) == request_count


@pytest.mark.parametrize(("status_payload", "value_payload", "expected_error"), [
    ({"status": False}, [], None),
    ({"status": False, "data": None}, [], None),
    ({"status": False, "data": []}, [], None),
    ({"status": True}, [], None),
    ({"status": True}, {"data": None}, None),
    ([], [], "vendor_request_rejected"),
    ({"data": [{"2100": 0}]}, [], "vendor_invalid_configuration_inspection"),
    ({"status": 1}, [], "vendor_invalid_configuration_inspection"),
    ({"status": "false"}, [], "vendor_invalid_configuration_inspection"),
    ({"status": False, "data": [{"2100": 0}, {"2100": 1}]}, [], "vendor_invalid_configuration_inspection"),
    ({"status": True}, {}, "vendor_invalid_configuration_inspection"),
    ({"status": "failed", "data": [{"2100": 0}]}, [], "vendor_auth_or_permission_denied"),
])
async def test_remote_settings_empty_and_malformed_responses(device, status_payload, value_payload, expected_error):
    status_endpoint = SETTINGS_STATUS[SHADOW_SETTINGS]

    def native(path, _body):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(isAliyun=True, isHybrid=True)]}
        if path == status_endpoint:
            return status_payload
        if path == SHADOW_SETTINGS:
            return value_payload
        return None

    calls, client = wire(native)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        device = device.model_copy(update={"vendor_id": SN, "integration_id": CONFIG["id"]})
        request_count = len(calls)
        if expected_error:
            with pytest.raises(VendorError, match=f"^{expected_error}$"):
                await adapter.configuration(device)
        else:
            result = await adapter.configuration(device)
            assert result.values == {}
            assert result.device_timestamp is None and not result.freshness_verified
        expected_paths = [status_endpoint]
        if isinstance(status_payload, dict) and status_payload.get("status") is True:
            expected_paths.append(SHADOW_SETTINGS)
        assert [request[0] for request in calls[request_count:]] == expected_paths


async def test_remote_settings_does_not_read_values_after_device_route_is_lost(device):
    status_endpoint = SETTINGS_STATUS[SHADOW_SETTINGS]

    def native(path, _body):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(isAliyun=True, isHybrid=True)]}
        if path == status_endpoint:
            adapter.device_routes.clear()
            return {"status": True}
        return None

    calls, client = wire(native)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        device = device.model_copy(update={"vendor_id": SN, "integration_id": CONFIG["id"]})
        request_count = len(calls)
        with pytest.raises(VendorError, match="device_discovery_required"):
            await adapter.configuration(device)
        assert [request[0] for request in calls[request_count:]] == [status_endpoint]


async def test_monitoring_login_signature_discovery_and_native_zero():
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        stations = await adapter.stations()
        devices = await adapter.devices(stations[0]["id"])
        result = (await adapter.latest([devices[0]["deviceSn"]]))[0]
        assert stations[0]["name"] == "Synthetic plant" and devices[0]["model"] == "SYNTHETIC-6K"
        assert result["collectionTime"] is not None
        assert result["reported"]["periods"]["today"]["generation_kwh"] == 0
        assert result["reported"].get("ac_kw") is None  # CurrPac is not reviewed AC output.
        assert any(point["value"] == 0 for point in result["dataList"])
        auth = calls[0][1]
        assert auth["MemberID"] == CREDENTIALS["account"] and auth["Password"] == CREDENTIALS["password"]
        decryptor = Cipher(algorithms.AES(b"05469137076236813460585715952089"),
                           modes.CBC(b"5161557162012237")).decryptor()
        padded = decryptor.update(base64.b64decode(auth["sign"])) + decryptor.finalize()
        unpadder = padding.PKCS7(128).unpadder()
        assert (unpadder.update(padded) + unpadder.finalize()).decode() == (
            "MemberID=synthetic@example.invalid&Password=SYNTHETIC-SECRET&type=1&05469137076236813460585715952089")
        assert sum(path == LOGIN for path, *_ in calls) == 1


async def test_latest_surfaces_native_ct_ac_and_bms_without_extra_vendor_reads():
    info = {"GoodsID": SN, "gridCurrpac": [90], "rawl1": "-120.5", "rawl2": 0, "rawl3": "--",
            "ACDCInfo": {"Vac": ["228", None], "Iac": [0, "1.2"], "Pac": [275]},
            "BMS_Status": "00064", "BMS_Status2": 0, "BMS_version": "V1.2.3", "BMS_version2": "021"}
    calls, client = wire(lambda path, body: info if path.endswith("/InverterDetailInfoNewone") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        result, = await adapter.latest([SN])

    assert [call[0] for call in calls[start:]] == [MONITOR + "InverterDetail", MONITOR + "InverterDetailInfoNewone"]
    source = "InverterDetailInfoNewone"
    points = {point["key"].removeprefix(source + "."): point for point in result["dataList"]}
    for key, value, unit, title in (("rawl1", -120.5, "W", "CT L1"), ("rawl2", 0, "W", "CT L2"),
                                   ("rawl3", None, "W", "CT L3")):
        assert points[key] == {"key": f"{source}.{key}", "group": "grid_parameters", "title": title,
                               "unit": unit, "value": value}
    assert points["ACDCInfo.Vac[0]"]["channel"] == "PHASE-A"
    assert points["ACDCInfo.Vac[1]"]["value"] is None
    assert points["ACDCInfo.Iac[1]"]["channel"] == "PHASE-B"
    assert points["ACDCInfo.Pac[0]"]["group"] == "ac_parameters"
    for key, value, channel in (("BMS_Status", "00064", "BATTERY-1"), ("BMS_Status2", 0, "BATTERY-2"),
                                ("BMS_version", "V1.2.3", "BATTERY-1"), ("BMS_version2", "021", "BATTERY-2")):
        assert (points[key]["value"], points[key]["channel"], points[key]["unit"]) == (value, channel, None)
        assert points[key]["group"] == "battery_parameters"
    assert result["reported"]["received_ports"] == {"grid_magnitude_w": 90}
    assert "ac_kw" not in result["reported"] and "battery_power_kw" not in result["reported"]
    observation = builtins().require("SVE").measurement(result)
    assert observation.point_timestamps[f"{source}.rawl1"] is None
    assert observation.point_timestamps[f"{source}.BMS_Status2"] is None


@pytest.mark.parametrize("failed_endpoint", ["InverterDetail", "InverterDetailInfoNewone"])
@pytest.mark.parametrize("failure", ["network", 500, 502, 504])
async def test_latest_keeps_usable_sibling_readings_on_transient_failure(failed_endpoint, failure):
    info_endpoint = "InverterDetailInfoNewone"
    endpoints = ["InverterDetail", info_endpoint]

    def extra(path, _body):
        if path == MONITOR + failed_endpoint:
            if failure == "network":
                raise httpx.ReadTimeout("PRIVATE-CANARY")
            return httpx.Response(failure, json={"private": "PRIVATE-CANARY"})
        if path == MONITOR + info_endpoint:
            return {"GoodsID": SN, "loadCurrpac": [0], "SOC": 0}

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        result, = await adapter.latest([SN])

    assert result["deviceSn"] == SN
    assert [path for path, *_ in calls[start:]] == [MONITOR + endpoint for endpoint in endpoints]
    assert all(body["GoodsID"] == SN and body["MemberAutoID"] == "17" for _, body, _ in calls[start:])
    metadata = result["nativeMetadata"]
    assert set(metadata["sources"]) == set(endpoints) - {failed_endpoint}
    error = metadata["readErrors"][failed_endpoint]
    assert "PRIVATE-CANARY" not in str(metadata)
    if failure == "network":
        assert (error["code"], error["stage"]) == ("vendor_network_outcome_unknown", "TRANSPORT")
    else:
        assert (error["code"], error["http_status"]) == ("vendor_http_error", failure)
    if failed_endpoint == "InverterDetail":
        assert result["collectionTime"] is None
        assert result["reported"]["received_ports"] == {"load_w": 0, "battery1_soc": 0}
        assert result["reported"]["periods"] == {}
    else:
        assert result["collectionTime"] is not None
        assert result["reported"]["periods"]["today"]["generation_kwh"] == 0
        assert "received_ports" not in result["reported"]


@pytest.mark.parametrize("sibling", [{}, {"Tntc": "--"}, httpx.Response(504)])
async def test_latest_keeps_endpoint_error_when_no_usable_sibling_reading(sibling):
    def extra(path, _body):
        if path == MONITOR + "InverterDetail":
            return httpx.Response(502)
        if path == MONITOR + "InverterDetailInfoNewone":
            return sibling

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        with pytest.raises(VendorRequestError, match="vendor_http_error") as error:
            await adapter.latest([SN])
        assert error.value.diagnostic.http_status == 502
        assert calls[-1][0] == MONITOR + "InverterDetailInfoNewone"


@pytest.mark.parametrize(("response", "reason"), [
    (httpx.Response(503, headers={"Retry-After": "120"}), "vendor_http_error"),
    (httpx.Response(200, content=b"invalid json"), "vendor_invalid_json"),
    ({"GoodsID": "OTHER"}, "vendor_device_identity_invalid"),
])
async def test_latest_does_not_isolate_backoff_contract_or_identity_failures(response, reason):
    calls, client = wire(lambda path, _: response if path == MONITOR + "InverterDetail" else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        with pytest.raises(VendorError, match=reason):
            await adapter.latest([SN])
        assert [path for path, *_ in calls[start:]] == [MONITOR + "InverterDetail"]


async def test_latest_does_not_retry_failed_session_renewal_as_a_measurement_read():
    def extra(path, _body):
        if path == LOGIN and expired:
            raise httpx.ReadTimeout("PRIVATE-CANARY")

    expired = False
    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        expired, adapter.expires_at = True, 0
        start = len(calls)
        with pytest.raises(VendorRequestError, match="vendor_network_outcome_unknown") as error:
            await adapter.latest([SN])
        assert error.value.diagnostic.operation == "AUTHENTICATION"
        assert [path for path, *_ in calls[start:]] == [LOGIN]


async def test_latest_rechecks_device_route_after_transient_failure():
    def extra(path, _body):
        if path == MONITOR + "InverterDetail":
            adapter.device_routes.clear()
            return httpx.Response(502)

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        with pytest.raises(VendorError, match="device_discovery_required"):
            await adapter.latest([SN])
        assert [path for path, *_ in calls[start:]] == [MONITOR + "InverterDetail"]


async def test_missing_or_foreign_targets_do_not_reach_network():
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        for read in (lambda: adapter.devices("99"), lambda: adapter.latest([SN]),
                     lambda: adapter.read(MONITOR + "deleteDevice", {}),
                     lambda: adapter.device_read("foreign", "InverterDetail")):
            with pytest.raises(VendorError):
                await read()
        assert calls == []
        await discover(adapter)
        count = len(calls)
        for read in (lambda: adapter.latest([SN, SN]), lambda: adapter.latest(["foreign"]),
                     lambda: adapter.configuration(None), lambda: adapter.send(None)):
            with pytest.raises(VendorError):
                await read()
        assert len(calls) == count


@pytest.mark.parametrize("operation", [
    "getDeviceShadowStatus_v2", "getDeviceShadow_v2", "readDeviceShadow", "setDeviceShadow",
])
async def test_shadow_operations_are_outside_monitoring_read_allowlist(operation):
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(PREFIX + "Aliyuniotapi/iot/" + operation, {"GoodsID": SN}, serial=SN)
        assert calls == []


async def test_explicit_expiry_renews_once_under_concurrent_auth():
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await adapter.authenticate()
        adapter.expires_at = 0
        await asyncio.gather(adapter.authenticate(), adapter.authenticate())
        assert len(calls) == 2


@pytest.mark.parametrize("status", ["bad", "error"])
async def test_failed_login_does_not_loop_or_reveal_response(status):
    calls, client = wire(lambda path, _: {"status": status, "message": "PRIVATE-CANARY"} if path == LOGIN else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError, match="vendor_auth_or_permission_denied") as error:
            await adapter.authenticate()
        assert "CANARY" not in str(error.value)
        with pytest.raises(VendorError, match="vendor_backoff_active"):
            await adapter.authenticate()
        assert len(calls) == 1


@pytest.mark.parametrize("status,reason", [(403, "vendor_auth_or_permission_denied"), (429, "vendor_rate_limited")])
async def test_transport_errors_remain_sanitized_and_obey_backoff(status, reason):
    fail = False
    def override(path, body):
        if fail:
            return httpx.Response(status, json={"private": "CANARY"}, headers={"Retry-After": "60"})
    calls, client = wire(override)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        fail = True
        with pytest.raises(VendorError, match=reason):
            await adapter.latest([SN])
        if status == 403:
            assert adapter.access_token is None and not adapter.inventory_ready
        else:
            count = len(calls)
            with pytest.raises(VendorError, match="vendor_backoff_active"):
                await adapter.latest([SN])
            assert len(calls) == count


@pytest.mark.parametrize("field,value", [("AllGroupList", [{}]), ("AllGroupList", None), ("AllGroupList", [{"AutoID": "41"}]*2)])
async def test_malformed_discovery_is_not_partial_success(field, value):
    _, client = wire(lambda path, _: {field: value} if path.endswith("/GroupList") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        with pytest.raises(VendorError):
            await adapter.stations()
        assert not adapter.plants and not adapter.inventory_ready


async def test_guard_changed_while_waiting_stops_next_native_request():
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        count = len(calls)
        def changed():
            raise VendorError("scope_changed")
        with pytest.raises(VendorError, match="scope_changed"):
            await guarded_read(changed, adapter.latest, [SN])
        assert len(calls) == count


async def test_changed_member_clears_bindings():
    member = "17"
    _, client = wire(lambda path, _: {"status": "ok", "MemberAutoID": member, "token": "SYNTHETIC-TOKEN"}
                     if path == LOGIN else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        member, adapter.expires_at = "18", 0
        with pytest.raises(VendorError, match="discovery_context_changed"):
            await adapter.authenticate()
        assert not adapter.device_routes and not adapter.plants and not adapter.inventory_ready


async def test_charts_preserve_native_spacing_signs_missing_channels_and_units(monkeypatch):
    fixed_now(monkeypatch)
    _, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        catalog = await adapter.device_chart_catalog(SN)
        assert catalog.timezone == "UTC+07:00" and catalog.refresh_interval_seconds == 300
        temperature = await adapter.device_chart(SN, "temperature", DAY)
        assert temperature.timestamps == [DAY + "T00:04:00+07:00", DAY + "T00:09:00+07:00"]
        assert temperature.series[0].values == [0, 40]
        power = await adapter.device_chart(SN, "operation_summary", DAY)
        values = {row.id: row.values for row in power.series}
        assert values["powerGrid"] == [-10] and values["powerBattery"] == [-40]
        assert "powerBattery2" not in values
        assert "epsload" in values and "Consumption" in values
        assert not power.control_eligible


async def test_station_trend_projects_single_inverter_production_only(monkeypatch):
    fixed_now(monkeypatch)
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        before = len(calls)
        start = datetime.fromisoformat(DAY + "T00:00:00+07:00")
        end = datetime.fromisoformat(DAY + "T23:59:00+07:00")
        report = await adapter.read_station_trend("41", start, end)
        assert report.scale == "W" and report.station_id == "41"
        assert report.aggregation == "inverter_production" and report.inverter_count == 1
        assert [(point.timestamp.isoformat(), point.value) for point in report.points] == [
            (DAY + "T00:04:00+07:00", 0),
        ]
        assert [path for path, *_ in calls[before:]] == [MONITOR + "dayProductionAndConsumptionAreaTime"]


async def test_station_trend_survives_malformed_unrelated_chart_channel(monkeypatch):
    fixed_now(monkeypatch)
    endpoint = MONITOR + "dayProductionAndConsumptionAreaTime"
    rows = [
        {"GoodsID": SN, "inDate": DAY, "inTime": "00:04:00", "Production": 0, "SOC": "invalid"},
        {"GoodsID": SN, "inDate": DAY, "inTime": "00:09:00", "SOC": 40},
        {"GoodsID": SN, "inDate": DAY, "inTime": "00:14:00", "Production": 120, "SOC": 41},
        {"GoodsID": SN, "inDate": DAY, "inTime": "00:19:00", "Production": 200, "SOC": 42},
    ]
    calls, client = wire(lambda path, _: {"Data": rows} if path == endpoint else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        before = len(calls)
        start = datetime.fromisoformat("2026-11-09T17:00:00+00:00")
        end = datetime.fromisoformat("2026-11-09T17:14:00+00:00")
        report = await adapter.read_station_trend("41", start, end)
        assert [(point.timestamp.isoformat(), point.value) for point in report.points] == [
            (DAY + "T00:04:00+07:00", 0),
            (DAY + "T00:09:00+07:00", None),
            (DAY + "T00:14:00+07:00", 120),
        ]
        assert [(path, body["GoodsID"], body["date"]) for path, body, _ in calls[before:]] == [
            (endpoint, SN, DAY),
        ]
        with pytest.raises(VendorError, match="^vendor_invalid_device_chart$"):
            await adapter.device_chart(SN, "operation_summary", DAY)


async def test_station_trend_sums_only_matching_complete_inverter_timestamps(monkeypatch):
    fixed_now(monkeypatch)
    second = "SYNTHETIC-INVERTER-B"
    samples = {
        SN: [("00:00:00", 0), ("00:05:00", 200), ("00:10:00", 500)],
        second: [("00:00:00", 0), ("00:06:00", 300), ("00:10:00", 700)],
    }

    def response(path, body):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(), device_row(GoodsID=second)]}
        if path == MONITOR + "dayProductionAndConsumptionAreaTime":
            serial = body["GoodsID"]
            return {"Data": [{"GoodsID": serial, "inTime": stamp, "Production": value}
                             for stamp, value in samples[serial]]}
        return None

    calls, client = wire(response)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = datetime.fromisoformat(DAY + "T00:00:00+07:00")
        end = datetime.fromisoformat(DAY + "T00:15:00+07:00")
        report = await adapter.read_station_trend("41", start, end)
        assert report.inverter_count == 2
        assert [point.value for point in report.points] == [0, None, None, 1200]
        assert [body["GoodsID"] for path, body, _ in calls
                if path == MONITOR + "dayProductionAndConsumptionAreaTime"] == [SN, second]
        monkeypatch.setattr("solar_fleet.adapters.sve_charts.utcnow", lambda: end)
        power = await adapter.station_power_report("41")
        assert power.power_origin == "INVERTER_TREND"
        assert power.power == {"pv_w": 1200}
        assert power.source_clock == DAY + "T00:10:00+07:00"


async def test_chart_date_interval_scope_and_source_identity(monkeypatch):
    fixed_now(monkeypatch)
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        count = len(calls)
        for args in [(SN, "temperature", "2025-01-01"), (SN, "unknown", DAY),
                     (SN, "temperature", DAY, "month"), ("foreign", "temperature", DAY)]:
            with pytest.raises(VendorError):
                await adapter.device_chart(*args)
        assert len(calls) == count


@pytest.mark.parametrize("rows", [
    [{"inTime": "00:04:00", "Tntc": 1}]*2,
    [{"inTime": "24:00:00", "Tntc": 1}],
    [{"inDate": "2026-11-09", "inTime": "00:00:00", "Tntc": 1}],
    [{"inTime": "00:00:00", "Tntc": "NaN"}],
])
def test_chart_rejects_ambiguous_invalid_source(rows):
    from solar_fleet.adapters.sve_charts import decode_chart
    with pytest.raises(VendorError):
        decode_chart(SN, "temperature", DAY, "UTC+07:00", rows, {"Tntc": ("temperature", "°C")})


async def test_station_report_uses_native_energy_and_declared_pv_capacity(monkeypatch):
    fixed_now(monkeypatch)
    _, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
        assert report.station_id == "41" and report.pv_capacity_kw == 9.7
        assert report.lifetime_generation.generation_kwh == 42.0
        assert report.lifetime_generation.received_at < report.lifetime_generation.receipt_valid_until
        assert report.installed_kw is None and not report.power
        assert report.source_clock == CLOCK  # Not retimestamped by receipt.
        assert report.periods["today"].generation_kwh == 0
        assert report.daily_energy[0].export_kwh == 0
        assert report.daily_energy[0].charge_kwh is None
        assert report.calendar_day == "2026-11-11"
        assert report.unavailable_periods == ["month", "year"]


@pytest.mark.parametrize("timeout", [True, False])
async def test_sve_collector_keeps_station_day_on_transient_history_failure(store, monkeypatch, timeout):
    fixed_now(monkeypatch)
    daily_endpoint = VERSION3 + "monthProductionAndConsumptionArea"

    def extra(path, _body):
        if path == daily_endpoint:
            if timeout:
                raise httpx.ReadTimeout("SYNTHETIC-TIMEOUT")
            return httpx.Response(502)
        if not timeout and path == MONITOR + "GroupDetail":
            return {"EPDay": 0, "GoodsKWP": 9700}

    calls, client = wire(extra)
    config = {**CONFIG, "enabled": True}
    store.put("integration", config["id"], config)
    controller = Controller(store, Vault(store, Fernet.generate_key()))
    async with client:
        controller.adapters[config["id"]] = SVE(config, CREDENTIALS, client=client)
        await controller.poll(integration_ids=[config["id"]])

    site, = store.list("site")
    report = controller.reported_station(site["id"])
    assert report is not None
    assert report["source_clock"] == CLOCK
    assert report["calendar_day"] == "2026-11-11"
    assert report["pv_capacity_kw"] == 9.7
    assert report["lifetime_generation"]["generation_kwh"] == 42
    assert report["control_eligible"] is False
    assert report["monitoring_read_deferred"] is True
    assert report["daily_energy_status"] == "UNAVAILABLE"
    assert report["daily_energy"] == []
    assert report["unavailable_periods"] == ["month", "year"]
    assert report["periods"].keys() == {"today"}
    today = report["periods"]["today"]
    assert (today["generation_kwh"], today["consumption_kwh"], today["import_kwh"]) == (
        (0, 2, 3) if timeout else (0, None, None)
    )
    assert all(today[field] is None for field in ("export_kwh", "charge_kwh", "discharge_kwh"))
    state = store.get("integration_state", config["id"])
    assert state["state"] == "CONNECTED"
    assert state["station_report_error"] == "vendor_station_report_unavailable"
    assert state["station_day_fields"] == (
        ["consumption_kwh", "generation_kwh", "import_kwh"] if timeout else ["generation_kwh"]
    )
    assert [path for path, *_ in calls[-2:]] == [MONITOR + "GroupDetail", daily_endpoint]
    assert not store.commands()


@pytest.mark.parametrize(("header", "daily_response", "reason"), [
    (None, httpx.Response(403), "vendor_auth_or_permission_denied"),
    (None, httpx.Response(429, headers={"Retry-After": "120"}), "vendor_rate_limited"),
    (None, httpx.Response(503, headers={"Retry-After": "120"}), "vendor_http_error"),
    (None, {"GoodsID": "OTHER", "Data": []}, "vendor_device_identity_invalid"),
    (None, {"Data": [{"day": 1}, {"day": 1}]}, "vendor_invalid_station_report"),
    ({}, httpx.Response(502), "vendor_http_error"),
])
async def test_station_report_propagates_history_errors_without_usable_authorized_source(
    monkeypatch, header, daily_response, reason,
):
    fixed_now(monkeypatch)
    daily_endpoint = VERSION3 + "monthProductionAndConsumptionArea"

    def extra(path, _body):
        if path == MONITOR + "GroupDetail":
            return header
        if path == daily_endpoint:
            return daily_response

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        with pytest.raises(VendorError, match=reason):
            await adapter.station_report("41")
    assert [path for path, *_ in calls[start:]] == [MONITOR + "GroupDetail", daily_endpoint]


async def test_station_report_rejects_changed_route_during_transient_history_failure(monkeypatch):
    fixed_now(monkeypatch)

    def extra(path, _body):
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            adapter.device_routes.clear()
            return httpx.Response(502)

    _, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        with pytest.raises(VendorError, match="discovery_context_changed"):
            await adapter.station_report("41")


async def test_closed_station_energy_propagates_transient_history_error():
    from solar_fleet.station_history_contract import StationEnergyPeriod

    daily_endpoint = VERSION3 + "monthProductionAndConsumptionArea"
    calls, client = wire(lambda path, _: httpx.Response(502) if path == daily_endpoint else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        start = len(calls)
        period = StationEnergyPeriod(start_day="2026-11-09", end_day="2026-11-10")
        with pytest.raises(VendorRequestError, match="vendor_http_error") as error:
            await adapter.station_energy_period("41", period, "UTC+07:00", (SN,))
    assert error.value.diagnostic.http_status == 502
    assert [path for path, *_ in calls[start:]] == [daily_endpoint]


@pytest.mark.parametrize("header,inverters,include_today,expected", [
    ({}, 1, True, (15, 24, 0, 0, 8, 9)),
    ({"EPDay": 0, "ELDay": 3, "EFDay": -1}, 1, True, (0, 3, 0, 0, 8, 9)),
    ({"EPDay": 0, "ELDay": 3, "EFDay": "invalid"}, 1, True, (0, 3, 0, 0, 8, 9)),
    ({}, 1, False, (None,) * 6),
    ({}, 2, True, (None,) * 6),
])
async def test_station_today_fills_missing_fields_only_from_qualified_day(monkeypatch, header, inverters,
                                                                    include_today, expected):
    fixed_now(monkeypatch)
    today = {"day": 11, "Production": 15, "Consumption": 24, "powerFromGrid": 0, "powerToGrid": 0,
             "powerToBattery": 8, "powerToBattery2": 0, "powerFromBattery": 5, "powerFromBattery2": 4}
    rows = [{**today, "day": 10}, *([today] if include_today else []), {**today, "day": 12}]

    def extra(path, _):
        if path == MONITOR + "GroupDetail":
            return header
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(GoodsID=f"{SN}-{i}") for i in range(inverters)]}
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            return {"Data": rows}
        return None

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
    current = report.periods["today"]
    assert current.start_date == current.end_date == report.calendar_day == "2026-11-11"
    assert (current.generation_kwh, current.consumption_kwh, current.import_kwh, current.export_kwh,
            current.charge_kwh, current.discharge_kwh) == expected
    assert report.daily_energy[0].start_date == "2026-11-10"
    assert report.daily_energy[0].generation_kwh == 15 * inverters
    assert report.daily_energy[-1].end_date <= report.calendar_day
    assert sum(path == VERSION3 + "monthProductionAndConsumptionArea" for path, *_ in calls) == inverters
    assert "SVE_MONITORING_UI_20261111" in report.evidence_ids


@pytest.mark.parametrize("missing_day", [False, True])
async def test_station_month_counts_elapsed_days_and_checks_each_metric(monkeypatch, missing_day):
    fixed_now(monkeypatch)
    rows = [
        {"day": day, "Production": 0 if day == 1 else 2, "Consumption": None if day == 10 else 3,
         "powerToGrid": 0, "powerFromGrid": 1, "powerToBattery": 2, "powerToBattery2": 0,
         "powerFromBattery": 3, "powerFromBattery2": None if day == 5 else 1}
        for day in range(1, 31) if not (missing_day and day == 4)
    ]
    _, client = wire(lambda path, _: {"Data": rows} if path == VERSION3 + "monthProductionAndConsumptionArea"
                     else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
        chart = await adapter.device_chart(SN, "energy_summary", DAY, "month")
    assert report.calendar_day == "2026-11-11"
    assert report.daily_energy[-1].end_date == report.calendar_day
    if missing_day:
        assert "month" not in report.periods
        return
    month = report.periods["month"]
    assert report.unavailable_periods == ["year"]
    assert (month.start_date, month.end_date) == (chart.start_day, chart.end_day)
    production = next(series for series in chart.series if series.id == "Production")
    assert month.generation_kwh == sum(production.values) == 20
    assert month.import_kwh == 11
    assert month.export_kwh == 0
    assert month.consumption_kwh is None
    assert month.charge_kwh == 22
    assert month.discharge_kwh is None
    assert report.daily_energy[0].discharge_kwh == 4
    assert report.daily_energy[4].discharge_kwh is None
    assert month.aggregation == "complete_daily_buckets"


@pytest.mark.parametrize("bad_value", ["invalid", -1, True, "Infinity"])
async def test_invalid_station_energy_fields_do_not_discard_independent_metrics(monkeypatch, bad_value):
    from solar_fleet.station_history_contract import StationEnergyPeriod

    fixed_now(monkeypatch)
    rows = [
        {"day": day, "Production": 0 if day == 1 else 2, "Consumption": 3, "powerFromGrid": 1,
         "powerToGrid": bad_value if day == 10 else 0, "powerToBattery": 2,
         "powerToBattery2": bad_value if day >= 10 else 0, "powerFromBattery": 3, "powerFromBattery2": 0}
        for day in range(1, 12)
    ]
    _, client = wire(lambda path, _: {"Data": rows} if path == VERSION3 + "monthProductionAndConsumptionArea"
                     else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
        period = StationEnergyPeriod(start_day="2026-11-09", end_day="2026-11-10")
        closed = await adapter.station_energy_period("41", period, "UTC+07:00", (SN,))

    today = report.periods["today"]
    assert (today.generation_kwh, today.import_kwh, today.export_kwh) == (0, 3, 0)
    assert (today.charge_kwh, today.discharge_kwh) == (None, 3)
    month = report.periods["month"]
    assert (month.generation_kwh, month.consumption_kwh, month.import_kwh) == (20, 33, 11)
    assert (month.export_kwh, month.charge_kwh, month.discharge_kwh) == (None, None, 33)
    assert [(row.generation_kwh, row.export_kwh, row.charge_kwh, row.discharge_kwh)
            for row in closed.daily_energy] == [(2, 0, 2, 3), (2, None, None, 3)]
    assert not report.power and not report.power_curve


@pytest.mark.parametrize("grid_export", [0, -1, "invalid"])
async def test_station_month_does_not_add_shared_meter_counters_across_inverters(monkeypatch, grid_export):
    fixed_now(monkeypatch)

    def extra(path, _):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(), device_row(GoodsID=SN + "-2")]}
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            return {"Data": [{"day": day, "Production": 2, "Consumption": 3, "powerFromGrid": 1,
                              "powerToGrid": grid_export, "powerToBattery": 2, "powerToBattery2": 0}
                             for day in range(1, 12)]}
        return None

    _, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
    assert report.periods["today"].import_kwh == 3  # Site counter from GroupDetail.
    assert report.periods["month"].generation_kwh == 44
    for row in [*report.daily_energy, report.periods["month"]]:
        assert row.consumption_kwh is None
        assert row.import_kwh is None
        assert row.export_kwh is None
        assert row.charge_kwh is None


async def test_alarm_transitions_are_not_current_alarm_state_or_paired_by_code():
    _, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        query = VendorAlarmHistoryQuery(start_day=DAY, end_day=DAY)
        result = await adapter.vendor_alarm_history(SN, query)
        assert [row.transition for row in result.entries] == ["deactivated", "activated"]
        assert all(row.state == "unknown" and row.recovered_text is None for row in result.entries)
        assert result.model_dump()["entries"][0]["transition"] == "deactivated"
        assert result.source_timestamp is None and not result.control_eligible
        with pytest.raises(VendorError, match="adapter_feature_not_implemented"):
            await adapter.vendor_alarm_history(SN, query.model_copy(update={"status": "occurring"}))


def test_plugin_is_registered_without_control_authority_and_has_scoped_credentials():
    plugin = builtins().require("SVE")
    assert plugin.factory is SVE and plugin.control_implementation == "not_implemented"
    assert plugin.prepare_credentials(CREDENTIALS, {"region": "vn"}) == CREDENTIALS
    assert provider("SVE")["minimum_poll_seconds"] == 300
    assert plugin.registration["alarm_history_mode"] == "transitions"
    assert plugin.registration["native_operation_report"] is True
    assert plugin.registration["operation_report_intervals"] == [5]
    assert plugin.device({**device_row(), "deviceSn": SN, "connectStatus": 9}).online is None
    with pytest.raises(SafetyError):
        plugin.compile_intent(None, "SET_WORK_MODE", {"mode": "backup"})

@pytest.mark.parametrize("detail_unavailable", [False, True])
async def test_sve_collector_publishes_native_measurements_through_common_interfaces(store, detail_unavailable):
    def extra(path, _body):
        if detail_unavailable and path == MONITOR + "InverterDetail":
            return httpx.Response(502)
        if path == MONITOR + "InverterDetailInfoNewone":
            return {"connectType": "3", "SOC": 0, "SOC2": "0", "Tntc": 0, "gridCurrpac": [-120],
                    "volt2": "51.2", "SOH2": 92, "gridFac": 50}

    calls, client = wire(extra)
    config = {**CONFIG, "enabled": True}
    store.put("integration", config["id"], config)
    controller = Controller(store, Vault(store, Fernet.generate_key()))
    async with client:
        controller.adapters[config["id"]] = SVE(config, CREDENTIALS, client=client)
        await controller.poll(integration_ids=[config["id"]])
        assert store.get("integration_state", config["id"])["state"] == "CONNECTED"
        site, = store.list("site")
        device_row, = store.list("device")
        device = controller.device(device_row["id"])
        assert site["vendor"] == "SVE"
        assert device.site_id == site["id"] and device.vendor_id == SN
        latest = controller.latest(device)
        assert latest["samples"]
        assert all(sample["source"] == "VENDOR_CLOUD" and sample["quality"] == "UNVERIFIED"
                   for sample in latest["samples"])
        assert all(sample["source_timestamp"] is None for sample in latest["samples"]
                   if ".InverterDetailInfoNewone." in sample["metric"])
        if detail_unavailable:
            assert latest["native"]["nativeMetadata"]["readErrors"]["InverterDetail"]["http_status"] == 502
            assert latest["reported"]["periods"] == {}
        else:
            assert latest["reported"]["periods"]["today"]["generation_kwh"] == 0
        assert latest["reported"]["received_ports"]["battery2_soc"] == 0
        electrical = DeviceReport.model_validate(latest["reported"]).electrical
        assert electrical.model_dump(exclude_none=True, exclude_defaults=True) == {
            "battery2": {"voltage_v": 51.2, "bms_soh_pct": 92}, "grid_frequency_hz": 50,
            "grid_phases": {"L1": {"reported_power_w": -120}},
        }
        state = store.get("integration_state", config["id"])
        assert state["inverter_fields"] == ["battery1_soc", "battery2_soc", "grid_magnitude_w"]
        assert set(state["station_day_fields"]) >= {"generation_kwh", "import_kwh", "consumption_kwh"}
        from solar_fleet.operational_views import OperationalViews
        views = OperationalViews(controller)
        flow = views.device_monitoring_flow(device)
        assert flow["battery_soc"] == 0 and flow["channels"]["battery_soc"]["measurement_fresh"] is False
        assert flow["grid_magnitude_w"] == 120 and flow["reported_port_scope"] == "inverter"
        station_flow = views.flow(site["id"])
        assert all(station_flow[key] is None for key in ("battery_soc", "battery_w", "grid_w"))
        assert sum(path == MONITOR + "InverterDetailInfoNewone" for path, *_ in calls) == 1
        assert all("/iot/" not in path for path, *_ in calls)
        overview = views.overview(site["id"])
        assert overview["vendor_inverter_chart_ids"] == [device.id]
        assert overview["vendor_station_history_available"] is False
        assert not store.commands()

@pytest.mark.parametrize("rows", [
    [{"month": 0, "Production": 1}],
    [{"month": 1}, {"month": 1}],
    [{"month": True}],
])
async def test_year_rejects_invalid_or_duplicate_months(monkeypatch, rows):
    fixed_now(monkeypatch)
    _, client = wire(lambda path, body: {"Data": rows} if path.endswith("/yearProductionAndConsumptionArea") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        with pytest.raises(VendorError, match="vendor_invalid_device_chart"):
            await adapter.device_chart(SN, "energy_summary", DAY, "year")


async def test_year_preserves_calendar_gaps_and_native_zero(monkeypatch):
    fixed_now(monkeypatch)
    rows = [{"month": 11, "Production": "9.5"}, {"month": 1, "Production": 0},
            {"month": 12, "Production": 10}]
    calls, client = wire(lambda path, body: {"Data": rows} if path.endswith("/yearProductionAndConsumptionArea") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        catalogue = await adapter.device_chart_catalog(SN)
        assert next(group.periods for group in catalogue.groups if group.id == "energy_summary") == ["month", "year"]
        chart = await adapter.device_chart(SN, "energy_summary", DAY, "year")
        assert calls[-1][0] == MONITOR + "yearProductionAndConsumptionArea"
        assert calls[-1][1]["date"] == "2026"
        assert chart.start_day == "2026-01-01" and chart.end_day == "2026-11-11"
        assert chart.timestamps[-1] == "2026-11-01T00:00:00+07:00"
        assert chart.series[0].values == [0, *([None] * 9), 9.5]
        with pytest.raises(VendorError, match="vendor_invalid_device_chart_range"):
            await adapter.device_chart(SN, "energy_summary", "2027-01-01", "year")


@pytest.mark.parametrize("kind", ["current", "empty", "null", "foreign", "malformed"])
async def test_current_alarms_are_scoped_and_separate_from_transitions(kind):
    row = {"GoodsID": SN, "ErrorCode": 50, "Time": CLOCK, "Type": ""}
    data = {
        "current": {"data": [row]}, "empty": {"data": []}, "null": {"data": None},
        "foreign": {"data": [{**row, "GoodsID": "FOREIGN"}]}, "malformed": {},
    }[kind]
    calls, client = wire(lambda path, body: data if path.endswith("/getPvierrorRealtime") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        if kind in ("foreign", "malformed"):
            with pytest.raises(VendorError):
                await adapter.vendor_current_alarms(SN)
        else:
            result = await adapter.vendor_current_alarms(SN)
            assert result.source == "VENDOR_CURRENT_ALARMS"
            assert [row.event for row in result.entries] == (["low_battery"] if kind == "current" else [])
        assert calls[-1][0] == MONITOR + "getPvierrorRealtime"
        assert calls[-1][1]["GoodsID"] == SN and "SDate" not in calls[-1][1]


async def test_current_alarm_categories_keep_bms_codes_opaque():
    types = ["BMS", "BMS2", "", "bms", None, {}]
    data = {"data": [{"GoodsID": SN, "ErrorCode": "50", "Time": CLOCK, "Type": kind} for kind in types]}
    _, client = wire(lambda path, body: data if path.endswith("/getPvierrorRealtime") else None)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        result = await adapter.vendor_current_alarms(SN)
    assert [row.category for row in result.entries] == ["battery", "battery", "inverter", *(["unknown"] * 3)]
    assert [row.event for row in result.entries] == [None, None, "low_battery", None, None, None]
    assert all(row.code == "50" for row in result.entries)


async def test_single_inverter_daily_port_energy_and_native_directory_counts(monkeypatch):
    fixed_now(monkeypatch)

    def fixture(path, body):
        if path == MONITOR + "GroupList":
            return {"AllGroupList": [{"AutoID": "41", "InverterStatus": {"Green": "1", "gray": 0, "red": True}}]}
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            return {"Data": [{"day": 11, "powerToGrid": 0, "powerToBattery": 4, "powerToBattery2": 0,
                              "powerFromBattery": 1, "powerFromBattery2": 0}]}
    _, client = wire(fixture)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
        assert report.inverter_status_counts.counts == {"normal": 1, "offline": 0}
        assert report.operating_status is None
        today = report.periods["today"]
        assert (today.charge_kwh, today.discharge_kwh, today.export_kwh) == (4, 1, 0)


async def test_sve_operation_report_preserves_native_five_minute_grid(monkeypatch):
    fixed_now(monkeypatch)
    calls, client = wire()
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("41")
        report = await adapter.device_operation_report((SN,), DAY, 5)
        row, = report.charts
        assert row.serial == SN and row.group == "device_operation_report"
        assert row.timestamps == [DAY + "T00:04:00+07:00"]
        assert next(series for series in row.series if series.id == "Production").values == [0]
        assert next(series for series in row.series if series.id == "powerGrid").values == [-10]
        before = len(calls)
        with pytest.raises(VendorError, match="adapter_feature_not_implemented"):
            await adapter.device_operation_report((SN,), DAY, 1)
        assert len(calls) == before


@pytest.mark.parametrize(("raw", "mode"), [(0, "self_use"), ("2", "tou"), (3, "backup"), (True, None), ("x", None)])
async def test_sve_chart_mode_is_report_only_and_ignores_packed_mode(raw, mode):
    def extra(path, _body):
        if path == MONITOR + "getHybridFlowgraph":
            return {"GoodsID": SN, "Mode": 0, "Operatingmode": 1, "hybridWorkMode": raw}
    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        await adapter.devices("41")
        report = await adapter.operating_mode(SN)
    assert report.mode == mode and report.serial == SN
    assert report.source_timestamp is None and report.control_eligible is False
    assert calls[-1][1]["GoodsID"] == SN


async def test_closed_station_energy_week_crosses_months_with_exact_inverter_scope():
    from solar_fleet.station_history_contract import StationEnergyPeriod

    calendar = {
        "2026-10": [{"day": 25, "Production": 99}, {"day": 26, "Production": 0, "Consumption": 4}],
        "2026-11": [{"day": 1, "Production": 3, "Consumption": 5, "powerFromGrid": "invalid"},
                    {"day": 2, "Production": 99}],
    }

    def extra(path, body):
        if path == MONITOR + "GroupDetailList":
            return {"AllInverterList": [device_row(), device_row(GoodsID=SN + "-2")]}
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            return {"Data": calendar[body["date"]]}
        return None

    calls, client = wire(extra)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        period = StationEnergyPeriod(start_day="2026-10-26", end_day="2026-11-01")
        with pytest.raises(VendorError, match="discovery_context_changed"):
            await adapter.station_energy_period("41", period, "UTC+07:00", (SN,))
        assert not [req for req in calls if req[0] == VERSION3 + "monthProductionAndConsumptionArea"]
        report = await adapter.station_energy_period("41", period, "UTC+07:00", (SN, SN + "-2"))
    assert [body["date"] for path, body, _ in calls if path == VERSION3 + "monthProductionAndConsumptionArea"] == [
        "2026-10", "2026-11", "2026-10", "2026-11"]
    assert [(row.start_date, row.generation_kwh, row.consumption_kwh, row.import_kwh)
            for row in report.daily_energy] == [
        ("2026-10-26", 0, None, None), ("2026-11-01", 6, None, None)]


@pytest.mark.parametrize("missing", [False, True])
async def test_station_year_uses_native_closed_months_and_already_verified_current_month(monkeypatch, missing):
    fixed_now(monkeypatch)

    def fixture(path, _body):
        if path == VERSION3 + "monthProductionAndConsumptionArea":
            return {"Data": [{"day": day, "Production": 1} for day in range(1, 12)]}
        if path == MONITOR + "yearProductionAndConsumptionArea":
            return {"Data": [{"month": m, "Production": (0 if m == 1 else 120) if m < 11 else 9999}
                             for m in range(1, 13) if not missing or m != 2]}
        return None

    _, client = wire(fixture)
    async with client:
        adapter = SVE(CONFIG, CREDENTIALS, client=client)
        await discover(adapter)
        report = await adapter.station_report("41")
    assert report.periods["month"].generation_kwh == 11
    if missing:
        assert "year" not in report.periods
    else:
        year = report.periods["year"]
        assert (year.start_date, year.end_date, year.generation_kwh) == ("2026-01-01", "2026-11-11", 1091)
        assert year.consumption_kwh is None
