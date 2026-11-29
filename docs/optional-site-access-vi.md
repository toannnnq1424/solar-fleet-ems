# Kết nối tại nhà máy — tùy chọn sau SEMS+

Đối chiếu mã SolarOne ngày **28/10/2026**. Nhà máy hiện chỉ dùng SEMS+; tiếp tục
xử lý kết nối đó. Các phương án dưới đây dành cho khi chủ nhà máy muốn bổ sung
đường đọc tại chỗ, không phải yêu cầu mua thêm thiết bị hoặc điều kiện để dùng cloud.

## Chọn đường kết nối

| Phương án | Cần có | SolarOne hiện có | Chưa được xác nhận |
|---|---|---|---|
| SEMS+ hiện tại | Tài khoản được chia sẻ đúng nhà máy và vùng máy chủ | Khám phá, số liệu hãng, biểu đồ và các lượt đọc cấu hình theo yêu cầu đã triển khai | Lệnh vật lý, kết quả áp dụng và khôi phục chưa nghiệm thu |
| GoodWe LAN | Máy chạy SolarOne truy cập được mạng nhà máy; IP thật, giao thức, model/logger/firmware | Reader cục bộ GoodWe qua adapter dùng chung; UDP hoặc TCP được chọn rõ ràng | Tương thích với thiết bị tại nhà máy này và điều khiển cục bộ chưa nghiệm thu |
| Gateway / Site Agent | Gateway được chủ nhà máy cấp quyền, danh sách thiết bị và cấu hình giao thức đã rà | Thu thập theo cấu hình thiết bị cụ thể; không cần một nhánh code riêng cho từng số sê-ri | Một gateway bất kỳ không tự trở thành đường ghi hoặc bằng chứng cấu hình mới |
| Home Assistant đã có | Máy HA độc lập, các sensor đúng thiết bị, IP nội bộ và token được quản trị an toàn | Bridge chỉ đọc các sensor đã chọn, kiểm đơn vị/thời gian và đưa vào hàng đợi agent | Chưa có bridge gọi dịch vụ điều khiển HA; không phải thay thế đường gửi lệnh SEMS+ |

**Home Assistant là phần mềm độc lập, không phải sản phẩm của GoodWe.** Nếu chưa
có HA thì không cần cài chỉ để tiếp tục công việc SEMS+ hiện tại.

## GoodWe LAN / Modbus

1. Nhờ người quản lý mạng hoặc nhà lắp đặt xác nhận IP/host đang dùng, model biến
   tần, logger, firmware, giao thức được bật và địa chỉ thiết bị/Unit ID đúng.
   Không đoán Unit ID theo số sê-ri; không quét cả mạng để tìm thiết bị.
2. Trong **Dữ liệu & kết nối**, mở phần kết nối cục bộ và chọn **Thêm biến tần kết
   nối cục bộ**. Chọn nhà máy, GoodWe, giao thức, IP/host, port và profile đã rà.
   Các nhãn này được đối chiếu với form trong `static/data-workspace.js`.
3. Với reader hiện tại, GoodWe UDP dùng **8899**; Modbus TCP mặc định **502**.
   Đây là mặc định trong code, không khẳng định thiết bị tại nhà máy đã mở port.
   Reader không tự đổi từ UDP sang TCP hoặc thử một giao thức khác khi thất bại;
   TCP port8899/custom UDP port chưa được reader này chấp nhận.
4. **Lưu sẽ bắt đầu thu thập tại địa chỉ đã nhập.** Chỉ lưu sau khi kiểm đúng thiết
   bị và mạng được cấp quyền. Đối chiếu serial/model, đơn vị, chiều công suất và
   thời gian với SEMS+ trước khi sử dụng số đo.
5. Nếu lỗi, giữ SEMS+ hiện tại và kiểm IP/giao thức/profile. Không mở cổng biến tần
   ra Internet, tắt kiểm tra chứng chỉ hoặc chạy thêm controller để thử.

Kết nối UDP/TCP thành công chỉ xác nhận đường truyền/đọc đã kiểm. Nó không tự mở
quyền ghi, nghiệm thu model hoặc cho phép gửi lệnh ngoài command engine.

## Gateway / Site Agent

Chuẩn bị sơ đồ kết nối thực, nhà máy được phép, ID thiết bị, protocol/profile,
địa chỉ và chu kỳ đọc phù hợp. Một agent có thể quản lý nhiều thiết bị qua danh
sách cấu hình; tránh chạy đồng thời nhiều bộ điều khiển cùng một biến tần.
Tách rõ biến tần, cụm pin và từng cổng pin theo quan hệ hãng báo cáo.

Trước khi kích hoạt, rà lượng dữ liệu/hàng đợi và đường ingest. Chính sách hiện
tại là **VENDOR_ON_DEMAND**, không bật lưu lịch sử nền hoặc mirror dữ liệu hãng
chỉ vì có thêm gateway. Thu thập agent có hàng đợi cục bộ riêng; đây là một thay
đổi lưu trữ cần được cấu hình và xét riêng, chưa được bật trong lượt này.

## Home Assistant đã có

Bridge nằm ở `src/solar_fleet/home_assistant_bridge.py`; lệnh agent hiện có là
`collect-home-assistant --profile <file>` cùng đối số bắt buộc `--spool <file>`.
Đây là đường CLI, chưa phải wizard HA hoàn chỉnh trên UI.

Profile cần `agent_id`, `base_url`, danh sách `bindings`, `reviewed_by`,
`evidence_reference` và giới hạn tuổi dữ liệu. Mỗi binding chỉ rõ `entity_id`
(sensor), `device_id` SolarOne và `expected_unit`. `base_url` hiện phải là origin
IP IPv4 nội bộ cụ thể, không kèm đường dẫn, credentials, query hoặc fragment.
Không mặc định mọi hostname/cloud URL HA đều được bridge chấp nhận.

Token được đọc từ `SOLAR_HA_TOKEN` trên máy agent, không đặt trong URL, Git, ảnh
hoặc chat. Bridge chỉ GET `/api/states/<sensor>`; không POST service hoặc sửa
state. Nó kiểm tên entity, đơn vị và thời gian `last_reported`/`last_updated`;
không biến thời điểm SolarOne nhận dữ liệu thành thời điểm thiết bị đo.

`collect-home-assistant` đưa số đo vào spool trên đĩa. Chưa chạy lệnh này ở nhà
máy hiện tại; cần duyệt scope và giới hạn hàng đợi trước khi dùng để tránh tái
phát sinh vấn đề tốn dung lượng. Không import toàn bộ automation/Predbat vào
runtime hoặc để hai scheduler cùng gửi lệnh.

## Thông tin có thể chuẩn bị sau

Chỉ cần tên phương án, IP/port hoặc URL nội bộ, model/logger/firmware, phạm vi
nhà máy và người quản lý mạng. Mật khẩu, token và khóa phải đi qua nơi lưu bí mật
phù hợp. Không cần gửi các thông tin này ngay để tiếp tục SEMS+.

Nghiệm thu điều khiển vẫn cần một thay đổi nhỏ có giới hạn, cấu hình gốc đủ tin
cậy, kết quả từ thiết bị và khôi phục được xác nhận. Tài liệu này không xác nhận
những bước đó đã hoàn tất.
