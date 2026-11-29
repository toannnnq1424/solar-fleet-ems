import { l, t, date, errorText } from './i18n.js';
import { equipmentCatalog } from './equipment-labels.js';

// Explicit, vendor-neutral read. Historical callback correlation stays separate
// from engine-order matching and physical acceptance. No inferred device success,
// automatic requests, pagination loop, persisted response or hardware command.
export function vendorControlHistory(ui) {
  const {state, e, div, p, select, field, table, api} = ui;
  const openingSite = state.site || '', openingUser = state.me?.user?.id;
  const fingerprint = device => JSON.stringify(device ? [device.id,device.site_id,device.integration_id,
    device.vendor_id || device.serial,device.type] : null);
  const root = e('details', '', 'engineering-tools vendor-control-history');
  root.append(e('summary', l('Lịch sử thao tác từ hãng', 'Vendor operation history')));
  const entries = equipmentCatalog(state.fleet.devices, state.fleet.sites)
    .filter(row => !state.site || row.device.site_id === state.site);
  const picker = select([['', l('Chọn thiết bị', 'Choose equipment')],
    ...entries.map(row => [row.device.id, row.label + ' · ' + row.site])], '');
  const output = div('stack');
  output.setAttribute('aria-live', 'polite');
  let revision = 0, pending = false, page = 0, total = 0;
  const sync = () => {
    read.disabled = !picker.value || pending;
    previous.disabled = pending || page <= 1;
    next.disabled = pending || page === 0 || page >= 100 || page * 15 >= total;
  };
  const reset = () => {
    ++revision; pending = false; page = 0; total = 0;
    output.replaceChildren(); root.removeAttribute('aria-busy'); sync();
  };
  async function load(requestedPage) {
    if (pending || !root.isConnected || !picker.value) return;
    const deviceId = picker.value, request = ++revision;
    const binding = fingerprint(state.fleet.devices.find(device => device.id === deviceId));
    const current = () => request === revision && root.isConnected && picker.value === deviceId &&
      (state.site || '') === openingSite && state.me?.user?.id === openingUser &&
      binding === fingerprint(state.fleet.devices.find(device => device.id === deviceId));
    pending = true; page = 0; total = 0; sync(); root.setAttribute('aria-busy', 'true');
    output.replaceChildren(p(l('Đang đọc một trang lịch sử…', 'Reading one history page…')));
    try {
      const result = await api('/devices/' + encodeURIComponent(deviceId) + '/vendor-control-history', {page: requestedPage});
      if (!current()) return;
      if (result.available === false) {
        output.replaceChildren(p(l('Kết nối này chưa hỗ trợ đọc lịch sử thao tác hãng.',
          'This connection does not support vendor operation-history reads.')));
        return;
      }
      if (result.device_id !== deviceId || result.source !== 'VENDOR_CONTROL_HISTORY' ||
          result.control_eligible !== false || result.source_timestamp !== null || result.page !== requestedPage ||
          result.page_size !== 15 || !Number.isSafeInteger(result.total) || result.total < 0 ||
          !Array.isArray(result.entries) || result.entries.length > 15 || result.entries.some(entry =>
            !Array.isArray(entry.items) || entry.items.length > 16 || entry.items.some(item =>
              typeof item.label !== 'string' || (item.value != null && typeof item.value !== 'string')) ||
            ['issued_at', 'vendor_status', 'channel'].some(key => entry[key] != null && typeof entry[key] !== 'string') ||
            !validCallbackEvidence(entry.callback_evidence))) {
        throw new Error('invalid_vendor_history');
      }
      page = result.page; total = result.total;
      output.replaceChildren(p(l('Trang ', 'Page ') + page + ' · ' + result.entries.length + ' / ' + total +
        l(' bản ghi hãng', ' vendor records'), 'field-help'));
      if (result.received_at) output.append(p(l('SolarOne nhận lúc: ', 'Received by SolarOne: ') + date(result.received_at), 'field-help'));
      if (!result.entries.length) output.append(p(l('Hãng không trả bản ghi nào cho trang này.', 'No vendor records were returned for this page.'), 'empty-state'));
      else {
        output.append(p(l('Giờ gửi giữ nguyên theo hãng; chưa xác minh múi giờ hoặc thời điểm áp dụng tại thiết bị.',
          'Issue time is preserved as supplied; timezone and device application time remain unverified.'), 'field-help'));
        const headings = [
        l('Giờ gửi theo hãng', 'Vendor issue time'),
        l('Nội dung hãng ghi nhận', 'Vendor-recorded operation'), l('Kênh', 'Channel'), l('Đối soát', 'Verification'),
        ];
        const values = table(headings, result.entries.map(entry => {
        const display = (text, label = false) => {
          if (text == null) return '—';
          // Same public caller convention: a scalar can contain a delimited
          // list of resource keys. Translate each, without interpreting units
          // or turning display text into executable settings.
          if (text.includes('、')) return text.split('、').map(part => display(part, label)).join(' · ');
          const translated = t(text);
          if (translated !== text) return translated;
          return /^[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_.:-]+$/.test(text)
            ? label ? l('Thông số theo hãng', 'Vendor parameter') : l('Giá trị theo hãng', 'Vendor value')
            : text;
        };
        const status = e('details');
        const callback = entry.callback_evidence;
        const conflict = callback && ['scope_correlation', 'response_correlation', 'callback_correlation']
          .some(key => callback[key] === 'conflict');
        const summary = callback?.vendor_result === 'reported_success'
          ? l('Hãng báo thành công', 'Vendor-reported success')
          : conflict ? l('Cần đối chiếu phản hồi', 'Response needs review')
            : callback?.callback_observed === true ? l('Có callback từ hãng', 'Vendor callback present')
              : l('Chưa xác minh tại thiết bị', 'Not verified at device');
        status.append(e('summary', summary),
          p(l('Phản hồi nguyên văn của hãng: ', 'Vendor status, uninterpreted: ') + (entry.vendor_status || '—'), 'field-help'));
        if (callback) {
          const label = value => value === 'matched' ? l('Khớp', 'Matched') : value === 'conflict'
            ? l('Không khớp', 'Conflicting') : l('Chưa đủ dữ liệu', 'Insufficient data');
          status.append(div('vendor-callback-facts',
            p(l('Phạm vi thiết bị: ', 'Equipment scope: ') + label(callback.scope_correlation)),
            p(l('Khóa phản hồi gửi: ', 'Send-response reference: ') + label(callback.response_correlation)),
            p(l('Khóa callback: ', 'Callback reference: ') + label(callback.callback_correlation))),
            p(l('Đây là phản hồi của bản ghi lịch sử hãng; chưa đối soát với lệnh SolarOne hoặc lần đọc sau lệnh.',
              'This belongs to a historical vendor record; it is not matched to a SolarOne command or post-command reading.'), 'field-help'));
        }
        // Original resource keys remain inspectable, not primary UI labels.
        if (entry.items.some(item => display(item.label, true) !== item.label ||
            (item.value != null && display(item.value) !== item.value))) {
          status.append(p(l('Nhãn và giá trị gốc để đối chiếu:', 'Original labels and values for inspection:'), 'field-help'),
            ...entry.items.map(item => div('stack gap-none', e('span', item.label), e('span', item.value ?? '—'))));
        }
        return [entry.issued_at || '—', div('stack gap-none', ...entry.items.map(item =>
          div('stack gap-none', e('b', display(item.label, true)), e('span', display(item.value))))),
          entry.channel === 'WEB' ? 'Web' : entry.channel === 'APP' ? l('Ứng dụng', 'App') : '—', status];
        }));
        values.classList.add('responsive-record-table');
        values.querySelectorAll('tr').forEach((row, index) => {
          row.classList.add(index ? 'record-row' : 'record-header');
          if (index) [...row.children].forEach((cell, column) => { cell.dataset.label = headings[column]; });
        });
        output.append(values);
      }
    } catch (error) {
      if (!current()) return;
      page = 0; total = 0;
      const diagnostic = historyDiagnostic(error.diagnostic);
      const message = p(diagnostic?.operation === 'AUTHENTICATION'
        ? l('Chưa hoàn tất xác thực với hãng; chưa gọi được trang lịch sử. Không tự gửi lại.',
          'Vendor authentication did not complete; the history page was not requested. No automatic retry is made.')
        : errorText(error.code), 'bad'); message.setAttribute('role', 'alert');
      output.replaceChildren(message);
      if (diagnostic) {
        const detail = e('details', '', 'vendor-request-diagnostic');
        detail.append(e('summary', l('Thông tin lần đọc', 'Read attempt details')),
          p(l('Đây là phản hồi của yêu cầu đọc, không phải kết quả áp dụng lệnh tại thiết bị.',
            'This describes the read request, not command application at the device.'), 'field-help'),
          table([l('Mục', 'Field'), l('Kết quả', 'Result')], [
            [l('Bước phát sinh', 'Operation'), diagnostic.operation === 'AUTHENTICATION'
              ? l('Xác thực hãng', 'Vendor authentication') : diagnostic.operation === 'CONTROL_HISTORY'
                ? l('Đọc lịch sử thao tác', 'Read operation history') : l('Yêu cầu hãng', 'Vendor request')],
            [l('Loại phản hồi', 'Response type'), ({TRANSPORT:l('Kết nối mạng', 'Network transport'),
              HTTP_RESPONSE:l('Phản hồi HTTP', 'HTTP response'), BUSINESS_RESPONSE:l('Mã nghiệp vụ hãng', 'Vendor business code')})[diagnostic.stage]],
            ['HTTP', diagnostic.http_status == null ? '—' : String(diagnostic.http_status)],
            [l('Mã hãng', 'Vendor code'), diagnostic.vendor_code ?? l('Không có mã phù hợp để hiển thị', 'No displayable vendor code')],
            ...(diagnostic.code_state ? [[l('Dạng mã trong phản hồi', 'Response code shape'),
              ({ABSENT:l('Không có trường mã', 'Code field absent'), NULL:l('Trường mã để trống', 'Code field null'),
                PRESENT:l('Có mã hợp lệ để hiển thị', 'Displayable code present'),
                UNRECOGNIZED:l('Dạng mã chưa được hỗ trợ', 'Unrecognized code shape')})[diagnostic.code_state]]] : []),
          ]), p(l('Mã chưa được đối chiếu không tự chứng minh hết phiên, thiếu quyền hoặc chức năng không hỗ trợ.',
            'An unmapped code does not prove session expiry, missing permission or an unsupported feature.'), 'field-help'));
        output.append(detail);
      }
    } finally {
      if (request === revision) { pending = false; root.removeAttribute('aria-busy'); sync(); }
    }
  }
  // This owner manages disabled states across target changes and page bounds.
  // The shell's general async-button wrapper always re-enables its target.
  const action = (label, handler) => {
    const button = e('button', label); button.type = 'button'; button.onclick = handler; return button;
  };
  const read = action(l('Đọc lịch sử hãng', 'Read vendor history'), () => load(1));
  const previous = action(l('Trang hãng trước', 'Previous vendor page'), () => load(page - 1));
  const next = action(l('Trang hãng sau', 'Next vendor page'), () => load(page + 1));
  picker.onchange = reset; sync();
  root.append(p(l('Chỉ đọc khi bấm nút, tối đa 15 bản ghi mỗi trang; không tự tải tiếp hoặc lưu trên máy. Đây là lịch sử do hãng ghi nhận, không phải kết quả xác minh lệnh của SolarOne.',
    'Explicit reads only, up to 15 records per page; no automatic pagination or local retention. These vendor records are not SolarOne command-verification results.'), 'field-help'),
    div('form-grid', field(l('Thiết bị xem lịch sử hãng', 'Equipment for vendor history'), picker)),
    div('row-wrap', read, previous, next), output);
  return root;
}

function historyDiagnostic(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value) ||
      Object.keys(value).some(key => !['operation','stage','http_status','vendor_code','code_state'].includes(key)) ||
      !['VENDOR_REQUEST','AUTHENTICATION','CONTROL_HISTORY'].includes(value.operation) ||
      !['TRANSPORT','HTTP_RESPONSE','BUSINESS_RESPONSE'].includes(value.stage) ||
      (value.http_status != null && (!Number.isInteger(value.http_status) || value.http_status < 100 || value.http_status > 599)) ||
      (value.code_state != null && !['ABSENT','NULL','PRESENT','UNRECOGNIZED'].includes(value.code_state)) ||
      (value.vendor_code != null && (typeof value.vendor_code !== 'string' || !/^(?:-?[0-9]{1,9}|[A-Z]{1,8}[0-9]{1,12})$/.test(value.vendor_code)))) return null;
  return value;
}

function validCallbackEvidence(value) {
  if (value == null) return true; // Legacy readers remain supported.
  if (typeof value !== 'object' || Array.isArray(value) ||
      Object.keys(value).some(key => !['callback_observed', 'scope_correlation',
        'response_correlation', 'callback_correlation', 'vendor_result'].includes(key)) ||
      (value.callback_observed !== null && value.callback_observed !== true) ||
      !['reported_success', 'unknown'].includes(value.vendor_result) ||
      ['scope_correlation', 'response_correlation', 'callback_correlation']
        .some(key => !['matched', 'conflict', 'unavailable'].includes(value[key]))) return false;
  return value.vendor_result !== 'reported_success' || (value.callback_observed === true &&
    value.scope_correlation === 'matched' && value.callback_correlation === 'matched' &&
    value.response_correlation !== 'conflict');
}
