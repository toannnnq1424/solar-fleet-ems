# Đăng ký ứng dụng Deye cho SolarOne

Kiểm tra trực tiếp cổng Deye lần gần nhất ngày **28/11/2026**. Cổng EMEA/APAC đã tạo ứng dụng và hiển thị khóa cho tài khoản đã đăng nhập. Phạm vi đa khách hàng và quyền ghi theo thiết bị vẫn chờ Deye xác nhận. Giữ mật khẩu, App Secret và token trong kho bí mật của quản trị viên.

## 1. Hiểu đúng tài khoản và khóa

- **Tài khoản A — quản trị ứng dụng:** email riêng để đăng ký/quản lý ứng dụng SolarOne, giữ App ID và App Secret ở máy chủ.
- **Tài khoản B — khách hàng:** tài khoản DeyeCloud đang được cấp quyền xem các nhà máy của khách hàng. Khách hàng không cần biết khóa của ứng dụng.
- Luồng mong muốn: khóa ứng dụng A + xác thực của B → token riêng của B → chỉ danh sách nhà máy B được phép xem. Không chuyển quyền sở hữu nhà máy sang A.

Quick Start chính thức mô tả App ID/App Secret và email/password là các đầu vào riêng, có cả tài khoản cá nhân và business member. Tuy nhiên, tài liệu đã đọc **chưa nói rõ app do A tạo có thể dùng cho B không liên quan**, hoặc A có bắt buộc sở hữu nhà máy khi xét duyệt ứng dụng không. Việc biểu mẫu đăng ký tài khoản cá nhân không hỏi nhà máy không chứng minh ứng dụng đa khách hàng sẽ được duyệt. Cần Deye xác nhận và một lần kiểm thử read-only có sự cho phép của chủ tài khoản.

## 2. Tạo tài khoản DeyeCloud

1. Chuẩn bị một email riêng do bạn kiểm soát lâu dài. Email này là tài khoản quản trị ứng dụng, không phải nơi gom nhà máy khách hàng.
2. Mở [Quick Start](https://developer.deyecloud.com/start), chọn **Create an account on DeyeCloud**. Liên kết hiện tại dẫn đến [trang đăng ký](https://eu1.deyecloud.com/reg/0?language=en).
3. Trang đầu hiện có **Registered owner** và **Registered business** (Installation O&M Provider / Dealer / Manufacturer). Chọn đúng tư cách thực tế; không khai là nhà sản xuất/đơn vị lắp đặt nếu không đúng. Với cá nhân phát triển ứng dụng nhưng không sở hữu nhà máy, nên hỏi Deye bằng thư bên dưới để xác nhận loại tài khoản phù hợp; chữ “owner” không phải bằng chứng chấp thuận mô hình developer-only.
4. Nếu Deye chấp nhận đăng ký cá nhân: chọn **Registered owner → Europe Data Center → Next**. Tài liệu hiện hướng dẫn Europe cho Europe/Africa/Asia Pacific, và hộp chọn developer ghi **EMEA, APAC**, có ví dụ Vietnam. Tài khoản khách hàng đã có phải dùng đúng vùng đã đăng ký, không đổi vùng chỉ theo vị trí hiện tại.
5. Nhập **Please enter E-mail**, bấm **Send**, lấy mã email và nhập **Please enter verification code**. Tự tạo mật khẩu mạnh, nhập lại ở **Please enter the password again**. Không dùng lại mật khẩu email.
6. Tự đọc điều khoản/chính sách quyền riêng tư, tự đánh dấu chấp thuận nếu đồng ý, rồi **Done**. Nếu có CAPTCHA hoặc xác minh bổ sung, tự hoàn tất. Mình chưa tạo tài khoản hay chấp thuận điều khoản thay bạn.

## 3. Đăng nhập developer và tạo Application

1. Mở [Application](https://developer.deyecloud.com/app), bấm **Sign In**.
2. Chọn đúng data center; với tài khoản vừa tạo ở Europe, chọn **EMEA, APAC → Confirm**.
3. Hệ thống chuyển sang đăng nhập DeyeCloud. Tự đăng nhập bằng tài khoản A và xử lý điều khoản nếu được hỏi.
4. Trong **Application**, mở **New Application**. Biểu mẫu EMEA/APAC điền sẵn tài khoản và vùng. Tên công ty là tùy chọn. Chọn **Station Monitoring**, **Device Monitoring** và **Comission Control** theo đúng tên hiển thị trên cổng.
5. Chọn email liên hệ, yêu cầu mã và nhập mã vào biểu mẫu. Đọc thỏa thuận nhà phát triển và các xác nhận đi kèm trước khi chọn **Create Application**.
6. Sau khi tạo, **Application Credentials** hiển thị App ID, App Secret và ba phạm vi. Kiểm tra quyền cho từng lệnh, thiết bị và tài khoản chủ trạm trước khi thử điều khiển. [Thỏa thuận DeyeCloud](https://eu1.deyecloud.com/EU-DeyeCloudDeveloperAgreement-en.html).

## 4. Xác nhận quyền nhiều khách hàng

Kênh hỗ trợ API do [repository chính thức Deye](https://github.com/DeyeCloudDevelopers/deye-openapi-client-sample-code) công bố: **cloudservice@deye.com.cn**. Đây là kênh hỏi API, chưa được xác minh là một quy trình phê duyệt/form bắt buộc riêng. Bạn tự gửi mẫu sau, thay phần trong ngoặc vuông bằng thông tin thật; không đính kèm secrets.

**Subject:** DeyeCloud OpenAPI — developer-only account and multi-customer authorization for SolarOne

```text
Hello DeyeCloud API team,

I am developing SolarOne, a multi-vendor solar monitoring application in Vietnam.
I would like to use a dedicated DeyeCloud account solely to own the application
credentials. This developer account will have no stations or devices.

Customers will retain their own DeyeCloud accounts and station permissions.
With each customer's explicit consent, SolarOne would use its application
credentials together with that customer's supported authentication flow to
obtain a separate token and read only the stations accessible to that customer.
We do not intend to transfer customer stations to the developer account.
For an owner-authorized pilot, we request monitoring and device-control access.
Please identify an approved reversible TOU or battery setting, eligible device
models and firmware, and the contracts for terminal result by orderId, fresh
device settings acquisition and verification after restoration.

Please confirm:
1. Can an account with no stations create and own this application? Which
   registration category should an independent software developer choose?
2. Can App ID/App Secret owned by account A be used with an unrelated customer's
   account B at /v1.0/account/token, or is separate partner approval required?
3. What customer authorization/revocation mechanism is required? Is a hosted
   authorization/OAuth flow available, or is email/password authentication the
   supported approach? Are personal and business-member accounts both supported?
4. Can monitoring-only permissions be enforced by Deye? How are Company IDs,
   station sharing and organizational roles handled for business members?
5. Are separate applications/approvals needed for EU/APAC, Americas and India?
   What are the current quotas, polling limits, costs and production requirements?
6. If an application or partner review is required, please provide the official
   form and the required documents, URLs, security or privacy information.

Developer account email: [your developer account email]
Application name / App ID if already created: [SolarOne / App ID]
Legal entity or independent developer status: [truthful status]
Expected pilot size and polling interval: [your realistic pilot plan, or TBD]

Thank you,
[your name]
```

Thứ tự đề nghị: **xác nhận loại tài khoản nếu chưa rõ → tạo tài khoản → tạo ứng dụng → xác nhận quyền cross-account và các thủ tục phát sinh → cấp quyền/pilot theo hướng dẫn Deye**. Có thể gửi thư ngay trước khi tạo tài khoản, để tránh xin sai loại quyền. Không có bằng chứng về thời hạn phê duyệt nên không hứa số ngày.

## 5. Sau khi được cấp quyền

- Nhập App ID/App Secret một lần trong phần cấu hình ứng dụng Deye dành cho quản trị viên SolarOne; không đưa xuống mã frontend/Git.
- Bạn tự nhập tài khoản B vào màn kết nối. Lượt đầu chỉ xác thực, khám phá nhà máy/thiết bị và đối chiếu số đo/thời điểm với app Deye. Không đổi TOU, sạc/xả, firmware hoặc thông số lưới.
- Trước thử điều khiển, xác nhận Deye trả những trường nào từ thiết bị cho từng mã yêu cầu đọc, giờ thiết bị đọc từng trường và bằng chứng phản hồi đúng tài khoản/thiết bị. Cấu hình Deye Cloud hiện dùng được để kiểm tra tham số hãng báo cáo. SolarOne chỉ chấp nhận làm bằng chứng cho điều khiển khi lần đọc mới được xác minh. [Hợp đồng đọc cấu hình](vendor-source-audit.md#deye_api_001).
- Cần kiểm tra phân tách quyền bằng các tài khoản được bạn cho phép; không thăm dò nhà máy ngoài phạm vi. Đọc đúng dữ liệu của một tài khoản chưa chứng minh SaaS đa tenant an toàn.
- Hiện code SolarOne đã tách form email/password khỏi khóa ứng dụng nhưng thao tác liên kết vẫn dành cho quản trị viên toàn tổ chức. **Khách hàng tự đăng ký/tự liên kết và cách ly đa tenant chưa hoàn thiện.** Việc Deye cho phép cross-account không tự hoàn thành phần này.
- Nếu tài khoản sử dụng Deye qua nền tảng khác, không mặc định email/password đó là tài khoản DeyeCloud OpenAPI tương thích.

## Nguồn và giới hạn

- [Quick Start](https://developer.deyecloud.com/start): đọc bản render ngày 04/10/2026, trang ghi cập nhật 31/03/2025. Có personal/business token flow và Company ID.
- [Application](https://developer.deyecloud.com/app): đã xác minh bộ chọn data center, biểu mẫu EMEA/APAC sau đăng nhập và màn thông tin ứng dụng sau khi chủ tài khoản tạo.
- [Đăng ký DeyeCloud](https://eu1.deyecloud.com/reg/0?language=en): kiểm tra luồng Registered owner, chọn data center và các trường email/mã xác minh/mật khẩu; không nộp form.
- [Mã mẫu chính thức](https://github.com/DeyeCloudDevelopers/deye-openapi-client-sample-code): prerequisites, vị trí khóa, email hỗ trợ.
- [Khuyến nghị sử dụng API của Deye](https://developer.deyecloud.com/best-practices): mỗi thiết bị xử lý một lệnh tại một thời điểm. Theo dõi kết quả cuối trước lệnh kế tiếp. Chờ hãng xác nhận quyền của tài khoản, lệnh và model cụ thể.
- Portal đang thông báo kế hoạch metering/quota/rate limit và sẽ công bố chi tiết sau; cần hỏi giới hạn đang áp dụng thay vì mặc định API miễn phí/không giới hạn.
