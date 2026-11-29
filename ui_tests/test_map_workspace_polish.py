"""Offline map interaction with isolated synthetic coordinates, never live geocoding."""

from datetime import datetime, timedelta, timezone

from conftest import login
from playwright.sync_api import expect


def open_map(page, origin):
    now = datetime.now(timezone.utc)
    plants = [
        {"id": "SIM-SITE-0", "name": "SIM North", "vendor": "SIMULATOR", "status": "NORMAL",
         "latitude": 21.03, "longitude": 105.85, "current_power_kw": 0, "today_yield_kwh": 12,
         "capacity_kwp": 50, "power_source": "CANONICAL",
         "power_reading": {"quality": "GOOD", "source_timestamp": now.isoformat(),
                           "valid_until": (now + timedelta(seconds=300)).isoformat()}},
        {"id": "SIM-SITE-1", "name": "SIM South", "vendor": "SIMULATOR", "status": "UNKNOWN",
         "latitude": 10.78, "longitude": 106.7, "current_power_kw": None, "today_yield_kwh": None},
        {"id": "SIM-SITE-2", "name": "SIM No GPS", "vendor": "SIMULATOR", "status": "UNKNOWN",
         "latitude": None, "longitude": None},
    ]
    page.route("**/fleet/map-data", lambda route: route.fulfill(json={"plants": plants}))
    login(page, origin, "ui-admin")
    page.get_by_role("navigation", name="Main navigation").get_by_role("button", name="Map", exact=True).click()
    expect(page.locator(".map-workspace-root")).to_be_visible()


def test_map_selection_focus_zoom_fit_and_filters(browser_page):
    page, origin = browser_page
    open_map(page, origin)
    expect(page.locator(".geo-marker")).to_have_count(2)
    expect(page.locator(".map-detail-metrics")).to_contain_text("0 kW")
    svg = page.locator(".geographic-map")
    fitted = svg.get_attribute("viewBox")
    page.get_by_role("button", name="Zoom in map", exact=True).click()
    assert svg.get_attribute("viewBox") != fitted
    page.get_by_role("button", name="Fit plants", exact=True).click()
    expect(svg).to_have_attribute("viewBox", fitted)
    page.locator('.map-site-button[data-site-id="SIM-SITE-1"]').click()
    expect(page.locator(".map-detail-heading h3")).to_have_text("SIM South")
    expect(page.locator(".geo-marker.selected")).to_have_attribute("aria-label", "SIM South")
    centered = svg.get_attribute("viewBox")
    svg.press("ArrowRight")
    assert svg.get_attribute("viewBox") != centered
    page.get_by_role("button", name="Locate on map", exact=True).click()
    expect(svg).to_have_attribute("viewBox", centered)
    page.get_by_label("Find a plant", exact=True).fill("No GPS")
    expect(page.locator(".geo-marker")).to_have_count(0)
    expect(page.get_by_role("button", name="Locate on map", exact=True)).to_be_disabled()
    expect(page.locator(".map-empty-overlay")).to_be_visible()
    page.get_by_role("button", name="Clear filters", exact=True).click()
    expect(page.locator(".geo-marker")).to_have_count(2)
    assert page.request.get(origin + "/api/commands").json() == []


def test_map_narrow_layout_and_empty_search(browser_page):
    page, origin = browser_page
    open_map(page, origin)
    for width in (1600, 1126, 430):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        box = page.locator(".geographic-map").bounding_box()
        assert box["height"] >= 360 and box["width"] > 200
    page.get_by_label("Find a plant", exact=True).fill("does-not-exist")
    expect(page.locator(".map-result-count")).to_contain_text("0 / 3")
    expect(page.locator(".map-site-button")).to_have_count(0)
    expect(page.locator(".geo-marker")).to_have_count(0)
    expect(page.locator(".map-site-detail")).to_contain_text("No matching plants")
