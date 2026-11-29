"""Role/data-dependent UI states, using the existing isolated test contracts."""

from playwright.sync_api import expect


def capture_deep(c):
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
        c.capture(owner, label, variant='deep:' + owner + ':' + label,
                  notes=note or 'Môi trường kiểm thử cô lập; không phải dữ liệu hay nghiệm thu thiết bị thật.')

    def run(owner, label, action):
        try:
            action()
        except Exception as error:
            c.failures.append({'owner': owner, 'label': label, 'error': str(error)[:900]})
            c.persist()
            print('DEEP FAIL', owner, label, str(error)[:200], flush=True)

    def click(label, root=None):
        (root or page.locator('#content')).get_by_role('button', name=label, exact=True).first.click()

    def english_logout():
        close()
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        page.get_by_role('button', name='Sign out', exact=True).click()

    def login(account='ui-admin'):
        from conftest import login as fixture_login

        fixture_login(page, origin, account)
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')

    def details():
        go('devices/main')
        if not page.get_by_role('button', name='Dạng thẻ', exact=True).count():
            click('Danh mục thiết bị')
        click('Dạng thẻ')
        shot('Thiết bị', 'Danh mục dạng thẻ')
        page.locator('.equipment-more-actions').first.click()
        shot('Thiết bị', 'Các thao tác thiết bị')
        close()
        click('Chi tiết & thông số gốc')
        root = page.locator('#dialog')
        root.locator('[role=tablist]').first.wait_for(state='visible')
        tabs = root.locator('[role=tablist]').first.locator('button').all_text_contents()
        for tab in tabs:
            root.get_by_role('tab', name=tab.strip(), exact=True).click()
            shot('Chi tiết thiết bị', tab.strip())
            if tab.strip() == 'Giám sát':
                click('Thông tin cơ bản', root)
                shot('Chi tiết thiết bị', 'Thông tin cơ bản · Drawer')
                page.keyboard.press('Escape')
            if tab.strip() == 'Cấu hình nâng cao':
                group = root.get_by_role('tablist', name='Nhóm cấu hình', exact=True)
                labels = group.locator('button').all_text_contents()
                for label in labels:
                    group.get_by_role('tab', name=label.strip(), exact=True).click()
                    shot('Cấu hình nâng cao thiết bị', label.strip())
    run('Thiết bị', 'Chi tiết và toàn bộ nhóm cấu hình', details)

    def incident():
        go('incidents/main')
        click('+ Tạo cảnh báo')
        shot('Cảnh báo', 'Ghi nhận cảnh báo thủ công')
        dialog = page.locator('#dialog')
        dialog.get_by_label('Tên', exact=True).fill('SIMULATOR · Cảnh báo kiểm tra giao diện')
        dialog.get_by_label('Mô tả', exact=True).fill('Bản ghi giả lập chỉ dùng để mở đầy đủ giao diện xử lý.')
        click('Lưu', dialog)
        expect(page.locator('.incident-directory')).to_contain_text('SIMULATOR · Cảnh báo kiểm tra giao diện')
        page.locator('.incident-open').first.click()
        expect(page.locator('.side-panel')).to_be_visible()
        shot('Cảnh báo', 'Chi tiết cảnh báo có bản ghi')
        group = page.locator('.side-panel [role=tablist]')
        labels = group.locator('button').all_text_contents()
        for label in labels:
            group.get_by_role('tab', name=label.strip(), exact=True).click()
            shot('Chi tiết cảnh báo', label.strip())
        for label in ['Phân loại sự cố', 'Thêm ghi chú', 'Tạo phiếu bảo trì', 'Cập nhật xử lý']:
            close()
            match = page.locator('#content').get_by_role('button', name=label, exact=True)
            if match.count():
                match.first.click()
                shot('Chi tiết cảnh báo', label + ' · Form')
    run('Cảnh báo', 'Hồ sơ và form xử lý', incident)

    def work_orders():
        english_logout()
        login('ui-review')
        go('incidents/jobs')
        click('+ Tạo phiếu bảo trì')
        dialog = page.locator('#dialog')
        dialog.get_by_label('Tên công việc', exact=True).fill('SIMULATOR · Kiểm tra giao diện bảo trì')
        click('Tạo phiếu', dialog)
        expect(page.get_by_role('heading', name='SIMULATOR · Kiểm tra giao diện bảo trì', exact=True)).to_be_visible()
        shot('Bảo trì · Hồ sơ công việc', 'Chi tiết công việc chưa lập kế hoạch')
        # All writes below are disposable local fixture records, not commands.
        label = 'Lập kế hoạch công việc này'
        if not page.get_by_role('button', name=label, exact=True).count():
            label = 'Lập kế hoạch thực hiện'
        if not page.get_by_role('button', name=label, exact=True).count():
            page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
            click('Plan this work')
            page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        else:
            click(label)
        shot('Bảo trì · Hồ sơ công việc', 'Form kế hoạch và checklist')
        # Use the existing authored English form contract for exact field names.
        close()
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        click('Plan this work')
        dialog.get_by_label('Prerequisites and safety notes', exact=True).fill('SIMULATOR only; no equipment')
        dialog.get_by_label('Step title', exact=True).fill('SIMULATOR visual inspection')
        dialog.get_by_label('Instructions', exact=True).fill('Review the fixture UI')
        dialog.get_by_label('Reason for this plan or change', exact=True).fill('UI review fixture')
        click('Save', dialog)
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        shot('Bảo trì · Hồ sơ công việc', 'Checklist đã lập kế hoạch')
        group = page.locator('.workbench-layout [role=tablist]')
        if not group.count():
            group = page.locator('#content [role=tablist]').last
        for label in group.locator('button').all_text_contents():
            group.get_by_role('tab', name=label.strip(), exact=True).click()
            shot('Bảo trì · Hồ sơ công việc', label.strip())
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        click('Update status / assignment')
        shot('Bảo trì · Hồ sơ công việc', 'Form trạng thái và phân công')
        close()
        page.get_by_role('tab', name='Time entries', exact=True).click()
        click('+ Record work time')
        shot('Bảo trì · Hồ sơ công việc', 'Form ghi thời gian')
        close()
        page.get_by_role('tab', name='Execution & Checklist', exact=True).click()
        click('Record result')
        shot('Bảo trì · Hồ sơ công việc', 'Form kết quả checklist')
        close()
        go('incidents/firmware')
        click('+ Stage OTA Upgrade')
        shot('Bảo trì · Firmware', 'Yêu cầu nâng cấp OTA · chỉ bản nháp')
        english_logout()
        login()
    run('Bảo trì', 'Các hồ sơ và form vai trò kỹ thuật', work_orders)

    def charts():
        from test_device_vendor_chart import open_chart

        english_logout()
        _, _, panel, calls = open_chart((page, origin), 'periods')
        shot('Biểu đồ riêng thiết bị', 'Hoạt động · đường công suất')
        for label in ['MPPT', 'Energy monitoring', 'Operating status']:
            panel.get_by_role('button', name=label, exact=True).click()
            shot('Biểu đồ riêng thiết bị', label + ' · Đồ thị')
            table = panel.get_by_role('button', name='Data table', exact=True)
            if table.count():
                table.click()
                shot('Biểu đồ riêng thiết bị', label + ' · Bảng số liệu')
                panel.get_by_role('button', name='Chart', exact=True).click()
        assert calls and page.request.get(origin + '/api/commands').json() == []
        page.unroute('**/api/devices/*/charts')
        close()
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
    run('Thiết bị', 'Bốn nhóm biểu đồ và bảng tương ứng', charts)

    def modes():
        from test_mode_settings import setup

        english_logout()
        panel, state = setup(page, origin)
        state['ttl'] = 600
        panel.get_by_role('button', name='Read mode settings', exact=True).click()
        shot('Chế độ vận hành', 'Cấu hình chế độ · Tổng quan')
        labels = panel.locator('.configured-mode-choice').all_text_contents()
        for index, label in enumerate(labels):
            panel.locator('.configured-mode-choice').nth(index).click()
            shot('Chế độ vận hành', label.replace('\n', ' ').strip())
        page.unroute('**/api/control/device-state/*')
        page.unroute('**/api/devices/*/mode-settings')
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
    run('Điều khiển', 'Cấu hình các chế độ', modes)

    def account_actions():
        go('settings/main/connections')
        menu = page.get_by_role('button', name='Thao tác tài khoản SIMULATOR · GoodWe', exact=True)
        menu.click()
        shot('Tài khoản hãng', 'Menu thao tác tài khoản')
        for label in ['Cập nhật thông tin đăng nhập', 'Đổi thông tin đăng nhập', 'Thu hồi kết nối']:
            target = page.get_by_role('button', name=label, exact=True)
            if target.count() and target.first.is_visible():
                target.first.click()
                shot('Tài khoản hãng', label + ' · Chưa gửi')
                close()
        close()
        click('+ Thêm tài khoản hãng')
        choices = page.locator('dialog[open] .choice-card')
        for index, text in enumerate(choices.all_text_contents()):
            if 'goodwe' in text.lower():
                choices.nth(index).click()
                break
        shot('Kết nối GoodWe', 'Chọn SEMS Portal hoặc SEMS+')
        picker = page.get_by_label('Ứng dụng GoodWe đang dùng', exact=True)
        for option in picker.locator('option').evaluate_all('ns=>ns.map(n=>({value:n.value,label:n.textContent}))'):
            picker.select_option(option['value'])
            shot('Kết nối GoodWe', option['label'] + ' · Điều kiện kết nối')
        next_button = page.locator('dialog[open]').get_by_role('button', name='Tiếp tục', exact=True)
        if next_button.count() and next_button.is_enabled():
            next_button.click()
            shot('Kết nối GoodWe', 'Form xác thực SEMS+')
    run('Tài khoản hãng', 'Thao tác và điều kiện GoodWe', account_actions)

    def comparisons():
        close()
        page.get_by_label('Phạm vi nhà máy', exact=True).select_option('')
        go('reports/comparison')
        for kind in ['So sánh nhà máy điện', 'So sánh thiết bị']:
            page.get_by_role('tab', name=kind, exact=True).click()
            root = page.locator('.comparison-workspace')
            expect(root.locator('.comparison-target input')).not_to_have_count(0)
            expect(root.get_by_label('Hãng', exact=True)).to_be_visible()
            root.locator('.comparison-target input').first.check()
            root.get_by_label('Tên', exact=True).check()
            root.get_by_label('Hãng', exact=True).check()
            expect(root.get_by_role('button', name='Tạo kết quả', exact=True)).to_be_enabled()
            shot('So sánh dữ liệu', kind + ' · Đã chọn')
            click('Tạo kết quả')
            expect(root.locator('.comparison-table')).to_be_visible()
            shot('So sánh dữ liệu', kind + ' · Bảng kết quả')
            click('Đổi lựa chọn')
    run('Báo cáo', 'Hai builder và kết quả', comparisons)

    def other_routes():
        for owner, route, label in [
            ('Cài đặt', 'settings/agents', 'Local Agent và chứng chỉ'),
            ('Cài đặt', 'settings/source_policy', 'Chính sách nguồn dữ liệu'),
            ('Cài đặt', 'settings/notification_policy', 'Chính sách thông báo'),
            ('Cấu hình nhà máy', 'settings/planning', 'Cấu hình tư vấn năng lượng'),
            ('Điều khiển', 'operations/rollouts', 'Soạn cấu hình hàng loạt'),
            ('Lịch vận hành', 'operations/schedule-plans', 'Kiểm tra lịch theo thiết bị'),
            ('Bàn giao', 'operations/handover', 'Biên bản và điều kiện bàn giao'),
            ('Bảo trì', 'incidents/plans', 'Lịch dịch vụ 90 ngày'),
        ]:
            go(route)
            if label == 'Lịch dịch vụ 90 ngày':
                page.get_by_role('tab', name=label, exact=True).click()
            shot(owner, label)
    run('Điều hướng bổ sung', 'Các đường dẫn từ shortcut', other_routes)

    def login_screens():
        english_logout()
        shot('Đăng nhập', 'English · chưa nhập thông tin')
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        shot('Đăng nhập', 'Tiếng Việt · chưa nhập thông tin')
        page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        login()
    run('Đăng nhập', 'Hai ngôn ngữ', login_screens)
    c.persist()
