"""Real local API save/reload plus masked failures and stale editor conflicts."""

import pytest
from conftest import login
from playwright.sync_api import expect


def open_editor(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#settings/main/site_config")
    expect(page.get_by_role("button", name="Save advisory configuration", exact=True)).to_be_visible()
    return page


def test_planning_boundary_save_reload_without_dispatch(browser_page):
    page = open_editor(browser_page)
    meter = page.get_by_label("Measurement boundary device", exact=True)
    value = meter.locator("option").nth(1).get_attribute("value")
    meter.select_option(value)
    page.get_by_role("button", name="Save advisory configuration", exact=True).click()
    expect(page.get_by_role("status")).to_contain_text("Advisory configuration saved; no commands sent.")
    page.reload()
    expect(page.get_by_label("Measurement boundary device", exact=True)).to_have_value(value)
    expect(page.get_by_label("Advisory planning device", exact=True)).to_have_value("")


@pytest.mark.parametrize("language", ["en", "vi"])
def test_planning_conflict_preserves_inputs_and_disables_retry(browser_page, language):
    page = open_editor(browser_page)
    _, origin = browser_page
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    editor = page.locator(".planning-editor")
    capacity = editor.get_by_label("Dung lượng (kWh)" if language == "vi" else "Capacity (kWh)", exact=True)
    capacity.fill("17")
    requests = []

    def conflict(route):
        if route.request.method == "POST":
            requests.append(route.request.post_data_json)
            route.fulfill(status=409, json={"detail": "planning_configuration_changed_reload_required"})
        else:
            route.continue_()

    page.route("**/api/sites/*/planning-configuration", conflict)
    button = editor.get_by_role(
        "button",
        name=("Lưu cấu hình tư vấn" if language == "vi" else "Save advisory configuration"),
        exact=True,
    )
    with page.expect_response("**/api/sites/*/planning-configuration") as response:
        button.click()
    assert response.value.status == 409
    status = editor.get_by_role("status")
    expect(status).to_contain_text("Cấu hình đã thay đổi." if language == "vi" else "Configuration changed.")
    expect(status).to_contain_text("Tải lại trang" if language == "vi" else "Reload the page")
    expect(status).to_contain_text(
        "bản nhập chưa bị xóa" if language == "vi" else "inputs have been retained"
    )
    expect(editor).not_to_contain_text("planning_configuration_changed_reload_required")
    expect(capacity).to_have_value("17")
    expect(capacity).to_be_enabled()
    expect(button).to_be_disabled()
    assert len(requests) == 1
    # Editing retained values must not release the stale revision lock, even if
    # another UI action tries to invoke the save handler directly.
    capacity.fill("18")
    button.evaluate("node => node.onclick()")
    expect(button).to_be_disabled()
    expect(capacity).to_have_value("18")
    assert len(requests) == 1
    assert page.request.get(origin + "/api/commands").json() == []


def test_planning_unknown_server_error_is_masked_and_can_retry(browser_page):
    page = open_editor(browser_page)
    _, origin = browser_page
    editor = page.locator(".planning-editor")
    capacity = editor.get_by_label("Capacity (kWh)", exact=True)
    capacity.fill("17")
    endpoint = "**/api/sites/*/planning-configuration"
    page.route(endpoint, lambda route: route.fulfill(status=500, json={"detail": "SIMULATOR_PRIVATE_ERROR"}))
    button = editor.get_by_role("button", name="Save advisory configuration", exact=True)
    with page.expect_response(endpoint) as rejected:
        button.click()
    assert rejected.value.status == 500
    expect(editor.get_by_role("status")).to_contain_text("Could not complete the action")
    expect(editor).not_to_contain_text("SIMULATOR_PRIVATE_ERROR")
    expect(capacity).to_have_value("17")
    expect(button).to_be_enabled()
    page.unroute(endpoint)
    with page.expect_response(endpoint) as retried:
        button.click()
    assert retried.value.status == 200
    expect(editor.get_by_role("status")).to_contain_text("Advisory configuration saved; no commands sent.")
    expect(capacity).to_have_value("17")
    expect(button).to_be_enabled()
    assert page.request.get(origin + "/api/commands").json() == []
