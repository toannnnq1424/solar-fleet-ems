"""GoodWe local reader construction plus legacy offline codecs and simulator.

Production local reads use adapters.goodwe_local and its optional MIT goodwe
dependency with the bound goodwe_transport repair. The reader factory validates
transport/port before construction;
it performs no I/O. The old parameter compilers were withdrawn after source review:
they lacked family applicability and some encoded incorrect settings. Keeping
their entry points as explicit errors prevents callers obtaining misleading
write packets. The legacy client remains an offline simulator, not a control adapter.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Dict, List, Literal, Tuple

if TYPE_CHECKING:
    from .adapters.goodwe_local import GoodWeLocalAdapter

# ---------------------------------------------------------------------------
# Constants & Enums
# ---------------------------------------------------------------------------

GOODWE_UDP_PORT = 8899
GOODWE_TCP_PORT = 502
DEFAULT_COMM_ADDR = 0xF7  # 247
FALLBACK_COMM_ADDR = 0x7F  # 127

MODBUS_READ_CMD = 0x03
MODBUS_WRITE_CMD = 0x06
MODBUS_WRITE_MULTI_CMD = 0x10


def create_goodwe_local_adapter(
    address: str,
    *,
    transport: Literal["goodwe_udp", "modbus_tcp"],
    port: int | None = None,
    timeout: float = 2.0,
    retries: int = 3,
    family: str | None = None,
    comm_addr: int = 0,
    device_sn: str | None = None,
) -> GoodWeLocalAdapter:
    """Construct one read-only adapter without changing the selected transport.

    Pinned goodwe selects UDP only for port 8899, TCP for every other port.
    Consequently a custom UDP port or TCP port 8899 must be rejected before
    constructing the adapter. An omitted port uses the selected transport's
    default; an explicit port is never rewritten or tried on another transport.
    Callers must preserve port omission rather than prefill a generic TCP default.
    """
    if transport not in ("goodwe_udp", "modbus_tcp"):
        raise ValueError("GOODWE_LOCAL_TRANSPORT_INVALID")
    if port is None:
        port = GOODWE_UDP_PORT if transport == "goodwe_udp" else GOODWE_TCP_PORT
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("GOODWE_LOCAL_PORT_INVALID")
    if (transport == "goodwe_udp") != (port == GOODWE_UDP_PORT):
        raise ValueError("GOODWE_LOCAL_TRANSPORT_PORT_MISMATCH")
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("GOODWE_LOCAL_TIMEOUT_INVALID")
    if type(retries) is not int or retries < 0:
        raise ValueError("GOODWE_LOCAL_RETRIES_INVALID")

    from .adapters.goodwe_local import GoodWeLocalAdapter

    adapter = GoodWeLocalAdapter(
        address=address, port=port, timeout=timeout, retries=retries,
        family=family, comm_addr=comm_addr, device_sn=device_sn,
    )
    adapter.transport = transport
    return adapter


# Operation Modes (Register 47000)
OPERATION_MODES = {
    0: "General Mode (Self-consumption)",
    1: "Off-Grid Mode",
    2: "Backup Mode (UPS priority)",
    3: "Eco Mode (TOU schedule)",
    4: "Peak Shaving Mode",
    5: "Self Use Mode",
}

# Work Modes ET (Register 35187)
WORK_MODES_ET = {
    0: "Wait Mode",
    1: "Normal (On-Grid)",
    2: "Error / Fault",
    3: "Check Mode",
}

# Battery Modes ET (Register 35184)
BATTERY_MODES_ET = {
    0: "No Battery Connected",
    1: "Standby",
    2: "Discharging",
    3: "Charging",
    4: "BMS Warning / Sleep",
}

# Error Bitfield (Registers 35189..35190 - 32 bits)
ET_ERROR_CODES = [
    (0, "WirelessRelayCommFail", "WARNING"),
    (1, "BMSWarning", "WARNING"),
    (2, "BMSCommunicationFail", "CRITICAL"),
    (3, "BMSFault", "CRITICAL"),
    (4, "MeterCommunicationFail", "WARNING"),
    (5, "MeterReverse", "WARNING"),
    (6, "GridWarning", "WARNING"),
    (7, "EEPROMFail", "CRITICAL"),
    (8, "DCIOverHigh", "CRITICAL"),
    (9, "BusVoltageHigh", "CRITICAL"),
    (10, "InverterSelfCheckFail", "CRITICAL"),
    (11, "FanWarning", "WARNING"),
    (12, "RelayCheckFail", "CRITICAL"),
    (13, "GridVoltFailure", "CRITICAL"),
    (14, "GridFreqFailure", "CRITICAL"),
    (15, "GroundVoltFailure", "CRITICAL"),
    (16, "IsolationFailure", "CRITICAL"),
    (17, "OverTemperature", "CRITICAL"),
    (18, "GFCIAlarm", "CRITICAL"),
    (19, "PVOverVoltage", "CRITICAL"),
]


# ---------------------------------------------------------------------------
# Data Models
# ---------------------------------------------------------------------------

@dataclass
class GoodWeEtTelemetry:
    """Decoded GoodWe ET 3-phase hybrid telemetry."""
    inverter_sn: str
    model_name: str
    timestamp: str
    work_mode: str
    battery_mode: str
    pv_power_w: float
    pv1_power_w: float
    pv1_voltage_v: float
    pv1_current_a: float
    pv2_power_w: float
    pv2_voltage_v: float
    pv2_current_a: float
    grid_voltage_l1_v: float
    grid_voltage_l2_v: float
    grid_voltage_l3_v: float
    grid_power_l1_w: float
    grid_power_l2_w: float
    grid_power_l3_w: float
    grid_total_power_w: float
    meter_active_power_w: float
    backup_voltage_l1_v: float
    backup_voltage_l2_v: float
    backup_voltage_l3_v: float
    backup_total_power_w: float
    load_total_power_w: float
    battery_voltage_v: float
    battery_current_a: float
    battery_power_w: float
    battery_soc_percent: int
    battery_soh_percent: int
    battery_temperature_c: float
    inverter_temperature_c: float
    today_pv_energy_kwh: float
    total_pv_energy_kwh: float
    today_export_energy_kwh: float
    today_import_energy_kwh: float
    today_battery_charge_kwh: float
    today_battery_discharge_kwh: float
    errors: List[Dict[str, str]]


# ---------------------------------------------------------------------------
# Modbus CRC-16 & Frame Codec
# ---------------------------------------------------------------------------

def _create_crc16_table() -> tuple[int, ...]:
    """Construct Modbus CRC-16 lookup table."""
    table = []
    for i in range(256):
        buffer = i << 1
        crc = 0
        for _ in range(8, 0, -1):
            buffer >>= 1
            if (buffer ^ crc) & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
        table.append(crc)
    return tuple(table)


_CRC16_TABLE = _create_crc16_table()


def calculate_modbus_crc16(data: bytes) -> int:
    """Calculate Modbus CRC-16 checksum (polynomial 0xA001, initial 0xFFFF)."""
    crc = 0xFFFF
    for b in data:
        crc = (crc >> 8) ^ _CRC16_TABLE[(crc ^ b) & 0xFF]
    return crc


def build_modbus_rtu_request(comm_addr: int, cmd: int, offset: int, value: int) -> bytes:
    """Construct Modbus RTU request frame with little-endian CRC16."""
    if any(type(x) is not int for x in (comm_addr, cmd, offset, value)):
        raise ValueError("Modbus fields must be integers")
    if not (1 <= comm_addr <= 247 and cmd in (MODBUS_READ_CMD, MODBUS_WRITE_CMD)
            and 0 <= offset <= 65535 and 0 <= value <= 65535):
        raise ValueError("Modbus field out of range or unsupported function")
    if cmd == MODBUS_READ_CMD and not 1 <= value <= 125:
        raise ValueError("Modbus read count out of range")
    data = bytearray(6)
    data[0] = comm_addr & 0xFF
    data[1] = cmd & 0xFF
    data[2] = (offset >> 8) & 0xFF
    data[3] = offset & 0xFF
    data[4] = (value >> 8) & 0xFF
    data[5] = value & 0xFF
    crc = calculate_modbus_crc16(bytes(data))
    data.append(crc & 0xFF)
    data.append((crc >> 8) & 0xFF)
    return bytes(data)


def validate_modbus_rtu_response(data: bytes, expected_addr: int, expected_cmd: int) -> Tuple[bool, bytes]:
    """Validate Modbus RTU response frame CRC and extract data payload."""
    if len(data) < 5:
        return False, b""
    # Check CRC
    payload = data[:-2]
    crc_actual = (data[-1] << 8) | data[-2]
    crc_expected = calculate_modbus_crc16(payload)
    if crc_actual != crc_expected:
        return False, b""

    addr = data[0]
    cmd = data[1]
    if addr != expected_addr or cmd != expected_cmd:
        return False, b""

    # For read response (FC 0x03), data[2] is byte count
    byte_count = data[2]
    if len(payload) < 3 + byte_count:
        return False, b""
    return True, bytes(payload[3: 3 + byte_count])


# ---------------------------------------------------------------------------
# AA55 Frame Codec (for ES / EM / BP series)
# ---------------------------------------------------------------------------

def build_aa55_frame(cmd_code: int, payload: bytes = b"") -> bytes:
    """Construct GoodWe AA55 protocol frame."""
    frame = bytearray([0xAA, 0x55, 0x7F, 0x03, cmd_code, len(payload)])
    frame.extend(payload)
    checksum = sum(frame) & 0xFFFF
    frame.append((checksum >> 8) & 0xFF)
    frame.append(checksum & 0xFF)
    return bytes(frame)


def validate_aa55_frame(data: bytes) -> Tuple[bool, int, bytes]:
    """Validate AA55 frame header and checksum, returning (is_valid, cmd_code, payload)."""
    if len(data) < 8 or data[0] != 0xAA or data[1] != 0x55:
        return False, 0, b""
    body = data[:-2]
    chk_actual = (data[-2] << 8) | data[-1]
    chk_expected = sum(body) & 0xFFFF
    if chk_actual != chk_expected:
        return False, 0, b""
    cmd = data[4]
    length = data[5]
    payload = data[6: 6 + length]
    return True, cmd, payload


# ---------------------------------------------------------------------------
# Telemetry Decoders & Normalization
# ---------------------------------------------------------------------------

def decode_et_telemetry_registers(
    regs: Dict[int, int],
    inverter_sn: str = "GW10K-ET-DEMO",
    model_name: str = "GW10K-ET Hybrid",
) -> GoodWeEtTelemetry:
    """Decode raw GoodWe ET registers into structured telemetry dataclass."""

    def u16(addr: int, default: int = 0) -> int:
        return regs.get(addr, default) & 0xFFFF

    def s16(addr: int, default: int = 0) -> int:
        v = regs.get(addr, default) & 0xFFFF
        return v - 0x10000 if v >= 0x8000 else v

    def u32(addr: int, default: int = 0) -> int:
        hi = regs.get(addr, 0) & 0xFFFF
        lo = regs.get(addr + 1, 0) & 0xFFFF
        return (hi << 16) | lo

    def s32(addr: int, default: int = 0) -> int:
        v = u32(addr, default)
        return v - 0x100000000 if v >= 0x80000000 else v

    # PV Trackers
    vpv1 = round(u16(35103) * 0.1, 1)
    ipv1 = round(u16(35104) * 0.1, 1)
    ppv1 = float(u32(35105))
    vpv2 = round(u16(35107) * 0.1, 1)
    ipv2 = round(u16(35108) * 0.1, 1)
    ppv2 = float(u32(35109))
    total_pv_w = ppv1 + ppv2

    # 3-Phase Grid Output
    v_l1 = round(u16(35121) * 0.1, 1)
    p_l1 = float(s16(35125))
    v_l2 = round(u16(35126) * 0.1, 1)
    p_l2 = float(s16(35130))
    v_l3 = round(u16(35131) * 0.1, 1)
    p_l3 = float(s16(35135))
    total_grid_w = float(s16(35138))

    # Smart Meter Active Power (signed: negative = export, positive = import)
    meter_p = float(s16(35140))

    # 3-Phase Backup / UPS
    bk_v1 = round(u16(35145) * 0.1, 1)
    bk_v2 = round(u16(35151) * 0.1, 1)
    bk_v3 = round(u16(35157) * 0.1, 1)
    bk_total_w = float(s16(35170))
    load_total_w = float(s16(35172))

    # Inverter Temperature
    inv_temp = round(s16(35176) * 0.1, 1)

    # Battery
    bat_v = round(u16(35180) * 0.1, 1)
    bat_a = round(s16(35181) * 0.1, 1)
    bat_w = float(s32(35182))
    bat_mode_code = u16(35184)
    work_mode_code = u16(35187)

    # BMS Telemetry (37000..)
    bms_temp = round(s16(37003) * 0.1, 1)
    bms_soc = u16(37007, 85)
    bms_soh = u16(37008, 99)

    # Energy Counters
    pv_day_kwh = round(u32(35193) * 0.1, 1)
    pv_total_kwh = round(u32(35191) * 0.1, 1)
    exp_day_kwh = round(u16(35199) * 0.1, 1)
    imp_day_kwh = round(u16(35202) * 0.1, 1)
    bat_chg_day_kwh = round(u16(35208) * 0.1, 1)
    bat_dis_day_kwh = round(u16(35211) * 0.1, 1)

    # Error code bitfield (35189..35190)
    err_bits = u32(35189)
    alarms = []
    for bit_idx, name, severity in ET_ERROR_CODES:
        if (err_bits >> bit_idx) & 1:
            alarms.append({"bit": bit_idx, "code": name, "severity": severity})

    return GoodWeEtTelemetry(
        inverter_sn=inverter_sn,
        model_name=model_name,
        timestamp=datetime.now(timezone.utc).isoformat(),
        work_mode=WORK_MODES_ET.get(work_mode_code, f"Mode {work_mode_code}"),
        battery_mode=BATTERY_MODES_ET.get(bat_mode_code, f"Mode {bat_mode_code}"),
        pv_power_w=total_pv_w,
        pv1_power_w=ppv1,
        pv1_voltage_v=vpv1,
        pv1_current_a=ipv1,
        pv2_power_w=ppv2,
        pv2_voltage_v=vpv2,
        pv2_current_a=ipv2,
        grid_voltage_l1_v=v_l1,
        grid_voltage_l2_v=v_l2,
        grid_voltage_l3_v=v_l3,
        grid_power_l1_w=p_l1,
        grid_power_l2_w=p_l2,
        grid_power_l3_w=p_l3,
        grid_total_power_w=total_grid_w,
        meter_active_power_w=meter_p,
        backup_voltage_l1_v=bk_v1,
        backup_voltage_l2_v=bk_v2,
        backup_voltage_l3_v=bk_v3,
        backup_total_power_w=bk_total_w,
        load_total_power_w=load_total_w,
        battery_voltage_v=bat_v,
        battery_current_a=bat_a,
        battery_power_w=bat_w,
        battery_soc_percent=bms_soc,
        battery_soh_percent=bms_soh,
        battery_temperature_c=bms_temp,
        inverter_temperature_c=inv_temp,
        today_pv_energy_kwh=pv_day_kwh,
        total_pv_energy_kwh=pv_total_kwh,
        today_export_energy_kwh=exp_day_kwh,
        today_import_energy_kwh=imp_day_kwh,
        today_battery_charge_kwh=bat_chg_day_kwh,
        today_battery_discharge_kwh=bat_dis_day_kwh,
        errors=alarms,
    )


def normalize_goodwe_et_to_ems(tel: GoodWeEtTelemetry) -> Dict[str, Any]:
    """Normalize GoodWeEtTelemetry to Solar Fleet EMS schema."""
    return {
        "device_id": f"goodwe-local-{tel.inverter_sn}",
        "serial_number": tel.inverter_sn,
        "vendor": "GoodWe",
        "protocol": "GoodWe-Modbus-UDP-Port-8899",
        "model_type": tel.model_name,
        "operating_mode": tel.work_mode,
        "battery_mode": tel.battery_mode,
        "timestamp": tel.timestamp,
        "power_flow": {
            "solar_power_w": tel.pv_power_w,
            "pv1_power_w": tel.pv1_power_w,
            "pv1_voltage_v": tel.pv1_voltage_v,
            "pv2_power_w": tel.pv2_power_w,
            "pv2_voltage_v": tel.pv2_voltage_v,
            "grid_power_w": tel.grid_total_power_w,
            "meter_power_w": tel.meter_active_power_w,
            "load_power_w": tel.load_total_power_w,
            "backup_power_w": tel.backup_total_power_w,
            "battery_power_w": tel.battery_power_w,
        },
        "grid": {
            "voltage_l1_v": tel.grid_voltage_l1_v,
            "voltage_l2_v": tel.grid_voltage_l2_v,
            "voltage_l3_v": tel.grid_voltage_l3_v,
            "power_l1_w": tel.grid_power_l1_w,
            "power_l2_w": tel.grid_power_l2_w,
            "power_l3_w": tel.grid_power_l3_w,
        },
        "backup": {
            "voltage_l1_v": tel.backup_voltage_l1_v,
            "voltage_l2_v": tel.backup_voltage_l2_v,
            "voltage_l3_v": tel.backup_voltage_l3_v,
            "power_total_w": tel.backup_total_power_w,
        },
        "battery": {
            "soc_percent": tel.battery_soc_percent,
            "soh_percent": tel.battery_soh_percent,
            "voltage_v": tel.battery_voltage_v,
            "current_a": tel.battery_current_a,
            "temperature_c": tel.battery_temperature_c,
        },
        "energy": {
            "today_pv_kwh": tel.today_pv_energy_kwh,
            "total_pv_kwh": tel.total_pv_energy_kwh,
            "today_export_kwh": tel.today_export_energy_kwh,
            "today_import_kwh": tel.today_import_energy_kwh,
            "today_battery_charge_kwh": tel.today_battery_charge_kwh,
            "today_battery_discharge_kwh": tel.today_battery_discharge_kwh,
        },
        "diagnostics": {
            "inverter_temperature_c": tel.inverter_temperature_c,
            "active_faults_count": sum(1 for e in tel.errors if e["severity"] == "CRITICAL"),
            "active_warnings_count": sum(1 for e in tel.errors if e["severity"] == "WARNING"),
            "alarms": tel.errors,
        },
    }


# ---------------------------------------------------------------------------
# Parameter Compilers (Gated Safety Engine)
# ---------------------------------------------------------------------------

def compile_goodwe_operation_mode(mode: str) -> Dict[str, Any]:
    """Withdraw the single-register shortcut for a multi-step family operation."""
    raise ValueError("GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE")


def compile_goodwe_export_limit(enabled: bool, limit_watts: int) -> Dict[str, Any]:
    """No brand-wide address, unit, width or accepted range is established."""
    raise ValueError("GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE")


def compile_goodwe_battery_cutoff_soc(soc_pct: int) -> Dict[str, Any]:
    """47500 is SoC protection, not a percentage threshold in inspected ET."""
    raise ValueError("GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE")


def compile_goodwe_eco_mode_v1_window(
    group_idx: int,
    start_time: str,
    stop_time: str,
    power_pct: int,
    enable: bool = True,
) -> Dict[str, Any]:
    """Schedule layout/switch encoding depends on driver and firmware generation."""
    raise ValueError("GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE")


# ---------------------------------------------------------------------------
# GoodWe Local Inverter Client & Simulator
# ---------------------------------------------------------------------------

class GoodWeLocalClient:
    """Legacy offline simulator; production reads use GoodWeLocalAdapter.

    This class has no transport and cannot execute commands. The legacy
    ``unlocked`` boolean is not command-engine authorization.
    """

    def __init__(
        self,
        host: str = "192.168.1.180",
        port: int = GOODWE_UDP_PORT,
        comm_addr: int = DEFAULT_COMM_ADDR,
        model_family: str = "ET",
        simulated: bool = True,
    ) -> None:
        self.host = host
        self.port = port
        self.comm_addr = comm_addr
        self.model_family = model_family.upper()
        self.simulated = simulated

    def poll_telemetry(self) -> Dict[str, Any]:
        """Fetch and normalize inverter running data."""
        if self.simulated:
            mock_regs = {
                35100: 2026,
                35103: 3800,  # PV1 380.0 V
                35104: 110,   # PV1 11.0 A
                35105: 0, 35106: 4180,  # PV1 4180 W
                35107: 3750,  # PV2 375.0 V
                35108: 105,   # PV2 10.5 A
                35109: 0, 35110: 3937,  # PV2 3937 W
                35121: 2305,  # L1 230.5 V
                35125: 2700,  # L1 2700 W
                35126: 2310,  # L2 231.0 V
                35130: 2680,  # L2 2680 W
                35131: 2295,  # L3 229.5 V
                35135: 2720,  # L3 2720 W
                35138: 8100,  # Total inverter grid output 8100 W
                35140: -1500, # Meter export 1500 W (negative)
                35145: 2300,  # Backup L1 230 V
                35151: 2300,  # Backup L2 230 V
                35157: 2300,  # Backup L3 230 V
                35170: 600,   # Backup load 600 W
                35172: 6600,  # Total home load 6600 W
                35176: 425,   # Temp 42.5 °C
                35180: 5200,  # Battery 520.0 V (high voltage pack)
                35181: -288,  # Battery charge current -28.8 A
                35182: 0, 35183: 1500,  # Battery charge power 1500 W
                35184: 3,     # Battery Mode: Charging
                35187: 1,     # Work Mode: Normal On-Grid
                35189: 0, 35190: 0,  # No errors
                35191: 0, 35192: 125000, # Total PV 12500.0 kWh
                35193: 0, 35194: 365,    # Today PV 36.5 kWh
                35199: 185,   # Today export 18.5 kWh
                35202: 42,    # Today import 4.2 kWh
                35208: 120,   # Today battery charge 12.0 kWh
                35211: 85,    # Today battery discharge 8.5 kWh
                37003: 265,   # BMS temp 26.5 °C
                37007: 88,    # Battery SOC 88%
                37008: 98,    # Battery SOH 98%
            }
            tel = decode_et_telemetry_registers(mock_regs, inverter_sn="GW10K-ET-1023", model_name="GW10K-ET 3-Phase")
            return normalize_goodwe_et_to_ems(tel)

        raise NotImplementedError("Use the configured GoodWeLocalAdapter for real local reads.")

    def execute_command_safely(
        self,
        command_type: str,
        params: Dict[str, Any],
        unlocked: bool = False,
    ) -> Dict[str, Any]:
        """Safely execute control command with hardware acceptance gate."""
        if not unlocked:
            return {
                "status": "LOCKED_PENDING_HARDWARE_ACCEPTANCE",
                "command_type": command_type,
                "params": params,
                "message": (
                    "GoodWe inverter parameter write is gated behind hardware acceptance verification. "
                    "Inverter held in read-only state."
                ),
            }

        if command_type == "operation_mode":
            m = str(params.get("mode", "general"))
            return compile_goodwe_operation_mode(m)

        elif command_type == "export_limit":
            en = bool(params.get("enabled", True))
            limit = int(params.get("limit_watts", 5000))
            return compile_goodwe_export_limit(en, limit)

        elif command_type == "battery_cutoff_soc":
            soc = int(params.get("soc_percent", 15))
            return compile_goodwe_battery_cutoff_soc(soc)

        elif command_type == "eco_mode_window":
            g = int(params.get("group", 1))
            st = str(params.get("start_time", "01:00"))
            sp = str(params.get("stop_time", "05:00"))
            pwr = int(params.get("power_percent", 100))
            en = bool(params.get("enable", True))
            return compile_goodwe_eco_mode_v1_window(g, st, sp, pwr, en)

        else:
            raise ValueError(f"Unknown GoodWe command type: '{command_type}'")
