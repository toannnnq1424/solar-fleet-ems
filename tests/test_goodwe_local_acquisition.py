"""Upstream characterization and acquisition limits; no production proof enabled.

The optional, already pinned goodwe library is exercised with in-memory frames
and transports. These tests explicitly assert defects in unchanged 0.4.10.
Passing production repair tests live separately in test_goodwe_protocol_repair.
"""

import asyncio
import hashlib
import socket
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, Mock

import pytest

from solar_fleet.configuration_acquisition import record_configuration_acquisition
from solar_fleet.control import fresh
from solar_fleet.domain import Configuration, SafetyError


@pytest.fixture(autouse=True)
def forbid_network(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("GoodWe acquisition prerequisites must use memory-only transports")

    for name in ("connect", "connect_ex", "sendto", "sendall"):
        monkeypatch.setattr(socket.socket, name, forbidden)
    monkeypatch.setattr(socket, "getaddrinfo", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)


@pytest.fixture
def pinned_goodwe():
    library = pytest.importorskip("goodwe", reason="optional goodwe==0.4.10 is not installed")
    root = Path(library.__file__).parent
    # Identify the inspected implementation, including the before_project copy,
    # without treating that archive's 0.0.0-dev VERSION as a release identifier.
    pins = {
        "protocol.py": "4ddbe39da84eb87fbdad75949d674a4f8f5557bc6aebb146c3812f07d4872bd4",
        "modbus.py": "a96928c5f767087be4743d7976ddde9b3a533efda5890fe37d30eaad4ac131c5",
        "et.py": "02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc",
        "es.py": "e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96",
    }
    for name, expected in pins.items():
        if hashlib.sha256((root / name).read_bytes()).hexdigest() != expected:
            pytest.fail(f"Review GoodWe acquisition prerequisites against changed source: {name}")
    return library


def tcp_reply(request, value=2):
    return request[:4] + b"\x00\x05" + request[6:7] + b"\x03\x02" + value.to_bytes(2, "big")


def udp_reply(unit=0xF7, prefix=b"\xaa\x55", value=2):
    from goodwe.modbus import _modbus_checksum

    body = bytes([unit, 3, 2]) + value.to_bytes(2, "big")
    return prefix + body + _modbus_checksum(body).to_bytes(2, "little")


@pytest.mark.parametrize("mutation", [
    "transaction", "unit", "protocol", "mbap_length", "trailing_byte", "coalesced_frame",
])
def test_upstream_accepts_unrelated_or_malformed_tcp_reply(pinned_goodwe, mutation):
    from goodwe.protocol import ModbusTcpReadCommand

    command = ModbusTcpReadCommand(0xF7, 47000, 1)
    request = command.request_bytes()  # Capture the actual ID after injection, once.
    response = tcp_reply(request)
    if mutation == "transaction":
        response = bytes([response[0], response[1] ^ 1]) + response[2:]
    elif mutation == "unit":
        response = response[:6] + b"\xf6" + response[7:]
    elif mutation == "protocol":
        response = response[:2] + b"\x00\x01" + response[4:]
    elif mutation == "mbap_length":
        response = response[:4] + b"\x00\x01" + response[6:]
    elif mutation == "trailing_byte":
        response += b"\x00"
    else:
        response += response
    assert command.validator(response) is True  # Upstream defect, not repair acceptance.


@pytest.mark.parametrize("mutation", ["unit", "header", "delayed_other_register"])
def test_upstream_accepts_wrong_udp_header_unit_and_ambiguous_read(pinned_goodwe, mutation):
    from goodwe.protocol import ModbusRtuReadCommand

    command = ModbusRtuReadCommand(0xF7, 47000, 1)
    if mutation == "unit":
        response = udp_reply(unit=0xF6)
    elif mutation == "header":
        response = udp_reply(prefix=b"\x00\x00")
    else:
        # A late response to 47510 has the same wire shape as one to 47000.
        # A connected socket and valid CRC cannot supply the absent read address.
        prior = ModbusRtuReadCommand(0xF7, 47510, 1)
        assert prior.request_bytes() != command.request_bytes()
        response = udp_reply(value=2)
    assert command.validator(response) is True  # Third case is a wire limitation.


async def test_et_selected_reads_reuse_decoder_but_do_not_supply_acquisition(pinned_goodwe, monkeypatch, device):
    from goodwe.et import ET
    from goodwe.protocol import ProtocolResponse

    driver = ET("192.0.2.42", 502)
    calls = []
    values = iter([0, 2])

    async def response(command):
        calls.append((command.first_address, command.value))
        request = command.request_bytes()
        frame = tcp_reply(request, next(values))
        assert command.validator(frame)
        return ProtocolResponse(frame, command)

    monkeypatch.setattr(driver, "_read_from_socket", response)
    assert await driver.read_setting("work_mode") == 0
    value = await driver.read_setting("work_mode")
    assert value == 2 and calls == [(47000, 1), (47000, 1)]
    config = Configuration(values={"work_mode": value})
    assert config.device_timestamp is None and not config.freshness_verified
    with pytest.raises(SafetyError, match="device_readback_freshness_unverified"):
        fresh(config, device=device)
    with pytest.raises(SafetyError, match="configuration_acquisition_unverified"):
        record_configuration_acquisition(config, ())


async def test_wrong_tcp_transaction_can_reach_et_scalar_decoder(pinned_goodwe, monkeypatch, device):
    from goodwe.et import ET
    from goodwe.protocol import ProtocolResponse

    driver = ET("192.0.2.42", 502)

    async def unrelated_response(command):
        frame = tcp_reply(command.request_bytes(), 2)
        frame = bytes([frame[0], frame[1] ^ 1]) + frame[2:]
        assert command.validator(frame)  # Characterize the pinned defect, not approval.
        return ProtocolResponse(frame, command)

    monkeypatch.setattr(driver, "_read_from_socket", unrelated_response)
    config = Configuration(values={"work_mode": await driver.read_setting("work_mode")})
    assert config.values == {"work_mode": 2}
    with pytest.raises(SafetyError, match="device_readback_freshness_unverified"):
        fresh(config, device=device)


async def test_es_time_is_host_time_without_device_exchange(pinned_goodwe, monkeypatch):
    from goodwe.es import ES

    driver = ES("192.0.2.42", 8899)
    read = AsyncMock(side_effect=AssertionError("ES time must not be claimed as a device acquisition"))
    monkeypatch.setattr(driver, "_read_from_socket", read)
    before = datetime.now()
    value = await driver.read_setting("time")
    assert before <= value <= datetime.now() and value.tzinfo is None
    read.assert_not_awaited()


@pytest.mark.parametrize("transport", ["tcp", "udp"])
async def test_upstream_retries_and_swallows_external_cancellation(pinned_goodwe, monkeypatch, transport):
    from goodwe.protocol import (
        ModbusRtuReadCommand,
        ModbusTcpReadCommand,
        TcpInverterProtocol,
        UdpInverterProtocol,
    )

    tcp = transport == "tcp"
    protocol = (TcpInverterProtocol if tcp else UdpInverterProtocol)(
        "192.0.2.42", 502 if tcp else 8899, 0xF7, 2, 1,
    )
    command = (ModbusTcpReadCommand if tcp else ModbusRtuReadCommand)(0xF7, 47000, 1)
    protocol._ensure_lock()
    sent, started = [], asyncio.Event()
    wire = Mock()

    def memory_send(payload):
        sent.append(bytes(payload))
        if len(sent) == 1:
            started.set()
        else:
            # Finish the hidden retry deterministically, with no socket/timer wait.
            frame = tcp_reply(payload) if tcp else udp_reply()
            if tcp:
                asyncio.get_running_loop().call_soon(protocol.data_received, frame)
            else:
                asyncio.get_running_loop().call_soon(protocol.datagram_received, frame, ("192.0.2.42", 8899))

    wire.write = wire.sendto = memory_send

    async def memory_connect():
        protocol._transport = wire

    monkeypatch.setattr(protocol, "_connect", memory_connect)
    task = asyncio.create_task(command.execute(protocol))
    cancelled = False
    try:
        await asyncio.wait_for(started.wait(), 1)
        protocol._timer.cancel()
        task.cancel()
        try:
            await asyncio.wait_for(task, 1)
        except asyncio.CancelledError:
            cancelled = True
    finally:
        if protocol._timer:
            protocol._timer.cancel()
        await protocol.close()
    assert not cancelled and len(sent) == 2  # Characterization only; never production acceptance.
