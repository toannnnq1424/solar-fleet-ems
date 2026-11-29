import { date, l } from './i18n.js';
import { icon } from './icons.js';

function calendarDate(value) {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const parsed = new Date(value + 'T00:00:00Z');
  if (!Number.isFinite(parsed.valueOf()) || parsed.toISOString().slice(0, 10) !== value) return null;
  // An expiry is a calendar date, not an instant to shift into a local timezone.
  return new Intl.DateTimeFormat(undefined, {timeZone: 'UTC',
    year: 'numeric', month: '2-digit', day: '2-digit'}).format(parsed);
}

function validate(result, deviceId) {
  if (result?.device_id !== deviceId || result.source !== 'VENDOR_REPORTED' ||
      result.control_eligible !== false || result.source_timestamp != null ||
      typeof result.warranty_read !== 'boolean' || result.available !== result.warranty_read ||
      !Array.isArray(result.periods) || result.periods.length > 8 ||
      (!result.warranty_read && result.periods.length)) throw new Error('invalid_warranty');
  let previous = 0;
  for (const period of result.periods) {
    if (!period || !Number.isInteger(period.number) || period.number <= previous || period.number > 8 ||
        period.kind !== 'unknown' || (period.expires_on != null && !calendarDate(period.expires_on))) {
      throw new Error('invalid_warranty');
    }
    previous = period.number;
  }
}

// Every provider can implement this optional reader. Opening a metadata panel
// spends no vendor request; one deliberate lookup has no polling or persistence.
export function warrantyInspection(ui, deviceId) {
  const {div, e, btn, api} = ui;
  const output = div('equipment-warranty-result');
  output.setAttribute('role', 'status');
  const lookup = btn(l('Tra bảo hành', 'Check warranty'), read, 'secondary');
  const root = div('equipment-warranty',
    div('equipment-warranty-heading', icon('shield'), e('h3', l('Thông tin bảo hành', 'Warranty information')), lookup), output);
  let busy = false;
  async function read() {
    if (busy || !root.isConnected) return;
    busy = true;
    lookup.disabled = true;
    root.setAttribute('aria-busy', 'true');
    output.replaceChildren(e('p', l('Đang tra cứu…', 'Checking…'), 'muted'));
    try {
      const result = await api('/devices/' + encodeURIComponent(deviceId) + '/warranty-inspection', {});
      if (!root.isConnected) return;
      output.replaceChildren();
      if (result?.device_id === deviceId && result.available === false &&
          result.reason === 'adapter_feature_not_implemented' && Array.isArray(result.periods) && !result.periods.length) {
        output.append(e('p', l('Kết nối này chưa hỗ trợ tra bảo hành.', 'Warranty lookup is not available for this connection.'), 'muted'));
        return;
      }
      validate(result, deviceId);
      if (!result.warranty_read) {
        output.append(e('p', l('Chưa lấy được thông tin bảo hành. Vui lòng thử lại sau.',
          'Warranty information is unavailable. Please try again later.'), 'muted'));
        return;
      }
      if (!result.periods.length) output.append(e('p', l('Hãng chưa trả về kỳ bảo hành.',
        'The vendor returned no warranty periods.'), 'muted'));
      for (const period of result.periods) {
        output.append(div('equipment-warranty-period',
          e('span', l('Kỳ bảo hành ', 'Warranty period ') + period.number),
          e('strong', calendarDate(period.expires_on) || l('Chưa có ngày kết thúc', 'End date unavailable')),
          e('small', l('Ngày kết thúc do hãng cung cấp', 'End date supplied by the vendor'))));
      }
      if (typeof result.received_at === 'string' && Number.isFinite(Date.parse(result.received_at))) {
        output.append(e('p', l('Tra cứu lúc ', 'Checked ') + date(result.received_at), 'equipment-warranty-receipt'));
      }
    } catch {
      if (root.isConnected) output.replaceChildren(e('p', l('Không thể tra bảo hành lúc này. Vui lòng thử lại sau.',
        'Warranty lookup failed. Please try again later.'), 'muted'));
    } finally {
      busy = false;
      lookup.disabled = false;
      root.removeAttribute('aria-busy');
    }
  }
  return root;
}
