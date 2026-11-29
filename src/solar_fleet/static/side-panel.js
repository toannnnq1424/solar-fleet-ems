import { l } from './i18n.js';
import { icon } from './icons.js';

let active = null, serial = 0;

export function closeSidePanel() { active?.close(); }

// Native modal focus/Escape handling; one shared side panel for every workspace.
// Closing it preserves the underlying dialog, selections and active monitors.
export function openSidePanel(ui, title, ...children) {
  active?.close();
  const {e, div, btn} = ui;
  const panel = e('dialog', '', 'side-panel');
  const heading = e('h2', title);
  heading.id = 'side-panel-title-' + ++serial;
  panel.setAttribute('aria-labelledby', heading.id);
  const close = btn('', () => panel.close(), 'icon-button');
  close.append(icon('close'));
  close.setAttribute('aria-label', l('Đóng bảng thông tin', 'Close information panel'));
  panel.append(div('side-panel-heading', heading, close), div('side-panel-content', ...children));
  panel.addEventListener('close', () => { if (active === panel) active = null; panel.remove(); }, {once: true});
  document.body.append(panel);
  active = panel;
  panel.showModal();
  close.focus();
  return panel;
}
