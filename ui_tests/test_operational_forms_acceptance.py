"""Real local form requests against the isolated simulator, never customer data."""

from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


def screenshot(page, name):
    folder = Path(__file__).resolve().parents[1] / "work" / "qa-audit"
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / name), full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 2")


@pytest.mark.parametrize("width", [1600, 390])
def test_plan_create_refresh_pause_and_populated_layout(browser_page, width):
    page, origin = browser_page
    login(page, origin)
    page.set_viewport_size({"width": width, "height": 1000})
    page.goto(origin + "/#incidents/plans")
    page.get_by_role("button", name="+ New preventive plan", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Plan name", exact=True).fill("SIMULATOR monthly inspection")
    dialog.get_by_label("First due date", exact=True).fill("2099-01-01")
    dialog.get_by_label("Standard operating instructions", exact=True).fill("Inspect fixture only")
    expect(dialog.get_by_label("Devices", exact=True)).to_have_value("")
    with page.expect_response(
        lambda r: r.url.endswith("/workbench/maintenance_plan") and r.request.method == "POST"
    ) as saved:
        dialog.get_by_role("button", name="Create plan", exact=True).click()
    assert saved.value.status == 200
    row = page.get_by_role("row").filter(has_text="SIMULATOR monthly inspection")
    expect(row).to_have_count(1)
    row.get_by_role("button", name="Pause", exact=True).click()
    expect(row.get_by_role("button", name="Enable", exact=True)).to_be_visible()
    expect(row).to_contain_text("Paused")
    expect(row).to_contain_text("Whole plant")
    expect(page.locator(".maintenance-kpi-grid")).to_contain_text("Enabled: 0/1")
    screenshot(page, f"maintenance-plan-{width}.png")


def test_firmware_request_saves_refreshes_without_dispatch(browser_page):
    page, origin = browser_page
    login(page, origin)
    page.goto(origin + "/#incidents/firmware")
    page.get_by_role("button", name="+ Stage OTA Upgrade", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Devices", exact=True).select_option("SIM-DEVICE-0")
    dialog.get_by_label("Target version", exact=True).fill("SIMULATOR-v2")
    dialog.get_by_label("SHA-256 hash (64 hex)", exact=True).fill("a" * 64)
    dialog.get_by_label("Release reference", exact=True).fill("SIMULATOR-NO-BINARY")
    dialog.get_by_label("Safety notes", exact=True).fill("api_key=SYNTHETIC-UI-SECRET")
    with page.expect_response(lambda r: r.url.endswith("/maintenance/firmware/stage")) as saved:
        dialog.get_by_role("button", name="Save request", exact=True).click()
    assert saved.value.status == 201
    assert saved.value.json()["applied_to_device"] is False
    expect(page.get_by_role("dialog")).not_to_be_visible()
    row = page.get_by_role("row").filter(has_text="SIMULATOR-v2")
    expect(row).to_have_count(1)
    expect(row).to_contain_text("Saved · not sent to device")
    row.get_by_role("button", name="Details", exact=True).click()
    expect(page.get_by_role("dialog")).to_contain_text("[REDACTED]")
    expect(page.get_by_role("dialog")).not_to_contain_text("SYNTHETIC-UI-SECRET")
    assert page.request.get(origin + "/api/commands").json() == []
    screenshot(page, "maintenance-firmware-request.png")


def test_incident_export_uses_filter_and_clears_old_detail(browser_page):
    page, origin = browser_page
    login(page, origin)
    page.goto(origin + "/#incidents/main")
    page.get_by_role("button", name="+ Create alert", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Name", exact=True).fill("SIMULATOR filtered alert")
    dialog.get_by_label("Description", exact=True).fill("Synthetic incident notes")
    dialog.get_by_role("button", name="Save", exact=True).click()
    expect(page.locator('.incident-directory')).to_contain_text('SIMULATOR filtered alert')
    page.get_by_label("Search", exact=True).fill("filtered")
    page.locator('.incident-period > summary').click()
    page.get_by_label("Assignment", exact=True).select_option("unassigned")
    page.get_by_role("button", name="Apply filters", exact=True).click()
    with page.expect_download() as downloaded, page.expect_request("**/api/incidents/export?**") as exported:
        page.get_by_role("button", name="Export CSV", exact=True).click()
    assert parse_qs(urlsplit(exported.value.url).query) == {"q": ["filtered"], "unassigned": ["true"]}
    assert "SIMULATOR filtered alert" in Path(downloaded.value.path()).read_text()
    page.get_by_label("Search", exact=True).fill("no-matching-incident")
    page.get_by_role("button", name="Apply filters", exact=True).click()
    expect(page.locator(".incident-directory").get_by_text("No matching alerts", exact=True)).to_be_visible()
    expect(page.get_by_role("heading", name="SIMULATOR filtered alert", exact=True)).to_have_count(0)
    expect(page.get_by_role("button", name="Save response", exact=True)).to_have_count(0)


def test_work_export_and_out_of_order_detail(browser_page):
    page, origin = browser_page
    login(page, origin)
    page.goto(origin + "/#incidents/jobs")
    page.get_by_role("button", name="+ Create work order", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Work title", exact=True).fill("SIMULATOR export inspection")
    expect(dialog.get_by_label("Devices", exact=True)).to_have_value("")
    dialog.get_by_role("button", name="Create work order", exact=True).click()
    expect(page.get_by_role("heading", name="SIMULATOR export inspection", exact=True)).to_be_visible()
    page.get_by_label("Search work", exact=True).fill("inspection")
    page.get_by_role("button", name="Filter work", exact=True).click()
    with page.expect_download() as downloaded:
        page.get_by_role("button", name="Export CSV", exact=True).click()
    assert "SIMULATOR export inspection" in Path(downloaded.value.path()).read_text()
    pending = []

    def hold(route):
        pending.append((route, route.fetch()))

    page.route("**/api/maintenance/work-orders/*", hold)
    page.locator(".record-button").filter(has_text="SIMULATOR export inspection").click()
    page.wait_for_function("document.querySelector('.workbench-layout')?.textContent.includes('Loading')")
    page.get_by_label("Search work", exact=True).fill("no-matching-work")
    page.get_by_role("button", name="Filter work", exact=True).click()
    expect(page.get_by_text("No work matches these filters.", exact=True)).to_be_visible()
    assert len(pending) == 1
    route, response = pending[0]
    route.fulfill(response=response)
    page.wait_for_load_state("networkidle")
    expect(page.get_by_role("heading", name="SIMULATOR export inspection", exact=True)).to_have_count(0)
    expect(page.get_by_role("button", name="Update status / assignment", exact=True)).to_have_count(0)
