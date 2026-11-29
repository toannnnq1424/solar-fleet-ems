import { date, l, language, number } from './i18n.js';
import { directoryStatusFilter } from './directory-status.js';
import { reportCalendarDay } from './energy-summary.js';
import { icon } from './icons.js';
import { plantMedia } from './plant-media.js';
import { stationDayBounds } from './station-power-panels.js';
import { plantDisplayStatus, statusView } from './account-connection-state.js';
import { singleInverterDay } from './inverter-energy.js';
import { lastVendorMeasurement, stationPowerReport, vendorMeasurementFresh, vendorReceiptFresh } from './vendor-freshness.js';
import { inverterSource, reportedSummary } from './vendor-report.js';
import { readingAccessRevoked } from './vendor-live-panel.js';
import { attachSystemReadingRefresh } from './topology-view.js';
import { wideTable } from './wide-table.js';

const stateOptions = () => [
  ['WORKING', l('Đang chạy', 'Running')],
  ['WAITING', l('Đang chờ', 'Waiting')],
  ['OFFLINE', l('Ngoại tuyến', 'Offline')],
  ['WARNING', l('Có cảnh báo', 'Alerts')],
  ['BUILDING', l('Đang xây dựng', 'Under construction')],
  ['REPORTED', l('Có dữ liệu hãng', 'Vendor data available')],
  ['UNKNOWN', l('Chưa có trạng thái', 'No operating status')],
];
const statusGlyphs = {WORKING: 'checkFilled', WAITING: 'clockFilled', OFFLINE: 'offlineFilled',
  WARNING: 'alertFilled', BUILDING: 'hardHatFilled', REPORTED: 'chartFilled', UNKNOWN: 'helpFilled'};
const connectionStates = () => new Map([
  ['online', [l('Trực tuyến', 'Online'), 'wifiFilled']],
  ['offline', [l('Ngoại tuyến', 'Offline'), 'offlineFilled']],
  ['partial', [l('Ngoại tuyến một phần', 'Partially offline'), 'networkFilled']],
  ['incomplete', [l('Chưa đủ dữ liệu', 'Incomplete'), 'helpFilled']],
]);
const confirmedConnection = new Map([
  ['ONLINE', 'online'], ['OFFLINE', 'offline'], ['PARTIAL_OFFLINE', 'partial'],
]);
const asNumber = value => Number.isFinite(value) && value >= 0 ? value : null;
const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value)
  ? Date.parse(value) : NaN;
const searchable = value => String(value ?? '').toLocaleLowerCase().normalize('NFD')
  .replace(/\p{M}/gu, '').replaceAll('đ', 'd');
const statusLabel = () => l('Tình trạng nhà máy', 'Plant status');
const vendorContext = capability => capability?.can_read === true && typeof capability.context === 'string' &&
  capability.context ? capability.context : null;
const alarmContext = site => vendorContext(site?.operations?.alerts);
const vendorScopeChanged = error => readingAccessRevoked(error) || [
  'vendor_read_context_changed', 'station_alarms_unavailable',
  'station_trend_unavailable', 'station_trend_timezone_unavailable',
].includes(error.code);
const plantNameId = siteId => 'fleet-plant-name-' + encodeURIComponent(siteId);
const expiryKey = rows => JSON.stringify(rows.map(({site, statusKey, today, inverterToday, total, year, pv, lastPv, capacity,
  equipment, connection, yield: specific}) =>
  [site.id, statusKey, today, inverterToday, total, year, pv, lastPv, capacity, equipment.length, connection, specific]));

export function assetDirectorySort(ui, columns, initial, onChange, defaultLabel) {
  const compareText = new Intl.Collator(language, {numeric: true, sensitivity: 'base'}).compare;
  const options = columns.filter(column => column.sortable !== false).flatMap(({id, label, sortLabel}) => [
    [id + ':ascending', (sortLabel || label) + l(' · Tăng dần', ' · Ascending')],
    [id + ':descending', (sortLabel || label) + l(' · Giảm dần', ' · Descending')],
  ]);
  if (defaultLabel) options.unshift(['', defaultLabel]);
  const control = ui.select(options, initial);
  control.classList.add('asset-sort-select');
  control.onchange = onChange;
  const current = () => control.value.split(':');
  return {
    control, compareText,
    get key() { return current()[0]; },
    get direction() { return current()[1]; },
    order(rows, valueOf, tieBreak) {
      const [key, direction] = current();
      if (!key) return rows;
      const sign = direction === 'descending' ? -1 : 1;
      return rows.map(row => ({row, value: valueOf(row, key)})).sort((a, b) => {
        if (a.value == null || b.value == null) {
          if (a.value != b.value) return a.value == null ? 1 : -1;
          return tieBreak(a.row, b.row);
        }
        const comparison = typeof a.value === 'number' ? a.value - b.value : compareText(a.value, b.value);
        return sign * comparison || tieBreak(a.row, b.row);
      }).map(({row}) => row);
    },
    header(cell, {id, label, numeric, sortable, sortHelp}) {
      if (sortable === false) return;
      const [key, direction] = current();
      let button = cell.querySelector('.asset-sort-button');
      if (!button) {
        button = ui.e('button', '', 'asset-sort-button');
        button.type = 'button';
        button.setAttribute('aria-label', label);
        button.dataset.assetSort = id;
        if (sortHelp) button.title = sortHelp;
        const arrow = icon('chevronDown');
        arrow.setAttribute('aria-hidden', 'true');
        button.append(arrow);
        button.onclick = () => {
          const [active, order] = current();
          const descending = active === id ? order === 'ascending' : numeric;
          control.value = id + (descending ? ':descending' : ':ascending');
          onChange();
        };
        cell.setAttribute('aria-label', label);
        cell.replaceChildren(ui.div('asset-sort-heading', ui.e('span', label), button));
      }
      if (key === id) cell.setAttribute('aria-sort', direction);
      else cell.removeAttribute('aria-sort');
      return button;
    },
  };
}

function readings(site, now) {
  const report = site.vendor_report;
  const power = stationPowerReport(report, site.vendor_power_report, 'pv_w', now);
  const declared = asNumber(site.capacity_kwp) !== null;
  const current = vendorReceiptFresh(report, now);
  const capacity = declared ? site.capacity_kwp : asNumber(site.display_metadata?.capacity_kwp) ??
    (current ? asNumber(report.pv_capacity_kw) : null);
  const calendar = current ? reportCalendarDay(report) : null;
  const bounds = stationDayBounds(calendar, report?.source_timezone);
  const day = bounds && (now < bounds[0] || now >= bounds[1]) ? null : calendar;
  const daily = day && report.periods?.today;
  const annual = day && report.periods?.year;
  const today = daily && daily.start_date === day && daily.end_date === day ? asNumber(daily.generation_kwh) : null;
  const year = annual && annual.start_date === day.slice(0, 4) + '-01-01' && annual.end_date === day
    ? asNumber(annual.generation_kwh) : null;
  const total = current && vendorReceiptFresh(report.lifetime_generation, now)
    ? asNumber(report.lifetime_generation.generation_kwh) : null;
  const pv = vendorMeasurementFresh(power, now) ? asNumber(power.power?.pv_w) : null;
  const inverterToday = asNumber(singleInverterDay(site.inverter_energy, now)?.generation_kwh);
  return {today, inverterToday, total, year, pv, power, capacity, declared,
    yield: today !== null && capacity > 0 ? asNumber(today / capacity) : null};
}

export function fleetPlantDirectory(ui, fleet, incidents, {openPlant, addPlant, readFleet}) {
  const {state, e, div, input, select, field, btn, badge, table, api} = ui;
  const prefs = state.fleetDirectory ||= {sort: 'name', direction: 'ascending', size: 15, page: 0, view: 'table'};
  const connections = connectionStates();
  const dayFormat = new Intl.DateTimeFormat(undefined, {dateStyle: 'short', timeZone: 'UTC'});
  const percentFormat = new Intl.NumberFormat(undefined, {style: 'percent', maximumFractionDigits: 1});
  const trendSources = new Map([
    ['VENDOR_REPORTED', l('Công suất do hãng báo cáo', 'Vendor-reported power')],
    ['STORED_TELEMETRY', l('Số đo công suất đã lưu', 'Stored power readings')],
    ['VENDOR_TREND', l('Xu hướng từ hãng', 'Vendor trend')],
  ]);
  const alarmScopes = new Map([
    ['current', {label: l('Hiện tại · hãng', 'Current · vendor')}],
    ['opened_last_31_days', {label: l('Mở trong 31 ngày', 'Opened in last 31 days')}],
    ['inverter_current', {label: l('Biến tần · hiện tại', 'Inverter · current'), inverter: true}],
    ['inverter_opened_last_31_days', {label: l('Biến tần · mở 31 ngày', 'Inverter · opened in last 31 days'), inverter: true}],
  ]);
  const session = state.me, epoch = state.epoch;
  const alerted = new Set(incidents.map(row => row.site_id));
  let source = fleet, matches = [], lastSnapshot = '';
  let plants = indexPlants(fleet);
  let trendScope = '', visibleTrendIds = [], trends = new Map(), trendTimer, trendRevision = 0;
  const vendorTrends = new Map();
  const vendorAlarms = new Map();
  const vendorRequests = new Set();
  const autoAttempts = {trend: new Map(), alerts: new Map()};
  const autoReading = new Set();
  const autoRetries = {trend: new Map(), alerts: new Map()};
  let trendFailed = false, trendRefreshing = false;
  const root = div('card workspace-list fleet-directory-section');
  const listing = div('fleet-directory-results');
  listing.id = 'fleet-plant-results';
  listing.addEventListener('focusin', event => {
    const target = event.target;
    const cell = target.closest('.fleet-table :is(th,td)');
    if (cell && cell.cellIndex > 0 && cell.dataset.fleetColumn !== 'actions') {
      target.scrollIntoView({block: 'nearest', inline: 'nearest'});
    }
  });
  const range = e('span', '', 'small muted');
  range.setAttribute('role', 'status');
  const search = input('search', prefs.search || '');
  search.placeholder = l('Nhà máy, thiết bị hoặc SN', 'Plant, equipment, or serial');
  const address = input('search', prefs.address || '');
  address.placeholder = l('Địa chỉ nhà máy', 'Plant address');
  const account = input('search', prefs.account || '');
  account.placeholder = l('Tên hoặc nhãn tài khoản', 'Account name or label');
  const vendor = select([]);
  const connectionFilter = select([['', l('Mọi kết nối', 'Any connection')],
    ...[...connections].map(([state, [label]]) => [state, label])], prefs.connection || '');
  const view = select([['table', l('Danh sách', 'List')], ['cards', l('Thẻ', 'Cards')]], prefs.view);
  const pageSize = select([15, 30, 50].map(size => [String(size), number(size, 0) + l(' / trang', ' / page')]), String(prefs.size));
  const metric = value => value === null ? '—' : number(value, 2);
  const absent = (vi, en) => e('small', l(vi, en), 'muted fleet-missing-reading');
  const todayEnergy = row => {
    if (row.today !== null) return metric(row.today);
    if (row.inverterToday === null) return absent('Chưa có số ngày', 'No daily reading');
    return div('fleet-reading-context', e('span', metric(row.inverterToday)), absent('Biến tần', 'Inverter'));
  };
  const lifetimeEnergy = row => {
    if (row.total !== null) return metric(row.total);
    if (row.year !== null) return e('small', l('Từ đầu năm ', 'Year to date ') + metric(row.year), 'muted fleet-reading-context');
    return absent('Chưa có tích lũy', 'No lifetime reading');
  };
  const currentPower = row => {
    if (row.pv !== null) {
      const value = metric(row.pv / 1000);
      return row.power?.power_origin === 'INVERTER_TREND' ? div('fleet-reading-context', e('span', value),
        e('small', l('Mẫu biểu đồ · ', 'Chart sample · ') + date(row.power.source_timestamp), 'muted')) : value;
    }
    if (row.lastPv) {
      const label = row.lastPv.fromTrend ? l('Mẫu biểu đồ', 'Chart sample') : l('Số gần nhất', 'Last reading');
      return div('fleet-reading-context', e('span', metric(row.lastPv.value / 1000)),
        e('small', label + ' · ' + date(row.lastPv.timestamp), 'muted'));
    }
    return asNumber(row.power?.power?.pv_w) === null
      ? absent('Chưa có số PV', 'No PV reading') : absent('Chưa có số PV mới', 'No recent PV reading');
  };
  const columns = [
    {key: 'name', label: l('Nhà máy', 'Plant'), cell: identity},
    {key: 'status', label: l('Tình trạng', 'Status'), cell: statusBadge},
    {key: 'connection', label: l('Kết nối', 'Connection'), cell: connectionBadge},
    {key: 'alerts', label: l('Cảnh báo', 'Alerts'), numeric: true, cell: alertCount,
      sortHelp: l('Sắp xếp theo số cảnh báo SolarOne', 'Sort by the SolarOne alert count')},
    {key: 'trend', label: l('Phát điện trong ngày', 'Intraday production'), sortable: false,
      cell: row => productionTrend(row.site.id)},
    {key: 'today', label: l('Sản lượng hôm nay (kWh)', 'Generated today (kWh)'), numeric: true, cell: todayEnergy},
    {key: 'total', label: l('Tích lũy (kWh)', 'Lifetime energy (kWh)'), numeric: true, cell: lifetimeEnergy},
    {key: 'yield', label: l('Sản lượng riêng (kWh/kWp)', 'Specific yield (kWh/kWp)'), numeric: true, cell: row => metric(row.yield)},
    {key: 'vendor', label: l('Hãng / Tài khoản', 'Vendor / Account'), sortLabel: l('Hãng', 'Vendor'),
      sortHelp: l('Sắp xếp theo hãng', 'Sort by vendor'), cell: vendorAccount},
    {key: 'deviceCount', label: l('Số thiết bị', 'Equipment count'), numeric: true, cell: row => number(row.deviceCount, 0)},
    {key: 'capacity', label: l('Công suất lắp đặt (kWp)', 'Installed capacity (kWp)'), numeric: true, cell: row => metric(row.capacity)},
    {key: 'pv', label: l('Công suất PV (kW)', 'PV power (kW)'), numeric: true, cell: currentPower},
    {key: 'actions', label: l('Thao tác', 'Actions'), sortable: false, cell: row => controls(row, true)},
  ].map(column => ({...column, id: column.key}));
  const ordering = assetDirectorySort(ui, columns, prefs.sort + ':' + prefs.direction, () => {
    prefs.sort = ordering.key; prefs.direction = ordering.direction; prefs.page = 0;
    draw();
  });
  const statuses = new Map(stateOptions());
  const filter = directoryStatusFilter(ui, {
    label: statusLabel(), states: [...statuses], initial: prefs.status, glyphs: statusGlyphs,
    statusOf: row => row.statusKey, onChange: () => { prefs.status = filter.selected; prefs.page = 0; draw(); },
  });
  const more = e('details', '', 'fleet-list-filters');
  const toggle = e('summary', '', 'secondary');
  const filterCaption = e('span', l('Bộ lọc', 'Filters'));
  toggle.append(icon('filter'), filterCaption);
  function clearFilters() {
    search.value = address.value = account.value = vendor.value = '';
    connectionFilter.value = '';
    filter.reset(); setFilters(); search.focus();
  }
  const clear = () => btn(l('Xóa bộ lọc', 'Clear filters'), clearFilters, 'secondary');
  more.append(toggle, div('fleet-filter-options',
    field(l('Địa chỉ', 'Address'), address), field(l('Tài khoản hãng', 'Vendor account'), account),
    field(l('Hãng', 'Vendor'), vendor), field(l('Kết nối nhà máy', 'Plant connection'), connectionFilter), clear()));
  more.onkeydown = event => {
    if (event.key !== 'Escape' || !more.open) return;
    event.stopPropagation(); more.open = false; toggle.focus();
  };
  const previous = pageButton(l('Trang trước', 'Previous page'), 'chevronLeft', -1);
  const next = pageButton(l('Trang sau', 'Next page'), 'chevronRight', 1);
  const activePage = e('span', '', 'fleet-page-number');
  const toolbar = div('fleet-list-toolbar', field(l('Tìm nhà máy', 'Find a plant'), search), more);
  const scrollHelp = e('small', l('Vuốt ngang để xem thêm cột', 'Scroll sideways to see more columns'),
    'muted fleet-list-scroll-hint');
  scrollHelp.id = 'fleet-table-scroll-help';
  const trendMessage = e('span', l('Không tải được dữ liệu phát điện trong ngày.', 'Intraday production could not load.'), 'muted');
  trendMessage.setAttribute('role', 'status');
  const retryTrends = btn(l('Thử lại', 'Retry'), () => {
    (listing.querySelector('.fleet-table') || view).focus({preventScroll: true});
    scheduleTrends();
  }, 'secondary');
  const trendError = div('row', trendMessage, retryTrends);
  trendError.hidden = true;
  const footer = div('fleet-list-footer', range, div('fleet-list-pagination', previous, activePage, next,
    field(l('Số dòng mỗi trang', 'Rows per page'), pageSize)));
  const title = e('h2', l('Danh sách nhà máy', 'Plant list'));
  root.setAttribute('aria-label', title.textContent);
  root.dataset.fleetDirectoryLive = '';
  root.append(div('fleet-list-heading', title,
    addPlant ? plantButton(l('+ Thêm nhà máy', '+ Add plant'), 'plus', addPlant, 'primary fleet-list-add') : null), toolbar,
    div('fleet-list-facets', filter.root,
    div('fleet-list-display', field(l('Sắp xếp', 'Sort plants'), ordering.control), field(l('Cách xem', 'View'), view))),
  scrollHelp, listing, trendError, footer);

  function pageButton(label, glyph, delta) {
    const node = e('button', '', 'secondary icon-button');
    node.type = 'button'; node.setAttribute('aria-label', label); node.title = label;
    node.append(icon(glyph));
    node.onclick = () => {
      prefs.page += delta; draw();
      if (node.disabled) (delta < 0 ? next : previous).focus();
    };
    return node;
  }
  function setFilters() {
    Object.assign(prefs, {search: search.value, address: address.value, account: account.value,
      vendor: vendor.value, connection: connectionFilter.value, status: filter.selected, page: 0});
    draw();
  }
  search.oninput = address.oninput = account.oninput = vendor.onchange = connectionFilter.onchange = setFilters;
  search.onkeydown = event => {
    if (event.key === 'Enter' && !event.isComposing && matches.length === 1) {
      event.preventDefault(); openPlant(matches[0].site.id);
    }
  };
  pageSize.onchange = () => { prefs.size = Number(pageSize.value); prefs.page = 0; draw(); };
  view.onchange = () => { prefs.view = view.value; draw(); };

  function visibleReadings(site, now = Date.now()) {
    const values = readings(site, now);
    const direct = vendorTrends.get(site.id)?.series || trends.get(site.id)?.series;
    const day = direct?.day;
    if (values.pv === null) {
      const measured = lastVendorMeasurement(values.power, now);
      const last = asNumber(values.power?.power?.pv_w);
      if (measured && last !== null) values.lastPv = {
        value:last, timestamp:measured, fromTrend:values.power?.power_origin === 'INVERTER_TREND',
      };
      if (['VENDOR_TREND', 'VENDOR_REPORTED'].includes(direct?.source) && direct.unit === 'W'
          && direct.metric === 'pv_w' && trendExpiresAt(direct) > now) {
        const point = direct.points?.findLast(p => asNumber(p.value) !== null && instant(p.timestamp) <= now);
        if (point && (!measured || instant(point.timestamp) > instant(measured)))
          values.lastPv = {...point, fromTrend:true};
      }
    }
    if (instant(direct?.daily_generation_valid_until) > now && trendExpiresAt(direct) > now) {
      const vendorDaily = asNumber(direct.daily_generation_kwh);
      const reportDay = reportCalendarDay(site.vendor_report || {});
      if (vendorDaily !== null && (values.today === null || day !== reportDay)) {
        values.today = vendorDaily;
        values.yield = values.capacity > 0 ? vendorDaily / values.capacity : null;
      }
    }
    return values;
  }
  function indexPlants(fleet) {
    const bySite = new Map();
    for (const device of fleet.devices) {
      if (!bySite.has(device.site_id)) bySite.set(device.site_id, []);
      bySite.get(device.site_id).push(device);
    }
    return fleet.sites.map(site => {
      const equipment = bySite.get(site.id) || [];
      const location = site.address || site.display_metadata?.address || '';
      const name = site.name || site.id, vendor = site.vendor?.trim() || '', account = site.account_label || '';
      let searchText;
      return {site, equipment, deviceCount: equipment.length, location, name, vendor, account,
        searchAddress: searchable(location), searchAccount: searchable(account),
        matchesSearch: term => {
          searchText ??= searchable([name, location, site.customer, site.vendor_id, vendor, account,
            ...equipment.flatMap(device => [device.name, device.identity?.serial, device.vendor_id])].filter(Boolean).join(' '));
          return searchText.includes(term);
        }};
    });
  }
  function snapshot() {
    const now = Date.now();
    return plants.map(plant => {
      const {site, equipment} = plant, report = site.vendor_report;
      const status = plantDisplayStatus({alert_count: alerted.has(site.id) ? 1 : 0,
        operating_status: report?.operating_status || site.operating_status}, now);
      const values = visibleReadings(site, now);
      const hasData = values.today !== null || values.total !== null || values.pv !== null ||
        equipment.some(device => device.collection_receipt?.has_values === true && vendorReceiptFresh(device.collection_receipt, now));
      const statusKey = statuses.has(status.state) ? status.state : hasData ? 'REPORTED' : 'UNKNOWN';
      const connectionInfo = site.operations?.connection;
      const connection = instant(connectionInfo?.valid_until) > now
        ? confirmedConnection.get(connectionInfo.state) || 'incomplete' : 'incomplete';
      const count = site.operations?.alerts?.count;
      const alerts = Number.isSafeInteger(count) && count >= 0 ? count : null;
      return {...plant, status, statusKey, connection, alerts, ...values};
    });
  }
  const trendExpiresAt = series => stationDayBounds(series?.day, series?.timezone)?.[1] ?? null;
  const currentDirectory = () => root.isConnected && !root.hidden && state.me === session && state.epoch === epoch;
  const currentPlant = siteId => currentDirectory() && visibleTrendIds.includes(siteId);
  const alertFor = siteId => alertCount(matches.find(row => row.site.id === siteId));
  function updateVendorCells(siteId) {
    updateTrendCells(siteId);
    updateSignalCells('alerts', alertFor, siteId);
  }
  function signalFocus(node, key) {
    node.dataset.fleetRowAction = key;
    if (!node.matches('button')) node.setAttribute('tabindex', '-1');
    return node;
  }
  function vendorAction(label, key, siteId, action) {
    const button = signalFocus(e('button', label, 'link fleet-trend-read'), key);
    button.type = 'button';
    button.setAttribute('aria-describedby', plantNameId(siteId));
    if (vendorRequests.has(siteId)) button.setAttribute('aria-disabled', 'true');
    button.onclick = action;
    return button;
  }
  function signalStatus(key, label) {
    const message = signalFocus(e('small', label, 'muted'), key);
    message.setAttribute('role', 'status');
    return message;
  }
  function updateTrendCells(onlySiteId) {
    trendError.hidden = !trendFailed;
    updateSignalCells('trend', productionTrend, onlySiteId);
    const rows = new Map(matches.map(row => [row.site.id, row]));
    for (const cell of listing.querySelectorAll('td[data-fleet-column="today"], td[data-fleet-column="yield"], td[data-fleet-column="pv"]')) {
      const siteId = cell.closest('[data-fleet-plant]').dataset.fleetPlant;
      if (onlySiteId && onlySiteId !== siteId) continue;
      const row = rows.get(siteId);
      if (!row) continue;
      const values = {...visibleReadings(row.site), site:row.site};
      const column = cell.dataset.fleetColumn;
      cell.replaceChildren(column === 'today' ? todayEnergy(values) : column === 'pv' ? currentPower(values) : metric(values.yield));
    }
  }
  function updateSignalCells(key, render, onlySiteId) {
    for (const cell of listing.querySelectorAll(`td[data-fleet-column="${key}"], [data-fleet-column="${key}"] > dd`)) {
      const siteId = cell.closest('[data-fleet-plant]').dataset.fleetPlant;
      if (onlySiteId && siteId !== onlySiteId) continue;
      const hadFocus = cell.contains(document.activeElement);
      cell.replaceChildren(render(siteId));
      if (hadFocus) cell.querySelector('[data-fleet-row-action="' + key + '"]')?.focus({preventScroll: true});
    }
  }
  const autoAlarmWindow = site => site?.operations?.alerts?.default_window;
  function autoSignal(siteId, kind) {
    const site = source.sites.find(row => row.id === siteId);
    if (kind === 'trend') {
      const trend = trends.get(siteId);
      if (trend?.series?.auto_read !== true || trend.series.state === 'AVAILABLE' ||
          !vendorContext(trend.series) || !(trend.expiresAt > Date.now()) || vendorTrends.has(siteId)) return null;
      const key = JSON.stringify([trend.series.context, trend.series.day]);
      return autoAttempts.trend.get(siteId) !== key ? {siteId, key} : null;
    }
    const alarm = site?.operations?.alerts;
    const window = autoAlarmWindow(site);
    if (alarm?.auto_read !== true || !alarmContext(site) ||
        (alarm.calendar_window && !window) || vendorAlarmReceipt(site)) return null;
    const key = JSON.stringify([alarm.context, window?.start_day, window?.end_day]);
    return autoAttempts.alerts.get(siteId) !== key ? {siteId, key, window} : null;
  }
  async function loadVisibleVendorSignals(kind) {
    if (autoReading.has(kind)) return;
    autoReading.add(kind);
    try {
      while (currentDirectory() && !document.hidden) {
        let job;
        for (const siteId of visibleTrendIds) {
          if (vendorRequests.has(siteId)) continue;
          job = autoSignal(siteId, kind);
          if (job) break;
        }
        if (!job) return;
        const {siteId, key, window} = job;
        autoAttempts[kind].set(siteId, key);
        if (kind === 'trend') await readVendorTrend(siteId, true);
        else await readVendorAlarms(siteId, window, true);
        void loadVisibleVendorSignals(kind === 'trend' ? 'alerts' : 'trend');
      }
    } finally {
      autoReading.delete(kind);
    }
  }
  function retryAutomaticRead(kind, siteId, error) {
    const {code, retryAfterSeconds} = error;
    const delay = code === 'station_history_read_busy' ? 2500 :
      code === 'local_rate_budget_exhausted' ? 1000 * (Math.max(5, retryAfterSeconds ?? 61) + 1) :
      code === 'station_history_read_cooldown' && retryAfterSeconds ? 1000 * (retryAfterSeconds + 1) : 0;
    const key = autoAttempts[kind].get(siteId);
    if (!delay || key === undefined || autoRetries[kind].get(siteId) === key) return false;
    autoRetries[kind].set(siteId, key);
    setTimeout(() => {
      if (!currentPlant(siteId) || autoAttempts[kind].get(siteId) !== key) return;
      autoAttempts[kind].delete(siteId);
      (kind === 'trend' ? vendorTrends : vendorAlarms).delete(siteId);
      void loadVisibleVendorSignals(kind);
    }, delay);
    return true;
  }
  function scheduleTrends() {
    clearTimeout(trendTimer);
    const revision = ++trendRevision;
    if (trendFailed) {
      trendFailed = false;
      updateTrendCells();
    }
    trendRefreshing = visibleTrendIds.length > 0;
    if (!trendRefreshing) return;
    const ids = visibleTrendIds;
    const current = () => revision === trendRevision && currentDirectory();
    trendTimer = setTimeout(async () => {
      if (!current() || document.hidden) return;
      const query = new URLSearchParams(ids.map(id => ['site_id', id]));
      try {
        const result = await api('/fleet/overview-trends?' + query);
        if (!current()) return;
        trends = new Map(ids.map(id => {
          const series = result?.trends?.[id] ?? null;
          const read = vendorTrends.get(id);
          if (read && (vendorContext(series) !== read.context || series.day !== read.day ||
              series.timezone !== read.timezone)) {
            vendorTrends.delete(id);
          }
          const expiresAt = trendExpiresAt(series);
          return [id, expiresAt !== null && expiresAt <= Date.now()
            ? {series: null, expiresAt: null} : {series, expiresAt}];
        }));
      } catch {
        if (!current()) return;
        trends.clear();
        vendorTrends.clear();
        trendFailed = true;
      }
      trendRefreshing = false;
      updateTrendCells();
      void loadVisibleVendorSignals('trend');
      void loadVisibleVendorSignals('alerts');
    }, 160);
  }
  async function readVendorTrend(siteId, reuse = false) {
    const local = trends.get(siteId);
    const context = vendorContext(local?.series);
    if (!currentPlant(siteId) || !context || !(local.expiresAt > Date.now()) ||
        vendorRequests.has(siteId) || vendorTrends.get(siteId)?.blocked) return;
    const pending = {pending: true, context, day: local.series.day, timezone: local.series.timezone};
    vendorRequests.add(siteId);
    vendorTrends.set(siteId, pending);
    updateVendorCells(siteId);
    let next;
    try {
      const series = await api('/fleet/overview-trends/' + encodeURIComponent(siteId) + '/read', reuse ? {reuse} : {});
      if (series?.source === 'VENDOR_TREND' && series.context === context && series.day === pending.day &&
          series.timezone === pending.timezone && ['AVAILABLE', 'UNAVAILABLE'].includes(series.state)) next = {series};
    } catch (error) {
      if (vendorScopeChanged(error)) next = {blocked: true};
      else if (error.code) next = {failed: true, error: error.message,
        retrying: reuse && retryAutomaticRead('trend', siteId, error)};
    }
    vendorRequests.delete(siteId);
    if (vendorTrends.get(siteId) === pending) {
      if (currentPlant(siteId) && local.expiresAt > Date.now()) {
        vendorTrends.set(siteId, {...pending, ...(next || {failed: true}), pending: false, waitingForRefresh: trendRefreshing});
      } else vendorTrends.delete(siteId);
    }
    if (currentPlant(siteId)) updateVendorCells(siteId);
  }
  function plantButton(label, glyph, action, css) {
    const node = btn('', action, css);
    const leadingPlus = label.startsWith('+ ');
    node.append(icon(glyph), e('span', leadingPlus ? label.slice(2) : label));
    if (leadingPlus) node.setAttribute('aria-label', label);
    return node;
  }
  function controls(row, compact = false) {
    return div('row fleet-list-row-actions', ...[
      ['devices', 'device', l('Thiết bị', 'Equipment')],
      ['alarms', 'bell', l('Báo động', 'Alarms')],
      ['control', 'control', l('Điều khiển', 'Control')],
    ].map(([tab, glyph, label]) => {
      const action = btn('', () => openPlant(row.site.id, tab), 'link fleet-row-action');
      action.dataset.fleetRowAction = tab;
      action.append(icon(glyph));
      if (compact) {
        action.classList.add('icon-button');
        action.title = label;
        action.setAttribute('aria-label', label);
      } else {
        action.append(e('span', label));
      }
      return action;
    }));
  }
  function identity(row) {
    const node = btn(row.name, () => openPlant(row.site.id), 'link fleet-plant-open');
    node.id = plantNameId(row.site.id);
    node.dataset.fleetRowAction = 'overview';
    node.title = row.name;
    const addressLabel = row.location ? e('small', row.location, 'muted fleet-list-address') : null;
    if (addressLabel) addressLabel.title = row.location;
    const capacity = row.capacity === null ? null : e('small', number(row.capacity, 2) + ' kWp', 'muted');
    if (capacity) {
      capacity.classList.add('fleet-capacity');
      capacity.prepend(icon('bolt'));
      capacity.title = row.declared ? l('Công suất đã khai báo', 'Declared PV capacity')
        : l('Công suất PV do hãng báo cáo', 'Vendor-reported PV capacity');
    }
    return div('fleet-list-identity', plantMedia(ui, row.site, true, {variant:'fleet'}),
      div('fleet-list-copy', node, addressLabel, capacity));
  }
  function vendorAccount(row) {
    const label = row.account ? e('small', row.account, 'muted fleet-account-label') : null;
    if (label) label.title = row.account;
    return div('fleet-list-copy', e('strong', row.vendor || '—'), label);
  }
  function connectionBadge(row) {
    const [label, glyph] = connections.get(row.connection) || connections.get('incomplete');
    const css = 'fleet-status-chip fleet-connection-chip';
    const node = row.connection === 'partial'
      ? plantButton(label, glyph, () => openPlant(row.site.id, 'devices'), 'link badge ' + css)
      : badge(label, css);
    node.dataset.fleetConnection = row.connection || 'incomplete';
    if (row.connection === 'partial') {
      node.dataset.fleetRowAction = 'connection';
      node.title = l('Xem thiết bị của nhà máy', 'View plant equipment');
      node.setAttribute('aria-label', label + ' · ' + node.title);
    } else {
      node.prepend(icon(glyph));
    }
    return node;
  }
  function vendorAlarmReceipt(site) {
    const cached = site.operations?.alerts?.cached_read;
    const read = vendorAlarms.get(site.id) || (cached ? {result: cached, context: cached.context} : null);
    if (!read || read.context !== alarmContext(site)) return null;
    if (read.result && !(instant(read.result.valid_until) > Date.now())) return null;
    return read;
  }
  function chooseAlarmWindow(site, name) {
    const siteId = site.id, context = alarmContext(site);
    if (!currentPlant(siteId) || !context || vendorRequests.has(siteId)) return;
    const form = e('form', '', 'form');
    const start = input('date'), end = input('date');
    start.required = end.required = true;
    start.autofocus = true;
    const error = e('div', '', 'error');
    error.setAttribute('role', 'alert');
    const submit = e('button', l('Đọc cảnh báo', 'Read alerts'), 'primary');
    submit.type = 'submit';
    form.append(
      e('p', name, 'strong'),
      e('p', l('Chọn tối đa 31 ngày theo lịch của SEMS+ để đếm cảnh báo còn mở trên các biến tần.',
        'Select up to 31 SEMS+ calendar days to count alerts still open on the inverters.'), 'muted'),
      field(l('Từ ngày', 'Start date'), start),
      field(l('Đến ngày', 'End date'), end),
      error,
      div('form-actions', btn(l('Hủy', 'Cancel'), ui.closeDialog, 'dialog-cancel'), submit),
    );
    form.onsubmit = event => {
      event.preventDefault();
      const days = (end.valueAsNumber - start.valueAsNumber) / 86400000;
      if (!Number.isInteger(days) || days < 0 || days > 30 ||
          start.value.length !== 10 || end.value.length !== 10) {
        error.textContent = l('Chọn khoảng từ 1 đến 31 ngày theo thứ tự.', 'Select an ordered range of 1 to 31 days.');
        end.focus();
        return;
      }
      const current = source.sites.find(row => row.id === siteId);
      ui.closeDialog();
      if (current?.operations?.alerts?.calendar_window === true && alarmContext(current) === context) {
        void readVendorAlarms(siteId, {start_day: start.value, end_day: end.value});
      }
    };
    ui.showDialog(l('Kỳ cảnh báo SEMS+', 'SEMS+ alarm period'), form);
  }
  async function readVendorAlarms(siteId, window, reuse = false) {
    const context = alarmContext(source.sites.find(site => site.id === siteId));
    if (!currentPlant(siteId) || !context || vendorRequests.has(siteId) || vendorAlarms.get(siteId)?.blocked) return;
    const pending = {pending: true, context};
    vendorRequests.add(siteId);
    vendorAlarms.set(siteId, pending);
    updateVendorCells(siteId);
    let next;
    try {
      const body = {...(window ? {window} : {}), ...(reuse ? {reuse} : {})};
      const result = await api('/fleet/overview-alarms/' + encodeURIComponent(siteId) + '/read', body);
      const scope = alarmScopes.get(result?.coverage);
      const validCoverage = window
        ? result?.coverage === 'inverter_calendar_window' && [1, 2].includes(result.inverter_count) &&
          result.window?.start_day === window.start_day && result.window?.end_day === window.end_day
        : scope && result.window == null && (scope.inverter ? result.inverter_count === 1 : result.inverter_count == null);
      if (result?.source === 'VENDOR_ALARMS' && result.context === context && validCoverage &&
          instant(result.valid_until) > Date.now() &&
          Number.isSafeInteger(result.count) && result.count >= 0) next = {result, context};
    } catch (error) {
      if (vendorScopeChanged(error)) next = {blocked: true, context};
      else if (error.code) next = {failed: error.code !== 'station_history_read_cooldown',
        cooldown: error.code === 'station_history_read_cooldown', error: error.message, context,
        retrying: reuse && retryAutomaticRead('alerts', siteId, error)};
    }
    vendorRequests.delete(siteId);
    if (vendorAlarms.get(siteId) === pending) {
      if (currentPlant(siteId) && alarmContext(source.sites.find(site => site.id === siteId)) === context) {
        vendorAlarms.set(siteId, next || {failed: true, context});
      } else vendorAlarms.delete(siteId);
    }
    if (currentPlant(siteId)) updateVendorCells(siteId);
  }
  function alertCount(row) {
    if (!row) return e('span');
    const siteId = row.site.id, read = vendorAlarmReceipt(row.site);
    const baseline = localAlertCount(row);
    if (!alarmContext(row.site)) return signalFocus(baseline, 'alerts');
    const recorded = row.alerts === null ? null : div('fleet-alert-local', baseline, e('small', 'SolarOne', 'muted'));
    if (read?.result) {
      const {count, coverage, window, inverter_count: inverters} = read.result;
      const scope = window
        ? (inverters === 1 ? l('Còn mở · {0} biến tần', 'Still open · {0} inverter')
          : l('Còn mở · {0} biến tần', 'Still open · {0} inverters')).replace('{0}', number(inverters, 0)) + ' · ' +
          dayFormat.formatRange(new Date(window.start_day), new Date(window.end_day))
        : alarmScopes.get(coverage).label;
      const value = signalFocus(plantButton(number(count, 0), 'bellFilled', () => openPlant(siteId, 'alarms'),
        'link badge fleet-status-chip fleet-alert-result'), 'alerts');
      value.setAttribute('aria-label', l('Xem báo động của nhà máy', 'View plant alarms') + ' · ' + number(count, 0) +
        ' · ' + scope);
      value.setAttribute('aria-describedby', plantNameId(siteId));
      value.toggleAttribute('data-fleet-open-alerts', count > 0);
      return div('fleet-trend-content fleet-alert-content', recorded, value, e('small', scope, 'muted'));
    }
    if (read?.pending || read?.retrying || read?.blocked) return div('fleet-trend-content fleet-alert-content', recorded,
      signalStatus('alerts', read.pending ? l('Đang tải từ hãng…', 'Loading from vendor…')
        : read.retrying ? l('Đang chờ lượt đọc tiếp…', 'Waiting for the next read…')
        : l('Chưa thể kiểm tra cảnh báo hãng', 'Vendor alarm check unavailable')));
    const capability = row.site.operations?.alerts;
    const calendar = capability?.calendar_window === true;
    if (capability?.auto_read === true && !read && autoSignal(siteId, 'alerts')) {
      return div('fleet-trend-content fleet-alert-content', recorded,
        signalStatus('alerts', l('Đang chờ dữ liệu hãng…', 'Waiting for vendor data…')));
    }
    const label = calendar ? l('Chọn kỳ cảnh báo', 'Choose alarm period')
      : read?.failed ? l('Thử lại cảnh báo hãng', 'Retry vendor alerts') : l('Kiểm tra hãng', 'Check vendor');
    const action = vendorAction(label, 'alerts', siteId, calendar
      ? () => chooseAlarmWindow(row.site, row.name) : () => readVendorAlarms(siteId));
    const error = read?.cooldown ? e('small', l('Đọc lại sau 5 phút.', 'Wait 5 minutes before retrying.'), 'muted')
      : read?.failed ? e('small', read.error || l('Chưa lấy được cảnh báo', 'Alarm read failed'), 'muted') : null;
    if (error) error.setAttribute('role', 'status');
    return div('fleet-trend-content fleet-alert-content', recorded, error, action);
  }
  function localAlertCount(row) {
    if (row.alerts == null) return e('small', l('Chưa có dữ liệu', 'Unavailable'), 'muted');
    const node = badge(number(row.alerts, 0), 'fleet-status-chip');
    node.title = row.alerts === 0 ? l('Không có cảnh báo đang mở', 'No open alerts')
      : l('Cảnh báo đang mở đã ghi nhận', 'Recorded open alerts');
    node.toggleAttribute('data-fleet-open-alerts', row.alerts > 0);
    node.prepend(icon('bellFilled'));
    return node;
  }
  function productionTrend(siteId) {
    const local = trends.get(siteId)?.series;
    const read = vendorTrends.get(siteId);
    if (read?.retrying) return signalStatus('trend', l('Đang chờ lượt đọc tiếp…', 'Waiting for the next read…'));
    if (read?.pending || (read?.waitingForRefresh && trendRefreshing)) {
      return signalStatus('trend', l('Đang tải từ hãng…', 'Loading from vendor…'));
    }
    const series = read?.series?.state === 'AVAILABLE' ? read.series : local;
    const sourceLabel = trendSources.get(series?.source);
    const inverterCount = series?.inverter_count;
    const aggregationLabel = series?.aggregation === 'inverter_production' && Number.isInteger(inverterCount)
      && inverterCount >= 1 && inverterCount <= 4
      ? l('Tổng công suất PV theo ' + number(inverterCount, 0) + ' biến tần',
        'PV power from ' + number(inverterCount, 0) + (inverterCount === 1 ? ' inverter' : ' inverters')) : '';
    const relative = series?.metric === 'pv_relative' && series?.unit === '%';
    const absolute = series?.metric === 'pv_w' && series?.unit === 'W';
    const points = series?.state === 'AVAILABLE' && sourceLabel && (absolute || relative)
      && Array.isArray(series.points) ? series.points.map(point => ({
        time: instant(point?.timestamp),
        value: relative && point?.value > 100 ? null : asNumber(point?.value),
      })).filter(point => Number.isFinite(point.time)) : [];
    const readings = points.filter(point => point.value !== null);
    if (!readings.length) {
      if (read?.blocked) return signalStatus('trend', l('Chưa thể tải xu hướng hãng', 'Vendor trend unavailable'));
      if (vendorContext(local)) {
        if (local.auto_read === true && !read && autoSignal(siteId, 'trend')) {
          return signalStatus('trend', l('Đang chờ dữ liệu hãng…', 'Waiting for vendor data…'));
        }
        const action = vendorAction(l('Tải xu hướng từ hãng', 'Load vendor trend'),
          'trend', siteId, () => readVendorTrend(siteId));
        const feedback = read?.failed ? read.error || l('Chưa tải được từ hãng', 'Vendor read failed')
          : read?.series ? l('Hãng chưa có dữ liệu', 'No vendor data') : '';
        if (!feedback) return action;
        const message = e('small', feedback, 'muted');
        message.setAttribute('role', 'status');
        return div('fleet-trend-content', message, action);
      }
      return signalFocus(e('small', trendFailed ? l('Chưa tải được', 'Unavailable')
        : trends.has(siteId) ? l('Chưa có dữ liệu', 'No data') : l('Đang tải…', 'Loading…'), 'muted'), 'trend');
    }

    const width = 112, height = 30, inset = 3;
    const start = points[0].time, duration = points.at(-1).time - start;
    const peak = Math.max(...readings.map(point => point.value));
    const latest = readings.at(-1).value;
    const quantity = value => relative ? percentFormat.format(value / 100) : number(value / 1000, 3) + ' kW';
    const day = reportCalendarDay({calendar_day: series.day});
    const scale = relative ? l('% so với mức đỉnh ghi nhận trong ngày', "% of the day's available peak") : '';
    const description = [relative ? l('Xu hướng phát điện trong ngày', 'Intraday production trend')
      : l('Công suất phát trong ngày', 'Intraday production power'), scale,
      day && dayFormat.format(new Date(day + 'T00:00:00Z')),
      l('Gần nhất ', 'Latest ') + quantity(latest),
      (relative ? l('Cao nhất trong biểu đồ ', 'Highest shown ') : l('Cao nhất ', 'Peak ')) + quantity(peak),
      points.some(point => point.value === null) ? l('Có khoảng thiếu số đo', 'Contains gaps') : '',
      aggregationLabel || sourceLabel]
      .filter(Boolean).join(' · ');
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    signalFocus(svg, 'trend');
    svg.setAttribute('class', 'fleet-production-trend');
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', description);
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    const addShape = (tag, attributes = {}) => {
      const shape = document.createElementNS(svg.namespaceURI, tag);
      for (const [key, value] of Object.entries(attributes)) shape.setAttribute(key, value);
      svg.append(shape);
      return shape;
    };
    addShape('title').textContent = description;
    let segment = [];
    const drawSegment = () => {
      if (segment.length === 1) addShape('circle', {cx: segment[0][0], cy: segment[0][1], r: 2});
      if (segment.length > 1) {
        const trace = segment.map(pair => pair.join(',')).join(' ');
        const baseline = height - inset;
        addShape('polygon', {points: segment[0][0] + ',' + baseline + ' ' + trace + ' ' + segment.at(-1)[0] + ',' + baseline});
        addShape('polyline', {points: trace});
      }
      segment = [];
    };
    for (const {time, value} of points) {
      if (value === null) { drawSegment(); continue; }
      const x = duration > 0 ? inset + (width - 2 * inset) * (time - start) / duration : width / 2;
      const y = height - inset - (height - 2 * inset) * value / (relative ? 100 : peak || 1);
      segment.push([x.toFixed(1), y.toFixed(1)]);
    }
    drawSegment();
    const scaleOrSource = scale ? l('Theo đỉnh ngày', 'Relative to peak') : aggregationLabel;
    return scaleOrSource ? div('fleet-trend-content', svg, e('small', scaleOrSource, 'muted')) : svg;
  }
  function statusBadge(row) {
    const node = badge(statuses.get(row.statusKey));
    node.classList.add('fleet-status-chip');
    node.dataset.directoryStatus = row.statusKey;
    node.prepend(icon(statusGlyphs[row.statusKey]));
    node.title = row.statusKey === 'REPORTED' ? l('Có dữ liệu nhưng hãng chưa xác nhận trạng thái vận hành', 'Data is available without a confirmed operating status') : row.status.label;
    return node;
  }
  function renderTable(rows) {
    const panel = wideTable(table(columns.map(column => column.label),
      rows.map(row => columns.map(column => column.cell(row)))), title.textContent, {scrollEdges: true});
    panel.classList.add('fleet-table');
    panel.setAttribute('aria-describedby', scrollHelp.id);
    for (const [index, header] of [...panel.querySelectorAll('thead th')].entries()) {
      const {key, numeric} = columns[index];
      header.dataset.fleetColumn = key;
      header.classList.toggle('fleet-numeric', Boolean(numeric));
      const button = ordering.header(header, columns[index]);
      if (button) button.dataset.fleetSort = key;
    }
    for (const [index, tr] of [...panel.querySelectorAll('tbody tr')].entries()) {
      tr.dataset.fleetPlant = rows[index].site.id;
      for (const [columnIndex, cell] of [...tr.cells].entries()) {
        const {key, numeric} = columns[columnIndex];
        cell.dataset.fleetColumn = key;
        cell.classList.toggle('fleet-numeric', Boolean(numeric));
      }
    }
    return panel;
  }
  function renderCards(rows) {
    return div('fleet-plant-overviews', ...rows.map(row => {
      const report = row.site.vendor_report, fallback = inverterSource(row.equipment);
      const signals = e('dl', '', 'fleet-card-signals');
      for (const {key, label, cell} of columns.filter(({key}) => ['connection', 'alerts', 'trend'].includes(key))) {
        const value = e('dd');
        value.append(cell(row));
        const item = div('', e('dt', label), value);
        item.dataset.fleetColumn = key;
        signals.append(item);
      }
      const tile = div('card fleet-plant-summary', div('fleet-list-card-heading', identity(row), statusBadge(row)),
        div('row between', vendorAccount(row), e('small', number(row.deviceCount, 0) + l(' thiết bị', ' devices'), 'muted')),
        signals,
        report || fallback ? reportedSummary(ui, report, 'today', row.equipment)
          : e('p', l('Chưa có số liệu nhà máy.', 'Awaiting plant readings.'), 'muted'), controls(row));
      tile.dataset.fleetPlant = row.site.id;
      return tile;
    }));
  }
  function draw(rows = snapshot()) {
    const activeElement = document.activeElement;
    const focusedSort = listing.contains(activeElement) && activeElement.dataset.fleetSort;
    const activeRow = listing.contains(activeElement) && activeElement.closest('[data-fleet-plant]');
    const activeAction = activeRow && activeElement.dataset.fleetRowAction;
    const left = listing.querySelector('.table-scroll')?.scrollLeft ?? 0;
    const vendors = [...new Set(rows.map(row => row.vendor).filter(Boolean))].sort(ordering.compareText);
    const vendorOptions = [['', l('Tất cả hãng', 'All vendors')], ...vendors.map(name => [name, name])];
    if (vendors.length + 1 !== vendor.options.length ||
        vendorOptions.some(([value], index) => vendor.options[index]?.value !== value)) {
      vendor.replaceChildren(...select(vendorOptions, prefs.vendor || '').children);
    }
    if (prefs.vendor && vendors.includes(prefs.vendor)) vendor.value = prefs.vendor;
    else { prefs.vendor = ''; vendor.value = ''; }
    const [term, addressTerm, accountTerm] = [prefs.search, prefs.address, prefs.account]
      .map(value => searchable(value).trim());
    matches = ordering.order(filter.apply(rows.filter(row => {
      if (prefs.vendor && row.vendor !== prefs.vendor) return false;
      if (prefs.connection && row.connection !== prefs.connection) return false;
      if (!row.searchAddress.includes(addressTerm) || !row.searchAccount.includes(accountTerm)) return false;
      return !term || row.matchesSearch(term);
    })), (row, key) => key === 'vendor' ? row.vendor || null :
      key === 'status' ? row.statusKey : key === 'connection' ? connections.get(row.connection)?.[0] : row[key],
    (a, b) => ordering.compareText(a.name, b.name) || a.site.id.localeCompare(b.site.id));
    prefs.page = Math.min(prefs.page, Math.max(0, Math.ceil(matches.length / prefs.size) - 1));
    const offset = prefs.page * prefs.size;
    const showing = matches.slice(offset, offset + prefs.size);
    const ids = showing.map(row => row.site.id).sort();
    const scope = JSON.stringify(ids);
    if (scope !== trendScope) {
      trendScope = scope;
      visibleTrendIds = ids;
      trends.clear();
      // Request locks last until the POST settles. Only receipts for plants
      // that remain on the page can survive a change of visible plants.
      const visibleSites = new Set(ids);
      for (const reads of [vendorTrends, vendorAlarms, autoAttempts.trend, autoAttempts.alerts, autoRetries.trend, autoRetries.alerts]) {
        for (const id of reads.keys()) if (!visibleSites.has(id)) reads.delete(id);
      }
      scheduleTrends();
    }
    listing.dataset.view = prefs.view;
    listing.replaceChildren(!showing.length ? div('fleet-list-empty', icon('plant'),
      e('strong', rows.length ? l('Không có nhà máy phù hợp', 'No matching plants')
        : l('Chưa có nhà máy', 'No plants yet')),
      rows.length ? clear() : null) : prefs.view === 'cards' ? renderCards(showing) : renderTable(showing));
    const viewport = listing.querySelector('.table-scroll');
    if (viewport) viewport.scrollLeft = left;
    scrollHelp.hidden = !viewport;
    if (activeElement?.matches('.fleet-table') && viewport) viewport.focus({preventScroll:true});
    if (focusedSort) listing.querySelector('[data-fleet-sort="' + focusedSort + '"]')?.focus({preventScroll:true});
    if (activeAction && !activeElement.isConnected) {
      const nextRow = [...listing.querySelectorAll('[data-fleet-plant]')]
        .find(row => row.dataset.fleetPlant === activeRow.dataset.fleetPlant);
      const nextAction = nextRow?.querySelector('[data-fleet-row-action="' + activeAction + '"]');
      (nextAction || nextRow?.querySelector('[data-fleet-row-action="devices"]') || search).focus({preventScroll:true});
    }
    range.textContent = (showing.length ? number(offset + 1, 0) + '–' + number(offset + showing.length, 0) : '0') +
      ' / ' + number(matches.length, 0) + l(' nhà máy', ' plants');
    previous.disabled = prefs.page === 0;
    next.disabled = offset + showing.length >= matches.length;
    activePage.textContent = number(prefs.page + 1, 0);
    activePage.hidden = !showing.length;
    const active = ['vendor','address','account','connection'].filter(key => prefs[key]?.trim()).length;
    filterCaption.textContent = l('Bộ lọc', 'Filters') + (active ? ' · ' + number(active, 0) : '');
    lastSnapshot = expiryKey(rows);
  }
  draw();
  const clock = statusView(() => {
    const rows = snapshot();
    if (expiryKey(rows) !== lastSnapshot) draw(rows);
    const now = Date.now();
    let expired = false;
    for (const [id, trend] of trends) {
      if (trend.expiresAt !== null && trend.expiresAt <= now) {
        trends.delete(id);
        vendorTrends.delete(id);
        expired = true;
      }
    }
    if (expired) {
      updateTrendCells();
      scheduleTrends();
    }
    for (const [id, read] of vendorAlarms) {
      if (read.result && !(instant(read.result.valid_until) > now)) {
        vendorAlarms.delete(id);
        updateSignalCells('alerts', alertFor, id);
      }
    }
  });
  clock.hidden = true; root.append(clock);
  attachSystemReadingRefresh(ui, root, {
    siteIds: fleet.sites.map(site => site.id), topics: ['plants', 'devices', 'telemetry', 'collection', 'incidents'],
    discoverPlants:true, load:readFleet, apply: next => {
      if (!Array.isArray(next?.sites) || !Array.isArray(next?.devices)) return;
      source = next;
      plants = indexPlants(next);
      const nextAlarmContexts = new Map(next.sites.map(site => [site.id, alarmContext(site)]));
      for (const [id, read] of vendorAlarms) {
        if (nextAlarmContexts.get(id) !== read.context) vendorAlarms.delete(id);
      }
      const priorScope = trendScope;
      draw();
      if (trendScope === priorScope) scheduleTrends();
    },
  });
  return root;
}
