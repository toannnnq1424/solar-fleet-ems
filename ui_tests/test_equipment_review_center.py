"""The new entry points use scoped reads and never issue device commands."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


def test_pv_diagnostics_reads_only_selected_inverter_mppt(browser_page):
    page, origin = browser_page
    requests, wiring_reads = [], []

    def wiring(route):
        target = route.request.url.split('/')[-2]
        wiring_reads.append(target)
        route.fulfill(json={'device_id':target, 'available':True, 'state':'NOT_CONFIGURED'})

    def chart(route):
        target = route.request.url.split('/')[-2]
        common = {"device_id": target, "timezone": "UTC+07:00"}
        if route.request.method == "GET":
            route.fulfill(json={**common, "available": True, "today": "2026-11-10", "groups": [
                {"id": "power", "kind": "operation"}, {"id": "mppt", "kind": "mppt"}]})
        else:
            body = route.request.post_data_json
            requests.append((target, body))
            route.fulfill(json={**common, **body, "quality": "VENDOR_REPORTED", "control_eligible": False,
                                "timestamps": ["2026-11-10T09:00:00+07:00"],
                                "series": [{"id": "dc:MPPT-1", "label": "DC", "unit": "V", "values": [430]}]})

    page.route('**/api/devices/*/charts', chart)
    page.route('**/api/devices/*/inverter-wiring-status', wiring)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#incidents/pv-review')
    expect(page.get_by_role('heading', name='PV diagnostics')).to_be_visible()
    page.get_by_label('Find equipment').fill('SIM-DEVICE-1')
    target = page.locator('.review-equipment-row')
    expect(target).to_have_count(1)
    expect(target).to_have_attribute('aria-pressed', 'true')
    assert not requests and not wiring_reads
    page.get_by_role('button', name='Read I–V status', exact=True).click()
    expect(page.locator('.review-wiring-status')).to_contain_text('Not configured')
    assert wiring_reads == [target.get_attribute('data-equipment-id')]
    assert not requests
    page.get_by_role('button', name='Load chart', exact=True).click()
    expect(page.get_by_role('button', name='DC · MPPT-1 (V)')).to_be_visible()
    assert requests == [(target.get_attribute('data-equipment-id'), {"group": "mppt", "day": "2026-11-10"})]
    assert page.request.get(origin + '/api/commands').json() == []


def test_battery_inspection_keeps_independent_port_values(browser_page):
    page, origin = browser_page
    now = datetime.now(timezone.utc)
    expires = (now + timedelta(minutes=2)).isoformat()

    def fleet(route):
        response = route.fetch()
        payload = response.json()
        base = payload['devices'][0]
        payload['devices'] += [
            {**base, 'id': f'BAT-{i}', 'name': f'Fixture battery {i}', 'vendor_id': f'BAT-SN-{i}',
             'type': 'BATTERY', 'soc_pct': None, 'vendor_report': {'battery_soc_pct': value, 'battery_power_kw': i},
             'vendor_receipt': {'received_at': now.isoformat(), 'receipt_valid_until': expires, 'receipt_expired': False}}
            for i, value in enumerate((32, 64), 1)]
        route.fulfill(response=response, json=payload)

    page.route('**/api/fleet', fleet)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#incidents/battery-review')
    values = page.locator('.review-readout')
    expect(values).to_contain_text('32 %')
    page.get_by_role('button', name='Fixture battery 2', exact=False).click()
    expect(values).to_contain_text('64 %')
    expect(values).not_to_contain_text('32 %')
    page.get_by_text('Assessment limits', exact=True).click()
    expect(page.get_by_text('Cell-level BMS voltages', exact=False)).to_be_visible()


def test_service_checks_one_device_and_report_center_opens_existing_routes(browser_page):
    page, origin = browser_page
    calls = []

    def warranty(route):
        target = route.request.url.split('/')[-2]
        calls.append(target)
        route.fulfill(json={'device_id':target, 'source':'VENDOR_REPORTED', 'control_eligible':False,
                            'source_timestamp':None, 'available':True, 'warranty_read':True,
                            'periods':[{'number':1, 'kind':'unknown', 'expires_on':'2032-02-08'}]})

    page.route('**/api/devices/*/warranty-inspection', warranty)
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width':390, 'height':850})
    page.goto(origin + '/#incidents/service')
    expect(page.get_by_role('heading', name='Service center')).to_be_visible()
    assert not calls
    page.get_by_role('button', name='Check warranty', exact=True).click()
    expect(page.locator('.equipment-warranty')).to_contain_text('08/02/2032')
    assert calls == [page.locator('.review-equipment-row[aria-pressed=true]').get_attribute('data-equipment-id')]
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    page.goto(origin + '/#reports/center')
    page.locator('.report-launch-grid').get_by_role('button', name='Inverter report', exact=False).click()
    expect(page.get_by_role('heading', name='Inverter report', exact=True)).to_be_visible()


@pytest.mark.parametrize("language,width", [("vi", 390), ("en", 1440)])
def test_service_documentation_has_safe_localized_links_and_recovers(browser_page, language, width):
    page, origin = browser_page
    requests = []

    def documentation(route):
        requests.append(route.request.url)
        if len(requests) == 1:
            route.fulfill(status=503, json={"detail": "fixture_unavailable"})
            return
        target = route.request.url.split("/")[-2]
        route.fulfill(json={"device_id": target, "documents": [
            {"kind": "user_manual", "title": "SEMS+", "label": {
                "vi": "Hướng dẫn sử dụng SEMS+", "en": "SEMS+ user manual"},
             "url": "https://semsplus.goodwe.com/#/user_manual/fixture"},
            {"title": "Unsafe script", "url": "javascript:alert(1)"},
            {"title": "Unsafe credentials", "url": "https://secret:credential@example.com/"},
        ]})

    page.route("**/api/devices/*/documentation", documentation)
    login(page, origin, "ui-admin")
    page.get_by_label("Language / Ngôn ngữ").select_option(language)
    page.set_viewport_size({"width": width, "height": 900})
    page.goto(origin + "/#incidents/service")
    root = page.locator(".vendor-documentation")
    retry = root.get_by_role("button", name="Thử lại" if language == "vi" else "Try again")
    expect(retry).to_be_enabled()
    retry.click()
    link = root.get_by_role("link", name="Hướng dẫn sử dụng SEMS+ SEMS+" if language == "vi"
                            else "SEMS+ user manual SEMS+", exact=True)
    expect(link).to_be_visible()
    expect(root.get_by_role("link")).to_have_count(1)
    expect(link).to_have_attribute("rel", "noopener noreferrer")
    expect(link).to_have_attribute("target", "_blank")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1")
    assert len(requests) == 2
    assert page.request.get(origin + "/api/commands").json() == []
