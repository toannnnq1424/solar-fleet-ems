import { l, date, number } from './i18n.js';
import { dailyEnergyChart } from './ui-visuals.js';
import { clockView, vendorReceiptFresh, receiptView } from './vendor-freshness.js';
import { readingDetails } from './data-policy.js';
import { equipmentCatalog } from './equipment-labels.js';

export function vendorClockBadge(ui, report) {
  const content = ui.div('row');
  const labels = {
    CURRENT: l('Giờ cập nhật hãng còn trong hạn', 'Vendor update within freshness window'),
    STALE: l('Giờ cập nhật hãng đã cũ', 'Vendor update is stale'),
    FUTURE: l('Giờ cập nhật hãng không hợp lệ', 'Vendor update clock is invalid'),
    RECEIPT_STALE: l('Chưa nhận bản cập nhật đúng hạn', 'No recent receipt'),
    UNAVAILABLE: l('Chưa xác minh được giờ cập nhật hãng', 'Vendor update clock unverified'),
  };
  const view = clockView(report, state => content.replaceChildren(ui.badge(labels[state], state === 'CURRENT' ? 'good' : 'warn')));
  view.append(content);
  return view;
}

export function reportedPower(report) {
  return vendorReceiptFresh(report) ? report.power || {} : {};
}

// Separate monitoring channel; never feeds command, optimizer or billing.
export function reportedNotice(ui, report) {
  const clock = report.source_clock?.replace('T', ' ') || '—';
  const facts = ui.div('reading-meta-grid', ...[
    [l('Hãng cập nhật', 'Vendor updated'), clock],
    [l('SolarOne nhận', 'SolarOne received'), date(report.received_at)],
    [l('Múi giờ', 'Timezone'), report.source_timezone || '—'],
    [l('Chu kỳ tối thiểu', 'Minimum interval'), Number.isFinite(report.collection_interval_seconds)
      ? Math.ceil(report.collection_interval_seconds / 60) + l(' phút', ' min') : '—'],
  ].map(([label, value]) => ui.div('reading-meta-item', ui.e('span', label), ui.e('strong', value))));
  const details = readingDetails(ui,
    ui.p(l('Đồng bộ định kỳ, không phải đo tức thời. Xoay vòng nhà máy có thể lâu hơn chu kỳ tối thiểu.',
      'Periodic collection, not instantaneous measurement. Station rotation can take longer than the minimum interval.')),
    ui.p(l('Đây là số liệu tổng hợp do hãng cung cấp, chưa phải số đo được SolarOne xác minh cho điều khiển hoặc tính tiền. Kỳ ngày/tháng/năm theo lịch phía hãng.',
      'These are vendor aggregates, not SolarOne-verified control or billing measurements. Day/month/year follow the vendor calendar.')));
  return ui.div('vendor-report-provenance stack gap-sm',
    ui.div('row', ui.badge(l('Hãng báo cáo', 'Vendor reported'), 'warn'),
      ui.e('strong', report.vendor || l('Nguồn kết nối', 'Connected source')),
      !vendorReceiptFresh(report) ? ui.badge(l('Bản nhận đã cũ / chưa xác minh hạn', 'Receipt expired / deadline unavailable'), 'warn') : null),
    vendorClockBadge(ui, report), facts, details);
}

export function reportedEnergyChart(report) {
  return dailyEnergyChart((report.daily_energy || []).map(row => ({
    date: row.start_date, pv_kwh: row.generation_kwh, load_kwh: row.consumption_kwh,
    grid_export_kwh: row.export_kwh,
  })), {label: l('Điện năng theo ngày do hãng báo cáo', 'Vendor-reported daily energy')});
}

export function inverterSource(devices) {
  const inverters = (devices || []).filter(item => item.type === 'INVERTER');
  if (inverters.length !== 1 || !vendorReceiptFresh(inverters[0].vendor_receipt)) return null;
  const device = inverters[0], report = device.vendor_report;
  if (!report?.received_ports && report?.received_pv_input_w == null) return null;
  return {
    name: equipmentCatalog([device])[0].title,
    pv_w: report.received_pv_input_w,
    load_w: report.received_ports?.load_w,
    backup_w: report.received_ports?.backup_w,
    battery_soc: report.received_ports?.battery1_soc,
  };
}

export function inverterReadingLabel(source, key, {includeDevice = true} = {}) {
  const labels = {pv_w: l('Đầu vào PV', 'PV input'), load_w: l('Cổng tải', 'Load port'),
    battery_soc: l('Pin 1', 'Battery 1')};
  if (!source || !labels[key]) return '';
  const parts = includeDevice ? [source.name, labels[key]] : [labels[key]];
  if (key === 'load_w' && Number.isFinite(source.backup_w)) {
    parts.push(l('Tải dự phòng', 'Backup load') + ' ' + number(source.backup_w) + ' W');
  }
  return parts.join(' · ');
}

export function inverterCounts(ui, observation) {
  const row = ui.div('directory-inverter-counts');
  const view = receiptView(observation, fresh => {
    row.replaceChildren();
    if (!fresh) return;
    row.append(ui.e('small', l('Biến tần theo hãng','Vendor inverter counts')));
    for (const [key,label] of [['normal',l('Bình thường','Normal')],['abnormal',l('Bất thường','Abnormal')],
      ['standby',l('Chờ','Standby')],['offline',l('Ngoại tuyến','Offline')]]) {
      const count = observation.counts?.[key];
      if (Number.isInteger(count)) row.append(ui.e('span', label + ' · ' + number(count,0)));
    }
  }, 'inverter-counts-view');
  view.append(row);
  return view;
}

export function reportedSummary(ui, report, period = 'today', devices = []) {
  const energy = report?.periods?.[period] || {};
  const power = reportedPower(report);
  const provenance = ui.e('details', '', 'energy-source-detail');
  if (report) provenance.append(ui.e('summary', l('Nguồn dữ liệu · ', 'Data source · ') +
    (report.vendor || l('Hãng báo cáo', 'Vendor reported'))), reportedNotice(ui, report));
  const metrics = [
    [l('Điện mặt trời', 'Solar power'), power.pv_w == null ? null : power.pv_w / 1000, 'kW'],
    [l('Đang tiêu thụ', 'Consumption'), power.load_w == null ? null : power.load_w / 1000, 'kW'],
    [l('Mức pin', 'Battery level'), power.battery_soc, '%'],
    [l('Sản lượng hôm nay', 'Generated today'), energy.generation_kwh, 'kWh'],
    [l('Tiêu thụ hôm nay', 'Consumed today'), energy.consumption_kwh, 'kWh'],
    [l('Mua điện hôm nay', 'Imported today'), energy.import_kwh, 'kWh'],
  ];
  const stats = ui.e('dl', '', 'fleet-plant-metrics');
  const keys = ['pv_w','load_w','battery_soc'];
  const values = metrics.map(([label,value,unit], i) => {
    const term = ui.e('dt',label), amount = ui.e('dd'), origin = ui.e('small','','muted');
    const cell = ui.div('', term, amount, origin);
    const update = () => {
      const station = i < 3 && !vendorReceiptFresh(report) ? null : value;
      const source = station == null && i < 3 ? inverterSource(devices) : null;
      const fallback = source?.[keys[i]];
      const shown = station ?? (fallback != null ? fallback / (i < 2 ? 1000 : 1) : null);
      amount.textContent = shown == null ? '—' : number(shown) + ' ' + unit;
      const portObserved = fallback != null || (keys[i] === 'load_w' && source?.backup_w != null);
      term.textContent = keys[i] === 'load_w' && portObserved ? l('Cổng tải biến tần', 'Inverter load port') : label;
      origin.textContent = portObserved ? inverterReadingLabel(source, keys[i]) : '';
    };
    update();
    return {cell, update};
  });
  stats.append(...values.map(item => item.cell));
  const clock = receiptView(report, () => values.forEach(item => item.update()), 'fleet-reading-clock');
  const deviceClock = receiptView(devices.find(d=>d.type==='INVERTER')?.vendor_receipt,
    () => values.forEach(item => item.update()), 'fleet-reading-clock');
  return ui.div('stack vendor-report-summary', stats, report?.inverter_status_counts ? inverterCounts(ui,report.inverter_status_counts) : null, report ? provenance : null, clock, deviceClock);
}

export function reportedFlow(canonical, report, equipment = []) {
  const result = {...canonical, channels: {...canonical.channels}};
  if (report) {
    const meta = {quality: 'VENDOR_REPORTED', sources: [], valid_until: null,
    received_at: report.received_at, receipt_valid_until: report.receipt_valid_until,
    display_valid_until: report.display_valid_until,
    receipt_expired: report.receipt_expired, source_clock: report.source_clock,
    source_timezone: report.source_timezone, source_timestamp: report.source_timestamp,
    source_clock_state: report.source_clock_state,
    measurement_valid_until: report.measurement_valid_until, measurement_fresh: report.measurement_fresh};
    for (const [key, value] of Object.entries(report.power || {})) {
      if (canonical[key] != null || !Number.isFinite(value)) continue;
      result[key] = value;
      result.channels[key] = meta;
    }
    if (Array.isArray(report.flow_links)) {
      result.vendorGraph = {meta, vendor:report.vendor, links:report.flow_links, power:report.power || {}};
    }
  }
  const inverters = equipment.filter(device => device.type === 'INVERTER' && !device.metadata?.discovery_missing);
  const inverter = inverters.length === 1 ? inverters[0] : null;
  const backup = inverter?.vendor_report?.received_ports?.backup_w;
  if (result.eps_w == null && Number.isFinite(backup) && vendorReceiptFresh(inverter.vendor_receipt)) {
    result.eps_w = backup;
    result.channels.eps_w = {...inverter.vendor_receipt, quality:'VENDOR_REPORTED', sources:[],
      source_clock:inverter.vendor_report.source_clock,
      source_device_name:equipmentCatalog([inverter])[0]?.title || inverter.name || inverter.id};
  }
  return result;
}
