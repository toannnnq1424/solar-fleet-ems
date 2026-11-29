"""Isolated shared EMS/schedule component; no live sessions or equipment."""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['en', 'vi'])
def test_load_feedback_is_optional_and_uses_existing_forecast_workflow(browser_page, language):
    page, origin = browser_page
    login(page, origin)
    page.get_by_label('Language / Ngôn ngữ').select_option(language)
    requests = []
    def respond(route):
        requests.append(route.request.url)
        blend = route.request.url.endswith('?feedback=true')
        route.fulfill(json={'metrics': {'load_w': {'status': 'BASELINE_ONLY',
            'training_days': 3, 'training_hours': 30, 'points': [{
                'local_time': '2026-10-23T10:00:00+07:00', 'value_w': 1500 if blend else 1000,
                'method': 'LIVE_LOAD_BLEND' if blend else 'WEEKDAY_HOUR'}]}}})
    page.route('**/forecast-baseline*', respond)
    page.goto(origin + '/#operations/main/rules')
    checkbox = page.get_by_label('Blend current-hour load with fresh readings' if language == 'en'
                                 else 'Hiệu chỉnh tải giờ hiện tại bằng số đo mới', exact=True)
    expect(checkbox).not_to_be_checked()
    calculate = page.get_by_role('button', name='Calculate 24-hour baseline' if language == 'en'
                                  else 'Tính dự báo 24 giờ', exact=True)
    calculate.click()
    assert requests and not requests[-1].endswith('?feedback=true')
    checkbox.check()
    calculate.click()
    expect(page.locator('#content')).to_contain_text('Blended with latest load reading' if language == 'en'
                                                    else 'Hiệu chỉnh với tải đo gần nhất')
    assert requests[-1].endswith('?feedback=true')
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language,width', [('en', 1440), ('vi', 390)])
def test_ems_gates_and_zero_profit_no_undefined_or_stale_results(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    login(page, origin)
    page.get_by_label('Plant scope', exact=True).select_option('SIM-SITE-0')
    page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.goto(origin + '/#operations/main/rules')
    responses = [
        (422, {'detail': 'fresh_verified_battery_soc_required'}),
        (200, {'source_timestamp': '2026-10-18T00:00:00Z',
               'total_baseline_cost_vnd': 100, 'total_optimized_cost_vnd': 50, 'net_savings_vnd': 50,
               'savings_pct': 50, 'net_profit_after_wear_vnd': 0, 'slots_24h': [],
               'scenarios': {'nominal_savings_vnd': 50, 'low_solar_savings_vnd': 0, 'high_solar_savings_vnd': 70},
               'tou_programme': {'slots': [{'index': 1, 'time': '00:00', 'target_soc': 50, 'grid_charge': False}]}}),
        (422, {'detail': 'complete_verified_hourly_profile_required'}),
        (422, {'detail': 'ems_local_history_unavailable'}),
    ]
    calculation_urls = []
    def respond(route):
        calculation_urls.append(route.request.url)
        status, body = responses.pop(0)
        route.fulfill(status=status, json=body)
    page.route('**/ems-optimization?*', respond)
    optimize = page.get_by_role('button', name='Estimate a 24-hour schedule' if language == 'en' else 'Tính lịch tham khảo 24 giờ', exact=True)
    optimize.click()
    content = page.locator('#content')
    expect(content).to_contain_text('last 5 minutes' if language == 'en' else '5 phút gần nhất')
    assert 'PRIVATE_CANARY' not in content.inner_text()
    optimize.click()
    expect(content).to_contain_text('Net after wear: 0 đ' if language == 'en' else 'Sau hao mòn pin: 0 đ')
    assert 'undefined' not in content.inner_text()
    expect(content).to_contain_text('Intervals follow the rule-based estimate' if language == 'en'
                                    else 'Các khoảng lấy từ tính toán theo quy tắc')
    page.get_by_label('Customer Group' if language == 'en' else 'Nhóm khách hàng', exact=True).select_option('ADMINISTRATIVE')
    voltage = page.get_by_label('Voltage Level' if language == 'en' else 'Cấp điện áp', exact=True)
    expect(voltage).to_have_value('LOW_VOLTAGE')
    expect(voltage.locator('option')).to_have_count(2)
    voltage.select_option('MEDIUM_VOLTAGE')
    expect(content).not_to_contain_text('Net after wear:' if language == 'en' else 'Sau hao mòn pin:')
    optimize.click()
    expect(content).to_contain_text('Missing hours are not treated as zero' if language == 'en' else 'Giờ thiếu không được tính thành 0')
    assert calculation_urls[-1].endswith('category=ADMINISTRATIVE&voltage=MEDIUM_VOLTAGE')
    optimize.click()
    expect(content).to_contain_text('Vendor-on-demand mode does not retain history' if language == 'en'
                                    else 'Chế độ đọc hãng theo nhu cầu không lưu lịch sử')
    expect(content).not_to_contain_text('Net after wear:' if language == 'en' else 'Sau hao mòn pin:')
    assert not responses
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
