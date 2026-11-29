import { readingAccessRevoked } from './vendor-live-panel.js';
import { energyFlowCard } from './energy-flow.js';
import { configurationInspection } from './configuration-inspection.js';
import { vendorAlarmHistory } from './vendor-alarm-history.js';
import { vendorDocumentation } from './vendor-documentation.js';
import { dataPolicyContent, readingDetails } from './data-policy.js';
import { reportedIdentity } from './reported-identity.js';
import { equipmentCatalog } from './equipment-labels.js';
import { fleetPlantDirectory } from './fleet-plant-directory.js';
import { vendorReceiptFresh } from './vendor-freshness.js';
import { addPanelExpansion, expandedPanel } from './panel-expand.js';
import { deviceHistoryPanel } from './device-history.js';
import { deviceLiveMonitor } from './device-live-monitor.js';
import { deviceVendorChart } from './device-vendor-chart.js';
import { requestLatestReadings, refreshReadingMessage } from './reading-refresh.js';
import { nativeDevice } from "./native-device.js";
import { createLiveFeed } from "./live.js";
import {
  l,
  t,
  language,
  setLanguage,
  number,
  date,
  errorText,
} from "./i18n.js";
import { createWorkbench, maintenanceSections, reportSections } from "./workbench.js";
import { accountsView } from "./accounts.js";
import { deyeConnectionDialog } from './deye-connection.js';
import { goodweConnectionGuide } from './connection-guide.js';
import { goodweConnectionDialog } from './goodwe-connection.js';
import { openRuleEditor } from './rule-editor.js';
import { icon } from "./icons.js";
import { schemaControl, fieldCaption } from "./schema-form.js";
import { commandDiff, planCurrent, planDeadline } from './command-review.js';
import { renderPlantsMainWorkspace, openPlantWizard } from "./plant-workspace.js";
import {
  deviceWorkspaceNavigation, deviceWorkspaceRoute, renderDeviceRecords, renderDevicesMainWorkspace,
} from "./device-workspace.js";
import { createCommissioningWorkspace } from "./commissioning-workspace.js";
import { renderGisMapWorkspace, createGisMapView } from "./gis-map.js";
import { renderTopologyWorkspace, createTopologyView } from "./topology-view.js";
import { createFirmwareWorkspace } from "./firmware-workspace.js";
import { renderSiteOverviewWorkspace } from "./site-overview-workspace.js";
import { renderControlMainWorkspace, controlReviewAction, controlTaskCard } from "./control-workspace.js";
import { openEquipmentMetadata } from './equipment-metadata.js';
import { closeSidePanel, openSidePanel } from './side-panel.js';
import { renderScheduleMainWorkspace } from "./schedule-workspace.js";
import { openScheduleEditor } from './schedule-editor.js';
import { renderEmsWorkspace } from "./ems-workspace.js";
import { renderDataConnectionsWorkspace, ownsDataWorkspaceRoute } from "./data-workspace.js";
import { renderIncidentWorkspace } from "./incident-workspace.js";
import { renderReportWorkspace } from "./report-workspace.js";
import { reportCenter } from "./report-center.js";
import { isScheduledPeriod, reportSchedules } from "./report-schedules.js";
import { stationReportView, inverterReportView } from "./vendor-report-center.js";
import { comparisonWorkspace } from './comparison-workspace.js';
import { renderJournalMainWorkspace } from "./journal-workspace.js";
import { renderSettingsWorkspace, settingsNavigation } from "./settings-workspace.js";

const $ = (s, p = document) => p.querySelector(s);
const toastRegion = $("#toast");
toastRegion.hidden = false;
const state = {
  me: null,
  csrf: "",
  page: "overview",
  site: "",
  tab: "",
  fleet: { sites: [], devices: [] },
  ops: {},
  providers: [],
  epoch: 0,
  section: "main",
  work: {},
};
const pages = [
  "overview",
  "plants",
  "topology",
  "devices",
  "operations",
  "incidents",
  "reports",
  "settings",
];
function navigation() {
  return [
    ["overview", "main", "", l("Tổng quan", "Overview"), "home"],
    ["plants", "main", "", l("Nhà máy", "Plants"), "plant"],
    ["topology", "main", "", l("Sơ đồ hệ thống", "System diagram"), "activity"],
    ["plants", "map", "", l("Bản đồ", "Map"), "map"],
    ["devices", "main", "", l("Thiết bị", "Devices"), "device"],
    ["operations", "main", "control", l("Điều khiển", "Control"), "control"],
    [
      "operations",
      "main",
      "schedules",
      l("Lịch vận hành", "Schedules"),
      "calendar",
    ],
    [
      "operations",
      "main",
      "rules",
      l("Quản lý năng lượng", "Energy management"),
      "activity",
    ],
    [
      "reports",
      "main",
      "",
      l("Dữ liệu & kết nối", "Data & connections"),
      "chart",
    ],
    ["incidents", "main", "", l("Cảnh báo", "Alerts"), "bell"],
    ["reports", "station-report", "", l("Báo cáo", "Reports"), "report"],
    ["incidents", "health", "", l("Bảo trì", "Maintenance"), "tool"],
    ["operations", "main", "journal", l("Nhật ký", "Journal"), "report"],
    ["settings", "main", "users", l("Người dùng", "Users"), "device"],
    [
      "settings",
      "main",
      "connections",
      l("Cài đặt & Hãng", "Settings & Vendors"),
      "settings",
    ],
  ];
}
function routeHash() {
  return [state.page, state.section, state.tab].filter(Boolean).join("/");
}
function settingsMenu() {
  showDialog(
    l("Cài đặt & trợ giúp", "Settings & help"),
    div(
      "stack",
      ...[
        ["main", "users", l("Người dùng & phân quyền", "Users & access")],
        ["main", "vendors", l("Tài khoản hãng & kết nối", "Vendor accounts")],
        ["main", "site_config", l("Cấu hình nhà máy", "Site configuration")],
        ["main", "device_onboarding", l("Liên kết thiết bị mới", "Device onboarding")],
        ["agents", "", l("Bộ thu thập tại trạm", "On-site collectors")],
        ["source_policy", "", l("Nguồn dữ liệu", "Data sources")],
        ["notification_policy", "", l("Thông báo", "Notifications")],
        ["main", "security", l("Nhật ký bảo mật", "Security journal")],
        ["main", "maps", l("Bản đồ", "Maps")],
        [
          "main",
          "evidence",
          l("Tài liệu & tương thích", "Evidence & compatibility"),
        ],
      ]
        .filter(([, tab]) => admin() || !["users", "security", "site_config", "device_onboarding", "maps"].includes(tab))
        .map(([section, tab, label]) =>
          btn(label, () => {
            closeDialog();
            return go("settings", tab, section);
          }),
        ),
      btn(l('Dữ liệu & quyền điều khiển', 'Data & control policy'), () => showDialog(
        l('Dữ liệu & quyền điều khiển', 'Data & control policy'), dataPolicyContent({div, e, p}))),
    ),
  );
}
function globalSearch(query = "") {
  const search = input("search", query);
  search.placeholder = l('Tìm màn hình, nhà máy, thiết bị, cảnh báo…', 'Find a page, plant, device or alert…');
  search.setAttribute('aria-label', search.placeholder);
  const results = div('workspace-search-results');
  const key = text => String(text ?? '').toLocaleLowerCase().normalize('NFD')
    .replace(/\p{Diacritic}/gu, '').replace(/đ/g, 'd');
  const routes = [...navigation(),
    ['reports','center','',l('Trung tâm báo cáo','Report center'),'report'],
    ['reports','comparison','',l('So sánh dữ liệu','Data comparison'),'chart'],
    ['reports','inverter-report','',l('Báo cáo biến tần','Inverter report'),'device'],
    ['reports','report-schedules','',l('Lịch báo cáo','Report schedules'),'calendar'],
    ['incidents','vendor-alarms','',l('Báo động từ hãng','Vendor alarms'),'bell']];
  function item(glyph, title, detail, action) {
    const row = btn('', action, 'workspace-search-result');
    row.append(icon(glyph), div('stack-tight', e('strong', title), detail ? e('small',detail,'muted') : null), icon('chevronRight'));
    return row;
  }
  function section(title, children) {
    if (!children.length) return;
    const group = e('section', '', 'workspace-search-group');
    group.append(e('h3', title), ...children);
    results.append(group);
  }
  const draw = () => {
    const needle = key(search.value.trim());
    const matches = fields => fields.map(key).join(' ').includes(needle);
    results.replaceChildren();
    section(l('Màn hình','Pages'), routes.filter(([, , , label]) => matches([label]))
      .slice(0, needle ? 8 : 5).map(([page, part, tab, label, glyph]) =>
        item(glyph, label, null, () => { closeDialog(); return go(page, tab, part); })));
    section(l('Nhà máy','Plants'), state.fleet.sites.filter(site => matches([site.name, site.customer, site.vendor]))
      .slice(0, 5).map(site => item('plant', site.name, site.vendor, () => {
        closeDialog(); state.site = site.id; return go('overview','overview','main');
      })));
    if (needle) {
      section(l('Thiết bị','Equipment'), equipmentCatalog(state.fleet.devices, state.fleet.sites)
        .filter(entry => matches([entry.search])).slice(0, 6).map(entry =>
          item('device', entry.title, [entry.site, entry.vendor, entry.serial].filter(Boolean).join(' · '),
            () => deviceDetail(entry.device.id))));
      section(l('Cảnh báo','Alerts'), (state.ops.incident || []).filter(alert => matches([alert.title]))
        .slice(0, 5).map(alert => item('bell', alert.title, siteName(alert.site_id), () => {
          closeDialog(); state.site = alert.site_id; return go('incidents');
        })));
    }
    if (!results.childElementCount) results.append(p(l('Không tìm thấy kết quả.', 'No matching results.')));
  };
  const dialog = div('workspace-search', search, results);
  search.oninput = draw;
  dialog.onkeydown = event => {
    const buttons = [...results.querySelectorAll('button')];
    const index = buttons.indexOf(document.activeElement);
    if (event.key === 'ArrowDown' && buttons.length) {
      event.preventDefault(); buttons[Math.min(index + 1, buttons.length - 1)].focus();
    } else if (event.key === 'ArrowUp' && index >= 0) {
      event.preventDefault(); (buttons[index - 1] || search).focus();
    } else if (event.key === 'Enter' && event.target === search && buttons.length) {
      event.preventDefault(); buttons[0].click();
    }
  };
  draw();
  showDialog(l("Tìm trong hệ thống", "Search the workspace"), dialog);
  search.focus();
}
document.addEventListener('keydown', event => {
  if (event.key !== '/' || event.altKey || event.ctrlKey || event.metaKey ||
      event.defaultPrevented || !state.me || document.querySelector('dialog[open]') ||
      event.target.closest?.('input,select,textarea,[contenteditable="true"]')) return;
  event.preventDefault();
  globalSearch();
});
const e = (tag, text = "", cls = "") => {
  const n = document.createElement(tag);
  if (text instanceof Node) n.append(text);
  else n.textContent = text;
  n.className = cls;
  return n;
};
const add = (parent, ...children) => {
  parent.append(...children.filter(Boolean));
  return parent;
};
const div = (cls, ...children) => add(e("div", "", cls), ...children);
const p = (text, cls = "muted") => e("p", text, cls);
const btn = (text, action, cls = "") => {
  const n = e("button", text, cls);
  n.type = "button";
  n.onclick = () =>
    run(async () => {
      n.disabled = true;
      try {
        await action();
      } finally {
        n.disabled = false;
      }
    });
  return n;
};
const badge = (text, kind = "") => e("span", t(text), "badge " + kind);
const status = (value) =>
  badge(
    t(value),
    [
      "CONNECTED",
      "VERIFIED",
      "resolved",
      "closed",
      "pass",
      "online",
      "GOOD",
    ].includes(value)
      ? "good"
      : ["critical", "fail", "FAILED", "ERROR", "offline"].includes(value)
        ? "bad"
        : "warn",
  );
const card = (title, ...children) => {
  const panel = div("card", title ? e("h2", title) : null, ...children);
  return title ? addPanelExpansion(panel, title) : panel;
};
const raw = (title, value) =>
  add(
    e("details"),
    e("summary", title),
    e("pre", JSON.stringify(value, null, 2)),
  );
function link(text, url) {
  const a = e("a", text);
  if (/^https:\/\//.test(url)) {
    a.href = url;
    a.target = "_blank";
    a.rel = "noreferrer noopener";
  }
  return a;
}
function input(type = "text", value = "") {
  const n = e("input");
  n.type = type;
  n.value = value ?? "";
  return n;
}
function select(options, value = "") {
  const n = e("select");
  for (const [id, label] of options) {
    const o = e("option", label);
    o.value = id;
    n.append(o);
  }
  n.value = value;
  if (n.selectedIndex < 0 && options.length) n.selectedIndex = 0;
  return n;
}
let fieldSequence = 0;
const field = (label, control) => {
  const caption = e("span", label);
  caption.id = `field-label-${++fieldSequence}`;
  // Explicit labelling excludes a select's options from its accessible name.
  control.setAttribute("aria-labelledby", caption.id);
  return add(e("label", "", "field"), caption, control);
};
const fact = (label, value) =>
  div("fact", e("span", label), e("b", value ?? "—"));
function notice(vi, en, warn = false) {
  return e("div", l(vi, en), "notice" + (warn ? " warning" : ""));
}
function empty(title, description, action) {
  return div(
    "empty",
    div("empty-icon", icon("database")),
    e("h2", title),
    p(description),
    action,
  );
}
function toast(text, tone = "") {
  toastRegion.dataset.tone = tone;
  toastRegion.textContent = text;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => {
    toastRegion.textContent = "";
    delete toastRegion.dataset.tone;
  }, 9000);
}
async function run(action) {
  try {
    await action();
  } catch (err) {
    toast(
      err.message ||
        l("Không hoàn tất thao tác.", "Could not complete the action."),
    );
  }
}
async function api(path, body, method) {
  const options = { credentials: "same-origin", headers: {} };
  if (method !== undefined && !["GET", "POST", "DELETE"].includes(method)) throw new Error("unsupported_request_method");
  if (body !== undefined || (method && method !== "GET")) {
    options.method = method || "POST";
    options.headers = {
      "Content-Type": "application/json",
      "X-CSRF-Token": state.csrf,
    };
    if (body !== undefined) options.body = JSON.stringify(body);
  }
  const response = await fetch("/api" + path, options);
  let result;
  try {
    result = await response.json();
  } catch {
    throw new Error(l("Không đọc được phản hồi.", "Invalid server response."));
  }
  if (!response.ok) {
    if (response.status === 401 && path != "/login") {
      ++loadRequest;
      state.me = null;
      state.csrf = "";
      showLogin();
    }
    const error = new Error(
      errorText(result.error || result.detail || "request_failed"),
    );
    error.status = response.status;
    error.code = typeof result.detail === 'string' ? result.detail : result.error;
    const retryAfter = response.headers.get('Retry-After');
    if (retryAfter && /^\d{1,3}$/.test(retryAfter)) error.retryAfterSeconds = Number(retryAfter);
    // Display owners project only the bounded diagnostic schema, never raw
    // vendor messages/response bodies. Existing human error semantics stay put.
    error.diagnostic = result.diagnostic;
    throw error;
  }
  return result;
}
async function download(path, name) {
  const r = await fetch("/api" + path, { credentials: "same-origin" });
  if (!r.ok) throw new Error(l("Không xuất được dữ liệu.", "Export failed."));
  const url = URL.createObjectURL(await r.blob());
  const a = e("a");
  a.href = url;
  a.download = name;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
  if (r.headers.get("X-Data-Truncated") === "true")
    toast(
      l(
        "Dữ liệu vượt giới hạn xuất. Thu hẹp khoảng thời gian.",
        "Export limit reached. Narrow the date range.",
      ),
    );
}
const admin = () =>
  state.me?.user.role === "Administrator" &&
  state.me.user.site_ids.includes("*");
const operator = () => state.me?.user.role !== "Viewer";
const siteName = (id) => state.fleet.sites.find((s) => s.id === id)?.name || id;
function siteScopeOptions() {
  const counts = new Map();
  const entries = state.fleet.sites.map(site => {
    const label = [site.name, site.vendor].filter(Boolean).join(' · ');
    counts.set(label, (counts.get(label) || 0) + 1);
    return [site.id, label];
  });
  const ordinals = new Map();
  return entries.map(([id, label]) => {
    if (counts.get(label) < 2) return [id, label];
    const ordinal = (ordinals.get(label) || 0) + 1;
    ordinals.set(label, ordinal);
    return [id, label + ' · ' + l('Mục ', 'Entry ') + number(ordinal, 0)];
  });
}
const sites = () =>
  state.fleet.sites.filter((s) => !state.site || s.id === state.site);
const devices = () =>
  state.fleet.devices.filter((d) => !state.site || d.site_id === state.site);
const records = (kind) =>
  (state.ops[kind] || []).filter(
    (r) => !state.site || r.site_id === state.site,
  );
const siteSelect = (value) =>
  select(
    siteScopeOptions(),
    value || state.site,
  );
function showDialog(title, ...children) {
  $("#dialog-close").setAttribute("aria-label", l("Đóng", "Close"));
  const heading = $("#dialog-title");
  heading.textContent = title;
  heading.classList.toggle('device-title', children[0]?.classList?.contains('device-dialog-content') === true);
  $("#dialog-content").replaceChildren(...children);
  if (!$("#dialog").open) $("#dialog").showModal();
}
function closeDialog() {
  if ($("#dialog").open) $("#dialog").close();
  else closeSidePanel();
  $("#dialog-content").replaceChildren();
}
$("#dialog-close").onclick = closeDialog;
$("#dialog").addEventListener("close", () => {
  // The close event is queued. A successful form can already have reopened
  // this shared dialog with a one-time receipt before the old event arrives.
  if (!$("#dialog").open) $("#dialog-content").replaceChildren();
});
function form(onSubmit, label = t("save"), cancel = closeDialog) {
  const f = e("form", "", "form"),
    error = e("div", "", "error");
  error.setAttribute("role", "alert");
  const submit = e("button", label, "primary");
  submit.type = "submit";
  f.finish = (...children) =>
    add(
      f,
      ...children,
      error,
      div("form-actions", btn(t("cancel"), cancel, 'dialog-cancel'), submit),
    );
  f.onsubmit = async (event) => {
    event.preventDefault();
    if (!f.reportValidity()) return;
    const workspace = $("#content");
    const controls = [...(workspace?.querySelectorAll('input,select,textarea,button') || [])]
      .map(node => [node, node.disabled]);
    submit.disabled = true;
    controls.forEach(([node]) => { node.disabled = true; });
    if (workspace) { workspace.inert = true; workspace.setAttribute('aria-busy', 'true'); }
    error.textContent = "";
    try {
      await onSubmit();
    } catch (err) {
      error.textContent = err.message;
    } finally {
      submit.disabled = false;
      controls.forEach(([node, disabled]) => { if (node.isConnected) node.disabled = disabled; });
      if (workspace) { workspace.inert = false; workspace.removeAttribute('aria-busy'); }
    }
  };
  return f;
}
function languagePicker() {
  const el = select(
    [
      ["vi", "Tiếng Việt"],
      ["en", "English"],
    ],
    language,
  );
  el.className = "language";
  el.setAttribute("aria-label", "Language / Ngôn ngữ");
  el.onchange = () => {
    setLanguage(el.value);
    closeDialog();
    if (state.me) run(render);
    else showLogin();
  };
  return el;
}
function brand() {
  return div(
    "brand",
    e("span", "", "brand-icon"),
    div("brand-copy", e("span", "SolarOne")),
  );
}
const themeKey = 'solarone-appearance';
let appearance = 'light';
try { if (localStorage.getItem(themeKey) === 'dark') appearance = 'dark'; } catch { /* Browser preference only. */ }
document.documentElement.dataset.theme = appearance;

function appearancePicker() {
  const picker = select([['light', ''], ['dark', '']], appearance);
  const control = field('', picker);
  function translate() {
    control.firstElementChild.textContent = l('Giao diện', 'Appearance');
    picker.options[0].textContent = l('Sáng', 'Light');
    picker.options[1].textContent = l('Tối', 'Dark');
  }
  picker.onchange = () => {
    appearance = picker.value;
    document.documentElement.dataset.theme = appearance;
    try { localStorage.setItem(themeKey, appearance); } catch { /* Keep the in-memory preference. */ }
  };
  translate();
  return {control, translate};
}
function accountMenu() {
  showDialog(l('Tài khoản', 'Account'),
    div('stack account-menu',
      e('strong', state.me.user.id),
      appearancePicker().control,
      div('account-mobile-tools',
        btn(l('Tìm kiếm toàn hệ thống', 'Search workspace'), () => globalSearch(), 'secondary'),
        btn(l('Thông báo', 'Notifications'), () => {
          closeDialog();
          return go('overview', '', 'inbox');
        }, 'secondary')),
      div('row',
        btn(l('Trợ giúp và cài đặt', 'Help and settings'), settingsMenu, 'secondary'),
        btn(l('Đăng xuất', 'Sign out'), () => { closeDialog(); return logout(); }))));
}
function table(headers, rows, {responsiveRecords = false} = {}) {
  const table = e("table");
  const tr = e("tr");
  headers.forEach((h) => {
    const header = e("th", h);
    header.scope = 'col';
    tr.append(header);
  });
  add(table, add(e("thead", "", responsiveRecords ? "record-header" : ""), tr));
  const body = e("tbody");
  for (const row of rows) {
    const tr = e("tr", "", responsiveRecords ? "record-row" : "");
    for (const [index, cell] of row.entries()) {
      const td = e("td");
      if (responsiveRecords) td.dataset.label = headers[index];
      // Reserve the final action column's intrinsic width without preventing
      // descriptive cells, equipment names or specialized tables from wrapping.
      if (index === headers.length - 1 && (cell instanceof HTMLButtonElement ||
          (cell instanceof HTMLElement && cell.matches('.row') && cell.children.length &&
            [...cell.children].every(child => child instanceof HTMLButtonElement)))) {
        td.classList.add('table-action-cell');
      }
      td.append(
        cell instanceof Node ? cell : document.createTextNode(cell ?? "—"),
      );
      tr.append(td);
    }
    body.append(tr);
  }
  if (!rows.length) {
    const cell=e('td','','table-empty');cell.colSpan=headers.length;
    cell.append(icon('database'),e('span',t('noData')));
    body.append(add(e('tr'),cell));
  }
  table.append(body);
  const viewport = div(responsiveRecords ? 'table-scroll responsive-record-table' : 'table-scroll', table);
  if (rows.length) {
    const sizeObserver = e('solar-table-viewport');
    sizeObserver.label = l('Bảng cuộn ngang', 'Horizontally scrollable table');
    return add(viewport, sizeObserver);
  }
  return viewport;
}
if (!customElements.get('solar-table-viewport')) {
  customElements.define('solar-table-viewport', class extends HTMLElement {
    connectedCallback() {
      const viewport = this.parentElement;
      if (viewport.classList.contains('wide-table')) return;
      this.observer = new ResizeObserver(() => {
        if (viewport.classList.contains('wide-table')) {
          this.observer.disconnect();
          return;
        }
        const scrollable = viewport.scrollWidth > viewport.clientWidth + 1;
        viewport.toggleAttribute('data-scrollable', scrollable);
        if (scrollable) {
          viewport.tabIndex = 0;
          viewport.setAttribute('role','group');
          viewport.setAttribute('aria-label',this.label);
        } else {
          for (const attribute of ['tabindex','role','aria-label']) viewport.removeAttribute(attribute);
        }
      });
      this.observer.observe(viewport);
      this.observer.observe(viewport.firstElementChild);
    }
    disconnectedCallback() { this.observer?.disconnect(); }
  });
}
function tabs(options, current, change) {
  const root = e("div", "", "tabs");
  root.setAttribute("role", "tablist");
  for (const [key, label] of options) {
    const b = btn(label, () => change(key), key === current ? "active" : "");
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", String(key === current));
    root.append(b);
  }
  root.onkeydown=event=>{
    if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key))return;
    const buttons=[...root.querySelectorAll('[role="tab"]')],index=buttons.indexOf(document.activeElement);
    if(index<0)return;event.preventDefault();
    const next=event.key==='Home'?0:event.key==='End'?buttons.length-1:(index+(['ArrowRight','ArrowDown'].includes(event.key)?1:-1)+buttons.length)%buttons.length;
    buttons[next].focus();
  };
  return root;
}
function revealActiveTabs(root) {
  // Scroll only the tab strip; never move the page or steal keyboard focus.
  requestAnimationFrame(() => {
    if (!root.isConnected) return;
    for (const strip of root.querySelectorAll('.tabs, .overview-subtabs')) {
      const active = strip.querySelector('[aria-selected="true"], .active');
      if (!active) continue;
      const bounds = strip.getBoundingClientRect(), selected = active.getBoundingClientRect();
      if (selected.left < bounds.left) strip.scrollLeft -= bounds.left - selected.left + 8;
      else if (selected.right > bounds.right) strip.scrollLeft += selected.right - bounds.right + 8;
    }
  });
}
function kpis(items) {
  return div(
    "kpis",
    ...items.map(([glyph, label, value, action]) => {
      const tile = action ? btn('', action, 'card kpi kpi-action') : div('card kpi');
      tile.append(
        div('icon', icon(({'⌂':'home','▤':'device','△':'alert','◷':'clock','↻':'refresh','✓':'check','!':'alert'})[glyph] || glyph)),
        div('', e('span', label), e('strong', value)));
      if (action) tile.append(icon('chevronRight'));
      return tile;
    }),
  );
}
function searchable(headers, items, build, filters = []) {
  const q = input("search"),
    v = select([
      ["", l("Tất cả hãng", "All vendors")],
      ...[
        ...new Set(
          items.map((x) => x.identity?.vendor || x.vendor).filter(Boolean),
        ),
      ].map((x) => [x, x]),
    ]);
  q.placeholder = t("search");
  q.setAttribute("aria-label", t("search"));
  v.setAttribute("aria-label", t("vendor"));
  const out = div(""),
    info = e("p", "", "small muted"),
    pager = div("row between");
  let page = 0;
  function draw() {
    let found = items.filter(
      (x) =>
        (!v.value || (x.identity?.vendor || x.vendor) === v.value) &&
        JSON.stringify([
          x.name,
          x.vendor_id,
          x.identity?.vendor,
          x.customer,
          x.address,
          x.vendor,
        ])
          .toLocaleLowerCase()
          .includes(q.value.toLocaleLowerCase()),
    );
    const size = 15;
    page = Math.min(page, Math.max(0, Math.ceil(found.length / size) - 1));
    out.replaceChildren(
      found.length
        ? table(headers, found.slice(page * size, (page + 1) * size).map(build))
        : empty(
            t("noData"),
            l(
              "Thử thay đổi bộ lọc hoặc thêm kết nối.",
              "Try changing filters or adding a connection.",
            ),
          ),
    );
    info.textContent = l("Số kết quả: ", "Results: ") + found.length;
    const prev = btn("←", () => {
        page--;
        draw();
      }),
      next = btn("→", () => {
        page++;
        draw();
      });
    prev.disabled = page === 0;
    next.disabled = (page + 1) * size >= found.length;
    prev.setAttribute("aria-label", l("Trang trước", "Previous page"));
    next.setAttribute("aria-label", l("Trang sau", "Next page"));
    pager.replaceChildren(
      info,
      div(
        "row",
        prev,
        e(
          "span",
          `${page + 1} / ${Math.max(1, Math.ceil(found.length / size))}`,
        ),
        next,
      ),
    );
  }
  q.oninput = () => {
    page = 0;
    draw();
  };
  v.onchange = () => {
    page = 0;
    draw();
  };
  draw();
  return div("stack", div("toolbar", q, v, ...filters), out, pager);
}
function showLogin() {
  live.stop();
  livePending = false;
  clearTimeout(liveTimer);
  closeSidePanel();
  // An initial /me rejection and its caller can both request this view.
  // Preserve any credentials the user has already begun entering.
  if ($("#root .login")) return;
  $(".skip-link").textContent = l("Tới nội dung chính", "Skip to content");
  closeDialog();
  const user = input(),
    password = input("password");
  user.required = password.required = true;
  user.id = "solarone-login-username";
  user.name = user.autocomplete = "username";
  password.id = "solarone-login-password";
  password.name = "password";
  password.autocomplete = "current-password";
  user.maxLength = 100;
  password.maxLength = 256;
  const f = form(
    async () => {
      await api("/login", { username: user.value, password: password.value });
      password.value = "";
      if (await load()) await render();
    },
    l("Vào không gian làm việc →", "Open workspace →"),
  );
  f.id = "solarone-login";
  f.method = "post";
  f.finish(
    field(l("Tài khoản cục bộ", "Local account"), user),
    field(t("password"), password),
  );
  f.querySelector(".form-actions button").remove();
  const languageSelect = languagePicker();
  const theme = appearancePicker();
  const title = e('h1'), help = p('');
  const accountCaption = f.querySelector('label:first-of-type span');
  const passwordCaption = f.querySelector('label:nth-of-type(2) span');
  const submit = f.querySelector('button[type="submit"]');
  function translateLogin() {
    document.documentElement.lang = language;
    $('.skip-link').textContent = l('Tới nội dung chính', 'Skip to content');
    title.textContent = l('Đăng nhập SolarOne', 'Sign in to SolarOne');
    help.textContent = l('Dùng tài khoản cục bộ được quản trị viên cấp.', 'Use the local account provided by your administrator.');
    accountCaption.textContent = l('Tài khoản cục bộ', 'Local account');
    passwordCaption.textContent = t('password');
    submit.textContent = l('Vào không gian làm việc →', 'Open workspace →');
    theme.translate();
  }
  languageSelect.onchange = () => {
    setLanguage(languageSelect.value);
    translateLogin();
  };
  translateLogin();
  const panel = e('main', '', 'login-box');
  panel.id = 'content';
  panel.tabIndex = -1;
  panel.append(div('login-card-title', title, help), f);
  const masthead = e('header', '', 'login-masthead');
  masthead.append(brand(), div('login-preferences', languageSelect, theme.control));
  const art = div('login-solar-pattern');
  art.setAttribute('aria-hidden', 'true');
  $("#root").replaceChildren(div('login solarone-login-layout', masthead, art, panel));
}
let livePending = false,
  liveBusy = false,
  liveTimer;
let fleetDirectoryTimer, fleetDirectoryRevision = 0, fleetDirectoryCommit = 0, fleetDirectoryRead;
function readDirectoryFleet() {
  // Share only the in-flight local GET for this authenticated session.
  if (fleetDirectoryRead?.session === state.me && fleetDirectoryRead.revision === fleetDirectoryRevision) {
    return fleetDirectoryRead.promise;
  }
  const request = {session: state.me, revision: fleetDirectoryRevision, promise: api('/fleet')};
  fleetDirectoryRead = request;
  const clear = () => { if (fleetDirectoryRead === request) fleetDirectoryRead = null; };
  request.promise.then(clear, clear);
  return request.promise;
}
function updateScopeOptions() {
  const control = document.querySelector('.topbar .scope select');
  if (!control || document.activeElement === control) return;
  const options = [['', t('all')], ...siteScopeOptions()];
  if (options.length === control.options.length && options.every(([id, label], index) =>
    control.options[index].value === id && control.options[index].textContent === label)) return;
  control.replaceChildren(...select(options, state.site).children);
  control.value = state.site;
}
function queueFleetDirectoryUpdate() {
  if (!state.me || document.hidden) return;
  const revision = ++fleetDirectoryRevision;
  clearTimeout(fleetDirectoryTimer);
  fleetDirectoryTimer = setTimeout(async () => {
    const session = state.me, request = loadRequest;
    if (!session || document.hidden) return;
    try {
      const fleet = await readDirectoryFleet();
      if (state.me !== session || request !== loadRequest || revision !== fleetDirectoryRevision ||
          document.hidden || !Array.isArray(fleet?.sites) || !Array.isArray(fleet?.devices)) return;
      state.fleet = fleet;
      ++fleetDirectoryCommit;
      if (state.site && !fleet.sites.some(site => site.id === state.site)) {
        state.site = '';
        closeDialog();
        await render();
        return;
      }
      updateScopeOptions();
      if (fleet.sites.length && document.querySelector('[data-system-awaiting-plant]')) await render();
    } catch {
      // Keep the last scoped directory on transient failure. The stream or a
      // visibility change can retry, and the API handles a lost session.
    }
  }, 1000);
}
const streamLabel = value => ({
  CONNECTED: l('Đã kết nối cập nhật màn hình', 'Screen updates connected'),
  CONNECTING: l('Đang kết nối cập nhật', 'Connecting screen updates'),
  DISCONNECTED: l('Đang kết nối lại', 'Reconnecting screen updates'),
  REAUTHENTICATE: l('Cần đăng nhập lại', 'Sign in again for updates'),
}[value] || l('Kết nối cập nhật', 'Update connection'));
function updateStreamLabel(node, value) {
  node.textContent = streamLabel(value);
  node.dataset.state = value || 'UNKNOWN';
}
const live = createLiveFeed({
  authenticated: () => Boolean(state.me),
  ready: packet => {
    queueFleetDirectoryUpdate();
    document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: packet}));
    // A reconnect can have only a heartbeat when no retained invalidation is
    // left. Re-read the local fleet too, with the same form/focus guards.
    livePending = true;
    queueLiveUpdate();
  },
  status: (value) => {
    state.streamStatus = value;
    const label = document.querySelector(".stream-status");
    if (label) updateStreamLabel(label, value);
  },
  changed: packet => {
    // Mounted system/map owners project new readings without replacing active
    // inputs, selection or a provider iframe. Other routes keep their existing
    // form-aware whole-workspace refresh policy.
    if (packet?.type === 'reset' || packet?.changes?.some(change => change.topic === 'plants')) {
      queueFleetDirectoryUpdate();
    }
    if (packet) document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: packet}));
    livePending = true;
    queueLiveUpdate();
  },
});
function queueLiveUpdate() {
  clearTimeout(liveTimer);
  liveTimer = setTimeout(updateLive, 1000);
}
async function updateLive() {
  if (!livePending || !state.me || liveBusy) return;
  // Inventory owns scoped, in-place local snapshots even while filters or its
  // task chooser have focus. Avoid a second GET and whole-shell replacement.
  if ((state.page === 'devices' && state.section === 'main' &&
      document.querySelector('.device-inventory-live-owner')) ||
      (state.page === 'overview' && !state.site && document.querySelector('[data-fleet-directory-live]'))) {
    livePending = false;
    return;
  }
  if (
    document.hidden ||
    expandedPanel() ||
    document.querySelector("dialog[open]") ||
    document.activeElement?.matches("input,select,textarea,.overview-data-notices summary") ||
    (state.page === 'devices' && state.tab) ||
    (state.page === 'overview' && !['', 'overview'].includes(state.tab)) ||
    !["overview", "devices"].includes(state.page) ||
    state.section !== "main"
  ) {
    return; // Manual workspaces keep their inputs; refresh is explicit there.
  }
  livePending = false;
  liveBusy = true;
  const epochBeforeLoad=state.epoch;
  try {
    const loaded = await load();
    // A fullscreen diagram is a reading snapshot. Keep its DOM and freshness
    // timer intact if a stream refresh started just before entering fullscreen.
    if (!loaded || document.hidden || expandedPanel() || state.epoch !== epochBeforeLoad || document.querySelector('dialog[open]') || document.activeElement?.matches('input,select,textarea,.overview-data-notices summary')) {
      livePending = true;
      return;
    }
    await render({preserveScroll:true});
  } catch {
    /* Existing API handler owns session errors. */
  } finally {
    liveBusy = false;
    // A visibility/focus/stream event can arrive while this request is busy.
    // Retry once after it settles; blocked workspaces keep their pending flag.
    if (livePending) queueLiveUpdate();
  }
}
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) {
    livePending = true;
    updateLive();
    queueFleetDirectoryUpdate();
  }
});
document.addEventListener('focusout', () => { if (livePending) queueLiveUpdate(); });
document.addEventListener('close', () => { if (livePending) queueLiveUpdate(); }, true);
document.addEventListener("panel-expansion-change", () => {
  if (!expandedPanel()) updateLive();
});
window.addEventListener("beforeunload", () => live.stop());
let restoredScopeFor = null;
let loadRequest = 0;
const scopeKey = () => 'solar-fleet-scope:' + state.me.user.id;
const sidebarPreferences = new Map();
const sidebarPreferenceKey = user => 'solar-fleet-sidebar-collapsed:' + user;
function sidebarCollapsed() {
  const user = state.me?.user?.id;
  if (!user) return false;
  if (!sidebarPreferences.has(user)) {
    let collapsed = false;
    try { collapsed = localStorage.getItem(sidebarPreferenceKey(user)) === 'true'; }
    catch { /* Keep an in-memory preference when storage is unavailable. */ }
    sidebarPreferences.set(user, collapsed);
  }
  return sidebarPreferences.get(user);
}
function rememberSidebar(collapsed) {
  const user = state.me?.user?.id;
  if (!user) return;
  sidebarPreferences.set(user, collapsed);
  try { localStorage.setItem(sidebarPreferenceKey(user), String(collapsed)); }
  catch { /* A layout preference must never block navigation. */ }
}
async function load() {
  const request = ++loadRequest, epoch = state.epoch, site = state.site;
  const current = () => request === loadRequest && epoch === state.epoch && site === state.site;
  const me = await api("/me");
  if (!current()) return false;
  const directoryCommit = fleetDirectoryCommit;
  const [fleet, ops, providers, work] = await Promise.all([
    api("/fleet"),
    api("/operations"),
    api("/providers"),
    api("/workbench"),
  ]);
  if (!current()) return false;
  if (directoryCommit === fleetDirectoryCommit) state.fleet = fleet;
  Object.assign(state, {me, csrf: me.csrf, ops, providers, work});
  live.start();
  if (restoredScopeFor !== state.me.user.id) {
    try { state.site = sessionStorage.getItem(scopeKey()) || ''; } catch { /* Storage can be disabled. */ }
    restoredScopeFor = state.me.user.id;
  }
  if (state.site && !state.fleet.sites.some((s) => s.id === state.site))
    state.site = "";
  return true;
}
async function go(page, tab = "", section = "main") {
  if (page === 'devices') [section, tab] = deviceWorkspaceRoute(section, tab);
  state.section = section;
  state.page = page;
  state.tab = tab;
  const nextHash = '#' + routeHash();
  if (nextHash !== location.hash) history.pushState(null, '', nextHash);
  await render();
}
async function openPlant(siteId, tab = 'overview') {
  if (!state.fleet.sites.some(site => site.id === siteId)) return;
  state.plantReturn = state.page === 'plants' && state.section === 'main' ? 'directory' : 'fleet';
  state.site = siteId;
  await go('overview', tab);
  if (state.site === siteId && state.tab === tab) {
    window.scrollTo(0, 0);
    const heading = document.querySelector('.site-heading h1');
    if (heading) { heading.tabIndex = -1; heading.focus({preventScroll:true}); }
  }
}

async function showAllPlants() {
  const atPlant = state.page === 'overview' && state.site;
  const returnTo = atPlant ? state.plantReturn : null;
  state.site = "";
  delete state.plantReturn;
  if (returnTo === 'directory') return go('plants');
  if (state.page === 'overview') return go('overview');
  await render();
}
async function refresh() {
  if (await load()) await render();
}
async function refreshReadings() {
  const context = [state.epoch, state.page, state.section, state.tab, state.site, state.me?.user?.id];
  const result = await requestLatestReadings(api, state.site ? {site_id: state.site} : {});
  // A completed source read must not pull the user back to an earlier scope.
  if (context.some((value, index) => value !== [state.epoch, state.page, state.section,
      state.tab, state.site, state.me?.user?.id][index])) return;
  if (document.querySelector('solar-system-reading-refresh') &&
      (state.page === 'topology' || state.page === 'plants' ||
       (state.page === 'overview' && !state.site && document.querySelector('[data-fleet-directory-live]')) ||
       (state.page === 'devices' && document.querySelector('.device-inventory-live-owner')))) {
    queueFleetDirectoryUpdate();
    document.dispatchEvent(new CustomEvent('solar-readings-ready', {detail: {type:'reset', site_id:state.site || null}}));
  } else await refresh();
  toast(refreshReadingMessage(result));
}
function findActiveNavEntry(entries, state) {
  const p = state.page;
  const s = state.section;
  const t = state.tab;
  const isMaintenance = p === "incidents" && (s === "health" || maintenanceSections.has(s));

  return entries.find(([page, section, tab]) => {
    if (page !== p) return false;
    if (p === "overview") return true;
    if (p === "topology") return true;
    if (p === "devices") return true;
    if (p === "plants") {
      if (section === "map") return s === "map";
      return s !== "map";
    }
    if (p === "operations") {
      if (tab === "journal") return t === "journal";
      if (tab === "schedules") return t === "schedules" || s === "schedules" || s === "schedule-plans";
      if (tab === "rules") {
        return ["rules", "dispatch", "ems", "optimization", "balancing", "heatpump", "grid_code", "dlm"].includes(t) || s === "rules";
      }
      if (tab === "control") {
        return t === "control" || s === "control" || (!t && s === "main") || !["journal", "schedules", "rules"].includes(t);
      }
      return false;
    }
    if (p === "incidents") {
      if (section === "health") return isMaintenance;
      return !isMaintenance;
    }
    if (p === "reports") {
      if (section === "station-report") return reportSections.has(s) || t === "analytics";
      return !reportSections.has(s) && t !== "analytics";
    }
    if (p === "settings") {
      if (tab === "users") return t === "users";
      return t !== "users";
    }
    return section === s && tab === t;
  });
}

async function render({preserveScroll=false}={}) {
  const restoreDeviceTab = !preserveScroll && !!document.activeElement?.closest('.device-workspace-tabs > button');
  if (!preserveScroll) closeSidePanel();
  try { sessionStorage.setItem(scopeKey(), state.site); } catch { /* Nonessential preference only. */ }
  const scopeEntry = {user: state.me.user.id, site: state.site, plantReturn: state.plantReturn || null};
  const priorScope = history.state?.solarOne;
  if (priorScope?.user !== scopeEntry.user || priorScope?.site !== scopeEntry.site ||
      priorScope?.plantReturn !== scopeEntry.plantReturn) {
    history.replaceState({...history.state, solarOne: scopeEntry}, '');
  }
  $(".skip-link").textContent = l("Tới nội dung chính", "Skip to content");
  const epoch = ++state.epoch;
  document.documentElement.lang = language;
  document.title = `${t(state.page)} · SolarOne`;
  const nav = e("nav");
  nav.id = 'workspace-navigation';
  nav.setAttribute("aria-label", l("Điều hướng chính", "Main navigation"));
  const entries = navigation();
  const active = findActiveNavEntry(entries, state);
  const schedulePeriod = isScheduledPeriod(state);
  const scheduleList = state.page === 'reports' && state.section === 'report-schedules';
  const privateSchedules = scheduleList || schedulePeriod;
  const groups = new Map([
    [0, l('Giám sát', 'Monitoring')],
    [5, l('Vận hành', 'Operations')],
    [13, l('Quản trị', 'Administration')],
  ]);
  entries.forEach((entry, index) => {
    if (groups.has(index)) nav.append(e('span', groups.get(index), 'sidebar-group-name'));
    const [page, section, tab, label, symbol] = entry;
    const selected = entry === active;
    const b = btn("", () => go(page, tab, section), selected ? "active" : "");
    add(b, icon(symbol), e("span", label, 'sidebar-nav-label'));
    b.setAttribute('aria-label', label);
    b.title = label;
    if (selected) b.setAttribute("aria-current", "page");
    nav.append(b);
  });
  const scope = select(
    [["", t("all")], ...siteScopeOptions()],
    state.site,
  );
  scope.setAttribute("aria-label", l("Phạm vi nhà máy", "Plant scope"));
  scope.onblur = () => queueMicrotask(updateScopeOptions);
  scope.onchange = () =>
    run(async () => {
      if (scope.value === state.site) return;
      history.pushState(null, '', location.hash || '#'+routeHash());
      state.site = scope.value;
      delete state.plantReturn;
      await render();
    });
  const content = e("section");
  content.id = "content";
  content.tabIndex = -1;
  const headings = {
    overview: l(
      "Sản lượng, tình trạng dữ liệu và cảnh báo theo nhà máy.",
      "Generation, data status and alerts by plant.",
    ),
    plants: l(
      "Quản lý nhà máy và khách hàng tập trung.",
      "Manage your plants and customers in one place.",
    ),
    topology: l(
      "Xem thiết bị, phân cấp và các kết nối đã khai báo.",
      "Explore equipment, reported hierarchy and recorded connections.",
    ),
    devices: l(
      "Xem số đo, tình trạng và kết nối theo thiết bị.",
      "Review readings, status and connections by device.",
    ),
    operations: l(
      "Thiết lập có kiểm tra. Kết quả có truy vết.",
      "Review settings and track their outcomes.",
    ),
    incidents: l(
      "Báo động từ hãng và sự cố nội bộ.",
      "Vendor alarms and internal incidents.",
    ),
    reports: l(
      "Dữ liệu có nguồn, đúng đơn vị và thời gian.",
      "Traceable data with explicit units and timestamps.",
    ),
    settings: l(
      "Kết nối hệ thống và quản lý quyền truy cập.",
      "Connect systems and manage access.",
    ),
  };
  const accountPage =
    state.page === "settings" &&
    state.section === "main" &&
    ["", "connections"].includes(state.tab);
  const routeTitle = {
    'operations/rollouts': l('Cấu hình hàng loạt','Bulk configuration'),
    'operations/handover': l('Kiểm tra & bàn giao','Inspection & handover'),
    'operations/schedule-plans': l('Kiểm tra lịch theo thiết bị','Equipment schedule checks'),
    'devices/network_profile': l('Bộ thu thập & mạng','Collectors & network'),
    'devices/document': l('Tài liệu thiết bị','Equipment documents'),
    'devices/firmware_request': l('Yêu cầu nâng cấp phần mềm','Firmware requests'),
    'incidents/playbooks': l('Hướng dẫn xử lý sự cố','Incident playbooks'),
    'incidents/sla': l('Thời hạn phản hồi & xử lý','Response & resolution targets'),
    'settings/main/site_config': l('Cấu hình nhà máy','Plant settings'),
    'settings/main/device_onboarding': l('Liên kết thiết bị mới','Link new equipment'),
    'settings/main/security': l('Nhật ký bảo mật','Security journal'),
    'settings/main/maps': l('Bản đồ', 'Maps'),
    'reports/report-schedules': l('Lịch báo cáo','Report schedules'),
    'settings/source_policy': l('Chính sách nguồn dữ liệu','Data source policies'),
    'settings/notification_policy': l('Chính sách thông báo','Notification policies'),
  }[state.page+'/'+state.section+(state.section==='main'&&state.tab?'/'+state.tab:'')];
  const heading = routeTitle || (accountPage
    ? l("Tài khoản hãng & thông tin truy cập", "Vendor accounts & access")
    : ownsDataWorkspaceRoute(state)
      ? l("Dữ liệu & kết nối", "Data & connections")
      : active?.[3] || t(state.page));
  const streamStatus = e('span', '', 'stream-status muted small');
  updateStreamLabel(streamStatus, state.streamStatus);
  document.title = `${heading} · SolarOne`;
  const reportsAnalyticsPage =
    state.page === "reports" && reportSections.has(state.section);
  const maintenancePage =
    state.page === "incidents" &&
    (state.section === "health" || maintenanceSections.has(state.section));
  const usersPage = state.page === 'settings' && state.tab === 'users';
  const specificDescription = state.page === 'reports' && state.section === 'report-schedules'
    ? l('Theo dõi các kỳ tuần và tháng đã khép.','Track closed weekly and monthly reporting periods.')
    : state.page === 'plants' && state.section === 'map'
    ? l('Theo dõi vị trí và tình trạng nhà máy trên bản đồ.','Explore plant locations and operating status on the map.')
    : usersPage
      ? l('Quản lý thành viên và phạm vi truy cập.','Manage team members and their access.')
      : ownsDataWorkspaceRoute(state)
        ? l('Theo dõi kết nối, nguồn dữ liệu và các lần đồng bộ.','Review connections, data sources and synchronization.')
        : state.page === 'operations' && state.tab === 'schedules'
          ? l('Tạo lịch vận hành và kiểm tra trước khi triển khai.','Plan operating schedules and review before deployment.')
          : state.page === 'operations' && state.tab === 'journal'
            ? l('Theo dõi thao tác và kết quả theo từng thiết bị.','Track actions and outcomes for each device.')
            : state.page === 'operations' && state.tab === 'rules'
              ? l('Thiết lập quy tắc và đánh giá các phương án vận hành.','Define rules and evaluate operating scenarios.') : null;
  const description = specificDescription || (accountPage
    ? l(
        "Quản lý các tài khoản đám mây của hãng, thông tin xác thực và quyền truy cập để đồng bộ dữ liệu về SolarOne.",
        "Manage vendor cloud accounts, credentials and access to synchronize data with SolarOne.",
      )
    : maintenancePage
      ? l(
          "Theo dõi thiết bị, lập kế hoạch và kiểm tra kết quả bảo trì.",
          "Observe equipment, plan work and review maintenance results.",
        )
      : reportsAnalyticsPage
        ? l(
            "Phân tích và so sánh dữ liệu vận hành giữa các nhà máy, thiết bị.",
            "Analyze and compare operating data across plants and equipment.",
          )
        : headings[state.page]);
  const plantWorkspace = state.site && state.page === 'overview';
  const clearScope = state.site && !plantWorkspace && !usersPage && !privateSchedules
    ? btn(l("Xem tất cả nhà máy", "Show all plants"), showAllPlants, 'link workspace-clear-scope') : null;
  const wrapper = div(
    "content-wrap" + (plantWorkspace ? ' site-content-wrap' : ''),
    plantWorkspace ? null : div(
      "page-heading",
      div("workspace-title-group", div("workspace-title-symbol",icon(active?.[4] || 'plant')),
        div("page-title", e("h1", heading), description ? p(description, 'page-description') : null)),
      div('row workspace-page-actions', accountPage
        ? btn(l("Hướng dẫn kết nối", "Connection guide"), settingsMenu)
        : btn(l("Cập nhật", "Refresh"), refresh),
          admin() && !usersPage && !privateSchedules ?
            btn(l('Lấy số liệu mới nhất', 'Fetch latest readings'), refreshReadings, 'primary') : null,
          clearScope),
    ),
  );
  wrapper.dataset.workspacePage = state.page;
  wrapper.append(content);
  const menu = btn('', () => {
    const opened = $('.shell').classList.toggle('nav-open');
    menu.setAttribute('aria-expanded', String(opened));
    if (opened) nav.querySelector('[aria-current="page"]')?.focus();
  }, 'mobile-nav-toggle');
  menu.append(icon('menu'), e('span', l('Danh mục', 'Menu')));
  menu.setAttribute('aria-controls', nav.id);
  menu.setAttribute('aria-expanded', 'false');
  nav.onkeydown = event => {
    if (event.key === 'Escape' && matchMedia('(max-width: 760px)').matches) {
      $('.shell').classList.remove('nav-open'); menu.setAttribute('aria-expanded', 'false'); menu.focus();
    }
  };
  // This local layout action keeps the mounted content, filters and focus intact.
  // It does not use the async action wrapper that temporarily disables controls.
  const collapseSidebar = e('button', '', 'sidebar-collapse-toggle');
  collapseSidebar.type = 'button';
  collapseSidebar.setAttribute('aria-controls', 'workspace-sidebar');
  function updateSidebarToggle(collapsed) {
    const label = collapsed ? l('Mở rộng thanh điều hướng', 'Expand sidebar') :
      l('Thu gọn thanh điều hướng', 'Collapse sidebar');
    collapseSidebar.setAttribute('aria-label', label);
    collapseSidebar.setAttribute('aria-expanded', String(!collapsed));
    collapseSidebar.title = label;
    collapseSidebar.replaceChildren(icon('chevronRight'));
  }
  updateSidebarToggle(sidebarCollapsed());
  collapseSidebar.onclick = () => {
    if (matchMedia('(max-width: 760px)').matches) return;
    const collapsed = !sidebarCollapsed();
    rememberSidebar(collapsed);
    nextShell.classList.toggle('sidebar-collapsed', collapsed);
    updateSidebarToggle(collapsed);
  };
  const signOut = btn('', logout);
  signOut.append(icon('power'), e('span', l('Đăng xuất', 'Sign out')));
  signOut.setAttribute('aria-label', l('Đăng xuất', 'Sign out'));
  signOut.title = l('Đăng xuất', 'Sign out');
  const sidebar = add(e('aside', '', 'sidebar'), div('sidebar-heading', brand(), collapseSidebar), nav,
    div('sidebar-bottom', div('sidebar-account', e('b', state.me.user.id), p(t(state.me.user.role))), signOut));
  sidebar.id = 'workspace-sidebar';
  const nextShell = div(
      "shell" + (sidebarCollapsed() ? ' sidebar-collapsed' : ''),
      sidebar,
      div(
        "main",
        add(
          e("header", "", "topbar"),
          menu,
          div("scope", privateSchedules ? e('span', schedulePeriod
            ? l('Nhà máy trong lịch', 'Plants in schedule')
            : l('Lịch của tài khoản', 'Account schedules'), 'badge gray') : scope),
          (() => {
            const b = btn("", () => globalSearch(), "search-trigger");
            add(
              b,
              icon("search"),
              e(
                "span",
                l(
                  "Tìm màn hình hoặc thiết bị…",
                  "Find a page or device…",
                ),
              ),
            );
            b.setAttribute(
              "aria-label",
              l("Tìm kiếm toàn hệ thống", "Search workspace"),
            );
            b.setAttribute('aria-keyshortcuts', '/');
            b.append(e('kbd', '/', 'workspace-search-key'));
            return b;
          })(),
          (() => {
            const b = btn("", () => go("overview", "", "inbox"), "icon-button");
            b.append(icon("bell"));
            b.setAttribute("aria-label", l("Thông báo", "Notifications"));
            return b;
          })(),
          (() => {
            const b = btn("", settingsMenu, "icon-button");
            b.append(icon("help"));
            b.setAttribute(
              "aria-label",
              l("Trợ giúp và cài đặt", "Help and settings"),
            );
            return b;
          })(),
          streamStatus,
          languagePicker(),
          div("avatar", e("span", state.me.user.id.slice(0, 2).toUpperCase())),
          div(
            "account",
            e("b", state.me.user.id),
            e("span", t(state.me.user.role), "muted"),
          ),
          btn(icon("chevronDown"), accountMenu, "icon-button"),
        ),
        wrapper,
      ),
    );
  const deviceNav = state.page === 'devices' ? deviceWorkspaceNavigation({state, e, go}) : null;
  const progress = e("div", l("Đang tải…", "Loading…"), "progress-loading");
  add(content, deviceNav, progress);
  if (!preserveScroll) {
    $("#root").replaceChildren(nextShell);
    if (restoreDeviceTab) deviceNav?.querySelector('[aria-pressed="true"]')?.focus({preventScroll: true});
  }
  nextShell.querySelector(".topbar>button:last-child").setAttribute(
    "aria-label",
    l("Menu tài khoản", "Account menu"),
  );
  const views = {
    overview,
    plants: plantsView,
    topology: topologyView,
    devices: devicesView,
    operations: operationsView,
    incidents: incidentsView,
    reports: reportsView,
    settings: settingsView,
  };
  try {
    const ui = {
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
      render,
      admin,
      operator,
      siteName,
      sites,
      devices,
      siteSelect,
      deviceDetail,
      toast,
      go,
      scheduleForm,
    };
    // The Devices strip owns its navigation. The workbench still owns the
    // legacy records and their existing authorization and editing actions.
    const suite = createWorkbench({...ui, tabs: deviceNav ? () => null : tabs});
    let view = await suite.wrap(state.page, views[state.page]);
    if (deviceNav && epoch === state.epoch) {
      view = renderDeviceRecords(ui, view);
      if (state.section === 'main' && state.tab === 'firmware') {
        view.append(btn(l('Yêu cầu nâng cấp phần mềm', 'Firmware requests'),
          () => go('devices', '', 'firmware_request'), 'secondary'));
      }
    }
    if (epoch === state.epoch) {
      if(preserveScroll&&(document.hidden||expandedPanel()||document.querySelector('dialog[open]')||document.activeElement?.matches('input,select,textarea'))){
        livePending=true;return;
      }
      if (preserveScroll) {
        const chart = document.querySelector('.plant-device-history[data-chart-scope]');
        const nextChart = view.querySelector('.plant-device-history[data-chart-scope]');
        if (chart && nextChart && chart.dataset.chartScope === nextChart.dataset.chartScope) {
          nextChart.replaceWith(chart);
        }
      }
      progress.replaceWith(view);
      revealActiveTabs(content);
      if(preserveScroll){
        // Keep the old layout mounted during async reads: a loading placeholder
        // would collapse the page and clamp the user's scroll position.
        const currentScroll={left:window.scrollX,top:window.scrollY};
        nextShell.classList.toggle('sidebar-collapsed', sidebarCollapsed());
        updateSidebarToggle(sidebarCollapsed());
        $("#root").replaceChildren(nextShell);
        window.scrollTo({...currentScroll,behavior:'instant'});
      }
    }
  } catch (err) {
    if (epoch === state.epoch){
      if(preserveScroll){toast(l('Chưa cập nhật được màn hình: ','Screen update unavailable: ')+err.message);return;}
      progress.replaceWith(
        empty(
          l("Chưa tải được trang", "Could not load this page"),
          err.message,
          btn(l("Thử lại", "Try again"), render),
        ),
      );
    }
  }
}
async function logout() {
  ++loadRequest;
  try { sessionStorage.removeItem(scopeKey()); } catch { /* Nonessential preference only. */ }
  restoredScopeFor = null;
  live.stop();
  await api("/logout", {});
  state.me = null;
  state.csrf = "";
  history.replaceState(null, "");
  state.site = "";
  delete state.plantEquipmentFilters;
  delete state.deviceDocumentPreferences;
  delete state.plantReturn;
  delete state.fleetDirectory;
  delete state.scheduleViewId;
  delete state.scheduleCompileId;
  showLogin();
}

async function overview() {
  if (state.site) {
    return await renderSiteOverview(state.site);
  }
  const ds = devices(),
    open = records("incident").filter(
      (r) => !["resolved", "closed"].includes(r.status),
    );
  const root = div(
    "stack fleet-overview",
    kpis([
      ["⌂", t("plants"), number(sites().length, 0), () => go("plants")],
      ["▤", t("devices"), number(ds.length, 0), () => go("devices")],
      ["△", l("Sự cố đang mở", "Open incidents"), number(open.length, 0), () => go("overview", "", "inbox")],
      [
        "◷",
        l("Cần kiểm tra dữ liệu", "Readings need attention"),
        number(ds.filter(d => d.online === false ||
          ((d.stale || d.online !== true) &&
            !(vendorReceiptFresh(d.collection_receipt) && d.collection_receipt.has_values))).length, 0),
        () => go('reports', 'diagnostics'),
      ],
    ]),
  );
  const directoryUI = {state, e, div, p, btn, badge, field, input, select, table,
    card, showDialog, closeDialog, notice, api, refresh};
  const directory = fleetPlantDirectory(directoryUI, state.fleet, open, {
    openPlant, readFleet: readDirectoryFleet,
    addPlant: admin() ? () => openPlantWizard(directoryUI, refresh) : null,
  });
  root.prepend(directory);
  const next = card(l("Bắt đầu vận hành", "Get started"));
  next.classList.add('overview-setup');
  [
    [
      l("Kết nối tài khoản hãng", "Connect vendor accounts"),
      l(
        "Tự khám phá nhà máy và thiết bị từ các tài khoản được cấp quyền.",
        "Discover plants and devices from authorized accounts.",
      ),
      "settings",
    ],
    [
      l("Sắp xếp nhà máy", "Organize plants"),
      l(
        "Thêm khách hàng, địa chỉ và múi giờ của từng công trình.",
        "Add customers, addresses and timezones for each plant.",
      ),
      "plants",
    ],
    [
      l("Kiểm tra thiết bị & dữ liệu", "Inspect devices and data"),
      l(
        "Đối chiếu model, nguồn và thời gian đo trước khi vận hành.",
        "Check model identity, sources and measurement times.",
      ),
      "devices",
    ],
  ].forEach(([title, desc, page]) =>
    next.append(
      div(
        "step",
        div(
          "",
          btn(title, () => go(page), "link"),
          p(desc),
        ),
      ),
    ),
  );
  const alerts = card(l("Việc cần chú ý", "Needs attention"));
  alerts.classList.add('overview-attention');
  if (open.length)
    alerts.append(
      ...open.slice(0, 5).map((r) =>
        div(
          "step",
          status(r.severity),
          div(
            "",
            btn(r.title, () => recordDetail("incident", r), "link"),
            p(siteName(r.site_id)),
          ),
        ),
      ),
    );
  else
    alerts.append(
      div('overview-quiet-state', icon('check'),
        e('strong', l('Chưa có sự cố được ghi nhận', 'No incidents recorded')),
        p(l('Theo các bản ghi hiện có.', 'Based on available records.'))),
      add(e('details', '', 'overview-attention-note'),
        e('summary', l('Phạm vi kiểm tra', 'Monitoring coverage')),
        p(l('Chưa có sự cố được ghi nhận. Đây không phải kết luận tất cả thiết bị đều bình thường.',
          'No incidents recorded. This does not establish that all devices are healthy.'))),
      btn(
        l("Mở trung tâm sự cố →", "Open incident center →"),
        () => go("incidents"),
        "link",
      ),
    );
  const setup = e('details', '', 'workspace-disclosure overview-setup-disclosure');
  setup.open = !sites().length;
  setup.append(e('summary', l('Thiết lập & kiểm tra hệ thống', 'System setup & checks')), next);
  if (sites().length) root.append(alerts, setup);
  else root.append(setup, alerts);
  return root;
}

async function renderSiteOverview(siteId) {
  const ctx = {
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
    refreshReadings,
    showAllPlants,
    render,
    empty,
    admin,
    operator,
    siteName,
    sites,
    devices,
    siteSelect,
    deviceDetail,
    toast,
    go,
    scheduleForm,
    siteForm,
    records,
    recordDetail,
    controlForm,
    l,
    t,
    number,
    date,
  };
  return await renderSiteOverviewWorkspace(ctx, siteId);
}

async function plantsView() {
  if (state.section === "map") {
    return await renderGisMapWorkspace({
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
      render,
      admin,
      operator,
      go,
      siteName,
      sites,
      siteForm,
    });
  }
  return await renderPlantsMainWorkspace({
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
    readFleet: readDirectoryFleet,
    download,
    showDialog,
    closeDialog,
    refresh,
    render,
    admin,
    operator,
    go,
    openPlant,
    siteName,
    sites,
    siteForm,
  });
}
async function topologyView() {
  return await renderTopologyWorkspace({
    deviceDetail,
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
    render,
    admin,
    operator,
    go,
    siteName,
    sites,
    siteForm,
  });
}
function siteForm(site) {
  const fields = {
    name: input("text", site?.name),
    customer: input("text", site?.customer),
    address: input("text", site?.address),
    timezone: input("text", site?.timezone || "Asia/Ho_Chi_Minh"),
    capacity_kwp: input("number", site?.capacity_kwp),
    latitude: input("number", site?.latitude),
    longitude: input("number", site?.longitude),
  };
  fields.name.required = true;
  fields.timezone.required = true;
  fields.name.maxLength = 160;
  fields.customer.maxLength = 160;
  fields.address.maxLength = 300;
  for (const key of ["capacity_kwp", "latitude", "longitude"])
    fields[key].step = "any";
  fields.capacity_kwp.min = "0";
  const f = form(async () => {
    const body = Object.fromEntries(
      Object.entries(fields).map(([k, v]) => [
        k,
        ["capacity_kwp", "latitude", "longitude"].includes(k)
          ? v.value === ""
            ? null
            : Number(v.value)
          : v.value,
      ]),
    );
    await api(site ? `/sites/${site.id}/profile` : "/sites", body);
    closeDialog();
    await refresh();
    toast(l("Đã lưu nhà máy.", "Plant saved."), "success");
  });
  f.finish(
    div(
      "form-grid",
      ...Object.entries(fields).map(([key, control]) =>
        field(t(key === "capacity_kwp" ? "capacity" : key), control),
      ),
    ),
  );
  showDialog(
    site
      ? l("Thông tin nhà máy", "Plant profile")
      : l("Thêm nhà máy", "Add plant"),
    f,
  );
}
async function devicesView() {
  return await renderDevicesMainWorkspace({
    state,
    e,
    add,
    div,
    p,
    btn,
    button: btn,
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
    render,
    admin,
    operator,
    go,
    siteName,
    sites,
    siteForm,
    deviceDetail,
  });
}
let deviceDialogRequest = 0;
async function deviceDetail(id, tab = 'data') {
  const request = ++deviceDialogRequest;
  const context = [state.me?.user?.id, state.site, state.page, state.section, state.tab];
  const sameContext = () => context.every((value, index) =>
    value === [state.me?.user?.id, state.site, state.page, state.section, state.tab][index]);
  const dialog = $('#dialog');
  let mount = dialog.open && $('#dialog-content > .device-dialog-content');
  const switching = mount?.dataset?.deviceId === id;
  if (!switching) {
    mount = div('device-dialog-content');
    mount.dataset.deviceId = id;
    const knownDevice = state.fleet.devices.find(device => device.id === id);
    showDialog(knownDevice?.name || knownDevice?.vendor_id || l('Thiết bị', 'Equipment'), mount);
  }
  const current = () => request === deviceDialogRequest && sameContext() && dialog.open && mount.isConnected;
  const progress = e('p', l('Đang đọc thiết bị…', 'Loading equipment…'), 'device-dialog-progress');
  progress.setAttribute('role', 'status');
  mount.querySelector('.device-dialog-progress')?.remove();
  mount.querySelector('.device-dialog-error')?.remove();
  mount.prepend(progress);
  mount.setAttribute('aria-busy', 'true');
  try {
    const result = await loadDeviceWorkspace(id, tab, current);
    if (!result || !current()) return;
    const {workspace, title} = result;
    $('#dialog-title').textContent = title;
    mount.replaceChildren(workspace);
    if (switching) workspace.querySelector('[role="tab"][aria-selected="true"]')?.focus({preventScroll:true});
  } catch (error) {
    if (!current()) return;
    const retry = div('notice warning device-dialog-error',
      p(error.message || l('Không đọc được thiết bị.', 'Could not load equipment.')),
      btn(l('Thử lại', 'Retry'), () => deviceDetail(id, tab), 'secondary'));
    retry.setAttribute('role', 'alert');
    if (readingAccessRevoked(error)) mount.replaceChildren(retry);
    else mount.prepend(retry);
  } finally {
    if (current()) {
      progress.remove();
      mount.removeAttribute('aria-busy');
    }
  }
}

async function loadDeviceWorkspace(id, tab, current) {
  const info = await api("/devices/" + encodeURIComponent(id)),
    d = info.device;
  if (!current()) return null;
  const entry = equipmentCatalog(state.fleet.devices, state.fleet.sites).find(item => item.device.id === id);
  const title = entry?.title || d.name || d.vendor_id;
  const reported = reportedIdentity({div, e, p}, info.reported_information);
  const identityDetails = e('details', '', 'device-identity-details');
  identityDetails.append(e('summary', l('Thông tin từ hãng', 'Vendor information')), reported.root);
  identityDetails.hidden = !reported.root.childElementCount;
  let currentInformation = info;
  const openInformation = (next = currentInformation) => {
    if (!next || !root.isConnected) return;
    const currentTitle = equipmentCatalog(state.fleet.devices, state.fleet.sites)
      .find(item => item.device.id === id)?.title || title;
    openEquipmentMetadata({div, e, btn, api}, next,
      {name: currentTitle, plant: siteName(next.device.site_id)});
  };
  const informationButton = btn(l('Thông tin cơ bản', 'Basic information'), () => openInformation(),
    'secondary equipment-info-trigger');
  const updateInformation = next => {
    currentInformation = next;
    informationButton.disabled = !next;
    reported.update(next?.reported_information);
    identityDetails.hidden = !reported.root.childElementCount;
    if (!next) closeSidePanel();
  };
  const report = d.type === 'INVERTER' && tab === 'data' ? btn(l('Mở báo cáo biến tần', 'Open inverter report'), () => {
    if (!root.isConnected || !state.fleet.sites.some(site => site.id === d.site_id)) return;
    closeDialog();
    state.site = d.site_id;
    state.inverterReportCenter = {mode:'operation', subject:id};
    return go('reports', '', 'inverter-report');
  }, 'secondary') : null;
  const root = div('stack device-detail-workspace',
    div('device-detail-heading',
      div('row-wrap device-detail-context',
        p([siteName(d.site_id), d.vendor_id].filter(Boolean).join(' · '), 'small muted'),
        badge(d.identity.vendor, 'blue'),
        status(d.last_seen && d.online != null ? (d.online ? 'online' : 'offline') : 'UNKNOWN')),
      div('row-wrap device-detail-heading-actions', informationButton, report)));

  root.append(
    tabs(
      [
        ["data", l("Giám sát", "Monitoring")],
        ["control", l("Điều khiển từ xa", "Remote Control")],
        ["native", l("Cấu hình nâng cao", "Advanced Config")],
        ["alarms", l("Nhật ký & Cảnh báo", "Journal & Alarms")],
        ["documents", l("Tài liệu", "Documents")],
        ["sources", l("Bảo trì & Nguồn", "Maintenance & Sources")],
      ],
      tab,
      (key) => deviceDetail(id, key),
    ),
  );
  if (tab === "data") {
    const encodedId = encodeURIComponent(id);
    const readHistory = () => api('/devices/' + encodedId + '/history');
    const load = async () => {
      const [monitoring, history] = await Promise.all([
        api('/journal/realtime/' + encodedId),
        readHistory().catch(error => {
          if (readingAccessRevoked(error)) throw error;
          return null;
        }),
      ]);
      return {monitoring, history};
    };
    const initial = await load();
    if (!current()) return null;
    const renderReadings = (info, {monitoring, history}) => {
      const d = info.device, readings = div('stack device-live-details');
      readings.append(energyFlowCard({ e, div, p, btn, card, badge }, monitoring.energy_flow, target => {
        if (target === 'control') deviceDetail(id, 'control');
        else { closeDialog(); state.site = d.site_id; go('overview', target, 'main'); }
      }, {deviceScope:true, loadSnapshot: async () => (await api('/journal/realtime/' + encodeURIComponent(id))).energy_flow || {}}));
      const historyView = data => deviceHistoryPanel({e,div,p,card,select,field,table}, data.samples || []);
      if (history) readings.append(historyView(history));
      else {
        const failure = div('notice warning device-history-unavailable');
        failure.append(p(l('Chưa tải được lịch sử thiết bị.', 'Equipment history could not be loaded.')),
          btn(l('Thử lại lịch sử', 'Retry history'), async () => {
            try {
              const result = await readHistory();
              if (failure.isConnected) failure.replaceWith(historyView(result));
            } catch (error) {
              if (readingAccessRevoked(error) && root.isConnected) closeDialog();
              throw error;
            }
          }, 'secondary'));
        readings.append(failure);
      }
      readings.append(
        div(
          "grid",
          card(
            l("Thông tin kết nối", "Connection info"),
            fact(t("plants"), siteName(d.site_id)),
            fact(t("lastSeen"), date(d.last_seen)),
            fact(t("source"), t(info.latest.source || "VENDOR_CLOUD")),
          ),
          card(
            l("Chất lượng dữ liệu", "Data quality"),
            p(
              l(
                "Dữ liệu gốc được giữ đúng tên và đơn vị của hãng. Chưa tự quy đổi thành sơ đồ năng lượng khi thiếu mapping.",
                "Native readings retain vendor names and units. Energy flow needs a verified mapping.",
              ),
            ),
            badge(
              l(
                "Đối chiếu thiết bị trước khi điều khiển",
                "Commission equipment before control",
              ),
              "warn",
            ),
          ),
        ),
      );
      const technicalReadings = e('details', '', 'device-technical-disclosure');
      technicalReadings.append(e('summary', l('Bảng dữ liệu kỹ thuật đã lưu', 'Stored technical readings')),
        p(l('Dành cho đối chiếu nguồn và chất lượng; không đồng nghĩa số đo hiện tại.',
          'For source and quality inspection; these are not necessarily current readings.'), 'field-help'),
        card(
          l("Thông số mới nhất", "Latest readings"),
          info.latest.samples.length
            ? table(
                [
                  l("Thông số", "Metric"),
                  l("Giá trị", "Value"),
                  l("Đơn vị", "Unit"),
                  t("lastSeen"),
                  l("Chất lượng", "Quality"),
                ],
                info.latest.samples.map((s) => [
                  t(s.metric),
                  number(s.value),
                  s.unit || "—",
                  date(s.source_timestamp),
                  status(s.quality),
                ]),
              )
            : p(t("noData")),
        ),
      );
      readings.append(technicalReadings);
      readings.append(
        raw(
          l("Chi tiết dữ liệu gốc", "Native data details"),
          info.latest.native || {},
        ),
      );
      return readings;
    };
    root.append(deviceLiveMonitor({state,go,closeDialog,e,div,p,card,field,input,select,table,badge,fact,btn,api,deviceDetail}, info, id,
      {initial, load, name: title, render: renderReadings, onSnapshot: updateInformation,
        openInformation,
        chart: deviceVendorChart({e,div,card,field,api}, id, {siteId: info.device?.site_id, autoLoad:true})}));
  } else if (tab === "history") {
    const result = await api("/devices/" + id + "/history");
    root.append(
      p(
        l(
          "Dữ liệu lưu cục bộ trong 7 ngày.",
          "Locally retained data for 7 days.",
        ),
      ),
      btn(
        l("Mở báo cáo & xuất CSV", "Open report & CSV export"),
        async () => {
          state.reportDevice = id;
          closeDialog();
          await go("reports");
        },
        "primary",
      ),
      table(
        [
          l("Thông số", "Metric"),
          l("Giá trị", "Value"),
          l("Đơn vị", "Unit"),
          t("lastSeen"),
        ],
        result.samples
          .slice(0, 100)
          .map((s) => [
            s.metric,
            number(s.value),
            s.unit || "—",
            date(s.source_timestamp),
          ]),
      ),
    );
  } else if (tab === "native") {
    const inspect = btn(l('Danh mục cấu hình từ hãng', 'Vendor settings catalogue'), () => {
      openSidePanel({div, e, btn}, l('Danh mục cấu hình từ hãng', 'Vendor settings catalogue'),
        configurationInspection({div, e, p, btn, table, api}, id, 'inverter', result => {
          if (currentInformation && root.isConnected) updateInformation(
            {...currentInformation, reported_information: result});
        }, d));
    }, 'secondary');
    inspect.prepend(icon('sliders'));
    root.append(div('row device-native-actions', inspect));
    root.append(
      nativeDevice(
        { div, p, card, tabs, table, badge, btn, notice, controlForm, principal: state.me.user },
        info,
      ),
    );
  } else if (tab === "documents") {
    root.append(vendorDocumentation({e,div,p,btn,api},id));
  } else if (tab === "alarms") {
    const vendorAlarms = div('device-vendor-alarm-history',
      vendorAlarmHistory({state,div,e,p,btn,input,select,field,table,api,card,operator,form,
        showDialog,closeDialog,siteSelect,go}, id, {fixedDevice:true}));
    root.append(vendorAlarms);
    if (info.adapter.features.includes('alarms')) {
      const output = div('stack');
      const nativeAlarms = e('details', '', 'reading-details device-native-alarm-history');
      nativeAlarms.append(e('summary', l('Dữ liệu báo động gốc', 'Native alarm data')),
        btn(
          l("Đọc cảnh báo 24 giờ", "Read last 24 hours of alarms"),
          async () => {
            const result = await api("/devices/" + id + "/alerts", {});
            output.replaceChildren(
              fact(
                l("Thời gian nhận", "Received at"),
                date(result.received_at),
              ),
              raw(
                l("Cảnh báo gốc từ hãng", "Native vendor alarms"),
                result.native,
              ),
            );
          },
          'secondary',
        ), output);
      root.append(nativeAlarms);
    }
  } else if (tab === "control") {
    const data = await api('/control/device-state/' + encodeURIComponent(id));
    if (!current()) return null;
    const controlsUI = {state, div, p, e, btn, card, select, field, badge, controlForm, operator, api, table,
      input, form, showDialog, closeDialog, go};
    root.append(controlTaskCard(controlsUI, d, data, controlReviewAction(controlsUI, entry, data, current)));
    const diagnostics = readingDetails({e}, configurationInspection({div, e, p, btn, table, api},
      id, 'battery', reported.update, d));
    diagnostics.classList.add('control-diagnostics');
    root.append(diagnostics);
  } else {
    root.append(
      card(
        l("Nhận diện thiết bị", "Device identity"),
        ...Object.entries(d.identity).map(([key, value]) =>
          fact(key, value || t("UNKNOWN")),
        ),
      ),
      raw(l("Các đường kết nối", "Connection bindings"), info.bindings),
      raw(l("Metadata của hãng", "Vendor metadata"), d.metadata),
    );
  }
  root.append(identityDetails);
  return {workspace:root, title};
}

function controlForm(device, capability) {
  const context = () => JSON.stringify([state.me?.user?.id, state.site, state.page,
    state.section, state.tab, state.epoch]);
  const opening = context();
  const definitions = Object.entries(capability.constraints);
  const parameterLabel = (key, constraint, index) =>
    fieldCaption(key, constraint.json_schema || {}, index);
  let controls;
  try {
    controls = definitions.map(([key, c]) => ({
      key,
      c,
      ...schemaControl(
        c.json_schema ||
          (c.enum
            ? { enum: c.enum }
            : {
                type: "number",
                minimum: c.min,
                maximum: c.max,
                multipleOf: c.step,
              }),
        { e, div, input, select, field, btn },
        0,
        { blank: true, stepBase: c.json_schema ? 0 : c.min ?? 0 },
      ),
    }));
  } catch (err) {
    showDialog(t(capability.intent), p(err.message));
    return;
  }
  const f = form(
    async () => {
      if (context() !== opening) { if (f.isConnected) closeDialog(); return; }
      const parameters = Object.fromEntries(
        controls.map(({ key, read }) => [key, read()]),
      );
      const plan = await api("/plans", {
        device_id: device.id,
        intent: capability.intent,
        parameters,
      });
      if (!f.isConnected || context() !== opening) { if (f.isConnected) closeDialog(); return; }
      const key = crypto.randomUUID(),
        acknowledgement = input("checkbox"),
        outcome = div("stack");
      const confirm = btn(
        l("Xác nhận gửi lệnh", "Confirm and send"),
        async () => {
          if (context() !== opening) { if (confirm.isConnected) closeDialog(); return; }
          if (state.me?.writes_enabled !== true) throw new Error(errorText('controller_is_read_only'));
          if (
            !acknowledgement.checked ||
            !planCurrent(plan)
          )
            throw new Error(
              l(
                "Xác nhận tác động và tạo lại bản xem trước nếu đã hết hạn.",
                "Acknowledge the impact and recreate the preview if it expired.",
              ),
            );
          deadline.remove();
          acknowledgement.disabled = true;
          try {
            const result = await api("/commands", {
              plan_id: plan.id,
              digest: plan.digest,
              idempotency_key: key,
            });
            outcome.replaceChildren(
              status(result.status),
              p(
                l(
                  "Lệnh đã được ghi nhận. Theo dõi readback trong nhật ký; hãng nhận lệnh chưa đồng nghĩa thiết bị áp dụng thành công.",
                  "Command recorded. Follow readback in the journal; vendor acceptance does not establish successful device application.",
                ),
              ),
              btn(l("Mở nhật ký lệnh", "Open command journal"), async () => {
                closeDialog();
                await go("operations", "journal");
              }),
            );
          } catch (err) {
            outcome.replaceChildren(
              p(err.message),
              notice(
                "Không tự gửi lại. Kiểm tra nhật ký lệnh trước khi tạo thao tác mới.",
                "Do not automatically resend. Check the command journal before creating a new action.",
                true,
              ),
              btn(l("Mở nhật ký lệnh", "Open command journal"), async () => {
                closeDialog();
                await go("operations", "journal");
              }),
            );
          } finally {
            confirm.remove();
            acknowledgement.disabled = true;
          }
        },
        "primary",
      );
      confirm.disabled = true;
      let previewCurrent = planCurrent(plan);
      acknowledgement.onchange = () => {
        confirm.disabled =
          state.me?.writes_enabled !== true || !acknowledgement.checked || !previewCurrent || !planCurrent(plan);
      };
      const deadline = planDeadline([plan], current => {
        previewCurrent = current;
        confirm.disabled = state.me?.writes_enabled !== true || !current || !acknowledgement.checked;
        if (!current) { acknowledgement.checked = false; acknowledgement.disabled = true; }
      });
      showDialog(
        l("Xem trước thay đổi", "Preview change"),
        div(
          "stack",
          fact(t("devices"), device.name || device.vendor_id),
          fact(t("plants"), siteName(device.site_id)),
          fact(l("Mục đích", "Intent"), t(plan.intent)),
          commandDiff({div, table, raw}, plan, capability),
          fact(l("Hết hạn lúc", "Expires at"), date(plan.expires_at)),
          deadline,
          state.me?.writes_enabled !== true ? div('control-readonly-state', icon('lock'),
            e('span',l('Chỉ xem trước · chưa gửi đến thiết bị','Preview only · sending is disabled'))) : null,
          ...plan.risks.map((r) => p(r)),
          add(
            e("label", "", "check"),
            acknowledgement,
            e(
              "span",
              l(
                "Tôi đã kiểm tra thiết bị, giá trị và tác động vận hành.",
                "I reviewed the target device, values and operating impact.",
              ),
            ),
          ),
          div("row", btn(t("cancel"), closeDialog), confirm),
          outcome,
        ),
      );
    },
    l("Kiểm tra & xem trước", "Validate & preview"),
  );
  f.finish(
    p(l('Chọn giá trị mới để xem trước thay đổi.', 'Choose new values to preview changes.'), 'field-help'),
    ...controls.map(({ key, c, node }, index) =>
      field(`${parameterLabel(key,c,index)}${c.unit ? " (" + c.unit + ")" : ""}`, node),
    ),
  );
  showDialog(t(capability.intent), f);
}

async function settingsView() {
  const ui = {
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
    icon,
  };
  return ["", "connections", "vendors"].includes(state.tab)
    ? div('settings-workspace-root settings-layout', div('settings-section-menu',settingsNavigation(ui)),
      div('settings-workspace-content', await accountsView(ui)))
    : renderSettingsWorkspace(ui);
}
function accessForm(user) {
  const role = select(
      [
        "Viewer",
        "Operator",
        "Installer",
        "Senior Engineer",
        "Administrator",
      ].map((r) => [r, t(r)]),
      user.role,
    ),
    all = input("checkbox");
  all.checked = user.site_ids.includes("*");
  const choices = state.fleet.sites.map((site) => {
    const box = input("checkbox");
    box.checked = user.site_ids.includes(site.id);
    return { site, box };
  });
  const rights = [
    "grid_settings",
    "raw_commands",
    "firmware_upgrade",
    "battery_settings",
  ].map((key) => {
    const box = input("checkbox");
    box.checked = (user.permissions || []).includes(key);
    return { key, box };
  });
  const f = form(async () => {
    await api(`/users/${encodeURIComponent(user.id)}/access`, {
      role: role.value,
      site_ids: all.checked
        ? ["*"]
        : choices.filter((c) => c.box.checked).map((c) => c.site.id),
      permissions: rights.filter((r) => r.box.checked).map((r) => r.key),
    });
    closeDialog();
    await refresh();
  });
  f.finish(
    notice(
      "Thay đổi quyền sẽ thu hồi các phiên đăng nhập hiện tại của tài khoản này. Quyền kỹ thuật vẫn cần profile thiết bị đã nghiệm thu.",
      "Access changes revoke this account’s active sessions. Technical permissions still require commissioned device profiles.",
    ),
    field(t("role"), role),
    add(
      e("label", "", "check"),
      all,
      e("span", l("Tất cả nhà máy", "All plants")),
    ),
    div(
      "checklist",
      ...choices.map(({ site, box }) =>
        add(e("label", "", "check"), box, e("span", site.name)),
      ),
    ),
    e("h3", l("Quyền kỹ thuật riêng", "Additional technical permissions")),
    div(
      "checklist",
      ...rights.map(({ key, box }) =>
        add(e("label", "", "check"), box, e("span", t(key))),
      ),
    ),
  );
  showDialog(l("Phân quyền · ", "Access · ") + user.id, f);
}
function resetPasswordForm(user) {
  const password = input("password");
  password.required = true;
  password.minLength = 12;
  password.maxLength = 1024;
  password.autocomplete = "new-password";
  const f = form(async () => {
    await api(`/users/${encodeURIComponent(user.id)}/password`, {
      password: password.value,
    });
    password.value = "";
    closeDialog();
    await refresh();
  });
  f.finish(
    field(
      l(
        "Mật khẩu mới, tối thiểu 12 ký tự",
        "New password, at least 12 characters",
      ),
      password,
    ),
    notice(
      "Tất cả phiên của tài khoản này sẽ bị thu hồi.",
      "All sessions for this account will be revoked.",
    ),
  );
  showDialog(l("Đặt lại mật khẩu · ", "Reset password · ") + user.id, f);
}
async function commandDetail(id) {
  const result = await api(`/commands/${id}/timeline`),
    root = div(
      "stack",
      fact(l("Thiết bị", "Device"), result.command.device_id),
      status(result.command.status),
    );
  if (result.command.status === 'VERIFYING') root.append(notice(
    'Đã gửi lệnh. Đang chờ thông số mới từ thiết bị; không gửi lại lệnh trong lúc chờ.',
    'Command sent. Waiting for fresh device settings; the command is not resent while waiting.',
  ));
  if (result.plan)
    root.append(
      commandDiff({div, table, raw}, result.plan),
    );
  root.append(
    table(
      [l("Thời gian", "Time"), l("Sự kiện", "Event"), t("status")],
      result.events.map((r) => [
        date(r.timestamp),
        t(r.event),
        t(r.status || "—"),
      ]),
    ),
    raw(l("Phản hồi và đối chiếu", "Order and readback"), result.command),
  );
  root.append(
    btn(l("Cập nhật trạng thái", "Refresh status"), () => commandDetail(id)),
  );
  if (
    result.command.status === "TIMEOUT" &&
    ["Installer", "Senior Engineer"].includes(state.me.user.role)
  )
    root.append(
      notice(
        "Đối chiếu kiểm tra phản hồi của từng bước gửi và đọc cấu hình mới sau lần gửi. Chưa đủ bằng chứng hoặc hãng chưa kết thúc thì thiết bị tiếp tục được giữ khóa; không gửi lại lệnh.",
        "Reconciliation checks confirmation for every dispatch step and reads fresh configuration after dispatch. Missing evidence or pending orders keep the equipment quarantined; the command is not resent.",
      ),
      btn(
        l("Đọc lại & đối chiếu", "Read and reconcile"),
        async () => {
          await api(`/commands/${id}/reconcile`, {});
          await commandDetail(id);
        },
        "primary",
      ),
    );
  showDialog(l("Vòng đời lệnh", "Command lifecycle"), root);
}
function integrationForm(spec, ready = false) {
  if(spec.id==='GoodWe'&&spec.reconnect?.platform==='sems_plus')return goodweConnectionDialog(
    {e,div,p,btn,field,input,select,form,api,showDialog,closeDialog,refresh,toast},{existing:spec.reconnect});
  if(spec.id==='GoodWe'&&!ready)return goodweConnectionGuide(
    {e,div,p,btn,card,field,select,showDialog,closeDialog},()=>integrationForm(spec,true),()=>goodweConnectionDialog(
      {e,div,p,btn,field,input,select,form,api,showDialog,closeDialog,refresh,toast}));
  if(spec.id==='Deye'&&!ready)return deyeConnectionDialog(
    {e,div,p,btn,field,input,select,notice,form,api,showDialog,closeDialog,refresh,toast},
    {advanced:()=>integrationForm(spec,true),existing:spec.reconnect||null});
  const accountKeys = new Set(["email", "username", "user_name", "identity_value", "account", "user_account", "password", "user_password"]);
  const extraKeys = spec.fields.filter(key => !accountKeys.has(key) && !spec.field_defaults?.[key]);
  const fieldLabel = key => spec.field_labels?.[key] ? l(spec.field_labels[key].vi, spec.field_labels[key].en) : t(key);
  if (!ready && extraKeys.length) {
    const root = div("stack connection-guide",
      div("connection-guide-heading", div("metric-icon blue", icon("plug")),
        div("", e("h3", l("Kết nối tài khoản ", "Connect your ") + spec.id),
          p(l("Dùng tài khoản của ứng dụng hãng, không phải mật khẩu SolarOne.", "Use your vendor app account, not your SolarOne password.")))),
      notice(
        "Nếu bạn chỉ có email và mật khẩu, hãy nhờ đơn vị lắp đặt hoặc bộ phận hỗ trợ của hãng cấp quyền kết nối ứng dụng. Phiên bản tích hợp hiện tại của hãng này cần thêm thông tin bên dưới.",
        "If you only have an email and password, ask your installer or vendor support to enable third-party access. This integration currently requires the additional details below."),
      card(l("Thông tin cần được cấp thêm", "Additional details needed"),
        ...extraKeys.map(key => div("row", icon("key"), e("span", fieldLabel(key))))),
      p(l("Chưa có thông tin này? Bạn chưa cần nhập mật khẩu. Không chia sẻ mật khẩu với người hỗ trợ hoặc gửi qua tin nhắn.",
        "Missing these details? Do not enter your password yet. Never send your password to support or in messages.")),
      btn(l("Xem lời nhắn gửi đơn vị lắp đặt", "Show a request for your installer"), () => {
        showDialog(l("Yêu cầu hỗ trợ kết nối", "Connection help request"),
          p(l("Tôi muốn xem nhà máy trên SolarOne qua tài khoản ", "I would like to monitor my plant in SolarOne using my ") + spec.id +
            l(". Tôi hiện chỉ có email và mật khẩu. Vui lòng hướng dẫn cấp quyền truy cập cho ứng dụng, đúng khu vực tài khoản, và cung cấp: ",
              " account. I currently only have my email and password. Please help enable application access for my account region and provide: ") + extraKeys.map(fieldLabel).join(", ") + "."),
          btn(l("Quay lại", "Back"), () => integrationForm(spec)));
      }, "secondary"),
      div("form-actions", btn(l("Để sau", "Not now"), closeDialog),
        btn(l("Tôi đã có thông tin kết nối", "I have the connection details"), () => integrationForm(spec, true), "primary")));
    showDialog(l("Trước khi kết nối ", "Before connecting ") + spec.id, root);
    return;
  }
  const name = input(
    "text",
    (spec.equipment_brand ? spec.equipment_brand + " · " : "") +
      spec.id +
      " Cloud",
  );
  name.required = true;
  name.maxLength = 120;
  const region = select(
    spec.regions.map((r) => [
      r,
      spec.region_names?.[r] || {
        global: l("Quốc tế", "International"),
        cn: l("Trung Quốc", "China"),
        eu: l("Châu Âu", "Europe"),
        am: l("Châu Mỹ", "Americas"),
        india: l("Ấn Độ", "India"),
        au: l("Úc", "Australia"),
        server: l("Máy chủ Growatt (server)", "Growatt server (server)"),
      }[r] || r,
    ]),
  );
  const identity = select(
    [
      ["email", "Email"],
      ["username", l("Tên tài khoản", "Username")],
    ],
    "email",
  );
  const org = input("number");
  org.min = "1";
  const fields = Object.fromEntries(
    spec.fields.map((key) => {
      const control = input(
        [...(spec.secret_fields || []), "key_secret", "app_secret", "password", "token", "system_code", "user_password"].includes(key)
          ? "password"
          : "text",
      );
      control.required = true;
      control.value = spec.field_defaults?.[key] || "";
      control.maxLength = 4096;
      // These are credentials being added to SolarOne, not its sign-in form.
      // Chromium ignores autocomplete=off for recognized password fields.
      control.autocomplete = control.type === "password" ? "new-password" : "off";
      return [key, control];
    }),
  );
  const f = form(
    async () => {
      const body = {
        name: name.value,
        vendor: spec.id,
        equipment_brand: spec.equipment_brand || null,
        region: region.value,
        identity_field: identity.value,
        credentials: Object.fromEntries(
          Object.entries(fields).map(([k, v]) => [k, v.value]),
        ),
        org_id:
          spec.organization === true && org.value ? Number(org.value) : null,
      };
      await api("/integrations", body);
      Object.values(fields).forEach((f) => (f.value = ""));
      closeDialog();
      await refresh();
      toast(
        l(
          "Đã lưu. Chọn tài khoản để kiểm tra kết nối; dùng Đồng bộ trong menu tài khoản để lấy danh mục.",
          "Saved. Select the account to check access; use Synchronize in its menu to import the inventory.",
        ),
        "success",
      );
    },
    l("Lưu kết nối", "Save connection"),
  );
  f.finish(
    notice(
      spec.setup_help?.vi || "Chọn đúng vùng dữ liệu và nhập thông tin xác thực của nền tảng hãng theo các trường bên dưới. Không nhập mật khẩu cục bộ của Solar Fleet. Lưu chỉ tạo cấu hình; kiểm tra kết nối và đồng bộ danh mục là bước riêng, không cấp quyền điều khiển thiết bị.",
      spec.setup_help?.en || "Select the correct data center and enter the vendor platform credentials requested below. Do not enter your local Solar Fleet password. Saving only creates configuration; checking access and synchronizing inventory are separate steps and do not authorize device control.",
    ),
    div(
      "form-grid",
      field(t("name"), name),
      field(spec.region_label ? l(spec.region_label.vi, spec.region_label.en) : l("Vùng dữ liệu", "Data center"), region),
      spec.identity
        ? field(l("Cách đăng nhập hãng", "Vendor login method"), identity)
        : null,
      ...Object.entries(fields).map(([key, control]) => field(fieldLabel(key), control)),
      spec.organization === true
        ? field(
            l(
              "Org ID (tùy chọn, Solarman Pro)",
              "Org ID (optional, Solarman Pro)",
            ),
            org,
          )
        : null,
    ),
  );
  showDialog(l("Kết nối ", "Connect ") + spec.id, f);
}
function userForm() {
  const username = input(),
    password = input("password");
  username.required = password.required = true;
  username.maxLength = 100;
  username.autocomplete = "off";
  password.autocomplete = "new-password";
  password.minLength = 12;
  password.maxLength = 256;
  const role = select(
    ["Viewer", "Operator", "Installer", "Senior Engineer", "Administrator"].map(
      (r) => [r, t(r)],
    ),
    "Viewer",
  );
  const all = input("checkbox");
  const choices = state.fleet.sites.map((s) => ({
    id: s.id,
    name: s.name,
    box: input("checkbox"),
  }));
  const f = form(async () => {
    await api("/users", {
      username: username.value,
      password: password.value,
      role: role.value,
      site_ids: all.checked
        ? ["*"]
        : choices.filter((c) => c.box.checked).map((c) => c.id),
    });
    password.value = "";
    closeDialog();
    await refresh();
  });
  f.finish(
    div(
      "form-grid",
      field(l("Tên tài khoản", "Username"), username),
      field(
        l("Mật khẩu (ít nhất 12 ký tự)", "Password (at least 12 characters)"),
        password,
      ),
      field(l("Vai trò", "Role"), role),
    ),
    add(
      e("label", "", "check"),
      all,
      e(
        "span",
        l(
          "Tất cả nhà máy, kể cả nhà máy thêm sau này",
          "All plants, including future additions",
        ),
      ),
    ),
    div(
      "checklist",
      ...choices.map((c) =>
        add(e("label", "", "check"), c.box, e("span", c.name)),
      ),
    ),
  );
  showDialog(l("Thêm người dùng", "Add user"), f);
}

async function incidentsView() {
  if (state.tab !== "work_order") {
    return await renderIncidentWorkspace({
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
      operator,
      siteName,
      siteSelect,
      deviceDetail,
      go,
      records,
    });
  }
  const kind = state.tab === "work_order" ? "work_order" : "incident";
  const rows = records(kind);
  const root = div(
    "stack",
    tabs(
      [
        ["incident", l("Trung tâm sự cố", "Incident center")],
        ["work_order", l("Công việc bảo trì", "Maintenance work")],
      ],
      kind,
      (key) => go("incidents", key),
    ),
    kpis([
      [
        "△",
        l("Đang mở", "Open"),
        rows.filter((r) => !["resolved", "closed"].includes(r.status)).length,
      ],
      [
        "!",
        t("critical"),
        rows.filter(
          (r) =>
            r.severity === "critical" &&
            !["resolved", "closed"].includes(r.status),
        ).length,
      ],
      [
        "↻",
        t("in_progress"),
        rows.filter((r) => r.status === "in_progress").length,
      ],
      [
        "✓",
        t("resolved"),
        rows.filter((r) => ["resolved", "closed"].includes(r.status)).length,
      ],
    ]),
  );
  const actions = div("row");
  if (operator())
    actions.append(
      btn(
        l("+ Tạo ", "+ Create ") + t(kind),
        () => recordForm(kind),
        "primary",
      ),
    );
  actions.append(
    btn(l("Xuất CSV", "Export CSV"), () =>
      download("/reports/records/" + kind, kind + ".csv"),
    ),
  );
  root.append(actions);
  if (!rows.length)
    root.append(
      empty(
        l("Chưa có bản ghi", "No records yet"),
        l(
          "Ghi nhận vấn đề, phân công người phụ trách và theo dõi xử lý. Các bản ghi ở đây không xóa cảnh báo trên inverter.",
          "Record issues, assign an owner and track resolution. These records do not clear inverter alarms.",
        ),
      ),
    );
  else {
    const q = input("search"),
      filter = select([
        ["", l("Tất cả trạng thái", "All statuses")],
        ...["open", "acknowledged", "in_progress", "resolved", "closed"].map(
          (x) => [x, t(x)],
        ),
      ]);
    q.placeholder = l(
      "Tìm sự cố, người phụ trách…",
      "Search issues, assignees…",
    );
    q.setAttribute("aria-label", q.placeholder);
    filter.setAttribute("aria-label", t("status"));
    const out = div("");
    const draw = () =>
      out.replaceChildren(
        table(
          [
            t("severity"),
            t("title"),
            t("plants"),
            t("status"),
            t("assignee"),
            l("Cập nhật", "Updated"),
          ],
          rows
            .filter(
              (r) =>
                (!filter.value || r.status === filter.value) &&
                (r.title + " " + r.assigned_to)
                  .toLowerCase()
                  .includes(q.value.toLowerCase()),
            )
            .map((r) => [
              status(r.severity),
              btn(r.title, () => recordDetail(kind, r), "link"),
              siteName(r.site_id),
              status(r.status),
              r.assigned_to || t("unassigned"),
              date(r.updated_at),
            ]),
        ),
      );
    q.oninput = filter.onchange = draw;
    draw();
    root.append(card("", div("toolbar", q, filter), out));
  }
  return root;
}
function recordForm(kind, incident = null) {
  if (!state.fleet.sites.length) {
    showDialog(
      t(kind),
      empty(
        l("Cần có nhà máy trước", "Create a plant first"),
        l(
          "Thêm nhà máy hoặc đồng bộ từ tài khoản hãng.",
          "Add a plant or sync a vendor account.",
        ),
      ),
    );
    return;
  }
  const site = siteSelect(incident?.site_id),
    title = input("text", incident?.title || ""),
    description = e("textarea"),
    severity = select(
      ["critical", "high", "medium", "low"].map((s) => [s, t(s)]),
      incident?.severity || "medium",
    ),
    due = input("date");
  title.required = true;
  title.maxLength = 200;
  description.maxLength = 4000;
  const assigned = select([
    ["", t("unassigned")],
    ...(state.ops.assignees || []).map((a) => [a.id, a.id]),
  ]);
  if (incident) site.disabled = true;
  const f = form(async () => {
    await api("/records/" + kind, {
      site_id: site.value,
      title: title.value,
      description: description.value,
      severity: severity.value,
      assigned_to: assigned.value,
      due_date: due.value || null,
      incident_id: incident?.id || null,
      device_id: null,
    });
    closeDialog();
    await refresh();
  });
  f.finish(
    div(
      "form-grid",
      field(t("plants"), site),
      field(t("severity"), severity),
      field(t("title"), title),
      field(t("assignee"), assigned),
      field(t("dueDate"), due),
    ),
    field(t("description"), description),
  );
  showDialog(l("Tạo ", "Create ") + t(kind), f);
}
function recordDetail(kind, row) {
  const root = div(
    "stack",
    div(
      "row",
      status(row.severity),
      status(row.status),
      e("b", siteName(row.site_id)),
    ),
    p(row.description),
  );
  if (kind === "incident" && operator())
    root.append(
      btn(
        l(
          "Tạo phiếu bảo trì từ sự cố",
          "Create maintenance work from incident",
        ),
        () => recordForm("work_order", row),
      ),
    );
  if (row.incident_id)
    root.append(
      fact(
        l("Sự cố liên quan", "Linked incident"),
        (state.ops.incident || []).find((i) => i.id === row.incident_id)
          ?.title || row.incident_id,
      ),
    );
  const timeline = e("div", "", "timeline");
  row.timeline.forEach((item) =>
    timeline.append(
      add(
        e("article"),
        e("b", t(item.status)),
        p(item.note),
        e("small", `${date(item.at)} · ${item.actor}`, "muted"),
      ),
    ),
  );
  root.append(timeline);
  if (operator()) {
    const statusInput = select(
        ["open", "acknowledged", "in_progress", "resolved", "closed"].map(
          (s) => [s, t(s)],
        ),
        row.status,
      ),
      assigned = select(
        [
          ["", t("unassigned")],
          ...(state.ops.assignees || []).map((a) => [a.id, a.id]),
        ],
        row.assigned_to,
      ),
      note = e("textarea");
    note.required = true;
    note.maxLength = 2000;
    const f = form(async () => {
      await api(`/records/${kind}/${row.id}`, {
        revision: row.revision,
        status: statusInput.value,
        assigned_to: assigned.value,
        note: note.value,
      });
      closeDialog();
      await refresh();
    });
    f.finish(
      div(
        "form-grid",
        field(t("status"), statusInput),
        field(t("assignee"), assigned),
      ),
      field(t("note"), note),
    );
    root.append(f);
  }
  showDialog(row.title, root);
}

async function operationsView() {
  const tab = state.tab || "control";
  if (
    [
      "rules",
      "fleet_batch",
      "ems_batch",
      "automation",
      "optimization",
      "compatibility",
      "ems_simulation",
    ].includes(tab)
  ) {
    return await renderEmsWorkspace({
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
      render,
      admin,
      operator,
      go,
      siteName,
      sites,
      devices,
      controlForm,
      deviceDetail,
      ruleForm,
    });
  }
  if (["control", "remote", "advanced", "batch", "pq_dispatch", "safety_gates"].includes(tab)) {
    return await renderControlMainWorkspace({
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
      render,
      admin,
      operator,
      go,
      siteName,
      sites,
      devices,
      controlForm,
      deviceDetail,
      ruleForm,
    });
  }
  if (["schedules", "weekly", "tariffs", "simulation", "compiler", "deploy"].includes(tab)) {
    return await renderScheduleMainWorkspace({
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
      render,
      admin,
      operator,
      go,
      siteName,
      sites,
      devices,
      scheduleForm,
    });
  }
  if (["journal", "control_journal", "realtime", "audit_trail", "sync_journal"].includes(tab)) {
    return await renderJournalMainWorkspace({
      state,
      deviceDetail,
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
      render,
      admin,
      operator,
      go,
      siteName,
      sites,
      devices,
    });
  }
  const root = div(
    "stack",
    tabs(
      [
        ["control", l("Điều khiển", "Control")],
        ["schedules", l("Lịch / TOU", "Schedules / TOU")],
        ["rules", l("Quy tắc EMS", "EMS rules")],
        ["bulk", l("Nhiều thiết bị", "Multiple devices")],
        ["journal", l("Nhật ký lệnh", "Command journal")],
        ["commission", l("Nghiệm thu", "Commissioning")],
      ],
      tab,
      (key) => go("operations", key),
    ),
  );
  if (tab === "schedules") {
    root.append(
      notice(
        "Lịch được lưu dưới dạng nháp. Chưa gửi xuống inverter hoặc chạy trên controller. Giới hạn số khung giờ sẽ được kiểm tra theo từng model.",
        "Schedules are saved as drafts. They are not sent to inverters or executed by the controller. Slot limits must be checked per model.",
      ),
    );
    if (operator())
      root.append(
        div(
          "row",
          btn(l("+ Tạo lịch nháp", "+ Create draft"), scheduleForm, "primary"),
        ),
      );
    const rows = records("schedule");
    root.append(
      card(
        l("Lịch đã lưu", "Saved schedules"),
        rows.length
          ? table(
              [
                t("name"),
                t("plants"),
                t("timezone"),
                t("status"),
                l("Chi tiết", "Details"),
              ],
              rows.map((r) => [
                r.name,
                siteName(r.site_id),
                r.timezone,
                status(r.state),
                btn(t("details"), () =>
                  showDialog(
                    r.name,
                    scheduleTable(r.slots),
                    p(r.timezone),
                    status("DRAFT"),
                  ),
                ),
              ]),
            )
          : p(t("noData")),
      ),
    );
  } else if (tab === "rules") {
    root.append(
      notice(
        "Tạo quy tắc và chạy thử bằng dữ liệu hiện có. Chỉ đánh giá điều kiện khi mẫu đo đã xác minh, còn mới và đúng đơn vị. Chạy thử không gửi lệnh.",
        "Create rules and evaluate current readings. Conditions require verified, fresh measurements in the expected unit. Dry runs send no commands.",
      ),
    );
    if (operator())
      root.append(
        div(
          "row",
          btn(
            l("+ Tạo quy tắc nháp", "+ Create draft rule"),
            ruleForm,
            "primary",
          ),
        ),
      );
    const rows = records("rule");
    root.append(
      card(
        l("Quy tắc vận hành", "Operating rules"),
        rows.length
          ? table(
              [t("name"), t("plants"), t("status"), l("Thao tác", "Action")],
              rows.map((r) => [
                r.name,
                siteName(r.site_id),
                status(r.state),
                operator()
                  ? btn(l("Chạy thử", "Dry run"), async () => {
                      const result = await api(
                        "/rules/" + r.id + "/evaluate",
                        {},
                      );
                      await load();
                      showDialog(
                        r.name,
                        notice(
                          "Kết quả đánh giá tại thời điểm hiện tại; chưa có lệnh được gửi.",
                          "Evaluation at the current time; no commands were sent.",
                        ),
                        fact(
                          l("Điều kiện", "Conditions"),
                          l(
                            {
                              TRUE: "Thỏa điều kiện",
                              FALSE: "Chưa thỏa điều kiện",
                              UNKNOWN: "Chưa đủ dữ liệu",
                            }[result.condition_state],
                            {
                              TRUE: "Matched",
                              FALSE: "Not matched",
                              UNKNOWN: "Insufficient data",
                            }[result.condition_state],
                          ),
                        ),
                        table(
                          [
                            l("Thông số", "Metric"),
                            l("Giá trị", "Value"),
                            t("status"),
                          ],
                          result.conditions.map((c) => [
                            c.metric,
                            number(c.value),
                            l(
                              c.state === "UNKNOWN"
                                ? "Cần dữ liệu đã xác minh"
                                : c.state === "TRUE"
                                  ? "Thỏa"
                                  : "Không thỏa",
                              c.state === "UNKNOWN"
                                ? "Verified data needed"
                                : c.state === "TRUE"
                                  ? "Matched"
                                  : "Not matched",
                            ),
                          ]),
                        ),
                        raw(
                          l("Chi tiết đánh giá", "Evaluation details"),
                          result,
                        ),
                      );
                    })
                  : badge(t("readOnly")),
              ]),
            )
          : p(t("noData")),
      ),
    );
    const runs = records("rule_run");
    root.append(
      card(
        l("Lịch sử chạy thử", "Dry run history"),
        runs.length
          ? table(
              [
                t("name"),
                l("Thời gian", "Time"),
                l("Điều kiện", "Conditions"),
                l("Thực thi", "Execution"),
              ],
              runs
                .slice(-30)
                .reverse()
                .map((r) => [
                  rows.find((x) => x.id === r.rule_id)?.name || r.rule_id,
                  date(r.evaluated_at),
                  r.condition_state,
                  l("Không gửi lệnh", "No dispatch"),
                ]),
            )
          : p(t("noData")),
      ),
    );
  } else if (tab === "bulk") {
    const intent = select(
      [
        "SET_ZERO_EXPORT",
        "SET_RESERVE_SOC",
        "SET_TOU",
        "SET_EXPORT_LIMIT",
        "ENABLE_GRID_CHARGE",
        "SET_WORK_MODE",
      ].map((i) => [i, t(i)]),
    );
    const choices = devices().map((d) => ({ d, box: input("checkbox") })),
      result = div("");
    root.append(
      card(
        l("Kiểm tra tương thích nhiều thiết bị", "Assess multiple devices"),
        notice(
          "Đây là bước đánh giá khả năng, không gửi lệnh. Mỗi thiết bị được kiểm tra riêng; không suy ra tương thích từ thương hiệu.",
          "This assessment sends no commands. Each device is checked independently; vendor branding does not establish compatibility.",
        ),
        field(l("Mục đích vận hành", "Operating intent"), intent),
        div(
          "checklist",
          ...choices.map(({ d, box }) =>
            add(
              e("label", "", "check"),
              box,
              e(
                "span",
                `${d.name || d.vendor_id} · ${d.identity.vendor} · ${siteName(d.site_id)}`,
              ),
            ),
          ),
        ),
        btn(
          l("Kiểm tra khả năng", "Check capabilities"),
          async () => {
            const ids = choices.filter((c) => c.box.checked).map((c) => c.d.id);
            if (!ids.length) {
              toast(
                l("Chọn ít nhất một thiết bị.", "Select at least one device."),
              );
              return;
            }
            const data = await api("/compatibility", {
              device_ids: ids,
              intent: intent.value,
            });
            result.replaceChildren(
              table(
                [
                  t("name"),
                  t("vendor"),
                  t("status"),
                  l("Bước tiếp theo", "Next step"),
                ],
                data.targets.map((r) => [
                  devices().find((d) => d.id === r.device_id)?.vendor_id,
                  r.vendor,
                  status(r.state),
                  l(
                    "Bổ sung profile, quyền và readback",
                    "Add profile, permissions and readback",
                  ),
                ]),
              ),
            );
          },
          "primary",
        ),
        result,
      ),
    );
  } else if (tab === "journal") {
    const rows = (await api("/commands")).filter(
      (r) => !state.site || r.site_id === state.site,
    );
    root.append(
      notice(
        "Hãng nhận lệnh và thiết bị xác minh kết quả là hai trạng thái khác nhau. Lệnh chưa rõ kết quả không được tự gửi lại.",
        "Vendor acceptance and device verification are different states. Commands with unknown outcomes are not automatically resent.",
      ),
    );
    root.append(
      card(
        l("Nhật ký điều khiển", "Command journal"),
        rows.length
          ? table(
              [
                l("Thời gian", "Time"),
                t("plants"),
                l("Người thực hiện", "Operator"),
                t("status"),
                t("details"),
              ],
              rows.map((r) => [
                date(r.updated_at),
                siteName(r.site_id),
                r.operator_id,
                status(r.status),
                btn(t("details"), () => commandDetail(r.id)),
              ]),
            )
          : p(l("Chưa có lệnh được gửi.", "No commands have been sent.")),
      ),
    );
  } else if (tab === "commission") {
    root.append(
      notice(
        "Lưu kết quả kiểm tra do kỹ thuật viên thực hiện tại công trình. Bản ghi thủ công không tự mở quyền điều khiển hay tạo chứng nhận phần cứng.",
        "Record inspections performed by a technician at the plant. Manual records do not unlock control or certify hardware.",
      ),
    );
    if (["Installer", "Senior Engineer"].includes(state.me.user.role))
      root.append(
        btn(
          l("+ Ghi kết quả kiểm tra", "+ Record inspection"),
          commissionForm,
          "primary",
        ),
      );
    root.append(
      card(
        l("Kết quả kiểm tra", "Inspection results"),
        records("commissioning").length
          ? table(
              [
                t("plants"),
                l("Hạng mục", "Check"),
                l("Kết quả", "Result"),
                l("Bằng chứng", "Evidence"),
                l("Người kiểm tra", "Inspector"),
              ],
              records("commissioning").map((r) => [
                siteName(r.site_id),
                t(r.check),
                status(r.result),
                r.evidence,
                r.created_by,
              ]),
            )
          : p(t("noData")),
      ),
    );
  }
  return root;
}
const days = () => [
  l("Thứ 2", "Monday"),
  l("Thứ 3", "Tuesday"),
  l("Thứ 4", "Wednesday"),
  l("Thứ 5", "Thursday"),
  l("Thứ 6", "Friday"),
  l("Thứ 7", "Saturday"),
  l("Chủ nhật", "Sunday"),
];
function scheduleTable(slots) {
  return table(
    [
      l("Ngày", "Day"),
      l("Bắt đầu", "Start"),
      l("Kết thúc", "End"),
      l("Chế độ", "Mode"),
      "SOC (%)",
      "kW",
    ],
    slots.map((s) => [
      days()[s.day],
      s.start,
      s.end,
      t(s.mode),
      number(s.target_soc),
      number(s.power_kw),
    ]),
  );
}
function scheduleForm(existing = null, initial = null) {
  openScheduleEditor({state,e,div,p,btn,card,input,select,field,notice,form,api,siteSelect,showDialog,closeDialog,refresh,toast},existing,initial);
}
function commissionForm() {
  const site = siteSelect(),
    check = select(
      [
        "topology",
        "meter_ct",
        "power_direction",
        "battery",
        "control_readback",
        "alarms",
      ].map((s) => [s, t(s)]),
    ),
    result = select(
      ["pending", "pass", "warning", "fail"].map((s) => [s, t(s)]),
    ),
    evidence = e("textarea");
  evidence.required = true;
  evidence.maxLength = 3000;
  const f = form(async () => {
    await api("/commissioning", {
      site_id: site.value,
      check: check.value,
      result: result.value,
      evidence: evidence.value,
    });
    closeDialog();
    await refresh();
  });
  f.finish(
    div(
      "form-grid",
      field(t("plants"), site),
      field(l("Hạng mục", "Check"), check),
      field(l("Kết quả", "Result"), result),
    ),
    field(
      l("Bằng chứng / ghi chú đối chiếu", "Evidence / verification notes"),
      evidence,
    ),
  );
  showDialog(l("Ghi kết quả kiểm tra", "Record inspection"), f);
}

function ruleForm() {
  return openRuleEditor({state,e,div,p,btn,card,input,select,field,notice,form,api,siteSelect,showDialog,closeDialog,refresh});
}

function plot(rows, metric) {
  const samples = rows
    .filter(
      (s) =>
        s.metric === metric && s.source_timestamp && Number.isFinite(s.value),
    )
    .sort(
      (a, b) => new Date(a.source_timestamp) - new Date(b.source_timestamp),
    );
  if (!samples.length || new Set(samples.map((s) => s.unit)).size !== 1)
    return empty(
      t("noData"),
      l(
        "Biểu đồ cần thời gian đo xác định và cùng đơn vị.",
        "Charting requires known measurement times and matching units.",
      ),
    );
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 780 300");
  svg.classList.add("plot");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", l("Biểu đồ ", "Chart: ") + metric);
  const node = (tag, attrs, text = "") => {
    const el = document.createElementNS(svg.namespaceURI, tag);
    for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
    el.textContent = text;
    svg.append(el);
    return el;
  };
  const values = samples.map((s) => s.value),
    minimum = Math.min(...values),
    maximum = Math.max(...values),
    lo = minimum === maximum ? minimum - 1 : minimum,
    hi = minimum === maximum ? maximum + 1 : maximum;
  const from = +new Date(samples[0].source_timestamp),
    to = +new Date(samples.at(-1).source_timestamp),
    x = (s) =>
      65 +
      ((+new Date(s.source_timestamp) - from) / Math.max(1, to - from)) * 680,
    y = (s) => 250 - ((s.value - lo) / (hi - lo)) * 215;
  for (let i = 0; i <= 4; i++) {
    const yy = 35 + (i * 215) / 4;
    node("line", { x1: 65, x2: 745, y1: yy, y2: yy, class: "gridline" });
    node(
      "text",
      { x: 57, y: yy + 4, "text-anchor": "end" },
      number(hi - (i * (hi - lo)) / 4),
    );
  }
  // Points make gaps explicit; no interpolation across missing data or differing sources.
  samples.slice(-1500).forEach((s) => {
    const dot = node("circle", { cx: x(s), cy: y(s), r: 2.5 });
    const title = document.createElementNS(svg.namespaceURI, "title");
    title.textContent = `${date(s.source_timestamp)} · ${number(s.value)} ${s.unit || ""} · ${s.binding_id}`;
    dot.append(title);
  });
  node("text", { x: 65, y: 282 }, date(samples[0].source_timestamp));
  node(
    "text",
    { x: 745, y: 282, "text-anchor": "end" },
    date(samples.at(-1).source_timestamp),
  );
  node("text", { x: 65, y: 18 }, samples[0].unit || "");
  return svg;
}
async function reportsView() {
  const ctx = {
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
    render,
    admin,
    operator,
    go,
    siteName,
    sites,
    devices,
  };
  if (state.section === 'center') return reportCenter(ctx);
  if (state.section === 'report-schedules') return await reportSchedules(ctx);
  if (state.section === 'station-report') return stationReportView(ctx);
  if (state.section === 'inverter-report') return inverterReportView(ctx);
  if (state.section === 'comparison') return await comparisonWorkspace(ctx);
  if (ownsDataWorkspaceRoute(state)) {
    return await renderDataConnectionsWorkspace(ctx);
  }
  if (state.tab !== "telemetry") {
    return await renderReportWorkspace(ctx);
  }
  const ds = devices();
  if (!ds.length)
    return empty(
      l("Chưa có dữ liệu để lập báo cáo", "No readings to report yet"),
      l(
        "Kết nối thiết bị trước. Các chỉ số chi phí, CO₂ và sản lượng không được tạo từ dữ liệu mẫu.",
        "Connect equipment first. Cost, CO₂ and generation figures are not filled with sample data.",
      ),
    );
  const device = select(
    ds.map((d) => [d.id, `${d.name || d.vendor_id} · ${siteName(d.site_id)}`]),
    state.reportDevice || ds[0].id,
  );
  const metric = select([["", l("Tất cả thông số", "All metrics")]]),
    start = input("datetime-local"),
    end = input("datetime-local"),
    out = div("stack");
  const root = div(
    "stack",
    card(
      "",
      div(
        "form-grid",
        field(t("devices"), device),
        field(l("Thông số", "Metric"), metric),
        field(l("Từ (giờ máy tính)", "From (computer time)"), start),
        field(l("Đến (không bao gồm)", "Until (exclusive)"), end),
      ),
    ),
    div(
      "row",
      btn(l("Xem dữ liệu", "View readings"), draw, "primary"),
      btn(l("Xuất CSV", "Export CSV"), () =>
        download(
          "/reports/telemetry?" + params(true),
          "solar-fleet-telemetry.csv",
        ),
      ),
      btn(l("In báo cáo", "Print report"), () => window.print()),
      btn(l("Xuất Excel", "Export Excel"), () =>
        download("/reports/telemetry.xlsx?" + params(), "solar-fleet.xlsx"),
      ),
    ),
    out,
  );
  function params(download = false) {
    const q = new URLSearchParams({ device_id: device.value });
    if (metric.value) q.set("metric", metric.value);
    if (start.value) q.set("start", new Date(start.value).toISOString());
    if (end.value) q.set("end", new Date(end.value).toISOString());
    if (download) q.set("download", "true");
    return q.toString();
  }
  async function draw() {
    state.reportDevice = device.value;
    const data = await api("/reports/telemetry?" + params());
    const metrics = [...new Set(data.rows.map((r) => r.metric))];
    if (!metric.value) {
      const opts = select([
        ["", l("Tất cả thông số", "All metrics")],
        ...metrics.map((m) => [m, m]),
      ]);
      metric.replaceChildren(...opts.children);
    }
    out.replaceChildren(
      notice(
        "Lưu tối đa 7 ngày. Chỉ số min/max áp dụng cho một thông số cùng đơn vị; chưa tính tổng kWh từ công suất rời rạc.",
        "Retention is up to 7 days. Min/max apply to one metric with matching units; sparse power readings are not summed into kWh.",
      ),
      kpis([
        ["▥", l("Số mẫu", "Samples"), number(data.sample_count, 0)],
        ["↓", l("Thấp nhất", "Minimum"), number(data.min)],
        ["↑", l("Cao nhất", "Maximum"), number(data.max)],
        ["◷", l("Lưu trữ (ngày)", "Retention (days)"), 7],
      ]),
    );
    if (data.truncated)
      out.append(
        notice(
          "Kết quả đạt giới hạn 10.000 mẫu. Thu hẹp khoảng thời gian.",
          "The result reached the 10,000-sample limit. Narrow the time range.",
          true,
        ),
      );
    if (metric.value)
      out.append(
        card(
          metric.value,
          plot(data.rows, metric.value),
          p(
            l(
              "Điểm đo gốc; chưa đối chiếu thiết bị. Di chuột để xem thời gian và nguồn.",
              "Native measurement points, not commissioned. Hover for time and source.",
            ),
          ),
        ),
      );
    out.append(
      card(
        l(
          "Mẫu dữ liệu (tối đa 200 dòng hiển thị)",
          "Readings (up to 200 displayed)",
        ),
        table(
          [
            t("lastSeen"),
            l("Thông số", "Metric"),
            l("Giá trị", "Value"),
            l("Đơn vị", "Unit"),
            l("Chất lượng", "Quality"),
          ],
          data.rows
            .slice(0, 200)
            .map((s) => [
              date(s.source_timestamp),
              s.metric,
              number(s.value),
              s.unit || "—",
              status(s.quality),
            ]),
        ),
      ),
    );
  }
  device.onchange = () =>
    run(async () => {
      metric.value = "";
      await draw();
    });
  metric.onchange = () => run(draw);
  await draw();
  return root;
}

function readRoute() {
  let [page, section = "main", tab = ""] = (location.hash.slice(1) || "overview").split("/");
  if (!pages.includes(page)) return false;
  if (page === 'devices') [section, tab] = deviceWorkspaceRoute(section, tab);
  const changed = state.page !== page || state.section !== section || state.tab !== tab;
  Object.assign(state, {page, section, tab});
  return changed;
}
async function start() {
  readRoute();
  try {
    if (await load()) await render();
  } catch (err) {
    if (!state.me) showLogin();
    else $("#root").replaceChildren(card(
      l("Không tải được không gian làm việc", "Could not load the workspace"),
      p(err.message), btn(l("Thử lại", "Retry"), start),
    ));
  }
}
window.addEventListener('popstate', event => {
  const scope = event.state?.solarOne;
  if (!state.me || scope?.user !== state.me.user.id) return;
  const nextSite = state.fleet.sites.some(site => site.id === scope.site) ? scope.site : '';
  const routeChanged = readRoute();
  if (nextSite === state.site && !routeChanged) return;
  closeDialog();
  state.site = nextSite;
  state.plantReturn = scope.plantReturn === 'directory' ? 'directory' : 'fleet';
  run(render);
});
window.addEventListener("hashchange", () => {
  if (state.me && readRoute()) run(render);
});
window.addEventListener("keydown", (event) => {
  if (
    state.me &&
    (event.ctrlKey || event.metaKey) &&
    event.key.toLowerCase() === "k"
  ) {
    event.preventDefault();
    globalSearch();
  }
});
start();
