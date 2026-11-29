"""Synthetic application configuration; vendor authentication responses are intercepted.

No vendor traffic, real account, device discovery or hardware commands.
"""

from conftest import login
from playwright.sync_api import expect


def open_connection(page, origin):
    page.goto(origin + "/#settings/main/connections")
    page.get_by_role("button", name="+ Add vendor account", exact=True).click()
    page.get_by_role("dialog").get_by_role("button").filter(
        has=page.locator(".vendor-wordmark", has_text="Deye")
    ).click()
    return page.get_by_role("dialog")


def configure(page, dialog):
    dialog.get_by_role("button", name="Application setup · administrator", exact=True).click()
    dialog.get_by_label("App ID", exact=True).fill("SYNTHETIC-APP-ID")
    dialog.get_by_label("App Secret", exact=True).fill("SYNTHETIC-APP-SECRET")
    dialog.get_by_role("checkbox").check()
    dialog.get_by_role("button", name="Save application configuration", exact=True).click()
    expect(dialog).to_contain_text("Configured · individual account access has not been verified.")
    expect(dialog.get_by_label("App ID", exact=True)).to_have_value("")
    expect(dialog.get_by_label("App Secret", exact=True)).to_have_value("")


def test_application_setup_region_and_disable_are_real_fixture_mutations(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    dialog = open_connection(page, origin)
    configure(page, dialog)
    for width in (1600, 1024, 430):
        page.set_viewport_size({"width": width, "height": 1000})
        expect(dialog.get_by_label("App Secret", exact=True)).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        box = dialog.bounding_box()
        assert box["x"] >= 0 and box["x"] + box["width"] <= width + 1
    dialog.get_by_label("Application region", exact=True).select_option("am")
    expect(dialog).to_contain_text("User connections are not enabled")
    dialog.get_by_label("Application region", exact=True).select_option("eu")
    dialog.get_by_role("checkbox").check()
    dialog.get_by_role("button", name="Disable application in this region", exact=True).click()
    expect(dialog).to_contain_text("User connections are not enabled")
    dialog.get_by_role("button", name="Back to account connection", exact=True).click()
    dialog.get_by_label("Account region", exact=True).select_option("eu")
    expect(dialog.locator("input")).to_have_count(0)


def test_mobile_account_cards_expose_actions_without_horizontal_scrolling(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": 430, "height": 932})
    page.goto(origin + "/#settings/main/connections")
    table = page.locator('[data-view="vendor-accounts"] table')
    expect(table).to_be_visible()
    assert table.bounding_box()["width"] <= 430
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    scroller = table.locator("..")
    assert scroller.evaluate("el => el.scrollWidth <= el.clientWidth + 1")
    action = table.get_by_role("button", name="Account actions:", exact=False).first
    expect(action).to_be_visible()
    action.click()
    expect(page.get_by_role("dialog").get_by_role("button", name="Check connection")).to_be_visible()


def test_email_password_auth_diagnostics_and_retry_without_fake_inventory(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    dialog = open_connection(page, origin)
    configure(page, dialog)
    dialog.get_by_role("button", name="Back to account connection", exact=True).click()
    expect(dialog.get_by_label("Account region", exact=True)).to_have_value("eu")
    expect(dialog.locator("input")).to_have_count(2)
    expect(dialog.locator('input[type="password"]')).to_have_count(1)
    expect(dialog).not_to_contain_text("App Secret")
    details = dialog.locator(".deye-authentication-detail")
    expect(details).to_be_hidden()
    requests = []
    private = "SYNTHETIC-VENDOR-DETAIL token=PRIVATE"

    def authenticate(route):
        requests.append(route.request.post_data_json)
        if len(requests) <= 2:
            first = len(requests) == 1
            # The second response simulates a diagnostic that violates the API's bounded contract.
            route.fulfill(status=400, json={
                "detail": "deye_authentication_failed",
                "error": "deye_token_response_invalid" if first else "deye_authentication_failed",
                "diagnostic": {
                    "operation": "AUTHENTICATION",
                    "stage": "BUSINESS_RESPONSE",
                    "http_status": 200 if first else 799,
                    "vendor_code": "1000000" if first else private,
                    "code_state": "PRESENT",
                },
            })
        else:
            route.fulfill(
                status=201,
                json={
                    "id": "SYNTHETIC-ONLY",
                    "state": "AUTHENTICATED",
                    "inventory_synced": False,
                    "write_enabled": False,
                },
            )

    page.route("**/api/connections/deye", authenticate)
    email = dialog.get_by_label("Deye email", exact=True)
    password = dialog.get_by_label("Deye password", exact=True)
    region = dialog.get_by_label("Account region", exact=True)
    submit = dialog.get_by_role("button", name="Authenticate & link", exact=True)
    email.fill("synthetic@example.invalid")

    password.fill("SYNTHETIC-PASSWORD")
    submit.click()
    expect(details).to_be_visible()
    expect(details).to_have_text("EMEA / APAC · HTTP 200 · Deye code 1000000")
    expect(dialog.get_by_role("alert")).to_have_text(
        "Deye returned an incomplete authentication response. SolarOne did not save the connection."
    )
    expect(password).to_have_value("")
    expect(email).to_have_value("synthetic@example.invalid")
    expect(region).to_be_enabled()
    expect(submit).to_be_enabled()

    password.fill("SYNTHETIC-PASSWORD")
    submit.click()
    expect(details).to_have_text("EMEA / APAC")
    expect(page.locator("body")).not_to_contain_text(private)
    expect(password).to_have_value("")
    expect(email).to_have_value("synthetic@example.invalid")
    expect(submit).to_be_enabled()

    password.fill("SYNTHETIC-PASSWORD")
    submit.click()
    expect(dialog).not_to_be_visible()
    expect(page.locator("body")).to_contain_text(
        "Inventory has not been synchronized; control is not enabled."
    )
    assert len(requests) == 3
    expected = {
        "region": "eu", "application_revision": requests[0]["application_revision"],
        "email": "synthetic@example.invalid", "password": "SYNTHETIC-PASSWORD", "integration_id": None,
    }
    assert expected["application_revision"]
    assert requests == [expected] * 3
