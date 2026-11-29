import { l } from './i18n.js';

let pending;
export async function requestLatestReadings(api, scope = {}) {
  // All buttons share a request; the server is the authority for quotas/scope.
  if (pending) return {state: 'BUSY', updated: 0, retry_after_seconds: 15};
  pending = api('/readings/refresh', scope);
  try { return await pending; } finally { pending = null; }
}

export function refreshReadingMessage(result) {
  const target = {
    NOT_COLLECTED: l('Thiết bị chưa nằm trong phạm vi thu thập của kết nối này.', 'This equipment is outside the collection scope of this connection.'),
    DEFERRED: l('Thiết bị chưa đến lượt đọc. SolarOne sẽ tiếp tục theo vòng đồng bộ.', 'This equipment is queued for a later collection batch.'),
    NO_RESPONSE: l('Lượt đọc đã yêu cầu thiết bị này nhưng hãng chưa trả phản hồi.', 'This batch requested the equipment without receiving a vendor response.'),
    NO_VALUES: l('Hãng đã phản hồi cho thiết bị này. Lượt đọc chưa có giá trị đo.', 'The vendor responded for this equipment. The response contained no readings.'),
  }[result.target_read];
  if (result.state === 'UPDATED' && target) return target;
  const messages = {
    UPDATED_HISTORY_PAUSED: l('Đã cập nhật số đo mới. Kho lịch sử đầy nên phần lưu lịch sử đang tạm dừng.', 'Latest readings updated. Historical archiving is paused because its storage budget is full.'),
    UPDATED: l('Đã hoàn tất lượt đọc từ hãng. Hãng có thể vẫn trả cùng thời điểm đo.', 'Vendor read completed. The source may still return the same measurement time.'),
    PARTIAL: l('Chỉ cập nhật được một phần; kiểm tra Dữ liệu & kết nối.', 'Partially refreshed; check Data & connections.'),
    FAILED: l('Chưa đọc được từ hãng. Dữ liệu cũ không được coi là mới.', 'Vendor read failed. Old readings are not marked fresh.'),
    NO_SOURCE: l('Chưa có nguồn hãng đang bật trong phạm vi này.', 'No enabled vendor source in this scope.'),
    BUSY: l('Bộ thu thập đang chạy hoặc vừa chạy; màn hình sẽ nhận bản mới tự động.', 'Collector is active or has just run; the screen will receive new receipts automatically.'),
    WAITING: l('Chưa đến lượt gọi tiếp theo để bảo vệ giới hạn tài khoản.', 'Waiting for the next permitted account read.'),
  };
  return (messages[result.state] || l('Chưa xác định kết quả đồng bộ.', 'Refresh result unknown.')) +
    (result.retry_after_seconds != null && ['WAITING', 'BUSY'].includes(result.state) ?
      l(' Thử lại sau khoảng ', ' Retry in about ') + result.retry_after_seconds + l(' giây.', ' seconds.') : '');
}
