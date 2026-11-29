"""Operational hierarchy and shared policy; isolated data, no vendor/hardware."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language,width,theme", [("en", 1440, "light"), ("vi", 390, "dark")])
def test_parameter_groups_have_one_action_and_shared_policy(browser_page, language, width, theme):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.add_init_script(
        f"localStorage.setItem('solar-fleet-language','{language}');localStorage.setItem('solar-fleet-theme','{theme}')"
    )
    page.set_viewport_size({"width": width, "height": 1000})

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for device in body["devices"]:
            device["reported_information"] = {
                "source": "VENDOR_REPORTED",
                "control_eligible": False,
                "information_read": True,
                "reported_name": "SIMULATOR Roof",
                "reported_model": "MODEL100-TEST",
                "firmware_read": True,
                "firmware": [],
                "received_at": "2026-10-24T00:00:00Z",
            }
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet", fleet)
    posts = []
    page.on("request", lambda request: posts.append(request.url) if request.method == "POST" else None)
    page.route(
        "**/api/devices/*/native-config-groups",
        lambda route: route.fulfill(
            json={
                "groups": [
                    {
                        "id": "PRIVATE_NATIVE_CODE",
                        "title": {"vi": "Pin / BMS", "en": "Battery / BMS"},
                        "fields": [],
                        "locked": True,
                    },
                    {
                        "id": "PRIVATE_NATIVE_CODE",
                        "title": {"vi": "Lịch sạc / xả", "en": "Charge / discharge"},
                        "fields": [],
                        "locked": True,
                    },
                    {"id": "PRIVATE_NATIVE_CODE", "title": {}, "fields": [], "locked": True},
                ]
            }
        ),
    )
    page.goto(origin + "/#devices/main")
    page.reload()
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    page.get_by_role(
        "button", name="Device parameters" if language == "en" else "Tham số theo thiết bị", exact=True
    ).click()
    expect(page.locator(".native-parameter-group")).to_have_count(3)
    expect(page.locator("#content .overview-kpis")).to_have_count(0)
    records = page.get_by_role(
        "button", name="Equipment records" if language == "en" else "Hồ sơ thiết bị", exact=True
    )
    expect(records).to_have_count(1)
    expect(records).to_be_visible()
    expect(page.locator(".native-parameter-groups")).not_to_contain_text("PRIVATE_NATIVE_CODE")
    expect(page.locator(".configuration-inspection")).to_contain_text("MODEL100-TEST")
    expect(page.locator(".configuration-inspection .reading-details")).not_to_have_attribute("open", "")
    expect(page.locator(".configuration-inspection .reading-details > p").first).not_to_be_visible()
    contrast = page.locator(".configuration-inspection th").first.evaluate("""node => {
      const s=getComputedStyle(node);
      const lum=color=>{const rgb=color.match(/[\\d.]+/g).slice(0,3).map(Number).map(x=>{
        x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;});return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722;};
      const a=lum(s.color),b=lum(s.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    }""")
    assert contrast >= 4.5
    assert not [url for url in posts if "/information-inspection" in url or "/commands" in url]
    assert page.request.get(origin + "/api/commands").json() == []

    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    folder = Path("work/qa-monitoring-hierarchy")
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f"{language}-{theme}-{width}-settings.png"), full_page=True)
    if width < 700:
        page.get_by_role(
            "button", name="Account menu" if language == "en" else "Menu tài khoản", exact=True
        ).click()
    page.get_by_role(
        "button", name="Help and settings" if language == "en" else "Trợ giúp và cài đặt", exact=True
    ).filter(visible=True).click()
    page.get_by_role(
        "button",
        name="Data & control policy" if language == "en" else "Dữ liệu & quyền điều khiển",
        exact=True,
    ).click()
    expect(page.locator(".data-policy-topic")).to_have_count(5)
    expect(page.locator(".data-policy-content")).to_contain_text(
        "Cached values" if language == "en" else "Giá trị lưu đệm"
    )
    expect(page.locator(".data-policy-content")).to_contain_text(
        "on demand" if language == "en" else "theo yêu cầu"
    )
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language,width,theme", [("en", 1440, "light"), ("vi", 390, "dark")])
def test_overview_facts_are_compact_and_general_explanations_stay_closed(
    browser_page, language, width, theme
):
    page, origin = browser_page

    def overview(route):
        response = route.fetch()
        body = response.json()
        for item in body["equipment"]["items"]:
            item["reading_summary"] = {"sample_count": 9, "verified_recent_count": 0}
        body["collection_coverage"] = {"eligible": 10, "received": 10, "with_values": 7}
        route.fulfill(response=response, json=body)

    page.route("**/api/sites/*/overview-summary", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.set_viewport_size({"width": width, "height": 1000})
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    page.goto(origin + "/#overview/main/overview")
    expect(page.locator(".plant-coverage-strip")).to_contain_text("10/10")
    expect(page.locator(".plant-coverage-strip")).to_contain_text("7/10")
    page.locator(".dashboard-supporting > summary").press("Enter")
    card = page.locator(".dashboard-plant-status")
    expect(card.locator(".site-status-count")).to_have_count(3)
    expect(card.locator(".site-status-count strong")).to_have_text(["1", "1", "0"])
    explanation = card.locator("details p")
    expect(explanation).not_to_be_visible()
    card.locator("details summary").press("Enter")
    expect(explanation).to_be_visible()
    card.locator("details summary").press("Enter")
    connections = page.locator(".dashboard-connections")
    expect(connections.locator("details p")).not_to_be_visible()
    expect(page.locator(".overview-action-preview")).not_to_contain_text("Review each device’s permissions")
    expect(page.locator(".overview-control-preview")).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    output = Path("work/qa-gw45")
    output.mkdir(parents=True, exist_ok=True)
    card.screenshot(path=str(output / f"plant-status-{language}-{theme}.png"))


@pytest.mark.parametrize("language,width,theme", [("en", 1440, "dark"), ("vi", 390, "light")])
def test_vendor_metadata_uses_facts_and_closed_technical_details(browser_page, language, width, theme):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    report = {
        "vendor": "SIMULATOR",
        "received_at": now.isoformat(),
        "receipt_expired": False,
        "receipt_valid_until": (now + timedelta(minutes=5)).isoformat(),
        "source_clock": "2026-10-24T10:30:00",
        "source_timezone": "UTC+07:00",
        "collection_interval_seconds": 60,
        "power": {},
        "periods": {},
        "daily_energy": [],
    }

    def fleet(route):
        response = route.fetch()
        body = response.json()
        body["sites"][0]["vendor_report"] = report
        route.fulfill(response=response, json=body)

    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.add_init_script(
        f"localStorage.setItem('solar-fleet-language','{language}');localStorage.setItem('solar-fleet-theme','{theme}')"
    )
    page.set_viewport_size({"width": width, "height": 1000})
    page.reload()
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    page.get_by_label("View" if language == "en" else "Cách xem", exact=True).select_option("cards")
    page.locator(".fleet-plant-summary .energy-source-detail > summary").click()
    panel = page.locator(".vendor-report-provenance")
    expect(panel.locator(".reading-meta-item")).to_have_count(4)
    expect(panel.locator(".reading-meta-grid")).to_be_visible()
    details = panel.locator(".reading-details")
    assert details.get_attribute("open") is None
    explanation = details.get_by_text(
        "Periodic collection" if language == "en" else "Đồng bộ định kỳ", exact=False
    )
    expect(explanation).not_to_be_visible()
    details.locator("summary").press("Enter")
    expect(explanation).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert page.request.get(origin + "/api/commands").json() == []
