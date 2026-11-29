"""Synthetic vendor display metadata; never a control limit or physical test."""

import copy

import httpx
import pytest
from pydantic import ValidationError
from test_configuration_inspection import discovered, handler, menu
from test_device_charts import setup_reader
from test_requested_settings import requested_handler
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_settings import declared_numeric_range
from solar_fleet.configuration_inspection import (
    ConfigurationInspection,
    SettingInterval,
    SettingObservation,
    SettingsSection,
)


def metadata(raw="[0,1000]", gain=10, **changes):
    return {"control": 3, "range": raw, "gain": gain, **changes}


@pytest.mark.parametrize("raw,gain,expected", [
    ("[0,1000]", 10, [(0, 100, True, True)]),
    ("(-100,0],[1,20)", 10, [(-10, 0, False, True), (0.1, 2, True, False)]),
    (" [ 0 , 0 ] ", 1, [(0, 0, True, True)]),
    ("[0.5,2.5]", 0.5, [(1, 5, True, True)]),
])
def test_declared_intervals_preserve_union_and_boundary_semantics(raw, gain, expected):
    intervals = declared_numeric_range(metadata(raw, gain))
    assert [(i.minimum, i.maximum, i.minimum_inclusive, i.maximum_inclusive) for i in intervals] == expected


@pytest.mark.parametrize("changes", [
    {"control": True}, {"control": "3"}, {"control": 4}, {"control": None},
    {"gain": None}, {"gain": True}, {"gain": "10"}, {"gain": 0}, {"gain": -1},
    {"gain": float("nan")}, {"gain": float("inf")}, {"gain": 10**1000}, {"gain": 5e-324},
    {"range": None}, {"range": ""}, {"range": "[0,100],"}, {"range": "(0,0]"},
    {"range": "[2,1]"}, {"range": "[0,1];[2,3]"}, {"range": "[0,1],SECRET_CANARY"},
    {"range": "[0,1e3]"}, {"range": "[0,NaN]"}, {"range": "[0,100]" * 100},
    {"range": ",".join(["[0,1]"] * 9)}, {"range": "[0,1] garbage"},
])
def test_unknown_or_malformed_metadata_never_defaults_or_executes(changes):
    assert declared_numeric_range(metadata(**changes)) is None
    assert declared_numeric_range({}) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("requested", [False, True])
async def test_cache_and_request_share_declared_range_without_rescaling_value(requested):
    menus = copy.deepcopy(menu())
    rows = menus["functionMenus"]["children"][0]["functions"]
    rows[2].update(metadata("[0,1000]", 10))
    rows[3].update(metadata("[0,600]", 10))
    rows[4].update(metadata("[0,999]", 1))  # Unknown keys stay unknown.
    calls = []
    handle = requested_handler(calls, menus=menus) if requested else handler(calls, menus=menus)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        result = await (adapter.request_configuration_read if requested else adapter.inspect_configuration)("fixture-inverter")
        soc, power, unknown = result.sections[0].settings[2:]
        assert soc.value == 0 and soc.declared_range[0].maximum == 100
        assert power.value == 65 and power.declared_range[0].maximum == 60
        assert power.unit is None  # No invented unit, clamp or second gain division.
        assert unknown.declared_range is None
        assert not result.control_eligible and result.source_timestamp is None
        assert not any("setDevice" in request.url.path for request in calls)


@pytest.mark.parametrize("change", [
    {"minimum": float("nan")}, {"maximum": float("inf")}, {"minimum": True},
    {"minimum": 2}, {"minimum_inclusive": "true"},
    {"maximum": 0, "maximum_inclusive": False}, {"address": "PRIVATE_CANARY"},
])
def test_shared_range_dto_rejects_invalid_or_extra_fields(change):
    with pytest.raises(ValidationError):
        SettingInterval.model_validate({"minimum": 0., "maximum": 1.,
            "minimum_inclusive": True, "maximum_inclusive": True, **change})


def test_api_revalidates_tampered_range_no_control_eligibility(local, monkeypatch):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)
    interval = SettingInterval(minimum=0., maximum=100., minimum_inclusive=True, maximum_inclusive=True)
    async def inspect(serial):
        return ConfigurationInspection(serial=serial, sections=[SettingsSection(number=1, settings=[
            SettingObservation(kind="charge_end_soc", value=50., state="cached", declared_range=[interval])])])
    adapter.inspect_configuration = inspect
    headers = login(local)
    path = "/api/devices/sim-device/configuration-inspection"
    result = client.post(path, json={}, headers=headers)
    assert result.status_code == 200
    assert result.json()["sections"][0]["settings"][0]["declared_range"][0]["maximum"] == 100
    assert result.json()["control_eligible"] is False
    interval.maximum = float("inf")  # Bypass construction to exercise API revalidation.
    assert client.post(path, json={}, headers=headers).status_code == 409
    assert not controller.store.commands()
