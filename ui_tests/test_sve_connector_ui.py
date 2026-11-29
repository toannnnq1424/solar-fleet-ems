"""Synthetic provider presentation only; no vendor login, transport or write acceptance.

The empty, run-owned UI server supplies the real shell and modules. Provider,
account and collection responses below are synthetic; every API mutation except
the local fixture login is intercepted before it can reach even that server.
These contracts do not establish backend validation or physical acceptance.
"""

import re
from urllib.parse import urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect

pytestmark = pytest.mark.parametrize("fixture_server", ["empty"], indirect=True)

ACCOUNT_ID = "SYNTHETIC-SVE-CONNECTION"
ACCOUNT = "synthetic-sve@example.invalid"
PASSWORD = "SYNTHETIC-SVE-PASSWORD-NEVER-ECHO"
HELP = {
    "vi": (
        "Nhập tài khoản hãng và mật khẩu. Thu thập cách nhau ít nhất 300 giây. "
        "Lưu chỉ tạo cấu hình; kiểm tra kết nối và đồng bộ danh mục là các bước riêng, "
        "không cấp quyền điều khiển thiết bị."
    ),
    "en": (
        "Enter the vendor account and password. Collection is at least 300 seconds apart. "
        "Saving only creates configuration; checking access and synchronizing inventory "
        "are separate steps and do not authorize equipment control."
    ),
}


def connector_fixture(page, origin, provider_id="SVE", sample_state="PASS"):
    # Deliberately omit field_labels: account/password must use shared VI/EN
    # resources. A renamed provider exercises the same path without a brand hook.
    provider = {
        "id": provider_id,
        "implemented": True,
        "regions": ["vn"],
        "fields": ["account", "password"],
        "minimum_poll_seconds": 300,
        "identity": False,
        "discovery": "plants_devices",
        "read": "native_points",
        "write": "not_supported",
        "setup_help": HELP,
    }
    fixture = {"accounts": [], "connections": [], "mutations": [], "unexpected": []}

    def respond(route):
        request = route.request
        path = urlsplit(request.url).path
        if request.method == "GET":
            if path == "/api/providers":
                route.fulfill(json=[provider])
            elif path == "/api/accounts/overview":
                route.fulfill(json={
                    "accounts": fixture["accounts"], "keys": [], "active_keys": 0,
                })
            elif path == "/api/accounts/connection-states":
                route.fulfill(json={"connections": fixture["connections"]})
            elif path == "/api/collection":
                # This is the collection API's projection of the provider floor;
                # it does not test the backend registration/adapter calculation.
                route.fulfill(json={"connections": [{
                    "integration_id": ACCOUNT_ID, "name": "Synthetic SVE collection",
                    "minimum_interval_seconds": provider["minimum_poll_seconds"],
                    "policy": {"interval_seconds": 300, "max_devices_per_poll": 5, "revision": 0},
                    "state": {"state": "UNKNOWN", "last_attempt": None},
                }]})
            else:
                route.fallback()
            return
        if path == "/api/login" and request.method == "POST":
            route.fallback()
            return
        fixture["mutations"].append((request.method, path, request.post_data_json))
        if path == "/api/integrations" and request.method == "POST":
            body = request.post_data_json
            # Only a non-secret account projection can appear in subsequent GETs.
            fixture["accounts"] = [{
                "id": ACCOUNT_ID, "name": body["name"], "vendor": body["vendor"],
                "region": body["region"], "account": body["credentials"]["account"],
                "enabled": True, "plant_count": 0, "authentication": "PASSWORD",
                "status": {}, "diagnostic": None,
            }]
            route.fulfill(status=201, json={"id": ACCOUNT_ID})
        elif path == f"/api/integrations/{ACCOUNT_ID}/check" and request.method == "POST":
            diagnostic = {
                "state": "PASS", "checked_at": "2026-11-11T00:00:00+00:00",
                "checks": [
                    *({"key": key, "state": "PASS"} for key in (
                        "api", "authentication", "plants", "devices",
                    )),
                    {"key": "sample", "state": sample_state},
                    {"key": "control", "state": "NOT_COMMISSIONED"},
                ],
            }
            fixture["accounts"][0]["diagnostic"] = diagnostic
            route.fulfill(json=diagnostic)
        elif path == f"/api/collection/{ACCOUNT_ID}" and request.method == "POST":
            route.fulfill(json={"ok": True})
        else:
            fixture["unexpected"].append((request.method, path))
            route.fulfill(status=409, json={"detail": "fixture_disallowed_mutation"})

    page.route(origin + "/api/**", respond)
    return fixture


def open_form(page, origin, language, provider_id="SVE"):
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#settings/main/connections")
    page.get_by_role("button", name=(
        "+ Thêm tài khoản hãng" if language == "vi" else "+ Add vendor account"
    ), exact=True).click()
    picker = page.get_by_role("dialog")
    choice = picker.locator("button.choice-card").filter(has=page.locator(
        ".vendor-wordmark", has_text=re.compile("^" + re.escape(provider_id) + "$"),
    ))
    expect(choice).to_contain_text(
        "Có kết nối đọc dữ liệu" if language == "vi" else "Read connector available"
    )
    choice.focus()
    choice.press("Enter")
    expect(picker.get_by_role("heading", name=(
        "Kết nối " if language == "vi" else "Connect "
    ) + provider_id, exact=True)).to_be_visible()
    return picker


def credential_controls(dialog, language):
    return (
        dialog.get_by_label("Tài khoản hãng" if language == "vi" else "Vendor account", exact=True),
        dialog.get_by_label("Mật khẩu" if language == "vi" else "Password", exact=True),
    )


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("width", [390, 1440])
@pytest.mark.parametrize("provider_id", ["SVE", "Synthetic Read Platform"])
def test_provider_metadata_opens_localized_masked_form_without_extra_setup(
    browser_page, language, width, provider_id,
):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 1000})
    fixture = connector_fixture(page, origin, provider_id)
    dialog = open_form(page, origin, language, provider_id)
    expect(dialog.locator(".notice")).to_have_text(HELP[language])
    expect(dialog.locator("input")).to_have_count(3)  # Name, account, password only.
    expect(dialog.get_by_label("Tên" if language == "vi" else "Name", exact=True)).to_have_value(
        provider_id + " Cloud"
    )
    expect(dialog.get_by_role("combobox")).to_have_count(1)  # identity:false
    region = dialog.get_by_label("Vùng dữ liệu" if language == "vi" else "Data center", exact=True)
    expect(region).to_have_value("vn")
    expect(region.locator("option")).to_have_count(1)
    account, password = credential_controls(dialog, language)
    for control, kind, autocomplete in ((account, "text", "off"), (password, "password", "new-password")):
        expect(control).to_have_attribute("type", kind)
        expect(control).to_have_attribute("required", "")
        expect(control).to_have_attribute("autocomplete", autocomplete)
        expect(control).to_have_value("")
    assert dialog.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert not fixture["mutations"] and not fixture["unexpected"]


@pytest.mark.parametrize("language,sample_state", [("vi", "NO_DATA"), ("en", "PASS")])
def test_setup_validation_and_save_do_not_echo_password_or_accept_control(browser_page, language, sample_state):
    page, origin = browser_page
    fixture = connector_fixture(page, origin, sample_state=sample_state)
    dialog = open_form(page, origin, language)
    account, password = credential_controls(dialog, language)
    save = dialog.get_by_role("button", name=(
        "Lưu kết nối" if language == "vi" else "Save connection"
    ), exact=True)
    save.click()
    assert not fixture["mutations"]
    assert not account.evaluate("el => el.validity.valid")
    account.fill(ACCOUNT)
    save.click()
    assert not fixture["mutations"]
    assert not password.evaluate("el => el.validity.valid")
    password.fill(PASSWORD)
    expect(dialog).not_to_contain_text(PASSWORD)
    save.click()
    expect(dialog).not_to_be_visible()
    expect(page.locator("#dialog-content")).to_be_empty()
    expect(page.locator("body")).not_to_contain_text(PASSWORD)
    expect(page.locator('input[type="password"]')).to_have_count(0)
    assert fixture["mutations"] == [("POST", "/api/integrations", {
        "name": "SVE Cloud", "vendor": "SVE", "equipment_brand": None,
        "region": "vn", "identity_field": "email",
        "credentials": {"account": ACCOUNT, "password": PASSWORD}, "org_id": None,
    })]
    content = page.locator('[data-view="vendor-accounts"]')
    row = content.locator("tbody tr").filter(has=page.locator(".vendor-wordmark", has_text="SVE"))
    expect(row).to_contain_text(ACCOUNT)
    expect(row).to_contain_text(
        "Chưa có trạng thái kết nối" if language == "vi" else "Connection status unavailable"
    )
    expect(row).to_contain_text(
        "Điều khiển chưa nghiệm thu" if language == "vi" else "Control not commissioned"
    )
    expect(row).to_contain_text("0 nhà máy" if language == "vi" else "0 plants")
    diagnostic = content.locator(".detail-panel")
    diagnostic.get_by_role("button", name=(
        "Kiểm tra kết nối" if language == "vi" else "Check connection"
    ), exact=True).click()
    expect(diagnostic).to_contain_text(
        "Đã kết nối. Thiết bị mẫu chưa có số liệu." if sample_state == "NO_DATA" else "Sample read check passed"
    )
    control = diagnostic.locator(".check-result").filter(has_text=(
        "Quyền điều khiển (nếu có)" if language == "vi" else "Control readiness"
    ))
    expect(control.locator("strong")).to_have_text(
        "Chưa nghiệm thu" if language == "vi" else "Not commissioned"
    )
    assert [(method, path) for method, path, _ in fixture["mutations"]] == [
        ("POST", "/api/integrations"), ("POST", f"/api/integrations/{ACCOUNT_ID}/check"),
    ]
    assert not fixture["unexpected"]
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language", ["vi", "en"])
def test_open_connections_updates_after_collection_without_a_manual_sync(browser_page, language):
    page, origin = browser_page
    fixture = connector_fixture(page, origin)
    dialog = open_form(page, origin, language)
    account, password = credential_controls(dialog, language)
    account.fill(ACCOUNT)
    password.fill(PASSWORD)
    dialog.get_by_role("button", name="Lưu kết nối" if language == "vi" else "Save connection", exact=True).click()
    row = page.locator('[data-view="vendor-accounts"] tbody tr').filter(has_text=ACCOUNT)
    expect(row).to_contain_text("Chưa đồng bộ" if language == "vi" else "Not synced")
    action = row.get_by_role("button")
    action.focus()
    fixture["accounts"][0]["plant_count"] = 1
    stamp = page.evaluate("new Date().toISOString()")
    fixture["connections"] = [{"integration_id": ACCOUNT_ID, "enabled": True,
        "state": "CONNECTED", "last_success": stamp, "collection_interval_seconds": 300}]
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
        detail: {type: 'changes', changes: [{site_id: 'new-sve-site', topic: 'plants'}]}
    }))""")
    expect(row).to_contain_text("1 nhà máy" if language == "vi" else "1 plants")
    expect(row).to_contain_text("Đã hoàn tất lượt đọc" if language == "vi" else "Read cycle completed")
    expect(row.locator("solar-connection-state-view")).to_have_text("Đã kết nối" if language == "vi" else "Connected")
    expect(action).to_be_focused()
    fixture["accounts"][0]["status"] = {
        "state": "ERROR", "read_stage": "DISCOVERY",
        "vendor_diagnostic": {"operation": "AUTHENTICATION", "vendor_code": "TEST123"},
    }
    fixture["connections"][0]["state"] = "ERROR"
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
        detail: {type: 'changes', changes: [{site_id: 'new-sve-site', topic: 'collection'}]}
    }))""")
    expect(row).to_contain_text("Xác thực với hãng bị lỗi" if language == "vi" else "Vendor authentication failed")
    expect(row).not_to_contain_text("TEST123")
    expect(action).to_be_focused()
    assert len(fixture["mutations"]) == 1
    assert not fixture["unexpected"]
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language", ["vi", "en"])
def test_cancelling_setup_discards_credentials_without_linking(browser_page, language):
    page, origin = browser_page
    fixture = connector_fixture(page, origin)
    dialog = open_form(page, origin, language)
    account, password = credential_controls(dialog, language)
    account.fill(ACCOUNT)
    password.fill(PASSWORD)
    dialog.get_by_role("button", name="Hủy" if language == "vi" else "Cancel", exact=True).click()
    expect(dialog).not_to_be_visible()
    expect(page.locator("#dialog-content")).to_be_empty()
    expect(page.locator("body")).not_to_contain_text(PASSWORD)
    # Reopen via the unlinked-vendor directory.
    disclosure = page.locator(".account-unlinked")
    if disclosure.get_attribute("open") is None:
        disclosure.locator("summary").click()
    page.get_by_role("button", name="Kết nối SVE" if language == "vi" else "Connect SVE", exact=True).click()
    account, password = credential_controls(dialog, language)
    expect(account).to_have_value("")
    expect(password).to_have_value("")
    assert not fixture["accounts"] and not fixture["mutations"] and not fixture["unexpected"]


@pytest.mark.parametrize("language", ["vi", "en"])
def test_collection_floor_rejects_shorter_interval_without_sending_request(browser_page, language):
    page, origin = browser_page
    fixture = connector_fixture(page, origin)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.goto(origin + "/#reports/main/collection")
    page.locator("#content").get_by_role("button", name=(
        "Chỉnh sửa" if language == "vi" else "Edit"
    ), exact=True).click()
    dialog = page.get_by_role("dialog")
    interval = dialog.get_by_label("Chu kỳ (giây)" if language == "vi" else "Interval (seconds)", exact=True)
    expect(interval).to_have_value("300")
    expect(interval).to_have_attribute("min", "300")
    expect(interval).to_have_attribute("max", "3600")
    interval.fill("299")
    dialog.get_by_role("button", name="Lưu" if language == "vi" else "Save", exact=True).click()
    assert interval.evaluate("el => el.validity.rangeUnderflow")
    assert not fixture["mutations"]
    interval.fill("300")
    dialog.get_by_role("button", name="Lưu" if language == "vi" else "Save", exact=True).click()
    expect(dialog).not_to_be_visible()
    assert fixture["mutations"] == [("POST", f"/api/collection/{ACCOUNT_ID}", {
        "revision": 0, "interval_seconds": 300, "max_devices_per_poll": 5,
    })]
    assert not fixture["unexpected"]
    assert page.request.get(origin + "/api/commands").json() == []
