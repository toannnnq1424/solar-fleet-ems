"""Collector scheduling contracts only; no live account, device or UI acceptance."""

from datetime import timedelta

import pytest
from cryptography.fernet import Fernet
from test_controller import SimulatedDiscovery

from solar_fleet.controller import Controller
from solar_fleet.domain import utcnow
from solar_fleet.integration import StationReport
from solar_fleet.security import Vault


class CollectionTransport(SimulatedDiscovery):
    per_poll = 5

    def __init__(self, count=10):
        self.count = count
        self.requests = []

    async def devices(self, station):
        row = (await super().devices(station))[0]
        return [row | {"deviceSn": f"TEST-COLLECTION-{n}"} for n in range(self.count)]

    async def latest(self, serials):
        self.requests.append(list(serials))
        row = (await super().latest(serials))[0]
        return [row | {"deviceSn": serial} for serial in serials]

    async def close(self):
        pass


async def test_station_power_covers_sites_outside_device_batch_without_expanding_history(store):
    class StationPowerTransport(CollectionTransport):
        per_poll = 1
        stations_read = []
        histories_read = []

        async def stations(self):
            return [{"id": n, "name": f"TEST-{n}", "regionTimezone": "Asia/Bangkok"} for n in range(1, 5)]

        async def devices(self, station):
            row = (await super().devices(station))[0]
            return [row | {"deviceSn": f"TEST-INV-{station}"}]

        async def station_power_report(self, station_id):
            self.stations_read.append(station_id)
            return StationReport(station_id=station_id, source_clock=utcnow().isoformat(), power={"pv_w": 0})

        async def station_report(self, station_id, *, current=None):
            assert current is not None and current.station_id == station_id
            self.histories_read.append(station_id)
            return current

    config = {"id": "rotation", "vendor": "Deye", "enabled": True, "region": "eu"}
    store.put("integration", config["id"], config)
    store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = StationPowerTransport()
    ctl.adapters[config["id"]] = adapter
    try:
        await ctl.discover(config, adapter)
        result = await collect(ctl)
        assert result["station_power_received"] == 4 and result["requested"] == 1
        assert sorted(adapter.stations_read) == ["1", "2", "3", "4"]
        assert len(adapter.histories_read) == 1
        for site in store.list("site"):
            power = ctl.reported_station_power(site["id"])
            assert power["power"] == {"pv_w": 0} and power["measurement_fresh"]
        assert store.db.execute("SELECT count(*) FROM entities WHERE kind='station_power'").fetchone()[0] == 0
        store.put("integration", config["id"], config | {"credential_revision": 1})
        assert all(ctl.reported_station_power(site["id"]) is None for site in store.list("site"))
    finally:
        await ctl.close()


async def collect(ctl, preferred=None):
    # Advance the isolated collector fixture to another due cycle. No vendor
    # quota or production state is touched by this test-only transport.
    status = ctl.store.get("integration_state", "rotation") or {}
    ctl.store.put("integration_state", "rotation", status | {
        "last_attempt": (utcnow() - timedelta(hours=2)).isoformat(),
    })
    ctl.last_poll = 0
    result = await ctl.poll(preferred_device_id=preferred)
    assert result[0]["state"] in {"CONNECTED", "PILOT_CAPACITY_EXCEEDED"}, result
    return result[0]


async def test_rotating_coverage_distinguishes_empty_responses_and_cache_expiry(store, monkeypatch):
    config = {"id": "rotation", "vendor": "Deye", "enabled": True, "region": "eu"}
    store.put("integration", config["id"], config)
    store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    now = 0
    monkeypatch.setattr(store.display_cache, "clock", lambda: now)
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = CollectionTransport()
    latest = adapter.latest
    empty_serials = set()

    async def mixed_rows(serials):
        rows = await latest(serials)
        for row in rows:
            if row["deviceSn"] in empty_serials:
                row["dataList"] = []
            else:
                row["dataList"] = [{"key": "sim-PV", "value": 0, "unit": "kW"}]
        return rows

    adapter.latest = mixed_rows
    ctl.adapters[config["id"]] = adapter
    try:
        await ctl.discover(config, adapter)
        devices = ctl.devices()
        empty_serials.update(device.vendor_id for device in devices[-3:])
        empty = devices[-1]
        result = await collect(ctl)
        assert (result["batch_limit"], result["requested"], result["received"]) == (5, 5, 5)
        assert ctl.collection_coverage(config["id"])["received"] == 5
        now = 60
        result = await collect(ctl, empty.id)
        assert result["target_read"] == "NO_VALUES"
        assert "target_read" not in store.get("integration_state", config["id"])
        assert ctl.collection_coverage(config["id"]) == {"eligible": 10, "received": 10, "with_values": 7}
        assert ctl.collection_coverage(config["id"], [empty]) == {"eligible": 1, "received": 1, "with_values": 0}
        assert ctl.collection_receipt(empty)["has_values"] is False
        assert ctl.latest(empty)["samples"] == []
        await ctl.discover(config, adapter)
        assert ctl.collection_coverage(config["id"]) == {"eligible": 10, "received": 10, "with_values": 7}
        now = store.display_cache.ttl
        assert ctl.collection_coverage(config["id"])["received"] == 5
        store.put("integration", config["id"], config | {"credential_revision": 2})
        assert ctl.collection_coverage(config["id"])["received"] == 0
    finally:
        await ctl.close()


@pytest.mark.parametrize("batch", [1, 2, 5, 10])
async def test_repeated_target_refresh_cannot_starve_other_devices(store, batch):
    config = {"id": "rotation", "vendor": "Deye", "enabled": True, "region": "eu"}
    store.put("integration", config["id"], config)
    store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = CollectionTransport()
    adapter.per_poll = batch
    ctl.adapters[config["id"]] = adapter
    try:
        await ctl.discover(config, adapter)
        devices = ctl.devices()
        preferred = devices[-1]
        # At least every other slot stays available to the rotation even in a
        # one-slot policy. Two full rotations fit in this bounded window.
        for _ in range(4 * len(devices)):
            await collect(ctl, preferred.id)
        assert all(0 < len(call) <= batch and len(set(call)) == len(call) for call in adapter.requests)
        for device in devices:
            assert sum(device.vendor_id in call for call in adapter.requests) >= 2
        assert store.db.execute("SELECT COUNT(*) FROM samples").fetchone()[0] == 0
        assert store.db.execute("SELECT COUNT(*) FROM entities WHERE kind='latest'").fetchone()[0] == 0
        assert not store.commands()
    finally:
        await ctl.close()


@pytest.mark.parametrize("batch", [1, 2, 5])
async def test_displaced_target_is_next_in_rotation_and_normal_reads_resume(store, batch):
    config = {"id": "rotation", "vendor": "Deye", "enabled": True, "region": "eu"}
    store.put("integration", config["id"], config)
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = CollectionTransport()
    adapter.per_poll = batch
    ctl.adapters[config["id"]] = adapter
    try:
        await ctl.discover(config, adapter)
        devices = ctl.devices()
        await collect(ctl, devices[-1].id)
        assert adapter.requests[0] == [devices[-1].vendor_id, *[d.vendor_id for d in devices[:batch - 1]]]
        await collect(ctl)
        assert adapter.requests[1] == [d.vendor_id for d in devices[batch - 1:2 * batch - 1]]
        assert store.get("poll_cursor", config["id"])["priority_deferred"] is False
    finally:
        await ctl.close()


async def test_failed_prioritized_read_does_not_advance_rotation(store):
    from solar_fleet.domain import VendorError

    config = {"id": "rotation", "vendor": "Deye", "enabled": True, "region": "eu"}
    store.put("integration", config["id"], config)
    ctl = Controller(store, Vault(store, Fernet.generate_key()))
    adapter = CollectionTransport()
    ctl.adapters[config["id"]] = adapter
    try:
        await ctl.discover(config, adapter)
        devices = ctl.devices()
        before = {"offset": 3, "priority_deferred": False}
        store.put("poll_cursor", config["id"], before)
        latest = adapter.latest

        async def failed(serials):
            raise VendorError("vendor_network_outcome_unknown")

        adapter.latest = failed
        await ctl.poll(preferred_device_id=devices[0].id)
        assert store.get("integration_state", config["id"])["state"] == "ERROR"
        assert store.get("poll_cursor", config["id"]) == before
        assert store.list("latest") == []
        adapter.latest = latest
        await collect(ctl, devices[0].id)
        assert adapter.requests == [[devices[0].vendor_id, *[d.vendor_id for d in devices[3:7]]]]
    finally:
        await ctl.close()
