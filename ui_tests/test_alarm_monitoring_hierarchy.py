"""Alarm UI contracts use synthetic transport fixtures, never vendor sessions."""

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width,theme', [('en', 1440, 'light'), ('vi', 390, 'dark')])
def test_alarm_monitoring_states_names_filter_export_and_closed_diagnostics(browser_page, language, width, theme):
    page, origin = browser_page
    login(page, origin, 'ui-viewer')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.set_viewport_size({'width': width, 'height': 1000})
    now = datetime.now(timezone.utc).isoformat()
    rows = [dict(id=f'FIXTURE-ALARM-{i}', site_id='SIM-SITE-0', device_id='SIM-DEVICE-0',
        title='RAW_NATIVE_CODE_003' if i == 0 else f'Synthetic alert {i}',
        display_title='Báo động thiết bị' if i == 0 else f'Synthetic alert {i}',
        display_title_en='Equipment alert' if i == 0 else f'Synthetic alert {i}',
        description='Fixture description', alarm_code='RAW_NATIVE_CODE_003',
        source='ADAPTER_ALARM' if i < 2 else 'MANUAL', equipment_state=state,
        status='acknowledged' if i == 0 else 'resolved' if i == 1 else 'open',
        severity='high', revision=1, tags=[], assigned_to=None, root_cause='',
        created_at=now, occurred_at=now, first_observed_at=now, last_observed_at=now,
        sla_status={'state': 'TRACKING', 'response_due_at': now, 'resolution_due_at': now})
        for i, state in enumerate(['ACTIVE', 'RECOVERED', 'UNKNOWN'])]
    queries, summary_queries, exports, writes = [], [], [], []

    def fleet(route):
        response = route.fetch()
        body = response.json()
        device = next(d for d in body['devices'] if d['id'] == 'SIM-DEVICE-0')
        device['vendor_id'] = 'FIXTURE-SERIAL-01'
        device['identity']['vendor'] = 'SVE'
        plant = next(s for s in body['sites'] if s['id'] == 'SIM-SITE-0')
        plant['vendor'] = 'SVE'
        device['name'] = device['vendor_id']
        device['reported_information'] = {'source': 'VENDOR_REPORTED', 'control_eligible': False,
            'information_read': True, 'reported_name': 'Fixture roof', 'received_at': now}
        route.fulfill(response=response, json=body)

    def listing(route):
        query = parse_qs(urlsplit(route.request.url).query)
        queries.append(query)
        selected = [r for r in rows if not query.get('equipment_state') or r['equipment_state'] == query['equipment_state'][0]]
        if query.get('q'):
            selected = [r for r in selected if query['q'][0] in r['title']]
        route.fulfill(json={'items': selected, 'total': len(selected), 'offset': 0, 'limit': 20})

    def summary(route):
        summary_queries.append(parse_qs(urlsplit(route.request.url).query))
        response = route.fetch()
        body = response.json()
        body.update(total=3, by_equipment_state={'ACTIVE': 1, 'RECOVERED': 1, 'UNKNOWN': 1})
        route.fulfill(response=response, json=body)

    def details(route):
        key = urlsplit(route.request.url).path.split('/')[-2]
        row = next(r for r in rows if r['id'] == key)
        route.fulfill(json={'incident': row, 'assignees': [], 'sources': [], 'work_orders': [], 'playbooks': []})

    def export(route):
        exports.append(parse_qs(urlsplit(route.request.url).query))
        route.fulfill(headers={'Content-Disposition': 'attachment; filename=fixture.csv'},
            content_type='text/csv', body='Title\nSynthetic alert 1\n')

    page.route('**/api/fleet', fleet)
    page.route('**/api/incidents?*', listing)
    page.route('**/api/incidents/summary?*', summary)
    page.route('**/api/incidents/*/detail', details)
    page.route('**/api/incidents/export?*', export)
    page.on('request', lambda request: writes.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#incidents/main')
    page.reload()
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    directory = page.locator('.incident-directory')
    expect(directory.locator('tbody tr')).to_have_count(3)
    assert page.locator('.incident-results-toolbar').evaluate(
        'el => getComputedStyle(el).borderBlockEndWidth') == '0px'
    expect(directory).to_contain_text('Fixture roof')
    expect(directory).to_contain_text('FIXTURE-SERIAL-01')
    expect(directory).not_to_contain_text('SIM-DEVICE-0')
    expect(directory).not_to_contain_text('RAW_NATIVE_CODE_003')
    expect(page.locator('.incident-analysis')).not_to_have_attribute('open', '')
    expect(page.locator('.side-panel')).to_have_count(0)
    directory.get_by_role('button', name='View details' if language == 'en' else 'Xem chi tiết', exact=True).first.click()
    expect(page.locator('.side-panel')).to_be_visible()
    expect(page.locator('.incident-source-details')).not_to_have_attribute('open', '')
    expect(page.get_by_role('button', name='+ Create alert' if language == 'en' else '+ Tạo cảnh báo', exact=True)).to_have_count(0)
    expect(page.get_by_role('button', name='Save response' if language == 'en' else 'Lưu xử lý', exact=True)).to_have_count(0)
    page.keyboard.press('Escape')
    expect(page.locator('.side-panel')).to_have_count(0)
    recovered = 'Recovered (1)' if language == 'en' else 'Đã phục hồi (1)'
    page.get_by_role('tab', name=recovered, exact=True).click()
    expect(directory.locator('tbody tr')).to_have_count(1)
    assert queries[-1]['equipment_state'] == ['RECOVERED']
    expect(directory).to_contain_text('Synthetic alert 1')
    page.locator('.incident-period > summary').click()
    page.locator('.incident-period').get_by_label('Plant' if language == 'en' else 'Nhà máy', exact=True).select_option('SIM-SITE-0')
    page.get_by_label('Vendor' if language == 'en' else 'Hãng', exact=True).select_option('SVE')
    page.get_by_label('From date (UTC)' if language == 'en' else 'Từ ngày (UTC)', exact=True).fill('2026-10-01')
    page.get_by_label('To date (UTC)' if language == 'en' else 'Đến ngày (UTC)', exact=True).fill('2026-10-24')
    page.get_by_role('button', name='Apply filters' if language == 'en' else 'Lọc cảnh báo', exact=True).click()
    with page.expect_download():
        page.get_by_role('button', name='Export CSV' if language == 'en' else 'Xuất CSV', exact=True).click()
    assert exports[-1] == {key: value for key, value in queries[-1].items() if key not in ['offset', 'limit']}
    assert exports[-1]['site_id'] == summary_queries[-1]['site_id'] == ['SIM-SITE-0']
    assert exports[-1]['vendor'] == summary_queries[-1]['vendor'] == ['SVE']
    assert exports[-1]['observed_from'] == ['2026-10-01']
    assert exports[-1]['observed_to'] == ['2026-10-24']
    search = page.locator('.incident-filters input[type=search]')
    search.fill('no matches')
    with page.expect_download():
        page.get_by_role('button', name='Export CSV' if language == 'en' else 'Xuất CSV', exact=True).click()
    assert 'q' not in exports[-1]
    expect(directory.locator('tbody tr')).to_have_count(1)
    page.get_by_role('button', name='Apply filters' if language == 'en' else 'Lọc cảnh báo', exact=True).click()
    expect(directory.locator('.incident-empty')).to_contain_text('No matching alerts' if language == 'en' else 'Không có cảnh báo phù hợp')
    expect(directory.locator('table')).to_have_count(0)
    expect(page.locator('.incident-pager')).to_be_hidden()
    directory.get_by_role('button', name='Clear filters' if language == 'en' else 'Xóa bộ lọc').click()
    expect(directory.locator('tbody tr')).to_have_count(3)
    assert not writes
    assert page.request.get(origin + '/api/commands').json() == []
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    folder = Path('work/qa-gw43')
    folder.mkdir(parents=True, exist_ok=True)
    page.locator('.incident-period > summary').click()
    page.screenshot(path=str(folder / f'alarms-{language}-{theme}-{width}.png'), full_page=True)
    directory.get_by_role('button', name='View details' if language == 'en' else 'Xem chi tiết', exact=True).first.click()
    expect(page.locator('.side-panel')).to_be_visible()
    page.goto(origin + '/#reports/main')
    expect(page.locator('.side-panel')).to_have_count(0)


def test_alarm_request_failure_clears_previous_rows_counts_and_actions(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#incidents/main')
    expect(page.get_by_role('heading', name='Alert list', exact=True)).to_be_visible()
    page.route('**/api/incidents?*', lambda route: route.fulfill(status=503, json={'detail': 'PRIVATE_CANARY_FAILURE'}))
    page.locator('#content').get_by_role('button', name='Apply filters', exact=True).click()
    expect(page.locator('.incident-directory [role=alert]')).to_contain_text('Could not load alerts')
    expect(page.locator('.incident-directory tbody tr')).to_have_count(0)
    expect(page.locator('.incident-state-tabs button')).to_have_count(0)
    expect(page.get_by_role('button', name='Save response', exact=True)).to_have_count(0)
    assert 'PRIVATE_CANARY' not in page.locator('#content').inner_text()
    assert page.request.get(origin + '/api/commands').json() == []
