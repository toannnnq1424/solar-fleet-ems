import assert from 'node:assert/strict';
import test from 'node:test';

// These modules register browser event handlers at import time. The read
// coordinator itself takes an API callback and needs no DOM or runtime.
globalThis.localStorage = {getItem: () => null};
globalThis.document = {addEventListener() {}, documentElement: {}};
globalThis.window = {addEventListener() {}};
globalThis.MutationObserver = class { observe() {} };
globalThis.HTMLElement = class {};
globalThis.customElements = {get: () => true};
const {readPlantAlarmPages} = await import('../src/solar_fleet/static/vendor-alarm-history.js');

const site = 'plant';
const ids = ['first', 'second', 'third', 'fourth'];
const query = {start_day: '2026-10-01', end_day: '2026-10-07', status: 'all'};
const jobs = ids.map(id => [id, 1]);
const scope = devices => ({site_id: site, site_revision: 1, devices});
const validScope = scope(Object.fromEntries(ids.map(id => [id, 1])));
const page = (id, body) => ({
  device_id: id, available: true, source: 'VENDOR_ALARM_HISTORY',
  control_eligible: false, source_timestamp: null, query: body, page_size: 15,
  total: 0, entries: [],
});

function apiFixture(handler, scopes = [validScope, validScope]) {
  const calls = [];
  return [async (path, body) => {
    if (path.startsWith('/incidents/vendor-alarm-scope?')) {
      const params = new URLSearchParams(path.split('?')[1]);
      assert.equal(params.get('site_id'), site);
      assert.deepEqual(params.getAll('device_id'), ids);
      assert.equal(body, undefined);
      calls.push('scope');
      return scopes.shift();
    }
    const match = /^\/devices\/([a-z]+)\/vendor-alarm-history$/.exec(path);
    assert.ok(match, path);
    const id = match[1];
    assert.deepEqual(body, {...query, page: body.page});
    calls.push(id);
    return handler(id, body);
  }, calls];
}

test('partial reads preserve an empty success and stop at the shared budget', async () => {
  const [api, calls] = apiFixture((id, body) => {
    if (id === 'second') return {device_id: id, available: false, reason: 'adapter_feature_not_implemented'};
    if (id === 'third') throw Object.assign(new Error(), {code: 'local_rate_budget_exhausted'});
    return page(id, body);
  });
  const results = await readPlantAlarmPages(api, site, ids, jobs, query, () => true, new Map());
  assert.deepEqual(calls, ['scope', 'first', 'second', 'third', 'scope']);
  assert.deepEqual([...results.values()].map(item => item.status), ['read', 'unsupported', 'quota', 'paused']);
  assert.deepEqual(results.get('first').result.entries, []);
});

test('a selective page read keeps other pages and rejects a changed revision or identity', async () => {
  const [api, calls] = apiFixture((id, body) => page(id === 'third' ? 'foreign' : id, body),
    [validScope, scope({first: 1, second: 2, third: 1, fourth: 1})]);
  const previous = new Map([
    ['first', {status: 'read', page: 1, revision: 1, site: 1}],
    ['second', {status: 'read', page: 1, revision: 1, site: 1}],
  ]);
  const results = await readPlantAlarmPages(api, site, ids, [['third', 2]], query, () => true, previous);
  assert.deepEqual(calls, ['scope', 'third', 'scope']);
  assert.equal(results.get('first'), previous.get('first'));
  assert.deepEqual(results.get('second'), {status: 'changed', page: 1});
  assert.equal(results.get('third').status, 'failed');
  assert.equal(results.get('third').page, 2);
  assert.equal(results.has('fourth'), false);
});

test('preflight excludes a moved device and postflight excludes an in-flight move', async () => {
  const [api, calls] = apiFixture(page, [scope({first: 1, second: 1, fourth: 1}),
    scope({second: 1, fourth: 1})]);
  const results = await readPlantAlarmPages(api, site, ids, jobs, query, () => true, new Map());
  assert.deepEqual(calls, ['scope', 'first', 'second', 'fourth', 'scope']);
  assert.equal(results.get('first').status, 'changed');
  assert.equal(results.get('third').status, 'changed');
  assert.equal(results.get('second').status, 'read');
});

test('a local denial or leaving the workspace stops further vendor calls', async () => {
  const [denied, deniedCalls] = apiFixture(() => { throw Object.assign(new Error(), {status: 403}); });
  await assert.rejects(readPlantAlarmPages(denied, site, ids, jobs, query, () => true, new Map()),
    {status: 403});
  assert.deepEqual(deniedCalls, ['scope', 'first']);

  let active = true;
  const [left, leftCalls] = apiFixture((id, body) => {
    active = false;
    return page(id, body);
  });
  assert.equal(await readPlantAlarmPages(left, site, ids, jobs, query, () => active, new Map()), null);
  assert.deepEqual(leftCalls, ['scope', 'first']);
});

test('one device losing site access does not discard the remaining authorized pages', async () => {
  const [api, calls] = apiFixture((id, body) => {
    if (id === 'first') throw Object.assign(new Error(), {status: 403, code: 'site_access_denied'});
    return page(id, body);
  }, [validScope, scope({second: 1, third: 1, fourth: 1})]);
  const results = await readPlantAlarmPages(api, site, ids, jobs, query, () => true, new Map());
  assert.deepEqual(calls, ['scope', ...ids, 'scope']);
  assert.equal(results.get('first').status, 'changed');
  assert.equal(results.get('second').status, 'read');
});
