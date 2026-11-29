"""All-sidebar acceptance, isolated fixture data and no vendor or hardware calls."""
import pytest
from conftest import login
from playwright.sync_api import expect


def test_every_sidebar_destination_renders_one_shared_shell(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    destinations = ['Overview', 'Plants', 'System diagram', 'Map', 'Devices', 'Control', 'Schedules',
                    'Energy management', 'Data & connections', 'Alerts', 'Reports', 'Maintenance',
                    'Journal', 'Users', 'Settings & Vendors']
    for name in destinations:
        page.get_by_role('navigation', name='Main navigation').get_by_role('button', name=name, exact=True).click()
        expect(page.locator('#content')).not_to_be_empty()
        expect(page.locator('.sidebar')).to_have_count(1)
        expect(page.locator('.page-heading h1')).to_be_visible()
        expect(page.locator('.sidebar [aria-current="page"]')).to_have_count(1)
        if name == 'System diagram':
            for invented in ('Genset 50kW', 'SDM630 / DTSU666', 'OPTIMIZING', 'Class 0.5S'):
                expect(page.locator('#content')).not_to_contain_text(invented)
            expect(page.locator('.system-topology-records summary').first).to_contain_text('Connection records')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), name
        page.set_viewport_size({'width':430,'height':900})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), name
        page.set_viewport_size({'width':1600,'height':1000})
    assert page.request.get(origin + '/api/commands').json() == []


def test_local_agent_failed_read_is_error_not_empty_inventory(browser_page):
    page, origin = browser_page
    page.route('**/api/agent/devices', lambda route: route.fulfill(status=503,json={'detail':'fixture_agent_unavailable'}))
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#reports/main/agent')
    expect(page.locator('#content')).to_contain_text('Could not complete the action.')
    expect(page.locator('#content')).not_to_contain_text('fixture_agent_unavailable')
    expect(page.get_by_role('button',name='Retry',exact=True)).to_be_visible()
    expect(page.get_by_role('heading',name='Local Connected Inverters',exact=True)).to_have_count(0)


def test_internal_analytics_no_provider_or_control_side_effect(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope',exact=True).select_option('SIM-SITE-0')
    page.goto(origin + '/#reports/main/warehouse')
    expect(page.get_by_role('heading',name='Internal data assistant',exact=True)).to_be_visible()
    expect(page.locator('.analytics-workspace')).to_contain_text('LLM not configured')
    expect(page.locator('.analytics-result table')).to_be_visible()
    page.get_by_label('Question',exact=True).fill('send a command to the inverter')
    page.get_by_role('button',name='Query internally',exact=True).click()
    expect(page.locator('.analytics-result')).to_contain_text('Choose an analysis')
    page.get_by_label('Question',exact=True).fill('change history')
    page.get_by_role('button',name='Query internally',exact=True).click()
    expect(page.locator('.analytics-result h3')).to_have_text('Value changes')
    assert page.request.get(origin + '/api/commands').json() == []


def test_analytics_channel_filter_and_change_quality_columns(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    device = page.request.get(origin + '/api/fleet').json()['devices'][0]
    page.get_by_label('Plant scope', exact=True).select_option(device['site_id'])
    requests = []

    def query(route):
        body = route.request.post_data_json
        requests.append(body)
        route.fulfill(json={
            'intent': body['intent'], 'window': {'start': body['start'], 'end': body['end']},
            'table': {'rows': [{'device_id': device['id'], 'metric': 'goodwe.telemetry:pv:MPPT-1:Ppv',
                               'value': 0, 'unit': 'kW', 'quality': 'UNVERIFIED', 'change_kind': 'changed',
                               'source_timestamp': None, 'received_at': body['end'], 'freshness': 'UNKNOWN'}]},
            'sources': [{'table': 'observation_rows', 'receipt_table': 'observation_receipts'}],
            'coverage': {'channels_observed': 1, 'receipts_observed': 1, 'observations_scanned': 1},
            'truncated': False,
        })

    page.route('**/analytics/query', query)
    page.goto(origin + '/#reports/main/warehouse')
    page.get_by_label('Analysis', exact=True).select_option('change_history')
    page.get_by_label('Filter by channel ID', exact=True).fill('goodwe.telemetry:pv:MPPT-1:Ppv')
    page.get_by_role('button', name='Run analysis', exact=True).click()
    expect(page.locator('.analytics-result h3')).to_have_text('Value changes')
    expect(page.locator('.analytics-result')).to_contain_text(device.get('name') or device.get('vendor_id') or device['id'])
    expect(page.locator('.analytics-result')).to_contain_text('0 kW')
    expect(page.get_by_role('columnheader', name='Quality', exact=True)).to_be_visible()
    expect(page.get_by_role('columnheader', name='Change type', exact=True)).to_be_visible()
    assert requests[-1]['metric'] == 'goodwe.telemetry:pv:MPPT-1:Ppv'
    page.set_viewport_size({'width': 1126, 'height': 757})
    active = page.get_by_role('tab', name='History & analytics', exact=True)
    expect(active).to_be_in_viewport()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('active', [True, False, None])
def test_archive_capacity_and_resumed_history_remain_distinct(browser_page, active):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')

    def status(route):
        body = route.fetch().json()
        body['archive']['capacity'] = {
            'used_bytes': 220 * 1048576, 'limit_bytes': 256 * 1048576,
            'saved_bytes': 25 * 1048576, 'warning': True,
        }
        body['archive']['gaps'] = [{} if active is None else {'active': active}]
        route.fulfill(json=body)

    page.route('**/analytics/status', status)
    page.goto(origin + '/#reports/main/warehouse')
    expect(page.get_by_role('heading', name='History storage', exact=True)).to_be_visible()
    expect(page.locator('.analytics-workspace')).to_contain_text('220 MiB / 256 MiB')
    expect(page.locator('.analytics-workspace')).to_contain_text('25 MiB')
    message = 'History recording has resumed.' if active is False else 'History recording is paused.'
    expect(page.locator('.analytics-workspace')).to_contain_text(message)
    if active is False:
        expect(page.locator('.analytics-workspace')).to_contain_text('Earlier gaps have not been fully recovered.')
    assert page.request.get(origin + '/api/commands').json() == []
