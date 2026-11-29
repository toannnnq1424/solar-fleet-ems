import { deviceHistoryPlot, deviceVendorChart } from './device-vendor-chart.js';
import { wideTable } from './wide-table.js';
import { l, t, date, number } from './i18n.js';
import { equipmentCatalog } from './equipment-labels.js';
import { equipmentScopeGroups, setEquipmentOptions } from './equipment-scope-select.js';
import { icon } from './icons.js';
import { downloadVendorSeries } from './vendor-series-csv.js';
import { openIncidentDraft } from './incident-draft.js';

const referencePattern = /^[a-f0-9]{32}$/;
const guidance = {
  grid_undervoltage: () => [
    l('Điện áp lưới thấp', 'Low grid voltage'),
    l('GoodWe nêu hai khả năng: điện áp lưới dưới ngưỡng hoặc sụt áp kéo dài.', 'GoodWe lists low grid voltage and a prolonged voltage dip as possible causes.'),
    l('Nếu sự cố lặp lại, nhờ đơn vị vận hành kiểm tra điện áp lưới.', 'If it recurs, ask the grid operator to check the supply voltage.'),
  ],
  residual_current: () => [
    l('Bảo vệ dòng rò (30 mA)', 'Residual current protection (30 mA)'),
    l('GoodWe nêu khả năng điện trở cách điện phía đầu vào giảm.', 'GoodWe lists reduced input-side insulation resistance as a possible cause.'),
    l('Nếu sự cố lặp lại, chuyển kỹ thuật viên kiểm tra cách điện chuỗi PV.', 'If it recurs, have a technician check PV string insulation.'),
  ],
};

function day(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const parsed = new Date(value + 'T00:00:00Z');
  return Number.isFinite(parsed.valueOf()) && parsed.toISOString().slice(0,10) === value ? parsed : null;
}
function plain(value, max) {
  return value == null || (typeof value === 'string' && value.length <= max && !/[<>\u0000-\u001f\u007f]/.test(value));
}
function clock(value) {
  if (value == null) return true;
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/.test(value)) return false;
  return !!day(value.slice(0,10)) && Number(value.slice(11,13)) <= 23 &&
    Number(value.slice(14,16)) <= 59 && Number(value.slice(17,19)) <= 59;
}

function alarmAction(e, label, handler, cls='secondary') {
  const node = e('button',label,cls);
  node.type = 'button';
  node.onclick = handler;
  return node;
}

async function readAlarmPage(api, selected, requested) {
  const result = await api('/devices/' + encodeURIComponent(selected) + '/vendor-alarm-history', requested);
  if (result?.device_id === selected && result.available === false && result.reason === 'adapter_feature_not_implemented') {
    return null;
  }
  if (result?.device_id !== selected || result.available !== true || result.source !== 'VENDOR_ALARM_HISTORY' ||
      result.control_eligible !== false || result.source_timestamp !== null || result.page_size !== 15 ||
      !Number.isSafeInteger(result.total) || result.total < 0 ||
      Object.keys(requested).some(key => result.query?.[key] !== requested[key]) ||
      !Array.isArray(result.entries) ||
      result.entries.length !== Math.min(15, Math.max(0,result.total - (requested.page - 1) * 15))) throw new Error('invalid_vendor_alarm_history');
  for (const [index, row] of result.entries.entries()) {
    if (!row || row.number !== index + 1 ||
        !plain(row.title,200) || !['occurring','recovered','unknown'].includes(row.state) ||
        !['fault','warning','unknown'].includes(row.level) || !clock(row.occurred_text) || !clock(row.recovered_text) ||
        (row.acknowledged != null && typeof row.acknowledged !== 'boolean') ||
        (row.transition != null && !['activated','deactivated'].includes(row.transition)) ||
        (row.guidance != null && !Object.hasOwn(guidance,row.guidance)) ||
        (row.curve_reference != null && (typeof row.curve_reference !== 'string' ||
          !referencePattern.test(row.curve_reference) || !row.occurred_text)) ||
        (requested.status !== 'all' && row.state !== requested.status) ||
        (requested.date_basis === 'recovery' && (!row.recovered_text ||
          row.recovered_text.slice(0,10) < requested.start_day || row.recovered_text.slice(0,10) > requested.end_day))) {
      throw new Error('invalid_vendor_alarm_history');
    }
  }
  return result;
}

function eventCurve(ui, device, row, current) {
  const {e, div, p, api} = ui;
  const heading = e('h4',l('Đồ thị quanh báo động','Chart around the alarm'));
  heading.tabIndex = -1;
  const powerLabel = l('Công suất tác dụng','Active power');
  const eventLabel = l('Mốc báo động','Alarm time');
  const status = p('', 'alarm-chart-status small muted');
  status.setAttribute('role','status');
  const plot = div('alarm-event-plot');
  const load = alarmAction(e,l('Tải đồ thị','Load chart'), async () => {
    if (!current() || !panel.isConnected) return;
    load.disabled = true;
    status.textContent = l('Đang tải đồ thị…','Loading chart…');
    try {
      const result = await api('/devices/' + encodeURIComponent(device) + '/vendor-alarm-curve',
        {reference:row.curve_reference});
      if (!current() || !panel.isConnected) return;
      if (result?.device_id !== device || result.available !== true || result.reference !== row.curve_reference ||
          result.occurred_text !== row.occurred_text || !Array.isArray(result.points) || result.points.length > 125 ||
          result.points.some((point, i) => !point || !point.time || !clock(point.time) ||
            (i > 0 && point.time <= result.points[i - 1].time) ||
            (point.power_kw !== null && !Number.isFinite(point.power_kw)))) throw new Error('invalid_alarm_curve');
      const hasSamples = result.points.some(point => point.power_kw !== null);
      if (hasSamples) {
        const series = [{id:'pAc', label:'active_power', unit:'kW', values:result.points.map(point => point.power_kw)}];
        const chart = deviceHistoryPlot({timestamps:result.points.map(point => point.time), series},
          series, 'kW', ui, {calendarEvent:row.occurred_text});
        const key = (tone,label) => div('alarm-chart-key ' + tone, e('span',label));
        plot.replaceChildren(chart,div('alarm-chart-legend',
          key('power',powerLabel), key('event',eventLabel + ' · ' + row.occurred_text.slice(11))));
      }
      status.textContent = hasSamples ? l('Đã tải đồ thị','Chart loaded') : l('Hãng chưa có số đo cho sự kiện này.','No readings for this event.');
      panel.classList.toggle('is-loaded',hasSamples);
      if (document.activeElement === load) heading.focus({preventScroll:true});
      load.hidden = true;
    } catch (error) {
      if (!current() || !panel.isConnected) return;
      status.textContent = error?.code === 'vendor_alarm_selection_expired'
        ? l('Hãy tải lại danh sách báo động rồi mở lại dòng này.', 'Refresh the alarm list and reopen this row.')
        : l('Chưa tải được đồ thị. Thử lại sau.', 'Could not load the chart. Try again later.');
    } finally { load.disabled = false; }
  });
  const panel = div('alarm-day-chart alarm-event-card',
    div('vendor-alarm-detail-heading',div('alarm-chart-heading',icon('activity'),
      div('alarm-chart-title',heading,e('span',l('Giờ theo hãng','Vendor time'),'small muted'))),load),status,plot);
  return panel;
}

function acknowledgementLabel(value) {
  return value === true ? l('Đã xác nhận','Acknowledged') :
    value === false ? l('Chưa xác nhận','Unacknowledged') : l('Chưa có thông tin','Not reported');
}

function alarmLabels(row) {
  const state = row.transition === 'activated' ? l('Đã kích hoạt','Activated') :
    row.transition === 'deactivated' ? l('Đã ngừng','Deactivated') : row.state === 'occurring' ? l('Đang xảy ra','Occurring') :
    row.state === 'recovered' ? l('Đã phục hồi','Recovered') : l('Chưa xác định','Unknown');
  const level = row.level === 'fault' ? l('Sự cố','Fault') : row.level === 'warning' ? l('Cảnh báo','Warning') : '—';
  const rawTitle = row.title || '', translated = t(rawTitle);
  const unresolved = translated === rawTitle && /^[A-Za-z][A-Za-z0-9_.:-]*_[A-Za-z0-9_.:-]+$/.test(rawTitle);
  const notes = Object.hasOwn(guidance,row.guidance) ? guidance[row.guidance]() : null;
  const title = notes?.[0] || (translated && !unresolved ? translated : l('Báo động thiết bị','Equipment alarm'));
  return {state, level, title, unresolved, notes, acknowledgement:acknowledgementLabel(row.acknowledged)};
}

function alarmHeaders() {
  return [l('Tên báo động','Alarm'),l('Thiết bị','Equipment'),l('Trạng thái','Status'),
    l('Mức báo động','Level'),l('Thời gian theo hãng','Vendor time'),l('Nhà máy','Plant'),
    l('Xác nhận tại hãng','Vendor acknowledgement')];
}

function alarmResults(ui, records, current, empty, filters) {
  const {e, div, p, select, field, input} = ui;
  if (!records.length) return p(empty,'empty-state');
  const label = l('Xác nhận trên các trang đã đọc','Acknowledgement on loaded pages');
  const choices = [['all',l('Tất cả','All')], ['yes',acknowledgementLabel(true)],
    ['no',acknowledgementLabel(false)], ['unknown',acknowledgementLabel(null)]];
  const picker = select(choices, filters.acknowledgement);
  picker.setAttribute('aria-label', label);
  const search = input('search');
  search.value = filters.search;
  search.maxLength = 120;
  search.placeholder = l('Tên báo động, thiết bị hoặc nhà máy','Alarm, equipment or plant name');
  const count = e('span','','small muted');
  const list = div('vendor-alarm-filtered-list');
  let shown = [];
  const exportLabel = l('Tải CSV danh sách hiển thị','Download visible alarms CSV');
  const download = alarmAction(e,exportLabel,() => {
    if (!current() || !list.isConnected || !shown.length) return;
    const headers = alarmHeaders();
    headers.splice(5,0,l('Thời gian phục hồi','Recovered at'));
    headers.push(l('Hãng','Vendor'),l('Số sê-ri','Serial number'));
    downloadVendorSeries('solarone-vendor-alarms.csv',headers,shown.map(({row,equipmentRow}) => {
      const labels = alarmLabels(row);
      return [labels.title,equipmentRow?.label,labels.state,labels.level,row.occurred_text,row.recovered_text,
        equipmentRow?.site,labels.acknowledgement,equipmentRow?.vendor,equipmentRow?.serial];
    }));
  });
  download.prepend(icon('download'));
  function render() {
    const needle = search.value.trim().toLocaleLowerCase();
    shown = records.filter(({row,equipmentRow}) => {
      const matchesAcknowledgement = picker.value === 'all' || picker.value ===
        (row.acknowledged === true ? 'yes' : row.acknowledged === false ? 'no' : 'unknown');
      if (!matchesAcknowledgement || !needle) return matchesAcknowledgement;
      return [alarmLabels(row).title,row.title,equipmentRow.label,equipmentRow.site,equipmentRow.vendor]
        .filter(Boolean).some(value => value.toLocaleLowerCase().includes(needle));
    });
    download.disabled = !shown.length;
    count.textContent = number(shown.length,0) + ' / ' + number(records.length,0) +
      l(' bản ghi đã đọc',' loaded records');
    list.replaceChildren(alarmRows(ui, shown, current) ||
      p(needle
        ? l('Không có báo động đã đọc khớp tìm kiếm.', 'No loaded alarms match the search.')
        : l('Các trang đã đọc không có báo động khớp bộ lọc xác nhận.',
          'No loaded alarms match the acknowledgement filter.'),'empty-state'));
  }
  search.oninput = picker.onchange = () => {
    if (!current()) return;
    filters.acknowledgement = picker.value;
    filters.search = search.value;
    render();
  };
  render();
  return div('stack vendor-alarm-view',
    div('vendor-alarm-view-tools',
      field(l('Tìm trong báo động đã đọc','Search loaded alarms'),search),
      field(label,picker),div('vendor-alarm-view-actions',count,download)),list);
}

function alarmFollowup(ui, equipment, title, row, current, parent) {
  if (!ui.operator?.() || !ui.form || !ui.go) return null;
  return alarmAction(ui.e, l('Soạn phiếu theo dõi trong SolarOne','Draft SolarOne follow-up'), () => {
    if (!current()) return;
    const context = [[l('Báo động do hãng hiển thị','Alarm displayed by vendor'), title],
      [l('Hãng','Vendor'),equipment.vendor], [l('Mã báo động','Alarm code'),row.code],
      [l('Thời gian xảy ra','Occurred at'),row.occurred_text],
      [l('Thời gian phục hồi','Recovered at'),row.recovered_text]]
      .filter(([,value]) => value).map(([label,value]) => label + ' · ' + value).join('\n');
    openIncidentDraft(ui, {equipment,title,context,parent,
      onSaved: record => {
        if (!current()) return;
        if (parent instanceof HTMLDialogElement) parent.close();
        ui.closeDialog?.();
        ui.state.site = equipment.device.site_id;
        const reference = typeof record?.id === 'string' && /^[\w-]{1,100}$/.test(record.id) ? record.id : '';
        return ui.go('incidents', reference, 'main');
      }});
  }, 'secondary');
}

function alarmRows(ui, records, current) {
  if (!records.length) return null;
  const {e, div, p, table} = ui;
  const action = (label, handler, cls) => alarmAction(e, label, handler, cls);
  const detailLabel = l('Chi tiết báo động','Alarm details');
  const detail = e('dialog','','side-panel vendor-alarm-detail');
  detail.setAttribute('aria-label',detailLabel);
  const rows = records.map(({row, equipmentRow}) => {
    const selected = equipmentRow.device.id;
    const labels = alarmLabels(row);
    const {notes, title:titleText, unresolved:unresolvedKey} = labels;
    const state = e('span',labels.state,'badge ' + (row.state === 'occurring' ? 'warn' : row.state === 'recovered' ? 'good' : ''));
    const levelBadge = () => e('span',labels.level,'badge ' + (row.level === 'fault' ? 'bad' : row.level === 'warning' ? 'warn' : ''));
    const times = div('stack gap-xs', e('span',row.occurred_text || '—'),
      row.recovered_text ? e('small',l('Kết thúc: ','Ended: ') + row.recovered_text,'muted') : null);
    const title = action(titleText, () => {
      if (!current()) return;
      const heading = e('h2',detailLabel);
      heading.tabIndex = -1;
      const close = action('', () => detail.close(), 'icon-button');
      close.append(icon('close'));
      close.setAttribute('aria-label',l('Đóng chi tiết','Close details'));
      const fact = (label,value) => div('vendor-alarm-fact',e('span',label,'small muted'),e('strong',value || '—'));
      const inDetail = () => current() && detail.open;
      const plot = row.curve_reference ? eventCurve(ui,selected,row,inDetail)
        : row.occurred_text && equipmentRow?.device.type === 'INVERTER' ? div('alarm-day-chart',
        e('h4', l('Đồ thị vận hành cùng ngày', 'Operation chart for the alarm day')),
        p(l('Mốc giờ của báo động và đồ thị có nguồn riêng. Đồ thị giúp xem bối cảnh vận hành trong ngày.',
          'Alarm and chart times come from separate sources. The chart provides context for the day.'), 'small muted'),
        deviceVendorChart(ui, selected, {operationDay:row.occurred_text.slice(0,10), inContext:inDetail})) : null;
      const draft = alarmFollowup(ui, equipmentRow, titleText, row, inDetail, detail);
      const occurredDay = row.occurred_text?.slice(0,10);
      const openReport = ui.go && equipmentRow.device.type === 'INVERTER' && day(occurredDay) &&
        action(l('Mở báo cáo ngày báo động','Open alarm-day report'), () => {
          if (!inDetail()) return;
          const device = ui.state.fleet.devices.find(item => item.id === selected &&
            item.site_id === equipmentRow.device.site_id && item.integration_id === equipmentRow.device.integration_id);
          if (!device || !ui.state.fleet.sites.some(site => site.id === device.site_id)) return;
          detail.close();
          ui.closeDialog?.();
          ui.state.site = device.site_id;
          const account = ui.state.me?.user?.id;
          ui.state.inverterReportCenter = {mode:'operation', subject:device.id, account,
            chartStart:{account, siteId:device.site_id, device:device.id,
              selection:{day:occurredDay, alarmDay:occurredDay}}};
          return ui.go('reports', '', 'inverter-report');
        }, 'secondary');
      const note = (glyph,label,text) => div('vendor-alarm-note',
        div('alarm-note-heading',icon(glyph),e('h4',label)),p(text));
      detail.replaceChildren(div('side-panel-heading',heading,close),div('side-panel-content vendor-alarm-detail-content',
        div('vendor-alarm-detail-banner',div('alarm-detail-symbol',icon('activity')),
          div('alarm-detail-title',div('row-wrap',levelBadge(),state.cloneNode(true)),e('h3',titleText))),
        div('vendor-alarm-detail-facts',
          fact(l('Nhà máy','Plant'),equipmentRow?.site),
          fact(l('Thiết bị','Equipment'),equipmentRow?.label),
          fact(l('Thời gian xảy ra','Occurred at'),row.occurred_text),
          fact(l('Thời gian phục hồi','Recovered at'),row.recovered_text),
          row.acknowledged == null ? null : fact(l('Xác nhận tại hãng','Vendor acknowledgement'),
            labels.acknowledgement)),
        draft || openReport ? div('directory-action-bar alarm-detail-actions', draft || null, openReport || null) : null, plot,
        notes ? div('vendor-alarm-notes',
          note('info',l('Nguyên nhân có thể','Possible cause'),notes[1]),
          note('tool',l('Hướng xử lý','Suggested follow-up'),notes[2])) : null));
      detail.addEventListener('close', () => {
        if (detail.open) return;
        detail.replaceChildren();
        if (title.isConnected) title.focus({preventScroll:true});
      }, {once:true});
      detail.showModal();
      detail.scrollTop = 0;
      heading.focus({preventScroll:true});
    },'vendor-alarm-row-title');
    title.setAttribute('aria-haspopup','dialog');
    let titleCell = title;
    if (unresolvedKey && !notes) {
      const diagnostic = e('details','','reading-details');
      diagnostic.append(e('summary',l('Mã báo động','Alarm code')),e('small',row.title,'muted'));
      titleCell = div('stack gap-xs',title,diagnostic);
    }
    const plant = div('stack gap-xs', e('span',equipmentRow.site), e('small',equipmentRow.vendor || '—','muted'));
    return [titleCell, equipmentRow?.label || '—', state, levelBadge(), times, plant,
      e('span',labels.acknowledgement,'badge ' + (row.acknowledged === true ? 'good' : row.acknowledged === false ? 'warn' : ''))];
  });
  const headings = alarmHeaders();
  const values = wideTable(table(headings, rows), l('Danh sách báo động','Alarm list'));
  values.classList.add('responsive-record-table');
  values.querySelectorAll('tr').forEach((row,index) => {
    row.classList.add(index ? 'record-row' : 'record-header');
    if (index) [...row.children].forEach((cell,column) => {cell.dataset.label = headings[column];});
  });
  return div('vendor-alarm-results', detail, values);
}

const PLANT_BATCH_SIZE = 4;
const PLANT_RETRY_STATUSES = new Set(['failed','quota','paused']);
const quotaReached = error => error?.status === 429 ||
  ['vendor_rate_limited', 'vendor_backoff_active', 'local_rate_budget_exhausted'].includes(error?.code);
const accessChanged = error => [401,403,404].includes(error?.status) || error?.code === 'session_authority_changed';

// One page per selected device. The local scope reads bracket the vendor reads
// so a moved or replaced device cannot contribute rows to the selected plant.
export async function readPlantAlarmPages(api, siteId, ids, jobs, query, current, previous) {
  const params = new URLSearchParams({site_id: siteId});
  for (const id of ids) params.append('device_id', id);
  async function scope() {
    const result = await api('/incidents/vendor-alarm-scope?' + params);
    const validRevision = value => Number.isSafeInteger(value) && value > 0;
    if (result?.site_id !== siteId || !validRevision(result.site_revision) || !result.devices ||
        typeof result.devices !== 'object' || Array.isArray(result.devices) ||
        Object.entries(result.devices).some(([id, revision]) => !ids.includes(id) || !validRevision(revision))) {
      throw new Error('invalid_vendor_alarm_scope');
    }
    return {site: result.site_revision, devices: new Map(Object.entries(result.devices))};
  }
  if (!current()) return null;
  const before = await scope();
  const outcomes = new Map();
  let paused = false;
  for (const [id, page] of jobs) {
    if (!current()) return null;
    const revision = before.devices.get(id);
    let status = 'changed', result;
    if (revision) {
      if (paused) status = 'paused';
      else try {
        result = await readAlarmPage(api, id, {...query, page});
        status = result ? 'read' : 'unsupported';
      } catch (error) {
        if (error?.status === 403 && error.code === 'site_access_denied') status = 'changed';
        else {
          if ([401, 403].includes(error?.status)) throw error;
          paused = quotaReached(error);
          status = paused ? 'quota' : 'failed';
        }
      }
    }
    outcomes.set(id, {status, result, page, revision, site: before.site});
  }
  if (!current()) return null;
  const after = await scope();
  if (!current()) return null;
  return new Map(ids.flatMap(id => {
    const item = outcomes.get(id) || previous.get(id);
    if (!item) return [];
    if (item.revision && item.revision === after.devices.get(id) && item.site === after.site) return [[id, item]];
    return [[id, {status:'changed', page:item.page}]];
  }));
}

// Native vendor records stay separate from internal incidents and are read only on demand.
export function vendorAlarmHistory(ui, initialDeviceId = '', {fixedDevice = false} = {}) {
  const {e, div, p, input, select, field, api, state} = ui;
  const action = (label, handler, cls) => alarmAction(e, label, handler, cls);
  const authority = () => JSON.stringify([state.me?.user?.id, state.me?.user?.role, state.me?.user?.site_ids]);
  const openingSite = state.site || '', openingUser = authority(), openingRoute = location.hash;
  const inWorkspace = () => root.isConnected && location.hash === openingRoute &&
    (state.site || '') === openingSite && authority() === openingUser;
  const catalogue = equipmentCatalog(state.fleet.devices, state.fleet.sites)
    .filter(row => (!openingSite || row.device.site_id === openingSite) &&
      (!fixedDevice || row.device.id === initialDeviceId));
  const equipment = setEquipmentOptions(select([]), catalogue);
  if (catalogue.some(row => row.device.id === initialDeviceId)) equipment.value = initialDeviceId;
  equipment.setAttribute('aria-label', l('Thiết bị xem cảnh báo hãng', 'Equipment for vendor alarms'));
  const sites = state.fleet.sites.filter(site => !openingSite || site.id === openingSite);
  const initialPlant = openingSite || (sites.length === 1 ? sites[0].id : '');
  const plant = select([['', l('Chọn nhà máy', 'Choose plant')], ...sites.map(site => [site.id, [site.name, site.vendor].filter(Boolean).join(' · ')])], initialPlant);
  const group = select([], '');
  const groupLabel = l('Nhóm biến tần', 'Inverter group');
  group.setAttribute('aria-label', groupLabel);
  const groupField = field(groupLabel, group);
  const plantDevices = new Map();
  for (const scope of equipmentScopeGroups(catalogue.filter(row => row.device.type === 'INVERTER'))) {
    if (!plantDevices.has(scope.siteId)) plantDevices.set(scope.siteId, []);
    const batches = plantDevices.get(scope.siteId);
    const count = scope.entries.length;
    for (let offset = 0; offset < count; offset += PLANT_BATCH_SIZE) {
      const end = Math.min(offset + PLANT_BATCH_SIZE, count);
      batches.push({
        label: scope.label + ' · ' + number(offset + 1,0) + '–' + number(end,0) + ' / ' + number(count,0),
        entries: scope.entries.slice(offset, end),
      });
    }
  }
  const groupDevices = () => plantDevices.get(plant.value)?.[group.value]?.entries || [];
  const scopeDevices = () => mode === 'plant' ? groupDevices() : catalogue.filter(row => row.device.id === equipment.value);
  const transitionVendors = new Set((state.providers || []).filter(provider => provider.alarm_history_mode === 'transitions')
    .map(provider => provider.id));
  const transitionsOnly = () => {
    const entries = scopeDevices();
    return entries.length > 0 && entries.every(entry => transitionVendors.has(entry.vendor));
  };
  const equipmentField = field(l('Thiết bị','Equipment'), equipment);
  const plantField = field(l('Nhà máy','Plant'), plant);
  const from = input('date'), to = input('date');
  const today = new Date(), end = new Date(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()));
  to.value = end.toISOString().slice(0,10);
  const startOfRange = days => new Date(end.valueOf() - (days - 1) * 86400000).toISOString().slice(0,10);
  from.value = startOfRange(7);
  const status = select([['all', l('Tất cả', 'All')], ['occurring', l('Đang xảy ra', 'Occurring')],
    ['recovered', l('Đã phục hồi', 'Recovered')]], 'all');
  status.setAttribute('aria-label', l('Trạng thái cảnh báo hãng', 'Vendor alarm status'));
  const basisLabel = l('Lọc ngày theo','Date basis');
  const dateBasis = select([['occurrence',l('Ngày xảy ra','Occurrence date')],
    ['recovery',l('Ngày phục hồi','Recovery date')]],'occurrence');
  dateBasis.setAttribute('aria-label', basisLabel);
  let occurrenceStatus = status.value;
  const basisField = field(basisLabel,dateBasis), statusField = field(l('Trạng thái','Status'),status);
  const transitionHint = p(l('Nhật ký ghi theo ngày phát sinh sự kiện.', 'Log dates refer to when each event occurred.'), 'field-help');
  const scopeSlot = div('vendor-alarm-scope', plantField);
  const dateFields = div('vendor-alarm-filters', basisField,
    field(l('Từ ngày (lịch hãng)','From date (vendor calendar)'),from),
    field(l('Đến ngày (lịch hãng)','To date (vendor calendar)'),to));
  const rangeSummary = e('span','','small muted vendor-alarm-range-summary');
  const displayDay = new Intl.DateTimeFormat(undefined, {dateStyle:'short', timeZone:'UTC'});
  const rangeStatus = p('','small bad vendor-alarm-range-status');
  rangeStatus.setAttribute('role','status');
  const output = div('stack vendor-alarm-output');
  output.setAttribute('aria-live', 'polite');
  const currentVendors = new Set((state.providers || []).filter(provider => provider.native_current_alarms)
    .map(provider => provider.id));
  const currentStatus = p(l('Chưa đọc từ hãng.', 'Not yet read from vendor.'),'small muted');
  currentStatus.setAttribute('role', 'status');
  const currentIdentity = e('span', '', 'small muted');
  const currentRows = div('stack gap-xs');
  const currentBox = div('vendor-alarm-current stack gap-xs', currentStatus,currentRows);
  const root = div('stack vendor-alarm-history');
  let generation = 0, currentGeneration = 0, pending = false, page = 0, total = 0;
  let plantBusy = false, currentBusy = false, historyBlocked = false, currentBlocked = false;
  let retryPage, retryPlantJobs, currentBinding;
  let preferCurrent = true;
  let mode;
  const resultFilters = {acknowledgement:'all',search:''};
  let plantResults = new Map();
  const fingerprint = device => JSON.stringify(device ? [device.id,device.site_id,device.integration_id,
    device.vendor_id || device.serial,device.type] : null);
  const bindings = new Map(catalogue.map(({device}) => [device.id, fingerprint(device)]));
  const sameBinding = id => bindings.get(id) === fingerprint(state.fleet.devices.find(device => device.id === id));
  const currentTarget = () => {
    const entries = scopeDevices();
    return entries.length === 1 && currentVendors.has(entries[0].vendor) ? entries[0] : null;
  };
  const showingCurrent = () => preferCurrent && !!currentTarget();
  const query = requestedPage => {
    const transitions = transitionsOnly();
    return {start_day: from.value, end_day: to.value, status: transitions ? 'all' : status.value, page: requestedPage,
      ...(!transitions && dateBasis.value === 'recovery' ? {date_basis:'recovery'} : {})};
  };
  const invalid = () => {
    const start = day(from.value), end = day(to.value);
    return !start || !end || end < start || end - start > 30 * 86400000;
  };
  const sync = () => {
    const transitions = transitionsOnly();
    const badDates = invalid();
    const currentView = showingCurrent();
    const historyBusy = pending || plantBusy;
    const busy = historyBusy || currentBusy;
    const hasScope = scopeDevices().length > 0;
    rangeStatus.textContent = badDates ?
      l('Chọn khoảng từ 1 đến 31 ngày, theo thứ tự từ ngày đầu đến ngày cuối.',
        'Choose a range of 1–31 days, from the first day to the last.') : '';
    rangeStatus.hidden = !badDates;
    const range = [2,7,30].find(days => from.value === startOfRange(days) && to.value === end.toISOString().slice(0,10));
    const dateLabel = !transitions && dateBasis.value === 'recovery'
      ? l('Ngày phục hồi','Recovery dates') : l('Ngày xảy ra','Occurrence dates');
    rangeSummary.textContent = badDates ? '' : [
      range ? rangeLabel(range) : dateLabel,
      displayDay.format(day(from.value)) + ' – ' + displayDay.format(day(to.value)),
      range && dateBasis.value === 'recovery' && !transitions ? dateLabel : '',
    ].filter(Boolean).join(' · ');
    dateFields.classList.toggle('vendor-alarm-transition-filters', transitions);
    basisField.hidden = statusField.hidden = transitions;
    transitionHint.hidden = !transitions;
    read.textContent = currentView
      ? currentRetry ? l('Thử đọc lại cảnh báo hiện hành','Retry current alarms') : l('Đọc cảnh báo hiện hành','Read current alarms')
      : retryPage ? l('Thử lại trang này','Retry this page')
      : retryPlantJobs ? l('Thử lại lần đọc','Retry read')
      : mode === 'plant' ? l('Đọc cảnh báo nhà máy','Read plant alarms') : l('Đọc cảnh báo','Read alarms');
    read.disabled = busy || (currentView ? currentBlocked : !hasScope || badDates || historyBlocked);
    previous.disabled = pending || page <= 1;
    next.disabled = pending || !page || page >= 100 || page * 15 >= total;
    plantMode.disabled = deviceMode.disabled = historyBusy;
    viewModes.hidden = !currentTarget();
    switches.hidden = !!initialDeviceId && viewModes.hidden;
    target.hidden = scopeSlot.hidden && groupField.hidden && noEquipment.hidden;
    currentMode.disabled = historyMode.disabled = historyBusy;
    currentMode.setAttribute('aria-pressed', String(currentView));
    historyMode.setAttribute('aria-pressed', String(!currentView));
    currentIdentity.hidden = currentBox.hidden = !currentView;
    historyQuery.hidden = output.hidden = currentView;
    plant.disabled = plantBusy || !!openingSite;
    plantHint.hidden = mode !== 'plant' || groupField.hidden;
    group.disabled = plantBusy;
    from.disabled = to.disabled = plantBusy;
    dateBasis.disabled = plantBusy || transitions;
    status.disabled = plantBusy || transitions || dateBasis.value === 'recovery';
    for (const range of ranges.children) range.disabled = plantBusy;
    pageInfo.textContent = page ? l('Trang ','Page ') + number(page,0) + ' · ' +
      number(total,0) + l(' bản ghi',' records') : '';
    pagination.hidden = currentView || mode !== 'device' || !page;
    if (busy) root.setAttribute('aria-busy','true');
    else root.removeAttribute('aria-busy');
  };
  const clear = (scopeChanged = false) => {
    ++generation; page = total = 0; plantResults = new Map();
    retryPage = retryPlantJobs = undefined;
    if (scopeChanged) {
      historyBlocked = false;
      resultFilters.acknowledgement = 'all'; resultFilters.search = '';
    }
    const prompt = historyBlocked ? l('Quyền hoặc phạm vi đã đổi. Hãy làm mới màn hình.',
      'Access or scope changed. Refresh the workspace.')
      : scopeDevices().length ? l('Chưa đọc lịch sử theo bộ lọc này.', 'History has yet to be read for these filters.')
      : mode === 'device' ? (fixedDevice ? l('Thiết bị không còn trong phạm vi xem.', 'This equipment is unavailable in your scope.')
        : l('Chọn thiết bị để đọc cảnh báo.', 'Choose equipment to read its alarms.'))
      : plant.value ? '' : l('Chọn nhà máy để đọc cảnh báo.', 'Choose a plant to read its alarms.');
    output.replaceChildren(...(prompt ? [p(prompt,'muted vendor-alarm-prompt')] : []));
    sync();
  };
  let currentRetry = false;
  const resetCurrent = () => {
    const target = currentTarget();
    const binding = bindings.get(target?.device.id);
    if (binding !== currentBinding) {
      currentBinding = binding;
      ++currentGeneration;
      currentBlocked = currentRetry = false;
      currentRows.replaceChildren();
      currentStatus.textContent = l('Chưa đọc từ hãng.', 'Not yet read from vendor.');
    }
    currentIdentity.textContent = target?.label || '';
  };
  async function loadCurrent() {
    if (!showingCurrent() || read.disabled || !inWorkspace()) return;
    const equipment = currentTarget(), selected = equipment?.device.id;
    if (!selected || !sameBinding(selected)) return;
    const request = ++currentGeneration;
    const current = () => request === currentGeneration && inWorkspace() &&
      currentTarget()?.device.id === selected && sameBinding(selected);
    const focused = document.activeElement === read;
    currentBusy = true; currentRetry = false; currentRows.replaceChildren();
    currentStatus.textContent = l('Đang đọc trạng thái hiện hành…', 'Reading current alarms…');
    sync();
    try {
      const result = await api('/devices/' + encodeURIComponent(selected) + '/vendor-current-alarms');
      if (!current()) return;
      if (result?.device_id !== selected) throw new Error('invalid_vendor_current_alarms');
      if (result.available === false) {
        currentStatus.textContent = l('Hãng chưa cung cấp trạng thái hiện hành.', 'Current alarms are unavailable for this connection.');
        return;
      }
      if (result.available !== true || result.source !== 'VENDOR_CURRENT_ALARMS' ||
          typeof result.received_at !== 'string' || !Number.isFinite(Date.parse(result.received_at)) ||
          !Array.isArray(result.entries) || result.entries.length > 200 ||
          result.entries.some(row => !row || typeof row.code !== 'string' || !/^[0-9]{1,5}$/.test(row.code) ||
            !clock(row.occurred_text))) throw new Error('invalid_vendor_current_alarms');
      const count = result.entries.length;
      currentStatus.textContent = (count ? number(count,0) + l(' cảnh báo hãng đang báo', ' current alarms reported') :
        l('Hãng không báo cảnh báo hiện hành.', 'The vendor reports no current alarms.')) +
        ' · ' + l('Nhận lúc ', 'Received ') + date(result.received_at);
      for (const row of result.entries) {
        const title = row.event === 'low_battery' ? l('Pin yếu', 'Low battery') : l('Sự kiện từ hãng','Vendor event');
        currentRows.append(div('vendor-alarm-current-row row-wrap', e('strong',title),
          e('span',l('Mã ', 'Code ') + row.code + (row.occurred_text ? ' · ' + row.occurred_text : ''),'small muted'),
          alarmFollowup(ui, equipment, title, row, () => current() && showingCurrent(), root)));
      }
    } catch (failure) {
      if (!current()) return;
      currentBlocked = accessChanged(failure);
      currentRetry = !currentBlocked;
      currentStatus.textContent = currentBlocked ? l('Quyền hoặc phạm vi thiết bị đã đổi. Hãy làm mới màn hình.',
        'Equipment access or scope changed. Refresh the workspace.')
        : quotaReached(failure) ? l('Đã tới giới hạn đọc. Hãy thử lại sau.', 'The read limit was reached. Try again later.')
        : l('Chưa đọc được trạng thái hiện hành.', 'Could not read current alarms.');
    } finally {
      currentBusy = false;
      if (!current() && request === currentGeneration && inWorkspace()) {
        currentBlocked = true;
        currentStatus.textContent = l('Thiết bị vừa thay đổi. Hãy làm mới màn hình.', 'The equipment record changed. Refresh the workspace.');
      }
      sync();
      if (current() && focused && !read.disabled && document.activeElement === document.body) {
        read.focus({preventScroll:true});
      }
    }
  }

  async function load(requestedPage) {
    if (mode !== 'device' || showingCurrent() || read.disabled || !inWorkspace()) return;
    const selected = equipment.value, request = ++generation, requested = query(requestedPage);
    const current = () => inWorkspace() && request === generation && equipment.value === selected &&
      sameBinding(selected);
    if (!current()) return invalidateHistory();
    const readFocused = document.activeElement === read;
    const moveFocus = output.contains(document.activeElement) || pagination.contains(document.activeElement);
    pending = true; retryPage = undefined; sync();
    output.replaceChildren(p(l('Đang đọc cảnh báo…', 'Reading alarms…'), 'muted'));
    try {
      const result = await readAlarmPage(api, selected, requested);
      if (!current()) return;
      output.replaceChildren();
      if (!result) {
        page = total = 0;
        output.append(p(l('Kết nối này chưa hỗ trợ đọc lịch sử cảnh báo.',
          'This connection does not support vendor alarm history.'), 'muted'));
        return;
      }
      page = requestedPage; total = result.total;
      const equipmentRow = catalogue.find(item => item.device.id === selected);
      const records = result.entries.map(row => ({row, equipmentRow}));
      output.append(alarmResults(ui, records, current,
        l('Hãng không trả bản ghi nào trong phạm vi đã chọn.','The vendor returned no records for this selection.'),
        resultFilters));
      const details = e('details','','reading-details');
      details.append(e('summary',l('Thông tin lần đọc','Read details')),
        p(l('Ngày theo lịch hãng. Giờ trong bản ghi được giữ nguyên; chưa dùng để xác minh lệnh hoặc tự tạo sự cố nội bộ.',
          'Dates use the vendor calendar. Record times are preserved; they do not verify commands or automatically create internal incidents.'),'field-help'));
      if (result.received_at) details.append(p(l('SolarOne nhận: ','Received by SolarOne: ') + date(result.received_at),'field-help'));
      output.append(details);
    } catch (failure) {
      if (current()) {
        const atLimit = quotaReached(failure);
        page = total = 0;
        historyBlocked = accessChanged(failure);
        retryPage = historyBlocked ? undefined : requestedPage;
        const text = historyBlocked
          ? l('Phạm vi thiết bị đã đổi. Hãy cập nhật danh mục trước khi đọc lại.',
            'Equipment access changed. Refresh the inventory before reading again.')
          : atLimit
            ? l('Đã tới giới hạn đọc. Có thể thử lại trang này sau.',
              'The read limit was reached. Try this page again later.')
            : l('Chưa đọc được trang ', 'Could not read page ') + number(requestedPage,0) + '.';
        const error = p(text,'bad');
        error.setAttribute('role','alert'); output.replaceChildren(error);
      }
    } finally {
      pending = false;
      if (!current() && request === generation && inWorkspace()) return invalidateHistory();
      sync();
      const focus = document.activeElement;
      if (current() && (readFocused || moveFocus) &&
          (focus === document.body || focus === read || pagination.contains(focus))) {
        (moveFocus && page ? pageInfo : read.disabled ? output : read).focus({preventScroll:true});
      }
    }
  }
  function invalidateHistory() {
    historyBlocked = true;
    clear();
  }

  function renderPlant(targets, current) {
    const records = [], deviceStatus = [];
    let successes = 0;
    for (const entry of targets) {
      const id = entry.device.id;
      const item = plantResults.get(id);
      const buttons = [];
      let label;
      if (item?.status === 'read') {
        ++successes;
        const {result, page} = item;
        for (const row of result.entries) records.push({row, equipmentRow: entry});
        label = l('Trang ', 'Page ') + number(page,0) + ' · ' +
          number(result.total,0) + l(' bản ghi theo thiết bị', ' records for this device');
        if (page > 1) buttons.push(action(l('Trang trước','Previous page'), () => loadPlant([[id, page - 1]])));
        if (page < 100 && page * result.page_size < result.total) {
          buttons.push(action(l('Trang sau','Next page'), () => loadPlant([[id, page + 1]])));
        }
      } else {
        label = ({
          unsupported: l('Kết nối chưa hỗ trợ', 'Connection does not support this read'),
          failed: l('Lỗi khi đọc', 'Read failed'),
          quota: l('Tạm dừng do giới hạn đọc', 'Paused at request limit'),
          paused: l('Chưa đọc do giới hạn', 'Skipped after request limit'),
          changed: l('Dữ liệu hoặc phạm vi thiết bị vừa đổi.', 'The equipment record or scope changed.'),
        })[item?.status] || l('Chưa đọc', 'Not read');
        if (PLANT_RETRY_STATUSES.has(item?.status) || item?.status === 'changed') {
          buttons.push(action(l('Thử lại','Retry'), () => loadPlant([[id, item.page]])));
        }
      }
      const description = div('stack gap-xs', e('strong',entry.title), e('small',label,'muted'));
      const paging = div('row-wrap', ...buttons);
      paging.setAttribute('role', 'group');
      paging.setAttribute('aria-label', entry.label);
      deviceStatus.push(div('vendor-alarm-coverage-row', description, buttons.length ? paging : null));
    }
    const dateField = query(1).date_basis === 'recovery' ? 'recovered_text' : 'occurred_text';
    records.sort((a, b) => (b.row[dateField] || '').localeCompare(a.row[dateField] || ''));
    const count = number(successes,0) + ' / ' + number(targets.length,0);
    const title = e('h3', l('Đã đọc ', 'Read ') + count + l(' biến tần trong nhóm', ' inverters in this group'));
    title.tabIndex = -1;
    const coverage = div('vendor-alarm-coverage', title, ...deviceStatus);
    const empty = successes === targets.length
      ? l('Các trang đã đọc không có bản ghi cho bộ lọc này.', 'The pages read have no records for this filter.')
      : l('Chưa có bản ghi hiển thị. Kết quả nhóm còn thiếu.', 'There are no records to show. Group coverage is incomplete.');
    const details = e('details','','reading-details');
    details.append(e('summary',l('Phạm vi lần đọc','Read coverage')),
      p(l('Bảng gộp các trang đang mở và sắp theo giờ lịch hãng. Xem số trang và kết quả riêng của từng biến tần.',
        'The table combines the open pages and sorts by the vendor’s calendar labels. Page and read status are shown per inverter.'),
      'field-help'));
    output.replaceChildren(coverage, alarmResults(ui, records, current, empty, resultFilters), details);
    return title;
  }

  async function loadPlant(selectedPages) {
    if (mode !== 'plant' || showingCurrent() || read.disabled || !inWorkspace()) return;
    const selectedPlant = plant.value, selectedGroup = group.value, targets = groupDevices();
    if (!selectedPlant || !targets.length) return;
    const ids = targets.map(entry => entry.device.id);
    const jobs = selectedPages || ids.map(id => [id,1]);
    const request = ++generation;
    const current = () => inWorkspace() && request === generation && selectedPlant === plant.value &&
      selectedGroup === group.value && ids.every(sameBinding);
    if (!current()) return invalidateHistory();
    const readFocused = document.activeElement === read;
    const moveFocus = output.contains(document.activeElement);
    let heading;
    plantBusy = true; retryPlantJobs = undefined; sync();
    output.replaceChildren(p(l('Đang đọc cảnh báo nhà máy…','Reading plant alarms…'),'muted'));
    try {
      const result = await readPlantAlarmPages(api, selectedPlant, ids, jobs, query(1), current, plantResults);
      if (!result || !current()) return;
      plantResults = result;
      const remaining = [...result].filter(([, item]) => PLANT_RETRY_STATUSES.has(item.status))
        .map(([id, item]) => [id, item.page]);
      retryPlantJobs = remaining.length ? remaining : undefined;
      heading = renderPlant(targets, current);
    } catch (error) {
      if (!current()) return;
      historyBlocked = accessChanged(error);
      if (historyBlocked) plantResults.clear();
      retryPlantJobs = historyBlocked ? undefined : jobs;
      const label = historyBlocked
        ? l('Quyền hoặc phạm vi nhà máy đã đổi. Làm mới màn hình để kiểm tra lại.',
          'Plant access or scope changed. Refresh the workspace to check again.')
        : l('Chưa xác minh được phạm vi nhà máy. Hãy thử lại.',
          'Could not verify the plant scope. Try again.');
      const failure = p(label,'bad');
      failure.setAttribute('role','alert');
      output.replaceChildren(failure);
    } finally {
      plantBusy = false;
      if (!current() && request === generation && inWorkspace()) return invalidateHistory();
      sync();
      if (current() && (readFocused || moveFocus) && document.activeElement === document.body) {
        (moveFocus && heading ? heading : read.disabled ? output : read).focus({preventScroll:true});
      }
    }
  }

  function updateGroup(preferredGroup = '') {
    const options = (plantDevices.get(plant.value) || []).map(({label}, index) => {
      const option = e('option', label);
      option.value = String(index);
      return option;
    });
    group.replaceChildren(...options);
    if (options.some(option => option.value === preferredGroup)) group.value = preferredGroup;
    groupField.hidden = mode !== 'plant' || options.length <= 1;
    noEquipment.hidden = mode !== 'plant' || !plant.value || options.length > 0;
  }

  function setMode(value) {
    if (value === mode || plantBusy || pending) return;
    let preferredGroup = group.value;
    const selected = catalogue.find(row => row.device.id === equipment.value);
    if (mode === 'plant' && value === 'device' && plant.value && selected?.device.site_id !== plant.value) {
      const entries = groupDevices();
      equipment.value = entries.length === 1 ? entries[0].device.id : '';
    }
    if (mode === 'device' && value === 'plant' && selected) {
      const site = selected.device.site_id;
      if (sites.some(item => item.id === site)) {
        if (plant.value !== site) preferredGroup = '';
        plant.value = site;
        const index = plantDevices.get(site)?.findIndex(batch => batch.entries.includes(selected));
        if (index >= 0) preferredGroup = String(index);
      }
    }
    mode = value;
    const scopeField = mode === 'device' ? (fixedDevice ? null : equipmentField) : openingSite ? null : plantField;
    scopeSlot.replaceChildren(...(scopeField ? [scopeField] : []));
    scopeSlot.hidden = !scopeField;
    plantMode.setAttribute('aria-pressed', String(mode === 'plant'));
    deviceMode.setAttribute('aria-pressed', String(mode === 'device'));
    updateGroup(preferredGroup);
    resetCurrent();
    clear(true);
  }

  const read = action('', () => {
    if (showingCurrent()) return loadCurrent();
    if (mode === 'plant') return loadPlant(retryPlantJobs);
    return load(retryPage || 1);
  },'primary');
  const previous = action(l('Trang trước','Previous page'),()=>load(page-1));
  const next = action(l('Trang sau','Next page'),()=>load(page+1));
  const pageInfo = e('span', '', 'small muted vendor-alarm-page-info');
  pageInfo.tabIndex = -1;
  pageInfo.setAttribute('role','status');
  const pagination = div('vendor-alarm-pagination row-wrap', pageInfo, previous, next);
  const plantMode = action(l('Theo nhà máy','By plant'),()=>setMode('plant'));
  const deviceMode = action(l('Theo thiết bị','By equipment'),()=>setMode('device'));
  const modes = div('segmented-controls row-wrap', plantMode, deviceMode);
  modes.setAttribute('role','group');
  modes.setAttribute('aria-label',l('Phạm vi cảnh báo hãng','Vendor alarm scope'));
  const currentMode = action(l('Hiện hành','Current'), () => { preferCurrent = true; sync(); });
  const historyMode = action(l('Lịch sử','History'), () => { preferCurrent = false; sync(); });
  const viewModes = div('segmented-controls row-wrap vendor-alarm-views', currentMode, historyMode);
  viewModes.setAttribute('role','group');
  viewModes.setAttribute('aria-label',l('Loại dữ liệu cảnh báo','Alarm view'));
  const noEquipment = p(l('Chưa có biến tần trong danh mục của nhà máy này.',
    'This plant has no inverters in the inventory.'),'empty-state');
  const plantHint = p(l('Mỗi lượt mở một trang cho tối đa 4 biến tần. Chọn nhóm khác để xem tiếp.',
    'Each read opens one page for up to 4 inverters. Choose another group to continue.'), 'field-help');
  const ranges = div('row-wrap alarm-date-ranges');
  ranges.setAttribute('role', 'group');
  ranges.setAttribute('aria-label', l('Khoảng ngày nhanh','Quick date ranges'));
  const updateRanges = () => [...ranges.children].forEach((button,index) => {
    button.setAttribute('aria-pressed', String(to.value === end.toISOString().slice(0,10) &&
      from.value === startOfRange([2,7,30][index])));
  });
  const rangeLabel = days => l(number(days,0) + ' ngày qua', 'Last ' + number(days,0) + ' days');
  for (const days of [2,7,30]) {
    ranges.append(action(rangeLabel(days), () => {
      from.value = startOfRange(days); to.value = end.toISOString().slice(0,10);
      updateRanges(); clear();
    }));
  }
  equipment.onchange = () => { resetCurrent(); clear(true); };
  status.onchange = () => { occurrenceStatus = status.value; clear(); };
  dateBasis.onchange = () => {
    status.value = dateBasis.value === 'recovery' ? 'recovered' : occurrenceStatus;
    clear();
  };
  plant.onchange = () => { updateGroup(); resetCurrent(); clear(true); };
  group.onchange = () => { resetCurrent(); clear(true); };
  from.onchange = to.onchange = () => { updateRanges(); clear(); };
  updateRanges();
  const advanced = e('details','','reading-details vendor-alarm-advanced');
  advanced.append(e('summary',l('Tùy chọn ngày','Date options')), dateFields);
  const historyQuery = div('vendor-alarm-query',
    div('vendor-alarm-quick-query', ranges, statusField),
    div('row-wrap vendor-alarm-date-context', rangeSummary, advanced),
    rangeStatus, transitionHint, plantHint);
  const switches = div('vendor-alarm-switches', initialDeviceId ? null : modes, viewModes);
  const target = div('vendor-alarm-target', scopeSlot, groupField, noEquipment);
  const readControls = div('vendor-alarm-read-controls', historyQuery,
    div('vendor-alarm-toolbar row-wrap', read, currentIdentity));
  output.tabIndex = -1;
  root.append(switches, target, readControls, currentBox, output, pagination);
  setMode(initialDeviceId ? 'device' : 'plant');
  return root;
}
