import { l, date, number } from './i18n.js';
import { icon } from './icons.js';
import { equipmentCatalog, equipmentTypeLabel } from './equipment-labels.js';
import { equipmentModel } from './reported-identity.js';
import { equipmentPower, equipmentSoc } from './device-report.js';
import { warrantyInspection } from './warranty-inspection.js';
import { deviceVendorChart } from './device-vendor-chart.js';
import { comparisonEntry } from './comparison-workspace.js';
import { vendorDocumentation } from './vendor-documentation.js';
import { receiptView } from './vendor-freshness.js';
import { attachSystemReadingRefresh } from './topology-view.js';

const batteryGroups = new Set(['battery','bank','rack']);
const batteryPortFields = ['battery1_soc','battery1_charge_w','battery1_discharge_w'];
const hasReportedBatteryPort = device => device.type === 'INVERTER' &&
  batteryPortFields.some(key => Number.isFinite(device.vendor_report?.received_ports?.[key]));

function inverterBatteryPort(ui, device) {
  const {div,e,p} = ui;
  const content = div('review-readout');
  const fields = [[l('SOC','State of charge'), '%'], [l('Đang sạc','Charging power'), 'W'],
    [l('Đang xả','Discharging power'), 'W']];
  const receipt = receiptView(null, null, 'review-battery-port');
  const received = p('', 'small muted');
  function update(next) {
    receipt.configure(next.vendor_receipt, fresh => {
      content.replaceChildren(...fields.map(([label,unit],index) => {
        const value = next.vendor_report?.received_ports?.[batteryPortFields[index]];
        return div('review-readout-cell',e('span',label),e('strong',
          fresh && Number.isFinite(value) ? number(value, 2) + ' ' + unit : '—'));
      }));
    });
    received.textContent = l('SolarOne nhận lúc ','SolarOne received at ') + date(next.vendor_receipt?.received_at);
  }
  update(device);
  receipt.append(content);
  const node = div('review-battery-summary',
    div('review-battery-context', e('h4',l('Pin 1 theo cổng biến tần','Battery 1 at the inverter port')), received),
    receipt);
  return {node, update, chart:deviceVendorChart(ui,device.id,{siteId:device.site_id,focusKind:'operation'})};
}

const names = {
  pv: () => l('Chẩn đoán PV', 'PV diagnostics'),
  battery: () => l('Kiểm tra pin', 'Battery inspection'),
  service: () => l('Trung tâm dịch vụ', 'Service center'),
};
const descriptions = {
  pv: () => l('Xem đường cong MPPT theo từng biến tần.', 'Inspect MPPT curves by inverter.'),
  battery: () => l('Xem SOC và công suất riêng của từng pin trong nhà máy.', 'Inspect each battery’s own SOC and power within the plant.'),
  service: () => l('Tra bảo hành thiết bị hoặc mở phiếu công tác bảo trì.', 'Check equipment warranty or open maintenance work orders.'),
};

function wiringStatus(ui, deviceId) {
  const {e, div, btn, api} = ui;
  const label = l('Cấu hình I–V','I–V wiring');
  const status = e('span',l('Chưa đọc','Not checked'),'badge');
  status.setAttribute('role','status');
  const read = btn(l('Đọc trạng thái I–V','Read I–V status'),async () => {
    read.disabled = true;
    status.textContent = l('Đang đọc…','Reading…');
    try {
      const reply = await api('/devices/' + encodeURIComponent(deviceId) + '/inverter-wiring-status', {});
      if (!root.isConnected) return;
      if (reply?.device_id !== deviceId || typeof reply.available !== 'boolean') throw new Error('invalid_wiring_status');
      const states = {
        NOT_CONFIGURED:l('Chưa cấu hình','Not configured'),
        NOT_LISTED:l('Hãng chưa trả bản ghi thiết bị','No device record from the vendor'),
        UNRECOGNIZED:l('Trạng thái chưa xác định','Unknown status'),
      };
      if (reply.available && !Object.hasOwn(states,reply.state)) throw new Error('invalid_wiring_status');
      status.textContent = reply.available ? states[reply.state] :
        l('Kết nối chưa hỗ trợ','Connection does not support this read');
      if (!reply.available) read.hidden = true;
    } catch {
      if (root.isConnected) status.textContent = l('Chưa đọc được. Hãy thử lại.','Could not read status. Try again.');
    } finally {
      read.disabled = false;
    }
  },'secondary');
  const root = div('row between review-wiring-status',
    div('row',e('strong',label),status),read);
  return root;
}

export function equipmentReviewCenter(ui, kind) {
  const {div,e,p,btn,field,input,select,state,api} = ui;
  const choices = (devices, sites) => equipmentCatalog(devices, sites).filter(entry =>
    kind === 'pv' ? entry.group === 'inverter' :
      kind === 'battery' ? batteryGroups.has(entry.group) || hasReportedBatteryPort(entry.device) : true);
  const glyph = kind === 'pv' ? 'sun' : kind === 'battery' ? 'battery' : 'shield';
  const search = input('search'); search.maxLength = 100;
  search.placeholder = l('Tên, model hoặc số sê-ri', 'Name, model or serial number');
  const plants = ui.sites();
  let equipment = choices(ui.devices(), plants);
  const plantOptions = sites => [['',l('Tất cả nhà máy','All plants')],
    ...sites.map(site => [site.id,site.name || l('Nhà máy chưa đặt tên','Unnamed plant')])];
  const plant = select(plantOptions(plants), state.site || '');
  const listing = div('review-equipment-list');
  const count = p('', 'small muted review-result-count');
  count.setAttribute('role', 'status');
  const panel = e('section', '', 'review-detail');
  panel.id = 'review-detail-' + kind;
  panel.setAttribute('aria-label', l('Thiết bị đang chọn', 'Selected equipment'));
  const prefs = (state.equipmentReviewSelection ||= {});
  const idOf = entry => entry.device.id;
  let current = null, rendered = null, updateReadout = null, listSignature = null, offset = 0;
  const perPage = 12;
  const pageLabel = e('span', '', 'small muted');
  const nav = (step, label) => {
    const button = e('button', step < 0 ? '‹' : '›', 'secondary');
    button.type = 'button'; button.setAttribute('aria-label', label);
    button.onclick = () => { offset += step * perPage; draw(); if (button.disabled) (step < 0 ? next : previous).focus(); };
    return button;
  };
  const previous = nav(-1, l('Trang trước','Previous page')), next = nav(1,l('Trang sau','Next page'));
  const pagination = div('review-pagination', previous, pageLabel, next);
  const plantField = field(l('Nhà máy','Plant'),plant);
  plantField.hidden = plants.length <= 1;
  const filters = div('review-equipment-filters',
    field(l('Tìm thiết bị','Find equipment'),search), plantField);
  filters.setAttribute('role', 'search');
  filters.setAttribute('aria-label', l('Lọc thiết bị', 'Filter equipment'));
  const shortcuts = kind === 'service' ? [
    btn(l('Phiếu công tác','Work orders'), () => ui.go('incidents','','jobs'), 'secondary'),
    btn(l('Kế hoạch bảo trì','Maintenance plans'), () => ui.go('incidents','','plans'), 'secondary'),
  ] : [];
  const heading = e('header', '', 'review-intro');
  heading.append(div('review-intro-copy', e('h2', names[kind]()), p(descriptions[kind]())));
  if (shortcuts.length) heading.append(div('row review-intro-actions', ...shortcuts));
  const emptyMessage = e('strong', '', 'small muted');
  const clear = btn(l('Xóa bộ lọc', 'Clear filters'), () => {
    search.value = '';
    plant.value = state.site || '';
    offset = 0;
    draw();
    search.focus();
  }, 'secondary');
  const empty = div('row between review-equipment-empty', emptyMessage, clear);
  const results = e('section', '', 'review-equipment');
  const resultHeading = e('h3', l('Thiết bị', 'Equipment'));
  resultHeading.id = 'review-results-' + kind;
  results.setAttribute('aria-labelledby', resultHeading.id);
  results.append(div('review-selector-heading', resultHeading, count), filters, listing, empty, pagination);
  const root = div('stack gap-sm equipment-review-center', heading, div('review-layout', results, panel));
  root.dataset.review = kind;

  function show(entry) {
    const {device, title, serial, site, vendor} = entry;
    const port = hasReportedBatteryPort(device);
    const target = JSON.stringify([idOf(entry), device.site_id, device.type, device.integration_id,
      device.model, title, serial, site, vendor, port]);
    if (rendered === target) {
      updateReadout?.(device);
      return;
    }
    rendered = target;
    updateReadout = null;
    const identity = div('review-device-heading', div('review-device-icon',icon(glyph)),
      div('review-device-copy', e('h3', title), p([site,vendor,serial].filter(Boolean).join(' · '), 'muted')));
    const facts = div('review-device-facts',
      ui.fact(l('Loại thiết bị','Equipment type'),equipmentTypeLabel(device.type)),
      ui.fact(l('Model','Model'),equipmentModel(ui, device)));
    const actions = div('row-wrap review-device-actions', btn(l('Mở chi tiết thiết bị','Open equipment details'),
      () => ui.deviceDetail(device.id), 'secondary'));
    const selectedHeader = div('row-wrap review-device-header', identity, actions);
    if (kind === 'pv') {
      const chart = deviceVendorChart(ui, device.id, {siteId:device.site_id, focusKind:'mppt'});
      panel.replaceChildren(div('review-device-summary', selectedHeader, facts, wiringStatus(ui, device.id)),
        chart);
    } else if (kind === 'battery') {
      const readout = port ? inverterBatteryPort(ui,device) : {node:div('review-readout')};
      updateReadout = readout.update || (next => readout.node.replaceChildren(
        div('review-readout-cell',e('span',l('Mức pin (SOC)','State of charge (SOC)')),equipmentSoc(ui,next)),
        div('review-readout-cell',e('span',l('Công suất pin','Battery power')),equipmentPower(ui,next))));
      if (!port) updateReadout(device);
      const detail = e('details', '', 'review-note');
      detail.append(e('summary',l('Giới hạn đánh giá','Assessment limits')),
        p(l('Cần điện áp từng cell từ BMS để đánh giá nhất quán. SOC và công suất ở đây là số liệu riêng của thiết bị đã chọn.',
          'Cell-level BMS voltages are required to assess consistency. The SOC and power shown belong to the selected equipment.')));
      if (!port) actions.append(comparisonEntry(ui,'device',device.id));
      panel.replaceChildren(div('review-device-summary', selectedHeader, readout.node, detail));
      if (readout.chart) panel.append(readout.chart);
    } else {
      panel.replaceChildren(div('review-device-summary',
        selectedHeader, facts), div('stack review-device-tools',
        warrantyInspection(ui, device.id), vendorDocumentation(ui, device.id)));
    }
  }
  function draw() {
    const needle = search.value.trim().toLocaleLowerCase();
    const matches = equipment.filter(entry => (!plant.value || entry.device.site_id === plant.value) &&
      (!needle || entry.search.includes(needle)));
    offset = Math.max(0,Math.min(offset,Math.max(0,Math.ceil(matches.length / perPage) - 1) * perPage));
    const visible = matches.slice(offset, offset + perPage);
    const remembered = current || prefs[kind];
    const selection = visible.find(entry => idOf(entry) === remembered) || visible[0];
    current = selection ? idOf(selection) : null;
    const resultCount = number(matches.length, 0) + ' ' + l('thiết bị',
      matches.length === 1 ? 'device' : 'devices');
    if (count.textContent !== resultCount) count.textContent = resultCount;
    pageLabel.textContent = number(Math.floor(offset / perPage) + 1,0) + ' / ' + number(Math.max(1,Math.ceil(matches.length / perPage)),0);
    pagination.hidden = matches.length <= perPage;
    previous.disabled = offset === 0; next.disabled = offset + perPage >= matches.length;
    const makeRow = entry => {
      const row = e('button', '', 'review-equipment-row'); row.type = 'button';
      row.dataset.equipmentId = idOf(entry);
      row.setAttribute('aria-pressed',String(idOf(entry) === current));
      row.setAttribute('aria-controls', panel.id);
      row.append(div('review-list-icon',icon(kind === 'service' ? 'device' : glyph)),
        div('review-list-name', e('strong',entry.title),e('small',[entry.site,entry.serial].filter(Boolean).join(' · '),'muted')),
        icon('chevronRight'));
      row.onclick = () => {
        prefs[kind] = current = idOf(entry);
        for (const item of listing.children) item.setAttribute('aria-pressed',String(item === row));
        show(equipment.find(candidate => idOf(candidate) === current));
      };
      return row;
    };
    const nextSignature = JSON.stringify(visible.map(entry => [idOf(entry), entry.title, entry.site, entry.serial]));
    if (nextSignature !== listSignature) {
      const focused = listing.contains(document.activeElement) ? document.activeElement.dataset.equipmentId : null;
      listing.replaceChildren(...visible.map(makeRow));
      listSignature = nextSignature;
      if (focused) ([...listing.children].find(row => row.dataset.equipmentId === focused) || search).focus();
    } else {
      for (const row of listing.children) row.setAttribute('aria-pressed', String(row.dataset.equipmentId === current));
    }
    listing.hidden = panel.hidden = !selection;
    empty.hidden = !!selection;
    if (selection) {
      show(selection);
    } else {
      const filtered = !!(needle || plant.value && plant.value !== state.site);
      emptyMessage.textContent = filtered ? l('Không tìm thấy thiết bị', 'No matching equipment') :
        l('Chưa có thiết bị', 'No equipment available');
      clear.hidden = !filtered;
      rendered = null; updateReadout = null; panel.replaceChildren();
    }
  }
  search.oninput = plant.onchange = () => { offset = 0; draw(); };
  const preferred = equipment.findIndex(entry => idOf(entry) === prefs[kind]);
  if (preferred >= 0) offset = Math.floor(preferred / perPage) * perPage;
  draw();
  if (kind === 'battery') {
    const scope = state.site;
    const siteIds = plants.map(site => site.id);
    const query = scope ? '?site_id=' + encodeURIComponent(scope) : '';
    attachSystemReadingRefresh(ui, root, {
      siteIds, discoverPlants: !scope, topics:['telemetry','devices','plants','collection'],
      load: () => api('/fleet/devices-overview' + query),
      apply: next => {
        if (!Array.isArray(next?.sites) || !Array.isArray(next?.devices)) throw new Error('invalid_battery_snapshot');
        const allowed = next.sites.map(site => site.id);
        if (scope && (allowed.length !== 1 || allowed[0] !== scope) ||
            next.devices.some(device => !device?.id || !allowed.includes(device.site_id)) ||
            new Set(next.devices.map(device => device.id)).size !== next.devices.length) {
          throw new Error('invalid_battery_snapshot');
        }
        equipment = choices(next.devices, next.sites);
        siteIds.splice(0, siteIds.length, ...allowed);
        const options = plantOptions(next.sites);
        if (options.length !== plant.options.length || options.some(([id,label],index) =>
          plant.options[index].value !== id || plant.options[index].textContent !== label)) {
          const previousPlant = plant.value;
          plant.replaceChildren(...select(options, allowed.includes(previousPlant) ? previousPlant : '').children);
          plant.value = allowed.includes(previousPlant) ? previousPlant : '';
        }
        plantField.hidden = allowed.length <= 1;
        draw();
      },
    });
  }
  return root;
}
