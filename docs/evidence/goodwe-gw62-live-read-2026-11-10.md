# GW62 · Đọc cấu hình pin GoodWe trên tài khoản thật

10/11/2026, giờ Việt Nam. Kiểm tra trên SolarOne tại máy người dùng với kết nối
GoodWe hiện có. Phiên SolarOne được người dùng đăng nhập trong Codex.

Lượt đọc theo yêu cầu từ biến tần 2 trả HTTP 409. Mã chẩn đoán theo từng bước
xác định nguyên nhân là cùng một khóa cấu hình xuất hiện nhiều lần trong
danh mục pin. Định tuyến đã sửa ở GW61 đi qua được bước đối chiếu biến tần cha
và chỉ số pin trước khi gặp lỗi phân tích danh mục.

Adapter hiện trả một mục chưa xác định cho mỗi khóa lặp và loại tất cả địa chỉ
của mục đó khỏi yêu cầu đọc. Những mục có định danh riêng vẫn được đọc. Va chạm
địa chỉ hoặc ID chức năng với một mục khác tiếp tục chặn đọc mục bị va chạm.
Chẩn đoán chỉ ghi mã bước do SolarOne đặt. Việc thêm tham số chẩn đoán ban đầu
bỏ sót một nơi gọi dùng chung trong danh mục biến tần, gây 13 ca lỗi. Nơi gọi
đó đã được cập nhật trước vòng kiểm thử cuối.

Lượt đọc sau khi nạp bản sửa trả HTTP 200 và `VENDOR_REQUEST`. Hai nhóm pin
đều hiển thị kết quả. Mỗi nhóm có bốn giá trị số được báo cáo và một mục giới
hạn trên SOC chưa xác định. Giá trị 0 được giữ nguyên ở hai mục cấu hình sạc
của mỗi nhóm. Phản hồi SolarOne có `source_timestamp=null` và
`control_eligible=false`. Đây là kiểm chứng đường đọc qua tài khoản thật.
Việc thiết bị trực tiếp lấy cấu hình vào thời điểm nào vẫn cần bằng chứng
từ giao thức. Tab SEMS+ yêu cầu đăng nhập lại.

## Đối chiếu bản web công khai của hãng

- Điểm vào `semsV2.611a1bbe.js` tải trang chi tiết thiết bị
  `index.ae7d9d3b.js`, trang này nhập mô-đun điều khiển
  `index.d3f8aabe.js`. SHA-256 của mô-đun là
  `29d0e6743e406a6d0496496898fb48842a792695513ab06aeb2e82be32f33aac`.
  Đây là mã của giao diện công khai được đọc như văn bản.
- Luồng yêu cầu đọc dùng `getDeviceFunctionParameters` với
  `sn/addresses/bitAddresses/addrFuncMap` và chọn `resultValues[sn]`.
  Giao diện cũng có đường lấy giá trị lưu đệm riêng.
- Luồng gửi tham số qua `setDeviceFunctionParameters` có
  `waitingForDevice` và `virtualSn`. Sau khi chờ HTTP, giao diện cập nhật
  giá trị từ dữ liệu vừa gửi. Luồng này chưa cung cấp cách đối chiếu kết quả
  áp dụng của thiết bị hoặc chứng minh giá trị đọc lại được lấy trực tiếp.
  [Mô-đun điều khiển SEMS+](https://semsplus.goodwe.com/assets/js/index.d3f8aabe.js)
- GoodWe công bố giao diện điều khiển theo lô với các luồng kết quả lệnh và
  truy vấn tham số riêng qua Kafka cho thiết bị đã được cấp quyền. Đây là
  dịch vụ riêng và tài liệu công khai chưa xác định hợp đồng phản hồi của
  tài khoản SEMS+ hiện tại.
  [Tài liệu API của GoodWe](https://community.goodwe.com/static/images/2024-08-20597794.pdf)

## Kiểm tra và bước tiếp

368 ca backend và 10 ca UI cô lập đạt. Hai cảnh báo backend đến từ thư viện
kiểm thử. Kiểm tra UI dùng luồng cấu hình hiện có và các chuỗi Việt/Anh.
Kiểm tra trên tài khoản thật ở giao diện tiếng Việt. Chất lượng bản dịch
chưa có đánh giá độc lập. Ruff, JavaScript syntax, diff và build đạt.
Một controller READONLY phục vụ cổng 8765. Sổ lệnh và sổ thử ghi nhận 0.

Bài thử ghi cần một tham số có định danh duy nhất, một giá trị gốc đọc được
với nguồn xác minh và cách nối lệnh hiện tại với kết quả áp dụng. Sau đó có
thể thực hiện thay đổi đã được duyệt, đọc lại, khôi phục giá trị gốc và xác minh
lần đọc cuối qua engine. Trạng thái nghiệm thu điều khiển vật lý còn mở.
