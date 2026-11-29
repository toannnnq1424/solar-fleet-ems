// Administration views share persisted accounts, site metadata and discovery.
import { icon } from "./icons.js";
import { accountConnectionBadge } from "./account-connection-state.js";
import { planningEditor } from "./planning-editor.js";
import { importTariffEditor } from "./import-tariff-editor.js";
import { deviceOnboarding } from "./device-onboarding.js";
import { mapSettings } from "./map-settings.js";
import { l, t, date, number } from "./i18n.js";

export function settingsNavigation(ctx) {
  const options = [
    ['users', l('Người dùng & phân quyền', 'Users & access')],
    ['vendors', l('Tài khoản hãng & kết nối', 'Vendor accounts')],
    ['site_config', l('Cấu hình nhà máy', 'Site configuration')],
    ['device_onboarding', l('Liên kết thiết bị mới', 'Device onboarding')],
    ['security', l('Nhật ký bảo mật', 'Security log')],
    ['maps', l('Bản đồ', 'Maps')],
    ['evidence', l('Tài liệu & tương thích', 'Compatibility & evidence')],
  ].filter(([key]) => ctx.admin() || ['vendors', 'evidence'].includes(key));
  const active = ['', 'connections'].includes(ctx.state.tab || '') ? 'vendors' : ctx.state.tab;
  const navigation = ctx.tabs(options, active, key => ctx.go('settings', key));
  navigation.setAttribute('aria-label', l('Các mục cài đặt', 'Settings sections'));
  return navigation;
}

export async function renderSettingsWorkspace(ctx) {
  const {
    state,
    e,
    add,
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
    form,
    api,
    download,
    showDialog,
    closeDialog,
    refresh,
    admin,
    go,
    siteName,
    sites,
    toast,
    userForm,
    accessForm,
    resetPasswordForm,
    integrationForm,
  } = ctx;

  const activeTab = state.tab || (admin() ? "users" : "vendors");

  const workspace = div('stack settings-workspace-content');
  const root = div('settings-workspace-root settings-layout' + (activeTab === "users" ? " users-workspace" : ""),
    div('settings-section-menu', settingsNavigation(ctx)), workspace);
  // Tab router
  if (activeTab === "users" && admin()) {
    workspace.append(await renderUsersTab());
  } else if (activeTab === "vendors" || activeTab === "connections") {
    workspace.append(await renderVendorsTab());
  } else if (activeTab === "site_config" && admin()) {
    workspace.append(await renderSiteConfigTab());
  } else if (activeTab === "device_onboarding" && admin()) {
    workspace.append(await renderDeviceOnboardingTab());
  } else if (activeTab === "security" && admin()) {
    workspace.append(await renderSecurityTab());
  } else if (activeTab === "maps" && admin()) {
    workspace.append(await mapSettings(ctx));
  } else if (activeTab === "evidence") {
    workspace.append(await renderEvidenceTab());
  } else {
    workspace.append(await renderVendorsTab());
  }

  return root;

  // --------------------------------------------------------------------------
  // SUBTAB 1: USERS & RBAC MATRIX (Mockup #19)
  // --------------------------------------------------------------------------
  async function renderUsersTab() {
    const container = div("stack gap-md");

    const [summary, usersData, rRes, cRes, sRes] = await Promise.all([
      api('/admin/summary'), api('/admin/users?limit=25'), api('/admin/roles-matrix'),
      api('/admin/cloud-accounts'), api('/admin/security-log?limit=5'),
    ]);
    const rolesMatrix=rRes.roles, cloudAccounts=cRes.items, securityLogs=sRes.entries;

    const metric = (symbol, label, value) => div('users-metric',
      div('users-metric-label', icon(symbol), e('dt', label)), e('dd', number(value, 0)));
    const metrics = e('dl', '', 'users-metrics');
    metrics.append(
      metric('user', l('Người dùng', 'Users'), summary.total_users),
      metric('shield', l('Vai trò RBAC', 'RBAC roles'), summary.roles_count),
      metric('cloud', l('Tài khoản cloud', 'Cloud accounts'), summary.linked_cloud_accounts),
      metric('lock', l('Quyền nhạy cảm', 'Sensitive grants'), summary.sensitive_perms_count));
    container.append(metrics);

    // User Directory Table (Full Width)
    const userTableCard = div("card stack gap-sm workspace-list users-directory-card");


    // Table Header with search, filters, actions
    const tableHeader = div(
      "row space-between align-center wrap gap-sm",
      div(
        "row align-center gap-sm",
        icon("user"),
        e("b", l("Danh sách người dùng hệ thống", "System Users Directory"), "card-title"),
      ),
      div(
        "row gap-sm align-center",
        btn(
          l("+ Thêm người dùng", "+ Add User"),
          () => {
            if (userForm) userForm();
          },
          "primary",
        ),
        btn(
          l("Xuất CSV", "Export CSV"),
          () => {
            window.location.href = "/api/admin/export-users";
          },
          "secondary",
        ),
      ),
    );

    // Search and Filter Bar
    const searchInput = input("search");
    searchInput.placeholder = l("Tìm người dùng…", "Find users…");
    searchInput.setAttribute("aria-label", l("Tìm người dùng", "Find users"));
    searchInput.classList.add("input-search");

    const roleFilter = select([['',l('Tất cả vai trò','All roles')],
      ...rolesMatrix.map(r=>[r.role,l(r.name_vi,r.role)])]);

    const statusFilter = select([
      ["", l("Tất cả trạng thái", "All status")],
      ["active", l("Đang hoạt động", "Active")],
      ["disabled", l("Tạm khóa", "Disabled")],
    ]);

    const filterBar = div('users-filter-bar directory-filter-panel',
      field(l('Tên người dùng','User name'),searchInput), field(l('Vai trò','Role'),roleFilter),
      field(l('Trạng thái tài khoản','Account status'),statusFilter));
    filterBar.setAttribute('role', 'search');
    filterBar.setAttribute('aria-label', l('Lọc người dùng', 'Filter users'));

    // Dynamic User Table container
    const tableContainer = div("users-directory-table");

    roleFilter.setAttribute("aria-label", l("Lọc theo vai trò", "Filter by role"));
    statusFilter.setAttribute("aria-label", l("Lọc theo trạng thái tài khoản", "Filter by account status"));

    function renderUserRows(items) {
      if (!items || items.length === 0) {
        return div("empty-state text-center p-lg", p(l("Không tìm thấy người dùng nào phù hợp", "No matching users found"), "text-muted"));
      }

      const userTable = table(
        [
          l("Tài khoản / Định danh", "Account / Identity"),
          l("Vai trò RBAC", "RBAC Role"),
          l("Phạm vi trạm", "Scope"),
          l("Trạng thái", "Status"),
          l("Xác thực 2FA", "2FA Security"),
          l("Đăng nhập cuối", "Last Login"),
          l("Thao tác", "Actions"),
        ],
        items.map((u) => {
          const roleBadgeColor =
            u.role === "admin" ? "blue" : u.role === "engineer" ? "cyan" : u.role === "installer" ? "green" : u.role === "operator" ? "orange" : "gray";

          const isMe = state.me && state.me.user && state.me.user.id === u.id;

          const actionRow = isMe
            ? div("badge gray", l("Tài khoản hiện tại", "Current session"))
            : div(
                "row wrap gap-xs users-row-actions",
                btn(
                  l("Phân quyền", "Access"),
                  () => {
                    if (accessForm) accessForm(u);
                  },
                  "small-btn secondary",
                ),
                btn(
                  l("Đổi mật khẩu", "Reset pwd"),
                  () => {
                    if (resetPasswordForm) resetPasswordForm(u);
                  },
                  "small-btn secondary",
                ),
                btn(
                  u.active ? l("Khóa", "Disable") : l("Mở", "Enable"),
                  async () => {
                    try {
                      await api(`/users/${encodeURIComponent(u.id)}/enabled`, { enabled: !u.active });
                      if (toast) toast(l(`Đã cập nhật trạng thái ${u.id}`, `Updated status for ${u.id}`), "success");
                      if (refresh) await refresh();
                    } catch (err) {
                      showDialog(l("Lỗi cập nhật", "Update error"), p(err.message));
                    }
                  },
                  u.active ? "small-btn danger" : "small-btn success",
                ),
              );

          return [
            div(
              "stack gap-none",
              e("b", u.id, "user-name"),
              u.name ? e("span", u.name, "text-xs text-muted") : null,
            ),
            badge(l(u.role_name_vi || u.role, u.role), roleBadgeColor),
            u.site_ids && u.site_ids.includes("*")
              ? badge(l("Toàn bộ trạm", "All sites"), "blue-soft")
              : div("text-xs text-muted", (u.site_names || []).join(", ") || (u.site_ids || []).join(", ") || "—"),
            badge(u.active ? l("Đang hoạt động", "Active") : l("Tạm khóa", "Disabled"), u.active ? "green" : "red"),
            badge(l("Chưa triển khai", "Not implemented")),
            div("text-xs text-muted", u.last_login_at ? date(u.last_login_at) : l("Chưa đăng nhập", "Never")),
            actionRow,
          ];
        }),
      );
      userTable.classList.add('responsive-record-table');
      const headers = [...userTable.querySelectorAll('thead th')];
      userTable.querySelector('thead').classList.add('record-header');
      for (const row of userTable.querySelectorAll('tbody tr')) {
        row.classList.add('record-row');
        [...row.cells].forEach((cell, index) => { cell.dataset.label = headers[index].textContent; });
      }
      return userTable;
    }

    const resultCount = p('', 'small muted');
    resultCount.setAttribute('role','status');
    let page = 1, pages = 1, pending, revision = 0;
    const pageButton = (label, step) => {
      const button = e('button', label, 'secondary');
      button.type = 'button';
      button.onclick = () => applyUserFilters(page + step);
      return button;
    };
    const back = pageButton(l('Trang trước','Previous page'),-1);
    const next = pageButton(l('Trang sau','Next page'),1);
    const pager = div('row users-pager',back,resultCount,next);
    function showPage(data) {
      page = data.current_page || 1;
      pages = data.total_pages || 1;
      tableContainer.replaceChildren(renderUserRows(data.items || []));
      resultCount.textContent = number(data.total_items ?? data.items?.length ?? 0,0) + ' ' +
        l('tài khoản','accounts') + (pages > 1 ? ' · ' + page + '/' + pages : '');
      back.hidden = next.hidden = pages <= 1;
      back.disabled = page <= 1;
      next.disabled = page >= pages;
    }
    async function applyUserFilters(target = 1) {
      clearTimeout(pending);
      const request = ++revision;
      const query = new URLSearchParams({page:String(Math.max(1,target)),limit:'25'});
      if (searchInput.value.trim()) query.set('q',searchInput.value.trim());
      if (roleFilter.value) query.set('role',roleFilter.value);
      if (statusFilter.value) query.set('status',statusFilter.value);
      tableContainer.setAttribute('aria-busy','true');
      back.disabled = next.disabled = true;
      try {
        const data = await api('/admin/users?' + query);
        if (request !== revision || !tableContainer.isConnected) return;
        showPage(data);
      } catch (error) {
        if (request === revision && tableContainer.isConnected) {
          tableContainer.replaceChildren(p(error.message,'bad'));
          resultCount.textContent = '';
          back.disabled = next.disabled = true;
        }
      } finally {
        if (request === revision) tableContainer.removeAttribute('aria-busy');
      }
    }
    searchInput.oninput = () => {
      ++revision;
      clearTimeout(pending);
      pending = setTimeout(() => { if (tableContainer.isConnected) applyUserFilters(); }, 180);
    };
    roleFilter.onchange = statusFilter.onchange = () => applyUserFilters();
    showPage(usersData);

    userTableCard.append(
      tableHeader,
      filterBar,
      tableContainer, pager,
      notice(
        "Vai trò quản trị viên quản lý danh sách tài khoản và phân quyền nhà máy. Các quyền can thiệp phần cứng nhạy cảm (như mở khóa lưới điện hoặc nạp xả cưỡng bức) cần khả năng thiết bị đã nghiệm thu, phân quyền và đọc lại; chuỗi kiểm toán cục bộ có thể kiểm tra.",
        "Administrators manage accounts and plant permissions. Sensitive hardware control operations (e.g. grid code unlock, forced dispatch) require an accepted device capability, authorization and readback; the local audit chain can be verified.",
      ),
    );
    // Card 1: RBAC Roles & Permissions Matrix
    const rbacCard = div(
      "card stack gap-sm users-permissions-card",
      div(
        "row space-between align-center",
        div("row align-center gap-xs", icon("shield"), e("b", l("Vai trò và quyền truy cập", "Roles & Permissions Matrix"), "card-title")),
        badge(`${rolesMatrix.length} ${l("vai trò", "roles")}`, "blue-soft"),
      ),
      p(
        l(
          "Phân quyền theo nguyên tắc đặc quyền tối thiểu (PoLP). Không có tài khoản nào được tự ý vượt quyền nếu thiếu khóa ủy quyền.",
          "Principle of Least Privilege (PoLP) enforced across all telemetry and control dispatch routes.",
        ),
        "text-xs text-muted",
      ),
      div(
        "table-responsive",
        (() => {
          const tEl = table(
            [
              l("Vai trò", "Role"),
              l("Xem", "View"),
              l("Lệnh", "Ctrl"),
              l("Soạn TOU", "TOU draft"),
              l("Lưới", "Grid"),
              l("Soạn lệnh loạt", "Bulk draft"),
              l("Khóa", "Keys"),
              l("Log", "Log"),
            ],
            rolesMatrix.map((r) => {
              const p = r.permissions || {};
              const cell = allowed => {
                const indicator = e("span");
                indicator.setAttribute("role", "img");
                indicator.setAttribute("aria-label", allowed ? l("Có quyền", "Allowed") : l("Không có quyền", "Not allowed"));
                indicator.append(icon(allowed ? "check" : "close"));
                return indicator;
              };
              return [
                e("b", l(r.name_vi || r.role, r.role)),
                cell(p.view_data),
                cell(p.quick_control),
                cell(p.edit_tou),
                cell(p.grid_settings),
                cell(p.bulk_rollout),
                cell(p.manage_credentials),
                cell(p.view_security_log),
              ];
            }),
          );
          const matrix = tEl.querySelector('table');
          tEl.classList.add('rbac-matrix-table');
          matrix.setAttribute('aria-label', l("Bảng vai trò và quyền truy cập", "Roles and permissions table"));
          const headers = [...matrix.querySelectorAll('thead th')];
          for (const row of matrix.tBodies[0].rows) {
            if (row.cells.length !== headers.length) continue;
            const first = e('th');
            first.scope = 'row';
            first.append(...row.cells[0].childNodes);
            row.cells[0].replaceWith(first);
            [...row.cells].slice(1).forEach((cell,index) => { cell.dataset.label = headers[index + 1].textContent; });
          }
          return tEl;
        })(),
      ),
    );


    // Card 2: Org-level Cloud Accounts List
    const cloudCard = div(
      "card stack gap-sm",
      div(
        "row space-between align-center",
        div("row align-center gap-xs", icon("cloud"), e("b", l("Tài khoản Cloud tổ chức", "Org Cloud Accounts"), "card-title")),
        btn(
          l("Quản lý hãng →", "Manage vendors →"),
          () => go("settings", "vendors"),
          "small-btn link",
        ),
      ),
      div(
        "stack gap-xs",
        ...cloudAccounts.slice(0, 5).map((acc) =>
          div(
            "row space-between align-center p-xs border-bottom",
            div(
              "row align-center gap-sm",
              icon("cloud"),
              div(
                "stack gap-none",
                e("b", acc.brand_name || acc.vendor, "text-sm"),
                e("span", acc.account_mask || acc.name, "text-xs text-muted"),
              ),
            ),
            div(
              "row align-center gap-xs",
              badge(`${acc.plants_count || 0} ${l("trạm", "plants")}`, "gray"),
              accountConnectionBadge(ctx, acc.connection),
            ),
          ),
        ),
      ),
    );
    // Card 3: Recent Security Audit Log
    const auditCard = div(
      "card stack gap-sm",
      div(
        "row space-between align-center",
        div("row align-center gap-xs", icon("lock"), e("b", l("Nhật ký bảo mật gần đây", "Recent Security Audit"), "card-title")),
        badge(
          summary.hash_chain_valid ? l("SHA-256 Hợp lệ", "SHA-256 Valid") : l("Cần kiểm tra", "Audit Alert"),
          summary.hash_chain_valid ? "green" : "red",
        ),
      ),
      div(
        "stack gap-xs",
        ...securityLogs.map((log) =>
          div(
            "row space-between align-center p-xs border-bottom text-xs",
            div(
              "stack gap-none",
              e("b", log.action_label_vi || log.event || log.action, "text-xs"),
              e("span", `${log.user_id || "system"} · ${date(log.timestamp)}`, "text-muted"),
            ),
            badge(log.ip_address || "—", "gray"),
          ),
        ),
      ),
      btn(
        l("Xem toàn bộ nhật ký kiểm toán →", "View full audit log →"),
        () => go("settings", "security"),
        "small-btn secondary",
      ),
    );

    container.append(div('users-reference-layout', userTableCard, rbacCard,
      div('settings-bottom-grid', cloudCard, auditCard)));
    return container;
  }


  // --------------------------------------------------------------------------
  // SUBTAB 2: VENDOR CLOUD ACCOUNTS & DIAGNOSTIC TEST PANEL (Mockup #21)
  // --------------------------------------------------------------------------
  async function renderVendorsTab() {
    return card(l("Tài khoản hãng", "Vendor accounts"),
      btn(l("Mở tài khoản và kết nối", "Open accounts and connections"), () => go("settings", "connections")));
  }

  async function renderSiteConfigTab() {
    const currentSiteId = state.site || sites()[0]?.id;
    if (!currentSiteId) return card(l("Cấu hình nhà máy", "Plant configuration"), p(t("noData")));
    const {config: cfg, checklist} = await api('/admin/site-config/' + encodeURIComponent(currentSiteId));
    const picker = select(sites().map(s => [s.id, s.name]), currentSiteId);
    picker.onchange = async () => {state.site = picker.value; await refresh();};
    const entity = input('text', cfg.ownership.entity_name || '');
    const contract = input('text', cfg.ownership.ppa_code || '');
    const notes = input('text', cfg.ownership.tech_lead || '');
    const f = form(async () => {
      await api('/admin/site-config/' + encodeURIComponent(currentSiteId), {
        site_id:currentSiteId, ownership:{entity_name:entity.value.trim(), ppa_code:contract.value.trim(), tech_lead:notes.value.trim()}
      });
      await refresh();
    });
    f.finish(field(l('Chủ sở hữu', 'Owner'), entity), field(l('Hợp đồng', 'Contract'), contract), field(l('Phụ trách kỹ thuật', 'Technical contact'), notes));
    const planning = await api('/sites/' + encodeURIComponent(currentSiteId) + '/planning-configuration');
    const planningForm = planningEditor(ctx, currentSiteId, planning);
    const importRates = await api('/sites/' + encodeURIComponent(currentSiteId) + '/import-tariffs');
    planningForm.append(card(l("Giá điện nhập có hiệu lực", "Effective import rates"),
      importTariffEditor(ctx, currentSiteId, importRates)));
    const configuration=div('site-settings-grid',
      card(l('Quyền sở hữu và liên hệ', 'Ownership and contacts'), f),
      div('stack site-planning-main',
        p(l('Cấu hình phục vụ tính toán tham khảo, không kích hoạt điều khiển. Chỉ nhập thông số được xác nhận từ hồ sơ thiết bị.',
          'Advisory calculations only; does not enable dispatch. Use parameters confirmed in equipment documentation.')),
        planningForm),
      card(l('Cấu hình vận hành', 'Operating configuration'), div('quick-action-list',
        btn(l('Biểu giá điện', 'Electricity tariffs'), () => go('reports', '', 'tariff')),
        btn(l('Lịch / TOU', 'Schedules / TOU'), () => go('operations', 'schedules')),
        btn(l('Pin, EPS và giới hạn phát', 'Battery, EPS and export limits'), () => go('operations', 'control')),
        btn(l('Nguồn dữ liệu', 'Data sources'), () => go('settings', '', 'source_policy')),
        btn(l('Chính sách thông báo', 'Notification policies'), () => go('settings', '', 'notification_policy')))),
      card(l('Hồ sơ đã lưu', 'Saved records'), table([l('Hạng mục', 'Section'), t('status')], checklist.map(c=>[t(c.item),t(c.status)])), raw(l('Chi tiết bản nháp', 'Draft details'), cfg)));
    return div('stack', field(t('plants'), picker),
      notice('Thông tin lưu tại đây là hồ sơ nhà máy. Điều khiển, lịch, biểu giá và nguồn dữ liệu dùng các luồng riêng bên dưới.',
        'This page stores plant records. Use the linked workflows for control, schedules, tariffs and data sources.'),
      configuration);
  }

  async function renderDeviceOnboardingTab() {
    return deviceOnboarding(ctx);
  }

  async function renderSecurityTab() {
    const container = div("stack gap-md");

    const auditData = await api("/admin/security-log?limit=50");

    const bannerCard = div(
      "card row space-between align-center wrap gap-sm",
      div(
        "row align-center gap-sm",
        icon("shield"),
        div(
          "stack gap-none",
          e("b", l("Nhật ký kiểm toán an ninh & Bất biến SHA-256", "Security Audit Journal & Immutable Hash Chain"), "card-title"),
          e("span", l("Mỗi hành vi thay đổi quyền, đổi mật khẩu và lệnh điều khiển phần cứng đều được ký băm mật mã học.", "All credential changes, access grants and hardware writes are cryptographically hash-chained."), "text-xs text-muted"),
        ),
      ),
      badge(
        auditData.hash_chain_valid ? l("Chuỗi băm hợp lệ (SHA-256 Valid)", "Hash Chain Valid") : l("Cảnh báo: Chuỗi kiểm toán bị gián đoạn", "Chain Alert"),
        auditData.hash_chain_valid ? "green" : "red",
      ),
    );
    container.append(bannerCard);

    const logTableCard = div(
      "card stack gap-sm",
      div(
        "row space-between align-center",
        div("row align-center gap-xs", icon("lock"), e("b", l("Bản ghi kiểm toán gần nhất", "Recent Audit Records"), "card-title")),
        badge(`${auditData.entries.length} ${l("bản ghi", "records")}`, "gray"),
      ),
      div(
        "table-responsive",
        table(
          [
            l("Thời gian (UTC)", "Timestamp (UTC)"),
            l("Tài khoản thực hiện", "Operator"),
            l("Hành động / Sự kiện", "Action / Event"),
            l("Địa chỉ IP", "IP Address"),
            l("Chi tiết thao tác", "Details"),
            l("Mã băm SHA-256", "Row Hash Preview"),
          ],
          auditData.entries.map((r) => [
            div("text-xs text-muted", date(r.timestamp)),
            div("font-semibold text-xs", r.user_id || "system"),
            badge(r.action_label_vi || r.event || r.action, "blue-soft"),
            div("text-xs text-muted", r.ip_address || "—"),
            r.details ? raw(l('Chi tiết sự kiện', 'Event details'), r.details) : '—',
            e("code", r.row_hash ? r.row_hash.slice(0, 12) + "…" : "—", "text-xs text-muted"),
          ]),
        ),
      ),
    );
    container.append(logTableCard);
    return container;
  }

  // --------------------------------------------------------------------------
  // SUBTAB 6: EVIDENCE & COMPATIBILITY REGISTRY (Retained from research)
  // --------------------------------------------------------------------------
  async function renderEvidenceTab() {
    const container = div("stack gap-md");

    let data = { sources: [], native: {}, vendors: {} };
    try {
      data = (await api("/research")) || data;
    } catch (err) {
      console.warn("Failed to fetch research evidence:", err);
    }

    container.append(
      notice(
        "Mức tương thích được xác định theo model + datalogger + firmware + vùng + tài khoản. Logo hãng không phải bằng chứng điều khiển được.",
        "Compatibility is defined by exact model, logger, firmware, region and account. A vendor logo does not prove control support.",
      ),
      card(
        l("Hồ sơ nghiên cứu tương thích", "Compatibility Research Registry"),
        div(
          "stack gap-sm",
          ...(data.sources || []).map((s) =>
            div(
              "card stack gap-xs bg-subtle p-sm border-rounded",
              div(
                "row space-between align-center",
                e("b", s.title || s.id, "text-sm"),
                badge(s.evidence_grade || "UNKNOWN", "blue-soft"),
              ),
              p(`${s.publisher || ""} · ${s.retrieved_date || ""}`, "text-xs text-muted"),
              raw(l("Phạm vi & câu hỏi còn mở", "Scope & open questions"), {
                id: s.id,
                products: s.applicable_products,
                claims: s.claims,
                open_questions: s.open_questions,
              }),
            ),
          ),
        ),
      ),
    );
    return container;
  }
}
