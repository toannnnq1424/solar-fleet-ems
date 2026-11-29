"""Observation integrity at shared and GoodWe parameter boundaries; synthetic only."""

import copy
import json

import httpx
import pytest
from pydantic import ValidationError
from test_configuration_inspection import discovered, handler, inspection, menu
from test_device_charts import setup_reader
from test_goodwe_plus import envelope
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_settings import CACHE, PARAMETERS, parameter_value
from solar_fleet.configuration_inspection import SettingObservation
from solar_fleet.domain import VendorError

BAD_ROWS = [
    {"kind": "charge_power", "state": state, "value": 42}
    for state in ("unavailable", "ambiguous", "action")
] + [
    {"kind": "charge_power", "state": state, "value": None}
    for state in ("cached", "reported")
] + [
    {"kind": kind, "state": "cached", "value": 42}
    for kind in ("charge_start", "charge_stop", "other")
] + [
    {"kind": "charge_power", "state": "action"},
    {"kind": "charge_power", "state": "cached", "value": 0, "unit": "PRIVATE_CANARY"},
    {"kind": "charge_start", "state": "action", "unit": "%"},
]


@pytest.mark.parametrize("row", BAD_ROWS)
def test_shared_observation_rejects_inconsistent_state_and_private_units(row):
    with pytest.raises(ValidationError):
        SettingObservation(**row)


@pytest.mark.parametrize("requested", [False, True])
@pytest.mark.parametrize("as_model", [False, True])
def test_api_revalidates_nested_state_and_unit_without_leaking(local, monkeypatch, requested, as_model):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)
    headers = login(local)
    route = "configuration-read" if requested else "configuration-inspection"
    for row in BAD_ROWS:
        # Use matching read provenance when applicable; rejection must come from
        # the contradictory observation, not an unrelated route/source mismatch.
        row = {**row}
        if requested and row["state"] == "cached":
            row["state"] = "reported"

        async def read(serial):
            result = inspection(serial)
            result.source = "VENDOR_REQUEST" if requested else "VENDOR_CACHE"
            if as_model:
                result.sections[0].settings[0] = result.sections[0].settings[0].model_copy(update={
                    "value": None, "unit": None, **row})
                return result
            payload = result.model_dump()
            payload["sections"][0]["settings"] = [row]
            return payload

        setattr(adapter, "request_configuration_read" if requested else "inspect_configuration", read)
        response = client.post(f"/api/devices/sim-device/{route}", json={}, headers=headers)
        assert response.status_code == 409
        assert "PRIVATE_CANARY" not in response.text
    assert not controller.store.commands()


@pytest.mark.parametrize("state", ["cached", "reported"])
@pytest.mark.parametrize("unit", [None, "%", "W", "kW", "A", "V"])
def test_valid_zero_with_explicit_read_state_is_preserved(state, unit):
    row = SettingObservation(kind="charge_power", state=state, value=0, unit=unit)
    assert row.value == 0 and row.unit == unit


@pytest.mark.parametrize("state", ["ambiguous", "unavailable"])
def test_unknown_value_can_keep_numeric_metadata(state):
    row = SettingObservation(kind="charge_power", state=state, unit="kW")
    assert row.value is None


@pytest.mark.asyncio
@pytest.mark.parametrize("requested", [False, True])
@pytest.mark.parametrize("collision", ["numeric", "unknown", "action", "indexed"])
async def test_duplicate_function_identity_is_not_read_as_an_independent_parameter(requested, collision):
    """Distinct address keys must not hide a contradictory function association."""
    calls, menus = [], copy.deepcopy(menu())
    rows = menus["functionMenus"]["children"][0]["functions"]
    if collision == "numeric":
        rows[3]["id"] = rows[2]["id"]
    elif collision == "indexed":
        rows[3].update(id=rows[2]["id"], bitAddress=0)
    else:
        rows[0 if collision == "action" else 4]["id"] = rows[2]["id"]

    target = PARAMETERS if requested else CACHE
    base = handler(calls, menus=menus)

    def handle(req):
        if req.url.path == target:
            calls.append(req)
            # Both numeric rows collide in the first case, so no parameter
            # request should occur. Other collisions leave only power readable.
            assert collision not in ("numeric", "indexed")
            body = {"sn": "fixture-inverter", "addresses": ["13"],
                    "addrFuncMap": {"13": "994"}}
            if requested:
                body["bitAddresses"] = []
            assert json.loads(req.content) == body
            # An unsolicited value for the ambiguous SOC must not restore it.
            return envelope({"resultValues": {"fixture-inverter": {
                "12": [{"value": 99}], "13": [{"value": 0}],
            }}})
        assert req.url.path not in (CACHE, PARAMETERS)
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read("fixture-inverter")

    soc, power = result.sections[0].settings[2:4]
    assert soc.state == "ambiguous" and soc.value is None
    if collision in ("numeric", "indexed"):
        assert power.state == "ambiguous" and power.value is None
        assert not any(r.url.path in (CACHE, PARAMETERS) for r in calls)
    else:
        assert power.state == ("reported" if requested else "cached") and power.value == 0
        assert sum(r.url.path == target for r in calls) == 1
    assert result.control_eligible is False and result.source_timestamp is None
    assert adapter.settings_read_permit is None and not adapter.settings_inspection_lock.locked()
    assert not any("setDevice" in r.url.path for r in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize("requested", [False, True])
@pytest.mark.parametrize("case,raw,expected", [
    ("missing", None, None), ("null", None, None), ("empty", [], None),
    ("missing_row_value", [{}], None), ("null_row", [{"value": None}], None),
    ("numeric_zero", 0, 0), ("string_zero", "0", 0),
    ("numeric_row_zero", [{"value": 0}], 0),
    ("string_row_zero", [{"value": "0"}], 0),
])
async def test_actual_nested_result_shape_preserves_each_missing_value_and_zero(requested, case, raw, expected):
    calls = []
    values = {"13": [{"value": "0"}]}
    if case != "missing":
        values["12"] = raw
    payload = {"sn": "fixture-inverter", "data": {"12": 91, "13": 82},
               "resultValues": {"fixture-inverter": values}}
    original = copy.deepcopy(payload)
    target = PARAMETERS if requested else CACHE
    base = handler(calls)

    def handle(req):
        if req.url.path == target:
            calls.append(req)
            return envelope(payload)
        assert req.url.path not in (CACHE, PARAMETERS)
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handle)) as client:
        adapter = await discovered(client)
        read = adapter.request_configuration_read if requested else adapter.inspect_configuration
        result = await read("fixture-inverter")

    soc, power = result.sections[0].settings[2:4]
    state = "reported" if requested else "cached"
    assert soc.value == expected and soc.state == (state if expected is not None else "unavailable")
    assert power.value == 0 and power.state == state
    assert payload == original
    assert result.source == ("VENDOR_REQUEST" if requested else "VENDOR_CACHE")
    assert result.source_timestamp is None and result.control_eligible is False
    assert sum(r.url.path == target for r in calls) == 1
    assert not any(r.url.path == (CACHE if requested else PARAMETERS) for r in calls)


@pytest.mark.parametrize("raw", [
    False, True, [{"value": False}], [{"value": True}],
    float("nan"), float("inf"), float("-inf"),
    [{"value": float("nan")}], [{"value": float("inf")}],
    "NaN", "Infinity", "0e0", " 0 ", [{"value": "0%"}],
    10**1000, [{"value": 10**1000}],
])
def test_invalid_numeric_observations_never_become_zero_or_missing(raw):
    # Nonfinite numbers cannot be encoded by httpx JSON; exercise the actual
    # production scalar/row decoder directly instead of changing the fixture.
    with pytest.raises(VendorError, match="vendor_invalid_configuration_inspection"):
        parameter_value(raw)
