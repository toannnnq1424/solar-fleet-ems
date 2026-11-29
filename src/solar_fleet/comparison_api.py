"""Bounded monitoring comparison of existing qualified local projections.

No vendor I/O, interpolation, cross-target totals, history mirroring or control.
Every value retains its own source/receipt; unlike sources are never merged.
"""

from __future__ import annotations

import base64
import math
import re
from typing import Literal

from fastapi import Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .analytics import workbook
from .domain import SafetyError, utcnow
from .security import redact, require_session_principal
from .vendor_clock import monitoring_instant
from .workspaces import csv_text

Kind = Literal["site", "device"]
Period = Literal["today", "month", "year"]

# id, Vietnamese label, English label, unit, group. Exact existing DTO fields,
# not guessed names/units from a vendor catalogue or a current setting.
COMMON = [
    ("name", "Tên", "Name", "", "basic"),
    ("vendor", "Hãng", "Manufacturer", "", "basic"),
]
SITE = [
    ("address", "Địa chỉ nhà máy", "Plant address", "", "basic"),
    ("installed_kw", "Công suất định mức", "Rated output", "kW", "basic"),
    ("pv_capacity_kw", "Công suất PV lắp đặt", "Installed PV capacity", "kW", "basic"),
    ("battery_capacity_kwh", "Dung lượng lưu trữ", "Storage capacity", "kWh", "basic"),
    ("pv_w", "Công suất PV", "PV power", "kW", "latest"),
    ("load_w", "Công suất tải", "Load power", "kW", "latest"),
    ("battery_w", "Công suất pin", "Battery power", "kW", "latest"),
    ("grid_w", "Điện lưới", "Grid power", "kW", "latest"),
    ("battery_soc", "SOC của pin", "Battery SOC", "%", "latest"),
]
DEVICE = [
    ("serial", "SN thiết bị", "Equipment SN", "", "basic"),
    ("model", "Model", "Model", "", "basic"),
    ("rated_kw", "Công suất định mức", "Rated output", "kW", "basic"),
    ("ac_kw", "Công suất AC", "AC output power", "kW", "latest"),
    ("pv_dc_kw", "Tổng công suất đầu vào DC", "Total DC input power", "kW", "latest"),
    ("temperature_c", "Nhiệt độ biến tần", "Inverter temperature", "°C", "latest"),
    ("battery_soc_pct", "SOC của pin", "Battery SOC", "%", "latest"),
    ("battery_power_kw", "Công suất pin", "Battery power", "kW", "latest"),
]
ENERGY = [
    ("generation_kwh", "Lượng điện năng phát", "Generation", "kWh", "energy"),
    ("charge_kwh", "Năng lượng sạc", "Charge energy", "kWh", "energy"),
    ("discharge_kwh", "Lượng xả", "Discharge energy", "kWh", "energy"),
]
SITE_ENERGY = [
    ("consumption_kwh", "Lượng điện năng tiêu thụ", "Consumption", "kWh", "energy"),
    ("import_kwh", "Điện mua", "Grid import", "kWh", "energy"),
    ("export_kwh", "Điện lên lưới", "Grid export", "kWh", "energy"),
    ("self_use_kwh", "Tự dùng theo hãng", "Vendor-defined self use", "kWh", "energy"),
]
GROUPS = [
    ("basic", "Số liệu cơ bản", "Basic information"),
    ("latest", "Số liệu mới nhất", "Latest readings"),
    ("energy", "Số liệu thống kê", "Energy counters"),
]
TYPE_GROUPS = [
    (("INVERTER",), "Biến tần", "Inverter"),
    (("ENERGY_STORAGE_INTEGRATED_CABINET",), "Tủ lưu trữ", "Storage cabinet"),
    (("BATTERY_BANK",), "Cụm pin", "Battery bank"),
    (("BATTERY", "BAT_SYS", "BATTERY_SYSTEM"), "Pin", "Battery"),
    (("BATTERY_RACK",), "Rack pin", "Battery rack"),
    (("LOGGER", "DATALOGGER", "DATA_LOGGER", "DONGLE", "COMMUNICATION_BOX"), "Bộ ghi dữ liệu", "Data logger"),
    (("METER", "SMART_METER"), "Công tơ", "Meter"),
]


def definitions(kind):
    return COMMON + (SITE if kind == "site" else DEVICE) + ENERGY + (SITE_ENERGY if kind == "site" else [])


class ComparisonQuery(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Kind
    target_ids: list[str] = Field(min_length=1, max_length=5)
    metric_ids: list[str] = Field(min_length=1, max_length=24)
    site_id: str | None = Field(default=None, max_length=128)
    period: Period = "today"

    @field_validator("target_ids", "metric_ids")
    @classmethod
    def unique_bounded(cls, values):
        if len(set(values)) != len(values) or any(not v or len(v) > 128 for v in values):
            raise ValueError("invalid_comparison_selection")
        return values


class ComparisonExportQuery(ComparisonQuery):
    format: Literal["csv", "excel"]
    language: Literal["vi", "en"] = "en"


def metric(row):
    key, vi, en, unit, _ = row
    return dict(id=key, label_vi=vi, label_en=en, unit=unit)


def install_comparison(app, controller, viewer):
    store = controller.store

    def presentation(payload):
        result = redact(payload)
        # Redact dynamic values, never treat a fixed UI heading such as
        # "Basic information" as an HTTP Basic credential. Only these public
        # allowlisted captions are restored; vendor/user values remain redacted.
        captions = {g: (vi, en) for g, vi, en in GROUPS}
        fields = {r[0]: metric(r) for r in definitions(payload["kind"])}
        for group in result["groups"]:
            group["label_vi"], group["label_en"] = captions[group["id"]]
            for row in group.get("metrics", group.get("rows", [])):
                row.update(fields[row["id"]])
        return result

    def targets(kind, who, site_id=""):
        if site_id and not who.can_access(site_id):
            raise HTTPException(403, "site_access_denied")
        if site_id and not store.get("site", site_id):
            raise HTTPException(404, "site_not_found")
        sites = {s["id"]: s for s in store.list("site") if who.can_access(s["id"])}
        if kind == "site":
            return [
                dict(
                    id=s["id"],
                    name=s.get("name") or "",
                    site_id=s["id"],
                    serial="",
                    vendor=s.get("vendor") or "",
                    type="SITE",
                )
                for s in sites.values()
                if not site_id or s["id"] == site_id
            ]
        rows = []
        for d in controller.devices():
            if d.site_id not in sites or site_id and d.site_id != site_id:
                continue
            rows.append(
                dict(
                    id=d.id,
                    name=d.name or "",
                    site_id=d.site_id,
                    serial=d.vendor_id,
                    vendor=d.identity.vendor,
                    type=d.type,
                )
            )
        return rows

    def context(columns, kind):
        # Exact object revisions fence a concurrent rebind/credential/site change;
        # telemetry receipt changes do not invalidate unrelated selected objects.
        keys = set()
        for col in columns:
            keys.add(("site", col["site_id"]))
            row = store.get(kind, col["id"]) or {}
            if kind == "device":
                keys.add(("device", col["id"]))
                keys.add(("device_information", col["id"]))
                from .controller import entity_id

                keys.add(
                    ("binding", entity_id(row.get("integration_id", ""), "binding", row.get("vendor_id", "")))
                )
            else:
                from .controller import entity_id

                for device in controller.devices():
                    if device.site_id == col["site_id"]:
                        keys.add(("device", device.id))
                        keys.add(("binding", entity_id(device.integration_id, "binding", device.vendor_id)))
            integration = row.get("integration_id")
            if integration:
                keys.add(("integration", integration))
        bodies = {key: store.get(*key) for key in keys}
        for col in columns:
            raw = bodies.get((kind, col["id"])) or {}
            expected = (col["site_id"], col["serial"], col["vendor"], col["type"])
            actual = (
                raw.get("site_id"),
                raw.get("vendor_id"),
                (raw.get("identity") or {}).get("vendor"),
                raw.get("type"),
            )
            if not raw or (raw.get("name") or "") != col["name"] or kind == "device" and actual != expected:
                raise SafetyError("comparison_context_changed")
        selection = {}
        for entry_kind, key in keys:
            selection.setdefault(entry_kind, []).append(key)
        return bodies, store.object_revisions(selection)

    def check(request, who, snapshot):
        bodies, revisions = snapshot
        require_session_principal(store, request.cookies.get("solar_session"), who)
        if (
            any(store.get(*key) != value for key, value in bodies.items())
            or store.object_revisions(revisions) != revisions
        ):
            raise SafetyError("comparison_context_changed")

    def names(columns, kind, labels=False):
        if kind != "device":
            return
        for col in columns:
            info = controller.reported_information(controller.device(col["id"])) or {}
            declared = col["name"].strip()
            generic = not declared or declared.casefold() in (
                col["serial"].casefold(),
                col["type"].casefold(),
            )
            alias = info.get("reported_name") if info.get("information_read") is True else None
            if generic and alias:
                col.update(
                    display_name=alias,
                    name_source="VENDOR_REPORTED",
                    name_received_at=info.get("received_at"),
                )
            else:
                col.update(display_name="" if generic else declared, name_source="DECLARED")
        if labels:
            buckets = {}
            for col in sorted(columns, key=order):
                rank = family(col)
                buckets.setdefault((col["site_id"], rank), []).append(col)
            for (_, rank), bucket in buckets.items():
                group = TYPE_GROUPS[rank] if rank < len(TYPE_GROUPS) else ((), "Thiết bị", "Equipment")
                for language, prefix in [("vi", group[1]), ("en", group[2])]:
                    used = {r["display_name"] for r in bucket if r["display_name"]}
                    ordinal = 1
                    for row in bucket:
                        while f"{prefix} {ordinal}" in used:
                            ordinal += 1
                        row["display_label_" + language] = row["display_name"] or f"{prefix} {ordinal}"
                        if not row["display_name"]:
                            used.add(row["display_label_" + language])
                            ordinal += 1
                # Generated labels are navigation aids, never reported identity.
                for row in bucket:
                    row["label_generated"] = not bool(row["display_name"])

    def family(row):
        return next(
            (i for i, (types, _, _) in enumerate(TYPE_GROUPS) if row["type"] in types), len(TYPE_GROUPS)
        )

    def order(row):
        natural = tuple(
            int(p) if p.isdigit() else p
            for p in re.split(r"(\d+)", (row.get("display_name") or row["name"]).casefold())
        )
        return (
            row["site_id"],
            family(row),
            row["type"],
            not bool(row.get("display_name", row["name"])),
            natural,
            row["serial"],
            row["id"],
        )

    @app.get("/api/comparison/catalog")
    async def catalog(
        request: Request,
        kind: Kind = "site",
        site_id: str = Query("", max_length=128),
        q: str = Query("", max_length=100),
        device_type: str = Query("", max_length=50),
        offset: int = Query(0, ge=0),
        limit: int = Query(100, ge=1, le=200),
        who=Depends(viewer),
    ):
        rows = targets(kind, who, site_id)
        snapshot = context(rows, kind)
        names(rows, kind, labels=True)
        types = sorted({r["type"] for r in rows})
        needle = q.strip().casefold()
        rows = [
            r
            for r in rows
            if (not device_type or r["type"] == device_type)
            and (not needle or needle in " ".join(str(v) for v in r.values()).casefold())
        ]
        rows.sort(key=order)
        check(request, who, snapshot)
        return presentation(
            dict(
                kind=kind,
                targets=rows[offset : offset + limit],
                total=len(rows),
                offset=offset,
                limit=limit,
                types=types,
                groups=[
                    dict(
                        id=g,
                        label_vi=vi,
                        label_en=en,
                        metrics=[metric(r) for r in definitions(kind) if r[4] == g],
                    )
                    for g, vi, en in GROUPS
                ],
            )
        )

    def project(col, kind, period):
        if kind == "site":
            report = controller.reported_station(col["id"]) or {}
            return report, {}, report.get("periods", {}).get(period, {})
        d = controller.device(col["id"])
        latest = controller.latest(d)
        report = latest.get("reported") or {}
        info = controller.reported_information(d) or {}
        # No older report, other device or station total fallback.
        return (
            {
                **report,
                **{k: latest.get(k) for k in ("received_at", "receipt_expired", "receipt_valid_until")},
                "quality": "VENDOR_REPORTED" if report else None,
            },
            info,
            report.get("periods", {}).get(period, {}),
        )

    def cell(col, kind, key, group, report, info, energy):
        result = dict(
            target_id=col["id"],
            value=None,
            state="UNAVAILABLE",
            source=None,
            source_timestamp=None,
            received_at=None,
            receipt_valid_until=None,
        )
        if key in ("name", "vendor", "serial"):
            value = col.get("display_name", col.get("name")) if key == "name" else col.get(key)
            if value:
                result.update(
                    value=value,
                    state="AVAILABLE",
                    source=col.get("name_source", "DECLARED") if key == "name" else "DECLARED",
                )
                if key == "name" and col.get("name_received_at"):
                    result["received_at"] = col["name_received_at"]
            return result
        if key == "model":
            d = controller.device(col["id"])
            value = d.identity.model
            source = "DECLARED"
            if not value and info.get("information_read") is True and info.get("control_eligible") is False:
                value, source = info.get("reported_model"), "VENDOR_REPORTED"
            if isinstance(value, str) and value:
                result.update(
                    value=value,
                    state="AVAILABLE",
                    source=source,
                    received_at=info.get("received_at") if source == "VENDOR_REPORTED" else None,
                )
            return result
        if not report or report.get("quality") != "VENDOR_REPORTED":
            return result
        result.update(
            source="VENDOR_REPORTED",
            received_at=report.get("received_at"),
            source_timestamp=report.get("source_clock"),
            receipt_valid_until=report.get("receipt_valid_until"),
        )
        value = (
            report.get("station_address")
            if key == "address"
            else energy.get(key)
            if group == "energy"
            else report.get("power", {}).get(key)
            if kind == "site" and group == "latest"
            else report.get(key)
        )
        valid = (
            isinstance(value, str)
            and key == "address"
            or type(value) in (int, float)
            and math.isfinite(value)
        )
        if not valid:
            return result
        if group != "basic" and report.get("receipt_expired") is not False:
            result["state"] = "EXPIRED"
            return result
        if kind == "site" and group == "latest" and key != "battery_soc":
            value /= 1000
        result.update(value=value, state="AVAILABLE")
        if group == "energy":
            result.update(start_date=energy.get("start_date"), end_date=energy.get("end_date"))
        return result

    def comparison(body, request, who, *, labels=False):
        allowed = {r[0] for r in definitions(body.kind)}
        if not set(body.metric_ids) <= allowed:
            raise HTTPException(422, "comparison_metric_unavailable")
        available = {r["id"]: r for r in targets(body.kind, who, body.site_id or "")}
        # A forbidden/missing target rejects the complete query, never partial disclosure.
        columns = []
        for key in body.target_ids:
            raw = store.get(body.kind, key)
            if raw and not who.can_access(raw.get("site_id") if body.kind == "device" else key):
                raise HTTPException(403, "site_access_denied")
            if key not in available:
                raise HTTPException(404, "comparison_target_not_found")
            columns.append(available[key])
        snapshot = context(columns, body.kind)
        check(request, who, snapshot)
        # Generated export captions use the same complete authorized inventory
        # as the catalog, so selecting only equipment #2 cannot rename it #1.
        names(list(available.values()) if labels else columns, body.kind, labels=labels)
        projections = {c["id"]: project(c, body.kind, body.period) for c in columns}
        groups = []
        for group, vi, en in GROUPS:
            rows = []
            for row in definitions(body.kind):
                if row[0] in body.metric_ids and row[4] == group:
                    rows.append(
                        {
                            **metric(row),
                            "cells": [
                                cell(c, body.kind, row[0], group, *projections[c["id"]]) for c in columns
                            ],
                        }
                    )
            if rows:
                groups.append(dict(id=group, label_vi=vi, label_en=en, rows=rows))
        check(request, who, snapshot)
        data = presentation(
            dict(
                kind=body.kind,
                period=body.period,
                generated_at=utcnow().isoformat(),
                control_eligible=False,
                columns=columns,
                groups=groups,
            )
        )
        return data, snapshot, projections

    @app.post("/api/comparison/query")
    async def query(body: ComparisonQuery, request: Request, who=Depends(viewer)):
        return comparison(body, request, who)[0]

    @app.post("/api/comparison/export")
    async def export(body: ComparisonExportQuery, request: Request, who=Depends(viewer)):
        # Re-read through the exact query owner. Client values, captions, receipts
        # and provenance are never accepted. Nothing is archived or cached here.
        data, snapshot, projections = comparison(body, request, who, labels=True)
        vi = body.language == "vi"

        def text(vietnamese, english):
            return vietnamese if vi else english

        headings = [
            text("Xuất lúc (UTC)", "Exported at (UTC)"),
            text("Cơ sở dữ liệu", "Read basis"),
            text("Vị trí đối tượng", "Target position"),
            text("Loại đối tượng", "Target type"),
            text("Nhà máy", "Plant"),
            text("Đối tượng", "Target"),
            text("Nguồn tên hiển thị", "Target label source"),
            text("SN thiết bị", "Equipment SN"),
            text("Hãng", "Manufacturer"),
            text("Kỳ điện năng", "Energy period"),
            text("Chỉ số", "Metric"),
            text("Giá trị", "Value"),
            text("Đơn vị", "Unit"),
            text("Trạng thái", "Availability"),
            text("Nguồn giá trị", "Value source"),
            text("Giờ hãng (nguyên bản)", "Vendor clock (as reported)"),
            text("Múi giờ hãng", "Vendor timezone"),
            text("Thời điểm đo (UTC)", "Measurement time (UTC)"),
            text("Nhận lúc", "Received at"),
            text("Bản nhận có hạn đến", "Receipt valid until"),
            text("Ngày bắt đầu", "Start date"),
            text("Ngày kết thúc", "End date"),
        ]
        sources = {
            "DECLARED": text("Thông tin khai báo", "Declared information"),
            "VENDOR_REPORTED": text("Hãng báo cáo", "Vendor reported"),
        }
        states = {
            "AVAILABLE": text("Có dữ liệu", "Available"),
            "UNAVAILABLE": text("Chưa có dữ liệu", "Unavailable"),
            "EXPIRED": text("Bản nhận hết hạn", "Expired receipt"),
        }
        periods = {
            "today": text("Ngày", "Day"),
            "month": text("Tháng", "Month"),
            "year": text("Năm", "Year"),
        }
        basis = text(
            "Dữ liệu hiện có lúc xuất; có thể khác màn hình; chỉ dùng giám sát",
            "Current local readings; may differ from displayed results; monitoring only",
        )
        rows = []
        for index, column in enumerate(data["columns"], 1):
            site = store.get("site", column["site_id"]) or {}
            plant = site.get("name") or text("Nhà máy chưa đặt tên", "Unnamed plant")
            if body.kind == "device":
                target = column.get("display_name") or column.get("display_label_" + body.language)
                target = target or text(f"Thiết bị {index}", f"Equipment {index}")
            else:
                target = column.get("name") or text(f"Nhà máy {index}", f"Plant {index}")
            generated = column.get("label_generated") if body.kind == "device" else not column.get("name")
            label_source = (
                text("Tên hiển thị tự tạo", "Generated display label")
                if generated
                else sources.get(column.get("name_source", "DECLARED"))
            )
            report = projections[column["id"]][0]
            for group in data["groups"]:
                for row in group["rows"]:
                    cell = next(c for c in row["cells"] if c["target_id"] == column["id"])
                    clock = cell.get("source_timestamp")
                    zone = report.get("source_timezone") if clock else None
                    # An unzoned vendor clock remains verbatim, with no invented
                    # measurement instant or fallback to receipt/export time.
                    measured = monitoring_instant(clock, zone)
                    values = [
                        data["generated_at"], basis, index,
                        text("Thiết bị", "Equipment") if body.kind == "device" else text("Nhà máy", "Plant"),
                        plant, target, label_source, column.get("serial") or None,
                        column.get("vendor") or None, periods[body.period],
                        row["label_" + body.language],
                        cell["value"] if cell["state"] == "AVAILABLE" else None,
                        row["unit"], states[cell["state"]], sources.get(cell.get("source")),
                        clock, zone, measured.isoformat() if measured else None,
                        cell.get("received_at"), cell.get("receipt_valid_until"),
                        cell.get("start_date"), cell.get("end_date"),
                    ]
                    rows.append(dict(zip(headings, values, strict=True)))
        # Both helpers operate on bounded presentation copies. CSV also escapes
        # formula prefixes; workbook writes strings as non-executable inlineStr.
        rows = redact(rows)
        if body.format == "csv":
            artifact = csv_text(rows, headings).encode("utf-8")
            mime, extension = "text/csv;charset=utf-8", "csv"
        else:
            artifact = workbook(rows, headings)
            mime, extension = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
        check(request, who, snapshot)
        # Inline JSON lets the existing shared POST/CSRF transport download the
        # bytes without a bearer URL, saved payload, second read or new helper.
        return {
            "filename": f"solarone-comparison.{extension}",
            "mime_type": mime,
            "artifact_base64": base64.b64encode(artifact).decode("ascii"),
            "exported_at": data["generated_at"],
            "control_eligible": False,
        }
