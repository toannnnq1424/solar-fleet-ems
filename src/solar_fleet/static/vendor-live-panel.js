import { l } from './i18n.js';
import { stationDayBounds } from './station-power-panels.js';

// Only local collector snapshots. Concurrent views share the in-flight read;
// nothing is cached beyond its lifetime or sent directly to a vendor.
const pending = new WeakMap();
const pendingOverview = new WeakMap();
export const readingAccessRevoked = error => [401,403].includes(error.status) || error.code === 'session_authority_changed';
export function readingEventApplies(event, siteId) {
  const packet = event?.detail;
  if (!packet || packet.site_id && siteId && packet.site_id !== siteId) return false;
  if (['ready','reset'].includes(packet.type)) return true;
  return packet.type === 'changes' && Array.isArray(packet.changes) && packet.changes.some(change =>
    (!siteId || change.site_id === siteId) && ['telemetry','devices','plants','collection'].includes(change.topic));
}
export function readVendorSnapshot(api, siteId) {
  return shareRequest(pending, api, siteId, () => api('/sites/' + encodeURIComponent(siteId) + '/overview-summary'));
}

export function stationOverviewPresentation(snapshot, now = Date.now()) {
  const report = snapshot?.vendor_report, prior = snapshot?.vendor_overview_prior;
  if (!report) return report;
  const bounds = stationDayBounds(report.calendar_day, report.source_timezone);
  if (bounds && (now < bounds[0] || now >= bounds[1])) {
    // Keep dated historical electricity for the history tabs. A previous
    // civil day's report must never appear under the latest intraday chart.
    const periods = {...report.periods};
    delete periods.today;
    return {...report, periods, power_curve: [], power_curve_status: 'UNAVAILABLE'};
  }
  if (!prior || !report.monitoring_read_deferred
      || report.calendar_day !== prior.calendar_day || report.source_timezone !== prior.source_timezone
      || !(now < Date.parse(prior.display_valid_until))) return report;
  if (!bounds) return report;
  const periods = {...report.periods};
  let reused = false;
  for (const [key, period] of Object.entries(prior.periods || {})) {
    if (periods[key] != null) continue;
    periods[key] = {...period, overview_prior_received_at: prior.received_at};
    reused = true;
  }
  const keepDaily = report.daily_energy_status === 'UNAVAILABLE' && prior.daily_energy?.length > 0;
  const keepCurve = report.power_curve_status === 'UNAVAILABLE' && prior.power_curve?.length > 0;
  if (!reused && !keepDaily && !keepCurve) return report;
  return {...report, periods, overview_prior_received_at: prior.received_at,
    ...(keepDaily ? {daily_energy: prior.daily_energy, overview_daily_received_at: prior.received_at} : {}),
    ...(keepCurve ? {power_curve: prior.power_curve, power_curve_status: prior.power_curve_status,
      phase_curve_status: prior.phase_curve_status, overview_curve_received_at: prior.received_at} : {})};
}

function shareRequest(registry, api, siteId, load) {
  if (!registry.has(api)) registry.set(api, new Map());
  const sites = registry.get(api);
  if (!sites.has(siteId)) {
    const request = Promise.resolve().then(load);
    sites.set(siteId, request);
    request.finally(() => { if (sites.get(siteId) === request) sites.delete(siteId); }).catch(() => {});
  }
  return sites.get(siteId);
}

export function stationOverviewReader(api, siteId, initialSnapshot) {
  let retryAt = 0;
  return async () => {
    const snapshot = initialSnapshot || await readVendorSnapshot(api, siteId);
    initialSnapshot = null;
    const scope = snapshot.vendor_overview_read;
    const now = Date.now();
    const report = snapshot.vendor_report;
    const bounds = stationDayBounds(report?.calendar_day, report?.source_timezone);
    const due = Math.min(Date.parse(scope?.refresh_after), bounds?.[1] ?? Infinity);
    const projected = {...snapshot,
      vendor_overview_pending: scope?.available && (!report || report.monitoring_read_deferred || (bounds && now >= bounds[1]))};
    if (document.hidden || !scope?.available || now < due || now < retryAt) return projected;
    try {
      const result = await shareRequest(pendingOverview, api, siteId,
        () => api('/sites/' + encodeURIComponent(siteId) + '/overview-reading', {}));
      return {...snapshot, vendor_report: result.report,
        vendor_overview_prior: result.prior || null, vendor_overview_pending: result.report?.monitoring_read_deferred === true,
        vendor_overview_read: {...scope, refresh_after: result.refresh_after}};
    } catch (error) {
      if (readingAccessRevoked(error)) throw error;
      retryAt = Date.now() + (error.retryAfterSeconds ?? (error.code === 'station_history_read_busy' ? 15 : 60)) * 1000;
      return {...projected, vendor_overview_pending: true};
    }
  };
}

if (!customElements.get('solar-vendor-refresh')) {
  customElements.define('solar-vendor-refresh', class extends HTMLElement {
    connectedCallback() { this.startRefresh?.(); }
    disconnectedCallback() { this.stopRefresh?.(); }
  });
}

// Keep the card/fullscreen node and controls mounted. Callers update their
// contents in place and retain display preferences, never customer snapshots.
export function attachVendorRefresh(ui, panel, siteId, apply, {
  refreshOnMount = false, readSnapshot = null, intervalMs = 15000,
  eventApplies = event => readingEventApplies(event, siteId),
  canRefresh = () => true,
} = {}) {
  if (!ui.api || (!siteId && !readSnapshot)) return;
  const sentinel = ui.e('solar-vendor-refresh', '', 'vendor-refresh-status small muted');
  sentinel.setAttribute('role', 'status');
  let revision = 0, busy = false, timer, recovery, mounted = false, deferred = false;
  const editing = () => panel.contains(document.activeElement) &&
    document.activeElement.matches('input,select,textarea,[contenteditable="true"]');
  const available = () => {
    if (!mounted || !panel.isConnected || document.hidden || panel.closest('[inert]') || !canRefresh()) return false;
    const fullscreen = document.fullscreenElement;
    if (fullscreen && !fullscreen.contains(panel) && !panel.contains(fullscreen)) return false;
    if (panel.dataset.expanded === 'true') return true;
    const box = panel.getBoundingClientRect();
    return box.width > 0 && box.bottom > 0 && box.top < innerHeight;
  };
  const note = () => {
    panel.classList.add('live-chart-panel');
    const text = panel.querySelector('.panel-snapshot-note');
    if (text) text.textContent = l('Tự cập nhật từ bộ thu thập.', 'Updates automatically from the collector.');
  };
  async function refresh() {
    note();
    if (!available() || editing() || busy) return;
    busy = true;
    const request = revision;
    try {
      const next = await (readSnapshot ? readSnapshot() : readVendorSnapshot(ui.api, siteId));
      if (request !== revision || !available() || editing()) return;
      apply(next.vendor_report || null, next);
      sentinel.textContent = next.vendor_overview_pending
        ? l('Đang chờ lượt đọc số liệu từ hãng.', 'Waiting for the next vendor read.') : '';
    } catch (error) {
      if (request !== revision || !mounted || !panel.isConnected) return;
      if (readingAccessRevoked(error)) apply(null, null);
      sentinel.textContent = l('Chưa cập nhật được: ', 'Update unavailable: ') + error.message;
    } finally {
      busy = false;
      if (deferred && mounted) { deferred = false; recovery = setTimeout(refresh, 0); }
    }
  }
  const recover = () => { ++revision; clearTimeout(recovery); deferred = busy; recovery = setTimeout(refresh, 0); };
  const onReadings = event => { if (eventApplies(event)) recover(); };
  sentinel.startRefresh = () => {
    mounted = true; note(); clearInterval(timer);
    timer = setInterval(refresh, intervalMs);
    document.addEventListener('visibilitychange', recover);
    document.addEventListener('panel-expansion-change', recover);
    panel.addEventListener('focusout', recover);
    document.addEventListener('solar-readings-ready', onReadings);
    if (refreshOnMount) recover();
  };
  sentinel.stopRefresh = () => {
    mounted = false; ++revision; clearInterval(timer); clearTimeout(recovery);
    document.removeEventListener('visibilitychange', recover);
    document.removeEventListener('panel-expansion-change', recover);
    panel.removeEventListener('focusout', recover);
    document.removeEventListener('solar-readings-ready', onReadings);
  };
  panel.append(sentinel);
  return sentinel;
}
