"""Related battery rendering and local refresh; fixture accounts, no real vendor."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def receipt(seconds=600):
    now = datetime.now(UTC)
    return {
        "received_at": now.isoformat(),
        "receipt_valid_until": (now + timedelta(seconds=seconds)).isoformat(),
        "quality": "VENDOR_REPORTED",
        "control_eligible": False,
    }


def relations(device, seconds=600):
    return {
        "parent_id": device["id"],
        "site_id": device["site_id"],
        "quality": "VENDOR_REPORTED",
        "control_eligible": False,
        "children": [
            {
                "id": f"bat-{i}",
                "parent_id": device["id"],
                "site_id": device["site_id"],
                "type": "BAT_SYS",
                "vendor_id": f"SYNTHETIC-BAT-{i}",
                "name": f"Battery {i}",
                "port": str(i),
                "reading": {
                    **receipt(seconds if i == 1 else 600),
                    "soc_pct": 0 if i == 1 else 75,
                    "power_kw": 0 if i == 1 else -1.23,
                },
            }
            for i in (2, 1)
        ],
    }


def open_monitor(page, origin, *, seconds=600, nested=False, journal=False):
    state = {"fail": False, "count": 0, "value": 75, "power": -1.23, "remove_second": False, "foreign": False}

    def detail(route):
        if state["fail"]:
            route.fulfill(status=409, json={"error": "session_authority_changed"})
            return
        response = route.fetch()
        body = response.json()
        state["count"] += 1
        if journal:
            body["device"]["name"] = ""
        body["latest"].update(receipt(-600))
        body["latest"]["reported"] = {
            "serial": body["device"]["vendor_id"],
            "ac_kw": 99,
            "rated_kw": 100,
            "periods": {},
        }
        body["related_equipment"] = relations(body["device"], seconds)
        state["body"] = body
        body["related_equipment"]["children"][0]["reading"]["soc_pct"] = state["value"]
        body["related_equipment"]["children"][0]["reading"]["power_kw"] = state["power"]
        if state["remove_second"]:
            body["related_equipment"]["children"] = body["related_equipment"]["children"][1:]
        if nested:
            bank = {
                **body["device"],
                "id": "bank",
                "type": "BATTERY_BANK",
                "name": "Bank North",
                "parent_id": body["device"]["id"],
                "children": body["related_equipment"]["children"],
                "reading": {**receipt(), "soc_pct": 99, "power_kw": 999},
            }
            for child in bank["children"]:
                child["parent_id"] = "bank"
            body["related_equipment"]["children"] = [bank]
        if state["foreign"]:
            body["related_equipment"]["parent_id"] = "OTHER-PARENT"
        route.fulfill(response=response, json=body)

    page.route("**/api/devices/*", detail)
    page.route("**/api/devices/*/history", lambda route: route.fulfill(json={"samples": []}))
    login(page, origin, "ui-admin")
    if journal:
        page.goto(origin + "/#operations/main/journal")
        page.get_by_role("button", name="Equipment", exact=True).click()
    else:
        page.goto(origin + "/#devices/main")
        page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
    panel = page.locator(".device-report-panel")
    expect(panel.locator(".related-batteries")).to_be_visible()
    return panel, state


@pytest.mark.parametrize("nested", [False, True])
def test_scoped_update_refreshes_each_battery_without_replacing_focused_links(browser_page, nested):
    from test_realtime_reading_events import signal

    page, origin = browser_page
    page.clock.install()
    panel, state = open_monitor(page, origin, nested=nested)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    link = component.get_by_role("button", name="Battery 1", exact=True)
    link.focus()
    component.evaluate("node=>window.savedRelated=node")
    link.evaluate("node=>window.savedBatteryLink=node")
    posts = []
    page.on("request", lambda request: posts.append(request.url) if request.method == "POST" else None)

    state.update(value=81, power=0.52704)
    signal(page, site=state["body"]["device"]["site_id"])
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "81 %"])
    expect(component.locator(".related-battery-power strong")).to_have_text(["0 kW", "0.52704 kW"])
    expect(component).to_have_attribute("open", "")
    expect(link).to_be_focused()
    assert component.evaluate("node=>window.savedRelated===node")
    assert link.evaluate("node=>window.savedBatteryLink===node")

    state.update(value=0, power=0)
    signal(page, site=state["body"]["device"]["site_id"])
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "0 %"])
    expect(component.locator(".related-battery-power strong")).to_have_text(["0 kW", "0 kW"])

    state["remove_second"] = True
    signal(page, site=state["body"]["device"]["site_id"])
    expect(component.locator(".related-battery-row")).to_have_count(1)
    expect(link).to_be_focused()
    state["foreign"] = True
    signal(page, site=state["body"]["device"]["site_id"])
    expect(component).to_be_hidden()
    expect(component.locator(".related-battery-row")).to_have_count(0)
    assert not posts
    assert page.request.get(origin + "/api/commands").json() == []


def test_related_children_can_arrive_on_existing_report_without_resetting_period(browser_page):
    from test_realtime_reading_events import signal

    page, origin = browser_page
    page.clock.install()
    panel, state = open_monitor(page, origin)
    page.get_by_role("button", name="Close", exact=True).click()
    state["foreign"] = True
    page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
    expect(panel.locator(".related-batteries")).to_have_count(0)
    period = panel.get_by_label("Device energy period", exact=True)
    period.select_option("month")
    period.focus()
    state.update(foreign=False, value=81)
    signal(page, site=state["body"]["device"]["site_id"])
    component = panel.locator(".related-batteries")
    expect(component).to_be_visible()
    expect(period).to_have_value("month")
    expect(period).to_be_focused()
    component.locator("summary").press("Enter")
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "81 %"])
    assert page.request.get(origin + "/api/commands").json() == []


def test_local_fallback_updates_focused_battery_without_stream_notification(browser_page):
    page, origin = browser_page
    page.clock.install()
    panel, state = open_monitor(page, origin)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    period = panel.get_by_label("Device energy period", exact=True)
    period.select_option("month")
    link = component.get_by_role("button", name="Battery 2", exact=True)
    link.focus()
    original = link.element_handle()
    count = state["count"]
    state.update(value=82, power=-0.4321)
    # No custom event or vendor request. The ordinary 15s local snapshot
    # fallback must still progress while this read-only disclosure has focus.
    page.clock.run_for(15001)
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "82 %"])
    expect(component.locator(".related-battery-power strong")).to_have_text(["0 kW", "-0.4321 kW"])
    assert state["count"] > count
    expect(component).to_have_attribute("open", "")
    expect(link).to_be_focused()
    assert link.evaluate("(node,original)=>node===original", original)
    expect(period).to_have_value("month")
    assert page.request.get(origin + "/api/commands").json() == []


def test_journal_related_port_opens_shared_battery_workspace(browser_page):
    page, origin = browser_page
    panel, state = open_monitor(page, origin, journal=True)
    selected = page.locator(".monitor-toolbar select option:checked").inner_text().split(" · ")[0]
    expect(panel.locator(".device-report-identity h3")).to_have_text(selected)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    child = state["body"]["related_equipment"]["children"][1]
    body = {**state["body"], "device": {**state["body"]["device"], **child}}
    body["latest"] = {
        **state["body"]["latest"],
        **receipt(),
        "reported": {
            "serial": child["vendor_id"],
            "battery_soc_pct": 0,
            "battery_power_kw": 0,
            "periods": {},
        },
    }
    body["related_equipment"] = {}
    realtime = page.request.get(origin + "/api/journal/realtime/" + state["body"]["device"]["id"]).json()
    realtime["device"] = {**realtime["device"], **child}
    page.route("**/api/devices/bat-1", lambda route: route.fulfill(json=body))
    page.route("**/api/journal/realtime/bat-1", lambda route: route.fulfill(json=realtime))
    component.get_by_role("button", name="Battery 1", exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", name="Battery monitoring", exact=True)).to_be_visible()
    expect(dialog.locator(".device-battery-metrics")).to_contain_text("0 %")
    expect(dialog.locator(".equipment-power-dial")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize("language,theme,width", [("en", "light", 1440), ("vi", "dark", 390)])
def test_explicit_children_clear_names_ports_zero_and_independent_power(browser_page, language, theme, width):
    page, origin = browser_page
    panel, state = open_monitor(page, origin)
    if language == "vi":
        # Re-enter through the shared shell; no injected CSS or vendor action.
        page.get_by_role("button", name="Close", exact=True).click()
        page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
        page.get_by_role("button", name="Chi tiết & thông số gốc", exact=True).first.click()
    page.set_viewport_size({"width": width, "height": 1000})
    page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
    component = panel.locator(".related-batteries")
    expect(component.locator(".related-battery-row").first).not_to_be_visible()
    component.locator("summary").press("Enter")
    expect(component.locator(".related-battery-name .link")).to_have_text(["Battery 1", "Battery 2"])
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "75 %"])
    expect(component.locator(".related-battery-power strong")).to_have_text(
        ["0 kW", "-1.23 kW"]
    )
    expect(component).not_to_contain_text("99 kW")
    contrast = component.evaluate("""node=>{
      const rgb=s=>s.match(/[\\d.]+/g).slice(0,3).map(x=>Number(x)/255);
      const lum=s=>{const v=rgb(s).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
        return v[0]*.2126+v[1]*.7152+v[2]*.0722;};
      const bg=lum(getComputedStyle(node).backgroundColor);
      return [...node.querySelectorAll('summary span,.link,.small,strong')].map(n=>{
        const fg=lum(getComputedStyle(n).color);return (Math.max(bg,fg)+.05)/(Math.min(bg,fg)+.05);
      });
    }""")
    assert min(contrast) >= 4.5
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
    assert page.request.get(origin + "/api/commands").json() == []
    output = Path("work/qa-gw46")
    output.mkdir(parents=True, exist_ok=True)
    component.screenshot(path=str(output / f"batteries-{language}-{theme}.png"))


def test_child_expiry_does_not_inherit_parent_or_sibling_receipt(browser_page):
    page, origin = browser_page
    page.clock.install()
    panel, state = open_monitor(page, origin, seconds=6)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "75 %"])
    page.clock.run_for(7001)
    expect(component.locator(".related-battery-soc strong")).to_have_text(["—", "75 %"])
    expect(component.locator(".related-battery-power strong")).to_have_text(["—", "-1.23 kW"])
    expect(panel.locator(".device-report-current")).to_have_text("—")


def test_popover_focus_preserves_choice_then_local_refresh_and_revocation_clear_values(browser_page):
    page, origin = browser_page
    page.clock.install()
    panel, state = open_monitor(page, origin)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    count = state["count"]
    state["value"] = 81
    page.clock.run_for(15001)
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "81 %"])
    assert state["count"] > count
    page.get_by_role("button", name="Load latest receipt", exact=True).click()
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "81 %"])
    expect(component).to_have_attribute("open", "")
    state["fail"] = True
    page.get_by_role("button", name="Load latest receipt", exact=True).click()
    expect(page.locator(".related-batteries")).to_have_count(0)
    expect(
        page.get_by_text("Could not refresh. Check your session and SolarOne connection.", exact=True)
    ).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_catalog_names_stay_global_and_foreign_or_duplicate_children_never_render(browser_page):
    page, origin = browser_page
    page.route(
        "**/battery-fixture",
        lambda route: route.fulfill(
            content_type="text/html",
            body='<html><head><link rel="stylesheet" href="/static/app.css"></head><body></body></html>',
        ),
    )
    page.goto(origin + "/battery-fixture")
    result = page.evaluate("""async()=>{
      const {relatedBatteries}=await import('/static/related-batteries.js');
      const {setLanguage}=await import('/static/i18n.js');setLanguage('en');
      const e=(t,text='',cls='')=>{const n=document.createElement(t);n.textContent=text;n.className=cls;return n;};
      const div=(cls,...children)=>{const n=e('div','',cls);n.append(...children.filter(Boolean));return n;};
      const parent={id:'p',site_id:'s'},child={id:'z',vendor_id:'Z',site_id:'s',parent_id:'p',type:'BAT_SYS'};
      const ui={e,div,state:{fleet:{devices:[{...child,id:'a',vendor_id:'A'},child]}},btn:(text)=>e('button',text)};
      const report={parent_id:'p',site_id:'s',children:[child],quality:'VENDOR_REPORTED',control_eligible:false};
      const node=relatedBatteries(ui,parent,report);document.body.append(node);node.open=true;
      return {title:node.querySelector('.related-battery-name').textContent,
        foreign:relatedBatteries(ui,parent,{...report,children:[{...child,site_id:'other'}]})===null,
        wrongParent:relatedBatteries(ui,parent,{...report,parent_id:'other'})===null,
        duplicate:relatedBatteries(ui,parent,{...report,children:[child,child]})===null};
    }""")
    assert result == {"title": "Battery 2Z", "foreign": True, "wrongParent": True, "duplicate": True}


def test_battery_detail_uses_own_battery_metrics_instead_of_inverter_gauge(browser_page):
    page, origin = browser_page

    def detail(route):
        response = route.fetch()
        body = response.json()
        body["device"]["type"] = "BAT_SYS"
        body["latest"].update(receipt())
        body["latest"]["reported"] = {
            "serial": body["device"]["vendor_id"],
            "ac_kw": 999,
            "battery_soc_pct": 0,
            "battery_power_kw": -1.25,
            "periods": {},
        }
        route.fulfill(response=response, json=body)

    page.route("**/api/devices/*", detail)
    page.route("**/api/devices/*/history", lambda route: route.fulfill(json={"samples": []}))
    login(page, origin, "ui-admin")
    page.goto(origin + "/#devices/main")
    page.get_by_role("button", name="Detail & native readings", exact=True).first.click()
    panel = page.locator(".device-report-panel")
    expect(panel.get_by_role("heading", name="Battery monitoring", exact=True)).to_be_visible()
    expect(panel.locator(".equipment-power-dial")).to_have_count(0)
    expect(panel.locator(".device-battery-metrics")).to_contain_text("0 %")
    expect(panel.locator(".device-battery-metrics")).to_contain_text("-1.25 kW")
    expect(panel.locator(".device-battery-metrics")).not_to_contain_text("999")
    expect(panel.locator(".device-report-energy")).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


def test_inverter_disclosure_shows_explicit_bank_ports_directly_without_allocating_bank_totals(browser_page):
    page, origin = browser_page
    panel, state = open_monitor(page, origin, nested=True)
    component = panel.locator(".related-batteries")
    component.locator("summary").press("Enter")
    expect(component.locator("summary b")).to_have_text("2")
    expect(component.locator(".related-battery-name .link")).to_have_text(["Battery 1", "Battery 2"])
    expect(component.locator(".related-battery-name")).to_contain_text(
        ["Bank North · Port 1", "Bank North · Port 2"]
    )
    expect(component.locator(".related-battery-soc strong")).to_have_text(["0 %", "75 %"])
    expect(component).not_to_contain_text("999")
    assert page.request.get(origin + "/api/commands").json() == []
