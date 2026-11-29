"""Display resolved transport defaults without registering or polling hardware."""

from conftest import login
from playwright.sync_api import expect


def test_omitted_port_uses_server_resolved_value_and_preserves_explicit_port(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    rows = [
        {'device_id': 'SIM-UDP', 'site_id': 'SIM-SITE-0', 'transport': 'goodwe_udp',
         'address': '192.0.2.10', 'port': None, 'effective_port': 8899, 'enabled': False},
        {'device_id': 'SIM-TCP', 'site_id': 'SIM-SITE-0', 'transport': 'modbus_tcp',
         'address': '192.0.2.11', 'port': 1502, 'effective_port': 502, 'enabled': False},
    ]
    page.route('**/api/agent/devices', lambda route: route.fulfill(json=rows))
    posts = []
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#reports/main/agent')
    page.reload()
    content = page.locator('#content')
    expect(content).to_contain_text('goodwe_udp @ 192.0.2.10:8899')
    expect(content).to_contain_text('modbus_tcp @ 192.0.2.11:1502')
    expect(content).not_to_contain_text('192.0.2.10:502')
    assert not [url for url in posts if '/api/agent/devices' in url]
    assert page.request.get(origin + '/api/commands').json() == []
