# Xin quyền kết nối các hãng với SolarOne

Cập nhật **28/11/2026**. Tài liệu hướng dẫn kết nối và xin quyền đọc, điều khiển cho SolarOne. GoodWe HK và SVE đã kiểm đọc báo cáo trên tài khoản thật. Trạng thái nghiệm thu từng chức năng được ghi trong [vendor backlog](vendor-feature-backlog-2026-10-05.md).

## Bước cần làm ngoài gửi thư

Hồ sơ SolarOne xin cả quyền **giám sát** và **điều khiển qua API**. Đề nghị hãng cấp thử nghiệm trên nhà máy, thiết bị và tham số đã được chủ trạm ủy quyền. Yêu cầu quyền đọc cấu hình, gửi lệnh, tra kết quả theo mã lệnh và đọc lại tại thiết bị để xác minh thay đổi và khôi phục.

| Hãng | Thao tác ngoài gửi thư | Quyền điều khiển cần xác nhận |
|---|---|---|
| **DeyeCloud** | Đăng nhập bằng tài khoản DeyeCloud đúng data center, tạo SolarOne trong **Application**, lấy App ID/App Secret. Tài khoản hoặc tổ chức có quyền trạm dùng ứng dụng để lấy token. | Xin tài khoản thử có quyền điều khiển trên model cụ thể. Chốt tham số TOU/SOC được thử, lấy cấu hình mới và kết quả theo `orderId`. [Ứng dụng và khóa](https://github.com/DeyeCloudDevelopers/deye-openapi-client-sample-code#prerequisites) · [Hợp đồng kết quả lệnh](https://developer.deyecloud.com/openmcp/docs/deye-open-mcp-tools.html) |
| **GoodWe SEMS+** | Xin GoodWe xác nhận gói API và quy trình cấp quyền cho vùng HK/Quốc tế, sau đó cung cấp phạm vi trạm và thiết bị qua kênh hãng chỉ định. Tích hợp đọc SEMS+ đã kết nối trong SolarOne. | Xin kênh điều khiển và hợp đồng trạng thái cuối gắn với yêu cầu, đọc cấu hình mới, quyền theo thiết bị và thao tác khôi phục. Tài liệu mô tả kênh riêng, cần hãng xác nhận áp dụng cho tài khoản và firmware đang dùng. [GoodWe API](https://community.goodwe.com/static/images/2024-08-20597794.pdf) |
| **SVE Monitoring** | Cung cấp model inverter, logger và firmware đã xác định cho đội kỹ thuật. Chốt quyền theo nhà máy và tài liệu dành cho ứng dụng bên thứ ba. Chưa xác minh cổng cấp API tự phục vụ. | Xin hợp đồng đọc và ghi Remote Setting cho mode, sạc lưới, TOU và SOC/điện áp. Xin thêm dữ liệu công tơ có dấu/giờ đo, Excel gốc và tài liệu RS485/LAN nếu dùng Site Agent. [Đầu mối SVE](https://sve.vn/gioi-thieu/) · [Kiểm kê SolarOne](sve-monitoring-integration-plan-vi.md) |
| **SolisCloud** | Tài khoản nhà máy dùng **Service → API Management** để kích hoạt HMAC, có thể cần ticket **API Access Request**. Ứng dụng nhiều khách hàng nộp biểu mẫu của Solis Sales, đăng ký callback, rồi từng chủ trạm cấp quyền OAuth. | Với OAuth, yêu cầu rõ `access_data control_device` cho đợt thử được phép. Form hiện có của SolarOne dùng Key ID/Key Secret, luồng OAuth authorization-code của chủ trạm cần triển khai và kiểm riêng. [Tài liệu Solis](https://developer.soliscloud.com/guide/authorization.html) · [Ticket cho tài khoản nhà máy](https://solis-service.solisinverters.com/en/support/solutions/articles/44002212561-request-api-access-soliscloud) |
| **SOLARMAN** | Có tài khoản Smart/Business đã đăng ký. Đọc Developer Agreement và nộp ticket chính thức với tài khoản, vai trò, mục đích và gói. Hãng xét duyệt trước khi cấp App ID/App Secret. | Xin **Custom Commands / Device Control** từ nhà sản xuất inverter cho model và logger cụ thể. Đối chiếu giao thức, quyền và khả năng đọc lại trước khi thử qua OpenAPI. [Kích hoạt](https://helpcenter.solarmanpv.com/portal/en/kb/articles/i-want-to-open-api-how-can-i-open-api) · [Quyền điều khiển](https://helpcenter.solarmanpv.com/portal/en/kb/articles/how-to-control-inverter-via-api) |
| **Sungrow iSolarCloud** | Đăng ký developer, gửi hồ sơ SolarOne tại **Applications**, chọn vùng và gói API. Sau khi duyệt, xác nhận AppKey/flow OAuth và quyền trạm. | Hỏi entitlement **Grid control** tách với **Monitoring**. Chốt lệnh thực sự hỗ trợ cho model/site, mã kết quả và cách đọc lại cấu hình. [Developer Portal](https://developer-api.isolarcloud.com/) |
| **Huawei FusionSolar** | Quản trị viên công ty vào **System → Company Management → Company Management → Northbound Management → Add**, chọn trạm, thời hạn và năng lực API. Chủ trạm quản lý hoặc thu hồi quyền ở **Plants → Plant → Northbound Authorization** khi chức năng có mặt. | Hỏi đúng phiên bản/vùng và năng lực API cho thao tác mong muốn. Nếu hợp đồng yêu cầu SmartLogger tại trạm, xác minh model, firmware và luồng commissioning riêng. [Hướng dẫn quản trị viên](https://info.support.huawei.com/Energy/info/en_US/solar/docView/EDOC1100612098) · [Hướng dẫn chủ trạm](https://info.support.huawei.com/Energy/info/en_US/solar/docView/EDOC1100612094) |
| **Growatt ShineServer** | Nhờ tài khoản installer đủ quyền vào **System Setting → System Management → API management → Add API Request (API-token)**. Chuẩn bị vùng máy chủ, xác minh email, IP/domain ra ngoài nếu được yêu cầu và danh sách tài khoản được cấp. | Xin hợp đồng điều khiển riêng cho đúng model và xác nhận token nào có quyền gửi lệnh. Tài liệu cấp API-token mô tả quyền truy xuất thông tin thiết bị. [Installer Operation Manual](https://cdn.growatt.com/pdf/Installer%20Operation%20Manual.pdf#page=90) |
| **Eybond / SmartESS** | Đối chiếu app, backend, logger và firmware. Hỏi chương trình đối tác và Company Key có áp dụng cho hệ thống đó. | Xin tài liệu quyền điều khiển, tham số và readback cho đúng tổ hợp thiết bị, logger và nền tảng OEM. [Eybond](https://www.eybond.com/intelligent-monitoring-platforms/) |
| **Bluesun** | Xác định model, logger và cloud đang dùng trước khi chọn luồng cấp quyền. Kỹ thuật Bluesun có thể chỉ ra nền tảng hoặc giao thức theo model. | Xin tài liệu cloud hoặc LAN/RS485 theo model, kèm quyền và kết quả đọc lại. [Hỗ trợ kỹ thuật Bluesun](https://www.bluesunpv.com/faq/) |

Trình tự nghiệm thu là xác minh danh mục và dữ liệu trên đúng trạm, sau đó kiểm một thay đổi được duyệt trên thiết bị thử. Lưu cấu hình ban đầu, xác minh kết quả cuối và cấu hình mới tại thiết bị, rồi khôi phục và đọc lại. Lưu với hồ sơ từng hãng loại tài khoản, vùng, gói, quyền từng thiết bị, mã hồ sơ và phiên bản tài liệu.

## Sử dụng SolarOne với GoodWe hiện tại

1. Mở SolarOne → Cài đặt & Hãng → kết nối GoodWe đang dùng. Giữ đúng lựa chọn SEMS+ và vùng máy chủ của tài khoản. Với kết nối mới, nhập thông tin trong form của SolarOne.
2. Trong Thiết bị hoặc Nhà máy, so tên, số sê-ri và thời điểm cập nhật với SEMS+. Khi xem báo cáo, chọn đúng nhà máy và thiết bị.
3. Mở Báo cáo → Báo cáo biến tần → Báo cáo hoạt động → Báo cáo theo phút. Chọn ngày, tối đa bốn biến tần cùng trạm và bước 1/5/10/30/60 phút, sau đó Tải báo cáo. Dùng khoảng giờ để chuyển dải cột hoặc Tải CSV để lấy toàn bộ kết quả đã nhận.
4. Mở Điều khiển → Chế độ làm việc → Đọc cấu hình chế độ để xem trạng thái và lịch hãng báo cáo. Mở từng chế độ để xem lịch của nó. Các nhóm sạc/xả, lưới và mức pin vẫn dùng khả năng cụ thể của thiết bị.
5. Mở Nhật ký điều khiển để xem kết quả từng bước. Bài thử chỉ ghi Đã khôi phục khi có đủ xác nhận thay đổi và đọc lại sau khôi phục. Trạng thái chỉ đọc hiện tại phản ánh phần xác minh GoodWe còn thiếu trong SolarOne.

6. Mở Cảnh báo → Báo động từ hãng. Chọn nhà máy hoặc thiết bị và khoảng ngày. Trên GoodWe HK, chọn Ngày phục hồi để tìm theo lúc báo động kết thúc. Có thể lọc xác nhận trong các trang đã đọc và tải CSV các dòng hiển thị. Bấm tên báo động để mở chi tiết và chọn Tải đồ thị để xem công suất quanh lúc xảy ra.
7. Mở Bảo trì → Chẩn đoán PV, chọn biến tần rồi Đọc trạng thái I–V để tra trạng thái cấu hình trên GoodWe HK. Trong Danh sách nhà máy, dùng bộ lọc Trạng thái do hãng báo cáo để lọc theo trạng thái vận hành.
8. Mở Bảo trì → Trung tâm dịch vụ, chọn thiết bị để tra bảo hành và mở Hướng dẫn sử dụng SEMS+. Tab Tài liệu trong chi tiết thiết bị dùng cùng danh mục theo kết nối.
9. Mở Báo cáo → Báo cáo trạm → Báo cáo đã lưu tại hãng. Bấm Đọc báo cáo đã lưu rồi Tải XLSX khi tệp đã sẵn sàng. Danh sách chỉ hiện báo cáo riêng của nhà máy đang chọn. Báo cáo nhiều trạm chưa được đưa vào danh sách này.

Trong **Tổng quan**, mở một nhà máy để tìm tab **Báo động** và menu **Thêm**. Tab Báo động giữ phạm vi nhà máy đã chọn. Trong khối **Dòng năng lượng**, chọn **Sơ đồ dòng điện** để xem hướng GoodWe báo cáo khi còn hạn, hoặc **Sơ đồ nhà máy** để xem từng nhánh qua tâm nhà máy. Trong **Báo cáo → Báo cáo trạm → So sánh nhà máy**, chọn kỳ và bấm **Tải ZIP theo nhà máy** để lấy một CSV cho mỗi nhà máy có số liệu.

Để lặp lại cùng phép so sánh, mở **Thiết lập báo cáo dùng lại → Lưu thiết lập hiện tại**. Lần sau bấm **Dùng thiết lập đã lưu**, rồi **Tải báo cáo** để mở kỳ có số liệu mới nhất. Thiết lập lưu trong tài khoản SolarOne và cần quyền đọc trên toàn bộ nhóm nhà máy.

Sau khi đọc Báo động hãng, dùng **Tìm trong báo động đã đọc** để lọc theo tên báo động, thiết bị, nhà máy hoặc hãng. CSV lấy các hàng đang hiện và kèm hãng, sê-ri. Sau lỗi đọc tạm thời, **Thử lại trang này** đọc đúng trang vừa lỗi. Khi quyền đổi, cập nhật danh mục rồi chọn lại thiết bị.

Trong Điều khiển, mở **Điều kiện gửi lệnh** để xem riêng tích hợp, nghiệm thu thiết bị, phạm vi tài khoản SolarOne và công tắc máy chủ. Quyền gọi API của hãng cần chứng thực riêng từ hãng. Tại Báo cáo so sánh, **Độ phủ số liệu theo nhà máy** cho biết số ngày có sản lượng hoặc tổng hãng cho đúng kỳ nếu thiếu chi tiết.

Quyền cho agent thao tác tài khoản và thử thay đổi nhỏ đã được người dùng cấp. Công việc còn mở là triển khai, kiểm chứng kết quả lệnh tại thiết bị và đọc lại cấu hình mới cho đúng kết nối. Tắt/bật TOU có thể tác động lịch đang chạy. Lượt kiểm 11/11 quan sát TOU bật và thiết bị đang sạc, chưa gửi lệnh thay đổi. [Tình trạng điều khiển](hardware-acceptance.md#4-bài-thử-đầu-tiên-qua-goodwe-sems) · [Các kết nối tại nhà máy tùy chọn](optional-site-access-vi.md).

Kết nối GoodWe SEMS+ Quốc tế đã được khôi phục và kiểm đọc trên SolarOne ngày 18/11. Tài khoản đã lưu có thể tự đồng bộ trở lại sau khi chạy bản cập nhật. Khi cài bản cập nhật vào môi trường Python cũ, cài lại các phụ thuộc từ `pyproject.toml` để có HTTP/2.

## Khi SEMS+ trả lỗi đăng nhập 100004

Mở **Cài đặt & Hãng → Tài khoản hãng & kết nối → Thao tác tài khoản GoodWe SEMS+ → Kiểm tra kết nối**. Nếu kết nối API thành công và xác thực thất bại với HTTP 200, mã `100004`, GoodWe đã trả lời yêu cầu đăng nhập. SolarOne chưa đọc được danh mục trong lượt đó.

Dùng **Liên kết lại SEMS+** để thử thông tin hiện tại trong đúng tài khoản và vùng đã lưu. SolarOne chỉ thay thông tin liên kết sau khi GoodWe xác thực thành công. Nếu mã vẫn lặp lại, cung cấp cho hỗ trợ GoodWe thời điểm, vùng máy chủ, HTTP 200, mã `100004` và tên bước cross-login. Đề nghị họ xác nhận cách cấp quyền API đọc cho ứng dụng do chủ nhà máy ủy quyền. [Bằng chứng kiểm tra](vendor-source-audit.md#sems-hk-authentication-rejection--18-november-2026).

## Xin thêm quyền GoodWe cho điều khiển

Liên hệ đầu mối API/SEMS+ hoặc hỗ trợ trong tài khoản để xin hợp đồng tích hợp cho vùng đang dùng. Tài liệu GoodWe mô tả các kênh yêu cầu điều khiển, kết quả lệnh và truy vấn tham số riêng. Phạm vi whitelist, hình thức cấp kênh và cấu trúc phản hồi cần được hãng xác nhận cho ứng dụng của bạn. [Tài liệu API GoodWe](https://community.goodwe.com/static/images/2024-08-20597794.pdf).

Đề nghị hãng cung cấp tên sản phẩm API và phiên bản, vùng máy chủ, quyền trên các thiết bị được chia sẻ, đơn vị và giới hạn của một tham số thử, khóa nối kết lệnh với kết quả cuối, cùng cách lấy cấu hình mới tại thiết bị trước/sau lệnh. Hỏi rõ hạn mức, hết hạn và thu hồi quyền, cũng như tài liệu lập trình và môi trường thử nếu có. Thông tin kết nối nhận được cần đưa vào nơi cấu hình bí mật của quản trị viên.

Mẫu yêu cầu bổ sung có thể gửi cùng yêu cầu chỉ đọc bên dưới.

```text
We also request documentation and eligibility for a bounded remote-control pilot
on the owner's authorized GoodWe SEMS+ devices in [region].
Please provide the control request, correlated terminal result and fresh
parameter acquisition contracts, including units, safe ranges, timing and quotas.
The pilot will change one reviewed parameter by a small amount, verify it and
restore the recorded baseline. Please advise the supported integration product,
authorization process and secure channel for any credentials.
```


## Chuẩn bị kết nối SVE Monitoring

Đã kiểm tài khoản Monitoring ngày 11/11/2026. Vào **Plant → chọn nhà máy → Device → Setting** để mở **Remote Setting**. Màn có chế độ Tự dùng, Ưu tiên phát lên lưới, Dự phòng, Sạc từ lưới, Điều khiển theo thời gian, lựa chọn SOC/điện áp và Read/Upload. SolarOne đã có kết nối giám sát SVE. Đường điều khiển cần quyền và kết quả đọc lại do hãng xác nhận. [Bảng màn hình, dữ liệu và lộ trình](sve-monitoring-integration-plan-vi.md).

1. Trong SolarOne mở **Cài đặt & Hãng → Tài khoản hãng & kết nối → Thêm tài khoản hãng → SVE**.
2. Nhập tài khoản và mật khẩu Monitoring trực tiếp trong form SolarOne. Bấm **Lưu kết nối**, sau đó **Kiểm tra kết nối**. Xem riêng kết quả xác thực, danh mục và số đo.
3. Mở **Đồng bộ danh mục · xem phạm vi** và kiểm nhà máy được phép. Đối chiếu tên biến tần, số sê-ri, thời điểm và đơn vị với Monitoring. Mở báo cáo hoạt động hoặc báo động hãng theo thiết bị để đối chiếu điểm lịch sử.

Đề nghị kỹ thuật SVE cung cấp tài liệu API cho ứng dụng quản lý được chủ nhà máy ủy quyền. Cần xác nhận cơ chế đăng nhập/token/gia hạn, phạm vi trạm và thiết bị chia sẻ, phân trang, tần suất/quota, múi giờ, đơn vị điện năng/tiền tệ, thời gian lưu và bước lịch sử, xuất báo cáo và cảnh báo. Với điều khiển, cần quyền cụ thể cho mode/sạc lưới/lịch/SOC, cấu trúc tham số, giới hạn, timeout, định danh lệnh, trạng thái cuối và cách đọc mới cấu hình tại thiết bị.

Với Excel tháng, cổng Monitoring đã tải được tệp ngày và sản lượng cấp biến tần. Xin hãng xác nhận cách tải phía máy chủ được hỗ trợ, đối tượng được cấp quyền, hạn link, kiểu tệp, kỳ và cách biểu diễn ngày tương lai. Với phân bổ, xin định nghĩa từng chiều điện năng theo công tơ, đơn vị, múi giờ, quy tắc ô thiếu và số 0, cùng mẫu đọc theo đúng cấu hình. Chương trình OEM/ODM của Senergy mô tả khả năng cấp API cho đối tác. Cần SVE xác nhận khả năng áp dụng cho hồ sơ Monitoring và model này. [Bằng chứng Excel tháng](vendor-source-audit.md#sve-native-monthly-inverter-workbook--19-november-2026) · [Tích hợp OEM/ODM của Senergy](https://www.senergytec.com/vi/odm-oem/).

Trong SolarOne, mở **Tổng quan nhà máy → Dòng năng lượng → Biến tần** để xem PV, lưới, pin, tải và tải dự phòng của thiết bị đang chọn. Mở **Công suất & SOC biến tần → Tải biểu đồ** ở Tổng quan hoặc tab Dữ liệu để xem chuỗi theo ngày hãng. Trong **Cài đặt & Hãng → SVE → Thao tác tài khoản**, mục **Dữ liệu trong lượt đọc gần nhất** cho biết trường nào đã nhận. Để hiển thị hướng đo được, cần SVE xác nhận trường nguồn–đích, quy ước dấu công suất và giờ đo tại thiết bị hoặc công tơ. [Đối chiếu dữ liệu luồng](vendor-source-audit.md#sve-inverter-ports-and-overview--20-november-2026).

Để xem báo cáo SVE theo 5 phút, mở **Báo cáo biến tần → Báo cáo hoạt động → Báo cáo theo phút**. Trong **Điều khiển → Đọc chế độ**, SolarOne lấy chế độ mà Chart của hãng báo cho biến tần. Mở **Bảo trì → Kiểm tra pin** để xem SOC và công suất sạc/xả của pin 1 theo cổng biến tần. Bản nhận tự cập nhật khi lượt đọc của nhà máy hoàn tất. **Báo cáo → Lịch báo cáo** cho phép quản lý kỳ rà soát tuần/tháng trong SolarOne theo múi giờ và phạm vi nhà máy. [Kiểm kê SVE](sve-monitoring-integration-plan-vi.md).

Nếu chọn kết nối tại nhà máy, đề nghị hãng xác nhận RS485/LAN cho **HB-SVE 1P/6K Plus**, firmware/logger, sơ đồ cổng, register map, scaling/endianness, quyền ghi và phục hồi khi mất liên lạc. Datasheet nêu RS485 và LAN tùy chọn. [Trung tâm tài liệu SVE](https://sve.vn/tai-lieu/) · [Đầu mối kỹ thuật](https://sve.vn/lien-he/).

Mẫu trao đổi để người quản trị gửi hãng

```text
We are integrating the owner's authorized SVE Monitoring installation with SolarOne.
Please provide the supported third-party API and authorization process for
HB-SVE 1P/6K Plus, including inventory, latest data, history, energy and alarms.
Please confirm request quotas, source timestamps, retention and history intervals.
For the monthly inverter workbook, please specify supported server authentication,
station/device authorization, file format, validity and expiry, and future-day handling.
For energy allocation, please provide original directional edge fields with their
meter boundaries, units, calendar timezone, missing-value rules and scoped examples.
For live flow, please provide device or meter measurement timestamps, the signed
power convention and source-to-destination pairs if available.
We also need the supported remote-setting contract for work mode, grid charging,
time-based schedules and SOC/voltage limits, including request correlation,
terminal result and fresh device parameter readback.
For optional on-site integration, please provide the applicable RS485/LAN protocol,
firmware/logger compatibility, register map and recovery requirements.
Please advise a secure channel for credentials and a test environment if available.
```

Thông tin bí mật nhập trong nơi cấu hình kết nối của quản trị viên khi adapter đã hỗ trợ. Lượt nghiên cứu hiện tại dùng phiên được cấp để đọc và kiểm UI.

## Bạn nên làm gì trước?

Không phải hãng nào cũng yêu cầu App ID/App Secret. Không cần xin tất cả các hãng cùng lúc. Với tài khoản đang có, GoodWe dùng SEMS+ HK đã được kiểm. Các hãng khác chuẩn bị theo nền tảng và thiết bị thực tế cần kết nối.

| Hãng / nền tảng | Thông tin mà form hiện tại nhận | Hướng dẫn |
|---|---|---|
| Deye Cloud | Quản trị viên cài khóa ứng dụng; người dùng đi qua email/mật khẩu | [Deye](deye-developer-setup-vi.md) |
| SolisCloud | Key ID / Key Secret của tài khoản | [Solis: phân biệt khóa cá nhân và ứng dụng nhiều khách hàng](solis-developer-setup-vi.md) |
| SOLARMAN | App ID / App Secret, tài khoản, mật khẩu, vùng máy chủ | [SOLARMAN](solarman-developer-setup-vi.md) |
| Sungrow / iSolarCloud | App Key / App Secret, tài khoản, mật khẩu, ID nhà máy/điểm đo | [Sungrow](sungrow-developer-setup-vi.md) |
| GoodWe | SEMS+ nhận email/mật khẩu và vùng máy chủ, tự khám phá nhà máy được phép. Đường SEMS cũ có ID nhà máy riêng | [GoodWe và chuyển đổi SEMS+](goodwe-developer-setup-vi.md) |
| Huawei / FusionSolar | Tên tài khoản Northbound / System Code | [Huawei](huawei-developer-setup-vi.md) |
| Growatt | API token và vùng máy chủ | [Growatt](growatt-developer-setup-vi.md) |
| Eybond / SmartESS; thiết bị OEM như Bluesun | Tùy nền tảng/logger; không suy từ logo inverter | [Eybond và Bluesun](eybond-bluesun-developer-setup-vi.md) |

Các trường trên được đối chiếu `src/solar_fleet/providers.py`, adapter và UI; **form có trường không có nghĩa luồng đã nghiệm thu**. Khóa OAuth, token và khóa ký HMAC không thay thế lẫn nhau.

## Một email mới, chưa có nhà máy, có dùng làm tài khoản phát triển không?

Đây là mô hình nên đề nghị hãng xét duyệt cho SolarOne: tài khoản ứng dụng tách khỏi tài khoản chủ nhà máy. Nhưng được cấp khóa ứng dụng **không tự cấp quyền đọc nhà máy của khách hàng**. Cần hãng xác nhận cơ chế chủ nhà máy đồng ý, phạm vi dữ liệu và thu hồi quyền. Không áp dụng câu trả lời của một hãng cho tất cả hãng.

Không chuyển quyền sở hữu, xóa nhà máy, thêm thiết bị giả, dùng serial của người khác hoặc khai mình là nhà lắp đặt nếu không đúng. Không gửi mật khẩu/secret trong chat, Git, ảnh QA hay biểu mẫu không rõ nguồn. Mật khẩu cần dùng là mật khẩu tài khoản hãng; địa chỉ Gmail không có nghĩa dùng mật khẩu Google.

## Hồ sơ đề nghị chuẩn bị

Đây là checklist do dự án đề xuất, không phải tất cả đều là trường bắt buộc của hãng:

1. Email liên hệ chuyên dùng; tên cá nhân/tổ chức và vai trò đúng thực tế.
2. Tên ứng dụng SolarOne, mô tả giám sát nhiều hãng và phạm vi thử nghiệm điều khiển trên một thiết bị.
3. Quốc gia, máy chủ nơi tài khoản/nhà máy đang tồn tại; số nhà máy và tần suất đọc dự kiến thực tế.
4. Website nếu đã có; nếu chưa, ghi đang phát triển nội bộ, không khai URL triển khai giả.
5. Hỏi cơ chế ủy quyền từng khách hàng, hết hạn/thu hồi, hạn mức và chi phí.
6. Callback HTTPS và IP ra ngoài chỉ cung cấp sau khi phía kỹ thuật chốt. Không tự lấy localhost hoặc IP Wi-Fi làm cấu hình production.

## Mẫu thư xin quyền đọc và điều khiển

```text
Subject: Request for monitoring and device-control API access — SolarOne

Hello [vendor] API team,

I am [name], acting as [actual role / organization], in [country].
We are developing SolarOne, a multi-vendor solar monitoring and control application.
We request data access and device-control access for a sandbox or a pilot
limited to a plant and device explicitly authorized by its owner.

Developer contact email: [email]
Monitoring platform and region: [actual app name / server]
Website or development status: [actual information]
Expected pilot scope and polling frequency: [actual estimate]

Please advise:
1. Can a developer account without plants register this application?
2. How does each plant owner authorize and revoke access independently?
3. Which API product, credentials and regional endpoints should we use?
4. What documents, quotas, fees and security requirements apply?
5. Which device models and operations support settings read, command submission,
   terminal status by command ID, fresh device readback and rollback?
6. Is there a sandbox or a restricted control pilot option? Please include
   the supported parameter units, ranges and separate approval steps.

Please send the current application procedure and API documentation.
Please do not send customer passwords. We will review contractual terms
before accepting them and use your approved secure credential channel.

Regards,
[name]
```

Thư hỏi quyền mở trao đổi với bộ phận tích hợp. Hồ sơ chính thức của từng hãng có thể yêu cầu tài khoản, người có thẩm quyền duyệt hoặc thỏa thuận.

## Tình trạng liên hệ ngày 28/11/2026

Đã đối chiếu từng cuộc trao đổi trong Gmail **Đã gửi**. Giờ bên dưới theo giờ Việt Nam. Mỗi thư hỏi về cả giám sát và điều khiển thử theo thiết bị được ủy quyền.

| Hãng | Giờ gửi | Việc còn lại ngoài thư |
|---|---|---|
| Deye | 10:02, bổ sung trong cuộc trao đổi OpenAPI | Cổng EMEA/APAC đã tạo ứng dụng với Station Monitoring, Device Monitoring và Comission Control. Cần cấu hình khóa trong SolarOne rồi xác minh cấp token, quyền theo chủ trạm và lệnh theo model. |
| GoodWe | 09:21 | Xác nhận gói API SEMS+ HK, tài khoản hoặc whitelist, kết quả lệnh và readback. |
| SVE | 10:01 | Xác nhận quyền Remote Setting theo model, Excel tháng phía máy chủ, số đo công tơ có chiều và quy trình thử. |
| Solis | 10:08 | Lấy biểu mẫu Activation Application, đăng ký OAuth/callback và xác nhận hai scope. |
| SOLARMAN | 10:09, đã gửi bổ sung trong Help Center | Ticket **#35251** đã có yêu cầu gói miễn phí với vai trò nhà phát triển và nhà phân phối. Chờ xác nhận điều kiện Smart/Business, Developer Agreement và quyền điều khiển theo inverter. [Ticket](https://helpcenter.solarmanpv.com/portal/en/ticket/216011000024492420) |
| Sungrow | 10:09 | Nộp hồ sơ ứng dụng iSolarCloud đúng vùng sau khi biết gói, AppKey, OAuth và điều kiện Grid control. |
| Huawei | 10:09 | Quản trị viên công ty xác nhận quyền Northbound theo trạm. Xác định kênh điều khiển chính thức theo model. |
| Growatt | 10:10 | Xác minh tài khoản đủ điều kiện cấp token ShineServer và quyền điều khiển bổ sung. |
| Eybond | 10:10 | Xác nhận đường đối tác và company key cho tổ hợp OEM, logger và firmware. |
| Bluesun | 10:10 | Xác nhận model, logger, nền tảng và đường cấp quyền tương thích. |

## Khi hãng trả lời

Bạn chỉ cần báo hãng, tên loại API, trạng thái duyệt, vùng máy chủ và yêu cầu bổ sung; không dán khóa. Cấu hình khóa qua nơi lưu bí mật dành cho quản trị viên sau khi xác nhận connector tương thích.

Trình tự QA: xác nhận đúng nền tảng → kiểm tra đăng nhập chỉ đọc → kiểm danh sách nhà máy được phép → kiểm phạm vi đồng bộ → so tên/SN/thời gian/đơn vị/số đo với app hãng → thử hết hạn/thu hồi. Không bật EMS, lịch tự động hoặc gửi lệnh thiết bị trong lượt đầu.

**GoodWe hiện tại đã có dữ liệu thật qua SEMS+ HK.** Đã kiểm báo cáo hoạt động cho hai biến tần, danh mục và lịch sử báo động. Điều khiển thật và khôi phục vẫn còn mở. Với các hãng khác, xem hướng dẫn riêng và trạng thái connector trước khi nhập thông tin kết nối.
