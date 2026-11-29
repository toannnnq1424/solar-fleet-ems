"""Production-bound repair acceptance with synthetic frames and network denied.

Upstream defect characterization is separate in test_goodwe_local_acquisition.
No xfails, acquisition producer, customer payloads or hardware acceptance here.
"""

import asyncio
from unittest.mock import AsyncMock, Mock

import pytest
from test_goodwe_local_acquisition import (
    forbid_network as forbid_network,
)
from test_goodwe_local_acquisition import (
    pinned_goodwe as pinned_goodwe,
)
from test_goodwe_local_acquisition import (
    tcp_reply,
    udp_reply,
)

pytest.importorskip("goodwe", reason="optional pinned goodwe decoder dependency absent")
from goodwe import protocol as upstream
from goodwe.exceptions import MaxRetriesException, RequestFailedException, RequestRejectedException
from goodwe.modbus import _modbus_checksum

from solar_fleet.goodwe_local_client import create_goodwe_local_adapter
from solar_fleet.goodwe_transport import (
    ReviewedCommand,
    ReviewedTcpProtocol,
    ReviewedUdpProtocol,
    _Receiver,
    bind_connect,
    validate_tcp_response,
    validate_udp_response,
)

pytestmark = pytest.mark.usefixtures("pinned_goodwe")


def memory_transport(monkeypatch, protocol, responder):
    sent, wires, receivers = [], [], []

    async def connect():
        wire = Mock()
        receiver = _Receiver(protocol, protocol._generation)
        protocol.protocol = receiver
        protocol._transport = wire
        wires.append(wire)
        receivers.append(receiver)

        def send(payload):
            sent.append(bytes(payload))
            responder(receiver, bytes(payload), len(sent))

        wire.write = wire.sendto = Mock(side_effect=send)

    monkeypatch.setattr(protocol, "_connect", connect)
    return sent, wires, receivers


def protocol_for(transport, retries=0):
    cls = ReviewedTcpProtocol if transport == "tcp" else ReviewedUdpProtocol
    return cls("192.0.2.42", 502 if transport == "tcp" else 8899, 0xF7, 1, retries)


def deliver(receiver, request, transport, value=2):
    if transport == "tcp":
        receiver.data_received(tcp_reply(request, value))
    else:
        receiver.datagram_received(udp_reply(value=value), ("192.0.2.42", 8899))


@pytest.mark.parametrize("mutation", [
    "transaction", "unit", "protocol", "mbap_short", "mbap_long", "mbap_zero", "trailing",
    "coalesced", "function", "count", "short_payload", "oversized", "wrong_exception",
])
async def test_actual_tcp_exchange_rejects_mismatched_and_malformed_frames(monkeypatch, mutation):
    protocol = protocol_for("tcp")

    def reply(receiver, request, attempt):
        frame = tcp_reply(request)
        if mutation == "transaction":
            frame = bytes([frame[0], frame[1] ^ 1]) + frame[2:]
        elif mutation == "unit":
            frame = frame[:6] + b"\xf6" + frame[7:]
        elif mutation == "protocol":
            frame = frame[:2] + b"\x00\x01" + frame[4:]
        elif mutation.startswith("mbap"):
            size = {"mbap_short": 4, "mbap_long": 6, "mbap_zero": 0}[mutation]
            frame = frame[:4] + size.to_bytes(2, "big") + frame[6:]
        elif mutation == "trailing":
            frame += b"\0"
        elif mutation == "coalesced":
            frame += frame
        elif mutation == "function":
            frame = frame[:7] + b"\x04" + frame[8:]
        elif mutation == "count":
            frame = frame[:8] + b"\x04" + frame[9:]
        elif mutation == "short_payload":
            frame = frame[:4] + b"\0\x04" + frame[6:-1]
        elif mutation == "wrong_exception":
            frame = frame[:4] + b"\0\x03" + frame[6:7] + b"\x84\x02"
        else:
            frame += b"\0" * 260
        receiver.data_received(frame)
        # An overstated MBAP length waits for completion until the real timeout.
        if mutation == "mbap_long":
            assert not protocol.response_future.done()
            protocol._fail(TimeoutError())

    sent, wires, _ = memory_transport(monkeypatch, protocol, reply)
    with pytest.raises((RequestFailedException, MaxRetriesException)):
        await protocol.read_command(47000, 1).execute(protocol)
    assert len(sent) == 1
    wires[0].close.assert_called_once()
    assert protocol._timer is None and protocol._transport is None


@pytest.mark.parametrize("split", range(1, 11))
async def test_tcp_accumulates_every_header_and_payload_split_once(monkeypatch, split):
    protocol = protocol_for("tcp")

    def reply(receiver, request, attempt):
        frame = tcp_reply(request, 0)
        receiver.data_received(frame[:split])
        assert not protocol.response_future.done()
        receiver.data_received(frame[split:])

    sent, _, _ = memory_transport(monkeypatch, protocol, reply)
    command = protocol.read_command(47000, 1)
    encoder = Mock(wraps=command.original.request_bytes)
    monkeypatch.setattr(command.original, "request_bytes", encoder)
    response = await command.execute(protocol)
    assert response.response_data() == b"\0\0"  # Legitimate zero survives decoding.
    encoder.assert_called_once_with()
    assert protocol.request_payload == sent[0]
    assert validate_tcp_response(sent[0], response.raw_data)


async def test_tcp_arbitrary_many_fragments_keep_original_deadline(monkeypatch):
    protocol = protocol_for("tcp")

    def reply(receiver, request, attempt):
        timer = protocol._timer
        for byte in tcp_reply(request):
            receiver.data_received(bytes([byte]))
            if not protocol.response_future.done():
                assert protocol._timer is timer
        assert timer.cancelled()

    memory_transport(monkeypatch, protocol, reply)
    assert (await protocol.read_command(47000, 1).execute(protocol)).response_data() == b"\0\x02"


@pytest.mark.parametrize("transport", ["tcp", "udp"])
async def test_only_correlated_modbus_exception_reaches_driver(monkeypatch, transport):
    protocol = protocol_for(transport)

    def reply(receiver, request, attempt):
        if transport == "tcp":
            frame = request[:4] + b"\0\x03" + request[6:7] + b"\x83\x02"
            receiver.data_received(frame)
        else:
            body = b"\xf7\x83\x02"
            receiver.datagram_received(b"\xaa\x55" + body + _modbus_checksum(body).to_bytes(2, "little"), ())

    memory_transport(monkeypatch, protocol, reply)
    with pytest.raises(RequestRejectedException, match="ILLEGAL DATA ADDRESS"):
        await protocol.read_command(47000, 1).execute(protocol)
    assert protocol._timer is None and protocol._transport is None


@pytest.mark.parametrize("mutation", ["unit", "header", "function", "crc", "trailing", "truncated", "count"])
async def test_udp_rejects_bad_complete_datagram_without_fragment_splicing(monkeypatch, mutation):
    protocol = protocol_for("udp")

    def reply(receiver, request, attempt):
        frame = udp_reply(unit=0xF6) if mutation == "unit" else udp_reply()
        if mutation == "header":
            frame = b"\0\0" + frame[2:]
        elif mutation in ("function", "count"):
            body = bytearray(frame[2:-2])
            body[1 if mutation == "function" else 2] = 4
            frame = b"\xaa\x55" + body + _modbus_checksum(body).to_bytes(2, "little")
        elif mutation == "crc":
            frame = frame[:-1] + bytes([frame[-1] ^ 1])
        elif mutation == "trailing":
            frame += b"\0"
        elif mutation == "truncated":
            frame = frame[:-1]
        receiver.datagram_received(frame, ())

    sent, _, _ = memory_transport(monkeypatch, protocol, reply)
    with pytest.raises(RequestFailedException):
        await protocol.read_command(47000, 1).execute(protocol)
    assert len(sent) == 1 and protocol._timer is None


async def test_udp_delayed_same_width_register_reply_remains_ambiguous(monkeypatch):
    protocol = protocol_for("udp")
    command = protocol.read_command(47000, 1)
    prior = upstream.ModbusRtuReadCommand(0xF7, 47510, 1)
    assert prior.request_bytes() != command.request_bytes()
    frame = udp_reply(value=2)
    assert validate_udp_response(command.original, command.request_bytes(), frame)
    assert validate_udp_response(prior, prior.request_bytes(), frame)
    memory_transport(monkeypatch, protocol, lambda receiver, request, attempt:
                     receiver.datagram_received(frame, ()))
    assert (await command.execute(protocol)).response_data() == b"\0\x02"
    # This is telemetry only. An absent wire ID cannot be repaired in software.
    adapter = create_goodwe_local_adapter("192.0.2.42", transport="goodwe_udp")
    assert not hasattr(adapter, "configuration_acquisition_policy")
    assert not hasattr(adapter, "configuration") and not hasattr(adapter, "send")


@pytest.mark.parametrize("transport", ["tcp", "udp"])
@pytest.mark.parametrize("layer", ["protocol", "command"])
@pytest.mark.parametrize("stage", ["connect", "response"])
@pytest.mark.parametrize("retries", [0, 3])
async def test_cancellation_at_both_layers_never_retries_and_cleans_up(
    monkeypatch, transport, layer, stage, retries,
):
    protocol = protocol_for(transport, retries)
    started = asyncio.Event()
    sent, wires, _ = memory_transport(monkeypatch, protocol, lambda *args: started.set())
    connect = protocol._connect
    timers = []

    async def pending_connect():
        await connect()
        if stage == "connect":
            started.set()
            await asyncio.Future()

    monkeypatch.setattr(protocol, "_connect", pending_connect)
    command = protocol.read_command(47000, 1)
    operation = protocol.send_request(command) if layer == "protocol" else command.execute(protocol)
    task = asyncio.create_task(operation)
    await asyncio.wait_for(started.wait(), 1)
    if protocol._timer:
        timers.append(protocol._timer)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert len(sent) == (0 if stage == "connect" else 1)
    assert len(wires) == 1
    wires[0].close.assert_called_once()
    assert all(timer.cancelled() for timer in timers)
    assert protocol._transport is None and protocol._timer is None
    assert not protocol._lock.locked()


@pytest.mark.parametrize("transport", ["tcp", "udp"])
async def test_cancelled_lock_waiter_cannot_close_or_unlock_active_exchange(monkeypatch, transport):
    protocol = protocol_for(transport)
    started = asyncio.Event()
    sent, wires, receivers = memory_transport(monkeypatch, protocol, lambda *args: started.set())
    active = asyncio.create_task(protocol.read_command(47000, 1).execute(protocol))
    await asyncio.wait_for(started.wait(), 1)
    waiter = asyncio.create_task(protocol.read_command(47510, 1).execute(protocol))
    await asyncio.sleep(0)
    waiter.cancel()
    with pytest.raises(asyncio.CancelledError):
        await waiter
    assert protocol._lock.locked() and len(sent) == 1
    wires[0].close.assert_not_called()
    deliver(receivers[0], sent[0], transport)
    await active


@pytest.mark.parametrize("transport", ["tcp", "udp"])
async def test_timeout_retries_are_explicit_new_attempts_and_stale_callbacks_are_isolated(monkeypatch, transport):
    protocol = protocol_for(transport, retries=1)
    protocol.keep_alive = True
    old = []

    def reply(receiver, request, attempt):
        if attempt == 1:
            old.append((receiver, request))
            protocol._fail(TimeoutError())
        else:
            stale, prior = old[0]
            stale.connection_lost(None)
            stale.error_received(OSError())
            deliver(stale, prior, transport, value=99)
            assert not protocol.response_future.done()
            deliver(receiver, request, transport, value=2)

    sent, wires, _ = memory_transport(monkeypatch, protocol, reply)
    result = await protocol.read_command(47000, 1).execute(protocol)
    assert result.response_data() == b"\0\x02" and len(sent) == 2
    if transport == "tcp":
        assert sent[0][:2] != sent[1][:2]
    assert all(wire.close.call_count == 1 for wire in wires)
    assert protocol._timer is None


def aa55_reply():
    body = b"\xaa\x55\x7f\xc0\x01\x82\x02\0\0"
    return body + sum(body).to_bytes(2, "big")


@pytest.mark.parametrize("bad_header", [False, True])
async def test_prebuilt_aa55_commands_use_repaired_execute_and_header_check(monkeypatch, bad_header):
    protocol = protocol_for("udp")
    command = upstream.Aa55ProtocolCommand("010200", "0182")
    frame = aa55_reply()
    if bad_header:
        body = b"\0\0\x7f\xc0" + frame[4:-2]
        frame = body + sum(body).to_bytes(2, "big")
        assert command.validator(frame)  # Header was not checked upstream.
    memory_transport(monkeypatch, protocol, lambda receiver, request, attempt:
                     receiver.datagram_received(frame, ()))
    if bad_header:
        with pytest.raises(RequestFailedException):
            await ReviewedCommand(command).execute(protocol)
    else:
        assert (await ReviewedCommand(command).execute(protocol)).response_data() == b"\0\0"


@pytest.mark.parametrize("family,transport,unit", [
    ("ET", "tcp", 0xF7), ("ET", "udp", 0xF7), ("ES", "udp", 0xF7), ("DT", "udp", 0x7F),
])
async def test_factory_binds_before_first_discovery_exchange_and_preserves_upstream(
    monkeypatch, pinned_goodwe, family, transport, unit,
):
    original_connect = pinned_goodwe.connect
    original_discover = pinned_goodwe.discover
    original_classes = (pinned_goodwe.ET, pinned_goodwe.ES, pinned_goodwe.DT)
    received = []

    async def read_info(driver):
        received.append(driver)
        expected = ReviewedTcpProtocol if transport == "tcp" else ReviewedUdpProtocol
        assert isinstance(driver._protocol, expected)
        assert driver._protocol._comm_addr == unit
        driver.serial_number, driver.model_name = "fixture-serial", "fixture-model"

    cls = getattr(pinned_goodwe, family)
    monkeypatch.setattr(cls, "read_device_info", read_info)
    adapter = create_goodwe_local_adapter(
        "192.0.2.42", transport="modbus_tcp" if transport == "tcp" else "goodwe_udp", family=family,
    )
    assert not received  # Construction is I/O free.
    assert (await adapter.discover())[0]["family"] == family
    assert pinned_goodwe.connect is original_connect and pinned_goodwe.discover is original_discover
    assert (pinned_goodwe.ET, pinned_goodwe.ES, pinned_goodwe.DT) == original_classes
    # A separate installed-library consumer retains its original transport.
    assert not isinstance(cls("192.0.2.42", 8899)._protocol, ReviewedUdpProtocol)
    await adapter.close()


async def test_factory_real_et_decoder_and_telemetry_normalization_use_repaired_exchange(monkeypatch, pinned_goodwe):
    monkeypatch.setattr(pinned_goodwe.ET, "read_device_info", AsyncMock())
    sent = []

    async def connect(protocol):
        wire = Mock()
        protocol._transport = wire

        def reply(request):
            sent.append(bytes(request))
            count = int.from_bytes(request[10:12], "big")
            data = bytearray(count * 2)
            if int.from_bytes(request[8:10], "big") == 35100:
                data[:6] = bytes([26, 10, 23, 12, 0, 0])
                data[10:14] = (1500).to_bytes(4, "big")
                data[42:44] = (2300).to_bytes(2, "big")
            protocol.data_received(request[:4] + (len(data) + 3).to_bytes(2, "big") +
                                   request[6:8] + bytes([len(data)]) + data)

        wire.write = reply

    monkeypatch.setattr(ReviewedTcpProtocol, "_connect", connect)
    adapter = create_goodwe_local_adapter("192.0.2.42", transport="modbus_tcp", family="ET")
    result = await adapter.read_telemetry()
    assert result.online and result.freshness_state == "LOCAL_REALTIME"
    assert result.points["pv_power"] == (1500.0, "W")
    assert result.points["grid_voltage_r"] == (230.0, "V")
    assert sent and all(request[7] == 3 for request in sent)
    await adapter.close()


async def test_auto_discovery_uses_repaired_probe_and_correct_timeout_arguments(monkeypatch, pinned_goodwe):
    probes = []

    async def connect(protocol):
        assert isinstance(protocol, ReviewedUdpProtocol)
        assert protocol.timeout == 0.75 and protocol.retries == 2
        probes.append(protocol)
        wire = Mock()
        protocol._transport = wire

        def reply(request):
            payload = bytearray(47)
            payload[5:15] = b"fixture-ET"
            payload[31:47] = b"fixture-ETU-0001"
            body = b"\xaa\x55\x7f\xc0\x01\x82" + bytes([len(payload)]) + payload
            protocol.datagram_received(body + sum(body).to_bytes(2, "big"), ())

        wire.sendto = reply

    monkeypatch.setattr(ReviewedUdpProtocol, "_connect", connect)
    monkeypatch.setattr(pinned_goodwe.ET, "read_device_info", AsyncMock())
    driver = await bind_connect(pinned_goodwe)("192.0.2.42", 8899, timeout=0.75, retries=2)
    assert isinstance(driver._protocol, ReviewedUdpProtocol) and len(probes) == 1
    assert probes[0]._timer is None and probes[0]._transport is None
    await driver._protocol.close()


@pytest.mark.parametrize("transport", ["tcp", "udp"])
@pytest.mark.parametrize("kind", ["single", "multiple", "aa55_write", "bad_count"])
async def test_telemetry_transport_rejects_writes_and_invalid_reads_before_connect(monkeypatch, transport, kind):
    protocol = protocol_for(transport, retries=3)
    connect = AsyncMock(side_effect=AssertionError("No connection for an unsupported operation"))
    monkeypatch.setattr(protocol, "_connect", connect)
    if kind == "single":
        command = protocol.write_command(47000, 2)
    elif kind == "multiple":
        command = protocol.write_multi_command(47000, b"\0\x02")
    elif kind == "aa55_write":
        command = upstream.Aa55ProtocolCommand("03360102", "03B6")
    else:
        command = protocol.read_command(47000, 0)
    with pytest.raises(RequestFailedException):
        await ReviewedCommand(command).execute(protocol)
    connect.assert_not_awaited()
    assert protocol.request_payload is None and protocol._transport is None


@pytest.mark.parametrize("transport", ["tcp", "udp"])
async def test_connect_error_has_bounded_attempts_and_no_orphan_future(monkeypatch, transport):
    protocol = protocol_for(transport, retries=2)
    connect = AsyncMock(side_effect=ConnectionRefusedError())
    monkeypatch.setattr(protocol, "_connect", connect)
    with pytest.raises(MaxRetriesException):
        await protocol.read_command(47000, 1).execute(protocol)
    assert connect.await_count == 3
    assert protocol.response_future.done() and protocol._timer is None and protocol._transport is None
    assert not protocol._lock.locked()


async def test_bound_driver_preserves_failure_counter_and_recovers(monkeypatch, pinned_goodwe):
    monkeypatch.setattr(pinned_goodwe.ET, 'read_device_info', AsyncMock())
    driver = await bind_connect(pinned_goodwe)('192.0.2.42', 502, family='ET')
    send = AsyncMock(side_effect=RequestFailedException('Synthetic invalid frame'))
    monkeypatch.setattr(driver._protocol, 'send_request', send)
    for count in (1, 2):
        with pytest.raises(RequestFailedException) as caught:
            await driver._read_from_socket(driver._protocol.read_command(47000, 1))
        assert caught.value.consecutive_failures_count == count
    future = asyncio.get_running_loop().create_future()
    command = driver._protocol.read_command(47000, 1)
    future.set_result(tcp_reply(command.request_bytes()))
    send.side_effect = None
    send.return_value = future
    await driver._read_from_socket(command)
    assert driver._consecutive_failures_count == 0
    await driver._protocol.close()
