import { l, number, date } from './i18n.js';
import { metricTiles, powerQuantity } from './ui-visuals.js';
import { equipmentIllustration, powerDial } from './equipment-visuals.js';
import { readingDetails } from './data-policy.js';
import { receiptView, measurementFresh, vendorReceiptFresh } from './vendor-freshness.js';
import { statusView } from './account-connection-state.js';
import { comparisonEntry } from './comparison-workspace.js';
import {relatedBatteries} from './related-batteries.js';
import {equipmentTypeLabel, equipmentFamily} from './equipment-labels.js';

const quantity = (value, unit) => typeof value === 'number' && Number.isFinite(value) ? number(value, 2) + ' ' + unit : '—';
const batteryEquipment = type => ['bank','battery','rack'].includes(equipmentFamily(type));

// Display-only native fallback. The adapter supplies reviewed labels and units;
// receipt freshness does not turn these values into verified measurements.
function nativeQuantity(latest, title, unit) {
  const scales = unit === 'kW' ? {W: 0.001, kW: 1} : {[unit]: 1};
  const points = (Array.isArray(latest.native?.dataList) ? latest.native.dataList : [])
    .filter(point => point?.title === title && !point.channel);
  if (!points.length) return null;
  const values = points.map(point => typeof point.value === 'number' && Number.isFinite(point.value)
    && Object.hasOwn(scales, point.unit) ? point.value * scales[point.unit] : null);
  return values[0] != null && values.every(value => value === values[0]) ? values[0] : null;
}

export function deviceReportPanel(ui, latest = {}, device = {}, related = {}) {
  let batteries=relatedBatteries(ui,device,related);
  const isBattery=batteryEquipment(device.type);
  const isMeter=equipmentFamily(device.type) === 'meter';
  let r = latest.reported || (batteries?{serial:device.vendor_id,periods:{}}:null);
  if (!r) return null;
  const {e, div, p, card, badge, select, field, table} = ui;
  const period = select([
    ['today', l('Hôm nay', 'Today')], ['week', l('Tuần này', 'This week')],
    ['month', l('Tháng này', 'This month')], ['year', l('Năm nay', 'This year')], ['total', l('Tích lũy', 'Lifetime')],
  ], r.periods?.today ? 'today' : Object.keys(r.periods || {})[0] || 'today');
  const energy = div('stack');
  const draw = () => {
    const values = r.periods?.[period.value] || {};
    const hasActive = Number.isFinite(values.active_production_kwh);
    energy.replaceChildren(metricTiles(ui, [
      ...(hasActive && values.generation_kwh == null ? [] :
        [['sun', l('Điện năng phát', 'Generation'), values.generation_kwh, 'kWh', 'green']]),
      ...(hasActive ? [['bolt', l('Điện năng tác dụng phát ra', 'Active energy produced'),
        values.active_production_kwh, 'kWh', 'blue']] : []),
      ...(Number.isFinite(values.consumption_kwh)
        ? [['home', l('Điện năng tiêu thụ', 'Consumption'), values.consumption_kwh, 'kWh', 'blue']] : []),
      ...(Number.isFinite(values.import_kwh)
        ? [['grid', l('Mua điện', 'Grid import'), values.import_kwh, 'kWh', 'blue']] : []),
      ...(Number.isFinite(values.export_kwh)
        ? [['grid', l('Lên lưới', 'Grid export'), values.export_kwh, 'kWh', 'green']] : []),
      ['battery', l('Điện năng sạc', 'Charge energy'), values.charge_kwh, 'kWh', 'solar'],
      ['bolt', l('Điện năng xả', 'Discharge energy'), values.discharge_kwh, 'kWh', 'purple'],
    ], 'device-energy-metrics'));
    if (!r.periods?.[period.value]) energy.append(p(l('Hãng chưa trả số liệu cho kỳ này.', 'No vendor data for this period.')));
  };
  period.onchange = draw;
  draw();
  const receiptStatus = div('row');
  const provenance = e('details', '', 'energy-source-detail device-report-source');
  provenance.append(e('summary', l('Nguồn & thời điểm đo', 'Source & measurement time')),
    p(l('Nhận lúc: ', 'Received: ') + date(latest.received_at)),
    p(l('Hạn bản nhận: ', 'Receipt deadline: ') + date(latest.receipt_valid_until)),
    p(r.source_clock ? l('Giờ đo từ hãng: ', 'Vendor measurement time: ') + date(r.source_clock) :
      l('Chưa có thời điểm đo xác minh.', 'Measurement time is unverified.')),
    ...(!isBattery && !isMeter?[p(l('AC có thể gồm điện từ pin; không đồng nghĩa công suất mặt trời.',
      'AC can include battery discharge; it is not the same as solar power.'))]:[]));
  const infoButton = ui.openEquipmentInfo && ui.btn ? ui.btn(l('Thông tin thiết bị', 'Equipment information'),
    ui.openEquipmentInfo, 'secondary equipment-info-trigger') : null;
  const identity = div('device-report-identity', div('device-report-emblem', equipmentIllustration(device.type)),
    e('span', l('Số liệu riêng của thiết bị', 'This device only'), 'eyebrow'),
    e('h3', device.name || equipmentTypeLabel(device.type)),
    e('span', device.vendor_id || r.serial, 'small muted'),
    batteries,receiptStatus,
    infoButton, comparisonEntry(ui, 'device', device.id), provenance);
  const power = div('device-report-power');
  const metrics = div('stack');
  const electricalPanel = div('stack');
  electricalPanel.hidden = true;
  function renderElectrical(fresh) {
    const reading = r.electrical;
    electricalPanel.hidden = !reading;
    if (!reading) {
      electricalPanel.replaceChildren();
      return;
    }
    const metricsFor = (spec, data) => spec.filter(([, , key]) => Number.isFinite(data?.[key]))
      .map(([icon, label, key, unit]) => [icon, l(...label), fresh ? data[key] : null, unit, 'blue']);
    const electrical = metricsFor([
      ['sun', ['Tổng công suất mặt trời hãng báo', 'Reported total solar power'], 'solar_w', 'W'],
      ['home', ['Tổng công suất tiêu thụ', 'Total consumption power'], 'consumption_w', 'W'],
      ['grid', ['Công suất lưới (dấu gốc)', 'Grid power (vendor sign)'], 'reported_grid_w', 'W'],
      ['activity', ['Tần số lưới', 'Grid frequency'], 'grid_frequency_hz', 'Hz'],
    ], reading);
    const batteryFields = [
      ['battery', ['Điện áp pin', 'Battery voltage'], 'voltage_v', 'V'],
      ['bolt', ['Công suất pin (dấu gốc)', 'Battery power (vendor sign)'], 'reported_power_w', 'W'],
      ['battery', ['SOC từ BMS', 'BMS state of charge'], 'bms_soc_pct', '%'],
      ['activity', ['SOH từ BMS', 'BMS state of health'], 'bms_soh_pct', '%'],
      ['thermometer', ['Nhiệt độ pin', 'Battery temperature'], 'temperature_c', '°C'],
    ];
    const pack = (title, values) => {
      const items = metricsFor(batteryFields, values);
      return items.length ? [e('h4', title), metricTiles(ui, items, 'device-power-metrics')] : [];
    };
    const phases = Object.entries(reading.grid_phases || {});
    const phaseColumns = [
      ['voltage_v', l('Điện áp', 'Voltage'), 'V'], ['current_a', l('Dòng điện', 'Current'), 'A'],
      ['reported_power_w', l('Công suất (dấu gốc)', 'Power (vendor sign)'), 'W'],
      ['reported_reactive_var', l('Công suất phản kháng (dấu gốc)', 'Reactive power (vendor sign)'), 'var'],
    ].filter(([key]) => phases.some(([, values]) => Number.isFinite(values[key])));
    electricalPanel.replaceChildren(
      ...(electrical.length ? [metricTiles(ui, electrical, 'device-power-metrics')] : []),
      ...(phaseColumns.length ? [e('h4', l('Số đo lưới theo pha', 'Grid measurements by phase')),
        table([l('Pha', 'Phase'), ...phaseColumns.map(([, label]) => label)],
          phases.map(([phase, values]) => [phase, ...phaseColumns.map(([key, , unit]) => quantity(fresh ? values[key] : null, unit))]))] : []),
      ...pack(l('Pin do biến tần báo cáo', 'Battery reported by the inverter'), reading.battery),
      ...pack(l('Pin thứ hai', 'Second battery'), reading.battery2),
    );
  }
  const updateReceipt = fresh => {
    const nativePv = nativeQuantity(latest, 'dc_input_total_power', 'kW');
    const receivedPv = r.received_pv_input_w == null ? null : r.received_pv_input_w / 1000;
    const pv = fresh ? (r.pv_dc_kw ?? receivedPv ?? (nativePv != null && nativePv >= 0 ? nativePv : null)) : null;
    const temperature = fresh ? (r.temperature_c ?? nativeQuantity(latest, 'chamber_temperature', '°C')) : null;
    const battery2Soc = r.received_ports?.battery2_soc;
    const pvPrimary = !isBattery && r.ac_kw == null && pv != null;
    receiptStatus.replaceChildren(badge(l('Hãng báo cáo', 'Vendor reported'), 'warn'),
      badge(fresh ? l('Bản nhận còn hạn', 'Receipt current') : l('Bản nhận đã hết hạn / không hợp lệ', 'Receipt expired / invalid'), 'warn'));
    if (isMeter) {
      power.replaceChildren(metricTiles(ui, [[
        'bolt', l('Công suất tác dụng (dấu gốc)', 'Active power (vendor sign)'),
        powerQuantity(fresh ? r.meter_ac_kw : null), '', 'blue',
      ]], 'device-primary-reading'));
      return;
    }
    power.replaceChildren(...(isBattery?[metricTiles(ui,[
      ['battery','SOC',fresh?r.battery_soc_pct:null,'%', 'green'],
      ['bolt',l('Công suất hãng','Reported power'),powerQuantity(fresh?r.battery_power_kw:null),'','blue'],
    ],'device-battery-metrics')]:pvPrimary?[metricTiles(ui,[
      ['sun',l('Đầu vào PV','PV input'),powerQuantity(pv),'','solar'],
    ],'device-primary-reading')]:[powerDial(fresh ? r.ac_kw : null, r.rated_kw),
      div('device-report-rating', e('span', l('Công suất định mức', 'Rated output')),
        e('strong', quantity(r.rated_kw, 'kW')))]),
      ...(!fresh ? [p(l('Cần cập nhật số liệu.', 'Refresh readings to update.'), 'field-help')] : []));
    metrics.replaceChildren(...(isBattery?[]:[metricTiles(ui, [
      ...(!pvPrimary?[['sun', l('Tổng đầu vào DC / PV', 'Total DC / PV input'), pv, 'kW', 'solar']]:[]),
      ['thermometer', l('Nhiệt độ biến tần', 'Inverter temperature'), temperature, '°C', 'purple'],
      ...(Number.isFinite(r.battery_soc_pct) ? [
        ['battery', l('SOC do biến tần báo cáo', 'Inverter-reported SOC'), fresh ? r.battery_soc_pct : null, '%', 'green'],
      ] : []),
      ...(Number.isFinite(battery2Soc) ? [
        ['battery', l('SOC pin 2', 'Battery 2 SOC'), fresh ? battery2Soc : null, '%', 'green'],
      ] : []),
    ], 'device-power-metrics')]));
    if (!isBattery) {
      renderElectrical(fresh);
    }
  };
  const monitor = card(isMeter ? l('Giám sát công tơ', 'Meter monitoring') :
    isBattery?l('Giám sát pin','Battery monitoring'):l('Giám sát biến tần', 'Inverter monitoring'),
    power, metrics, electricalPanel);
  const energyCard = card(l('Điện năng theo kỳ', 'Energy by period'),
    field(l('Kỳ điện năng thiết bị', 'Device energy period'), period), energy,
    readingDetails(ui, p(l('Bộ đếm do hãng trả riêng cho biến tần này. Không phải số liệu tổng nhà máy; chưa xác minh ranh giới múi giờ của kỳ.',
      'Vendor counters for this inverter only, not station totals. Calendar timezone boundaries remain unverified.'))));
  energyCard.classList.add('device-report-energy');
  const root = receiptView(latest, updateReceipt, 'device-report-panel');
  root.append(identity, div('stack', monitor, ...(isBattery || isMeter ? [] : [energyCard])));
  root.setAttribute('aria-label', isMeter ? l('Tổng quan riêng của công tơ', 'Individual meter overview') :
    isBattery ? l('Tổng quan riêng của pin','Individual battery overview') : l('Tổng quan riêng của biến tần', 'Individual inverter overview'));
  root.updateData = (next, nextRelated) => {
    latest = next || {};
    r = latest.reported || {periods:{}};
    draw();
    root.configure(latest, updateReceipt);
    const paragraphs = provenance.querySelectorAll('p');
    paragraphs[0].textContent = l('Nhận lúc: ', 'Received: ') + date(latest.received_at);
    paragraphs[1].textContent = l('Hạn bản nhận: ', 'Receipt deadline: ') + date(latest.receipt_valid_until);
    paragraphs[2].textContent = r.source_clock ? l('Giờ đo từ hãng: ', 'Vendor measurement time: ') + date(r.source_clock) :
      l('Chưa có thời điểm đo xác minh.', 'Measurement time is unverified.');
    if(nextRelated!==undefined) {
      if(batteries)batteries.updateData(nextRelated);
      else {
        batteries=relatedBatteries(ui,device,nextRelated);
        if(batteries)identity.insertBefore(batteries,receiptStatus);
      }
    }
  };
  return root;
}

export function equipmentPower(ui, device) {
  const battery = batteryEquipment(device.type);
  const meter = equipmentFamily(device.type) === 'meter';
  const report = device.vendor_report || {};
  const pvInput = Number.isFinite(report.received_pv_input_w) ? report.received_pv_input_w / 1000 : report.pv_dc_kw;
  const [nativePower, prefix] = battery
    ? [report.battery_power_kw, l('Pin', 'Battery')]
    : meter ? [report.meter_ac_kw, l('Công tơ (dấu gốc)', 'Meter (vendor sign)')]
      : Number.isFinite(report.ac_kw) ? [report.ac_kw, 'AC'] : [pvInput, l('Đầu vào PV', 'PV input')];
  const currentPV = !battery && !meter && Number.isFinite(device.power_kw);
  if (!currentPV && !Number.isFinite(nativePower)) return ui.e('b', '—');
  const value = ui.e('b'), label = ui.e('small', '', 'muted');
  const root = statusView(() => {
    const canonical = currentPV && measurementFresh(device.reading_channels?.power_kw);
    const native = Number.isFinite(nativePower) && vendorReceiptFresh(device.vendor_receipt);
    const amount = powerQuantity(canonical ? device.power_kw : native ? nativePower : null);
    const source = canonical ? l('PV · số đo chuẩn hóa', 'PV · normalized reading') :
      native ? prefix + l(' · hãng báo cáo', ' · vendor reported') :
      currentPV ? l('PV · số đo đã cũ / thiếu thời điểm đo', 'PV · reading expired / measurement time missing') :
      Number.isFinite(nativePower) ? prefix + l(' · bản nhận hết hạn / không hợp lệ', ' · receipt expired / invalid') : '';
    if (value.textContent !== amount) value.textContent = amount;
    if (label.textContent !== source) label.textContent = source;
  });
  root.className = 'stack gap-none';
  root.append(value, label);
  return root;
}

export function equipmentSoc(ui, device) {
  const report = device.vendor_report;
  const whole = report?.battery_soc_pct;
  const port = device.type === 'INVERTER' ? report?.received_ports?.battery1_soc : null;
  if (![device.soc_pct, whole, port].some(Number.isFinite)) return ui.e('span', '—');
  const value = ui.e('span');
  const source = ui.e('small', '', 'muted');
  const root = statusView(() => {
    const canonical = Number.isFinite(device.soc_pct) && measurementFresh(device.reading_channels?.soc_pct);
    const native = vendorReceiptFresh(device.vendor_receipt) ? whole ?? port : null;
    const portOnly = !canonical && whole == null && Number.isFinite(native);
    const amount = quantity(canonical ? device.soc_pct : native, '%');
    if (value.textContent !== amount) value.textContent = amount;
    value.title = canonical ? l('SOC · số đo chuẩn hóa', 'SOC · normalized reading') :
      Number.isFinite(native) ? l('SOC · hãng báo cáo', 'SOC · vendor reported') : '';
    source.hidden = !portOnly;
  });
  root.className = 'stack gap-none';
  source.textContent = l('Pin 1', 'Battery 1');
  root.append(value, source);
  return root;
}
