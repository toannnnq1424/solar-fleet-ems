"""Bound transport overrides for the optional goodwe==0.4.10 decoder library.

The upstream connect/discover functions run with a private globals dictionary
containing our driver subclasses. No installed module, class or function is
patched. Discovery and decoding remain upstream; all exchanges, including the
initial discovery command and ES's prebuilt AA55 commands, use this boundary.

Derived from Marcel Blijleven's MIT goodwe transport interfaces. The copyright
and full license are packaged in data/licenses/goodwe-MIT.txt. Source pins and
the bounded change list are in docs/evidence/goodwe-protocol-repair-2026-10-27.md.
UDP read replies have no register/transaction identifier: validation here does
not supply configuration acquisition proof. Connections are per attempt, even
if a caller requests keep_alive, to isolate stale stream callbacks.
"""

from __future__ import annotations

import asyncio
from types import FunctionType

from goodwe import protocol as upstream
from goodwe.exceptions import MaxRetriesException, PartialResponseException, RequestFailedException
from goodwe.modbus import FAILURE_CODES, _modbus_checksum


def _validate_pdu(request: bytes, response: bytes) -> bool:
    if not response:
        return False
    function = request[0]
    if response[0] == function | 0x80:
        if len(response) != 2:
            return False
        raise upstream.RequestRejectedException(FAILURE_CODES.get(response[1], "UNKNOWN"))
    if response[0] != function:
        return False
    if function == 3:
        count = int.from_bytes(request[3:5], "big") * 2
        return len(response) == count + 2 and response[1] == count
    if function in (6, 16):
        return response == request[:5]
    return False


def validate_tcp_response(request: bytes, response: bytes) -> bool:
    """Validate exactly one MBAP ADU against the bytes sent after TID injection."""
    if len(request) < 12 or len(response) < 9 or len(response) > 260:
        return False
    length = int.from_bytes(response[4:6], "big")
    if not 3 <= length <= 254 or len(response) != length + 6:
        return False
    if response[:4] != request[:4] or response[2:4] != b"\0\0" or response[6] != request[6]:
        return False
    return _validate_pdu(request[7:], response[7:])


def validate_udp_response(command, request: bytes, response: bytes) -> bool:
    """Validate one complete datagram, without inventing missing correlation."""
    if isinstance(command, upstream.ModbusRtuProtocolCommand):
        if len(response) < 7 or response[:2] != b"\xaa\x55" or response[2] != request[0]:
            return False
        if _modbus_checksum(response[2:-2]) != int.from_bytes(response[-2:], "little"):
            return False
        return _validate_pdu(request[1:], response[3:-2])
    if isinstance(command, upstream.Aa55ProtocolCommand):
        if len(response) < 9 or response[:4] != request[:2] + request[2:4][::-1]:
            return False
        if len(response) != response[6] + 9:
            return False
        # Retain the command-specific response type contract from the driver.
        try:
            return command.validator(response)
        except PartialResponseException:
            return False
    return False


class ReviewedCommand:
    """Keep upstream encoding/decoding, replace cancellation-swallowing execute."""

    def __init__(self, command):
        self.original = command.original if isinstance(command, ReviewedCommand) else command

    def __getattr__(self, name):
        return getattr(self.original, name)

    async def execute(self, protocol):
        future = await protocol.send_request(self.original)
        return upstream.ProtocolResponse(future.result(), self.original)


class _Receiver(asyncio.Protocol, asyncio.DatagramProtocol):
    """A connection's callbacks cannot affect a subsequent connection/attempt."""

    def __init__(self, owner, generation):
        self.owner, self.generation = owner, generation

    def _current(self):
        return self.owner._generation is self.generation

    def connection_made(self, transport):
        if self._current():
            self.owner._transport = transport
        else:
            transport.close()

    def data_received(self, data):
        if self._current():
            self.owner.data_received(data)

    def datagram_received(self, data, addr):
        if self._current():
            self.owner.datagram_received(data, addr)

    def connection_lost(self, exc):
        if self._current():
            self.owner._fail(RequestFailedException("GoodWe connection lost"))

    def eof_received(self):
        self.connection_lost(None)

    def error_received(self, exc):
        if self._current():
            self.owner._fail(exc)


class _ReviewedProtocol:
    tcp = False

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._generation = None
        self.request_payload: bytes | None = None
        self._buffer = bytearray()

    async def _connect(self):
        receiver = _Receiver(self, self._generation)
        loop = asyncio.get_running_loop()
        if self.tcp:
            self._transport, self.protocol = await loop.create_connection(
                lambda: receiver, host=self._host, port=self._port,
            )
        else:
            self._transport, self.protocol = await loop.create_datagram_endpoint(
                lambda: receiver, remote_addr=(self._host, self._port),
            )

    def _cancel_timer(self):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _fail(self, exc):
        self._cancel_timer()
        if self.response_future is not None and not self.response_future.done():
            self.response_future.set_exception(exc)

    def _close_transport(self):
        self._generation = None
        self._cancel_timer()
        transport, self._transport = self._transport, None
        if transport is not None:
            transport.close()
        self._fail(RequestFailedException("GoodWe exchange closed"))
        self._buffer.clear()

    async def close(self):
        self._close_transport()

    def read_command(self, offset, count):
        return ReviewedCommand(super().read_command(offset, count))

    async def send_request(self, command):
        original = command.original if isinstance(command, ReviewedCommand) else command
        if isinstance(original, (upstream.ModbusTcpReadCommand, upstream.ModbusRtuReadCommand)):
            if not 1 <= original.value <= 125:
                raise RequestFailedException("Invalid GoodWe register read count")
        elif isinstance(original, upstream.Aa55ProtocolCommand):
            if original.request[4:7] not in (b"\x01\x02\x00", b"\x01\x06\x00", b"\x01\x09\x00"):
                raise RequestFailedException("GoodWe local transport is read-only")
        else:
            raise RequestFailedException("GoodWe local transport is read-only")
        # async-with owns only our acquisition: a cancelled waiter must never
        # release another task's lock or close its connection.
        async with self._ensure_lock():
            for attempt in range(self.retries + 1):
                self.command = command.original if isinstance(command, ReviewedCommand) else command
                self.request_payload = None
                self._buffer.clear()
                self._generation = object()
                self.response_future = asyncio.get_running_loop().create_future()
                try:
                    async with asyncio.timeout(self.timeout):
                        await self._connect()
                    # request_bytes mutates a TCP command's TID. Capture once;
                    # neither validators nor evidence may invoke it again.
                    self.request_payload = bytes(self.command.request_bytes())
                    if self.tcp and not isinstance(self.command, upstream.ModbusTcpProtocolCommand):
                        raise RequestFailedException("Unsupported GoodWe TCP command framing")
                    if not self.tcp and not isinstance(
                        self.command, (upstream.ModbusRtuProtocolCommand, upstream.Aa55ProtocolCommand),
                    ):
                        raise RequestFailedException("Unsupported GoodWe UDP command framing")
                    self._timer = asyncio.get_running_loop().call_later(
                        self.timeout, self._fail, TimeoutError("GoodWe response timeout"),
                    )
                    if self.tcp:
                        self._transport.write(self.request_payload)
                    else:
                        self._transport.sendto(self.request_payload)
                    await self.response_future
                    return self.response_future
                except asyncio.CancelledError:
                    # Both layers propagate cancellation. Never use it as a
                    # timeout/retry signal, including during connect.
                    raise
                except (OSError, TimeoutError) as exc:
                    if attempt == self.retries:
                        raise MaxRetriesException() from exc
                finally:
                    self._close_transport()
                    # Connection establishment can fail before anyone awaits
                    # the response future; consume its cleanup exception.
                    if self.response_future.done() and not self.response_future.cancelled():
                        self.response_future.exception()

    def _accept(self, data):
        if self.response_future is None or self.response_future.done() or self.request_payload is None:
            return
        try:
            valid = (validate_tcp_response(self.request_payload, data) if self.tcp else
                     validate_udp_response(self.command, self.request_payload, data))
        except upstream.RequestRejectedException as exc:
            self._fail(exc)
            return
        if valid:
            self._cancel_timer()
            self.response_future.set_result(bytes(data))
        else:
            self._fail(RequestFailedException("Invalid or unrelated GoodWe response"))

    def data_received(self, data):
        if not self.tcp or self.response_future is None or self.response_future.done():
            return
        # Bound before extending, so a coalesced/oversized chunk cannot allocate
        # an unbounded buffer. No blanket GoodWe MBAP length exception is used.
        if len(self._buffer) + len(data) > 260:
            self._fail(RequestFailedException("Oversized GoodWe TCP response"))
            return
        self._buffer.extend(data)
        if len(self._buffer) < 6:
            return
        length = int.from_bytes(self._buffer[4:6], "big")
        if not 3 <= length <= 254 or self._buffer[2:4] != b"\0\0":
            self._fail(RequestFailedException("Invalid GoodWe MBAP header"))
        elif len(self._buffer) >= length + 6:
            # The validator rejects a second coalesced ADU and trailing bytes.
            self._accept(bytes(self._buffer))

    def datagram_received(self, data, addr):
        if not self.tcp:
            # Connected UDP filters peers. Independent datagrams are never
            # spliced into a synthetic frame or given a fabricated wire ID.
            self._accept(data)


class ReviewedTcpProtocol(_ReviewedProtocol, upstream.TcpInverterProtocol):
    tcp = True


class ReviewedUdpProtocol(_ReviewedProtocol, upstream.UdpInverterProtocol):
    pass


class _ReviewedDriver:
    @staticmethod
    def _create_protocol(host, port, comm_addr, timeout, retries):
        cls = ReviewedUdpProtocol if port == 8899 else ReviewedTcpProtocol
        return cls(host, port, comm_addr, timeout, retries)

    async def _read_from_socket(self, command):
        # ES and some other driver operations construct AA55 commands directly.
        # Bind at the driver seam as well as the protocol's command factory.
        try:
            response = await ReviewedCommand(command).execute(self._protocol)
            self._consecutive_failures_count = 0
            return response
        except MaxRetriesException:
            self._consecutive_failures_count += 1
            raise RequestFailedException(
                "No valid GoodWe response after configured retries", self._consecutive_failures_count,
            ) from None
        except RequestFailedException as exc:
            self._consecutive_failures_count += 1
            raise RequestFailedException(exc.message, self._consecutive_failures_count) from None


def bind_connect(library):
    """Bind the pinned Python connector without modifying its module globals.

    Callable connector objects already supplied by a caller keep their own
    dependency-injection behavior. Real goodwe uses Python functions; clone only
    connect/discover, sharing a private namespace with reviewed driver classes.
    """
    connect = library.connect
    if not isinstance(connect, FunctionType):
        return connect
    namespace = dict(connect.__globals__)
    for name in ("ET", "ES", "DT"):
        namespace[name] = type(name, (_ReviewedDriver, namespace[name]), {"__module__": __name__})
    namespace["DISCOVERY_COMMAND"] = ReviewedCommand(namespace["DISCOVERY_COMMAND"])
    # 0.4.10 discovery passes (host, port, timeout, retries), omitting comm_addr.
    namespace["UdpInverterProtocol"] = lambda host, port, timeout, retries: ReviewedUdpProtocol(
        host, port, 0, timeout, retries,
    )
    for name in ("connect", "discover"):
        function = namespace[name]
        namespace[name] = FunctionType(
            function.__code__, namespace, function.__name__, function.__defaults__, function.__closure__,
        )
    return namespace["connect"]
