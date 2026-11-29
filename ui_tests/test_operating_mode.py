"""Fixture-only common operating-mode display and exact target read path."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def setup(page, origin):
    state = {"reads": [], "mode": "battery_charging", "fail": False, "wrong": False, "ttl": 6}

    def control(route):
        r = route.fetch()
        data = r.json()
        data["operating_mode_available"] = True
        route.fulfill(response=r, json=data)

    def read(route):
        device_id = route.request.url.split("/")[-2]
        state["reads"].append(device_id)
        if state["fail"]:
            route.fulfill(status=409, json={"error": "session_authority_changed"})
            return
        now = datetime.now(UTC)
        route.fulfill(
            json={
                "device_id": "foreign" if state["wrong"] else device_id,
                "mode": state["mode"],
                "received_at": now.isoformat(),
                "receipt_valid_until": (now + timedelta(seconds=state["ttl"])).isoformat(),
                "source_timestamp": None,
                "quality": "VENDOR_REPORTED",
                "control_eligible": False,
                "available": state["mode"] is not None,
            }
        )

    page.route("**/api/control/device-state/*", control)
    page.route("**/api/devices/*/operating-mode", read)
    login(page, origin, "ui-admin")
    return state


@pytest.mark.parametrize("language,theme,width", [("en", "light", 1440), ("vi", "dark", 390)])
def test_mode_read_starts_on_entry_is_separate_from_settings_and_fits(browser_page, language, theme, width):
    page, origin = browser_page
    state = setup(page, origin)
    if language == "vi":
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    page.goto(origin + "/#operations/main/control")
    page.set_viewport_size({"width": width, "height": 1000})
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    box = page.locator(".operating-mode-read")
    expect(box).to_be_visible()
    expect(box.locator(".operating-mode-value")).to_have_text(
        "Sạc pin" if language == "vi" else "Battery charging"
    )
    assert len(state["reads"]) == 1 and page.request.get(origin + "/api/commands").json() == []
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    for selector in (".operating-mode-read", ".control-group-card:first-child"):
        contrasts = page.locator(selector).evaluate("""node=>{
          const rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(x=>Number(x)/255);
          const lum=s=>{const v=rgb(s).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
            return v[0]*.2126+v[1]*.7152+v[2]*.0722;};
          const bg=lum(getComputedStyle(node).backgroundColor);
          return [...node.querySelectorAll('strong,small,.small')].map(el=>{
            const fg=lum(getComputedStyle(el).color);return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);
          });
        }""")
        assert min(contrasts) >= 4.5
    out = Path("work/qa-gw47")
    out.mkdir(parents=True, exist_ok=True)
    page.locator(".control-primary").screenshot(path=str(out / f"mode-{language}-{theme}.png"))


def test_unknown_mode_expiry_and_failed_refresh_clear_without_default_or_write(browser_page):
    page, origin = browser_page
    page.clock.install()
    state = setup(page, origin)
    page.goto(origin + "/#operations/main/control")
    box = page.locator(".operating-mode-read")
    button = box.get_by_role("button", name="Read mode", exact=True)
    expect(box.locator(".operating-mode-value")).to_have_text("Battery charging")
    page.clock.run_for(7001)
    expect(box.locator(".operating-mode-value")).to_have_text("Unknown")
    state["ttl"] = 600
    state["mode"] = None
    button.click()
    expect(box).to_contain_text("No recognized mode returned.")
    expect(box).not_to_contain_text("Self use")
    state["mode"] = "battery_charging"
    state["wrong"] = True
    button.click()
    expect(box.locator(".operating-mode-value")).to_have_text("—")
    state["wrong"] = False
    state["fail"] = True
    button.click()
    expect(box.locator(".operating-mode-value")).to_have_text("—")
    expect(box).to_contain_text("Could not read the mode.")
    assert page.request.get(origin + "/api/commands").json() == []


def test_detail_control_reuses_same_reader_and_exact_device_target(browser_page):
    page, origin = browser_page
    state = setup(page, origin)
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Detail & native readings", exact=True).nth(1).click()
    page.get_by_role("tab", name="Remote Control", exact=True).click()
    box = page.get_by_role("dialog").locator(".operating-mode-read")
    expect(box.locator(".operating-mode-value")).to_have_text("Battery charging")
    assert len(state["reads"]) == 1
    dialog = page.get_by_role("dialog")
    detail_id = dialog.locator(".device-dialog-content").get_attribute("data-device-id")
    assert state["reads"] == [detail_id]
    target = page.request.get(origin + "/api/devices/" + detail_id).json()["device"]
    expect(dialog.locator(".device-detail-context")).to_contain_text(target["vendor_id"])
    assert page.request.get(origin + "/api/commands").json() == []
