import { l, number, date } from './i18n.js';
import { lastVendorMeasurement, vendorReceiptFresh, vendorMeasurementFresh } from './vendor-freshness.js';
import { icon } from './icons.js';
import { expandedPanel } from './panel-expand.js';
import { readingEventApplies } from './vendor-live-panel.js';

// Design references: SEM flow card (MIT), evcc Energyflow. Independent rendering
// on the global design system; no HA services, zero-filled sensors or inline CSS.
const branches = [
  ['pv_w', 'solar', 'Điện mặt trời', 'Solar PV', 'data'],
  ['grid_w', 'grid', 'Lưới điện', 'Grid', 'data'],
  ['battery_w', 'battery', 'Pin / BMS', 'Battery / BMS', 'control'],
  ['load_w', 'load', 'Tải tiêu thụ', 'Site load', 'data'],
  ['eps_w', 'backup', 'EPS / Dự phòng', 'EPS / Backup', 'devices'],
  ['generator_w', 'generator', 'Máy phát điện', 'Generator', 'devices'],
];

// All views share one snapshot and sign contract. These are presentation
// coordinates, not verified electrical topology or source-to-sink allocation.
// Unallocated readings remain independent branches, without a fictitious device.
const layouts = {
  compass: {
    solar: 'M300 168 V240', grid: 'M168 300 H240',
    battery: 'M300 360 V432', load: 'M360 300 H432',
    backup: 'M260 360 V390 Q260 414 235 414 H100 V450',
    generator: 'M500 450 V414 H365 Q340 414 340 390 V360',
  },
  circuit: {
    solar: 'M100 150 V270 Q100 285 120 285 H246',
    grid: 'M500 150 V270 Q500 285 480 285 H354',
    battery: 'M246 315 H120 Q100 315 100 335 V450',
    load: 'M354 315 H480 Q500 315 500 335 V450',
    backup: 'M300 360 V450',
    generator: 'M164 300 H222 Q230 300 246 300',
  },
  isometric: {
    solar: 'M172 380 L270 330', grid: 'M444 250 L342 288',
    battery: 'M294 288 L286 258', load: 'M354 330 L425 382',
    backup: 'M300 348 L210 450',
    generator: 'M100 210 L270 300',
  },
};

// A balanced set of totals does not establish pairwise source/destination
// transfers. Each path terminates at a distinct port of the measured scope.
// No source-to-load route is inferred, even when the totals happen to balance.

const graphPorts = {
  compass: {solar:[300,90], grid:[90,300], battery:[300,510], load:[510,300], backup:[90,510], generator:[510,510]},
  isometric: {solar:[144,372], grid:[474,180], battery:[282,180], load:[444,432], backup:[150,510], generator:[90,150]},
};
const portDetails = Object.fromEntries(branches.map(([metric, tone, vi, en]) => [tone, {metric, vi, en}]));

function graphPath(geometry, source, target) {
  const [x0, y0] = graphPorts[geometry][source];
  const [x1, y1] = graphPorts[geometry][target];
  const length = Math.hypot(x1 - x0, y1 - y0);
  const dx = (x1 - x0) / length, dy = (y1 - y0) / length;
  const edge = Math.min(length / 3, geometry === 'compass' ? 76 : 48);
  // A slight bend separates crossing paths and two independently reported directions.
  return `M${x0 + dx * edge} ${y0 + dy * edge} Q${(x0 + x1) / 2 - dy * 35} ${(y0 + y1) / 2 + dx * 35} ${x1 - dx * edge} ${y1 - dy * edge}`;
}

function observableLinks(graph) {
  if (!vendorMeasurementFresh(graph?.meta)) return [];
  const edges = new Map();
  for (const link of graph.links) {
    const {source, target} = link;
    if (source === target || !Object.hasOwn(portDetails, source) || !Object.hasOwn(portDetails, target)) continue;
    if ([source, target].some(port => graph.power[portDetails[port].metric] === 0)) continue;
    edges.set(source + ':' + target, link);
  }
  return [...edges.values()];
}

function svgNode(tag, attributes, ...children) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, val] of Object.entries(attributes)) {
    if (val != null) node.setAttribute(key, String(val));
  }
  for (const child of children) {
    if (typeof child === 'string') node.textContent = child;
    else if (child) node.append(child);
  }
  return node;
}

function flowWire(tone, path, attributes = {}) {
  const wire = svgNode('g', {class:`power-branch tone-${tone}`, ...attributes});
  const moving = svgNode('path', {d:path, class:'power-wire-motion'});
  const arrow = svgNode('path', {d:'M-7 -5 L4 0 L-7 5 L-3 0 Z', class:'power-wire-arrow'});
  wire.append(svgNode('path', {d:path, class:'power-wire-track'}), moving, arrow);
  return {wire, moving, arrow};
}

// --- Rich SVG Geometry Illustrations for Energy Flow Nodes -----------------

function solarPvIllustration() {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg solar-art', 'aria-hidden': 'true' });
  // Sun in top-right with radiating rays
  const sun = svgNode('circle', { cx: '36', cy: '11', r: '5.5', fill: '#f59e0b', opacity: '0.9' });
  const rays = svgNode('g', { stroke: '#f59e0b', 'stroke-width': '1.3', 'stroke-linecap': 'round', opacity: '0.85' });
  rays.append(
    svgNode('line', { x1: '36', y1: '2', x2: '36', y2: '4' }),
    svgNode('line', { x1: '43', y1: '4', x2: '41.5', y2: '5.5' }),
    svgNode('line', { x1: '45', y1: '11', x2: '43', y2: '11' }),
    svgNode('line', { x1: '29', y1: '4', x2: '30.5', y2: '5.5' }),
  );

  // Tilted PV Panel 1 (left module)
  const p1 = svgNode('polygon', {
    points: '5,37 17,19 30,19 18,37',
    fill: 'var(--surface)',
    stroke: 'currentColor',
    'stroke-width': '1.8',
    'stroke-linejoin': 'round',
  });
  const lH1 = svgNode('line', { x1: '11', y1: '28', x2: '24', y2: '28', stroke: 'currentColor', 'stroke-width': '0.9', opacity: '0.6' });
  const lV1 = svgNode('line', { x1: '12', y1: '37', x2: '23', y2: '19', stroke: 'currentColor', 'stroke-width': '0.9', opacity: '0.6' });

  // Tilted PV Panel 2 (right module)
  const p2 = svgNode('polygon', {
    points: '20,37 32,19 43,19 31,37',
    fill: 'var(--surface)',
    stroke: 'currentColor',
    'stroke-width': '1.8',
    'stroke-linejoin': 'round',
  });
  const lH2 = svgNode('line', { x1: '26', y1: '28', x2: '37', y2: '28', stroke: 'currentColor', 'stroke-width': '0.9', opacity: '0.6' });
  const lV2 = svgNode('line', { x1: '26', y1: '37', x2: '37', y2: '19', stroke: 'currentColor', 'stroke-width': '0.9', opacity: '0.6' });

  // Mounting structure
  const mount = svgNode('path', {
    d: 'M12 37 L12 43 M24 37 L24 43 M32 37 L32 43 M7 43 H38',
    stroke: 'currentColor',
    'stroke-width': '1.4',
    'stroke-linecap': 'round',
    opacity: '0.45'
  });

  svg.append(sun, rays, mount, p1, lH1, lV1, p2, lH2, lV2);
  return svg;
}

function gridIllustration() {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg grid-art', 'aria-hidden': 'true' });
  const tower = svgNode('g', { stroke: 'currentColor', 'stroke-width': '1.5', 'stroke-linejoin': 'round', 'stroke-linecap': 'round', fill: 'none' });

  // Pylon lattice legs tapering from bottom to top
  const legs = svgNode('path', { d: 'M13 44 L21 17 L24 6 L27 17 L35 44' });

  // Upper & lower transmission crossarms
  const crossarm1 = svgNode('line', { x1: '11', y1: '17', x2: '37', y2: '17' });
  const crossarm2 = svgNode('line', { x1: '6', y1: '25', x2: '42', y2: '25' });

  // Lattice diagonal cross-bracing
  const lattice = svgNode('path', {
    d: 'M18 44 L30 33 M30 44 L18 33 M18 33 L28 25 M30 33 L20 25 M20 25 L26 17 M28 25 L22 17 M21 17 L24 6 M27 17 L24 6',
    'stroke-width': '1.1',
    opacity: '0.6'
  });

  // Insulator strings hanging from crossarms
  const insulators = svgNode('path', {
    d: 'M11 17 V21 M37 17 V21 M6 25 V29 M42 25 V29',
    'stroke-width': '2.2',
    'stroke-linecap': 'round'
  });

  // High-tension catenary transmission lines
  const wires = svgNode('path', {
    d: 'M2 23 Q6 29 11 21 M37 21 Q42 29 46 23 M2 31 Q6 35 6 29 M42 29 Q44 35 46 31',
    'stroke-width': '1.2',
    opacity: '0.75'
  });

  const ground = svgNode('line', { x1: '10', y1: '44', x2: '38', y2: '44', opacity: '0.5' });

  tower.append(legs, crossarm1, crossarm2, lattice, insulators, wires, ground);
  svg.append(tower);
  return svg;
}

function batteryIllustration(soc = null, isCharging = false, isDischarging = false) {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg battery-art', 'aria-hidden': 'true' });
  
  // Outer battery cabinet chassis
  const chassis = svgNode('rect', {
    x: '13', y: '9', width: '22', height: '35', rx: '4',
    fill: 'var(--surface)', stroke: 'currentColor', 'stroke-width': '1.8'
  });

  // Battery terminal cathode cap (+ post)
  const terminal = svgNode('rect', {
    x: '20', y: '5', width: '8', height: '4', rx: '1.5',
    fill: 'currentColor', opacity: '0.85'
  });

  // 5 Segmented energy level bars
  const barY = [37, 31, 25, 19, 13];
  const barsGroup = svgNode('g', { class: 'battery-bars-group' });
  for (let i = 0; i < 5; i++) {
    const bar = svgNode('rect', {
      x: '16', y: String(barY[i]), width: '16', height: '4.5', rx: '1.2',
      fill: 'var(--line)', opacity: '0.3', class: 'battery-bar-segment'
    });
    barsGroup.append(bar);
  }

  // Active status glyph overlay (charging bolt or discharging arrow)
  const glyphGroup = svgNode('g', { class: 'battery-status-glyph' });

  svg.append(chassis, terminal, barsGroup, glyphGroup);
  updateBatteryIllustration(svg, soc, isCharging, isDischarging);
  return svg;
}

function updateBatteryIllustration(svg, soc, isCharging, isDischarging) {
  const bars = svg.querySelectorAll('.battery-bar-segment');
  const glyphGroup = svg.querySelector('.battery-status-glyph');
  if (!bars.length) return;

  const validSoc = Number.isFinite(soc) ? Math.max(0, Math.min(100, soc)) : null;
  const numLit = validSoc != null ? Math.ceil(validSoc / 20) : 0;
  const barColor = validSoc == null ? 'var(--line)' :
                   validSoc <= 20 ? '#ef4444' :
                   validSoc <= 50 ? '#f59e0b' : '#10b981';

  bars.forEach((bar, idx) => {
    const lit = idx < numLit;
    bar.setAttribute('fill', lit ? barColor : 'var(--line)');
    bar.setAttribute('opacity', lit ? '0.95' : '0.25');
  });

  if (glyphGroup) {
    glyphGroup.replaceChildren();
    if (isCharging) {
      const bolt = svgNode('path', {
        d: 'M25 18 L21 26 H26 L23 34 L29 25 H24 Z',
        fill: '#f59e0b', stroke: '#ffffff', 'stroke-width': '0.75',
        class: 'art-charging-bolt'
      });
      glyphGroup.append(bolt);
    } else if (isDischarging) {
      const arrow = svgNode('path', {
        d: 'M24 19 V31 M20 27 L24 31 L28 27',
        stroke: '#3b82f6', 'stroke-width': '2.2', 'stroke-linecap': 'round', 'stroke-linejoin': 'round',
        fill: 'none', class: 'art-discharging-arrow'
      });
      glyphGroup.append(arrow);
    }
  }
}


function loadIllustration() {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg load-art', 'aria-hidden': 'true' });
  const facility = svgNode('g', { stroke: 'currentColor', 'stroke-width': '1.5', 'stroke-linejoin': 'round', fill: 'none' });

  // Facility / Building profile
  const building = svgNode('path', {
    d: 'M8 42 V22 L22 10 L36 22 V42 Z',
    fill: 'var(--surface)', 'stroke-width': '1.8'
  });

  // Roof vent unit
  const roofVent = svgNode('path', { d: 'M28 15 V11 H33 V19' });

  // Warm illuminated window panes
  const win1 = svgNode('rect', { x: '13', y: '25', width: '6', height: '6', rx: '1', fill: '#f59e0b', opacity: '0.75', stroke: 'none' });
  const win2 = svgNode('rect', { x: '25', y: '25', width: '6', height: '6', rx: '1', fill: '#f59e0b', opacity: '0.75', stroke: 'none' });

  // Main doorway
  const door = svgNode('path', { d: 'M19 42 V34 H25 V42', fill: 'var(--surface)' });

  // Site energy meter widget
  const meter = svgNode('circle', { cx: '38', cy: '34', r: '5', stroke: 'currentColor', 'stroke-width': '1.2', fill: 'var(--surface)' });
  const indicator = svgNode('path', { d: 'M38 34 L40 32', stroke: 'currentColor', 'stroke-width': '1.2', 'stroke-linecap': 'round' });

  facility.append(roofVent, building, win1, win2, door, meter, indicator);
  svg.append(facility);
  return svg;
}

function backupIllustration() {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg backup-art', 'aria-hidden': 'true' });
  const shield = svgNode('path', {
    d: 'M24 6 L38 12 V24 C38 33 24 42 24 42 C24 42 10 33 10 24 V12 Z',
    fill: 'var(--surface)', stroke: 'currentColor', 'stroke-width': '1.8', 'stroke-linejoin': 'round'
  });
  const innerCrest = svgNode('path', {
    d: 'M24 10 L34 15 V23 C34 30 24 37 24 37 C24 37 14 30 14 23 V15 Z',
    fill: 'none', stroke: 'currentColor', 'stroke-width': '0.9', opacity: '0.5'
  });
  const bolt = svgNode('path', {
    d: 'M26 14 L19 24 H25 L22 34 L30 22 H24 Z',
    fill: '#06b6d4', stroke: 'currentColor', 'stroke-width': '0.75'
  });
  svg.append(shield, innerCrest, bolt);
  return svg;
}

function generatorIllustration() {
  const svg = svgNode('svg', { viewBox: '0 0 48 48', class: 'energy-art-svg generator-art', 'aria-hidden': 'true' });
  const genset = svgNode('g', { stroke: 'currentColor', 'stroke-width': '1.5', 'stroke-linejoin': 'round', fill: 'none' });
  const chassis = svgNode('rect', { x: '8', y: '16', width: '32', height: '24', rx: '3', fill: 'var(--surface)', 'stroke-width': '1.8' });
  const rotor = svgNode('circle', { cx: '30', cy: '28', r: '6', stroke: 'currentColor', 'stroke-width': '1.2' });
  const louvers = svgNode('path', {
    d: 'M12 21 H18 M12 25 H18 M12 29 H18 M12 33 H18',
    'stroke-width': '1.2', 'stroke-linecap': 'round', opacity: '0.7'
  });
  const exhaust = svgNode('path', { d: 'M14 16 V10 H20 V16', 'stroke-width': '1.4' });
  const skids = svgNode('line', { x1: '6', y1: '42', x2: '42', y2: '42', 'stroke-width': '2', 'stroke-linecap': 'round' });
  genset.append(exhaust, chassis, rotor, louvers, skids);
  svg.append(genset);
  return svg;
}

// Independently drawn orthographic 3D miniatures. Generic equipment, not a
// claimed product model or inferred wiring. Coordinates stay in code/SVG.
function equipmentModel(tone) {
  const svg = svgNode('svg', {viewBox: '0 0 180 150', class: 'power-model-art', 'aria-hidden': 'true'});
  const project = ([x, y, z]) => [90 + (x - y) * .82, 112 + (x + y) * .36 - z * .92];
  const points = vertices => vertices.map(v => project(v).join(',')).join(' ');
  const face = (vertices, cls) => svg.append(svgNode('polygon', {points: points(vertices), class: cls}));
  const line = (vertices, cls = 'model-frame') => svg.append(svgNode('polyline', {points: points(vertices), class: cls}));
  function box(x, y, z, w, d, h, kind = 'cabinet') {
    face([[x,y+d,z],[x+w,y+d,z],[x+w,y+d,z+h],[x,y+d,z+h]], `model-${kind}-front`);
    face([[x+w,y,z],[x+w,y+d,z],[x+w,y+d,z+h],[x+w,y,z+h]], `model-${kind}-side`);
    face([[x,y,z+h],[x+w,y,z+h],[x+w,y+d,z+h],[x,y+d,z+h]], `model-${kind}-top`);
  }
  box(-45, -38, -5, 90, 76, 5, 'plinth');
  if (tone === 'solar') {
    for (const y of [-34, 3]) for (const x of [-38, 3]) {
      box(x+5, y+5, 0, 3, 22, 12, 'steel');
      const z = v => 14 + (y + 30 - v) * .42;
      face([[x,y,z(y)],[x+34,y,z(y)],[x+34,y+30,z(y+30)],[x,y+30,z(y+30)]], 'model-panel');
      for (let i=1; i<4; i++) line([[x+i*8.5,y,z(y)],[x+i*8.5,y+30,z(y+30)]], 'model-panel-cell');
      for (let i=1; i<4; i++) line([[x,y+i*7.5,z(y+i*7.5)],[x+34,y+i*7.5,z(y+i*7.5)]], 'model-panel-cell');
    }
  } else if (tone === 'grid') {
    const levels = [[0,23],[35,14],[68,7],[105,2]];
    for (let i=0; i<levels.length-1; i++) {
      const [z,a] = levels[i], [nz,b] = levels[i+1];
      for (const sign of [-1,1]) {
        line([[sign*a,-a,z],[sign*b,-b,nz]]);
        line([[sign*a,a,z],[sign*b,b,nz]]);
        line([[-a,sign*a,z],[b,sign*b,nz],[-b,sign*b,nz],[a,sign*a,z]]);
      }
    }
    for (const z of [58,82]) {
      box(-39,-3,z,78,6,3,'steel');
      for (const x of [-37,37]) line([[x,0,z],[x,0,z-12]], 'model-insulator');
    }
  } else if (tone === 'battery' || tone === 'backup') {
    for (const [x,y] of [[-30,-27],[2,-27],[-30,5],[2,5]]) {
      box(x,y,0,25,22,66);
      face([[x+4,y+22,50],[x+21,y+22,50],[x+21,y+22,56],[x+4,y+22,56]], 'model-display');
      for (const z of [12,18,24]) line([[x+5,y+22,z],[x+20,y+22,z]], 'model-vent');
    }
  } else {
    box(-35,-28,0,70,56,36);
    box(-38,-31,36,76,62,5,'roof');
    box(-15,-15,41,10,10,37,'steel');
    box(4,-15,41,10,10,28,'steel');
    for (const x of [-27,-10,7,24]) face([[x,28,12],[x+8,28,12],[x+8,28,25],[x,28,25]], 'model-window');
    face([[35,-18,0],[35,-1,0],[35,-1,22],[35,-18,22]], 'model-door');
  }
  return svg;
}

function createBranchArt(tone) {
  const wrap = document.createElement('div');
  wrap.className = 'power-node-art';
  let art;
  if (tone === 'solar') art = solarPvIllustration();
  else if (tone === 'grid') art = gridIllustration();
  else if (tone === 'battery') art = batteryIllustration();
  else if (tone === 'load') art = loadIllustration();
  else if (tone === 'backup') art = backupIllustration();
  else if (tone === 'generator') art = generatorIllustration();
  else art = icon('device');
  art.classList.add('power-flat-art');
  wrap.append(art, equipmentModel(tone));
  return { wrap, art };
}

// ---------------------------------------------------------------------------

export function flowState(metric, snapshot, now = Date.now()) {
  const val = snapshot[metric], meta = snapshot.channels?.[metric];
  if (meta?.quality === 'VENDOR_REPORTED' && Number.isFinite(val)) {
    if (lastVendorMeasurement(meta, now)) return {value: val, active: false, reverse: false, status: 'LAST_REPORTED'};
    if (!vendorReceiptFresh(meta, now)) return {value: null, active: false, reverse: false, status: 'RECEIPT_EXPIRED'};
    if (metric === 'grid_magnitude_w') return {value: val, active: false, reverse: false, status: 'VENDOR_REPORTED'};
    if (vendorMeasurementFresh(meta, now)) return {value: val, active: Math.abs(val) > 10,
      reverse: val < 0, status: 'VENDOR_MONITORING'};
    return {value: val, active: false, reverse: false, status: 'VENDOR_REPORTED'};
  }
  const fresh = meta?.quality === 'GOOD' && Number.isFinite(Date.parse(meta.valid_until)) && Date.parse(meta.valid_until) > now;
  if (!fresh || !Number.isFinite(val)) return { value: null, active: false, reverse: false, status: meta?.quality === 'GOOD' ? 'STALE' : meta?.quality || 'MISSING' };
  return { value: val, active: Math.abs(val) > 10, reverse: val < 0, status: 'GOOD' };
}

class EnergyFlowElement extends HTMLElement {
  connectedCallback() {
    this.restorePresentation?.();
    this.startScope?.();
    this.startScope = null;
    this.refresh?.();
    this.timer = setInterval(() => { this.refresh?.(); this.refreshExpanded?.(); }, 1000);
    this.frame = requestAnimationFrame(time=>this.animateFrame(time));
    this.onReadings = event => { if (readingEventApplies(event, this.siteId)) this.refreshExpanded?.(true); };
    document.addEventListener('solar-readings-ready', this.onReadings);
  }
  animateFrame(time) {
    const elapsed = this.lastFrame == null ? 0 : Math.min(100,time-this.lastFrame);
    this.lastFrame=time; this.advanceMotion?.(elapsed);
    this.frame=requestAnimationFrame(next=>this.animateFrame(next));
  }
  disconnectedCallback() {
    clearInterval(this.timer); cancelAnimationFrame(this.frame); this.lastFrame=null;
    document.removeEventListener('solar-readings-ready', this.onReadings);
  }
}
if (!customElements.get('solar-energy-flow')) customElements.define('solar-energy-flow', EnergyFlowElement);

export function energyFlowCard(ui, snapshot = {}, navigate, options = {}) {
  const { e, div, btn, card, badge } = ui;
  const p = (text, cls = '') => e('p', text, cls);
  const root = document.createElement('solar-energy-flow');
  root.className = 'power-flow';
  root.siteId = options.siteId || ui.state?.site;
  const viewKey = options.preferInverter ? 'solar-energy-flow-port-view' : 'solar-energy-flow-view';
  let selectedView = options.deviceScope || options.preferInverter ? 'inverter' : 'compass';
  try {
    const saved = localStorage.getItem(viewKey);
    if (!options.deviceScope && (Object.hasOwn(layouts, saved) || saved==='inverter')) selectedView = saved;
  } catch { /* Presentation still works when browser storage is unavailable. */ }
  root.dataset.view = selectedView;
  root.dataset.scope = options.deviceScope ? 'device' : 'plant';
  let plantSnapshot = snapshot, selectedDevice = options.devices?.find(d=>d.id===options.selectedDevice)?.id || options.devices?.[0]?.id || '', scopeRequest = 0;
  const geometry = () => root.dataset.view === 'inverter' ? 'circuit' : root.dataset.view;
  const vendorGraph = () => root.dataset.scope === 'plant' && Object.hasOwn(graphPorts, geometry()) ?
    snapshot.vendorGraph : null;
  // Do not pair vendor-reported edges with numbers from a different meter/snapshot.
  const viewSnapshot = () => {
    const graph = vendorGraph();
    return graph ? {...graph.power, channels:Object.fromEntries(
      Object.keys(graph.power).map(metric => [metric, graph.meta]))} : snapshot;
  };
  const loadCurrent = () => root.dataset.scope === 'device' && options.loadDeviceSnapshot ?
    options.loadDeviceSnapshot(selectedDevice) : options.loadSnapshot?.();
  const outer = card(l('Dòng năng lượng', 'Energy flow'));
  outer.classList.add('energy-flow-card');
  outer.updatePlantSnapshot = next => {
    plantSnapshot = next || {};
    if (root.dataset.scope !== 'plant') return;
    snapshot = plantSnapshot;
    root.refresh();
  };
  const expandedNote = outer.querySelector('.panel-snapshot-note');
  let refreshing = false, lastAttempt = 0, queued = false;
  const receiptStatus = p('', 'small muted flow-receipt-status');
  receiptStatus.setAttribute('role', 'status');
  if (options.loadSnapshot && expandedNote) {
    expandedNote.textContent = l('Tự làm mới từ SolarOne · 15 giây', 'SolarOne snapshot refresh · 15 seconds');
    expandedNote.title = l('Không tăng tần suất gọi hãng. Các vùng bên ngoài cập nhật lại khi thu nhỏ.',
      'Vendor polling is unchanged. Other panels refresh after collapse.');
  }
  root.refreshExpanded = async (force = false) => {
    if (!options.loadSnapshot || !root.isConnected || document.hidden || outer.closest('[inert]') ||
        expandedPanel() && expandedPanel() !== outer) return;
    if (refreshing) { queued ||= force; return; }
    if (!force && Date.now() - lastAttempt < 15000) return;
    const version = outer.dataset.expansionVersion, request = scopeRequest;
    const expanded = expandedPanel();
    refreshing = true; lastAttempt = Date.now();
    if (latest) latest.disabled = true;
    const current = () => root.isConnected && !document.hidden && !outer.closest('[inert]') &&
      expandedPanel() === expanded && outer.dataset.expansionVersion === version && request === scopeRequest;
    try {
      const next = await loadCurrent();
      if (!current()) return;
      snapshot = next || {};
      if (root.dataset.scope === 'plant') plantSnapshot = snapshot;
      root.refresh();
      receiptStatus.textContent = l('Bản lưu SolarOne · ', 'Snapshot checked at ') + new Date().toLocaleTimeString();
      receiptStatus.title = l('Thời điểm đọc bản lưu, không phải thời điểm đo của hãng.',
        'Snapshot retrieval time, not the vendor measurement time.');
    } catch {
      if (!current()) return;
      snapshot = {};
      if (root.dataset.scope === 'plant') plantSnapshot = snapshot;
      inspected = null; inspector.hidden = true; root.refresh();
      receiptStatus.textContent = l('Không đọc được bản lưu. Kiểm tra phiên đăng nhập/kết nối; số cũ đã được ẩn.',
        'Snapshot unavailable. Check session/connection; previous values have been cleared.');
    } finally {
      refreshing = false; if (latest) latest.disabled = false;
      if (queued) { queued = false; queueMicrotask(() => root.refreshExpanded(true)); }
    }
  };
  const inspector = div('flow-reading-inspector');
  inspector.setAttribute('role', 'tooltip');
  inspector.hidden = true;
  let inspected = null;
  const inspect = entry => {
    inspected = entry;
    const shown = viewSnapshot();
    const meta = shown.channels?.[entry.metric];
    inspector.replaceChildren(e('strong', entry.label),
      div('row', e('b', entry.reading.textContent), e('span', entry.direction.textContent)),
      p(entry.source.textContent),
      p(meta?.quality === 'VENDOR_REPORTED' ? (vendorMeasurementFresh(meta) ? l('Giám sát qua cloud', 'Cloud monitoring') : l('Hãng báo cáo · thời gian đo chưa đủ điều kiện.', 'Vendor reported · measurement time unavailable or expired.')) :
        meta?.quality === 'GOOD' && flowState(entry.metric, shown).status === 'GOOD' ?
          l('Số đo hợp lệ trong cửa sổ cập nhật.', 'Accepted reading within its freshness window.') :
          l('Thiếu số đo hợp lệ hoặc số đo đã hết hạn.', 'Missing accepted reading or freshness expired.')));
    if (meta?.quality === 'VENDOR_REPORTED') inspector.append(
      ...(meta.source_device_name ? [p(l('Cổng tải dự phòng của ', 'Backup port on ') + meta.source_device_name)] : []),
      p((meta.source_timezone ? l('Giờ hãng báo cáo: ', 'Vendor clock: ') :
        l('Giờ hãng (chưa có múi giờ): ', 'Vendor clock (timezone unverified): ')) +
        (meta.source_clock || '—') + (meta.source_timezone ? ' · ' + meta.source_timezone : '')),
      p(l('SolarOne nhận: ', 'SolarOne received: ') + date(meta.received_at)),
      p(l('Hạn bản nhận, không phải giờ đo: ', 'Receipt deadline, not measurement time: ') + date(meta.receipt_valid_until)));
    if (meta?.quality === 'VENDOR_REPORTED' && !vendorReceiptFresh(meta) && !lastVendorMeasurement(meta)) inspector.append(
      p(l('Đã ẩn số cũ: bản nhận hết hạn hoặc thiếu thời hạn hợp lệ.',
        'Old values hidden: receipt expired or valid deadline unavailable.')));
    inspector.hidden = false;
  };
  const stage = div('power-flow-stage');
  const svg = svgNode('svg', { viewBox: '0 0 600 600', preserveAspectRatio: 'none', class: 'power-flow-wires', 'aria-hidden': 'true' });
  stage.append(svg);
  const converter=div('power-converter');
  converter.setAttribute('role','img');
  stage.append(converter);

  const nodes = [];
  for (const [metric, tone, vi, en, route] of branches) {
    const path = layouts[geometry()][tone];
    const {wire, moving, arrow} = flowWire(tone, path, {'data-metric':metric});
    svg.append(wire);

    const node = btn('', () => navigate(route), `power-node tone-${tone} node-${tone}`);
    node.setAttribute('aria-label', l(vi, en));
    const { wrap: artWrap, art } = createBranchArt(tone);
    const reading = e('strong', '—', 'power-value');
    const direction = p('', 'power-direction');
    const source = p('', 'small muted power-source');
    node.append(artWrap, div('power-node-heading', e('b', l(vi, en))), reading, direction, source);
    stage.append(node);
    const legend = div(`row tone-${tone}`, e('span', '●'), e('span', l(vi, en)));
    const entry = { metric, originalMetric:metric, wire, node, art, reading, direction, source, arrow, moving, legend,
      progress:.18 + nodes.length*.13, path, length:0, label: l(vi, en), tone };
    node.onpointerenter = () => inspect(entry);
    node.onfocus = () => inspect(entry);
    const hideInspector = () => { inspected = null; inspector.hidden = true; };
    node.onpointerleave = hideInspector;
    node.onblur = hideInspector;
    node.onkeydown = event => { if (event.key === 'Escape') hideInspector(); };
    nodes.push(entry);
  }

  const graphLayer = svgNode('g', {class:'power-reported-graph'});
  svg.append(graphLayer);
  const graphSummary = div('flow-reported-paths');
  graphSummary.hidden = true;
  const graphCaption = e('strong');
  const graphItems = e('ul');
  graphSummary.append(graphCaption, graphItems);
  let wires = nodes, graphSignature = '';
  const portLabel = port => l(portDetails[port].vi, portDetails[port].en);
  function showReportedPaths(graph, layout) {
    const links = graph ? observableLinks(graph) : [];
    const current = vendorMeasurementFresh(graph?.meta);
    const signature = JSON.stringify([graph?.vendor, layout, current, links]);
    if (signature !== graphSignature) {
      graphSignature = signature;
      graphLayer.replaceChildren();
      const entries = links.map(({source,target}, index) => {
        const path = graphPath(layout, source, target);
        const entry = flowWire(source, path, {'data-source':source,'data-target':target});
        entry.wire.classList.add('is-active', 'is-reported');
        graphLayer.append(entry.wire);
        const length = entry.moving.getTotalLength();
        entry.moving.setAttribute('stroke-dasharray', `20 ${length+20}`);
        return {...entry, path, length, active:true, reverse:false, progress:.32 + index % 3 * .12};
      });
      wires = nodes.concat(entries);
      graphCaption.textContent = graph ? l('Luồng ghi nhận · ', 'Reported paths · ') +
        (graph.vendor || l('Hãng', 'Vendor')) : '';
      graphItems.replaceChildren(...(links.length ?
        links.map(({source,target}) => e('li', portLabel(source) + ' → ' + portLabel(target))) :
        [e('li', current ? l('Hãng chưa ghi nhận đường đang truyền điện.', 'No active path reported.') :
          l('Chờ bản đo mới để hiển thị chiều dòng điện.', 'Waiting for a fresh reading to show directions.'))]));
    }
    graphSummary.hidden = !graph;
    return links.length;
  }

  const views = [
    ['isometric', 'Mô hình phối cảnh', 'Perspective model', 'layers'],
    ['compass', 'Sơ đồ dòng điện', 'Power flow', 'network'],
    ['circuit', 'Sơ đồ nhà máy', 'Plant diagram', 'home'],
    ['inverter', 'Biến tần', 'Inverter diagram', 'device'],
  ];
  const devicePicker = e('select');
  devicePicker.setAttribute('aria-label',l('Biến tần trên sơ đồ','Diagram inverter'));
  for (const d of options.devices || []) {
    const option=e('option',d.name || d.serial || d.id); option.value=d.id; devicePicker.append(option);
  }
  devicePicker.value=selectedDevice;
  const scopeStatus=p('', 'small muted');
  const scopeControls=div('flow-scope-controls',devicePicker,scopeStatus);
  const selectScope = async () => {
    const request=++scopeRequest;
    selectedDevice=devicePicker.value || selectedDevice;
    options.onDeviceSelection?.(selectedDevice);
    const deviceMode=root.dataset.view==='inverter';
    root.dataset.scope=deviceMode || options.deviceScope ? 'device' : 'plant';
    devicePicker.hidden=!deviceMode || !!options.deviceScope;
    scopeControls.hidden=!deviceMode;
    if (!deviceMode || options.deviceScope) { snapshot=plantSnapshot; root.refresh(); return; }
    snapshot={}; root.refresh();
    scopeStatus.textContent=selectedDevice ? l('Đang đọc biến tần…','Loading inverter…') : l('Chưa có biến tần liên kết','No linked inverter');
    if (!selectedDevice || !options.loadDeviceSnapshot) return;
    try {
      const next=await options.loadDeviceSnapshot(selectedDevice);
      if (request!==scopeRequest || !root.isConnected) return;
      snapshot=next || {}; scopeStatus.textContent=''; root.refresh();
    } catch {
      if (request!==scopeRequest || !root.isConnected) return;
      snapshot={}; scopeStatus.textContent=l('Không đọc được biến tần. Chọn lại để thử.','Unable to read inverter. Select again to retry.'); root.refresh();
    }
  };
  devicePicker.onchange=selectScope;
  scopeControls.hidden=true;
  const viewButtons = views.map(([view, vi, en, glyph]) => {
    const button = btn('', () => {
      root.dataset.view = view;
      try { localStorage.setItem(viewKey, view); } catch { /* Optional UI preference only. */ }
      for (const item of viewButtons) item.setAttribute('aria-pressed', String(item.dataset.view === view));
      selectScope();
    }, 'flow-view-button');
    button.append(icon(glyph), e('span', l(vi, en)));
    button.dataset.view = view;
    button.dataset.monitorChoice = 'energy-flow-view-' + view;
    button.setAttribute('aria-pressed', String(view === selectedView));
    return button;
  });
  const viewPicker = div('flow-view-picker', ...viewButtons);
  root.restorePresentation = () => {
    if (options.deviceScope) return;
    let view = root.dataset.view;
    try {
      const saved = localStorage.getItem(viewKey);
      if (Object.hasOwn(layouts, saved) || saved === 'inverter') view = saved;
    } catch { /* Optional display preference only. */ }
    const preferred = options.getSelectedDevice?.();
    const device = options.devices?.find(item => item.id === preferred)?.id || selectedDevice;
    if (view === root.dataset.view && device === selectedDevice) return;
    root.dataset.view = view; selectedDevice = device; devicePicker.value = device;
    for (const button of viewButtons) button.setAttribute('aria-pressed', String(button.dataset.view === view));
    selectScope();
  };
  if (options.deviceScope) viewPicker.hidden=true;
  viewPicker.setAttribute('role', 'group');
  viewPicker.setAttribute('aria-label', l('Cách xem dòng năng lượng', 'Energy flow presentation'));

  let paused = false, tableMode = false;
  const mode = btn(l('Dạng bảng', 'Table view'), () => {
    tableMode = !tableMode; root.classList.toggle('is-table', tableMode);
    mode.textContent = tableMode ? l('Sơ đồ', 'Diagram view') : l('Dạng bảng', 'Table view');
    mode.setAttribute('aria-pressed', String(tableMode));
    motion.hidden = tableMode;
  });
  const motion = btn(l('Dừng chuyển động', 'Pause motion'), () => {
    paused = !paused; root.classList.toggle('is-paused', paused);
    motion.textContent = paused ? l('Tiếp tục chuyển động', 'Resume motion') : l('Dừng chuyển động', 'Pause motion');
    motion.setAttribute('aria-pressed', String(paused));
  });
  // Read-only presentation choices, preserved by the live monitor on refresh.
  mode.dataset.monitorChoice = 'energy-flow-mode';
  mode.setAttribute('aria-pressed', 'false');
  motion.setAttribute('aria-pressed', 'false');
  motion.dataset.monitorChoice = 'energy-flow-motion';
  const latest = options.loadSnapshot ? btn(l('Đọc bản lưu mới', 'Read latest snapshot'), () => root.refreshExpanded(true)) : null;
  if (latest) {
    latest.classList.add('flow-refresh');
    latest.prepend(icon('refresh'));
  }
  const summary = badge('', 'gray');
  summary.classList.add('flow-source-badge');
  const sampleTime = e('time', '', 'flow-sample-time small muted');
  const updateText = (node, text) => { if (node.textContent !== text) node.textContent = text; };
  const motionStatus = p('', 'flow-motion-status');
  motionStatus.setAttribute('role', 'status');

  const inverterPrompt = btn(l('Xem số đo biến tần', 'View inverter readings'), () =>
    viewButtons.find(button => button.dataset.view === 'inverter').click(), 'link');
  inverterPrompt.hidden = true;

  root.refresh = () => {
    root.classList.toggle('is-hidden', document.hidden);
    let count = 0, visibleCount = 0, activeCount = 0;
    const measurementTimes = new Set();
    const lastTimes = new Set();
    const shown = viewSnapshot();
    const hasGenerator = shown.generator_w != null || shown.channels?.generator_w?.sources?.length > 0;
    stage.classList.toggle('has-generator', hasGenerator);
    const deviceMode=root.dataset.scope==='device';
    const layout = geometry();
    const graph = vendorGraph();
    root.dataset.routing = graph ? 'vendor-paths' : 'scope-ports';
    inverterPrompt.hidden = deviceMode || !selectedDevice || Object.keys(shown.channels || {}).some(
      metric => Number.isFinite(shown[metric]));
    converter.hidden = !!graph;
    activeCount += showReportedPaths(graph, layout);
    if (converter.dataset.scope !== root.dataset.scope) {
      converter.dataset.scope = root.dataset.scope;
      converter.replaceChildren(icon(deviceMode?'device':'home'),e('span',deviceMode?l('Biến tần','Inverter'):l('Nhà máy','Plant')));
      converter.setAttribute('aria-label',deviceMode?l('Biến tần đang chọn','Selected inverter'):l('Phạm vi dữ liệu nhà máy','Plant measurement boundary'));
    }
    const soc = flowState('battery_soc', shown).value;

    for (const entry of nodes) {
      const ports = deviceMode && shown.reported_port_scope === 'inverter';
      entry.metric = entry.originalMetric;
      if (deviceMode && entry.originalMetric === 'load_w') entry.metric = ports ? 'inverter_load_w' : 'inverter_ac_w';
      if (entry.originalMetric === 'grid_w' && shown.grid_w == null && (ports || shown.grid_magnitude_w != null))
        entry.metric = 'grid_magnitude_w';
      if (entry.originalMetric==='load_w') {
        entry.label=ports ? l('Cổng tải','Load port') : deviceMode?l('Đầu ra AC','AC output'):l('Tải tiêu thụ','Site load');
        entry.node.querySelector('.power-node-heading b').textContent=entry.label;
        entry.node.setAttribute('aria-label',entry.label);
        updateText(entry.legend.lastElementChild, entry.label);
      }
      const hidden = entry.metric === 'generator_w' && !hasGenerator;
      entry.node.hidden = hidden; entry.legend.hidden = hidden;
      const state = flowState(entry.metric, shown);
      const wireHidden = hidden || !!graph || (!state.active && Object.hasOwn(graphPorts, layout));
      entry.wire.toggleAttribute('hidden', wireHidden);
      const path = layouts[geometry()][entry.tone];
      if (path!==entry.path || !entry.length) {
        entry.path=path;
        for (const element of entry.wire.querySelectorAll('.power-wire-track,.power-wire-motion')) element.setAttribute('d',path);
        entry.length=entry.moving.getTotalLength();
        if (!entry.initialized) {
          entry.progress=(performance.now()/1000/Math.max(7,entry.length/32)+entry.progress)%1;
          entry.initialized=true;
        }
        entry.moving.setAttribute('stroke-dasharray', `20 ${entry.length+20}`);
      }
      if (hidden) {
        entry.active = false;
        entry.wire.classList.remove('is-active');
        entry.node.classList.remove('is-transferring');
        if (inspected === entry) { inspected = null; inspector.hidden = true; }
        continue;
      }
      visibleCount++;
      if (state.active && !wireHidden) activeCount++;
      const { value: val } = state;
      count += val !== null ? 1 : 0;

      entry.wire.classList.toggle('is-active', state.active);
      entry.wire.classList.toggle('is-reversed', state.reverse);
      entry.wire.classList.toggle('is-unverified', !['GOOD','VENDOR_MONITORING'].includes(state.status));
      if (entry.active && state.active && entry.reverse !== state.reverse) entry.progress = 1 - entry.progress;
      entry.active=state.active && !wireHidden; entry.reverse=state.reverse;
      const absVal = Math.abs(val || 0);
      entry.wire.dataset.direction = !state.active ? 'stopped' : state.reverse ? 'reverse' : 'forward';
      entry.wire.dataset.power = !state.active ? 'none' : absVal >= 5000 ? 'high' : absVal >= 1000 ? 'medium' : 'low';
      const idle = val !== null && absVal <= 10;
      entry.wire.classList.toggle('is-idle', idle);
      entry.node.classList.toggle('is-idle', idle);
      entry.node.classList.toggle('is-unavailable', val === null);
      entry.node.classList.toggle('is-transferring', state.active && !idle);
      if (entry.value !== val) {
        entry.value = val;
        if (val === null) entry.reading.textContent = '—';
        else entry.reading.replaceChildren(
          e('span', absVal >= 1000 ? number(absVal / 1000, 3) : number(absVal, 0)),
          e('small', absVal >= 1000 ? ' kW' : ' W', 'power-unit'));
      }

      let direction = state.status === 'RECEIPT_EXPIRED' ? l('Bản nhận đã cũ / chưa rõ hạn', 'Receipt expired / deadline unavailable') :
        state.status === 'STALE' ? l('Số đo đã cũ', 'Reading expired') : l('Chưa có số đo hợp lệ', 'No accepted measurement');
      if (val !== null) {
        if (entry.metric === 'battery_w') direction = val > 0 ? l('Đang sạc', 'Charging') : val < 0 ? l('Đang xả', 'Discharging') : l('Chờ', 'Idle');
        else if (entry.metric === 'grid_w') direction = val > 0 ? l('Nhập lưới', 'Import') : val < 0 ? l('Xuất lưới', 'Export') : l('Cân bằng', 'Balanced');
        else direction = Math.abs(val) <= 10 ? l('Công suất thấp / chờ', 'Low power / idle') : l('Đang truyền điện', 'Power flowing');
      }
      if (entry.metric === 'grid_magnitude_w' && val != null) direction = l('Độ lớn · chưa rõ chiều', 'Magnitude · direction unverified');
      entry.direction.textContent = direction;
      // Keep charge/discharge visible for a signed vendor value, but do not
      // animate it or imply that its source clock has been verified.
      if (state.status === 'VENDOR_REPORTED' && !['battery_w', 'grid_w','grid_magnitude_w'].includes(entry.metric)) {
        entry.direction.textContent = l('Hãng báo cáo', 'Vendor reported');
      }

      const meta = shown.channels?.[entry.metric];
      if (state.status === 'LAST_REPORTED') {
        lastTimes.add(meta.source_timestamp);
        entry.direction.textContent = l('Số gần nhất', 'Last reading');
      }
      if (val !== null) {
        const timestamp = meta?.source_timestamp;
        measurementTimes.add(['GOOD','VENDOR_MONITORING'].includes(state.status) &&
          typeof timestamp === 'string' && /(?:Z|[+-]\d{2}:\d{2})$/.test(timestamp) ? Date.parse(timestamp) : NaN);
      }
      const origins = [...new Set((meta?.sources || []).map(s => s.source))];

      if (entry.metric === 'battery_w') {
        const isCharging = state.active && val > 10;
        const isDischarging = state.active && val < -10;
        const batteryState = [soc, isCharging, isDischarging].join(':');
        if (entry.batteryState !== batteryState) {
          entry.batteryState = batteryState;
          updateBatteryIllustration(entry.art, soc, isCharging, isDischarging);
        }
        if (soc != null) {
          const batteryOne = ports && shown.channels?.battery_soc?.quality === 'VENDOR_REPORTED';
          entry.source.textContent = (batteryOne ? l('Pin 1 · ','Battery 1 · ') : '') + `SOC ${number(soc, 1)}%`;
          entry.node.dataset.soc = String(Math.round(Math.min(100, Math.max(0, soc))));
        } else {
          delete entry.node.dataset.soc;
          entry.source.textContent = origins.join(' · ') || l('Chưa có SOC', 'No SOC');
        }
      } else {
        entry.source.textContent = origins.join(' · ');
      }
      // Technical provenance belongs in the explicit details panel, not hover UI.
      entry.node.title = `${entry.label} · ${direction}`;
    }

    const vendor = Object.values(shown.channels || {}).some(channel => channel.quality === 'VENDOR_REPORTED');
    const expiredReceipt = (graph && !vendorReceiptFresh(graph.meta)) || Object.values(shown.channels || {}).some(channel =>
      channel.quality === 'VENDOR_REPORTED' && !vendorReceiptFresh(channel));
    const monitored = Object.values(shown.channels || {}).some(channel => vendorMeasurementFresh(channel));
    updateText(summary, monitored ? l('Đồng bộ cloud', 'Cloud monitoring') :
      lastTimes.size ? l('Số đo gần nhất · chờ cập nhật', 'Last readings · awaiting update') :
      vendor ? l('Dữ liệu hãng · chờ bản đo mới', 'Vendor data · awaiting fresh measurement') :
        `${count}/${visibleCount} ${l('nhánh có số đo', 'measured branches')}`);
    summary.dataset.freshness = monitored || (!vendor && count) ? 'current' : vendor ? 'waiting' : 'empty';
    const timestamp = measurementTimes.size === 1 ? measurementTimes.values().next().value : NaN;
    sampleTime.hidden = !Number.isFinite(timestamp);
    if (!sampleTime.hidden) {
      const iso = new Date(timestamp).toISOString();
      sampleTime.dateTime = iso;
      updateText(sampleTime, l('Giờ đo ', 'Measured ') + date(iso));
    } else if (lastTimes.size === 1 && !monitored) {
      const iso = lastTimes.values().next().value;
      sampleTime.hidden = false;
      sampleTime.dateTime = iso;
      updateText(sampleTime, l('Giờ đo gần nhất ', 'Last measured ') + date(iso));
    }
    motionStatus.dataset.motionState = activeCount ? (paused ? 'paused' : 'available') : 'unavailable';
    updateText(motionStatus, activeCount ? (paused ?
      l('Bạn đã dừng hiệu ứng. Mũi tên vẫn chỉ chiều của số đo hợp lệ.', 'Motion paused by you. Arrows still show the accepted measurement direction.') :
      l('Mũi tên chỉ chiều công suất đã xác minh; chuyển động là minh họa theo bản đo, không phải luồng đo tức thời.',
        'Arrows show verified power direction; motion illustrates the measurement snapshot, not an instantaneous stream.')) : lastTimes.size ?
      l('Hiển thị số đo gần nhất. Mũi tên sẽ hoạt động khi có số đo mới đủ điều kiện.',
        'Showing last readings. Arrows resume when a fresh accepted measurement arrives.') : expiredReceipt ?
      l('Đã ẩn số cũ: bản nhận của hãng hết hạn hoặc thiếu thời hạn hợp lệ. Đọc bản lưu không gia hạn dữ liệu; cần bản nhận mới từ hãng.',
        'Old values hidden: vendor receipt expired or valid deadline unavailable. Reading the snapshot does not renew it; a new vendor receipt is required.') : vendor ?
      l('Chưa chạy mũi tên: thời gian đo của hãng chưa được xác minh. Đường nét đứt chỉ là liên kết minh họa, không xác nhận điện đang truyền.',
        'Motion unavailable: vendor measurement time is unverified. Dashed links illustrate connections, not confirmed power transfer.') :
      l('Không có nhánh đủ điều kiện chạy mũi tên: số đo thiếu, đã cũ hoặc công suất đang chờ. Đường nối không khẳng định dòng điện.',
        'No branch qualifies for motion: readings are missing, expired or idle. Links do not establish current flow.'));
    if (inspected) inspect(inspected);
    root.advanceMotion(0);
  };

  const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
  root.advanceMotion = elapsed => {
    const stopped=paused || document.hidden || tableMode || reducedMotion.matches;
    if (stopped && elapsed && !reducedMotion.matches) return;
    for (const entry of wires) {
      if (!entry.active || !entry.length) continue;
      // One slow travelling arrow, independent of watts. No flashing stream or
      // stationary arrowhead: refresh retains phase rather than restarting it.
      const duration=Math.max(7,entry.length/32);
      if (reducedMotion.matches) entry.progress=.5;
      else if (!stopped) entry.progress=(entry.progress+elapsed/(duration*1000))%1;
      const distance=(entry.reverse ? 1-entry.progress : entry.progress)*entry.length;
      if (entry.lastDistance === distance && entry.lastReverse === entry.reverse && entry.lastPath === entry.path) continue;
      Object.assign(entry, {lastDistance:distance,lastReverse:entry.reverse,lastPath:entry.path});
      const point=entry.moving.getPointAtLength(distance);
      const left=entry.moving.getPointAtLength(Math.max(0,distance-.5));
      const right=entry.moving.getPointAtLength(Math.min(entry.length,distance+.5));
      const angle=Math.atan2(right.y-left.y,right.x-left.x)*180/Math.PI+(entry.reverse?180:0);
      entry.arrow.setAttribute('transform',`translate(${point.x} ${point.y}) rotate(${angle})`);
      entry.moving.setAttribute('stroke-dashoffset',String(-Math.max(0,distance-10)));
    }
  };

  const explanation = e('details', '', 'flow-explanation');
  explanation.append(e('summary', l('Chi tiết nguồn & chuyển động', 'Source & motion details')), motionStatus,
    p(l('Sơ đồ theo hãng hiện đường đã báo, chưa có công suất riêng trên từng đường. Sơ đồ nhà máy hiện chiều tại từng nhánh đo. Số đo thiếu hoặc hết hạn dừng chuyển động.',
      'The vendor diagram lists reported paths without per-path wattage. The plant diagram shows only the direction at each measurement port. Missing or expired readings stop motion.'), 'small muted'));
  root.append(
    div('toolbar flow-toolbar', div('flow-snapshot-heading', summary, sampleTime), div('row flow-actions', latest, mode, motion)),
    receiptStatus,
    viewPicker, scopeControls,
    div('power-flow-viewport', stage, inspector),
    graphSummary, inverterPrompt,
    div('power-flow-legend', ...nodes.map(n => n.legend)),
    options.openTopology ? div('flow-context-actions',
      btn(l('Sơ đồ đấu nối', 'Wiring diagram'), options.openTopology, 'link'), explanation) : explanation
  );
  root.refresh();
  outer.append(root);
  if (selectedView==='inverter' && !options.deviceScope) root.startScope = selectScope;
  return outer;
}
