"""Google map configuration flow uses synthetic key and intercepted embed only."""

import re
from urllib.parse import parse_qs, urlsplit

from conftest import login
from playwright.sync_api import expect

KEY = "SIMULATOR_google_browser_key_123456789"


def test_admin_saves_key_google_map_switches_location_and_background(browser_page):
    page, origin = browser_page
    embeds = []

    def embed(route):
        embeds.append(route.request.url)
        route.fulfill(body="<!doctype html><title>SIMULATOR Google embed</title><p>Isolated embed fixture</p>", content_type="text/html")

    page.route("https://www.google.com/maps/embed/**", embed)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#settings/main/maps")
    expect(page.locator('[role="tablist"]')).to_have_count(1)
    page.get_by_role("combobox", name="Map provider", exact=True).select_option("google")
    page.get_by_label("Google Maps API key", exact=True).fill(KEY)
    page.get_by_role("button", name="Save map settings", exact=True).click()
    expect(page.locator('.map-settings-grid [role="status"]')).to_contain_text("Saved. Open Map")
    expect(page.get_by_label("Google Maps API key", exact=True)).to_have_value("")

    def map_data(route):
        body = route.fetch().json()
        for index, site in enumerate(body["plants"]):
            site.update(latitude=10.5 + index, longitude=106.5 + index)
        route.fulfill(json=body)

    page.route("**/fleet/map-data", map_data)
    page.get_by_role("button", name="Open Map", exact=True).click()
    frame = page.locator("iframe.google-map-embed")
    expect(frame).to_be_visible()
    expect(frame).to_have_attribute("referrerpolicy", "strict-origin-when-cross-origin")
    params = parse_qs(urlsplit(frame.get_attribute("src")).query)
    assert params["key"] == [KEY]
    assert params["center"] == ["10.5,106.5"]
    assert set(params) == {"key", "q", "center", "zoom", "maptype", "language"}
    page.get_by_label("Map background", exact=True).select_option("satellite")
    expect(frame).to_have_attribute("src", re.compile("maptype=satellite"))
    page.locator(".map-site-button").nth(1).click()
    expect(frame).to_have_attribute("src", re.compile("center=11.5%2C107.5"))
    for width in (1600, 1126, 430):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        rect = frame.bounding_box()
        assert rect["width"] >= 200 and rect["height"] >= 200
    assert embeds
    assert page.request.get(origin + "/api/commands").json() == []


def test_unconfigured_google_map_is_actionable_and_never_uses_osm(browser_page):
    page, origin = browser_page
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider": "google", "configured": False}))
    page.route("**/admin/map-settings", lambda route: route.fulfill(json={"provider": "google", "configured": False}))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/map")
    expect(page.get_by_role("heading", name="Connect Google Maps", exact=True)).to_be_visible()
    expect(page.locator("iframe")).to_have_count(0)
    expect(page.locator(".geographic-map")).to_have_count(0)
    page.get_by_role("button", name="Google Maps settings", exact=True).click()
    expect(page.get_by_label("Google Maps API key", exact=True)).to_be_visible()


def test_google_map_missing_coordinates_does_not_geocode_address(browser_page):
    page, origin = browser_page
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider": "google", "configured": True, "browser_key": KEY}))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/map")
    expect(page.get_by_role("heading", name="No valid coordinates", exact=True)).to_be_visible()
    expect(page.locator("iframe")).to_have_count(0)


def test_map_settings_missing_or_rejected_key_keeps_editable_form(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#settings/main/maps")
    provider = page.get_by_role("combobox", name="Map provider", exact=True)
    provider.select_option("google")
    save = page.get_by_role("button", name="Save map settings", exact=True)
    status = page.locator('.map-settings-grid [role="status"]')
    save.click()
    expect(status).to_contain_text("Enter an API key")
    key = page.get_by_label("Google Maps API key", exact=True)
    key.fill("invalid key")
    with page.expect_response("**/api/admin/map-settings") as response:
        save.click()
    assert response.value.status == 422
    expect(status).to_contain_text("Invalid API key format")
    expect(status).not_to_contain_text("invalid_google_maps_browser_key")
    expect(key).to_have_value("invalid key")
    expect(key).to_be_enabled()
    expect(provider).to_be_enabled()
    expect(save).to_be_enabled()
    assert page.request.get(origin + "/api/admin/map-settings").json()["configured"] is False
    provider.select_option("osm")
    expect(page.get_by_label("Google Maps API key", exact=True)).not_to_be_visible()
    save.click()
    expect(status).to_contain_text("OpenStreetMap saved")


def test_osm_selection_without_key_coordinates_attribution_and_return_to_google(browser_page):
    page, origin = browser_page
    requested = []
    page.route("https://www.openstreetmap.org/export/embed.html?*", lambda route: (
        requested.append(route.request.url),
        route.fulfill(body="<p>Isolated OpenStreetMap embed</p>", content_type="text/html")))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#settings/main/maps")
    page.get_by_role("combobox", name="Map provider", exact=True).select_option("osm")
    expect(page.get_by_label("Google Maps API key", exact=True)).not_to_be_visible()
    page.get_by_role("button", name="Save map settings", exact=True).click()
    expect(page.locator('.map-settings-grid [role="status"]')).to_contain_text("OpenStreetMap saved")
    page.reload()
    expect(page.get_by_role("combobox", name="Map provider", exact=True)).to_have_value("osm")

    def coordinates(route):
        body = route.fetch().json()
        for index, site in enumerate(body["plants"]):
            site.update(latitude=10.5+index, longitude=106.5+index)
        route.fulfill(json=body)
    page.route("**/fleet/map-data", coordinates)
    page.get_by_role("button", name="Open Map", exact=True).click()
    frame = page.locator("iframe.osm-map-embed")
    expect(frame).to_be_visible()
    params = parse_qs(urlsplit(frame.get_attribute("src")).query)
    assert set(params) == {"bbox", "layer", "marker"}
    assert params["marker"] == ["10.5,106.5"]
    expect(page.get_by_role("link", name="© OpenStreetMap contributors", exact=True)).to_have_attribute("href", "https://www.openstreetmap.org/copyright")
    expect(page.get_by_label("Map background", exact=True)).to_have_count(0)
    page.locator(".map-site-button").nth(1).click()
    expect(frame).to_have_attribute("src", re.compile("marker=11.5%2C107.5"))
    for width in (1280, 768, 390):
        page.set_viewport_size({"width": width, "height": 900})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert requested
    assert all(KEY not in url and 'SIM-SITE' not in url for url in requested)
    page.goto(origin + "/#settings/main/maps")
    page.get_by_role("combobox", name="Map provider", exact=True).select_option("google")
    expect(page.get_by_label("Google Maps API key", exact=True)).to_be_visible()
    page.get_by_role("button", name="Save map settings", exact=True).click()
    expect(page.locator('.map-settings-grid [role="status"]')).to_contain_text("Enter an API key")
    assert page.request.get(origin + "/api/maps/config").json()["provider"] == "osm"


def test_osm_missing_gps_never_loads_external_map(browser_page):
    page, origin = browser_page
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider":"osm", "configured":False, "browser_key":None}))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/map")
    expect(page.get_by_role("heading", name="No valid coordinates", exact=True)).to_be_visible()
    expect(page.locator("iframe")).to_have_count(0)
