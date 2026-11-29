import assert from 'node:assert/strict';
import test from 'node:test';

globalThis.localStorage = {getItem: () => null, setItem() {}};
globalThis.document = {documentElement: {}};
globalThis.HTMLElement = class {};
globalThis.customElements = {get: () => true};
const {setLanguage} = await import('../src/solar_fleet/static/i18n.js');
const {accountConnectionState, accountConnectionLabel, equipmentMeasurementState,
  equipmentStatusLabel, plantDisplayStatus} = await import('../src/solar_fleet/static/account-connection-state.js');

const stamp = Date.parse('2026-11-11T08:00:00Z');
const iso = time => new Date(time).toISOString();
const connection = (fields = {}) => ({enabled: true, state: 'CONNECTED', last_success: iso(stamp),
  collection_interval_seconds: 300, ...fields});
const receipt = {received_at: iso(stamp), receipt_valid_until: iso(stamp + 300000), receipt_expired: false};
const clock = {...receipt, source_timestamp: iso(stamp), measurement_valid_until: iso(stamp + 60000),
  measurement_fresh: true, source_clock_state: 'CURRENT'};

test('raw and projected connection states obey the backend cadence including its exact boundary', () => {
  const projected = connection({connection_valid_until: iso(stamp + 720000)});
  const raw = {enabled: true, status: {state: 'CONNECTED', last_success: iso(stamp)},
    collection_interval_seconds: 300};
  for (const row of [projected, raw]) {
    assert.equal(accountConnectionState(row, stamp + 720000), 'CONNECTED');
    assert.equal(accountConnectionState(row, stamp + 720001), 'STALE');
    assert.equal(accountConnectionState(row, stamp - 5000), 'CONNECTED');
    assert.equal(accountConnectionState(row, stamp - 5001), 'STALE');
  }
  assert.equal(accountConnectionState(connection({state: 'PILOT_CAPACITY_EXCEEDED'}), stamp), 'PILOT_CAPACITY_EXCEEDED');
});

test('current errors, pause and missing evidence override a historical diagnostic PASS', () => {
  const diagnostic = {state: 'PASS', checks: [{key: 'authentication', state: 'PASS'}]};
  assert.equal(accountConnectionState({enabled: true, diagnostic}, stamp), 'UNKNOWN');
  assert.equal(accountConnectionState({...connection(), diagnostic, state: 'ERROR'}, stamp), 'ERROR');
  assert.equal(accountConnectionState({enabled: true, diagnostic, status: {
    state: 'ERROR', error: 'vendor_auth_or_permission_denied'}}, stamp), 'AUTH_REQUIRED');
  assert.equal(accountConnectionState({...connection(), enabled: false, diagnostic}, stamp), 'DISABLED');
  for (const last_success of [null, '', 'invalid', '2026-11-11T08:00:00']) {
    assert.equal(accountConnectionState(connection({last_success}), stamp), 'UNKNOWN');
  }
  assert.equal(accountConnectionState(connection({collection_interval_seconds: null}), stamp), 'UNKNOWN');
  assert.equal(accountConnectionState({status: 'online', token_valid: true, authenticated_at: iso(stamp)}, stamp), 'UNKNOWN');
});

test('multiple scoped accounts never turn one connected account into all connected', () => {
  assert.equal(accountConnectionState([], stamp), 'UNKNOWN');
  assert.equal(accountConnectionState([connection(), connection({state: 'ERROR'})], stamp), 'PARTIAL');
  assert.equal(accountConnectionState([connection(), connection({state: 'PILOT_CAPACITY_EXCEEDED'})], stamp), 'PILOT_CAPACITY_EXCEEDED');
  assert.equal(accountConnectionState([connection({enabled: false})], stamp), 'DISABLED');
});

test('a vendor zero remains available without canonical acceptance or an account auth claim', () => {
  const equipment = {status: 'UNKNOWN', power_kw: null,
    reading_channels: {power_kw: {quality: 'UNVERIFIED'}},
    vendor_receipt: receipt, vendor_report: {ac_kw: 0}, account_connection: connection()};
  assert.equal(equipmentMeasurementState(equipment, stamp), 'VENDOR_REPORTED');
  setLanguage('en');
  assert.equal(equipmentStatusLabel(equipment, stamp), 'Vendor readings available');
  assert.equal(equipmentStatusLabel({...equipment, status: 'ONLINE'}, stamp), 'Equipment online');
  assert.equal(equipmentStatusLabel({...equipment, status: 'ONLINE'}, stamp + 300000), 'No recent readings');
  assert.equal(accountConnectionState(equipment.account_connection, stamp + 300000), 'CONNECTED');
});

test('plant operation, readings and open alerts expire independently from account connection', () => {
  const plant = {alert_count: 0, current_power_kw: 0, power_source: 'VENDOR_REPORTED', power_reading: clock,
    cloud_connections: [connection()]};
  assert.equal(plantDisplayStatus(plant, stamp).state, 'VENDOR_REPORTED');
  const reported = {...plant, operating_status: {state: 'OFFLINE', ...receipt}};
  assert.equal(plantDisplayStatus(reported, stamp).state, 'OFFLINE');
  assert.equal(plantDisplayStatus(reported, stamp + 300000).state, 'AWAITING_DATA');
  assert.equal(accountConnectionState(reported.cloud_connections, stamp + 300000), 'CONNECTED');
  assert.equal(plantDisplayStatus({...reported, alert_count: 1}, stamp + 300000).state, 'WARNING');
  assert.equal(plantDisplayStatus({...plant, current_power_kw: null}, stamp).state, 'AWAITING_DATA');
  assert.equal(plantDisplayStatus({...plant, power_reading: {...clock, measurement_fresh: false}}, stamp).state, 'AWAITING_DATA');
  const yieldOnly = {today_yield_kwh: 0, vendor_reading: clock};
  assert.equal(plantDisplayStatus(yieldOnly, stamp).state, 'VENDOR_REPORTED');
  assert.equal(plantDisplayStatus(yieldOnly, stamp + 60000).state, 'AWAITING_DATA');
});

test('VI and EN give distinct connection, measurement and operation labels without generic unverified', () => {
  for (const [language, labels] of [['vi', ['Đã kết nối', 'Có số liệu hãng', 'Hãng: đang chạy']],
    ['en', ['Connected', 'Vendor readings available', 'Vendor: running']]]) {
    setLanguage(language);
    assert.equal(accountConnectionLabel('CONNECTED'), labels[0]);
    const plant = {current_power_kw: 0, power_source: 'VENDOR_REPORTED', power_reading: clock};
    assert.equal(plantDisplayStatus(plant, stamp).label, labels[1]);
    assert.equal(plantDisplayStatus({...plant, operating_status: {state: 'WORKING', ...receipt}}, stamp).label, labels[2]);
    for (const state of ['CONNECTED', 'PILOT_CAPACITY_EXCEEDED', 'DISABLED', 'AUTH_REQUIRED', 'CONNECTING',
      'ERROR', 'STALE', 'PARTIAL', 'UNKNOWN']) {
      assert.ok(accountConnectionLabel(state));
      assert.notEqual(accountConnectionLabel(state), state);
    }
  }
});
