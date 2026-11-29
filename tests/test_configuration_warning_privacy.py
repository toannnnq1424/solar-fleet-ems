"""Synthetic invalid vendor DTOs must fail closed without logging their values."""

import warnings

import pytest
from test_device_charts import setup_reader
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.configuration_inspection import ConfigurationInspection
from solar_fleet.mode_settings import ModeSettingsReport


@pytest.mark.parametrize("route", ["configuration-read", "configuration-inspection", "mode-settings"])
def test_invalid_native_timestamp_never_escapes_in_serializer_warning(local, monkeypatch, caplog, route):
    client, controller, adapter, _ = setup_reader(local, monkeypatch)
    canary = "SYNTHETIC_PRIVATE_NATIVE_VALUE_NOT_FOR_LOGGING"

    async def read(serial):
        cls = ModeSettingsReport if route == "mode-settings" else ConfigurationInspection
        return cls(serial=serial).model_copy(update={"source_timestamp": canary})

    method = {"configuration-read": "request_configuration_read", "configuration-inspection": "inspect_configuration",
              "mode-settings": "mode_settings"}[route]
    setattr(adapter, method, read)
    adapter.mode_settings_types = frozenset({controller.device("sim-device").type})
    headers = login(local, "viewer")
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        response = client.post("/api/devices/sim-device/" + route, json={}, headers=headers)
    assert response.status_code == 409
    assert canary not in response.text and canary not in caplog.text
    assert all(canary not in str(item.message) for item in captured)
    assert not controller.store.commands()
