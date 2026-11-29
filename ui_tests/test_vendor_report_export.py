"""Report source choice/downloads on isolated fixtures; no vendor calls."""
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
def test_report_vendor_export_source_period_download_and_metered_separation(browser_page, language, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}')")
    page.goto(origin + '/#reports/analytics')
    page.reload()
    source_label = 'Nguồn tệp xuất' if language == 'vi' else 'Export data source'
    source = page.get_by_label(source_label, exact=True)
    generate = page.get_by_role('button', name='Tạo báo cáo' if language == 'vi' else 'Generate report', exact=True)
    estimate = page.get_by_label('Kèm chi phí mua điện ước tính' if language == 'vi' else 'Include estimated import cost', exact=True)
    source.select_option('VENDOR_REPORTED')
    expect(generate).to_be_disabled()  # Fleet export cannot mix vendor calendars.
    expect(estimate).to_be_disabled()
    page.get_by_label('Phạm vi nhà máy' if language == 'vi' else 'Plant scope', exact=True).select_option('SIM-SITE-0')
    expect(source).to_have_value('VENDOR_REPORTED')
    expect(generate).to_be_enabled()
    page.get_by_label('Khoảng thời gian' if language == 'vi' else 'Period', exact=True).select_option('week')
    requests, pending, downloads = [], [], []

    def generated(route):
        requests.append(route.request.post_data_json)
        pending.append(route)

    def artifact(route):
        downloads.append(route.request.url)
        route.fulfill(body='Metric,Value,Unit\nFixture,0,kWh\n', content_type='text/csv')

    page.route('**/api/reports/generate', generated)
    page.route('**/api/reports/download/SIMULATOR-VENDOR', artifact)
    generate.click()
    expect(generate).to_be_disabled()
    expect(source).to_be_disabled()
    assert requests == [{'site_id': 'SIM-SITE-0', 'period': 'week', 'format': 'csv', 'report_type': 'energy',
                         'data_basis': 'VENDOR_REPORTED', 'include_import_estimate': False}]
    with page.expect_download() as download:
        pending.pop().fulfill(status=201, json={'download_url': '/api/reports/download/SIMULATOR-VENDOR',
            'id': 'SIMULATOR-VENDOR', 'title': 'SIMULATOR vendor snapshot', 'format': 'CSV',
            'size_bytes': 42, 'data_basis': 'VENDOR_REPORTED', 'extension': 'csv', 'storage': 'TEMPORARY'})
    assert download.value.suggested_filename == 'solarone-report.csv'
    assert len(downloads) == 1
    expect(source).to_be_enabled()
    expect(page.locator('.report-archive-list')).to_contain_text('SIMULATOR vendor snapshot')
    expect(page.locator('.report-aside')).to_contain_text('10 phút' if language == 'vi' else '10 minutes')
    source.select_option('VERIFIED_MEASUREMENTS')
    expect(estimate).to_be_enabled()
    expect(page.locator('.report-aside')).to_contain_text('không thay bằng tổng hợp hãng' if language == 'vi' else 'never substituted with vendor aggregates')
    page.set_viewport_size({'width': width, 'height': 1000})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    output = Path(__file__).resolve().parents[1] / 'work' / 'qa-audit'
    output.mkdir(parents=True, exist_ok=True)
    page.locator('.report-aside').screenshot(path=str(output / f'vendor-export-{language}-{width}.png'))
    assert page.request.get(origin + '/api/commands').json() == []


def test_report_scope_change_during_generation_does_not_download_old_scope(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#reports/analytics')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.get_by_label('Export data source', exact=True).select_option('VENDOR_REPORTED')
    pending, artifacts = [], []
    page.route('**/api/reports/generate', lambda route: pending.append(route))
    page.route('**/api/reports/download/SIMULATOR-OLD-SCOPE', lambda route: artifacts.append(route))
    page.get_by_role('button', name='Generate report', exact=True).click()
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-1')
    expect(page.get_by_label('Export data source', exact=True)).to_be_enabled()
    pending.pop().fulfill(status=201, json={'download_url': '/api/reports/download/SIMULATOR-OLD-SCOPE',
                                         'extension': 'csv', 'storage': 'TEMPORARY'})
    page.wait_for_timeout(150)
    assert artifacts == []
    assert page.request.get(origin + '/api/commands').json() == []


def test_report_recovers_after_empty_ram_and_clears_expired_snapshot_without_vendor_fetch(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.clock.install()

    def fleet(route):
        response = route.fetch()
        body = response.json()
        for site in body['sites']:
            if site['id'] == 'SIM-SITE-0':
                site.update(source='VENDOR_CLOUD', vendor_report=None)
        route.fulfill(response=response, json=body)

    payload = {'source_clock': '2026-10-23T12:00:00', 'periods': {'month': {
        'start_date': '2026-10-01', 'end_date': '2026-10-23', 'generation_kwh': 5.0}},
        'daily_energy': [], 'power_curve': [], 'power': {}, 'quality': 'VENDOR_REPORTED', 'control_eligible': False}
    reads, posts = [], []

    def snapshot(route):
        response = route.fetch()
        body = response.json()
        body['vendor_report'] = payload
        reads.append(route.request.url)
        route.fulfill(response=response, json=body)

    page.route('**/api/fleet', fleet)
    page.route('**/api/sites/SIM-SITE-0/overview-summary', snapshot)
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#reports/analytics')
    page.reload()
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    region = page.locator('.report-vendor-region')
    expect(region).to_contain_text('Waiting for the collector snapshot')
    page.locator('.page-heading h1').click()
    page.clock.run_for(15001)
    expect(region.locator('.energy-total.generation strong')).to_have_text('5')
    assert reads
    payload = None
    page.clock.run_for(15001)
    expect(region).to_contain_text('Waiting for the collector snapshot')
    expect(region.locator('.energy-total')).to_have_count(0)
    payload = {'source_clock': '2026-10-23T12:01:00', 'periods': {'month': {
        'generation_kwh': 12.0}}, 'daily_energy': [], 'power_curve': [], 'power': {}}
    page.clock.run_for(15001)
    expect(region.locator('.energy-total.generation strong')).to_have_text('12')
    assert posts == []
    assert page.request.get(origin + '/api/commands').json() == []
