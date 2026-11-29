"""Compact schedule hierarchy and unchanged draft controls, isolated fixtures only."""

from conftest import login
from playwright.sync_api import expect


def open_schedules(browser_page, account="ui-admin"):
    page, origin = browser_page
    login(page, origin, account)
    page.goto(origin + "/#operations/main/schedules")
    root = page.locator(".schedule-workspace-root")
    expect(root.locator(".schedule-toolbar")).to_be_visible()
    return page, origin, root


def test_compact_guidance_keeps_draft_truth_and_keyboard_access(browser_page):
    page, origin, root = open_schedules(browser_page)
    for language, draft, summary, checks, gaps, empty in (
        (
            "en",
            "Draft schedules · not sent to equipment.",
            "Before deployment",
            "Each device requires timezone, slot-limit and capability checks before deployment.",
            "A dash means an unconfigured interval, not idle mode.",
            "No saved schedule. Select a cell to create a draft.",
        ),
        (
            "vi",
            "Lịch nháp · chưa gửi đến thiết bị.",
            "Trước khi triển khai",
            "Mỗi thiết bị cần kiểm tra múi giờ, số khung giờ và khả năng thực hiện trước khi triển khai.",
            "Dấu — là khung giờ chưa thiết lập, không phải chế độ nghỉ.",
            "Chưa có lịch. Chọn ô để tạo lịch nháp.",
        ),
    ):
        page.get_by_label("Language / Ngôn ngữ").select_option(language)
        expect(page.locator("html")).to_have_attribute("lang", language)
        expect(root.locator(".schedule-draft-status")).to_have_text(draft)
        expect(root.locator(":scope > .notice")).to_have_count(0)
        expect(root.locator(".schedule-empty-copy")).to_have_text(empty)
        guidance = root.locator(".schedule-guidance-details")
        expect(guidance).not_to_have_attribute("open", "")
        expect(guidance.locator(".schedule-guidance-body")).to_be_hidden()
        toggle = guidance.locator("summary")
        expect(toggle).to_have_text(summary)
        toggle.focus()
        page.keyboard.press("Enter")
        expect(guidance.get_by_text(checks, exact=True)).to_be_visible()
        expect(guidance.get_by_text(gaps, exact=True)).to_be_visible()
        expect(root.locator(".schedule-draft-status")).to_be_visible()
        page.keyboard.press("Enter")
        expect(guidance.locator(".schedule-guidance-body")).to_be_hidden()
        expect(root.locator(".schedule-week-grid .week-empty")).to_have_count(42)
        expect(root.locator(".schedule-week-grid .week-slot")).to_have_count(0)
        expect(root.locator("style, [style], link[rel='stylesheet']")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


def test_savings_disclosure_preserves_advisory_details_and_bounded_input(browser_page):
    page, origin, root = open_schedules(browser_page)
    estimates = root.locator(".schedule-estimates.workspace-disclosure")
    toggle = estimates.locator(":scope > summary")
    expect(toggle).to_contain_text("Estimate savings")
    expect(toggle).to_contain_text("Advisory only")
    body = estimates.locator(".schedule-estimates-body")
    expect(body).to_be_hidden()
    toggle.focus()
    page.keyboard.press("Enter")
    expect(body).to_be_visible()
    expect(body.get_by_text(
        "Select a tariff category to estimate a schedule from measurements and battery configuration. "
        "Results are not sent to equipment and are not a bill. "
        "Ask your installer to confirm the category if unsure.",
        exact=True,
    )).to_be_visible()
    expect(body.get_by_text(
        "Enter the requested power for a 1-hour advisory allocation. "
        "Fresh verified SOC and each device's limits are required; "
        "battery losses are not modeled. Calculations do not control equipment.",
        exact=True,
    )).to_be_visible()
    target = body.get_by_label("Target Total Power (kW)", exact=True)
    expect(target).to_have_value("")
    expect(target).to_have_attribute("min", "1")
    expect(target).to_have_attribute("max", "500")
    target.fill("17")
    category = body.get_by_label("Customer Group", exact=True)
    category.select_option("COMMERCIAL_BUSINESS")
    toggle.click()
    expect(body).to_be_hidden()
    toggle.click()
    expect(target).to_have_value("17")
    expect(category).to_have_value("COMMERCIAL_BUSINESS")
    assert page.request.get(origin + "/api/operations").json()["schedule"] == []
    assert page.request.get(origin + "/api/commands").json() == []


def test_primary_action_and_cell_selection_keep_blank_drafts_and_real_times(browser_page):
    page, origin, root = open_schedules(browser_page)
    toolbar = root.locator(".schedule-toolbar")
    expect(toolbar.locator(".schedule-primary-actions button")).to_have_count(1)
    expect(toolbar.locator(".schedule-secondary-actions button")).to_have_count(3)
    toolbar.get_by_role("button", name="+ Create draft", exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_label("Name", exact=True)).to_have_value("")
    expect(dialog.locator(".week-slot")).to_have_count(0)
    dialog.get_by_role("button", name="+ Add slot", exact=True).click()
    for label in ("From", "To", "Mode", "Target battery level (%)", "Power (kW)"):
        expect(dialog.get_by_label(label, exact=True)).to_have_value("")
    dialog.get_by_role("button", name="Cancel slot edit", exact=True).click()
    page.keyboard.press("Escape")
    root.locator('.week-edit[data-day="2"][data-start="08:00"]').click()
    expect(dialog.get_by_label("Day", exact=True)).to_have_value("2")
    expect(dialog.get_by_label("From", exact=True)).to_have_value("08:00")
    expect(dialog.get_by_label("To", exact=True)).to_have_value("12:00")
    expect(dialog.get_by_label("Mode", exact=True)).to_have_value("")
    dialog.get_by_role("button", name="Update draft slot", exact=True).click()
    expect(dialog.get_by_role("status")).to_contain_text("Choose a day, mode")
    expect(dialog.locator(".week-slot")).to_have_count(0)
    assert page.request.get(origin + "/api/operations").json()["schedule"] == []
    assert page.request.get(origin + "/api/commands").json() == []


def test_viewer_gets_compact_guidance_without_edit_instructions(browser_page):
    page, origin, root = open_schedules(browser_page, "ui-viewer")
    expect(root.locator(".schedule-primary-actions")).to_have_count(0)
    expect(root.get_by_role("button", name="+ Create draft", exact=True)).to_have_count(0)
    expect(root.locator(".schedule-empty-copy")).to_have_text("No saved schedule.")
    expect(root.locator(".week-edit")).to_have_count(0)
    expect(root.locator(".week-empty")).to_have_count(42)
    root.locator(".schedule-guidance-details summary").click()
    expect(root.get_by_text(
        "Each device requires timezone, slot-limit and capability checks before deployment.",
        exact=True,
    )).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_saved_draft_keeps_timezone_midnight_boundary_and_optional_values(browser_page):
    page, origin, root = open_schedules(browser_page)
    root.get_by_role("button", name="+ Create draft", exact=True).click()
    dialog = page.get_by_role("dialog")
    name = "SYNTHETIC compact saved draft"
    dialog.get_by_label("Name", exact=True).fill(name)
    dialog.get_by_role("button", name="+ Add slot", exact=True).click()
    dialog.get_by_label("Day", exact=True).select_option("6")
    dialog.get_by_label("From", exact=True).fill("22:15")
    dialog.get_by_label("To", exact=True).fill("24:00")
    dialog.get_by_label("Mode", exact=True).select_option("charge")
    dialog.get_by_role("button", name="Update draft slot", exact=True).click()
    with page.expect_response(
        lambda response: response.url.endswith("/api/schedules") and response.request.method == "POST"
    ) as response:
        dialog.get_by_role("button", name="Save draft", exact=True).click()
    assert response.value.status == 201
    record = response.value.json()
    assert record["timezone"] == "Asia/Ho_Chi_Minh"
    assert record["slots"] == [{
        "day": 6, "start": "22:15", "end": "24:00", "mode": "charge",
        "target_soc": None, "power_kw": None,
    }]
    page.reload()
    saved = root.locator(":scope > .card").filter(has_text=name)
    expect(saved).to_contain_text(record["timezone"])
    expect(root.locator(".schedule-empty-copy")).to_have_count(0)
    expect(saved.locator(".schedule-record-actions")).to_be_visible()
    technical = saved.locator(".schedule-detail")
    expect(technical.locator(".schedule-timeline")).to_be_hidden()
    technical.locator("summary").click()
    expect(technical.locator("tbody")).to_contain_text("22:15 – 24:00")
    saved.get_by_role("button", name="Edit draft", exact=True).click()
    dialog.locator('.week-edit[data-day="6"][data-start="22:15"]').click()
    expect(dialog.get_by_label("From", exact=True)).to_have_value("22:15")
    expect(dialog.get_by_label("To", exact=True)).to_have_value("24:00")
    expect(dialog.get_by_label("Target battery level (%)", exact=True)).to_have_value("")
    expect(dialog.get_by_label("Power (kW)", exact=True)).to_have_value("")
    assert page.request.get(origin + "/api/commands").json() == []


def test_day_view_keeps_original_draft_day(browser_page):
    page, _, root = open_schedules(browser_page)
    root.get_by_label("Display day", exact=True).select_option("5")
    assert root.locator(".week-edit:visible").count() == 6
    root.locator(".week-edit:visible").first.click()
    expect(page.get_by_role("dialog")).to_be_visible()
    expect(page.get_by_role("dialog").get_by_label("From", exact=True)).to_have_value("00:00")


def test_selected_saved_schedule_owns_calendar_and_compilation(browser_page):
    page, origin = browser_page

    def operations(route):
        response = route.fetch()
        body = response.json()
        body["schedule"] = [
            {"id": f"SIM-SCHEDULE-{index}", "site_id": "SIM-SITE-0", "name": name,
             "timezone": "Asia/Ho_Chi_Minh", "slots": [], "state": "DRAFT", "revision": 1}
            for index, name in enumerate(("Morning draft", "Evening draft"))
        ]
        route.fulfill(response=response, json=body)

    page.route("**/api/operations", operations)
    page.set_viewport_size({"width": 430, "height": 900})
    _, _, root = open_schedules(browser_page)
    expect(root.locator(".schedule-week-grid")).to_have_count(1)
    root.get_by_label("Schedule", exact=True).select_option("SIM-SCHEDULE-1")
    expect(root.get_by_role("heading", name="Evening draft", exact=True)).to_be_visible()
    expect(root.get_by_role("heading", name="Morning draft", exact=True)).to_have_count(0)
    expect(root.locator(".schedule-week-grid")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    scope = page.get_by_label("Plant scope", exact=True)
    root.get_by_role("button", name="Compile this schedule", exact=True).click()
    expect(scope).to_have_value("SIM-SITE-0")
    expect(page.get_by_label("Weekly schedule", exact=True)).to_have_value("SIM-SCHEDULE-1")
    assert page.request.get(origin + "/api/commands").json() == []
