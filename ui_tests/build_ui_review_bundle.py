"""Validate and package the isolated UI catalogue, outside the checkout.

Run with a Python environment containing Pillow. This does not access SolarOne,
the vendor, credentials, cookies or a browser. Internal capture traces stay out
of the review archive.
"""

import argparse
import csv
import hashlib
import html
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
NAV = ['Tổng quan', 'Nhà máy', 'Sơ đồ hệ thống', 'Bản đồ', 'Thiết bị', 'Điều khiển',
       'Lịch vận hành', 'Quản lý năng lượng', 'Dữ liệu & kết nối', 'Cảnh báo',
       'Báo cáo', 'Bảo trì', 'Nhật ký', 'Người dùng', 'Cài đặt & Hãng']
ISSUES = {
    'V01': ('Màu và phân cấp', 'Quá nhiều khối trắng/xám nhạt, viền xanh và nút xanh giống nhau; thông tin trọng tâm chưa nổi bật như SEMS+. Dùng màu ngữ nghĩa theo năng lượng, trạng thái và một hành động chính mỗi vùng; giữ tương phản ở cả hai theme.'),
    'V02': ('Chữ và mật độ', 'Nhãn phụ nhỏ, bảng dày và nhiều cấp chữ gần nhau. Đồng bộ font/weight, tăng nhịp khoảng cách và ưu tiên giá trị vận hành trước chú giải.'),
    'V03': ('Biểu tượng và thiết bị', 'Nhiều icon nét mảnh cùng ngôn ngữ hình học, khó phân biệt nhanh. Đây là nhận xét thị giác, không khẳng định icon do AI tạo. Cần bộ icon có nghĩa nhất quán và minh họa phân biệt inverter/logger/meter/pin.'),
    'V04': ('Cảm giác chỉ đọc', 'Các bảng trống, dấu gạch và nút bị khóa làm trang thiên về báo cáo. Cần bước tiếp theo rõ theo ngữ cảnh và trạng thái tác vụ. Không tự mở quyền, bịa dữ liệu hoặc tô trạng thái thành công để làm trang sinh động.'),
    'V05': ('Dẫn đường', '15 mục sidebar cùng nhiều hàng tab, shortcut và đường dẫn cũ chồng trách nhiệm. Cần gom theo công việc, một chủ sở hữu cho mỗi luồng; giữ đường quay lại và phạm vi nhà máy dễ nhận biết.'),
    'V06': ('Thông tin kỹ thuật', 'Hồ sơ/model, mã nguồn dữ liệu, danh mục tham số và một số bảng xem trước còn gần cấu trúc backend. Chuyển chẩn đoán vào vùng mở rộng; dùng tên đã đối chiếu từ schema, không đoán nghĩa mã hoặc giấu đơn vị/giới hạn khi điều khiển.'),
    'V07': ('Form dài', 'Cấu hình, ánh xạ và một số cửa sổ có nhiều trường nối tiếp, cần cuộn để thấy hành động. Nên chia nhóm, hiển thị tiến độ và giữ hành động chính dễ tiếp cận; vẫn phải hiển thị đủ tác động trước khi gửi.'),
    'V08': ('Sơ đồ năng lượng', 'Chưa đạt bố cục tinh gọn và nhận diện thiết bị như ảnh mẫu. Cần giảm chữ ở node, tách đường để đọc được đích/chiều và chuyển động chậm; chỉ chạy hướng khi dữ liệu có bằng chứng, còn sơ đồ cấu trúc không đại diện đường điện.'),
    'V09': ('Bản đồ', 'Ảnh là bản đồ ngoại tuyến vì fixture chặn mạng. Chưa kiểm được bản đồ đường phố Google/OSM, hạn chế key, tile lỗi hoặc tương tác thực tế. Cần kiểm trực tiếp hai nhà cung cấp trước nghiệm thu bản đồ.'),
    'V10': ('Biểu đồ', 'Toolbar/chú giải/bộ chọn kỳ vẫn chiếm nhiều vùng và bố cục giữa các biểu đồ chưa đồng đều. Cần thống nhất kích thước, khoảng trắng, màu chuỗi và nhãn như Tới Tải/Tới Lưới; tỷ lệ phải đúng mẫu số của từng biểu đồ, không ép hai chỉ số khác mẫu số cộng thành 100%.'),
    'V11': ('Phản hồi tác vụ', 'Nhiều kết quả hoặc lý do vẫn là đoạn chữ. Cần tiến trình ngắn, tóm tắt tác động, trạng thái chờ/lỗi/thử lại có hành động. Phân biệt đã gửi, hãng tiếp nhận và thiết bị đã áp dụng; không giản lược sai kết quả chưa rõ.'),
    'V12': ('Di động', 'Bảng/tab nhiều cột cần cuộn trong vùng; dialog dài có các ảnh part nối tiếp. Không tràn toàn trang chưa đồng nghĩa thao tác tốt. Cần kiểm ngón tay, bàn phím, focus, phóng chữ và vị trí hành động ở màn hẹp.'),
}


def owner_for(s):
    o, r = s['owner'], s['route'].lstrip('#').split('/')
    if o.startswith(('Đăng nhập', 'Khung ứng dụng')):
        return 'Khung chung & Đăng nhập'
    if 'Cảnh báo' in o or 'Chi tiết cảnh báo' in o:
        return 'Cảnh báo'
    if o.startswith(('Bảo trì', 'Bàn giao')):
        return 'Bảo trì' if 'Bàn giao' not in o else 'Điều khiển'
    if o.startswith(('Kết nối GoodWe', 'Tài khoản hãng', 'Kết nối hãng', 'Local Agent', 'Kết nối · Bảo mật', 'Cài đặt', 'Liên kết thiết bị')):
        return 'Cài đặt & Hãng'
    if o.startswith(('Biểu đồ', 'Chế độ vận hành', 'Chi tiết thiết bị', 'Cấu hình nâng cao thiết bị')):
        return 'Thiết bị'
    if o.startswith(('Ánh xạ', 'Thu thập', 'Nguồn dữ liệu', 'Thông báo')):
        return 'Dữ liệu & kết nối'
    if o.startswith(('So sánh dữ liệu', 'Biểu giá')):
        return 'Báo cáo'
    if o.startswith(('Kiểm tra lắp đặt', 'Cấu hình nhà máy')):
        return 'Tổng quan'
    for name in NAV:
        if o.startswith(name):
            return name
    if r[0] == 'devices':
        return 'Thiết bị'
    if r[0] == 'settings':
        return 'Cài đặt & Hãng'
    if r[0] == 'reports':
        return 'Dữ liệu & kết nối'
    if r[0] == 'plants':
        return 'Nhà máy'
    return 'Khung chung & Đăng nhập'


def critique(s):
    text = s['owner'] + ' ' + s['label']
    owner = s['sidebar_owner']
    ids = ['V01', 'V02', 'V12']
    if any(x in text for x in ['Form', 'form', 'Soạn', 'Bước', 'khung giờ', 'ánh xạ', 'Cấu hình', 'Tạo mới']):
        ids += ['V07', 'V11']
    if any(x in text for x in ['kỹ thuật', 'giao thức', 'profile', 'cấu hình gốc', 'Cấu hình nâng cao', 'Ánh xạ', 'Điều khiển', 'Token', 'khóa']):
        ids += ['V06']
    if owner == 'Tổng quan' and ('Sơ đồ' in text or 'Dòng điện' in text or 'Màn chính' in text) or owner == 'Sơ đồ hệ thống':
        ids += ['V08', 'V03']
    if owner == 'Bản đồ' or 'Cài đặt bản đồ' in text:
        ids += ['V09']
    if owner == 'Báo cáo' or any(x in text for x in ['Biểu đồ', 'Lịch sử điện', 'năng lượng', 'Bản đồ nhiệt']):
        ids += ['V10']
    if owner in ['Thiết bị', 'Điều khiển', 'Nhật ký', 'Cảnh báo', 'Bảo trì']:
        ids += ['V11']
    if s['label'] == 'Màn chính' or any(x in s['label'] for x in ['Danh mục', 'không có kết quả', 'chỉ xem']):
        ids += ['V04', 'V05']
    return list(dict.fromkeys(ids))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    base = args.directory.resolve()
    assert ROOT not in base.parents and base != ROOT
    internal = json.loads((base / 'manifest.json').read_text())
    assert internal['source'] == 'ISOLATED_SIMULATOR' and not internal['customer_session_used']
    assert not internal['browser_errors'], 'Browser errors must be reviewed before packaging'
    assert all(f.get('resolved_by') for f in internal['failures']), 'Reconcile unfinished captures before packaging'
    (ROOT / 'work/gw50/manifest-internal.json').write_text(json.dumps(internal, ensure_ascii=False, indent=2))
    screens = []
    seen = set()
    for entry in internal['screens']:
        assert entry['id'] not in seen
        seen.add(entry['id'])
        s = {k: v for k, v in entry.items() if k not in ['text', '_key', 'actions', 'visible_alerts']}
        s['sidebar_owner'] = owner_for(s)
        s['review_issues'] = critique(s)
        for f in s['files']:
            file = base / f['file']
            assert base in file.resolve().parents and file.is_file()
            assert hashlib.sha256(file.read_bytes()).hexdigest() == f['sha256']
            with Image.open(file) as im:
                im.verify()
            with Image.open(file) as im:
                f['actual_width'], f['actual_height'] = im.size
                assert min(im.size) > 0
            assert not f['horizontal_overflow'], f['file']
        screens.append(s)
    counts = Counter(s['sidebar_owner'] for s in screens)
    assert all(counts[n] for n in NAV), counts
    photos = sum(len(s['files']) for s in screens)
    parts = sum('part' in f for s in screens for f in s['files'])
    unresolved = [f for f in internal['failures'] if not f.get('resolved_by')]
    receipt = {'ui_states': len(screens), 'photos': photos, 'scroll_parts': parts,
        'sidebar_owners': dict(counts), 'native_customer_photos': 0,
        'all_images_decoded_and_sha256_verified': True, 'browser_errors': 0,
        'unresolved_capture_attempts': [{'owner': f['owner'], 'label': f.get('label', '')} for f in unresolved]}
    manifest = {'source': 'ISOLATED_SIMULATOR', 'customer_session_used': False,
                'capture_date': '2026-10-25', 'timezone': 'Asia/Ho_Chi_Minh', 'summary': receipt,
                'screens': screens, 'aliases': internal['aliases']}
    (base / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    with (base / 'screen-index.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['UI', 'Sidebar', 'Vùng', 'Trạng thái', 'Route', 'Điểm cần cải thiện', 'Ảnh'])
        for s in screens:
            writer.writerow([s['id'], s['sidebar_owner'], s['owner'], s['label'], s['route'],
                             ', '.join(s['review_issues']), ' | '.join(f['file'] for f in s['files'])])
    lines = [
        '# SolarOne — Bộ ảnh và đánh giá UI · 25/10/2026', '',
        f'**{len(screens)} trạng thái UI · {photos} ảnh · 15 mục sidebar**, cộng khung chung/đăng nhập. '
        f'Mỗi trạng thái có desktop sáng 1440×1000 và mobile tối 390×844; {parts} ảnh phần cuộn bổ sung cho cửa sổ dài. '
        'Kích thước ảnh full-page thực tế có thể cao hơn viewport. Theme dùng để kiểm tra, không phải yêu cầu giao diện phải tối.', '',
        'Mở **index.html** sau khi giải nén để tìm theo tên/mã UI và lọc mục sidebar. '
        'Mở ảnh gốc để đọc chữ; gallery chỉ là hình thu nhỏ. **screen-index.csv** và **manifest.json** dùng đối chiếu; manifest có SHA-256 từng ảnh.', '',
        '## Nguồn ảnh và mức nghiệm thu', '',
        '**Toàn bộ ảnh chụp từ ứng dụng chạy với fixture cô lập, không phải ảnh tài khoản GoodWe thật.** '
        'Các nhãn SIMULATOR, dữ liệu công suất, cấu hình, hồ sơ, tiến trình lệnh và trạng thái đạt trong ảnh chỉ minh họa hợp đồng kiểm thử. '
        'Không có lệnh vật lý, phiên khách hàng, mật khẩu, khóa dùng được hay payload hãng trong gói này. '
        'Những trang hiển thị khóa một lần dùng chuỗi mẫu vô hiệu. Lưu/duyệt thử chỉ diễn ra trong backend RAM của fixture.', '',
        'Công cụ đã đăng nhập SolarOne bằng luồng thông thường nhưng bị chặn Local browser use trước khi chụp. '
        'API bật cài đặt không được cung cấp và CUA chặn truy cập ứng dụng chủ. '
        'Không dùng cơ chế khác để lấy session hoặc vượt chốt công cụ. Vì vậy **chưa nghiệm thu UI với tài khoản hãng thật, bản đồ Google/OSM trực tuyến, điều khiển phần cứng hoặc độ khớp pixel**.', '',
        f'{len(screens)} trạng thái không phải {len(screens)} trang độc lập: cùng một trang có nhiều tab, form, quyền và trạng thái dữ liệu. '
        'Các shortcut trùng có aliases; nhiều biến thể dùng chung bố cục được giữ để nghiên cứu. '
        'Đã duyệt toàn bộ 15 chủ sidebar và tab con hiện có, mở thêm detail/dialog/wizard/chart/table có thể tạo an toàn trong fixture. '
        'Không gọi chức năng ẩn không còn được route tới chỉ để tăng số ảnh, không nhân ảnh theo mỗi thiết bị hoặc mỗi ngày dữ liệu.', '',
        '## Phạm vi theo sidebar', '', '| Mục | Trạng thái đã chụp |', '|---|---:|',
    ]
    lines += [f'| {name} | {counts[name]} |' for name in [*NAV, 'Khung chung & Đăng nhập']]
    lines += ['', '## Điểm yếu cần ưu tiên', '',
        'Nhận xét bên dưới dựa trên ảnh ứng dụng và đối chiếu ảnh SEMS+/mock mà người dùng cung cấp. '
        'Không coi bảng trống trong fixture là bằng chứng hãng không có dữ liệu, cũng không coi không tràn trang là đã đẹp.', '']
    for key, (title, body) in ISSUES.items():
        lines += [f'### {key} · {title}', '', body, '']
    lines += ['## Các lỗi đã sửa trong lượt kiểm này', '',
        '- Nhãn loại thiết bị sử dụng bộ tên chung; mã BAT_SYS/DONGLE/BATTERY_RACK vẫn là giá trị truy vấn, không thành tên hiển thị.',
        '- Biểu đồ không hỗ trợ không hiển thị lý do opaque do nhà cung cấp trả về.',
        '- Sửa sự kiện đóng dialog cũ xóa cửa sổ khóa API vừa mở. Đã kiểm cả khóa API và token Agent; đóng thật vẫn dọn nội dung nhạy cảm.', '',
        '- Sau khi chốt lượt ảnh đầu, tiếp tục sửa bảng xem trước: nhãn từ cùng schema với form, dùng schema trong plan khi có, chỉ gắn đơn vị cho đúng khóa readback; tên trường gốc nằm trong vùng mở rộng. Giá trị zero/false/chuỗi rỗng giữ nguyên, không suy tương đương giữa tên trường native và tham số nhập.', '',
        '## Phần chưa thể kết luận', '',
        '- Google/OSM: có ảnh form chọn nhà cung cấp và bản đồ ngoại tuyến; không có ảnh xác nhận tile/key/tương tác dịch vụ thật.',
        '- Mô hình thiết bị/firmware, source-fresh readback, kết quả lệnh tương quan và điều khiển compound vẫn cần bằng chứng thực tế qua interface; không mở khóa bằng ảnh hoặc test UI.',
        '- Lịch sử/trends/MPPT/Total/Average từ hãng: ảnh dữ liệu mô phỏng không chứng minh quyền truy cập hoặc độ đầy đủ lịch sử thật.',
        '- Một số nhánh mã cũ chưa có lối vào trong UI đang route (ví dụ trình tải firmware cũ); đây là tồn kiến trúc cần dọn, không phải màn đã nghiệm thu.', '',
        '## Mục lục từng UI và điểm cần xem', '',
        'Mã Vxx dẫn tới nhận xét ở trên. Mỗi dòng có ảnh desktop/mobile; ảnh phần cuộn nằm trong gallery và manifest. '
        'Các điểm được gắn theo vùng để định hướng nghiên cứu, không thay thế đánh giá người dùng trên ảnh gốc.', '',
        '| UI | Vùng / Trạng thái | Route | Cần cải thiện | Ảnh gốc |',
        '|---|---|---|---|---|']
    for s in screens:
        first = [f for f in s['files'] if 'part' not in f]
        links = ' · '.join(f'[{"Desktop" if "/desktop/" in f["file"] else "Mobile"}]({f["file"]})' for f in first)
        def safe(value):
            return value.replace('|', '\\|').replace('\n', ' ')
        lines.append(f'| {s["id"]} | {safe(s["owner"])} / {safe(s["label"])} | `{s["route"]}` | {", ".join(s["review_issues"])} | {links} |')
    if unresolved:
        lines += ['', '## Lượt mở còn chưa hoàn tất', '',
            'Đây là lỗi thao tác bộ chụp, không tự quy thành lỗi sản phẩm. Các nhóm đã có ảnh khác được ghi rõ trong kiểm kê nội bộ.']
        lines += ['- ' + f['owner'] + ' / ' + f.get('label', '') for f in unresolved]
    (base / 'DANH-GIA-UI.md').write_text('\n'.join(lines) + '\n')
    cards = []
    for s in screens:
        h = html.escape
        desktop = next(f for f in s['files'] if '/desktop/' in f['file'])
        links = ''.join(f'<a href="{h(f["file"], quote=True)}" target="_blank">'
                        f'{"Desktop" if "/desktop/" in f["file"] else "Mobile"}'
                        f'{" · phần " + str(f["part"]) if "part" in f else ""}</a>' for f in s['files'])
        cards.append(f'<article data-owner="{h(s["sidebar_owner"], quote=True)}"><a href="{h(desktop["file"], quote=True)}" target="_blank">'
            f'<img loading="lazy" src="{h(desktop["file"], quote=True)}" alt="{h(s["id"] + " " + s["label"], quote=True)}"></a>'
            f'<div class="copy"><small>{h(s["id"])} · {h(s["sidebar_owner"])}</small><h2>{h(s["owner"])}</h2>'
            f'<p>{h(s["label"])}</p><code>{h(s["route"])}</code><p class="issues">{h(", ".join(s["review_issues"]))}</p>'
            f'<nav>{links}</nav></div></article>')
    options = ''.join(f'<option>{html.escape(n)}</option>' for n in [*NAV, 'Khung chung & Đăng nhập'])
    (base / 'index.html').write_text(f'''<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>SolarOne · UI review 25/10/2026</title>
<style>:root{{font-family:system-ui,sans-serif;color:#182944;background:#eef2f7}}body{{margin:0}}header{{background:#fff;padding:24px;position:sticky;top:0;z-index:1;border-bottom:1px solid #c9d5e6}}h1{{margin:0 0 8px;font-size:25px}}header p{{margin:6px 0 14px}}input,select{{font:inherit;padding:10px;border:1px solid #9aaec9;border-radius:8px;max-width:90%;margin-right:12px}}input{{width:350px}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px;padding:24px}}article{{border:1px solid #cfdaea;background:white;border-radius:12px;overflow:hidden}}article[hidden]{{display:none}}article img{{width:100%;height:230px;object-fit:contain;object-position:top;background:#e1e7ef}}.copy{{padding:15px}}h2{{font-size:17px;margin:7px 0}}p{{line-height:1.5}}code{{font-size:12px;overflow-wrap:anywhere}}small,.issues{{color:#52617a}}nav{{display:flex;flex-wrap:wrap;gap:10px}}a{{color:#224ebb}}footer{{padding:24px}}#count{{font-weight:600}}@media(max-width:500px){{header{{position:static}}main{{padding:12px}}input,select{{margin-bottom:10px}}}}</style>
<header><h1>SolarOne · Bộ ảnh rà soát UI</h1><p>{len(screens)} trạng thái · {photos} ảnh · 15 mục sidebar. <strong>Dữ liệu kiểm thử cô lập; chưa nghiệm thu tài khoản GoodWe thật.</strong></p>
<p><a href="DANH-GIA-UI.md">Đọc đánh giá UI</a> · <a href="screen-index.csv">Mục lục CSV</a> · <a href="manifest.json">Manifest và SHA-256</a></p>
<input id="find" type="search" placeholder="Tìm tên, mã UI, tab, route…" aria-label="Tìm màn hình"><select id="owner" aria-label="Lọc mục sidebar"><option value="">Tất cả mục</option>{options}</select><span id="count">{len(screens)} trạng thái</span></header>
<main>{''.join(cards)}</main><footer>Desktop sáng · Mobile tối · Mở ảnh gốc để xem chi tiết. Các ảnh “phần” nối tiếp nội dung dialog cần cuộn; không phải UI khác.</footer>
<script>const cards=[...document.querySelectorAll('article')],find=document.querySelector('#find'),owner=document.querySelector('#owner');function draw(){{let n=0;const q=find.value.trim().toLocaleLowerCase();for(const card of cards){{card.hidden=Boolean((owner.value&&card.dataset.owner!==owner.value)||(q&&!card.textContent.toLocaleLowerCase().includes(q)));if(!card.hidden)n++;}}document.querySelector('#count').textContent=n+' trạng thái';}}find.addEventListener('input',draw);owner.addEventListener('change',draw);</script></html>''')
    archive = base.parent / 'SolarOne-UI-review-2026-10-25.zip'
    members = [base / n for n in ['index.html', 'DANH-GIA-UI.md', 'screen-index.csv', 'manifest.json']]
    members += [base / f['file'] for s in screens for f in s['files']]
    assert len(members) == len(set(members))
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for file in members:
            z.write(file, 'SolarOne-UI-review/' + str(file.relative_to(base)))
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(members)
        assert all(not n.startswith('/') and '..' not in Path(n).parts for n in z.namelist())
        assert not any(re.search(r'\.(db|sqlite|har|log|py|env)$', n) for n in z.namelist())
    receipt.update(archive=str(archive), archive_bytes=archive.stat().st_size,
        archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(), zip_test_passed=True,
        archive_members=len(members))
    (ROOT / 'work/gw50/bundle-receipt.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2))
    print(json.dumps(receipt, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
