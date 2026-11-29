import { l, number } from './i18n.js';

const finite = value => typeof value === 'number' && Number.isFinite(value) && value >= 0;
const ns = 'http://www.w3.org/2000/svg';
const fixed = value => new Intl.NumberFormat(undefined,
  {minimumFractionDigits:2,maximumFractionDigits:2}).format(value);
function svg(tag, attributes = {}) {
  const el = document.createElementNS(ns, tag);
  for (const [key, value] of Object.entries(attributes)) el.setAttribute(key, value);
  return el;
}
function amount(ui, value, cls) {
  const large = finite(value) && value >= 1000;
  return ui.div(cls, ui.e('strong', finite(value) ? fixed(large ? value / 1000 : value) : '—'),
    finite(value) ? ui.e('small', large ? ' MWh' : ' kWh') : null);
}

// Allocate the displayed hundredths within this split so rounding still totals
// 100.00%. Raw energies and the measured SVG sectors retain their precision.
function displayedShares(values, total) {
  const exact = values.map(value => value / total * 10000);
  const units = exact.map(Math.floor);
  const order = exact.map((value, index) => ({index, remainder: value - units[index]}))
    .sort((a, b) => b.remainder - a.remainder || a.index - b.index);
  const remaining = 10000 - units.reduce((sum, value) => sum + value, 0);
  for (let i = 0; i < remaining; i++) units[order[i].index]++;
  return units.map(value => value / 100);
}

// Only the shared explicit-attribution contract is accepted here. Never derive
// a split from generation/import totals or the vendor's standalone rate fields.
export function energyDistribution(ui, distribution) {
  const root = ui.div('energy-distribution');
  for (const [key, title, channels] of [
    ['ac_generation', l('Phát điện AC', 'AC generation'), [
      ['load', l('Tới Tải', 'To Load'), 'local'], ['grid', l('Tới Lưới', 'To Grid'), 'export']]],
    ['consumption', l('Lượng điện năng tiêu thụ', 'Energy consumption'), [
      ['pv_storage', l('Từ PV và pin', 'From PV and battery'), 'local'],
      ['grid', l('Từ Lưới', 'From Grid'), 'import'], ['generator', l('Từ máy phát điện', 'From generator'), 'generator']]],
  ]) {
    const split = distribution?.[key];
    const parts = split?.parts_kwh || {};
    const sum = channels.reduce((sum, [id]) => sum + (finite(parts[id]) ? parts[id] : 0), 0);
    const complete = split?.status === 'REPORTED' && finite(split.total_kwh) &&
      channels.every(([id]) => finite(parts[id])) && Math.abs(sum - split.total_kwh) <= Math.max(.02, split.total_kwh * .0001);
    const visible = channels.filter(([id]) => id !== 'generator' || finite(parts[id]) && parts[id] > 0);
    const percentages = complete && sum > 0 ? displayedShares(visible.map(([id]) => parts[id]), sum) : null;
    const section = ui.div('distribution-section');
    section.dataset.distribution = key;
    section.dataset.state = !complete ? 'unavailable' : sum === 0 ? 'zero' : 'reported';
    section.setAttribute('role', 'group'); section.setAttribute('aria-label', title);
    section.append(ui.e('h3', title));
    const body = ui.div('distribution-body');
    const chart = svg('svg', {viewBox: '0 0 220 220', role: 'img', 'aria-label': title});
    chart.append(svg('circle', {cx:110,cy:110,r:103,class:'distribution-disc'}),
      svg('circle',{cx:110,cy:110,r:74,class:'distribution-track'}));
    let offset = 0;
    for (const [index, [part, label, tone]] of visible.entries()) {
      const pct = complete && sum > 0 ? parts[part] / sum * 100 : null;
      const value = split?.status === 'INVALID' ? null : parts[part];
      const share = percentages === null ? '—' : fixed(percentages[index])+' %';
      const labelBox = ui.div('distribution-label '+tone+(index ? ' right' : ' left'),
        ui.e('span', label, 'distribution-label-name'),
        amount(ui, value, 'distribution-value'),
        ui.e('span', share, 'distribution-percent'));
      labelBox.tabIndex=0;
      labelBox.title=label+' · '+(finite(value)?number(value,2)+' kWh':l('Chưa có dữ liệu','No data'));
      labelBox.setAttribute('aria-label', labelBox.title+' · '+share);
      body.append(labelBox);
      if (pct > 0) {
        // Rounded caps stay inside the measured sector, including tiny shares.
        // A full circle has no seam; gaps never change labels or denominators.
        const gap = pct < 100 ? Math.min(.7, pct / 5) : 0;
        const width = pct < 100 ? Math.min(21, (pct - gap) / 100 * 2 * Math.PI * 74 * .8) : 21;
        const cap = pct < 100 ? width / (2 * Math.PI * 74) * 100 : 0;
        const length = pct - gap - cap;
        const arc=svg('circle',{cx:110,cy:110,r:74,pathLength:100,
          class:'distribution-arc '+tone,stroke:`var(--distribution-${tone})`,
          'stroke-width':width,'stroke-linecap':pct < 100 ? 'round' : 'butt',
          'stroke-dasharray':`${length} ${100-length}`, 'stroke-dashoffset':-offset-(gap+cap)/2,
          transform:'translate(220 0) scale(-1 1) rotate(-90 110 110)'});
        const hint=svg('title'); hint.textContent=label+' · '+number(parts[part],2)+' kWh · '+fixed(percentages[index])+' %';
        arc.append(hint); chart.append(arc); offset+=pct;
      }
    }
    if (visible.length===3) body.classList.add('with-generator');
    const center=ui.div('distribution-ring');center.append(chart);body.append(center);
    section.append(body, amount(ui,split?.status === 'INVALID' ? null : split?.total_kwh,'distribution-total'));
    if (!complete) section.append(ui.e('p',split?.status==='INVALID' ?
      l('Hãng chưa cung cấp phân bổ hợp lệ cho kỳ này.','The source has not provided a valid distribution for this period.') :
      l('Chưa có dữ liệu phân bổ cho kỳ này.','No distribution data for this period.'),'distribution-unavailable small muted'));
    else if (sum===0) section.append(ui.e('p',l('Chưa phát sinh điện năng trong kỳ.','No energy recorded in this period.'),'distribution-unavailable small muted'));
    root.append(section);
  }
  return root;
}
