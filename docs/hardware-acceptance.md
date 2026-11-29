# Nghiệm thu điều khiển và đề cương kiểm tra điện tại hiện trường

Trạng thái hiện tại: **CHƯA NGHIỆM THU ĐIỀU KHIỂN GOODWE TRÊN THIẾT BỊ THẬT**. Danh mục cấu hình, giá trị lưu đệm và thông báo thành công trên web chưa chứng minh thiết bị đã áp dụng lệnh.

Đối chiếu mã nguồn GW58, 27-10-2026: sáu bài kiểm tra điện bên dưới là đề cương thử nghiệm tại hiện trường, **không phải chức năng kiểm định đã triển khai, chứng nhận tuân thủ hay điều kiện được mã nguồn tự động xác minh**. Các tham chiếu tiêu chuẩn và ngưỡng đo trong đề cương phải được kỹ sư phụ trách xác nhận theo công trình, tài liệu thiết bị và quy định áp dụng trước khi thực hiện. Chúng không cấp quyền cho agent tự ngắt điện, thử chống đảo lưới, thay đổi bảo vệ hoặc kích hoạt E-Stop. Bài thử điều khiển phần mềm giới hạn nhỏ và có khôi phục được theo dõi riêng qua command engine; không thay thế nghiệm thu điện.

---

## 1. Hồ sơ kỹ thuật bắt buộc trước khi cấp nguồn (Pre-requisites)

Mỗi trạm solar/BMS trước khi bắt đầu quy trình Commissioning phải có đầy đủ hồ sơ định danh duy nhất:
1. **Device Identification Sheet:** Exact Inverter Model, Logger/Gateway Model, Battery/BMS Model, Serial Number độc lập từng module, Phiên bản Firmware (Main MCU, HMI, Communication Board), Phiên bản giao thức Modbus/CAN.
2. **Electrical Single Line Diagram (SLD):** Sơ đồ nguyên lý 1 sợi chi tiết vị trí máy biến dòng (CT/Meter), chiều mũi tên đo lường (Arrow to Grid / Arrow to Inverter), vị trí MCB/MCCB AC, SPD Type 1+2 DC/AC, cọc tiếp địa bảo vệ (PE) và tiếp địa lặp lại.
3. **API & Connectivity Profile:** Tài khoản installer chính thức được hãng ủy quyền, hạn ngạch API (quota limits) xác nhận bằng văn bản, địa chỉ Endpoint Data Center chính xác (tránh nhầm lẫn US/EU/Global/China cluster).
4. **Physical Safety Isolation:** Công tắc cách ly DC Isolator, nút dừng khẩn cấp (E-Stop) độc lập phần cứng, rơ le bảo vệ mất pha và bảo vệ điện áp lưới độc lập ngoài inverter.

---

## 2. Chi tiết 6 bài kiểm tra điện lực chuyên sâu (Six-Step Commissioning Protocol)

Đề cương bên dưới dành cho đội kỹ thuật hiện trường. Biểu mẫu Commissioning hiện có chỉ lưu xác nhận thủ công; nó không đo kiểm điện, xác minh tệp thiết bị đo hay tự mở quyền điều khiển.

```
       [BƯỚC 1]                     [BƯỚC 2]                     [BƯỚC 3]
Insulation Resistance &      Polarity & String Matching     Grid Synchronization &
Continuity Test (DC & PE)        (Voc / Isc Alignment)      Anti-Islanding Protection
   R_iso >= 1.0 MOhm              Delta Voc <= 5%               Trip Time <= 2.0s
          │                            │                             │
          └────────────────────────────┼─────────────────────────────┘
                                       ▼
       [BƯỚC 4]                     [BƯỚC 5]                     [BƯỚC 6]
  Active Power Control &       Reactive Power Q(U) &       BMS Safety Interlock &
   Zero-Export Response          Cos(phi) Grid Code            Emergency Cut-off
      t_resp < 5.0s               EVN Circular 39/30             t_trip < 100ms
```

### Bài test 1: Điện trở cách điện (Insulation Resistance) & Tính liên tục tiếp địa (Ground Continuity)
- **Tiêu chuẩn áp dụng:** IEC 62446-1 Section 5.4.3, TCVN 7447-6.
- **Phương pháp đo:**
  - Ngắt toàn bộ công tắc AC và DC. Đo điện áp hở mạch trước khi cắm máy đo để đảm bảo an toàn.
  - Sử dụng đồng hồ đo cách điện (Megohmmeter Fluke 1587 hoặc Kyoritsu 3005A) đặt điện áp thử nghiệm $1000\text{V DC}$.
  - Đo giữa cực dương DC (+) và Ground (PE); giữa cực âm DC (-) và Ground (PE).
- **Tiêu chí Đạt (PASS):**
  - Điện trở cách điện $R_{iso} \ge 1.0\text{ M}\Omega$ (với hệ thống $\le 1000\text{V}$) hoặc $\ge 0.5\text{ M}\Omega$ (với hệ thống $\le 600\text{V}$).
  - Điện trở liên tục dây tiếp địa bảo vệ khung giàn $R_{pe} < 0.2\Omega$ từ mọi tấm pin đến cọc đồng tiếp địa.

### Bài test 2: Cực tính & Kiểm tra hở mạch DC (Polarity & MPPT String Matching)
- **Tiêu chuẩn áp dụng:** IEC 62446-1 Section 5.4.2.
- **Phương pháp đo:**
  - Dùng vôn kế DC đo điện áp hở mạch $V_{oc}$ của từng chuỗi (string) trong điều kiện bức xạ $G \ge 400\text{ W/m}^2$.
  - Kiểm tra cực tính: que đỏ que đen vôn kế phải hiển thị dấu dương ($+$). Tuyệt đối cấm điện áp âm (đấu ngược cực).
  - So sánh $V_{oc}$ giữa các string trong cùng 1 dàn MPPT hoặc song song.
- **Tiêu chí Đạt (PASS):**
  - Tuyệt đối $100\%$ không có string nào bị đảo cực.
  - Sai lệch điện áp giữa các string tương đương: $\Delta V_{oc} = \frac{|V_{oc,max} - V_{oc,min}|}{V_{oc,avg}} \times 100\% \le 5.0\%$.

### Bài test 3: Hòa đồng bộ & Bảo vệ chống đảo lưới (Grid Synchronization & Anti-Islanding)
- **Tiêu chuẩn áp dụng:** IEC 62116, IEEE 1547 Clause 8.2, TT 39/2015/TT-BCT.
- **Phương pháp đo:**
  - Cho inverter hòa lưới và phát công suất danh định $P \ge 50\% P_{nom}$.
  - Ngắt MCCB cấp nguồn AC chính (mô phỏng mất điện lưới EVN).
  - Dùng thiết bị đo chất lượng điện năng (Power Quality Analyzer) ghi nhận sóng hài và thời gian cắt điện của inverter.
- **Tiêu chí Đạt (PASS):**
  - Thời gian cắt hòa lưới (Trip Time) $t \le 2.0\text{ giây}$ kể từ thời điểm ngắt MCCB AC.
  - Inverter phải lập tức dừng phát xung PWM, chuyển trạng thái sang `Grid Loss Alarm` hoặc `Waiting for Grid`.
  - Khi đóng lại MCCB AC, inverter phải duy trì thời gian đếm lùi tái kết nối (Reconnection Timer) tối thiểu $60\text{ giây}$ trước khi hòa lưới trở lại.

### Bài test 4: Điều khiển hạn chế phát lưới & Thời gian đáp ứng Zero-Export (Zero-Export Step Response)
- **Tiêu chuẩn áp dụng:** EN 50549-1, IEC 62446-1.
- **Phương pháp đo:**
  - Kích hoạt tính năng Zero-Export / Dynamic Export Limit trên EMS Controller và Smart Meter/CT.
  - Đột ngột ngắt tải tiêu thụ nội bộ (từ $100\text{ kW}$ giảm xuống $10\text{ kW}$) trong khi PV đang phát $80\text{ kW}$.
  - Ghi nhận đường đặc tính công suất phát lên lưới tại điểm đo Meter EVN.
- **Tiêu chí Đạt (PASS):**
  - Thời gian phản hồi điều tiết công suất $t_{resp} \le 5.0\text{ giây}$.
  - Công suất phát ngược ra lưới không vượt quá $0.0\text{ kW}$ (hoặc ngưỡng bù tải danh định $< 100\text{W}$ trong thời gian quá độ $< 3\text{ giây}$).
  - Sai số bám tải tĩnh $\le 2.0\% P_{rated}$.

### Bài test 5: Tuân thủ chế độ công suất phản kháng $Q(U)$ và $\cos\varphi(P)$ (Reactive Power Grid Code)
- **Tiêu chuẩn áp dụng:** Thông tư 39/2015/TT-BCT, Thông tư 30/2019/TT-BCT, VDE-AR-N 4105.
- **Phương pháp đo:**
  - Gửi lệnh điều khiển hệ số công suất $\cos\varphi = 0.95\text{ Inductive}$ (tiêu thụ Q) và $\cos\varphi = 0.95\text{ Capacitive}$ (phát Q).
  - Đo kiểm công suất tác dụng $P$ và công suất phản kháng $Q$ tại đầu ra AC bằng máy phân tích công suất Fluke 435.
- **Tiêu chí Đạt (PASS):**
  - Sai số điều chỉnh $\cos\varphi \le \pm 0.02$.
  - Đường cong đáp ứng $Q(U)$ tự động tăng bù $Q$ khi điện áp lưới tụt thấp và giảm $Q$ khi điện áp dâng cao đúng dải cài đặt.

### Bài test 6: Vòng khóa liên động an toàn BMS và Ngắt khẩn cấp (BMS Safety Interlock & E-Stop)
- **Tiêu chuẩn áp dụng:** UL 9540A, IEC 62619, NFPA 855.
- **Phương pháp đo:**
  - Cho hệ thống lưu trữ sạc/xả ở dòng định mức $0.5C$.
  - Kích hoạt ngắt khẩn cấp (nhấn nút E-Stop) hoặc mô phỏng lỗi BMS (ngắt cáp truyền thông CAN/RS485 giữa Inverter và Battery BMS).
- **Tiêu chí Đạt (PASS):**
  - Thời gian cắt dòng tải điện DC (Trip time) $t < 100\text{ ms}$ thông qua Contactor DC chuyên dụng.
  - Tuyệt đối không sinh hồ quang điện nguy hiểm ngoài buồng dập hồ quang.
  - Inverter lập tức ghi nhận lỗi `BMS Comm Fault` hoặc `E-Stop Active`, chuyển sang trạng thái dừng an toàn (Quarantine Lock).

---

## 3. Điều kiện tiên quyết để mở khóa quyền điều khiển từ xa (Write Permission Gate)

Mặc định controller chạy chỉ đọc. Luồng vận hành thường trong mã nguồn yêu cầu đồng thời:

1. Định nghĩa điều khiển được cài cùng adapter, ánh xạ và dải tham số đã được xem xét; binding nghiệm thu riêng cho đúng thiết bị/kết nối/định danh, còn hạn và không bị thu hồi. `AcceptanceRecord` yêu cầu bằng chứng ghi/đọc lại và hai danh tính kiểm thử, rà soát khác nhau. Biểu mẫu bàn giao không tạo binding này.
2. Người vận hành có vai trò kỹ thuật, quyền CONTROL trên nhà máy và quyền riêng nếu chức năng yêu cầu. Vai trò Administrator quản trị tài khoản không tự mang quyền điều khiển vật lý.
3. Bản đọc cấu hình độc lập đủ mới, bản xem trước còn hạn, định danh và quyền không thay đổi, không có lệnh chưa rõ kết quả trên thiết bị.
4. Controller được bật ghi có chủ đích. Lệnh đi qua tuần tự hóa từng thiết bị, kiểm tra lại trước gửi, idempotency, xác nhận giao nhận có bằng chứng và đọc lại độc lập trước trạng thái thành công.

Thời hạn thực thi mặc định hiện là **90 giây**, không phải cam kết thiết bị phản hồi trong 30 giây. **Không có tự rollback sau timeout.** Mất phản hồi có thể đồng nghĩa lệnh đã tới thiết bị; engine giữ trạng thái chưa rõ kết quả và chặn lệnh tiếp theo để đối soát. Khôi phục chỉ được gửi như một bước riêng sau khi xác định trạng thái, có bản xem trước và kiểm tra điều kiện mới. Không gửi lặp hoặc khôi phục mù.

## 4. Bài thử đầu tiên qua GoodWe SEMS+

Engine đã có luồng thử riêng cho một thay đổi có giới hạn, kiểm tra kết quả
lệnh cloud và đọc lại sau khi khôi phục. Tài khoản SEMS+ hiện có đã đọc được
cấu hình do hãng báo cáo. Adapter vẫn thiếu hợp đồng ghi và đọc lại được
xác minh cho đúng thiết bị. Ngày 10/11/2026, sổ lệnh có 0 lệnh và 0 lượt thử.
[Bằng chứng đọc thực tế](evidence/goodwe-gw62-live-read-2026-11-10.md)

Để chạy thử qua SEMS+, cần đối chiếu ba bằng chứng cho cùng một tham số:

1. Định danh thiết bị, nhóm và tham số. Có đơn vị, bước thay đổi và giới hạn áp dụng cho model/firmware đã chọn.
2. Kết quả cuối của chính lệnh vừa gửi. Cần biết phản hồi nào đến từ thiết bị, định danh dùng để nối kết quả với lệnh và cách phân biệt thành công, lỗi hoặc chưa rõ kết quả.
3. Lượt đọc lấy giá trị tại thiết bị trước khi gửi, sau khi thiết bị áp dụng và sau khi khôi phục. Cần dấu thời gian hoặc bằng chứng tương quan của lần lấy dữ liệu. Thời điểm SolarOne nhận HTTP chỉ ghi nhận lúc nhận phản hồi.

GoodWe có mô tả kênh điều khiển qua Kafka cho thiết bị đã được cấp quyền. Kênh
này tách kết quả lệnh khỏi kết quả truy vấn tham số. Tài liệu công khai chưa
định nghĩa cấu trúc phản hồi, thời điểm lấy dữ liệu hay khả năng cấp kênh đó cho
tài khoản và thiết bị hiện tại. Đây là các mục cần đối chiếu với bộ phận tích
hợp GoodWe nếu phiên SEMS+ không cung cấp đủ bằng chứng.
[GoodWe API Technical Document, trang 4 PDF](https://community.goodwe.com/static/images/2024-08-20597794.pdf#page=4)

