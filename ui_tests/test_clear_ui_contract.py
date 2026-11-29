"""Non-technical UI contracts. Isolated simulator only; no vendor traffic."""

from datetime import UTC, datetime, timedelta

from conftest import login, select_control_function
from playwright.sync_api import expect


def test_email_only_guidance_never_claims_authentication(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#settings/main/connections")
    page.get_by_role("button", name="+ Add vendor account", exact=True).click()
    page.get_by_role("dialog").get_by_role("button").filter(
        has=page.locator(".vendor-wordmark", has_text="Deye")
    ).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label('Account region',exact=True).select_option('eu')
    expect(dialog).to_contain_text("Your administrator has not configured")
    expect(dialog.locator("input")).to_have_count(0)
    expect(dialog).not_to_contain_text("Successfully authenticated")
    dialog.get_by_role('button',name='Application setup · administrator',exact=True).click()
    expect(dialog).to_contain_text('Administrator setup only')
    expect(dialog.locator('input[type="password"]')).to_have_count(2)
    dialog.get_by_role("button", name="Back to account connection", exact=True).click()
    dialog.get_by_role("button", name="Advanced API connection", exact=True).click()
    expect(dialog.get_by_role("button", name="Save connection", exact=True)).to_be_visible()
    expect(dialog.locator('input[type="password"]')).not_to_have_count(0)


def test_site_unknown_values_have_no_demo_chart_or_fake_equipment(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.route("**/overview-summary", lambda route: route.fulfill(json={
        "site": {"id": "SIM-SITE-0", "name": "SIMULATOR no measurements"},
        "plant_status": {"status": "UNKNOWN"}, "equipment": {"items": []},
    }))
    page.route("**/telemetry-timeseries?**", lambda route: route.fulfill(json={
        "samples": [], "total_points": 0, "reason": "STORED_TELEMETRY",
    }))
    page.goto(origin + "/#overview/main/overview")
    expect(page.locator(".site-heading")).to_contain_text("Awaiting plant readings")
    expect(page.locator(".site-metrics")).not_to_contain_text("0 kW")
    expect(page.locator(".measurement-chart circle")).to_have_count(0)
    expect(page.locator(".dashboard-chart .measurement-chart")).to_have_count(0)
    expect(page.locator(".overview-history-empty")).to_contain_text("No eligible power time series yet")
    expect(page.locator(".overview-history-empty")).not_to_contain_text("Daily aggregates remain available")
    expect(page.locator("#content")).to_contain_text("No synchronized equipment")
    expect(page.locator("#content")).not_to_contain_text("30 %")
    page.get_by_role("button", name="Show all plants", exact=True).click()
    expect(page.get_by_label("Plant scope", exact=True)).to_have_value("")
    expect(page.locator(".site-heading")).to_have_count(0)


def test_primary_routes_use_svg_icons_and_reflow(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    routes = ["overview/main", "plants/main", "plants/map", "devices/main",
              "operations/main/control", "operations/main/schedules", "operations/main/rules",
              "reports/main", "reports/analytics", "incidents/main", "incidents/health",
              "operations/main/journal", "settings/main/users", "settings/main/connections"]
    page.get_by_label("Language / Ngôn ngữ").select_option("vi")
    for width in (1600, 430):
        page.set_viewport_size({"width": width, "height": 1000})
        for route in routes:
            page.goto(origin + "/#" + route)
            expect(page.locator("#content .progress-loading")).to_have_count(0)
            expect(page.locator("#content")).not_to_contain_text("Chưa tải được trang")
            assert page.evaluate("! /\\p{Extended_Pictographic}/u.test(document.body.innerText)"), route
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), (route, width)
            assert page.locator(".sidebar svg.ui-icon").count() >= 10
    page.goto(origin + "/#operations/main/rules")
    expect(page.locator(".engineering-tools")).not_to_have_attribute("open", "")


def test_plant_illustrations_match_explicit_type_and_remain_labeled(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#plants/main")
    page.get_by_role("button", name="+ Add plant", exact=True).click()
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_label("Installation type", exact=True)).to_have_value("")
    expect(dialog.locator('.step-item[aria-current="step"]')).to_have_count(1)
    expect(dialog.locator('.step-item.completed')).to_have_count(0)
    expect(dialog.locator(".plant-type-choices img")).to_have_count(3)
    expect(dialog.locator(".plant-type-choices figcaption")).to_have_text(["Illustration"] * 3)
    dialog.get_by_role("button", name="Residential", exact=True).click()
    expect(dialog.get_by_label("Installation type", exact=True)).to_have_value("RESIDENTIAL")
    expect(dialog.get_by_role("button", name="Residential", exact=True)).to_have_attribute("aria-pressed", "true")
    page.keyboard.press("Escape")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.route("**/overview-summary", lambda route: route.fulfill(json={
        "site": {"id": "SIM-SITE-0", "name": "SIMULATOR factory", "declared_specs": {"plant_type": "ROOFTOP_CI"}},
    }))
    page.goto(origin + "/#overview/main/plant_info")
    expect(page.locator(".site-heading img")).to_have_attribute("src", "/static/img/plant_commercial.jpg")
    expect(page.locator(".site-heading figcaption")).to_have_text("Illustration")
    page.wait_for_function("() => { const img = document.querySelector('.site-heading img'); return img?.complete && img.naturalWidth > 0; }")


def test_all_control_capabilities_remain_discoverable_with_plain_labels(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.goto(origin + "/#operations/main/control")
    data = page.request.get(origin + "/api/control/device-state/SIM-DEVICE-0").json()
    # Every intent remains selectable once, organized into compact function cards.
    expect(page.locator('.control-group-card').first).to_be_visible()
    intents = page.locator(".control-group-card").evaluate_all('nodes=>nodes.flatMap(n=>n.dataset.intents.split(" "))')
    assert sorted(intents) == sorted(c["intent"] for c in data["intent_capabilities"])
    expect(page.locator(".control-primary")).not_to_contain_text("SET_MAX_CHARGE_CURRENT")
    verified = next(c for c in data["intent_capabilities"] if c["state"] == "VERIFIED" and c["semantic_match"] == "exact")
    select_control_function(page, verified["intent"])
    expect(page.get_by_role("button", name="Preview change", exact=True)).to_be_visible()
    page.get_by_role("button", name="Preview change", exact=True).click()
    expect(page.get_by_role("dialog")).to_be_visible()
    # Opening the form does not send a physical command.
    assert page.request.get(origin + "/api/commands").json() == []


def test_weekly_timeline_uses_only_valid_saved_slots(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    result = page.evaluate("""async () => {
        const {scheduleTimeline} = await import('/static/schedule-timeline.js');
        const days = ['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'];
        const empty = scheduleTimeline([], days);
        const diagram = scheduleTimeline([
            {day:0,start:'06:00',end:'12:00',mode:'charge'},
            {day:6,start:'23:00',end:'24:00',mode:'hold'},
            {day:7,start:'00:00',end:'06:00',mode:'charge'},
            {day:2,start:'25:00',end:'26:00',mode:'discharge'},
            {day:2,start:'06:00',end:'05:00',mode:'discharge'},
            {day:3,start:'05:90',end:'08:00',mode:'charge'},
        ], days);
        return {empty:empty.querySelectorAll('rect').length,
            slots:[...diagram.querySelectorAll('rect')].map(el => ({
                x:Number(el.getAttribute('x')), width:Number(el.getAttribute('width')),
                label:el.textContent, style:el.getAttribute('style'),
            })), label:diagram.getAttribute('aria-label')};
    }""")
    assert result["empty"] == 0
    assert len(result["slots"]) == 2
    assert result["slots"][0]["x"] == 287.5
    assert result["slots"][0]["width"] == 197.5
    assert "Monday · 06:00–12:00" in result["slots"][0]["label"]
    assert "not execution status" in result["label"]
    assert all(slot["style"] is None for slot in result["slots"])


def test_login_keeps_form_values_when_switching_language(browser_page):
    page, origin = browser_page
    page.set_viewport_size({"width": 390, "height": 850})
    page.goto(origin)
    account = page.get_by_label("Local account", exact=True)
    account.fill("fixture-operator")
    page.get_by_label("Password", exact=True).fill("fixture-input")
    language = page.get_by_label("Language / Ngôn ngữ", exact=True)
    language.select_option("vi")
    expect(page.get_by_role("heading", name="Đăng nhập SolarOne", exact=True)).to_be_visible()
    expect(page.get_by_label("Tài khoản cục bộ", exact=True)).to_have_value("fixture-operator")
    expect(page.locator("input[type=password]")).to_have_value("fixture-input")
    expect(page.locator("html")).to_have_attribute("lang", "vi")
    language.select_option("en")
    expect(account).to_have_value("fixture-operator")
    expect(page.locator("input[type=password]")).to_have_value("fixture-input")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_fleet_list_sorts_qualified_measurements_and_keeps_account_filters(browser_page):
    page, origin = browser_page
    now = datetime.now(UTC)
    clock = {'received_at': now.isoformat(), 'receipt_valid_until': (now + timedelta(minutes=10)).isoformat()}
    day = '2026-11-20'
    changed = False

    def fleet(route):
        response = route.fetch()
        data = response.json()
        for index, site in enumerate(data['sites']):
            site.pop('vendor_report', None)
            site['name'] = ['Cơ sở 1', 'Cơ sở 2', 'Cơ sở 3', 'Cơ sở 4'][index]
            site['capacity_kwp'] = 5
        first, second = [site['id'] for site in data['sites'][:2]]
        base_device = data['devices'][0]
        data['devices'] = [
            {**base_device, 'id': 'fixture-count-1', 'site_id': first},
            {**base_device, 'id': 'fixture-count-2', 'site_id': second},
            {**base_device, 'id': 'fixture-count-3', 'site_id': second},
        ]
        data['sites'][0].update(
            vendor='SVE', account_label='Fixture account A', address='Tây Ninh',
            declared_specs={'plant_type': 'ROOFTOP_CI'},
            vendor_report={**clock, 'calendar_day': day, 'source_clock': '2026-11-19T23:55:00',
                           'periods': {'today': {'start_date': day, 'end_date': day,
                                                 'generation_kwh': 20 if changed else 0}},
                           'operating_status': {**clock, 'state': 'WAITING'}})
        data['sites'][1].update(
            vendor='GoodWe', account_label='Fixture account B',
            vendor_report={**clock, 'calendar_day': day,
                           'periods': {'today': {'start_date': day, 'end_date': day, 'generation_kwh': 12}},
                           'operating_status': {**clock, 'state': 'WORKING'}})
        route.fulfill(response=response, json=data)

    page.route('**/api/fleet', fleet)
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': 1440, 'height': 900})
    root = page.locator('.fleet-directory-section')
    rows = root.locator('[data-fleet-plant]')
    expect(rows).to_have_count(3)
    expect(root.get_by_role('columnheader', name='Vendor / Account')).to_be_visible()
    expect(root.get_by_role('columnheader', name='Equipment count')).to_have_count(1)
    equipment_counts = rows.locator('[data-fleet-column="deviceCount"]')
    expect(equipment_counts).to_have_text(['1', '2', '0'])
    today_cells = rows.locator('[data-fleet-column="today"]')
    viewport = root.locator('.fleet-table')
    expect(viewport).to_have_attribute('data-scroll-end-available', '')
    def pinned():
        return rows.first.evaluate('''row => [row.cells[0], row.cells[row.cells.length - 1]]
            .map(cell => [cell.getBoundingClientRect().left, getComputedStyle(cell).position])''')

    before = pinned()
    viewport.press('ArrowRight')
    expect(viewport).to_have_attribute('data-scroll-start-available', '')
    after = pinned()
    assert before == after and [cell[1] for cell in after] == ['sticky', 'sticky']
    equipment = root.get_by_role('button', name='Equipment count', exact=True)
    equipment.click()
    expect(equipment_counts).to_have_text(['2', '1', '0'])
    root.get_by_role('button', name='Plant', exact=True).click()
    expect(rows.first).to_contain_text('Fixture account A')
    expect(today_cells.first).to_have_text('0')
    expect(today_cells.nth(2)).to_have_text('No daily reading')
    thumbnail = rows.first.locator('img')
    expect(thumbnail).to_have_attribute('src', '/static/img/plant_commercial_thumb.webp')
    assert thumbnail.evaluate('img => img.complete && img.naturalWidth > 0')
    expect(rows.nth(2).locator('img')).to_have_attribute('src', '/static/img/plant_overview_thumb.webp')
    today = root.get_by_role('button', name='Generated today (kWh)', exact=True)
    today.click()
    expect(root.locator('th[aria-sort="descending"]')).to_contain_text('Generated today')
    expect(rows.first).to_contain_text('Cơ sở 2')
    expect(today).to_be_focused()
    today.click()
    expect(rows.first).to_contain_text('Cơ sở 1')
    expect(today_cells.last).to_have_text('No daily reading')
    root.get_by_text('Filters', exact=True).click()
    account = root.get_by_label('Vendor account', exact=True)
    account.fill('account a')
    expect(rows).to_have_count(1)
    root.get_by_label('Address', exact=True).fill('tay ninh')
    expect(rows).to_have_count(1)
    page.keyboard.press('Escape')
    expect(root.locator('.fleet-filter-options')).to_be_hidden()
    search = root.get_by_role('searchbox', name='Find a plant', exact=True)
    search.fill('no fixture matches this')
    expect(rows).to_have_count(0)
    expect(root.get_by_text('No matching plants', exact=True)).to_be_visible()
    search.fill('co so')
    page.get_by_role('tab', name='Attention inbox', exact=True).click()
    page.get_by_role('tab', name='Fleet overview', exact=True).click()
    expect(search).to_have_value('co so')
    expect(rows).to_have_count(1)
    changed = True
    search.focus()
    page.evaluate("document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'reset'}}))")
    expect(today_cells.first).to_have_text('20')
    expect(search).to_be_focused()
    page.set_viewport_size({'width': 390, 'height': 850})
    expect(root.get_by_label('Sort plants', exact=True)).to_be_visible()
    expect(rows.first).to_contain_text('Fixture account A')
    viewport = root.locator('.fleet-table')
    assert viewport.evaluate('el => el.scrollWidth > el.clientWidth')
    assert [cell[1] for cell in pinned()] == ['static', 'sticky']
    viewport.focus()
    viewport.press('ArrowRight')
    page.wait_for_function("() => document.querySelector('.fleet-table').scrollLeft > 0")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
