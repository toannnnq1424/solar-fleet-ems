import assert from 'node:assert/strict';
import test from 'node:test';

// Exercise the real renderer with an isolated DOM/API double, never a browser,
// account, server or vendor connection.
class Element {
  constructor(tag, text = '', className = '') {
    this.tagName = tag;
    this.className = className;
    this.children = [];
    this.attributes = new Map();
    this.listeners = new Map();
    this.parentNode = null;
    this.hidden = this.disabled = false;
    this._text = text;
  }
  get isConnected() { return this.parentNode?.isConnected ?? !!this.mounted; }
  get childElementCount() { return this.children.length; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this._text = value; }
  setAttribute(name, value) { this.attributes.set(name, value); }
  addEventListener(name, callback) { this.listeners.set(name, callback); }
  append(...children) {
    for (const child of children) { child.parentNode = this; this.children.push(child); }
  }
  prepend(...children) {
    for (const child of children) child.parentNode = this;
    this.children.unshift(...children);
  }
  replaceChildren(...children) {
    for (const child of this.children) child.parentNode = null;
    this.children = []; this._text = ''; this.append(...children);
  }
}
globalThis.localStorage = {getItem: () => null, setItem() {}};
globalThis.document = {documentElement: {}, createElementNS: (_, tag) => new Element(tag)};
globalThis.location = {hash: '#reports'};
const {savedVendorReports} = await import('../src/solar_fleet/static/vendor-saved-reports.js');
const {setLanguage} = await import('../src/solar_fleet/static/i18n.js');

function findAll(node, predicate) {
  return [node, ...node.children.flatMap(child => findAll(child, predicate))].filter(predicate);
}
const report = (changes = {}) => ({name: 'Báo cáo · 日報', created_text: '2026-11-11 15:00:00',
  state: 'READY', download_url: 'https://reports.invalid/fixture.xlsx', ...changes});
const page = (number = 1, changes = {}) => ({device_id: 'inverter/1', available: true,
  page: number, has_more: false, reports: [report()], ...changes});
const regionalNumber = number => new Intl.NumberFormat().format(number);
const failed = (lang, number) => lang === 'vi' ? `Chưa đọc được trang ${regionalNumber(number)}. Hãy thử lại.` :
  `Could not read page ${regionalNumber(number)}. Try again.`;
const retained = (lang, number) => (lang === 'vi' ? ' Đang hiển thị trang ' : ' Showing page ') + regionalNumber(number) + '.';
const changed = lang => lang === 'vi' ? 'Phạm vi đã thay đổi. Hãy mở lại báo cáo.' :
  'The scope changed. Reopen reports.';

function fixture(lang) {
  setLanguage(lang);
  globalThis.location.hash = '#reports';
  const site = {id: 'plant', integration_id: 'connection', vendor_id: 'vendor-plant'};
  const device = {id: 'inverter/1', site_id: site.id, integration_id: site.integration_id,
    vendor_id: 'serial', type: 'INVERTER', metadata: {}};
  const state = {site: '', me: {user: {id: 'viewer', role: 'VIEWER', site_ids: ['plant']}}};
  let devices = [device], sites = [site];
  const calls = [];
  const e = (tag, text, cls) => new Element(tag, text, cls);
  const ui = {state, e, devices: () => devices, sites: () => sites,
    p: (text, cls) => e('p', text, cls),
    div: (cls, ...children) => { const node = e('div', '', cls); node.append(...children); return node; },
    api: (path, body) => new Promise((resolve, reject) => calls.push({path, body, resolve, reject})),
  };
  // Match the shell's button wrapper too: it unconditionally enables itself on
  // completion, so the saved-report renderer must own its scope-aware controls.
  ui.btn = (text, action, cls) => {
    const button = e('button', text, cls); button.type = 'button';
    button.onclick = async () => {
      button.disabled = true;
      try { await action(); } finally { button.disabled = false; }
    };
    return button;
  };
  const root = savedVendorReports(ui, site);
  const [read, previous, next] = findAll(root, node => node.tagName === 'button');
  const status = findAll(root, node => node.attributes.get('role') === 'status')[0];
  const list = findAll(root, node => node.className.includes('vendor-saved-report-list'))[0];
  const pagination = findAll(root, node => node.className === 'review-pagination')[0];
  root.mounted = true;
  return {ui, root, read, previous, next, status, list, pagination, calls, site, device, state,
    setDevices(value) { devices = value; }, setSites(value) { sites = value; },
    async finish(button, result) {
      const count = calls.length, pending = button.onclick();
      assert.equal(calls.length, count + 1);
      calls.at(-1).resolve(result);
      await pending;
    },
  };
}

for (const lang of ['vi', 'en']) {
  test(`${lang}: explicit reads preserve vendor dates, names and safe download behavior`, async () => {
    const f = fixture(lang);
    assert.equal(f.calls.length, 0);
    assert.equal(f.read.disabled, false);
    assert.equal(f.read.type, 'button');
    assert.equal(f.status.attributes.get('role'), 'status');
    assert.equal(f.read.textContent, lang === 'vi' ? 'Đọc báo cáo đã lưu' : 'Read saved reports');
    const longName = '🌞'.repeat(200);
    await f.finish(f.read, page(1, {reports: [report(), report({state: 'RECORDED', name: longName}),
      report({download_url: 'http://reports.invalid/report.xlsx'}),
      report({download_url: 'https://user:password@reports.invalid/report.xlsx'}),
      report({download_url: 'javascript:alert(1)'}), report({state: 'UNKNOWN'})]}));
    assert.deepEqual(f.calls[0].body, {page: 1});
    assert.equal(f.calls[0].path, '/devices/inverter%2F1/station-saved-reports');
    assert.equal(f.list.children.length, 6);
    const links = findAll(f.list, node => node.tagName === 'a');
    assert.equal(links.length, 1);
    assert.equal(links[0].href, report().download_url);
    assert.equal(links[0].rel, 'noopener noreferrer');
    assert.equal(links[0].target, '_blank');
    assert.equal(links[0].textContent, lang === 'vi' ? 'Tải XLSX' : 'Download XLSX');
    assert.ok(f.list.textContent.includes(report().name));
    assert.ok(f.list.textContent.includes(longName));
    const expectedDate = new Intl.DateTimeFormat(undefined,
      {dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC'}).format(new Date('2026-11-11T15:00:00Z'));
    assert.ok(f.list.textContent.includes((lang === 'vi' ? 'Tạo theo giờ hãng ' : 'Created in vendor time ') + expectedDate));
    assert.equal(f.pagination.hidden, true);
    f.setDevices([]);
    let prevented = false;
    links[0].listeners.get('click')({preventDefault: () => { prevented = true; }});
    assert.equal(prevented, true);
    assert.equal(f.list.childElementCount, 0);
  });

  test(`${lang}: rapid clicks serialize requests; retries keep the failed next or previous page`, async () => {
    const f = fixture(lang);
    const first = f.read.onclick();
    assert.equal(f.status.textContent, lang === 'vi' ? 'Đang đọc…' : 'Reading…');
    assert.ok(f.read.disabled && f.previous.disabled && f.next.disabled);
    await Promise.all([f.read.onclick(), f.previous.onclick(), f.next.onclick()]);
    assert.equal(f.calls.length, 1);
    f.calls[0].resolve(page(1, {has_more: true})); await first;
    assert.equal(f.next.disabled, false);
    const second = f.next.onclick();
    await Promise.all([f.read.onclick(), f.previous.onclick(), f.next.onclick()]);
    assert.equal(f.calls.length, 2);
    f.calls[1].reject(new Error('isolated failure')); await second;
    const failure = f.status.textContent;
    assert.equal(f.read.disabled, false);
    await f.finish(f.read, page(2));
    assert.deepEqual(f.calls.at(-1).body, {page: 2});
    assert.equal(failure, failed(lang, 2) + retained(lang, 1));
    assert.equal(f.status.textContent, (lang === 'vi' ? 'Trang ' : 'Page ') + regionalNumber(2));
    assert.equal(f.previous.disabled, false);
    assert.equal(f.next.disabled, true);
    const previous = f.previous.onclick();
    f.calls.at(-1).reject(new Error('isolated failure')); await previous;
    assert.equal(f.status.textContent, failed(lang, 1) + retained(lang, 2));
    await f.finish(f.read, page(1));
    assert.deepEqual(f.calls.map(call => call.body.page), [1, 2, 2, 1, 1]);
    assert.equal(f.previous.disabled, true);
  });

  test(`${lang}: scoped empty pages remain pageable and the 50-page bound is visible`, async () => {
    const f = fixture(lang);
    for (let number = 1; number <= 50; number++) {
      await f.finish(number === 1 ? f.read : f.next, page(number, {reports: [], has_more: true}));
      assert.deepEqual(f.calls.at(-1).body, {page: number});
    }
    assert.equal(f.pagination.hidden, false);
    assert.equal(f.next.disabled, true);
    assert.equal(f.previous.disabled, false);
    assert.equal(f.status.textContent, lang === 'vi' ? `Trang ${regionalNumber(50)} · Đã đến giới hạn tra cứu.` :
      `Page ${regionalNumber(50)} · Lookup limit reached.`);
    assert.equal(f.list.textContent, lang === 'vi' ? 'Trang này chưa có báo cáo riêng của nhà máy.' :
      'No report for this plant on this page.');
    await f.next.onclick();
    assert.equal(f.calls.length, 50);
    await f.finish(f.previous, page(49, {has_more: true}));
    assert.equal(f.next.disabled, false);
  });

  test(`${lang}: old navigation responses cannot overwrite a newly mounted report list`, async () => {
    const old = fixture(lang), pending = old.read.onclick();
    old.root.mounted = false;
    const fresh = fixture(lang);
    await fresh.finish(fresh.read, page(1, {reports: [report({name: 'New report'})]}));
    old.calls[0].resolve(page(1, {reports: [report({name: 'Old report'})]})); await pending;
    assert.equal(old.list.children.length, 0);
    assert.ok(fresh.list.textContent.includes('New report'));
    assert.ok(!fresh.list.textContent.includes('Old report'));
    await old.read.onclick();
    assert.equal(old.calls.length, 1);
  });

  test(`${lang}: in-place identity, discovery, plant and authority changes retire in-flight reads`, async () => {
    const mutations = [
      f => { f.device.vendor_id = 'replacement'; },
      f => { f.device.id = 'replacement'; },
      f => { f.device.site_id = 'other-plant'; },
      f => { f.device.integration_id = 'replacement'; },
      f => { f.device.type = 'LOGGER'; },
      f => { f.device.metadata.discovery_missing = true; },
      f => { f.setDevices([]); },
      f => { f.site.id = 'replacement'; },
      f => { f.site.vendor_id = 'replacement'; },
      f => { f.site.integration_id = 'replacement'; },
      f => { f.setSites([]); },
      f => { f.state.site = 'other-plant'; },
      f => { f.state.me.user.id = 'replacement'; },
      f => { f.state.me.user.role = 'OTHER'; },
      f => { f.state.me.user.site_ids.splice(0); },
      () => { globalThis.location.hash = '#other'; },
    ];
    for (const mutate of mutations) {
      const f = fixture(lang), pending = f.read.onclick();
      mutate(f);
      f.calls[0].resolve(page()); await pending;
      assert.equal(f.list.children.length, 0);
      assert.equal(f.status.textContent, changed(lang));
      assert.ok(f.read.disabled && f.previous.disabled && f.next.disabled);
      assert.equal(f.pagination.hidden, true);
      await f.read.onclick();
      assert.equal(f.calls.length, 1);
    }
    for (const rejects of [false, true]) {
      const f = fixture(lang), pending = f.read.onclick();
      f.site.vendor_id = 'replacement';
      if (rejects) f.calls[0].reject(new Error('isolated failure'));
      else f.calls[0].resolve({device_id: 'inverter/1', available: false});
      await pending;
      assert.equal(f.status.textContent, changed(lang));
      assert.equal(f.read.hidden, false);
    }
  });

  test(`${lang}: revoked scope clears an already displayed list before another request`, async () => {
    const f = fixture(lang);
    await f.finish(f.read, page());
    assert.equal(findAll(f.list, node => node.tagName === 'a').length, 1);
    f.state.me = null;
    await f.read.onclick();
    assert.equal(f.calls.length, 1);
    assert.equal(f.list.children.length, 0);
    assert.equal(f.status.textContent, changed(lang));
    assert.equal(f.read.disabled, true);
  });

  test(`${lang}: malformed responses fail atomically and remain retryable`, async () => {
    const responses = [null, {device_id: 'foreign', available: false}, page(2),
      page(1, {available: 'true'}), page(1, {has_more: 1}), page(1, {reports: null}),
      page(1, {reports: Array.from({length: 16}, () => report())}),
      page(1, {reports: [report(), report({name: '   '})]}),
      page(1, {reports: [report({name: 'x'.repeat(201)})]}),
      page(1, {reports: [report({state: 'COMPLETED'})]}),
      page(1, {reports: [report(), null]}),
    ];
    for (const response of responses) {
      const f = fixture(lang);
      await f.finish(f.read, response);
      assert.equal(f.list.children.length, 0);
      assert.equal(f.status.textContent, failed(lang, 1));
      assert.equal(f.read.hidden, false);
      assert.equal(f.read.disabled, false);
      await f.finish(f.read, page());
      assert.equal(f.list.children.length, 1);
    }
    const f = fixture(lang);
    await f.finish(f.read, {device_id: 'inverter/1', available: false});
    assert.equal(f.read.hidden, true);
    assert.equal(f.pagination.hidden, true);
    assert.equal(f.status.textContent, lang === 'vi' ? 'Kết nối chưa hỗ trợ danh sách này.' :
      'This connection does not support saved reports.');
  });

  test(`${lang}: impossible dates and timestamp variants cannot be normalized into valid reports`, async () => {
    const invalid = ['2026-02-30 12:00:00', '2026-02-29 12:00:00', '1900-02-29 12:00:00',
      '2026-04-31 12:00:00', '2026-11-11 24:00:00', '2026-11-11 15:60:00',
      '2026-11-11 15:00:60', '0000-01-01 00:00:00', '2026-1-01 00:00:00',
      '2026-11-11T15:00:00', '2026-11-11 15:00:00Z', '2026-11-11', '', null];
    for (const created_text of invalid) {
      const f = fixture(lang);
      await f.finish(f.read, page(1, {reports: [report(), report({created_text})]}));
      assert.equal(f.list.children.length, 0, String(created_text));
      assert.equal(f.status.textContent, failed(lang, 1), String(created_text));
    }
    const previousTZ = process.env.TZ;
    try {
      for (const tz of ['America/Los_Angeles', 'Asia/Kathmandu']) {
        process.env.TZ = tz;
        for (const created_text of ['2000-02-29 23:59:59', '2024-02-29 00:00:00', '0099-01-01 00:00:00']) {
          const f = fixture(lang);
          await f.finish(f.read, page(1, {reports: [report({created_text})]}));
          assert.equal(f.list.children.length, 1);
          const expected = new Intl.DateTimeFormat(undefined,
            {dateStyle: 'short', timeStyle: 'short', timeZone: 'UTC'})
            .format(new Date(created_text.replace(' ', 'T') + 'Z'));
          assert.ok(f.list.textContent.includes(expected), `${tz}: ${created_text}`);
        }
      }
    } finally {
      if (previousTZ === undefined) delete process.env.TZ;
      else process.env.TZ = previousTZ;
    }
  });
}
