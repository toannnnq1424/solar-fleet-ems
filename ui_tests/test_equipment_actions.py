"""Compact shared inventory actions; isolated accounts, no physical commands."""

from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('language,width,theme,view', [
    ('en', 1440, 'light', 'table'), ('vi', 390, 'dark', 'card'),
])
@pytest.mark.parametrize('task', ['parameters', 'profiles', 'health', 'control'])
def test_inventory_actions_are_compact_scoped_keyboard_accessible_and_read_only(
    browser_page, language, width, theme, view, task,
):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)
    page.set_viewport_size({'width': width, 'height': 1000})
    page.goto(origin + '/#devices/main')
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    vi = language == 'vi'
    source = page.request.get(origin + '/api/fleet/devices-overview').json()['devices']
    target = source[-1]  # Prove this is not an implicit first-device action.
    search = page.get_by_role('searchbox', name='Tìm thiết bị' if vi else 'Find equipment', exact=True)
    # The current shared input is text+search styling, not necessarily type=search.
    if not search.count():
        search = page.get_by_label('Tìm thiết bị' if vi else 'Find equipment', exact=True)
    search.fill(target['serial'])
    if view == 'card':
        page.get_by_role('button', name='Dạng thẻ' if vi else 'Cards', exact=True).click()
    actions = page.locator('.equipment-row-actions')
    expect(actions).to_have_count(1)
    expect(actions.get_by_role('button')).to_have_count(3)
    more = actions.locator('.equipment-more-actions')
    expect(more).to_have_attribute('aria-haspopup', 'dialog')
    requests = []
    page.on('request', lambda r: requests.append((r.method, r.url)))
    more.focus()
    more.press('Enter')
    dialog = page.get_by_role('dialog', name='Thao tác thiết bị' if vi else 'Equipment actions', exact=True)
    expect(dialog.locator('.equipment-action-grid button')).to_have_count(4)
    expect(dialog.locator('.equipment-action-grid .ui-icon')).to_have_count(4)
    expect(dialog).to_contain_text(target['serial'])
    assert not requests  # Opening the task chooser performs no network I/O.
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    if task == 'control':
        output = Path('work/qa-gw49')
        output.mkdir(parents=True, exist_ok=True)
        dialog.screenshot(path=str(output / f'inventory-actions-{language}-{view}.png'))
    page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    expect(more).to_be_focused()
    expect(search).to_have_value(target['serial'])
    more.click()
    labels = {
        'parameters': ('Thông số hãng', 'Device parameters', 'Thiết bị cần xem thông số', 'Equipment parameters to inspect'),
        'profiles': ('Kiểm tra kỹ thuật', 'Profiles / registers', 'Thiết bị', 'Equipment'),
        'health': ('Sức khỏe', 'Health', 'Thiết bị cần đánh giá', 'Equipment to assess'),
        'control': ('Điều khiển', 'Controls', 'Thiết bị điều khiển', 'Control device'),
    }
    caption_vi, caption_en, field_vi, field_en = labels[task]
    dialog.get_by_role('button', name=caption_vi if vi else caption_en, exact=True).click()
    expect(dialog).not_to_be_visible()
    if task == 'profiles':
        # The model workspace also preserves its existing exact target picker.
        context = page.get_by_label('Thiết bị đang kiểm tra' if vi else 'Equipment under inspection', exact=True)
        expect(context).to_have_value(target['id'])
        library = page.locator('.model-library')
        library.get_by_role('button', name='Soạn cấu hình Home Assistant' if vi else 'Prepare Home Assistant configuration', exact=True).click()
        library.get_by_role('button', name='Thêm cảm biến' if vi else 'Add sensor', exact=True).click()
        receiver = library.get_by_label('Thiết bị nhận dữ liệu' if vi else 'Receiving equipment', exact=True)
        expect(receiver.locator('option')).to_have_count(2)
        expect(receiver).to_have_value('')  # Context never silently selects a binding.
        receiver.select_option(target['id'])
        context.select_option('')
        expect(library.locator('.collection-binding')).to_have_count(0)
        library.get_by_role('button', name='Soạn cấu hình Home Assistant' if vi else 'Prepare Home Assistant configuration', exact=True).click()
        library.get_by_role('button', name='Thêm cảm biến' if vi else 'Add sensor', exact=True).click()
        expect(receiver.locator('option')).to_have_count(len(source) + 1)
    else:
        expect(page.get_by_label(field_vi if vi else field_en, exact=True)).to_have_value(target['id'])
    assert not [url for method, url in requests if method == 'POST' and
                any(part in url for part in ['/commands', '/plans', '/remote/set'])]
    assert page.request.get(origin + '/api/commands').json() == []
    assert page.locator('style').count() == 0 and page.locator('link[rel=stylesheet]').count() == 1


def test_leaving_model_inspection_discards_late_collection_download(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#devices/main')
    page.get_by_role('button', name='Technical inspection', exact=True).click()
    library = page.locator('.model-library')
    context = library.get_by_label('Equipment under inspection', exact=True)
    devices = page.request.get(origin + '/api/fleet/devices-overview').json()['devices']
    target = devices[-1]['id']
    context.select_option(target)
    library.get_by_role('button', name='Prepare Home Assistant configuration', exact=True).click()
    for label, value in [
        ('Registered collector ID', 'ui-fixture-collector'),
        ('Configuration reviewer', 'UI fixture'),
        ('Evidence or review reference', 'Isolated test only'),
        ('Local Home Assistant server address', 'http://127.0.0.1:8123'),
        ('Maximum observation age (seconds)', '30'),
    ]:
        library.get_by_label(label, exact=True).fill(value)
    library.get_by_role('button', name='Add sensor', exact=True).click()
    library.get_by_label('Home Assistant sensor ID', exact=True).fill('sensor.fixture_power')
    library.get_by_label('Receiving equipment', exact=True).select_option(target)
    library.get_by_label('Exact sensor unit (leave blank if absent)', exact=True).fill('kW')
    pending, downloads = [], []
    page.on('download', lambda d: downloads.append(d.suggested_filename))
    page.route('**/api/local-collection/home-assistant/validate', lambda r: pending.append(r))
    with page.expect_request('**/api/local-collection/home-assistant/validate') as request:
        library.get_by_role('button', name='Validate and download configuration', exact=True).click()
    assert request.value.post_data_json['bindings'][0]['device_id'] == target
    # The shared submit guard disables the current workspace. Browser navigation
    # can still leave it; a late response must not download obsolete setup.
    expect(context).to_be_disabled()
    page.goto(origin + '/#overview/main')
    expect(library).to_have_count(0)
    with page.expect_response('**/api/local-collection/home-assistant/validate') as response:
        pending[0].fulfill(json={'config': {'fixture': 'OBSOLETE_CONFIGURATION'}})
    response.value.finished()
    page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))')
    assert downloads == []
    assert page.request.get(origin + '/api/commands').json() == []
