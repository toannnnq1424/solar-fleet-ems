"""Sharing presentation uses isolated local fixtures, never a live account grant."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from conftest import login
from playwright.sync_api import expect


def fixture_shares(page):
    state = {'grants': [], 'mutations': [], 'failure': False}
    users = [{'id': 'operator-one'}, {'id': 'viewer-one'}]
    organizations = [{'id': 'org-one', 'name': 'Service team', 'member_ids': ['operator-one']}]

    def shares(route):
        request = route.request
        parts = request.url.split('/api/sites/', 1)[1].split('/')
        if state['failure']:
            route.fulfill(status=409, json={'error': 'PRIVATE_ACCESS_CANARY'})
            return
        if request.method == 'POST':
            state['mutations'].append({'method': 'POST', 'body': request.post_data_json,
                                       'csrf': request.headers.get('x-csrf-token')})
            grant = {**request.post_data_json, 'id': 'grant-one', 'created_at': datetime.now(UTC).isoformat(), 'revoked_at': None}
            state['grants'].append(grant)
            route.fulfill(json=grant)
        elif request.method == 'DELETE':
            state['mutations'].append({'method': 'DELETE', 'id': parts[-1],
                                       'csrf': request.headers.get('x-csrf-token')})
            state['grants'] = [g for g in state['grants'] if g['id'] != parts[-1]]
            route.fulfill(json={'revoked': True})
        else:
            route.fulfill(json={'site_id': parts[0], 'grants': state['grants'],
                                'recipients': {'users': users, 'organizations': organizations}})

    page.route('**/api/sites/*/shares**', shares)
    return state


@pytest.mark.parametrize('language,theme,width', [('en', 'light', 1440), ('vi', 'dark', 390)])
def test_shared_plant_access_form_expiry_and_revoke_are_explicit(browser_page, language, theme, width):
    page, origin = browser_page
    state = fixture_shares(page)
    login(page, origin, 'ui-admin')
    page.get_by_label('Language / Ngôn ngữ').select_option(language)
    page.set_viewport_size({'width': width, 'height': 1000})
    page.goto(origin + '/#plants/main')
    page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
    vi = language == 'vi'
    page.get_by_role('button', name='Chia sẻ' if vi else 'Share', exact=True).first.click()
    panel = page.locator('dialog.plant-sharing-panel')
    expect(panel).to_contain_text('Chưa có chia sẻ' if vi else 'No sharing yet')
    assert state['mutations'] == []
    panel.get_by_role('button', name='Thêm chia sẻ' if vi else 'Add sharing', exact=True).click()
    permission = panel.get_by_label('Quyền' if vi else 'Permission', exact=True)
    expect(permission).to_have_value('VIEW')
    panel.get_by_label('Chia sẻ với' if vi else 'Share with', exact=True).select_option('organization')
    panel.get_by_label('Người nhận' if vi else 'Recipient', exact=True).select_option('org-one')
    permission.select_option('CONTROL')
    panel.get_by_label('Thời hạn' if vi else 'Duration', exact=True).select_option('until')
    expires = panel.get_by_label('Ngày hết hạn' if vi else 'Expires on', exact=True)
    tomorrow = (datetime.now() + timedelta(days=1)).replace(second=0, microsecond=0)
    expires.fill(tomorrow.isoformat(timespec='minutes'))
    assert state['mutations'] == []
    assert panel.evaluate('p=>p.getBoundingClientRect().right<=innerWidth+1')
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    folder = Path('work/qa-gw57')
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f'sharing-{language}-{theme}-{width}.png'), full_page=True)
    panel.get_by_role('button', name='Lưu chia sẻ' if vi else 'Save sharing', exact=True).click()
    expect(panel.locator('.sharing-access-row')).to_have_count(1)
    grant = state['mutations'][0]
    assert grant['body']['recipient_type'] == 'organization' and grant['body']['recipient_id'] == 'org-one'
    assert grant['body']['permission'] == 'CONTROL' and grant['csrf']
    expected_expiry = page.evaluate('value=>new Date(value).toISOString()', tomorrow.isoformat(timespec='minutes'))
    assert grant['body']['expires_at'] == expected_expiry
    expect(panel.locator('.sharing-recipient')).to_contain_text('Service team')
    row = panel.locator('.sharing-access-row')
    row.get_by_role('button', name=('Thu hồi chia sẻ với ' if vi else 'Revoke access for ')+'Service team', exact=True).click()
    assert len(state['mutations']) == 1
    row.get_by_role('button', name='Hủy' if vi else 'Cancel', exact=True).click()
    assert len(state['mutations']) == 1
    row.get_by_role('button', name=('Thu hồi chia sẻ với ' if vi else 'Revoke access for ')+'Service team', exact=True).click()
    row.get_by_role('button', name='Thu hồi' if vi else 'Revoke', exact=True).click()
    expect(panel.locator('.sharing-access-row')).to_have_count(0)
    assert state['mutations'][1]['method'] == 'DELETE' and state['mutations'][1]['csrf']
    assert page.request.get(origin + '/api/commands').json() == []


def test_sharing_error_is_plain_and_stale_scope_cannot_create_access(browser_page):
    page, origin = browser_page
    state = fixture_shares(page)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#plants/main')
    state['failure'] = True
    page.get_by_role('button', name='Share', exact=True).first.click()
    panel = page.locator('dialog.plant-sharing-panel')
    expect(panel).to_contain_text('Could not load sharing')
    expect(panel.get_by_role('button', name='Add sharing', exact=True)).to_be_disabled()
    assert 'PRIVATE_ACCESS_CANARY' not in panel.inner_text()
    page.keyboard.press('Escape')
    state['failure'] = False
    page.get_by_role('button', name='Share', exact=True).first.click()
    panel.get_by_role('button', name='Add sharing', exact=True).click()
    panel.get_by_label('Recipient', exact=True).select_option('viewer-one')
    page.evaluate("location.hash='#overview/main'")
    expect(panel).to_have_count(0)
    assert state['mutations'] == []


def test_non_admin_has_no_access_management_actions(browser_page):
    page, origin = browser_page
    login(page, origin, 'ui-viewer')
    page.goto(origin + '/#plants/main')
    expect(page.get_by_role('button', name='Share', exact=True)).to_have_count(0)
    expect(page.get_by_role('button', name='Organizations', exact=True)).to_have_count(0)


def test_organization_membership_editor_uses_shared_mutations_and_no_commands(browser_page):
    page, origin = browser_page
    users = [{'id': 'operator-one'}, {'id': 'viewer-one'}]
    orgs = []
    mutations = []

    def handler(route):
        request = route.request
        path = request.url.split('/api/access/organizations', 1)[1]
        if request.method == 'GET':
            route.fulfill(json={'organizations': orgs, 'users': users})
            return
        assert request.headers.get('x-csrf-token')
        mutations.append([request.method, path, request.post_data_json if request.post_data else None])
        if not path:
            orgs.append({'id': 'org-one', 'name': request.post_data_json['name'], 'member_ids': []})
        elif request.method == 'POST':
            orgs[0]['member_ids'].append(request.post_data_json['user_id'])
        else:
            orgs[0]['member_ids'].remove(path.rsplit('/', 1)[-1])
        route.fulfill(json={'ok': True})

    page.route('**/api/access/organizations**', handler)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#plants/main')
    page.get_by_role('button', name='Organizations', exact=True).click()
    panel = page.locator('.plant-sharing-panel')
    panel.get_by_label('Organization name', exact=True).fill('Operations team')
    assert not mutations
    panel.get_by_role('button', name='Create organization', exact=True).click()
    panel.locator('.sharing-organization > summary').click()
    panel.get_by_label('User', exact=True).select_option('operator-one')
    panel.get_by_role('button', name='Add member', exact=True).click()
    panel.locator('.sharing-organization > summary').click()
    expect(panel.locator('.sharing-member')).to_contain_text('operator-one')
    panel.get_by_role('button', name='Remove member', exact=True).click()
    expect(panel.locator('.sharing-member')).to_have_count(0)
    assert mutations[-1][:2] == ['DELETE', '/org-one/members/operator-one']
    assert page.request.get(origin + '/api/commands').json() == []
