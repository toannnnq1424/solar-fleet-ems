"""Synthetic explicit mode reads; no real accounts, sessions or hardware."""

import asyncio
import json
from datetime import timedelta

import httpx
import pytest
from test_configuration_inspection import discovered
from test_device_charts import setup_reader
from test_goodwe_plus import envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_operating_mode import FUNCTION, MODE_READ, decode
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.operating_mode import OperatingModeReport


def payload(value=11):
    return {"items": [{"functionName": FUNCTION, "value": {FUNCTION: value}}]}


async def ready_adapter(client):
    adapter = await discovered(client)
    # The controller marks readiness only after its complete discovery commits.
    adapter.inventory_ready = True
    return adapter


@pytest.mark.parametrize(
    "value,mode",
    [
        (-1, "ai"),
        (11, "battery_charging"),
        ("12", "battery_discharging"),
        (102, "tou"),
        (255, "forced_shutdown_standby"),
        (0, None),
        (999, None),
        (None, None),
    ],
)
def test_known_and_unrecognized_modes_never_default_to_self_use(value, mode):
    result = decode(payload(value), "fixture")
    assert result.mode == mode and result.control_eligible is False and result.source_timestamp is None
    assert result.received_at.utcoffset() is not None
    assert decode({"items": []}, "fixture").mode is None


@pytest.mark.parametrize(
    "data",
    [
        None,
        [],
        {},
        {"items": None},
        {"items": [None]},
        {"items": payload()["items"] * 2},
        {"sn": "foreign", **payload()},
        {"items": [{"functionName": "Backup", "value": {FUNCTION: 11}}]},
        {"items": [{"functionName": FUNCTION, "value": 11}]},
        *[payload(v) for v in [True, False, 11.0, {}, [], "SECRET_CANARY", float("nan"), float("inf")]],
    ],
)
def test_malformed_or_cross_target_responses_fail_without_raw_echo(data):
    with pytest.raises(VendorError, match="vendor_invalid_operating_mode") as exc:
        decode(data, "fixture")
    assert "SECRET_CANARY" not in str(exc.value)


@pytest.mark.asyncio
async def test_exact_discovered_read_and_no_extra_function_or_write_endpoint():
    calls = []

    def handler(req):
        calls.append(req)
        if req.url.path == MODE_READ:
            assert req.method == "POST" and json.loads(req.content) == {
                "sn": "fixture-inverter",
                "functionName": [FUNCTION],
            }
            return envelope(payload())
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = await ready_adapter(client)
        assert (await adapter.operating_mode("fixture-inverter")).mode == "battery_charging"
        assert (
            len([r for r in calls if r.url.path == MODE_READ]) == 1 and adapter.settings_read_permit is None
        )
        before = len(calls)
        with pytest.raises(VendorError):
            await adapter.read(MODE_READ, body={"sn": "fixture-inverter", "functionName": [FUNCTION]})
        for body in [
            {"sn": "fixture-inverter", "functionName": ["Backup"]},
            {"sn": "foreign", "functionName": [FUNCTION]},
            {"sn": "fixture-inverter", "functionName": [FUNCTION], "waitingForDevice": True},
        ]:
            adapter.settings_read_permit = (MODE_READ, body)
            with pytest.raises(VendorError):
                await adapter.read(MODE_READ, body=body)
        adapter.settings_read_permit = None
        for path in [
            "/web/sems/sems-remote/api/v1/remote/set",
            "/web/sems/sems-remote/api/v2/address/remote/get-work-mode",
        ]:
            with pytest.raises(VendorError):
                await adapter.read(path, body={"sn": "fixture-inverter"})
        assert len(calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["route", "missing", "kind", "cold", "cancel"])
async def test_read_requires_current_inventory_and_cleans_permit(change):
    async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
        adapter = await ready_adapter(client)
        if change == "missing":
            adapter.device_routes.clear()
        elif change == "kind":
            adapter.device_routes["fixture-inverter"] = ("fixture-plant", "SMART_METER")
        elif change == "cold":
            adapter.inventory_ready = False
        else:

            async def read(*args, **kwargs):
                if change == "cancel":
                    raise asyncio.CancelledError
                adapter.device_routes["fixture-inverter"] = ("foreign", "INVERTER")
                return payload()

            adapter.read = read
        with pytest.raises((VendorError, asyncio.CancelledError)):
            await adapter.operating_mode("fixture-inverter")
        assert adapter.settings_read_permit is None


def setup_mode(local, monkeypatch, reader=None):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    adapter.operating_mode_types = frozenset({ctl.device("sim-device").type})

    async def read(serial):
        return OperatingModeReport(serial=serial, mode="battery_charging")

    adapter.operating_mode = reader or read
    return c, ctl, adapter, binding


def test_common_api_scope_csrf_no_serial_or_storage_and_state_flag(local, monkeypatch):
    c, ctl, adapter, _ = setup_mode(local, monkeypatch)
    path = "/api/devices/sim-device/operating-mode"
    assert c.get("/api/control/device-state/sim-device").status_code == 401
    assert c.post(path, json={}).status_code == 403  # CSRF middleware runs before the route.
    h = login(local, "viewer")
    assert c.get("/api/control/device-state/sim-device").json()["operating_mode_available"] is True
    assert c.post(path, json={}).status_code == 403
    response = c.post(path, json={}, headers=h)
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "battery_charging" and data["device_id"] == "sim-device" and "serial" not in data
    assert data["control_eligible"] is False and data["source_timestamp"] is None
    assert not ctl.store.commands() and not ctl.store.list("operating_mode")
    login(local, "other")
    assert c.post(path, json={}, headers=h).status_code in (403, 404)


@pytest.mark.parametrize("change", ["serial", "binding_aba", "credential_aba", "session", "mode", "future"])
def test_late_context_or_malformed_output_does_not_release_observation(local, monkeypatch, change):
    c, ctl, adapter, binding = setup_mode(local, monkeypatch)

    async def read(serial):
        result = OperatingModeReport(serial=serial, mode="self_use")
        if change == "serial":
            return result.model_copy(update={"serial": "foreign"})
        if change == "mode":
            return result.model_copy(update={"mode": "SECRET_CANARY"})
        if change == "future":
            return result.model_copy(update={"received_at": utcnow() + timedelta(days=1)})
        if change == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        else:
            kind, key = (
                ("binding", binding)
                if change == "binding_aba"
                else ("integration", ctl.device("sim-device").integration_id)
            )
            original = ctl.store.get(kind, key)
            ctl.store.put(kind, key, {**original, "test_change": True})
            ctl.store.put(kind, key, original)
        return result

    adapter.operating_mode = read
    h = login(local, "viewer")
    r = c.post("/api/devices/sim-device/operating-mode", json={}, headers=h)
    assert r.status_code in (401, 409) and "SECRET_CANARY" not in r.text
    assert not ctl.store.commands() and not ctl.store.list("operating_mode")


def test_unimplemented_connection_does_not_trigger_network(local, monkeypatch):
    c, ctl, adapter, _ = setup_mode(local, monkeypatch)
    adapter.operating_mode_types = frozenset()
    h = login(local, "viewer")
    assert c.get("/api/control/device-state/sim-device").json()["operating_mode_available"] is False
    assert (
        c.post("/api/devices/sim-device/operating-mode", json={}, headers=h).json()["reason"]
        == "adapter_feature_not_implemented"
    )
