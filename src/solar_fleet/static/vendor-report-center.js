import { l, number } from './i18n.js';
import { icon } from './icons.js';
import { completeDailyTotalLabel, energyMetrics, energyTiles, reportCalendarDay } from './energy-summary.js';
import { calendarModel, energyCoverage, historyPeriods } from './energy-calendar.js';
import { equipmentCatalog } from './equipment-labels.js';
import { equipmentScopeGroups, setEquipmentOptions } from './equipment-scope-select.js';
import { attachVendorRefresh, stationOverviewReader } from './vendor-live-panel.js';
import { vendorPowerHistory } from './vendor-power-chart.js';
import { plantInverterHistory, useStationPower } from './plant-inverter-history.js';
import { deviceVendorChart } from './device-vendor-chart.js';
import { multiInverterReport } from './multi-inverter-report.js';
import { multiStationReport } from './multi-station-report.js';
import { timeMatrix } from './wide-table.js';
import { downloadVendorSeries } from './vendor-series-csv.js';
import { savedVendorReports } from './vendor-saved-reports.js';
import { isScheduledPeriod, reportPlantLabels, reportScheduleForPeriod } from './report-schedules.js';
import { inverterEnergyPanel } from './inverter-energy.js';

const numeric = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const dayFormat = (key, month = false) => new Intl.DateTimeFormat(undefined, {
  timeZone:'UTC', ...(month ? {year:'numeric', month:'long'} : {dateStyle:'short'}),
}).format(new Date(key + 'T00:00:00Z'));
const reportNames = {
  station: () => l('Báo cáo trạm', 'Station report'),
  inverter: () => l('Báo cáo biến tần', 'Inverter report'),
};

function reportShell(ui, kind, entries, selected) {
  const {div, e, field, select} = ui;
  const station = kind === 'station';
  const subjectLabel = station ? l('Chọn nhà máy','Choose plant') : l('Chọn biến tần','Choose inverter');
  const subject = station ? select([['',subjectLabel], ...entries])
    : setEquipmentOptions(select([]), entries, {placeholder:subjectLabel});
  const ids = entries.map(entry => station ? entry[0] : entry.device.id);
  subject.value = ids.includes(selected) ? selected : (ids[0] ?? '');
  const title = reportNames[kind]();
  const scope = div('vendor-report-scope', field(subjectLabel, subject));
  const heading = e('h2', title);
  const panel = div('vendor-report-sheet', div('vendor-report-heading', heading,
    ui.badge(l('Dữ liệu hãng','Vendor data'))));
  if (!entries.length) panel.append(e('p',
    l('Không có đối tượng trong phạm vi này.', 'No matching equipment in this scope.'), 'small muted vendor-report-status'));
  const root = div('vendor-report-center', panel);
  return {root, panel, subject, scope};
}

function reportModes(ui, change) {
  const {div, e} = ui;
  const mode = div('segmented-controls report-view-switch');
  mode.setAttribute('role', 'group');
  mode.setAttribute('aria-label', l('Loại báo cáo','Report type'));
  const labels = [['energy', l('Báo cáo thống kê','Statistical report')],
    ['operation', l('Báo cáo hoạt động','Operation report')]];
  let active;
  for (const [value, label] of labels) {
    const control = e('button', label, 'secondary'); control.type = 'button';
    control.dataset.mode = value;
    control.onclick = () => { if (active !== value) change(value); };
    mode.append(control);
  }
  return [mode, value => {
    active = value;
    for (const control of mode.children) control.setAttribute('aria-pressed', String(control.dataset.mode === value));
  }];
}

async function scheduledStationReport(ui) {
  const link = /^review-([a-f0-9]{32})-(\d{4}-\d{2}-\d{2})$/.exec(ui.state.tab);
  const back = ui.btn(l('Quay lại lịch báo cáo','Back to report schedules'), () => ui.go('reports','','report-schedules'));
  const unavailable = (message, retry = null) => ui.card(l('Kỳ báo cáo đã chọn','Selected report period'),
    ui.p(message), ui.div('row', retry, back));
  if (!link || !numericDate(link[2])) return unavailable(l('Đường dẫn kỳ báo cáo không hợp lệ.', 'Invalid report period link.'));
  try {
    const schedule = await reportScheduleForPeriod(ui, link[1], link[2]);
    if (!schedule) return unavailable(l('Kỳ đã chọn không còn trong phạm vi hiện tại. Mở lại từ Lịch báo cáo.',
      'The selected period is no longer in the current scope. Open it again from Report schedules.'));
    const selected = ui.state.fleet.sites.filter(site => schedule.site_ids.includes(site.id));
    return ui.card(l('Báo cáo trạm','Station report'),
      multiStationReport(ui,selected,schedule.site_ids[0],reportPlantLabels(ui.state.fleet.sites),schedule));
  } catch (error) {
    const retry = [401,403,404].includes(error.status) ? null : ui.btn(l('Thử lại','Retry'),
      () => ui.go('reports',ui.state.tab,'station-report'),'primary');
    return unavailable(error.message,retry);
  }
}

export function stationReportView(ui) {
  const {state, div, e, select, field} = ui;
  if (isScheduledPeriod(state)) return scheduledStationReport(ui);
  const sites = ui.sites();
  const account = state.me?.user?.id;
  if (state.stationReportCenter?.account && state.stationReportCenter.account !== account) delete state.stationReportCenter;
  const prefs = state.stationReportCenter ||= {mode:'energy'};
  prefs.account = account;
  const filtersBySite = prefs.filters ||= new Map();
  const contextBySite = reportPlantLabels(sites);
  const entries = sites.map(site => [site.id, contextBySite.get(site.id).label]);
  const {root, panel, subject, scope} = reportShell(ui, 'station', entries, prefs.subject);
  if (!sites.length) return root;
  const content = div('stack gap-sm vendor-report-results');
  const savedArea = div('vendor-saved-report-area');
  const choosePlant = e('p', l('Chọn nhà máy để xem báo cáo.', 'Choose a plant to view its report.'), 'small muted vendor-report-status');
  choosePlant.setAttribute('role', 'status');
  const [modes, highlight] = reportModes(ui, value => {
    prefs.mode = value; prefs.compare = false; showMode();
  });
  const compare = ui.btn('', () => {
    prefs.compare = !prefs.compare;
    showMode();
    compare.focus({preventScroll:true});
  }, 'secondary');
  compare.append(icon('chart'), e('span'));
  const commandBar = div('vendor-report-command-bar', scope, div('inverter-report-mode-row', modes, compare));
  const reportArea = div('stack gap-sm vendor-report-body', commandBar, content);
  const [interval, period] = [select([['day',l('Ngày','Day')],['week',l('Tuần','Week')],['month',l('Tháng','Month')]], 'month'), select([])];
  const totals = e('input'); totals.type = 'checkbox'; totals.checked = true;
  const totalLabel = e('label', '', 'vendor-report-total-toggle');
  totalLabel.append(totals, e('span', l('Tổng hợp dữ liệu','Show totals')));
  const save = e('button', '', 'primary vendor-report-download'); save.type = 'button';
  save.disabled = true;
  save.append(icon('download'), e('span', l('Tải CSV','Download CSV')));
  const nav = direction => {
    const button = e('button', direction < 0 ? '‹' : '›', 'secondary vendor-report-step');
    button.type = 'button';
    button.setAttribute('aria-label', direction < 0 ? l('Kỳ trước','Previous period') : l('Kỳ sau','Next period'));
    button.onclick = () => { period.selectedIndex += direction; period.onchange(); };
    return button;
  };
  const earlier = nav(-1), later = nav(1);
  const plantName = e('h3', '', 'vendor-report-subject');
  const plantDetail = e('small', '', 'muted');
  const intervalField = div('stack gap-xs', field(l('Khoảng báo cáo','Report interval'), interval));
  const periodField = div('vendor-report-period', earlier, field(l('Kỳ có dữ liệu','Available period'), period), later);
  const statisticsControls = div('vendor-report-controls', intervalField, periodField, totalLabel, save);
  const coverageNotice = e('small', '', 'muted');
  const resultHeading = div('multi-report-result-heading',
    div('multi-report-result-scope', plantName, plantDetail), coverageNotice);
  const empty = e('p', l('Chưa có số liệu báo cáo cho kỳ này.', 'No report readings for this period.'),
    'small muted vendor-report-status');
  empty.setAttribute('role', 'status');
  const result = div('stack gap-sm station-report-matrix');
  const inverterEnergy = inverterEnergyPanel(ui);
  const statistics = div('stack gap-sm vendor-report-statistics', statisticsControls, resultHeading, empty, result, inverterEnergy);
  const operation = div('stack vendor-report-operation');
  let site, filters, report, renderedKey, latestSnapshot, operationSource, refresh;
  let matrixPeriod, matrixOffset = 0;
  function showOperation() {
    const useInverter = latestSnapshot && !useStationPower(latestSnapshot) && latestSnapshot.vendor_inverter_chart_ids?.length;
    const source = JSON.stringify([site.id, useInverter ? latestSnapshot.vendor_inverter_chart_revision : 'station']);
    if (source === operationSource) {
      operation.firstElementChild?.updateLatest?.(report);
      return;
    }
    operationSource = source;
    const chart = useInverter ? plantInverterHistory(ui,site.id,latestSnapshot) : null;
    operation.replaceChildren(chart || vendorPowerHistory(ui, report || {}, site.id, {scope:'station-report'}));
  }
  function showMode() {
    const comparing = sites.length > 1 && prefs.mode === 'energy' && prefs.compare;
    savedArea.hidden = !!comparing || !site;
    compare.hidden = sites.length < 2 || prefs.mode !== 'energy';
    scope.hidden = !!comparing;
    compare.setAttribute('aria-pressed',String(!!comparing));
    compare.lastChild.textContent = comparing ? l('Xem từng nhà máy','View one plant') : l('So sánh nhà máy','Compare plants');
    root.classList.toggle('inverter-report-multi',!!comparing);
    highlight(prefs.mode);
    if (comparing) {
      refresh?.remove(); refresh = null;
      content.replaceChildren(multiStationReport(ui,sites,site?.id,contextBySite));
      return;
    }
    if (!site) {
      content.replaceChildren(choosePlant);
      return;
    }
    if (statistics.parentNode !== content) content.replaceChildren(statistics, operation);
    if (!refresh) {
      const id = site.id;
      refresh = attachVendorRefresh(ui, reportArea, id, (next, snapshot) => {
        if (site?.id !== id) return;
        report = next; latestSnapshot = snapshot;
        inverterEnergy.showSnapshot(snapshot);
        if (prefs.mode === 'energy') drawStatistics();
        else showOperation();
      }, {refreshOnMount:true, readSnapshot:stationOverviewReader(ui.api, id)});
    }
    statistics.hidden = prefs.mode !== 'energy';
    operation.hidden = prefs.mode !== 'operation';
    if (prefs.mode === 'operation') showOperation();
    if (prefs.mode === 'energy') drawStatistics();
  }
  function setSite() {
    site = sites.find(item => item.id === subject.value);
    inverterEnergy.showSnapshot(null);
    prefs.subject = site?.id || '';
    if (site) {
      if (!filtersBySite.has(site.id)) filtersBySite.set(site.id, {interval:'month', totals:true});
      filters = filtersBySite.get(site.id);
      interval.value = filters.interval;
      totals.checked = filters.totals;
      const {name, detail} = contextBySite.get(site.id);
      plantName.textContent = name;
      plantDetail.textContent = detail;
    }
    const saved = site && savedVendorReports(ui,site);
    savedArea.replaceChildren(...(saved ? [saved] : []));
    report = site?.vendor_report || null; renderedKey = null; latestSnapshot = null; operationSource = null;
    period.replaceChildren(); result.replaceChildren(); operation.replaceChildren();
    refresh?.remove(); refresh = null;
    showMode();
  }
  function drawStatistics() {
    const daily = report?.daily_energy || [];
    const reference = reportCalendarDay(report);
    const choices = interval.value === 'day'
      ? [...new Set(daily.filter(row => numericDate(row?.start_date) && row.start_date === row.end_date &&
          energyMetrics(true).some(([metric]) => numeric(row[metric]))).map(row => row.start_date))]
          .map(day => ({key:day,start:day,end:day}))
      : historyPeriods(daily, interval.value);
    const periods = choices.filter(({start}) => !reference || start <= reference)
      .sort((a,b) => a.start.localeCompare(b.start));
    const official = report?.periods?.[interval.value === 'day' ? 'today' : interval.value];
    if (official && numericDate(official.start_date) && numericDate(official.end_date) &&
        official.start_date <= official.end_date && (!reference || official.end_date <= reference) &&
        (interval.value !== 'day' || official.start_date === official.end_date) &&
        energyMetrics(true).some(([key]) => numeric(official[key]))) {
      const key = interval.value === 'month' ? official.start_date.slice(0,7) : official.start_date;
      if (!periods.some(item => item.key === key)) periods.push({key,start:official.start_date,end:official.end_date});
      periods.sort((a,b) => a.start.localeCompare(b.start));
    }
    const previousSelection = period.value || filters.period;
    if ([...period.options].map(o => o.value).join() !== periods.map(item => item.key).join()) {
      period.replaceChildren(...periods.map(({key,start,end}) => {
        const option = e('option', interval.value === 'week' ? dayFormat(start) + ' – ' + dayFormat(end) :
          dayFormat(start, interval.value === 'month'));
        option.value = key; return option;
      }));
    }
    const selected = periods.find(item => item.key === previousSelection) || periods.at(-1);
    if (selected) period.value = selected.key;
    earlier.disabled = period.selectedIndex <= 0;
    later.disabled = period.selectedIndex < 0 || period.selectedIndex >= periods.length - 1;
    period.disabled = !selected;
    let days = [];
    if (selected) {
      const months = new Set([selected.start.slice(0,7), selected.end.slice(0,7)]);
      days = [...months].flatMap(month => calendarModel(daily, month, 'generation_kwh', reference)?.days || [])
        .filter(item => item.key >= selected.start && item.key <= selected.end && !item.afterReference);
    }
    const native = selected && official?.start_date === selected.start &&
      official.end_date === days.at(-1)?.key ? official : null;
    const metrics = energyMetrics(numeric(native?.self_use_kwh) || days.some(({row}) => numeric(row?.self_use_kwh)));
    const values = metrics.map(([key]) => days.map(({row}) => numeric(row?.[key]) ? row[key] : null));
    const sums = metrics.map(([key], index) => numeric(native?.[key]) ? native[key] :
      values[index].length && values[index].every(numeric) ? values[index].reduce((sum, value) => sum + value, 0) : null);
    save.disabled = !values.some(row => row.some(numeric)) && !(totals.checked && sums.some(numeric));
    totals.disabled = !selected;
    save.onclick = () => {
      if (!selected || save.disabled) return;
      const {name, vendor} = contextBySite.get(site.id);
      downloadVendorSeries('station-report-' + selected.start + '.csv',
        [l('Nhà máy','Plant'), l('Hãng','Vendor'), l('Mã nhà máy','Plant ID'), l('Chỉ số','Metric'),
          ...(totals.checked ? [l('Tổng giá trị (kWh)','Total (kWh)')] : []), ...days.map(item => item.key)],
        metrics.map(([,label], index) => [name, vendor, site.id, label + ' (kWh)',
          ...(totals.checked ? [sums[index]] : []), ...values[index]]));
    };
    const key = JSON.stringify([selected?.key, totals.checked, reference, days.map(item => item.key),
      values, sums, native?.aggregation, metrics.map(([metric]) => numeric(native?.[metric]))]);
    if (key === renderedKey) return;
    renderedKey = key;
    const previous = result.querySelector('.wide-table');
    const left = previous?.scrollLeft ?? 0, top = previous?.scrollTop ?? 0;
    const active = document.activeElement;
    const focused = previous === active;
    const metric = result.contains(active) ? active.dataset.metric : null;
    empty.hidden = !!selected;
    result.hidden = !selected;
    const showCoverage = reference && days.some(({key}) => key === reference);
    coverageNotice.hidden = !showCoverage;
    if (showCoverage) coverageNotice.textContent = l('Đến ', 'Through ') + dayFormat(reference) +
      l(' · Ngày cuối có thể chưa kết thúc.', ' · The last day may be in progress.');
    if (!selected) {
      result.replaceChildren();
      if (focused || metric) interval.focus({preventScroll:true});
      return;
    }
    const format = value => numeric(value) ? number(value, 2) : '—';
    const matrixKey = JSON.stringify([site.id, selected.key]);
    if (matrixKey !== matrixPeriod) {
      matrixPeriod = matrixKey;
      matrixOffset = 0;
    }
    const matrix = timeMatrix(ui, {
      table:l('Bảng điện năng theo ngày','Daily energy table'), metric:l('Chỉ số (kWh)','Metric (kWh)'),
      previous:l('Ngày trước','Earlier dates'), next:l('Ngày sau','Later dates'),
      fit:true,
      range:(first,last,total) => l('Ngày ','Days ') + number(first,0) + '–' + number(last,0) + ' / ' + number(total,0),
      ...(totals.checked ? {summary:l('Tổng giá trị','Total')} : {}),
    }, days.map(({key}) => dayFormat(key)), metrics.map(([,label], index) =>
      [label, dayIndex => format(values[index][dayIndex]), format(sums[index])]),
    (_,offset) => { matrixOffset = offset; }, matrixOffset);
    const tiles = energyTiles(ui, metrics.map((metric, index) => {
      const coverage = energyCoverage(days, reference, ({row}) => numeric(row?.[metric[0]]));
      const hasTotal = numeric(native?.[metric[0]]);
      return {
        metric, value:sums[index],
        coverage: days.length ? number(coverage.observed,0) + (coverage.expected === null ? '' :
          '/' + number(coverage.expected,0)) + ' ' + l('ngày có số liệu','days with readings') : null,
        explanation: hasTotal ? (native.aggregation === 'complete_daily_buckets' ?
          completeDailyTotalLabel() : l('Tổng do hãng báo cáo','Vendor-reported total')) :
          l('Cộng các ngày đã nhận trong kỳ; để trống nếu thiếu ngày.',
            'Sum of received days in the period; blank if any day is missing.'),
      };
    }), {compact:true});
    result.replaceChildren(...(totals.checked ? [tiles, matrix] : [matrix]));
    const viewport = matrix.querySelector('.wide-table');
    if (metric || focused) {
      const tile = metric && totals.checked && tiles.querySelector(`[data-metric="${metric}"]`);
      (tile || viewport).focus({preventScroll:true});
    }
    viewport.scrollLeft = left; viewport.scrollTop = top;
  }
  interval.onchange = () => {
    filters.interval = interval.value; filters.period = '';
    period.replaceChildren(); drawStatistics();
  };
  period.onchange = () => { filters.period = period.value; drawStatistics(); };
  totals.onchange = () => { filters.totals = totals.checked; drawStatistics(); };
  subject.onchange = setSite;
  panel.append(reportArea, savedArea);
  setSite();
  return root;
}

function numericDate(key) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(key || '')) return false;
  const day = new Date(key + 'T00:00:00Z');
  return Number.isFinite(+day) && day.toISOString().slice(0,10) === key;
}

export function inverterReportView(ui) {
  const {state, div, e} = ui;
  const account = state.me?.user?.id;
  if (state.inverterReportCenter?.account && state.inverterReportCenter.account !== account) delete state.inverterReportCenter;
  const prefs = state.inverterReportCenter ||= {mode:'operation'};
  prefs.account = account;
  const selections = prefs.selections ||= new Map();
  const devices = equipmentCatalog(ui.devices(), ui.sites()).filter(entry => entry.group === 'inverter');
  const comparable = equipmentScopeGroups(devices).filter(group => group.entries.length > 1)
    .flatMap(group => group.entries);
  const nativeVendorsUnavailable = new Set(state.providers.filter(provider => provider.native_operation_report === false)
    .map(provider => provider.id));
  const nativeDevices = devices.filter(entry => !nativeVendorsUnavailable.has(entry.vendor));
  const svePortal = state.providers.find(provider => provider.id === 'SVE')?.url;
  const {root, panel, subject, scope} = reportShell(ui, 'inverter', devices, prefs.subject);
  if (!devices.length) return root;
  const content = div('stack gap-sm vendor-report-body');
  const chooseInverter = e('p', l('Chọn biến tần để tải báo cáo.', 'Choose an inverter to load its report.'),
    'small muted vendor-report-status');
  chooseInverter.setAttribute('role', 'status');
  const [modes, highlight] = reportModes(ui, value => { prefs.mode = value; draw(); });
  const compare = ui.btn('', () => { prefs.multi = !prefs.multi; prefs.minute = false; draw(); }, 'secondary');
  const toggleLabel = e('span');
  compare.append(icon('chart'), toggleLabel);
  const minutes = ui.btn('', () => { prefs.minute = !prefs.minute; prefs.multi = false; draw(); }, 'secondary');
  const minuteLabel = e('span');
  minutes.append(icon('clock'), minuteLabel);
  const toolbar = div('inverter-report-mode-row', modes, div('inverter-report-actions', compare, minutes));

  function draw() {
    const entry = devices.find(entry => entry.device.id === subject.value);
    const device = entry?.device;
    prefs.subject = device?.id || '';
    highlight(prefs.mode);
    const canCompare = comparable.length > 1;
    const canReadNative = !!entry && prefs.mode === 'operation' && !nativeVendorsUnavailable.has(entry.vendor);
    const native = canReadNative && prefs.minute;
    const multi = canCompare && prefs.multi;
    minutes.hidden = !canReadNative;
    minutes.setAttribute('aria-pressed', String(!!native));
    minuteLabel.textContent = native ? l('Về biểu đồ thiết bị','Back to device chart') : l('Báo cáo theo phút','Minute interval report');
    scope.hidden = !!(multi || native);
    root.classList.toggle('inverter-report-multi', !!(multi || native));
    compare.hidden = !canCompare;
    compare.setAttribute('aria-pressed', String(!!multi));
    toggleLabel.textContent = multi ? l('Xem từng biến tần','View one inverter') :
      prefs.mode === 'energy' ? l('So sánh thống kê','Compare statistics') : l('So sánh theo giờ','Compare by time');
    if (native || multi) {
      content.replaceChildren(native ? multiInverterReport(ui, nativeDevices, device.id, {native:true}) :
        multiInverterReport(ui, comparable, device?.id, {statistics:prefs.mode === 'energy'}));
      return;
    }
    if (!entry) {
      content.replaceChildren(chooseInverter);
      return;
    }
    const {title} = entry;
    const chartStart = prefs.chartStart;
    const selectionKey = JSON.stringify([device.site_id, device.id, device.integration_id]);
    let selection = null;
    if (prefs.mode === 'operation') {
      if (!selections.has(selectionKey)) selections.set(selectionKey,
        chartStart?.device === device.id && chartStart.siteId === device.site_id && chartStart.account === account ?
          {...chartStart.selection} : {});
      selection = selections.get(selectionKey);
    }
    const scopeLabel = subject.selectedOptions[0]?.parentElement.label || [entry.site, entry.vendor].filter(Boolean).join(' · ');
    let vendorExport = null;
    if (prefs.mode === 'energy' && entry.vendor === 'SVE' && svePortal) {
      const link = e('a', l('Mở SVE Monitoring để tải Excel gốc','Open SVE Monitoring for the original Excel file'));
      link.href = svePortal;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      vendorExport = div('row', link, e('small', l('Chọn biến tần rồi vào Chart → Month → Download.',
        'Select the inverter, then go to Chart → Month → Download.'), 'muted'));
    }
    content.replaceChildren(div('stack',
      div('vendor-report-subject-context', e('h3', title, 'vendor-report-subject'), e('small', scopeLabel, 'muted')),
      deviceVendorChart(ui, device.id, {siteId:device.site_id, reportKind:prefs.mode, reportSubject:entry, selection}),
      vendorExport));
  }
  subject.onchange = draw;
  panel.append(div('vendor-report-command-bar', scope, toolbar), content);
  draw();
  return root;
}
