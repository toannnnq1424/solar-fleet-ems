"""One guarded configuration read; never retry by downgrading its call shape."""

from inspect import signature
from typing import Callable

from .adapters.base import ControlAdapter
from .configuration_acquisition import acquisition_scope, finish_acquisition
from .domain import Configuration, Device, SafetyError
from .transport_guard import guarded_read


async def read_configuration(
    guard: Callable[[], None], adapter: ControlAdapter, device: Device, *, dynamic_read: bool = True,
) -> Configuration:
    """Support legacy readers before I/O, not by catching an executed read.

    Legacy adapters still have to supply independent freshness evidence. A
    reader that accepts dynamic_read must never fall back to its cached default
    after a transport/parser/authority failure. Opaque signatures fail closed.
    """
    guard()
    reader = adapter.configuration
    try:
        parameters = signature(reader)
        kwargs = {"dynamic_read": dynamic_read}
        try:
            parameters.bind(device, **kwargs)
        except TypeError:
            # A positional-only/otherwise invalid dynamic contract is not a
            # legacy reader. Do not drop an explicitly declared read mode.
            if "dynamic_read" in parameters.parameters:
                raise
            parameters.bind(device)
            kwargs = {}
    except (TypeError, ValueError):
        raise SafetyError("configuration_reader_contract_invalid") from None
    try:
        with acquisition_scope(adapter, device, dynamic_read) as scope:
            result = await guarded_read(guard, reader, device, **kwargs)
            if not isinstance(result, Configuration):
                raise SafetyError("configuration_reader_contract_invalid")
            finish_acquisition(scope, result, adapter, device)
            return result
    except TypeError:
        # Exception messages can contain response data; never expose them.
        raise SafetyError("configuration_read_failed") from None
