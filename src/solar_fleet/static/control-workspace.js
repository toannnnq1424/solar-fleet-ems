import { advisoryCalculator } from "./advisory-calculator.js";
import { createMaintenanceWorkspace } from './maintenance-workspace.js';
import { l, t, number, date } from "./i18n.js";
import { configurationInspection } from './configuration-inspection.js';
import { equipmentCatalog } from './equipment-labels.js';
import { reportedIdentity } from './reported-identity.js';
import { icon } from './icons.js';
import { operatingMode } from './operating-mode.js';
import { configuredModes } from './mode-settings.js';
import { openSidePanel } from './side-panel.js';
import { expandedPanel, togglePanelExpansion } from './panel-expand.js';
import { receiptView } from './vendor-freshness.js';

function reportedControlReadings(ui, equipment) {
  const report = equipment.vendor_report;
  if (!report || report.serial !== equipment.serial_number) return null;
  const power = report.received_pv_input_w;
  const rows = [
    [l('Công suất đầu ra AC', 'AC output power'), report.ac_kw, 'kW'],
    [l('Đầu vào PV', 'PV input'), report.pv_dc_kw ?? (Number.isFinite(power) ? power / 1000 : null), 'kW'],
    [l('Tổng công suất tiêu thụ', 'Total consumption power'), report.electrical?.consumption_w, 'W'],
    [l('Công suất lưới (dấu gốc)', 'Grid power (vendor sign)'), report.electrical?.reported_grid_w, 'W'],
    [l('Tần số lưới', 'Grid frequency'), report.electrical?.grid_frequency_hz, 'Hz'],
    [l('Mức pin', 'Battery level'), report.battery_soc_pct, '%'],
    [l('SOC pin 1', 'Battery 1 SOC'), report.received_ports?.battery1_soc, '%'],
    [l('SOC pin 2', 'Battery 2 SOC'), report.received_ports?.battery2_soc, '%'],
    [l('Nhiệt độ biến tần', 'Inverter temperature'), report.temperature_c, '°C'],
  ].filter(([,value]) => Number.isFinite(value));
  if (!rows.length) return null;
  const body = ui.div('stack');
  const receipt = receiptView(equipment.vendor_receipt, fresh => {
    body.replaceChildren(fresh ? ui.table(
      [l('Thông số', 'Metric'), l('Giá trị', 'Value')],
      rows.map(([label,value,unit]) => [label, number(value, 2) + ' ' + unit]),
    ) : ui.p(l('Bản nhận của hãng đã hết hạn.', 'The vendor receipt has expired.'), 'muted'));
  }, 'control-reported-readings');
  receipt.append(body);
  if (report.source_clock) receipt.append(ui.p(l('Giờ đo từ hãng: ', 'Vendor measurement time: ') +
    date(report.source_clock), 'small muted'));
  return ui.card(l('Số đo hãng báo cho thiết bị', 'Vendor readings for this equipment'), receipt);
}

// Software coverage is separate from account permission and device acceptance.
// Never echo opaque adapter reasons into the operator interface.
function controlExplanation(data, capability) {
  if (data.control_implementation === 'partial') return l(
    'Đường điều khiển đang thiếu bước xác nhận kết quả từ thiết bị.',
    'The connection is missing device-result verification.');
  if (data.control_implementation === 'not_implemented') return l(
    'Kết nối này chưa hỗ trợ gửi lệnh.',
    'This connection does not support sending commands yet.');
  if (capability?.state === 'UNSUPPORTED') return l('Chức năng này chưa được hỗ trợ trên cấu hình đang chọn.',
    'This function is not supported for the selected configuration.');
  if (capability && capability.acceptance_valid !== true) return l(
    'Thiết lập này cần hồ sơ nghiệm thu đúng model, firmware và bước đọc lại kết quả.',
    'This setting needs commissioning evidence for the exact model, firmware and readback.');
  return l('Xem trạng thái tích hợp trong phần chẩn đoán.',
    'Review the integration status in diagnostics.');
}

function canPreview(data, capability) {
  return !['not_implemented', 'partial'].includes(data.control_implementation) &&
    capability?.acceptance_valid === true &&
    capability?.state === 'VERIFIED' && capability.hardware_verified === true && capability.semantic_match === 'exact';
}

function controlSummary(data, capability) {
  return l(data.control_implementation === 'not_implemented'
    ? 'Kết nối này chưa hỗ trợ gửi lệnh.' : capability?.state === 'UNSUPPORTED'
      ? 'Chức năng không khả dụng trên thiết bị này.' : 'Chưa thể gửi lệnh cho chức năng này.',
  data.control_implementation === 'not_implemented'
    ? 'This connection does not support sending commands yet.' : capability?.state === 'UNSUPPORTED'
      ? 'This function is unavailable for this equipment.' : 'Commands are not available for this function yet.');
}

function controlReadiness(ui, data, capabilities) {
  const {div, e, p, badge} = ui;
  const checks = [
    [data.control_implementation === 'partial', l('Chờ xác minh kết quả lệnh', 'Command verification pending'),
      l('Kết nối chưa xác minh được kết quả lệnh tại thiết bị.', 'This connection cannot verify command results at the device.')],
    [data.control_implementation === 'not_implemented', l('Kết nối chưa hỗ trợ gửi lệnh', 'Command delivery unavailable'),
      l('Chưa có đường điều khiển cho kết nối đang chọn.', 'Command delivery is unavailable for the selected connection.')],
    [!capabilities.some(capability => canPreview(data, capability)), l('Chưa có chức năng sẵn sàng', 'No functions ready'),
      l('Thiết bị chưa có chức năng điều khiển đã nghiệm thu.', 'No control functions have been commissioned for this equipment.')],
    [!ui.operator() || data.safety?.scope_control_allowed === false, l('Quyền xem', 'View access'),
      l('Tài khoản hiện tại có thể xem thiết lập của thiết bị.', 'This account can view equipment settings.')],
    [data.safety?.controller_writes_enabled === false, l('Có thể xem trước', 'Preview available'),
      l('Máy chủ đang tắt gửi lệnh.', 'Command sending is disabled on the server.')],
  ];
  const restriction = checks.find(([applies]) => applies);
  const [title, description] = restriction?.slice(1) ?? [l('Có thể thiết lập', 'Settings available'),
    l('Xem lại thay đổi trước khi xác nhận gửi.', 'Review changes before confirming a command.')];
  const status = div('control-readiness', icon(restriction ? 'lock' : 'check'),
    div('control-readiness-copy', e('strong', title), p(description)));
  status.dataset.ready = String(!restriction);
  const software = data.control_implementation;
  const checksView = [
    [l('Tích hợp hãng','Vendor integration'), {
      implemented:l('Đã triển khai','Implemented'),
      partial:l('Còn thiếu xác minh kết quả','Missing result verification'),
      not_implemented:l('Chưa có đường gửi lệnh','Command delivery unavailable'),
    }[software] || l('Chưa xác minh','Unverified'), software === 'implemented' ? 'blue' : ''],
    [l('Nghiệm thu thiết bị','Device commissioning'),
      data.safety?.hardware_accepted === true ? l('Có chức năng đã nghiệm thu','Some functions commissioned') :
        l('Chưa có xác nhận','Unconfirmed'), data.safety?.hardware_accepted === true ? 'blue' : ''],
    [l('Quyền trong SolarOne','SolarOne access'),
      !ui.operator() || data.safety?.scope_control_allowed === false ? l('Chỉ xem','View only') :
        data.safety?.scope_control_allowed === true ? l('Có phạm vi điều khiển','Control scope granted') :
          l('Chưa có thông tin','Unavailable'), ''],
    [l('Công tắc gửi lệnh máy chủ','Server command setting'),
      data.safety?.controller_writes_enabled === true ? l('Đang bật','Enabled') :
        data.safety?.controller_writes_enabled === false ? l('Đang tắt','Disabled') :
          l('Chưa có thông tin','Unavailable'), ''],
  ];
  const missing = data.safety?.missing_identity_fields;
  if (Array.isArray(missing)) {
    const labels = {
      model: l('Model thiết bị', 'Equipment model'),
      logger_model: l('Model bộ ghi', 'Logger model'),
      firmware: l('Firmware', 'Firmware'),
      protocol_version: l('Phiên bản giao thức', 'Protocol version'),
      account_type: l('Loại tài khoản hãng', 'Vendor account type'),
      privilege: l('Quyền phía hãng', 'Vendor privileges'),
      region: l('Vùng tài khoản', 'Account region'),
    };
    const knownGaps = missing.filter(key => Object.hasOwn(labels, key));
    checksView.push([l('Hồ sơ nhận dạng điều khiển', 'Control identity'),
      knownGaps.length ? knownGaps.map(key => labels[key]).join(' · ') :
        missing.length ? l('Thiếu thông tin nhận dạng', 'Identity information missing') :
          l('Đủ trường nhận dạng', 'Identity fields present'), missing.length ? 'warn' : 'good']);
  }
  const count = data.safety?.readback_contract_count;
  if (Number.isInteger(count)) checksView.push([l('Chức năng có đặc tả đọc lại', 'Functions with a readback contract'),
    number(count, 0) + ' / ' + number(capabilities.length, 0), count ? '' : 'warn']);
  const details = e('details','','control-readiness-checks');
  const facts = e('dl');
  for (const [label,value,tone] of checksView) {
    facts.append(div('control-readiness-fact', e('dt',label), e('dd',badge(value,tone))));
  }
  details.append(e('summary',l('Điều kiện gửi lệnh','Command prerequisites')),facts);
  status.append(details);
  return status;
}

// Read-only overview inspector. Reuses the shared preview/confirmation form;
// changing the selection never creates a command or unlocks a capability.
export async function controlCapabilityPreview(ui, deviceId) {
  const {div, e, p, btn, select, field, badge} = ui;
  const data = await ui.api('/control/device-state/' + encodeURIComponent(deviceId));
  const capabilities = data.intent_capabilities || [];
  const root = div('overview-control-inspector');
  if (!capabilities.length) return div('overview-control-inspector',
    p(l('Chưa có cấu hình điều khiển cho thiết bị này.', 'No control profile for this device.')));
  const choice = select(capabilities.map(c => [c.intent, t(c.intent)]), capabilities[0].intent);
  const body = div('overview-control-state');
  function draw() {
    const capability = capabilities.find(c => c.intent === choice.value);
    const available = canPreview(data, capability);
    body.replaceChildren(div('fact', e('span', l('Khả năng điều khiển', 'Control capability')),
      badge(available ? l('Có thể xem trước', 'Preview available') : l('Chưa sẵn sàng', 'Not ready'),
        available ? 'good' : 'warn')),
      p(available ? l('Xem lại giá trị trước khi xác nhận gửi.', 'Review values before confirming the command.') :
        controlSummary(data, capability), 'small muted'));
    const device = (ui.state.fleet.devices || []).find(d => d.id === deviceId);
    if (available && ui.operator() && data.safety?.scope_control_allowed !== false && device) body.append(btn(l('Xem trước thay đổi', 'Preview change'),
      () => ui.controlForm(device, capability), 'secondary'));
  }
  choice.onchange = draw;
  root.append(field(l('Thao tác cần xem', 'Action to inspect'), choice), body);
  draw();
  return root;
}

export function controlReviewAction(ui, equipment, data, canOpen) {
  const {state, operator, go} = ui;
  if (!equipment || !operator() || data.safety?.scope_control_allowed !== true) return null;
  const {device} = equipment;
  const scope = [state.me?.user?.id, state.site, state.page, state.section, state.tab];
  const inScope = () => scope.every((value, index) =>
    value === [state.me?.user?.id, state.site, state.page, state.section, state.tab][index]) &&
    state.fleet.devices.some(row => row.id === device.id && row.site_id === device.site_id);
  return capability => {
    if (!canOpen() || !inScope()) return;
    createMaintenanceWorkspace(ui).newJob(record => {
      if (!inScope()) return;
      state.site = device.site_id;
      return go('incidents', record.id, 'jobs');
    }, '', '', equipment, capability?.intent ? t(capability.intent) : '');
  };
}

// All actual commands use the shared capability form, preview and confirmation engine.
export function controlTaskCard(ui, device, data, review) {
  const {div, p, e, btn, card, badge, controlForm, operator} = ui;
  const capabilities = data.intent_capabilities || [];
  const equipmentTitle = equipmentCatalog(ui.state?.fleet?.devices || [device], ui.state?.fleet?.sites || []).find(row=>row.device.id===device.id)?.title || device.name || l('Thiết bị','Equipment');
  const hasModes = data.mode_settings_available && ui.api && ui.table;
  const groups = [
    ['home', l('Chế độ làm việc', 'Work modes'), l('Tự dùng, dự phòng và TOU', 'Self use, backup and TOU'), ['SET_WORK_MODE','SET_SELF_CONSUMPTION']],
    ['gridTower', l('Điện lưới', 'Grid settings'), l('Phát lưới và giới hạn mua điện', 'Export and import limits'), ['SET_ZERO_EXPORT','SET_EXPORT_LIMIT','SET_GRID_IMPORT_LIMIT','SET_PEAK_SHAVING']],
    ['battery', l('Mức pin', 'Battery levels'), l('SOC tối thiểu và mức dự phòng', 'Minimum SOC and reserve'), ['SET_RESERVE_SOC','SET_MIN_SOC','SET_SHUTDOWN_SOC','SET_RESTART_SOC']],
    ['battery', l('Giới hạn sạc/xả', 'Charge/discharge limits'), l('Dòng điện và công suất', 'Current and power'), ['SET_MAX_CHARGE_CURRENT','SET_MAX_DISCHARGE_CURRENT','SET_MAX_CHARGE_POWER','SET_MAX_DISCHARGE_POWER']],
    ['bolt', l('Sạc tức thời', 'Immediate charging'), l('SOC đích và công suất sạc', 'Target SOC and charging power'), ['SET_IMMEDIATE_CHARGE_END_SOC','SET_IMMEDIATE_CHARGE_POWER_PERCENT']],
    ['calendar', l('Lịch sạc/xả', 'Charge/discharge schedule'), l('Khung giờ sử dụng pin', 'Battery time slots'), ['SET_TOU','ENABLE_TOU','DISABLE_TOU']],
    ['bolt', l('Sạc từ lưới', 'Grid charging'), l('Cho phép sạc và sạc theo yêu cầu', 'Allow charging and charge on demand'), ['ENABLE_GRID_CHARGE','DISABLE_GRID_CHARGE','FORCE_CHARGE']],
    ['battery', l('Xả theo yêu cầu', 'On-demand discharge'), l('Bắt đầu hoặc kết thúc xả', 'Start or stop discharge'), ['FORCE_DISCHARGE','STOP_FORCE_OPERATION']],
    ['shield', l('Điện dự phòng', 'Backup supply'), l('Nguồn điện khi mất lưới', 'Supply during grid outages'), ['SET_BACKUP_EPS']],
    ['home', l('Phụ tải thông minh', 'Smart loads'), l('Thiết lập phụ tải', 'Load settings'), ['SET_SMART_LOAD']],
    ['device', l('Máy phát điện', 'Generator'), l('Chính sách và đồng hồ điện', 'Policy and meter'), ['SET_GENERATOR_POLICY','SET_GENERATOR_METER']],
  ];
  const used = new Set(groups.flatMap(g => g[3]));
  groups.push(['settings',l('Thiết lập khác','Other settings'),l('Thông số điện và thiết bị','Electrical and equipment settings'),
    capabilities.filter(c=>!used.has(c.intent)).map(c=>c.intent)]);
  const root = card(l('Các chức năng điều khiển', 'Control functions'));
  root.classList.add('control-primary');
  const context = () => JSON.stringify([ui.state?.epoch, ui.state?.site, ui.state?.me?.user?.id, location.hash]);
  const owner = context();
  const taskCards = div('control-task-cards');
  const openGroup = async (group, rows, trigger) => {
    if (!root.isConnected || context() !== owner) return;
    // Release the expanded card's keyboard trap before opening a native modal.
    if (expandedPanel() === root) await togglePanelExpansion(root);
    if (!root.isConnected || context() !== owner) return;
    const [glyph, title] = group;
    const content = div('control-settings-body');
    const identity = div('control-panel-equipment', div('control-task-icon', icon(glyph)), div('control-panel-equipment-copy',
      e('strong', equipmentTitle),
      e('span', [device.brand, device.model].filter(Boolean).join(' · '), 'small muted')));
    content.append(identity);
    const index = groups.indexOf(group);
    const relevantScopes = [['cloud-system'], ['cloud-system'], ['cloud-battery', 'battery'],
      ['cloud-battery', 'battery'], ['battery'], ['cloud-tou', 'cloud-system'], ['cloud-tou', 'cloud-system']][index] || [];
    const liveScope = relevantScopes.find(scope => data.configuration_read_scopes?.includes(scope));
    if (liveScope && ui.api && ui.table) content.append(configurationInspection(
      ui, device.id, liveScope, null, device, {autoRead:true, fixedScope:true},
    ));
    if (group === groups[0] && hasModes) {
      const modes = configuredModes(ui,device.id,{autoRead:true}); modes.open = true;
      content.append(modes);
    }
    const options = div('control-function-choices');
    options.setAttribute('role','group'); options.setAttribute('aria-label',l('Chọn thiết lập','Choose a setting'));
    const actionBody = div('control-action-body');
    actionBody.setAttribute('aria-live','polite');
    const buttons = [];
    let panel, handoff = false;
    const current = () => root.isConnected && context() === owner;
    const draw = capability => {
      for (const [button, intent] of buttons) button.setAttribute('aria-pressed',String(intent === capability.intent));
      const available = canPreview(data,capability);
      actionBody.dataset.available = String(available);
      actionBody.replaceChildren(e('h3',t(capability.intent)),
        badge(available ? l('Có thể xem trước','Preview available') : l('Chưa khả dụng','Unavailable'), available?'good':'neutral'),
        p(available ? l('Thiết lập giá trị và kiểm tra thay đổi trước khi gửi.','Set values and review the change before sending.')
          : controlExplanation(data, capability), 'muted'));
      const preview = btn(l('Xem trước thay đổi','Preview change'), () => {
        if (!current()) { panel.close(); return; }
        if (canPreview(data,capability) && operator() && data.safety?.scope_control_allowed !== false) { handoff=true; panel.close(); controlForm(device,capability); }
      },'primary');
      preview.disabled = !available || !operator() || data.safety?.scope_control_allowed === false;
      if (!available && review) {
        actionBody.append(btn(l('Lập phiếu kiểm tra điều khiển', 'Create control review work order'), () => {
          if (!current()) { panel.close(); return; }
          handoff = true;
          panel.close();
          review(capability);
        }, 'secondary'));
      } else if (available) actionBody.append(preview);
      if (available && (!operator() || data.safety?.scope_control_allowed === false)) actionBody.append(p(l('Tài khoản này chỉ có quyền xem.','This account has view-only access.'),'small muted'));
      if (data.safety?.controller_writes_enabled === false) actionBody.append(
        div('control-readonly-state',icon('lock'),e('span',l('Chỉ xem trước · gửi lệnh đang tắt','Preview only · sending is disabled'))));
    };
    for (const capability of rows) {
      const button = btn('', () => { if (current()) draw(capability); else panel.close(); }, 'control-function-choice');
      button.dataset.intent = capability.intent;
      button.append(e('span',t(capability.intent)),icon('chevronRight'));
      buttons.push([button,capability.intent]); options.append(button);
    }
    if (rows.length) {
      if (group === groups[0] && hasModes && !rows.some(c => canPreview(data,c))) {
        const locked = e('details', '', 'control-extra-settings');
        locked.append(e('summary', l('Khả năng thay đổi', 'Change availability')), options, actionBody);
        content.append(locked);
      } else {
        content.append(options,actionBody);
      }
      draw(rows.find(c=>canPreview(data,c)) || rows[0]);
    }
    panel = openSidePanel(ui,title,content);
    panel.classList.add('control-settings-panel');
    trigger.setAttribute('aria-expanded','true');
    // Route/scope changes invalidate this target, including an underlying device
    // dialog being replaced. Never leave a detached target's control panel active.
    const invalidate = () => { if (!current()) panel.close(); };
    const observer = new MutationObserver(invalidate);
    observer.observe(document.body,{childList:true,subtree:true});
    window.addEventListener('hashchange',invalidate);
    panel.addEventListener('close',()=>{
      observer.disconnect(); window.removeEventListener('hashchange',invalidate);
      trigger.setAttribute('aria-expanded','false');
      if (!handoff && current() && !document.querySelector('.side-panel[open]')) trigger.focus();
    },{once:true});
  };
  for (const group of groups) {
    const [glyph,title,subtitle,intents] = group;
    const rows = capabilities.filter(c=>intents.includes(c.intent));
    if (!rows.length && !(group === groups[0] && hasModes)) continue;
    const button = btn('',()=>openGroup(group,rows,button),'control-task-card control-group-card');
    button.dataset.intents = rows.map(c=>c.intent).join(' ');
    button.setAttribute('aria-label',l('Mở thiết lập: ','Open settings: ')+title);
    button.setAttribute('aria-haspopup','dialog'); button.setAttribute('aria-expanded','false');
    const available = rows.some(c=>canPreview(data,c));
    if (group === groups[0] && hasModes) button.classList.add('control-reported-card');
    button.dataset.tone = ['battery','bolt'].includes(glyph) ? 'storage' :
      ['gridTower','calendar'].includes(glyph) ? 'grid' : 'standard';
    button.append(div('control-task-icon',icon(glyph)),div('control-task-copy',e('strong',title),e('span',subtitle,'small muted'),
      available?e('small',l('Có thể thiết lập','Setup available'),'control-task-state'):null),icon('chevronRight'));
    taskCards.append(button);
  }
  root.append(controlReadiness(ui, data, capabilities));
  if (data.operating_mode_available && ui.api) root.append(operatingMode(ui,device.id,{autoRead:true}));
  root.append(taskCards);
  if (!taskCards.childElementCount) root.append(p(controlSummary(data),'muted'));
  return root;
}

export async function renderControlMainWorkspace(ui) {
  const { state, div, p, e, btn, card, table, select, field, badge, notice, api, go, controlForm, operator } = ui;
  const root = div("stack control-workspace-root");
  const equipment = equipmentCatalog(state.fleet.devices, state.fleet.sites).filter(row => !state.site || row.device.site_id === state.site);
  const devices = equipment.map(row => row.device);
  const deviceId = state.controlDeviceId && devices.some(d => d.id === state.controlDeviceId)
    ? state.controlDeviceId : (devices.find(d => /INVERTER|ENERGY_STORAGE_INTEGRATED_CABINET/.test(d.type || '')) || devices[0])?.id;
  if (!deviceId) {
    root.append(notice("Chưa có thiết bị trong phạm vi đã chọn.", "No devices in the selected scope."));
    return root;
  }
  const picker = select(equipment.map(row => [row.device.id, row.label + (state.site ? '' : ' · ' + row.site)]), deviceId);
  picker.onchange = () => { state.controlDeviceId = picker.value; ui.render(); };
  const pickerField = field(l("Thiết bị điều khiển", "Control device"), picker);
  root.append(pickerField);
  let data;
  try { data = await api("/control/device-state/" + encodeURIComponent(deviceId)); }
  catch {
    root.append(notice('Chưa đọc được trạng thái điều khiển. Vui lòng thử lại.',
      'Control state is unavailable. Try again.', true),
      btn(l('Thử lại', 'Try again'), () => ui.render(), 'secondary'));
    return root;
  }
  const device = devices.find(d => d.id === deviceId);
  const scope = equipment.find(row => row.device.id === deviceId);
  const reported = reportedIdentity(ui, data.device.reported_information);
  const identityDetails = e('details','','control-device-information');
  identityDetails.append(e('summary',l('Thông tin thiết bị','Equipment information')),reported.root);
  const serial = p(data.device.serial_number || '—','small muted control-equipment-serial');
  serial.title = data.device.serial_number || '—';
  const identity=div('control-identity',pickerField,div('control-equipment-emblem',icon('device')),
    div('control-equipment-copy',e('h2',scope?.title || l('Thiết bị','Equipment')),
      p([scope?.site, data.device.brand, data.device.model].filter(Boolean).join(' · '),'muted')), serial,
    badge(t(data.device.status || 'UNKNOWN')),
    btn(l('Chi tiết thiết bị','Equipment details'),()=>ui.deviceDetail(deviceId),'secondary'),identityDetails);
  const shortcuts = div('control-shortcuts');
  const shortcutsHeading = e('h2', l('Nhật ký & kế hoạch', 'Journal & planning'));
  const createReview = controlReviewAction(ui, scope, data, () => root.isConnected);
  const action = controlTaskCard(ui, device, data, createReview);
  const navigation = [
    ['report', l('Nhật ký điều khiển', 'Command journal'), () => go('operations', 'journal')],
    ['calendar', l('Lịch sạc/xả', 'Charge/discharge schedule'), () => go('operations', 'schedules')],
    ['layers', l('Nhiều thiết bị', 'Multiple devices'), () => go('operations', '', 'rollouts')],
  ];
  if (createReview) {
    navigation.unshift(['tool', l('Lập phiếu kiểm tra điều khiển', 'Create control review work order'), () => createReview()]);
  }
  for (const [glyph, label, navigate] of navigation) {
    const shortcut = btn('', navigate, 'control-shortcut');
    shortcut.append(icon(glyph), e('span', label), icon('chevronRight'));
    shortcuts.append(shortcut);
  }
  const planning = div('control-planning', shortcutsHeading, shortcuts);
  root.append(div('control-overview-layout', identity, action, planning));

  const diagnostics = e('details', '', 'control-diagnostics');
  const readScopes = data.configuration_read_scopes || [];
  const inspectionScope = readScopes.includes('cloud-system') && !readScopes.includes('battery')
    ? 'cloud-system' : 'battery';
  diagnostics.append(e('summary', l('Chẩn đoán & thông tin kỹ thuật', 'Diagnostics & technical information')),
    p(['not_implemented', 'partial'].includes(data.control_implementation) ? controlExplanation(data) :
      l('Trạng thái tích hợp không thay thế kiểm tra trước khi gửi. Mỗi thay đổi vẫn đi qua bước xem trước và xác nhận.',
        'Integration status does not replace pre-send checks. Every change still requires preview and confirmation.'), 'muted'),
    card(l('Đọc cấu hình kết nối', 'Inspect connection settings'), configurationInspection(
      ui, deviceId, inspectionScope, reported.update, device, {autoRead: true},
    )));
  const readings = card(l("Số đo hiện tại", "Current readings"),
    table([l("Thông số", "Metric"), l("Giá trị", "Value")],
      Object.entries(data.telemetry || {}).map(([key, value]) => [t(key), typeof value === "number" ? number(value) : t(value ?? "—")])));
  readings.classList.add('control-readings');
  const reportedReadings = reportedControlReadings(ui, data.device);
  diagnostics.append(readings);
  if (reportedReadings) diagnostics.append(reportedReadings);
  root.append(diagnostics);
  if (state.tab === "advanced" || state.tab === "pq_dispatch") {
    const result = await api("/devices/" + encodeURIComponent(deviceId) + "/native-config-groups");
    diagnostics.open = true;
    diagnostics.append(card(l("Nhóm cấu hình hãng / OEM", "Vendor / OEM settings"),
      table([l("Nhóm", "Group"), l("Trạng thái", "State"), l("Giải thích", "Reason")],
        (result.groups || []).map(g => [g.label?.[state.lang || "vi"] || l('Nhóm khác','Other group'), t(g.state || 'UNKNOWN'), controlExplanation(data)]))));
  }
  if (state.tab === "safety_gates") {
    const result = await api("/control/safety-quarantine");
    root.append(card(l("Lệnh chưa rõ kết quả", "Commands with unknown outcomes"),
      table([l("Thiết bị", "Device"), l("Trạng thái", "State")],
        (result.devices || []).map(d => [d.device_id, d.status || "TIMEOUT"]))));
  }

  const engineering = e("details", "", "engineering-tools");
  engineering.append(e("summary",l("Công cụ kỹ sư · tính toán tham khảo", "Engineering tools · advisory calculations")));
  root.append(engineering);

  // 30-BRAND MODBUS FC06/FC16 COMMAND PACKET GENERATOR
  const translatorContainer = div("stack");
  const brandList = [
    ["goodwe", "GoodWe"], ["sungrow", "Sungrow"], ["deye", "Deye"], ["huawei", "Huawei FusionSolar"],
    ["solis", "Solis"], ["growatt", "Growatt"], ["victron", "Victron Energy"], ["fronius", "Fronius"],
    ["solaredge", "SolarEdge"], ["sma", "SMA Solar"], ["sofar", "Sofar Solar"], ["solax", "SolaX Power"],
    ["alphaess", "AlphaESS"], ["foxess", "FoxESS"], ["givenergy", "GivEnergy"], ["hoymiles", "Hoymiles"],
    ["sigenergy", "Sigenergy"], ["srne", "SRNE Solar"], ["tesla", "Tesla Powerwall"]
  ];
  const detectedBrand = (device.identity?.vendor || device.brand || '').toLowerCase();
  const brandPicker = select([['', l('Chọn hãng để tham khảo', 'Select a reference vendor')], ...brandList],
    brandList.find(([b]) => detectedBrand === b)?.[0] || '');
  const modePicker = select([
    ["self_consumption", l("Tự dùng tối đa (Self-consumption)", "Self-consumption")],
    ["backup_ups", l("Dự phòng mất điện (Backup UPS)", "Backup UPS")],
    ["peak_shaving", l("Cắt đỉnh phụ tải (Peak shaving)", "Peak shaving")],
    ["force_charge_grid", l("Sạc cưỡng bức từ lưới (Force charge)", "Force charge grid")],
    ["feed_in_priority", l("Ưu tiên phát lưới (Feed-in priority)", "Feed-in priority")],
    ["force_discharge_export", l("Xả pin phát lưới (Force discharge)", "Force discharge export")],
  ], "self_consumption");

  const powerInput = ui.input("number", ""); powerInput.step = "500";
  const exportLimitInput = ui.input("number", ""); exportLimitInput.step = "500";

  const generatePacketBtn = btn(l("Biên dịch gói lệnh Modbus FC06/FC16", "Compile Modbus FC06/FC16 Packet"), async () => {
    if (!brandPicker.value) {
      translatorContainer.replaceChildren(p(l('Chọn hãng trước khi xem gói tham khảo.', 'Select a vendor before viewing reference packets.')));
      return;
    }
    translatorContainer.replaceChildren(p(l('Đang tạo gói tham khảo…', 'Preparing reference packets…')));
    try {
      const res = await api("/vendor-translator/translate-command", {
        vendor: brandPicker.value,
        slave_id: 1,
        work_mode: modePicker.value,
        power_w: powerInput.value.trim() ? Number(powerInput.value) : null,
        export_limit_w: exportLimitInput.value.trim() ? Number(exportLimitInput.value) : null,
      });

      const reqs = res.modbus_requests || [];
      const packetTable = table(
        [l("Slave ID", "Slave ID"), l("Mã hàm", "Function"), l("Địa chỉ thanh ghi", "Register Address"), l("Giá trị nạp", "Word Values"), l("Ý nghĩa lệnh", "Description")],
        reqs.map(r => [
          r.slave_id,
          badge(r.function_code === 16 ? "FC16 (Write Multiple)" : "FC06 (Write Single)", "blue"),
          e("code", `0x${Number(r.register_address).toString(16).toUpperCase().padStart(4, '0')} (${r.register_address})`),
          e("b", JSON.stringify(r.values)),
          r.description
        ])
      );

      translatorContainer.replaceChildren(
        notice(
          `Đã tạo ${reqs.length} gói tham khảo. Chưa xác nhận tương thích với thiết bị hoặc giới hạn vận hành an toàn.`,
          `${reqs.length} reference packets prepared. Device compatibility and safe operating limits are not established.`
        ),
        packetTable,
        p(l("Pa-két tham khảo, chưa gửi tới thiết bị. Điều khiển thật cần tính năng đã xác minh và bước xem trước ở trên.",
          "Reference packets only; not sent. Actual control requires a verified capability and the preview workflow above."))
      );
    } catch {
      translatorContainer.replaceChildren(p(l(
        'Không có gói tham khảo phù hợp. Chọn hãng chưa đủ xác định giao thức và thanh ghi; chưa gửi lệnh tới thiết bị.',
        'No applicable reference packet is available. Vendor selection does not establish the protocol or registers; no device command was sent.'
      ), "bad"));
    }
  });

  engineering.append(card(
    l('Gói Modbus tham khảo · không gửi thiết bị', 'Reference Modbus packets · no device delivery'),
    p(l('Công cụ kỹ thuật không gắn với thiết bị đang chọn. Chọn hãng không xác minh model, firmware hoặc địa chỉ thanh ghi.',
        'This technical tool is not bound to the selected device. Choosing a vendor does not verify model, firmware or register addresses.')),
    div("form-grid",
      field(l("Hãng biến tần / Thiết bị", "Vendor / Equipment"), brandPicker),
      field(l("Chế độ vận hành (Work Mode)", "Target Work Mode"), modePicker),
      field(l("Công suất đặt (W)", "Power Setpoint (W)"), powerInput),
      field(l("Giới hạn phát lưới (W)", "Export Limit (W)"), exportLimitInput)
    ),
    generatePacketBtn,
    translatorContainer
  ));

  const generatorFields = "specs {rated_power_kw, min_loading_ratio, optimal_loading_ratio, max_loading_ratio, fuel_idle_liters_per_hour, fuel_slope_liters_per_kwh, crank_time_seconds, warmup_time_seconds, cooldown_time_seconds, min_run_time_seconds, auto_start_soc_threshold, auto_stop_soc_threshold}; ";
  engineering.append(advisoryCalculator(ui, "Genset dispatch estimate", "/genset/evaluate-dispatch",
    generatorFields + "initial_state, elapsed_in_state_seconds, cumulative_run_seconds, microgrid_load_kw, battery_soc_pct, is_grid_available, battery_max_charge_kw, battery_max_discharge_kw, dt_seconds"));
  engineering.append(advisoryCalculator(ui, "Black-start scenario", "/genset/black-start-sequence",
    generatorFields + "observations [{bus_voltage_v, pv_frequency_hz, critical_load_kw}]. Scenario only; hardware acknowledgements are not verified."));

  return root;
}
