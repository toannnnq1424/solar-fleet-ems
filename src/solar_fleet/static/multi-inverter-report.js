import { l, number } from './i18n.js';
import { icon } from './icons.js';
import { chartInstant, clockLabel, deviceEnergyGrid, deviceEnergyTotals, monthLabel,
  seriesLabel, validDeviceChart } from './device-vendor-chart.js';
import { timeMatrix } from './wide-table.js';
import { downloadBlob, downloadVendorSeries, vendorSeriesCsv } from './vendor-series-csv.js';
import { reportZip } from './report-zip.js';
import { inverterSheet, reportWorkbook } from './report-workbook.js';
import { equipmentScopeGroups } from './equipment-scope-select.js';
import { readingAccessRevoked } from './vendor-live-panel.js';

const limit = 4;
const reportEquipmentLabel = ({title, serial}) => !serial || title === serial || title.endsWith(' ' + serial)
  ? title : title + ' · ' + serial;
const dayMs = 86400000;
const shiftDay = (day, delta) => new Date(Date.parse(day + 'T00:00:00Z') + delta * dayMs).toISOString().slice(0, 10);
const validDay = day => typeof day === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(day) &&
  Number.isFinite(Date.parse(day)) && shiftDay(day, 0) === day;

export function multiInverterReport(ui, entries, initialId, {native = false, statistics = false} = {}) {
  const minDevices = native ? 1 : 2;
  const knownIntervals = [1,5,10,30,60];
  const {e, div, field, input, select, api, state} = ui;
  const groups = equipmentScopeGroups(entries);
  const initial = groups.find(group => group.entries.some(entry => entry.device.id === initialId));
  const plant = select(groups.map(group => [group.key, group.label]), initial?.key);
  const available = () => groups.find(group => group.key === plant.value)?.entries || [];
  const initialChoices = available().map(entry => entry.device.id);
  const initialIndex = initialChoices.indexOf(initialId);
  if (initialIndex > 0) initialChoices.unshift(...initialChoices.splice(initialIndex, 1));
  const selected = new Set(initialChoices.slice(0, native ? 1 : 2));
  const choices = e('fieldset', '', 'multi-report-choices');
  const search = input('search');
  search.maxLength = 100;
  search.placeholder = l('Tên hoặc số sê-ri', 'Name or serial number');
  const day = input('date');
  const year = input('number');
  year.min = '1'; year.step = '1';
  const output = div('stack multi-report-output');
  const status = e('p', '', 'small muted');
  status.setAttribute('role', 'status');
  const exportStatus = e('p', '', 'small muted multi-report-export-status');
  exportStatus.setAttribute('role', 'status');
  const selectionStatus = e('p', '', 'small muted');
  selectionStatus.setAttribute('role', 'status');
  const load = e('button', l('Tải báo cáo', 'Load report'), 'primary');
  load.type = 'button';
  const interval = select([]);
  const periods = [['day',l('Ngày','Day')],['week',l('Tuần','Week')],['month',l('Tháng','Month')],['year',l('Năm','Year')]];
  const period = select(periods, 'month');
  const dayField = field(l('Ngày báo cáo', 'Report date'), day);
  const yearField = field(l('Năm báo cáo', 'Report year'), year);
  const controls = div('multi-report-toolbar',
    statistics ? field(l('Khoảng báo cáo','Report interval'),period) : null,
    dayField, statistics ? yearField : null,
    native ? field(l('Bước báo cáo', 'Report interval'), interval) : null, load);
  const root = div('stack multi-inverter-report',
    div('multi-report-picker', field(l('Nhà máy', 'Plant'), plant), field(l('Tìm biến tần', 'Find inverter'), search)),
    choices, selectionStatus, controls, status, exportStatus, output);
  let revision = 0, busy = false, exporting = false;
  const authority = () => JSON.stringify([state.me?.user?.id, state.me?.user?.role,
    state.me?.user?.site_ids, state.site, location.hash]);
  const scope = authority();
  const active = token => token === revision && root.isConnected && authority() === scope;
  const scopeLabel = () => groups.find(group => group.key === plant.value)?.label || '';
  const yearly = () => statistics && period.value === 'year';
  const groupsForPeriod = (data, key) => data.groups.filter(item =>
    item?.kind === 'energy' && item.id && (item.periods || ['day']).includes(key));

  function syncPeriodControls() {
    dayField.hidden = yearly();
    yearField.hidden = !yearly();
    day.disabled = busy || dayField.hidden;
    year.disabled = busy || yearField.hidden;
    if (yearly() && !year.value && day.value) year.value = day.value.slice(0, 4);
  }

  function showSupportedPeriods(allowed) {
    for (const option of period.options) option.disabled = !!allowed && !allowed.has(option.value);
  }

  function updateIntervals() {
    const vendor = available()[0]?.vendor;
    const advertised = state.providers?.find(provider => provider.id === vendor)?.operation_report_intervals;
    const intervals = knownIntervals.filter(value => !Array.isArray(advertised) || advertised.includes(value));
    const preferred = Number(interval.value) || 5;
    interval.replaceChildren(...intervals.map(value => {
      const option = e('option', number(value,0) + ' ' + l('phút','min'));
      option.value = String(value);
      return option;
    }));
    interval.value = String(intervals.includes(preferred) ? preferred : intervals[0] ?? '');
  }

  function drawChoices() {
    const needle = search.value.trim().toLocaleLowerCase();
    const scoped = available();
    const matches = scoped.filter(entry => selected.has(entry.device.id) || !needle || entry.search.includes(needle));
    const shown = matches.slice(0, 32);
    // Keep selected entries visible even when a plant has a large fleet.
    for (const entry of matches.slice(32)) {
      if (selected.has(entry.device.id)) shown.push(entry);
    }
    const legend = e('legend', l('Chọn biến tần', 'Choose inverters'));
    const rows = shown.map(entry => {
      const box = input('checkbox');
      box.checked = selected.has(entry.device.id);
      box.disabled = busy || (!box.checked && selected.size >= limit);
      box.onchange = () => {
        if (busy) return;
        if (box.checked) selected.add(entry.device.id);
        else selected.delete(entry.device.id);
        showSupportedPeriods();
        invalidate();
        drawChoices();
        const nextBox = [...choices.querySelectorAll('input')].find(item => item.value === entry.device.id);
        nextBox?.focus({preventScroll:true});
      };
      box.value = entry.device.id;
      const row = e('label', '', 'multi-report-device');
      row.append(box, e('span', entry.title), e('small', [entry.vendor, entry.serial].filter(Boolean).join(' · '), 'muted'));
      return row;
    });
    choices.replaceChildren(legend, div('multi-report-choice-list', ...rows));
    const count = number(selected.size,0) + ' / ' + limit + ' ' + l('biến tần đã chọn', 'inverters selected');
    selectionStatus.textContent = shown.length < matches.length
      ? count + ' · ' + l('Dùng tìm kiếm để thấy thiết bị khác.', 'Search to find more equipment.')
      : count;
    load.disabled = busy || selected.size < minDevices || (native && !interval.value);
  }
  function invalidate() {
    ++revision;
    output.replaceChildren();
    status.textContent = '';
    exportStatus.textContent = '';
    load.disabled = selected.size < minDevices;
  }
  plant.onchange = () => {
    selected.clear();
    for (const entry of available().slice(0, native ? 1 : 2)) selected.add(entry.device.id);
    search.value = '';
    day.value = day.min = day.max = '';
    year.value = year.max = '';
    showSupportedPeriods();
    if (native) updateIntervals();
    invalidate();
    drawChoices();
  };
  search.oninput = drawChoices;
  day.onchange = interval.onchange = year.oninput = invalidate;
  period.onchange = () => { syncPeriodControls(); invalidate(); };
  if (native) updateIntervals();
  syncPeriodControls();
  drawChoices();

  load.onclick = async () => {
    if (busy || selected.size < minDevices || !(yearly() ? year : day).reportValidity()) return;
    busy = true;
    const token = ++revision;
    const targets = available().filter(entry => selected.has(entry.device.id));
    const catalogues = [], reports = [], missing = [];
    output.replaceChildren();
    exportStatus.textContent = '';
    status.textContent = l('Đang tải báo cáo…', 'Loading report…');
    root.setAttribute('aria-busy', 'true');
    plant.disabled = interval.disabled = period.disabled = true;
    syncPeriodControls();
    drawChoices();
    try {
      if (native) return await loadNative(targets, token);
      // Sequential explicit reads let the shared adapter enforce its request budget.
      for (const entry of targets) {
        try {
          const data = await api(endpoint(entry));
          if (!active(token)) return;
          const group = Array.isArray(data?.groups) && data.groups.find(item =>
            item?.kind === (statistics ? 'energy' : 'operation') && item.id);
          if (data?.available !== true || data.device_id !== entry.device.id || !group ||
              !validDay(data.today) || !data.timezone) throw new Error();
          catalogues.push({entry, data, group});
        } catch {
          if (!active(token)) return;
          missing.push(entry.title);
        }
      }
      if (!catalogues.length) return showUnavailable(missing);
      if (statistics) {
        const allowed = new Set(periods.map(([key]) => key).filter(key =>
          catalogues.every(({data}) => groupsForPeriod(data, key).length === 1)));
        showSupportedPeriods(allowed);
        if (!allowed.size) {
          status.textContent = l('Các biến tần đã đọc không có kỳ thống kê chung.', 'The read inverter catalogues have no common statistics period.');
          return;
        }
        if (!allowed.has(period.value)) {
          const fallback = allowed.has('month') ? 'month' : [...allowed][0];
          period.value = fallback;
          status.textContent = l('Kỳ vừa chọn chưa được hỗ trợ chung. Có thể tải các kỳ đang bật.',
            'The selected period is unavailable across the inverters. Choose an enabled period to load.');
          return;
        }
      }
      const zones = new Set(catalogues.map(item => item.data.timezone));
      if (zones.size !== 1) {
        status.textContent = l('Các thiết bị có múi giờ báo cáo khác nhau. Hãy xem từng biến tần.',
          'The equipment uses different reporting timezones. Open individual inverter reports.');
        return;
      }
      const latest = catalogues.map(item => item.data.today).sort()[0];
      const earliest = catalogues.map(({data}) => shiftDay(data.today,
        -(Number.isInteger(data.max_days) && data.max_days > 0 ? Math.min(data.max_days,31) - 1 : 30))).sort().at(-1);
      const requestedYear = year.value ? String(Number(year.value)).padStart(4, '0') : latest.slice(0,4);
      const requested = yearly() ? requestedYear + '-01-01' : day.value || latest;
      day.min = earliest;
      day.max = latest;
      year.max = latest.slice(0,4);
      if (yearly()) year.value = Number(requestedYear);
      else day.value = requested;
      if ((!yearly() && requested < earliest) || requested > latest || !validDay(requested)) {
        status.textContent = l('Chọn ngày trong khoảng có dữ liệu chung.', 'Choose a date within the shared history window.');
        return;
      }
      const requestedPeriod = statistics ? period.value : 'day';
      for (const {entry,data,group:defaultGroup} of catalogues) {
        try {
          const group = statistics ? groupsForPeriod(data, requestedPeriod)[0] : defaultGroup;
          const report = await api(endpoint(entry), {group:group.id, day:requested,
            ...(requestedPeriod === 'day' ? {} : {period:requestedPeriod})});
          if (!active(token)) return;
          if (!validDeviceChart(report,entry.device.id,group.id,requested,requestedPeriod,data.timezone) ||
              !report.timestamps.length || !report.series.some(series => series.values.some(value => value !== null))) throw new Error();
          if (statistics) {
            const grid = deviceEnergyGrid(report);
            if (!grid) throw new Error();
            reports.push({entry, report, grid});
          } else reports.push({entry, report});
        } catch {
          if (!active(token)) return;
          missing.push(entry.title);
        }
      }
      if (!reports.length) return showUnavailable(missing);
      if (statistics) renderStatistics(reports, missing, requested, requestedPeriod === 'year');
      else render(reports, missing, requested);
    } finally {
      if (active(token)) {
        busy = false;
        root.removeAttribute('aria-busy');
        plant.disabled = interval.disabled = period.disabled = false;
        syncPeriodControls();
        drawChoices();
      }
    }
  };
  return root;

  async function loadNative(targets, token) {
    const minutes = Number(interval.value);
    const requested = day.value || null;
    try {
      const request = {device_ids:targets.map(({device}) => device.id), day:requested, interval_minutes:minutes};
      let batch;
      try {
        batch = await api('/reports/device-operation', request);
      } catch (error) {
        if (error.code !== 'device_discovery_required' || !active(token)) throw error;
        status.textContent = l('Đang đồng bộ danh mục. Báo cáo sẽ tự thử lại.',
          'Synchronizing equipment. The report will retry automatically.');
        await new Promise(resolve => setTimeout(resolve, 15000));
        if (!active(token)) return;
        batch = await api('/reports/device-operation', request);
      }
      if (!active(token)) return;
      if (!validDay(batch?.day) || (requested && batch.day !== requested) || batch.interval_minutes !== minutes ||
          batch.source !== 'VENDOR_CLOUD' || !Array.isArray(batch.charts) || batch.charts.length > targets.length ||
          new Set(batch.charts.map(chart => chart.device_id)).size !== batch.charts.length ||
          batch.charts.some(chart => !targets.some(({device}) => device.id === chart.device_id))) throw new Error();
      day.value = batch.day;
      const timezone = batch.charts[0]?.timezone;
      const reports = [], missing = [];
      for (const entry of targets) {
        const report = batch.charts.find(chart => chart.device_id === entry.device.id);
        if (typeof timezone === 'string' && validDeviceChart(report,entry.device.id,
            'device_operation_report',batch.day,'day',timezone) &&
            report.timestamps.length && report.series.some(series => series.values.some(value => value !== null))) {
          reports.push({entry,report});
        } else missing.push(entry.title);
      }
      if (!reports.length) return showUnavailable(missing);
      render(reports, missing, batch.day, minutes, batch.sample_policy);
    } catch (error) {
      if (!active(token)) return;
      if (error.status === 429 || ['vendor_rate_limited','vendor_backoff_active','local_rate_budget_exhausted'].includes(error.code)) {
        status.textContent = l('Đã tới giới hạn đọc. Thử lại sau ít phút.', 'Read limit reached. Try again in a few minutes.');
      } else if (error.code === 'adapter_feature_not_implemented') {
        status.textContent = l('Kết nối này chưa hỗ trợ báo cáo theo phút.', 'This connection does not support minute interval reports.');
      } else if (['device_chart_day_out_of_range','vendor_invalid_device_chart_range'].includes(error.code)) {
        status.textContent = l('Chọn một ngày trong 31 ngày gần đây theo múi giờ nhà máy.', 'Choose a date in the past 31 days in the plant timezone.');
      } else if (error.code === 'device_discovery_required') {
        status.textContent = l('Danh mục thiết bị đang đồng bộ. Tải lại báo cáo sau khi có kết quả đồng bộ.',
          'Equipment synchronization is still in progress. Reload the report after synchronization.');
      } else {
        status.textContent = l('Chưa tải được báo cáo từ hãng. Thử lại hoặc mở biểu đồ thiết bị.',
          'The vendor report could not be loaded. Try again or open the device chart.');
      }
    }
  }

  function endpoint(entry) {
    return '/devices/' + encodeURIComponent(entry.device.id) + '/charts';
  }
  function showUnavailable(missing) {
    status.textContent = l('Chưa có số liệu cho ', 'Readings unavailable for ') + missing.join(', ') + '.';
  }
  async function exportReport(reports, token, button, download) {
    if (exporting || !active(token) || !button.isConnected) return;
    exporting = true;
    const buttons = [...output.querySelectorAll('.vendor-report-download')];
    for (const action of buttons) action.disabled = true;
    exportStatus.textContent = l('Đang kiểm tra quyền xuất…', 'Checking export access…');
    try {
      const checked = await Promise.all(reports.map(async ({entry, report}) => {
        try {
          const result = await api('/devices/' + encodeURIComponent(entry.device.id) + '/report-context');
          return typeof report.context === 'string' && report.context === result.context ? 'valid' : 'changed';
        } catch (error) {
          return readingAccessRevoked(error) || [404,409].includes(error.status) ? 'changed' : 'failed';
        }
      }));
      if (!active(token) || !button.isConnected) return;
      if (checked.includes('changed')) {
        // Old rows must not remain available after the device scope changes.
        invalidate();
        exportStatus.textContent = l('Quyền hoặc nguồn của biến tần đã thay đổi. Tải lại báo cáo để tiếp tục.',
          'Inverter access or source changed. Reload the report to continue.');
      } else if (checked.includes('failed')) {
        exportStatus.textContent = l('Chưa kiểm tra được quyền xuất. Kết quả vẫn mở để bạn thử lại.',
          'Could not check export access. Report results remain available to retry.');
      } else {
        download();
        exportStatus.textContent = l('Đã tạo tệp báo cáo.', 'Report file created.');
      }
    } catch {
      if (active(token) && button.isConnected) {
        exportStatus.textContent = l('Chưa tạo được tệp báo cáo. Vui lòng thử lại.',
          'Could not create the report file. Please try again.');
      }
    } finally {
      exporting = false;
      for (const action of buttons) action.disabled = false;
    }
  }

  function exportAction(reports, token, caption, download) {
    const button = e('button', '', 'secondary vendor-report-download');
    button.type = 'button';
    button.append(icon('download'), e('span', caption));
    button.onclick = () => exportReport(reports, token, button, download);
    return button;
  }
  function excelAction(reports, token, filename, sheets) {
    return exportAction(reports, token, l('Tải Excel SolarOne','Download SolarOne Excel'),
      () => downloadBlob(filename, reportWorkbook(sheets())));
  }
  function renderStatistics(reports, missing, requested, annual) {
    const resultRevision = revision;
    const {start, end, buckets} = reports[0].grid;
    if (reports.some(({grid}) => grid.start !== start || grid.end !== end)) {
      status.textContent = l('Các biến tần trả về kỳ báo cáo khác nhau.', 'The inverters returned different reporting periods.');
      return;
    }
    const timezone = reports[0].report.timezone;
    const values = reports.flatMap(({entry, report, grid}) => report.series.map(series =>
      ({entry, series, label:seriesLabel(series), ...deviceEnergyTotals(series, grid)})));
    const formatDay = new Intl.DateTimeFormat(undefined,{dateStyle:'short',timeZone:'UTC'});
    const totalLabel = annual ? l('Tổng đủ tháng','Total with all months reported') : l('Tổng đủ ngày','Total with full coverage');
    const matrix = timeMatrix(ui, {
      table:l('Bảng thống kê nhiều biến tần','Multi-inverter statistics table'),
      metric:l('Thiết bị / Chỉ số','Equipment / Metric'),
      previous:annual ? l('Tháng trước','Earlier months') : l('Ngày trước','Earlier dates'),
      next:annual ? l('Tháng sau','Later months') : l('Ngày sau','Later dates'),
      summary:totalLabel,
      fit:true,
      range:(first,last,total) => number(first,0) + '–' + number(last,0) + ' / ' + number(total,0),
    }, buckets.map(key => annual ? monthLabel(key + '-01') : formatDay.format(new Date(key + 'T00:00:00Z'))), values.map(row => [
      row.label + ' (' + row.series.unit + ')', index => number(row.samples[index],2),
      number(row.total,2), reportEquipmentLabel(row.entry),
    ]), () => {});
    const columns = [l('Chỉ số','Metric'), l('Đơn vị','Unit'), totalLabel,
      annual ? l('Số tháng có số liệu','Months with readings') : l('Số ngày có số liệu','Days with readings'),
      ...buckets, l('Múi giờ nhà máy','Station timezone')];
    const exportValues = row => [row.label, row.series.unit, row.total, row.count, ...row.samples, timezone];
    const save = exportAction(reports, resultRevision, l('Tải CSV','Download CSV'), () =>
      downloadVendorSeries('inverter-statistics-' + (annual ? requested.slice(0,4) : requested) + '.csv',
        [l('Thiết bị','Equipment'), l('Số sê-ri','Serial number'), ...columns],
        values.map(row => [row.entry.title,row.entry.serial,...exportValues(row)])));
    const workbook = excelAction(reports, resultRevision, 'solarone-inverter-statistics-' + start + '_' + end + '.xlsx', () =>
      reports.map(({entry}, index) => inverterSheet(entry, index, columns,
        values.filter(row => row.entry === entry).map(exportValues))));
    status.textContent = missing.length ? l('Chưa có số liệu cho ', 'Readings unavailable for ') + missing.join(', ') + '.' : '';
    output.append(div('multi-report-result-heading',
      div('multi-report-result-scope',e('strong',scopeLabel()),e('span',start + ' – ' + end + ' · ' + timezone,'small muted')),
      e('span', annual ? l('Tháng thiếu để trống.', 'Missing months are left blank.') +
        (end.endsWith('-12-31') ? '' : l(' Tháng cuối kỳ có thể chưa đủ.', ' The last month may be partial.'))
        : l('Ngày thiếu để trống.', 'Missing days are left blank.'), 'small muted'),
      div('inverter-report-actions', workbook, save)),
      matrix);
  }

  function render(reports, missing, requested, minutes, samplePolicy) {
    const resultRevision = revision;
    const timezone = reports[0].report.timezone;
    const stamps = [...new Set(reports.flatMap(({report}) => report.timestamps.map(chartInstant)))].sort();
    const clockLabels = stamps.map(stamp => {
      const clock = /\d{2}:\d{2}:\d{2}/.exec(clockLabel(stamp, timezone))?.[0] || stamp;
      const fraction = stamp.slice(20,-1).replace(/0+$/,'');
      if (fraction) return clock + '.' + fraction;
      return clock.endsWith(':00') ? clock.slice(0,5) : clock;
    });
    const seriesRows = reports.flatMap(({entry,report}) => {
      const indices = new Map(report.timestamps.map((stamp,index) => [chartInstant(stamp), index]));
      return report.series.map(series => ({
        name: entry.title, serial: entry.serial, metric: seriesLabel(series), unit: series.unit,
        section: reportEquipmentLabel(entry),
        value: index => series.values[indices.get(stamps[index])] ?? null,
      }));
    });
    const matrix = timeMatrix(ui, {
      table:native ? l('Bảng hoạt động theo phút','Minute interval operation table') :
        l('Bảng hoạt động nhiều biến tần','Multi-inverter operation table'),
      metric:l('Thiết bị / Chỉ số','Equipment / Metric'),
      previous:l('Mốc trước','Earlier readings'), next:l('Mốc sau','Later readings'),
      jump:l('Chuyển đến khoảng giờ','Jump to time range'),
      range:(first,last,total) => number(first,0) + '–' + number(last,0) + ' / ' + number(total,0),
    }, clockLabels, seriesRows.map(row => [row.metric + (row.unit === '1' ? '' : ' (' + row.unit + ')'), index => number(row.value(index),4),
      undefined, row.section]), () => {});
    const save = exportAction(reports, resultRevision, l('Tải CSV','Download CSV'), () =>
      downloadVendorSeries('inverter-report-' + requested + (minutes ? '-' + minutes + 'min' : '') + '.csv',
        [l('Thiết bị','Equipment'), l('Số sê-ri','Serial number'), l('Chỉ số','Metric'), l('Đơn vị','Unit'), ...stamps],
        seriesRows.map(row => [row.name,row.serial,row.metric,row.unit,...stamps.map((_,index) => row.value(index))])));
    const workbook = excelAction(reports, resultRevision, 'solarone-inverters-' + requested + (minutes ? '-' + minutes + 'min' : '') + '.xlsx', () =>
      reports.map(({entry, report}, index) => inverterSheet(entry, index, [l('Ngày báo cáo','Report date'),
        l('Múi giờ nhà máy','Station timezone'), l('Chỉ số','Metric'), l('Đơn vị','Unit'), ...report.timestamps],
      report.series.map(series => [requested, report.timezone, seriesLabel(series), series.unit, ...series.values]))));
    const bundle = reports.length > 1 ? exportAction(reports, resultRevision,
      l('Tải ZIP theo biến tần','Download ZIP by inverter'), () => {
        const files = reports.map(({entry,report}, index) => ({
          name:'inverter-' + (index + 1) + '-' + requested + '.csv',
          text:vendorSeriesCsv([l('Nhà máy','Plant'), l('Hãng','Vendor'), l('Biến tần','Inverter'),
            l('Số sê-ri','Serial number'), l('Múi giờ','Timezone'), l('Chỉ số','Metric'),
            l('Đơn vị','Unit'), ...report.timestamps],
          report.series.map(series => [entry.site, entry.vendor,entry.title,entry.serial,report.timezone,
            seriesLabel(series),series.unit,...series.values])),
        }));
        downloadBlob('inverter-reports-' + requested + '.zip',reportZip(files));
      }) : null;
    status.textContent = missing.length ? l('Chưa có số liệu cho ', 'Readings unavailable for ') + missing.join(', ') + '.' : '';
    output.append(div('multi-report-result-heading',
      div('multi-report-result-scope',e('strong',scopeLabel()),
        e('span', reports.length + ' / ' + (reports.length + missing.length) + ' ' +
          l('biến tần có số liệu','inverters with readings'),'small muted')),
      e('span', [requested, minutes ? number(minutes,0) + ' ' +
        (samplePolicy === 'LATEST_NATIVE_PER_SLOT'
          ? l('phút · Mẫu gốc cuối mỗi khoảng','min · Last native sample per interval')
          : l('phút · Bước báo cáo của hãng','min · Vendor report interval')) : '',
        timezone, native ? l('— là ô không có số liệu', '— means no reading') : l('— là thiếu mẫu', '— means no sample')].filter(Boolean).join(' · '), 'small muted'), div('inverter-report-actions', workbook, save, bundle)),
      div('power-chart-table',matrix));
  }
}
