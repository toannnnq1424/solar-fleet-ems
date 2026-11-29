import { l, t, date, number, language } from "./i18n.js";
import { metricTiles, countChart } from './ui-visuals.js';
import { equipmentCatalog } from './equipment-labels.js';
import { openSidePanel } from './side-panel.js';
import { vendorAlarmHistory } from './vendor-alarm-history.js';
import { icon } from './icons.js';
import { wideTable } from './wide-table.js';
import { openIncidentDraft } from './incident-draft.js';

export function createIncidentCenter(ui) {
  const { state, e, div, p, btn, badge, card, input, select, field, fact,
    notice, table, tabs, form, api, showDialog, closeDialog, operator,
    siteName, siteSelect, deviceDetail, go } = ui;
  const levels = () => [["critical", l("Nguy cấp", "Critical")], ["high", l("Cao", "High")],
    ["medium", l("Trung bình", "Medium")], ["low", l("Thấp", "Low")]];
  const statuses = () => [["open", l("Chưa tiếp nhận", "Open")], ["acknowledged", l("Đã tiếp nhận", "Acknowledged")],
    ["in_progress", l("Đang xử lý", "In progress")], ["resolved", l("Đã giải quyết", "Resolved")], ["closed", l("Đã đóng", "Closed")]];
  const categories = () => [["connectivity", l("Kết nối", "Connectivity")], ["inverter", l("Biến tần", "Inverter")],
    ["battery", l("Pin / BMS", "Battery / BMS")], ["meter", l("Đo lường", "Meter")],
    ["grid", l("Lưới điện", "Grid")], ["yield", l("Sản lượng", "Yield")], ["other", l("Khác", "Other")]];
  const textArea = (value = "", required = true, maxLength = 2000) => {
    const node = e("textarea"); node.value = value; node.rows = 3; node.required = required; node.maxLength = maxLength; return node;
  };
  const levelLabel = (value) => levels().find(([key]) => key === value)?.[1] || value;
  const stateLabel = (value) => statuses().find(([key]) => key === value)?.[1] || value;
  const scope = () => new URLSearchParams(state.site ? { site_id: state.site } : {});
  const technical = () => ["Administrator", "Installer", "Senior Engineer"].includes(state.me.user.role);
  const duration = (seconds) => seconds == null ? "—" : number(seconds / 60, 0) + l(" phút", " min");
  const disclosure = (label, className, ...children) => {
    const node = e('details', '', className);
    node.append(e('summary', label), ...children.filter(Boolean));
    return node;
  };
  const faultLabel = value => value === 'ACTIVE' ? l('Đang xảy ra', 'Active') :
    value === 'RECOVERED' ? l('Đã phục hồi', 'Recovered') : l('Chưa xác minh', 'Unconfirmed');
  const faultBadge = value => badge(faultLabel(value), value === 'ACTIVE' ? 'bad' : value === 'RECOVERED' ? 'good' : '');
  const severityBadge = value => badge(levelLabel(value), ['critical', 'high'].includes(value) ? 'bad' : value === 'medium' ? 'warn' : '');
  const alertTitle = row => {
    const presented = language === 'vi' ? row.display_title : row.display_title_en;
    if (presented) return presented;
    const title = String(row.title || '').trim();
    const identities = [row.id, row.device_id, row.alarm_code, row.fingerprint, row.namespace].filter(Boolean);
    return title && !identities.includes(title) && !(/^[\w.:-]+$/.test(title) && /[\d_]/.test(title)) ? title : l('Báo động thiết bị', 'Equipment alert');
  };

  async function center() {
    let offset = 0, selected = state.tab || "", current = null, activeTab = "overview", openRequest = 0, listRequest = 0, fault = '';
    let detailPanel = null, loadedOnce = false;
    const authority = () => JSON.stringify([state.me?.user?.id, state.me?.user?.role, state.me?.user?.site_ids]);
    const openingRoute = location.hash, openingSite = state.site, openingUser = authority();
    const inWorkspace = () => location.hash === openingRoute && state.site === openingSite && authority() === openingUser;
    const plants = state.fleet.sites.filter(plant => !state.site || plant.id === state.site);
    const plantFilter = select([['', l('Tất cả nhà máy', 'All plants')],
      ...plants.map(plant => [plant.id, [plant.name, plant.vendor].filter(Boolean).join(' · ')])], state.site);
    const vendorFilter = select([]);
    const updateVendors = () => {
      const siteId = state.site || plantFilter.value;
      const vendors = new Set();
      for (const plant of plants) {
        if ((!siteId || plant.id === siteId) && plant.vendor) vendors.add(plant.vendor);
      }
      for (const {device, vendor} of catalog.values()) {
        if ((!siteId || device.site_id === siteId) && vendor) vendors.add(vendor);
      }
      const next = select([['', l('Tất cả hãng', 'All vendors')],
        ...[...vendors].sort().map(vendor => [vendor, vendor])], vendorFilter.value);
      const selected = next.value;
      vendorFilter.replaceChildren(...next.children);
      vendorFilter.value = selected;
    };
    const search = input("search"), severity = select([["", l("Tất cả mức độ", "All severities")], ...levels()]),
      status = select([["", l("Tất cả trạng thái", "All statuses")], ...statuses()]),
      assignment = select([["", l("Mọi phân công", "All assignments")], ["unassigned", l("Chưa phân công", "Unassigned")], ["mine", l("Của tôi", "Assigned to me")]]),
      sla = select([["", l("Mọi SLA", "All SLAs")], ["breached", l("Đã quá hạn", "Breached")]]),
      list = div("incident-directory"), detail = div("stack"), actions = div("stack"),
      metrics = div("incident-metrics"), analytics = div("grid three"), charts=div('grid three'), pager = div("toolbar incident-pager"),
      stateTabs = div('incident-state-tabs'), from = input('date'), to = input('date'),
      appliedScope = div('row incident-applied-scope'), detailNotice = div('incident-link-status');
    appliedScope.setAttribute('role', 'status');
    detailNotice.setAttribute('role', 'status');
    const detailLayout = div('workbench-layout incident-detail-layout', detail, actions);
    const catalog = new Map(equipmentCatalog(state.fleet.devices, state.fleet.sites).map(entry => [entry.device.id, entry]));
    plantFilter.onchange = updateVendors;
    updateVendors();
    const equipment = row => {
      const entry = catalog.get(row.device_id);
      return entry?.device.site_id === row.site_id ? entry : null;
    };
    const equipmentCell = row => {
      const entry = equipment(row);
      return entry ? div('stack gap-xs incident-equipment', e('strong', entry.title),
        e('small', [entry.vendor, entry.serial].filter(Boolean).join(' · '), 'muted')) : e('span', l('Chưa gắn thiết bị', 'No equipment linked'), 'muted');
    };
    search.placeholder = l("Tên báo động, tên thiết bị hoặc SN", "Alert name, equipment name or SN");
    search.maxLength = 200;
    function draftFilters() {
      const query = scope();
      if (!state.site && plantFilter.value) query.set('site_id', plantFilter.value);
      if (vendorFilter.value) query.set('vendor', vendorFilter.value);
      if (search.value.trim()) query.set("q", search.value.trim());
      if (severity.value) query.set("severity", severity.value);
      if (status.value) query.set("status", status.value);
      if (assignment.value === "mine") query.set("assigned_to", state.me.user.id);
      if (assignment.value === "unassigned") query.set("unassigned", "true");
      if (sla.value) query.set("only_breached", "true");
      if (from.value) query.set('observed_from', from.value);
      if (to.value) query.set('observed_to', to.value);
      return query;
    }
    let appliedFilters = draftFilters();
    function filters() {
      const query = new URLSearchParams(appliedFilters);
      if (fault) query.set('equipment_state', fault);
      return query;
    }
    async function reload() {
      const request = ++listRequest;
      ++openRequest;
      const reopen = detailPanel?.open || !loadedOnce && !!selected;
      detailPanel?.close(); detailPanel = null;
      current = null;
      detail.replaceChildren(); actions.replaceChildren(); pager.replaceChildren();
      detailNotice.replaceChildren();
      stateTabs.replaceChildren(); metrics.replaceChildren(); charts.replaceChildren(); analytics.replaceChildren();
      list.replaceChildren(p(l("Đang tải…", "Loading…")));
      const query = filters(); query.set("offset", offset); query.set("limit", 20);
      let page, summary;
      try { [page, summary] = await Promise.all([api("/incidents?" + query), api("/incidents/summary?" + appliedFilters)]); }
      catch (error) {
        if (request !== listRequest || !inWorkspace()) return;
        const message = p(l('Không tải được cảnh báo. Hãy thử lọc lại.', 'Could not load alerts. Apply filters to retry.'), 'bad');
        message.setAttribute('role', 'alert'); list.replaceChildren(message);
        if (!loadedOnce && selected && ![401,403].includes(error.status)) {
          await open(selected);
          return;
        }
        throw error;
      }
      if (request !== listRequest || !inWorkspace()) return;
      if (offset > 0 && offset >= page.total) {
        offset = Math.max(0, Math.floor((page.total - 1) / 20) * 20);
        await reload(); return;
      }
      loadedOnce = true;
      const counts = summary.by_equipment_state || {};
      stateTabs.hidden = !(summary.total ?? page.total);
      stateTabs.replaceChildren(tabs([
        ['', `${l('Tất cả', 'All')} (${summary.total ?? page.total})`],
        ['ACTIVE', `${faultLabel('ACTIVE')} (${counts.ACTIVE ?? 0})`],
        ['RECOVERED', `${faultLabel('RECOVERED')} (${counts.RECOVERED ?? 0})`],
        ['UNKNOWN', `${faultLabel('UNKNOWN')} (${counts.UNKNOWN ?? 0})`],
      ], fault, async value => { fault = value; offset = 0; selected = ''; await reload(); }));
      metrics.replaceChildren(metricTiles(ui,[['alert',l('Cảnh báo đang mở','Open alerts'),summary.open,'','red'],
        ['alert',l('Nguy cấp','Critical'),summary.critical,'','solar'],
        ['settings',l('Đang xử lý','In progress'),summary.in_progress],
        ['check',l('Giải quyết hôm nay','Resolved today'),summary.resolved_today,'','green']]));
      charts.replaceChildren(
        card(l('Cảnh báo mới theo ngày','New alerts by day'),countChart((summary.trend||[]).map(r=>({label:r.date.slice(5),value:r.count})),l('Số cảnh báo mới theo ngày UTC','New alerts by UTC day'))),
        card(l('Mức độ cảnh báo đang mở','Open alert severity'),countChart(levels().map(([key,label])=>({label,value:summary.by_severity?.[key]??0})),l('Mức độ cảnh báo','Alert severity'),true)),
        card(l('Phân nhóm cảnh báo · 7 ngày','Alert categories · 7 days'),countChart(categories().map(([key,label])=>({label,value:summary.by_category?.[key]??0})),l('Nhóm cảnh báo','Alert categories'),true)));
      if (page.items.length) list.replaceChildren(wideTable(table([l('Tên báo động','Alert'),l('Tên thiết bị','Equipment'),l('Trạng thái lỗi','Fault state'),
        l('Mức báo động','Severity'),l('Thời gian xảy ra','Occurred at'),t('plants'),l('Xử lý','Response'),l('Thao tác','Action')],page.items.map((row) => {
        const button = btn(l('Xem chi tiết','View details'), async () => { selected = row.id; activeTab = "overview"; await open(row.id); }, 'link incident-open');
        button.setAttribute("aria-pressed", String(row.id === selected));
        button.dataset.recordId = row.id;
        return [e('strong', alertTitle(row), 'incident-alarm-title'), equipmentCell(row), faultBadge(row.equipment_state),
          severityBadge(row.severity), date(row.occurred_at || row.first_observed_at || row.created_at), siteName(row.site_id),
          div('stack gap-xs',badge(stateLabel(row.status)),row.assigned_to ? e('small',row.assigned_to,'muted') : null),button];
      })), l('Danh sách cảnh báo', 'Alert list'), {actions:true}));
      else {
        const filtered = fault || [...appliedFilters.keys()].some(key => key !== 'site_id') ||
          (!state.site && appliedFilters.has('site_id'));
        const empty = div('incident-empty', div('incident-empty-icon', icon('alert')),
          e('strong', filtered ? l('Không có cảnh báo phù hợp', 'No matching alerts') :
            l('Chưa ghi nhận cảnh báo', 'No alerts recorded')),
          p(filtered ? l('Đặt lại bộ lọc để xem các cảnh báo khác.', 'Reset the filters to see other alerts.') :
            l('Cảnh báo vận hành sẽ xuất hiện ở đây khi được ghi nhận.', 'Operational alerts will appear here when recorded.'), 'muted'),
          filtered ? btn(l('Xóa bộ lọc', 'Clear filters'), resetFilters) : null);
        empty.setAttribute('role', 'status');
        list.replaceChildren(empty);
      }
      if (page.total > 20) {
        pager.replaceChildren(btn(l("Trước", "Previous"), async () => { offset -= 20; await reload(); }),
          p(`${number(offset + 1, 0)}–${number(Math.min(offset + 20, page.total), 0)} / ${number(page.total, 0)}`),
          btn(l("Sau", "Next"), async () => { offset += 20; await reload(); }));
        pager.firstElementChild.disabled = offset === 0;
        pager.lastElementChild.disabled = offset + 20 >= page.total;
      }
      analytics.replaceChildren(card(l("Thời gian xử lý • 7 ngày", "Response times • 7 days"),
        fact(l("Phản hồi trung bình", "Mean response"), duration(summary.mean_response_seconds)),
        fact(l("Giải quyết trung bình", "Mean resolution"), duration(summary.mean_resolution_seconds)),
        p(l("Chỉ tính sự cố có mốc thời gian thực tế.", "Only incidents with recorded completion times are counted."))),
      card(l("Tuân thủ SLA", "SLA performance"),
        fact(l("Đúng hạn", "Met"), summary.sla_met_percent == null ? "—" : number(summary.sla_met_percent, 1) + "%"),
        fact(l("Mẫu hoàn thành", "Completed sample"), summary.sla_completed_sample),
        fact(l("Đang quá hạn", "Open breaches"), summary.sla_breached_open), p(l("Thời gian liên tục 24/7, UTC.", "Elapsed time, 24/7, UTC."))),
      card(l("Phân nhóm cảnh báo", "Alert categories"), ...categories().map(([key, label]) => fact(label, summary.by_category[key] || 0))));
      if (!reopen) selected = '';
      if (selected) await open(selected); else {
        detail.replaceChildren(); actions.replaceChildren();
      }
    }
    async function mutate(path, values) {
      await api(path, values);
      if (document.getElementById('dialog')?.open) closeDialog();
      await reload();
    }
    async function open(id) {
      const request=++openRequest;
      detailNotice.replaceChildren();
      detail.replaceChildren(card(l('Chi tiết cảnh báo','Alert details'),p(l('Đang tải…','Loading…'))));
      actions.replaceChildren();
      let loaded;
      try { loaded = await api(`/incidents/${encodeURIComponent(id)}/detail`); }
      catch (error) {
        if (request !== openRequest || !inWorkspace()) return;
        detail.replaceChildren();
        const unavailable = [401, 403, 404].includes(error.status);
        detailNotice.replaceChildren(p(unavailable
          ? l('Cảnh báo này không còn trong phạm vi xem.', 'This alert is unavailable in your scope.')
          : l('Không tải được chi tiết cảnh báo.', 'Could not load the alert details.'), 'small muted'),
          ...(unavailable ? [] : [btn(l('Thử lại', 'Retry'), () => open(id), 'secondary')]));
        return;
      }
      if (request !== openRequest || !inWorkspace()) return;
      if (loaded?.incident?.id !== id || (state.site && loaded.incident.site_id !== state.site)) {
        detail.replaceChildren();
        detailNotice.replaceChildren(p(l('Cảnh báo này không thuộc nhà máy đang xem.',
          'This alert is outside the selected plant.'), 'small muted'));
        return;
      }
      current = loaded;
      const row = current.incident;
      list.querySelectorAll(".incident-open").forEach((node) => {
        node.closest('tr').classList.toggle("row-selected", node.dataset.recordId === id);
        node.setAttribute("aria-pressed", String(node.dataset.recordId === id));
      });
      const content = div("stack");
      const draw = async (key) => {
        activeTab = key;
        const nav = tabs([["overview", l("Tổng quan", "Overview")], ["timeline", l("Lịch sử", "Timeline")],
          ["playbook", l("Hướng dẫn xử lý", "Playbook")], ["related", l("Liên quan", "Related")]], key, draw);
        if (key === "overview") content.replaceChildren(nav,
          card(l("Mô tả sự cố", "Incident description"), e('p', row.description || '—', 'incident-description-text'),
            fact(l("Lần đầu ghi nhận", "First recorded"), date(row.first_observed_at || row.created_at)),
            fact(l("Ghi nhận gần nhất", "Last observed"), date(row.last_observed_at)),
            fact(l("Nguyên nhân đã ghi nhận", "Recorded cause"), row.root_cause || l("Chưa xác định", "Not determined")),
            div("row", ...(row.tags || []).map((tag) => badge(tag))),
            disclosure(l('Thông tin nguồn', 'Source details'), 'incident-source-details',
              fact(l('Nguồn', 'Source'), row.source === 'ADAPTER_ALARM' ? l('Thiết bị', 'Device') : row.source === 'MANUAL' ? l('Ghi nhận thủ công', 'Manual report') : l('Chưa xác định', 'Unspecified')),
              fact(l('Mã báo động', 'Alarm code'), row.alarm_code || '—'),
              fact(l('Số lần xuất hiện', 'Occurrences'), row.occurrences ?? '—')),
            operator() ? btn(l("Phân loại / ghi nguyên nhân", "Triage / record cause"), () => triage(row, mutate)) : null),
          ...(operator() ? [noteForm(row, mutate)] : []));
        else if (key === "timeline") {
          const history = div("stack");
          const load = async (after = 0) => {
            const page = await api(`/incidents/${row.id}/history?after=${after}`);
            history.querySelector(".load-more")?.remove();
            history.append(...[...page.legacy_timeline, ...page.items].map((item) => div("timeline-item",
              div("row", badge(item.kind?.startsWith('alarm_') ? l('Cập nhật thiết bị', 'Device update') : item.kind ? l("Cập nhật xử lý", "Response update") : stateLabel(item.status)), e("strong", item.actor === 'adapter' ? l('Thiết bị', 'Device') : item.actor), e("small", date(item.at))), p(item.note))));
            if (page.next_cursor) history.append(btn(l("Xem tiếp", "Load more"), () => load(page.next_cursor), "load-more"));
          };
          await load();
          if (request !== openRequest || activeTab !== key) return;
          content.replaceChildren(nav, history);
        } else if (key === "playbook") content.replaceChildren(nav, playbookPanel(row, current.playbooks, mutate));
        else content.replaceChildren(nav,
          card(l("Thiết bị & kết nối", "Equipment & sources"),
            equipment(row) ? btn(l("Mở thiết bị", "Open equipment"), () => deviceDetail(row.device_id)) : p(l("Chưa gắn thiết bị.", "No equipment linked.")),
            table([l("Nguồn", "Source"), l("Trạng thái lỗi", "Fault state"), l("Thời gian nguồn", "Source time")], current.sources.map((s, index) => [l('Kết nối', 'Connection') + ' ' + (index + 1), faultBadge(s.active === true ? 'ACTIVE' : s.active === false ? 'RECOVERED' : 'UNKNOWN'), date(s.source_timestamp)]))),
          card(l("Công việc bảo trì liên quan", "Linked work orders"), table([t("name"), t("status"), l("Phụ trách", "Assignee")], current.work_orders.map((job) => [job.title, stateLabel(job.status), job.assigned_to || "—"])),
            btn(l("Mở quản lý bảo trì", "Open maintenance"), () => go("incidents", "", "jobs"))));
      };
      detail.replaceChildren(div('incident-case-context',
        div('stack gap-xs', equipmentCell(row), e('small', siteName(row.site_id), 'muted')),
        div('row-wrap incident-detail-status', severityBadge(row.severity), faultBadge(row.equipment_state))), content);
      actions.replaceChildren(actionPanel(row, current.assignees, mutate),
        disclosure(l("Thời hạn xử lý", "SLA deadlines"), 'incident-sla-details',
          fact(l("Tiếp nhận trước", "Respond by"), date(row.sla_status.response_due_at)),
          fact(l("Giải quyết trước", "Resolve by"), date(row.sla_status.resolution_due_at)),
          fact(l("Đã tiếp nhận", "Acknowledged"), date(row.acknowledged_at)),
          fact(l("Đã giải quyết", "Resolved"), date(row.resolved_at)),
          badge(row.sla_status.state === "BREACHED" ? l("Quá hạn", "Breached") : row.sla_status.state === "MET" ? l("Đúng hạn", "Met") : l("Đang theo dõi", "Tracking"), row.sla_status.state === "BREACHED" ? "bad" : row.sla_status.state === 'MET' ? "good" : ''),
          p(l("SLA được chụp tại thời điểm mở sự cố; thay chính sách không xóa lịch sử quá hạn.", "SLA targets are captured when an incident opens; policy changes do not erase breaches."))));
      await draw(activeTab);
      if (request !== openRequest || !inWorkspace()) return;
      const panel = openSidePanel(ui, alertTitle(row), detailLayout);
      detailPanel = panel;
      panel.addEventListener('close', () => {
        if (detailPanel !== panel) return;
        ++openRequest;
        detailPanel = null; current = null;
        detail.replaceChildren(); actions.replaceChildren();
      }, {once: true});
    }
    const apply = async () => {
      to.setCustomValidity(from.value && to.value && from.value > to.value ? l('Chọn ngày kết thúc sau ngày bắt đầu.', 'Choose an end date on or after the start date.') : '');
      if (!to.reportValidity()) return;
      appliedFilters = draftFilters();
      const plant = plants.find(row => row.id === appliedFilters.get('site_id'));
      const vendor = appliedFilters.get('vendor');
      appliedScope.replaceChildren(...[
        !state.site && plant ? [plant.name, plant.vendor].filter(Boolean).join(' · ') : '',
        vendor ? l('Hãng', 'Vendor') + ' · ' + vendor : '',
      ].filter(Boolean).map(value => badge(value, 'blue')));
      offset = 0; selected = ''; await reload();
    };
    async function resetFilters() {
      search.value = severity.value = status.value = assignment.value = sla.value = from.value = to.value = fault = '';
      plantFilter.value = state.site || '';
      vendorFilter.value = ''; updateVendors();
      to.setCustomValidity('');
      await apply();
    }
    from.onchange = to.onchange = () => to.setCustomValidity('');
    search.onkeydown = event => {
      if (event.key === 'Enter') {
        event.preventDefault();
        filterButton.click();
      }
    };
    const filterButton = btn(l("Lọc cảnh báo", "Apply filters"), apply, 'primary');
    const vendorAlarms = btn(l('Cảnh báo từ hãng', 'Vendor alarms'), () => {
      const panel = openSidePanel(ui, l('Cảnh báo từ hãng', 'Vendor alarms'), vendorAlarmHistory(ui));
      panel.classList.add('vendor-alarm-panel');
    }, 'secondary incident-vendor-action');
    const toolbar = div('toolbar incident-toolbar incident-results-toolbar',
      operator() ? btn(l("+ Tạo cảnh báo", "+ Create alert"), () => createManual(reload), "primary") : null,
      btn(l("Xuất CSV", "Export CSV"), () => ui.download("/incidents/export?" + filters(), "solar-fleet-incidents.csv")),
      vendorAlarms);
    const filterPanel = div('incident-filter-panel',
        div('filter-strip incident-filters', field(l('Tìm kiếm', 'Search'), search), field(l('Mức độ', 'Severity'), severity),
          field(t('status'), status)),
        disclosure(l('Thêm bộ lọc', 'More filters'), 'incident-period reading-details', div('form-grid',
          !state.site ? field(l('Nhà máy', 'Plant'), plantFilter) : null,
          field(l('Hãng', 'Vendor'), vendorFilter),
          field(l('Phân công', 'Assignment'), assignment), field('SLA', sla),
          field(l('Từ ngày (UTC)', 'From date (UTC)'), from), field(l('Đến ngày (UTC)', 'To date (UTC)'), to))),
        div('incident-filter-actions', filterButton, btn(l('Đặt lại', 'Reset filters'), resetFilters)),
        appliedScope);
    filterPanel.setAttribute('role', 'search');
    filterPanel.setAttribute('aria-label', l('Lọc cảnh báo', 'Filter alerts'));
    const results = card(l("Danh sách cảnh báo", "Alert list"), toolbar, filterPanel, stateTabs, detailNotice, list, pager);
    results.classList.add('workspace-list', 'incident-results');
    results.setAttribute('role', 'region');
    results.setAttribute('aria-label', l('Cảnh báo trong SolarOne', 'Alerts in SolarOne'));
    const root = div("stack incident-workspace-root", results,
      disclosure(l('Thống kê & SLA', 'Analytics & SLA'), 'incident-charts incident-analysis', metrics, charts, analytics));
    await reload(); return root;
  }

  function actionPanel(row, people, mutate) {
    const who = select([["", l("Chưa phân công", "Unassigned")], ...people.map((person) => [person.id, person.id])], row.assigned_to);
    const permitted = {open:["open","acknowledged","in_progress"], acknowledged:["acknowledged","in_progress","resolved"],
      in_progress:["in_progress","resolved"], resolved:["resolved","closed","open"], closed:["closed","open"]};
    const status = select(statuses().filter(([key]) => permitted[row.status].includes(key) &&
      !(row.source === 'ADAPTER_ALARM' && row.equipment_state !== 'RECOVERED' && ['resolved', 'closed'].includes(key))), row.status), note = textArea();
    if (!operator()) return card(l("Phân công & xử lý", "Assignment & response"), fact(l("Phụ trách", "Assignee"), row.assigned_to || "—"));
    const f = form(() => mutate(`/incidents/${row.id}/transition`, {revision: row.revision, status: status.value, assigned_to: who.value, note: note.value}), l("Lưu xử lý", "Save response"));
    f.finish(field(l("Người phụ trách", "Assignee"), who), field(l("Trạng thái xử lý", "Workflow status"), status), field(l("Nội dung xử lý", "Response note"), note));
    return card(l("Phân công & xử lý", "Assignment & response"), f,
      row.source === 'ADAPTER_ALARM' && row.equipment_state !== 'RECOVERED' ? p(l('Chờ thiết bị xác nhận phục hồi.', 'Awaiting device recovery.'), 'muted incident-recovery-note') : null,
      btn(l("Tạo phiếu bảo trì", "Create work order"), () => workOrder(row, people, mutate)));
  }
  function noteForm(row, mutate) {
    const text = textArea("", true, 4000), f = form(() => mutate(`/incidents/${row.id}/notes`, {revision: row.revision, text: text.value}), l("Thêm ghi chú", "Add note"));
    f.finish(field(l("Ghi chú điều tra", "Investigation note"), text));
    return card(l("Ghi chú", "Notes"), f);
  }
  function triage(row, mutate) {
    const severity = select(levels(), row.severity), category = select(categories(), row.category || "other"),
      cause = textArea(row.root_cause || "", false), tags = input("text", (row.tags || []).join(", ")), note = textArea();
    const f = form(() => mutate(`/incidents/${row.id}/triage`, {revision: row.revision, severity: severity.value, category: category.value,
      root_cause: cause.value, tags: tags.value.split(",").map((s) => s.trim()).filter(Boolean), note: note.value}));
    f.finish(field(l("Mức độ", "Severity"), severity), field(l("Nhóm", "Category"), category),
      field(l("Nguyên nhân có bằng chứng", "Evidence-based cause"), cause), field(l("Thẻ (phân cách dấu phẩy)", "Tags (comma separated)"), tags), field(l("Lý do cập nhật", "Reason for change"), note));
    showDialog(l("Phân loại sự cố", "Triage incident"), f);
  }
  function workOrder(row, people, mutate) {
    const title = input("text", alertTitle(row), true), instructions = textArea(row.description, true, 4000), due = input("date"),
      assigned = select([["", l("Chưa phân công", "Unassigned")], ...people.map((u) => [u.id, u.id])], row.assigned_to);
    const f = form(() => mutate(`/incidents/${row.id}/work-order`, {revision: row.revision, title: title.value, instructions: instructions.value,
      assigned_to: assigned.value, due_date: due.value || null}));
    f.finish(field(t("name"), title), field(l("Hướng dẫn công việc", "Work instructions"), instructions), field(l("Phụ trách", "Assignee"), assigned), field(l("Ngày đến hạn", "Due date"), due));
    showDialog(l("Tạo phiếu bảo trì", "Create work order"), f);
  }
  function createManual(reload) {
    openIncidentDraft(ui, {onSaved:reload});
  }
  function playbookPanel(row, books, mutate) {
    const root = div("stack");
    if (operator()) {
      const selected = select(books.map((b) => [b.id, `${b.name} · v${b.revision}`]));
      const use = btn(l("Áp dụng hướng dẫn", "Attach playbook"), () => mutate(`/incidents/${row.id}/playbook`, {revision: row.revision, playbook_id: selected.value}));
      use.disabled = !books.length || ["resolved", "closed"].includes(row.status);
      root.append(div("toolbar", field(l("Chọn hướng dẫn", "Select playbook"), selected), use));
    }
    if (!row.playbook) { root.append(p(l("Chưa có hướng dẫn được gắn. Kỹ thuật viên có thể tạo tại tab Hướng dẫn xử lý.", "No playbook attached. A technician can create one in the Playbooks tab."))); return root; }
    root.append(p(`${row.playbook.name} · v${row.playbook.revision}`));
    for (const step of row.playbook.steps) {
      const result = row.playbook_results?.[step.id], outcome = select([["pending", l("Chưa thực hiện", "Pending")], ["pass", l("Đạt", "Pass")], ["fail", l("Không đạt", "Fail")], ["not_applicable", l("Không áp dụng", "Not applicable")]], result?.outcome || "pending"),
        note = textArea(result?.note || "", false);
      const panel = card(language === "vi" ? step.instruction_vi : step.instruction_en,
        fact(l("Kết quả đã ghi", "Recorded outcome"), result?.outcome || "—"));
      if (operator() && !["resolved", "closed"].includes(row.status)) {
        const f = form(() => mutate(`/incidents/${row.id}/check`, {revision: row.revision, step_id: step.id, outcome: outcome.value, note: note.value}));
        f.finish(field(l("Kết quả", "Outcome"), outcome), field(l("Bằng chứng / lý do", "Evidence / reason"), note)); panel.append(f);
      }
      root.append(panel);
    }
    return root;
  }

  async function policies() {
    if (!state.site) return card(l("Chính sách SLA", "SLA policies"), p(l("Chọn nhà máy ở thanh trên để cấu hình.", "Select a plant in the top bar to configure its policy.")));
    const policy = await api("/incident-policies/" + encodeURIComponent(state.site)), name = input("text", policy.name, true), fields = {};
    const f = form(async () => {
      const targets = Object.fromEntries(Object.entries(fields).map(([key, value]) => [key, {response_minutes: Number(value.response.value), resolution_minutes: Number(value.resolution.value)}]));
      await api("/incident-policies", {site_id: state.site, revision: policy.revision, name: name.value, targets, escalation_roles: policy.escalation_roles});
      await ui.refresh();
    });
    f.append(field(t("name"), name));
    const grid=div('sla-grid');f.append(grid);
    for (const [key, label] of levels()) {
      const target = policy.targets[key], response = input("number", target.response_minutes, true), resolution = input("number", target.resolution_minutes, true);
      response.min = resolution.min = 1; response.max = 43200; resolution.max = 129600;
      fields[key] = {response, resolution}; grid.append(card(label, div("form-grid", field(l("Tiếp nhận trong (phút)", "Respond within (min)"), response), field(l("Giải quyết trong (phút)", "Resolve within (min)"), resolution))));
    }
    if (technical()) f.finish(); else f.querySelectorAll("input").forEach((node) => node.disabled = true);
    return card(l("Mục tiêu SLA theo mức độ", "SLA targets by severity"), notice("Áp dụng cho sự cố mở mới. Thông báo quá hạn ở trong ứng dụng; chưa gửi email/SMS.", "Applies to new incidents. Escalations are in-app; email/SMS is not sent."), f);
  }
  async function books() {
    const rows = await api("/incident-playbooks?" + scope());
    return card(l("Hướng dẫn xử lý", "Playbooks"), technical() ? btn(l("+ Tạo hướng dẫn", "+ Create playbook"), () => editBook(), "primary") : null,
      table([t("name"), t("plants"), l("Phiên bản", "Revision"), l("Số bước", "Steps"), t("status"), ""], rows.map((r) => [r.name, siteName(r.site_id), r.revision, r.steps.length,
        r.enabled ? l("Đang dùng", "Enabled") : l("Tạm ngừng", "Disabled"), technical() ? btn(l("Chỉnh sửa", "Edit"), () => editBook(r)) : "—"])));
  }
  function editBook(row) {
    let steps = [];
    const site = siteSelect(row?.site_id || state.site), name = input("text", row?.name || "", true), description = textArea(row?.description || "", false),
      category = select(categories(), row?.category || "other"), enabled = select([["yes", l("Đang dùng", "Enabled")], ["no", l("Tạm ngừng", "Disabled")]], row?.enabled === false ? "no" : "yes"), list = div("stack");
    if (row) site.disabled = true;
    function addStep(value = {}) {
      const vi = textArea(value.instruction_vi || ""), en = textArea(value.instruction_en || ""), proof = input("checkbox"); proof.checked = value.requires_evidence !== false;
      const item = {id: value.id || crypto.randomUUID().replaceAll("-", ""), vi, en, proof};
      const panel = card(l("Bước xử lý", "Investigation step"), field("Tiếng Việt", vi), field("English", en), field(l("Yêu cầu ghi bằng chứng", "Require evidence note"), proof),
        btn(l("Bỏ bước", "Remove step"), () => { steps = steps.filter((s) => s !== item); panel.remove(); }));
      steps.push(item); list.append(panel);
    }
    (row?.steps || [{}]).forEach(addStep);
    const f = form(async () => {
      await api("/incident-playbooks" + (row ? "/" + row.id : ""), {site_id: site.value, revision: row?.revision || 0,
        name: name.value, description: description.value, category: category.value, enabled: enabled.value === "yes", alarm_codes: row?.alarm_codes || [],
        steps: steps.map((s) => ({id: s.id, instruction_vi: s.vi.value, instruction_en: s.en.value, requires_evidence: s.proof.checked}))});
      closeDialog(); await ui.refresh();
    });
    f.finish(field(t("plants"), site), field(t("name"), name), field(l("Mô tả", "Description"), description), field(l("Nhóm", "Category"), category), field(t("status"), enabled), list,
      btn(l("+ Thêm bước", "+ Add step"), () => { if (steps.length < 30) addStep(); }),
      notice("Hướng dẫn chỉ ghi kết quả người xử lý. Không tự gửi lệnh hoặc xác nhận an toàn điện.", "Playbooks record operator findings. They do not send device commands or certify electrical safety."));
    showDialog(l("Soạn hướng dẫn xử lý", "Edit playbook"), f);
  }
  return {center, policies, books};
}
