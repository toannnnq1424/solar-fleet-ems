"""One-time credential receipts survive a form-to-dialog transition.

Uses the owned in-memory backend only. The displayed token is replaced with an
invalid sample so no generated credential is written to screenshots or logs.
"""

import pytest
from conftest import login
from playwright.sync_api import expect


@pytest.mark.parametrize('kind', ['access-keys', 'agents'])
def test_one_time_receipt_remains_visible_after_successful_create(browser_page, kind):
    page, origin = browser_page
    login(page, origin, 'ui-admin')
    sample = 'SIMULATOR-NOT-A-CREDENTIAL'

    def issue(route):
        response = route.fetch()
        body = response.json()
        body['token'] = sample
        route.fulfill(response=response, json=body)

    page.route('**/api/' + kind, issue)
    page.goto(origin + ('/#settings/main/connections' if kind == 'access-keys' else '/#settings/agents'))
    page.get_by_role('button', name='+ Create API key' if kind == 'access-keys' else '+ Enroll Local Agent', exact=True).click()
    dialog = page.locator('#dialog')
    dialog.get_by_label('Key name' if kind == 'access-keys' else 'Name', exact=True).fill('SIMULATOR receipt review')
    dialog.locator('input[type=checkbox]').first.check()
    with page.expect_response(lambda r: r.url.endswith('/api/' + kind) and r.request.method == 'POST') as created:
        dialog.get_by_role('button', name='Create API key' if kind == 'access-keys' else 'Save', exact=True).click()
    assert created.value.status == 201
    receipt = dialog.get_by_label('API key' if kind == 'access-keys' else 'Token', exact=True)
    expect(receipt).to_have_value(sample)
    # Rendering/theme work must not clear the single available copy.
    page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
    expect(receipt).to_have_value(sample)
    expect(dialog).to_be_visible()
    page.keyboard.press('Escape')
    expect(dialog).not_to_be_visible()
    expect(dialog.locator('textarea')).to_have_count(0)
    assert page.request.get(origin + '/api/commands').json() == []
