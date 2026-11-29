// Shared presentation only. Server plan/digest/authorization remain authoritative.
import { l, t } from './i18n.js';
import { fieldCaption } from './schema-form.js';

export function commandDiff(ui, plan, fallback = {}) {
  const {div, table, raw} = ui;
  const definitions = Object.entries(plan.capability?.constraints || fallback.constraints || {});
  const values = plan.expected || {}, previous = plan.previous || {};
  const rows = Object.entries(values).map(([key, value], index) => {
    const match = definitions.findIndex(([name]) => name === key);
    const constraint = match < 0 ? null : definitions[match][1];
    const caption = constraint ? fieldCaption(key, constraint.json_schema || {}, match) :
      t(key) !== key ? t(key) : l('Thông số đối chiếu ', 'Readback parameter ') + (index + 1);
    return [caption + (constraint?.unit ? ' (' + constraint.unit + ')' : ''),
      Object.hasOwn(previous, key) ? JSON.stringify(previous[key]) : '—', JSON.stringify(value)];
  });
  return div('stack command-review-diff',
    table([l('Thông số','Parameter'), l('Trước','Before'), l('Sau','After')], rows),
    raw(l('Tên trường đối chiếu','Readback field names'), Object.keys(values)));
}

export function planCurrent(plan, now = Date.now()) {
  const value = plan?.expires_at;
  const expiry = typeof value === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(value) ? Date.parse(value) : NaN;
  return Number.isFinite(now) && Number.isFinite(expiry) && now < expiry;
}

// No polling or renewed deadline. Mounted views expire even while a field has
// focus; removing the view stops its timer and listeners.
class PlanDeadline extends HTMLElement {
  configure(plans, update) {
    this.plans = plans; this.update = update; this.last = undefined;
    this.tick();
  }
  tick() {
    const current = Boolean(this.plans?.length) && this.plans.every(plan => planCurrent(plan));
    if (current !== this.last) { this.last = current; this.update?.(current); }
  }
  connectedCallback() {
    this.tick();
    this.timer = setInterval(() => this.tick(), 500);
    this.wake = () => this.tick();
    window.addEventListener('focus', this.wake);
    document.addEventListener('visibilitychange', this.wake);
  }
  disconnectedCallback() {
    clearInterval(this.timer);
    window.removeEventListener('focus', this.wake);
    document.removeEventListener('visibilitychange', this.wake);
  }
}
if (!customElements.get('solar-plan-deadline')) customElements.define('solar-plan-deadline', PlanDeadline);

export function planDeadline(plans, update) {
  const node = document.createElement('solar-plan-deadline');
  node.className = 'command-preview-expiry';
  const message = document.createElement('p');
  message.className = 'field-help'; message.setAttribute('role', 'status');
  node.append(message);
  node.configure(plans, current => {
    message.textContent = current ? '' : l('Bản xem trước đã hết hạn. Đọc lại để tiếp tục.',
      'The preview has expired. Read current settings to continue.');
    message.hidden = current; update(current);
  });
  return node;
}
