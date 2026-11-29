"""Source-led remaining UI review surfaces, owned in-memory simulator only."""

import os
from datetime import datetime, timedelta, timezone

from playwright.sync_api import expect


def capture_audit(c):
    p, origin = c.page, c.origin
    outcomes = {}

    def close():
        for _ in range(5):
            if p.locator('dialog[open]').count():
                p.keyboard.press('Escape')

    def go(route):
        close()
        p.goto(origin + '/#' + route)
        c.settle()

    def click(label, root=None):
        (root or p.locator('#content')).get_by_role('button', name=label, exact=True).first.click()

    def shot(owner, label):
        return c.capture(owner, label, variant='audit:' + owner + ':' + label,
                         notes='UI kiểm thử cô lập. Bản ghi và phản hồi mô phỏng, không dùng phiên khách hàng hoặc gửi lệnh.')

    def run(key, action):
        only = os.environ.get('SOLAR_UI_CAPTURE_AUDIT_ONLY', '').split(',')
        if only != [''] and key not in only:
            return
        try:
            action()
            outcomes[key] = c.items[-1]['id']
        except Exception as error:
            c.failures.append({'owner': 'Bổ sung kiểm kê', 'label': key, 'error': str(error)[:1200]})
            print('AUDIT FAIL', key, str(error)[:450], flush=True)
        c.persist()

    def role(account='ui-admin', language='vi'):
        close()
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        p.get_by_role('button', name='Sign out', exact=True).click()
        from conftest import login

        login(p, origin, account)
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option(language)

    def wizard():
        go('plants/main')
        click('Danh mục nhà máy')
        click('+ Thêm nhà máy')
        expect(p.locator('#dialog')).to_be_visible()
        shot('Nhà máy · Tạo mới', 'Bước 1 · Hồ sơ nhà máy')
        p.get_by_label('Tên nhà máy / trạm phát điện', exact=True).fill('SIMULATOR · Nhà máy đánh giá UI')
        for step in range(2, 5):
            click('Tiếp tục →', p.locator('#dialog'))
            shot('Nhà máy · Tạo mới', f'Bước {step} · Chưa tạo hồ sơ')
    run('plant-wizard', wizard)

    def comparisons():
        go('reports/comparison')
        root = p.locator('.comparison-workspace')
        root.get_by_role('tab', name='So sánh thiết bị', exact=True).click()
        expect(root.locator('.comparison-target input')).not_to_have_count(0)
        for label in ['Tên', 'Công suất AC', 'Lượng điện năng phát']:
            root.get_by_label(label, exact=True).check()
        root.locator('.comparison-target input').first.check()
        expect(root.get_by_role('button', name='Tạo kết quả', exact=True)).to_be_enabled()
        click('Tạo kết quả', root)
        expect(root.locator('.comparison-table')).to_be_visible()
        shot('So sánh dữ liệu', 'So sánh thiết bị · Kết quả và xuất dữ liệu')
    run('equipment-comparison-result', comparisons)

    def hierarchy():
        from test_topology_relationship_tree import header, payload

        p.route('**/topology-detail', lambda r: r.fulfill(json=payload()))
        go('topology/main')
        click('Phân cấp được báo cáo')
        expect(header(p, 'sim-port-one')).to_be_visible()
        header(p, 'sim-port-one').click()
        shot('Sơ đồ hệ thống', 'Chọn pin con · Inspector và nhánh riêng')
        click('Kết nối')
        shot('Sơ đồ hệ thống', 'Đường kết nối của cây có dữ liệu')
        p.unroute('**/topology-detail')
    run('hierarchy-inspector', hierarchy)

    def incident():
        go('incidents/main')
        click('+ Tạo cảnh báo')
        d = p.locator('#dialog')
        d.get_by_label('Tên', exact=True).fill('SIMULATOR · Audit incident')
        d.get_by_label('Mô tả', exact=True).fill('Disposable isolated UI review')
        click('Lưu', d)
        expect(p.locator('.incident-open')).not_to_have_count(0)
        p.locator('.incident-open').first.click()
        panel = p.locator('.side-panel')
        expect(panel).to_be_visible()
        click('Phân loại / ghi nguyên nhân', panel)
        shot('Cảnh báo · Xử lý', 'Form phân loại và ghi nguyên nhân')
        p.keyboard.press('Escape')
        shot('Cảnh báo · Xử lý', 'Ghi chú điều tra và phân công xử lý')
        link = panel.get_by_role('button', name='Tạo phiếu bảo trì', exact=True)
        if link.count():
            link.click()
            shot('Cảnh báo · Xử lý', 'Tạo công việc từ cảnh báo')
    run('incident-response', incident)

    def mapping():
        role(language='en')
        from test_mapping_screens import create_mapping

        create_mapping(p, origin)
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
        shot('Ánh xạ dữ liệu', 'Danh mục có bản nháp')
        for label in ['Mô phỏng', 'Lịch sử', 'Chỉnh sửa']:
            click(label)
            expect(p.locator('#dialog')).to_be_visible()
            shot('Ánh xạ dữ liệu', label + ' · Bản nháp kiểm thử')
            close()
        role('ui-review')
        go('reports/mapping')
        click('Duyệt độc lập')
        shot('Ánh xạ dữ liệu', 'Duyệt độc lập · Chưa áp dụng')
        role()
    run('mapping-record', mapping)

    def accounts():
        role()
        go('settings/main/connections')
        click('Xem trạng thái')
        shot('Kết nối · Bảo mật', 'Chứng chỉ Local Agent · Trạng thái triển khai')
        close()
        # The displayed string is deliberately invalid, not the credential
        # generated by the isolated backend. No token is exported in the bundle.
        def issue(route):
            response = route.fetch()
            body = response.json()
            body['token'] = 'SIMULATOR-PREVIEW-NOT-A-CREDENTIAL'
            route.fulfill(response=response, json=body)
        p.route('**/api/access-keys', issue)
        click('+ Tạo API key')
        d = p.locator('#dialog')
        d.get_by_label('Tên khóa', exact=True).fill('SIMULATOR · Review key')
        d.locator('input[type=checkbox]').first.check()
        with p.expect_response(lambda r: r.url.endswith('/api/access-keys') and r.request.method == 'POST') as created:
            click('Tạo API key', d)
        assert created.value.status == 201, 'Fixture API key status: ' + str(created.value.status)
        expect(p.get_by_label('API key', exact=True)).to_have_value('SIMULATOR-PREVIEW-NOT-A-CREDENTIAL')
        shot('Kết nối · Bảo mật', 'Hiển thị khóa một lần · Chuỗi mẫu vô hiệu')
        close()
        p.unroute('**/api/access-keys')
        click('Xem tất cả')
        click('Thu hồi', p.locator('#dialog'))
        shot('Kết nối · Bảo mật', 'Xác nhận thu hồi khóa · Chưa gửi')
        close()
        go('settings/agents')
        p.route('**/api/agents', issue)
        click('+ Đăng ký Local Agent')
        d = p.locator('#dialog')
        d.get_by_label('Tên', exact=True).fill('SIMULATOR · Review agent')
        d.locator('input[type=checkbox]').first.check()
        with p.expect_response(lambda r: r.url.endswith('/api/agents') and r.request.method == 'POST') as created:
            click('Lưu', d)
        assert created.value.status == 201, 'Fixture agent status: ' + str(created.value.status)
        expect(d.get_by_label('Token', exact=True)).to_have_value('SIMULATOR-PREVIEW-NOT-A-CREDENTIAL')
        shot('Local Agent', 'Token một lần · Chuỗi mẫu vô hiệu')
        close()
        p.unroute('**/api/agents')
        click('Thu hồi token')
        shot('Local Agent', 'Xác nhận thu hồi kết nối · Chưa gửi')
    run('one-time-key-forms', accounts)

    def journal():
        def listing(r):
            r.fulfill(json={'items': [{'id': 'SIM-VERIFY', 'raw_status': 'VERIFYING',
                'command_name': 'Giới hạn sạc', 'command_name_en': 'Charge limit',
                'device_name': 'SIMULATOR inverter', 'verification_level': 'warn'}],
                'total_items': 1, 'total_pages': 1, 'current_page': 1})
        p.route('**/api/journal/commands?*', listing)
        p.route('**/api/journal/commands/SIM-VERIFY', lambda r: r.fulfill(json={
            'command': {'id': 'SIM-VERIFY', 'status': 'VERIFYING', 'intent': 'SET_MAX_CHARGE_CURRENT',
                'command_name': 'Giới hạn sạc', 'command_name_en': 'Charge limit', 'device_name': 'SIMULATOR inverter'},
            'stages': [{'status': 'VERIFYING', 'name': 'VERIFYING', 'timestamp': '2026-10-25T01:00:00Z'}]}))
        go('operations/main/journal')
        panel = p.locator('.journal-detail-card')
        expect(panel).to_be_visible()
        shot('Nhật ký · Chi tiết lệnh', 'Tiến trình chờ đối chiếu · Phản hồi mô phỏng')
        for label in ['Thông tin chung', 'Tiến trình']:
            b = panel.get_by_role('button', name=label, exact=True)
            if b.count():
                b.click()
                shot('Nhật ký · Chi tiết lệnh', label)
        p.unroute('**/api/journal/commands?*')
        p.unroute('**/api/journal/commands/SIM-VERIFY')
    run('journal-detail', journal)

    def handover():
        role('ui-review')
        p.route('**/api/sites/*/handover', lambda r: r.fulfill(json={
            'ready': True, 'checks': [{'check': 'topology', 'result': 'PASS', 'evidence': 'SIMULATOR ONLY'}],
            'blocking_incidents': []}))
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('SIM-SITE-0')
        go('operations/handover')
        click('Ghi nhận bàn giao')
        shot('Bàn giao', 'Biên bản · Checklist giả lập đạt · Chưa ghi nhận')
        close()
        p.unroute('**/api/sites/*/handover')
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('')
        role()
    run('handover-form', handover)

    def command_preview():
        role()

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
        d = p.locator('#dialog')
        expect(d.locator('form')).to_be_visible()
        shot('Điều khiển · Mô phỏng', 'Form nhập · Nhãn dùng chung từ schema')
        d.get_by_label('Giá trị mới (A)', exact=True).fill('11')
        click('Kiểm tra & xem trước', d)
        expect(d.locator('table')).to_contain_text('Giá trị mới (A)')
        shot('Điều khiển · Mô phỏng', 'Xem trước · Tên rõ và đơn vị đúng khóa')
        d.locator('input[type=checkbox]').check()
        shot('Điều khiển · Mô phỏng', 'Đã xác nhận tác động · Không gửi lệnh')
        d.locator('details summary').click()
        shot('Điều khiển · Mô phỏng', 'Mở tên trường đối chiếu cho kỹ thuật viên')
        close()
        p.unroute('**/api/control/device-state/*')
        p.unroute('**/api/plans')
        go('overview/main')
        p.set_viewport_size({'width': 390, 'height': 844})
        p.get_by_role('button', name='Danh mục', exact=True).click()
        shot('Khung ứng dụng', 'Sidebar di động đang mở')
    run('command-preview', command_preview)

    if os.environ.get('SOLAR_UI_CAPTURE_AUDIT_ONLY') == 'conditional-forms':
        from capture_ui_conditional import capture_conditional

        capture_conditional(c)

    for failure in c.failures:
        if failure.get('owner') == 'Bổ sung kiểm kê' and failure.get('label') in outcomes:
            failure['resolved_by'] = outcomes[failure['label']]
        if failure.get('owner') == 'Nhà máy' and 'plant-wizard' in outcomes:
            failure['resolved_by'] = outcomes['plant-wizard']
        elif failure.get('owner') == 'Cảnh báo':
            found = next((s['id'] for s in c.items if s['label'] == 'Tạo cảnh báo thủ công'), None)
            if found:
                failure['resolved_by'] = found
        elif failure.get('owner') == 'Thiết bị':
            found = next((s['id'] for s in c.items if s['label'] == 'Hồ sơ cơ bản · Drawer'), None)
            if found:
                failure['resolved_by'] = found
        elif failure.get('owner') == 'Báo cáo' and 'equipment-comparison-result' in outcomes:
            failure['resolved_by'] = outcomes['equipment-comparison-result']
        elif failure.get('owner') == 'Sơ đồ hệ thống' and 'hierarchy-inspector' in outcomes:
            failure['resolved_by'] = outcomes['hierarchy-inspector']
    c.persist()
