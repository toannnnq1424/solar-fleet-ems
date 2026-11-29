# Chi tiết và đồ thị báo động GoodWe · 11/11/2026

Đối chiếu hai cảnh báo đã phục hồi trong SEMS+ HK. Danh sách và ngăn chi tiết
khớp nhà máy, thiết bị, giờ xảy ra, giờ phục hồi, nguyên nhân, gợi ý và
trạng thái xác nhận. Ngăn chi tiết dùng `warningId` để đọc và phản hồi
không lặp ID đó. SolarOne dùng trường đã đối chiếu trên trang danh sách,
vì trang này trả lại danh tính hàng cùng dữ liệu cần hiển thị.

| Nguồn | Phạm vi đã kiểm |
|---|---|
| `/web/sems/sems-alarm/api/v2/alarm/page` | `warningid`, `stationId`, `devicesn`, giờ theo lịch hãng, khóa `cause` và `solution`, boolean `confirmed`. |
| `/web/sems/sems-alarm/api/v2/alarm/detail` | Đọc trong UI gốc để đối chiếu hai hàng. SolarOne không gọi thêm đường này. |
| `/web/sems/sems-alarm/api/alarm/point/statistics` | `warningId` và cửa sổ một giờ mỗi phía. Kênh `pAc`, đơn vị kW, các điểm `tp` và `power`. Hai trường hợp đã quan sát có 121 mốc. |

SolarOne cấp mã chọn tạm trong bộ nhớ sau khi kiểm thiết bị và nhà máy.
Adapter giữ tối đa 240 mã trong 10 phút, kiểm lại phạm vi trước và sau lượt
đọc. Mã bản ghi gốc ở backend. Chuỗi đo không được ghi vào kho lịch sử.
`VendorAlarmCurveReader` cho phép adapter khác cung cấp đồ thị nếu có
nguồn tương ứng. Gợi ý hiện bao phủ hai mã GoodWe đã đối chiếu: điện áp lưới
thấp và bảo vệ dòng rò 30 mA. Trạng thái xác nhận được hiển thị khi hãng trả
về boolean.

Chi tiết là ngăn trượt giữ nguyên bố cục danh sách. Đồ thị đọc khi bấm tải,
giữ nguyên giờ hãng và dấu công suất, để hở đoạn thiếu và đánh dấu giờ xảy
ra. Dùng chuột, chạm hoặc phím mũi tên để xem điểm đo. Esc hoặc nút đóng
trả focus về hàng báo động.

Đã kiểm thật hai loại báo động trên kết nối HK, gồm đồ thị dòng rò trong
ngăn mới tại 1.051 px. Kiểm bố cục và tương tác bằng fixture độc lập ở
VI 390 px và EN 1.440 px. Chưa thẩm định bản dịch độc lập. Các mã nguyên
nhân khác, gateway khác và thao tác xác nhận tại hãng cần thêm bằng chứng.
Lần kiểm kết thúc với 0 lệnh, 0 bản ghi thử và 0 mẫu lịch sử.

[Tài liệu SEMS+ Web](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-WEB_User-Manual-EN.pdf).
