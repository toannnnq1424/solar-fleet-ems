"""Task-local authority at I/O boundaries; never store guards on adapters."""

from contextvars import ContextVar
from typing import Awaitable, Callable, TypeVar

_guards: ContextVar[tuple[Callable[[], None], ...]] = ContextVar("transport_guards", default=())
T = TypeVar("T")


def check_transport_guard() -> None:
    for guard in _guards.get():
        guard()


async def guarded_call(guard: Callable[[], None], call: Callable[..., Awaitable[T]], *args, **kwargs) -> T:
    """Compose nested authority and always restore context, including cancellation."""
    token = _guards.set((*_guards.get(), guard))
    try:
        check_transport_guard()
        result = await call(*args, **kwargs)
        check_transport_guard()
        return result
    finally:
        _guards.reset(token)


# Existing readers keep their public API; both use the same task-local guard.
guarded_read = guarded_call
