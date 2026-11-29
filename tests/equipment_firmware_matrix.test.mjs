import assert from 'node:assert/strict';
import test from 'node:test';

globalThis.localStorage = {getItem: () => null, setItem() {}};
globalThis.document = {documentElement: {}};
const {renderEquipmentFirmwareMatrix} = await import('../src/solar_fleet/static/equipment-firmware-matrix.js');
const {setLanguage} = await import('../src/solar_fleet/static/i18n.js');

class Element {
  children = [];
  attributes = new Map();
  constructor(tag, text = '') { this.tag = tag; this.text = text; }
  get textContent() { return [this.text, ...this.children.map(child => child.textContent)].join(' '); }
  get childElementCount() { return this.children.length; }
  append(...children) { this.children.push(...children); }
  setAttribute(name, value) { this.attributes.set(name, value); }
}

function fixture(response, scope = '') {
  const requests = [], navigation = [];
  const e = (tag, text) => new Element(tag, text);
  const div = (_className, ...children) => { const node = e('div'); node.append(...children); return node; };
  const state = {site: scope, selectedInspectorDevice: 'other'};
  const ui = {state, e, div, p: text => e('p', text),
    card: (title, content) => div('', e('h2', title), content),
    btn: (label, click) => Object.assign(e('button', label), {click}),
    go: (...route) => navigation.push({route, site: state.site, device: state.selectedInspectorDevice}),
    table: (headers, rows, options) => Object.assign(div('', ...rows.map(row => div('', ...row))), {headers, options}),
    api: async (...args) => {
      requests.push(args);
      if (response instanceof Error) throw response;
      return response;
    },
  };
  return {ui, requests, navigation};
}

const receipt = '2026-11-27T12:30:00+00:00';
const owner = 'fixture-device/1';
const site = 'fixture-plant / 1';
const observed = {
  device_id: owner, source: 'VENDOR_REPORTED', control_eligible: false, received_at: receipt,
  information_read: true, firmware_read: true, reported_model: 'MODEL-2',
  reported_device_version: '020304', firmware: [{number: 1, version: 'V1.2.3'}, {number: 2, version: null}],
};
const manual = {source_id: 'MANUAL_FIXTURE', url: 'https://docs.invalid/equipment-manual',
  label: {vi: 'Hướng dẫn sử dụng', en: 'User manual'}};
const equipment = {
  device_id: owner, site_id: site, site_name: 'Nhà máy 試験', device_name: 'Thiết bị mô phỏng',
  vendor: 'Example vendor', serial: 'TEST-SERIAL-00001', model_source: 'DEVICE_IDENTITY', model: 'MODEL-1',
  current_firmware: 'V3.0', latest_firmware: null, update_available: null, reported_information: observed,
};

for (const [locale, labels] of [
  ['vi', ['Model đã ghi nhận', 'Model hãng báo cáo', 'Firmware đã ghi nhận', 'Phiên bản hãng hiển thị',
    'Thành phần', 'Model chưa khớp', 'Chưa có bản phát hành để đối chiếu', 'Kiểm tra model và phiên bản']],
  ['en', ['Recorded model', 'Vendor-reported model', 'Recorded firmware', 'Vendor display version',
    'Component', 'Model mismatch', 'No verified release for comparison', 'Inspect model and versions']],
]) {
  test(`${locale}: renders provenance, preserves source values and targets the row owner`, async () => {
    setLanguage(locale);
    const {ui, requests, navigation} = fixture({devices: [{...equipment, documents: [
      manual,
      {...manual, url: 'javascript:alert(1)'},
      {...manual, url: 'https://user:password@docs.invalid/file'},
      {...manual, source_id: ''},
    ]}]}, site);
    const matrix = await renderEquipmentFirmwareMatrix(ui);
    const table = matrix.children[1];
    const [identity, versions, status, actions] = table.children[0].children;
    assert.deepEqual(requests, [['/fleet/firmware-matrix?site_id=fixture-plant%20%2F%201']]);
    assert.equal(table.options.responsiveRecords, true);
    assert.match(identity.textContent, /Nhà máy 試験/);
    assert.match(identity.textContent, /TEST-SERIAL-00001/);
    for (const [index, value] of ['MODEL-1', 'MODEL-2', 'V3.0', '020304'].entries()) {
      assert.equal(versions.children[index].textContent.trim(), labels[index] + ' ' + value);
    }
    assert.equal(versions.children[4].open, true);
    const [first, second] = versions.children[4].children[1].children;
    assert.equal(first.textContent.trim(), labels[4] + ' 1 V1.2.3');
    assert.equal(second.textContent.trim(), labels[4] + ' 2 —');
    const time = versions.children[5].children[1];
    assert.equal(time.dateTime, receipt);
    assert.equal(time.textContent, new Intl.DateTimeFormat(undefined, {
      dateStyle: 'short', timeStyle: 'short',
    }).format(new Date(receipt)));
    assert.ok(status.textContent.includes(labels[5]));
    assert.ok(status.textContent.includes(labels[6]));
    const [inspect, link, maintenance] = actions.children;
    assert.equal(inspect.attributes.get('aria-label'), labels[7] + ' · ' + equipment.device_name);
    assert.equal(link.textContent, manual.label[locale]);
    assert.equal(link.href, manual.url);
    assert.equal(link.target, '_blank');
    assert.equal(link.rel, 'noopener noreferrer');
    inspect.click();
    maintenance.click();
    assert.deepEqual(navigation, [
      {route: ['devices', 'native_config'], site, device: owner},
      {route: ['incidents', '', 'health'], site, device: owner},
    ]);
    assert.equal(requests.length, 1);
  });
}

test('shows retained read outcomes and keeps unrelated device observations out of the row', async () => {
  setLanguage('en');
  const {ui} = fixture({devices: [
    {...equipment, model_source: 'VENDOR_REPORTED', model: observed.reported_model, current_firmware: null,
      reported_information: {...observed, reported_device_version: null, firmware_read: false,
        firmware: [], firmware_reason: 'rate_limited'}},
    {...equipment, device_id: 'another-device', model_source: 'VENDOR_REPORTED', current_firmware: null},
    {...equipment, device_id: 'component-device', current_firmware: null,
      reported_information: {...observed, device_id: 'component-device', reported_device_version: null}},
  ]});
  const matrix = await renderEquipmentFirmwareMatrix(ui);
  const [partial, unrelated, componentOnly] = matrix.children[1].children;
  assert.match(partial.textContent, /Vendor rate limit reached/);
  assert.match(partial.textContent, /No version recorded/);
  assert.doesNotMatch(unrelated.textContent, /MODEL-2|020304|V1\.2\.3/);
  assert.equal(componentOnly.children[1].children.find(node => node.tag === 'details').open, true);
});

test('distinguishes scoped empty results from request or identity failures', async () => {
  setLanguage('en');
  const {ui, requests} = fixture({devices: []});
  assert.match((await renderEquipmentFirmwareMatrix(ui, site)).textContent, /No equipment in the selected scope/);
  assert.deepEqual(requests, [['/fleet/firmware-matrix?site_id=fixture-plant%20%2F%201']]);
  await assert.rejects(renderEquipmentFirmwareMatrix(fixture(new Error('fixture unavailable')).ui), /fixture unavailable/);
  for (const response of [{devices: [null]}, {devices: [equipment, equipment]}, {devices: {}}]) {
    await assert.rejects(renderEquipmentFirmwareMatrix(fixture(response).ui), /Invalid equipment firmware response/);
  }
  await assert.rejects(renderEquipmentFirmwareMatrix(fixture({devices: [equipment]}, 'foreign-site').ui),
    /Invalid equipment firmware response/);
});
