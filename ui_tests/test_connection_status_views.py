"""Isolated VI/EN connection states, vendor zero and mounted expiry contracts."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_map_connection_operation_and_vendor_zero_expire_independently(browser_page, language, width):
    page, origin = browser_page
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){}};")
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    now = datetime.now(timezone.utc)
    source = {"received_at": now.isoformat(), "receipt_expired": False,
              "receipt_valid_until": (now + timedelta(seconds=30)).isoformat(),
              "source_timestamp": now.isoformat(), "source_clock_state": "CURRENT", "measurement_fresh": True,
              "measurement_valid_until": (now + timedelta(seconds=5)).isoformat()}
    connection = {"integration_id": "SIM-CONNECTION", "enabled": True, "state": "CONNECTED",
                  "last_success": (now - timedelta(seconds=710)).isoformat(),
                  "collection_interval_seconds": 300,
                  "connection_valid_until": (now + timedelta(seconds=10)).isoformat()}
    plant = {"id": "SIM-SITE-0", "name": "SIM zero plant", "vendor": "SIMULATOR", "latitude": 10.5,
             "longitude": 106.5, "alert_count": 0, "current_power_kw": 0, "power_source": "VENDOR_REPORTED",
             "today_yield_kwh": 0, "vendor_reading": source,
             "power_reading": source, "cloud_connections": [connection], "status": "UNKNOWN",
             "operating_status": {"state": "WORKING", "received_at": now.isoformat(),
                                  "receipt_valid_until": (now + timedelta(seconds=2)).isoformat()}}
    requests = []
    page.route("**/fleet/map-data", lambda route: route.fulfill(json={"plants": [plant]}))
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider": "offline"}))
    page.clock.install(time=now)
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(origin + "/#plants/map")
    detail = page.locator(".map-site-detail")
    expect(detail).to_contain_text("Đã kết nối" if language == "vi" else "Connected")
    expect(detail).to_contain_text("Hãng: đang chạy" if language == "vi" else "Vendor: running")
    expect(detail).to_contain_text("0 kW")
    expect(detail).to_contain_text("0 kWh")
    search = page.get_by_label("Tìm nhà máy" if language == "vi" else "Find a plant", exact=True)
    search.fill("SIM zero")
    marker = page.locator(".geo-marker.selected")
    expect(marker).to_have_class("geo-marker geo-online selected")
    camera = page.locator(".geographic-map").get_attribute("viewBox")
    page.on("request", lambda request: requests.append(request.method))
    page.clock.run_for(3000)
    expect(detail).to_contain_text("Có số liệu hãng" if language == "vi" else "Vendor readings available")
    expect(marker).to_have_class("geo-marker geo-normal selected")
    page.clock.run_for(4000)
    expect(detail).to_contain_text("Chờ số liệu nhà máy" if language == "vi" else "Awaiting plant readings")
    expect(detail).to_contain_text("Đã kết nối" if language == "vi" else "Connected")
    expect(detail.locator(".map-detail-metrics")).not_to_contain_text("0 kW")
    expect(detail.locator(".map-detail-metrics")).not_to_contain_text("0 kWh")
    expect(marker).to_have_class("geo-marker geo-unknown selected")
    page.clock.run_for(4000)
    expect(detail).to_contain_text("Trạng thái kết nối đã cũ" if language == "vi" else "Connection status expired")
    expect(search).to_be_focused()
    expect(search).to_have_value("SIM zero")
    expect(page.locator(".geographic-map")).to_have_attribute("viewBox", camera)
    assert not requests
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_topology_vendor_zero_never_uses_canonical_unverified_as_connection_label(browser_page, language, width):
    page, origin = browser_page
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){}};")
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    now = datetime.now(timezone.utc)
    node = {"id": "SIM-ZERO", "site_id": "SIM-SITE-0", "vendor_id": "SIM-ZERO-SERIAL", "type": "INVERTER",
            "status": "ONLINE", "power_kw": None, "reading_channels": {"power_kw": {"quality": "UNVERIFIED"}},
            "vendor_report": {"ac_kw": 0}, "vendor_receipt": {"received_at": now.isoformat(),
                "receipt_expired": False, "receipt_valid_until": (now + timedelta(seconds=3)).isoformat()},
            "account_connection": {"enabled": True, "state": "CONNECTED", "last_success": now.isoformat(),
                                   "collection_interval_seconds": 300}}
    page.route("**/topology-detail", lambda route: route.fulfill(json={
        "site": {"id": "SIM-SITE-0", "name": "SIM Plant"}, "nodes": [node], "edges": [], "records": []}))
    page.clock.install(time=now)
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(origin + "/#topology/main")
    item = page.locator('.system-equipment-card[data-device-id="SIM-ZERO"]')
    inspector = page.locator(".system-topology-inspector")
    expect(item).to_contain_text("Thiết bị trực tuyến" if language == "vi" else "Equipment online")
    expect(item).to_contain_text("0 kW")
    expect(inspector).to_contain_text("Đã kết nối" if language == "vi" else "Connected")
    item.focus()
    page.clock.run_for(5000)
    expect(item).to_contain_text("Chưa có bản đo mới" if language == "vi" else "No recent readings")
    expect(item).not_to_contain_text("0 kW")
    expect(inspector).to_contain_text("Đã kết nối" if language == "vi" else "Connected")
    expect(item).to_be_focused()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
@pytest.mark.parametrize("sems_rejection", [False, True])
def test_accounts_use_current_auth_failure_instead_of_historical_pass(browser_page, language, width, sems_rejection):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)

    def accounts(route):
        body = route.fetch().json()
        account = {"id": "SIM-CONNECTION", "name": "SIM account", "vendor": "SOLARMAN",
                   "enabled": True, "account": "SIM@example.invalid", "plant_count": 1,
                   "diagnostic": {"state": "PASS", "checks": [{"key": "authentication", "state": "PASS"}]}}
        if sems_rejection:
            account.update(vendor="GoodWe", platform="sems_plus", status={
                "state": "ERROR", "read_stage": "DISCOVERY",
                "vendor_diagnostic": {"operation": "AUTHENTICATION", "vendor_code": "100004"},
            })
        body["accounts"] = [account]
        route.fulfill(json=body)

    page.route("**/accounts/overview", accounts)
    page.route("**/accounts/connection-states", lambda route: route.fulfill(json={"connections": [
        {"integration_id": "SIM-CONNECTION", "enabled": True,
         "state": "ERROR" if sems_rejection else "AUTH_REQUIRED"}]}))
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(origin + "/#settings/vendors")
    row = page.locator("tr").filter(has_text="SIM@example.invalid")
    if sems_rejection:
        expect(row).to_contain_text("SEMS+ từ chối đăng nhập (100004)" if language == "vi"
                                    else "SEMS+ rejected sign-in (100004)")
    else:
        expect(row).to_contain_text("Cần xác thực lại" if language == "vi" else "Authentication required")
    expect(row).not_to_contain_text("Đã xác thực" if language == "vi" else "Authenticated")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_account_collection_field_groups(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    def accounts(route):
        body = route.fetch().json()
        body["accounts"] = [{"id": "fixture-account", "name": "Fixture ports", "vendor": "SVE",
            "enabled": True, "region": "vn", "plant_count": 1, "account": "Fixture",
            "status": {"last_success": datetime.now(timezone.utc).isoformat(), "inverter_fields": ["backup_w"],
                       "station_day_fields": ["export_kwh"]}}]
        route.fulfill(json=body)
    page.route("**/accounts/overview", accounts)
    page.set_viewport_size({"width": width, "height": 950})
    page.goto(origin + "/#settings/vendors")
    page.get_by_role("button", name=("Thao tác tài khoản " if language == "vi" else "Account actions: ") + "Fixture ports").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_text("Dữ liệu trong lượt đọc gần nhất" if language == "vi" else "Data in the latest collection").click()
    expect(dialog).to_contain_text("Tải dự phòng" if language == "vi" else "Backup load")
    expect(dialog).to_contain_text("Lên lưới" if language == "vi" else "Grid export")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
