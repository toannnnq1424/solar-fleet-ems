import { statusView } from './account-connection-state.js';
import { equipmentCatalog } from './equipment-labels.js';
import { energyMetrics, energyTiles } from './energy-summary.js';
import { date, l, number } from './i18n.js';

const valid = value => Number.isFinite(value) && value >= 0;
const metricsWithValues = (values, definitions) => definitions.filter(([key]) => valid(values?.[key]));

function currentRows(data, period, now) {
  const deadline = period === 'today' ? 'today_valid_until' : 'valid_until';
  return (data?.rows || []).filter(row => now < Date.parse(row[deadline]) && row[period]);
}

export function singleInverterDay(data, now = Date.now()) {
  if (data?.inverter_count !== 1) return null;
  return currentRows(data, 'today', now)[0]?.today || null;
}

export function inverterEnergyPanel(ui) {
  const {div, e, btn, table} = ui;
  const root = div('inverter-counters stack gap-sm');
  const content = div('stack gap-xs');
  const definitions = energyMetrics();
  const buttons = new Map();
  const tabs = div('segmented-controls');
  tabs.setAttribute('role', 'group');
  tabs.setAttribute('aria-label', l('Kỳ điện năng biến tần', 'Inverter energy period'));
  let snapshot, chosen, rendered;
  function draw() {
    const now = Date.now(), data = snapshot?.inverter_energy;
    const today = currentRows(data, 'today', now);
    const lifetime = currentRows(data, 'total', now);
    const period = chosen || (today.length ? 'today' : 'total');
    const rows = period === 'today' ? today : lifetime;
    const key = JSON.stringify([period, today.length, lifetime.length, rows]);
    if (key === rendered) return;
    rendered = key;
    root.hidden = !today.length && !lifetime.length;
    root.parentElement?.toggleAttribute('hidden', root.hidden);
    for (const [id, button] of buttons) {
      button.setAttribute('aria-pressed', String(id === period));
      button.disabled = !(id === 'today' ? today.length : lifetime.length);
    }
    const entries = new Map(equipmentCatalog(snapshot?.equipment?.items || []).map(entry => [entry.device.id, entry]));
    const source = row => date(row.measured_at);
    const name = row => entries.get(row.device_id)?.title || l('Biến tần', 'Inverter');
    if (rows.length === 1 && data.inverter_count === 1) {
      const row = rows[0], values = row[period];
      content.replaceChildren(
        e('small', name(row) + ' · ' + source(row), 'muted'),
        energyTiles(ui, metricsWithValues(values, definitions).map(metric => ({
          metric, value: values[metric[0]], explanation: l('Bộ đếm của biến tần.', 'Inverter counter.'),
        })), {compact:true}));
    } else if (rows.length) {
      const columns = definitions.filter(([key]) => rows.some(row => valid(row[period][key])));
      content.replaceChildren(table(
        [l('Biến tần', 'Inverter'), ...columns.map(([,label]) => label + ' (kWh)'), l('Giờ đo', 'Measured at')],
        rows.map(row => [name(row), ...columns.map(([metric]) => number(row[period][metric], 1)), source(row)]),
        {responsiveRecords:true}));
    } else {
      content.replaceChildren(e('p', l('Chưa có bản đếm còn hạn cho kỳ này.', 'No current inverter counter for this period.'), 'small muted'));
    }
  }
  for (const [key, label] of [['today', l('Hôm nay', 'Today')], ['total', l('Tích lũy', 'Lifetime')]]) {
    const button = btn(label, () => { chosen = key; draw(); }, 'secondary');
    buttons.set(key, button);
    tabs.append(button);
  }
  root.append(e('h3', l('Điện năng theo biến tần', 'Inverter energy')), tabs, content);
  const owner = statusView(draw);
  owner.append(root);
  owner.hidden = root.hidden;
  owner.showSnapshot = next => { snapshot = next; draw(); };
  return owner;
}
