"""Local GoodWe library contracts; fake drivers only, no hardware or network."""

import asyncio
import math
import socket
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from solar_fleet.adapters.goodwe_local import GOODWE_SENSOR_TO_METRIC, GoodWeLocalAdapter
from solar_fleet.adapters.interfaces import LocalReadAdapterProtocol


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    # pytest.fail bypasses the adapter's Exception handlers. Allow event-loop
    # self-pipe setup while blocking network connections and UDP sends.
    def forbidden(*args, **kwargs):
        pytest.fail("GoodWe adapter attempted direct socket access")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket.socket, "sendto", forbidden)


@pytest.fixture
def library(monkeypatch):
    def install(family="ET", data=None):
        driver = type(family, (), {})()
        driver.model_name = None
        driver.serial_number = None
        driver._protocol = SimpleNamespace(close=AsyncMock())

        async def read_info():
            driver.model_name = f"fixture-{family}"
            driver.serial_number = "fixture-hardware-serial"
            # Deliberately no return: this is goodwe's real driver contract.

        driver.read_device_info = AsyncMock(side_effect=read_info)
        driver.read_runtime_data = AsyncMock(return_value={"ppv": 125.0} if data is None else data)
        module = ModuleType("goodwe")
        module.connect = AsyncMock(return_value=driver)
        monkeypatch.setitem(sys.modules, "goodwe", module)
        return module, driver

    return install


def assert_unavailable(snapshot):
    assert snapshot.online is False
    assert snapshot.freshness_state == "UNKNOWN"


@pytest.mark.parametrize("family,comm_addr", [("ET", 0xF7), ("ES", 0xF7), ("DT", 0x7F)])
async def test_library_parameters_metadata_and_binding_identity(library, family, comm_addr):
    module, driver = library(family)
    adapter: LocalReadAdapterProtocol = GoodWeLocalAdapter(
        "192.0.2.10", port=8899, timeout=0.75, retries=2,
        family=family, comm_addr=comm_addr, device_sn="fixture-binding-id",
    )
    assert isinstance(adapter, LocalReadAdapterProtocol)
    assert adapter.transport == "goodwe_udp"
    assert await adapter.discover() == [{
        "address": "192.0.2.10", "port": 8899, "family": family,
        "model_name": f"fixture-{family}", "serial_number": "fixture-hardware-serial",
    }]
    snapshot = await adapter.read_telemetry()
    assert snapshot.device_sn == "fixture-binding-id"
    assert snapshot.points == {"pv_power": (125.0, "W")}
    assert snapshot.online is True
    assert snapshot.freshness_state == "LOCAL_REALTIME"
    module.connect.assert_awaited_once_with(
        host="192.0.2.10", port=8899, family=family, comm_addr=comm_addr,
        timeout=0.75, retries=2,
    )
    driver.read_device_info.assert_awaited_once()
    await adapter.close()
    driver._protocol.close.assert_awaited_once()


async def test_auto_family_and_default_parameters(library):
    module, _ = library("DT")
    adapter = GoodWeLocalAdapter("192.0.2.11")
    assert (await adapter.read_telemetry()).device_sn == "192.0.2.11"
    module.connect.assert_awaited_once_with(
        host="192.0.2.11", port=8899, family=None, comm_addr=0, timeout=2.0, retries=3,
    )
    await adapter.close()


async def test_missing_dependency_never_opens_socket(monkeypatch):
    monkeypatch.setitem(sys.modules, "goodwe", None)
    attempted_socket = Mock(side_effect=AssertionError("No direct socket fallback allowed"))
    adapter = GoodWeLocalAdapter("192.0.2.12")
    with monkeypatch.context() as patch:
        patch.setattr(socket, "socket", attempted_socket)
        snapshot = await adapter.read_telemetry()
        assert_unavailable(snapshot)
        assert snapshot.points == snapshot.raw == {}
        assert await adapter.discover() == []
        await adapter.close()
    attempted_socket.assert_not_called()


@pytest.mark.parametrize("error", [TimeoutError(), OSError(), RuntimeError(), ImportError()])
async def test_connect_failure_never_falls_back(library, monkeypatch, error):
    module, driver = library()
    module.connect.side_effect = error
    attempted_socket = Mock(side_effect=AssertionError("No direct socket fallback allowed"))
    adapter = GoodWeLocalAdapter("192.0.2.13")
    with monkeypatch.context() as patch:
        patch.setattr(socket, "socket", attempted_socket)
        assert_unavailable(await adapter.read_telemetry())
        assert await adapter.discover() == []
    driver.read_runtime_data.assert_not_awaited()
    attempted_socket.assert_not_called()


async def test_failed_read_discards_cache_and_recovers(library):
    module, driver = library()
    driver.read_runtime_data.side_effect = [{"ppv": 10}, TimeoutError(), {"ppv": 0}]
    adapter = GoodWeLocalAdapter("192.0.2.14")
    assert (await adapter.read_telemetry()).get("pv_power") == 10
    failed = await adapter.read_telemetry()
    assert_unavailable(failed)
    assert failed.points == failed.raw == {}
    driver._protocol.close.assert_awaited_once()
    recovered = await adapter.read_telemetry()
    assert recovered.online is True
    assert recovered.get("pv_power") == 0
    assert module.connect.await_count == 2
    await adapter.close()


async def test_discovery_failure_returns_no_stale_metadata(library):
    module, driver = library()
    adapter = GoodWeLocalAdapter("192.0.2.15")
    assert await adapter.discover()
    driver.read_device_info.side_effect = TimeoutError()
    assert await adapter.discover() == []
    driver._protocol.close.assert_awaited_once()
    driver.read_device_info.side_effect = None
    assert await adapter.discover()
    assert module.connect.await_count == 2
    await adapter.close()


@pytest.mark.parametrize("raw", [
    {}, {"work_mode": 1}, {"work_mode": "1", "work_mode_label": "Normal"},
    {"work_mode_label": 1}, {"work_mode_label": "Infinity"},
    {"online": True, "raw_udp": "aa55"}, {"unknown_sensor": 20},
    {"ppv": "NaN"}, {"ppv": "unavailable"}, {"ppv": True},
    {"ppv": float("inf")}, {"battery_soc": float("-inf")},
])
async def test_empty_status_only_or_invalid_data_is_not_realtime(library, raw):
    library(data=raw)
    adapter = GoodWeLocalAdapter("192.0.2.16")
    snapshot = await adapter.read_telemetry()
    assert_unavailable(snapshot)
    assert snapshot.raw == raw
    assert "work_mode" not in snapshot.points
    assert all(isinstance(value, str) for value, _ in snapshot.points.values())
    await adapter.close()


@pytest.mark.parametrize("raw", [None, [], "invalid", 1])
async def test_malformed_response_is_unavailable_and_closes_driver(library, raw):
    _, driver = library()
    driver.read_runtime_data.return_value = raw
    adapter = GoodWeLocalAdapter("192.0.2.17")
    snapshot = await adapter.read_telemetry()
    assert_unavailable(snapshot)
    assert snapshot.points == snapshot.raw == {}
    driver._protocol.close.assert_awaited_once()


async def test_finite_measurements_preserve_metric_map_and_units(library):
    raw = {key: "12.5" for key in GOODWE_SENSOR_TO_METRIC}
    raw.update(work_mode=1, work_mode_label="Normal")
    library(data=raw)
    adapter = GoodWeLocalAdapter("192.0.2.18")
    snapshot = await adapter.read_telemetry()
    expected = {
        metric: (12.5, unit) for key, (metric, unit) in GOODWE_SENSOR_TO_METRIC.items()
        if key not in {"work_mode", "work_mode_label"}
    }
    expected["inverter_status"] = ("Normal", "")
    assert snapshot.points == expected
    assert snapshot.raw == raw
    assert snapshot.online is True
    await adapter.close()


@pytest.mark.parametrize("invalid", [
    float("nan"), float("inf"), float("-inf"), "nan", "inf", "-Infinity", "1e999",
    True, False, None, "", "unavailable", [], {}, 10**400,
])
async def test_invalid_values_do_not_enter_measurements(library, invalid):
    library(data={"ppv": 0, "battery_soc": invalid, "power_factor": 0.98, "work_mode": 2})
    adapter = GoodWeLocalAdapter("192.0.2.19")
    snapshot = await adapter.read_telemetry()
    assert snapshot.points == {"pv_power": (0.0, "W"), "power_factor": (0.98, "")}
    assert all(math.isfinite(value) for value, _ in snapshot.points.values())
    assert snapshot.online is True
    await adapter.close()


async def test_signed_measurements_and_valid_alias_survive_invalid_alias(library):
    library(data={"grid_power": -150, "grid_voltage": 230, "vac_r": "nan"})
    adapter = GoodWeLocalAdapter("192.0.2.24")
    snapshot = await adapter.read_telemetry()
    assert snapshot.points == {"grid_power": (-150.0, "W"), "grid_voltage_r": (230.0, "V")}
    await adapter.close()


@pytest.mark.parametrize("family,voltage,frequency", [
    ("ET", "vgrid", "fgrid"), ("ES", "vgrid", "fgrid"), ("DT", "vgrid1", "fgrid1"),
])
async def test_actual_library_sensor_ids_are_not_dropped(library, family, voltage, frequency):
    library(family, data={"ppv": 1800, "e_day": 4.5, "e_total": 345.6,
                          voltage: 230, frequency: 50})
    adapter = GoodWeLocalAdapter("192.0.2.27", family=family)
    snapshot = await adapter.read_telemetry()
    assert snapshot.points == {
        "pv_power": (1800., "W"), "energy_today": (4.5, "kWh"),
        "energy_total": (345.6, "kWh"), "grid_voltage_r": (230., "V"),
        "grid_frequency": (50., "Hz"),
    }
    await adapter.close()


async def test_concurrent_discovery_and_reads_share_one_serialized_driver(library):
    module, driver = library()
    started, release = asyncio.Event(), asyncio.Event()
    active = 0
    peak = 0

    async def connect(**kwargs):
        started.set()
        await release.wait()
        return driver

    async def operation():
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await asyncio.sleep(0)
        active -= 1
        return {"ppv": 10}

    module.connect.side_effect = connect
    driver.read_runtime_data.side_effect = operation
    driver.read_device_info.side_effect = operation
    adapter = GoodWeLocalAdapter("192.0.2.20")
    first = asyncio.create_task(adapter.read_telemetry())
    await asyncio.wait_for(started.wait(), 1)
    tasks = [asyncio.create_task(adapter.discover()) for _ in range(3)]
    tasks += [asyncio.create_task(adapter.read_telemetry()) for _ in range(3)]
    await asyncio.sleep(0)
    assert module.connect.await_count == 1
    release.set()
    await asyncio.wait_for(asyncio.gather(first, *tasks), 1)
    assert peak == 1
    module.connect.assert_awaited_once()
    assert driver.read_runtime_data.await_count == 4
    assert driver.read_device_info.await_count == 3
    await adapter.close()


async def test_separate_adapters_do_not_share_driver_or_lock(library):
    module, first_driver = library("ET")
    _, second_driver = library("DT")
    # The second installation is the active module; route by connection host.
    module = sys.modules["goodwe"]
    started, release = asyncio.Event(), asyncio.Event()

    async def connect(**kwargs):
        if kwargs["host"] == "192.0.2.25":
            started.set()
            await release.wait()
            return first_driver
        return second_driver

    module.connect.side_effect = connect
    first = GoodWeLocalAdapter("192.0.2.25")
    second = GoodWeLocalAdapter("192.0.2.26")
    pending = asyncio.create_task(first.read_telemetry())
    await asyncio.wait_for(started.wait(), 1)
    try:
        assert (await asyncio.wait_for(second.read_telemetry(), 1)).online is True
        first_driver.read_runtime_data.assert_not_awaited()
        second_driver.read_runtime_data.assert_awaited_once()
    finally:
        release.set()
        await asyncio.wait_for(pending, 1)
        await first.close()
        await second.close()


async def test_close_waits_for_read_and_is_idempotent(library):
    module, driver = library()
    started, release = asyncio.Event(), asyncio.Event()

    async def read():
        started.set()
        await release.wait()
        return {"ppv": 1}

    driver.read_runtime_data.side_effect = read
    adapter = GoodWeLocalAdapter("192.0.2.21")
    reading = asyncio.create_task(adapter.read_telemetry())
    await asyncio.wait_for(started.wait(), 1)
    closing = asyncio.create_task(adapter.close())
    await asyncio.sleep(0)
    driver._protocol.close.assert_not_awaited()
    release.set()
    await asyncio.wait_for(asyncio.gather(reading, closing), 1)
    await adapter.close()
    driver._protocol.close.assert_awaited_once()
    assert (await adapter.read_telemetry()).online is True
    assert module.connect.await_count == 2
    await adapter.close()


@pytest.mark.parametrize("close_kind", ["missing_protocol", "missing_close", "raises", "sync"])
async def test_close_handles_protocol_api_variants(library, close_kind):
    module, driver = library()
    if close_kind == "missing_protocol":
        del driver._protocol
    elif close_kind == "missing_close":
        driver._protocol = object()
    elif close_kind == "raises":
        driver._protocol.close.side_effect = OSError()
    else:
        driver._protocol.close = Mock()
    adapter = GoodWeLocalAdapter("192.0.2.22")
    await adapter.read_telemetry()
    await adapter.close()
    await adapter.close()
    assert (await adapter.read_telemetry()).online is True
    assert module.connect.await_count == 2
    await adapter.close()


@pytest.mark.parametrize("operation", ["read_telemetry", "discover"])
async def test_cancellation_propagates_and_releases_driver(library, operation):
    module, driver = library()
    method = driver.read_runtime_data if operation == "read_telemetry" else driver.read_device_info
    method.side_effect = asyncio.CancelledError()
    adapter = GoodWeLocalAdapter("192.0.2.23")
    with pytest.raises(asyncio.CancelledError):
        await getattr(adapter, operation)()
    driver._protocol.close.assert_awaited_once()
    method.side_effect = None
    assert (await adapter.read_telemetry()).online is True
    assert module.connect.await_count == 2
    await adapter.close()
