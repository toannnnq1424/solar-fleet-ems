"""Synthetic configured-mode contracts, independent from control commissioning."""

import asyncio
import copy
import json
from datetime import timedelta

import httpx
import pytest
from test_device_charts import setup_reader
from test_goodwe_plus import envelope, reply
from test_operating_mode import ready_adapter
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_mode_settings import SCHEME, decode, visible_modes
from solar_fleet.adapters.goodwe_operating_mode import MODE_READ
from solar_fleet.adapters.goodwe_settings import MENU
from solar_fleet.adapters.goodwe_settings_catalogue import RELATED
from solar_fleet.domain import VendorError, utcnow
from solar_fleet.mode_settings import ConfiguredSlot, ModeConfiguration, ModeSettingsReport

KINDS = ["self_use", "backup", "tou", "peak_shaving", "delayed_charge"]
NAMES = ["Backup", "TOUModeEnable", "DemandOrDelayed1", "DemandOrDelayed2", "TOU1", "TOU2"]


def values():
    return {
        "sn": "fixture-inverter",
        "items": [
            {
                "functionName": "Backup",
                "value": {
                    "BackupModeEnable": 1,
                    "BackupChargeModelEnable": 0,
                    "BackupPChargeP": 0,
                    "PRIVATE_CANARY": "never retain",
                },
            },
            {"functionName": "TOUModeEnable", "value": {"TOUModeEnable": 0}},
            {
                "functionName": "DemandOrDelayed1",
                "value": {
                    "DemandOrDelayedWeekEnable1": 252,
                    "DemandOrDelayedPowerLimit1": 12.5,
                    "DemandOrDelayedStart1": "17:00",
                    "DemandOrDelayedEnd1": "20:00",
                    "DemandOrDelayedWeek1": [1, 2],
                    "DemandOrDelayedSOC1": 20,
                },
            },
            {
                "functionName": "DemandOrDelayed2",
                "value": {
                    "DemandOrDelayedWeekEnable2": 5,
                    "DemandOrDelayedPowerLimit2": 550,
                    "DemandOrDelayedStart2": "11:00",
                    "DemandOrDelayedEnd2": "13:00",
                    "DemandOrDelayedWeek2": [0],
                    "DemandOrDelayedSOC2": 90,
                },
            },
            {
                "functionName": "TOU1",
                "value": {
                    "TOUWeekEnable1": 249,
                    "TOUStart1": "00:00",
                    "TOUEnd1": "24:00",
                    "TOUWeek1": [0, 1],
                    "TOUMonth1": [0, 1, 12],
                    "ChargeDischargePW1": 500,
                    "ChargeCutOffSet1": 0,
                },
            },
            {
                "functionName": "TOU2",
                "value": {
                    "TOUWeekEnable2": 6,
                    "TOUStart2": "00:00",
                    "TOUEnd2": "00:00",
                    "TOUWeek2": [],
                    "TOUMonth2": [],
                    "ChargeDischargePW2": 0,
                    "ChargeCutOffSet2": 0,
                },
            },
        ],
    }


def test_distinct_flags_slots_units_zero_and_no_defaults_or_private_fields():
    report = decode(values(), "fixture-inverter", KINDS, NAMES)
    assert [(m.kind, m.state) for m in report.modes] == [
        ("self_use", "default"),
        ("backup", "enabled"),
        ("tou", "disabled"),
        ("peak_shaving", "enabled"),
        ("delayed_charge", "disabled"),
    ]
    backup = report.modes[1]
    assert backup.grid_charge_enabled is False and backup.grid_charge_power_pct == 0
    tou, unused, peak, delay = report.slots
    assert tou.end == "24:00" and tou.soc_pct == 0 and tou.months == [0, 1] and tou.power_basis == "export"
    assert tou.power_pct == 50 and tou.direction == "discharge" and tou.weekdays == [0, 1]
    assert unused.configured is False and unused.power_pct == 0 and unused.enabled is False
    assert peak.import_limit_kw == 12.5 and peak.power_pct is None
    assert delay.power_pct == 55 and delay.import_limit_kw is None and delay.enabled is False
    assert "PRIVATE_CANARY" not in report.model_dump_json()
    assert report.source_timestamp is None and report.control_eligible is False


@pytest.mark.parametrize("value", [None, True, False, "1", 2, 99])
def test_missing_or_unsupported_flag_does_not_mean_off(value):
    data = values()
    data["items"][0]["value"]["BackupModeEnable"] = value
    assert decode(data, "fixture-inverter", KINDS, NAMES).modes[1].state == "unknown"


@pytest.mark.parametrize("change", ["duplicate", "foreign", "unrequested", "wrong_type", "too_many"])
def test_identity_and_structure_fail_without_value_echo(change):
    data = values()
    if change == "duplicate":
        data["items"].append(copy.deepcopy(data["items"][0]))
    elif change == "foreign":
        data["sn"] = "PRIVATE_CANARY"
    elif change == "unrequested":
        data["items"][0]["functionName"] = "PRIVATE_CANARY"
    elif change == "wrong_type":
        data["items"][0]["value"] = []
    else:
        data["items"] = [{}] * 30
    with pytest.raises(VendorError, match="vendor_invalid_mode_settings") as exc:
        decode(data, "fixture-inverter", KINDS, NAMES)
    assert "PRIVATE_CANARY" not in str(exc.value)


def test_absent_slot_fields_stay_missing_and_demand_partial_is_unknown():
    data = {
        "items": [
            {"functionName": "TOU1", "value": {}},
            {"functionName": "DemandOrDelayed1", "value": {"DemandOrDelayedWeekEnable1": 3}},
        ]
    }
    report = decode(data, "fixture-inverter", KINDS, NAMES)
    assert report.modes[3].state == report.modes[4].state == "unknown"
    slot = report.slots[0]
    assert (
        slot.start
        is slot.end
        is slot.weekdays
        is slot.months
        is slot.enabled
        is slot.configured
        is slot.power_pct
        is slot.soc_pct
        is None
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("TOUStart1", "25:00"),
        ("TOUEnd1", "24:01"),
        ("TOUWeek1", [True]),
        ("TOUWeek1", [0, 0]),
        ("TOUMonth1", [13]),
        ("ChargeDischargePW1", 1001),
        ("ChargeDischargePW1", True),
        ("ChargeCutOffSet1", 101),
        ("ChargeCutOffSet1", float("inf")),
    ],
)
def test_invalid_display_metadata_is_unknown_not_zero(field, value):
    data = values()
    data["items"][4]["value"][field] = value
    report = decode(data, "fixture-inverter", KINDS, NAMES)
    output = {
        "TOUStart1": "start",
        "TOUEnd1": "end",
        "TOUWeek1": "weekdays",
        "TOUMonth1": "months",
        "ChargeDischargePW1": "power_pct",
        "ChargeCutOffSet1": "soc_pct",
    }[field]
    assert getattr(report.slots[0], output) is None


def test_visible_modes_only_explicit_known_unique_entries():
    menu = {
        "functionMenus": {
            "children": [
                {"funcKey": "backupMode", "visible": 0},
                {"funcKey": "TOUMode", "visible": False},
                {"funcKey": "offGridMode", "visible": "0"},
                {"funcKey": "PRIVATE_CANARY", "visible": 0},
            ]
        }
    }
    assert visible_modes(menu) == ["backup"]
    menu["functionMenus"]["children"].append({"funcKey": "backupMode", "visible": 0})
    with pytest.raises(VendorError):
        visible_modes(menu)


@pytest.mark.asyncio
@pytest.mark.parametrize("gate", ["ok", "foreign_target", "v2", "missing_scheme", "cancel", "route_changed"])
async def test_exact_bounded_read_contract_and_no_target_or_version_fallback(gate):
    calls = []

    def handler(req):
        calls.append(req)
        if req.url.path == RELATED:
            return envelope({"sn": "foreign" if gate == "foreign_target" else "fixture-inverter"})
        if req.url.path == SCHEME:
            assert req.method == "GET" and dict(req.url.params) == {"sn": "fixture-inverter"}
            return envelope(
                {} if gate == "missing_scheme" else {"workMode": "2.0" if gate == "v2" else "3.0"}
            )
        if req.url.path == MENU:
            assert json.loads(req.content) == {"sn": "fixture-inverter", "module": "WORK_MODE", "menuCode": 0}
            return envelope(
                {
                    "functionMenus": {
                        "children": [
                            {"funcKey": "backupMode", "visible": 0},
                            {"funcKey": "TOUMode", "visible": 0},
                        ]
                    }
                }
            )
        if req.url.path == MODE_READ:
            body = json.loads(req.content)
            assert body == {
                "sn": "fixture-inverter",
                "functionName": ["Backup", "TOUModeEnable", *[f"TOU{i}" for i in range(1, 13)]],
            }
            return envelope({"items": values()["items"][:2] + values()["items"][4:]})
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = await ready_adapter(client)
        if gate in ("cancel", "route_changed"):
            original = adapter.read

            async def changed(path, **kwargs):
                if path == MENU:
                    if gate == "cancel":
                        raise asyncio.CancelledError
                    result = await original(path, **kwargs)
                    adapter.device_routes["fixture-inverter"] = ("other", "INVERTER")
                    return result
                return await original(path, **kwargs)

            adapter.read = changed
            with pytest.raises((asyncio.CancelledError, VendorError)):
                await adapter.mode_settings("fixture-inverter")
        else:
            result = await adapter.mode_settings("fixture-inverter")
            assert result.reason == (
                {
                    "foreign_target": "remote_target_unverified",
                    "v2": "scheme_unverified",
                    "missing_scheme": "scheme_unverified",
                }.get(gate)
            )
            if gate == "ok":
                assert result.modes[0].grid_charge_power_pct == 0
        assert (
            adapter.settings_read_permit is None and getattr(adapter, "mode_settings_functions", None) is None
        )
        if gate in ("foreign_target", "v2", "missing_scheme", "cancel", "route_changed"):
            assert not any(r.url.path == MODE_READ for r in calls)
        before = len(calls)
        for path, body, params in [
            (MODE_READ, {"sn": "fixture-inverter", "functionName": ["Backup"]}, None),
            (SCHEME, None, {"sn": "fixture-inverter"}),
            ("/web/sems/sems-remote/api/v1/remote/set", {"sn": "fixture-inverter"}, None),
        ]:
            with pytest.raises(VendorError):
                await adapter.read(path, body=body, params=params)
        assert len(calls) == before


def prepare(local, monkeypatch, mutate=None):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    adapter.mode_settings_types = frozenset({ctl.device("sim-device").type})

    async def read(serial):
        report = ModeSettingsReport(
            serial=serial, modes=[ModeConfiguration(kind="backup", state="disabled", grid_charge_power_pct=0)]
        )
        return mutate(ctl, adapter, binding, report) if mutate else report

    adapter.mode_settings = read
    return c, ctl, adapter, binding


def test_common_api_csrf_viewer_scope_flag_and_no_history(local, monkeypatch):
    c, ctl, _, _ = prepare(local, monkeypatch)
    path = "/api/devices/sim-device/mode-settings"
    assert c.post(path, json={}).status_code == 403
    h = login(local, "viewer")
    assert c.get("/api/control/device-state/sim-device").json()["mode_settings_available"] is True
    result = c.post(path, json={}, headers=h)
    assert result.status_code == 200
    data = result.json()
    assert (
        data["device_id"] == "sim-device"
        and "serial" not in data
        and data["modes"][0]["grid_charge_power_pct"] == 0
    )
    assert data["control_eligible"] is False and data["source_timestamp"] is None
    assert not ctl.store.commands() and not ctl.store.list("mode_settings")
    login(local, "other")
    assert c.post(path, json={}, headers=h).status_code in (403, 404)


@pytest.mark.parametrize(
    "change", ["foreign", "binding_aba", "credentials_aba", "future", "invalid", "source_time"]
)
def test_common_output_and_context_fences(local, monkeypatch, change):
    def mutate(ctl, adapter, binding, report):
        if change == "foreign":
            return report.model_copy(update={"serial": "foreign"})
        if change == "future":
            return report.model_copy(update={"received_at": utcnow() + timedelta(hours=1)})
        if change == "invalid":
            return report.model_copy(update={"control_eligible": True})
        if change == "source_time":
            return report.model_copy(update={"source_timestamp": utcnow()})
        kind, key = (
            ("binding", binding)
            if change == "binding_aba"
            else ("integration", ctl.device("sim-device").integration_id)
        )
        original = ctl.store.get(kind, key)
        ctl.store.put(kind, key, {**original, "changed": True})
        ctl.store.put(kind, key, original)
        return report

    c, ctl, _, _ = prepare(local, monkeypatch, mutate)
    h = login(local, "viewer")
    assert c.post("/api/devices/sim-device/mode-settings", json={}, headers=h).status_code == 409
    assert not ctl.store.commands()


def test_shared_models_reject_duplicate_scope_or_cross_mode_parameters():
    with pytest.raises(ValueError):
        ModeConfiguration(kind="tou", grid_charge_enabled=True)
    with pytest.raises(ValueError):
        ConfiguredSlot(kind="tou", number=1, import_limit_kw=12)
    with pytest.raises(ValueError):
        ModeSettingsReport(serial="x", modes=[ModeConfiguration(kind="backup")] * 2)
    with pytest.raises(ValueError):
        ModeSettingsReport(serial="x", slots=[ConfiguredSlot(kind="tou", number=1)])
