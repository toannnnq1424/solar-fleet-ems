"""Official contract field names, synthetic payloads, httpx MockTransport only."""

import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from solar_fleet.adapters.deye import CONTRACTS, Budgets, Deye, source_time
from solar_fleet.budgets import LocalRateBudgetExhausted
from solar_fleet.catalog import capabilities
from solar_fleet.control import fresh
from solar_fleet.domain import SafetyError, VendorCall, VendorError, utcnow
from solar_fleet.transport_guard import guarded_read

SYNTHETIC_CREDENTIALS = {
    "app_id": "SIM-APP",
    "app_secret": "SIM-SECRET",
    "password_sha256": "a" * 64,
    "identity_field": "email",
    "identity_value": "simulator@example.invalid",
}


def make(handler):
    return Deye(
        {"id": "sim", "region": "eu"},
        SYNTHETIC_CREDENTIALS,
        client=httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False),
        budgets=Budgets(1000, 1000, 1000),
    )


def ok(**kwargs):
    return httpx.Response(200, json={"success": True, "code": 1000000, **kwargs})


def auth(request):
    if request.url.path.endswith("/account/token"):
        return ok(accessToken="SIM-TOKEN", expiresIn=3600)


@pytest.mark.parametrize("capacity,expected", [(456, 456.0), (0, 0.0), (True, None), (-1, None), ("456", None)])
async def test_station_report_uses_scoped_directory_pv_capacity(capacity, expected):
    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[
                {"id": 10, "name": "Fixture plant", "installedCapacity": capacity},
                {"id": 20, "name": "Other plant", "installedCapacity": 98},
            ], total=2)
        assert request.url.path.endswith("/station/latest") and json.loads(request.content) == {"stationId": 10}
        return ok(stationId=10, generationPower=0)

    adapter = make(handler)
    try:
        await adapter.stations()
        report = await adapter.station_report("10")
        assert report.pv_capacity_kw == expected
        assert report.power == {"pv_w": 0}
        assert not report.periods
    finally:
        await adapter.close()


@pytest.mark.parametrize("stamp_format", ["iso", "unix_seconds", "unix_milliseconds", "naive", "boolean"])
async def test_station_trend_reads_exact_scope_and_preserves_watts(stamp_format):
    from datetime import UTC, datetime

    start = datetime(2026, 11, 28, 1, tzinfo=UTC)
    end = datetime(2026, 11, 28, 2, tzinfo=UTC)
    calls = []
    encode = {
        "iso": lambda stamp: stamp.isoformat(),
        "unix_seconds": lambda stamp: float(stamp.timestamp()),
        "unix_milliseconds": lambda stamp: stamp.timestamp() * 1000,
        "naive": lambda stamp: stamp.replace(tzinfo=None).isoformat(),
        "boolean": lambda _stamp: True,
    }[stamp_format]

    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "name": "Fixture plant"}], total=1)
        assert request.url.path.endswith("/station/history/power")
        calls.append(json.loads(request.content))
        return ok(stationDataItems=[
            {"timeStamp": encode(start), "generationPower": 0},
            {"timeStamp": encode(end), "generationPower": 750},
        ], total=2)

    adapter = make(handler)
    try:
        await adapter.stations()
        with pytest.raises(VendorError, match="station_discovery_required"):
            await adapter.read_station_trend("99", start, end)
        if stamp_format not in {"iso", "unix_seconds"}:
            with pytest.raises(VendorError, match="^vendor_invalid_station_trend$"):
                await adapter.read_station_trend("10", start, end)
            return
        report = await adapter.read_station_trend("10", start, end)
        assert calls == [{"stationId": 10, "startTimestamp": int(start.timestamp()), "endTimestamp": int(end.timestamp())}]
        assert report.scale == "W" and [point.value for point in report.points] == [0, 750]
    finally:
        await adapter.close()


@pytest.mark.parametrize("rows,total,expected", [
    ([], 0, 0),
    ([{"alertId": "SIM-1", "status": 1}, {"alertId": "SIM-2", "status": 0}], 2, 1),
    ([{"alertId": "SIM-1", "status": 1}], 2, None),
    ([{"alertId": "SIM-1", "status": True}], 1, None),
])
async def test_station_open_alarms_requires_complete_unique_scoped_records(rows, total, expected):
    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "name": "Synthetic plant"}], total=1)
        assert request.url.path.endswith("/station/alertList")
        query = json.loads(request.content)
        assert query["stationId"] == 10 and query["page"] == 1
        assert query["endTimestamp"] - query["startTimestamp"] == 31 * 86400
        return ok(stationAlertItems=[{"alertStartTime": query["startTimestamp"], **row} for row in rows], total=total)

    adapter = make(handler)
    try:
        await adapter.stations()
        if expected is None:
            with pytest.raises(VendorError, match="vendor_invalid_station_alert_page"):
                await adapter.read_station_open_alarms("10", utcnow())
        else:
            result = await adapter.read_station_open_alarms("10", utcnow())
            assert result.count == expected and result.coverage == "opened_last_31_days"
    finally:
        await adapter.close()


@pytest.mark.asyncio
async def test_auth_uses_explicit_region_and_sha256_no_browser_token():
    requests = []

    def handler(request):
        requests.append(request)
        if request.url.path.endswith("/token"):
            body = json.loads(request.content)
            assert request.url.host == "eu1-developer.deyecloud.com"
            assert request.url.params["appId"] == "SIM-APP"
            assert body["password"] == "a" * 64 and body["appSecret"] == "SIM-SECRET"
            assert "Authorization" not in request.headers
            return ok(accessToken="Bearer SIM-TOKEN", expiresIn=3600)
        assert request.headers["authorization"] == "Bearer SIM-TOKEN"
        return ok(stationList=[], total=0)

    client = make(handler)
    assert await client.stations() == []
    await client.stations()
    assert len(requests) == 3
    client.expires_at = 0
    await client.stations()
    assert len(requests) == 5  # Re-auth using documented token endpoint, no invented refresh request.
    await client.close()


@pytest.mark.asyncio
async def test_pagination_does_not_stop_at_short_page_when_total_requires_more():
    seen = []

    def handler(request):
        if result := auth(request):
            return result
        body = json.loads(request.content)
        seen.append(body["page"])
        return ok(stationList=[{"id": body["page"], "name": "SIMULATOR"}], total=3)

    client = make(handler)
    assert len(await client.stations()) == 3 and seen == [1, 2, 3]
    await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("problem", ["repeat", "incomplete"])
async def test_broken_pagination_fails_explicitly(problem):
    def handler(request):
        if result := auth(request):
            return result
        page = json.loads(request.content)["page"]
        rows = [{"id": 1}] if problem == "repeat" or page == 1 else []
        return ok(stationList=rows, total=3)

    client = make(handler)
    with pytest.raises(VendorError, match="pagination|repeated_page"):
        await client.stations()
    await client.close()


@pytest.mark.asyncio
async def test_latest_batches_at_ten():
    sizes = []

    def handler(request):
        if result := auth(request):
            return result
        rows = json.loads(request.content)["deviceList"]
        sizes.append(len(rows))
        return ok(deviceDataList=[{"deviceSn": sn, "dataList": []} for sn in rows])

    client = make(handler)
    rows = await client.latest([f"SIM-{i}" for i in range(23)])
    assert len(rows) == 23 and sizes == [10, 10, 3]
    await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("dynamic,include_time", [(False, True), (True, False), (True, True)])
async def test_cloud_configuration_is_visible_without_admitting_it_for_control(device, dynamic, include_time):
    now = int(utcnow().timestamp())
    paths = []

    def handler(request):
        if result := auth(request):
            return result
        path = request.url.path
        paths.append(path)
        if path.endswith("/dynamicControl/readResult"):
            assert json.loads(request.content) == {"orderId": 999}
            times = {"lastUpdateTime": now} if include_time else {}
            return ok(status="666", maxChargeCurrent=35, **times)
        if path.endswith("/dynamicControl/read"):
            return ok(orderId=999)
        if path.endswith("/config/battery"):
            return ok(maxChargeCurrent=20, updateTime=now)
        if path.endswith("/config/system"):
            return ok(workMode="ZERO_EXPORT_TO_LOAD", updateTime=now - 600)
        return ok()

    client = make(handler)
    try:
        config = await client.configuration(device, dynamic_read=dynamic, dynamic_poll_interval=0)
        assert config.values == {"workMode": "ZERO_EXPORT_TO_LOAD", "maxChargeCurrent": 35 if dynamic else 20}
        assert any("/dynamicControl/" in path for path in paths) == dynamic
        assert not config.freshness_verified and config.device_timestamp is None
        with pytest.raises(SafetyError, match="device_readback_freshness_unverified"):
            fresh(config, device=device)
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_single_configuration_group_is_targeted_and_keeps_zero(device):
    paths = []

    def handler(request):
        if result := auth(request):
            return result
        paths.append(request.url.path)
        assert json.loads(request.content) == {"deviceSn": device.vendor_id}
        return ok(deviceSn=device.vendor_id if len(paths) == 1 else "foreign", maxChargeCurrent=0)

    client = make(handler)
    try:
        result = await client.configuration(device, group="battery")
        assert result.values == {"maxChargeCurrent": 0}
        assert not result.freshness_verified
        with pytest.raises(VendorError, match="adapter_feature_not_implemented"):
            await client.configuration(device, group="custom")
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await client.configuration(device, group="system")
        assert paths == ["/v1.0/config/battery", "/v1.0/config/system"]
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_dynamic_control_read_polls_until_666_ignoring_intermediate_success():
    # Sequence of statuses: 100 (pending), 100 (pending), 300 (executing), 666 (completed)
    status_seq = iter(["100", "100", "300", "666"])
    poll_count = 0

    def handler(request):
        nonlocal poll_count
        if result := auth(request):
            return result
        path = request.url.path
        if path.endswith("/dynamicControl/readResult"):
            poll_count += 1
            st = next(status_seq)
            # Deye API returns success: True for HTTP call even when order status is pending
            return ok(status=st, maxSellPower=8000)
        if path.endswith("/dynamicControl/read"):
            return ok(orderId=12345)
        return ok()

    client = make(handler)
    res = await client.dynamic_control_read("TEST-SN", poll_interval=0, max_attempts=10)
    assert res["status"] == "666"
    assert poll_count == 4
    await client.close()


@pytest.mark.asyncio
async def test_dynamic_read_reuses_one_order_when_result_is_initially_unavailable():
    requests = []

    def handler(request):
        if (result := auth(request)) is not None:
            return result
        body = json.loads(request.content)
        requests.append(body)
        if request.url.path.endswith("/dynamicControl/read"):
            return ok(code="1106000", orderId=712)
        if len(requests) == 2:
            return httpx.Response(200, json={"code": "2104013", "success": False, "msg": "synthetic"})
        return ok(maxSellPower=0)

    client = make(handler)
    try:
        result = await client.dynamic_control_read("TEST-SN", poll_interval=0, max_attempts=2)
        assert result["maxSellPower"] == 0
        assert result["orderId"] == 712
        assert requests == [{"deviceSn": "TEST-SN"}, {"orderId": 712}, {"orderId": 712}]
    finally:
        await client.close()


@pytest.mark.parametrize("interruption", [None, "identity", "cancelled"])
async def test_explicit_configuration_waits_for_the_accepted_order(monkeypatch, device, interruption):
    now = 0.0
    authorized = True
    calls = []
    delays = []

    async def sleep(delay):
        nonlocal now, authorized
        delays.append(delay)
        now += delay
        if delay == 59:
            if interruption == "cancelled":
                raise asyncio.CancelledError
            authorized = interruption != "identity"

    def guard():
        if not authorized:
            raise SafetyError("vendor_read_context_changed")

    def handler(request):
        if result := auth(request):
            return result
        calls.append((request.url.path, json.loads(request.content), now))
        if request.url.path.endswith("/read"):
            return ok(code="1106000", orderId="712")
        if len(calls) == 2:
            return httpx.Response(200, json={"code": "2104013", "success": False})
        return ok(maxChargeCurrent=0)

    monkeypatch.setattr("solar_fleet.budgets.time", SimpleNamespace(monotonic=lambda: now))
    monkeypatch.setattr("solar_fleet.adapters.deye.asyncio.sleep", sleep)
    client = make(handler)
    # Authentication and submission fill the real local budget. The first
    # lookup can go out only after the minute window opens again.
    client.budgets = Budgets(2, 2, 1)
    try:
        expected = [("/v1.0/strategy/dynamicControl/read", {"deviceSn": device.vendor_id}, 0)]
        call = guarded_read(guard, client.configuration_by_request, device)
        if interruption == "identity":
            with pytest.raises(SafetyError, match="vendor_read_context_changed"):
                await call
        elif interruption == "cancelled":
            with pytest.raises(asyncio.CancelledError):
                await call
        else:
            config = await call
            assert config.values == {"maxChargeCurrent": 0}
            assert not config.freshness_verified and config.device_timestamp is None
            expected += [("/v1.0/strategy/dynamicControl/readResult", {"orderId": 712}, t) for t in (60.5, 62)]
        assert calls == expected
        assert delays == ([1.5, 59] if interruption else [1.5, 59, 1.5])
        assert not client.requested_configuration_lock.locked()
    finally:
        await client.close()


@pytest.mark.parametrize("mode", ["submission", "deadline", "readback"])
async def test_local_budget_error_propagates_when_waiting_is_outside_scope(monkeypatch, device, mode):
    paths = []
    delays = []

    async def sleep(delay):
        delays.append(delay)

    def handler(request):
        paths.append(request.url.path)
        if result := auth(request):
            return result
        assert request.url.path in {"/v1.0/config/system", "/v1.0/strategy/dynamicControl/read"}
        return ok(orderId=712)

    monkeypatch.setattr("solar_fleet.budgets.time", SimpleNamespace(monotonic=lambda: 0.0))
    monkeypatch.setattr("solar_fleet.adapters.deye.REQUESTED_CONFIGURATION_TIMEOUT_SECONDS", 5)
    monkeypatch.setattr("solar_fleet.adapters.deye.asyncio.sleep", sleep)
    client = make(handler)
    client.budgets = Budgets({"submission": 1, "deadline": 2, "readback": 3}[mode], 10, 10)
    try:
        with pytest.raises(LocalRateBudgetExhausted) as error:
            if mode == "readback":
                await client.configuration(device, group="system", dynamic_read=True, dynamic_poll_interval=0)
            else:
                await client.configuration_by_request(device)
        assert error.value.retry_after == 60
        expected = ["/v1.0/account/token"]
        if mode == "readback":
            expected.append("/v1.0/config/system")
        if mode != "submission":
            expected.append("/v1.0/strategy/dynamicControl/read")
        assert paths == expected
        assert delays == ([1.5] if mode == "deadline" else [])
        assert not client.requested_configuration_lock.locked()
    finally:
        await client.close()


@pytest.mark.parametrize("stall_at", ["read", "readResult"])
async def test_explicit_configuration_deadline_cancels_inflight_request(monkeypatch, device, stall_at):
    operations = []
    stalled = asyncio.Event()

    async def handler(request):
        if result := auth(request):
            return result
        operation = request.url.path.rsplit("/", 1)[-1]
        operations.append(operation)
        if operation == stall_at:
            await stalled.wait()
        return ok(orderId=712)

    client = make(handler)
    read = client.dynamic_control_read

    async def fast_read(serial, **kwargs):
        return await read(serial, poll_interval=0, **kwargs)

    monkeypatch.setattr(client, "dynamic_control_read", fast_read)
    monkeypatch.setattr("solar_fleet.adapters.deye.REQUESTED_CONFIGURATION_TIMEOUT_SECONDS", 0.1)
    try:
        with pytest.raises(VendorError, match="dynamic_read_timeout"):
            await client.configuration_by_request(device)
        assert operations == (["read"] if stall_at == "read" else ["read", "readResult"])
        assert not client.requested_configuration_lock.locked()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_dynamic_control_read_raises_on_hardware_failure():
    from solar_fleet.domain import VendorError

    def handler(request):
        if result := auth(request):
            return result
        path = request.url.path
        if path.endswith("/dynamicControl/readResult"):
            return ok(status="400")
        if path.endswith("/dynamicControl/read"):
            return ok(orderId=12345)
        return ok()

    client = make(handler)
    with pytest.raises(VendorError, match="dynamic_read_failed"):
        await client.dynamic_control_read("TEST-SN", poll_interval=0, max_attempts=5)
    await client.close()




@pytest.mark.asyncio
async def test_acceptance_does_not_imply_success_and_order_codes_are_mapped():
    codes = iter([0, 100, 300, 400, 500, 666, 999])
    calls = []

    def handler(request):
        calls.append(request)
        if result := auth(request):
            return result
        if request.method == "GET":
            return ok(status=next(codes))
        assert json.loads(request.content)["paramterType"] == "MAX_CHARGE_CURRENT"
        return ok(orderId=7, connectionStatus=0)

    client = make(handler)
    ack = await client.send(
        VendorCall(
            path="/v1.0/order/battery/parameter/update",
            body={"deviceSn": "SIM", "paramterType": "MAX_CHARGE_CURRENT", "value": 20},
        )
    )
    assert ack.order_id == "7" and not ack.online
    results = [(await client.order("7")).state for _ in range(7)]
    assert results == ["PENDING", "PENDING", "PENDING", "CANCELLED", "FAILED", "SUCCEEDED", "PENDING"]
    await client.close()


@pytest.mark.asyncio
async def test_write_timeout_has_no_retry():
    writes = []

    def handler(request):
        if result := auth(request):
            return result
        writes.append(request)
        raise httpx.ReadTimeout("SIM-SECRET should never be exposed")

    client = make(handler)
    with pytest.raises(VendorError, match="vendor_network_outcome_unknown") as exc:
        await client.send(
            VendorCall(
                path="/v1.0/order/sys/workMode/update", body={"deviceSn": "SIM", "workMode": "SELLING_FIRST"}
            )
        )
    assert len(writes) == 1 and "SIM-SECRET" not in str(exc.value)
    await client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [302, 401, 403, 429, 500])
async def test_http_errors_do_not_leak_secrets_or_follow_redirect(status):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(
            status,
            headers={"location": "https://example.invalid/steal", "retry-after": "60"},
            text="SIM-SECRET",
        )

    client = make(handler)
    with pytest.raises(VendorError) as exc:
        await client.stations()
    assert "SIM-SECRET" not in str(exc.value) and len(calls) == 1
    if status == 429:
        with pytest.raises(VendorError, match="backoff"):
            await client.stations()
        assert len(calls) == 1
    await client.close()


@pytest.mark.asyncio
async def test_error_body_and_false_success_are_not_accepted():
    client = make(
        lambda request: httpx.Response(
            200, json={"success": False, "msg": "SIM-SECRET", "accessToken": "SIM-SECRET"}
        )
    )
    with pytest.raises(VendorError, match="vendor_request_rejected"):
        await client.stations()
    await client.close()


@pytest.mark.asyncio
async def test_read_surface_rejects_every_mutation_before_network():
    client = make(lambda request: pytest.fail("network must not be reached"))
    for path, contract in CONTRACTS.items():
        if contract["mode"] in ("CONTROL", "LOCKED_ADMIN"):
            with pytest.raises(VendorError):
                await client.read(path, {})
    with pytest.raises(VendorError, match="raw_control_locked"):
        await client.send(VendorCall(path="/v1.0/order/customControl", body={}))
    await client.close()


def test_contract_rejects_lookalike_parameter_spelling():
    with pytest.raises(VendorError):
        Deye.validate(
            "/v1.0/order/battery/parameter/update",
            {"deviceSn": "SIM", "parameterType": "MAX_CHARGE_CURRENT", "value": 20},
        )


def test_no_shipping_capability_becomes_verified_due_to_web_evidence(device):
    all_caps = capabilities(device)
    assert len(all_caps) == 34 and all(c.state == "UNKNOWN" and not c.hardware_verified for c in all_caps)


@pytest.mark.parametrize("value", [None, "2026-09-13", 1789260000000, True, -1])
def test_ambiguous_timestamps_are_unknown(value):
    assert source_time(value) is None


@pytest.mark.asyncio
async def test_budgets_cover_vendor_account_and_device():
    budget = Budgets(3, 2, 1)
    await budget.acquire("A", ["1"])
    with pytest.raises(VendorError):
        await budget.acquire("A", ["1"])
    await budget.acquire("A", ["2"])
    with pytest.raises(VendorError):
        await budget.acquire("A", ["3"])
    with pytest.raises(VendorError):
        await budget.acquire("B", ["1"])  # Same physical target through another account shares its budget.
    await budget.acquire("B", ["4"])
    with pytest.raises(VendorError):
        await budget.acquire("C", ["1"])


@pytest.mark.asyncio
async def test_retry_after_covers_all_saturated_scopes(monkeypatch):
    now = 0.0
    monkeypatch.setattr("solar_fleet.budgets.time", SimpleNamespace(monotonic=lambda: now))
    budget = Budgets(5, 1, 1)
    await budget.acquire("A", ["earlier"])
    now = 20
    await budget.acquire("B", ["later"])
    now = 45
    with pytest.raises(LocalRateBudgetExhausted) as error:
        await budget.acquire("A", ["later"])
    assert error.value.retry_after == 35
    now = 80
    await budget.acquire("A", ["later"])


@pytest.mark.asyncio
async def test_vendor_budget_saturation_does_not_leak_to_other_vendors():
    budget = Budgets(2, 2, 1)
    deye = budget.for_vendor("Deye")
    another_deye = budget.for_vendor("Deye")
    await deye.acquire("same-account-label", ["same-serial"])
    with pytest.raises(VendorError, match="local_rate_budget_exhausted"):
        await another_deye.acquire("other-account", ["same-serial"])
    await another_deye.acquire("other-account", ["different-serial"])
    with pytest.raises(VendorError, match="local_rate_budget_exhausted"):
        await deye.acquire("another-account", [])

    for vendor in ("GoodWe", "SVE"):
        await budget.for_vendor(vendor).acquire("same-account-label", ["same-serial"])


@pytest.mark.asyncio
async def test_duplicate_integrations_share_account_budget():
    shared = Budgets(100, 1, 100)
    a = make(lambda request: ok(accessToken="SIM-TOKEN", expiresIn=3600))
    b = make(lambda request: ok(accessToken="SIM-TOKEN", expiresIn=3600))
    a.budgets = b.budgets = shared
    b.integration = {"id": "second-integration", "region": "eu"}
    await a.authenticate()
    with pytest.raises(VendorError, match="local_rate_budget_exhausted"):
        await b.authenticate()
    await a.close()
    await b.close()


def test_host_cannot_be_overridden():
    with pytest.raises(VendorError, match="unsupported_data_center"):
        Deye({"id": "sim", "region": "https://example.invalid"}, SYNTHETIC_CREDENTIALS)


@pytest.mark.asyncio
@pytest.mark.parametrize("include_total", [True, False])
async def test_station_devices_only_links_unique_direct_collectors_in_the_same_station(include_total):
    def row(device_id, serial, **extra):
        return {"stationId": 7, "deviceId": device_id, "deviceSn": serial, "deviceType": "INVERTER", **extra}

    collector = {"deviceId": 2, "deviceSn": "collector", "deviceType": "COLLECTOR",
                 "collectionTime": 1_700_000_000}
    vendor_rows = [
        collector,
        row(4, "attached", parentId=2),
        row(8, "missing-parent", parentId=9),
        row(10, "duplicate-parent", parentId=11),
        {**row(11, "collector-a"), "deviceType": "COLLECTOR"},
        {**row(11, "collector-b"), "deviceType": "COLLECTOR"},
        {**row(12, "nested-collector", parentId=2), "deviceType": "COLLECTOR"},
        row(13, "unsafe-raw", parentId=True, reportedRelationship={"parent_serial": "collector"}),
        row(14, "inverter-parent", parentId=4),
    ]

    def handler(request):
        if response := auth(request):
            return response
        assert request.url.path == "/v1.0/station/device"
        assert json.loads(request.content)["stationIds"] == [7]
        count = {"total": len(vendor_rows)} if include_total else {}
        return ok(deviceListItems=vendor_rows, **count)

    adapter = make(handler)
    try:
        records = await adapter.devices(7)
    finally:
        await adapter.close()
    assert len(records) == len(vendor_rows)
    assert records[0] == collector
    linked = {r["deviceSn"]: r["reportedRelationship"] for r in records if "reportedRelationship" in r}
    assert linked == {"attached": {"parent_serial": "collector", "evidence_ids": ["DEYE_API_001"]}}


@pytest.mark.asyncio
@pytest.mark.parametrize("reported_station", [2, "1", 1.0, True, None])
async def test_station_devices_rejects_conflicting_station_identity_on_later_page(reported_station):
    pages = []

    def handler(request):
        if response := auth(request):
            return response
        assert request.url.path == "/v1.0/station/device"
        body = json.loads(request.content)
        assert body["stationIds"] == [1]
        page = body["page"]
        pages.append(page)
        if page == 1:
            row = {"deviceSn": "inverter", "deviceType": "INVERTER", "deviceId": 1, "stationId": 1}
        else:
            assert page == 2
            row = {"deviceSn": "collector", "deviceType": "COLLECTOR", "deviceId": 2,
                   "stationId": reported_station, "collectionTime": 1_700_000_000}
        return ok(deviceListItems=[row], total=2)

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="^vendor_invalid_page$"):
            await adapter.devices(1)
    finally:
        await adapter.close()
    assert pages == [1, 2]


@pytest.mark.asyncio
@pytest.mark.parametrize("omit_later_total", [False, True])
async def test_station_devices_completes_inventory_before_linking_collector(omit_later_total):
    rows = [
        {"deviceId": 1, "deviceSn": "child", "deviceType": "INVERTER", "parentId": 3},
        {"deviceId": 2, "deviceSn": "unrelated", "deviceType": "INVERTER"},
        {"deviceId": 3, "deviceSn": "collector", "deviceType": "COLLECTOR"},
    ]
    pages = []

    def handler(request):
        if response := auth(request):
            return response
        assert request.url.path == "/v1.0/station/device"
        body = json.loads(request.content)
        assert body["stationIds"] == [7]
        page = body["page"]
        pages.append(page)
        count = {"total": len(rows)} if page == 1 or not omit_later_total else {}
        return ok(deviceListItems=[rows[page - 1]], **count)

    adapter = make(handler)
    try:
        devices = await adapter.devices(7)
    finally:
        await adapter.close()
    assert pages == [1, 2, 3]
    assert [row["deviceSn"] for row in devices] == ["child", "unrelated", "collector"]
    assert devices[0]["reportedRelationship"] == {
        "parent_serial": "collector", "evidence_ids": ["DEYE_API_001"],
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("later_total", [2, 4, -1, True, "3", 3.0, None])
async def test_station_devices_rejects_changed_or_invalid_count(later_total):
    def handler(request):
        if response := auth(request):
            return response
        page = json.loads(request.content)["page"]
        assert page in (1, 2)
        return ok(
            deviceListItems=[{"deviceSn": f"device-{page}"}],
            total=3 if page == 1 else later_total,
        )

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="^vendor_invalid_page$"):
            await adapter.devices(7)
    finally:
        await adapter.close()


@pytest.mark.asyncio
async def test_station_devices_rejects_more_rows_than_the_count():
    def handler(request):
        if response := auth(request):
            return response
        return ok(deviceListItems=[{"deviceSn": "collector"}, {"deviceSn": "child"}], total=1)

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="^vendor_invalid_page$"):
            await adapter.devices(7)
    finally:
        await adapter.close()


@pytest.mark.asyncio
async def test_station_devices_rejects_early_empty_page_even_without_total():
    def handler(request):
        if response := auth(request):
            return response
        page = json.loads(request.content)["page"]
        if page == 1:
            return ok(deviceListItems=[{"deviceSn": "collector"}], total=2)
        assert page == 2
        return ok(deviceListItems=[])

    adapter = make(handler)
    try:
        with pytest.raises(VendorError, match="^vendor_incomplete_pagination$"):
            await adapter.devices(7)
    finally:
        await adapter.close()


@pytest.mark.parametrize("invalid", [None, "day", "duplicate", "foreign", "bool"])
async def test_station_daily_generation_uses_exact_site_and_vendor_calendar(monkeypatch, invalid):
    from datetime import UTC, date, datetime

    now = datetime(2026, 11, 28, 18, tzinfo=UTC)
    monkeypatch.setattr("solar_fleet.adapters.deye.utcnow", lambda: now)
    history_reads = []
    rows = [
        {"year": 2026, "month": 11, "day": 28, "generationValue": 370.1},
        {"year": 2026, "month": 11, "day": 29, "generationValue": 0},
    ]
    if invalid == "day":
        rows[-1]["day"] = 30
    elif invalid == "duplicate":
        rows[-1]["day"] = 28
    elif invalid == "foreign":
        rows[-1]["stationId"] = 20
    elif invalid == "bool":
        rows[-1]["generationValue"] = False

    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "regionTimezone": "UTC+07:00"}])
        if request.url.path.endswith("/station/latest"):
            return ok(generationPower=0, lastUpdateTime="2026-11-29 00:58:00")
        if request.url.path.endswith("/station/history/power"):
            end = json.loads(request.content)["endTimestamp"]
            return ok(stationDataItems=[{"timeStamp": end - 180, "generationPower": 0}], total=1)
        assert request.url.path.endswith("/station/history")
        history_reads.append(json.loads(request.content))
        return ok(stationDataItems=rows, total=len(rows))

    adapter = make(handler)
    try:
        await adapter.stations()
        report = await adapter.station_report("10")
        assert report.power == {"pv_w": 0}
        assert report.source_clock == "2026-11-28T17:58:00+00:00"
        assert report.calendar_day == "2026-11-29"
        assert report.power_curve[0].values["pv_w"] == 0
        assert history_reads == [{"stationId": 10, "granularity": 2,
                                  "startAt": "2026-11-23", "endAt": "2026-11-30"}]
        if invalid:
            assert report.daily_energy_status == "UNAVAILABLE"
            assert report.periods == {}
        else:
            assert report.daily_energy_status == "REPORTED"
            assert report.periods["today"].generation_kwh == 0
            assert [row.generation_kwh for row in report.daily_energy] == [370.1, 0]
            await adapter.station_daily_energy(10, date(2026, 11, 29))
            assert len(history_reads) == 1
    finally:
        await adapter.close()


@pytest.mark.parametrize("first,last,exclusive", [
    ("2026-11-01", "2026-11-28", "2026-11-29"),
    ("2026-12-01", "2026-12-31", "2027-01-01"),
])
async def test_station_generation_period_uses_discovered_zone_for_arbitrary_days(first, last, exclusive):
    from solar_fleet.station_history_contract import StationEnergyPeriod

    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "regionTimezone": "UTC+07:00"}])
        assert request.url.path.endswith("/station/history")
        assert json.loads(request.content) == {
            "stationId": 10, "granularity": 2, "startAt": first, "endAt": exclusive,
        }
        year, month, day = map(int, last.split("-"))
        return ok(stationDataItems=[{"year": year, "month": month, "day": day, "generationValue": 0}])

    adapter = make(handler)
    try:
        assert adapter.station_energy_timezone("10") is None
        await adapter.stations()
        assert adapter.station_energy_timezone("10") == "UTC+07:00"
        period = StationEnergyPeriod(start_day=first, end_day=last)
        with pytest.raises(VendorError, match="station_energy_period_unavailable"):
            await adapter.station_energy_period("10", period, "UTC", ("unused",))
        result = await adapter.station_energy_period("10", period, "UTC+07:00", ("unused",))
        assert [row.generation_kwh for row in result.daily_energy] == [0]
        assert result.daily_energy[0].end_date == last
    finally:
        await adapter.close()


@pytest.mark.parametrize("clock_lags", [False, True])
async def test_station_overview_uses_exact_calendars_and_independent_readings(monkeypatch, clock_lags):
    from datetime import UTC, datetime, timedelta

    now = datetime(2026, 11, 1, 4, tzinfo=UTC)
    monkeypatch.setattr("solar_fleet.adapters.deye.utcnow", lambda: now)
    calls = []

    def handler(request):
        reply = auth(request)
        if reply is not None:
            return reply
        if request.url.path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "regionTimezone": "UTC+07:00"}])
        body = json.loads(request.content)
        assert body["stationId"] == 10
        calls.append(request.url.path)
        if request.url.path.endswith("/station/latest"):
            measured = now - timedelta(minutes=10) if clock_lags else now
            return ok(lastUpdateTime=measured.timestamp(), generationPower=0, consumptionPower=900,
                      wirePower=700, batteryPower=-20, batterySOC=90)
        if request.url.path.endswith("/station/history"):
            if body["granularity"] == 4:
                assert body["startAt"] == body["endAt"] == "2026"
                return ok(stationDataItems=[{"year": 2026, "generationValue": 3501,
                                            "consumptionValue": 4210}], total=1)
            assert body["granularity"] == 2 and body["endAt"] == "2026-11-02"
            assert body["startAt"] in {"2026-10-26", "2026-11-01"}
            return ok(stationDataItems=[{"year": 2026, "month": 11, "day": 1, "generationValue": 0,
                                        "consumptionValue": 42, "purchaseValue": 40, "gridValue": 0,
                                        "chargeValue": 3, "dischargeValue": None}], total=1)
        assert request.url.path.endswith("/station/history/power")
        assert body["endTimestamp"] <= now.timestamp()
        points = [{"timeStamp": body["startTimestamp"], "consumptionPower": 500,
                   "wirePower": -300, "batteryPower": 60, "batterySOC": 50}]
        if clock_lags and body["endTimestamp"] == now.timestamp():
            points.append({"timeStamp": body["endTimestamp"] - 120, "generationPower": 100, "consumptionPower": 1000,
                           "wirePower": 900, "batteryPower": 0, "batterySOC": 71})
        return ok(stationDataItems=points, total=len(points))

    adapter = make(handler)
    try:
        await adapter.stations()
        report = await adapter.station_overview_report("10")
        expected = ({"pv_w": 100, "load_w": 1000, "battery_soc": 71, "grid_w": 900, "battery_w": 0}
                    if clock_lags else {"pv_w": 0, "load_w": 900, "battery_soc": 90, "grid_w": 700, "battery_w": 20})
        assert report.power == expected
        assert report.source_clock == (now - timedelta(minutes=2) if clock_lags else now).isoformat()
        assert report.power_curve[0].values == {"load_w": 500, "battery_w": -60, "battery_soc": 50}
        today = report.periods["today"]
        assert (today.generation_kwh, today.consumption_kwh, today.import_kwh, today.export_kwh,
                today.charge_kwh, today.discharge_kwh) == (0, 42, 40, 0, 3, None)
        assert report.periods["month"].consumption_kwh == 42
        assert report.periods["year"].consumption_kwh == 4210
        assert calls == ["/v1.0/station/latest", "/v1.0/station/history", "/v1.0/station/history/power",
                         "/v1.0/station/history"]
        # Directory and Overview share the same authorized, normalized station
        # curve in RAM, even when the queries differ by a few seconds.
        trend = await adapter.read_station_trend(
            "10", datetime(2026, 10, 31, 17, tzinfo=UTC), now + timedelta(seconds=10),
        )
        assert [point.value for point in trend.points] == ([None, 100] if clock_lags else [None])
        assert calls.count("/v1.0/station/history/power") == 1
        history = await adapter.station_history("10", "2026-10-31")
        assert history.day == "2026-10-31" and history.power_curve[0].values["load_w"] == 500
    finally:
        await adapter.close()


@pytest.mark.parametrize("failure", ["latest_timeout", "daily_rate_limit"])
async def test_station_overview_preserves_independent_curve_when_a_source_fails(monkeypatch, failure):
    from datetime import UTC, datetime

    now = datetime(2026, 11, 1, 4, tzinfo=UTC)
    monkeypatch.setattr("solar_fleet.adapters.deye.utcnow", lambda: now)
    paths = []
    failing = False

    def handler(request):
        if (reply := auth(request)) is not None:
            return reply
        path = request.url.path
        paths.append(path)
        if path.endswith("/station/list"):
            return ok(stationList=[{"id": 10, "regionTimezone": "UTC+07:00"}])
        if path.endswith("/station/latest"):
            if failing and failure == "latest_timeout":
                raise httpx.ReadTimeout("fixture")
            return ok(lastUpdateTime=now.timestamp(), generationPower=0)
        if path.endswith("/station/history/power"):
            return ok(stationDataItems=[{"timeStamp": now.timestamp(), "generationPower": 12}], total=1)
        body = json.loads(request.content)
        if body["granularity"] == 4:
            return ok(stationDataItems=[], total=0)
        if failing and failure == "daily_rate_limit":
            return httpx.Response(429)
        return ok(stationDataItems=[{"year": 2026, "month": 11, "day": 1, "generationValue": 6}], total=1)

    adapter = make(handler)
    try:
        await adapter.stations()
        if failure == "daily_rate_limit":
            await adapter.station_overview_report("10")
        paths.clear()
        failing = True
        report = await adapter.station_overview_report("10")
        assert report.monitoring_read_deferred
        assert report.power_curve[0].values == {"pv_w": 12}
        if failure == "daily_rate_limit":
            assert report.power == {"pv_w": 0}
            assert paths == ["/v1.0/station/latest", "/v1.0/station/history"]
        else:
            assert report.power == {"pv_w": 12}
            assert report.periods["today"].generation_kwh == 6
    finally:
        await adapter.close()


def test_deye_negative_grid_wire_is_magnitude_until_direction_is_confirmed():
    from solar_fleet.adapters.deye import station_power

    assert station_power({"wirePower": -300}) == {"grid_magnitude_w": 300}
    assert station_power({"wirePower": -300, "purchasePower": 0, "gridPower": 300}) == {"grid_w": -300}


@pytest.mark.parametrize(("raw", "expected"), [
    ({"chargePower": 250, "dischargePower": 0}, {"battery_w": 250}),
    ({"chargePower": 0, "dischargePower": 150}, {"battery_w": -150}),
    ({"chargePower": 0, "dischargePower": 0}, {"battery_w": 0}),
    ({"batteryPower": 30, "chargePower": 250, "dischargePower": 0}, {"battery_w": -30}),
    ({"chargePower": 250}, {}),
    ({"chargePower": -1, "dischargePower": 150}, {}),
])
def test_deye_station_battery_power_uses_two_explicit_directions(raw, expected):
    from solar_fleet.adapters.deye import station_power

    assert station_power(raw) == expected


def test_deye_inverter_reports_independent_ups_and_lifetime_counters():
    report = Deye._latest_inverter_report({"deviceType": "INVERTER", "deviceSn": "SIM-INVERTER",
        "dataList": [{"key": "UPSLoadPower", "unit": "W", "value": "542"},
                     {"key": "TotalActiveProduction", "unit": "kWh", "value": "0"},
                     {"key": "TotalConsumption", "unit": "kWh", "value": "100.2"}]})
    assert report.ac_kw is None and report.received_ports.backup_w == 542
    assert report.periods["total"].generation_kwh == 0
    assert report.periods["total"].consumption_kwh == 100.2


def test_deye_inverter_soc_keeps_exact_scope_and_zero():
    points = [
        {"key": "SOC", "unit": "%", "value": 0},
        {"key": "SoC2", "unit": "%", "value": "96.5"},
        {"key": "BMSSOC", "unit": "%", "value": 85},
        {"key": "BMS2SOC", "unit": "%", "value": 86},
    ]
    row = {"deviceType": "INVERTER", "deviceSn": "SIM-INVERTER", "dataList": points}
    report = Deye._latest_inverter_report(row)
    assert report.battery_soc_pct == 0
    assert report.received_ports.model_dump(exclude_none=True) == {"battery2_soc": 96.5}
    assert report.evidence_ids == ["DEYE_INVERTER_SOC_FIELDS_20261129", "DEYE_INVERTER_ELECTRICAL_20261129"]
    bms_only = Deye._latest_inverter_report({**row, "dataList": [
        *points[2:], {"key": "SOC", "unit": "%", "value": 102},
        {"key": "SoC2", "unit": "W", "value": 90},
    ]})
    assert bms_only.battery_soc_pct is bms_only.received_ports is None
    assert bms_only.electrical.battery.bms_soc_pct == 85
    assert bms_only.electrical.battery2.bms_soc_pct == 86
    duplicate_soc = Deye._latest_inverter_report({**row, "dataList": [*points, points[0]]})
    assert duplicate_soc.battery_soc_pct is None
    assert duplicate_soc.received_ports.battery2_soc == 96.5


def test_deye_inverter_keeps_daily_and_lifetime_counters_separate():
    from datetime import UTC, datetime

    row = {"deviceType": "INVERTER", "deviceSn": "SIM-INVERTER",
           "collectionTime": datetime(2026, 11, 29, tzinfo=UTC).timestamp(),
           "dataList": [{"key": key, "unit": unit, "value": value} for key, unit, value in [
               ("PVDailyPowerGenerationActive", "kWh", "0"),
               ("DailyActiveProduction", "kWh", "999"),
               ("DailyConsumption", "kWh", "6.7"),
               ("DailyEnergyPurchased", "kWh", "4.2"),
               ("DailyGridFeedIn", "kWh", 0),
               ("DailyChargingEnergy", "Wh", "2000"),
               ("DailyDischargingEnergy", "kWh", -1),
               ("TotalConsumption", "kWh", 100),
               ("TotalConsumption", "kWh", 101),
               ("TotalEnergySell", "kWh", 42),
           ]]}
    report = Deye._latest_inverter_report(row)
    assert report.periods["today"].model_dump(exclude_none=True) == {
        "generation_kwh": 0, "active_production_kwh": 999,
        "consumption_kwh": 6.7, "import_kwh": 4.2, "export_kwh": 0,
    }
    assert report.periods["total"].model_dump(exclude_none=True) == {"export_kwh": 42}
    no_clock = Deye._latest_inverter_report({**row, "collectionTime": "unverified"})
    assert set(no_clock.periods) == {"total"}


def test_deye_electrical_points_keep_original_signs_units_and_equipment_scope():
    points = [
        ("TotalConsumptionPower", "W", "0"),
        ("TotalGridPower", "W", -3400),
        ("TotalSolarPower", "kW", 4),
        ("GridVoltageL1", "V", 240),
        ("GridCurrentL2", "A", 0),
        ("GridPowerL3", "W", -15),
        ("CPhaseReactivePowerOfPowerGrid", "Var", 30),
        ("GridFrequency", "Hz", 50),
        ("BatteryVoltage", "V", 50.5),
        ("BatteryPower", "W", -250),
        ("BMSSOC", "%", 0),
        ("Temperature- Battery", "℃", 26),
        ("BatteryVoltage2", "V", 50),
        ("BatteryVoltage2", "V", 55),
        ("BatteryPower2", "W", 250),
        ("LithiumBattery2SOH", "%", 101),
        ("BMS2SOC", "%", "45"),
    ]
    report = Deye._latest_inverter_report({"deviceType": "INVERTER", "deviceSn": "fixture",
        "dataList": [{"key": key, "unit": unit, "value": value} for key, unit, value in points]})
    assert report.electrical.model_dump(exclude_none=True) == {
        "consumption_w": 0, "reported_grid_w": -3400, "grid_frequency_hz": 50,
        "grid_phases": {"L1": {"voltage_v": 240}, "L2": {"current_a": 0},
                        "L3": {"reported_power_w": -15, "reported_reactive_var": 30}},
        "battery": {"voltage_v": 50.5, "reported_power_w": -250, "bms_soc_pct": 0, "temperature_c": 26},
        "battery2": {"reported_power_w": 250, "bms_soc_pct": 45},
    }
    assert report.received_ports is report.pv_dc_kw is report.battery_power_kw is None


@pytest.mark.parametrize(("kind", "value", "unit", "duplicate", "expected"), [
    ("INVERTER", "-154", "W", False, -0.154),
    ("INVERTER", "0.00", "W", False, 0),
    ("INVERTER", "1e2", "W", False, 0.1),
    ("INVERTER", "1_000", "W", False, None),
    ("INVERTER", "1", "kW", False, None),
    ("INVERTER", "1", "W", True, None),
    ("COLLECTOR", "1", "W", False, None),
])
async def test_inverter_latest_preserves_native_ac_scope(kind, value, unit, duplicate, expected):
    point = {"key": "TotalInverterOutputPower", "value": value, "unit": unit}
    points = [point, point] if duplicate else [point]
    identity = {"deviceSn": "synthetic-inverter", "deviceType": kind, "collectionTime": 1795881600}

    def handler(request):
        return auth(request) or ok(deviceDataList=[{**identity, "dataList": points}])

    adapter = make(handler)
    try:
        row, = await adapter.latest(["synthetic-inverter"])
        assert row["dataList"] == points
        if expected is None:
            assert "reported" not in row
        else:
            assert row["reported"]["ac_kw"] == expected
            assert row["reported"]["serial"] == identity["deviceSn"]
            assert row["reported"]["source_clock"]
            assert row["reported"]["evidence_ids"] == ["DEYE_INVERTER_AC_TOTAL_20261129"]
    finally:
        await adapter.close()
