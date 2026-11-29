import { l, number } from './i18n.js';

function svg(tag, attrs = {}, text = '') {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  node.textContent = text;
  return node;
}

// A display scale, never a power limit or acceptance decision. Missing ratings,
// signed/out-of-scale values and expired readings do not produce a false needle.
export function powerDial(power, rating) {
  const valueKnown = typeof power === 'number' && Number.isFinite(power);
  const scaleKnown = typeof rating === 'number' && Number.isFinite(rating) && rating > 0;
  const ratio = valueKnown && scaleKnown ? power / rating : null;
  const inScale = ratio != null && ratio >= 0 && ratio <= 1;
  const root = svg('svg', {viewBox: '0 0 300 270', class: 'equipment-power-dial',
    role: 'img', 'aria-label': l('Công suất AC hiện tại', 'Current AC output power')});
  const point = (angle, radius) => {
    const radians = angle * Math.PI / 180;
    return [150 + radius * Math.cos(radians), 145 + radius * Math.sin(radians)];
  };
  const from = point(150, 94), to = point(390, 94);
  root.append(svg('path', {d: `M${from} A94 94 0 1 1 ${to}`, class: 'power-dial-track'}));
  for (let i = 0; i <= 30; i++) {
    const [x1, y1] = point(150 + 240 * i / 30, 111);
    const [x2, y2] = point(150 + 240 * i / 30, i % 5 ? 119 : 123);
    root.append(svg('line', {x1, y1, x2, y2,
      class: 'power-dial-tick' + (inScale && i / 30 <= ratio ? ' is-active' : '')}));
  }
  root.append(svg('circle', {cx: 150, cy: 145, r: 76, class: 'power-dial-disc'}));
  if (inScale) {
    const [x, y] = point(150 + 240 * ratio, 108);
    const [a, b] = point(150 + 240 * ratio - 3, 83);
    const [c, d] = point(150 + 240 * ratio + 3, 83);
    root.append(svg('path', {d: `M${a} ${b} L${x} ${y} L${c} ${d} Z`, class: 'power-dial-needle'}));
  }
  root.append(svg('text', {x: 150, y: 146, 'text-anchor': 'middle', class: 'device-report-current'},
    valueKnown ? number(power, 2) + ' kW' : '—'),
  svg('text', {x: 150, y: 169, 'text-anchor': 'middle', class: 'power-dial-label'},
    l('Công suất hiện tại', 'Current output')));
  if (ratio != null && !inScale) root.append(svg('text', {
    x: 150, y: 244, 'text-anchor': 'middle', class: 'power-dial-overflow'},
  l('Ngoài thang hiển thị', 'Outside display scale')));
  return root;
}

// Original vendor-neutral vector. It is an illustration of the equipment type,
// not a model photograph, online-state indicator or hardware compatibility claim.
export function equipmentIllustration(type = '') {
  const storage = /BAT|STORAGE/.test(String(type).toUpperCase());
  const root = svg('svg', {viewBox: '0 0 300 250', class: 'equipment-illustration',
    role: 'img', 'aria-label': storage ? l('Minh họa bộ lưu trữ', 'Storage illustration') :
      l('Minh họa thiết bị điện', 'Electrical equipment illustration')});
  root.append(svg('ellipse', {cx: 156, cy: 222, rx: 92, ry: 12, class: 'equipment-shadow'}),
    svg('path', {d: 'M223 38 L240 50 V206 L223 220 Z', class: 'equipment-case-side'}),
    svg('rect', {x: 62, y: 32, width: 164, height: 188, rx: 17, class: 'equipment-case-front'}),
    svg('rect', {x: 73, y: 43, width: 142, height: 162, rx: 11, class: 'equipment-case-inset'}));
  for (const x of [80, 208]) for (const y of [51, 198]) root.append(svg('circle', {
    cx: x, cy: y, r: 2, class: 'equipment-case-screw'}));
  if (storage) {
    for (let i = 0; i < 3; i++) root.append(svg('rect', {
      x: 87, y: 70 + i * 38, width: 115, height: 29, rx: 5, class: 'equipment-module'}));
  } else {
    root.append(svg('rect', {x: 113, y: 91, width: 62, height: 41, rx: 5, class: 'equipment-display'}),
      svg('path', {d: 'M139 99 L132 113 H143 L139 125 L156 107 H145 L150 99 Z', class: 'equipment-mark'}));
    for (let i = 0; i < 6; i++) root.append(svg('line', {
      x1: 111 + i * 13, y1: 157, x2: 111 + i * 13, y2: 175, class: 'equipment-vent'}));
  }
  for (let i = 0; i < 5; i++) root.append(svg('rect', {
    x: 97 + i * 22, y: 217, width: 11, height: 12, rx: 2, class: 'equipment-port'}));
  return root;
}
