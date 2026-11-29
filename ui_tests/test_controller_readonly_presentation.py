"""Read-only mode stays distinct from simulator acceptance; never physical writes."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width,theme", [("en", 1440, "light"), ("vi", 390, "dark")])
def test_readonly_controller_keeps_preview_but_cannot_offer_confirm(browser_page, language, width, theme):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})

    def me(route):
        response = route.fetch()
        body = response.json()
        body["writes_enabled"] = False
        route.fulfill(response=response, json=body)

    def control(route):
        response = route.fetch()
        body = response.json()
        body["safety"]["controller_writes_enabled"] = False
        stamp = datetime.now(timezone.utc)
        body["device"]["vendor_report"] = {"serial": body["device"]["serial_number"], "battery_soc_pct": 0}
        body["device"]["vendor_receipt"] = {
            "received_at": stamp.isoformat(), "receipt_valid_until": (stamp + timedelta(minutes=5)).isoformat(),
            "receipt_expired": False,
        }
        route.fulfill(response=response, json=body)

    plans = []
    commands = []

    def preview(route):
        body = route.request.post_data_json
        plans.append(body)
        route.fulfill(
            json={
                "id": "SIMULATOR-READONLY-PREVIEW",
                "digest": "SIMULATOR-ONLY",
                "intent": body["intent"],
                "previous": {"value": 20},
                "expected": {"value": 21},
                "risks": [],
                "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
            }
        )

    def reject_command(route):
        if route.request.method == "POST":
            commands.append(route.request.post_data_json)
            route.fulfill(status=409, json={"error": "SIMULATOR_UNEXPECTED_COMMAND"})
        else:
            route.continue_()

    page.route("**/api/me", me)
    page.route("**/api/control/device-state/*", control)
    page.route("**/api/plans", preview)
    page.route("**/api/commands", reject_command)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.goto(origin + "/#operations/main/control")
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    vi = language == "vi"
    checks = page.locator(".control-readiness-checks")
    expect(checks).not_to_have_attribute("open", "")
    checks.locator("summary").press("Enter")
    expect(checks.get_by_text("Công tắc gửi lệnh máy chủ" if vi else "Server command setting", exact=True)).to_be_visible()
    expect(checks.get_by_text("Đang tắt" if vi else "Disabled", exact=True)).to_be_visible()
    expect(checks.get_by_text("Nghiệm thu thiết bị" if vi else "Device commissioning", exact=True)).to_be_visible()
    expect(checks.get_by_text("Quyền trong SolarOne" if vi else "SolarOne access", exact=True)).to_be_visible()
    page.locator(".control-diagnostics > summary").click()
    expect(page.locator(".control-reported-readings").get_by_role("cell", name="0 %", exact=True)).to_be_visible()
    page.locator(".control-diagnostics > summary").click()
    panel = select_control_function(page, "SET_MAX_CHARGE_CURRENT")
    expect(panel.locator(".control-readonly-state")).to_contain_text(
        "Chỉ xem trước" if vi else "Preview only"
    )
    action = page.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True)
    expect(action).to_be_enabled()
    action.click()
    dialog = page.locator("#dialog")
    dialog.get_by_label("Giá trị mới (A)" if vi else "New value (A)", exact=True).fill("21")
    dialog.get_by_role(
        "button", name="Kiểm tra & xem trước" if vi else "Validate & preview", exact=True
    ).click()
    expect(dialog.locator(".control-readonly-state")).to_be_visible()
    confirm = dialog.get_by_role("button", name="Xác nhận gửi lệnh" if vi else "Confirm and send", exact=True)
    dialog.get_by_role("checkbox").check()
    expect(confirm).to_be_disabled()
    page.clock.install()
    page.clock.run_for(1100)
    expect(confirm).to_be_disabled()  # Deadline ticks must not re-enable it.
    # Even a synthetic DOM re-enable cannot bypass the shared handler's mode check.
    confirm.evaluate("button=>{button.disabled=false;button.click()}")
    expect(dialog.locator(".control-readonly-state")).to_be_visible()
    assert len(plans) == 1 and not commands
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
@pytest.mark.parametrize("acceptance", [False, None, "true", 1, "MISSING"])
def test_invalid_selected_acceptance_cannot_borrow_another_functions_ready_state(
    browser_page, language, width, acceptance
):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})

    def control(route):
        response = route.fetch()
        body = response.json()
        body["control_implementation"] = "implemented"
        template = next(
            capability
            for capability in body["intent_capabilities"]
            if capability["intent"] == "SET_MAX_CHARGE_CURRENT"
        )
        # Keep the raw VERIFIED metadata and another valid capability: the
        # selected function must still respect its own evaluated acceptance.
        body["intent_capabilities"] = [
            {**template, "intent": "SET_MAX_CHARGE_CURRENT", "acceptance_valid": acceptance},
            {**template, "intent": "SET_MAX_DISCHARGE_CURRENT", "acceptance_valid": True},
        ]
        if acceptance == "MISSING":
            body["intent_capabilities"][0].pop("acceptance_valid")
        body["safety"]["hardware_accepted"] = True
        route.fulfill(response=response, json=body)

    requests = []
    page.route("**/api/control/device-state/*", control)
    page.on(
        "request",
        lambda request: (
            requests.append(request.url)
            if request.method == "POST" and request.url.endswith(("/api/plans", "/api/commands"))
            else None
        ),
    )
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    vi = language == "vi"
    page.goto(origin + "/#operations/main/control")
    select_control_function(page, "SET_MAX_CHARGE_CURRENT")
    expect(
        page.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True)
    ).to_have_count(0)
    expect(page.locator(".control-action-body").get_by_role("button", name="Lập phiếu kiểm tra điều khiển" if vi else "Create control review work order")).to_be_visible()
    expect(page.locator(".control-action-body .badge")).to_have_text("Chưa khả dụng" if vi else "Unavailable")
    select_control_function(page, "SET_MAX_DISCHARGE_CURRENT")
    expect(
        page.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True)
    ).to_be_enabled()

    page.get_by_label("Phạm vi nhà máy" if vi else "Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    page.locator('[data-plant-supporting] > summary').click()
    inspector = page.locator(".overview-control-inspector")
    inspector.get_by_label("Thao tác cần xem" if vi else "Action to inspect", exact=True).select_option(
        "SET_MAX_CHARGE_CURRENT"
    )
    expect(inspector.locator(".badge")).to_have_text("Chưa sẵn sàng" if vi else "Not ready")
    expect(
        inspector.get_by_role("button", name="Xem trước thay đổi" if vi else "Preview change", exact=True)
    ).to_have_count(0)
    assert not requests
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")


def test_view_only_plant_share_cannot_open_preview_even_for_verified_equipment(browser_page):
    page, origin = browser_page
    def control(route):
        response = route.fetch()
        body = response.json()
        body['safety']['scope_control_allowed'] = False
        route.fulfill(response=response, json=body)
    page.route('**/api/control/device-state/*', control)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main/control')
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    expect(panel.get_by_role('button', name='Preview change', exact=True)).to_be_disabled()
    expect(panel).to_contain_text('view-only access')
    assert page.request.get(origin + '/api/commands').json() == []
