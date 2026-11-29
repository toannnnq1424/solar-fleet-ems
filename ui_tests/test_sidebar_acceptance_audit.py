"""Navigation/layout audit, not acceptance of physical or destructive workflows."""
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect

DESTINATIONS = ['Overview', 'Plants', 'System diagram', 'Map', 'Devices', 'Control',
                'Schedules', 'Energy management', 'Data & connections', 'Alerts',
                'Reports', 'Maintenance', 'Journal', 'Users', 'Settings & Vendors']


def settled(page):
    expect(page.locator('#content')).not_to_be_empty()
    expect(page.locator('#content .progress-loading')).to_have_count(0)
    expect(page.get_by_role('heading', name='Could not load this page', exact=True)).to_have_count(0)


@pytest.mark.parametrize('width', [1600, 390])
def test_all_sidebar_and_primary_subtabs_render_without_overflow(browser_page, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    receipt = []
    output = Path(__file__).resolve().parents[1] / 'work' / 'qa-audit'
    output.mkdir(parents=True, exist_ok=True)
    for destination in DESTINATIONS:
        page.set_viewport_size({'width': 1600, 'height': 1000})
        page.get_by_role('navigation', name='Main navigation').get_by_role(
            'button', name=destination, exact=True).click()
        settled(page)
        # Only navigation controls: never click save, dispatch, delete or enable.
        groups = page.locator('#content .overview-subtabs, #content .tabs[role="tablist"]')
        labels = groups.first.locator('button').all_text_contents() if groups.count() else []
        for label in [None, *labels]:
            if label:
                page.get_by_role('navigation', name='Main navigation').get_by_role(
                    'button', name=destination, exact=True).click()
                settled(page)
                group = page.locator('#content .overview-subtabs, #content .tabs[role="tablist"]').first
                target = group.get_by_role('button', name=label.strip(), exact=True).or_(
                    group.get_by_role('tab', name=label.strip(), exact=True))
                expect(target).to_have_count(1)
                target.click()
                settled(page)
            page.set_viewport_size({'width': width, 'height': 900})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (destination, label)
            text = page.locator('#content').inner_text()
            for artifact in ('[object Object]', 'undefined', 'NaN'):
                assert artifact not in text, (destination, label, artifact)
            receipt.append({'sidebar': destination, 'tab': label or '(entry)', 'status': 'rendered',
                            'headings': page.locator('#content h2, #content h3').all_text_contents()})
            if label is None:
                page.screenshot(path=str(output / f'sidebar-{DESTINATIONS.index(destination):02}-{width}.png'))
            page.set_viewport_size({'width': 1600, 'height': 1000})
    (output / f'sidebar-audit-{width}.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('detail', ['api_key=SIM-SECRET-CANARY', 'constructor', '__proto__',
                                  [{'input': 'SIM-SECRET-CANARY', 'msg': 'validation failed'}]])
def test_unknown_error_details_never_render_in_ui(browser_page, detail):
    page, origin = browser_page
    page.route('**/api/agent/devices', lambda route: route.fulfill(status=503, json={'detail': detail}))
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#reports/main/agent')
    expect(page.locator('#content')).to_contain_text('Could not complete the action.')
    expect(page.locator('body')).not_to_contain_text('SIM-SECRET-CANARY')
    expect(page.get_by_role('button', name='Retry', exact=True)).to_be_visible()


def test_settings_navigation_and_sidebar_owners(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#settings/main/connections')
    expect(page.get_by_role('tab', name='Vendor accounts', exact=True)).to_have_attribute('aria-selected', 'true')
    page.get_by_role('tab', name='Maps', exact=True).click()
    expect(page.get_by_role('tab', name='Maps', exact=True)).to_have_attribute('aria-selected', 'true')
    page.set_viewport_size({'width': 390, 'height': 900})
    page.reload()
    expect(page.get_by_role('tab', name='Maps', exact=True)).to_be_in_viewport()
    page.set_viewport_size({'width': 1600, 'height': 1000})
    for route in ('reports/analytics', 'plants/map'):
        page.goto(origin + '/#' + route)
        settled(page)
        expect(page.get_by_role('tab', name='Local Agent', exact=True)).to_have_count(0)
        expect(page.get_by_role('tab', name='Plant workspace', exact=True)).to_have_count(0)


def test_plant_overview_all_subtabs_keep_scope(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/overview')
    settled(page)
    nav = page.get_by_role('tablist', name='Plant pages', exact=True)
    labels = nav.get_by_role('tab').all_text_contents()
    assert labels == ['Overview', 'Data', 'Equipment', 'Alarms']
    for label in labels:
        nav.get_by_role('tab', name=label, exact=True).click()
        settled(page)
        expect(page.get_by_label('Plant scope', exact=True)).to_have_value('SIM-SITE-0')
        page.set_viewport_size({'width': 390, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), label
        page.set_viewport_size({'width': 1600, 'height': 1000})
    expect(page.get_by_role('heading', name='Vendor alarms', exact=True)).to_be_visible()
    expect(page.get_by_role('button', name='Read plant alarms', exact=True)).to_be_visible()
    for label in ('Control', 'Schedules', 'Installation checks', 'Internal alerts',
                  'Journal', 'Reports', 'Connections', 'Plant information'):
        menu = page.locator('.plant-tools')
        menu.locator('summary').click()
        menu.get_by_role('button', name=label, exact=True).click()
        settled(page)
        expect(page.get_by_label('Plant scope', exact=True)).to_have_value('SIM-SITE-0')
        page.set_viewport_size({'width': 390, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), label
        page.set_viewport_size({'width': 1600, 'height': 1000})
    summary = page.locator('.plant-tools > summary')
    summary.press('Space')
    expect(page.locator('.plant-tool-options')).to_be_visible()
    summary.press('Escape')
    expect(page.locator('.plant-tool-options')).not_to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language,width', [('en', 1600), ('vi', 390)])
def test_plant_workspace_has_one_header_and_one_scoped_refresh(browser_page, language, width):
    page, origin = browser_page
    vi = language == 'vi'
    refreshes = []

    def refresh(route):
        refreshes.append((route.request.method, route.request.post_data_json))
        route.fulfill(json={'state': 'UPDATED', 'updated': 1})

    page.route('**/api/readings/refresh', refresh)
    login(page, origin, 'ui-admin')
    if vi:
        page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.set_viewport_size({'width': width, 'height': 900})
    portfolio = page.locator('#fleet-plant-results')
    plant = portfolio.locator('[data-fleet-plant]').filter(has_text='SIMULATOR plant 1')
    plant.get_by_role('button', name='SIMULATOR plant 1', exact=True).click()

    scope = page.get_by_label('Phạm vi nhà máy' if vi else 'Plant scope', exact=True)
    heading = page.get_by_role('heading', level=1)
    header = page.locator('header.site-heading')
    fetch_label = 'Lấy số liệu mới nhất' if vi else 'Fetch latest readings'
    fetch = page.get_by_role('button', name=fetch_label, exact=True)
    expect(heading).to_have_text('SIMULATOR plant 1')
    expect(header.get_by_role('heading', level=1)).to_have_count(1)
    expect(page.locator('.scope-banner')).to_have_count(0)
    expect(page.get_by_role('button', name='Cập nhật' if vi else 'Refresh', exact=True)).to_have_count(0)
    expect(fetch).to_have_count(1)
    expect(header.get_by_role('button', name=fetch_label, exact=True)).to_be_visible()
    expect(scope).to_have_value('SIM-SITE-0')
    assert refreshes == []

    fetch.click()
    expect(page.get_by_text('Đã hoàn tất lượt đọc từ hãng. Hãng có thể vẫn trả cùng thời điểm đo.' if vi else
                            'Vendor read completed. The source may still return the same measurement time.',
                            exact=True)).to_be_visible()
    expect(scope).to_have_value('SIM-SITE-0')
    expect(fetch).to_have_count(1)
    assert refreshes == [('POST', {'site_id': 'SIM-SITE-0'})]

    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    header.get_by_role('button', name='Xem tất cả nhà máy' if vi else 'Show all plants', exact=True).press('Enter')
    expect(portfolio.get_by_role('button', name='SIMULATOR plant 2', exact=True)).to_be_visible()
    expect(scope).to_have_value('')
    expect(header).to_have_count(0)
    assert refreshes == [('POST', {'site_id': 'SIM-SITE-0'})]


@pytest.fixture
def plant_equipment_page(browser_page):
    page, origin = browser_page
    now = datetime.now(UTC)

    def equipment(route):
        response = route.fetch()
        body = response.json()
        base = body['equipment']['items'][0]
        body['equipment']['items'] = [
            {**base, 'name': 'Rooftop inverter', 'vendor_id': 'ROOF-01', 'serial': 'ROOF-01',
             'brand': 'Fixture Solar', 'collection_receipt': None,
             'reading_summary': {'sample_count': 0, 'verified_recent_count': 0}},
            {**base, 'id': 'fixture-workshop', 'name': 'Workshop inverter', 'vendor_id': 'WORK-02',
             'serial': 'WORK-02', 'collection_receipt': {
                  'received_at': (now - timedelta(seconds=10)).isoformat(),
                  'receipt_valid_until': (now + timedelta(minutes=5)).isoformat(), 'has_values': False,
             }, 'reading_summary': {'sample_count': 0, 'verified_recent_count': 0}},
            {**base, 'id': 'fixture-meter', 'type': 'SMART_METER', 'name': 'Main meter',
             'vendor_id': 'METER-03', 'serial': 'METER-03', 'collection_receipt': None,
             'reading_summary': {'sample_count': 1, 'verified_recent_count': 1}},
        ]
        route.fulfill(response=response, json=body)

    page.route('**/api/sites/SIM-SITE-0/overview-summary', equipment)
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/devices')
    expect(page.get_by_role('heading', name='Linked equipment', exact=True)).to_be_visible()
    return page


@pytest.mark.parametrize('language,width', [('en', 1600), ('vi', 390)])
def test_plant_equipment_filters_combine_and_keep_plant_scope(plant_equipment_page, language, width):
    page = plant_equipment_page
    vi = language == 'vi'
    if vi:
        page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.set_viewport_size({'width': width, 'height': 900})
    scope = page.get_by_label('Phạm vi nhà máy' if vi else 'Plant scope', exact=True)
    search = page.get_by_role('searchbox', name='Tìm thiết bị' if vi else 'Find equipment', exact=True)
    kinds = page.get_by_role('group', name='Loại thiết bị' if vi else 'Equipment type', exact=True)
    all_kinds = kinds.get_by_role('button', name='Tất cả' if vi else 'All', exact=True)
    inverter = kinds.get_by_role('button', name='Biến tần' if vi else 'Inverter', exact=True)
    meter = kinds.get_by_role('button', name='Công tơ' if vi else 'Meter', exact=True)
    readings = page.get_by_label('Số đo' if vi else 'Readings', exact=True)
    advanced = page.locator('.directory-filter-options > summary')
    result = page.locator('.plant-equipment-count')
    rows = page.locator('#content [data-plant-device]')
    expect(result).to_contain_text('3 / 3')
    expect(rows).to_have_text(['Rooftop inverter', 'Workshop inverter', 'Main meter'])
    expect(readings).to_be_hidden()
    expect(all_kinds).to_have_attribute('aria-pressed', 'true')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')

    meter.click()
    expect(rows).to_have_text(['Main meter'])
    inverter.click()
    expect(rows).to_have_text(['Rooftop inverter', 'Workshop inverter'])
    advanced.press('Enter')
    readings.select_option('pending')
    expect(rows).to_have_text(['Rooftop inverter'])
    readings.select_option('empty')
    expect(rows).to_have_text(['Workshop inverter'])
    search.fill('  work-02  ')
    expect(rows).to_have_text(['Workshop inverter'])
    expect(result).to_contain_text('1 / 3')
    search.fill('rooftop')
    expect(result).to_contain_text('0 / 3')
    expect(page.get_by_text('Không có thiết bị phù hợp bộ lọc.' if vi else
                            'No equipment matches the filters.', exact=True)).to_be_visible()
    expect(rows).to_have_count(0)

    all_kinds.click()
    readings.select_option('available')
    search.fill('main meter')
    expect(rows).to_have_text(['Main meter'])
    readings.select_option('all')
    search.fill('work-02')
    inverter.click()
    readings.select_option('empty')
    tabs = page.get_by_role('tablist', name='Màn nhà máy' if vi else 'Plant pages', exact=True)
    tabs.get_by_role('tab', name='Tổng quan' if vi else 'Overview', exact=True).press('Enter')
    expect(tabs.get_by_role('tab', name='Tổng quan' if vi else 'Overview', exact=True)).to_have_attribute(
        'aria-selected', 'true')
    tabs.get_by_role('tab', name='Thiết bị' if vi else 'Equipment', exact=True).press('Enter')
    expect(search).to_have_value('work-02')
    expect(inverter).to_have_attribute('aria-pressed', 'true')
    expect(readings).to_be_visible()
    expect(readings).to_have_value('empty')
    expect(rows).to_have_text(['Workshop inverter'])
    expect(scope).to_have_value('SIM-SITE-0')

    scope.select_option('SIM-SITE-1')
    expect(page.get_by_role('heading', name='SIMULATOR plant 2', level=1)).to_be_visible()
    expect(rows).to_have_text(['SIMULATOR Solis'])
    expect(search).to_have_value('')
    expect(all_kinds).to_have_attribute('aria-pressed', 'true')
    expect(readings).to_have_value('all')
    expect(result).to_contain_text('1 / 1')


def test_plant_equipment_search_matches_the_displayed_brand(plant_equipment_page):
    page = plant_equipment_page
    expect(page.get_by_text('Fixture Solar', exact=True)).to_be_visible()
    page.get_by_role('searchbox', name='Find equipment', exact=True).fill('fixture solar')
    expect(page.locator('#content [data-plant-device]')).to_have_text(['Rooftop inverter'])


def test_shared_header_and_control_actions_do_not_overlap(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main/control')
    settled(page)
    for width in (1600, 1176, 390):
        page.set_viewport_size({'width': width, 'height': 900})
        expect(page.locator('.control-identity').get_by_label('Control device')).to_be_visible()
        expect(page.locator('.control-identity .panel-expand-button')).to_have_count(0)
        assert page.locator('.control-primary').evaluate('''panel => {
            const zoom = panel.querySelector('.panel-expand-button').getBoundingClientRect();
            return [...panel.querySelectorAll('button:not(.panel-expand-button)')].every(button => {
                const r = button.getBoundingClientRect();
                return r.right <= zoom.left || r.left >= zoom.right || r.bottom <= zoom.top || r.top >= zoom.bottom;
            });
        }''')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


def test_report_expansion_is_icon_sized_and_journal_count_is_separate(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#reports/analytics')
    settled(page)
    for button in page.locator('.report-aside .panel-expand-button').all():
        assert button.bounding_box()['width'] <= 40
    page.goto(origin + '/#operations/main/journal')
    expect(page.get_by_role('heading', name='Command history', exact=True)).to_be_visible()
    expect(page.locator('.journal-pagination-bar')).to_contain_text('Showing 0 / 0 records')


def test_fleet_plant_shortcuts_and_browser_history_restore_scoped_work(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    fleet = page.locator('.fleet-overview')
    search = fleet.get_by_role('searchbox', name='Find a plant', exact=True)
    search.fill('plant 1')
    plant = fleet.locator('[data-fleet-plant]:visible')
    expect(plant).to_have_count(1)
    plant.get_by_role('button', name='Alarms', exact=True).click()
    expect(page.get_by_role('tab', name='Alarms', exact=True)).to_have_attribute('aria-selected', 'true')
    scope = page.get_by_label('Plant scope', exact=True)
    expect(scope).to_have_value('SIM-SITE-0')
    page.go_back()
    expect(search).to_have_value('plant 1')
    expect(scope).to_have_value('')
    search.press('Enter')
    heading = page.get_by_role('heading', name='SIMULATOR plant 1', level=1)
    expect(heading).to_be_focused()
    page.get_by_role('button', name='Open station report', exact=True).click()
    expect(page).to_have_url(origin + '/#reports/station-report')
    expect(scope).to_have_value('SIM-SITE-0')
    expect(page.get_by_label('Choose plant', exact=True)).to_have_value('SIM-SITE-0')
    assert page.request.get(origin + '/api/commands').json() == []


def test_device_load_cancellation_keeps_dialog_closed_and_retry_is_local(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#overview/main/devices')
    details = page.locator('[data-plant-device]').first
    fixture_id = details.get_attribute('data-plant-device')
    delayed = []

    def wait_for_read(route):
        delayed.append(route)

    endpoint = f'**/api/devices/{fixture_id}'
    page.route(endpoint, wait_for_read)
    details.click()
    dialog = page.get_by_role('dialog')
    expect(dialog.get_by_text('Loading equipment…', exact=True)).to_be_visible()
    page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    delayed.pop().continue_()
    page.unroute(endpoint, wait_for_read)

    page.route(endpoint, lambda route: route.fulfill(status=503, json={'detail': 'fixture failure'}), times=1)
    details.click()
    retry = dialog.get_by_role('button', name='Retry', exact=True)
    expect(retry).to_be_visible()
    retry.click()
    expect(dialog.get_by_role('tab', name='Monitoring', exact=True)).to_have_attribute('aria-selected', 'true')
    assert page.request.get(origin + '/api/commands').json() == []
