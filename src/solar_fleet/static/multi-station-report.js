import { l, number, date } from './i18n.js';
import { icon } from './icons.js';
import { energyMetrics, reportCalendarDay } from './energy-summary.js';
import { calendarModel, historyPeriods } from './energy-calendar.js';
import { attachVendorRefresh, readingAccessRevoked, readingEventApplies } from './vendor-live-panel.js';
import { replaceKeepingTablePosition, timeMatrix } from './wide-table.js';
import { downloadBlob, downloadVendorSeries, vendorSeriesCsv } from './vendor-series-csv.js';
import { reportZip } from './report-zip.js';
import { reportWorkbook } from './report-workbook.js';
import {
  recordScheduleReview, reportScheduleForPeriod, reportSummaryOptions, scheduleDateLabel, schedulePlantList,
} from './report-schedules.js';

const numeric = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const dayLabel = day => new Intl.DateTimeFormat(undefined,
  {timeZone:'UTC', dateStyle:'short'}).format(new Date(day + 'T00:00:00Z'));

function sourcePeriods(report, interval) {
  const daily = report.daily_energy || [];
  const choices = historyPeriods(daily, interval);
  const official = report.periods?.[interval];
  if (official && energyMetrics(true).some(([key]) => numeric(official[key]))) {
    const list = historyPeriods([{...official, end_date:official.start_date}], interval);
    for (const row of list) if (!choices.some(choice => choice.key === row.key)) choices.push(row);
  }
  return choices;
}

function makeRows(report, period, interval, metrics) {
  const reference = reportCalendarDay(report);
  const months = new Set([period.start.slice(0,7), period.end.slice(0,7)]);
  const days = [...months].flatMap(month => calendarModel(report.daily_energy || [], month,
    'generation_kwh', reference)?.days || []).filter(({key}) => key >= period.start && key <= period.end);
  const official = report.periods?.[interval];
  const exact = official?.start_date === period.start && official.end_date === period.end &&
    (!reference || official.end_date <= reference);
  return metrics.map(([key,label]) => {
    const values = days.map(({row,afterReference}) => !afterReference && numeric(row?.[key]) ? row[key] : null);
    const received = values.filter(numeric);
    const sum = received.reduce((a,b) => a+b,0);
    return {key, label, values, received:received.length, total:exact && numeric(official[key]) ? official[key] :
      (values.length && received.length === values.length ? sum : null),
    average:received.length ? sum / received.length : null};
  });
}

export function multiStationReport(ui, sites, selectedId, contextBySite, schedule = null) {
  const {div, e, field, input, select, state, api} = ui;
  const limit = 4;
  const defaults = [selectedId, ...sites.map(site => site.id).filter(id => id !== selectedId)].filter(Boolean).slice(0,2);
  const selected = new Set(schedule?.site_ids || defaults);
  const list = e('fieldset', '', 'multi-report-choices');
  const search = input('search');
  search.maxLength = 100;
  search.placeholder = l('Tên nhà máy hoặc hãng','Plant or vendor name');
  const interval = select([['week',l('Tuần','Week')], ['month',l('Tháng','Month')]], schedule?.interval || 'month');
  const period = select([]);
  period.disabled = true;
  const mode = select(reportSummaryOptions(), schedule?.summary || 'total');
  const load = ui.btn(l('Tải báo cáo','Load report'), () => refresh(), 'primary');
  const status = e('p', '', 'small muted');
  status.setAttribute('role','status');
  const output = div('stack multi-report-output');
  const exportStatus = e('p', '', 'small muted multi-report-export-status');
  exportStatus.setAttribute('role','status');
  const coverage = e('details','','multi-report-coverage');
  const coverageRows = div('multi-report-coverage-rows');
  coverage.append(e('summary',l('Độ phủ số liệu theo nhà máy','Data coverage by plant')),coverageRows);
  coverage.hidden = true;
  const preferencePath = '/reports/station-comparison/preference';
  const preferenceStatus = e('p', '', 'small muted');
  preferenceStatus.setAttribute('role', 'status');
  const saveSelection = e('button', l('Lưu thiết lập hiện tại', 'Save current setup'), 'secondary');
  const restoreSelection = e('button', l('Dùng thiết lập đã lưu', 'Use saved setup'), 'secondary');
  const clearSelection = e('button', l('Bỏ thiết lập đã lưu', 'Clear saved setup'), 'secondary');
  const preference = e('details', '', 'multi-report-preference');
  preference.append(e('summary', l('Thiết lập báo cáo dùng lại', 'Reusable report setup')),
    div('multi-report-preference-body',
      e('p', l('Lưu nhà máy, loại kỳ và cột tổng hợp vào tài khoản của bạn. Lần tải sau sẽ mở kỳ mới nhất có dữ liệu.',
        'Save plants, interval and summary to your account. Next load opens the latest period with data.'), 'small muted'),
      div('row', restoreSelection, saveSelection, clearSelection), preferenceStatus));
  const picker = div('multi-report-picker', field(l('Tìm nhà máy','Find plant'), search), list);
  const review = e('button', l('Đánh dấu đã xem','Mark reviewed'), 'secondary');
  review.type = 'button';
  const reviewStatus = e('p', '', 'small muted');
  reviewStatus.setAttribute('role', 'status');
  const reviewError = e('p', '', 'small');
  reviewError.setAttribute('role', 'status');
  const scheduledPlants = schedule && schedulePlantList(ui,schedule.site_ids,contextBySite);
  const scheduleFacts = schedule && e('small', interval.selectedOptions[0].textContent + ' · ', 'muted');
  if (scheduleFacts) {
    const times = [schedule.period.start, schedule.period.end].map(day => {
      const time = e('time', scheduleDateLabel(day));
      time.dateTime = day;
      return time;
    });
    scheduleFacts.append(times[0], ' – ', times[1], ' · ' + schedule.timezone);
  }
  const scheduleContext = schedule && div('report-schedule-context',
    div('stack-tight',e('strong',schedule.name),scheduleFacts,scheduledPlants,reviewStatus,reviewError),
    div('report-schedule-actions', review,
      ui.btn(l('Quay lại lịch báo cáo','Back to report schedules'),() => ui.go('reports','','report-schedules'))));
  const root = div('stack multi-inverter-report', scheduleContext,
    schedule ? null : picker,
    div('multi-report-toolbar', schedule ? null : field(l('Khoảng báo cáo','Report interval'), interval),
      schedule ? null : field(l('Khoảng ngày so sánh','Comparison dates'), period),
      field(l('Cột tổng hợp','Summary column'), mode), load),
    status, coverage, exportStatus, output, schedule ? null : preference);
  interval.disabled = !!schedule;
  const authority = () => JSON.stringify([state.me?.user?.id, state.me?.user?.role,
    state.me?.user?.site_ids, state.site, location.hash]);
  const scope = authority();
  let busy = false, preferenceBusy = false, reviewing = false, retrying = null, snapshots = [], livePanel, rendered;
  let scheduleChanged = false, exporting = false;
  let plantsWithReadings = new Set(), completePlants = new Set();
  const energyPeriodPath = id => '/sites/' + encodeURIComponent(id) + '/station-energy-period';
  const fetchedPeriods = new Map(), periodErrors = new Map();
  const active = () => root.isConnected && authority() === scope;

  function updateReview() {
    if (!schedule) return;
    const checked = snapshots.length === selected.size && snapshots.every(row => !row.result);
    const missing = selected.size - plantsWithReadings.size;
    const partial = plantsWithReadings.size - completePlants.size;
    review.hidden = !schedule.due;
    review.disabled = busy || reviewing || scheduleChanged || !checked;
    const reviewLabel = checked && (missing || partial) ? l('Đánh dấu đã xem kỳ thiếu dữ liệu', 'Mark incomplete period reviewed')
      : l('Đánh dấu đã xem', 'Mark reviewed');
    if (review.textContent !== reviewLabel) review.textContent = reviewLabel;
    let message = '';
    if (!schedule.enabled) message = l('Lịch đã tạm dừng.', 'This schedule is paused.');
    else if (!schedule.due) message = l('Đã ghi nhận lúc ', 'Reviewed at ') + date(schedule.last_reviewed_at);
    else if (!snapshots.length) message = l('Tải kỳ báo cáo để kiểm tra và ghi nhận đã xem.',
      'Load this report period before marking it reviewed.');
    else if (!checked) message = l('Kiểm tra lỗi đọc hoặc quyền truy cập trong phần Độ phủ số liệu.',
      'Check read failures or plant access in Data coverage by plant.');
    else message = [
      missing ? l('Nhà máy chưa có số liệu hiển thị trong kỳ', 'Plants with no visible readings this period') +
        ' · ' + number(missing,0) : '',
      partial ? l('Nhà máy còn thiếu ngày có sản lượng', 'Plants with missing daily generation') +
        ' · ' + number(partial,0) : '',
    ].filter(Boolean).join(' · ');
    if (reviewStatus.textContent !== message) reviewStatus.textContent = message;
  }
  review.onclick = async () => {
    if (!active() || review.disabled || !schedule?.due) return;
    reviewing = true;
    reviewError.textContent = '';
    updateReview();
    try {
      const result = await recordScheduleReview(ui, schedule);
      if (!active()) return;
      schedule = result;
      updateReview();
      reviewStatus.tabIndex = -1;
      reviewStatus.focus({preventScroll:true});
    } catch (error) {
      if (!active()) return;
      scheduleChanged = error.status === 404 || error.status === 409;
      reviewError.textContent = scheduleChanged ? l('Mở lại kỳ từ Lịch báo cáo để tiếp tục.',
        'Reopen the period from Report schedules to continue.') : error.message;
    } finally {
      reviewing = false;
      updateReview();
    }
  };

  function resetResults() {
    livePanel?.remove();
    livePanel = null;
    snapshots = [];
    status.textContent = '';
    exportStatus.textContent = '';
    coverage.hidden = true;
    delete coverageRows.dataset.content;
    coverageRows.replaceChildren();
    periods = [];
    rebuildPeriods();
  }

  function drawPicker() {
    const needle = search.value.trim().toLocaleLowerCase();
    const matches = sites.filter(site => selected.has(site.id) ||
      contextBySite.get(site.id).label.toLocaleLowerCase().includes(needle));
    const visible = matches.filter((site,index) => index < 32 || selected.has(site.id));
    list.replaceChildren(e('legend', l('Nhà máy đã chọn','Plants selected') + ' · ' + selected.size + '/' + limit),
      div('multi-report-choice-list', ...visible.map(site => {
        const box = input('checkbox');
        box.value = site.id;
        box.checked = selected.has(site.id);
        box.disabled = busy || preferenceBusy || (!box.checked && selected.size >= limit);
        box.onchange = () => {
          if (box.checked) selected.add(site.id);
          else selected.delete(site.id);
          resetResults();
          drawPicker();
          [...list.querySelectorAll('input')].find(input => input.value === site.id)?.focus({preventScroll:true});
        };
        const item = e('label', '', 'multi-report-device');
        const context = contextBySite.get(site.id);
        item.append(box, e('span', context.name), e('small', context.detail, 'muted'));
        return item;
      })));
    load.disabled = busy || preferenceBusy || selected.size < 2;
    updateReview();
    saveSelection.disabled = load.disabled;
    restoreSelection.disabled = clearSelection.disabled = busy || preferenceBusy;
  }

  async function changePreference(action) {
    if (busy || preferenceBusy || !active()) return;
    preferenceBusy = true;
    drawPicker();
    interval.disabled = mode.disabled = true;
    preferenceStatus.textContent = l('Đang xử lý thiết lập…', 'Updating setup…');
    try {
      if (action === 'save') {
        await api(preferencePath, {site_ids:[...selected], interval:interval.value, summary:mode.value});
        if (active()) preferenceStatus.textContent = l('Đã lưu thiết lập vào tài khoản.', 'Setup saved to your account.');
      } else if (action === 'clear') {
        await api(preferencePath, undefined, 'DELETE');
        if (active()) preferenceStatus.textContent = l('Đã bỏ thiết lập đã lưu.', 'Saved setup cleared.');
      } else {
        const result = await api(preferencePath);
        if (!active()) return;
        const saved = result.selection;
        if (!saved || saved.site_ids.some(id => !contextBySite.has(id))) {
          preferenceStatus.textContent = saved || result.scope_changed ?
            l('Một số nhà máy đã lưu nằm ngoài phạm vi hiện tại.', 'Some saved plants are outside the current scope.') :
            l('Tài khoản này chưa có thiết lập đã lưu.', 'This account has no saved setup.');
          return;
        }
        selected.clear();
        for (const id of saved.site_ids) selected.add(id);
        interval.value = saved.interval;
        mode.value = saved.summary;
        search.value = '';
        resetResults();
        preferenceStatus.textContent = l('Đã chọn lại nhà máy và loại kỳ. Bấm Tải báo cáo để xem số liệu.',
          'Plants and interval restored. Select Load report to view readings.');
      }
    } catch (error) {
      if (active()) preferenceStatus.textContent = error.message;
    } finally {
      if (active()) {
        preferenceBusy = false;
        interval.disabled = mode.disabled = false;
        drawPicker();
      }
    }
  }

  for (const [button, action] of [[saveSelection,'save'], [restoreSelection,'restore'], [clearSelection,'clear']]) {
    button.type = 'button';
    button.onclick = () => changePreference(action);
  }

  async function readSelected(targets) {
    return {snapshots: await Promise.all(targets.map(async site => {
      try {
        const data = await api(energyPeriodPath(site.id));
        return {site, report:data.vendor_report || null, context:data.context || null, canFetch:data.fetch_available === true};
      } catch (error) {
        const result = readingAccessRevoked(error) || [404,409].includes(error.status) ? 'unavailable' : 'failed';
        return {site, report:null, result, transient:!error.status || error.status >= 500};
      }
    }))};
  }

  function showSnapshots(result) {
    if (!active()) return;
    const failedBefore = new Set(snapshots.filter(row => row.result === 'failed').map(row => row.site.id));
    if (result.snapshots.some(row => row.result === 'failed' && !failedBefore.has(row.site.id))) coverage.open = true;
    const last = new Map(snapshots.map(row => [row.site.id, row]));
    snapshots = result.snapshots.map(row => {
      const previous = last.get(row.site.id);
      return row.transient && previous?.report ? {...previous, result:'failed'} : row;
    });
    for (const row of snapshots) {
      const fetched = fetchedPeriods.get(row.site.id);
      if (fetched && row.result !== 'failed' && fetched.context !== row.context) fetchedPeriods.delete(row.site.id);
    }
    const received = snapshots.filter(({report}) => report).length;
    const failures = snapshots.filter(row => row.result === 'failed').length;
    const unavailable = snapshots.filter(row => row.result === 'unavailable').length;
    const label = [
      received + ' / ' + snapshots.length + ' ' + l('nhà máy có báo cáo','plants with reports'),
      failures ? l('Lỗi đọc', 'Read failures') + ' · ' + number(failures, 0) : '',
      unavailable ? (unavailable === 1
        ? l('1 nhà máy không còn quyền đọc', '1 plant access unavailable')
        : number(unavailable, 0) + ' ' + l('nhà máy không còn quyền đọc', 'plants no longer accessible')) : '',
    ].filter(Boolean).join(' · ');
    if (status.textContent !== label) status.textContent = label;
    rebuildPeriods();
    updateReview();
  }

  async function refresh(siteId = null) {
    if (!active() || busy || preferenceBusy || selected.size < 2) return;
    const targets = sites.filter(site => selected.has(site.id));
    const requested = siteId ? targets.filter(site => site.id === siteId) : targets;
    if (!requested.length) return;
    livePanel?.remove();
    busy = true;
    retrying = siteId;
    drawPicker();
    if (siteId) render();
    status.textContent = l('Đang tải số liệu đã nhận…','Loading received reports…');
    root.setAttribute('aria-busy','true');
    try {
      const result = await readSelected(requested);
      if (siteId) {
        const bySite = new Map(result.snapshots.map(row => [row.site.id, row]));
        result.snapshots = snapshots.map(row => bySite.get(row.site.id) || row);
      }
      showSnapshots(result);
    } finally {
      if (active()) {
        busy = false;
        retrying = null;
        root.removeAttribute('aria-busy');
        drawPicker();
        render();
      }
    }
    if (active()) observeReports(targets);
  }

  function observeReports(targets) {
    livePanel = attachVendorRefresh(ui, root, null, (_, result) => {
      if (result) showSnapshots(result);
    }, {
      readSnapshot: () => readSelected(targets),
      eventApplies: event => targets.some(site => readingEventApplies(event, site.id)),
    });
  }

  async function fetchEnergyPeriod(siteId) {
    if (!schedule || busy || scheduleChanged || !active()) return;
    const snapshot = snapshots.find(row => row.site.id === siteId);
    if (!snapshot?.context || !snapshot.canFetch) return;
    livePanel?.remove();
    busy = true;
    retrying = siteId;
    periodErrors.delete(siteId);
    root.setAttribute('aria-busy','true');
    drawPicker();
    render();
    try {
      const {start,end} = schedule.period;
      const result = await api(energyPeriodPath(siteId), {start_day:start, end_day:end});
      if (!active()) return;
      const [current] = (await readSelected([snapshot.site])).snapshots;
      if (!active()) return;
      if (result.context === current.context && result.start_day === start && result.end_day === end) {
        fetchedPeriods.set(siteId, result);
      } else {
        periodErrors.set(siteId, l('Nguồn báo cáo đã thay đổi. Tải lại trước khi thử lại.',
          'The report source changed. Reload the report before trying again.'));
      }
      showSnapshots({snapshots:snapshots.map(row => row.site.id === siteId ? current : row)});
    } catch (error) {
      if (!active()) return;
      if (readingAccessRevoked(error) || error.status === 404) {
        showSnapshots({snapshots:snapshots.map(row => row.site.id === siteId ?
          {site:row.site, report:null, result:'unavailable'} : row)});
      } else {
        periodErrors.set(siteId, error.message);
      }
    } finally {
      if (active()) {
        busy = false;
        retrying = null;
        root.removeAttribute('aria-busy');
        drawPicker();
        render();
        observeReports(sites.filter(site => selected.has(site.id)));
      }
    }
  }

  function reportForPeriod(row) {
    const fetched = fetchedPeriods.get(row.site.id);
    if (!fetched || !row.report || fetched.context !== row.context) return row.report;
    const days = new Map((row.report.daily_energy || []).map(day => [day.start_date, day]));
    for (const day of fetched.daily_energy) days.set(day.start_date, day);
    return {...row.report, daily_energy:[...days.values()]};
  }

  async function exportResult(button, download) {
    if (!active() || !button.isConnected || busy || exporting) return;
    if (snapshots.some(row => row.result === 'failed' && row.report)) {
      exportStatus.textContent = l('Thử lại các nhà máy đang hiển thị số liệu lần trước rồi tải tệp.',
        'Retry plants showing previous readings before downloading.');
      return;
    }
    exporting = true;
    exportStatus.textContent = '';
    try {
      // Recheck each displayed plant through the lightweight local endpoint.
      // Keep the selected window and other plants if one scope was removed.
      const visible = snapshots.filter(row => row.report);
      const {snapshots:verified} = await readSelected(visible.map(row => row.site));
      if (!active() || !button.isConnected) return;
      const blocked = new Map(verified.filter((row, index) =>
        row.result || !row.report || row.context !== visible[index].context
      ).map(row => [row.site.id, row]));
      if (blocked.size) {
        showSnapshots({snapshots:snapshots.map(row => {
          const next = blocked.get(row.site.id);
          return next || row;
        })});
        exportStatus.textContent = l('Chưa xuất tệp. Kiểm tra nguồn và quyền của các nhà máy rồi thử lại.',
          'File not exported. Check plant sources and access, then try again.');
        return;
      }
      if (schedule) {
        const current = await reportScheduleForPeriod(ui, schedule.id, schedule.period.start);
        if (!active() || !button.isConnected) return;
        if (current?.revision !== schedule.revision) {
          exportStatus.textContent = l('Lịch hoặc kỳ đã thay đổi. Mở lại từ Lịch báo cáo để tải tệp.',
            'The schedule or period changed. Reopen it from Report schedules to download.');
          return;
        }
      }
      download();
    } catch (error) {
      if (active() && button.isConnected) exportStatus.textContent = error.message;
    } finally {
      exporting = false;
    }
  }

  let periods = [], calendarInterval = interval.value;
  function rebuildPeriods() {
    if (schedule) {
      const {start,end} = schedule.period;
      periods = snapshots.length ? [{key:start,start,end,
        partial:snapshots.some(({report}) => reportCalendarDay(report) === end)}] : [];
      const option = e('option',dayLabel(start) + ' – ' + dayLabel(end));
      option.value = start;
      period.replaceChildren(option);
      period.disabled = true;
      render();
      return;
    }
    const previous = period.value;
    const held = calendarInterval === interval.value ? periods.find(item => item.key === previous) : null;
    calendarInterval = interval.value;
    const unique = new Map();
    for (const {report} of snapshots) if (report) {
      for (const item of sourcePeriods(report,interval.value)) unique.set(item.key,item);
    }
    const references = snapshots.map(({report}) => reportCalendarDay(report)).filter(Boolean).sort();
    // A missing plant can't move the selected comparison to a different
    // window. Keep its calendar bounds while waiting for the missing report.
    const incomplete = snapshots.some(({report, result}) => !report || result);
    if (held && incomplete && !unique.has(held.key)) unique.set(held.key,held);
    periods = [...unique.values()].sort((a,b) => a.key.localeCompare(b.key)).map(item => {
      if (incomplete && item.key === held?.key) return held;
      const end = references.find(day => day >= item.start && day < item.end) || item.end;
      return {...item, end, partial:references.includes(end)};
    });
    const labels = periods.map(item => dayLabel(item.start) + ' – ' + dayLabel(item.end));
    if (period.options.length !== periods.length ||
        periods.some((item,index) => period.options[index].value !== item.key ||
          period.options[index].textContent !== labels[index])) {
      period.replaceChildren(...periods.map((item,index) => {
        const option = e('option', labels[index]);
        option.value = item.key; return option;
      }));
      period.value = unique.has(previous) ? previous : periods.at(-1)?.key || '';
    }
    period.disabled = !periods.length;
    render();
  }

  function showCoverage(item, rows, days) {
    const visible = snapshots.filter(entry => entry.result !== 'unavailable');
    coverage.hidden = !visible.length;
    const rowsBySite = new Map(rows.filter(row => row.key === 'generation_kwh').map(row => [row.siteId,row]));
    const facts = visible.map(({site, report, result, context, canFetch}) => {
      const generation = rowsBySite.get(site.id);
      const text = result === 'failed' ? (report ?
        l('Chưa đọc được báo cáo mới. Đang hiện số liệu lần trước.',
          'Report read failed. Showing previous readings.') :
        l('Chưa đọc được báo cáo','Report read failed')) :
        !report ? l('Chưa nhận báo cáo','No report received') :
        !item || !generation || (!generation.received && !numeric(generation.total)) ?
          l('Chưa có sản lượng trong kỳ','No generation figures this period') :
          l('Sản lượng · ','Generation · ') + number(generation.received,0) + '/' + number(days.length,0) +
            l(' ngày có số liệu',' days with readings');
      const fetched = fetchedPeriods.get(site.id);
      const native = !!(schedule && item && context && canFetch && !result && (generation?.received || 0) < days.length);
      return {id:site.id, name:contextBySite.get(site.id).label, text, native,
        canRetry:native || !report || result === 'failed' || (schedule && !completePlants.has(site.id)),
        periodNote:periodErrors.get(site.id) || (fetched ? (fetched.daily_energy.length ?
          l('Đã đọc kỳ này từ hãng.', 'This period was read from the vendor.') :
          l('Hãng chưa trả số liệu cho kỳ này.', 'The vendor returned no readings for this period.')) : ''),
        total:generation?.received === 0 && numeric(generation?.total) ?
          l('Có tổng từ hãng cho đúng kỳ','Vendor total available for this interval') : ''};
    });
    const signature = JSON.stringify([busy, retrying, facts]);
    if (signature === coverageRows.dataset.content) return;
    coverageRows.dataset.content = signature;
    const focusedSite = document.activeElement?.closest('[data-coverage-site]');
    const focusId = coverageRows.contains(focusedSite) ? focusedSite.dataset.coverageSite : null;
    coverageRows.replaceChildren(...facts.map(({id, name, text, total, canRetry, native, periodNote}) => {
      const entry = div('multi-report-coverage-row', e('strong', name), e('span',text,'small muted'),
        total ? e('small',total,'muted') : null);
      entry.dataset.coverageSite = id;
      entry.tabIndex = -1;
      if (canRetry) {
        const label = native ? l('Đọc kỳ từ hãng', 'Read period from vendor') : l('Thử lại', 'Retry');
        const retry = e('button', retrying === id ? l('Đang đọc…', 'Reading…') : label, 'secondary');
        retry.type = 'button';
        retry.disabled = busy;
        retry.setAttribute('aria-label', (native ? l('Đọc kỳ từ hãng cho ', 'Read vendor period for ') :
          l('Thử lại báo cáo cho ', 'Retry report for ')) + name);
        retry.onclick = () => native ? fetchEnergyPeriod(id) : refresh(id);
        entry.append(retry);
      }
      if (periodNote) {
        const note = e('small', periodNote, 'muted');
        note.setAttribute('role', 'status');
        entry.append(note);
      }
      return entry;
    }));
    if (focusId) {
      const entry = [...coverageRows.children].find(node => node.dataset.coverageSite === focusId);
      (entry?.querySelector('button:enabled') || entry || coverage.querySelector('summary')).focus({preventScroll:true});
    }
  }

  function render() {
    const item = periods.find(value => value.key === period.value);
    if (!item) {
      plantsWithReadings.clear();
      completePlants.clear();
      updateReview();
      showCoverage(null, [], []);
      rendered = null;
      output.replaceChildren(...(snapshots.length ? [e('p',
        l('Kỳ này chưa có số liệu thống kê.', 'No statistics for this interval.'), 'muted')] : []));
      return;
    }
    const display = snapshots.map(row => ({...row, report:reportForPeriod(row)}));
    const metrics = energyMetrics(display.some(({report}) =>
      numeric(report?.periods?.[interval.value]?.self_use_kwh) ||
      report?.daily_energy?.some(row => numeric(row.self_use_kwh))));
    const days = [...new Set([item.start.slice(0,7),item.end.slice(0,7)])]
      .flatMap(month => calendarModel([], month, 'generation_kwh', null).days.map(({key}) => key))
      .filter(day => day >= item.start && day <= item.end);
    const rows = display.filter(({report}) => report).flatMap(({site,report}) =>
      makeRows(report,item,interval.value,metrics).map(row => ({...row, siteId:site.id,
        context:contextBySite.get(site.id),
      })));
    plantsWithReadings = new Set(rows.filter(row => row.received || (mode.value === 'total' && numeric(row.total)))
      .map(row => row.siteId));
    completePlants = new Set(rows.filter(row => row.key === 'generation_kwh' && row.received === days.length)
      .map(row => row.siteId));
    if (schedule && completePlants.size !== selected.size && coverageRows.childElementCount === 0) coverage.open = true;
    showCoverage(item, rows, days);
    updateReview();
    const signature = JSON.stringify([item, mode.value, rows]);
    if (rendered === signature) return;
    rendered = signature;
    const summary = mode.value === 'total' ? l('Tổng theo kỳ','Period total') : l('Trung bình có mẫu','Observed average');
    const summarize = row => mode.value === 'total' ? row.total : row.average;
    const withSummary = mode.value !== 'off';
    const matrix = timeMatrix(ui, {
      table:l('So sánh báo cáo trạm','Station report comparison'), metric:l('Chỉ số (kWh)','Metric (kWh)'),
      previous:l('Ngày trước','Earlier dates'), next:l('Ngày sau','Later dates'),
      range:(first,last,total) => first + '–' + last + ' / ' + total,
      ...(withSummary ? {summary} : {}),
    }, days.map(dayLabel), rows.map(row => [row.label, index => number(row.values[index],2),
      withSummary ? number(summarize(row),2) + (mode.value === 'average' && row.received ? ' · ' +
        number(row.received,0) + ' ' + l('ngày','days') : '') : undefined,
      row.context.label]), () => {});
    const headers = [l('Nhà máy','Plant'), l('Hãng','Vendor'), l('Mã nhà máy','Plant ID'),
      l('Chỉ số (kWh)','Metric (kWh)'), ...(withSummary ? [summary] : []),
      l('Số ngày có số liệu','Days with readings'), ...days];
    const exportRow = row => [row.context.name,row.context.vendor,row.siteId,row.label,
      ...(withSummary ? [summarize(row)] : []),row.received,...row.values];
    const filename = 'station-comparison-' + item.start;
    const save = ui.btn('', () => exportResult(save,
      () => downloadVendorSeries(filename + '.csv', headers, rows.map(exportRow))), 'secondary');
    save.dataset.reportExport = 'csv';
    save.append(icon('download'), e('span', l('Tải CSV','Download CSV')));

    const exportable = [...new Set(rows.filter(row => row.received || (withSummary && numeric(summarize(row))))
      .map(row => row.siteId))];
    save.disabled = !exportable.length;
    const workbook = ui.btn('', () => exportResult(workbook, () => {
      const columns = [l('Từ ngày','Start date'), l('Đến ngày','End date'), ...headers];
      const sheets = exportable.map((id, index) => ({
        name:l('Nhà máy','Plant') + ' ' + number(index + 1,0),
        columns,
        rows:rows.filter(row => row.siteId === id).map(row => [item.start,item.end,...exportRow(row)]),
      }));
      downloadBlob(filename + '_' + item.end + '.xlsx', reportWorkbook(sheets));
    }), 'secondary');
    workbook.dataset.reportExport = 'excel';
    workbook.disabled = !exportable.length;
    workbook.append(icon('download'), e('span', l('Tải Excel theo nhà máy','Download Excel by plant')));
    const bundle = ui.btn('', () => exportResult(bundle, () => {
      const files = exportable.map((id,index) => {
        const context = contextBySite.get(id);
        const label = (context.name + '-' + context.vendor).normalize('NFC')
          .replace(/[^\p{L}\p{N}\p{M}]+/gu, '-').replace(/^-+|-+$/g, '').slice(0,72);
        return {
          name: [index + 1, label || 'plant', item.start].join('-') + '.csv',
          text: vendorSeriesCsv(headers, rows.filter(row => row.siteId === id).map(exportRow)),
        };
      });
      downloadBlob(filename + '.zip', reportZip(files));
    }), 'secondary');
    bundle.dataset.reportExport = 'zip';
    bundle.disabled = !exportable.length;
    bundle.append(icon('download'), e('span', l('Tải ZIP theo nhà máy','Download ZIP by plant')));
    const explanation = mode.value === 'total' ? l(
      'Tổng chỉ hiện khi có đủ số liệu cho đúng khoảng ngày đã chọn.',
      'Totals are shown when data covers the selected dates.') : l(
      'Dữ liệu theo ngày lịch của từng nhà máy.',
      'Readings follow each plant’s calendar dates.');
    const partial = item.partial ? l(' Ngày cuối có thể chưa đủ số liệu.', ' The last day may be incomplete.') : '';
    const viewportFocused = document.activeElement === output.querySelector('.wide-table');
    const focusedExport = output.contains(document.activeElement) && document.activeElement.dataset.reportExport;
    const contents = document.createDocumentFragment();
    const exportNote = exportable.length < selected.size ? e('small', exportable.length + ' / ' + selected.size +
      ' ' + l('nhà máy có số liệu để xuất Excel hoặc ZIP','plants have data for Excel or ZIP export'), 'muted') : null;
    if (withSummary) {
      const generation = rows.filter(row => row.key === 'generation_kwh');
      const maximum = Math.max(1, ...generation.map(row => summarize(row) ?? 0));
      const bars = div('comparison-generation');
      bars.append(e('h3', l('Sản lượng theo nhà máy','Generation by plant') + ' · ' + summary));
      for (const row of generation) {
        const value = summarize(row), meter = e('meter');
        meter.min = 0; meter.max = maximum;
        meter.setAttribute('aria-label',row.context.label);
        meter.hidden = !numeric(value);
        if (!meter.hidden) meter.value = value;
        bars.append(div('comparison-bar', e('span',row.context.label), meter,
          e('strong',numeric(value) ? number(value,2) + ' kWh' : '—')));
      }
      contents.append(bars);
    }
    contents.append(div('multi-report-result-heading', e('span', explanation + partial, 'small muted'),
      div('inverter-report-actions', workbook, save, bundle, exportNote)), matrix);
    replaceKeepingTablePosition(output, contents);
    if (viewportFocused) matrix.querySelector('.wide-table').focus({preventScroll:true});
    if (focusedExport) {
      const matching = {zip:bundle, excel:workbook, csv:save}[focusedExport];
      (matching && !matching.disabled ? matching : save).focus({preventScroll:true});
    }
  }
  search.oninput = drawPicker;
  interval.onchange = rebuildPeriods;
  period.onchange = mode.onchange = render;
  if (schedule) rebuildPeriods();
  drawPicker();
  return root;
}
