"""Managed application/account workflow; synthetic identities and MockTransport only."""

import asyncio
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier, Event

import httpx
import pytest
from test_deye import ok
from test_goodwe_connection import BODY as GOODWE_BODY
from test_goodwe_plus import LOGIN as GOODWE_LOGIN
from test_goodwe_plus import reply as goodwe_reply
from test_sve import CREDENTIALS as SVE_CREDENTIALS
from test_sve import wire as sve_wire
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.deye import Deye
from solar_fleet.adapters.goodwe import GoodWe
from solar_fleet.adapters.sve import SVE
from solar_fleet.domain import SafetyError, utcnow

APP = {"app_id": "SYNTHETIC-APP-ID", "app_secret": "SYNTHETIC-APP-SECRET", "revision": None}
EMAIL = "synthetic@example.invalid"
PASSWORD = "SYNTHETIC-vendor-password"
TOKEN = "SYNTHETIC-ACCESS-TOKEN"
REFRESH_TOKEN = "SYNTHETIC-REFRESH-TOKEN"
REQUEST_ID = "SYNTHETIC-REQUEST-ID"


def configure(client, headers, region="eu", revision=None):
    response = client.post(
        "/api/admin/deye-applications/" + region, json={**APP, "revision": revision}, headers=headers
    )
    assert response.status_code == 200, response.text
    return response.json()["revision"]


def payload(revision, **extra):
    return {"region": "eu", "application_revision": revision, "email": EMAIL, "password": PASSWORD, **extra}


def transport(monkeypatch, ctl, handler=None, *, expires_in="3600"):
    requests, clients = [], []

    def response(request):
        requests.append(request)
        if handler:
            return handler(request)
        if request.url.path.endswith("/account/token"):
            # Deye's regional schema documents string code and expiresIn fields.
            return ok(
                code="1000000", accessToken=f"Bearer {TOKEN}", expiresIn=expires_in,
                refreshToken=REFRESH_TOKEN, tokenType="Bearer", requestId=REQUEST_ID, msg="success",
            )
        return httpx.Response(200, json={"success": True, "code": 1000000, "stationList": [], "total": 0})

    def factory(config, credentials, budgets):
        client = httpx.AsyncClient(transport=httpx.MockTransport(response))
        clients.append(client)
        return Deye(config, credentials, client=client, budgets=budgets)

    monkeypatch.setattr(ctl.registry, "create", factory)
    return requests, clients


@pytest.mark.parametrize("deye_result", ["connected", "auth_failed", "malformed_ttl", "poll_failed"])
def test_new_vendor_does_not_interrupt_sve_or_sems_collection(local, monkeypatch, deye_result):
    client, ctl = local
    headers = login(local)
    authenticating, release = Event(), Event()
    sve_calls, sve_http = sve_wire()
    goodwe_calls = []
    serial = "SYNTHETIC-DEYE"

    async def deye_response(request):
        path = request.url.path
        if path.endswith("/account/token"):
            authenticating.set()
            assert await asyncio.to_thread(release.wait, 15)
            if deye_result == "auth_failed":
                return httpx.Response(401, json={})
            return ok(code="1000000", accessToken=TOKEN, expiresIn="0" if deye_result == "malformed_ttl" else "3600")
        if deye_result == "poll_failed":
            return httpx.Response(403, json={})
        if path.endswith("/station/list"):
            return ok(stationList=[{"id": 1, "name": "Deye fixture", "locationAddress": "Fixture location",
                                    "locationLat": 11.5, "locationLng": 106.5}], total=1)
        if path.endswith("/station/device"):
            return ok(deviceListItems=[{"deviceSn": serial, "deviceType": "INVERTER"}], total=1)
        if path.endswith("/device/latest"):
            return ok(deviceDataList=[{"deviceSn": serial, "dataList": [{"key": "fixturePower", "value": 9}]}])
        if path.endswith("/station/latest"):
            return ok(generationPower=0, consumptionPower=950, batterySOC=47)
        raise AssertionError(path)

    def goodwe_response(request):
        goodwe_calls.append(request.url.path)
        return goodwe_reply(request)

    def factory(config, credentials, budgets):
        match config["vendor"]:
            case "SVE":
                return SVE(config, credentials, client=sve_http, budgets=budgets)
            case "GoodWe":
                return GoodWe(config, credentials, client=httpx.AsyncClient(
                    transport=httpx.MockTransport(goodwe_response)), budgets=budgets)
            case "Deye":
                return Deye(config, credentials, client=httpx.AsyncClient(
                    transport=httpx.MockTransport(deye_response)), budgets=budgets)
        raise AssertionError(config["vendor"])

    monkeypatch.setattr(ctl.registry, "create", factory)
    sems = client.post("/api/connections/goodwe", json=GOODWE_BODY, headers=headers)
    assert sems.status_code == 201
    sve = client.post("/api/integrations", json={
        "name": "SVE fixture", "vendor": "SVE", "region": "vn", "credentials": SVE_CREDENTIALS,
    }, headers=headers)
    assert sve.status_code == 201
    old_ids = [sems.json()["id"], sve.json()["id"]]
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    configs = {id: ctl.store.get("integration", id) for id in old_ids}
    old_credentials = {id: ctl.vault.get(id) for id in old_ids}
    old_adapters = {id: ctl.adapters[id] for id in old_ids}
    old_devices = {d["id"] for d in ctl.store.list("device") if d["integration_id"] in old_ids}
    assert len(old_devices) == 5
    assert all(client.get(f"/api/devices/{id}").json()["latest"]["samples"] for id in old_devices)

    def make_due():
        ctl.last_poll = float("-inf")
        for id in old_ids:
            state = ctl.store.get("integration_state", id)
            state["last_attempt"] = (utcnow() - timedelta(days=1)).isoformat()
            ctl.store.put("integration_state", id, state)

    revision = configure(client, headers)
    before_sync = (len(sve_calls), len(goodwe_calls))
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(client.post, "/api/connections/deye", json=payload(revision), headers=headers)
        try:
            assert authenticating.wait(10)
            make_due()
            assert client.post("/api/sync", json={}, headers=headers).status_code == 200
            assert len(sve_calls) > before_sync[0] and len(goodwe_calls) > before_sync[1]
            assert not pending.done()
        finally:
            release.set()
        linked = pending.result(timeout=10)
    linked_ok = deye_result in ("connected", "poll_failed")
    assert linked.status_code == (201 if linked_ok else 400), linked.text

    make_due()
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    if linked_ok:
        deye_id = linked.json()["id"]
        state = ctl.store.get("integration_state", deye_id)
        assert state["state"] == ("ERROR" if deye_result == "poll_failed" else "CONNECTED"), state
        if deye_result == "connected":
            assert any(d["vendor_id"] == serial and d["integration_id"] == deye_id
                       for d in ctl.store.list("device"))
            site = next(row for row in ctl.store.list("site") if row.get("integration_id") == deye_id)
            with ctl.store.transaction():
                report = ctl.store.get("station_report", site["id"])
                if report:
                    ctl.store.put("station_report", site["id"], {**report, "report": {
                        **report["report"], "latitude": None, "longitude": None, "station_address": None}})
            from solar_fleet.operational_views import OperationalViews
            view = OperationalViews(ctl).display_site(site["id"])
            assert [view["address"], view["latitude"], view["longitude"]] == ["Fixture location", 11.5, 106.5]
            assert not ctl.store.get("site_profile", site["id"])

    else:
        assert {row["id"] for row in ctl.store.list("integration")} == set(old_ids)
    for id in old_ids:
        assert ctl.store.get("integration", id) == configs[id]
        assert ctl.vault.get(id) == old_credentials[id]
        assert ctl.adapters[id] is old_adapters[id]
        assert ctl.store.get("integration_state", id)["state"] == "CONNECTED"
    assert all(client.get(f"/api/devices/{id}").json()["latest"]["samples"] for id in old_devices)
    assert not ctl.store.commands()


@pytest.mark.parametrize("vendor", ["Deye", "GoodWe"])
def test_first_link_commits_only_once_when_same_account_authenticates_concurrently(local, monkeypatch, vendor):
    client, ctl = local
    headers = login(local)
    simultaneous = Barrier(2)
    if vendor == "Deye":
        body = payload(configure(client, headers))
        endpoint = "/api/connections/deye"
    else:
        body = GOODWE_BODY
        endpoint = "/api/connections/goodwe"

    async def response(request):
        assert request.url.path.endswith("/account/token") if vendor == "Deye" else request.url.path == GOODWE_LOGIN
        await asyncio.to_thread(simultaneous.wait, 10)
        if vendor == "Deye":
            return ok(accessToken="SYNTHETIC-TOKEN", expiresIn=3600)
        return goodwe_reply(request)

    def factory(config, credentials, budgets):
        adapter = Deye if vendor == "Deye" else GoodWe
        return adapter(config, credentials, client=httpx.AsyncClient(transport=httpx.MockTransport(response)),
                       budgets=budgets)

    monkeypatch.setattr(ctl.registry, "create", factory)
    with ThreadPoolExecutor(max_workers=2) as pool:
        requests = [pool.submit(client.post, endpoint, json=body, headers=headers) for _ in range(2)]
        responses = [req.result(timeout=15) for req in requests]
    assert sorted(r.status_code for r in responses) == [201, 409]
    assert next(r for r in responses if r.status_code == 409).json()["detail"] == f"{vendor.lower()}_account_already_linked"
    assert len(ctl.store.list("integration")) == 1


@pytest.mark.parametrize(
    "region,host,expires_in",
    [
        ("eu", "eu1-developer.deyecloud.com", "3600"),
        ("am", "us1-developer.deyecloud.com", 3600),
        ("india", "india-developer.deyecloud.com", "3600"),
    ],
)
def test_authenticate_encrypt_persist_and_reuse_normal_adapter(local, monkeypatch, region, host, expires_in):
    c, ctl = local
    h = login(local)
    revision = configure(c, h, region)
    requests, clients = transport(monkeypatch, ctl, expires_in=expires_in)
    result = c.post("/api/connections/deye", json=payload(revision, region=region), headers=h)
    assert result.status_code == 201, result.text
    id = result.json()["id"]
    assert result.json() == {
        "id": id,
        "state": "AUTHENTICATED",
        "inventory_synced": False,
        "write_enabled": False,
    }
    assert len(requests) == 1
    request = requests[0]
    assert request.method == "POST"
    assert (request.url.scheme, request.url.host, request.url.path) == ("https", host, "/v1.0/account/token")
    assert dict(request.url.params) == {"appId": APP["app_id"]}
    assert "Authorization" not in request.headers
    auth = json.loads(request.content)
    assert auth == {
        "appSecret": APP["app_secret"],
        "email": EMAIL,
        "password": hashlib.sha256(PASSWORD.encode()).hexdigest(),
    }
    assert clients[0].is_closed
    stored = ctl.vault.get(id)
    assert "password" not in stored and stored["password_sha256"] == auth["password"]
    assert ctl.store.get("integration", id)["application_revision"] == revision
    private = (APP["app_secret"], APP["app_id"], PASSWORD, TOKEN, REFRESH_TOKEN, REQUEST_ID, auth["password"])
    for path in (
        "/api/connections/deye/options",
        "/api/integrations",
        "/api/accounts/overview",
        "/api/operations",
    ):
        public = c.get(path).text
        assert all(secret not in public for secret in private)
    dump = "\n".join(ctl.store.db.iterdump())
    assert all(secret not in dump for secret in private)
    # Existing read workflow obtains a fresh token; no token returned to browser/persisted.
    checked = c.post(f"/api/integrations/{id}/check", json={}, headers=h)
    assert checked.status_code == 200 and checked.json()["state"] == "PASS"
    assert sum(r.url.path == "/v1.0/account/token" for r in requests) == 2
    assert any(r.headers.get("Authorization") == f"Bearer {TOKEN}" for r in requests[1:])
    assert all("/order/" not in r.url.path for r in requests)
    assert not ctl.store.commands() and ctl.store.verify_audit()


@pytest.mark.parametrize("has_inverter", [True, False], ids=["collector-first", "collector-only"])
def test_connection_check_samples_inverter_when_available(local, monkeypatch, has_inverter):
    c, ctl = local
    h = login(local)
    revision = configure(c, h)
    collector, inverter = "SYNTHETIC-COLLECTOR", "SYNTHETIC-INVERTER"
    devices = [{"deviceSn": collector, "deviceType": "COLLECTOR"}]
    if has_inverter:
        devices.append({"deviceSn": inverter, "deviceType": "INVERTER"})

    def handler(request):
        match request.url.path:
            case "/v1.0/account/token":
                return ok(code="1000000", accessToken=TOKEN, expiresIn="3600")
            case "/v1.0/station/list":
                return ok(stationList=[{"id": 1}, {"id": 2}], total=2)
            case "/v1.0/station/device":
                assert json.loads(request.content)["stationIds"] == [1]
                return ok(deviceListItems=devices, total=len(devices))
            case "/v1.0/device/latest":
                serial, = json.loads(request.content)["deviceList"]
                data = [{"key": "fixturePower", "value": 0}] if serial == inverter else []
                return ok(deviceDataList=[{"deviceSn": serial, "dataList": data}])
            case _:
                raise AssertionError(request.url.path)

    requests, _ = transport(monkeypatch, ctl, handler)
    linked = c.post("/api/connections/deye", json=payload(revision), headers=h)
    assert linked.status_code == 201, linked.text
    integration_id = linked.json()["id"]
    checked = c.post(f"/api/integrations/{integration_id}/check", json={}, headers=h)
    assert checked.status_code == 200 and checked.json()["state"] == "PASS", checked.text
    checks = {row["key"]: row for row in checked.json()["checks"]}
    assert checks["plants"]["count"] == 2
    assert checks["devices"] == {"key": "devices", "state": "PASS", "count": len(devices), "scope": "FIRST_PLANT"}
    assert checks["sample"] == {
        "key": "sample", "state": "PASS" if has_inverter else "NO_DATA", "count": int(has_inverter),
    }
    assert checks["control"]["state"] == "NOT_COMMISSIONED"
    assert [request.url.path for request in requests] == [
        "/v1.0/account/token", "/v1.0/account/token", "/v1.0/station/list",
        "/v1.0/station/device", "/v1.0/device/latest",
    ]
    assert json.loads(requests[-1].content) == {"deviceList": [inverter if has_inverter else collector]}
    assert not ctl.store.commands()


@pytest.mark.parametrize("role", ["viewer", "operator", "scoped-admin", "engineer"])
def test_only_organization_admin_can_write_application_or_connect(local, role):
    c, ctl = local
    h = login(local, role)
    assert c.get("/api/connections/deye/options").status_code == 200
    assert c.post("/api/admin/deye-applications/eu", json=APP, headers=h).status_code == 403
    assert c.post("/api/connections/deye", json=payload("unknown"), headers=h).status_code == 403
    assert (
        c.post("/api/admin/deye-applications/eu/disable", json={"revision": "unknown"}, headers=h).status_code
        == 403
    )
    assert not ctl.store.list("deye_application") and not ctl.store.list("integration")


def assert_auth_failure(result, ctl, requests, clients, *, response_status, error, stage,
                        http_status, vendor_code=None, code_state="ABSENT"):
    assert result.status_code == response_status
    diagnostic = {
        "operation": "AUTHENTICATION",
        "stage": stage,
        "http_status": http_status,
        "vendor_code": vendor_code,
        "code_state": code_state,
    }
    assert result.json() == {"detail": "deye_authentication_failed", "error": error, "diagnostic": diagnostic}
    raw_audit = ctl.store.db.execute(
        "SELECT body FROM audit WHERE category='security' ORDER BY seq DESC LIMIT 1"
    ).fetchone()[0]
    audit = json.loads(raw_audit)
    assert audit.pop("timestamp")
    assert audit == {
        "category": "security", "site_id": None, "event": "deye_account_authentication_failed",
        "region": "eu", "diagnostic": diagnostic,
    }
    dump = "\n".join(ctl.store.db.iterdump())
    for secret in (APP["app_id"], APP["app_secret"], EMAIL, PASSWORD, TOKEN, REFRESH_TOKEN, REQUEST_ID,
                   hashlib.sha256(PASSWORD.encode()).hexdigest()):
        assert secret not in result.text and secret not in dump
    assert not ctl.store.list("integration")
    assert not ctl.store.list("integration_state")
    assert not ctl.store.list("connection_check")
    assert ctl.store.db.execute("SELECT count(*) FROM secrets").fetchone()[0] == 1
    assert [r.url.path for r in requests] == ["/v1.0/account/token"]
    assert len(clients) == 1 and clients[0].is_closed
    assert not ctl.adapters and not ctl.store.commands() and ctl.store.verify_audit()


@pytest.mark.parametrize("token_fields", [
    pytest.param({}, id="missing-ttl"),
    pytest.param({"expiresIn": None}, id="null-ttl"),
    pytest.param({"expiresIn": True}, id="boolean-ttl"),
    pytest.param({"expiresIn": 0}, id="zero-integer"),
    pytest.param({"expiresIn": "0"}, id="zero-string"),
    pytest.param({"expiresIn": -60}, id="negative-integer"),
    pytest.param({"expiresIn": "-60"}, id="signed-string"),
    pytest.param({"expiresIn": "3600.0"}, id="fractional-string"),
    pytest.param({"expiresIn": "3e3"}, id="exponent-string"),
    pytest.param({"expiresIn": " 3600 "}, id="whitespace"),
    pytest.param({"expiresIn": "３６００"}, id="non-ascii-decimal"),
    pytest.param({"expiresIn": "9" * 100}, id="oversized-string"),
    pytest.param({"expiresIn": 10**12 + 1}, id="oversized-integer"),
    pytest.param({"expiresIn": "3600", "accessToken": "Bearer "}, id="empty-bearer-token"),
])
def test_malformed_auth_token_never_saves_or_leaks(local, monkeypatch, token_fields):
    c, ctl = local
    h = login(local)
    revision = configure(c, h)
    response_fields = {
        "code": "1000000", "accessToken": TOKEN, "refreshToken": REFRESH_TOKEN, "requestId": REQUEST_ID,
        **token_fields,
    }
    requests, clients = transport(monkeypatch, ctl, lambda request: ok(**response_fields))
    result = c.post("/api/connections/deye", json=payload(revision), headers=h)
    assert_auth_failure(result, ctl, requests, clients, response_status=400, error="deye_token_response_invalid",
                        stage="BUSINESS_RESPONSE", http_status=200, vendor_code="1000000", code_state="PRESENT")


@pytest.mark.parametrize(
    "status,code,stage,code_state,vendor_code,response_status,error",
    [
        (401, "2100001", "HTTP_RESPONSE", "ABSENT", None, 400, "deye_authentication_failed"),
        (429, "2100001", "HTTP_RESPONSE", "ABSENT", None, 400, "deye_vendor_rate_limited"),
        (503, "2100001", "HTTP_RESPONSE", "ABSENT", None, 503, "deye_authentication_unavailable"),
        (None, None, "TRANSPORT", "ABSENT", None, 503, "deye_authentication_unavailable"),
        (200, "2100001", "BUSINESS_RESPONSE", "PRESENT", "2100001", 400, "deye_authentication_failed"),
        (200, None, "BUSINESS_RESPONSE", "NULL", None, 400, "deye_authentication_failed"),
        (200, PASSWORD, "BUSINESS_RESPONSE", "UNRECOGNIZED", None, 400, "deye_authentication_failed"),
        (200, {"appSecret": APP["app_secret"]}, "BUSINESS_RESPONSE", "UNRECOGNIZED", None, 400,
         "deye_authentication_failed"),
        (200, "9" * 100, "BUSINESS_RESPONSE", "UNRECOGNIZED", None, 400, "deye_authentication_failed"),
    ],
    ids=["unauthorized", "upstream-limit", "upstream-unavailable", "timeout", "business-code", "null-code",
         "secret-code", "structured-code", "oversized-code"],
)
def test_rejected_auth_returns_only_bounded_diagnostic(
    local, monkeypatch, status, code, stage, code_state, vendor_code, response_status, error,
):
    c, ctl = local
    h = login(local)
    revision = configure(c, h)

    def handler(request):
        if status is None:
            raise httpx.ReadTimeout(PASSWORD, request=request)
        return httpx.Response(status, headers={"X-Vendor-Context": APP["app_id"]}, json={
            "success": False, "code": code, "msg": f"{EMAIL} {PASSWORD} {APP['app_secret']}",
            "requestId": REQUEST_ID, "accessToken": TOKEN, "refreshToken": REFRESH_TOKEN,
        })

    requests, clients = transport(monkeypatch, ctl, handler)
    result = c.post("/api/connections/deye", json=payload(revision), headers=h)
    assert_auth_failure(result, ctl, requests, clients, response_status=response_status, error=error,
                        stage=stage, http_status=status, vendor_code=vendor_code, code_state=code_state)


def test_rotation_disable_and_reconnect_preserve_id_but_block_old_credentials(local, monkeypatch):
    c, ctl = local
    h = login(local)
    revision = configure(c, h)
    transport(monkeypatch, ctl)
    first = c.post("/api/connections/deye", json=payload(revision), headers=h).json()["id"]
    before = ctl.store.get("integration", first)["credential_revision"]
    assert c.post("/api/connections/deye", json=payload(revision), headers=h).status_code == 409
    second = configure(c, h, revision=revision)
    assert not ctl.store.get("integration", first)["enabled"]
    assert c.post(f"/api/integrations/{first}/enabled", json={"enabled": True}, headers=h).status_code == 409
    # Even a direct stale enable cannot bypass the controller's application fence.
    row = ctl.store.get("integration", first)
    row["enabled"] = True
    ctl.store.put("integration", first, row)
    with pytest.raises(SafetyError, match="deye_application_reconnect_required"):
        ctl.integration_adapter(first)
    assert (
        c.post("/api/connections/deye", json=payload(revision, integration_id=first), headers=h).status_code
        == 409
    )
    assert (
        c.post(
            "/api/connections/deye",
            json=payload(second, integration_id=first, email="other@example.invalid"),
            headers=h,
        ).status_code
        == 409
    )
    result = c.post("/api/connections/deye", json=payload(second, integration_id=first), headers=h)
    assert result.status_code == 201 and result.json()["id"] == first
    assert ctl.store.get("integration", first)["credential_revision"] != before
    assert (
        c.post("/api/admin/deye-applications/eu/disable", json={"revision": second}, headers=h).status_code
        == 200
    )
    assert not ctl.store.get("integration", first)["enabled"]
    assert c.post("/api/connections/deye", json=payload(second), headers=h).status_code == 409
    assert not ctl.store.commands()


@pytest.mark.parametrize("change", ["application", "app_aba", "role", "session", "integration_aba"])
def test_context_rechecked_after_vendor_await_before_persistence(local, monkeypatch, change):
    c, ctl = local
    h = login(local)
    revision = configure(c, h)

    def handler(request):
        if change in ("application", "app_aba"):
            old = ctl.store.get("deye_application", "eu")
            ctl.store.put("deye_application", "eu", {**old, "enabled": False})
            if change == "app_aba":
                ctl.store.put("deye_application", "eu", old)
        elif change == "role":
            ctl.store.db.execute("UPDATE users SET role='Viewer' WHERE id='admin'")
        elif change == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        return httpx.Response(
            200, json={"success": True, "code": 1000000, "accessToken": "SYNTHETIC-TOKEN", "expiresIn": 3600}
        )

    requests, clients = transport(monkeypatch, ctl, handler)
    if change == "integration_aba":
        original = ctl.registry.create

        def factory(config, credentials, budgets):
            adapter = original(config, credentials, budgets)
            authenticate = adapter.authenticate

            async def changed():
                token = await authenticate()
                ctl.store.put("integration", config["id"], config)
                ctl.store.db.execute(
                    "DELETE FROM entities WHERE kind='integration' AND id=?", (config["id"],)
                )
                return token

            adapter.authenticate = changed
            return adapter

        monkeypatch.setattr(ctl.registry, "create", factory)
    result = c.post("/api/connections/deye", json=payload(revision), headers=h)
    assert result.status_code == 409
    assert not ctl.store.list("integration")
    assert clients[0].is_closed and len(requests) == 1


def test_missing_config_revision_csrf_rate_limit_and_validation(local, monkeypatch):
    c, ctl = local
    h = login(local)
    assert c.post("/api/connections/deye", json=payload("none"), headers=h).status_code == 409
    assert c.post("/api/admin/deye-applications/eu", json=APP).status_code == 403
    revision = configure(c, h)
    assert c.post("/api/admin/deye-applications/eu", json=APP, headers=h).status_code == 409
    for update in (
        {"region": "https://invalid.test"},
        {"email": "invalid"},
        {"password": ""},
        {"app_secret": "injected"},
    ):
        result = c.post("/api/connections/deye", json=payload(revision, **update), headers=h)
        assert result.status_code == 422
        assert PASSWORD not in result.text
    requests, _ = transport(monkeypatch, ctl, lambda request: httpx.Response(403, json={}))
    for _ in range(6):
        assert c.post("/api/connections/deye", json=payload(revision), headers=h).status_code == 400
    assert c.post("/api/connections/deye", json=payload(revision), headers=h).status_code == 429
    assert len(requests) == 6


def test_application_save_rolls_back_vault_and_metadata_on_audit_failure(local, monkeypatch):
    c, ctl = local
    h = login(local)

    def fail(*args, **kwargs):
        raise RuntimeError("SYNTHETIC audit failure")

    monkeypatch.setattr(ctl.store, "audit", fail)
    with pytest.raises(RuntimeError, match="SYNTHETIC audit failure"):
        c.post("/api/admin/deye-applications/eu", json=APP, headers=h)
    assert not ctl.store.list("deye_application")
    assert ctl.store.db.execute("SELECT count(*) FROM secrets").fetchone()[0] == 0


def test_deye_collector_association_flows_through_shared_equipment_view(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    revision = configure(client, headers)
    collector, inverter = "SYNTHETIC-LOGGER", "SYNTHETIC-CHILD"
    collection_time = int((utcnow() - timedelta(minutes=1)).timestamp())

    def handler(request):
        match request.url.path:
            case "/v1.0/account/token":
                return ok(accessToken=TOKEN, expiresIn="3600")
            case "/v1.0/station/list":
                return ok(stationList=[{"id": 1}], total=1)
            case "/v1.0/station/device":
                return ok(deviceListItems=[
                    {"deviceSn": collector, "deviceType": "COLLECTOR", "deviceId": 2, "stationId": 1,
                     "collectionTime": collection_time, "productId": "PRODUCT-123"},
                    {"deviceSn": inverter, "deviceType": "INVERTER", "deviceId": 3, "stationId": 1, "parentId": 2},
                ], total=2)
            case "/v1.0/device/latest":
                return ok(deviceDataList=[{"deviceSn": inverter, "dataList": [{"key": "fixturePower", "value": 9}]}])
            case "/v1.0/station/latest":
                assert json.loads(request.content) == {"stationId": 1}
                return ok(generationPower=0, consumptionPower=950, batterySOC=47, lastUpdateTime=1795864000,
                          gridPower=-234, batteryPower=100)
            case _:
                raise AssertionError(request.url.path)

    transport(monkeypatch, ctl, handler)
    linked = client.post("/api/connections/deye", json=payload(revision), headers=headers)
    assert linked.status_code == 201, linked.text
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    devices = {record["vendor_id"]: record["id"] for record in client.get("/api/fleet").json()["devices"]}
    detail = client.get("/api/devices/" + devices[collector]).json()
    assert detail["related_equipment"]["quality"] == "VENDOR_REPORTED"
    assert detail["related_equipment"]["control_eligible"] is False
    assert [child["id"] for child in detail["related_equipment"]["children"]] == [devices[inverter]]
    assert detail["latest"]["samples"] == []
    assert detail["collection_receipt"] is None
    assert detail["inventory_observation"]["source"] == "VENDOR_INVENTORY"
    assert detail["inventory_observation"]["product_code"] == "PRODUCT-123"
    assert detail["device"]["identity"]["model"] is None
    fleet = client.get("/api/fleet").json()
    station = next(site["vendor_report"] for site in fleet["sites"] if site["vendor"] == "Deye")
    assert station["power"] == {"pv_w": 0, "load_w": 950, "battery_soc": 47, "battery_w": -100}
    assert station["control_eligible"] is False
    status = ctl.store.get("integration_state", linked.json()["id"])
    assert status["batch_devices"]["COLLECTOR"] == {"requested": 1, "received": 0, "with_values": 0}
    assert not ctl.store.commands()


@pytest.mark.parametrize("outcome", [
    "complete", "heartbeat", "identity-reverted", "declined", "different-device", "different-order",
])
def test_explicit_device_configuration_read_preserves_source_and_scope(local, monkeypatch, outcome):
    client, ctl = local
    headers = login(local)
    revision = configure(client, headers)
    inverter, collector = "SYNTHETIC-INVERTER", "SYNTHETIC-COLLECTOR"
    setting_reads = []
    read = Deye.dynamic_control_read

    async def fast_read(adapter, serial, **kwargs):
        return await read(adapter, serial, poll_interval=0, **kwargs)

    monkeypatch.setattr(Deye, "dynamic_control_read", fast_read)

    def handler(request):
        match request.url.path:
            case "/v1.0/account/token":
                return ok(accessToken=TOKEN, expiresIn="3600")
            case "/v1.0/station/list":
                return ok(stationList=[{"id": 1}], total=1)
            case "/v1.0/station/device":
                return ok(deviceListItems=[
                    {"deviceSn": inverter, "deviceType": "INVERTER", "deviceId": 2, "stationId": 1},
                    {"deviceSn": collector, "deviceType": "COLLECTOR", "deviceId": 3, "stationId": 1},
                ], total=2)
            case "/v1.0/strategy/dynamicControl/read":
                setting_reads.append(json.loads(request.content))
                if outcome == "declined":
                    return httpx.Response(200, json={"code": "987654", "success": False, "msg": "PRIVATE-CANARY"})
                if outcome in {"heartbeat", "identity-reverted"}:
                    device = next(d for d in ctl.devices() if d.vendor_id == inverter)
                    baseline = device.model_dump(mode="json")
                    if outcome == "heartbeat":
                        ctl.store.put("device", device.id, baseline | {
                            "last_seen": "2026-11-29T02:00:00Z", "online": True,
                        })
                    else:
                        changed = baseline | {"identity": baseline["identity"] | {"model": "SIM-2"}}
                        ctl.store.put("device", device.id, changed)
                        ctl.store.put("device", device.id, baseline)
                return ok(code="1106000", orderId="123", deviceSn=inverter)
            case "/v1.0/strategy/dynamicControl/readResult":
                setting_reads.append(json.loads(request.content))
                return ok(status=666, orderId=444 if outcome == "different-order" else 123,
                          deviceSn=collector if outcome == "different-device" else inverter,
                          maxChargeCurrent=0, unrelated="fixture")
            case "/v1.0/device/latest":
                return ok(deviceDataList=[])
            case "/v1.0/station/latest":
                return ok(generationPower=0)
            case _:
                raise AssertionError(request.url.path)

    transport(monkeypatch, ctl, handler)
    response = client.post("/api/connections/deye", json=payload(revision), headers=headers)
    assert response.status_code == 201, response.text
    assert client.post("/api/sync", json={}, headers=headers).status_code == 200
    devices = {d.vendor_id: d.id for d in ctl.devices()}
    path = f"/api/devices/{devices[inverter]}"
    assert "requested-device" in client.get(f"{path}/configuration-options").json()["scopes"]
    rejected = client.post(f"/api/devices/{devices[collector]}/configuration?group=device", json={}, headers=headers)
    assert rejected.status_code == 409
    assert not setting_reads
    result = client.post(f"{path}/configuration?group=device", json={}, headers=headers)
    if outcome == "declined":
        assert setting_reads == [{"deviceSn": inverter}]
        assert result.status_code == 409
        assert result.json()["error"] == "vendor_request_rejected"
        assert result.json()["diagnostic"]["vendor_code"] == "987654"
        assert "PRIVATE-CANARY" not in result.text
    elif outcome == "identity-reverted":
        assert setting_reads == [{"deviceSn": inverter}]
        assert result.status_code == 409
        assert result.json()["error"] == "vendor_read_context_changed"
    else:
        assert setting_reads == [{"deviceSn": inverter}, {"orderId": 123}]
    if outcome in {"complete", "heartbeat"}:
        assert result.status_code == 200, result.text
        assert result.json()["values"] == {"maxChargeCurrent": 0}
        assert result.json()["freshness_verified"] is False and result.json()["device_timestamp"] is None
    elif outcome not in {"declined", "identity-reverted"}:
        assert result.status_code == 409
        assert result.json()["error"] == "vendor_device_identity_invalid"
    assert not ctl.store.commands()
