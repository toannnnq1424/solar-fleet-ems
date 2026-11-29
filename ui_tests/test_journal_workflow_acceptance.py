"""Journal reading/filter/export UX; synthetic network responses, no device writes."""
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from conftest import login
from playwright.sync_api import expect


def test_journal_verified_filter_export_and_private_details(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    commands = [
        {'id': 'SIM-VERIFIED', 'raw_status': 'VERIFIED', 'command_name': 'Đổi chế độ vận hành',
         'command_name_en': 'Set Work Mode', 'device_name': 'SIMULATOR device', 'verification_level': 'good'},
        {'id': 'SIM-LEGACY', 'raw_status': 'COMPLETED', 'command_name': 'Đổi chế độ vận hành',
         'command_name_en': 'Set Work Mode', 'device_name': 'SIMULATOR device', 'verification_level': 'warn'},
    ]

    def listing(route):
        query = parse_qs(urlsplit(route.request.url).query)
        items = [c for c in commands if not query.get('status') or c['raw_status'] == query['status'][0]]
        route.fulfill(json={'items': items, 'total_items': len(items), 'total_pages': 1, 'current_page': 1})

    def detail(route):
        selected = next(c for c in commands if route.request.url.endswith(c['id']))
        route.fulfill(json={'command': {**selected, 'status': selected['raw_status'], 'intent': 'SET_WORK_MODE'},
                            'stages': [{'status': selected['raw_status'], 'name': 'INTERNAL_EVENT_CODE',
                                        'description': 'vendor_internal_code api-key=[REDACTED]',
                                        'timestamp': '2026-10-14T01:00:00Z'}]})

    page.route('**/api/journal/commands?*', listing)
    page.route('**/api/journal/commands/SIM-*', detail)
    exports = []

    def export(route):
        exports.append(parse_qs(urlsplit(route.request.url).query))
        route.fulfill(body='id\nSIM-VERIFIED\n', content_type='text/csv')

    page.route('**/api/journal/export?*', export)
    page.goto(origin + '/#operations/main/journal')
    expect(page.locator('.journal-table tbody tr')).to_have_count(2)
    drawer = page.locator('.journal-detail-card')
    expect(drawer.locator('.drawer-title')).to_have_text('Set Work Mode')
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Verified')
    expect(drawer.get_by_text('INTERNAL_EVENT_CODE', exact=False)).not_to_be_visible()
    page.locator('.journal-table tbody tr').filter(has_text='Processed · not verified').click()
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Processed · not verified')
    expect(drawer.locator('.step-done')).to_have_count(0)
    drawer.get_by_role('button', name='General Info', exact=True).click()
    expect(drawer).to_contain_text('Set Work Mode')
    drawer.locator('summary').click()
    expect(drawer.locator('pre')).to_contain_text('SET_WORK_MODE')
    drawer.locator('summary').click()
    page.locator('select').filter(has=page.locator('option[value="VERIFIED"]')).select_option('VERIFIED')
    expect(page.locator('.journal-table tbody tr')).to_have_count(1)
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Verified')
    page.get_by_placeholder('Search command, device, ID, notes…').fill('SIM-VERIFIED')
    page.get_by_role('button', name='Apply', exact=True).click()
    with page.expect_download() as downloaded:
        page.get_by_role('button', name='Export CSV', exact=True).click()
    assert downloaded.value.suggested_filename == 'solar-fleet-commands.csv'
    assert exports[-1]['status'] == ['VERIFIED'] and exports[-1]['q'] == ['SIM-VERIFIED']
    page.get_by_role('button', name='Clear Filters', exact=True).click()
    expect(page.locator('.journal-table tbody tr')).to_have_count(2)
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Verified')
    held = []
    page.route('**/api/journal/commands/SIM-VERIFIED', lambda route: held.append(route))
    with page.expect_request('**/api/journal/commands/SIM-VERIFIED'):
        page.locator('.journal-table tbody tr').filter(has_text='Processed · not verified').click()
        expect(drawer.locator('.drawer-header .badge')).to_have_text('Processed · not verified')
        page.locator('.journal-table tbody tr').filter(has=page.get_by_text('Verified', exact=True)).click()
    page.locator('.journal-table tbody tr').filter(has_text='Processed · not verified').click()
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Processed · not verified')
    assert len(held) == 1
    detail(held[0])
    expect(drawer.locator('.drawer-header .badge')).to_have_text('Processed · not verified')
    output = Path(__file__).resolve().parents[1] / 'work' / 'qa-audit'
    output.mkdir(parents=True, exist_ok=True)
    for width in (1600, 390):
        page.set_viewport_size({'width': width, 'height': 1000})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.screenshot(path=str(output / f'journal-workflow-{width}.png'))
        drawer.scroll_into_view_if_needed()
        page.screenshot(path=str(output / f'journal-detail-{width}.png'))
    assert page.request.get(origin + '/api/commands').json() == []
