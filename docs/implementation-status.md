# Đánh giá triển khai SolarOne · 28/11/2026

## Theo dõi báo động và báo cáo cùng ngày · 28/11/2026

- Người xử lý có thể đi từ báo động hãng đến bản nháp, rồi đến phiếu đã lưu mà không chọn lại nhà máy hay thiết bị. Người xem có quyền đọc vẫn mở được báo cáo hoạt động cùng ngày. Kho báo cáo giữ kết quả khi lỗi đọc tạm thời và đóng quyền tải cũ khi phiên hoặc phạm vi đổi.
- Báo cáo trạm và biến tần dùng một thanh điều khiển chung. Trạng thái ngày vượt giới hạn và lỗi phân trang xuất hiện tại nơi thao tác. Chi tiết phiếu hiển thị nhà máy, thiết bị và trạng thái cạnh nhau, giữ định dạng nhiều dòng của mô tả. [Bản sửa](vendor-feature-backlog-2026-10-05.md#ui-workspace-08).
- Kiểm catalog VI/EN và thao tác trên Chromium cô lập ở khung 390–1.600 px. Ca kiểm tại 390 px phát hiện và xác nhận bản sửa cho tình trạng báo cáo trạm nằm dưới viewport, khiến lần đọc bản lưu không bắt đầu. So sánh các kỳ dùng lịch hãng còn phân biệt số 0 với ô thiếu dữ liệu. Phiên thật và thẩm định bản dịch độc lập còn mở.

## Tổng quan nhà máy và danh sách dùng chung · 28/11/2026

- Tổng quan đặt sơ đồ và số đo trên cùng một hàng. Lịch sử và phân bổ điện có chung hai mép cột. Với trạm thiếu mẫu công suất cục bộ, thông báo gọn và phân bổ mở rộng hết trang. Màn hình hẹp xếp theo thứ tự sử dụng.
- Tab Thiết bị dùng một mặt thẻ cho nhóm, tìm/lọc và bảng. Chọn biến tần, bộ ghi hoặc công tơ khi nhóm có trong danh mục. Lọc theo trạng thái số đo vẫn dùng chung dữ liệu và giữ lựa chọn theo trạm. Các danh sách Nhà máy, Thiết bị, Báo động, Người dùng, Tài khoản hãng và Kho báo cáo dùng định dạng danh sách chung trong `app.css`.
- Kiểm kiểu dùng chung trên 15 mục điều hướng, bố cục cụ thể tại 1.440/1.100/860/390 px và ngôn ngữ VI/EN. Phiên Codex đã đăng nhập và thẩm định bản dịch độc lập còn mở. [Bằng chứng](evidence/ui-sems-reference-2026-11-28.md#bố-cục-tổng-quan-và-danh-sách-thiết-bị-trong-ảnh-bổ-sung) · [Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-07).

## Độ sáng ở mép thẻ và sơ đồ · 28/11/2026

- **Ảnh gốc.** Đo riêng hai PNG SEMS+ có profile màu nhúng. Mép thẻ sáng dần về cạnh, sân sơ đồ đồng màu, đỏ ở nút đổi chế độ là một mảng đặc. Vòng lưới có màu tập trung ở sát viền. [Vùng lấy mẫu và số đo](evidence/ui-sems-reference-2026-11-28.md#độ-sáng-ở-mép-và-chiều-sâu-của-bề-mặt).
- **SolarOne.** Thẻ vận hành và vùng số liệu thêm viền sáng mềm và bóng nông. Menu nổi dùng lớp sâu hơn. Sơ đồ dùng vòng sáng cục bộ khi số đo đủ điều kiện hiển thị chuyển động. Số 0 hiển thị với vòng xám, bản cũ và dữ liệu rỗng mất quầng màu. Theme sáng duy trì nền trắng và than.
- **Kiểm chứng.** Đọc ảnh sau render ở 1.440 và 390 px, rà điều khiển ở 15 mục trên hai theme, đối chiếu 120 tệp tĩnh qua HTTP cục bộ và wheel. Lượt mở trong Codex báo thiếu truy cập trình duyệt cục bộ. Duyệt màu bằng dữ liệu thật còn mở. [Vendor Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-06).

## Vùng bao và màu đỏ · 28/11/2026

- **Theme và bố cục.** Đầu trang nhà máy gom tên và tab trên một nền xám gần đen trong theme tối. Vùng vẽ liền với nền thẻ sơ đồ. Số liệu chia bằng đường phân cách. Menu nổi có mặt phẳng riêng. Dấu chọn đỏ rõ hơn và link phụ trung tính. Hai lựa chọn phạm vi Báo động cùng hàng tại 390 px. Theme sáng dùng trắng, xám nhẹ và than. [Màu trước, ảnh tham chiếu và bản sửa](evidence/ui-sems-reference-2026-11-28.md#đo-lại-màu-sau-phản-hồi-về-vùng-bao-và-màu-đỏ).
- **Kiểm trên Chromium cô lập.** 15 mục sidebar ở hai theme, 966 lượt kiểm điều khiển đang bật theo màu CSS. Nút đọc đạt 5,36:1 ở trạng thái nghỉ và 4,81:1 khi rê chuột. Kiểm màu, bàn phím, các bố cục liên quan và bản đóng gói. Catalog nạp 380 cặp nhãn và 78 cặp lỗi VI/EN, kiểm đủ khóa, chuỗi và tham số. Việc duyệt bằng phiên Codex đã đăng nhập và thẩm định bản dịch độc lập còn mở. [Vendor Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-05).

## Mở nhà máy, giám sát thiết bị và tra báo động · 28/11/2026

- **Hành trình.** Từ Tổng quan, bấm một lần để mở thiết bị hoặc báo động của trạm. Enter mở kết quả tìm kiếm duy nhất. Quay lại phục hồi đúng trạm, nguồn điều hướng và bộ lọc. Biểu đồ nhà máy và cửa sổ thiết bị mở thẳng báo cáo đúng đối tượng. Báo động thiết bị vào trực tiếp trình đọc chung.
- **Bố cục.** Nút Thêm ở đầu màn nhà máy, bốn tab chính trên một hàng tại khung 390 px đã kiểm. Sơ đồ ưu tiên trên điện thoại và có cột chính ở desktop. Chi tiết thiết bị giảm một tiêu đề và chuyển thông tin nguồn xuống sau vùng giám sát. Báo động gom khoảng nhanh, trạng thái, tùy chọn ngày và thao tác đọc theo thứ tự sử dụng. Hai theme dùng chung bố cục.
- **Độ tương phản.** Trường nhập và nút lọc dùng nền lì, viền và dấu lấy nét bàn phím. Theme sáng giữ trắng và than. Theme tối dùng xám than, đỏ trầm cho nút chính và dấu chọn. Nhãn hãng dùng xám trung tính. Phân bổ điện dùng mảng màu nhẹ và nét biểu đồ đơn sắc theo từng nguồn. Bảng điện năng giữ ngày khi cuộn ngang, giảm chiều cao dòng và căn phải số đo.
- **Đối chiếu ảnh.** Đo cả bảy ảnh SEMS+ và SolarOne người dùng gửi, áp dụng phân tầng màu và vị trí các cụm thao tác theo kết quả. Vùng vẽ ở y = 421 thay cho 505 trong viewport fixture 1.440 px. Báo động bỏ nền lồng, đặt bộ lọc và nút đọc cạnh nhau trên màn rộng. Màn Bảo trì pin cho chi tiết dùng toàn bộ bề ngang. [Bảng số đo, phương pháp và giới hạn](evidence/ui-sems-reference-2026-11-28.md).
- **Bằng chứng.** Kiểm 144 lượt trường trên 15 mục sidebar ở hai theme. Tương phản ở các trường và nút lọc được chọn đạt từ 4,5:1 cho chữ và 3:1 cho viền trong hồi quy. Đạt 70 ca giao diện về theme, điện năng và Điều khiển, 32 ca báo động và 27 ca Node. Kiểm VI/EN và ảnh ở 390, 860 và 1.440 px. Catalog 380 cặp nhãn và 78 cặp lỗi đủ bản dịch, không thấy khóa trùng, chuỗi rỗng hay lệch tham số. IAB vẫn báo phiên chat chưa được truy cập trình duyệt cục bộ. Việc phê duyệt bản dịch độc lập còn mở. [Vendor Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-04).

<a id="ui-workspace-04-next"></a>
### Gợi ý lộ trình tiếp theo

1. Kiểm trực tiếp bằng phiên đã đăng nhập trên GoodWe, SVE và Deye. Đối chiếu một báo động, một bản ghi lịch sử và một kỳ báo cáo theo trạm, thiết bị và vai trò.
2. Đối chiếu mẫu SVE tại công tơ và biến tần cùng mốc để xác nhận chiều dòng. Tìm hợp đồng tải Excel nguyên bản. Với GoodWe, xác minh thêm dữ liệu logger và bank pin theo model, firmware và đơn vị.
3. Dùng cùng bố cục chọn đối tượng, thao tác và kết quả để rà các luồng ít dùng, ưu tiên Bảo trì, lịch và phân quyền. Kiểm quyền theo trạm và bằng chứng đọc lại trước nghiệm thu thiết bị thực.

## Giao diện sáng/tối và dữ liệu hãng · 28/11/2026

- Bản sáng dùng nền trắng, chữ đen và nút màu than. Bản tối dùng đen/graphite và đỏ. Tổng quan đặt sơ đồ gần số đo hiện tại, thêm dạng danh sách gọn. Nhà máy và Thiết bị gom bộ lọc. Lịch mở một bản nháp được chọn, bao gồm xem phiên bản, lịch hôm nay và biên dịch đúng bản. Báo cáo, Cảnh báo, Bảo trì và Tài khoản hãng áp dụng cùng bố cục. Đối chiếu cách nhóm thông tin từ ảnh SEMS+ đã được cung cấp.
- Đã bổ sung quan hệ collector Deye theo ID hãng trong cùng trạm và sửa lỗi bỏ mất sản lượng PV cấp ngày trong báo cáo nhiều biến tần SVE. Dữ liệu thật sau khởi động ghi nhận Deye 9 trạm, 26 thiết bị, 13 thiết bị có phản hồi ở lượt đọc. SEMS+ 5/5 trong lô gần nhất, SVE 1/1. Nhật ký 0 lệnh. Quan hệ Deye chỉ có ca xác nhận qua fixture, chưa có liên kết đủ điều kiện quan sát được ở lượt khám phá thật.
- Kiểm tra cục bộ dùng dữ liệu fixture cho các vai trò, bố cục, tổ hợp VI/EN và thao tác bàn phím. Bản wheel/sdist và tài nguyên HTTP đã đối chiếu. Công cụ Codex báo `Local browser access is unavailable for this chat`. Bản dịch chưa qua người thẩm định độc lập. [Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-03).

### Việc còn mở sau UI-WORKSPACE-03

1. Lấy mẫu SVE tại công tơ và biến tần cùng thời điểm để xác nhận chiều nhập/xuất, xin hợp đồng tải Excel theo thiết bị và tháng.
2. Kiểm SEC3000C theo đúng cấu hình điểm đọc và firmware; xác nhận định danh, đơn vị, chiều công suất và giờ đo của từng bank pin.
3. Xác minh quyền theo trạm và hoàn tất nghiệm thu vật lý cho thao tác điều khiển.

## Tổ chức lại giao diện SolarOne · 28/11/2026

- **Thiết kế.** Khung điều hướng và trang đăng nhập dùng một bộ quy tắc chung. Đợt này thay thứ tự nội dung, bộ lọc, kết quả và thao tác trên các luồng chính, từ Tổng quan qua Nhà máy, Thiết bị, Dữ liệu, Điều khiển, Lịch, Cảnh báo, Bảo trì, Báo cáo và Cài đặt. Nhận diện SolarOne dùng cách tổ chức giám sát của SEMS+ làm tham chiếu.
- **Kiểm thật.** Đã mở bản sửa bằng phiên quản trị trong Codex. Tổng quan GoodWe hiển thị 10/10 phản hồi và 7/10 có số đo. SVE hiển thị 1/1 và nguồn cấp biến tần. Deye mở đúng danh sách thiết bị theo trạm. Đã kiểm tìm nhanh, trạng thái phạm vi, báo cáo trạm, trung tâm báo cáo và mở bảng báo động hãng. Khung rộng mặc định và SVE ở 430 px đã xem trực tiếp. Nhật ký 0 lệnh.
- **Kiểm thử.** Đạt 230 ca UI phân biệt qua các lượt chạy cô lập, gồm các ca kiểm toàn bộ mục điều hướng chính. Đạt 27 ca Node, Ruff, kiểm liên kết mô-đun, wheel và sdist. Đối chiếu 120 tệp tĩnh giữa mã nguồn, wheel và HTTP cục bộ. Catalog 380 nhãn và 78 lỗi đủ cặp VI/EN, không phát hiện khóa trùng, chuỗi rỗng hoặc lệch tham số định dạng. Trình duyệt đã kiểm riêng bố cục và thao tác ở hai ngôn ngữ. Thẩm định bản dịch độc lập còn mở. [Vendor Backlog](vendor-feature-backlog-2026-10-05.md#ui-workspace-02).

### Lộ trình sau đợt UI-WORKSPACE-02

1. Kiểm trực tiếp các màn ít dùng theo vai trò Viewer và Operator, ưu tiên danh sách dài, in và xuất tệp, bàn phím và giao diện tối.
2. Đối chiếu API và số đo nguồn cho logger, bank pin GoodWe và collector Deye. Kiểm chiều công tơ và luồng Excel nguyên bản SVE theo tài liệu hoặc phản hồi hãng.
3. Xác minh quyền điều khiển theo từng trạm và model, chuẩn bị bằng chứng đọc lại và nghiệm thu vật lý.

## Khôi phục Deye và gọn luồng nhà máy · 28/11/2026

- **Deye.** Đã xác thực và đồng bộ lại bằng kết nối API EMEA/APAC đã lưu. 9 nhà máy, 13/13 biến tần có số đo và 13 collector có trong danh mục. Kiểm mẫu nhận 48 thông số lúc 16:22 theo giờ Việt Nam. Chẩn đoán phân biệt kết nối thành công và mẫu có số liệu. Hợp đồng và hồi quy của luồng ứng dụng quản trị đã kiểm cô lập. [Hợp đồng Deye](https://eu1-developer.deyecloud.com/v2/api-docs).
- **UI thật trong Codex.** Đã đăng nhập quản trị. Tổng quan, Thiết bị và Báo động dùng một đầu trang có tiêu đề nhà máy, nút quay lại và nút lấy số liệu. Bảng có lọc loại và trạng thái số đo. Báo động cấp nhà máy không lặp bộ chọn trạm. Đã kiểm lịch sử GoodWe và cảnh báo hiện hành SVE. Thêm tài liệu SEC3000C theo model và kiểm API trên logger thật. Tìm SEC3000C trả đúng 1/10 thiết bị ở trạm.
- **Kiểm chứng.** Đã qua Ruff, 27 ca Node, kiểm catalog 380 cặp nhãn và 78 cặp lỗi VI/EN, cùng 113 tài nguyên khớp giữa nguồn, wheel và máy chủ. Hai agent đã tiếp tục sau khi khôi phục và hoàn thành nhánh hồi quy độc lập. Chưa thẩm định bản dịch độc lập. Deye chạy cùng GoodWe và SVE trong một controller. Nhật ký có 0 lệnh.

### Gợi ý lộ trình tiếp theo

1. Đối chiếu điểm đo và mẫu trả về theo đúng model cho collector Deye, logger GoodWe và hai bank pin GoodWe.
2. So sánh thêm trạm có công tơ SVE và xác nhận luồng XLSX nguyên bản theo hợp đồng hãng.
3. Chốt quyền theo trạm, cấu hình đọc lại và biên bản nghiệm thu trước khi thử thao tác vật lý. [Vendor Backlog](vendor-feature-backlog-2026-10-05.md#ui-plant-scope-01).

## Độ phủ đồng bộ SEMS+ và giao diện giám sát · 28/11/2026

- **Dữ liệu thật.** SolarOne khởi động lúc 15:42 theo giờ Việt Nam, đang bật chế độ thao tác theo quyền. Xác thực `ui-admin` qua API bình thường. Sau hai lượt, SEMS+ phản hồi 10/10 và có 7/10 thiết bị với số đo. Lượt gần nhất 15:43:28 phản hồi 5/5. SVE có phản hồi và số đo 1/1 lúc 15:43:08. Trạng thái cấp nhà máy khớp giữa API Tổng quan và danh mục. Nhật ký có 0 lệnh.
- **Giao diện và đồng bộ.** Tổng quan nhà máy có hàng độ phủ và đường mở thiết bị. Danh mục, màn đo thiết bị, tài khoản hãng và cấu hình thu thập dùng cùng dữ liệu trạng thái. Chính sách thu thập hiển thị cấu hình cùng giới hạn thực tế. Bố cục khung hẹp đổi bảng sang từng bản ghi có nhãn. Dòng năng lượng, biểu đồ, thiết bị và cảnh báo đứng trước nhóm vận hành phụ có thể mở bằng bàn phím.
- **Kiểm chứng.** 184 ca backend, 50 ca UI cô lập và 27 ca Node đạt. Bốn ca liên quan đến bảng co giãn và biểu đồ chạy lại sau chỉnh cuối đều đạt. Ruff, cú pháp JavaScript và bản đóng gói đạt. Có 113 tài nguyên khớp giữa cây nguồn, wheel và HTTP thật. Đã kiểm bố cục và thao tác VI/EN tại 390–1.600 px. Catalog có 380 cặp nhãn và 78 cặp lỗi, đã kiểm khóa trùng, chuỗi rỗng và tham số định dạng. Công cụ báo `Local browser access is unavailable for this chat` khi truy cập tab thật. Thẩm định bản dịch độc lập còn mở.

### Gợi ý lộ trình tiếp theo

1. Đối chiếu đúng model của hai bank pin và logger với hợp đồng đọc của GoodWe, sau đó thử endpoint đủ bằng chứng bằng tài khoản đã cấp phạm vi.
2. Dùng lại tab tích hợp khi Codex cấp truy cập để xác minh đăng nhập, lượt cập nhật màn hình và trình bày số liệu thật ở cả hai ngôn ngữ.
3. Tiếp tục nghiệm thu các tính năng điều khiển theo từng model và quyền hãng. [Backlog GW-COLLECTION-01](vendor-feature-backlog-2026-10-05.md#gw-collection-01).

## Khôi phục quản trị và bật điều khiển cục bộ · 28/11/2026

- Đặt lại mật khẩu của `ui-admin` lúc 15:19:52 theo giờ Việt Nam qua CLI dưới khóa controller. Mật khẩu mới lưu trong macOS Keychain, mục `SolarOne local admin (127.0.0.1:8765)`, tài khoản `ui-admin`. Bản ghi kiểm toán xác nhận đổi mật khẩu, CLI thu hồi phiên cũ của tài khoản.
- SolarOne cục bộ ở cổng 8765 chạy một controller với `SOLAR_WRITES_ENABLED=true`. Đã xác minh luồng đăng nhập thật, vai trò Administrator, cờ điều khiển và đọc danh sách kết nối qua API. Đã đóng phiên API dùng để kiểm. Công cụ trình duyệt tích hợp báo `Local browser access is unavailable for this chat`.
- Đã kiểm thiết bị thực tế trong kho, GoodWe và SVE đều báo `UNKNOWN` cho các khả năng điều khiển. Lệnh vật lý cần vai trò điều khiển phù hợp, khả năng đã nghiệm thu và các kiểm tra của Command Engine. Nhật ký lệnh có 0 bản ghi.
- Sau khi khởi động lại, GoodWe SEMS+ nhận 5/10 thiết bị theo lô lúc 15:22:35, SVE nhận 1/1 lúc 15:22:41, giờ Việt Nam. Cả hai kết nối đang bật.
- Khởi động lại phiên cục bộ ở chế độ thao tác bằng cách đặt `SOLAR_WRITES_ENABLED=true` khi chạy lệnh `serve` hiện có. Bước tiếp theo trong backlog là kiểm báo cáo qua giao diện và cấu hình kết nối Deye khi có thông tin truy cập được cấp cho SolarOne.

## Giữ kết quả khi lỗi đọc và khôi phục đăng nhập · 28/11/2026

- So sánh trạm giữ số liệu lần đọc trước khi gặp lỗi mạng hoặc máy chủ, gắn trạng thái tại đúng nhà máy và chờ đọc lại trước khi xuất tệp. Thu hồi quyền hoặc đổi nguồn làm gỡ dữ liệu khỏi bảng. Lịch báo cáo hiện riêng nhà máy thiếu hoàn toàn và nhà máy còn thiếu ngày sản lượng. Lượt đọc trực tiếp chỉ thay các ngày hãng trả về.
- CSV, Excel và ZIP báo cáo nhiều biến tần kiểm lại quyền và định danh liên kết qua controller. Kiểm tra dùng dữ liệu cục bộ. Lỗi tạm thời giữ kết quả để thử tải lại. Đổi phạm vi hoặc mất quyền dừng xuất bản hiện tại.
- Thêm CLI `reset-password` cho tài khoản cục bộ đang bật. Lệnh nhập ẩn tại Terminal, thay bản băm và thu hồi phiên của đúng tài khoản trong cùng giao dịch. Form đăng nhập có tên trường và thuộc tính tự điền ổn định. Trình duyệt tích hợp trước đó hiện form trống. Chưa xác định vì sao thông tin tự điền cũ không xuất hiện.
- Đạt 283 ca backend báo cáo, 74 ca backend bảo mật và CLI, 42 ca UI cô lập, 27 ca Node, Ruff, kiểm module JS và wheel/sdist. Kiểm thao tác VI/EN ở 390–1.440 px. Chưa thẩm định bản dịch độc lập. Sau khi khởi động lại ở cổng 8765, SEMS+ đọc 5/10 thiết bị theo lô lúc 15:12:52 và SVE 1/1 lúc 15:12:19, giờ Việt Nam. Có 0 lệnh. Đổi mật khẩu thật và kiểm báo cáo trên phiên quản trị đang chờ chủ tài khoản nhập mật khẩu mới ở Terminal.

## Đọc đúng kỳ báo cáo đã khép · 28/11/2026

- **Lịch báo cáo → Mở kỳ → Độ phủ số liệu.** Khi bản nhận hiện tại thiếu ngày trong kỳ, quản trị viên có thể bấm **Đọc kỳ từ hãng** ngay tại nhà máy đó. Bảng giữ nguyên kỳ và số liệu các nhà máy khác. GoodWe SEMS+ HK dùng thống kê từng ngày. SVE dùng dữ liệu theo tháng của đúng các biến tần thuộc nhà máy. Tuần vắt qua hai tháng đọc đúng hai tháng và giữ ngày thuộc kỳ. Điện năng bằng 0 giữ nguyên. Ô không có số đo để trống.
- **Phạm vi và xuất tệp.** Lượt đọc chỉ thực hiện khi người dùng bấm, tối đa 31 ngày đã khép trong 62 ngày gần nhất theo múi giờ nguồn. SolarOne kiểm lại quyền, cấu hình và liên kết trước và sau lượt đọc. Tải CSV, Excel và ZIP của bảng so sánh xác minh lại nguồn và quyền tại thời điểm xuất. Dữ liệu kỳ được dùng trong màn đang mở, không bật lưu lịch sử nền. [Nguồn và phạm vi](vendor-source-audit.md#closed-station-energy-periods--28-november-2026).
- **Kiểm chứng.** Đạt 235 ca backend qua hai bộ khoanh vùng, 32 ca giao diện, 27 ca Node, Ruff, kiểm cú pháp/liên kết module và build wheel/sdist. Kiểm luồng VI/EN ở 390 và 1.440 px, 380 nhãn và 78 thông báo trong catalog. Thẩm định bản dịch độc lập còn mở. Bản mới chạy cục bộ ở 8765 với điều khiển tắt. GoodWe SEMS+ nhận 5/10 thiết bị theo lô lúc 13:24:32 và SVE nhận 1/1 lúc 13:25:22 giờ Việt Nam sau khởi động. Có 0 lệnh trong cơ sở dữ liệu. Màn báo cáo bằng dữ liệu thật còn chờ phiên đăng nhập SolarOne. Chrome xác nhận ticket SOLARMAN #35251 vẫn ở trạng thái New và có thư bổ sung đã gửi.

## Đồng bộ theo tài khoản và lịch sử EMS đã hiệu chỉnh · 28/11/2026

- **Kết nối hãng.** Menu tài khoản và bước sau kiểm tra kết nối dùng cùng luồng đồng bộ theo đúng mã tài khoản đã chọn. Hộp xác nhận hiện tên tài khoản, hãng và kết quả nếu chưa đến lượt đọc hoặc đọc lỗi. Bộ thu thập vẫn áp dụng chu kỳ và ngân sách của tài khoản. Lối Làm mới toàn bộ trong khung ứng dụng vẫn dùng cho thao tác cấp đội trạm.
- **EMS.** Lịch tham khảo lấy số đo trong kho lịch sử theo thiết bị, nhà máy, binding, nguồn và giờ đo. Sau khi hợp nhất bản chiếu với lịch sử, bản quan sát mới nhất quyết định chất lượng của mốc. Hiệu chỉnh thành không hợp lệ loại số cũ khỏi phép tính. Kho lịch sử vẫn cung cấp dữ liệu sau khi bảng bản chiếu bỏ các mốc đã lưu. Chế độ đọc hãng theo nhu cầu giữ chính sách hiện tại.
- **SOLARMAN.** Đã gửi Help Center Reply trong ticket **#35251** qua Chrome. Thư xin gói OpenAPI miễn phí với vai trò nhà phát triển và nhà phân phối, gồm giám sát và thử điều khiển một thiết bị được phép. Hãng chưa cấp khóa. [Chi tiết hồ sơ và bước chờ](solarman-developer-setup-vi.md).

## Đọc lại cấu hình Deye và thời hạn lệnh · 28/11/2026

- **Deye.** SolarOne tiếp tục hiển thị cấu hình hãng trả về. Cấu hình ghép từ hệ thống, pin, TOU và phản hồi đọc theo mã yêu cầu mang trạng thái chưa xác minh độ mới. Tài liệu hãng mô tả các trường trả về tùy chọn và mã yêu cầu, chưa xác định giờ thiết bị đọc từng trường. Giờ nhận của controller không được dùng thay giờ đọc. [Đối chiếu tài liệu hãng](vendor-source-audit.md#deye_api_001).
- **Command Engine.** Một thời hạn bao trùm lượt đọc trước khi gửi, gửi lệnh, chờ kết quả và đọc lại. Hết hạn trước khi gửi kết thúc với trạng thái thất bại và không cách ly thiết bị. Nếu đã gửi mà chưa xác định kết quả, thiết bị vẫn cần đối chiếu. Hồi quy có cả adapter trả về sau khi bắt tín hiệu hủy.
- **EMS.** Khi dùng chế độ đọc hãng theo nhu cầu, màn tính lịch nêu lý do lịch sử cục bộ không có sẵn trước khi yêu cầu người dùng tìm số đo SOC hoặc nhập thông số pin. Cấu hình lưu giữ hiện tại được duy trì.
- **Kiểm thử.** Lượt khoanh vùng EMS, dữ liệu, bộ đọc và kết nối đạt 239 ca. Lượt Command Engine và transport sau thay đổi thời hạn đạt 541 ca, có phần trùng với lượt trước. Đạt 53 ca giao diện qua hai bộ kiểm cô lập, gồm chế độ sơ đồ dòng điện và cấu hình chu kỳ thu thập. Đạt 27 ca Node, Ruff, cú pháp/liên kết module JavaScript, wheel và sdist. Bản VI/EN đã kiểm 380 nhãn, 75 thông báo, khóa trùng, chuỗi rỗng, biến định dạng và một số luồng ở 390–1.440 px. Chưa thẩm định bản dịch độc lập. Toàn bộ backend đạt 5.576 ca trên macOS. Có 13 cảnh báo deprecation từ Starlette/TestClient. Chưa có kết quả CI Windows/Linux cho bản này.
- **Vận hành.** Bản mới đang chạy tại cổng 8765 với quyền điều khiển thiết bị tắt. Chrome mở được form đăng nhập SolarOne, chưa có phiên quản trị. Ticket SOLARMAN #35251 hiện phần bổ sung đã gửi và trạng thái New trong lượt kiểm Chrome. Sau khi nạp bản mới, lượt đọc tự động GoodWe lúc 11:07:45 nhận 5/10 thiết bị theo lô. SVE lúc 11:08:07 nhận 1/1 thiết bị, có bảy nhóm đo biến tần và sáu chỉ số điện năng ngày. Cơ sở dữ liệu có 0 lệnh. Chưa đối chiếu các màn sau đăng nhập.

## Giữ kết nối đang dùng khi thêm hãng · 28/11/2026

Lượt liên kết đầu của Deye và SEMS+ dùng adapter xác thực tạm thời. Trong lúc chờ hãng trả lời, bộ thu thập tiếp tục đọc các tài khoản đã có. Khi hai yêu cầu cùng liên kết một tài khoản, giao dịch lưu kiểm tra trùng lần cuối. Khi thay khóa Deye, phạm vi tạm dừng là tài khoản Deye dùng khóa quản lý của đúng vùng. Ngân sách lượt gọi tách theo hãng. Các tài khoản trong cùng hãng vẫn chia sẻ giới hạn hãng và giới hạn theo thiết bị.

Ca tích hợp bắt đầu với SEMS+ và SVE đã liên kết qua API SolarOne, rồi xác minh cả hai vẫn đồng bộ khi Deye đang xác thực. Các tình huống gồm Deye thành công, từ chối đăng nhập và lỗi lúc thu thập. Kiểm cả định danh tài khoản, thông tin xác thực, adapter đang chạy và số đo trong màn thiết bị bằng dữ liệu cô lập. Hai ca riêng thử gửi đồng thời yêu cầu liên kết đầu vào cùng một tài khoản Deye hoặc SEMS+.

Bộ kiểm lại Deye, SEMS+, giới hạn API theo hãng và topology pin đạt 44 ca. Ca giao diện ở 430 px xác nhận có thể mở thao tác tài khoản trực tiếp. Hai ca VI/EN kiểm thông báo và kết quả phân bổ theo sơ đồ pin. Máy chủ cục bộ đã nạp bản mới với quyền điều khiển tắt.

Cổng SolarOne cục bộ đã khởi động lại với quyền điều khiển thiết bị tắt. Bản ghi ngày 28/11 xác nhận GoodWe nhận 5 trong 10 thiết bị theo lô lúc 10:32:03 và SVE nhận 1 thiết bị lúc 10:32:09. Hai kết nối đang bật. Màn đăng nhập cần tài khoản quản trị thật trước khi cấu hình khóa Deye và kiểm đồng bộ sau khi thêm Deye.

## Giới hạn tính cân bằng cho nhiều biến tần · 28/11/2026

Khi có nhiều biến tần đủ dữ liệu, API cần các cạnh DC khai báo từ mỗi biến tần tới đúng một bộ pin riêng cùng nhà máy. Sơ đồ thiếu liên kết, có liên kết chéo nhà máy hoặc có pin chung dừng phép tính. Kết quả ghi rõ nguồn là sơ đồ khai báo. Phần tính công suất ở công tơ dùng chung và nghiệm thu sơ đồ thực vẫn còn mở.

## Kiểm toán EMS, Local Agent và cấp quyền Deye · 28/11/2026

| Phạm vi audit | Thay đổi và giới hạn |
|---|---|
| P0-01 đến P1-04 | Giới hạn kW từ dung lượng còn trống hoặc có thể xả, hiệu suất và thời lượng. Phân bổ lại công suất dư khi một biến tần chạm trần. Mô phỏng EVN bảo toàn năng lượng và sinh các khoảng TOU từ dispatch thực, theo giờ nhà máy. Lịch là tham khảo theo quy tắc. Nhóm Hành chính dùng cấp điện áp và bảng giá tương ứng, API từ chối tổ hợp ngoài danh mục. |
| P0-05 đến P1-07, P1-13 và P1-14 | EMS nhận `pv_w`, `load_w`, `soc_pct` và tên cũ tương thích. Đọc theo thiết bị, liên kết, nguồn và chất lượng. Ghép PV và tải theo cùng giờ đo, tính trung bình từng giờ trước khi gộp các ngày để tránh lệch do tần suất lấy mẫu. Cần đủ 24 giờ đại diện có cặp số đo. Mô phỏng EVN dùng thông số pin đã khai báo khi có. Hệ số chi phí hao mòn và những thông số kỹ thuật suy từ giả định còn cần dữ liệu xác minh. |
| P0-08 đến P1-12 | Giữ định danh Cloud khi thêm cấu hình Local. Đổi endpoint thay poller và kiểm phiên bản trước khi nhận mẫu mới. Local daemon có collector theo nhà máy. Bản đo local chưa xác minh mô hình ghi `UNVERIFIED`. Modbus và SOLARMAN tách yêu cầu FC03/FC04 theo loại register và đối chiếu phản hồi. |
| P1-15 và Command Engine | Tổng hợp Deye MQTT yêu cầu danh sách đầu vào. Đã chạy kiểm hồi quy đường đọc cấu hình, bằng chứng từng trường và readback trên mã hiện có. Adapter còn dùng bằng chứng timestamp cho cả cấu hình cần đối chiếu thêm. |

Màn Lập lịch tham khảo hiển thị khoảng thời gian, hướng và công suất từ mô phỏng. Đã kiểm luồng ở 390 và 1.440 px bằng dữ liệu cô lập. Catalog có đủ 380 nhãn và 73 thông báo VI/EN, kiểm khóa trùng, chuỗi rỗng và biến định dạng. Chưa thẩm định bản dịch độc lập.

Đạt lượt hồi quy 196 ca cho EMS, Local, Modbus, SOLARMAN và Deye MQTT. Sau các chỉnh tiếp theo, 63 ca EMS và 54 ca Local đạt trong lượt kiểm riêng. Đạt 71 ca đọc cấu hình và readback, 16 ca Playwright và 27 ca Node. Ruff, kiểm cú pháp JavaScript, kiểm diff và build wheel/sdist đạt. Các lượt kiểm dùng dữ liệu cô lập, gồm 2.400 bước dispatch với thông số pin tạo từ seed cố định. Máy chủ thật chưa nạp bản này.

Đối chiếu mã hàm và định dạng phản hồi theo tài liệu Modbus. Xác minh đường đọc Input/Holding của SOLARMAN trên fixture giao thức. [Đặc tả Modbus](https://www.modbus.org/docs/Modbus_Application_Protocol_V1_1b3.pdf) · [Tài liệu pysolarmanv5](https://pysolarmanv5.readthedocs.io/en/stable/api_reference.html).

Chủ tài khoản tạo ứng dụng Deye EMEA/APAC. Cổng hiển thị **Station Monitoring**, **Device Monitoring** và **Comission Control**. Phạm vi theo thiết bị, kết quả cuối theo mã lệnh và đọc lại sau khôi phục vẫn cần xác minh. Gmail đã ghi nhận thư cập nhật Deye và thư xin quyền giám sát, điều khiển tới chín hãng còn lại. [Đăng ký và cấu hình ứng dụng Deye](deye-developer-setup-vi.md) · [Giờ gửi và hồ sơ từng hãng](vendor-api-access-guide-vi.md#tình-trạng-liên-hệ-ngày-28112026).

### Lộ trình sau đợt kiểm toán

1. Xác minh định danh pin và công tơ dùng chung để hợp nhất các biến tần độc lập. Mô phỏng EVN hiện dùng một ranh giới đo và cần người dùng chọn đúng thiết bị khi có nhiều đầu vào. Cân bằng nhiều biến tần dùng sơ đồ DC khai báo và giả định hiệu suất 100% tại API.
2. Dùng lịch sử có phiên bản, giữ dấu vết hiệu chỉnh và đối chiếu phạm vi nguồn giữa EMS, Tổng quan và Báo cáo. Tiếp tục kiểm cửa sổ lưu giữ và độ phủ ở nhiều chu kỳ lấy mẫu.
3. Đối chiếu model và firmware thực cho phần Local. Hoàn thiện bằng chứng mới đến từng trường cấu hình ở các adapter còn lại, sau đó chạy CI Windows/Linux và nghiệm thu đọc, thử và khôi phục trên thiết bị được ủy quyền.

## Thử lại báo cáo theo nhà máy · 27/11/2026

Báo cáo trạm phân biệt lỗi tải với lượt tải thành công chưa có báo cáo. Phần Độ phủ hiển thị nút Thử lại tại từng nhà máy bị ảnh hưởng. Khi thử lại, bảng giữ kỳ và kết quả các nhà máy đã đọc, rồi cập nhật nhà máy vừa thử. Quyền xem bị thu hồi tiếp tục loại dữ liệu của nhà máy khỏi bảng và tệp xuất.

Đạt 29 ca UI, 51 ca API và 27 ca Node. Hai ca VI/EN kiểm ở 390 và 1.024 px, giữ đúng khoảng ngày cuối khác nhau giữa hai nhà máy trong lúc thử lại và chỉ đọc nhà máy được chọn. Catalog có 380 nhãn và 69 thông báo đủ cặp VI/EN. Chưa thẩm định bản dịch độc lập. Tài nguyên cập nhật khớp giữa mã nguồn, wheel và máy chủ.

Codex đã mở được SolarOne ở màn đăng nhập. Bản ghi thu thập xác nhận GoodWe lúc 12:21 và SVE lúc 12:18 giờ Việt Nam. Chưa kiểm trực tiếp kết quả báo cáo sau đăng nhập và chưa đối chiếu Excel gốc SVE.

## Mở lại kỳ báo cáo và tải Excel theo nhà máy · 27/11/2026

- Lịch báo cáo và thông báo mở cùng một đường dẫn, giữ mã lịch và ngày bắt đầu kỳ. Khi tải lại, SolarOne kiểm quyền xem, lịch và kỳ. Đường dẫn sang kỳ đã đổi hiển thị cách quay về lịch hiện hành.
- Có thể ghi nhận đã xem ngay trong trang kỳ báo cáo sau khi tải kết quả. Thao tác dùng kiểm tra quyền, kỳ và phiên bản lịch hiện có. Trạng thái cập nhật trên màn đang xem và trong danh sách lịch.
- So sánh báo cáo trạm có Excel với một sheet cho mỗi nhà máy có số liệu. Tệp giữ tên, hãng, mã nhà máy, hai đầu kỳ, số ngày có số liệu và các cột ngày. Tháng hoặc tuần khép theo lịch vẫn hiện chú thích nếu ngày cuối theo báo cáo hãng có thể chưa đủ. Các tệp từ trang kỳ báo cáo kiểm lại phạm vi và phiên bản lịch trước khi tải.

Đạt 100 ca API, 27 ca UI và 27 ca Node. Kiểm riêng đường dẫn đã tải lại, kỳ cũ, ô 0 và ô trống trong Excel, bố cục VI/EN và trạng thái sau ghi nhận. Chưa thẩm định bản dịch độc lập. Máy chủ 8765 đã nạp bản mới ở chế độ chỉ đọc. Trình duyệt tích hợp vẫn trả `Local browser access is unavailable for this chat`, nên đối chiếu giao diện và tệp gốc sau đăng nhập còn mở.

## So sánh năm theo biến tần và mở báo cáo từ biểu đồ · 27/11/2026

- **Báo cáo biến tần → Báo cáo thống kê → So sánh thống kê.** SolarOne kiểm kỳ hỗ trợ trong danh mục của từng biến tần trước khi đọc số liệu. Khi cùng hỗ trợ kỳ năm, có thể chọn năm hiện tại hoặc năm trước và xem các tháng theo múi giờ nhà máy. Tổng chỉ hiện khi đủ số mốc của dải báo cáo. Tháng thiếu để trống và tháng cuối của kỳ đang báo cáo có thể chưa đủ.
- **Tổng quan và Dữ liệu → Mở báo cáo biến tần.** Báo cáo giữ thiết bị, ngày và nhóm số đo đang chọn. Lượt tải vẫn do người dùng khởi tạo. Excel và CSV dùng các mốc của cùng dải báo cáo tại nguồn. Excel giữ phạm vi trên từng sheet.
- **Kiểm kết nối đang chạy.** Bản ghi thu thập lúc kiểm tra xác nhận GoodWe đọc thành công lúc 09:23:28 và SVE lúc 09:21:06 theo giờ Việt Nam ngày 27/11. Cơ sở dữ liệu có 0 lệnh. Trình duyệt tích hợp trả lỗi `Local browser access is unavailable for this chat`. Lượt kiểm giao diện thật và đối chiếu Excel với tệp gốc vẫn còn mở.

Đạt 42 ca UI cô lập, 147 ca API và adapter, 27 ca Node. Kiểm dải năm đã đóng và năm hiện tại, tháng thiếu, số 0, đổi kỳ, định danh sheet và bố cục VI/EN tại 390/1.440 px. Catalog 380 nhãn và 69 thông báo có đủ cặp VI/EN. Chưa thẩm định bản dịch độc lập. Năm tài nguyên giao diện khớp giữa nguồn, wheel và máy chủ.

## Lịch sử nhà máy và báo cáo biến tần · 27/11/2026

- **Tổng quan và Dữ liệu.** Đặt Công suất, Điện năng và Bản đồ nhiệt trong một khối, cùng vị trí và thao tác bàn phím. Chọn kỳ và nhóm số đo một lần khi chuyển giữa hai màn trong cùng nhà máy. Trục điện năng dùng chiều rộng thực. Chỉ số thiếu được gom dưới biểu đồ. Bảng và chi tiết theo ngày vẫn giữ những ô thiếu.
- **Số đo biến tần.** Đọc dữ liệu công suất cấp trạm khi adapter cung cấp. Với dữ liệu cấp biến tần, dùng danh mục để mở đúng nhóm lưới, tải, tải dự phòng, pin hoặc nhiệt độ. Thống kê chung trả thời điểm cao nhất, thấp nhất và số mốc có số đo. Giá trị gốc, đơn vị, điểm 0 và dấu âm giữ nguyên.
- **Báo cáo biến tần.** Tải Excel SolarOne cho báo cáo hoạt động, thống kê hoặc theo phút. Mỗi sheet giữ nhà máy, hãng, tên và sê-ri của biến tần. Tệp giữ mốc thời gian hoặc ngày nguồn, số 0 và ô thiếu. Tải từ kết quả đang xem, không thêm lượt gọi hãng.

Đã mở SEMS+ và SVE để đối chiếu cách tổ chức và phạm vi có thể đọc. Đạt 113 ca UI và 27 ca Node. Lượt backend toàn kho đạt 5.548 ca, bốn ca còn lại dừng do thiếu phụ thuộc HTTP/2 trong môi trường cục bộ. Sau khi bổ sung phụ thuộc đã khai báo, cả bốn ca đạt trong lượt kiểm lại 120 ca GoodWe. Đã kiểm giao diện VI/EN, điều hướng bằng bàn phím, bản xuất nhiều sheet và 380 cặp nhãn cùng 69 cặp thông báo trong catalog. Ảnh kiểm dùng dữ liệu cô lập. Chưa thẩm định bản dịch độc lập.

Máy chủ cục bộ đã chạy phiên bản mới ở chế độ chỉ đọc trên cổng 8765 với phụ thuộc HTTP/2. Chín tài nguyên thay đổi khớp giữa mã nguồn, wheel và máy chủ. Phiên đăng nhập SolarOne thật chưa được xác minh lại sau khi trình duyệt tích hợp ngừng cấp quyền truy cập cho cuộc trò chuyện này.

Tải Excel gốc SVE, phân bổ theo công tơ, Remote Setting, quét I–V và BMS từng cell vẫn cần hợp đồng hoặc dữ liệu đúng model. Quyền ghi và nghiệm thu vật lý vẫn chờ bằng chứng. [Gợi ý lộ trình tiếp theo](#gợi-ý-lộ-trình-tiếp-theo).

## Tổ chức lại bố cục trong khung Codex · 20/11/2026

- **Khung chung và Tổng quan nhà máy.** Tab căn theo lề đầu và xuống hàng khi khung hẹp. Luồng năng lượng và sản lượng đứng cạnh nhau khi đủ chiều rộng nội dung. Sơ đồ thu gọn ở chế độ thường và vẫn mở rộng được. Lịch sử điện năng nằm ngay sau đồ thị trong ngày, trước bảng thiết bị. Thứ tự khối trên màn khớp với thứ tự điều hướng bằng bàn phím.
- **Nhà máy.** Bỏ cột thao tác ghim đè lên số liệu. Tiêu đề và ô số căn phải, các dòng không có công suất khai báo bỏ hàng dấu gạch riêng. Bộ lọc, thao tác và tuỳ chọn cột nằm sát bảng. Khi không đủ bề rộng, mỗi nhà máy hiện nhãn cạnh các chỉ số và giữ nút chia sẻ.
- **Bảo trì và Báo động.** Bộ chọn thiết bị nằm trên khối số đo. Biểu đồ PV và pin dùng toàn bề rộng với trục vẽ theo kích thước thực. Đồ thị có nhiều chuỗi gom chú giải theo đơn vị. Danh sách báo động đổi sang dạng thẻ ở vùng hẹp, giữ thao tác mở chi tiết và số liệu gốc.
- **Người dùng và tài khoản hãng.** Menu Cài đặt dùng một hàng điều hướng có thể xuống dòng. Chỉ số người dùng vào một dải. Bảng phân quyền nằm ngay sau danh sách người dùng. Ở khung hẹp, tài khoản và quyền đổi sang dạng thẻ có nhãn. Hàng dài và các nút phân quyền vẫn thao tác được.
- **Lịch và Báo cáo.** Tuần rút gọn để vừa khung trung bình và vẫn chọn được một ngày. Báo cáo trạm đưa bộ chọn lên trên, hiển thị một nhóm ngày vừa khung và có nút sang nhóm trước/sau. Khi nhận bản mới, giữ ngày đang xem. CSV vẫn chứa toàn kỳ được chọn.

Lượt kiểm thật tại 860 px đi qua 15 mục sidebar. Trên SVE, khối lịch sử pin rộng 743 px từ 433 px và trục đồ thị dùng 707 px trong vùng vẽ. Bảng Nhà máy và Tài khoản hãng vừa trong 707 px, số sản lượng căn cùng mép với tiêu đề. Tại 1.440 px, Người dùng và Phân quyền cùng biên và cùng chiều rộng. Các thay đổi sau lúc trình duyệt gián đoạn được kiểm bằng bộ duyệt cô lập và đối chiếu tài nguyên được phục vụ.

184 ca giao diện khác nhau và 27 ca Node đạt sau chạy lại. Các ca mới kiểm tràn ở cấp tab, ô bảng, chú giải và trục biểu đồ, cùng thao tác đổi nhóm ngày và nhận dữ liệu mới. Đã kiểm nhãn VI/EN, catalog 380 nhãn và 69 thông báo lỗi, chuỗi rỗng, trùng khóa và tham số định dạng. Kiểm bố cục gồm 390, 860 và 1.440 px. 118 tài nguyên tĩnh khớp giữa cây nguồn, wheel và máy chủ. Chưa có thẩm định bản dịch độc lập.

## Thiết kế SolarOne và mở rộng báo cáo · 20/11/2026

- **Giao diện chung** dùng hệ màu xanh ngọc của SolarOne ở cả Sáng và Tối, với tiêu đề, nút chính, bảng, nút chọn phạm vi và thanh điều hướng đồng bộ. Phím `/` mở tìm màn hình, nhà máy, thiết bị hoặc cảnh báo. Hỗ trợ từ khóa tiếng Việt gõ không dấu và điều hướng bằng mũi tên/Enter.
- **Tổng quan** đưa tất cả nhà máy lên dạng thẻ có chỉ số nguồn, ghi rõ nhà máy đang chờ dữ liệu và đưa bảng danh mục vào khối mở rộng. Sơ đồ cấp nhà máy/biến tần gọn hơn trên khung rộng. Cổng thiếu số đọc dùng trạng thái trung tính. **Dữ liệu & kết nối** gom 11 điểm đến theo hai nhóm. **Cài đặt & Hãng** dùng menu riêng và đưa hãng chưa liên kết vào danh mục mở rộng. **Người dùng** có bộ lọc và phân trang. **Bảo trì** có tìm thiết bị hoặc nhà máy. **Điều khiển và EMS** đưa phạm vi thiết bị, thao tác thường dùng và trạng thái lên đầu.
- **Báo cáo** có lịch rà soát nội bộ theo tuần/tháng cho 2–4 nhà máy. Người dùng tạo, sửa, tạm dừng, mở đúng kỳ đã khép, ghi nhận đã xem và xóa lịch của mình. Quyền nhà máy được kiểm lại. Mục Việc cần chú ý hiện những kỳ đến hạn khi người dùng mở SolarOne. Gửi tự động vẫn là phần mở.
- **GoodWe và SVE** dùng chung ngăn chi tiết báo động để điền bản nháp theo dõi nội bộ có nhà máy, thiết bị và giờ hãng báo. Kết quả nhiều biến tần có ZIP kèm CSV riêng theo hãng, nhà máy, thiết bị và mốc gốc. SVE có báo cáo vận hành với lưới 5 phút của hãng, chế độ đang báo cáo từ Chart và dữ liệu pin 1 trong Kiểm tra pin. Chế độ hãng chỉ phục vụ giám sát.
- **Đồng bộ trong Kiểm tra pin** dùng sự kiện bộ thu thập để đọc lại danh mục cục bộ theo phạm vi. Số đo và hạn bản nhận cập nhật trên đúng thiết bị. Giữ từ khóa, vị trí nhập và biểu đồ khi thiết bị đang chọn không đổi. Lượt cập nhật tự động dùng GET cục bộ.

**Kiểm trên SolarOne trong Codex.** GoodWe có lượt đọc luân phiên thành công lúc 12:58 GMT+7. SVE có lượt nhận thành công lúc 12:57, đủ bảy trường cổng biến tần và sáu trường điện năng ngày. Báo cáo SVE mở được bảng 5 phút, giữ mốc gốc 00:03, rồi 00:08. Đọc chế độ trả **Tự dùng**. Kiểm tra pin tự chuyển sang bản nhận 13:02, số đo đổi trong lúc vẫn giữ từ khóa và focus. Đã xem phần cài đặt hai kết nối và khối quyền nằm dưới danh sách người dùng. [Rà nguồn](vendor-source-audit.md#sve-operation-grid-and-reported-mode--20-november-2026).

Kiểm thử đạt 5.551 ca backend, 180 ca giao diện khác nhau qua các lượt và 27 ca Node. Đã qua Ruff, kiểm cú pháp JavaScript và đóng gói wheel/sdist. 112 tài nguyên tĩnh khớp giữa nguồn, wheel và controller. Catalog đủ 380 nhãn và 69 thông báo lỗi VI/EN, có kiểm trùng khóa, chuỗi rỗng và tham số định dạng. Đã kiểm bố cục và tương tác trên các tuyến được sửa bằng VI/EN, khung hẹp và rộng. Thẩm định bản dịch độc lập và đối chiếu model hoặc trạm SVE thứ hai còn mở.

## Dữ liệu SVE và các màn vận hành · 20/11/2026

- **Tổng quan và Sơ đồ** nhận PV đầu vào, cổng tải, tải dự phòng, công suất lưới và số liệu pin 1 qua báo cáo biến tần dùng chung. Số 0 hợp lệ vẫn hiện. Với trạm chỉ có một biến tần đủ phạm vi, Tổng quan ghi rõ thiết bị cung cấp số. Sơ đồ ưu tiên chế độ Biến tần khi các số đo cấp trạm vắng. Với SVE, hướng đường tiếp tục chờ giờ đo và chứng cứ chiều tại công tơ.
- **Công suất & SOC** có thể tải tại Tổng quan hoặc tab Dữ liệu với đúng biến tần khi nguồn hãng cung cấp biểu đồ cấp thiết bị. Biểu đồ dùng ngày và múi giờ từ danh mục hãng. Dữ liệu ngày của nhà máy giữ các tổng gốc và bổ sung sạc, xả, lên lưới từ hàng cùng ngày đủ điều kiện đối với trạm một biến tần.
- **Cài đặt & Hãng** hiện các trường nhận được trong lượt đồng bộ gần nhất. Bản đồ có bộ lọc gom nhóm, Sơ đồ hệ thống có thẻ gọn, Lịch vận hành có chế độ một ngày, Nhật ký có dải chỉ số và tìm bằng Enter. Báo cáo so sánh đặt sản lượng cùng kỳ cạnh độ phủ dữ liệu.
- **Đồng bộ thật** lúc 11:35 GMT+7 nhận đủ bảy trường cổng biến tần và sáu trường điện năng ngày từ SVE. GoodWe tiếp tục đọc luân phiên. Giao diện mới đã kiểm bằng trình duyệt cô lập. Truy cập tab Codex thật gián đoạn ở lượt kiểm cuối. Bản dịch VI/EN chưa thẩm định độc lập. [Bằng chứng nguồn](vendor-source-audit.md#sve-inverter-ports-and-overview--20-november-2026).

Các lượt kiểm của đợt này đạt 322 ca backend, 98 ca giao diện khác nhau và 27 ca Node. Đã kiểm 380 nhãn và 66 thông báo VI/EN, gồm trùng khóa, chuỗi rỗng và tham số định dạng. Bố cục và thao tác được kiểm trên hai ngôn ngữ ở khung hẹp và rộng.

## Thiết bị, báo động và dữ liệu báo cáo · 20/11/2026

- **Thiết bị** mở dạng thẻ mặc định ở khung hẹp và dạng bảng ở khung rộng. Khi người dùng chọn dạng xem, SolarOne giữ lựa chọn trong phiên của tài khoản. Hai dạng đều hiện nhà máy khi đang xem toàn đội. Cột co theo ý nghĩa của dữ liệu kể cả khi đổi cột hiển thị.
- **Báo động hãng** gom phạm vi, ngày và thao tác đọc. Kết quả nhóm đặt trạng thái từng biến tần trước danh sách báo động. Tìm kiếm và lọc xác nhận dùng cùng các trang đang xem với CSV. CSV bổ sung hãng và sê-ri. Khi lỗi đọc trang, SolarOne xóa danh sách cũ và cho thử đúng trang vừa lỗi. Lỗi mất quyền gỡ dữ liệu và yêu cầu cập nhật phạm vi.
- **So sánh nhà máy** hiện độ phủ sản lượng theo từng nhà máy trong kỳ, kể cả trường hợp có tổng hãng và thiếu chi tiết theo ngày. Nhà máy bị từ chối truy cập được bỏ khỏi độ phủ, bảng và tệp xuất. Báo cáo nhiều biến tần giữ tên phạm vi và ngày trên kết quả, kiểm ngữ cảnh trước khi xuất.
- **Điều khiển** có mục Điều kiện gửi lệnh, tách trạng thái tích hợp, nghiệm thu thiết bị, quyền trong SolarOne và công tắc máy chủ. Nghiệm thu vật lý và xác nhận quyền điều khiển từ hãng vẫn còn mở.

Các lượt kiểm đạt 219 ca UI khác nhau sau sửa và chạy lại, 289 ca backend liên quan và 27 ca Node. Bố cục đã kiểm ở 390 và 1.440 px với tiếng Việt và tiếng Anh. Catalog có đủ 380 cặp nhãn. Đã đối chiếu sáu tài nguyên với wheel và controller đang phục vụ. GoodWe và SVE tiếp tục nhận dữ liệu. Trình duyệt Codex báo không truy cập được tab thật, nên nghiệm thu giao diện trên tài khoản thật và thẩm định bản dịch độc lập còn mở.

## Rà bố cục và báo cáo · 20/11/2026

Điều hướng chung gom 15 mục theo Giám sát, Vận hành và Quản trị. Tiêu đề nằm trực tiếp trên nền trang. Tổng quan gom bốn chỉ số thành một dải và đưa danh mục nhà máy lên trước hướng dẫn với trạm đã có. Trên điện thoại, tìm kiếm và thông báo vẫn mở được từ menu tài khoản. Người dùng đổi Sáng/Tối tại **Tài khoản → Giao diện** ngay trên trang đang xem. Nhãn theo ngôn ngữ đã chọn. Ngày và số theo vùng trình duyệt.

Cảnh báo dùng một khối lọc, giữ phạm vi nhà máy và hãng hiển thị khi đóng lọc nâng cao, đồng thời bỏ các tab đếm 0 khi cả danh sách rỗng. Bảo trì giữ nút Chi tiết trên một dòng và hiện **Chưa có phiếu** khi chưa ghi nhận công việc. Các bảng thường nhận focus bàn phím khi cần cuộn ngang.

**Báo cáo trạm → So sánh nhà máy → Thiết lập báo cáo dùng lại** lưu riêng nhóm nhà máy, loại kỳ và cột tổng hợp. Tải lại kiểm quyền trên từng nhà máy, sau đó người dùng bấm Tải báo cáo để mở kỳ có dữ liệu mới nhất. Tùy chọn lưu thuộc tài khoản và chỉ chứa thiết lập. Lịch gửi tự động, hợp đồng tải Excel SVE qua máy chủ và nghiệm thu vật lý GoodWe còn mở.

Kiểm thử đạt 191 ca UI khác nhau qua các lượt, 91 ca backend liên quan và 27 ca Node. Đã kiểm 380 cặp nhãn VI/EN trong catalog. Bản cuối rà thêm 32 tuyến tại 390 px và 1.440 px, không thấy tràn ngang toàn trang. Trên mẫu 390 px, danh sách Cảnh báo bắt đầu ở 666 px, cao hơn 102 px so với vòng sửa trước. Wheel chứa đúng 14 tệp đã đổi và controller phục vụ đúng 13 tài nguyên tĩnh. GoodWe và SVE đều có lượt đọc thành công sau khi nạp bản sửa. Công cụ điều khiển trình duyệt báo không truy cập được tab thật. Chưa nghiệm thu trực quan trên tài khoản thật cho đợt này hoặc thẩm định bản dịch độc lập.

## Đối chiếu các bản nhận · 19/11/2026

GoodWe SEMS+ Quốc tế và SVE Monitoring đang cấp dữ liệu chỉ đọc cho SolarOne. Trên Codex, hai trạm mở được Báo cáo so sánh chung cho ngày 1–19/11. Bảng và CSV dùng khoảng từ đầu kỳ đến ngày báo cáo sớm nhất trong kỳ. SolarOne ưu tiên tổng hãng khi khớp đúng hai đầu kỳ. SolarOne cộng các ngày đã nhận khi đủ toàn bộ khoảng và giữ ô tổng trống khi thiếu ngày. Ngày chốt có thể còn cập nhật. Sau lần tải đầu, bảng so sánh tự đọc lại dữ liệu cục bộ của các trạm đã chọn, giữ kỳ đang xem và vị trí cuộn.

Đối chiếu dữ liệu thật của SVE hiện bao phủ một trạm và một biến tần. 51 ca UI đã đạt, gồm đối chiếu VI/EN ở 390 và 1.440 px. Các nhánh tổng hãng lệch ngày, thiếu dữ liệu, số 0 và CSV được kiểm bằng bộ dữ liệu thử. Chưa có thẩm định bản dịch độc lập. Xem [vendor backlog và các điều kiện còn mở](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

## Tổng quan và sơ đồ năng lượng · 19/11/2026

Tổng quan đội nhà máy chuyển sang thẻ gọn và hiện tên hãng cạnh nhà máy. Màn chi tiết có bốn tab chính và menu **Thêm**. Tab **Báo động** dùng bộ đọc chuẩn hóa cho nhà máy đang chọn. Phần thời tiết cho mở bốn mốc dự báo có dữ liệu. Sơ đồ hệ thống gỡ đường liên quan khi thiết bị đổi định danh trong lúc màn đang mở và có nút tải lại danh mục.

Chỉ số, giờ nhận và trạng thái bản nhận ở Tổng quan cập nhật theo cùng bản dữ liệu. Khi API báo thu hồi quyền, các khối này gỡ số liệu và chi tiết của bản nhận cũ. Ngăn chi tiết giữ trạng thái mở và vị trí dùng bàn phím qua lần cập nhật có quyền.

Sơ đồ dòng điện và phối cảnh hiển thị cặp nguồn–đích trong bản đọc GoodWe SEMS+ HK còn hạn. Đã đối chiếu luồng pin → tải và lưới → tải trên SolarOne thật. Ca thử có PV → pin và lưới bằng 0, đổi sang sơ đồ qua tâm nhà máy và hết hạn. Không suy ra công suất từng cạnh từ công suất tổng. SVE hiển thị PV đầu vào theo biến tần khi còn bản nhận. Mẫu SVE chưa có cặp hướng và giờ đo đồng thời. [Bằng chứng nguồn](vendor-source-audit.md#sems-hk-live-directions-and-plant-controls--19-november-2026).

Báo cáo trạm → So sánh nhà máy có **Tải ZIP theo nhà máy**. Đã mở ZIP thật trong Codex và kiểm hai CSV riêng của GoodWe/SVE, cùng dải 1–19/11/2026. Báo cáo định kỳ và gửi tự động vẫn còn mở.

Đợt này đạt 184 ca UI khác nhau qua các lượt kiểm, gồm điều hướng 15 mục chính, bố cục tiếng Việt/Anh và hồi quy theo phạm vi. 358 ca backend liên quan và 27 ca Node đạt. Đã kiểm đủ 380 mục VI/EN và bổ sung cặp ngôn ngữ tại nơi hiển thị nhãn mới. Chất lượng bản dịch chưa được thẩm định độc lập. Bản cập nhật cuối được kiểm bằng trình duyệt cô lập và đối chiếu tài nguyên đang phục vụ. Công cụ điều khiển trình duyệt Codex mất quyền truy cập sau lượt kiểm dữ liệu thật.

## Gợi ý lộ trình tiếp theo

| Ưu tiên | Việc tiếp theo | Tiêu chí hoàn thành |
|---|---|---|
| Chuẩn bị kết nối hãng | Xác nhận duyệt gói miễn phí trong ticket SOLARMAN, giới hạn lượt gọi và phạm vi Custom Commands. Khi có phiên quản trị, nhập khóa ứng dụng Deye EMEA/APAC và xác thực tài khoản được cấp. | Đối chiếu mỗi hãng theo đúng tài khoản và phạm vi được phép. Xác nhận lượt đọc SVE/SEMS+ tiếp tục sau thao tác Deye. Giữ điều khiển tắt trong so sánh giám sát. |
| 1. Đối chiếu đường đọc trong phiên thật | Mở nhóm lưới, tải và pin theo danh mục của từng biến tần. So ngày, kênh và đơn vị trên SVE và SolarOne. Tiếp theo lấy một trạm khác hoặc model khác. | Kết quả khớp nhà máy, thiết bị, múi giờ và kỳ. Giá trị thiếu và số 0 có thử nghiệm riêng. |
| 2. Hoàn thiện báo cáo gốc SVE | Đối chiếu Excel SolarOne với tệp gốc SVE trên cùng biến tần và kỳ. Xác minh hợp đồng tải từ máy chủ, hạn link và quyền cấp nhà máy/biến tần. | Tải được tệp gốc theo model, kỳ và phạm vi đã kiểm. Có ca hết hạn và sai phạm vi. |
| 3. Xác minh phân bổ điện và mở rộng dữ liệu | Chọn một model và một cấu hình công tơ. Đối chiếu từng cạnh PV, tải, pin và lưới cùng ngày, múi giờ, chiều đo và đơn vị. Tiếp tục GoodWe I–V, BMS từng cell và hậu mãi theo mẫu đọc được cấp. | Mỗi chỉ số được mở có bằng chứng ở cấp trạm hoặc thiết bị tương ứng. Cạnh thiếu chứng cứ vẫn hiển thị thiếu dữ liệu. |
| 4. Mở rộng quy trình báo cáo | Đã có đường dẫn kỳ lịch, nút đánh dấu đã xem ngay trong kỳ và Excel theo nhà máy. Tiếp tục tệp cố định theo lần chạy và kênh gửi theo quyền. Xin hợp đồng riêng cho tạo, sửa và xóa bản lưu trên cổng hãng. | Kỳ báo cáo, quyền xem và kết quả gửi khớp với phạm vi nhà máy. Có kiểm chạy lại, lỗi từng trạm, lịch sử và quyền thu hồi. |
| 5. Remote Setting và điều khiển | Xin quyền đọc cấu hình SVE kèm định nghĩa thời điểm, thiết bị và phạm vi tham số. GoodWe vật lý tiếp tục hoãn. Khi mở lại nghiệm thu, bắt đầu với một tham số và một thiết bị đã được duyệt. | Cấu hình đọc có nguồn và giờ xác minh. Thử ghi chỉ thực hiện sau phê duyệt với xác nhận đúng lệnh, đọc lại từ thiết bị và kiểm chứng khôi phục. |

Ưu tiên mở rộng đối chiếu chỉ đọc khi có thêm nhà máy hoặc model. SVE cần hợp đồng tải tệp từ máy chủ và dữ liệu gốc xác định phạm vi công tơ để triển khai ưu tiên 2–3. [Hướng dẫn sử dụng và xin quyền hãng](vendor-api-access-guide-vi.md).

## Nghiệm thu bổ sung · 19/11/2026

Tổng quan, Thiết bị và phạm vi Cảnh báo chuẩn hãng đã được rà trên Codex với hai nhà máy GoodWe/SVE. CSV báo cáo từng trạm mang tên nhà máy, hãng và mã. Bảng và CSV chỉ dùng tổng hãng khớp đúng hai đầu dải ngày hiển thị. Nhãn chọn thiết bị giữ một lần số sê-ri khi tên hãng đã chứa số đó.

Cổng SVE đã tải tệp XLSX tháng cho HB-SVE 1P/6K Plus. Tệp có hai cột ngày và sản lượng (kWh), phạm vi 1–30/11. Tổng 1–18/11 khớp SolarOne. Ngày tương lai trong tệp có ô 0, nên đối chiếu dùng các ngày đã khép. Đã kiểm đường mở SVE để tải tệp gốc trong Báo cáo biến tần. Chưa có hợp đồng tải tệp từ máy chủ SolarOne. [Bằng chứng tệp tháng](vendor-source-audit.md#sve-native-monthly-inverter-workbook--19-november-2026).

Toàn bộ 5.532 ca backend với HTTP/2 đạt sau chỉnh fixture mô phỏng. Hai lượt UI trước đạt 51 ca báo cáo và 33 ca báo cáo/thiết bị, có giao nhau.

Đã kiểm bảng so sánh trên Codex với hai trạm GoodWe/SVE cho ngày 1–19/11. Sau lần tải đầu, đã quan sát yêu cầu đọc lại cục bộ cho đúng hai trạm. 25 ca UI báo cáo đạt, có giao với các nhóm trước. Ca mới kiểm sự kiện ngoài phạm vi, giữ kỳ, cuộn và focus, cùng nhánh HTTP 403 gỡ dòng khỏi bảng và CSV. Dùng lại nhãn VI/EN hiện có. Đã kiểm 380 mục trong catalog VI/EN và 27 ca Node. Chưa thẩm định bản dịch độc lập.

Phân bổ SVE cần dữ liệu gốc của từng chiều điện năng và phạm vi công tơ. Biểu đồ cổng hãng chuyển ô trống thành 0 và tính lại một số luồng, còn Excel mẫu xác nhận sản lượng. [Rà nguồn phân bổ](vendor-source-audit.md#sve-allocation-source-check--19-november-2026).

# Mốc lịch sử · GoodWe saved report retry and SVE research · 11 November 2026

Saved-report paging preserves the current results on transient failure. A retry
targets the requested page. Access failures clear the results and download links
check their active scope before navigation. Eight report UI cases passed across
VI/EN and 390/1440 px. Live SolarOne displayed the existing native report and XLSX
link. Native-speaker translation review remains open.

SVE Monitoring is researched across the available screens and documented in the
[screen inventory and integration plan](sve-monitoring-integration-plan-vi.md).
Native Remote Setting exists. The first SolarOne SVE read connector is implemented.
The connector still needs verification with an authorized account in SolarOne.
Additional reads, physical control and integration permissions remain in the vendor backlog.
GoodWe physical acceptance is deferred at the user's request. Shared sidebar,
stylesheet and current monitoring interfaces remain the implementation baseline.

# Đánh giá triển khai GW78 · 11/11/2026

| Phân hệ | Tình trạng có bằng chứng | Điểm chưa hoàn thành |
|---|---|---|
| Giám sát và báo cáo GoodWe HK | Đọc trạm/thiết bị, MPPT, điện năng, báo động và báo cáo 1/5/10/30/60 phút. Đọc danh sách báo cáo trạm đã lưu tại hãng và tải được XLSX thật qua SolarOne. | Độ phủ lịch sử ngoài ngày đã thử, tạo/lập lịch/sửa/xóa báo cáo hãng từ SolarOne, doanh thu và các gateway khác. |
| Cảnh báo và quản lý tài sản | Xem theo nhà máy/thiết bị. Có chi tiết và đồ thị, lọc ngày phục hồi, lọc xác nhận và xuất CSV. Danh mục dùng trạng thái GoodWe HK với hạn riêng. | Thao tác xác nhận hãng, mã cảnh báo và trạng thái ngoài phạm vi đã quan sát, chỉnh sửa và chia sẻ liên thông hãng. |
| Điều khiển | Tạo lệnh thử và kiểm quyền chạy lại đạt trên thiết bị mô phỏng. | Kiểm chứng lệnh áp dụng, đọc cấu hình trực tiếp và khôi phục trên GoodWe thật. |
| Chẩn đoán và dịch vụ | Theo dõi MPPT, SOC/công suất pin, tra bảo hành, tài liệu hãng và bảo trì nội bộ. Tra trạng thái cấu hình I–V trên thiết bị đã chọn. | Kết quả I–V, cấu hình mô-đun, dữ liệu BMS từng cell, tin tức/thông báo và hồ sơ hậu mãi từ hãng. |

Nguồn và giới hạn được lưu trong [đối chiếu đọc GoodWe HK](evidence/goodwe-hk-reads-2026-11-11.md), [bằng chứng báo cáo](evidence/goodwe-gw75-operation-report-2026-11-11.md) và [vendor backlog](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

# GW62 live GoodWe read · 10 November 2026

Battery configuration inspection now isolates duplicate setting keys. In Codex,
the authenticated SolarOne read returned two groups with eight numeric
observations. Both upper SOC values remain ambiguous. 368 backend and 10 UI
cases passed. Physical command application and verified restoration remain open.
[GW62 evidence](evidence/goodwe-gw62-live-read-2026-11-10.md)

# GW61 follow-through — 29 October 2026

[GW61 evidence](evidence/goodwe-gw61-integration-2026-10-28.md) records shared
correlated cloud trials, independent acquired readback/restoration and read-only
Journal evidence. These are software capabilities; no physical setter/trial has
been sent. A native check corrected an initially mistaken battery-route premise:
SEMS+ settings use parent inverter SN plus the related battery index, even though
the BAT_SYS route calls that parent `batterySn`. Child routes remain identity
checks, not the wire target. The wrong-child patch's409 and correction are
recorded explicitly; passing fixtures did not validate that premise.

The current follow-through fixes a confirmed late-success timeout/shutdown race
and suppresses invalid native DTO values in serialization warnings. Final
consolidated/runtime receipts are maintained at the checkpoint. Current native
command-result and independent configuration acquisition remain unresolved;
historical callbacks, cached settings and tests do not establish acceptance.

# GW60 current slice — 28 October 2026

[Scoped evidence](evidence/semsplus-gw60-integration-2026-10-28.md) and the
[336-action SEMS+ audit](semsplus-feature-gap-audit-2026-10-28.md) separate shared
software work from vendor parity and physical acceptance. Optional warranty,
qualified device/component versions, catalogue descriptors, current metadata,
historical callback diagnostics and selected-device alarm history are integrated
through shared interfaces. The existing Incidents/device owners use one explicit
alarm reader; no native history is mirrored or promoted to internal incidents.

Main affected backend1015passed; alarm/callback UI40passed after a native label
finding was repaired. Earlier metadata/catalogue scope119passed with one incorrect
new test label, subsequently corrected and verified in the affected scope. These
scopes overlap; they are not a full suite or hardware result. Supported IAB works:
actual warranty, native display version010101 and fifteen historical callback
records were read in SolarOne. Four native alarms were matched by exact device,
calendar and row clocks; raw resource-key display found during QA is repaired.
Focused inventory realtime repair passed browser checks and actual IAB: readings changed after97s with focus/query retained. Final151integratedUI/162.03s passed;321wheel/823sdist/317source/private0 verified.

No physical command/trial has been sent. Current-dispatch application,
independent fresh configuration and the reviewed production mapping/operator
context remain open. A vendor historical callback is evidence of that record,
not a result for a new SolarOne command. Current runtime/package/capture receipts
are maintained at the [checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28 October GW59: [SOC display, actual UI and collection-floor repair](evidence/goodwe-soc-observations-2026-10-27.md).
> Three additional read-only SOC observation kinds, truthful Maintenance states,
> compact shared Control and collapsed device parameters are implemented and
> checked. Actual Collection500 from a60/120s schema conflict is repaired and
> verified at60s without changing policy. GoodWe physical control remains open;
> these changes do not commission a write or substitute cache for readback.
> [Optional site access guide](optional-site-access-vi.md) is not a prerequisite
> for the existing SEMS+ connection. Exact receipts are in the checkpoint.

# Implementation status — 0.2.0 Engine & Deep Vendor Architecture

> **Historical status, not current acceptance.** The 1 October claims below
> (including “100%” and all-26-screen completion) must not be used as evidence of
> UI, vendor, hardware or production readiness. Current observed results and
> unfinished work are recorded in [10 October evidence](evidence/system-ui-data-2026-10-10.md)
> and [mockup coverage](mockup-coverage.md). The user has not accepted UI parity.
> 23 October storage update: [DATA-37](evidence/vendor-on-demand-2026-10-23.md)
> disables collected-history mirroring in this pre-release runtime, using bounded
> temporary vendor data instead. Old storage/completion claims below do not
> supersede this policy or constitute GoodWe control acceptance.
> 26 October mounted realtime UI/connection recovery and scoped test receipts:
> [GW51 evidence](evidence/goodwe-realtime-mounted-ui-2026-10-26.md). This does
> not establish subsecond vendor freshness, pixel parity or physical control.
> Current26October control boundary and battery port/UI checks: [GW53 evidence](evidence/control-readiness-battery-context-2026-10-26.md). Actual GoodWe control is still partial and not physically accepted; historical completion claims below remain superseded.
> 26–27 October actual-account verification and UI follow-through:
> [GW55 evidence](evidence/goodwe-native-acceptance-2026-10-26.md). Fifteen main
> sidebar views, mode comparison and changing monitor values were observed;
> this is not every nested screen or physical-control acceptance. Browser tool
> access later failed again. Map waiting and final Maintenance native recapture
> remain open despite their scoped software checks.

> 27 October shared acquired-configuration interface and compact Journal:
> [GW56 evidence](evidence/configuration-acquisition-2026-10-27.md). Process-local
> transaction observations supplement the existing device-clock path through the
> engine and reconciliation. No production GoodWe producer/profile or physical
> write was accepted. Scoped/full software receipts are not vendor commissioning.

> 27 October GW57: [Control, local plant sharing and protocol repair](evidence/control-sharing-protocol-2026-10-27.md).
> Local sharing and compact Control/portfolio are implemented through shared
> scope/UI owners. Specific local GoodWe transport defects have a production
> repair around the pinned decoder. Final verification receipts are in the
> checkpoint; none establishes SEMS+ physical control or whole UI acceptance.


> 27 October GW58: [First control trial and evidence](evidence/first-control-trial-2026-10-27.md).
> The shared engine now has an explicit internal commissioning purpose; scoped
> Journal evidence separates baseline, forward and restoration. This is not a
> production GoodWe contract or physical acceptance. Exact test/build/runtime
> receipts and the remaining cloud acquisition/result boundary are in the checkpoint.
> GW58 follow-through adds internal, audited cancellation of proven-unclaimed
> trials after expiry/restart and plain-language blocked-preview guidance.
> Claimed/unknown outcomes remain reserved;440affectedBE and26relatedUI passed,
> not a real GoodWe command or whole-vendor acceptance.

Cập nhật **01/10/2026** (Đồng bộ toàn diện sau đợt nâng cấp tầng Vendor-Native và Core Engine). Tài liệu này thay thế các báo cáo sơ bộ trước đó, phản ánh hiện trạng kỹ thuật thực tế của mã nguồn sau khi tích hợp logic chuyên sâu từ các manual kỹ thuật và tài liệu nghiên cứu công khai.

Hệ thống tuân thủ nghiêm ngặt 3 nguyên tắc cốt lõi:
1. **Tuyệt đối không dùng Data Seed trong Logic nghiệp vụ Backend:** Toàn bộ API nghiệp vụ trả về dữ liệu quan sát thực hoặc mã trạng thái HTTP 422 (`UNPROCESSABLE_ENTITY` - thiếu số đo thực địa) hoặc giá trị trung thực `null` / `—`. Data seed chỉ tồn tại trong các file fixture độc lập dưới thư mục `tests/`.
2. **Tuyệt đối không dùng Emoji trong Giao diện:** Toàn bộ 100% biểu tượng sử dụng đồ họa vector SVG chuyên nghiệp, tích hợp hiệu ứng Cyber-Energy Glassmorphism và High-Tech Industrial Design System.
3. **Bảo vệ an toàn phần cứng (Hardware Safety Lock):** Mặc định toàn bộ lệnh ghi từ xa bị khóa (HTTP 409 Locked). Chỉ mở khóa khi thiết bị vượt qua quy trình Commissioning 6 bài test điện lực (IEC 62446-1) và được cấp chứng chỉ nghiệm thu `COMMISSIONED_VERIFIED`.

---

## Bảng đối chiếu hiện trạng các phân hệ cốt lõi

| Phân hệ | Hành vi đã xây dựng và tích hợp sâu | Trạng thái kỹ thuật & Giới hạn hiện tại |
|---|---|---|
| **Shared UI & Design System** | Giao diện Cyber-Energy công nghiệp cao cấp (`static/app.css`): Glassmorphism 12px blur, KPI thẻ số đo quang năng 3D, Badge trạng thái có xung nhịp nạp xả `charging-pulse`, Sơ đồ truyền tải điện năng 5 điểm (PV - Grid - Inverter - Battery - Load) dùng 100% SVG vector icons; hỗ trợ đa ngôn ngữ VI/EN đầy đủ 15 danh mục sidebar. | Hoàn thành giao diện thống nhất trên toàn bộ 26 màn hình mockup. Đã loại bỏ triệt để mọi emoji. |
| **Vendor Adapters Layer** | Tích hợp 8 cloud read paths + Bluesun Multi-Platform Adapter bóc tách 3 nhánh độc lập (`bluesun_adapter.py`): BSM (Eybond/SmartESS RS485), BSE (Hybrid Cloud anti-feed-in), Bluesun ESS Battery (BMS Cloud LFP pack); Sungrow Commercial (`sungrow_commercial.py`) hỗ trợ SG110CX/SG125HX với 9 MPPTs và thanh ghi 6001/6002 điều khiển $Q(U)$ và $P$; Huawei Commercial SUN2000 Modbus TCP. | Tầng Cloud Read và Modbus Local Reader hoạt động ổn định trên fixtures. Tầng Remote Control Write vẫn duy trì khóa an toàn cho đến khi có kiểm thử phần cứng thực địa. |
| **Local Site Agent & Daemon** | Module `LocalDaemon` (`src/solar_fleet/adapters/local_daemon.py` và `agent.py`) trang bị cơ chế tự phục hồi kết nối (Auto-Reconnect với Exponential Backoff), Watchdog giám sát luồng polling, hàng đợi gửi tin ngoại tuyến SQLite Outbox và thread-safe synchronization. Nạp 41 pinned community profiles với 913 decoders thanh ghi. | Chạy ổn định trong môi trường cục bộ; giao tiếp Gateway/Inverter qua Modbus TCP và SOLARMAN V5. Đang chuẩn bị tích hợp mTLS cho kênh kết nối Agent-to-Cloud. |
| **Onboarding & Scanner Engine** | Module `OnboardingScanner` (`src/solar_fleet/onboarding_scanner.py`) hỗ trợ quét và bóc tách dữ liệu từ tem nhãn (Nameplate / Rating Plate) mã vạch và QR code của 6 hãng (Deye, Sungrow, Huawei, GoodWe, Growatt, Bluesun); tự động trích xuất Serial, Model, Rated kW, Điện áp và ánh xạ trực tiếp sang profile thanh ghi tương ứng trong `model-library.json`. | Đã tích hợp API giải mã và giao diện camera scanner với bounding box chỉ dẫn. |
| **EMS Optimizer & LFP Battery Model** | Thuật toán `solve_optimal_dispatch` (`src/solar_fleet/ems_optimizer.py`) tích hợp đầy đủ mô hình điện hóa pin LiFePO4: hiệu suất nạp xả vòng $\eta = 92\%$, giới hạn C-rate an toàn liên tục $0.5C$, phụ tải ngày thường vs cuối tuần ($0.85$), chi phí suy hao chu kỳ pin ($500$đ/kWh) và 3 kịch bản PV (P10 thời tiết xấu, Nominal P50, P90 nắng lý tưởng). | Đạt 7/7 bài kiểm thử toán học và biên độ an toàn điện. Thay thế hoàn toàn thuật toán heuristic giản đơn trước đây. |
| **Commissioning & Hardware Acceptance** | Quy trình kiểm định 6 bước theo chuẩn quốc tế IEC 62446-1 / IEC 62109-1 / IEEE 1547: Đo điện trở cách điện $R_{iso} \ge 1.0\text{ M}\Omega$, Cực tính & hở mạch $\Delta V_{oc} \le 5\%$, Chống đảo lưới $t_{trip} \le 2.0s$, Zero-Export $t_{resp} \le 5.0s$, Chế độ $Q(U)$, Khóa liên động an toàn BMS $t_{trip} < 100\text{ms}$. | Đã hoàn thiện giao diện nhập liệu, công thức đánh giá Pass/Fail tự động và cơ chế cấp khóa an toàn `COMMISSIONED_VERIFIED`. |
| **Storage & Timeseries Engine** | Lưu trữ SQLite WAL tối ưu với cơ chế partition hóa theo ngày, hỗ trợ truy vấn nhanh các chỉ số năng lượng tích lũy, rolling deltas và zero-suppression. | Thiết kế 1 controller process phù hợp quy mô pilot trạm phân tán. Quy mô Enterprise hàng triệu điểm đo/giây sẽ được mở rộng sang ClickHouse / TimescaleDB ở giai đoạn tiếp theo. |
| **Audit Log & RBAC** | Phân quyền 5 vai trò (Admin, Operator, Technician, Viewer, Auditor), cô lập hoàn toàn dữ liệu giữa các Site (Site Isolation), xác thực token phiên làm việc, chống CSRF, mã hóa AES-GCM 256-bit cho kho lưu trữ mật khẩu/API keys (`Vault`), ghi nhật ký bất biến (Immutable Audit Trail). | Hoàn thành $100\%$ các bài kiểm tra bảo mật truy cập và chống leo thang đặc quyền. |

---

## Quy mô mã nguồn và kiểm chứng thực tế

- **Logic Code tự viết:** ~95.5k LOC (Python Backend, Vanilla ES Modules Frontend, Test suites).
- **Thư viện thanh ghi & Profiles:** ~111k LOC (JSON cấu trúc thanh ghi Modbus, `source-registry.json`, `model-library.json`).
- **Tổng dung lượng mã nguồn kỹ thuật:** **> 206k LOC**.
- **Kết quả kiểm thử:**
  - 116 tests Backend Unit & Functional tests: **100% Passed**.
  - 41 tests Sidebar Contract Verification: **100% Passed**.
  - 33 tests Browser Integration & Interaction: **100% Passed**.
  - Không có cảnh báo cú pháp hoặc lỗi linting chưa được xử lý.
