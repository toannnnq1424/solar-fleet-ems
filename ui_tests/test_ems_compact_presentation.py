"""Compact EMS presentation on isolated SIMULATOR fixtures; never a live session."""

import re

import pytest
from conftest import login
from playwright.sync_api import expect


def synthetic_rule(*, state="DRAFT", site="SIM-SITE-0", suffix="0"):
    return {
        "id": f"SIM-COMPACT-RULE-{suffix}", "site_id": site,
        "name": f"SYNTHETIC compact rule {suffix}", "state": state, "description": "",
        "conditions": [{"device_id": "SIM-DEVICE-0", "metric": "sim.power", "unit": "W",
                        "comparison": "lte", "threshold": 0, "max_age_seconds": 300}],
        "actions": [{"device_id": "SIM-DEVICE-0", "intent": "SET_RESERVE_SOC",
                     "parameters": {"value": 40}}],
    }


def open_ems(browser_page, *, language="en", account="ui-admin", rules=None):
    page, origin = browser_page
    login(page, origin, account)
    if rules is not None:
        def operations(route):
            response = route.fetch()
            body = response.json()
            body.update(rule=rules, rule_run=[])
            route.fulfill(response=response, json=body)

        page.route("**/api/operations", operations)
    page.goto(origin + "/#operations/main/rules")
    page.reload()
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    expect(page.locator("html")).to_have_attribute("lang", language)
    root = page.locator(".ems-workspace-root")
    expect(root.locator(".ems-toolbar")).to_be_visible()
    return page, origin, root


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_compact_requirements_are_keyboard_accessible_and_keep_safety_visible(browser_page, language, width):
    page, origin, root = open_ems(browser_page, language=language)
    page.set_viewport_size({"width": width, "height": 1000})
    vi = language == "vi"
    status = root.locator(".ems-advisory-status")
    expect(status).to_have_text("Chỉ tham khảo · không tự gửi lệnh thiết bị." if vi else
                               "Advisory only · no automatic equipment commands.")
    expect(root.locator(".ems-next-action")).to_have_text(
        "Tạo quy tắc nháp để bắt đầu." if vi else "Create a draft rule to get started.")
    expect(root.locator(".ems-toolbar button.primary")).to_have_count(1)
    expect(root.get_by_role("button", name="Đánh giá dữ liệu hiện tại" if vi else
                            "Evaluate current readings", exact=True)).to_be_disabled()

    cases = [
        (root.locator(".ems-guidance"), "cấu hình pin, giá điện" if vi else "battery and tariff configuration"),
        (root.locator(".ems-planning-details").nth(0), "không phải hóa đơn" if vi else "not a bill"),
        (root.locator(".ems-planning-details").nth(1), "tổn hao pin" if vi else "battery losses"),
        (root.locator(".ems-tariff-requirements"), "công tơ thanh toán" if vi else "explicit billing meter"),
        (root.locator(".ems-forecast-requirements"), "3 ngày, 24 giờ" if vi else "3 dates and 24"),
        (root.locator(".engineering-tools"), "không điều khiển thiết bị" if vi else "no equipment is controlled"),
    ]
    for index, (details, preserved_copy) in enumerate(cases):
        expect(details).to_have_class(re.compile(r"\bworkspace-disclosure\b"))
        body = details.locator(":scope > .workspace-disclosure-body")
        expect(details).not_to_have_attribute("open", "")
        expect(body).to_be_hidden()
        toggle = details.locator(":scope > summary")
        toggle.focus()
        key = "Enter" if index % 2 == 0 else "Space"
        page.keyboard.press(key)
        expect(body).to_be_visible()
        expect(body).to_contain_text(preserved_copy)
        expect(toggle).to_be_focused()
        expect(status).to_be_visible()
        page.keyboard.press(key)
        expect(body).to_be_hidden()
        expect(toggle).to_be_focused()

    # The shared cards' expansion note must not be mistaken for their task copy.
    for section in root.locator(".ems-planning > .card").all():
        expect(section.locator(":scope > .panel-snapshot-note")).to_have_count(1)
        expect(section.locator(":scope > p:not(.panel-snapshot-note)")).to_have_text(
            "Chỉ tham khảo · không gửi lệnh · không phải hóa đơn." if vi else
            "Advisory only · no equipment commands · not a bill.")
    expect(root.locator("style, [style], link[rel='stylesheet']")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("account,has_rule,can_evaluate", [
    ("ui-admin", False, False), ("ui-admin", True, True), ("ui-viewer", True, False),
])
def test_rule_roles_states_and_draft_editor_keep_existing_gates(browser_page, account, has_rule, can_evaluate):
    rules = [synthetic_rule()] if has_rule else []
    page, origin, root = open_ems(browser_page, account=account, rules=rules)
    evaluate = root.get_by_role("button", name="Evaluate current readings", exact=True)
    if can_evaluate:
        expect(evaluate).to_be_enabled()
    else:
        expect(evaluate).to_be_disabled()
    create = root.get_by_role("button", name="+ Create draft rule", exact=True)
    if has_rule:
        expect(root.locator(".ems-rule-states")).to_have_text("Draft · not executing · 1")
        expect(root.locator(".rule-directory-item[aria-pressed='true']")).to_contain_text(rules[0]["name"])
        expect(root.locator(".ems-next-action")).to_have_text(
            "Select a rule to inspect conditions and proposals." if account == "ui-viewer" else
            "Select a rule to evaluate current readings.")
    else:
        expect(root.locator(".ems-rule-states")).to_have_count(0)
    if account == "ui-viewer":
        expect(create).to_have_count(0)
    else:
        create.click()
        dialog = page.get_by_role("dialog")
        expect(dialog.get_by_role("heading", name="EMS rule editor", exact=True)).to_be_visible()
        expect(dialog.get_by_label("Name", exact=True)).to_have_value("")
        expect(dialog.get_by_label("Threshold in selected unit", exact=True)).to_have_value("")
        expect(dialog.get_by_label("Maximum reading age in seconds (optional)", exact=True)).to_have_value("")
        expect(dialog.get_by_label("Target equipment", exact=True)).to_have_value("")
        dialog.get_by_label("Name", exact=True).fill("SYNTHETIC editable draft")
        expect(dialog.get_by_label("Name", exact=True)).to_have_value("SYNTHETIC editable draft")
        expect(dialog).to_contain_text("Saving does not enable monitoring or send commands.")
        page.keyboard.press("Escape")
    expect(root.locator(".ems-advisory-status")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_rule_state_counts_follow_scope_and_do_not_default_missing_state_to_draft(browser_page):
    page, _, root = open_ems(browser_page, rules=[
        synthetic_rule(), synthetic_rule(state=None, suffix="1"),
        synthetic_rule(site="SIM-SITE-1", suffix="2"),
    ])
    expect(root.locator(".ems-rule-states")).to_contain_text("Draft · not executing · 2")
    expect(root.locator(".ems-rule-states")).to_contain_text("State unavailable · 1")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    expect(root.locator(".ems-rule-states")).to_contain_text("Draft · not executing · 1")
    expect(root.locator(".ems-rule-states")).to_contain_text("State unavailable · 1")
    expect(root.locator(".rule-directory-item")).to_have_count(2)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-2")
    expect(root.locator(".ems-rule-states")).to_have_count(0)
    expect(root.locator(".ems-next-action")).to_have_text("Create a draft rule to get started.")
    expect(root.get_by_role("button", name="Evaluate current readings", exact=True)).to_be_disabled()


def test_existing_shortcuts_keep_the_shared_review_schedule_and_journal_owners(browser_page):
    page, origin, root = open_ems(browser_page)
    for name, target in [
        ("Fleet rollout", "operations/rollouts"),
        ("Schedules / TOU", "operations/main/schedules"),
        ("Command journal", "operations/main/journal"),
    ]:
        page.goto(origin + "/#operations/main/rules")
        root.locator(".ems-toolbar").get_by_role("button", name=name, exact=True).click()
        expect(page).to_have_url(origin + "/#" + target)
        expect(root).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("value,state,reason,label", [
    (None, "UNKNOWN", "missing_measurement", "Insufficient data"),
    (0, "TRUE", "evaluated", "Matched"),
])
def test_rule_evaluation_preserves_unknown_zero_and_dry_run_truth(browser_page, value, state, reason, label):
    rule = synthetic_rule()
    page, origin, root = open_ems(browser_page, rules=[rule])
    pending = []
    page.route("**/api/rules/SIM-COMPACT-RULE-0/evaluate", lambda route: pending.append(route))
    evaluate = root.get_by_role("button", name="Evaluate current readings", exact=True)
    evaluate.click()
    expect(root.get_by_text("Evaluating…", exact=True)).to_be_visible()
    expect(evaluate).to_have_count(0)
    assert len(pending) == 1
    assert pending[0].request.post_data_json == {}
    pending.pop().fulfill(json={
        "evaluated_at": "2026-10-26T01:00:00Z", "condition_state": state,
        "conditions": [{"device_id": "SIM-DEVICE-0", "metric": "sim.power", "value": value,
                        "state": state, "reason": reason}],
        "proposed_actions": rule["actions"] if state == "TRUE" else [],
        "dispatch_enabled": False, "mode": "DRY_RUN", "reason": "execution_not_commissioned",
    })
    result = root.locator(".rule-evaluation")
    expect(result.locator(".rule-result-heading strong")).to_have_text(label)
    expect(result.locator("tbody tr td").nth(1)).to_have_text("—" if value is None else "0")
    expect(result).to_contain_text("Dry run · no equipment commands")
    expect(result).to_contain_text("Automatic dispatch remains off.")
    expect(evaluate).to_be_enabled()
    expect(root.locator(".ems-advisory-status")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_calculator_disclosures_preserve_inputs_and_request_locking(browser_page):
    page, origin, root = open_ems(browser_page)
    optimize = root.get_by_role("button", name="Estimate a 24-hour schedule", exact=True)
    optimize.click()
    expect(root.get_by_text("Select a plant first.", exact=True)).to_be_visible()
    expect(optimize).to_be_enabled()
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    category = root.get_by_label("Customer Group", exact=True)
    voltage = root.get_by_label("Voltage Level", exact=True)
    category.select_option("COMMERCIAL_BUSINESS")
    target = root.get_by_label("Target Total Power (kW)", exact=True)
    expect(target).to_have_value("")
    expect(target).to_have_attribute("min", "1")
    expect(target).to_have_attribute("max", "500")
    target.fill("17")
    for details in root.locator(".ems-planning-details").all():
        details.locator("summary").click()
        details.locator("summary").click()
    expect(target).to_have_value("17")
    expect(category).to_have_value("COMMERCIAL_BUSINESS")

    pending = []
    page.route("**/api/sites/SIM-SITE-0/ems-optimization?*", lambda route: pending.append(route))
    optimize.click()
    expect(optimize).to_be_disabled()
    expect(category).to_be_disabled()
    expect(voltage).to_be_disabled()
    assert len(pending) == 1
    assert "category=COMMERCIAL_BUSINESS" in pending[0].request.url
    pending.pop().fulfill(json={
        "source_timestamp": "2026-10-26T01:00:00Z", "total_baseline_cost_vnd": 0,
        "total_optimized_cost_vnd": 0, "net_savings_vnd": 0, "savings_pct": 0,
        "slots_24h": [], "tou_programme": {"slots": []},
    })
    expect(optimize).to_be_enabled()
    expect(category).to_be_enabled()
    expect(voltage).to_be_enabled()
    expect(root.get_by_role("heading", name="Charge and discharge intervals", exact=True)).to_be_visible()
    expect(root.locator(".ems-planning .ems-calculation-status")).to_have_count(2)

    baseline = root.get_by_role("button", name="Calculate 24-hour baseline", exact=True)
    device = root.get_by_label("Forecast device", exact=True)
    feedback = root.get_by_label("Blend current-hour load with fresh readings", exact=True)
    expect(feedback).not_to_be_checked()
    page.route("**/api/devices/SIM-DEVICE-0/forecast-baseline*", lambda route: pending.append(route))
    baseline.click()
    expect(baseline).to_be_disabled()
    expect(device).to_be_disabled()
    assert len(pending) == 1
    assert not pending[0].request.url.endswith("?feedback=true")
    pending.pop().fulfill(json={"metrics": {"load_w": {
        "status": "BASELINE_ONLY", "training_days": 3, "training_hours": 24,
        "points": [{"local_time": "2026-10-26T08:00:00+07:00", "value_w": 0, "method": "WEEKDAY_HOUR"},
                   {"local_time": "2026-10-26T09:00:00+07:00", "value_w": None, "method": "NO_OBSERVATIONS"}],
    }}})
    expect(baseline).to_be_enabled()
    expect(device).to_be_enabled()
    baseline_card = root.locator(".card").filter(has=page.get_by_role("heading", name="Load power", exact=True)).last
    expect(baseline_card.locator("tbody tr").nth(0).locator("td").nth(1)).to_have_text("0")
    expect(baseline_card.locator("tbody tr").nth(1).locator("td").nth(1)).to_have_text("—")
    feedback.check()
    expect(root.get_by_role("heading", name="Load power", exact=True)).to_have_count(0)
    expect(root.locator(".ems-forecast-status")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_import_result_keeps_bill_unknown_and_limits_optional(browser_page):
    page, origin, root = open_ems(browser_page)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    pending = []
    page.route("**/api/sites/SIM-SITE-0/tariff-analysis", lambda route: pending.append(route))
    read = root.get_by_role("button", name="Read import energy and coverage", exact=True)
    read.click()
    expect(read).to_be_disabled()
    assert len(pending) == 1
    pending.pop().fulfill(json={
        "status": "PARTIAL_OBSERVATIONS", "observed_import_kwh": 0, "coverage": 0.25,
        "total_active_bill_vnd": None, "estimated_import_cost_vnd": 0, "priced_coverage": 0.25,
        "priced_intervals": [],
    })
    expect(read).to_be_enabled()
    expect(root.locator(".ems-tariff-status")).to_have_text("Estimate only · not a bill.")
    bill = root.get_by_role("row").filter(has=page.get_by_role("cell", name="Bill", exact=True))
    expect(bill.locator("td").nth(1)).to_have_text("—")
    observed = root.get_by_role("row").filter(has=page.get_by_role("cell", name="Observed import (kWh)", exact=True))
    expect(observed.locator("td").nth(1)).to_have_text("0")
    limits = root.locator(".ems-tariff-limits")
    expect(limits.locator(".workspace-disclosure-body")).to_be_hidden()
    limits.locator("summary").focus()
    page.keyboard.press("Space")
    expect(limits.locator("p")).to_be_visible()
    expect(limits).to_contain_text("Missing or unaligned tariff intervals excluded; taxes, fees and reactive energy excluded.")
    assert page.request.get(origin + "/api/commands").json() == []


def test_assessment_keeps_intent_payload_and_status_visible_while_reason_is_collapsed(browser_page):
    page, origin, root = open_ems(browser_page)
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    intent = root.get_by_label("Intent", exact=True)
    intent.select_option("SET_RESERVE_SOC")
    requests = []

    def assess(route):
        requests.append(route.request.post_data_json)
        route.fulfill(json={"sites": [{
            "name": "SYNTHETIC compact assessment", "status": "BLOCKED",
            "targets": [{"device_id": "SIM-DEVICE-0", "state": "UNSUPPORTED",
                         "reason": "SYNTHETIC exact-device evidence is unavailable."}],
        }]})

    page.route("**/api/ems/batch-assess", assess)
    with page.expect_response("**/api/ems/batch-assess"):
        root.get_by_role("button", name="Assess each device", exact=True).click()
    assert requests == [{"site_ids": ["SIM-SITE-0"], "intents": ["SET_RESERVE_SOC"]}]
    reason = root.locator(".ems-assessment-reason")
    row = root.get_by_role("row").filter(has_text="SYNTHETIC compact assessment")
    expect(row.get_by_text("Unsupported", exact=True)).to_be_visible()
    expect(reason.locator("p")).to_be_hidden()
    reason.locator("summary").focus()
    page.keyboard.press("Enter")
    expect(reason.get_by_text("SYNTHETIC exact-device evidence is unavailable.", exact=True)).to_be_visible()
    expect(root.get_by_role("button", name="Assess each device", exact=True)).to_be_enabled()
    expect(root.locator(".ems-advisory-status")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []
