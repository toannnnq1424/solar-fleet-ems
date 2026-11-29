"""Inline comparison exports use qualified fixture projections; no real vendor I/O."""

import base64
import csv
import io
import zipfile
from datetime import timedelta
from xml.etree import ElementTree

import pytest
from test_comparison_api import connected
from test_workspaces import ORIGIN, login
from test_workspaces import local as local

from solar_fleet import comparison_api
from solar_fleet.controller import entity_id
from solar_fleet.domain import utcnow


def exported(response, fmt="csv"):
    assert response.status_code == 200, response.text
    envelope = response.json()
    assert envelope["control_eligible"] is False
    assert response.headers["cache-control"] == "no-store"
    assert set(envelope) == {"filename", "mime_type", "artifact_base64", "exported_at", "control_eligible"}
    artifact = base64.b64decode(envelope["artifact_base64"], validate=True)
    if fmt == "csv":
        assert artifact.startswith(b"\xef\xbb\xbf")
        assert envelope["filename"] == "solarone-comparison.csv"
        rows = list(csv.DictReader(io.StringIO(artifact.decode("utf-8-sig"))))
    else:
        assert envelope["filename"] == "solarone-comparison.xlsx"
        assert envelope["mime_type"].endswith("spreadsheetml.sheet")
        with zipfile.ZipFile(io.BytesIO(artifact)) as archive:
            sheet = ElementTree.fromstring(archive.read("xl/worksheets/sheet1.xml"))
        ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
        assert sheet.findall(".//s:f", ns) == []
        cells = [
            ["".join(c.itertext()) for c in row.findall("s:c", ns)]
            for row in sheet.findall("s:sheetData/s:row", ns)
        ]
        rows = [dict(zip(cells[0], row, strict=True)) for row in cells[1:]]
    assert 1 <= len(rows) <= 5 * 24
    return envelope, rows


@pytest.mark.parametrize("fmt", ["csv", "excel"])
@pytest.mark.parametrize("kind", ["site", "device"])
def test_exports_keep_units_zero_unknown_clocks_and_do_not_retain_or_fetch(local, monkeypatch, fmt, kind):
    client, ctl, headers, calls, device = connected(local, monkeypatch)
    store_kind, key = ("station_report", device.site_id) if kind == "site" else ("latest", device.id)
    row = ctl.store.get(store_kind, key)
    ctl.store.put("data_policy", "global", {"mode": "VENDOR_ON_DEMAND"})
    field = "report" if kind == "site" else "reported"
    clock = "2020-01-02T08:12:00"
    report = {**row[field], "source_clock": clock}
    if kind == "site":
        report["source_timezone"] = "UTC+07:00"
    ctl.store.put(store_kind, key, {**row, field: report})
    metrics = ["pv_w", "load_w", "consumption_kwh"] if kind == "site" else ["ac_kw", "pv_dc_kw", "discharge_kwh"]
    metrics.append("generation_kwh")
    body = dict(kind=kind, site_id=device.site_id, target_ids=[key], metric_ids=metrics, format=fmt)
    before_calls = len(calls)
    before_changes = ctl.store.db.total_changes
    result, rows = exported(client.post("/api/comparison/export", headers=headers, json=body), fmt)
    values = {r["Metric"]: r for r in rows}
    zero = values["PV power" if kind == "site" else "AC output power"]
    assert float(zero["Value"]) == 0 and zero["Unit"] == "kW"
    assert zero["Availability"] == "Available" and zero["Value source"] == "Vendor reported"
    assert zero["Vendor clock (as reported)"] == clock
    assert zero["Received at"] == row["received_at"]
    assert zero["Receipt valid until"]
    assert zero["Exported at (UTC)"] == result["exported_at"] != clock
    assert "may differ from displayed results" in zero["Read basis"]
    assert zero["Measurement time (UTC)"] == ("2020-01-02T01:12:00+00:00" if kind == "site" else "")
    assert zero["Vendor timezone"] == ("UTC+07:00" if kind == "site" else "")
    missing = values["Consumption" if kind == "site" else "Discharge energy"]
    assert missing["Value"] == "" and missing["Availability"] == "Unavailable"
    generation = values["Generation"]
    assert generation["Energy period"] == "Day" and generation["Unit"] == "kWh"
    energy = report["periods"]["today"]
    assert generation["Start date"] == (energy.get("start_date") or "")
    assert generation["End date"] == (energy.get("end_date") or "")
    if kind == "site":
        assert float(values["Load power"]["Value"]) == 1.2
    assert len(calls) == before_calls and ctl.store.db.total_changes == before_changes
    assert ctl.store.list("report_archive") == [] and not ctl.store.commands()
    for r in rows:
        assert not {"target_id", "site_id", "binding_id", "metric_id"} & r.keys()
        assert device.id not in r.values() and device.site_id not in r.values()


@pytest.mark.parametrize("fmt", ["csv", "excel"])
def test_export_reads_current_values_instead_of_claiming_visible_result_is_frozen(local, monkeypatch, fmt):
    client, ctl, headers, calls, device = connected(local, monkeypatch)
    body = dict(kind="device", target_ids=[device.id], metric_ids=["ac_kw"])
    visible = client.post("/api/comparison/query", headers=headers, json=body).json()
    assert visible["groups"][0]["rows"][0]["cells"][0]["value"] == 0
    row = ctl.store.get("latest", device.id)
    ctl.store.put("latest", device.id, {**row, "reported": {**row["reported"], "ac_kw": 2.5}})
    before = len(calls)
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json={**body, "format": fmt}), fmt)
    assert float(rows[0]["Value"]) == 2.5 and len(calls) == before
    assert "monitoring only" in rows[0]["Read basis"]


@pytest.mark.parametrize("period,expected", [("today", 0), ("month", 12), ("year", None)])
def test_export_never_substitutes_another_energy_period(local, monkeypatch, period, expected):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    row = ctl.store.get("latest", device.id)
    report = {**row["reported"], "periods": {"today": {"generation_kwh": 0.0}, "month": {"generation_kwh": 12.0}}}
    ctl.store.put("latest", device.id, {**row, "reported": report})
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=[device.id], metric_ids=["generation_kwh"], period=period, format="csv",
    )))
    assert (float(rows[0]["Value"]) if rows[0]["Value"] else None) == expected
    assert rows[0]["Availability"] == ("Available" if expected is not None else "Unavailable")


def test_export_keeps_expired_values_blank_with_receipt_provenance(local, monkeypatch):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    row = ctl.store.get("latest", device.id)
    received = (utcnow() - timedelta(hours=2)).isoformat()
    ctl.store.put("latest", device.id, {**row, "received_at": received})
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=[device.id], metric_ids=["ac_kw"], format="csv",
    )))
    assert rows[0]["Value"] == "" and rows[0]["Availability"] == "Expired receipt"
    assert rows[0]["Received at"] == received and rows[0]["Receipt valid until"]


@pytest.mark.parametrize("fmt", ["csv", "excel"])
def test_formula_labels_and_credentials_are_safe_without_promoting_declared_data(local, fmt):
    client, ctl = local
    headers = login(local, "viewer")
    device = ctl.store.get("device", "sim-device")
    name = " \t=HYPERLINK(\"fixture\") password=SIMULATOR_PRIVATE"
    ctl.store.put("device", "sim-device", {**device, "name": name})
    site = ctl.store.get("site", "sim-site")
    ctl.store.put("site", "sim-site", {**site, "name": "+SIMULATOR", "vendor": "password=SIMULATOR_PRIVATE"})
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=["sim-device"], metric_ids=["name", "ac_kw"], format=fmt,
    )), fmt)
    names = {r["Metric"]: r for r in rows}
    assert names["Name"]["Value"].startswith("'=" if fmt == "csv" else "=")
    assert rows[0]["Target"].startswith("'=" if fmt == "csv" else "=")
    assert rows[0]["Plant"] == ("'+SIMULATOR" if fmt == "csv" else "+SIMULATOR")
    assert names["Name"]["Value source"] == "Declared information"
    assert names["AC output power"]["Value"] == ""
    assert names["AC output power"]["Value source"] == ""
    # Dynamic captions are display copies, never credential disclosure channels.
    assert "SIMULATOR_PRIVATE" not in str(rows)


def test_unnamed_equipment_gets_operator_label_and_vietnamese_headers(local):
    client, ctl = local
    headers = login(local, "viewer")
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=["sim-device"], metric_ids=["name", "ac_kw"], format="csv", language="vi",
    )))
    assert rows[0]["Đối tượng"] == "Biến tần 1"
    assert rows[0]["Nguồn tên hiển thị"] == "Tên hiển thị tự tạo"
    assert rows[0]["Giá trị"] == ""  # Generated caption is not reported identity.
    assert rows[1]["Chỉ số"] == "Công suất AC" and rows[1]["Trạng thái"] == "Chưa có dữ liệu"
    assert "sim-device" not in str(rows)


def test_multiple_targets_keep_requested_order_and_independent_cells(local):
    client, ctl = local
    headers = login(local)
    for key, name in [("sim-device", "Roof inverter"), ("other-device", "Garage inverter")]:
        device = ctl.store.get("device", key)
        ctl.store.put("device", key, {**device, "name": name})
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=["other-device", "sim-device"], metric_ids=["name", "ac_kw"], format="csv",
    )))
    assert len(rows) == 4
    assert [r["Target"] for r in rows] == ["Garage inverter"] * 2 + ["Roof inverter"] * 2
    assert [r["Target position"] for r in rows] == ["1", "1", "2", "2"]
    assert [r["Value"] for r in rows] == ["Garage inverter", "", "Roof inverter", ""]
    assert [r["Value source"] for r in rows] == ["Declared information", ""] * 2


def test_generated_export_label_matches_catalog_even_for_a_single_selected_unnamed_device(local):
    client, ctl = local
    headers = login(local, "viewer")
    device = ctl.device("sim-device").model_copy(update={"id": "hidden-device-key", "vendor_id": "ZZ-SIMULATOR"})
    ctl.store.put("device", device.id, device.model_dump(mode="json"))
    catalog = client.get("/api/comparison/catalog?kind=device&site_id=sim-site").json()
    label = next(t["display_label_en"] for t in catalog["targets"] if t["id"] == device.id)
    assert label == "Inverter 2"
    _, rows = exported(client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", site_id="sim-site", target_ids=[device.id], metric_ids=["name"], format="csv",
    )))
    assert rows[0]["Target"] == label and rows[0]["Value"] == ""
    assert rows[0]["Target label source"] == "Generated display label"
    assert device.id not in str(rows)


@pytest.mark.parametrize("changes", [
    {"target_ids": []}, {"target_ids": ["sim-device"] * 2}, {"target_ids": ["x"] * 6},
    {"target_ids": [True]}, {"target_ids": ["x" * 129]}, {"metric_ids": []},
    {"metric_ids": ["name"] * 2}, {"metric_ids": ["x"] * 25}, {"metric_ids": [1]},
    {"metric_ids": ["pv_w"]}, {"period": "week"}, {"site_id": "x" * 129},
    {"format": "xlsx"}, {"language": "de"}, {"values": [999]}, {"columns": []},
    {"source": "VENDOR_REPORTED"}, {"received_at": "2026-10-25T00:00:00Z"}, {"control_eligible": True},
])
def test_export_inherits_exact_strict_bounded_query_and_rejects_client_proof(local, changes):
    client, ctl = local
    headers = login(local, "viewer")
    body = dict(kind="device", target_ids=["sim-device"], metric_ids=["name"], format="csv")
    response = client.post("/api/comparison/export", headers=headers, json={**body, **changes})
    assert response.status_code == 422 and "artifact_base64" not in response.json()
    assert not ctl.store.list("report_archive") and not ctl.store.commands()


def test_export_requires_session_csrf_and_all_or_nothing_scope(local):
    client, ctl = local
    body = dict(kind="device", target_ids=["sim-device"], metric_ids=["name"], format="csv")
    assert client.post("/api/comparison/export", headers={"Origin": ORIGIN}, json=body).status_code == 403
    headers = login(local, "viewer")
    assert client.post("/api/comparison/export", headers={"Origin": ORIGIN}, json=body).status_code == 403
    assert client.post("/api/comparison/export", headers={**headers, "Origin": "https://example.test"}, json=body).status_code == 403
    for change, code in [
        ({"target_ids": ["sim-device", "other-device"]}, 403),
        ({"target_ids": ["missing"]}, 404), ({"site_id": "other-site"}, 403),
    ]:
        response = client.post("/api/comparison/export", headers=headers, json={**body, **change})
        assert response.status_code == code and "artifact_base64" not in response.json()
    assert client.post("/api/comparison/export", headers=headers, json=body).status_code == 200
    assert not ctl.store.commands()


@pytest.mark.parametrize("entry_kind", ["site", "device", "integration", "binding"])
@pytest.mark.parametrize("restore", [False, True])
def test_export_rejects_changed_or_aba_context_before_release(local, monkeypatch, entry_kind, restore):
    client, ctl, headers, _, device = connected(local, monkeypatch)
    key = {"site": device.site_id, "device": device.id, "integration": device.integration_id,
           "binding": entity_id(device.integration_id, "binding", device.vendor_id)}[entry_kind]
    read = ctl.latest

    def mutate(selected):
        result = read(selected)
        before = ctl.store.get(entry_kind, key)
        ctl.store.put(entry_kind, key, {**before, "comparison_fixture_change": True})
        if restore:
            ctl.store.put(entry_kind, key, before)
        return result

    monkeypatch.setattr(ctl, "latest", mutate)
    response = client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=[device.id], metric_ids=["ac_kw"], format="csv",
    ))
    assert response.status_code == 409 and response.json() == {"error": "comparison_context_changed"}


@pytest.mark.parametrize("fmt", ["csv", "excel"])
@pytest.mark.parametrize("change", ["session", "sites", "revision"])
def test_export_rechecks_authority_after_file_serialization(local, monkeypatch, fmt, change):
    client, ctl = local
    headers = login(local, "viewer")
    helper = "csv_text" if fmt == "csv" else "workbook"
    serialize = getattr(comparison_api, helper)

    def revoke(*args):
        artifact = serialize(*args)
        if change == "session":
            ctl.store.db.execute("DELETE FROM sessions")
        elif change == "sites":
            ctl.store.db.execute("UPDATE users SET sites=? WHERE id=?", ('["other-site"]', "viewer"))
        else:
            row = ctl.store.get("site", "sim-site")
            ctl.store.put("site", "sim-site", {**row, "name": "Transient fixture"})
            ctl.store.put("site", "sim-site", row)
        return artifact

    monkeypatch.setattr(comparison_api, helper, revoke)
    response = client.post("/api/comparison/export", headers=headers, json=dict(
        kind="device", target_ids=["sim-device"], metric_ids=["name"], format=fmt,
    ))
    assert response.status_code == 409
    assert response.json() == {"error": "comparison_context_changed" if change == "revision" else "session_authority_changed"}
