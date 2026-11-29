import { energyFlowCard, flowState } from './energy-flow.js';
import { measurementChart, multiMeasurementChart } from './measurement-chart.js';
import { renderControlMainWorkspace, controlCapabilityPreview } from './control-workspace.js';
import { renderScheduleMainWorkspace } from './schedule-workspace.js';
import { renderReportWorkspace } from './report-workspace.js';
import { renderJournalMainWorkspace } from './journal-workspace.js';
import { renderIncidentWorkspace } from './incident-workspace.js';
import { vendorAlarmHistory } from './vendor-alarm-history.js';
import { l, t, number, date } from './i18n.js';
import { icon } from './icons.js';
import { plantMedia } from './plant-media.js';
import { percentageGauge } from './ui-visuals.js';
import { reportedNotice, reportedFlow, reportedPower, inverterSource, inverterReadingLabel, inverterCounts } from './vendor-report.js';
import { energyHistoryPanel } from './energy-calendar.js';
import { equipmentPower, equipmentSoc } from './device-report.js';
import { lastVendorMeasurement, receiptView, stationPowerReport, vendorClockState, vendorReceiptFresh } from './vendor-freshness.js';
import { collectionCoverage } from './collection-coverage.js';
import { equipmentDisplayStatus, paintStatusBadge, plantConnectionDisplay, plantDisplayStatus, statusView } from './account-connection-state.js';
import { energySummary, energyPeriodsWithWeek } from './energy-summary.js';
import { plantInverterHistory, useStationPower } from './plant-inverter-history.js';
import { vendorPowerHistory } from './vendor-power-chart.js';
import { attachVendorRefresh, readVendorSnapshot, stationOverviewPresentation, stationOverviewReader } from './vendor-live-panel.js';
import { equipmentCatalog } from './equipment-labels.js';
import { equipmentModel } from './reported-identity.js';
import { inverterEnergyPanel, singleInverterDay } from './inverter-energy.js';
import { expandedPanel } from './panel-expand.js';

// Presentation-only state for the current plant. Never persists customer readings.
let overviewPreference = {};

let trendSequence = 0;
let weatherPopoverSequence = 0;
function plantTrends(ctx, siteId, report, powerCard) {
  const {e, div} = ctx;
  const label = l('Lịch sử vận hành', 'Operating history');
  const root = div('plant-trends');
  const list = div('plant-trends-tabs');
  list.setAttribute('role', 'tablist');
  list.setAttribute('aria-label', label);
  const power = div('plant-trends-panel', powerCard);
  const preference = JSON.stringify([ctx.state.me?.user?.id, siteId]);
  const historyCard = energyHistoryPanel(ctx, report, preference, siteId, {embedded:true});
  historyCard.classList.add('dashboard-energy-history');
  const prefix = 'plant-trends-' + ++trendSequence;
  if (ctx.state.plantTrendView?.scope !== preference) ctx.state.plantTrendView = {scope:preference, selected:0};
  const view = ctx.state.plantTrendView;
  const choices = [l('Công suất', 'Power'), l('Điện năng', 'Energy'), l('Bản đồ nhiệt', 'Heatmap')];
  const panels = [power, div('plant-trends-panel'), div('plant-trends-panel')];
  const tabs = choices.map((title, index) => {
    const tab = e('button', title);
    tab.type = 'button';
    tab.id = prefix + '-tab-' + index;
    tab.dataset.trendView = String(index);
    const panel = panels[index];
    panel.id = prefix + '-panel-' + index;
    panel.setAttribute('role', 'tabpanel');
    panel.setAttribute('aria-labelledby', tab.id);
    tab.setAttribute('role', 'tab');
    tab.setAttribute('aria-controls', panel.id);
    tab.onclick = () => selectView(index);
    tab.onkeydown = event => {
      const offsets = {ArrowRight:1, ArrowLeft:-1};
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 :
        Object.hasOwn(offsets, event.key) ? (index + offsets[event.key] + tabs.length) % tabs.length : null;
      if (next === null) return;
      event.preventDefault();
      selectView(next);
      tabs[next].focus();
    };
    return tab;
  });
  function selectView(index) {
    view.selected = index;
    for (const [i, tab] of tabs.entries()) {
      tab.setAttribute('aria-selected', String(i === index));
      tab.tabIndex = i === index ? 0 : -1;
    }
    for (const [i, panel] of panels.entries()) panel.hidden = panel.inert = i !== index;
    if (index !== 0) {
      if (historyCard.parentElement !== panels[index]) panels[index].append(historyCard);
      historyCard.selectEnergyView(index === 2 ? 'calendar' : 'bars');
    }
  }
  list.append(...tabs);
  root.append(list, ...panels);
  selectView(view.selected);
  return root;
}

function quickActions(ctx, siteId, items, presets, prefs) {
  const {div, e, p, btn} = ctx;
  const equipment = equipmentCatalog(items);
  const content = div('overview-action-preview');
  const tabs = div('overview-action-tabs');
  let revision = 0;
  async function show(key) {
    prefs.action = key;
    const current = ++revision;
    for (const button of tabs.children) button.setAttribute('aria-pressed', String(button.dataset.action === key));
    content.replaceChildren();
    if (key === 'control') {
      const selection = items.some(d => d.id === prefs.device) ? prefs.device :
        (equipment.find(r => /INVERTER|ENERGY_STORAGE_INTEGRATED_CABINET/.test(r.device.type || '')) || equipment[0])?.device.id;
      const picker = ctx.select(equipment.map(r => [r.device.id, r.label]), selection);
      const preview = div('overview-control-preview');
      let request = 0;
      async function inspect() {
        const attempt = ++request;
        prefs.device = picker.value;
        preview.replaceChildren(p(l('Đang đọc khả năng điều khiển…', 'Loading control capability…'), 'small muted'));
        try {
          const result = await controlCapabilityPreview(ctx, picker.value);
          if (current === revision && attempt === request) preview.replaceChildren(result);
        } catch (error) {
          if (current === revision && attempt === request) preview.replaceChildren(
            p(error.message, 'bad'), btn(l('Thử lại', 'Retry'), inspect, 'secondary'));
        }
      }
      picker.onchange = inspect;
      picker.disabled = !items.length;
      const open = btn(l('Xem bảng điều khiển', 'Inspect device controls'), () => ctx.deviceDetail(picker.value, 'control'), 'secondary');
      open.disabled = !items.length;
      content.append(ctx.field(l('Thiết bị cần xem', 'Device to inspect'), picker), preview, open);
      if (items.length) inspect();
      const modes = div('overview-preset-list');
      for (const preset of presets) modes.append(div('overview-preset', e('b', preset.label),
        e('span', preset.can_actuate ? l('Cần kiểm tra theo thiết bị', 'Requires device checks') : l('Chưa được phép áp dụng', 'Not enabled'), 'small muted'),
        p(preset.reason || l('Kiểm tra quyền tại bảng điều khiển thiết bị.', 'Check permissions in the device controls.'))));
      if (presets.length) {
        const details = e('details');
        details.open = !!prefs.modesOpen;
        details.ontoggle = () => { prefs.modesOpen = details.open; };
        details.append(e('summary', l('Chế độ vận hành & điều kiện', 'Operating modes & prerequisites')), modes);
        content.append(details);
      }
    } else if (key === 'schedules') {
      const rows = (ctx.state.ops?.schedule || []).filter(row => row.site_id === siteId);
      content.append(p(l('Lịch đã lưu trong SolarOne; không đồng nghĩa lịch đang chạy trên inverter.', 'Schedules saved in SolarOne; this does not mean they are running on the inverter.')));
      if (!rows.length) content.append(p(l('Chưa có lịch cho nhà máy này.', 'No saved schedule for this plant.'), 'overview-empty-copy'));
      for (const row of rows) content.append(div('overview-schedule-row', e('b', row.name || row.id),
        e('span', String(row.slots?.length || 0) + l(' khung giờ', ' time slots'), 'muted'),
        ctx.operator() ? btn(l('Xem bản nháp', 'Inspect draft'), () => ctx.scheduleForm(row), 'link') : null));
      if (ctx.operator()) content.append(btn(l('Tạo lịch nháp', 'Create schedule draft'), () => ctx.scheduleForm(), 'secondary'));
    } else {
      content.append(p(l('Đang đọc biên bản nghiệm thu…', 'Reading commissioning records…')));
      try {
        const result = await ctx.api('/sites/' + encodeURIComponent(siteId) + '/diagnostics-checklist');
        if (current !== revision) return;
        const labels = {topology:l('Đấu nối','Topology'), meter_ct:'Meter / CT', power_direction:l('Chiều công suất','Power direction'), battery:'BMS', control_readback:l('Điều khiển & đọc lại','Control & readback'), alarms:l('Cảnh báo','Alarms')};
        content.replaceChildren(p(l('Biên bản đã ghi nhận; xem ở đây không đổi kết quả hoặc mở quyền.', 'Recorded attestations; viewing them does not change results or unlock controls.')),
          ...result.steps.map(step => div('fact', e('span', labels[step.id] || step.id), ctx.badge(t(step.status)))));
      } catch (error) { if (current === revision) content.replaceChildren(p(error.message, 'bad')); }
    }
  }
  for (const [key, label, glyph] of [['control',l('Điều khiển','Controls'),'control'], ['schedules',l('Lịch','Schedules'),'calendar'], ['diagnostics',l('Kiểm tra','Checks'),'shield']]) {
    const button = btn(label, () => show(key), 'secondary');
    button.dataset.action = key; button.prepend(icon(glyph)); tabs.append(button);
  }
  show(prefs.action || 'control');
  return div('overview-actions', tabs, content);
}

function energyPeriods(ctx, periods, energy, prefs) {
  return energySummary(ctx, periods, energy, prefs);
}

function overviewNote(ctx,prefs,key,title,text) {
  const note=ctx.e('details','','reading-details');
  note.open=!!prefs[key];
  note.ontoggle=()=>{prefs[key]=note.open;};
  note.append(ctx.e('summary',title),ctx.p(text));
  return note;
}

// All tiles display observed/stored values only. Missing is not zero or offline.
const quantity = (value, unit) => value == null ? '—' : number(value, 1) + ' ' + unit;
const calendarDateLabel = new Intl.DateTimeFormat(undefined, {dateStyle:'short', timeZone:'UTC'});
function equipmentTable(ctx, rows, catalog = equipmentCatalog(rows), showActions = false) {
  const ids = new Set(rows.map(row => row.id));
  return ctx.table([l('Thiết bị', 'Equipment'), l('Hãng / Model', 'Brand / Model'),
    l('Kết nối', 'Connection'), l('Công suất', 'Power'), l('Mức pin', 'Battery level'),
    ...(showActions ? [l('Thao tác', 'Actions')] : [])],
    catalog.filter(row => ids.has(row.device.id)).map(({device:d, title, serial}) => {
      const open = ctx.btn(title || d.name || d.serial || d.id, () => ctx.deviceDetail(d.id), 'link');
      open.dataset.plantDevice = d.id;
      const alarms = showActions ? ctx.btn(l('Báo động', 'Alarms'), () => ctx.deviceDetail(d.id, 'alarms'), 'link') : null;
      if (alarms) alarms.setAttribute('aria-label', l('Báo động của ', 'Alarms for ') + (title || d.name || d.id));
      const status = ctx.badge('');
      const statusOwner = statusView(() => paintStatusBadge(status, equipmentDisplayStatus(d)));
      statusOwner.append(status);
      return [
        ctx.div('overview-device-identity', open,
          ctx.e('span', serial || t(d.type || 'UNKNOWN'), 'small muted')),
        ctx.div('stack gap-none', ctx.e('span', d.brand || d.vendor || '—'), equipmentModel(ctx, d)),
        ctx.div('overview-device-state', statusOwner,
          d.reading_summary?.sample_count > 0 ? ctx.e('small',
            number(d.reading_summary.sample_count, 0) + l(' thông số đã nhận', ' received readings'), 'muted') : null),
        equipmentPower(ctx, d), equipmentSoc(ctx, d), ...(showActions ? [alarms] : []),
      ];
    }), {responsiveRecords:true});
}

if (!customElements.get('solar-overview-history')) {
  customElements.define('solar-overview-history', class extends HTMLElement {
    connectedCallback() { queueMicrotask(() => { if (this.isConnected) this.load?.(); }); }
  });
}

export async function renderSubtabOverview(ctx, siteId, data, updateHeader) {
  const {div, e, card, p, btn, badge} = ctx;
  if (overviewPreference.scope !== siteId) overviewPreference = {scope: siteId};
  const prefs = overviewPreference;
  const flow = data.energy_flow || {};
  const report = stationOverviewPresentation(data);
  const readLive = stationOverviewReader(ctx.api, siteId, data);
  const to = tab => ctx.go('overview', tab, 'main');
  const tiles = [
    ['sun', l('Điện mặt trời', 'Solar power'), 'pv_w', 'kW', 'solar', 1000],
    ['home', l('Đang tiêu thụ', 'Consumption'), 'load_w', 'kW', 'blue', 1000],
    ['battery', l('Mức pin', 'Battery level'), 'battery_soc', '%', 'purple', 1],
    ['chart', l('Sản lượng hôm nay', 'Generated today'), 'today_yield_kwh', 'kWh', 'green', 1],
    ['calendar', l('Sản lượng tháng này', 'Generated this month'), 'month_yield_kwh', 'kWh', 'blue', 1],
    ['bolt', l('Tiêu thụ hôm nay', 'Consumed today'), 'today_consumption_kwh', 'kWh', 'solar', 1],
  ];
  const liveMetrics = div('site-metric-grid');
  const energyMetrics = div('site-metric-grid');
  const inverterCaption = e('small', '', 'metric-inverter-source muted');
  inverterCaption.hidden = true;
  const metrics = div('site-metrics',
    div('site-metric-group', e('h2', l('Công suất & mức pin', 'Power & battery level')), liveMetrics, inverterCaption),
    div('site-metric-group', e('h2', l('Điện năng theo kỳ', 'Energy totals')), energyMetrics));
  const displays = tiles.map(([glyph,label,key,unit,tone,scale]) => {
    const reading = e('strong', '—'), source = e('small', '', 'muted');
    const group = unit === 'kWh' ? energyMetrics : liveMetrics;
    const caption = e('span', label, 'muted small');
    group.append(div('site-metric', div('metric-icon ' + tone, icon(glyph)),
      div('stack gap-none', caption, reading, source)));
    return {key,unit,scale,reading,source,label,caption};
  });
  let visibleSnapshot = {...data, vendor_report:report};
  const tickMetrics = () => {
    const native = visibleSnapshot.vendor_report;
    const periods = native?.periods || {};
    const reported = {today_yield_kwh:periods.today?.generation_kwh,
      month_yield_kwh:periods.month?.generation_kwh, today_consumption_kwh:periods.today?.consumption_kwh};
    const flow = visibleSnapshot.energy_flow || {}, plant = visibleSnapshot.plant_status || {};
    const inverter = inverterSource(visibleSnapshot.equipment?.items);
    const inverterDay = singleInverterDay(visibleSnapshot.inverter_energy);
    let showInverterCaption = false;
    for (const tile of displays) {
      const energy = tile.unit === 'kWh';
      const power = energy ? null : stationPowerReport(native, visibleSnapshot.vendor_power_report, tile.key);
      const lastPowerAt = lastVendorMeasurement(power);
      const value = energy ? plant[tile.key] : flowState(tile.key, flow).value;
      const vendorValue = energy ? reported[tile.key] : lastPowerAt ? power.power[tile.key]
        : vendorClockState(power) === 'FUTURE' ? null : reportedPower(power)[tile.key];
      const inverterCounter = tile.key === 'today_yield_kwh' ? inverterDay?.generation_kwh
        : tile.key === 'today_consumption_kwh' ? inverterDay?.consumption_kwh : null;
      const fallback = value == null && vendorValue == null ? inverterCounter ?? inverter?.[tile.key] : null;
      const portLabel = value == null && vendorValue == null && fallback != null
        ? inverterReadingLabel(inverter, tile.key, {includeDevice: false}) : '';
      showInverterCaption ||= !!portLabel;
      const monthEnd = tile.key === 'month_yield_kwh' ? periods.month?.end_date : null;
      const earlier = energy ? (monthEnd ? periods.month : periods.today)?.overview_prior_received_at : lastPowerAt;
      const reportDay = native?.calendar_day;
      const cutoff = monthEnd && reportDay && monthEnd < reportDay ? Date.parse(monthEnd + 'T00:00:00Z') : NaN;
      const label = portLabel || (
        value == null && vendorValue != null ? (earlier
          ? l('Số gần nhất · ', 'Last reading · ') + date(earlier)
          : Number.isFinite(cutoff)
          ? l('Hãng báo cáo đến ', 'Vendor reported through ') + calendarDateLabel.format(cutoff)
          : power?.power_origin === 'INVERTER_TREND'
          ? l('Mẫu biểu đồ · ', 'Chart sample · ') + date(power.source_timestamp)
          : l('Hãng báo cáo', 'Vendor reported')) :
        value == null && inverterCounter != null ? l('Bộ đếm biến tần', 'Inverter counter') :
        value == null ? l('Chưa có số đo', 'No measurement') : l('Theo dữ liệu đã nhận', 'From received data'));
      const amount = (value ?? vendorValue ?? fallback) == null ? null : (value ?? vendorValue ?? fallback) / tile.scale;
      const text = quantity(amount, tile.unit);
      const heading = tile.key === 'load_w' && portLabel ? l('Cổng tải biến tần', 'Inverter load port') : tile.label;
      if (tile.caption.textContent !== heading) tile.caption.textContent = heading;
      if (tile.reading.textContent !== text) tile.reading.textContent = text;
      if (tile.source.textContent !== label) tile.source.textContent = label;
    }
    inverterCaption.hidden = !showInverterCaption;
    const caption = showInverterCaption ? l('Số đo biến tần', 'Inverter source') + ' · ' + inverter.name : '';
    if (inverterCaption.textContent !== caption) inverterCaption.textContent = caption;
  };
  const metricsView = statusView(tickMetrics);
  metricsView.append(metrics);
  const root = div('stack site-dashboard');
  const notices = div('overview-data-notices');
  const coverageStrip = div('plant-coverage-strip');
  coverageStrip.hidden = true;
  const coverageTitle = e('strong', l('Đồng bộ thiết bị', 'Equipment synchronization'));
  const coverageResponses = e('span');
  const coverageReadings = e('span');
  const coverageAction = btn(l('Xem thiết bị', 'View equipment'), () => to('devices'), 'secondary');
  coverageStrip.append(div('plant-coverage-summary', coverageTitle, coverageResponses, coverageReadings), coverageAction);
  const metadata = div('dashboard-meta', notices, coverageStrip);
  const provenance = e('details', '', 'overview-provenance');
  const provenanceTitle = e('summary');
  provenance.open = !!prefs.provenanceOpen;
  provenance.ontoggle = () => { prefs.provenanceOpen = provenance.open; };
  provenance.append(provenanceTitle);
  if (data.history_gaps?.length) {
    const paused = data.history_gaps.some(gap => gap.active !== false);
    const historyNote=e('details','','overview-provenance');
    historyNote.append(e('summary',l('Lịch sử có khoảng gián đoạn','History has recording gaps')),
      p(paused
        ? l('Đang tạm ngừng lưu lịch sử. Số đo hiện tại vẫn cập nhật.', 'History recording is paused. Latest readings still update.')
        : l('Đã tiếp tục lưu lịch sử. Các khoảng gián đoạn trước đó chưa được khôi phục đầy đủ.', 'History recording has resumed. Earlier gaps have not been fully recovered.')));
    notices.append(historyNote);
  }
  const items = data.equipment?.items || [];
  const liveConnection = badge('');
  const connectionOwner = statusView(() => paintStatusBadge(liveConnection, plantConnectionDisplay(visibleSnapshot.plant_connection)));
  connectionOwner.append(liveConnection);
  const plantStatusCard=card(l('Tình trạng nhà máy', 'Plant status'),
    div('fact', e('span', l('Kết nối', 'Connection')), connectionOwner),
    div('site-status-counts',...[
      [l('Đã liên kết','Linked equipment'),items.length,l('Số thiết bị đã liên kết với nhà máy.','Equipment linked to this plant.')],
      [l('Có dữ liệu','With data'),items.filter(d=>d.reading_summary?.sample_count>0).length,l('Số thiết bị đã nhận được thông số.','Equipment with received readings.')],
      [l('Số đo mới','Recent verified'),items.filter(d=>d.reading_summary?.verified_recent_count>0).length,l('Số thiết bị có số đo mới đã được xác minh. Không xác nhận quyền điều khiển.','Equipment with recent verified measurements. Does not establish control readiness.')],
    ].map(([label,count,title])=>{const tile=div('site-status-count',e('strong',String(count)),e('span',label,'small muted'));tile.title=title;return tile;})),
    overviewNote(ctx,prefs,'statusNoteOpen',l('Về trạng thái dữ liệu','About data status'),
      l('Có thông số gốc chưa có nghĩa đã đủ dữ liệu cho biểu đồ, tính tiền hoặc điều khiển. Không có số đo mới chưa đủ để kết luận thiết bị đã tắt.', 'Native readings alone do not establish chart, billing or control readiness. Missing recent readings does not mean equipment is switched off.')),
    btn(l('Xem thiết bị & thông số gốc', 'View equipment & native readings'), () => to('devices'), 'link'));
  plantStatusCard.classList.add('dashboard-status', 'dashboard-plant-status');
  const quickCard = card(l('Thao tác nhanh', 'Quick actions'), quickActions(ctx, siteId, items, data.quick_presets || [], prefs));
  quickCard.classList.add('dashboard-actions');
  const weather = data.weather || {};
  const rawCondition = typeof weather.condition === 'string' && weather.condition !== 'UNKNOWN' ? weather.condition : '';
  const [conditionVi, conditionEn = conditionVi] = rawCondition.split(' / ', 2);
  const weatherLabel = l(conditionVi, conditionEn);
  const weatherGlyph = /rain|drizzle|shower|thunder/i.test(conditionEn) ? 'cloudRain'
    : /cloud|fog/i.test(conditionEn) ? 'cloud' : 'sun';
  const weatherReason = {
    no_coordinates: l('Thiếu tọa độ nhà máy để lấy thời tiết. Địa chỉ chữ không thay thế được tọa độ.', 'Plant coordinates are required for weather. A text address does not replace coordinates.'),
    offline: l('Không lấy được bản thời tiết từ nhà cung cấp.', 'Unable to retrieve weather from the provider.'),
    error: l('Dữ liệu thời tiết trả về không hợp lệ.', 'The provider returned invalid weather data.'),
  }[weather.status];
  const weatherTitle = l('Thời tiết tại trạm', 'Site weather');
  const forecastTitle = l('Dự báo theo giờ', 'Hourly forecast');
  const weatherTemperature = Number.isFinite(weather.temperature_c) ? quantity(weather.temperature_c, '°C') : '';
  let forecastHours;
  if (['UTC','GMT'].includes(weather.meta?.timezone) && Array.isArray(weather.hourly_forecast)) {
    const hours = weather.hourly_forecast.map(row => ({
      ...row, instant: /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/.test(row?.hour) ? Date.parse(row.hour + 'Z') : NaN,
    })).filter(row => row.instant >= Date.now() && Number.isFinite(row.temperature_c))
      .sort((a,b) => a.instant - b.instant).slice(0,4);
    if (hours.length) {
      const clock = new Intl.DateTimeFormat(undefined, {hour:'numeric', minute:'2-digit'});
      forecastHours = div('site-weather-hours', ...hours.map(row => {
        const instant = new Date(row.instant);
        const hour = e('time', clock.format(instant), 'small muted');
        hour.dateTime = instant.toISOString();
        return div('stack gap-none', hour, e('b', quantity(row.temperature_c, '°C')));
      }));
    }
  }
  const weatherFacts = weather.humidity_pct != null || weather.wind_speed_ms != null ? div('overview-weather-facts',
    div('fact', e('span', l('Độ ẩm','Humidity')), e('b', quantity(weather.humidity_pct, '%'))),
    div('fact', e('span', l('Gió','Wind')), e('b', quantity(weather.wind_speed_ms, 'm/s')))) : null;
  const weatherSource = weather.meta ? e('small', (weather.meta.source || l('Nguồn chưa xác định','Unspecified source')) +
    ' · ' + date(weather.meta.fetched_at), 'muted') : null;
  const dashboardGrid = div('site-dashboard-grid');
  const inverterData = inverterSource(items);
  const livePower = stationPowerReport(report, data.vendor_power_report);
  const flowCard = energyFlowCard(ctx, reportedFlow(flow, livePower, items), to, {
    siteId,
    preferInverter: [inverterData?.pv_w, inverterData?.load_w, inverterData?.battery_soc].some(Number.isFinite)
      && !Object.values(reportedPower(livePower)).some(Number.isFinite) &&
      !Object.keys(flow.channels || {}).some(key => flowState(key, flow).value != null),
    openTopology: () => ctx.go('topology','', 'main'),
    devices: equipmentCatalog(items).filter(entry => entry.group === 'inverter')
      .map(entry => ({id:entry.device.id, name:entry.label})),
    selectedDevice: prefs.flowDevice,
    getSelectedDevice: () => prefs.flowDevice,
    onDeviceSelection: id => { prefs.flowDevice=id; },
    loadDeviceSnapshot: async id => (await ctx.api('/journal/realtime/' + encodeURIComponent(id))).energy_flow || {},
    loadSnapshot: async () => {
      const latest = await readVendorSnapshot(ctx.api, siteId);
      const power = stationPowerReport(latest.vendor_report, latest.vendor_power_report);
      return reportedFlow(latest.energy_flow || {}, power, latest.equipment?.items);
    },
  });
  flowCard.classList.add('dashboard-flow');
  if ('showPopover' in HTMLElement.prototype) {
    const id = 'dashboard-weather-popover-' + ++weatherPopoverSequence;
    const button = e('button', '', 'dashboard-flow-weather');
    button.type = 'button';
    button.append(icon(weatherTemperature && weatherLabel ? weatherGlyph : 'cloud'));
    button.append(e('strong', weatherTemperature || weatherTitle));
    if (weatherTemperature && weatherLabel) button.append(e('span', weatherLabel));
    button.append(icon('chevronDown'));
    button.setAttribute('aria-label', [l('Xem thời tiết tại trạm', 'View site weather'), weatherTemperature, weatherLabel]
      .filter(Boolean).join(' · '));
    button.setAttribute('aria-haspopup', 'dialog');
    button.setAttribute('aria-controls', id);
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('popovertarget', id);

    const title = e('h3', weatherTitle);
    title.id = id + '-title';
    const close = e('button', icon('close'), 'icon-button');
    close.type = 'button';
    close.autofocus = true;
    close.setAttribute('aria-label', l('Đóng thông tin thời tiết', 'Close site weather'));
    close.setAttribute('popovertarget', id);
    close.setAttribute('popovertargetaction', 'hide');
    const panel = div('dashboard-weather-popover',
      div('dashboard-weather-popover-heading', title, close),
      weatherTemperature ? div('dashboard-weather-current', e('strong', weatherTemperature),
        weatherLabel ? e('span', weatherLabel) : null) : null,
      weatherReason || !weatherTemperature ? p(weatherReason ||
        l('Chưa có dữ liệu thời tiết', 'Weather unavailable.')) : null,
      weatherFacts, weatherSource,
      weather.meta?.stale ? badge(l('Bản thời tiết đã cũ','Stale weather snapshot'), 'warn') : null,
      forecastHours ? div('dashboard-weather-upcoming', e('h4', forecastTitle), forecastHours) : null,
      weather.status === 'no_coordinates' && ctx.admin()
        ? btn(l('Bổ sung tọa độ', 'Add coordinates'), () => { panel.hidePopover(); return ctx.siteForm(data.site); }, 'secondary')
        : null);
    panel.id = id;
    panel.setAttribute('popover', 'auto');
    panel.setAttribute('role', 'dialog');
    panel.setAttribute('aria-labelledby', title.id);
    panel.addEventListener('toggle', () => button.setAttribute('aria-expanded', String(panel.matches(':popover-open'))));
    flowCard.querySelector('.flow-snapshot-heading').append(button, panel);
  }
  const summaryStack = div('dashboard-summary-stack', metricsView, plantStatusCard, metadata);
  dashboardGrid.append(flowCard, summaryStack);
  root.append(dashboardGrid);
  const chartBody = div('stack');
  const stationPower = useStationPower(data);
  const inverterHistory = stationPower ? null : plantInverterHistory(ctx, siteId, data, {rememberSelection:true});
  let stationChart = stationPower && vendorPowerHistory(ctx, report, siteId, {scope:'plant-monitor', readLive});
  if (stationChart) chartBody.append(stationChart);
  else if (inverterHistory) chartBody.append(inverterHistory);
  else {
    const request = e('solar-overview-history');
    request.load = drawCanonicalChart;
    chartBody.append(request);
  }
  async function drawCanonicalChart() {
    const heading = p(l('Đang tải lịch sử công suất…', 'Loading power history…'), 'small muted');
    chartBody.replaceChildren(heading);
    try {
      const series = await ctx.api('/sites/' + encodeURIComponent(siteId) + '/telemetry-timeseries?metric=pv_w&period=today');
      if (!heading.isConnected) return;
      const chart = series.samples?.length && measurementChart(series.samples, l('Điện mặt trời', 'Solar power'), 'W');
      if (chart && !chart.querySelector('.chart-empty')) chartBody.append(chart,
        p(l('Chỉ hiển thị các số đo đã lưu; không nội suy thời gian thiếu dữ liệu.', 'Stored observations only; missing intervals are not interpolated.')));
      else chartBody.append(div('overview-history-empty', icon('chart'),
        e('strong', series.reason === 'AMBIGUOUS_SOURCE' ? l('Cần chọn nguồn đo đại diện','A representative measurement source is required') : series.reason === 'EXPORT_LIMIT' ? l('Khoảng truy vấn vượt giới hạn','Query window exceeds the limit') : l('Chưa có chuỗi công suất đủ điều kiện','No eligible power time series yet')),
        p(series.reason === 'AMBIGUOUS_SOURCE' ? l('Có nhiều nguồn đo; chưa cộng hoặc nối lẫn dữ liệu thiết bị.', 'Multiple sources were found; device readings have not been summed or joined.') : series.reason === 'EXPORT_LIMIT' ? l('Mở lịch sử để chọn khoảng ngắn hơn.', 'Open history to choose a shorter period.') :
          l('Biểu đồ cần giá trị, đơn vị và thời điểm đo đã xác minh.', 'Charts require values, units and verified measurement times.') +
          (report?.daily_energy?.length ? l(' Xem số tổng hợp ngày trong tab Điện năng.', ' See daily aggregates in the Energy tab.') : ''))));
    } catch {
      if (!heading.isConnected) return;
      chartBody.append(p(l('Không tải được số đo.', 'Measurements unavailable.'), 'bad'),
        btn(l('Thử lại', 'Retry'), drawCanonicalChart, 'secondary'));
    }
    if (heading.isConnected) heading.remove();
  }
  const powerCard=card(inverterHistory ? l('Công suất & SOC biến tần', 'Inverter power & SOC') :
    l('Công suất trong ngày', 'Power today'), chartBody,
    div('row-wrap plant-history-actions',
      btn(l('Xem lịch sử chi tiết', 'View measurement history'), () => to('data'), 'link'),
      btn(l('Mở báo cáo trạm', 'Open station report'), () => {
        if (ctx.state.site !== siteId) return;
        ctx.state.stationReportCenter = {
          ...ctx.state.stationReportCenter, mode:'energy', compare:false, subject:siteId,
        };
        return ctx.go('reports', '', 'station-report');
      }, 'secondary')));
  powerCard.classList.add('dashboard-chart');
  const trends = plantTrends(ctx, siteId, report, powerCard);
  const periods = data.comparison_yield_load || {};
  const usage = data.self_consumption || {};
  const energyView=energyPeriods(ctx, periods, energyPeriodsWithWeek(report), prefs);
  const earlierNote = e('p', '', 'small muted');
  earlierNote.hidden = true;
  const inverterEnergy = inverterEnergyPanel(ctx);
  const energyCard=card(l('Sản lượng & tiêu thụ','Generation & consumption'), earlierNote, energyView, inverterEnergy);
  energyCard.classList.add('dashboard-energy');
  // Attributed splits already belong to the period-selectable energy card.
  // Do not duplicate the same donuts in a second today-only card.
  let usageCard;
  if(!Object.values(report?.periods || {}).some(period=>period?.distribution || period?.allocation)){
    usageCard=card(l('Hiệu quả sử dụng năng lượng','Energy use'),
      div('energy-use-summary',percentageGauge(usage.self_consumption_pct,l('Tự dùng','Self use')),
        div('stack',div('fact',e('span',l('Tỷ lệ tự dùng','Self consumption')),e('b',quantity(usage.self_consumption_pct,'%'))),
          div('fact',e('span',l('Tỷ lệ tự chủ','Self sufficiency')),e('b',quantity(usage.self_sufficiency_pct,'%'))))),
      p(l('Chỉ tính khi đủ dữ liệu đo và xác định được nguồn năng lượng.','Calculated only with sufficient measurements and energy-source attribution.')));
    usageCard.classList.add('dashboard-usage');
  }
  const alerts = (data.recent_alerts || []).filter(a => !['closed','resolved'].includes(a.status));
  const equipmentCard=card(l('Thiết bị trong nhà máy', 'Plant equipment'),
      items.length ? equipmentTable(ctx, items) : p(l('Chưa có thiết bị được đồng bộ.', 'No synchronized equipment.')),
      btn(l('Xem tất cả thiết bị', 'View all equipment'), () => to('devices'), 'link'));
  equipmentCard.classList.add('dashboard-equipment');
  const alertsCard=card(l('Cảnh báo nội bộ', 'Internal alerts'),
      alerts.length ? div('stack', ...alerts.map(a => div('alert-list-item',
        icon('alert'), div('stack gap-none', e('b', a.title || a.code || l('Cảnh báo','Alert')),
          e('span', t(a.status), 'small muted')))))
        : p(l('Không có cảnh báo đang mở trong dữ liệu đã nhận.', 'No open alerts in received data.')),
      div('row-wrap plant-alert-links',
        btn(l('Mở báo động hãng', 'Open vendor alarms'), () => to('alarms'), 'secondary'),
        btn(l('Mở trung tâm cảnh báo', 'Open alert center'), () => to('incidents'), 'link')));
  alertsCard.classList.add('dashboard-alerts');
  const commandsCard=card(l('Lệnh gần đây','Recent commands'),
      data.recent_commands?.length ? ctx.table([l('Thời điểm','Time'),l('Thao tác','Action'),l('Kết quả','Outcome')],
        data.recent_commands.map(command=>[date(command.created_at),t(command.intent),badge(command.status)])) : p(l('Chưa có lệnh nào trong nhật ký của nhà máy.', 'No commands in this plant’s journal.')),
      btn(l('Xem nhật ký điều khiển','View command journal'),()=>to('journal'),'link'));
  commandsCard.classList.add('dashboard-commands');
  const cloudReceipt = div('fact');
  const renderCloudReceipt = fresh => {
    cloudReceipt.replaceChildren(e('span', l('Bản dữ liệu hãng','Vendor receipt')),
      badge(!visibleSnapshot.vendor_report ? l('Chưa nhận bản dữ liệu','No receipt yet') : fresh ? l('Vừa nhận','Recently received') : l('Bản nhận đã cũ','Receipt expired'), fresh ? 'blue' : 'warn'));
  };
  const cloudReceiptView = receiptView(report, renderCloudReceipt, 'overview-cloud-receipt');
  cloudReceiptView.append(cloudReceipt);
  let receiptKey;
  function applySnapshot(next, snapshot) {
    next = stationOverviewPresentation(snapshot);
    visibleSnapshot = {...snapshot, vendor_report: next};
    earlierNote.hidden = !next?.overview_prior_received_at;
    if (!earlierNote.hidden) earlierNote.textContent = l('Một phần số liệu lấy từ bản nhận lúc ', 'Some readings are from the receipt at ')
      + date(next.overview_prior_received_at);
    inverterEnergy.showSnapshot(snapshot);
    updateHeader?.(snapshot);
    paintStatusBadge(liveConnection, plantConnectionDisplay(visibleSnapshot.plant_connection));
    if (snapshot !== data) {
      energyView.updatePeriods(snapshot?.comparison_yield_load, energyPeriodsWithWeek(next));
      const power = stationPowerReport(next, snapshot?.vendor_power_report);
      flowCard.updatePlantSnapshot(reportedFlow(snapshot?.energy_flow || {}, power, snapshot?.equipment?.items));
      if (stationChart) stationChart.updateLatest?.(next);
      else if (snapshot && useStationPower(snapshot) && !chartBody.contains(document.activeElement)) {
        stationChart = vendorPowerHistory(ctx, next, siteId, {scope:'plant-monitor', readLive});
        chartBody.replaceChildren(stationChart);
      }
    }
    tickMetrics();
    const coverage = collectionCoverage(snapshot?.collection_coverage);
    coverageStrip.hidden = !coverage;
    if (coverage) {
      coverageResponses.textContent = coverage.received + ' · ' + coverage.responses;
      coverageReadings.textContent = coverage.withValues + ' · ' + coverage.readings;
    }
    const key = next ? JSON.stringify([
      next.vendor, next.received_at, next.receipt_valid_until, next.receipt_expired,
      next.source_clock, next.source_timezone, next.source_timestamp, next.source_clock_state,
      next.measurement_valid_until, next.measurement_fresh, next.collection_interval_seconds,
    ]) : null;
    if (receiptKey === key) return;
    receiptKey = key;
    cloudReceiptView.configure(next, renderCloudReceipt);
    plantStatusCard.querySelector('.inverter-counts-view')?.remove();
    if (next?.inverter_status_counts) plantStatusCard.append(inverterCounts(ctx,next.inverter_status_counts));
    const previousNotice = provenanceTitle.nextElementSibling;
    if (!next) {
      previousNotice?.remove();
      provenance.remove();
      return;
    }
    provenanceTitle.textContent = (next.vendor || l('Hãng','Vendor')) + ' · ' +
      l('Nhận dữ liệu lúc ', 'Data received at ') + date(next.received_at) + ' · ' +
      l('Xem nguồn & giới hạn dữ liệu', 'Source & data limitations');
    const nextNotice = reportedNotice(ctx, next);
    const previousDetails = previousNotice?.querySelector('details');
    const nextDetails = nextNotice.querySelector('details');
    nextDetails.open = previousDetails?.open ?? !!prefs.provenanceTechnicalOpen;
    nextDetails.ontoggle = () => {
      if (nextDetails.isConnected) prefs.provenanceTechnicalOpen = nextDetails.open;
    };
    const restoreFocus = previousDetails?.contains(document.activeElement);
    if (previousNotice) previousNotice.replaceWith(nextNotice);
    else provenance.append(nextNotice);
    if (!provenance.parentNode) notices.prepend(provenance);
    if (restoreFocus) nextDetails.querySelector('summary').focus({preventScroll:true});
  }
  applySnapshot(report, data);
  attachVendorRefresh(ctx, root, siteId, applySnapshot, {
    refreshOnMount: !!data.vendor_overview_read,
    readSnapshot: readLive,
    canRefresh: () => !stationChart || !expandedPanel()?.contains(stationChart),
  });
  const connectionCard=card(l('Đường kết nối','Connection paths'),
      cloudReceiptView,
      ...[['local_agent',l('Bộ thu thập tại trạm','On-site collector')],['direct_modbus',l('Kết nối thiết bị trực tiếp','Direct equipment connection')]]
        .map(([key,label])=>div('fact',e('span',label),badge(data.connectivity?.[key]?.status||'UNKNOWN'))),
      overviewNote(ctx,prefs,'connectionNoteOpen',l('Về các đường kết nối','About connection paths'),
        l('Nhận được dữ liệu cloud không xác nhận inverter đang online. Local Agent và kết nối trực tiếp là các đường bổ sung, không bắt buộc khi dùng cloud.', 'A cloud receipt does not verify inverter connectivity. Local Agent and direct connections are optional when using cloud data.')),
      btn(l('Xem chi tiết kết nối','View connection details'),()=>to('network'),'link'));
  connectionCard.classList.add('dashboard-connections');
  const equipmentAndAlerts = div('dashboard-equipment-and-alerts', equipmentCard, alertsCard);
  dashboardGrid.append(div('dashboard-analysis', trends, energyCard, equipmentAndAlerts));
  const supporting = e('details', '', 'workspace-disclosure dashboard-supporting');
  supporting.dataset.plantSupporting = '';
  supporting.append(e('summary', l('Vận hành và kết nối', 'Operations and connections')),
    div('dashboard-supporting-grid', quickCard, usageCard, connectionCard, commandsCard));
  supporting.open = prefs.supportingOpen ?? false;
  supporting.ontoggle = () => { prefs.supportingOpen = supporting.open; };
  dashboardGrid.append(supporting);
  return root;
}

export async function renderSubtabData(ctx, siteId, data = {}, updateHeader) {
  const stationPower = useStationPower(data);
  const readLive = stationOverviewReader(ctx.api, siteId, data);
  const vendorChart = stationPower
    ? vendorPowerHistory(ctx, stationOverviewPresentation(data), siteId, {scope:'plant-monitor', readLive})
    : plantInverterHistory(ctx, siteId, data, {rememberSelection:true});
  if (!vendorChart) return plantTrends(ctx, siteId, data.vendor_report, await renderCanonicalData(ctx, siteId));
  const title = stationPower ? l('Công suất & SOC', 'Power & SOC') : l('Công suất & SOC biến tần', 'Inverter power & SOC');
  const root = ctx.div('stack', plantTrends(ctx, siteId, data.vendor_report, ctx.card(title, vendorChart)));
  const details = ctx.e('details', '', 'energy-source-detail');
  const content = ctx.div('stack');
  details.append(ctx.e('summary', l('Số đo thiết bị đã xác minh', 'Verified device measurements')), content);
  let loaded = false;
  details.ontoggle = async () => {
    if (!details.open || loaded) return;
    loaded = true;
    content.append(ctx.p(l('Đang tải…', 'Loading…')));
    try { content.replaceChildren(await renderCanonicalData(ctx, siteId)); }
    catch (error) { loaded = false; content.replaceChildren(ctx.p(error.message, 'bad')); }
  };
  root.append(details);
  if (data.vendor_overview_read?.available) attachVendorRefresh(ctx, root, siteId, (_next, snapshot) => {
    updateHeader?.(snapshot);
    vendorChart.updateLatest?.(stationOverviewPresentation(snapshot));
  }, {refreshOnMount:true, readSnapshot:readLive,
    canRefresh: () => !stationPower || !expandedPanel()?.contains(vendorChart)});
  return root;
}

async function renderCanonicalData(ctx, siteId) {
  const {div,e,p,btn,card,api,select,field,table,input}=ctx;
  const options=[
    ['pv_w',l('Điện mặt trời','Solar power'),'W'],['load_w',l('Tiêu thụ','Consumption'),'W'],
    ['grid_import_w',l('Mua từ lưới','Grid import'),'W'],['grid_export_w',l('Phát lên lưới','Grid export'),'W'],
    ['battery_charge_w',l('Sạc pin','Battery charge'),'W'],['battery_discharge_w',l('Xả pin','Battery discharge'),'W'],
    ['soc_pct',l('Mức pin','Battery level'),'%']];
  const period=select([['today',l('Hôm nay','Today')],['week',l('7 ngày','7 days')],['month',l('Tháng này','This month')],['year',l('Năm nay','This year')]]);
  const out=div('stack'),summary=div('stack'),selectors=div('measurement-selectors'),checks=[];
  let requestId=0;
  for(const [i,[key,label]] of options.entries()){
    const control=input('checkbox');control.checked=i<2;control.dataset.metric=key;checks.push(control);
    const item=field(label,control);item.classList.add('series-'+i);selectors.append(item);control.onchange=loadData;
  }
  async function loadData(){
    const current=++requestId,selected=options.flatMap((v,i)=>checks[i].checked?[{key:v[0],label:v[1],unit:v[2],color:i}]:[]);
    out.replaceChildren(p(l('Đang tải số đo…','Loading measurements…')));summary.replaceChildren();
    if(!selected.length){out.replaceChildren(div('measurement-plot-scroll',multiMeasurementChart([])),p(l('Chọn ít nhất một thông số trong phần chọn hiển thị.','Choose at least one metric in the display options.')));return;}
    const results=await Promise.all(selected.map(async c=>{
      try{return {...c,...await api('/sites/'+encodeURIComponent(siteId)+'/telemetry-timeseries?'+new URLSearchParams({metric:c.key,period:period.value}))};}
      catch(err){return {...c,samples:[],failure:err.message};}
    }));
    if(current!==requestId)return;
    const rows=results.flatMap(c=>(c.samples||[]).map(s=>({...s,label:c.label}))).sort((a,b)=>Date.parse(b.source_timestamp)-Date.parse(a.source_timestamp));
    for(const c of results)summary.append(div('measurement-channel-summary series-'+c.color,e('b',c.label),p(c.failure||(
      c.reason==='AMBIGUOUS_SOURCE'?l('Cần phân định nguồn đo','Resolve ambiguous sources'):
      c.reason==='EXPORT_LIMIT'?l('Chọn khoảng ngắn hơn','Choose a shorter period'):
      number(c.samples?.length||0,0)+' '+l('số đo đã lưu','stored observations')))));
    const details=e('details','','measurement-table');details.append(e('summary',l('Bảng số đo gần nhất (tối đa 100 dòng)','Recent observations (up to 100 rows)')),
      table([l('Thời điểm','Time'),l('Thông số','Metric'),l('Giá trị','Value'),l('Đơn vị','Unit'),l('Thiết bị','Device'),l('Nguồn','Source')],rows.slice(0,100).map(s=>[date(s.source_timestamp),s.label,number(s.value),s.unit,s.device_id,t(s.source)])));
    out.replaceChildren(div('measurement-plot-scroll',multiMeasurementChart(results)),
      p(l('Chỉ nối các số đo cùng nguồn cách nhau tối đa 5 phút. Mỗi đường tối đa 1.500 điểm quan sát; không cộng các thiết bị hoặc điền khoảng thiếu.','Only same-source observations at most 5 minutes apart are joined. Up to 1,500 observed points per trace; no device summing or gap filling.'),'field-help'),details,
      btn(l('Xuất dữ liệu thiết bị','Export device data'),()=>ctx.go('reports','telemetry','analytics')));
  }
  period.onchange=loadData;
  const periodField=field(l('Khoảng thời gian','Period'),period);periodField.classList.add('measurement-period');
  const root=div('measurement-reference-layout',
    card(l('Công suất và mức pin theo thời gian','Power and battery level over time'),periodField,out),
    card(l('Chọn thông số hiển thị','Choose displayed metrics'),selectors,summary));
  await loadData();return root;
}

export async function renderSubtabDevices(ctx, siteId, data) {
  const {input, select, field, div, e, p, card} = ctx;
  const scope = JSON.stringify([ctx.state.me?.user?.id, siteId]);
  if (ctx.state.plantEquipmentFilters?.scope !== scope) {
    ctx.state.plantEquipmentFilters = {scope, query:'', group:'all', readings:'all'};
  }
  const prefs = ctx.state.plantEquipmentFilters;
  const query = input('search');
  query.value = prefs.query;
  query.placeholder = l('Tên, hãng hoặc SN', 'Name, brand or SN');
  query.setAttribute('aria-label', l('Tìm thiết bị', 'Find equipment'));
  const kinds = div('workspace-segments plant-equipment-kinds');
  kinds.setAttribute('role', 'group');
  kinds.setAttribute('aria-label', l('Loại thiết bị', 'Equipment type'));
  const readings = select([
    ['all', l('Tất cả trạng thái số đo', 'All reading states')],
    ['available', l('Có số đo', 'With readings')],
    ['empty', l('Hãng phản hồi rỗng', 'Vendor responded without readings')],
    ['pending', l('Chờ bản nhận', 'Awaiting a receipt')],
  ], prefs.readings);
  const count = e('p', '', 'small muted plant-equipment-count');
  count.setAttribute('role', 'status');
  const content = div('stack');
  const clear = ctx.btn(l('Xóa bộ lọc', 'Clear filters'), () => {
    query.value = '';
    prefs.group = readings.value = 'all';
    update();
    query.focus();
  }, 'link');
  const advanced = e('details', '', 'directory-filter-options');
  const filterToggle = e('summary', l('Lọc số đo', 'Reading filters'));
  advanced.open = !!prefs.filtersOpen;
  advanced.ontoggle = () => { prefs.filtersOpen = advanced.open; };
  advanced.append(filterToggle, field(l('Số đo','Readings'),readings));
  const filters = div('directory-filter-panel', div('directory-action-bar', query, advanced));
  filters.setAttribute('role', 'search');
  filters.setAttribute('aria-label', l('Lọc thiết bị trong nhà máy', 'Filter plant equipment'));
  let catalog = [];
  let receivedItems;
  function collect(items) {
    receivedItems = JSON.stringify(items);
    catalog = equipmentCatalog(items);
    const options = new Map(catalog.map(row => [row.group, row.groupLabel]));
    if (prefs.group !== 'all' && !options.has(prefs.group)) prefs.group = 'all';
    const choices = [['all', l('Tất cả', 'All')], ...options];
    const current = [...kinds.children];
    if (choices.length === current.length && choices.every(([group, label], i) =>
      current[i].dataset.group === group && current[i].textContent === label)) return;
    const focused = kinds.contains(document.activeElement) ? document.activeElement.dataset.group : null;
    kinds.replaceChildren(...choices.map(([group,label]) => {
      const button = ctx.btn(label, () => {
        prefs.group = group;
        update();
      }, 'secondary');
      button.dataset.group = group;
      return button;
    }));
    if (focused) ([...kinds.children].find(button => button.dataset.group === focused) ||
      kinds.firstElementChild).focus({preventScroll:true});
  }
  function readingState(device) {
    if (vendorReceiptFresh(device.collection_receipt)) {
      return device.collection_receipt.has_values ? 'available' : 'empty';
    }
    return device.reading_summary?.verified_recent_count > 0 ? 'available' : 'pending';
  }
  function update() {
    prefs.query = query.value;
    prefs.readings = readings.value;
    const term = prefs.query.trim().toLocaleLowerCase();
    const rows = catalog.filter(row => row.search.includes(term) &&
      (prefs.group === 'all' || row.group === prefs.group) &&
      (prefs.readings === 'all' || readingState(row.device) === prefs.readings)).map(row => row.device);
    count.textContent = number(rows.length,0) + ' / ' + number(catalog.length,0) + l(' thiết bị', ' equipment');
    for (const button of kinds.children) button.setAttribute('aria-pressed', String(button.dataset.group === prefs.group));
    filterToggle.textContent = prefs.readings === 'all' ? l('Lọc số đo', 'Reading filters') : readings.selectedOptions[0].textContent;
    clear.hidden = !prefs.query && prefs.group === 'all' && prefs.readings === 'all';
    content.replaceChildren(rows.length ? equipmentTable(ctx, rows, catalog, true) :
      p(catalog.length ? l('Không có thiết bị phù hợp bộ lọc.', 'No equipment matches the filters.') :
        l('Chưa có thiết bị đã liên kết trong nhà máy này.', 'No linked equipment for this plant.'), 'empty-state'));
  }
  query.oninput = readings.onchange = update;
  query.onkeydown = event => {
    if (event.key !== 'Enter' || event.isComposing) return;
    const rows = content.querySelectorAll('[data-plant-device]');
    if (rows.length === 1) {
      event.preventDefault();
      rows[0].click();
    }
  };
  collect(data.equipment?.items || []);
  update();
  const panel = card(l('Thiết bị đã liên kết', 'Linked equipment'), kinds, filters, content,
    div('directory-results-footer', clear, count));
  panel.classList.add('workspace-list', 'plant-equipment-directory');
  attachVendorRefresh(ctx, panel, siteId, (_, snapshot) => {
    const items = snapshot?.equipment?.items || [];
    if (JSON.stringify(items) === receivedItems) return;
    const focused = content.contains(document.activeElement) ? document.activeElement.dataset.plantDevice : null;
    collect(items);
    update();
    if (focused) content.querySelector('[data-plant-device="' + CSS.escape(focused) + '"]')?.focus({preventScroll:true});
  });
  return panel;
}
export async function renderSubtabControl(ctx) { return renderControlMainWorkspace(ctx); }
export async function renderSubtabSchedules(ctx) { return renderScheduleMainWorkspace(ctx); }
export async function renderSubtabIncidents(ctx) { return renderIncidentWorkspace(ctx); }
export async function renderSubtabJournal(ctx) { return renderJournalMainWorkspace(ctx); }
export async function renderSubtabDiagnostics(ctx, siteId) {
 const {card,table,select,field,input,btn,api,notice,div}=ctx;
 const root=div("stack");
 try {
 const data=await api(`/sites/${encodeURIComponent(siteId)}/diagnostics-checklist`);
 const labels={topology:l("Sơ đồ đấu nối","Topology"),meter_ct:"Meter / CT",power_direction:l("Chiều công suất","Power direction"),battery:"BMS",control_readback:l("Điều khiển & đọc lại","Control & readback"),alarms:l("Cảnh báo","Alarms")};
 root.append(card(l("Kiểm tra nghiệm thu","Commissioning checks"),
  notice("Đây là biên bản xác nhận thủ công, không tự cấp chứng chỉ hay mở quyền điều khiển.","These are manual attestations; they do not issue certificates or unlock control."),
  table([l("Hạng mục","Check"),t("status"),l("Bằng chứng","Evidence")],data.steps.map(s=>[labels[s.id],t(s.status),s.evidence||"—"]))));
 if(["Installer","Senior Engineer"].includes(ctx.state.me.user.role)) {
 const check=select(Object.entries(labels)),result=select(["pending","pass","warning","fail"].map(key=>[key,t(key)])),evidence=input("text","");
 const save=btn(l("Ghi nhận kết quả","Record result"),async()=>{
  try {await api(`/sites/${encodeURIComponent(siteId)}/diagnostics-checklist`,{site_id:siteId,check:check.value,result:result.value,evidence:evidence.value});await ctx.render();}
  catch(error){root.append(ctx.p(error.message,"bad"));}
 });
 root.append(card(l("Ghi nhận tại hiện trường","Field attestation"),field(l("Hạng mục","Check"),check),field(t("status"),result),field(l("Bằng chứng đo/quan sát","Measurement/observation evidence"),evidence),save));
 }
 } catch(error){root.append(ctx.p(error.message,"bad"));}
 return root;
}



export async function renderSubtabReports(ctx) { return renderReportWorkspace(ctx); }
export async function renderSubtabNetwork(ctx, siteId) {
  const data=await ctx.api('/sites/'+encodeURIComponent(siteId)+'/network-status');
  return networkWorkspace(ctx,siteId,data);
}
export function renderSubtabPlantInfo(ctx, siteId, data) {
  const site = data.site || {}, loc = data.location_info || {}, specs = site.declared_specs || {};
  const fields = [
    [l('Tên nhà máy','Plant name'), site.name],
    [l('Chủ sở hữu','Owner'), loc.customer || site.customer],
    [l('Địa chỉ','Address'), loc.address],
    [l('Múi giờ','Timezone'), loc.timezone],
    [l('Tọa độ','Coordinates'), loc.latitude != null && loc.longitude != null ? loc.latitude + ', ' + loc.longitude : null],
    [l('Công suất lắp đặt','Installed capacity'), quantity(site.capacity_kwp ?? loc.capacity_kwp,'kWp')],
    [l('Dung lượng pin khai báo','Declared battery capacity'), quantity(specs.battery_capacity_kwh,'kWh')],
    [l('Giới hạn phát lưới khai báo','Declared export limit'), quantity(specs.grid_limit_kw,'kW')],
    [l('Ngày khởi tạo','Created'), site.created_at ? date(site.created_at) : null],
  ];
  return ctx.card(l('Hồ sơ nhà máy','Plant information'),
    plantMedia(ctx,site,false,{variant:'detail'}),
    ctx.div('plant-info-attrs-grid', ...fields.map(([label,value]) =>
      ctx.div('plant-info-attr', ctx.e('span',label,'attr-label'),ctx.e('b',value ?? '—','attr-val')))),
    ctx.admin() ? ctx.btn(l('Chỉnh sửa hồ sơ','Edit plant information'), () => ctx.siteForm(site)) : null);
}
export async function renderSiteOverviewWorkspace(ctx, siteId) {
  const container = ctx.div('stack site-workspace');
  let data;
  try { data = await readVendorSnapshot(ctx.api, siteId); }
  catch (error) {
    return ctx.empty(l('Không tải được dữ liệu nhà máy','Could not load plant data'),error.message,
      ctx.btn(l('Thử lại','Retry'),() => ctx.render()));
  }
  const site = data.site || {};
  const directory = ctx.state.fleet.sites.find(item => item.id === siteId);
  const vendor = data.vendor_report?.vendor || site.vendor;
  const statusBadge = ctx.badge('');
  let headerSnapshot = data;
  function paintHeader() {
    const now = Date.now();
    const report = headerSnapshot?.vendor_report;
    const native = vendorReceiptFresh(report, now) && (Object.values(report.power || {}).some(Number.isFinite) ||
      Object.values(report.periods?.today || {}).some(Number.isFinite));
    const view = plantDisplayStatus({...directory, operating_status:report?.operating_status ??
      directory?.operating_status}, now);
    const inverter = view.state === 'AWAITING_DATA' && inverterSource(headerSnapshot?.equipment?.items);
    const fallback = view.state === 'AWAITING_DATA' && (native ? l('Có số liệu hãng', 'Vendor readings available')
      : inverter && [inverter.pv_w, inverter.load_w, inverter.battery_soc].some(Number.isFinite)
        ? l('Có số liệu biến tần', 'Inverter readings available') : null);
    paintStatusBadge(statusBadge, fallback ? {label:fallback, tone:'good'} : view);
  }
  const status = statusView(paintHeader);
  const updateHeader = snapshot => { headerSnapshot = snapshot; paintHeader(); };
  status.append(statusBadge);
  const directoryReturn = ctx.state.plantReturn === 'directory';
  const back = ctx.btn(directoryReturn ? l('Về danh mục nhà máy', 'Back to plant directory') :
    l('Xem tất cả nhà máy','Show all plants'), ctx.showAllPlants, 'link site-back');
  back.prepend(icon('chevronLeft'));
  const header = ctx.e('header', '', 'site-heading');
  header.append(ctx.div('site-heading-identity', back,
    ctx.div('site-heading-main', plantMedia(ctx,site,true),
      ctx.div('stack gap-none', ctx.div('site-identity-title', ctx.e('h1',site.name || siteId),
        vendor ? ctx.badge(vendor, 'blue') : null, status),
        data.location_info?.address || data.vendor_report?.station_address ?
          ctx.e('p',data.location_info?.address || data.vendor_report?.station_address,'muted small') : null))));
  const to = tab => ctx.go('overview', tab, 'main');
  const current = ctx.state.tab || 'overview';
  const primary = [
    ['overview',l('Tổng quan','Overview')], ['data',l('Dữ liệu','Data')],
    ['devices',l('Thiết bị','Equipment')], ['alarms',l('Báo động','Alarms')],
  ];
  const groups = [
    [l('Vận hành','Operations'), [
      ['control',l('Điều khiển','Control'),'control'], ['schedules',l('Lịch vận hành','Schedules'),'calendar'],
      ['diagnostics',l('Kiểm tra lắp đặt','Installation checks'),'shield'],
    ]],
    [l('Theo dõi và hồ sơ','Monitoring and records'), [
      ['incidents',l('Cảnh báo nội bộ','Internal alerts'),'alert'], ['journal',l('Nhật ký','Journal'),'report'],
      ['reports',l('Báo cáo','Reports'),'report'], ['network',l('Kết nối','Connections'),'network'],
      ['plant_info',l('Hồ sơ','Plant information'),'plant'],
    ]],
  ];
  const more = ctx.e('details', '', 'plant-tools');
  const summary = ctx.e('summary', '', 'secondary');
  summary.append(icon('settings'), ctx.e('span', l('Thêm','More')));
  const activeTool = groups.flatMap(([, entries]) => entries).find(([key]) => key === current);
  if (activeTool) summary.append(ctx.e('small', activeTool[1], 'muted plant-active-tool'));
  const choices = groups.map(([label, entries]) => ctx.div('plant-tool-group', ctx.e('strong',label,'small muted'),
    ...entries.map(([route, title, glyph]) => {
      const action = ctx.btn(title, () => to(route), 'link');
      action.prepend(icon(glyph));
      action.dataset.plantTool = route;
      if (route === current) action.setAttribute('aria-current','page');
      return action;
    })));
  more.append(summary, ctx.div('plant-tool-options', ...choices));
  more.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      more.open = false;
      summary.focus();
    }
  });
  more.addEventListener('focusout', event => {
    if (event.relatedTarget && !more.contains(event.relatedTarget)) more.open = false;
  });
  header.append(ctx.div('site-heading-actions',
    ctx.admin() ? ctx.btn(l('Lấy số liệu mới nhất', 'Fetch latest readings'), ctx.refreshReadings, 'secondary') : null,
    more));
  const primaryTabs = ctx.tabs(primary,current,to);
  primaryTabs.setAttribute('aria-label', l('Màn nhà máy','Plant pages'));
  container.append(ctx.div('site-masthead', header, ctx.div('plant-workspace-nav', primaryTabs)));
  const views = {overview:renderSubtabOverview,data:renderSubtabData,devices:renderSubtabDevices,
    alarms: () => ctx.card(l('Báo động từ hãng','Vendor alarms'), vendorAlarmHistory(ctx),
      ctx.btn(l('Mở cảnh báo nội bộ','Open internal alerts'), () => to('incidents'), 'link')),
    control:renderSubtabControl,schedules:renderSubtabSchedules,incidents:renderSubtabIncidents,
    journal:renderSubtabJournal,diagnostics:renderSubtabDiagnostics,reports:renderSubtabReports,
    network:renderSubtabNetwork,plant_info:renderSubtabPlantInfo};
  container.append(await (views[current] || renderSubtabOverview)(ctx,siteId,data,updateHeader));
  return container;
}
import { networkWorkspace } from './network-workspace.js';
