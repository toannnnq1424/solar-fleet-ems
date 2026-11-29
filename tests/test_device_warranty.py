"""Synthetic warranty metadata/transport contracts; no account or hardware I/O."""

import asyncio
import json
import time
from datetime import date, datetime

import httpx
import pytest
from pydantic import ValidationError
from test_goodwe_plus import CONFIG, CREDENTIALS, envelope, reply

from solar_fleet.adapters.goodwe_plus import GoodWePlus
from solar_fleet.adapters.goodwe_warranty import DETAIL, MAX_DETAIL_FIELDS, parse_warranty
from solar_fleet.device_warranty import MAX_WARRANTY_PERIODS, DeviceWarranty, WarrantyPeriod
from solar_fleet.domain import VendorError
from solar_fleet.transport_guard import guarded_read

SERIAL = "fixture-inverter"


async def discovered(client):
    adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
    await adapter.stations()
    await adapter.devices("fixture-plant")
    return adapter


def payload():
    return {"sn": SERIAL, "aliasKey": "vendor_first_period", "endTime": "2031-02-28",
            "attachAliasKey": "vendor_second_period", "attachEndTime": "2032-02-29"}


async def test_bound_read_projects_only_calendar_dates_and_unknown_ordinals():
    calls = []

    def handle(req):
        calls.append(req)
        if req.url.path == DETAIL:
            assert req.method == "POST" and not req.url.params
            assert json.loads(req.content) == {"sn": SERIAL}
            return envelope({**payload(), "deviceName": "PRIVATE_CANARY",
                "url": "https://private.invalid/PRIVATE_CANARY", "raw": {"token": "PRIVATE_CANARY"}})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        routes = dict(adapter.device_routes)
        calls.clear()
        result = await adapter.device_warranty(SERIAL)
        assert result.warranty_read and result.reason is None
        assert [row.expires_on for row in result.periods] == [date(2031, 2, 28), date(2032, 2, 29)]
        assert [row.number for row in result.periods] == [1, 2]
        assert all(row.kind == "unknown" for row in result.periods)
        assert result.control_eligible is False and result.source_timestamp is None
        assert result.source == "VENDOR_REPORTED" and result.received_at.utcoffset() is not None
        text = result.model_dump_json()
        assert all(value not in text for value in ("PRIVATE_CANARY", "vendor_first_period", "url", "raw"))
        assert DeviceWarranty.model_validate_json(text) == result
        assert adapter.device_routes == routes and len(calls) == 1
        assert calls[0].url.host == "hk-gateway.semsportal.com"
        assert not adapter.settings_inspection_lock.locked()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(DETAIL, body={"sn": SERIAL})
        assert len(calls) == 1


@pytest.mark.parametrize("value", [None, "", "-", "20260228", "28/02/2031", "2031-2-28",
    "2031-02-30", "0000-01-01", "2031-02-28T00:00:00Z", " 2031-02-28 ",
    0, 1924992000, 1924992000000, 1924992000.5, "https://private.invalid/date"])
def test_unsupported_dates_stay_unknown_without_raw_values_or_epoch_guess(value):
    result = parse_warranty({"aliasKey": "opaque", "endTime": value}, SERIAL)
    assert result.warranty_read and result.periods == [WarrantyPeriod(number=1)]
    assert result.periods[0].expires_on is None


@pytest.mark.parametrize("data,expected", [({}, []), ({"sn": SERIAL}, []),
    ({"aliasKey": "", "endTime": ""}, []),
    ({"attachAliasKey": "opaque", "attachEndTime": "2031-02-28"},
     [WarrantyPeriod(number=2, expires_on=date(2031, 2, 28))])])
def test_optional_empty_and_second_slot_do_not_imply_coverage(data, expected):
    result = parse_warranty(data, SERIAL)
    assert result.warranty_read and result.periods == expected and result.reason is None


@pytest.mark.parametrize("data", [None, [], True, "PRIVATE_CANARY",
    {"aliasKey": "opaque", "endTime": True}, {"aliasKey": "opaque", "endTime": []},
    {"aliasKey": "opaque", "endTime": {"date": "2031-02-28"}},
    {"aliasKey": "opaque", "endTime": float("inf")},
    {"aliasKey": "opaque", "endTime": float("nan")},
    {"aliasKey": "opaque", "endTime": 1 << 65}, {"aliasKey": "opaque", "endTime": "x" * 65},
    {"aliasKey": 1}, {"aliasKey": True}, {"aliasKey": []}, {"aliasKey": "x" * 121},
    {"aliasKey": "\nPRIVATE_CANARY"}, {"aliasKey": " opaque"},
    {"endTime": "2031-02-28"}, {"attachEndTime": "2031-02-28"},
    {"aliasKey": "same", "attachAliasKey": "same"},
    {str(i): None for i in range(MAX_DETAIL_FIELDS + 1)}, {"x" * 121: None}])
def test_malformed_or_ambiguous_metadata_fails_with_fixed_error(data):
    with pytest.raises(VendorError, match="^vendor_invalid_device_warranty$") as error:
        parse_warranty(data, SERIAL)
    assert "PRIVATE_CANARY" not in str(error.value)


@pytest.mark.parametrize("serial", ["foreign", None, [], 1, True])
def test_response_serial_is_optional_but_never_substituted(serial):
    with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
        parse_warranty({**payload(), "sn": serial}, SERIAL)


@pytest.mark.parametrize("change", [
    {"periods": [WarrantyPeriod(number=1), WarrantyPeriod(number=1)]},
    {"periods": [WarrantyPeriod(number=2), WarrantyPeriod(number=1)]},
    {"periods": [WarrantyPeriod(number=1)] * (MAX_WARRANTY_PERIODS + 1)},
    {"warranty_read": False}, {"reason": "request_rejected"}, {"reason": "PRIVATE_CANARY"},
    {"control_eligible": True}, {"control_eligible": 0}, {"source_timestamp": datetime.now()},
    {"received_at": datetime(2026, 10, 28)}, {"source": "VERIFIED"},
    {"url": "https://private.invalid"}, {"name": "PRIVATE_CANARY"},
    {"serial": ""}, {"serial": "x" * 201}, {"serial": " serial"},
    {"periods": [{"number": 1, "kind": "base"}]},
    {"periods": [{"number": 1, "expires_on": 1924992000}]},
    {"periods": [{"number": 1, "expires_on": datetime(2031, 2, 28)}]},
])
def test_shared_dto_rejects_ambiguity_privilege_and_unreviewed_fields(change):
    with pytest.raises(ValidationError):
        DeviceWarranty(**{"serial": SERIAL, "warranty_read": True, **change})


def test_unread_warranty_cannot_retain_preceding_expiry():
    result = DeviceWarranty(serial=SERIAL, warranty_read=False, reason="backoff")
    assert not result.periods
    with pytest.raises(ValidationError, match="unread_warranty_has_periods"):
        DeviceWarranty(serial=SERIAL, warranty_read=False, reason="backoff",
            periods=[WarrantyPeriod(number=1, expires_on=date(2031, 2, 28))])


@pytest.mark.parametrize("selection", [None, "", "foreign", [], True, "x" * 201])
async def test_undiscovered_selections_never_reach_transport(selection):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match="device_discovery_required"):
            await adapter.device_warranty(selection)
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.parametrize("mutation", ["station", "route", "routes_replaced", "plants_replaced"])
@pytest.mark.parametrize("when", ["auth", "budget", "response"])
async def test_scope_invalidation_at_io_boundaries_fails_closed(mutation, when):
    calls = []
    adapter = None

    def invalidate():
        if mutation == "station":
            adapter.plant_ids.clear()
        elif mutation == "route":
            adapter.device_routes[SERIAL] = ("fixture-plant", "different-kind")
        elif mutation == "routes_replaced":
            adapter.device_routes = dict(adapter.device_routes)
        else:
            adapter.plant_ids = set(adapter.plant_ids)

    def handle(req):
        if req.url.path == DETAIL:
            calls.append(req)
            if when == "response":
                invalidate()
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        if when == "auth":
            original = adapter.authenticate

            async def authenticate():
                result = await original()
                invalidate()
                return result
            adapter.authenticate = authenticate
        elif when == "budget":
            original = adapter.budgets.acquire

            async def acquire(*args, **kwargs):
                await original(*args, **kwargs)
                invalidate()
            adapter.budgets.acquire = acquire
        with pytest.raises(VendorError, match="vendor_device_identity_invalid"):
            await adapter.device_warranty(SERIAL)
        assert len(calls) == int(when == "response")
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.parametrize("failure,reason", [("business", "request_rejected"),
    ("rate", "rate_limited"), ("http_rate", "rate_limited"), ("backoff", "backoff")])
async def test_optional_failure_reasons_respect_shared_backoff_without_retries(failure, reason):
    calls = []

    def handle(req):
        if req.url.path == DETAIL:
            calls.append(req)
            if failure == "http_rate":
                return httpx.Response(429, headers={"Retry-After": "60"}, text="PRIVATE_CANARY")
            return httpx.Response(200, json={"code": "GY0429" if failure == "rate" else "denied",
                "description": "PRIVATE_CANARY", "data": payload()})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        if failure == "backoff":
            adapter.cooldown_until = time.monotonic() + 60
        result = await adapter.device_warranty(SERIAL)
        assert not result.warranty_read and result.reason == reason and not result.periods
        assert "PRIVATE_CANARY" not in result.model_dump_json()
        if failure != "business":
            again = await adapter.device_warranty(SERIAL)
            assert again.reason == "backoff" and not again.periods
        assert len(calls) == int(failure != "backoff")


@pytest.mark.parametrize("failure", ["auth", "session", "network", "redirect", "json", "missing_data"])
async def test_unknown_transport_and_malformed_errors_are_not_success_or_followed(failure):
    calls = []

    def handle(req):
        if req.url.path != DETAIL:
            return reply(req)
        calls.append(req)
        if failure == "network":
            raise httpx.ReadTimeout("PRIVATE_CANARY")
        return {"auth": httpx.Response(403, text="PRIVATE_CANARY"),
                "session": envelope({}, "C0602"),
                "redirect": httpx.Response(302, headers={"Location": "https://private.invalid/PRIVATE_CANARY"}),
                "json": httpx.Response(200, text="PRIVATE_CANARY"),
                "missing_data": httpx.Response(200, json={"code": "00000"})}[failure]

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError) as error:
            await adapter.device_warranty(SERIAL)
        assert "PRIVATE_CANARY" not in str(error.value) and len(calls) == 1
        assert not adapter.settings_inspection_lock.locked()


async def test_permit_is_task_bound_single_use_and_request_is_snapshotted():
    calls, stolen, replayed = [], [], []
    selected_body = None

    def handle(req):
        if req.url.path == DETAIL:
            calls.append(req)
            assert json.loads(req.content) == {"sn": SERIAL}
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        original_read, original_auth = adapter.read, adapter.authenticate

        async def authenticate():
            # Mutation during the auth await must not change the scoped body.
            selected_body["sn"] = "foreign"
            return await original_auth()

        async def read(path, **kwargs):
            nonlocal selected_body
            selected_body = kwargs["body"]

            async def steal():
                with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                    await original_read(path, **kwargs)
                stolen.append(True)

            await asyncio.create_task(steal())
            result = await original_read(path, **kwargs)
            with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
                await original_read(path, body={"sn": SERIAL})
            replayed.append(True)
            return result

        adapter.read, adapter.authenticate = read, authenticate
        assert (await adapter.device_warranty(SERIAL)).warranty_read
        assert stolen == replayed == [True] and len(calls) == 1


@pytest.mark.parametrize("tamper", ["extra_body", "params", "serial"])
async def test_wrapped_read_rejects_changed_request_before_authentication(tamper):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await discovered(client)
        original = adapter.read

        async def read(path, **kwargs):
            if tamper == "extra_body":
                kwargs["body"]["plantId"] = "foreign"
            elif tamper == "serial":
                kwargs["body"]["sn"] = "foreign"
            else:
                kwargs["params"] = {}
            return await original(path, **kwargs)

        adapter.read = read
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.device_warranty(SERIAL)
        assert not adapter.settings_inspection_lock.locked()


@pytest.mark.parametrize("when", ["before", "auth", "budget"])
async def test_redirect_following_client_is_rejected_before_warranty_io(when):
    calls = []

    def handle(req):
        calls.append(req)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        calls.clear()
        if when == "before":
            client.follow_redirects = True
        elif when == "auth":
            original = adapter.authenticate

            async def authenticate():
                token = await original()
                client.follow_redirects = True
                return token
            adapter.authenticate = authenticate
        else:
            original = adapter.budgets.acquire

            async def acquire(*args, **kwargs):
                await original(*args, **kwargs)
                client.follow_redirects = True
            adapter.budgets.acquire = acquire
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.device_warranty(SERIAL)
        assert not calls


async def test_inspection_lock_and_outer_authority_survive_cancellation():
    entered, release = asyncio.Event(), asyncio.Event()

    async def handle(req):
        if req.url.path == DETAIL:
            entered.set()
            await release.wait()
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        async with adapter.settings_inspection_lock:
            task = asyncio.create_task(adapter.device_warranty(SERIAL))
            await asyncio.sleep(0)
            assert not entered.is_set()
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert not adapter.settings_inspection_lock.locked()
        with pytest.raises(VendorError, match="read_endpoint_not_allowed"):
            await adapter.read(DETAIL, body={"sn": SERIAL})
        release.set()
        assert (await adapter.device_warranty(SERIAL)).warranty_read

        def denied():
            raise VendorError("outer_authority_revoked")

        with pytest.raises(VendorError, match="outer_authority_revoked"):
            await guarded_read(denied, adapter.device_warranty, SERIAL)
