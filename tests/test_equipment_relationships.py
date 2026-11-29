"""Explicit discovery associations and independent child receipts; synthetic only."""

import copy
from datetime import timedelta

import httpx
import pytest
from test_goodwe_connection import BODY, transport
from test_goodwe_plus import CONFIG, CREDENTIALS, DEVICES, envelope, reply
from test_workspaces import PASSWORD, login
from test_workspaces import local as local

from solar_fleet.adapters.goodwe_plus import GoodWePlus, device_report
from solar_fleet.controller import entity_id
from solar_fleet.domain import Role, SafetyError, VendorError, utcnow
from solar_fleet.security import create_user


def handler(existing=False, shared=False, nested=False, distinct=False):
    def response(req):
        if req.url.path == DEVICES:
            groups = [
                {
                    "deviceType": "INVERTER",
                    "statusDetailList": [{"detailMap": {sn: {"sn": sn} for sn in ("parent-a", "parent-b")}}],
                }
            ]
            if existing:
                groups.append(
                    {
                        "deviceType": "BAT_SYS",
                        "statusDetailList": [{"detailMap": {"battery-z": {"sn": "battery-z"}}}],
                    }
                )
            return envelope({"deviceDetailList": groups})
        if req.url.path.endswith("/relatedDevices"):
            first = "parent-a" in req.url.path
            if first and nested:
                return envelope(
                    [
                        {
                            "sn": "battery-z",
                            "type": "BATTERY_BANK",
                            "relatedDevices": [
                                {"sn": "battery-port-two", "type": "BAT_SYS", "no": 2},
                                {"sn": "battery-port-one", "type": "BAT_SYS", "no": 1},
                            ],
                        }
                    ]
                )
            return envelope(
                [
                    {
                        "sn": "battery-z" if first or shared else "battery-a",
                        "type": "BAT_SYS",
                        "no": "02" if first else 1,
                        "soc": 999,
                        "pbat": "PRIVATE_CANARY",
                        "untrusted": "PRIVATE_CANARY",
                    }
                ]
            )
        if req.url.path.endswith("/telemetry"):
            child = "battery-" in req.url.path
            soc, power = (0, 0) if "battery-z" in req.url.path else (75, -1.23)
            if distinct and "battery-port-one" in req.url.path:
                soc, power = 0, 0
            elif distinct and "battery-port-two" in req.url.path:
                soc, power = 81, -2.55
            return envelope(
                [
                    {
                        "code": "battery" if child else "ac",
                        "factors": [
                            {"code": "soc", "data": soc, "unit": "%"},
                            {"code": "pBat", "data": power, "unit": "kW"},
                            {"code": "pAc", "data": 99, "unit": "kW"},
                        ],
                    }
                ]
            )
        return reply(req)

    return response


def setup(local, monkeypatch, **options):
    client, ctl = local
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    headers = login(local)
    calls, _ = transport(monkeypatch, ctl, handler(**options))
    iid = client.post("/api/connections/goodwe", json=BODY, headers=headers).json()["id"]
    assert client.post("/api/sync", headers=headers, json={}).status_code == 200
    devices = {d.vendor_id: d for d in ctl.devices() if d.integration_id == iid}
    return client, ctl, headers, iid, devices, calls


@pytest.mark.parametrize("existing", [False, True])
def test_explicit_links_survive_existing_inventory_without_storing_related_telemetry(
    local, monkeypatch, existing
):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch, existing=existing)
    count = len(calls)
    for parent, child, soc, power, port in [
        ("parent-a", "battery-z", 0, 0, "2"),
        ("parent-b", "battery-a", 75, -1.23, "1"),
    ]:
        data = client.get("/api/devices/" + devices[parent].id).json()["related_equipment"]
        assert data["quality"] == "VENDOR_REPORTED" and data["control_eligible"] is False
        assert len(data["children"]) == 1
        row = data["children"][0]
        assert row["id"] == devices[child].id and row["port"] == port
        assert row["reading"]["soc_pct"] == soc and row["reading"]["power_kw"] == power
        assert row["reading"]["power_kw"] != 99
        child_report = client.get("/api/devices/" + devices[child].id).json()["latest"]["reported"]
        assert child_report["ac_kw"] is None and child_report["pv_dc_kw"] is None
        assert "context" not in row and "samples" not in row
    assert len(calls) == count and not ctl.store.commands()
    assert "PRIVATE_CANARY" not in str(ctl.store.list("device"))
    assert "PRIVATE_CANARY" not in str(ctl.store.list("equipment_relationship"))
    assert ctl.store.db.execute("SELECT count(*) FROM samples").fetchone()[0] == 0
    assert ctl.store.db.execute("SELECT count(*) FROM entities WHERE kind='latest'").fetchone()[0] == 0


def test_child_receipt_and_zero_do_not_inherit_parent_clock_or_totals(local, monkeypatch):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    parent, child = devices["parent-a"], devices["battery-z"]
    row = ctl.store.get("latest", parent.id)
    ctl.store.put("latest", parent.id, {**row, "received_at": (utcnow() - timedelta(hours=1)).isoformat()})
    result = client.get("/api/devices/" + parent.id).json()
    assert result["latest"]["receipt_expired"] is True
    own = result["related_equipment"]["children"][0]["reading"]
    assert own["soc_pct"] == 0 and own["power_kw"] == 0 and own["receipt_expired"] is False
    received = own["received_at"]
    later = client.get("/api/devices/" + parent.id).json()["related_equipment"]["children"][0]["reading"]
    assert later["received_at"] == received
    source = ctl.store.get("latest", child.id)
    ctl.store.put("latest", child.id, {**source, "received_at": (utcnow() - timedelta(hours=1)).isoformat()})
    assert (
        client.get("/api/devices/" + parent.id).json()["related_equipment"]["children"][0]["reading"][
            "receipt_expired"
        ]
        is True
    )


@pytest.mark.parametrize("change", ["binding", "credentials_aba", "identity", "missing", "cold_adapter"])
def test_changed_source_context_hides_association(local, monkeypatch, change):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    parent, child = devices["parent-a"], devices["battery-z"]
    if change == "binding":
        key = entity_id(iid, "binding", child.vendor_id)
        row = ctl.store.get("binding", key)
        ctl.store.put("binding", key, {**row, "telemetry_enabled": False})
        ctl.store.put("binding", key, row)
    elif change == "credentials_aba":
        row = ctl.store.get("integration", iid)
        ctl.store.put("integration", iid, {**row, "credential_revision": "OTHER"})
        ctl.store.put("integration", iid, row)
    elif change == "cold_adapter":
        ctl.adapters[iid].inventory_ready = False
    else:
        row = ctl.store.get("device", child.id)
        if change == "identity":
            row["identity"]["model"] = "DIFFERENT"
        else:
            row["metadata"]["discovery_missing"] = True
        ctl.store.put("device", child.id, row)
    assert client.get("/api/devices/" + parent.id).json()["related_equipment"]["children"] == []


def inventory(ctl, iid):
    devices = [d for d in ctl.devices() if d.integration_id == iid]
    site = ctl.store.get("site", devices[0].site_id)
    return [
        (
            {"id": site["vendor_id"], "name": site["name"]},
            [copy.deepcopy(d.metadata["discovery"]) for d in devices],
        )
    ]


def test_disappearing_relationship_is_retired_atomically_and_cannot_return_from_old_receipt(
    local, monkeypatch
):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    data = inventory(ctl, iid)
    for row in data[0][1]:
        row.pop("reportedRelationship", None)
    with ctl.store.transaction():
        ctl._persist_discovery(ctl.store.get("integration", iid), data)
    assert client.get("/api/devices/" + devices["parent-a"].id).json()["related_equipment"]["children"] == []
    assert all(row["active"] is False for row in ctl.store.list("equipment_relationship"))


@pytest.mark.parametrize("case", ["cycle", "foreign_parent"])
def test_bad_relation_rolls_back_whole_discovery(local, monkeypatch, case):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    before = {kind: ctl.store.list(kind) for kind in ("site", "device", "binding", "equipment_relationship")}
    data = inventory(ctl, iid)
    for row in data[0][1]:
        if row["deviceSn"] == "parent-a":
            row["reportedRelationship"] = {"parent_serial": "battery-z" if case == "cycle" else "OTHER_SITE"}
    with pytest.raises(SafetyError, match="vendor_relationship_invalid"), ctl.store.transaction():
        ctl._persist_discovery(ctl.store.get("integration", iid), data)
    assert before == {kind: ctl.store.list(kind) for kind in before}


def test_poll_clock_updates_keep_links_and_scope_never_exposes_foreign_child(local, monkeypatch):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    child, parent = devices["battery-z"], devices["parent-a"]
    row = ctl.store.get("device", child.id)
    ctl.store.put("device", child.id, {**row, "last_seen": utcnow().isoformat()})
    assert len(client.get("/api/devices/" + parent.id).json()["related_equipment"]["children"]) == 1
    create_user(ctl.store, "relation-viewer", PASSWORD, Role.VIEWER, [parent.site_id])
    login(local, "relation-viewer")
    assert client.get("/api/devices/" + parent.id).status_code == 200
    assert client.get("/api/devices/other-device").status_code == 403
    relation = ctl.store.get("equipment_relationship", child.id)
    ctl.store.put("equipment_relationship", child.id, {**relation, "id": "other-device"})
    assert client.get("/api/devices/" + parent.id).json()["related_equipment"]["children"] == []


@pytest.mark.parametrize(
    "soc,unit,power,punit,expected",
    [
        (0, "%", 0, "kW", (0, 0)),
        (101, "%", 3, "kW", (None, 3)),
        ("NaN", "%", True, "kW", (None, None)),
        (20, "ratio", 1000, "W", (None, None)),
        (None, "%", -2.4, "kW", (None, -2.4)),
    ],
)
def test_battery_values_require_exact_units_unique_keys_and_finite_data(soc, unit, power, punit, expected):
    points = [
        {"key": "telemetry:bat:soc", "value": soc, "unit": unit},
        {"key": "telemetry:bat:pBat", "value": power, "unit": punit},
    ]
    report = device_report("synthetic-battery", points, [], counters_available=False)
    assert (report.battery_soc_pct, report.battery_power_kw) == expected
    assert report.ac_kw is None and not report.periods
    report = device_report("synthetic-battery", points + points, [], counters_available=False)
    assert report.battery_soc_pct is None and report.battery_power_kw is None


@pytest.mark.parametrize("case", ["shared", "duplicate_port", "self", "cycle", "nested"])
async def test_adapter_rejects_ambiguous_parent_ports_and_bounds_nested_discovery(case):
    base = handler(shared=case == "shared")

    def response(req):
        if req.url.path.endswith("/relatedDevices") and "parent-a" in req.url.path:
            if case == "duplicate_port":
                return envelope(
                    [{"sn": "x", "type": "BAT_SYS", "no": 1}, {"sn": "y", "type": "BAT_SYS", "no": "01"}]
                )
            if case == "self":
                return envelope([{"sn": "parent-a", "type": "INVERTER"}])
            if case == "cycle":
                return envelope(
                    [
                        {
                            "sn": "x",
                            "type": "BAT_SYS",
                            "relatedDevices": [{"sn": "parent-a", "type": "INVERTER"}],
                        }
                    ]
                )
            if case == "nested":
                root = {"sn": "x0", "type": "BAT_SYS"}
                cursor = root
                for i in range(1, 6):
                    child = {"sn": f"x{i}", "type": "BATTERY_RACK"}
                    cursor["relatedDevices"] = [child]
                    cursor = child
                return envelope([root])
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        with pytest.raises(VendorError, match="vendor_relationship_invalid"):
            await adapter.devices("fixture-plant")
        assert adapter.device_routes == {} and adapter.inventory_ready is False


async def test_nested_relationships_use_explicit_parent_and_port_without_sn_arithmetic():
    base = handler()

    def response(req):
        if req.url.path.endswith("/relatedDevices") and "parent-a" in req.url.path:
            return envelope(
                [
                    {
                        "sn": "unrelated-looking-bank",
                        "type": "BATTERY_BANK",
                        "relatedDevices": [
                            {"sn": "first-rack", "type": "BAT_SYS", "no": 2, "relatedDevices": None},
                            {"sn": "second-rack", "type": "BAT_SYS", "no": 1},
                        ],
                    }
                ]
            )
        return base(req)

    async with httpx.AsyncClient(transport=httpx.MockTransport(response)) as client:
        adapter = GoodWePlus(CONFIG, CREDENTIALS, client=client)
        await adapter.stations()
        rows = {r["deviceSn"]: r for r in await adapter.devices("fixture-plant")}
        assert rows["unrelated-looking-bank"]["reportedRelationship"]["parent_serial"] == "parent-a"
        assert rows["first-rack"]["reportedRelationship"]["parent_serial"] == "unrelated-looking-bank"
        assert rows["first-rack"]["reportedRelationship"]["port"] == "2"
        assert rows["second-rack"]["reportedRelationship"]["port"] == "1"


def test_device_api_keeps_nested_bank_and_port_context_and_revalidates_each_descendant(local, monkeypatch):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch, nested=True)
    path = "/api/devices/" + devices["parent-a"].id
    bank = client.get(path).json()["related_equipment"]["children"][0]
    assert bank["id"] == devices["battery-z"].id and bank["type"] == "BATTERY_BANK"
    assert {r["id"] for r in bank["children"]} == {
        devices["battery-port-one"].id,
        devices["battery-port-two"].id,
    }
    assert all(
        row["parent_id"] == bank["id"] and row["site_id"] == bank["site_id"] for row in bank["children"]
    )
    key = entity_id(iid, "binding", "battery-port-one")
    binding = ctl.store.get("binding", key)
    ctl.store.put("binding", key, {**binding, "telemetry_enabled": False})
    updated = client.get(path).json()["related_equipment"]["children"][0]
    assert [row["id"] for row in updated["children"]] == [devices["battery-port-two"].id]
    assert not ctl.store.commands()


def test_corrupt_persisted_child_identifier_does_not_crash_or_expose_payload(local, monkeypatch):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch)
    key = devices["battery-z"].id
    row = ctl.store.get("equipment_relationship", key)
    ctl.store.put("equipment_relationship", key, {**row, "id": {"PRIVATE_CANARY": 1}})
    result = client.get("/api/devices/" + devices["parent-a"].id)
    assert result.status_code == 200 and result.json()["related_equipment"]["children"] == []
    assert "PRIVATE_CANARY" not in result.text


def test_battery_ports_keep_independent_readings_and_scoped_links_in_shared_catalogues(local, monkeypatch):
    client, ctl, headers, iid, devices, calls = setup(local, monkeypatch, nested=True, distinct=True)
    site = devices['parent-a'].site_id
    count = len(calls)
    paths = ['/api/fleet', '/api/fleet/devices-overview',
             f'/api/sites/{site}/overview-summary', f'/api/sites/{site}/topology-detail']
    projections = []
    for path in paths:
        response = client.get(path)
        assert response.status_code == 200, response.text
        body = response.json()
        rows = body.get('devices', body.get('nodes', body.get('equipment', {}).get('items', [])))
        projections.append({row['id']: row.get('reported_relationship') for row in rows})
    bank = devices['battery-z'].id
    for rows in projections:
        assert rows[bank] == {'parent_id': devices['parent-a'].id, 'port': None,
                              'quality': 'VENDOR_REPORTED', 'control_eligible': False}
        for serial, port in [('battery-port-one', '1'), ('battery-port-two', '2')]:
            assert rows[devices[serial].id] == {'parent_id': bank, 'port': port,
                                              'quality': 'VENDOR_REPORTED', 'control_eligible': False}
            assert set(rows[devices[serial].id]) == {'parent_id', 'port', 'quality', 'control_eligible'}
    nested = client.get('/api/devices/' + devices['parent-a'].id).json()['related_equipment']['children'][0]
    leaves = {row['id']: row['reading'] for row in nested['children']}
    for serial, soc, power in [('battery-port-one', 0, 0), ('battery-port-two', 81, -2.55)]:
        own = client.get('/api/devices/' + devices[serial].id).json()['latest']['reported']
        assert (own['battery_soc_pct'], own['battery_power_kw']) == (soc, power)
        assert (leaves[devices[serial].id]['soc_pct'], leaves[devices[serial].id]['power_kw']) == (soc, power)
    assert len(calls) == count and not ctl.store.commands()
    binding_id = entity_id(iid, 'binding', 'battery-port-one')
    binding = ctl.store.get('binding', binding_id)
    ctl.store.put('binding', binding_id, {**binding, 'telemetry_enabled': False})
    rows = {row['id']: row for row in client.get('/api/fleet').json()['devices']}
    assert rows[devices['battery-port-one'].id]['reported_relationship'] is None
    assert rows[devices['battery-port-two'].id]['reported_relationship']['port'] == '2'
    create_user(ctl.store, 'outside-relation-viewer', PASSWORD, Role.VIEWER, ['other-site'])
    login(local, 'outside-relation-viewer')
    assert all(row['reported_relationship'] is None for row in client.get('/api/fleet').json()['devices'])
    assert client.get(f'/api/fleet/devices-overview?site_id={site}').status_code == 403
