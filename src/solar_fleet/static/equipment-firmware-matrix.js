import { date, l, language, number } from './i18n.js';
import { reportedDeviceVersion, reportedFirmware, reportedModel } from './reported-identity.js';

const firmwareReadReasons = {
  backoff: ['Kết nối đang tạm ngừng đọc', 'Connection is backing off'],
  not_attempted: ['Chưa gửi yêu cầu đọc phiên bản', 'Firmware read was not attempted'],
  rate_limited: ['Đã chạm giới hạn lượt đọc của hãng', 'Vendor rate limit reached'],
  request_rejected: ['Hãng từ chối yêu cầu đọc phiên bản', 'Vendor rejected the firmware read'],
};

function text(value) {
  return typeof value === 'string' && value.trim() && value !== '—' ? value : '';
}

function pair({div, e}, label, value) {
  return div('equipment-firmware-row', e('span', label), e('strong', value));
}

function documentsFor({e}, documents, equipmentName) {
  const links = [];
  for (const doc of Array.isArray(documents) ? documents : []) {
    if (!text(doc?.source_id) || !text(doc.url)) continue;
    let url;
    try { url = new URL(doc.url); } catch { continue; }
    if (url.protocol !== 'https:' || url.username || url.password) continue;
    const label = text(doc.label?.[language]) || text(doc.title) ||
      l('Tài liệu hãng', 'Vendor documentation');
    const link = e('a', label);
    link.href = doc.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', [label, equipmentName, l('Mở thẻ mới', 'Opens in a new tab')].join(' · '));
    links.push(link);
  }
  return links;
}

function matrixRow(ui, row) {
  const {state, div, e, btn, go} = ui;
  const info = row.reported_information?.device_id === row.device_id &&
    row.reported_information.source === 'VENDOR_REPORTED' &&
    row.reported_information.control_eligible === false ? row.reported_information : null;
  const name = text(row.device_name) || text(row.serial) || l('Thiết bị', 'Equipment');
  const equipment = div('stack gap-xs',
    e('strong', name, 'equipment-serial'),
    e('small', [row.site_name, row.vendor].filter(Boolean).join(' · '), 'muted'));
  if (text(row.serial) && row.serial !== name) equipment.append(e('small', row.serial, 'equipment-serial'));

  const recordedModel = row.model_source === 'DEVICE_IDENTITY' ? text(row.model) : '';
  const vendorModel = text(reportedModel(info));
  const installed = text(row.current_firmware);
  const vendorVersion = reportedDeviceVersion(info);
  const components = reportedFirmware(info);
  const hasComponentVersion = components.some(({version}) => version !== null);
  const versions = div('stack gap-xs');
  if (recordedModel) versions.append(pair(ui, l('Model đã ghi nhận', 'Recorded model'), recordedModel));
  if (vendorModel) versions.append(pair(ui, l('Model hãng báo cáo', 'Vendor-reported model'), vendorModel));
  if (installed) versions.append(pair(ui, l('Firmware đã ghi nhận', 'Recorded firmware'), installed));
  if (vendorVersion) versions.append(pair(ui, l('Phiên bản hãng hiển thị', 'Vendor display version'), vendorVersion));
  if (components.length) {
    const details = e('details', '', 'equipment-firmware-details');
    details.open = hasComponentVersion;
    details.append(e('summary', l('Phiên bản thành phần từ hãng', 'Vendor-reported component versions')),
      div('equipment-firmware-list', ...components.map(({number: ordinal, version}) =>
        pair(ui, l('Thành phần ', 'Component ') + number(ordinal, 0), version ?? '—'))));
    versions.append(details);
  }
  const received = date(info?.received_at);
  if (received !== '—') {
    const time = e('time', received);
    time.dateTime = info.received_at;
    versions.append(div('row-wrap small muted', e('span', l('Lần nhận từ hãng', 'Vendor receipt')), time));
  }
  if (!versions.childElementCount) versions.append(e('span', l('Chưa có dữ liệu nhận diện', 'No identity data'), 'muted'));

  const latest = text(row.latest_firmware);
  const status = div('stack gap-xs');
  if (latest) {
    status.append(pair(ui, l('Bản phát hành đã xác minh', 'Verified release'), latest));
    if (installed && typeof row.update_available === 'boolean') status.append(e('span',
      row.update_available ? l('Có bản cập nhật', 'Update available') :
        l('Chưa có bản mới hơn', 'No newer release confirmed')));
  } else {
    status.append(e('span', l('Chưa có bản phát hành để đối chiếu', 'No verified release for comparison')));
  }
  if (recordedModel && vendorModel && recordedModel !== vendorModel)
    status.append(e('small', l('Model chưa khớp', 'Model mismatch'), 'muted'));
  if (!installed && !vendorVersion && !hasComponentVersion)
    status.append(e('small', l('Chưa có phiên bản ghi nhận', 'No version recorded'), 'muted'));
  if (Object.hasOwn(firmwareReadReasons, info?.firmware_reason))
    status.append(e('small', l(...firmwareReadReasons[info.firmware_reason]), 'muted'));
  else if (info?.firmware_read && !hasComponentVersion)
    status.append(e('small', l('Hãng chưa trả phiên bản thành phần', 'Vendor returned no component versions'), 'muted'));

  const inspectLabel = l('Kiểm tra model và phiên bản', 'Inspect model and versions');
  const inspect = btn(inspectLabel, () => {
    state.site = row.site_id;
    state.selectedInspectorDevice = row.device_id;
    return go('devices', 'native_config');
  }, 'secondary');
  inspect.setAttribute('aria-label', inspectLabel + ' · ' + name);
  const maintenance = btn(l('Mở hồ sơ bảo trì', 'Open maintenance records'), () => {
    state.site = row.site_id;
    return go('incidents', '', 'health');
  }, 'secondary');
  return [equipment, versions, status,
    div('stack gap-xs', inspect, ...documentsFor(ui, row.documents, name), maintenance)];
}

export async function renderEquipmentFirmwareMatrix(ui, siteId = ui.state.site) {
  const {api, card, table, p} = ui;
  const result = await api('/fleet/firmware-matrix' + (siteId ? '?site_id=' + encodeURIComponent(siteId) : ''));
  const devices = result?.devices;
  if (!Array.isArray(devices) || devices.some(row => !text(row?.device_id) || !text(row.site_id) ||
      (siteId && row.site_id !== siteId)) || new Set(devices.map(row => row.device_id)).size !== devices.length) {
    throw new Error(l('Phản hồi phiên bản thiết bị không hợp lệ.', 'Invalid equipment firmware response.'));
  }
  const headers = [l('Thiết bị', 'Equipment'), l('Model và phiên bản', 'Model and versions'),
    l('Trạng thái phiên bản', 'Version status'), l('Thao tác', 'Actions')];
  const content = devices.length ? table(headers, devices.map(row => matrixRow(ui, row)), {responsiveRecords: true}) :
    p(l('Chưa có thiết bị trong phạm vi đã chọn.', 'No equipment in the selected scope.'));
  return card(l('Phiên bản phần mềm thiết bị', 'Equipment software versions'), content);
}

export function equipmentFirmwareWorkspace(ui) {
  const {state, div, p, btn} = ui;
  const site = state.site;
  const user = state.me?.user.id;
  const status = p('', 'muted');
  status.setAttribute('role', 'status');
  status.hidden = true;
  const error = p('', 'bad');
  error.setAttribute('role', 'alert');
  error.hidden = true;
  const content = div('stack');
  content.tabIndex = -1;
  const retry = btn(l('Thử lại', 'Try again'), () => load(true), 'secondary');
  const actions = div('form-actions', retry);
  actions.hidden = true;
  const root = div('stack', status, error, actions, content,
    p(l('Để đối chiếu bản cập nhật, cần danh mục phát hành có chữ ký của hãng và khớp model. Triển khai còn cần quyền cập nhật và trình điều khiển đã được nghiệm thu.',
      'Update comparison requires a signed vendor release manifest for the exact model. Deployment also requires update authorization and a validated driver.'), 'field-help'));
  const current = () => root.isConnected && state.page === 'devices' && state.tab === 'firmware' &&
    state.site === site && state.me?.user.id === user;

  async function load(fromRetry) {
    if (!current()) return;
    status.textContent = l('Đang tải phiên bản phần mềm thiết bị…', 'Loading equipment software versions…');
    status.hidden = false;
    error.hidden = true;
    content.setAttribute('aria-busy', 'true');
    try {
      const matrix = await renderEquipmentFirmwareMatrix(ui, site);
      if (!current()) return;
      content.replaceChildren(matrix);
      actions.hidden = true;
      if (fromRetry) content.focus({preventScroll: true});
    } catch {
      if (!current()) return;
      error.textContent = l('Chưa tải được phiên bản phần mềm thiết bị.', 'Could not load equipment software versions.');
      error.hidden = false;
      actions.hidden = false;
    } finally {
      status.hidden = true;
      content.removeAttribute('aria-busy');
    }
  }
  // The shared shell mounts the returned view before starting the local read.
  setTimeout(load, 0);
  return root;
}
