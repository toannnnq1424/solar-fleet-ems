"""Conservative, task-local knowledge of the physical dispatch boundary.

Legacy adapters remain unknown. An adapter may opt in only if it never spawns
background sends, and its transport marks the boundary before network I/O.
This says nothing about acceptance or device success and never authorizes retry.
"""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass


@dataclass
class DispatchAttempt:
    declared: bool = False
    may_have_sent: bool = False

    @property
    def definitely_not_started(self):
        return self.declared and not self.may_have_sent


_attempt: ContextVar[DispatchAttempt | None] = ContextVar('dispatch_attempt', default=None)


@contextmanager
def track_dispatch(attempt):
    token = _attempt.set(attempt)
    try:
        yield
    finally:
        _attempt.reset(token)


def declare_before_dispatch():
    if (attempt := _attempt.get()) is not None:
        attempt.declared = True


def mark_dispatch_started():
    if (attempt := _attempt.get()) is not None:
        attempt.may_have_sent = True  # Monotonic: even later prepare/auth cannot reset this.
