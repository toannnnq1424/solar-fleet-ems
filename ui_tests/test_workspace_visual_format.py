"""Shared page/disclosure hierarchy across all sidebar owners; isolated fixtures."""

import pytest
from conftest import login
from playwright.sync_api import expect

ROUTES = ['overview/main', 'plants/main', 'topology/main', 'plants/map', 'devices/main',
          'operations/main/control', 'operations/main/schedules', 'operations/main/rules',
          'reports/main', 'incidents/main', 'reports/analytics', 'incidents/health',
          'operations/main/journal', 'settings/main/users', 'settings/main/connections']


def test_dark_appearance_preserves_mounted_filters_and_persists(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#incidents/main')
    search = page.locator('.incident-filters input[type=search]')
    search.fill('Current filter draft')
    page.get_by_role('button', name='Account menu').click()
    dialog = page.get_by_role('dialog')
    dialog.get_by_label('Appearance', exact=True).select_option('dark')
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
    page.keyboard.press('Escape')
    expect(search).to_have_value('Current filter draft')
    page.reload()
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
    page.get_by_role('button', name='Account menu').click()
    dialog.get_by_label('Appearance', exact=True).select_option('light')
    expect(page.locator('html')).to_have_attribute('data-theme', 'light')


@pytest.mark.parametrize('theme,chrome,rail,surface,monitor,raised,accent,action', [
    ('dark', 'rgb(16, 17, 19)', 'rgb(32, 34, 38)', 'rgb(32, 34, 37)', 'rgb(43, 44, 46)',
     'rgb(41, 43, 47)', 'rgb(255, 102, 100)', 'rgb(204, 48, 52)'),
    ('light', 'rgb(255, 255, 255)', 'rgb(255, 255, 255)', 'rgb(255, 255, 255)', 'rgb(248, 248, 249)',
     'rgb(255, 255, 255)', 'rgb(39, 39, 39)', 'rgb(39, 39, 39)'),
])
def test_shell_plant_surfaces_and_red_action_follow_theme(
    browser_page, theme, chrome, rail, surface, monitor, raised, accent, action,
):
    page, origin = browser_page
    page.set_viewport_size({'width': 1440, 'height': 940})
    login(page, origin, 'ui-admin')
    page.evaluate('theme => { document.documentElement.dataset.theme = theme; }', theme)
    page.locator('.fleet-plant-open').first.click()
    expect(page.locator('.dashboard-flow')).to_be_visible()

    def color(locator, prop='backgroundColor'):
        return locator.evaluate('(el, key) => getComputedStyle(el)[key]', prop)

    for selector, expected in [
        ('.topbar', chrome), ('.sidebar', rail), ('.site-masthead', chrome),
        ('.dashboard-flow', monitor), ('.dashboard-flow .power-flow-stage', monitor),
        ('.dashboard-summary-stack .site-metrics', surface),
    ]:
        assert color(page.locator(selector).first) == expected, selector
    assert color(page.locator('.dashboard-flow'), 'backgroundImage') == 'none'
    assert 'inset' in color(page.locator('.dashboard-summary-stack .site-metrics').first, 'boxShadow')
    assert color(page.locator('.topbar'), 'boxShadow') == 'none'

    tabs = page.get_by_role('tablist', name='Plant pages')
    selected = tabs.get_by_role('tab', selected=True)
    assert color(selected) == 'rgba(0, 0, 0, 0)'
    assert color(selected, 'borderBottomColor') == accent
    flow_view = page.locator('.flow-view-picker button[aria-pressed=true]')
    assert color(flow_view, 'borderBottomColor') == accent
    glyph = flow_view.locator('svg')
    assert color(glyph) == ('rgb(249, 77, 74)' if theme == 'dark' else 'rgb(39, 39, 39)')
    period = page.locator('.energy-period-tabs button[aria-pressed=true]')
    if period.is_enabled():
        assert color(period, 'borderBottomColor') == accent
    else:
        assert color(period, 'opacity') == '1'
        assert color(period, 'borderBottomColor') != accent
        assert color(period, 'color') != color(flow_view, 'color')
    refresh = page.locator('.site-masthead').get_by_role('button', name='Fetch latest readings', exact=True)
    assert color(refresh) != action

    page.locator('.plant-tools summary').click()
    menu = page.locator('.plant-tool-options')
    expect(menu).to_be_visible()
    assert color(menu) == raised
    assert 'inset' in color(menu, 'boxShadow')
    page.keyboard.press('Escape')
    expect(menu).to_be_hidden()

    tabs.get_by_role('tab', name='Alarms', exact=True).click()
    read = page.get_by_role('button', name='Read plant alarms', exact=True)
    expect(read).to_be_enabled()
    assert color(read) == action
    read.hover()
    assert color(read) != action
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


@pytest.mark.parametrize('theme', ['light', 'dark'])
def test_map_equipment_and_account_actions_use_theme_colors(browser_page, theme):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.evaluate('theme => { document.documentElement.dataset.theme = theme; }', theme)

    def expect_colors(locator, foreground, background):
        expect(locator).to_be_visible()
        assert locator.evaluate("""button => {
            const style = getComputedStyle(button);
            return [style.color, style.backgroundColor];
        }""") == [foreground, background]

    dark = theme == 'dark'
    ink = 'rgb(245, 246, 248)' if dark else 'rgb(32, 32, 32)'
    page.goto(origin + '/#plants/map')
    map_tools = page.get_by_role('group', name='Map controls')
    expect_colors(map_tools.get_by_role('button', name='Fit plants', exact=True), ink,
                  'rgb(41, 43, 47)' if dark else 'rgb(255, 255, 255)')

    page.goto(origin + '/#topology/main')
    equipment = page.locator('.system-equipment-card[aria-pressed=true]').first
    expect_colors(equipment, ink, 'rgb(37, 39, 42)' if dark else 'rgb(247, 247, 248)')

    page.goto(origin + '/#settings/main/users')
    disable = page.get_by_role('button', name='Disable', exact=True).first
    expect_colors(disable, 'rgb(255, 133, 135)' if dark else 'rgb(190, 53, 73)',
                  'rgb(32, 34, 37)' if dark else 'rgb(255, 255, 255)')


@pytest.mark.parametrize('theme,width', [('light', 1440), ('dark', 390)])
def test_flat_fields_and_selected_filters_have_readable_boundaries(browser_page, theme, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 900})
    login(page, origin, 'ui-admin')
    page.evaluate('theme => { document.documentElement.dataset.theme = theme; }', theme)
    search = page.get_by_role('searchbox', name='Find a plant', exact=True)
    fields = [
        search,
        page.get_by_label('View', exact=True),
        page.get_by_label('Plant scope', exact=True),
    ]
    inspect = r"""(node, focused) => {
      const style = getComputedStyle(node);
      const luminance = color => color.match(/[\d.]+/g).slice(0,3)
        .map(value => Number(value) / 255)
        .map(value => value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
        .reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
      const contrast = (foreground, background) => {
        const a = luminance(foreground), b = luminance(background);
        return (Math.max(a,b) + 0.05) / (Math.min(a,b) + 0.05);
      };
      return {
        text: contrast(style.color, style.backgroundColor),
        edge: contrast(style.borderBottomColor, style.backgroundColor),
        flat: style.boxShadow === 'none' && style.backgroundImage === 'none',
        visibleFocus: !focused || (style.outlineStyle === 'solid' && parseFloat(style.outlineWidth) >= 2),
      };
    }"""

    def verify(field, focused=False):
        levels = field.evaluate(inspect, focused)
        assert levels['flat'] and levels['visibleFocus'], levels
        assert levels['text'] >= 4.5 and levels['edge'] >= 3, levels

    for field in fields:
        verify(field)
    search.focus()
    expect(search).to_be_focused()
    verify(search, focused=True)

    plant = page.locator('[data-fleet-plant]').first
    plant.get_by_role('button', name='Alarms', exact=True).click()
    root = page.locator('.vendor-alarm-history')
    if width <= 600:
        scope_modes = root.get_by_role('group', name='Vendor alarm scope')
        by_plant = scope_modes.get_by_role('button', name='By plant', exact=True).bounding_box()
        by_equipment = scope_modes.get_by_role('button', name='By equipment', exact=True).bounding_box()
        assert abs(by_plant['y'] - by_equipment['y']) < 1
        assert abs(by_plant['width'] - by_equipment['width']) < 1
    ranges = root.get_by_role('group', name='Quick date ranges')
    selected = ranges.get_by_role('button', name='Last 7 days', exact=True)
    expect(selected).to_have_attribute('aria-pressed', 'true')
    assert selected.evaluate("element => element.getBoundingClientRect().height") <= 44
    verify(selected)
    if width > 600:
        presets = ranges.bounding_box()
        status = root.get_by_role('combobox', name='Status', exact=True).bounding_box()
        assert 0 <= status['x'] - presets['x'] - presets['width'] <= 24
    ranges.get_by_role('button', name='Last 30 days', exact=True).click()
    expect(selected).to_have_attribute('aria-pressed', 'false')
    verify(ranges.get_by_role('button', name='Last 30 days', exact=True))
    root.get_by_text('Date options', exact=True).click()
    from_date, to_date = root.locator('input[type=date]').all()
    verify(from_date)
    assert abs(from_date.bounding_box()['y'] - to_date.bounding_box()['y']) < 1
    read_action = root.get_by_role('button', name='Read plant alarms', exact=True)
    for hover in (False, True):
        if hover:
            read_action.hover()
        levels = read_action.evaluate(inspect, False)
        assert levels['flat'] and levels['text'] >= 4.5, levels
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


def test_display_language_keeps_browser_date_and_number_formats(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    result = page.evaluate("""async () => {
      const {setLanguage, date, number, l} = await import('/static/i18n.js');
      const timestamp = '2026-11-19T20:39:00Z';
      const snapshots = ['vi', 'en'].map(language => {
        setLanguage(language);
        return [l('Công suất', 'Power'), number(1234.5), date(timestamp)];
      });
      return {snapshots, expectedDate: new Intl.DateTimeFormat(undefined,{
        dateStyle:'short', timeStyle:'short',
      }).format(new Date(timestamp))};
    }""")
    assert result['snapshots'] == [
        ['Công suất', '1,234.5', result['expectedDate']],
        ['Power', '1,234.5', result['expectedDate']],
    ]


def test_mobile_account_menu_keeps_search_and_notifications_reachable(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': 390, 'height': 900})
    account = page.get_by_role('button', name='Account menu')
    dialog = page.get_by_role('dialog')
    account.click()
    dialog.get_by_role('button', name='Search workspace').click()
    expect(dialog.get_by_role('searchbox')).to_be_focused()
    page.keyboard.press('Escape')
    account.click()
    dialog.get_by_role('button', name='Notifications').click()
    expect(dialog).not_to_be_visible()
    expect(page).to_have_url(origin + '/#overview/inbox')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


@pytest.mark.parametrize('theme,width', [('light',1440),('dark',1440),('light',860),('light',390),('dark',390)])
def test_all_sidebar_owners_share_page_format_and_styled_disclosures(browser_page, theme, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width':width,'height':1000})
    page.evaluate('theme=>document.documentElement.dataset.theme=theme',theme)
    for route in ROUTES:
        page.goto(origin + '/#' + route)
        heading = page.locator('.page-heading')
        expect(heading.locator('h1')).to_be_visible()
        expect(heading.locator('.page-description')).to_be_visible()
        expect(page.locator('#workspace-navigation')).to_have_count(1)
        expect(page.locator('.content-wrap .progress-loading')).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),route
        assert page.locator('#content .tabs[role="tablist"]:visible').evaluate_all(
            'bars => bars.every(bar => bar.scrollWidth <= bar.clientWidth + 2)'), route
        if page.locator('.card').count():
            assert page.locator('.main').evaluate('el=>getComputedStyle(el).backgroundColor') != page.locator('.card').first.evaluate(
                'el=>getComputedStyle(el).backgroundColor')
        active_tabs=page.locator('#content .overview-subtab-btn.active:visible,#content .tabs [aria-selected="true"]:visible')
        for tab in active_tabs.all():
            assert tab.evaluate('el=>parseFloat(getComputedStyle(el).borderBottomWidth)>=2'), route
        summaries=page.locator('#content details > summary:visible')
        for summary in summaries.all()[:3]:
            style=summary.evaluate('''el=>({marker:getComputedStyle(el).listStyleType,after:getComputedStyle(el,"::after").content,
                border:getComputedStyle(el,"::after").borderRightWidth,min:getComputedStyle(el).minHeight})''')
            assert style['marker']=='none' and float(style['min'].removesuffix('px'))>=32, (route,style)
            if 'fleet-list-filters' in (summary.locator('..').get_attribute('class') or '').split():
                assert style['after']=='none' and summary.locator('svg').count()==1, (route,style)
            else:
                assert style['after']=='""' and float(style['border'].removesuffix('px'))>=1, (route,style)
    assert page.request.get(origin+'/api/commands').json()==[]


@pytest.mark.parametrize('width', [390,1440])
def test_comparison_task_cards_selection_and_clear_match_shared_reference(browser_page,width):
    page,origin=browser_page
    login(page,origin,'ui-admin')
    page.set_viewport_size({'width':width,'height':1000})
    page.goto(origin+'/#reports/comparison')
    root=page.locator('.comparison-workspace')
    expect(root.locator('.task-card-heading')).to_have_count(3)
    expect(root.locator('.task-step')).to_have_text(['1','2','3'])
    expect(root.locator('.comparison-empty')).to_be_visible()
    root.get_by_role('tab',name='Equipment comparison',exact=True).click()
    expect(root.locator('.comparison-target-symbol')).to_have_count(3)
    root.locator('.comparison-target input').first.check()
    root.get_by_label('Name',exact=True).check()
    generate=root.get_by_role('button',name='Create results',exact=True)
    expect(generate).to_be_enabled()
    root.get_by_role('button',name='Clear all',exact=True).click()
    expect(root.locator('.comparison-empty')).to_be_visible()
    expect(root.locator('.comparison-metric-list input:checked')).to_have_count(0)
    expect(root.locator('.comparison-target input:checked')).to_have_count(1)
    expect(generate).to_be_disabled()
    disclosure=root.locator('.comparison-metric-group').first
    expect(disclosure).to_have_attribute('open','')
    disclosure.locator('summary').focus()
    page.keyboard.press('Enter')
    expect(disclosure.locator('input').first).not_to_be_visible()
    page.keyboard.press('Enter')
    expect(disclosure.locator('input').first).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert page.request.get(origin+'/api/commands').json()==[]


def test_comparison_can_generate_after_theme_resize_and_local_refresh(browser_page):
    """A review/resize must not strand a previously valid builder selection."""
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.clock.install()
    page.goto(origin + '/#reports/comparison')
    root = page.locator('.comparison-workspace')
    for kind in ('Plant comparison', 'Equipment comparison'):
        root.get_by_role('tab', name=kind, exact=True).click()
        root.locator('.comparison-target input').first.check()
        root.get_by_label('Name', exact=True).check()
        root.get_by_label('Manufacturer', exact=True).check()
        generate = root.get_by_role('button', name='Create results', exact=True)
        expect(generate).to_be_enabled()
        for width, theme in ((390, 'dark'), (1440, 'light')):
            page.set_viewport_size({'width': width, 'height': 1000})
            page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
            page.clock.run_for(16000)
            expect(root.locator('.comparison-target input:checked')).to_have_count(1)
            expect(root.locator('.comparison-metric-list input:checked')).to_have_count(2)
            expect(generate).to_be_enabled()
        generate.click()
        expect(root.locator('.comparison-table')).to_be_visible()
        root.get_by_role('button', name='Edit selection', exact=True).click()
    assert page.request.get(origin + '/api/commands').json() == []


def test_changing_comparison_kind_removes_old_choices_before_delayed_catalog(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#reports/comparison')
    root = page.locator('.comparison-workspace')
    expect(root.locator('.comparison-target')).to_have_count(3)
    root.locator('.comparison-target input').first.check()
    root.get_by_label('Name', exact=True).check()
    pending = []

    def hold_catalog(route):
        pending.append((route, route.fetch()))

    page.route('**/api/comparison/catalog?*', hold_catalog)
    with page.expect_request('**/api/comparison/catalog?*'):
        root.get_by_role('tab', name='Equipment comparison', exact=True).click()
    expect(root.locator('.comparison-target-list')).to_have_attribute('aria-busy', 'true')
    expect(root.get_by_text('Loading choices…', exact=True)).to_be_visible()
    expect(root.locator('.comparison-target')).to_have_count(0)
    expect(root.locator('.comparison-metric-list input')).to_have_count(0)
    expect(root.get_by_role('button', name='Create results', exact=True)).to_be_disabled()
    # The held response belongs only to this test's owned in-memory fixture.
    assert len(pending) == 1
    route, response = pending.pop()
    route.fulfill(response=response)
    expect(root.locator('.comparison-target-list')).to_have_attribute('aria-busy', 'false')
    expect(root.locator('.comparison-target')).to_have_count(3)
    expect(root.locator('.comparison-target input:checked')).to_have_count(0)
    root.locator('.comparison-target input').first.check()
    selected = root.locator('.comparison-target').first.get_attribute('data-target-id')
    root.get_by_label('Name', exact=True).check()
    with page.expect_request('**/api/comparison/query') as request:
        root.get_by_role('button', name='Create results', exact=True).click()
    expect(root.locator('.comparison-table')).to_be_visible()
    assert request.value.post_data_json['kind'] == 'device'
    assert request.value.post_data_json['target_ids'] == [selected]
    assert page.request.get(origin + '/api/commands').json() == []


def test_login_theme_is_neutral_in_light_and_red_only_in_dark(browser_page):
    page, origin = browser_page
    page.set_viewport_size({"width": 390, "height": 900})
    page.goto(origin)
    appearance = page.get_by_label("Appearance", exact=True)
    color_scheme = """() => {
        const style = getComputedStyle(document.documentElement);
        return [style.colorScheme, style.getPropertyValue('--surface').trim(),
            style.getPropertyValue('--ink').trim(), getComputedStyle(document.querySelector('button[type=submit]')).backgroundColor];
    }"""
    expect(appearance).to_have_value("light")
    assert page.evaluate(color_scheme) == ["light", "#fff", "#202020", "rgb(39, 39, 39)"]
    page.get_by_label("Local account", exact=True).fill("fixture-operator")
    appearance.select_option("dark")
    assert page.evaluate(color_scheme) == ["dark", "#202225", "#f5f6f8", "rgb(204, 48, 52)"]
    page.get_by_label("Language / Ngôn ngữ", exact=True).select_option("vi")
    expect(page.get_by_label("Giao diện", exact=True)).to_have_value("dark")
    expect(page.get_by_label("Tài khoản cục bộ", exact=True)).to_have_value("fixture-operator")
    page.reload()
    expect(page.locator("html")).to_have_attribute("data-theme", "dark")


def test_fleet_compact_view_keeps_filters_mounted(browser_page):
    page, origin = browser_page
    login(page, origin, "ui-admin")
    view = page.get_by_label("View", exact=True)
    search = page.get_by_role("searchbox", name="Find a plant", exact=True)
    search.fill("plant 1")
    results = page.locator("#fleet-plant-results")
    count = results.locator("[data-fleet-plant]:visible")
    expect(count).to_have_count(1)
    view.select_option("cards")
    expect(results).to_have_attribute("data-view", "cards")
    expect(count).to_have_count(1)
    expect(search).to_have_value("plant 1")
    page.get_by_role("tab", name="Attention inbox", exact=True).click()
    page.get_by_role("tab", name="Fleet overview", exact=True).click()
    expect(view).to_have_value("cards")
    expect(search).to_have_value("plant 1")
