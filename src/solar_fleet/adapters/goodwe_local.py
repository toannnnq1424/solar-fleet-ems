"""Read-only local telemetry using the optional MIT-licensed ``goodwe`` library.

The library owns discovery and family-specific decoding; bound reviewed
transport overrides enforce exchange framing and cancellation. Without it,
the adapter reports unavailable telemetry and performs no network operations.
Library contracts: goodwe/__init__.py, goodwe/inverter.py, goodwe/protocol.py.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
from types import FunctionType
from typing import Any

from .interfaces import TelemetrySnapshot

logger = logging.getLogger(__name__)

GOODWE_UDP_PORT = 8899
GOODWE_TIMEOUT = 2.0
GOODWE_RETRIES = 3

# ---------------------------------------------------------------------------
# Sensor field mapping (from goodwe/sensor.py SensorKind)
# These are the canonical fields we extract from the runtime data dict
# ---------------------------------------------------------------------------
GOODWE_SENSOR_TO_METRIC: dict[str, tuple[str, str]] = {
    # key in goodwe runtime dict → (canonical metric, unit)
    "ppv":              ("pv_power",          "W"),
    "vpv1":             ("pv1_voltage",       "V"),
    "vpv2":             ("pv2_voltage",       "V"),
    "vpv3":             ("pv3_voltage",       "V"),
    "vpv4":             ("pv4_voltage",       "V"),
    "ipv1":             ("pv1_current",       "A"),
    "ipv2":             ("pv2_current",       "A"),
    "ipv3":             ("pv3_current",       "A"),
    "ipv4":             ("pv4_current",       "A"),
    "active_power":     ("active_power",      "W"),
    "load_power":       ("load_power",        "W"),
    "grid_power":       ("grid_power",        "W"),
    "backup_power":     ("backup_power",      "W"),
    "battery_power":    ("battery_power",     "W"),
    "battery_voltage":  ("battery_voltage",   "V"),
    "battery_current":  ("battery_current",   "A"),
    "battery_soc":      ("battery_soc",       "%"),
    "battery_temperature": ("battery_temp",   "°C"),
    "eday":             ("energy_today",      "kWh"),
    "etotal":           ("energy_total",      "kWh"),
    # Actual library sensor IDs shared by ET/ES/DT (v0.4.10).
    "e_day":            ("energy_today",      "kWh"),
    "e_total":          ("energy_total",      "kWh"),
    "export_energy_today": ("export_energy_today", "kWh"),
    "import_energy_today": ("import_energy_today", "kWh"),
    "total_export_energy": ("total_export_energy", "kWh"),
    "total_import_energy": ("total_import_energy", "kWh"),
    "grid_voltage":     ("grid_voltage_r",    "V"),
    "vac_r":            ("grid_voltage_r",    "V"),
    "vac_s":            ("grid_voltage_s",    "V"),
    "vac_t":            ("grid_voltage_t",    "V"),
    "vgrid":            ("grid_voltage_r",    "V"),
    "vgrid1":           ("grid_voltage_r",    "V"),
    "vgrid2":           ("grid_voltage_s",    "V"),
    "vgrid3":           ("grid_voltage_t",    "V"),
    "grid_frequency":   ("grid_frequency",    "Hz"),
    "fgrid":            ("grid_frequency",    "Hz"),
    "fgrid1":           ("grid_frequency",    "Hz"),
    "temperature":      ("inverter_temp",     "°C"),
    "power_factor":     ("power_factor",      ""),
    "work_mode":        ("work_mode",         ""),
    "work_mode_label":  ("inverter_status",   ""),
}


class GoodWeLocalAdapter:
    """LocalReadAdapterProtocol implementation for GoodWe library drivers.

    One cached driver and lock serialize all operations on this adapter.
    ``device_sn`` is the caller's binding identifier, not an expected hardware
    serial. Hardware identity is exposed separately by ``discover()``.
    """

    transport = "goodwe_udp"

    def __init__(
        self,
        address: str,
        port: int = GOODWE_UDP_PORT,
        timeout: float = GOODWE_TIMEOUT,
        retries: int = GOODWE_RETRIES,
        family: str | None = None,     # "ET", "ES", "DT" etc.; None = auto-detect
        comm_addr: int = 0,
        device_sn: str | None = None,
    ):
        self.address = address
        self.port = port
        self.timeout = timeout
        self.retries = retries
        self.family = family
        self.comm_addr = comm_addr
        self.device_sn = device_sn or address
        self._inverter: Any = None
        self._lock = asyncio.Lock()

    async def _get_inverter(self) -> Any:
        """Return a cached library driver; caller holds the adapter lock."""
        if self._inverter is not None:
            return self._inverter
        try:
            import goodwe  # type: ignore[import]

            connect = goodwe.connect
            if isinstance(connect, FunctionType):
                from ..goodwe_transport import bind_connect

                connect = bind_connect(goodwe)
            self._inverter = await connect(
                host=self.address,
                port=self.port,
                family=self.family,
                comm_addr=self.comm_addr,
                timeout=self.timeout,
                retries=self.retries,
            )
            return self._inverter
        except ImportError:
            logger.warning("GoodWe local telemetry unavailable: optional goodwe dependency missing")
            return None
        except Exception as exc:
            logger.warning("GoodWe connection failed (%s)", type(exc).__name__)
            return None

    async def _read_via_library(self) -> dict[str, Any] | None:
        """Read through the library only; caller holds the adapter lock."""
        inverter = await self._get_inverter()
        if inverter is None:
            return None
        try:
            data = await inverter.read_runtime_data()
            if not isinstance(data, dict):
                raise ValueError("Invalid GoodWe runtime response")
            return dict(data)
        except asyncio.CancelledError:
            await self._close_inverter()
            raise
        except Exception as exc:
            logger.warning("GoodWe runtime read failed (%s)", type(exc).__name__)
            await self._close_inverter()
            return None

    async def read_telemetry(self) -> TelemetrySnapshot:
        """Read a normalised telemetry snapshot from the GoodWe inverter."""
        async with self._lock:
            raw_data = await self._read_via_library()
        points: dict[str, tuple[float | str | None, str | None]] = {}
        has_measurement = False

        if raw_data is not None:
            for goodwe_key, (metric, unit) in GOODWE_SENSOR_TO_METRIC.items():
                val = raw_data.get(goodwe_key)
                if goodwe_key in {"work_mode", "work_mode_label"}:
                    # Numeric status codes are metadata, not measurements. Keep
                    # them in raw only: to_samples() would coerce "1" to a sample.
                    if isinstance(val, str) and val.strip():
                        try:
                            float(val)
                        except ValueError:
                            points[metric] = (val, unit)
                    continue
                if isinstance(val, bool) or not isinstance(val, (int, float, str)):
                    continue
                try:
                    value = float(val)
                except (ValueError, OverflowError):
                    continue
                if math.isfinite(value):
                    points[metric] = (value, unit)
                    has_measurement = True

        return TelemetrySnapshot(
            device_sn=self.device_sn,
            points=points,
            freshness_state="LOCAL_REALTIME" if has_measurement else "UNKNOWN",
            raw=raw_data or {},
            online=has_measurement,
        )

    async def discover(self) -> list[dict]:
        """Probe the GoodWe inverter and return discovery info."""
        async with self._lock:
            inverter = await self._get_inverter()
            if inverter is None:
                return []
            try:
                # The library returns None and populates driver attributes.
                await inverter.read_device_info()
                return [{
                    "address": self.address,
                    "port": self.port,
                    "family": inverter.__class__.__name__,
                    "model_name": getattr(inverter, "model_name", "") or "",
                    "serial_number": getattr(inverter, "serial_number", "") or "",
                }]
            except asyncio.CancelledError:
                await self._close_inverter()
                raise
            except Exception as exc:
                logger.warning("GoodWe discovery failed (%s)", type(exc).__name__)
                await self._close_inverter()
                return []

    async def _close_inverter(self) -> None:
        """Release the cached driver's protocol; caller holds the adapter lock."""
        inverter, self._inverter = self._inverter, None
        if inverter is None:
            return
        # Inverter has no close()/socket API in goodwe; its protocol owns the
        # transport and exposes async close() for both UDP and TCP.
        close = getattr(getattr(inverter, "_protocol", None), "close", None)
        if callable(close):
            try:
                result = close()
                if inspect.isawaitable(result):
                    await result
            except Exception as exc:
                logger.warning("GoodWe protocol close failed (%s)", type(exc).__name__)

    async def close(self) -> None:
        """Wait for any active operation, then release the library connection."""
        async with self._lock:
            await self._close_inverter()
