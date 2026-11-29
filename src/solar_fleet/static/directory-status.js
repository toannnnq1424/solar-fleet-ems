import { icon } from './icons.js';
import { l, number } from './i18n.js';
import { vendorMeasurementFresh } from './vendor-freshness.js';

export function equipmentConnectionStatus(device) {
  return device.online === true ? 'online' : device.online === false ? 'offline' : 'unknown';
}

export function plantPowerStatus(report, metric = null, now = Date.now()) {
  const metrics = metric ? [metric] : ['pv_w', 'load_w', 'grid_w', 'battery_w'];
  const hasPower = metrics.some(key => Number.isFinite(report?.power?.[key]));
  return hasPower && vendorMeasurementFresh(report, now) ? 'current' : 'unknown';
}

// Counts are facets of the existing search/scope, before this filter is applied.
export function directoryStatusFilter(ui, {label, states, statusOf, initial, onChange, glyphs = {}}) {
  const {e, div} = ui;
  const root = div('workspace-segments directory-status-filter');
  root.setAttribute('role', 'group');
  root.setAttribute('aria-label', label);
  const options = [['all', l('Tất cả', 'All')], ...states];
  let selected = states.some(([id]) => id === initial) ? initial : 'all';
  const buttons = new Map(options.map(([id, text]) => {
    const button = e('button', '', 'secondary directory-status-option');
    button.type = 'button';
    button.dataset.directoryStatus = id;
    button.onclick = () => {
      if (selected === id) return;
      selected = id;
      onChange();
    };
    const caption = e('span');
    button.append(...(glyphs[id] ? [icon(glyphs[id])] : []), caption);
    root.append(button);
    return [id, {button, text, caption}];
  }));
  function apply(rows) {
    const counts = new Map(states.map(([id]) => [id, 0]));
    const visible = [];
    for (const row of rows) {
      const status = statusOf(row);
      counts.set(status, counts.get(status) + 1);
      if (selected === 'all' || selected === status) visible.push(row);
    }
    counts.set('all', rows.length);
    for (const [id, {button, text, caption}] of buttons) {
      const label = text + ' (' + number(counts.get(id), 0) + ')';
      const pressed = String(selected === id);
      if (caption.textContent !== label) caption.textContent = label;
      if (button.getAttribute('aria-pressed') !== pressed) button.setAttribute('aria-pressed', pressed);
    }
    return visible;
  }
  return {
    root, apply,
    get selected() { return selected; },
    reset() { selected = 'all'; },
    focus() { buttons.get(selected).button.focus(); },
  };
}
