# SOLARMAN: xin App ID và App Secret

Kiểm tra lại ngày 28/11/2026. Đã mở Help Center bằng Chrome và xác minh thư SolarOne đã được tạo thành ticket **#35251**. Ticket đang ở trạng thái **New**. Lịch sử hiển thị thư mở yêu cầu và phần bổ sung xin gói miễn phí. [Ticket trong Help Center](https://helpcenter.solarmanpv.com/portal/en/ticket/216011000024492420) · [Checklist và mẫu thư](vendor-api-access-guide-vi.md).

## Các bước

1. Xác định tài khoản đang thuộc SOLARMAN Smart hay Business và vùng máy chủ.
2. Với SolarOne, bổ sung hồ sơ bằng **Reply** trong ticket #35251 hiện có. [Hướng dẫn kích hoạt chính thức](https://helpcenter.solarmanpv.com/portal/en/kb/articles/i-want-to-open-api-how-can-i-open-api).
3. Cung cấp email tài khoản, vai trò thực tế, mục đích/website nếu có, gói miễn phí hoặc trả phí muốn hỏi.
4. Chủ tài khoản đọc Developer Agreement và xác nhận đồng ý để bổ sung vào hồ sơ. Hướng dẫn công khai ghi gói miễn phí cho Smart tối đa 3 nhà máy và 200.000 lượt/năm, còn Business dùng gói trả phí. Cần hãng xác nhận điều kiện của tài khoản và pilot SolarOne.
5. Hãng xét duyệt/kích hoạt và cấp App ID/App Secret. Hỏi rõ khóa áp dụng vùng nào và cách từng khách hàng cấp quyền.

Lời mời đã mở quyền vào Help Center và xem ticket. Hãng vẫn cần xét duyệt hồ sơ Smart/Business để cấp khóa OpenAPI.

Chủ tài khoản đã chọn gói miễn phí và vai trò nhà phân phối, đồng thời là người phát triển SolarOne. Đã gửi qua Help Center Reply trong ticket #35251 qua Chrome. Thư xin pilot một trạm được ủy quyền hoặc sandbox và hỏi khả năng xin quyền thử điều khiển. Chờ hãng phản hồi về điều kiện gói miễn phí. Hồ sơ kích hoạt còn cần loại tài khoản và sự đồng ý của chủ tài khoản với Developer Agreement.

## Dùng với SolarOne

Với đợt thử một nhà máy và một thiết bị, đặt chu kỳ 600 giây trong **Dữ liệu & kết nối → Thu thập → Chính sách thu thập** sau khi hãng duyệt. Adapter hiện gọi một lần lấy số liệu cho mỗi thiết bị. Chu kỳ 120 giây tương đương khoảng 262.800 lượt/năm chỉ cho một thiết bị. Chu kỳ 600 giây tương đương khoảng 52.560 lượt/năm cho số liệu định kỳ, cộng tối đa khoảng 52.560 lượt khám phá nếu mỗi lần chỉ có một trang nhà máy và một trang thiết bị. Còn phải tính xác thực, lịch sử, cảnh báo, phân trang và các hệ thống khác dùng chung khóa. Đây là ước tính theo cấu hình thử, cần đối chiếu bộ đếm hãng trước khi thêm thiết bị hoặc giảm chu kỳ. [Hạn mức chính thức](https://helpcenter.solarmanpv.com/portal/en/kb/articles/points-to-note-when-activating-the-api).


Connector hiện có nhận `app_id`, `app_secret`, định danh người dùng và mật khẩu; có lựa chọn vùng. Khóa ứng dụng không thay tài khoản có quyền với nhà máy. Không cần khách hàng thông thường tự xin khóa nếu sau này SolarOne được hãng chấp thuận mô hình ứng dụng dùng chung; luồng quản trị/consent đó phải được xây và nghiệm thu riêng, hiện không được suy ra từ form.

Sau khi được cấp, kiểm vùng, quota, phạm vi trạm và đúng logger/model. Với Business, xác nhận `orgId` cho token. Để gửi lệnh, cần quyền **Custom Commands / Device Control** trên SOLARMAN, do nhà sản xuất inverter cấp nếu quyền chưa có. Xin đúng giao thức và hợp đồng xác nhận, đọc lại, khôi phục cho model đã chọn. [Kích hoạt và cấu hình token](https://helpcenter.solarmanpv.com/portal/en/kb/articles/points-to-note-when-activating-the-api) · [Quyền điều khiển](https://helpcenter.solarmanpv.com/portal/en/kb/articles/how-to-control-inverter-via-api)
