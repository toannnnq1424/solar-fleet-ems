import { l, number } from './i18n.js';

// The same policy copy is used by administration and site analytics.
export function dataPolicyInfo(ui, policy) {
  const root = ui.div('stack');
  if (policy?.mode === 'VENDOR_ON_DEMAND') {
    root.append(ui.p(l('Đọc từ hãng theo nhu cầu', 'Read from vendor on demand')));
    if (policy.cache) {
      root.append(ui.p(l('Bộ nhớ đệm RAM dùng chung: tối đa ', 'Shared RAM cache: up to ') +
        number(policy.cache.max_bytes / 1048576, 0) + ' MiB · TTL ' +
        number(policy.cache.ttl_seconds, 0) + l(' giây', ' seconds') + ' · ' +
        number(policy.cache.max_entries, 0) + l(' mục tối đa.', ' entries maximum.'), 'field-help'));
    }
    root.append(ui.p(l('Không lưu lịch sử trên máy. Không có lịch sử ngoại tuyến; dữ liệu phụ thuộc API hãng.',
      'History is not saved locally. No offline history; data depends on the vendor API.'), 'field-help'));
  } else if (policy?.mode === 'LOCAL_ARCHIVE') {
    root.append(ui.p(l('Lưu lịch sử cục bộ', 'Local history archive')));
  }
  return root;
}

// Global administration only; the API independently enforces session/RBAC/CSRF.
export async function archiveCapacity(ui, onChanged = () => {}) {
  const {div, e, p, field, select, input, api} = ui;
  const root = div('stack archive-capacity');
  const feedback = p('', 'field-help');
  feedback.setAttribute('aria-live', 'polite');
  let snapshot;
  try { snapshot = await api('/archive/capacity'); }
  catch { return p(l('Chưa tải được chính sách dung lượng. Tải lại trước khi chỉnh sửa.',
    'Storage policy could not be loaded. Reload before editing.'), 'warn'); }
  const mib = bytes => number(bytes / 1048576, 0) + ' MiB';
  const policy = snapshot.data_policy;
  if (policy) root.append(dataPolicyInfo(ui, policy));
  if (policy?.mode === 'VENDOR_ON_DEMAND') {
    return root;
  }
  const current = p('');
  const updateCurrent = () => { current.textContent = l('Hạn mức hiện tại: ', 'Current budget: ') + mib(snapshot.limit_bytes); };
  updateCurrent();
  const choice = select(snapshot.choices.map(value => [String(value), mib(value)]), String(snapshot.limit_bytes));
  const confirm = input('checkbox');
  let pending = false;
  const save = e('button', l('Lưu hạn mức lịch sử', 'Save history budget'), 'secondary');
  save.type = 'button';
  save.onclick = async () => {
    if (pending || !confirm.checked || choice.value === String(snapshot.limit_bytes)) return;
    pending = true;
    save.disabled = true;
    choice.disabled = confirm.disabled = true;
    feedback.textContent = l('Đang kiểm tra dung lượng và lưu…', 'Checking capacity and saving…');
    try {
      snapshot = await api('/archive/capacity', {limit_bytes: Number(choice.value),
        expected_revision: snapshot.revision, confirmed: true});
      updateCurrent();
      onChanged(snapshot);
      feedback.textContent = l('Đã lưu. Lượt thu thập tiếp theo sẽ kiểm tra lại dung lượng; khoảng thiếu lịch sử cũ vẫn được giữ.',
        'Saved. The next collection checks capacity again; existing historical gaps remain recorded.');
    } catch {
      feedback.textContent = l('Chưa lưu được: quyền, phiên bản hoặc dung lượng ổ đĩa có thể đã thay đổi. Tải lại và kiểm tra trước khi thử lại.',
        'Not saved: access, revision or disk capacity may have changed. Reload and review before retrying.');
      // Do not silently rebase an approval or automatically retry a mutation.
      choice.disabled = confirm.disabled = true;
      return;
    } finally { pending = false; confirm.checked = false; save.disabled = true; }
    choice.disabled = confirm.disabled = false;
  };
  save.disabled = true;
  const changed = () => { save.disabled = !confirm.checked || choice.value === String(snapshot.limit_bytes); };
  choice.onchange = () => { confirm.checked = false; changed(); };
  confirm.onchange = changed;
  root.append(current, p(l('Áp dụng cho toàn bộ kho trên máy này. Không xóa dữ liệu, không đổi giới hạn số bản ghi hoặc bỏ bảo vệ ổ đĩa.',
    'Applies to the entire local archive. No data deletion, record-limit change or disk-safety bypass.')),
    field(l('Hạn mức lịch sử', 'History budget'), choice),
    field(l('Tôi xác nhận thay đổi hạn mức toàn hệ thống', 'I confirm the system-wide budget change'), confirm), save, feedback);
  return root;
}
