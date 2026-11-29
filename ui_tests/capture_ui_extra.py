"""Additional explicit review surfaces for capture_all_ui; simulator only."""

from playwright.sync_api import expect


def capture_extra(c):
    page, origin = c.page, c.origin

    def close():
        for _ in range(3):
            if page.locator('dialog[open]').count():
                page.keyboard.press('Escape')

    def go(route):
        close()
        page.goto(origin + '/#' + route)
        c.settle()

    def shot(owner, label, note=''):
        return c.capture(owner, label, variant=owner + ':' + label, notes=note)

    def attempt(owner, label, action):
        try:
            action()
        except Exception as error:
            c.failures.append({'owner': owner, 'label': label, 'error': str(error)[:900]})
            c.persist()
            print('EXTRA FAIL', owner, label, str(error)[:160], flush=True)

    def click(label, root=None):
        root = root or page.locator('#content')
        root.get_by_role('button', name=label, exact=True).first.click()

    def modal(route, owner, label, button):
        go(route)
        click(button)
        expect(page.locator('dialog[open]')).to_have_count(1)
        shot(owner, label)

    # Retry navigation paths whose old exact-text matcher included SVG spaces.
    old = list(c.failures)
    for failure in old:
        if 'path' not in failure:
            continue
        def retry(failure=failure):
            page.get_by_label('Phạm vi nhà máy', exact=True).select_option(
                'SIM-SITE-0' if failure['owner'] == 'Tổng quan' else '')
            c.navigate(failure['owner'], failure['path'])
            shot(failure['owner'], ' / '.join(p[1] for p in failure['path']))
            failure['resolved_by'] = c.items[-1]['id']
        attempt(failure['owner'], 'Khôi phục tab con', retry)
    page.get_by_label('Phạm vi nhà máy', exact=True).select_option('')

    for owner, route, label, button in [
        ('Nhà máy', 'plants/main', 'Thêm nhà máy · bước 1', '+ Thêm nhà máy'),
        ('Người dùng', 'settings/main/users', 'Tạo người dùng', '+ Thêm người dùng'),
        ('Người dùng', 'settings/main/users', 'Phân quyền người dùng', 'Phân quyền'),
        ('Người dùng', 'settings/main/users', 'Đặt lại mật khẩu · chưa gửi', 'Đổi mật khẩu'),
        ('Cài đặt & Hãng', 'settings/main/connections', 'Hướng dẫn kết nối và kiểm thử', 'Hướng dẫn kết nối & kiểm thử'),
        ('Cài đặt & Hãng', 'settings/main/connections', 'Ứng dụng Deye · form quản trị', 'Cấu hình ứng dụng Deye'),
        ('Cài đặt & Hãng', 'settings/main/connections', 'Tạo API key · form chưa gửi', '+ Tạo API key'),
        ('Cài đặt & Hãng', 'settings/main/connections', 'Danh sách API key', 'Xem tất cả'),
        ('Cài đặt & Hãng', 'settings/main/connections', 'Chi tiết kho khóa', 'Xem chi tiết kho khóa'),
        ('Dữ liệu & kết nối', 'reports/main/agent', 'Thêm bộ thu thập cục bộ', 'Thêm biến tần cục bộ'),
        ('Dữ liệu & kết nối', 'reports/main/collection', 'Chỉnh chu kỳ thu thập · chưa lưu', 'Chỉnh sửa'),
        ('Dữ liệu & kết nối', 'reports/main/mapping', 'Soạn ánh xạ', 'Tạo ánh xạ'),
        ('Lịch vận hành', 'operations/main/schedules', 'Soạn lịch tuần', '+ Tạo lịch nháp'),
        ('Quản lý năng lượng', 'operations/main/rules', 'Soạn quy tắc', '+ Tạo quy tắc nháp'),
        ('Cảnh báo', 'incidents/main', 'Tạo cảnh báo', '+ Tạo cảnh báo'),
        ('Bảo trì', 'incidents/jobs', 'Tạo phiếu bảo trì', '+ Tạo phiếu bảo trì'),
        ('Bảo trì', 'incidents/plans', 'Tạo kế hoạch định kỳ', '+ Thêm kế hoạch định kỳ'),
        ('Báo cáo', 'reports/tariff', 'Thêm hồ sơ biểu giá', '+ Thêm hồ sơ'),
    ]:
        attempt(owner, label, lambda owner=owner, route=route, label=label, button=button:
                modal(route, owner, label, button))

    def wizard():
        go('plants/main')
        click('Danh mục nhà máy')
        modal('plants/main', 'Nhà máy', 'Thêm nhà máy · bước 1', '+ Thêm nhà máy')
        page.get_by_label('Tên nhà máy / trạm phát điện', exact=True).fill('SIMULATOR · Nhà máy đánh giá UI')
        for step in range(2, 5):
            click('Tiếp tục →', page.locator('dialog[open]'))
            shot('Nhà máy', f'Thêm nhà máy · bước {step}', 'Chỉ chuyển bước trong bản nháp; không lưu.')
    attempt('Nhà máy', 'Toàn bộ wizard', wizard)

    def schedules():
        modal('operations/main/schedules', 'Lịch vận hành', 'Soạn lịch tuần · trống', '+ Tạo lịch nháp')
        click('+ Thêm khung giờ', page.locator('dialog[open]'))
        shot('Lịch vận hành', 'Chỉnh khung giờ sạc xả')
    attempt('Lịch vận hành', 'Chỉnh khung giờ', schedules)

    def providers():
        go('settings/main/connections')
        click('+ Thêm tài khoản hãng')
        shot('Cài đặt & Hãng', 'Chọn hãng để kết nối')
        count = page.locator('dialog[open] .choice-card').count()
        for index in range(count):
            close()
            click('+ Thêm tài khoản hãng')
            choice = page.locator('dialog[open] .choice-card').nth(index)
            label = choice.inner_text().splitlines()[0]
            choice.click()
            shot('Kết nối hãng', label)
            if label == 'Bluesun':
                for button in ['Kết nối tài khoản SOLARMAN', 'Kết nối SmartESS / Eybond']:
                    close()
                    click('+ Thêm tài khoản hãng')
                    page.locator('dialog[open] .choice-card').nth(index).click()
                    click(button, page.locator('dialog[open]'))
                    shot('Kết nối hãng', 'Bluesun · ' + button)
    attempt('Cài đặt & Hãng', 'Tất cả form kết nối hãng', providers)

    def onboarding():
        go('settings/main/device_onboarding')
        for step in range(1, 5):
            shot('Liên kết thiết bị', f'Bước {step}')
            if step < 4:
                click('Tiếp theo')
    attempt('Liên kết thiết bị', 'Wizard 4 bước', onboarding)

    def protocols():
        go('devices/main')
        click('Công cụ kỹ sư')
        picker = page.get_by_label('Giao thức cần kiểm tra', exact=True)
        options = picker.locator('option').evaluate_all('ns=>ns.map(n=>({value:n.value,label:n.textContent}))')
        for option in options:
            picker.select_option(option['value'])
            shot('Thiết bị · Công cụ kỹ sư', option['label'], 'Trang công cụ hiện có; không kiểm tra kết nối trực tiếp.')
    attempt('Thiết bị', '15 công cụ giao thức', protocols)

    def equipment():
        go('devices/main')
        click('Danh mục thiết bị')
        click('Dạng thẻ')
        shot('Thiết bị', 'Danh mục dạng thẻ')
        page.locator('.equipment-more-actions').first.click()
        shot('Thiết bị', 'Bộ chọn thao tác')
        close()
        click('Chi tiết & thông số gốc')
        root = page.locator('#dialog')
        tabs = root.locator('[role=tablist]').first.locator('button').all_text_contents()
        for tab in tabs:
            root.get_by_role('tab', name=tab.strip(), exact=True).click()
            shot('Thiết bị · Chi tiết', tab.strip())
            if tab.strip() == 'Giám sát':
                click('Thông tin cơ bản', root)
                shot('Thiết bị · Chi tiết', 'Thông tin cơ bản · bảng bên')
                page.keyboard.press('Escape')
            if tab.strip() == 'Điều khiển từ xa':
                options = root.locator('.control-task-card').all()
                for index in range(len(options)):
                    card = root.locator('.control-task-card').nth(index)
                    label = card.get_attribute('aria-label')
                    card.click()
                    shot('Thiết bị · Điều khiển', label)
                    page.keyboard.press('Escape')
    attempt('Thiết bị', 'Chi tiết và tab nội bộ', equipment)

    def topology():
        go('topology/main')
        for button in ['Phân cấp được báo cáo', 'Kết nối', 'Thiết bị']:
            click(button)
            shot('Sơ đồ hệ thống', button)
    attempt('Sơ đồ hệ thống', 'Ba chế độ', topology)

    def map_settings():
        go('settings/main/maps')
        picker = page.locator('.map-settings select').first
        if not picker.count():
            picker = page.locator('#content select').last
        options = picker.locator('option').evaluate_all('ns=>ns.map(n=>({value:n.value,label:n.textContent}))')
        for option in options:
            picker.select_option(option['value'])
            shot('Cài đặt bản đồ', option['label'], 'Chỉ đổi form đang xem, không lưu hoặc tải bản đồ bên ngoài.')
    attempt('Cài đặt bản đồ', 'Các nhà cung cấp', map_settings)

    def global_ui():
        go('overview/main')
        for button, label in [('Tìm kiếm toàn hệ thống', 'Tìm kiếm toàn hệ thống'),
                              ('Thông báo', 'Thông báo'), ('Menu tài khoản', 'Menu tài khoản'),
                              ('Trợ giúp và cài đặt', 'Cài đặt và trợ giúp')]:
            close()
            page.get_by_role('button', name=button, exact=True).first.click()
            shot('Khung ứng dụng', label)
        click('Dữ liệu & quyền điều khiển', page.locator('dialog[open]'))
        shot('Khung ứng dụng', 'Chính sách dữ liệu và điều khiển')
    attempt('Khung ứng dụng', 'Các popup dùng chung', global_ui)

    def model():
        go('devices/main')
        click('Kiểm tra kỹ thuật')
        click('Soạn cấu hình Home Assistant')
        shot('Thiết bị · Kiểm tra kỹ thuật', 'Form kết nối Home Assistant')
        click('Thêm cảm biến')
        shot('Thiết bị · Kiểm tra kỹ thuật', 'Ánh xạ cảm biến Home Assistant')
        click('Mở profile')
        shot('Thiết bị · Kiểm tra kỹ thuật', 'Chi tiết profile và giải mã thanh ghi')
        click('Thêm thanh ghi')
        shot('Thiết bị · Kiểm tra kỹ thuật', 'Nhập số đo thanh ghi')
    attempt('Thiết bị', 'Thư viện model và collection', model)

    def plant_modes():
        close()
        page.get_by_label('Phạm vi nhà máy', exact=True).select_option('SIM-SITE-0')
        go('overview/main/overview')
        for button in ['Mô hình phối cảnh', 'Sơ đồ dòng điện', 'Dạng bảng']:
            target = page.locator('.energy-flow-card').get_by_role('button', name=button, exact=True)
            if not target.count():
                target = page.get_by_role('button', name=button, exact=True)
            target.first.click()
            shot('Tổng quan nhà máy · Dòng điện', button)
        for button in ['Biểu đồ cột', 'Bản đồ nhiệt', 'Bảng số liệu']:
            page.get_by_role('button', name=button, exact=True).click()
            shot('Tổng quan nhà máy · Lịch sử điện năng', button)
    attempt('Tổng quan nhà máy', 'Chế độ sơ đồ và lịch sử', plant_modes)

    # Record source-only gaps separately rather than invent an accepted screen.
    c.persist()
