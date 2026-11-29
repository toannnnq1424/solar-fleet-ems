"""Realtime Device Monitoring and Audit Journal API for Solar Fleet EMS.

Covers:
- Mockup #11: Command Journal (Nhật ký điều khiển) with multi-filter, 5 KPI cards,
  pagination, CSV export, and 5-stage lifecycle timeline (Queued -> Sent -> Acknowledged -> Readback -> Verified).
- Mockup #26: Realtime Device Monitoring (Giám sát thiết bị thời gian thực) with
  device header card, 6 energy KPIs, animated SVG energy flow, 24h curve,
  4 technical charts (AC 3-phase, DC strings, Battery, Latency),
  safe threshold parameter table, and connectivity health indicators.
- Sidebar Tab 13: Comprehensive Audit Trail with SHA-256 cryptographic hash-chain verification.

Strict compliance:
- No hardcoded mock customer strings in core engine.
- Zero emojis: 100% SVG vector icons.
- RBAC and site isolation strictly enforced.
"""

from __future__ import annotations

import csv
import io
import json
import math
import urllib.parse
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Query, Response

from .commissioning_evidence import export_trial_evidence, trial_evidence
from .control import fingerprint
from .control_receipts import plan_delivery_summary
from .domain import CommandPurpose, SafetyError
from .security import redact


def csv_safe(value):
    value = redact(value)
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


INTENT_LABELS = {
    "SET_WORK_MODE": ("Đổi chế độ vận hành", "Set Work Mode"),
    "SET_ZERO_EXPORT": ("Giới hạn phát lưới (Zero-export)", "Zero-export Limit"),
    "SET_RESERVE_SOC": ("Cập nhật SOC dự phòng", "Set Reserve SOC"),
    "ENABLE_GRID_CHARGE": ("Bật sạc lưới (AC Charge)", "Enable Grid Charge"),
    "SET_EXPORT_LIMIT": ("Giới hạn công suất phát", "Set Export Limit"),
    "SET_TOU": ("Cấu hình lịch TOU", "Configure TOU Schedule"),
    "REBOOT": ("Khởi động lại thiết bị", "Device Reboot"),
    "UPGRADE_FIRMWARE": ("Cập nhật Firmware", "Firmware Upgrade"),
    "SWITCH_SOURCE": ("Chuyển nguồn máy phát/lưới", "Transfer ATS Source"),
    "SET_ACTIVE_POWER": ("Giới hạn công suất tác dụng", "Set Active Power"),
    "SET_REACTIVE_POWER": ("Điều chỉnh công suất phản kháng", "Set Reactive Power"),
}


def journal_text(value: object) -> str:
    """Search/display only redacted text, never stringify arbitrary payloads."""
    return redact(value) if isinstance(value, str) else ""


def command_notes(command: dict) -> str:
    notes = journal_text(command.get("notes")).strip()
    if notes:
        return notes
    status = command.get("status")
    error = command.get("error")
    if status == "CANCELLED":
        if error in ("command_cancelled_before_dispatch", "controller_stopped"):
            return "Đã hủy lệnh trước khi gửi tới thiết bị."
        return "Lệnh đã hủy; chưa xác minh trạng thái thiết bị."
    if status == "FAILED" and error == "command_not_dispatched":
        return "Lệnh chưa được gửi tới thiết bị."
    if status == "TIMEOUT":
        return "Đã hết thời gian chờ; chưa rõ kết quả trên thiết bị. Cần đối soát trước khi gửi lại lệnh."
    if status == "VERIFIED":
        return "Giá trị trên thiết bị đã được đọc lại và xác minh."
    if status in ("ACCEPTED", "WAITING_DEVICE", "NEED_READBACK", "VERIFYING"):
        return "Cần đọc lại giá trị từ thiết bị để xác minh kết quả."
    if status in ("FAILED", "REJECTED", "ERROR"):
        return "Lệnh không hoàn tất; chưa xác minh kết quả trên thiết bị."
    return "Lệnh chưa được xác minh trên thiết bị."


def install_journal_api(app, controller, user_dep, admin_dep):
    store = controller.store

    def resolve_scoped_sites(who, site_id: str | None = None) -> list[dict]:
        all_sites = store.list("site")
        scoped = [s for s in all_sites if who.can_access(s["id"])]
        if site_id:
            if not who.can_access(site_id):
                raise HTTPException(403, "site_access_denied")
            scoped = [s for s in scoped if s["id"] == site_id]
            if not scoped:
                raise HTTPException(404, "site_not_found")
        return scoped

    def safe_get_plan(plan_id: str | None) -> dict | None:
        if not plan_id:
            return None
        try:
            p = store.plan(plan_id)
            if p:
                return redact(p.model_dump())
        except Exception:
            pass
        try:
            row = store.db.execute("SELECT body FROM plans WHERE id=?", (plan_id,)).fetchone()
            if row:
                return redact(json.loads(row[0]))
        except Exception:
            pass
        return None

    def trial_context(command):
        # Legacy display fallback cannot create trial evidence. Only the strict
        # persisted plan identifies an explicit commissioning purpose.
        try:
            plan = store.plan(command.get("plan_id"))
        except (ValueError, TypeError):
            return None
        phases = {CommandPurpose.COMMISSIONING_FORWARD: "forward",
                  CommandPurpose.COMMISSIONING_RESTORE: "restore"}
        if plan is None or plan.purpose not in phases or not plan.trial_id:
            return None
        phase = phases[plan.purpose]
        try:
            row = store.get("control_trial", plan.trial_id)
            grant = row["grant"]
            if (plan.id != command["id"] or plan.id != command["plan_id"]
                    or plan.digest != fingerprint(plan) or row[phase] != plan.id
                    or grant["id"] != plan.trial_id
                    or plan.site_id != command["site_id"] or plan.site_id != grant["site_id"]
                    or plan.device_id != command["device_id"] or plan.device_id != grant["device_id"]
                    or plan.operator_id != command["operator_id"]
                    or plan.operator_id != grant["operator"]["id"]):
                return None
        except (KeyError, ValueError, TypeError, AttributeError):
            return None
        return plan, phase

    def filtered_commands(who, site_id=None, device_id=None, status=None,
                          operator_id=None, source=None, command_type=None, q=None):
        """One scope/filter contract for the on-screen list and CSV download."""
        scoped_ids = {s["id"] for s in resolve_scoped_sites(who, site_id)}
        site_map = {s["id"]: s.get("name", s["id"]) for s in store.list("site")}
        device_map = {d["id"]: d for d in store.list("device")}
        rows = [c for c in store.commands() if c.get("site_id") in scoped_ids]
        for key, selected in (("device_id", device_id), ("status", status),
                              ("operator_id", operator_id), ("source", source)):
            if selected and selected != "ALL":
                rows = [c for c in rows if c.get(key) == selected]
        if command_type and command_type != "ALL":
            rows = [c for c in rows if (safe_get_plan(c.get("plan_id")) or {}).get("intent") == command_type]
        if q:
            query = q.lower().strip()

            def matches(command):
                device = device_map.get(command.get("device_id", ""), {})
                metadata = device.get("metadata")
                metadata = metadata if isinstance(metadata, dict) else {}
                plan = safe_get_plan(command.get("plan_id")) or {}
                intent = journal_text(plan.get("intent")) or journal_text(command.get("intent"))
                labels = INTENT_LABELS.get(intent, (intent, intent))
                values = [device.get("name"), device.get("vendor_id"), device.get("serial"),
                          metadata.get("serial"), site_map.get(command.get("site_id")),
                          command.get("id"), command.get("operator_id"), intent, *labels,
                          command_notes(command)]
                return any(query in journal_text(value).lower() for value in values)

            rows = [c for c in rows if matches(c)]
        return rows

    @app.get("/api/journal/summary")
    async def journal_summary(site_id: str | None = None, who=Depends(user_dep)):
        scoped_sites = resolve_scoped_sites(who, site_id)
        scoped_site_ids = {s["id"] for s in scoped_sites}

        all_commands = store.commands()
        scoped_commands = [c for c in all_commands if c.get("site_id") in scoped_site_ids]

        today_prefix = utcnow().strftime("%Y-%m-%d")
        today_commands = [
            c
            for c in scoped_commands
            if str(c.get("updated_at", "")).startswith(today_prefix)
            or str(c.get("created_at", "")).startswith(today_prefix)
        ]
        # Fallback to recent commands if today has none yet
        target_set = today_commands

        total_today = len(target_set)
        success_count = sum(1 for c in target_set if c.get("status") in ("VERIFIED",))
        failed_count = sum(
            1 for c in target_set if c.get("status") in ("FAILED", "REJECTED", "TIMEOUT", "ERROR")
        )
        pending_count = sum(
            1 for c in target_set if c.get("status") in ("CREATED", "VALIDATING", "READY", "SENDING")
        )
        need_readback_count = sum(
            1
            for c in target_set
            if c.get("status") in ("ACCEPTED", "WAITING_DEVICE", "NEED_READBACK", "VERIFYING")
        )

        audit_rows_ctrl = [
            r
            for r in store.audit_rows("control")
            if r.get("site_id") in scoped_site_ids or (not r.get("site_id") and who.role == "Administrator")
        ]
        audit_rows_sec = store.audit_rows("security") if getattr(who, "role", "") == "Administrator" else []

        return {
            "total_today": total_today,
            "success_count": success_count,
            "failed_count": failed_count,
            "pending_count": pending_count,
            "need_readback_count": need_readback_count,
            "hash_chain_valid": store.verify_audit(),
            "total_audit_events": len(audit_rows_ctrl) + len(audit_rows_sec),
            "total_commands_all_time": len(scoped_commands),
        }

    @app.get("/api/journal/commands")
    async def list_journal_commands(
        site_id: str | None = None,
        device_id: str | None = None,
        status: str | None = None,
        operator_id: str | None = None,
        source: str | None = None,
        command_type: str | None = None,
        q: str | None = None,
        page: int = Query(1, ge=1),
        limit: int = Query(10, ge=1, le=100),
        who=Depends(user_dep),
    ):
        site_map = {s["id"]: s.get("name", s["id"]) for s in store.list("site")}
        device_map = {d["id"]: d for d in store.list("device")}
        filtered = filtered_commands(who, site_id, device_id, status, operator_id, source, command_type, q)

        total_items = len(filtered)
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit
        page_items = filtered[start_idx:end_idx]

        enriched = []
        for c in page_items:
            dev = device_map.get(c.get("device_id", ""), {})
            plan = safe_get_plan(c.get("plan_id"))
            intent = journal_text(plan.get("intent") if plan else None) or journal_text(c.get("intent")) or "SET_PARAMETER"
            labels = INTENT_LABELS.get(intent, ("Điều khiển thiết bị", "Device command"))

            old_val = "—"
            new_val = "—"
            if plan and plan.get("parameters"):
                first_k = next(iter(plan["parameters"].keys()), None)
                if first_k:
                    new_val = str(plan["parameters"][first_k])
            elif c.get("parameters"):
                first_k = next(iter(c["parameters"].keys()), None)
                if first_k:
                    new_val = str(c["parameters"][first_k])

            st = c.get("status", "CREATED")
            if st in ("VERIFIED",):
                v_badge = "Đã xác minh"
                v_level = "good"
                st_label = "Thành công"
            elif st in ("ACCEPTED", "WAITING_DEVICE", "NEED_READBACK", "VERIFYING"):
                v_badge = "Cần đọc lại"
                v_level = "warn"
                st_label = "Chờ xác nhận"
            elif st in ("FAILED", "REJECTED", "TIMEOUT", "ERROR"):
                v_badge = "Không xác minh"
                v_level = "bad"
                st_label = "Thất bại"
            elif st == "CANCELLED":
                v_badge = "Đã hủy"
                v_level = "muted"
                st_label = "Đã hủy"
            else:
                v_badge = "Chờ đọc lại"
                v_level = "muted"
                st_label = "Đang xử lý"

            enriched.append(
                {
                    "id": c.get("id"),
                    "site_id": c.get("site_id"),
                    "site_name": site_map.get(c.get("site_id", ""), c.get("site_id", "—")),
                    "device_id": c.get("device_id"),
                    "device_name": dev.get("name") or dev.get("vendor_id") or "UNKNOWN",
                    "vendor": dev.get("identity", {}).get("vendor") or dev.get("vendor") or "UNKNOWN",
                    "intent": intent,
                    "command_name": labels[0],
                    "command_name_en": labels[1],
                    "old_value": old_val,
                    "new_value": new_val,
                    "source": c.get("source") or "UNKNOWN",
                    "status": st_label,
                    "raw_status": st,
                    "verification_status": v_badge,
                    "verification_level": v_level,
                    "operator_id": c.get("operator_id") or "UNKNOWN",
                    "notes": command_notes(c),
                    "created_at": c.get("created_at"),
                    "updated_at": c.get("updated_at") or None,
                    "duration_seconds": c.get("duration_seconds") or None,
                }
            )

        return {
            "total_items": total_items,
            "total_pages": max(1, math.ceil(total_items / limit)),
            "current_page": page,
            "limit": limit,
            "items": redact(enriched),
        }

    @app.get("/api/journal/commands/{id}")
    async def get_journal_command_detail(id: str, who=Depends(user_dep)):
        cmd = store.command(id)
        if not cmd:
            raise HTTPException(404, "command_not_found")
        if not who.can_access(cmd["site_id"]):
            raise HTTPException(403, "site_access_denied")
        plan = safe_get_plan(cmd.get("plan_id")) or {}
        dev = store.get("device", cmd["device_id"]) or {}
        events = [
            r["body"] for r in reversed(store.audit_rows("control")) if r["body"].get("command_id") == id
        ]
        stages = [
            {
                "stage": i + 1,
                "key": r.get("status", r.get("event")),
                "name": r.get("status", r.get("event")),
                "description": r.get("error") or "Recorded command event",
                "timestamp": r.get("timestamp"),
                "status": r.get("status", "UNKNOWN"),
            }
            for i, r in enumerate(events)
        ]
        intent = journal_text(plan.get("intent")) or journal_text(cmd.get("intent"))
        labels = INTENT_LABELS.get(intent, ("Điều khiển thiết bị", "Device command"))
        delivery = plan_delivery_summary(store, cmd.get("plan_id"))
        trial = None
        context = trial_context(cmd)
        if context:
            trial_plan, phase = context
            try:
                trial = {"phase": phase, **trial_evidence(store, trial_plan.trial_id,
                    device_id=cmd["device_id"], site_id=cmd["site_id"])}
            except SafetyError:
                trial = {"phase": phase, "status": "UNKNOWN", "restoration_proven": False}
        return redact({
            "command": {
                **cmd,
                "intent": intent,
                "notes": command_notes(cmd),
                "parameters": plan.get("parameters", {}),
                "device_name": dev.get("name") or dev.get("vendor_id"),
                "vendor": dev.get("identity", {}).get("vendor"),
                "serial": dev.get("vendor_id"),
                "site_name": (store.get("site", cmd["site_id"]) or {}).get("name"),
                "command_name": labels[0],
                "command_name_en": labels[1],
                "duration_seconds": None,
            },
            "events": events,
            "stages": stages,
            **({"delivery": delivery} if delivery is not None else {}),
            **({"trial": trial} if trial is not None else {}),
        })

    @app.get("/api/journal/commands/{id}/trial-evidence")
    async def get_trial_evidence_export(id: str, who=Depends(user_dep)):
        command = store.command(id)
        if command is None:
            raise HTTPException(404, "command_not_found")
        if not who.can_access(command["site_id"]):
            raise HTTPException(403, "site_access_denied")
        context = trial_context(command)
        if context is None:
            raise HTTPException(404, "trial_evidence_unavailable")
        plan, _ = context
        result = export_trial_evidence(store, plan.trial_id,
            device_id=command["device_id"], site_id=command["site_id"])
        # Explicit download only: no background full-chain scan, native payload,
        # private recipient, automatic acceptance or restored runtime authority.
        return Response(json.dumps(result, ensure_ascii=False, allow_nan=False),
            media_type="application/json", headers={"Cache-Control": "no-store",
                "Content-Disposition": 'attachment; filename="commissioning-evidence.json"'})

    @app.get("/api/journal/realtime/{device_id}")
    async def get_device_realtime_monitoring(device_id: str, who=Depends(user_dep)):
        from .operational_views import OperationalViews, device_values, value

        views = OperationalViews(controller)
        dev = controller.device(device_id)
        if not who.can_access(dev.site_id):
            raise HTTPException(403, "site_access_denied")
        points = device_values(controller, dev)

        def kw(metric):
            return views.kw(value(points, metric, "W"))

        profile = views.equipment(dev)
        return {
            "device": {
                **profile,
                "name": dev.name or dev.vendor_id,
                "site_name": views.site(dev.site_id).get("name"),
                "last_seen": dev.last_seen.isoformat() if dev.last_seen else None,
            },
            "kpis": {
                "p_pv_kw": kw("pv_w"),
                "p_ac_kw": kw("inverter_ac_w"),
                "soc_pct": value(points, "soc_pct", "%"),
                "battery_status": "UNKNOWN",
                "grid_power_kw": None,
                "grid_mode": "UNKNOWN",
                "grid_energy_kwh": None,
                "load_power_kw": kw("load_w"),
                "temp_c": profile["temp_c"],
            },
            "energy_flow": views.device_monitoring_flow(dev),
            "curves": {"power_24h": [], "ac_phases": [], "dc_strings": [], "battery": [], "latency": []},
            "parameters": [
                {
                    "name": key,
                    "value": r["value"],
                    "unit": r["unit"],
                    "updated_at": r["source_timestamp"],
                    "threshold": None,
                    "quality": r["quality"],
                }
                for key, r in points.items()
            ],
            "connectivity": {
                "data_freshness": "OBSERVED" if points else "MISSING",
                "cloud_connection": "UNKNOWN",
                "local_agent_connection": "UNKNOWN",
                "meter_status": "UNKNOWN",
                "bms_status": "UNKNOWN",
                "firmware_version": dev.identity.firmware,
                "active_alarms_count": None,
                "remote_control_supported": profile["commissioned"],
                "health_box": {
                    "level": "muted",
                    "title": "Chưa đủ dữ liệu / Insufficient data",
                    "subtitle": "",
                },
            },
        }

    @app.get("/api/journal/audit")
    async def get_journal_audit_trail(
        category: str = "control",
        page: int = Query(1, ge=1),
        limit: int = Query(20, ge=1, le=100),
        who=Depends(user_dep),
    ):
        if category not in ("control", "security", "all"):
            raise HTTPException(400, "invalid_audit_category")

        if category == "security" and getattr(who, "role", "") != "Administrator":
            raise HTTPException(403, "admin_role_required")

        rows = []
        if category in ("control", "all"):
            rows.extend(store.audit_rows("control"))
        if category in ("security", "all") and getattr(who, "role", "") == "Administrator":
            rows.extend(store.audit_rows("security"))

        scoped_sites = {s["id"] for s in store.list("site") if who.can_access(s["id"])}
        filtered = [
            r
            for r in rows
            if r.get("site_id") in scoped_sites or (not r.get("site_id") and who.role == "Administrator")
        ]

        total_items = len(filtered)
        start_idx = (page - 1) * limit
        end_idx = start_idx + limit

        return {
            "total_items": total_items,
            "total_pages": max(1, math.ceil(total_items / limit)),
            "current_page": page,
            "hash_chain_valid": store.verify_audit(),
            "items": filtered[start_idx:end_idx],
        }

    @app.get("/api/journal/export")
    async def export_journal_csv(
        site_id: str | None = None,
        device_id: str | None = None,
        status: str | None = None,
        operator_id: str | None = None,
        source: str | None = None,
        command_type: str | None = None,
        q: str | None = None,
        who=Depends(user_dep),
    ):
        site_map = {s["id"]: s.get("name", s["id"]) for s in store.list("site")}
        device_map = {d["id"]: d for d in store.list("device")}

        filtered = filtered_commands(who, site_id, device_id, status, operator_id, source, command_type, q)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Mã lệnh",
                "Thời gian",
                "Nhà máy",
                "Thiết bị",
                "Hãng",
                "Tên lệnh",
                "Nguồn lệnh",
                "Trạng thái",
                "Người thao tác",
                "Thời gian thực thi (s)",
            ]
        )

        for c in filtered:
            dev = device_map.get(c.get("device_id", ""), {})
            plan = safe_get_plan(c.get("plan_id"))
            intent = journal_text(plan.get("intent") if plan else None) or journal_text(c.get("intent")) or "SET_PARAMETER"
            labels = INTENT_LABELS.get(intent, (intent, intent))

            writer.writerow(
                [
                    csv_safe(v)
                    for v in [
                        c.get("id"),
                        c.get("updated_at") or c.get("created_at"),
                        site_map.get(c.get("site_id", ""), c.get("site_id")),
                        dev.get("name") or dev.get("vendor_id") or "UNKNOWN",
                        dev.get("identity", {}).get("vendor") or dev.get("vendor") or "UNKNOWN",
                        labels[0],
                        c.get("source") or "UNKNOWN",
                        c.get("status"),
                        c.get("operator_id") or "UNKNOWN",
                        c.get("duration_seconds") or None,
                    ]
                ]
            )

        csv_content = output.getvalue()
        output.close()

        filename = "solar-fleet-command-journal.csv"
        quoted_filename = urllib.parse.quote(filename)
        headers = {
            "Content-Type": "text/csv; charset=utf-8",
            "Content-Disposition": f"attachment; filename=\"{filename}\"; filename*=UTF-8''{quoted_filename}",
        }
        return Response(content=csv_content.encode("utf-8"), headers=headers)
