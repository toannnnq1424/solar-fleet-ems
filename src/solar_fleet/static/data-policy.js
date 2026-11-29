import { l } from './i18n.js';

// One shared explanation for monitoring and settings; operational views keep
// only their current status and action-specific validation visible.
export function dataPolicyContent(ui) {
  const {div, e, p} = ui;
  const topics = [
    ['Nguồn dữ liệu', 'Data sources',
      'Số liệu hãng dùng để theo dõi nhà máy. Số đo đã xác minh được phân biệt riêng khi dùng cho điều khiển, tối ưu hoặc tính tiền.',
      'Vendor data supports plant monitoring. Verified measurements are identified separately when used for control, optimization or billing.'],
    ['Thời gian cập nhật', 'Update times',
      'Giờ hãng là thời điểm do nền tảng hãng báo cáo; giờ nhận là lúc SolarOne nhận phản hồi. Đồng bộ cloud có độ trễ và không phải đo tức thời.',
      'Vendor time comes from the vendor platform; receipt time is when SolarOne receives the response. Cloud synchronization has a delay and is not instantaneous measurement.'],
    ['Thông số thiết bị', 'Equipment settings',
      'Danh mục cấu hình không xác nhận quyền ghi. Giá trị lưu đệm và phản hồi chưa có bằng chứng đọc tại thiết bị không dùng để xác minh lệnh. Khoảng hãng khai báo chưa thay thế giới hạn vận hành đã nghiệm thu.',
      'A settings catalogue does not confirm write access. Cached values and responses without device-read proof cannot verify commands. Vendor-declared ranges do not replace commissioned operating limits.'],
    ['Thay đổi cấu hình', 'Changing settings',
      'Chức năng khả dụng đi qua xem trước, xác nhận và đọc lại kết quả. Lệnh chưa rõ kết quả phải được đối chiếu trước khi gửi thay đổi tiếp theo.',
      'Available controls require preview, confirmation and readback. Commands with unknown outcomes must be reconciled before another change is sent.'],
    ['Lưu trữ', 'Storage',
      'Bản cài đặt này lấy lịch sử theo yêu cầu từ hãng và giữ dữ liệu hiển thị tạm thời trong bộ nhớ. Tài khoản, cấu hình kết nối và nhật ký lệnh được lưu riêng.',
      'This installation fetches vendor history on demand and temporarily caches display data in memory. Accounts, connection settings and command audit are retained separately.'],
  ];
  return div('data-policy-content', ...topics.map(([vi, en, bodyVi, bodyEn]) =>
    div('data-policy-topic', e('h3', l(vi, en)), p(l(bodyVi, bodyEn)))));
}

export function readingDetails(ui, ...children) {
  const details = ui.e('details', '', 'reading-details');
  details.append(ui.e('summary', l('Chi tiết kỹ thuật', 'Technical details')), ...children);
  return details;
}
