"""Shared conservative call budgets; these are local limits, not vendor quotas."""

import asyncio
import time
from collections import defaultdict, deque
from functools import partial
from math import ceil
from types import SimpleNamespace

from .domain import VendorError


class LocalRateBudgetExhausted(VendorError):
    def __init__(self, retry_after: int):
        super().__init__("local_rate_budget_exhausted")
        self.retry_after = retry_after


class Budgets:
    """Local conservative budgets, NOT claims about vendor quota. Shared across adapters in one controller."""

    def __init__(self, vendor_per_minute=60, account_per_minute=30, device_per_minute=12):
        self.limits = (vendor_per_minute, account_per_minute, device_per_minute)
        if any(n < 1 for n in self.limits):
            raise ValueError("rate limits must be positive")
        self.events = defaultdict(deque)
        self.lock = asyncio.Lock()

    def for_vendor(self, vendor: str):
        return SimpleNamespace(acquire=partial(self.acquire, vendor=vendor))

    async def acquire(self, account: str, devices: list[str], *, vendor: str | None = None):
        keys = [("vendor", self.limits[0]), (f"account:{account}", self.limits[1])]
        keys.extend((f"device:{device}", self.limits[2]) for device in set(devices))
        if vendor is not None:
            keys = [((vendor, key), limit) for key, limit in keys]
        async with self.lock:
            now = time.monotonic()
            available_at = now
            for key, limit in keys:
                queue = self.events[key]
                while queue and queue[0] <= now - 60:
                    queue.popleft()
                if len(queue) >= limit:
                    available_at = max(available_at, queue[0] + 60)
            if available_at > now:
                raise LocalRateBudgetExhausted(ceil(available_at - now))
            for key, _ in keys:
                self.events[key].append(now)
