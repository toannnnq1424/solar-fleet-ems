import csv

from conftest import login
from playwright.sync_api import expect
from test_energy_views_extended import open_views


def test_station_overview_expires_the_intraday_curve_at_vendor_midnight(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    result = page.evaluate("""async () => {
      const {stationOverviewPresentation} = await import('/static/vendor-live-panel.js');
      const day = {start_date:'2026-01-02', generation_kwh:42};
      const snapshot = {vendor_report:{
        calendar_day:'2026-01-02', source_timezone:'UTC+07:00', power_curve_status:'REPORTED',
        power_curve:[{timestamp:'2026-01-02T16:55:00Z', values:{pv_w:0}}],
        periods:{today:day, month:{generation_kwh:84}}, daily_energy:[day],
      }};
      const current = stationOverviewPresentation(snapshot, Date.parse('2026-01-02T16:59:59Z'));
      const expired = stationOverviewPresentation(snapshot, Date.parse('2026-01-02T17:00:00Z'));
      return {before:current.power_curve.length, after:expired.power_curve.length,
        hasToday:'today' in expired.periods, month:expired.periods.month.generation_kwh,
        daily:expired.daily_energy.length, status:expired.power_curve_status};
    }""")
    assert result == {"before": 1, "after": 0, "hasToday": False,
                      "month": 84, "daily": 1, "status": "UNAVAILABLE"}


def test_station_chart_and_export_use_vendor_calendar_day_before_utc_midnight(browser_page):
    page, _ = open_views(browser_page)
    page.evaluate("""async () => {
      const {powerPanels} = await import('/static/station-power-panels.js');
      const report = {calendar_day:'2026-01-02',source_clock:'2026-01-01T17:03:00Z',source_timezone:'UTC+07:00',
        power_curve:[
          {timestamp:'2026-01-01T17:00:00Z', values:{pv_w:0}},
          {timestamp:'2026-01-01T17:03:00Z', values:{pv_w:300}},
        ]};
      document.body.replaceChildren(powerPanels(window.energyUI, report));
    }""")
    expect(page.locator('.vendor-series-heading')).to_contain_text('2026-01-02')
    chart = page.locator('.vendor-power-chart')
    slider = chart.get_by_role('slider')
    slider.focus()
    slider.press('Home')
    expect(chart.get_by_role('tooltip')).to_contain_text('00:00')
    with page.expect_download() as download:
        chart.get_by_role('button', name='Download CSV', exact=True).click()
    assert download.value.suggested_filename == 'station-power-2026-01-02.csv'


def test_station_curve_interaction_and_table_do_not_issue_commands(browser_page):
    page, origin = browser_page

    def overview(route):
        response = route.fetch()
        body = response.json()
        body["vendor_report"] = {
            "station_address": "Synthetic cloud address",
            "source_clock": "2020-01-01T07:02:00",
            "source_timezone": "UTC+07:00",
            "power_curve": [
                {
                    "timestamp": "2020-01-01T00:00:00Z",
                    "values": {"pv_w": 0, "battery_w": -1200, "battery_soc": 41},
                },
                {
                    "timestamp": "2020-01-01T00:01:00Z",
                    "values": {"pv_w": None, "battery_w": None, "battery_soc": 42},
                },
                {
                    "timestamp": "2020-01-01T00:02:00Z",
                    "values": {"pv_w": 3000, "battery_w": 1000, "battery_soc": 43},
                },
            ],
        }
        route.fulfill(response=response, json=body)

    page.route("**/api/sites/*/overview-summary", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    panel = page.locator(".vendor-power-chart")
    expect(panel.locator(".power-chart-trace")).to_have_count(5)
    expect(panel.locator(".vendor-series-heading")).to_contain_text("Spaced 1 min")
    expect(panel.get_by_role("button", name="Phase breakdown", exact=True)).to_be_disabled()
    hit = panel.get_by_role("slider")
    hit.focus()
    hit.press("Home")
    expect(panel.get_by_role("tooltip")).to_contain_text("07:00")
    expect(panel.get_by_role("tooltip")).to_contain_text("-1.2 kW")
    expect(panel.locator('.power-inspection-markers circle')).to_have_count(3)
    # The shared theme must not paint a near-white grid or dark text on a dark tooltip.
    colors = panel.evaluate("""el=>({
      grid:getComputedStyle(el.querySelector('.chart-grid')).stroke,
      line:getComputedStyle(document.documentElement).getPropertyValue('--line').trim(),
      background:getComputedStyle(el.querySelector('.chart-inspector')).backgroundColor,
      surface:getComputedStyle(document.documentElement).getPropertyValue('--surface').trim()
    })""")
    assert colors['grid'] != 'rgba(255, 255, 255, 0.14)'
    assert colors['background'] != 'rgb(39, 44, 47)'
    hit.press("ArrowRight")
    expect(panel.get_by_role("tooltip")).to_contain_text("—")
    hit.press("Escape")
    expect(panel.get_by_role("tooltip")).not_to_be_visible()
    # Noon has no sample: do not snap to a reading many hours earlier.
    svg = panel.locator('.station-power-svg')
    point = svg.evaluate("""el=>{const p=el.createSVGPoint();p.x=450;p.y=160;
      const q=p.matrixTransform(el.getScreenCTM());return {x:q.x,y:q.y};}""")
    page.mouse.move(point['x'], point['y'])
    expect(panel.get_by_role('tooltip')).to_contain_text('No reading at this time.')
    expect(panel.locator('.power-inspection-markers circle')).to_have_count(0)
    panel.get_by_role("button", name="Solar PV", exact=True).click()
    expect(panel.locator('.power-chart-trace[data-metric="pv_w"]')).to_have_count(0)
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.locator(".power-chart-table")).to_contain_text("07:02")
    panel.get_by_role("button", name="Metric rows", exact=True).click()
    expect(panel.get_by_role("columnheader", name="07:01", exact=True)).to_be_visible()
    expect(panel.get_by_role("rowheader", name="SOC", exact=True)).to_be_visible()
    with page.expect_download() as download:
        panel.get_by_role("button", name="Download CSV", exact=True).click()
    with download.value.path().open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))
    assert rows[1:] == [
        ["2020-01-01T00:00:00Z", "UTC+07:00", "0", "-1200", "41"],
        ["2020-01-01T00:01:00Z", "UTC+07:00", "", "", "42"],
        ["2020-01-01T00:02:00Z", "UTC+07:00", "3000", "1000", "43"],
    ]
    expect(page.locator('.site-heading')).to_contain_text('Synthetic cloud address')
    page.get_by_role('tab', name='Data', exact=True).click()
    expect(page.locator('.vendor-power-chart')).to_be_visible()
    expect(page.get_by_role('heading', name='Power & SOC', exact=True)).to_be_visible()
    page.get_by_role('tablist', name='Operating history', exact=True).get_by_role(
        'tab', name='Energy', exact=True
    ).click()
    expect(page.locator('.energy-history-panel')).to_be_visible()
    expect(page.get_by_text('Verified device measurements', exact=True)).to_be_visible()
    assert page.request.get(origin + "/api/commands").json() == []


def test_phase_toggle_tooltip_table_and_narrow_layout(browser_page):
    page, origin = browser_page
    writes = []
    page.on("request", lambda req: writes.append(req.url) if req.method == "POST" and
            ("/commands" in req.url or "/preview" in req.url) else None)

    def overview(route):
        response = route.fetch()
        body = response.json()
        values = {"pv_w": 9000, "load_w": 4000, "battery_w": 3000, "grid_w": -2000, "battery_soc": 51,
                  "load_a_w": 0, "load_b_w": 1500, "load_c_w": 2500,
                  "grid_a_w": 500, "grid_b_w": -1500, "grid_c_w": -1000}
        body["vendor_report"] = {"source_clock": "2020-01-01T07:02:00", "source_timezone": "UTC+07:00",
            "phase_curve_status": "REPORTED", "power_curve": [
                {"timestamp": "2020-01-01T00:00:00Z", "values": values},
                {"timestamp": "2020-01-01T00:01:00Z", "values": {**values, "grid_b_w": None}},
                {"timestamp": "2020-01-01T00:02:00Z", "values": values}]}
        route.fulfill(response=response, json=body)

    page.route("**/api/sites/*/overview-summary", overview)
    login(page, origin, "ui-admin")
    page.get_by_label("Plant scope", exact=True).select_option("SIM-SITE-0")
    page.goto(origin + "/#overview/main/overview")
    panel = page.locator(".vendor-power-chart")
    toggle = panel.get_by_role("button", name="Phase breakdown", exact=True)
    expect(panel.locator(".power-chart-trace")).to_have_count(5)
    expect(panel.locator(".power-chart-peaks")).to_contain_text("Solar PV peak")
    toggle.click()
    expect(toggle).to_have_attribute("aria-pressed", "true")
    expect(panel.locator(".power-chart-trace")).to_have_count(11)
    hit = panel.get_by_role("slider")
    hit.focus()
    hit.press("Home")
    tip = panel.get_by_role("tooltip")
    expect(tip.locator("dt")).to_have_count(11)
    expect(tip).to_contain_text("Load phase A")
    expect(tip).to_contain_text("0 kW")
    expect(tip).to_contain_text("-1.5 kW")
    hit.press("ArrowRight")
    expect(tip).to_contain_text("—")
    hit.press("Escape")
    panel.get_by_role("button", name="Grid phase C", exact=True).click()
    expect(panel.locator(".power-chart-trace")).to_have_count(10)
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.get_by_role("columnheader", name="Load phase A", exact=True)).to_be_visible()
    expect(panel.get_by_role("columnheader", name="Grid phase C", exact=True)).to_have_count(0)
    toggle.click()
    expect(panel.get_by_role("columnheader", name="Load phase A", exact=True)).to_have_count(0)
    toggle.click()
    expect(panel.get_by_role("columnheader", name="Load phase A", exact=True)).to_be_visible()
    expect(panel.get_by_role("columnheader", name="Grid phase C", exact=True)).to_have_count(0)
    table = panel.get_by_role("region", name="Station power readings", exact=True)
    for width in (1600, 430):
        page.set_viewport_size({"width": width, "height": 900})
        assert table.evaluate("""viewport => {
          const card = viewport.closest('.dashboard-chart').getBoundingClientRect();
          const rect = viewport.getBoundingClientRect();
          const last = viewport.querySelector('thead th:last-child');
          viewport.scrollLeft = viewport.scrollWidth;
          return viewport.scrollWidth > viewport.clientWidth && viewport.scrollLeft > 0 &&
            rect.left >= card.left && rect.right <= card.right &&
            last.getBoundingClientRect().right <= rect.right + 1 &&
            getComputedStyle(viewport.querySelector('tbody td:nth-child(6)')).whiteSpace === 'nowrap';
        }"""), width
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
    panel.get_by_role("button", name="Chart", exact=True).click()
    expect(toggle).to_be_visible()
    assert not writes and page.request.get(origin + "/api/commands").json() == []


def test_wide_time_matrix_paging_keeps_each_source_column(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    page.set_viewport_size({"width": 390, "height": 850})
    page.evaluate("""async () => {
      const {timeMatrix} = await import('/static/wide-table.js');
      const e=(tag,text='',cls='')=>{const node=document.createElement(tag);node.textContent=text;node.className=cls;return node;};
      const div=(cls,...children)=>{const node=e('div','',cls);node.append(...children);return node;};
      const chart=timeMatrix({e,div}, {metric:'Metric',table:'History', previous:'Earlier readings',
        next:'Later readings', range:(first,last,total)=>first+'–'+last+' / '+total},
        Array.from({length:62},(_,i)=>'Reading '+i), [['PV',i=>String(i)]],
        index=>{window.timeWindow=index;});
      document.querySelector('#root').replaceChildren(chart);
    }""")
    matrix = page.get_by_role("region", name="History")
    expect(matrix.get_by_role("columnheader")).to_have_count(61)
    assert matrix.evaluate("node => node.scrollWidth > node.clientWidth")
    page.get_by_role("button", name="Later readings").click()
    expect(matrix.get_by_role("columnheader")).to_have_text(["Metric", "Reading 60", "Reading 61"])
    expect(matrix.get_by_role("cell")).to_have_text(["60", "61"])
    expect(page.get_by_role("button", name="Later readings")).to_be_disabled()
    expect(page.get_by_role("button", name="Earlier readings")).to_be_focused()
    assert page.evaluate("window.timeWindow") == 1
