# Báo cáo hoạt động SEMS+ và tiến độ GoodWe, 11/11/2026

Đã đối chiếu Báo cáo biến tần → Báo cáo hoạt động trong tab SEMS+ đã đăng nhập.
Tài liệu hãng mô tả chọn nhà máy, khoảng thời gian, chỉ số và tải báo cáo.
[Tài liệu SEMS+ Web](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-WEB_User-Manual-EN.pdf)

Client gốc gửi một yêu cầu đọc tới đường báo cáo riêng cho hai biến tần cùng
trạm. Xác nhận yêu cầu bước 5 và 1 phút. Phản hồi 1 phút có đúng hai đích, trục
00:00, 00:01, 00:02, 00:03 và 1.440 vị trí trong ngày. Giờ là nhãn lịch địa
phương. Phản hồi có độ lệch múi giờ theo quy ước dấu của hãng. Bảng chứa công
suất tác dụng, phản kháng, hệ số công suất, công suất và SOC của hai cổng pin,
cùng công suất máy phát. Cột máy phát trả null trong lượt đọc. Giữ null và số
0 trong dữ liệu chuẩn hóa. Các bước 10, 30 và 60 phút dùng cùng tham số đã
được xác định từ client công khai. Phạm vi hoạt động đã đối chiếu là gateway
HK, loại biến tần và tài khoản được cấp quyền hiện có.

Nguồn công khai đã đọc như văn bản. Các phần chuyển đổi và kiểm tra dữ liệu
được viết độc lập.

- [Hàm gọi báo cáo](https://hk-semsplus.goodwe.com/assets/js/report.810647f0.js), SHA-256 `07f6d914d94e369eec6b2fa8d0bbab76bb05ba1f103927ac1dcef6dd0c68bbcc`.
- [Tham số giao diện](https://hk-semsplus.goodwe.com/assets/js/index.1afcced5.js), SHA-256 `7084a271abf034b82b97e04bf5799bbef3ea0f8d9dbad00fa98eb3f318de0957`.
- [Các lựa chọn chu kỳ](https://hk-semsplus.goodwe.com/assets/js/common.7f165f75.js).
- `before_project/pygoodwe-main/pygoodwe/__init__.py` đã xem mã xuất công suất và báo cáo tháng. Các hàm này sử dụng Classic SEMS. `ioBroker.goodwe-sems-main/lib/semsApi.js` xử lý đăng nhập và đọc trạm. Không thấy hợp đồng báo cáo phút HK trong hai phần triển khai đó, nên đợt này giữ nguyên các phụ thuộc.

SolarOne thêm giao diện đọc tùy chọn `DeviceOperationReportReader` và tái sử
dụng mô hình chuỗi thiết bị. Backend kiểm từng thiết bị theo phiên và quyền
nhà máy, kiểm cùng binding trước và sau khi chờ, rồi đối chiếu đích trong
phản hồi. Một lượt gửi tối đa bốn biến tần cùng trạm và một ngày. Khi đã có
thông tin múi giờ trạm, chỉ cần một lượt đọc dữ liệu hãng. Lần đầu có thể
cần thêm một lượt đọc thông tin trạm. Ngân sách chung tính theo tài khoản
và từng thiết bị. Cache giữ tối đa tám kết quả chuẩn hóa trong bộ nhớ,
60 giây cho hôm nay, 300 giây cho ngày cũ. Bộ thu lịch sử và quyền ghi vật
lý giữ theo cấu hình hiện hành. Cửa sổ 31 ngày là giới hạn truy vấn của
SolarOne, độ phủ thực tế do hãng quyết định.

Các thay đổi cùng đợt: so sánh tuần/tháng của tối đa bốn nhà máy trên số liệu
SolarOne đã nhận, tổng theo kỳ và trung bình kèm số ngày có mẫu. Báo động nhà
máy gom các trang đang mở của một nhóm biến tần với trạng thái từng lượt đọc.
Danh mục lọc theo kết nối thiết bị hoặc độ mới công suất trạm. Việc đối chiếu
phần mềm, chức năng gốc SEMS+ và các phần còn mở ghi tại checkpoint.

## Kiểm thử trên tài khoản thật

| Luồng | Quan sát |
|---|---|
| Báo cáo 1 phút, 11/11 | Hai biến tần. So sánh 3 mốc đầu của công suất phản kháng mỗi thiết bị, khớp 6/6 ô. |
| Báo cáo 5 phút, 11/11 | Hai biến tần. So sánh 00:00, 00:05 và 00:10, khớp 6/6 ô phản kháng. Một lần tải gián đoạn trước khi đọc lại thành công. |
| Lịch sử 10/11 | Hai biến tần có dữ liệu ở bước 10, 30 và 60 phút. Sau nạp bản cuối, 1 phút có 24 dải giờ, mốc đầu 00:00 và dải cuối tới 23:59. |
| Thống kê tháng và báo động | Hai nhóm biến tần, sáu dòng chỉ số thống kê. Cảnh báo cấp trạm đọc 2/2 biến tần, 14 dòng trên các trang đã mở. |
| Danh mục | Trạm duy nhất có số liệu công suất còn hiệu lực trong lượt đọc. Thử lọc kết nối thiết bị theo trạng thái chưa xác minh rồi trở về Tất cả. |

Benchmark nội bộ trên 46.080 ô fixture (4 biến tần × 8 kênh × 1.440 mốc)
cho thời gian parse trung vị 19,0 ms qua 8 lần. Mỗi lần chỉ dựng tối đa 60
cột trên giao diện. Thời gian qua mạng phụ thuộc dịch vụ hãng và ngân sách
đọc của tài khoản.

Một listener READONLY chạy trên cổng 8765. Cơ sở dữ liệu dùng
`VENDOR_ON_DEMAND` với 0 bản ghi lệnh và 0 mẫu lịch sử. Dữ liệu nhiều trạm
được kiểm bằng fixture vì phạm vi tài khoản thật có một trạm.

Suite backend toàn dự án đạt 5.294 ca. Sau chỉnh xác thực DTO ở API,
chạy lại 217 ca liên quan với cảnh báo serializer Pydantic được coi là
lỗi. Suite UI tích hợp đạt 62 ca, gồm kiểm tra bố cục tiếng Việt ở 390 px
và tiếng Anh ở 1.440 px. Chưa có thẩm định chất lượng bản dịch độc lập.
