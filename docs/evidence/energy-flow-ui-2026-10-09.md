# Energy-flow UI và kiểm tra trước bàn giao — 09/10/2026

## Follow-up SESSION-06 — hạn bản nhận, không đổi source-clock thành GOOD

- Tìm được lỗi riêng: `reported_station` có `receipt_expired`, nhưng `reportedFlow`
  bỏ metadata này và `flowState` giữ số vendor vô hạn. Đã thêm `receipt_valid_until`
  theo receipt gốc + max(300s, 2×cadence+120s), không tính lại hạn từ giờ GET.
  Ranh giới `now >= deadline` hết hạn, receipt tương lai quá 5s bị loại.
- Shared `vendor-freshness.js` chỉ kiểm receipt aware-timezone. Thiếu/sai/naive hạn,
  expired flag hoặc receipt tương lai → sơ đồ ẩn số và SOC, không arrow/pulse. GOOD
  canonical không bị vendor fallback ghi đè; VENDOR_REPORTED còn hạn vẫn không thành GOOD.
- Fleet/report summary và overview không lấy instant power từ receipt quá hạn khi
  render/refresh; sơ đồ tự hết hạn mỗi giây ngay khi đang mở. Các tổng lịch sử theo kỳ
  và daily rows vẫn giữ provenance, không xóa lịch sử chỉ vì current power hết hạn.
- Tooltip hỗ trợ focus/hover tách vendor clock nguyên bản (timezone unverified), giờ
  nhận SolarOne, hạn bản nhận. Đọc lại local không được hiểu là đo mới từ hãng.
- Verification consolidated: **49 passed, 2 warnings, 28.09s** gồm station/device/
  overview backend và energy-flow/vendor-report/panel-expansion browser contracts.
  Lần gọi đầu sai tên `tests/test_overview_summary.py` nên không chạy test; đã sửa
  thành `tests/test_overview_and_conflicts.py`, không tính lần lỗi là coverage.
  Ruff, toàn bộ 64 static JS syntax, sdist/wheel, diff check đạt.
  **Full UI: 114 passed / 206.33s**, không cộng với 9 UI đã có trong nhóm scoped 49.
  Full backend 1.894 thuộc baseline trước; phiên này chỉ 40 backend liên quan.
- Live QA: restart đúng một server read-only PID **8907**, session **77136**, port8765;
  không mất phiên SolarOne. Đã thấy power thay đổi qua receipt thật; focus tooltip
  trong fullscreen hiển thị ba loại giờ, không giả source measurement time.
  Ảnh riêng ngoài Git: `Documents/SolarOne-private-reference/2026-10-09/qa-session-06/flow-receipt-provenance.png`.
  Không tiêm stale/fixture vào server thật; expiry được thử bằng test cô lập.
- Không gửi command, không sửa config inverter, không seed, không commit/push/deploy.
  Chưa nghiệm thu motion GoodWe, pixel parity hoặc LIVE-01 ba chu kỳ SEMS+/SolarOne.

### Nghiên cứu source-clock trong SESSION-06

- [GoodWe SEMS+ user manual](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS_User-Manual-EN.pdf)
  và [quick-start của hãng](https://en.goodwe.com/Skippower/downloadFileF?id=3621&mid=60):
  quick-start có Station Time Zone ở form tạo nhà máy; **không đủ để khẳng định**
  `refreshTime` trong flow dùng timezone đó hoặc bảo đảm freshness.
- [Maintainer architecture tại pin đã có](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/ARCHITECTURE_PLAN.md):
  semantics/khả năng khác nhau theo platform/account/device, calendar theo localdate;
  không phải bằng chứng hỗ trợ push hoặc một UTC contract cho source clock.
  Không copy code mới hay mở model/control profile ở phiên này.
- Còn thiếu: exact station-timezone read contract và semantics/offset của refreshTime,
  source timestamp lặp/đứng yên, alignment station-vs-device cùng kỳ và coverage.
  Receipt mới có thể chứa cùng số đo cũ: TTL receipt **không giải quyết** hạn đo này.
  Không suy UTC từ giờ máy/địa chỉ hoặc dùng `received_at` làm measurement timestamp.

## Follow-up SESSION-04/05 — sau commit 2e6b893 (working tree)

- Phạm vi FE: shared panel expansion/fallback focus/inert/Esc/cleanup; flow local snapshot
  GET mỗi 15s khi phóng to + nút đọc local, giữ mode/pause, clear khi lỗi, bỏ stale response
  sau collapse/reopen, cập nhật nhánh generator tùy dữ liệu. Overview/device/journal reuse.
- Lượt user bổ sung thiếu đường: tăng contrast đường nét đứt, thêm trạng thái giải thích
  vì sao không có mũi tên. Không nới GOOD/fresh gate; **VENDOR_REPORTED vẫn đứng yên**.
- Full UI: `pytest ui_tests -q --tb=short` **112 passed, 198,54s**, trước contrast cuối.
  Sau contrast/status/sizing: `pytest ui_tests/test_panel_expansion.py
  ui_tests/test_legacy_reuse_screens.py ui_tests/test_device_report.py -q --tb=short`
  **12 passed, 45,23s**. Mới 5 expansion tests (native/fallback/device/journal/cleanup).
- BE scoped: station_reports/device_reports/overview_and_conflicts **39 passed, 2 warnings,
  3,96s**. Không sửa BE runtime, không chạy full BE lại. Full 1.894/107 dưới đây là baseline.
- Ruff và 63 JS syntax đạt; package build sdist/wheel sau contrast cuối cũng đạt (exit 0).
  Số test không là pixel/full business/hardware acceptance. Initial new-test failures
  do tên selector node sai đã sửa sang role/name, không giảm assertion.
- Live read-only QA: phiên SolarOne còn đăng nhập, một server 8765 PID 5190. Reload code,
  kiểm ba mode fullscreen; quan sát giá trị đổi qua nhiều lần đọc trong vài phút, không
  đẩy user khỏi vùng đang xem. Ảnh riêng ngoài Git: `Documents/SolarOne-private-reference/
  2026-10-09/qa-session-04/flow-circuit-fullscreen.png` (trước contrast) và
  `flow-perspective-readable-links.png` (sau contrast). Không dùng live account trong tests.
- Chưa đối chiếu đồng thời SEMS+ hoặc source revision/timezone; LIVE-01 chưa đóng.
  Station và device có thể khác nhịp/đại lượng: chưa chứng minh snapshot nguyên tử.
  Giao diện còn chưa đạt user mockup; các chart khác vẫn snapshot/partial/history gaps.
- Không seed, không hardware write, không commit/push/deploy lượt này. Next: SESSION-05
  nguồn thời gian/sign contract rồi chart/UI còn mở, giữ mọi safety gates.

## Baseline đã publish — lịch sử trước SESSION-04/05

## Scope và giới hạn

Nhánh `fix/real-data-engine-integration`, base HEAD `af4f1b8`, nhiều thay đổi tích lũy chưa commit. Người dùng đã cho phép báo cáo, commit/push rồi dừng. Không deploy, không command phần cứng, không seed production. Báo cáo này không chứng nhận tất cả thay đổi trong lịch sử hoặc các hãng đã được nghiệm thu.

Shared flow có ba mode (SVG phối cảnh 3D minh họa, vòng nút, thiết bị), geometry riêng, preference, neutral hub không cộng PV+abs(pin), chevron/pulse đúng dấu khi GOOD/fresh. Giá trị vendor-reported có thể hiển thị nhưng không giả clock/topology hay chuyển động. Shared card expansion và daily-chart crosshair/tooltip hỗ trợ chỉ số thật trong các chuỗi hiện có; chưa mọi widget.

Trước lượt báo cáo, live read đã thấy SolarOne đăng nhập và giá trị thật; fullscreen quá cao đã được phát hiện và sửa. Sizing cuối/SOC precision/snapshot note đã qua suite fixture dưới đây nhưng **chưa visual re-acceptance live sau patch**. Không tuyên bố user đồng ý đẹp: user nói UI vẫn chưa đạt.

## Consolidated verification thực sự chạy ở code cuối

Python môi trường `work/ui-venv`, fixture riêng, không dùng account/session/hardware thật trong automated tests.

| Lệnh | Kết quả |
|---|---|
| `work/ui-venv/bin/python -m pytest tests -q` | **1.894 passed, 13 warnings, 321,85s**, exit 0 |
| `work/ui-venv/bin/python -m pytest ui_tests -q` | **107 passed, 198,83s**, exit 0 |
| `work/ui-venv/bin/python -m ruff check .` | Passed |
| `node --check --input-type=module` từng static JS qua stdin | 63 modules passed (gồm generated module; inventory JS tự viết 62) |
| `work/ui-venv/bin/python -m build` | sdist + wheel built thành công |
| `git diff --check` | Passed trước staging; chạy lại staged trước commit |
| `work/ui-venv/bin/python scripts/measure_code.py --update-doc` | Inventory regenerated, không phải test |

Warnings: Starlette/httpx TestClient, anyio BlockingPortal alias, per-request cookies deprecations. Chưa xử lý nâng dependency trong lượt này. Test đạt không là pixel-perfect, full business coverage hoặc commissioning.

Vòng trước: full UI 105 đạt/2 fail vì test đếm hit-target rectangles như energy bars; sửa selectors `.energy-bar`, không bỏ assertion. Affected 18 đạt rồi thêm sizing/snapshot/SOC patch; full **107** ở trên là kết quả sau cùng, không cộng các lần rerun.

## Còn mở

- LIVE-01 ba chu kỳ đồng nhất snapshot/scope/revision và source timestamp/timezone; no sub-second promise.
- Fullscreen native hiện đóng băng snapshot có nhãn; fallback focus trap/refresh semantics cần tiếp tục. Chưa inventory phóng to mọi custom panel.
- E09.5–11: power/phases/MPPT/SOC-price history, complete periods, heatmap, Sankey/donut đúng phân bổ, comparison, quick-control. Không nội suy giả để phủ screenshot.
- Interface I0/I3–I6; UNKNOWN receipt overwrite; các hãng khác và control cần acceptance riêng.
- [Đánh giá sản phẩm](../project-assessment-2026-10-09.md), [12 ảnh riêng](ui-reference-manifest-2026-10-09.md), [runbook](../vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

Chỉ tài liệu/manifest/inventory thay đổi sau test code; không có runtime fix mới sau suite cuối. Remote CI chưa được coi là đạt trước khi có kết quả thực tế.
