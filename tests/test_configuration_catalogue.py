"""Isolated public-client catalogue contracts; no live account or hardware."""

import asyncio
import json

import httpx
import pytest
from pydantic import ValidationError
from test_configuration_inspection import discovered, menu
from test_device_charts import setup_reader
from test_goodwe_plus import envelope, reply
from test_workspaces import local as local
from test_workspaces import login

from solar_fleet.adapters.goodwe_settings import CACHE, KINDS, MENU
from solar_fleet.adapters.goodwe_settings_catalogue import RELATED, TABS
from solar_fleet.configuration_inspection import (
    ConfigurationCatalogue,
    ConfigurationCatalogueEntry,
    ConfigurationCategory,
)
from solar_fleet.domain import VendorError


def transport(calls, *, identity=None, tabs=None, fail=None, menus=None):
    def handle(req):
        calls.append(req)
        if req.url.path == RELATED:
            assert json.loads(req.content) == {'sn': 'fixture-inverter', 'menuCode': 0}
            return envelope(identity if identity is not None else {'sn': 'fixture-inverter'})
        if req.url.path == TABS:
            assert json.loads(req.content) == {'sn': 'fixture-inverter', 'menuCode': 0}
            return envelope(tabs if tabs is not None else [
                {'menuId': '701', 'visible': 0, 'funcKey': 'general_functions'},
                {'menuId': '702', 'visible': 0, 'funcKey': 'work_mode'},
                {'menuId': '703', 'visible': 0, 'funcKey': 'token=SECRET_CANARY'},
                {'menuId': '704', 'visible': 1, 'funcKey': 'hidden'},
                {'menuId': '705', 'visible': 0, 'funcKey': 'quick_access'},
            ])
        if req.url.path == MENU:
            body = json.loads(req.content)
            assert set(body) == {'sn', 'menuId', 'menuCode'} and body['menuCode'] == 0
            if body['menuId'] == '702' and fail:
                return envelope({}, fail)
            return envelope(menus.get(body['menuId'], menu()) if menus is not None else menu())
        assert req.url.path != CACHE
        return reply(req)
    return handle


@pytest.mark.asyncio
async def test_catalogue_scoped_identity_visibility_dynamic_menus_no_values_or_writes():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls))) as client:
        adapter = await discovered(client)
        result = await adapter.configuration_catalogue('fixture-inverter')
        assert [c.kind for c in result.categories] == ['general', 'work_mode', 'other']
        assert [c.parameter_count for c in result.categories] == [5, 5, 5]
        for category in result.categories:
            assert [entry.number for entry in category.entries] == [1, 2, 3, 4, 5]
            assert [entry.kind for entry in category.entries] == [
                'charge_start', 'charge_stop', 'charge_end_soc', 'charge_power', 'other']
            assert {entry.state for entry in category.entries} == {'listed'}
        assert result.source == 'VENDOR_CATALOGUE' and not result.control_eligible
        assert result.source_timestamp is None
        assert all(token not in result.model_dump_json() for token in ('SECRET_CANARY', 'menuId', 'address', '701'))
        assert adapter.settings_read_permit is None
        before = len(calls)
        for path in (RELATED, TABS, MENU, CACHE):
            with pytest.raises(VendorError, match='read_endpoint_not_allowed'):
                await adapter.read(path, body={'sn': 'fixture-inverter', 'menuCode': 0})
        for serial in ('foreign', 'fixture-logger'):
            with pytest.raises(VendorError):
                await adapter.configuration_catalogue(serial)
        assert len(calls) == before


@pytest.mark.asyncio
@pytest.mark.parametrize('identity', [{'sn': 'foreign'}, {'sn': 'fixture-logger'}, {'sn': ''}])
async def test_remote_identity_never_followed_or_guessed(identity):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls, identity=identity))) as client:
        adapter = await discovered(client)
        result = await adapter.configuration_catalogue('fixture-inverter')
        assert result.reason == 'remote_identity_unverified' and not result.categories
        assert not any(r.url.path in (TABS, MENU, CACHE) for r in calls)


@pytest.mark.asyncio
@pytest.mark.parametrize('tabs', [{}, [None], [{'menuId': '1', 'visible': 0}] * 25,
    [{'menuId': '1', 'visible': 0}] * 2, [{'menuId': '../escape', 'visible': 0}]])
async def test_invalid_catalogue_rejected_before_menu_requests(tabs):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls, tabs=tabs))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError):
            await adapter.configuration_catalogue('fixture-inverter')
        assert not any(r.url.path in (MENU, CACHE) for r in calls)
        assert adapter.settings_read_permit is None


@pytest.mark.asyncio
@pytest.mark.parametrize('code,last', [('denied', 'read'), ('GY0429', 'unavailable')])
async def test_partial_catalogue_no_retry_and_stop_on_rate_limit(code, last):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls, fail=code))) as client:
        adapter = await discovered(client)
        result = await adapter.configuration_catalogue('fixture-inverter')
        assert result.reason == 'partial_read'
        assert result.categories[0].parameter_count == 5
        assert result.categories[1].state == 'unavailable' and result.categories[1].parameter_count is None
        assert result.categories[1].entries is None
        assert result.categories[2].state == last
        assert len([r for r in calls if r.url.path == MENU]) == (3 if code == 'denied' else 2)
        assert adapter.settings_read_permit is None


@pytest.mark.asyncio
async def test_route_changed_after_resolution_stops_before_tab_discovery():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def change(path, **kwargs):
            value = await original(path, **kwargs)
            if path == RELATED:
                adapter.device_routes['fixture-inverter'] = ('foreign', 'INVERTER')
            return value
        adapter.read = change
        with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
            await adapter.configuration_catalogue('fixture-inverter')
        assert not any(r.url.path == TABS for r in calls)


@pytest.mark.asyncio
async def test_unverified_category_names_and_visibility_are_not_guessed():
    calls = []
    tabs = [
        {'menuId': '1', 'visible': 0, 'funcKey': 'battery_setting'},
        {'menuId': '2', 'visible': False, 'funcKey': 'general_functions'},
        {'menuId': '3', 'visible': '0', 'funcKey': 'general_functions'},
        {'menuId': '4', 'funcKey': 'general_functions'},
    ]
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls, tabs=tabs))) as client:
        adapter = await discovered(client)
        result = await adapter.configuration_catalogue('fixture-inverter')
        assert [category.kind for category in result.categories] == ['other']
        assert len([r for r in calls if r.url.path == MENU]) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize('failure', ['cancelled', 'integrity'])
async def test_aborted_read_clears_permit_and_never_returns_partial_success(failure):
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def fail(path, **kwargs):
            if path == MENU and kwargs['body']['menuId'] == '702':
                if failure == 'cancelled':
                    raise asyncio.CancelledError()
                raise VendorError('vendor_device_identity_invalid')
            return await original(path, **kwargs)
        adapter.read = fail
        with pytest.raises(asyncio.CancelledError if failure == 'cancelled' else VendorError):
            await adapter.configuration_catalogue('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert not adapter.settings_inspection_lock.locked()
        assert len([r for r in calls if r.url.path == MENU]) == 1


def test_catalogue_api_auth_csrf_scope_and_no_command(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial):
        return ConfigurationCatalogue(serial=serial, categories=[ConfigurationCategory(number=1, parameter_count=0)])
    adapter.configuration_catalogue = read
    path = '/api/devices/sim-device/configuration-catalogue'
    assert c.post(path, json={}).status_code in (401, 403)
    h = login(local, 'viewer')
    assert c.post(path, json={}).status_code == 403
    response = c.post(path, json={}, headers=h)
    assert response.status_code == 200 and response.json()['available'] is True
    assert 'serial' not in response.json() and response.json()['control_eligible'] is False
    assert response.json()['categories'][0]['entries'] is None
    assert c.post(path, json={}, headers=login(local, 'other')).status_code in (403, 404)
    assert not ctl.store.commands()


@pytest.mark.parametrize('mutation', ['identity', 'eligibility', 'binding', 'session', 'adapter',
    'entry_count', 'entry_duplicate', 'entry_state', 'entry_private'])
def test_catalogue_api_revalidates_result_and_read_context(local, monkeypatch, mutation):
    c, ctl, adapter, binding = setup_reader(local, monkeypatch)
    async def read(serial):
        if mutation == 'binding':
            ctl.store.put('binding', binding, {**ctl.store.get('binding', binding), 'telemetry_enabled': False})
        if mutation == 'session':
            ctl.store.db.execute('DELETE FROM sessions')
        if mutation == 'adapter':
            ctl.adapters.clear()
        category = ConfigurationCategory(number=1, parameter_count=1,
            entries=[ConfigurationCatalogueEntry(number=1, kind='charge_start')])
        if mutation == 'entry_count':
            category = category.model_copy(update={'parameter_count': 2})
        if mutation == 'entry_duplicate':
            category = category.model_copy(update={'parameter_count': 2, 'entries': category.entries * 2})
        if mutation in ('entry_state', 'entry_private'):
            fields = {'state': 'applied'} if mutation == 'entry_state' else {'kind': 'PRIVATE_CANARY'}
            category = category.model_copy(update={'entries': [category.entries[0].model_copy(update=fields)]})
        value = ConfigurationCatalogue(serial='foreign' if mutation == 'identity' else serial)
        if mutation.startswith('entry_'):
            # Deliberately bypass validation: the HTTP boundary must revalidate
            # nested model instances, not trust a model_copy from an adapter.
            return value.model_copy(update={'categories': [category]})
        return value.model_copy(update={'control_eligible': True}) if mutation == 'eligibility' else value
    adapter.configuration_catalogue = read
    response = c.post('/api/devices/sim-device/configuration-catalogue', json={}, headers=login(local))
    assert response.status_code in (401, 409)
    assert 'PRIVATE_CANARY' not in response.text
    assert not ctl.store.commands()


def test_legacy_counts_are_distinct_from_explicit_empty_entries():
    legacy = ConfigurationCategory(number=1, parameter_count=7)
    assert legacy.entries is None and 'entries' not in legacy.model_fields_set
    assert ConfigurationCategory.model_validate(legacy.model_dump()).entries is None
    zero_without_details = ConfigurationCategory(number=2, parameter_count=0)
    explicit_empty = ConfigurationCategory(number=3, parameter_count=0, entries=[])
    assert zero_without_details.entries is None
    assert explicit_empty.entries == [] and 'entries' in explicit_empty.model_fields_set
    unavailable = ConfigurationCategory(number=4, state='unavailable', reason='request_rejected')
    assert unavailable.entries is None
    # Count-only legacy categories can still use all 24 slots; absence is not
    # interpreted as a full list, a zero count or a new global detail budget.
    catalogue = ConfigurationCatalogue(serial='fixture', categories=[
        ConfigurationCategory(number=n, parameter_count=200) for n in range(1, 25)])
    assert all(category.entries is None for category in catalogue.categories)


@pytest.mark.parametrize('data', [
    {'number': 1, 'parameter_count': 1, 'entries': []},
    {'number': 1, 'parameter_count': 0, 'entries': [{'number': 1}]},
    {'number': 1, 'parameter_count': 2, 'entries': [{'number': 1}, {'number': 1}]},
    {'number': 1, 'parameter_count': 201, 'entries': [{'number': n} for n in range(1, 202)]},
    {'number': 1, 'parameter_count': 0, 'entries': {}},
    {'number': 1, 'state': 'unavailable', 'reason': 'backoff', 'entries': []},
    {'number': 1, 'state': 'unavailable', 'reason': 'backoff', 'entries': [{'number': 1}]},
])
def test_category_rejects_inconsistent_duplicate_or_unbounded_entries(data):
    with pytest.raises(ValidationError):
        ConfigurationCategory.model_validate(data)


@pytest.mark.parametrize('data', [
    {'number': 0}, {'number': 201}, {'number': True}, {'number': '1'},
    {'number': 1, 'kind': 'battery_model'}, {'number': 1, 'kind': 'work_mode'},
    {'number': 1, 'state': 'reported'}, {'number': 1, 'state': 'applied'},
    {'number': 1, 'functionKey': 'PRIVATE_CANARY'},
    {'number': 1, 'address': 'PRIVATE_CANARY'},
    {'number': 1, 'alias': 'PRIVATE_CANARY'},
    {'number': 1, 'range': '[0,100]'}, {'number': 1, 'value': 50},
    {'number': 1, 'control_eligible': True},
])
def test_entries_cannot_carry_native_data_values_or_unreviewed_semantics(data):
    with pytest.raises(ValidationError):
        ConfigurationCatalogueEntry.model_validate(data)


@pytest.mark.parametrize('flag', [True, 0, 1, 'false', None])
def test_catalogue_never_coerces_control_authority(flag):
    with pytest.raises(ValidationError):
        ConfigurationCatalogue(serial='fixture', control_eligible=flag)


def test_bounded_entries_preserve_distinct_ordinals_and_category_scope():
    entries = [ConfigurationCatalogueEntry(number=n) for n in range(1, 201)]
    category = ConfigurationCategory(number=1, parameter_count=200, entries=entries)
    assert [entry.number for entry in category.entries] == list(range(1, 201))
    # Ordinals belong to a category, so repeated ordinal 1 in another category
    # is valid. Duplicate categories and an oversized combined list are not.
    categories = [category.model_copy(update={'number': n}) for n in range(1, 7)]
    result = ConfigurationCatalogue(serial='fixture', categories=categories)
    assert sum(len(row.entries) for row in result.categories) == 1200
    with pytest.raises(ValidationError):
        ConfigurationCatalogue(serial='fixture', categories=categories + [
            category.model_copy(update={'number': 7})])
    with pytest.raises(ValidationError):
        ConfigurationCatalogue(serial='fixture', categories=[category, category])
    # Revalidation also applies if an adapter hands over an already-built model.
    invalid = entries[0].model_copy(update={'state': 'applied'})
    with pytest.raises(ValidationError):
        ConfigurationCategory(number=1, parameter_count=1, entries=[invalid])


@pytest.mark.asyncio
async def test_nested_rows_project_only_reviewed_names_with_no_additional_requests():
    rows = [dict(translateKey=key, functionKey='PRIVATE_CANARY', id='9988',
        address='7711', alias='PRIVATE_CANARY', range='PRIVATE_CANARY', value='PRIVATE_CANARY')
        for key in KINDS]
    # Related functions are separate presentation rows even if a vendor reused
    # an ID. That ID is neither projected nor used as a control identity.
    rows[0]['relationFuncs'] = [{'translateKey': 'end_charge_soc', 'id': '9988',
        'bitAddress': 'PRIVATE_CANARY'}]
    rows += [
        {'translateKey': 'PRIVATE_CANARY', 'alias': 'PRIVATE_CANARY'},
        {'translateKey': ['PRIVATE_CANARY']},
        {'functionKey': 'immediate_charge'},
    ]
    data = {'functionMenus': {'alias': 'PRIVATE_CANARY', 'children': [
        {'children': [{'functions': rows}]}]}}
    tabs = [{'menuId': '701', 'visible': 0, 'funcKey': 'general_functions'}]
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(
            transport(calls, tabs=tabs, menus={'701': data}))) as client:
        adapter = await discovered(client)
        before = len(calls)
        result = await adapter.configuration_catalogue('fixture-inverter')
    entries = result.categories[0].entries
    assert [entry.kind for entry in entries] == [
        'charge_start', 'charge_end_soc', 'charge_stop', 'charge_end_soc', 'charge_power',
        'charge_soc_upper', 'ongrid_soc_lower', 'offgrid_soc_lower', 'other', 'other', 'other']
    assert [entry.number for entry in entries] == list(range(1, 12))
    assert result.categories[0].parameter_count == 11
    assert all(set(entry.model_dump()) == {'number', 'kind', 'state'} for entry in entries)
    assert all(entry.state == 'listed' for entry in entries)
    assert not result.control_eligible and result.source_timestamp is None
    assert not any(token in result.model_dump_json() for token in (
        'PRIVATE_CANARY', '9988', '7711', 'translateKey', 'functionKey', 'address', 'alias', 'range', 'value'))
    assert [request.url.path for request in calls[before:]] == [RELATED, TABS, MENU]
    assert adapter.settings_read_permit is None


@pytest.mark.asyncio
async def test_empty_native_menu_is_an_explicit_empty_list_not_missing_details():
    calls = []
    tabs = [{'menuId': '701', 'visible': 0, 'funcKey': 'general_functions'}]
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls, tabs=tabs,
            menus={'701': {'functionMenus': {}}}))) as client:
        adapter = await discovered(client)
        result = await adapter.configuration_catalogue('fixture-inverter')
    category = result.categories[0]
    assert category.parameter_count == 0 and category.entries == []
    assert category.state == 'read' and category.reason is None


@pytest.mark.asyncio
@pytest.mark.parametrize('groups,per_group', [(1, 201), (7, 200)])
async def test_native_function_limits_do_not_return_partial_or_add_calls(groups, per_group):
    calls = []
    tabs = [{'menuId': str(n), 'visible': 0} for n in range(1, groups + 1)]
    menus = {str(n): {'functionMenus': {'functions': [{} for _ in range(per_group)]}}
             for n in range(1, groups + 1)}
    async with httpx.AsyncClient(transport=httpx.MockTransport(
            transport(calls, tabs=tabs, menus=menus))) as client:
        adapter = await discovered(client)
        with pytest.raises(VendorError, match='vendor_invalid_configuration_inspection'):
            await adapter.configuration_catalogue('fixture-inverter')
        assert adapter.settings_read_permit is None
    assert len([request for request in calls if request.url.path == MENU]) == groups
    assert not any(request.url.path == CACHE or 'setDevice' in request.url.path for request in calls)


@pytest.mark.asyncio
async def test_route_changed_after_function_read_cannot_return_projected_entries():
    calls = []
    async with httpx.AsyncClient(transport=httpx.MockTransport(transport(calls))) as client:
        adapter = await discovered(client)
        original = adapter.read
        async def change(path, **kwargs):
            value = await original(path, **kwargs)
            if path == MENU:
                adapter.device_routes['fixture-inverter'] = ('foreign', 'INVERTER')
            return value
        adapter.read = change
        with pytest.raises(VendorError, match='vendor_device_identity_invalid'):
            await adapter.configuration_catalogue('fixture-inverter')
        assert adapter.settings_read_permit is None
        assert len([request for request in calls if request.url.path == MENU]) == 1


def test_catalogue_api_returns_semantic_entries_for_viewer_without_command(local, monkeypatch):
    c, ctl, adapter, _ = setup_reader(local, monkeypatch)
    async def read(serial):
        return ConfigurationCatalogue(serial=serial, categories=[ConfigurationCategory(
            number=1, kind='general', parameter_count=2, entries=[
                ConfigurationCatalogueEntry(number=1, kind='charge_start'),
                ConfigurationCatalogueEntry(number=2)])])
    adapter.configuration_catalogue = read
    response = c.post('/api/devices/sim-device/configuration-catalogue', json={}, headers=login(local, 'viewer'))
    assert response.status_code == 200
    data = response.json()
    assert data['categories'][0]['entries'] == [
        {'number': 1, 'kind': 'charge_start', 'state': 'listed'},
        {'number': 2, 'kind': 'other', 'state': 'listed'}]
    assert 'serial' not in data and data['control_eligible'] is False
    assert data['source_timestamp'] is None and not ctl.store.commands()
