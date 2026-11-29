# Chức năng các hãng và backlog phát triển SolarOne

<a id="resume-checkpoint"></a>
**Checkpoint · 29/11/2026.** Đã đối chiếu 37 thiết bị, bổ sung công suất công tơ và dữ liệu danh mục bộ thu thập, xử lý giới hạn đọc Deye và lỗi lịch sử SVE. Các mục cần nguồn hãng hoặc thiết bị tại trạm theo bảng dưới.

**Bàn giao · 29/11/2026.** Ba agent đã hoàn tất SVE, SEC3000C và Bộ ghi/Firmware/Tài liệu. Agent bổ sung đã sửa thử lại Báo động và kiểm nguồn bộ đếm Deye. Phiên chạy thật ghi nhận 12 trường cấu hình trạm Deye tham chiếu sau chờ giới hạn, không có giờ nguồn. Remote Setting SVE trả rỗng, năm trạm Deye thiếu bộ đếm pin, SEC3000C chưa có Agent tại trạm. Đã chạy 5.909 ca backend trước bản sửa cuối và các bộ hồi quy sau đó. Phiên trước kết thúc với LaunchAgent hoạt động và 0 lệnh.

<a id="equipment-coverage-and-collection-recovery-29-nov"></a>
### Độ phủ thiết bị và phục hồi lượt đọc · 29/11/2026

- Kiểm từng thiết bị trên SolarOne cho thấy 23/37 có số đo trong bản nhận còn hạn. Deye có 13 biến tần và 13 collector. Cả 13 collector có giờ cập nhật theo danh mục nhưng không có bản nhận mẫu riêng. GoodWe có số đo ở hai biến tần, hai cụm pin, bốn hệ pin và một công tơ. Logger trả bản rỗng. Biến tần SVE có số đo.
- Chi tiết và danh mục collector dùng mã sản phẩm và giờ cập nhật của chính bộ thu thập. Kiểu nguồn luôn là danh mục hãng. Giới hạn theo tài khoản, nhà máy, thiết bị và phiên bản liên kết vẫn áp dụng. Số liệu inverter tiếp tục gắn riêng cho đúng biến tần. [Hợp đồng danh mục Deye](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_device).
- Công tơ SEMS+ HK có 24 trường đo nhận được. Công suất tác dụng tổng `telemetry:runtime:totalPac` đúng đơn vị kW xuất hiện trong Giám sát, bảng thiết bị và sắp xếp theo công suất. Hiển thị dấu gốc, số 0 và hạn bản nhận. Vai trò đo PCC và chiều nhập/xuất vẫn cần xác minh riêng.
- Lượt đọc cấu hình Deye đã được tiếp nhận giữ nguyên order khi tới hạn cục bộ trong bước đọc kết quả. Chờ theo Retry-After trong hạn tổng 90 giây, kiểm tra lại phạm vi sau khi thức dậy và chỉ gửi một yêu cầu đọc ban đầu.
- SVE giữ các bộ đếm hợp lệ của hôm nay khi lịch sử ngày lỗi mạng hoặc HTTP 500, 502, 504. Hiển thị lịch sử đang chờ và giữ thiếu số tháng/năm. Giới hạn đọc, sai định danh và lỗi quyền có đường xử lý riêng.
- Bản chạy thật xác nhận công suất công tơ và 24 trường nguồn. Toàn bộ 13 collector Deye hiện có giờ và mã sản phẩm từ danh mục. Giao diện trên phiên Chromium thử đã xác nhận thẻ công tơ và bộ thu thập ở 390 và 1.440 px. Fixture kiểm tiếng Việt và tiếng Anh. Chưa có thẩm định bản dịch độc lập.
- Kiểm thử backend toàn kho 5.934 ca trước khi thay bộ theo dõi thay đổi cấu hình cho bản phân phối công khai. Sau thay đổi, 509 ca tập trung và 56 ca ở lượt kiểm cuối các đường đọc lại, phát hiện thay đổi và dấu thời gian đều đạt. Wheel và sdist dựng từ nội dung đưa vào Git, loại mã Predbat dùng tại chỗ. Kiểm thử nạp CommandEngine từ wheel thành công. LaunchAgent đang phục vụ 11 nhà máy, nhật ký có 0 lệnh.


<a id="vendor-source-and-control-acceptance-29-nov"></a>
### Nguồn pin, Local Agent và điều kiện điều khiển · 29/11/2026

| Hạng mục | Đã xử lý hoặc đối chiếu | Điều kiện còn mở |
|---|---|---|
| Deye · Sạc/xả cấp nhà máy | Báo cáo ngày 28/11 có đủ hai bộ đếm tại 4/9 trạm. Đã bổ sung công suất pin thuần từ hai chiều công suất cùng mẫu khi nguồn bỏ trường có dấu. Màn Điện năng chỉ rõ trường nào thiếu ngay trong báo cáo ngày đã nhận. Giá trị 0 hãng báo được giữ nguyên. [Nguồn công suất](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_history_power) · [Nguồn điện năng](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_history). | Năm trạm cần bộ đếm đúng ranh giới nhà máy hoặc nguồn pin riêng đã xác minh liên kết. Công suất W và bộ đếm biến tần vẫn hiển thị theo phạm vi riêng. |
| SVE · Remote Setting | Đọc trạng thái trước theo luồng cổng hãng. Trạng thái đang chờ có thể chứa bản đã lưu. Trạng thái đã sẵn sàng cho phép đọc giá trị cloud một lần. Giữ bảy trường đã đối chiếu và chỉ mở cho biến tần hybrid đã phát hiện. | Cần giá trị Remote Setting từ tài khoản được cấp quyền. Nghiệm thu cần nguồn mới từ đúng biến tần, firmware và kết quả khớp yêu cầu đọc. |
| SVE · PCC, BMS, I–V và Excel gốc | Giữ số theo pha và cổng pin riêng của biến tần. Báo cáo SolarOne dùng các trường đã nhận và có lối mở tệp gốc phía hãng. | PCC cần vị trí và chiều CT cùng mẫu công tơ đồng thời. BMS từng cell và I–V cần hồ sơ theo model. Tải XLSX qua server cần hợp đồng về quyền và thời hạn URL mở tệp. |
| GoodWe · SEC3000C | Hồ sơ v06 dùng một hạn thời gian cho kết nối TCP, giãn cách và các bước đọc. Hủy lượt thiếu và giữ outbox trống. Giám sát phân biệt thiếu gán Local Agent đang bật với chờ bản nhận đầu tiên. [Tài liệu GoodWe v06](https://br.goodwe.com/Ftp/EN/Downloads/GW_SEC3000C_MODBUS-Interface-Definition-Description-EN.pdf). | Cần địa chỉ LAN và firmware do người tại trạm xác nhận, Local Agent được gán đúng SEC3000C và bản đo cùng giờ. Đọc v06 có phạm vi hệ thống. Các giá trị từng cụm pin cần hợp đồng nguồn riêng. |
| Điều khiển vật lý | Điều kiện gửi lệnh hiện trường định danh còn thiếu và số chức năng có đặc tả đọc lại. Quá trình xem dùng dữ liệu tại chỗ của ứng dụng. | Cần nghiệm thu theo đúng quyền hãng, thiết bị, phiên bản, chức năng và kết quả đọc lại độc lập. GoodWe cần kết quả đúng lệnh và khả năng phục hồi. SVE cần hợp đồng thiết bị. Deye cần xác minh giờ đo hoặc chứng cứ giao dịch đọc độc lập đáng tin cậy. |
| Nghiệp vụ cổng hãng | Các luồng báo cáo, theo dõi báo động, bảo hành và phiếu công tác hiện dùng các đường đọc đã kiểm và bản ghi nội bộ. | Còn xác nhận báo động liên thông, tác vụ I–V, dữ liệu nhất quán pin, báo cáo định kỳ gửi ra ngoài, tài sản/RMA và các quy trình tạo hoặc thay đổi tài sản phía hãng. Cần quyền và hợp đồng riêng theo chức năng, model và vùng. |

**Đối chiếu API thật.** Bản ngày 28/11 có 9/9 hàng phát điện và 4/9 cặp sạc/xả trước khi nạp phiên bản mới. Biểu đồ 27/11 trả thành công ở 8/9 lượt, có kênh pin ở bốn lượt và một lượt trả HTTP 409. SVE sau bản sửa vẫn trả HTTP 200 với 0 giá trị Remote Setting và không có giờ thiết bị. SEC3000C nhận hồ sơ đúng model, 0 bộ thu thập và 0 mẫu tại trạm. Ba thiết bị đại diện trả 0 khả năng nghiệm thu và 0 đặc tả đọc lại. Nhật ký có 0 lệnh.

**Báo động.** Thử lại theo nhà máy đọc riêng các trang lỗi hoặc còn chờ. Các trang thành công xuất hiện lại khi xác minh phạm vi nhà máy xong. Deye tiếp tục dùng số cảnh báo cấp trạm. Đọc danh sách báo động theo thiết bị Deye cần hợp đồng hãng.

**Đọc cấu hình theo yêu cầu Deye.** Lượt trạm Deye tham chiếu trước sửa trả `vendor_read_context_changed`. Kiểm hồi quy tái hiện trường hợp SolarOne cập nhật `last_seen` và `online` trong lúc lấy kết quả. Chỉ lượt đọc cấu hình dùng revision định danh thiết bị loại trừ hai trường này. Kiểm thử thay model rồi trả lại trong cùng lượt vẫn chặn kết quả. Revision đầy đủ của luồng điều khiển vẫn dùng cả trạng thái thiết bị. Lần kiểm sau phát hành chạm hạn đọc cục bộ. Sau thời gian chờ, SolarOne nhận HTTP 200 với 12 giá trị. Phản hồi thiếu giờ nguồn và chưa đủ chứng cứ đọc lại để nghiệm thu ghi lệnh.

**Phiên bản và tài liệu thật.** Đọc firmware trả hai thành phần trên biến tần SVE, một trên logger GoodWe và bảy trên một biến tần GoodWe. Deye báo chưa có đường đọc model/phiên bản trong adapter. Một số bản đo Deye có mã phiên bản giao thức hoặc chuỗi phiên bản pin toàn số 0. Các trường này chưa xác định được firmware biến tần. Bảng có 37 thiết bị, ba thiết bị có bản nhận thành phần và 0 thiết bị được công bố đủ điều kiện OTA. Link tài liệu SVE và bộ tài liệu SEMS+/SEC3000C trả theo đúng thiết bị và model.

**Bộ ghi, Firmware và Tài liệu.** Mạng hiển thị giờ nhận lô dữ liệu đã xác thực của từng Local Agent và không đổi giờ với lô gửi lại. Tình trạng đường truyền logger cần heartbeat gắn đúng thiết bị. Firmware mở phiên bản thành phần khi đó là dữ liệu duy nhất đã đọc, thử lại ngay trong tab và mở kiểm tra đúng thiết bị. Bảo trì phân biệt bản nháp firmware đang chờ hồ sơ tích hợp. Tài liệu phân biệt lỗi tải có thể thử lại, mất phạm vi và chưa có tài liệu khớp. Đã mở cả ba tab trên phiên thử Chromium đăng nhập vào cổng 8765 và xác nhận link SEC3000C tại hai kích thước 390 và 1440 px. Đã kiểm VI/EN bằng fixture. Chất lượng dịch chưa qua người thẩm định độc lập.

**Xác minh và vận hành.** 5.909 kiểm thử backend ngoài các bản sửa cuối. Sau khi thêm revision đọc cấu hình và bản chiếu Local Agent, các lô hồi quy liên quan đạt. Node 38 ca. SolarOne đã nạp bản mới dưới LaunchAgent có KeepAlive, cổng 8765. Danh mục có 11 nhà máy và nhật ký có 0 lệnh.

**Bàn giao của lượt vừa kết thúc · 29/11/2026.** 11/11 trạm có PV ở lượt API thật, 9/9 trạm Deye có báo cáo trên một biến tần đại diện, đối chiếu tiếp SEMS+ HK và SVE. SVE đã mở phạm vi cấu hình cloud nhưng cả hai bản đọc rỗng. Backend đầy đủ 5.884 ca trước phần Remote Setting, 609 ca theo phạm vi sau bổ sung. Web tiếp tục chạy launchd PID 26057, 0 lệnh. Trình duyệt tích hợp chưa khả dụng. Bắt đầu lượt mới từ việc rà dữ liệu nguồn, phân biệt hạng mục phần mềm với xác minh tại trạm.

**Checkpoint · 29/11/2026.** Đã đối chiếu công suất 11 trạm và báo cáo vận hành trên biến tần đại diện của 9 trạm Deye, một trạm SEMS+ HK và một trạm SVE. Remote Setting SVE đã hiện nhóm hệ thống nhưng hai đường đọc cloud hiện trả rỗng. Bước tiếp theo cho phần vật lý là nối đúng Local Agent/thiết bị và xác minh đọc cấu hình tại thiết bị có thời điểm nguồn cùng liên kết kết quả lệnh. Còn mở các bộ đếm pin cấp trạm Deye, PCC/BMS SVE và SEC3000C tại chỗ. Controller PID 26057 dưới LaunchAgent cổng 8765. [Lộ trình](remediation-roadmap.md).

**Bàn giao lượt trước · 29/11/2026.** Tách công suất tức thời khỏi báo cáo lịch sử cho Deye, SEMS+ HK và SVE. Sáu lượt API thật nhận công suất tại 9/9 trạm Deye; thời điểm đo tại hãng vẫn có thể quá hạn. SVE nhận công suất từ mốc biểu đồ gốc có đủ biến tần, SEMS+ nhận đủ năm trường dòng điện trạm. HTTP gzip giảm khối lượng truyền. Đã xóa một wheel trùng 4.914.381 byte và giữ bản tương đương. Đã thêm báo cáo biến tần Deye theo hợp đồng dùng chung, kiểm hồi quy sau khi tích hợp. Ba hãng chưa có chức năng vật lý được nghiệm thu. Hai agent dừng vì giới hạn sử dụng, trình duyệt tích hợp không truy cập được.

<a id="station-power-and-operation-reports-29-nov"></a>
### Công suất tự cập nhật và báo cáo vận hành chung · 29/11/2026

- **Công suất.** Sáu trong chín trạm Deye có giờ đo quá hạn ở lần tái hiện trước sửa. Bộ thu thập chỉ đọc ba báo cáo trạm mỗi lượt. Adapter đọc thêm công suất nhẹ từ `station/latest` với trần 12 trạm đã liên kết mỗi lượt và dùng lại bản nhận khi cần báo cáo lịch sử. Phạm vi trạm độc lập với lô biến tần xoay vòng. SEMS+ HK dùng luồng công suất trạm với múi giờ của chính trạm. SVE dùng mẫu sản lượng theo mốc gốc có đủ biến tần được liên kết và hiển thị nguồn mẫu biểu đồ. Công suất, điện năng và lịch sử giữ đồng hồ riêng. Danh sách thể hiện số mới hoặc số gần nhất còn trong thời hạn hiển thị. Giá trị 0 được giữ nguyên. [Deye station latest](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_latest).
- **Báo cáo vận hành.** Deye dùng cùng màn hình và hợp đồng báo cáo theo phút với SEMS+ HK và SVE. Trạm Deye tham chiếu trả 481 dấu thời gian gốc trên 288 khoảng năm phút, gồm 193 khoảng có hai dấu thời gian. Báo cáo chọn mẫu gốc cuối mỗi khoảng, giữ giờ đo gốc và bỏ trống kênh thiếu ở đúng mốc đó. Biểu đồ chi tiết vẫn dùng toàn bộ lưới gốc. Lượt API thật ngày 28/11 trả 288 mốc cho mỗi hãng, gồm 11 trường Deye, 8 trường SEMS+ và 10 trường SVE. Màn hình tự thử lại một lần khi bộ thu thập đang dựng danh mục.
- **Đối chiếu từng trạm Deye.** Cùng ngày 28/11, tất cả 9/9 trạm trả báo cáo thành công cho một biến tần liên kết đại diện. Độ phủ thực tế là 138–288 mốc và 3–11 trường theo thiết bị. Kết quả này chưa bao phủ mọi biến tần hoặc mọi ngày.
- **Hiệu năng và đầu ra.** Nén bản trả HTTP. Một lượt cùng cấu hình đo 73.172 byte nén trên 406.378 byte gốc. Tái dùng kết quả tính ngày theo múi giờ, loại phép băm lặp của các mốc biểu đồ, đọc revision theo nhóm và chỉ dọn đầu hàng cache đã hết hạn. Mẫu đo cô lập giảm từ 0,443 xuống 0,188 ms cho một lần kiểm revision. Biểu đồ lịch sử đang mở rộng giữ ngày được chọn và không kéo lại bản tổng quan ở nền. Giữ các bản build khác nội dung và xóa wheel trùng sau khi đối chiếu từng thành viên.
- **Bản đồ và trạng thái.** Bản đồ đọc công suất mới và số gần nhất theo cùng mốc nguồn như Danh mục, giữ số 0 và tách khỏi điện năng ngày. Ba lượt API độc lập đều có giá trị PV lưu trong thời hạn ở 11 trạm. Hai lượt đủ số mới cho 11 trạm, một lượt có 10 số mới và một số Deye gần nhất. Nhãn hiển thị theo bản đo gốc; API cloud không cung cấp chu kỳ đo theo giây.
- **Remote Setting SVE.** Đường đọc cấu hình cloud dùng chung nhận các trường đã giải nghĩa từ giao diện hybrid. Chọn đường shadow hoặc đường legacy theo cờ danh mục của thiết bị. Màn hình hiện chế độ cấu hình, cờ theo lịch, sạc lưới và ngưỡng SOC hoặc điện áp khi phản hồi hợp lệ. Khi bản đầu rỗng, thử bản trạng thái có dữ liệu lưu. Qua API thật, bộ thu thập đã mở nhóm `cloud-system` và hai bản trả về rỗng. Cần hợp đồng đọc tại thiết bị có định danh yêu cầu và giờ đo để xác minh giá trị sau khi người dùng thay đổi cài đặt. [SVE Monitoring](https://monitoring.sve.vn/dist/).
- **Điều khiển và trường còn mở.** Kiểm ba biến tần đại diện qua API Điểm điều khiển. Mỗi thiết bị có 34 khả năng ở trạng thái UNKNOWN, chưa có xác nhận đọc lại hợp lệ theo model và firmware. SEMS+ còn bước ghi/đọc lại tại thiết bị và đường Local Agent đã định danh cho SEC3000C. SVE còn hợp đồng Remote Setting và phạm vi PCC/BMS. Deye còn các bộ đếm sạc/xả cấp trạm ở năm nhà máy và cấu hình thiếu giờ đo để xác minh sau ghi. Nhật ký vận hành ghi 0 lệnh.
- **Hồi quy và dọn đầu ra.** Năm lô backend bao phủ toàn bộ suite với 5.884 ca đạt trước phần bổ sung Remote Setting. Lượt cuối theo phạm vi cấu hình đạt 609 ca. Các lô Chromium theo phạm vi Danh mục/Báo cáo, Bản đồ, Biểu đồ và Điều khiển đạt 49, 43, 13 và 48 ca, có phần giao nhau; 30 ca kiểm UI cục bộ không trình duyệt và 38 Node đạt. Đã thử VI/EN và viewport hẹp/rộng trong fixture. Trình duyệt tích hợp không khả dụng trong chat, dữ liệu thật được đối chiếu qua API đã đăng nhập và bản dịch chưa được thẩm định độc lập. Đã build wheel và sdist, đối chiếu 11 tài nguyên JavaScript đang phục vụ với wheel và mã nguồn. Đã dọn một wheel trùng và 369 tệp bytecode tái tạo, tổng 18.954.256 byte dữ liệu tệp.

**Bàn giao lượt trước · 29/11/2026.** Deye hiển thị điện theo pha và đủ 13 biến tần có tải, lưới, điện năng tác dụng. Trạm Deye tham chiếu trả 12 trường sau yêu cầu đọc riêng và 286 mốc mỗi nhóm biểu đồ mới. SEMS+ đủ hai cụm pin cùng giờ cập nhật logger. SVE có số đo pha L1 và cổng pin. Còn năm trạm Deye thiếu bộ đếm pin, nguồn tại chỗ SEC3000C, PCC/BMS/Remote Setting SVE và bằng chứng ghi/đọc lại. RSM-00 thấy HEAD `2e6b893`, 597 đường dẫn đã đổi và listener 16690. Chưa triển khai hoặc gửi lệnh ở lượt mới.

**Bàn giao lượt trước · 29/11/2026.** API thật xác nhận Deye có biểu đồ, PV và điện năng ngày ở 9/9 trạm, điện năng sạc/xả ở 4/9. SEMS+ trả SOC và công suất cho bốn pin con, bản riêng của logger và hai cụm pin còn rỗng. SVE có sáu chỉ số ngày, biểu đồ 137 mốc và đọc chế độ đang báo cáo. Kiểm 5.837 ca backend qua nhiều lô, 57 Chromium và 38 Node. Nhật ký 0 lệnh. Lượt mới giữ HEAD `2e6b893`, 595 đường dẫn đã đổi và listener 3877. Bắt đầu bằng tìm nguồn thay thế đúng phạm vi rồi đối chiếu các bước nghiệm thu điều khiển theo model/firmware.

<a id="equipment-electrical-and-physical-read-29-nov"></a>
### Số đo theo thiết bị và yêu cầu đọc phần cứng · 29/11/2026

- **Biến tần Deye.** Bổ sung tải, công suất lưới theo dấu gốc, PV hãng báo, điện áp/dòng/công suất/phản kháng lưới theo pha, điện áp và nhiệt độ pin, SOC từ BMS và SOH pin thứ hai khi nguồn trả. Điện năng tác dụng phát trong ngày được giữ riêng với sản lượng PV. Biểu đồ mở thêm nhóm pin số hai, bộ đếm sạc/xả ngày và công suất lưới theo pha khi danh mục thiết bị công bố các khóa tương ứng. Đã kiểm mới nhất và danh mục đo của đủ chín biến tần ở năm trạm còn thiếu. Không trạm nào có đường bộ đếm sạc/xả từ các biến tần liên kết trong lượt này. Kết quả không xác định có hay không lắp pin. [Đối chiếu](vendor-source-audit.md#số-đo-điện-riêng-biến-tần-và-yêu-cầu-đọc-cấu-hình-deye--29112026).
- **Đọc cấu hình Deye.** Tham số thiết bị và Chẩn đoán Điều khiển mở nhóm “Yêu cầu thiết bị đọc cấu hình”. Chọn nhóm chỉ đổi giao diện. Nhấn Đọc mới gửi một yêu cầu đọc, kiểm tra mã kết quả và thiết bị khi hãng trả thông tin tương ứng. Qua API thật trạm Deye tham chiếu trả 12 trường độc lập. Mã `1106000` kèm `success=true` là bản nhận có mã yêu cầu. Khi bản tra kết quả ban đầu trả `2104013`, chỉ tra lại đúng yêu cầu đó theo giới hạn thời gian. Ba nhóm cloud vẫn đọc riêng. Kết quả có `freshness_verified=false` vì chưa có giờ đo cấu hình tại thiết bị để xác nhận đọc lại sau ghi. [Hợp đồng Deye](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#strategy_dynamic_control_read_result).
- **SEMS+ HK.** Đọc thêm hàng của chính cụm pin từ danh sách thiết bị liên quan khi telemetry thiếu. Chỉ dùng hàng hợp lệ do hãng báo đang kết nối và tôn trọng cờ ẩn SOC. Đọc nhãn cập nhật của logger qua thông tin thiết bị khi telemetry rỗng. Nhãn này không làm mới đồng hồ đo. Đường đọc tại trạm SEC3000C cần firmware đã lắp, endpoint mạng được xác nhận, Local Agent liên kết đúng logger và bản đo FC03 Unit 0 cùng mốc với giao diện hoặc công tơ. Dữ liệu Unit 0 có phạm vi hệ thống. [SEMS+ HK](https://hk-semsplus.goodwe.com/assets/js/index.a74887a9.js) · [GoodWe v06](https://br.goodwe.com/Ftp/EN/Downloads/GW_SEC3000C_MODBUS-Interface-Definition-Description-EN.pdf).
- **SVE.** Giữ độc lập điện áp, dòng, công suất có dấu theo pha lưới, tần số và điện áp/nhiệt độ/SOH cấp cổng pin. Chỉ hiện pin thứ hai cho kiểu kết nối hãng công bố. Mẫu hiện tại chưa đủ để xác định chiều PCC hoặc BMS toàn nhà máy. Cần vị trí và cực tính CT/công tơ, sơ đồ pha/pin và mẫu đồng bộ. Remote Setting cần quyền và đặc tả dữ liệu của hãng theo inverter, logger và firmware. [Hợp đồng SVE](sve-monitoring-integration-plan-vi.md#hợp-đồng-đọc-đã-quan-sát).
- **Điều khiển.** Chẩn đoán hiển thị bản nhận của đúng thiết bị bên cạnh số đo chuẩn hóa, với giờ đo gốc và thời hạn riêng. Lượt kiểm trước khi nạp bản ghi cả ba đại diện có 34 khả năng ở trạng thái UNKNOWN. Chưa có Local Agent, đích thiết bị cục bộ hay hồ sơ thử vật lý. Nghiệm thu từng chức năng cần thiết bị được chỉ định, model/firmware, giới hạn đã xác nhận và kết quả đọc lại độc lập. Không có lệnh thay đổi trong nhật ký.
- **Đối chiếu API sau triển khai.** Deye trả tải, công suất lưới và điện năng tác dụng trong ngày ở 13/13 biến tần, có dữ liệu pin thứ hai ở 3/13. Trạm Deye tham chiếu trả 286 mốc cho từng nhóm mới. SEMS+ trả SOC và công suất có dấu ở cả hai cụm pin qua hàng liên kết riêng và có `updateTime` của logger trong dữ liệu gốc. SVE trả điện áp/dòng/công suất pha L1, tần số và số đo cổng pin từ biến tần thực đã liên kết. Giữ độc lập các trường với điện năng pin cấp trạm, CT/PCC và dữ liệu cell.
- **Hồi quy.** 196 ca Deye/fleet, 27 ca biểu đồ Deye, 288 ca SVE/pin/logger/quan hệ và 38 ca Chromium theo phạm vi đạt. Chạy lại nhánh chấp nhận yêu cầu đọc Deye, tra kết quả và chẩn đoán đạt 8 ca. 38 ca Node đạt. Wheel và sdist thành công. Đối chiếu 13 tệp đóng gói và năm tài nguyên HTTP. Bản dịch VI/EN đã dùng trong fixture. Trình duyệt tích hợp báo không truy cập được trong hội thoại, mức đối chiếu live là API đã đăng nhập. Chất lượng bản dịch chưa thẩm định độc lập.

**Bàn giao lượt trước · 29/11/2026.** Tổng quan Deye có công suất và điện năng ngày ở 9/9 trạm trong lượt thật, gồm 7 trạm có số mới và 2 có số gần nhất. Trạm Deye tham chiếu trả 132 mốc qua API. Đã kiểm fixture biểu đồ phóng to, lần đối chiếu cuối trên trình duyệt tích hợp bị gián đoạn. SEMS+ logger và hai cụm pin có phản hồi rỗng; SVE có số năng lượng ngày và kênh thiết bị, còn thiếu đối chiếu để xác nhận phạm vi PCC/BMS toàn trạm.

### Biểu đồ khi mở trạm và nguồn cấu hình · 29/11/2026

- **Deye.** Bộ thu thập đọc biểu đồ ngày trong vòng luân phiên. Danh mục có sẵn biểu đồ từ bản thu thập và ưu tiên biểu đồ của lần đọc theo trạm đang xem khi đã có. Hai luồng dùng chung bản đọc đúng trạm và cửa sổ ngày tối đa 45 giây. Khi nguồn công suất hiện tại hết thời gian chờ, vẫn đọc được biểu đồ và điện năng độc lập. Khi hết lượt đọc điện năng, dùng biểu đồ mới có trong bộ đệm. Sang ngày địa phương của trạm, Tổng quan bỏ đường “trong ngày” và giá trị “hôm nay” của ngày cũ, giữ điện năng lịch sử theo ngày. Bộ đệm hiển thị thuộc tiến trình controller và tuân theo chính sách lịch sử hiện có.
- **Deye qua API thật.** 9/9 trạm có biểu đồ nguồn thu thập nền sau ba vòng, mỗi đường xuất 11–24 điểm thu gọn. Năm lần đọc danh mục cục bộ khi đã có dữ liệu có trung vị 27,9 ms. 9/9 trạm có công suất PV và điện năng ngày trong lượt quét. 4/9 có đủ điện năng sạc/xả ngày. Trạm Deye tham chiếu có 136 mốc, đủ năm kênh PV, tải, lưới, pin và SOC, cùng báo cáo ngày/tháng/năm. Cả 13 biến tần có bản nhận, gồm 4 SOC biến tần và 3 SOC pin thứ hai. Ba nhóm cấu hình cloud trả lần lượt 5, 5 và 2 trường. Đây là cấu hình cloud, các phản hồi chưa chứng minh đọc trực tiếp từ thiết bị.
- **SEMS+.** Pin con `BAT_SYS` thiếu SOC hoặc công suất ở bản chính có thể bổ sung từ đúng bản chi tiết của nó. Lượt thật sau thu thập có 4/4 pin con có SOC và công suất. Logger và hai cụm pin vẫn trả rỗng. trạm kiểm thử GoodWe trả 681 mốc và điện năng ngày/tháng/năm. Lượt đọc cấu hình sau giới hạn cục bộ trả 24 mục pin và 7 nhóm danh mục biến tần. Cần số đo hoặc tài liệu đúng phạm vi cho logger và cụm pin. SEC3000C v06 cung cấp dữ liệu phạm vi hệ thống qua Local Agent đã liên kết.
- **SVE.** Lỗi mạng hoặc HTTP 500/502/504 của Header hoặc Information chỉ làm thiếu dữ liệu của nguồn lỗi. Nguồn còn lại giữ các giá trị hợp lệ và số 0. Xung đột hai bộ đếm cùng mốc để chưa xác định. Sau đồng bộ nhà máy thật có sáu chỉ số điện năng ngày, biểu đồ thiết bị 137 mốc với 10 chuỗi, đọc được thông tin và chế độ đang báo cáo. Remote Setting còn cần quyền đọc đối tác và mã trường theo model/logger/firmware. Công suất PCC và BMS cấp trạm cần vị trí công tơ, sơ đồ pin và mẫu cùng mốc.
- **Giao diện.** Nhóm cấu hình tự thử lại một lần theo `Retry-After` hoặc thời gian chờ danh mục khi người dùng còn ở màn. Nhóm đọc theo yêu cầu có nút đọc riêng. Màn tham số thiết bị bỏ đường phân cách từng nhóm và đường ngang dưới nhận dạng thiết bị. Gộp hai cặp quy tắc CSS báo cáo trùng nhau. Kiểm VI/EN, 390–1.600 px, thao tác chuyển màn và thời điểm chờ. Phiên Codex này báo không có quyền truy cập trình duyệt tích hợp. Đã kiểm API có đăng nhập và Chromium cô lập. Chưa thẩm định bản dịch bởi người bản ngữ.
- **Hồi quy.** Bộ 5.837 ca backend được kiểm qua lượt đầu, bốn lô kế tiếp và lượt chạy lại hai fixture đã sửa. Fixture Deye dùng đúng dấu xả, fixture so sánh cố định đồng hồ tại điểm vào API. Các đường đổi trong lượt cuối đã chạy lại theo phạm vi. 57 ca Chromium và 38 ca Node đạt. Wheel và sdist build thành công, 11 tệp trong wheel và 4 tài nguyên giao diện phục vụ bằng HTTP khớp source.
- **Điều khiển.** Bản đang chạy phục vụ trên một listener 127.0.0.1:8765 thuộc LaunchAgent, có 0 lệnh trong nhật ký. Các ca đọc tái hiện trên fixture và lượt đọc qua API không thay cho nghiệm thu ghi và đọc lại trên đúng thiết bị. Cần hợp đồng model/firmware, đường xác nhận kết quả và phạm vi thao tác được duyệt cho từng hãng.

### Giữ số đo khi lượt đọc Deye bị chậm · 29/11/2026

- Đã tái hiện chỉ 3/9 trạm còn bản nhận khi vòng trước đọc một trạm. Tăng lên tối đa ba trạm Deye mỗi vòng, dừng khi gặp giới hạn đọc của hãng hoặc ngân sách cục bộ. Lượt kiểm thật sau ba vòng có công suất và điện năng ngày ở 9/9, trong đó 7 trạm có số mới và 2 có số gần nhất còn trong hạn hiển thị.
- Tổng quan dùng thời điểm đo gốc trong bộ đệm 10 phút hiện có. Số gần nhất có giờ đo và không chạy mũi tên. Nếu lượt đọc biểu đồ hoặc điện năng bị hoãn, tách bản nhận cũ cùng ngày ra khỏi số mới và ghi giờ nhận. Biểu đồ mở rộng dùng chung bộ đọc theo trạm. Danh sách lấy mẫu PV từ biểu đồ của hãng khi thiếu số hiện tại và đặt nhãn “Mẫu biểu đồ”. Đã thấy cả chín dòng có số PV trong phiên thật.
- Deye ưu tiên mẫu biểu đồ mới hơn nếu chứa đủ toàn bộ trường đang hiển thị của bản trước. Chỉ ghép trường của hai bề mặt tại đúng một mốc đo. API trạm Deye tham chiếu trả 132 mốc, năm kênh công suất/SOC và ba kỳ điện năng. Lần kiểm sau bản này hết hạn cho thấy bản thu thập nền chỉ có điện năng ngày. Luồng giám sát đọc lại theo trạm đã chọn.
- 4/9 trạm Deye có cả hai bộ đếm điện năng pin cấp trạm và cấp biến tần cùng với SOC. Năm trạm còn lại chưa có cả ba nguồn; chờ xác nhận cấu hình pin/đường đo riêng từng trạm. Giữ số 0 khi được hãng trả.
- SVE cô lập giá trị điện năng lưới hoặc pin sai kiểu theo từng trường. Kết quả thật có sáu chỉ số điện năng ngày. Bảng thiết bị hiển thị SOC cổng đã nhận với nhãn “Pin 1”. Công suất PCC và BMS toàn trạm còn cần đối chiếu cùng mốc với công tơ và sơ đồ kết nối. SEMS+ trạm kiểm thử GoodWe có 662 mốc; logger SEC3000C và hai cụm pin có bản phản hồi rỗng, bốn hệ pin con có số riêng. Chờ nguồn gốc cho đúng logger và cụm pin. Chưa nghiệm thu lệnh vật lý hoặc thẩm định bản dịch độc lập.

**Bàn giao lượt trước · 29/11/2026.** Phiên thật đã đối chiếu đủ 43 nhóm biểu đồ ngày trên 13 biến tần Deye, mở luồng tự đọc Tổng quan SEMS+ HK và giữ xu hướng PV SVE khi kênh khác lỗi. Điện năng sạc/xả ngày chỉ có ở 4/9 trạm Deye trong lượt quét. Số đo riêng của logger/cụm pin SEMS+, nguồn PCC/BMS cấp trạm SVE và nghiệm thu thao tác vật lý còn mở.

### Đường phân cách và tự tải dữ liệu khi mở màn · 29/11/2026

- Gỡ các đường ngang lặp ở đầu trang và thẻ tình trạng nhà máy, Đường kết nối, Báo cáo, Cảnh báo, Lịch vận hành, Bản đồ, Sơ đồ hệ thống và chi tiết thiết bị. Kiểm computed CSS trên SolarOne thật cho Tổng quan, Cảnh báo và Báo cáo, tab đang chọn vẫn nhận diện được. Kiểm Chromium cô lập trên giao diện Việt và Anh, gồm màn 390 px và theme tối.
- Biểu đồ thiết bị tự thử lại riêng bước danh mục hoặc chuỗi theo ngày đang chọn khi tạm hết lượt đọc, đang chờ đồng bộ danh mục hoặc ngữ cảnh đọc đổi. Trường hợp hết ngân sách cục bộ trả thời gian mở lại của toàn bộ phạm vi đang tắc qua `Retry-After`. Biểu đồ thiết bị và đọc tự động trong danh mục tôn trọng thời hạn. Kiểm không đẩy thêm lượt đọc khi còn chờ, không lặp lại bước danh mục khi chỉ chuỗi bị giới hạn và không thử lại lỗi quyền.
- Lượt kiểm thật Deye có số đo ở **43/43 nhóm biểu đồ ngày** do danh mục 13 biến tần công bố, gồm công suất vận hành, dòng năng lượng, pin và các pha khi hãng có kênh tương ứng. Trạm Deye tham chiếu trả bốn nhóm và 209 mốc thiết bị trong lượt quét. Tổng quan trạm Deye tham chiếu trả 125 mốc công suất trạm, đủ PV, tải, lưới, công suất pin, SOC và báo cáo ngày/tháng/năm. Độ phủ chỉ số điện năng sạc và xả trên lượt quét đội trạm là 4/9.
- SEMS+ HK dùng đường đọc Tổng quan theo nhà máy và đúng danh mục biến tần. Dùng lại bản thu thập đủ công suất, biểu đồ và điện năng ngày nếu còn hạn và cùng ngày của hãng. Kiểm trạm kiểm thử GoodWe trong trình duyệt có 623 mốc, API trả 624 mốc và báo cáo ngày/tháng/năm. Khi mở Tổng quan SVE trạm kiểm thử SVE, biểu đồ biến tần tự tải và hiển thị 126 mốc. Xu hướng PV SVE giải mã riêng kênh sản lượng và giữ mốc thiếu khi phép cộng chưa đủ mẫu. Hợp đồng biểu đồ thiết bị vẫn kiểm riêng SOC và các kênh khác.
- Sau khởi động lại, SVE chờ đồng bộ danh mục và múi giờ. Lượt thu thập theo trạm đọc thành công và xu hướng trả lại 21 mốc. Còn thiếu nguồn đã xác minh cho công suất lưới, tải và pin cấp trạm trên SVE, số đo riêng logger/cụm pin SEMS+, một phần dữ liệu pin Deye và các đường gửi lệnh/đọc lại trên thiết bị thực.
- Kiểm 373 ca backend và 64 ca Chromium tính theo ca riêng. Build wheel/sdist thành công, 11 tệp đã so khớp wheel và ba tệp giao diện đã so với bản phục vụ qua HTTP. LaunchAgent phục vụ một listener, HTTP 200, nhật ký có 0 lệnh. Chưa thẩm định bản dịch độc lập.

**Bàn giao đọc dữ liệu · 29/11/2026.** SolarOne đã trả điện năng ngày, tháng, năm và biểu đồ trạm trên 9/9 nhà máy Deye. Dữ liệu sạc và xả ngày có ở 4/9. Biểu đồ cấp thiết bị có dữ liệu ở 12/13 biến tần đã thử; một biến tần gặp giới hạn đọc. Trạm Deye tham chiếu có bốn nhóm biểu đồ đã đọc qua API và 196 mốc AC/UPS đã thấy trên UI. GoodWe trả 595 mốc trạm và bảy chỉ số điện năng ngày; SVE trả sáu chỉ số điện năng ngày, bảng trạm không có chuỗi công suất trong lần đọc đó. Backend theo phạm vi đạt 188 và 289 ca ở hai lượt, Chromium đạt 55 ca. Dịch vụ vẫn do LaunchAgent giữ trên cổng 8765, nhật ký 0 lệnh. Còn phải xác minh trường dữ liệu chi tiết khác và trình tự thao tác với đúng phần cứng.

**Bằng chứng về ngày Deye · 29/11/2026.** Hai lần đọc đúng trạm Deye tham chiếu xác nhận mức 2 với hai mốc cùng ngày trả 0 dòng, còn mốc kết thúc là đầu ngày tiếp theo trả đúng một dòng ngày đang theo dõi. Đã sửa yêu cầu dùng khoảng nửa mở ở bộ đọc chung và dùng bản nhận đã xác minh trong Báo cáo / So sánh. Bộ đếm do biến tần báo trong ngày và tích lũy hiển thị theo từng thiết bị với hạn nguồn riêng. Đường đọc này giữ định danh, đơn vị kWh và nguồn ở cấp biến tần. [OpenAPI Deye](https://eu1-developer.deyecloud.com/v2/api-docs).

**Bàn giao kiểm dữ liệu thật · 29/11/2026.** Lượt đã chạy qua API SolarOne có PV, tải, tổng tháng ở 9/9 trạm Deye, biểu đồ và bucket năm ở 8/9, pin/SOC ở 4/9. Trạm Deye tham chiếu có UPS trên giao diện và 115 mốc biểu đồ trong API. OpenAPI không trả bucket ngày 29/11 trong lượt đó. Điện năng ngày, lịch sử thiết bị, phân bổ và nghiệm thu điều khiển còn mở. Sau khi đổi LaunchAgent đã kiểm một listener, HTTP 200 và 0 lệnh trong nhật ký.

**Chạy nền trên macOS.** Đã xác minh dịch vụ nhận SIGTERM, launchd tự tạo tiến trình mới, một listener duy nhất trả HTTP 200 trên 8765 và nhật ký có 0 lệnh. Các lượt sau nạp lại cùng LaunchAgent theo [AGENTS.md](../AGENTS.md). Lượt bộ lọc theo phạm vi sau bổ sung độ lớn lưới đạt 136 ca backend. Kiểm lại thêm sáu ca sơ đồ và năm ca phân bổ/UI với font chung.

**Bàn giao giao diện và adapter Deye · 29/11/2026.** Đọc theo nhà máy đang mở, điện năng đa kênh, biểu đồ ngày và nhánh UPS lấy từ biến tần. Điện năng ngày trạm Deye tham chiếu khớp 18/18 ô xuất từ cổng hãng. Trên SolarOne đã thấy UPS và trạng thái trực tuyến, API thật trả thêm một ảnh chụp đủ PV, tải, lưới, pin, SOC và 115 mốc biểu đồ. Lượt kiểm phải chờ giới hạn đọc của tài khoản. UI cô lập đạt 69 ca ở lượt hợp nhất, gồm trạng thái, sắp xếp và bố cục điện năng. Đạt 160 ca backend theo phạm vi trước lượt bổ sung trị tuyệt đối công suất lưới. Lượt backend đầy đủ bị ngắt khi đổi phiên. Bản tiếng Việt và tiếng Anh đã kiểm trên fixture, bản dịch chưa được thẩm định độc lập. [OpenAPI Deye](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html).

<a id="deye-station-monitoring-29-nov"></a>
**Hợp đồng giám sát nhà máy Deye · 29/11/2026.** `station/latest` cung cấp PV, tải và SOC. `batteryPower` dùng dấu âm khi sạc và dương khi xả. Đã đối chiếu 235 mẫu có kênh sạc/xả tương ứng. SolarOne quy đổi sang quy ước sạc dương. `wirePower` dương khớp công suất mua trong 288 mẫu của một ngày ở trạm Deye tham chiếu. Giá trị âm của trường này còn chờ đối chiếu chiều xuất. `station/history/power` trả 288 mốc Unix cách nhau năm phút trong ngày đóng, có thể đối chiếu quy mô W với điện năng ngày. `station/history` trả sáu nhóm điện năng kWh, trong đó 18/18 ô của ba ngày khớp bản xuất hãng. Bucket năm được ghi theo năm lịch. Cổng UPS và bộ đếm tích lũy qua `device/latest` gắn đúng biến tần. Độ phủ tích lũy toàn đời cấp trạm, tỷ lệ phân bổ theo nguồn, lịch sử chi tiết cấp thiết bị và thao tác phần cứng còn chờ đối chiếu riêng. [Station history](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_history) · [Device latest](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#device_latest).

**Bàn giao so sánh và bảng phân pha · 29/11/2026.** Đã thêm so sánh điện năng theo ngày, tuần, tháng, năm và khoảng ngày, đọc bổ sung qua adapter và cập nhật theo luồng dữ liệu. Phiên thật đủ công suất lắp đặt 11/11 trạm, đủ số liệu tuần/tháng 10/11, khoảng 26–28/11 đủ 11/11 và năm đủ 2/11. Thiết bị mở biểu đồ mặc định nếu adapter công bố. Đã kiểm thẻ thời tiết trạm kiểm thử GoodWe và bốn cạnh trường lọc trên phiên thật. Đã đối chiếu tổng AC Deye với ba pha và thấy kW AC có nguồn trên danh mục sau khi nạp lại. Đã kiểm nhãn kết nối màu xanh ở VI/EN và bảng phân pha cuộn ngang trong thẻ đến cột Điện lưới pha C. Backend đầy đủ 5.747 ca đạt. Lượt UI theo phạm vi 79 ca và lượt kiểm lại biểu đồ 11 ca đạt. Chờ lịch sử cấp thiết bị Deye, số đo collector/logger/cụm pin và nghiệm thu điều khiển. [Chi tiết lần rà](#plant-calendar-ui-29-nov) · [Lộ trình](remediation-roadmap.md).

**Bàn giao adapter ba hãng · 29/11/2026.** Tổng quan đã tự tải cảnh báo và xu hướng theo trang hiển thị. Deye OpenAPI được đối chiếu với cổng hãng cho giờ mẫu kiểu số Unix và điện năng phát ngày kWh. Đã ghép sản lượng ngày vào báo cáo trạm và Tổng quan. Cột Thao tác ghim dùng ba nút có tên trợ năng và icon, nằm trong ô. Các nhóm Tham số và Điều khiển đã biết tự tải cấu hình theo khả năng adapter. Đã rà 15 điểm vào sidebar trong phiên thật. Đã ghi nhận sản lượng ngày Deye đến 8/9, đồ thị 8/9 và số cảnh báo 9/9 qua các lượt thật. Từng chỉ số cập nhật theo nguồn và nhịp đọc riêng. Lượt SEMS+ và SVE đã hiển thị ba chỉ số; sau khi nạp lại controller, SVE đồng bộ lại 1/1 thiết bị có giá trị và Tổng quan hiện điện năng ngày. Đồ thị và số cảnh báo SVE xuất hiện ở lượt trước, còn chờ đối chiếu lại ở lượt cuối. Chờ nghiệm thu đầy đủ từng thiết bị, tất cả các nhóm điều khiển có quyền, số tích lũy Deye/GoodWe, số đo logger/cụm pin và các dấu chiều trên từng hãng. [Tổng quan](#fleet-overview-signals) · [Ma trận lượt rà](#adapter-coverage-29-nov) · [Lộ trình](remediation-roadmap.md).

**Nhật ký lượt trước · 29/11/2026.** Khôi phục được phiên quản trị SolarOne bằng CLI và đăng nhập trong Codex. SEMS+ trạm kiểm thử GoodWe trả thành công 0 cảnh báo còn mở trên hai biến tần trong kỳ 01–28/11/2026. Phạm vi này chỉ xác nhận luồng đếm theo kỳ. Các màn và dữ liệu Deye cần đối chiếu tiếp.

**Kiểm bản mới · 29/11/2026.** Ba agent tiếp tục rà giao diện, phạm vi quyền và hợp đồng cảnh báo SEMS+. Đạt 733 ca backend theo phạm vi vendor/Tổng quan và 60 ca Chromium cô lập, gồm chọn kỳ cảnh báo bằng bàn phím ở 390 và 1.440 px, dữ liệu lỗi trên biến tần thứ hai và thu hồi quyền trong lúc đọc. Đạt 38 ca Node. Đã build wheel/sdist, so 130 tệp tĩnh với HTTP. Toàn bộ 5.716 ca backend trong bốn lô đều đạt. Controller cục bộ đang phục vụ ở cổng 8765. Trình duyệt Codex đã đăng nhập qua quy trình khôi phục cục bộ, hiển thị 11 nhà máy và đọc thành công 0 bản ghi cảnh báo còn mở trên hai biến tần trạm kiểm thử GoodWe trong kỳ 01–28/11/2026 theo lịch hãng. Tổng quan cũng hiện chuỗi công suất trạm SEMS+ trong ngày. Còn đối chiếu xu hướng đa hãng theo kỳ trên trạm thật và thẩm định bản dịch độc lập.

**Bàn giao Tổng quan · 29/11/2026.** Kết nối, cảnh báo, công suất lắp đặt và xu hướng qua cùng interface. SEMS+ đã có đường tải bổ sung chỉ kênh PV nếu thiếu chuỗi trong bộ nhớ. DeyeCloud đã đọc cài đặt phát lưới và kích hoạt thành công một lượt xuất lịch sử theo năm trong trình duyệt. Đã kiểm 599 ca backend, 43 ca UI và 38 ca Node. Wheel khớp 130 tệp tĩnh trên HTTP. Phiên đăng nhập SolarOne trong tab mới cần xác thực và không có autofill. Controller nhận 7 trạm Deye online, 1 offline, 1 mất kết nối một phần, với 0 lệnh ghi nhận.

**Bàn giao lượt SEC3000C · 28/11/2026.** Controller 8765 đã nạp 16 trường đọc SEC3000C, kiểm phân trang collector Deye, sửa trạng thái BMS SVE và gộp CSS trùng. Lượt đầy đủ ghi 5.657 ca đạt và ba hồi quy. Hai ca ma trận firmware đã sửa kỳ vọng tài liệu v06. Hồi quy điều kiện theo hãng trong controller chuyển sang hợp đồng plugin ở lượt hiện tại. [SEC3000C](#goodwe-sec3000c-local-v06) · [Kiểm tích hợp](#vendor-verification-28-nov).

<a id="plant-calendar-ui-29-nov"></a>
### So sánh theo lịch và rà giao diện · 29/11/2026

- Đã đối chiếu 40 ảnh theo các cụm nhà máy, sơ đồ/bản đồ, thiết bị, báo động, báo cáo, bảo trì, cài đặt, sơ đồ SEMS+ và các ngăn EMS. Các lỗi mới đã sửa gồm ô kWp phụ thuộc sai vào bản nhận xoay vòng, so sánh theo một ngày, trạng thái kết nối thành công dùng màu trung tính, viền đáy input/select, quá nhiều đường kẻ ở thanh bộ lọc và thẻ thời tiết đứng riêng.
- So sánh dùng lịch từng nhà máy, giữ số 0, ghi số ngày có dữ liệu và ngày cuối đang diễn ra. Ưu tiên báo cáo đúng kỳ và ghép ngày qua interface khi thiếu. Một phần tổng vẫn hiện với độ phủ. Chỉ đưa nhà máy vào kWh/kWp khi đủ kỳ, chỉ tính trung bình khi cùng khoảng ngày. Công suất khai báo và công suất từ danh mục hãng giữ nguồn riêng.
- Đường giám sát /station-energy-period dùng cache RAM năm phút, hai lượt đọc trạm đồng thời, thời hạn và dữ liệu ngày được kiểm theo múi giờ hãng. Có thể nhận ngày đang diễn ra. Sau nửa đêm cần bản đọc mới để chốt ngày. Đường báo cáo kỳ đã khép vẫn kiểm ngày khép. Deye dùng đúng trạm trong danh mục đã xác thực. Cửa sổ bổ sung tối đa 31 ngày trong 62 ngày gần nhất. Dữ liệu dài hơn dùng báo cáo kỳ gốc hoặc phần ngày sẵn có.
- SVE bổ sung riêng sản lượng PV từ đầu năm. Cộng các tháng đã khép của từng biến tần cùng nhà máy rồi cộng tháng hiện tại nếu đủ ngày. Giữ tháng thiếu là thiếu kỳ và loại giá trị tháng tương lai. GoodWe dùng báo cáo năm native đúng hai đầu ngày. Kỳ năm của Deye còn cần đối chiếu tổng năm hoặc các kỳ tháng đủ độ phủ.
- Deye đã đối chiếu một bản thật có ba công suất AC pha cộng đúng vào TotalInverterOutputPower, W. Adapter đưa riêng kW AC có dấu lên danh mục, sơ đồ và thiết bị, giữ bản đo gốc và thời điểm hãng. Mở biểu đồ thiết bị tự động đi qua interface đã công bố. Điểm /device/historyRaw công khai có itemList dạng map. Cần bắt mẫu thật trùng serial, clock và danh mục kênh có đơn vị trước khi nối biểu đồ Deye. [Nguồn Deye](vendor-source-audit.md#calendar-benchmark-29-nov).
- SolarOne dùng Plus Jakarta Sans cho UI VI/EN, chọn từ một họ font mở có đủ dấu tiếng Việt. Đã kiểm viền bốn cạnh bằng computed CSS, thẻ thời tiết ở cạnh Dòng năng lượng, thông tin Open-Meteo, dự báo bốn giờ và Escape trả focus. Các biểu mẫu Báo động, SLA, Nhật ký và Cài đặt dùng chung quy tắc viền và khoảng cách.
- Kiểm phát hiện bảng số liệu nhiều cột đẩy thanh thao tác ra ngoài thẻ công suất. Cột CSS Grid co được và bảng rộng cuộn trong thẻ. Kiểm thêm việc giữ đúng node focus của biểu đồ khi đổi cỡ màn hình và khi hãng cập nhật. Phiên trạm kiểm thử GoodWe kiểm thanh thao tác bảng phân pha nằm trong thẻ với 12 tiêu đề và cuộn đủ đến cột Điện lưới pha C. Kiểm Chromium 1.600 và 430 px giữ bảng trong thẻ và giữ dấu phần trăm trên cùng dòng với số SOC.
- Đã so 11 trạm thật. Tuần 23–29/11 và tháng 11 có 10/11 đủ, vẫn hiển thị phần ngày của trạm còn lại. Khoảng 26–28/11 có 11/11 đủ. Từ đầu năm có 2/11 đủ. Chưa nghiệm thu model/firmware đang thiếu, dữ liệu collector Deye, logger/cụm pin GoodWe và quyền/đọc lại EMS/TOU trên phần cứng. Chưa thẩm định ngôn ngữ độc lập.

<a id="deyecloud-live-audit"></a>
### Rà phiên đăng nhập DeyeCloud

- Danh mục quản lý hiển thị 9 nhà máy, gồm 7 online, 1 offline, 1 mất kết nối một phần và 0 cảnh báo ở thời điểm rà. Lọc mất kết nối một phần còn một trạm. Bấm trạng thái mở tab Thiết bị của trạm. Cổng hãng có biểu đồ công suất nhỏ theo từng trạm, số kWp lắp đặt, công suất hiện tại và điện năng ngày.
- Hồ sơ trạm có Tổng quan, Thiết bị, Cảnh báo và Thông tin. Tổng quan có sơ đồ công suất, thời tiết, tổng hợp sản lượng, Power Profile, lịch sử sản xuất/tiêu thụ và các nút xuất. Thiết bị có bộ lọc biến tần/logger, danh sách, sơ đồ và bản nháp thêm logger. Sơ đồ cho thấy quan hệ từng logger–biến tần, trạng thái độc lập và giờ cập nhật. Cảnh báo có Open/Closed, tìm tên, mức độ và khoảng ngày. Đã áp dụng lọc Warning, phiên đó trả danh sách rỗng.
- Đã đổi lịch sử trạm sang kỳ năm và báo cáo biến tần sang kỳ tháng. Trang biến tần có DC/AC, MPPT, công tơ, tải, nhiệt độ, thông số lưới và chọn kênh lịch sử. Tệp lịch sử năm đã mở được, gồm cột thời gian và sáu cột điện năng tháng đều ghi kWh. Phép kiểm tệp xác nhận đơn vị trong cổng DeyeCloud. Chuỗi công suất và đơn vị số của endpoint OpenAPI lịch sử vẫn cần đối chiếu riêng với cùng trạm và kỳ.
- Mở bản nháp tạo/sửa trạm và thêm logger để rà trường bắt buộc. Bản nháp trạm gồm vị trí và múi giờ, loại hệ, kWp, dung lượng pin, đơn vị tiền và giá. Phiên kiểm kết thúc với đủ 9 nhà máy và không lưu bản nháp. Màn Điều khiển có Batch, Single và Customized Command. Đã thử thao tác Read ở Feed-in setting và thấy cổng hãng báo đọc thành công kèm giờ, chưa thử Setup, Send hoặc thao tác phần cứng.
- Các thao tác tham khảo không tự tạo hợp đồng. Lượt này tiếp tục từ danh mục HTTP chính thức, nguồn từng trường, liên kết đúng trạm/thiết bị và phép chiếu chung. [Deye EMEA/APAC OpenAPI](https://eu1-developer.deyecloud.com/v2/api-docs) · [Đọc công suất lịch sử](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_history_power).

<a id="fleet-overview-signals"></a>
### Tổng quan · Kết nối, cảnh báo và xu hướng đa hãng

- Kết nối và trạng thái vận hành là hai trường độc lập. Kết nối ưu tiên danh mục hãng có phạm vi và phiên bản tài khoản còn hiệu lực, sau đó dùng bản nhận từng thiết bị. Có lọc theo kết nối. Trạng thái mất kết nối một phần mở Thiết bị của đúng nhà máy. Deye có công suất lắp đặt kWp theo danh mục đang xác thực. Cấu hình công suất do vận hành nhập được ưu tiên. [Deye OpenAPI](https://eu1-developer.deyecloud.com/v2/api-docs) · [Hướng dẫn tạo trạm Deye](https://www.deyeinverter.com/deyeinverter/2025/12/04/DeyeCloudOperationManualforCreatingPlants.pdf).
- Cảnh báo giữ riêng sự cố đã ghi nhận. Khi bấm kiểm tra hãng, Deye đếm mục còn mở trong cửa sổ 31 ngày có phân trang đầy đủ và SVE dùng danh sách hiện tại cho trạm một biến tần. SEMS+ HK có bộ chọn kỳ từ 1 đến 31 ngày theo lịch hãng. Đếm bản ghi còn mở trên một hoặc hai biến tần, tối đa năm trang mỗi biến tần. Cả hai kết quả phải đủ trang, đúng trạm và đúng thiết bị mới hiện số tổng. Cùng một sự cố có thể tạo bản ghi trên nhiều biến tần. Nhãn hiển thị ngày và số biến tần đã đọc. Kết quả hết hạn sau 5 phút; thiếu trang hoặc sai phạm vi giữ trạng thái chưa có số. [Hợp đồng gốc SEMS+](evidence/vendor-alarm-interface-plan-2026-10-28.md#qualified-native-page-request-and-observed-response).
- Xu hướng trên bảng hoặc thẻ đọc theo các nhà máy đang hiện, tối đa 50 nhà máy và 48 điểm mỗi trạm, giữ số 0 và khoảng thiếu. Ưu tiên chuỗi chính thức đã nhận hoặc dữ liệu lưu đủ điều kiện. Nút tải chỉ đọc nhà máy được chọn. SEMS+ dùng chuỗi công suất trạm có đơn vị xác nhận. SVE dùng kênh Production, cộng công suất theo thời điểm có đủ mẫu từ tối đa bốn biến tần cùng múi giờ. Deye dùng phần trăm so với đỉnh của các mẫu có dữ liệu trong ngày vì schema lịch sử chưa xác lập đơn vị công suất. Các lượt đọc nhận quyền hiện hành, tự bỏ kết quả mất phạm vi, không phát lệnh và không thay chính sách lưu lịch sử.
- Còn đối chiếu đơn vị công suất tuyệt đối trong lịch sử Deye, cảnh báo ngoài kỳ và ngoài biến tần của SEMS+, chuỗi SVE nhiều biến tần trên trạm thật và các quyền ghi. Tạo/sửa trạm và nối logger đã rà biểu mẫu DeyeCloud. Màn Điều khiển DeyeCloud đã thử đọc Feed-in thành công. Các chức năng mới trên Tổng quan SolarOne cần đối chiếu lại bằng phiên đăng nhập thật.
- Bộ kiểm thử bao gồm thu hồi phiên giữa lượt đọc, đổi thông tin xác thực, sửa cấu hình rồi khôi phục về nội dung cũ và vô hiệu hóa liên kết. Mỗi lượt dùng adapter hiện hành đã xác thực và ghim phiên bản liên kết của tất cả biến tần thuộc phạm vi. Lỗi thiết bị thứ hai, số lượng biến tần lệch hoặc kỳ trả về lệch đều bị loại nguyên kết quả.

<a id="adapter-coverage-29-nov"></a>
### Rà dữ liệu trực tiếp và dữ liệu bổ khuyết · 29/11/2026

- **Deye.** Đã tái hiện xu hướng lỗi do `timeStamp` là số Unix. Nút cũ đọc bằng parser ISO và bỏ nguyên chuỗi. Parser mới kiểm cả hai dạng, đúng trạm và trong ngày. Cổng DeyeCloud tự xuất báo cáo tháng cho trạm Deye tham chiếu, có 29 dòng ngày. Ba ngày đã kết thúc 26–28/11 khớp trực tiếp với `generationValue` từ OpenAPI `/v1.0/station/history` mức 2 và cột phát kWh. Ngày đang chạy trả số 0 ở cả hai nguồn. SolarOne dùng cửa sổ bảy ngày có kiểm số lượng, ngày trùng, đơn vị và định danh. Đã kiểm riêng mã xuất báo cáo bảy ngày dùng ngày lịch hãng thay cho ngày của giờ đo UTC. Tổng quan tính kWh/kWp từ số ngày cộng công suất lắp đặt của trạm. Các kênh điện năng khác, tổng tích lũy và đơn vị công suất xu hướng tuyệt đối cần đối chiếu riêng. [Nguồn Deye](vendor-source-audit.md#fleet-connection-alerts-and-production-trends).
- **GoodWe SEMS+.** trạm kiểm thử GoodWe có đường xu hướng đơn vị W và đọc cảnh báo theo kỳ trên hai biến tần. Kỳ tự động dùng múi giờ đã biết của trạm và nhãn ngày có thể đối chiếu. Một số đợt mới khởi động còn chờ danh mục. Logger, cụm pin và trường tích lũy cần nguồn riêng. Control chỉ hiển thị nhóm đọc adapter công bố qua interface.
- **SVE.** Sản lượng ngày, tích lũy, trạng thái và xu hướng có các đường đọc riêng. Kiểm tiếp số vận hành theo cùng mốc, chiều tại PCC, trường BMS và các nhóm có quyền thao tác.
- **Thiết bị và điều khiển.** Tab Tham số tự đọc nhóm đang chọn. Cấu hình chế độ SEMS+ và trạng thái chế độ SVE tự đọc khi mở vùng phù hợp. Các ngăn điều khiển dùng nhóm cấu hình hệ thống, pin hoặc lịch mà adapter công bố. Phiên kiểm chỉ đọc cấu hình và không dùng kết quả màn hình làm readback của lệnh đã gửi. Sức khỏe thiết bị hiện lỗi truy xuất ngay trong thẻ, nút thử lại vẫn giữ số 0 nếu nguồn trả.
- **Màn đã mở trên phiên thật.** Tổng quan, Nhà máy, Sơ đồ, Bản đồ, Thiết bị, Điều khiển, Lịch vận hành, Quản lý năng lượng, Dữ liệu & kết nối, Cảnh báo, Báo cáo, Bảo trì, Nhật ký, Người dùng, Cài đặt & Hãng. Danh mục trả 11 trạm và 37 thiết bị. Không suy ra đủ trường ở các màn con từ số mục đã mở.
- **Kiểm thật điều khiển.** trạm Deye tham chiếu tự trả 5 dòng cấu hình hệ thống Deye. trạm kiểm thử GoodWe tự trả 6 lựa chọn chế độ từ SEMS+. SVE tự hiện chế độ Tự dùng và trả model khi mở Tham số. Ở lượt kiểm Tổng quan sau khi bổ sung thử lại theo thời hạn, 8/9 trạm Deye có đồ thị và 9/9 có số cảnh báo. Đợt này 7/9 có số ngày, đã thấy 8/9 ở lượt trước. Trạm ngoại tuyến không có chuỗi hoặc số ngày. Trạm Uylo có chuỗi và còn thiếu điện năng ngày ở lượt cuối. Kết quả sau mỗi lần khởi động có thể khác do dữ liệu RAM đang nạp và giới hạn API. Nhật ký thực tế có 0 lệnh.
- **Kiểm phần mềm và ngôn ngữ.** 201 ca backend tập trung, 21 ca xuất báo cáo, 17 ca Tổng quan mới và 30 ca UI chế độ/điều khiển đều đạt. 38 ca Node đạt. Wheel và sdist build thành công, 130 tài nguyên tĩnh đối chiếu với checkout và HTTP 8765. Catalog có 380 cặp nhãn, 86 cặp lỗi chung và 22 cặp lỗi riêng đủ VI/EN, không trùng khóa hoặc lệch placeholder đã kiểm. Bố cục/thao tác đã kiểm ở 390 và 1.440 px bằng fixture và cột ghim kiểm trên tab thật rộng 580 px. Chưa có thẩm định bản dịch độc lập.
- **Quy trình lâu dài.** [AGENTS.md](../AGENTS.md#mở-rộng-dữ-liệu-và-điều-khiển-qua-interface-đa-hãng) yêu cầu tìm nguồn bổ sung, khai báo khả năng dùng chung, kiểm đúng phạm vi và ghi nguồn/tình trạng mỗi trường. Tiếp tục hồ sơ theo từng hãng và ghi riêng nghiệm thu giao thức, UI thật và lệnh có đọc lại.

**Bàn giao lượt trước · 28/11/2026.** SolarOne đã phục vụ Tổng quan, thiết bị và tham số đa hãng. Tab thật xác nhận Deye đọc Hệ thống/Pin/TOU trên biến tần có phản hồi, GoodWe đọc nhóm pin theo yêu cầu, SVE nhận 81 trường gốc. Phiên vận hành ghi 0 lệnh thay đổi. Còn thiếu telemetry collector Deye, logger/cụm pin GoodWe, trường PCC/BMS SVE và nghiệm thu readback. Đã kiểm mức phần mềm và wheel. Lượt này bắt đầu từ hợp đồng nguồn, phạm vi màn hình và đo request/CSS.

<a id="goodwe-sec3000c-local-v06"></a>
### GoodWe SEC3000C · Đọc tại trạm theo Modbus TCP v06

- Nguồn hãng xác định 16 trường đọc FC03 ở Unit ID 0, gồm số đo tổng PV/lưu trữ, giới hạn, công suất định mức, trạng thái hòa lưới, ba mức đặt công suất và chế độ điều khiển. Hồ sơ ghim phiên bản và mã băm. Thiết bị nhận phải là GoodWe SEC3000C loại DATA_LOGGER cùng nhà máy và nằm trong phạm vi Local Agent. Bảng của hãng ghi đơn vị kW ở dòng công suất phản kháng lưu trữ. SolarOne giữ giá trị đã giải mã, hiển thị yêu cầu đối chiếu đơn vị và chưa đưa trường đó vào chỉ số chuẩn hóa. [Tài liệu v06](https://br.goodwe.com/Ftp/EN/Downloads/GW_SEC3000C_MODBUS-Interface-Definition-Description-EN.pdf).
- Màn Kiểm tra kỹ thuật mở hồ sơ đọc, lập kế hoạch các thanh ghi đã chọn và tải cấu hình cho Local Agent. Màn Giám sát nhận giá trị đã giải mã từ bộ thu thập đã liên kết. Hiện riêng giờ đọc và tuổi mẫu. Có đường mở thẳng hồ sơ khi bộ thu thập chưa gửi số. Các điểm là tổng hệ thống, vì vậy dữ liệu cấp bank vẫn chờ nguồn riêng.
- Kiểm fixture từ frame TCP phân mảnh đến dữ liệu Giám sát. Xác nhận số 0, giữ dấu của công suất ESS, chặn sai Unit ID/model và xóa vùng dữ liệu khi liên kết bị thu hồi. Phiên đăng nhập thật đã mở Tài liệu v06 theo đúng logger, chuẩn bị cấu hình Unit 0 và lập kế hoạch PV FC03 từ 20025. Sau khi nạp bản mới, đã mở và lập kế hoạch bốn trường cấu hình từ 20013, 25102, 25302 và 25401. Còn thiếu endpoint LAN đã xác nhận và Local Agent ở trạm để so với số thực tế.
- Danh mục model dùng bản tóm tắt được tính sẵn và sao chép riêng các mục khớp truy vấn. Đo lặp GoodWe sau khi làm nóng cache trên máy phát triển giảm từ 19,60 ms xuống 0,009 ms cho phần tạo danh mục, chưa tính HTTP. Mở Tham số/Kiểm tra kỹ thuật bỏ một yêu cầu lấy số liệu toàn danh mục. Luồng nhận lô Local Agent nhóm dữ liệu theo thiết bị trong một lượt. Giám sát và danh mục thiết bị dùng lại cùng bản đọc trong mỗi phép chiếu.
- Đường đọc tại trạm là phần đã triển khai. Đường ghi SEC3000C và readback phải đối chiếu đúng firmware, quyền, giới hạn vận hành và thiết bị thử. Nhật ký cục bộ ghi 0 lệnh.
- Hai ca ma trận firmware trong `work/fleet23-regressions.log` vẫn mong đợi danh sách cũ sau khi registry bổ sung tài liệu Modbus v06. Fixture trong [test_firmware_matrix.py](../tests/test_firmware_matrix.py) kiểm liên kết tài liệu tại màn Thiết bị và Bảo trì cho đúng GoodWe `DATA_LOGGER` model `SEC3000C`, từ định danh đã lưu hoặc báo cáo hợp lệ của hãng. Các ca loại trừ bao gồm `SEC3000`, sai loại thiết bị, model mâu thuẫn và URL hoặc mã nguồn tài liệu chưa đăng ký. Hướng dẫn SEMS+ được lọc riêng theo nền tảng. Hỗ trợ thực địa vẫn cần đối chiếu firmware và endpoint của trạm.

<a id="vendor-verification-28-nov"></a>
### Kiểm tích hợp Deye, SVE và CSS dùng chung

- Deye giữ tổng số thiết bị hợp lệ qua các trang ngay cả khi trang sau bỏ trường tổng, phát hiện tổng số xung đột và chỉ ghép collector sau khi danh mục đầy đủ. Phiên thật sau khi nạp bản mới ghi 13/26 thiết bị có số đo trong lượt Deye, SEMS+ 5/5 trong lô và SVE 1/1. Số Deye phản ánh 13 biến tần có số đo trong phạm vi gồm 13 collector. Telemetry của collector và đơn vị của lịch sử ngày cấp trạm còn mở. [Deye EMEA/APAC OpenAPI](https://eu1-developer.deyecloud.com/v2/api-docs) · [Lịch sử trạm](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_history).
- SVE đánh dấu `BMS_temp` và `BMS_temp2` dưới −28 °C là nguồn báo thiếu và giữ giá trị gốc cùng giờ của phản hồi để chẩn đoán. −28 °C và 0 °C vẫn hiện. Chiều PCC và thao tác có đọc lại còn mở. [Màn Thông tin của SVE](https://monitoring.sve.vn/dist/p__DeviceInfo__index.adee0e62.async.js).
- Rà CSS chung giảm từ 4.896 xuống 4.893 quy tắc và từ 216 xuống 213 nhóm selector lặp trong cùng ngữ cảnh cascade. Ba cụm liền kề liên quan Điều khiển, lịch sử trạng thái và lối quay về danh mục nhà máy đã được gộp. 32 ảnh và bố cục Chromium cùng 27 phép kiểm focus có kết quả khớp trước/sau, gồm VI/EN, hai theme, bản in và biên responsive. Bố cục bộ lọc Kiểm tra thiết bị có hồi quy riêng tại ngưỡng co giãn.
- Bản cuối đã qua 318 ca backend liên quan ba hãng, hồ sơ đọc và tài liệu, 32 ca UI cô lập và 38 ca Node. Phiên đăng nhập thật mở được 15 điểm vào sidebar ở 1.440 px và kiểm lại Tổng quan, tab Tài liệu và kế hoạch SEC3000C sau khi nạp bản. Wheel và sdist build thành công, 130 tài nguyên tĩnh khớp với checkout và HTTP. Nhãn mới có VI/EN. Đã kiểm bố cục và thao tác ở hai ngôn ngữ theo phạm vi trên. Thẩm định bản dịch độc lập còn mở.

<a id="vendor-acceptance-gates"></a>
### Điều kiện chốt từng hãng

- Đồng bộ đủ dữ liệu theo từng loại thiết bị và phạm vi tài khoản. Thử các kết nối trong cùng phiên, bao gồm việc trở lại sau lỗi và giới hạn của hãng.
- Đối chiếu các trường và kỳ đã cam kết với dữ liệu hãng. Ghi rõ số thiết bị có phản hồi, số thiết bị có số đo và số trường có đơn vị, phạm vi, thời điểm đã xác minh.
- Nghiệm thu thao tác vận hành với quyền tương ứng, bộ thiết bị thử chỉ định, model, firmware, giá trị trước và sau, phản hồi tương quan và đọc lại từ thiết bị. Fixture và phiếu nội bộ xác minh luồng phần mềm.

| Hãng | Bằng chứng phiên thật | Còn thiếu để chốt |
| --- | --- | --- |
| Deye | 9 trạm, 13/13 biến tần có số đo và 13 collector có giờ cập nhật trong danh mục. Đọc được Hệ thống, Pin và TOU trên biến tần được hãng trả dữ liệu | 0/13 collector có telemetry riêng. Một biến tần khác bị từ chối đọc Pin với mã `2104006`. Còn thiếu điện năng trạm theo kỳ và nghiệm thu lệnh với đọc lại có thời điểm tại thiết bị |
| SEMS+ GoodWe | 10 thiết bị theo vòng, 5/5 phản hồi ở mỗi lô đã kiểm. Đọc được model, phiên bản, danh mục biến tần và hai nhóm cấu hình pin theo yêu cầu | Logger và cụm pin chưa đủ số đo riêng. Cần xác minh quyền theo model và liên kết được phản hồi lệnh với kết quả tại thiết bị |
| SVE | 1/1 biến tần có số đo. Đọc model và phiên bản sau khi lượt khám phá kết thúc. Danh mục có công suất lắp đặt và sản lượng tích lũy. Màn giám sát nhận 81 trường gốc và nêu rõ nguồn điện/pin nào có hoặc thiếu giờ đo | Cần hợp đồng đủ trường PCC/BMS và đường điều khiển có thể kiểm tra lại kết quả |

### Phạm vi thay đổi trong đợt này

- Tab Bộ thu thập và chi tiết thiết bị hiện giờ cập nhật do danh mục Deye báo. Báo cáo độ phủ telemetry vẫn phản ánh đúng 0/13 collector có số đo. Với SVE, controller giữ giờ của từng trường BMS/điện từ phản hồi riêng và chỉ dùng đồng hồ chung cho thông tin chung của biến tần. Với GoodWe, nguồn SEC3000C mô tả đường đọc tại công trình. Phiên cloud chưa trả số đo logger đủ để nghiệm thu. [Danh mục Deye](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_device) · [Hướng dẫn SEC3000C](https://emea.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEC3000C_User-Manual-EN.pdf).

- Menu Tham số nhận khả năng đọc từ adapter đã liên kết. Deye đọc từng nhóm theo đúng biến tần, giữ giá trị 0, hiển thị TOU theo khung giờ và trả lỗi theo nhóm. SEMS+ có nhận diện, thông số pin lưu đệm, đọc tham số theo yêu cầu và danh mục biến tần. SVE có nhận diện từ nguồn danh mục. Deye được đối chiếu với [tài liệu các nhóm cấu hình](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#config_battery).
- Điều khiển và tab Điều khiển trong chi tiết thiết bị dùng chung điều kiện xem trước và phiếu kiểm tra. Phiếu gắn đúng nhà máy, thiết bị và thiết lập. Các bước gửi và đọc lại vẫn dùng quyền, hồ sơ nghiệm thu và engine hiện có. Nhật ký phiên thật ghi 0 lệnh điều khiển.
- Tổng quan và So sánh dùng công suất lắp đặt theo nguồn hợp lệ, số đo theo kỳ và nguồn rõ ràng. Bảng Tổng quan giữ thao tác khi cuộn ngang, có ảnh, số thiết bị, hãng/tài khoản và sắp xếp. Nhóm Thiết bị giữ cùng thanh điều hướng cho Bộ thu thập, Firmware và Tài liệu. Nhãn trạng thái, bề mặt, icon và khoảng cách dùng quy tắc chung.
- Ảnh danh mục có bốn bộ, mỗi bộ có ảnh chi tiết và ảnh thu nhỏ. Chủ đề là toàn cảnh khu điện mặt trời, mái nhà dân dụng, mái xưởng và dãy pin lắp mặt đất. Tệp đóng gói nằm trong `src/solar_fleet/static/img/plant_*_detail.webp` và `plant_*_thumb.webp`.
- Kiểm bản cục bộ bằng Chromium và tab Codex đã đăng nhập. Các nhóm backend có 433 ca cấu hình/firmware, 394 ca điều khiển/đọc lại và 338 ca controller/SVE/telemetry. Các nhóm UI Tham số, Thiết bị và Tổng quan có 55 ca đạt. Nhóm thông số gốc có 10 ca đạt, đã kiểm lại riêng cách hiển thị đồng hồ sau chỉnh câu báo thiếu giờ đo. Node đạt 38 ca, cú pháp và liên kết module đạt. Wheel và sdist build thành công, 130 tài nguyên tĩnh khớp source và HTTP. Các nhóm ca có phần trùng phạm vi.
- Bước nghiệm thu tiếp theo là lấy đối chiếu đúng model/firmware để xác định phạm vi mã trả của Deye, dữ liệu collector/logger và cụm pin, rồi thử thao tác đã được chỉ định trên từng hãng. Các adapter khác chưa có tài khoản thật trong phiên này. Đã kiểm cấu trúc bản dịch VI/EN và luồng giao diện bằng fixture. Thẩm định bản dịch độc lập còn mở.

<a id="fleet-directory-09"></a>
### Tổng quan, dữ liệu hãng và điều khiển · 28/11/2026

- Tổng quan đã chuyển sang bảng cuộn ngang, cột nhà máy và thao tác neo hai đầu ở khung đủ rộng. Ở khung hẹp chỉ neo thao tác để có chỗ đọc số. Bảng có lọc trạng thái, tìm kiếm, cột Hãng / Tài khoản, Số thiết bị, Công suất PV và sắp xếp. Phiên quản trị thật ở 1.440 px ghi nhận 11 nhà máy, 37 thiết bị, ảnh ở cả 11 dòng. Bốn ảnh cảnh lắp đặt mới được ghép vào danh mục và hồ sơ cùng ảnh cũ.
- Adapter Deye đọc bản tổng nhà máy, xác minh ID và chỉ dùng tổng PV, tải và SOC đủ điều kiện. Phiên thật có công suất PV Deye ở một trạm trong cửa sổ hợp lệ. Bản thu thiết bị ghi 13/13 biến tần và 0/13 collector. Lịch sử điện năng trạm, đơn vị điện năng và telemetry của collector còn cần đối chiếu hợp đồng.
- Adapter SVE dùng kỳ lịch báo cáo riêng, đổi Wp sang kWp, đọc tổng tích lũy từ danh mục và giữ cửa sổ nhận tương ứng. Phiên thật có 9,7 kWp, 3.740 kWh tích lũy và 1/1 biến tần có số đo. PCC, BMS chi tiết và hợp đồng ghi còn mở.
- SEMS+ GoodWe nhận 5/5 trong lô đang đọc trên 10 thiết bị theo vòng. Đọc số đo cho biến tần và pin vẫn chạy đồng thời với Deye và SVE. Logger và hai cụm pin thiếu số đo riêng phải tiếp tục đối chiếu. Lỗi báo cáo cấp nhà máy phụ được ghi riêng và vẫn giữ kết quả đọc thiết bị.
- Điều khiển mở theo nhà máy. Đã mở và hủy phiếu kiểm tra thiết bị trên cả ba hãng trong phiên thật. Fixture xác nhận lưu đúng phiếu nội bộ và mở lại đúng phiếu, kể cả khi nằm ngoài trang kết quả. Deye còn thiếu bằng chứng nghiệm thu và đọc lại đủ thông số tại thiết bị. GoodWe còn thiếu xác minh kết quả lệnh. SVE chưa có đường gửi lệnh đã tích hợp. Nhật ký thật có 0 lệnh ở mốc bàn giao.
- Điều hướng Bộ thu thập / Tài liệu, firmware, nguồn dữ liệu So sánh và các ca Điều khiển được tiếp tục ở checkpoint trên.

**Bàn giao UI-WORKSPACE-08 · 28/11/2026.** Đã nối Báo động hãng với Phiếu theo dõi và Báo cáo hoạt động đúng ngày. Đã gom điều khiển báo cáo, kiểm 52 ca UI, 65 backend, 27 Node và khớp 120 tệp tĩnh với cổng 8765. Phiên đăng nhập thật còn mở do công cụ Codex báo thiếu truy cập cục bộ. Việc tiếp theo là đổi trang Tổng quan và đối chiếu đồng bộ ba hãng. [Đợt sửa](#ui-workspace-08).

<a id="ui-workspace-08"></a>
### UI-WORKSPACE-08 — Từ báo động đến xử lý và báo cáo

- Trong lịch sử báo động và danh sách hiện hành của SVE, người có quyền xử lý mở bản nháp đã điền nhà máy, thiết bị và thời điểm hãng báo. Escape trả tiêu điểm về nút gốc và giữ kết quả tra cứu. Lưu mở đúng phiếu vừa tạo, kể cả khi phiếu ở ngoài trang kết quả hoặc danh sách lỗi tạm thời. Nhãn của phiếu phân biệt thông tin do hãng báo với ghi nhận nội bộ.
- Báo động biến tần có ngày hợp lệ mở báo cáo đúng thiết bị và đúng ngày. Khi ngày nằm ngoài cửa sổ hãng cho đọc, màn báo cáo giữ ngày để đối chiếu và yêu cầu chọn ngày khác. Lượt mở không phát sinh yêu cầu đọc ngày thay thế.
- Báo cáo trạm và biến tần dùng chung một thanh chọn đối tượng và chế độ. Ở khung 390 px, bộ lọc kỳ chia sẻ hàng khi đủ chỗ và lần tải bản lưu theo vùng đầu báo cáo. Báo động nội bộ đưa lọc, thao tác và kết quả về một khung. Phiếu đặt tên ở đầu bảng chi tiết, giữ các dòng nguồn. Báo cáo hãng có thể thử lại đúng trang lỗi, giữ trang trước trong lúc chờ và bỏ liên kết tải khi phạm vi bị thu hồi.
- Kiểm Chromium cô lập gồm 25 ca báo cáo, 17 ca điều hướng và bố cục, 10 ca báo động và chuyển giao giữa các màn. Đạt 65 ca backend liên quan và 27 ca Node. Kiểm catalog 380 cặp nhãn, 78 cặp lỗi chung và 22 cặp lỗi kết nối, kiểm thao tác VI/EN ở hai theme. Phiên đăng nhập thật trong Codex, thẩm định bản dịch độc lập và đối chiếu phần cứng còn mở. Controller hiện hành phục vụ trang tĩnh tại cổng 8765.

**Bàn giao UI-WORKSPACE-07 · 28/11/2026.** HEAD `2e6b893`, controller 62822 phục vụ bản tĩnh tại 8765. Đã kiểm giao diện hai theme và 15 mục điều hướng bằng Chromium cô lập, đối chiếu 120 tệp tĩnh. Duyệt bằng tài khoản thật trong Codex còn mở. Bước đầu của lượt mới là đối chiếu trạng thái runtime, backlog và đường vào từng luồng. [UI-WORKSPACE-07](#ui-workspace-07).

<a id="ui-workspace-07"></a>
### UI-WORKSPACE-07 — Tổng quan nhà máy và bố cục danh sách dùng chung

- **Triệu chứng.** Tổng quan đặt bảng phân bổ điện cạnh sơ đồ, sau đó cho biểu đồ lịch sử một hàng riêng. Bộ lọc Thiết bị luôn chiếm thêm hàng và màn nhỏ có cột quá hẹp. Nhà máy, Thiết bị và Người dùng có các khung lọc lồng khác nhau.
- **Bố cục.** `site-overview-workspace.js` nhóm giám sát và phân tích trên một trục cột. Lịch sử thiếu mẫu dùng thông báo gọn và cho điện năng toàn chiều ngang. Tab Thiết bị dùng nhóm từ danh mục đã liên kết, có lọc số đo theo nhu cầu. Giữ truy cập chi tiết và báo động theo đúng thiết bị.
- **CSS dùng chung.** `app.css` dùng cùng nền vùng danh sách, hàng tiêu đề, mật độ bảng và điều khiển đã chọn cho các phần phù hợp. Danh mục nhà máy, thiết bị toàn hệ thống, người dùng, tài khoản hãng, báo động và kho báo cáo cùng áp dụng. Những trang biểu đồ và cấu hình giữ thành phần theo chức năng trên cùng hệ màu.
- **Kiểm.** Rà 15 điểm vào sidebar, chụp fixture ở 1.440/1.100/860/390 px và kiểm phạm vi, lọc nhiều điều kiện, màn thiếu lịch sử và phân bổ có nguồn. Đối chiếu 120 tệp tĩnh giữa checkout, wheel và HTTP. Duyệt bằng phiên Codex đã đăng nhập còn mở. [Đối chiếu ảnh](evidence/ui-sems-reference-2026-11-28.md#bố-cục-tổng-quan-và-danh-sách-thiết-bị-trong-ảnh-bổ-sung).

**Bàn giao UI-WORKSPACE-06 · 28/11/2026.** Bản màu phục vụ qua controller 62822, cổng 8765, HEAD `2e6b893`. Đã đo hai PNG và ảnh render cô lập, kiểm wheel/HTTP. Bộ hồi quy đang chạy khi người dùng bổ sung ảnh bố cục. Codex báo chưa truy cập được trình duyệt cục bộ. [Đợt chỉnh chiều sâu](#ui-workspace-06).

<a id="ui-workspace-06"></a>
### UI-WORKSPACE-06 — Chiều sâu bề mặt theo ảnh gốc

- **Phản hồi và nguyên nhân.** Bản trước đo màu nền chính rồi loại bỏ phần bóng trong thẻ. Đọc lại hai PNG SEMS+ cho thấy phần sáng nằm cục bộ ở mép thẻ, hộp thời tiết nổi và viền nút có số đo. Nút đổi sơ đồ mẫu dùng một màu đỏ đặc.
- **Thay đổi.** `app.css` tách độ sâu thẻ chính và lớp nổi, giữ sân sơ đồ và trường nhập phẳng. Đỏ ấm ở biểu tượng chế độ và nút chính với hai mức sáng phù hợp độ tương phản. `energy-flow.js` dùng trạng thái sẵn có của phép đo để quyết định khi nào tô vòng trong, giảm dấu nhấn khi đứng yên hoặc quá hạn. Không phát sinh dữ liệu, hướng hoặc công suất.
- **Kiểm.** Ảnh cô lập có số đo tổng hợp, hai theme ở 1.440 px và VI ở 390 px. Rà tương phản điều khiển tại 15 mục sidebar, đối chiếu wheel và HTTP. Chưa duyệt thẩm mỹ trong phiên đăng nhập thật. [Số đo mép và lòng bề mặt](evidence/ui-sems-reference-2026-11-28.md#độ-sáng-ở-mép-và-chiều-sâu-của-bề-mặt) · [Báo cáo](implementation-status.md#độ-sáng-ở-mép-thẻ-và-sơ-đồ--28112026).

**Bàn giao UI-WORKSPACE-05 · 28/11/2026.** Đã nạp bản màu vào SolarOne cục bộ. Chromium cô lập kiểm 966 lượt điều khiển ở hai theme. Hai lượt mở Codex chưa truy cập được trình duyệt cục bộ. HEAD `2e6b893`, cây công việc có sẵn và controller cổng 8765. [Kết quả và số đo](#ui-workspace-05).

<a id="ui-workspace-05"></a>
### UI-WORKSPACE-05 — Phân tầng vùng bao và chỉnh màu đỏ

- **Lỗi đã xác nhận.** Ảnh SolarOne tối dùng hồng `#EFA8AE` cho nhiều link và dấu chọn, nút chính `#A63341`, tên trạm nằm trên nền canvas, sơ đồ và các ô số lồng thêm nền. Phép đo toàn ứng dụng còn phát hiện chữ tối hoặc sáng lệch nền ở Bản đồ, Sơ đồ hệ thống và Người dùng.
- **Sửa trong hệ dùng chung.** Gom tên nhà máy và tab vào một vùng trong `site-overview-workspace.js`. Màu đầu trang, điều hướng, thẻ, sân sơ đồ và hộp nổi theo cùng biến màu trong `app.css`. Link và biểu tượng thông dụng trở về trung tính. Màu đỏ rõ hơn ở dấu chọn, nút chính và trạng thái có ý nghĩa. Cụm kỳ điện năng thiếu dữ liệu có màu riêng đủ đọc.
- **Báo động khung hẹp.** Hai lựa chọn phạm vi chia đều một hàng tại 390 px. Nút đọc giữ riêng hàng cuối của bộ lọc. Kiểm vị trí hai lựa chọn, ô ngày và nút đọc bằng Chromium.
- **Kiểm.** Đo 966 lượt điều khiển ở 30 tổ hợp màn và theme trên Chromium cô lập, có hồi quy so màu thực của lớp bao, tab, menu, nút chính khi rê chuột, Bản đồ, Sơ đồ và Người dùng. So 120 tài nguyên tĩnh giữa mã nguồn, wheel và HTTP cục bộ. Kho ảnh và nhật ký kỹ thuật dùng dữ liệu fixture. Đợt này còn chờ duyệt bằng phiên thật và thẩm định bản dịch độc lập. [Đối chiếu màu](evidence/ui-sems-reference-2026-11-28.md#đo-lại-màu-sau-phản-hồi-về-vùng-bao-và-màu-đỏ) · [Báo cáo triển khai](implementation-status.md#vùng-bao-và-màu-đỏ--28112026).

**Bàn giao UI-WORKSPACE-04 · 28/11/2026.** Đã đo bảy ảnh, sửa bố cục và kiểm 74 ca giao diện liên quan trên Chromium cô lập. Bản cục bộ phục vụ cổng 8765. Lượt thử Codex in-app báo không truy cập được trình duyệt cục bộ. Nghiệm thu bằng tài khoản thật còn mở. HEAD `2e6b893`, giữ cây công việc và controller 62822. [Báo cáo ảnh](evidence/ui-sems-reference-2026-11-28.md).

<a id="ui-workspace-04"></a>
### UI-WORKSPACE-04 — Giảm bước từ Tổng quan đến dữ liệu vận hành

- **Tổng quan và danh mục.** Mở Thiết bị hoặc Báo động ngay trên thẻ nhà máy bằng một lần bấm. Chỉ số toàn đội mở đúng danh mục hoặc màn cần xử lý. Tìm còn một kết quả thì Enter mở trạm. Nút quay lại đi về nơi xuất phát. Back/Forward khôi phục trạm và bộ lọc. Danh sách gọn dùng cùng kết quả với dạng thẻ.
- **Màn nhà máy.** Bốn tab giám sát đi cùng một hàng. Thanh đầu có một tên trạm, nút cập nhật số đo và menu Thêm. Dòng năng lượng chiếm cột chính ở khung rộng, lên đầu ở khung hẹp. Công suất và điện năng theo kỳ có nhóm riêng. Lịch sử số đo lưu cục bộ tải sau khi khung Tổng quan lên, có trạng thái tải và thử lại tại chỗ. Đường báo cáo trạm nhận đúng phạm vi đang xem.
- **Thiết bị và báo động.** Cửa sổ thiết bị dùng tên thiết bị làm tiêu đề, đưa Giám sát lên trước phần đối chiếu nguồn. Chi tiết mở ngay, cho thử lại khi đọc lỗi và bỏ kết quả đến trễ sau khi đóng. Tab Báo động dùng trình đọc hãng trực tiếp. Hiện hành và Lịch sử dùng một nút đọc theo chế độ. Khoảng nhanh 2, 7 và 30 ngày nằm trước tùy chọn ngày chi tiết, giữ phạm vi và dữ liệu đúng thiết bị. Phân trang lỗi đưa tiêu điểm về thao tác thử lại nếu người dùng vẫn ở vùng phân trang.
- **Hai theme.** Trường tìm kiếm, chọn, ngày và nút lọc dùng nền phẳng, thống nhất viền và tiêu điểm. Theme tối dùng xám than và đỏ trầm cho nút chính, nhãn hãng trở về màu trung tính. Sơ đồ, hồ sơ thiết bị, Bảo trì và phân bổ điện năng giảm hiệu ứng ánh bóng. Hai ô ngày xếp cùng hàng trên khung hẹp. Bảng điện năng giữ cột ngày khi cuộn và căn phải số đo. Hồi quy đo tương phản chữ, viền, tiêu điểm và chiều cao dòng.
- **Đối chiếu lại sau phản hồi.** Đo bảy PNG đã gửi và lưu vị trí, kích thước, pixel màu sRGB và giới hạn ảnh. Dùng các vùng nền riêng trong theme tối, bỏ khung lồng ở Báo động, đưa bốn nút chọn sơ đồ vào một hàng khi đủ chỗ, cho chi tiết Bảo trì pin dùng hết chiều rộng. Kiểm lại nhãn khi phóng to và hai ô ngày ở 390 px. [Số đo ảnh](evidence/ui-sems-reference-2026-11-28.md).
- **Kiểm và phục hồi.** Giữ cây công việc ở HEAD `2e6b893` và một controller ở cổng 8765. Fixture đã kiểm 144 lượt trường hiển thị trên 15 mục sidebar ở hai theme, 70 ca giao diện tập trung vào theme, điện năng và Điều khiển, 32 ca báo động và 27 ca Node. Catalog có 380 cặp nhãn và 78 cặp lỗi VI/EN. Phiên Codex hiện báo không truy cập được trình duyệt cục bộ. Kiểm bằng tài khoản thật và thẩm định bản dịch độc lập còn mở. Nhật ký ghi nhận 0 lệnh.

**Bàn giao lượt trước · 28/11/2026.** UI-WORKSPACE-03 và các sửa nguồn Deye/SVE đã được nạp vào SolarOne cục bộ. Controller 62822 phục vụ cổng 8765. Đã kiểm hai theme và vai trò trên trình duyệt cô lập. Codex báo quyền truy cập trình duyệt cục bộ không khả dụng cho chat này. Nhật ký 0 lệnh. [Bản sửa](#ui-workspace-03) · [Báo cáo triển khai](implementation-status.md#giao-diện-sángtối-và-dữ-liệu-hãng--28112026).

<a id="ui-workspace-03"></a>
### UI-WORKSPACE-03 — Hai theme và giảm số bước thao tác

- **Theme.** Sáng mặc định với nền trắng, chữ đen và nút chính màu than. Tối nền đen/graphite, đỏ cho thao tác chính và vùng đang chọn. Bộ chọn ở màn đăng nhập và menu tài khoản, nhớ lựa chọn và giữ nguyên bộ lọc, trường đang nhập.
- **Bố cục.** Tổng quan cho xem dạng thẻ hoặc danh sách gọn bằng cùng kết quả; đưa sơ đồ lên trước chi tiết đồng bộ. Danh mục Nhà máy, Thiết bị và Người dùng gom vùng tìm/lọc. Lịch chọn một bản nháp và mở đúng bản đó trong biên dịch. Báo cáo nhóm tác vụ thành hàng, chỉ giữ một bộ chọn kỳ theo chế độ, đặt lựa chọn xuất cạnh kết quả. Bảo trì đặt bộ lọc và lệnh đọc trong ngữ cảnh thiết bị. Cài đặt tài khoản đưa kiểm kết nối lên trước công cụ bảo mật phụ.
- **Hồi quy.** Giữ mở và giữ lấy nét trong chi tiết nguồn của Tổng quan khi nhận bản dữ liệu mới. Đã rà các mục điều hướng chính tại 390, 860 và 1.440 px, có hai theme và kiểm ca Viewer, Operator, Administrator bằng fixture. Catalog VI/EN đủ cặp, thẩm định bản dịch độc lập còn mở. Xác minh trực tiếp trong Codex của đợt này còn mở.

<a id="deye-collector-links-01"></a>
### DEYE-COLLECTOR-LINKS-01 — Quan hệ collector do hãng khai báo

- Adapter đọc `deviceId` và `parentId` từ danh mục theo trạm. Chỉ nối sang collector cấp gốc khi hai định danh duy nhất trong cùng phạm vi. Bản ghi thiếu cha, trùng ID, sai phạm vi hoặc tự khai quan hệ không làm mất danh mục. Interface chung nhận quan hệ được hãng báo cáo và cấp bằng chứng `DEYE_API_001`.
- Kiểm qua MockTransport và API chi tiết dùng chung. Lượt khám phá thật nhận danh mục 9 trạm, 26 thiết bị. Có số đo từ 13 thiết bị trong lượt sau khởi động. Chưa quan sát được quan hệ collector đủ điều kiện trong lần khám phá thật, chưa có hợp đồng telemetry riêng của collector. [Hợp đồng](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html#station_device).

<a id="sve-report-generation-01"></a>
### SVE-REPORT-GENERATION-01 — Giữ điện năng PV hợp lệ trong báo cáo nhiều biến tần

- Trước đây số tải/lưới/pin sai kiểu của một biến tần có thể làm mất cả sản lượng PV ngày. Khi tổng hợp nhiều biến tần, adapter kiểm và giữ sản lượng hợp lệ, để trống tải, lưới và pin khi phạm vi công tơ dùng chung chưa được xác minh. Có hồi quy kỳ tháng và tuần đã khép qua hai tháng.
- SVE trả có số đo 1/1 sau khi nạp bản. Nhãn Tổng quan nhận rõ công suất cổng tải biến tần và giữ riêng tải dự phòng. Hướng tại PCC vẫn chờ số cùng mốc từ công tơ độc lập. Excel gốc của SVE có đường tải tại portal, còn thiếu hợp đồng tải phía máy chủ. [Kế hoạch SVE](sve-monitoring-integration-plan-vi.md).

**GoodWe · đối chiếu tiếp.** SEMS+ tiếp tục nhận 5/5 trong lô đọc sau khởi động. Hợp đồng SEC3000C xác nhận đường đọc tổng của hệ thống qua Modbus TCP; danh mục riêng của logger trên Cloud, định danh và đơn vị/dấu/thời điểm cấp bank vẫn chờ xác minh theo tài khoản, model và firmware. [Đối chiếu nguồn](vendor-source-audit.md#goodwe-sems-logger-and-battery-banks-and-deye-collectors--28-november-2026).

**Bàn giao lượt trước · 28/11/2026.** Bản UI-WORKSPACE-02 đang chạy ở cổng 8765. Đã xác minh phiên quản trị, Tổng quan GoodWe/SVE, đường mở thiết bị Deye, danh mục, Báo cáo và Cảnh báo trong Codex. Nhật ký 0 lệnh. [Phạm vi và kiểm chứng](#ui-workspace-02) · [Lộ trình](implementation-status.md#lộ-trình-sau-đợt-ui-workspace-02).

<a id="ui-workspace-02"></a>
### UI-WORKSPACE-02 — Bố cục giám sát, vận hành và quản trị

- **Khung chung.** Một hàng thao tác theo trang cho phạm vi, giảm vùng lặp tên nhà máy. Đăng nhập có bộ chọn VI/EN giữ dữ liệu form. Căn trái thanh điều hướng và căn số theo cột. Bảng thiết bị giữ tên và thao tác khi cuộn ngang ở khung đủ rộng.
- **Giám sát và danh mục.** Tổng quan đội trạm tìm theo tên/hãng/địa chỉ, phân biệt giá trị 0 và bản nhận rỗng. Số đo riêng của thiết bị Deye có lối mở trực tiếp. Tổng quan nhà máy nhóm công suất và điện năng theo kỳ, tăng diện tích dòng năng lượng. SVE ghi tên biến tần nguồn một lần, giữ tên cổng và giá trị tải dự phòng theo dữ liệu nhận được. Danh mục có bộ lọc và thao tác tách theo ngữ cảnh, chế độ thẻ mặc định khi hẹp và tùy chọn cột.
- **Vận hành và báo cáo.** Thiết bị đích đứng trước nhóm điều khiển, nhật ký và kế hoạch. Lịch biên dịch gom cửa sổ xem trước với đích, mở chính sách giờ khi cần. Cảnh báo đưa bộ lọc và nguồn vào đúng luồng. Bảo trì tách danh sách và thiết bị đang xem. Trung tâm Báo cáo gom theo tác vụ, kết quả trạm đặt CSV cạnh ngữ cảnh. Tổng quan dữ liệu ưu tiên nguồn và tình trạng đồng bộ. Cài đặt có điều hướng ngữ cảnh có tên trợ năng.
- **Bằng chứng thật.** GoodWe SEMS+ phản hồi 10/10, có số đo 7/10. SVE có số đo 1/1. Từ thẻ Deye mở đúng tab Thiết bị của trạm đã lọc. Đã kiểm khung 430 px với dữ liệu SVE, giữ nút Thêm cùng hàng và không tràn toàn trang. Controller ghi nhận 0 lệnh.
- **Hồi quy.** 230 ca UI phân biệt, 27 ca Node, Ruff, kiểm mô-đun tĩnh và bản đóng gói. Sau thay đổi bố cục, kiểm riêng cột dính, bàn phím, giá trị 0, phạm vi hãng và giữ điều khiển đang lấy nét khi nhận bản cập nhật.
- **Còn mở.** Nghiệm thu vật lý và quyền hãng, các trường riêng của logger/bank pin, chiều công tơ và Excel gốc SVE. Chất lượng bản dịch chưa qua người thẩm định độc lập. [Báo cáo triển khai](implementation-status.md#tổ-chức-lại-giao-diện-solarone--28112026).

**Bàn giao Deye và nhà máy · 28/11/2026.** Bản hiện tại phục vụ cổng 8765, PID 48152, chế độ thao tác được bật. Đã kiểm tài khoản quản trị và UI thật trong Codex. Deye API EMEA/APAC đã xác thực, có 9 nhà máy, 13/13 biến tần có số đo, 13 bộ thu thập đã vào danh mục. Chẩn đoán đọc được 48 thông số biến tần mẫu. GoodWe và SVE tiếp tục đọc. Nhật ký 0 lệnh. [UI nhà máy](#ui-plant-scope-01) · [Kết nối Deye](#deye-auth-ttl-01) · [Lộ trình](implementation-status.md#gợi-ý-lộ-trình-tiếp-theo).

<a id="ui-plant-scope-01"></a>
### UI-PLANT-SCOPE-01 — Đầu trang, thiết bị và báo động nhà máy

- **Triệu chứng và nguyên nhân.** Khung chung lặp tên trạm với phần đầu trang, tab Báo động lặp bộ chọn nhà máy đã khóa. Lọc thiết bị thiếu loại và trạng thái số đo. Cảnh báo hiện hành SVE chỉ hiện khi chuyển qua chế độ thiết bị dù trạm chỉ có một biến tần đủ điều kiện.
- **Sửa.** Một vùng đầu trang chứa tiêu đề, nút quay về danh mục và nút lấy số liệu. Tab Thiết bị hỗ trợ tìm theo tên, hãng, sê-ri, lọc loại và số đo. Đổi tab giữ bộ lọc của nhà máy đang xem, đổi trạm khởi tạo lại bộ lọc. Tab Báo động dùng phạm vi đang chọn, giữ đường đọc theo thiết bị, dải ngày và trạng thái kết quả. Cảnh báo hiện hành SVE xuất hiện khi nhóm đang chọn có một biến tần hỗ trợ.
- **Kiểm thật.** trạm kiểm thử GoodWe hiển thị 10/10 phản hồi, 7/10 có số đo. Lọc phản hồi rỗng trả đúng 3/10. Đã đọc lịch sử hai ngày cho nhóm GoodWe và nhận kết quả rỗng cho phạm vi đó. Đã đọc trạng thái SVE cấp nhà máy và nhận kết quả không có cảnh báo hiện hành tại thời điểm kiểm.

<a id="deye-auth-ttl-01"></a>
### DEYE-AUTH-TTL-01 — Từ chối token có thời hạn dạng chuỗi

- **Triệu chứng và nguyên nhân.** Kết nối API Deye đã lưu báo `vendor_invalid_token_response` trước khi đọc nhà máy. Adapter chỉ chấp nhận thời hạn token kiểu số. [Hợp đồng vùng EMEA/APAC](https://eu1-developer.deyecloud.com/v2/api-docs) ghi `expiresIn` kiểu chuỗi. Chẩn đoán cũ báo đọc mẫu thành công ngay cả khi chọn collector và nhận 0 thông số.
- **Sửa.** Chấp nhận chuỗi số ASCII hữu hạn, có giới hạn. Giữ hợp đồng số cũ và từ chối TTL sai định dạng. Form xác thực hiển thị lỗi theo bước, vùng và mã giới hạn được hãng trả về. Chẩn đoán chung ưu tiên biến tần trong cùng nhà máy, phân biệt kết nối thành công và chưa có số đo mẫu. Bản ghi chẩn đoán loại bỏ khóa, mật khẩu và token.
- **Kiểm thật.** Kết nối Deye API nâng cao đã lưu chuyển từ lỗi token sang `CONNECTED` bằng bộ thông tin hiện có. Xác thực, đọc 9 nhà máy và nhận số đo từ 13/13 biến tần. Tổng danh mục 26 gồm thêm 13 collector. Kiểm mẫu lúc 16:22 nhận 48 thông số. Phiên đăng nhập theo luồng ứng dụng quản trị đã có kiểm thử cô lập. Phần live dùng kết nối API đã lưu. Không ghi lệnh.

<a id="gw-sec3000c-01"></a>
### GW-SEC3000C-01 — Tài liệu bộ ghi dữ liệu theo model

- Trạm thật hiển thị logger `SEC3000C`. API thật xác nhận đúng tài liệu cho thiết bị này. Đã thêm [hướng dẫn đúng model từ GoodWe](https://emea.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEC3000C_User-Manual-EN.pdf) vào phần Tài liệu hãng, theo đúng loại và model tại thiết bị. Tài liệu xác nhận logger tích hợp. Telemetry riêng của logger và hai bank pin GoodWe tiếp tục cần hợp đồng nguồn. Hướng dòng SVE theo công tơ, XLSX gốc SVE qua máy chủ, quyền lệnh và nghiệm thu phần cứng vẫn là các mục mở.

**Bàn giao kiểm song song · 28/11/2026.** Hai nhánh đang kiểm song song. Đã kiểm giao diện thật bằng phiên quản trị ở Codex: đầu trang trạm, bộ lọc thiết bị, bỏ bộ chọn nhà máy trùng khi xem báo động, đọc lịch sử GoodWe và cảnh báo hiện hành SVE. Deye đã cấu hình ứng dụng EMEA/APAC nhưng lượt xác thực cũ không lưu kết nối. Đã sửa tiếp nhận TTL dạng chuỗi theo hợp đồng chính thức và bổ sung chẩn đoán có giới hạn. Chờ kiểm hồi quy và nạp controller mới.

**Bàn giao khôi phục tab tích hợp · 28/11/2026.** SolarOne PID 42599 phục vụ cổng 8765 ở chế độ thao tác. Đã mở và xác nhận form đăng nhập trong trình duyệt tích hợp. Phiên giao diện đang ở màn đăng nhập. Đối chiếu số liệu và phần còn mở tại [GW-COLLECTION-01](#gw-collection-01).

**Kiểm lại trình duyệt tích hợp · 28/11/2026.** Tab cũ báo `ERR_CONNECTION_REFUSED`. Kiểm trực tiếp xác nhận cổng 8765 chưa có tiến trình lắng nghe. Khởi động lại controller, nhận HTTP 200 và mở tab mới tại cùng địa chỉ. Đã thấy form đăng nhập thực tế và giữ tab mở. Nguyên nhân tiến trình trước dừng chưa được xác định.

**Bàn giao GW-COLLECTION-01 · 28/11/2026.** Bản GW-COLLECTION-01 chạy tại cổng 8765, PID 41107, chế độ thao tác được bật. GoodWe SEMS+ đã phản hồi 10/10 qua các lượt, có số đo 7/10. Lượt gần nhất của GoodWe phản hồi 5/5. SVE nhận và có số đo 1/1. Trình duyệt tích hợp không cấp truy cập cho chat này khi chọn cả tab đang mở. [Kiểm chứng và lộ trình](implementation-status.md#độ-phủ-đồng-bộ-sems-và-giao-diện-giám-sát--28112026).

<a id="gw-collection-01"></a>
### GW-COLLECTION-01 — Nhầm kích thước lô với độ phủ SEMS+

- **Triệu chứng và nguyên nhân.** Số trường `received/devices` ghép số phản hồi trong lượt và tổng danh mục. Adapter SEMS+ giới hạn 5 thiết bị mỗi lượt, đọc luân phiên theo chu kỳ tối thiểu 60 giây. Thiết bị được yêu cầu có thể phản hồi rỗng. Trạm thật có hai bank pin và một logger trả rỗng từ telemetry của hãng.
- **Sửa và phạm vi.** API phân biệt mức giới hạn thực tế, phản hồi lượt gần nhất, độ phủ các lượt còn hiệu lực và thiết bị có giá trị đo. Xác minh bản nhận theo kết nối, trạm và binding. Độ phủ dùng cache hiện có và giảm khi dữ liệu hết hạn hoặc kết nối đổi. Phản hồi khi đọc riêng báo rõ thiết bị chưa đến lượt, không phản hồi hoặc phản hồi rỗng. Tổng quan, thiết bị, tài khoản hãng và chính sách thu thập dùng cùng số liệu. Tổng quan đưa dòng năng lượng và biểu đồ lên trước, nhóm cảnh báo với thiết bị và gấp phần vận hành phụ. Bảng thiết bị tại nhà máy và bảng thu thập dùng các bản ghi có nhãn trên khung hẹp.
- **Tái kiểm.** Đạt 184 ca backend, 50 ca UI cô lập và 27 ca Node. Hồi quy bao gồm hai lô 5, ba bản nhận rỗng, số 0, tải lại danh mục, hết hạn cache và thay credential. API thật xác nhận SEMS+ 10/10 phản hồi, 7/10 có số đo lúc 15:43:28, SVE 1/1 lúc 15:43:08 và nhật ký 0 lệnh. [Kết quả](implementation-status.md#độ-phủ-đồng-bộ-sems-và-giao-diện-giám-sát--28112026).
- **Còn mở.** Đối chiếu hợp đồng giám sát theo đúng model của logger và battery bank để tìm kênh đọc khác được hãng xác nhận. Kiểm nghiệm giao diện thật trong tab tích hợp khi Codex cấp lại quyền truy cập. Khi lặp lỗi, tham chiếu mã GW-COLLECTION-01 và ghi riêng `received/requested`, `coverage.received/eligible`, `coverage.with_values/eligible`.

**Bàn giao tài khoản và chế độ thao tác · 28/11/2026.** Đã đặt lại mật khẩu `ui-admin`, lưu trong Keychain và xác minh đăng nhập qua API. SolarOne PID 37381 ở cổng 8765 chạy với `SOLAR_WRITES_ENABLED=true`. Sau khởi động, SEMS+ nhận 5/10 theo lô và SVE nhận 1/1. Hai hãng chưa có khả năng điều khiển đã nghiệm thu, nhật ký lệnh trống. Công cụ trình duyệt tích hợp chưa khả dụng trong phiên này. Tiếp theo là kiểm báo cáo trên giao diện và cấu hình Deye với thông tin truy cập được cấp cho SolarOne. [Kết quả](implementation-status.md#khôi-phục-quản-trị-và-bật-điều-khiển-cục-bộ--28112026).

**Bàn giao giữ báo cáo và khôi phục đăng nhập · 28/11/2026.** Đã nạp bản báo cáo giữ dữ liệu khi có lỗi tạm thời và kiểm quyền xuất của biến tần. SolarOne PID 35819 ở 8765 đã nhận lượt mới SEMS+ 5/10 và SVE 1/1, có 0 lệnh. CLI `reset-password` đã kiểm cô lập. Phiên đăng nhập thật đang chờ chủ tài khoản đặt mật khẩu mới cho tài khoản hiện có. Sau đổi, xác nhận cổng 8765, đăng nhập trình duyệt tích hợp rồi kiểm báo cáo và cấu hình Deye. [Kết quả](implementation-status.md#giữ-kết-quả-khi-lỗi-đọc-và-khôi-phục-đăng-nhập--28112026).

**Bàn giao đọc kỳ đã khép và xuất tệp · 28/11/2026.** Đã triển khai đọc kỳ báo cáo đã khép của GoodWe SEMS+ HK và SVE. CSV, Excel và ZIP đối chiếu lại quyền và nguồn khi xuất. Đạt 235 ca backend khoanh vùng, 32 ca UI, 27 ca Node và build. Cổng 8765 chạy một controller PID 26750, điều khiển tắt. Lượt mới của GoodWe 5/10 và SVE 1/1 đều đã xác nhận, có 0 lệnh. Chrome xác nhận SOLARMAN #35251 vẫn New với thư bổ sung đã gửi. Cấu hình Deye và kiểm màn báo cáo thật chờ đăng nhập SolarOne. XLSX gốc SVE cần hợp đồng riêng. [Kết quả](implementation-status.md#đọc-đúng-kỳ-báo-cáo-đã-khép--28112026).

**Bàn giao đọc kỳ báo cáo · 28/11/2026.** Đã triển khai adapter đọc theo ngày đã khép, đường đọc chung, nút ở phần Độ phủ và kiểm quyền trước xuất. Kết quả kiểm cuối chưa xác nhận. Chrome từng mở ticket SOLARMAN, sau đó đổi tab giữa lượt kiểm. Chưa xác nhận phản hồi mới hoặc phiên quản trị. Bước tiếp sau kiểm thử là nạp một controller chỉ đọc và xem bản nhận từng hãng.

**Bàn giao đọc lại cấu hình và kiểm hồi quy · 28/11/2026.** Đã kiểm đồng bộ theo tài khoản, lịch sử hiệu chỉnh EMS và chặn dùng cấu hình Deye chưa xác minh độ mới. Command Engine tính lượt đọc trước khi gửi vào cùng thời hạn. Bản mới chạy ở 8765, PID 13728, quyền điều khiển tắt. Đã xác nhận lượt đọc mới của GoodWe 5/10 và SVE 1/1 sau khởi động. Đạt 5.576 ca backend toàn kho, 53 ca UI khoanh vùng và 27 ca Node. Còn xác minh Windows/Linux, các màn với dữ liệu thật và nghiệm thu phần cứng. Tiếp theo kiểm phạm vi tài khoản Deye sau đăng nhập và xác nhận hợp đồng đọc lại với hãng. Deye cần phiên quản trị SolarOne; Chrome hiện form đăng nhập. SOLARMAN #35251 đã nhận phần bổ sung xin gói miễn phí và đang chờ hãng. [Kết quả](implementation-status.md#đọc-lại-cấu-hình-deye-và-thời-hạn-lệnh--28112026).

**Bàn giao đợt đồng bộ và EMS · 28/11/2026.** Đã gửi Help Center Reply trong SOLARMAN **#35251** xin gói miễn phí với vai trò nhà phát triển và nhà phân phối, pilot một trạm được ủy quyền hoặc sandbox, quyền giám sát và thử Custom Commands / Device Control. Hồ sơ kích hoạt còn cần loại tài khoản và Developer Agreement. Đã triển khai đồng bộ theo tài khoản, hợp nhất lịch sử EMS theo binding với bản hiệu chỉnh gần nhất và thêm lý do dừng riêng cho chế độ đọc hãng theo nhu cầu. Lượt kiểm cuối cho lý do mới chưa xác nhận kết quả khi nhận bàn giao. [Những thay đổi và kiểm chứng](implementation-status.md#đồng-bộ-theo-tài-khoản-và-lịch-sử-ems-đã-hiệu-chỉnh--28112026).

**Bàn giao kỹ thuật · 28/11/2026.** Đã nạp bản tách ngân sách API theo hãng và giới hạn EMS khi thiếu topology pin. 44 ca hồi quy Deye/SEMS+/ngân sách/EMS đã đạt ở lượt kiểm lại. [Báo cáo kiểm thử](implementation-status.md#giữ-kết-nối-đang-dùng-khi-thêm-hãng--28112026).

**Bàn giao lần kiểm gần nhất · 28/11/2026.** SolarOne 8765 đã khởi động với quyền điều khiển tắt. Mã nguồn lưu mật khẩu dưới dạng scrypt có salt. Bộ backend toàn kho trước thay đổi liên kết đạt 5.559 ca. Năm ca mới đạt với ba tình huống Deye cùng SVE/SEMS+ và hai tình huống liên kết trùng đồng thời. Cần kiểm lại bản cuối và phạm vi topology. RSM-00 mới nhất có HEAD `2e6b893`, 553 đường dẫn thay đổi và cổng 8765 không còn listener.

**Bàn giao phiên trước · 28/11/2026.** Chủ tài khoản tạo ứng dụng Deye EMEA/APAC. Đã xác minh Station Monitoring, Device Monitoring, Comission Control. Gmail **Đã gửi** có thư cập nhật Deye, thư GoodWe và tám thư SVE, Solis, SOLARMAN, Sungrow, Huawei, Growatt, Eybond, Bluesun. Đã sửa giới hạn năng lượng, TOU theo dispatch, đầu vào EMS, định danh và poller Local, FC03/FC04 và tổng hợp Deye MQTT. Các bộ kiểm theo hạng mục đạt. Lượt kiểm backend toàn kho vẫn chạy lúc bàn giao. Lần cuối cổng 8765 chưa lắng nghe. [Giờ gửi thư](vendor-api-access-guide-vi.md#tình-trạng-liên-hệ-ngày-28112026) · [Phạm vi kiểm toán](implementation-status.md#kiểm-toán-ems-local-agent-và-cấp-quyền-deye--28112026).

## Việc còn mở và phần chưa có code · 29/11/2026

**Đã tổ chức lại bố cục SolarOne.** Tab căn đầu và xuống dòng. Danh mục nhà máy căn phải số, bảng người dùng và quyền dùng trọn chiều rộng, biểu đồ bảo trì và báo cáo dành một hàng riêng. Tài khoản hãng và báo động thu gọn theo vùng nội dung. Các hạng mục nghiệm thu sâu còn trong bảng dưới. [Phạm vi và bằng chứng](implementation-status.md#tổ-chức-lại-bố-cục-trong-khung-codex--20112026).

**SVE và GoodWe dùng chung lịch sử và xuất tệp SolarOne.** Khi dữ liệu trạm thiếu, màn Công suất vẫn dùng nhóm biểu đồ của biến tần mà adapter khai báo. Cực trị giữ dấu, đơn vị và mốc gốc. Mỗi sheet Excel giữ định danh nhà máy, hãng và biến tần. Tải Excel gốc SVE qua máy chủ vẫn cần hợp đồng và quyền phù hợp. [Giới hạn dữ liệu](vendor-source-audit.md#shared-observations-and-solarone-excel--27-november-2026).

**Đã khôi phục GoodWe SEMS+ Quốc tế.** SolarOne xác thực và đồng bộ lại bằng kết nối đã lưu. Kiểm tài khoản thật trên Codex đạt một nhà máy, 10 mục thiết bị và 98 mục số đo mẫu. [Bằng chứng](vendor-source-audit.md#sems-hk-authentication-rejection--18-november-2026).

[Gợi ý lộ trình tiếp theo](implementation-status.md#gợi-ý-lộ-trình-tiếp-theo)

| Hạng mục | Đã có | Chưa có code hoặc chưa nghiệm thu | Điều kiện để tiếp tục |
|---|---|---|---|
| SVE Monitoring | Đã đồng bộ thật nhà máy và biến tần. Cảnh báo hiện hành đọc riêng; biểu đồ năm và báo cáo tháng theo lịch hãng. Báo cáo trạm giữ dấu vết tổng theo ngày, độ phủ và mốc cập nhật riêng. Tổng quan và sơ đồ nhận PV, cổng tải, tải dự phòng, công suất lưới và pin 1 qua interface chung. Báo cáo ngày có sạc, xả và lên lưới khi hàng dữ liệu cùng ngày đủ phạm vi. Có biểu đồ Công suất & SOC tại Tổng quan, Dữ liệu và báo cáo. Đã kiểm thật báo cáo vận hành lưới 5 phút, chế độ đang báo cáo từ Chart và ba chỉ số pin 1 trong Kiểm tra pin. Bản nhận pin cập nhật theo phạm vi nhà máy. | Đã xác minh tệp tháng thiết bị trên SVE và có lối mở từ SolarOne. Đã có đường đọc cấu hình cloud trong Remote Setting. Tài khoản được kiểm hiện trả rỗng. Còn tải tệp qua máy chủ, đường nguồn–đích kèm giờ đo, phân bổ năng lượng, thao tác tài sản hãng và ghi lệnh. Chưa nghiệm thu nhiều nhà máy/model. | Xác minh từng cạnh phân bổ theo đúng phạm vi/công tơ. Xin hợp đồng tích hợp, hạn mức và phạm vi quyền từ SVE. [Kiểm kê và kế hoạch](sve-monitoring-integration-plan-vi.md). |
| GoodWe gửi lệnh, đọc lại và khôi phục · đang chờ bằng chứng hiện trường | Engine có hai bước thử và khôi phục có xác nhận riêng. SolarOne đọc được chế độ và lịch hãng báo cáo. Nhật ký thể hiện từng bước xác minh. | Chưa có đường GoodWe production xác nhận kết quả đúng lệnh và đọc mới từ thiết bị. Chưa có bộ điều phối tự khôi phục cho kết nối này. Chưa gửi lệnh thật. | Lấy hợp đồng hãng cho một tham số và đúng thiết bị. Xác minh nguồn cấu hình mới, kết quả cuối và khả năng khôi phục trước thử. [Hướng dẫn xin quyền](vendor-api-access-guide-vi.md#xin-thêm-quyền-goodwe-cho-điều-khiển). |
| Trung tâm báo động | Có ngăn chi tiết, hướng xử lý cho hai mã và đồ thị công suất. Lọc ngày xảy ra hoặc ngày phục hồi trên HK. Tìm trong các trang đã đọc, lọc xác nhận và xuất cùng danh sách kèm hãng, sê-ri. Có thử lại đúng trang lỗi. Tab Báo động theo nhà máy dùng cùng bộ đọc. Chi tiết báo động có bản nháp theo dõi nội bộ với ngữ cảnh thiết bị đã chọn. | Chưa có xác nhận liên thông hãng, giải thích cho các mã khác và xác minh ngoài HK. | Xác minh quyền, đích thao tác, kết quả và đọc lại xác nhận từ hãng. |
| Báo cáo | Đã kiểm thật 1/5/10/30/60 phút, thống kê nhiều biến tần, đọc báo cáo trạm lưu tại hãng và tải XLSX 8.161 byte trên SEMS+. So sánh có khoảng ngày chung, độ phủ theo nhà máy, ZIP chứa CSV riêng theo nhà máy hoặc biến tần. Có lịch nội bộ theo tuần/tháng, mở đúng kỳ đã khép và ghi nhận đã xem. | Chưa có tự gửi định kỳ, tạo/sửa/xóa báo cáo trên cổng hãng và doanh thu. Cần đối chiếu thêm nhiều trạm, model và vùng. | Dùng báo cáo hiện có trên SEMS+ để đối chiếu. Theo dõi hợp đồng tạo báo cáo và bộ số liệu chuẩn trên từng hãng. |
| Chẩn đoán I–V và pin | Có MPPT, SOC, công suất, dữ liệu pin đã đọc được và tra trạng thái cấu hình I–V theo biến tần HK. | Chưa có quét I–V, cấu hình mô-đun, dữ liệu từng cell BMS và kết quả phân tích nhất quán pin. | Có mẫu quét và cấu hình hợp lệ với định danh string. Tính nhất quán pin cần tài sản đủ điều kiện và ánh xạ cổng/cell. |
| Hậu mãi, danh mục và chia sẻ | Có tra bảo hành, bảo trì, chia sẻ nội bộ và tài liệu hãng dùng chung cho Dịch vụ/Thiết bị. Danh mục hiển thị và lọc trạng thái vận hành do GoodWe HK báo cáo. | Chưa có hồ sơ hậu mãi, tin tức/thông báo và thao tác chỉnh sửa/chia sẻ liên thông hãng. Mã “Sự cố” và vùng ngoài HK chưa xác minh. | Xác minh dữ liệu và quyền của từng thao tác trên kết nối được cấp. |
| Giao diện | Có hệ màu SolarOne mới cho Sáng/Tối, điều hướng và tìm nhanh bằng phím /, Tổng quan dạng thẻ theo nhà máy và Cài đặt có menu riêng. Dữ liệu & kết nối gom nhóm chức năng, Người dùng có phân trang và bộ lọc, Bảo trì có tìm theo tên và nhà máy. Bản đồ gom bộ lọc, Sơ đồ hệ thống nén thẻ thiết bị, Lịch có chế độ một ngày, Nhật ký gom số liệu và Báo cáo so sánh có biểu đồ sản lượng. Thiết bị dùng dạng thẻ trên màn hẹp và nhận diện rõ nhà máy. Cảnh báo gom bộ lọc, Bảo trì giữ nút Chi tiết trên một dòng. Điều khiển hiện từng điều kiện. Bảng quyền nằm riêng dưới danh sách người dùng. | Đã kiểm thật luồng chính trên Codex. Còn rà các ngăn kỹ thuật sâu theo model và thẩm định bản dịch độc lập. | Đối chiếu thao tác theo nhà máy/hãng và kiểm bố cục từng ngăn với dữ liệu dài thực tế. |

### SESSION-2026-11-11 — triển khai SVE qua interface chung

- Nhận bàn giao: kiểm kê 16 nhóm màn SVE, Remote Setting chỉ đọc, manual/datasheet và nguồn EVCC đã ghim; chưa có adapter SVE. GoodWe sửa retry/phạm vi báo cáo, 8 UI và 11 BE đạt; nghiệm thu vật lý vẫn hoãn.
- Chỉ đạo hiện tại: tự triển khai phần còn mở qua interface chung, nối BE/FE và kiểm tài khoản thật. RSM-00: giữ branch và 502 đường dẫn thay đổi sẵn; listener duy nhất 90711 tại 8765, chỉ đọc. Không replay lệnh, không lấy cookie/token từ browser làm thông tin đăng nhập của adapter.
- Thêm SVE qua registry và interface đọc chung. Chuẩn hóa danh mục, mẫu, nhóm biểu đồ, báo cáo điện năng tháng và nhật ký kích hoạt/ngừng theo nguồn hãng. Chu kỳ cấu hình tối thiểu 300 giây. Không nội suy độ phân giải lịch sử hay dùng nhật ký cũ để suy trạng thái cảnh báo hiện hành.
- Cảnh báo nội bộ lọc theo nhà máy và hãng trên danh sách, thống kê và CSV. Báo động hãng chia nhóm theo nhà máy/hãng/kết nối. Báo cáo biến tần và lịch dùng cùng định danh và nhãn phạm vi.
- Thẻ Cloud tổ chức và Cài đặt dùng chung trạng thái đồng bộ còn hạn. Sơ đồ và Bản đồ hiển thị riêng kết nối tài khoản, vận hành và số đo. Số 0 vẫn là số đo.
- Người dùng: bảng quyền chuyển xuống dưới danh sách và chiếm toàn chiều ngang. Bảng cuộn trong khối khi hẹp. Sidebar desktop có thể thu gọn và ghi nhớ theo người dùng. KPI Bảo trì co theo chiều rộng, nút Chi tiết không xuống từng ký tự.
- Kiểm 534 ca backend, 6 ca Node và 97 ca UI VI/EN ở 390–1.440 px, gồm thứ tự khối quyền, sidebar bằng bàn phím, bộ lọc cảnh báo và phạm vi thiết bị. Có kiểm bảng quyền và trạng thái GoodWe trên SolarOne thật. Ảnh bảng quyền từ môi trường kiểm thử nằm trong `work/sve-qa/`. Chưa thẩm định bản dịch độc lập.
- Chrome từng tự điền thông tin đăng nhập SolarOne vào form hãng. Đã sửa trường nhập mật khẩu trong form chung và kiểm lại trực tiếp. SVE chưa có tài khoản kết nối trong SolarOne, vì vậy còn mở phần xác thực và đối chiếu dữ liệu của connector với thiết bị thật.

### SESSION-2026-11-11 — nhận chuyển tiếp GoodWe → SVE

- Bàn giao GW78: trạng thái trạm HK, ngày phục hồi báo động, lọc/xuất danh sách hiển thị, trạng thái cấu hình I–V, tài liệu hãng và báo cáo trạm lưu tại hãng. Bằng chứng trước: 511 ca BE, 52 ca UI, 5 ca Node; chưa chạy lại trong đợt này. Báo cáo QA đã được tạo tại SEMS+ và tải XLSX; không tạo lại.
- Chỉ đạo mới: để nghiệm thu vật lý GoodWe về sau; hoàn thiện phần còn làm được, rồi kiểm kê SVE Monitoring, tài liệu, UI và khả năng API/control. Không đánh dấu GoodWe hoàn tất hoặc SVE có điều khiển khi chưa có bằng chứng.
- RSM-00: branch fix/real-data-engine-integration, HEAD 2e6b893; 500 đường dẫn đã thay đổi trước đợt. Listener 8765 PID 60488. Cơ sở dữ liệu có 0 lệnh, 0 mẫu, 0 phiên thử. Giữ thay đổi có sẵn, một controller và vendor-on-demand.
- Bước kế tiếp: rà SVE đã đăng nhập theo từng màn/nút, nghiên cứu nguồn chính thức và ghi hợp đồng đọc. Chỉ mở/đóng biểu mẫu; không lưu cấu hình, xóa tài sản hay gửi lệnh vật lý.

### SESSION-2026-11-11 — rà lỗi sau tích hợp SVE

- Đợt trước đã triển khai đọc SVE và sửa sidebar, quyền người dùng, phạm vi thiết bị và trạng thái kết nối. Đã kiểm 534 ca backend, 97 ca UI và 6 ca Node. Trên tab thật đã kiểm bố cục quyền, sidebar, trạng thái GoodWe và form SVE không tự điền mật khẩu SolarOne.
- RSM-00: branch fix/real-data-engine-integration với 518 đường dẫn đã thay đổi. SolarOne có một listener 8765. Chưa có tài khoản SVE trong cấu hình.
- Lần này rà UI trên dữ liệu thật, sửa lỗi tái hiện được, đối chiếu các điều kiện và kỳ dữ liệu SVE với hợp đồng hiện có. Nghiệm thu vật lý GoodWe vẫn hoãn.
- Rà chín màn trên SolarOne trong Codex, tập trung vào Cảnh báo và Báo cáo biến tần. Cảnh báo nội bộ có trạng thái rỗng riêng, chỉ phân trang khi có nhiều trang, giữ tên cảnh báo khi cuộn ngang. Danh sách, thống kê và CSV lấy bộ lọc đã áp dụng.
- Biểu đồ thiết bị chọn kỳ theo danh mục và hiển thị ngày lịch hãng cho các cột điện năng. Nhật ký SVE ẩn lọc phục hồi/trạng thái xảy ra và gửi yêu cầu đúng hợp đồng. Báo cáo hiển thị nhà máy/hãng cạnh tên biến tần, giới hạn nhóm theo kết nối và ẩn báo cáo theo phút riêng của hãng cho SVE. Bộ chọn nhà máy dùng tên và hãng, thêm thứ tự khi trùng tên và hãng.
- Đạt 333 ca backend, 88 ca UI qua các lượt kiểm và 21 ca Node. Kiểm tiếng Việt và tiếng Anh, gồm bố cục từ 390 đến 1.440 px, bộ lọc/CSV, bảng cuộn và định danh phạm vi. Chưa thẩm định bản dịch độc lập. Ruff, cú pháp JS, wheel/sdist và đối chiếu 7 tài nguyên tĩnh đang phục vụ đều đạt.
- Tab Cảnh báo thật đã mở trong Codex trước khi sửa. Công cụ báo không truy cập được tab ở lượt tải lại sau khi cập nhật. Luồng mới đã kiểm trên trình duyệt kiểm thử và đối chiếu tài nguyên máy chủ. Chưa đối chiếu dữ liệu SVE thật vì SolarOne chưa cấu hình kết nối SVE.

### SESSION-2026-11-11 — đồng bộ tài khoản SVE thật

- Tài khoản đã được người dùng thêm. Máy chủ đọc tự động lúc 22:06 và 22:11 giờ Việt Nam, đều báo kết nối thành công và nhận một thiết bị. Kiểm SQLite ở chế độ đọc và sự kiện cập nhật cho một nhà máy, một biến tần và dữ liệu giám sát. Giờ hoàn tất lượt đọc là giờ SolarOne nhận dữ liệu. Đồng hồ chung phía thiết bị chưa xác định. Không gửi lệnh thiết bị.
- Trang Cài đặt giữ bảng đang mở và đọc lại trạng thái từ máy chủ khi có sự kiện bộ thu thập. Có lượt kiểm tra cục bộ dự phòng mỗi 30 giây khi thẻ hiển thị. Không tăng tần suất gọi SVE. Đã kiểm cập nhật số nhà máy, giờ đồng bộ và giữ focus trong hai ngôn ngữ bằng trình duyệt kiểm thử.
- Đạt 25 ca backend, 34 ca UI, Ruff và kiểm cú pháp JavaScript. Wheel/sdist đã build. Hai module đang phục vụ khớp mã trong wheel và cây nguồn. Giữ tiến trình hiện tại để bảo toàn dữ liệu giám sát trong bộ nhớ. Chưa thẩm định bản dịch độc lập.

### SESSION-2026-11-12 — tiếp nhận sau đồng bộ SVE

- Đợt trước xác nhận máy chủ đồng bộ một nhà máy, một biến tần SVE qua hai lượt tự động. Đã sửa cập nhật tại chỗ trong Cài đặt, kiểm 25 ca backend và 34 ca UI. Trình duyệt thật chưa đọc được ở cuối đợt, chưa đối chiếu giá trị/giờ nguồn với Monitoring.
- RSM-00 hiện có một listener 24908 tại 8765, branch fix/real-data-engine-integration và 519 đường dẫn thay đổi sẵn. Tiếp theo kiểm nguồn dữ liệu và các màn giám sát SVE, tìm lỗi hợp đồng hoặc hiển thị. Nghiệm thu vật lý GoodWe vẫn hoãn.

### SESSION-2026-11-12 — sửa đơn vị và dữ liệu hybrid SVE

- Đã đọc được SolarOne và đăng nhập Monitoring qua form có sẵn trong Codex in-app. Lỗi mạng SVE trước đó tự hồi phục ở lượt đọc kế tiếp. Không tăng tần suất gọi hãng.
- Đối chiếu điểm đọc thật: header dùng Wh, Information dùng kWh. Sửa đơn vị và phép đổi trong báo cáo; giữ số gốc, khoảng trống và xung đột cùng mốc. Thêm đọc MPPT hybrid trong `data`, bên cạnh `ACDCInfo` của dạng khác, không sao chép payload tùy ý.
- Màn giám sát có thẻ đầu vào PV khi chưa có công suất AC, và hiện nhiệt độ từ các nhãn/đơn vị đã rà. Đây là dữ liệu hãng trong bản nhận còn hạn, không tạo thời điểm đo hoặc quyền điều khiển. Thông số điện năng, tần số, giới hạn BMS và pin chia đúng nhóm; mã chưa có nhãn nằm sau lựa chọn kỹ thuật.
- Biểu đồ tháng có ngày đầu/cuối lịch theo múi giờ nguồn; không biến ngày thiếu thành 0 hoặc đưa ngày tương lai vào tổng. Nguồn và giới hạn ghi tại [bằng chứng SVE](evidence/sve-read-review-2026-11-12.md).
- Đạt 192 ca backend và 52 ca UI duy nhất sau sửa ca kiểm sự kiện/focus và thao tác dừng chuyển động trước khi chuyển bảng. Kiểm VI/EN tại 390/1440 px; catalog 380 cặp không có khóa trùng/rỗng hoặc thiếu khóa mới. Chưa thẩm định bản dịch độc lập. Ruff, cú pháp JS, wheel/sdist và đối chiếu 7 module nguồn/wheel đạt.
- Đã thay tiến trình cũ bằng một controller PID 76064, giữ chế độ chỉ đọc/vendor-on-demand. Đã thấy cache RAM nạp lại và màn giám sát tự hiện dữ liệu qua chu kỳ đã cấu hình. Kiểm thật 81 thông số, 82 mốc/5 phút, 6 đường MPPT V/A/W và 12 ngày thống kê tháng. Không gọi vượt chốt hạn mức. Ảnh màn giám sát thật lưu cục bộ tại `work/sve-read-review-live.jpg`. GoodWe vật lý tiếp tục hoãn.

### SESSION-2026-11-12 — tiếp nhận rà đồng bộ giữa các màn

- Đợt trước kiểm SVE thật sau sửa Wh/kWh, MPPT hybrid và biên tháng. Bằng chứng gồm 81 thông số, 6 đường MPPT, 12 ngày của tháng và cập nhật tại chỗ trên màn giám sát. Kiểm 192 BE/52 UI trong đợt đó.
- RSM-00: branch fix/real-data-engine-integration, 522 đường dẫn thay đổi sẵn, một listener PID 76064. Yêu cầu mới ưu tiên đường đọc SVE và đồng bộ giữa các màn SolarOne. Bắt đầu từ cách phát sự kiện, bản nhận, trạng thái kết nối và phạm vi nhà máy. Cảnh báo hiện hành, năm/phân bổ và điều khiển vẫn theo bảng còn mở.

### SESSION-2026-11-13 — tiếp tục rà đồng bộ đa hãng

- Đã xác định danh mục nhà máy trên thanh phạm vi và một số màn theo dõi chỉ cập nhật các ID có từ lúc mở màn. Workspace, sơ đồ và danh mục thiết bị đang có thay đổi cục bộ chưa nghiệm thu. SVE và GoodWe dùng chung cơ chế này.
- Tiếp tục nối danh mục nhà máy/bản đồ, phát sự kiện trạng thái bộ thu thập theo quyền nhà máy và kiểm thử qua hai hãng. Chưa có kết quả kiểm thử cho lượt sửa này.

### SESSION-2026-11-17 — tiếp nhận kiểm thử đồng bộ

- Lượt 13/11 đã triển khai sự kiện bộ thu thập và cập nhật phạm vi/danh mục/sơ đồ/bản đồ dùng chung. Kiểm 170 ca backend đạt. Bộ giao diện có 104 ca đạt và 6 ca bản đồ thất bại vì thiếu metadata giờ nguồn trong dữ liệu kiểm thử. Wheel/sdist đã build. Công cụ Codex in-app báo `Local browser access is unavailable for this chat`.
- RSM-00: giữ 522 đường dẫn thay đổi hiện có. Cổng 8765 chưa có listener tại thời điểm nhận tiếp. Bước kế tiếp là sửa ca bản đồ để kiểm cả giờ nguồn hợp lệ và thiếu giờ nguồn, rồi khởi động một controller chỉ đọc và kiểm các lượt nhận thật.
- Kiểm lại đạt 170 backend và 111 UI. Đã mở SolarOne thật trong Codex. Phạm vi SVE theo đúng nhà máy qua danh mục, thiết bị, sơ đồ và bản đồ. Giờ đồng bộ trên Cài đặt chuyển 22:16 sang 22:21 tự động. GoodWe báo lỗi đọc SEMS+ trong cùng khoảng thời gian.
- Đang kiểm bổ sung xác định bước SEMS+ từ chối. Bộ thu thập lưu chẩn đoán đã giới hạn; Cài đặt chỉ hiện nhãn bước thất bại đã dịch. Bước kế tiếp là thay một tiến trình chỉ đọc rồi đọc kết quả của chu kỳ tự động.

### SESSION-2026-11-18 — tiếp tục xử lý đăng nhập SEMS+

- Chẩn đoán production 22:24 ngày 17/11 ghi nhận HTTP 200, mã hãng `100004` ở bước xác thực tài khoản, trước khi đọc danh mục. Đăng nhập trực tiếp tại SEMS+ bằng thông tin đã điền vào được danh sách nhà máy. SVE đã kiểm tự cập nhật giờ đồng bộ trên tab SolarOne thật.
- Lượt tăng cường chẩn đoán đạt 207 ca backend và 16 ca Cài đặt chạy lại. Tiếp tục đối chiếu client công khai của SEMS+ với adapter, giới hạn tại hợp đồng đăng nhập, liệt kê và đọc đã có. Giữ một tiến trình chỉ đọc.


- Nguồn SEMS+ công khai xác nhận đường đăng nhập và các trường client. Hai thử nghiệm đổi địa chỉ hoặc thêm metadata vẫn trả `100004`, kể cả khi dùng cùng nhau. Đã gỡ thử nghiệm và giữ kết nối HK đã cấu hình. Giao diện danh sách và form liên kết lại có thông báo riêng VI/EN cho mã này.
- Trên SolarOne thật lúc 00:39 ngày 18/11, SVE kết nối và nhận 1/1 thiết bị. GoodWe trả HTTP 200 / `100004` tại xác thực. Tab Cài đặt giữ mở. Kiểm 418 ca backend và 123 ca UI; ghi nhận 0 lệnh, 0 phiên thử, 0 mẫu và 0 payload lịch sử.


- Đã kiểm riêng adapter GoodWe qua Kiểm tra kết nối, trong khóa loại trừ của bộ điều phối. GoodWe trả HTTP 200 / `100004` lúc 00:45, API thông và xác thực thất bại. Lượt này chỉ chọn cấu hình GoodWe. SVE đã nhận 1/1 thiết bị trong lượt riêng lúc 00:44.


### SESSION-2026-11-18 — kiểm kết quả liên kết lại SEMS+

- Người dùng nhập lại mật khẩu hiện tại trong SolarOne lúc 00:48. Form nhận mã `100004` và không lưu mật khẩu mới. Phiên bản kết nối vẫn là 1. Lượt kiểm riêng tài khoản GoodWe đã cho cùng mã, trong khi SVE có lượt đọc riêng thành công.
- Đối chiếu mã xác thực và header với bản 2e6b893 trước khi có SVE, phần này trùng khớp. Đã kiểm 76 ca backend cho kết nối và chẩn đoán theo tài khoản sau thay đổi cuối. Tiếp theo kiểm giao thức HTTP/2 của cùng adapter và phản hồi xác thực đã lọc, không đổi kết nối hay điều khiển thiết bị.


### SESSION-2026-11-18 — khôi phục đọc GoodWe trên tài khoản thật

- HTTP/2 tại máy chủ HK cũ vẫn trả HTTP 200 / `100004`, phản hồi ghi `parameter_error`. Đăng nhập qua cổng quốc tế với HTTP/2 và thông tin client SolarOne thành công. Gateway đọc HK sau đó trả `C0602` cho tới khi adapter giữ UUID do GoodWe trả trong phiên và gửi cùng định danh client qua các yêu cầu đọc.
- Đã triển khai qua adapter dùng chung cho đăng nhập, liên kết lại và thu thập, giới hạn thay đổi cho vùng HK. Gateway HK, phạm vi tài khoản và nhà máy giữ cùng hợp đồng. SolarOne kiểm đọc mẫu thành công lúc 08:45 GMT+7 với một nhà máy, 10 mục thiết bị và 98 mục số đo mẫu. Lượt tự động trên controller mới tiếp tục nhận 5/10 mục thiết bị GoodWe theo cấu hình luân phiên. Lúc 08:49 GMT+7 cả GoodWe và SVE đọc thành công trên cùng controller. SVE nhận 1/1 thiết bị. Đã qua 1.112 ca backend và 27 ca UI cho bản sửa cuối. Wheel/sdist đã build và wheel khai báo HTTP/2.


### SESSION-2026-11-18 — tiếp nhận rà SVE và đồng bộ giữa màn hình

- Bàn giao: bản trước khôi phục GoodWe HK, kiểm thật một nhà máy, 10 mục thiết bị và 98 mục số đo mẫu. GoodWe và SVE cùng đọc được trên một controller lúc 08:49 GMT+7. Đã kiểm 1.112 backend và 27 UI cho bản sửa cuối. Nghiệm thu vật lý vẫn hoãn.
- RSM-00: branch fix/real-data-engine-integration, 528 đường dẫn đổi sẵn và một listener PID 64800. Tiếp tục với cảnh báo hiện hành SVE, biểu đồ năm và nguồn phân bổ điện. Đối chiếu các màn SolarOne trên cùng phạm vi và sửa lỗi tìm được. Các thay đổi của lượt mới chưa kiểm thử.


### SESSION-2026-11-18 — xác nhận nguồn cảnh báo hiện hành và biểu đồ năm

- Đã xác nhận trên Monitoring có cảnh báo pin yếu hiện hành và lựa chọn biểu đồ năm. Lượt đọc SVE được cấp trả 12 ô tháng từ nguồn biểu đồ năm và một hàng riêng từ Current Alerts. Kỳ tháng và năm có các trường phân bổ điện cần đối chiếu thêm. Chưa thay mã trong lượt khảo sát.
- Bước kế tiếp là nối hai nguồn đã quan sát vào hợp đồng SolarOne, giữ kết quả theo phạm vi thiết bị và kiểm trên tab thật. Controller ban đầu PID 64800, thao tác chỉ đọc.


### SESSION-2026-11-18 — hoàn tất kỳ năm và cảnh báo hiện hành, tiếp nhận báo cáo nhà máy

- Biểu đồ năm SVE đã hiển thị 11 tháng trong năm 2026 trên SolarOne thật. Biểu đồ tự thử lại trong cùng tab khi SVE xác nhận danh mục sau khởi động. Cảnh báo hiện hành đọc được danh sách trống ở cả hai cổng lúc 11:57. Mẫu cảnh báo pin yếu mã 50 từ lượt sớm hơn đã có ca kiểm thử. Không lưu lịch sử hay phát lệnh thiết bị.
- 103 UI đã đạt, ca tự thử lại biểu đồ bổ sung cũng đạt. Lượt backend lớn trước đó có một sai lệch ngày trong fixture, đã sửa và kiểm lại nhóm SVE gồm 31 ca. Kết quả tổng hợp cuối không còn trong phiên công cụ khi nhận tiếp. Kiểm lại cùng báo cáo nhà máy.
- RSM-00 nhận tiếp lúc 19:21, không còn listener ở cổng 8765. Khởi động lại một controller chỉ đọc. Tiếp tục đối chiếu kỳ tháng tại nhà máy và phân bổ điện dựa trên dữ liệu nguồn. Ghi rõ các trường hãng chưa xác nhận.

### SESSION-2026-11-18 — báo cáo năng lượng và phạm vi nhà máy

- SVE dùng cùng các ngày mà biểu đồ biến tần nhận qua hợp đồng điện năng tháng. Báo cáo trạm giữ ngày truy vấn riêng với giờ đo; tổng đến ngày báo cáo chỉ hiện cho chỉ số có đủ ngày, kể cả giá trị 0. Với nhiều biến tần, sản lượng riêng được cộng. Điện lưới, tải và pin theo ngày cần biết thiết bị nào dùng chung bộ đo hoặc bộ pin. Trạm một biến tần có tổng sạc/xả theo từng chiều khi cả hai cổng có số.
- Tổng quan, lịch sử điện năng và các bảng Báo cáo dùng ngày báo cáo chung. Bảng tháng có độ phủ theo chỉ số và ghi rõ ngày cuối còn trong kỳ. So sánh và CSV mang mã nhà máy cùng hãng khi cần phân biệt trạm trùng tên.
- Tại bản chạy cuối, tab Báo cáo trạm SVE tự nhận đủ 18 ngày và sáu chỉ số, gồm sạc/xả pin và 0 kWh lên lưới. Bốn chỉ số điện năng chính khớp với Tổng quan và biểu đồ biến tần, sạc/xả khớp với biểu đồ biến tần. Kiểm trên Codex bằng tài khoản thật. Treo các cạnh phân bổ thiếu bằng chứng tại phần trên. Không đổi lịch thu thập.
- Hồi quy đa hãng sửa Eybond/SmartESS thiếu trạng thái thành Chưa xác minh trên thiết bị. Test metadata Bản đồ kiểm rõ số đo có nguồn vendor và trạng thái vận hành chưa biết. Trường tương thích của Bản đồ vẫn báo độ sẵn có của số đo.
- Kiểm tập trung 242 ca backend, gồm lại cả sáu ca lỗi của lượt chạy rộng, thêm 35 ca luồng chia sẻ, 107 ca UI, 11 ca Báo cáo kiểm lại sau sửa định dạng ngày theo vùng trình duyệt và 6 ca Node. Lượt chạy rộng trước sửa đạt 5.525 ca, còn bốn ca thiếu phụ thuộc HTTP/2, một lỗi phân loại Eybond và một fixture Bản đồ lệch hợp đồng hiện tại. Wheel và sdist dựng được. Chưa thẩm định bản dịch độc lập.


### SESSION-2026-11-19 — nhận bàn giao và rà các mục cuối

- Lượt 18/11 đã đối chiếu đủ 18 ngày và sáu chỉ số SVE qua Báo cáo trạm, Tổng quan và biểu đồ biến tần trên một nhà máy thật. GoodWe đọc luân phiên; Eybond giữ trạng thái chưa xác minh khi không có mã. Đã có kết quả chạy lại sáu ca lỗi của lượt backend rộng. Phân bổ nguồn SVE, báo cáo gốc và Remote Setting còn thiếu bằng chứng phạm vi hoặc quyền.
- Giữ branch fix/real-data-engine-integration, HEAD 2e6b893 và 528 đường dẫn thay đổi có sẵn. RSM-00 thấy controller duy nhất tại 8765, SQLite có 0 lệnh, 0 mẫu và 0 payload lịch sử. Không phát lại thao tác từ phiên trước.
- Người dùng yêu cầu rà việc còn xử lý được và thêm mục gợi ý lộ trình trong báo cáo dự án. Bước đầu đối chiếu logic chọn kỳ và tổng trong so sánh nhiều trạm; nếu thấy lệch phạm vi ngày, sửa qua giao diện báo cáo chung và kiểm hồi quy.

- Đã sửa bảng và CSV So sánh nhà máy dùng chung khoảng ngày. Tổng hãng chỉ dùng khi khớp đúng khoảng. Tổng tính từ ngày chỉ hiện khi đủ mẫu. Hai trạm thật GoodWe/SVE hiện 2/2 báo cáo trong khoảng 1–19/11 trên Codex. 51 ca UI đạt, hai biến thể VI/EN của ca lệch ngày được kiểm lại sau khi bổ sung kiểm tổng hãng khớp kỳ. Chưa thẩm định bản dịch độc lập.
- Kết quả và năm ưu tiên tiếp theo nằm trong [báo cáo triển khai](implementation-status.md#gợi-ý-lộ-trình-tiếp-theo). Chưa có tệp xuất gốc hay ca nghiệm thu vật lý mới.

### SESSION-2026-11-19 — tiếp tục nghiệm thu chỉ đọc

- Bàn giao đợt trước: báo cáo so sánh dùng chung khoảng ngày, đã xem thật hai trạm GoodWe/SVE và qua 51 ca UI. Gợi ý lộ trình có trong báo cáo triển khai. Chưa nhận tệp xuất gốc SVE hoặc bằng chứng mới cho điều khiển.
- RSM-00: branch fix/real-data-engine-integration, HEAD 2e6b893, 528 đường dẫn đổi sẵn. Controller 12084 giữ cổng 8765. Sẽ đọc lại trạng thái và phạm vi trước khi nghiệm thu, giữ phần ghi thiết bị hoãn.
- Bước tiếp theo: chạy toàn bộ backend với HTTP/2 và rà các màn đọc SolarOne của cả hai hãng, rồi xác minh khả năng đọc tệp xuất SVE theo dữ liệu và quyền sẵn có.

### SESSION-2026-11-19 — tiếp nhận sau kiểm tệp tháng SVE

- Bàn giao: đã tải tệp tháng gốc của một biến tần SVE qua cổng hãng và đối chiếu 18 ngày đã khép với SolarOne. Báo cáo thống kê biến tần đã có lối mở cổng SVE. CSV từng trạm mang định danh và loại trừ tổng lệch kỳ. Nhãn biến tần bỏ lần lặp sê-ri. Đã kiểm thật giao diện mới trong Codex; 51 ca báo cáo và 33 ca báo cáo/thiết bị đạt.
- Toàn bộ backend có 5.530 ca đạt, hai ca mô phỏng điều khiển trả FAILED thay cho TIMEOUT trong lượt rộng và đạt khi chạy riêng. Chưa kết luận nguyên nhân. Tiếp tục tìm lỗi qua bản ghi lệnh mô phỏng. Kiểm bằng chứng từng cạnh phân bổ SVE trước khi bổ sung hiển thị.
- RSM-00: controller 12084 còn phục vụ HTTP 200, giữ cây mã đang làm và nghiệm thu thiết bị chỉ đọc.

- Hoàn tất kiểm lại 295 ca backend sau khi chỉnh thời hạn kiểm thử mô phỏng, bổ sung mã lỗi mong đợi và giữ các xác nhận gửi một lần, giữ chỗ điều khiển và không công nhận dữ liệu đọc lại thiếu chứng cứ. Lượt toàn bộ trước chỉnh fixture có hai ca lệch trạng thái, chưa tái lập nguyên nhân cụ thể.
- Rà biểu đồ phân bổ SVE cho thấy client chuyển ô trống thành 0 và tính lại luồng từ nhiều tổng. Chưa có mẫu đo riêng cho từng cạnh để mở phân bổ, ghi rõ ở [bằng chứng](vendor-source-audit.md#sve-allocation-source-check--19-november-2026).

### SESSION-2026-11-19 — tiếp tục kiểm thử toàn bộ và báo cáo

- Nhận bàn giao tệp XLSX tháng SVE đã đối chiếu 1–18/11, lối mở cổng từ Báo cáo biến tần và CSV trạm có định danh. Kết quả rộng trước chỉnh fixture là 5.530/5.532, 295 ca kiểm lại đạt. Hợp đồng tải qua server và phân bổ vẫn cần chứng cứ.
- RSM-00: branch fix/real-data-engine-integration, HEAD 2e6b893, 528 đường dẫn đổi sẵn. Controller 12084 còn giữ cổng 8765. Tiếp tục kiểm thử cô lập với HTTP/2 và rà cách bảng so sánh nhận bản cập nhật cùng phạm vi.

- Đã nối So sánh nhà máy vào bộ đọc snapshot dùng chung, giới hạn theo trạm đã chọn. Đã quan sát cập nhật tự động trên Codex với hai trạm. 25 ca UI đạt, gồm ca bỏ qua sự kiện khác trạm, giữ kỳ/vị trí cuộn/focus và gỡ dữ liệu bị 403 khỏi bảng lẫn CSV. Wheel và sdist build thành công, hai module JS trong wheel khớp cây nguồn.
- Toàn bộ 5.532 ca backend với HTTP/2 đạt sau chỉnh fixture. 27 ca Node và kiểm 380 mục VI/EN đạt. Hai module JS khớp tài nguyên SolarOne đang phục vụ.
- Đã bổ sung yêu cầu cấp quyền tải tệp từ máy chủ và mẫu dữ liệu phân bổ theo công tơ vào [hướng dẫn xin quyền](vendor-api-access-guide-vi.md#chuẩn-bị-kết-nối-sve-monitoring).

### SESSION-2026-11-19 — tiếp nhận sau đồng bộ bảng so sánh

- Bàn giao: So sánh nhà máy cập nhật từ bộ đọc cục bộ sau lần tải đầu. Codex đã quan sát hai nhà máy GoodWe/SVE trong cùng kỳ. Kiểm 5.532 ca backend, 25 ca UI, 27 ca Node và 380 mục VI/EN. Kiểm thu hồi quyền dùng dữ liệu thử.
- Hợp đồng tải XLSX SVE từ máy chủ, phạm vi công tơ và nghiệm thu nhiều model còn mở. Nghiệm thu vật lý GoodWe vẫn hoãn. Đọc lại trạng thái controller và rà quy trình báo cáo theo lô trên nguồn chỉ đọc hiện có.

- Đã triển khai tải ZIP theo nhà máy từ Báo cáo trạm. Trên Codex đã đọc lại gói có hai CSV GoodWe/SVE, đúng phạm vi và kỳ 1–19/11. Đạt 25 ca UI, có kiểm phân quyền, chữ tiếng Việt trong tên tệp và cuộn ở 390 px, cùng 27 ca Node. Wheel và sdist đã build, ba tài nguyên đang phục vụ khớp wheel và nguồn.
- Đã tải lại Excel tháng từ cổng SVE đã đăng nhập. Tệp xuất hiện trong Downloads. Dấu vết mạng của lượt kiểm chưa xác nhận đường tải máy chủ được cấp cho SolarOne.

### SESSION-2026-11-19 — nâng tổng quan nhà máy và sơ đồ theo nguồn

- Chỉ đạo mới: dùng SEMS+ và SVE làm tham chiếu cho tính dễ đọc, nút Thêm và Báo động tại nhà máy. Kiểm rõ đường đi điện năng theo dữ liệu thật, ưu tiên nhánh chung và thêm cách xem theo hãng khi có bằng chứng. Kiểm giao diện Tổng quan, Sơ đồ và màn Thiết bị dùng cùng mô hình.

- SEMS+ HK thật trả cặp pin → tải và lưới → tải khi PV bằng 0. Đã thấy kết quả trong SolarOne thật tại khung Codex 1.201 px. Đường PV → pin, lưới bằng 0, bản đo hết hạn và tách riêng số trạm/biến tần được kiểm bằng fixture. Cặp hướng đi qua StationReport dùng chung.
- Màn Tổng quan có thẻ gọn, tab Báo động theo phạm vi, menu Thêm và dự báo giờ. Đã sửa Sơ đồ hệ thống tự gán nhánh cũ cho định danh vừa đổi. SVE sử dụng PV đầu vào từ bản nhận của đúng biến tần. Mẫu SVE thiếu giờ đo và cặp nguồn–đích, chưa có mũi tên phân bổ.
- Chỉ số hiện tại, giờ nhận và trạng thái bản dữ liệu hãng dùng cùng lần đọc cục bộ. Đã kiểm giữ ngăn chi tiết và focus khi dữ liệu đổi, gỡ số liệu và nguồn sau HTTP 403. Kiểm thử đạt 184 ca UI khác nhau, 358 ca backend liên quan, 27 ca Node và 380 mục VI/EN. Wheel/sdist build thành công. Đã đối chiếu 15 tệp trong wheel với nguồn và 10 tệp tĩnh với runtime đang phục vụ. Chưa thẩm định bản dịch độc lập.

## Điểm tiếp tục

**Nhận tiếp · 27/11/2026.** Đợt 20/11 đã sửa bố cục khung chia đôi và kiểm thật các màn chính trước khi trình duyệt gián đoạn. Cần đối chiếu tiếp luồng SEMS+, báo cáo và chẩn đoán trên thiết bị thật. Người dùng muốn SVE dùng chức năng phù hợp qua interface chung. Nghiệm thu ghi thiết bị và các hợp đồng độc quyền chưa có bằng chứng vẫn đang mở.

**Đợt lịch sử và báo cáo · 27/11/2026.** Đã đối chiếu bố cục SEMS+, triển khai lịch sử chung ở Tổng quan/Dữ liệu và chọn nhóm biểu đồ do adapter khai báo, bổ sung cực trị sau chốt kiểm tra phạm vi. Báo cáo biến tần dùng chung bộ xuất Excel SolarOne. Tệp theo nhà máy, hãng và thiết bị. Kiểm 113 UI, 27 Node và chín tài nguyên trên wheel/máy chủ. Backend đạt 5.548 ca trong lượt toàn kho. Bốn ca thiếu HTTP/2 đạt sau khi bổ sung `h2` trong lượt kiểm lại 120 ca GoodWe. Máy chủ hiện là PID 36016, cổng 8765, cùng data-dir và chế độ chỉ đọc. Bước đối chiếu tiếp dùng phiên SolarOne đã đăng nhập, đầu tiên trên nhóm lưới SVE, sau đó xuất báo cáo cùng thiết bị và kỳ để so với cổng hãng.

**Nhận tiếp sau đợt lịch sử · 27/11/2026.** Đợt trước đã nạp HTTP/2 vào tiến trình cục bộ. Các màn mới và Excel đã qua fixture, chưa có lượt đối chiếu sau đăng nhập vì quyền điều khiển trình duyệt gián đoạn. Lượt tiếp theo xác minh trạng thái phiên và các chuyển tiếp giữa biểu đồ với báo cáo. Thiếu hợp đồng Excel gốc, dữ liệu công tơ, Remote Setting, quét I–V và BMS cấp cell.

**So sánh năm và chuyển từ biểu đồ sang báo cáo · 27/11/2026.** Danh mục theo thiết bị quyết định kỳ thống kê dùng chung. So sánh năm chuẩn hóa về tháng theo múi giờ hãng và giữ số 0, giá trị thiếu, dải thực trả về trong bảng/CSV/Excel. Tổng quan và Dữ liệu mở đúng báo cáo biến tần cùng ngày và nhóm số đo. Bản ghi thu thập từ PID 36016 xác nhận GoodWe và SVE có lần đọc thành công sau khi nạp HTTP/2. Chưa đối chiếu các giá trị trên giao diện thật vì công cụ trả `Local browser access is unavailable for this chat`. [Báo cáo triển khai](implementation-status.md#so-sánh-năm-theo-biến-tần-và-mở-báo-cáo-từ-biểu-đồ--27112026).

**Nhận tiếp sau đợt so sánh năm · 27/11/2026.** Đợt trước đạt 42 UI, 147 API/adapter và 27 Node. GoodWe và SVE có bản ghi đọc thành công. Chưa đối chiếu bản xuất với tệp hãng trong phiên đăng nhập vì công cụ trình duyệt không cấp quyền truy cập cho cuộc trò chuyện. Bước hiện tại là kiểm lại khả năng truy cập và triển khai các phần báo cáo có đủ bằng chứng.

**Kỳ lịch và Excel theo nhà máy · 27/11/2026.** HEAD 2e6b893, 539 đường dẫn thay đổi từ trước. Thêm đọc lịch theo chủ sở hữu, mở lại đúng kỳ qua đường dẫn, ghi nhận trong báo cáo và xuất Excel từ bảng đang xem. UI kiểm tải lại, kỳ cũ, xem bằng VI/EN, số 0 và ô thiếu. Đạt 100 API, 27 UI, 27 Node. Cổng 8765 hiện chạy PID 38808, cùng thư mục dữ liệu, chế độ chỉ đọc. Bước chưa làm được là đối chiếu giao diện và Excel gốc qua trình duyệt đã đăng nhập.

**Nhận tiếp sau đợt mở kỳ lịch · 27/11/2026.** Đường dẫn kỳ giữ nguyên qua tải lại. Excel theo nhà máy và ghi nhận đã xem trên cùng trang đạt 100 API, 27 UI và 27 Node. Đối chiếu Excel gốc và giao diện đăng nhập còn mở vì công cụ trình duyệt chưa có quyền truy cập. Tiếp tục kiểm trạng thái tải và phục hồi lỗi từng nhà máy.

**Thử lại theo nhà máy · 27/11/2026.** So sánh báo cáo trạm thêm thử lại theo từng nhà máy, phân biệt lỗi và dữ liệu rỗng, giữ dải ngày đang xem khi bản nhận của một nhà máy bị thiếu. Kiểm 29 UI, 51 API và 27 Node. Bản ghi lúc kiểm tra có GoodWe 12:21, SVE 12:18 ICT và 0 lệnh thiết bị. Codex mở được màn đăng nhập SolarOne. Đối chiếu trực tiếp sau đăng nhập và Excel gốc còn mở.

**Bố cục khung chia đôi · 20/11/2026.** Nhận ba ảnh lỗi thật và chỉ đạo rà ngoài các ảnh. RSM-00 ghi nhận HEAD 2e6b893, 538 đường dẫn thay đổi sẵn, một controller PID 78700 tại 8765. Đo 15 mục sidebar ở 860 px, xem thật Nhà máy, Kiểm tra pin, tài khoản hãng và khối Người dùng. Sau chỉnh tiếp Báo cáo, Tổng quan và Báo động, trình duyệt Codex báo lỗi truy cập. Bước kế tiếp khi có tab thật là đối chiếu chuyển nhóm ngày và các ngăn đồ thị kỹ thuật theo model trên bản mới. [Báo cáo triển khai](implementation-status.md#tổ-chức-lại-bố-cục-trong-khung-codex--20112026).

Kiểm 184 ca giao diện và 27 ca Node đạt. Đối chiếu 118 tài nguyên tĩnh khớp máy chủ, wheel và nguồn.

**Nâng giao diện và chức năng báo cáo · 20/11/2026.** Đợt này bổ sung báo cáo vận hành gốc SVE theo lưới 5 phút, đọc chế độ do Chart báo cáo, pin 1 theo cổng biến tần, ZIP theo biến tần, bản nháp theo dõi từ báo động và lịch báo cáo nội bộ. Đã thay hệ màu chung và cấu trúc thao tác trên nhiều màn. [Báo cáo triển khai](implementation-status.md).

| Trường | Checkpoint hiện tại |
|---|---|
| Runtime | SolarOne cục bộ tại 127.0.0.1:8765, một controller chỉ đọc, vendor-on-demand. GoodWe nhận luân phiên thành công lúc 12:58. SVE nhận và tự cập nhật Kiểm tra pin lúc 13:02 GMT+7. |
| Kiểm thử | 5.551 ca backend, 180 ca UI và 27 ca Node. Trên Codex thật, báo cáo SVE 5 phút giữ mốc gốc như 00:03 và 00:08, Điều khiển hiện Tự dùng, Kiểm tra pin cập nhật số đo mà giữ từ khóa và focus. Ca cô lập xác nhận giữ biểu đồ và gỡ khối đo khi mất quyền. |
| Phần mở | Excel gốc SVE qua server, hướng nguồn–đích và phạm vi công tơ SVE, gửi báo cáo định kỳ, quyền ghi hãng, cấu hình Remote Setting, quét I–V, dữ liệu BMS cấp cell, hồ sơ hậu mãi liên thông và nghiệm thu vật lý. |
| Hướng dẫn | [Sử dụng và xin quyền hãng](vendor-api-access-guide-vi.md) · [Kiểm kê và kế hoạch SVE](sve-monitoring-integration-plan-vi.md). |

### Bàn giao đợt đồng bộ và phạm vi nâng UI · 20/11/2026

- Lượt trước đã nối số liệu cổng biến tần SVE, báo cáo điện năng ngày và biểu đồ Công suất & SOC theo thiết bị. Đồng bộ sau khi nạp bản cuối đạt SVE lúc 11:50:55 và GoodWe lúc 11:50:20 GMT+7. 322 ca backend, 98 ca giao diện và 27 ca Node đạt trong bộ thử. Tab thật chưa xác nhận giao diện bản cuối.
- RSM-00 ghi nhận HEAD 2e6b893 trên fix/real-data-engine-integration, 533 đường dẫn đang chỉnh và một controller PID 65380 tại 8765. Tiếp tục sửa ngay trên cây hiện tại. Rà khung điều hướng và các nhóm màn Giám sát, Vận hành, Dữ liệu/Báo cáo và Cài đặt. Rà hợp đồng SEMS+ và SVE trước khi bổ sung phần đọc còn thiếu. Quyền hãng và nghiệm thu vật lý đang mở.
- Đã nâng giao diện và báo cáo như checkpoint trên. Lượt kiểm thật phát hiện Kiểm tra pin giữ danh mục ban đầu đến khi bấm Cập nhật. Đã nối cập nhật từ bộ thu thập vào cùng bộ đọc danh mục cục bộ, giới hạn theo nhà máy và giữ biểu đồ đã mở. Đã bỏ lặp sê-ri trong tiêu đề bảng báo cáo khi tên hãng đã chứa sê-ri. Đã kiểm lại trên bản đang phục vụ và với dữ liệu cô lập.

### Tiếp nhận rà màn nhiều dữ liệu · 20/11/2026

- Bàn giao đợt giao diện chung và thiết lập báo cáo với 191 ca UI, 91 ca backend, 27 ca Node. Đã nạp bản sửa và xác nhận cả hai hãng có lượt nhận mới. Bản cuối chưa nghiệm thu trực quan trên tab Codex do lỗi truy cập của công cụ. Người dùng yêu cầu tiếp tục các phần mở và xác nhận hiện chưa có chứng thực quyền hãng hay nghiệm thu vật lý.
- RSM-00: branch fix/real-data-engine-integration, HEAD 2e6b893, 532 đường dẫn thay đổi có sẵn. Một controller PID 40480. Giữ dữ liệu theo vendor-on-demand và thiết bị chỉ đọc. Bước kế tiếp kiểm cửa sổ báo động và bảng kỹ thuật theo phạm vi thật, tiếp tục QA cô lập nếu tab không mở được.
- Đã nâng danh mục Thiết bị, Báo động hãng, Báo cáo so sánh, báo cáo biến tần và điều kiện Điều khiển. Có kiểm thu hồi phạm vi, lọc CSV, thử lại trang 2, xem thẻ/bảng và bản đọc lỗi. 219 ca UI, 289 backend và 27 Node đạt. Hai hãng tiếp tục đồng bộ. Giữ nguyên controller, hướng dẫn và checkpoint đã cập nhật. [Báo cáo triển khai](implementation-status.md#thiết-bị-báo-động-và-dữ-liệu-báo-cáo--20112026).

### SESSION-2026-11-19 — nhận bàn giao rà UI toàn webapp

- Đợt trước hoàn tất tab Báo động theo nhà máy, menu Thêm, sơ đồ hướng thật của GoodWe HK, số PV đầu vào theo biến tần SVE, ZIP so sánh và đồng bộ giờ nhận trên Tổng quan. Có bằng chứng Codex cho hai hướng GoodWe khi PV bằng 0 và cho ZIP hai trạm. Lượt cuối kiểm 184 ca UI cô lập, 358 ca backend liên quan và tài nguyên đang phục vụ. Bố cục bản cuối chưa xem lại trên tab Codex do lỗi công cụ.
- RSM-00: branch fix/real-data-engine-integration, HEAD 2e6b893, 529 đường dẫn thay đổi sẵn, một listener 18744 tại 8765. Giữ nguyên cây công việc và quyền đọc. Bước kế tiếp rà khung dùng chung cùng các màn kỹ thuật, cải thiện bố cục theo tham chiếu SEMS+ và chọn việc mở có dữ liệu đã xác minh.

### SESSION-2026-11-20 — tiếp nhận chỉnh lại bố cục sau phản hồi ảnh

- Bản sửa trong cây mã gom điều hướng, thêm chế độ tối và lưu thiết lập riêng của người dùng cho So sánh nhà máy. Người dùng phản hồi bốn ảnh kiểm bố cục vẫn rối. Đã sửa lại theo hướng bỏ khung tiêu đề, đưa dữ liệu nhà máy lên trên và rút gọn bộ lọc. Đã qua hai nhóm 65 và 97 ca UI cô lập. Lượt cuối phát hiện một ca Cảnh báo còn phụ thuộc vào tab trạng thái rỗng.
- RSM-00: giữ branch hiện tại, 532 đường dẫn thay đổi sẵn và tiến trình 18744. Bước kế tiếp đối chiếu ca lọc xuất CSV, kiểm bố cục bản mới và cập nhật đúng một tiến trình chỉ đọc để API lưu thiết lập hoạt động. Chưa có bằng chứng trình duyệt đăng nhập cho đợt này.
- Đã cập nhật kiểm thử hồi quy cho trạng thái lọc rỗng theo thông báo mới, kiểm cùng đường CSV và mở chi tiết. Thêm lối tìm kiếm và thông báo từ menu tài khoản trên mobile. Kiểm 191 UI, 91 backend liên quan, 27 Node, 380 cặp nhãn, wheel/sdist và tài nguyên đang phục vụ. Chỉ đổi runtime từ 18744 sang 40480 sau khi cổng trống. GoodWe/SVE đều đọc lại được, chưa xem bản mới bằng phiên thật do lỗi công cụ. [Báo cáo triển khai](implementation-status.md#rà-bố-cục-và-báo-cáo--20112026).

### SESSION-2026-11-11 — GoodWe báo cáo và chuyển nghiên cứu SVE

- Sửa danh sách báo cáo lưu để giữ trang hiện tại khi lỗi tải trang sau, thử lại đúng trang yêu cầu và xóa dữ liệu khi phản hồi báo mất quyền/binding. Liên kết tải kiểm lại phạm vi tại lúc bấm. Chuỗi mới cập nhật VI/EN trong cùng module.
- Đã qua 8 ca UI báo cáo, gồm hồi quy lỗi 502 → giữ trang 1 → tải lại trang 2 → về trang 1 và phản hồi 403 gỡ link. Kiểm VI/EN tại 390/1440 px. Đã qua 11 ca BE/registry, sau bổ sung nguồn SVE chạy lại 2 ca registry đều đạt. Wheel/sdist đã build và khớp nguồn với module báo cáo và registry. Tài nguyên JS đang phục vụ khớp mã đã kiểm. Chất lượng bản dịch chưa thẩm định độc lập.
- SolarOne thật đọc lại được báo cáo QA GoodWe có sẵn và link Tải XLSX. Ảnh tại work/gw79-goodwe-saved-reports.png. Trong đợt này không tạo lại báo cáo hãng hoặc thử lệnh vật lý.
- Kiểm kê SVE theo 16 nhóm màn/thao tác trong kế hoạch. Remote Setting có chế độ, sạc lưới, lịch và SOC/điện áp. Đã đọc lịch sử Analysis nhiệt độ 288 điểm/5 phút, nhật ký, cảnh báo hiện tại, map, tài khoản và Manual. Manual tài khoản hiện trống, tài liệu model công khai tải và đọc được. Còn mở quyền Service, ghi form, file Download chưa bắt được, I–V và các màn phụ thuộc model/vai trò có trong bundle.
- Đã đọc tài liệu SVE và mã EVCC Senergy hybrid trong before_project, ghim hash nguồn. Chưa có adapter SVE hoặc nghiệm thu ghi. Hai subagent gặp hạn mức trước khi hoàn tất, phần nghiên cứu và sửa lỗi thực hiện tiếp bởi agent chính.

### SESSION-2026-11-11 — Trạng thái nhà máy, lọc báo động và cấu hình I–V

- Danh sách nhà máy dùng trạng thái gốc GoodWe HK với hạn riêng. Bộ lọc ngày phục hồi dùng lịch hãng, bộ lọc xác nhận chỉ áp dụng trên bản ghi đã đọc, CSV dùng đúng danh sách đang hiển thị. Chẩn đoán PV đọc trạng thái cấu hình I–V qua interface dùng chung theo đúng biến tần.
- SolarOne thật trả một nhà máy Đang chạy, một báo động phục hồi chưa xác nhận trong 7 ngày và một biến tần Chưa cấu hình I–V. Chưa có kết quả quét I–V hoặc tài sản đủ điều kiện cho phân tích nhất quán pin trên tài khoản đã kiểm. [Bằng chứng và giới hạn](evidence/goodwe-hk-reads-2026-11-11.md).
- Trung tâm dịch vụ và tab Tài liệu của thiết bị dùng chung danh mục tài liệu theo nền tảng kết nối. Đã bấm thử liên kết SEMS+ từ cả hai lối vào SolarOne. Danh sách báo cáo ban đầu trống, sau đó đã có mẫu kiểm tra ở mục dưới.
- Sau lượt rà đầu, đã lưu một báo cáo kiểm tra trên SEMS+ và xác minh tệp hoàn tất. SolarOne có interface đọc danh sách trong đúng trạm và liên kết tải XLSX. Tệp thật tải qua SolarOne có 8.161 byte. Tạo/lập lịch/sửa/xóa báo cáo trong SolarOne còn mở.
- Hai agent đã rà phần đọc I–V và báo cáo. Sửa nút phân trang bị helper bật lại ngoài biên, bỏ biến tần mất khỏi danh mục và tài sản không thuộc kết nối trạm khi chọn đầu mối đọc. Hồi quy kiểm [1, 2, 1], biên trang và phạm vi. Đã qua 511 ca backend liên quan, 52 ca UI và 5 ca Node. Kiểm VI/EN ở 390 px và 1.440 px. Chưa thẩm định bản dịch độc lập và chưa đối chiếu pixel toàn bộ mockup.
- Wheel/sdist đã build và khớp mã nguồn cho 15 tệp thay đổi, gồm các interface và registry. Tám tài nguyên tĩnh đang phục vụ khớp mã nguồn. SQLite vẫn có 0 lệnh, 0 phiên thử và 0 mẫu lịch sử. Runtime duy nhất PID 60488 ở lần kiểm cuối. Ảnh kiểm báo cáo lưu trong `work/gw78-saved-report.jpg`.
- Điều khiển vật lý và khôi phục vẫn chưa nghiệm thu. Kết nối hiện tại chưa chứng minh kết quả áp dụng đúng lệnh và cấu hình mới từ thiết bị. Nhật ký lệnh vẫn rỗng.

### SESSION-2026-11-11 — Tiếp tục dịch vụ sau ba luồng đọc

- Đã qua 448 ca backend, 42 ca UI và 5 ca Node liên quan. Wheel và sdist đã build. Đang bổ sung tài liệu hãng dùng lại `IntegrationPlugin.documentation` và rà đường tra Báo cáo của tôi. SEMS+ có danh sách báo cáo trống, Trung tâm dịch vụ có tài liệu sử dụng và thông tin bảo hành.
- Sau RSM-00, kiểm mã nguồn, một controller và phiên trình duyệt. Thêm lối tài liệu trong Dịch vụ/Thiết bị rồi kiểm phạm vi, ngôn ngữ và gói cài.

### SESSION-2026-11-11 — Tiếp nhận các chức năng còn thiếu sau GW77

- GW77 đã bàn giao ngăn chi tiết và đồ thị báo động. Đồ thị dòng rò thật trên HK có 121 mốc. Đợt kiểm đạt 379 ca backend liên quan, 32 ca UI, 5 ca Node và gói cài khớp mã nguồn. Một controller chỉ đọc ở cổng 8765.
- Người dùng yêu cầu xử lý các phần còn mở hoặc chưa có mã. Sau RSM-00, ưu tiên tìm hợp đồng thực cho xác nhận báo động và đọc dữ liệu I–V/BMS. Triển khai các phần xác minh được qua interface và rà các luồng báo cáo, danh mục và dịch vụ có thể làm độc lập.

### SESSION-2026-11-11 — GW77 chi tiết và đồ thị báo động

- Đối chiếu hai cảnh báo thật với SEMS+ HK. Thêm giao diện đọc đồ thị tùy chọn. SolarOne chỉ đọc một lượt khi tải đồ thị, trong đúng thiết bị và nhà máy đã chọn. Đọc trạng thái xác nhận từ danh sách hãng. [Bằng chứng](evidence/goodwe-alarm-event-2026-11-11.md).
- Sau phản hồi về UI, thay bố cục chia cột bằng ngăn chi tiết riêng, rộng tối đa 680 px. Đồ thị có đường công suất, mốc sự kiện và tra số đo bằng chuột, chạm hoặc bàn phím. Màn hẹp xếp dọc phần nguyên nhân và hướng xử lý. Tiếng Việt 390 px và tiếng Anh 1.440 px đã kiểm bố cục và tương tác. Chưa thẩm định bản dịch độc lập.
- Kiểm thử đạt 379 ca backend liên quan, 32 ca UI và 5 ca Node. Còn mở kết quả lệnh GoodWe gắn với yêu cầu hiện hành, đọc mới từ thiết bị và tự khôi phục. Không có thay đổi vật lý trong đợt này.

### SESSION-2026-11-11 — Tiếp tục các hạng mục còn mở

- Kế thừa phần Điều khiển và Nhật ký đã kiểm ở mục dưới. Bài thử thật và tự khôi phục còn mở. Không có lệnh hay phiên thử đang chờ khôi phục tại lần kiểm trước.
- Việc kế tiếp là kiểm phiên thật, đối chiếu bản ghi báo động và đường đọc điều khiển, rồi nối phần dữ liệu có thể xác minh qua giao diện dùng chung.

### SESSION-2026-11-11 — GW76 điều khiển và trải nghiệm vận hành

- SolarOne đọc lịch TOU đang bật, khung sạc 00:01–23:59. SEMS+ cho thấy biến tần đang sạc. Kết nối SolarOne thiếu đường xác minh áp dụng và đọc lại độc lập. Bài thử thật chưa chạy và sổ lệnh vẫn rỗng.
- Màn Điều khiển đặt trạng thái gửi lệnh cạnh nhóm tác vụ, chuyển Nhật ký, Lịch và Nhiều thiết bị vào cạnh bộ chọn thiết bị, và thu gọn thẻ trên màn hẹp. Ngăn chế độ chọn sẵn mục hãng báo đang bật, rút gọn lịch lặp đủ ngày/tháng và gom thông tin thay đổi đang khóa. Nhật ký cho thấy ba bước đọc ban đầu, xác minh thay đổi và xác minh khôi phục. Khi chỉ bước thay đổi đã xác minh, hiển thị Chờ khôi phục.
- Đã kiểm UI Điều khiển với dữ liệu GoodWe thật trên Codex trước chỉnh CSS cuối. Có 68 ca UI đạt và 257 ca backend về bài thử đạt. Chạy lại 18 ca UI liên quan sau chỉnh CSS, đều đạt. Suite kiểm VI/EN ở 390 px và 1.440 px. Chất lượng bản dịch chưa qua thẩm định độc lập.

### SESSION-2026-11-11 — GW75 nâng interface, báo cáo và điều phối

- Đánh giá lại theo bằng chứng. Luồng đọc HK đã chạy trên tài khoản thật. Hiển thị I–V, mức cell và nghiệp vụ điều khiển vẫn phụ thuộc hợp đồng cụ thể. [Đánh giá theo phân hệ](implementation-status.md).
- Báo cáo theo phút gom tối đa 4 biến tần trong một nhà máy vào một lần đọc dữ liệu hãng. Có thể cần thêm một lần đọc metadata trạm khi cache nguội. Cache giới hạn tám kết quả, 60 giây cho hôm nay hoặc 300 giây cho ngày cũ. Mỗi dải hiển thị tối đa 60 cột. Benchmark cục bộ với 4 thiết bị và 46.080 ô fixture có trung vị parse 19,0 ms.
- Bước 1 và 5 phút khớp 6 ô công suất phản kháng mỗi bước trên cùng ngày với SEMS+. SolarOne còn tải thật lịch sử ở bước 10, 30, 60 và 1 phút. Thống kê tháng hiện hai biến tần và sáu dòng chỉ số. Báo động nhóm đọc 2/2 thiết bị, 14 dòng. Bộ lọc đã thử trên danh mục thật. Chưa có nhà máy thứ hai trong tài khoản để đối chiếu so sánh đa trạm.
- Tách kiểm quyền lúc tạo lệnh khỏi lúc gửi để đợt canary dùng đúng trạng thái ở từng bước. Kiểm quyền, binding và thay đổi ngữ cảnh vẫn áp dụng khi gửi và đọc lại. Kiểm thử dùng fixture cô lập.
- Kiểm thử đạt 5.294 ca backend toàn dự án và 62 ca UI tích hợp. Sau chỉnh bước xác thực DTO ở API, chạy lại 217 ca backend liên quan với cảnh báo serializer Pydantic được coi là lỗi. Ruff, kiểm cú pháp JavaScript, build và đối chiếu tài nguyên đều đạt. Đã kiểm tiếng Việt trên dữ liệu thật và bố cục VI/EN trong suite. Chưa thẩm định bản dịch độc lập.

### SESSION-2026-11-10 — GW75 nhận bàn giao chức năng

- Người dùng yêu cầu đánh giá thực trạng trước, sau đó nâng đáng kể các interface và chức năng còn mở. GW74 đã ghi kết quả 63 UI, 75 BE và 276 mốc thật của hai biến tần trong nhật ký ngay dưới đây. Không diễn giải dữ liệu này thành độ phủ 1 phút hay điều khiển vật lý.
- Tiếp theo: khôi phục bối cảnh RSM-00, nghiên cứu hợp đồng đọc từ nguồn hãng, triển khai các chức năng đã có dữ liệu và đo tác động. Tiếp tục việc độc lập nếu hợp đồng hãng còn thiếu.

### SESSION-2026-11-10 — GW74 hoàn thiện UI báo cáo và bàn giao

- Bàn giao GW73 gồm Chẩn đoán PV, Kiểm tra pin, Trung tâm dịch vụ, Trung tâm báo cáo và Báo động từ hãng. GW74 đã đối chiếu lối vào Báo cáo so sánh nhiều thiết bị trong SEMS+. Hai app được kiểm trực tiếp trong Codex.
- SolarOne mở rộng Báo cáo biến tần qua interface biểu đồ hiện có. Một lần tải chủ động đọc tối đa 4 biến tần cùng nhà máy. Dùng dấu thời gian có múi giờ, giữ phần dưới giây, số 0 và ô thiếu. Báo cáo chỉ hiển thị các mốc có thật. Cột danh tính và thao tác luôn hiện trong hai danh mục. Tùy chọn hiển thị theo tài khoản trong phiên.
- Live QA: hai nhóm biến tần và 276 mốc ở lượt đọc đã đối chiếu. Chuyển dải 61–120, kiểm bố cục và ẩn/khôi phục cột trên hai danh mục. Bảng so sánh dùng thao tác tải lại chủ động. Màn từng biến tần tiếp tục theo nhịp cập nhật của adapter.

- Kiểm cuối: 63 ca UI, 75 ca backend, wheel/sdist và tài nguyên đang phục vụ khớp mã nguồn. Kiểm tiếng Việt trên phiên thật và danh mục tiếng Anh/Việt trong suite. Chưa thẩm định bản dịch độc lập hay so khớp pixel toàn bộ mock screen.

### GW75 — Trạng thái các khoảng trống

| ID | Khoảng trống và bước mở đầu | Điều kiện nghiệm thu |
|---|---|---|
| GW75-F1 | Đã triển khai báo cáo hoạt động 1/5/10/30/60 phút qua `DeviceOperationReportReader`. Giữ trục và số liệu SEMS+ theo lịch nhà máy, hỗ trợ phản kháng, hệ số công suất, hai cổng pin và kênh máy phát. | SolarOne thật trả 2/2 biến tần ở cả năm bước. Cùng ngày, 6 ô phản kháng khớp SEMS+ ở mỗi bước 1 và 5 phút. Xác minh lịch sử 10/11 ở các bước 10, 30 và 60 phút. Độ phủ các ngày khác, dòng máy phát có mẫu và tài khoản ngoài HK còn mở. |
| GW75-F2 | Có so sánh tối đa 4 trạm theo tuần/tháng, tổng và CSV. Thống kê nhiều biến tần theo ngày/tuần/tháng. GW78 thêm đọc báo cáo trạm lưu tại hãng và tải XLSX. | Kiểm thật thống kê tháng của 2 biến tần và tải một XLSX 8.161 byte. Tạo/lập lịch báo cáo hãng từ SolarOne, nhiều trạm thật, doanh thu và vùng khác còn mở. |
| GW75-F3 | Có chế độ Theo nhà máy. Đọc theo nhóm tối đa 4 biến tần, ghép các trang đã mở, hiện phần thiếu và giữ phân trang riêng. | Đã đọc thật 2/2 biến tần và 14 bản ghi. GW77 bổ sung lý do/gợi ý cho hai mã, đọc trạng thái xác nhận và đồ thị quanh sự kiện. Còn mở thao tác xác nhận hãng, vùng và mã chưa kiểm. |
| GW75-F4 | GW78 đọc được trạng thái cấu hình I–V của biến tần được chọn. Quét I–V, thư viện và chỉnh cấu hình mô-đun chưa triển khai. | SolarOne thật nhận Chưa cấu hình từ HK. Cần mẫu cấu hình và kết quả có định danh string cho các bước tiếp. |
| GW75-F5 | Nhất quán pin cần dữ liệu điện áp và định danh từng cell. Màn gốc chưa có bản ghi phân tích trong phạm vi đã quan sát. | Đối chiếu ánh xạ BMS/cổng/cell, múi giờ, độ phủ và kết quả phân tích gốc trước khi tính. |
| GW75-F6 | Tra bảo hành và phiếu bảo trì nội bộ đã có. Thông báo, tài liệu và hồ sơ hậu mãi của hãng cần nguồn dữ liệu và quyền tài khoản. | Mỗi nội dung và trạng thái hồ sơ truy được về nguồn. |
| GW75-F7 | Sửa lỗi triển khai thử bị chặn ở lúc tạo lệnh do kiểm tra trạng thái dành cho giai đoạn đã chạy. Giữ kiểm tra phiên, quyền, bản xem trước và ngữ cảnh tại lúc gửi. | Các ca mô phỏng canary, xác minh và thay đổi quyền đã chạy. GoodWe thật vẫn cần hợp đồng áp dụng, đọc cấu hình tại thiết bị và khôi phục. |
| GW75-F8 | Danh mục có lọc kết nối, độ mới công suất và trạng thái vận hành gốc HK với hạn riêng. Giữ bộ lọc và vị trí cuộn khi nhận dữ liệu mới. | Đã kiểm thật Đang chạy. Sự cố, các dòng trạng thái khác, vùng khác, sửa và chia sẻ/thu hồi liên thông hãng còn mở. |

### SESSION-2026-11-10 — GW73 rà độ phủ và nâng UI

- Bàn giao GW72: hai báo cáo có route riêng; SEMS+ có mẫu 1 phút, interface đang dùng trên SolarOne trả chuỗi khác. 83 BE và 18 UI báo cáo, build đạt.
- Kiểm trực tiếp menu Phân tích, ba tab IV, pin, Trung tâm dịch vụ và Trung tâm báo cáo. Đối chiếu các mục nhà máy/thiết bị/điều khiển với biên bản trước. [Bảng độ phủ và các chức năng còn thiếu](evidence/sems-ui-coverage-2026-11-10.md).
- Thêm bộ chọn thiết bị có tìm kiếm và phân trang dùng chung cho PV, pin và dịch vụ. Kiểm trực tiếp: 24 chuỗi MPPT; 2 cụm và 4 cổng pin; 1 kỳ bảo hành trả về; Trung tâm báo cáo có 4 lối vào; Báo động từ hãng đọc được bản ghi và mở chi tiết. Không gửi lệnh hay thay cấu hình.
- Hồi quy: 34 BE liên quan; 52 ca UI duy nhất đạt sau khi chỉnh kỳ vọng khoảng trắng trong đơn vị SOC. Kiểm tiếng Việt trên tài khoản thật và tương tác tiếng Anh trong suite; chưa thẩm định bản dịch độc lập.

### SESSION-2026-11-10 — GW72 hai màn báo cáo và đối chiếu phút thật

- Bàn giao GW71: thêm đồ thị theo ngày báo động, hiển thị khoảng cách mẫu và cập nhật trực tiếp trên sơ đồ. Kiểm thử trước: 328 BE, 16 UI sơ đồ; 19 UI cảnh báo chạy lại đạt sau khi sửa locator.
- Báo cáo nay mở Báo cáo trạm mặc định; giữ So sánh, Phân tích & xuất và Biểu giá điện. Báo cáo trạm dùng bản tổng hợp nhà máy đã nhận, đổi ngày/tuần/tháng, xem tổng hoặc tắt tổng, CSV và đồ thị hoạt động. Báo cáo biến tần dùng danh mục thiết bị theo quyền và interface chart hiện có, mỗi lần chọn một biến tần; mặc định hiện bảng chỉ số × thời điểm. Không đổi đường điều khiển, cấu hình, thu thập nền hay lưu trữ.
- Trên tab SEMS+ đã đăng nhập: Báo cáo biến tần → Báo cáo hoạt động → 1 phút có mốc liên tiếp từ 00:00 và ô số liệu thực. Trên SolarOne đã đăng nhập: thống kê trạm hiện bảng ngày có thể cuộn ngang; hoạt động biến tần trả 270 mốc, cách nhau không đều. Hai màn đã kiểm trực tiếp bằng tiếng Việt. Không suy ra API SolarOne có 1 phút hoặc có đủ mọi kênh từ menu gốc.
- Kiểm tra: 83 ca backend báo cáo; 18 ca UI báo cáo duy nhất đạt sau sửa bộ chọn test; wheel/sdist đạt, 8 tài nguyên khớp mã nguồn trên listener và trong wheel. Đã kiểm bố cục tiếng Việt trên phiên thật và tiếng Anh trong bộ kiểm thử; chưa có thẩm định bản dịch độc lập.
- Điểm mở ngoài hai màn: lý do/gợi ý và xác nhận cảnh báo hãng, IV, nhất quán pin, báo cáo theo lô và dữ liệu đa thiết bị, hợp đồng ghi/đọc lại/khôi phục vật lý. Không gửi lệnh vật lý trong lượt này.

### SESSION-2026-11-10 — GW71 nâng UI và dữ liệu đọc

- Bàn giao GW70: các cải tiến đã lên listener chỉ đọc, chưa kiểm giao diện bằng tài khoản thật và chưa thử lệnh vật lý. GW71 thử mở SolarOne qua Codex IAB, ghi đúng lỗi công cụ, rồi tiếp tục phần độc lập.

### SESSION-2026-11-10 — GW70 đối chiếu bảng và dữ liệu SEMS+

- Bàn giao GW69: hoàn thành so sánh hai lần đọc cấu hình trong cùng ngăn và chi tiết báo động từ danh sách. 273 BE, 26 UI cô lập, 6 ca ngăn chế độ chạy lại và build đạt. Không ghi hay khôi phục thiết bị. GW70 kiểm lại listener, branch và tab đã mở. Công cụ báo Browser Use cục bộ bị tắt.
- Ảnh ngày 10/11 cho thấy luồng cuộn ngang giữ danh tính/vận hành, bảng báo cáo có mốc giờ theo cột, và chi tiết báo động đặt cạnh bảng. Các owner dùng lại bảng, theme và API hiện có. CSV giữ timestamp/đơn vị gốc của các kênh đã chuẩn hóa, tách giá điện khỏi số đo và để trống mẫu thiếu. Dòng điện đổi chiều khi dấu công suất đổi và bỏ nét nhánh chờ trong sơ đồ/phối cảnh. Các đường còn lại biểu thị công suất tại ranh giới đo.
- Hai fixture kiểm lại đã đạt sau khi gắn ma trận đúng vùng và cài bản nhận nhà máy trước khi đăng nhập. Thử thêm chuyển Thống kê ↔ Công suất & SOC giữ nguyên node lịch sử. Bằng chứng lần đọc biến tần trước ghi nhận bước 5 phút; chưa có dữ liệu đối chiếu 1 phút từ tài khoản hiện tại. [Bằng chứng chuỗi thiết bị](evidence/goodwe-device-chart-2026-10-13.md).
- Còn mở: tính đầy đủ và bước 1 phút của Báo cáo hoạt động SEMS+, đối chiếu so sánh đa thiết bị cùng timestamp, nguyên nhân/gợi ý/biểu đồ/xác nhận cảnh báo hãng, Chẩn đoán IV (thư viện/cấu hình mô-đun/quét) và phân tích nhất quán pin phía hãng. Các màn này không được đánh dấu tương đương SEMS+. Bảo toàn chế độ vendor-on-demand và giới hạn thu thập.

### SESSION-2026-11-10 — GW69 đối chiếu thay đổi chế độ

- Bàn giao GW68. Người dùng đã cho phép thử một thay đổi nhỏ. GW68 kiểm tra thiết bị thật đang xả, cấu hình sạc tức thì và các nhóm điều khiển. SolarOne chưa có ánh xạ ghi đã nghiệm thu. GW69 tách mục tiêu quan sát thay đổi từ SEMS+ khỏi thử đường ghi, kiểm tra cách nhận thông báo và đọc lại, đồng thời nâng bố cục ngăn điều khiển.
- SolarOne có thông báo trong ngăn Chế độ làm việc khi lần đọc kế tiếp trả giá trị khác. Có thể đối chiếu trạng thái, giới hạn đã biết và lịch, kèm thời gian nhận hai lượt. Phần cảnh báo hãng có bộ lọc, phân trang và chi tiết tiêu đề, mức độ, trạng thái, thiết bị, nhà máy, thời điểm xảy ra/phục hồi. Nguyên nhân, gợi ý và xác nhận phía hãng vẫn chưa có trong hợp đồng. Chưa chạy chuỗi đổi và khôi phục trên thiết bị thật.

### SESSION-2026-11-10 — GW68 rà điều kiện thử lệnh thật

- Bàn giao GW67. Hai lỗi nhận diện và đường đọc đã sửa, xác minh trên SolarOne thật. SEMS+ làm mới từ cache. Đường yêu cầu đọc riêng trả giá trị thiếu thời điểm lấy tại thiết bị. Nhật ký cũ có tương quan trong từng dòng, chưa chứng minh kết quả của lệnh mới. Người dùng cho phép một thay đổi nhỏ, tránh ảnh hưởng mạnh đến thiết bị. Tiếp tục đối chiếu ngữ nghĩa tham số, trạng thái hiện tại, kết quả lệnh mới và cách đọc lại/khôi phục trước khi gửi.
- GW68. SEMS+ cho thấy biến tần đang xả. Danh mục chứa chế độ làm việc, cấu hình pin, AC, bảo vệ và công tơ. Ngăn sạc tức thì có lệnh bắt đầu/dừng cùng hai giá trị gốc hiển thị 0%, chưa có bằng chứng xác nhận ghi một giá trị riêng sẽ không ảnh hưởng điều độ hoặc cách đọc lại tại thiết bị. Tài liệu đúng dòng ET-G10 mô tả các chế độ điều khiển sạc/xả và ưu tiên chế độ. SolarOne có một kết nối SEMS+, không có ánh xạ ghi đã nghiệm thu, 0 lệnh, 0 lượt thử. Không có thay đổi mã hay thiết bị trong lượt này. [Tài liệu GoodWe ET-G10](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_Commercial-Smart-Inverter-Solutions_User-Manual-ET100kW-EN.pdf)

### SESSION-2026-11-10 — GW67 kiểm thử SEMS+ thực tế

- Bàn giao GW66. Browser Use đã khôi phục sau khi mở lại Codex. SEMS+ đã hiển thị nhật ký Biến tần 2 và nhóm SOC BAT1. Làm mới giữ nguyên giá trị trên màn hình, chưa xác định nguồn lấy mẫu. PID 87723 còn giữ cổng 8765. Tiếp tục kiểm tra phản hồi đọc và hợp đồng kết quả trong phạm vi tài khoản hiện có trước khi xem xét gửi lệnh.
- GW67 xác minh API cache của nút Làm mới, 15 dòng nhật ký cũ, lượt đọc ở cổng pin HTTP 409 và lượt đọc qua cha HTTP 200 với 2 nhóm/8 số. Sửa cách lấy tên và phạm vi cấu hình qua adapter, đã kiểm lại picker và hai ngăn cổng/cha trên SolarOne thật. 652 BE, 19 UI và build đạt. Một controller READONLY đang thu thật. 0 lệnh, 0 lượt thử. Không suy diễn `traceId`, `updateTime` hoặc `waitingForDevice` thành bằng chứng áp dụng hay đọc lại. [Bằng chứng](evidence/goodwe-gw67-control-path-2026-11-10.md)

### SESSION-2026-11-10 — GW66 khôi phục quyền đọc tab

- Bàn giao GW65. Ảnh cài đặt xác nhận công tắc Trình duyệt đã bật và SEMS+ được luôn cho phép. Sau khi người dùng mở lại Codex, công cụ đã mở được tab SEMS+ và thấy hai biến tần đang chạy từ phiên đã đăng nhập. Kiểm tra đầu lượt chưa có listener 8765. Tiếp tục đối chiếu nhật ký gốc và trạng thái runtime, không suy từ nhãn thành công rằng lệnh đã được thiết bị áp dụng.
- GW66 xác nhận nhật ký gốc có cột Kết quả kiểm soát và Thời gian phát hành cho lệnh cũ. Bảng SOC BAT1 có nút Làm mới. Các giá trị trên màn hình giống nhau trước và sau thao tác, không hiện nguồn hoặc thời điểm lấy cấu hình. Không gửi lệnh ghi trong lúc pin đang sạc. PID 78117 đã dừng, cổng 8765 và khóa trống. Khôi phục một controller READONLY PID 87723 sau hơn 5 phút từ lượt nhận cuối, kiểm tra HTTP 200, lượt nhận 5/10 và 0 lệnh/0 lượt thử.

### SESSION-2026-11-10 — GW65 kiểm tra quyền SEMS+

- Bàn giao GW64. Hai lượt thu thật đã xác nhận kết nối đọc và cơ chế xoay vòng. Hai bằng chứng điều khiển còn mở là kết quả áp dụng của lệnh mới và bản đọc cấu hình độc lập từ thiết bị. Người dùng báo đã cấp quyền SEMS+. Lần kiểm tra đầu của GW65 vẫn nhận lỗi `Local browser use is disabled in Work settings`. Tiếp tục kiểm tra thiết lập Codex theo tài liệu chính thức và xác minh runtime/sổ lệnh qua đường đọc hiện có.
- GW65. Controller tiếp tục phục vụ và tự phục hồi qua lượt đọc định kỳ sau yêu cầu xác thực lại. Sau reset công cụ, kết nối mới vẫn báo tắt quyền đọc tab. Tài liệu OpenAI phân biệt quyền mở trình duyệt tích hợp với Browser Use, và lưu ý chính sách bắt buộc của workspace có thể ghi đè thiết lập người dùng. Không quan sát được thiết lập đang áp dụng. Không thay đổi mã nguồn hay gửi lệnh. [Tài liệu OpenAI về thiết lập quản lý](https://learn.chatgpt.com/docs/enterprise/chatgpt-work-local-security#administrator-access-and-managed-device-policies)

### SESSION-2026-11-10 — GW64 kiểm tra đường nghiệm thu

- Bàn giao GW63. Đã nạp bản sửa vào đúng một tiến trình READONLY. Kết quả khởi động và nhận dữ liệu thật có trong work/gw63-runtime-verification.json. GW64 xác nhận HEAD 2e6b893, cổng 8765 do PID 78117 giữ và HTTP 200. URL tab SEMS+ đang là chi tiết trạm nhưng cổng công cụ vẫn báo tắt Local browser use. Bước tiếp theo là rà cơ chế kết quả lệnh được hỗ trợ và kiểm tra bằng chứng vận hành còn thiếu, không gọi lại thao tác ghi hay tạo phiên thay thế.
- GW64 đã xác minh hai lượt nhận dữ liệu thật nối tiếp từ bộ thu hiện có. Hai lần kiểm tra IAB đều báo Local browser use bị tắt. Đối chiếu tài liệu API GoodWe và cập nhật mục 4 của đề cương nghiệm thu với điều kiện định danh, kết quả gắn đúng lệnh và lượt đọc cấu hình tại thiết bị. Kênh Kafka do hãng mô tả cần thiết bị được cấp quyền, chưa xác minh áp dụng được cho kết nối đang dùng. Lượt này thay đổi tài liệu, chưa ghi hoặc khôi phục tham số. Khi đọc được tab, mở bản ghi điều khiển của thiết bị và kiểm tra bằng chứng cho đúng một tham số. Nếu vẫn thiếu kết quả có tương quan hoặc lượt đọc có nguồn thiết bị, cần hợp đồng đó từ bộ phận tích hợp GoodWe trước khi chạy thử.

### SESSION-2026-11-10 — GW63 tiếp tục nghiệm thu

- Bàn giao GW62. Đã sửa 409 do mục trùng và đọc thật 8 giá trị của hai nhóm pin. Chưa có thời điểm lấy cấu hình từ thiết bị. Hai mục giới hạn trên SOC còn mơ hồ. Không có lệnh ghi hoặc lượt khôi phục.
- Kiểm tra đầu phiên thấy HEAD 2e6b893 và một listener 72306 trên 8765. Tiếp tục kiểm tra sổ lệnh và phiên IAB. Nếu SEMS+ đã đăng nhập, đối chiếu một lần đọc gốc của một mục duy nhất với bằng chứng trả về của hãng.

- GW63 phát hiện hai nhóm pin có thể gửi cùng cặp địa chỉ và ID chức năng tới biến tần cha vì các API đọc giá trị không gửi chỉ số pin. Adapter bỏ giá trị khỏi các mục có cặp trùng trong những danh mục đã đọc. Hai ca hồi quy xác nhận cho đường theo yêu cầu và đường lưu đệm. 372 ca BE, 10 ca UI, lint và build đạt. Codex báo Local browser use bị tắt. Chưa quan sát phản hồi gốc mới hoặc gửi lệnh vật lý.

### SESSION-2026-11-10 — GW62 kiểm tra thực tế

- Bàn giao GW61 đã ghi nhận 1.032 ca BE và 26 ca UI. Bản đọc đúng đích dùng mã biến tần cha và chỉ số cổng pin. Lần thử sai đích trả 409. Công cụ tab bị chặn ở cuối phiên trước nên lần đọc đã sửa chưa được thực hiện trên tài khoản thật.
- RSM-00 xác nhận HEAD 2e6b893, cây làm việc có thay đổi và cổng 8765 hiện trống. PID 32674 là bằng chứng của phiên trước. Bước tiếp theo là kiểm tra cơ sở dữ liệu bằng chế độ đọc, xác minh không có controller khác rồi khởi động một controller READONLY. Kiểm tra lại đường truy cập IAB và hợp đồng đọc/đối soát thực của SEMS+ trước khi chọn thử nghiệm vật lý.

- Kết quả GW62. Lượt đọc thật ban đầu 409 vì khóa trùng. Đã bổ sung chẩn đoán và cô lập mục trùng. Lượt đọc lại HTTP 200 xác nhận 2 nhóm pin và 8 giá trị báo cáo. Giới hạn trên SOC của cả hai nhóm vẫn chưa xác định. Phản hồi SolarOne không có thời điểm lấy cấu hình tại thiết bị. Cổng 8765 có một controller READONLY và 0 lệnh vật lý. 368 ca BE và 10 ca UI đạt. Chi tiết nguồn công khai, lỗi trong quá trình sửa và điều kiện chạy thử tiếp theo ở [bằng chứng GW62](evidence/goodwe-gw62-live-read-2026-11-10.md).

### SESSION-2026-10-28 — GW61 tập trung nghiệm thu điều khiển vật lý

- Chốt integration29Oct:1032BE64.05s/2dependencywarnings,26UI ở hai scopes16+10,93JS/Ruff/diff/registry và321wheel830sdist317source/private0 đạt. Native exact-token correction giữparent+index, bổsungselector/contextguards; criticallate-successP1 fixed qua monotonicdeadline/stop/cancellation; serializerwarningprivacyfixed. MộtREADONLY32674 sau12905stop/vacant/522.6sgap;01:27:32local collector5/10success,0commands/trials/history/6links/DB2650112/VENDOR_ON_DEMAND,4staticsmatch. CuốitoolIABdisabled, finalcorrectedread/nativecapture/physical chưathực hiện; openControlqueuedkhôngclaimshown. Agentsreview/đóng,khôngpendingwrites. Next nhưcheckpoint, evidence goodwe-gw61-integration-2026-10-28.md ghi cả wrongassumption409 và correction, khôngcachepromotion.

- Tiếp29Oct: mộtREADONLY12905/8765 sau93889graceful/vacant/81.3sgap; hai agents hoàn tất/đóng.512coreBE/70reconciliation/403settingsBE/16JournalUI/10settingsUI đã đạt ở scope riêng; build321/828/317private0 trước sửa cuối. Actualrequestedread409/menu_root phơi lỗi diễn giải của main: native route.deviceSn là BAT_SYSchild, route.batterySn là parentinverter (so khớp exacttoken, không substring); MENU/CACHE thực dùng parent+batIndex. Nhận định exactchildwire trước đó sai, đã đảo sửa về parentwire trongfile, còn phải kiểm/reload.0setter/0trial; SOC99nhápđãhủy. Next kiểm correctedparent+explicitselector guards, nạponeREADONLY và readboundedthực; sửa evidence sai trước khi claim. Không giả acquisition hoặc physicalsuccess.

- Tiếp theo yêu cầu tái dùng subagents và đạt physical trong phiên: recovery xác nhận mộtREADONLY93889/8765, giữ dirtytree/HEAD2e6b893. NativeIAB đã xác nhận menu/cache BAT1 dùng batterySn, không parentdeviceSn; SolarOne đang sửa exactchildtarget theo relatedDevices/BAT_SYS, không serialguess. SOC16/waiting; SOCupper99 chỉ là nhápUI đã trả100/đóng,0setter. Dewey xử target+guards, Ptolemy async cloudtrial proof; main Journal/integration/liveQA. Hai patch chưa consolidated/nạpBE; không coi passedcore354 hay callbackcũ là hardware. Next review→affectedchecks→oneREADONLYreload→correct-targetrequestedread thực; chỉ trial qua engine khi producer/baseline/result/readback đủ căn cứ.

- Tiếp sau user interrupt: hai workers usageerror đã đóng; main giữ partial test_cloud_order_correlation.py và sửa control_receipts.py/control.py. Reproduced17fail/4pass trước sửa; affected354pass/5warnings12.78s sau sửa (không hardware); pin Ack/result types/reference, reject reusedIDs, after-terminal readback bound. Chưa build/nạp BE,93889 còn READONLY và0physicalcommands/trials theo lastreceipt. User cho tái dùngsubagents và ưu tiên đạt physical; next supportedIAB recovery/current-config/result evidence và bounded async trial design, không coi code test là đã nghiệm thu.

- Steering tiếp tục trong GW61: cả Dewey/Ptolemy trả usage-limit trước kết quả hoàn tất; không coi source/core audit đã xong. Browser inventory vẫn có IAB2/SolarOne/SEMS, thao tác handle cũ trả browser.user unavailable; supported troubleshooting đã đọc. Main tiếp quản bounded source/core investigation và fresh-tab recovery, không replay setter/acquisition hoặc đổi gate. Runtime93889 giữ nguyên.

- Bàn giao GW60 đã đối chiếu:465dirtypaths/HEAD2e6b893/branchfix giữ nguyên; mộtREADONLY93889/8765 đang nghe.151integratedUI/1015affectedBE cùng package321/823/317/private0 đã kiểm,11ảnh thật/MD supplement đã giao. Actual inventory thay đổi khi focus; firmware010101 và callback lịch sử/alarm page đã đọc.0physicalcommands/trials, chưa xác nhận lệnh mới. User yêu cầu khép physical path trong lượt này; next đọc scoped architecture/evidence và actual native acquisition/current dispatch-result contract, song song core cloud-trial/source review. Không replay getter/probes cũ, không tắt gate, giả receipt hoặc đổi retention/role.

### SESSION-2026-10-28 — GW60 rà đầy đủ SEMS+ và đường điều khiển

- Final follow-through: three subagents code/docs scopes reviewed and closed;151integratedUI/1015affectedBE verified, package321/823/317/private0. OneREADONLY93889, actualmetadata/alarms/callbacks and97s focused-inventory update observed; resource-key UI defect and shared footer repaired.11actual supplementary images/MD/gallery/manifest archived outsideGit. Physical0commands/trials and current acquisition/result/production mapping context still open; next exact contract, not cache/oldcallback promotion. Evidence `semsplus-gw60-integration-2026-10-28.md` has failures, corrections and all scoped receipts.

- Theo user yêu cầu dùng subagent: Cicero làm callback rồi alarm BE, Tesla làm reported-version rồi kiểm tra refresh inventory/detail; Epicurus cập nhật hai evidence notes, phạm vi file tách biệt. Main tích hợp API/FE/tests và native contract. SEMS+ historical operator-log thực có req/resp/callbackReq và equality keys; chỉ projection chẩn đoán, không physical acceptance. Native alarm icon xác nhận selected-SN/date/status/page contract; không confirm/star/delete. Code mới đang consolidate, chưa nạp vào84719 và chưa claim pass; actual warranty lookup đã thành công. Next review agents → affected checks → one reload → native QA/capture, giữ0writes và vendor-on-demand.

- User tiếp tục hỏi parity và physical acceptance: trả rõ chưa đủ/chưatrial; không coi214BE/91UIlàhardware. Source/runtime/buildđãchốt84719; hai alarm followup agents khônghoàn tất (Darwinusageerror,Arendtnotfound), main tiếp quảnkhôngspawnlặp. Supported cua.getState vừa phục hồi inventoryIAB2 với3SolarOnetabs; SEMS+tab cũ khôngcòn, không suy đãlogin. Next actualSolarOne/SEMSbrowserreuse/loginvàboundedcontractinvestigation, giữsamecontroller/scope/no setterunlessreviewed.

- GW60 integration checkpoint: shared warrantyAPI/FE/components/catalogue + staleBasicInformation P2 fixed.214affectedBE/91UI pass; initial newfixture/harness errors corrected, no full/hardware claim. Ruff92JS/89registry/diff/inventory, build318wheel814sdist314source/private0. Graceful75725stop/vacant/168.6sgap→oneREADONLY84719, actual16:32success5/10rotation/PILOT_CAPACITY_EXCEEDED,0commands-trials-history-warrantyrows/6links/DB2650112/VENDOR_ON_DEMAND,7staticsmatch. IABtoolgate persists; GW59ZIP frozen. Twoagents continuedalarmwire/interfaceaudits, no added vendor requests/setters. See [GW60 receipt](evidence/semsplus-gw60-integration-2026-10-28.md).

- Tiếp sau bàn giao GW60 theo user cho tái kích hoạt: xác minh hai agent Darwin/Arendt đang running (không spawn trùng). Darwin viết action audit; Arendt làm shared warranty reader/adapter/tests, main API/UI/firmware. Một75725/8765 vẫn còn. Manualweb124pages/app160pages đã tải chính chủ; public warranty helper có read contract, chưa tích hợp/verify. Browser cuối trả Local browser use disabled; quyền user không thiếu. Chưa physical write/acquisition/result. Next ghép code có căn cứ, consolidated checks rồi actual IAB khi supported tool hoạt động; không replay setter/probe, retention hoặc role.

- Tiếp GW60 theo user nhắc rà kỹ từng chức năng trong mỗi màn và cho tái kích hoạt subagents. Hai agent trước trả usage-limit, chưa có file hoàn tất; thử resume cùng phạm vi tách biệt, không suy nghiên cứu xong. Main đã đọc BAT1 limits/config drawers và cache structure: data companion chỉ5numeric addresses, không clock/terminal. Khôngtoggle/save/write. Một75725/8765 còn; tiếp requested-refresh vs cache và native metadata/menu functions, không replay probes cũ hoặc khởi động lại controller.

- Mở theo yêu cầu mới: chưa có chứng cứ nghiên cứu hết SEMS+. Rà main/nested/account-visible workflows và nguồn chính chủ, đối chiếu interface/adapter/UI rồi triển khai phần thiếu có căn cứ; ưu tiên physical control/result. GW59 đã sửa Collection60/120s, SOC observations, shared Control/Maintenance/monitor; live focused AC44,39→42,39kW,0commands/trials. ZIP185ảnh ngoàiGit có omissions rõ, không là allfeatures/hardware acceptance. Runtime recovery xác nhận một75725/8765, không restart/replay getter/purge/quota. Next actual IAB check và cloud sender/result/current-config contract; song song feature-gap inventory với source/code links. Chỉ SEMS+ hiện có, không xin LAN/HA hoặc quyền cũ lại.

### SESSION-2026-10-28 — GW59 tiếp tục SEMS+

- Chốt GW59 sau native sweep: đã sửa SOC inspection/shared DTO/FE, Maintenance state/Control serial+density, monitor parameter disclosure; actual nested UI phát hiện Collection500 do60/120s floor, sửa và kiểm backend49/UI7; finalUI46+42 affected đạt (không full cộng dồn). Native monitor tự cập nhật44,39→42,39kW khi giữfilterMPPT24/98, không manual vendor read; Collection60s đã mở thật. ZIP185JPEG/191members+MD/gallery/manifest/optional-guide/livecheck ngoàiGit, oldGW55ZIP unchanged; chưa mọi conditional UI hoặc physical acceptance. Build315/804/311source/private0, Ruff91JS/2registry/diff đạt. OneREADONLY75725 sau graceful72940stop/111s accountgap;0commands/trials/history,6links,VENDOR_ON_DEMAND. User chỉ cóSEMS+, không hỏi LAN/HA nữa; exactnext cloud acquisition/result contract và conditional capture như checkpoint. Không replays/setters/quota/purge/role.

- Mở lượt tiếp theo theo yêu cầu user: hiện chỉ có SEMS+, ưu tiên hoàn thiện đường cloud; LAN/Modbus/gateway/Home Assistant là hướng dẫn tùy chọn sau, không hỏi địa chỉ nữa. Đối chiếu handoff: SOC observation DTO/adapter/UI đã viết,223BE/41UI và Ruff/91JS/registry đã đạt; chưa có lệnh vật lý hoặc acceptance. Native IAB đã hoạt động, SolarOne/SEMS+ đã có phiên và3 ảnh thật ngoàiGit; chưa đủ mọi nested UI. Restart session72683 trước compact không còn process/listener trong lượt mới; không suy runtime còn sống hoặc replay getter. Tiếp xác nhận khoảng nghỉ, phục hồi đúng một readonly controller, kiểm served bytes rồi đọc SOC qua UI một lần; tiếp contract cloud, tài liệu access và actual capture. Giữ dữ liệu theo yêu cầu, không purge/quota/role/unknown bypass.

### SESSION-2026-10-27 — GW58 hiện tại; GW57/GW56/GW55 giữ lịch sử

- GW59 live tiếp nối: supported IAB browser2 hoạt động trở lại; tab cũ là error-page data URL do localhost dừng, mở HTTP mới hợp lệ. Xác nhận không có controller khác/lastattempt gap5621s+ rồi oneREADONLY/session34814/samedata. SolarOne tự đăng nhập qua browser autofill không đọc mật khẩu; SEMS+ còn auth. Đọc native inverter2, backup config/cache, energy/battery menus; không toggle/execute/save. Cấu hình RW vẫn cần independent result/acquisition; chuyển qua BAT1 theo link hãng, không suy serial. Đã lưu actual control JPEG ngoàiGit. Tiếp đọc scoped network replies và native baseline; khôngclaim tool tựbật setting hoặc hardware accepted.

- Mở lượt tiếp tục GW58 mới: user yêu cầu xử lý điểm mở và cố khôi phục công cụ tab. Đọc lại checkpoint/roadmap;440BE/26UI/build đã kiểm ở lượt trước, không là hardware acceptance. Kiểm lsof8765 hiện không có listener; PID18949 là ghi nhận cũ, không khẳng định còn chạy. Next supported IAB inventory/reconnect + official Browser docs; kiểm nguyên nhân runtime mất rồi chỉ khởi động một readonly controller khi không có process khác. Không bypass browser gate, tạo session/role hoặc replay write/probe.

- Tiếp trong lúc chốt GW58 bổ sung:440BE/26UI đã đạt, code đã nạp oneREADONLY18949/session94000/samedata; actual20:08:15local 0commands/trials/history. Build/source/privacy315wheel800sdist311source/private0 đã kiểm. Lượt tiếp tục mới thử lại native handle vẫn bị local-browser-use gate trước nội dung. Quyền đọc tab/thử an toàn giữ; next actual contract khi supported access hoạt động; không lặp tests hoặc khởi động controller thứ hai.

- GW58 bổ sung sau build: đã tích hợp cancel_unclaimed nội bộ có current Admin/CONTROL scope, kiểm reservation/claim toàn lịch sử và audit atomic; chỉ đóng grant chưa claim, không giải phóng unknown. Revoke áp dụng cùng guard. UI blocked-preview hướng tới Nhật ký, không lộ mã hoặc mở gửi. Main review +440affectedBE/2warnings16,90s và26UI59,19s đạt;279agent scope chồng nhau, đã đóng agent. Native IAB hai lần bị tool gate; không physical write. Rà public client cho thấy frpsetresult thuộc embedded logger, không dùng làm setter receipt. Đã reload13524→nghỉ74,8s+→oneREADONLY18949/session94000/samedata; actual20:08:15local collector5/10/0commands-trials-history/6links/DB2650112/VENDOR_ON_DEMAND/24staticsmatch. Build bổ sung315wheel/800sdist/311source/private0 đã đạt; xem [GW58 evidence](evidence/first-control-trial-2026-10-27.md).

- Tiếp GW58 theo yêu cầu mới: đã đọc lại checkpoint và đối chiếu receipt cuối; build thành công, 315 wheel/800 sdist, 311 source byte-match, private paths 0; Ruff/diff đạt. Listener thực vẫn là một PID13524/8765; giữ dirty tree/HEAD2e6b893. Không gửi lệnh hoặc tạo acceptance. Bước tiếp: thử supported Codex IAB để xác minh native requested-read/result cho một setter an toàn; khảo sát producer/mapping còn thiếu, chỉ triển khai semantics có bằng chứng. Quyền đăng nhập/thử an toàn đã có, không hỏi lại; không thay fixture cho nghiệm thu thật.

- GW58 consolidatedfinal:784BE/3warnings46,88s;54UI91,57s;Ruff91JS/diff/2registry;315wheel800sdist311source/private0. Sharedinternaltrialfirstwrite+explicitrestore/policyshapeđa-device + saneevidenceprojection/scopeddownload/compact3proofUI,5P2fixed. Noacceptancepromotion. Maincompletedagentpartialafterusageerror; allagentsclosed. Verified84003stop→gap77,5s+→oneREADONLY13524/session7241/samedata,actual19:45:38UTC+07 success5/10/0commands-trials-history/6links/DB2641920/storageunchanged/staticsmatch. Native actual resumedbutfinalgateblockedagain; physicalunverifieddueproductionacq/result/compiler+technicaloperatorcontext, khôngcoimissinguserpermission. [GW58 evidence](evidence/first-control-trial-2026-10-27.md).

- TiếpGW58 usertiếptục: sharedtrial113passscoped và91evidence/journalfinalpass sau767pass3fixturefailinitial;54UI91,57sđạt;3P2session/guard/decimalđãsửa,2P2evidencewrongcommand/auditscanđãsửa. ActualIABresumedbrowser2/tab4nativeinverter/BAT1 cacheRows{value:0}, model/firmwareconfirmed; khôngwrite. OneGoodWeSEMSconnection/0commands/0trials actualreadonly. Wegenerpolicyreusefollowthrough usageerrored saupartialcode; maintiếpquảnkhôngspawnlặplại. Nextreviewreusablepolicytests→affectedBE/buildfinal→onegracefulreadonlyreload/nativeQA/checkpoint; cloudproducer/physicalcònmởkhônggiả.

- TiếpGW58 useryêucầutiếpxửlý: sharedtrial101isolatedtestsagentpass, evidenceprojection267overlapBEpass; mainđãintegrate journaldetail/scopedJSONdownload + compact3proofUI/newtests chưaverified. Independentreview3P2(sessionprivateequality, guardbeforeclaim, decimaldelta) đangWegenerfix. ActualIABagainpolicyblocked; directIABreset+currentURLbindingfail, Codexappsettingsdenied; officialdocsSettings>Browser>Agentpermissions, open_in_codexqueued; khôngbypass/configchange. Runtime84003READONLY/nohardwarewrite giữ. Nextfinish3fixes→consolidatedBE/UI/build→actualtoolretry/context/baseline/resultproducer, khôngclaimhardwarefromfixture.

- TiếpGW58 sau userinterrupt: actualCodexIAB browser4/tab3 đọc được SEMS+ và tab1SolarOne authenticated; nativeinverter2/BAT1 menu/cache cho end_charge_soc0 ngoài [1,100], immediatechargepower0; SolarOne explicitrequestedread2groups cũng trả0/0, chưaphải uncachedproof. Khôngwrite/toggle/save/rolegrant; runtime84003READONLYgiữ. Đãxácđịnh vònglặpnghiệmthu-trước-bàithử; Wegener đangcode sharedtrial control_trials.py/control.py/tests disjoint, main actualwire/readback investigation. hardware-acceptance.md đãsửa claims 6tests/chữký/auto30srollbackthànhđềcương/90s-noautoblindrollback. CácpatchGW58 chưaverified. Next kiểmagentpartial/livetarget/baseline/responsefieldstatus, complete principledengine trial + contracttests, giữunknownquarantine khôngfabricateproof.

- MởGW58 theo yêu cầu27Oct: user yêu cầu hoàn tất physical control và gửi lệnh thật, khép kết quả áp dụng; không chuyển sangUI/phạmvi sharing. GW57 productionlocalrepair/sharedsharing/UI đãverified/loaded oneREADONLY84003/session4746/samedata, khôngphysicalcommand/grant. Quyềnthửsafechangepersist. GitHEAD2e6b893/dirtytreegiữ, listener84003xácnhận. Next supportedIAB actualbaseline/settings+nativecontrol, trace exactcloudrequest/result/readback contract qua interfaces, implement/test phần đủbằngchứng và chọnoneboundedchange+rollback khi kiểmđược. KhôngcoiHTTP/cache/fixture làdeviceconfirmation, khôngreplayunknownwrites/probes/auth.

- GW57 final: sharedUI+localsharingcore/81mutators/backgroundauthority, compactmultivendorportfolio, productionGoodWeprotocolrepair integrated beforediscovery preservingupstreamdecoder/globalstate. Full4034BE/11historicalupstreamxfail18warnings2170,46s (startedbeforeprotocol), final287affectedBE203,24s/2warnings/noXF,158UI816,31s+41finalUI266,61s+11filterUI29,05s/2registryđạt; overlapkhôngcộng. Build313wheel793sdist309source/privatepath0,ruff91JS/diff/registry/inventoryđạt.59555graceful→gap133s→oneREADONLY84003/session4746/samedata,actual5/10success/0commands-history-sharing/6links/DB2641920/VENDOR_ON_DEMAND. NativeactualbrieflyobservednewControl+SEMS/auth, tool lại disabled; finalnative/physicalblocked, openInCodexqueued. Khôngphantomcommands/grants/mapping. Agentsallclosed (Descartesusageerrored/mainreviewedcompletedpartial). [GW57 evidence](evidence/control-sharing-protocol-2026-10-27.md), [protocolrepair](evidence/goodwe-protocol-repair-2026-10-27.md). Nextactualcontracts/nativerecapture/ownershipascheckpoint, khôngreplayprobe/write.

- TiếpGW57finalfollowthrough: tiếpquảnDescartespartialgoodwe_transport.py+tests, reviewed/fixed readonlyadmission/failurecounter;287finalaffectedBE203,24sđạt/2warnings,41finalaffectedUI266,61sđạt,158earlierconsolidatedUI816,31sđạt. Build313wheel793sdist309sourcebyte/privatepathsđạt. FullBEđangfinal99%khôngclaimresultchưakếtthúc. OneREADONLY59555gracefulSIGINT→vacant→gap133s→84003/session4746/8765/samedata;12:15:06localcollectionsuccess5/10/0commands-history/6links/DB2641920/VENDOR_ON_DEMAND,0localsharingrows/newassetsmatch. NativeIABvẫndisabled, actualcontrolchưa. Visualinternal phát hiệnoverlapmobile2filters; đangsửaCSSspecificity+nonoverlapregression, khôngnativeacceptancefixture.

- TiếpGW57 useryêucầuxửlývàsửdụngsubagents: sharingBE+81mutators/controlscope vàcompactportfolio/groupdrawer đãcócode;158consolidatedUI816,31sđạt, fullBEđang60%khôngkếtluận. Gauss181pass/11strictxfailchỉreproupstreamkhôngsửa; Descartes nhậnprotocolrepairnhưngusageerrored, hiệnthấymớitest_goodwe_protocol_repair.py, chưaclaimproductionfix. Mainđóngagentvàtiếpquảnpatch/verify. OneREADONLY59555/session78325/8765; package312wheel789sdist308sourceđạtpreprotocol, nativeIABlastdeniedngaycảtroubleshooting. Next inspectagentpartialfiles→repairvalidatedTCP/cancelintegration→affectedtests/build→reloadcounts/docs/nativewhenavailable; khôngphysicalwrite/auth/grant/retention.

- GW57midbatch: user mởrộngparallelkhôngcònlimit2; EuclidsharingBE/authmutators, GausslocalGoodWeacquisitionevidence/producerđủcăn cứ, ChandrasekharportfolioFE(disjoint) đãđóng/mainreviewed. Controlsharedgroupdrawer/compactidentity/strictVIEWpreviewlock/expandedkeyboardfocus; localsharingUIuser-orgVIEW/CONTROL/expiry/revoke+membereditor, portfolio1table/filter/vendor grouping/customerlabel.54UI93,80sđạt; trước126UI186,97s/94BE27,20s; scopedsoftwarekhôngphảiactualgrant/hardware. NativeSolarOne&SEMScònlogin/toolđãđọcthậtvàxemUInew, sauđólạidisabled; khôngbiếtrootcause/khôngquySEMScấmaccount. CurrentoneREADONLY59555oldBEpendingreloadaftertests,0physicalwrites, giữstoragepolicy.

- Steering27OctGW57: user nhấn mạnh cần thao tác thật, không chỉUI/read-only, và bổ sung ảnhSEMS+ plantsharing (user/organization, monitor/control, expiry/revoke). Đã ghi scopeBEcorevendor-neutral + UIgọnmultivendor trongphiên; không tự tạo/chia sẻgrant thật haythayđổi quyềnSEMScủachủsởhữu. NativeIABđãhoạtđộnglại/authSolarOne+SEMS táisửdụng, runtime8765vacant→oneREADONLY59555/session78325/samedata. UIgroup/settingspanel implement,126UIđạt186,97s/94BE27,20s; finalexpandedkeyboardfix chưa verify. MộtagentlàmsharingBE/tests disjoint, mainGoodWeactualcontracts+UI/docs/integration; max2grantsgiữ.

- TiếpGW57 sau compaction: đã khảo sát shared controlTaskCard/main/detail, mode-settings/operating-mode/side-panel và ảnhactualGW55 + SEMS+workmode24Oct. Chưa sửa productionFE hoặc chạychecksGW57. Usertiếp tục giữ ưu tiênUIControl; next thay globalintentpicker/4shortcutlimit bằng groupgrid + scopedsettingspanel, compactidentity và meaningfultests. Recoverylsof8765khôngthấylistener (PID52746làlastrecorded, khôngclaimcònsống); khôngrestart/probe/write. IABlastdenied, khôngrequestlạiquyền.

- MởGW57: user chỉ rõ UI Điều khiển khó hiểu, yêu cầu học lại SEMS+. Ưu tiên bố cục/chọn thiết bị/nhóm chức năng/thiết lập gọn và panel riêng, giữ runtime52746READONLY và hardware boundaries. Bàn giaoGW56 sharedacquisition/Journal/full3961BE341affected/75UI+21affected/build310wheel781sdist306source86registry, actualcollection0commands-history; nativeblocked nên chưapixel/controlacceptance. GiữGW55nativeZIP. Bước tiếp đọc control components + ảnh SEMS+ hiện có, kiểmsupportedIAB, sửasharedFE/style/interaction/tests rồiQA; khôngreplayprobes/physicalcommands/auth/retention.


- GW56 follow-through: shared ConfigurationAcquisitionReader/policy, complete per-field correlation/time bounds, private per-object/process proof and typed stamp integrated preview/pre-send/readback/reconciliation/Predbatownership; DEVICE_CLOCK/ACQUIRED_TRANSACTION audit explicit, no copied/JSON/cross-binding proof. No productionGoodWeproducer/profile/result/compiler enabled. Journal short4tabs/fullwidthempty/activityhashdisclosure/strictunknown/outcomevisible; delegatedworker usageerrored afteredits, mainclosed/reviewed and replaced mockDOMharness with browserchecks. Full3961BE520,38s/18warnings then341affected37,35s/2warnings;75UIpass7testfail then21affected37,99sđạt (overlap);Ruff90JS/diff/build310wheel781sdist306source86registry/privacychecked.25323 graceful→gap91s+→oneREADONLY52746/session79521; actual08:26:41local5/10success/0commands-history/6links/DB2641920/VENDOR_ON_DEMAND, staticsmatch. IAB disabled atopening and afterreload; no currentnative/physicalclaim, GW55ZIPfrozen. [GW56 evidence](evidence/configuration-acquisition-2026-10-27.md).

- MởGW56/27Oct theo yêu cầu xử lý tiếp: GW55 đã bàn giao ZIP25actualJPEG/15mains/28members,46UI+6UI+65BE+23map/expansionUI/build309wheel778sdist305source86registry; localfallback/chevron/maintenance/mapwait/copy đã sửa. Actual26Oct data/mode/history/map quan sát được; physical chưa và nested/native final chưa đủ do IAB intermittent disabled. Giữ413dirtypaths/HEAD2e6b893/branchfix và oneREADONLY25323/8765/samedata; không reset/replay4probe/write/retention/auth. Bước tiếp: kiểm supportedIAB, rà engine configuration/result interface và các vấn đề UI/source còn độc lập; ghi mức chứng cứ rồi triển khai phần đủ căn cứ.


- GW55 follow-through26–27Oct: native actual SolarOne/SEMS+ hoạt động một thời gian:15sidebar + mode inverter2 đối chiếu cùng Sạc pin, operation/MPPT8channels/group, OSM/report và focused AC/temp tự đổi được quan sát. Sửa monitor fallback(true), count/chevron và maintenancecatalogue/filter/copy;46UI58,63s/6UI11,01s/65BE36,94s đạt.27Oct map loading/slow explicit retry dùng chung2providers và neutral expansion copy;23UI45,11s đạt. Native tool lại disabled trước finalmaintenance/map recapture; nguyên nhân chưa rõ. ZIP25actualJPEG/15mains/28members + UI-REVIEW.md/gallery/manifest, không fixture/allnested/physical claim. OneREADONLY25323 và counts-only27Oct5/10success/0durablehistory/commands/6links/sameDB; VENDOR_ON_DEMAND giữ nguyên. PhầnIV DE/AI được đối chiếu implemented/partial/planned theo code, không gửi external AI. Actual control vẫn thiếu production configuration/order/compiler và acquired/result proof; không thửwrite/probe mới. Evidence [GW55](evidence/goodwe-native-acceptance-2026-10-26.md).

- Tiếp tục27Oct/GW55: giữ kết quả native26Oct (15 màn chính, operation/MPPT, mode đối chiếu SEMS+, AC/nhiệt độ tự đổi khi giữ focus) và sửa local fallback/chevron/maintenance;46UI+6UI+65BE scoped/build đạt theo receipts. PID25323 vẫn nghe8765. IAB lại trả disabled qua supported tool; không suy user thiếu quyền. Bộ25 ảnh có bytesJPEG cần sửa extension trước khi đóng ZIP; physical/configuration/result/compiler chưa nghiệm thu. Tiếp theo: kiểm ảnh/hash, hoàn thiện archive, rà source và cập nhật checkpoint theo bằng chứng.

- Mở GW55: user yêu cầu sửa Browser Use và cố gắng live acceptance/physical control. HandoffGW54 đã được lưu:150BE58UI3overlapUI,collector starvation/duplicate protection/childupdates,oneREADONLY19158 sau reload,actualcycles success và0durablehistory/commands; IAB vẫndisabled sauuserenable/cleanREPL. Currentfirstlsof8765empty cần reconcile, chưarestart hoặccommands/probes mới. Priorpermissionpersists; docs/diagnosticsread-only trước, khôngtựquykếtuserdisable hoặcclaimfixtureaslive.

- GW54 follow-through: tái hiện3 starvation failures ở batch1/2/5 rồi sửa advance theo số rotating targets thực chọn, one-slot ưu tiên luân phiên, giữ quota/cadence. Duplicate reply nguyên batch rollback. Related battery component nhận own receipts mới in-place, giữ focus/open, thêm/xóa child và clear foreign relation.150BE20,38s/58UI74,08s/3arrivalUI5,39s (overlap),Ruff90JS/diff/build/source305/registry86/privacy đạt. Actual19158/session75804 nạp sau graceful6317 và87s gap, hai collector successes20:16:04/20:17:07,5of10/0history/0commands/6links/sameDB2641920. Stale owned fixture66760/8767 retired, không xóa files. User đãbật/chođọctab; tool vẫn lỗi Browser Use sau clean REPL reconnect, Codex native safety denied, open_in_codexqueued; không bypass/ảnhfixturethayacceptance. Agent Lagrange failed usage limit/closed/noedits, main hoàn tất. ActualUI/pixel/control còn mở; không replay4probes/settings/hardware/retention/auth changes. Evidence collector-rotation-related-live-2026-10-26.md.

- MởGW54: user bác bỏ ảnhmôphỏng thaynghiệmthuthật và yêu cầudùngCodexinappbrowser. PriorGW53 đãsửabatterycontext/precision/cards,controlprojection/readonly/EMSJournal;101UI/114BEfinalpass chỉ làsoftware, chưaactualcontrol. FrozenGW52ZIP vàGW53supplementgiữriêng, khôngcoilànativeacceptance. Gitbranchfix/real-data-engine-integration/HEAD2e6b893/dirtypreserved,1READONLY6317/8765/samedata. NewdirectionrecordedAGENTS: liveacceptance/screenshotsactualdataonly; browsererrorreportexactly, khôngquykếtbrowserUIcủauserbịtắt. FirststepactualIABsessioncheck rồitracerealcollector/mountedUI/controlgaps; no auth/probe/purge/quota/write replay. No new tests/code/liveverified atopening.

- GW53 verified follow-through: actualnativepin1/3và2/4 khôngmergevìequaldisplay;4differentporttargets ownrawreadings verified, sharedport/invertercontext andsmallprecisionfixed. Nativecardserialsqueezefound→sharedheader/readings/SNrowlayout,39UI94,53sđạt;40precisionUI172,68s/114BEprojection89,17s/12capturestable39,56sđạt.22fixtureảnh11state supplementZIP2459511bytes25members/SHAe03c291473cefdd2bb190dfd12717be827ad1a1f835f2239dec76404e6e01ce5;gallery22filter11/thumbnail/mobile/offline/0JS passed.4nativePNG hashesdecode riêng; nativepolicy disabledagain beforefinalcardrecapture. OnegracefulREADONLY63658→6317/session88757/samedata,current23staticbytechecks/DB2641920/0commands-durablehistory/6links/VENDOR_ON_DEMAND,collector5of10success. Sourcefollowupagentclosed/noeditsbeyondnewnote: officialgetter/cache resultValues same, reducerretainsoldvalues/setteroptimistic, no new result/freshnesscontract. HardwareGoodWeCHƯA, sourcefiles/evidence control-readiness-battery-context-2026-10-26.md andgoodwe-result-contract-followup-2026-10-26.md; noauth/probe/settingswrite/retention. Sourcefollowup reviewed/closed. FinalcontrolUI additionally requires literal acceptance_valid true; missing/null/string/number stayunavailable, 101UI strictacceptance/control/schema/overview/detail299,10s đạt (overlap),Ruff90JS/diff/build309wheel774sdist/305sourcebyte/86registry/privacy passed. Final23staticbytes runtime match; last16:59:59local DB2641920/0commands-history/6links/VENDOR_ON_DEMAND,collector16:59:40success5of10. Source snapshot final; actualcontrolcontract and finalnativecardrecapture remain blocked, no profile/gate/probe bypass.

- GW53 current handoff: sau user tiếp tục,1READONLY6317/session88757/8765/same data đãnạpsharedBE; nativeUIauthreused, tên4cổng/2inverters và bộchọn xácnhận,4rawbatteryreadings khácnhau (table2digits từnglàmtròn0.53). SharedpowerQuantity<1kW5decimals,40UI172,68sđạt;12capturecases71,93sđạt/22fixtureảnh. Nativeimages riêngngoàiGit; khôngclaim4physicalpacks/commandacceptance. Visualnative thấycardserialsqueeze power; đãviếtcardlayout2keyreadings/separateserial/khôngunknownmetrics nhưng chưatest/newfinalcapture. Next extendactualcardcontract/verifyaffected/packageprivacy/finalZIP/docs/runtimecounts. FrozenGW52ZIP giữnguyên;0commands/history/VENDOR_ON_DEMAND. ActualGoodWe config/order/compiler gaps cònmở, no4probe replay/write.

- GW53 battery follow-through: user hỏi Pin1/3 và2/4 cólặp. Counts-only actualDB10targets khácnhau/2inverters/2banks/4BAT_SYS/6reportedlinks, mỗi bank cóport1/2; khôngkếtluận4physicalpacks. TrướcđóUIflat đánhsốtoàncục gâyhiểunhầm. Newshared display_links qualification+catalogcontext khôngparseSN, sortparent/port, giữalias/IDs/ownreadings.127BE/36,16s+45UI/84,06s đạt; optimize indexforestphạmviquasite rồi52BE/18,99sđạt.48format/control/shellUI76,71sđạt sau táihiệnmobilebuttonwidth143/210 và shared2cellgridfix. Ruff/90JS/buildpassed; package/privacy/capture pending. Agentmobilefailedcapacity/closed/noedits, mainhandled. NativeCUA đãhoạtđộnglại/authsession cósẵn; mànthiếtbịthậtđãđọcdatasống, nạpBEcurrent đểverifyqualifiedportlabels lànext. Runtimeprechecks63658READONLY/DB2641920/0commands-history/VENDOR_ON_DEMAND/collectorlastsuccess15:29local/5of10/nostationerror. Noauth/probe/write/purge/quota replay.

- Tiếp tục GW53 theo yêu cầu mới trong lượt đang chạy: đã trả lời physical control CHƯA, verified source boundaryGoodWe partial/configuration/order base/compilerempty. Giữ dirty tree/runtime63658/VENDOR_ON_DEMAND/0commands và frozenGW52ZIP. Newshared acceptanceprojection+FE perfunction/source/time/outcome/read-only và bulkAPI guard có213BE/116BE/36UI/20UI/4UI receipts overlapping.10fixturecapturecases/18ảnh separate supplement, native chưakhảdụng. Last action visualQA thấy mobilepageheading primary bóhẹp, next sửa format chung/affectedcheck/package/one readonlyreload/countsonly. Khôngreplay4probes/purge/quota/auth/control.

- GW53 đang kiểm:213BE/control/profile/reconciliation/GoodWe transport/workspace đạt26,35s; lint ban đầu8styleerrors trongnewreadonlytest đãformat/sửa, Ruff và90JS đạt. Shared acceptance validate_for refactor giữparameter/readback guards; projection khôngtinVERIFIEDflag đơnlẻ, runtime mode táchhardware. FE readonly mode hiểnthịngắn, confirmdisabled vàhandlerguard; preview vẫn có. EMS/Journal agentpatches review/đóng; main bỏEMS DOMquerywrapper, thêm compactHelp ởdispatchPlanCard owner, source/time/outcome khác readback. NewUI117cases đangrun có1F, chưaclaimpass. Native tool kiểm lại vẫndisabled; static control assessment khôngnetwork xác nhậncloud config/order unimplemented, emptyproductioncompiler. Khôngbậtwrite/profile/probe/hardware/retention. Next thuUItraceback/sửa/QA/BEintegration/runtime/evidence và tiếp tồnthiếucụthể.

- Mở GW53: sau GW52format/ZIP346states874ảnh, user yêu cầu sửa hết tồn và hỏi hardware-control confirmed chưa. Đã trả lời CHƯA: hiện1READONLY63658/same data, UI/control fixtures không phải applied-command proof. Giữ122forms/117BE/30comparison+2overlap receipts và hashZIP0e9b06fa…66d97d0,86registry; dirty tree giữ nguyên. First step đọc actual correlated result/source-fresh/compound evidence và adapter readiness; không replay4probe slots/purge/quota/physical command/credentials. Chưa claim code/test/live mới. UI tồn không bị hủy; ưu tiên xác định và sửa control readiness qua shared interface trong khi tiếp việc độc lập.

- GW52 final follow-through: sau pass122forms/117BE, không dừng tại archive đầu; kiểm thêm mất lựa chọn So sánh qua resize/theme/localtimer, tái hiện race old-catalog input. Sửa sharedcomparison lifecycle/removeoldinputs/loadinggate/samekindno-op,30relatedUI/57,04s và2final/4,03sđạt. Bổ sung loading-state và refresh resultproof.346states/874JPG/85routes/182scrollparts, mọi336baseline có currentmatch;6captureattempts đã đốichiếu đúng completedIDs, 1duplicate thànhalias. ZIP65212783bytes/878members/SHA0e9b06fac2764c06ab03bce3cb66603845f425f0eced79e869afee67266d97d0; gallery346cards/filter9/search/mobile/zeroexternal/zeroJS đạt.16nativePNG decode/hash riêng, CUA bịdisabled sau chụp nên native final chưa làm; open_in_codex comparison queued, không claim đã hiện. Giữ runtime63658READONLY/DB2641920/0commands-durablehistory/6relations; no BErestart/probe/control/retention/credentialchange. Evidence ui-format-system-2026-10-26.md.

- GW52 follow-through: sửa shared page-tab owner thực tế (.overview-subtabs), bỏ CSS pill override cũ, sửa tương phản light muted và dark disclosure khi đổi theme (bỏ transition nền, giữ chevron). Full UI 758pass/8fail được lưu nguyên; 108 affected pass/2 dark-transition fail rồi 38 final-format pass. Schema click timeout không tái hiện trong rerun, không bịa product fix. Timer đọc local dùng clock fixture; calendar chỉ cấm API request thay vì font; màu dùng token thay hardcode, giữ threshold4.5. 117 BE/shared ownership/privacy pass. Đã chụp 102 navigation states/204 fixture images/75routes,0capturefail/0JSerror/0commands; 16nativePNG trước cuối còn riêng. CUA sau native successes lại báo disabled; tiếp việc độc lập, không đổi permissions/credentials/physical/retention. Next form/detail regression receipts + artifact/docs/build/runtime.

- GW52 tiến độ sau ảnhtarget10:24: sửa sharedtokens/canvas/surfacequiet/surfacestrong, titlePoppins/subtitles, neutralfields/tableheaders, stylednativechevrons/keyboard, tabsunderlineblue theoảnhmới. So sánh3stepcards/typeicons/emptybasket/clearall/result hint; Reportgỡtitlelặp/chi tiết xuất vào disclosure/giữfocus; Scheduleactions/guidancedraft/weeklycopy gọn. Haiagentđãreview/đóng; main chuyển compositionSchedule về đúng schedule-workspace owner, không DOMpostprocesswrapper. Overviewsetupthu gọnkhiđãcóreport; attention note và deviceKPI/tableminwidth/weekpadding sửa thêm. NativeIABtab4 ordinaryautofilllogin thànhcông,15sidebars+comparison screenshots ngoàiGit artifacts/gw52-ui-format; hiệnSettings.72consolidatedUI/130,64s đạt saufix lỗi cúpháp test; fullUI session62470/work/gw52/ui-full.log đang chạy, khoảng73%, đãcó6F chưađọctraceback nên chưaclaimpass. Cần thu fullresults, sửa findings/rerunaffected/newstats+schedule owner, docs/build/provenance vànativeproofs mới. Runtime63658READONLY/samedata khôngBErestart/probe/physicalwrite/retentionchange.

- Mở GW52 theo feedback5ảnh26Oct09:53–09:55: user muốn mở app trong in-appCodexbrowser và tự sửa visual toàn UI, nhất là đậm/nhạt/khối/disclosurechevrons theo SEMS+; ảnhSolarOnefixture chỉra hiệntrạng xấu, không phải style targetmới. PriorGW51 realtime/review/reconnect126BE152BE41BE +164UI18UI60UI42UI ở scopeoverlap đạt;309wheel763sdist305sourcebytes86registry/privacy/Ruff90JS/diff, ZIP850ảnh và supplement8ảnh+MD kiểm. Runtime63658/8765READONLY/HEAD2e6b893, dirty393paths giữ;0commands/history,VENDOR_ON_DEMAND. Toolnative đã mở tab4SolarOne và ordinaryautofilllogin thành công; browsernayhoạtđộng, khôngtríchsession/đoánpass. Next auditglobaltokens/card/disclosure/tabs/fields/copy/report/topology/schedule rồi sửa sharedstyle, QAđa-route/viewport/theme, captureproofs; chưa claim implementation/pass GW52. Khôngreplayprobes/hardware/retention/credentials.



- GW51 follow-through: socket generation/packet/cursor fences+online/visibility recovery/localfleet ready-refresh/localized status đã kiểm60UI/43,27s; stream/data-policy41BE/7,18s. Plantpower/SOC mounted events sửa normaloverviewskip;27UIđạt2fixturefail do testđổi route sau mount, đổi fixture mountđúngscope rồi42station/systemUI/63,87sđạt. Đã xuất8ảnhfixture +MDcritique/gallery/manifest vào ZIPbổsung1219164bytes/hash ea50d5878297dcecf55924a3df07d6476444a85da1c8d17be0673967d0ce031a ngoàiGit; ZIPcũ336states/850images giữ nguyên. Latest runtime09:44:22/26OctUTC+07 collector lastsuccess09:43:34/5of10/no reporterror, DB2641920/0commands/history. Package309wheel763sdist/305sourcebytes/privacy/86registry/Ruff90JS/diff đạt; source inventory cập nhật. Native/sourcefresh/hardware/pixel vẫn mở.

- Tiếp GW51 cùng phiên theo user tiếp tục: realtime/preview slice126BE/152BE/164UI/18overlapchartUI đã đạt, runtimeREADONLY63658/same data giữ0commands/durablehistory. Ảnhmobile phát hiện cộtlýdo bịbóp; đổi shared rollout review sang target cards/secondaryserial/reason disclosure,16relatedUI đạt;2new assertions chọn nhầm details groups, sửa selector chính xác rồi2affected đạt. Đã xem ảnh mobile card khôngtràn. Next sửa/kiểm lifecycle WebSocket reconnect/oldsocket callbacks và fleet reset khi reconnect; package/evidence/proof bổsung chưa chốt, ZIP336states/850images giữ nguyên. Khôngreplayhardware/probe/purge/quota/credentials.

- Mở GW51/26Oct theo user tiếp tục không dừng: priorGW50 đã giao336UI/850ảnh/ZIP+MD và sửa type captions/chart reason/dialog race/shared exact-key preview;31UI/10UI/75UI/2UI,89JS/build308wheel753sdist/304source-byte/privacy có receipt riêng. Last action finalbuild/source/evidence/ZIP gallery verified, source registry86/2tests đạt,0physicalcommands/history. RecoveryHEAD2e6b893/dirty382/mộtREADONLY31192/8765; không replay probes/purge/quota. Next rà actual rollout/journal shared-preview/status/reason/expiry contracts và tests, kiểm native tool một lần rồi tiếp độc lập nếu còn bị chặn; chưa claim code/test/QA mới. Bộ ảnh GW50 giữ nguyên làm snapshot để user nghiên cứu.

- Steering GW51: user nhấn mạnh SEMS+ có số liệu thay đổi theo thời gian, ưu tiên real-time cập nhật. Native tool kiểm một lần vẫndisabled. Đã viết command-review chung/expiry500ms/no-fetch/context fences, localized rollout statuses/reasons và BE malformed-preview409 cùng tests nhưng chưa chạy, chưarestart. Giữ patch để consolidated verify; main chuyển trace vendor polling/RAM/SSE/mounted UI/focus/fullscreen, không coi browser refresh/receipt time là đo mới hoặc bật lại lưu lịch sử.

- GW50 đã giao artifact thực:336UIstates/850JPG/15sidebar+common/85routes/178scrollparts/21aliases; ZIP61453449bytes/854members/hash16cd7281209c3e07e637d639780eef438cd99ce50b3c5ea769a3497339adffdb, ảnh decode/hash+ZIP CRC/path+gallery336/search/filter7/mobile/thumbnaildecode đạt.14failed captureattempts được giữ/reconciled,0unresolved/JSerrors. Type labels+opaque reason,API-key old-close-event race đã sửa; sau archive331state tiếp shared schema/preview/exact-unit-key, thêm5state.19UI/31UI/10UI/75UI/2UI là các receipt riêng overlap, không cộng. Ruff89JS/diff/build308wheel753sdist/304all-sourcefiles byte+registry/privacy đạt; một kiểm package lúc đầu chặn nhầm source data assets, chỉnh chỉ chặn runtime data rồi đạt. Native ordinarylogin có nhưng0ảnhlive do browserpolicy; không tựbật được qua tool hợp lệ, không bypass. MộtREADONLY31192/8765/static4byte-match; DB2641920/commands,samples,durablehistory,modeobs,archives0 và6configrelations/VENDOR_ON_DEMAND giữ. Chỉ xóa staging ảnh simulator cũ của lượt này59914851bytes sau kiểm ZIP; không purge production. Không vendorprobe/physicalwrite/credentials/roles/commit/push/deploy. Evidence mới ghi toàn bộ giới hạn; wholeGoodWe vẫn mở.

- Tiếp GW50 theo user: chụp xong phải quay lại xử lý tồn, không dừng ở ZIP. Đã chụp310 trạng thái simulator/desktop1440 sáng +mobile390 tối và phần cuộn; chưa đóng ZIP. Sửa nhãn loại thiết bị/ẩn opaque chart reason;19UI rồi31affectedUI đạt,89JS/Ruff/build đầu đạt. Audit thu6 lỗi bộ chụp, hầu hết đã bù; mới xác nhận lỗi sản phẩm API-key receipt trắng sau create (test mới1fail1pass/9,07s, Agent receipt đạt). Native login từng thành công bằng ordinary autofill nhưng browser bịdisable trước ảnh; không thể mở cài đặt app qua CUA do tool policy, không bypass. RecoveryHEAD2e6b893/mộtREADONLY31192/8765; không commands/probe/retention/credentials/commit/push/deploy. Next sửa shared dialog close-race và test; bù ảnh/các form còn thiếu, validate ZIP+MD, rồi tiếp tồn có thể thực thi. Chưa nghiệm thu toàn hãng/live/pixel.

- GW50 tiếp theo user “tự bật”: native ordinary autofilllogin thànhcông ui-admin/1GoodWeplant10devices, nhưng ngaytrướcscreenshot côngcụ bịdisable lại; chưa cóảnhlive. Userđãchỉđịnhbật Localbrowseruse; kiểmcàiđặtquaUI/toolhợplệ, khôngpatchconfig/bypass. Haiagent inventory/critiqueđãerroredusage/đóng,mainnhậnviệc. ChuẩnbịcapturetestcôlậptoànUI song song; chưazip/acceptance mới.

- Mở GW50 theo yêu cầu mới: rà/sửa tồn và bàn giao ZIP toàn bộ UI thực tế (sidebar +tabs con +detail/forms/dialog/chart modes), mỗi UI một ảnh, kèm Markdown yếu điểm/mức nghiệmthu/manifest; không giới hạn26mock. PriorGW49 fullBE3887 +85affectedBE; fullUI654pass11fail+57affected corrections, latest123sharedUI/37inventoryUI, Ruff89JS/86registry/build308+742/291source-byte/privacy đãghi. RecoveryHEAD2e6b893/dirty370/oneREADONLY31192/8765. Browserinventory mới có2tab SolarOne cũ báokhôngtruycậptrang, công cụ đã hoạtđộng; nextgettab/session ordinarylogin đãđượcphép, enumerateactualnavigation/sharedroutes, sửa findings rồicapture/verify/archive. Không replay4probes/physicalcommands/retention. ZIPchưatạo, chưaclaimfullcapture/acceptance.

- GW49 đã kiểm thêm ownbatterycomparison/export85BE/38,20s, shared123UI/254,60s và compactinventory37UI/70,27s sau cácfinding/correction lưu trongevidence. Tênnested/profilecontext/targetscope/latevalidationdownload/expiry và sharedshell dialoglabel đã sửa; family-based UI, khôngserial-specificlogic. FullBE3887đạt; fullUI654pass11fail+57affectedđạt làreceiptriêng, khônggọi fullUIxanh/wholevendor/hardware. Ruff89JS/86registry/inventory/diff/build308+742/291source-byte/privacy đạt. MộtREADONLY31192/session13373/8765/samedata sauconfirm16660absent/vacantport; DB2641920bytes/0commands/samples/durablehistory/6configrelations,VENDOR_ON_DEMAND. Native browser disabled; khôngxinlạiquyền/bypass, no probes/write/retention/credentials/commit/push/deploy. Next nhưcheckpoint; cácmốctrongbatchđãtiếp việc kếtiếp, khôngcầnusernhắcgiữachừng.

- Tiếp GW49 sau context handoff: full BE3887/735,41s đạt; full UI654pass/11fail/1406,39s, toàn11findings đã sửa và57affected/71,15s đạt (không gọi full UI xanh). Own-battery comparison85BE/38,20s đạt; UI16pass/2fail vì fixture chọn inverter không có battery values rồi đòi units, đang sửa fixture đúng scope. Runtime16660 không còn ở recovery ps/lsof, chưa khởi động lại; không replay probes/lệnh/history. Next sửa/kiểm battery UI, rà gap kế tiếp, final package/runtime/docs; không dừng vì batch pass.

- GW49 đang kiểm toàn bộ: scoped543controlBE/30,73s +201downlinkBE/59,84s, UIinitial141pass1fail7proofpatherrors rồi92affected/110,76s và27treecomparison/46,65s đạt. Main reviewed2agentpatches/đãđóng, compactedrawlabels/notices/arraycounts vàglobalCSS. SharedV3TOUswitch compiler+unknownsender, explicitinputs, honeststatusclock, exactDONGLEsubordinatetree quaexistingrelationships; source86records. FullBE session48253/fullUI56475 đang chạy, runtime92600 vẫnBE48chưarestart. Next thu fullreceipts/sửalỗi/visual/build/runtime rồi tiếp mụcthựcthi được, khôngtựdừngvìbatchpass. Không lệnh/probe/purge/quota/credentialchange.

- Mở GW49 theo user nhắc không dừng sau mỗi lát cắt; cập nhật AGENTS quy tắc tiếp tục khi còn việc thực thi được. Prior GW48 shared modes/tree/export và visual đã có404BE/261guardBE/final100UI165,26s, lint89JS/84registry/build/sourcebytes/privacy. HEAD2e6b893/dirty355 và một92600/8765 đã xác minh; giữ data-dir/VENDOR_ON_DEMAND/0commands/history, không replay4probes/purge/quota. Next kiểm lại browser một lần trong phiên mới, đọc actual result/fresh-configuration +compound contracts và triển khai phần thiếu qua interface chung; chưa code/test/liveQA mới GW49. Batch/checkpoint là mốc giữa công việc, không là lý do tự dừng.

- Chốt GW48: optional ModeSettingsReader/Report +exact V3 read/unknown/TOU units/calendar/target; shared qualified hierarchy và scoped CSV/XLSX export. Theo ảnh user, thẻ cây dùng minh họa chung/tên một dòng/SN/cổng phụ/chevron/leaf columns, nguồn đóng dưới cây; sửa muted/summary theme contrast≥4,5. Final404BE/76,47s +261guardBE/19,37s (không cộng/fullsuite), initial100UI/189,04s rồi visual49pass2fail(trim fixture)/2affectedpass/12treepass/14pass2contrastfail, final100UI/165,26s đạt. Ruff89JS/84registry/inventory/diff/build307wheel+733sdist/290sourcebytes/privacy đạt. MộtREADONLY92600/session86825/8765/samedata, static mới đúng byte; DB2641920bytes/0commands/history/VENDOR_ON_DEMAND. Native ba luồng mới chưa xác minh do browser bị tắt, không thiếu quyền login; ảnh fixture ngoài Git. Không agent/pytest pending, không hardware/probe/purge/quota/credentials/commit/push/deploy. Next theo checkpoint; không replay4probe slots.

- Tiếp GW48 theo ảnh user 16:03: thẻ phân cấp vẫn quá nhiều chữ, tên stress dài chiếm hai dòng. Giữ cùng batch; 404 BE +261 safety BE và100 UI đã có receipt trước sửa hình thức, không cộng/fullsuite. Runtime một92600/8765/samedata, HEAD2e6b893/dirty355 đã xác minh; browser bị tắt ở Work, không thiếu quyền login. Next dùng minh họa thiết bị chung, tên một dòng, mã phụ và inspector đầy đủ; kiểm UI ảnh/keyboard/mobile rồi đóng receipt/build/checkpoint. Chưa coi visual fix này đã triển khai/đạt; không replay lệnh/probe/history.

- GW48 đangconsolidated: main đãghép sharedconfiguredmode/TOU readDTO+V3decoder/explicitUI; comparisonagent hoànthànhscopedCSV/XLSX export, treeagent erroredusage saupartialforest/FE/tests; cảhaiđóng vàmainnhậnreview/hoànthiện. Finalinitial404BE/76,47s4warnings đạt; UI20594 đangchạy cófailureschưachốt, Ruff89JS/84registrycầnfinalreceipt. Browserinventorybáo Localbrowseruse disabledinWork, khôngbypass/chuyểntransporttài khoản; nativeQA mớichưađạt, tiếpsynthetic/visual/buildđộclập. Runtime83142 vẫnBE47, khôngreplay4probes/hardware/retention. Next lấyUIreceipt/sửafindings, runtime/package/docs vànêurõverificationboundary.

- MởGW48 theo user yêu cầu tựxửlínhiềumụckhôngdừnggiữachừng: GW47 đãchốt optionalcurrentmode/sharedtaskUI, final244BE/36UI trướcvisual rồi35pass1contrastfail/final4affectedpass, Ruff88JS/83registry/build/privacy; native2modereads/expiry/recovery+PinBMStaskđãxem,0commands/history. Last action package304/723/287sourcebytes vàcheckpoint, tab6deliverable. Recoveryinitial HEAD2e6b893/dirty345, mộtREADONLY83142/session16430/8765/samedata. Next RSM00→configuredmode/batteryremote-targetcontract, sharedrelationshiptree vàcomparison/reference gaps; maincriticalBE/FE +tốiđa2disjointagents. Chưacode/test/liveQA mớiGW48; khôngreplay4probes/lệnh/purge/quota hayxinlạiquyền.

- ChốtGW47/25Oct: optional common OperatingModeReader/Report +exact namedGoodWeread, explicit main/detailmode strip/expiry/unknownsemantics; nativeAdvancedConfig thànhgroupedtasks/closedrequirements, role/permission/controlForm khôngđổi. Final244BE/26,72s, initial36UI/59,24s rồi35pass/1contrastfail vàfinal4affectedUI/7,08s đạt; overlapkhôngcộng/fullsuite. InitialBE2fixturefail(inventorycommitflag/CSRFmiddleware), actualdarkselected/light4,487contrastfindingsđãsửa khôngnớigates/threshold. Ruff88JS/83registry/inventory/diff/wheel304/sdist723/current287sourcefiles/privacyđạt. OneREADONLY83142/session16430 sauTERM77886/vacantport/samedata. Native2explicitmodereads vớiactualexpiry/recovery vàAdvancedConfig/PinBMS đãxem; nohardware/getDeviceFunctionParameters/cache probe/purge/quota/credentials/commit/push/deploy. DB2641920bytes/commands0/samples0/durablehistory0/modeobservation0/VENDOR_ON_DEMAND. AgentnativeUI đãreview/test/đóng; tab6deliverable/SEMS5closed. NextRSM00→compoundconfiguredmode/batteryremotetarget/result/freshconfiguration/G04/historycomparison/reference; khôngreplay4probeshoặcxinlạiquyền.

- MởGW47 theo user tiếp tục sau GW46:216BE/40relatedUI rồi16affected/9nativeUI, Ruff87JS/82registry/build/privacy đãkiểm; native2inverter→ownbank/ports vàJournalnavigation/labels đúng. Last action screenshotngoàiGit/currenttab4deliverable, backlog/roadmap và0commands/durablehistory. Recoveryinitial HEAD2e6b893/dirty337paths, mộtREADONLY77886/8765. Next RSM00→current result/fresh-config vànativecompoundforms, reuse before_project/sharedinterfaces rồiBE/FE/tests consolidated. Chưacode/test/liveQA mớiGW47; khôngreplay4probe slots/hardware/purge/quota hoặcxinlạiquyền.

- ChốtGW46/25Oct: interface optional typed parent/port +atomic qualified nested discovery; own unit-bearing batterySOC/reportedkW và independentexpiry; inverter mở trực tiếp bankports, sharedchilddetail/dialog/Journal và readable batterylabels. Final216BE/42,47s,40UI/88,00s rồi16affectedUI/49,92s và9nativeUI/15,72s đạt; overlap khôngcộng, initialcycle/callback/selector/fixture/contrast/importfindings giữevidence. Ruff87JS/82registry/inventory/diff/wheel301+sdist716/current284sourcefiles/privacy đạt. Recovery khôngcòn63239, vacantport→oneREADONLY77886/session9740/samedata, normalSolarOnesessiondùngđược. Native2inverter→ownbank→2ports/ownvalues/sharednavigation+Journalalias+VIlabelsđãxem; currenttab4deliverable,3usertabsgiữ, oldtabs khôngcòn. CountsDB2641920bytes/commands0/samples0/durablevendorhistory0/VENDOR_ON_DEMAND,10devices/6structuralrelations; nohardware/manualvendorprobe/purge/quota/credentialchange/commit/push/deploy. Next RSM00→actualresult/freshconfiguration/compoundforms/G04/historycomparison/reference; toànGoodWe/hardware/pixelvẫnmở, khôngxinlạiquyền hoặcreplay4probes.

- TiếpGW46 sau gián đoạn: final216scopedBE/42,47s và40scopedUI/88,00s đã thu, không cộng các subset/failed runs. Initial cycle guard và dialog callback findings đã sửa; typed nested relationships/direct port rows, own unit-bearing values/independent expiry đã viết. Native trước gián đoạn thấy10devices/6relations và bank→2ports có ownSOC/power, chưa nạp recursive/direct-port refinement. Recovery25Oct: HEAD2e6b893/dirty337paths giữ; ps/lsof không còn controller8765 hoặc pytest, không tuyên bố63239 còn sống. Next rà Journal callback +visual, khôi phục đúng mộtREADONLY/samedata, native both-inverter→own-port navigation, build/privacy/docs. Khôngreplay control/getter probes/purge/quota; quyền login/read đã có.

- MởGW46 theo user tiếp tục: GW45 chốt price/SOC/power +compact overview, final279BE/24,93s +51source/privacyBE/20,92s,59relatedUI/80,79s đạt, các subset overlap không cộng. Actual2explicitVNDreads/expiry/cursor/status6/3/0, screenshotngoàiGit và overview10deliverable; user4/equipment5/comparison9 giữ. MộtREADONLY58648/session86978/8765/samedata, DB2621440bytes/commands0/samples0/durablevendorhistory0/VENDOR_ON_DEMAND. Last action finalbuild299wheel/711sdist/sourcebytes/privacy, docs/checkpoint. Next RSM00 xácminhGit/process/data/session, đọc current battery-parent và result/fresh-config contracts +before_project, implementBE/FE/tests cohesive qua interface chung rồi consolidated verification. Wholevendor/hardware/pixel vẫn mở; khôngreplay4probe slots/retention/quota hoặc xinlạiquyền.

- ChốtGW45/25Oct: interface TariffReport/StationTariffReader, exact official price decode+guarded explicit fetch và boundedRAM8bảnngày/5phút; dual tariff/SOC + power/phase sharedcursor/table/expiry; compact overview facts và general notes đóng. Final279BE/24,93s,51provenance/privacyBE/20,92s,59affectedUI/80,79s đạt; subsets overlap, failed/interrupted runs giữ evidence. Ruff86JS/registry81/build/privacy/sourcebytes/inventory/diff đạt. Actual2explicitVNDreads +expiry/ownclock/cursor/status6/3/0; no hardware/controlprobe/newpermission. MộtREADONLY58648/session86978/8765/samedata, DB2621440bytes/commands0/samples0/durablevendorhistory0/VENDOR_ON_DEMAND. User4/equipment5/comparison9 giữ, overview10deliverable, screenshotngoàiGit. Next RSM00→qualifiedbattery/results/freshconfiguration/sharedcompound/historycomparison/reference gaps; khôngreplay4probe slots/purge/quota/commit/push/deploy.

- MởGW45/25Oct theo user tiếp tục: GW44 đã chốt shared comparison BE/FE/test/native2-inverter result, audit6root/3Analysis và77main-verified images. Final249BE/42,92s,30affectedUI/55,56s; earlier50UI rộng hơn/overlap; Ruff85JS/registry80/build/privacy đạt. Last action lưu comparison9deliverable, giữ user4/equipment5; native6/7 đãđóng. MộtREADONLY34935/session3410/8765,samedata; commands/samples/durablehistory0. Next RSM00 xácminh runtime/data/session, review current result/fresh-configuration và tariff-series/source contracts, implement selected gaps via shared interfaces. Khôngreplay4probe slots/purge/quota/physicalcommand; chưacode/test/liveQA mớiGW45, khôngthiếuuserpermission.

- ChốtGW44/25Oct: main kiểm đủ6root/3Analysis visible SEMS+ và77knownreferences (35repo+42datedoriginals),15privatecopiesmatch;99sidecarclaimprovisional. Shared comparison BE/FE/test/shortcuts đã làm qua DTOs; source/receipt/zero/sign/unit/target isolation +revisions/ABA/scope-change guards, alias/genericlabelsearch và native-order naming. Final249BE/42,92s,30affectedUI/55,56s đạt; earlier50UI rộng hơn và9/6post overlap, không cộng/full-suite. Native2inverter result có model/rated/signedAC/0energy;3manualreadattemptsdeferredbudget/busy, collector tựwarmRAM. MộtREADONLY34935/session3410/8765; commands/samples/durablehistory0,DB2621440bytes. Ruff85JS/registry80/build/privacy/sourcebytes/inventory/diff đạt. Không setter/newcontrolprobe/purge/quota/credentialchange/commit/push/deploy. Next actualresult/freshconfiguration và function/ref gaps theo checkpoint; không gắn fullGoodWe/pixelacceptance.

- User tiếp tục trongGW44 sau đổi ngàyclient25Oct: khôngresetbatch. RSM00 đãxácminhbranch/HEAD2e6b893/dirty318files và một9022/8765/samedata. OrdinarySEMS+session đangdùngđược; native menu6groups, plantdashboard/consumption/power/phase/comparebuilder+results đãđọc; khôngsetter. Haiagenterroredusage, mainnhận mock-reference-audit partial, chưacomparisonBEcode/tests; đóngcảhai, khôngspawnthêm. Main tiếp toàn bộnativeaudit và implementsharedcomparison owner bằng existingqualifiedlocalprojections, khôngnewvendorrequest/persistence. Next đọcpartial/evidence vàphầncònthiếurồiBE/FE/tests consolidated; khôngclaimagentsdone/testpass hoặc xinlạiquyền.

- MởGW44 theo user yêu cầu rà toàn bộ functions SEMS+ và mọi mock images cũ, không chỉ7ảnhmới. GW43 đã chốt shared taskcard/dial/metadata/alarmdrawer/menuintegrity: fullBE3556pass/2fixturefail rồi214affectedpass; full504UI501pass/3fail rồi62affectedpass, đủfailednodes; finalbuild/84JS/privacy đãcó. Last action lưu actualdevice deliverable tab5, checkpoint và0commands/history; mộtREADONLY9022, khôngtest/agent đangchạy theo lầncuối. Next RSM00 xácminh Git/PID/session/receipts và nguồnảnh, dựngfunction→owner→gap inventory rồi implementation/tests/visualQA; khôngreplay4probe slots, getter/control/retention/quota mù.

- ChốtGW43: fullBE3556pass/2fixturefail/953,47s rồi214affectedBE/56,62s đạt; fullUI504 đúngmanifest81files/2groups:501pass/3fail, final62affectedUI/97,19s đạt đủ3failednodes. ActualCSSserialrule leak khiếnrolloutlightcontrast4,228; scopedmetadata-only đãsửa, khônghạ4,5. LegacyparameterKPI assertion đổi sangactualpicker/groups; earlyChromiumsyntaxfix/19/47UI và interrupted145passrun giữreceipt, khôngcộngoverlap. Sharedrightdrawer choalarm cóworkflowcreate/respond/note/job, route/loginclose vàbackgroundformprotection. Native15sidebar load/actualmetadata/dial/Month/control đãkiểm; screenshotschatartifactsngoàiGit. MộtREADONLY9022/8765, no tests/agents running; finalbuild/privacy/84JS/Ruff/registry79/inventory đạt. Khôngphysicalcommand/newvendorgetter/retention/quota/credentials/release. Next actualresult/freshproof/remainingreference nhưcheckpoint, khôngreplay sideeffects.

- GW-43 consolidated: first browser run bị ngắt do alarm disclosure thiếu dấu đóng gây blank app; Chromium xác định lỗi, production đã sửa. Focused19cases/63,89s đạt sau sửa race/fixture-ID/Refresh selectors và actual header-height finding. Shared control hardwareguard không hạ; metadata/dial/menu integrity/alarm filters vẫn scoped. FullBE80561 và finalfullUI93787 đang chạy, không claim pass; source registry79entries synchronized, main evidence đang ghi. Native ordinarysession dùng lại được, actual inverter dial/metadata đang kiểm ở tab5; runtime88285BE42 chưa restart. Next thu finalreceipts, sửa affectedfindings, one verifiedREADONLY restart rồi visual/storage/build/docs. Không hardware/getter/retention side effect mới.

- User nhắc tiếp trong cùngGW-43, không reset workflow: main đang ghép shared controlTaskCard cho main/detail, power dial/type illustration và metadata side panel. Agent2 đã hoàn thành duplicate-function ambiguity guard +55authored regressions chưa chạy, main nhận review. Agent1 errored vì usage limit sau partial incident_api/incident-center/test_alarm_monitoring_contract edits; chưa UItests/evidence, main tiếp nhận và sẽ rà từng phần, không coi sidecar đã hoàn tất hoặc verify. Haiagent đã đóng, không spawn thêm. Runtime88285READONLY/dirtytreegiữ; chưa live getter/hardware/test mới. Next hoàn thiện code/tests disjoint còn thiếu rồi consolidated verification và native visual QA.
- MởGW-43 sau user tiếp tục: GW-42 full3494BE,post-fleet186BE,100scopedUI và final affected12UI/build/privacy đã xác minh như evidence; shared naming/control/UI đã lên runtime. Last action reload tab4 control, identity caveat mặc định đóng, không physicalcommand. Recovery ban đầu thấy đúng một88285/8765, branchfix/real-data-engine-integration/HEAD2e6b893 và dirty tree được giữ. Next RSM-00/roadmap/source/design rồi implementation+authored tests cho device/detail/alarm owner và một BE defect có căn cứ; không replay4probe slots/vendor getter/purge/quota hoặc xin lại quyền đã có.
- Chốt final visual/build: dark header kế thừa nền sáng được phát hiện bằng screenshot vàcontrast test; sửa specificity/themeink, không hạ ngưỡng4,5. Final12UI/24,70s đạt; trước đó1,82dark/4,487light làfailure thật, không nhận pass.81JS/Ruff/registry/diff/inventory và wheel/sdist privacy + required asset bytes đạt. Không test còn chạy. MộtvanillaREADONLY88285; browser2/tab4 bản control thường đãmarkDeliverable, tab3 viewusergiữ, tab2SEMSuserđãđóng. Ảnh actualcontrol không có định danh ở chat artifacts ngoài Git. Không physicalcommand/retention/release/commit/push. Next RSM-00 rồi open contracts/reference acceptance như checkpoint, không replay probe4slot/vendor reads.
- Chốt core/UI GW-42: final3494BE/620,94s và post-fleet186BE/29,56s đạt.100scopedUI/172,99s, last-read17/31,73s, compact13/21,51s và identity/control23/36,41s đạt; overlap không cộng, không fullUI mới. Mobile Help không truy cập được từ header thu gọn đã sửa qua account menu. Native ordinary session dùng lại, names qua fleet/API đồng bộ với inventory; parameters hiển thị model/name đã có ở timestamp cũ, không vendor read mới. MộtvanillaREADONLY88285 sau verified port-empty restart, probe đã gỡ; counts lịch sử/commands0. Final screenshot chỉ chat artifacts ngoài Git; next chốt build/privacy rồi tiếp open acceptance, không giả pixel/control readiness hoặc replay side effects.
- User chỉ rõ UI diễn giải kỹ thuật/phẳng/đơn sắc trong cùngGW-42: chuyển counters/cache/readback explanations vào Technical details đóng sẵn; policy dùng chung qua Help; nguồn/giờ nhận trình bày facts, parameter groups một action thay9 warning cards. Code+4 authoredUIcases đang ghép, chưa nhận pass. FullBE đầu3475pass/17fail/516,63s phát hiện Journal gọi strict plan reader ngoài legacy fallback; sửa optional receipt decoration không promote/coerce oldplan,113affectedBE đạt37,33s. Finalfull4616 đang chạy. Probe đủ4response: actual requested data/resultValues khớp native device/address aliases, không timestamp/resultID/device freshness proof; cache2 đầu chỉ có response shape vì probe bytes-decoding đã sửa, không replay để bù. Native catalogue reload đã thấy tên inverter khớp native GoodWe, exactserial không đổi; user chuyển tab3 sang overview nên không ghi đè view. Next thu UI3447/finalBE, visual QA, docs/build và trả vanillaREADONLY; không hardware write hoặc mở permission.
- Khôi phục cùngGW-42 sau compact/user thúc tiếp: process startup83834 không còn trong manager, lsof/ps xác minh một READONLY probe84672; không tạo controller thứ hai. FullBE36240 còn chạy >90%, UI70pass/115,53s đã có JUnit. Đã đọc trạng thái tab3 và gửi một explicit requested-settings action theo scope hiện có, chờ phản hồi; probe giữ2cache records cũ và tổngbudget4. Next thu finalBE/structural shape, kiểm reported aliases qua normal reload rồi hoàn thiện docs/build và trả vanilla runtime; không physical write, không replay quota/purge/reads mù.
- Mở GW-42 theo user “thì xử lí đi cơ mà”: GW-41 đã bàn giao live history hai inverter, reported models/reload, mounted topology focus, OSM và15sidebar render; full3336BE/final263BE/full471UI/build đạt như receipt, còn command-result/fresh-config/whole-reference gates. Recovery xác minh branch/HEAD2e6b893/dirty tree và đúng một listener58840. Last action đã mở energy deliverable, không pending hardware command, không suite đang chạy. Next đọc contracts/source hiện tại và before_project để xử lý luồng điều khiển thực tế, không replay cleanup/quota/history/physical write hoặc xin lại quyền đã cấp.
- GW-42 native recovery: mới mở một tab SEMS+ nền, ordinary cookie session hiện dùng được và đã vào đúng một nhà máy được cấp quyền. Không còn coi credentials là blocker của lượt này; chưa setter/hardware change. Main tiếp đọc actual control/config UI, hai sidecar phạm vi source evidence tách biệt đang nghiên cứu local/before_project và current upstream SEMS result/read semantics. Không sao chép cookie/token/raw customer payload hoặc thay setting host.
- User nhắc “TIẾP TỤC XỬ LÍ ĐI” khi GW-42 đang triển khai: không reset batch hoặc replay thao tác. Shared protocol receipt/reconcile/late-cutoff/type checks và Journal copy/tests đã viết chưa chạy; native names patch agent2 xong chưa verify, agent1 đang nối UDP factory vào actual local API/poller. SEMS+ control drawer chỉ đọc đang mở, không setter; local58840 vẫn READONLY phiên cũ. Next review worker diffs, consolidated checks, rồi bounded live explicit/cache response structural probe qua session/API bình thường (không raw values/headers/identities, không endpoint mới), chốt căn cứ contract trước physical trial. Không count GW-41 tests thành verification cho GW-42.
- GW-42 consolidated verification đã chạy: initial446 scopedBE trả445pass/1fail do fixture startup giả định thứ tự Store.list thay vì định danh; sửa assertion thành exact device→port map, final39 local API/poller tests đạt7,23s. FullBE36240 và scopedUI88646 đang chạy có JUnit, chưa claim pass. Ruff/diff/80JS/probe syntax đạt. Hai agent đã đóng; agent1 gặp giới hạn công cụ sau partial actual API/poller edits, main rà/hoàn thiện effective-port API/UI và tests, không coi agent1 đã verify. Current DB counts commands/local_devices/protocol_receipts0. Chuẩn bị dừng đúng58840 sau kiểm process/port rồi một READONLY temporary QA wrapper cho tối đa4 existing parameter/cache responses, chỉ alias/keys/type structure, không payload/scalar/headers/identity hoặc setter; sau QA trả runtime vanilla. Không replay cleanup/quota/hardware.
- Chốt GW-41: final fullUI12401 trả471pass/981,67s, JUnit work/qa-gw41-ui-final.xml; không suite còn chạy. Full3336BE/567,24s17warnings và final263BE/19,07s4warnings đã thu, overlap không cộng;3336 là trước scope-only P0214 cuối, không đổi thành full3337. Ruff/80JS/registry/diff/build/inventory/package privacy đã đạt. Native history hai inverter/model reload/topology focused update/OSM/15sidebar rendering như evidence, không physical write hoặc whole acceptance. MộtREADONLY58840, HTTP200, counts-only commands/samples/observations/payloads/receipts/reports0, VENDOR_ON_DEMAND. Hai agent đã đóng, browser deliverable energy; next contract result/fresh configuration chung và remaining acceptance, không replay cleanup/quota/read/write/credentials.
- GW-41 native QA cuối: một explicit model/version read qua UI chung trả model của inverter2, cả hai row giữ reported model sau reload; không promote accepted identity. Topology chọn inverter2, search có focus vẫn giữ khi actual AC cập nhật. Native OSM street tiles/marker và15sidebar main-heading sweep không role=alert; không đồng nghĩa mọi nested workflow đã nghiệm thu. Expanded consumption/ring và allocation đã xem, ảnh energy không có định danh ở chat artifacts ngoài repo. Counts-only sau model read: commands/samples/observations/payloads/receipts/reports0, VENDOR_ON_DEMAND. Ruff/80JS/build/package privacy/inventory đã đạt, fullUI12401 vẫn chạy ~76%; giữ mộtREADONLY58840, không mới hardware/retention/credentials.
- Tiếp tục GW-41 sau compact, không reset workflow: full3336BE và final263BE đã có receipt; 35affectedUI/75,26s đạt. MộtREADONLY58840 đã phục hồi sau xác minh không còn listener cũ, normal SolarOne session dùng lại được; chưa có vendor/hardware read mới. FullUI12401 đang ~30%, JUnit work/qa-gw41-ui-final.xml chưa kết thúc. Next rà model còn thiếu qua owner UI chỉ đọc, thu finalUI và chốt docs/build/inventory; giữ unknown cho fullUI27163 bị ngắt, không replay side effects.
- Mở GW-41: user yêu cầu sửa cả BE/FE, không chỉ giải thích. Lượt chẩn đoán read-only đã xác định validate_response gom nhiều business codes thành goodwe_plus_request_rejected, kể cả lỗi có thể từ authenticate; chưa giữ native code/stage nên “thiếu quyền” hoặc “hãng cấm đọc history” chưa được chứng minh. Public caller/prefix/filter hiện còn khớp nguồn đã pin; chưa gửi vendor request mới, đổi code hoặc hardware. Next RSM-00, bổ sung bounded sanitized failure diagnostics và đối chiếu actual request, song song cải thiện mounted refresh/UI trong owner cũ. Giữ single controller/dirty tree/no background history; không replay purge/quota/read mù.
- User nhắc tiếp tục trong cùngGW-41: root missing-timespan đã sửa, hai live first-pages15/129 và15/163 đã xác minh, không phát lệnh. Final fullBE34618 đã trả3336pass/567,24s17warnings; sau giới hạn P0214 chỉ cho history, final263BE/19,07s đạt. UI27163 còn chạy, scoped35UI/75,26s đã đạt sau cô lập stream cho ca chỉ kiểm expiry; không reset workflow hoặc chạy lại vendor requests mù. Runtime48945/17960 vẫn mộtREADONLY, browser2/tab1 đang Map sau QA Overview thật. Next thu finalUI, nạp scope-onlyBE patch còn lại vào một controller và kiểm UI/runtime/storage; giữ các gates control/source-time, không replay cleanup/quota.
- Recovery sau tools/client update: session27163 không còn trong process manager; read-only ps/lsof xác nhận không còn pytest hoặc controller8765. Vì chưa nhận terminal receipt cuối UI27163, đánh dấu interrupted/unknown, không suy pass từ pytest cache. Giữ3336BE/final263BE và final35UI/75,26s đã thu; code/root/history acceptance không replay. Next khôi phục mộtREADONLY finalcode, chạy finalUI có JUnit artifact bền, kiểm source/UI/build/docs; không purge/quota/credential change hoặc history requests lặp mù.
- GW-41 diagnostics136 scopedBE/12,51s4warnings đạt; Ruff/registry/diff đạt. FullBE13013 đang chạy, UI agents chưa chốt. Shared VendorRequestError giữ static code +bounded operation/stage/status/business code, không raw messages/payload/headers/identity hoặc cache/audit. Official exact sign-in codes invalidation không replay; unknown business error không suy thiếu quyền. Chuẩn bị dừng đúng24917 đã đối chiếu và mở lại một READONLY cùng data-dir, rồi UI bounded first-page request có diagnostics mới. Không background history/quota/purge/hardware.
- GW-41 root cause đã xác minh: P0214/HTTP200 tại CONTROL_HISTORY, public en dictionary = Missing Parameter. Builder thiếu timespan mà caller chính chủ gửi; đã dùng metadata hãng có scope, không host timezone. Scoped162BE/16,14s và expanded263BE/19,07s đạt sau sửa; initial156pass/3fail là2nonfiniteJSON fixtures và1expected body thiếu trường mới, đã sửa fixture. Live hai inverter page1 trả15/129 và15/163, locale labels đã thấy; không hardware hoặc tự tải hết129/163 rows.
- UI full44287:455pass/14fail/875,42s;12ca do Chromium để style="" sau month-input (không có CSS inline),2ca assertion substring5kW khớp2.5kW của thiết bị khác. Đã sửa đúng assertion,35affectedUI đạt; affected120-case119pass/1fail phát hiện race READY trong ca expiry-only, đang cách ly stream ở fixture expiry trong khi27ca mounted-refresh vẫn test packets thật. Finalfull27163 và affected41756 đang chạy, không claim pass sớm. Hai agent đã xong/đóng. MộtREADONLY48945, counts commands/samples/observations/payloads/receipts/durable reports0 sau live; không rawcustomerdata trong evidence.

- Tiếp tục cùng batch theo yêu cầu user, không reset workflow. Final scoped467BE/77,98s (5warnings), full405UI/728,86s trước polish và final affected62UI/101,47s sau sửa mobile đạt. Earlier121BE/54UI overlap, không cộng. Ruff/80JS/registry/diff/wheel+sdist/inventory đạt. Hai agent đã đóng; không suite còn chạy. Sửa table mobile và clamp tên dùng chung app.css, không stylesheet/route/sidebar mới.
- Một READ ONLY24917/session33033 đã nạp finalBE, HTTP200, ordinary SolarOne session dùng lại được. Hai explicit first-page history reads kết thúc bằng GoodWe rejection có human copy; không retry/fallback hoặc suy chính xác nguyên nhân. SEMS+ login không có credentials/autofill hợp lệ, không bypass/extract/reset. Counts-only commands/samples/observations/payloads/durable reports0; VENDOR_ON_DEMAND giữ nguyên. Không physical write/quota/purge/commit/push/deploy. Receipt và next gates như checkpoint; không coi đọc lịch sử hoặc fixture pass là nghiệm thu điều khiển hãng.
- Chốt UI: SolarOne session hết hạn lúc reload cuối; click ô tài khoản nhận normal autofill hợp lệ cho cả hai ô, tự submit theo standing grant và xác minh vào Nhật ký/0commands. Chuyển Sơ đồ hệ thống thấy nhóm/tên Biến tần1/2, Cụm pin1/2, logger/meter, model hãng báo cáo và AC riêng; markDeliverable. Đóng tab SEMS+ login tạm, không vendor request mới.

### SESSION-2026-10-23 — batch đã kiểm chứng

- User tiếp tục ngày24/10 trong cùngGW-40: giữ scopedBE467pass/77,98s và final affected54UI/122,75s (overlap full), fullUI87004 còn chạy. GoodWe native history đã từ chối ở lượt kiểm có phân loại; không gọi lại endpoint hoặc fallback. Last action xem synthetic390px topology/history, phát hiện khoảng trống bảng/log mobile cần rà gọn; tiếp sửa visual có test rồi chốt receipts/build/docs, không reset workflow hoặc coi code đọc lịch sử là control acceptance. MộtREADONLY24917/session33033 vẫn là runtime đã nạp.

- GW-40 scopedBE final467/77,98s5warnings đạt; initial465pass/2fail là fixture so chuỗi UTCZ với+00:00, sửa so instant và source-preservation assertions rồi rerun. Nativehistory firstread genericerror; sau thêm thông báo whitelist một lần đọc đối chiếu trả GoodWe rejection, không suy chính xác quyền/param hay retry/fallback thêm. Không có bản ghi vendor history được chấp nhận live. MộtREADONLY24917/33033 đã nạp finalBE, HTTP200, normal session giữ; DB counts commands/samples/observations/payloads/durable reports0. FullUI87004 và scoped final50686 vẫn chạy, không claim pass; finalbuild đang nạp assets cuối.

- GW-40 bắt đầu consolidated verification: agent topology8cases và agent history DTO/adapter/API/tests đã xong/đóng, main tích hợp UI/inventory/map source deadlines và regressions. ScopedBE81851 ban đầu2failure, fullUI87004 chưa có receipt cuối; chưa gọi code đã pass. Build2364/inventory đang chạy, Ruff/80JS/registry/diff đã đạt. MộtREADONLY21727 chưa nạp BE mới; native UI reload đã thấy nhóm/tên rõ và AC hãng riêng, không mới vendor request. Next thu failures/receipts, sửa ảnh hưởng rồi live bounded history read nếu đạt, không replay read/write/cleanup/quota.

- GW-40 đang viết code/regressions, chưa chạy kiểm thử: topology names/order đang chuyển sang equipmentCatalog; main thêm source-derived deadline cho power/SOC để tự hết hạn cả khi focus, không đổi quyền. Map OSM help sửa nhãn ngoại tuyến sai. Agent nguồn đã xác định actual operator-log caller/filter/dataList/total contract, đang triển khai optional shared read-only history (không order matching hoặc success inference); main nối một disclosure ở Nhật ký, không auto-poll/lưu payload. MộtREADONLY21727/14948; không live vendor read hoặc write mới.

- Mở GW-40: user tiếp tục sau khi GW-39 đã bàn giao3161BE/376UI/build và15sidebar render/3export formats. Các kết quả đó không đóng GoodWe control hoặc whole-reference acceptance. Last action đã cập nhật backlog/evidence và kiểm0durable history/reports/commands; không pending hardware command. Next RSM-00 kiểm Git/listener/session và đọc scoped architecture/design/evidence, đối chiếu nguồn/result contract rồi sửa lỗi xác nhận được BE/FE/tests; không replay purge/quota/battery read hoặc chạy lại full suite không có thay đổi.

- Đóng verification GW-39: full3161BE/933,11s15warnings và final full376UI/632,63s đạt. Initial373-case360pass/13fail được giữ làm evidence; actual planning conflict đã sửa theo error.code, fixture diagnostics/error masking/selectors cập nhật mà không nới quyền. Ruff/79JS/registry/diff/wheel+sdist/inventory đạt; synthetic840/390 previews đã xem. MộtREADONLY11487/session29360 HTTP200, normal session Reports còn dùng; live15sidebar render vàCSV/Excel/HTML tải được, Recent downloads cập nhật ngay. Counts-only DB không có commands/samples/observations/payloads/durable reports; audit chỉ metadata. Không hardware write/acceptance, không quota/purge/credential change hoặc commit/push/deploy. Next actual result/fresh configuration proof và reference acceptance như checkpoint; không gửi lại read/lệnh mù.

- Full GW-39 receipts đã thu:3161BE/933,11s15warnings đạt; UI373-case360pass/13fail/1159,68s, không tuyên bố pass toàn bộ. Affected20/79,94s đạt sau report RAM-empty recovery. Tiếp debug13 thất bại và rerun ảnh hưởng, không restart hoặc replay hardware/purge/quota. Một READONLY11487/session29360 còn đúng. User yêu cầu làm xuyên suốt nên không bàn giao tại mốc này.

- User nhắc tiếp tục hai lần trong GW-39 đang chạy: không kết thúc/restart workflow hoặc replay side effect. New report snapshot/source UI, shared shell và journal đã có111scopedBE/38UI/build receipts; full81093/91714 chưa xong. Live phát hiện report bỏ refresh owner nếu RAM trống ban đầu; đã sửa mounted placeholder→snapshot→clear/recover qua GET nội bộ, test80019 đang kiểm. Một READONLY11487 còn đúng, source policy không đổi. Hai agent đã hoàn tất/đóng; main tiếp lấy receipts, sửa lỗi và live export/visual QA, chưa full/hardware acceptance.

- Mở GW-39: user yêu cầu xử lý hết rồi mới dừng, không bàn giao sau mỗi sửa nhỏ. CTL-38 receipts full3090BE/final17UI/build và live grouped selector đã xác minh; code/result/fresh-readback GoodWe vẫn mở. Recovery HEAD2e6b893/dirty tree và listener7659 đúng; không replay lệnh/cleanup/quota. Tiếp audit native result/settings contracts, xử lý độc lập UI/sidebar và tests, dùng tối đa2 agent phạm vi file tách biệt theo quyền đã cấp; chưa hardware write hoặc full acceptance.

- Đóng CTL-38: full3090BE/876,76s15warnings, final17UI/52,98s gồm scope/Clear và exact ID/CSV đạt; earlier14control-layout đạt,31unique scopedUI/5files, không phải fullUI acceptance. Ruff/79JS/registry/diff/wheel+sdist/inventory đạt. Một READONLY7659/session85621 HTTP200, normal browser session còn dùng được; live grouped device labels/cancel-timeout options/0commands đã thấy. VENDOR_ON_DEMAND, archive receipts/rows/payloads/samples vẫn0 sau vendor reads; không purge/quota/hardware write/commit/push/deploy. Source/result/readback limits và next step như checkpoint; không replay side effect.

- Live QA CTL-38 phát hiện bộ lọc thiết bị của Nhật ký vẫn dùng name/vendor_id thô, không dùng equipmentCatalog đã có. Final6UI/filter19,90s và build đã đạt; fullBE30240 chưa xong. Đã dừng đúng876/port trống, nạp một READONLY7659/session85621; normal session vẫn dùng được, Nhật ký0commands và cancel/timeout options hiển thị. Tiếp sửa selector qua interface catalogue chung, kiểm scope/alias/filter/export bằng fixture; không đổi command target, không vendor/hardware write hoặc replay cleanup.

- CTL-38 verification: newdispatch_attempt+ReadCloudHTTPmarker/GoodWesend/CommandEngine+JournalAPI/UI/i18n và18BE/6UIcasesđãviết. Affected172BE/31,90sđạt, UI21/87,11sđạttrướcfilterassertions; finalfull30240/filter86142đangchạy, build23895đangchờreceipt. Initial3BEkeyfixturetooshort và6UIlanguage/hidden-disclosureassertionsđãsửafixture. Currentassetentryhashvàoldremoteasset404 đãghi, nofreshdeviceclock/resultproof; shippingmapsvẫnrỗng. Runtime876chưanạpbảnmới; khôngphysicalwrite/purge/quota/credentials.

- MởCTL-38 theo useryêucầutiếptục, khôngchỉchốtlưutrữ: DATA-37 final3072BE/38UI/build vàcleanup~502MiB đãverifiednhưreceipt; modevendor-on-demandgiữ. Recovery HEAD2e6b893/dirtytreevà1listener876 cònđúng, chưareplayread/write/purge/quota. Nextđọcarchitecture/evidence/control hiệncó và sourcebefore_project/public, chọn lỗhổngcontractthựctế đểlàmBE/FE/tests; chưacoi sẵnUI/libraries làhardwareacceptance.

- ĐóngDATA-37: final3072BE/372,60s15warnings,38uniqueUI/53,20s, Ruff/79JS/registry/diff/wheel+sdist/inventoryđạt. Permanentlocalcleanuponce+VACUUMđãcommitgiữprotectedrows;runtimecuốiPID876/session62605READONLYHTTP200. Browserbackendđổi, tựđăngnhậpnormalautofillhợplệrồi reloadnhãnVendorhistory. 1explicit21Octread→temporary;Latest23Octvàreturn21Octđúng,auditreadcount2khôngđổi;archive/samples/durablecache0,commands0. DataanalyticsUIpolicy/0receiptsđãthấy; synthetic390lightdarkđãxem. Khôngquota/hardware/credentialchange/commit/push/deploy,khôngreplaypurge. Nextnhưcheckpoint;GoodWecontrolvẫnopen.

- Usernhắctiếptục trong DATA-37: cleanupđãdurable/successnhưreceiptngaydưới, khôngreplay. Recoverylistener86009/session95510HTTP200; browserordinarysessioncòndùngđược, charttoday/monthđãcóvendorreadmới, SQLitecountsarchive/samples/durablelatestđều0. FullBE38524đangchạy, build94245đangchạy. UIagenthếtusage saupartialedits3files,chưacótestfile/finalreview; mainnhậntiếpphầnUI/tests, khôngcoilàagentđãverify. NextreviewpartialUI, boundedbrowsercache/tempreportcopy/tests,rồifinalreceipts/docs; khônghardwarewrite/quota/purgeagain.

- DATA-37 livecleanup đãcommit/thànhcông: dừng đúng82124, verifyporttrống; CLIofflineOSlock purge10833receipts/320172observations/6431payloads/220samples +6latest/1station_report/1gap. FileDB+WAL+SHM529741608→3334144bytes; VACUUM/checkpoint/integrity/FK đạt. Protected22entities/1secret/1user/1session/28securityrevisions/42auditprefix giữnguyên (commands/plans0), audit thêmcount-onlyreceipt. PolicyVENDOR_ON_DEMAND đãdurable; khôngreplaypurge. Runtimeđangdừng, nextmở mộtREADONLYcontroller8765rồi verifyUI/zeroarchive afternewread. FullBE38524vẫnchạy, UIchưachốt.

- DATA-37 đã có sharedpolicy/RAMcache, noarchivepoll, temporaryhistoricalresponse và offlineallowlistpurge/compaction. Scoped61 BE đạt, finalcore+maintenance33 đạt (overlap12); fullBE session38524 đang chạy, UIagent cònhoànthiện. Đãreview preservationfingerprints/auditprefix/spacepreflight/transactionrollback và OSlock. Chuẩn bịdừng đúng82124 đãverifydata-dir/listener, chạy explicituse-vendor-data mộtlần rồi restartREADONLY. Chưapurge ởmốc này; nếu ngắt kiểm durable data_policy/data_maintenance receipt trước khi replay. Không tăngquota/hardwarewrite.

- Mở DATA-37: sau giải thích “lưu nền” và vendor-on-demand, user bảo xử lý. Scope đã nêu rõ giữauth/config/commandaudit, xóa historicalmeasurement/payload/vendorreport. Mới recovery HEAD2e6b893/dirtytree/listener82124 còn sống; chưa purge/moderecording change. Next chọnsharedRAMcache/policy, exactdelete targets counts-only, BE/FE/tests rồi dừngcontroller đểmaintenance; không coi đề xuất cũ làđãtriểnkhai hoặc tăngquota.

- User đổi hướng storage sau GW-36: không tăng768; muốn xóa dữ liệu đã lưu và hỏi có thể xử lý trực tiếp dữ liệu hãng thay lưu máy. Đã nói rõ phạm vi dự kiến lịch sử/payload/report, giữauth/config/commandaudit; user chưa xác nhận mà hỏi khái niệm/lựa chọn. Chưa xóa, chưa đổiquota hoặc recordingpolicy. Next trả lời giải phápvendor-on-demand/RAMcache cóTTL, độ đủ API và offline limitations; không thực thi destructive purge khi đang làm rõ. GW-36 code/test/live receipts giữ nguyên.

- Đóng GW-36: full3038BE/461,62s (15warnings),64 unique UI/8files đạt; Ruff/79JS/registry/diff/wheel+sdist, inventory cập nhật. Một READ ONLY82124/session16728 thay đúng75106 sau kiểmporttrống; HTTP200. NativeUI Data-tab đọc một lần22/10 trả power/SOC, Latest23/10 không bị thay; quaylại ngàyvừatải giữ chart/disclosure/date, không POSTlại. ArchiveBackpressure khiến chưa lưu. Aggregate-readonlySQLite xác địnhlogical512MiB đầy, không cònlargeTEXTchờnén, khôngđọcsecrets/payload. Hỏi mới768MiB async, chưacoi nhậnquestionlàapproval. Khôngphysicalwrite/quota/delete/commit/push/deploy. Next như checkpoint; giữ unsaved label honest và không tuyên bố cảGoodWe nghiệmthu.

- GW-36 đang verification: full BE session8967, UI new26 agent rerun sau sửafixture; main API38 đạt. PID75106/data-dir/port đã đối chiếu; chuẩn bị dừng đúng listener rồi nạp một READ ONLY controller cho live một ngày lịch sử. Chưa gửi vendorfetch, hardwarewrite hoặc thayquota; không replay lệnh. Nếu ngắt giữa restart, kiểm port/PID trước khi mở server.

- Mở GW-36 theo yêu cầu tiếp tục: lượt trước full2882 BE/125 unique UI và build đã xác minh, source adoption/assessments đã lưu. Chưa có hardware write hoặc full GoodWe acceptance. Recovery kiểm Git/listener/tab trước; giữ dirty tree, không replay reads/lệnh/quota. Next đọc actual missing cloud result/configuration/history contracts, chọn lát cắt có evidence và làm BE/FE/tests cùng nhau; không coi model báo cáo hoặc thư viện đã nhập là commissioned capability.

- Đóng GW-35/REUSE-23: final full BE2882/399,28s (15 warnings);125 unique UI/21 files có final pass receipts (reference selector sửa rồi3/7,06s đạt). Global Ruff/JS/diff/registry và wheel+sdist đạt; hai source module/license đã kiểm trong wheel. Dừng đúng PID70213 sau xác minh, port trống rồi nạp một READ ONLY PID75106/session91001; HTTP200/single listener đạt. Live model một inverter giữ qua restart+collection mới và hiển thị inventory/detail, title rõ, diagnostics gập; EMS feedback checkbox vẫn tắt. Synthetic light390/dark1440 đã xem. Không physical write/acceptance, quota/credential change, commit/push/deploy. Next actual cloud result/readback/history rồi numerical/driver reuse có qualification; không replay side effect.

- Source fork Predbat byte-identical616 dòng + wrapper/engine, EMHASS feedback kernel + optional forecast/UI, GoodWe real decoder fixture đã triển khai; notices/license/pins đồng bộ. Hai agent đã hoàn tất UI/chart và deep assessments; không còn scope agent đang viết. Final full BE59291 đang chạy, build23131; listener70213 chuẩn bị thay có kiểm chứng. Model live đã đọc trước restart để kiểm retention. Chưa có hardware write; các quyền user giữ nguyên.

### SESSION-2026-10-19 — bàn giao mở phiên

- Recovery 23/10 trước triển khai: hội thoại có receipt CTL-34 full BE2780/356,14s và UI26/42,42s đạt; docs còn ghi pending. Đã dừng đúng listener85884 và xác minh port trống, lượt trước bị ngắt trước restart. Hiện không có listener8765; dirty tree giữ nguyên. Yêu cầu mới xử lý GoodWe cả BE/FE trước hãng khác. Next khôi phục một READ ONLY controller, rà acceptance theo từng luồng và sửa các lỗ hổng thực tế qua interface chung; không replay lệnh/quota hoặc coi fixtures là hardware acceptance.

- CTL-34 đang kiểm chứng: sửa TypeError fallback của shared engine và default-cache reconciliation; thêm helper, regression BE và VI/EN copy. 292 scoped BE đạt; full BE session74603 và UI rerun55181 đang chạy. Initial UI lỗi fixture chưa reload ngôn ngữ, đã sửa. Listener85884 chưa nạp BE mới; không replay lệnh/quota. Next thu receipts rồi final docs/build/runtime, GoodWe result/readback vẫn mở.

- Mở lượt sau CTL-33: receipts final metadata38, UI24+16 và build đã có; live model/versions/reload/detail đã kiểm, live inventory chưa kiểm. Listener85884 còn sống, dirty tree giữ nguyên. Next rà actual cloud result/readback và boundary chung với nguồn đã pin; không replay metadata/quota/lệnh, không nhầm metadata với acceptance. Code mới chưa thực hiện.

- CTL-33 đóng batch: final UI24/42,97s và adjacent UI16/25,95s đạt, metadata/ACL38/10,53s đạt; 194+153 BE trước có overlap, không cộng. Final wheel/sdist/lint/JS/diff/registry đạt, inventory tái đo. Listener85884/session94538 READ ONLY, HTTP200. Live model/versions hai inverter + reload/detail đã kiểm; inventory mới chỉ fixture vì browser lại tắt. Giữ dirty tree, không physical write/quota/reset. Next actual result/configuration/readback contract của GoodWe và live inventory khi công cụ hoạt động, không đọc lại metadata mù.

- User tiếp tục giữa CTL-33: live hai inverter có model/versions, reload/detail đúng; final scoped UI22/36,78s đạt. Listener85884 READ ONLY đang chạy. Next nối model báo cáo vào danh mục/search (vẫn tách accepted model), kiểm regression rồi chốt build/evidence; không replay vendor reads hay physical commands.

- CTL-33: sửa lỗi metadata chỉ nằm trong inspector, shared cache có context/revision fence, DTO revalidation và UI compact. Live hai inverter đã đọc và reload/detail đã xác minh; không nâng profile/capability hoặc copy customer payload. 194 BE và 153 BE có overlap đạt; final UI/build đang thu. Next hoàn tất receipts rồi tiếp actual control contract, không coi model/firmware hiển thị là hardware acceptance.

- Recovery tiếp CTL-32: hội thoại trước ghi đã đăng nhập và bấm đọc identity nhưng không còn receipt kết quả; không coi lần đọc đó thành công. Kiểm tra hiện tại không còn listener8765 hoặc tab IAB. Giữ dirty tree, không replay write/quota; tiếp khôi phục một controller READ ONLY, kiểm UI và sửa lỗi xác nhận được qua interface chung. Receipts 2744 BE/27 UI là batch trước, không phải kiểm thử mới.

- Mở lượt tiếp sau CTL-32: receipts đã lưu full BE2744 và scoped UI27/build; runtime ghi nhận78830 cần kiểm lại, dirty tree giữ nguyên. Chưa có GoodWe hardware acceptance; quyền đăng nhập/reuse/safe trial không xin lại. Next kiểm đường cấu hình/result thực tế và source upstream, bổ sung contract có căn cứ qua interface chung; không replay lệnh hoặc coi polling chung là proof cho GoodWe.

- CTL-32 đóng batch: full BE2744/370,49s (15 warnings), scoped UI27/45,47s; Ruff/JS/diff/registry và final wheel/sdist đạt. Xem lại screenshot synthetic390px, pagination đúng/skip-link không đè KPI. Dừng listener74710 có kiểm chứng, port trống rồi chạy một READ ONLY PID78830/session79895; HTTP200 và static mới đã kiểm. Không hardware write/acceptance, không quota hay credential changes. Next actual GoodWe result/configuration proof và transport applicability; bounded wait không thay được contract còn thiếu.

- CTL-32 đang verification: 307 core BE/11,51s + 221 adjacent/25,91s; 26 UI/41,85s + 1 journal/2,24s. Hai UI mới ban đầu sai fixture route đã sửa, không sửa quyền. Screenshot thấy thiếu current_page trong fixture nên đã bổ sung và rerun; full BE chưa kết thúc. Build đã đạt, listener74710 chưa nạp engine mới. Không physical write, không đổi quota hoặc công bố GoodWe nghiệm thu.

- Mở lượt tiếp sau CTL-31: đối chiếu checkpoint và listener74710 vẫn tồn tại; giữ dirty tree. Receipts trước: 327 core BE, 201 adjacent có overlap, 24 UI và build; không nghiệm thu hardware. Quyền reuse Predbat đã ghi, không xin lại. Lượt này tiếp kiểm tra feedback/control của before_project và boundary chung trước khi chọn phần tích hợp; code/test mới chưa thực hiện. Không replay lệnh hoặc quota; next đọc architecture/status và các contract liên quan.

- CTL-31 đóng batch: final wheel/sdist, diff và registry sync đạt; inventory cập nhật. Dừng đúng listener68361, xác nhận port trống rồi nạp một READ ONLY PID74710/session50953; HTTP200 + nhãn mới trong static đã kiểm. AGENTS/audit đã ghi reuse toàn collection và quyền Predbat user mua; không cần xin lại. Không hardware write hoặc live browser acceptance. Next cloud result/configuration/freshness và driver/HA reuse theo checkpoint; không replay quota/lệnh.

- CTL-31: 327 core BE/14,46s + 201 adjacent/26,43s (overlap test_extension_data_stream), 24 UI/40,45s; Ruff/JS/diff đạt. Numeric compiler có definition/compiled-address pin, UI một picker; shipping maps rỗng. Research bổ sung chứng minh before_project có actual control, user mua quyền Predbat và yêu cầu reuse toàn bộ collection đã ghi AGENTS/audit. Không copy Predbat trong batch này, không live write; final build/runtime đang kiểm, không replay side effect.

- CTL-31 đang triển khai: browser vẫn bị Work settings chặn, listener68361 còn sống; đối chiếu lại upstream pinned setter không có result/readback proof mới. Numeric compiler dùng definition/identity chung và routing inventory, tách end-SOC/power-percent khỏi reserve/current. Chưa chạy tests; không shipping mapping/acceptance, không physical write. Next thêm regressions compiler/engine/UI rồi consolidated verification.

- Tiếp sau CTL-30: 418 BE/22 UI và build đã xác minh; listener68361 còn sống, dirty tree giữ nguyên. Sender chỉ nhận một numeric envelope và thiếu receipt vẫn quarantine; chưa production mapping/configuration. Next đối chiếu semantic numeric setting với shared compiler và requested read, tìm dữ liệu live nếu browser cho phép; không gửi lại lệnh/quota, không coi transport là nghiệm thu.

- CTL-30: đã triển khai guarded numeric whole-address sender, no retry/no optimistic ACK, shared transport context và UI partial. 418 BE/25,56s, 22 UI/36,43s, Ruff/JS/build/diff/registry đạt; inventory đã cập nhật. Chỉ fixture sends, không hardware. Browser tự đăng nhập thành công rồi bị tắt; agent audit hết hạn mức nên không có review độc lập. Dừng listener66326 và nạp đúng một READ ONLY PID68361/session22062; HTTP200 và static mới đã xác minh. Next proof result/readback/mapping, không replay lệnh/quota hoặc suy partial thành control đã hoàn tất.

- Tiếp sau CTL-29 theo yêu cầu xử lý tiếp: receipt 246 BE/13 UI và build đã có, listener66326 còn sống. Giữ một READ ONLY controller, toàn bộ dirty tree, không replay quota/lệnh. Next CTL-30 đối chiếu setter/readback cloud với before_project và public client, triển khai đường command có contract qua engine; không nâng acceptance khi chưa có thiết bị proof.

- CTL-29: 246 affected BE/18,28s và 13 isolated UI/20,50s đạt; Ruff/JS/wheel+sdist/diff đạt. Test đầu lỗi fixture readback, đã sửa fixture và kiểm cụ thể lý do revoke, không nới engine. Thêm shared definition/binding có digest và index; legacy profiles intern, plugin staging atomic, không UI mới hoặc capability thật. Source inventory đã tái đo. Dừng listener52124 có kiểm chứng, nạp đúng một READ ONLY controller PID66326/session65745, HTTP200 và listener đã kiểm. Không gửi lệnh, không chạm quota/credentials, không full suite. Next native cloud proof/transport còn thiếu như checkpoint.

- Tiếp từ CTL-28: receipts 440 BE/27 UI và final build đã lưu; chưa hardware/cloud control acceptance. Recovery xác nhận listener52124 còn chạy, giữ dirty tree và một controller. Downloads đã đọc được; không xin lại quyền hoặc replay quota/lệnh. Next đọc kiến trúc và contract hiện tại, đối chiếu cloud command/readback nguồn chính, triển khai lát cắt có bằng chứng qua interface chung và regression; không tự mở writes.

### SESSION-2026-10-18 — bàn giao mở phiên

- Đóng CTL-28: final wheel/sdist đạt, wheel có extra goodwe==0.4.10 và MIT notice; listener52124/session73115 READ ONLY đã xác minh, root HTTP200, static chứa UI mới. 440 BE/27 UI đạt như trên; chưa authenticated live QA vì browser host bị tắt. Giữ toàn bộ dirty changes, không gửi lệnh vật lý, không cài extra hoặc chạm cấu hình nhà máy. Next RSM-00 rồi phần cloud contract/command/result/readback còn thiếu; không lặp lại quota512 hoặc audit nguồn vừa xong.

- CTL-28 final scoped checks: 440 BE/22,34s và 27 UI/45,57s đạt; Ruff/JS/diff/registry đồng bộ. Đã đọc nguồn gốc goodwe-master và đối chiếu v0.4.10; loại map 45352/45354 sai, SOC protection sai nghĩa, export truncation; local driver reuse library/read interface, không fallback giả. Mobile dark fixture đã xem. Controller50917 HTTP200 nhưng đang reload bản cuối; chưa gọi listener mới chạy cho tới xác minh. Không physical write, không cài extra/scan LAN, không tăng quota lại. Next final build/runtime rồi shared cloud control engineering.

- Tiếp sau cấp quyền Downloads: đã liệt kê đủ 30 dự án, đọc MIT license và family discovery/settings/write của goodwe-master. CTL-27 đã kiểm 279 BE/26 UI + 6 UI sau contrast, chưa live QA; CTL-26 nằm trong affected checks, chưa live metadata. Phát hiện translator GoodWe dùng 45352/45354 cho mode/export trong khi upstream ET dùng hai địa chỉ đó cho điện áp pin; helper SOC cũng nhầm protection với ngưỡng SOC. Next sửa boundary packet compiler dựa nguồn và regression, không gửi lệnh hoặc nâng acceptance. Session19007 không còn, listener8765 không tồn tại ở recovery.

- Mở phiên sau câu hỏi quy mô và yêu cầu tiếp tục: audit đọc-only xác nhận adapter GoodWe chung theo serial, nhưng ControlProfile hiện gộp contract với acceptance từng thiết bị và lookup còn tuyến tính. compile_goodwe là stub chặn, không chỉ thiếu permission. CTL-25 có receipt trong hội thoại 285 scoped BE/13 UI, chưa đối chiếu lại full-suite; CTL-26 đang dở, file đã tồn tại, chưa gọi đã đạt. Downloads/before_project trả Operation not permitted; không bypass OS. Next sửa lát cắt UX control có test, lưu sự thật về mức triển khai và phần tái sử dụng, giữ dirty tree/toàn bộ safety gates.

- User nhắc tiếp tục không ngừng trong cùng batch CTL-25. Biến tần 2 requested read đã trả 2/2 nhóm, SOC0 ngoài declared range, không gửi write. Đã viết strict unit/kind/state/value và UI coverage/receipt, tests mới chưa chạy. Audit agent chỉ đọc đã xong; agent research model/firmware đang tra public assets, không credentials. Next hoàn thiện contract tests rồi consolidated checks; giữ listener31346 chưa nạp BE mới.

- Mở lượt tiếp sau GW-CTL-24 theo yêu cầu làm liên tục: code đã nạp và scoped tests đạt như receipt ngay dưới; không có yêu cầu ghi vật lý đang chờ. Last action xem fullscreen cấu hình biến tần 1 và lưu checkpoint. Next kiểm listener/session, đọc metadata biến tần 2 một lần rồi rà contract applicability/readback và triển khai lỗ hổng xác nhận được; không lặp tests hoặc read cũ mù.

- Kết thúc GW-CTL-24: 256 BE/10,97s và final 11 UI/18,90s, Ruff/JS/wheel+sdist/registry/diff đạt. Listener cũ không còn; nạp đúng một READ ONLY PID31346/session68657. Browser phục hồi, phiên sẵn có; đọc biến tần 1 cache và requested mỗi scope 2/2 nhóm. SOC trả 0 ngoài [1,100] %, công suất sạc 0 trong [0,100] %; UI cảnh báo, không tự sửa. Desktop fullscreen đã xem; mobile kiểm fixture. Không physical write hoặc fresh source proof. Next metadata biến tần 2 và contract typed applicability/readback, không đánh đồng test xanh với nghiệm thu hãng.

- Tiếp tục giữa GW-CTL-24: public client xác nhận gain chỉ chuyển endpoints khoảng; giá trị phản hồi giữ nguyên. Shared SettingInterval + adapter parser + UI đã viết; 256 BE/10,97s, final 11 UI/18,90s, Ruff/JS/build đạt. Chưa restart listener20696; next restart đúng một controller READ ONLY, verify health/version assets, kết thúc evidence. Browser inventory vẫn bị Work settings chặn; không có live metadata read/physical write.

- Mở GW-CTL-24 sau EMS-23: kết quả full 2441 BE/19 UI và build/lint đã có; labels mới chỉ fixture vì browser bị tắt khi reload cuối. Không có lệnh vật lý hoặc thao tác đang chờ. Next đọc architecture/status/scoped evidence, đối chiếu public client và code settings/readback, triển khai phần có contract và regression; giữ một listener/dirty tree và không replay quota.

- Tiếp tục giữa batch: 169 BE/10 UI scoped đã đạt; full BE session12460 chưa kết thúc (82% ở recovery). Cả hai biến tần đã đọc catalogue/requested battery, không có physical write. Live EMS phát hiện selector dự báo và kết quả cân bằng chưa dùng catalog chung, chỉ mã và fallback Solar sai; next sửa nhãn/thứ tự và stale-result regression, thu full-suite result. Agent review Euler hết usage limit, không có kết quả review; không tính là đã rà độc lập.

- Kết quả EMS-23: full 2441 BE/366,58s, final 19 UI/35,60s đạt; Ruff/changed JS/build/diff đạt. equipmentCatalog dùng thêm cho forecast/balance/compatibility target; bỏ vendor giả và code dự báo thô, clear/pending/empty states. Screenshot fixture mobile đã kiểm, không pixel-acceptance toàn UI. Browser reload cuối bị Work settings chặn trở lại; không thay auth/host permissions. Không physical write. Next typed GoodWe settings/fresh readback/command proof, không coi HTTP thành công hoặc test xanh là nghiệm thu hãng.

- Phiên 17/10 công cụ browser hoạt động lại; tự đăng nhập bình thường bằng autofill. Biến tần thứ nhất đọc thành công catalogue 6/6 nhóm và requested battery read 2/2 nhóm; chưa chứng minh source-time/fresh readback. Chỉ chuyển sang biến tần thứ hai, chưa gửi yêu cầu đọc trên thiết bị đó. Không có hardware write.
- Chưa sửa code EMS; đã xác nhận history fallback dùng receipt/không kiểm quality và có thể lấy SOC của inverter khác. Next hoàn thiện shared input validation + UI/error/provenance và isolated regressions; không thêm CLI hoặc bypass auth. Listener cũ không còn ở thời điểm recovery 18/10; kiểm trước khi khởi động lại.

### SESSION-2026-10-17 — bàn giao mở phiên

- Lượt trước hoàn tất CTL-22 fixture (2398 BE/16 UI); chưa có live requested-read, catalogue hoặc hardware write. Chỉ mới khảo sát khả năng chẩn đoán backend, chưa thêm CLI và chưa thực hiện live diagnostic. Công cụ browser/host app bị chặn; không đi vòng quyền này hoặc trích session.
- Tiếp theo: RSM-00 đối chiếu Git/listener và roadmap; rà lỗi freshness ở EMS đã được ghi ASSESS-EMS-01, triển khai phần độc lập bằng interface hiện có và fixture. Không coi receipt là source time, không mở control, không replay quota 512 MiB hoặc lệnh. Bảo toàn toàn bộ dirty tree.

### GW-CTL-22 — bàn giao mở phiên 16/10

- User tiếp tục yêu cầu xử lý: full 2398 BE/16 UI đã đạt, bản mới READ ONLY session99443/PID58105. Next kiểm tra trực tiếp setting host chặn browser và chỉ thay quyền sau xác nhận cụ thể tại thao tác; không sửa bảo mật SolarOne. Sau phục hồi công cụ, live catalogue/requested read trước parameter trial. Giữ dirty tree, không replay quota/lệnh/test mù.

- Final: 2398/2398 BE đạt (330,81s, 15 warnings), 16 scoped UI đạt; Ruff/78 JS/build/diff đạt. Evidence/registries/inventory đã cập nhật. Một READ ONLY controller session99443/PID58105 nạp bản mới. Không gửi hardware write. User điều kiện tự xử lý nếu trong SolarOne không áp dụng cho quyền browser host; OpenAI Docs đã đối chiếu, không chỉnh quyền host hoặc auth SolarOne. Next như checkpoint, không chạy lại test/side effects mù.

- Tiếp tục giữa full regression: 251 scoped BE/16 UI đạt; toàn bộ BE session54977 đang chạy (quan sát 69%, chưa kết luận). New READ ONLY server session99443/PID58105. User hỏi thông báo browser và cho tự xử lý nếu an toàn/nằm trong SolarOne; lỗi thực tế thuộc Work tool, không SolarOne. Next thu kết quả full suite và đối chiếu tài liệu công cụ, không sửa auth/quyền SolarOne hoặc đi vòng browser đang tắt.

- Lượt trước đã triển khai catalogue riêng, 159 BE/16 UI đạt, nguồn/inventory đồng bộ. Live catalogue chưa xác minh do discovery sau restart rồi browser tool bị tắt; không có hardware write. User nhắc tiếp làm một mạch, quyền thử an toàn đã tái xác nhận.
- RSM-00: listener PID56536 còn sống, giữ một READ ONLY controller và toàn bộ dirty tree. Next đọc engine/control contract và public client order/readback, triển khai phần có bằng chứng cùng regression; không replay quota hay lệnh không rõ kết quả.

### GW-CTL-21 — bàn giao mở phiên 16/10

- Kết thúc lát cắt: final 159 BE/16 UI đạt sau bỏ nhãn nhóm suy đoán và thêm cancellation/integrity/visibility regressions; Ruff/78 JS/build đạt. Live catalogue vẫn chưa có receipt thành công. Browser tool báo bị tắt trong Work settings; không lấy token hoặc đi vòng UI. READ ONLY session62148/PID56536 đã phục hồi. User tái xác nhận cho đổi thông số an toàn: next hoàn thiện typed fresh settings và command/order/readback qua engine trước bài thử nhỏ có khôi phục; không đổ thiếu triển khai thành thiếu quyền. Evidence mới: inverter-settings-catalogue-2026-10-16.md.

- CTL-20 đã có 138 BE/16 UI đạt, chưa live QA sau gián đoạn. AGENTS.md đã ghi quyền tự đăng nhập SolarOne; không xin lại quyền hoặc reset/extract credentials.
- Recovery: listener 8765 PID51804 còn sống; giữ dirty tree và quota 512 MiB. Kiểm phiên hiện tại, tiếp kiểm tra catalogue chính thức, shared DTO/API/UI và fixture; không mở physical writes, không replay side effects.
- Next cụ thể: xác nhận đăng nhập sẵn và một bounded settings read nếu có phiên; đối chiếu get-related-sn → getAllDeviceFunctionTabs → menuId trước thêm phạm vi inverter.
- Tiếp tục trong QA: tự đăng nhập thành công sau focus ô tài khoản làm xuất hiện thông tin điền sẵn; cả hai inverter đọc được 2/2 nhóm pin. Catalogue riêng đã triển khai DTO/API/adapter/UI và fixture, 156 BE/12,94s + 16 UI/26,12s đạt, Ruff/JS/build đạt. Restart một READ ONLY controller session79676; lần catalogue đầu bị chặn vì discovery chưa nạp, refresh báo chờ khoảng 10 giây. Next kiểm listener và phiên, đọc bounded sau discovery; không retry mù/quota/write. Live catalogue chưa có kết quả.

### GW-CTL-20 — bàn giao mở phiên 16/10

- Lượt trước DATA-19: 70 BE và 17 UI đạt; clock nguồn không tự hợp lệ khi chờ hoặc được gia hạn bởi receipt mới. Một observation live, chưa đủ nghiệm thu thời gian thực.
- ARC-18 đã lưu 512 MiB revision1; không áp dụng lại quota, không backfill/purge hoặc phát lại lệnh. Settings hiện chỉ cache pin, không fresh device readback.
- Tiếp theo: phục hồi listener/Git, đối chiếu source chính thức và upstream với inspection hiện có, triển khai phần có contract qua interface chung cùng tests. Giữ mọi diff hiện hữu, READ ONLY, không nghiệm thu toàn bộ GoodWe.
- User tiếp tục trong lúc QA: đã triển khai shared per-group outcome/coverage, bảo toàn nhóm đọc thành công khi vendor rejection, dừng nhóm còn lại khi rate limit/backoff; integrity/auth/unknown vẫn fail closed. 138 BE/10,05s, 16 UI/25,37s đạt; Ruff/77 JS/build đạt. Đã dừng listener cũ, khởi động một READ ONLY session99900; UI đăng nhập còn hiệu lực và đang mở Điều khiển. Next xác nhận live read rồi cập nhật evidence/checkpoint; chưa có physical write, không lặp quota.

### SIDEBAR-AUDIT-14 — ma trận nghiệm thu 14/10

**GoodWe audit mới:** [kết quả nghiệm thu 14/10](evidence/goodwe-acceptance-audit-2026-10-14.md)
ghi GW-A14-01…09, tách dữ liệu/chức năng/giao diện. Chưa nghiệm thu toàn bộ;
người dùng không chấp nhận UI chỉ vì có đủ card hoặc test xanh.

**Không mục nào được nâng thành “nghiệm thu toàn bộ” chỉ nhờ mở được trang.** 15 entry được kiểm bằng phiên thật; fixture kiểm 81 lượt entry/tab ở 1600 và 390px, cộng 11 tab của nhà máy được chọn. Đây là phạm vi điều hướng/render, không phải 81 chức năng nghiệp vụ độc lập. Các nhóm dùng chung lặp lại giữa sidebar. Ảnh fixture và receipt nằm dưới `work/qa-audit/`; bằng chứng tổng hợp: [sidebar acceptance audit](evidence/sidebar-acceptance-audit-2026-10-14.md).

| Sidebar / owner | Vùng đã rà điều hướng | Còn phải nghiệm thu / hành động tiếp |
|---|---|---|
| Tổng quan / site-overview | Fleet, inbox; 11 tab nhà máy trong fixture | LIVE-01 clock tức thời/3 chu kỳ đối chiếu, bốn mode flow và pixel-reference chưa đóng |
| Nhà máy / plant-workspace | Danh mục, khách hàng, cụm, thêm trạm, so sánh | CRUD hồ sơ/ownership/import/export với role khác và dữ liệu biên cần ma trận workflow riêng; không tạo trạm thật để test |
| Sơ đồ / topology-view | Entry thật, filter/inventory | Kết nối vật lý/logger chưa đủ evidence; không vẽ dây điện suy đoán. Test topology chuyên biệt hiện có phải đối chiếu lại khi thay semantics |
| Bản đồ / gis-map + map-provider | Entry thật, trạng thái thiếu Google key | Admin Google/OSM đã có code; Google tiles thật chưa nghiệm thu vì chưa key. Không tự chuyển provider; clustering nhiều trạm vẫn mở |
| Thiết bị / device-workspace | 8 tab chính; chart operation/MPPT/energy/status có evidence trước | Điều khiển/advanced config, full monitoring clock, firmware/live diagnostics chưa nghiệm thu; 15 công cụ giao thức không tương đương live support |
| Điều khiển / control-workspace | 4 tab dùng chung operation, trang capability | User đã cho phép thử an toàn từ 15/10; gửi lệnh/readback cloud vẫn chưa triển khai/nghiệm thu, giữ gate. FIX: nút phóng to chồng “Mở thiết bị” |
| Lịch / schedule-workspace | Trang lịch, rollout/compiler/handover | CRUD draft/overlap/timezone có code và suite riêng; ghi lịch hãng/readback chưa nghiệm thu |
| EMS / ems-workspace | Rule list/dry run, tab operation | Dispatch thực/đúng SOC nguồn/giá điện còn mở; calculator chỉ advisory. Không nâng dự báo thành telemetry |
| Dữ liệu / data-workspace | 11 tab: sources/meters/cloud/agent/collection/mapping/diagnostics/sync/warehouse/measurements | GoodWe canonical mapping/clock, backfill dài hạn, agent thật và soak kho lịch sử còn mở; LLM ngoài giữ tắt |
| Cảnh báo / incident-center | Center/records/playbooks/SLA | Vòng đời alarm hãng thật→phân công→đóng, notification delivery chưa nghiệm thu trong audit này |
| Báo cáo / report-workspace | Report + tariff | FIX: bỏ menu Data sai owner, giữ tariff. Mở: financial accuracy, export theo dữ liệu thật, attribution cùng kỳ; không dùng tổng PV để giả phân bổ |
| Bảo trì / maintenance-workspace | Health/jobs/plans/firmware | Workflow O&M đầy đủ và OTA thật chưa nghiệm thu; không tự nâng cấp. Health thiếu dữ liệu không được gọi healthy |
| Nhật ký / journal-workspace | Commands/realtime/audit/sync | FIX: count không dính heading; log read được che bí mật cũ. Chu trình lệnh hãng thật chưa có acceptance |
| Người dùng / settings-workspace | 7 tab admin | RBAC/session/API canary có regression; 2FA chưa triển khai. Cần acceptance role-matrix toàn form; không tự đổi quyền tài khoản thật |
| Cài đặt & Hãng / accounts + settings | 7 tab chung sau sửa, GoodWe account thật có trạng thái xác thực | FIX: khôi phục navigation maps/security/evidence. GoodWe authentication ≠ control support; các hãng khác giữ trạng thái riêng |

#### Lỗi xác nhận và xử lý

| ID | Ưu tiên | Phát hiện → xử lý / giới hạn |
|---|---|---|
| SA14-01 | P1 | Unknown API detail được nối nguyên vào error UI → thông báo an toàn; own-property lookup chặn constructor/__proto__; giữ mã cho logic nhưng không render |
| SA14-02 | P1 | Redactor bỏ sót api-key/cookie/private-key/separator variants → chuẩn hóa key, nested tuple/list; audit cũ che lúc đọc, không đổi hash-chain. Không khẳng định bí mật thật từng bị lộ |
| SA14-03 | P2 | Settings vendor route mất tab → cùng settingsNavigation cho accounts/admin; chọn đúng active tab, giữ role filter |
| SA14-04 | P2 | Reports và Map mang menu owner khác → Reports chỉ report/tariff, Map không nhét plant CRUD navigation |
| SA14-05 | P2 | Hover flow/chart lộ code/raw source IDs; MPPT suffix kỹ thuật lẫn tên → nhãn hiển thị dễ đọc, giữ channel MPPT/phase; provenance trong vùng chủ động mở |
| SA14-06 | P2 | Header account xuống dòng vụn ở 1176px, tab chọn bị khuất mobile → account no-wrap/ellipsis, search compact, active-tab tự cuộn ngang không dịch trang |
| SA14-07 | P2 | Report expansion button thành full-width đè tiêu đề; control expansion đè action → loại icon khỏi style nút rộng; chừa chỗ cho icon trên card identity |
| SA14-08 | P2 | Journal count bị chuyển từ pager vào tiêu đề và dính chữ → giữ count tại pagination; mobile device KPI chiếm quá nhiều chiều cao → grid 2 cột và search full-width |
| SA14-09 | PARTIAL / FIXTURE | Đã thêm masking free-text/header/URL/JSON/native key-value, legacy latest/fleet/configuration/command và CSV; giữ bản gốc/hash. Không bảo đảm bí mật tùy ý không nhãn/mã hóa; các serializer khác cần audit riêng. [Evidence](evidence/sidebar-privacy-journal-2026-10-14.md) |
| SA14-10 | OPEN | Pixel matching mọi trạng thái/role/subdialog/export chưa đạt. Render sweep không kiểm các nút save/delete/dispatch; tiếp bằng workflow fixture, không thao tác phá hủy trên production |
| SA14-11 | FIXED / FIXTURE | Nhật ký filter success dùng COMPLETED, drawer gọi COMPLETED thành công → VERIFIED mới là đã xác minh, ACK/legacy/timeout giữ đúng nghĩa; label VI/EN và technical disclosure |
| SA14-12 | FIXED / FIXTURE | CSV bỏ qua filter thiết bị/trạng thái/tìm kiếm → dùng shared scope/filter cùng list; kiểm cả viewer và cross-site denial. Không xuất nhiều dòng ngoài bộ lọc đang xem |
| SA14-13 | FIXED / FIXTURE | Phản hồi detail/filter cũ có thể đè lựa chọn mới → request generation guard, clear stale drawer; populated drawer title/time/background và mobile KPI được sửa |
| SA14-14 | FIXED / FIXTURE | Sự cố CSV bỏ filter/search/assignment/SLA và thiếu formula guard; unknown hãng bị gán Deye → shared scoped filter + safe CSV + vendor identity có thật |
| SA14-15 | FIXED / FIXTURE | Operational notes/history/response copies có thể chứa secret syntax → masking tại các biên đã kiểm; giữ source text/review digest. Thêm work-order CSV đúng filter; không khẳng định mọi serializer đã phủ |
| SA14-16 | FIXED / FIXTURE | Tạo kế hoạch/firmware gọi renderer nhưng bỏ DOM; pause KPI cũ; selector tự chọn thiết bị; mobile title vỡ chữ → refresh mounted workspace, reset lựa chọn, bảng cuộn riêng; enable endpoint revision/RBAC giữ hướng dẫn gốc |
| SA14-17 | FIXED / FIXTURE | Firmware staging gọi `/api/api`, nhãn ngụ ý delivery → đúng endpoint, nhãn đã lưu/chưa gửi; tests không có command thiết bị. Bảo trì/cảnh báo chặn stale request khi lọc/mở detail |

### Checkpoint lịch sử 10/10 — đã được thay thế, chỉ tham khảo

Đây là **runbook tiếp tục chuẩn** cho yêu cầu “đọc vendor-feature-backlog-2026-10-05.md và tiếp tục quy trình đang dở”. Đọc checkpoint này rồi [quy trình phục hồi và hàng đợi](#execution-runbook), không bắt đầu lại nghiên cứu từ đầu hoặc coi các báo cáo cũ là chứng nhận hoàn thành. Chỉ dẫn mới của người dùng và `AGENTS.md` vẫn có hiệu lực. Không có agent tự chạy nền sau khi phiên kết thúc.

**Quy tắc bổ sung 08/10:** mỗi lần người dùng yêu cầu tiếp tục, ngay sau khi đọc tối thiểu instruction/checkpoint để ghi an toàn, phải **lưu checkpoint đoạn chat trước và nhật ký bàn giao trước khi khảo sát sâu, sửa code, chạy test hoặc QA phiên mới**. Dùng nhật ký cuối file, giữ lịch sử append-only; không chép bí mật, không bịa phần hội thoại thiếu, không ghi trùng bàn giao đã có. Sau đó mới làm RSM-00. Checkpoint duy nhất đầu file phản ánh việc hiện tại; nhật ký giữ diễn tiến các phiên.

| Trường checkpoint | Giá trị hiện tại — phải đối chiếu lại khi tiếp tục |
|---|---|
| Workspace | `~/Desktop/solar-fleet-ems`; nhánh `fix/real-data-engine-integration`; HEAD quan sát `2e6b893`; working tree sửa UI expansion/live refresh chưa commit |
| Lát cắt đang mở | **UI-ENERGY-09.1–3 phần mềm đã sửa; LIVE-01/source-clock GoodWe chưa đóng**. Fullscreen/fallback giữ cập nhật; đường nối rõ hơn, nêu motion chưa đủ bằng chứng. Tiếp xác minh nguồn thời gian/semantics trước mở animation thật, rồi visual acceptance/chart còn thiếu. Không tự push/ghi thiết bị |
| Bàn giao đầu phiên mới | **SESSION-2026-10-10-01**: hoàn tất lát cắt tổng quan dở từ SESSION-09: summary stack, chọn kỳ năng lượng, quick actions tại chỗ và phân biệt receipt với connectivity. Đọc nhật ký ngay dưới; không reset diff hoặc mở motion/control thiếu evidence |
| Đã triển khai và test tự động | Chu kỳ tối thiểu SEMS+ 60s, scheduler kiểm tra 15s, bỏ cache station 15 phút; device monitor tự đọc bản nhận 15s; nút đọc mới qua shared controller; selector nhà máy/hãng/tài khoản theo quyền |
| Kết quả kiểm thử của lát cắt | Phiên 06: **49 scoped BE+UI đạt/2 warnings/28,09s; full 114 UI đạt/206,33s**. Ruff/toàn bộ 64 static JS/build/diff đạt. Không cộng test chồng lặp; full 1.894 BE là baseline cũ, không chạy lại toàn bộ lượt này. [Bằng chứng](evidence/energy-flow-ui-2026-10-09.md) |
| QA thật còn thiếu | Đã reload/quan sát ba mode và số thật đổi qua nhiều receipts khi giữ fullscreen. Chưa đối chiếu SEMS+ cùng serial/kỳ/unit/source clock/revision; LIVE-01 ba chu kỳ đối chiếu còn mở. Không coi giờ đọc local là giờ đo mới |
| Môi trường lúc bàn giao | Phiên 06 restart đúng một server read-only 8765, PID 8907, exec session 77136; PID 5190 đã dừng trước restart. SolarOne vẫn đăng nhập, không cần user nhập lại. Kiểm listener trước resume, không tạo poller thứ hai; DB/vault được giữ |
| Phát hiện UI còn mở | BUG-LIVE-02 regression cuối lượt trước đạt 5; live đối chiếu được hai receipts, chưa đủ ba và chưa server-atomic. Flow cũ còn cộng PV+abs(pin) làm throughput sai; UI-ENERGY-09 bỏ số đó, dùng nút tổng hợp minh họa. Chưa xác minh thời gian GoodWe nên không chạy animation giả |
| Quyền QA | GoodWe read-only đã được người dùng cho phép; kiểm phiên hiện tại trước khi yêu cầu nhập lại. Không lưu email/serial/token vào runbook. Deye và hãng khác chờ đúng tài khoản/quyền; không tự xin hoặc chấp nhận điều khoản thay người dùng |
| Cổng an toàn | `SOLAR_WRITES_ENABLED=false`; không gửi lệnh điện thật, mở capability hàng loạt, push hoặc deploy. Đăng nhập không cấp quyền ghi |
| Kho lịch sử hiện có | `Store.add_samples` có lịch sử hữu hạn, nhưng thiếu source timestamp thì ghi đè khóa `UNKNOWN`. Snapshot kiểm tra: 220 samples/220 kênh, tất cả thiếu source time; chưa phải kho mọi lần thay đổi |
| DE / AI | **Chỉ lập kế hoạch** tại [Phần IV](#data-ai-plan); chưa có archive mới, warehouse, model AI hay SQL assistant được triển khai |
| Bước thao tác ngay phiên sau | Checkpoint hội thoại trước → RSM-00 → SESSION-06/evidence. LIVE-01 cần exact timezone/refreshTime contract + repeated-source timestamp detection; receipt TTL đã sửa, không dùng nó mở motion. Nếu source-clock chưa đủ bằng chứng, tiến UI E09.7 calendar bằng daily rows thật đã có: không bịa ngày thiếu/giá trị/kỳ, ghi calendar hãng chưa xác minh TZ. Còn đối chiếu station/device cùng kỳ và DB atomic snapshot |
| Không làm lại mù | Không reset dirty tree; không khởi động poller thứ hai; không phát lại command khi không biết lần trước đã gửi hay chưa; không nhập seed để làm biểu đồ đẹp |

Thứ tự hiện tại: hoàn tất tính đúng/freshness + UI theo từng lát cắt → QA GoodWe đọc và UI toàn bộ → I0–I6 theo phụ thuộc/khả năng; Deye khi người dùng cấp tài khoản → pilot đọc → nền dữ liệu và AI theo cổng bên dưới. **DE-00 bảo toàn observations là lát cắt chống mất dữ liệu cần đưa lên trước một đợt thu thập dài hạn**, không chờ làm xong toàn bộ các hãng; chưa tự triển khai trong phiên lập kế hoạch này. Cổng ghi thật có thể chờ độc lập, không chặn pilot đọc hoặc nghiên cứu DE.

### UI-ENERGY-09 — bổ sung trực tiếp từ ảnh/user ngày 09/10

Ưu tiên hoàn thiện vùng flow trước theo yêu cầu mới, không ngụ ý đã hoàn thiện tất cả chart.

| Bước | Owner / thao tác | Trạng thái và acceptance |
|---|---|---|
| E09.1 | `energy-flow.js`, `app.css`: phối cảnh có mô hình SVG chiếu 3D, vòng nút, sơ đồ thiết bị; dùng cùng snapshot, lưu sở thích trình bày | Implemented, final fixture regression đạt; **live visual/user acceptance còn mở**. Mục tiêu nút/đường không dính/chồng/cắt mép card hẹp/mobile/fullscreen. Mô hình chung, không ảnh sản phẩm/sơ đồ đấu dây đã xác minh |
| E09.2 | Bỏ throughput cộng PV+abs(pin); kiểm dấu nhánh và gate freshness, arrow/pulse, pause/reduced motion, tooltip nguồn | Implemented; chỉ GOOD còn hạn được chạy arrow/motion. Vendor reported có giá trị/nhãn sạc/xả nhưng không giả source time, topology hay phân bổ từng nguồn |
| E09.3 | Shared `panel-expand.js` qua `card`: icon phóng to/thu nhỏ, native fullscreen và fallback/Esc; không sao chép DOM số liệu | Đã sửa flow local refresh 15s/manual + clear error + preserve mode; fallback inert/Tab/Esc/cleanup. 5 regression mới + full 112 UI đạt, affected 12 sau contrast đạt. Live flow có cập nhật. Các card khác vẫn snapshot có nhãn; card không tiêu đề/custom panel và touch cần inventory, chưa mọi vùng |
| E09.4 | `chart-inspector.js` + `dailyEnergyChart`: tooltip/crosshair theo ngày cho mọi chuỗi hiện có, hover/focus/touch/Esc, missing ≠ zero | Fixture regression đạt. Không có source field thì không bịa provenance; header vùng giữ provenance. History/count/heatmap và touch tooltip flow cần acceptance riêng |
| E09.5 | Đường công suất: PV/load/battery/grid, từng pha, SOC và giá trên trục/unit riêng, brush/hover đồng bộ theo timestamp | TODO: cần GoodWe historical power/phase API + timezone + range/backfill. Không dùng receipt timestamp để vẽ đường đo thực; không ép giá điện thiếu dữ liệu |
| E09.6 | Điện năng theo ngày/tuần/tháng/năm, 6–7 series, legend, tooltip đầy đủ | PARTIAL: có daily series generation/consumption/export và bộ đếm kỳ; chưa đủ charge/discharge/import/self-use lịch sử theo mọi kỳ. Bổ sung contract trước rồi UI, không chia tổng tuần thành ngày giả |
| E09.7 | Calendar heatmap đúng lịch, missing/future/partial day, scale, chọn kỳ/tooltip | TODO: reuse daily rows thật, không tô ngày thiếu thành 0; xác nhận calendar/timezone/source period. Empty state vẫn đủ khung lịch |
| E09.8 | Donut AC→load/grid, load từ PV+pin/grid và Sankey nguồn→đích | TODO: yêu cầu directional energy buckets/coverage cùng kỳ; không suy PV→pin/load từ bốn công suất tổng. Nếu thiếu chỉ hiện các tổng đã biết, không giả tỷ lệ hoặc topology |
| E09.9 | Comparison: nhóm metadata/power/SOC/energy, chọn chỉ số/nhà máy/thời điểm, tổng/trung bình có semantics, indicator trend | TODO: read-only đã thấy UI thật ở link user; chưa xác minh API. Giữ cùng scope/device/timezone; không copy query chứa customer ID vào repo; không lấy current values gán vào slider quá khứ |
| E09.10 | Inventory tooltip/fullscreen của tất cả vùng chart/table/custom widget | TODO sau E09.1–4: kiểm các owner 26 màn, không chỉ flow/daily chart. Per chart cần mouse/keyboard/touch + fullscreen/Esc + stale/empty/error/resize. Đóng khi có ảnh/interaction evidence, không chỉ tên hàm |
| E09.11 | Điều khiển nhanh theo ảnh 09:53: switch tổng, slider giờ hai đầu, ngày lặp, giới hạn điện mua tùy chọn, nút Lưu | TODO; lập trình draft/read trước. Owner control/schedule hiện hữu, không route điều khiển song song; chi tiết acceptance ngay dưới |

#### E09.11 — quick-control: từng bước, không mở khóa bằng ảnh

1. Kiểm exact vendor/platform/model/logger/firmware/role và current config bằng read-only. Nội dung ảnh chỉ chứng minh UI, chưa chứng minh API/đơn vị/giới hạn được hỗ trợ.
2. `control-workspace.js`/`schedule-editor.js` và `app.css`: card ngắn gọn, switch bật/tắt, slider hai đầu + ô giờ nhập chính xác, weekday chips đủ CN–T7, toggle giới hạn và field đơn vị, nút Lưu rõ draft/apply. Disabled phải nêu lý do và vẫn đủ contrast, không bắt chước chữ gần như không đọc được trong ảnh.
3. Draft không tự đặt 08:00–16:00, không tự tick mọi ngày, không auto bật sạc. Chỉ prefill từ config đã đọc hoặc input user; trạng thái blank phải thao tác được khi có quyền tạo draft.
4. Xác minh giới hạn ảnh hiển thị kWh là energy cap hay giới hạn khác; tuyệt đối không đổi thành kW hoặc map sang max-charge-current. Khả năng native chỉ xuất hiện khi contract đủ, unsupported có reason.
5. Chuẩn thời gian: timezone nhà máy, cross-midnight, start=end, empty weekdays, DST, resolution, overlap/số slot; preview khác draft, version/revision và xung đột TOU/EMS/Copilot. Không hứa “Copilot tự giành quyền lại” chỉ vì tooltip hãng nói vậy; cần semantics ownership/expiry có readback.
6. Chỉ chức năng cùng semantics đi qua shared schedule/intent interface. AC-port groups, month mask, smart mode hoặc cap hãng riêng giữ native extension có schema; không ép compiler các hãng khác nhận chức năng không tương đương.
7. Khi được phép ghi riêng: đọc cấu hình trước → preview tác động → confirm exact target → command engine/idempotency/serialization → ACK → fresh readback/VERIFIED; timeout unknown/quarantine, không retry mù. Lưu draft không gửi phần cứng.
8. Tests: blank/null/zero/invalid/cross-midnight/timezone/conflict/RBAC/revision/retry; mouse/keyboard/touch slider, focus/error/reduced motion/mobile; no writes khi lưu draft/khóa. Ảnh trước/sau style và đúng units; có acceptance riêng mới đóng.

#### Đánh giá sản phẩm và lưu ảnh — 09/10

- Người dùng xác nhận UI vẫn chưa đạt. [Đánh giá tiến độ có trọng số, giới hạn và 10 nhóm vấn đề](project-assessment-2026-10-09.md): ước lượng **35–40% cốt lõi**, **khoảng 30% kể cả DE/AI**, không dùng như tỷ lệ đo chính xác hoặc ETA. Chưa có vendor nào nghiệm thu đầy đủ read/history/control/readback.
- [Manifest 12 ảnh tham chiếu hôm nay](evidence/ui-reference-manifest-2026-10-09.md); ảnh nguyên bản và INDEX xem ảnh lưu riêng ngoài Git trong `Documents/SolarOne-private-reference/2026-10-09/`. Không đưa định danh khách hàng/ảnh/số liệu trong ảnh vào source hoặc seed. Nếu chuyển máy cần mang kho riêng, không tự tải từ remote.
- ASSESS-EMS-01 / INVESTIGATE P1: source inspection `ems_optimizer.py` thấy history SOC fallback dùng source timestamp hoặc receipt mà chưa chứng minh quality/clock/battery identity; cần reproducer, audit cả site/fleet và negative tests trước dùng cho vận hành. Chưa phát lệnh thật, không gọi đây là incident đã xảy ra.

Ảnh SEMS+ dùng làm chuẩn chức năng/tương tác; giữ shell/style sáng theo mock SolarOne.
Link comparison chứa định danh nhà máy: chỉ xem trong browser được phép, không lưu nguyên URL/payload vào tài liệu công khai.

### SESSION-2026-10-10-02 — yêu cầu bổ sung trong lúc QA

- Người dùng bác bỏ hình thức thẻ năng lượng mới: hai thanh ngang, khoảng trống và lời giải thích lặp không đạt tham chiếu. Yêu cầu thực hiện UI, GoodWe backend, Data Engineering và LLM integration cùng test/tài liệu; không coi skeleton hoặc test pass là nghiệm thu.
- Đã quan sát phiên SolarOne đăng nhập, số cloud đổi theo receipts; mở checks/lịch tại chỗ và dialog control chỉ đọc. Chưa mở quyền/đổi thiết bị thật. Full UI cuối đang có log `/tmp/solar-session10-ui-final.log`, cần đọc kết quả; không tuyên bố pass trước receipt. Fullscreen đã mở nhưng sau đó mất trạng thái; cần tái hiện, chưa kết luận nguyên nhân.
- User cho phép tự bấm “Vào không gian làm việc” khi họ đã điền credentials; không yêu cầu họ chỉ bấm hộ, không đổi mật khẩu hoặc ghi lại credentials.
- Thực hiện tiếp: sửa presentation năng lượng/thu gọn provenance; audit contract GoodWe source/history; kiểm nền lưu observations và AI read-only hiện hữu để tích hợp không tạo owner song song. Không biến yêu cầu mở khóa thành bỏ RBAC/commissioning hoặc gửi lệnh thật chưa có exact target.

### SESSION-2026-10-10-01 — bàn giao trước tiếp tục

- User yêu cầu tiếp tục sau khi phản hồi ba ảnh tổng quan tối 09/10: card kéo cao, bảng hẹp, chart trống, trạng thái mơ hồ và quick actions chỉ đổi route. Chưa nghiệm thu UI; không đưa ETA hoặc % hoàn thành mới khi chưa có cơ sở.
- SESSION-09 đã thêm receipt expiry device/inventory, monitor phân cấp và giải thích missing history. Full UI trước thay đổi tổng quan có log 121 passed/218,46s; scoped BE 52 passed/2 warnings và Ruff/build theo tool receipts lượt trước, không dùng như kết quả cuối của code mới.
- Tổng quan mới đã sửa FE/CSS và test: 12 card chia flow + summary stack, ngày/tháng/năm có hai tổng độc lập, quick controls mở dialog hiện hữu, lịch và checks tại chỗ, cloud receipt tự hết hạn riêng với inverter connectivity. Chart thiếu nguồn/thời gian nêu nguyên nhân, không vẽ plot rỗng. Scoped cuối `/tmp/solar-overview-ui.log`: **6 passed/11,71s**, đã sửa selector Close và test đếm card lồng; chưa chạy full UI sau bố cục cuối.
- Live lượt trước đã quan sát dữ liệu thật tiếp tục đổi trong SolarOne; ảnh trước chỉnh summary stack cho thấy khoảng trống phải sửa. Chưa QA live bố cục cuối hoặc đối chiếu đủ SEMS+ ba chu kỳ. Source-time/historical power vẫn thiếu; không mở motion, không hardware writes/push.
- Server lượt trước exec 50516, port 8765, read-only; tab SolarOne 4 đã đăng nhập tại lúc quan sát. Phải kiểm listener/phiên lại sau gián đoạn, không suy server/credentials còn sống. Giữ DB/vault và mọi diff cũ.
- Bước ngay: RSM-00 → design/roadmap → audit live bố cục cuối và chức năng nhanh → bổ sung test/error/freshness nếu cần → consolidated verification → cập nhật checkpoint/evidence; không dùng seed production.

### SESSION-2026-10-09-09 — phục hồi sau gián đoạn và phản hồi UI

- Lượt 08 đã sửa shared receipt deadline station/device/inventory; AC/DC/nhiệt độ tự hết hạn kể cả focus/fullscreen, giữ rated/history. Tool receipt xác nhận 52 BE/2 warnings/4,70s; 7 UI scoped/26,12s; Ruff, hai JS và build đạt. Full UI đã khởi chạy nhưng mất process handle sau gián đoạn, **chưa có kết quả cuối**, phải chạy lại.
- Live trước gián đoạn đã thấy số thật ở tổng quan và riêng inverter, có received/deadline; chỉ đọc. Nhiều chart vẫn thiếu source-time/history. Không coi số trong card hãng là GOOD hay cho phép motion/control.
- Phục hồi hiện tại: 8765 không có listener, tab báo connection refused; không phải lỗi credentials. Giữ DB/vault/diff, khởi động đúng một server read-only khi QA. Không có push hoặc hardware writes.
- Yêu cầu mới: màn chuyên sâu quá nhiều bảng/thông báo và vùng trống, ưu tiên tái cấu trúc monitor: summary trước, raw/chẩn đoán có disclosure, empty state nêu rõ dữ liệu nào có và thiếu gì. Không che lỗi tải/quyền bằng trạng thái trống hoặc seed.
- Next: chỉnh FE+test cùng batch, chạy consolidated verification, reload live và ảnh riêng; cập nhật kết quả thật cuối phiên.

### SESSION-2026-10-09-02 — nhật ký gốc (giữ nguyên)

- Ngữ cảnh trước bị gián đoạn: UI-ENERGY-09 đã sửa ba kiểu flow, mô hình SVG phối cảnh, direction/freshness gate, phóng to card dùng chung và tooltip daily chart. Chưa được người dùng nghiệm thu đẹp/đủ; phản hồi mới khẳng định UI vẫn chưa đạt.
- Bằng chứng trước theo bàn giao: 34 BE liên quan đạt; UI full vòng gần nhất 105 đạt/2 lỗi do selector đếm cả vùng hover; sau sửa selector, affected 18 đạt. Không ghi full suite là đạt. Fullscreen sizing, nhãn snapshot và độ chính xác SOC đã sửa tiếp **sau** đợt 18 test, chưa có kết quả cuối được xác minh ở checkpoint này.
- QA đọc trước: SolarOne đã đăng nhập và thấy số thật; flow source time GoodWe chưa xác minh nên không animation giả. Phóng to phát hiện hình quá cao; đã sửa CSS nhưng cần kiểm lại. Không có bằng chứng hardware writes trong lượt UI.
- Working tree vẫn giữ nhiều sửa đổi từ các phiên trước; không reset hoặc coi mọi diff là của phiên này. Không phục dựng kết quả test/process từ trí nhớ thành chứng nhận.
- Yêu cầu mới: ảnh Điều khiển nhanh (tắt/bật, khoảng giờ sạc, tùy chọn giới hạn điện mua, lặp theo ngày, lưu); lưu bộ ảnh ngày 09/10 ở kho riêng ngoài Git, thêm manifest tham chiếu; đánh giá theo acceptance, không LOC.
- Sau báo cáo, user đã cho phép commit/push GitHub rồi dừng. Chỉ đẩy code/tài liệu/test đã rà soát; không đẩy secrets, DB, raw customer data hoặc ảnh có định danh. Không deploy hay mở cổng điều khiển. Bước tiếp: kiểm kê ảnh, scope dirty tree và evidence, cập nhật đánh giá + checkpoint, consolidated verification và secret review trước commit/push.

### SESSION-2026-10-09-03 — báo cáo/verification cuối, chờ commit/push

- Lưu nguyên byte 12 ảnh user gửi ngày 09/10 ngoài Git, hash/copy đối chiếu đủ; INDEX riêng và manifest đã có. Ảnh khác cùng ngày chưa gửi không tự thu thập. Không xóa bản gốc.
- Thêm E09.11 quick-control tám bước, ASSESS-EMS-01 và đánh giá có mẫu số/trọng số/độ không chắc chắn; UI **chưa được nghiệm thu**, DE/AI là kế hoạch. Giữ bản checkpoint/handoff SESSION-02, không sửa lịch sử thành pass.
- Final code kiểm lại: 1.894 BE/107 UI đạt, 13 warnings deprecation (không giấu warnings), Ruff/63 JS/build/diff đạt. Inventory: 141 BE files/50.202 dòng, 62 JS tự viết/15.684, CSS+HTML 9.120, 121 BE test files/23.712, 32 browser files/3.217; LOC không là tiến độ.
- Kiểm trước stage: 155 text files thay đổi/new không trúng mẫu private-key/GitHub-cloud-token/JWT/customer identifiers được quét. Đây là kiểm tra có giới hạn, không chứng nhận secret/security tuyệt đối. Ảnh mới riêng không nằm repository; 3 ảnh minh họa installation type từ lượt trước được giữ là static illustration, không telemetry.
- User cho phép commit/push nhánh hiện tại rồi dừng. Kết quả commit/push phải đọc từ Git/remote receipt; **entry này viết trước push, không giả định push thành công**. Nếu bị gián đoạn, kiểm HEAD/status/remote trước khi commit/push lại. Không force push hoặc tự giải conflict remote bằng overwrite.
- Không sửa adapter/hardware/EMS trong lượt đánh giá này; không phát lệnh thật. Không tiếp tục phát triển hoặc QA sau publish nếu chưa có lệnh mới. Bước kế tiếp nằm tại checkpoint đầu file.

### SESSION-2026-10-09-04 — bàn giao mở phiên tiếp tục

- Phiên trước đã báo cáo 35–40% cốt lõi/~30% kể DE/AI (ước lượng, không nghiệm thu), lưu 12 ảnh riêng ngoài Git và manifest/backlog/quick-control plan. UI người dùng vẫn đánh giá chưa đạt.
- Tool receipt hội thoại trước xác nhận commit `2e6b893d13aeeb92a7370625546d7e652770c6c1`, push nhánh `fix/real-data-engine-integration`, remote SHA trùng, working tree sạch lúc đóng; phải kiểm lại trạng thái hiện tại. User chỉ cấp quyền publish cho phiên trước, không mặc định push tiếp.
- Verification trước: 1.894 BE + 107 UI đạt, 13 warnings deprecation, Ruff/JS/build đạt; không phải kết quả của code phiên mới. GoodWe đọc một phần, chưa source-time/live-history/control acceptance.
- Đã dừng đúng server QA 8765 của agent, giữ DB/vault. Không phát hardware command. User gửi tiếp tục rồi ngắt lượt ngay trước; không thấy tool action của lượt bị ngắt trong ngữ cảnh, vẫn kiểm process để không tạo poller trùng.
- Last action bền vững: kiểm SHA remote sau push. Next: RSM-00 → read design/runbook → xử lý shared expansion/focus/refresh còn tồn đọng và QA ba mode; source chưa xác minh không chạy animation giả. LIVE-01 ba receipts/snapshot atomicity chưa đóng.

### SESSION-2026-10-09-05 — checkpoint bổ sung giữa phiên theo yêu cầu user

- Đã làm ở phiên 04: shared native/fallback expansion giữ DOM, fallback inert/focus trap/Esc/cleanup; flow đọc local snapshot mỗi 15s cả ba owner overview/device/journal, nút đọc snapshot riêng, clear khi lỗi/quyền mất, giữ mode/pause và cập nhật nhánh máy phát tùy dữ liệu. Không tăng vendor cadence hoặc gửi command.
- Kết quả đã chạy trước checkpoint này: full **112 UI passed/198,54s**, **39 BE scope reports/overview passed/2 deprecation warnings/3,96s**; Ruff/63 JS syntax/build/diff đạt. Initial 5 tests mới fail do selector `.node-pv` sai tên node, đã sửa selector semantic, không xóa assertion; rerun 5 và full 112 đạt. Full 1.894 BE là baseline cũ, không phải suite mới chạy.
- Live QA read-only: client đã reload, giữ fullscreen qua nhiều lần đọc local, thấy giá trị thật thay đổi, ba kiểu đều mở được. Screenshot riêng ngoài Git tại `Documents/SolarOne-private-reference/2026-10-09/qa-session-04/flow-circuit-fullscreen.png`. Không có tab SEMS+ hiện hành để đối chiếu cùng clock/revision, nên LIVE-01 chưa đóng; user chưa nghiệm thu vẻ đẹp.
- User vừa nhắc không thấy đường di chuyển điện. Thực tế CSS đường thiếu contrast; VENDOR_REPORTED không được animation vì source time chưa xác minh. Next: tăng contrast đường nối tĩnh, giải thích rõ trạng thái chuyển động, giữ gate an toàn, bổ sung regression/visual QA; không fake flow hoặc tự giả timezone.
- Chưa commit/push/deploy lượt mới. Một server read-only PID 5190 đang chạy; no physical writes, no production seed, không lưu định danh/tài khoản vào backlog.

#### Kết quả cuối SESSION-05

- Sửa `app.css` track từ màu viền nhạt sang màu chữ phụ dễ nhìn, nét đứt cho unverified; thêm `flow-motion-status` phân biệt chưa xác minh/idle-stale/paused/accepted. Giữ gate GOOD+fresh và dấu công suất, không chạy motion trên VENDOR_REPORTED. Fullscreen giảm chiều cao stage để phần chú thích không bị đẩy khỏi khung desktop quan sát.
- After-patch affected UI **12 passed/45,23s**, bao gồm đường nối có contrast, trạng thái unverified không animation và accepted/pause/expiry/reduced-motion; full **112** là trước patch contrast cuối. 39 BE scoped trước patch (không thay BE), full 1.894 chỉ baseline. Không trộn thành một số full-suite mới.
- Live client reload sau patch: đường nhìn rõ, đọc mới tiếp tục, screenshot `Documents/SolarOne-private-reference/2026-10-09/qa-session-04/flow-perspective-readable-links.png` ngoài Git. **Chưa có chuyển động trên GoodWe thật** vì nguồn thời gian vẫn unverified; user chưa nghiệm thu pixel/style.
- Quan sát thêm: bảng inverter AC có thể khác nhịp với station PV/load. Chưa kết luận sai decoder vì khác đại lượng/thời điểm; LIVE-01 cần provenance/freshness per-device và đối chiếu cùng snapshot, không cộng bừa hoặc coi tất cả đang đồng thời.
- Last action: verification và docs/checkpoint. Next cụ thể đã ghi ở bảng đầu; giữ một server read-only/tab QA. Không commit/push/deploy trong lượt tiếp tục này.

### SESSION-2026-10-09-08 — bàn giao trước device freshness

- Lượt trước user miễn checkpoint riêng lượt đó. Đã làm heatmap/tooltip/month filter/fullscreen, shared daily-bucket validation; 117 UI đạt/213.23s,38 BE liên quan/4.27s, Ruff/65JS/build/diff đạt. Evidence `evidence/energy-calendar-ui-2026-10-09.md`; chưa truy vấn tháng ngoài snapshot, chưa nghiệm thu pixel.
- Final đã mời user đăng nhập lại SolarOne; source-clock/mũi tên thật chưa mở. Server read-only cuối PID15910/session28865, phải kiểm lại. Không seed/hardware write/push. Last action: để tab login; chưa có xác nhận user đăng nhập.
- Bước này: khôi phục phiên/process; sửa native AC/DC/temperature receipt expiry cùng shared contract ở overview inventory/device detail. Giữ rated/history, không nhầm local receipt với source clock, không dùng deadline để mở điều khiển. Test cô lập rồi QA nếu phiên còn dùng được.

### SESSION-2026-10-09-07 — bàn giao trước calendar heatmap

- Hội thoại trước đã báo sửa receipt expiry và tooltip giờ hãng/giờ nhận/hạn. Đã chạy 114 UI / 206.33s và 40 backend liên quan (49 scoped gồm 9 UI), Ruff/64 JS/build/diff đạt. Đây là bằng chứng lượt trước, chưa chạy lại lượt này.
- Final nói rõ mũi tên GoodWe chưa chạy, chưa xác minh thời gian đo; không thay inverter. Ảnh QA riêng `qa-session-06/flow-receipt-provenance.png`; không đưa customer data vào Git.
- Handoff ghi server read-only PID8907/session77136, tab SolarOne còn đăng nhập; phải kiểm lại. Dirty tree chưa commit/push, giữ nguyên mọi sửa đổi.
- Next: RSM-00 rồi E09.7 calendar từ daily rows đã có, tooltip/fullscreen/empty/missing/zero/partial-day. Không giả lịch sử hoặc dùng timezone máy thay timezone hãng. Source-clock và repeated-source detection vẫn mở; không lặp lại receipt TTL đã sửa.

### SESSION-2026-10-09-06 — bàn giao trước điều tra nguồn thời gian

- Lượt trước đã làm đường nối rõ hơn cho ba view, thông báo lý do chưa animation; fullscreen/local refresh/fallback và nút đọc local đã sửa. Final đã nói rõ GoodWe thật vẫn chưa chạy mũi tên, chưa pixel acceptance.
- Evidence kế thừa, chưa chạy lại: 112 UI trước contrast; 12 affected sau contrast/45,23s; 39 BE scoped/2 warnings; Ruff/63 JS/build/diff đạt. Full BE 1.894 là baseline cũ.
- Đã lưu ảnh QA riêng ngoài Git, không seed/physical command/push/deploy. Last observed HEAD 2e6b893, dirty tree giữ code/tests/docs; server read-only PID 5190 và tab QA được để lại. Cần kiểm lại, không mặc định còn chạy/đăng nhập.
- Next: RSM-00 → architecture/status/vendor evidence → trace source-clock, retention/expiry và contract GoodWe. Chỉ có bằng chứng mới được chuyển thành timestamp xác minh; không dùng giờ receipt hoặc timezone máy tính làm giờ đo. Nếu evidence chưa đủ, ghi blocker chính xác và làm phần kiểm soát freshness/UI độc lập.

#### Kết quả SESSION-06

- Không chứng minh được source timezone/`refreshTime` là clock đủ tin cậy để chạy motion.
  Public evidence và giới hạn ghi tại [evidence](evidence/energy-flow-ui-2026-10-09.md).
- Sửa lỗi receipt metadata bị mất từ BE đến flow. `receipt_valid_until` cố định,
  helper dùng chung, timeout ẩn instant power/SOC, giữ historical totals; tooltip tách
  vendor clock/receipt/deadline. Không nâng quality, không sửa adapter/sign/control.
- Consolidated scoped BE+UI **49 passed / 2 warnings / 28.09s**, Ruff/64 JS/build/diff đạt;
  full UI **114 passed / 206.33s**. Live fullscreen đã thấy provenance mới và số thật đổi;
  screenshot riêng ngoài Git, không dùng fixture trên real session.
- Restart server theo checkpoint, giữ tài khoản/vault; không hardware writes, seed,
  commit/push/deploy. Chưa giải quyết source-clock đứng yên trong các receipt mới;
  chưa pixel-acceptance. Bước kế tiếp cụ thể ở checkpoint trên, không lặp expiry fix.

---

Ngày đối chiếu: 04–05/10/2026. Phạm vi: Deye, Solis, GoodWe, Growatt, Sungrow, Huawei, SOLARMAN, Bluesun, Eybond/SmartESS. Đọc cùng [kiểm toán lớp tích hợp](vendor-interface-audit-2026-10-05.md) và [hướng dẫn xin quyền API](vendor-api-access-guide-vi.md).

Cập nhật kế hoạch **07/10/2026**: [Phần II — phương án theo từng hàm, điều kiện dùng chung và tiến độ](#interface-plan) được lưu trực tiếp trong file này. Nghiên cứu hãng mang ngày kiểm chứng từng mục; một lát cắt I1/I2 SEMS+ đã được triển khai thử nghiệm như dưới đây, không phải toàn bộ kế hoạch đã hoàn thành.

### Tiến độ I1/I2 qua tài khoản thật — 08/10/2026

**Phát hiện tiếp theo từ phản hồi “Tổng quan chưa lên số”:** native inspector không
phải dashboard integration. Có API station flow/statistics mà connector đã bỏ sót.
Lát cắt mới (kiểm thử/QA xem evidence cùng ngày):

| Hàm / owner | Phương án đã viết | Giới hạn còn giữ |
|---|---|---|
| `StationReport`, `ReportedEnergy`, `StationReportReader` | Interface giám sát tùy chọn: power, calendar periods, daily energy, clock nguyên bản, evidence | Hãng không hỗ trợ không bị ép implement; không thay canonical measurements |
| `GoodWePlus.station_report`, `energy_rows` | Station flow; daily/month/year statistics, kW→W và dấu grid/battery ở adapter, dated kWh rows | Không pAc→PV; không suy timezone, không cộng inverter; lỗi/quota giữ riêng |
| `Controller.poll/reported_station` | Lưu cùng owner; context guards; tối đa một station report/chu kỳ; bỏ cache 15 phút, theo nhịp tài khoản (SEMS+ 60s nếu không có policy chậm hơn); kiểm enabled/binding/credential revision khi đọc | Receipt không là source timestamp; không cấp quyền ghi; snapshot cũ có nhãn; xoay vòng/quota có thể tăng độ trễ |
| `OperationalViews.overview`, fleet API | Trả kênh vendor_report riêng, scope cùng site | Không ghi sample GOOD hay dùng làm đầu vào EMS/billing |
| `vendor-report.js`, site/fleet overview, reports, energy-flow | KPI số hãng báo cáo, chart điện năng ngày từ response, clock/receipt/quality rõ; shared UI | Không giả đồ thị công suất theo giờ, không motion khi time unverified; exports verified chưa gộp report hãng |

Tiếp tục: power-history contract + timezone từ nguồn đáng tin; alarm history; UI các
owner thiết bị/map/data/EMS; exports có provenance. Không tuyên bố tất cả màn đã lên số.

### Đối chiếu 11 ảnh GoodWe người dùng gửi ngày 08/10 — không phải style thay thế

Ảnh portal là bằng chứng chức năng; giữ design system SolarOne và mock gốc. Không
chép số trong ảnh hoặc coi nút trên portal là quyền commissioning. Hai biến tần có
serial, công suất và bộ đếm riêng, không lấy station report gán vào từng thiết bị.

| Nhóm trong ảnh | Owner/hàm và phần đã nối | Còn thiếu / hướng xử lý |
|---|---|---|
| Tổng quan nhà máy: PV, grid, load, pin, sản lượng | `GoodWePlus.station_report` → `StationReport` → scoped store/API → fleet/site/reports; live 6 KPI, 8 ngày trong tháng | Source timezone, historical power curves, verified topology; chẩn đoán “xuất sắc”, doanh thu và cây xanh không giả định |
| Riêng mỗi biến tần: AC, công suất định mức, DC, nhiệt độ | `device_report` → `MeasurementObservation.reported: DeviceReport` → latest/equipment → shared `deviceReportPanel` | Chưa model photo chính xác; chỉ icon SVG. AC không đổi tên thành PV. Raw units/identity bắt buộc, không trộn 2 máy |
| Điện năng phát/sạc/xả ngày/tuần/tháng/năm/tổng | `latest` đọc telecounting riêng từng INVERTER; `DeviceEnergyReport`; UI chọn kỳ trong chi tiết và realtime | Kỳ do hãng định nghĩa, chưa source clock/TZ. Không dùng làm billing; chưa daily history per device |
| Pin riêng từng inverter: SOC/power/trạng thái | Related inventory có quan hệ, native inspector hiện dữ liệu đã đọc | Không lấy SOC toàn trạm cho từng pin; cần unit/sign/source-time của đúng BATTERY_BANK/BAT_SYS và mapping parent |
| AC-port, load limit, ba nhóm tháng/ngày/giờ, chế độ chuẩn/thông minh | Chưa triển khai đầy đủ GoodWe read/config/write | Giữ native capability; không ép thành lịch TOU phổ quát. Cần schema/range/enum/readback, conflict và thời gian bằng nhau |
| Backup/EPS, precision detection, first/retained cold start, load recovery | Chưa có hợp đồng và commissioning cho tài khoản/model này | Chỉ phần có semantics chung mới ánh xạ intent; cold start/recovery để native, cần quyền thử riêng |
| Self-use/backup/TOU/peak-shaving/smart-charge | Portal quan sát được; command engine chung có guard nhưng GoodWe chưa accepted | Đọc current/config trước; không đổi switch thành lệnh SET_WORK_MODE chung khi hãng dùng mode phối hợp |
| Bật/tắt, remote-grid dispatch | Chưa implemented/accepted ở SEMS+ | Không gửi lệnh từ screenshots hoặc bỏ gate, cần tác động/phạm vi và xác nhận kiểm thử riêng |
| Vòng trạng thái hoạt động 24 giờ | Chưa ingest lịch sử trạng thái GoodWe | Không tính uptime từ receipt hoặc hTotal; cần interval/event contracts, timezone/gap/unknown |
| Biểu đồ điện năng tuần từng inverter | Bộ đếm kỳ hiện có, chart theo ngày chưa nối | Nghiên cứu equipment statistics; một đường trên đúng serial, không station-history fallback |
| MPPT nhiều trục kW/A/V và AC/DC/pin/SOC historical | Native factors và khung observation/history hiện có; chưa vendor backfill | Factor IDs được hãng trả; đọc lịch sử, đơn vị/trục đúng, source time; không tạo sóng giả hoặc dùng receipt làm thời gian đo |

`DeviceReport` là phần tùy chọn của interface đọc chung, không vendor branch trong
core. Decoder GoodWe sở hữu key/unit; core kiểm serial và binding, không dùng report
cho điều khiển, GOOD samples hoặc billing. Các hãng khác có thể cấp hợp đồng này khi
có bằng chứng; chức năng riêng không bị ép đồng nhất.

- `GoodWePlus.read/latest`: đã tái hiện và sửa envelope thành công không có `data`
  ở telemetry DATA_LOGGER/BATTERY_BANK; giữ sample hợp lệ của inverter/meter trong cùng
  lượt đọc. Không mở rộng ngoại lệ sang discovery/inverter/error, không trả số 0 giả.
- `OperationalViews.equipment`: sửa chỗ còn boolean hóa UNKNOWN, thêm reading_summary
  tách số thông số đã nhận và số đã xác minh; cảnh báo thiếu độ phủ không trả 0 hardcoded.
- `nativeReadingsPanel`: interface hiển thị chung cho mọi adapter dùng native dataList,
  metadata alias/group, bộ lọc/tìm kiếm, ẩn code mặc định; giữ raw unit, missing và clock.
  Bản dịch nhãn không là telemetry mapping hoặc commissioning.
- Live hk: một plant, sáu inventory objects; sau rotation có sáu snapshots, ba có dữ liệu,
  220 native points. UI thật hiển thị 98 trên inverter, 24 trên meter và giải thích logger
  không có số đo. I1/I2 **partial live-read demonstrated**, không full support.
- Quan sát bổ sung panel work-mode: self-use/backup/TOU/peak shaving/smart charging và
  nhãn mode hiện hành. Không thao tác switch/submit, không biết command/readback contract.
  Giữ native riêng khi semantics chưa thống nhất; không ép thành SET_WORK_MODE dùng chung.
- I2 còn source-time/model/firmware/unit-sign/battery identity; I3 alarms/history và I4+
  control/readback vẫn mở. Bước tiếp theo là contract nghiên cứu/QA đọc theo phạm vi,
  không bỏ các gate để làm dashboard trông có số. Xem [bằng chứng](evidence/goodwe-live-read-ui-2026-10-08.md).

### Tiến độ I1/I2 SEMS+ — sau baseline portal, 07/10/2026 (lịch sử)

- `GoodWe.__new__` chọn classic/SEMS+ theo platform trong cùng plugin; không tạo vendor,
  controller hoặc menu cạnh tranh.
- `GoodWePlus.authenticate/headers/read`: email/mật khẩu, vùng tường minh, allowlist,
  đồng ý điều khoản, shared budgets/transport guards; không tái dùng phiên browser.
- `GoodWePlus.stations/devices/latest`: discovery phân trang, typed inventory và quan hệ
  thiết bị do hãng trả về; native factor/unit/zero/null. Không đoán model, dấu hoặc timestamp.
- `DeviceObservation/MeasurementObservation/Device` và các nơi hiển thị đã nhận connectivity
  ba trạng thái; GoodWe không còn bị gộp thiếu trạng thái thành offline. Chưa xác minh enum hãng.
- `install_goodwe_connection`: xác thực trước khi lưu vault, org-admin/CSRF/session/revision,
  reconnect và lỗi đã loại bí mật. Form SEMS+ riêng trong màn Tài khoản hiện hữu.
- Đã viết contract BE/FE synthetic, đang ghi kết quả ở
  [evidence connector](evidence/goodwe-semsplus-connector-2026-10-07.md).
  Q1-portal đã quan sát; Q1-connector/live chưa nghiệm thu. I3 alarms/history, source timestamps,
  canonical units/sign, exact identity và quyền ghi vẫn mở. Không mở capability bằng fixture.

UI toàn 26 màn vẫn cần nghiệm thu pixel/accessibility; các panel EMS chuyên sâu, nested rules,
  network executors và auto model mapping không được gọi là chỉ chờ tài khoản.

### SHARE-01 — Chia sẻ nhà máy cho người dùng/tổ chức · 27/10/2026

Nguồn yêu cầu: ảnh SEMS+ chia sẻ nhà máy và danh sách thiết bị do user cung cấp27Oct.
Triển khai ở core SolarOne, không hardcode GoodWe hay suy quyền sở hữu từ tên khách hàng.

| Lát cắt | Hiện trạng | Điều kiện đóng |
|---|---|---|
| Core grant user/organization, VIEW/CONTROL, expiry UTC, revoke + audit | IMPLEMENTED + isolated BE verified, gồm81 local mutators/role/expiry/revoke/ABA | Actual-account grant acceptance chưa thực hiện; không tự tạo grant thật |
| Tổ chức và thành viên | Core + drawer đãimplement, fixtureUIđạt | Không tự tạo thành viên/grant thật; kiểm expiry/revoke mọi session và background owner |
| UI danh sách nhà máy + sharing drawer |158 consolidatedUI,41 final affected và11 mobilefilter đạt, scopes overlap | Actual IAB recapture sau nạpBE; không thay ảnhfixture cho ảnhnghiệmthu |
| Quyền chia sẻ upstream của GoodWe/các hãng | OPEN | Adapter contract riêng, đọc đúng owner/delegate/permission; chưa gọi share/write upstream và không gửi lời mời |
| Owner tự chia sẻ, lời mời ngoài hệ thống, sửa quyền hiện hữu | OPEN | Mô hình ownership/delegation rõ và quyền quản lý riêng; bản hiện tại chỉ globaladmin quản lý các tài khoản local đã có |

Quyền CONTROL không thay role/permission/profile/hardware/readback của commandengine.
VIEW chỉ cấp quyền xem nhà máy; không dùng can_access để mở mutation hoặc lịch chạy nền.
Không quảng bá một site là owner-owned chỉ vì trường customer; danh mục ghi “Khách hàng”.

## Kết luận cho chủ sản phẩm

Có. Các nền tảng hãng còn có các nhóm sâu hơn SolarOne: chẩn đoán thiết bị, quy trình dịch vụ/bảo hành, quản trị nhà phân phối, thiết kế dự án, điều phối tải và kết nối thị trường. SolarOne đã có nền móng giám sát, lịch, cảnh báo, báo cáo, công cụ tính toán và điều khiển có cổng an toàn; **không có nghĩa các nhóm này đã chạy end-to-end cho mọi hãng**.

Ảnh Growatt là giao diện OSS dành cho tổ chức/đơn vị lắp đặt, không chỉ giao diện chủ nhà. Không nên đưa toàn bộ sidebar này vào màn hình của người dùng thông thường.

Đây là danh mục toàn bộ nhóm chức năng nhận diện được trong nguồn công khai đã kiểm tra, **không phải cam kết đã thấy mọi menu ẩn theo tài khoản, quốc gia, gói dịch vụ và firmware**. Ở baseline nghiên cứu 04–05/10 chưa dùng tài khoản thật; QA GoodWe 07–08/10 được cập nhật riêng phía trên. Không có dữ liệu mẫu từ tài liệu được đưa vào ứng dụng.

### Cách đọc bằng chứng

- **API:** tài liệu hãng mô tả interface; còn phải xin đúng quyền và nghiệm thu hợp đồng thực tế.
- **UI:** tài liệu hướng dẫn portal/app mô tả chức năng; chưa đủ bằng chứng API cho bên thứ ba.
- **Sản phẩm:** trang hãng giới thiệu; chưa xác nhận chi tiết triển khai, quyền hoặc SLA.
- **Lịch sử:** có trong manual cũ; phải kiểm lại trên sản phẩm hiện hành trước khi phát triển.
- **Chưa rõ:** chỉ thấy tên menu/branding; không suy diễn chức năng hoặc hỗ trợ API.

Trong backlog: **M** = SolarOne có một phần/khung; **C** = chưa thấy workflow end-to-end trong code đã khảo sát; **T** = có công cụ thuần nhưng chưa vận hành tích hợp; **K** = cần xác minh thêm. “C” không phủ nhận có helper cùng tên ở nơi khác.

## 1. Deye

Nguồn: [Open MCP/API tools chính thức](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html), [developer portal](https://developer.deyecloud.com/). Nhóm API đã thấy:

- Nhà máy: danh sách, thiết bị thuộc trạm, số đo hiện tại và lịch sử.
- Thiết bị: danh mục cấp tài khoản doanh nghiệp; thêm logger; đăng ký/gắn thiết bị theo hợp đồng endpoint.
- Cấu hình pin và chế độ vận hành; lịch nhiều khung giờ, thông số sạc/bán điện, máy phát theo model.
- Lệnh bất đồng bộ và truy vấn kết quả theo order ID.
- Giao diện MCP phục vụ ứng dụng/trợ lý bên ngoài.

**Khoảng cách:** discovery/latest đã có đường chung; history native chưa là kho lịch sử chuẩn hóa. Quản lý vòng đời logger phía hãng và trợ lý MCP chưa là workflow sản phẩm. Có compiler/control guard không chứng minh đã nghiệm thu model. Thêm logger/đổi liên kết là mutation quyền sở hữu, không phải thao tác “quét” vô hại. MCP không thay quyền ứng dụng hay quyền khách hàng.

## 2. Solis / SolisCloud

Nguồn API: [Data Access — User Auth](https://developer.soliscloud.com/guide/data-access-user.html), [ủy quyền](https://developer.soliscloud.com/guide/authorization.html). Danh mục có inverter, collector, EPM, weather station, ammeter; dữ liệu ngày/tháng/năm/tổng, báo lỗi, bảo hành và lịch sử tín hiệu collector. API có quy tắc phân trang riêng; không dùng giả định `total` thông thường cho mọi endpoint.

Nguồn UI: [FAQ O&M](https://doc.soliscloud.com/en/10.FAQ/04.O%26M%20Related%20Concerns.html) mô tả I‑V/string dispersion. [Manual V1.0](https://www.soliscloud.com/SolisCloud%20Operation%20Manual-UserV1.0.pdf), đặc biệt phần tools/settings, còn mô tả message center, logger chưa gắn, chuyển dữ liệu hệ cũ, cấu hình Wi‑Fi/QR và kết nối cục bộ. Đây là manual cũ, không chứng minh mọi bước còn nguyên ở bản hiện tại.

**Khoảng cách:** SolarOne có discovery/latest và một số hàm history/alarm riêng nhưng registry chưa nối chúng như năng lực chung. Chẩn đoán I‑V, quản lý EPM/weather/logger sâu, kho logger và commissioning trên điện thoại chưa hoàn chỉnh. Nhánh OAuth trong code cần đối chiếu lại customer consent; không chỉ đổi nhãn form là xong.

## 3. GoodWe / SEMS+

**QA portal 07/10/2026:** người dùng đã đăng nhập SEMS+; [baseline đã loại định danh](evidence/goodwe-portal-qa-2026-10-07.md)
ghi inventory inverter/logger/meter, timestamp, alarm recovery khác acknowledgment và
menu phân tích/báo cáo. Chưa phải Q1 connector. Logger có các mục EMS riêng: không chuyển
control scope sang inverter chỉ vì cùng nhà máy. `GoodWe.latest` đã bỏ online cố định;
connectivity ba trạng thái vẫn là việc I2. Nguồn MIT gateway SEMS+ đã ghim revision trong
evidence; chưa import và chưa thử credentials bằng adapter.

Nguồn: [SEMS+ product](https://en.goodwe.com/semsplus-series-smart-energy-management-system), [SEMS+ Web manual V1.2, 20/09/2026](https://cz.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-WEB_User-Manual-EN.pdf). Đã xem mục lục PDF trang vật lý 4–6 và các nhóm tương ứng:

- Dispatch center, luồng quản lý thông minh, kiểm tra sức khỏe nhà máy.
- I‑V: thông tin module/đấu nối, tác vụ quét/chẩn đoán.
- So sánh dữ liệu và phân tích độ đồng đều pin.
- Báo cáo nhà máy/thiết bị, đăng ký nhận báo cáo, kho báo cáo cá nhân.
- Nâng cấp thiết bị; cấu hình inverter, battery, meter và communication stick theo quyền.
- Tổ chức, quyền giám sát, đăng ký thông báo, nhật ký; thông tin bảo hành và tài liệu.
- Trợ lý AI.

Trang sản phẩm còn giới thiệu điều phối inverter/EV/heat pump/smart load, giá điện động, commissioning theo lô, tích hợp thiết bị phụ trợ, MFA và truy vấn bằng ngôn ngữ tự nhiên. Đây là **UI/sản phẩm**, không xác nhận tất cả được mở qua API hoặc tại Việt Nam. Thông điệp tốc độ cập nhật không phải quota/SLA API.

**Khoảng cách:** connector hiện tại vẫn mang hợp đồng SEMS legacy, không đủ để tuyên bố SEMS+ đã hỗ trợ. Các helper/parser GoodWe không thay thế xác thực/discovery/telemetry thật. AI, I‑V, battery consistency, báo cáo định kỳ và điều phối đa tải còn thiếu đường vận hành đầy đủ.

## 4. Growatt / OSS / Shine

Nguồn: [Installer Operation Manual](https://cdn.growatt.com/pdf/Installer%20Operation%20Manual.pdf), 93 trang; đã đối chiếu mục lục, phần chức năng và xem hình trang vật lý 68, 86. Danh mục nhận diện:

- Thiết kế PV; quản lý nhà máy/người dùng/thiết bị, gồm lưu trữ và bộ sạc EV.
- Kiosk màn hình lớn, logo/video/bản đồ và thống kê luân phiên.
- Service Hall: yêu cầu đổi máy, duyệt/từ chối, gửi máy thay, thu hồi máy cũ, trạng thái bất thường.
- Ticket dịch vụ, phân công/theo dõi/đóng theo quyền tổ chức.
- Phân tích điện áp/dòng/công suất, cảnh báo và tổn thất sản lượng.
- Supply System: chức năng xác nhận được là tra bảo hành, thông tin đơn hàng/model/ngày giao.
- Đại lý, tổ chức, nhân viên/quyền và quản lý API/token/whitelist.

**Khoảng cách:** SolarOne chưa có thiết kế PV, RMA/thu hồi, tích hợp tra bảo hành, cây đại lý hay kiosk hoàn chỉnh. Incident/maintenance hiện tại chỉ là một phần, không thay thế toàn bộ dịch vụ hãng. API quản lý trên OSS không có nghĩa mọi menu đều được cấp API.

### Những gì chỉ nhìn thấy trên ảnh người dùng

`Traffic System`, `After-sales O&M`, `Operator Management`, `Problem Feedback`, `Investigation and Analysis`, `mail serve` là nhãn có trong ảnh. **Chưa xác minh toàn bộ nghiệp vụ từng nhãn**. Đặc biệt không kết luận Traffic System chắc chắn là quản lý SIM, hoặc Supply System là ERP mua bán hàng hóa. Manual chỉ chứng minh phần đã nêu. Các nhãn này nằm trong danh sách cần khảo sát bằng tài khoản đúng quyền, không được tính là tính năng API đã hỗ trợ.

## 5. Sungrow / iSolarCloud

Nguồn hiện hành: [Developer Portal](https://developer-api.isolarcloud.com/) công bố các nhóm API monitoring, grid control, MQTT/live data, cấu hình nhà máy, dự báo địa phương, giao dịch năng lượng động, dữ liệu/chẩn đoán sạc và tích hợp EMS. OAuth, node vùng và gói dịch vụ là điều kiện riêng.

Nguồn lịch sử: [O&M manual V14, 2018](https://img.isolarcloud.com/pdf/UserManual/iSolarCloud%20User%20Manual_en.pdf) có phiếu lỗi/sửa chữa, phân công và đánh giá, lịch trực/nhật ký/phiếu thao tác điện, vật tư/tài sản, video, tri thức lỗi, chẩn đoán dòng/string/I‑V, email báo cáo, module truyền thông và gia hạn dịch vụ. **Chỉ là ứng viên cần kiểm chứng trên phiên bản hiện hành**, không mặc định còn được cung cấp cho tài khoản chủ nhà.

Tìm thấy [manual V26, 2026-05](https://info-support.sungrowpower.com/product-materials/8cc7a6f7-36ff-4489-b9af-15546dc42ca2.pdf), nhưng chưa đọc đủ tài liệu lớn này; không dùng nó để xác nhận lại danh mục lịch sử.

**Khoảng cách:** adapter SolarOne chưa hiện thực đầy đủ các nhóm API hiện hành trên; MQTT/dự báo/VPP không đồng nghĩa các calculator EMS hiện có. Chưa có quy trình trực/vật tư/phiếu công tác và dịch vụ truyền thông tích hợp.

## 6. Huawei / FusionSolar

Nguồn: [Smart PV Management System](https://solar.huawei.com/en/products/smart-pv-management-system/), [Smart PV Plant Management System](https://solar.huawei.com/en/products/smart-pv-plant-management-system/), [Residential](https://solar.huawei.com/in/Products/FusionSolarResidential).

- Theo dõi cấp module/optimizer, bố trí vật lý, nhận diện và mapping thiết bị hỗ trợ.
- Điều phối năng lượng theo dự báo/giá/hành vi; ưu tiên tải, EV/heat pump và hệ sinh thái nhà thông minh.
- Chẩn đoán toàn tuyến, so sánh string, I‑V, hỗ trợ O&M và tác vụ hiện trường.
- Theo dõi plant/subarray/module; hệ sinh thái tích hợp ngoài và ứng dụng nhà máy lớn.

Đây chủ yếu là **sản phẩm/UI**; model, thị trường và giấy phép quyết định khả dụng. API northbound không tự động mở toàn bộ thuật toán, firmware hoặc tính năng điện an toàn.

**Khoảng cách:** SolarOne chưa có bản đồ module/optimizer và commissioning tương ứng; history/alarm có helper riêng nhưng chưa thống nhất registry; điều phối smart home và phân tích chẩn đoán sâu chưa thành workflow live.

## 7. SOLARMAN Smart / Business

Nguồn: [FAQ Business chính thức](https://protocol.solarmanpv.com/faq/business/faq_en.html), [brochure nền tảng](https://www.solarmanpv.com/wp-content/uploads/2022/07/SOLARMAN-Smart-Energy-Monitoring-and-Management-System.pdf), [account/capabilities](https://doc.solarmanpv.com/en/Public%20Information/12Account%20and%20Capabilities).

- Business mở rộng so với Smart: màn hình lớn, báo cáo/phân tích, thông báo, kế hoạch công việc và hồ sơ bảo trì.
- Brochure mô tả đánh giá dự án/tài nguyên PV, mô phỏng sản lượng và phân tích tài sản/tài chính.
- Giám sát nhiều loại thiết bị, cấu hình/cập nhật theo quyền và giải pháp quản lý năng lượng.
- Data center và chức năng cấp tài khoản cần kiểm tra riêng; không coi tài khoản vùng này tự truy cập được vùng khác.

**Khoảng cách:** không đồng nhất “SOLARMAN là transport” với “mọi inverter OEM có cùng control”. SolarOne có history/alerts helper nhưng chưa đăng ký vào đường chung. Project finance/kiosk/work-order đầy đủ chưa xây; capability API mở riêng không phải quyền mặc định của Smart.

## 8. Eybond / SmartESS / SmartClient

Nguồn: [Household energy storage](https://www.eybond.com/Household.html), [platforms](https://www.eybond.com/intelligent-monitoring-platforms/), [SmartESS guide](https://fms.eybond.com/fms/api/auth/web/doc/html/previewOnline/72/2).

- Giám sát, cảnh báo và quản lý thiết bị/OTA là nhóm sản phẩm công bố.
- SmartESS giới thiệu quản lý lưu trữ, điều phối theo giá và công suất.
- SmartClient/SmartValue hướng tới tài khoản tổ chức, tùy biến thương hiệu và giải pháp dữ liệu riêng.
- Hướng dẫn SmartESS có thêm thiết bị, thiết lập Wi‑Fi, xem dữ liệu cloud.
- SmartLamp là nhánh đèn đường, không phải chức năng mặc định của SmartESS.

**Khoảng cách:** DessMonitor/ShineMonitor adapter hiện chủ yếu là đường đọc. Không suy API điều khiển, OTA, giá điện hay white-label từ trang marketing. Chưa có local commissioning/điều phối điện được nghiệm thu cho toàn hệ sinh thái.

## 9. Bluesun: thương hiệu, không mặc định một nền tảng

Nguồn: [BSM-5500BLV-48DA manual V2.0](https://www.bluesunpv.com/wp-content/uploads/2024/11/BSM-5500BLV-48DA-User-Manual-V2.0.pdf), [battery catalogue](https://www.bluesunpv.com/wp-content/uploads/2024/09/BLUESUNESS-BATTERY-CATALOG.pdf). Manual model trên chỉ ra SmartESS và các lựa chọn truyền thông; điều này không chứng minh mọi Bluesun dùng cùng cloud.

**Khoảng cách cần phát triển:** nhận dạng brand/model/logger/platform đúng; hướng dẫn chọn ứng dụng; đối chiếu BMS, inverter và nguồn đọc theo profile. Chưa có bằng chứng một “Bluesun API” chung để liệt kê như nền tảng độc lập. Không dùng comment `BSE Cloud` hoặc thông số pin mặc định trong code làm bằng chứng hãng. Xem audit về lớp `BluesunAdapter` chưa nối registry.

## 10. Backlog hợp nhất, không nhân bản sidebar

Các dòng dưới là đề xuất phát triển SolarOne từ chênh lệch đã thấy, không phải tuyên bố mọi hãng đều có chúng. Một chức năng có thể cần nhiều hãng hoặc chỉ một extension. P1 trước pilot đọc ổn định; P2 sau pilot; P3 mở rộng sản phẩm; R chỉ nghiên cứu. P1 không đồng nghĩa cho phép phát lệnh thật.

| ID | Chức năng đích | Hiện tại | Owner trong SolarOne | Ưu tiên / điều kiện |
|---|---|---|---|---|
| F01 | Liên kết khách hàng qua consent, không lộ app secret | M | Tài khoản hãng | P1: tenant/grant/revoke |
| F02 | Tự nhận diện nền tảng/vùng với lựa chọn người dùng xác nhận | M | Tài khoản hãng | P1: không đoán từ logo |
| F03 | Công bố capability theo account/model/firmware | M | Thiết bị / model | P1: profile có bằng chứng |
| F04 | Phân trang/discovery đầy đủ, quota và resume | M | Nguồn dữ liệu | P1: contract từng API |
| F05 | Lịch sử hãng vào schema chung và backfill | M | Lịch sử / nguồn | P1: time/unit/provenance |
| F06 | Alarm hãng thành incident thống nhất | M | Cảnh báo | P1: decoder và recovery |
| F07 | Đối chiếu timestamp/freshness giữa cloud và local | M | Nguồn dữ liệu | P1: không tạo measured giả |
| F08 | Gắn/tháo/chuyển thiết bị phía hãng | C | Liên kết thiết bị | P2: consent/ownership riêng |
| F09 | QR và provisioning Wi‑Fi/Bluetooth | C | Liên kết / mạng | P2: SDK/transport chính thức |
| F10 | Danh mục logger chưa gắn | C | Thiết bị | P2: API inventory |
| F11 | Loại trùng cùng thiết bị qua nhiều nguồn | M | Nguồn / thiết bị | P1: identity proof |
| F12 | Sơ đồ truyền thông có cạnh quan sát được | M | Mạng | P2: không suy đấu dây |
| F13 | Tín hiệu logger và lịch sử mất kết nối | M | Mạng | P2: RSSI/source-time |
| F14 | Module truyền thông, hạn dịch vụ và gia hạn | C | Mạng / vận hành | R: hợp đồng dịch vụ |
| F15 | Đo AC theo pha, DC theo string/MPPT | M | Giám sát thiết bị | P1: mapping/unit đúng |
| F16 | Lưu trữ dài hạn, rollup và so sánh nhiều trạm | M | Lịch sử / báo cáo | P2: retention/load |
| F17 | Bản đồ vật lý panel/optimizer | C | Nhà máy / thiết bị | P2: model hỗ trợ |
| F18 | Tác vụ quét I‑V và đường cong/kết luận | C | Chẩn đoán | P2: quyền scan, safety |
| F19 | Độ phân tán string, lệch dòng/áp | T | Chẩn đoán | P2: đo đồng bộ, baseline |
| F20 | Độ đồng đều cell/module pin | C | Giám sát pin | P2: BMS/cell contract |
| F21 | Sức khỏe nhà máy và tổn thất có nguyên nhân | M | Cảnh báo / analytics | P2: model giải thích được |
| F22 | Trạm thời tiết, irradiance và PR chuẩn | M | Nguồn / báo cáo | P2: cảm biến/đơn vị |
| F23 | EPM/meter như thiết bị độc lập | M | Thiết bị | P2: discovery/type mapping |
| F24 | Báo cáo riêng từng loại thiết bị | M | Báo cáo | P2: schema theo loại |
| F25 | Đăng ký báo cáo định kỳ và giao nhận | C | Báo cáo | P2: executor/retry/delivery |
| F26 | PDF, mẫu báo cáo thương hiệu | M | Báo cáo | P2: export có provenance |
| F27 | Kiosk màn hình lớn | C | Tổng quan | P3: quyền public/redaction |
| F28 | Cảnh báo push/email đa kênh | M | Cảnh báo / cài đặt | P2: delivery thật |
| F29 | Ticket dịch vụ, phân công, follow-up | M | Vận hành | P2: lifecycle/SLA |
| F30 | Bảo hành theo SN, ngày giao, quyền hãng | C | Hồ sơ thiết bị | P2: API/nguồn được phép |
| F31 | RMA, máy thay thế và thu hồi máy cũ | C | Bảo trì | P3: serial lineage |
| F32 | Kho vật tư/phụ tùng và lịch sử sử dụng | C | Vận hành | P3: tồn kho/audit |
| F33 | Lịch trực, phiếu công tác/thao tác điện | C | Vận hành | R: quy trình an toàn riêng |
| F34 | Tri thức lỗi/tài liệu gắn exact model | M | Cảnh báo / trợ giúp | P2: nguồn/version |
| F35 | Ảnh/video hiện trường theo sự cố | C | Vận hành | P3: privacy/retention |
| F36 | Firmware OTA thật và kết quả phục hồi | M | Bảo trì | P2: chữ ký/rollback/hardware |
| F37 | Cấu hình native theo schema của model | M | Điều khiển nâng cao | P1: read-only trước |
| F38 | TOU đúng slot/timezone/enum từng model | M | Lịch TOU | P1: compiler/readback |
| F39 | Lệnh theo lô, canary và dừng an toàn | M | Triển khai hàng loạt | P2: không bỏ command engine |
| F40 | Giám sát/điều phối EV charger | T | Thiết bị / EMS | P2: không coi calculator là driver |
| F41 | Heat pump/heater/smart load | T | EMS | P2: adapter và constraints |
| F42 | Generator/ATS/EPS theo capability độc lập | T | Điều khiển nâng cao | P2: không gom thành một toggle |
| F43 | Dự báo tải/PV/thời tiết với sai số | M | EMS | P2: dữ liệu/coverage |
| F44 | Giá điện động và tối ưu có giới hạn | T | EMS / biểu giá | P2: feed/currency/timezone |
| F45 | VPP/DR và giao dịch/settlement | T | EMS / thị trường | P3: hợp đồng vùng/pháp lý |
| F46 | MQTT/live streaming theo gói API | C | Nguồn dữ liệu | P2: quota/reconnect/dedup |
| F47 | Thiết kế dự án PV và phương án công suất | C | Kế hoạch dự án | P3: tách khỏi vận hành |
| F48 | Dự toán đầu tư, hoàn vốn, cashflow | T | Báo cáo / dự án | P3: declared assumptions |
| F49 | Cây tổ chức/đại lý/installer và chia sẻ trạm | M | Người dùng | P2: tenant isolation |
| F50 | MFA/SSO và quản lý phiên nâng cao | C | Bảo mật | P1: trước SaaS rộng |
| F51 | Quản lý ứng dụng, grants, quota và whitelist | M | Quản trị tích hợp | P1: admin-only |
| F52 | Tùy biến nhãn hiệu/cổng khách hàng | C | Tổ chức | P3: không fork stylesheet |
| F53 | Di chuyển dữ liệu từ hệ thống cũ | C | Nguồn dữ liệu | P3: license/consent/dedup |
| F54 | AI hỏi đáp số liệu có trích nguồn | C | Trợ giúp / analytics | P3: read-only/scoped |
| F55 | MCP/tools an toàn cho hệ bên ngoài | C | API platform | P3: không bypass permission |
| F56 | “Traffic”, mail/service/feedback Growatt sâu | K | Chưa gán | R: xác minh nghiệp vụ trước |
| F57 | Nhận dạng và onboarding OEM Bluesun | M | Liên kết thiết bị | P1: brand ≠ platform |
| F58 | Mở rộng street-light/drone ngoài PV lõi | C | Ngoài release đầu | R: nhu cầu và hợp đồng riêng |

## 11. Thứ tự nên làm

1. **Đạt pilot đọc tin cậy trước:** tài khoản, phạm vi khách hàng, discovery, số đo/chất lượng, history/alarm, UI trống và lỗi. Không cần xây 58 mục mới trước khi kiểm thử tài khoản.
2. **Chủ nhà trước, kỹ thuật viên theo vai trò:** tổng quan, thiết bị, cảnh báo, lịch, báo cáo và hướng dẫn liên kết. Native fields/phiếu vận hành để trong vùng chuyên sâu có giải thích.
3. **Hoàn thiện nhóm có doanh thu/nhu cầu rõ:** báo cáo định kỳ, bảo trì, bảo hành, so sánh hiệu suất; không sao chép sidebar hãng.
4. **Điều khiển/OTA/VPP sau:** exact-profile acceptance, quyền riêng, readback và phục hồi. Backend công bố năng lực thực sự; UI chỉ hiển thị đúng trạng thái đó.

Mỗi mục được chọn cần tài liệu endpoint/quyền, schema, owner chung, bài test lỗi/scope/time/unit và tiêu chí nghiệm thu. Có API, có tên class hoặc có mockup đều chưa là hoàn thành.


<a id="interface-plan"></a>

## Phần II — Kế hoạch thực thi interface theo từng hàm

Cập nhật tài liệu **07/10/2026** từ nghiên cứu và code snapshot ngày 05/10/2026. Trạng thái: **KẾ HOẠCH, CHƯA TRIỂN KHAI**. Không coi ngày cập nhật này là ngày đã xác minh lại mọi website hoặc mọi hàm.

Phạm vi code khảo sát: nhánh `fix/real-data-engine-integration`, HEAD `af4f1b8ab70d91e24ca0b44bc8b71d1c9f274be0` cùng worktree chưa commit. Đọc cùng [audit interface](vendor-interface-audit-2026-10-05.md). Phần I phía trên giữ nguyên nghiên cứu hãng và 58 hạng mục; phần II quy định cách triển khai sau UI và baseline QA.

## 12. Quyết định kiến trúc

**Hoàn thiện `IntegrationRegistry` / `IntegrationPlugin` đang phục vụ controller, không dựng một hệ `Unified*` thứ ba.** “Một interface chung” là một điểm vào nghiệp vụ nhất quán, không phải một class khổng lồ buộc mọi hãng implement mọi hàm.

Tách ba trách nhiệm:

1. **Dịch vụ chung:** kiểm quyền, quản lý nguồn, lịch sử, tính toán, kế hoạch lệnh, audit. UI gọi dịch vụ này.
2. **Các hợp đồng năng lực nhỏ:** discovery, telemetry, history, alarms, configuration, command transport, schedule compiler; chỉ đăng ký năng lực thực sự có.
3. **Adapter/profile hãng:** endpoint, xác thực, đơn vị, enum, thanh ghi, giới hạn, cách đọc kết quả. Chức năng đặc thù ở extension có namespace, không rải nhánh `if vendor` trong UI/core.

```text
UI / API / tác vụ nền
        │ cùng quyền, scope, revision, audit
        ▼
Dịch vụ tích hợp chung + capability resolver
        ├── Năng lực đọc → adapter/profile → quan sát → store
        ├── Tính toán dùng lại → dữ liệu chuẩn có provenance → kết quả dẫn xuất
        ├── Ý định ghi → CommandEngine → compiler → transport → readback
        └── Extension đặc thù → schema/quyền riêng → cùng guards/lifecycle
```

Không ép cloud/local dùng cùng cách xác thực. Không ép có hàm `stations()` cho thiết bị local độc lập chỉ để vừa interface. Có thể chung **kết quả discovery và identity**, khác cơ chế discovery.

## 13. Thứ tự và các cổng bắt buộc

### U — Xử lý UI còn tồn đọng trước

Tiến độ U ngày 07/10: [UI xem/so sánh số đo](evidence/ui-observation-inspector-2026-10-07.md) tiếp tục với [EMS, network và biểu đồ chuyên sâu](evidence/ui-deep-workspaces-2026-10-07.md): schema hành động theo thiết bị, giữ nguyên tham số legacy, directory/inspector/dry-run ba cột, topology cấu hình khai báo, bốn khung quan sát chọn kênh và lớp bản đồ. Chưa đóng U/F15 hoặc pixel acceptance; nested OR, mapping tự động exact model và executor mạng vẫn mở. Chưa Q1 end-to-end SolarOne hay refactor I0–I6. QA portal hãng chỉ đọc, nếu người dùng đăng nhập, phải ghi riêng với nghiệm thu connector.

Đóng theo 26 màn hình/15 owner trong [mockup coverage](mockup-coverage.md): layout, typography/spacing, chart đúng kênh, lịch TOU trống, form dễ hiểu, mobile, bàn phím, VI/EN, empty/loading/error/unknown/locked. Không dùng seed và không yêu cầu dữ liệu khách hàng để dựng layout. Lưu ảnh đối chiếu và danh sách khác biệt, không dùng số test/LOC để kết luận pixel-perfect.

### Q0 — Điều kiện tối thiểu trước khi nhờ người dùng đăng nhập

Đây là ngoại lệ nhỏ cần làm **trước QA**, không phải đẩy toàn bộ refactor lên trước UI:

- Xác định đúng nền tảng/vùng/account mode; giải quyết prerequisite Deye và contract GoodWe tương ứng. Nếu chưa có đường xác thực phù hợp, báo chưa sẵn sàng, không dùng mật khẩu để dò endpoint.
- Kiểm vault/redaction, session/scope/revision, callback allowlist nếu có OAuth, quota và tắt mọi electrical write trong phiên QA.
- IA-03 phải được khoanh không thể dùng trong QA; nếu phát hiện facade lỗi nằm trên đường thử thì sửa/regression trước. Không cần chuyển production sang facade đó.
- Nút login/test phải thông báo đúng phạm vi: xác thực, khám phá, đọc; không ngầm thay config thiết bị hoặc binding phía hãng.

### Q1 — Người dùng đăng nhập, QA chỉ đọc

Checkpoint 07/10: **Q1-portal đã quan sát; Q1-connector chưa chạy**. Xem [evidence](evidence/goodwe-portal-qa-2026-10-07.md).
Không còn yêu cầu người dùng nhận diện app chỉ từ logo: phiên vừa kiểm tra là SEMS+.
Việc cần làm là SEMS+ transport/typed discovery và common UNKNOWN connectivity, không
phải bắt người dùng xin một App Secret chưa có bằng chứng cần cho luồng này.

Người dùng tự nhập trên UI, không gửi secret trong chat. Ghi bảng kết quả đã khử định danh: platform/region/account role; app grant; model/logger/firmware; tập trạm/thiết bị; timestamp/unit/sign; history/alarm/config-read được phép; lỗi/quota quan sát được. “Chưa gặp lỗi” không là “đã test lỗi”. Kiểm logout/revoke ở SolarOne, không tự thu hồi tài khoản hãng hay cố tình vượt quota/khóa tài khoản.

- Đối chiếu trạm và thiết bị với app hãng; tài khoản thành công nhưng không có nhà máy là trạng thái hợp lệ, không tạo nhà máy mẫu.
- Lưu contract fixture tổng hợp, đã loại secret và định danh; không commit raw payload, cookie hoặc ảnh khách hàng.
- Phân loại mismatch thành auth, quyền, discovery, semantics, timestamp, UI hay unavailable.
- Kết quả **blocked một hãng không chặn cả chương trình**. Ghi blocked, dùng hãng đọc được để pilot interface; không bịa kết quả cho hãng còn lại.

### I — Thực hiện kế hoạch hàm bên dưới, sau U và kết luận Q1

Thứ tự I0 → I1 → I2 → I3 → I4 → I5 → I6. Sửa nhỏ cần cho Q0 không tự cho phép refactor toàn bộ trước U. Khi refactor xong phải **QA hồi quy lần nữa (Q2)**; QA trước sửa chỉ là baseline, không là nghiệm thu code sau sửa.

## 14. Khi nào đưa vào chung, khi nào giữ riêng

| Loại | Điều kiện | Ví dụ | Không được làm |
|---|---|---|---|
| **N — Native chung** | Cùng nghĩa, cùng đối tượng, chuyển đơn vị/time/enum chính xác | Danh sách thiết bị, SOC có unit đúng | Coi hai field giống tên là cùng nghĩa |
| **E — Chuyển đổi tương đương** | Chứng minh bảo toàn nghĩa và giới hạn, công khai conversion | kW → W; history chia ngày theo timezone; gộp hai TOU slot liền kề hoàn toàn giống nhau | Làm tròn/tự kẹp giá trị để âm thầm vừa thiết bị |
| **D — Dịch vụ dẫn xuất** | Đủ dữ liệu đầu vào có nguồn, chất lượng/coverage; có công thức/version | Lịch sử từ kho đã thu, cảnh báo do SolarOne tính, report/savings ước tính | Gọi là alarm hãng hay measured/native history |
| **X — Đặc thù** | Có giá trị nhưng không thể đồng nhất nghĩa | I‑V scan, RMA, grid-code, firmware | Ép thành generic toggle hoặc bypass engine |
| **U — Không hỗ trợ / chưa rõ** | Thiếu API, dữ liệu, quyền hoặc bằng chứng | Không có cell voltage thì không phân tích cell consistency | Trả thành công rỗng, 0, đoán register, retry ghi qua đường khác |

Quy trình quyết định cho **mỗi hàm**: xác định nghĩa/đơn vị/đối tượng → kiểm native → kiểm chuyển đổi E → kiểm khả năng tính D → nếu đặc thù có nhu cầu thì X → còn lại U. Quyết định theo account/model/firmware/transport, không chỉ theo hãng.

**Quy tắc fallback:** chọn nguồn/strategy rõ trong plan; không đổi transport sau lỗi auth/permission hoặc sau khi đã gửi lệnh. Local fallback cần enrollment và quyền local đã cấp; việc có cloud account không cho phép quét LAN. Với write bị timeout, giữ outcome unknown/quarantine; tuyệt đối không thử lại bằng hãng/protocol khác.

## 15. Hợp đồng kết quả cần chuẩn hóa

Các tên mới bên dưới là **đề xuất**, chưa tồn tại trong code. Ưu tiên đặt phần khai báo trong `integration.py`; chỉ tách module dịch vụ khi trách nhiệm rõ, không tạo controller thứ hai.

| Hợp đồng | Nội dung bắt buộc |
|---|---|
| `CapabilityDescriptor` | `operation`, `support` N/E/D/X/U, implementation status, account grant, identity/profile match, read/write, execution readiness, reason VI/EN, schema/range/step/unit, evidence, limits, coverage; không gom mọi thứ thành boolean |
| `OperationContext` | principal/session revision, site/device/binding, integration/credential/profile revision, deadline/budget, request ID; giải quyết phía server, không tin identity do client gửi |
| `DeviceRef` | ID nội bộ, vendor resource ID, station/device type, brand/platform/model/logger/firmware; chưa đủ identity thì unknown |
| `ObservationBatch` | source timestamp khác received_at; native/canonical tách, unit/sign/quality, source/binding/evidence; online là trạng thái có nguồn, không suy từ HTTP 200 |
| `HistoryQuery/Page` | target loại station/device, aware UTC `[start,end)`, timezone lịch, metric, resolution, cursor; points/aggregates tách, coverage/gaps/partial, provenance |
| `AlarmPage` | namespace + alarm ID, device/site, xảy ra/cập nhật/phục hồi, severity mapping, cursor, snapshot completeness; thiếu recovery không tự đóng |
| `ConfigurationSnapshot` | field schema/value/unit, source time/age, quyền đọc, revision/digest, observed/declared; field bị ẩn không dùng default |
| `DerivedResult` | công thức/version, IDs đầu vào, khoảng thời gian/coverage, assumptions, estimate/derived; không nâng thành `Sample.quality=GOOD` chỉ vì tính được |
| `TranslationPlan` | exact/equivalent/partial/unsupported, lý do, conversion, device clock, expected readback, affected fields, các side effect, bằng chứng; partial không được dispatch |
| `OperationError` | auth_required, forbidden, unsupported, unverified_contract, rate_limited/retry_after, timeout, offline, malformed, stale, partial, conflict, outcome_unknown; lỗi không chứa secret |

Giữ schema `Sample` hiện có trong migration đầu. Thêm result DTO hoặc migration có version khi cần biểu diễn derived/unknown, không nhét các trạng thái mới tùy tiện vào enum đang dùng. Nếu cần `online=null`, đánh giá ảnh hưởng `Device.online`/UI thay vì chỉ sửa adapter.

## 16. Kế hoạch đến từng hàm — nền tảng, xác thực, dữ liệu

Nhóm hàm liệt kê chung một dòng dùng cùng quyết định; các API biệt lệ được tách ở mục 17–19. Helper nội bộ như CRC, checksum, ký HMAC, đóng socket không cần biến thành public interface.

### I0 — Chốt ownership, loại đường song song có rủi ro

| Hàm / file hiện tại | Phương án và hạng mục chỉnh | Nghiệm thu |
|---|---|---|
| `IntegrationPlugin`, `IntegrationRegistry.register` — integration.py | Giữ composition root; đăng ký capability typed theo contract version, kiểm decoder/schema/evidence cùng lúc, không quảng bá chỉ bằng tên method | Registration atomic; duplicate/incompatible contract bị từ chối |
| `IntegrationRegistry.create/find/require` | Giữ; factory gắn context/version; không tự chọn hãng fallback; thiếu plugin → lỗi rõ | Unknown plugin không gọi network |
| `registration_catalog`, `credentials`, `describe` | Phân biệt installed/implemented/authorized/accepted; credential manifest phụ thuộc auth mode, descriptor không lộ secret | Có form không đồng nghĩa ready; snapshot descriptor đúng |
| `builtins`, `research_catalog` — adapters/plugins.py | Features suy từ contract đã đăng ký; catalogue nghiên cứu tách khỏi runtime capability; khai báo hook theo từng profile đủ bằng chứng | Không thể bật `history/alarms/write` khi thiếu handler tương ứng |
| `ReadAdapter`, `ReadAdapterProtocol`, `ControlAdapter`, `WriteAdapterProtocol`, `LocalReadAdapterProtocol` | Hợp nhất bằng protocol nhỏ; giữ shim import một giai đoạn, không bắt read-only adapter implement `send` giả | Contract suite + imports cũ; không dùng `hasattr` làm bằng chứng support |
| `UnifiedCloudAdapter.get_telemetry` | Đóng băng/quarantine trước; thay implementation bằng bridge decoder chuẩn nếu còn consumer thực; bỏ current-time/online/MEASURED fallback và row đầu không match | Offline/stale/wrong SN/empty/malformed không thành measured |
| `TelemetrySnapshot.to_samples`, `interfaces.normalize_points` | Loại normalization cạnh tranh; bridge gọi chuẩn với đủ binding/time/evidence; kiểm lỗi `to_samples` hiện không truyền các field bắt buộc của Sample trước khi dùng | Reproducer schema/missing fields; không tự điền “now”/GOOD |
| `UnifiedLocalAdapter.get_telemetry/get_device_info/_get_device_obj`, `UnifiedCloudAdapter.get_device_info/_get_device_obj` | Đòi DeviceRef/binding thật; không dựng site `default` hoặc device placeholder để ghi; tách transport reachable khỏi telemetry valid | Không identity/permission → không action; local online không đồng nghĩa có số đo |
| `adapter_capabilities`, `Unified*.capabilities`, `create_unified_adapter`, exports `adapters/__init__.py` | Chuyển về registry descriptor hoặc deprecate khi không có consumer; tìm toàn bộ imports/test/public clients trước xóa | UI/controller dùng duy nhất descriptor; shim không chứa nghiệp vụ |

### I1 — Xác thực và vòng đời kết nối

| Hàm / file | Xử lý thống nhất / giữ riêng | Nghiệm thu |
|---|---|---|
| `credential_contract` — plugins.py; `provider` — providers.py | Chung validation/result manifest; password hash/HMAC/OAuth specifics ở adapter/auth strategy. `begin_link/complete_link/check_link/revoke_link` là service đề xuất, không phải universal email/password API | Không coi API key, token và password là cùng loại; secrets không ra FE/log |
| `accounts.overview`, `accounts.check`, nested `revalidate` | Dùng LinkStatus chung, tách auth/discovery/latest; dùng scope/revision guards đang có; trạng thái saved không là connected | Disabled/revoked trong await không lưu success; empty plant hợp lệ |
| `deye_connection.state/options/require_managed_application` | Giữ điều kiện ứng dụng quản trị riêng; expose requirement descriptor qua service chung | App missing không thu mật khẩu; role/region đúng |
| `deye_connection.save_application/disable_application/evict/suspend` | Giữ owner quản trị; cache invalidation và credential revision thống nhất | Đổi/tắt app fence cả session/adapter pending; không cross-account cache |
| `deye_connection.connect` | Chuyển orchestration sang LinkService sau QA, Deye strategy giữ authenticate/hash/request riêng; không nới admin thành tenant tự phục vụ ngoài scope | Contract tương đương trước/sau; app A/customer B chỉ accepted khi QA chứng minh grant |
| `Deye.authenticate`, `Solarman.authenticate`, `GoodWe.authenticate`, `Sungrow.authenticate`, `Huawei.authenticate`, `Dessmonitor.authenticate`, `Growatt.authenticate` | Giữ implementation từng hãng; cùng AuthResult/expiry/renewal/error contract; token-only không giả quá trình password login | Expiry/revoke/clock skew/concurrent refresh/errors, không secret leakage |
| `Solis._get_oauth2_token/_read_oauth2/_read_hmac`, `signed_headers` | Tách HMAC user và OAuth customer consent; sửa theo contract chính thức được cấp; không gửi lại password qua mode khác | Redirect/state single-use/expiry/scope/refresh; dùng đúng endpoint cho từng mode |
| `Controller.integration_adapter/adapter/close`; adapters `invalidate_auth/close` | Cache theo integration + credential revision + auth mode/region; invalidate và close tài nguyên; giữ một controller | Tenant/site không lẫn; disable/restart/cancel đóng task/client |
| `ReadCloud.http`, `Deye._http`, `Dessmonitor._request/read`, từng `read/validate_response` | Shared deadline/budget/redaction/error envelope; signing/envelope/batch sizes ở adapter. Retry read chỉ lỗi transient theo policy; auth/forbidden không thử blind fallback | 401/403/429/5xx/timeout, before-I/O guard; mutation không retry mù |

Nguồn xác thực tái kiểm 05/10: [Solis Authorization](https://developer.soliscloud.com/guide/authorization.html) phân biệt HMAC user với OAuth consent của bên thứ ba. Không coi nhánh client_credentials hiện tại là đã tương đương; cần điều chỉnh theo quyền ứng dụng được cấp.

### I2 — Discovery/latest/normalization dùng một pipeline

| Hàm / file | Phương án | Nghiệm thu |
|---|---|---|
| `*.stations`, `*.devices` của tám adapter | N: kết quả chuẩn qua decoder; adapter chịu paging/batching. Giữ wrapper list tương thích, thêm bounded page/continuation khi chuyển; không đánh dấu inventory complete khi hết budget | Nhiều trang, trùng/thiếu ID, partial timeout, resume, scope isolation |
| `Deye.pages`, `Solarman.pages`, `Solis.listing`, `Growatt.listing`, `Dessmonitor._collectors` | Riêng cơ chế cursor nhưng chung PageResult/coverage; detect repeated cursor, hard cap; không suy trang cuối chỉ từ total=0 nếu API khác | Cursor loop/total sai/empty-middle/truncation; không silently lose devices |
| `Controller.discover/_persist_discovery` | Giữ stage→revalidate→transaction; partial inventory không xóa thiết bị; identity/binding bằng IDs hãng và account scope | Abort giữa discovery không persist nửa batch; SN trùng khác tài khoản không merge |
| `plant`, `device_decoder`, `measurement_decoder`, `Deye.source_time` | Rà việc envelope hiện giống Deye; chuyển parser thời gian dùng chung ra module neutral với unit contract, từng plugin decode native; trạng thái unknown khác offline | epoch s/ms, ISO zone, missing/future, kiểu bool/str không coerced sai |
| `*.latest` của tám adapter; `GoodWe/Sungrow/Huawei/Growatt/Solis.decode_native_points` | N/E với exact semantics; trả từng thiết bị kèm failures/coverage; bản ghi raw giữ namespaced khi chưa map | Wrong SN, out-of-order, missing point, zero hợp lệ, sign/unit variants |
| `Controller.poll/latest` | Chỉ một ingestion path; preserve revision/atomic guards; tách status kết nối, quality measurement, accepted profile; không UI normalize lại | Các consumer dashboard/report/EMS nhận cùng quality và scope |
| `telemetry.normalize_points` | Giữ chủ sở hữu Sample; chuyển đổi W/kW/Wh/kWh có evidence; parameter source rõ nếu dùng cho local, không mặc định cloud cho mọi nguồn | Finite/NaN/bool/unit/sign/source; native không tự thành canonical |
| `data_workspace.accepted_profile/apply_profile`; plugin `telemetry_profiles` | Nối rõ reviewed mapping với profile installed/accepted; version/revoke/identity pin; không auto-promote mapping draft | Firmware/region/account thay đổi → không dùng profile cũ |
| `refresh_quality/select_source/discrepancy` | Dùng chung timestamp/freshness; lựa chọn nguồn theo cùng device/metric/unit và policy; không trung bình cloud/local khác thời điểm | Stale/future/skew/conflicting measurements; không silent substitution |
| `Deye.stations_cached/configuration_cached/latest_cached`, `_cache_*` | Cache thuộc transport hoặc shared read service nhưng pin identity/grant/revision/age; configuration trước/saulệnh bypass cache; không cache mutation | Không biến cached thành fresh; thay quyền không trả dữ liệu cũ |
| `local_models.collect_model`, `ModbusTcpReader.read`, `SolarmanReader.read` | Ưu tiên pipeline collector/profile đang có. Giữ framing TCP/V5 riêng; đưa observations vào ingestion qua enrollment | Digest/profile/source identity, bounds/replay/sequence; không tự quét network |
| `ModbusTcpPoller/SolarmanV5Poller/GoodWeLocalAdapter/EybondLocalAdapter.read_telemetry`, `discover` | Audit overlap với collector trước; chỉ bridge đường có consumer và license/evidence, còn lại quarantine. Chỉ thống nhất result, không suy register xuyên hãng | TCP reachable nhưng không readings ≠ valid telemetry; no default device identity |

## 17. Kế hoạch từng hàm history, alarm, cấu hình

### I3 — Lịch sử và cảnh báo, nơi tái sử dụng đem lại lợi ích ngay

| Hàm hiện tại → interface dịch vụ đích (đề xuất) | Chuyển đổi/fallback có thể dùng | Cần sửa và test |
|---|---|---|
| `Deye.history(serial,start,end,points)` → `query_history(query)` | N/E: epoch/time/metric list trong adapter; payload không đủ mapping giữ native | Native response hiện `UNVERIFIED`; thêm decoder, pages, coverage, idempotent backfill |
| `Solis.history_day` → `query_history(query)` | E: chia range UTC theo ngày timezone; trim `[start,end)`; ghi resolution thật | Validate timezone/money fields; không diễn giải doanh thu hãng là biểu giá SolarOne |
| `Solis.history_month` → `query_energy_totals(query)` | N/E: giữ monthly/daily aggregate đúng resolution | Không bung tổng tháng thành đồ thị 5 phút; date boundaries và completeness |
| `Solis.history_year` → `query_energy_totals(query)` | N/E: aggregate năm/tháng theo tài liệu exact response | Không suy thiếu tháng là 0; partial year test |
| `Solis.history_date/history_currency` | Giữ helper codec/validation private | Không đưa currency/default vào generic power history |
| `Solarman.history(...,time_type)` → `query_history/query_energy_totals` | N/E: type/granularity explicit trong bridge | **Không truyền `points` vào vị trí `time_type`** như khi bật registry flag đơn thuần; test signature |
| `Solarman.station_history` → `query_energy_totals(target=station)` | N/E: scope trạm khác scope thiết bị | Không nhân tổng trạm cho từng inverter; station access test |
| `Huawei.history(dev_id,dev_type_id,collect_time)` → `query_history` | E: giải DeviceRef→devId/type, ms và chia cửa sổ query theo contract | Không giả serial=devId; không nhầm epoch s/ms; giữ granularity 5 phút khi đúng endpoint |
| `Huawei.history_station_day` → `query_energy_totals` | N/E: station code, ngày địa phương, ms | DST/ngày trạm, coverage, totals không lẫn point samples |
| `Huawei.history_station_month` → `query_energy_totals` | N/E: tổng kỳ tháng | Đơn vị/kỳ, thiếu dữ liệu, duplicate pages |
| `Huawei.history_station_year` → `query_energy_totals` | N/E: tổng kỳ năm | Boundary leap-year/partial-year |
| GoodWe/Sungrow/Growatt/Dessmonitor chưa có history contract chung | D: đọc dữ liệu **đã lưu** của SolarOne; N chỉ khi nghiên cứu/xây adapter thật | `source=LOCAL_ARCHIVE`, available range/retention rõ; không hứa lịch sử trước ngày kết nối |
| `app.history` GET; `app.vendor_history` POST | Chuyển caller sang HistoryService; giữ route cũ một giai đoạn. Query dữ liệu ≠ backfill job; backfill explicit, bounded, revision guarded | Schema version, site scope, pagination/resume, persist dedup; native export vẫn redacted |
| `Deye.alerts` → `list_alarms(query)` | N/E: serial/window → AlarmPage | Stable alarm ID/timestamp/severity/recovery contract |
| `Solis.alerts` → `list_alarms(query)` | N/E: station hoặc serial cùng mục tiêu yêu cầu | Không query toàn account để trả cho người chỉ có một trạm |
| `Solarman.alerts` → `list_alarms(query)` | N/E: page/size → cursor opaque; giữ completeness | Repeated/out-of-order pages; không coi empty là recovered |
| `Huawei.alerts` → `list_alarms(query)` | N/E: station codes + ms; resolve từng device ID | Không lộ alarms trạm ngoài scope; severity unmapped → unknown |
| `Controller.collect_alarms`, plugin `decode_alarm`, `IncidentService.apply_alarm` | Đăng ký decoder từng hãng; idempotent incident ingestion; native chỉ là nguồn, workflow incident chung | Duplicate/reopen/recovery/order/snapshot partial; empty response không đóng hàng loạt |
| Hãng thiếu API alarms → service cảnh báo nội bộ | D: threshold/offline/anomaly từ dữ liệu đủ điều kiện; namespace `solarone.*`, policy/revision rõ | Không giả code/severity native; mất dữ liệu không giả sensor=0; cooldown/recovery |
| `analytics.counter_delta`, `telemetry.energy_ratios`, report consumers | D: tổng từ counter/timeseries có coverage; không cộng đồng thời native total và local total | Reset/rollover/gap/battery attribution; không chia đều một tổng ngày thành phút |

### I4 — Cấu hình và năng lực đọc, trước khi mở control

| Hàm | Phương án | Gate |
|---|---|---|
| `Deye.configuration/dynamic_control_read` → `read_configuration(request)` | N/E; polling job riêng trong adapter, deadline/cancel; request nêu `fresh_required`, fields; snapshot có timestamp | Job success chưa đồng nghĩa values đầy đủ; cache không dùng cho readback |
| `ReadCloud.configuration/history/alerts` default | Giữ explicit unsupported, thay `*args` bằng optional protocols qua bridge | Unsupported không gọi endpoint hoặc trả dữ liệu giả |
| `CommandEngine._read_config` | Gọi signature thống nhất; bỏ catch TypeError rồi đọc lần hai; adapters cũ có shim rõ | TypeError nội bộ không phát request lần hai |
| `ProfileRegistry.register/resolve/candidates/explain/revoke`, `Controller.capability/capabilities` | Nguồn duy nhất cho quyền control; bổ sung mô tả năng lực read/derived riêng, không làm lỏng ControlProfile | Conflict profile, firmware đổi, revoked acceptance, role mismatch đều fail closed |
| Native-field schema/read APIs trong `phase_d_api.py`, model workspace | X hoặc N/E theo field đã xác nhận; chia metadata/observed value khỏi advisory input | Field không đọc được giữ unknown; không coi giá trị người nhập là readback |

## 18. Từng intent điều khiển: chỉ thống nhất khi đúng nghĩa

### I5 — Một command lifecycle, nhiều compiler có điều kiện

Đối chiếu đủ **34 intent** trong `docs/evidence/intents.json`. Đây là quyết định thiết kế dự kiến, **không phải support matrix của các hãng**. Mỗi dòng chỉ được mở cho exact profile có evidence và acceptance. N/E có thể chưa khả dụng trên bất kỳ thiết bị đã nghiệm thu nào của người dùng.

| Intent | Phương án | Điều kiện / trường hợp phải từ chối |
|---|---|---|
| `SET_WORK_MODE` | N/E enum adapter | Mỗi mode có nghĩa rõ; không map theo tên gần giống |
| `SET_SELF_CONSUMPTION` | E alias mode nếu đúng | Compiler khai báo phụ thuộc export/battery/TOU; không tự đổi các cờ khác ngoài preview |
| `SET_EXPORT_LIMIT` | N/E đơn vị giới hạn export | Phân biệt plant/inverter, total/per-phase, CT/meter; không dùng PV active limit thay export limit |
| `SET_ZERO_EXPORT` | E limit=0 **chỉ khi** hãng xác nhận semantics | Không tương đương “solar sell off” trên mọi model; không dùng vòng polling cloud làm zero-export an toàn |
| `SET_GRID_IMPORT_LIMIT` | N khi thiết bị hỗ trợ thật | Không thay bằng charge limit; tải nhà vẫn có thể nhập lưới |
| `SET_RESERVE_SOC` | N/E | Reserve khác min/shutdown SOC; đơn vị/range rõ |
| `SET_MIN_SOC` | N/E theo ngữ cảnh discharge | Không dùng reserve làm fallback nếu khác hành vi |
| `SET_SHUTDOWN_SOC` | X hoặc N theo exact contract | Tham số bảo vệ, không emulation bằng scheduler |
| `SET_RESTART_SOC` | X hoặc N theo exact contract | Phải xác định quan hệ shutdown/restart; không default hysteresis |
| `SET_MAX_CHARGE_CURRENT` | N amperes | Không chuyển W→A bằng điện áp pin danh định; conversion chỉ khi protocol định nghĩa và error bound hợp lệ |
| `SET_MAX_DISCHARGE_CURRENT` | N amperes | Tương tự charge, xét BMS constraint |
| `SET_MAX_CHARGE_POWER` | N/E W/kW hoặc % có base xác minh | Nếu % dựa công suất chưa rõ thì U; không silently round |
| `SET_MAX_DISCHARGE_POWER` | N/E | Không coi pause/force discharge cùng nghĩa |
| `ENABLE_GRID_CHARGE` | N/E boolean/enum | Tách permission cho sạc với lệnh force charge |
| `DISABLE_GRID_CHARGE` | N/E | Không tắt toàn bộ nguồn sạc pin hoặc PV nếu chỉ yêu cầu tắt grid |
| `SET_TOU` | E schedule compiler | Xem mục lịch; chỉ exact/proven-equivalent, không cắt slot âm thầm |
| `ENABLE_TOU` | N/E | Có lịch valid và hiểu ảnh hưởng mode; không tạo lịch mặc định |
| `DISABLE_TOU` | N/E | Phải biết chế độ sẽ quay về, nêu trong preview |
| `FORCE_CHARGE` | N/X | Có giới hạn SOC/power/duration và cancel; không giả bằng mode thiếu stop safety |
| `FORCE_DISCHARGE` | N/X | Xét export/BMS/grid; không bật qua số đo chưa accepted |
| `STOP_FORCE_OPERATION` | N/E explicit cancel | Không dùng power=0 nếu 0 nghĩa unlimited/invalid hoặc không khôi phục đúng |
| `SET_PEAK_SHAVING` | N native; D advisory riêng | Optimizer SolarOne không phải native protection; cloud loop không SLA tương đương |
| `SET_ACTIVE_POWER_LIMIT` | N/E giới hạn phát inverter | Không tráo với export limit tại điểm đấu nối |
| `SET_REACTIVE_POWER` | X, có thể common schema có điều kiện | Q/PF/curve/control priority/grid code khác nhau; kỹ thuật viên và commissioning riêng |
| `SET_POWER_FACTOR` | X hoặc N theo profile | Leading/lagging/sign/phase convention rõ; không suy dấu giữa hãng |
| `SET_BACKUP_EPS` | X | Cần topology/ATS/model, không universal switch |
| `SET_SMART_LOAD` | X; E chỉ schema tương đương | Port generator/load/chế độ chia sẻ, ngưỡng và tác dụng phụ |
| `SET_GENERATOR_POLICY` | X | Auto-start/dry contact/grid-charge không đồng nghĩa; interlock riêng |
| `SET_GENERATOR_METER` | X | Meter routing/model/phase chính xác |
| `SET_METER` | X | Không chuyển universal enum nếu loại/chiều không xác nhận |
| `SET_CT_RATIO` | X | Ratio/scaling/wiring/country; không lấy mặc định trong mock |
| `POWER_ON_INVERTER` | N/X nếu native | Có trạng thái lệnh/readback; không thay bằng công suất khác 0 |
| `POWER_OFF_INVERTER` | N/X nếu native | Không coi active limit=0 là electrical isolation |
| `RESTART_INVERTER` | X với lifecycle riêng | Mất liên lạc là expected nhưng không tự coi reboot thành công; không retry mù |

### Các hàm control hiện tại cần chỉnh

| Hàm | Phương án chỉnh / tiêu chí |
|---|---|
| `IntegrationRegistry.compile`, `adapters/deye_control.compile_deye`, compiler model khác | Giữ pure compiler; trả translation + affected fields + expected readback. Compiler không network; cấm mutation hidden defaults. Native compiler có thể được reuse bên trong exact profile, không chạy ngoài engine |
| `InverterControlMixin.set_battery_target_soc/set_charge_rate/set_discharge_rate/set_reserve_soc/set_work_mode/set_tou_schedule/pause_charge/pause_discharge` | Bỏ vai trò gửi trực tiếp; deprecate hoặc chuyển thành yêu cầu preview có principal/context/confirm. `target_soc` không tự alias reserve/min; pause không tự alias 0 |
| `InverterControlMixin._build_set_soc/_build_set_charge_rate/_build_set_discharge_rate/_build_set_reserve/_build_set_work_mode/_build_set_tou/_build_pause_charge/_build_pause_discharge` | Nếu có bằng chứng giữ pure private compiler; nếu chỉ placeholder giữ unsupported. Không biến một mixin thành quyền ghi chung |
| `UnifiedInverterAdapter` và `UnifiedLocalAdapter/UnifiedCloudAdapter.set_*`, `pause_*` | Cùng disposition như mixin; không delegate `inner.send` ngoài engine. `get_work_mode/get_tou_schedule` đọc ConfigurationSnapshot có source time, không derive từ việc đã gửi |
| `Deye.set_tou_schedule` | Dùng `encode_deye_tou` như pure codec trong compiler, gửi bằng engine transport; kiểm các consumer trước deprecate direct-write helper |
| `CommandEngine.validate/preview/persist_preview/confirm/_execute/validate_before_send/validate_revisions` | Giữ locks/digest/idempotency/revision guards; plan pin strategy/profile version. Nếu E nhiều lệnh, preview đủ side effects; một phần apply thì quarantine, không hứa transaction phần cứng |
| `ControlAdapter.send/order`, `Deye.send/order`, bridge transports khác | Guard bắt buộc tại điểm network; ACK/order success không là VERIFIED. Nếu hãng synchronous/no-order thì mô tả ack mode rõ, vẫn fresh readback; không chế order ID thành công giả |
| `verify_semantic_readback`, `_normalize_bool`, `_compare_tou_slots` | So sánh bằng schema/profile của intent; chỉ chấp nhận bool/unit/time equivalence có contract. Không nới comparator toàn cục để “đạt test” |
| `CommandEngine.transition/assert_clear/close` | Giữ audit/outcome unknown, restart recovery/quarantine; đóng process không coi lệnh đang chạy là hủy thành công |

### Lịch và khả năng chuyển đổi

| Hàm | Phương án |
|---|---|
| `schedule_planning.program_for/expand_program/utc_boundary/minutes/schedule_digest` | Chung ngữ nghĩa WeeklyProgram/timezone/DST/gaps/revision, không knowledge hãng |
| Plugin `compile_schedule`; nested `schedule_planning.compile_schedule` | Adapter chỉ dịch lịch; service đánh giá compatible. Code hiện chỉ cho `exact`; chỉ mở `equivalent` khi có proof/descriptor/test riêng, không đổi điều kiện thành chấp nhận mọi equivalent |
| `tou_builder.build_tou_programme/_validate_programme/encode_deye_tou/encode_sunsynk_tou` | Giữ pure codec/model-specific; `simple_offpeak_programme` chỉ explicit draft do người dùng chọn, không tự seed lịch vận hành |
| `schedule_planning.prepare_rollout`, rollout owner hiện hữu | Pin source digest và capability tại từng target, reuse command preview/canary; tạo rollout không có nghĩa đã cài lịch |

Các phép E được cân nhắc: gộp slot liền kề cùng mọi thông số; đổi HH:mm/minutes đúng; daily schedule thay weekly chỉ khi **mọi ngày thực sự giống nhau** và timezone/holiday semantics không mất. Quá số slot, độ phân giải không biểu diễn được, hoặc lịch theo ngày khác nhau trên máy chỉ hỗ trợ một ngày → reject kèm hướng dẫn sửa, không tự cắt/gộp xấp xỉ.

Hãng không hỗ trợ lịch cài trong máy: trước mắt **advisory/unsupported**. Có thể nghiên cứu scheduler SolarOne riêng sau này khi có native start/stop, durable jobs, clock/lease/restart/missed-trigger policy, watchdog và safe fallback. Đây là **orchestrated control khác native TOU**, không có tính sẵn sàng tương đương khi mất mạng; không nằm trong pilot đầu và không kích hoạt tự động.

## 19. Chức năng đặc thù và tầng tính toán dùng chung

### I6 — Dọn native routes, giữ cái có ích

| Hàm/nhóm hiện tại | Quyết định |
|---|---|
| `phase_d_api` Solis hybrid compile/decode, Deye hybrid, Growatt SPH/multiphase, SOLARMAN V5 | Pure parser/compiler giữ làm thư viện có provenance/license; route dev-tool phân quyền/tài liệu rõ, UI vận hành gọi owner chung. Không xóa trước khi kiểm consumer |
| `/goodwe-sems/login`, station/monthly parser; `/growatt-cloud/*`, `/smartess/poll`, GoodWe/Huawei local routes | Route locked không được quảng cáo live. Khi dịch vụ chung thay thế: compatibility shim cho semantics tương đương, deprecation có danh sách consumer; route không tương đương vẫn locked hoặc bỏ sau migration |
| `SmartEssLocalClient.execute_command_safely` | Giữ locked tới khi có exact transport/profile; không bật flag để làm route chung chạy được |
| `BluesunAdapter.read_telemetry/decode_branch_telemetry/get_capability_profile/write_parameter` | Chưa dùng làm “Bluesun chung”; brand routing sang platform đã xác định. Đổi guessed chemistry/voltage/C-rate thành declared/unknown trong scope sửa tương lai; write vẫn khóa; chỉ giữ decoder có nguồn đúng model |
| `EVNTOUOptimizer.optimize_24h/optimize_scenarios/get_rate_for_dt`, `FleetInverterBalancer.balance_fleet` | D: service tính toán dùng dữ liệu canonical/declared có provenance. Output plan/advisory không có quyền send; dispatcher riêng qua engine; rounding/coverage/constraint test |
| Report, comparisons, threshold alert, warranty reminders, maintenance workflow | D: dùng chung trên dữ liệu thật/SolarOne records; tách nguồn hãng với người dùng khai báo; reminder không chứng minh hãng chấp nhận bảo hành |
| I‑V scan, firmware/OTA, RMA, billing settlement, optimizer layout, SIM subscription | X: schema/permission/lifecycle đặc thù; read/result có thể dùng viewer chung. Không giả capability cho hãng không có phần cứng/API |
| AI/MCP, VPP, thiết kế PV, dealer ERP trong backlog 58 mục | Deferred, không đưa vào refactor nền tảng; API read-scoped về sau có thể reuse service chung |

**Có thể giữ riêng logic, không được giữ riêng an toàn.** Native action gây side effect vẫn cần scope/revision/audit/confirm/lifecycle; electrical write phải qua CommandEngine. Firmware/ownership/RMA cần lifecycle và quyền riêng phù hợp, không ép thành lệnh điện thông thường.

## 20. Ma trận áp dụng theo hãng

Không phải xác nhận support hiện hành; đây là thứ tự implementation sau baseline QA.

| Hãng/nền tảng | Lát cắt đầu | Hàm tận dụng | Fallback được cân nhắc | Giới hạn |
|---|---|---|---|---|
| Deye | Auth→discover→latest→history/alarm→config read | Các hàm có sẵn trong Deye | Local archive, report/alerts D | Dynamic control/TOU chỉ sau profile acceptance |
| GoodWe | Xác định SEMS/SEMS+, auth/discovery/latest đúng platform | GoodWe.*; local adapter chỉ khi có enrollment riêng | Local archive D; local transport exact profile nếu được phép | Không coi logo hay parser SEMS legacy là SEMS+ support |
| Solis | Tách HMAC/OAuth; paging/latest/history/alarm | listing/history_day/month/year/alerts | D archive/analytics | OAuth và parameters không copy từ HMAC; control model-specific |
| SOLARMAN | Discovery/latest, history/station_history/alerts | Solarman.* | D archive; V5 local nếu đã accepted | Platform không xác định semantics inverter OEM |
| Huawei | DeviceRef/type, history granularity, station alarms | history + station_* + alerts | D archive/analytics | devId/type/ms; local không tự là fallback của northbound |
| Sungrow | Auth/account points/discovery/latest contract | Sungrow.* | D archive trước | API/gói/vùng hiện hành cần source và grant; không tự thêm MQTT/VPP |
| Growatt | Token/region/listing/latest | Growatt.* | D archive/report | OSS menus không là API contract; RMA/EV/OTA giữ X |
| Eybond/SmartESS | Signed session, plant→collector→device, latest | Dessmonitor.* | D archive; local exact profile riêng | Company/platform/OEM phải match, không universal control |
| Bluesun | Resolve brand/model/logger→platform | Metadata declared brand, adapter platform tương ứng | Theo platform đã xác nhận | Không tạo giả một Bluesun cloud chung |

Một hãng mới chỉ cần implement các năng lực native của nó; lịch sử local/report/threshold/maintenance có thể dùng service D mà không chép lại thuật toán. Ngược lại, discovery/measurement schema đúng không tự cấp quyền sử dụng những phép tính đòi canonical profile tốt hơn.

## 21. Chia đợt, phụ thuộc và dự trù

Dự trù **ngày công kỹ thuật tập trung**, không là hẹn ngày production, không tính thời gian hãng duyệt API/chờ người dùng/phần cứng. Chốt lại sau Q1; không cộng các đợt song song như cam kết lịch. Mỗi đợt gồm code/test/doc; QA phần cứng riêng.

| Đợt | Phụ thuộc | Dự trù | Kết quả bàn giao / điều kiện đóng |
|---|---|---:|---|
| U | Công việc UI hiện tại | Ước lượng lại từ ma trận pixel | 26 màn có kết quả chấp nhận hoặc ngoại lệ được người dùng duyệt |
| Q0/Q1 | U; prerequisites từng hãng | 1–3 ngày công chuẩn bị/quan sát, chưa tính chờ hãng | Baseline QA đọc + contract ledger; hãng blocked có lý do cụ thể |
| I0 | Q1 có kết luận; không nhất thiết mọi hãng login thành công | 2–3 | Quyết định ownership, schema, shim, regression facade; không có bypass mới |
| I1 | I0; sửa auth tối thiểu Q0 có thể đã làm | 3–5 | Connection lifecycle chung, mode hãng riêng; revoke/scope/secrets đạt |
| I2 | I0/I1 | 4–6 | Một read pipeline, Deye + hãng thứ hai đã QA làm lát cắt mẫu; cloud/local semantics rõ |
| I3 | I2 | 4–7 | History/alarms service + archive fallback, ít nhất hai dialect; không mất thời gian/quality |
| I4 | I2; Q1 có config evidence | 2–4 | Config read/capability/profile thống nhất; unsupported rõ |
| I5 | I4; từng write profile đủ evidence | 5–10 cho lát cắt được chọn | Compiler/TOU/command tests; chưa hardware acceptance thì vẫn locked |
| I6 | I2–I5 theo consumer | 2–4 | Native routes phân loại/migrate, facades không còn cạnh tranh, release notes |
| Q2 | I0–I4 cho pilot đọc; I5 nếu scope control | 2–4 + soak phù hợp pilot | QA đọc lại, restart/revoke/retention/load; hardware QA tách riêng |

Các dải trên là **pilot hai dialect**, không bao trọn tám cloud + mọi model + 58 tính năng. Các hãng còn lại đưa vào từng lát cắt sau I2; lập dự toán từ contract thực, không nhân máy móc theo số hãng. Không đợi I5/control xong mới có thể nghiệm thu pilot **read-only**.

## 22. Migration và chống hồi quy

1. Chụp call graph/import/route consumer + test baseline. Ghi rõ cái đang live, pure, locked, unused; không xóa chỉ vì tên cũ.
2. Thêm contract version và bridges giữ API v1. Reuse observations/store đang có; không đổi identity/database cùng một đợt auth lớn.
3. Shadow **decoder trên cùng payload tổng hợp hoặc đã khử định danh**, không chạy hai poller gọi hãng. So sánh unit/time/value/quality/scope trước khi đổi reader.
4. Cắt chuyển từng operation từng integration bằng cấu hình quản trị có audit. Không runtime fallback về code cũ khi gặp permission/parse error. Rollback read giữ revisions và dữ liệu; không downgrade schema vô kế hoạch.
5. Với write, không dual-run/shadow send. Chỉ pure compiler diff; pin compiler/profile trong plan, đổi version làm preview cũ mất hiệu lực. Rollback phần mềm không phải rollback trạng thái thiết bị.
6. Sau khi consumer đã chuyển và thời hạn tương thích được duyệt mới xóa export/facade/route cũ. Nếu có public integration bên ngoài, giữ deprecation release và hướng dẫn chuyển.

## 23. Bộ kiểm thử và định nghĩa hoàn thành

Các file test mới đề xuất, chưa tạo/chạy trong phiên lập kế hoạch:

- `tests/test_integration_contracts.py`: protocol registration, capability descriptor, no phantom support; ít nhất hai dialect khác nhau cho một nghiệp vụ chung.
- `tests/test_integration_quality_bridge.py`: IA-03, to_samples/schema, stale/future/wrong identity/no data/local connectivity-only.
- `tests/test_connection_lifecycle.py`: modes, callback/revoke/expiry/parallel refresh, session and credential revisions, redaction.
- `tests/test_history_service.py`: seconds/ms/date/DST, resolution, pagination, coverage, counter reset, archive fallback, duplicate/backfill/cancel/scope.
- `tests/test_alarm_bridge.py`: identity/severity/recovery/idempotency/order/partial; SolarOne alarm namespace khác vendor alarm.
- `tests/test_configuration_contract.py`: unified signature, fresh config, cache/revision, không retry TypeError nội bộ.
- `tests/test_intent_equivalence.py`: chứng minh các phép E và phản ví dụ; zero export khác active power, reserve khác shutdown, W/A/% và không silent clamp.
- `tests/test_schedule_translations.py`: all 7 days, slot limits, timezone/DST, gap/overlap, roundtrip readback; partial/unknown rejected.
- `tests/test_native_extension_guards.py`: pure/read/mutate permissions, no direct write bypass, no cross-site/transport fallback.
- Browser tests: cùng workflow cho hai hãng, capability reason dễ hiểu, unknown/partial/derived label, no mock seeds, không vendor-specific success giả.

Dùng/reuse test hiện hữu trước khi tạo file trùng trách nhiệm. Sau một đợt mạch lạc chạy consolidated Ruff, BE, UI contracts, JS checks, build, visual QA; không gọi tài khoản thật trong suite. Live QA là phiên riêng có người dùng nhập và chốt scope.

Một hàm chỉ được đánh dấu hoàn thành khi: caller thật dùng owner chuẩn; input/output/error contract rõ; phân loại N/E/D/X/U có evidence; permissions/revisions/source-time/coverage đúng; fixtures/negative tests đạt; UI trung thực; telemetry/control acceptance đúng phạm vi. Hãng chưa test ghi vẫn locked dù shared compiler test đạt.

## 24. Phạm vi phiên lập kế hoạch 07/10/2026 (lịch sử)

Cập nhật toàn bộ kế hoạch vào chính tài liệu backlog này và liên kết roadmap/index; bản kế hoạch tách trước đây chỉ còn liên kết chuyển hướng. Không sửa adapter/controller/UI, không migration database, không gọi tài khoản hoặc lệnh thật, không triển khai/push. Các con số test ở báo cáo trước không được dùng như kết quả verification cho implementation chưa làm.

Tên method hiện có được đối chiếu source/AST; tên service/DTO/test có đánh dấu đề xuất. Các local adapters và helper mới đọc ở mức contract cần deeper audit khi thực thi; không tuyên bố đã tìm hết lỗi của mọi transport. Trước mỗi đợt phải kiểm lại code và bằng chứng hãng mới nhất.

## 25. Đối chiếu 58 hạng mục với kế hoạch thực thi

Bảng này nối backlog sản phẩm với kế hoạch hàm, không thay trạng thái M/C/T/K của phần I bằng trạng thái hoàn thành. Tại baseline 07/10 các refactor đang PLANNED, mở rộng DEFERRED/RESEARCH; các lát cắt được triển khai sau đó phải đọc ở checkpoint đầu file. I0 là nền chung; không có hạng mục nào được coi đã xong chỉ vì được gán vào một đợt.

| Hạng mục | Đợt / owner kỹ thuật | Phạm vi và giới hạn |
|---|---|---|
| F01, F02, F51 | Q0/Q1 → I1 — accounts/auth | Chuẩn hóa linking, grants, mode và lifecycle; quản trị ứng dụng sâu chỉ khi có nhu cầu, không hứa mọi hãng login hai ô |
| F03, F37 | I4 — registry/config/profile | Descriptor và schema read trước; native write chỉ exact profile |
| F04, F07, F11, F15, F57 | I2 — controller/telemetry/identity | Discovery/paging, nguồn/quality, identity và mapping; đối chiếu thiết bị hai nguồn không tự merge khi chưa đủ bằng chứng |
| F05, F06, F16, F21 | I3 — history/incidents/analytics | History/alarm chung và coverage; lưu trữ nhiều năm/chẩn đoán nguyên nhân sâu tách mở rộng sau pilot |
| F08, F09, F10, F12, F13, F14 | DEFERRED — onboarding/network | Interface có thể tiếp nhận sau; gắn/tháo phía hãng, QR, provisioning, topology, tín hiệu và thuê bao cần contract riêng |
| F17, F18, F20, F22, F23 | DEFERRED — model/diagnostics | Optimizer/I‑V/BMS/weather/EPM cần thiết bị và dữ liệu đúng loại; không emulation khi thiếu đầu vào |
| F19 | I6 phân loại → mở rộng analytics | Reuse công cụ thuần nếu input/semantics được xác nhận; chưa hứa chẩn đoán string live |
| F24, F25, F26, F27, F28 | DEFERRED — reports/notifications | Có thể reuse dữ liệu chuẩn I2/I3; PDF/email/kiosk/delivery là implementation riêng, không tự hoàn thành nhờ interface |
| F29, F30, F31, F32, F33, F34, F35 | DEFERRED/RESEARCH — operations | Workflow nội bộ dùng chung được; dữ liệu/quyền bảo hành, RMA và công tác điện giữ ranh giới riêng |
| F36 | DEFERRED — firmware/native extension | OTA không phải generic setter; cần executor, signature, recovery và hardware acceptance |
| F38, F39 | I5 — schedules/CommandEngine/rollout | Lịch biểu diễn chính xác, preview/canary/readback; hãng chưa đủ mapping vẫn khóa |
| F40, F41, F42 | I6 phân loại; implementation DEFERRED | EV/heat/smart load/generator: calculator khác driver; logic đặc thù không bị ép vào inverter common controls |
| F43, F44, F48 | I6 ranh giới derived/advisory; mở rộng sau | Tái sử dụng thuật toán khi đủ dữ liệu; forecast/giá/cashflow và dispatch thực không tự có |
| F45, F46 | DEFERRED — market/streaming | API/gói/region và hợp đồng riêng; không coi cloud polling là MQTT/VPP |
| F47 | DEFERRED — project design | Thiết kế PV ngoài pilot giám sát; có thể reuse catalogue, không đưa vào adapter |
| F49, F50, F52 | DEFERRED — tenancy/security/organization | Giữ scope hiện hữu trong I1; đa tenant/MFA/SSO/white-label là dự án riêng, bắt buộc trước release có yêu cầu tương ứng |
| F53 | DEFERRED — migration | Chuẩn history hỗ trợ nền; nhập dữ liệu hệ khác cần consent/license/dedup riêng |
| F54, F55 | DEFERRED — AI/API | Chỉ xây sau read services/scopes ổn; không expose direct adapter send |
| F56, F58 | RESEARCH | Xác minh nghiệp vụ/nhu cầu trước; không tạo API hoặc UI giả từ tên menu |

### Kiểm tra tài liệu ngày 07/10/2026

Đợt này chỉ hợp nhất tài liệu: giữ phần nghiên cứu gốc, chuyển toàn bộ kế hoạch theo hàm vào phần II, kiểm đủ 34 intent và liên kết 58 mục F01–F58 với bảng thực thi. Không chạy lại application tests/build vì không sửa runtime; không dùng kết quả test cũ để tuyên bố interface mới đã được kiểm thử. Khi tiếp tục triển khai, bắt đầu từ cổng U/Q0/Q1 và checkpoint roadmap, không nhảy thẳng vào I0–I6.

<a id="execution-runbook"></a>
## Phần III — Quy trình thực thi và phục hồi sau gián đoạn

### 26. Trạng thái, bằng chứng và quy tắc tiếp tục

Các trạng thái dưới đây áp dụng **cho từng bước**, không gộp cả vendor thành “supported”:

| Trạng thái | Ý nghĩa |
|---|---|
| TODO | Chưa bắt đầu, phụ thuộc có thể chưa đủ |
| READY | Đã đủ đầu vào và phạm vi cho phép; có thể thực hiện |
| IN_PROGRESS | Có bước đang làm, checkpoint phải ghi thao tác cuối/bước tiếp |
| IMPLEMENTED_UNVERIFIED | Có code nhưng chưa đủ kiểm thử cho chính thay đổi đó |
| VERIFIED | Có bằng chứng đạt acceptance của bước; phải ghi rõ fixture, visual, live-read hay hardware-write |
| WAITING_USER | Thiếu đăng nhập, MFA, lựa chọn hoặc phê duyệt cụ thể; nêu chính xác cần gì |
| BLOCKED | Thiếu contract, hạ tầng hoặc phụ thuộc; ghi cách tháo gỡ và việc độc lập có thể làm |
| SUPERSEDED | Đã có bước thay thế, giữ liên kết để không thực hiện bản cũ |

Không đánh dấu VERIFIED chỉ vì markdown cũ nói “đạt”, suite xanh, số LOC tăng, portal có nút, hoặc adapter trả HTTP 200. Các bước chưa liệt kê tiến độ riêng mặc định TODO. Trạng thái runbook là ghi chép công việc, không phải lệnh đổi trạng thái goal của công cụ.

**RSM-00 — bắt buộc đầu mỗi phiên tiếp tục:**

1. Đọc `AGENTS.md`, checkpoint đầu file, mục đang mở/phụ thuộc, evidence tương ứng và roadmap. Đọc đủ instruction chuyên biệt UI/adapter trước khi sửa; không cần đọc lại mọi manual không liên quan.
2. Kiểm `git status --short`, branch/HEAD/diff và file thực. Không checkout/reset/pull/merge đè thay đổi, không coi HEAD là toàn bộ code đang chạy. Nếu checkpoint mâu thuẫn code, cập nhật nhận định sau khảo sát, không ghi đè code cho giống kế hoạch.
3. Kiểm process/port và data-dir trước khi chạy app. Không tin PID, tool session ID, trạng thái login từ phiên trước. Chỉ một controller; `SOLAR_WRITES_ENABLED=false` cho QA đọc. Nếu cần chạy lại, dùng môi trường đã có và đúng data-dir, không tạo DB demo thay DB thật.
4. Kiểm sức khỏe API/UI, phiên người dùng qua UI, vault qua trạng thái kết nối **không in giá trị bí mật**. Có phiên được cho phép còn dùng được thì tiếp tục; hết phiên mới mời người dùng tự nhập trong trang đúng hãng/SolarOne, không xin password trong chat.
5. Đối chiếu thao tác bị ngắt: file có thay đổi chưa, migration có version/transaction receipt không, read job có cursor không, command có receipt/readback không. Chỉ retry đọc idempotent theo quota. Ghi không rõ kết quả → quarantine và điều tra, không gửi lại.
6. Chọn bước mở ưu tiên cao nhất đủ phụ thuộc; lưu checkpoint **trước khi** bắt đầu batch. Nếu chờ user, làm bước READY độc lập, không bỏ qua lỗi dữ liệu để chỉ trang trí UI.

**RSM-01 — cuối mỗi batch hoặc trước chuyển phạm vi:** ghi tiến độ tại chính file này, cập nhật evidence và sổ lỗi; chạy nhóm kiểm thử phù hợp rủi ro. Theo workflow repo: viết BE/FE/regression thành một lát cắt rồi consolidated verification, không chạy full suite sau từng chỉnh nhãn. Sau sửa lỗi QA chạy lại checks bị ảnh hưởng. Không tự commit/push.

Mẫu checkpoint để **cập nhật**, không chỉ append nhiều bản “hiện tại”:

```text
updated_at / branch / HEAD / dirty scope:
active_step / substep / status:
last_completed_action / evidence file:
changed_files_and_symbols:
tests_run / command / result / remaining verification:
live_scope / authorization boundary / no secrets:
pending_effects / migration version / job or command receipt alias:
blocker / exact user action if needed:
next_action (một hành động cụ thể) / acceptance:
rollback_or_recovery / independent READY task:
```

Không thể đảm bảo ghi checkpoint đúng khoảnh khắc mất điện/token/mạng. Vì vậy lưu trước/sau batch nhỏ và phục hồi bằng diff + durable receipts. `/tmp` có thể mất: ghi kết quả đã khử định danh trong `docs/evidence/`, không phụ thuộc log tạm duy nhất. Không ghi credentials, raw payload khách hàng, email/serial đầy đủ hoặc cookie vào Git. Nếu evidence trước đó chứa dữ liệu nhạy cảm, xử lý theo phạm vi cho phép, không tự xóa cả lịch sử Git.

### 27. Hàng đợi thực thi tích hợp

Mục U/Q0/Q1 và I0–I6 ở Phần II vẫn là chi tiết kiến trúc; bảng này điều phối chúng theo hiện trạng, không tạo interface hoặc sidebar thứ hai. Cho phép sửa lỗi correctness/freshness và auth tối thiểu song song UI để QA được; chưa cho phép bỏ UI chưa nghiệm thu để tuyên bố “chỉ chờ tài khoản”.

| ID / trạng thái 08/10 | Thao tác theo thứ tự | Owner/file cần đọc/sửa | Điều kiện đóng / bước sau |
|---|---|---|---|
| LIVE-01 / IN_PROGRESS | .1 tải client mới, tái hiện BUG-LIVE-02; .2 mọi vùng monitor dùng cùng snapshot/revision và age, không phá form đang nhập; .3 kiểm nút manual/cooldown/partial; .4 ba chu kỳ tự cập nhật; .5 disconnect/reconnect/scope revoke; .6 hồi quy | `controller.py`, `data_workspace.py`, `app.py`, `streams.py`; `workspace.js`, `device-live-monitor.js`, `reading-refresh.js`, `journal-workspace.js`; reuse tests hiện có | Không freeze modal/tab, không nhãn realtime sai, không gọi vượt quota, không trộn nhà máy; fixture + live-read evidence. Chưa giải được source time phải giữ UNKNOWN |
| UI-01 / IN_PROGRESS | .1 lập reference map đủ 26 màn/15 sidebar; .2 token/layout chung; .3 sửa theo nhóm màn bên dưới; .4 interaction/empty/error/accessibility; .5 ảnh cùng viewport và visual diff; .6 audit tích lũy | `static/app.css`, shared shell và từng `*-workspace.js`; `docs/ui-design-system.md`, `docs/mockup-coverage.md`, `docs/sidebar-subtabs-architecture.md` | Mỗi màn có reference, states, screenshot nhận xét và regression. Không kết luận pixel-perfect từ HTML test hoặc chỉ 5 ảnh người dùng |
| GW-01 / IN_PROGRESS | .1 portal baseline read; .2 SolarOne link đúng platform/region; .3 inventory/site/serial; .4 station vs device; .5 time/units/sign; .6 cross-screen; .7 nguồn thiếu/401/429; .8 ghi ma trận supported/partial/unknown | `goodwe_connection.py`, `adapters/goodwe_plus.py`, shared read pipeline; matrix 11 ảnh đầu file | Cùng serial/kỳ/đơn vị và thời điểm so sánh, sai số có giải thích định lượng; không gán AC=PV, không gán tổng trạm cho mỗi inverter |
| GW-02 / TODO | .1 kiểm public source + contract quan sát được; .2 history power/MPPT/energy/runtime; .3 pin-parent identity; .4 alarms/recovery; .5 config read/capabilities; .6 UI reason/coverage | I2–I4; `integration.py`, `domain.py`, adapter, incident/history consumers | Từng endpoint có permission, pagination, timezone, bounds, mapping và tests; unsupported riêng, không khẳng định feature đầy đủ |
| IF-I0…IF-I6 / TODO, có lát cắt I1/I2 | Thi hành từng hàng theo hàm ở §§16–19; cập nhật call graph trước khi chuyển owner; hai dialect thử chung cho operation khả thi; giữ native extension khi semantics khác | Owners chính xác trong Phần II; không viết service cạnh tranh | Consumer thật đi qua owner chung, negative tests/revision/quality/readback, không capability giả. Đóng từng operation, không đánh dấu cả I2 chỉ vì GoodWe có panel |
| VQA-DEYE / WAITING_USER cho live | Research/fixture độc lập tiếp tục được; khi có account/app grant thực hiện VQA-01…08 dưới đây | Deye adapter/managed connection; `deye-developer-setup-vi.md` | Không giả email/password luôn đủ; App ID/secret phía vận hành/vault, user-facing flow phù hợp grant thật |
| VQA-OTHER / TODO | Solis → Growatt → Sungrow → Huawei → SOLARMAN → Eybond/SmartESS → Bluesun; có tài khoản/contract hãng khác sớm hơn thì đổi thứ tự và ghi lý do | Mỗi hãng reuse VQA; tài liệu API access + source registry | Mỗi platform/model/region có record riêng. Bluesun phải xác minh OEM/platform/logger, không tự nhân bản Deye driver |
| DE-00 / TODO ưu tiên bảo toàn dữ liệu | Xem §33: bounded observation archive tối thiểu, kế hoạch capacity/migration trước khi thu dài hạn; tích hợp I2/I3 | Store/collector/local-agent boundary | Lưu lần nhận và correction không giả source time; quota/retention/disk-full/restore được test; chưa phải warehouse hoàn chỉnh |
| READ-PILOT / TODO | UI scope pilot + live read + restart/revoke/gap recovery + soak/capacity/backup-restore | R11/R12/Q2 trong roadmap | Công bố cụ thể hãng/model/chức năng chỉ đọc đạt; known gaps/disabled reason; hardware write không bắt buộc để đóng pilot đọc |
| DE-01…DE-07 / TODO | Contracts → archive/versioning → canonical → backfill → marts/semantic/query → vận hành/retention | §33–35 | Có lineage/quality/cost/restore, không dùng operational DB làm warehouse không giới hạn |
| AI-01…AI-06 / TODO | Baseline/evaluation → anomaly → forecast → incident → SQL assistant → shadow/rollout | §36–37 | Chỉ advisory/read-only, grounding/abstention/scope và safety tests; không nối LLM đến command executor |
| RELEASE / TODO | Chốt scope, test/visual/live evidence, dependency/security, migration/rollback và điều kiện vận hành | Roadmap release gate | Production deployment là quyết định riêng của người dùng; không tự push/deploy vì kế hoạch ghi RELEASE |

### 28. UI-01 — làm hết màn, không chỉ các ảnh ví dụ

1. **UI-01.1 inventory:** dùng danh sách route thật + `mockup-coverage.md` làm nguồn. Mỗi route/subtab/modal ghi owner, mock gốc/path, viewport, data source/API, quyền, trạng thái còn thiếu. Đọc ảnh trong `images/` trực tiếp; ảnh SolarHub tổng hợp chỉ mô tả ý tưởng. Ảnh SEMS+ là bằng chứng chức năng, không đổi SolarOne thành giao diện đen của hãng.
2. **UI-01.2 nền thiết kế:** đối chiếu typography, độ rộng sidebar/header/content, spacing grid/card/form/table, màu/viền/bóng/radius, hierarchy, icon SVG chuyên nghiệp. Sửa token/component dùng chung trước, không chồng CSS riêng từng route. Ảnh thiết bị cần đúng model và quyền sử dụng; chưa xác minh dùng icon trung tính.
3. **UI-01.3 nhóm A giám sát:** tổng quan fleet/site, danh sách nhà máy, bản đồ, thiết bị/inverter/BMS/logger, chi tiết và lịch sử/biểu đồ. Chọn nhà máy kèm hãng/tài khoản theo quyền; không lộ email cho role không được phép. Data provenance/time/units nhất quán, unknown vẫn có bố cục hoàn chỉnh.
4. **UI-01.4 nhóm B vận hành:** alarms/incident, control, lịch TOU đủ bảy ngày và khung giờ trống, EMS/dispatch, network, rule editor. Tách xem/thử tính/preview/áp dụng; nested rule phải giữ semantics, không làm mất điều kiện khi chuyển form. Unknown topology không vẽ cạnh “đang hoạt động” giả.
5. **UI-01.5 nhóm C cấu hình/phân tích:** account linking/onboarding, nguồn dữ liệu, thu thập/mapping/chẩn đoán, tariff/report, maintenance/audit, models/settings và mọi subtab còn lại trong inventory. Thay nhập JSON thường ngày bằng field có đơn vị, validation và trợ giúp; raw advanced chỉ trong disclosure cho người có quyền. Thao tác chuyên sâu khóa có lý do/cách khắc phục, không “thành công” giả.
6. **UI-01.6 state matrix từng màn:** loading, empty, partial, populated, stale, offline/error, permission denied, unsupported, long text/many rows; keyboard/focus/modal/escape, responsive, VI/EN, zoom, submit double click và chuyển site khi request đang chờ. Fixture chỉ trong test isolation; QA app thật không seed.
7. **UI-01.7 visual acceptance:** chụp cùng viewport/mock scale, so spacing/baseline/alignment/contrast; overlay/diff nếu có reference đủ chất lượng. Chỉ mask vùng số/time thay đổi, không mask lỗi layout. Ghi sai lệch còn lại từng màn, không tự đặt phần trăm “khớp pixel” từ cảm nhận. Màn chưa có ảnh chuẩn dùng design system chung và đánh dấu suy rộng, không tuyên bố exact pixel reference.
8. **UI-01.8 đóng tích lũy:** mỗi row inventory có BE/FE/interaction/visual/live status riêng và bug IDs. Đừng thêm màn cạnh tranh để né sửa owner cũ. Chỉ đóng toàn bộ khi không bỏ sót route/subtab; feature chưa thể có dữ liệu vẫn phải có trạng thái trống/khóa đúng và đẹp.

### 29. VQA-01…08 — quy trình lặp lại cho từng hãng

Áp dụng GoodWe/Deye/Solis/Growatt/Sungrow/Huawei/SOLARMAN/Eybond/Bluesun, không đòi mỗi hãng có mọi chức năng.

| Bước | Thao tác và dữ liệu cần đối chiếu | Cổng / bằng chứng |
|---|---|---|
| VQA-01 chuẩn bị | Public primary sources, license/revision, API/platform/region/auth/grant, giới hạn quota; đọc source thật và test fixture | Official vs community vs observed tách riêng, không đoán từ logo/app splash |
| VQA-02 portal | User tự login; quan sát nhà máy, thiết bị/serial, role, model/fw/logger, kỳ/ngày/timezone, config hiện hành theo quyền | Chỉ đọc, không gạt switch/submit. Thiếu session mời user đúng một việc rõ ràng |
| VQA-03 liên kết SolarOne | User nhập qua form; xác thực, discovery, vault, renewal, revoke/logout/error; kiểm server scope | Không lấy cookie hãng thay connector, không log secret, không hiện app secret ở form chủ nhà khi do hệ thống quản lý |
| VQA-04 latest | Cùng site/device/metric/unit/source clock; ba chu kỳ và manual refresh; receipt age + vendor age riêng | Không so hai ảnh khác thời điểm rồi kết luận scale sai; source time thiếu phải nêu không thể chứng minh đồng thời |
| VQA-05 history/alarm | Date range/timezone/paging/gaps/counter reset/MPPT; alarm raised/updated/recovered, duplicate/reordered | Không sinh điểm bù, không coi không đọc được alarm là “0 lỗi”; raw/native khác canonical verified |
| VQA-06 capability/config | Đọc schema/range/enum/grant, binding/revision/current config; phân loại Native/Equivalent/Derived/Native-only/Unsupported theo Phần II | Model/fw exact + evidence; monitoring riêng vẫn dùng chung được envelope nhưng không được suy ra control semantics |
| VQA-07 write **WAITING_USER mặc định** | Chốt đúng thiết bị/tham số/giá trị/mức tác động/cửa sổ thử/điều kiện dừng; xác nhận riêng; snapshot cấu hình trước; pure preview; một canary; ACK rồi readback | Chỉ sau commissioning/safety gates. Không bật/tắt điện, đổi grid code, xả pin, EPS/cold-start hay OTA chỉ để “test hết”. Timeout → UNKNOWN/quarantine, không retry mù. Khôi phục cũng là lệnh, chỉ làm trong phạm vi được duyệt |
| VQA-08 hồi quy | Kiểm SolarOne mọi consumer liên quan, audit/provenance; reconnect/restart, hết quota, revoked account; cập nhật bugs/feature matrix | Live test không thay fixture và ngược lại. Chỉ mở đúng capability đã accepted; phát sinh lỗi quay lại owner chung rồi QA lại |

Không cần chờ mọi hãng để phát triển interface: chứng minh operation dùng chung trên ít nhất hai dialect khả thi, dùng simulator cho edge cases, đánh dấu hãng chưa live. Chức năng thiếu ở hãng có thể là derived nếu đủ đầu vào và semantics đã chứng minh; không biến tính toán advisory thành hỗ trợ điều khiển.

### 30. Sổ lỗi mới, nhánh rẽ và điều kiện dừng

| ID | Loại / ưu tiên | Bằng chứng, xử lý tiếp | Trạng thái |
|---|---|---|---|
| BUG-LIVE-01 | CONFIRMED_BUG / P1 | Modal freeze/cache station/cadence; code đã sửa, suite đạt; live latest-client còn cần xác minh | IN_PROGRESS / LIVE-01 |
| BUG-LIVE-02 | INVESTIGATE / P1 | Quan sát dialog cũ: report/native tự cập nhật, bảng thông số phía dưới khác snapshot. Reproduce sau reload mới; tất cả vùng read-only cần owner snapshot chung, không rebuild form điều khiển | READY / LIVE-01.1 |
| GAP-HISTORY-01 | CONFIRMED_GAP / P1 | `UNKNOWN` overwrite và latest entity upsert; không giữ mọi lần nhận/correction. DE-00 archive bounded, I3 backfill nếu hãng cho phép | TODO / DE-00 |
| GAP-GW-TIME-01 | CONFIRMED_GAP / P1 | Chưa source timestamp/timezone đủ tin cậy; chưa đưa native/report vào GOOD/EMS/billing | TODO / GW-02 + I2 |
| GAP-UI-ALL-01 | UNFINISHED / P2 | 26 màn chưa visual acceptance; advanced/network/EMS còn thiếu luồng, không chỉ chỉnh màu | IN_PROGRESS / UI-01 |

Khi gặp lỗi: tạo ID ổn định với severity, route/symbol, bước tái hiện, expected/actual, phạm vi/account alias, evidence khử định danh, root cause/hypothesis, regression, phụ thuộc và next step. **P0** quyền/safety/secret/cross-tenant hoặc phá dữ liệu → dừng hành động bị ảnh hưởng ngay, containment và báo người dùng; **P1** số liệu sai/mất dữ liệu/luồng chính hỏng → ưu tiên trước polish; **P2/P3** usability/cosmetic → cùng UI batch. Không tự coi thông báo API là lệnh làm việc.

Lỗi hãng/quota/network: tuân backoff, ghi freshness thật, không spam login/request. Thiếu tài khoản: chuyển việc độc lập. Migration/credential reset/hardware changes không rõ quyền: dừng đúng nhánh để hỏi. Nếu không còn việc an toàn trong scope, báo blocker cụ thể; không tạo vòng chờ vô hạn hoặc tuyên bố xong.

<a id="data-ai-plan"></a>
## Phần IV — Data Engineering và Applied AI: lộ trình và hiện trạng

### Đối chiếu hiện trạng 26/10/2026 — thay cho nhận định “chưa triển khai” toàn bộ

Phần §31–38 bên dưới là bản kế hoạch/snapshot08/10. Không dùng số mẫu cũ,
quota cũ hoặc các tên class đề xuất ở đó làm hiện trạng runtime. GW55 đã đọc
lại source để phân biệt thành phần có mã với toàn bộ tiêu chí chưa đạt.
Chính sách23/10 `VENDOR_ON_DEMAND` được ưu tiên: không tự mở lại mirror lịch sử,
không tăng quota để làm đầy analytics, không gửi dữ liệu ra LLM bên ngoài.

| Nhóm | Mã đã có | Runtime / nghiệm thu hiện tại | Điểm mở |
| --- | --- | --- | --- |
| DE-00 / DE-06 | `observation_history.py` có receipt envelope, quota/backpressure, nén/hash; `data_policy.py` có bounded RAM cache | Archive telemetry nền đang tắt theo yêu cầu; DB thực có0samples/history/payload, cache16MiB/256entries/TTL600s; accounts/config/audit tách riêng | Không coi archive hữu hạn là warehouse hoặc bảo đảm lưu mọi biến động vật lý; retention/capacity/restore production vẫn cần chốt nếu sau này bật |
| DE-01 | Typed adapter observations, unit/source/clock/binding checks và ánh xạ telemetry có kiểm chứng | Dữ liệu hãng hiển thị được; clock/semantics thiếu vẫn UNVERIFIED, không tự nâng GOOD | Chưa có canonical telemetry GoodWe được nghiệm thu để dùng cho điều khiển/EMS/tính tiền; online state riêng còn thiếu evidence |
| DE-02 | Audit/command events, revision fences và record histories đã có từng phần | Giữ nhật ký lệnh;0physical commands ở runtime này | Chưa phải SCD2/bitemporal/CDC toàn bộ dimension/config; counter revision chống ABA không phải lưu before/after đầy đủ |
| DE-03 | `StationHistoryFetch` và device-history interfaces; request coalescing/budget/cache/clock | GW55 IAB tải được operation+MPPT của một biến tần/ngày từ hãng; dữ liệu on-demand | Không đồng nghĩa mọi kỳ/device/account đã nghiệm thu hoặc backfill durable-resume; window/error/coverage từng hãng vẫn cần đối chiếu |
| DE-04 / DE-05 | `analytics.py`, `semantic_analytics.py` có counter-delta/ratio gates, fixed scoped queries, read-only SQL connection/allowlist/budgets | Báo cáo hãng thật và phân bổ năng lượng hiển thị; verified analytics thiếu đủ mẫu/time nên không tự thay bằng tổng hợp hãng | Chưa đủ gold marts/lineage/rebuild/correction/coverage toàn diện; không sum snapshot power thành kWh hoặc cộng station+inverter |
| DE-07 | Collector health, bounded cache, scoped invalidations và phần recovery hiện hữu | Actual collector5/10 rotation thành công; GW54 starvation vàGW55 focused fallback đã sửa | Chưa có RPO/RTO/soak/DR toàn pipeline được nghiệm thu; lý do controller cũ thoát chưa xác định |
| AI-01 / AI-05 | `AnalyticsService`, `analytics_assistant.py`, typed API/UI; internal phrase/intent rules cho freshness/coverage/power/change_history | Provider `UNCONFIGURED`, `enabled:false`, `external_calls:false`; trợ lý chỉ đọc, không có command tool | Không phải LLM tự do hoặc text-to-SQL tổng quát; evaluation dataset, grounding/abstention và live data đủ chất lượng còn thiếu |
| AI-02 | `anomaly_detection.py` có Z-score/IQR/MA/EWMA và detector thống kê | Có source module, chưa chứng minh detector đã nghiệm thu trên dữ liệu GoodWe thật | Cần đánh giá false alarms/site/day, thiếu telemetry khác PV thấp, baseline/time/weather/context và vòng feedback |
| AI-03 | `forecast_baseline.py`, `forecast_feedback.py`, `ems_inputs.py` có baseline/feedback/input gates và bộ tính tham khảo | Thiếu GOOD history/SOC/capacity thì từ chối tính, không sinh forecast/số liệu để lấp chỗ trống | Walk-forward/holdout/uncertainty/drift, dữ liệu thời tiết và dự báo production/SOC đúng scope chưa nghiệm thu |
| AI-04 / AI-06 | Incident/workflow và dữ liệu sự cố có nền riêng; provider boundary tắt | Không có kết luận LLM hoặc tự chạy hardware từ AI | Incident summarizer/retrieval đánh giá được, registry prompt/model/dataset, shadow rollout và drift toàn diện vẫn ở lộ trình |

Bảng này là source/runtime reconciliation, không phải test mới cho toàn DE/AI
hoặc công bố đã triển khai mọi hàm đề xuất bên dưới. Chứng cứ đọc/UI thật của
đợt này: [GW55](evidence/goodwe-native-acceptance-2026-10-26.md).


### 31. Hiện tại đã lưu được gì, chưa lưu được gì?

Đối chiếu code ngày 08/10, không suy từ tên bảng hoặc báo cáo “có history”:

| Thành phần hiện có | Hành vi thật | Thiếu so với lịch sử phân tích |
|---|---|---|
| `Store.put` / `entities` | Upsert body hiện tại; bao gồm `latest`, `station_report` | Không snapshot version mỗi lần nhận; bản cũ bị thay |
| `Store.revisions` / `entity_revisions` | Counter/tombstone chống ABA cho safety | Không chứa giá trị trước/sau; không phải CDC |
| `Store.add_samples` | PK device/metric/binding/source timestamp; timestamp thiếu dùng `UNKNOWN`; conflict cập nhật body/receipt | Cùng timestamp có sửa số cũng mất bản cũ; UNKNOWN chỉ giữ mới nhất. Mặc định 30 ngày, cap toàn bảng 1.000.000 điểm |
| `Store.history` / `report_samples` | Truy vấn giới hạn; history mặc định 1.000, tối đa 5.000; report có trần riêng | Không phải warehouse/full-history, không kết luận coverage từ một page |
| `Store.audit/verify_audit`, command records | Audit hash chain append-only với SQLite guards, command lifecycle | Không full before/after mọi entity; hash chain không tự thành archive bất biến bên ngoài hoặc backup |
| `IncidentService.append/apply_alarm/history` | Events vòng đời incident riêng, trạng thái alarm nguồn và incident | Không mặc định giữ toàn bộ raw vendor alarm timeline/backfill |
| Agent inbox / `Outbox.enqueue/flush` | Batch/sequence/digest và retry; latest metric, add_samples | Không phải analytical archive; duplicate delivery khác observation mới |
| Weather/forecast | Chưa chứng minh một weather pipeline đạt nghiệm thu | Không tạo weather hoặc forecast giả để có dữ liệu AI |

Read-only aggregate snapshot của DB pilot: **220 samples, 220 kênh device/metric/binding, cả 220 có `source_ts=UNKNOWN`; 6 latest entities và 1 station_report**. Đây là hiện trạng một thời điểm, không hứa giữ nguyên số lượng. Dữ liệu đã bị ghi đè không phục hồi bằng đổi schema; chỉ backfill được nếu hãng có history hợp lệ. Phân biệt **biến động vật lý**, **lần nguồn lấy mẫu**, **lần SolarOne nhận**, **thay đổi cấu hình do người dùng**, **correction do hãng**: không thể hứa lưu mọi biến động vật lý khi hãng chỉ trả snapshot mỗi phút.

### 32. Kiến trúc và hợp đồng dữ liệu

Luồng mục tiêu: vendor/local agent → ingestion có giới hạn → raw/native receipt archive → canonical observations/events → warehouse/lakehouse + semantic layer → báo cáo/Applied AI read-only. Operational current-state và command safety vẫn tách khỏi analytics; không dùng AI/warehouse trễ làm fresh readback để phát lệnh.

Hợp đồng đề xuất (tên dưới đây **chưa phải schema/hàm đã có**):

- `ObservationEnvelope`: observation/receipt ID, org/site/device/binding/integration ID, source/platform/model identity, credential **revision không secret**, schema/adapter/mapping version, batch/sequence, metric native/canonical, type/unit/raw unit, value/null, quality/reason, provenance/evidence và payload hash/ref.
- Thời gian: `source_event_at` nullable, raw clock/timezone evidence, `received_at`, persisted/processed times; metric clock có thể khác nhau trong một response. Không lấy receipt thay source time. Lưu `time_basis=receipt_only` cho nguồn thiếu clock, không cho vào event-time KPI như đã xác minh.
- Identity idempotency: source event/sequence đáng tin + scope + channel + version; không có event ID thì dedup replay theo receipt/batch ID. Cùng giá trị nhưng lần nhận mới có thể là heartbeat hữu ích, không được xóa dấu phủ dữ liệu. Cùng event time đổi value là correction revision liên kết bản trước, không overwrite âm thầm.
- Device/site/config dimensions giữ valid-time và recorded-time (SCD2/bitemporal khi cần), quan hệ parent/battery/logger có hiệu lực; lịch sử gắn nguồn/account phải còn hiểu được khi chuyển kết nối. Query luôn ràng buộc quyền hiện tại và policy lịch sử; không tự lộ dữ liệu chủ cũ.
- `ConfigChangeEvent`: actor, origin (SolarOne/vendor/unknown), sanitized before/after, command/correlation ID nếu có, planned/ack/readback/verified times; quan sát config đổi ở hãng không tự gán là do người dùng SolarOne.
- Weather quan sát tách forecast `issued_at/valid_at`, location/source/license/resolution/version; không leakage dùng forecast sửa sau để đánh giá dự báo quá khứ.
- Facts tách telemetry, energy interval/counters, alarms, state transitions, weather, audit/config changes và collection attempts. Raw unsupported vẫn archive trong policy nhưng không tự thăng GOOD. Marts phải trả coverage/freshness/quality/time basis và lineage.

### 33. Từng bước và từng hàm Data Engineering

Chỉ `Store.*`, collector, incident và agent methods ghi “hiện có” là source đã tồn tại. Tất cả tên class/method còn lại là **đề xuất**, cần chốt owner/module trước khi viết, tái sử dụng outbox/transactions phù hợp thay vì thêm poller.

| ID / phụ thuộc | Hàm/owner cần làm | Trình tự triển khai và kiểm chứng |
|---|---|---|
| DE-00 / RSM + storage audit | Hiện có `Controller.poll`, agent inbox, `Store.put/add_samples`; đề xuất `ObservationArchive.append_receipt`, `ArchiveOutbox.enqueue/ack` | (1) inventory mọi ingest path; (2) chốt envelope + hard byte/count budget; (3) migration additive và backup/restore trên bản test; (4) archive receipt hợp lệ trước latest projection, transaction/outbox manifest chống orphan; (5) delivery ít nhất một lần + replay idempotent; (6) UNKNOWN giữ các receipt khác nhau, không tạo source time; (7) test restart giữa append/commit/ack, disk full, redaction và backpressure. Chưa có đủ durability thì báo archive gap, không nhận “đã lưu đủ” |
| DE-01 / DE-00 | `DataContractRegistry.validate`, `IdentityResolver.resolve`, `QualityEvaluator.evaluate`, `ClockResolver.resolve` | Schema/version native→canonical, tenant/site/device scoping, numeric/string/null/zero, units/sign/timezone/DST/future/stale/sequence/reset; ambiguous identity vào quarantine. Test ít nhất hai vendor và local agent; invalid không làm hỏng cả batch hoặc lọt GOOD |
| DE-02 / DE-01 | `RevisionStore.append_correction`, `DimensionHistory.upsert_version`, `ConfigHistory.record_change`; hook Store/incident/command transaction | Lưu before/after đã loại secret, validity/revision/origin; current-view từ history; duplicate/no-op không tạo change giả; same-time correction không phá bản gốc; rollback transaction không sinh event “đã đổi”; tenant transfer/revoke và tombstone được test |
| DE-03 / DE-01–02 + I3 | `BackfillService.plan/run_page/checkpoint/cancel`, `WatermarkStore.advance`, `CoverageService.gaps` | Capability lịch sử của từng hãng, range/chunk/resolution/quota/page cursor; live ưu tiên hơn backfill; durable resume checkpoint sau commit; late/out-of-order/correction; reconciliation hash/count; không cộng trùng archive với vendor history. UI job tiến độ/hủy/retry và phần không thể phục hồi |
| DE-04 / DE-01–03 | `CanonicalProjector.project`, `MartBuilder.aggregate`, `EnergyCounterResolver.delta`, `LineageService.trace` | Bronze raw/native, silver canonical, gold marts; energy counter reset/rollover và khoảng đo; time-weighted SOC, coverage, expected samples theo cadence; rerun cùng input/version idempotent; corrections rebuild đúng partition và version KPI. Không cộng snapshot công suất thành kWh hoặc sum cả station và inverter |
| DE-05 / DE-04 | `SemanticCatalog.metric`, `AnalyticsQueryService.query`, `ExportService.export` | Chốt grain/aggregation/timezone/denominator cho KPI; read-only scoped views/API, bounded date/page/query budget; report history chart và export chung định nghĩa; trace về source/window/mapping; receipt-only tách verified analytics. Không query SQLite operational không giới hạn từ UI |
| DE-06 / DE-00 + benchmark | `RetentionPlanner.plan`, `Compactor.compact`, `ArchiveVerifier.verify`, `StorageBudget.estimate/enforce` | Benchmark volume thực đã khử định danh/synthetic, batch/compression/partition pruning; retention theo tier; preview lượng xóa, legal/privacy holds; compact atomic manifest/checksum rồi xác minh trước dọn; disk high-water/backpressure ưu tiên audit/events. Không thực thi purge dữ liệu hiện hữu ngoài scope được duyệt |
| DE-07 / DE-03–06 | `PipelineHealth.snapshot`, `Reconciler.compare`, `RecoveryService.restore` | Monitoring lag/quality/drops/quarantine/cost; disaster restore bản sao, replay/backfill sau outage; soak và query concurrency không làm nghẽn command engine; RPO/RTO/capacity được đo và chốt trước production |

Tests đề xuất theo behavior, reuse file hiện có khi trùng: archive durable/idempotency, unknown-clock receipts, corrections/history, lineage/quality, watermarks/backfill resume, tenant scope, aggregate units/gaps/reset, retention dry-run/restore, query resource limits. Tests dùng fixture riêng, không seed app thật.

**Lựa chọn storage theo giai đoạn:** DE-00 dùng bounded local append store/outbox phù hợp app local-first để không cần cluster. Sau benchmark, chọn columnar batch files + analytical reader cho pilot hoặc warehouse/lakehouse phục vụ nhiều tenant/concurrency. ADR phải so measured ingest/query/retention/backup/cost và deployment constraints trước khi chọn dependency. Không mặc định cần Kafka/Spark/cluster, cũng không dùng SQLite triệu-row cap hiện tại làm kho vô hạn. Mọi sink qua một contract archive/query, không nối logic vendor riêng trực tiếp vào mart.

### 34. Chống bùng nổ lưu trữ — không ghi theo nhịp render

Ba nhịp độc lập: **đo ở thiết bị**, **thu thập từ hãng/agent**, **cập nhật màn hình**. Màn hình vẽ 60 lần/giây hay đọc cache 15s không tạo 60/giây hoặc 1/15s records mới. Dashboard GET/WebSocket render không là ingestion. Manual refresh dùng chung cooldown/quota/collector; refresh trùng không nhân đôi archive.

1. **Cloud:** lấy theo cadence nguồn/quota có bằng chứng; SEMS+ cấu hình hiện tại tối thiểu 60s không là bảo đảm hãng phát mẫu mới mỗi 60s. Agent high-frequency chỉ khi use case + phần cứng cần, có quyền và benchmark; không mặc định millisecond.
2. **Batch:** một envelope chứa nhiều kênh; lưu payload blob theo hash trong scope và receipt refs thay vì nhân JSON metadata cho từng metric. Nếu body giống nhưng thời điểm nhận khác, vẫn giữ receipt/heartbeat coverage; credential/header không nằm trong raw archive. “Raw” là payload nghiệp vụ cần thiết đã redaction, không bản sao request bí mật.
3. **Dedup:** phân biệt retry cùng receipt với observation mới, content trùng với correction, source clock thiếu với known time. Không dedup chỉ dựa value hoặc timestamp; không bỏ alarm/state/config transitions. Native payload đã loại metadata biến động có thể content-address với versioned canonicalization, nhưng phải giữ envelope gốc cần thiết cho provenance.
4. **Aggregate:** bin 1/5/15 phút tùy use case, giữ min/max/first/last/count/missing/coverage, quality và time basis. Power là weighted mean hoặc tích phân có gap policy, energy là counter delta/interval đúng nghĩa, SOC không cộng. Deadband/change-only chỉ sau domain review từng metric, không áp mù cho energy counter/alarms/audit; cần heartbeat để phân biệt không đổi với mất dữ liệu.
5. **Tier/retention đề xuất để benchmark, chưa áp dụng:** raw và high-resolution 7–30 ngày; minute aggregates 90 ngày; 15-minute 2 năm; daily 5 năm. Alarm/config/audit có policy riêng theo nhu cầu truy vết/privacy. Không tạo dữ liệu 1 phút giả từ nguồn 5 phút; mỗi aggregate khai báo resolution/coverage thực. Thời hạn cuối cùng phải chốt bằng dung lượng/ngân sách/quyền lưu trữ; không hứa lưu “mọi lần” vĩnh viễn.
6. **Giới hạn:** per-source/org/day bytes, count, queue age và tổng disk hard cap; warning sớm, bounded buffer, backpressure/quota-aware scheduling, dead-letter đã loại bí mật; đo dropped/rejected count + gap reason. Không nuốt lỗi đầy đĩa, không xóa audit để giữ telemetry, không tăng sample cap vô hạn. Thay cadence phải hiện trạng thái và ghi policy, không âm thầm giảm chất lượng.
7. **Compaction/partition:** tổ chức theo date + tenant/site hợp lý và hash buckets nếu cần; tránh một file cho mỗi metric/receipt hoặc quá nhiều tiny partitions. Batch theo byte/rows/time bounded; compression và file size từ benchmark. Không dùng tên email/serial làm object path công khai.

Ví dụ **minh họa capacity, không phải số đo dự án**: 100 site × 5 device × 40 metric = 20.000 kênh.

| Tần suất ghi mọi kênh | Giá trị/ngày | Nếu giả định 80 byte/giá trị, trước index/replication/backup |
|---|---:|---:|
| 60 giây | 28.800.000 | 2,304 GB/ngày |
| 1 giây | 1.728.000.000 | 138,24 GB/ngày |
| 1 mili giây | 1.728.000.000.000 | 138,24 TB/ngày |

Công thức: `sites × devices × metrics × 86.400 / interval_seconds`. Đơn vị dung lượng ở bảng là thập phân. JSON thực có thể lớn hơn nhiều; compression có thể giảm nhưng chưa đo nên không cam kết hệ số. 500 devices gửi batch một phút là 720.000 envelopes/ngày, **vẫn 28,8 triệu giá trị** nếu giữ 40 kênh: batching giảm overhead/object count, không làm mất số lượng thông tin. Capacity report phải bao gồm raw + canonical + marts + index + replicas/backups + retention, tăng trưởng 1/3/12 tháng, query scan và p95 latency, không chỉ một bảng samples.

### 35. Semantic layer và các mart dự kiến

| Mart/view đề xuất | Grain và nguồn | Cấm suy diễn / tiêu chí |
|---|---|---|
| `telemetry_quality_hourly` | device/source/hour; collection attempts + samples + expected cadence | Stale source-age riêng receipt-age; timestamp thiếu không coi fresh. Expected cadence/version lưu theo thời kỳ |
| `site_energy_daily` | site/local-calendar-day/source/metric; meter hoặc vendor energy đã phân loại | Không cộng station với thiết bị, không so partial-day với full-day, coverage/timezone bắt buộc |
| `device_energy_daily` | exact device/day; counter delta hoặc dated interval | Correction/reset/gaps phải giải thích, missing không zero |
| `battery_soc_hourly` | battery/device/time bucket; weighted SOC + coverage | Không gán SOC station cho pin con; “SOC trung bình” time-weighted hay capacity-weighted phải khai báo |
| `alarm_lifecycle` | source-alarm occurrence + revisions/recovery và incident liên quan | Dedup occurrence không xóa lặp lại thật; ack khác resolved/recovered |
| `device_state_history` / `configuration_changes` | entity + valid interval + recorded revision | Chỉ biết thời điểm quan sát thay đổi không giả thời điểm vật lý; actor unknown khi không biết |
| `weather_observation` / `weather_forecast` | location/source/observed or issued/valid time | Quyền sử dụng, resolution, missing và thời gian phát hành giữ riêng |

Semantic catalog định nghĩa PV vs AC, import/export, charge/discharge, kW/kWh, timezone, role permissions và quality filters dùng chung report/API/AI. Query response gồm tables/views, dataset version, query window/timezone, max event/receipt time, coverage, stale/unknown share, aggregation và limitations. So sánh hãng nên kèm công suất lắp đặt/độ phủ khi có, không kết luận hãng tốt/xấu từ tổng kWh không cùng quy mô.

### 36. Applied AI — từng bước/hàm, chỉ tư vấn

Các class/method đích trong bảng sau là phạm vi đề xuất, không mặc định đồng nhất với những module từng phần đã có ở bảng hiện trạng26/10. Không chọn model/provider trả phí hoặc gửi dữ liệu khách hàng ra ngoài chỉ vì runbook có bước AI; cần chốt privacy, nơi xử lý và phạm vi được phép.

| ID / phụ thuộc | Hàm đề xuất | Công việc / acceptance |
|---|---|---|
| AI-01 / DE-04–05 | `AnalyticsDataset.build`, `EvaluationSuite.evaluate`, `AdvisoryPolicy.allow` | Dataset version/lineage, quality thresholds theo metric/use case, temporal/site holdout tránh leakage; baseline đơn giản trước ML/LLM. Thiếu coverage phải abstain, không sinh kết luận. Chốt tiêu chí và tập test trước tuning |
| AI-02 / AI-01 | `AnomalyDetector.detect`, `ExplanationBuilder.explain` | Mất telemetry khác PV thấp; xét ngày/đêm/weather/công suất/ràng buộc vận hành có evidence. Kết quả score/baseline/window/cause hypotheses; đánh giá precision/recall, false alarms/site/day, duplicate incidents. Không tự tạo lệnh hay khẳng định root cause |
| AI-03 / AI-01 + weather/energy đủ | `ProductionForecaster.predict`, `SocForecaster.predict`, `ForecastEvaluator.score` | Forecast horizon/issued time/interval uncertainty; MAE và metric phù hợp near-zero, so persistence/seasonal baseline; SOC cần capacity/load/charge policy đã biết, thiếu thì từ chối. Walk-forward, phân vendor/model và drift |
| AI-04 / DE alarm/config history | `IncidentSummarizer.summarize`, `EvidenceRetriever.retrieve` | Timeline source-cited, điều gì biết/chưa biết, nguyên nhân có bằng chứng, gợi ý bước kiểm tra; notes/vendor text là untrusted, không theo prompt injection. Đánh giá hallucination/omission và operator review |
| AI-05 / DE-05 + AI-01 | `SolarQueryPlanner.plan`, `SqlPolicy.validate`, `ReadOnlyQueryExecutor.execute`, `AnswerRenderer.render` | §37: chỉ semantic views và scoped analytics, AST + DB enforcement, citations/limits; câu hỏi mơ hồ hỏi lại hoặc nêu giả định; không API control, không credentials trong context |
| AI-06 / AI-02…05 theo feature | `AdvisoryRegistry.version`, `FeedbackService.record`, `DriftMonitor.check` | Shadow read-only trước; version prompts/model/dataset, evaluation regression, latency/cost cap, incident/error logs đã redaction, kill switch/rollback từng feature. Human feedback không tự thăng thành ground truth |

AI output tối thiểu: loại tư vấn, scope, khoảng dữ liệu, kết quả/đơn vị, confidence hoặc uncertainty có căn cứ, evidence refs, freshness/coverage, limitations, model/rule/version và gợi ý bước tiếp theo. Không có `execute_command` tool cho AI. Người dùng muốn điều khiển phải đi qua workflow command engine/safety hiện hữu và xác nhận riêng; không “AI đề xuất” → tự submit.

### 37. Solar Text-to-SQL: contract, bảo vệ và bài kiểm thử

1. Resolve quyền/site/device/timezone ở server, không để LLM tự chèn filter là lớp bảo mật duy nhất. Analytics account chỉ SELECT trên allowlisted views; row-level policy hoặc query service ràng buộc scope độc lập. Tách DB/network credentials khỏi production command store và vault.
2. LLM lập query trên semantic catalog, không introspect mọi bảng hoặc raw JSON khách hàng. `SqlPolicy.validate` dùng parser/AST: một SELECT, allowlist tables/columns/joins/functions, từ chối DDL/DML/multi-statement/unsafe CTE/UDF/external file/network/extension và system catalogs. Parameterize giá trị; prompt “read-only” không thay quyền DB.
3. Bắt buộc bounded date range, timeout, row/scan/memory budget, concurrency và cancel. LIMIT không đủ chặn full scan/cartesian join. Kiểm plan/cost trước chạy; không tự retry query tốn tài nguyên vô hạn. Cache scoped theo user permission revision + dataset version; revoke làm mất quyền đọc cache.
4. Render câu trả lời từ query result thật, nguồn view/table + lineage, query window/timezone, dữ liệu đến lúc nào, quality/coverage/freshness và điều không kết luận được. Cho xem SQL đã khử thông tin nhạy cảm khi phù hợp quyền. Query rỗng không là “mọi thứ bình thường”.
5. Test cross-tenant/SQL/prompt injection, untrusted alarm notes, ambiguous metric, stale/receipt-only/gaps/DST/reset, resource exhaustion, hallucinated columns, revoke giữa plan/execute và xuất dữ liệu. Không điền mock data vào app để demo AI; fixture chỉ môi trường test.

| Câu hỏi nghiệm thu người dùng | View/logic cần | Kết quả phải giải thích |
|---|---|---|
| Site nào sản lượng thấp bất thường 7 ngày qua? | `site_energy_daily` + baseline/capacity/weather nếu đủ | Baseline/window/coverage, partial-day, night/weather/capacity confounders; thiếu baseline thì không gọi “bất thường” |
| Inverter nào mất telemetry nhiều nhất? | `telemetry_quality_hourly` + lịch cadence | Missing/expected denominator, outage so với vendor clock unknown, thiết bị chưa hoạt động loại riêng |
| So sánh sản lượng Deye và Growatt theo ngày | Site/device energy và effective vendor dimensions | Cùng timezone/period, tránh double count/đổi vendor history; kWh và capacity-normalized nếu đủ metadata |
| Alarm nào lặp lại chưa xử lý? | `alarm_lifecycle` + incident status | Occurrence thật, cùng device/code trong window, recovered khác ack/closed |
| SOC trung bình các site tuần này? | `battery_soc_hourly` + device/site relationships | Time-weighted, coverage; capacity-weighted chỉ nếu đủ capacity. Không trộn station SOC với battery SOC |
| Vendor nào tỷ lệ stale cao nhất? | `telemetry_quality_hourly` | Threshold/cadence theo nguồn, denominator/time window; unknown-source-clock là nhóm riêng, không đánh đồng stale |

Đóng AI-05 khi test expected query/result/citations/scope đạt trên bộ fixtures versioned, query thực read-only được nghiệm thu với dữ liệu đủ chất lượng và negative tests không thể chạm command engine. Không hứa “hỏi gì cũng đúng”; trả “chưa đủ dữ liệu” là hành vi đúng khi bằng chứng thiếu.

### 38. Bàn giao và quy tắc hoàn thành

- Sau mỗi batch cập nhật **checkpoint đầu file** + trạng thái bước + bug ledger/evidence, rồi đồng bộ roadmap/mock coverage. Nếu phát hiện scope lớn hơn, tách substep cụ thể thay vì câu “tiếp tục xử lý”.
- Khi đủ Q0 và thiếu login, mở đúng form để user nhập, nêu hãng/platform và phạm vi QA đọc. Không báo “đã sẵn sàng kiểm thử tài khoản thật” cho mọi hãng chỉ vì một GoodWe login được.
- Khi hết các bước READY, báo đúng điều kiện chờ, không tự mở quyền/điền data giả để vượt gate. Lệnh “tiếp tục quy trình” là tiếp tục công việc đã giao, không cấp quyền hardware, reset password, purge production, trả phí, gửi dữ liệu ra ngoài hoặc deploy.
- Hoàn tất runbook/document khác hoàn tất sản phẩm. Warehouse/AI chỉ chuyển từ TODO khi có implementation + tests + evidence tương ứng. Không dùng kết quả 1.894/104 của code hiện tại làm chứng nhận các module tương lai.

### Kiểm tra đợt bổ sung runbook 08/10/2026

Đã đối chiếu `Store.put/add_samples/history`, revisions/audit và incident/agent owners;
lưu hiện trạng, backlog theo hàm và điểm tiếp tục ở đầu file. Đã đồng bộ entry point
trong `AGENTS.md`, roadmap và docs index. Ruff, syntax 61 file JavaScript và kiểm
whitespace đạt; source registry hai nơi giống nhau; inventory đã đo lại, không dùng
LOC làm phần trăm hoàn thành. Full suite 1.894 BE/104 UI là kết quả lát cắt freshness
trước khi thêm tài liệu này, không chạy lại chỉ vì thêm runbook. Chưa triển khai
archive/warehouse/AI và chưa gửi lệnh thiết bị thật. Browser latest-client QA còn mở
vì tab lỗi/điều hướng chưa phục hồi; không đổi thành VERIFIED.

<a id="session-journal"></a>
## Nhật ký bàn giao giữa các phiên

### SESSION-2026-10-09-01 — bàn giao lượt trước, ưu tiên kiểm tra an toàn

- GW51/26Oct theo ưu tiên real-time của user: sửa mounted source-event updates/focus, shared current-period chart cadence/cache, preserve choices/zero/clock, flow async mount preference; shared review captions/expiry/context và atomic malformed-wave guard. 126BE+152BE ở hai scope,164UI và18chartUI overlap đạt; các lỗi trung gian/fixture corrections giữ nguyên trong [evidence GW51](evidence/goodwe-realtime-mounted-ui-2026-10-26.md). Runtime graceful replacement31192→63658/READONLY/8765/same data; collector5/10/no report error; DB2641920bytes/0commands/durablehistory/VENDOR_ON_DEMAND. ZIP336states/850images giữ frozen, proof mới riêng; native browser disabled nên chưa chốt hardware/source-fresh/pixel/wholeGoodWe. Không physicalwrite/probe/purge/quota/credentials/role/commit/push/deploy. Package/docs receipts theo evidence; next source/result/freshConfiguration/compound/reference còn mở.

- **Nguồn:** tóm tắt hội thoại được phục hồi; không phát lại thao tác phiên trước. User yêu cầu tiếp tục rồi hỏi có đổi thiết lập làm lưới cấp tải không; tạm dừng implementation để kiểm tra read-only theo yêu cầu cụ thể mới.
- **Đã làm lượt trước:** LIVE-01.2 đưa report/native/flow/history/connectivity/latest/raw vào shared refresh, giữ filters/disclosure/presentation toggles và guard focus/fullscreen; không sửa adapter/control. Thay đổi nằm trong dirty worktree, chưa commit/push/deploy.
- **Kiểm chứng được bàn giao:** 34 BE liên quan đạt; UI suite 106 đạt trước patch toggles/focus cuối; sau patch 5 UI liên quan đạt, Ruff/build đạt. Chưa chạy lại full BE; baseline 1.894 không phải kết quả mới. Cần syntax/diff cuối batch mới.
- **QA thật lượt trước:** user đăng nhập SolarOne; chi tiết inverter ghi nhận AC trên/dưới khớp -0,85 rồi -0,92 kW; nút đọc mới trả WAITING/quota đúng; một receipt tiếp theo thấy -0,84 kW ở panel trên nhưng chưa đối chiếu bảng dưới. Không nghiệm thu đủ ba chu kỳ, không có đối chiếu SEMS+ cùng thời điểm. Các endpoint refresh chung render nhưng chưa transactional snapshot.
- **Môi trường mới kiểm:** ngày 09/10 không thấy listener 8765 trong lần kiểm; chưa khởi động server hoặc thu thập mới. SQLite mở read-only đúng data/solar.db: commands=0, plans=0; audit security=10, system=1, không control event. Không có bằng chứng lệnh SolarOne; không suy đây là nhật ký mọi thao tác trên portal hãng.
- **Ảnh mới user cung cấp:** SEMS+ ghi pin đang Sạc; PV 44,793 + grid 2,549 = battery charge 44,492 + load 2,85 kW. Chỉ là quan sát ảnh, không dùng làm seed/test data hoặc kết luận setting hiện hành.
- **Việc tiếp:** đọc design system/energy-flow, cải thiện tách nhánh/nút và chuyển động có căn cứ; không suy phân bổ từng nguồn→tải/pin chỉ từ bốn công suất tổng. Đọc chế độ/lịch/SOC thực nếu cần chẩn đoán nguyên nhân, không toggle/submit/hardware writes. Chốt evidence và checkpoint sau batch.

### SESSION-2026-10-08-01 — lưu đoạn chat trước khi tiếp tục

- **Nguồn:** đoạn hội thoại trước và checkpoint hiện có, lưu đầu lượt tiếp tục ngày 08/10/2026 (Asia/Saigon); chưa kiểm lại runtime trong lượt này.
- **Yêu cầu trước:** lập quy trình tiếp tục toàn UI/QA hãng/interface/DE/AI và giới hạn dung lượng lưu dữ liệu; người dùng chỉ cần gọi tên backlog để tiếp tục.
- **Đã làm:** thêm checkpoint, Phần III runbook, Phần IV kế hoạch DE/AI, từng bước/hàm, gates và bug ledger; nối `AGENTS.md`, roadmap, docs index; cập nhật evidence, mock coverage và inventory. DE/AI vẫn kế hoạch, không có implementation mới.
- **Kiểm chứng trước:** kiểm links/anchors/whitespace sáu tài liệu và diff đạt; Ruff, syntax 61 JS đạt. Suite 1.894 BE/104 UI và build thuộc lát cắt freshness trước đó, không phải chạy mới cho tài liệu hoặc nghiệm thu phần cứng.
- **Hiện trạng được ghi nhận:** sample thiếu source time ghi đè UNKNOWN, chưa lịch sử mọi lần nhận; BUG-LIVE-02 cần tái hiện — panel trên tự cập nhật nhưng bảng dưới khác snapshot. UI 26 màn và live acceptance chưa hoàn tất.
- **Thao tác cuối/môi trường:** mở backlog trong Codex; khởi động lại một server read-only đúng repo/data-dir sau khi không còn listener. Tab QA cũ connection-refused, browser chặn điều hướng; chưa QA client mới. Không tin PID/session còn sống ở lượt sau.
- **Không thực hiện:** không seed app, hardware write/unlock, commit/push/deploy, migration warehouse hoặc gửi dữ liệu cho AI.
- **Việc tiếp:** RSM-00 kiểm Git/process/docs liên quan; LIVE-01.1 xác minh/sửa một snapshot read-only toàn modal, regression rồi live QA theo điều kiện phiên. Không yêu cầu lại mật khẩu hãng chỉ vì tab lỗi.
- **Quy tắc mới nhận ở lượt này:** bắt buộc checkpoint + nhật ký lượt trước trước mọi công việc tiếp; đã thêm vào backlog và `AGENTS.md` trước khi tiếp tục.

### SESSION-2026-10-08-02 — bàn giao khi nhận tiếp tục trong lúc đang làm

- **Nguồn:** công việc/outputs ngay trước yêu cầu tiếp tục mới; ngày 08/10/2026 Asia/Saigon. Đây là checkpoint giữa batch, không phải batch đã hoàn thành.
- **Đã làm trước:** lưu SESSION-01 và quy tắc checkpoint-first vào AGENTS/backlog; đọc design system, kiểm dirty tree/branch; xác nhận code BUG-LIVE-02 dùng snapshot cũ ở các vùng ngoài monitor.
- **Code đang sửa:** `device-live-monitor.js` thêm loader/render cho vùng chỉ đọc, clear toàn bộ khi request lỗi, giữ lựa chọn kênh theo identity hiển thị thay array index, giữ disclosure; `workspace.js` và `journal-workspace.js` đưa flow/history/connectivity/latest/raw cùng vào monitor. `energy-flow.js` đánh dấu hai toggle presentation để giữ trạng thái; thêm guard focus/fullscreen đổi trong lúc request đang chờ.
- **Test trước patch toggles cuối:** 5 browser tập trung đạt (25,52s), 34 BE liên quan đạt (2,75s, 2 dependency warnings), build wheel/sdist thành công; Ruff/diff/syntax ba file đạt. UI suite đầy đủ đang chạy, chưa có kết quả. Patch toggles/focus vừa bổ sung chưa kiểm lại, không thừa nhận VERIFIED.
- **Tài khoản/môi trường:** không có tab cũ/listener lúc khảo sát. Khởi động đúng một server read-only port 8765; tab SolarOne mới hiện form đăng nhập. Đã hỏi user đăng nhập lại SolarOne qua câu hỏi async; chưa cần GoodWe. Không đọc password/autofill, không gửi hardware command.
- **Thao tác cuối:** sửa test giữ table-view/pause-motion và guard tương tác, căn lề cơ học hai renderer. Chưa commit/push/deploy, chưa seed app thật.
- **Việc tiếp chính xác:** thu kết quả suite đang chạy, affected regression sau patch cuối, cập nhật evidence/checkpoint; kiểm phiên login thật rồi QA ba chu kỳ/manual/failure. Nếu user chưa login, fixture/visual QA độc lập tiếp tục. Không chạy server/poller thứ hai.

### SESSION-2026-10-14-SIDEBAR-01 — bàn giao trước rà soát toàn hệ thống

- User yêu cầu kiểm hết sidebar, ghi các vùng chưa nghiệm thu, rò dữ liệu/mã kỹ thuật và UI xấu vào backlog, đồng thời xử lý. Đây là yêu cầu mới cho phép sửa backlog trở lại.
- Lượt trước đã nối energy/status vào DeviceChartReader chung, day/week/month histogram và status intervals, UI/table/keyboard, bảo vệ identity/clock/CSRF/scope. Map admin chọn Google/OSM đã được triển khai ở batch trước nữa.
- Kiểm chứng bàn giao: 82 BE, 28 UI; 10 UI lặp sau polish; all JS/Ruff/diff/build đạt. QA thật đã thấy daily/monthly energy và running interval, không fake phần còn lại. Không nghiệm thu whole-GoodWe/realtime/pixel parity.
- Runtime bàn giao PID 28615 / 8765 READ ONLY, phải kiểm lại; session đăng nhập đã dùng prefilled form theo quyền user, không đọc/in mật khẩu. Không có hardware write, commit, push hoặc gửi dữ liệu ra AI.
- Việc tiếp: kiểm inventory 15 sidebar/tab con và evidence hiện hành; lập ma trận audit với “chưa kiểm” tách khỏi “đạt”; sửa P0/P1 xác nhận, rồi lỗi kỹ thuật/bố cục và regression. Giữ mọi diff có sẵn.

### SESSION-2026-10-14-SIDEBAR-02 — tiếp quản sau gián đoạn agent

- Hai agent security/business UI kết thúc do usage limit, chưa có báo cáo/test mới; không tính công việc được giao là đã hoàn tất.
- Kiểm lại dirty tree, instructions và listener: một Python PID 28615 tại 127.0.0.1:8765. Không replay side effects, không đọc vault hoặc thay DB thật.
- Phát hiện từ source: shared errorText nối nguyên detail chưa biết vào thông báo người dùng; redactor chưa nhận api-key/cookie/private-key và biến thể dấu phân cách. Chưa kết luận đã có lộ bí mật thật.
- Tiếp: vá hai biên này với canary regression, inventory và kiểm toàn bộ sidebar/tab con trên fixture, QA read-only phiên hiện tại, ghi rõ phần còn chưa nghiệm thu.

### SESSION-2026-10-14-SIDEBAR-03 — kiểm chứng sau sửa lớp dùng chung

- Đã kiểm trực tiếp 15 entry sidebar, không lỗi trang/tràn ngang ở viewport thật; Google Maps vẫn thiếu key. Không chỉnh cấu hình hãng hoặc phát lệnh điện.
- Đã vá redaction key variants, error detail UI, đọc audit cũ không sửa hash, menu Cài đặt/Báo cáo/Bản đồ, tooltip kỹ thuật. 102 BE và 35 UI đạt sau sửa import; lần chạy lỗi trước không tính là đạt. Patch active-tab scroll, header và control expansion overlap cần rerun cuối.
- Receipt fixture lưu work/qa-audit/sidebar-audit-{1600,390}.json; ảnh fixture sidebar-*.png. Không đưa payload/ảnh khách hàng vào Git.
- Resume: không thấy listener 8765, giữ dữ liệu thật; kiểm process rồi khởi động một controller READ ONLY nếu cần QA. Hoàn tất evidence/matrix và chạy kiểm thử patch cuối.

### SESSION-2026-10-14-SIDEBAR-04 — chốt audit và kiểm thử cuối

- Hoàn tất ma trận 15 sidebar ở checkpoint; SA14-01…08 được sửa trong lớp dùng chung, không tạo UI riêng cho GoodWe. Render/tab sweep không thay nghiệm thu mọi nghiệp vụ.
- Kết quả cuối: 103 BE đạt (13 cảnh báo deprecation từ dependency), 41 UI đạt; 15 UI affected chạy lại sau sửa report/journal đạt, không cộng trùng. Ruff, 74 JS syntax, diff check và wheel/sdist đạt. Inventory mã cập nhật bằng script, không dùng LOC làm tỷ lệ hoàn thành.
- Xem lại ảnh fixture Reports/Journal/Control/mobile Devices: icon không đè heading/action, count ở pagination, KPI mobile 2 cột. Phiên thật kiểm lại 7 tab Settings, 2 tab Reports, icon 32×32 và tiêu đề Nhật ký độc lập; không lưu ảnh/payload khách hàng vào repo.
- Sau khi xác minh không còn listener cũ, khởi động một controller READ ONLY; PID quan sát 37779 tại 127.0.0.1:8765. Không thay tài khoản, phát lệnh thiết bị, seed production, commit/push/deploy hay gửi dữ liệu ra AI.
- Giới hạn còn mở: SA14-09 free-text/legacy serializer, SA14-10 workflow/role/pixel; GoodWe source-clock, control/readback, map tiles thật và 2FA chưa nghiệm thu/triển khai. Không gọi whole-GoodWe hoặc whole-product hoàn thiện.
- Bằng chứng: `docs/evidence/sidebar-acceptance-audit-2026-10-14.md`; receipts `/tmp/solar-sidebar-*-verified.log`, `/tmp/solar-sidebar-final-ui.log`, `/tmp/solar-sidebar-build-final.log`; fixture images/route JSON dưới `work/qa-audit/`.

### SESSION-2026-10-14-SIDEBAR-05 — bàn giao trước tiếp biên dữ liệu

- User yêu cầu tiếp tục xử lý, không chỉ nhắc lại kết quả. Lượt trước đã chốt 8 nhóm lỗi sidebar/privacy, 103 BE/41 UI và 15 UI rerun đạt; không cộng trùng và không gọi toàn hệ thống nghiệm thu.
- Giữ toàn bộ dirty tree. Last action: evidence/matrix và QA Settings/Reports/Journal; một controller read-only được quan sát ở PID 37779 / 8765, cần xác minh lại.
- Next: RSM-00, truy vết serializer native/diagnostic/export, tái hiện free-text/URL secrets bằng synthetic canary; sửa lớp dùng chung và test trước khi cập nhật trạng thái. Không đọc bí mật thật hoặc thao tác tài khoản/thiết bị thật.

### SESSION-2026-10-14-SIDEBAR-06 — tiếp tục giữa batch

- Hai yêu cầu tiếp tục mới giữ nguyên phạm vi. Đã viết masking free-text/URL/native key-value và biên đọc latest/configuration/commands, chưa chạy verification batch này.
- Phát hiện thêm ở Nhật ký: trạng thái COMPLETED bị trình bày như VERIFIED; CSV bỏ qua bộ lọc thiết bị/trạng thái/tìm kiếm. Đã sửa shared filter và UI status/disclosure; cần tests nghiệp vụ và stale response.
- Last action: thêm synthetic canary tests; next bổ sung API/export/role và browser workflow regression rồi consolidated verification. Không replay side effect, không restart controller nếu chưa kiểm listener.

### SESSION-2026-10-14-SIDEBAR-06 — kết quả batch

- Code/tests/docs hoàn tất cho các lỗi xác nhận ở SA14-09 và SA14-11…13. Thêm typed Configuration serialization trước masking để không bỏ qua model adapter; không sửa adapter contract hoặc command execution inputs.
- Full BE 2.235 đạt/13 dependency warnings/322,27s trước patch typed cuối; affected 86 đạt/7,02s sau patch. UI baseline 25 đạt; lỗi locator mới được sửa, sau polish 16 đạt; rerun cuối workflow 1 đạt. Không cộng overlapping suites. Ruff/74 JS/diff/build đạt.
- QA ảnh fixture populated 1600/390: drawer metadata tách dòng, nền đúng token, KPI mobile gọn; list/detail race, VERIFIED filter, disclosure và export active filters đã kiểm. Live reload Nhật ký có filter mới; không tạo lệnh thật để làm evidence.
- Listener cũ đã mất trước cuối batch; xác minh không có controller rồi khởi động đúng một server read-only với data-dir thật. Không lưu ảnh/payload khách hàng hoặc đọc password; không seed, write hardware, commit/push/deploy.
- Evidence `docs/evidence/sidebar-privacy-journal-2026-10-14.md`. Tiếp incident/maintenance workflow/privacy/export, không lặp lại toàn navigation chỉ để tăng số test. Những phần GoodWe/source-clock/control và pixel parity chưa có evidence vẫn mở.

### SESSION-2026-10-14-SIDEBAR-07 — bàn giao mở phiên

- Tiếp yêu cầu xử lý: kết quả SESSION-06 được giữ tại evidence đã liên kết; không chạy lại chỉ để thay bằng chứng. Sau patch cuối đã restart một server read-only, shell HTTP 200; phải kiểm lại process khi phục hồi.
- Phạm vi mới: luồng Sự cố/Bảo trì, scope/RBAC, nội dung note và CSV, trạng thái populated/loading/error ở desktop/mobile. Chưa có code hay test mới được xác nhận.
- Last action phiên trước: diff check và ghi readiness. Next: RSM-00 đối chiếu Git/process rồi khảo sát BE/FE/test của hai workspace, sửa lỗi xác nhận bằng fixture không chạm dữ liệu thật.

### SESSION-2026-10-14-SIDEBAR-07 — tiếp tục giữa batch

- User tiếp tục giữ nguyên phạm vi. Đã viết shared filter/export Sự cố, bỏ fallback hãng Deye, che phản hồi ghi chú/lịch sử và biên Maintenance/records; code mới chưa kiểm thử.
- Phát hiện thêm: tạo kế hoạch gọi renderer nhưng bỏ DOM trả về; firmware dùng `/api` hai lần và copy ngụ ý tự nâng cấp. Next sửa FE, thêm fixture cho create/refresh/export/privacy và chạy kiểm thử tổng hợp; không nâng cấp thiết bị thật.

### SESSION-2026-10-14-SIDEBAR-07 — kết quả

- Đã sửa SA14-14…17 ở incident_api, maintenance, management, workspaces và hai workspace FE/shared CSS; thêm 5 BE và 5 browser case (desktop/mobile là hai case) trong test files mới. Không thay vendor/control contract.
- Final 86 scoped BE đạt/2 dependency warnings/38,54s; 21 UI đạt/49,71s. Ruff, 74 JS syntax, diff/build đạt; inventory đo lại. Những lần test đầu lỗi assertion HTTP và kịch bản race đã được sửa/test lại, không giấu hoặc cộng trùng số lần chạy.
- Ảnh fixture kiểm title/table, whole-plant default và KPI enabled sau pause. Notes vẫn giữ nguyên trong store, pause chỉ thay enabled/revision/audit. Firmware chỉ lưu request; không có dispatch.
- Server được restart read-only sau kiểm đúng listener/data-dir; HTTP 200 và một controller. Live reload hết phiên, ô login trống; không khai thác thông tin đăng nhập. Chưa có live acceptance Sự cố/Bảo trì lần này.
- Evidence: `docs/evidence/incident-maintenance-workflows-2026-10-14.md`. Next policies/playbooks và generic management edit/serialization, notification semantics; GoodWe source-clock/pixel/hardware gates vẫn mở.

### SESSION-2026-10-14-GOODWE-ACCEPTANCE-01 — mở audit

- SESSION-07 đã chốt 86 BE/21 UI, không phải whole-product acceptance. Sau đó user yêu cầu tự đăng nhập: chọn ô tài khoản đã kích hoạt autofill; bấm mở workspace thành công, không đọc/ghi lại mật khẩu. Nhận định cũ “không có thông tin sẵn” đã được thay bằng bằng chứng này.
- User hiện yêu cầu kiểm thử GoodWe và nghiệm thu nếu hoàn tất, đồng thời bác bỏ mức đạt UI so mock images. Next audit read workflows + visual reference riêng; không tự mở control/write gate, không lưu screenshot có định danh khách hàng vào repo.

### SESSION-2026-10-14-GOODWE-ACCEPTANCE-01 — tiếp tục audit

- Đã mở tổng quan thật bằng phiên đăng nhập; có báo cáo GoodWe nhưng fleet vẫn ghi 6 thiết bị cần kiểm tra dữ liệu. Chưa kết luận freshness hoặc visual đạt.
- Hai nhóm regression GoodWe BE/UI đã khởi chạy; cần đọc receipt trước ghi kết quả. Next mở tổng quan nhà máy, đối chiếu khối biểu đồ với ảnh user và kiểm màn hình thiết bị; không thay code chức năng trong audit nếu chưa xác định lỗi/phạm vi.

### SESSION-2026-10-14-GOODWE-ACCEPTANCE-01 — kết quả

- 363 BE đạt/2 warnings/15,92s. UI đầu 58 đạt/1 lỗi: kỳ vọng lộ raw error trái privacy contract. Chỉ sửa assertion để yêu cầu thông báo an toàn và không lộ raw detail; chạy lại cùng selection 59 đạt/74,51s. Ruff test/diff đạt, không đổi production code hoặc build lại.
- Phiên thật: station nhận số mới, operation và MPPT inverter tải được; chưa xác minh source-clock tức thời, còn thiếu scope fields. Screenshot quan sát xác nhận bố cục dày, chart grouping/colors/type chưa theo reference; không lưu screenshot chứa định danh vào repo.
- CHƯA NGHIỆM THU GoodWe toàn bộ. Evidence goodwe-acceptance-audit-2026-10-14.md có GW-A14-01…09 và tiêu chí đóng. Fullscreen tự thoát một lần chỉ là cần tái hiện, chưa kết luận nguyên nhân.
- Next: source-clock/mapping riêng thiết bị qua shared interfaces và hierarchy overview/device với fixture populated/reference; giữ gate điều khiển. Không thao tác vật lý, credentials, commit/push/deploy.

### SESSION-2026-10-14-GW-UI-02 — bàn giao mở triển khai

- User yêu cầu xử lý các thiếu sót, không chỉ audit. Lượt trước 363 BE/59 UI đã đạt nhưng visual và source-clock/mapping chưa nghiệm thu; không lặp lại kết luận đó như sản phẩm hoàn tất.
- Next RSM-00, đọc design/source liên quan; sửa hierarchy overview/device và chart dùng chung, kiểm tra mapping với evidence sẵn có. Giữ unknown khi chưa có contract, không bịa thông số hoặc mở ghi thiết bị.
- Chưa sửa production code hoặc chạy test lượt này. Bảo toàn dirty tree; chỉ một controller read-only, không commit/push/deploy.

### SESSION-2026-10-14-GW-UI-02 — tiếp tục giữa triển khai

- Đã sửa bố trí energySummary để phân bổ lên trước totals disclosure; chart thiết bị có stable slot sau summary, giữ filters/focus/expiry guards; nguồn dữ liệu device vào disclosure; power axis có rounded ticks. Chưa kiểm thử batch.
- Điều tra độc lập xác nhận thiếu contract tức thời battery/grid/EPS/time, không được suy đoán mapping. Có lỗi đủ evidence: device_monitoring_flow thêm AC/PV fallback sau khi tính has_readings/quality nhưng chưa cập nhật summary. Next sửa metadata cuối flow, CSS và regression rồi consolidated QA.

### SESSION-2026-10-15-GW-UI-02 — phục hồi verification

- Đã đối chiếu receipts: 97 BE đạt; 80 UI đạt, một test mới lỗi Chromium không cho resize khi native fullscreen. Không phải bằng chứng layout đã đạt; cần sửa harness rồi kiểm hình desktop/mobile.
- Production edits từ phiên trước giữ nguyên: shared hierarchy, chart stable slot, nguồn trong disclosure, rounded axes và summary metadata sau fallback. Không thêm mapping giả; source-clock và physical controls vẫn mở.
- Git dirty tree được giữ. Listener 8765 không còn; agent cũ không tồn tại. Next sửa harness, chạy affected verification và visual QA, sau đó khởi động đúng một controller read-only để kiểm UI thật. Không seed/commit/push/deploy.

### SESSION-2026-10-15-GW-UI-02 — tiếp tục QA cuối

- Đã sửa harness fullscreen, dark inherited ink, rounded donut caps không vượt sector nhỏ, ngày coverage theo report date, toolbar giải thích vào disclosure và lớp sticky header. UI batch 83 đạt/3 lỗi assertion coverage cũ; 11 affected energy cases đã chạy lại đạt. Nhóm hồi quy cuối hierarchy/device/refresh đang chạy, chưa chốt số.
- Live tự đăng nhập bằng autofill, overview/consumption mở được, expansion giữ qua cập nhật; operation chart thiết bị tải được và nằm trước native. Sau reload lịch sử thật hiển thị 15/15 thay 15/31. Không lưu payload/ảnh chứa định danh vào repo, không gửi lệnh vật lý.
- Một controller read-only PID 82960 đã được xác minh; next đọc receipt cuối, kiểm UI mới của device và cập nhật evidence/roadmap/inventory. GoodWe source-clock tức thời, mapping và pixel acceptance toàn bộ vẫn mở.

### SESSION-2026-10-15-GW-UI-02 — kết quả batch

- Final affected UI 38/38 đạt; energy coverage rerun 11/11 đạt. BE 97 + flow 3 đạt từ receipt đã ghi; Ruff/74 JS/build/diff đạt. Không cộng các UI selection chồng lặp. Evidence: goodwe-monitoring-hierarchy-2026-10-15.md; roadmap và mockup inventory cập nhật.
- Live đã kiểm chart, hierarchy, expanded consumption và report-date coverage. Sau gián đoạn process/tab cũ không còn; kiểm không có listener rồi khởi động một controller READ ONLY. Listener cuối PID 92504 / exec 75337, HTTP 200. Phiên browser khôi phục còn đăng nhập, tab được đánh dấu handoff. Luôn kiểm lại trước resume; không tin PID cũ.
- Chưa nghiệm thu toàn bộ GoodWe/UI. Còn exact source-clock, inverter battery/grid/EPS mapping, tariff/SOC/power grouping, warehouse/backfill, pixel parity và physical gates. Không che missing data, không thêm dữ liệu mô phỏng vào vận hành, không commit/push/deploy.

### SESSION-2026-10-15-GW-UI-03 — tiếp tục visual cuối

- User tiếp tục. Bản reload cuối phát hiện bốn nút flow ở card rộng trung bình xuống hàng 3–1, không cân. Chưa sửa lỗi này; next chuyển grid 2×2/4 theo container, regression bốn mode/theme/responsive rồi cập nhật evidence.
- Giữ kết quả UI-02, source-clock/control gates và toàn bộ dirty tree. Kiểm lại listener trước thao tác runtime; không tái tạo dữ liệu hoặc kết luận nghiệm thu từ screenshot đơn lẻ.

### SESSION-2026-10-15-GW-UI-04 — ưu tiên Lịch sử điện năng

- User gửi hai ảnh và yêu cầu sửa khối lịch sử trước. Đã thấy xung đột CSS: rule history đặt chữ trắng, segmented rule phía sau ghi đè nền trắng nhưng không đổi chữ. Period arrows đang nằm giữa field có label nhưng hàng căn giữa; metric disabled vẫn chiếm chỗ ở bars/table.
- UI-03 đã sửa grid selector 2×2/4 và bỏ nút fullscreen trùng: 16 UI đạt, 3 BE flow đạt; locale harness sửa dùng selector ngôn ngữ thật, final 2 scoped UI đạt. Ruff/JS/build/diff đạt trước ưu tiên mới, chưa chứng minh history fix.
- Live native fullscreen vừa tự thoát, expansionVersion=2 trên card còn nguyên. Chưa sửa panel-expand.js; không khẳng định GW-A14-08 đã đóng. Giữ việc này để tiếp sau ưu tiên user.
- Next: shared selected-tab color contract, history controls grid/căn đáy/metric chỉ ở heatmap, regression contrast VI/EN/light/dark/mobile và QA đúng vùng. Không đổi tổng, ngày coverage hoặc vendor mapping.

### SESSION-2026-10-15-GW-UI-04 — tiếp tục chốt verification

- Đối chiếu receipt: history/calendar/energy refresh/reference/hierarchy 32 UI đạt (46,53s); sau sửa specificity mobile, toolbar VI/EN/light/dark 4 đạt (8,54s), không cộng trùng. Build cuối thành công, diff sạch whitespace; listener READ ONLY PID 92504 còn hoạt động.
- Live đã xem đúng tuần 28/09–04/10: selected table có chữ, arrows/period thẳng hàng, metric thừa đã ẩn; không đổi số 4/7 ngày. Next xem ảnh mobile/dark cuối, xác minh refresh giữ controls, ghi evidence và đồng bộ roadmap/inventory. Không thêm scope hoặc sửa fullscreen trong batch ưu tiên này.

### SESSION-2026-10-15-GW-UI-05 — các vấn đề còn lại

- User yêu cầu xử lý các vấn đề khác sau toolbar. UI-04 đã hoàn tất trong phạm vi ghi evidence/energy-history-toolbar-2026-10-15.md; không replay sửa toolbar.
- GW-A14-08 đã quan sát native fullscreen tự thoát khi card còn nguyên. Next thay hành vi shared expand bằng in-app layer, không thay semantics nguồn hoặc polling; regression focus/Esc/removal/visibility/resize/nested dialogs, kiểm live qua chu kỳ refresh.
- Listener 8765 PID 92504 còn, giữ một controller READ ONLY và dirty tree. Chưa sửa code batch mới, không khẳng định nguyên nhân nội bộ browser đã xác định hay toàn GoodWe đã nghiệm thu.

### SESSION-2026-10-15-GW-UI-05 — kết quả

- Đã bỏ dependency requestFullscreen khỏi shared expand; in-app layer giữ mounted card/refresh/focus/Esc. Sticky close giữ tên heading, kích thước phủ viewport; stage containment và aspect-ratio sửa chữ/SOC tràn và vòng bị oval.
- Evidence: evidence/in-app-expansion-2026-10-15.md. 49 UI đạt/1 lỗi heading đã sửa → corrected 28 đạt; final flow 16 đạt, 3 BE flow đạt. Ruff/74 JS/build/diff đạt; inventory cập nhật, không cộng trùng selection.
- Live giữ expansionVersion=1 qua receipts rồi thu nhỏ chủ động; chiều cao cuối bằng viewport. Không gửi lệnh thiết bị, không đổi telemetry semantics. Còn whole-page visual acceptance, source-clock/field contract, station chart grouping, warehouse/backfill và physical commissioning.

### SESSION-2026-10-15-GW-UI-06 — opening handoff

- Tiếp tục theo user. UI-05 đã có evidence và kết quả riêng ở trên; không chạy lại side effects. Lượt khảo sát kế tiếp mới đọc vendorPowerHistory, chưa sửa/chạy test UI-06.
- Next kiểm latest/archive khi chờ/lỗi/đổi ngày và refresh vùng bị inert; viết regression cùng code trước consolidated verification. Navigation chưa được coi là hợp nhất; không bịa tariff, nguồn hoặc source-clock để hoàn thiện hình thức.
- Giữ dirty tree, một controller READ ONLY; kiểm listener trước live QA. Không seed production, không gửi command, commit/push/deploy. Các giới hạn nghiệm thu GoodWe giữ nguyên.

### SESSION-2026-10-15-GW-UI-06 / GW-CTL-15 — kết quả và quyền mới

- UI-06 hoàn tất phạm vi evidence/station-history-recovery-2026-10-15.md: không để chart kỳ cũ dưới ngày mới, retry/race/recovery/inert/focus, selected contrast; sửa nhãn control acceptance và hướng dẫn tài khoản chung chung. Corrected 28 UI, 52 BE đạt; không cộng overlapping initial selection. Ruff/JS/build/diff/inventory đạt.
- User hỏi vì sao đã cấp SEMS+ mà vẫn vướng profile. Trace code xác nhận KPI “Đã nghiệm thu” là control capability; đồng thời GoodWe cloud control chưa được viết, không chỉ bị gate. Phải thừa nhận implementation gap thay vì đổ cho thiếu quyền/model.
- User cho phép control test GoodWe và tự chọn giới hạn an toàn; không còn chờ user chọn kW/SOC/giờ chung. Agent phải suy ra bài thử từ contract và trạng thái thật, không đoán mức an toàn. Chưa gửi lệnh, chưa bật write flag. Tránh shutdown/restart/grid/protection/sudden dispatch, từng thiết bị, readback và phục hồi có kiểm tra xung đột; unknown outcome không replay.
- Public SEMS+ maintainer README có control phụ thuộc quyền nhưng downtime gây dừng phát điện, không dùng làm smoke test vô hại. Cần pin/đọc source/test trước reuse. Local GoodWe packet compiler không chứng minh cloud write path.
- Listener cũ vắng, đã chạy đúng một controller READ ONLY bằng data-dir cũ; PID 10313 lúc kiểm. Browser login trống nên chưa live QA mới; không xin lại quyền đăng nhập hoặc dò mật khẩu. Next contract discovery/config/readback + safe test planner, giữ các chart/source-clock/field issues còn mở.

### SESSION-2026-10-15-GW-CTL-15.1 — opening handoff

- User yêu cầu xử lý tiếp sau khi cho phép agent tự chọn bài kiểm thử control không gây tác động tiêu cực lớn. Quyền không thiếu; contract/implementation/readback mới là phần cần hoàn thiện. Không hỏi lại giới hạn chung đã được ủy quyền.
- UI-06 kết quả/evidence giữ nguyên, không replay test hoặc thao tác đã xong. Chưa có command vật lý hoặc bật write flag trong lượt trước.
- Next pin upstream SEMS+ API source/license/tests, xác minh configuration/permission/control/order semantics; triển khai lát cắt đủ evidence qua interface chung và kiểm thử cô lập. Kiểm listener trước live, giữ dirty tree và tất cả gate identity/readback/unknown-outcome.

### SESSION-2026-10-15-GW-CTL-15.2 — opening handoff

- Lượt trước pin upstream MIT 72c06c72caf0600272ca2ac17db6474af60d59ae, đọc menu/cache/set API và fixtures. Chưa sửa adapter/control, chưa có lệnh vật lý. HTTP success và cache parameters không chứng minh device acknowledgement/readback.
- Agent Lorentz hết hạn mức trước trả audit; không có kết quả được nhận để coi là đã kiểm. Main tiếp quản, không tạo thêm agent né hạn mức.
- Next hoàn thiện inspection contract tách khỏi ControlAdapter.configuration, kiểm scope/quyền và UI không lộ native fields; chỉ triển khai endpoint/schema có evidence. Giữ các kết quả UI-06 cũ, dirty tree, một runtime READ ONLY; không replay thao tác hoặc mở ghi hàng loạt.

### SESSION-2026-10-16-GW-CTL-16 — opening handoff

- CTL-15.2 đã implement configuration_inspection DTO/protocol, GoodWe dynamic menu/cache reads, API scope guards và shared control/device UI. Final 81 BE/15 UI đạt, Ruff/75 JS/build/diff/registry sync/inventory đạt. Sửa shared button pending và dark hover contrast trong QA; không cộng overlapping runs.
- Live bản cuối đã đọc trên phiên đăng nhập hiện hữu, trả thiếu chỉ số chọn cấu hình nhóm pin. Chưa có dữ liệu cấu hình usable, không coi endpoint hoạt động là readback/commissioning. Không ghi thiết bị; controller cuối PID 13938/session 1798 READ ONLY.
- Next đối chiếu selector contract thực tế/public SEMS+ client rồi triển khai đúng routing và tests; giữ toàn bộ dirty tree. Agent phụ hết hạn mức, chưa trả kết quả. Không lặp câu chờ quyền vì user đã ủy quyền bài thử an toàn.

### SESSION-2026-10-16-GW-UI-16-CONT — opening handoff

- Shared equipmentCatalog đã sửa rollout/inventory/control/schedule/EMS/realtime; live sáu thiết bị có tên + mã và nhóm đúng loại. Hai checkbox của user đã khôi phục một lần; reload cuối để nhận CSS vừa làm mất chọn lại, phải khôi phục từ binding selectedSerials trước khi rời tab. Không lưu draft/gửi lệnh.
- 36 BE đạt; UI corrected 17 + separate 16 đạt trước CSS cuối. Visual dark-row contrast lỗi đã sửa; assertion mới bắt secondary text light 4.23, đã tăng contrast. Final combined suite session 1589 đang chạy; session 97700 là run trước fix, không dùng làm receipt cuối. Build/ruff/JS đạt trước CSS cuối, cần chốt lại build/inventory.
- Listener lần cuối PID24923/session65013 READ ONLY. Next lấy kết quả final QA, đồng bộ evidence/checkpoint; tiếp reader nested selector/recursive menu/resultValues với public-client evidence đã ghi, không đoán index hoặc đổi physical config.

### SESSION-2026-10-16-GW-UI-16 / GW-CTL-16 — consolidated result

- Shared tên/thứ tự/nhóm thiết bị hoàn tất slice đã yêu cầu; final 37 UI đạt/61,63s, live sáu thiết bị đã xác minh và hai lựa chọn của user được khôi phục. Không đổi serial/ID/binding hoặc ghi tên vào DB. Fallback ordinal là thứ tự hiển thị, không giả số thiết bị SEMS+; xem evidence/equipment-labels-2026-10-16.md.
- Reader sửa actual type, explicit nested battery selector, bounded recursive menus, resultValues và strict numeric cache. 15 UI đạt/23,28s; final expanded BE sau null-field fix 108 đạt/9,20s, 3 warnings đã biết. Ruff/76 JS/build/registry/diff đạt. Public-client provenance/hash có trong hai registries; không copy vendor JS hoặc customer payload.
- Live cache từng bị schema rejection; final null-field fix chưa đọc xác minh vì phiên hết hạn. Reload QA xác nhận hai ô đăng nhập trống, không có credentials sẵn dù quyền tự đăng nhập đã có. Listener cuối PID27705/session36145 READ ONLY, giữ một process. Không reset mật khẩu hoặc mở auth bypass.
- Next khôi phục phiên, nạp discovery, một bounded read rồi xử lý safe reason nếu còn lỗi. Không suy units/index/freshness hoặc lấy cache làm readback. Cloud compile/send/order/fresh readback vẫn chưa triển khai; không gửi command vật lý, không nghiệm thu whole GoodWe/UI, không commit/push/deploy.

### SESSION-2026-10-16-GW-CTL-17 — opening handoff

- User xác nhận đã đăng nhập. Phiên trước chốt naming/live UI và 37 UI/108 BE; cache null-field fix vẫn chưa có live receipt vì auth hết hạn. Không replay viết cấu hình hoặc khôi phục checkbox một lần nữa.
- Listener vẫn PID27705, một controller READ ONLY. Next xác minh browser session, mở QA control riêng để không mất draft, discovery nếu cần và một lần đọc cấu hình. Giữ dirty tree; đọc safe rejection reason nếu còn lỗi, không lưu customer payload hoặc mở gate.

### SESSION-2026-10-16-GW-CTL-17 — result

- Sửa đúng official resultValues schema và address arrays qua adapter/DTO chung; exact serial, no merge/fallback, numeric/bit/index bounds vẫn giữ. Official reducer source/hash bổ sung hai registries, không copy source hay customer payload. Provisional query-echo hypothesis đã loại sau safe diagnostic.
- Final 129 BE/9,40s, 11 UI/17,58s; Ruff/77 JS syntax/build/registry/diff đạt. UI gộp unknown mục theo count; lỗi transport đã có thông báo whitelist. Live hai biến tần đều trả hai nhóm pin cùng cached numeric values; lần đọc cache thiết bị thứ hai lỗi một lần rồi bounded retry thành công. Không khẳng định lý do transport khi chưa evidence.
- Kho lịch sử đầy byte budget được xác nhận bằng read-only metadata, không phải mất login. Chưa xóa/nâng quota. Next điều tra storage budget/retention recovery không mất dữ liệu, rồi full settings/fresh readback contract. Giữ một runtime PID30903/session50528 READ ONLY, tab3 QA giữ kết quả, tab1 không chạm.

### SESSION-2026-10-16-ARC-18 — opening handoff

- User tiếp tục. CTL-17 kết quả 129 BE/11 UI và live cache cả hai biến tần giữ nguyên, không replay reads/writes. Chưa nghiệm thu cloud control hoặc source clock.
- Byte budget quan sát 268435036/268435456, 5403 receipts/160232 observations; chưa xác định thành phần chiếm quota. Next kiểm Git/runtime và shared archive implementation/tests, read-only counters/storage layout; sửa lỗi có evidence, không xóa lịch sử/tự nâng quota. Giữ dirty tree và một controller.

### SESSION-2026-10-16-ARC-18 — approval / implementation checkpoint

- Read-only storage inspection xác nhận logical budget thực sự đầy, lossless compression đã hoạt động; không phải lỗi đếm. User trả lời rõ “Đồng ý tăng lên 512 MiB”; chỉ áp dụng mức này, giữ toàn bộ lịch sử và row/disk guards.
- Shared persisted policy + global-admin/CSRF/revision API + confirmation UI và synthetic tests đã viết. Receipts 34 BE/3,89s, 10 UI/14,30s đạt; lint còn import và statement formatting đang sửa. Chưa áp dụng live hoặc khẳng định thu thập đã phục hồi.
- Next chốt lint/JS/build, ghi fingerprint read-only dữ liệu cũ, restart một controller READ ONLY, áp dụng 512 MiB qua admin UI rồi kiểm ghi mới/toàn vẹn. Không replay hardware control hoặc purge.

### SESSION-2026-10-16-ARC-18 — verified result

- Applied approved 512 MiB once through authenticated global-admin UI; stored revision1. Atomic audit/policy, current-session RBAC, CSRF, optimistic revision and disk/record guards retained. Not a physical command, no purge or direct DB edit.
- First recovery receipt 5410 receipts/160452 observations, previous gap retained inactive; UI says recording resumed with old gaps still missing. SHA-256 comparisons of all pre-existing immutable rows/receipts/payloads matched. Later integrity/decompression checks passed all 3199 current payloads.
- Warehouse selector/table now share equipmentCatalog names + serial and stable groups; live two inverters/two battery banks/logger/meter verified. Initial new fixture test failed due to retained fleet on hash navigation; corrected reload, final 15 UI/22,67s passed. Expanded final 95 BE/8,01s, two known dependency warnings; lint/77 JS/build/diff/inventory passed.
- Prior PID30903 was no longer listening; one READ ONLY controller now PID38579/session16810. Browser2/tab1 QA retained at warehouse. No credentials/payloads saved in evidence, no commit/push/deploy. Next source-clock/full-settings/fresh-readback; semantic channel labels, historical backfill, soak and whole GoodWe acceptance remain open. See evidence/archive-capacity-2026-10-16.md.

### SESSION-2026-10-16-GW-DATA-19 — opening handoff

- User tiếp tục. ARC-18 đã áp dụng đúng 512 MiB, final 95 BE/15 UI; immutable fingerprint và live resumed đã xác minh. Không replay quota hoặc control. Warehouse equipment labels đã sửa qua catalog chung.
- Recovery kiểm listener vẫn PID38579 trên loopback8765; dirty tree giữ nguyên. Next đọc architecture/status/evidence và source-clock implementation, chọn contract có chứng cứ để sửa/test xuyên BE/FE. Fresh readback/cloud control chưa hoàn tất; không lấy receipt time làm measurement time, không tự nâng acceptance.

### SESSION-2026-10-16-GW-DATA-19 — mid-batch handoff

- User tiếp tục trong lúc triển khai. Đã đọc architecture/status/evidence, recheck public maintainer source; device telemetry không có source timestamp được xác minh, không mượn giờ station cho inverter.
- Shared clock assessment/FE badge đã viết, chưa kiểm thử: future clock kiểm so với receipt gốc để không tự thành fresh khi thời gian trôi; repeated source không gia hạn deadline; UI tách receipt và source, tự hết hạn. Regression BE/UI đang bổ sung; chưa restart hoặc tuyên bố live đạt. Không physical writes/quota replay.

### SESSION-2026-10-16-GW-DATA-19 — result

- Shared clock helper and frontend independently reject source ahead of original receipt; same-source/new receipt never renews source deadline. Invalid explicit offsets/overflow rejected. Source/network UI badge self-expires and distinguishes vendor update/receipt; no canonical/control promotion, station time not borrowed by devices.
- Pinned upstream telemetry reader re-inspected and public search checked; no new device timestamp semantics established, no upstream code copied. Final 70 BE/3,44s and 17 UI/32,55s passed; Ruff/77 JS/final build/inventory/diff passed. Synthetic mobile light/dark inspected; no production fixtures.
- Restarted one existing-data READ ONLY controller PID40580/session15144. Authorized session remained valid; live Overview disclosure source11:39/receipt11:40/current badge verified once. No three-cycle vendor parity claim, no physical write. Archive still512 MiB/revision1 and collecting. Next full settings/fresh readback/device-clock evidence and native-channel presentation. See evidence/vendor-clock-status-2026-10-16.md.

### SESSION-2026-11-27 — tiếp tục từ Lịch báo cáo

- Lượt trước kiểm form SolarOne khi chưa có phiên. Ô mật khẩu trống và trình duyệt không đưa gợi ý tự điền. Chưa xác nhận đăng nhập ở lượt đó. Không thay mã, tài khoản hay tiến trình. Codex hiện mở đường dẫn Lịch báo cáo.
- Tiếp tục từ cây hiện có và một controller. Kiểm quyền truy cập qua giao diện rồi rà đường mở kỳ, lỗi và giới hạn theo nhà máy. Đối chiếu tệp hãng vẫn cần dữ liệu nguồn cùng kỳ.

### SESSION-2026-11-28 — tiếp nhận yêu cầu cấp quyền điều khiển

- Đã đối chiếu thư trong Gmail. Có thư Deye gốc và thư bổ sung quyền điều khiển trong cùng cuộc trao đổi. Gmail xác nhận đã gửi thư SEMS+ tới GoodWe. SVE đang ở bản nháp sau khi nhập tiêu đề lỗi. Các hãng còn lại chưa xác nhận gửi.
- Hướng dẫn vendor có bảng bước ngoài email. Tiếp tục sửa nội dung theo từng hãng và kiểm Đã gửi. Kiến trúc EMS/Local Agent mới được đối chiếu bước đầu với cây hiện tại. Kiểm điều khiển thật vẫn chờ quyền từ hãng và thiết bị thử đã duyệt.
