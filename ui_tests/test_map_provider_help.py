"""Provider-specific map disclosure with no third-party map request."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize("language", ["vi", "en"])
@pytest.mark.parametrize("provider", ["google", "osm", "offline"])
def test_map_help_matches_selected_provider_and_discloses_online_boundary(browser_page, language, provider):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    page.route("**/maps/config", lambda route: route.fulfill(json={"provider": provider, "configured": False}))
    page.goto(origin + "/#plants/map")
    help = page.locator(".map-workspace-help")
    summary = help.locator("summary")
    expected = {"google": "Google Maps", "osm": "OpenStreetMap",
                "offline": "ngoại tuyến" if language == "vi" else "Offline map"}[provider]
    expect(summary).to_contain_text(expected)
    summary.click()
    expect(help.locator("p")).to_be_visible()
    if provider == "osm":
        expect(help).to_contain_text("IP")
        expect(help).to_contain_text("API key")
        expect(help).not_to_contain_text("Natural Earth")
        expect(help).not_to_contain_text("ngoại tuyến" if language == "vi" else "Offline map")
    elif provider == "google":
        expect(help).to_contain_text("Google")
        expect(help).to_contain_text("IP")
        expect(help).not_to_contain_text("Natural Earth")
    else:
        expect(help).to_contain_text("Natural Earth")
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("provider", ["google", "osm"])
def test_slow_embed_is_visible_without_automatic_retry_or_success_claim(browser_page, provider):
    page, origin = browser_page
    held = []
    pattern = ("https://www.google.com/maps/embed/**" if provider == "google"
               else "https://www.openstreetmap.org/export/embed.html?*")
    page.route(pattern, lambda route: held.append(route))
    page.route("**/maps/config", lambda route: route.fulfill(json={
        "provider": provider, "configured": True,
        "browser_key": "SIMULATOR_google_browser_key_123456789",
    }))
    page.route("**/fleet/map-data", lambda route: route.fulfill(json={"plants": [{
        "id": "SIM-SITE-0", "name": "Private fixture plant", "vendor": "SIMULATOR",
        "status": "UNKNOWN", "latitude": 10.5, "longitude": 106.5,
    }]}))
    login(page, origin, "ui-admin")
    page.clock.install()
    # A held cross-origin navigation must not turn into a blank unexplained
    # panel, an automatic retry loop, or a green success state after HTTP load.
    page.goto(origin + "/#plants/map", wait_until="domcontentloaded")
    status = page.locator(".map-embed-status")
    frame = page.locator("iframe.google-map-embed")
    expect(status).to_contain_text("Opening")
    expect(frame).to_be_visible()
    assert len(held) == 1
    assert "Private" not in held[0].request.url
    src = frame.get_attribute("src")
    page.clock.fast_forward(13000)
    expect(status).to_contain_text("taking longer")
    expect(status.get_by_role("button", name="Try again", exact=True)).to_be_visible()
    assert len(held) == 1
    assert frame.get_attribute("src") == src
    for width in (1600, 430):
        page.set_viewport_size({"width": width, "height": 900})
        box = status.bounding_box()
        parent = page.locator(".map-embed-viewport").bounding_box()
        assert box["x"] >= parent["x"]
        assert box["x"] + box["width"] <= parent["x"] + parent["width"] + 1
    held.pop().fulfill(body="<p>Provider error inside fixture frame</p>", content_type="text/html")
    expect(status).not_to_be_visible()
    expect(page.locator(".map-canvas")).not_to_contain_text("Map loaded")
    page.get_by_role("button", name="Recenter plant", exact=True).click()
    expect(status).to_contain_text("Opening")
    assert frame.get_attribute("src") == src
    assert len(held) == 1
    held.pop().fulfill(body="<p>Isolated map</p>", content_type="text/html")
    expect(status).not_to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []
