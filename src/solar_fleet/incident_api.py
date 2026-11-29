import json
import re
import uuid
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal

from fastapi import Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import StringConstraints

from .device_information import reported_name_text
from .domain import Role, SafetyError, utcnow
from .incident_models import (
    RANK,
    IncidentChange,
    IncidentNote,
    IncidentWorkOrder,
    PlaybookAttach,
    PlaybookCheck,
    PlaybookForm,
    Severity,
    SLAPolicy,
    Status,
    TriageForm,
)
from .incidents import DEFAULT_SLA, sla_status, timestamp
from .security import authorize_site_write, redact
from .vendor_alarm_history import PLANT_BATCH_SIZE, plant_alarm_scope
from .workspaces import csv_text

EquipmentState = Literal["ACTIVE", "RECOVERED", "UNKNOWN"]
AlarmDeviceId = Annotated[str, StringConstraints(min_length=1, max_length=200)]


def alarm_equipment_state(row):
    # Workflow acknowledgement/closure is never a device recovery observation.
    value = row.get("equipment_state")
    return value if value in {"ACTIVE", "RECOVERED"} else "UNKNOWN"


def occurred_at(row):
    # Assignment, triage and notes update updated_at, not the alarm occurrence.
    try:
        value = timestamp(row.get("first_observed_at") or row["created_at"])
        return value.astimezone(UTC) if isinstance(value, datetime) and value.tzinfo is not None else None
    except (KeyError, TypeError, ValueError):
        return None


def install_incidents(app, controller, user):
    service, store = controller.incidents, controller.store

    def operator(who=Depends(user)):
        if who.role == Role.VIEWER:
            raise HTTPException(403, "operator_required")
        return who

    def configure(who=Depends(operator)):
        if who.role not in {Role.ADMIN, Role.ENGINEER, Role.INSTALLER}:
            raise HTTPException(403, "technical_role_required")
        return who

    def site(id, who):
        if not who.can_access(id):
            raise HTTPException(403, "site_access_denied")
        if not store.get("site", id):
            raise HTTPException(404, "site_not_found")

    def visible(who, site_id=""):
        if site_id:
            site(site_id, who)
        return [
            r
            for r in store.list("incident")
            if who.can_access(r["site_id"]) and (not site_id or r["site_id"] == site_id)
        ]

    def vendor_for(row):
        vendor = row.get("vendor")
        if not vendor and row.get("device_id"):
            d_row = store.get("device", row["device_id"])
            if d_row and d_row.get("site_id") == row.get("site_id"):
                vendor = d_row.get("identity", {}).get("vendor") or d_row.get("vendor")
        if not vendor and row.get("site_id"):
            s_row = store.get("site", row["site_id"])
            if s_row and s_row.get("vendor"):
                vendor = s_row["vendor"]
        return vendor or ""

    def device_for(row):
        device = store.get("device", row.get("device_id", ""))
        return device if device and device.get("site_id") == row["site_id"] else None

    def search_text(row, aliases):
        device = device_for(row) or {}
        key = device.get("id")
        if key and key not in aliases:
            # Reuse the fleet's context-qualified read; never fetch the vendor
            # or trust an alias copied into a stale raw inventory row.
            try:
                aliases[key] = controller.reported_information(controller.device(key)) or {}
            except (SafetyError, TypeError, ValueError):
                aliases[key] = {}
        info = aliases.get(key, {})
        name = info.get("reported_name")
        trusted_alias = (name if info.get("source") == "VENDOR_REPORTED"
                         and info.get("information_read") is True
                         and info.get("control_eligible") is False
                         and reported_name_text(name) else "")
        return " ".join(str(value or "") for value in (
            *(row.get(key) for key in ("title", "description", "alarm_code", "root_cause")),
            device.get("id"), device.get("name"), device.get("vendor_id"), trusted_alias,
        )).casefold()

    def present(row, now):
        device = device_for(row)
        devices = []
        for key in row.get("affected_devices") or ([row["device_id"]] if device else []):
            target = store.get("device", key)
            if target and target.get("site_id") == row["site_id"] and key not in devices:
                devices.append(key)
        title = str(row.get("title") or "").strip()
        identities = {str(row.get(key) or "").casefold()
                      for key in ("id", "alarm_code", "device_id", "fingerprint", "namespace")}
        identities.update(str((device or {}).get(key) or "").casefold()
                          for key in ("id", "vendor_id", "serial", "serial_number"))
        code_only = bool(re.fullmatch(r"[\w.:-]+", title)) and (
            any(c.isdigit() for c in title) or "_" in title
        )
        human_title = title if title and title.casefold() not in identities and not code_only else None
        occurrence = occurred_at(row)
        sources = []
        for key in row.get('alarm_sources', []):
            source = store.get('alarm_source', key)
            if (source and source.get('site_id') == row['site_id']
                    and source.get('device_id') == row.get('device_id')
                    and source.get('incident_id') == row['id'] and key not in sources):
                sources.append(key)
        return redact(
            {
                **row,
                "device_id": device["id"] if device else None,
                "display_title": human_title or "Báo động thiết bị",
                "display_title_en": human_title or "Equipment alert",
                "equipment_state": alarm_equipment_state(row),
                "occurred_at": occurrence.isoformat() if occurrence else None,
                "vendor": vendor_for(row),
                "affected_devices": devices,
                "affected_count": len(devices),
                "alarm_sources": sources,
                "sla_status": sla_status(row, now),
            }
        )

    def filtered(
        who,
        now,
        site_id="",
        q="",
        severity=None,
        status=None,
        vendor="",
        assigned_to="",
        unassigned=False,
        only_breached=False,
        source="",
        equipment=None,
        observed_from=None,
        observed_to=None,
    ):
        if observed_from and observed_to and observed_from > observed_to:
            raise HTTPException(422, "invalid_alarm_date_range")
        rows = visible(who, site_id)
        if q:
            needle = q.casefold()
            aliases = {}
            rows = [r for r in rows if needle in search_text(r, aliases)]
        rows = [
            r
            for r in rows
            if (not severity or r["severity"] == severity)
            and (not status or r["status"] == status)
            and (not vendor or vendor_for(r).casefold() == vendor.casefold())
            and (not assigned_to or r.get("assigned_to") == assigned_to)
            and (not unassigned or not r.get("assigned_to"))
            and (not source or r.get("source") == source)
            and (not equipment or alarm_equipment_state(r) == equipment)
            and (not observed_from or occurred_at(r) is not None
                 and occurred_at(r).date() >= observed_from)
            and (not observed_to or occurred_at(r) is not None
                 and occurred_at(r).date() <= observed_to)
            and (not only_breached or sla_status(r, now)["state"] == "BREACHED")
        ]
        rows.sort(
            key=lambda r: (
                r["status"] in {"resolved", "closed"},
                RANK[r["severity"]],
                -timestamp(r["created_at"]).timestamp(),
                r["id"],
            )
        )
        return rows

    @app.get("/api/incidents")
    async def listing(
        site_id: str = "",
        q: str = Query(default="", max_length=200),
        severity: Severity | None = None,
        status: Status | None = None,
        vendor: str = "",
        assigned_to: str = "",
        unassigned: bool = False,
        only_breached: bool = False,
        source: str = "",
        equipment_state: EquipmentState | None = None,
        observed_from: date | None = None,
        observed_to: date | None = None,
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=30, ge=1, le=100),
        who=Depends(user),
    ):
        now = utcnow()
        rows = filtered(
            who, now, site_id, q, severity, status, vendor, assigned_to, unassigned, only_breached, source,
            equipment_state, observed_from, observed_to,
        )
        return {
            "items": [present(r, now) for r in rows[offset : offset + limit]],
            "total": len(rows),
            "offset": offset,
            "limit": limit,
            "as_of": now.isoformat(),
        }

    @app.get("/api/incidents/vendor-alarm-scope")
    async def vendor_alarm_scope(
        site_id: Annotated[str, Query(min_length=1, max_length=200)],
        device_id: Annotated[list[AlarmDeviceId], Query(min_length=1, max_length=PLANT_BATCH_SIZE)],
        who=Depends(user),
    ):
        site(site_id, who)
        if len(set(device_id)) != len(device_id):
            raise HTTPException(422, "request_validation_failed")
        return plant_alarm_scope(store, site_id, device_id)

    @app.get("/api/incidents/summary")
    async def summary(
        site_id: str = "", days: int = Query(default=7, ge=1, le=366),
        q: str = Query(default="", max_length=200), severity: Severity | None = None,
        status: Status | None = None, vendor: str = "", assigned_to: str = "",
        unassigned: bool = False, only_breached: bool = False, source: str = "",
        equipment_state: EquipmentState | None = None,
        observed_from: date | None = None, observed_to: date | None = None, who=Depends(user),
    ):
        now = utcnow()
        rows = filtered(who, now, site_id, q, severity, status, vendor, assigned_to,
                        unassigned, only_breached, source, equipment_state, observed_from, observed_to)
        open_rows = [r for r in rows if r["status"] not in {"resolved", "closed"}]
        recent = [r for r in rows if timestamp(r["created_at"]) >= now - timedelta(days=days)]
        measured = [(r, sla_status(r, now)) for r in recent if r.get("sla")]
        responses = [s["response_seconds"] for _, s in measured if s["response_seconds"] is not None]
        resolutions = [s["resolution_seconds"] for _, s in measured if s["resolution_seconds"] is not None]
        completed = [s for r, s in measured if r["status"] in {"resolved", "closed"}]
        trend = Counter(r["created_at"][:10] for r in recent)

        conn_cnt = sum(1 for r in recent if r.get("category") == "connectivity")
        dev_cnt = sum(1 for r in recent if r.get("category") in ("inverter", "device", "battery"))
        grid_cnt = sum(1 for r in recent if r.get("category") in ("grid", "meter"))
        op_cnt = sum(1 for r in recent if r.get("category") in ("operation", "yield"))
        other_cnt = sum(
            1
            for r in recent
            if r.get("category")
            not in ("connectivity", "inverter", "device", "battery", "grid", "meter", "operation", "yield")
        )
        total_rc = max(1, len(recent))
        root_causes = [
            {
                "name": "Kết nối",
                "category": "connectivity",
                "count": conn_cnt,
                "pct": round(conn_cnt / total_rc * 100, 1),
                "color": "#ef4444",
            },
            {
                "name": "Sự cố thiết bị",
                "category": "inverter",
                "count": dev_cnt,
                "pct": round(dev_cnt / total_rc * 100, 1),
                "color": "#3b82f6",
            },
            {
                "name": "Lưới điện / Đo lường",
                "category": "grid",
                "count": grid_cnt,
                "pct": round(grid_cnt / total_rc * 100, 1),
                "color": "#f97316",
            },
            {
                "name": "Cấu hình/ Vận hành",
                "category": "operation",
                "count": op_cnt,
                "pct": round(op_cnt / total_rc * 100, 1),
                "color": "#a855f7",
            },
            {
                "name": "Khác",
                "category": "other",
                "count": other_cnt,
                "pct": round(other_cnt / total_rc * 100, 1),
                "color": "#94a3b8",
            },
        ]

        return {
            "total": len(rows),
            "by_equipment_state": dict(Counter(alarm_equipment_state(r) for r in rows)),
            "open": len(open_rows),
            "critical": sum(r["severity"] == "critical" for r in open_rows),
            "in_progress": sum(r["status"] == "in_progress" for r in rows),
            "unassigned": sum(not r.get("assigned_to") for r in open_rows),
            "resolved_today": sum(
                bool(r.get("resolved_at")) and timestamp(r["resolved_at"]).date() == now.date() for r in rows
            ),
            "equipment_active": sum(r.get("equipment_state") == "ACTIVE" for r in rows),
            "sla_breached_open": sum(sla_status(r, now)["state"] == "BREACHED" for r in open_rows),
            "mean_response_seconds": sum(responses) / len(responses) if responses else None,
            "mean_resolution_seconds": sum(resolutions) / len(resolutions) if resolutions else None,
            "sla_met_percent": 100 * sum(s["state"] == "MET" for s in completed) / len(completed)
            if completed
            else None,
            "sla_completed_sample": len(completed),
            "sla_response_sample": len(responses),
            "by_category": dict(Counter(r.get("category", "other") for r in recent)),
            "by_severity": dict(Counter(r["severity"] for r in open_rows)),
            "root_causes": root_causes,
            "trend": [
                {
                    "date": (now - timedelta(days=d)).date().isoformat(),
                    "count": trend[(now - timedelta(days=d)).date().isoformat()],
                }
                for d in reversed(range(days))
            ],
            "clock": "UTC_ELAPSED_24X7",
            "days": days,
            "as_of": now.isoformat(),
        }

    @app.get("/api/incidents/{id}/detail")
    async def detail(id: str, who=Depends(user)):
        row = service.get(id, who)
        people = []
        for person in store.db.execute("SELECT id,role,sites FROM users WHERE active=1"):
            if person["role"] != Role.VIEWER and {row["site_id"], "*"} & set(json.loads(person["sites"])):
                people.append({"id": person["id"], "role": person["role"]})
        sources = [store.get("alarm_source", key) for key in row.get("alarm_sources", [])]
        return {
            "incident": present(row, utcnow()),
            "assignees": people,
            "sources": redact([s for s in sources if s and s["site_id"] == row["site_id"]
                               and s.get("device_id") == row.get("device_id")
                               and s.get("incident_id") == row["id"]]),
            "work_orders": redact(
                [
                    r
                    for r in store.list("work_order")
                    if r.get("incident_id") == id and r["site_id"] == row["site_id"]
                ]
            ),
            "playbooks": redact(
                [
                    r
                    for r in store.list("incident_playbook")
                    if r["site_id"] == row["site_id"] and r["enabled"]
                ]
            ),
        }

    @app.get("/api/incidents/{id}/history")
    async def history(
        id: str,
        after: int = Query(default=0, ge=0),
        limit: int = Query(default=100, ge=1, le=200),
        who=Depends(user),
    ):
        return redact(service.history(service.get(id, who), after=after, limit=limit))

    @app.post("/api/incidents/{id}/transition")
    async def change(id: str, body: IncidentChange, who=Depends(operator)):
        return redact(service.change(id, body, who))

    @app.post("/api/incidents/{id}/notes")
    async def note(id: str, body: IncidentNote, who=Depends(operator)):
        return redact(service.note(id, body, who))

    @app.post("/api/incidents/{id}/triage")
    async def triage(id: str, body: TriageForm, who=Depends(operator)):
        return redact(service.triage(id, body, who))

    @app.post("/api/incidents/{id}/playbook")
    async def attach(id: str, body: PlaybookAttach, who=Depends(operator)):
        return redact(service.attach_playbook(id, body, who))

    @app.post("/api/incidents/{id}/check")
    async def check(id: str, body: PlaybookCheck, who=Depends(operator)):
        return redact(service.check_step(id, body, who))

    @app.post("/api/incidents/{id}/work-order", status_code=201)
    async def work_order(id: str, body: IncidentWorkOrder, who=Depends(operator)):
        return redact(service.work_order(id, body, who))

    @app.post("/api/incidents/{id}/acknowledge")
    async def acknowledge_incident(id: str, who=Depends(operator)):
        row = service.get(id, who)
        authorize_site_write(who, row["site_id"])
        if row["status"] != "open":
            return present(row, utcnow())
        change_body = IncidentChange(
            revision=row["revision"],
            status="acknowledged",
            assigned_to=row.get("assigned_to") or who.id,
            note=f"Kỹ sư {who.id} đã xác nhận tiếp nhận sự cố.",
        )
        return redact(service.change(id, change_body, who))

    @app.post("/api/incidents/{id}/close")
    async def close_incident(id: str, body: dict = {}, who=Depends(operator)):
        row = service.get(id, who)
        note_text = body.get("note") or f"Kỹ sư {who.id} đã đóng sự cố."
        target_status = "resolved" if row["status"] in ("open", "acknowledged", "in_progress") else "closed"
        change_body = IncidentChange(
            revision=row["revision"],
            status=target_status,
            assigned_to=row.get("assigned_to") or who.id,
            note=note_text,
        )
        return redact(service.change(id, change_body, who))

    @app.get("/api/incidents/export")
    async def export_incidents(
        site_id: str = "",
        severity: Severity | None = None,
        status: Status | None = None,
        vendor: str = "",
        q: str = Query(default="", max_length=200),
        assigned_to: str = "",
        unassigned: bool = False,
        only_breached: bool = False,
        source: str = "",
        equipment_state: EquipmentState | None = None,
        observed_from: date | None = None,
        observed_to: date | None = None,
        who=Depends(user),
    ):
        rows = filtered(
            who,
            utcnow(),
            site_id,
            q,
            severity,
            status,
            vendor,
            assigned_to,
            unassigned,
            only_breached,
            source,
            equipment_state,
            observed_from,
            observed_to,
        )
        columns = {
            "ID": "id",
            "Title": "title",
            "Site ID": "site_id",
            "Severity": "severity",
            "Status": "status",
            "Vendor": "vendor",
            "Assigned To": "assigned_to",
            "Created At": "created_at",
            "Updated At": "updated_at",
        }
        output = [
            {label: vendor_for(r) if key == "vendor" else r.get(key, "") for label, key in columns.items()}
            for r in rows
        ]
        return PlainTextResponse(
            csv_text(output, list(columns)),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=incidents_export.csv"},
        )

    @app.get("/api/incident-policies/{site_id}")
    async def policy(site_id: str, who=Depends(user)):
        site(site_id, who)
        return store.get("incident_sla_policy", site_id) or {
            "site_id": site_id,
            "revision": 0,
            "name": "Default 24/7",
            "targets": DEFAULT_SLA,
            "escalation_roles": ["Operator", "Senior Engineer"],
            "default": True,
        }

    @app.post("/api/incident-policies")
    async def save_policy(body: SLAPolicy, who=Depends(configure)):
        site(body.site_id, who)
        authorize_site_write(who, body.site_id)
        with store.transaction():
            old = store.get("incident_sla_policy", body.site_id)
            if body.revision != (old["revision"] if old else 0):
                raise SafetyError("record_changed_reload")
            row = {
                **body.model_dump(),
                "revision": body.revision + 1,
                "updated_by": who.id,
                "updated_at": utcnow().isoformat(),
                "clock": "ELAPSED_24X7",
            }
            store.put("incident_sla_policy", body.site_id, row)
            store.put("incident_sla_version", f"{body.site_id}:{row['revision']}", row)
            store.audit(
                "operations",
                {"event": "incident_sla_policy_changed", "operator": who.id, "revision": row["revision"]},
                body.site_id,
            )
        return row

    @app.get("/api/incident-playbooks")
    async def playbooks(site_id: str = "", who=Depends(user)):
        if site_id:
            site(site_id, who)
        return [
            r
            for r in store.list("incident_playbook")
            if who.can_access(r["site_id"]) and (not site_id or r["site_id"] == site_id)
        ]

    @app.post("/api/incident-playbooks", status_code=201)
    async def create_playbook(body: PlaybookForm, who=Depends(configure)):
        if body.revision:
            raise SafetyError("new_playbook_revision_must_be_zero")
        return save_playbook(uuid.uuid4().hex, body, who)

    @app.post("/api/incident-playbooks/{id}")
    async def update_playbook(id: str, body: PlaybookForm, who=Depends(configure)):
        if not store.get("incident_playbook", id):
            raise HTTPException(404)
        return save_playbook(id, body, who)

    def save_playbook(id, body, who):
        site(body.site_id, who)
        authorize_site_write(who, body.site_id)
        with store.transaction():
            old = store.get("incident_playbook", id)
            if old and old["site_id"] != body.site_id:
                raise SafetyError("playbook_site_immutable")
            if body.revision != (old["revision"] if old else 0):
                raise SafetyError("record_changed_reload")
            row = {
                "id": id,
                **body.model_dump(),
                "revision": body.revision + 1,
                "updated_by": who.id,
                "updated_at": utcnow().isoformat(),
            }
            store.put("incident_playbook", id, row)
            store.put("incident_playbook_version", f"{id}:{row['revision']}", row)
            store.audit(
                "operations",
                {
                    "event": "incident_playbook_saved",
                    "id": id,
                    "operator": who.id,
                    "revision": row["revision"],
                },
                body.site_id,
            )
        return row
