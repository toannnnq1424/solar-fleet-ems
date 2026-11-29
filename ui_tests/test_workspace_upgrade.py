"""Isolated browser tests for new cross-workspace actions."""

import re
import zipfile
from datetime import date, timedelta
from xml.etree import ElementTree

import pytest
from conftest import login
from playwright.sync_api import expect


def test_login_identifies_existing_credentials_for_password_managers(browser_page):
    page, origin = browser_page
    page.goto(origin)
    form = page.locator("#solarone-login")
    expect(form).to_have_attribute("method", "post")
    username = form.locator("#solarone-login-username")
    secret = form.locator("#solarone-login-password")
    expect(username).to_have_attribute("name", "username")
    expect(username).to_have_attribute("autocomplete", "username")
    expect(secret).to_have_attribute("name", "password")
    expect(secret).to_have_attribute("autocomplete", "current-password")
    login(page, origin, "ui-admin")
    expect(form).to_have_count(0)


def test_keyboard_search_finds_routes_without_accents(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    page.keyboard.press("/")
    dialog = page.get_by_role("dialog")
    search = dialog.get_by_role("searchbox")
    expect(search).to_be_focused()
    search.fill("lich bao cao")
    search.press("ArrowDown")
    expect(dialog.get_by_role("button", name="Lịch báo cáo", exact=True)).to_be_focused()
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile("#reports/report-schedules$"))
    expect(page.get_by_role("heading", name="Lịch báo cáo nội bộ", exact=True)).to_be_visible()


def test_report_schedule_opens_exact_period_and_can_be_reviewed(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": 430, "height": 880})
    page.goto(origin + "/#reports/report-schedules")
    page.get_by_role("button", name="Create report schedule", exact=True).click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_label("Report schedule name").fill("Fixture weekly review")
    dialog.get_by_label("Timezone").fill("Asia/Ho_Chi_Minh")
    dialog.get_by_label("Summary column").select_option("average")
    boxes = dialog.get_by_role("checkbox")
    boxes.nth(0).check()
    boxes.nth(1).check()
    dialog.get_by_role("button", name="Save", exact=True).click()
    card = page.locator(".report-schedule-card").filter(has_text="Fixture weekly review")
    expect(card).to_contain_text("Ready to review")
    expect(card.get_by_role("listitem")).to_have_count(2)
    expect(card.get_by_role("button", name="Mark reviewed", exact=True)).to_have_count(0)
    card.get_by_text("Manage schedule", exact=True).click()
    card.get_by_role("button", name="Edit", exact=True).click()
    expect(dialog.get_by_label("Summary column")).to_have_value("average")
    dialog.get_by_label("Summary column").select_option("total")
    dialog.get_by_role("button", name="Save", exact=True).click()
    expect(dialog).to_be_hidden()
    page.goto(origin + "/#overview/inbox")
    scope = page.get_by_label("Plant scope", exact=True)
    scope.select_option("SIM-SITE-0")
    attention = page.locator(".attention-report-review").filter(has_text="Fixture weekly review")
    expect(attention).to_be_visible()
    expect(attention.get_by_role("listitem")).to_have_text(["SIMULATOR plant 1 · Deye", "SIMULATOR plant 2 · Solis"])
    attention.get_by_role("button", name="Open report period").click()
    expect(page.locator(".report-schedule-context")).to_contain_text("Fixture weekly review")
    expect(page.get_by_label("Comparison dates", exact=True)).to_have_count(0)
    days = page.locator(".report-schedule-context time")
    schedule = page.request.get(origin + "/api/reports/report-schedules").json()["schedules"][0]
    due = schedule["period"]
    period_url = origin + "/#reports/station-report/review-" + schedule["id"] + "-" + due["start"]
    assert page.url == period_url
    expect(days.nth(0)).to_have_attribute("datetime", due["start"])
    expect(days.nth(1)).to_have_attribute("datetime", due["end"])
    expect(page.locator(".topbar").get_by_text("Plants in schedule", exact=True)).to_have_count(1)
    expect(scope).to_have_count(0)
    expect(page.locator(".report-schedule-context").get_by_role("listitem")).to_have_count(2)
    page.reload()
    expect(days.nth(0)).to_have_attribute("datetime", due["start"])
    expect(days.nth(1)).to_have_attribute("datetime", due["end"])
    review = page.locator(".report-schedule-context").get_by_role("button", name="Mark reviewed", exact=True)
    expect(review).to_be_disabled()

    requested = []
    failed_once = set()
    reads_current_period = {schedule["site_ids"][0]}
    wrong_day = str(date.fromisoformat(due["start"]) - timedelta(days=1))

    def overview(route):
        site = route.request.url.split("/")[-2]
        requested.append(site)
        if site not in reads_current_period and site not in failed_once:
            failed_once.add(site)
            route.fulfill(status=503, json={"detail": "request_failed"})
            return
        route.fulfill(json={"vendor_report": {
            "calendar_day": due["end"],
            "daily_energy": [{"start_date": due["start"] if site in reads_current_period else wrong_day,
                              "end_date": due["start"] if site in reads_current_period else wrong_day,
                              "generation_kwh": 0 if site == schedule["site_ids"][0] else 5}],
        }})

    page.route("**/api/sites/*/station-energy-period", overview)
    page.get_by_role("button", name="Load report", exact=True).click()
    expect(review).to_be_disabled()
    retry = page.locator(f'[data-coverage-site="{schedule["site_ids"][1]}"]').get_by_role(
        "button", name=re.compile("^Retry report for "))
    retry.click()
    expect(page.locator(".report-schedule-context")).to_contain_text("Plants with no visible readings this period · 1")
    expect(page.get_by_role("button", name="Mark incomplete period reviewed", exact=True)).to_be_enabled()
    expect(page.locator(".multi-report-coverage")).to_contain_text("No generation figures this period")
    reads_current_period.add(schedule["site_ids"][1])
    retry.click()
    review = page.get_by_role("button", name="Mark incomplete period reviewed", exact=True)
    expect(review).to_be_enabled()
    expect(page.locator(".report-schedule-context")).to_contain_text("Plants with missing daily generation · 2")
    assert requested.count(schedule["site_ids"][0]) == 1
    assert requested.count(schedule["site_ids"][1]) == 3
    expect(page.locator(".multi-report-output")).to_contain_text("The last day may be incomplete.")
    with page.expect_download() as saved:
        page.get_by_role("button", name="Download Excel by plant", exact=True).click()
    assert saved.value.suggested_filename == "station-comparison-" + due["start"] + "_" + due["end"] + ".xlsx"
    ns = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(saved.value.path()) as workbook:
        meta = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
        assert [node.attrib["name"] for node in meta.findall(".//s:sheet", ns)] == ["Plant 1", "Plant 2"]
        contents = [ElementTree.fromstring(workbook.read(f"xl/worksheets/sheet{i}.xml")) for i in (1, 2)]
        assert {sheet.findtext(".//s:c[@r='A2']/s:is/s:t", namespaces=ns) for sheet in contents} == {due["start"]}
        assert {sheet.findtext(".//s:c[@r='B2']/s:is/s:t", namespaces=ns) for sheet in contents} == {due["end"]}
        assert {sheet.findtext(".//s:c[@r='E2']/s:is/s:t", namespaces=ns) for sheet in contents} == set(schedule["site_ids"])
        assert {sheet.findtext(".//s:c[@r='I2']/s:v", namespaces=ns) for sheet in contents} == {"0", "5"}
        assert all(sheet.find(".//s:c[@r='J2']", ns) is None for sheet in contents)
    review.click()
    expect(page.locator(".report-schedule-context")).to_contain_text("Reviewed at")
    expect(page.get_by_role("region", name="Station report comparison")).to_be_visible()
    page.get_by_role("button", name="Back to report schedules").click()
    expect(card).to_contain_text("Latest period reviewed")
    page.goto(origin + "/#overview/inbox")
    expect(page.get_by_role("heading", name="Operational notifications")).to_be_visible()
    expect(scope).to_have_value("SIM-SITE-0")
    expect(page.locator(".attention-report-review")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    page.set_viewport_size({"width": 390, "height": 880})
    page.goto(period_url)
    expect(page.locator(".report-schedule-context")).to_contain_text("Đã ghi nhận lúc")
    expect(page.locator(".topbar").get_by_text("Nhà máy trong lịch", exact=True)).to_have_count(1)
    expect(page.locator(".report-schedule-context").get_by_role("listitem")).to_have_count(2)
    page.get_by_role("button", name="Tải báo cáo", exact=True).click()
    expect(page.get_by_role("button", name="Tải Excel theo nhà máy", exact=True)).to_be_enabled()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    page.goto(period_url.removesuffix(due["start"]) + "2020-01-01")
    expect(page.get_by_text("Kỳ đã chọn không còn trong phạm vi hiện tại.", exact=False)).to_be_visible()
    expect(page.get_by_role("button", name="Tải báo cáo", exact=True)).to_have_count(0)
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize(("language", "width"), [("vi", 390), ("en", 1440)])
def test_closed_schedule_fetches_one_plant_and_rechecks_access_on_export(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 900})
    vi = language == "vi"
    schedule_id = "c" * 32
    start, end = "2026-10-26", "2026-11-01"
    changed = False
    calls = []

    page.route("**/api/reports/report-schedules/" + schedule_id, lambda route: route.fulfill(json={
        "id": schedule_id, "revision": "b" * 32, "name": "Configured weekly report",
        "site_ids": ["SIM-SITE-0", "SIM-SITE-1"], "interval": "week", "summary": "total",
        "timezone": "Asia/Ho_Chi_Minh", "enabled": True, "due": True,
        "period": {"start": start, "end": end},
    }))

    def readings(route):
        site = route.request.url.split("/")[-2]
        first = site == "SIM-SITE-0"
        if route.request.method == "POST":
            calls.append((site, route.request.post_data_json))
            route.fulfill(json={"context": "first-revision", "start_day": start, "end_day": end,
                "daily_energy": [{"start_date": start, "end_date": start, "generation_kwh": 0},
                                 {"start_date": end, "end_date": end, "generation_kwh": 6}]})
        elif first and changed:
            route.fulfill(status=403, json={"detail": "site_access_denied"})
        else:
            route.fulfill(json={"fetch_available": first, "context": "first-revision" if first else "second-revision",
                "vendor_report": {"calendar_day": "2026-11-28",
                    "daily_energy": [{"start_date": "2026-11-28" if first else end,
                                      "end_date": "2026-11-28" if first else end,
                                      "generation_kwh": 99 if first else 3}]}})

    page.route("**/api/sites/*/station-energy-period", readings)
    downloads = []
    page.on("download", lambda download: downloads.append(download.suggested_filename))
    page.goto(origin + "/#reports/station-report/review-" + schedule_id + "-" + start)
    page.get_by_role("button", name="Tải báo cáo" if vi else "Load report", exact=True).click()
    context = page.locator(".report-schedule-context")
    coverage = page.locator(".multi-report-coverage")
    expect(coverage).to_have_attribute("open", "")
    target = coverage.locator('[data-coverage-site="SIM-SITE-0"]')
    assert calls == []
    target.get_by_role("button", name=re.compile("^Đọc kỳ từ hãng cho " if vi else "^Read vendor period for ")).click()
    expect(target).to_contain_text("Đã đọc kỳ này từ hãng." if vi else "This period was read from the vendor.")
    assert calls == [("SIM-SITE-0", {"start_day": start, "end_day": end})]
    expect(context.locator("time").first).to_have_attribute("datetime", start)
    grid = page.locator(".multi-report-output .wide-table")
    expect(grid).to_be_visible()
    expect(grid).to_contain_text("0")
    changed = True
    page.get_by_role("button", name="Tải CSV" if vi else "Download CSV", exact=True).click()
    expect(page.locator(".multi-inverter-report")).to_contain_text(
        "Chưa xuất tệp." if vi else "File not exported.")
    expect(target).to_have_count(0)
    expect(grid).not_to_contain_text("SIMULATOR plant 1")
    assert not downloads
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")


def test_scheduled_period_retries_transient_schedule_read(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    requests = []
    schedule_id = "b" * 32
    selected_period = "2026-10-26"

    def report_schedule(route):
        requests.append(route.request.url)
        if len(requests) == 1:
            route.fulfill(status=503, json={"detail": "request_failed"})
            return
        route.fulfill(json={
            "id": schedule_id, "revision": "a" * 32, "name": "Weekly review",
            "site_ids": ["SIM-SITE-0", "SIM-SITE-1"], "interval": "week", "summary": "average",
            "timezone": "Asia/Ho_Chi_Minh", "enabled": True, "due": True,
            "period": {"start": selected_period, "end": "2026-11-01"},
        })

    page.route("**/api/reports/report-schedules/" + schedule_id, report_schedule)
    link = origin + "/#reports/station-report/review-" + schedule_id + "-" + selected_period
    page.goto(link)
    expect(page.get_by_role("heading", name="Selected report period")).to_be_visible()
    page.get_by_role("button", name="Retry", exact=True).click()
    expect(page.locator(".report-schedule-context")).to_contain_text("Weekly review")
    expect(page.locator(".topbar").get_by_text("Plants in schedule", exact=True)).to_be_visible()
    expect(page.get_by_label("Summary column")).to_have_value("average")
    assert page.url == link
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert requests == [origin + "/api/reports/report-schedules/" + schedule_id] * 2


def test_battery_review_shows_inverter_port_readings_when_available(browser_page):
    from datetime import datetime, timedelta, timezone
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    def fleet(route):
        response = route.fetch()
        body = response.json()
        inverter = body["devices"][0]
        inverter["vendor_report"] = {"received_ports": {"battery1_soc": 0, "battery1_charge_w": 215}}
        inverter["vendor_receipt"] = {"received_at": now.isoformat(),
                                     "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()}
        body["devices"] = [inverter]
        route.fulfill(response=response, json=body)
    page.route("**/api/fleet", fleet)
    login(page, origin, "ui-admin")
    page.goto(origin + "/#incidents/battery-review")
    review = page.locator(".review-detail")
    expect(review).to_contain_text("Battery 1 at the inverter port")
    expect(review).to_contain_text("0 %")
    expect(review).to_contain_text("215 W")
    bounds = page.locator(".review-layout").bounding_box()
    detail = review.bounding_box()
    assert abs(detail["x"] - bounds["x"]) < 1
    assert abs(detail["width"] - bounds["width"]) < 1


def test_battery_review_updates_scoped_receipt_without_replacing_chart(browser_page):
    from datetime import datetime, timedelta, timezone

    page, origin = browser_page
    port = {}
    calls = []
    denied = False
    now = datetime.now(timezone.utc)

    def devices(route):
        if denied:
            route.fulfill(status=403, json={"detail": "site_access_denied"})
            return
        response = route.fetch()
        snapshot = response.json()
        inverter = next(device for device in snapshot["devices"] if device["type"] == "INVERTER")
        inverter["vendor_report"] = {"received_ports": dict(port)}
        inverter["vendor_receipt"] = {"received_at": now.isoformat(),
                                      "receipt_valid_until": (now + timedelta(minutes=5)).isoformat()}
        snapshot["devices"] = [inverter]
        calls.append(route.request.url)
        route.fulfill(response=response, json=snapshot)

    page.route("**/api/fleet/devices-overview?*", devices)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#incidents/battery-review")
    root = page.locator(".equipment-review-center")
    search = root.get_by_label("Find equipment")
    search.fill("SIM-DEVICE-0")
    expect(root.locator(".review-battery-port")).to_have_count(0)

    def signal(site):
        page.evaluate("""site => document.dispatchEvent(new CustomEvent('solar-readings-ready', {
          detail:{type:'changes', changes:[{topic:'collection', site_id:site}]}
        }))""", site)

    port.update(battery1_soc=37, battery1_charge_w=0, battery1_discharge_w=245)
    signal("SIM-SITE-0")
    values = root.locator(".review-battery-port")
    expect(values).to_contain_text("37 %")
    expect(values).to_contain_text("0 W")
    expect(values).to_contain_text("245 W")
    expect(search).to_be_focused()
    expect(search).to_have_value("SIM-DEVICE-0")
    page.evaluate("window.batteryChart = document.querySelector('.review-detail input[type=date]')")
    assert page.evaluate("window.batteryChart !== null")
    port.update(battery1_soc=41, battery1_discharge_w=250)
    signal("SIM-SITE-1")
    expect(values).to_contain_text("37 %")
    signal("SIM-SITE-0")
    expect(values).to_contain_text("41 %")
    expect(values).to_contain_text("250 W")
    assert page.evaluate("window.batteryChart === document.querySelector('.review-detail input[type=date]')")
    assert all(url.endswith("site_id=SIM-SITE-0") for url in calls)
    denied = True
    signal("SIM-SITE-0")
    expect(root).to_be_hidden()
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize('location', ['center', 'device'])
def test_alarm_followup_requires_save_and_keeps_equipment_context(browser_page, location):
    from test_vendor_alarm_history import page_result

    page, origin = browser_page
    requests = []
    list_failed = False

    def alarms(route):
        target = route.request.url.split("/")[-2]
        data = page_result(device=target, total=1)
        data["query"] = route.request.post_data_json
        route.fulfill(json=data)

    def incidents(route):
        if route.request.method == "POST":
            requests.append(route.request.post_data_json)
        route.continue_()

    def incident_list(route):
        if list_failed:
            route.fulfill(status=502, json={'detail':'request_failed'})
        else:
            route.fulfill(json={'items':[], 'total':21})

    page.route("**/api/devices/*/vendor-alarm-history", alarms)
    page.route("**/api/records/incident", incidents)
    if location == 'device':
        page.add_init_script("localStorage.setItem('solarone-appearance', 'dark')")
    login(page, origin, "ui-admin")
    if location == 'center':
        page.goto(origin + "/#incidents/vendor-alarms")
        root = page.locator(".vendor-alarm-history")
        root.get_by_role("button", name="By equipment", exact=True).click()
        root.locator(".vendor-alarm-scope select").first.select_option("SIM-DEVICE-0")
    else:
        page.set_viewport_size({'width':390, 'height':900})
        expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
        page.route('**/api/incidents?*', incident_list)
        page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
        page.goto(origin + '/#overview/main/devices')
        page.get_by_role('button', name=re.compile('^Alarms for ')).first.click()
        expect(page.locator('.device-vendor-alarm-history select[aria-label="Equipment for vendor alarms"]')).to_have_count(0)
    root = page.locator(".vendor-alarm-history")
    root.get_by_text("Date options", exact=True).click()
    root.locator('input[type=date]').nth(0).fill("2026-10-01")
    root.locator('input[type=date]').nth(1).fill("2026-10-28")
    root.get_by_role("button",name="Read alarms",exact=True).click()
    root.get_by_role("button",name="Grid voltage alarm",exact=True).click()
    followup = root.get_by_role("button",name="Draft SolarOne follow-up",exact=True)
    followup.click()
    dialog = page.get_by_role("dialog", name="Record alert", exact=True)
    expect(dialog).to_contain_text("SIMULATOR plant 1 · Deye")
    expect(dialog.locator("textarea")).to_have_value(re.compile("Grid voltage alarm"))
    assert requests == []
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(followup).to_be_focused()
    assert requests == []
    followup.click()
    with page.expect_response(lambda response: response.url.endswith('/api/records/incident')
                              and response.request.method == 'POST') as saved:
        dialog.get_by_role("button",name="Save",exact=True).click()
    expect(dialog).to_be_hidden()
    reference = saved.value.json()["id"]
    expect(page).to_have_url(re.compile('/#incidents/main/' + reference + '$'))
    details = page.get_by_role("dialog", name="Grid voltage alarm", exact=True)
    expect(details).to_contain_text('SIMULATOR plant 1')
    expect(details.get_by_role('heading', name='Grid voltage alarm', exact=True)).to_have_count(1)
    description = details.locator('.incident-description-text')
    assert 'Vendor · Deye' in description.inner_text().splitlines()
    expect(description).to_have_css('white-space', 'pre-wrap')
    if location == 'device':
        expect(page.locator('.incident-directory .incident-open')).to_have_count(0)
        list_failed = True
        page.reload()
        expect(details).to_contain_text('SIMULATOR plant 1')
        details.get_by_role('button', name='Close information panel').click()
        expect(page.get_by_role('alert').filter(has_text='Could not load alerts')).to_be_visible()
    assert len(requests) == 1 and requests[0]["device_id"] == "SIM-DEVICE-0"
    assert requests[0]["site_id"] == "SIM-SITE-0"
    assert page.request.get(origin + "/api/commands").json() == []


@pytest.mark.parametrize('available_day', [True, False])
def test_open_alarm_day_report_uses_vendor_window_without_silent_fallback(browser_page, available_day):
    from test_vendor_alarm_history import page_result

    page, origin = browser_page
    query = []
    today = '2026-10-15' if available_day else '2026-11-20'

    def alarms(route):
        body = page_result(device='SIM-DEVICE-0', total=1)
        body['query'] = route.request.post_data_json
        route.fulfill(json=body)

    def charts(route):
        if route.request.method == 'GET':
            route.fulfill(json={'available': True, 'device_id':'SIM-DEVICE-0', 'today':today,
                'max_days':31, 'timezone':'UTC+07:00', 'groups':[{'id':'operation_area','kind':'operation'}]})
            return
        body = route.request.post_data_json
        query.append(body)
        selected = body['day']
        route.fulfill(json={'device_id':'SIM-DEVICE-0', 'group':body['group'], 'day':selected,
            'timezone':'UTC+07:00', 'quality':'VENDOR_REPORTED', 'control_eligible':False,
            'timestamps':[selected + 'T07:00:00+07:00'],
            'series':[{'id':'pAc','label':'Active power','unit':'kW','values':[0]}]})

    page.route('**/api/devices/SIM-DEVICE-0/vendor-alarm-history', alarms)
    page.route('**/api/devices/SIM-DEVICE-0/charts', charts)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/alarms')
    root = page.locator('.vendor-alarm-history')
    root.get_by_role('button', name='By equipment', exact=True).click()
    root.get_by_role('combobox', name='Equipment', exact=True).select_option('SIM-DEVICE-0')
    root.get_by_text('Date options', exact=True).click()
    root.locator('input[type=date]').nth(0).fill('2026-10-01')
    root.locator('input[type=date]').nth(1).fill('2026-10-08')
    root.get_by_role('button', name='Read alarms', exact=True).click()
    root.get_by_role('button', name='Grid voltage alarm', exact=True).click()
    root.get_by_role('button', name='Open alarm-day report', exact=True).click()
    expect(page).to_have_url(re.compile('/#reports/inverter-report$'))
    expect(page.get_by_label('Choose inverter', exact=True)).to_have_value('SIM-DEVICE-0')
    report = page.locator('.device-vendor-chart')
    report.get_by_role('button', name='Load report', exact=True).click()
    if not available_day:
        expect(report).to_contain_text('The alarm day is outside the vendor history window')
        assert query == []
        report.get_by_role('button', name='Load the shown day', exact=True).click()
    expect(report.locator('.power-chart-table')).to_contain_text('0')
    assert query == [{'group':'operation_area', 'day':'2026-10-02' if available_day else today}]
    assert page.request.get(origin + '/api/commands').json() == []
