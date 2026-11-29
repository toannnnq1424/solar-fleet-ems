"""Synthetic transport failures: preserve useful codes, never native messages."""

import asyncio
import json

import httpx
import pytest
from test_device_charts import setup_reader
from test_goodwe_control_history import PLANT, SERIAL, discovered
from test_goodwe_plus import CONFIG, CREDENTIALS, reply
from test_vendor_control_history import PATH
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_control_history import HISTORY
from solar_fleet.adapters.goodwe_plus import LOGIN, GoodWePlus
from solar_fleet.vendor_errors import VendorRequestDiagnostic, VendorRequestError


@pytest.mark.parametrize("value,expected", [
    ("GY0429", "GY0429"), ("GY10001", "GY10001"), ("00000", "00000"),
    ("C0602", "C0602"), ("A0301", "A0301"),
    ("REMOTE001", "REMOTE001"), (-1, "-1"),
    (90123, "90123"), (True, None), (90123.0, None), (None, None),
    ("token=SECRET_CANARY", None), ({"token": "SECRET_CANARY"}, None),
    ("SECRET_CANARY", None), ("1234567890", None), (10**1000, None),
])
def test_only_bounded_code_grammar_is_projected(value, expected):
    error = VendorRequestError("goodwe_plus_request_rejected", stage="BUSINESS_RESPONSE",
                               vendor_code=value, http_status=200)
    assert str(error) == "goodwe_plus_request_rejected"
    assert error.diagnostic.vendor_code == expected
    assert "SECRET_CANARY" not in error.diagnostic.model_dump_json()
    assert "SECRET_CANARY" not in repr(error)


@pytest.mark.parametrize("payload,state,code", [
    ({}, "ABSENT", None), ({"code": None}, "NULL", None),
    ({"code": "PRIVATE_CANARY"}, "UNRECOGNIZED", None),
    ({"code": -1}, "PRESENT", "-1"),
])
def test_missing_null_and_unrecognized_codes_remain_distinguishable(payload, state, code):
    adapter = GoodWePlus(CONFIG, CREDENTIALS)
    with pytest.raises(VendorRequestError) as raised:
        adapter.validate_response(payload)
    assert raised.value.diagnostic.code_state == state
    assert raised.value.diagnostic.vendor_code == code
    assert "PRIVATE_CANARY" not in raised.value.diagnostic.model_dump_json()


@pytest.mark.parametrize("status,code", [(401, "vendor_auth_or_permission_denied"),
    (403, "vendor_auth_or_permission_denied"), (429, "vendor_rate_limited"),
    (500, "vendor_http_error"), (404, "vendor_http_error")])
async def test_http_status_and_exact_operation_without_headers_body_or_identity(status, code):
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == HISTORY:
            return httpx.Response(status, headers={"secret": "HEADER_CANARY"},
                                  json={"code": "GY10001", "message": "MESSAGE_CANARY"})
        return reply(request)

    adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    try:
        with pytest.raises(VendorRequestError) as raised:
            await adapter.vendor_control_history(SERIAL, 1)
        failure = raised.value
        assert str(failure) == code
        assert failure.diagnostic.model_dump() == {"operation": "CONTROL_HISTORY",
            "stage": "HTTP_RESPONSE", "http_status": status, "vendor_code": None, "code_state": "ABSENT"}
        assert calls.count(HISTORY) == 1 and calls.count(LOGIN) == 1
        assert all(v not in failure.diagnostic.model_dump_json() for v in
                   (SERIAL, PLANT, "MESSAGE_CANARY", "HEADER_CANARY"))
    finally:
        await adapter.close()


async def test_business_failure_preserves_code_not_message_and_never_reauthenticates_or_retries():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == HISTORY:
            return httpx.Response(200, json={"code": "GY10001", "message": "PASSWORD_CANARY",
                                             "data": {"token": "PAYLOAD_CANARY"}})
        return reply(request)
    adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    try:
        with pytest.raises(VendorRequestError) as raised:
            await adapter.vendor_control_history(SERIAL, 1)
        assert raised.value.diagnostic.model_dump() == {"operation": "CONTROL_HISTORY",
            "stage": "BUSINESS_RESPONSE", "http_status": 200, "vendor_code": "GY10001", "code_state": "PRESENT"}
        assert adapter.access_token  # unknown business error is not token expiry
        assert calls.count(LOGIN) == 1 and calls.count(HISTORY) == 1
        assert "CANARY" not in raised.value.diagnostic.model_dump_json()
    finally:
        await adapter.close()


async def test_official_missing_parameter_code_is_not_permission_or_session_expiry():
    def handler(request):
        if request.url.path == HISTORY:
            return httpx.Response(200, json={"code": "P0214", "description": "SECRET_CANARY"})
        return reply(request)
    adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    try:
        with pytest.raises(VendorRequestError, match="vendor_request_missing_parameter") as raised:
            await adapter.vendor_control_history(SERIAL, 1)
        assert raised.value.diagnostic.vendor_code == "P0214"
        assert raised.value.diagnostic.operation == "CONTROL_HISTORY"
        assert adapter.access_token
        assert "SECRET_CANARY" not in raised.value.diagnostic.model_dump_json()
    finally:
        await adapter.close()


async def test_history_diagnosis_does_not_change_optional_monitoring_failure_contract():
    from solar_fleet.adapters.goodwe_plus import STATION_INFO
    def handler(request):
        if request.url.path == STATION_INFO:
            return httpx.Response(200, json={"code": "P0214"})
        return reply(request)
    adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    try:
        with pytest.raises(VendorRequestError, match="goodwe_plus_request_rejected") as raised:
            await adapter.read(STATION_INFO, body={}, params={"stationId": PLANT})
        assert raised.value.diagnostic.vendor_code == "P0214"
        assert raised.value.diagnostic.operation == "VENDOR_REQUEST"
        assert adapter.access_token
    finally:
        await adapter.close()


async def test_authentication_failure_is_not_mislabelled_as_history_request():
    calls = []
    def handler(request):
        calls.append(request.url.path)
        return httpx.Response(200, json={"code": "GY10002", "message": "ACCOUNT_CANARY"})
    adapter = GoodWePlus(CONFIG, CREDENTIALS, client=httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    adapter.plant_ids = {PLANT}
    adapter.device_routes = {SERIAL: (PLANT, "INVERTER")}
    adapter.inventory_ready = True
    adapter.station_metadata = {PLANT: {"timespan": -7}}
    try:
        with pytest.raises(VendorRequestError) as raised:
            await adapter.vendor_control_history(SERIAL, 1)
        assert raised.value.diagnostic.operation == "AUTHENTICATION"
        assert raised.value.diagnostic.vendor_code == "GY10002"
        assert calls == [LOGIN] and not adapter.access_token
    finally:
        await adapter.close()


@pytest.mark.parametrize("native_code", ["C0602", "C0607", "100002", 100002, "A0301"])
async def test_only_official_signin_codes_invalidate_session_without_replaying(native_code):
    calls = []
    def handler(request):
        calls.append(request.url.path)
        if request.url.path == HISTORY:
            return httpx.Response(200, json={"code": native_code, "description": "SECRET_CANARY"})
        return reply(request)
    adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    try:
        with pytest.raises(VendorRequestError, match="vendor_session_reauthentication_required") as raised:
            await adapter.vendor_control_history(SERIAL, 1)
        assert raised.value.diagnostic.vendor_code == str(native_code)
        assert raised.value.diagnostic.operation == "CONTROL_HISTORY"
        assert adapter.access_token is None
        assert calls.count(LOGIN) == calls.count(HISTORY) == 1
    finally:
        await adapter.close()


async def test_network_and_independent_failures_keep_per_request_context():
    async def fail(status):
        def handler(request):
            if request.url.path == HISTORY:
                if status is None:
                    raise httpx.ConnectError("SECRET_CANARY", request=request)
                return httpx.Response(status, json={})
            return reply(request)
        adapter = await discovered(httpx.AsyncClient(transport=httpx.MockTransport(handler)))
        try:
            with pytest.raises(VendorRequestError) as raised:
                await adapter.vendor_control_history(SERIAL, 1)
            return raised.value
        finally:
            await adapter.close()
    network, denied = await asyncio.gather(fail(None), fail(403))
    assert network.diagnostic.stage == "TRANSPORT" and network.diagnostic.http_status is None
    assert denied.diagnostic.http_status == 403
    assert "SECRET_CANARY" not in str(network)
    assert network.diagnostic.operation == denied.diagnostic.operation == "CONTROL_HISTORY"


def test_scoped_api_returns_bounded_diagnostic_without_persistence(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial, page):
        raise VendorRequestError("goodwe_plus_request_rejected", stage="BUSINESS_RESPONSE",
                                 http_status=200, vendor_code="GY10001", operation="CONTROL_HISTORY")
    adapter.vendor_control_history = read
    headers = login(local, "operator")
    before = list(ctl.store.db.iterdump())
    result = c.post(PATH, json={"page": 1}, headers=headers)
    assert result.status_code == 409
    assert set(result.json()) == {"error", "diagnostic"}
    assert VendorRequestDiagnostic.model_validate(result.json()["diagnostic"]).vendor_code == "GY10001"
    assert json.loads(result.text)["error"] == "goodwe_plus_request_rejected"
    assert before == list(ctl.store.db.iterdump())
    assert c.get("/api/commands").json() == []
