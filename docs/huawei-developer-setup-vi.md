# Huawei / FusionSolar: tài khoản Northbound

Kiểm tra ngày 04/10/2026. [Checklist và mẫu thư](vendor-api-access-guide-vi.md).

## Loại thông tin cần phân biệt

Giao diện login Northbound chính thức dùng `userName` và `systemCode`; System Code là mật khẩu của tài khoản API, không phải mặc định App Secret của ứng dụng. Nguồn: [Huawei Login Interface](https://info.support.huawei.com/enterprise/en/doc/EDOC1100307213/9e1a18d2/login-interface). Nội dung được đối chiếu qua chỉ mục tài liệu chính thức; trang mở trực tiếp trả hạn chế truy cập trong đợt này.

## Trình tự đề nghị

1. Giữ tài khoản chủ nhà máy hiện tại. Xác định máy chủ/vùng FusionSolar đang dùng.
2. Quản trị viên công ty vào **System → Company Management → Company Management → Northbound Management → Add** trong SmartPVMS 26.3.0. Chọn nhà máy, thời hạn và năng lực API. Chủ trạm có thể quản lý và thu hồi tại **Plants → Plant → Northbound Authorization**.
3. Gửi mục đích, nhà máy được phép, dữ liệu giám sát, thao tác điều khiển cần thử, thời hạn và tần suất. Hỏi Huawei thao tác điều khiển được cấp qua Northbound hay qua tích hợp SmartLogger riêng cho model/trạm.
4. Nhận tài khoản API, System Code và base URL đúng vùng qua kênh được chỉ định. Xác nhận quyền theo thiết bị, tài liệu gửi lệnh, trạng thái cuối và đọc lại cấu hình.
5. Nếu muốn phục vụ nhiều chủ nhà độc lập, hỏi mô hình ủy quyền được hãng hỗ trợ; không coi tài khoản API của một công ty tự truy cập được mọi tài khoản.

Đường menu ở bước 2 có trong hướng dẫn SmartPVMS 26.3.0. Sự hiện diện trên tài khoản cụ thể còn phụ thuộc vai trò, phiên bản và vùng. [Hướng dẫn quản trị viên](https://info.support.huawei.com/Energy/info/en_US/solar/docView/EDOC1100612098) · [Hướng dẫn chủ trạm](https://info.support.huawei.com/Energy/info/en_US/solar/docView/EDOC1100612094)

## Dùng với SolarOne

Connector nhận `user_name`/`system_code`, không phải email và mật khẩu app thông thường. Quản trị viên chuẩn bị quyền này; người dùng không nên phải đoán System Code. Cấp được tài khoản chưa chứng minh endpoint, vùng, model và đơn vị đã tương thích; cần QA chỉ đọc riêng.
