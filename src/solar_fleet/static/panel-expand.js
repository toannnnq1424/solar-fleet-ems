import { icon } from './icons.js';
import { l } from './i18n.js';

let fallbackPanel = null;
let restoreBackground = [];
const pending = new WeakSet();
export function expandedPanel() {
  return document.fullscreenElement || (fallbackPanel?.isConnected ? fallbackPanel : null);
}
function updateButtons() {
  for (const button of document.querySelectorAll('[data-panel-expand]')) {
    const panel = button.closest('.card');
    const expanded = document.fullscreenElement === panel || fallbackPanel === panel;
    const label = l(expanded ? 'Thu nhỏ: ' : 'Phóng to: ', expanded ? 'Collapse: ' : 'Expand: ') + panel.dataset.panelTitle;
    button.setAttribute('aria-label', label);
    button.setAttribute('aria-expanded', String(expanded));
    button.title = label;
    button.replaceChildren(icon(expanded ? 'minimize' : 'maximize'));
    if (panel.dataset.expanded !== String(expanded)) {
      panel.dataset.expanded = String(expanded);
      panel.dataset.expansionVersion = String(Number(panel.dataset.expansionVersion || 0) + 1);
    }
  }
  document.dispatchEvent(new Event('panel-expansion-change'));
}
function closeFallback() {
  const panel = fallbackPanel;
  panel?.classList.remove('panel-expanded-fallback');
  for (const [element, wasInert] of restoreBackground) element.inert = wasInert;
  restoreBackground = [];
  if (panel) {
    for (const name of ['role', 'aria-modal', 'aria-label', 'tabindex']) {
      const value = panel.expansionAttributes[name];
      if (value === null) panel.removeAttribute(name); else panel.setAttribute(name, value);
    }
  }
  fallbackPanel = null;
  updateButtons();
  if (panel?.isConnected) panel.querySelector('[data-panel-expand]')?.focus();
}
function openFallback(panel) {
  fallbackPanel = panel;
  panel.expansionAttributes = Object.fromEntries(['role', 'aria-modal', 'aria-label', 'tabindex']
    .map(name => [name, panel.getAttribute(name)]));
  panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true');
  panel.setAttribute('aria-label', panel.dataset.panelTitle); panel.tabIndex = -1;
  // Keep ancestors (including an existing device dialog) available; isolate only siblings.
  for (let node = panel; node.parentElement; node = node.parentElement) {
    for (const sibling of node.parentElement.children) {
      if (sibling === node || !(sibling instanceof HTMLElement)) continue;
      restoreBackground.push([sibling, sibling.inert]); sibling.inert = true;
    }
    if (node.parentElement === document.body) break;
  }
  panel.classList.add('panel-expanded-fallback');
  updateButtons(); panel.querySelector('[data-panel-expand]')?.focus();
}
export async function togglePanelExpansion(panel) {
  if (pending.has(panel)) return;
  pending.add(panel);
  try {
    if (document.fullscreenElement === panel) {
      // A browser can leave fullscreen before this click completes (for example Esc).
      try { await document.exitFullscreen(); } catch { updateButtons(); }
    }
    else if (fallbackPanel === panel) closeFallback();
    else {
      if (fallbackPanel) closeFallback();
      // Expand inside the application, not the browser's native fullscreen.
      // Embedded browsers can revoke fullscreen on focus/window changes. Keep
      // the same mounted card (and its polling/selection) until explicit close.
      if (panel.isConnected) openFallback(panel);
    }
  } finally { pending.delete(panel); }
}
document.addEventListener('fullscreenchange', updateButtons);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) return;
  // Background timers may be suspended. Resume the mounted flow immediately,
  // preserving its selected scope, view and controls in either expansion mode.
  for (const flow of expandedPanel()?.querySelectorAll('solar-energy-flow') || []) {
    flow.refreshExpanded?.(true);
  }
});
window.addEventListener('hashchange', () => { if (fallbackPanel) closeFallback(); });
new MutationObserver(() => {
  if (fallbackPanel && !fallbackPanel.isConnected) closeFallback();
}).observe(document.documentElement, {childList: true, subtree: true});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && document.fullscreenElement) {
    event.preventDefault(); event.stopPropagation();
    document.exitFullscreen().catch(updateButtons);
    return;
  }
  if (!fallbackPanel) return;
  if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); closeFallback(); }
  else if (event.key === 'Tab') {
    const focusable = [...fallbackPanel.querySelectorAll('button,a[href],input,select,textarea,[tabindex]')]
      .filter(el => !el.disabled && el.tabIndex >= 0 && !el.closest('[inert]') && el.getClientRects().length);
    const first = focusable[0], last = focusable.at(-1);
    if (!first) { event.preventDefault(); fallbackPanel.focus(); }
    else if (event.shiftKey && (document.activeElement === first || !fallbackPanel.contains(document.activeElement))) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && (document.activeElement === last || !fallbackPanel.contains(document.activeElement))) {
      event.preventDefault(); first.focus();
    }
  }
}, true);

export function addPanelExpansion(panel, title) {
  panel.classList.add('expandable-panel');
  panel.dataset.panelTitle = title;
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'panel-expand-button';
  button.dataset.panelExpand = '';
  button.setAttribute('aria-label', l('Phóng to: ', 'Expand: ') + title);
  button.setAttribute('aria-expanded', 'false');
  button.title = button.getAttribute('aria-label');
  button.append(icon('maximize'));
  const note = document.createElement('p');
  note.className = 'panel-snapshot-note';
  note.textContent = l('Nhấn Esc hoặc Thu nhỏ để quay lại.',
    'Press Esc or Collapse to return.');
  panel.querySelector('h2')?.after(note);
  button.onclick = () => togglePanelExpansion(panel);
  // The heading becomes sticky in expanded view, keeping the close action
  // reachable after scrolling without a separate detached overlay/control.
  const heading = panel.querySelector('h2');
  if (heading) heading.setAttribute('aria-label', title);
  (heading || panel).append(button);
  return panel;
}
