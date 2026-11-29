"""Explicit UI review export. In-memory fixture only, never the signed-in app.

Run with the project's UI Python and --output outside the checkout. Browser
outbound requests are denied; the owned server's fixture marker is mandatory.
No save/dispatch/delete/enable button is explored automatically.
"""

import argparse
import hashlib
import json
import os
import re
import socket
import subprocess
import sys
import time
import unicodedata
import urllib.request
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
NAV = ['Tổng quan', 'Nhà máy', 'Sơ đồ hệ thống', 'Bản đồ', 'Thiết bị', 'Điều khiển',
       'Lịch vận hành', 'Quản lý năng lượng', 'Dữ liệu & kết nối', 'Cảnh báo',
       'Báo cáo', 'Bảo trì', 'Nhật ký', 'Người dùng', 'Cài đặt & Hãng']
GROUPS = '#content [role=tablist], #content .overview-subtabs'


def slug(value):
    value = unicodedata.normalize('NFKD', value).encode('ascii', 'ignore').decode().lower()
    return re.sub('[^a-z0-9]+', '-', value).strip('-')[:100]


class Catalog:
    def __init__(self, page, origin, output, resume=False):
        self.page, self.origin, self.output = page, origin, output
        self.items, self.aliases, self.failures, self.errors = [], [], [], []
        self.seen = {}
        if resume and (output / 'manifest.json').exists():
            old = json.loads((output / 'manifest.json').read_text())
            self.items, self.aliases = old['screens'], old.get('aliases', [])
            self.failures, self.errors = old.get('failures', []), old.get('browser_errors', [])
            self.seen = {item['_key']: item['id'] for item in self.items if '_key' in item}
        page.on('pageerror', lambda error: self.errors.append(str(error)))
        (output / 'screenshots' / 'desktop').mkdir(parents=True, exist_ok=True)
        (output / 'screenshots' / 'mobile').mkdir(parents=True, exist_ok=True)

    def persist(self):
        data = {'source': 'ISOLATED_SIMULATOR', 'customer_session_used': False,
                'screens': self.items, 'aliases': self.aliases, 'failures': self.failures,
                'browser_errors': self.errors}
        (self.output / 'manifest.json').write_text(json.dumps(data, ensure_ascii=False, indent=2))

    def settle(self):
        expect(self.page.locator('#content')).not_to_be_empty(timeout=15000)
        expect(self.page.locator('#content .progress-loading')).to_have_count(0, timeout=15000)
        self.page.evaluate('()=>document.fonts.ready')
        self.page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')

    def groups(self):
        return self.page.locator(GROUPS).evaluate_all('''nodes=>nodes.filter(n=>n.getClientRects().length)
          .map(n=>[...n.querySelectorAll('button')].map(b=>({label:b.textContent.trim(),
            selected:b.getAttribute('aria-selected')==='true'||b.getAttribute('aria-pressed')==='true'||
              b.classList.contains('active')})))''')

    def capture(self, owner, label, *, variant='', force=False, notes=''):
        if self.page.locator('#content').count():
            self.settle()
        data = self.page.evaluate('''()=>({route:location.hash,title:document.querySelector('h1')?.textContent,
          text:document.querySelector('dialog[open]')?.innerText||document.querySelector('#content')?.innerText||document.body.innerText,
          headings:[...document.querySelectorAll('#content h2,#content h3,dialog[open] h2')].map(n=>n.textContent),
          actions:[...document.querySelectorAll('#content button,dialog[open] button')].filter(n=>n.getClientRects().length)
            .map(n=>({label:n.getAttribute('aria-label')||n.textContent.trim(),disabled:n.disabled})),
          overflow:document.documentElement.scrollWidth>innerWidth+1,
          alerts:[...document.querySelectorAll('#content [role=alert]')].filter(n=>n.getClientRects().length).map(n=>n.textContent)})''')
        groups = self.groups()
        active = [[b['label'] for b in group if b['selected']] for group in groups]
        key = json.dumps([data['route'], data['title'], active, variant], ensure_ascii=False)
        if not force and key in self.seen:
            self.aliases.append({'owner': owner, 'label': label, 'same_as': self.seen[key]})
            return self.seen[key]
        index = len(self.items) + 1
        ident = f'UI-{index:03}'
        base = ident + '-' + slug(owner + '-' + label)
        files = []
        for mode, width, height, theme in [('desktop', 1440, 1000, 'light'), ('mobile', 390, 844, 'dark')]:
            self.page.set_viewport_size({'width': width, 'height': height})
            self.page.evaluate('theme=>document.documentElement.dataset.theme=theme', theme)
            self.page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
            file = f'screenshots/{mode}/{base}.jpg'
            self.page.screenshot(path=str(self.output / file), full_page=True, type='jpeg', quality=85)
            files.append({'file': file, 'width': width, 'height': height, 'theme': theme,
                          'sha256': hashlib.sha256((self.output / file).read_bytes()).hexdigest(),
                          'horizontal_overflow': self.page.evaluate('document.documentElement.scrollWidth>innerWidth+1')})
            # Full-page images do not reveal a clipped native dialog. Capture
            # overlapping real scroll views; never stretch the UI for a proof.
            panels = self.page.locator('dialog[open]').all()
            if panels:
                panel = panels[-1]
                geometry = panel.evaluate('n=>({height:n.clientHeight,total:n.scrollHeight})')
                step = max(1, int(geometry['height'] * .8))
                if geometry['total'] > geometry['height'] + 30:
                    for part, position in enumerate(range(step, geometry['total'], step), 2):
                        panel.evaluate('(n,y)=>n.scrollTop=y', position)
                        part_file = f'screenshots/{mode}/{base}-part{part:02}.jpg'
                        panel.screenshot(path=str(self.output / part_file), type='jpeg', quality=85)
                        files.append({'file': part_file, 'width': width, 'height': geometry['height'],
                                      'theme': theme, 'part': part, 'dialog_scroll_top': position,
                                      'sha256': hashlib.sha256((self.output / part_file).read_bytes()).hexdigest(),
                                      'horizontal_overflow': False})
                    panel.evaluate('n=>n.scrollTop=0')
        self.page.set_viewport_size({'width': 1440, 'height': 1000})
        self.page.evaluate("document.documentElement.dataset.theme='light'")
        item = {'id': ident, 'owner': owner, 'label': label, 'source': 'ISOLATED_SIMULATOR',
                'route': data['route'], 'selected_tabs': active, 'headings': data['headings'],
                'actions': data['actions'], 'files': files, 'notes': notes,
                'visible_alerts': data['alerts'], 'text': data['text'], '_key': key}
        self.items.append(item)
        self.seen[key] = ident
        self.persist()
        print(f'{ident} {owner} / {label}', flush=True)
        return ident

    def navigate(self, owner, path=()):
        self.page.set_viewport_size({'width': 1440, 'height': 1000})
        for dialog in self.page.locator('dialog[open]').all():
            if dialog.is_visible():
                self.page.keyboard.press('Escape')
        self.page.get_by_role('navigation', name='Điều hướng chính').get_by_role('button', name=owner, exact=True).click()
        self.settle()
        for group, label in path:
            row = self.page.locator(GROUPS).nth(group)
            row.locator('button').filter(has_text=re.compile(r'^\s*' + re.escape(label) + r'\s*$')).click()
            self.settle()

    def tabs(self, owner, *, scope=''):
        if scope:
            self.page.get_by_label('Phạm vi nhà máy', exact=True).select_option(scope)
            self.settle()
        queue, explored = [()], set()
        while queue:
            path = queue.pop(0)
            try:
                self.navigate(owner, path)
                groups = self.groups()
                active = [[b['label'] for b in g if b['selected']] for g in groups]
                signature = json.dumps([self.page.url.split('#')[-1], active, groups], ensure_ascii=False)
                if signature in explored:
                    continue
                explored.add(signature)
                label = ' / '.join(p[1] for p in path) or 'Màn chính'
                self.capture(owner + (' · Nhà máy' if scope else ''), label)
                if len(path) < 4:
                    for index, group in enumerate(groups):
                        for tab in group:
                            if tab['label'] and not tab['selected']:
                                candidate = (*path, (index, tab['label']))
                                if candidate not in queue:
                                    queue.append(candidate)
            except Exception as error:
                self.failures.append({'owner': owner, 'path': path, 'error': str(error)[:800]})
                self.persist()
                print('FAIL', owner, path, str(error)[:180], flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--phase', choices=['navigation', 'extra', 'deep', 'remaining', 'audit', 'all'], default='all')
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise SystemExit('The review bundle must be outside the checkout')
    output.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0))
        port = reservation.getsockname()[1]
    origin = f'http://127.0.0.1:{port}'
    with (ROOT / 'work/gw50/capture-server.log').open('w') as log:
        process = subprocess.Popen([sys.executable, 'tests/ui_fixture.py', '--port', str(port)], cwd=ROOT,
                                   env={**os.environ, 'SOLAR_UI_FIXTURE_RUN_ID': run_id}, stdout=log, stderr=log)
        try:
            deadline = time.monotonic() + 20
            while True:
                try:
                    with urllib.request.urlopen(origin + '/api/fixture-marker', timeout=1) as response:
                        marker = json.load(response)
                    assert marker == {'fixture': 'SIMULATOR', 'run_id': run_id}
                    break
                except (OSError, TimeoutError):
                    if time.monotonic() > deadline or process.poll() is not None:
                        raise RuntimeError('Owned fixture unavailable')
                    time.sleep(.1)
            with sync_playwright() as pw:
                browser = pw.chromium.launch(headless=True)
                context = browser.new_context(viewport={'width': 1440, 'height': 1000}, service_workers='block')
                context.add_init_script("localStorage.setItem('solar-fleet-language','en');")
                context.route('**/*', lambda r: r.continue_() if urlsplit(r.request.url).netloc == urlsplit(origin).netloc else r.abort())
                page = context.new_page()
                page.set_default_timeout(8000)
                page.goto(origin)
                page.get_by_label('Local account', exact=True).fill('ui-admin')
                page.get_by_label('Password', exact=True).fill('LOCAL-UI-REVIEW-ONLY-2026')
                page.get_by_role('button', name='Open workspace →', exact=True).click()
                page.locator('.topbar').wait_for()
                page.get_by_label('Language / Ngôn ngữ', exact=True).select_option('vi')
                catalog = Catalog(page, origin, output, resume=args.phase in ['extra', 'deep', 'remaining', 'audit'])
                if args.phase not in ['extra', 'deep', 'remaining', 'audit']:
                    for owner in NAV:
                        catalog.tabs(owner)
                    page.get_by_label('Phạm vi nhà máy', exact=True).select_option('SIM-SITE-0')
                    catalog.tabs('Tổng quan', scope='SIM-SITE-0')
                if args.phase in ['extra', 'all']:
                    from capture_ui_extra import capture_extra

                    capture_extra(catalog)
                if args.phase in ['deep', 'all']:
                    from capture_ui_deep import capture_deep

                    capture_deep(catalog)
                if args.phase in ['remaining', 'all']:
                    from capture_ui_remaining import capture_remaining

                    capture_remaining(catalog)
                if args.phase in ['audit', 'all']:
                    from capture_ui_audit import capture_audit

                    capture_audit(catalog)
                assert page.request.get(origin + '/api/commands').json() == []
                catalog.persist()
                (ROOT / 'work/gw50/navigation-receipt.json').write_text(json.dumps({
                    'screens': len(catalog.items), 'failures': catalog.failures, 'errors': catalog.errors,
                    'commands': 0, 'external_requests_blocked': True, 'fixture_process_owned': True,
                }, ensure_ascii=False, indent=2))
                context.close()
                browser.close()
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == '__main__':
    main()
