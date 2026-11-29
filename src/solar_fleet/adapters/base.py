from typing import Any, Callable, Protocol

from ..configuration_acquisition import AcquisitionPolicy
from ..control_receipts import CloudOrderReceipt, SynchronousReceipt
from ..domain import Ack, Configuration, Device, OrderResult, VendorCall


class ControlAdapter(Protocol):
    """CloudOrderReceipt admission requires an explicitly reviewed trial mode.

    A producer validates native correlation before recording terminal success;
    the return type alone never enables a legacy command or commissions hardware.
    """

    async def configuration(self, device: Device, *args: Any, **kwargs: Any) -> Configuration: ...
    async def send(self, call: VendorCall, *, before_send: Callable[[], None]) -> Ack | SynchronousReceipt: ...
    async def order(self, order_id: str) -> OrderResult | CloudOrderReceipt: ...
    async def history(self, *args: Any, **kwargs: Any) -> Any: ...
    async def alerts(self, *args: Any, **kwargs: Any) -> Any: ...


class ConfigurationAcquisitionReader(Protocol):
    """Optional reviewed direct-read producer; not implemented by cloud defaults.

    A policy is resolved for the selected binding before and after guarded I/O.
    Its configuration reader must record complete correlated field acquisitions.
    This interface alone grants no write capability or transport acceptance.
    """

    def configuration_acquisition_policy(self, device: Device) -> AcquisitionPolicy: ...
