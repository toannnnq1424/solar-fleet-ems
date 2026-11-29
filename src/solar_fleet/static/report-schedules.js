import { l, date } from './i18n.js';
import { icon } from './icons.js';

const path = '/reports/report-schedules';

export function isScheduledPeriod(state) {
  return state.page === 'reports' && state.section === 'station-report' && state.tab?.startsWith('review-');
}

export const reportSummaryOptions = () => [
  ['total', l('Tổng theo kỳ', 'Period total')],
  ['average', l('Trung bình ngày có số liệu', 'Average of observed days')],
  ['off', l('Chỉ xem theo ngày', 'Daily readings only')],
];

export function reportPlantLabels(sites) {
  const labels = new Map(), counts = new Map();
  for (const site of sites) {
    const name = site.name || l('Nhà máy chưa đặt tên', 'Unnamed plant');
    const vendor = site.vendor || l('Hãng chưa xác định', 'Vendor unavailable');
    const base = name + ' · ' + vendor;
    labels.set(site.id, {name, vendor, base});
    counts.set(base, (counts.get(base) || 0) + 1);
  }
  for (const [id, entry] of labels) {
    entry.detail = counts.get(entry.base) > 1 ? entry.vendor + ' · ' + l('Mã nhà máy ', 'Plant ID ') + id : entry.vendor;
    entry.label = entry.name + ' · ' + entry.detail;
  }
  return labels;
}

export function schedulePeriodLabel(period) {
  return [period.start, period.end].map(scheduleDateLabel).join(' – ');
}

export const scheduleDateLabel = day => new Intl.DateTimeFormat(undefined,
  {dateStyle:'medium', timeZone:'UTC'}).format(new Date(day + 'T00:00:00Z'));

export function schedulePlantList(ui, ids, labels) {
  const list = ui.e('ul', '', 'report-schedule-plants');
  list.setAttribute('role', 'list');
  for (const id of ids) {
    const plant = labels.get(id);
    if (plant) list.append(ui.e('li', plant.label));
  }
  return list;
}

export function openScheduledPeriod(ui, schedule) {
  return ui.go('reports','review-' + schedule.id + '-' + schedule.period.start,'station-report');
}

export async function reportScheduleForPeriod(ui, id, start) {
  const schedule = await ui.api(path + '/' + encodeURIComponent(id));
  const plants = new Set(ui.state.fleet.sites.map(site => site.id));
  return schedule.period.start === start && schedule.site_ids.every(id => plants.has(id)) ? schedule : null;
}

export function recordScheduleReview(ui, schedule) {
  return ui.api(path + '/' + encodeURIComponent(schedule.id) + '/review',
    {revision:schedule.revision, period_start:schedule.period.start});
}

export async function reportSchedules(ui) {
  const {e, div, p, btn, api, field, select, input, badge, state, form, showDialog, closeDialog} = ui;
  const sites = state.fleet.sites;
  const bySite = reportPlantLabels(sites);
  const root = div('stack report-schedules');
  const status = p('', 'small muted');
  status.setAttribute('role', 'status');
  const list = div('report-schedule-list');
  const create = btn(l('Tạo lịch báo cáo', 'Create report schedule'), () => editForm(), 'primary');
  create.disabled = sites.length < 2;
  root.append(div('report-schedule-heading',
    div('stack-tight', e('h2', l('Lịch báo cáo nội bộ', 'Internal report schedules')),
      p(l('Mở kỳ tuần hoặc tháng đã khép của các nhà máy trong lịch.',
        'Open a closed weekly or monthly period for the plants in each schedule.'))), create), status, list);

  function editForm(schedule) {
    const name = input('text', schedule?.name || '');
    name.required = true; name.maxLength = 100;
    const timezone = input('text', schedule?.timezone || Intl.DateTimeFormat().resolvedOptions().timeZone || 'UTC');
    timezone.required = true; timezone.maxLength = 80;
    const interval = select([['week', l('Hàng tuần','Weekly')], ['month', l('Hàng tháng','Monthly')]], schedule?.interval);
    const summary = select(reportSummaryOptions(), schedule?.summary || 'total');
    const siteChoices = e('fieldset', '', 'report-schedule-site-options');
    siteChoices.append(e('legend', l('Chọn từ 2 đến 4 nhà máy', 'Choose 2 to 4 plants')));
    const choices = sites.map(site => {
      const box = input('checkbox');
      box.checked = schedule?.site_ids.includes(site.id) || false;
      const label = e('label', '');
      label.append(box, e('span', bySite.get(site.id).label));
      siteChoices.append(label);
      return [site.id, box];
    });
    const newSchedule = form(async () => {
      const ids = choices.filter(([,box]) => box.checked).map(([id]) => id);
      if (ids.length < 2 || ids.length > 4) throw new Error(l('Chọn từ 2 đến 4 nhà máy.', 'Choose 2 to 4 plants.'));
      const plan = {name:name.value, timezone:timezone.value, interval:interval.value, site_ids:ids, summary:summary.value};
      if (schedule) await api(path + '/' + encodeURIComponent(schedule.id), {...plan,revision:schedule.revision});
      else await api(path, plan);
      closeDialog(); await refresh();
    });
    newSchedule.finish(field(l('Tên lịch báo cáo','Report schedule name'),name),
      div('report-schedule-form-fields',field(l('Lặp lại','Repeat'), interval),field(l('Múi giờ','Timezone'),timezone)),
      field(l('Cột tổng hợp','Summary column'),summary), siteChoices);
    showDialog(schedule ? l('Chỉnh sửa lịch báo cáo','Edit report schedule') : l('Tạo lịch báo cáo','Create report schedule'),newSchedule);
  }

  function confirmRemoval(schedule) {
    const confirmation = form(async () => {
      await api(path + '/' + encodeURIComponent(schedule.id), {revision:schedule.revision}, 'DELETE');
      closeDialog(); await refresh();
    }, l('Xóa lịch','Delete schedule'));
    confirmation.finish(p(schedule.name),
      p(l('Xóa lịch và trạng thái đã xem của lịch này.', 'Delete this schedule and its review status.')));
    showDialog(l('Xóa lịch báo cáo','Delete report schedule'), confirmation);
  }

  const step = async (schedule, action, values) => {
    try {
      await api(path + '/' + encodeURIComponent(schedule.id) + '/' + action,{revision:schedule.revision,...values});
      if (root.isConnected) await refresh();
    } catch (error) {
      if (!root.isConnected) return;
      if (error.status === 404 || error.status === 409) await refresh();
      status.textContent = error.message;
    }
  };
  let refreshRevision = 0;
  async function refresh() {
    const revision = ++refreshRevision;
    try {
      const result = await api(path);
      if (revision !== refreshRevision) return;
      const schedules = [...result.schedules].sort((a,b) => Number(b.due) - Number(a.due) ||
        a.name.localeCompare(b.name));
      list.replaceChildren(...schedules.map(schedule => {
        const title = e('h3', schedule.name);
        const frequency = schedule.interval === 'week' ? l('Hàng tuần','Weekly') : l('Hàng tháng','Monthly');
        const stateLabel = schedule.due ? l('Đến kỳ xem','Ready to review') : !schedule.enabled ?
          l('Đã tạm dừng','Paused') : l('Đã xem kỳ gần nhất','Latest period reviewed');
        const manage = e('details', '', 'report-schedule-manage');
        manage.append(e('summary', l('Quản lý lịch','Manage schedule')), div('report-schedule-actions',
          btn(schedule.enabled ? l('Tạm dừng','Pause') : l('Tiếp tục','Resume'),
            () => step(schedule,'enabled',{enabled:!schedule.enabled}), 'secondary'),
          btn(l('Chỉnh sửa','Edit'), () => editForm(schedule), 'secondary'),
          btn(l('Xóa lịch','Delete schedule'), () => confirmRemoval(schedule), 'secondary')));
        return div('card report-schedule-card', div('report-schedule-identity',icon('calendar'),
          div('stack-tight',title,e('small',frequency + ' · ' + schedule.timezone,'muted')),
          badge(stateLabel,schedule.due ? 'warn' : 'gray')),
          e('strong',schedulePeriodLabel(schedule.period)), schedulePlantList(ui,schedule.site_ids,bySite),
          schedule.last_reviewed_period === schedule.period.start && schedule.last_reviewed_at ?
            e('small',l('Đã ghi nhận lúc ','Reviewed at ') + date(schedule.last_reviewed_at),'muted') : null,
          div('report-schedule-actions',
            btn(l('Mở kỳ báo cáo','Open report period'), () => openScheduledPeriod(ui,schedule), 'primary')),
          manage);
      }));
      status.textContent = schedules.length ? '' : l('Chưa có lịch báo cáo trong tài khoản này.', 'This account has no report schedules.');
      if (sites.length < 2) status.textContent = l('Cần quyền xem ít nhất hai nhà máy để tạo lịch so sánh.',
        'Access to at least two plants is required to schedule a comparison.');
    } catch (error) {
      if (revision !== refreshRevision) return;
      list.replaceChildren();
      status.textContent = error.message;
      list.append(btn(l('Thử lại','Retry'),refresh));
    }
  }
  await refresh();
  return root;
}
