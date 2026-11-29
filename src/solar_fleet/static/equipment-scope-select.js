import { l } from './i18n.js';

// Presentation only. Call with equipmentCatalog entries from the caller's
// current authorized inventory; filtering, membership and ACLs stay upstream.
// IDs and serials are opaque. A matching serial never substitutes for an ID.
const text = value => typeof value === 'string' && value.trim() ? value : '';

/**
 * Group catalog entries by exact plant/vendor/connection identity, preserving
 * catalog order inside each group. Localized fallback labels never become keys.
 * Equal display labels receive explicit plant/connection IDs only as needed;
 * same-named plants or separate connections must not appear as one scope.
 * No input entries or inventory objects are modified.
 * @returns {{key:string, siteId:string, vendor:string, integrationId:string,
 *   label:string, entries:object[]}[]}
 */
export function equipmentScopeGroups(equipmentCatalogEntries = []) {
  const groups = new Map();
  for (const entry of equipmentCatalogEntries) {
    const device = entry.device;
    const siteId = device.site_id ?? '';
    const vendor = text(entry.vendor);
    const integrationId = device.integration_id ?? '';
    const key = JSON.stringify([siteId, vendor, integrationId]);
    if (!groups.has(key)) groups.set(key, {
      key, siteId, vendor, integrationId,
      label: [text(entry.site) || l('Nhà máy chưa xác định', 'Plant unavailable'),
        vendor || l('Hãng chưa xác định', 'Vendor unavailable')].join(' · '),
      entries: [],
    });
    groups.get(key).entries.push(entry);
  }
  const collisions = new Map();
  for (const group of groups.values()) {
    if (!collisions.has(group.label)) collisions.set(group.label, []);
    collisions.get(group.label).push(group);
  }
  for (const sameLabel of collisions.values()) {
    if (sameLabel.length < 2) continue;
    const differentPlants = new Set(sameLabel.map(group => group.siteId)).size > 1;
    for (const group of sameLabel) {
      const samePlant = sameLabel.filter(other => other.siteId === group.siteId);
      if (differentPlants) group.label += ' · ' + l('Mã nhà máy: ', 'Plant ID: ') +
        (group.siteId || l('Chưa có', 'Unavailable'));
      if (samePlant.length > 1) group.label += ' · ' + l('Kết nối: ', 'Connection: ') +
        (group.integrationId || l('Chưa có', 'Unavailable'));
    }
  }
  return [...groups.values()];
}

/**
 * Populate one native single-select with plant · vendor optgroups.
 * Entry.label is the shared catalog's device title/context + complete serial.
 * Each option's title also contains its complete scope, without truncation.
 * Keep the selected internal ID only if it remains in the supplied entries;
 * otherwise select the empty placeholder, never the next available device.
 * The select node, event handlers, focus, disabled state and accessible label
 * remain owned by the caller. This function emits no change event or request.
 * @param {HTMLSelectElement} selectNode
 * @param {object[]} equipmentCatalogEntries
 * @param {{placeholder?:string}} options
 * @returns {HTMLSelectElement}
 */
export function setEquipmentOptions(selectNode, equipmentCatalogEntries, {
  placeholder = l('Chọn thiết bị', 'Choose equipment'),
} = {}) {
  const selectedId = selectNode.value;
  const document = selectNode.ownerDocument;
  const prompt = document.createElement('option');
  prompt.value = '';
  prompt.textContent = placeholder;
  const children = [prompt];
  let selectedStillPresent = false;
  for (const group of equipmentScopeGroups(equipmentCatalogEntries)) {
    const optgroup = document.createElement('optgroup');
    optgroup.label = group.label;
    optgroup.dataset.siteId = group.siteId;
    optgroup.dataset.vendor = group.vendor;
    optgroup.dataset.integrationId = group.integrationId;
    for (const entry of group.entries) {
      const option = document.createElement('option');
      option.value = entry.device.id;
      option.textContent = text(entry.label) ||
        [text(entry.title) || l('Thiết bị', 'Equipment'), text(entry.serial)].filter(Boolean).join(' · ');
      option.title = [group.label, option.textContent].join(' · ');
      selectedStillPresent ||= selectedId !== '' && option.value === selectedId;
      optgroup.append(option);
    }
    children.push(optgroup);
  }
  selectNode.replaceChildren(...children);
  selectNode.value = selectedStillPresent ? selectedId : '';
  return selectNode;
}
