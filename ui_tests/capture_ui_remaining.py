"""Finish source-inventory gaps in an owned simulator; never use customer data."""

from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect


def capture_remaining(c):
    p, origin = c.page, c.origin

    def close():
        for _ in range(4):
            if p.locator('dialog[open]').count():
                p.keyboard.press('Escape')

    def go(route):
        close()
        p.goto(origin + '/#' + route)
        c.settle()

    def click(label, root=None):
        (root or p.locator('#content')).get_by_role('button', name=label, exact=True).first.click()

    def shot(owner, label):
        c.capture(owner, label, variant='remaining:' + owner + ':' + label,
                  notes='UI đang chạy trong fixture có dữ liệu giả lập; không phải nghiệm thu hãng/thiết bị thật.')

    def run(owner, label, action):
        try:
            action()
        except Exception as error:
            c.failures.append({'owner': owner, 'label': label, 'error': str(error)[:1000]})
            c.persist()
            print('REMAIN FAIL', owner, label, str(error)[:200], flush=True)

    def role(account):
        close()
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        p.get_by_role('button', name='Sign out', exact=True).click()
        from conftest import login

        login(p, origin, account)
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')

    def detail():
        go('devices/main')
        click('Danh mục thiết bị')
        click('Chi tiết & thông số gốc')
        dialog = p.locator('#dialog')
        dialog.locator('[role=tablist]').first.wait_for(state='visible')
        labels = dialog.locator('[role=tablist]').first.locator('button').all_text_contents()
        for label in labels:
            dialog.get_by_role('tab', name=label.strip(), exact=True).click()
            expect(dialog.locator('.device-detail-workspace')).to_be_visible()
            shot('Thiết bị · Các tab chi tiết', label.strip())
            if label.strip() == 'Giám sát':
                click('Thông tin cơ bản', dialog)
                expect(p.locator('.side-panel')).to_be_visible()
                shot('Thiết bị · Các tab chi tiết', 'Hồ sơ cơ bản · Drawer')
                p.keyboard.press('Escape')
            if label.strip() == 'Cấu hình nâng cao':
                group = dialog.get_by_role('tablist', name='Nhóm cấu hình', exact=True)
                for name in group.locator('button').all_text_contents():
                    group.get_by_role('tab', name=name.strip(), exact=True).click()
                    shot('Thiết bị · Nhóm cấu hình gốc', name.strip())
        close()
    run('Thiết bị', 'Toàn bộ tab chi tiết', detail)

    def goodwe():
        go('settings/main/connections')
        click('+ Thêm tài khoản hãng')
        choices = p.locator('dialog[open] .choice-card')
        index = next(i for i, text in enumerate(choices.all_text_contents()) if 'goodwe' in text.lower())
        choices.nth(index).click()
        picker = p.get_by_label('Ứng dụng GoodWe đang dùng', exact=True)
        expect(picker).to_be_visible()
        for value, label in [('unknown', 'Chưa rõ ứng dụng'), ('sems', 'SEMS Portal'), ('sems_plus', 'SEMS+')]:
            picker.select_option(value)
            shot('Kết nối GoodWe', label + ' · Hướng dẫn')
        click('Tôi đã có thông tin kết nối', p.locator('#dialog'))
        shot('Kết nối GoodWe', 'SEMS+ · Form đăng nhập trống')
        close()
        p.get_by_role('button', name='Thao tác tài khoản SIMULATOR · GoodWe', exact=True).click()
        click('Đồng bộ danh mục · xem phạm vi', p.locator('#dialog'))
        shot('Tài khoản hãng', 'Xác nhận phạm vi đồng bộ · chưa chạy')
    run('GoodWe', 'Hướng dẫn và xác thực', goodwe)

    def incident():
        go('incidents/main')
        click('+ Tạo cảnh báo')
        expect(p.locator('#dialog')).to_be_visible()
        shot('Cảnh báo · Hồ sơ', 'Tạo cảnh báo thủ công')
        d = p.locator('#dialog')
        d.get_by_label('Tên', exact=True).fill('SIMULATOR · UI incident')
        d.get_by_label('Mô tả', exact=True).fill('Isolated review record')
        click('Lưu', d)
        expect(p.locator('.incident-directory')).to_contain_text('SIMULATOR · UI incident')
        p.locator('.incident-open').first.click()
        expect(p.locator('.side-panel')).to_be_visible()
        shot('Cảnh báo · Hồ sơ', 'Hồ sơ đang mở')
        group = p.locator('.side-panel [role=tablist]')
        for name in group.locator('button').all_text_contents():
            group.get_by_role('tab', name=name.strip(), exact=True).click()
            shot('Cảnh báo · Chi tiết', name.strip())
        for label in ['Phân loại sự cố', 'Thêm ghi chú', 'Tạo phiếu bảo trì', 'Cập nhật xử lý']:
            close()
            button = p.locator('#content').get_by_role('button', name=label, exact=True)
            if button.count() and button.first.is_visible():
                button.first.click()
                shot('Cảnh báo · Chi tiết', label + ' · Form')
    run('Cảnh báo', 'Bản ghi và các tab chi tiết', incident)

    def chart_tables():
        role('ui-admin')
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        p.get_by_role('button', name='Sign out', exact=True).click()
        from test_device_vendor_chart import open_chart

        _, _, panel, _ = open_chart((p, origin), 'periods')
        for label in ['Operation', 'MPPT', 'Energy monitoring', 'Operating status']:
            panel.get_by_role('button', name=label, exact=True).click()
            expect(panel.get_by_role('button', name='Data table', exact=True)).to_be_visible()
            panel.get_by_role('button', name='Data table', exact=True).click()
            shot('Biểu đồ thiết bị · Bảng', label)
            panel.get_by_role('button', name='Chart', exact=True).click()
        p.unroute('**/api/devices/*/charts')
        close()
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
    run('Biểu đồ', 'Bảng số liệu của bốn nhóm', chart_tables)

    def records():
        role('ui-review')
        for route, owner in [('devices/topology', 'Kết nối thiết bị'),
                              ('devices/network_profile', 'Logger và mạng'),
                              ('devices/document', 'Tài liệu'),
                              ('settings/source_policy', 'Nguồn dữ liệu'),
                              ('settings/notification_policy', 'Thông báo'),
                              ('plants/customer', 'Khách hàng'),
                              ('reports/tariff', 'Biểu giá')]:
            go(route)
            shot(owner, 'Danh mục và điều kiện')
            button = p.locator('#content').get_by_role('button', name='+ Thêm hồ sơ', exact=True)
            if button.count() and button.is_enabled():
                button.click()
                shot(owner, 'Form hồ sơ · chưa lưu')
                close()
        go('incidents/playbooks')
        buttons = p.locator('#content button').all_text_contents()
        for label in buttons:
            if label.strip().startswith('+'):
                click(label.strip())
                shot('Cảnh báo · Hướng dẫn xử lý', 'Form hướng dẫn và checklist')
                close()
                break
        go('incidents/sla')
        shot('Cảnh báo · SLA', 'Sửa ngưỡng phản hồi và xử lý')
        role('ui-admin')
    run('Hồ sơ kỹ thuật', 'Các form theo vai trò', records)

    def preview():
        def control(route):
            response = route.fetch()
            body = response.json()
            body['control_implementation'] = 'complete'
            route.fulfill(response=response, json=body)

        def plan(route):
            body = route.request.post_data_json
            route.fulfill(json={'id': 'SIM-REVIEW-PLAN', 'digest': 'SIMULATOR',
                'intent': body['intent'], 'device_id': body['device_id'],
                'previous': {'value': 10}, 'expected': body['parameters'], 'risks': [],
                'expires_at': (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()})

        p.route('**/api/control/device-state/*', control)
        p.route('**/api/plans', plan)
        go('operations/main/control')
        click('Xem trước thay đổi')
        expect(p.locator('#dialog form')).to_be_visible()
        shot('Điều khiển · Mô phỏng', 'Form nhập thay đổi · chưa xem trước')
        p.locator('#dialog').get_by_label('Giá trị mới (A)', exact=True).fill('11')
        click('Kiểm tra & xem trước', p.locator('#dialog'))
        expect(p.locator('#dialog-title')).to_have_text('Xem trước thay đổi')
        shot('Điều khiển · Mô phỏng', 'Đối chiếu trước sau · chưa xác nhận')
        p.locator('#dialog input[type=checkbox]').check()
        shot('Điều khiển · Mô phỏng', 'Đã đánh dấu xác nhận · không gửi')
        close()
        p.unroute('**/api/control/device-state/*')
        p.unroute('**/api/plans')
    run('Điều khiển', 'Nhập và xem trước', preview)

    def scoped_modes():
        go('overview/main')
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('SIM-SITE-0')
        go('overview/main/overview')
        flow = p.locator('.energy-flow-card')
        if not flow.count():
            flow = p.locator('.energy-flow-panel')
        for label in ['Sơ đồ nhà máy', 'Biến tần']:
            click(label)
            shot('Tổng quan nhà máy · Sơ đồ', label)
        go('overview/main/overview')
        for label in ['Điều khiển', 'Lịch', 'Kiểm tra']:
            block = p.locator('.overview-action-tabs')
            block.get_by_role('button', name=label, exact=True).click()
            shot('Tổng quan nhà máy · Thao tác nhanh', label)
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('')
    run('Nhà máy', 'Sơ đồ riêng và thao tác nhanh', scoped_modes)

    def permission_states():
        role('ui-viewer')
        for route, owner, label in [('operations/main/control', 'Điều khiển', 'Vai trò chỉ xem'),
                                     ('settings/main/connections', 'Tài khoản hãng', 'Vai trò chỉ xem'),
                                     ('settings/main/users', 'Người dùng', 'Không đủ quyền quản trị'),
                                     ('devices/main', 'Thiết bị', 'Danh mục ở vai trò chỉ xem')]:
            go(route)
            shot(owner, label)
        role('ui-admin')
    run('Phân quyền', 'Các trạng thái bị giới hạn', permission_states)

    def failure_states():
        go('overview/main')
        p.route('**/api/fleet/devices-overview*', lambda r: r.fulfill(status=503, json={'detail': 'PRIVATE_FIXTURE_DETAIL'}))
        go('devices/main')
        shot('Lỗi dùng chung', 'Không tải được trang · có thử lại')
        p.unroute('**/api/fleet/devices-overview*')
        go('devices/main')
        click('Danh mục thiết bị')
        p.get_by_label('Tìm thiết bị', exact=True).fill('NO-SUCH-SIMULATOR-EQUIPMENT')
        shot('Danh mục thiết bị', 'Bộ lọc không có kết quả')
        p.get_by_label('Tìm thiết bị', exact=True).fill('')
        click('Dạng thẻ')
        shot('Danh mục thiết bị', 'Thẻ thiết bị · UI cuối')
    run('Trạng thái rỗng và lỗi', 'Trạng thái dùng chung', failure_states)

    def hierarchy():
        from test_topology_relationship_tree import payload

        data = payload()
        data['nodes'][2]['name'] = 'SIMULATOR · Cụm pin xưởng'
        p.route('**/topology-detail', lambda route: route.fulfill(json=data))
        go('topology/main')
        click('Phân cấp được báo cáo')
        expect(p.locator('[role=treeitem]')).not_to_have_count(0)
        shot('Sơ đồ hệ thống', 'Cây biến tần · cụm pin · từng cổng')
        p.locator('.system-hierarchy-item[data-device-id="sim-port-one"] > .system-equipment-card').click()
        shot('Sơ đồ hệ thống', 'Chọn pin con · inspector riêng')
        click('Kết nối')
        shot('Sơ đồ hệ thống', 'Nhánh kết nối đã khai báo')
        p.unroute('**/topology-detail')
    run('Sơ đồ hệ thống', 'Cây và kết nối có dữ liệu', hierarchy)

    def agent_and_onboarding():
        go('settings/agents')
        click('+ Đăng ký Local Agent')
        shot('Local Agent', 'Form đăng ký và phạm vi thiết bị')
        close()
        role('ui-review')
        go('devices/main')
        button = p.get_by_role('button', name='+ Đăng ký thiết bị', exact=True)
        if button.count():
            button.click()
            shot('Thiết bị', 'Đăng ký thủ công · form kỹ thuật')
        close()
        role('ui-admin')
        go('settings/main/device_onboarding')
        click('Xem chi tiết')
        shot('Liên kết thiết bị', 'Inspector thiết bị trong wizard')
        target = p.get_by_role('button', name='Đặt tên thiết bị', exact=True)
        if target.count():
            target.click()
            shot('Liên kết thiết bị', 'Form đặt tên thiết bị')
    run('Thiết bị và Local Agent', 'Đăng ký và đặt tên', agent_and_onboarding)

    def quick_customer():
        go('plants/main')
        click('Khách hàng & Chủ đầu tư')
        click('+ Thêm Khách hàng mới')
        shot('Nhà máy', 'Tạo khách hàng và chủ đầu tư')
        close()
        go('settings/main/site_config')
        button = p.get_by_role('button', name='Thêm phiên bản giá nhập', exact=True)
        if button.count():
            button.click()
            shot('Biểu giá nhập', 'Phiên bản hiệu lực và khung giờ')
    run('Khách hàng và biểu giá', 'Form riêng', quick_customer)
    c.persist()
