import { l } from './i18n.js';
import { measurementFresh, vendorReceiptFresh, vendorMeasurementFresh } from './vendor-freshness.js';

const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value)
  ? Date.parse(value) : NaN;
const connected = state => ['CONNECTED', 'PILOT_CAPACITY_EXCEEDED'].includes(state);

// Account collection, measurement quality and equipment operation are separate
// projections. A diagnostic PASS, token/config presence or nonzero power never
// proves a current account connection. No value here grants command authority.
export function accountConnectionState(account, now = Date.now()) {
  if (Array.isArray(account)) {
    const states = account.map(row => accountConnectionState(row, now));
    if (!states.length) return 'UNKNOWN';
    if (states.every(connected)) return states.includes('PILOT_CAPACITY_EXCEEDED') ? 'PILOT_CAPACITY_EXCEEDED' : 'CONNECTED';
    if (states.every(state => state === states[0])) return states[0];
    return 'PARTIAL';
  }
  const source = account?.account_connection || account?.connection || account;
  if (source?.enabled === false) return 'DISABLED';
  const observed = source?.status && typeof source.status === 'object' ? source.status
    : source?.state && typeof source.state === 'object' ? source.state : source;
  if (observed?.error === 'vendor_auth_or_permission_denied') return 'AUTH_REQUIRED';
  const state = observed?.state || 'UNKNOWN';
  if (connected(state)) {
    if (source?.enabled !== true) return 'UNKNOWN';
    const stamp = instant(observed.last_success);
    const interval = source.collection_interval_seconds ?? source.policy?.interval_seconds;
    const deadline = instant(source.connection_valid_until);
    const validUntil = Number.isFinite(deadline) ? deadline
      : Number.isFinite(interval) && interval > 0 ? stamp + Math.max(300, interval * 2 + 120) * 1000 : NaN;
    if (![stamp, validUntil, now].every(Number.isFinite) || validUntil <= stamp) return 'UNKNOWN';
    // data_workspace.connection_status uses age > window (inclusive endpoint).
    return stamp > now + 5000 || now > validUntil ? 'STALE' : state;
  }
  return ['DISABLED', 'AUTH_REQUIRED', 'CONNECTING', 'ERROR', 'STALE'].includes(state) ? state : 'UNKNOWN';
}

export const accountConnectionLabel = state => ({
  CONNECTED: l('Đã kết nối', 'Connected'),
  PILOT_CAPACITY_EXCEEDED: l('Đã kết nối · đọc luân phiên', 'Connected · rotating reads'),
  DISABLED: l('Tạm dừng', 'Paused'),
  AUTH_REQUIRED: l('Cần xác thực lại', 'Authentication required'),
  CONNECTING: l('Đang kết nối', 'Connecting'),
  ERROR: l('Kết nối cần kiểm tra', 'Connection needs attention'),
  STALE: l('Trạng thái kết nối đã cũ', 'Connection status expired'),
  PARTIAL: l('Trạng thái khác nhau giữa các kết nối', 'Connection states differ'),
}[state] || l('Chưa có trạng thái kết nối', 'Connection status unavailable'));

export const accountConnectionTone = state => connected(state) ? 'good'
  : ['AUTH_REQUIRED', 'ERROR'].includes(state) ? 'bad' : state === 'DISABLED' ? '' : 'warn';

// A mounted view expires locally without issuing requests or renewing receipts.
const mountedViews = new Set();
let statusTimer;
class StatusView extends HTMLElement {
  connectedCallback() {
    this.render?.();
    mountedViews.add(this);
    statusTimer ??= setInterval(() => {
      if (!document.hidden) for (const view of mountedViews) view.render?.();
    }, 1000);
  }
  disconnectedCallback() {
    mountedViews.delete(this);
    if (mountedViews.size) return;
    clearInterval(statusTimer);
    statusTimer = undefined;
  }
}
if (!customElements.get('solar-connection-state-view')) customElements.define('solar-connection-state-view', StatusView);
export function statusView(render) {
  const node = document.createElement('solar-connection-state-view');
  node.render = render; render(); return node;
}

export function accountConnectionBadge(ui, account) {
  const badge = ui.badge('');
  const root = statusView(() => {
    const state = accountConnectionState(typeof account === 'function' ? account() : account);
    paintStatusBadge(badge, {label: accountConnectionLabel(state), tone: accountConnectionTone(state)});
  });
  root.append(badge); return root;
}

export function paintStatusBadge(badge, {label, tone}) {
  if (badge.textContent !== label) badge.textContent = label;
  const className = ('badge ' + tone).trimEnd();
  if (badge.className !== className) badge.className = className;
}

export function plantConnectionDisplay(connection, now = Date.now()) {
  const state = now < instant(connection?.valid_until) ? connection?.state : null;
  return ({
    ONLINE: {label: l('Trực tuyến', 'Online'), tone: 'good'},
    OFFLINE: {label: l('Ngoại tuyến', 'Offline'), tone: 'bad'},
    PARTIAL_OFFLINE: {label: l('Một phần ngoại tuyến', 'Partially offline'), tone: 'warn'},
    INCOMPLETE: {label: l('Chưa đủ dữ liệu', 'Incomplete'), tone: 'warn'},
  })[state] || {label: l('Chưa xác định', 'Unknown'), tone: 'warn'};
}

export function equipmentMeasurementState(device, now = Date.now()) {
  if (Object.entries(device?.reading_channels || {}).some(([field, meta]) =>
    Number.isFinite(device[field]) && measurementFresh(meta, now))) return 'CANONICAL';
  const report = device?.vendor_report;
  if (vendorReceiptFresh(device?.vendor_receipt, now) &&
      ['ac_kw', 'pv_dc_kw', 'battery_power_kw', 'battery_soc_pct'].some(field => Number.isFinite(report?.[field]))) return 'VENDOR_REPORTED';
  return 'AWAITING_DATA';
}

export function equipmentDisplayStatus(device, now = Date.now()) {
  const reading = equipmentMeasurementState(device, now);
  const collection = vendorReceiptFresh(device?.collection_receipt, now);
  const current = collection || vendorReceiptFresh(device?.vendor_receipt, now) || reading === 'CANONICAL';
  if (current && device?.status === 'OFFLINE') return {label: l('Thiết bị ngoại tuyến', 'Equipment offline'), tone: 'bad'};
  if (current && device?.status === 'ONLINE') return {label: l('Thiết bị trực tuyến', 'Equipment online'), tone: 'good'};
  if (reading === 'VENDOR_REPORTED') return {label: l('Có số liệu hãng', 'Vendor readings available'), tone: 'good'};
  if (reading === 'CANONICAL') return {label: l('Có số đo chuẩn hóa', 'Normalized readings available'), tone: 'good'};
  if (collection && device.collection_receipt.has_values)
    return {label: l('Đã nhận số liệu hãng', 'Vendor readings received'), tone: 'good'};
  return {label: collection ? l('Hãng phản hồi, chưa có số đo', 'Vendor responded without readings')
    : l('Chưa có bản đo mới', 'No recent readings'), tone: 'warn'};
}

export const equipmentStatusLabel = (device, now) => equipmentDisplayStatus(device, now).label;

export function plantMeasurementState(site, now = Date.now()) {
  if (Number.isFinite(site?.current_power_kw)) {
    if (site.power_source === 'CANONICAL' && measurementFresh(site.power_reading, now)) return 'CANONICAL';
    if (site.power_source === 'VENDOR_REPORTED' && vendorMeasurementFresh(site.power_reading, now)) return 'VENDOR_REPORTED';
  }
  if (Number.isFinite(site?.today_yield_kwh) &&
      (site.yield_calendar_day ? vendorReceiptFresh(site.vendor_reading, now) : vendorMeasurementFresh(site.vendor_reading, now))) {
    return 'VENDOR_REPORTED';
  }
  return 'AWAITING_DATA';
}

export function plantDisplayStatus(site, now = Date.now()) {
  if (site?.alert_count > 0) return {state: 'WARNING', label: l('Có cảnh báo đang mở', 'Open alerts'), tone: 'warn', marker: 'warning'};
  const operation = site?.operating_status;
  if (vendorReceiptFresh(operation, now)) {
    const labels = {WORKING: l('Hãng: đang chạy', 'Vendor: running'), WAITING: l('Hãng: chờ', 'Vendor: waiting'),
      OFFLINE: l('Hãng: ngoại tuyến', 'Vendor: offline'), BUILDING: l('Hãng: đang xây dựng', 'Vendor: under construction')};
    if (labels[operation.state]) return {state: operation.state, label: labels[operation.state],
      tone: {WORKING:'good', WAITING:'warn', OFFLINE:'bad', BUILDING:''}[operation.state],
      marker: operation.state === 'WORKING' ? 'online' : operation.state === 'OFFLINE' ? 'offline' : 'unknown'};
  }
  const state = plantMeasurementState(site, now);
  return {state, label: state === 'CANONICAL' ? l('Có số đo chuẩn hóa', 'Normalized readings available')
    : state === 'VENDOR_REPORTED' ? l('Có số liệu hãng', 'Vendor readings available') : l('Chờ số liệu nhà máy', 'Awaiting plant readings'),
  tone: state === 'AWAITING_DATA' ? 'warn' : 'good', marker: state === 'AWAITING_DATA' ? 'unknown' : 'normal'};
}
