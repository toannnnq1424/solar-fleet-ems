# GW67 · Kiểm tra đường điều khiển GoodWe trên tài khoản thật

10/11/2026, giờ Việt Nam. Kiểm tra trong Codex với phiên SEMS+ và SolarOne đã
đăng nhập. Đối chiếu thiết bị bằng số sê-ri và cổng được hãng báo cáo. Chỉ lưu
cấu trúc và số đếm đã lọc, không lưu payload, thông tin tài khoản hoặc định danh
nhà máy trong bằng chứng này.

| Thao tác | Kết quả |
|---|---|
| Làm mới nhóm bảo vệ SOC của BAT1 trong SEMS+ | Native POST `get-cache-device-function-parameters`, HTTP 200, mã `00000`. Payload có `sn`, `data`, `resultValues`. Đây là đọc lưu đệm. |
| Chọn đọc pin từ chi tiết cổng pin trong SolarOne trước khi sửa | HTTP 409 `adapter_feature_not_implemented`. Adapter nhận phạm vi đọc qua biến tần cha. |
| Chọn đọc theo yêu cầu từ biến tần cha có cùng sê-ri trong SolarOne | HTTP 200 `VENDOR_REQUEST`. Hai nhóm, mỗi nhóm bốn giá trị số và một tham số mơ hồ. `source_timestamp=null`, `control_eligible=false`. |
| Mở trang đầu nhật ký điều khiển của biến tần trong SEMS+ | Native `operator-log/page`, HTTP 200, mã `00000`, 15 dòng cũ. 10 dòng lệnh theo tên có `requestId` khớp ở phản hồi và callback. 5 dòng còn lại có mã khớp trong callback, phản hồi không có `requestId`. |

Các dòng lịch sử chỉ chứng minh tương quan trong từng dòng. Dữ liệu chưa xác
định phản hồi nào của lệnh mới dùng được để xác nhận thiết bị đã áp dụng, hoặc
lượt đọc nào lấy cấu hình trực tiếp tại thiết bị. `operatorTime` hiển thị thời
gian phát hành. Cấu trúc có `updateTime` nhưng vai trò thời gian đó chưa được xác
minh. Không dùng hai trường này làm thời điểm đo cấu hình.

Phát hiện tên hai biến tần do SolarOne tự đánh số ngược với tên SEMS+. Danh mục
hãng đã trả tên thật trong `name` của từng mục gắn với đúng sê-ri. Adapter đưa
tên đã lọc qua quan sát thiết bị dùng chung. Danh mục dùng tên đã đặt tại chỗ
trước, rồi tên hãng, rồi nhãn dự phòng. Cổng pin tiếp tục giữ định danh riêng.
Adapter cũng báo phạm vi cấu hình đặt ở thiết bị cha để bộ chọn cổng pin chỉ
hiện mục nhận diện và chỉ đường đọc cấu hình qua biến tần.

Điều kiện còn mở nằm ở [đề cương nghiệm thu](../hardware-acceptance.md#4-bài-thử-đầu-tiên-qua-goodwe-sems).
Các lượt kiểm tra trên chỉ đọc. Không có thay đổi thiết lập hay lượt khôi phục.
