import { dispatchPlanCard } from "./dispatch-plan.js";
import { date, l, t } from "./i18n.js";
import { scheduleTimeline } from "./schedule-timeline.js";
import { scheduleWeekGrid } from './schedule-week-grid.js';

// One schedule record feeds the editor, compiler, rollout and command journal.
export async function renderScheduleMainWorkspace(ui) {
  const {state, e, div, p, btn, card, table, go, scheduleForm, operator, api, showDialog, select, field} = ui;
  const root=div("stack schedule-workspace-root");
  const primary=operator() ? div('form-actions schedule-primary-actions',
    btn(l("+ Tạo lịch nháp", "+ Create draft"),()=>scheduleForm(),"primary")) : null;
  const shortcuts=div('form-actions schedule-secondary-actions',
    btn(l("Biểu giá điện", "Electricity tariffs"),()=>go("reports","","tariff")),
    btn(l("Kiểm tra lịch theo thiết bị", "Compile for equipment"),()=>go("operations","","schedule-plans")),
    btn(l("Triển khai đã kiểm tra", "Reviewed rollouts"),()=>go("operations","","rollouts")));
  root.append(div('schedule-toolbar',...(primary ? [primary] : []),shortcuts));
  const guidance=e('details','','workspace-disclosure schedule-guidance-details');
  guidance.append(e('summary',l('Trước khi triển khai','Before deployment')),
    div('workspace-disclosure-body schedule-guidance-body',
      p(l('Mỗi thiết bị cần kiểm tra múi giờ, số khung giờ và khả năng thực hiện trước khi triển khai.',
        'Each device requires timezone, slot-limit and capability checks before deployment.')),
      p(l('Dấu — là khung giờ chưa thiết lập, không phải chế độ nghỉ.',
        'A dash means an unconfigured interval, not idle mode.'))));
  root.append(div('schedule-guidance',p(l('Lịch nháp · chưa gửi đến thiết bị.',
    'Draft schedules · not sent to equipment.'),'schedule-draft-status'),guidance));
  const rows=(state.ops.schedule||[]).filter(r=>!state.site||r.site_id===state.site);
  const dayNames=[l("Thứ 2","Monday"),l("Thứ 3","Tuesday"),l("Thứ 4","Wednesday"),l("Thứ 5","Thursday"),l("Thứ 6","Friday"),l("Thứ 7","Saturday"),l("Chủ nhật","Sunday")];
  if(!rows.length) root.append(card(l('Lịch sạc/xả pin theo tuần','Weekly battery schedule'),
    p(operator() ? l('Chưa có lịch. Chọn ô để tạo lịch nháp.','No saved schedule. Select a cell to create a draft.') :
      l('Chưa có lịch được lưu.','No saved schedule.'),'field-help schedule-empty-copy'),
    scheduleWeekGrid(ui,[],dayNames,operator()?context=>scheduleForm(null,context):null)));
  if (rows.length) {
    const selected = select(rows.map(row => [
      row.id, state.site ? row.name : row.name + ' · ' + ui.siteName(row.site_id),
    ]), state.scheduleViewId);
    const calendar = div('schedule-selected-calendar');
    function showSchedule() {
      const row = rows.find(record => record.id === selected.value);
      if (!row) return;
      state.scheduleViewId = row.id;
      const compile = () => {
        state.site = row.site_id;
        state.scheduleCompileId = row.id;
        return go('operations', '', 'schedule-plans');
      };
      const actions = div('form-actions schedule-record-actions',
        operator() ? btn(l('Chỉnh sửa bản nháp', 'Edit draft'), () => scheduleForm(row), 'primary') : null,
        btn(l('Biên dịch lịch này', 'Compile this schedule'), compile, 'secondary'));
      const revisions = btn(l('Xem phiên bản', 'Versions'), async () => {
        const versions = await api('/schedules/' + encodeURIComponent(row.id) + '/versions');
        showDialog(row.name, table([l('Phiên bản', 'Revision'), l('Số khung giờ', 'Slots'), t('status')],
          versions.map(item => [item.revision || 1, item.slots.length, t(item.state)])));
      });
      const timeline = btn(l('Lịch hôm nay', 'Today’s timeline'), async () => {
        const day = new Intl.DateTimeFormat('en-CA', {
          timeZone: row.timezone, year: 'numeric', month: '2-digit', day: '2-digit',
        }).format(new Date());
        const result = await api('/schedules/' + encodeURIComponent(row.id) + '/timeline?' + new URLSearchParams({day}));
        showDialog(row.name, table([l('Bắt đầu', 'Start'), l('Kết thúc', 'End'), l('Chế độ', 'Mode')],
          result.slots.map(slot => [date(slot.start_at), date(slot.end_at), t(slot.mode)])));
      });
      const technical = e('details', '', 'schedule-detail');
      technical.append(e('summary', l('Xem timeline và danh sách khung giờ', 'View timeline and slot list')),
        div('row-wrap schedule-record-tools', timeline, revisions),
        scheduleTimeline(row.slots || [], dayNames),
        table([l('Ngày', 'Day'), l('Khung giờ', 'Time'), l('Chế độ', 'Mode'), l('Mức pin (%)', 'Battery level (%)'), 'kW'],
          (row.slots || []).map(slot => [dayNames[slot.day], slot.start + ' – ' + slot.end, t(slot.mode),
            slot.target_soc ?? '—', slot.power_kw ?? '—'])));
      calendar.replaceChildren(
        div('schedule-selection-heading', div('stack gap-none',
          e('h3', row.name), p([ui.siteName(row.site_id), row.timezone, t(row.state)].filter(Boolean).join(' · '), 'small muted')), actions),
        scheduleWeekGrid(ui, row.slots || [], dayNames, operator() ? context => scheduleForm(row, context) : null),
        div('schedule-legend', ...['hold', 'charge', 'self_use', 'discharge'].map(mode =>
          div('mode-' + mode, e('span', '', 'schedule-legend-dot'), e('span', t(mode))))),
        technical);
    }
    selected.onchange = showSchedule;
    showSchedule();
    const heading = l('Lịch đã lưu', 'Saved schedules');
    const panel = card(heading, rows.length > 1 ? div('schedule-select-bar', field(l('Lịch', 'Schedule'), selected)) : null, calendar);
    panel.classList.add('schedule-calendar-panel');
    root.append(panel);
  }

  const planning = e('details','','engineering-tools workspace-disclosure schedule-estimates');
  planning.append(e('summary'),div('workspace-disclosure-body schedule-estimates-body',dispatchPlanCard(ui)));
  planning.firstElementChild.append(e('span',l('Ước tính tiết kiệm','Estimate savings')),' · ',
    e('span',l('Chỉ tham khảo','Advisory only'),'muted schedule-estimates-caption'));
  root.append(planning);

  return root;
}
