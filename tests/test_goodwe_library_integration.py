"""Installed upstream driver decodes synthetic protocol frames, with all sockets blocked."""

import socket

import pytest

from solar_fleet.adapters.goodwe_local import GoodWeLocalAdapter


async def test_installed_et_decoder_through_solarone_adapter(monkeypatch):
    pytest.importorskip('goodwe')
    from goodwe.et import ET
    from goodwe.modbus import _modbus_checksum
    from goodwe.protocol import ProtocolResponse

    def forbidden(*args, **kwargs):
        pytest.fail('A synthetic library test attempted network access')

    monkeypatch.setattr(socket.socket, 'connect', forbidden)
    monkeypatch.setattr(socket.socket, 'sendto', forbidden)
    driver = ET('192.0.2.10', 8899)
    calls = []

    async def response(command):
        assert command.request[1] == 3  # Every intercepted command is a read.
        calls.append(command)
        data = bytearray(command.value * 2)
        if command.first_address == 35100:
            data[:6] = bytes([26, 10, 23, 12, 0, 0])
            data[10:14] = (1500).to_bytes(4, 'big')  # ppv1 in pinned ET decoder.
            data[42:44] = (2300).to_bytes(2, 'big')  # vgrid, tenth volts.
        frame = bytes([0xF7, 3, len(data)]) + data
        frame = b'\xaa\x55' + frame + _modbus_checksum(frame).to_bytes(2, 'little')
        assert command.validator(frame)
        return ProtocolResponse(frame, command)

    monkeypatch.setattr(driver, '_read_from_socket', response)
    adapter = GoodWeLocalAdapter('192.0.2.10', device_sn='sim-local-binding')
    adapter._inverter = driver
    result = await adapter.read_telemetry()
    assert result.online
    assert result.device_sn == 'sim-local-binding'
    assert result.points['pv_power'] == (1500., 'W')
    assert result.points['grid_voltage_r'] == (230., 'V')
    assert calls and all(command.request[1] == 3 for command in calls)
    await adapter.close()
