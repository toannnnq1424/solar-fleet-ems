"""Capture remaining conditional forms; every request stays in owned fixtures."""

import os
from datetime import datetime, timedelta

from playwright.sync_api import expect


def capture_conditional(c):
    p, origin = c.page, c.origin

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
        c.capture(owner, label, variant='conditional:' + owner + ':' + label,
                  notes='Dữ liệu và điều kiện giả lập trong fixture sở hữu riêng; chưa nghiệm thu hãng, không có lệnh thiết bị.')

    def role(account='ui-admin', lang='en'):
        close()
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option('en')
        p.get_by_role('button', name='Sign out', exact=True).click()
        from conftest import login

        login(p, origin, account)
        p.get_by_label('Language / Ngôn ngữ', exact=True).select_option(lang)

    def run(name, fn):
        only = os.environ.get('SOLAR_UI_CAPTURE_CONDITIONAL_ONLY')
        if only and name not in only.split(','):
            return
        try:
            fn()
            for failure in c.failures:
                if failure.get('owner') == 'Điều kiện bổ sung' and failure.get('label') == name:
                    failure['resolved_by'] = c.items[-1]['id']
        except Exception as error:
            c.failures.append({'owner': 'Điều kiện bổ sung', 'label': name, 'error': str(error)[:1100]})
            print('CONDITIONAL FAIL', name, str(error)[:400], flush=True)
            c.persist()

    def maintenance():
        role('ui-review')
        go('incidents/jobs')
        click('+ Create work order')
        d = p.locator('#dialog')
        d.get_by_label('Work title', exact=True).fill('SIMULATOR conditional review')
        click('Create work order', d)
        expect(p.get_by_role('heading', name='SIMULATOR conditional review', exact=True)).to_be_visible()
        click('Plan this work')
        d.get_by_label('Prerequisites and safety notes', exact=True).fill('Fixture only, no hardware')
        d.get_by_label('Step title', exact=True).fill('Inspect simulator')
        d.get_by_label('Instructions', exact=True).fill('Review synthetic connection state')
        d.get_by_label('Reason for this plan or change', exact=True).fill('UI catalogue')
        click('Save', d)
        click('Record result')
        shot('Bảo trì · Thực hiện', 'Ghi kết quả từng bước')
        d.get_by_label('Result', exact=True).select_option('pass')
        d.get_by_label('Measurements / evidence / reason', exact=True).fill('SIMULATOR only')
        click('Save', d)
        p.get_by_role('tab', name='Time entries', exact=True).click()
        click('+ Record work time')
        shot('Bảo trì · Thực hiện', 'Form ghi thời gian thực hiện')
        now = datetime.now().astimezone()
        d.get_by_label('Start', exact=True).fill((now - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M'))
        d.get_by_label('End', exact=True).fill((now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M'))
        d.get_by_label('Work performed', exact=True).fill('Fixture UI review')
        click('Save', d)
        p.get_by_role('tab', name='Execution & Checklist', exact=True).click()
        click('Update status / assignment')
        shot('Bảo trì · Thực hiện', 'Trạng thái và phân công · Form')
        close()
        click('Submit for independent review')
        shot('Bảo trì · Thực hiện', 'Gửi kiểm tra độc lập · Form')
        d.get_by_label('Note', exact=True).fill('Ready for fixture-only independent review')
        click('Save', d)
        shot('Bảo trì · Thực hiện', 'Đang chờ duyệt độc lập')
        role('ui-reviewer')
        go('incidents/jobs')
        p.get_by_label('Search work', exact=True).fill('SIMULATOR conditional review')
        click('Filter work')
        click('Approve completion')
        shot('Bảo trì · Thực hiện', 'Duyệt hoàn thành · Form độc lập')
        d.get_by_label('Note', exact=True).fill('Independent fixture evidence reviewed')
        click('Save', d)
        shot('Bảo trì · Thực hiện', 'Đã duyệt hoàn thành')
        role('ui-review')
        go('incidents/firmware')
        click('+ Stage OTA Upgrade')
        shot('Bảo trì · Firmware', 'Yêu cầu nâng cấp OTA · Chưa gửi thiết bị')
        d.get_by_label('Devices', exact=True).select_option('SIM-DEVICE-0')
        d.get_by_label('Target version', exact=True).fill('SIMULATOR-v2')
        d.get_by_label('SHA-256 hash (64 hex)', exact=True).fill('a' * 64)
        d.get_by_label('Release reference', exact=True).fill('SIMULATOR-NO-BINARY')
        d.get_by_label('Safety notes', exact=True).fill('No device dispatch')
        click('Save request', d)
        expect(d).not_to_be_visible()
        p.get_by_role('row').filter(has_text='SIMULATOR-v2').get_by_role('button', name='Details', exact=True).click()
        shot('Bảo trì · Firmware', 'Chi tiết yêu cầu đã lưu · Không nâng cấp')
    run('maintenance-record-lifecycle', maintenance)

    def local():
        role(lang='vi')
        p.route('**/api/agent/devices', lambda r: r.fulfill(json=[{
            'device_id': 'SIM-LOCAL', 'site_id': 'SIM-SITE-0', 'transport': 'goodwe_udp',
            'vendor': 'goodwe', 'model_series': 'SIMULATOR', 'address': '192.0.2.10',
            'port': 8899, 'enabled': True, 'status': {}}]))
        p.route('**/api/agent/devices/SIM-LOCAL/poll', lambda r: r.fulfill(json={
            'status': 'success', 'points': {'ac_power_w': 2500}}))
        go('reports/main/agent')
        click('Đọc ngay')
        expect(p.locator('#dialog')).to_be_visible()
        shot('Thu thập cục bộ', 'Kết quả đọc · Phản hồi mô phỏng')
        close()
        click('Tắt thu thập')
        shot('Thu thập cục bộ', 'Xác nhận tắt thu thập · Chưa gửi')
        close()
        p.unroute('**/api/agent/devices')
        p.unroute('**/api/agent/devices/SIM-LOCAL/poll')
    run('local-poll-receipt', local)

    def miscellaneous():
        role('ui-review', 'vi')
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('SIM-SITE-0')
        go('operations/main/commission')
        click('+ Ghi kết quả kiểm tra')
        shot('Kiểm tra lắp đặt', 'Form ghi kết quả đối chiếu · Chưa lưu')
        close()
        p.get_by_label('Phạm vi nhà máy', exact=True).select_option('')
        role(lang='vi')
        go('settings/main/connections')
        click('+ Thêm tài khoản hãng')
        choices = p.locator('#dialog .choice-card')
        for index, text in enumerate(choices.all_text_contents()):
            if 'Solis' in text:
                choices.nth(index).click()
                break
        click('Xem lời nhắn gửi đơn vị lắp đặt', p.locator('#dialog'))
        shot('Kết nối hãng', 'Yêu cầu hỗ trợ từ đơn vị lắp đặt')
        close()
        go('settings/main/users')
        p.route('**/api/users/*/enabled', lambda r: r.fulfill(status=503, json={'detail': 'unavailable'}))
        click('Khóa')
        expect(p.locator('#dialog-title')).to_have_text('Lỗi cập nhật')
        shot('Người dùng', 'Không cập nhật được · Lỗi có thông báo')
        close()
        p.unroute('**/api/users/*/enabled')
    run('inspection-help-errors', miscellaneous)

    def records():
        role('ui-review')
        go('devices/document')
        click('+ Add record')
        d = p.locator('#dialog')
        d.get_by_label('Name', exact=True).fill('SIMULATOR · Record review')
        d.get_by_label('Document link / reference', exact=True).fill('SIMULATOR-LOCAL-REFERENCE')
        click('Save', d)
        expect(d).not_to_be_visible()
        row = p.get_by_role('row').filter(has_text='SIMULATOR · Record review')
        row.get_by_role('button', name='View details', exact=True).click()
        shot('Hồ sơ dùng chung', 'Chi tiết hồ sơ tài liệu')
        click('Archive this record', d)
        shot('Hồ sơ dùng chung', 'Xác nhận lưu trữ · Chưa thực hiện')
        role()
        go('operations/rollouts')
        p.get_by_label('Rollout name', exact=True).fill('SIMULATOR · Review rollout')
        p.get_by_label('Setting', exact=True).select_option('SET_RESERVE_SOC')
        p.get_by_label('Value in device profile units', exact=True).fill('10')
        p.locator('.rollout-target input').first.check()
        click('Save draft for review')
        expect(d).to_be_visible()
        shot('Điều khiển · Hàng loạt', 'Chi tiết bản nháp · Chưa điều khiển')
        close()
    run('record-and-rollout-detail', records)
    role(lang='vi')
    c.persist()
