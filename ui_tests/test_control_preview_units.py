"""Shared preview captions never infer readback units from a different key."""

from datetime import datetime, timedelta, timezone

import pytest
from conftest import login, select_control_function
from playwright.sync_api import expect


@pytest.mark.parametrize('same_key', [True, False])
def test_preview_uses_plan_schema_only_for_exact_readback_key(browser_page, same_key):
    page, origin = browser_page

    def state(route):
        response = route.fetch()
        body = response.json()
        body['control_implementation'] = 'complete'
        route.fulfill(response=response, json=body)

    def preview(route):
        body = route.request.post_data_json
        key = 'value' if same_key else 'NATIVE_READBACK_99'
        route.fulfill(json={'id': 'SIMULATOR-PREVIEW', 'digest': 'SIMULATOR',
            'intent': body['intent'], 'parameters': body['parameters'],
            'previous': {key: False}, 'expected': {key: 0}, 'risks': [],
            'capability': {'constraints': {'value': {'unit': 'mA', 'json_schema': {'title': 'Reviewed limit'}}}},
            'expires_at': (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()})

    page.route('**/api/control/device-state/*', state)
    page.route('**/api/plans', preview)
    login(page, origin, 'ui-admin')
    page.goto(origin + '/#operations/main/control')
    select_control_function(page, 'SET_MAX_CHARGE_CURRENT')
    page.get_by_role('button', name='Preview change', exact=True).click()
    dialog = page.locator('#dialog')
    dialog.get_by_label('New value (A)', exact=True).fill('0')
    dialog.get_by_role('button', name='Validate & preview', exact=True).click()
    table = dialog.locator('table')
    expect(table).to_be_visible()
    expect(table).to_contain_text('Reviewed limit (mA)' if same_key else 'Readback parameter 1')
    expect(table).to_contain_text('false')
    expect(table.get_by_role('cell', name='0', exact=True)).to_have_count(1)
    expect(table).not_to_contain_text('NATIVE_READBACK_99')
    if not same_key:
        expect(table).not_to_contain_text('mA')
        expect(table).not_to_contain_text('(A)')
    expect(dialog.get_by_role('button', name='Confirm and send', exact=True)).to_be_disabled()
    assert page.request.get(origin + '/api/commands').json() == []
