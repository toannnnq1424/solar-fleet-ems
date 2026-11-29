import { l } from './i18n.js';
import { icon } from './icons.js';

// Native scrolling supports touch, trackpads and keyboard focus in the same viewport.
export function wideTable(viewport, label, {actions = false, scrollEdges = false} = {}) {
  viewport.classList.add('wide-table');
  viewport.toggleAttribute('data-pin-actions', actions);
  viewport.setAttribute('role', 'region');
  viewport.setAttribute('aria-label', label);
  viewport.tabIndex = 0;
  viewport.querySelectorAll('thead th').forEach(cell => { cell.scope = 'col'; });
  if (scrollEdges) viewport.append(document.createElement('solar-wide-table-edges'));
  return viewport;
}

if (!customElements.get('solar-wide-table-edges')) {
  customElements.define('solar-wide-table-edges', class extends HTMLElement {
    connectedCallback() {
      const viewport = this.parentElement;
      if (!viewport) return;
      this.viewport = viewport;
      this.update = () => {
        const offset = Math.abs(viewport.scrollLeft);
        viewport.toggleAttribute('data-scroll-start-available', offset > 1);
        viewport.toggleAttribute('data-scroll-end-available', offset + viewport.clientWidth < viewport.scrollWidth - 1);
      };
      viewport.addEventListener('scroll', this.update, {passive: true});
      this.observer = new ResizeObserver(this.update);
      this.observer.observe(viewport);
      this.observer.observe(viewport.querySelector('table'));
      this.update();
    }
    disconnectedCallback() {
      this.viewport?.removeEventListener('scroll', this.update);
      this.observer?.disconnect();
    }
  });
}

export function replaceKeepingTablePosition(host, replacement) {
  const previous = host.querySelector('.wide-table');
  const left = previous?.scrollLeft ?? 0, top = previous?.scrollTop ?? 0;
  host.replaceChildren(replacement);
  const viewport = host.querySelector('.wide-table');
  if (viewport) { viewport.scrollLeft = left; viewport.scrollTop = top; }
}

// A display preference scoped to the current account and browser session.
export function tableColumnPicker(ui, key, columns, update) {
  const {e, div, state} = ui;
  const preferences = state.tableColumnPreferences ||= {};
  const user = state.me?.user?.id || '';
  const hidden = preferences[JSON.stringify([user,key])] ||= new Set();
  const root = e('details', '', 'table-column-picker');
  const summary = e('summary', '', 'secondary');
  summary.append(icon('settings'), e('span', l('Cột hiển thị', 'Visible columns')));
  const items = div('table-column-options');
  const reset = e('button', l('Mặc định', 'Reset columns'), 'secondary');
  reset.type = 'button';
  reset.onclick = () => {
    hidden.clear();
    for (const checkbox of items.querySelectorAll('input')) checkbox.checked = true;
    update();
  };
  function setColumns(options) {
    const rows = options.map(({id, label}) => {
      const checkbox = e('input'); checkbox.type = 'checkbox';
      checkbox.checked = !hidden.has(id);
      checkbox.onchange = () => {
        if (checkbox.checked) hidden.delete(id); else hidden.add(id);
        update();
      };
      const row = e('label');
      row.append(checkbox,e('span',label));
      return row;
    });
    items.replaceChildren(...rows,reset);
  }
  setColumns(columns);
  root.append(summary,items);
  root.onkeydown = event => {
    if (event.key !== 'Escape' || !root.open) return;
    event.stopPropagation();
    root.open = false;
    summary.focus();
  };
  return {root, setColumns, visible: id => !hidden.has(id)};
}

// A long day can have 1,440 source timestamps. Keep each time window bounded;
// moving between windows preserves the source ordering and every available value.
if (!customElements.get('solar-time-matrix-fit')) {
  customElements.define('solar-time-matrix-fit', class extends HTMLElement {
    connectedCallback() {
      this.observer = new ResizeObserver(([entry]) => this.resize?.(entry.contentRect.width));
      this.observer.observe(this.parentElement);
    }
    disconnectedCallback() { this.observer?.disconnect(); }
  });
}

export function timeMatrix(ui, label, times, columns, windowChanged, start = 0) {
  const {e, div} = ui;
  const root = div('vendor-time-matrix' + (label.fit ? ' fitted-time-matrix' : ''));
  const grid = div('vendor-time-grid');
  const range = e('span', '', 'small muted');
  range.setAttribute('role', 'status');
  const fittedSize = width => {
    const reserved = Math.min(145, width * .32) + (label.summary ? 90 : 0) + 12;
    return Math.max(1, Math.floor((width - reserved) / 88));
  };
  const lastPage = size => Math.max(0, Math.ceil(times.length / size) - 1);
  let size = label.fit ? fittedSize(680) : 60, last = lastPage(size);
  let anchor = Math.min(Math.max(0, label.fit ? start : start * size), Math.max(0, times.length - 1));
  let window = Math.min(Math.floor(anchor / size), last);
  const previous = e('button', label.previous, 'secondary');
  const next = e('button', label.next, 'secondary');
  previous.type = next.type = 'button';
  previous.onclick = () => move(window - 1);
  next.onclick = () => move(window + 1);
  const jump = label.jump ? e('select') : null;
  if (jump) {
    jump.setAttribute('aria-label', label.jump);
    jump.onchange = () => move(Number(jump.value));
  }
  function updateJump() {
    if (!jump || !times.length) return;
    const options = [];
    for (let index = 0; index <= last; index++) {
      const first = index * size;
      const option = e('option', times[first] + ' – ' + times[Math.min(first + size, times.length) - 1]);
      option.value = index;
      options.push(option);
    }
    jump.replaceChildren(...options);
  }
  const steps = div('vendor-time-steps', previous, jump, next);
  const navigation = div('vendor-time-navigation', range, steps);
  function move(index) {
    window = index;
    anchor = window * size;
    windowChanged(window, anchor);
    draw();
    if (document.activeElement === previous && previous.disabled) next.focus();
    else if (document.activeElement === next && next.disabled) previous.focus();
  }
  function draw() {
    const offset = window * size, shown = times.slice(offset, offset + size);
    const table = e('table');
    const head = e('thead'), row = e('tr'), body = e('tbody');
    row.append(e('th', label.metric), ...(label.summary ? [e('th', label.summary, 'matrix-total')] : []),
      ...shown.map(stamp => e('th', stamp)));
    head.append(row);
    let section;
    for (const [name, value, total, group] of columns) {
      if (group && group !== section) {
        section = group;
        const heading = e('th', e('span', group));
        heading.colSpan = row.cells.length;
        body.append(e('tr', heading, 'time-matrix-group'));
      }
      const cells = e('tr'), heading = e('th', name);
      heading.scope = 'row';
      cells.append(heading, ...(label.summary ? [e('td', total ?? '—', 'matrix-total')] : []),
        ...shown.map((_, index) => e('td', value(offset + index))));
      body.append(cells);
    }
    table.append(head, body);
    grid.replaceChildren(wideTable(div('table-scroll', table), label.table));
    range.textContent = label.range(offset + 1, offset + shown.length, times.length);
    if (jump) jump.value = String(window);
    previous.disabled = window === 0;
    next.disabled = window >= last;
    steps.hidden = last === 0;
  }
  if (label.fit) {
    const fit = e('solar-time-matrix-fit');
    fit.hidden = true;
    fit.resize = width => {
      if (!width) return;
      const newSize = Math.min(fittedSize(width), times.length || 1);
      if (size === newSize) return;
      const restoreFocus = grid.contains(document.activeElement);
      size = newSize;
      last = lastPage(size);
      window = Math.min(Math.floor(anchor / size), last);
      updateJump(); draw();
      if (restoreFocus) grid.firstElementChild?.focus({preventScroll:true});
    };
    root.append(fit);
  }
  updateJump(); draw();
  root.append(navigation, grid);
  return root;
}
