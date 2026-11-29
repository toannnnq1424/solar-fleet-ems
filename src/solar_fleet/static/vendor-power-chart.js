import {powerPanels} from './station-power-panels.js';
export {powerAxis,stationDayBounds} from './station-power-panels.js';
import { l, errorText } from './i18n.js';
import { readVendorSnapshot, readingAccessRevoked, readingEventApplies, stationOverviewPresentation } from './vendor-live-panel.js';
import { comparisonEntry } from './comparison-workspace.js';
import { replaceKeepingTablePosition } from './wide-table.js';
import { reportCalendarDay } from './energy-summary.js';

// Keep one unsaved vendor day per view across remounts, bounded across all views.
// Reads never renew expiry. Preferences contain selections, never samples.
const unsavedHistory = new Map();
const unsavedHistoryTTL = 600000, unsavedHistoryViews = 8;
function expireUnsavedHistory() {
  const now = performance.now();
  for (const [key, entry] of unsavedHistory) {
    if (now - entry.createdAt >= unsavedHistoryTTL) unsavedHistory.delete(key);
  }
}
function rememberUnsavedDay(choice, report, owner) {
  expireUnsavedHistory();
  unsavedHistory.delete(choice);
  while (unsavedHistory.size >= unsavedHistoryViews) unsavedHistory.delete(unsavedHistory.keys().next().value);
  unsavedHistory.set(choice, {report:{...report, power_curve:(report.power_curve || []).slice(0,1500)},
    owner, createdAt:performance.now()});
}

// Rendering a workspace can involve async work before its DOM is attached.
// Restore history only on mount; retire replies when that particular view leaves.
if (!customElements.get('solar-station-history')) {
  customElements.define('solar-station-history', class extends HTMLElement {
    connectedCallback() { this.onHistoryMount?.(); }
    disconnectedCallback() { this.onHistoryUnmount?.(); }
  });
}

// Historical selection never replaces live power or source freshness elsewhere.
export function vendorPowerHistory(ui, report, siteId, {scope: viewKey, readLive} = {}) {
  const {div, e, btn, api, select, field} = ui;
  if (!siteId || !api || !select || !field) return vendorPowerChart(ui, report);
  const root = e('solar-station-history', '', 'stack station-history-panel');
  const prefs = (ui.state.stationHistoryPrefs ||= {});
  const key = siteId + ':' + (viewKey || ((ui.state.page || '') + ':' + (ui.state.tab || '')));
  const choice = prefs[key] ||= {day:null, mode:'latest', chart:{}};
  choice.chart ||= {};
  if (ui.state.page === 'reports') choice.chart.matrix ??= true;
  choice.historyDay ||= choice.day;
  const scope = () => JSON.stringify([ui.state.site, ui.state.page, ui.state.section, ui.state.tab, location.hash]);
  const initialScope = scope();
  const inScope = () => root.isConnected && scope() === initialScope;
  const canFetch = () => ui.state.me?.user?.role === 'Administrator' &&
    ui.state.me.user.site_ids?.includes('*');
  const principal = () => ui.state.me?.user?.id ?? ui.state.me?.user;
  const rememberedDay = () => {
    expireUnsavedHistory();
    const cached = unsavedHistory.get(choice);
    if (!canFetch() || (cached && cached.owner !== principal())) {
      unsavedHistory.clear(); return null;
    }
    return cached?.report || null;
  };
  let latestReport = report;
  let activeData=report, tariff=null, tariffRevision=0, tariffSnapshotDay=null, tariffBusy=false;
  const tariffOwner=principal();
  const tariffDay=()=>choice.mode==='history' ? choice.day : reportCalendarDay(latestReport);
  const tariffFetch=btn(l('Lấy giá điện','Load tariffs'),fetchTariff,'secondary');tariffFetch.hidden=true;
  const tariffStatus=e('p','','small muted');tariffStatus.setAttribute('role','status');
  const chart = data => {
    activeData=data;
    queueMicrotask(()=>{if(inScope())loadTariffSnapshot();});
    return vendorPowerChart(ui,{...data,tariff_curve:tariff?.day===reportCalendarDay(data)?tariff:null},choice.chart);
  };
  const tariffCurrent=(rev,day)=>inScope() && principal()===tariffOwner && rev===tariffRevision && day===tariffDay();
  function showTariffs() {
    if(reportCalendarDay(activeData)===tariffDay())replaceKeepingTablePosition(content,chart(activeData));
  }
  async function loadTariffSnapshot() {
    const day=tariffDay();if(!day || tariffSnapshotDay===day)return;
    tariffSnapshotDay=day;tariff=null;tariffFetch.hidden=true;tariffStatus.textContent='';
    const rev=++tariffRevision;
    try {
      const data=await api('/sites/'+encodeURIComponent(siteId)+'/tariff-curve?day='+encodeURIComponent(day));
      if(!tariffCurrent(rev,day))return;
      tariff=data.tariff_curve;tariffFetch.hidden=data.fetch_available!==true || day<data.fetch_min_day || day>data.fetch_max_day;
      // An empty optional tariff lookup leaves the displayed curve unchanged.
      // Replacing its SVG would clear the active keyboard inspection.
      if(tariff)showTariffs();
    } catch { /* Optional local cache cannot replace the selected power day. */ }
  }
  async function fetchTariff() {
    const day=tariffDay();if(tariffBusy || !day)return;
    const rev=++tariffRevision;tariffBusy=true;
    tariffStatus.textContent=l('Đang lấy giá điện…','Loading tariffs…');
    try {
      const data=await api('/sites/'+encodeURIComponent(siteId)+'/tariff-curve/fetch',{day});
      if(!tariffCurrent(rev,day))return;
      tariff=data;tariffStatus.textContent='';showTariffs();
    } catch(error) {
      if(tariffCurrent(rev,day)) {
        tariff=null;showTariffs();
        tariffStatus.textContent=l('Chưa lấy được giá điện. ','Tariffs unavailable. ')+errorText(error.code || 'station_history_read_cooldown');
      }
    } finally {tariffBusy=false;}
  }
  const content = div('station-history-content');
  // A restored archive choice must never briefly display the live snapshot.
  if (choice.mode !== 'history' && !choice.day) content.append(chart(latestReport));
  content.setAttribute('aria-busy', 'false');
  const status = e('p', '', 'small muted'); status.setAttribute('role', 'status');
  const expiryNote = e('p', l('Dữ liệu tạm hết hạn sau 10 phút kể từ lúc tải; tải lại từ hãng cần thao tác chủ động.',
    'Temporary data expires 10 minutes after fetching; fetching again requires an explicit action.'), 'field-help');
  expiryNote.hidden = true;
  const picker = select([], ''); picker.hidden = true;
  const pickerField = field(l('Ngày đã lưu', 'Archived day'), picker); pickerField.hidden = true;
  let revision = 0, liveRevision = 0, timer, recovery, liveBusy = false, deferred = false;
  let savedDates = [], fetchAvailable = false, fetchBusy = false, fetchRevision;
  const fetchDay = e('input'); fetchDay.type = 'date'; fetchDay.required = true;
  fetchDay.value = choice.fetchDay || '';
  const fetchField = field(l('Ngày cần tải', 'Day to fetch'), fetchDay);
  const fetchButton = btn(l('Tải từ hãng', 'Fetch from vendor'), fetchVendorDay, 'primary');
  const fetchDetail = e('details', '', 'energy-source-detail station-history-fetch');
  fetchDetail.hidden = true;
  fetchDetail.append(e('summary', l('Tải ngày từ hãng', 'Fetch a day from vendor')),
    div('energy-history-controls', div('energy-history-filters', fetchField, fetchButton)));
  const showFetch = () => {
    fetchDetail.hidden = choice.mode !== 'history' || !fetchAvailable || !canFetch();
    fetchDetail.open = !fetchDetail.hidden && choice.fetchOpen === true;
    // A collector render may replace the entire card during date entry.
    // Restore focus only if the user has not moved to another control meanwhile.
    if (fetchDetail.open && choice.fetchFocus && inScope() &&
        [document.body, document.documentElement].includes(document.activeElement)) {
      fetchDay.focus({preventScroll:true});
    }
  };
  fetchDetail.ontoggle = () => {
    if (inScope() && !fetchDetail.hidden && canFetch()) choice.fetchOpen = fetchDetail.open;
  };
  const rememberFetchFocus = event => { choice.fetchFocus = event.target === fetchDay; };
  const notSaved = (data = rememberedDay()) => data?.archive_state === 'DISABLED'
    ? l('Dữ liệu tạm từ hãng · không lưu lịch sử trên máy; không có lịch sử ngoại tuyến.',
      'Temporary vendor data · history is not saved locally; no offline history.')
    : l('Đã tải từ hãng · chưa lưu vào lịch sử.', 'Fetched from vendor · not saved to history.');
  function setAvailability(result) {
    fetchAvailable = result.fetch_available === true;
    if (result.source === 'VENDOR_ON_DEMAND' || result.archive_state === 'DISABLED') {
      history.textContent = l('Lịch sử từ hãng', 'Vendor history');
    } else {
      history.textContent = l('Lịch sử đã lưu', 'Saved history');
    }
    for (const [attribute, value] of [['min', result.fetch_min_day], ['max', result.fetch_max_day]]) {
      if (value) fetchDay.setAttribute(attribute, value); else fetchDay.removeAttribute(attribute);
    }
    showFetch();
  }
  function setPicker(day) {
    const dates = [...new Set([...savedDates, ...(day ? [day] : [])])].sort().reverse();
    picker.replaceChildren(...dates.map(value => {
      const suffix = rememberedDay()?.archive_state === 'DISABLED' ? l(' · bản tạm', ' · temporary') :
        l(' · chưa lưu', ' · not saved');
      const option = e('option', value + (value === day && choice.unsaved ? suffix : ''));
      option.value = value; return option;
    }));
    picker.value = day || ''; picker.hidden = false; pickerField.hidden = !dates.length;
    const label = choice.unsaved || (day && !savedDates.includes(day))
      ? l('Ngày đang xem', 'Selected day') : l('Ngày đã lưu', 'Archived day');
    const caption = pickerField.querySelector('span');
    if (caption) caption.textContent = label;
    // Also support callers whose field primitive uses aria-label directly.
    if (picker.hasAttribute('aria-label')) picker.setAttribute('aria-label', label);
  }
  const expanded = () => root.closest('.card')?.dataset.expanded === 'true';
  const independentlyLive = () => {
    if (root.closest('[inert], [hidden]')) return false;
    if (expanded()) return true;
    // A focused filter/dialog may hold the whole workspace render. This mounted
    // read-only chart must still consume current collector receipts itself.
    const box = root.getBoundingClientRect();
    return box.bottom > 0 && box.top < innerHeight && box.width > 0;
  };
  const updateNote = () => {
    if (choice.unsaved && !rememberedDay()) {
      choice.unsaved = false;
      if (choice.mode === 'history') {
        content.replaceChildren(); setPicker(choice.day);
        status.textContent = l('Dữ liệu tạm đã hết hạn hoặc không còn khả dụng. Chọn “Tải từ hãng” để tải lại; không có lịch sử ngoại tuyến.',
          'Temporary data expired or is no longer available. Choose “Fetch from vendor” to fetch again; no offline history.');
      }
    }
    expiryNote.hidden = choice.mode !== 'history' || !choice.unsaved;
    const panel = root.closest('.card');
    if (!panel) return;
    panel.classList.add('live-chart-panel');
    const note = panel.querySelector('.panel-snapshot-note');
    if (note) note.textContent = choice.mode === 'history'
      ? (choice.unsaved ? notSaved() : savedDates.includes(choice.day)
        ? l('Đang xem ngày đã lưu.', 'Viewing an archived day.') : l('Đang xem lịch sử.', 'Viewing history.'))
      : l('Tự cập nhật từ bộ thu thập.', 'Updates automatically from the collector.');
  };
  root.updateLatest = next => {
    latestReport = next;
    if (choice.mode !== 'history' && !content.contains(document.activeElement))
      replaceKeepingTablePosition(content, chart(latestReport));
  };
  async function refreshLive() {
    updateNote();
    if (!inScope() || !independentlyLive() || document.hidden || choice.mode === 'history' || liveBusy ||
        content.contains(document.activeElement)) return;
    liveBusy = true;
    const request = liveRevision;
    try {
      const result = await (readLive ? readLive() : readVendorSnapshot(api, siteId));
      if (!inScope() || document.hidden || content.contains(document.activeElement) ||
          !independentlyLive() || request !== liveRevision || choice.mode === 'history') return;
      root.updateLatest(stationOverviewPresentation(result) || null);
      status.textContent = result.vendor_overview_pending && !result.vendor_report?.power_curve?.length
        ? l('Đang chờ lượt đọc công suất từ hãng.', 'Waiting for the next vendor power read.') : '';
    } catch (error) {
      if (inScope() && request === liveRevision && choice.mode !== 'history') {
        if (readingAccessRevoked(error)) { latestReport=null; content.replaceChildren(chart(null)); }
        status.textContent = l('Chưa cập nhật được: ', 'Update unavailable: ') + error.message;
      }
    } finally {
      liveBusy = false;
      if (deferred && root.isConnected) {
        deferred = false; clearTimeout(recovery); recovery = setTimeout(refreshLive, 0);
      }
    }
  }
  const recover = () => {
    ++liveRevision; clearTimeout(recovery); deferred = liveBusy;
    recovery = setTimeout(refreshLive, 0);
  };
  const leaveChart = event => { if (content.contains(event.target)) recover(); };
  const onReadings = event => { if (readingEventApplies(event, siteId)) recover(); };
  const current = btn(l('Mới nhất', 'Latest'), () => {
    ++revision; ++liveRevision; deferred = liveBusy;
    choice.day = null; choice.mode = 'latest'; pickerField.hidden = true; status.textContent = '';
    showFetch();
    content.setAttribute('aria-busy', 'false'); retry.hidden = true;
    content.replaceChildren(chart(latestReport));
    current.setAttribute('aria-pressed', 'true'); history.setAttribute('aria-pressed', 'false');
    refreshLive();
  }, 'secondary');
  const history = btn(report?.persistent_history === false ? l('Lịch sử từ hãng', 'Vendor history') :
    l('Lịch sử đã lưu', 'Saved history'), () => load(choice.day || choice.historyDay), 'secondary');
  const retry = btn(l('Thử lại', 'Retry'), () => load(choice.day), 'secondary');
  retry.hidden = true;
  current.setAttribute('aria-pressed', 'true'); history.setAttribute('aria-pressed', 'false');
  async function load(day) {
    const request = ++revision;
    ++liveRevision;
    choice.mode = 'history'; choice.day = day || null;
    choice.unsaved = !!day && rememberedDay()?.day === day;
    showFetch();
    updateNote();
    current.setAttribute('aria-pressed', 'false'); history.setAttribute('aria-pressed', 'true');
    // Date selection and data are atomic: never leave another day's chart/table
    // beneath the newly selected date, including transient errors and retries.
    content.replaceChildren(); content.setAttribute('aria-busy', 'true'); retry.hidden = true;
    status.textContent = l('Đang đọc lịch sử…', 'Loading history…') + (day ? ' · ' + day : '');
    try {
      const result = await api('/sites/' + encodeURIComponent(siteId) + '/station-history' +
        (day ? '?day=' + encodeURIComponent(day) : ''));
      if (request !== revision || !inScope()) return;
      setAvailability(result);
      savedDates = result.available_dates || [];
      choice.day = result.day || day || null; choice.historyDay = choice.day;
      const unsaved = rememberedDay();
      choice.unsaved = !!unsaved && unsaved.day === choice.day;
      setPicker(choice.day); updateNote();
      current.setAttribute('aria-pressed', 'false'); history.setAttribute('aria-pressed', 'true');
      content.replaceChildren(chart(choice.unsaved ? unsaved : result));
      status.textContent = choice.unsaved ? notSaved() : result.archive_state === 'DISABLED'
        ? l('Không lưu lịch sử trên máy. Không có lịch sử ngoại tuyến; chọn ngày và tải từ hãng để xem.',
          'History is not saved locally. No offline history; choose a day and fetch from vendor to view it.')
        : result.truncated
        ? l('Đã chạm giới hạn truy vấn; kết quả có thể thiếu mốc đã lưu.', 'Query limit reached; some saved samples may be missing.')
        : l('Lịch sử đã thu thập · khoảng trống là thời điểm chưa có số liệu.', 'Collected history · gaps indicate missing readings.');
    } catch (error) {
      if (request !== revision || !inScope()) return;
      if (readingAccessRevoked(error)) {
        latestReport = null; unsavedHistory.clear(); fetchAvailable = false; showFetch();
      }
      content.replaceChildren(); retry.hidden = false;
      status.textContent = l('Chưa tải được lịch sử', 'History unavailable') + (day ? ' · ' + day : '') + ': ' + error.message;
    } finally {
      if (request === revision && inScope()) content.setAttribute('aria-busy', 'false');
    }
  }
  async function fetchVendorDay() {
    // Only this explicit action may POST. Retry, mount and restore use load().
    if (fetchBusy || !fetchAvailable || !canFetch() || !inScope() || choice.mode !== 'history' || !fetchDay.reportValidity()) return;
    const day = fetchDay.value, request = ++revision, owner = principal();
    fetchRevision = request; fetchBusy = true; fetchButton.disabled = true;
    ++liveRevision;
    choice.day = day; choice.historyDay = day; choice.fetchDay = day; choice.unsaved = false;
    content.replaceChildren(); content.setAttribute('aria-busy', 'true'); retry.hidden = true;
    setPicker(day); updateNote();
    status.textContent = l('Đang tải từ hãng…', 'Fetching from vendor…') + ' · ' + day;
    try {
      const result = await api('/sites/' + encodeURIComponent(siteId) + '/station-history/fetch', {day});
      if (request !== revision || !inScope() || !canFetch() || owner !== principal() || fetchDay.value !== day) return;
      setAvailability({...result, fetch_available:Object.hasOwn(result, 'fetch_available') ? result.fetch_available : fetchAvailable});
      choice.day = result.day || day; choice.historyDay = choice.day;
      choice.unsaved = result.archived !== true || ['BACKPRESSURE', 'DISABLED'].includes(result.archive_state);
      savedDates = [...new Set([...savedDates, ...(result.available_dates || []),
        ...(choice.unsaved ? [] : [choice.day])])];
      if (choice.unsaved) rememberUnsavedDay(choice, result, owner); else unsavedHistory.delete(choice);
      setPicker(choice.day); updateNote();
      content.replaceChildren(chart(result));
      status.textContent = choice.unsaved ? notSaved(result) :
        l('Đã tải từ hãng · đã lưu vào lịch sử.', 'Fetched from vendor · saved to history.');
    } catch (error) {
      if (request !== revision || !inScope()) return;
      if (readingAccessRevoked(error)) {
        latestReport = null; unsavedHistory.clear(); fetchAvailable = false; showFetch();
      }
      content.replaceChildren(); retry.hidden = false;
      status.textContent = l('Chưa tải được từ hãng', 'Vendor fetch unavailable') + ' · ' + day + ': ' +
        errorText(error.code || error.message);
    } finally {
      fetchBusy = false; fetchButton.disabled = false;
      if (request === revision && inScope()) content.setAttribute('aria-busy', 'false');
    }
  }
  fetchDay.oninput = () => {
    choice.fetchDay = fetchDay.value;
    if (fetchBusy && fetchRevision === revision) {
      ++revision; content.setAttribute('aria-busy', 'false'); retry.hidden = true;
      status.textContent = l('Chọn “Tải từ hãng” để tải ngày này.', 'Choose “Fetch from vendor” to load this day.');
    }
  };
  picker.onchange = () => load(picker.value);
  root.append(div('power-chart-toolbar station-history-toolbar',
    div('power-chart-actions segmented-controls', current, history), pickerField,
    div('power-chart-actions',tariffFetch,comparisonEntry(ui, 'site', siteId))), tariffStatus, fetchDetail, status, expiryNote, retry, content);
  root.onHistoryMount = () => {
    document.addEventListener('focusin', rememberFetchFocus);
    loadTariffSnapshot();
    updateNote();
    if (choice.mode === 'history' || choice.day) load(choice.day);
    clearInterval(timer); timer = setInterval(refreshLive, 15000);
    document.addEventListener('panel-expansion-change', recover);
    document.addEventListener('visibilitychange', recover);
    document.addEventListener('solar-readings-ready', onReadings);
    root.addEventListener('focusout', leaveChart);
  };
  root.onHistoryUnmount = () => {
    // Capture native state synchronously; its queued toggle may arrive after removal.
    if (!fetchDetail.hidden && canFetch()) {
      choice.fetchOpen = fetchDetail.open;
      choice.fetchDay = fetchDay.value;
    }
    if (scope() !== initialScope) choice.fetchFocus = false;
    ++revision; ++liveRevision; deferred = false; clearInterval(timer); clearTimeout(recovery);
    ++tariffRevision;tariff=null;
    document.removeEventListener('focusin', rememberFetchFocus);
    document.removeEventListener('panel-expansion-change', recover);
    document.removeEventListener('visibilitychange', recover);
    document.removeEventListener('solar-readings-ready', onReadings);
    root.removeEventListener('focusout', leaveChart);
  };
  return root;
}
// Reused by all vendor station views; no vendor request or command in renderer.
export function vendorPowerChart(ui, report, prefs={}) { return powerPanels(ui,report,prefs); }
