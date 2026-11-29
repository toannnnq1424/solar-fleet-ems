import { seriesSpacing } from './series-spacing.js';
import { l, t, number } from './i18n.js';
import { deviceStatusPlot } from './device-period-chart.js';
import { readingEventApplies, readingAccessRevoked } from './vendor-live-panel.js';
import { expandedPanel } from './panel-expand.js';
import { wideTable, timeMatrix } from './wide-table.js';
import { downloadBlob, downloadVendorSeries } from './vendor-series-csv.js';
import { inverterSheet, reportWorkbook } from './report-workbook.js';
import { icon } from './icons.js';

const numeric = value => typeof value === 'number' && Number.isFinite(value);
const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value)
  && Number.isFinite(Date.parse(value)) ? Date.parse(value) : null;
const validDay = day => /^\d{4}-\d{2}-\d{2}$/.test(day || '') &&
  Number.isFinite(Date.parse(day + 'T00:00:00Z')) &&
  new Date(day + 'T00:00:00Z').toISOString().slice(0, 10) === day;
const shiftDay = (day, offset) => new Date(Date.parse(day + 'T00:00:00Z') + offset * 86400000)
  .toISOString().slice(0, 10);
const tones = ['generation', 'consumption', 'discharge', 'self-use',
  'load-phase-a', 'load-phase-b', 'load-phase-c', 'grid-phase-a', 'grid-phase-b', 'grid-phase-c'];
const energyLabels = {
  generated_energy: () => l('Lượng điện năng phát', 'Generated energy'),
  consumed_energy: () => l('Điện năng tiêu thụ', 'Consumed energy'),
  imported_energy: () => l('Điện mua', 'Imported energy'),
  exported_energy: () => l('Điện lên lưới', 'Exported energy'),
  charging_energy: () => l('Năng lượng sạc', 'Charge energy'),
  discharging_energy: () => l('Lượng xả', 'Discharge energy'),
  battery1_charge_energy: () => l('Sạc pin 1', 'Battery 1 charge'),
  battery1_discharge_energy: () => l('Xả pin 1', 'Battery 1 discharge'),
  battery2_charge_energy: () => l('Sạc pin 2', 'Battery 2 charge'),
  battery2_discharge_energy: () => l('Xả pin 2', 'Battery 2 discharge'),
};
const operationLabels = {
  TotalActiveACOutputPower: () => l('Tổng công suất tác dụng đầu ra AC', 'Total active AC output power'),
  TotalConsumptionPower: () => l('Tổng công suất tiêu thụ', 'Total consumption power'),
  TotalGridPower: () => l('Tổng công suất lưới', 'Total grid power'),
  BatteryPower: () => l('Công suất pin', 'Battery power'),
  SOC: () => l('Mức sạc pin', 'Battery state of charge'),
  BatteryVoltage: () => l('Điện áp pin', 'Battery voltage'),
  BatteryPower2: () => l('Công suất pin 2 (dấu gốc)', 'Battery 2 power (vendor sign)'),
  SoC2: () => l('SOC pin 2', 'Battery 2 SOC'),
  BatteryVoltage2: () => l('Điện áp pin 2', 'Battery 2 voltage'),
  DailyChargingEnergy: () => l('Bộ đếm điện năng sạc ngày', 'Daily charge energy counter'),
  DailyDischargingEnergy: () => l('Bộ đếm điện năng xả ngày', 'Daily discharge energy counter'),
  GridPowerL1: () => l('Công suất lưới L1 (dấu gốc)', 'L1 grid power (vendor sign)'),
  GridPowerL2: () => l('Công suất lưới L2 (dấu gốc)', 'L2 grid power (vendor sign)'),
  GridPowerL3: () => l('Công suất lưới L3 (dấu gốc)', 'L3 grid power (vendor sign)'),
  pv_power: () => l('Công suất PV', 'PV power'),
  grid_power: () => l('Công suất lưới', 'Grid power'),
  load_power: () => l('Công suất tải', 'Load power'),
  backup_load_power: () => l('Công suất tải dự phòng', 'Backup load power'),
  ac_coupling_power: () => l('Công suất AC coupling', 'AC coupling power'),
  temperature: () => l('Nhiệt độ', 'Temperature'),
  voltage: () => l('Điện áp', 'Voltage'),
  current: () => l('Dòng điện', 'Current'),
  power: () => l('Công suất', 'Power'),
  active_power: () => l('Công suất tác dụng', 'Active power'),
  reactive_power: () => l('Công suất phản kháng', 'Reactive power'),
  power_factor: () => l('Hệ số công suất', 'Power factor'),
  battery1_power: () => l('Công suất pin 1', 'Battery 1 power'),
  battery2_power: () => l('Công suất pin 2', 'Battery 2 power'),
  battery1_soc: () => l('SOC pin 1', 'Battery 1 SOC'),
  battery2_soc: () => l('SOC pin 2', 'Battery 2 SOC'),
  generator_power: () => l('Công suất máy phát', 'Generator power'),
};
const groupLabels = {
  operation_summary: () => l('Vận hành', 'Operation'),
  power_flows: () => l('Công suất PV, tải và lưới', 'PV, load and grid power'),
  battery_measurements: () => l('Pin', 'Battery'),
  inverter_output_phases: () => l('Công suất AC theo pha', 'AC power by phase'),
  battery_daily_counters: () => l('Bộ đếm sạc/xả ngày', 'Daily charge/discharge counters'),
  grid_power_phases: () => l('Công suất lưới theo pha', 'Grid power by phase'),
  grid_measurements: () => l('Lưới điện', 'Grid'),
  load_measurements: () => l('Tải', 'Load'),
  backup_measurements: () => l('Tải dự phòng', 'Backup load'),
  generator_measurements: () => l('Máy phát', 'Generator'),
  battery1_measurements: () => l('Pin 1', 'Battery 1'),
  battery2_measurements: () => l('Pin 2', 'Battery 2'),
  temperature: () => l('Nhiệt độ', 'Temperature'),
};
export const seriesLabel = series => {
  if (Object.hasOwn(operationLabels, series.label)) return operationLabels[series.label]();
  const semantic = series.label?.split(':').at(-1);
  if (Object.hasOwn(operationLabels, semantic) && /^(?:MPPT-\d+|PHASE-[ABC]):/.test(series.label)) {
    const channel = series.label.split(':')[0].replace('PHASE-', l('Pha ', 'Phase '));
    return channel + ' · ' + operationLabels[semantic]();
  }
  if (Object.hasOwn(energyLabels, series.label)) return energyLabels[series.label]();
  const channel = series.id.match(/(?:^|:)(MPPT-?\d+|PV-?\d+|PHASE-[ABC])(?=:|$)/i)?.[1];
  const label = t(series.label || series.id);
  return channel && !label.includes(channel)
    ? label + ' · ' + channel.replace('PHASE-', l('Pha ', 'Phase ')) : label;
};
const valueLabel = (value, unit) => numeric(value) ? number(value, 4) + (unit ? ' ' + unit : '') : '—';
const chartPeriods = ['day', 'week', 'month', 'year'];
const groupPeriods = group => Array.isArray(group?.periods)
  ? chartPeriods.filter(period => group.periods.includes(period)) : ['day'];
const svgNode = (tag, attrs = {}, text = '') => {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  node.textContent = text;
  return node;
};

const clockFormats = new Map();
const sourceDayFormats = new Map();

export function chartSourceDay(stamp, zone) {
  const timestamp = instant(stamp);
  if (timestamp === null) return null;
  const fixed = /^UTC([+-])(\d{2}):(\d{2})$/.exec(zone || '');
  if (fixed && +fixed[2] <= 14 && +fixed[3] < 60) {
    const offset = (+fixed[2] * 60 + +fixed[3]) * (fixed[1] === '+' ? 1 : -1);
    return new Date(timestamp + offset * 60000).toISOString().slice(0,10);
  }
  try {
    let formatter = sourceDayFormats.get(zone);
    if (!formatter) {
      formatter = new Intl.DateTimeFormat('sv-SE', {timeZone:zone, year:'numeric', month:'2-digit', day:'2-digit'});
      if (sourceDayFormats.size >= 24) sourceDayFormats.delete(sourceDayFormats.keys().next().value);
      sourceDayFormats.set(zone,formatter);
    }
    const key = formatter.format(timestamp);
    return validDay(key) ? key : null;
  } catch { return null; }
}

export function clockLabel(timestamp, zone) {
  const time = instant(timestamp);
  if (time === null) return '—';
  const fixed = /^UTC([+-])(\d{2}):(\d{2})$/.exec(zone || '');
  if (fixed && +fixed[2] <= 14 && +fixed[3] < 60) {
    const offset = (+fixed[2] * 60 + +fixed[3]) * (fixed[1] === '+' ? 1 : -1);
    return new Date(time + offset * 60000).toISOString().slice(0, 19).replace('T', ' ');
  }
  try {
    let formatter = clockFormats.get(zone);
    if (!formatter) {
      formatter = new Intl.DateTimeFormat(undefined, {timeZone: zone,
        dateStyle: 'short', timeStyle: 'medium', hour12: false});
      if (clockFormats.size >= 24) clockFormats.delete(clockFormats.keys().next().value);
      clockFormats.set(zone, formatter);
    }
    return formatter.format(time);
  } catch { return timestamp; }
}

function calendarLabel(day) {
  return validDay(day) ? new Intl.DateTimeFormat(undefined, {
    dateStyle: 'short', timeZone: 'UTC',
  }).format(new Date(day + 'T00:00:00Z')) : '—';
}

export function monthLabel(day, short = false) {
  return validDay(day) ? new Intl.DateTimeFormat(undefined, {
    month: 'short', ...(short ? {} : {year: 'numeric'}), timeZone: 'UTC',
  }).format(new Date(day + 'T00:00:00Z')) : '—';
}

// Normalize offsets while retaining the vendor's full subsecond precision.
export function chartInstant(timestamp) {
  const parts = typeof timestamp === 'string' && /^(.*:\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2})$/.exec(timestamp);
  if (!parts) return null;
  const seconds = Date.parse(parts[1] + parts[3]);
  if (!Number.isFinite(seconds)) return null;
  const base = new Date(seconds).toISOString().slice(0,19);
  return base + '.' + (parts[2] || '').padEnd(9,'0') + 'Z';
}

function orderedChartInstants(timestamps) {
  let previous = null;
  for (const stamp of timestamps) {
    const instant = chartInstant(stamp);
    if (instant === null || (previous !== null && instant <= previous)) return false;
    previous = instant;
  }
  return true;
}

export function validDeviceChart(data, id, group, day, period, timezone) {
  return !!data && data.device_id === id && data.group === group && data.day === day &&
    (data.period || 'day') === period && data.timezone === timezone &&
    (period !== 'year' || (validDay(data.start_day) && validDay(data.end_day) &&
      data.start_day === day.slice(0, 4) + '-01-01' && day <= data.end_day &&
      data.end_day.slice(0, 4) === day.slice(0, 4))) &&
    data.quality === 'VENDOR_REPORTED' && data.control_eligible === false &&
    Array.isArray(data.timestamps) && data.timestamps.length <= 1500 &&
    orderedChartInstants(data.timestamps) &&
    Array.isArray(data.series) && data.series.length <= 96 &&
    data.series.every(series => series && typeof series.id === 'string' && typeof series.unit === 'string' &&
      Array.isArray(series.values) && series.values.length === data.timestamps.length &&
      series.values.every(value => value === null || numeric(value))) &&
    new Set(data.series.map(series => series.id)).size === data.series.length;
}

export function deviceEnergyGrid(data) {
  const period = data.period || 'day';
  const day = data.day;
  const start = data.start_day || (period === 'day' ? day : null);
  const end = data.end_day || (period === 'day' ? day : null);
  if (!validDay(day) || !validDay(start) || !validDay(end) || !(start <= day && day <= end)) return null;
  const yearly = period === 'year';
  const through = Date.parse(end), from = Date.parse(start);
  if (yearly ? start !== day.slice(0, 4) + '-01-01' || end.slice(0, 4) !== day.slice(0, 4)
    : through - from > 30 * 86400000) return null;
  const buckets = yearly
    ? Array.from({length:Number(end.slice(5,7))}, (_, index) => start.slice(0, 5) + String(index + 1).padStart(2, '0'))
    : Array.from({length:(through - from) / 86400000 + 1}, (_, index) => shiftDay(start, index));
  const indices = new Map();
  for (const [index, stamp] of data.timestamps.entries()) {
    const date = chartSourceDay(stamp, data.timezone);
    if (!date || date < start || date > end || (yearly && !date.endsWith('-01'))) return null;
    const bucket = yearly ? date.slice(0, 7) : date;
    if (indices.has(bucket)) return null;
    indices.set(bucket, index);
  }
  return {start, end, buckets, indices};
}

export function deviceEnergyTotals(series, grid) {
  const samples = grid.buckets.map(key => series.values[grid.indices.get(key)] ?? null);
  const count = samples.filter(numeric).length;
  const sum = count === samples.length ? samples.reduce((total, value) => total + value, 0) : null;
  return {samples, count, total:numeric(sum) ? sum : null};
}

function observedHighlights(ui, data, selected, open) {
  const {e, div} = ui;
  if (!Array.isArray(data.observed_extrema)) return {};
  const extrema = new Map(data.observed_extrema.filter(Boolean).map(row => [row.series_id, row]));
  const observations = selected.flatMap(series => {
    const row = extrema.get(series.id);
    const validIndex = index => Number.isInteger(index) && numeric(series.values[index]);
    return row && Number.isInteger(row.samples) && row.samples > 0 && row.samples <= data.timestamps.length &&
      validIndex(row.min_index) && validIndex(row.max_index) ? [{series, ...row}] : [];
  });
  if (!observations.length) return {};
  const value = (series, index) => valueLabel(series.values[index], series.unit);
  const when = index => clockLabel(data.timestamps[index], data.timezone);
  const preferred = ['pv_power', 'pDc', 'load_power', 'pAc', 'grid_power'];
  const featured = preferred.flatMap(key =>
    observations.filter(({series}) => series.id === key || series.label === key)).slice(0, 3);
  const cards = featured.length ? div('chart-observed-peaks', ...featured.map(({series, max_index}) =>
    div('chart-observed-peak', e('span', seriesLabel(series)), e('strong', value(series, max_index)),
      e('small', l('Cao nhất lúc ', 'Highest at ') + when(max_index), 'muted')))) : null;
  const details = e('details', '', 'device-chart-observations energy-source-detail');
  details.open = open;
  const name = l('Cực trị và số mốc có dữ liệu', 'Extrema and sample coverage');
  const row = (tag, values, parent) => {
    const node = e('tr');
    for (const text of values) {
      const cell = e(tag, text);
      if (tag === 'th') cell.scope = 'col';
      node.append(cell);
    }
    parent.append(node);
  };
  const table = e('table'), head = e('thead'), body = e('tbody');
  row('th', [l('Chỉ số', 'Metric'), l('Thấp nhất', 'Lowest'), l('Cao nhất', 'Highest'),
    l('Mốc có số đo', 'Timestamps with readings')], head);
  for (const {series, min_index, max_index, samples} of observations) row('td', [
    seriesLabel(series), value(series, min_index) + ' · ' + when(min_index),
    value(series, max_index) + ' · ' + when(max_index),
    number(samples, 0) + ' / ' + number(data.timestamps.length, 0),
  ], body);
  table.append(head, body);
  details.append(e('summary', name),
    e('p', l('Tính trên các mốc hãng trả về, giữ nguyên dấu và đơn vị. Khi bằng nhau, hiển thị mốc đầu tiên.',
      'Calculated from vendor timestamps using the original sign and unit. Ties show the first observation.'), 'small muted'),
    wideTable(div('table-scroll', table), name));
  return {cards, details};
}

if (!customElements.get('solar-device-vendor-chart')) {
  customElements.define('solar-device-vendor-chart', class extends HTMLElement {
    connectedCallback() { this.startRefresh?.(); }
    disconnectedCallback() { queueMicrotask(() => { if (!this.isConnected) this.retireChart?.(); }); }
  });
}

// Mount once in deviceLiveMonitor's stable chart slot, outside replaced readings.
// Device monitoring opens the default chart when visible. A current chart
// follows the adapter cadence; historical dates and reports are user-selected.
export function deviceVendorChart(ui, id, {siteId, operationDay, reportKind, reportSubject, focusKind, selection, autoLoad = false, inContext = () => true} = {}) {
  const {e, div, api, card, field} = ui;
  const requestedKind = reportKind || focusKind;
  const root = e('solar-device-vendor-chart', '', 'stack device-vendor-chart vendor-power-chart');
  const content = div('device-vendor-chart-content stack');
  const status = e('p', reportKind === 'operation' && validDay(selection?.day) ?
    l('Ngày đã chọn ', 'Selected day ') + calendarLabel(selection.day) : reportKind === 'operation' ?
    l('Bảng hiển thị các mốc giờ hãng trả về.', 'The table shows timestamps received from the vendor.') :
    reportKind === 'energy' ? l('Chọn kỳ để xem điện năng phát, sạc và xả.', 'Choose a period to see generation, charge and discharge.') :
    autoLoad ? l('Đang chuẩn bị biểu đồ từ hãng…', 'Preparing vendor chart…') :
    l('Chọn tải để xem lịch sử từ hãng.', 'Load to view vendor history.'), 'small muted');
  status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite');
  const groups = div('power-chart-actions segmented-controls');
  groups.setAttribute('role', 'group'); groups.setAttribute('aria-label', l('Nhóm biểu đồ', 'Chart group'));
  const channel = e('select');
  const channelField = field(l('Nhóm số đo', 'Measurement group'), channel);
  channelField.classList.add('device-chart-channel-field');
  channelField.hidden = true;
  const controls = div('power-chart-toolbar'); controls.hidden = true;
  const dayInput = e('input'); dayInput.type = 'date';
  const periodInput = e('select'); periodInput.setAttribute('aria-label', l('Khoảng biểu đồ', 'Chart period'));
  for (const [value, label] of [['day', l('Ngày', 'Day')], ['week', l('Tuần', 'Week')], ['month', l('Tháng', 'Month')], ['year', l('Năm', 'Year')]]) {
    const option = e('option', label); option.value = value; periodInput.append(option);
  }
  periodInput.hidden = true;
  const dayField = field(l('Ngày biểu đồ', 'Chart day'), dayInput);
  const yearInput = e('input'); yearInput.type = 'number'; yearInput.min = '1'; yearInput.step = '1';
  const yearField = field(l('Năm biểu đồ', 'Chart year'), yearInput);
  yearField.hidden = true;
  const endpoint = '/devices/' + encodeURIComponent(id) + '/charts';
  let catalogue = null, selectedGroup = selection?.group || '', selectedDay = selection?.day || '', revision = 0, busy = false;
  let alarmDay = reportKind === 'operation' && validDay(selection?.alarmDay) ? selection.alarmDay : '';
  let report = null, tableShown = !!reportKind, matrixShown = !!reportKind, matrixWindow = 0, selectedPeriod = 'day';
  let initialRead = autoLoad, timer, lastReadAt = 0, paintPending = false, automaticStopped = false;
  let deferredRead = null, retryCount = 0, failedStep = 'catalogue';
  const hiddenSeries = new Map();
  const hidden = () => {
    if (!hiddenSeries.has(selectedGroup)) hiddenSeries.set(selectedGroup, new Set());
    return hiddenSeries.get(selectedGroup);
  };
  // Own disabled states: the shared async button wrapper re-enables a button
  // after its action, which would override date-boundary and loading states.
  const button = (label, action, cls = 'secondary') => {
    const node = e('button', label, cls); node.type = 'button'; node.onclick = action; return node;
  };
  const loadButton = button(operationDay ? l('Tải đồ thị ngày báo động', 'Load alarm-day chart') :
    reportKind ? l('Tải báo cáo', 'Load report') : l('Tải biểu đồ', 'Load chart'), () => loadCatalogue());
  loadButton.hidden = autoLoad;
  const retry = button(l('Thử lại', 'Retry'), () => { failedStep === 'series' ? loadChart() : loadCatalogue(); });
  retry.hidden = true;
  const stepPeriod = direction => {
    if (selectedPeriod === 'year') {
      changeDay(String(Number(selectedDay.slice(0,4)) + direction).padStart(4, '0') + '-01-01');
      return;
    }
    let target = shiftDay(selectedDay, direction * (selectedPeriod === 'week' ? 7 : 1));
    if (selectedPeriod === 'month') {
      const date = new Date(selectedDay + 'T00:00:00Z'); date.setUTCDate(1); date.setUTCMonth(date.getUTCMonth() + direction);
      target = date.toISOString().slice(0, 10);
    }
    changeDay(target < dayInput.min ? dayInput.min : target > dayInput.max ? dayInput.max : target);
  };
  const previous = button('', () => stepPeriod(-1), 'secondary chart-date-icon chart-date-previous');
  const next = button('', () => stepPeriod(1), 'secondary chart-date-icon');
  const refresh = button('', () => { if (!busy) loadCatalogue(); }, 'secondary chart-date-icon');
  previous.append(icon('chevronRight')); next.append(icon('chevronRight')); refresh.append(icon('refresh'));
  function nameAction(node, label) {
    node.setAttribute('aria-label', label);
    node.title = label;
  }
  nameAction(refresh, l('Làm mới biểu đồ', 'Refresh chart'));
  controls.append(groups, channelField, div('power-chart-actions device-chart-date-actions', periodInput, previous, dayField, yearField, next, refresh));
  root.append(div('power-chart-actions device-chart-request', loadButton, retry), controls, status, content);

  const current = request => request === revision && root.isConnected && inContext();
  function syncControls() {
    const group = catalogue?.groups.find(group => group.id === selectedGroup);
    root.classList.toggle('device-chart-energy', group?.kind === 'energy');
    const periods = groupPeriods(group);
    if (!periods.includes(selectedPeriod)) selectedPeriod = periods[0];
    periodInput.hidden = periods.length < 2; periodInput.value = selectedPeriod;
    for (const option of periodInput.options) option.disabled = !periods.includes(option.value);
    const yearly = selectedPeriod === 'year';
    yearField.hidden = !yearly; dayField.hidden = yearly;
    if (!yearly && selectedDay && selectedDay < dayInput.min) selectedDay = catalogue?.today || selectedDay;
    dayInput.value = selectedDay;
    yearInput.max = dayInput.max.slice(0, 4);
    yearInput.value = selectedDay.slice(0, 4);
    dayField.firstElementChild.textContent = selectedPeriod === 'month' ? l('Ngày trong tháng', 'Day in report month') :
      selectedPeriod === 'week' ? l('Ngày trong tuần', 'Day in report week') : l('Ngày biểu đồ', 'Chart day');
    nameAction(previous, selectedPeriod === 'day' ? l('Ngày trước', 'Previous day') : l('Kỳ trước', 'Previous period'));
    nameAction(next, selectedPeriod === 'day' ? l('Ngày sau', 'Next day') : l('Kỳ sau', 'Next period'));
    previous.disabled = !selectedDay || (yearly ? selectedDay.slice(0,4) === '0001' : periodKey(selectedDay) <= periodKey(dayInput.min));
    next.disabled = !selectedDay || periodKey(selectedDay) >= periodKey(dayInput.max);
    for (const node of groups.children) node.setAttribute('aria-pressed', String(node.dataset.group === selectedGroup));
    channel.value = selectedGroup;
  }
  function selectGroup(id) {
    if (selectedGroup === id) return;
    selectedGroup = id;
    if (selection) selection.group = id;
    syncControls();
    loadChart();
  }
  channel.onchange = () => selectGroup(channel.value);
  function begin(automatic = false, retrying = false) {
    deferredRead = null;
    if (!retrying) retryCount = 0;
    ++revision; busy = true; lastReadAt = Date.now(); retry.hidden = true;
    retry.textContent = l('Thử lại', 'Retry');
    if (!automatic) { report = null; paintPending = false; content.replaceChildren(); }
    loadButton.disabled = refresh.disabled = true; root.setAttribute('aria-busy', 'true');
    if (!automatic) status.textContent = l('Đang tải biểu đồ…', 'Loading chart…');
    return revision;
  }
  function finish() {
    busy = false; lastReadAt = Date.now();
    root.setAttribute('aria-busy', 'false'); loadButton.disabled = refresh.disabled = false;
  }
  function fail(error, step = 'series') {
    failedStep = step;
    report = null; content.replaceChildren(); finish(); retry.hidden = false;
    status.textContent = l('Không tải được biểu đồ: ', 'Chart unavailable: ') +
      (error?.message || l('Lỗi phản hồi.', 'Invalid response.'));
  }
  function updateUnavailable() {
    failedStep = 'series';
    retry.hidden = false;
    status.textContent = l('Chưa cập nhật được biểu đồ. Thử lại sau.', 'Chart update unavailable. Retrying later.');
  }
  function deferRead(error, step) {
    if (operationDay || retryCount >= 3 || readingAccessRevoked(error)) return;
    const code = error?.code;
    const delay = ['device_discovery_required', 'vendor_read_context_changed'].includes(code) ? 15 :
      ['local_rate_budget_exhausted', 'vendor_rate_limited', 'vendor_backoff_active'].includes(code) || error?.status === 429 ? 60 : 0;
    if (!delay) return;
    const waitingForInventory = code === 'device_discovery_required';
    deferredRead = {step, waitingForInventory, at: Date.now() + Math.max(5, error.retryAfterSeconds ?? delay) * 1000};
    status.textContent = waitingForInventory
      ? l('Đang chờ đồng bộ danh mục. Biểu đồ sẽ tự thử lại.', 'Waiting for inventory. The chart will retry automatically.')
      : l('Chưa đọc được dữ liệu. Biểu đồ sẽ tự thử lại.', 'Chart data is temporarily unavailable. The chart will retry automatically.');
  }
  const invalid = () => new Error(l('Phản hồi biểu đồ không hợp lệ.', 'Invalid chart response.'));
  async function loadCatalogue(retrying = false) {
    if (!current(revision) || busy) return;
    const request = begin(false, retrying);
    try {
      const data = await api(endpoint);
      if (!current(request)) return;
      if (data?.available === false) {
        catalogue = null; controls.hidden = true; loadButton.hidden = true; finish();
        status.textContent = l('Thiết bị chưa hỗ trợ lịch sử biểu đồ từ hãng.', 'Vendor chart history is not supported for this device.');
        return;
      }
      if (data?.available !== true || data.device_id !== id || !validDay(data.today) ||
          typeof data.timezone !== 'string' || !Array.isArray(data.groups) || !data.groups.length ||
          data.groups.some(group => !group || typeof group.id !== 'string' || !group.id || !groupPeriods(group).length) ||
          new Set(data.groups.map(group => group.id)).size !== data.groups.length) throw invalid();
      const scopedGroups = requestedKind ? data.groups.filter(group => group.kind === requestedKind) : data.groups;
      if (requestedKind) {
        const reportGroup = scopedGroups.find(group => group.id === selectedGroup) || scopedGroups[0];
        if (!reportGroup) {
          controls.hidden = true; loadButton.hidden = true; finish();
          status.textContent = reportKind
            ? l('Thiết bị chưa có loại báo cáo này từ hãng.', 'This vendor report type is unavailable for the device.')
            : focusKind === 'operation'
              ? l('Hãng chưa cung cấp đồ thị vận hành cho biến tần này.', 'Vendor operation charts are unavailable for this inverter.')
              : l('Hãng chưa cung cấp đường cong MPPT cho thiết bị này.', 'Vendor MPPT curves are unavailable for this device.');
          return;
        }
        selectedGroup = reportGroup.id;
        if (!catalogue) selectedPeriod = reportKind === 'energy' && reportGroup.periods?.includes('month') ? 'month' : 'day';
      }
      catalogue = data;
      automaticStopped = false;
      const days = Number.isInteger(data.max_days) && data.max_days > 0 ? Math.min(31, data.max_days) : 31;
      dayInput.max = data.today; dayInput.min = shiftDay(data.today, -(days - 1));
      if (operationDay) {
        const operation = data.groups.find(group => group.kind === 'operation');
        if (!operation || !validDay(operationDay) || operationDay < dayInput.min || operationDay > dayInput.max) {
          finish();
          loadButton.hidden = true;
          status.textContent = operation
            ? l('Ngày báo động nằm ngoài lịch sử có thể đọc.', 'The alarm day is outside the readable history window.')
            : l('Thiết bị này chưa có đồ thị vận hành từ hãng.', 'Vendor operation charts are unavailable for this device.');
          return;
        }
        selectedGroup = operation.id;
        selectedDay = operationDay;
        loadButton.hidden = true;
        await loadChart();
        return;
      }
      const outsideAlarmWindow = alarmDay && (alarmDay < dayInput.min || alarmDay > dayInput.max);
      selectedDay = selectedDay && (selectedPeriod === 'year' || selectedDay >= dayInput.min) &&
        selectedDay <= dayInput.max ? selectedDay : data.today;
      if (!data.groups.some(group => group.id === selectedGroup)) selectedGroup = data.groups[0].id;
      const groupLabel = group => Object.hasOwn(groupLabels,group.label) ? groupLabels[group.label]() : group.kind === 'operation' ? l('Vận hành', 'Operation') :
          group.kind === 'mppt' ? l('Đường cong MPPT', 'MPPT') :
          group.kind === 'energy' ? l('Giám sát năng lượng', 'Energy monitoring') :
          group.kind === 'status' ? l('Trạng thái hoạt động', 'Operating status') : group.label || group.id;
      groups.replaceChildren(...scopedGroups.map(group => {
        const label = groupLabel(group);
        const node = button(label, () => selectGroup(group.id));
        node.dataset.group = group.id; node.title = label;
        return node;
      }));
      channel.replaceChildren(...(selection && scopedGroups.length > 1 ? scopedGroups.map(group => {
        const option = e('option', groupLabel(group)); option.value = group.id; return option;
      }) : []));
      channelField.hidden = !channel.options.length;
      groups.hidden = !!requestedKind;
      controls.hidden = false; loadButton.hidden = true; syncControls();
      if (outsideAlarmWindow) {
        finish();
        status.textContent = l('Ngày báo động nằm ngoài lịch sử hãng cho phép đọc. Chọn ngày khác để tiếp tục.',
          'The alarm day is outside the vendor history window. Choose another day to continue.');
        failedStep = 'series';
        retry.textContent = l('Tải ngày đang chọn', 'Load the shown day');
        retry.hidden = false;
        return;
      }
      await loadChart();
    } catch (error) {
      if (!current(request)) return;
      fail(error, 'catalogue');
      deferRead(error, 'catalogue');
    }
  }
  function changeDay(day) {
    const yearly = selectedPeriod === 'year';
    if (!catalogue || !validDay(day) || (!yearly && day < dayInput.min) || day > dayInput.max || day.startsWith('0000')) {
      deferredRead = null;
      ++revision; fail(new Error(yearly ? l('Chọn một năm hợp lệ.', 'Choose a valid year.') :
        l('Chọn ngày trong khoảng cho phép.', 'Choose a day within the allowed range.')));
      syncControls(); return;
    }
    if (day === selectedDay) return;
    if (selection) selection.day = day === catalogue.today ? null : day;
    selectedDay = day; syncControls(); loadChart();
  }
  dayInput.onchange = () => changeDay(dayInput.value);
  yearInput.onchange = () => changeDay(/^\d{1,4}$/.test(yearInput.value)
    ? yearInput.value.padStart(4, '0') + '-01-01' : '');
  periodInput.onchange = () => { selectedPeriod = periodInput.value; syncControls(); loadChart(); };
  async function loadChart(automatic = false, retrying = false) {
    if (!current(revision) || !catalogue) return;
    if (alarmDay && selectedDay !== alarmDay) {
      alarmDay = '';
      delete selection.alarmDay;
      selection.day = selectedDay;
    }
    const group = selectedGroup, day = selectedDay, period = selectedPeriod, request = begin(automatic, retrying);
    try {
      const data = await api(endpoint, period === 'day' ? {group, day} : {group, day, period});
      if (!current(request)) return;
      if (!validDeviceChart(data, id, group, day, period, catalogue.timezone)) throw invalid();
      if (!automatic || report?.day !== data.day) matrixWindow = 0;
      report = data; automaticStopped = false; finish();
      status.textContent = (validDay(data.start_day) && validDay(data.end_day) && data.start_day !== data.end_day ?
        calendarLabel(data.start_day) + ' – ' + calendarLabel(data.end_day) :
        calendarLabel(day)) + ' · ' + data.timezone +
        (!operationDay && !alarmDay && catalogue.refresh_interval_seconds && periodKey(day) === periodKey(catalogue.today)
          ? ' · ' + l('Tự cập nhật', 'Auto updating') : '');
      // Keep an active inspector/legend node under the user's pointer/focus.
      // Date and period controls live outside content and update immediately.
      if (automatic && content.contains(document.activeElement)) paintPending = true;
      else render(automatic);
    } catch (error) {
      if (!current(request)) return;
      if (!automatic || readingAccessRevoked(error)) {
        automaticStopped = readingAccessRevoked(error); fail(error);
        deferRead(error, 'series');
      } else {
        finish(); updateUnavailable();
      }
    }
  }
  const periodKey = day => selectedPeriod === 'year' ? day.slice(0, 4) : selectedPeriod === 'month' ? day.slice(0, 7) : selectedPeriod === 'week'
    ? shiftDay(day, -((new Date(day + 'T00:00:00Z').getUTCDay() + 6) % 7)) : day;
  const available = () => root.isConnected && !document.hidden && !root.closest('[inert]') &&
    (!expandedPanel() || expandedPanel().contains(root)) && root.getClientRects().length > 0;
  async function refreshCurrent() {
    const seconds = catalogue?.refresh_interval_seconds;
    if (!available() || busy || !report || alarmDay || automaticStopped ||
        !Number.isInteger(seconds) || seconds < 60 || Date.now() - lastReadAt < seconds * 1000 ||
        periodKey(selectedDay) !== periodKey(catalogue.today)) return;
    // A cadence/policy or station-day change is read through the same catalogue
    // contract. Do not replace the toolbar or reset any user-selected series.
    busy = true; lastReadAt = Date.now();
    const request = revision;
    try {
      const data = await api(endpoint);
      if (!current(request)) return;
      if (data?.device_id !== id || data.available !== true || !validDay(data.today) ||
          data.timezone !== catalogue.timezone || !Array.isArray(data.groups) ||
          !data.groups.some(group => group?.id === selectedGroup && groupPeriods(group).includes(selectedPeriod))) throw invalid();
      const interval = data.refresh_interval_seconds;
      if (!Number.isInteger(interval) || interval < 60) { automaticStopped = true; return; }
      // If the administrator slowed collection, honor that before another read.
      if (interval > seconds) { catalogue = {...catalogue, refresh_interval_seconds: interval}; return; }
      if (data.today !== catalogue.today) {
        if (controls.contains(document.activeElement)) return;
        if (selectedDay === catalogue.today) selectedDay = data.today;
        catalogue = data;
        dayInput.max = data.today; dayInput.min = shiftDay(data.today, -(data.max_days || 31) + 1);
        syncControls();
      } else catalogue = {...catalogue, refresh_interval_seconds: interval};
      await loadChart(true);
    } catch (error) {
      if (current(request)) {
        if (readingAccessRevoked(error)) { automaticStopped = true; fail(error); }
        else updateUnavailable();
      }
    } finally { if (current(request)) busy = false; }
  }
  const recover = () => {
    if (!available() || !current(revision) || busy) return;
    if (initialRead) {
      initialRead = false;
      loadCatalogue();
    } else if (deferredRead) {
      if (Date.now() < deferredRead.at) return;
      retryCount++;
      if (deferredRead.step === 'series') loadChart(false, true);
      else loadCatalogue(true);
    } else refreshCurrent();
  };
  const onDetailsToggle = event => { if (event.target.contains(root)) recover(); };
  const onReadings = event => {
    if (!readingEventApplies(event, siteId)) return;
    if (deferredRead?.waitingForInventory) deferredRead.at = 0;
    recover();
  };
  const paint = () => queueMicrotask(() => {
    if (paintPending && root.isConnected && !content.contains(document.activeElement)) {
      paintPending = false; render(true);
    }
  });
  root.startRefresh = () => {
    if (operationDay) return;
    clearInterval(timer);
    timer = setInterval(recover, 5000);
    document.addEventListener('solar-readings-ready', onReadings);
    document.addEventListener('visibilitychange', recover);
    document.addEventListener('panel-expansion-change', recover);
    content.addEventListener('focusout', paint);
    document.addEventListener('toggle', onDetailsToggle, true);
    queueMicrotask(recover);
  };
  root.retireChart = () => {
    clearInterval(timer);
    document.removeEventListener('solar-readings-ready', onReadings);
    document.removeEventListener('visibilitychange', recover);
    document.removeEventListener('panel-expansion-change', recover);
    content.removeEventListener('focusout', paint);
    document.removeEventListener('toggle', onDetailsToggle, true);
    initialRead = autoLoad;
    ++revision; report = null; deferredRead = null; content.replaceChildren(); finish();
    if (catalogue) {
      failedStep = 'series';
      retry.hidden = false;
      status.textContent = l('Tải lại biểu đồ để tiếp tục.', 'Reload the chart to continue.');
    }
  };
  function render(keepPosition = false) {
    paintPending = false;
    const previous = keepPosition && content.querySelector('.wide-table');
    const left = previous?.scrollLeft ?? 0, top = previous?.scrollTop ?? 0;
    const openUnits = new Set([...content.querySelectorAll('.device-chart-series-picker[open]')].map(node => node.dataset.unit));
    const observationsOpen = !!content.querySelector('.device-chart-observations[open]');
    content.replaceChildren();
    if (!report) return;
    const data = report, selected = data.series.filter(series => !hidden().has(series.id));
    const yearly = data.period === 'year';
    const calendarStamp = stamp => chartSourceDay(stamp, data.timezone);
    const energyStampLabel = stamp => yearly ? monthLabel(calendarStamp(stamp)) : calendarLabel(calendarStamp(stamp));
    const mode = button(tableShown ? l('Biểu đồ', 'Chart') : l('Bảng số liệu', 'Data table'), () => {
      tableShown = !tableShown; render();
      content.querySelector('[data-chart-mode]')?.focus();
    });
    mode.dataset.chartMode = ''; mode.setAttribute('aria-pressed', String(tableShown));
    const group = catalogue.groups.find(group => group.id === selectedGroup);
    const title = group.kind === 'mppt' ? l('Đường cong MPPT', 'MPPT curves') :
      group.kind === 'energy' ? (yearly ? l('Điện năng theo tháng', 'Energy by month') : l('Giám sát năng lượng', 'Energy monitoring')) :
      group.kind === 'status' ? l('Trạng thái hoạt động', 'Operating status') : l('Giám sát hoạt động', 'Operation monitoring');
    const orientation = tableShown && group.kind !== 'status' ? button(
      matrixShown ? l('Theo mốc giờ','Time rows') : l('Theo chỉ số','Metric rows'), () => {
        matrixShown = !matrixShown; render();
        content.querySelector('[data-chart-orientation]')?.focus();
      }) : null;
    if (orientation) {
      orientation.dataset.chartOrientation = '';
      orientation.setAttribute('aria-pressed', String(matrixShown));
    }
    const exportCsv = group.kind === 'status' ? null : button(l('Tải CSV','Download CSV'), () => {
      if (!root.isConnected || (report !== data && !paintPending)) return;
      downloadVendorSeries('device-readings-' + data.day + '.csv',
        [yearly ? l('Tháng (YYYY-MM)','Month (YYYY-MM)') : l('Thời điểm đo (ISO 8601)','Measurement time (ISO 8601)'),
          l('Múi giờ nhà máy','Station timezone'),
          ...data.series.map(series => seriesLabel(series) + (series.unit ? ' (' + series.unit + ')' : ''))],
        data.timestamps.map((stamp,index) => [yearly ? calendarStamp(stamp)?.slice(0,7) : stamp,
          data.timezone,...data.series.map(series => series.values[index])]));
    });
    if (exportCsv) exportCsv.disabled = !data.timestamps.length || !data.series.length;
    const exportExcel = reportSubject && group.kind !== 'status' ? button(l('Tải Excel SolarOne','Download SolarOne Excel'), () => {
      if (!current(revision) || (report !== data && !paintPending)) return;
      const start = data.start_day || data.day, end = data.end_day || data.day;
      const dates = data.timestamps.map(stamp => group.kind === 'energy'
        ? (yearly ? calendarStamp(stamp)?.slice(0, 7) : calendarStamp(stamp)) : stamp);
      const sheet = inverterSheet(reportSubject, 0, [l('Từ ngày','Start date'), l('Đến ngày','End date'),
        l('Múi giờ nhà máy','Station timezone'), l('Chỉ số','Metric'), l('Đơn vị','Unit'), ...dates],
      data.series.map(series => [start, end, data.timezone, seriesLabel(series), series.unit, ...series.values]));
      downloadBlob('solarone-inverter-' + start + (end === start ? '' : '_' + end) + '.xlsx', reportWorkbook([sheet]));
    }) : null;
    if (exportExcel) exportExcel.disabled = !data.timestamps.length || !data.series.length;
    content.append(div('power-chart-toolbar vendor-series-toolbar',
      div('vendor-series-heading',e('strong',title),group.kind !== 'status' ?
        e('small',[number(data.timestamps.length,0) + ' ' + (yearly ? l('tháng trong kỳ','months in range') : l('mốc hãng trả về','vendor timestamps')),
          group.kind === 'energy' ? '' : seriesSpacing(data.timestamps)].filter(Boolean).join(' · '), 'muted') : null),
      div('power-chart-actions', mode, orientation, exportExcel, exportCsv)));
    if (group.kind === 'status') {
      content.append(deviceStatusPlot(ui, data, tableShown));
      return;
    }
    const observations = group.kind === 'operation' || group.kind === 'mppt'
      ? observedHighlights(ui, data, selected, observationsOpen) : {};
    if (!tableShown && observations.cards) content.append(observations.cards);
    const groupedLegend = data.series.length >= 7;
    const legend = div(groupedLegend ? 'device-chart-series-groups' : 'power-chart-legend');
    const unitLegends = new Map();
    if (groupedLegend) {
      for (const unit of new Set(data.series.map(series => series.unit))) {
        const entries = data.series.filter(series => series.unit === unit);
        const picker = e('details', '', 'device-chart-series-picker');
        picker.dataset.unit = unit;
        picker.open = openUnits.has(unit);
        const list = div('power-chart-legend');
        const legendName = {
          W: l('Công suất', 'Power'), kW: l('Công suất', 'Power'),
          V: l('Điện áp', 'Voltage'), A: l('Dòng điện', 'Current'), '%': l('Mức pin', 'Battery level'),
        }[unit];
        picker.append(e('summary', (legendName ? legendName + ' (' + unit + ')' : unit) +
          ' · ' + entries.filter(series => !hidden().has(series.id)).length + '/' + entries.length), list);
        legend.append(picker); unitLegends.set(unit, list);
      }
    }
    for (const [index, series] of data.series.entries()) {
      const toggle = button(seriesLabel(series) + (series.unit ? ' (' + series.unit + ')' : ''), () => {
        hidden().has(series.id) ? hidden().delete(series.id) : hidden().add(series.id);
        render();
        const replacement = content.querySelector('[data-series-index="' + index + '"]');
        const picker = replacement?.closest('details'); if (picker) picker.open = true;
        replacement?.focus();
      }, 'power-chart-key ' + tones[index % tones.length]);
      toggle.dataset.seriesIndex = String(index);
      toggle.setAttribute('aria-pressed', String(!hidden().has(series.id))); (unitLegends.get(series.unit) || legend).append(toggle);
    }
    content.append(legend);
    if (group.kind === 'energy') {
      const totals = div('device-energy-totals');
      const grid = deviceEnergyGrid(data);
      for (const channel of selected) {
        const total = grid ? deviceEnergyTotals(channel, grid).total : null;
        totals.append(div('device-energy-total', e('strong', valueLabel(total, channel.unit)), e('span', seriesLabel(channel), 'muted')));
      }
      content.append(totals);
    }
    if (!data.timestamps.length || !data.series.some(series => series.values.some(numeric))) {
      content.append(e('p', data.period && data.period !== 'day'
        ? l('Chưa có số đo trong kỳ này.', 'No readings for this period.')
        : l('Chưa có số đo trong ngày này.', 'No readings for this day.'), 'muted'));
    } else if (!selected.length) content.append(e('p', l('Chọn một chuỗi để xem.', 'Select a series to view.'), 'muted'));
    if (tableShown && matrixShown && data.timestamps.length && selected.length) {
      const times = data.timestamps.map(stamp => {
        const text = clockLabel(stamp, data.timezone);
        if (group.kind === 'energy') return energyStampLabel(stamp);
        const clock = /\d{2}:\d{2}:\d{2}/.exec(text)?.[0];
        return clock?.endsWith(':00') ? clock.slice(0,5) : clock || text;
      });
      const matrix = timeMatrix(ui, {table:title, metric:l('Chỉ số','Metric'),
        ...(reportKind === 'operation' ? {jump:l('Chuyển đến khoảng giờ','Jump to time range')} : {}),
        previous:l('Mốc trước','Earlier readings'), next:l('Mốc sau','Later readings'),
        range:(first,last,total) => l('Mốc ','Timestamps ') + number(first,0) + '–' + number(last,0) + ' / ' + number(total,0)},
      times, selected.map(series => [seriesLabel(series) + ' (' + series.unit + ')',
        index => valueLabel(series.values[index], series.unit)]), index => { matrixWindow = index; }, matrixWindow);
      content.append(div('power-chart-table', matrix));
      const viewport = matrix.querySelector('.wide-table');
      viewport.scrollLeft = left; viewport.scrollTop = top;
    } else if (tableShown) {
      const table = e('table'), head = e('thead'), row = e('tr'), body = e('tbody');
      table.append(e('caption', data.day + ' · ' + data.timezone));
      const timestampHeading = yearly ? l('Tháng','Month') : group.kind === 'energy' ? l('Ngày', 'Date') : l('Thời gian', 'Time');
      for (const label of [timestampHeading, ...selected.map(series => seriesLabel(series) + ' (' + series.unit + ')')]) {
        const cell = e('th', label); cell.scope = 'col'; row.append(cell);
      }
      head.append(row);
      data.timestamps.forEach((timestamp, index) => {
        const row = e('tr');
        const label = group.kind === 'energy' ? energyStampLabel(timestamp) : clockLabel(timestamp, data.timezone);
        row.append(e('td', label), ...selected.map(series => e('td', valueLabel(series.values[index], series.unit))));
        body.append(row);
      });
      table.append(head, body);
      const viewport = wideTable(div('table-scroll', table), title);
      content.append(div('power-chart-table', viewport));
      viewport.scrollLeft = left; viewport.scrollTop = top;
    } else {
      for (const unit of new Set(selected.map(series => series.unit))) {
        content.append(deviceHistoryPlot(data, selected.filter(series => series.unit === unit), unit, ui, {bars:group.kind === 'energy'}));
      }
    }
    if (observations.details) content.append(observations.details);
    const provenance = e('details', '', 'device-chart-provenance small muted');
    provenance.append(e('summary', l('Nguồn & thời điểm đo', 'Source & measurement details')),
      e('p', 'VENDOR_REPORTED · ' + group.id + ' · ' + l('Chỉ giám sát, không dùng cho điều khiển.', 'Monitoring only; not used for control.')),
      e('p', l('Khoảng trống là số đo bị thiếu; không nội suy.', 'Gaps indicate missing readings; no interpolation.') +
        (data.received_at ? ' · ' + l('Nhận lúc ', 'Received ') + clockLabel(data.received_at, data.timezone) + ' · ' + data.timezone : '')));
    content.append(provenance);
  }
  if (operationDay) return root;
  const panel = card(l('Lịch sử biểu đồ thiết bị', 'Device vendor history'), root);
  panel.classList.add('device-vendor-chart-panel');
  const note = panel.querySelector('.panel-snapshot-note');
  if (note) note.hidden = true;
  syncControls();
  return panel;
}

if (!customElements.get('solar-device-history-plot')) {
  customElements.define('solar-device-history-plot', class extends HTMLElement {
    connectedCallback() {
      this.observer = new ResizeObserver(([entry]) => this.fit?.(entry.contentRect.width));
      this.observer.observe(this);
    }
    disconnectedCallback() { this.observer?.disconnect(); }
  });
}

export function deviceHistoryPlot(data, series, unit, ui, options = {}) {
  const host = ui.e('solar-device-history-plot');
  let previousWidth, deferredWidth;
  host.fit = available => {
    if (!available) return;
    const width = Math.max(180, Math.floor(available));
    if (width === previousWidth) { deferredWidth = undefined; return; }
    // A resize can race tooltips and automatic reads. Keep the actual focused
    // slider in the DOM until focus leaves this chart.
    if (host.contains(document.activeElement)) {
      deferredWidth = available;
      return;
    }
    previousWidth = width;
    deferredWidth = undefined;
    host.replaceChildren(historyPlot(data, series, unit, ui, options, width));
  };
  host.addEventListener('focusout', () => queueMicrotask(() => {
    if (deferredWidth && host.isConnected && !host.contains(document.activeElement)) host.fit(deferredWidth);
  }));
  host.fit(620);
  return host;
}

function historyPlot(data, series, unit, ui, {bars = false, calendarEvent}, width) {
  const {e, div} = ui;
  // Use a neutral numeric axis for wall-clock values. Keep vendor labels as supplied.
  const calendarPosition = value => Date.parse(value.replace(' ', 'T') + 'Z');
  const event = calendarEvent ? calendarPosition(calendarEvent) : null;
  const position = calendarEvent ? calendarPosition : instant;
  const times = data.timestamps.map(position);
  const validTimes = times.filter(time => time !== null);
  if (event !== null) validTimes.push(event);
  const height = Math.round(Math.max(218, Math.min(calendarEvent ? 258 : 320, width * .44)));
  const top = 24, bottom = height - 34;
  const gap = calendarEvent ? 60_000 : 300_000;
  const start = validTimes.length ? Math.min(...validTimes) : 0;
  const end = validTimes.length ? Math.max(...validTimes) : start;
  let low = 0, high = 0;
  for (const channel of series) for (const value of channel.values) {
    if (numeric(value)) { low = Math.min(low, value); high = Math.max(high, value); }
  }
  if (low === high) high = low + 1;
  const roughStep = (high - low) / 4, base = 10 ** Math.floor(Math.log10(roughStep));
  const step = [1, 2, 2.5, 5, 10].find(value => value * base >= roughStep) * base;
  low = Math.floor(low / step) * step; high = Math.ceil(high / step) * step;
  const axisDigits = Math.max(number(low, 4).length, number(high, 4).length);
  const left = Math.min(width * .28, Math.max(42, axisDigits * 7 + 12));
  const right = width - 22, span = right - left;
  const x = time => bars ? left + (times.indexOf(time) + .5) * span / times.length : left + (time - start) / Math.max(60000, end - start) * span;
  const y = value => bottom - (value - low) / (high - low) * (bottom - top);
  const svg = svgNode('svg', {viewBox: `0 0 ${width} ${height}`, class: 'station-power-svg', role: 'group',
    'aria-label': l('Biểu đồ theo thời gian', 'History chart') + ' · ' + unit});
  const plot = div('power-chart-plot device-vendor-unit', svg); plot.dataset.unit = unit;
  svg.append(svgNode('text', {x: left, y: top - 10}, unit || l('Không có đơn vị', 'No unit')));
  for (let tick = 0; tick <= Math.round((high - low) / step); tick++) {
    const value = low + step * tick;
    svg.append(svgNode('line', {x1: left, x2: right, y1: y(value), y2: y(value), class: 'chart-grid' + (calendarEvent && value === 0 ? ' alarm-chart-zero' : '')}),
      svgNode('text', {x: left - 10, y: y(value) + 4, 'text-anchor': 'end'}, number(value, 4)));
  }
  if (!validTimes.length) return plot;
  const timeStep = [300000, 900000, 3600000, 7200000, 10800000, 21600000, 43200000]
    .find(step => step >= (end - start) / Math.max(2, Math.floor(span / 76))) || 86400000;
  for (let time = start; !bars && time <= end; time += timeStep) {
    const stamp = new Date(time).toISOString();
    const label = calendarEvent ? stamp.slice(11, 16) : clockLabel(stamp, data.timezone).split(' ').at(-1).slice(0, 5);
    const tickX = x(time);
    svg.append(svgNode('text', {x: tickX, y: bottom + 21,
      'text-anchor': time === start ? 'start' : tickX > width - 38 ? 'end' : 'middle'}, label));
  }
  if (bars) times.forEach((time, index) => {
    if (index % Math.max(1, Math.ceil(times.length / Math.max(2, Math.floor(span / 56)))) === 0) {
      const date = clockLabel(data.timestamps[index], data.timezone).split(' ')[0];
      const label = data.period === 'year' ? monthLabel(chartSourceDay(data.timestamps[index], data.timezone), true) :
        /^\d{4}-/.test(date) ? date.slice(8, 10) + '/' + date.slice(5, 7) : date.slice(0, 5);
      svg.append(svgNode('text', {x: x(time), y: bottom + 21, 'text-anchor': 'middle'}, label));
    }
  });
  if (event !== null) {
    const mark = svgNode('line', {x1:x(event), x2:x(event), y1:top, y2:bottom, class:'alarm-event-marker'});
    mark.append(svgNode('title', {}, calendarEvent));
    svg.append(mark);
  }
  for (const channel of series) {
    const tone = tones[data.series.indexOf(channel) % tones.length];
    const trace = svgNode('g', {class: 'power-chart-trace ' + tone, 'data-series': channel.id});
    let previous = null, path = '';
    channel.values.forEach((value, index) => {
      const time = times[index];
      if (!numeric(value) || time === null) { previous = null; return; }
      if (bars) {
        const slot = span / times.length, width = Math.min(32, slot * .78 / series.length);
        trace.append(svgNode('rect', {x: x(time) + (series.indexOf(channel) - series.length / 2) * width,
          y: y(value), width: Math.max(1, width - 1), height: Math.max(0, y(0) - y(value)), rx: 3, class: 'device-energy-bar'}));
        return;
      }
      path += (previous !== null && time > previous && time - previous <= gap ? ' L' : ' M') + x(time) + ' ' + y(value);
      const joinedBefore = previous !== null && time - previous <= gap;
      const joinedAfter = numeric(channel.values[index + 1]) && times[index + 1] - time <= gap;
      if (!joinedBefore && !joinedAfter) trace.append(svgNode('circle', {cx: x(time), cy: y(value), r: 2, class: 'power-isolated-point'}));
      previous = time;
    });
    if (!bars) trace.append(svgNode('path', {d: path})); svg.append(trace);
  }
  // Daily inspector assumes nonnegative, equally spaced values. This inspector
  // uses actual timestamps, native units and signed values for device history.
  const tooltip = div('chart-inspector'); tooltip.hidden = true; tooltip.setAttribute('role', 'tooltip');
  const cross = svgNode('line', {y1: top, y2: bottom, class: 'chart-crosshair'});
  const hit = svgNode('rect', {x: left, y: top, width: span, height: bottom - top, class: 'chart-hit-target',
    tabindex: 0, role: 'slider', 'aria-label': l('Xem số đo', 'Inspect readings') + ' · ' + unit,
    'aria-valuemin': 0, 'aria-valuemax': times.length - 1, 'aria-valuenow': 0});
  const sourceLabel = timestamp => calendarEvent ? timestamp : data.period === 'year'
    ? monthLabel(chartSourceDay(timestamp, data.timezone)) : clockLabel(timestamp, data.timezone) + ' · ' + data.timezone;
  let index = 0, pinned = false;
  const hide = () => { tooltip.hidden = true; cross.classList.remove('is-visible'); };
  const show = selected => {
    index = Math.max(0, Math.min(times.length - 1, selected));
    const label = sourceLabel(data.timestamps[index]), list = e('dl');
    for (const channel of series) list.append(e('dt', seriesLabel(channel)), e('dd', valueLabel(channel.values[index], unit)));
    tooltip.replaceChildren(e('strong', label), list); tooltip.hidden = false;
    hit.setAttribute('aria-valuenow', index);
    hit.setAttribute('aria-valuetext', label + ' · ' + series.map(channel => seriesLabel(channel) + ': ' + valueLabel(channel.values[index], unit)).join('; '));
    cross.classList.toggle('is-visible', times[index] !== null);
    if (times[index] !== null) { cross.setAttribute('x1', x(times[index])); cross.setAttribute('x2', x(times[index])); }
  };
  const pointer = event => {
    const matrix = svg.getScreenCTM(); if (!matrix) return;
    const point = svg.createSVGPoint(); point.x = event.clientX; point.y = event.clientY;
    const local = point.matrixTransform(matrix.inverse());
    if (bars) { show(Math.floor((local.x - left) / span * times.length)); return; }
    const target = start + Math.max(0, Math.min(1, (local.x - left) / span)) * Math.max(60000, end - start);
    let closest = 0, distance = Infinity;
    times.forEach((time, candidate) => {
      if (time !== null && Math.abs(time - target) < distance) { closest = candidate; distance = Math.abs(time - target); }
    });
    show(closest);
    if (distance > gap / 2) {
      const stamp = new Date(target).toISOString();
      const label = sourceLabel(calendarEvent ? stamp.slice(0, 19).replace('T', ' ') : stamp);
      const missing = l('Chưa có số đo tại thời điểm này.', 'No reading at this time.');
      tooltip.replaceChildren(e('strong', label), e('p', missing));
      hit.setAttribute('aria-valuetext', label + ' · ' + missing);
      cross.setAttribute('x1', x(target)); cross.setAttribute('x2', x(target));
    }
  };
  hit.onfocus = () => show(index);
  hit.onpointermove = event => { if (!pinned) pointer(event); };
  hit.onclick = event => { event.detail ? pointer(event) : show(index); pinned = !pinned; };
  hit.onkeydown = event => {
    const target = {ArrowLeft: index - 1, ArrowRight: index + 1, Home: 0, End: times.length - 1}[event.key];
    if (target !== undefined) { event.preventDefault(); show(target); }
    else if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); pinned = !pinned; show(index); }
    else if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); pinned = false; hide(); }
  };
  hit.onblur = () => { pinned = false; hide(); };
  svg.onpointerleave = () => { if (!pinned && document.activeElement !== hit) hide(); };
  svg.append(cross, hit); plot.append(tooltip); return plot;
}
