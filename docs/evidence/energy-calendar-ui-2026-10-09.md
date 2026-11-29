# Calendar heatmap / lịch sử điện năng — 09/10/2026

## Phạm vi phần mềm

- `energy-calendar.js` là component dùng lại, nhận daily rows từ shared StationReport;
  không gọi hãng riêng, không tạo lịch sử giả, không ghi production data.
- Overview có card Lịch sử điện năng riêng, mở rộng qua shared panel. Hai view cột và
  lịch nhiệt; chọn tháng, bốn chỉ số hiện có (generation/consumption/import/export).
  Bar chart có legend và tooltip theo ngày; heatmap có scale, số thực, mouse/focus/
  click/touch target, phím mũi tên/Esc và nút đóng tooltip.
- Lịch đầy đủ thứ/ngày, năm nhuận, ngày thiếu khác zero. Ngày sau mốc báo cáo chỉ ghi
  chưa có dữ liệu; không kết luận theo đồng hồ máy. Ngày tại mốc báo cáo đánh dấu
  đang báo cáo, không chứng nhận đã đủ ngày. Độ phủ 24h và timezone vẫn chưa xác minh.
- UTC trong calendarModel chỉ để tính lịch Gregorian, không quy đổi source-clock.
  Duplicate bucket ẩn thay vì cộng; `StationReport.daily_energy` kiểm ngày ISO hợp lệ,
  cùng start/end và unique day. Không thay sign/adapter/capability/control gates.
- Tháng/chỉ số/view được giữ trong memory qua overview rerender cho scope hiện tại;
  không lưu customer values vào browser storage. Thay scope reset preference.
- Chọn tháng chỉ lọc bản lịch sử đang có (tối đa31 daily rows theo contract), **không
  backfill hoặc truy vấn tháng khác**. View mở rộng giữ snapshot có nhãn, không tuyên bố
  đã có live refresh cho mọi chart. Pixel/user acceptance vẫn mở.

## Kiểm tra

- `pytest tests/test_station_reports.py tests/test_overview_and_conflicts.py -q`:
  **38 passed, 2 deprecation warnings, 4.27s**. Bao gồm6 cases daily validation mới.
- New browser contracts: leap-day/missing/zero/duplicate/invalid, tooltip keyboard,
  month/metric selection và retention sau refresh, fallback fullscreen/Esc/inert,
  viewport1600/1024/430 không tràn ngang.
- Vòng scoped đầu:42 passed/1failed do test cũ dùng first hit-target cho ngày08;
  lịch đầy tháng đúng phải chọn theo ngày, đã sửa semantic selector. Vòng full đầu:
 116passed/1failed do test cũ đếm11card, đã cập nhật12và kiểm nút phóng to history.
- Không chạy chung toàn ui_tests với backend tests có cùng basename
  `test_goodwe_connection`: collection collision đã gặp; chạy hai process riêng,
  không xóa cache hoặc đổi logic để lách test. Lần lỗi collection không là test đạt.
- Ruff/toàn bộ static JS syntax/package sdist+wheel đạt sau sửa legend/caption.
  Inventory script chỉ đo code, không là verification.
- Vòng cuối sau mọi patch runtime: `pytest ui_tests -q --tb=short` **117 passed,
  213.23s**. Tổng65 static JS syntax đạt; diff check đạt. Không chạy lại full backend,
  không cộng test scoped vào full UI để báo số lớn hơn.

## Quan sát thật và giới hạn

- Đã xem heatmap trên daily rows thật đã nhận, bốn chỉ số tooltip, phóng to; không
  inject fixture vào account/DB thật. Phiên local sau đó báo REAUTHENTICATE và reload
  xác nhận màn login. Chưa QA lại bản dữ liệu mới; người dùng đã được mời đăng nhập
  SolarOne, không hỏi mật khẩu trong chat hoặc yêu cầu nhập lại hãng.
- Sau kiểm process, restart đúng một server read-only port8765: PID15910,
  exec session28865. Không đổi DB/vault/config inverter, không command/seed/push/deploy.
- Phát hiện cần xử lý tiếp nhưng **chưa sửa trong lát cắt lịch**:
  `equipmentPower` và `deviceReportPanel` vẫn có thể hiển thị native AC cũ; receipt
  expiry của station không bao phủ hết các vùng thiết bị. Cần thống nhất provenance/
  deadline qua BE device report và negative tests, không lấy giờ render gia hạn số.
- Source-clock GoodWe/UTC, repeated-source timestamp, snapshot alignment và hướng
  điện thật vẫn chưa được nghiệm thu. Heatmap không mở các điều kiện điều khiển này.

Tài liệu này ghi bằng chứng kỹ thuật, không tạo thêm checkpoint hội thoại theo yêu
cầu mới nhất của người dùng.
