"""Modbus TCP poller for inverters with known register profiles.

Supports: Growatt SPH/MIN/MIX, Sungrow SHx, Huawei SUN2000, Eybond/SMG.
Uses the register profiles in modbus_profiles/ to select the correct
register map for each vendor + model_series combination.

Transport: raw Modbus TCP (port 502 default, 8000 for Eybond).
One TCP connection per poll; no persistent connection (avoids firewall timeouts).
"""

from __future__ import annotations

import asyncio
import logging
import struct
from typing import Any

from .interfaces import TelemetrySnapshot
from .modbus_profiles import decode_registers, get_exact_profile, get_function_code, get_register_map

logger = logging.getLogger(__name__)


class ModbusTcpPoller:
    """Polls an inverter via raw Modbus TCP and normalises the result.

    Supports both FC03 (Read Holding Registers) and FC04 (Read Input Registers).

    Args:
        device_id: Fleet EMS device identifier
        address: IPv4 address of the inverter or Modbus gateway
        port: Modbus TCP port (default 502; Eybond uses 8000)
        unit_id: Modbus slave/unit ID (default 1)
        vendor: Vendor name for profile selection ("growatt", "sungrow", "huawei")
        model_series: Model series for profile selection ("SPH", "SHx", "SUN2000")
        timeout: Per-request socket timeout in seconds
        request_delay: Pause between consecutive register block reads
        function_code: Explicit Modbus function code (0x03 or 0x04; auto-detected if None)
    """

    transport = "modbus_tcp"

    def __init__(
        self,
        device_id: str,
        address: str,
        port: int = 502,
        unit_id: int = 1,
        vendor: str = "growatt",
        model_series: str = "SPH",
        timeout: float = 5.0,
        request_delay: float = 0.1,
        function_code: int | None = None,
        exact_profile: bool = True,
    ):
        self.device_id = device_id
        self.address = address
        self.port = port
        self.unit_id = unit_id
        self.vendor = vendor
        self.model_series = model_series
        self.timeout = timeout
        self.request_delay = request_delay
        self.exact_profile = exact_profile
        self.function_code = (
            function_code if function_code is not None else get_function_code(vendor, model_series)
        )

    def _build_read_request(self, address: int, count: int, function_code: int | None = None) -> bytes:
        """Build Modbus TCP frame using configured function code (FC03 or FC04)."""
        pdu = struct.pack(">BBHH", self.unit_id, function_code or self.function_code, address, count)
        header = struct.pack(">HHH", 1, 0, len(pdu))
        return header + pdu

    def _parse_response(self, response, expected_count, function_code=None):
        """Match the complete MBAP header and the requested unit, function and length."""
        if len(response) < 9:
            return None
        transaction, protocol, payload_size, unit, function, byte_count = struct.unpack(">HHHBBB", response[:9])
        if (transaction != 1 or protocol != 0 or unit != self.unit_id
                or function != (function_code or self.function_code)
                or payload_size != len(response) - 6 or byte_count != 2 * expected_count
                or len(response) != byte_count + 9):
            return None
        return list(struct.unpack(f">{expected_count}H", response[9:]))

    async def _read_register_block(self, address: int, count: int, function_code: int):
        request = self._build_read_request(address, count, function_code)
        data = await read_tcp_frame(self.address, self.port, request, self.timeout, 6,
                                    lambda head: int.from_bytes(head[4:6], "big"), 254)
        return self._parse_response(data, count, function_code) if data else None

    async def read_telemetry(self) -> TelemetrySnapshot:
        """Read all configured register blocks and return normalised snapshot."""
        if self.exact_profile:
            register_map, decoder = get_exact_profile(self.vendor, self.model_series)
        else:
            register_map = get_register_map(self.vendor, self.model_series, exact=False)
            decoder = None
        raw: dict[str, int] = {}

        for function_code, block_start, block_count in _plan_read_blocks(register_map, self.function_code):
            await asyncio.sleep(self.request_delay)
            values = await self._read_register_block(block_start, block_count, function_code)
            if values:
                for i, val in enumerate(values):
                    raw[str(block_start + i)] = val

        if self.exact_profile and decoder is not None:
            points = decoder(raw, self.model_series)
        else:
            points = decode_registers(raw, self.vendor, self.model_series, exact=self.exact_profile)
        online = bool(raw)
        return TelemetrySnapshot(
            device_sn=self.device_id,
            points=points,
            freshness_state="LOCAL_REALTIME",
            raw={"register_count": len(raw)},
            online=online,
        )

    async def close(self) -> None:
        """No persistent connection; nothing to close."""
        pass


async def read_tcp_frame(address, port, request, timeout, header_size, payload_length, max_payload):
    """Read exactly one bounded protocol frame and close the socket on cancellation."""
    try:
        async with asyncio.timeout(timeout):
            reader, writer = await asyncio.open_connection(address, port)
            try:
                writer.write(request)
                await writer.drain()
                header = await reader.readexactly(header_size)
                count = payload_length(header)
                if not 0 < count <= max_payload:
                    return None
                return header + await reader.readexactly(count)
            finally:
                writer.close()
                await writer.wait_closed()
    except (OSError, TimeoutError, asyncio.IncompleteReadError):
        return None


def _plan_read_blocks(register_map: list[Any], default_code: int) -> list[tuple[int, int, int]]:
    """Plan one function per block and read only the map's declared words."""
    functions = {"input": 4, "holding": 3, None: default_code}
    addresses: dict[int, int] = {}
    for field in register_map:
        function = functions.get(getattr(field, "register_type", None))
        data_type = field.data_type
        if function not in (3, 4) or data_type not in {
            "u16", "i16", "uint16", "int16", "u32", "i32", "uint32", "int32",
        }:
            raise ValueError("invalid_modbus_register_map")
        width = 2 if data_type.endswith("32") else 1
        for address in range(field.address, field.address + width):
            if not 0 <= address <= 65535 or addresses.setdefault(address, function) != function:
                raise ValueError("ambiguous_modbus_register_map")

    blocks: list[tuple[int, int, int]] = []
    for address, code in sorted(addresses.items()):
        if blocks:
            prev_code, start, count = blocks[-1]
            if code == prev_code and address == start + count and count < 125:
                blocks[-1] = code, start, count + 1
                continue
        blocks.append((code, address, 1))
    return blocks
