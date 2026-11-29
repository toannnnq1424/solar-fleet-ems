import { wideTable, tableColumnPicker, replaceKeepingTablePosition } from './wide-table.js';
import { l, t, date, number, language } from "./i18n.js";
import { icon } from "./icons.js";
import { renderModelLibrary } from "./model-workspace.js";
import { equipmentPower, equipmentSoc } from './device-report.js';
import { equipmentCatalog, equipmentTypeLabel, equipmentFamily } from './equipment-labels.js';
import { configurationInspection } from './configuration-inspection.js';
import { equipmentModel, reportedModel } from './reported-identity.js';
import { attachSystemReadingRefresh } from './topology-view.js';
import { directoryStatusFilter, equipmentConnectionStatus } from './directory-status.js';
import { networkWorkspace } from './network-workspace.js';
import { vendorDocumentation } from './vendor-documentation.js';
import { equipmentFirmwareWorkspace } from './equipment-firmware-matrix.js';
import { equipmentDisplayStatus, paintStatusBadge } from './account-connection-state.js';
import { assetDirectorySort } from './fleet-plant-directory.js';
import { measurementFresh, vendorReceiptFresh } from './vendor-freshness.js';

const mainTabs = new Set(['inspector', 'protocols', 'native_config', 'health', 'firmware']);
const recordTabs = {
  network_profile: 'network_profile',
  topology: 'network_profile',
  document: 'document',
  firmware_request: 'firmware',
};
const inventoryVendor = device => device.brand?.trim() || device.vendor?.trim() || null;

// Match the displayed equipmentPower source and its deadline.
function inventoryPower(device, now) {
  const battery = ['bank', 'battery', 'rack'].includes(equipmentFamily(device.type));
  const meter = equipmentFamily(device.type) === 'meter';
  const channel = device.reading_channels?.power_kw;
  if (!battery && !meter && Number.isFinite(device.power_kw) && measurementFresh(channel, now)) {
    return {value: device.power_kw, expires: Date.parse(channel.valid_until)};
  }
  const report = device.vendor_report;
  const receipt = device.vendor_receipt;
  const value = battery ? report?.battery_power_kw : meter ? report?.meter_ac_kw : [
    report?.ac_kw, Number.isFinite(report?.received_pv_input_w) ? report.received_pv_input_w / 1000 : report?.pv_dc_kw,
  ].find(Number.isFinite);
  return Number.isFinite(value) && vendorReceiptFresh(receipt, now)
    ? {value, expires: Date.parse(receipt.receipt_valid_until)} : {value: null, expires: Infinity};
}

export function deviceWorkspaceRoute(section, tab) {
  const key = section === 'main' ? tab : section;
  if (Object.hasOwn(recordTabs, key)) return [key, ''];
  return ['main', mainTabs.has(key) ? key : ''];
}

export function deviceWorkspaceNavigation({state, e, go}) {
  const active = recordTabs[state.section] || state.tab || 'inventory';
  const nav = e('nav', '', 'overview-subtabs device-workspace-tabs');
  nav.setAttribute('aria-label', l('Không gian thiết bị', 'Equipment workspace'));
  for (const [id, label] of [
    ['inventory', l('Danh mục thiết bị', 'Device Inventory')],
    ['inspector', l('Kiểm tra kỹ thuật', 'Technical inspection')],
    ['protocols', l('Công cụ kỹ sư', 'Engineering tools')],
    ['native_config', l('Tham số theo thiết bị', 'Device parameters')],
    ['health', l('Sức khỏe & Độ tin cậy', 'Health & Reliability')],
    ['firmware', l('Phần mềm thiết bị', 'Equipment software')],
    ['network_profile', l('Bộ thu thập & mạng', 'Collectors & network')],
    ['document', l('Tài liệu', 'Documents')],
  ]) {
    const button = e('button', label, 'overview-subtab-btn' + (active === id ? ' active' : ''));
    button.type = 'button';
    button.setAttribute('aria-pressed', String(active === id));
    const [section, tab] = deviceWorkspaceRoute('main', id);
    button.onclick = () => go('devices', tab, section);
    nav.append(button);
  }
  return nav;
}

export function renderDeviceRecords(ui, records) {
  const {state, div, p, e, card, table, select, field, btn, api, go, deviceDetail} = ui;
  const section = state.section;
  if (section === 'firmware_request') return div('stack',
    btn(l('Xem phiên bản đã ghi nhận', 'View installed versions'), () => go('devices', 'firmware'), 'secondary'),
    records);
  if (section !== 'network_profile' && section !== 'document') return records;

  const scope = state.site;
  const sites = state.fleet.sites.filter(site => !scope || site.id === scope);
  const siteIds = new Set(sites.map(site => site.id));
  const equipment = equipmentCatalog(state.fleet.devices.filter(device => siteIds.has(device.site_id)), sites);

  if (section === 'document') {
    const user = state.me.user.id;
    if (state.deviceDocumentPreferences?.user !== user) {
      state.deviceDocumentPreferences = {user, byScope: new Map()};
    }
    const {byScope} = state.deviceDocumentPreferences;
    const chosen = byScope.get(scope);
    const available = new Set(equipment.map(entry => entry.device.id));
    if (!available.has(chosen)) byScope.delete(scope);
    const onlyDevice = equipment.length === 1 ? equipment[0].device.id : '';
    const picker = select([
      ...(onlyDevice ? [] : [['', l('Chọn thiết bị', 'Choose equipment')]]),
      ...equipment.map(({device, label, site}) => [device.id, scope ? label : label + ' · ' + site]),
    ], onlyDevice || byScope.get(scope) || '');
    picker.disabled = available.size <= 1;
    const manuals = div('stack');
    function showManuals() {
      const id = picker.value;
      if (available.has(id)) {
        if (!onlyDevice) byScope.set(scope, id);
        manuals.replaceChildren(vendorDocumentation(ui, id));
      } else {
        byScope.delete(scope);
        manuals.replaceChildren();
      }
    }
    picker.onchange = showManuals;
    showManuals();
    return div('stack', field(l('Tài liệu hãng theo thiết bị', 'Vendor documentation by equipment'), picker),
      manuals, records);
  }

  const collectors = equipment.filter(({device, group}) => group === 'logger' || device.type === 'COLLECTOR');
  const includeInventoryClock = collectors.some(({device}) => device.inventory_observation?.source_timestamp);
  const summary = card(l('Logger và bộ thu thập trong danh mục', 'Logger and collector equipment'),
    collectors.length ? table([t('name'), t('plants'), l('Model', 'Model'),
      ...(includeInventoryClock ? [l('Lần cập nhật phía hãng', 'Last vendor update')] : []), l('Thao tác', 'Actions')],
      collectors.map(({device, label, site}) => [
        label, site, device.inventory_observation?.product_code
          ? div('stack gap-xs', equipmentModel(ui, device), e('small', l('Mã sản phẩm hãng ', 'Vendor product code ') +
            device.inventory_observation.product_code, 'muted'))
          : equipmentModel(ui, device),
        ...(includeInventoryClock ? [device.inventory_observation?.source_timestamp ?
          date(device.inventory_observation.source_timestamp) : '—'] : []),
        div('row wrap gap-sm',
          btn(l('Chi tiết', 'Details'), () => deviceDetail(device.id), 'secondary'),
          btn(l('Tài liệu hãng', 'Vendor documentation'), () => deviceDetail(device.id, 'documents'), 'secondary')),
      ])) : p(l('Chưa có logger hoặc bộ thu thập trong phạm vi này.', 'No loggers or collectors in this scope.')),
    includeInventoryClock ? p(l('Giờ do hãng ghi nhận trong danh mục bộ thu thập.',
      'Time reported by the vendor in its collector inventory.'), 'muted') : null,
    btn(l('Kết nối thiết bị đã khai báo', 'Recorded equipment connections'),
      () => go('devices', '', 'topology'), 'secondary'));
  const network = div('stack');
  records.tabIndex = -1;
  const root = div('stack', summary, network, records);
  if (!scope || !siteIds.has(scope)) {
    network.append(p(l('Chọn nhà máy ở thanh trên để xem trạng thái mạng.',
      'Select a plant in the top bar to view network status.')));
    return root;
  }
  const user = state.me.user.id;
  const current = () => network.isConnected && state.me?.user.id === user &&
    state.section === 'network_profile' && state.site === scope;
  async function loadNetwork() {
    const loading = p(l('Đang tải trạng thái mạng…', 'Loading network status…'));
    loading.setAttribute('role', 'status');
    network.replaceChildren(loading);
    network.setAttribute('aria-busy', 'true');
    try {
      const data = await api('/sites/' + encodeURIComponent(scope) + '/network-status');
      if (!current()) return;
      if (data?.site_id !== scope) throw new Error('network_site_mismatch');
      network.replaceChildren(networkWorkspace({...ui, go(page, tab, section) {
        if (page === 'devices' && section === 'network_profile') {
          records.focus();
          return;
        }
        return go(page, tab, section);
      }}, scope, data));
    } catch {
      if (!current()) return;
      const error = p(l('Chưa tải được trạng thái mạng.', 'Could not load network status.'), 'bad');
      error.setAttribute('role', 'alert');
      network.replaceChildren(error, btn(l('Thử lại', 'Try again'), loadNetwork, 'secondary'));
    } finally {
      network.setAttribute('aria-busy', 'false');
    }
  }
  queueMicrotask(loadNetwork);
  return root;
}

export async function renderDevicesMainWorkspace(ui) {
  const { state, e, div, p, btn, badge, card, table, select, input, field, fact, notice, showDialog, closeDialog, api, go, sites, deviceDetail } = ui;
  const button = (...args) => btn(...args);
  const container = div("stack device-workspace-container");

  const plantScope = state.site;
  const rawTab = state.tab || 'inventory';
  if (rawTab === 'firmware') {
    container.append(equipmentFirmwareWorkspace(ui));
    return container;
  }
  const activeProtocolKey = state.selectedProtocol || 'solis_mqtt';
  const scopeQuery = plantScope ? '?site_id=' + encodeURIComponent(plantScope) : '';
  const usesReadings = rawTab !== 'inspector' && rawTab !== 'native_config';
  const overviewData = usesReadings ? await api('/fleet/devices-overview' + scopeQuery) : {
    devices: state.fleet.devices.filter(device => !plantScope || device.site_id === plantScope),
    sites: state.fleet.sites,
  };

  const protocolTabs = [
    ["solis_mqtt", l("Solis MQTT & HA (Cầu nối)", "Solis MQTT & HA Bridge")],
    ["goodwe_sems", l("GoodWe SEMS Portal (Cloud)", "GoodWe SEMS Portal (Cloud)")],
    ["growatt_sph", l("Growatt SPH Hybrid (TOU & BMS)", "Growatt SPH Hybrid (TOU & BMS)")],
    ["solis_hybrid", l("Solis Hybrid S6 (Lưu trữ & TOU)", "Solis Hybrid S6 (Storage & TOU)")],
    ["deye_hybrid", l("Deye Hybrid SUN (Lưu trữ & 6-Slot TOU)", "Deye Hybrid SUN (Storage & 6-Slot TOU)")],
    ["solarman_v5", l("Solarman V5 (Cổng 8899)", "Solarman V5 Protocol (Port 8899)")],
    ["smartess_local", l("SmartESS / Eybond (Wifi & P17)", "SmartESS / Eybond (Wifi & P17)")],
    ["growatt_cloud", l("Growatt Cloud (OpenAPI V1)", "Growatt Cloud (OpenAPI V1)")],
    ["eybond_esp", l("ESP EyeBond (Bridge & PI30)", "ESP EyeBond (Bridge & PI30)")],
    ["goodwe_local", l("GoodWe Modbus UDP (Local)", "GoodWe Modbus UDP (Local)")],
    ["huawei_sun2000", l("Huawei SUN2000 (LUNA2000 & TOU)", "Huawei SUN2000 (LUNA2000 & TOU)")],
    ["solarman_profiles", l("Hồ sơ Solarman (Đa hãng)", "Solarman Profiles (Multi-Vendor)")],
    ["sungrow_shx", l("Sungrow SHx Hybrid (Modbus TCP)", "Sungrow SHx Hybrid (Modbus TCP)")],
    ["deye_mqtt", l("Deye & SunSynk (Cầu nối MQTT)", "Deye & SunSynk (MQTT Bridge)")],
    ["community_optimizer", l("Tối ưu hóa khối Modbus (10 Profile)", "Modbus Block Optimizer (10 Profiles)")],
  ];
  const isProtocolTab = rawTab === 'protocols';
  const currentTab = isProtocolTab ? activeProtocolKey : rawTab;

  if (isProtocolTab) {
    const protoSelect = e("select", "", "select-filter protocol-selector");
    protocolTabs.forEach(([k, label]) => {
      const opt = new Option(label, k);
      if (k === activeProtocolKey) opt.selected = true;
      protoSelect.append(opt);
    });
    protoSelect.setAttribute('aria-label', l('Giao thức cần kiểm tra','Protocol to inspect'));
    protoSelect.onchange = () => {
      state.selectedProtocol = protoSelect.value;
      ui.render();
    };

    const protoToolbar = div("protocol-subbar row align-center gap-sm wrap",
      icon("activity"),
      e("b", l("Công cụ kiểm định & giao thức hãng:", "Vendor Protocol & Lab Tool:")),
      protoSelect,
      badge(l("Phòng lab kỹ sư", "Engineering Lab"), "blue")
    );
    container.append(protoToolbar);
  }

  const summary = overviewData.summary || {};
  let equipment = equipmentCatalog(overviewData.devices, overviewData.sites ?? state.fleet.sites);
  let deviceList = equipment.map(row => row.device);
  let labels = new Map(equipment.map(row => [row.device.id, row]));

  const kpiRow = div('overview-kpis device-summary-strip');
  function renderSummary(summary) {
    kpiRow.replaceChildren(
      div('fact', e('span', l('Tổng số thiết bị', 'Total Devices')), e('b', number(summary.total_devices ?? deviceList.length, 0))),
      div('fact', e('span', l('Đang kết nối', 'Connected Online')), badge(number(summary.online_count, 0), summary.online_count > 0 ? 'good' : '')),
      div('fact', e('span', l('Cảnh báo hoạt động', 'Active Warnings')), badge(number(summary.warning_count, 0), summary.warning_count ? 'warn' : summary.warning_count === 0 ? 'good' : '')),
      div('fact', e('span', l('Điều khiển đã xác minh', 'Control verified')), badge(number(summary.commissioned_count, 0), 'blue')),
      div('fact', e('span', l('Chưa xác định kết nối', 'Connection unknown')), e('b', number(summary.unknown_connectivity_count, 0), 'muted')),
    );
    kpiRow.children[3].title = l('Số thiết bị có ít nhất một chức năng điều khiển đã xác minh. Không phải trạng thái đọc dữ liệu hay nghiệm thu toàn bộ thiết bị.',
      'Equipment with at least one verified control capability. Not its monitoring status or whole-device acceptance.');
  }
  renderSummary(summary);
  if (currentTab !== 'inventory' && currentTab !== 'native_config') container.append(kpiRow);

  if (isProtocolTab) {
    const vendorByTool={solis_mqtt:'Solis',goodwe_sems:'GoodWe',growatt_sph:'Growatt',solis_hybrid:'Solis',deye_hybrid:'Deye',solarman_v5:'SOLARMAN',smartess_local:'Eybond',growatt_cloud:'Growatt',eybond_esp:'Eybond',goodwe_local:'GoodWe',huawei_sun2000:'Huawei',sungrow_shx:'Sungrow',deye_mqtt:'Deye'};
    const vendor=vendorByTool[currentTab];
    const matching=deviceList.filter(d=>!vendor||[d.vendor,d.brand].some(v=>String(v||'').toLowerCase()===vendor.toLowerCase()));
    container.append(div('protocol-reference-layout',
      card(l('Thiết bị trong phạm vi','Equipment in scope'),
        p(l('Chọn thiết bị để kiểm tra model và giao thức hỗ trợ.','Choose equipment to review its model and supported protocol.'),'field-help'),
        table([t('name'),l('Hãng / Model','Vendor / Model'),l('Thao tác','Action')],matching.map(d=>[
          d.name||d.serial,[d.vendor,d.model].filter(Boolean).join(' / ')||'—',btn(l('Mở thiết bị','Open equipment'),()=>deviceDetail(d.id))]))),
      card(l('Kiểm tra theo đúng thiết bị','Equipment-specific checks'),
        div('quick-action-list',
          btn(l('Chọn model và giải mã số đo','Select model and decode readings'),()=>go('devices','inspector')),
          btn(l('Quản lý tài khoản hãng','Manage vendor accounts'),()=>go('settings','connections')),
          btn(l('Bộ thu thập tại trạm','On-site collection'),()=>go('reports','agent','main')),
          btn(l('Điều khiển có kiểm tra','Reviewed controls'),()=>go('operations','control'))),
        notice('Chưa hỗ trợ thử kết nối trực tiếp tại đây. Hồ sơ model cho phép xem kế hoạch đọc và giải mã số đo bạn cung cấp.',
          'Live connection testing is unavailable here. Model profiles provide read plans and decode observations you supply.',true))));
    return container;
  }

  // SUB-TAB 1: INVENTORY
  if (currentTab === "inventory") {
    container.classList.add('device-inventory-live-owner');
    const user = state.me?.user?.id;
    const saved = state.deviceInventory?.user === user ? state.deviceInventory : {};
    const narrow = matchMedia('(max-width: 700px)');
    let preferredView = saved.viewMode;
    let viewMode = preferredView || (narrow.matches ? 'card' : 'table');
    let filterType = saved.site === state.site ? saved.type || 'ALL' : 'ALL';
    let filterVendor = saved.site === state.site ? saved.vendor || 'ALL' : 'ALL';

    const searchInput = e("input", "", "input-search");
    searchInput.setAttribute('aria-label', l('Tìm thiết bị','Find equipment'));
    searchInput.setAttribute('enterkeyhint', 'search');
    searchInput.placeholder = l('Tên, nhà máy, model, sê-ri…','Name, plant, model or serial…');
    searchInput.value = saved.site === state.site ? saved.query || '' : '';

    const selType = e("select", "", "select-filter");
    selType.setAttribute('aria-label', l('Loại thiết bị','Equipment type'));
    selType.onchange = () => { filterType = selType.value; renderFilteredDevices(); };

    const selVendor = e("select", "", "select-filter");
    selVendor.setAttribute('aria-label', l('Hãng thiết bị','Equipment vendor'));
    selVendor.onchange = () => { filterVendor = selVendor.value; renderFilteredDevices(); };
    function updateFilters() {
      const update = (control, values, allLabel, selected, label = value => value) => {
        const keys = [...new Set(values.filter(value => value?.trim()))].sort();
        const options = ['ALL', ...keys];
        if (options.length !== control.options.length ||
            options.some((value, index) => value !== control.options[index].value)) {
          control.replaceChildren(new Option(allLabel, 'ALL'), ...keys.map(key => new Option(label(key), key)));
        }
        control.value = keys.includes(selected) ? selected : 'ALL';
        return control.value;
      };
      filterType = update(selType, deviceList.map(d => d.type),
        l('Mọi loại', 'All types'), filterType, equipmentTypeLabel);
      filterVendor = update(selVendor, deviceList.flatMap(d => [d.vendor, d.brand]),
        l('Mọi hãng', 'All vendors'), filterVendor);
    }
    updateFilters();

    const setView = value => { preferredView = viewMode = value; renderFilteredDevices(); };
    const cardBtn = btn(l("Dạng thẻ", "Cards"), () => setView('card'), 'secondary');
    cardBtn.prepend(icon("grid"));
    const tableBtn = btn(l("Dạng bảng", "Table"), () => setView('table'), 'secondary');
    tableBtn.prepend(icon("report"));
    const deviceColumns = [
      {id:'name', label:l('Tên thiết bị','Device Name'), fixed:true},
      {id:'status', label:t('status'), sortable:false},
      {id:'power', label:l('Công suất (kW)','Power (kW)'), sortLabel:l('Công suất thực tế (kW)','Actual power (kW)'), numeric:true},
      {id:'type', label:l('Loại','Type')},
      {id:'vendor', label:l('Hãng sản xuất','Vendor')},
      {id:'model', label:l('Model','Model'), sortable:false},
      {id:'serial', label:l('Số sê-ri','Serial Number'), sortable:false},
      {id:'actions', label:l('Hành động','Actions'), fixed:true, sortable:false},
    ];
    const ordering = assetDirectorySort(ui, deviceColumns, saved.sort || '', refreshSort,
      l('Theo nhà máy và loại', 'By plant and type'));
    const sortField = field(l('Sắp xếp thiết bị', 'Sort equipment'), ordering.control);
    sortField.classList.add('asset-sort-field');
    const columnPicker = tableColumnPicker(ui, 'equipment-inventory',
      deviceColumns.filter(column => !column.fixed), () => renderFilteredDevices());
    const viewOptions = div('segmented-controls equipment-view-options',cardBtn,tableBtn);
    viewOptions.setAttribute('role','group');
    viewOptions.setAttribute('aria-label',l('Cách xem thiết bị','Equipment view'));
    const viewSwitcher = div('row equipment-view-actions', viewOptions, columnPicker.root);
    const filterBar = div('equipment-inventory-toolbar',
      div("row equipment-inventory-filters",
        searchInput,
        div('field-inline', selType), div('field-inline', selVendor)));
    const connectionStates = new Map([
      ['online', {label: t('online'), tone: 'good'}],
      ['offline', {label: t('offline'), tone: 'bad'}],
      ['unknown', {label: t('UNKNOWN'), tone: 'gray'}],
    ]);
    const statusFilter = directoryStatusFilter(ui, {
      label: l('Kết nối thiết bị theo lần cập nhật gần nhất', 'Equipment connection at the latest update'),
      states: [...connectionStates].map(([id, {label}]) => [id, label]),
      statusOf: equipmentConnectionStatus,
      initial: saved.site === state.site && saved.user === state.me?.user?.id ? saved.status : null,
      onChange: () => renderFilteredDevices(),
    });
    const resultCount = e('span', '', 'small muted');
    resultCount.setAttribute('role', 'status');
    const clearFilters = () => {
      searchInput.value = '';
      filterType = filterVendor = selType.value = selVendor.value = 'ALL';
      statusFilter.reset();
      renderFilteredDevices();
      searchInput.focus();
    };
    const clear = btn(l('Xóa bộ lọc', 'Clear filters'), clearFilters, 'link');
    const listContainer = div('stack equipment-inventory-results');
    const summaryDetails = e('details', '', 'workspace-disclosure');
    summaryDetails.append(e('summary', l('Tổng quan thiết bị', 'Inventory summary')),
      div('workspace-disclosure-body', kpiRow));
    const filterPanel = div('directory-filter-panel', filterBar,
      div('directory-results-toolbar', div('row-wrap directory-query-state', statusFilter.root, resultCount, clear),
        div('row-wrap directory-display-options', sortField, viewSwitcher)));
    filterPanel.setAttribute('role', 'search');
    filterPanel.setAttribute('aria-label', l('Lọc danh mục thiết bị', 'Filter equipment inventory'));
    container.append(div('card stack gap-sm workspace-list equipment-inventory-directory',
      e('h2', l('Danh mục thiết bị', 'Device inventory')), filterPanel, listContainer, summaryDetails));
    let liveUpdates = [], activeMenu = null, powerSortTimer;
    const renderedRows = new Map();
    const identity = device => JSON.stringify([device.id, device.site_id, device.integration_id,
      device.type, device.vendor_id, device.serial, device.serial_number, device.identity]);
    // Only noninteractive display nodes are replaced for an unchanged target.
    // Filter controls, action buttons and an open task chooser stay mounted.
    function liveNode(render) {
      let node = render();
      liveUpdates.push(() => { const next = render(); node.replaceWith(next); node = next; });
      return node;
    }
    const connectionBadge = device => {
      const state = equipmentConnectionStatus(device);
      const node = badge('');
      paintStatusBadge(node, state === 'unknown' ? equipmentDisplayStatus(device) : connectionStates.get(state));
      if (state === 'unknown') node.title = l('Hãng chưa xác nhận kết nối trực tuyến', 'Online connectivity has not been confirmed by the vendor');
      return node;
    };
    function plantCaption(device) {
      return plantScope ? null : e('small', labels.get(device.id).site, 'muted equipment-inventory-plant');
    }
    function matchingDevices() {
      const q = searchInput.value.toLowerCase().trim();
      const candidates = deviceList.filter(device => (!q || labels.get(device.id).search.includes(q)) &&
        (filterType === 'ALL' || device.type === filterType) &&
        (filterVendor === 'ALL' || [device.vendor, device.brand].includes(filterVendor)));
      const filtered = statusFilter.apply(candidates);
      const label = l(
        `Hiển thị ${number(filtered.length, 0)} / ${number(deviceList.length, 0)} thiết bị`,
        `Showing ${number(filtered.length, 0)} of ${number(deviceList.length, 0)} devices`);
      if (resultCount.textContent !== label) resultCount.textContent = label;
      const hasFilters = q || filterType !== 'ALL' || filterVendor !== 'ALL' || statusFilter.selected !== 'all';
      const showClear = filtered.length > 0 && hasFilters;
      if (!showClear && document.activeElement === clear) searchInput.focus();
      clear.hidden = !showClear;
      clearTimeout(powerSortTimer);
      const now = Date.now();
      let deadline = Infinity;
      const sorted = ordering.order(filtered, (device, key) => {
        if (key === 'name') return labels.get(device.id).title;
        if (key === 'type') return device.type?.trim() ? equipmentTypeLabel(device.type) : null;
        if (key === 'vendor') return inventoryVendor(device);
        const {value, expires} = inventoryPower(device, now);
        deadline = Math.min(deadline, expires);
        return value;
      }, (a, b) => ordering.compareText(labels.get(a.id).title, labels.get(b.id).title) || a.id.localeCompare(b.id));
      if (Number.isFinite(deadline) && container.isConnected) {
        powerSortTimer = setTimeout(refreshSort, Math.min(2 ** 31 - 1, Math.max(1, deadline - Date.now())));
      }
      return sorted;
    }

    // Same compact task owner for card/table layouts and every vendor. Opening
    // the chooser is local only; tasks retain their existing shared workflows.
    function inventoryActions(device) {
      const label = labels.get(device.id);
      const more = btn('⋯', () => {
        const label = labels.get(device.id);
        const task = (glyph, tone, caption, action) => {
          const item = btn('', () => { closeDialog(); return action(); }, 'secondary');
          const mark = div('metric-icon ' + tone, icon(glyph));
          mark.setAttribute('aria-hidden', 'true');
          const arrow = e('span', '›', 'equipment-action-chevron');
          arrow.setAttribute('aria-hidden', 'true');
          item.append(mark, e('span', caption), arrow);
          return item;
        };
        const actions = div('equipment-action-grid',
            task('tool', 'blue', l('Kiểm tra kỹ thuật', 'Profiles / registers'), () => {
              state.selectedInspectorDevice = device.id; return go('devices', 'inspector');
            }),
            task('sliders', 'purple', l('Thông số hãng', 'Device parameters'), () => {
              state.selectedInspectorDevice = device.id; return go('devices', 'native_config');
            }),
            task('shield', 'green', l('Sức khỏe', 'Health'), () => {
              state.selectedInspectorDevice = device.id; return go('devices', 'health');
            }),
            task('control', 'solar', l('Điều khiển', 'Controls'), () => {
              state.page = 'operations'; state.section = 'main'; state.tab = 'control';
              state.controlDeviceId = device.id; return ui.render();
            }));
        activeMenu = {target: identity(device), actions};
        showDialog(l('Thao tác thiết bị', 'Equipment actions'),
          div('equipment-action-identity', icon('device'),
            div('stack gap-xs', e('strong', label.title),
              e('small', [label.groupLabel, label.serial].filter(Boolean).join(' · '), 'muted'))),
          actions);
      }, 'secondary icon-button equipment-more-actions');
      more.setAttribute('aria-label', l('Thao tác khác: ', 'More actions: ') + label.title);
      more.setAttribute('aria-haspopup', 'dialog');
      more.title = l('Thao tác khác', 'More actions');
      liveUpdates.push(() => more.setAttribute('aria-label',
        l('Thao tác khác: ', 'More actions: ') + labels.get(device.id).title));
      const detail = btn(l('Chi tiết', 'Details'), () => deviceDetail(device.id));
      detail.setAttribute('aria-label',l('Chi tiết & thông số gốc','Detail & native readings'));
      const monitor = btn(l('Giám sát', 'Monitor'), () => {
          state.page = 'operations'; state.tab = 'journal'; state.journalTab = 'realtime';
          state.selectedRealtimeDevice = device.id; return ui.render();
        }, 'primary');
      monitor.setAttribute('aria-label',l('Giám sát thiết bị','Realtime'));
      // Table actions stay in one cell. Cards use a wrapping action row.
      return viewMode === 'card'
        ? div('equipment-row-actions', div('row', monitor, detail, more))
        : div('row equipment-row-actions', monitor, detail, more);
    }

    function saveInventory() {
      state.deviceInventory = {site: plantScope, user, query: searchInput.value,
        type: filterType, vendor: filterVendor, status: statusFilter.selected, viewMode: preferredView,
        sort: ordering.control.value};
    }
    function updateSortHeaders() {
      for (const header of listContainer.querySelectorAll('thead th[data-column]')) {
        ordering.header(header, deviceColumns.find(column => column.id === header.dataset.column));
      }
    }
    function reorderRows(devices) {
      if (!devices.length || devices.length !== renderedRows.size || devices.some(device => !renderedRows.has(device))) {
        return false;
      }
      const active = document.activeElement;
      const parent = renderedRows.get(devices[0]).parentElement;
      devices.forEach((device, index) => {
        const row = renderedRows.get(device);
        if (parent.children[index] !== row) parent.insertBefore(row, parent.children[index]);
      });
      if (active !== document.activeElement && listContainer.contains(active)) active.focus({preventScroll:true});
      return true;
    }
    function refreshSort() {
      const sorted = matchingDevices();
      if (!reorderRows(sorted)) renderFilteredDevices(sorted);
      else {
        saveInventory();
        updateSortHeaders();
      }
    }
    function renderFilteredDevices(filtered = matchingDevices()) {
      liveUpdates = [];
      renderedRows.clear();
      saveInventory();
      columnPicker.root.hidden = viewMode !== 'table';
      cardBtn.setAttribute('aria-pressed', String(viewMode === 'card'));
      tableBtn.setAttribute('aria-pressed', String(viewMode === 'table'));
      if (!filtered.length) {
        const nextAction = deviceList.length ? btn(l('Xóa bộ lọc', 'Clear filters'), clearFilters, 'secondary')
          : btn(l('Mở nguồn dữ liệu', 'Open data sources'), () => go('reports', 'sources'), 'secondary');
        listContainer.replaceChildren(div('empty-state',
          p(deviceList.length ? l('Không có thiết bị khớp bộ lọc.', 'No devices match your filters.')
            : l('Chưa có thiết bị trong phạm vi đã chọn.', 'No devices in the selected scope.')),
          nextAction));
        return;
      }

      if (viewMode === "card") {
        const grid = div('grid four');
        filtered.forEach((d) => {
          const family = equipmentFamily(d.type), battery = ['bank','battery','rack','storage'].includes(family);
          const name = () => {
            const node = e('b', labels.get(d.id).title, 'plant-card-title');
            node.title = labels.get(d.id).title; return node;
          };
          const serial = e('span', d.serial || '—', 'equipment-card-serial-value');
          serial.title = d.serial || '';
          const cardEl = div('plant-visual-card equipment-inventory-card',
            div('equipment-card-header',
              div('metric-icon ' + (battery ? 'green' : 'blue'), icon(battery ? 'battery' : family === 'logger' ? 'network' : family === 'meter' ? 'chart' : 'device')),
              div('equipment-card-name', liveNode(name), plantScope ? null : liveNode(() => plantCaption(d)),
                div('row-wrap', liveNode(() => connectionBadge(d)), e('small', equipmentTypeLabel(d.type), 'muted')))),
            div('equipment-card-readings',
              div('equipment-card-reading', e('span', l('Công suất','Power'), 'small muted'), liveNode(() => equipmentPower(ui,d))),
              battery ? div('equipment-card-reading equipment-card-soc', e('span','SOC','small muted'), liveNode(() => equipmentSoc(ui,d))) : null),
            inventoryActions(d),
            div('stack gap-xs',
              div('equipment-card-serial', e('span','SN','small muted'), serial),
              div('equipment-card-model', liveNode(() => e('span', inventoryVendor(d) || '—', 'small muted')),
                liveNode(() => {
                  const model = equipmentModel(ui,d);
                  model.hidden = !(d.model || d.identity?.model || reportedModel(d.reported_information));
                  return model;
                }))));
          cardEl.dataset.inventoryDevice = d.id;
          renderedRows.set(d, cardEl);
          grid.append(cardEl);
        });
        listContainer.replaceChildren(grid);
      } else {
        const columns = deviceColumns.filter(column => column.fixed || columnPicker.visible(column.id));
        const rows = filtered.map(device => {
          const cells = {
            name: () => liveNode(() => div('equipment-inventory-identity',
              e('b', labels.get(device.id).title), plantCaption(device))),
            type: () => badge(equipmentTypeLabel(device.type), 'blue'),
            vendor: () => liveNode(() => e('span', inventoryVendor(device) || '—')),
            model: () => liveNode(() => equipmentModel(ui, device)),
            serial: () => e('span', device.serial || '—', 'monospace'),
            power: () => liveNode(() => equipmentPower(ui, device)),
            status: () => liveNode(() => connectionBadge(device)),
            actions: () => inventoryActions(device),
          };
          return columns.map(({id}) => cells[id]());
        });
        const viewport = wideTable(table(columns.map(({label}) => label), rows),
          l('Danh sách thiết bị','Equipment list'), {actions:true});
        viewport.querySelectorAll('tr').forEach(row => {
          [...row.children].forEach((cell,index) => { cell.dataset.column = columns[index].id; });
        });
        [...viewport.querySelectorAll('tbody tr')].forEach((row, index) => {
          row.dataset.inventoryDevice = filtered[index].id;
          renderedRows.set(filtered[index], row);
        });
        replaceKeepingTablePosition(listContainer, viewport);
        updateSortHeaders();
      }
    }

    searchInput.oninput = () => renderFilteredDevices();
    renderFilteredDevices();
    const siteIds = plantScope ? [plantScope] : (overviewData.sites ?? state.fleet.sites).map(site => site.id);
    attachSystemReadingRefresh(ui, container, {siteIds, discoverPlants: !plantScope,
      topics: ['telemetry', 'devices', 'plants', 'collection'],
      load: () => api('/fleet/devices-overview' + scopeQuery),
      apply: next => {
        const plants = next?.sites ?? state.fleet.sites;
        const allowed = new Set(plants.filter(site => !plantScope || site.id === plantScope).map(site => site.id));
        if (!Array.isArray(next?.devices) || next.devices.some(device => !device || typeof device.id !== 'string' ||
            !allowed.has(device.site_id)) || new Set(next.devices.map(device => device.id)).size !== next.devices.length) {
          throw new Error('invalid_inventory_snapshot');
        }
        const previous = new Map(deviceList.map(device => [identity(device), device]));
        const nextEquipment = equipmentCatalog(next.devices, plants);
        const nextTargets = new Set();
        // Replace the complete observation, including omitted/empty fields.
        // Never carry a previous power, model or receipt into the latest read.
        nextEquipment.forEach(entry => {
          const key = identity(entry.device);
          nextTargets.add(key);
          const current = previous.get(key);
          if (!current) return;
          const replacement = {...entry.device};
          Object.keys(current).forEach(key => { delete current[key]; });
          Object.assign(current, replacement); entry.device = current;
        });
        if (activeMenu?.actions.isConnected && !nextTargets.has(activeMenu.target)) {
          closeDialog(); activeMenu = null;
        }
        equipment = nextEquipment;
        deviceList = equipment.map(row => row.device);
        labels = new Map(equipment.map(row => [row.device.id, row]));
        if (!plantScope) siteIds.splice(0, siteIds.length, ...allowed);
        updateFilters();
        renderSummary(next.summary || {});
        const filtered = matchingDevices();
        if (reorderRows(filtered)) {
          saveInventory();
          liveUpdates.forEach(update => update());
        } else {
          const focusInList = listContainer.contains(document.activeElement);
          renderFilteredDevices(filtered);
          if (focusInList) statusFilter.focus();
        }
      }});
    const sentinel = container.querySelector('solar-system-reading-refresh');
    const adaptView = () => {
      const width = listContainer.clientWidth;
      const next = narrow.matches || (width > 0 && width <= 680) ? 'card' : 'table';
      if (preferredView || next === viewMode || !container.isConnected || container.hidden ||
          listContainer.contains(document.activeElement) || columnPicker.root.contains(document.activeElement) ||
          activeMenu?.actions.isConnected) return;
      viewMode = next;
      renderFilteredDevices();
    };
    const startRefresh = sentinel.start;
    const stopRefresh = sentinel.stop;
    const resize = typeof ResizeObserver === 'function' ? new ResizeObserver(adaptView) : null;
    sentinel.start = () => {
      startRefresh();
      if (ordering.key === 'power') refreshSort();
      narrow.addEventListener('change', adaptView);
      resize?.observe(listContainer);
    };
    listContainer.addEventListener('focusout', () => queueMicrotask(adaptView));
    columnPicker.root.addEventListener('focusout', () => queueMicrotask(adaptView));
    sentinel.stop = () => {
      clearTimeout(powerSortTimer);
      narrow.removeEventListener('change', adaptView);
      resize?.disconnect();
      if (activeMenu?.actions.isConnected) closeDialog();
      activeMenu = null; stopRefresh();
    };
  }

  // Versioned model candidates; no brand-only presets or automatic network reads.
  if (currentTab === "inspector") {
    container.append(await renderModelLibrary(ui, deviceList));
  }

  if (currentTab === "native_config") {
    const target = deviceList.find(d => d.id === state.selectedInspectorDevice) || deviceList[0];
    if (!target) {
      container.append(p(l("Chưa có thiết bị trong phạm vi đã chọn.", "No devices in the selected scope.")));
      return container;
    }
    const targetDeviceId = target.id;
    const targetPicker=select(equipment.map(row=>[row.device.id,row.label]),targetDeviceId);
    targetPicker.onchange=()=>{state.selectedInspectorDevice=targetPicker.value;return ui.render();};
    const controlTargetStatus = div('');
    const openControls = btn(l('Mở điều khiển', 'Open controls'), () => {
      if (state.site !== plantScope || !state.fleet.devices.some(device =>
        device.id === targetDeviceId && device.site_id === target.site_id)) {
        const message = p(l('Phạm vi thiết bị đã đổi. Hãy chọn lại thiết bị.',
          'The equipment scope changed. Select the equipment again.'), 'bad');
        message.setAttribute('role', 'alert');
        controlTargetStatus.replaceChildren(message);
        return;
      }
      state.controlDeviceId = targetDeviceId;
      return go('operations', 'control');
    }, 'secondary');
    container.append(div('settings-group-toolbar',
      field(l('Thiết bị cần xem thông số','Equipment parameters to inspect'), targetPicker), openControls),
      controlTargetStatus);
    container.append(card(l('Thông tin và cấu hình từ hãng', 'Vendor information and settings'),
      configurationInspection(ui, targetDeviceId, 'identity', null, target, {autoRead: true})));
    let configData;
    try {
      configData = await api(`/devices/${encodeURIComponent(targetDeviceId)}/native-config-groups`);
    } catch (error) {
      const message = p(l('Không tải được thông số thiết bị. ', 'Could not load equipment parameters. ') + error.message, 'bad');
      message.setAttribute('role', 'alert');
      container.append(message, btn(l('Thử lại', 'Retry'), () => ui.render()));
      return container;
    }
    if (!(configData.groups || []).length) {
      container.append(p(l('Chưa có nhóm thông số cho thiết bị này.', 'No parameter groups are available for this equipment.')));
      return container;
    }

    const groupsList = div('native-parameter-groups');
    for (const group of configData.groups) {
      const title = typeof group.title === 'string' ? group.title : group.title?.[language];
      const values = (group.fields || []).filter(field =>
        typeof field?.name === 'string' && field.current != null && field.current !== '');
      groupsList.append(div('native-parameter-group', e('b', title || l('Nhóm khác', 'Other group')),
        values.length ? div('plant-card-metrics', ...values.map(({name, current}) =>
          div('fact', e('span', name), e('b', String(current))))) : null));
    }

    container.append(
      card(l('Nhóm thông số', 'Parameter groups'),
        div('settings-group-toolbar', p(l('Chỉnh sửa chưa khả dụng cho thiết bị này.', 'Editing is not available for this equipment.'), 'muted'),
          btn(l('Hồ sơ thiết bị', 'Equipment records'), () => {
            state.site = target.site_id;
            return go('operations', '', 'handover');
          }, 'secondary')),
        groupsList)
    );
  }

  if (currentTab === 'health') {
    const storageTypes = new Set(['INVERTER', 'HYBRID', 'STORAGE', 'BATTERY', 'BAT_SYS', 'BATTERY_BANK', 'ENERGY_STORAGE_INTEGRATED_CABINET']);
    const eligible = equipment.filter(({device}) => device.has_battery || storageTypes.has(device.type));
    const healthPicker = select([['', l('Tất cả thiết bị có thể đánh giá', 'All eligible equipment')],
      ...eligible.map(({device,label}) => [device.id,label])], state.selectedInspectorDevice);
    healthPicker.onchange = () => { state.selectedInspectorDevice = healthPicker.value; return ui.render(); };
    const selected = eligible.filter(({device}) => !healthPicker.value || device.id === healthPicker.value);
    const items = await Promise.all(selected.map(async entry => {
      const {device, title, vendor, label} = entry;
      let health;
      try { health = await api('/devices/' + encodeURIComponent(device.id) + '/battery-health'); }
      catch {
        const message = p(l('Không tải được dữ liệu sức khỏe thiết bị.', 'Could not load equipment health.'), 'muted');
        message.setAttribute('role', 'alert');
        return div('equipment-health-item', e('h3', title), message,
          btn(l('Thử lại', 'Retry'), () => ui.render(), 'secondary'));
      }
      const values = [
        [l('Tình trạng pin (SOH)', 'Battery health (SOH)'), health.soh_percent, '%'],
        [l('Nhiệt độ cell / vỏ', 'Cell / case temperature'), health.operating_temp_c, '°C'],
        [l('Chu kỳ tương đương (EFC)', 'Equivalent full cycles'), health.equivalent_full_cycles],
        [l('Chu kỳ trong kỳ', 'Cycles in observed window'), health.observed_window_equivalent_cycles],
        [l('Hệ số lão hóa nhiệt', 'Thermal stress factor'), health.temperature_stress_factor],
        [l('Tuổi thọ ước tính còn lại', 'Estimated remaining life'), health.estimated_remaining_years, l('năm', 'years')],
        [l('Số ngày bảo hành còn lại', 'Warranty days remaining'), health.warranty_remaining_days, l('ngày', 'days')],
        [l('Số chu kỳ bảo hành còn lại', 'Warranty cycles remaining'), health.warranty_remaining_cycles],
      ].filter(([, value]) => Number.isFinite(value));
      const model = reportedModel(device.reported_information) || device.model || device.identity?.model;
      const inspect = btn(l('Xem chi tiết thiết bị', 'Open equipment details'),
        () => deviceDetail(device.id), 'secondary');
      inspect.setAttribute('aria-label', l('Xem chi tiết thiết bị', 'Open equipment details') + ' · ' + label);
      const warranty = health.warranty_status === 'WITHIN_WARRANTY' ? badge(l('Trong hạn bảo hành', 'In warranty'), 'good')
        : health.warranty_status === 'EXPIRED' ? badge(l('Hết hạn bảo hành', 'Warranty expired'), 'warn') : null;
      return div('equipment-health-item',
        div('equipment-health-heading', div('metric-icon green', icon('battery')),
          div('stack gap-none', e('h3', title), e('small', [vendor, model].filter(Boolean).join(' · '), 'muted'))),
        values.length ? div('equipment-health-facts', ...values.map(([caption,value,unit]) =>
          div('fact',e('span',caption),e('b',number(value) + (unit ? ' ' + unit : '')))))
          : p(l('Lượt đọc chưa có SOH, nhiệt độ pin hoặc số chu kỳ.', 'No SOH, battery temperature or cycle count in the current readings.'), 'muted'),
        health.window_start && health.window_end ? e('small',
          l('Khoảng quan sát', 'Observation window') + ' · ' + date(health.window_start) + ' – ' + date(health.window_end), 'muted') : null,
        health.source_timestamps?.soh_percent ? e('small',
          l('Thời điểm đo SOH', 'SOH reading time') + ' · ' + date(health.source_timestamps.soh_percent), 'muted') : null,
        div('row-wrap', inspect, warranty));
    }));
    container.append(card(l('Sức khỏe thiết bị & pin', 'Equipment condition & battery health'),
      eligible.length ? field(l('Thiết bị cần đánh giá', 'Equipment to assess'), healthPicker) : null,
      items.length ? div('equipment-health-grid', ...items) :
        p(l('Phạm vi này chưa có biến tần hoặc thiết bị lưu trữ.', 'This scope has no inverter or storage equipment.'))));
  }

  return container;
}

// Backward compatibility wrapper
export function createDeviceWorkspace(ui) {
  return {
    openRegisterInspector: (d) => {
      ui.state.selectedInspectorDevice = d.id;
      return ui.go('devices', 'inspector');
    },
    openDeviceHealthDrawer: (d) => {
      ui.state.selectedInspectorDevice = d.id;
      return ui.go('devices', 'health');
    },
  };
}
