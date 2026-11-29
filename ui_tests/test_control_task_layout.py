"""Operator-first layout with truthful implementation state; isolated simulator only."""

import re
from pathlib import Path

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_configuration_read_errors_are_plain_language(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    page.goto(origin + '/#operations/main')
    page.reload()
    messages = page.evaluate('''async () => {
        const {errorText} = await import('/static/i18n.js');
        return ['configuration_read_failed', 'configuration_reader_contract_invalid'].map(errorText);
    }''')
    assert ('không gửi lại lệnh' if language == 'vi' else 'do not resend') in messages[0]
    assert ('Bộ kết nối' if language == 'vi' else 'adapter') in messages[1]
    assert all('configuration_' not in message for message in messages)


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_pending_readback_is_not_presented_as_success(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': 390, 'height': 950})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    command = {'id': 'SIM-PENDING-READBACK', 'device_id': 'SIM-DEVICE',
               'site_id': 'sim-site', 'operator_id': 'SIM-OPERATOR',
               'updated_at': '2026-10-19T01:00:00Z', 'status': 'VERIFYING'}
    page.route('**/api/journal/summary*', lambda route: route.fulfill(json={
        'total_today': 1, 'success_count': 0, 'failed_count': 0,
        'pending_count': 0, 'need_readback_count': 1}))
    page.route('**/api/journal/commands?*', lambda route: route.fulfill(json={
        'items': [{**command, 'raw_status': 'VERIFYING', 'device_name': 'SIM-DEVICE',
                   'command_name': 'Kiểm tra sạc', 'command_name_en': 'Charge check'}],
        'total_items': 1, 'total_pages': 1, 'current_page': 1}))
    page.route('**/api/journal/commands/SIM-PENDING-READBACK', lambda route: route.fulfill(
        json={'command': {**command, 'device_name': 'SIM-DEVICE'}, 'stages': [
            {'status': 'VERIFYING', 'timestamp': command['updated_at']}]}))
    page.goto(origin + '/#operations/main/journal')
    page.reload()
    page.locator('.journal-table tbody tr').filter(has_text='SIM-DEVICE').click()
    dialog = page.locator('.journal-detail-card')
    expect(dialog).to_contain_text('Đang xác minh tại thiết bị' if language == 'vi' else 'Verifying at device')
    expect(dialog).to_contain_text('không gửi lại lệnh' if language == 'vi' else 'not resent while waiting')
    expect(dialog.get_by_role('button', name='Đọc lại & đối chiếu' if language == 'vi' else 'Read and reconcile')).to_have_count(0)
    assert 'undefined' not in page.locator('body').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    skip = page.locator('.skip-link')
    expect(skip).to_have_css('opacity', '0')
    skip.focus()
    expect(skip).to_have_css('opacity', '1')
    expect(skip).to_have_css('pointer-events', 'auto')
    skip.press('Tab')
    expect(skip).to_have_css('opacity', '0')
    folder = Path('work/qa-control-task')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'pending-readback-{language}.png'), full_page=True)


@pytest.mark.parametrize('language,theme,width', [
    ('vi', 'light', 1440), ('en', 'dark', 1440), ('vi', 'dark', 390), ('en', 'light', 390),
])
def test_control_is_one_task_with_optional_diagnostics(browser_page, language, theme, width):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': width, 'height': 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    state_calls = []

    def state(route):
        response = route.fetch()
        data = response.json()
        # Contradictory fixture proves a software gap cannot be hidden behind a
        # VERIFIED badge. No customer account, IDs, sessions or external network.
        data['control_implementation'] = 'not_implemented'
        data['safety']['missing_identity_fields'] = ['firmware', 'protocol_version']
        for cap in data['intent_capabilities']:
            cap['reason'] = 'PRIVATE_CANARY_INTERNAL_PROFILE'
        state_calls.append(data)
        route.fulfill(response=response, json=data)

    page.route('**/api/control/device-state/*', state)
    posts = []
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    page.goto(origin + '/#operations/main')
    page.reload()
    page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
    root = page.locator('.control-workspace-root')
    expect(root.locator('.capability-choice')).to_have_count(0)
    expect(root.locator('.control-primary')).to_be_visible()
    expect(root.locator('.control-families')).to_have_count(0)
    expect(root.locator('.configuration-inspection')).not_to_be_visible()
    expect(root.locator('.control-readings')).not_to_be_visible()
    expect(root.locator('.engineering-tools')).not_to_have_attribute('open', '')
    serial = root.locator('.control-equipment-serial')
    expect(serial).to_have_css('white-space', 'nowrap')
    assert serial.get_attribute('title') == serial.inner_text()
    assert serial.evaluate('node => node.parentElement.classList.contains("control-identity")')
    output = Path('work/qa-gw57')
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output / f'groups-{language}-{theme}-{width}.png'), full_page=True)
    task = root.locator('.control-group-card').last
    options = root.locator('.control-group-card').evaluate_all('xs=>xs.flatMap(x=>x.dataset.intents.split(" "))')
    assert sorted(options) == sorted(c['intent'] for c in state_calls[-1]['intent_capabilities'])
    task.press('Enter')
    expect(task).to_have_attribute('aria-expanded', 'true')
    panel = page.locator('dialog.control-settings-panel')
    expect(panel).to_be_visible()
    expect(panel).to_contain_text('chưa hỗ trợ gửi lệnh' if language == 'vi' else 'does not support sending commands yet')
    expect(panel.get_by_role('button', name='Xem trước thay đổi' if language == 'vi' else 'Preview change', exact=True)).to_have_count(0)
    expect(panel.get_by_role('button', name='Lập phiếu kiểm tra điều khiển' if language == 'vi' else 'Create control review work order', exact=True)).to_be_enabled()
    assert page.request.get(origin + '/api/commands').json() == []
    assert 'PRIVATE_CANARY' not in root.inner_text()
    assert 'SET_' not in root.locator('.control-primary').inner_text()
    assert not [url for url in posts if '/api/devices/' in url or '/api/plans' in url or '/api/commands' in url]
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    contrast = page.locator('.topbar .scope select').evaluate('''node => {
      const style=getComputedStyle(node);
      const lum=color=>{const rgb=color.match(/[\\d.]+/g).slice(0,3).map(Number).map(x=>{
        x/=255;return x<=.04045?x/12.92:((x+.055)/1.055)**2.4;});return rgb[0]*.2126+rgb[1]*.7152+rgb[2]*.0722;};
      const a=lum(style.color),b=lum(style.backgroundColor);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
    }''')
    assert contrast >= 4.5
    folder = Path('work/qa-control-task')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'{language}-{theme}-{width}.png'), full_page=True)
    page.keyboard.press('Escape')
    expect(task).to_have_attribute('aria-expanded', 'false')
    expect(task).to_be_focused()
    readiness = root.locator('.control-readiness-checks')
    readiness.locator('summary').press('Enter')
    expect(readiness).to_contain_text('Firmware · ' + ('Phiên bản giao thức' if language == 'vi' else 'Protocol version'))
    expect(readiness).to_contain_text('Chức năng có đặc tả đọc lại' if language == 'vi' else 'Functions with a readback contract')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    summary = root.locator('.control-diagnostics > summary')
    summary.press('Enter')
    expect(root.locator('.configuration-inspection')).to_be_visible()
    assert 'PRIVATE_CANARY' not in root.inner_text()
    summary.press('Enter')
    expect(root.locator('.configuration-inspection')).not_to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []


def test_operator_preview_still_uses_existing_form_and_unknowns_stay_locked(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main')
    select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    page.get_by_role('button', name='Preview change', exact=True).click()
    expect(page.get_by_role('dialog')).to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []
    page.keyboard.press('Escape')
    select_control_function(page, 'SET_ZERO_EXPORT')
    expect(page.get_by_role('button', name='Preview change', exact=True)).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_unfinished_trial_blocks_preview_with_journal_guidance(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")
    submitted = []

    def preview(route):
        submitted.append(route.request.post_data_json)
        route.fulfill(status=409, json={'detail': 'device_has_open_trial'})

    page.route('**/api/plans', preview)
    page.goto(origin + '/#operations/main/control')
    page.reload()
    select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    page.get_by_role('button', name='Xem trước thay đổi' if language == 'vi' else 'Preview change', exact=True).click()
    dialog = page.locator('#dialog')
    dialog.get_by_label('Giá trị mới (A)' if language == 'vi' else 'New value (A)', exact=True).fill('1')
    dialog.get_by_role('button', name='Kiểm tra & xem trước' if language == 'vi' else 'Validate & preview', exact=True).click()
    expect(dialog).to_contain_text('Xem Nhật ký' if language == 'vi' else 'Review the Journal')
    expect(dialog).not_to_contain_text('device_has_open_trial')
    expect(dialog.get_by_role('button', name='Xác nhận gửi lệnh' if language == 'vi' else 'Confirm and send', exact=True)).to_have_count(0)
    assert len(submitted) == 1
    assert page.request.get(origin + '/api/commands').json() == []


def test_partial_transport_does_not_enable_preview_or_leak_details(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')

    def partial(route):
        response = route.fetch()
        data = response.json()
        data['control_implementation'] = 'partial'
        for capability in data['intent_capabilities']:
            capability['state'] = 'VERIFIED'
            capability['semantic_match'] = 'exact'
            capability['reason'] = 'SECRET_NATIVE_ADDRESS_CANARY'
        route.fulfill(response=response, json=data)

    page.route('**/api/control/device-state/*', partial)
    page.goto(origin + '/#operations/main')
    root = page.locator('.control-workspace-root')
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    expect(panel).to_contain_text('missing device-result verification')
    expect(page.get_by_role('button', name='Preview change', exact=True)).to_have_count(0)
    expect(root.locator('.configuration-inspection')).not_to_be_visible()
    assert 'SECRET_NATIVE_ADDRESS_CANARY' not in root.inner_text()
    assert page.request.get(origin + '/api/commands').json() == []


def test_control_error_never_echoes_internal_exception(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/control/device-state/*', lambda route: route.fulfill(
        status=409, json={'error': 'PRIVATE_CANARY_INTERNAL_ERROR'}))
    page.goto(origin + '/#operations/main')
    expect(page.locator('.control-workspace-root')).to_contain_text('Control state is unavailable')
    assert 'PRIVATE_CANARY' not in page.locator('#content').inner_text()


def test_reference_packet_failure_is_plain_language_without_commands(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.route('**/api/vendor-translator/translate-command', lambda route: route.fulfill(
        status=400, json={'detail': 'PRIVATE_CANARY_INTERNAL_CONTRACT'}))
    page.goto(origin + '/#operations/main')
    page.locator('.engineering-tools > summary').click()
    page.get_by_label('Vendor / Equipment', exact=True).select_option('goodwe')
    page.get_by_role('button', name='Compile Modbus FC06/FC16 Packet', exact=True).click()
    expect(page.locator('.engineering-tools')).to_contain_text('No applicable reference packet is available')
    assert 'PRIVATE_CANARY' not in page.locator('#content').inner_text()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_immediate_charge_settings_are_distinct_and_compact(browser_page, language):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.set_viewport_size({'width': 390, 'height': 1000})
    page.add_init_script(f"localStorage.setItem('solar-fleet-language','{language}');")

    def state(route):
        response = route.fetch()
        data = response.json()
        data['control_implementation'] = 'partial'
        template = data['intent_capabilities'][0]
        data['intent_capabilities'] = [{**template, 'intent': intent} for intent in (
            'SET_RESERVE_SOC', 'SET_IMMEDIATE_CHARGE_END_SOC', 'SET_IMMEDIATE_CHARGE_POWER_PERCENT')]
        route.fulfill(response=response, json=data)

    page.route('**/api/control/device-state/*', state)
    page.goto(origin + '/#operations/main')
    page.reload()  # A hash-only navigation does not rerun the language init script.
    root = page.locator('.control-workspace-root')
    panel = select_control_function(page, 'SET_IMMEDIATE_CHARGE_END_SOC')
    labels = ['SOC kết thúc sạc tức thời', 'Công suất sạc tức thời (%)'] if language == 'vi' else [
        'Immediate-charge end SOC', 'Immediate-charge power (%)']
    for intent, label in zip(('SET_IMMEDIATE_CHARGE_END_SOC', 'SET_IMMEDIATE_CHARGE_POWER_PERCENT'), labels):
        expect(panel.locator(f'.control-function-choice[data-intent="{intent}"]')).to_have_text(label)
        select_control_function(page, intent)
        expect(panel.locator('.control-action-body').get_by_role('button', name='Xem trước thay đổi' if language == 'vi' else 'Preview change')).to_have_count(0)
        expect(panel.locator('.control-action-body').get_by_role('button', name='Lập phiếu kiểm tra điều khiển' if language == 'vi' else 'Create control review work order')).to_be_enabled()
    expect(panel.locator('.control-function-choice')).to_have_count(2)
    expect(root.locator('.engineering-tools')).not_to_have_attribute('open', '')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert page.request.get(origin + '/api/commands').json() == []
    output = Path(__file__).resolve().parents[1] / 'work' / 'qa-control-task'
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output / f'numeric-{language}-390.png'), full_page=True)


def test_settings_panel_closes_on_scope_route_or_underlying_device_change(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main/control')
    posts = []
    page.on('request', lambda request: posts.append(request.url) if request.method == 'POST' else None)
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    expect(panel.locator('[data-intent="SET_MAX_CHARGE_CURRENT"]')).to_have_attribute('aria-pressed', 'true')
    page.evaluate("location.hash='#devices/main'")
    expect(panel).to_have_count(0)
    page.get_by_role('button', name='Detail & native readings', exact=True).first.click()
    page.locator('#dialog').get_by_role('tab', name='Remote Control', exact=True).click()
    panel = select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    # An underlying dialog replacement invalidates the target even without a route change.
    page.evaluate("document.querySelector('#dialog').close()")
    expect(panel).to_have_count(0)
    assert not [url for url in posts if '/api/plans' in url or '/api/commands' in url]
    assert page.request.get(origin + '/api/commands').json() == []


def test_expanded_control_card_hands_keyboard_to_settings_and_restores_target(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main/control')
    root = page.locator('.control-primary')
    root.get_by_role('button', name='Expand: Control functions', exact=True).click()
    expect(root).to_have_class(re.compile('panel-expanded-fallback'))
    target = root.locator('[data-intents~="SET_MAX_CHARGE_CURRENT"]')
    target.press('Enter')
    panel = page.locator('dialog.control-settings-panel')
    expect(panel).to_be_visible()
    expect(root).not_to_have_class(re.compile('panel-expanded-fallback'))
    close = panel.get_by_role('button', name='Close information panel', exact=True)
    expect(close).to_be_focused()
    close.press('Tab')
    expect(panel.locator('.control-function-choice').first).to_be_focused()
    page.keyboard.press('Escape')
    expect(panel).to_have_count(0)
    expect(target).to_be_focused()
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('language', ['en', 'vi'])
def test_control_opens_exact_internal_work_order_without_sending_command(browser_page, language):
    page, origin = browser_page
    vi = language == 'vi'
    login(page, origin, 'ui-admin')
    if vi:
        page.get_by_label('Language / Ngôn ngữ').select_option('vi')
    # Keep the created record out of the list page to exercise exact navigation.
    page.route('**/api/maintenance/work-orders?*', lambda route: route.fulfill(json={'items': [], 'total': 0}))
    page.locator('.fleet-table tbody tr').filter(has_text='SIMULATOR plant 2').get_by_role(
        'button', name='Điều khiển' if vi else 'Control', exact=True
    ).click()
    workspace = page.locator('.control-workspace-root')
    device_id = workspace.get_by_label('Thiết bị điều khiển' if vi else 'Control device').input_value()
    launch = workspace.get_by_role(
        'button', name='Lập phiếu kiểm tra điều khiển' if vi else 'Create control review work order', exact=True
    )
    launch.click()
    dialog = page.get_by_role('dialog')
    expect(dialog).to_contain_text('Phiếu giao việc nội bộ trong SolarOne.' if vi else 'Internal work order in SolarOne.')
    expect(dialog.get_by_role('combobox')).to_have_count(1)
    page.keyboard.press('Escape')
    expect(launch).to_be_focused()
    launch.click()
    title = 'Kiểm tra cấu hình pin' if vi else 'Check battery configuration'
    dialog.get_by_label('Tên công việc' if vi else 'Work title', exact=True).fill(title)
    dialog.get_by_label('Mô tả công việc' if vi else 'Work description', exact=True).fill('Fixture note')
    with page.expect_response('**/api/records/work_order') as created:
        dialog.get_by_role('button', name='Tạo phiếu' if vi else 'Create work order', exact=True).click()
    response = created.value
    assert response.status == 201
    record = response.json()
    assert record['device_id'] == device_id and record['site_id'] == 'SIM-SITE-1'
    expect(page).to_have_url(origin + '/#incidents/jobs/' + record['id'])
    expect(page.get_by_role('heading', name=title, exact=True)).to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []
