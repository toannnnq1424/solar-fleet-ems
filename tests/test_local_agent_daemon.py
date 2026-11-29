"""Tests for LocalAgentDaemon and local device management API."""

from __future__ import annotations

import asyncio
import socket
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from solar_fleet.adapters.interfaces import TelemetrySnapshot
from solar_fleet.adapters.local_daemon import (
    LocalAgentDaemon,
    LocalDeviceConfig,
    LocalDevicePoller,
    PollResult,
)
from solar_fleet.agent import _persist_local_snapshot, install_agent
from solar_fleet.controller import Controller
from solar_fleet.storage import Store


@pytest.fixture
def local_reader_factories(monkeypatch):
    """Observe the real routing path with every reader and socket isolated."""
    from solar_fleet.adapters import goodwe_local, local_daemon

    def forbidden(*args, **kwargs):
        pytest.fail("Local routing tests must not connect or send datagrams")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket.socket, "sendto", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)

    def reader(**kwargs):
        return SimpleNamespace(
            **kwargs,
            read_telemetry=AsyncMock(return_value=TelemetrySnapshot(
                device_sn="fixture-binding", points={"pv_power": (123.0, "W")},
                timestamp=datetime.now(UTC), freshness_state="MEASURED", online=True,
            )),
            close=AsyncMock(),
        )

    factories = {}
    for transport, owner, name in [
        ("goodwe_udp", goodwe_local, "GoodWeLocalAdapter"),
        ("modbus_tcp", local_daemon, "ModbusTcpPoller"),
        ("solarman_v5", local_daemon, "SolarmanV5Poller"),
        ("eybond_local", local_daemon, "EybondLocalAdapter"),
        ("sunsynk_local", local_daemon, "SunsynkLocalAdapter"),
    ]:
        factories[transport] = Mock(side_effect=reader)
        monkeypatch.setattr(owner, name, factories[transport])
    return factories


@pytest.mark.parametrize("transport,expected_port", [
    ("goodwe_udp", 8899), ("modbus_tcp", 502), ("solarman_v5", 8899),
    ("eybond_local", 8000), ("sunsynk_local", 502), ("sunsynk_modbus", 502),
])
def test_live_poller_resolves_omitted_port_per_transport(local_reader_factories, transport, expected_port):
    config = LocalDeviceConfig(
        device_id="fixture-reader", transport=transport, address="192.0.2.42",
        vendor="fixture", logger_serial=12345,
    )
    assert config.port is None
    assert config.resolved_port == expected_port
    assert all(not factory.called for factory in local_reader_factories.values())
    reader = LocalDevicePoller(config, on_snapshot=lambda result: None)._build_adapter()
    selected = "sunsynk_local" if transport == "sunsynk_modbus" else transport
    local_reader_factories[selected].assert_called_once()
    assert reader.port == expected_port
    assert config.port is None
    for key, factory in local_reader_factories.items():
        if key != selected:
            factory.assert_not_called()


@pytest.mark.parametrize("transport,port", [
    ("goodwe_udp", 8899), ("modbus_tcp", 8899), ("solarman_v5", 1502),
    ("eybond_local", 1503), ("sunsynk_local", 1504),
])
def test_live_poller_preserves_explicit_ports_and_tcp_route(local_reader_factories, transport, port):
    config = LocalDeviceConfig(
        device_id="fixture-reader", transport=transport, address="192.0.2.42",
        port=port, vendor="goodwe", logger_serial=12345,
    )
    reader = LocalDevicePoller(config, on_snapshot=lambda result: None)._build_adapter()
    assert reader.port == config.port == port
    local_reader_factories[transport].assert_called_once()
    for key, factory in local_reader_factories.items():
        if key != transport:
            factory.assert_not_called()


@pytest.mark.parametrize("port,error", [
    (502, "GOODWE_LOCAL_TRANSPORT_PORT_MISMATCH"),
    (8900, "GOODWE_LOCAL_TRANSPORT_PORT_MISMATCH"),
    (0, "LOCAL_DEVICE_PORT_INVALID"), (65536, "LOCAL_DEVICE_PORT_INVALID"),
    (True, "LOCAL_DEVICE_PORT_INVALID"), (8899.0, "LOCAL_DEVICE_PORT_INVALID"),
    ("8899", "LOCAL_DEVICE_PORT_INVALID"),
])
def test_local_config_rejects_invalid_udp_port_before_factory(local_reader_factories, port, error):
    with pytest.raises(ValueError, match=f"^{error}$"):
        LocalDeviceConfig(
            device_id="fixture-reader", transport="goodwe_udp", address="192.0.2.42",
            port=port, vendor="goodwe",
        )
    assert all(not factory.called for factory in local_reader_factories.values())


@pytest.mark.parametrize("failure", [TimeoutError, asyncio.CancelledError])
async def test_udp_poll_failure_does_not_construct_tcp_reader(local_reader_factories, failure):
    poller = LocalDevicePoller(
        LocalDeviceConfig(
            device_id="fixture-reader", transport="goodwe_udp", address="192.0.2.42", vendor="goodwe",
        ), on_snapshot=Mock(),
    )
    reader = poller._build_adapter()
    poller._adapter = reader
    reader.read_telemetry.side_effect = failure()
    try:
        if failure is asyncio.CancelledError:
            with pytest.raises(asyncio.CancelledError):
                await poller.poll_once()
        else:
            assert await poller.poll_once() is None
            assert poller.last_error_code == "timeout"
    finally:
        await poller.stop()
    reader.close.assert_awaited_once()
    local_reader_factories["goodwe_udp"].assert_called_once()
    assert reader.port == 8899
    for key, factory in local_reader_factories.items():
        if key != "goodwe_udp":
            factory.assert_not_called()
    poller.on_snapshot.assert_not_called()


def test_startup_preserves_omission_and_rejects_legacy_conflicting_udp_port(store, local_reader_factories):
    from fastapi import FastAPI

    for device_id, extra in [
        ("fixture-omitted", {}), ("fixture-null", {"port": None}),
        ("fixture-explicit", {"port": 8899}), ("fixture-conflict", {"port": 502}),
    ]:
        store.put("local_device", device_id, {
            "device_id": device_id, "site_id": "sim-site", "transport": "goodwe_udp",
            "address": "192.0.2.42", "vendor": "goodwe", **extra,
        })
    app = FastAPI()
    install_agent(app, SimpleNamespace(store=store))
    daemon = app.state.local_daemon
    assert {config.device_id: config.port for config in daemon._configs} == {
        'fixture-omitted': None, 'fixture-null': None, 'fixture-explicit': 8899,
    }
    assert [failure.device_id for failure in daemon._failure_log] == ["fixture-conflict"]
    assert "GOODWE_LOCAL_TRANSPORT_PORT_MISMATCH" in daemon._failure_log[0].error
    assert store.get("local_device", "fixture-conflict")["port"] == 502
    assert all(not factory.called for factory in local_reader_factories.values())
    results = daemon.poll_all_sync()
    assert len(results) == 3 and all(result is not None for result in results)
    assert local_reader_factories["goodwe_udp"].call_count == 3
    assert all(call.kwargs["port"] == 8899 for call in local_reader_factories["goodwe_udp"].call_args_list)
    for key, factory in local_reader_factories.items():
        if key != "goodwe_udp":
            factory.assert_not_called()


@pytest.fixture
def test_storage(tmp_path):
    db_path = tmp_path / "test.db"
    return Store(db_path)


@pytest.fixture
def test_controller(test_storage):
    return Controller(test_storage)


class TestLocalSnapshotPersistence:
    def test_persist_local_snapshot_creates_agent_latest(self, test_storage):
        from cryptography.fernet import Fernet

        from solar_fleet.agent import local_collector_id
        from solar_fleet.domain import Device, DeviceIdentity
        from solar_fleet.security import Vault

        device = Device(id="inv-local-01", site_id="site-one", integration_id="LOCAL", vendor_id="local",
                        type="inverter", identity=DeviceIdentity(vendor="deye"))
        test_storage.put("device", device.id, device.model_dump(mode="json"))
        test_storage.put("local_device", device.id, {"site_id": device.site_id, "revision": "first"})
        snapshot = TelemetrySnapshot(
            device_sn="SN-TEST-01",
            points={
                "pv_power": (4200.0, "W"),
                "battery_soc": (88.0, "%"),
                "grid_power": (-1200.0, "W"),
            },
            timestamp=datetime.now(UTC),
            freshness_state="MEASURED",
            online=True,
        )
        res = PollResult(
            device_id="inv-local-01",
            snapshot=snapshot,
            polled_at=datetime.now(UTC),
            revision="first",
        )

        _persist_local_snapshot(test_storage, res)

        latest = test_storage.get("agent_latest", f"{local_collector_id(device.site_id)}:{device.id}")
        assert latest is not None
        assert latest["device_id"] == "inv-local-01"
        assert latest["site_id"] == device.site_id
        assert all(sample["quality"] == "UNVERIFIED" for sample in latest["samples"])

        metrics = {s["metric"]: s["value"] for s in latest["samples"]}
        assert metrics["pv_power"] == 4200.0
        assert metrics["battery_soc"] == 88.0
        assert metrics["grid_power"] == -1200.0

        other = device.model_copy(update={"id": "inv-local-02", "site_id": "site-two"})
        test_storage.put("device", other.id, other.model_dump(mode="json"))
        test_storage.put("local_device", other.id, {"site_id": other.site_id, "revision": "second"})
        snapshot.timestamp = None
        _persist_local_snapshot(test_storage, PollResult(other.id, snapshot, datetime.now(UTC), "second"))
        controller = Controller(test_storage, Vault(test_storage, Fernet.generate_key().decode()))
        assert controller.latest(device)["samples"][0]["binding_id"] == local_collector_id(device.site_id)
        measurements = controller.latest(other)["samples"]
        assert measurements[0]["binding_id"] == local_collector_id(other.site_id)
        assert all(sample["source_timestamp"] is None and sample["stale"] for sample in measurements)

        test_storage.put("local_device", device.id, {"site_id": device.site_id, "revision": "third"})
        _persist_local_snapshot(test_storage, res)
        assert controller.latest(device)["samples"] == []
        assert controller.latest(other)["samples"]


class TestLocalAgentDaemonQuarantine:
    @pytest.mark.asyncio
    async def test_daemon_quarantines_after_consecutive_failures(self):
        daemon = LocalAgentDaemon()
        config = LocalDeviceConfig(
            device_id="failing-dev",
            transport="modbus_tcp",
            address="192.0.2.1",
            port=502,
            vendor="growatt",
            model_series="SPH",
            poll_interval_s=1.0,
            timeout_s=0.1,
        )
        daemon.add_device(config)
        poller = daemon._pollers.get("failing-dev")
        if not poller:
            poller = daemon._pollers.setdefault("failing-dev", daemon._build_poller(config) if hasattr(daemon, "_build_poller") else None)

        # Trigger consecutive failures manually on poller
        from solar_fleet.adapters.local_daemon import LocalDevicePoller
        poller = LocalDevicePoller(config, on_snapshot=daemon._on_snapshot, on_failure=daemon._on_failure)
        for i in range(5):
            poller._handle_failure(f"connection_error_{i}")

        assert poller._consecutive_failures == 5
        assert poller._quarantined_until > 0

        # Next poll_once should return None immediately due to quarantine
        res = await poller.poll_once()
        assert res is None


ORIGIN = "http://127.0.0.1:8765"
PASSWORD = "SIMULATOR-workspace-password-only"


def _auth_headers(client, username="admin"):
    res = client.post(
        "/api/login",
        json={"username": username, "password": PASSWORD},
        headers={"Origin": ORIGIN},
    )
    assert res.status_code == 200
    csrf = res.json()["csrf"]
    return {"Origin": ORIGIN, "X-CSRF-Token": csrf, "Content-Type": "application/json"}


class TestLocalDeviceAPI:
    def test_reconfigure_local_endpoint_preserves_cloud_identity(self, local, local_reader_factories):
        from solar_fleet.domain import Device

        client, controller = local
        headers = _auth_headers(client)
        device = controller.store.get("device", "sim-device")
        payload = {
            "device_id": device["id"], "site_id": device["site_id"], "vendor": device["identity"]["vendor"],
            "transport": "modbus_tcp", "address": "192.0.2.42",
        }
        path = "/api/agent/devices"
        assert client.post(path, json=payload, headers=headers).status_code == 200
        daemon = client.app.state.local_daemon
        previous = daemon.poll_all_sync()[0]
        selector = Device.model_validate(device)
        assert controller.latest(selector)["samples"]

        assert client.post(path, json=payload | {"address": "192.0.2.43"}, headers=headers).status_code == 200
        assert controller.store.get("device", device["id"]) == device
        _persist_local_snapshot(controller.store, previous)
        assert controller.latest(selector)["samples"] == []
        latest = daemon.poll_all_sync()[0]
        assert previous.revision != latest.revision
        assert [call.kwargs["address"] for call in local_reader_factories["modbus_tcp"].call_args_list] == [
            "192.0.2.42", "192.0.2.43",
        ]
        assert controller.latest(selector)["samples"][0]["quality"] == "UNVERIFIED"
        assert client.post(path, json=payload | {"site_id": "other-site"}, headers=headers).status_code == 409
        current = controller.store.get("local_device", device["id"])
        rejected = client.post(path, json=payload | {"transport": "solarman_v5"}, headers=headers)
        assert rejected.status_code == 422
        assert rejected.json()["detail"] == "local_solarman_logger_serial_required"
        assert controller.store.get("local_device", device["id"]) == current
        assert daemon.poll_all_sync()[0].revision == current["revision"]
        assert controller.store.get("device", device["id"]) == device

    @pytest.mark.parametrize("port_field", [{}, {"port": None}, {"port": 8899}])
    def test_udp_api_registration_reaches_live_factory(self, local, local_reader_factories, port_field):
        client, ctl = local
        headers = _auth_headers(client)
        payload = {
            "device_id": "fixture-api-goodwe", "site_id": "sim-site", "transport": "goodwe_udp",
            "address": "192.0.2.42", "vendor": "goodwe", **port_field,
        }
        response = client.post("/api/agent/devices", json=payload, headers=headers)
        assert response.status_code == 200
        daemon = client.app.state.local_daemon
        config = next(config for config in daemon._configs if config.device_id == payload["device_id"])
        assert config.port == port_field.get("port")
        assert ctl.store.get("local_device", payload["device_id"])["port"] == port_field.get("port")
        listed = client.get('/api/agent/devices').json()
        assert next(row for row in listed if row['device_id'] == payload['device_id'])['effective_port'] == 8899
        assert next(row for row in daemon.status() if row["device_id"] == payload["device_id"])["port"] == 8899
        results = daemon.poll_all_sync()
        assert len(results) == 1 and results[0].snapshot.online
        local_reader_factories["goodwe_udp"].assert_called_once_with(
            address="192.0.2.42", port=8899, timeout=5.0, retries=3,
            family=None, comm_addr=0, device_sn=payload["device_id"],
        )
        for key, factory in local_reader_factories.items():
            if key != "goodwe_udp":
                factory.assert_not_called()
        assert not ctl.store.commands()

    @pytest.mark.parametrize("transport,expected_port", [
        ("modbus_tcp", 502), ("solarman_v5", 8899), ("eybond_local", 8000), ("sunsynk_local", 502),
    ])
    def test_api_omission_keeps_other_transport_defaults(
        self, local, local_reader_factories, transport, expected_port,
    ):
        client, ctl = local
        payload = {
            "device_id": "fixture-api-reader", "site_id": "sim-site", "transport": transport,
            "address": "192.0.2.42", "vendor": "fixture", "logger_serial": 12345,
        }
        response = client.post("/api/agent/devices", json=payload, headers=_auth_headers(client))
        assert response.status_code == 200
        config = client.app.state.local_daemon._configs[-1]
        assert config.port is None
        reader = LocalDevicePoller(config, on_snapshot=Mock())._build_adapter()
        assert reader.port == expected_port
        local_reader_factories[transport].assert_called_once()
        local_reader_factories["goodwe_udp"].assert_not_called()

    @pytest.mark.parametrize("port", [502, 8900, True, 8899.0, "8899", 0, 65536])
    def test_udp_api_rejects_conflicting_or_coerced_port_before_storage(self, local, local_reader_factories, port):
        client, ctl = local
        payload = {
            "device_id": "fixture-invalid-goodwe", "site_id": "sim-site", "transport": "goodwe_udp",
            "address": "192.0.2.42", "vendor": "goodwe", "port": port,
        }
        response = client.post("/api/agent/devices", json=payload, headers=_auth_headers(client))
        assert response.status_code == 422
        assert ctl.store.get("local_device", payload["device_id"]) is None
        assert ctl.store.get("device", payload["device_id"]) is None
        assert all(config.device_id != payload["device_id"] for config in client.app.state.local_daemon._configs)
        assert all(not factory.called for factory in local_reader_factories.values())

    def test_list_and_register_local_device(self, local):
        client, ctl = local
        headers = _auth_headers(client, "admin")

        # Get initial list (empty or restored)
        resp = client.get("/api/agent/devices", headers={"Origin": ORIGIN})
        assert resp.status_code == 200

        # Register a new local device
        payload = {
            "device_id": "inv-sunsynk-01",
            "site_id": "sim-site",
            "transport": "sunsynk_local",
            "address": "192.168.1.55",
            "port": 502,
            "vendor": "sunsynk",
            "model_series": "Hybrid 8.8k",
            "unit_id": 1,
            "poll_interval_s": 15.0,
        }
        create_resp = client.post("/api/agent/devices", json=payload, headers=headers)
        assert create_resp.status_code == 200
        assert create_resp.json()["status"] == "ok"

        # List again - should contain the registered device
        list_resp = client.get("/api/agent/devices", headers={"Origin": ORIGIN})
        assert list_resp.status_code == 200
        devices = list_resp.json()
        matching = [d for d in devices if d["device_id"] == "inv-sunsynk-01"]
        assert len(matching) == 1
        assert matching[0]["address"] == "192.168.1.55"
        assert matching[0]["vendor"] == "sunsynk"

        # Delete device
        del_resp = client.delete("/api/agent/devices/inv-sunsynk-01", headers=headers)
        assert del_resp.status_code == 200
        assert del_resp.json()["status"] == "ok"

    def test_agent_cli_daemon_execution(self, tmp_path, monkeypatch, local_reader_factories):
        import json

        from solar_fleet.agent import main

        cfg_file = tmp_path / "devices.json"
        cfg_file.write_text(
            json.dumps([
                {
                    "device_id": "test-cli-dev",
                    "transport": "goodwe_udp",
                    "address": "192.0.2.42",
                    "vendor": "goodwe",
                    "poll_interval_s": 0.1,
                }
            ])
        )
        spool_db = tmp_path / "spool" / "outbox.db"
        test_args = [
            "solar_fleet.agent",
            "--spool",
            str(spool_db),
            "daemon",
            "--config",
            str(cfg_file),
            "--cycles",
            "1",
        ]
        monkeypatch.setattr("sys.argv", test_args)
        main()
        assert spool_db.exists()
        local_reader_factories["goodwe_udp"].assert_called_once_with(
            address="192.0.2.42", port=8899, timeout=5.0, retries=3,
            family=None, comm_addr=0, device_sn="test-cli-dev",
        )

