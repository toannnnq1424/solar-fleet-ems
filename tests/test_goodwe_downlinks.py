"""Explicit synthetic DONGLE downlinks, no account, hardware or inferred parents."""

import asyncio
import copy

import httpx
import pytest
from test_goodwe_plus import CONFIG, CREDENTIALS, DEVICES, envelope, reply

from solar_fleet.adapters.goodwe_downlinks import EVIDENCE, downlinks, path
from solar_fleet.adapters.goodwe_plus import LOGIN, GoodWePlus
from solar_fleet.domain import VendorError


def report():
    return {
        "data": [
            {
                "type": "INVERTER",
                "children": [{"sn": "fixture-inverter", "name": "PRIVATE-ALIAS", "type": "INVERTER"}],
            },
            {"type": "SMART_METER", "children": [{"sn": "meter-unrelated-name", "type": "SMART_METER"}]},
        ],
        "total": 2,
    }


def inventory(kind="DONGLE"):
    return {
        "deviceDetailList": [
            {"deviceType": kind, "statusDetailList": [{"detailMap": {"gateway-a": {"sn": "gateway-a"}}}]},
            {
                "deviceType": "INVERTER",
                "statusDetailList": [{"detailMap": {"fixture-inverter": {"sn": "fixture-inverter"}}}],
            },
        ]
    }


def test_group_containers_are_not_devices_and_private_fields_are_dropped():
    source = report()
    before = copy.deepcopy(source)
    rows = downlinks(source)
    assert rows == [
        {"sn": "fixture-inverter", "type": "INVERTER", "relatedDevices": []},
        {"sn": "meter-unrelated-name", "type": "SMART_METER", "relatedDevices": []},
    ]
    assert source == before and "PRIVATE" not in repr(rows)
    assert downlinks({"data": [], "total": 0}) == []


@pytest.mark.parametrize(
    "payload",
    [
        None,
        [],
        {},
        {"data": None},
        {"data": {}},
        {"data": [{"type": "INVERTER"}]},
        {"data": [{"type": 1, "children": []}]},
        {"data": [{"type": "INVERTER", "children": [{"sn": "a"}]}]},
        {"data": [{"type": "INVERTER", "children": [{"sn": "a", "type": "INVERTER", "children": None}]}]},
        {
            "data": [
                {
                    "type": "INVERTER",
                    "children": [{"sn": "a", "type": "INVERTER"}, {"sn": "a", "type": "INVERTER"}],
                }
            ]
        },
        {"data": [{"type": "INVERTER", "children": []}] * 21},
    ],
)
def test_malformed_duplicate_or_unbounded_tree_never_infers_child_type(payload):
    with pytest.raises(VendorError, match="relationship_invalid"):
        downlinks(payload)


def test_depth_and_count_are_bounded():
    node = {"sn": "deep-0", "type": "INVERTER"}
    for i in range(1, 6):
        node = {"sn": f"deep-{i}", "type": "INVERTER", "children": [node]}
    with pytest.raises(VendorError):
        downlinks({"data": [{"type": "INVERTER", "children": [node]}]})
    with pytest.raises(VendorError):
        downlinks(
            {
                "data": [
                    {
                        "type": "INVERTER",
                        "children": [{"sn": f"child-{i}", "type": "INVERTER"} for i in range(201)],
                    }
                ]
            }
        )


async def test_existing_discovery_emits_dongle_parent_and_preserves_battery_port():
    seen = []

    def handler(req):
        seen.append(req.url.path)
        if req.url.path == DEVICES:
            return envelope(inventory())
        if req.url.path.endswith("/relatedDevices"):
            return envelope(
                [
                    {
                        "sn": "bank-a",
                        "type": "BATTERY_BANK",
                        "relatedDevices": [{"sn": "port-a", "type": "BAT_SYS", "no": 1}],
                    }
                ]
            )
        if "/downlinked/" in req.url.path:
            payload = report()
            payload["data"][0]["children"][0]["children"] = [
                {"sn": "bank-a", "type": "BATTERY_BANK", "children": [{"sn": "port-a", "type": "BAT_SYS"}]}
            ]
            return envelope(payload)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        rows = {row["deviceSn"]: row for row in await adapter.devices("fixture-plant")}
        assert set(rows) == {"gateway-a", "fixture-inverter", "bank-a", "port-a", "meter-unrelated-name"}
        assert rows["fixture-inverter"]["reportedRelationship"] == {
            "parent_serial": "gateway-a",
            "port": None,
            "evidence_ids": [EVIDENCE],
        }
        assert rows["meter-unrelated-name"]["reportedRelationship"]["parent_serial"] == "gateway-a"
        assert rows["bank-a"]["reportedRelationship"]["parent_serial"] == "fixture-inverter"
        assert rows["port-a"]["reportedRelationship"]["port"] == "1"
        assert "reportedRelationship" not in rows["gateway-a"]
        assert "PRIVATE" not in repr(rows["fixture-inverter"]["reportedRelationship"])
        assert seen.count(path("gateway-a", "fixture-plant")) == 1
        assert not any("remote/set" in url for url in seen)


@pytest.mark.parametrize("kind", ["DATA_LOGGER", "LOGGER", "INVERTER"])
async def test_only_explicit_official_dongle_type_uses_downlinked_endpoint(kind):
    seen = []

    def handler(req):
        seen.append(req.url.path)
        if req.url.path == DEVICES:
            return envelope(inventory(kind))
        if req.url.path.endswith("/relatedDevices"):
            return envelope([])
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        rows = await adapter.devices("fixture-plant")
        assert len(rows) == 2 and not any("/downlinked/" in url for url in seen)
        assert not any("reportedRelationship" in row for row in rows)


@pytest.mark.parametrize("case", ["other-parent", "self", "cycle", "foreign-type", "malformed"])
async def test_downlink_failure_restores_previous_route_map_atomically(case):
    def handler(req):
        if req.url.path == DEVICES:
            return envelope(inventory())
        if req.url.path.endswith("/relatedDevices"):
            return envelope([{"sn": "bank-a", "type": "BATTERY_BANK"}])
        if "/downlinked/" in req.url.path:
            data = report()
            if case == "other-parent":
                data["data"][0]["children"].append({"sn": "bank-a", "type": "BATTERY_BANK"})
            elif case == "self":
                data["data"][0]["children"].append({"sn": "gateway-a", "type": "DONGLE"})
            elif case == "cycle":
                data["data"][0]["children"][0]["children"] = [{"sn": "gateway-a", "type": "DONGLE"}]
            elif case == "foreign-type":
                data["data"][0]["children"][0]["type"] = "BAT_SYS"
            else:
                data = {"data": None}
            return envelope(data)
        return reply(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        original = adapter.device_routes
        with pytest.raises(VendorError):
            await adapter.devices("fixture-plant")
        assert adapter.device_routes is original and adapter.device_routes == {}


@pytest.mark.parametrize("case", ["wrong-type", "unknown", "foreign-site", "body", "params"])
async def test_downlinked_read_rejects_unbound_paths_before_network(case):
    seen = []
    adapter = GoodWePlus(
        CONFIG,
        CREDENTIALS,
        client=httpx.AsyncClient(transport=httpx.MockTransport(lambda req: seen.append(req) or reply(req))),
    )
    adapter.plant_ids = {"fixture-plant"}
    adapter.device_routes = {"gateway-a": ("fixture-plant", "DONGLE")}
    if case == "wrong-type":
        adapter.device_routes["gateway-a"] = ("fixture-plant", "DATA_LOGGER")
    if case == "foreign-site":
        adapter.plant_ids.clear()
    kwargs = {"body": {}} if case == "body" else {"params": {}} if case == "params" else {}
    try:
        with pytest.raises(VendorError):
            await adapter.read(
                path("unknown" if case == "unknown" else "gateway-a", "fixture-plant"), **kwargs
            )
        assert seen == []
    finally:
        await adapter.close()


async def test_downlink_read_rechecks_route_after_auth_await():
    entered, release = asyncio.Event(), asyncio.Event()
    seen = []

    async def handler(req):
        seen.append(req.url.path)
        if req.url.path == LOGIN:
            entered.set()
            await release.wait()
        return envelope(report()) if "/downlinked/" in req.url.path else reply(req)

    adapter = GoodWePlus(
        CONFIG, CREDENTIALS, client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    adapter.plant_ids = {"fixture-plant"}
    adapter.device_routes = {"gateway-a": ("fixture-plant", "DONGLE")}
    task = asyncio.create_task(adapter.read(path("gateway-a", "fixture-plant")))
    try:
        await entered.wait()
        adapter.device_routes = dict(adapter.device_routes)  # ABA replacement invalidates captured inventory.
        release.set()
        with pytest.raises(VendorError):
            await task
        assert seen == [LOGIN]
    finally:
        release.set()
        if not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        await adapter.close()
