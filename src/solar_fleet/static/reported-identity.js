import { date, l } from './i18n.js';
import { readingDetails } from './data-policy.js';

function versionText(value) {
  return typeof value === 'string' && value === value.trim() && /^[A-Za-z0-9][A-Za-z0-9 ._()/+\-]{0,79}$/.test(value) &&
    /\d/.test(value) &&
    !/password|passwd|appsecret|accesstoken|refreshtoken|authorization|token|secret|systemcode|companykey|apikey|privatekey|signingkey|clientsecret|cookie|sessionid|credential/i.test(value.replace(/[^a-z0-9]/gi, '')) &&
    !/\b(?:Bearer|Basic)\s+/i.test(value);
}

export function reportedDeviceVersion(info) {
  return info?.source === 'VENDOR_REPORTED' && info.control_eligible === false &&
    info.information_read === true && versionText(info.reported_device_version) ? info.reported_device_version : '';
}

export function reportedModel(info) {
  return info?.source === 'VENDOR_REPORTED' && info.control_eligible === false &&
    info.information_read === true && typeof info.reported_model === 'string' ? info.reported_model : '';
}

export function reportedName(info) {
  if (info?.source !== 'VENDOR_REPORTED' || info.control_eligible !== false ||
      info.information_read !== true) return '';
  return safeReportedName(info.reported_name);
}

export function safeReportedName(name) {
  if (typeof name !== 'string') return '';
  const normalized = name.toLowerCase().replace(/[^a-z0-9]/g, '');
  if (!name || [...name].length > 80 || name !== name.trim() ||
      !/[\p{L}\p{N}]/u.test(name) || !/^[\p{L}\p{M}\p{N} ._()\/+\-]+$/u.test(name) ||
      /(?:www\.|[\p{L}\p{N}_-]+\.[\p{L}]{2,63})/iu.test(name) ||
      /password|passwd|appsecret|accesstoken|refreshtoken|authorization|token|secret|systemcode|companykey|apikey|privatekey|signingkey|clientsecret|cookie|sessionid|credential/.test(normalized) ||
      /\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+\/=-]+/i.test(name)) return '';
  return name;
}

// Component ordinals remain ordinals; they are never relabelled ARM/DSP/BMS
// or promoted to the commissioned identity's universal firmware field.
export function reportedFirmware(info) {
  if (info?.source !== 'VENDOR_REPORTED' || info.control_eligible !== false ||
      info.firmware_read !== true || !Array.isArray(info.firmware) || info.firmware.length > 32) return [];
  const numbers = new Set();
  for (const row of info.firmware) {
    if (!row || !Number.isInteger(row.number) || row.number < 1 || row.number > 32 || numbers.has(row.number)) return [];
    numbers.add(row.number);
    if (row.version != null && !versionText(row.version)) return [];
  }
  return info.firmware.map(row => ({number: row.number, version: row.version ?? null}));
}

export function equipmentModel(ui, device) {
  const model = device.model || device.identity?.model;
  if (model) return ui.e('span', model);
  const reported = reportedModel(device.reported_information);
  return reported ? ui.div('equipment-model', ui.e('span', reported),
    ui.e('small', l('Hãng báo cáo', 'Vendor-reported'), 'muted')) : ui.e('span', '—');
}

// Presentation only. These last-read observations never replace device.identity
// or influence capability/preview decisions. Firmware details stay collapsed.
export function reportedIdentity(ui, initial = null) {
  const {div, e, p} = ui;
  const root = div('stack reported-identity');
  function update(info) {
    root.replaceChildren();
    if (!info || info.source !== 'VENDOR_REPORTED' || info.control_eligible !== false) return;
    if (reportedName(info)) root.append(p(
      l('Tên hãng báo cáo: ', 'Vendor-reported name: ') + reportedName(info),
      'reported-identity-name'));
    if (reportedModel(info)) root.append(p(
      l('Model hãng báo cáo: ', 'Vendor-reported model: ') + reportedModel(info),
      'reported-identity-model'));
    if (reportedDeviceVersion(info)) root.append(p(
      l('Phiên bản hãng báo cáo: ', 'Vendor-reported version: ') + reportedDeviceVersion(info),
      'reported-identity-device-version'));
    const versions = reportedFirmware(info);
    let details;
    if (versions.length) {
      details = e('details', '', 'reported-identity-versions');
      details.append(e('summary', l('Phiên bản thiết bị', 'Device versions')));
      for (const version of versions) details.append(p(
        l('Thành phần ', 'Component ') + version.number + ': ' + (version.version ?? '—'), 'small muted'));
      root.append(details);
    }
    if (root.childElementCount) {
      if (!details) { details = readingDetails(ui); root.append(details); }
      details.append(p(
      l('Lần đọc: ', 'Last read: ') + date(info.received_at) +
      l(' · Thông tin nhận diện, không phải xác nhận quyền điều khiển.',
        ' · Identity information, not control approval.'), 'small muted'));
    }
  }
  update(initial);
  return {root, update};
}
