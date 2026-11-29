import { l } from './i18n.js';

const labels = {
  offline: () => l('Ngoại tuyến', 'Offline'), online: () => l('Trực tuyến', 'Online'),
  fault: () => l('Sự cố', 'Fault'), standby: () => l('Đang chờ', 'Standby'),
  shutdown: () => l('Đã dừng', 'Shutdown'), running: () => l('Đang chạy', 'Running'),
  charging: () => l('Sạc', 'Charging'), discharging: () => l('Xả', 'Discharging'),
  idle: () => l('Nhàn rỗi', 'Idle'), maintenance: () => l('Bảo trì', 'Maintenance'),
  unknown: () => l('Chưa xác định', 'Unknown'),
};
const clock = minute => String(Math.floor(minute / 60)).padStart(2, '0') + ':' + String(minute % 60).padStart(2, '0');
const duration = minute => `${Math.floor(minute / 60)} h ${minute % 60} m`;
const svg = (name, attrs = {}, text = '') => {
  const node = document.createElementNS('http://www.w3.org/2000/svg', name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  node.textContent = text; return node;
};

const DAY = 86400000;
const calendarDay = day => typeof day === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(day) &&
  day.slice(0, 4) !== '0000' && Number.isFinite(Date.parse(day + 'T00:00:00Z')) &&
  new Date(day + 'T00:00:00Z').toISOString().slice(0, 10) === day;

// A wall-minute grid cannot represent a missing/repeated hour. Resolve both
// midnights explicitly, without falling back to the browser's local timezone.
function statusCalendar(day, zone) {
  if (!calendarDay(day) || typeof zone !== 'string' || !zone || zone.length > 100) return null;
  const nominal = Date.parse(day + 'T00:00:00Z');
  const fixed = /^UTC([+-])(\d{2}):(\d{2})$/.exec(zone);
  if (fixed) {
    const hours = +fixed[2], minutes = +fixed[3];
    if (hours > 14 || minutes > 59 || (hours === 14 && minutes)) return null;
    const offset = (hours * 60 + minutes) * 60000 * (fixed[1] === '+' ? 1 : -1);
    return {start: nominal - offset, end: nominal + DAY - offset};
  }
  try {
    const formatter = new Intl.DateTimeFormat('en-GB', {timeZone: zone, calendar: 'iso8601',
      numberingSystem: 'latn', year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23'});
    const wall = time => {
      const parts = Object.fromEntries(formatter.formatToParts(time).map(part => [part.type, part.value]));
      return Date.parse(`${parts.year.padStart(4, '0')}-${parts.month}-${parts.day}T${parts.hour}:${parts.minute}:${parts.second}Z`);
    };
    const midnight = target => {
      const offsets = new Set([-DAY, 0, DAY].map(delta => wall(target + delta) - target - delta));
      const matches = [...offsets].map(offset => target - offset).filter(time => wall(time) === target);
      return matches.length === 1 ? matches[0] : null;
    };
    const start = midnight(nominal), end = midnight(nominal + DAY);
    if (start === null || end === null || end - start !== DAY) return null;
    for (let hour = 0; hour <= 24; hour++) {
      if (wall(start + hour * 3600000) !== nominal + hour * 3600000) return null;
    }
    return {start, end};
  } catch { return null; }
}

// Own the minute timer so replacing a chart/table cannot leave a detached clock
// running. Only the clock/gaps change; no reads or state intervals are generated.
if (!customElements.get('solar-device-status-history')) {
  customElements.define('solar-device-status-history', class extends HTMLElement {
    connectedCallback() { this.tickStatusClock(); }
    disconnectedCallback() { clearTimeout(this.statusClockTimer); }
    tickStatusClock() {
      clearTimeout(this.statusClockTimer);
      if (this.updateStatusClock?.()) {
        this.statusClockTimer = setTimeout(() => this.tickStatusClock(), 60000 - Date.now() % 60000);
      }
    }
  });
}

// State durations come exclusively from the reported, half-open intervals.
// The clock partitions unreported space at whole-minute display precision only.
export function deviceStatusPlot(ui, data, tableShown) {
  const {e, div} = ui, root = e('solar-device-status-history', '', 'device-status-history');
  const segments = data?.segments;
  let previous = 0;
  if (!Array.isArray(segments) || segments.length > 1500 || segments.some(segment => {
    if (!segment || !Number.isInteger(segment.start_minute) || !Number.isInteger(segment.end_minute) ||
      segment.start_minute < previous || segment.start_minute < 0 || segment.end_minute > 1440 ||
      segment.end_minute <= segment.start_minute || typeof segment.state !== 'string' ||
      !Object.hasOwn(labels, segment.state)) return true;
    previous = segment.end_minute; return false;
  })) return e('p', l('Phản hồi trạng thái không hợp lệ.', 'Invalid status response.'), 'notice error');
  const calendar = statusCalendar(data.day, data.timezone);
  const clockError = () => e('p', l('Chưa xác định được giờ trạng thái.', 'Status clock unavailable.'), 'notice');
  if (!calendar) return clockError();
  const label = entry => entry.kind === 'reported' ? labels[entry.state]() : entry.kind === 'not-yet' ?
    l('Chưa đến giờ', 'Not yet') : l('Chưa có dữ liệu', 'No data');
  const inspected = div('device-status-inspected'); inspected.setAttribute('aria-live', 'polite');
  const legend = div('device-status-totals');
  const nodes = new Map();
  let entries = [], selectedKey = null, rovingKey = null, currentMinute = null;
  const range = entry => `${clock(entry.start_minute)} – ${clock(entry.end_minute)}`;
  const showEntry = entry => {
    inspected.dataset.kind = entry.kind;
    inspected.replaceChildren(e('strong', label(entry)), e('span', range(entry)),
      e('span', duration(entry.end_minute - entry.start_minute), 'muted'));
    if (entry.kind === 'reported') inspected.prepend(e('span', l('Đã ghi nhận', 'Reported'), 'device-status-context muted'));
  };
  const showDefault = () => {
    if (currentMinute !== null) {
      inspected.dataset.kind = 'now';
      inspected.replaceChildren(e('span', l('Hiện nay', 'Now') + ' · ' + clock(currentMinute), 'device-status-context muted'),
        e('strong', l('Chưa có dữ liệu', 'No data')));
    } else if (segments.length) showEntry({...segments.at(-1), kind: 'reported'});
    else {
      inspected.dataset.kind = 'no-data';
      inspected.replaceChildren(e('strong', l('Chưa có dữ liệu', 'No data')));
    }
  };
  const syncSelection = () => {
    for (const [key, node] of nodes) {
      node.setAttribute('aria-pressed', String(key === selectedKey));
      node.classList.toggle('is-inspected', key === selectedKey);
      node.setAttribute('tabindex', key === rovingKey ? '0' : '-1');
    }
  };
  const select = entry => { selectedKey = rovingKey = entry.key; showEntry(entry); syncSelection(); };
  const reset = () => { selectedKey = null; showDefault(); syncSelection(); };
  let ring, intervals, marker, resetButton;
  if (tableShown) {
    const table = e('table'), head = e('tr'), body = e('tbody');
    table.append(e('caption', `${data.day} · ${data.timezone}`));
    for (const name of [l('Từ', 'From'), l('Đến', 'To'), l('Trạng thái', 'Status'), l('Thời lượng', 'Duration')]) {
      const th = e('th', name); th.scope = 'col'; head.append(th);
    }
    const thead = e('thead'); thead.append(head);
    for (const segment of segments) { const row = e('tr');
      row.append(e('td', clock(segment.start_minute)), e('td', clock(segment.end_minute)),
        e('td', labels[segment.state]()), e('td', duration(segment.end_minute - segment.start_minute))); body.append(row);
    }
    table.append(thead, body); root.append(div('table-scroll', table));
    if (!segments.length) root.append(e('p', l('Chưa có dữ liệu trạng thái trong ngày này.', 'No status history for this day.'), 'muted'));
  } else {
    ring = svg('svg', {viewBox: '0 0 340 340', class: 'device-status-ring', role: 'group', 'aria-label': l('Trạng thái trong 24 giờ', '24-hour status')});
    ring.append(svg('circle', {cx: 170, cy: 170, r: 130, class: 'device-status-track'}));
    intervals = svg('g'); ring.append(intervals);
    const face = svg('g', {class: 'device-status-clock-face', 'aria-hidden': 'true'});
    face.append(svg('circle', {cx: 170, cy: 170, r: 104, class: 'device-status-clock-track'}));
    for (let hour = 0; hour < 24; hour++) {
      face.append(svg('line', {x1: 170, x2: 170, y1: 66, y2: hour % 6 ? 70 : 75,
        transform: `rotate(${hour * 15} 170 170)`, class: 'device-status-tick' + (hour % 6 ? '' : ' major')}));
    }
    for (const [x, y, text] of [[170, 88, '00'], [258, 174, '06'], [170, 260, '12'], [82, 174, '18']]) face.append(svg('text', {x, y, 'text-anchor': 'middle'}, text));
    marker = svg('g', {class: 'device-status-now', role: 'img'});
    marker.append(svg('line', {x1: 170, x2: 170, y1: 21, y2: 55}), svg('circle', {cx: 170, cy: 21, r: 3}));
    ring.append(face, marker);
    resetButton = e('button', '', 'secondary device-status-reset'); resetButton.type = 'button'; resetButton.onclick = reset;
    const help = e('span', l('← → Xem · Home / End · Esc Trở lại', '← → Inspect · Home / End · Esc Reset'), 'small muted device-status-help');
    ring.setAttribute('aria-description', help.textContent);
    ring.onpointerleave = () => { if (!ring.contains(document.activeElement)) reset(); };
    ring.onfocusout = event => { if (!ring.contains(event.relatedTarget)) reset(); };
    root.append(div('device-status-dial', ring, inspected), div('device-status-controls', resetButton, help));
  }
  root.append(legend, e('p', `${data.day} · ${data.timezone}`, 'small muted'));

  const update = () => {
    const now = Date.now();
    if (!Number.isFinite(now) || !Number.isFinite(+new Date(now)) || now < calendar.start) {
      root.replaceChildren(clockError()); return false;
    }
    currentMinute = now < calendar.end ? Math.floor((now - calendar.start) / 60000) : null;
    // Reject future reported time rather than clipping, extending or reclassifying
    // source intervals. The UI grid has whole-minute precision.
    if (currentMinute !== null && segments.some(segment => segment.end_minute > currentMinute)) {
      root.replaceChildren(e('p', l('Phản hồi trạng thái không hợp lệ.', 'Invalid status response.'), 'notice error')); return false;
    }
    entries = [];
    const elapsed = currentMinute ?? 1440;
    const gap = (start, end, index) => {
      for (const [kind, from, to] of [['no-data', start, Math.min(end, elapsed)], ['not-yet', Math.max(start, elapsed), end]]) {
        if (to > from) entries.push({key: `${index}-${kind}`, kind, start_minute: from, end_minute: to});
      }
    };
    let end = 0;
    segments.forEach((segment, index) => {
      gap(end, segment.start_minute, index);
      entries.push({...segment, key: `reported-${index}`, kind: 'reported'}); end = segment.end_minute;
    });
    gap(end, 1440, segments.length);
    if (ring) {
      const keys = new Set(entries.map(entry => entry.key));
      const focusRemoved = [...nodes].some(([key, node]) => !keys.has(key) && node === document.activeElement);
      for (const [key, node] of nodes) if (!keys.has(key)) { node.remove(); nodes.delete(key); }
      if (!keys.has(selectedKey)) selectedKey = null;
      if (!keys.has(rovingKey)) rovingKey = entries.find(entry => entry.kind === 'reported')?.key || entries[0]?.key;
      for (const entry of entries) {
        let arc = nodes.get(entry.key);
        if (!arc) {
          arc = svg('circle', {cx: 170, cy: 170, r: 130, pathLength: 1440,
            transform: 'rotate(-90 170 170)', role: 'button'});
          arc.onfocus = arc.onpointerenter = arc.onclick = () => select(arc.statusEntry);
          arc.onkeydown = event => {
            const index = entries.findIndex(item => item.key === arc.statusEntry.key);
            const target = {ArrowLeft: index - 1, ArrowUp: index - 1, ArrowRight: index + 1,
              ArrowDown: index + 1, Home: 0, End: entries.length - 1}[event.key];
            if (target !== undefined) {
              event.preventDefault(); const next = entries[Math.max(0, Math.min(entries.length - 1, target))];
              select(next); nodes.get(next.key).focus();
            } else if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); select(arc.statusEntry); }
            else if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); reset(); }
          };
          nodes.set(entry.key, arc); intervals.append(arc);
        }
        arc.statusEntry = entry;
        arc.setAttribute('class', 'device-status-interval ' + (entry.kind === 'reported' ? 'device-status-arc ' + entry.state : 'device-status-gap ' + entry.kind));
        arc.setAttribute('data-kind', entry.kind);
        arc.setAttribute('aria-label', `${label(entry)} ${range(entry)}`);
        arc.setAttribute('stroke-dasharray', `${entry.end_minute - entry.start_minute} 1440`);
        arc.setAttribute('stroke-dashoffset', -entry.start_minute);
      }
      marker.setAttribute('visibility', currentMinute === null ? 'hidden' : 'visible');
      marker.setAttribute('aria-hidden', String(currentMinute === null));
      if (currentMinute !== null) {
        marker.setAttribute('transform', `rotate(${currentMinute / 4} 170 170)`);
        marker.setAttribute('aria-label', l('Hiện nay', 'Now') + ' · ' + clock(currentMinute));
      } else marker.removeAttribute('aria-label');
      resetButton.textContent = currentMinute === null ? l('Đã ghi nhận gần nhất', 'Last reported') : l('Hiện nay', 'Now');
      const selected = entries.find(entry => entry.key === selectedKey);
      selected ? showEntry(selected) : showDefault(); syncSelection();
      if (focusRemoved) resetButton.focus();
    }
    const totals = new Map();
    for (const entry of [...entries.filter(entry => entry.kind === 'reported'), ...entries.filter(entry => entry.kind !== 'reported')]) {
      const key = entry.kind === 'reported' ? entry.state : entry.kind;
      const total = totals.get(key) || {entry, minutes: 0};
      total.minutes += entry.end_minute - entry.start_minute; totals.set(key, total);
    }
    legend.replaceChildren();
    for (const [state, {entry, minutes}] of totals) {
      const key = div('device-status-key ' + state, e('span', label(entry)), e('strong', duration(minutes)));
      key.dataset.minutes = String(minutes); legend.append(key);
    }
    return currentMinute !== null;
  };
  // Validate before returning, including table mode. Mount/reconnect rechecks the
  // clock; subsequent ticks preserve the reported arc nodes and keyboard focus.
  if (update()) root.updateStatusClock = update;
  return root;
}
