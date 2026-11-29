"""Calendar fixtures stay in the isolated browser server, never live customer data."""

from conftest import login
from playwright.sync_api import expect


def open_calendar(page, origin):
    def overview(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = {
            'vendor': 'SIMULATOR', 'source_clock': '2026-10-09T08:00:00',
            'received_at': '2026-10-09T02:00:00Z', 'power': {},
            'daily_energy': [
                {'start_date': '2026-10-01', 'end_date': '2026-10-01', 'generation_kwh': 0},
                {'start_date': '2026-10-07', 'end_date': '2026-10-07', 'generation_kwh': 123.4, 'import_kwh': 25},
                {'start_date': '2026-10-09', 'end_date': '2026-10-09', 'generation_kwh': 12.5},
            ],
        }
        route.fulfill(response=response, json=body)
    page.route('**/api/sites/*/overview-summary', overview)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    page.get_by_role('tab', name='Heatmap', exact=True).click()
    return page.locator('.energy-history-panel')


def test_calendar_arithmetic_does_not_shift_days_or_invent_values(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    model = page.evaluate('''async () => {
      const {calendarModel} = await import('/static/energy-calendar.js');
      const row = (day,value) => ({start_date:day,end_date:day,generation_kwh:value});
      const rows = [row('2024-02-29',0),row('2024-02-02',2),row('2024-02-02',3),
        row('2024-02-03',-1),row('2024-02-04',NaN),row('2024-02-30',4)];
      return {leap:calendarModel(rows,'2024-02','generation_kwh','2024-02-29'),
        invalid:calendarModel(rows,'2026-13','generation_kwh'),
        regular:calendarModel([],'2026-02','generation_kwh'),
        empty:calendarModel([],'2026-10','generation_kwh')};
    }''')
    assert model['invalid'] is None
    assert len(model['regular']['days']) == 28
    assert len(model['leap']['days']) == 29 and model['leap']['offset'] == 3
    assert model['leap']['days'][-1]['value'] == 0 and model['leap']['days'][-1]['partial']
    assert model['leap']['observed'] == 1
    assert model['leap']['days'][1]['conflict'] and model['leap']['days'][1]['value'] is None
    assert model['empty']['min'] is None and model['empty']['max'] is None


def test_heatmap_tooltip_keyboard_missing_zero_partial_and_month_selection(browser_page):
    page, origin = browser_page
    panel = open_calendar(page, origin)
    expect(panel.locator('.calendar-day')).to_have_count(31)
    expect(panel.locator('.calendar-blank')).to_have_count(3)
    zero = panel.locator('[data-day="2026-10-01"]')
    expect(zero).to_have_class('calendar-day zero')
    expect(panel.locator('[data-day="2026-10-02"]')).to_contain_text('—')
    zero.hover()
    expect(panel.get_by_role('tooltip')).to_contain_text('0 kWh')
    expect(panel.get_by_role('tooltip')).to_contain_text('—')
    zero.focus()
    zero.press('ArrowDown')
    expect(panel.locator('[data-day="2026-10-08"]')).to_be_focused()
    expect(panel.get_by_role('tooltip')).to_contain_text('Missing does not mean zero')
    page.keyboard.press('ArrowRight')
    expect(panel.get_by_role('tooltip')).to_contain_text('values may be partial')
    page.keyboard.press('Escape')
    expect(panel.get_by_role('tooltip')).not_to_be_visible()
    panel.locator('[data-day="2026-10-07"]').click()
    expect(panel.get_by_role('tooltip')).to_contain_text('25 kWh')
    panel.get_by_role('button', name='Close observations').click()
    expect(panel.get_by_role('tooltip')).not_to_be_visible()
    panel.get_by_label('Metric', exact=True).select_option('import_kwh')
    expect(panel.get_by_role('status')).to_contain_text('1/9 days observed')
    panel.get_by_label('Displayed month', exact=True).fill('2026-11')
    panel.get_by_label('Displayed month', exact=True).press('Tab')
    expect(panel.locator('.calendar-day')).to_have_count(30)
    expect(panel.get_by_role('status')).to_have_text('Period is after the report date')
    expect(panel.locator('.heat-1.calendar-day, .heat-5.calendar-day')).to_have_count(0)
    page.clock.install()
    page.clock.fast_forward(16000)
    expect(panel.get_by_label('Displayed month', exact=True)).to_have_value('2026-11')
    expect(page.get_by_role('tab', name='Heatmap', exact=True)).to_have_attribute('aria-selected', 'true')
    assert page.request.get(origin + '/api/commands').json() == []


def test_heatmap_fullscreen_fallback_and_narrow_layout(browser_page):
    page, origin = browser_page
    page.add_init_script("Element.prototype.requestFullscreen = async () => { throw new Error('fixture'); };")
    panel = open_calendar(page, origin)
    panel.get_by_role('button', name='Expand: Energy history', exact=True).click()
    expect(panel).to_have_attribute('aria-modal', 'true')
    for width in (1600, 1024, 430):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert panel.locator('.energy-calendar-grid').evaluate('el => el.scrollWidth <= el.clientWidth + 1')
        panel.locator('[data-day="2026-10-07"]').click()
        expect(panel.get_by_role('tooltip')).to_be_visible()
        panel.get_by_role('button', name='Close observations').click()
    page.keyboard.press('Escape')
    expect(panel).not_to_have_attribute('aria-modal', 'true')
    expect(page.locator('[inert]:not([hidden])')).to_have_count(0)
