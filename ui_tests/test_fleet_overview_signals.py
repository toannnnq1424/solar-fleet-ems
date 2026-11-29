"""Fleet Overview rendering and scoped requests in an isolated browser."""

import re
from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect

TREND_PATH = "**/api/fleet/overview-trends?*"
ALARM_READ = "**/api/fleet/overview-alarms/SIM-SITE-0/read"
TREND_READ = "**/api/fleet/overview-trends/SIM-SITE-0/read"
FIXTURE_NOW = datetime(2026, 11, 28, 16, 58, tzinfo=UTC)
CONTEXT = "fixture-scope"


def series(source="VENDOR_REPORTED", points=()):
    return {
        "state": "AVAILABLE",
        "source": source,
        "day": "2026-11-28",
        "timezone": "Asia/Ho_Chi_Minh",
        "metric": "pv_w",
        "unit": "W",
        "points": [
            {"timestamp": f"2026-11-28T{time}:00Z", "value": value}
            for time, value in points
        ],
    }


def trend_sites(request):
    return parse_qs(urlsplit(request.url).query)["site_id"]


def disable_live_stream(page):
    page.add_init_script("window.WebSocket=class {constructor(){queueMicrotask(()=>this.onopen?.());}close(){}};")


def vendor_alarm(count=0, coverage="opened_last_31_days", context=CONTEXT, **scoped):
    return {"source": "VENDOR_ALARMS", "context": context, "count": count, "coverage": coverage,
            "valid_until": (FIXTURE_NOW + timedelta(minutes=1)).isoformat(), **scoped}


def fleet_with_alarm_capability(route, *, count=3, can_read=True, context=CONTEXT, **capability):
    response = route.fetch()
    body = response.json()
    body["sites"][0]["operations"]["alerts"].update(count=count, can_read=can_read, context=context, **capability)
    route.fulfill(response=response, json=body)


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_fleet_signals_localize_and_partial_opens_existing_equipment_tab(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 900})
    disable_live_stream(page)
    now = FIXTURE_NOW
    page.clock.set_fixed_time(now)
    valid_until = (now + timedelta(minutes=5)).isoformat()
    receipt = {"received_at": now.isoformat(), "receipt_valid_until": valid_until}

    def fleet(route):
        response = route.fetch()
        data = response.json()
        for site, state, count in zip(
            data["sites"], ["PARTIAL_OFFLINE", "OFFLINE", "ONLINE"], [1234, 0, None], strict=True
        ):
            site["operations"] = {"connection": {"state": state, "valid_until": valid_until},
                                  "alerts": {"count": count}}
        data["sites"][0]["vendor_report"] = {"operating_status": {**receipt, "state": "WORKING"}}
        data["sites"].append({**data["sites"][2], "id": "SIM-INCOMPLETE", "name": "SIMULATOR plant 4",
                              "operations": {"connection": {"state": "ONLINE", "valid_until": now.isoformat()}}})
        route.fulfill(response=response, json=data)

    def trends(route):
        available = {
            "SIM-SITE-0": series(points=[("00:00", 0), ("01:00", 550), ("02:00", None),
                                         ("04:00", 1250), ("05:00", 1000)]),
            "SIM-SITE-1": series("STORED_TELEMETRY", [("01:00", 0)]),
        }
        route.fulfill(json={"trends": {site: available.get(site, {"state": "UNAVAILABLE"})
                                      for site in trend_sites(route.request)}})

    page.route("**/api/fleet", fleet)
    page.route(TREND_PATH, trends)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    vi = language == "vi"
    directory = page.locator(".fleet-directory-section")
    for label in (("Kết nối", "Cảnh báo", "Phát điện trong ngày") if vi else
                  ("Connection", "Alerts", "Intraday production")):
        expect(directory.get_by_role("columnheader", name=label, exact=True)).to_have_attribute("scope", "col")
    rows = directory.locator("[data-fleet-plant]")
    partial = directory.locator('[data-fleet-plant="SIM-SITE-0"]')
    expect(partial.locator('[data-fleet-column="status"]')).to_have_text("Đang chạy" if vi else "Running")
    expect(rows.locator('[data-fleet-column="connection"]')).to_have_text(
        ["Ngoại tuyến một phần", "Ngoại tuyến", "Trực tuyến", "Chưa đủ dữ liệu"]
        if vi else ["Partially offline", "Offline", "Online", "Incomplete"]
    )
    alerts = rows.locator('[data-fleet-column="alerts"]')
    expect(alerts).to_have_text(["1,234", "0", "Chưa có dữ liệu" if vi else "Unavailable",
                                "Chưa có dữ liệu" if vi else "Unavailable"])
    expect(alerts.nth(1).locator(".badge")).to_have_attribute(
        "title", "Không có cảnh báo đang mở" if vi else "No open alerts"
    )
    description = ("Công suất phát trong ngày" if vi else "Intraday production power")
    chart = partial.get_by_role("img", name=re.compile(description))
    expect(chart).to_have_attribute("aria-label", re.compile(r"28/11/2026.*1\.25 kW"))
    expect(chart).to_have_attribute("aria-label", re.compile("Có khoảng thiếu số đo" if vi else "Contains gaps"))
    expect(chart.locator("polyline")).to_have_count(2)
    expect(chart.locator("polygon")).to_have_count(2)
    assert chart.locator("polyline").first.get_attribute("points").startswith("3.0,27.0 ")
    zero_chart = rows.nth(1).get_by_role("img", name=re.compile(r"0 kW"))
    expect(zero_chart.locator("circle")).to_have_attribute("cy", "27.0")
    expect(rows.nth(2).locator('[data-fleet-column="trend"]')).to_have_text("Chưa có dữ liệu" if vi else "No data")

    if vi:
        directory.get_by_label("Cách xem", exact=True).select_option("cards")
        expect(directory.locator("#fleet-plant-results")).to_have_attribute("data-view", "cards")
        expect(partial.get_by_text("Kết nối", exact=True)).to_be_visible()
        chart.scroll_into_view_if_needed()
        expect(chart).to_be_in_viewport()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    partial_button = partial.get_by_role("button", name="Ngoại tuyến một phần · Xem thiết bị của nhà máy" if vi else
                                         "Partially offline · View plant equipment")
    partial_button.press("Enter")
    expect(page.get_by_role("tab", name="Thiết bị" if vi else "Equipment", exact=True)).to_have_attribute(
        "aria-selected", "true"
    )
    expect(page.get_by_label("Phạm vi nhà máy" if vi else "Plant scope", exact=True)).to_have_value("SIM-SITE-0")


def test_fleet_trends_scope_requests_and_retry_without_losing_filters(browser_page):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    delayed = []
    requests = []
    fail = True

    def fleet(route):
        response = route.fetch()
        data = response.json()
        base = data["sites"][0]
        data["sites"].extend({**base, "id": f"SIM-EXTRA-{index}", "name": f"ZZ fixture site {index}"}
                             for index in range(20))
        route.fulfill(response=response, json=data)

    def trends(route):
        nonlocal fail
        ids = trend_sites(route.request)
        requests.append(ids)
        if len(ids) > 1:
            delayed.append(route)
        elif fail:
            fail = False
            route.fulfill(status=503, json={"detail": "PRIVATE_TEST_DETAIL"})
        else:
            route.fulfill(json={"trends": {ids[0]: series(points=[("03:00", 2500)])}})

    page.route("**/api/fleet", fleet)
    page.route(TREND_PATH, trends)
    with page.expect_request(TREND_PATH):
        login(page, origin, "ui-admin")
    directory = page.locator(".fleet-directory-section")
    search = directory.get_by_role("searchbox", name="Find a plant", exact=True)
    search.fill("plant 2")
    expect(directory.get_by_text("Intraday production could not load.", exact=True)).to_be_visible()
    expect(search).to_be_focused()
    directory.get_by_role("button", name="Retry", exact=True).click()
    expect(directory.get_by_role("img", name=re.compile(r"Latest 2\.5 kW"))).to_be_visible()
    expect(directory.get_by_text("Intraday production could not load.", exact=True)).to_be_hidden()
    assert len(requests[0]) == 15
    assert requests[1:] == [["SIM-SITE-1"], ["SIM-SITE-1"]]
    assert len(delayed) == 1
    with page.expect_response(delayed[0].request.url):
        delayed[0].fulfill(json={"trends": {"SIM-SITE-1": series(points=[("02:00", 9000)])}})
    expect(search).to_have_value("plant 2")
    expect(directory.get_by_role("img", name=re.compile(r"Latest 2\.5 kW"))).to_have_count(1)
    expect(directory.get_by_role("img", name=re.compile(r"Latest 9 kW"))).to_have_count(0)


@pytest.mark.parametrize("relative", [False, True])
def test_vendor_trend_load_requires_click_and_expires_at_source_midnight(browser_page, relative):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.install(time=FIXTURE_NOW)
    posts = []
    next_day = False

    def local_trends(route):
        route.fulfill(json={"trends": {
            site: {**series(), "state": "UNAVAILABLE", "source": None,
                   "can_read": site == "SIM-SITE-0" and not next_day,
                   "context": CONTEXT,
                   "day": "2026-11-29" if next_day else "2026-11-28"}
            for site in trend_sites(route.request)
        }})

    page.route(TREND_PATH, local_trends)
    page.route("**/api/fleet/overview-trends/*/read", lambda route: posts.append(route))
    login(page, origin, "ui-admin")
    directory = page.locator(".fleet-directory-section")
    row = directory.locator('[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name="Load vendor trend", exact=True)
    expect(action).to_be_visible()
    expect(directory.get_by_role("button", name="Load vendor trend", exact=True)).to_have_count(1)
    assert not posts

    with page.expect_request("**/api/fleet/overview-trends/SIM-SITE-0/read") as request:
        action.press("Enter")
    assert request.value.method == "POST"
    directory.get_by_label("View", exact=True).select_option("cards")
    expect(action).to_have_count(0)
    expect(row.get_by_role("status")).to_have_text("Loading from vendor…")
    assert len(posts) == 1

    result = {**series("VENDOR_TREND", [("03:00", 0), ("04:00", 42.5 if relative else 1250)]),
              "can_read": True, "context": CONTEXT}
    if relative:
        result.update(metric="pv_relative", unit="%")
    posts[0].fulfill(json=result)
    chart = row.get_by_role("img", name=re.compile("Intraday production"))
    if relative:
        expect(chart).to_have_attribute("aria-label", re.compile(r"% of the day's available peak.*Latest 42\.5%"))
        expect(chart).not_to_have_attribute("aria-label", re.compile(r"kW"))
        expect(row.get_by_text("Relative to peak", exact=True)).to_be_visible()
        expect(chart.locator("polyline")).to_have_attribute("points", "3.0,27.0 109.0,16.8")
    else:
        expect(chart).to_have_attribute("aria-label", re.compile(r"Latest 1\.25 kW"))
    next_day = True
    page.clock.fast_forward(3 * 60 * 1000)
    expect(chart).to_have_count(0)
    expect(action).to_have_count(0)
    expect(row.locator('[data-fleet-column="trend"] > dd')).to_have_text("No data")
    assert len(posts) == 1


def test_vendor_alarm_zero_keeps_solarone_count_and_keyboard_focus_through_expiry(browser_page):
    page, origin = browser_page
    disable_live_stream(page)
    page.set_viewport_size({"width": 1040, "height": 800})
    page.clock.install(time=FIXTURE_NOW)
    posted = []
    page.route("**/api/fleet", fleet_with_alarm_capability)
    page.route(ALARM_READ, lambda route: posted.append(route))
    login(page, origin, "ui-admin")
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name="Check vendor", exact=True)
    identity = row.get_by_role("button", name="SIMULATOR plant 1", exact=True)
    baseline = row.locator(".fleet-alert-local")
    expect(action).to_be_visible()
    expect(action).to_have_accessible_description("SIMULATOR plant 1")
    assert not posted
    identity.focus()
    page.keyboard.press("Tab")
    expect(action).to_be_focused()
    assert action.evaluate("""el => {
      const rect = el.getBoundingClientRect(), cells = el.closest('tr').cells;
      return rect.left >= cells[0].getBoundingClientRect().right &&
        rect.right <= cells[cells.length - 1].getBoundingClientRect().left;
    }""")
    with page.expect_request(ALARM_READ):
        page.keyboard.press("Space")
    cell = row.locator('[data-fleet-column="alerts"]')
    pending = cell.get_by_role("status")
    expect(pending).to_have_text("Loading from vendor…")
    expect(pending).to_be_focused()
    expect(baseline).to_have_text(re.compile(r"3\s*SolarOne"))
    posted[0].fulfill(json=vendor_alarm())
    count = row.get_by_role("button", name="View plant alarms · 0 · Opened in last 31 days", exact=True)
    expect(count).to_be_focused()
    expect(baseline).to_have_text(re.compile(r"3\s*SolarOne"))
    assert posted[0].request.method == "POST"
    page.clock.fast_forward(120_000)
    expect(action).to_be_focused()
    expect(count).to_have_count(0)
    page.keyboard.press("Shift+Tab")
    expect(identity).to_be_focused()
    assert len(posted) == 1


@pytest.mark.parametrize(("language", "coverage", "label", "inverter_count"), [
    ("vi", "inverter_current", "Biến tần · hiện tại", 1),
    ("en", "inverter_opened_last_31_days", "Inverter · opened in last 31 days", 1),
    ("en", "inverter_current", None, 2),
])
def test_inverter_alert_scope_and_pv_aggregation_are_explicit(browser_page, language, coverage, label, inverter_count):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    page.route("**/api/fleet", fleet_with_alarm_capability)
    page.route(ALARM_READ, lambda route: route.fulfill(json=vendor_alarm(
        2, coverage, inverter_count=inverter_count)))
    page.route(TREND_PATH, lambda route: route.fulfill(json={"trends": {
        "SIM-SITE-0": {**series("VENDOR_REPORTED", [("04:00", 1250)]),
                       "aggregation": "inverter_production", "inverter_count": 4 if language == "vi" else 1},
    }}))
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name="Kiểm tra hãng" if language == "vi" else "Check vendor", exact=True)
    action.press("Enter")
    cell = row.locator('[data-fleet-column="alerts"]')
    if label:
        expect(cell.get_by_text(label, exact=True)).to_be_visible()
        link = cell.get_by_role("button", name=re.compile(re.escape(label)))
        expect(link).to_be_focused()
        expect(link).to_have_accessible_description("SIMULATOR plant 1")
    else:
        expect(cell.get_by_role("status")).to_have_text("Alarm read failed")
        expect(cell.get_by_role("button", name="Retry vendor alerts")).to_be_focused()
    aggregation = "Tổng công suất PV theo 4 biến tần" if language == "vi" else "PV power from 1 inverter"
    expect(row.get_by_text(aggregation, exact=True)).to_be_visible()
    expect(row.get_by_role("img", name=re.compile(aggregation))).to_have_count(1)
    if label:
        page.keyboard.press("Enter")
        expect(page.get_by_role("tab", name="Báo động" if language == "vi" else "Alarms", exact=True)).to_have_attribute(
            "aria-selected", "true"
        )


@pytest.mark.parametrize("kind", ["alerts", "trend"])
def test_vendor_read_does_not_return_to_a_filtered_out_plant(browser_page, kind):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    posts = []
    path = ALARM_READ if kind == "alerts" else TREND_READ
    name = "Check vendor" if kind == "alerts" else "Load vendor trend"
    page.route("**/api/fleet", fleet_with_alarm_capability)
    page.route(TREND_PATH, lambda route: route.fulfill(json={"trends": {
        "SIM-SITE-0": {**series(None), "state": "UNAVAILABLE", "can_read": True, "context": CONTEXT},
    }}))
    page.route(path, lambda route: posts.append(route))
    login(page, origin, "ui-admin")
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name=name, exact=True)
    with page.expect_request(path):
        action.press("Enter")
    search = page.get_by_role("searchbox", name="Find a plant")
    search.fill("plant 2")
    expect(row).to_have_count(0)
    search.clear()
    expect(action).to_have_attribute("aria-disabled", "true")
    action.focus()
    page.keyboard.press("Enter")
    assert len(posts) == 1
    payload = vendor_alarm(9) if kind == "alerts" else {
        **series("VENDOR_TREND", [("04:00", 9000)]), "context": CONTEXT,
    }
    posts[0].fulfill(json=payload)
    expect(action).to_be_enabled()
    expect(action).to_be_focused()
    expect(row.get_by_role("button", name=re.compile(r"View plant alarms · 9"))).to_have_count(0)
    expect(row.get_by_role("img", name=re.compile(r"Latest 9 kW"))).to_have_count(0)
    assert len(posts) == 1


def test_pending_alert_is_discarded_when_fleet_revokes_the_read(browser_page):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    posts = []
    can_read = True
    count = 3

    def fleet(route):
        fleet_with_alarm_capability(route, count=count, can_read=can_read)

    page.route("**/api/fleet", fleet)
    page.route(ALARM_READ, lambda route: posts.append(route))
    login(page, origin, "ui-admin")
    directory = page.locator(".fleet-directory-section")
    cell = directory.locator('tr[data-fleet-plant="SIM-SITE-0"] td[data-fleet-column="alerts"]')
    with page.expect_request(ALARM_READ):
        cell.get_by_role("button", name="Check vendor").press("Enter")
    expect(cell.get_by_role("status")).to_be_focused()
    can_read, count = False, 4
    page.evaluate("""document.dispatchEvent(new CustomEvent('solar-readings-ready', {
        detail: {type: 'changes', changes: [{topic: 'incidents', site_id: 'SIM-SITE-0'}]}
    }))""")
    baseline = cell.get_by_text("4", exact=True)
    expect(baseline).to_be_focused()
    with page.expect_response(posts[0].request.url):
        posts[0].fulfill(json=vendor_alarm(9))
    expect(baseline).to_be_focused()
    expect(cell).to_have_text("4")
    expect(cell.get_by_role("button")).to_have_count(0)


def test_pending_trend_waits_for_the_refreshed_context(browser_page):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    posts, refreshes = [], []
    revised = False

    def local_trends(route):
        if revised:
            refreshes.append(route)
        else:
            route.fulfill(json={"trends": {"SIM-SITE-0": {
                **series(None), "state": "UNAVAILABLE", "can_read": True, "context": CONTEXT,
            }}})

    page.route(TREND_PATH, local_trends)
    page.route(TREND_READ, lambda route: posts.append(route))
    login(page, origin, "ui-admin")
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name="Load vendor trend", exact=True)
    with page.expect_request(TREND_READ):
        action.press("Enter")
    pending = row.get_by_role("status")
    expect(pending).to_be_focused()
    revised = True
    with page.expect_request(TREND_PATH):
        page.evaluate("document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail:{type:'reset'}}))")
    with page.expect_response(posts[0].request.url):
        posts[0].fulfill(json={**series("VENDOR_TREND", [("04:00", 9000)]), "context": CONTEXT})
    expect(pending).to_be_focused()
    expect(row.get_by_role("img", name=re.compile(r"Latest 9 kW"))).to_have_count(0)
    refreshes[0].fulfill(json={"trends": {"SIM-SITE-0": {
        **series(None), "state": "UNAVAILABLE", "can_read": True, "context": "new-scope",
    }}})
    expect(action).to_be_focused()
    expect(row.get_by_role("img", name=re.compile(r"Latest 9 kW"))).to_have_count(0)
    assert len(posts) == 1


@pytest.mark.parametrize("language,width", [("en", 1440), ("vi", 390)])
def test_sems_alarm_period_is_explicit_localized_and_preserves_scope(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({"width": width, "height": 900})
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    page.route("**/api/fleet", lambda route: fleet_with_alarm_capability(route, calendar_window=True))
    page.route(TREND_PATH, lambda route: route.fulfill(json={"trends": {}}))
    posts = []
    dates = {"start_day": "2026-11-01", "end_day": "2026-11-28"}

    def alarms(route):
        posts.append(route.request.post_data_json)
        route.fulfill(json=vendor_alarm(0, "inverter_calendar_window", window=dates, inverter_count=2))

    page.route(ALARM_READ, alarms)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option(language)
    vi = language == "vi"
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    action = row.get_by_role("button", name="Chọn kỳ cảnh báo" if vi else "Choose alarm period")
    action.press("Enter")
    dialog = page.get_by_role("dialog", name="Kỳ cảnh báo SEMS+" if vi else "SEMS+ alarm period")
    start = dialog.get_by_label("Từ ngày" if vi else "Start date")
    end = dialog.get_by_label("Đến ngày" if vi else "End date")
    submit = dialog.get_by_role("button", name="Đọc cảnh báo" if vi else "Read alerts")
    expect(start).to_be_focused()
    assert start.input_value() == end.input_value() == "" and not posts
    page.keyboard.press("Escape")
    expect(action).to_be_focused()
    action.press("Space")
    start.fill(dates["start_day"])
    end.fill("2026-12-02")
    submit.click()
    expect(dialog.get_by_role("alert")).to_have_text(
        "Chọn khoảng từ 1 đến 31 ngày theo thứ tự." if vi else "Select an ordered range of 1 to 31 days."
    )
    assert not posts
    end.fill(dates["end_day"])
    submit.click()
    expect(dialog).not_to_be_visible()
    scope = "Còn mở · 2 biến tần" if vi else "Still open · 2 inverters"
    count = row.get_by_role("button", name=re.compile(re.escape("0 · " + scope)))
    expect(count).to_be_focused()
    expect(row.get_by_text("SolarOne", exact=True)).to_be_visible()
    assert count.get_attribute("aria-label").endswith(page.evaluate(
        """([start, end]) => new Intl.DateTimeFormat(undefined, {
            dateStyle:'short', timeZone:'UTC'
        }).formatRange(new Date(start),new Date(end))""", list(dates.values()),
    ))
    assert posts == [{"window": dates}]


@pytest.mark.parametrize("retry", [None, "station_history_read_cooldown", "local_rate_budget_exhausted"])
def test_vendor_signals_load_on_entry_and_reuse_cached_values(browser_page, retry):
    page, origin = browser_page
    disable_live_stream(page)
    page.clock.set_fixed_time(FIXTURE_NOW)
    alarms = vendor_alarm(0)
    loaded = {**series("VENDOR_TREND", [("04:00", 0), ("04:30", 500)]),
              "can_read": True, "auto_read": True, "context": CONTEXT}
    unloaded = {**loaded, "state": "UNAVAILABLE", "points": []}
    requests = []
    show_cache = False

    def fleet(route):
        kwargs = {"auto_read": True}
        if show_cache:
            kwargs["cached_read"] = alarms
        fleet_with_alarm_capability(route, count=None, **kwargs)

    def respond(route, kind, payload):
        first_trend = kind == "trend" and not any(name == "trend" for name, _ in requests)
        requests.append((kind, route.request.post_data_json))
        if retry and first_trend:
            route.fulfill(status=409, headers={"Retry-After": "1"},
                          json={"detail": retry})
        else:
            route.fulfill(json=payload)

    page.route("**/api/fleet", fleet)
    page.route(TREND_PATH, lambda route: route.fulfill(json={"trends": {
        "SIM-SITE-0": loaded if show_cache else unloaded,
    }}))
    page.route(ALARM_READ, lambda route: respond(route, "alarm", alarms))
    page.route(TREND_READ, lambda route: respond(route, "trend", loaded))
    login(page, origin, "ui-admin")
    row = page.locator('tr[data-fleet-plant="SIM-SITE-0"]')
    expect(row.get_by_role("img", name=re.compile("Intraday production power"))).to_have_count(1, timeout=12000)
    expect(row.locator('td[data-fleet-column="pv"]')).to_contain_text('Chart sample')
    expect(row.get_by_role("button", name=re.compile("View plant alarms · 0"))).to_have_count(1)
    expected = [("alarm", {"reuse": True}), ("trend", {"reuse": True})]
    if retry:
        expected.append(("trend", {"reuse": True}))
    assert sorted(requests) == expected
    show_cache = True
    page.reload()
    expect(row.get_by_role("img", name=re.compile("Intraday production power"))).to_have_count(1)
    expect(row.get_by_role("button", name=re.compile("View plant alarms · 0"))).to_have_count(1)
    assert len(requests) == len(expected)
