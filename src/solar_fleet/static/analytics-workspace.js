import { l, t, number, date } from './i18n.js';
import { metricTiles } from './ui-visuals.js';
import { archiveCapacity, dataPolicyInfo } from './archive-capacity.js';
import { equipmentCatalog } from './equipment-labels.js';

// Analytics intents are read-only; archive policy is a separate global-admin action.
// No SQL, vendor command, provider or credentials in this UI.
export async function analyticsWorkspace(ui, siteId) {
  const {div, e, p, btn, card, field, select, input, table, api} = ui;
  const root = div('stack analytics-workspace');
  const prefix = '/sites/' + encodeURIComponent(siteId) + '/analytics';
  let status;
  try { status = await api(prefix + '/status'); }
  catch (error) { return card(l('Phân tích nội bộ', 'Internal analytics'), p(error.message, 'bad')); }
  if (status.archive.state === 'DISABLED') {
    root.append(card(l('Chính sách dữ liệu', 'Data policy'),
      dataPolicyInfo(ui, status.archive.data_policy || {mode:'VENDOR_ON_DEMAND'}),
      p(l('Các phân tích này cần lịch sử lưu trên máy. Để xem dữ liệu hãng, mở Dữ liệu trong Tổng quan nhà máy.',
        'These analyses need locally saved history. To view vendor data, open Data in the plant Overview.'), 'field-help'),
      p(l('Bản nhận đã lưu: ', 'Archived receipts: ') + number(status.archive.receipts_observed, 0), 'field-help')));
    return root;
  }
  const capacity = status.archive.capacity;
  if (capacity) {
    const mib = value => number(value / 1048576, 1) + ' MiB';
    const usage = p(mib(capacity.used_bytes) + ' / ' + mib(capacity.limit_bytes), capacity.warning ? 'notice warn' : '');
    root.append(card(l('Dung lượng lịch sử', 'History storage'),
      usage,
      p(l('Tiết kiệm nhờ nén không mất dữ liệu: ', 'Saved through lossless compression: ') + mib(capacity.saved_bytes)),
      p(l('Không tự xóa lịch sử. Cảnh báo khi chạm 80% dung lượng hoặc số bản ghi.', 'History is never automatically deleted. Warnings begin at 80% of storage or record capacity.')),
      await archiveCapacity(ui, updated => {
        usage.textContent = mib(updated.used_bytes) + ' / ' + mib(updated.limit_bytes);
        // Row-count warnings can remain even when the byte budget increases.
      })));
  }
  if (status.archive.gaps?.length) {
    const paused = status.archive.gaps.some(gap => gap.active !== false);
    root.append(p(paused
      ? l('Đang tạm ngừng lưu lịch sử. Số đo hiện tại vẫn cập nhật.', 'History recording is paused. Latest readings still update.')
      : l('Đã tiếp tục lưu lịch sử. Các khoảng gián đoạn trước đó chưa được khôi phục đầy đủ.', 'History recording has resumed. Earlier gaps have not been fully recovered.'), 'notice warn'));
  }
  root.append(metricTiles(ui, [
    ['database', l('Bản nhận đã lưu', 'Archived receipts'), status.archive.receipts_observed, status.archive.count_truncated ? '+' : '', 'blue'],
    ['clock', l('Cửa sổ truy vấn tối đa', 'Maximum query window'), status.limits.max_days, l('ngày','days'), 'purple'],
    ['shield', l('Xử lý dữ liệu', 'Data processing'), l('Nội bộ', 'Internal'), '', 'green'],
  ]));
  const intents = [['freshness',l('Độ mới dữ liệu','Data freshness')], ['coverage',l('Độ phủ kênh đo','Channel coverage')],
    ['power',l('Lịch sử công suất','Power history')], ['change_history',l('Lịch sử thay đổi','Value changes')]];
  const intent = select(intents, 'freshness');
  const period = select([['1',l('24 giờ','24 hours')], ['7',l('7 ngày','7 days')], ['31',l('31 ngày','31 days')]], '1');
  const equipment = equipmentCatalog(ui.state.fleet.devices, ui.state.fleet.sites)
    .filter(row => row.device.site_id === siteId);
  const labels = new Map(equipment.map(row => [row.device.id, row.label]));
  const deviceName = id => labels.get(id) || l('Thiết bị không còn trong danh mục', 'Equipment no longer in inventory');
  const device = select([['',l('Tất cả thiết bị','All devices')], ...equipment.map(row => [row.device.id, row.label])], '');
  const metric = input('text');
  metric.maxLength = 150;
  metric.placeholder = l('Tất cả kênh đo', 'All channels');
  const result = div('analytics-result');
  result.setAttribute('aria-live', 'polite');
  const question = input('text');
  question.maxLength = 1000;
  question.placeholder = l('Ví dụ: lịch sử thay đổi', 'For example: change history');
  let revision = 0;
  async function execute(assistant = false) {
    const current = ++revision;
    const end = new Date(), start = new Date(+end - Number(period.value) * 86400000);
    const body = {start: start.toISOString(), end: end.toISOString(), limit: 100};
    if (device.value) body.device_id = device.value;
    if (metric.value.trim()) body.metric = metric.value.trim();
    if (assistant) body.question = question.value;
    else body.intent = intent.value;
    result.replaceChildren(p(l('Đang truy vấn…','Querying…')));
    try {
      const response = await api(prefix + (assistant ? '/assistant' : '/query'), body);
      if (current !== revision || ui.state.site && ui.state.site !== siteId) return;
      if (response.state === 'CLARIFICATION_REQUIRED') {
        result.replaceChildren(p(l('Chọn một mục phân tích hoặc dùng các cụm: độ mới dữ liệu, độ phủ dữ liệu, công suất, lịch sử thay đổi.',
          'Choose an analysis or use: freshness, coverage, power, change history.'))); return;
      }
      const rows = response.table.rows;
      result.replaceChildren(div('analytics-result-heading',
        e('h3', intents.find(([key]) => key === response.intent)?.[1] || l('Kết quả','Results')),
        e('span', number(rows.length, 0) + l(' kết quả',' results'), 'badge')),
        p(date(response.window.start) + ' – ' + date(response.window.end), 'small muted'));
      if (response.truncated) result.append(p(l('Đã giới hạn kết quả. Thu hẹp thời gian hoặc chọn một thiết bị.',
        'Results limited. Narrow the window or select a device.'), 'warn'));
      if (response.coverage) result.append(div('analytics-coverage',
        e('span', number(response.coverage.channels_observed, 0) + l(' kênh đo',' channels')),
        e('span', number(response.coverage.receipts_observed, 0) + l(' bản nhận',' receipts')),
        e('span', number(response.coverage.observations_scanned, 0) + l(' số đo đã xét',' observations scanned'))));
      const changes = response.intent === 'change_history';
      const changeLabel = {first:l('Lần đầu','First observation'), changed:l('Thay đổi','Changed'), correction:l('Hiệu chỉnh','Correction')};
      result.append(table([l('Thiết bị','Device'), l('Chỉ số','Metric'), l('Giá trị','Value'),
        ...(changes ? [l('Loại thay đổi','Change type')] : []),
        l('Chất lượng','Quality'), l('Thời điểm đo','Measured at'), l('Nhận lúc','Received at'), l('Độ mới','Freshness')], rows.map(row => [
        deviceName(row.device_id), e('code', row.metric, 'analytics-channel'),
        row.value == null ? '—' : number(row.value, 2) + ' ' + (row.unit || ''),
        ...(changes ? [changeLabel[row.change_kind] || '—'] : []),
        row.quality ? t(row.quality) : '—',
        row.source_timestamp ? date(row.source_timestamp) : '—', date(row.received_at),
        ui.badge(({FRESH:l('Mới','Fresh'), STALE:l('Đã cũ','Stale'), UNKNOWN:l('Chưa rõ giờ đo','Time unknown'),
          INVALID_CLOCK:l('Sai mốc giờ','Invalid clock')})[row.freshness] || '—', row.freshness === 'FRESH' ? 'good' : 'warn'),
      ])));
      if (!rows.length) result.append(p(l('Chưa có lịch sử phù hợp. Dữ liệu bắt đầu được lưu từ khi bật kho lịch sử.',
        'No matching history. Archival starts when history collection is enabled.')));
      const evidence = e('details', '', 'analytics-evidence');
      evidence.append(e('summary', l('Nguồn & giới hạn phân tích','Sources & analysis limits')),
        p(response.sources.map(s => s.table + ' · ' + s.receipt_table).join(', ')),
        p(l('Mốc lọc: thời gian nhận. Số đo thiếu giờ nguồn không được coi là dữ liệu mới; số lần nhận không phản ánh độ phủ đủ kỳ.',
          'Window basis: receipt time. A missing source time does not establish freshness; receipt counts do not establish complete coverage.')),
        p(l('Chỉ đọc · không điều khiển thiết bị · không gửi dữ liệu ra ngoài.',
          'Read only · no device control · no external data transfer.')));
      result.append(evidence);
    } catch (error) { if (current === revision) result.replaceChildren(p(error.message, 'bad')); }
  }
  root.append(card(l('Khám phá dữ liệu', 'Explore data'),
    div('analytics-query-toolbar', field(l('Phân tích','Analysis'), intent), field(l('Thời gian','Window'), period),
      field(l('Thiết bị','Device'), device), btn(l('Xem kết quả','Run analysis'), () => execute(), 'primary')),
    field(l('Lọc theo mã kênh đo','Filter by channel ID'), metric), result));
  root.append(card(l('Trợ lý dữ liệu nội bộ', 'Internal data assistant'),
    ui.badge(l('LLM chưa cấu hình','LLM not configured')),
    p(l('Tra cứu theo nhóm câu hỏi có sẵn. Chưa hỗ trợ hỏi đáp tự do.', 'Uses predefined analytical questions. Free-form Q&A is not configured.')),
    div('analytics-assistant-input', field(l('Câu hỏi','Question'), question),
      btn(l('Tra cứu nội bộ','Query internally'), () => execute(true), 'secondary'))));
  await execute();
  return root;
}
