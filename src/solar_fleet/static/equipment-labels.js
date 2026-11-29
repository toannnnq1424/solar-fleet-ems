import { l } from './i18n.js';
import { reportedModel, reportedName, safeReportedName } from './reported-identity.js';

// Presentation only: IDs, vendor serials and control authority never change.
// Build from the complete authorized inventory BEFORE search/type filtering.
const groups = [
  ['inverter', ['INVERTER'], 'Biến tần', 'Inverter'],
  ['storage', ['ENERGY_STORAGE_INTEGRATED_CABINET'], 'Tủ lưu trữ', 'Storage cabinet'],
  ['bank', ['BATTERY_BANK'], 'Cụm pin', 'Battery bank'],
  ['battery', ['BATTERY', 'BAT_SYS', 'BATTERY_SYSTEM'], 'Pin', 'Battery'],
  ['rack', ['BATTERY_RACK'], 'Rack pin', 'Battery rack'],
  ['logger', ['LOGGER', 'DATALOGGER', 'DATA_LOGGER', 'DONGLE', 'COMMUNICATION_BOX'], 'Bộ ghi dữ liệu', 'Data logger'],
  ['meter', ['METER', 'SMART_METER'], 'Công tơ', 'Meter'],
];
const collator = new Intl.Collator('vi', {numeric: true, sensitivity: 'base'});
export function equipmentFamily(type) {
  return groups.find(g=>g[1].includes(String(type || '').toUpperCase()))?.[0] || 'other';
}
export function equipmentTypeLabel(type) {
  const group=groups.find(g=>g[1].includes(String(type || '').toUpperCase()));
  return group ? l(group[2],group[3]) : l('Thiết bị khác','Other equipment');
}
const compare = (a, b) => collator.compare(String(a || ''), String(b || '')) ||
  (String(a || '') < String(b || '') ? -1 : String(a || '') > String(b || '') ? 1 : 0);

export function equipmentCatalog(devices = [], sites = []) {
  const siteNames = new Map(sites.map(s => [s.id, s.name]));
  const entries = devices.map(device => {
    const type = String(device.type || '').toUpperCase();
    const index = groups.findIndex(g => g[1].includes(type));
    const group = groups[index] || ['other', [], 'Thiết bị', 'Equipment'];
    const serial = String(device.vendor_id || device.serial || device.serial_number || '');
    const rawName = typeof device.name === 'string' ? device.name.trim() : '';
    const generic = name => [serial, type, group[2], group[3]].some(v => v && v.toLowerCase() === name.toLowerCase());
    const reported = [reportedName(device.reported_information), safeReportedName(device.metadata?.reported_inventory_name)]
      .find(name => name && !generic(name));
    const title = !rawName || generic(rawName) ? reported : rawName;
    return {device, serial, title, reported, group: group[0],
      groupLabel: l(group[2], group[3]), rank: index < 0 ? groups.length : index,
      site: siteNames.get(device.site_id) || device.site_name || l('Nhà máy chưa đặt tên', 'Unnamed plant'),
      vendor: device.identity?.vendor || device.vendor || device.brand || '',
    };
  });
  entries.sort((a, b) => compare(a.site, b.site) || compare(a.device.site_id, b.device.site_id) ||
    a.rank - b.rank || compare(a.device.type, b.device.type) ||
    Number(!a.title) - Number(!b.title) || compare(a.title, b.title) || compare(a.serial, b.serial) || compare(a.device.id, b.device.id));
  const buckets = new Map();
  for (const entry of entries) {
    const key = JSON.stringify([entry.device.site_id, entry.group]);
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push(entry);
  }
  for (const bucket of buckets.values()) {
    // Prefer operator names, then reported aliases. Ordinals are display only.
    const used = new Set(bucket.map(entry => entry.title).filter(Boolean));
    let ordinal = 1;
    for (const entry of bucket) {
      entry.generated = !entry.title;
      if (!entry.title) {
        while (used.has(`${entry.groupLabel} ${ordinal}`)) ordinal++;
        entry.title = `${entry.groupLabel} ${ordinal++}`;
        used.add(entry.title);
      }
    }
  }
  entries.forEach((entry, index) => { entry.position = index; });
  const byId = new Map(entries.map(entry => [entry.device.id, entry]));
  const parentOf = entry => {
    const relation = entry.device.reported_relationship;
    const parent = byId.get(relation?.parent_id);
    return relation?.quality === 'VENDOR_REPORTED' && relation.control_eligible === false &&
      parent && parent !== entry && parent.device.site_id === entry.device.site_id &&
      parent.device.integration_id === entry.device.integration_id ? parent : null;
  };
  // A port and its inverter are separate display facts, never decoded from SN.
  // Preserve operator aliases, original targets and every independently read
  // branch; identical readings alone do not make two ports the same equipment.
  for (const entry of entries) {
    if (!['bank', 'battery', 'rack'].includes(entry.group)) continue;
    const seen = new Set([entry.device.id]);
    let cursor = entry, anchor = null, valid = true;
    for (let depth = 0; depth < 4; depth++) {
      const parent = parentOf(cursor);
      if (!parent) break;
      if (seen.has(parent.device.id)) { valid = false; break; }
      seen.add(parent.device.id);
      if (!anchor && ['inverter', 'storage'].includes(parent.group)) anchor = parent;
      cursor = parent;
      if (depth === 3 && parentOf(cursor)) valid = false;
    }
    const direct = parentOf(entry);
    if (!valid || !direct) continue;
    const owner = anchor || direct;
    entry.contextLabel = owner.title;
    const port = entry.device.reported_relationship.port;
    entry.port = typeof port === 'string' && /^[0-9]{1,2}$/.test(port) ? port : null;
    if (entry.generated) entry.title = entry.port !== null
      ? l('Pin cổng ', 'Battery port ') + entry.port + ' · ' + owner.title
      : entry.groupLabel + ' · ' + owner.title;
  }
  for (const entry of entries) {
    const separateSerial = entry.title.endsWith(' ' + entry.serial) ? null : entry.serial;
    entry.label = [entry.title, !entry.generated ? entry.contextLabel : null, separateSerial].filter(Boolean).join(' · ');
    entry.search = [entry.label, entry.contextLabel, entry.site, entry.vendor, entry.device.brand, entry.groupLabel,
      entry.device.model || entry.device.identity?.model, reportedModel(entry.device.reported_information), entry.reported]
      .filter(Boolean).join(' ').toLocaleLowerCase();
  }
  entries.sort((a, b) => compare(a.site, b.site) || compare(a.device.site_id, b.device.site_id) ||
    a.rank - b.rank || Number(!a.contextLabel) - Number(!b.contextLabel) ||
    compare(a.contextLabel, b.contextLabel) || compare(a.port, b.port) || a.position - b.position);
  return entries;
}
