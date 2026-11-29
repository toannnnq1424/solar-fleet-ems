"""Synthetic SEMS+ log contract, scope and budget tests; no live requests."""

import asyncio
import copy
import json

import httpx
import pytest
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_control_history import HISTORY, parse_history, request_body
from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.budgets import Budgets
from solar_fleet.domain import SafetyError, VendorError
from solar_fleet.transport_guard import check_transport_guard, guarded_read

SERIAL = "fixture-inverter"
PLANT = "fixture-plant"


def row():
    return {
        "deviceSn": SERIAL, "plantId": PLANT, "operatorTime": "2026-10-23 10:30:00",
        "recordStatus": "unknown_native_status", "channel": "WEB",
        "controlItemLog": {"fixture_zero": 0, "fixture_missing": None},
        "operator": "CONTACT_CANARY@example.invalid", "address": "RAW_ADDRESS_CANARY",
        "raw": {"token": "RAW_SECRET_CANARY"}, "deviceTime": "2026-10-23T10:30:00Z",
        "orderId": "UNPROVEN_ORDER_CANARY",
    }


def payload():
    return {"dataList": [row()], "total": 1, "token": "TOP_SECRET_CANARY"}


def parse(data, page=1):
    return parse_history(data, serial=SERIAL, plant=PLANT, page=page)


async def discovered(client, *, budgets=None):
    adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client, budgets=budgets)
    await adapter.stations()
    await adapter.devices(PLANT)
    adapter.inventory_ready = True
    adapter.station_metadata = {PLANT: {"timespan": -7}}
    return adapter


def test_parser_preserves_issue_time_zero_missing_and_drops_private_raw_fields():
    result = parse(payload())
    assert result.entries[0].issued_at == "2026-10-23 10:30:00"
    assert result.entries[0].vendor_status == "unknown_native_status"
    assert [item.value for item in result.entries[0].items] == ["0", None]
    assert result.source_timestamp is None and result.control_eligible is False
    assert not any(word in result.model_dump_json() for word in (
        "CONTACT_CANARY", "RAW_ADDRESS_CANARY", "RAW_SECRET_CANARY", "TOP_SECRET_CANARY",
        "UNPROVEN_ORDER_CANARY", "deviceTime", "plantId", "operator\"", "address"))
    data = payload()
    data["dataList"][0].pop("plantId")
    assert parse(data).total == 1  # plant identity is optional, device identity is mandatory
    assert parse({"dataList": [], "total": 0}, page=100).entries == []


def test_legacy_rows_keep_original_wire_shape_without_callback_evidence():
    entry = parse(payload()).entries[0]
    assert entry.callback_evidence is None
    assert set(entry.model_dump()) == {"issued_at", "channel", "vendor_status", "items"}
    assert "callback_evidence" not in entry.model_dump_json()


async def test_callback_projection_uses_existing_read_only_single_page_request():
    calls = []
    native = {**row(), "recordStatus": "success", "requestId": "a1" * 16, "batchId": "b2" * 16,
              "req": json.dumps({"sn": SERIAL, "plant_id": PLANT, "function_name": "fixture_named"}),
              "resp": {"code": 0, "msg": "SUCCESS", "requestId": "a1" * 16},
              "callbackReq": {"rspCode": 0, "rspMsg": "Success", "sn": SERIAL,
                              "requestId": "a1" * 16, "batchId": "b2" * 16}}

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            assert req.method == "POST"
            assert json.loads(req.content) == request_body(SERIAL, PLANT, 1, -7)
            return envelope({"dataList": [native], "total": 1})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await adapter.vendor_control_history(SERIAL, 1)
        assert len(calls) == 1
        assert result.entries[0].callback_evidence.vendor_result == "reported_success"
        assert result.control_eligible is False and result.source_timestamp is None
        assert not adapter.control_history_lock.locked()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, PLANT, 1, -7))
        assert len(calls) == 1


@pytest.mark.parametrize("field,value", [
    ("deviceSn", None), ("deviceSn", "foreign"), ("deviceSn", ""),
    ("plantId", None), ("plantId", "foreign"),
])
def test_parser_fails_closed_on_missing_or_foreign_row_identity(field, value):
    data = payload()
    data["dataList"][0][field] = value
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse(data)


def test_parser_never_skips_foreign_row_on_mixed_page():
    data = payload()
    data["total"] = 2
    data["dataList"].append({**row(), "deviceSn": "foreign"})
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse(data)


@pytest.mark.parametrize("value", [None, True, "1", 1.0, -1, float("nan"), float("inf"), 2**53])
def test_parser_requires_strict_nonnegative_integer_total(value):
    data = payload()
    data["total"] = value
    with pytest.raises(VendorError, match="vendor_invalid_control_history"):
        parse(data)


@pytest.mark.parametrize("change", [
    "container", "missing_rows", "missing_total", "row_container", "missing_identity", "rows",
    "controls", "control_container", "nested_value", "infinite_value", "large_integer", "label",
    "value", "status", "issue_time", "numeric_issue_time", "channel", "inconsistent_total",
])
def test_parser_rejects_malformed_and_oversized_payloads_without_leaking_input(change):
    data = payload()
    native = data["dataList"][0]
    if change == "container":
        data = []
    if change == "missing_rows":
        data.pop("dataList")
    if change == "missing_total":
        data.pop("total")
    if change == "row_container":
        data["dataList"] = [None]
    if change == "missing_identity":
        native.pop("deviceSn")
    if change == "rows":
        data.update(dataList=[row()] * 16, total=16)
    if change == "controls":
        native["controlItemLog"] = {str(i): i for i in range(17)}
    if change == "control_container":
        native["controlItemLog"] = []
    if change == "nested_value":
        native["controlItemLog"] = {"fixture": {"token": "SECRET_CANARY"}}
    if change == "infinite_value":
        native["controlItemLog"] = {"fixture": float("inf")}
    if change == "large_integer":
        native["controlItemLog"] = {"fixture": 10**1000}
    if change == "label":
        native["controlItemLog"] = {"SECRET_CANARY" * 30: 0}
    if change == "value":
        native["controlItemLog"] = {"fixture": "SECRET_CANARY" * 50}
    if change == "status":
        native["recordStatus"] = "SECRET_CANARY" * 30
    if change == "issue_time":
        native["operatorTime"] = "SECRET_CANARY" * 20
    if change == "numeric_issue_time":
        native["operatorTime"] = 1792740000000
    if change == "channel":
        native["channel"] = "UNPROVEN_CHANNEL"
    if change == "inconsistent_total":
        data["total"] = 0
    with pytest.raises(VendorError) as error:
        parse(data)
    assert "SECRET_CANARY" not in str(error.value) and "input_value" not in str(error.value)


def test_parser_bounds_allow_sixteen_scalar_pairs_and_redact_all_display_text():
    data = payload()
    native = data["dataList"][0]
    native["operatorTime"] = "token=ISSUE_SECRET"
    native["recordStatus"] = "token=STATUS_SECRET"
    native["controlItemLog"] = {
        "password": "VALUE_SECRET", "token=LABEL_SECRET": "VALUE_SECRET",
        "fixture_bool": False, "fixture_float": 0.5,
        **{f"fixture_{i}": None for i in range(12)},
    }
    result = parse(data)
    assert len(result.entries[0].items) == 16
    assert [item.value for item in result.entries[0].items][2:4] == ["false", "0.5"]
    assert not any(secret in result.model_dump_json() for secret in (
        "ISSUE_SECRET", "STATUS_SECRET", "LABEL_SECRET", "VALUE_SECRET"))


async def test_exact_single_request_per_page_no_cache_no_general_read_escape_and_device_budget():
    calls = []

    def handle(req):
        calls.append(req)
        if req.url.path == HISTORY:
            body = json.loads(req.content)
            assert req.method == "POST" and not req.url.query
            assert req.url.host == "hk-gateway.semsportal.com"
            assert body == request_body(SERIAL, PLANT, body["current"], -7)
            return envelope({"dataList": [row()], "total": 1500})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        for page in (1, 100, 1):
            result = await adapter.vendor_control_history(SERIAL, page)
            assert result.page == page and result.page_size == 15
        reads = [req for req in calls if req.url.path == HISTORY]
        assert len(reads) == 3
        assert len(adapter.budgets.events[f"device:{SERIAL}"]) == 3
        before = len(calls)
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, PLANT, 1))
        for serial in ("foreign", "fixture-battery", "fixture-logger", "fixture-meter"):
            with pytest.raises(VendorError, match="device_discovery_required" if serial == "foreign" else
                               "vendor_control_history_unavailable"):
                await adapter.vendor_control_history(serial, 1)
        for page in (True, "1", 0, 101):
            with pytest.raises(VendorError):
                await adapter.vendor_control_history(SERIAL, page)
        adapter.inventory_ready = False
        with pytest.raises(VendorError):
            await adapter.vendor_control_history(SERIAL, 1)
        assert len(calls) == before


@pytest.mark.parametrize("failure", ["budget", "rate_limit", "auth", "business", "missing_data", "json"])
async def test_transport_failure_does_not_retry_fallback_or_reuse_permit(failure):
    calls = []

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            if failure == "rate_limit":
                return envelope({}, "GY0429")
            if failure == "auth":
                return httpx.Response(403)
            if failure == "business":
                return envelope({}, "denied")
            if failure == "missing_data":
                return httpx.Response(200, json={"code": "00000"})
            if failure == "json":
                return httpx.Response(200, text="SECRET_CANARY")
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client, budgets=Budgets(device_per_minute=1))
        if failure == "budget":
            await adapter.vendor_control_history(SERIAL, 1)
            calls.clear()
        with pytest.raises(VendorError):
            await adapter.vendor_control_history(SERIAL, 1)
        assert len(calls) == (0 if failure == "budget" else 1)
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, PLANT, 1))
        assert not adapter.control_history_lock.locked()
        if failure == "rate_limit":
            with pytest.raises(VendorError, match="vendor_backoff_active"):
                await adapter.vendor_control_history(SERIAL, 1)
            assert len(calls) == 1


@pytest.mark.parametrize("boundary", ["auth", "io_lock", "budget", "response", "cancel"])
async def test_scope_and_context_revalidated_at_every_wait_and_after_response(boundary):
    calls, allowed = [], True

    def guard():
        if not allowed:
            raise SafetyError("synthetic_authority_revoked")

    async def handle(req):
        nonlocal allowed
        if req.url.path == HISTORY:
            calls.append(req)
            if boundary == "cancel":
                raise asyncio.CancelledError()
            if boundary == "response":
                allowed = False
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        if boundary == "auth":
            adapter.invalidate_auth()
            await adapter.auth_lock.acquire()
        if boundary == "io_lock":
            await adapter.io_lock.acquire()
        if boundary == "budget":
            original = adapter.budgets.acquire

            async def revoke(*args):
                nonlocal allowed
                await original(*args)
                allowed = False

            adapter.budgets.acquire = revoke
        task = asyncio.create_task(guarded_read(guard, adapter.vendor_control_history, SERIAL, 1))
        if boundary in ("auth", "io_lock"):
            await asyncio.sleep(0)
            allowed = False
            (adapter.auth_lock if boundary == "auth" else adapter.io_lock).release()
        with pytest.raises(asyncio.CancelledError if boundary == "cancel" else SafetyError):
            await task
        assert len(calls) == (1 if boundary in ("response", "cancel") else 0)
        assert not adapter.control_history_lock.locked()
        assert not adapter.io_lock.locked()
        check_transport_guard()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(HISTORY, body=request_body(SERIAL, PLANT, 1))


async def test_route_revoked_during_budget_wait_never_reaches_network():
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        original = adapter.budgets.acquire

        async def revoke(*args):
            await original(*args)
            adapter.device_routes[SERIAL] = ("foreign", "INVERTER")

        adapter.budgets.acquire = revoke
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.vendor_control_history(SERIAL, 1)
        assert not adapter.control_history_lock.locked()


async def test_permit_cannot_be_inherited_by_child_task_or_reused_and_body_is_frozen():
    calls = []

    def handle(req):
        if req.url.path == HISTORY:
            calls.append(req)
            assert json.loads(req.content) == request_body(SERIAL, PLANT, 1, -7)
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original_read, original_auth = adapter.read, adapter.authenticate

        async def wrapped(path, **kwargs):
            if path == HISTORY:
                with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                    await asyncio.create_task(original_read(path, **copy.deepcopy(kwargs)))

                async def authenticate():
                    token = await original_auth()
                    kwargs["body"]["queryConditions"][0]["matchValue"] = "foreign"
                    with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                        await original_read(path, body=request_body(SERIAL, PLANT, 1))
                    return token

                adapter.authenticate = authenticate
            return await original_read(path, **kwargs)

        adapter.read = wrapped
        await adapter.vendor_control_history(SERIAL, 1)
        assert len(calls) == 1


@pytest.mark.parametrize("change", ["filters", "page", "size", "params", "plant", "sn", "span", "span_bool"])
async def test_permit_rejects_modified_request_before_network(change):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        original_read = adapter.read

        async def tamper(path, **kwargs):
            body = kwargs["body"]
            if change == "filters":
                body["queryConditions"].append({"column": "operator", "matchValue": "foreign"})
            if change == "page":
                body["current"] = True
            if change == "size":
                body["size"] = 100
            if change == "params":
                kwargs["params"] = {"timespan": 0}
            if change == "plant":
                body["queryConditions"][0]["matchValue"] = "foreign"
            if change == "sn":
                body["queryConditions"][1]["matchValue"] = "foreign"
            if change == "span":
                body["timespan"] = 14
            if change == "span_bool":
                body["timespan"] = True
            return await original_read(path, **kwargs)

        adapter.read = tamper
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.vendor_control_history(SERIAL, 1)
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await original_read(HISTORY, body=request_body(SERIAL, PLANT, 1))


@pytest.mark.parametrize("span", [-14, -7, -5.75, 0, 5.5, 14])
async def test_history_sends_exact_vendor_timespan_not_host_timezone(span):
    calls = []
    def handle(req):
        if req.url.path == HISTORY:
            calls.append(json.loads(req.content))
            return envelope({"dataList": [], "total": 0})
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        adapter.station_metadata = {PLANT: {"timespan": span}}
        result = await adapter.vendor_control_history(SERIAL, 1)
        assert result.entries == []
        assert calls == [request_body(SERIAL, PLANT, 1, span)]


@pytest.mark.parametrize("span", [None, True, "-7", float("nan"), float("inf"), -15, 15, 10**1000])
async def test_missing_invalid_metadata_uses_one_scoped_info_read_and_no_history_default(span):
    calls = []
    def handle(req):
        calls.append(req.url.path)
        if req.url.path.endswith('/portal/stations/basic/info'):
            assert dict(req.url.params) == {"stationId": PLANT}
            return httpx.Response(200, content=json.dumps({"code": "00000", "data": {
                "stationId": PLANT, "timespan": span}}), headers={"Content-Type": "application/json"})
        if req.url.path == HISTORY:
            raise AssertionError("Missing timezone must never send a history request")
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        adapter.station_metadata = {}
        with pytest.raises(VendorError, match="vendor_control_history_timespan_required"):
            await adapter.vendor_control_history(SERIAL, 1)
        assert sum(path.endswith('/portal/stations/basic/info') for path in calls) == 1
        assert HISTORY not in calls


async def test_explicit_metadata_lookup_reuses_scoped_cache_and_preserves_zero():
    calls = []
    def handle(req):
        if req.url.path.endswith('/portal/stations/basic/info'):
            calls.append("info")
            return envelope({"stationId": PLANT, "timespan": 0})
        if req.url.path == HISTORY:
            calls.append(json.loads(req.content)["timespan"])
            return envelope({"dataList": [], "total": 0})
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        adapter.station_metadata = {}
        await adapter.vendor_control_history(SERIAL, 1)
        await adapter.vendor_control_history(SERIAL, 2)
        assert calls == ["info", 0, 0]


async def test_changed_vendor_timespan_during_auth_fails_before_history_network():
    calls = []
    def handle(req):
        calls.append(req.url.path)
        return reply(req)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original = adapter.authenticate
        async def auth():
            adapter.station_metadata = {PLANT: {"timespan": 7}}
            return await original()
        adapter.authenticate = auth
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.vendor_control_history(SERIAL, 1)
        assert HISTORY not in calls


async def test_no_foreign_station_information_reused_for_history():
    import time
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        adapter.station_metadata = {}
        adapter.info_cache = {PLANT: (time.monotonic()+900, {"stationId": "foreign", "timespan": -7})}
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.vendor_control_history(SERIAL, 1)
