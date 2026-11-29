import { date, l, number } from './i18n.js';
import { reportedModel, reportedName, reportedFirmware, reportedDeviceVersion } from './reported-identity.js';
import { equipmentIllustration } from './equipment-visuals.js';
import { openSidePanel } from './side-panel.js';
import { warrantyInspection } from './warranty-inspection.js';

// Allowlisted display fields only. No raw metadata, acceptance/profile fields,
// guessed warranty dates or model-specific firmware component assignments.
export function openEquipmentMetadata(ui, info, {name, plant = ''} = {}) {
  const {div, e} = ui;
  const device = info.device || {};
  const identity = device.identity || {};
  const observed = info.reported_information;
  const versions = reportedFirmware(observed);
  const model = identity.model || reportedModel(observed);
  const report = info.latest?.reported;
  const rated = report?.serial === device.vendor_id && Number.isFinite(report.rated_kw) && report.rated_kw > 0
    ? number(report.rated_kw, 2) + ' kW' : '—';
  const title = name || reportedName(observed) || device.name || l('Thiết bị', 'Equipment');
  const types = {INVERTER: ['Biến tần', 'Inverter'], BATTERY_BANK: ['Cụm pin', 'Battery bank'],
    BATTERY: ['Pin', 'Battery'], BAT_SYS: ['Hệ pin', 'Battery system'],
    LOGGER: ['Bộ ghi dữ liệu', 'Data logger'], DATA_LOGGER: ['Bộ ghi dữ liệu', 'Data logger'],
    COLLECTOR: ['Bộ thu thập', 'Collector'],
    SMART_METER: ['Công tơ', 'Meter'], METER: ['Công tơ', 'Meter']};
  const fields = [
    [l('Nhà máy', 'Plant'), plant || '—'],
    [l('Loại thiết bị', 'Equipment type'), l(...(types[device.type] || ['Thiết bị điện', 'Electrical equipment']))],
    [l('Hãng sản xuất', 'Manufacturer'), identity.vendor || '—'],
    [l('Model', 'Model'), model || '—'],
    [l('Công suất định mức', 'Rated output'), rated],
    [l('Phiên bản vi chương trình', 'Firmware version'), identity.firmware || reportedDeviceVersion(observed) || (versions.length
      ? l(versions.length + ' thành phần', versions.length + (versions.length === 1 ? ' component' : ' components')) : '—')],
  ];
  const inventoryTime = info.inventory_observation?.source_timestamp;
  if (inventoryTime) fields.push([l('Lần cập nhật trong danh mục hãng', 'Last update in vendor inventory'), date(inventoryTime)]);
  const root = div('equipment-metadata', div('equipment-metadata-hero', equipmentIllustration(device.type),
    div('stack', e('h3', title), e('span', device.vendor_id || '—', 'equipment-serial'))),
  div('equipment-metadata-fields', ...fields.map(([label, value]) => div('equipment-metadata-field',
    e('span', label), e('strong', value)))));
  if (versions.length) {
    const details = e('details', '', 'equipment-firmware-details');
    details.append(e('summary', l('Xem phiên bản thành phần', 'View component versions')),
      div('equipment-firmware-list', ...versions.map(row => div('equipment-firmware-row',
        e('span', l('Thành phần ', 'Component ') + row.number), e('strong', row.version ?? '—')))));
    root.append(details);
  }
  if (ui.api && device.id) root.append(warrantyInspection(ui, device.id));
  if (observed?.received_at && (reportedModel(observed) || reportedName(observed) || reportedDeviceVersion(observed) || versions.length)) root.append(
    div('equipment-metadata-receipt', e('span', l('Thông tin từ hãng', 'Vendor information')),
      e('span', l('Cập nhật ', 'Updated ') + date(observed.received_at))));
  return openSidePanel(ui, l('Thông tin cơ bản của thiết bị', 'Equipment information'), root);
}
