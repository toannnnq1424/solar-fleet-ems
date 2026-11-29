import { l, language, number } from './i18n.js';
import { icon } from './icons.js';
import { energyBreakdown } from './energy-allocation.js';

export const energyMetrics = (includeSelfUse = false) => [
  ['generation_kwh', l('Sản lượng', 'Generation'), 'sun', 'generation'],
  ['consumption_kwh', l('Tiêu thụ', 'Consumption'), 'home', 'consumption'],
  ['charge_kwh', l('Sạc pin', 'Battery charge'), 'battery', 'charge'],
  ['discharge_kwh', l('Xả pin', 'Battery discharge'), 'battery', 'discharge'],
  ['import_kwh', l('Mua điện', 'Grid import'), 'grid', 'import'],
  ['export_kwh', l('Lên lưới', 'Grid export'), 'grid', 'export'],
  ...(includeSelfUse ? [['self_use_kwh', l('Tự dùng', 'Self use'), 'sun', 'self-use']] : []),
];
const valid = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;

export function reportCalendarDay(report) {
  for (const value of [report?.calendar_day, report?.source_clock?.slice(0, 10)]) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(value || '')) continue;
    const utc = new Date(value + 'T00:00:00Z');
    if (Number.isFinite(+utc) && utc.toISOString().slice(0, 10) === value) return value;
  }
  return null;
}

export function completeDailyTotalLabel() {
  return l('Cộng đủ các ngày từ đầu kỳ đến ngày báo cáo. Ngày cuối có thể chưa kết thúc.',
    'Sum of all calendar days through the report date. The last day may be in progress.');
}

// Calendar-week display from received daily buckets. Never average percentages,
// fill missing days, or substitute the computer's date for the station's date.
export function energyPeriodsWithWeek(report) {
  const periods = {...report?.periods};
  const day = reportCalendarDay(report);
  if (!day) return periods;
  const today = periods.today;
  if (report.daily_energy_status === 'REPORTED' && today?.start_date === day && today.end_date === day) {
    periods.today = {...today, station_daily_row_received:true};
  }
  if (periods.week) return periods;
  const anchor = new Date(day + 'T00:00:00Z');
  const start = new Date(anchor); start.setUTCDate(start.getUTCDate() - (start.getUTCDay()+6)%7);
  const end = new Date(start); end.setUTCDate(end.getUTCDate()+6);
  const first = start.toISOString().slice(0,10), last = end.toISOString().slice(0,10);
  const rows = new Map();
  for (const row of report.daily_energy || []) {
    if (!row || !/^\d{4}-\d{2}-\d{2}$/.test(row.start_date || '') ||
        row.start_date !== row.end_date || row.start_date < first || row.start_date > day) continue;
    const parsed = new Date(row.start_date+'T00:00:00Z');
    if (!Number.isFinite(+parsed) || parsed.toISOString().slice(0,10) !== row.start_date) continue;
    // Multiple buckets for one date have no ordering contract: omit that date.
    rows.set(row.start_date, rows.has(row.start_date) ? null : row);
  }
  const week = {start_date:first, end_date:last, aggregation:'received_daily_buckets',
    reference_day:day, observed_days:{}, elapsed_days:(+anchor-+start)/86400000+1};
  for (const [key] of energyMetrics(true)) {
    const values = [...rows.values()].map(row=>row?.[key]).filter(valid);
    week[key] = values.length ? values.reduce((a,b)=>a+b,0) : null;
    week.observed_days[key] = values.length;
  }
  if (energyMetrics(true).some(([key])=>valid(week[key]))) periods.week = week;
  return periods;
}

// Shared attributed-energy interface; standalone rates are not a distribution.
export function reportedEnergyRatios(ui, period, prefs = {}) {
  return period?.distribution || period?.allocation ? energyBreakdown(ui, period, prefs) : null;
}
let tileSequence = 0;

export function energyTiles(ui, entries, {compact = false} = {}) {
  const {div, e} = ui;
  const root = div('energy-summary-content');
  const readings = compact ? div('energy-available-metrics') : root;
  const missing = compact ? div('energy-missing-metrics') : root;
  for (const {metric, value, explanation, coverage} of entries) {
    const [key, label, glyph, tone] = metric;
    const available = valid(value);
    const formatted = available ? number(value, 1) : '—';
    const hint = e('span', explanation, 'energy-total-hint');
    hint.id = `energy-source-${++tileSequence}`;
    hint.setAttribute('role', 'tooltip'); hint.hidden = true;
    const coverageNote = coverage ? e('p', coverage, 'small muted energy-total-coverage') : null;
    if (coverageNote) coverageNote.id = hint.id + '-coverage';
    const tile = div('energy-total ' + tone,
      div('energy-total-label', compact && !available ? null : icon(glyph), e('span', label)),
      div('energy-total-value', e('strong', formatted), available ? e('small', ' kWh') : null),
      coverageNote, hint);
    tile.dataset.metric = key;
    tile.tabIndex = 0;
    tile.setAttribute('role', 'group');
    tile.setAttribute('aria-label', label + ': ' + (available ? formatted + ' kWh' : l('Chưa có dữ liệu', 'No data')));
    tile.setAttribute('aria-describedby', coverageNote ? coverageNote.id + ' ' + hint.id : hint.id);
    tile.onpointerenter = tile.onfocus = () => { hint.hidden = false; };
    tile.onpointerleave = () => { if (document.activeElement !== tile) hint.hidden = true; };
    tile.onblur = () => { hint.hidden = true; };
    tile.onkeydown = event => {
      if (event.key === 'Escape' && !hint.hidden) {
        event.stopPropagation(); hint.hidden = true;
      }
    };
    (available ? readings : missing).append(tile);
  }
  if (compact) {
    root.classList.add('energy-compact-totals');
    if (readings.childElementCount) root.append(readings);
    else root.append(e('p', l('Chưa có tổng điện năng cho kỳ này.', 'No energy totals for this period.'), 'energy-summary-empty'));
    if (missing.childElementCount) root.append(missing);
  }
  return root;
}

// Independent meter totals are never turned into a fictitious allocation/donut.
// A metric always keeps its own source; a missing value is distinct from zero.
export function energySummary(ui, periods = {}, nativePeriods = {}, prefs = {}) {
  const {div, e, btn} = ui;
  periods ||= {}; nativePeriods ||= {};
  let content = div('energy-summary-content');
  let totalsKey, ratiosKey;
  const ratios = div('energy-summary-ratios');
  const totals = e('details', '', 'energy-totals-detail');
  const totalsTitle = e('summary', l('Tổng hợp điện năng', 'Energy totals'));
  totalsTitle.onclick = event => {
    event.preventDefault();
    prefs.totalsOpen = !totals.open;
    totals.open = prefs.totalsOpen;
  };
  totals.append(totalsTitle, content);
  const tabs = div('overview-period-tabs energy-period-tabs');
  tabs.setAttribute('role', 'group'); tabs.setAttribute('aria-label', l('Kỳ điện năng', 'Energy period'));
  const detail = e('details', '', 'energy-source-detail');
  const source = e('div', '', 'energy-source-grid');
  detail.append(e('summary', l('Nguồn số liệu', 'Data sources')), source);
  const range = e('span', '', 'energy-summary-range');
  const unit = e('span', 'kWh', 'energy-unit-label');
  const heading = div('energy-summary-heading', range, unit);
  const coverage = e('p', l('Số liệu trong kỳ; chưa xác minh độ phủ đầy đủ. Không cộng các chỉ số độc lập thành tổng điện năng.',
    'Period observations; full coverage is unverified. Independent metrics are not added into one energy total.'), 'small muted');
  const labels = {today:l('Hôm nay','Today'), week:l('Tuần','Week'), month:l('Tháng','Month'), year:l('Năm','Year')};
  const hasPeriod = key => {
    const saved = periods[key] || {}, reported = nativePeriods[key] || {};
    return valid(saved.yield_kwh) || reported.distribution || reported.allocation || energyMetrics(true).some(([metric]) => valid(saved[metric]) || valid(reported[metric]));
  };
  const focusPeriod = () => tabs.querySelector('[aria-pressed="true"]:enabled') ||
    tabs.querySelector('button:enabled') || detail.firstChild;
  function draw(key) {
    const active = document.activeElement;
    const metric = content.contains(active) ? active.dataset.metric : null;
    const ratioFocused = ratios.contains(active);
    prefs.period = key;
    for (const button of tabs.children) button.setAttribute('aria-pressed', String(button.dataset.period === key));
    const saved = periods[key] || {}, reported = nativePeriods[key] || {};
    const measured = {...saved, generation_kwh: valid(saved.yield_kwh) ? saved.yield_kwh : saved.generation_kwh};
    const dailySum = reported.aggregation === 'received_daily_buckets';
    range.textContent = labels[key] + (reported.start_date && reported.end_date ?
      ' · ' + (reported.start_date === reported.end_date ? reported.end_date : reported.start_date + ' – ' + reported.end_date) : '');
    source.replaceChildren();
    const entries = energyMetrics(valid(measured.self_use_kwh) || valid(reported.self_use_kwh)).map(definition => {
      const [metric, label] = definition;
      const fromMeasured = valid(measured[metric]);
      const value = fromMeasured ? measured[metric] : reported[metric];
      const explanation = !valid(value) ? (reported.station_daily_row_received
        ? l('Báo cáo ngày của nhà máy thiếu chỉ số này.', 'The plant’s daily report omits this metric.')
        : l('Chưa có tổng hợp cho kỳ này','No aggregate for this period')) :
        !fromMeasured && reported.aggregation === 'complete_daily_buckets' ? completeDailyTotalLabel() :
        (fromMeasured ? l('Số đo SolarOne','SolarOne measurements') : dailySum ? l('Cộng các ngày đã nhận; không phải tổng tuần hoàn chỉnh','Sum of received days; not a complete weekly total') : l('Báo cáo hãng','Vendor report')) +
        l(' · Chưa xác minh độ phủ đầy đủ', ' · Full coverage unverified');
      source.append(div('fact', e('span', label), e('span', explanation)));
      const coverage = dailySum && !fromMeasured ? number(reported.observed_days[metric], 0) + '/' + number(reported.elapsed_days, 0) +
        l(' ngày đến hiện tại · hôm nay chưa kết thúc', ' days to date · today is incomplete') : null;
      return {metric: definition, value, explanation, coverage};
    });
    const nextTotalsKey = JSON.stringify(entries);
    if (nextTotalsKey !== totalsKey) {
      const nextContent = energyTiles(ui, entries, {compact:true});
      content.replaceWith(nextContent);
      content = nextContent;
      totalsKey = nextTotalsKey;
    }
    const nextRatiosKey = JSON.stringify([language, reported.distribution, reported.allocation]);
    if (nextRatiosKey !== ratiosKey) {
      const reportedRatios = reportedEnergyRatios(ui, reported, prefs);
      ratios.replaceChildren(...(reportedRatios ? [reportedRatios] : []));
      ratios.hidden = !reportedRatios;
      ratiosKey = nextRatiosKey;
    }
    const hasRatios = !ratios.hidden;
    // Attributed blocks carry their own kWh/MWh unit. A detached kWh badge must
    // not imply that every independently scaled total is expressed in kWh.
    unit.hidden = hasRatios || !entries.some(({value}) => valid(value));
    // Keep independent totals accessible without pushing attributed charts below
    // several rows of duplicate metrics. With no attribution, totals stay primary.
    totals.classList.toggle('totals-primary', !hasRatios);
    const nextTile = metric && content.querySelector(`[data-metric="${metric}"]`);
    if (hasRatios && nextTile) prefs.totalsOpen = true;
    totals.open = !hasRatios || !!prefs.totalsOpen;
    if (metric || (active === totalsTitle && !hasRatios)) {
      (nextTile || (hasRatios ? totalsTitle : focusPeriod())).focus({preventScroll:true});
    } else if (ratioFocused && !ratios.contains(active)) {
      const nextView = ratios.querySelector(`[data-view="${active.dataset.view || prefs.energyView}"]`);
      (nextView || focusPeriod()).focus({preventScroll:true});
    }
  }
  for (const [key, label] of Object.entries(labels)) {
    const button = btn(label, () => draw(key), 'secondary');
    button.disabled = !hasPeriod(key);
    if (button.disabled) button.title = l('Chưa có số liệu cho kỳ này', 'No observations for this period');
    button.dataset.period = key; tabs.append(button);
  }
  draw(hasPeriod(prefs.period) ? prefs.period : Object.keys(labels).find(hasPeriod) || 'today');
  detail.append(coverage);
  const root = div('overview-energy energy-summary', tabs, heading, ratios, totals, detail);
  root.updatePeriods = (nextMeasured, nextNative) => {
    const focused = tabs.contains(document.activeElement) ? document.activeElement : null;
    periods = nextMeasured || {}; nativePeriods = nextNative || {};
    for (const button of tabs.children) {
      button.disabled = !hasPeriod(button.dataset.period);
      button.title = button.disabled ? l('Chưa có số liệu cho kỳ này', 'No observations for this period') : '';
    }
    // Retain the selected period even when a new receipt lacks its values.
    draw(prefs.period || 'today');
    if (focused?.disabled) focusPeriod().focus({preventScroll:true});
  };
  return root;
}
