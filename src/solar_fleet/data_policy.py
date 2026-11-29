"""Vendor-neutral retention policy and bounded, process-local display snapshots.

This cache never upgrades telemetry quality or renews a source timestamp. Legacy
embedded stores keep their archival contract; CLI-created installations explicitly
select vendor-on-demand. A policy change is not implicit deletion permission.
"""
import time
from collections import OrderedDict

from .domain import SafetyError

VENDOR_ON_DEMAND = "VENDOR_ON_DEMAND"
LOCAL_ARCHIVE = "LOCAL_ARCHIVE"
VOLATILE_KINDS = frozenset({"latest", "station_report", "station_power", "agent_latest", "report_archive"})
CACHE_BYTES = 16 * 1024 * 1024
CACHE_ENTRIES = 256
CACHE_TTL = 600


def history_enabled(store):
    row = store.db.execute("SELECT body FROM entities WHERE kind='data_policy' AND id='global'").fetchone()
    if row is None:
        return True
    import json
    mode = json.loads(row[0]).get("mode")
    if mode not in (VENDOR_ON_DEMAND, LOCAL_ARCHIVE):
        raise SafetyError("data_policy_invalid")
    return mode == LOCAL_ARCHIVE


def policy_status(store):
    return {"mode": LOCAL_ARCHIVE if store.history_enabled else VENDOR_ON_DEMAND,
            "persistent_history": store.history_enabled,
            "cache": {"max_bytes": CACHE_BYTES, "max_entries": CACHE_ENTRIES,
                      "ttl_seconds": CACHE_TTL}}


class DisplayCache:
    """Immutable JSON entries, insertion-order eviction, TTL not extended by reads.

    Access is under Store.lock. A bounded epoch fences volatile object revisions;
    no unbounded tombstone map is retained. Snapshot copies share immutable strings
    so SQLite savepoint rollback can restore RAM and SQL as one synchronous unit.
    """
    def __init__(self, *, max_bytes=CACHE_BYTES, max_entries=CACHE_ENTRIES, ttl=CACHE_TTL, clock=None):
        self.max_bytes, self.max_entries, self.ttl = max_bytes, max_entries, ttl
        self.clock = clock or time.monotonic
        self.rows = OrderedDict()
        self.used_bytes = 0
        self.epoch = 0

    def snapshot(self):
        return self.rows.copy(), self.used_bytes, self.epoch

    def restore(self, snapshot):
        self.rows, self.used_bytes, self.epoch = snapshot

    def expire(self):
        now = self.clock()
        while self.rows:
            expiry, _, size = next(iter(self.rows.values()))
            if expiry > now:
                break
            self.rows.popitem(last=False)
            self.used_bytes -= size
            self.epoch += 1

    def put(self, key, body):
        self.expire()
        previous = self.rows.pop(key, None)
        if previous:
            self.used_bytes -= previous[2]
        self.epoch += 1
        size = len(body.encode()) + sum(len(k.encode()) for k in key)
        if size > self.max_bytes:
            return  # Oversize snapshots are unavailable, never spilled to disk.
        while self.rows and (self.used_bytes + size > self.max_bytes or len(self.rows) >= self.max_entries):
            _, (_, _, removed) = self.rows.popitem(last=False)
            self.used_bytes -= removed
        self.rows[key] = (self.clock() + self.ttl, body, size)
        self.used_bytes += size

    def get(self, key):
        self.expire()
        row = self.rows.get(key)
        return row[1] if row else None
