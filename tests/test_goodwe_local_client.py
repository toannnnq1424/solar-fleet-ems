"""Unit and contract tests for GoodWe Local Client and Protocol Engine.

Validates:
- Modbus RTU-over-UDP CRC16 calculation and request/response validation
- AA55 frame codec for single-phase hybrid inverters
- GoodWe ET 3-phase hybrid telemetry decoding (PV, 3-phase grid, backup, BMS, meter)
- Telemetry normalization to Solar Fleet EMS schema
- Parameter write compilers (Operation Mode, Export Limitation, Battery Cutoff, Eco Mode TOU)
- Bounds enforcement and hardware acceptance safety gates
- GoodWeLocalClient simulation and API endpoints
"""

from __future__ import annotations

import asyncio

import pytest

from solar_fleet.goodwe_local_client import (
    DEFAULT_COMM_ADDR,
    MODBUS_READ_CMD,
    GoodWeLocalClient,
    build_aa55_frame,
    build_modbus_rtu_request,
    calculate_modbus_crc16,
    compile_goodwe_battery_cutoff_soc,
    compile_goodwe_eco_mode_v1_window,
    compile_goodwe_export_limit,
    compile_goodwe_operation_mode,
    create_goodwe_local_adapter,
    decode_et_telemetry_registers,
    normalize_goodwe_et_to_ems,
    validate_aa55_frame,
    validate_modbus_rtu_response,
)


@pytest.fixture
def goodwe_reader_factory(monkeypatch):
    """Record reader construction while blocking stream and datagram I/O."""
    import socket
    from types import SimpleNamespace
    from unittest.mock import Mock

    from solar_fleet.adapters import goodwe_local

    def forbidden(*args, **kwargs):
        pytest.fail("GoodWe routing tests must not open a connection or send a datagram")

    monkeypatch.setattr(socket.socket, "connect", forbidden)
    monkeypatch.setattr(socket.socket, "connect_ex", forbidden)
    monkeypatch.setattr(socket.socket, "sendto", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    factory = Mock(side_effect=lambda **kwargs: SimpleNamespace(**kwargs, transport="goodwe_udp"))
    monkeypatch.setattr(goodwe_local, "GoodWeLocalAdapter", factory)
    return factory


@pytest.mark.parametrize("transport,port,expected_port", [
    ("goodwe_udp", None, 8899),
    ("goodwe_udp", 8899, 8899),
    ("modbus_tcp", None, 502),
    ("modbus_tcp", 502, 502),
    ("modbus_tcp", 1502, 1502),
])
def test_goodwe_reader_factory_preserves_transport_and_explicit_port(
    goodwe_reader_factory, transport, port, expected_port,
):
    options = {} if port is None else {"port": port}
    reader = create_goodwe_local_adapter(
        "192.0.2.42", transport=transport, timeout=0.75, retries=0,
        family="ET", comm_addr=0xF7, device_sn="fixture-binding", **options,
    )
    goodwe_reader_factory.assert_called_once_with(
        address="192.0.2.42", port=expected_port, timeout=0.75, retries=0,
        family="ET", comm_addr=0xF7, device_sn="fixture-binding",
    )
    assert reader.address == "192.0.2.42"
    assert reader.port == expected_port
    assert reader.transport == transport


@pytest.mark.parametrize("transport,port", [
    ("goodwe_udp", 502), ("goodwe_udp", 8900),
    ("modbus_tcp", 8899),
])
def test_goodwe_reader_factory_rejects_port_that_changes_wire_transport(
    goodwe_reader_factory, transport, port,
):
    with pytest.raises(ValueError, match="^GOODWE_LOCAL_TRANSPORT_PORT_MISMATCH$"):
        create_goodwe_local_adapter("192.0.2.42", transport=transport, port=port)
    goodwe_reader_factory.assert_not_called()


@pytest.mark.parametrize("port", [True, False, 0, -1, 65536, 502.0, "8899"])
def test_goodwe_reader_factory_rejects_invalid_explicit_ports(goodwe_reader_factory, port):
    with pytest.raises(ValueError, match="^GOODWE_LOCAL_PORT_INVALID$"):
        create_goodwe_local_adapter("192.0.2.42", transport="goodwe_udp", port=port)
    goodwe_reader_factory.assert_not_called()


@pytest.mark.parametrize("transport", ["goodwe_tcp", "udp", "tcp", "", None, True])
def test_goodwe_reader_factory_does_not_guess_transport(goodwe_reader_factory, transport):
    with pytest.raises(ValueError, match="^GOODWE_LOCAL_TRANSPORT_INVALID$"):
        create_goodwe_local_adapter("192.0.2.42", transport=transport)
    goodwe_reader_factory.assert_not_called()


@pytest.mark.parametrize("field,value,error", [
    ("timeout", 0, "TIMEOUT"), ("timeout", -1, "TIMEOUT"),
    ("timeout", float("nan"), "TIMEOUT"), ("timeout", float("inf"), "TIMEOUT"),
    ("timeout", True, "TIMEOUT"), ("timeout", "2", "TIMEOUT"),
    ("retries", -1, "RETRIES"), ("retries", True, "RETRIES"),
    ("retries", 1.5, "RETRIES"),
])
def test_goodwe_reader_factory_validates_connection_options(goodwe_reader_factory, field, value, error):
    with pytest.raises(ValueError, match=f"^GOODWE_LOCAL_{error}_INVALID$"):
        create_goodwe_local_adapter("192.0.2.42", transport="goodwe_udp", **{field: value})
    goodwe_reader_factory.assert_not_called()


def test_goodwe_reader_factory_does_not_substitute_generic_unit_default(goodwe_reader_factory):
    create_goodwe_local_adapter("192.0.2.42", transport="goodwe_udp")
    goodwe_reader_factory.assert_called_once_with(
        address="192.0.2.42", port=8899, timeout=2.0, retries=3,
        family=None, comm_addr=0, device_sn=None,
    )


@pytest.mark.parametrize("failure", [TimeoutError, asyncio.CancelledError])
def test_goodwe_reader_factory_does_not_fallback_after_failure(goodwe_reader_factory, failure):
    goodwe_reader_factory.side_effect = failure()
    with pytest.raises(failure):
        create_goodwe_local_adapter("192.0.2.42", transport="goodwe_udp")
    assert goodwe_reader_factory.call_count == 1
    assert goodwe_reader_factory.call_args.kwargs["port"] == 8899


def test_modbus_crc16_and_frame_codec():
    """Verify Modbus CRC16 calculation and RTU request/response validation."""
    # Test vector: [0xF7, 0x03, 0x89, 0x1C, 0x00, 0x7D] (read 125 regs from 35100)
    req = build_modbus_rtu_request(DEFAULT_COMM_ADDR, MODBUS_READ_CMD, 35100, 125)
    assert len(req) == 8
    assert req[0] == DEFAULT_COMM_ADDR
    assert req[1] == MODBUS_READ_CMD
    assert (req[2] << 8) | req[3] == 35100
    assert (req[4] << 8) | req[5] == 125

    # Checksum verification
    crc = calculate_modbus_crc16(req[:-2])
    assert req[-2] == (crc & 0xFF)
    assert req[-1] == ((crc >> 8) & 0xFF)

    # Simulated response: [0xF7, 0x03, 0x04, 0x12, 0x34, 0x56, 0x78, CRC_LO, CRC_HI]
    resp_body = bytes([DEFAULT_COMM_ADDR, MODBUS_READ_CMD, 0x04, 0x12, 0x34, 0x56, 0x78])
    resp_crc = calculate_modbus_crc16(resp_body)
    full_resp = resp_body + bytes([resp_crc & 0xFF, (resp_crc >> 8) & 0xFF])

    ok, payload = validate_modbus_rtu_response(full_resp, DEFAULT_COMM_ADDR, MODBUS_READ_CMD)
    assert ok is True
    assert payload == bytes([0x12, 0x34, 0x56, 0x78])

    # Corrupt response
    bad_resp = full_resp[:-1] + b"\x00"
    ok_bad, _ = validate_modbus_rtu_response(bad_resp, DEFAULT_COMM_ADDR, MODBUS_READ_CMD)
    assert ok_bad is False


def test_aa55_frame_codec():
    """Verify AA55 binary frame construction and validation."""
    cmd_code = 0x06  # Running data request
    payload = bytes([0x01, 0x02, 0x03])
    frame = build_aa55_frame(cmd_code, payload)
    assert frame[:2] == b"\xaa\x55"
    assert frame[4] == 0x06
    assert frame[5] == len(payload)

    valid, cmd, extracted = validate_aa55_frame(frame)
    assert valid is True
    assert cmd == 0x06
    assert extracted == payload


def test_decode_et_telemetry_and_normalization():
    """Verify GoodWe ET registers decoding and normalization to EMS schema."""
    regs = {
        35103: 3850,  # PV1 385.0 V
        35104: 120,   # PV1 12.0 A
        35105: 0, 35106: 4620,  # PV1 4620 W
        35107: 3800,  # PV2 380.0 V
        35108: 110,   # PV2 11.0 A
        35109: 0, 35110: 4180,  # PV2 4180 W
        35121: 2310,  # Grid L1 231.0 V
        35125: 2900,  # Grid L1 2900 W
        35126: 2300,  # Grid L2 230.0 V
        35130: 2950,  # Grid L2 2950 W
        35131: 2305,  # Grid L3 230.5 V
        35135: 2920,  # Grid L3 2920 W
        35138: 8770,  # Total grid active power
        35140: -1800, # Meter export 1800 W (negative)
        35145: 2300,  # Backup L1 230 V
        35151: 2300,  # Backup L2 230 V
        35157: 2300,  # Backup L3 230 V
        35170: 500,   # Backup load 500 W
        35172: 6970,  # Total home load
        35176: 410,   # Inverter temp 41.0 °C
        35180: 5240,  # Battery 524.0 V
        35181: -250,  # Battery charge current -25.0 A
        35182: 0, 35183: 1310,  # Battery power 1310 W
        35184: 3,     # Battery Mode: Charging
        35187: 1,     # Work Mode: Normal On-Grid
        35189: 0, 35190: 2,     # Bit 1: BMSWarning
        35191: 0, 35192: 150000,# Total PV 15000.0 kWh
        35193: 0, 35194: 425,   # Today PV 42.5 kWh
        35199: 210,   # Today export 21.0 kWh
        35202: 50,    # Today import 5.0 kWh
        35208: 140,   # Today battery charge 14.0 kWh
        35211: 90,    # Today battery discharge 9.0 kWh
        37003: 250,   # BMS temp 25.0 °C
        37007: 85,    # Battery SOC 85%
        37008: 99,    # Battery SOH 99%
    }

    tel = decode_et_telemetry_registers(regs, inverter_sn="GW10K-TEST", model_name="GW10K-ET")
    assert tel.inverter_sn == "GW10K-TEST"
    assert tel.pv_power_w == 8800.0  # 4620 + 4180
    assert tel.grid_total_power_w == 8770.0
    assert tel.meter_active_power_w == -1800.0
    assert tel.battery_soc_percent == 85
    assert tel.battery_voltage_v == 524.0
    assert len(tel.errors) == 1
    assert tel.errors[0]["code"] == "BMSWarning"

    # Normalize to EMS
    ems = normalize_goodwe_et_to_ems(tel)
    assert ems["vendor"] == "GoodWe"
    assert ems["serial_number"] == "GW10K-TEST"
    assert ems["power_flow"]["solar_power_w"] == 8800.0
    assert ems["power_flow"]["meter_power_w"] == -1800.0
    assert ems["grid"]["voltage_l1_v"] == 231.0
    assert ems["battery"]["soc_percent"] == 85


@pytest.mark.parametrize("compiler,args", [
    (compile_goodwe_operation_mode, ("backup",)),
    (compile_goodwe_operation_mode, ("off_grid",)),
    (compile_goodwe_export_limit, (True, 6000)),
    (compile_goodwe_export_limit, (True, 100000)),  # formerly truncated to uint16
    (compile_goodwe_battery_cutoff_soc, (18,)),  # protection is not threshold
    (compile_goodwe_eco_mode_v1_window, (1, "02:30", "06:45", 80)),
])
def test_unverified_goodwe_compilers_do_not_emit_write_packets(compiler, args):
    with pytest.raises(ValueError, match="GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE"):
        compiler(*args)


@pytest.mark.parametrize("address,cmd,offset,value", [
    (247, 6, 47510, 100000), (247, 6, 47510, -1), (True, 6, 47510, 10),
    (0, 6, 47510, 10), (247, 16, 47510, 10), (247, 3, 35100, 0),
    (247, 3, 35100, 126), (247, 6, 65536, 1), (247, 6, 1, 1.5),
])
def test_modbus_codec_does_not_silently_truncate(address, cmd, offset, value):
    with pytest.raises(ValueError):
        build_modbus_rtu_request(address, cmd, offset, value)


def test_goodwe_local_client_simulation_and_safety():
    """Verify GoodWeLocalClient simulation and safety gates."""
    client = GoodWeLocalClient(host="192.168.1.180", model_family="ET", simulated=True)

    # Poll telemetry
    ems = client.poll_telemetry()
    assert ems["vendor"] == "GoodWe"
    assert ems["serial_number"] == "GW10K-ET-1023"
    assert ems["power_flow"]["solar_power_w"] == 8117.0
    assert ems["battery"]["soc_percent"] == 88

    # Safety gate: locked by default
    res_locked = client.execute_command_safely("operation_mode", {"mode": "eco"}, unlocked=False)
    assert res_locked["status"] == "LOCKED_PENDING_HARDWARE_ACCEPTANCE"

    # A caller-supplied boolean cannot restore withdrawn protocol semantics.
    with pytest.raises(ValueError, match="GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE"):
        client.execute_command_safely("operation_mode", {"mode": "eco"}, unlocked=True)


def test_brand_translator_api_cannot_return_incorrect_goodwe_packets(local):
    from test_workspaces import login

    client, controller = local
    response = client.post('/api/vendor-translator/translate-command', headers=login(local, 'operator'),
                           json={'vendor': 'goodwe', 'work_mode': 'backup_ups', 'export_limit_w': 5000})
    assert response.status_code == 400
    assert response.json() == {'detail': 'GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE'}
    assert not controller.store.commands()


def test_api_goodwe_local_telemetry(local):
    """Unwired production routes must not expose simulator outcomes."""
    from test_workspaces import login

    client, controller = local
    headers = login(local, "operator")
    response = client.post("/api/goodwe-local/telemetry", headers=headers, json={})
    assert response.status_code == 503
    assert "LIVE_TRANSPORT_UNAVAILABLE" in response.json()["detail"]
    assert not controller.store.commands()


def test_api_goodwe_local_command(local):
    """Unwired production routes must not expose simulator outcomes."""
    from test_workspaces import login

    client, controller = local
    headers = login(local, "operator")
    response = client.post("/api/goodwe-local/command", headers=headers, json={"command_type": "workmode", "parameter_name": "workmode", "value": 0, "unlocked": True})
    assert response.status_code == 409
    assert "UNCOMMISSIONED_CONTROL" in response.json()["detail"]
    assert not controller.store.commands()
