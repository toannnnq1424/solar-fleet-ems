"""Configured-mode UI uses isolated synthetic observations, never real settings."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def setup(page, origin):
    state = {"calls": [], "fail": False, "wrong": False, "ttl": 6, "backup": "enabled", "end": "24:00"}

    def control(route):
        r = route.fetch()
        data = r.json()
        data["mode_settings_available"] = True
        route.fulfill(response=r, json=data)

    def read(route):
        target = route.request.url.split("/")[-2]
        state["calls"].append(target)
        if state["fail"]:
            route.fulfill(status=409, json={"error": "session_authority_changed"})
            return
        now = datetime.now(UTC)
        route.fulfill(
            json={
                "device_id": "foreign" if state["wrong"] else target,
                "quality": "VENDOR_REPORTED",
                "source_timestamp": None,
                "control_eligible": False,
                "received_at": now.isoformat(),
                "receipt_valid_until": (now + timedelta(seconds=state["ttl"])).isoformat(),
                "modes": [
                    {"kind": "self_use", "state": "default"},
                    {
                        "kind": "backup",
                        "state": state["backup"],
                        "grid_charge_enabled": False,
                        "grid_charge_power_pct": 0,
                    },
                    {"kind": "tou", "state": "disabled"},
                    {"kind": "peak_shaving", "state": "unknown"},
                ],
                "slots": [
                    {
                        "kind": "tou",
                        "number": 1,
                        "enabled": True,
                        "configured": True,
                        "start": "00:00",
                        "end": state["end"],
                        "weekdays": [0, 1],
                        "months": [0, 1],
                        "direction": "charge",
                        "power_pct": 25,
                        "soc_pct": 0,
                        "power_basis": "battery",
                    },
                    {
                        "kind": "tou",
                        "number": 2,
                        "enabled": None,
                        "configured": None,
                        "start": None,
                        "end": None,
                        "weekdays": None,
                        "power_pct": None,
                        "soc_pct": None,
                    },
                ],
            }
        )

    page.route("**/api/control/device-state/*", control)
    page.route("**/api/devices/*/mode-settings", read)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#operations/main/control")
    page.get_by_role("button", name="Open settings: Work modes", exact=True).click()
    panel = page.locator(".mode-settings-panel")
    expect(panel).to_be_visible()
    expect(panel).to_have_attribute("open", "")
    return panel, state


@pytest.mark.parametrize("language,theme,width", [("en", "light", 1440), ("vi", "dark", 390)])
def test_modes_distinct_flags_slot_units_and_clean_layout(browser_page, language, theme, width):
    page, origin = browser_page
    panel, state = setup(page, origin)
    if language == "vi":
        page.keyboard.press("Escape")
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
        page.get_by_role("button", name="Mở thiết lập: Chế độ làm việc", exact=True).click()
    page.set_viewport_size({"width": width, "height": 1000})
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    expect(panel.locator(".configured-mode-choice")).to_have_count(4)
    panel.get_by_role(
        "button",
        name="Xem chế độ: Chế độ dự phòng" if language == "vi" else "Inspect mode: Backup mode",
        exact=True,
    ).click()
    expect(panel.locator(".configured-mode-detail")).to_contain_text("Tắt" if language == "vi" else "Off")
    expect(panel.locator(".configured-mode-detail")).to_contain_text("0 %")
    panel.get_by_role(
        "button", name="Xem chế độ: TOU" if language == "vi" else "Inspect mode: TOU", exact=True
    ).click()
    expect(panel.locator(".configured-mode-detail")).to_contain_text("00:00 – 24:00")
    expect(panel.locator(".configured-mode-detail")).to_contain_text(
        "CN, T2" if language == "vi" else "Sun, Mon"
    )
    expect(panel.locator(".configured-mode-detail")).to_contain_text("25 %")
    expect(panel.locator(".configured-mode-detail")).to_contain_text(
        "Th1, Th2" if language == "vi" else "Jan, Feb"
    )
    expect(panel.locator(".configured-mode-detail")).to_contain_text("0 %")
    expect(panel.locator(".configured-mode-detail details")).not_to_have_attribute("open", "")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert panel.evaluate("el=>{const r=el.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1;}")
    assert panel.locator(".configured-mode-choice").evaluate_all(
        "els=>els.every(el=>{const r=el.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth+1;})"
    )
    for selector in (".configured-mode-choice", ".configured-mode-detail th"):
        contrast = panel.locator(selector).first.evaluate("""node=>{
          const rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(x=>Number(x)/255);
          const lum=s=>{const v=rgb(s).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);return v[0]*.2126+v[1]*.7152+v[2]*.0722;};
          const bg=lum(getComputedStyle(node).backgroundColor);
          return [...node.querySelectorAll('strong,small'),node].filter(el=>el===node||el.textContent).map(el=>{
            const fg=lum(getComputedStyle(el).color);return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);
          });
        }""")
        assert min(contrast) >= 4.5
    assert page.request.get(origin + "/api/commands").json() == [] and 1 <= len(state["calls"]) <= 2
    out = Path("work/qa-gw48")
    out.mkdir(parents=True, exist_ok=True)
    panel.screenshot(path=str(out / f"configured-{language}-{theme}.png"))


def test_expiry_and_failed_context_clear_values_not_flags_to_off(browser_page):
    page, origin = browser_page
    page.clock.install()
    panel, state = setup(page, origin)
    button = panel.get_by_role("button", name="Read mode settings", exact=True)
    expect(panel.locator(".configured-mode-choice small")).to_have_text(["Default", "On", "Off", "Unknown"])
    page.clock.run_for(7001)
    expect(panel.locator(".configured-mode-choice small")).to_have_text(["Unknown"] * 4)
    panel.get_by_role("button", name="Inspect mode: Backup mode", exact=True).click()
    expect(panel.locator(".configured-mode-fact strong")).to_have_text(["—", "—"])
    state["ttl"] = 600
    state["wrong"] = True
    button.click()
    expect(panel.locator(".configured-mode-choice")).to_have_count(0)
    state["wrong"] = False
    state["fail"] = True
    button.click()
    expect(panel.locator(".configured-mode-choice")).to_have_count(0)
    expect(panel).to_contain_text("Could not read settings.")
    assert page.request.get(origin + "/api/commands").json() == []


def test_refresh_reports_changed_and_restored_vendor_settings(browser_page):
    page, origin = browser_page
    panel, state = setup(page, origin)
    state["ttl"] = 120
    button = panel.get_by_role("button", name="Read mode settings", exact=True)
    button.click()
    expect(panel.get_by_role("status")).to_have_text("Vendor reported")
    backup = panel.get_by_role("button", name="Inspect mode: Backup mode", exact=True)
    backup.click()
    state.update(backup="disabled", end="23:55")
    button.click()
    changes = panel.locator(".configured-mode-comparison")
    expect(panel.get_by_role("status")).to_have_text("Changes since the previous read.")
    expect(backup).to_have_attribute("aria-pressed", "true")
    expect(changes.get_by_role("row").nth(1).get_by_role("cell")).to_have_text(["Backup mode", "On", "Off"])
    expect(changes).to_contain_text("00:00 – 23:55")
    state.update(backup="enabled", end="24:00")
    button.click()
    expect(changes.get_by_role("row").nth(1).get_by_role("cell")).to_have_text(["Backup mode", "Off", "On"])
    state["backup"] = "unknown"
    button.click()
    expect(changes).not_to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("change", ["scope_aba", "authority"])
def test_late_configuration_response_cannot_restore_old_scope(browser_page, change):
    page, origin = browser_page
    page.route(
        "**/mode-context-fixture",
        lambda route: route.fulfill(
            content_type="text/html",
            body='<html><head><link rel="stylesheet" href="/static/app.css"></head><body></body></html>',
        ),
    )
    page.goto(origin + "/mode-context-fixture")
    page.evaluate("""async()=>{
      const {configuredModes}=await import('/static/mode-settings.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage('en');
      const e=(t,text='',cls='')=>{const n=document.createElement(t);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children.filter(Boolean));return n;};
      window.modeState={epoch:1,site:'own',me:{user:{id:'synthetic',role:'Viewer'}}};
      const ui={e,div,p:(text,cls)=>e('p',text,cls),btn:(text,click,cls)=>{const b=e('button',text,cls);b.onclick=click;return b;},
        table:()=>e('table'),state:window.modeState,api:()=>new Promise(resolve=>{window.modeResolve=resolve;})};
      const node=configuredModes(ui,'synthetic');node.open=true;document.body.append(node);
    }""")
    page.get_by_role("button", name="Read mode settings", exact=True).click()
    page.evaluate(
        """change=>{
      if(change==='scope_aba'){modeState.site='other';++modeState.epoch;modeState.site='own';++modeState.epoch;}
      else modeState.me.user.role='Installer';
      const now=new Date();modeResolve({device_id:'synthetic',quality:'VENDOR_REPORTED',control_eligible:false,source_timestamp:null,
        received_at:now.toISOString(),receipt_valid_until:new Date(+now+120000).toISOString(),
        modes:[{kind:'backup',state:'enabled'}],slots:[]});
    }""",
        change,
    )
    expect(page.locator(".mode-settings-content")).to_be_empty()
    expect(page.get_by_role("status")).to_contain_text("scope changed")
    assert page.locator(".configured-mode-choice").count() == 0
