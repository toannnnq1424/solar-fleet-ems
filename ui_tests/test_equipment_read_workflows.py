from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_equipment_reads_retry_from_the_normal_tabs(browser_page, language, width):
    page, origin = browser_page
    vi = language == "vi"
    login(page, origin)
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(origin + "/#devices/main")
    page.get_by_label("Phạm vi nhà máy" if vi else "Plant scope", exact=True).select_option("SIM-SITE-0")
    nav = page.get_by_role("navigation", name="Không gian thiết bị" if vi else "Equipment workspace")
    content = page.locator("#content")
    retry = content.get_by_role("button", name="Thử lại" if vi else "Try again", exact=True)
    timestamp = "2026-11-12T16:00:00+00:00"
    network_reads, firmware_reads, documentation_reads = [], [], []

    def logger(route):
        network_reads.append(route.request.url)
        if len(network_reads) == 1:
            route.fulfill(status=503, json={"detail": "fixture_unavailable"})
            return
        route.fulfill(json={"site_id": "SIM-SITE-0", "profiles": [], "agents": [
            {"id": "fixture-agent", "enabled": True, "last_upload_received_at": timestamp},
            {"id": "fixture-legacy", "last_heartbeat": timestamp, "last_seen": timestamp},
            {"id": "fixture-internal", "enabled": True, "local_collector": True},
        ], "local_agent": {"connected": None}})

    def firmware(route):
        firmware_reads.append(route.request.url)
        if len(firmware_reads) == 1:
            route.fulfill(status=503, json={"detail": "fixture_unavailable"})
            return
        response = route.fetch()
        result = response.json()
        row, = result["devices"]
        row.update(current_firmware="RECORDED-1", reported_information={
            "device_id": row["device_id"], "source": "VENDOR_REPORTED", "control_eligible": False,
            "received_at": timestamp, "firmware_read": True, "firmware": [{"number": 1, "version": "V1.2.3"}],
        })
        route.fulfill(response=response, json=result)

    def documentation(route):
        documentation_reads.append(route.request.url)
        if len(documentation_reads) == 1:
            route.fulfill(status=503, json={"detail": "fixture_unavailable"})
        elif len(documentation_reads) == 2:
            route.fulfill(json={"device_id": "SIM-DEVICE-0", "documents": [
                {"kind": "protocol", "title": "Fixture protocol", "url": "https://example.invalid/protocol"},
                {"title": "Wrong scheme", "url": "javascript:alert(1)"},
            ]})
        else:
            route.fulfill(status=403, json={"detail": "site_access_denied"})

    page.route("**/api/sites/*/network-status", logger)
    page.route("**/api/fleet/firmware-matrix*", firmware)
    page.route("**/api/devices/*/documentation", documentation)
    nav.get_by_role("button", name="Bộ thu thập & mạng" if vi else "Collectors & network", exact=True).click()
    expect(content.get_by_role("alert")).to_have_text(
        "Chưa tải được trạng thái mạng." if vi else "Could not load network status.")
    retry.focus()
    page.keyboard.press("Enter")
    network = content.locator(".network-reference")
    receipt_row = network.get_by_role("row").filter(has_text="fixture-agent")
    expect(receipt_row.locator("time")).to_have_attribute("datetime", timestamp)
    expect(network.get_by_role("row").filter(has_text="fixture-legacy")).to_contain_text(
        "Chưa ghi nhận" if vi else "None recorded")
    expect(network.get_by_role("row").filter(has_text="fixture-internal")).to_contain_text(
        "Bộ thu nội bộ" if vi else "Internal collector")
    expect(network.locator(".fact").filter(has_text="Kết nối hiện tại" if vi else "Current connectivity")).to_contain_text(
        "Chưa xác định" if vi else "Unknown")
    assert network_reads == [origin + "/api/sites/SIM-SITE-0/network-status"] * 2
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    inventory_reads = []
    page.on("request", lambda req: inventory_reads.append(req.url) if "/fleet/devices-overview" in req.url else None)
    software_tab = nav.get_by_role("button", name="Phần mềm thiết bị" if vi else "Equipment software", exact=True)
    software_tab.click()
    expect(content.get_by_role("alert").filter(has_text=(
        "Chưa tải được phiên bản phần mềm thiết bị." if vi else "Could not load equipment software versions."))).to_be_visible()
    expect(content.get_by_role("button", name=(
        "Yêu cầu nâng cấp phần mềm" if vi else "Firmware requests"), exact=True)).to_be_visible()
    retry.focus()
    page.keyboard.press("Enter")
    versions = content.locator(".equipment-firmware-details")
    expect(versions.get_by_text("V1.2.3", exact=True)).to_be_visible()
    expect(content).to_contain_text("RECORDED-1")
    expect(content).to_contain_text("danh mục phát hành có chữ ký" if vi else "signed vendor release manifest")
    assert len(firmware_reads) == 2
    assert all(parse_qs(urlsplit(url).query) == {"site_id": ["SIM-SITE-0"]} for url in firmware_reads)
    assert inventory_reads == []
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    content.get_by_role("button", name=(
        "Kiểm tra model và phiên bản" if vi else "Inspect model and versions")).click()
    expect(content.get_by_label(
        "Thiết bị cần xem thông số" if vi else "Equipment parameters to inspect")).to_have_value("SIM-DEVICE-0")

    documents_tab = nav.get_by_role("button", name="Tài liệu" if vi else "Documents", exact=True)
    documents_tab.click()
    docs = content.locator(".vendor-documentation")
    expect(docs.get_by_role("alert")).to_have_text(
        "Chưa tải được tài liệu." if vi else "Could not load documentation.")
    retry.focus()
    page.keyboard.press("Enter")
    link = docs.get_by_role("link", name=(
        "Tài liệu giao thức Fixture protocol" if vi else "Protocol documentation Fixture protocol"), exact=True)
    expect(link).to_have_attribute("aria-description", "Mở trong thẻ mới" if vi else "Opens in a new tab")
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    expect(docs.get_by_role("link")).to_have_count(1)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")

    software_tab.click()
    documents_tab.click()
    expect(docs.get_by_role("alert")).to_contain_text(
        "kiểm tra nhà máy hoặc thiết bị đã chọn" if vi else "Check the selected plant or equipment")
    expect(docs.get_by_role("link")).to_have_count(0)
    expect(retry).to_have_count(0)
    assert documentation_reads == [origin + "/api/devices/SIM-DEVICE-0/documentation"] * 3
    assert page.request.get(origin + "/api/commands").json() == []


def test_equipment_firmware_draft_appears_in_maintenance_with_its_saved_status(browser_page):
    page, origin = browser_page
    login(page, origin)
    page.goto(origin + "/#devices/main")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.get_by_role("button", name="Equipment software", exact=True).click()
    page.get_by_role("button", name="Firmware requests", exact=True).click()
    page.get_by_role("button", name="+ Add record", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Name", exact=True).fill("Fixture maintenance draft")
    dialog.get_by_label("Device", exact=True).select_option("SIM-DEVICE-0")
    dialog.get_by_label("Target version", exact=True).fill("FIXTURE-V2")
    dialog.get_by_label("Firmware package SHA-256", exact=True).fill("a" * 64)
    dialog.get_by_label("Vendor release reference", exact=True).fill("FIXTURE-NO-BINARY")
    dialog.get_by_label("Maintenance time (this computer timezone)", exact=True).fill("2099-01-01T09:30")
    with page.expect_response(lambda response: response.url.endswith("/workbench/firmware_request")) as saved:
        dialog.get_by_role("button", name="Save", exact=True).click()
    assert saved.value.status == 200
    assert saved.value.json()["applied_to_device"] is False
    expect(page.get_by_role("row").filter(has_text="Fixture maintenance draft")).to_have_count(1)

    page.goto(origin + "/#incidents/firmware")
    row = page.get_by_role("row").filter(has_text="FIXTURE-V2")
    expect(row).to_contain_text("Draft saved · awaiting the device integration contract")
    row.get_by_role("button", name="Details", exact=True).click()
    expect(page.get_by_role("dialog")).to_contain_text("FIXTURE-NO-BINARY")
    assert page.request.get(origin + "/api/commands").json() == []
