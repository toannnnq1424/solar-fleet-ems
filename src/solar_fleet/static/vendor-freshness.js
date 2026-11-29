// Receipt freshness is NOT measurement freshness. Never enables motion/control.
// A browser read must not renew this deadline or infer a vendor-local timezone.
export function vendorReceiptFresh(meta, now = Date.now()) {
  const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? Date.parse(value) : NaN;
  const received = instant(meta?.received_at), deadline = instant(meta?.receipt_valid_until);
  return meta?.receipt_expired !== true && Number.isFinite(received) && Number.isFinite(deadline) &&
    Number.isFinite(now) && received <= now + 5000 && deadline > received && now < deadline;
}

// Normalized equipment values retain their actual source deadline, never the
// receipt or browser-read time. Display freshness does not authorize commands.
export function measurementFresh(meta, now = Date.now()) {
  const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? Date.parse(value) : NaN;
  const measured = instant(meta?.source_timestamp), deadline = instant(meta?.valid_until);
  return meta?.quality === 'GOOD' && [measured, deadline, now].every(Number.isFinite) &&
    measured <= now + 5000 && deadline > measured && now < deadline;
}

// Explicit station-source instant only. Receipt time never substitutes for it.
export function vendorMeasurementFresh(meta, now = Date.now()) {
  return vendorClockState(meta, now) === 'CURRENT';
}

export function lastVendorMeasurement(meta, now = Date.now()) {
  if (!['STALE', 'RECEIPT_STALE'].includes(vendorClockState(meta, now))) return null;
  const deadline = Date.parse(meta?.display_valid_until), received = Date.parse(meta?.received_at);
  return now < deadline && deadline > received ? meta.source_timestamp : null;
}

// A lightweight read and a history receipt each own their own clocks.
// Keep a whole frame for power flow, or compare only providers of the requested metric.
export function stationPowerReport(report, current, metric, now = Date.now()) {
  if (!current) return report;
  const hasValue = candidate => metric
    ? Number.isFinite(candidate?.power?.[metric])
    : Object.values(candidate?.power || {}).some(Number.isFinite);
  if (!hasValue(current)) return report;
  const currentClock = vendorMeasurementFresh(current, now) ? current.source_timestamp : lastVendorMeasurement(current, now);
  if (!currentClock) return report;
  if (!hasValue(report)) return current;
  const reportClock = vendorMeasurementFresh(report, now) ? report.source_timestamp : lastVendorMeasurement(report, now);
  if (!reportClock) return current;
  if (!metric && Object.keys(report.power).some(key => Number.isFinite(report.power[key]) && !Number.isFinite(current.power[key]))) {
    return report;
  }
  const difference = Date.parse(currentClock) - Date.parse(reportClock);
  return difference > 0 || (difference === 0 && vendorMeasurementFresh(current, now) &&
    !vendorMeasurementFresh(report, now)) ? current : report;
}

export function vendorClockState(meta, now = Date.now()) {
  const instant = value => typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? Date.parse(value) : NaN;
  const measured = instant(meta?.source_timestamp), deadline = instant(meta?.measurement_valid_until);
  const received = instant(meta?.received_at);
  if (![measured, deadline, received, now].every(Number.isFinite) || deadline <= measured) return 'UNAVAILABLE';
  if (meta?.source_clock_state === 'FUTURE' || measured > received + 5000 || measured > now + 5000) return 'FUTURE';
  if (!vendorReceiptFresh(meta, now)) return 'RECEIPT_STALE';
  if (now >= deadline) return 'STALE';
  if (meta?.source_clock_state && meta.source_clock_state !== 'CURRENT') return 'UNAVAILABLE';
  return meta?.measurement_fresh === true ? 'CURRENT' : 'UNAVAILABLE';
}

// Expire visible values even while polling is paused for focus/fullscreen.
// No requests, no renewed deadlines; disconnected views own no live timers.
class ReceiptView extends HTMLElement {
  configure(meta, render) {
    this.meta = meta; this.render = render; this.lastFresh = undefined;
    this.tick();
  }
  tick() {
    const fresh = vendorReceiptFresh(this.meta);
    if (this.render && fresh !== this.lastFresh) {
      this.lastFresh = fresh;
      this.render(fresh);
    }
  }
  connectedCallback() {
    clearInterval(this.timer);
    this.tick();
    this.timer = setInterval(() => this.tick(), 1000);
  }
  disconnectedCallback() { clearInterval(this.timer); }
}
if (!customElements.get('solar-receipt-view')) customElements.define('solar-receipt-view', ReceiptView);

export function receiptView(meta, render, className) {
  const node = document.createElement('solar-receipt-view');
  node.className = className;
  node.configure(meta, render);
  return node;
}

class MeasurementView extends ReceiptView {
  tick() {
    const fresh = measurementFresh(this.meta);
    if (this.render && fresh !== this.lastFresh) {
      this.lastFresh = fresh;
      this.render(fresh);
    }
  }
}
if (!customElements.get('solar-measurement-view')) customElements.define('solar-measurement-view', MeasurementView);

export function measurementView(meta, render, className) {
  const node = document.createElement('solar-measurement-view');
  node.className = className;
  node.configure(meta, render);
  return node;
}

class ClockView extends ReceiptView {
  tick() {
    const state = vendorClockState(this.meta);
    if (this.render && state !== this.lastFresh) {
      this.lastFresh = state;
      this.render(state);
    }
  }
}
if (!customElements.get('solar-clock-view')) customElements.define('solar-clock-view', ClockView);

export function clockView(meta, render) {
  const node = document.createElement('solar-clock-view');
  node.className = 'vendor-clock-status';
  node.configure(meta, render);
  return node;
}
