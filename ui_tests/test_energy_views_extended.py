"""Focused energy contracts; isolated browser fixture only, no vendor calls.

Authored for the parent's consolidated UI run. The harness imports the actual
view modules and uses small DOM primitives without starting a controller or
relying on another agent's changing overview fixtures.
"""

from playwright.sync_api import expect


def energy_day(day, **values):
    return {"start_date": day, "end_date": day, **values}


def test_calendar_week_sums_only_unambiguous_received_days(browser_page):
    page, _ = open_views(browser_page)
    result = page.evaluate("""async () => {
      const {energyPeriodsWithWeek} = await import('/static/energy-summary.js');
      const d=(day,values)=>({start_date:day,end_date:day,...values});
      const report={source_clock:'2026-10-09T08:00:00',daily_energy:[
        d('2026-10-04',{generation_kwh:999}),
        d('2026-10-05',{generation_kwh:0,consumption_kwh:8,self_use_percent:80}),
        d('2026-10-06',{generation_kwh:10,consumption_kwh:null}),
        d('2026-10-06',{generation_kwh:20}),
        d('2026-10-07',{generation_kwh:7,import_kwh:0}),
        d('2026-10-08xxx',{generation_kwh:999}),
        d('2026-10-09',{generation_kwh:3,consumption_kwh:2}),
        d('2026-10-10',{generation_kwh:999})]};
      const result=energyPeriodsWithWeek(report);
      window.mountSummary({},result,{period:'week'});
      return {week:result.week,missing:energyPeriodsWithWeek({...report,source_clock:null}),
        invalid:energyPeriodsWithWeek({...report,source_clock:'2026-02-30'}),
        native:energyPeriodsWithWeek({...report,periods:{week:{generation_kwh:123}}}).week};
    }""")
    week = result['week']
    assert week['generation_kwh'] == 10 and week['consumption_kwh'] == 10
    assert week['import_kwh'] == 0 and week['charge_kwh'] is None
    assert week['observed_days']['generation_kwh'] == 3 and week['elapsed_days'] == 5
    assert week['start_date'] == '2026-10-05' and week['end_date'] == '2026-10-11'
    assert 'self_use_percent' not in week and result['native'] == {'generation_kwh':123}
    assert result['missing'] == {} and result['invalid'] == {}
    expect(page.get_by_role('button',name='Week',exact=True)).to_be_enabled()
    expect(page.locator('.energy-total.generation')).to_contain_text('3/5 days to date')
    expect(page.locator('.energy-summary-ratios')).to_be_hidden()


def test_daily_plant_omission_is_distinct_from_a_reported_zero(browser_page):
    page, _ = open_views(browser_page)
    page.evaluate("""async () => {
      const {energyPeriodsWithWeek} = await import('/static/energy-summary.js');
      window.mountSummary({}, energyPeriodsWithWeek({
        calendar_day:'2026-10-09', daily_energy_status:'REPORTED',
        periods:{today:{start_date:'2026-10-09',end_date:'2026-10-09',charge_kwh:0}}
      }), {period:'today'});
    }""")
    charge = page.locator('.energy-summary .energy-total[data-metric="charge_kwh"]')
    discharge = page.locator('.energy-summary .energy-total[data-metric="discharge_kwh"]')
    expect(charge.locator('strong')).to_have_text('0')
    expect(discharge.locator('strong')).to_have_text('—')
    discharge.focus()
    expect(discharge.get_by_role('tooltip')).to_have_text('The plant’s daily report omits this metric.')


def test_energy_legend_filters_bars_and_tooltip_not_totals_or_table(browser_page):
    page, panel = open_views(browser_page)
    legend = panel.get_by_role('group',name='Visible energy series')
    before = panel.locator('.energy-total.generation strong').inner_text()
    legend.get_by_role('button',name='Generation',exact=True).click()
    expect(panel.locator('.energy-bar.generation')).to_have_count(0)
    expect(panel.locator('.energy-total.generation strong')).to_have_text(before)
    target = panel.locator('.chart-hit-target').first
    target.focus()
    expect(panel.get_by_role('tooltip').locator('dt')).not_to_contain_text(['Generation'])
    panel.get_by_role('button',name='Data table',exact=True).click()
    expect(panel.get_by_role('columnheader',name='Generation (kWh)',exact=True)).to_be_visible()
    panel.get_by_role('button',name='Bar chart',exact=True).click()
    expect(legend.get_by_role('button',name='Generation',exact=True)).to_have_attribute('aria-pressed','false')
    page.evaluate('report=>window.mountHistory(report)', REPORT)
    expect(panel.get_by_role('group',name='Visible energy series').get_by_role('button',name='Generation',exact=True)).to_have_attribute('aria-pressed','false')
    selected = panel.get_by_role('group',name='Visible energy series').locator('button[aria-pressed="true"]')
    while selected.count():
        selected.first.click()
    expect(panel.locator('.energy-series-chart')).to_have_text('Select a series below to view the chart.')
    panel.get_by_role('group',name='Visible energy series').get_by_role('button',name='Generation',exact=True).press('Enter')
    expect(panel.locator('.energy-bar.generation')).not_to_have_count(0)


REPORT = {
    "source_clock": "2026-10-09T08:00:00",
    "received_at": "2026-10-09T02:00:00Z",
    "daily_energy": [
        energy_day("2026-09-30", generation_kwh=8, self_use_kwh=5),
        energy_day(
            "2026-10-01", generation_kwh=0, consumption_kwh=4,
            charge_kwh=0, discharge_kwh=2, import_kwh=7, export_kwh=0,
            self_use_kwh=0,
        ),
        energy_day(
            "2026-10-07", generation_kwh=12, charge_kwh=2,
            discharge_kwh=1, import_kwh=3, export_kwh=4,
        ),
        energy_day("2026-10-08", generation_kwh=20),
        energy_day("2026-10-08", generation_kwh=30),
        energy_day("2026-10-09", generation_kwh=3),
        energy_day("2026-11-01", generation_kwh=None),
    ],
}


def open_views(browser_page, report=REPORT):
    page, origin = browser_page
    page.route("**/energy-views-fixture", lambda route: route.fulfill(
        content_type="text/html",
        body='<!doctype html><html lang="en"><head><meta name="viewport" '
        'content="width=device-width, initial-scale=1">'
        '<link rel="stylesheet" href="/static/app.css"></head><body></body></html>',
    ))
    page.goto(origin + "/energy-views-fixture")
    page.evaluate("""async () => {
      const {energyHistoryPanel} = await import('/static/energy-calendar.js');
      const {energySummary} = await import('/static/energy-summary.js');
      const e = (tag, text = '', cls = '') => {
        const el = document.createElement(tag); el.textContent = text;
        el.className = cls; return el;
      };
      const div = (cls, ...children) => {
        const el = e('div', '', cls); el.append(...children.filter(x => x != null)); return el;
      };
      const btn = (text, click, cls = '') => {
        const el = e('button', text, cls); el.type = 'button'; el.onclick = click; return el;
      };
      const ui = {e, div, btn, card:(title, ...children) => div('card', e('h2', title), ...children),
        input:(type, value) => {const el = e('input'); el.type = type; el.value = value; return el;},
        select:(options, value) => {
          const el = e('select'); options.forEach(([id, text]) => {
            const option = e('option', text); option.value = id; el.append(option);
          }); el.value = value ?? ''; return el;
        },
        field:(label, control) => {
          control.setAttribute('aria-label', label);
          const el = e('label', '', 'field'); el.append(e('span', label), control); return el;
        },
        table:(headers, rows) => {
          const table = e('table'), head = e('thead'), body = e('tbody'), row = e('tr');
          row.append(...headers.map(text => e('th', text))); head.append(row);
          rows.forEach(values => {const tr = e('tr'); tr.append(...values.map(value => e('td', value))); body.append(tr);});
          table.append(head, body); return div('table-scroll', table);
        }};
      window.energyUI = ui;
      window.mountHistory = (report, scope = 'fixture', append = false) => {
        const panel = energyHistoryPanel(ui, report, scope);
        if (append) document.body.append(panel); else document.body.replaceChildren(panel);
      };
      window.mountSummary = (periods, native, prefs = {}) => {
        document.body.replaceChildren(energySummary(ui, periods, native, prefs));
      };
    }""")
    page.evaluate("report => window.mountHistory(report)", report)
    return page, page.locator(".energy-history-panel")


def test_standalone_vendor_rates_are_not_used_as_energy_distribution(browser_page):
    page, _ = open_views(browser_page)
    page.evaluate("""() => window.mountSummary({}, {
      today:{start_date:'2020-01-01',end_date:'2020-01-01',generation_kwh:10,
        self_use_kwh:4,self_use_percent:37,contribution_percent:51},
      month:{start_date:'2020-01-01',end_date:'2020-01-31',generation_kwh:20,
        self_use_percent:0,contribution_percent:100},
      year:{generation_kwh:500,self_use_percent:null,contribution_percent:101}
    })""")
    ratios = page.locator('.energy-summary-ratios')
    expect(ratios).not_to_be_visible()
    page.get_by_role('button', name='Month', exact=True).click()
    expect(ratios).not_to_be_visible()
    page.get_by_role('button', name='Year', exact=True).click()
    expect(ratios).not_to_be_visible()


def test_received_periods_reject_invalid_empty_and_multiday_records(browser_page):
    page, _ = open_views(browser_page)
    result = page.evaluate("""async () => {
      const {historyPeriods, calendarModel} = await import('/static/energy-calendar.js');
      const row = (date, value) => ({start_date:date, end_date:date, generation_kwh:value});
      const rows = [null, row('2024-02-29', 0), row('2024-02-30', 8),
        row('2024-03-03', 2), row('2024-04-01', null), row('2024-05-01', '3'),
        row('2024-06-01', -1), row('2024-07-01', Infinity), row('2024-08-01', NaN),
        row('2024-09-01', false), {start_date:'2024-10-01',end_date:'2024-10-31',generation_kwh:8},
        row('2024-12-31', 1), row('2025-01-01', 2)];
      return {months:historyPeriods(rows), weeks:historyPeriods(rows, 'week'),
        empty:historyPeriods(null), leap:calendarModel(rows,'2024-02','generation_kwh')};
    }""")
    assert [item["key"] for item in result["months"]] == [
        "2024-02", "2024-03", "2024-12", "2025-01",
    ]
    assert result["weeks"] == [
        {"key": "2024-02-26", "start": "2024-02-26", "end": "2024-03-03"},
        {"key": "2024-12-30", "start": "2024-12-30", "end": "2025-01-05"},
    ]
    assert result["empty"] == []
    assert len(result["leap"]["days"]) == 29
    assert result["leap"]["observed"] == 1
    assert result["leap"]["days"][-1]["value"] == 0


def test_bars_and_tiles_preserve_seven_actual_series_zero_missing_and_conflicts(browser_page):
    _, panel = open_views(browser_page)
    expect(panel.get_by_label("Available period", exact=True)).to_have_value("2026-10")
    expect(panel.get_by_label("Available period", exact=True).locator("option")).to_have_count(2)
    expect(panel.locator(".calendar-chart-legend .inspector-series")).to_have_count(7)
    expect(panel.get_by_role("status")).to_contain_text("3/9 days observed")
    expect(panel.locator('.chart-hit-target[data-day="2026-10-02"]')).to_have_count(0)
    expect(panel.locator('.energy-bar[data-day="2026-10-08"]')).to_have_count(0)
    expect(panel.locator('.energy-zero[data-day="2026-10-01"]')).to_have_count(4)
    expect(panel.locator('.energy-bar[data-day="2026-10-07"][data-metric="consumption_kwh"]')).to_have_count(0)
    generation = panel.locator('.energy-total[data-metric="generation_kwh"]')
    expect(generation.locator("strong")).to_have_text("15")
    expect(generation).to_contain_text("3/9 days observed")
    expect(panel.locator('.energy-total[data-metric="import_kwh"] strong')).to_have_text("10")
    expect(panel.locator('.energy-total[data-metric="self_use_kwh"] strong')).to_have_text("0")
    expect(panel).to_contain_text("not a complete period total")
    panel.get_by_role("button", name="Data table", exact=True).click()
    expect(panel.locator("tbody tr")).to_have_count(4)
    expect(panel.locator("tbody tr").filter(has_text="2026-10-08")).to_contain_text("Duplicate day records")
    expect(panel.locator("tbody tr").filter(has_text="2026-10-09")).to_contain_text("values may be partial")


def test_week_picker_crosses_month_and_never_requests_absent_period(browser_page):
    page, panel = open_views(browser_page)
    requests = []
    # Calendar navigation is local; loading a late font is not a data request.
    page.on("request", lambda request: requests.append(request.url) if "/api/" in request.url else None)
    panel.get_by_label("Chart interval").select_option("week")
    panel.get_by_label("Available period", exact=True).select_option("2026-09-28")
    expect(panel.get_by_label("Available period", exact=True).locator("option")).to_have_count(2)
    expect(panel.get_by_role("status")).to_contain_text("2/7 days observed")
    expect(panel.locator(".chart-hit-target")).to_have_count(2)
    expect(panel.locator('.energy-total[data-metric="generation_kwh"] strong')).to_have_text("8")
    expect(panel.get_by_role("button", name="Previous available period")).to_be_disabled()
    panel.get_by_role("button", name="Next available period").click()
    expect(panel.get_by_label("Available period", exact=True)).to_have_value("2026-10-05")
    expect(panel.get_by_role("button", name="Next available period")).to_be_disabled()
    expect(panel.locator('.energy-total[data-metric="generation_kwh"]')).to_contain_text("2/5 days observed")
    expect(panel.locator('.energy-total[data-metric="self_use_kwh"] strong')).to_have_text("—")
    assert not requests


def test_bar_inspector_keyboard_pin_close_escape_and_description(browser_page):
    page, panel = open_views(browser_page)
    first = panel.locator('.chart-hit-target[data-day="2026-10-01"]')
    first.focus()
    tooltip = panel.get_by_role("tooltip")
    expect(tooltip).to_contain_text("0 kWh")
    assert first.get_attribute("aria-describedby") == tooltip.get_attribute("id")
    first.press("ArrowRight")
    expect(panel.locator('.chart-hit-target[data-day="2026-10-07"]')).to_be_focused()
    expect(tooltip).to_contain_text("—")
    page.keyboard.press("Enter")
    first.hover()
    expect(tooltip.locator("strong")).to_have_text("2026-10-07")
    page.keyboard.press("ArrowRight")
    expect(tooltip).to_contain_text("Duplicate day records")
    page.keyboard.press("End")
    expect(tooltip).to_contain_text("values may be partial")
    last = panel.locator('.chart-hit-target[data-day="2026-10-09"]')
    page.keyboard.press("Escape")
    expect(tooltip).not_to_be_visible()
    expect(last).to_have_attribute("aria-expanded", "false")
    page.keyboard.press("Space")
    expect(tooltip).to_be_visible()
    panel.get_by_role("button", name="Close observations").click()
    expect(last).to_be_focused()
    expect(tooltip).not_to_be_visible()
    last.press("Home")
    expect(first).to_be_focused()
    panel.get_by_label("Chart interval").focus()
    expect(tooltip).not_to_be_visible()


def test_heatmap_focus_description_missing_zero_and_scope_preferences(browser_page):
    page, panel = open_views(browser_page)
    panel.get_by_role("button", name="Heatmap", exact=True).click()
    panel.get_by_label("Metric", exact=True).select_option("self_use_kwh")
    zero = panel.locator('.calendar-day[data-day="2026-10-01"]')
    zero.focus()
    expect(zero).to_have_class("calendar-day zero")
    tooltip = panel.get_by_role("tooltip")
    assert zero.get_attribute("aria-describedby") == tooltip.get_attribute("id")
    zero.press("ArrowRight")
    expect(tooltip).to_contain_text("Missing does not mean zero")
    page.keyboard.press("End")
    expect(panel.locator('.calendar-day[data-day="2026-10-31"]')).to_be_focused()
    page.keyboard.press("Escape")
    expect(tooltip).not_to_be_visible()
    panel.get_by_label("Displayed month").fill("2026-11")
    panel.get_by_label("Displayed month").press("Tab")
    expect(panel.get_by_role("status")).to_have_text("Period is after the report date")
    page.evaluate("report => window.mountHistory(report, 'second', true)", REPORT)
    expect(page.locator(".energy-history-panel").nth(1).get_by_label("Available period", exact=True)).to_have_value("2026-10")
    page.evaluate("report => window.mountHistory(report)", REPORT)
    expect(panel.get_by_label("Displayed month")).to_have_value("2026-11")
    expect(panel.get_by_label("Metric", exact=True)).to_have_value("self_use_kwh")


def test_six_series_without_reported_self_use_and_empty_state(browser_page):
    page, panel = open_views(browser_page, {
        "daily_energy": [energy_day("2026-10-01", generation_kwh=0, export_kwh=0)],
    })
    expect(panel.locator(".calendar-chart-legend .inspector-series")).to_have_count(6)
    expect(panel.locator('.energy-total[data-metric="self_use_kwh"]')).to_have_count(0)
    expect(panel.locator(".energy-zero")).to_have_count(2)
    expect(panel.locator('.energy-total[data-metric="consumption_kwh"] strong')).to_have_text("—")
    page.evaluate("() => window.mountHistory({daily_energy: []})")
    expect(panel.get_by_label("Available period", exact=True)).to_be_disabled()
    expect(panel.get_by_role("status")).to_contain_text("No daily energy observations")
    expect(panel.locator(".energy-bar, .chart-hit-target, .energy-total")).to_have_count(0)


def test_summary_uses_actual_periods_source_precedence_and_zero_without_allocation(browser_page):
    page, _ = open_views(browser_page)
    page.evaluate("""() => window.mountSummary(
      {month:{yield_kwh:0,consumption_kwh:null}},
      {month:{start_date:'2026-10-01',end_date:'2026-10-09',generation_kwh:50,
        consumption_kwh:30,charge_kwh:0,self_use_kwh:0},
       week:{start_date:'2026-10-05',end_date:'2026-10-09',import_kwh:2}},
      {period:'year'})""")
    summary = page.locator(".energy-summary")
    expect(summary.get_by_role("button", name="Today", exact=True)).to_be_disabled()
    expect(summary.get_by_role("button", name="Year", exact=True)).to_be_disabled()
    summary.get_by_role("button", name="Month", exact=True).click()
    expect(summary.locator(".energy-total")).to_have_count(7)
    generation = summary.locator('.energy-total[data-metric="generation_kwh"]')
    expect(generation.locator("strong")).to_have_text("0")
    generation.focus()
    expect(generation.locator(".energy-total-hint")).to_be_visible()
    expect(generation.locator(".energy-total-hint")).to_contain_text("SolarOne measurements")
    generation.press("Escape")
    expect(generation.locator(".energy-total-hint")).not_to_be_visible()
    expect(summary.locator('.energy-total[data-metric="consumption_kwh"] strong')).to_have_text("30")
    expect(summary.locator('.energy-total[data-metric="import_kwh"] strong')).to_have_text("—")
    expect(summary).to_contain_text("full coverage is unverified")
    expect(summary.locator(".energy-summary-range")).to_contain_text("Month · 2026-10-01 – 2026-10-09")
    expect(summary.locator('.energy-source-grid')).to_contain_text('Vendor report')
    summary.get_by_role("button", name="Week", exact=True).click()
    expect(summary.locator('.energy-total[data-metric="import_kwh"] strong')).to_have_text("2")
    expect(summary.locator(".energy-total")).to_have_count(6)
    expect(summary.locator(".percentage-gauge, .overview-donut, style, [style]")).to_have_count(0)
    page.evaluate("() => window.mountSummary({}, {}, {period:'year'})")
    expect(summary.locator(".energy-total-value strong")).to_have_text(["—"] * 6)
    expect(summary.locator("button:enabled")).to_have_count(0)


def test_energy_views_narrow_layout_localization_and_no_inline_styles(browser_page):
    page, panel = open_views(browser_page)
    for width in (1024, 430):
        page.set_viewport_size({"width": width, "height": 1000})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
        panel.locator(".chart-hit-target").first.focus()
        expect(panel.get_by_role("tooltip")).to_be_visible()
        page.keyboard.press("Escape")
        panel.get_by_role("button", name="Heatmap", exact=True).click()
        assert panel.locator(".energy-calendar-grid").evaluate(
            "el => el.scrollWidth <= el.clientWidth + 1"
        )
        panel.get_by_role("button", name="Bar chart", exact=True).click()
    page.evaluate("""async report => {
      const {setLanguage} = await import('/static/i18n.js');
      setLanguage('vi'); window.mountHistory(report);
    }""", REPORT)
    expect(panel.get_by_label("Kỳ có dữ liệu", exact=True)).to_have_value("2026-10")
    expect(panel.locator(".calendar-chart-legend")).to_contain_text("Tự dùng")
    expect(panel.locator("style, [style], link[rel=stylesheet]")).to_have_count(0)
