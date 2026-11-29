import assert from 'node:assert/strict';
import test from 'node:test';

// Run the frontend modules in Node with synthetic records and no browser or HTTP.
class Element {
  constructor(tagName, text = '', className = '') {
    this.tagName = tagName;
    this.text = text;
    this.className = className;
    this.children = [];
    this.attributes = new Map();
    this.classList = {add: name => { this.className += ' ' + name; }};
  }
  get textContent() { return this.text + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this.text = value; }
  get isConnected() { return this.parent?.isConnected ?? !!this.mounted; }
  setAttribute(key, value) { this.attributes.set(key, value); }
  removeAttribute(key) { this.attributes.delete(key); }
  addEventListener() {}
  append(...nodes) {
    for (const node of nodes.filter(Boolean)) {
      node.parent = this;
      this.children.push(node);
    }
  }
  replaceChildren(...nodes) {
    for (const node of this.children) node.parent = null;
    this.children = [];
    this.append(...nodes);
  }
  focus() { this.focused = true; }
  configure(_source, render) {
    render(this.tagName === 'solar-vendor-clock' ? 'UNAVAILABLE' : false);
  }
}

globalThis.localStorage = {getItem: () => null, setItem() {}};
globalThis.document = {
  documentElement: {}, createElement: tag => new Element(tag),
  createElementNS: (_, tag) => new Element(tag),
  addEventListener() {},
};
globalThis.window = {addEventListener() {}};
globalThis.MutationObserver = class { observe() {} };
globalThis.HTMLElement = class {};
globalThis.customElements = {get: () => true};
const {setLanguage} = await import('../src/solar_fleet/static/i18n.js');
const {
  deviceWorkspaceRoute, deviceWorkspaceNavigation, renderDeviceRecords, renderDevicesMainWorkspace,
} = await import('../src/solar_fleet/static/device-workspace.js');
const {createWorkbench} = await import('../src/solar_fleet/static/workbench.js');

const descendants = node => [node, ...node.children.flatMap(descendants)];
const byClass = (node, name) => descendants(node).find(el => el.className.split(' ').includes(name));
const button = (node, label) => descendants(node).find(el => el.tagName === 'button' && el.text === label);
const picker = node => descendants(node).find(el => el.tagName === 'select');
const flush = () => new Promise(resolve => setImmediate(resolve));
const mount = node => (node.mounted = true, node);

function fixture(section, site = '') {
  setLanguage('en');
  const sites = [{id: 'plant/a', name: 'Plant A'}, {id: 'plant-b', name: 'Plant B'}];
  const devices = [
    {id: 'logger/a', name: 'Fixture Logger A', site_id: sites[0].id, type: 'DATA_LOGGER'},
    {id: 'inverter/a', name: 'Fixture Inverter A', site_id: sites[0].id, type: 'INVERTER'},
    {id: 'collector-b', name: 'Fixture Collector B', site_id: sites[1].id, type: 'COLLECTOR'},
    {id: 'other', name: 'Outside Scope', site_id: 'unknown-plant', type: 'LOGGER'},
  ];
  const state = {page: 'devices', section, tab: '', site, me: {user: {id: 'fixture-user', role: 'Viewer'}},
    fleet: {sites, devices}, work: {}};
  const navigation = [];
  const details = [];
  const e = (...args) => new Element(...args);
  const div = (css, ...nodes) => {
    const node = e('div', '', css);
    node.append(...nodes);
    return node;
  };
  const ui = {
    state, e, div,
    p: (label, css) => e('p', label, css),
    badge: label => e('span', label),
    card: (label, ...nodes) => div('card', e('h2', label), ...nodes),
    input: () => Object.assign(e('input'), {value: ''}),
    select: (options, value) => Object.assign(e('select'), {options, value}),
    field: (label, control) => div('field', e('label', label), control),
    table: (_headings, rows) => div('table', ...rows.map(row => div('row',
      ...row.map(value => value instanceof Element ? value : e('span', value))))),
    btn: (label, onclick) => Object.assign(e('button', label), {onclick}),
    siteName: id => sites.find(site => site.id === id)?.name,
    operator: () => false,
    go: (...args) => navigation.push(args),
    deviceDetail: (...args) => details.push(args),
    api: () => { throw new Error('Unexpected route request'); },
  };
  return {ui, state, navigation, details};
}

test('one bilingual Devices strip selects legacy links and routes through the shared shell', () => {
  const {ui, state, navigation} = fixture('main');
  for (const [section, tab, route, selected] of [
    ['main', '', ['main', ''], 0],
    ['main', 'inspector', ['main', 'inspector'], 1],
    ['main', 'protocols', ['main', 'protocols'], 2],
    ['main', 'native_config', ['main', 'native_config'], 3],
    ['health', '', ['main', 'health'], 4],
    ['firmware_request', '', ['firmware_request', ''], 5],
    ['network_profile', '', ['network_profile', ''], 6],
    ['topology', '', ['topology', ''], 6],
    ['main', 'network_profile', ['network_profile', ''], 6],
    ['document', '', ['document', ''], 7],
    ['main', 'document', ['document', ''], 7],
    ['invalid', '', ['main', ''], 0],
  ]) {
    assert.deepEqual(deviceWorkspaceRoute(section, tab), route);
    [state.section, state.tab] = route;
    const nav = deviceWorkspaceNavigation(ui);
    assert.equal(nav.children.length, 8);
    assert.deepEqual(nav.children.map(el => el.attributes.get('aria-pressed')),
      Array.from({length: 8}, (_, i) => String(selected === i)));
    assert.ok(nav.children.every(el => el.tagName === 'button' && el.type === 'button'));
  }
  setLanguage('vi');
  const nav = deviceWorkspaceNavigation(ui);
  for (const label of ['Bộ thu thập & mạng', 'Tài liệu', 'Phần mềm thiết bị', 'Danh mục thiết bị']) {
    button(nav, label).onclick();
  }
  assert.deepEqual(navigation, [
    ['devices', '', 'network_profile'], ['devices', '', 'document'],
    ['devices', 'firmware', 'main'], ['devices', '', 'main'],
  ]);
});

test('legacy network, document, topology and firmware pages keep the scoped workbench records', async () => {
  for (const section of ['network_profile', 'document', 'topology', 'firmware_request']) {
    const {ui, state, navigation} = fixture(section, 'plant/a');
    state.work[section] = [
      {name: 'Scoped fixture record', site_id: 'plant/a'},
      {name: 'Other fixture record', site_id: 'plant-b'},
    ];
    ui.api = async () => ({site_id: 'plant/a'});
    const workbench = createWorkbench({...ui, tabs: () => null});
    const records = await workbench.wrap('devices', () => assert.fail('Legacy route opened inventory'));
    const view = mount(renderDeviceRecords(ui, records));
    assert.ok(view.textContent.includes('Scoped fixture record'));
    assert.ok(!view.textContent.includes('Other fixture record'));
    if (section === 'firmware_request') {
      button(view, 'View installed versions').onclick();
      assert.deepEqual(navigation, [['devices', 'firmware']]);
    }
    await flush();
  }
});

test('network checks one explicit plant, retries a mismatched response and opens its own records', async () => {
  const {ui, state, details, navigation} = fixture('network_profile');
  const requests = [];
  ui.api = async path => {
    requests.push(path);
    return requests.length === 1
      ? {site_id: 'plant-b', agents: [{name: 'Wrong plant agent'}]}
      : {site_id: 'plant/a', agents: [{name: 'Scoped local agent'}]};
  };
  const fleet = mount(renderDeviceRecords(ui, ui.div('records')));
  assert.ok(fleet.textContent.includes('Select a plant in the top bar'));
  assert.ok(fleet.textContent.includes('Fixture Logger A') && fleet.textContent.includes('Fixture Collector B'));
  assert.ok(!fleet.textContent.includes('Outside Scope'));
  assert.deepEqual(requests, []);

  state.site = 'plant/a';
  const records = ui.div('records');
  const scoped = mount(renderDeviceRecords(ui, records));
  await flush();
  assert.deepEqual(requests, ['/sites/plant%2Fa/network-status']);
  assert.ok(scoped.textContent.includes('Could not load network status.'));
  assert.ok(!scoped.textContent.includes('Wrong plant agent') && !scoped.textContent.includes('Fixture Collector B'));
  await button(scoped, 'Try again').onclick();
  assert.ok(scoped.textContent.includes('Scoped local agent'));
  assert.equal(button(scoped, 'Try again'), undefined);
  button(scoped, 'Open logger & network profiles').onclick();
  assert.equal(records.focused, true);
  button(scoped, 'Vendor documentation').onclick();
  assert.deepEqual(details, [['logger/a', 'documents']]);
  assert.deepEqual(navigation, []);
});

test('a late network response is discarded after the plant changes', async () => {
  const {ui, state} = fixture('network_profile', 'plant/a');
  let complete;
  ui.api = () => new Promise(resolve => { complete = resolve; });
  const previous = mount(renderDeviceRecords(ui, ui.div('records')));
  await flush();
  state.site = 'plant-b';
  complete({site_id: 'plant/a', agents: [{name: 'Previous plant agent'}]});
  await flush();
  assert.equal(byClass(previous, 'network-reference'), undefined);
});

test('Documents restores the explicit choice by plant and user and invalidates a removed device', async () => {
  const {ui, state} = fixture('document', 'plant/a');
  const requests = [];
  ui.api = async path => {
    requests.push(path);
    const device_id = decodeURIComponent(path.split('/')[2]);
    return {device_id, documents: [
      {title: 'Fixture manual', url: 'https://example.invalid/manual', kind: 'user_manual'},
      {title: 'Unsafe link', url: 'javascript:alert(1)'},
    ]};
  };
  const open = () => mount(renderDeviceRecords(ui, ui.div('records')));
  const a = open();
  assert.deepEqual(picker(a).options.map(([id]) => id).sort(), ['', 'inverter/a', 'logger/a']);
  assert.equal(picker(a).value, '');
  await flush();
  assert.deepEqual(requests, []);
  picker(a).value = 'logger/a';
  picker(a).onchange();
  await flush();
  assert.deepEqual(requests, ['/devices/logger%2Fa/documentation']);
  assert.ok(a.textContent.includes('Fixture manual'));
  assert.ok(!a.textContent.includes('Unsafe link'));

  state.site = '';
  assert.equal(picker(open()).value, '');
  state.site = 'plant/a';
  assert.equal(picker(open()).value, 'logger/a');
  await flush();
  assert.equal(requests.length, 2);
  const logger = state.fleet.devices.find(device => device.id === 'logger/a');
  state.fleet.devices = state.fleet.devices.filter(device => device !== logger);
  state.fleet.devices.push({id: 'replacement', site_id: 'plant/a', type: 'LOGGER'});
  assert.equal(picker(open()).value, '');
  state.fleet.devices.push(logger);
  const returned = open();
  assert.equal(picker(returned).value, '');
  picker(returned).value = 'logger/a';
  picker(returned).onchange();
  await flush();
  assert.equal(requests.length, 3);
  state.me.user.id = 'other-fixture-user';
  assert.equal(picker(open()).value, '');
  assert.equal(requests.length, 3);
  state.me.user.id = 'fixture-user';
  assert.equal(picker(open()).value, '');
  state.fleet.devices = state.fleet.devices.filter(device => device.site_id !== 'plant/a');
  assert.equal(picker(open()).disabled, true);
});

test('Documents opens the only in-scope device without saving an implicit multi-device preference', async () => {
  const {ui, state} = fixture('document', 'plant-b');
  const requests = [];
  ui.api = async path => {
    requests.push(path);
    return {device_id: 'collector-b', documents: [
      {title: 'Collector guide', url: 'https://example.invalid/collector'},
    ]};
  };
  const open = () => mount(renderDeviceRecords(ui, ui.div('records')));
  const view = open();
  assert.equal(picker(view).value, 'collector-b');
  assert.equal(picker(view).disabled, true);
  await flush();
  assert.deepEqual(requests, ['/devices/collector-b/documentation']);
  assert.ok(view.textContent.includes('Collector guide'));

  state.fleet.devices.push({id: 'new-logger', site_id: 'plant-b', type: 'LOGGER'});
  assert.equal(picker(open()).value, '');
  await flush();
  assert.equal(requests.length, 1);
});

test('native parameters omit unknown values and open Controls for the exact current equipment', async () => {
  const {ui, state, navigation} = fixture('main', 'plant/a');
  state.tab = 'native_config';
  state.selectedInspectorDevice = 'logger/a';
  const requests = [];
  ui.api = async path => {
    requests.push(path);
    if (path.startsWith('/fleet/')) return {devices: state.fleet.devices.filter(d => d.site_id === state.site)};
    if (path.endsWith('/configuration-options')) return {scopes: [], reason: 'adapter_feature_not_implemented'};
    return {groups: [
      {title: {en: 'Fixture group', vi: 'Nhóm thử'}, fields: ['Private key', {name: 'Missing'}, {name: 'Zero', current: 0}]},
      {title: {en: 'Catalogue group', vi: 'Nhóm danh mục'}, fields: []},
    ]};
  };
  const view = await renderDevicesMainWorkspace(ui);
  const groups = byClass(view, 'native-parameter-groups');
  assert.ok(groups.textContent.includes('Catalogue group'));
  assert.ok(groups.textContent.includes('Zero0'));
  assert.ok(!/Private key|Missing|Editing unavailable/.test(groups.textContent));
  button(view, 'Open controls').onclick();
  assert.equal(state.controlDeviceId, 'logger/a');
  assert.deepEqual(navigation, [['operations', 'control']]);
  assert.deepEqual(requests, ['/devices/logger%2Fa/configuration-options', '/devices/logger%2Fa/native-config-groups']);
  state.fleet.devices = state.fleet.devices.filter(device => device.id !== 'logger/a');
  button(view, 'Open controls').onclick();
  assert.equal(navigation.length, 1);
  assert.ok(view.textContent.includes('The equipment scope changed.'));
});
