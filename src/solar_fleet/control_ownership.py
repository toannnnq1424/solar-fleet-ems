"""Session-local tracking of SolarOne's verified control settings."""

import math
from collections import OrderedDict
from dataclasses import dataclass
from datetime import datetime

from .configuration_acquisition import ConfigurationStamp, verified_configuration
from .domain import Configuration, SafetyError

_TRACKING_LIMIT = 50_000


def _scalar(value):
    try:
        return type(value) in (int, float, bool) and math.isfinite(value)
    except OverflowError:
        return False


@dataclass
class _OwnedField:
    value: int | float | bool
    tolerance: float
    generation: float

    def matches(self, observed):
        if isinstance(self.value, bool) or isinstance(observed, bool):
            # SolarOne switch readback accepts the equivalent numeric 0/1.
            return self.value == observed
        return abs(self.value - observed) <= self.tolerance


class ControlOwnership:
    """Compare verified settings within a device binding and a single clock.

    The command engine supplies confirmed readback. This state is diagnostic
    and lasts only for the current engine session.
    """

    def __init__(self):
        self._records: OrderedDict[tuple[str, str, str], _OwnedField] = OrderedDict()
        self._clock_keys: dict[str, tuple[str, object]] = {}

    def clear(self, device_id):
        if self._clock_keys.pop(device_id, None) is not None:
            for key in list(self._records):
                if key[0] == device_id:
                    del self._records[key]

    def confirmed(self, device_id, binding, values, timestamp: datetime | ConfigurationStamp, tolerances=None):
        if isinstance(timestamp, ConfigurationStamp):
            stamp = timestamp
        else:
            if timestamp.tzinfo is None:
                return
            stamp = ConfigurationStamp(timestamp, timestamp.timestamp(), 'DEVICE_CLOCK', 'DEVICE_CLOCK')
        self.clear(device_id)
        self._clock_keys[device_id] = (binding, stamp.clock_key)
        while len(self._clock_keys) > _TRACKING_LIMIT:
            self.clear(next(iter(self._clock_keys)))
        tolerances = tolerances or {}
        for field, value in values.items():
            if _scalar(value):
                self._records[device_id, binding, field] = _OwnedField(
                    value, tolerances.get(field, 0), stamp.generation,
                )
                if len(self._records) > _TRACKING_LIMIT:
                    self._records.popitem(last=False)

    def observe(self, device_id, binding, config: Configuration, now: datetime):
        try:
            stamp = verified_configuration(config, device_id=device_id, binding=binding, now=now)
        except SafetyError:
            return []
        scope = (device_id, binding)
        if self._clock_keys.get(device_id) != (binding, stamp.clock_key):
            return []
        changed = []
        for key, record in self._records.items():
            if key[:2] != scope or stamp.generation <= record.generation:
                continue
            value = config.values.get(key[2])
            if not _scalar(value):
                continue
            record.generation = stamp.generation
            if not record.matches(value):
                changed.append(key)
        for key in changed:
            del self._records[key]
        return [key[2] for key in changed]
