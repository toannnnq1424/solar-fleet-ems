"""Shared display-only log DTO and scoped API; synthetic readers only."""

from datetime import datetime

import pytest
from pydantic import ValidationError
from test_device_charts import setup_reader
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.domain import utcnow
from solar_fleet.vendor_control_history import (
    VendorControlHistory,
    VendorControlHistoryEntry,
    VendorControlHistoryItem,
    VendorControlHistoryQuery,
)

PATH = "/api/devices/sim-device/vendor-control-history"


def observation(serial="SIMULATOR-ONLY", page=1):
    return VendorControlHistory(serial=serial, page=page, total=1500, entries=[
        VendorControlHistoryEntry(
            issued_at="2026-10-23 10:00:00", channel="WEB", vendor_status="unknown_native_status",
            items=[VendorControlHistoryItem(label="fixture_setting", value="0")],
        ),
    ])


@pytest.mark.parametrize("page", [True, False, 0, -1, 101, "1", 1.0, None, [], {}])
def test_page_is_strict_and_bounded(page):
    with pytest.raises(ValidationError):
        VendorControlHistoryQuery(page=page)


@pytest.mark.parametrize("updates", [
    {"control_eligible": True}, {"control_eligible": 0}, {"available": 1},
    {"source": "VENDOR_CACHE"}, {"source_timestamp": utcnow()}, {"page_size": 16},
    {"total": True}, {"total": "1"}, {"total": 1.0}, {"total": -1}, {"total": 2**53},
    {"entries": [{}] * 16}, {"received_at": datetime(2026, 10, 23)}, {"order_id": "fabricated"},
])
def test_dto_cannot_claim_control_freshness_order_or_unbounded_data(updates):
    with pytest.raises(ValidationError):
        VendorControlHistory.model_validate({**observation().model_dump(), **updates})


def test_dto_redacts_allowed_text_and_never_parses_issue_time():
    value = VendorControlHistory(serial="fixture", page=1, total=1, entries=[
        VendorControlHistoryEntry(
            issued_at="timezone=unverified token=ISSUE_SECRET", vendor_status="token=STATUS_SECRET",
            items=[VendorControlHistoryItem(label="password", value="VALUE_SECRET"),
                   VendorControlHistoryItem(label="token=LABEL_SECRET", value=None),
                   VendorControlHistoryItem(label="fixture", value="Bearer VALUE_SECRET")],
        ),
    ])
    assert value.source_timestamp is None and value.control_eligible is False
    assert value.entries[0].issued_at.startswith("timezone=unverified")
    assert all(secret not in value.model_dump_json() for secret in (
        "ISSUE_SECRET", "STATUS_SECRET", "VALUE_SECRET", "LABEL_SECRET"))


def test_api_shape_operator_privacy_readonly_and_no_storage(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    calls = []

    async def read(serial, page):
        calls.append((serial, page))
        return observation(serial, page)

    adapter.vendor_control_history = read
    headers = login(local, "operator")
    before = list(ctl.store.db.iterdump())
    assert not ctl.engine.writes_enabled
    for page in (1, 100):
        response = c.post(PATH, json={"page": page}, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert set(data) == {"device_id", "available", "source", "control_eligible", "source_timestamp",
                             "received_at", "page", "page_size", "total", "entries"}
        assert data["device_id"] == "sim-device" and data["available"] is True
        assert data["source"] == "VENDOR_CONTROL_HISTORY" and data["page_size"] == 15
        assert data["page"] == page and data["source_timestamp"] is None
        assert data["control_eligible"] is False
        assert set(data["entries"][0]) == {"issued_at", "channel", "vendor_status", "items"}
    assert calls == [("SIMULATOR-ONLY", 1), ("SIMULATOR-ONLY", 100)]
    assert list(ctl.store.db.iterdump()) == before
    assert not ctl.store.commands()


def test_api_auth_csrf_site_and_optional_reader(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    calls = []

    async def read(serial, page):
        calls.append((serial, page))
        return observation(serial, page)

    adapter.vendor_control_history = read
    assert c.post(PATH, json={"page": 1}).status_code in (401, 403)
    headers = login(local, "viewer")
    assert c.post(PATH, json={"page": 1}, headers=headers).status_code == 403
    login(local, "operator")
    assert c.post(PATH, json={"page": 1}).status_code == 403
    assert c.post(PATH, json={"page": 1}, headers=login(local, "other")).status_code == 403
    assert not calls
    del adapter.vendor_control_history
    response = c.post(PATH, json={"page": 1}, headers=login(local, "operator"))
    assert response.status_code == 200 and response.json()["available"] is False
    assert response.json()["entries"] == []
    assert not ctl.store.commands()


@pytest.mark.parametrize("body", [
    {}, {"page": True}, {"page": 101}, {"page": "1"}, {"page": 1.0},
    {"page": 1, "sn": "foreign"}, {"page": 1, "plantId": "foreign"},
    {"page": 1, "timespan": 0}, {"page": 1, "size": 100}, {"page": 1, "filters": []},
])
def test_api_rejects_extra_scope_filters_and_invalid_page_before_reader(local, monkeypatch, body):
    c, _, adapter, _ = setup_reader(local, monkeypatch)

    async def forbidden(*args):
        raise AssertionError("invalid input reached vendor reader")

    adapter.vendor_control_history = forbidden
    assert c.post(PATH, json=body, headers=login(local, "operator")).status_code == 422


@pytest.mark.parametrize("mutation", [
    "serial", "page", "source", "eligibility", "timestamp", "nested", "operator", "oversized",
    "binding", "binding_aba", "session", "role", "adapter", "device", "integration", "site",
])
def test_api_revalidates_dto_and_authority_after_await(local, monkeypatch, mutation):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)

    async def read(serial, page):
        value = observation(serial, page)
        if mutation in ("binding", "binding_aba"):
            original = ctl.store.get("binding", binding)
            ctl.store.put("binding", binding, {**original, "telemetry_enabled": False})
            if mutation == "binding_aba":
                ctl.store.put("binding", binding, original)
        if mutation == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        if mutation == "role":
            ctl.store.db.execute("UPDATE users SET role='Viewer' WHERE id='operator'")
        if mutation == "adapter":
            ctl.adapters.clear()
        if mutation in ("device", "integration", "site"):
            key = {"device": "sim-device", "integration": "sim-account", "site": "sim-site"}[mutation]
            original = ctl.store.get(mutation, key)
            ctl.store.put(mutation, key, {**original, "name": "changed during read"})
        if mutation == "nested":
            value.entries[0].items[0].value = {"token": "SECRET_CANARY"}
        if mutation == "operator":
            return {**value.model_dump(), "operator": "SECRET_CANARY@example.invalid"}
        updates = {
            "serial": {"serial": "foreign"}, "page": {"page": 2}, "source": {"source": "VENDOR_CACHE"},
            "eligibility": {"control_eligible": True}, "timestamp": {"source_timestamp": utcnow()},
            "oversized": {"entries": value.entries * 16},
        }.get(mutation, {})
        return value.model_copy(update=updates)

    adapter.vendor_control_history = read
    response = c.post(PATH, json={"page": 1}, headers=login(local, "operator"))
    assert response.status_code in (401, 403, 409)
    assert "SECRET_CANARY" not in response.text and "input_value" not in response.text
    assert not ctl.store.commands()


def test_api_reapplies_redaction_to_mutated_nested_models(local, monkeypatch):
    c, _, adapter, _ = setup_reader(local, monkeypatch)

    async def read(serial, page):
        value = observation(serial, page)
        value.entries[0].vendor_status = "token=SECRET_CANARY"
        value.entries[0].items[0].label = "password"
        value.entries[0].items[0].value = "SECRET_CANARY"
        return value

    adapter.vendor_control_history = read
    response = c.post(PATH, json={"page": 1}, headers=login(local, "operator"))
    assert response.status_code == 200 and "SECRET_CANARY" not in response.text
