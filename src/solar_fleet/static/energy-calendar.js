import { l, number, date } from './i18n.js';
import { energyMetrics, energyTiles, reportCalendarDay } from './energy-summary.js';
import { attachVendorRefresh, stationOverviewPresentation } from './vendor-live-panel.js';

const finite = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const day = value => {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const parsed = new Date(value + 'T00:00:00Z');
  return Number.isFinite(+parsed) && parsed.toISOString().slice(0, 10) === value ? value : null;
};
const dailyRows = rows => (Array.isArray(rows) ? rows : []).filter(row => row && day(row.start_date) && row.start_date === row.end_date);
const shiftDay = (key, amount) => {
  const value = new Date(key + 'T00:00:00Z');
  value.setUTCDate(value.getUTCDate() + amount);
  return value.toISOString().slice(0, 10);
};
const weekStart = key => shiftDay(key, -((new Date(key + 'T00:00:00Z').getUTCDay() + 6) % 7));
const hasEnergy = row => energyMetrics(true).some(([key]) => finite(row?.[key]));

// Calendar-date coverage, not source-clock verification or 24-hour completeness.
// A future date is not an outage; without a report date no denominator is known.
export function energyCoverage(days, referenceDay, accepts) {
  const reference = day(referenceDay);
  const eligible = reference ? days.filter(item => item.key <= reference) : days;
  return {observed: eligible.filter(accepts).length,
    expected: reference ? eligible.length : null,
    partial: !!reference && eligible.some(item => item.key === reference),
    afterReference: reference ? days.filter(item => item.key > reference && accepts(item)).length : 0};
}
function coverageLabel(coverage) {
  if (coverage.expected === 0) return l('Kỳ chưa tới theo ngày báo cáo', 'Period is after the report date');
  return (coverage.expected === null ? String(coverage.observed) : `${coverage.observed}/${coverage.expected}`) +
    l(' ngày có số liệu', ' days observed') + (coverage.expected === null ?
      l(' · Chưa có ngày tham chiếu', ' · Report date unavailable') : '') +
    (coverage.partial ? l(' · Ngày báo cáo chưa kết thúc', ' · Reporting day may be partial') : '') +
    (coverage.afterReference ? l(' · Có bản ghi sau ngày báo cáo', ' · Records exist after the report date') : '');
}

// Only periods represented by a received numeric observation (including zero).
// No synthetic buckets, estimates, or request to a vendor is made here.
export function historyPeriods(rows, mode = 'month') {
  const keys = [...new Set(dailyRows(rows).filter(hasEnergy).map(row => mode === 'week' ?
    weekStart(row.start_date) : row.start_date.slice(0, 7)))].sort();
  return keys.map(key => {
    const start = mode === 'week' ? key : key + '-01';
    const next = new Date(start + 'T00:00:00Z');
    next.setUTCMonth(next.getUTCMonth() + 1, 0);
    return {key, start, end: mode === 'week' ? shiftDay(start, 6) : next.toISOString().slice(0, 10)};
  });
}

function rangeModel(rows, start, end, metric, referenceDay) {
  const grouped = new Map();
  for (const row of dailyRows(rows)) {
    const entries = grouped.get(row.start_date) || [];
    entries.push(row); grouped.set(row.start_date, entries);
  }
  const reference = day(referenceDay), days = [];
  for (let key = start; key <= end; key = shiftDay(key, 1)) {
    const entries = grouped.get(key) || [], conflict = entries.length > 1;
    const row = conflict ? null : entries[0];
    days.push({key, row, conflict, value: finite(row?.[metric]) ? row[metric] : null,
      partial: reference === key, afterReference: !!reference && key > reference});
  }
  const values = days.map(item => item.value).filter(finite);
  return {days, min: values.length ? Math.min(...values) : null,
    max: values.length ? Math.max(...values) : null, observed: values.length};
}

// UTC here is only Gregorian calendar arithmetic, NOT a vendor timestamp conversion.
export function calendarModel(rows, month, metric, referenceDay) {
  if (!day(month + '-01')) return null;
  const first = new Date(month + '-01T00:00:00Z');
  const last = new Date(first); last.setUTCMonth(first.getUTCMonth() + 1, 0);
  return {...rangeModel(rows, month + '-01', last.toISOString().slice(0, 10), metric, referenceDay),
    offset: (first.getUTCDay() + 6) % 7};
}

// Retain just the current scope's view across the overview's periodic rerender.
// No historical-data fetch, source calls, or persisted customer values here.
const preferences = new Map();
let inspectorSequence = 0;

function svgNode(tag, attrs = {}, text = '') {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  node.textContent = text;
  return node;
}

if (!customElements.get('solar-daily-energy-plot')) {
  customElements.define('solar-daily-energy-plot', class extends HTMLElement {
    connectedCallback() {
      this.observer = new ResizeObserver(entries => this.fit(entries[0].contentRect.width));
      this.observer.observe(this);
      this.fit(this.clientWidth);
    }
    disconnectedCallback() { this.observer?.disconnect(); }
  });
}

function responsiveEnergyBars(ui, days, series, inspectSeries, describe) {
  const host = ui.e('solar-daily-energy-plot');
  let width;
  host.fit = available => {
    if (available < 1) return;
    const next = Math.max(236, Math.round(available));
    if (width === next) return;
    width = next;
    const activeDay = host.contains(document.activeElement) ? document.activeElement.dataset?.day : null;
    host.replaceChildren(energyBars(ui, days, series, inspectSeries, describe, width));
    if (activeDay) host.querySelector('.chart-hit-target[data-day="' + CSS.escape(activeDay) + '"]')?.focus({preventScroll:true});
  };
  return host;
}

function energyBars(ui, days, series, inspectSeries, describe, viewportWidth) {
  const {div, e, btn} = ui;
  const left = viewportWidth < 440 ? 43 : 58, right = viewportWidth - 14, bottom = 203, top = 30;
  const svg = svgNode('svg', {viewBox: '0 0 ' + viewportWidth + ' 240', height:240, class: 'daily-energy-chart', role: 'group',
    'aria-label': l('Điện năng ngày đã nhận; dùng phím mũi tên để xem số liệu',
      'Received daily energy; use arrow keys to inspect observations')});
  const values = days.flatMap(item => series.map(([key]) => item.row?.[key])).filter(finite);
  const max = Math.max(1, ...values);
  for (let i = 0; i <= 4; i++) {
    const y = bottom - i * (bottom - top) / 4;
    svg.append(svgNode('line', {x1:left, x2:right, y1:y, y2:y, class:'chart-grid'}),
      svgNode('text', {x:left - 8, y:y + 4, 'text-anchor':'end'}, values.length ? number(max * (i / 4), 1) : '—'));
  }
  svg.append(svgNode('text', {x:left, y:18}, 'kWh'));
  if (!values.length) svg.append(svgNode('text', {x:viewportWidth / 2, y:120, 'text-anchor':'middle', class:'chart-empty'},
    l('Chưa có số liệu không xung đột', 'No unambiguous observations')));
  const heading = e('strong'), details = e('dl'), hint = e('p', '', 'small muted');
  const tooltip = div('chart-inspector', heading, details, hint);
  tooltip.id = `energy-inspector-${++inspectorSequence}`;
  tooltip.setAttribute('role', 'tooltip'); tooltip.hidden = true;
  const crosshair = svgNode('line', {y1:top, y2:bottom, class:'chart-crosshair'});
  svg.append(crosshair);
  const targets = [], step = (right - left) / Math.max(1, days.length);
  const stride = Math.max(1, Math.ceil(days.length / Math.min(8, Math.floor((right - left) / 42))));
  let pinned = false, selected = null;
  const hide = () => {
    pinned = false; tooltip.hidden = true; crosshair.classList.remove('is-visible');
    selected?.setAttribute('aria-expanded', 'false');
  };
  const show = (item, target, x) => {
    selected?.setAttribute('aria-expanded', 'false'); selected = target;
    target.setAttribute('aria-expanded', 'true');
    for (const element of targets) element.setAttribute('tabindex', element === target ? '0' : '-1');
    heading.textContent = item.key;
    details.replaceChildren(...inspectSeries.flatMap(([key, label, tone]) => [e('dt', label, 'inspector-series ' + tone),
      e('dd', finite(item.row?.[key]) ? number(item.row[key], 2) + ' kWh' : '—')]));
    hint.textContent = describe(item);
    crosshair.setAttribute('x1', x); crosshair.setAttribute('x2', x);
    crosshair.classList.add('is-visible'); tooltip.hidden = false;
  };
  days.forEach((item, index) => {
    const x = left + (index + .5) * step, width = Math.min(14, step / (series.length + 2));
    series.forEach(([key, label, tone], channel) => {
      const value = item.row?.[key];
      if (!finite(value)) return;
      const position = x + (channel - (series.length - 1) / 2) * width;
      const attrs = {class:'energy-bar ' + tone + (value === 0 ? ' energy-zero' : ''),
        'data-metric':key, 'data-day':item.key, 'data-value':value, 'aria-hidden':'true'};
      // A baseline dot means a reported zero; missing metrics have no SVG mark.
      const mark = value === 0 ? svgNode('circle', {...attrs, cx:position, cy:bottom, r:2}) :
        svgNode('rect', {...attrs, x:position - width / 2, y:bottom - value / max * (bottom - top),
          width:Math.max(1, width - 1), height:value / max * (bottom - top), rx:1});
      mark.append(svgNode('title', {}, `${item.key} · ${label}: ${number(value, 2)} kWh`));
      svg.append(mark);
    });
    const reading = series.map(([key, label]) => label + ': ' + (finite(item.row?.[key]) ?
      number(item.row[key], 2) + ' kWh' : l('chưa có dữ liệu', 'missing'))).join('; ');
    const target = svgNode('rect', {x:left + index * step, y:top, width:step, height:bottom - top + 5,
      class:'chart-hit-target', 'data-day':item.key, tabindex:index === 0 ? 0 : -1, role:'button',
      'aria-label':item.key + ' · ' + reading, 'aria-describedby':tooltip.id, 'aria-expanded':'false'});
    target.onpointerenter = () => { if (!pinned && !pointerDismissed) show(item, target, x); };
    target.onpointermove = event => {
      if (pointerDismissed && (event.movementX || event.movementY)) {
        pointerDismissed = false;
        if (!pinned) show(item, target, x);
      }
    };
    target.onfocus = () => show(item, target, x);
    target.onclick = () => { pinned = true; show(item, target, x); };
    target.onkeydown = event => {
      if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); pinned = true; show(item, target, x); }
      const dest = {ArrowLeft:index - 1, ArrowRight:index + 1, Home:0, End:days.length - 1}[event.key];
      if (dest !== undefined) { event.preventDefault(); targets[Math.max(0, Math.min(days.length - 1, dest))].focus(); }
    };
    targets.push(target); svg.append(target);
    if (index === days.length - 1 || (index % stride === 0 && (index === 0 || (days.length - 1 - index) * step >= 36)))
      svg.append(svgNode('text', {x, y:bottom + 27, 'text-anchor':'middle'}, item.key.slice(5)));
  });
  // Hiding the tooltip can expose a hit target under a stationary pointer.
  // Re-open after intentional pointer movement or a keyboard action.
  let pointerDismissed = false;
  const close = btn('×', () => { selected?.focus(); hide(); pointerDismissed = true; }, 'chart-inspector-close');
  close.setAttribute('aria-label', l('Đóng thông số', 'Close observations')); tooltip.append(close);
  const wrapper = div('interactive-chart energy-history-chart', svg, tooltip,
    e('p', l('Chỉ hiển thị ngày đã nhận · Chấm tại 0 = số 0 được báo cáo · — = thiếu dữ liệu',
      'Received dates only · Baseline dot = reported zero · — = missing data'), 'small muted'));
  wrapper.onpointerleave = () => { if (!pinned && !wrapper.contains(document.activeElement)) hide(); };
  wrapper.onfocusout = event => { if (!wrapper.contains(event.relatedTarget)) hide(); };
  // SVG focus transitions do not bubble consistently across browser engines.
  // Dismiss from the containing panel as well when a toolbar takes focus.
  wrapper.addEventListener('dismiss-inspector', hide);
  wrapper.onkeydown = event => {
    if (event.key === 'Escape' && !tooltip.hidden) {
      event.preventDefault(); event.stopPropagation();
      if (tooltip.contains(document.activeElement)) selected?.focus();
      hide();
    }
  };
  return wrapper;
}

export function energyHistoryPanel(ui, report = {}, scope, siteId, {embedded = false} = {}) {
  const {div, e, btn, card, input, select, field, table} = ui;
  report ||= {};
  let rows = dailyRows(report.daily_energy);
  let definitions = energyMetrics(rows.some(row => finite(row.self_use_kwh)));
  const metrics = () => definitions.map(([key, label, , tone]) => [key, label, tone]);
  let reference = reportCalendarDay(report);
  const initialMonth = historyPeriods(rows).at(-1)?.key || (reference || new Date().toISOString().slice(0, 10)).slice(0, 7);
  if (!preferences.has(scope)) {
    // Bound memory and retain only display preferences, never readings.
    if (preferences.size >= 40) preferences.delete(preferences.keys().next().value);
    preferences.set(scope, {view: 'bars', mode: 'month', month: initialMonth, metric: 'generation_kwh'});
  }
  const prefs = preferences.get(scope);
  const hiddenMetrics = new Set(prefs.hiddenMetrics || []);
  if (!definitions.some(([key]) => key === prefs.metric)) prefs.metric = 'generation_kwh';
  const month = input('month', prefs.month);
  const metric = select(metrics().map(([key, label]) => [key, label]), prefs.metric);
  const mode = select([['week', l('Tuần', 'Week')], ['month', l('Tháng', 'Month')]], prefs.mode);
  const period = select([]);
  // These are synchronous display actions. render() owns their boundary state;
  // the shared async action wrapper would unconditionally re-enable them after
  // arriving at the first/last available period.
  const previous = e('button', '‹', 'secondary');
  previous.type = 'button'; previous.onclick = () => movePeriod(-1);
  previous.setAttribute('aria-label', l('Kỳ có dữ liệu trước', 'Previous available period'));
  const next = e('button', '›', 'secondary');
  next.type = 'button'; next.onclick = () => movePeriod(1);
  next.setAttribute('aria-label', l('Kỳ có dữ liệu sau', 'Next available period'));
  const monthField = field(l('Tháng hiển thị', 'Displayed month'), month);
  const periodControls = div('energy-history-periods', field(l('Khoảng hiển thị', 'Chart interval'), mode), previous,
    field(l('Kỳ có dữ liệu', 'Available period'), period), next);
  const metricField = field(l('Chỉ số', 'Metric'), metric);
  const host = div('energy-history-body');
  const status = e('p', '', 'small muted'); status.setAttribute('role', 'status');
  const calendarButton = btn(l('Bản đồ nhiệt', 'Heatmap'), () => changeView('calendar'), 'secondary');
  const barsButton = btn(l('Biểu đồ cột', 'Bar chart'), () => changeView('bars'), 'secondary');
  const tableButton = btn(l('Bảng số liệu', 'Data table'), () => changeView('table'), 'secondary');
  const views = div('segmented-controls energy-history-views', barsButton, calendarButton, tableButton);
  views.setAttribute('role', 'group'); views.setAttribute('aria-label', l('Cách xem lịch sử', 'History view'));
  const tableToggle = btn(l('Bảng số liệu', 'Data table'), () => {
    prefs.tableView = prefs.view !== 'table';
    changeView(prefs.tableView ? 'table' : 'bars');
  }, 'secondary');
  const controls = div('energy-history-controls', embedded ? null : views,
    div('energy-history-filters', periodControls, monthField, metricField, embedded ? tableToggle : null));
  const provenance = e('details', '', 'energy-source-detail');
  function updateProvenance() { provenance.replaceChildren(e('summary', l('Nguồn & phạm vi dữ liệu', 'Source & coverage')),
    e('p', l('Ngày theo lịch phía hãng; chưa xác minh múi giờ và độ phủ đủ ngày. ',
      'Dates follow the vendor calendar; timezone and full-day coverage are unverified. ') +
      l('Mốc ngày báo cáo: ', 'Report date reference: ') + (reference || '—') +
      l(' · SolarOne nhận: ', ' · SolarOne received: ') + date(report.overview_daily_received_at || report.received_at), 'small muted'),
    e('p', l('Chọn kỳ chỉ lọc lịch sử đã nhận; không truy vấn thêm từ hãng. Dấu — là thiếu dữ liệu, khác với số 0 được báo cáo. Các chỉ số độc lập không thể hiện phân bổ nguồn đến tải.',
      'Period selection filters received history only; it does not fetch from the vendor. A dash is missing data, distinct from a reported zero. Independent metrics do not describe source-to-load allocation.'), 'small muted')); }
  updateProvenance();
  const panel = card(l('Lịch sử điện năng', 'Energy history'), controls, status, host, provenance);
  panel.classList.add('energy-history-panel');
  if (embedded) panel.classList.add('plant-energy-history');
  panel.addEventListener('focusin', event => {
    for (const chart of host.querySelectorAll('.interactive-chart, .energy-calendar')) {
      if (!chart.contains(event.target)) chart.dispatchEvent(new Event('dismiss-inspector'));
    }
  });

  function changeView(view) { prefs.view = view; render(); }
  if (embedded) panel.selectEnergyView = view => changeView(view === 'calendar' ? 'calendar' : prefs.tableView ? 'table' : 'bars');
  function movePeriod(delta) {
    const periods = historyPeriods(rows, prefs.mode);
    if (!periods.length && prefs.view !== 'calendar') periodControls.hidden = true;
    const target = periods[periods.findIndex(item => item.key === prefs.period) + delta];
    if (target) { prefs.period = target.key; prefs.month = target.start.slice(0, 7); month.value = prefs.month; render(); }
  }
  function render() {
    barsButton.setAttribute('aria-pressed', String(prefs.view === 'bars'));
    calendarButton.setAttribute('aria-pressed', String(prefs.view === 'calendar'));
    tableButton.setAttribute('aria-pressed', String(prefs.view === 'table'));
    tableToggle.setAttribute('aria-pressed', String(prefs.view === 'table'));
    tableToggle.hidden = prefs.view === 'calendar';
    metric.disabled = prefs.view !== 'calendar';
    metricField.hidden = prefs.view !== 'calendar';
    monthField.hidden = prefs.view !== 'calendar';
    periodControls.hidden = prefs.view === 'calendar';
    const periods = historyPeriods(rows, prefs.mode);
    if (!periods.length && prefs.view !== 'calendar') periodControls.hidden = true;
    if (!periods.some(item => item.key === prefs.period)) prefs.period = periods.at(-1)?.key;
    period.replaceChildren(...periods.map(item => {
      const option = e('option', prefs.mode === 'week' ? item.start + ' – ' + item.end : item.key);
      option.value = item.key; return option;
    }));
    if (!periods.length) period.append(e('option', l('Chưa có kỳ có dữ liệu', 'No periods with data')));
    period.value = prefs.period || period.options[0]?.value || '';
    period.disabled = !periods.length;
    const index = periods.findIndex(item => item.key === prefs.period);
    previous.disabled = index <= 0; next.disabled = index < 0 || index >= periods.length - 1;
    host.replaceChildren();
    const selectedPeriod = periods[index];
    const model = prefs.view === 'calendar' ? calendarModel(rows, prefs.month, prefs.metric, reference) :
      selectedPeriod ? rangeModel(rows, selectedPeriod.start, selectedPeriod.end, prefs.metric, reference) : null;
    if (!model) {
      status.textContent = prefs.view === 'calendar' ? l('Chọn tháng hợp lệ để xem lịch.', 'Choose a valid month to view the calendar.') :
        l('Chưa có điện năng ngày trong lịch sử đã nhận.', 'No daily energy observations in received history.');
      return;
    }
    const observedDays = model.days.filter(item => !item.conflict && hasEnergy(item.row));
    status.textContent = coverageLabel(energyCoverage(model.days, reference,
      item => !item.conflict && (prefs.view === 'calendar' ? finite(item.value) : hasEnergy(item.row))));
    const totals = div('energy-history-totals');
    let graphMetrics = metrics();
    let missingMetrics = [];
    if (prefs.view !== 'calendar') {
      const readings = definitions.map(metric => {
        const values = observedDays.map(item => item.row[metric[0]]).filter(finite);
        const sum = values.reduce((total, value) => total + value, 0);
        const coverage = energyCoverage(model.days, reference, item => !item.conflict && finite(item.row?.[metric[0]]));
        return {metric, value: values.length && finite(sum) ? sum : null,
          coverage: coverageLabel(embedded ? {expected:coverage.expected, observed:coverage.observed} : coverage),
          explanation: l('Cộng các bản ghi ngày của hãng đã nhận; ngày đang báo cáo có thể chưa đủ. Không suy ra các ngày thiếu.',
            'Sum of received vendor daily records; the reporting day may be partial. Missing days are not estimated.')};
      });
      const available = readings.filter(item => item.value !== null);
      const missing = readings.filter(item => item.value === null).map(item => item.metric[1]);
      if (embedded) {
        const observedKeys = new Set(available.map(item => item.metric[0]));
        missingMetrics = graphMetrics.filter(([key]) => !observedKeys.has(key));
        graphMetrics = graphMetrics.filter(([key]) => observedKeys.has(key));
      }
      totals.append(e('p', l('Tổng các ngày có số liệu · không phải tổng đầy đủ của kỳ',
        'Sum of observed days · not a complete period total'), 'small muted'),
        energyTiles(ui, embedded ? available : readings));
      if (embedded && missing.length) totals.append(e('p', l('Thiếu số liệu cho ', 'Readings unavailable for ') +
        missing.join(', '), 'small muted'));
      if (!embedded) host.append(totals);
    }
    if (prefs.view === 'table') {
      const historyTable = table([l('Ngày', 'Date'), ...metrics().map(([, label]) => label + ' (kWh)'), l('Độ phủ', 'Coverage')],
        model.days.filter(item => item.row || item.conflict).map(item => [item.key,
          ...metrics().map(([key]) => finite(item.row?.[key]) ? number(item.row[key], 2) : '—'), description(item)]));
      historyTable.classList.add('energy-history-table');
      host.append(historyTable);
      if (embedded) host.append(totals);
      return;
    }
    if (prefs.view === 'bars') {
      const chart = div('energy-series-chart');
      const drawSeries = () => {
        const visible = graphMetrics.filter(([key]) => !hiddenMetrics.has(key));
        chart.replaceChildren(visible.length
          ? responsiveEnergyBars(ui, model.days.filter(item => item.row || item.conflict), visible,
            [...visible, ...missingMetrics], description)
          : e('p', graphMetrics.length ? l('Chọn chỉ số bên dưới để xem biểu đồ.', 'Select a series below to view the chart.')
            : l('Chưa có số liệu không xung đột.', 'No unambiguous observations.'), 'muted'));
      };
      const legend = div('calendar-chart-legend');
      legend.setAttribute('role', 'group'); legend.setAttribute('aria-label', l('Chỉ số hiển thị','Visible energy series'));
      for (const [key, label, tone] of graphMetrics) {
        const button = btn(label, () => {
          hiddenMetrics.has(key) ? hiddenMetrics.delete(key) : hiddenMetrics.add(key);
          prefs.hiddenMetrics = [...hiddenMetrics];
          button.setAttribute('aria-pressed', String(!hiddenMetrics.has(key)));
          drawSeries();
        }, 'power-chart-key inspector-series ' + tone);
        button.setAttribute('aria-pressed', String(!hiddenMetrics.has(key)));
        legend.append(button);
      }
      drawSeries(); host.append(chart, legend);
      if (embedded) host.append(totals);
      return;
    }
    const heading = e('strong', '');
    const details = e('dl');
    const hint = e('p', '', 'small muted');
    const tooltip = div('calendar-inspector', heading, details, hint);
    tooltip.id = `energy-inspector-${++inspectorSequence}`;
    tooltip.setAttribute('role', 'tooltip'); tooltip.hidden = true;
    let pinned = false, selected = null;
    const hide = () => { pinned = false; tooltip.hidden = true; selected?.setAttribute('aria-expanded', 'false'); };
    const close = btn(l('Đóng thông số', 'Close observations'), () => { selected?.focus(); hide(); }, 'link'); tooltip.append(close);
    const show = (item, cell) => {
      selected?.setAttribute('aria-expanded', 'false'); selected = cell;
      for (const target of cells) target.tabIndex = target === cell ? 0 : -1;
      cell.setAttribute('aria-expanded', 'true'); heading.textContent = item.key;
      details.replaceChildren(...metrics().flatMap(([key, label, tone]) => [e('dt', label, 'inspector-series ' + tone),
        e('dd', finite(item.row?.[key]) ? number(item.row[key], 2) + ' kWh' : '—')]));
      hint.textContent = description(item);
      tooltip.hidden = false;
    };
    const legend = div('calendar-scale', e('span', l('Thấp', 'Low')),
      ...Array.from({length: 5}, (_, n) => div('calendar-swatch heat-' + (n + 1))), e('span', l('Cao', 'High')),
      e('b', model.min == null ? '—' : number(model.min, 2) + ' – ' + number(model.max, 2) + ' kWh'));
    const grid = div('energy-calendar-grid'); grid.setAttribute('aria-label', l('Lịch điện năng ', 'Energy calendar ') + prefs.month);
    for (const label of l('T2,T3,T4,T5,T6,T7,CN', 'Mon,Tue,Wed,Thu,Fri,Sat,Sun').split(',')) grid.append(e('span', label, 'calendar-weekday'));
    for (let n = 0; n < model.offset; n++) { const blank = div('calendar-blank'); blank.setAttribute('aria-hidden', 'true'); grid.append(blank); }
    const cells = [];
    for (const [index, item] of model.days.entries()) {
      const level = item.value == null ? 'missing' : item.value === 0 ? 'zero' :
        'heat-' + (model.max === model.min ? 3 : 1 + Math.min(4, Math.floor((item.value - model.min) / (model.max - model.min) * 5)));
      const cell = btn('', () => { pinned = true; show(item, cell); }, 'calendar-day ' + level);
      cell.tabIndex = index === 0 ? 0 : -1;
      cell.dataset.day = item.key;
      cell.setAttribute('aria-label', item.key + ' · ' + (item.value == null ? l('Chưa có dữ liệu', 'No data') : number(item.value, 2) + ' kWh'));
      cell.setAttribute('aria-expanded', 'false');
      cell.setAttribute('aria-describedby', tooltip.id);
      cell.append(e('span', String(index + 1).padStart(2, '0'), 'calendar-day-number'),
        e('span', '', 'calendar-day-bar'),
        e('b', item.value == null ? '—' : number(item.value, 1), 'calendar-day-value'));
      if (item.partial) cell.append(e('span', l('Đang báo cáo', 'Reporting day'), 'calendar-day-note'));
      if (item.afterReference && item.value == null) cell.classList.add('after-reference');
      cell.onpointerenter = () => { if (!pinned) show(item, cell); };
      cell.onfocus = () => show(item, cell);
      cell.onkeydown = event => {
        const offset = {ArrowLeft:-1, ArrowRight:1, ArrowUp:-7, ArrowDown:7}[event.key];
        const dest = event.key === 'Home' ? 0 : event.key === 'End' ? cells.length - 1 : offset ? index + offset : null;
        if (dest != null) { event.preventDefault(); cells[Math.max(0, Math.min(cells.length - 1, dest))].focus(); }
      };
      cells.push(cell); grid.append(cell);
    }
    const wrap = div('energy-calendar', legend, grid, tooltip);
    wrap.onpointerleave = () => { if (!pinned && !wrap.contains(document.activeElement)) hide(); };
    wrap.onfocusout = event => { if (!wrap.contains(event.relatedTarget)) hide(); };
    wrap.addEventListener('dismiss-inspector', hide);
    wrap.onkeydown = event => {
      if (event.key === 'Escape' && !tooltip.hidden) {
        event.preventDefault(); event.stopPropagation();
        if (tooltip.contains(document.activeElement)) selected?.focus();
        hide();
      }
    };
    host.append(wrap);
  }
  function description(item) {
    if (item.conflict) return l('Trùng bản ghi ngày: chưa chọn giá trị thay thế.', 'Duplicate day records: no replacement value selected.');
    const missing = (prefs.view === 'calendar' ? item.value == null : !hasEnergy(item.row)) ?
      l('Chưa có chỉ số này. Không được hiểu là 0. ', 'This metric is unavailable. Missing does not mean zero. ') : '';
    if (item.afterReference) return missing + l('Sau mốc ngày hãng báo cáo; cần kiểm tra ngày nguồn.', 'After the vendor report date; source date needs review.');
    return missing + (item.partial ? l('Ngày đang được hãng báo cáo; số liệu có thể chưa đủ ngày.', 'Vendor reporting day; values may be partial.') :
      l('Hãng báo cáo theo ngày. Chưa xác minh độ phủ đủ 24 giờ.', 'Vendor daily aggregate. Full 24-hour coverage is unverified.'));
  }
  month.onchange = () => {
    prefs.month = month.value;
    const anchor = rows.find(row => row.start_date.startsWith(prefs.month) && hasEnergy(row))?.start_date;
    const key = prefs.mode === 'week' ? (anchor ? weekStart(anchor) : null) : prefs.month;
    if (historyPeriods(rows, prefs.mode).some(item => item.key === key)) prefs.period = key;
    render();
  };
  mode.onchange = () => {
    const anchor = historyPeriods(rows, prefs.mode).find(item => item.key === prefs.period)?.start;
    prefs.mode = mode.value;
    prefs.period = anchor ? (prefs.mode === 'week' ? weekStart(anchor) : anchor.slice(0, 7)) : undefined;
    render();
  };
  period.onchange = () => { prefs.period = period.value; prefs.month = period.value.slice(0, 7); month.value = prefs.month; render(); };
  metric.onchange = () => { prefs.metric = metric.value; render(); };
  render();
  attachVendorRefresh(ui, panel, siteId, (_nextReport, snapshot) => {
    report = stationOverviewPresentation(snapshot) || {};
    rows = dailyRows(report.daily_energy);
    definitions = energyMetrics(rows.some(row => finite(row.self_use_kwh)));
    reference = reportCalendarDay(report);
    metric.replaceChildren(...metrics().map(([key,label]) => { const option=e('option',label); option.value=key; return option; }));
    if (!definitions.some(([key]) => key === prefs.metric)) prefs.metric = 'generation_kwh';
    metric.value = prefs.metric;
    updateProvenance(); render();
  }, {refreshOnMount:embedded});
  return panel;
}
