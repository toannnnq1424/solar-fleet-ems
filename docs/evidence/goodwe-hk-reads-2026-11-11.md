# Đối chiếu đọc GoodWe SEMS+ HK · 11/11/2026

Kiểm trong trình duyệt Codex bằng tài khoản đang được cấp. Bảng ghi các trường cần để tích hợp. Không lưu phản hồi thô, thông tin đăng nhập hay định danh khách hàng.

| Màn SEMS+ | Quan sát | Cách dùng trong SolarOne |
|---|---|---|
| Danh sách nhà máy | `/web/sems/sems-plant/api/portal/stations/page` trả mã `status` 1 cho dòng “Đang chạy”. Bộ lọc SEMS+ dùng 0 cho Ngoại tuyến, 3 cho Đang chờ và 11 cho Xây dựng. | Ghép theo nhà máy đã khám phá trên kết nối HK. Hiển thị trạng thái theo nguồn hãng và hạn của bản đọc metadata 15 phút. Mã chưa biết để trống. Đã kiểm thật bộ lọc Đang chạy trả một nhà máy và Ngoại tuyến trả không dòng. |
| Trung tâm báo động | `/web/sems/sems-alarm/api/v2/alarm/page` gửi `timeType: 1` cho ngày xảy ra. Khi chọn ngày phục hồi và bấm tìm, SEMS+ gửi `timeType: 2, status: 1`. Có trường `confirmed` dạng boolean. | Đọc theo số sê-ri đã cấp, xác minh ngày phục hồi theo lịch hãng. Đã đọc một bản ghi thật trong 7 ngày. Lọc Đã xác nhận trả 0, Chưa xác nhận trả 1, nút CSV hoạt động với danh sách hiện tại. Đối chiếu nội dung CSV trong ca UI cô lập. |
| Phân tích → Chẩn đoán I–V → cấu hình | `/sems/semsportal/api/IVDiagno/QueryInverterWiringConfig` trả hai dòng “Chưa cấu hình”. Tìm theo biến tần gửi `inverterSN`, `status: "0"`, `pageIndex: 1`, `pageSize: 10`. Dòng khớp số sê-ri có `status: 0` dạng số. | Interface tùy chọn chỉ trả trạng thái của biến tần đã chọn sau khi đối chiếu số sê-ri. Đã đọc một biến tần thật trong SolarOne và nhận “Chưa cấu hình”. |
| Phân tích → Tính nhất quán của pin | Danh sách trạm pin và lịch sử phân tích không có tài sản đủ điều kiện trong tài khoản này. Nút bắt đầu bị vô hiệu hóa. | Chờ mẫu thật có ánh xạ BMS, cổng và cell trước khi tích hợp kết quả. |
| Trung tâm báo cáo → Báo cáo của tôi | Danh sách ban đầu trống. Đã tạo một báo cáo thống kê kiểm tra, phạm vi một trạm trong tháng hiện tại. Bản ghi chuyển từ `NOT_STARTED` sang `COMPLETED` và có tệp XLSX. | Interface dùng chung đọc các báo cáo trạm đã lưu. SolarOne thật hiện báo cáo kiểm tra và tải được XLSX 8.161 byte, đầu tệp ZIP hợp lệ. |
| Trung tâm dịch vụ → Hướng dẫn sử dụng | Mở hướng dẫn trong trang SEMS+ chính thức. Có bảo hành, thông báo, tin tức và các lối hỗ trợ khác. | Dùng `IntegrationPlugin.documentation` và một component dùng chung trong Dịch vụ và Tài liệu của thiết bị. Đã bấm thử liên kết từ SolarOne và tới đúng hướng dẫn. |

## Kiểm chứng phần dịch vụ

- Liên kết tài liệu có nhãn VI/EN và đúng nền tảng kết nối. API kiểm phạm vi nhà máy của người đang đăng nhập. Tra danh mục tài liệu chỉ đọc cấu hình cục bộ.
- Các ca UI kiểm lỗi tải và thử lại, URL không hợp lệ, loại bỏ URL có thông tin đăng nhập và giữ bố cục 390/1.440 px. Kiểm trực tiếp hai lối vào trên tài khoản GoodWe đang dùng.
- Danh mục tài liệu, bố cục và tương tác đã kiểm trong phạm vi các ca nêu trên. Bản dịch chưa được người bản ngữ thẩm định độc lập.

## Báo cáo trạm đã lưu

- Yêu cầu đọc danh sách gốc là `POST /sems/sems-report/api/report/records`, thân `{currentPage: 1, pageSize: 15}`. Phản hồi `data` có `dataList`, `current`, `total`. Bản ghi có `stationIds`, tên, thời gian tạo, loại, trạng thái và đường dẫn tệp. Adapter chỉ trả báo cáo có đúng một trạm khớp trạm đã chọn. Bỏ định danh gốc, người tạo, ghi chú và các báo cáo thuộc phạm vi khác.
- Liên kết XLSX đã kiểm có HTTPS và host chính xác `oversea-gops-hk.oss-cn-hongkong.aliyuncs.com`, không có query. Các dạng host, cổng, thông tin đăng nhập và phần mở rộng chưa kiểm sẽ không được cung cấp thành liên kết tải.
- Người kiểm đã dùng SEMS+ để lưu báo cáo tên `SolarOne integration check 2026-11-11`. SolarOne bổ sung đọc danh sách và tải tệp có sẵn. Tạo báo cáo theo lô trong SolarOne, đặt lịch, sửa/xóa báo cáo và báo cáo nhiều trạm còn mở.
- Các thao tác native đã quan sát gồm `POST /report/download`, `POST /report/record` và `GET /report/download/record/{id}` dưới `/sems/sems-report/api`. Chúng chưa được mở trong adapter SolarOne. File kiểm thử tải về nằm trong thư mục tạm của trình duyệt. Lịch sử hãng tiếp tục theo chính sách tải khi cần.

Mã “Sự cố” của danh mục chưa được xác minh. Các mã lọc Ngoại tuyến, Đang chờ và Xây dựng chưa có dòng thật để kiểm kết quả. Trạng thái I–V đã cấu hình, dữ liệu đường quét, thư viện mô-đun, thao tác xác nhận báo động và các vùng ngoài HK vẫn cần bằng chứng bổ sung. Đợt kiểm chỉ thực hiện các yêu cầu đọc. [Hướng dẫn SEMS+ của GoodWe](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-WEB_User-Manual-EN.pdf).
