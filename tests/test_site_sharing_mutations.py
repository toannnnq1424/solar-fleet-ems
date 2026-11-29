"""VIEW is read-only across local workflows, with current authority at deferred work."""

import copy
from datetime import timedelta

import pytest
from test_site_sharing import login, member, organization, share

from solar_fleet.domain import Role, SafetyError, utcnow
from solar_fleet.incidents import DEFAULT_SLA, sla_snapshot
from solar_fleet.maintenance import execution_digest, guard_work_order_completion
from solar_fleet.management import MODELS, TECHNICAL
from solar_fleet.security import principal
from solar_fleet.site_sharing import MEMBERSHIP, SHARE
from solar_fleet.workspaces import WEEKDAYS

SITE = "sim-site"
DEVICE = "sim-device"
NOTE = "SIMULATOR evidence only"


def workflow_fixture(local):
    """Synthetic records cover every mutable route without vendor adapters."""
    now = utcnow()
    common = {"site_id": SITE, "name": NOTE}
    forms = {
        "customer": {}, "topology": {"edges": []}, "source_policy": {"priority": ["LOCAL"]},
        "tariff": {"effective_from": "2026-01-01", "import_per_kwh": 1, "reference": NOTE},
        "maintenance_plan": {"interval_days": 30, "next_due": "2026-01-01", "instructions": NOTE},
        "network_profile": {"device_id": DEVICE, "connection": "Ethernet"},
        "firmware_request": {"device_id": DEVICE, "target_version": "SIM-2", "sha256": "a" * 64,
                             "release_reference": NOTE, "maintenance_window": (now + timedelta(days=1)).isoformat()},
        "notification_policy": {"minimum_severity": "low"}, "document": {"reference": NOTE},
    }
    forms = {kind: MODELS[kind].model_validate(common | values).model_dump(mode="json")
             for kind, values in forms.items()}
    schedule = common | {"slots": [{"day": day, "start": "00:00", "end": "24:00", "mode": "hold"}
                                   for day in range(7)]}
    rule = common | {
        "description": NOTE,
        "conditions": [{"device_id": DEVICE, "metric": "soc_pct", "comparison": "lt", "threshold": 30, "unit": "%"}],
        "actions": [{"device_id": DEVICE, "intent": "SET_RESERVE_SOC", "parameters": {"value": 30}}],
    }
    book = common | {"revision": 1, "id": "book", "category": "other", "enabled": True,
                     "steps": [{"id": "step", "instruction_vi": NOTE, "instruction_en": NOTE, "requires_evidence": True}]}
    incident = {
        "id": "incident", "site_id": SITE, "title": NOTE, "description": NOTE, "revision": 1,
        "status": "open", "source": "MANUAL", "device_id": DEVICE, "assigned_to": "",
        "severity": "medium", "created_at": now.isoformat(), "updated_at": now.isoformat(),
        "category": "other", "tags": [], "episode": 1, "occurrences": 1, "equipment_state": "UNKNOWN",
        "sla": sla_snapshot(local[1].store, SITE, "medium", now), "playbook": book, "playbook_results": {},
    }
    job = {**incident, "id": "job", "incident_id": None, "due_date": None, "timeline": []}
    mapping = {"device_id": DEVICE, "name": NOTE, "binding_id": "sharing-binding", "revision": 0,
               "mappings": [{"source_key": "native.pv", "source_unit": "W", "metric": "pv_w"}]}
    records = {
        (kind, "seed-" + kind): {**form, "id": "seed-" + kind, "revision": 1, "archived": False,
                                 "updated_by": "other", "created_at": now.isoformat()}
        for kind, form in forms.items()
    }
    records.update({
        ("schedule", "schedule"): schedule | {"id": "schedule", "revision": 1, "timezone": "UTC", "state": "DRAFT"},
        ("rule", "rule"): rule | {"id": "rule", "revision": 1, "state": "DRAFT"},
        ("advanced_rule", "advanced"): common | {"id": "advanced"},
        ("incident", "incident"): incident, ("work_order", "job"): job, ("incident_playbook", "book"): book,
        ("work_execution", "job"): {
            "id": "job", "site_id": SITE, "version": 1, "state": "AWAITING_REVIEW", "submitted_by": "admin",
            "steps": [{"id": "step", "title": NOTE, "required": True}], "review": None,
            "results": {"step": {"outcome": "pass", "actor": "admin", "note": NOTE, "document_ids": []}},
        },
        ("work_time", "entry"): {"id": "entry", "site_id": SITE, "work_order_id": "job", "actor": "other",
                                  "start": (now - timedelta(hours=2)).isoformat(),
                                  "end": (now - timedelta(hours=1)).isoformat(), "voided": False},
        ("notification", "notification"): {"id": "notification", "site_id": SITE, "read_by": []},
        ("integration", "sim-account"): {"id": "sim-account", "vendor": "SIMULATOR", "enabled": True},
        ("binding", "sharing-binding"): {"id": "sharing-binding", "site_id": SITE, "device_id": DEVICE,
                                          "integration_id": "sim-account", "telemetry_enabled": True},
        ("mapping_draft", "mapping"): mapping | {
            "id": "mapping", "site_id": SITE, "revision": 1, "author": "admin", "state": "DRAFT",
            "identity": local[1].device(DEVICE).identity.model_dump(mode="json"), "digest": "0" * 64,
        },
        ("schedule_compilation", "compilation"): {"id": "compilation", "site_id": SITE, "owner_id": "other",
                                                  "digest": "0" * 64, "state": "BLOCKED", "created_at": now.isoformat()},
        ("rollout", "rollout"): {"id": "rollout", "site_id": SITE, "site_ids": [SITE], "owner_id": "other",
                                  "state": "DRAFT", "digest": "0" * 64, "targets": [
                                      {**rule["actions"][0], "site_id": SITE, "status": "NOT_PREVIEWED"}]},
    })
    cases = []

    def case(name, path, body, *, technical=False, status=200, error=None, viewer=False):
        cases.append(dict(name=name, path=path, body=body, technical=technical,
                          status=status, error=error, viewer=viewer))

    for kind, form in forms.items():
        unique = kind in {"topology", "source_policy", "notification_policy"}
        case(kind + "-create", "/api/workbench/" + kind, {"data": form}, technical=kind in TECHNICAL,
             status=409 if unique else 200, error="site_configuration_already_exists" if unique else None)
        case(kind + "-update", "/api/workbench/" + kind,
             {"id": "seed-" + kind, "revision": 1, "data": form}, technical=kind in TECHNICAL)
        case(kind + "-archive", f"/api/workbench/{kind}/seed-{kind}", {"revision": 1}, technical=kind in TECHNICAL)
        cases[-1]["path"] += "/archive"
    for kind in ("incident", "work_order"):
        record_id = "incident" if kind == "incident" else "job"
        case(kind + "-create", "/api/records/" + kind, {"site_id": SITE, "title": NOTE}, status=201)
        case(kind + "-update", f"/api/records/{kind}/{record_id}",
             {"revision": 1, "status": "in_progress", "note": NOTE})
    case("asset", "/api/assets", common | {"vendor": "SIMULATOR", "serial": "SIM-NEW", "type": "METER"}, technical=True, status=201)
    case("handover", "/api/handovers", {"site_id": SITE, "inspector_name": NOTE, "customer_name": NOTE,
                                       "acknowledgement": True}, technical=True, status=409, error="handover_checks_incomplete")
    case("read-receipt", "/api/notifications/notification/read", {}, viewer=True)
    case("schedule-create", "/api/schedules", schedule, status=201)
    case("schedule-edit", "/api/schedules/schedule/edit", {"data": schedule, "revision": 1})
    case("schedule-week", f"/api/schedules/weekly-plan/{SITE}", {"schedule_matrix": {
        day: [{"start": "00:00", "end": "24:00", "action": "hold"}] for day in WEEKDAYS}})
    case("schedule-compile", "/api/schedules/schedule/compile", {"device_ids": [DEVICE], "start_date": "2026-10-27"}, status=201)
    case("schedule-rollout", "/api/schedule-compilations/compilation/rollout", {"digest": "0" * 64},
         status=409, error="schedule_compilation_blocked_or_expired")
    case("rule-create", "/api/rules", rule, status=201)
    case("rule-edit", "/api/rules/rule/edit", {"data": rule, "revision": 1})
    case("rule-evaluate", "/api/rules/rule/evaluate", {})
    case("rule-monitor", "/api/rules/rule/monitor", {"enabled": True})
    case("advanced-create", "/api/ems/rules-advanced", common, status=201)
    case("advanced-toggle", "/api/ems/rules-advanced/advanced/toggle", {},
         status=409, error="structured_rule_conditions_and_actions_required")
    check = {"site_id": SITE, "check": "topology", "result": "pass", "evidence": NOTE}
    case("commission", "/api/commissioning", check, technical=True)
    case("diagnostics", f"/api/sites/{SITE}/diagnostics-checklist", check, technical=True)
    case("rollout-create", "/api/rollouts", {"name": NOTE, "actions": rule["actions"]}, status=201)
    case("rollout-preview", "/api/rollouts/rollout/preview", {})
    case("rollout-confirm", "/api/rollouts/rollout/confirm", {"digest": "0" * 64}, status=409, error="controller_is_read_only")
    case("rollout-cancel", "/api/rollouts/rollout/cancel", {})
    job_prefix = "/api/maintenance/work-orders/job/"
    case("job-plan", job_prefix + "plan", {"revision": 1, "steps": [{"id": "step", "title": NOTE}],
                                          "safety_note": NOTE, "note": NOTE}, technical=True)
    case("job-step", job_prefix + "step", {"revision": 1, "step_id": "step", "outcome": "pass", "note": NOTE}, technical=True)
    case("job-time", job_prefix + "time", {"revision": 1, "start": (now - timedelta(hours=4)).isoformat(),
                                          "end": (now - timedelta(hours=3)).isoformat(), "activity": NOTE}, status=201)
    case("job-void", job_prefix + "time/entry/void", {"revision": 1, "note": NOTE})
    case("job-submit", job_prefix + "submit", {"revision": 1, "note": NOTE}, technical=True)
    case("job-review", job_prefix + "review", {"revision": 1, "note": NOTE, "decision": "return"},
         technical=True, status=409, error="maintenance_independent_reviewer_required")
    case("maintenance-enable", "/api/maintenance/plans/seed-maintenance_plan/enabled", {"revision": 1, "enabled": True})
    case("maintenance-trigger", "/api/maintenance/plans/seed-maintenance_plan/trigger", {}, status=201)
    case("firmware-stage", "/api/maintenance/firmware/stage", forms["firmware_request"] | {"site_id": SITE}, technical=True, status=201)
    cases[-1]["body"].pop("name")
    for action, values in {
        "transition": {"revision": 1, "status": "in_progress", "note": NOTE},
        "notes": {"revision": 1, "text": NOTE},
        "triage": {"revision": 1, "severity": "high", "category": "other", "note": NOTE},
        "playbook": {"revision": 1, "playbook_id": "book"},
        "check": {"revision": 1, "step_id": "step", "outcome": "pass", "note": NOTE},
        "work-order": {"revision": 1, "title": NOTE, "instructions": NOTE},
        "acknowledge": {}, "close": {"note": NOTE},
    }.items():
        case("incident-" + action, "/api/incidents/incident/" + action, values,
             status=201 if action == "work-order" else 409 if action == "close" else 200,
             error="invalid_status_transition" if action == "close" else None)
    case("sla-policy", "/api/incident-policies", common | {"targets": DEFAULT_SLA, "escalation_roles": ["Operator"]}, technical=True)
    for suffix, revision, status in (("", 0, 201), ("/book", 1, 200)):
        case("playbook-save" + suffix, "/api/incident-playbooks" + suffix,
             {key: val for key, val in book.items() if key != "id"} | {"revision": revision}, technical=True, status=status)
    case("mapping-create", "/api/mappings", mapping, technical=True, status=201)
    case("mapping-update", "/api/mappings/mapping", mapping | {"revision": 1}, technical=True)
    case("mapping-review", "/api/mappings/mapping/review", {"revision": 1, "outcome": "CHANGES_REQUESTED", "notes": NOTE}, technical=True)
    for report_site in (SITE, None):
        case("report-" + str(report_site), "/api/reports/generate", {"site_id": report_site, "format": "csv"}, status=201)
    case("source-priority", "/api/data-sources/priority", {"site_id": SITE, "priorities": ["LOCAL"]},
         status=409, error="use_versioned_source_policy_management")
    case("source-collection", "/api/data-sources/collection-config", {"site_id": SITE},
         status=409, error="use_versioned_integration_collection_policy")
    case("quick-preset", f"/api/sites/{SITE}/quick-preset", {}, status=409, error="select_device_and_preview_intent_required")
    case("schedule-deploy", "/api/schedules/deploy-to-hardware", {"site_id": SITE},
         status=409, error="schedule_compilation_and_rollout_confirmation_required")
    case("batch-deploy", "/api/ems/batch-deploy", {"campaign_name": NOTE, "site_ids": [SITE]},
         status=409, error="use_rollout_preview_and_confirm")
    return records, cases


def restore(store, records):
    with store.transaction():
        for (kind, key), row in records.items():
            store.put(kind, key, copy.deepcopy(row))


def durable_state(store):
    return {
        table: [tuple(row) for row in store.db.execute(f"SELECT * FROM {table} ORDER BY 1,2")]
        for table in ("entities", "entity_revisions", "audit", "incident_events", "maintenance_events", "plans", "commands")
    }


@pytest.mark.parametrize("permission,role", [
    ("VIEW", Role.OPERATOR), ("VIEW", Role.ENGINEER), ("CONTROL", Role.OPERATOR),
    ("CONTROL", Role.ENGINEER), ("CONTROL", Role.VIEWER),
])
def test_every_local_mutator_requires_control_and_preserves_role_gates(local, permission, role):
    client, ctl = local
    share(local, login(local), permission=permission)
    ctl.store.db.execute("UPDATE users SET role=? WHERE id='other'", (role,))
    headers = login(local, "other")
    records, cases = workflow_fixture(local)
    assert len(cases) == 81
    for item in cases:
        restore(ctl.store, records)
        before = durable_state(ctl.store)
        response = client.post(item["path"], headers=headers, json=item["body"])
        role_denied = (role == Role.VIEWER and not item["viewer"]) or (item["technical"] and role == Role.OPERATOR)
        if role_denied:
            assert response.status_code == 403 or (
                permission == "VIEW" and response.status_code == 409
                and response.json().get("error") == "site_control_denied"
            ), (item["name"], response.text)
            assert durable_state(ctl.store) == before, item["name"]
        elif permission == "VIEW":
            assert response.status_code == 409 and response.json()["error"] == "site_control_denied", (item["name"], response.text)
            assert durable_state(ctl.store) == before, item["name"]
        else:
            assert response.status_code == item["status"], (item["name"], response.text)
            if item["error"]:
                result = response.json()
                assert result.get("error", result.get("detail")) == item["error"], (item["name"], response.text)
    assert ctl.store.verify_audit() and not ctl.store.commands() and not ctl.adapters


@pytest.mark.parametrize("writes", [False, True])
@pytest.mark.parametrize("permission", ["VIEW", "CONTROL"])
def test_control_state_reports_scope_separately_from_controller_write_switch(local, permission, writes):
    client, ctl = local
    share(local, login(local), permission=permission)
    headers = login(local, "other")
    ctl.engine.writes_enabled = writes
    response = client.get(f"/api/control/device-state/{DEVICE}", headers=headers)
    assert response.status_code == 200
    assert response.json()["safety"]["scope_control_allowed"] is (permission == "CONTROL")
    assert not ctl.store.commands() and not ctl.adapters


def test_view_keeps_authenticated_reads_pure_post_queries_and_base_writes(local):
    client, ctl = local
    share(local, login(local))
    headers = login(local, "other")
    records, _ = workflow_fixture(local)
    restore(ctl.store, records)
    paths = ["/api/fleet", "/api/operations", "/api/workbench", "/api/data-workspace",
             f"/api/devices/{DEVICE}", f"/api/control/device-state/{DEVICE}",
             "/api/incidents/incident/detail", "/api/incidents/incident/history",
             "/api/maintenance/work-orders/job", "/api/maintenance/work-orders/job/events",
             "/api/schedule-compilations", "/api/schedules/schedule/versions",
             "/api/schedules/schedule/timeline", f"/api/schedules/weekly-plan/{SITE}",
             "/api/mappings/mapping/versions", f"/api/devices/{DEVICE}/mapping-context"]
    for path in paths:
        response = client.get(path, headers=headers)
        assert response.status_code == 200, (path, response.text)
    for path in ("/api/schedules/schedule/detect-conflicts", "/api/mappings/mapping/simulate", "/api/ems/rules/rule/simulate"):
        response = client.post(path, headers=headers, json={})
        assert response.status_code == 200, (path, response.text)
    response = client.post("/api/records/work_order", headers=headers, json={"site_id": "other-site", "title": NOTE})
    assert response.status_code == 201


@pytest.mark.parametrize("change", ["revoke", "expiry", "membership"])
def test_deferred_maintenance_escalation_monitor_recheck_current_control(local, monkeypatch, change):
    client, ctl = local
    headers = login(local)
    # Retain read access after losing CONTROL, so a can_access-only check fails.
    share(local, headers)
    org = organization(local, headers)
    membership = member(local, headers, org)
    deadline = utcnow() + timedelta(seconds=30)
    control = share(local, headers, recipient_type="organization", recipient=org["id"],
                    permission="CONTROL", expires_at=deadline.isoformat())
    headers = login(local, "other")
    forms, _ = workflow_fixture(local)
    restore(ctl.store, forms)
    monitor = client.post("/api/rules/rule/monitor", headers=headers, json={"enabled": True}).json()
    assert monitor["enabled"] is True
    if change == "expiry":
        from solar_fleet import site_sharing

        monkeypatch.setattr(site_sharing, "utcnow", lambda: deadline)
    else:
        kind, key = (SHARE, control["id"]) if change == "revoke" else (MEMBERSHIP, membership["id"])
        row = ctl.store.get(kind, key)
        ctl.store.put(kind, key, row | {"revoked_at": utcnow().isoformat()})
    assert principal(ctl.store, "other").can_access(SITE)
    assert not principal(ctl.store, "other").can_control(SITE)
    before = ctl.store.list("maintenance_plan")
    runtime = client.app.state.operations_runtime
    runtime.maintenance(utcnow() + timedelta(days=90))
    runtime.escalations(utcnow() + timedelta(days=90))
    runtime.monitors(utcnow())
    assert ctl.store.list("maintenance_plan") == before
    assert len(ctl.store.list("work_order")) == 1
    assert len(ctl.store.list("notification")) == 1
    assert ctl.store.get("rule_monitor", "rule")["enabled"] is False
    assert client.post("/api/rules/rule/monitor", headers=headers, json={"enabled": True}).json()["error"] == "site_control_denied"


def test_view_recipients_cannot_be_assigned_work_team_or_reusable_review_authority(local):
    client, ctl = local
    headers = login(local)
    share(local, headers)
    records, _ = workflow_fixture(local)
    restore(ctl.store, records)
    for kind in ("incident", "work_order"):
        response = client.post("/api/records/" + kind, headers=headers,
                               json={"site_id": SITE, "title": NOTE, "assigned_to": "other"})
        assert response.status_code == 409
    headers = login(local, "engineer")
    response = client.post("/api/maintenance/work-orders/job/plan", headers=headers, json={
        "revision": 1, "steps": [{"id": "step", "title": NOTE}], "team": ["other"], "safety_note": NOTE, "note": NOTE,
    })
    assert response.json()["error"] == "maintenance_team_member_not_authorized"
    ctl.store.db.execute("UPDATE users SET role=? WHERE id='other'", (Role.ENGINEER,))
    job = ctl.store.get("work_order", "job")
    plan = ctl.store.get("work_execution", "job")
    plan["review"] = {"reviewer": "other", "decision": "approve", "plan_version": 1,
                      "execution_digest": execution_digest(ctl.store, job)}
    ctl.store.put("work_execution", "job", plan)
    with pytest.raises(SafetyError, match="maintenance_reviewer_no_longer_authorized"):
        guard_work_order_completion(ctl.store, job, "resolved")


def test_control_share_never_grants_global_configuration_or_integration_admin(local):
    client, ctl = local
    share(local, login(local), permission="CONTROL")
    ctl.store.db.execute("UPDATE users SET role=? WHERE id='other'", (Role.ENGINEER,))
    headers = login(local, "other")
    records, _ = workflow_fixture(local)
    restore(ctl.store, records)
    before = durable_state(ctl.store)
    for path, body in [
        ("/api/integrations", {"name": NOTE, "vendor": "SIMULATOR", "credentials": {}}),
        ("/api/integrations/sim-account/enabled", {"enabled": False}),
        (f"/api/sites/{SITE}/profile", {"name": NOTE}),
        (f"/api/sites/{SITE}/planning-configuration", {"expected_revision": 0, "dispatch_device_id": None,
                                                    "billing_meter_device_id": None, "dispatch_config": None}),
        (f"/api/admin/site-config/{SITE}", {}), ("/api/notifications/config", {"enabled": True}),
        ("/api/collection/sim-account", {}), ("/api/agents", {"name": NOTE, "site_id": SITE, "device_ids": [DEVICE]}),
    ]:
        response = client.post(path, headers=headers, json=body)
        assert response.status_code == 403, (path, response.text)
    assert durable_state(ctl.store) == before


@pytest.mark.parametrize("record", ["customer", "schedule", "rule"])
def test_moving_a_view_shared_record_to_a_controlled_site_cannot_bypass_authority(local, record):
    client, ctl = local
    share(local, login(local))
    headers = login(local, "other")
    records, cases = workflow_fixture(local)
    restore(ctl.store, records)
    case_name = "customer-update" if record == "customer" else record + "-edit"
    item = next(case for case in cases if case["name"] == case_name)
    body = copy.deepcopy(item["body"])
    body["data"]["site_id"] = "other-site"
    if record == "rule":
        for target in body["data"]["conditions"] + body["data"]["actions"]:
            target["device_id"] = "other-device"
    before = durable_state(ctl.store)
    response = client.post(item["path"], headers=headers, json=body)
    assert response.status_code == 409 and response.json()["error"] == "site_control_denied", response.text
    assert durable_state(ctl.store) == before


@pytest.mark.parametrize("permission,listed", [("VIEW", False), ("CONTROL", True)])
def test_assignee_picker_excludes_monitor_only_shared_operators(local, permission, listed):
    client, ctl = local
    headers = login(local)
    share(local, headers, permission=permission)
    records, _ = workflow_fixture(local)
    restore(ctl.store, records)
    response = client.get('/api/maintenance/work-orders/job', headers=headers)
    assert response.status_code == 200
    names = [person['id'] for person in response.json()['assignees']]
    assert ('other' in names) is listed
    assert not ctl.store.commands()
