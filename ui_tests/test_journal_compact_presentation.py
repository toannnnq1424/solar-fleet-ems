"""Compact journal hierarchy; isolated synthetic responses, no hardware writes."""

from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


def command(key, status, **values):
    return {
        "id": "SIM-COMPACT-" + key,
        "status": status,
        "raw_status": status,
        "command_name": "Lệnh thử " + key,
        "command_name_en": "Fixture command " + key,
        "device_id": "SIM-DEVICE-0",
        "device_name": "SIMULATOR inverter",
        "site_id": "SIM-SITE-0",
        "source": "MANUAL",
        "updated_at": "2026-10-25T02:03:00Z",
        "duration_seconds": None,
        "old_value": None,
        "new_value": None,
        "verification_level": "good" if status == "VERIFIED" else "warn",
        **values,
    }


def open_journal(browser_page, commands, *, language="en", page_size=10, delivery=None):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    requests = {"list": [], "detail": [], "export": [], "writes": []}

    def record_request(request):
        if request.url.startswith(origin + "/api/") and request.method not in ("GET", "HEAD"):
            requests["writes"].append(urlsplit(request.url).path)

    def read_only(route):
        if route.request.method not in ("GET", "HEAD"):
            route.abort()
        else:
            route.fallback()

    def listing(route):
        query = parse_qs(urlsplit(route.request.url).query)
        requests["list"].append(query)
        items = [row for row in commands if all(
            not query.get(key) or row[field] == query[key][0]
            for key, field in (("status", "raw_status"), ("site_id", "site_id"), ("device_id", "device_id"))
        ) and (not query.get("q") or query["q"][0].lower() in
               " ".join(str(row.get(key, "")) for key in ("id", "command_name_en", "notes")).lower())]
        current = int(query.get("page", ["1"])[0])
        start = (current - 1) * page_size
        route.fulfill(json={
            "items": items[start:start + page_size], "total_items": len(items),
            "total_pages": max(1, (len(items) + page_size - 1) // page_size), "current_page": current,
        })

    def detail_body(row):
        return {"command": row, "stages": [{
            "status": row["status"], "timestamp": "2026-10-24T01:00:00Z",
            "name": "SIMULATOR_INTERNAL_EVENT", "description": "SIMULATOR_PRIVATE_INTERPRETATION",
        }], "delivery": delivery if delivery is not None else {"protocol_confirmations": 1, "steps": 1},
            "masked": {"api_key": "[REDACTED]"}}

    def detail(route):
        key = urlsplit(route.request.url).path.rsplit("/", 1)[-1]
        requests["detail"].append(key)
        route.fulfill(json=detail_body(next(row for row in commands if row["id"] == key)))

    def export(route):
        requests["export"].append(parse_qs(urlsplit(route.request.url).query))
        route.fulfill(body="id\nSIM-COMPACT-UNKNOWN\n", content_type="text/csv")

    page.on("request", record_request)
    page.route("**/api/**", read_only)
    page.route("**/api/journal/summary*", lambda route: route.fulfill(json={
        "total_today": len(commands), "success_count": sum(row["status"] == "VERIFIED" for row in commands),
        "failed_count": sum(row["status"] in ("FAILED", "REJECTED", "TIMEOUT", "ERROR") for row in commands),
        "pending_count": 0, "need_readback_count": sum(
            row["status"] in ("ACCEPTED", "WAITING_DEVICE", "NEED_READBACK", "VERIFYING") for row in commands),
    }))
    page.route("**/api/journal/commands?*", listing)
    page.route("**/api/journal/commands/SIM-COMPACT-*", detail)
    page.route("**/api/journal/export?*", export)
    page.goto(origin + "/#operations/main/journal")
    page.reload()  # Apply the language init script to the actual mounted workspace.
    expect(page.locator(".journal-detail-card .drawer-title")).to_have_text(
        commands[0]["command_name" if language == "vi" else "command_name_en"])
    return page, origin, requests, detail_body


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_outcome_truth_stays_visible_while_explanations_use_keyboard_disclosure(browser_page, language, width):
    cases = [
        ("UNSENT", "FAILED", "command_not_dispatched", "Failed", "Thất bại",
         "Not dispatched to vendor.", "Chưa gửi tới hãng."),
        ("CANCELLED", "CANCELLED", "command_cancelled_before_dispatch", "Cancelled", "Đã hủy",
         "Cancelled before dispatch.", "Đã hủy trước khi gửi."),
        # A stale unsent error and a direct protocol reply cannot resolve TIMEOUT.
        ("UNKNOWN", "TIMEOUT", "command_not_dispatched", "Timed out · outcome unknown", "Hết thời gian · chưa rõ kết quả",
         "Outcome unknown · reconciliation required.", "Chưa rõ kết quả · cần đối soát."),
        ("REJECTED", "REJECTED", None, "Rejected", "Bị từ chối",
         "Rejected · device outcome unverified.", "Bị từ chối · chưa xác minh tại thiết bị."),
        ("LEGACY", "COMPLETED", None, "Processed · not verified", "Đã xử lý · chưa xác minh",
         "Device outcome unverified.", "Chưa xác minh kết quả tại thiết bị."),
        ("ACCEPTED", "ACCEPTED", None, "Accepted · awaiting readback", "Đã tiếp nhận · chờ đọc lại",
         "Device outcome unverified.", "Chưa xác minh kết quả tại thiết bị."),
        ("VERIFYING", "VERIFYING", None, "Verifying at device", "Đang xác minh tại thiết bị",
         "Awaiting fresh settings · not verified.", "Chờ cấu hình mới · chưa xác minh."),
        ("VERIFIED", "VERIFIED", None, "Verified", "Đã xác minh",
         "Verified by readback.", "Đã xác minh bằng đọc lại."),
        ("UNMAPPED", "FUTURE_STATUS", None, "Unknown", "Chưa xác định",
         "Device outcome unverified.", "Chưa xác minh kết quả tại thiết bị."),
    ]
    commands = [command(key, status, error=error) for key, status, error, *_ in cases]
    page, origin, requests, _ = open_journal(browser_page, commands, language=language)
    page.set_viewport_size({"width": width, "height": 1000})
    root = page.locator(".journal-workspace-root")
    drawer = root.locator(".journal-detail-card")
    vi = language == "vi"
    expect(root.locator(".journal-kpi-grid .kpi-header").nth(1)).to_have_text("Đã xác minh" if vi else "Verified")
    expect(root.locator(".journal-kpi-grid .kpi-header").nth(2)).to_have_text(
        "Lỗi / chưa rõ kết quả" if vi else "Failed / unknown")

    for row, case in zip(commands, cases, strict=True):
        _, status, _, badge_en, badge_vi, outcome_en, outcome_vi = case
        selected = root.locator(".journal-table tbody tr").filter(has_text=row["command_name" if vi else "command_name_en"])
        selected.click()
        expect(drawer.locator(".drawer-title")).to_have_text(row["command_name" if vi else "command_name_en"])
        expect(drawer.locator(".drawer-header .badge")).to_have_text(badge_vi if vi else badge_en)
        expect(drawer.locator(".journal-command-outcome")).to_have_text(outcome_vi if vi else outcome_en)
        expect(drawer.locator(".journal-command-outcome")).to_be_visible()
        expect(drawer.locator(".drawer-header .badge.good")).to_have_count(1 if status == "VERIFIED" else 0)
        expect(drawer.locator(".step-done")).to_have_count(1 if status == "VERIFIED" else 0)
        expect(selected.locator("td").nth(9)).to_have_text(
            ("Đã xác minh" if vi else "Verified") if status == "VERIFIED" else ("Chưa xác minh" if vi else "Not verified"))

        technical = drawer.locator("details.workspace-disclosure.journal-command-details")
        expect(drawer.locator("details")).to_have_count(1)
        expect(technical).to_have_js_property("open", False)
        body = technical.locator(".workspace-disclosure-body")
        expect(body).to_be_hidden()
        expect(drawer.get_by_text("SIMULATOR_PRIVATE_INTERPRETATION", exact=False)).not_to_be_visible()
        expect(drawer.locator(".drawer-header")).not_to_contain_text("1/1")
        counts = (len(requests["list"]), len(requests["detail"]))
        toggle = technical.locator(":scope > summary")
        toggle.focus()
        page.keyboard.press("Enter")
        expect(body).to_be_visible()
        expect(body).to_contain_text("phản hồi trực tiếp 1/1" if vi else "directly confirmed 1/1")
        expect(body.locator("pre")).to_contain_text("[REDACTED]")
        if status == "TIMEOUT":
            expect(body).to_contain_text("không gỡ khóa an toàn" if vi else "does not clear an unknown-outcome safety quarantine")
            expect(drawer.locator(".journal-command-outcome")).not_to_contain_text("Chưa gửi" if vi else "Not dispatched")
        if status == "VERIFIED":
            expect(body).not_to_contain_text("vẫn cần được đối chiếu" if vi else "still requires")
        # Both detail actions remain local, and reuse the native disclosure state.
        drawer.get_by_role("button", name="Thông tin chung" if vi else "General Info", exact=True).click()
        expect(drawer.locator(".journal-info-grid")).to_be_visible()
        expect(technical).to_have_js_property("open", True)
        drawer.get_by_role("button", name="Vòng đời lệnh" if vi else "Command Lifecycle", exact=True).click()
        expect(drawer.locator(".journal-timeline")).to_be_visible()
        toggle.focus()
        page.keyboard.press("Space")
        expect(body).to_be_hidden()
        expect(toggle).to_be_focused()
        assert counts == (len(requests["list"]), len(requests["detail"]))

    expect(root.locator("style, [style], link[rel='stylesheet']")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert requests["writes"] == []
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("duration,updated,source,expected_duration", [
    (None, None, None, "—"),
    (0, "2026-10-25T02:03:00Z", "MANUAL", "0 s"),
    ("", "invalid-source-clock", "", "—"),
])
def test_source_time_and_empty_duration_never_become_application_evidence(
        browser_page, duration, updated, source, expected_duration):
    row = command("CLOCK", "TIMEOUT", duration_seconds=duration, updated_at=updated,
                  source=source, old_value=0, new_value=False)
    page, origin, requests, _ = open_journal(browser_page, [row], delivery={
        "protocol_confirmations": "SIMULATOR_INVALID_COUNT", "steps": 1,
    })
    drawer = page.locator(".journal-detail-card")
    facts = drawer.locator(".journal-command-summary .fact")
    expect(facts.nth(0).locator("span")).to_have_text("Source")
    expect(facts.nth(0).locator("b")).to_have_text("Manually entered" if source == "MANUAL" else "—")
    expect(facts.nth(1).locator("span")).to_have_text("Journal updated")
    expected_time = page.evaluate("""stamp => new Intl.DateTimeFormat('en-GB', {
        dateStyle: 'short', timeStyle: 'short'
    }).format(new Date(stamp))""", updated) if updated and updated != "invalid-source-clock" else "—"
    expect(facts.nth(1).locator("b")).to_have_text(expected_time)
    cells = page.locator(".journal-table tbody tr td")
    expect(cells.nth(5)).to_have_text("0")
    expect(cells.nth(6)).to_have_text("false")
    drawer.get_by_role("button", name="General Info", exact=True).click()
    expect(drawer.locator(".journal-info-grid .fact b")).to_have_text(expected_duration)
    technical = drawer.locator(".journal-command-details")
    technical.locator("summary").click()
    expect(technical).to_contain_text("Device application time requires separate evidence.")
    expect(technical.locator("p").filter(has_text="directly confirmed")).to_have_count(0)
    expect(drawer.locator(".drawer-header .badge.good")).to_have_count(0)
    assert requests["writes"] == []
    assert page.request.get(origin + "/api/commands").json() == []


def test_unknown_detail_filters_export_and_late_response_keep_exact_scope(browser_page):
    commands = [
        command("UNKNOWN", "TIMEOUT", error="command_timeout_outcome_unknown", notes="needle"),
        command("VERIFIED", "VERIFIED"),
        command("OTHER", "FAILED", device_id="SIM-DEVICE-1", site_id="SIM-SITE-1"),
        command("CANCELLED", "CANCELLED", error="command_cancelled_before_dispatch"),
    ]
    page, origin, requests, detail_body = open_journal(browser_page, commands, page_size=2)
    drawer = page.locator(".journal-detail-card")
    status = page.locator("select").filter(has=page.locator('option[value="TIMEOUT"]'))
    assert status.locator("option").evaluate_all("options => options.map(option => option.value)") == [
        "ALL", "VERIFIED", "COMPLETED", "WAITING_DEVICE", "FAILED", "CANCELLED", "TIMEOUT",
    ]
    expect(drawer.locator(".journal-command-outcome")).to_have_text("Outcome unknown · reconciliation required.")
    page.get_by_role("button", name="Next ›", exact=True).click()
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command OTHER")
    page.get_by_role("button", name="‹ Prev", exact=True).click()
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command UNKNOWN")
    plant = page.get_by_label("Journal plant filter", exact=True)
    device = page.get_by_label("Journal device filter", exact=True)
    plant.select_option("SIM-SITE-0")
    device.select_option("SIM-DEVICE-0")
    status.select_option("TIMEOUT")
    search = page.get_by_placeholder("Search command, device, ID, notes…")
    search.fill("needle")
    with page.expect_response(lambda response: "/api/journal/commands?" in response.url and "q=needle" in response.url):
        page.get_by_role("button", name="Apply", exact=True).click()
    expect(page.locator(".journal-table tbody tr")).to_have_count(1)
    expect(drawer.locator(".drawer-header .badge")).to_have_text("Timed out · outcome unknown")
    with page.expect_download() as downloaded:
        page.get_by_role("button", name="Export CSV", exact=True).click()
    assert downloaded.value.suggested_filename == "solar-fleet-commands.csv"
    scope = {"site_id": ["SIM-SITE-0"], "device_id": ["SIM-DEVICE-0"], "status": ["TIMEOUT"], "q": ["needle"]}
    assert requests["export"][-1] == scope
    assert {key: value for key, value in requests["list"][-1].items() if key not in ("page", "limit")} == scope

    search.fill("no-matching-command")
    page.get_by_role("button", name="Apply", exact=True).click()
    expect(page.locator(".journal-table .table-empty")).to_have_text(
        "No matching commands. Change or clear the filters to try again.")
    expect(page.locator(".journal-detail-card")).to_have_count(0)
    expect(page.locator(".journal-drawer-pane")).to_be_hidden()
    expect(page.locator(".journal-main-layout")).to_have_count(0)
    page.get_by_role("button", name="Clear Filters", exact=True).click()
    expect(status).to_have_value("ALL")
    expect(plant).to_have_value("ALL")
    expect(device).to_have_value("ALL")
    expect(search).to_have_value("")
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command UNKNOWN")
    # A global scope must still constrain the local clear action.
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    expect(plant.locator("option")).to_have_count(1)
    device.select_option("SIM-DEVICE-0")
    status.select_option("TIMEOUT")
    page.get_by_role("button", name="Clear Filters", exact=True).click()
    expect(plant).to_have_value("SIM-SITE-0")
    expect(device).to_have_value("ALL")
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command UNKNOWN")
    assert requests["list"][-1] == {"page": ["1"], "limit": ["10"], "site_id": ["SIM-SITE-0"]}

    verified = page.locator(".journal-table tbody tr").filter(has_text="Fixture command VERIFIED")
    unknown = page.locator(".journal-table tbody tr").filter(has_text="Fixture command UNKNOWN")
    verified.click()
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command VERIFIED")
    pending = []
    page.route("**/api/journal/commands/SIM-COMPACT-UNKNOWN", lambda route: pending.append(route))
    with page.expect_request("**/api/journal/commands/SIM-COMPACT-UNKNOWN"):
        unknown.click()
    verified.click()
    expect(drawer.locator(".drawer-title")).to_have_text("Fixture command VERIFIED")
    assert len(pending) == 1
    with page.expect_response("**/api/journal/commands/SIM-COMPACT-UNKNOWN") as late:
        pending.pop().fulfill(json=detail_body(commands[0]))
    late.value.finished()
    page.evaluate("() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))")
    expect(drawer.locator(".drawer-header .badge")).to_have_text("Verified")
    expect(drawer.locator(".journal-command-outcome")).to_have_text("Verified by readback.")
    assert requests["writes"] == []
    assert page.request.get(origin + "/api/commands").json() == []



@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("valid", [True, False, None])
def test_activity_is_readable_and_keeps_verification_details_available(browser_page, language, valid):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    audit = {"hash_chain_valid": valid, "items": [{"seq": 7, "category": "control",
        "timestamp": "2026-10-26T02:03:00Z", "hash": "SIMULATOR_CURRENT_HASH",
        "previous_hash": "SIMULATOR_PREVIOUS_HASH",
        "body": {"operator": "fixture-operator", "event": "SIMULATOR_EVENT", "status": "TIMEOUT"}}]}
    page.route("**/api/journal/audit?*", lambda route: route.fulfill(json=audit))
    page.goto(origin + "/#operations/main/journal")
    root = page.locator(".journal-workspace-root")
    labels = ["Lệnh", "Thiết bị", "Hoạt động", "Đồng bộ"] if language == "vi" else ["Commands", "Equipment", "Activity", "Sync"]
    expect(root.locator(".overview-subtabs button")).to_have_text(labels)
    root.locator(".overview-subtabs button").nth(2).click()
    expect(root.get_by_role("heading", name="Hoạt động đã ghi nhận" if language == "vi" else "Recorded activity", exact=True)).to_be_visible()
    expect(root.get_by_text("SHA-256", exact=False)).not_to_be_visible()
    expect(root.get_by_text("SIMULATOR_CURRENT_HASH", exact=False)).not_to_be_visible()
    expected = ({True: "Liên kết bản ghi hợp lệ", False: "Liên kết bản ghi sai lệch", None: "Chưa xác minh liên kết bản ghi"} if language == "vi" else
                {True: "Record links valid", False: "Record links inconsistent", None: "Record links unverified"})[valid]
    expect(root.locator(".card .badge").first).to_have_text(expected)
    expect(root.locator("table")).to_contain_text("chưa rõ kết quả" if language == "vi" else "outcome unknown")
    expect(root.get_by_text("SIMULATOR_EVENT", exact=True)).not_to_be_visible()
    expect(root.locator("table")).to_contain_text("Hoạt động hệ thống" if language == "vi" else "System activity")
    details = root.locator("details").filter(has_text="Chi tiết xác minh" if language == "vi" else "Verification details")
    details.locator("summary").click()
    expect(details.locator("pre")).to_contain_text("SIMULATOR_PREVIOUS_HASH")
    for width in (1440, 390):
        page.set_viewport_size({"width": width, "height": 950})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []
