"""Synthetic status dial contracts; run only in main's consolidated UI phase.

The fixture serves the actual chart module and shared CSS to an outbound-blocked
browser. No login, vendor endpoint, saved session, device or hardware is used.
"""

from datetime import datetime, timedelta

import pytest
from playwright.sync_api import expect

NOW = "2026-10-13T05:00:00+00:00"  # Noon in the report's explicit UTC+07:00.
REPORT = {
    "day": "2026-10-13",
    "timezone": "UTC+07:00",
    "segments": [
        {"start_minute": 0, "end_minute": 60, "state": "running", "native_code": "PRIVATE-running"},
        {"start_minute": 120, "end_minute": 150, "state": "offline", "native_code": "PRIVATE-offline"},
    ],
}


def mount_dial(browser_page, report=None, *, now=NOW, table=False, language="en", bad_clock=None):
    page, origin = browser_page
    instant = datetime.fromisoformat(now)
    page.clock.install(time=instant - timedelta(seconds=1))
    page.clock.pause_at(instant)
    page.route(
        origin + "/status-dial-fixture",
        lambda route: route.fulfill(
            content_type="text/html",
            body='<!doctype html><html lang="en"><head><link rel="stylesheet" '
            'href="/static/app.css"></head><body></body></html>',
        ),
    )
    page.goto(origin + "/status-dial-fixture")
    page.evaluate(
        """async ({report,table,language,badClock}) => {
          const {deviceStatusPlot}=await import('/static/device-period-chart.js');
          const {setLanguage}=await import('/static/i18n.js');setLanguage(language);
          const e=(tag,text='',cls='')=>{
            const node=document.createElement(tag);node.textContent=text;node.className=cls;return node;
          };
          const div=(cls,...children)=>{
            const node=e('div','',cls);node.append(...children);return node;
          };
          window.statusReport=report;
          window.originalStatusReport=JSON.stringify(report);
          if(Array.isArray(report.segments)) {
            report.segments.forEach(segment=>{if(segment)Object.freeze(segment);});
            Object.freeze(report.segments);
          }
          Object.freeze(report);
          if(badClock) Date.now=()=>({nan:NaN,infinity:Infinity,overflow:1e20}[badClock]);
          window.drawStatus=(table=false)=>{
            window.statusRoot=deviceStatusPlot({e,div},window.statusReport,table);
            document.body.replaceChildren(window.statusRoot);
          };
          window.drawStatus(table);
          await document.fonts.ready;
        }""",
        {"report": REPORT if report is None else report, "table": table, "language": language,
         "badClock": bad_clock},
    )
    return page


def totals(page):
    return page.locator(".device-status-key").evaluate_all(
        "nodes=>Object.fromEntries(nodes.map(node=>[node.querySelector('span').textContent,"
        "Number(node.dataset.minutes)]))"
    )


def assert_report_unchanged(page):
    assert page.evaluate("JSON.stringify(window.statusReport)===window.originalStatusReport")
    expect(page.locator("body")).not_to_contain_text("PRIVATE-")


def test_current_day_separates_elapsed_gaps_future_and_last_report(browser_page):
    page = mount_dial(browser_page)
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 630, "Not yet": 720}
    assert sum(totals(page).values()) == 1440
    expect(page.locator(".device-status-arc")).to_have_count(2)
    expect(page.locator(".device-status-gap.no-data")).to_have_count(2)
    expect(page.locator(".device-status-gap.not-yet")).to_have_count(1)
    expect(page.locator(".device-status-arc.running")).to_have_attribute("stroke-dasharray", "60 1440")
    expect(page.locator(".device-status-gap.not-yet")).to_have_attribute("stroke-dashoffset", "-720")
    expect(page.get_by_role("img", name="Now · 12:00", exact=True)).to_be_visible()
    center = page.locator(".device-status-inspected")
    expect(center).to_have_attribute("data-kind", "now")
    expect(center).to_contain_text("Now · 12:00")
    expect(center.locator("strong")).to_have_text("No data")
    expect(center).not_to_contain_text("Offline")
    expect(center).not_to_contain_text("h")
    expect(page.locator(".device-status-tick")).to_have_count(24)
    expect(page.locator(".device-status-ring text")).to_have_text(["00", "06", "12", "18"])
    assert_report_unchanged(page)


def test_keyboard_inspects_reported_missing_and_future_intervals_and_escape_resets(browser_page):
    page = mount_dial(browser_page)
    center = page.locator(".device-status-inspected")
    running = page.get_by_role("button", name="Running 00:00 – 01:00", exact=True)
    running.focus()
    expect(center).to_contain_text("Reported")
    expect(center.locator("strong")).to_have_text("Running")
    expect(center).to_contain_text("1 h 0 m")
    expect(running).to_have_attribute("aria-pressed", "true")
    running.press("ArrowRight")
    missing = page.get_by_role("button", name="No data 01:00 – 02:00", exact=True)
    expect(missing).to_be_focused()
    expect(center).to_have_attribute("data-kind", "no-data")
    expect(center.locator("strong")).to_have_text("No data")
    missing.press("ArrowDown")
    offline = page.get_by_role("button", name="Offline 02:00 – 02:30", exact=True)
    expect(offline).to_be_focused()
    expect(center).to_contain_text("0 h 30 m")
    offline.press("End")
    future = page.get_by_role("button", name="Not yet 12:00 – 24:00", exact=True)
    expect(future).to_be_focused()
    expect(center.locator("strong")).to_have_text("Not yet")
    future.press("Home")
    expect(running).to_be_focused()
    running.press("Space")
    expect(center).to_contain_text("Reported")
    running.press("Enter")
    page.evaluate("window.escapeBubbled=false;document.addEventListener('keydown',e=>{if(e.key==='Escape')window.escapeBubbled=true;})")
    running.press("Escape")
    assert not page.evaluate("window.escapeBubbled")
    expect(center).to_have_attribute("data-kind", "now")
    expect(center.locator("strong")).to_have_text("No data")
    expect(page.locator('.device-status-interval[aria-pressed="true"]')).to_have_count(0)
    expect(page.locator('.device-status-interval[tabindex="0"]')).to_have_count(1)
    expect(page.locator(".device-status-help")).to_contain_text("← → Inspect")
    expect(page.locator(".device-status-help")).to_contain_text("Esc Reset")
    running.press("Tab")
    expect(page.get_by_role("button", name="Now", exact=True)).to_be_focused()
    assert_report_unchanged(page)


def test_past_day_keeps_full_day_missing_time_and_reported_table_rows(browser_page):
    page = mount_dial(browser_page, now="2026-10-14T05:00:00+00:00")
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 1350}
    expect(page.locator(".device-status-key.no-data strong")).to_have_text("22 h 30 m")
    expect(page.locator(".device-status-gap.not-yet")).to_have_count(0)
    expect(page.locator(".device-status-now")).to_be_hidden()
    expect(page.locator(".device-status-inspected")).to_contain_text("Reported")
    expect(page.locator(".device-status-inspected strong")).to_have_text("Offline")
    page.evaluate("window.drawStatus(true)")
    expect(page.locator("caption")).to_have_text("2026-10-13 · UTC+07:00")
    expect(page.get_by_role("columnheader")).to_have_text(["From", "To", "Status", "Duration"])
    expect(page.locator("tbody tr")).to_have_count(2)
    expect(page.locator("tbody tr").nth(0).locator("td")).to_have_text(["00:00", "01:00", "Running", "1 h 0 m"])
    expect(page.locator("tbody tr").nth(1).locator("td")).to_have_text(["02:00", "02:30", "Offline", "0 h 30 m"])
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 1350}
    assert_report_unchanged(page)


def test_reported_unknown_state_is_separate_from_missing_and_future(browser_page):
    report = {**REPORT, "segments": [*REPORT["segments"],
              {"start_minute": 180, "end_minute": 195, "state": "unknown", "native_code": "PRIVATE-unmapped"}]}
    page = mount_dial(browser_page, report)
    assert totals(page) == {"Running": 60, "Offline": 30, "Unknown": 15, "No data": 615, "Not yet": 720}
    expect(page.locator(".device-status-arc.unknown")).to_have_count(1)
    page.get_by_role("button", name="Unknown 03:00 – 03:15", exact=True).focus()
    expect(page.locator(".device-status-inspected")).to_contain_text("Reported")
    expect(page.locator(".device-status-inspected")).to_contain_text("0 h 15 m")
    assert_report_unchanged(page)


def test_current_table_contains_only_reported_rows_and_keeps_future_separate(browser_page):
    page = mount_dial(browser_page, table=True)
    expect(page.locator("tbody tr")).to_have_count(2)
    expect(page.locator("tbody")).not_to_contain_text("No data")
    expect(page.locator("tbody")).not_to_contain_text("Not yet")
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 630, "Not yet": 720}
    page.evaluate("window.drawStatus(false)")
    expect(page.locator(".device-status-inspected")).to_have_attribute("data-kind", "now")
    assert_report_unchanged(page)


def test_report_ending_at_now_is_not_extended_into_a_current_state(browser_page):
    report = {**REPORT, "segments": [
        {"start_minute": 0, "end_minute": 720, "state": "running", "native_code": "PRIVATE-boundary"},
    ]}
    page = mount_dial(browser_page, report)
    assert totals(page) == {"Running": 720, "Not yet": 720}
    expect(page.locator(".device-status-inspected strong")).to_have_text("No data")
    page.get_by_role("button", name="Running 00:00 – 12:00", exact=True).focus()
    expect(page.locator(".device-status-inspected")).to_contain_text("Reported")
    expect(page.locator(".device-status-inspected")).to_contain_text("12 h 0 m")
    page.clock.run_for(60000)
    assert totals(page) == {"Running": 720, "No data": 1, "Not yet": 719}
    expect(page.locator(".device-status-arc.running")).to_have_attribute("stroke-dasharray", "720 1440")
    assert_report_unchanged(page)


@pytest.mark.parametrize(
    "now,expected",
    [
        ("2026-10-12T17:00:00+00:00", {"Not yet": 1440}),
        (NOW, {"No data": 720, "Not yet": 720}),
        ("2026-10-13T17:00:00+00:00", {"No data": 1440}),
    ],
)
def test_empty_day_never_becomes_offline_or_zero_uptime(browser_page, now, expected):
    page = mount_dial(browser_page, {**REPORT, "segments": []}, now=now)
    assert totals(page) == expected
    expect(page.locator(".device-status-arc")).to_have_count(0)
    expect(page.locator(".device-status-inspected strong")).to_have_text("No data")
    page.evaluate("window.drawStatus(true)")
    expect(page.locator("tbody tr")).to_have_count(0)
    expect(page.locator("body")).to_contain_text("No status history for this day.")
    assert totals(page) == expected


@pytest.mark.parametrize(
    "zone,day,minute,label",
    [
        ("UTC-12:00", "2026-10-12", 795, "13:15"),
        ("UTC+14:00", "2026-10-13", 915, "15:15"),
        ("UTC+05:45", "2026-10-13", 420, "07:00"),
        ("Asia/Ho_Chi_Minh", "2026-10-13", 495, "08:15"),
        ("America/New_York", "2026-10-12", 1275, "21:15"),
        ("UTC", "2026-10-13", 75, "01:15"),
    ],
)
def test_clock_uses_report_timezone_and_local_calendar_day(browser_page, zone, day, minute, label):
    page = mount_dial(browser_page, {**REPORT, "day": day, "timezone": zone,
                      "segments": REPORT["segments"][:1]}, now="2026-10-13T01:15:00+00:00")
    assert totals(page) == {"Running": 60, "No data": minute - 60, "Not yet": 1440 - minute}
    expect(page.get_by_role("img", name="Now · " + label, exact=True)).to_be_visible()
    expect(page.locator(".device-status-inspected")).to_contain_text("Now · " + label)


@pytest.mark.parametrize(
    "patch",
    [
        {"day": "2026-02-30"}, {"day": "2026-10-13-extra"}, {"day": "0000-10-13"},
        {"day": "2026-2-13"}, {"day": None}, {"day": "2026-10-14"},
        {"timezone": None}, {"timezone": ""}, {"timezone": "invented"},
        {"timezone": "UTC+14:01"}, {"timezone": "UTC+07:60"}, {"timezone": "UTC+24:00"},
    ],
)
def test_invalid_calendar_zone_and_future_days_have_no_clock_or_duration_claim(browser_page, patch):
    page = mount_dial(browser_page, {**REPORT, **patch})
    expect(page.locator("body")).to_contain_text("Status clock unavailable.")
    expect(page.locator(".device-status-ring, .device-status-key, table")).to_have_count(0)


@pytest.mark.parametrize(
    "zone,day",
    [
        ("America/New_York", "2026-03-08"),
        ("America/New_York", "2025-11-02"),
        ("Australia/Lord_Howe", "2026-10-04"),
        ("Australia/Lord_Howe", "2026-04-05"),
        ("Pacific/Apia", "2011-12-30"),
    ],
)
def test_dst_and_skipped_days_do_not_render_a_fabricated_24_hour_clock(browser_page, zone, day):
    page = mount_dial(browser_page, {**REPORT, "day": day, "timezone": zone})
    expect(page.locator("body")).to_contain_text("Status clock unavailable.")
    expect(page.locator(".device-status-ring, .device-status-key")).to_have_count(0)
    page.evaluate("window.drawStatus(true)")
    expect(page.locator("table")).to_have_count(0)


@pytest.mark.parametrize("bad_clock", ["nan", "infinity", "overflow"])
def test_invalid_browser_clock_fails_safe(browser_page, bad_clock):
    page = mount_dial(browser_page, bad_clock=bad_clock)
    expect(page.locator("body")).to_contain_text("Status clock unavailable.")
    expect(page.locator(".device-status-ring, .device-status-key")).to_have_count(0)


@pytest.mark.parametrize("table", [False, True])
def test_reported_future_interval_is_rejected_without_clipping_or_reclassification(browser_page, table):
    page = mount_dial(browser_page, {**REPORT, "segments": [
        {"start_minute": 0, "end_minute": 721, "state": "running", "native_code": "PRIVATE-future"},
    ]}, table=table)
    expect(page.locator("body")).to_contain_text("Invalid status response.")
    expect(page.locator(".device-status-ring, .device-status-key, table")).to_have_count(0)
    assert_report_unchanged(page)


@pytest.mark.parametrize(
    "segments",
    [
        None,
        [None],
        [{"start_minute": -1, "end_minute": 60, "state": "running"}],
        [{"start_minute": 0, "end_minute": 1441, "state": "running"}],
        [{"start_minute": 0, "end_minute": 1.5, "state": "running"}],
        [{"start_minute": 60, "end_minute": 60, "state": "running"}],
        [{"start_minute": 0, "end_minute": 60, "state": "__proto__"}],
        [{"start_minute": 0, "end_minute": 60, "state": "constructor"}],
        [{"start_minute": 0, "end_minute": 60, "state": "running"},
         {"start_minute": 59, "end_minute": 120, "state": "offline"}],
    ],
)
def test_invalid_intervals_cannot_contribute_state_or_gap_totals(browser_page, segments):
    page = mount_dial(browser_page, {**REPORT, "segments": segments})
    expect(page.locator("body")).to_contain_text("Invalid status response.")
    expect(page.locator(".device-status-ring, .device-status-key")).to_have_count(0)


def test_minute_tick_only_moves_gap_boundary_preserves_inspection_and_stops_when_removed(browser_page):
    page = mount_dial(browser_page, now="2026-10-13T05:00:59+00:00")
    requests = []
    page.on("request", lambda request: requests.append(request.url))
    running = page.get_by_role("button", name="Running 00:00 – 01:00", exact=True)
    running.focus()
    assert totals(page)["No data"] == 630
    page.clock.run_for(1000)
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 631, "Not yet": 719}
    expect(running).to_be_focused()
    expect(running).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".device-status-inspected")).to_contain_text("Reported")
    expect(page.locator(".device-status-inspected")).to_contain_text("1 h 0 m")
    expect(page.get_by_role("img", name="Now · 12:01", exact=True)).to_be_visible()
    page.get_by_role("button", name="Now", exact=True).click()
    expect(page.locator(".device-status-inspected")).to_contain_text("Now · 12:01")
    expect(page.locator(".device-status-inspected strong")).to_have_text("No data")
    page.evaluate("window.statusRoot.remove();window.detachedStatusMarkup=window.statusRoot.innerHTML")
    page.clock.run_for(120000)
    assert page.evaluate("window.statusRoot.innerHTML===window.detachedStatusMarkup")
    page.evaluate("document.body.append(window.statusRoot)")
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 633, "Not yet": 717}
    expect(page.get_by_role("img", name="Now · 12:03", exact=True)).to_be_visible()
    assert requests == []
    assert_report_unchanged(page)


def test_midnight_reclassifies_only_unreported_minutes_and_keeps_a_keyboard_destination(browser_page):
    page = mount_dial(browser_page, now="2026-10-13T16:59:00+00:00")
    future = page.get_by_role("button", name="Not yet 23:59 – 24:00", exact=True)
    future.focus()
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 1349, "Not yet": 1}
    page.clock.run_for(60000)
    assert totals(page) == {"Running": 60, "Offline": 30, "No data": 1350}
    expect(page.locator(".device-status-now")).to_be_hidden()
    expect(page.get_by_role("button", name="Last reported", exact=True)).to_be_focused()
    expect(page.locator(".device-status-inspected")).to_contain_text("Reported")
    expect(page.locator(".device-status-inspected strong")).to_have_text("Offline")
    assert_report_unchanged(page)


@pytest.mark.parametrize("language", ["en", "vi"])
def test_dial_shared_theme_mobile_layout_and_native_codes_stay_private(browser_page, language):
    page = mount_dial(browser_page, language=language)
    running_label = "Running" if language == "en" else "Đang chạy"
    page.get_by_role("button", name=running_label + " 00:00 – 01:00", exact=True).focus()
    for theme in ("light", "dark"):
        page.evaluate("theme=>document.documentElement.dataset.theme=theme", theme)
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 950})
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1")
            assert page.locator(".device-status-history").evaluate("node=>node.scrollWidth<=node.clientWidth+1")
            assert page.locator(".device-status-inspected").evaluate(
                "node=>node.scrollWidth<=node.clientWidth+1&&node.scrollHeight<=node.clientHeight+1"
            )
    assert page.evaluate("[...document.querySelectorAll('style,[style]')].length===0")
    assert_report_unchanged(page)
