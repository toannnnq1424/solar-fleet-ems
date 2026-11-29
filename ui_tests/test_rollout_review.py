"""Shared wave review/privacy/deadline/context contracts; isolated fixtures only."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest
from conftest import login
from playwright.sync_api import expect


def install(page, origin, language='en', *, expiry=None, stage='PREVIEWED'):
    expiry = expiry or (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
    plan = {'id': 'SIM-PLAN', 'digest': 'SIM-DIGEST', 'expires_at': expiry,
            'previous': {'value': False}, 'expected': {'value': 0, 'PRIVATE_NATIVE_FIELD': ''},
            'capability': {'constraints': {'value': {'unit': 'A', 'json_schema': {'title': 'Reviewed limit'}}}}}
    row = {'id': 'SIM-WAVE', 'site_id': 'SIM-SITE-0', 'site_ids': ['SIM-SITE-0'],
           'owner_id': 'ui-admin', 'name': 'SIMULATOR review wave', 'state': stage, 'digest': 'a' * 64,
           'created_at': datetime.now(timezone.utc).isoformat(), 'targets': [
               {'device_id': 'SIM-DEVICE-0', 'intent': 'SET_MAX_CHARGE_CURRENT',
                'status': 'READY', 'plan': plan, 'reason': None}]}

    def workbench(route):
        response = route.fetch()
        body = response.json()
        body['rollout'] = [row]
        route.fulfill(response=response, json=body)

    page.route('**/api/workbench', workbench)
    login(page, origin, 'ui-admin')
    page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
    page.goto(origin + '/#operations/rollouts')
    page.get_by_role('row').filter(has_text=row['name']).get_by_role(
        'button', name='Xem chi tiết' if language == 'vi' else 'View details', exact=True).click()
    dialog = page.locator('#dialog')
    expect(dialog).to_be_visible()
    return row, dialog


@pytest.mark.parametrize('language,width', [('vi',390),('en',1440)])
def test_wave_review_has_shared_labels_and_masks_unknown_reason(browser_page, language, width):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})
    row, dialog = install(page, origin, language)
    expect(dialog).to_contain_text('Đã xem trước' if language == 'vi' else 'Previewed')
    expect(dialog.locator('.command-review-diff table')).to_contain_text('Reviewed limit (A)')
    expect(dialog.locator('.command-review-diff table')).to_contain_text('false')
    expect(dialog.locator('.command-review-diff table')).to_contain_text('0')
    expect(dialog.locator('.command-review-diff table')).not_to_contain_text('PRIVATE_NATIVE_FIELD')
    expect(dialog.locator('.command-review-diff details pre')).not_to_be_visible()
    row['state'] = 'PRIVATE_WAVE_STATE'
    row['targets'][0].update(status='PRIVATE_TARGET_STATE', reason='api_key=PRIVATE_VENDOR_REASON')
    dialog.get_by_role('button', name='Cập nhật kết quả' if language == 'vi' else 'Refresh results', exact=True).click()
    expect(dialog).to_contain_text('Chưa xác minh' if language == 'vi' else 'Unverified')
    for secret in ['PRIVATE_WAVE_STATE', 'PRIVATE_TARGET_STATE', 'PRIVATE_VENDOR_REASON', 'api_key=']:
        expect(dialog).not_to_contain_text(secret)
    target = dialog.get_by_role('listitem')
    expect(target).to_have_count(1)
    reason = target.locator('.rollout-review-reason')
    expect(reason.locator('p')).not_to_be_visible()
    reason.locator('summary').click()
    expect(reason.locator('p')).to_be_visible()
    assert reason.locator('p').bounding_box()['width'] >= 235
    assert target.bounding_box()['width'] <= dialog.bounding_box()['width']
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert page.request.get(origin + '/api/commands').json() == []


def test_wave_preview_expires_without_http_and_cleans_up_timer(browser_page):
    page, origin = browser_page
    expiry = (datetime.now(timezone.utc) + timedelta(minutes=1)).isoformat()
    _, dialog = install(page, origin, expiry=expiry)
    page.clock.install()
    confirm = dialog.get_by_role('button', name='Send canary', exact=True)
    check = dialog.get_by_role('checkbox')
    expect(confirm).to_be_disabled()
    check.check()
    expect(confirm).to_be_enabled()
    posts = []
    page.on('request', lambda r: posts.append(r.url) if r.method == 'POST' else None)
    page.clock.fast_forward(61000)
    expect(confirm).to_be_disabled()
    expect(check).to_be_disabled()
    expect(check).not_to_be_checked()
    expect(dialog).to_contain_text('The preview has expired')
    assert not posts
    page.keyboard.press('Escape')
    expect(page.locator('solar-plan-deadline')).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('expiry', ['bad', '2026-10-26T11:00:00', '2000-01-01T00:00:00Z'])
def test_bad_expiry_never_enables_wave_confirm(browser_page, expiry):
    page, origin = browser_page
    _, dialog = install(page, origin, expiry=expiry)
    expect(dialog.get_by_role('button', name='Send canary', exact=True)).to_be_disabled()
    expect(dialog.get_by_role('checkbox')).to_be_disabled()
    expect(dialog).to_contain_text('The preview has expired')


@pytest.mark.parametrize('language,width', [('vi', 390), ('en', 1440)])
@pytest.mark.parametrize('stage', ['PREVIEWED', 'CANARY_VERIFIED'])
def test_readonly_wave_keeps_preview_and_blocks_both_release_stages(browser_page, language, width, stage):
    page, origin = browser_page
    page.set_viewport_size({'width': width, 'height': 1000})

    def readonly(route):
        response = route.fetch()
        body = response.json()
        body['writes_enabled'] = False
        route.fulfill(response=response, json=body)

    page.route('**/api/me', readonly)
    _, dialog = install(page, origin, language, stage=stage)
    vi = language == 'vi'
    name = ('Gửi tới thiết bị đầu tiên' if vi else 'Send canary') if stage == 'PREVIEWED' else (
        'Triển khai phần còn lại' if vi else 'Release remaining targets')
    confirm = dialog.get_by_role('button', name=name, exact=True)
    expect(dialog.locator('.control-readonly-state')).to_have_text(
        'Chỉ xem trước · gửi lệnh đang tắt' if vi else 'Preview only · sending is disabled')
    expect(dialog.get_by_role('button', name='Đọc hiện tại & xem trước' if vi else
                              'Read current settings & preview', exact=True)).to_be_enabled()
    dialog.get_by_role('checkbox').check()
    expect(confirm).to_be_disabled()
    page.clock.install()
    page.clock.run_for(1100)
    expect(confirm).to_be_disabled()
    posts = []
    page.route('**/api/rollouts/SIM-WAVE/confirm', lambda route: (
        posts.append(route.request.post_data_json), route.fulfill(status=409, json={'error': 'SIMULATOR_UNEXPECTED_SEND'})))
    confirm.evaluate('button=>{button.disabled=false;button.click()}')
    expect(dialog.locator('.control-readonly-state')).to_be_visible()
    assert not posts
    assert page.request.get(origin + '/api/commands').json() == []


@pytest.mark.parametrize('leave', ['close', 'route'])
def test_obsolete_wave_response_never_reopens_dialog(browser_page, leave):
    page, origin = browser_page
    row, dialog = install(page, origin, stage='DRAFT')
    held = []
    page.route('**/api/rollouts/SIM-WAVE/preview', lambda route: held.append(route))
    dialog.get_by_role('button', name='Read current settings & preview', exact=True).click()
    expect(page.locator('#dialog button[disabled]')).not_to_have_count(0)
    assert len(held) == 1
    if leave == 'close':
        page.keyboard.press('Escape')
    else:
        page.goto(origin + '/#devices/main')
        expect(page.locator('.device-workspace-container')).to_be_visible()
    result = deepcopy(row)
    result['state'] = 'PREVIEWED'
    held[0].fulfill(json=result)
    if leave == 'route':
        expect(page.locator('#content')).to_contain_text('Devices')
        # Existing dialog remains an old view until closed; it must not become
        # the returned preview or mutate the new workspace.
        expect(dialog).not_to_contain_text('Previewed')
        page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    assert page.request.get(origin + '/api/commands').json() == []
