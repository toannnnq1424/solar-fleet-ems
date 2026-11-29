> 29/11/2026 — Đối chiếu toàn bộ 37 thiết bị, nối công suất tác dụng công tơ SEMS+ HK vào Giám sát và sắp xếp, hiển thị mã sản phẩm và giờ nguồn collector Deye. Đã xử lý giới hạn lấy kết quả cùng order Deye và giữ số ngày SVE khi lịch sử gián đoạn. Còn cần nguồn đo của 13 collector Deye và logger SEC3000C tại trạm. [Độ phủ từng nhóm](vendor-feature-backlog-2026-10-05.md#equipment-coverage-and-collection-recovery-29-nov).

> 29/11/2026 — SVE đọc trạng thái Remote Setting trước khi lấy giá trị cloud. SEC3000C có hạn thời gian xuyên suốt và chẩn đoán thiếu gán Local Agent. Deye đọc thêm công suất pin từ hai chiều cùng mẫu. Điều khiển hiện trường hồ sơ và đặc tả đọc lại theo thiết bị. [Bảng điều kiện còn mở](vendor-feature-backlog-2026-10-05.md#vendor-source-and-control-acceptance-29-nov).

> 29/11/2026 — Tách số đo công suất khỏi lịch sử ở ba hãng, nối công suất mới và số gần nhất vào Bản đồ, và đối chiếu báo cáo vận hành thật tại 9/9 trạm Deye cùng SEMS+ HK và SVE. Đã nối hai đường đọc bản lưu Remote Setting SVE, tài khoản hiện trả rỗng. [Tiến độ và bằng chứng](vendor-feature-backlog-2026-10-05.md#station-power-and-operation-reports-29-nov).

> 29/11/2026 — Bổ sung số đo điện theo thiết bị, yêu cầu đọc cấu hình Deye, đọc hàng cụm pin và giờ cập nhật logger SEMS+, cùng số đo theo pha/cổng pin SVE. Kiểm chứng vật lý cần thiết bị đã định danh, dữ liệu đúng điểm đo và đọc lại độc lập. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 29/11/2026 — Đã bỏ đường phân cách lặp, tự phục hồi khi thiếu lượt đọc, xác minh 43/43 nhóm biểu đồ ngày do 13 biến tần Deye công bố và mở đường tự đọc Tổng quan cho SEMS+ HK. SVE giữ xu hướng PV khi kênh khác lỗi.

> 29/11/2026 — Đã sửa mốc cuối loại trừ ở Deye và thấy sáu trường điện năng ngày của trạm Deye tham chiếu qua SolarOne. Đã kiểm lịch sử trạm và bổ sung nguồn GoodWe/SVE.

> 29/11/2026 — So sánh tuần/tháng đủ 10/11 trạm, khoảng 26–28/11 đủ 11/11, năm đủ 2/11 qua lượt thật. Đã đối chiếu tổng AC Deye và thẻ thời tiết. Tiếp tục lịch sử Deye theo thiết bị, dữ liệu logger/cụm pin và khả năng ghi đã nghiệm thu. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 29/11/2026 — Đã tìm nguyên nhân parser xu hướng Deye và đối chiếu điện năng ngày bằng báo cáo DeyeCloud. Tổng quan tự đọc theo trang, có cache có thời hạn và ngăn Tham số/Điều khiển đọc nhóm được adapter công bố. Tiếp tục đối chiếu trường tích lũy và các trường logger/cụm pin, rồi kiểm từng khả năng điều khiển đủ chứng cứ. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 29/11/2026 — Tổng quan có kết nối, cảnh báo, công suất lắp đặt và xu hướng. SEMS+ HK có bộ chọn kỳ để đếm cảnh báo trên tối đa hai biến tần đã liên kết. SVE cộng xu hướng theo mốc trùng đủ mẫu. Đã đối chiếu bộ chọn kỳ trên phiên SolarOne thật với hai biến tần trạm kiểm thử GoodWe. Tiếp tục đối chiếu xu hướng và kiểm nguồn các trường collector/logger/cụm pin. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — SEC3000C v06 có 16 trường đọc qua Local Agent, gồm các mức đặt hiện hành. Danh mục collector Deye được kiểm đủ trang, nhiệt độ BMS SVE bám cách hiển thị của hãng và ba cụm CSS trùng đã được gộp. Tiếp tục ghép Local Agent ở trạm, đối chiếu các trường và telemetry còn thiếu, rồi nghiệm thu lệnh trên đúng model và firmware. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Đã đối chiếu đọc cấu hình Deye, nhận diện SEMS+ / SVE và giao diện theo phạm vi thiết bị trong phiên thật. Còn thiếu dữ liệu theo loại thiết bị và nghiệm thu thao tác trên phần cứng. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).


> 28/11/2026 — UI-WORKSPACE-08 nối lịch sử báo động và cảnh báo SVE với phiếu theo dõi, mở báo cáo biến tần cùng ngày và thu gọn thanh thao tác báo cáo. Tiếp tục xác minh hợp đồng SVE, quyền theo model và nghiệm thu trên phiên đăng nhập thật. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — UI-WORKSPACE-07 đưa Tổng quan nhà máy về hai cột thẳng hàng và áp dụng khung danh sách, bộ lọc và bảng từ CSS chung. Đã kiểm viewport rộng và hẹp. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) · [Đối chiếu](evidence/ui-sems-reference-2026-11-28.md#bố-cục-tổng-quan-và-danh-sách-thiết-bị-trong-ảnh-bổ-sung).

> 28/11/2026 — UI-WORKSPACE-06 chỉnh chiều sâu ở mép thẻ và menu nổi, dùng lại trạng thái dòng điện để quyết định vòng nào được tô sáng và đo ảnh hai theme. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) · [Dải màu từ ảnh gốc](evidence/ui-sems-reference-2026-11-28.md#độ-sáng-ở-mép-và-chiều-sâu-của-bề-mặt).

> 28/11/2026 — UI-WORKSPACE-05 đã chỉnh màu vùng bao, nút chính và dấu chọn. Đã kiểm hai theme và 15 mục điều hướng bằng Chromium cô lập. Duyệt bằng phiên Codex đã đăng nhập còn mở. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) · [Đối chiếu màu](evidence/ui-sems-reference-2026-11-28.md#đo-lại-màu-sau-phản-hồi-về-vùng-bao-và-màu-đỏ).

> 28/11/2026 — UI-WORKSPACE-04 giảm bước ở Tổng quan, màn nhà máy, Thiết bị, Báo động và Báo cáo. Đã đo ảnh gốc trước lượt chỉnh cuối về bố cục và màu. Bản cục bộ đã cập nhật. Kiểm giao diện đã đăng nhập trong Codex và đối chiếu nguồn hãng còn mở. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) · [Số đo](evidence/ui-sems-reference-2026-11-28.md) · [Lộ trình](implementation-status.md#ui-workspace-04-next).

> 28/11/2026 — UI-WORKSPACE-03 đã có theme trắng–đen và theme tối nhấn đỏ, giảm số bước ở danh mục, lịch và báo cáo. Đã nối quan hệ collector Deye qua interface chung và sửa tổng hợp PV theo ngày của SVE. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) · [Việc còn mở](implementation-status.md#việc-còn-mở-sau-ui-workspace-03).

> 28/11/2026 — UI-WORKSPACE-02 đã tổ chức lại bố cục trên các luồng chính. GoodWe, SVE và Deye đã kiểm trong Codex với dữ liệu thật. Nghiệm thu vật lý và quyền hãng còn mở. [Bản sửa](vendor-feature-backlog-2026-10-05.md#ui-workspace-02) · [Lộ trình](implementation-status.md#lộ-trình-sau-đợt-ui-workspace-02).

> 28/11/2026 — Đã xác thực Deye thật và xác minh UI nhà máy trong Codex. Còn telemetry collector/bank, hợp đồng SVE và nghiệm thu điều khiển. [Deye](vendor-feature-backlog-2026-10-05.md#deye-auth-ttl-01) · [UI](vendor-feature-backlog-2026-10-05.md#ui-plant-scope-01).

> 28/11/2026 — GW-COLLECTION-01 đã xác minh đủ phản hồi SEMS+ 10/10 theo lô và SVE 1/1. Đã hiển thị riêng độ phủ phản hồi và số đo. Còn kiểm nguồn logger/bank pin và phiên giao diện tích hợp. [Backlog](vendor-feature-backlog-2026-10-05.md#gw-collection-01).

> 28/11/2026 — Đã khôi phục `ui-admin`, bật điều khiển trên controller cục bộ và xác nhận hai hãng tiếp tục đồng bộ. Kiểm giao diện thật và quyền thiết bị còn mở. [Kết quả](implementation-status.md#khôi-phục-quản-trị-và-bật-điều-khiển-cục-bộ--28112026) · [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Khôi phục mật khẩu cục bộ qua CLI và chốt kiểm nguồn/quyền trước khi xuất báo cáo nhiều biến tần. [Kết quả](implementation-status.md#giữ-kết-quả-khi-lỗi-đọc-và-khôi-phục-đăng-nhập--28112026) · [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Đọc kỳ lịch báo cáo đã khép từ SEMS+ HK và SVE theo từng nhà máy. Đối chiếu lại nguồn và quyền trước khi xuất tệp. [Kết quả](implementation-status.md#đọc-đúng-kỳ-báo-cáo-đã-khép--28112026) · [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Chặn cấu hình Deye thiếu bằng chứng đọc mới, dùng một thời hạn cho chuỗi thực thi lệnh và hiển thị giới hạn lịch sử EMS. [Kết quả](implementation-status.md#đọc-lại-cấu-hình-deye-và-thời-hạn-lệnh--28112026) · [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Gửi bổ sung ticket SOLARMAN #35251, đồng bộ theo tài khoản và nối EMS với lịch sử hiệu chỉnh. [Kết quả](implementation-status.md#đồng-bộ-theo-tài-khoản-và-lịch-sử-ems-đã-hiệu-chỉnh--28112026) · [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 28/11/2026 — Sửa giới hạn pin, TOU, đầu vào EMS, liên kết Local và cách đọc Modbus. Cổng Deye đã tạo ứng dụng với ba phạm vi. [Kết quả và lộ trình](implementation-status.md#kiểm-toán-ems-local-agent-và-cấp-quyền-deye--28112026).

> 28/11/2026 — Cấp quyền hãng gồm giám sát và điều khiển theo trạm. Đối chiếu quy trình cấp ứng dụng, ticket, vai trò và quyền theo model. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 27/11/2026 — Đang rà Lịch báo cáo và Báo cáo trạm từ phiên Codex hiện tại. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 27/11/2026 — Báo cáo trạm thử lại theo từng nhà máy, giữ kỳ và kết quả đã có. Đã mở được màn đăng nhập SolarOne trong Codex. [Phạm vi và kiểm chứng](implementation-status.md#thử-lại-báo-cáo-theo-nhà-máy--27112026).

> 27/11/2026 — Lịch báo cáo mở đường dẫn đúng kỳ. Có thể ghi nhận đã xem trong kỳ và tải Excel theo nhà máy. Máy chủ cục bộ đã nạp bản mới. Đối chiếu giao diện và tệp gốc trong phiên đăng nhập vẫn còn mở. [Phạm vi và kiểm chứng](implementation-status.md#mở-lại-kỳ-báo-cáo-và-tải-excel-theo-nhà-máy--27112026).

> 27/11/2026 — So sánh nhiều biến tần dùng các kỳ mà danh mục thiết bị cùng hỗ trợ, gồm kỳ năm khi có. Tổng quan và Dữ liệu mở báo cáo đúng biến tần, ngày và nhóm số đo. Bản ghi thu thập xác nhận hai hãng đọc thành công. Đối chiếu giao diện thật và tệp gốc vẫn còn mở. [Checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

> 20/11/2026 — Tổ chức lại bố cục ở chiều rộng sử dụng thật trong Codex. Chỉnh khung tab, danh mục nhà máy, pin và đồ thị, Tổng quan, Người dùng, tài khoản hãng, báo động, lịch và báo cáo. [Phạm vi và kiểm chứng](implementation-status.md#tổ-chức-lại-bố-cục-trong-khung-codex--20112026).

> 20/11/2026 — Nâng giao diện chung và các màn vận hành. Đã thêm báo cáo 5 phút, chế độ Chart của SVE, cập nhật Kiểm tra pin theo phạm vi, bản nháp từ báo động và lịch rà soát báo cáo nội bộ. Đã kiểm đường đọc trên SolarOne thật. [Kết quả và việc còn mở](implementation-status.md).

> 20/11/2026 — Đã nối số liệu cổng biến tần SVE qua interface chung, bổ sung ba chỉ số điện năng ngày và lối xem công suất cấp thiết bị. Lượt đồng bộ thật xác nhận các trường đã nhận. [Kết quả và phần còn mở](implementation-status.md#dữ-liệu-sve-và-các-màn-vận-hành--20112026).

> 20/11/2026 — Danh sách thiết bị hiện rõ nhà máy, báo động có tìm kiếm cục bộ và thử lại trang, báo cáo có độ phủ theo nhà máy, Điều khiển hiện từng điều kiện. [Nghiệm thu và phần còn mở](implementation-status.md#thiết-bị-báo-động-và-dữ-liệu-báo-cáo--20112026).

> 20/11/2026 — Đã rút gọn khung chung, Tổng quan, Cảnh báo và Bảo trì. Đã lưu thiết lập so sánh theo tài khoản và kiểm phạm vi trên từng nhà máy. [Nghiệm thu và phần còn mở](implementation-status.md#rà-bố-cục-và-báo-cáo--20112026).

> 19/11/2026 — Tổng quan có điều hướng gọn, Báo động theo nhà máy, SVE có PV đầu vào riêng và SEMS+ HK có chiều đường nguồn–đích do hãng trả. Báo cáo so sánh xuất ZIP chứa CSV từng nhà máy. [Nghiệm thu và phần còn mở](implementation-status.md#tổng-quan-và-sơ-đồ-năng-lượng--19112026).

> 19/11/2026 — Toàn bộ 5.532 ca backend với HTTP/2 đạt sau chỉnh fixture mô phỏng. [Trạng thái và lộ trình](implementation-status.md#nghiệm-thu-bổ-sung--19112026).

> 19/11/2026 — Đã đối chiếu XLSX tháng của một biến tần SVE với SolarOne cho 18 ngày đã khép. Báo cáo biến tần có lối mở cổng hãng. Bằng chứng, giới hạn xác thực và bước tiếp theo nằm trong [báo cáo triển khai](implementation-status.md#gợi-ý-lộ-trình-tiếp-theo).

> 19/11/2026 — Bảng và CSV so sánh dùng chung khoảng ngày cho GoodWe và SVE. Bảng tự cập nhật từ bản nhận cục bộ của các trạm đã chọn. [Gợi ý lộ trình tiếp theo](implementation-status.md#gợi-ý-lộ-trình-tiếp-theo) ưu tiên nghiệm thu đọc, báo cáo gốc và đối chiếu phạm vi công tơ.

> 18/11/2026 — SolarOne đã đọc lại GoodWe SEMS+ Quốc tế. Adapter đăng nhập qua cổng quốc tế bằng HTTP/2 và chuyển đúng UUID phiên tới gateway HK. Codex kiểm một nhà máy, 10 mục thiết bị và 98 mục số đo. SVE tiếp tục đồng bộ. Xem [checkpoint và phần còn mở](vendor-feature-backlog-2026-10-05.md#resume-checkpoint). Nghiệm thu vật lý GoodWe tiếp tục hoãn.

> 18/11/2026 — SVE đã có biểu đồ năm, cảnh báo hiện hành và báo cáo trạm theo lịch nguồn. Mục còn mở, bằng chứng và bước khôi phục được cập nhật ở [vendor backlog](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

# Lộ trình sửa chữa và cải tiến Solar Fleet EMS

Ngày lập: **27/09/2026**. Chủ sở hữu thực thi: người/agent làm việc trên repository này.

## 1. Hợp đồng tiếp tục

**11 Nov, current handoff.** Fixed saved-report retry so a failed next-page read
preserves the current page and access/binding failures remove its download links.
Live SolarOne reads verified. The user deferred GoodWe physical acceptance and
requested SVE research. The [SVE screen inventory and plan](sve-monitoring-integration-plan-vi.md)
records native remote settings, observed data contracts, manufacturer documents,
EVCC source review and UI reuse. The SVE read connector now covers discovery, latest readings, device charts, monthly statistics and alarm history. Account validation and remaining vendor functions are tracked separately.
The [top backlog](vendor-feature-backlog-2026-10-05.md#resume-checkpoint)
keeps all remaining GoodWe and SVE gaps visible.

**GW78 / 11 Nov.** Added HK station status, recovery-date alarm reads, an
acknowledgement filter with visible-row CSV and optional inverter wiring status.
Added shared vendor documentation and an explicit saved station report list.
The live browser verified the reads and downloaded a completed native XLSX.
Follow up on batch report creation from SolarOne, service records, native
alarm acknowledgement and qualified I–V/BMS results.
Production GoodWe application and restoration verification remain open.
[Read evidence](evidence/goodwe-hk-reads-2026-11-11.md).

**GW77 / 11 Nov.** Added the optional alarm event reader and verified two
SEMS+ alarm types. The SolarOne drawer preserves the list width and charts
active power around the native alarm time, with a keyboard and touch
inspector. Native acknowledgement mutation, other alarm guidance and the
GoodWe command result/readback contract remain open.
[Alarm evidence](evidence/goodwe-alarm-event-2026-11-11.md).

**GW76 / 11 Nov.** The control workspace shows availability beside the task
cards and opens the reported enabled mode when settings load. Journal shows
baseline, applied change and restoration separately. Live SolarOne read and
SEMS+ confirmed TOU is active and the inverter was charging. The production
GoodWe result/readback contract and automatic restoration remain open.
[Open items](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) ·
[Use and access guide](vendor-api-access-guide-vi.md).

**GW75 / 11 Nov.** A scoped HK SEMS+ operation-report adapter now supplies
1, 5, 10, 30 and 60-minute reports. Codex verified all five intervals on
two inverters and matched sample cells at 1 and 5 minutes with SEMS+.
Multi-inverter statistics, multi-station received statistics, plant alarm
groups and inventory status facets use the shared interfaces. Rollout claim
and dispatch guards now check their respective lifecycle stages.
Continue with the vendor alarm detail contract, broader report/account scope
and the remaining device evidence. See the [current checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

**GW74 / 10 Nov.** Inverter operation reports can compare up to four
inverters from one plant on a shared source time axis. Plant and device
directories expose visible columns. Both changes were checked on the live
SolarOne session. Continue from GW75-F1 in the
[vendor backlog](vendor-feature-backlog-2026-10-05.md#gw75--khoảng-trống-chức-năng-cho-phiên-sau).
The 1-minute vendor contract, batch and scheduled reports, native alarm
acknowledgement, I–V, cell consistency and physical acceptance remain open.

**GW73 / 10 Nov.** Added PV diagnostics, battery inspection, service,
report center and vendor alarm history entry points using shared readers.
MPPT, equipment lists, warranty and alarm detail were checked on the live
account. I–V sweep/module configuration, cell consistency, subscriptions,
minute report integration and vendor acknowledgements remain unbuilt.
See the [updated UI coverage](evidence/sems-ui-coverage-2026-11-10.md).

**GW72 / 10 Nov.** Reports opens the Station report and includes an Inverter
report tab. Both rendered with authorized GoodWe data in Codex. The station
statistics matrix uses received calendar buckets; the inverter operation
matrix displayed 270 irregularly spaced source timestamps. SEMS+ displayed
populated 1-minute columns, establishing the native UI behavior. The next
integration step is to verify the available interval/report contract and
preserve exact timestamps through the shared interface. Native bulk and
multi-device reports and physical command/readback/restore remain open.

**GW70 / 10 Nov.** Plant, equipment, alarm and comparison tables share pinned
identity columns. Plant and chart data can update while the page stays mounted.
Station and equipment day views expose received timestamps in a wide table or CSV.
Source granularity, report parity, vendor IV and physical acceptance remain open.
Codex's in-app browser tool still reports local browser use disabled.

**GW69 / 10 Nov.** The work-mode panel compares successive vendor reports
within one device view and highlights changed values with receipt times.
Vendor alarm history now opens a detail view from the list using the selected
record and equipment context. The requested SEMS+ change and restoration
remain open. The current SolarOne connection still lacks the verified GoodWe
write and restoration path, and the browser tool reported that local access
was disabled on this turn.

**GW68 / 10 Nov.** The user authorized a small physical trial. The checked
inverter and battery port were discharging. The live catalogue and immediate
charge drawer did not establish a low-impact standalone setting with an
independent read and verified restoration. SolarOne has one SEMS+ integration
and no commissioned write mapping for it. The required next input is GoodWe's
contract for one eligible setting, including its operating scope, terminal
result and device acquisition semantics. Zero commands and zero trial events.

**GW67 / 10 Nov.** Native SEMS+ Refresh calls the settings cache. A separate
SolarOne parent-inverter request returned two groups without verified device
acquisition time. Historical named responses carried request IDs; numeric
responses in the inspected page did not. The adapter now publishes the native
inventory alias and parent-configuration scope through shared observations.
Current command outcome and device readback remain open. [GW67 live evidence](evidence/goodwe-gw67-control-path-2026-11-10.md)

**GW66 / 10 Nov.** Restarting the desktop app restored Codex access to the
authenticated SEMS+ tab. The inverter's native history shows outcome and issue
time for historical commands. BAT1's SOC configuration stayed the same after
its Refresh action. The display did not identify acquisition time or source.
The existing SolarOne database is served by one restarted read-only controller
with fresh telemetry, zero commands and zero trial events. Next verify fresh
configuration acquisition and result correlation before a bounded write.

**GW65 / 10 Nov.** After the user granted SEMS+ access, Codex Browser Use still
reported disabled, including after reconnecting the tool. The existing collector
received fresh data at 12:06:18 local on its next scheduled read after GoodWe
required reauthentication. Zero commands and zero trial events. Verify effective
Work Browser Use, then check the current device result and acquisition contract
in SEMS+. The account grant and browser capability are separate.

**GW64 / 10 Nov.** Live collection completed two consecutive rotation batches
on the existing read-only controller. The journal has no commands or trials.
Codex could see the station URL in the user's context, but tab access still
returned `Local browser use is disabled in Work settings`. The [acceptance
checklist](hardware-acceptance.md) specifies the device identity, correlated
command result and independent configuration acquisition required for the
first trial. GoodWe documents separate Kafka results and parameter queries
for authorized devices. Eligibility and semantics for the current connection
remain unverified. Next check the native device control record and acquisition
for one exact setting when the tab is readable, or obtain the missing contract
from GoodWe integration support.

**GW63 / 10 Nov.** Battery settings inspection marks a parent-addressed
value ambiguous when the same address/function pair appears in multiple
successfully parsed battery catalogues. Distinct function IDs still distinguish
the same address. 372 backend and 10 isolated UI cases passed. Live SEMS+
inspection waits for Local browser use and an authenticated session. The
acquisition and application-result contracts remain open.

**GW62 / 10 Nov.** The live SolarOne requested read returned two battery
groups and eight reported numeric fields after isolating duplicate setting keys.
Both upper SOC entries remain ambiguous. The SolarOne response has no verified
acquisition time. The SEMS+ tab requires sign-in. Confirm one exact setting and
the application-result contract before performing a small trial with verified
restoration. [GW62 live evidence](evidence/goodwe-gw62-live-read-2026-11-10.md)

**GW61 /28–29Oct — physical acceptance remains the current priority:**
[GW61 integrated evidence](evidence/goodwe-gw61-integration-2026-10-28.md).
Shared explicit correlated-cloud trials, independent acquired readback/restore,
Journal evidence, ACK/result ownership and late-success deadline/shutdown fences
are implemented. Final1032BE/26UI(two scopes)/Ruff93JS/registry/build passed;
321wheel830sdist317source/private0. SoleREADONLY32674/same data after graceful
12905 stop/vacancy/522.6s gap;0physicalcommands/trials/retainedhistories.
Native routing correction is explicit: BAT_SYS route.deviceSn is the child,
batterySn the parent. Settings wire uses parent+advertisedindex. The initially
mistaken child-wire patch produced409/menu_root; its premise is corrected, not
counted as a native success. Exact selector/context hardening remains.
Final IAB tool was disabled, so corrected requested-read/capture/physical test
were not performed. open_in_codex Control was queued, not confirmed visible.
Next RSM-00 then supported IAB and one corrected parent-plus-index requested read;
review actual current-result/acquisition semantics before installing a GoodWe
producer/mapping, then small engine trial with explicit verified restoration.
No repeated permission/LAN ask, cache/historical promotion, blind replay or gate
bypass. Existing archives remain frozen.

**GW60 /28Oct — callback/alarm/metadata follow-through and native QA:**
[Current checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint),
[336action audit](semsplus-feature-gap-audit-2026-10-28.md),
[integration evidence](evidence/semsplus-gw60-integration-2026-10-28.md).
Optional warranty, qualified display/component versions, catalogue and snapshot
fixes now include row-local vendor callback diagnostics and a bounded selected-SN
alarm page through shared interfaces. Main1015affectedBE/40alarm-callbackUI passed;
metadata scope and earlier runs overlap. Supported IAB works: actual warranty,
version and history QA completed; four alarms matched native, exposing a raw
resource-label defect now repaired.90source entries synchronized. OneREADONLY
93889 followed graceful84719stop, vacant port and69.5s gap. No new physical
command/trial or retained history. Final151integratedUI/162.03s passed;321wheel/823sdist/317source/private0
verified. Actual repaired alarm and97s focus-preserved inventory updates were
captured;11-image supplement/MD/gallery/manifest delivered outside Git. Next: reviewed
current-dispatch/fresh-acquisition contract and action-map gaps, preserving limits. Current-dispatch/fresh acquisition and reviewed
production mapping/operator contract still block physical acceptance; do not
replace those proofs with historical callbacks or cache. SEMS+ remains active,
no repeated LAN/access question or permission/role/write-gate bypass.

**GW59 /28Oct — tiếp SEMS+, shared UI/collection fix verified:**
[Current checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint),
[SOC/native/UI evidence](evidence/goodwe-soc-observations-2026-10-27.md).
Shared SOC observations/range dependency; actual Collection500 fixed at platform60s
without changing policy; Maintenance missing-data states; compact Control serial/
card density; collapsed native parameters preserve navigation/focus/live updates.
223affectedBE then49cadenceBE;46control/settings/maintenanceUI,42native/liveUI and
7cadence/auditUI passed in affected, overlapping scopes, not full-vendor acceptance.
Ruff91JS/2registry/diff and315wheel804sdist311source/private0 checked. OneREADONLY
75725 after graceful72940stop/portvacant/111s accountgap; actual5/10rotation,
0commands/durablehistory,6relationships,VENDOR_ON_DEMAND. BrowserIAB2 works after
supported reset; SolarOne autofill/SEMS retained session. Native monitor changed
44.39→42.39kW with MPPT24/98 filter/disclosure retained, no manual vendor read.
New185image actual-account ZIP+MD/gallery/manifest lists coverage and omissions;
oldGW55archive unchanged. Not all conditional UI, roles/themes/widths/pixel or
physical command states are accepted. No real command/trial/acceptance was made.

User currently has SEMS+ only; keep cloud as the active path. The
[optional access guide](optional-site-access-vi.md) explains LAN/Modbus/gateway/HA
without making it a prerequisite. RSM-00 must verify the existing runtime before
reuse/recovery, not replay reads or start a second controller. Next physical
step requires an evidenced cloud configuration/result producer and reviewed
shared mapping/technical operator context, then bounded trial/readback/restore;
no cache/HTTP-success promotion, guessed receipt or unknown-outcome release.
Conditional/nested UI, upstream sharing and DE/AI production remain open.

**GW57 /27Oct — implemented, verified and loaded; actual cloud control open:**
Shared Control group grid/right drawer/compact equipment column, scoped preview
lock and keyboard/route fences; compact multivendor portfolio and local sharing
user/org/VIEW/CONTROL/expiry/revoke/member audit.81 local mutator routes and
background owners use the separate control scope; expiry/revoke/ABA fenced.
Production GoodWe local repair validates TCP exchanges/fragments and UDP framing,
propagates cancellation, isolates retry callbacks and admits reads only, reusing
pinned MIT family decoders without installed-global patches.4034fullBE passed/
11historical upstream-xfailed/18warnings2170.46s (run started before repair);
final287affectedBE203.24s/2warnings passed/noXF;158consolidatedUI816.31s,
41finalaffectedUI266.61s and11finalmobilefilter29.05s passed (overlapping scopes).
Ruff91JS/diff/2registry checks and313wheel793sdist/309source/privatepath0 checked.
OneREADONLY84003/session4746/8765/same data after verified59555gracefulstop,
portvacant and133s gap. Actual12:25:41local collection success5/10rotation,
0commands/durablehistory/localsharingrows,6links,DB2641920,VENDOR_ON_DEMAND.
IAB briefly worked with actualSolarOne/SEMS then tool-disabled again; final
Control/portfolio/sharing/nested captures remain unverified; open_in_codex queued.
Next: actual cloud acquisition + correlated terminal result/reusable mapping,
then bounded baseline/readback/rollback test. Local framing does not supply
uncached logger proof. Sharing owner delegation/invitations/editgrant/upstream
vendor ACL remain open. No permission re-ask, guessed proof or probe/write replay.
[GW57 evidence](evidence/control-sharing-protocol-2026-10-27.md),
[protocol repair](evidence/goodwe-protocol-repair-2026-10-27.md).

**GW56 /27Oct — shared acquisition path implemented; GoodWe producer/native acceptance open:**
Guarded task-local/per-object/process/binding acquisition, complete field
transactions, typed source-clock versus acquisition stamps, last-dispatch
monotonic ordering, engine/reconciliation/ownership and explicit readback audit.
No real GoodWe producer/profile/compiler/result contract enabled; cache cannot
become proof. Compact Journal tabs/empty/activity/verification retain unknown
outcomes.3961BE passed before final audit edits;341affectedBE passed after them.
75UIpassed/7test failures then21affectedUIpassed (overlap), Ruff90JS/diff/build
310wheel781sdist/306source/86registry/private-path checks passed. OneREADONLY
52746/session79521 after graceful25323 stop and91s+ vendor gap; actual5/10rotation,
0commands/durablehistory,6links,sameDB2641920,VENDOR_ON_DEMAND. IAB still denied,
so native final/nested capture and physical testing remain unverified. GW55ZIP
stays frozen. Next: establish an actual correlated uncached GoodWe producer and
terminal result through the shared interface; native UI/online/alarm/history
checks when supported IAB access works. No request/probe or policy bypass.
[GW56 evidence](evidence/configuration-acquisition-2026-10-27.md).

**GW55 /26–27Oct — actual read/display slice verified; whole GoodWe open:**
Actual15main sidebar views and mode comparison with SEMS+, device/day operation
and MPPT, report split, OSM and changing focused monitor AC/temperature observed.
Fixed local fallback, battery summary spacing and shared Maintenance labels/filter;
46mountedUI/6maintenanceUI/65BE passed. Added shared map wait/slow explicit retry
and neutral expansion helper;23map/expansionUI passed.25nativeJPEG/15main screens
in verified28-member ZIP+MD/gallery/manifest, outsideGit/packages; not allnested.
OneREADONLY25323/session35643/samedata, actual27Oct collector5/10success,
0commands/durable history,6links,DB2641920,VENDOR_ON_DEMAND. Browser worked then
again returned disabled; native final Maintenance/map recapture remains open.
[GW55 evidence](evidence/goodwe-native-acceptance-2026-10-26.md).
Next: complete actual nested-screen/role/theme and online/alarm/history checks
when supported IAB access works. Physical control needs real acquired
configuration + correlated terminal result, shared producer/compiler and one
bounded baseline/readback/rollback test; permission persists, but the contracts
remain incomplete. No replay4probes, guessed clocks/IDs, auth or policy bypass.
DE/AI current partial implementations are reconciled in backlog PartIV; old
planning language is not current implementation or mirroring permission.

**GW54 /26Oct — shared realtime fixes loaded; native acceptance open:**
The user requires actual authorized data in Codex IAB, no fixture screenshot
substitute. Collector preference starvation/duplicate replies and mounted child
battery updates fixed through shared interfaces.150 scoped BE/58 UI/3 overlapping
arrival UI passed; Ruff90JS/diff/build/source305/registry86/privacy checked. One
READONLY19158/session75804/same data after a graceful reload and87s account gap;
actual GoodWe collection succeeded twice,5/10 each, zero durable history/commands.
Old owned fixture8767 stopped. IAB tool still reports disabled after user
activation/authorization and a clean reconnect; do not claim the user's visible
browser is off or re-request login permission. Native UI and physical GoodWe
configuration/result/compiler/readback/rollback acceptance remain unfinished.
[GW54 receipt](evidence/collector-rotation-related-live-2026-10-26.md). Next:
actual mounted battery/data changes in IAB when tool access works; no4probe,
history/quota/physical/auth bypass or fixture-based acceptance.

**GW53 /26Oct — verified control/UI slice; actual GoodWe control still incomplete:**
Shared perfunction acceptance/inventorycounts and readonlysingle/bulk/API409;
compact EMS/Journal; mobileheader; qualified battery parent/port labels, own
readings/precision and unsqueezed cards.213controlBE/116rolloutBE/127relationshipBE/
52indexedBE/114finalBE;36controlUI/45batteryUI/48formatUI/40precisionUI/39cardUI
passed in overlapping scopes; final strict acceptance/control/schema/overview/detail101UI/299.10s passed, Ruff90JS/build309wheel774sdist/305source-byte/privacy checked.22fixtureimages/11states plus MD/gallery/manifest
in separate2,459,511-byte ZIP; frozen GW52catalogue remains byte-identical.
Native authenticated UI verified4portdetails/rawvalues/names and read-onlysend;
final card recapture is tool-blocked again. OneREADONLY6317/session88757/8765,
same data,0commands/durablehistory,VENDOR_ON_DEMAND; collector5of10rotation succeeds.
Source follow-up found no newly evidenced correlated result or fresh acquisition
contract. Actualcloud configuration/order/compiler and safe physicalreadback/
rollback acceptance remain unfinished, not missing permission. No4probe/purge/
quota/settingswrite replay. [GW53receipt](evidence/control-readiness-battery-context-2026-10-26.md),
[exact public-source boundary](evidence/goodwe-result-contract-followup-2026-10-26.md).
Next executable work must respect this boundary and existing interfaces; do not
mark whole-vendor/pixel/hardware accepted from these UI/tests.

**GW52 /26Oct — shared UI format verified slice:** all15sidebar owners and child
tabs share neutral surface tiers, fields/headers, concise descriptions, underline
tabs and native right disclosure chevrons. Comparison follows the latest3step
reference; Reports/Schedules/Overview compacted, Device rows/KPI/week grid fixed.
Full UI758pass/8fail retained with affected corrections;108pass/2transitionfail
then38formatpass;122forms/detailpass,117shared BEpass. Follow-through reproduced
and fixed old-catalogue selection during comparison-kind loading:30relatedUI and
2final delayed/theme/resize/local-clock cases passed (overlap).
Refreshed346states/874fixture images/85routes/182scrollparts cover all prior336
states plus10, validated65,212,783-byte ZIP/gallery/MD outsideGit.16native account
viewport PNGs separate; after native success CUA is disabled again, final native
recapture remains open. Existing GW51 realtime, oneREADONLY63658/same data,
zero durable history/commands, registry86 and control safeguards preserved.
[GW52 receipt](evidence/ui-format-system-2026-10-26.md). Next exact correlated
GoodWe result/source-fresh configuration/compound plus remaining reference/map/
diagram usability evidence; no pixel/whole-vendor acceptance from these photos.


**GW51 /26Oct — verified realtime slice:** shared scoped invalidations update
mounted flow/energy/device/native displays in place; normal and expanded views
preserve selection and focus. Open current-period charts now follow optional
adapter/account cadence with 60-second active cache, 300-second past cache,
coalescing, source clocks, transient/revoked/late-response and midnight handling.
Shared command review/expiry/context and malformed-wave guards are verified.
126 scoped BE /152 authority+privacy BE;164 consolidated UI /18 overlapping final
chart UI passed. One replacement READONLY63658/session12838/8765/same data-dir;
DB2641920bytes/0commands/durablehistory/VENDOR_ON_DEMAND; actual collector cycles
succeed at bounded5/10 rotation. Native browser remains disabled; no login grant
missing, hardware/result/source-fresh control or pixel acceptance inferred.
Receipt: [GW51 realtime](evidence/goodwe-realtime-mounted-ui-2026-10-26.md).
Follow-through verified: mobile target cards, WebSocket generation/cursor recovery and local fleet ready-refresh60UI; stream/policy41BE and station/system42UI. Added8fixture proofs/MD/gallery supplement; final package309wheel/763sdist/all305source-byte/86registry/privacy/Ruff90JS/diff checks passed. Next: native simultaneous source/receipt comparisons and existing result/fresh
configuration/compound/reference gaps when their actual contracts can be read;
never replay the four prior probes, purge/quota changes or hardware commands.

**GW-50 /25/10 — active:** user requests all actual UI surfaces, not26references: sidebar/child tabs/detail/forms/dialogs/chart modes; fix executable findings, capture one image per distinct UI and ship a ZIP with per-screen Markdown critique, manifest and honest data/acceptance boundaries. PriorGW49 receipts preserved below. Recover current browser/session, enumerate source/runtime, then code/QA/capture/package. No hardware/history/probe replay.

**GW50 review deliverable verified:**336 UI states/850JPEGs,178dialog scroll
parts,15sidebar+common,85routes; offline gallery/critique/index/manifest in a
61,453,449-byte validated ZIP outsideGit. All captures are isolated fixtures,
zero native customer photos,14automation failures reconciled,0JSerrors. Fixed
type captions/chart reason/API-key receipt close-race; after the first archive,
continued shared schema/preview captions with authoritative exact-key units.
31relatedUI,10formsUI,75schema/controlUI and2finalunitUI passed as overlapping
scopes; lint89JS/build308wheel753sdist/304all-source-byte/privacy passed. One
READONLY31192/8765/current static source,0commands/durablehistory. Native browser
policy and actual result/freshConfiguration/compound/history/pixel acceptance
remain open; no hardware/probe/retention/credential change. Full receipt:
[GW50 UI catalogue](evidence/ui-review-catalog-2026-10-25.md).

Earlier intermediate checkpoint (superseded):310states/ZIP pending and API-key
receipt1failed1passed; race subsequently fixed, archive completed and preview
work resumed. Preserve these failed/intermediate receipts as described above.

**GW-49 /25/10 — sustained execution:** exact V3 TOU-switch candidate and sender,
explicit/new/nested command inputs, reported-only status clock/gaps, DONGLE atomic
subordinate discovery, own battery comparison/export/expiry and family-aware
shortcuts. Shared inventory/diagram/overview battery displays; compact two-main-
actions + chooser for inventory; explicit model inspection context and obsolete
configuration-download fencing. AGENTS records the user's non-stop rule; each
passing milestone was followed by the next actionable issue, not another prompt.
FullBE3887/735.41s and later affected85BE/38.20s passed; fullUI654pass/11fail is
retained with57affected/71.15s corrections. Subsequent123sharedUI/254.60s passed;
inventory37UI/70.27s,89JS/86registry/build308wheel+742sdist/291source-byte/privacy
passed; actual failures/corrections and runtime receipts are recorded in
[evidence](evidence/goodwe-tou-control-forms-status-2026-10-25.md). Native account
QA remains unavailable because local browser use is disabled; login authority is
not missing. Recovered absent16660 to one READONLY31192/session13373/same data-dir,
HTTP200; DB2641920bytes/0commands/samples/durablevendorhistory,VENDOR_ON_DEMAND.
Next actual correlated cloud result/source-fresh configuration + compound control
contracts, native DONGLE validation, historical comparison and remaining reference
gaps. No vendor-wide/pixel/hardware acceptance, command/probe/history replay or
retention/credential/role/deploy change.

**GW-48 /25/10 — verified coherent slice:** optional shared configured-mode/TOU
read/display, scoped reported-equipment forest and comparison CSV/Excel export.
Latest text-heavy-card feedback is addressed with shared type illustrations,
single-line names/full inspector, secondary SN/port chips, right chevrons and
responsive sibling columns. Closed source details and theme contrast repaired.
404scopedBE/76.47s plus261guardBE/19.37s (separate/overlapping); final100UI/165.26s
after visual fixes passed. Failed/intermediate receipts retained in
[evidence](evidence/goodwe-mode-hierarchy-exports-2026-10-25.md).
Ruff89JS/84registry/inventory/diff/wheel307/sdist733/290source-byte/privacy checks
passed. One READONLY92600/session86825/8765/same data-dir; HTTP200/current static
bytes verified. DB2641920bytes,0commands/samples/durablevendorhistory,
VENDOR_ON_DEMAND. New live account workflows remain unverified because local
browser use is disabled in Work settings, not missing login authority. Next RSM00
then actual correlated application result/source-fresh configuration and compound
control mapping, G04/logger, historical comparison and remaining reference gaps.
No full-vendor/control/pixel acceptance or blind command/probe/history replay.

**GW-47 /25/10 — verified coherent slice:** optional shared operating-mode reader/
report and explicit main/detail read strip, unknown/expiry without default mode,
source-clock/readback promotion or persistence. Native Advanced Config grouped
tasks/closed engineering details preserve exact command gate/form. Final244BE/
26.72s;36UI/59.24s before visual changes,35pass/1contrastfail after selected-theme
repair, then4affectedUI/7.08s passed. Scoped/overlapping, no full-suite claim.
Ruff88JS/83registry/inventory/diff and wheel304/sdist723/287source-byte/privacy
checks passed. Two actual explicit mode reads with actual expiry/recovery and
native AdvancedConfig/PinBMS selection checked; no parameter/cache probe/setter.
OneREADONLY83142/session16430/8765/samedata after verified77886 termination/vacant
port. DB2641920bytes, commands/samples/durablehistory/modeobservation0,
VENDOR_ON_DEMAND. [Receipt](evidence/goodwe-operating-mode-tasks-2026-10-25.md).
Next RSM00 then exact configured-mode/battery remote-target contract, actual
correlated result/fresh configuration, G04/logger and remaining reference gaps.
No blind probe/write/history replay or repeated permission request.

**GW-46 /25/10 — verified coherent slice:** optional vendor-neutral parent/port DTO,
atomic qualified nested discovery, own battery SOC/reported kW/independent expiry,
direct bank-port disclosure and shared child workspace from dialog/Journal.
Known native battery labels localized; global light/dark contrast fixed. Final216BE/
42.47s,40relatedUI/88.00s, then16affectedUI/49.92s and9nativeUI/15.72s passed;
scoped/overlapping, no full-suite claim. Ruff87JS/82registry/inventory/diff and
wheel301/sdist716/284current-source-byte/privacy checks passed.
Actual two-inverter own-bank/two-port trees, child navigation and Journal alias/VI
labels checked. OneREADONLY77886/session9740/8765/samedata after recovery found
no old listener; authenticated normal session reused. DB2641920bytes,10devices/
6structuralrelations, commands/samples/durablevendorhistory0,VENDOR_ON_DEMAND.
[Receipt](evidence/goodwe-related-equipment-2026-10-25.md). No manual vendor
refresh/control probe/hardwarewrite/retention/quota change. Next RSM00 then
actual correlated result/fresh configuration/native compound forms, G04logger/
parallel and comparison-history/MPPT/runtime/reference gaps. Whole-vendor/control/
pixel acceptance remains open; no per-serial logic or blind probe replay.

**GW-45 /25/10 — verified coherent slice:** shared reported-tariff interface/official
GoodWe reader, RAM-only cache of at most8 day charts/5minutes, guarded explicit fetch and two aligned
tariff/SOC + power/phase panels implemented. 279relatedBE/24.93s and
51source/provenance/privacyBE/20.92s passed; final59relatedUI/80.79s passed after
expanded geometry and compact overview/status/connection fixes. Two explicit actual VND/kWh
reads, receipt expiry and same-time cursor checked. One READONLY58648/session86978/8765/same
data-dir; commands/samples/durable vendor history0, DB2621440bytes,
VENDOR_ON_DEMAND. [Receipt](evidence/goodwe-tariff-panels-2026-10-25.md).
Ruff/86JS/81registry/inventory/wheel+sdist/privacy/sourcebytes/diff passed.
No new control probe/write/retention/quota. Next RSM00 then qualified battery/result/fresh-configuration and
comparison-history/compound-form/reference gaps. GW44 remains the prior baseline.

**GW-44 /25/10 — shared comparison và native/reference audit đã kiểm chứng:**
plant/device builder → grouped metric basket → matrix, common chart/detail shortcuts,
exact target/scope/unit/time/expiry and revision/ABA fences, human alias/type grouping
and natural ordering/search. Main kiểm6root/3Analysis surfaces và77knownoriginals;
99sidecarclaim còn provisional. Final249BE/42,92s và30affectedUI/55,56s đạt; earlier50UI
rộng hơn,9/6post overlap không cộng/fullsuite. Ruff85JS/registry80/build/privacy/sourcebytes
vàinventory/diff đạt. Actual2-inverter result có model/rated/signedAC/zeroenergy;
manualread deferredbudget/busy, collector warmRAM bình thường. MộtREADONLY34935/session3410,
VENDOR_ON_DEMAND,commands/samples/durablehistory0,DB2621440bytes; no tests/agents running.
[Receipt/function gaps](evidence/sems-function-comparison-2026-10-25.md). Next RSM00
rồi actual command-result/fresh configuration qua interface chung, khôngreplay4probe
slots/purge/quota. G01tariffpanels/G03batteryrelations/nativeforms/historicalcursor
vàwhole-reference/hardware acceptance vẫn mở; không phải thiếu quyền user.

**GW-43 /24/10 — software/UI slice đã kiểm chứng:** shared task card,
physical kW dial/original type SVG, compact header/right metadata và explicit
alarm right drawer; BE physical-state/date/search/CSV +duplicate-function guard.
Full3556BEpass/2newfixturefail; final214affectedBE/56,62s đạt. Full504UI đúngunion
hai nhóm252:501pass/3fail; final62affectedUI/97,19s đạt đủ3failednodes sau narrow
CSScontrast/obsolete-selector fixes. Không relabel fullrun thành all-green hoặc
cộng47/19UI trước. Ruff/84JS/registry79/diff/inventory/finalbuild/privacy đạt.
MộtvanillaREADONLY9022/session49757 đã nạpBE43,HTTP200, không test/agent đang chạy.
Native15sidebar load và metadata/dial/Month persistence/lockedcontrol đãkiểm.
Khôngphysicalcommand/newvendorgetter/retention/quota/credentials/release.
[Receipt](evidence/goodwe-detail-alarm-hierarchy-2026-10-24.md). Next actual GoodWe
result/fresh acquisition/shared interface và remaining reference/device evidence;
whole-vendor/pixel/hardware acceptance vẫn mở, không phải thiếu user permission.

**GW-42 /24/10 — phần mềm và UI đang chốt kiểm chứng:** shared synchronous
protocol receipts, late typed/semantic reconciliation, UDP API/startup/poller
defaults và reported native names đã ghép. Full3494BE/620,94s đạt; sau bổ sung
projection tên vào fleet chung, final186BE/29,56s đạt. Initial70UI và final100UI
đạt; final17UI/31,73s kiểm prior-info display,13UI/21,51s kiểm compact groups và
mobile Help, final23UI/36,41s metadata/control copy và12UI/24,70s contrast/config
đạt (overlap, không cộng). Ruff/81JS/registry/diff/inventory/wheel+sdist/privacy đạt.
Theo phản hồi user, bỏ essay/counters khỏi main view: compact settings toolbar,
metadata facts, closed Technical details/shared Help policy,4function cards và
một equipment-record action. Không reset tab user hoặc gọi lại hãng để lấp UI;
model/tên hợp lệ đã có hiển thị ngay. Không nhận pixel parity/toàn hãng.
Actual requested getter vẫn trả0 ở hai nhóm, chưa có acquisition/result proof;
không physical write/mapping/permission promotion. Một vanillaREADONLY88285,
probe đã gỡ; recovery ở backlog. [Receipt](evidence/goodwe-control-integration-2026-10-24.md).

**GW-41 / 24/10 — software batch đã kiểm chứng:** actualP0214 = Missing Parameter, không
phải bằng chứng thiếu quyền. Builder thiếu timespan; đã dùng metadata hãng có
scope và read/permit guards, live hai inverter trả15/129 và15/163. Diagnostics
shared, human labels và nguyên bản gập; mounted topology/map refresh giữ filter/
selection/camera và energy reference polish đã ghép. Scoped162BE/final263BE và
35UI đạt; full3336BE/567,24s sau timespan đã đạt, final263BE kiểm scope P0214
cuối. Final full471UI/981,67s đạt, durable JUnit work/qa-gw41-ui-final.xml;
27163 bị tools/client update ngắt vẫn unknown, không nhận pass.
Ruff/80JS/final wheel+sdist và package privacy audit đạt; inventory tái đo.
MộtREADONLY58840; native cả hai reported model giữ sau reload, OSM tiles và
topology focused-update và15sidebar rendering đã xem; không phải mọi nested
workflow. Không nhận software checks hoặc model là whole acceptance.
Không per-serial/hardware/retention change; source-time/result/control và
whole-reference acceptance vẫn mở. [Evidence](evidence/goodwe-failure-diagnostics-2026-10-24.md).

**GW-40 / 23–24/10 — batch BE/FE đã kiểm chứng, hãng chưa nghiệm thu:** optional shared vendor-control-
history DTO/adapter/API và một disclosure ở Journal đã nối; không order matching,
auto-poll hoặc giữ payload. Public caller/filter/table contract mới đã pin.
Actual history read bị GoodWe từ chối, không suy lý do chi tiết hoặc retry tiếp.
Topology dùng catalogue chung và exact IDs; source-derived power/SOC/map expiry
và OSM help đã sửa. Scoped467BE/77,98s, full405UI/728,86s trước polish và
post-polish affected62UI/101,47s đạt; các lượt overlap, không cộng. Không nhận
full405 là post-polish hoặc467 là fullBE. Ruff/80JS/registry/diff/wheel+sdist
và tái đo inventory đã xong. Một READ ONLY24917/session33033, HTTP200.
[Evidence](evidence/goodwe-operation-history-2026-10-23.md). Giữ vendor-on-demand,
read-only, source-time/result/control và whole-reference acceptance vẫn mở.

**GW-39 / 23/10 — batch BE/FE đã kiểm chứng, hãng chưa nghiệm thu:** user yêu cầu xử lý xuyên suốt, không đóng
sau mỗi sửa nhỏ. Tiếp contract control/result/readback; hai sidecar phạm vi tách
biệt sửa topbar responsive và journal search/notes. Main nối xuất báo cáo dữ liệu
hãng qua pipeline report hiện hữu, không giả số đo canonical khi local history
đã tắt. Live requested battery read trả2/2 nhóm nhưng SOC0 ngoài khoảng[1,100]
và chưa có source-clock proof; không dùng để mở ghi. Full3161BE đạt; initial UI
360pass/13fail đã sửa qua focused regressions; final full376UI/632,63s đạt. Live15 sidebar
và3 định dạng vendor export đã kiểm; không lưu lịch sử nền hoặc báo cáo bền.
DATA-37 policy giữ nguyên. [Evidence](evidence/goodwe-continuation-2026-10-23.md),
checkpoint/runtime ở vendor backlog; chưa full GoodWe/hardware/visual acceptance.

**CTL-38 / 23/10:** [Dispatch boundary](evidence/dispatch-boundary-2026-10-23.md).
Sharedengine/GoodWetransport phân biệt chưaqua ranhgiớigửi và cókhảnăngđãgửi,
khôngquarantine nhầm pre-dispatch auth/budget/lockfailure; legacy/network/partial
writevẫngiữunknown. Journalcancelled/copy/filterquaownerhiệncó, khôngthêmUIroute.
Full3090BE/876,76s và final17UI/52,98s (gồm global-scope/Clear) đạt.
Nhật ký dùng equipmentCatalog chung cho selector/table/drawer, URI-encode exact ID,
không merge serial/virtual aliases; Clear không mở rộng global plant scope.
Ruff/JS/registry/diff/build đạt. Runtime/checkpoint ở vendor backlog.
Currentofficialassetsđãđốichiếu; chưaresult/freshdeviceclock/commissioned
map, khôngphysicalwritehoặcmởquyền. DATA-37vendor-on-demandgiữnguyên.

**DATA-37 / 23/10:** [Vendor-on-demand](evidence/vendor-on-demand-2026-10-23.md).
User đã chọn xử lý theo dữ liệu hãng, không tăng quota. Shared Store policy/cache
16 MiB/256 entries/600s, không append lịch sử/payload nền; explicit vendor-day
read giữ VENDOR_REPORTED. Offline cleanup đã xóa đúng collected scope, giữ
auth/config/commandaudit và thu nhỏ DB+WAL+SHM529741608→3334144bytes. Integrity/FK/
preservation đạt; finalruntimePID876READONLY đọc vendor mới, lịch sử/samples/durable
snapshot vẫn0 sau current và một ngày21/10. Final3072BE/38UI, lint/JS/build đạt;
temporaryreport/expirycopyvàpolicyUIđãkiểm. Không replaypurge. Phân tích cần
localhistory không được dựng dữ liệu thay thế. GoodWe
control/result/fresh-readback chưa nghiệm thu, các receiptsGW-36 phía dưới là
mốc trước khi DATA-37 thay policy.

**GW-36 / 23/10:** [Explicit historical reads](evidence/station-history-fetch-2026-10-23.md).
Bổ sung optional station-history reader qua
DTO chung và explicit one-completed-day fetch trong owner biểu đồ hiện có.
Giữ report mới nhất, source timestamps, quota và READ ONLY; không auto backfill,
không nâng dữ liệu lịch sử thành control proof. Full3038 BE/461,62s và64 unique
scoped UI đạt, Ruff/JS/build/registry/diff đạt. Live một ngày22/10 đã đọc nhưng
ArchiveBackpressure không cho lưu; UI ghi chưa lưu, Latest23/10 không bị thay.
Sửa giữ disclosure/date/focus qua remount và tên/thứ tự overview qua catalogue
chung. Storage guard đã xác định là logical512MiB đầy, không còn payload lớn chờ
nén. User không chọn tăng768MiB, đang làm rõ vendor-on-demand thay lưu nền;
chưa purge hoặc đổi recordingpolicy. Next giải thích phương án đọc hãng/RAMcache
cóTTL, giữauth/config/audit nhỏ; chỉ triển khai purge khi scope đã được xác nhận;
GoodWe command/result/fresh readback vẫn mở. Checkpoint/runtime ở vendor backlog.

**GW-35 / REUSE-23 — 23/10:** [Actual adoption](evidence/before-project-adoption-2026-10-23.md).
Rà đủ30 dự án, hai assessment ghi file/hash/transport và giới hạn; đã fork
Predbat ControlLedger thực sự vào shared engine và adapt EMHASS first-slot
feedback vào forecast/EMS. Decoder GoodWe0.4.10 thật được kiểm bằng frame cô lập.
Sửa metadata rediscovery, tên/diagnostics, chart caches và donut rounding/layout.
Final2882 full BE và125 unique scoped UI đạt; Ruff/JS/build/registry/diff đạt.
Live model một inverter giữ qua restart+collection, inventory/detail đã kiểm;
checkbox feedback vẫn tắt. Runtime/checkpoint duy nhất ở vendor backlog.
Next actual GoodWe result/fresh-readback/history/mappings; rồi EMHASS numerical
backend, OpenEMS constraint/allocation và driver forks theo assessment. Không
coi hai kernel đã nhập là mọi runtime được tích hợp hoặc hardware acceptance.

**CTL-34 / 19/10:** [Configuration read contract](evidence/configuration-read-contract-2026-10-19.md).
Shared engine không retry TypeError bằng cached/default read; chọn call signature
trước I/O, giữ legacy adapter. Reconciliation yêu cầu dynamic read qua cùng helper.
292 scoped BE đạt; full2780 BE/356,14s và26 UI/42,42s đã thu hồi receipt,
không phải số kiểm thử mới của23/10; chưa nghiệm thu hardware.
Runtime/checkpoint hiện tại ở vendor backlog; không replay lệnh hoặc quota.

**CTL-33 / 19/10:** [Reported identity](evidence/reported-device-identity-2026-10-19.md).
Đã đọc model/versions thật ở hai inverter, sửa giữ kết quả qua shared controller
và hiển thị gọn trong Control/Device detail. Cache pin context/revisions, không
promote accepted identity hoặc quyền điều khiển; reload không thêm vendor read.
194 affected BE + 153 adjacent/final BE có overlap đạt; final metadata38 và
UI24 đạt. Danh mục/search/table/cards dùng model báo cáo với nhãn riêng khi
accepted model thiếu; live inventory chưa kiểm vì browser bị tắt. Build/runtime
receipt ở checkpoint vendor backlog; không nghiệm thu GoodWe control.

**CTL-32 / 19/10:** [Bounded feedback wait](evidence/control-feedback-wait-2026-10-19.md).
Shared engine đọc tối đa bốn lần sau result, giữ freshness/guard/timeout và không
resend; pattern Predbat được áp dụng độc lập, không copy runtime/optimistic proof.
Final **2744 full BE/370,49s và 27 scoped UI/45,47s đạt**; build/lint/JS/diff
và registry sync đạt. CSS chung sửa skip-link, giữ keyboard access; screenshot
fixture đã xem. Một READ ONLY listener78830/session79895 đã nạp, HTTP200/static
mới đã kiểm. GoodWe result/configuration/maps còn thiếu; không hardware acceptance.

**CTL-31 / 19/10:** [Numeric compiler và reuse](evidence/goodwe-numeric-compiler-2026-10-19.md).
Shared definition/compiled-address digest, exact active acceptance trước compile,
tách immediate-charge SOC/power-percent, không code theo serial. 327 core BE và
201 adjacent BE có overlap, 24 UI đạt; shipping map rỗng, cloud result/readback
chưa đủ proof. User yêu cầu reuse toàn before_project và xác nhận đã mua quyền
Predbat: AGENTS/audit ghi override exclusion cũ; GoodWe vẫn trước. Next cloud
proof và đánh giá local driver/HA bridge đúng transport, không fake ACK/freshness.

**CTL-30 / 19/10:** [Bounded SEMS+ dispatch](evidence/goodwe-dispatch-2026-10-19.md).
Đã có sender một request, strict shape/scope, guard qua auth/lock/budget, không
retry/ID giả; thiếu receipt giữ TIMEOUT/quarantine qua engine. 418 affected
BE/22 UI đạt, lint/JS/build đạt. Plugin `partial`, UI gọn vẫn khóa preview;
production compiler/configuration/order chưa hoàn tất. Tự đăng nhập thành công,
browser lại bị tắt trước live QA cuối. Tiếp proof result/fresh-readback/mapping;
quyền user đã có, không gửi thử mù hoặc coi transport này là nghiệm thu.

**CTL-29 / 19/10:** [Shared control definitions](evidence/reusable-control-contracts-2026-10-19.md).
Tách định nghĩa dùng chung khỏi acceptance/binding; lookup theo chỉ mục, digest
pinning, revoke riêng binding hoặc toàn bộ definition, atomic plugin/legacy
compatibility. 246 affected BE/13 UI đạt, Ruff/build đạt. Fixture 10.000 binding
không quét toàn fleet, không phải nghiệm thu tải thực. Không thêm UI hoặc mở
physical writes. Tiếp GoodWe cloud compiler/send/result/fresh-readback có proof;
runtime/checkpoint ở vendor backlog, không code riêng theo serial.

**CTL-28 / 18/10:** before_project đã đọc được. Sửa shared GoodWe local reader,
ghim dependency 0.4.10, bỏ UDP fallback báo online giả và gói lệnh sai thanh ghi;
không mở writes. 440 affected BE/27 UI đạt, Ruff/JS đạt; evidence CTL-28 và
checkpoint vendor backlog giữ runtime/build cuối. Tiếp shared native cloud
contract/send/result/fresh-readback và tách contract tái sử dụng khỏi acceptance;
không cần xin lại quyền Downloads/login hoặc viết riêng từng serial.

**CTL-27 / 18/10:** [Control UX và audit triển khai](evidence/control-task-ui-2026-10-18.md).
Một picker chức năng + form preview chung; diagnostics gập mặc định, metadata
implementation không cấp quyền điều khiển. GoodWe compile/send/order/readback
chưa triển khai, không đổ lỗi thiếu quyền user. 279 affected BE/26 UI đạt; final
contrast/runtime receipt tại vendor backlog. before_project đã đọc được sau
user cấp quyền; [CTL-28](evidence/goodwe-legacy-reuse-2026-10-18.md) đối chiếu
source, loại gói lệnh sai và sửa reuse driver local dùng chung. Không tạo code
riêng từng serial, không đánh đồng local read với hoàn tất control SEMS+.


**GW-CTL-24 / 18/10:** [Declared ranges](evidence/settings-declared-ranges-2026-10-18.md)
qua shared DTO/API/UI; adapter phân tích khoảng hữu hạn, không scale/clamp phản hồi.
UI cảnh báo ngoài khoảng và reflow mobile. 256 affected BE/11 final UI đạt,
Ruff/JS/build đạt. Live biến tần 1 cache/requested mỗi scope 2/2 nhóm, khoảng
và cảnh báo đúng; chưa chứng minh freshness hoặc control. Browser hoạt động lại,
phiên đăng nhập có sẵn. Runtime/checkpoint hiện tại ở vendor backlog; next metadata
biến tần 2 và typed applicability/fresh command proof. Không physical write.

**EMS-23 / 18/10:** [Input gates và live read](evidence/ems-input-gates-2026-10-18.md).
SOC chỉ lấy từ latest có binding được phép, không receipt/history fallback;
measurement boundary rõ, lịch sử thiếu giờ không thành zero, phân bổ giới hạn
theo năng lượng/thời lượng. Shared EMS/schedule UI sửa zero-profit/undefined W
và thông báo thiếu dữ liệu. Tên/thứ tự forecast/balance dùng equipmentCatalog,
không vendor giả/code dự báo thô; kết quả cũ được xóa khi đổi thiết bị.
Full 2441 BE/366,58s và 19 scoped UI/35,60s đạt, Ruff/JS/build đạt.
GoodWe đã live đọc catalogue 6/6 và 7/7, requested battery 2/2 mỗi inverter;
chưa fresh device proof/control. Browser hoạt động ở live-read trước nhưng lại
bị Work settings chặn khi reload cuối; nhãn mới chỉ kiểm fixture. Quyền login/control đã có.
Checkpoint duy nhất và listener hiện tại ở vendor backlog; không replay lệnh/quota.

**GW-CTL-22:** [Requested parameter reads](evidence/requested-settings-read-2026-10-16.md)
qua optional shared interface/API/UI, không fallback cache hoặc nhận echo thành
readback. Sửa các false-positive trong shared verifier. Full BE 2398/330,81s và
16 scoped UI đạt; lint/78 JS/build đạt. Browser tool vẫn tắt, đã hỏi bật lại công cụ (không hỏi lại
quyền login/control). READ ONLY session99443/PID58105; next live requested read,
typed fresh configuration và command/result transport, không replay lệnh/quota.

**GW-CTL-21:** [Catalogue biến tần](evidence/inverter-settings-catalogue-2026-10-16.md)
đã triển khai qua shared DTO/API/UI, final 159 BE/16 UI đạt, Ruff/78 JS/build đạt.
Tự đăng nhập thành công; CTL-20 cả hai inverter đọc 2/2 nhóm pin. Live catalogue
chưa xác minh: discovery chưa nạp sau restart, rồi browser tool bị tắt trong Work
settings. READ ONLY session62148/PID56536, kiểm lại trước dùng. Tiếp live catalogue
và typed settings/transport/order/fresh readback, không replay quota/lệnh.
User tái xác nhận quyền thử đổi thông số an toàn; không xin lại hoặc mô tả thiếu
transport/readback thành thiếu quyền. Chưa có physical write/nghiệm thu GoodWe.

**GW-CTL-20 (16/10):** [Partial settings inspection](evidence/settings-partial-read-2026-10-16.md).
Shared DTO/API/UI giữ nhóm đọc thành công, giải thích từng nhóm chưa đọc, dừng khi
rate limit/backoff; integrity/auth/unknown vẫn fail closed. 138 BE/16 UI đạt,
Ruff/77 JS/build đạt. Live verification còn chờ phiên đăng nhập mới sau tab/process
interruption; một READ ONLY listener PID51804/session33024. Không replay quota/lệnh.
Full inverter catalogue/order/fresh readback chưa hoàn tất; endpoint research đã
ghi lại để tiếp tục, không suy battery settings thành toàn bộ cấu hình biến tần.

**GW-DATA-19 (16/10):** [Source-clock assessment](evidence/vendor-clock-status-2026-10-16.md).
Đã sửa future-source tự hợp lệ khi wall clock chạy tới; repeated source không gia
hạn deadline. Shared source/network UI tách giờ hãng/giờ nhận, badge tự hết hạn.
Final 70 BE/17 UI đạt, một live station observation đã kiểm; chưa xác minh clock
từng inverter hoặc three-cycle parity. Tiếp full settings/fresh readback và
technical-channel presentation; không replay quota. Runtime PID40580/session15144
READ ONLY, phải kiểm lại trước dùng.

**ARC-18 (16/10):** [Approved archive recovery](evidence/archive-capacity-2026-10-16.md).
User duyệt 512 MiB; đã áp dụng một lần qua admin UI, shared persisted policy có
RBAC/CSRF/revision/audit/disk guards. Live ghi tiếp; fingerprint toàn bộ dữ liệu
cũ không đổi, gap cũ còn nguyên. 95 scoped BE/15 UI final đạt, lint/JS/build đạt.
Selector kho phân tích dùng chung tên/thứ tự thiết bị. Không replay quota mutation;
tiếp source-clock/settings/fresh readback và ma trận GoodWe còn mở. Runtime cuối
PID38579/session16810 READ ONLY; kiểm lại process/session trước tiếp tục.

**GW-CTL-17 (16/10):** Phiên đăng nhập đã xác minh; lỗi cache companion và
per-address value arrays đã sửa theo official client, không merge/fallback sai
serial. 129 BE/11 UI final đạt; cả hai biến tần đọc được hai nhóm pin lưu đệm. Không phải
fresh readback hoặc hardware acceptance. UI nhóm thông số chưa ánh xạ thành một
dòng đếm thay vì lặp nhiều hàng. Kho lịch sử đã chạm byte budget 256 MiB; chưa
xóa dữ liệu hoặc tự tăng quota. Chi tiết/tiếp tục ở checkpoint vendor backlog.

**GW-UI-16 / GW-CTL-16 (16/10):** [Device naming/order](evidence/equipment-labels-2026-10-16.md).
Ưu tiên mới của user đã có shared presentation catalog cho rollout/inventory/control/
schedule/EMS/realtime; tên + serial, nhóm loại trong nhà máy, search giữ chọn và ID.
Live sáu thiết bị đã kiểm; hai lựa chọn cũ được giữ, không gửi lệnh. Fallback number
không phải số hãng xác nhận, không suy quan hệ pin từ serial. Final combined UI 37
đạt; dark contrast đã sửa/kiểm. Reader selector/cache đã sửa theo public-client
receipts, expanded 108 BE/15 UI đạt; sau sửa null-field 45 BE affected đạt.
Live cache shape còn đối chiếu; phiên cuối hết hạn, reload xác nhận login trống.
Listener cuối PID27705/session36145 READ ONLY. Control chưa
nghiệm thu, compile/send/order/fresh readback vẫn chưa triển khai.

**GW-CTL-15.2 (15/10):** [Settings inspection](evidence/goodwe-settings-inspection-2026-10-15.md).
Shared read-only inspection contract/API/UI implemented, separate from engine
readback; dynamic menu IDs and numeric cache only. 81 BE/11 UI passed before
final hover regression. Live route returned no usable battery catalogue;
session is authenticated. Next resolve live battery selector/menu applicability
and fresh result/readback contract. User authority exists; no physical command,
blanket write flag or claimed commissioning. Source-clock/chart issues stay open.

**GW-UI-06 / GW-CTL-15 (15/10):** [History recovery và control gap](evidence/station-history-recovery-2026-10-15.md).
Đã sửa stale archive chart, retry/recovery, shared toolbar và nhãn control-only;
corrected 28 UI/52 BE đạt. User cho phép kiểm thử điều khiển GoodWe, giao agent
chọn giới hạn an toàn. Phần cloud control/config/readback thực sự chưa triển khai;
không mô tả thành chỉ thiếu quyền/profile. Next xác minh contract và bounded test
plan qua engine chung; chưa có physical write, không mở flag hàng loạt.

**GW-UI-05 (15/10):** [Shared expansion](evidence/in-app-expansion-2026-10-15.md)
đã thay native fullscreen bằng in-app layer, giữ mounted refresh/focus, sticky
close, viewport coverage và diagram label/circle sizing. Corrected 28 UI, final
flow 16 UI và 3 BE đạt (selection không cộng trùng). Live qua receipts đã kiểm;
tiếp station chart grouping, source-clock/field contract; whole GoodWe vẫn mở.

**Ưu tiên user GW-UI-04 đã chốt (15/10):** [History toolbar](evidence/energy-history-toolbar-2026-10-15.md)
sửa mất chữ selected tab, căn controls, responsive và màu trường theo theme.
32 UI đạt, final toolbar 4 đạt (không cộng trùng); live đúng kỳ tuần đã kiểm.
Tiếp GW-A14-08 native fullscreen tự thoát vừa tái hiện; chưa sửa/đóng lỗi.

**Checkpoint mới — GW-UI-02 (15/10):** [implementation và QA](evidence/goodwe-monitoring-hierarchy-2026-10-15.md)
đã sửa availability sau AC/PV fallback, hierarchy chart/disclosure, shared theme
colors, rounded axes, dialog header và report-date calendar coverage. 97 BE + 3
flow tests đạt; final affected UI 38 đạt, energy coverage rerun 11 đạt; không cộng
trùng các selection. Live hierarchy/chart/coverage đã kiểm, chưa đạt whole-GoodWe
hoặc pixel acceptance. Tiếp exact source-time/mapping và station chart grouping;
không mở gate điều khiển. Checkpoint duy nhất nằm trong vendor backlog.

Audit trước — GOODWE-ACCEPTANCE-01: [audit 14/10](evidence/goodwe-acceptance-audit-2026-10-14.md)
kết luận **chưa nghiệm thu toàn bộ GoodWe/UI**. 363 scoped BE và 59 UI đạt sau sửa
assertion privacy cũ; không đổi production behavior. Live operation/MPPT tải được,
nhưng source-clock, inverter mapping và UI hierarchy/chart parity còn mở.
Tiếp GW-A14-01/02 và GW-A14-03…06; tái hiện riêng fullscreen GW-A14-08. Các đoạn
SESSION-07 bên dưới là lịch sử, không thay checkpoint duy nhất trong vendor backlog.

SESSION-07: [Sự cố/Bảo trì](evidence/incident-maintenance-workflows-2026-10-14.md)
đã sửa filter/export/privacy, create-refresh, enable/pause có revision và firmware
staging không dispatch; 86 scoped BE/21 UI đạt. Tiếp policies/playbooks và management
edit/serializer, notification semantics. Phiên thật hết hạn; không coi fixture là
live acceptance, không dò credentials hoặc tự mở cổng ghi.

**Cập nhật 14/10/2026:** xem [biểu đồ thiết bị GoodWe](evidence/goodwe-device-chart-2026-10-13.md)
và [lựa chọn Google/OSM](evidence/map-provider-choice-2026-10-14.md). Yêu cầu mới cho phép cập nhật backlog: bước đang mở **SIDEBAR-AUDIT-14**, rà 15 sidebar/tab con, quyền và dữ liệu nhạy cảm, mã kỹ thuật, bố cục. Hai agent đã dừng; main tiếp quản. Không dùng checkpoint lịch sử bên dưới thay kết quả mới.
Biểu đồ operation/MPPT đã có dữ liệu thật; chưa nghiệm thu toàn bộ GoodWe.
Lượt [audit sidebar](evidence/sidebar-acceptance-audit-2026-10-14.md) đã chốt SA14-01…08:
103 scoped BE và 41 UI đạt; 15 UI affected chạy lại sau polish cuối đạt (không cộng trùng),
Ruff/74 JS/diff/build đạt. Ma trận 15 sidebar giữ rõ các workflow chưa nghiệm thu.
Tiếp SA14-09 privacy ở native/diagnostic/export với canary, rồi SA14-10 role/form/dialog
và pixel comparison; không chạy lại navigation sweep để thay cho kiểm nghiệp vụ.
Tiến triển SESSION-06: [privacy + workflow Nhật ký](evidence/sidebar-privacy-journal-2026-10-14.md)
đã sửa free-text/native/legacy read boundaries, list/export filters và VERIFIED semantics;
full 2.235 BE đạt trước patch cuối typed-configuration, có affected rerun riêng.
Tiếp incident/maintenance form/export theo role và populated UI; không tuyên bố đóng
mọi serializer hoặc SA14-10.
Tiếp nối: [điện năng và trạng thái từng biến tần](evidence/goodwe-device-energy-2026-10-14.md)
qua interface chung; 82 scoped BE, 28 UI đạt (10 UI chạy lại sau chỉnh bố cục),
đã kiểm tra dữ liệu thật và build. Còn source-clock tức thời, lịch sử dài hạn,
readiness lúc khởi động, các workflow GoodWe khác và nghiệm thu giao diện toàn bộ.

**Checkpoint 09/10/2026 — SESSION-06:** đã tiếp tục theo lệnh mới sau commit `2e6b893`.
Xem [checkpoint duy nhất](vendor-feature-backlog-2026-10-05.md#resume-checkpoint) và
[verification cập nhật](evidence/energy-flow-ui-2026-10-09.md): receipt TTL cố định từ BE
đến flow, hết hạn ẩn power/SOC và giữ history; tooltip tách vendor/receipt/deadline.
49 scoped BE+UI đạt, full 114 UI đạt/206,33s. GoodWe source-clock/motion thật,
LIVE-01 đối chiếu, UI pixel/style và các chart E09.5–11 vẫn mở. Next: exact time/sign
contract/repeated source timestamp; nếu thiếu evidence tiếp E09.7 calendar từ daily rows,
không lặp expiry fix hoặc giả GOOD/timezone. Giữ một server read-only, không
push/deploy/physical write. E09.11 và ASSESS-EMS-01 vẫn kế hoạch, chưa triển khai.

Đây là lộ trình nền R01–R12. Từ **08/10/2026**, điểm vào tiếp tục chuẩn là [checkpoint và runbook trong vendor backlog](vendor-feature-backlog-2026-10-05.md#resume-checkpoint), theo yêu cầu người dùng; tài liệu này giữ các chi tiết/gate R01–R12, không tạo hàng đợi cạnh tranh. Chỉ dẫn mới, cụ thể của người dùng được ưu tiên; ở plan mode chỉ khảo sát/lập kế hoạch, không sửa file hay commit.

- Đọc tài liệu này, `AGENTS.md`, trạng thái Git và bằng chứng liên quan trước khi chọn việc. Không dựa vào trí nhớ hội thoại hoặc số test của lần trước.
- Bắt đầu từ **Điểm tiếp tục** bên dưới, làm một lát cắt hoàn chỉnh BE → FE → test → tài liệu nếu có UI. Không tự chuyển sang sửa nhãn nhỏ khi nhiệm vụ an toàn/dữ liệu còn làm được.
- Không hỏi lại quyền làm các việc nội bộ thuộc lộ trình đã được giao. Hỏi khi có quyết định sản phẩm không thể suy ra, thay đổi phá vỡ tương thích, nghĩa vụ license chưa rõ hoặc hành động ngoài phạm vi cho phép.
- Khi bị chặn: ghi chính xác thiếu gì, ai/cái gì có thể giải quyết, phần độc lập nào vẫn làm được; chọn mục READY tiếp theo có đủ phụ thuộc. Không dừng cả dự án chỉ vì thiếu tài khoản/phần cứng.
- Không tự push, triển khai, gửi thông báo thật, sử dụng credentials thật hoặc phát lệnh thiết bị. Lộ trình không cấp quyền cho các hành động này.
- Kết thúc mỗi đợt: cập nhật trạng thái, bằng chứng, rủi ro còn lại và **Điểm tiếp tục**. Chỉ commit phạm vi đã rà soát khi chế độ hiện tại cho phép; không gom sửa đổi không liên quan của người dùng.
- Không có thực thi nền giữa các phiên. “Tiếp tục” kích hoạt phiên làm việc kế tiếp theo checkpoint đã lưu.

## 2. Baseline và giới hạn bằng chứng

Đã kiểm tra Git khi lập kế hoạch: nhánh `fix/real-data-engine-integration`, HEAD `567a9d0`, cây làm việc sạch trước khi thêm tài liệu này. Hai commit trước là `c40633e` và `5dc8d76`.

Các sửa UTC/EMS và form hãng đã commit; không đưa lại vào backlog như thể chưa làm. Số **1.198 Python / 33 browser** là kết quả được ghi ở đợt trước, **không phải suite vừa chạy khi lập lộ trình**. R01 phải xác minh artifact hoặc chạy lại để lập baseline kiểm chứng.

Nguồn lập backlog:

- [Trạng thái triển khai](implementation-status.md), [26 màn hình](mockup-coverage.md), [sidebar chuẩn](sidebar-subtabs-architecture.md).
- [Containment sau merge](master-merge-review-2026-09-27.md), [real-data remediation](real-data-remediation-2026-09-27.md), [sidebar follow-up](sidebar-followup-2026-09-27.md).
- [Rà soát legacy](legacy-project-audit.md), [inventory legacy](evidence/legacy-project-inventory.json), [source audit](vendor-source-audit.md).
- [Browser contract](browser-test-contract.md), [nghiệm thu phần cứng](hardware-acceptance.md).

Đây là kế hoạch bao phủ hệ thống, **không phải chứng nhận đã tìm hết lỗi**. Những thiếu sót ghi trong tài liệu cần được đối chiếu code mới nhất trước khi sửa. Danh mục cũ có thể chứa mô tả đã lỗi thời; không xóa lịch sử kiểm thử để làm nó giống hiện trạng.

## 3. Bất biến bắt buộc

1. READ ONLY mặc định. Giữ các cổng 503 cho read chưa có live integration và 409 cho control chưa commissioned; chỉ thay trạng thái của đúng đường đã đủ bằng chứng và được nghiệm thu, không mở khóa hàng loạt.
2. Không đưa simulator/seed vào production observations. Phân biệt measured, declared, estimated, stale và unknown; thiếu dữ liệu không biến thành 0 hoặc thành công.
3. Mọi đọc/ghi phải kiểm scope ở server. Recheck quyền, binding, revision và freshness tại thời điểm hành động, không chỉ khi render UI.
4. Một controller, command engine chung, idempotency, serialization theo thiết bị, quarantine khi không rõ kết quả. ACK không bằng VERIFIED; không retry ghi mù.
5. Giữ sidebar 15 mục, inventory 26 màn hình, shared shell và stylesheet. Tái sử dụng owner hiện tại, không tạo client/dashboard cạnh tranh.
6. Legacy: URL + revision + file/hash + license/nghĩa vụ + applicability + owner + tests trước khi import. Public không đồng nghĩa được phép sao chép. Không suy model/firmware/register từ thương hiệu.
7. Billing/savings/reactive-energy vẫn unknown khi thiếu biểu giá hiệu lực, timezone, meter, đơn vị, chiều và dữ liệu đồng bộ. Advisory không là dispatch hoặc hóa đơn đã xác minh.

## 4. Lịch dự kiến và thứ tự

Ước lượng **ngày công tập trung**, không phải ngày lịch hay tốc độ cam kết của agent. Đây là dải dự trù cho một vòng sửa chữa/pilot; không bao hàm hoàn thiện mọi hãng, SaaS hoặc mọi thiết bị. Tái ước lượng sau R01 và sau từng đợt. Phát hiện P0 được xử lý trước các đợt tính năng.

| Đợt | Ưu tiên / phụ thuộc | Ngày công dự trù | Kết quả phải giao |
|---|---|---:|---|
| R01 | P0, bắt đầu ngay | 1–2 | Baseline tái lập, sổ lỗi, ma trận route → owner → nguồn → quyền → test |
| R02 | P0, sau R01 | 3–5 | Vá lỗ hổng quyền/secrets/command guards đã xác nhận, negative tests |
| R03 | P0/P1, sau R01; giữ R02 gates | 3–5 | Chuẩn dữ liệu thật, thời gian/chất lượng/nguồn thống nhất qua API và UI |
| R04 | P1, sau R01; trước mọi import mới | 2–4 | Đối chiếu 30 legacy projects và nguồn sau merge, chọn reuse hợp pháp |
| R05 | P1, sau R02–R04 | 5–10 | Hoàn thiện từng lát cắt account → discovery → read → persistence → UI |
| R06 | P1, sau R02–R03 | 3–5 | Cấu hình dispatch/billing có kiểm quyền; biểu giá hiệu lực và tính đúng |
| R07 | P1, sau R03–R05 cho transport được chọn | 4–7 | Agent/storage vận hành bền vững, recovery/retention/backfill có kiểm chứng |
| R08 | P1, sau R02–R03; tái dùng R05 khi cần | 3–5 | Incident → maintenance → notification/report có trạng thái thật |
| R09 | P1, sau R02–R07 theo chức năng | 4–7 | TOU/EMS advisory và control lifecycle không vượt commissioning |
| R10 | P1/P2, theo chức năng đã ổn định | 4–6 | Kiểm tra toàn bộ 15 mục/26 màn hình, VI/EN, accessibility, responsive |
| R11 | P1, sau các đợt đưa vào release | 2–4 | CI/checks tái lập, package/restore/upgrade/soak và bằng chứng release |
| R12 | Gate phát hành, sau R11 | Theo thiết bị/quyền truy cập | Nghiệm thu pilot/hardware riêng từng exact profile; không mở khóa bằng fixture |

R02/R03 quan trọng hơn mở rộng reuse. R04 có thể chạy khi một phần R02/R03 bị chặn. R10 được thực hiện từng lát cắt cùng các đợt trước, nhưng chỉ đóng sau rà soát tích lũy. Không mặc định mọi R05/R07/R09 có thể hoàn thành trong dải trên: tách subtask và ghi phần ngoài release khi phát hiện quy mô lớn hơn.

## 5. Checklist từng đợt và điều kiện đóng

### R01 — Kiểm kê và baseline

- Xác minh Git, thay đổi chưa commit, môi trường Python/Node/browser, lệnh CI và constraints; không đổi nhánh hoặc cài dependency tùy tiện.
- Đối chiếu log/exit `/tmp/solar-vendor-form-python.{log,exit}`, `/tmp/solar-vendor-form-browser.{log,exit}`, `/tmp/solar-vendor-form-build.log`, `/tmp/solar-vendor-label-browser.log`. Thiếu/mơ hồ thì chạy lại; không coi `/tmp` là bằng chứng bền vững.
- Lập `docs/remediation-findings.md`: mỗi mục có ID, severity, loại CONFIRMED_BUG / UNBUILT / INVESTIGATE, file/symbol/route, cách tái hiện, ảnh hưởng, owner, phụ thuộc, test dự kiến và trạng thái.
- Lập ma trận các đường đọc/ghi, production/simulator, auth/scope, provenance/freshness, sidebar sở hữu và coverage. Kiểm tra ngữ nghĩa, không coi grep TODO/default là kết luận lỗi.
- Rà liên kết tài liệu bị thiếu/lỗi thời, số liệu snapshot và chỗ mâu thuẫn giữa registry/implementation/coverage.
- **Đóng khi:** baseline có commands + exit + revision, backlog ưu tiên có bằng chứng và danh sách chưa khảo sát; chốt lát cắt R02 đầu tiên.

### R02 — An toàn, phân quyền và tính toàn vẹn giao dịch

- Kiểm role/site/object scope trên mọi mutation, export/download, binding, mapping review, WebSocket và background job; kiểm đổi scope/session revoke giữa preview và commit.
- Rà CSRF/session/API key, secret redaction/vault, log/error leakage, outbound URL/SSRF và file/path handling theo đường thực sự tồn tại; không tuyên bố có exploit khi chưa tái hiện.
- Kiểm bypass bằng payload flags, stale revision, replay, concurrent requests, duplicate retries; đảm bảo denied requests không tạo command/job hoặc side effect.
- **Đóng khi:** lỗi P0/P1 xác nhận trong phạm vi có regression, quyền bị từ chối ở server, các cổng 503/409 và quarantine được kiểm thử; rủi ro chưa giải quyết ghi rõ và chặn release tương ứng.

### R03 — Dữ liệu thật và semantics

- Rà mọi giá trị vận hành mặc định/seed, missing vs zero, NaN/Infinity, unit/scale/sign, source conflict và binding ambiguity.
- Chuẩn timestamp UTC + timezone hiển thị; DST, out-of-order, duplicate, future/stale, gaps, counter reset/rollover, partial coverage và provenance.
- Đối chiếu overview/device/flow/history/report/EMS dùng cùng dữ liệu, cùng lý do unknown; không tự nội suy hay ngoại suy lifetime từ cửa sổ lưu ngắn.
- **Đóng khi:** có regression biên và kiểm nhất quán API/UI; mọi dữ liệu không đủ điều kiện hiển thị lý do, không biến thành KPI chắc chắn.

### R04 — License, revision và owner của legacy

- Đối chiếu inventory cũ với thư mục hiện tại `~/Downloads/before_project`; ghi thiếu thư mục/khác revision/hash thay vì coi mô tả từ Windows là hiện trạng.
- Mỗi trong 30 dự án có disposition: reuse / reference-only / defer / reject, nguồn ghim, license theo file/dependency, nghĩa vụ phân phối, owner hiện có và hợp đồng tính năng.
- Đối chiếu nguồn unreviewed sau merge với hai registry; chỉ promote bằng chứng đã rà. Đồng bộ notices, pins, packaged data nếu có thay đổi.
- Chọn lát cắt reuse nhỏ nhất có ích cho workflow hiện hữu, ưu tiên đọc/normalize/history/error handling. Không nhập cả cây hoặc tạo client trùng.
- **Đóng khi:** 30 dòng được đối chiếu hoặc đánh dấu blocked có lý do; chỉ các dòng có provenance/license rõ được xếp READY để import. Chưa resolve nguồn dùng trong runtime thì không coi release sạch license.

### R05 — Account và vendor read workflows

- Mở rộng trong adapter hiện hữu, từng vendor/endpoint/model: validation, authentication/renewal, explicit discovery, pagination, quotas, timeout/backoff và lỗi đã kiểm chứng; không tự suy ngữ nghĩa error code toàn hãng.
- Đối chiếu GoodWe/Sungrow plant/point limits, Growatt region và tất cả tám form với request schema. Thêm submit/validation/error/retry/RBAC tests, không chỉ nhãn/secret masking.
- Nối native observations → ingestion → storage → trạng thái nguồn/UI, không dùng decoder/compiler thuần làm bằng chứng live transport. History/alarm chỉ thêm khi có contract và owner rõ.
- **Đóng từng lát cắt khi:** mock transport contract + API + browser đạt, không secret leakage/cross-site mixing, đường unsupported vẫn khóa. Live acceptance là trạng thái riêng, không bắt buộc dùng credentials thật trong suite.

### R06 — Billing và cấu hình vận hành

- Xây editor theo owner Cài đặt/EMS có schema, scope, revision, audit cho billing meter, dispatch device và tham số thực sự cần; phân biệt declared_specs với operational config.
- Version/effective interval cho tariff, currency/unit/timezone, import/export, interval alignment và rounding; reactive energy/peak demand chỉ tính khi đủ đầu vào phù hợp.
- Kiểm boundaries DST, đổi tariff giữa kỳ, thiếu meter/giá, gap, số 0 hợp lệ; cost/savings không lấy catalogue estimate làm bill thật.
- **Đóng khi:** lưu/reload/permission/conflict UI→API có test; con số có thể truy về observations + tariff revision; thiếu dữ liệu trả unknown/advisory có lý do.

### R07 — Agent, lưu trữ và phục hồi

- Ưu tiên collector/ingestion đang có: enrollment, revocation, sequence/replay, outbox durability, reconnect, duplicate delivery, restart và giới hạn polling.
- Rà SQLite transaction/migration/retention, scoped pagination, backfill/rollup và explicit coverage; đo tải trước khi đề xuất đổi kiến trúc. Giữ một controller cho tới khi có thiết kế được duyệt.
- Chia service install, mTLS/rotation, RTU/managed update thành subtask theo license/protocol và nền tảng thực tế; không hứa hỗ trợ khi mới có config.
- **Đóng khi:** chứng minh restart/retry không mất hoặc nhân đôi kết quả, restore có diễn tập trên dữ liệu giả; giới hạn throughput/storage/offline công bố từ đo đạc.

### R08 — Vận hành, cảnh báo, báo cáo

- Incident dedup/recovery/order, maintenance review/closure, firmware draft và journal phải phản ánh trạng thái thật. Không báo OTA thành công khi chưa có executor/acceptance.
- Hoàn thiện notification editor và delivery lifecycle theo kênh chọn: vault, quyền, retry/dedup, lỗi và audit; test bằng fake transport, không gửi thật.
- Report/export kiểm scope, large query/pagination, unknown metrics và provenance; PDF/email là subtask riêng nếu chưa có implementation/dependency phù hợp.
- **Đóng khi:** user journey incident → xử lý → audit/report có test thành công/thất bại/không quyền, trạng thái delivery không nhầm config saved với delivered.

### R09 — Lịch, EMS và command lifecycle

- Rà TOU timezone/DST/full-week, compile digest, stale preview, conflict arbitration, constraints/hysteresis và plan revision; advisory không tự tạo schedule/command.
- Dùng forecast/optimizer legacy chỉ sau R04, đầu vào đủ và provenance rõ; cold start không tạo đường cong giả. EV recent user declaration không là trusted device telemetry.
- Với exact profile đủ evidence: compiler → preview → confirm → serialization → send → readback/quarantine; timeout/restart/replay phải fail safe. Không thêm wildcard commissioning hoặc suy register hãng khác.
- **Đóng khi:** simulation/negative contracts chứng minh mọi đường không đủ quyền/evidence/freshness đều không ghi; kết quả physical chỉ VERIFIED sau acceptance và readback thật.

### R10 — Hoàn thiện trải nghiệm theo sidebar

- Lập ma trận 15 mục/26 màn hình: happy path, empty, loading, error/retry, forbidden, stale/unknown, mobile và VI/EN. Không coi route smoke là coverage mọi thao tác.
- Kiểm nhãn/keyboard/focus, contrast, reduced motion, tràn bảng/tab, deep link giữ site/filter và thao tác double-submit; dùng primitives/style hiện hữu.
- Gắn từng thiếu sót UI với API owner và test; không làm màn hình giả thành công để đạt mockup.
- **Đóng khi:** ma trận có kết quả và screenshot fixture không chứa dữ liệu khách hàng, browser assertions cho luồng quan trọng, phần deferred được ghi và không tuyên bố full acceptance.

### R11 — Release engineering

- Kiểm CI thực sự chạy gì; thêm backend/browser riêng job hoặc riêng lệnh, Ruff, static JS, package/import và registry/license consistency theo môi trường được hỗ trợ.
- Dependency/security review và reproducibility, backup/restore/migration, startup/shutdown, load/soak; không tự thêm framework để lấp checklist.
- **Đóng khi:** fresh checkout tái lập checks, artifact gắn revision/commands/exits, không có P0/P1 chưa xử lý trong phạm vi release; các giới hạn pilot được công bố.

### R12 — Nghiệm thu thực địa có kiểm soát

- Chốt exact device/logger/firmware/account/region, quyền thao tác, transport, safety limits và kế hoạch dừng/khôi phục với người có thẩm quyền.
- Read-only trước; đối chiếu số đo, timestamp, units và freshness. Write chỉ trong phiên được phép riêng, với preview/confirm/readback và acceptance record.
- **Đóng theo profile khi:** đủ bằng chứng hardware và điều kiện vận hành. Không có phần cứng/quyền thì BLOCKED, không mở khóa và không gọi production-ready.

## 6. Quy tắc validation và bằng chứng

Sau mỗi **đợt triển khai mạch lạc**, gom verification theo `AGENTS.md`, sửa lỗi và chạy lại checks bị ảnh hưởng; không chạy full suite sau từng chỉnh sửa nhỏ.

Môi trường đã dùng trước đây: `/tmp/solar-fleet-audit-8ec68fd/bin/`; phải kiểm tồn tại/phiên bản trước khi dùng. Từ repository `~/Desktop/solar-fleet-ems`, lệnh chuẩn với Python của môi trường đã xác minh:

```sh
python -m ruff check .
python -m pytest tests -q
python -m pytest ui_tests -q
find src/solar_fleet/static -name '*.js' -type f -exec sh -c 'for f do node --input-type=module --check < "$f" || exit; done' sh {} +
python -m build
git diff --check
```

- **Không gộp collection Python/browser** vì đã có trùng tên module. Missing dependency/skip/failure không tính là pass.
- Test dùng fixture cô lập, không dịch vụ hãng, tài khoản khách hàng hoặc thiết bị thật. Kiểm network isolation khi mở rộng test harness.
- Khi thay implementation, cập nhật coverage và chạy `python scripts/measure_code.py --update-doc`; inventory không phải test hoặc phần trăm hoàn thành.
- Ghi revision/tree scope, command, exit, pass/fail/skip/warning, log và giới hạn trong evidence Markdown đã version control. Không chỉ giữ đường dẫn `/tmp`; không lưu secrets/payload nhận diện.
- Documentation-only: kiểm diff, đọc lại file và liên kết mới; có thể không chạy application suite nhưng phải ghi rõ. Không gắn số test cũ vào đợt chỉ sửa tài liệu.

## 7. Sổ tiến độ và điểm tiếp tục

Trạng thái: READY = làm được ngay; TODO = chưa bắt đầu/phụ thuộc; IN_PROGRESS; BLOCKED (bắt buộc lý do và bước giải tỏa); VERIFIED_SOFTWARE; ACCEPTED_HARDWARE. Không dùng DONE chung cho code và commissioning.

| ID | Trạng thái ban đầu | Checkpoint / bằng chứng |
|---|---|---|
| R01 | IN_PROGRESS | R01.1 đã kiểm artifact, môi trường, chạy 54 safety tests và lập [findings/ma trận bước đầu](remediation-findings.md); chưa audit toàn bộ routes |
| R02 | IN_PROGRESS | RF-002 đã tái hiện và sửa guard trước từng send, 6 regression đạt; chưa audit toàn bộ control/transport |
| R03 | TODO | UTC đã sửa ở `c40633e`; còn rà semantics toàn tuyến |
| R04 | IN_PROGRESS | Đã đối chiếu macOS 30/30 dự án, 43 locked files khớp; OpenEMS khác số file, Solis thiếu license; xem legacy-reconciliation-2026-09-28.json. Chưa legal/owner acceptance cho import mới |
| R05 | TODO | Form labels đã sửa ở `567a9d0`; chưa chứng minh submit/live end-to-end đầy đủ |
| R06 | IN_PROGRESS | Editor pin/device và giá nhập VND theo hiệu lực UTC, revision/audit; tính ước tính interval nằm trọn phiên bản giá. Chưa utility billing, sửa/supersede giá, thuế/phí/export |
| R07 | TODO | Chọn collector/storage slice sau baseline |
| R08 | TODO | Notification delivery, reports và maintenance acceptance còn mở |
| R09 | IN_PROGRESS | Cấu hình advisory lưu/reload và conflict guards; chưa optimizer/conflict arbitration/physical dispatch |
| R10 | IN_PROGRESS | Planning editor VI/EN, accessible fields/status, save/reload/conflict browser contracts; chưa acceptance 26 màn hình |
| R11 | IN_PROGRESS | CI tách backend/browser jobs, Chromium fixture và Ruff toàn cây; local build kiểm chứng, chưa hosted CI/fresh-checkout/restore/soak |
| R12 | BLOCKED | Chưa có exact-profile hardware acceptance/quyền thử ghi riêng; không cản R01–R11 |

**Điểm tiếp tục hiện tại — GoodWe native reads thực tế + UI, 08/10/2026:**

Ưu tiên mới: sửa số liệu đứng yên/lệch thời điểm. Đã triển khai monitor đọc lại local
mỗi 15s ngay trong dialog, nhịp SEMS+ 60s (không SLA hãng), bỏ cache station 15 phút,
nút “Lấy số liệu mới nhất” dùng collector chung và trả trạng thái chờ/lỗi rõ ràng.
Selector nhà máy gồm tên/hãng/tài khoản (identity chỉ org-admin). Suite cuối lát cắt
đạt 1.894 backend / 104 browser; live latest-client và đối chiếu nhiều chu kỳ thật
còn mở tại LIVE-01 trong [checkpoint chuẩn](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).
Chưa tuyên bố realtime từng giây hoặc mọi màn đủ
dữ liệu. Tiếp theo rà từng sidebar có input nào còn thiếu, rồi mock/power-history/
MPPT/battery relationship; không lấp dữ liệu trống bằng tổng nhà máy hoặc dữ liệu giả.

Runbook mới bao gồm BUG-LIVE-02 (bảng thông số phía dưới modal khác snapshot với
panel live; cần tái hiện client mới), toàn bộ UI/VQA/interface và kế hoạch DE/AI.
Storage audit xác nhận UNKNOWN timestamp ghi đè mỗi kênh; DE-00 lưu receipt hữu hạn
là việc chưa triển khai, không phải warehouse đã tồn tại. Không tiếp tục từ các
điểm ưu tiên lịch sử bên dưới nếu mâu thuẫn checkpoint đầu vendor backlog.

**Ưu tiên mới từ người dùng: số liệu ở Tổng quan và các màn khác chưa có.** Đã tìm
API station flow/statistics bị thiếu trong connector, viết `StationReport` monitoring
chung và đường adapter → guarded poll → store → scoped fleet/site → UI/report.
Kênh này tách canonical để không giả thời gian/GOOD-quality hoặc mở điều khiển.
Số kiểm thử và live acceptance mới phải đọc evidence 08/10, không lấy baseline bên dưới.
Chưa hoàn tất power history, alarm, device KPI mapping, toàn bộ UI hay physical control.

08/10 follow-up: sửa statistics thực tế (dated day/month/year bucket, không flat
summary fallback) và thêm DeviceReport riêng mỗi inverter từ telemetry+telecounting.
Live Tổng quan đủ 6 KPI/8 ngày, hai inverter khác serial/AC, có 5 kỳ phát/sạc/xả.
Shared device detail/realtime card + inventory/site table, không SOC station→device.
Tiếp theo ưu tiên GoodWe equipment history/MPPT/runtime + battery relationship và
timezone, kiểm lại UI deep flows. 11 ảnh portal đã phân loại vào backlog; AC-port,
backup/cold-start, mode, on/off/dispatch chưa được triển khai hoặc nghiệm thu.

- Người dùng đã liên kết GoodWe SEMS+ hk trong SolarOne và đăng nhập lại để QA.
  Đã sửa batch telemetry hỏng vì envelope thành công bỏ trường `data` trên logger/
  BATTERY_BANK. Chỉ miễn trường data ở đúng loại/endpoint; không bỏ qua auth/lỗi schema.
  Controller đã lưu sáu snapshot qua luân phiên, ba có số đo, 220 native points.
  Không timestamp nguồn; không canonical KPI, history chart hoặc quyền ghi mới.
- UI dùng một native inspector chung cho chi tiết/giám sát: lọc nhóm, tìm tiếng Việt,
  alias thân thiện, mã kỹ thuật ẩn mặc định, giữ đơn vị/zero/null. Sửa boolean hóa
  connectivity ở OperationalViews, bộ đếm unknown, tên/loại/lọc thiết bị, cảnh báo
  zero hardcoded và trạng thái đồng bộ tài khoản. Tổng quan tách đã nhận/đã xác minh.
- [Evidence](evidence/goodwe-live-read-ui-2026-10-08.md): cuối đợt BE **1.860 passed**,
  UI **100 passed**; native UI thật inverter 98, meter 24, logger 0 kèm giải thích;
  15 sidebar đã mở ở trạng thái rỗng và tài khoản thật. Không là pixel/hardware acceptance.
- Tiếp theo: tiếp tục UI mock chi tiết/network/EMS/native và thử deep flows; nghiên cứu
  source timestamps, exact model/firmware, battery relationship, I3 history/alarms.
  GoodWe portal có work-mode/TOU/peak-shaving/smart-charge, nhưng API/control/readback
  chưa đủ hợp đồng và nghiệm thu. Không tự mở khóa chỉ vì có menu hoặc tài khoản.
- Môi trường QA thủ công trong cùng browser phải dùng **localhost** nếu SolarOne thật
  dùng **127.0.0.1** (hoặc browser profile riêng): cookie không tách theo port.
  Không dùng phiên thật trong automated tests. Giữ một controller, writes=false;
  không commit/push/deploy. Chưa tuyên bố toàn bộ UI hoàn thiện hoặc yêu cầu Deye ngay.

**Checkpoint trước — SEMS+ read-only connector trial, 07/10/2026:**

- Đã triển khai I1/I2 có giới hạn qua cùng GoodWe plugin: auth/region/consent/vault,
  typed discovery/related devices, native telemetry và connectivity UNKNOWN end-to-end.
  [Evidence](evidence/goodwe-semsplus-connector-2026-10-07.md): BE 1.843 passed,
  browser 98 passed; fixtures không gọi hãng. Không là live hoặc pixel acceptance.
- Form SEMS+ riêng dùng email/mật khẩu/máy chủ, không App ID/Secret; đã sửa autofill
  tài khoản SolarOne lẫn vào form hãng, xóa password sau phản hồi, nhãn trạng thái và
  cảnh báo dễ hiểu. Người dùng tự nhập và xác nhận consent; không lấy bí mật qua chat.
- Tiếp theo Q1-connector: xác thực trên SolarOne → kiểm tra đọc → đối chiếu inventory,
  type/relationship/time/unit với portal; mọi sai khác giữ UNKNOWN, bổ sung contract test
  đã loại bí mật trước sửa mapping. Không tự đổi vùng hoặc mở ghi. Deye vẫn cần app keys.
- Các phần độc lập còn làm được: UI pixel/accessibility toàn 26 màn, density/hierarchy,
  nested rules, source timestamps/canonical mappings và network executor. Không gọi tất cả
  là “chờ tài khoản”. I3 history/alarms và live soak còn mở. Chưa commit/push/deploy.

**Checkpoint trước — GoodWe portal QA, 07/10/2026:**

- Người dùng đã đăng nhập SEMS+; [baseline chỉ đọc đã loại định danh](evidence/goodwe-portal-qa-2026-10-07.md) ghi inventory, số đo thay đổi, alarm recovery/acknowledgment và nhóm chức năng logger/analytics/report. Không lấy credentials/cookie/token, không gọi API bằng phiên browser, không ghi phần cứng; tab được giữ để đối chiếu tiếp.
- Không hỏi lại tên app từ logo. Q1-portal có bằng chứng, **Q1 SolarOne connector chưa chạy**. GoodWe runtime còn classic SEMS. Nguồn MIT gateway SEMS+ đã kiểm code/test ở revision ghim, chưa nhập code hay thử live credentials.
- Sửa xác nhận: `GoodWe.latest()` bỏ online cố định (version 0.3.1); giữ native status và missing timestamp. Common boolean vẫn gộp unknown vào false: I2 phải xử lý end-to-end, chưa được coi xong chỉ từ bản vá này. UI SEMS+ tách portal/inventory/connector, không mở form legacy cho mật khẩu SEMS+.
- Bước tiếp theo: scoped I1 auth/region/allowlist/errors/consent và I2 typed discovery cho SEMS+ qua plugin/Controller hiện hữu; connectivity ba trạng thái và native timestamp/unit. Fixtures trước, rồi người dùng nhập lại tài khoản **trong SolarOne** khi connector đủ điều kiện. Không tái sử dụng/copy browser session. Không suy các nút portal thành capability được mở khóa.
- UI U/R10 vẫn chưa hoàn tất: pixel/accessibility toàn 26 màn, nested rules/auto model mapping và network executors còn mở. Không tự chuyển mọi công việc còn thiếu thành “chờ tài khoản”. Kết quả checks đợt này cập nhật ở evidence; chưa commit/push/deploy.

**Checkpoint trước — UI chuyên sâu EMS/network, 07/10/2026:**

- [Evidence](evidence/ui-deep-workspaces-2026-10-07.md): EMS action schema theo device, draft trống, fence và lossless legacy preservation; directory/inspector/dry-run ba cột; network khai báo tách quan sát; bốn specialist chart panels chọn kênh; lớp bản đồ. Shared shell/app.css, không seed production hoặc tự unlock capability.
- Verification cuối: 96 browser đạt (150,38s), BE 1.810 đạt/13 warnings (293,97s), Ruff/55 JS/build/56 assets byte-match/diff-check đạt. 16 ảnh final VI/EN/1600/430, zero page errors/overflow/commands. Các lần lỗi setup test/capture ghi trong evidence, không tính là đạt.
- Vẫn chưa đóng U/R10: OR/nested conditions, auto exact-model phase/MPPT mapping, physical network diagnostics/Wi-Fi/mTLS/OTA và pixel/accessibility acceptance còn công việc kỹ thuật, không chỉ thiếu credentials.
- Q1 đầu tiên có thể là kiểm tra portal GoodWe **chỉ đọc do người dùng đăng nhập**, để xác minh nền tảng/quyền/plant ID. Không gọi đây là SolarOne connector acceptance: SEMS+ integration chưa xác minh. Deye còn app keys/grants. Không lưu secrets/customer payload/screenshot định danh trong Git; không thử ghi phần cứng từ quyền login.
- Đã mở và giữ tab in-app `https://semsplus.goodwe.com/#/login` cho người dùng đăng nhập, chưa nhập credentials hoặc chấp thuận điều khoản. Chờ người dùng báo đã đăng nhập; không đọc password fields. Tab này là portal hãng, không phải SolarOne.
- Giữ thứ tự interface I0–I6 trong backlog canonical; chưa thay core/adapter ở đợt này, chưa commit/push/deploy. Tiếp tục sửa UI độc lập với hãng bị chặn; sau baseline read-only mới chốt các interface gaps có bằng chứng.

**Checkpoint trước — UI biểu đồ quan sát, 07/10/2026:**

- Đã tiếp tục cổng U, không nhảy sang refactor backend. Device history và realtime chung bộ so sánh cùng đơn vị, lọc thời gian/chất lượng, min/max/count/time, bảng truy nguồn. Tách device ID trong channel identity; dữ liệu UNVERIFIED phải chủ động chọn, marker rỗng, không đổi quality backend. Thông số canonical có nhãn VI/EN thay code.
- Xem [evidence](evidence/ui-observation-inspector-2026-10-07.md) cho test/QA và giới hạn. Không seed production, tài khoản thật, hardware write, commit/push/deploy.
- Verification: 89 UI đạt (150,50s, trong quá trình refinement); final affected 10 UI đạt (17,31s); 1.810 BE đạt (310,88s, 13 warnings); Ruff/51 JS/build/52 wheel assets/diff-check đạt. Tám ảnh inspector VI/EN + một realtime; fixture riêng đã dừng. Không quy thành pixel acceptance.
- Tiếp theo vẫn UI: nhóm chart AC-phase/DC-string/battery/latency đúng mapping, network topology/unknown, action fields theo capability, nested EMS, map layers và nghiệm thu pixel/accessibility toàn bộ. Cải thiện chart hiện tại không đồng nghĩa đã xây mọi nhóm chart chuyên sâu. Không suy phase/MPPT từ tên native gần giống.
- Q0/Q1 còn prerequisites Deye/GoodWe đã ghi; chưa yêu cầu người dùng nhập mật khẩu. Refactor I0–I6 theo kế hoạch dưới chỉ sau UI và baseline QA hoặc kết luận blocked có phạm vi.

**Checkpoint trước — kế hoạch interface đã hợp nhất, 07/10/2026:**

- Theo yêu cầu người dùng, toàn bộ nghiên cứu và kế hoạch theo hàm nằm trong [vendor-feature-backlog-2026-10-05.md, Phần II](vendor-feature-backlog-2026-10-05.md#interface-plan), gồm 34 intent và đối chiếu F01–F58. File kế hoạch tách trước đây chỉ còn redirect, tránh hai nguồn cập nhật khác nhau.
- **Thứ tự được yêu cầu:** U (UI tồn đọng) → Q0 (điều kiện tối thiểu đăng nhập an toàn) → Q1 (người dùng nhập tài khoản, QA đọc có scope) → I0–I6 (chuẩn hóa từng nhóm hàm) → Q2 (QA hồi quy). Hãng bị blocked không chặn nghiên cứu/triển khai độc lập trên hãng đủ điều kiện; không bịa live acceptance.
- Giữ IntegrationRegistry/Controller làm nền; chung semantics khi khả thi, derived service có provenance, extension đặc thù giữ riêng nhưng chung guards. Không ép mọi hãng có mọi method, không cho direct send bypass CommandEngine.
- Lượt 07/10 chỉ chỉnh tài liệu, chưa sửa UI/backend, chưa login/push/deploy; không chạy lại tests/build. Kế hoạch không tự cấp quyền viết phần cứng. Bước triển khai kế tiếp vẫn là UI theo các thiếu sót trong checkpoint 05/10 bên dưới; các prereq xác thực chưa được coi đã giải quyết.

**Checkpoint trước — vendor audit / UI onboarding, 05/10/2026:**

- Đã viết [58 hạng mục phát triển](vendor-feature-backlog-2026-10-05.md), phân biệt API/UI/marketing/lịch sử/chưa rõ; không suy Traffic System hay Supply System từ menu. [Audit interface](vendor-interface-audit-2026-10-05.md) ghi 7 findings: registry thật nhưng history/alarm chưa nối, facade trùng có lỗi quality tái hiện, native routes phần lớn pure/locked, Bluesun island và auth còn thiếu. Không sửa backend ở đợt này.
- UI onboarding tách module, provider/OEM đúng danh mục, search/inspect hồ sơ thực, chống response muộn, nguồn kỹ thuật thu gọn, bước ở cột trái, responsive VI/EN. Visual QA bắt và sửa chữ `null` từ DOM replaceChildren. Không thêm seed production, fake graph/online hoặc lệnh.
- Xem [evidence](evidence/ui-onboarding-audit-2026-10-05.md) cho lệnh, số test và phạm vi. R10 vẫn mở, không nghiệm thu pixel toàn bộ 26 màn hình.
- Tiếp tục UI: phase/string/battery/latency charts đúng semantics, network/topology empty/unknown, action fields theo capability, nested EMS và map layers/accessibility. Giữ 15 sidebar, một stylesheet; không lấp số liệu thiếu. Backlog tính năng hãng là cho tương lai, không tự triển khai 58 mục.
- Gate QA thật vẫn mở: Deye cần application keys và kiểm grant/region; GoodWe phải xác định SEMS/SEMS+ và nối contract thật. Chưa xin mật khẩu, chưa login hãng. IA-03 cần regression/fix trước khi dùng facade nhưng chưa thấy nó nằm trên poll chính; không đánh đồng với dữ liệu dashboard hiện tại.

**Checkpoint trước — UI account readiness / EMS / TOU, 04/10/2026:**

- Đã thêm preflight không thu mật khẩu, GoodWe chọn nền tảng/cảnh báo SEMS+, diagnostic khóa lựa chọn khi đang chạy và xác nhận phạm vi global sync. Một rule editor ba cột cho tạo/sửa/đa điều kiện, chọn metric/unit đã quan sát, không preset ngưỡng. TOU resize pointer/phím 15 phút, hủy kéo bằng Esc, chọn ô đích trên mobile và undo. Không thêm seed production/core adapter/hardware action.
- Đã soạn [bộ hướng dẫn xin quyền API](vendor-api-access-guide-vi.md) theo từng hãng và mẫu thư; không đánh đồng mọi hãng cần App ID/Secret. Chỉ nghiên cứu công khai, chưa đăng ký/gửi đơn thay người dùng.
- Verification cuối: **84 UI đạt** (133,92s), **1.810 BE đạt** (291,03s, 13 warnings; trước sửa Esc frontend cuối), Ruff/50 JS modules/build/wheel 51 assets/diff-check đạt. 12 ảnh VI/EN mới, không page overflow/exception; xem [bằng chứng và giới hạn](evidence/ui-account-readiness-2026-10-04.md). Đây không phải nghiệm thu pixel toàn bộ UI.
- R10 tiếp theo: chart AC-phase/DC-string/battery/latency cần đúng semantics, onboarding/network sâu, nested rule và field hành động theo model, map layers/clustering, touch trên thiết bị thật, accessibility và pixel/usability. Tiếp tục UI độc lập; không lấp bằng data giả, không coi chỉ chờ tài khoản.
- Gate tài khoản thật: Deye chưa có app keys; GoodWe chưa xác định app/version và connector SEMS+ chưa được kiểm chứng. Portal cũ có thông báo chuyển nền tảng; không suy mọi API/vùng đã tắt. Solis OAuth trong code dùng client_credentials khác customer-consent contract chính thức; cần reconcile trước live QA. Các phần này là việc backend còn thiếu, không được báo đã sẵn sàng chỉ vì có form hoặc khóa. Không xin mật khẩu trong chat, không tự login/phát lệnh/push.

**Checkpoint trước — UI toàn workspace, 04/10/2026:**

- Chỉ dẫn hiện tại ưu tiên toàn bộ UI; đợt này không tiếp tục core backend, login hãng, push hay hardware. Đã rà 26 nhóm màn hình theo mock chi tiết, không dùng collage SolarHub làm chuẩn style; không thêm seed production.
- Đã sửa shared spacing/empty tables/mobile drawer và giữ plant scope; form gửi lại sau lỗi, bảo toàn bản nháp khi live refresh; bỏ các panel protocol dựng số đo/session mẫu. Thêm basemap đất liền/GPS thật/pan/zoom, bulk editor ba cột, model/HA collector fields và register rows thay JSON, datetime-local, realtime sáu KPI + flow/chart/status/mini-charts, SLA/handover/maintenance layout. [Bằng chứng và giới hạn](evidence/ui-whole-workspace-2026-10-04.md).
- Verification: **78 UI đạt** (120,63s), gồm 31 routes trên installation thật sự trống; **1.810 BE đạt** (297,77s, 13 warnings) trước các refinements UI cuối; Ruff/48 JS modules/build/wheel byte comparison/diff-check đạt. Visual sweep 32 primary/site + 29 deep desktop + 5 mobile không page overflow/exception. Không suy pixel acceptance từ các số này.
- R10 vẫn IN_PROGRESS: cần nghiệm thu pixel/usability, đúng nhóm chart AC-phase/DC-string/battery/latency, EMS rule-builder và sâu onboarding/network, calendar resize/touch, map layers/clustering, accessibility. Không coi chúng chỉ là chờ tài khoản hoặc lấp bằng fake data. Giữ các phần độc lập này trước khi tự mở rộng core; sửa cả BE chỉ theo phạm vi mới được giao.
- Deye/GoodWe chưa live acceptance, chưa thử tài khoản người dùng trong đợt này. Deye cross-customer app grants/customer tenancy và GoodWe platform/discovery vẫn mở; không hứa production-ready. Không tự nhắn yêu cầu mật khẩu trong chat hoặc phát lệnh thiết bị.

**Checkpoint trước — ngoại lệ core Deye cùng UI, 04/10/2026 (lịch sử):**

- Chỉ dẫn mới cho phép triển khai backend luồng Deye email/password ngay, cùng UI. Đã tách ứng dụng quản trị khỏi form tài khoản, xác thực trước khi lưu, mã hóa credentials, kiểm session/revision và buộc liên kết lại khi khóa thay đổi/tắt. Không mở rộng quyền: chỉ quản trị viên toàn tổ chức được liên kết; chưa customer self-service đa tenant. Xem [bằng chứng Deye](evidence/deye-managed-connection-2026-10-04.md). Các dòng “chưa sửa backend/login” dưới đây mô tả đợt trước, không còn là trạng thái của lát cắt mới.
- Verification đợt Deye: **1.810 backend đạt** (298,96s, 13 warnings), **67 browser đạt** ở lần full cuối (103,96s); 21 Deye/registry và 11 UI liên quan đạt ở các lần kiểm tra bổ sung. Ruff/all-JS/build/inventory/diff-check đạt. Đã xem ảnh VI/EN desktop/mobile, chỉnh dialog 700px và bảng tài khoản cuộn ngang trong card; không có live acceptance hay seed production.
- Đợt UI tiếp theo đã thực hiện: bảy calculator grid/phase/heat/SG-ready/EV/genset/black-start thay JSON/presets bằng field trống; chart lịch sử bảy kênh với trục kW/% và ngắt khoảng thiếu; network summary/collectors/profiles/observed metadata trống. Sửa SG-ready đọc đúng `target_tank_temp_c`, bỏ fallback VUF/CUF bằng 0 và nhãn tuân thủ suy đoán. Chỉnh shared headings/spacing và chart mobile. **1.810 BE đạt** (301,77s, 13 warnings), **70 UI đạt** cuối (112,29s), Ruff/JS/build đạt. Xem [bằng chứng](evidence/ui-completion-pass-2026-10-04.md).
- Tiếp theo: form engineer còn dài và timestamp ISO cần hướng dẫn/chọn giờ dễ dùng; chart pha/MPPT, network topology/onboarding/rollout và bản đồ nền; trạng thái site scope chưa giữ khi reload. UI 26 màn hình chưa đạt nghiệm thu pixel/usability toàn bộ. Deye cần xác nhận app A (không nhà máy) dùng cho customer B và cấp quyền phù hợp; [hướng dẫn và thư hỏi hãng](deye-developer-setup-vi.md) đã đối chiếu portal. Customer self-service/multitenancy và GoodWe platform/discovery chưa hoàn thiện; không coi fixture là live acceptance, không phát lệnh hay hứa production-ready.

- Đợt mới: TOU click/keyboard/kéo cả slot desktop/sao chép ngày/hoàn tác trong bản nháp; báo cáo mixed chart + 4 mini-panels, archive/download; bỏ JSON kịch bản thị trường, thay bằng field và validation rõ ràng. Xem [bằng chứng 04/10](evidence/ui-interactions-2026-10-04.md). Không sửa backend/core/login, không tự triển khai lịch hoặc giao dịch. Cuối đợt 64 UI đạt (98,82s), sau chỉnh CSS mobile 9 ca liên quan đạt (16,91s); 1.791 backend đạt (284,81s, 13 warnings), 38 ca calculation/market đạt. Ruff/JS/build đạt; đây không là nghiệm thu pixel/hardware/production.
- Việc UI tiếp theo: các calculator EMS còn JSON, chart đo đếm đa kênh/pha, chi tiết network/onboarding/rollout và map nền. Tiếp tục kiểm tra trống/có dữ liệu/lỗi và responsive; chưa đóng R10 hay tuyên bố pixel-perfect mọi màn. TOU drag/copy cơ bản đã có, không tiếp tục liệt kê là hoàn toàn chưa xây.

- Đợt refinement mới: ma trận TOU trống/đã lưu, giá 24h thay JSON, giờ Việt Nam, hiệu suất %, thẻ điều khiển gọn, bảng cảnh báo 8 cột + charts, wizard liên kết và các tab sâu. Xem [bằng chứng mới](evidence/ui-refinement-2026-10-03.md). Cuối đợt **56/56 UI đạt, 87,70s** và **1.791/1.791 backend đạt, 13 warnings, 289,81s**; Ruff/JS/build đạt. Đây là kiểm thử local trên working tree chưa commit, không là release/hardware acceptance.
- Người dùng đã cho phép sửa riêng lỗi tiền: baseline/optimized cost được làm tròn trước khi tính savings/percentage/profit. Đã có hồi quy trường hợp lệch 1 VND và các tariff/load biên; không hạ assertion hoặc đổi thuật toán dispatch. Không sửa core/adapter khác trong đợt mới.
- Kiểm tra 32 route chính + 29 tab sâu desktop và 5 view mobile, sửa thêm `[object Object]`, `null%`, thanh phân bố giả, fallback người thao tác/hãng và prerequisite xanh gây hiểu nhầm. JSON nhập giá và kịch bản thị trường đã bỏ; công cụ JSON kỹ sư EMS khác vẫn còn. Tiếp tục UI: map nền, multi-metric/phase charts, TOU resize/touch, exact-model native fields, rollout/network/onboarding chưa đủ parity. Sau UI: Deye read-only do người dùng nhập credentials → sửa từng đường backend kèm regression → QA tổng, không sửa backend mù trước hoặc chờ cuối mới test.
- Theo chỉ dẫn mới của người dùng, hoàn thiện UI theo các mockup chi tiết trước khi sửa backend/core tiếp. Ảnh SolarHub đơn giản chỉ mô tả ý tưởng, không thay thế bộ mockup đầy đủ.
- Đã sửa shared styles/icon SVG, luồng site thật, danh sách/thêm nhà máy, ảnh minh họa đúng loại công trình, hướng dẫn kết nối hãng, nhóm điều khiển và lịch đã lưu. Ngoại trừ lỗi làm tròn được cho phép riêng, giữ nguyên core và thay đổi adapter/backend có sẵn của người dùng.
- Bằng chứng và giới hạn tại [UI reference pass](evidence/ui-reference-pass-2026-10-03.md). R10 vẫn IN_PROGRESS; còn đối chiếu pixel/interaction ở trang chuyên sâu, bản đồ nền, chart/editor và màn hình thiết bị. Không gọi phần còn thiếu là chỉ chờ credentials.
- Các khẳng định tuyệt đối trong mục 01/10 bên dưới là lịch sử, **không tiếp tục coi là đã nghiệm thu**: đã tìm thấy dữ liệu hiển thị dựng sẵn, tiến trình thành công giả, nhãn kỹ thuật và diễn giải bảo mật quá mức trong code giao diện. Các chỗ được sửa được liệt kê trong evidence, không tuyên bố đã tìm hết mọi lỗi.
- Người dùng cho phép mở trang Deye sau khi xong UI, tự nhập email/mật khẩu rồi kiểm thử đọc. Chưa mở/đăng nhập thật; không thu mật khẩu trong chat, không phát lệnh phần cứng. Hướng dẫn App ID/Secret mô tả giới hạn connector hiện tại, không phải email/password integration đã hoàn thành.

**Lịch sử — đợt UI/UX Humanization, Subtab Navigation & Crash Remediation (01/10/2026):**

Đợt này giải quyết dứt điểm các phàn nàn và lỗi giao diện người dùng nghiêm trọng theo phản hồi trực tiếp:
1. **Khắc phục lỗi sập trang `button is not a function`:**
   - Trong `device-workspace.js`: chuẩn hóa hàm tạo nút bấm, alias `button: btn` trong toàn bộ context UI để loại bỏ triệt để ngoại lệ TypeError khi người dùng chuyển qua các tab kiểm thử giao thức.
2. **Gọn gàng dải Subtab Thiết bị (`#devices/main`):**
   - Tái cấu trúc 20 subtab kéo dài vô tận gây rối mắt thành **6 subtab chính mạch lạc**:
     1. `inventory`: Danh mục thiết bị (Device Inventory)
     2. `inspector`: Kiểm tra thanh ghi Modbus (Modbus Register Inspector)
     3. `protocols`: Giao thức & Hồ sơ hãng (Vendor Protocols & Lab)
     4. `native_config`: Tham số theo thiết bị (Device Parameters)
     5. `health`: Sức khỏe & Độ tin cậy (Health & Reliability)
     6. `firmware`: Quản lý Firmware & OTA (Firmware Compliance & OTA)
   - Thiết kế thanh công cụ phụ (`.protocol-subbar` và `.protocol-selector`) tích hợp dropdown chọn 16 bộ công cụ lab/giao thức hãng (`solis_mqtt`, `goodwe_sems`, `growatt_sph`, `solis_hybrid`, `deye_hybrid`, `solarman_v5`, `smartess_local`, `sungrow_shx`, v.v.), giữ trọn vẹn khả năng kiểm thử của kỹ sư mà không làm rối người dùng phổ thông.
3. **Giữ chỉ mục Sidebar bên trái khi ấn các subtab:**
   - Triển khai thuật toán định tuyến `findActiveNavEntry(entries, state)` trong `workspace.js` ánh xạ chính xác tất cả các trang con, subtab và section về đúng menu cha trên sidebar (Overview, Plants, Devices, Control, EMS Rules, Schedules, Incidents, Reports, Settings, v.v.).
4. **Sửa lỗi dính liền chữ các liên kết thao tác:**
   - Cập nhật quy tắc CSS `button.link` trong `app.css` với `display: inline-flex`, `gap: 4px`, `margin-right: 8px` và padding/hover hợp lý, chấm dứt hiện tượng chữ dính liền (`Mở logger / agent / mạngQuản lý nguồn dữ liệu`).
5. **Thân thiện hóa (Humanize) toàn bộ Điều phối EMS & Máy tính tư vấn:**
   - Thay thế toàn bộ mã hex vô nghĩa (`6cc445cdbe4211f0434d9dfd`) bằng tên thân thiện, hãng và số serial (`Biến tần · Hãng (Serial)`).
   - Thêm nút **Nạp cấu hình mẫu chuẩn (Preset)** và nút **Xóa trắng (Clear)** cho tất cả máy tính điều phối (Volt-Watt quy chuẩn lưới, Bơm nhiệt COP, Cân bằng pha Fortescue IEC 61000-4-30, Đội sạc xe điện EV Fleet DLM) để người dùng nghiệp dư không bị bỡ ngỡ trước khung JSON trống.
   - Trình bày kết quả tính toán dưới dạng thẻ KPI trực quan, huy hiệu trạng thái (RUN/TRIP, COP, VUF/CUF) và bảng điều phối rõ ràng; đóng gói toàn bộ JSON kỹ thuật vào thẻ mở rộng `<details>` để kỹ sư tra cứu khi cần.
6. **Nâng cấp Kho bí mật (Secrets Vault) & Lịch sử bản ghi:**
   - Thay thế hộp thoại JSON thô bằng thẻ thông tin bảo mật chuẩn hóa: Trạng thái kho (`AVAILABLE`), Thuật toán (`Fernet AES-128 + HMAC`), Số tài khoản bảo vệ và cam kết Zero-Knowledge an toàn tuyệt đối trên trình duyệt.
   - Hiển thị metadata bản ghi dưới dạng Fact Card lịch sử thay cho chuỗi JSON raw.

**Kết quả kiểm thử & xác minh toàn diện (Consolidated Verification):**
- `ruff check .`: PASS (0 errors)
- `node --check` (11 files JavaScript): PASS (0 errors)
- `python -m build --no-isolation`: PASS (`solar_fleet_ems-0.2.0.tar.gz` và `.whl` thành công)
- Full pytest backend: **1.789 passed, 0 failed trong 281.26s**
- Full pytest browser/UI contracts: **38 passed, 0 failed trong 61.51s**

**Điểm tiếp tục cũ ngày 01/10 (đã được checkpoint 03/10 thay thế):**
- Duy trì chế độ READ ONLY mặc định. Không dùng credentials thật hoặc phát lệnh phần cứng khi chưa nghiệm thu R12.
- Chuẩn bị tài liệu kỹ thuật và hướng dẫn người dùng kết nối thiết bị Deye (OpenAPI qua App ID/Secret và Modbus TCP / SOLARMAN V5 Logger cục bộ).

Tiếp nối: đã thêm durable user/session revisions xuyên HTTP reads/preview, queued commands, rollout, reconciliation và WebSocket; signed plan giữ operator revision, post-ACK giữ quarantine/order IDs. Storage migration/second connection/rollback và unrelated-authority controls có tests. Bản source cuối đã kiểm chứng: backend 1613 passed (12 warnings), browser 33 passed; Ruff, JS syntax/linkage, sdist/wheel build và git diff --check đạt. Xem mục đầu findings cho log/exit artifacts và giới hạn. Ưu tiên còn lại là exact-object entity fences (heartbeat vẫn invalidates), history/report/transport matrix và security surfaces/background owners. Không coi user/session counters là full-route coverage hoặc multiprocess safety; session lookup hiện dùng BEGIN IMMEDIATE, cần đánh giá contention. Không thay FE/protocol/commissioning; R01/R02 vẫn mở.

Đợt rộng 28/09: backend 1542 passed/12 warnings (253.46s), browser 33 passed (56.29s), exit 0. Hai suite này trước refinement cuối giữ idempotent replay sau revision change; bản cuối đã chạy lại 185 command-family tests, tất cả passed (1 warning). Ruff/build/inventory/diff check cuối đạt; JS 33 modules/linkage đạt. 41 ca collected mới so với baseline 1501. Không tuyên bố full-suite trên exact final tree, không manual visual/hardware/commit/push. Kind-wide revision có trade-off availability; user/session ABA và audit security surfaces chưa hoàn tất.

R01.20 partial: malformed persisted agent observation envelopes/samples are skipped before merge; authorized valid siblings remain available, invalid-only rows do not claim HAS_DATA. Synthetic reproducer 9 failed/5 passed; focused 43 passed/1 warning, exit 0. One fixture corrected after reproduction has no pre-fix claim. Ruff/JS/build passed; inventory regenerated. Final backend 1501 passed/12 warnings, 232.50s; browser 33 passed, 52.14s; both exit 0 (`/tmp/solar-r0120-{backend,browser}.{log,exit}`). Cloud telemetry, agent-definition corruption and broader consumers remain outside this slice; no UI/vendor/write semantics or hardware acceptance change.

Final R01.19 verification supersedes pending wording below: full backend **1487 passed / 12 warnings, 225.19s**, exit 0 (`/tmp/solar-r0119-backend.log`, `/tmp/solar-r0119-backend.exit`), collected after all additions. Local synthetic evidence only.

R01.19 adds task-local composed read guards and Deye internal auth-lock/budget/HTTP checks. Wired preview, execution order/config/readback, reconciliation and HTTP configuration; send ACK handling unchanged. Synthetic pre-fix 7 failed/4 passed; focused 206 passed/1 warning, browser 33 passed, exit 0. Ruff/whitespace/JS linkage/build passed; inventory regenerated. Full backend pending. No UI/vendor semantics/hardware acceptance change; other transport owners and general ABA remain open. See findings for evidence limits and child-task context propagation constraints.

R01.18 scoped credential fence: atomic opaque integration credential revision in `Vault.put`, controller cache rejects stale authentication. Initial pre-fix 3 failed/1 passed; initial full backend log verified 1455 passed/12 warnings, no separate exit artifact. Expanded with 19 queued/direct-route/whole-wave credential and ABA cases: focused 144 passed/1 warning, browser 33 passed, both exit 0. No pre-fix or final expanded full-tree run claimed for the expansion. Ruff/whitespace/build/JS linkage passed, inventory regenerated. Cached adapter reopening is explicit, not automatic. Deye read/order internal authenticate/budget awaits lack guard propagation (source inspection only). No UI/hardware changes; general ABA and malformed telemetry remain open. See findings for limitations.

R01.17 fixed RF-020: both non-rollout HTTP confirm owners now pass session guards; rollout execution reuses all-target context checking. Corrected pre-fix 7 failed/45 passed; focused 151 passed/1 warning, browser 33 passed; final backend 1451 passed/12 warnings, exit 0 (`/tmp/solar-r0117-backend.log`, `/tmp/solar-r0117-backend.exit`). Net 28 added cases, including multi-step order-wait denial retaining order IDs and real lock contention. Ruff/JS/build passed, inventory regenerated. No frontend/hardware scope change. Keep single controller, unknown-outcome quarantine and accumulated changes; no credentials/hardware/commit/push authorized. See latest findings for evidence limits.

Final backend verification supersedes pending status below: 1420 passed/12 warnings, exit 0 (`/tmp/solar-r0116-backend.log`, `/tmp/solar-r0116-backend.exit`). Collected before final three cases, separately passed in focused 99-case run; no 1423-case full-tree run claimed.

R01.16 implements queued rollout origin-session/source/cancellation guards after device lock/configuration and transport/readback awaits, including adapter before-send callbacks. Added 19 synthetic cases with real lock contention and two-target claimed denials; focused 99 passed/1 warning, browser 33 passed, Ruff/JS/build passed. Backend pending in `/tmp/solar-r0116-backend.log` (started before final three cases, separately verified by focused run). Inventory regenerated. No pre-fix reproducer run claimed; initial test-body failures are not safety evidence. Preserve uncertainty quarantine after send, snapshot/ABA limitations, single-controller requirement and no hardware/credentials/commit/push authorization.

R01.15 fixed RF-019 request-boundary authorization and atomic wave preview. Added 20 cases, pre-fix 15 failed/5 controls; focused 113 passed/1 warning, browser 33 passed. Final backend **1404 passed/12 warnings**, exit 0 (`/tmp/solar-r0115-final.log`, `/tmp/solar-r0115-final.exit`); final-tree targeted 20 passed, 260 selected hashes unchanged. Ruff/JS/build passed, inventory regenerated. Read latest findings for limitations: HTTP confirm has no internal yield before claim, but queued execution has not inherited session/source guards. Snapshot equality does not prevent ABA. Preserve accumulated changes and single-controller constraint; no hardware/credentials/commit/push authorized.

R01.14 final verification completed: backend **1384 passed/12 warnings**, browser **33 passed**, both exit 0; 264 source/test/static hashes unchanged. This supersedes the pending status in the batch note below. Artifacts and local-only limitations are recorded in findings.

R01.14 implemented RF-018: shared preview engine revalidates after lock/configuration; direct plans/control-execute routes supply session guards before persistence. Reproducer 20 failed/4 unchanged controls passed; focused 80 passed/1 warning. Ruff/JS/build passed, inventory updated; full backend/browser checks pending final artifact verification. No UI runtime/protocol/hardware changes. Rollout's multi-target persistence/disclosure and source-row revision boundaries remain unclosed; prioritize these next, including session revocation while waiting for runtime.lock. Keep all accumulated changes and single-controller constraint.

R01.13 implemented RF-014–017: access-check main/admin alias revalidates session/context and discards failed adapter caches; latest rejects stale caller Device; reconciliation rechecks lock/order/readback boundaries and retains TIMEOUT on denial; weather/overview rechecks session/scope/site after fetch. Reproducers and explicit closure gaps are recorded at the start of findings. Next: reproduce preview plan disclosure/persistence after revoke, then rollout revisions/context; review credential changes preserving binding identity, malformed samples and ABA fencing. Keep one-controller limitation and do not claim internal transport cancellation. Final verification evidence is recorded in findings/coverage, not inferred from prior checkpoint totals.

R01.12 (27/09/2026): cloud latest lưu site_id/binding_id tại ingest; latest() xác minh envelope, sample device/binding/source và integration/binding/site hiện tại trước khi trả samples/native. Legacy thiếu provenance trả NO_DATA đến poll hợp lệ, không backfill bằng identity hiện tại. Reproducer 11 failed/42 passed; focused 82 passed/1 warning. Fixtures cũ được chuyển sang explicit synthetic cloud provenance, không nới guard production; browser fixture vẫn chặn outbound HTTP. Full validation/evidence trong findings. Chưa audit mọi consumer đọc store trực tiếp; access-check, malformed sample handling, ABA/multiprocess còn mở.

R01.11 (27/09/2026): poll rejects device vendor / site id, vendor, source mismatch before transport and snapshots selected sites across latest await. Reproducer 5 failed/36 passed; final controller 41 passed. No adapter/protocol/FE change. Site integration_id deliberately not constrained: discovery supports multiple account paths to one site. Cloud latest remains unguarded on read (source inspection, not a new reproducer); prioritize tests and migration-safe rejection next. Missing-site, empty-response site mutation and ABA/multiprocess coverage remain limitations. Evidence `/tmp/solar-r0111-*`; full verification recorded in findings after completion.

R01.10 (27/09/2026): RF-013 history/configuration post-await authority: repro 14 failed/15 passed, dùng chung synchronous revalidation callback với alerts. Thêm 3 barrier tests xác minh access-check giữ poll_lock tại stations/devices/latest, sync/disable bị chặn và lock được release. Final focused 51 passed/1 warning (16.23s), backend 1288 passed/12 warnings (166.34s), browser riêng 33 passed (51.15s); Ruff, JS syntax/import-export linkage, no-isolation build, inventory, diff check đạt. Artifacts `/tmp/solar-r0110-*`, source SHA256 file kèm theo. Không thay adapter/FE/control; chưa chứng minh full DessMonitor cache hoặc access-check session revoke. HEAD `567a9d0`, accumulated worktree giữ nguyên, không commit/push. Poll site/vendor và cloud latest chưa sửa, ưu tiên phiên kế tiếp.

R01.9 (27/09/2026): RF-011/012 tái hiện 10 failed/2 unchanged passed; alerts revalidate session/scope/device/integration/adapter/binding/site sau await và persist/correlate atomically; agent latest kiểm current device allowlist, snapshot site và sample device/binding/source. Final backend 1268 passed/12 warnings (157.26s), browser riêng 33 passed (50.58s), focused 49 passed/1 warning (14.16s). Ruff, JS syntax, no-isolation build, inventory và diff check exit 0; artifacts `/tmp/solar-r019-*`. HEAD `567a9d0`, giữ accumulated worktree, không commit/push. Access-check đọc code có giữ poll_lock nhưng chưa có barrier acceptance; không đánh dấu audit hoàn tất. Chi tiết/giới hạn trong findings register.

R01.8 hoàn tất slice: 15 reproducer đỏ trước sửa, transaction latest batch và binding identity guard; thêm DessMonitor cache-rejection/rediscovery test, không sửa adapter. Final backend 1256 passed/12 warnings, browser riêng 33 passed, focused 45 passed/1 warning; Ruff/JS/build/inventory/diff checks đạt. Artifacts `/tmp/solar-r018-*`; bản code cuối bao gồm refinement R01.7. Chưa commit/push; R01/R02 vẫn mở.

R01.7 evidence: repro 8 failed/11 passed; final controller 20 passed, Ruff/JS/build/inventory/diff checks đạt. Backend 1238 passed/12 warnings và browser riêng 33 passed (exit 0), nhưng chạy trước refinement skip-empty-latest và test rollback cuối; final full-suite còn cần rerun. HEAD vẫn `567a9d0`, giữ accumulated worktree, không commit/push. R01/R02 vẫn mở.

Thứ tự phiên kế tiếp:
1. Đọc Git status/diff/log và hướng dẫn repository; bảo toàn mọi sửa đổi ngoài phạm vi.
2. Đọc [findings register](remediation-findings.md), đầy đủ command engine và fixture/concurrency tests; artifact vendor-form đã xác minh ở R01.1, không chạy lại chỉ để lặp số liệu.
3. Đọc evidence R01.2–R01.8: latest batch atomic, binding identity guard, discovery stage/check/transaction; DessMonitor cache bị từ chối buộc rediscovery trước poll. Tiếp tục alarm/agent/latest-read, site-row/vendor identity và access-check concurrency; direct adapter calls và HTTP-client internal await vẫn ngoài bảo đảm.
4. Mở rộng ma trận mutation/export/download/WebSocket/background jobs, theo dấu permission/provenance tới owner; reproducer trước runtime fix, cập nhật checkpoint sau mỗi batch.

### Nhật ký lộ trình

R01.6 (27/09/2026): 5 poll reproducer đỏ trước sửa, unchanged xanh; snapshot integration/adapter/device/binding sau latest await chặn persist stale batch, kể cả response thiếu device. Thêm 3 regression report scope revoke trên session hiện hữu (CSV/XLSX/HTML). Backend 1228 passed, 12 warnings (153.17s); browser riêng 33 passed (51.17s); Ruff, 33 JS modules/linkage, build, inventory, diff check đạt. Discovery await và binding đã disabled trước poll chưa được xử lý. R01/R02 vẫn mở; không hardware/commit/push.

R01.5 (27/09/2026): route/controller thật + Deye MockTransport xác nhận disable trong auth/budget chặn control request, xóa cache adapter và giữ TIMEOUT/quarantine. Test mới `tests/test_control_integration_disable.py`; 99 focused tests passed, 1 warning (10.41s), `/tmp/solar-r015-validation.log`, exit 0. Không sửa runtime, chưa chạy lại full backend/browser. Report scope/CSV và poll mới rà code; cần reproducer poll trước kết luận lỗi. R01/R02 vẫn mở.

| Ngày | Phạm vi | Kết quả / giới hạn |
|---|---|---|
| 2026-09-27 | Lập kế hoạch | Đối chiếu Git, hướng dẫn và tài liệu trạng thái; lưu 12 đợt, tiêu chí đóng và checkpoint. Chưa thực hiện R01 đầy đủ, chưa sửa runtime hoặc chạy lại application suite. |
| 2026-09-27 | R01.1 baseline và phân loại ban đầu | Xác minh artifact lịch sử 1198 Python/33 browser, exit 0. Chạy mới 54 safety tests (1 warning), Ruff, JS syntax/linkage và build no-isolation đạt. Lập findings register/ma trận bước đầu; RF-002 ưu tiên tái hiện kế tiếp. Chưa sửa runtime, chưa full-suite rerun, chưa đóng R01 hoặc nghiệm thu hardware. |
| 2026-09-27 | R01.2 / R02 RF-002 | 6 simulator regressions đỏ trước sửa, xanh sau guard trước mỗi send. Full backend 1204 passed (12 warnings), browser riêng 33 passed; Ruff, 33 JS syntax/linkage, no-isolation build và inventory đạt. Giữ FAILED trước send / TIMEOUT khi đã gửi một phần. Không hardware, deploy hoặc push; R01/R02 còn mở. |
| 2026-09-27 | R01.3 / R02 preview binding | 5 reproducer đỏ trước sửa; plan lưu binding digest, kiểm sau preview read và trước send. Backend 1209 passed (12 warnings), browser riêng 33 passed; Ruff/JS/build/inventory/diff check đạt. Bổ sung 5 owner workflows. RF-006 auth/budget await và integration disable cần tái hiện kế tiếp; chưa sửa transport hoặc đóng audit. |
| 2026-09-27 | R01.4 / R02 RF-006 | 6 reproducer đỏ, 2 positive controls xanh trước sửa. Truyền engine guard vào Deye sau auth/budget và kiểm adapter identity; 8 ca đạt sau sửa. Backend 1217 passed (12 warnings), browser riêng 33 passed; Ruff/JS/build/inventory/diff check đạt. Giữ conservative TIMEOUT khi đã vào send; route-level disable và internal HTTP await còn mở. |
| 2026-10-01 | Hardware Adapters, Unified Interface & Local Daemon Batch | Xây dựng UnifiedInverterAdapter (interfaces.py), TOU schedule builder (tou_builder.py), bộ profile Modbus 8 hãng (Growatt, Sungrow, Huawei, Deye, Sunsynk, Sofar, SolaX, FoxESS) với 61 unit tests passed; hoàn tất LocalAgentDaemon (quarantine circuit-breaker sau 5 lỗi, REST API /api/agent/devices, persistence agent_latest); tích hợp Field Gateway UI vào data-workspace.js; 61 tests passed trong test_modbus_profile_decoders.py và test_local_agent_daemon.py, 14 passed trong test_malformed_agent_latest.py. |
| 2026-10-01 | EMS Optimizer, EVN TOU & High-Tech Energy Flow SVG UI | Xây dựng FleetInverterBalancer & EVNTOUOptimizer (src/solar_fleet/ems_optimizer.py) tối ưu hóa biểu giá 3 mức điện lực EVN theo QĐ 2699/QĐ-BCT, tự động sinh 6 slot TOU cho phần cứng biến tần; điều phối sạc/xả đa biến tần song song theo khoảng trống dung lượng SOC. Nghiêm cấm triệt để synthetic/dummy seed: từ chối 422 khi thiếu dữ liệu đo thật. Nâng cấp toàn diện Energy Flow UI (src/solar_fleet/static/energy-flow.js) và Topology / SLD (src/solar_fleet/static/topology-view.js) với hình học SVG chi tiết: cột truyền tải điện cao thế, giàn pin mặt trời monocrystalline, cục lưu trữ BESS với 5 nấc hiển thị SOC động và hiệu ứng nạp/xả, biến tần hybrid trung tâm với biểu tượng DC/AC và hiển thị tổng công suất biến đổi tức thời, phụ tải nhà máy / tòa nhà thông minh. 95/95 consolidated tests passed; 41/41 sidebar & workspace tests passed; node --check đạt; inventory cập nhật tự động. |
| 2026-10-01 | Battery Degradation, CLI Daemon Runner & Scalable Storage Retention | Tích hợp chi phí suy hao chu kỳ pin LFP (500đ/kWh) vào bài toán tối ưu kinh tế và đa kịch bản PV (P10/Nominal/P90) từ batpred/plan.py; bổ sung CLI command `solar_fleet.agent daemon --config <devices.json> --cycles <N>` với khả năng tự động enqueue spool và flush controller; mở rộng SQLite storage retention linh hoạt qua env `TELEMETRY_RETENTION_DAYS` (mặc định 30 ngày) và `MAX_TELEMETRY_POINTS` (mặc định 1.000.000 điểm) kèm composite index `samples_lookup(device_id, metric, received_at DESC)`. Đạt 116/116 passed tests hợp nhất; 0 failed; node --check passed. |
| 2026-10-01 | Predbat Electrochemical Integration, High-Tech Industrial UI/UX & Roadmap Status | Nhúng trọn vẹn mô hình điện hóa pin LFP từ batpred/predbat (hiệu suất nạp/xả vòng 92%, giới hạn C-rate an toàn 0.5C, hệ số phụ tải Weekend/Weekday); nâng cấp giao diện toàn diện trong app.css với phong cách High-Tech Industrial Cyber-Energy (thẻ kính mờ Glassmorphism, viền neon phát quang, vi tương tác 3D và thẻ chỉ số KPI chuyên dụng); đối chiếu và cập nhật trạng thái kiểm chứng 12 đợt R01–R12. Toàn bộ tests và syntax JS/Python passed. |
| 2026-10-01 | Sungrow Commercial Integration, Global CSS Enforcement & EMS Bounds Deepening | Xóa hoàn toàn inline style vi phạm ở site-overview-workspace.js bằng class .clickable chuẩn app.css; đăng ký hoàn chỉnh profile Sungrow Commercial (SG110CX, SG125HX, SG250HX) vào modbus_profiles registry với khả năng nhận diện 0-based wire address và 1-based protocol address cùng tính năng tổng hợp công suất MPPT; làm sâu thêm EVNTOUOptimizer với biên SOC cấu hình được (min/max/reserve SOC), kiểm tra và kẹp chặt đầu vào; nâng cấp giao diện dispatch-plan.js hiển thị dự báo đa kịch bản (P10/Nominal/P90) và lợi nhuận sau suy hao pin. Toàn bộ 1.775 backend tests passed (0 failed, 12 warnings), 38 ui_tests passed, node --check đạt, ruff check đạt, package build đạt. |
| 2026-10-01 | Deye Hardware Readback, Semantic Rules, Zero-Fake-Data & Architecture Audit | Đóng vòng đời lệnh Deye vào CommandEngine qua dynamic_read=True; bổ sung camelCase rules và so khớp TOU slots vào semantic readback; tách Sungrow SG110CX (110kW) và SG125HX (125kW), gỡ SG250HX chưa kiểm chứng; chuẩn hóa addressing mode theo protocol property; loại bỏ toàn bộ dữ liệu giả mềm trong EMS Optimizer (trả 422 khi thiếu SOC đo thật hoặc thiếu cấu hình máy); sửa log exception khởi động và đối chiếu canonical device identity trong local agent; phân định rõ poll_cycle_ms; đồng bộ hóa bảng tiến độ 12 đợt và thiết lập CURRENT_STATUS.md máy kiểm chứng. 1.781 backend tests passed, 38 UI browser tests passed, ruff check đạt, package build đạt. |

## 8. Đánh giá trạng thái thực thi 12 đợt (R01 – R12)

| Đợt | Tên đợt công việc | Tiến độ | Trạng thái kỹ thuật & Kết quả chuyển giao thực tế |
|:---:|:---|:---:|:---|
| **R01** | Kiểm chứng baseline, sổ lỗi, ma trận route–quyền | **IN_PROGRESS** | Đã lập ma trận baseline, findings register và kiểm soát route RBAC; tiếp tục rà soát toàn bộ 26 màn hình và API endpoints. |
| **R02** | Sửa lỗi an toàn: phân quyền, cách ly site, secrets | **IN_PROGRESS** | Bọc kín endpoint đọc/ghi theo site scope, mã hóa secrets; bổ sung transport guard re-read và binding digest trước khi send. |
| **R03** | Kiểm tính đúng dữ liệu: loại bỏ data seed/dummy | **IN_PROGRESS** | Đã loại bỏ hoàn toàn các fallback mặc định (SOC 50%, load 2kW, rated power 5kW); bắt buộc HTTP 422 khi thiếu dữ liệu đo thật. Tiếp tục rà soát telemetry pipeline. |
| **R04** | Đối chiếu 30 dự án legacy trong `before_project` | **IN_PROGRESS** | Đối chiếu 30 repo legacy, trích xuất decoders Modbus/TOU builder; duy trì source audit và third-party notices chặt chẽ. |
| **R05** | Hoàn thiện từng luồng hãng: account → discovery → UI | **IN_PROGRESS** | Có profile Modbus và forms cloud cho các hãng chính; tách biệt model capability (SG110CX 110kW vs SG125HX 125kW, gỡ bỏ SG250HX chưa kiểm chứng). Remote control đa hãng chưa mở khóa. |
| **R06** | Cấu hình dispatch/billing, biểu giá hiệu lực EVN | **IN_PROGRESS** | Tích hợp biểu giá EVN 3 mức (QĐ 2699/QĐ-BCT) trong `ems_optimizer.py` và dispatch editor; chưa tích hợp thanh toán/đo đếm utility thực địa. |
| **R07** | Agent daemon, lưu trữ, retry/restart, retention | **IN_PROGRESS** | `LocalAgentDaemon` có circuit breaker, CLI daemon, SQLite retention; đã sửa bắt exception khởi động và reconcile canonical device identity. |
| **R08** | Cảnh báo → bảo trì → thông báo → báo cáo | **IN_PROGRESS** | Incident Center, máy trạng thái cảnh báo phân loại truyền thông/phần cứng và nhật ký audit hash chain; kênh gửi thông báo ngoại vi chưa kiểm thử thực địa. |
| **R09** | Lịch TOU, EMS và vòng đời lệnh an toàn | **IN_PROGRESS** | Thiết lập Universal Energy Plan, tích hợp dynamic hardware readback (`dynamic_read=True`) cho Deye, mở rộng semantic readback camelCase và so khớp TOU slots. |
| **R10** | Rà 15 mục sidebar/26 màn hình, nâng cấp UI/UX | **IN_PROGRESS** | Thiết kế lại Energy Flow / Topology SVG, chuẩn hóa CSS toàn hệ thống, browser contracts; tiếp tục hoàn thiện các viewport cạnh. |
| **R11** | CI, package, kiểm thử tải, bằng chứng phát hành | **IN_PROGRESS** | Suite hợp nhất chạy local passed; `python -m build` đóng gói wheel/sdist; phân định rõ release evidence clean/dirty; chưa có bằng chứng hosted CI trên GitHub Actions. |
| **R12** | Nghiệm thu thực địa theo đúng model/firmware | **BLOCKED** | Chưa có nghiệm thu on-site trên phần cứng/firmware thực tế; Commissioning Gate khóa an toàn mặc định, từ chối mọi lệnh điều khiển chưa được cấp phép. |
