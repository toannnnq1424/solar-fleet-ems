import { l, t, date, number, errorText } from "./i18n.js";
import { energyFlowCard } from "./energy-flow.js";
import { deviceHistoryPanel } from "./device-history.js";
import { deviceLiveMonitor } from './device-live-monitor.js';
import { deviceVendorChart } from './device-vendor-chart.js';
import { metricTiles } from "./ui-visuals.js";
import { icon } from "./icons.js";
import { equipmentCatalog } from './equipment-labels.js';
import { vendorControlHistory } from './vendor-control-history.js';

// Display semantics are shared by list, drawer and timeline. An ACK or a
// legacy COMPLETED row is not evidence of a verified physical readback.
const journalState = status => {
  const labels = {
    VERIFIED: [l('Đã xác minh', 'Verified'), 'good'],
    COMPLETED: [l('Đã xử lý · chưa xác minh', 'Processed · not verified'), 'warn'],
    CREATED: [l('Đã tạo', 'Created'), 'muted'],
    VALIDATING: [l('Đang kiểm tra', 'Validating'), 'muted'],
    READY: [l('Sẵn sàng gửi', 'Ready to send'), 'muted'],
    SENDING: [l('Đang gửi', 'Sending'), 'muted'],
    ACCEPTED: [l('Đã tiếp nhận · chờ đọc lại', 'Accepted · awaiting readback'), 'warn'],
    WAITING_DEVICE: [l('Chờ thiết bị', 'Waiting for device'), 'warn'],
    NEED_READBACK: [l('Cần đọc lại', 'Readback required'), 'warn'],
    VERIFYING: [t('VERIFYING'), 'warn'],
    FAILED: [l('Thất bại', 'Failed'), 'bad'],
    CANCELLED: [l('Đã hủy', 'Cancelled'), 'muted'],
    ERROR: [l('Có lỗi', 'Error'), 'bad'],
    REJECTED: [l('Bị từ chối', 'Rejected'), 'bad'],
    TIMEOUT: [l('Hết thời gian · chưa rõ kết quả', 'Timed out · outcome unknown'), 'warn'],
  };
  return Object.hasOwn(labels, status) ? labels[status] : [l('Chưa xác định', 'Unknown'), 'muted'];
};
const commandLabel = cmd => l(cmd.command_name, cmd.command_name_en) || l('Điều khiển thiết bị', 'Device command');
// Only these exact terminal states prove that dispatch never happened. An
// error code, protocol reply or legacy completion alone cannot prove outcome.
const provenUnsent = cmd => (cmd.status === 'FAILED' && cmd.error === 'command_not_dispatched') ||
  (cmd.status === 'CANCELLED' && cmd.error === 'command_cancelled_before_dispatch');
const commandOutcome = cmd => {
  if (provenUnsent(cmd)) return cmd.status === 'CANCELLED'
    ? l('Đã hủy trước khi gửi.', 'Cancelled before dispatch.')
    : l('Chưa gửi tới hãng.', 'Not dispatched to vendor.');
  if (cmd.status === 'VERIFIED') return l('Đã xác minh bằng đọc lại.', 'Verified by readback.');
  if (cmd.status === 'TIMEOUT') return l('Chưa rõ kết quả · cần đối soát.', 'Outcome unknown · reconciliation required.');
  if (cmd.status === 'REJECTED') return l('Bị từ chối · chưa xác minh tại thiết bị.', 'Rejected · device outcome unverified.');
  if (cmd.status === 'VERIFYING') return l('Chờ cấu hình mới · chưa xác minh.', 'Awaiting fresh settings · not verified.');
  return l('Chưa xác minh kết quả tại thiết bị.', 'Device outcome unverified.');
};

export async function renderJournalMainWorkspace(ui) {
  const {
    state,
    e,
    div,
    p,
    btn,
    badge,
    card,
    raw,
    input,
    select,
    field,
    fact,
    notice,
    table,
    tabs,
    api,
    download,
    showDialog,
    closeDialog,
    refresh,
    render,
    admin,
    operator,
    go,
    siteName,
    sites,
    devices,
  } = ui;

  const container = div("stack journal-workspace-root");
  // Number/names come from the full authorized inventory, before local filters.
  // Presentation never merges aliases or substitutes the command's exact ID.
  const equipment = equipmentCatalog(state.fleet.devices, state.fleet.sites);
  const equipmentById = new Map(equipment.map(row => [row.device.id, row]));
  const equipmentName = command => equipmentById.get(command.device_id)?.label || command.device_name || '—';

  const summary = await api(state.site ? `/journal/summary?site_id=${encodeURIComponent(state.site)}` : '/journal/summary');

  // 4 Canonical Sub-tabs
  const subtabs = [
    ["control_journal", l("Lệnh", "Commands"), "report"],
    ["realtime", l("Thiết bị", "Equipment"), "activity"],
    ["audit_trail", l("Hoạt động", "Activity"), "shieldCheck"],
    ["sync_journal", l("Đồng bộ", "Sync"), "chart"],
  ];

  const currentTab = state.journalTab || "control_journal";

  const subnav = div("overview-subtabs");
  subtabs.forEach(([id, label, ic]) => {
    const b = e(
      "button",
      "",
      "overview-subtab-btn" + (currentTab === id ? " active" : "")
    );
    b.append(icon(ic), " ", label);
    b.setAttribute("aria-pressed",String(currentTab === id));
    b.onclick = () => {
      state.journalTab = id;
      render();
    };
    subnav.append(b);
  });
  container.append(subnav);

  // =========================================================================
  // SUB-TAB 1: CONTROL JOURNAL (Mockup #11)
  // =========================================================================
  if (currentTab === "control_journal") {
    // 5 Top KPI Cards
    const kpiRow = div(
      "journal-kpi-grid",
      div(
        "journal-kpi-card",
        div("kpi-header", icon("fileText"), e("span", l("Tổng số lệnh hôm nay", "Total Commands Today"))),
        div("kpi-value", `${summary.total_today}`),
        div("kpi-sub", summary.total_today > 0 ? l("Đang theo dõi","Tracking commands") : l("Chưa có lệnh","No commands yet"))
      ),
      div(
        "journal-kpi-card success-card",
        div("kpi-header", icon("checkCircle"), e("span", l("Đã xác minh", "Verified"))),
        div("kpi-value text-good", `${summary.success_count}`),
        div("kpi-sub text-good", summary.total_today ? number(summary.success_count / summary.total_today * 100)+l("% đã xác minh","% verified") : l("Chưa có lệnh hôm nay","No commands today"))
      ),
      div(
        "journal-kpi-card danger-card",
        div("kpi-header", icon("alertTriangle"), e("span", l("Lỗi / chưa rõ kết quả", "Failed / unknown"))),
        div("kpi-value text-bad", `${summary.failed_count}`),
        div("kpi-sub text-bad", summary.failed_count ? l("Xem kết quả từng lệnh","Review each command outcome") : l("Chưa ghi nhận lỗi hoặc hết thời gian","No failures or timeouts recorded"))
      ),
      div(
        "journal-kpi-card warn-card",
        div("kpi-header", icon("clock"), e("span", l("Đang xử lý", "In progress"))),
        div("kpi-value text-warn", `${summary.pending_count}`),
        div("kpi-sub text-warn", summary.pending_count ? l("Có lệnh đang chờ kết quả","Commands awaiting a result") : l("Không có lệnh đang chờ","No pending commands"))
      ),
      div(
        "journal-kpi-card info-card",
        div("kpi-header", icon("control"), e("span", l("Cần đọc lại", "Need Readback"))),
        div("kpi-value text-blue", `${summary.need_readback_count}`),
        div("kpi-sub text-blue", summary.need_readback_count ? l("Đối chiếu kết quả sau khi gửi","Post-command verification") : l("Không có lệnh chờ đọc lại","No commands awaiting readback"))
      )
    );
    container.append(kpiRow);

    // State for Filter Bar
    let filterStatus = state.journalFilterStatus || "ALL";
    let filterSite = state.site || "ALL";
    let filterDevice = "ALL";
    let searchQuery = "";
    let currentPage = 1;
    let selectedCommand = null;
    let drawerRequest = 0;
    let listRequest = 0;

    const filterCard = div("journal-filter-card");
    const topBar = div("journal-filter-top");

    const searchInput = e("input", "", "input-search");
    searchInput.placeholder = l("Tìm theo tên lệnh, thiết bị, mã lệnh, ghi chú…", "Search command, device, ID, notes…");

    const siteSel = e("select", "", "select-filter");
    siteSel.setAttribute('aria-label', l('Lọc nhật ký theo nhà máy', 'Journal plant filter'));
    if (!state.site) siteSel.append(new Option(l("Tất cả nhà máy", "All Plants"), "ALL"));
    (sites() || []).forEach((s) => {
      const opt = new Option(s.name, s.id);
      if (s.id === filterSite) opt.selected = true;
      siteSel.append(opt);
    });
    siteSel.onchange = () => {
      filterSite = siteSel.value;
      updateDeviceOptions();
      currentPage = 1;
      loadCommands();
    };

    const devSel = e("select", "", "select-filter");
    devSel.setAttribute('aria-label', l('Lọc nhật ký theo thiết bị', 'Journal device filter'));
    function updateDeviceOptions() {
      const rows = equipment.filter(row => (!state.site || row.device.site_id === state.site) &&
        (filterSite === 'ALL' || row.device.site_id === filterSite));
      if (!rows.some(row => row.device.id === filterDevice)) filterDevice = 'ALL';
      devSel.replaceChildren(new Option(l('Tất cả thiết bị', 'All Devices'), 'ALL'));
      const groups = new Map();
      rows.forEach(row => {
        const key = JSON.stringify([row.device.site_id, row.group]);
        if (!groups.has(key)) {
          const group = e('optgroup');
          group.label = filterSite === 'ALL' ? `${row.site} · ${row.groupLabel}` : row.groupLabel;
          groups.set(key, group);
          devSel.append(group);
        }
        groups.get(key).append(new Option(row.label, row.device.id));
      });
      devSel.value = filterDevice;
    }
    updateDeviceOptions();
    devSel.onchange = () => {
      filterDevice = devSel.value;
      currentPage = 1;
      loadCommands();
    };

    const statusSel = e("select", "", "select-filter");
    statusSel.append(
      new Option(l("Tất cả trạng thái", "All Statuses"), "ALL"),
      new Option(l("Đã xác minh", "Verified"), "VERIFIED"),
      new Option(l("Đã xử lý · chưa xác minh", "Processed · not verified"), "COMPLETED"),
      new Option(l("Chờ xác nhận", "Pending"), "WAITING_DEVICE"),
      new Option(l("Thất bại", "Failed"), "FAILED"),
      new Option(l('Đã hủy', 'Cancelled'), 'CANCELLED'),
      new Option(l('Hết thời gian · chưa rõ kết quả', 'Timed out · outcome unknown'), 'TIMEOUT')
    );
    statusSel.onchange = () => {
      filterStatus = statusSel.value;
      currentPage = 1;
      loadCommands();
    };

    const applyBtn = btn(l("Áp dụng", "Apply"), () => {
      searchQuery = searchInput.value.trim();
      currentPage = 1;
      loadCommands();
    }, "primary");

    searchInput.setAttribute('aria-label',l('Tìm lệnh','Find a command'));
    searchInput.onkeydown = event => {
      if (event.key === 'Enter' && !event.isComposing) { event.preventDefault(); applyBtn.click(); }
    };
    const clearBtn = btn(l("Xóa bộ lọc", "Clear Filters"), () => {
      searchInput.value = "";
      searchQuery = "";
      filterStatus = "ALL";
      filterSite = state.site || "ALL";
      filterDevice = "ALL";
      statusSel.value = "ALL";
      siteSel.value = filterSite;
      updateDeviceOptions();
      currentPage = 1;
      loadCommands();
    }, "secondary");

    const exportBtn = btn(l("Xuất dữ liệu CSV", "Export CSV"), async () => {
      try {
        const params = new URLSearchParams();
        if (filterSite !== 'ALL') params.set('site_id', filterSite);
        if (filterDevice !== 'ALL') params.set('device_id', filterDevice);
        if (filterStatus !== 'ALL') params.set('status', filterStatus);
        if (searchQuery) params.set('q', searchQuery);
        const url = `/api/journal/export?${params}`;
        const res = await fetch(url);
        if (!res.ok) throw new Error("export_failed");
        const blob = await res.blob();
        const a = document.createElement("a");
        const objectUrl = URL.createObjectURL(blob);
        a.href = objectUrl;
        a.download = "solar-fleet-commands.csv";
        a.click();
        setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
      } catch (err) {
        alert(l("Xuất dữ liệu thất bại.", "Failed to export data."));
      }
    }, "secondary");
    exportBtn.prepend(icon("fileSpreadsheet"));

    topBar.append(
      div("row-wrap", searchInput, siteSel, devSel, statusSel, applyBtn, clearBtn),
      exportBtn
    );
    filterCard.append(topBar);
    container.append(filterCard);

    // Two column layout: Left table (65%), Right detail drawer (35%)
    const contentLayout = div("journal-main-layout");
    const tablePane = div("journal-table-pane");
    const drawerPane = div("journal-drawer-pane");

    contentLayout.append(tablePane, drawerPane);
    container.append(contentLayout);

    async function loadCommands() {
      const request = ++listRequest;
      ++drawerRequest;
      selectedCommand = null;
      drawerPane.replaceChildren();
      drawerPane.hidden = true;
      contentLayout.className = 'stack';
      tablePane.replaceChildren(div("loading-spinner", l("Đang tải dữ liệu…", "Loading commands…")));
      try {
        let url = `/journal/commands?page=${currentPage}&limit=10`;
        if (filterSite !== "ALL") url += `&site_id=${encodeURIComponent(filterSite)}`;
        if (filterDevice !== "ALL") url += `&device_id=${encodeURIComponent(filterDevice)}`;
        if (filterStatus !== "ALL") url += `&status=${encodeURIComponent(filterStatus)}`;
        if (searchQuery) url += `&q=${encodeURIComponent(searchQuery)}`;

        const data = await api(url);
        if (request !== listRequest) return;
        renderTable(data);
      } catch (_err) {
        if (request !== listRequest) return;
        drawerPane.replaceChildren();
        tablePane.replaceChildren(p(l("Không thể tải nhật ký lệnh.", "Failed to load command journal.")));
      }
    }

    function renderTable(data) {
      const items = data.items || [];
      if (!items.some(item => item.id === selectedCommand?.id)) selectedCommand = null;
      contentLayout.className = items.length ? 'journal-main-layout' : 'stack';
      drawerPane.hidden = !items.length;

      const rows = items.map((item) => {
        const rowEl = e("tr", "", item.id === selectedCommand?.id ? "row-selected" : "");
        rowEl.onclick = () => {
          selectedCommand = item;
          renderDrawer(item);
          tablePane.querySelectorAll("tr").forEach((r) => r.classList.remove("row-selected"));
          rowEl.classList.add("row-selected");
        };

        const tdCheck = e("td");
        const chk = input("checkbox");
        tdCheck.append(chk);

        const tdTime = e("td", item.updated_at ? item.updated_at.replace("T", " ").slice(0, 19) : "—");
        const tdSite = e("td", item.site_name || "—");
        const tdDev = e("td", equipmentName(item));
        const tdCmd = e("td", e("b", commandLabel(item)));
        const tdOld = e("td", item.old_value ?? "—");
        const tdNew = e("td", e("b", item.new_value ?? "—"));
        const tdSource = e("td", badge(t(item.source) || "—", "blue"));

        const stBadge = badge(...journalState(item.raw_status));
        const tdSt = e("td", stBadge);

        const verBadge = badge(item.raw_status === 'VERIFIED' ? l('Đã xác minh', 'Verified') : l('Chưa xác minh', 'Not verified'), item.verification_level);
        const tdVer = e("td", verBadge);

        const tdOp = e("td", item.operator_id || "—");
        const tdNotes = e("td", e("span", (item.notes || "—").slice(0, 30) + "…", "small text-muted"));

        rowEl.append(tdCheck, tdTime, tdSite, tdDev, tdCmd, tdOld, tdNew, tdSource, tdSt, tdVer, tdOp, tdNotes);
        return rowEl;
      });

      const tbl = e("table", "", "table-custom journal-table");
      const thead = e("thead");
      const trHead = e("tr");
      [
        "",
        l("Thời gian", "Time"),
        l("Nhà máy", "Plant"),
        l("Thiết bị", "Device"),
        l("Tên lệnh", "Command"),
        l("Giá trị cũ", "Old Value"),
        l("Giá trị mới", "New Value"),
        l("Nguồn lệnh", "Source"),
        l("Trạng thái", "Status"),
        l("Xác minh", "Verification"),
        l("Người thao tác", "Operator"),
        l("Ghi chú", "Notes"),
      ].forEach((h) => trHead.append(e("th", h)));
      thead.append(trHead);

      const tbody = e("tbody");
      rows.forEach((r) => tbody.append(r));
      if (!rows.length) {
        const filtered = filterStatus !== 'ALL' || filterSite !== (state.site || 'ALL') || filterDevice !== 'ALL' || searchQuery;
        const empty=e('td',filtered
          ? l('Không có lệnh phù hợp. Đổi hoặc xóa bộ lọc để xem lại.', 'No matching commands. Change or clear the filters to try again.')
          : l('Chưa có lệnh trong phạm vi đang xem. Yêu cầu lệnh đã tạo sẽ được ghi nhận tại đây.', 'No commands recorded in this scope. Created command requests are recorded here.'),'table-empty');
        empty.colSpan=12;const row=e('tr');row.append(empty);tbody.append(row);
        drawerPane.replaceChildren();
      }
      tbl.append(thead, tbody);

      // Pagination bar
      const pagRow = div("journal-pagination-bar");
      const countLabel = e("span", `${l("Hiển thị", "Showing")} ${items.length} / ${data.total_items} ${l("bản ghi", "records")}`);
      const btnPrev = btn("‹ " + l("Trước", "Prev"), () => {
        if (currentPage > 1) {
          currentPage--;
          loadCommands();
        }
      }, currentPage === 1 ? "secondary disabled" : "secondary");

      const btnNext = btn(l("Sau", "Next") + " ›", () => {
        if (currentPage < data.total_pages) {
          currentPage++;
          loadCommands();
        }
      }, currentPage >= data.total_pages ? "secondary disabled" : "secondary");

      const pageIndicator = e("b", `${l("Trang", "Page")} ${data.current_page} / ${data.total_pages}`);
      btnPrev.disabled = currentPage <= 1;
      btnNext.disabled = currentPage >= data.total_pages;

      pagRow.append(countLabel, div("row", btnPrev, pageIndicator, btnNext));

      tablePane.replaceChildren(
        card(
          l("Lịch sử lệnh", "Command history"),
          div('table-scroll',tbl),
          pagRow
        )
      );

      if (!selectedCommand && items.length > 0) {
        selectedCommand = items[0];
        renderDrawer(items[0]);
      }
    }

    async function renderDrawer(item) {
      const request = ++drawerRequest;
      drawerPane.replaceChildren(div("loading-spinner", l("Đang tải chi tiết…", "Loading details…")));
      try {
        const detail = await api(`/journal/commands/${item.id}`);
        if (request !== drawerRequest || selectedCommand?.id !== item.id) return;
        drawDrawer(detail);
      } catch (_err) {
        if (request !== drawerRequest || selectedCommand?.id !== item.id) return;
        drawerPane.replaceChildren(p(l("Không thể tải chi tiết lệnh.", "Failed to load command detail.")));
      }
    }

    function drawDrawer(detail) {
      const cmd = detail.command || {};
      const stages = detail.stages || [];
      let drawerTab = "lifecycle"; // "info" or "lifecycle"

      const drawerRoot = div("journal-detail-card");

      const header = div("drawer-header");
      const titleRow = div(
        "journal-detail-heading",
        div(
          "row",
          icon("control"),
          div(
            "journal-command-heading",
            e("b", commandLabel(cmd), "drawer-title"),
            e("span", [equipmentName(cmd), cmd.vendor, cmd.site_name].filter(Boolean).join(' · '), "small text-muted")
          )
        ),
        badge(...journalState(cmd.status))
      );
      header.append(titleRow,
        p(commandOutcome(cmd), 'field-help journal-command-outcome'),
        div('facts journal-command-summary',
          fact(l('Nguồn gửi', 'Source'), t(cmd.source) || '—'),
          fact(l('Cập nhật nhật ký', 'Journal updated'), date(cmd.updated_at))));
      const trial = detail.trial;
      if (trial && ['forward', 'restore'].includes(trial.phase)) {
        const known = ['BASELINE_RECORDED', 'FORWARD_RECORDED', 'RESTORATION_RECORDED', 'UNKNOWN'].includes(trial.status);
        const baseline = known && trial.phases?.baseline?.acquired_read === true;
        const delivered = phase => phase?.protocol_receipt === true || phase?.cloud_confirmation === true;
        const changed = baseline && delivered(trial.phases?.forward) &&
          trial.phases?.forward?.independent_readback === true;
        const restored = changed && trial.status === 'RESTORATION_RECORDED' && trial.restoration_proven === true &&
          trial.phases?.restore?.explicit_restore === true && delivered(trial.phases?.restore) &&
          trial.phases?.restore?.independent_readback === true;
        const awaitingRestore = changed && trial.status === 'FORWARD_RECORDED';
        const steps = e('ol', '', 'journal-trial-steps');
        for (const [label, complete] of [
          [l('Đọc trước thử', 'Read baseline'), baseline],
          [l('Xác minh thay đổi', 'Verify change'), changed],
          [l('Xác minh khôi phục', 'Verify restoration'), restored],
        ]) {
          const step = e('li', '', 'journal-trial-step');
          step.dataset.complete = String(complete);
          step.append(icon(complete ? 'check' : 'circle'), e('span', label),
            e('small', complete ? l('Đã xác minh', 'Verified') : l('Chưa xác minh', 'Unverified')));
          steps.append(step);
        }
        header.append(div('stack journal-trial-outcome',
          div('row', e('b', l('Bài thử điều khiển', 'Control trial')),
            badge(restored ? l('Đã khôi phục', 'Restored') : awaitingRestore
              ? l('Chờ khôi phục', 'Awaiting restoration') : l('Chưa hoàn tất', 'Incomplete'), restored ? 'good' : 'warn')),
          steps,
          btn(l('Tải bằng chứng', 'Download evidence'), () => download(
            '/journal/commands/' + encodeURIComponent(cmd.id) + '/trial-evidence', 'commissioning-evidence.json'))));
      }
      // Keep interpretation and protocol evidence in the existing native
      // disclosure. Its open state remains browser-owned and keyboard operable.
      const technical = raw(l('Chi tiết kỹ thuật đã che thông tin nhạy cảm', 'Technical details · sensitive fields masked'), detail);
      technical.classList.add('workspace-disclosure', 'journal-command-details');
      const explanation = div('workspace-disclosure-body journal-command-explanation',
        p(l('Thời gian nhật ký ghi nhận cập nhật bản ghi lệnh. Thời điểm áp dụng tại thiết bị cần bằng chứng riêng.',
          'Journal time records updates to the command record. Device application time requires separate evidence.'), 'field-help'));
      const delivery = detail.delivery;
      if (Number.isSafeInteger(delivery?.protocol_confirmations) && delivery.protocol_confirmations > 0 &&
          Number.isSafeInteger(delivery.steps) && delivery.steps >= delivery.protocol_confirmations && delivery.steps <= 1000) {
        explanation.append(p(l(`Thiết bị đã phản hồi trực tiếp ${delivery.protocol_confirmations}/${delivery.steps} bước gửi.`,
          `The equipment directly confirmed ${delivery.protocol_confirmations}/${delivery.steps} dispatch steps.`) + ' ' +
          (cmd.status === 'VERIFIED' ? l('Phản hồi giao thức tách biệt với cấu hình đọc lại đã dùng để xác minh kết quả.',
            'Protocol confirmation is separate from the configuration readback used to verify this outcome.') :
            l('Kết quả vẫn cần được đối chiếu với cấu hình mới.', 'The outcome still requires fresh configuration verification.')), 'small muted'));
      }
      if (provenUnsent(cmd)) explanation.append(p(errorText(cmd.error), 'field-help'));
      if (cmd.status === 'TIMEOUT') explanation.append(p(l(
        'Một phần hoặc toàn bộ thay đổi có thể đã tới thiết bị. Cần đối soát cấu hình mới trước khi gửi lệnh khác; phản hồi giao thức không gỡ khóa an toàn do kết quả chưa rõ.',
        'Some or all changes may have reached the equipment. Reconcile fresh settings before another command; protocol confirmation does not clear an unknown-outcome safety quarantine.',
      ), 'field-help'));
      if (cmd.status === 'VERIFIED') explanation.append(p(l(
        'Kết quả lệnh đã được xác minh bằng cấu hình đọc lại. Chỉ xác nhận tiếp nhận hoặc phản hồi giao thức chưa đủ để xác minh áp dụng.',
        'The command outcome was verified against configuration readback. Acceptance or protocol confirmation alone cannot verify application.',
      ), 'field-help'));
      if (cmd.status === 'COMPLETED' || cmd.status === 'REJECTED') {
        explanation.append(p(l('Trạng thái xử lý không xác minh giá trị thực tế trên thiết bị. Cần đọc lại cấu hình để kết luận kết quả áp dụng.',
          'The processing status does not verify actual device values. Configuration readback is required to establish application.'), 'field-help'));
      }
      if (['ACCEPTED', 'WAITING_DEVICE', 'NEED_READBACK'].includes(cmd.status)) explanation.append(p(l(
        'Tiếp nhận chỉ ghi nhận yêu cầu. Cần đọc lại cấu hình mới để xác minh kết quả tại thiết bị.',
        'Acceptance records receipt of the request. Fresh configuration readback is required to verify the device outcome.',
      ), 'field-help'));
      if (cmd.status === 'VERIFYING') explanation.append(p(l(
        'Đã gửi lệnh. Đang chờ thông số mới từ thiết bị; không gửi lại lệnh trong lúc chờ.',
        'Command sent. Waiting for fresh device settings; the command is not resent while waiting.',
      ), 'small muted'));
      explanation.append(technical.querySelector('pre'));
      technical.append(explanation);

      const tabNav = div("drawer-tab-nav");
      const btnInfo = e("button", l("Thông tin chung", "General Info"), "drawer-tab-btn" + (drawerTab === "info" ? " active" : ""));
      const btnLife = e("button", l("Vòng đời lệnh", "Command Lifecycle"), "drawer-tab-btn" + (drawerTab === "lifecycle" ? " active" : ""));

      btnInfo.onclick = () => {
        drawerTab = "info";
        btnInfo.classList.add("active");
        btnLife.classList.remove("active");
        renderDrawerBody();
      };
      btnLife.onclick = () => {
        drawerTab = "lifecycle";
        btnLife.classList.add("active");
        btnInfo.classList.remove("active");
        renderDrawerBody();
      };
      tabNav.append(btnInfo, btnLife);
      header.append(tabNav);
      drawerRoot.append(header);

      const bodyContainer = div("drawer-body");
      drawerRoot.append(bodyContainer);

      function renderDrawerBody() {
        bodyContainer.replaceChildren();

        if (drawerTab === "lifecycle") {
          const timeline = div("journal-timeline");
          stages.forEach((s) => {
            const isDone = s.status === "VERIFIED";
            const stepEl = div(
              "timeline-step" + (isDone ? " step-done" : " step-pending"),
              div("step-icon", isDone ? icon("checkCircle") : icon("clock")),
              div(
                "step-content",
                e("b", journalState(s.status)[0]), e("span", date(s.timestamp), "step-time")
              )
            );
            timeline.append(stepEl);
          });
          bodyContainer.append(timeline);
          if (!stages.length) bodyContainer.append(p(l('Chưa có sự kiện lệnh.', 'No command events yet.'), 'empty'));
        } else {
          // Info Tab
          const infoGrid = div(
            "journal-info-grid",
            div("info-item", e("span", l("Mã lệnh:", "Command ID:")), e("b", cmd.id ? cmd.id.slice(0, 16) + "…" : "—")),
            div("info-item", e("span", l("Loại lệnh:", "Intent:")), e("b", commandLabel(cmd))),
            div("info-item", e("span", l("Người thao tác:", "Operator:")), e("b", cmd.operator_id || "—")),
            fact(l("Thời gian thực thi", "Duration"), Number.isFinite(cmd.duration_seconds) && cmd.duration_seconds >= 0 ? `${number(cmd.duration_seconds)} s` : '—'),
            div("info-item", e("span", l("Ghi chú vận hành:", "Notes:")), e("p", cmd.notes || "—", "small text-muted"))
          );
          bodyContainer.append(infoGrid);
        }
        bodyContainer.append(technical);
      }

      renderDrawerBody();
      drawerPane.replaceChildren(drawerRoot);
    }

    loadCommands();
    if (operator()) container.append(vendorControlHistory(ui));
  }

  // =========================================================================
  // SUB-TAB 2: REALTIME DEVICE MONITORING (Mockup #26)
  // =========================================================================
  else if (currentTab === "realtime") {
    const scope=new Set(devices().map(d=>d.id));
    const equipment=equipmentCatalog(state.fleet.devices,state.fleet.sites).filter(row=>scope.has(row.device.id));
    const ds=equipment.map(row=>row.device);
    const id=ds.some(d=>d.id===state.selectedRealtimeDevice)?state.selectedRealtimeDevice:ds[0]?.id;
    const choose=select([['',l('Chọn thiết bị','Choose equipment')],...equipment.map(row=>[row.device.id,row.label+' · '+row.site])],id||'');
    choose.onchange=()=>{state.selectedRealtimeDevice=choose.value;render();};
    const load = async () => {
      const [rt, history] = await Promise.all([
        api('/journal/realtime/'+encodeURIComponent(id)),
        api('/devices/'+encodeURIComponent(id)+'/history'),
      ]);
      return {rt, history};
    };
    const initial=id?await load():{rt:{device:{},kpis:{},parameters:[],connectivity:{}},history:{samples:[]}};
    const details=id?await api('/devices/'+encodeURIComponent(id)):{latest:{}};
    container.append(div('row monitor-toolbar',field(t('devices'),choose),btn(l('Cập nhật','Refresh'),render),
      ...(id?[btn(l('Xuất CSV','Export CSV'),()=>download('/reports/telemetry?'+new URLSearchParams({device_id:id,download:'true'}),'device-readings.csv'))]:[])));
    const renderReadings = (details, {rt, history}) => {
      const panels=div('stack device-live-details'),device=rt.device;
      panels.append(card(device.name||l('Thông tin thiết bị','Equipment information'),
        div('monitor-device-heading',div('monitor-equipment-icon',icon('device')),
          div('facts',fact(l('Hãng / Model','Vendor / Model'),[device.vendor,device.model].filter(Boolean).join(' / ')||'—'),
            fact(l('Số sê-ri','Serial number'),device.serial||'—'),fact(t('plants'),device.site_name||'—'),fact(l('Nhận dữ liệu gần nhất','Last received'),date(details.latest?.received_at))))));
      if (!details.latest?.reported) panels.append(metricTiles(ui,[
        ['sun',l('Điện mặt trời','Solar PV'),rt.kpis.p_pv_kw,'kW','green'],
        ['device',l('Đầu ra biến tần','Inverter output'),rt.kpis.p_ac_kw,'kW'],
        ['battery',l('Mức pin','Battery level'),rt.kpis.soc_pct,'%','green'],
        ['bolt',l('Điện lưới','Grid power'),rt.kpis.grid_power_kw,'kW'],
        ['home',l('Tải tiêu thụ','Consumption'),rt.kpis.load_power_kw,'kW'],
        ['thermometer',l('Nhiệt độ','Temperature'),rt.kpis.temp_c,'°C','orange']],'monitor-kpis'));
      const measurements=deviceHistoryPanel(ui,history.samples||[],{compact:true});
      const plot=measurements.firstElementChild,mini=measurements.lastElementChild;
      const flow=energyFlowCard(ui,rt.energy_flow||{},target=>{
        state.site=ds.find(d=>d.id===id)?.site_id||state.site;
        if(target==='control')go('operations','control');else go('overview',target,'main');
      }, {deviceScope:true, loadSnapshot: async () => (await api('/journal/realtime/'+encodeURIComponent(id))).energy_flow || {}});
      const connectivityLabels={
        data_freshness:l('Dữ liệu đã xác minh','Verified observations'),cloud_connection:l('Kết nối tài khoản hãng','Vendor cloud connection'),
        local_agent_connection:l('Kết nối bộ thu thập','Collector connection'),meter_status:l('Công tơ','Meter'),bms_status:l('Pin / BMS','Battery / BMS'),
        firmware_version:l('Phần mềm thiết bị','Firmware'),active_alarms_count:l('Cảnh báo đang mở','Open alerts'),remote_control_supported:l('Đã nghiệm thu thiết bị','Equipment commissioned')};
      const connection=card(l('Kết nối và dữ liệu','Connectivity and data'),...Object.entries(connectivityLabels).map(([key,label])=>{
        const value=rt.connectivity[key];
        const text=value==null?l('Chưa xác định','Unknown'):typeof value==='boolean'?(value?l('Có','Yes'):l('Chưa','Not yet')):key==='firmware_version'?String(value):t(String(value));
        return fact(label,text);
      }),p(l('Nghiệm thu không thay thế quyền truy cập, kiểm tra tương thích và đọc lại của từng lệnh.','Commissioning does not replace permissions, compatibility checks or command readback.'),'field-help'));
      connection.classList.add('monitor-connectivity');
      panels.append(div('monitor-reference-layout',flow,plot,connection,mini),
        card(l('Thông số đã xác minh','Verified measurements'),table([l('Thông số','Metric'),l('Giá trị','Value'),l('Đơn vị','Unit'),l('Thời điểm nguồn','Source time'),l('Chất lượng','Quality')],
        rt.parameters.map(v=>[t(v.name),number(v.value),v.unit,date(v.updated_at),t(v.quality)]))),
        notice('Số đo thiếu hiển thị —. Các kênh điện áp, dòng điện, tần số và nhiệt độ chỉ hiển thị nếu có bản ghi đúng đơn vị; không tự gán pha hoặc chuỗi DC.',
          'Missing observations display —. Voltage, current, frequency and temperature use exact recorded units; phases and DC strings are never inferred.'));
      return panels;
    };
    if (id) container.append(deviceLiveMonitor({...ui, api}, details, id, {initial, load, name:equipmentById.get(id)?.title, render: renderReadings, chart: deviceVendorChart({...ui,api}, id, {siteId: details.device?.site_id, autoLoad:true})}));
    else container.append(renderReadings(details, initial));

  }

  else if (currentTab === "audit_trail") {
    container.append(div("loading-spinner", l("Đang tải hoạt động…", "Loading activity…")));
    try {
      const aData = await api("/journal/audit?category=all&limit=30");
      renderAuditTrailView(aData);
    } catch (_err) {
      container.replaceChildren(subnav,
        p(l('Không thể tải hoạt động. Thử tải lại nhật ký.', 'Unable to load activity. Try refreshing the journal.'), 'empty'),
        btn(l('Thử lại', 'Retry'), render));
    }

    function renderAuditTrailView(aData) {
      const items = aData.items || [];
      // This result checks record links, not command application. Missing proof
      // stays unknown; a failed check must remain visible outside disclosures.
      const integrity = aData.hash_chain_valid === true
        ? [l('Liên kết bản ghi hợp lệ', 'Record links valid'), 'good']
        : aData.hash_chain_valid === false
          ? [l('Liên kết bản ghi sai lệch', 'Record links inconsistent'), 'bad']
          : [l('Chưa xác minh liên kết bản ghi', 'Record links unverified'), 'warn'];
      const verification = raw(l('Chi tiết xác minh', 'Verification details'), aData);
      verification.classList.add('workspace-disclosure');
      verification.append(div('workspace-disclosure-body',
        p(l('Kiểm tra SHA-256 đối chiếu chuỗi liên kết bản ghi. Kết quả lệnh tại thiết bị cần bằng chứng đọc lại riêng.',
          'The SHA-256 check compares record links. Command outcomes at equipment require separate readback evidence.'), 'field-help'),
        verification.querySelector('pre')));

      const rows = items.map((r) => {
        const body = r.body || {};
        const cat = r.category;
        const category = cat === 'control' ? l('Điều khiển', 'Control') : cat === 'security' ? l('Bảo mật', 'Security') : cat || '—';
        const time = body.timestamp || r.timestamp || "—";
        const actor = body.operator || body.actor || '—';
        const action = body.intent || body.event || body.action || '—';
        const translated = t(action);
        const activity = translated !== action ? translated : action === '—' ? '—' :
          l('Hoạt động hệ thống', 'System activity');

        return [
          r.seq == null ? '—' : `#${r.seq}`,
          time.replace("T", " ").slice(0, 19),
          badge(category, cat === "security" ? "bad" : "blue"),
          e("b", activity),
          actor,
          body.status ? badge(...journalState(body.status)) : '—',
        ];
      });

      const auditTable = table(
        [
          l('STT', 'No.'),
          l("Thời gian", "Time"),
          l("Phân loại", "Category"),
          l("Hành động", "Action"),
          l("Người thực hiện", "Actor"),
          l('Kết quả', 'Outcome'),
        ],
        rows
      );

      container.replaceChildren(
        subnav,
        card(l('Hoạt động đã ghi nhận', 'Recorded activity'),
          div('row-wrap', badge(...integrity)),
          aData.hash_chain_valid === false ? p(l('Cần kiểm tra chi tiết trước khi dùng nhật ký làm bằng chứng.',
            'Review verification details before relying on these records.'), 'field-help') : null,
          items.length ? auditTable : p(l('Chưa có hoạt động trong phạm vi bạn được xem. Xem lại sau khi có thao tác mới.',
            'No activity recorded in your accessible scope. Check again after new activity.'), 'empty')),
        verification
      );
    }
  }

  // =========================================================================
  // SUB-TAB 4: SYNC & GATEWAY LOGS
  // =========================================================================
  else if (currentTab === "sync_journal") {
    const siteId=state.site||sites()[0]?.id;
    if(!siteId){container.append(p(l('Nhật ký đồng bộ cần một nhà máy đã cấu hình.', 'Sync history requires a configured plant.'), 'empty'));return container;}
    const data=await api('/data-sources?site_id='+encodeURIComponent(siteId));
    container.append(card(l('Lỗi đồng bộ gần đây','Recent sync errors'),data.recent_sync_errors.length
      ? table([l('Thời điểm','Time'),l('Sự kiện','Event'),l('Chi tiết','Details')],data.recent_sync_errors.map(r=>[date(r.time),r.title,r.desc||'—']))
      : div('compact-workspace-empty', icon('check'), p(l('Chưa ghi nhận lỗi đồng bộ gần đây.', 'No recent sync errors recorded.'))),
      div('row', btn(l('Mở nguồn dữ liệu','Open data sources'),()=>go('reports','sources'),'secondary'))));
  }

  return container;
}
