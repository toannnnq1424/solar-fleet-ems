# Độ phủ và dữ liệu công tơ · 29/11/2026

Giám sát và bảng thiết bị có công suất tác dụng công tơ theo dấu gốc. Giám sát bộ thu thập có mã sản phẩm và giờ nguồn riêng của danh mục hãng. Trạng thái thu thập vẫn phân biệt bản đo với danh mục. [Độ phủ API](vendor-feature-backlog-2026-10-05.md#equipment-coverage-and-collection-recovery-29-nov).

# Nguồn điện năng và điều kiện gửi lệnh · 29/11/2026

Điện năng nhà máy nêu rõ chỉ số bị thiếu trong báo cáo ngày đã nhận. Mục Điều kiện gửi lệnh liệt kê trường định danh còn thiếu và số chức năng có đặc tả đọc lại. Giám sát SEC3000C cho biết thiết bị thiếu Local Agent được gán hay đang chờ bản nhận đầu tiên. [Phạm vi dữ liệu và nghiệm thu](vendor-feature-backlog-2026-10-05.md#vendor-source-and-control-acceptance-29-nov).

Thiết bị có giờ nhận dữ liệu Local Agent tại Bộ thu thập & mạng, thử lại trong bảng Firmware và thông báo lỗi theo phạm vi trong Tài liệu. Bản nháp Firmware đã lưu mở trong Bảo trì. Nhật ký không có lệnh phần cứng trong lượt kiểm. [Đối chiếu](vendor-feature-backlog-2026-10-05.md#vendor-source-and-control-acceptance-29-nov).

# Thông số điện và yêu cầu đọc thiết bị · 29/11/2026

Chi tiết thiết bị hiển thị số điện theo pha và theo pin từ bản nhận Deye hoặc SVE có trường tương ứng. Deye bổ sung biểu đồ pin thứ hai, bộ đếm sạc/xả ngày và lưới theo pha theo danh mục thiết bị. Chọn yêu cầu đọc cấu hình rồi nhấn Đọc để nhận giá trị riêng từ Deye. Chẩn đoán Điều khiển xem số đo hãng của đúng thiết bị, cùng nguồn và giờ đo. SEMS+ có bản đọc bổ sung cho cụm pin và logger. Gửi lệnh và xác minh thay đổi vật lý vẫn cần nghiệm thu theo chức năng. [Phạm vi và bằng chứng](vendor-feature-backlog-2026-10-05.md#equipment-electrical-and-physical-read-29-nov).

# Giám sát và đọc cấu hình · 29/11/2026

Tổng quan và danh mục Deye chia sẻ bản đọc biểu đồ cùng trạm và ngày. Danh mục có thể vẽ trực tiếp từ dữ liệu thu thập nền. Giám sát biến tần hiển thị SOC hãng và SOC pin thứ hai khi có. Tham số thiết bị dùng khoảng cách giữa các nhóm và tự thử đọc lại khi vừa hết ngân sách. SEMS+ giữ dữ liệu của từng pin con. SVE giữ số hợp lệ từ nguồn còn đọc được. Đã kiểm dữ liệu thật qua API của ba hãng và giao diện cô lập bằng VI/EN. Đọc trực tiếp cấu hình, thao tác vật lý và kiểm giao diện bằng trình duyệt Codex còn mở theo phạm vi ở backlog. [Kết quả và phần còn thiếu](vendor-feature-backlog-2026-10-05.md#biểu-đồ-khi-mở-trạm-và-nguồn-cấu-hình--29112026).

# So sánh nhà máy và UI chung · 29/11/2026

So sánh hiệu suất có hôm nay, tuần, tháng, năm và khoảng ngày. Có độ phủ và nguồn theo nhà máy, tự đọc phần lịch sử có quyền, giữ trạm thiếu ngày ra khỏi sản lượng riêng. Thời tiết là thẻ nổi từ khu Dòng năng lượng. Ô công suất thiết bị dùng số đo chuẩn hóa còn hiệu lực hoặc bản nhận native đúng thiết bị. Biểu đồ mở khi vào màn giám sát nếu adapter có đường đọc. Khả năng lịch sử Deye cấp thiết bị và thao tác phần cứng còn mở. [Bằng chứng và độ phủ](vendor-feature-backlog-2026-10-05.md#plant-calendar-ui-29-nov).

# Fleet Overview · Connection, alerts and intraday production

The shared plant table and cards expose scoped connection state, recorded
alerts, installed capacity and intraday trend. Entering the Overview starts
bounded reads for the visible plants, reusing qualified in-memory results.
The Deye trend uses watts, cross-checked against metered daily energy. The
station calendar endpoint supplies generation, load, grid import/export and
battery charge/discharge. The selected plant loads its daily profile and
period totals automatically under the account's read budget. SVE combines aligned
power samples from up to four discovered inverters with complete slot coverage.
The alert cell identifies current coverage or a bounded calendar window.
For SEMS+ HK, users choose the dates and see the count scope for up to two
bound inverters. Missing data and expired checks remain visible as such. Live DeyeCloud reference workflows and the SolarOne isolated
browser contracts have been checked. [Scope and gaps](vendor-feature-backlog-2026-10-05.md#fleet-overview-signals).

# SEC3000C local readings · 28 November 2026

Equipment Inspection can build a read plan and validate an Agent configuration
for an exact GoodWe SEC3000C. Monitoring presents its system-wide readings,
collector and observation time, and offers the matching profile when pending.
The same profile reads the three active-power setpoints and the control mode.
Equipment Documents opens the model-specific GoodWe specification, and the
reactive-power reading shows that its unit requires confirmation.
The wire-to-display flow has isolated tests, and the signed-in account was
used to verify the profile and offline plan. Physical collection and control
acceptance remain open. [Backlog](vendor-feature-backlog-2026-10-05.md#goodwe-sec3000c-local-v06).

# Alarm handoff and report controls · 28 November 2026

Vendor alarm history and the SVE current alarm view share the internal
follow-up form. Saving opens the exact incident. Dismissing the draft restores
the alarm view and keyboard focus. The alarm-day operation report preserves
device and date, and prompts for a valid day when vendor history is limited.
Station and inverter reports share one command bar that wraps on narrow
screens. Saved reports retain the visible page while retrying a failed read.
[Checkpoint](vendor-feature-backlog-2026-10-05.md#ui-workspace-08).

# Plant dashboard and shared lists · 28 November 2026

The plant Overview uses aligned monitoring and analysis columns. Compact
no-history status frees the full row for energy totals. The equipment
workspace groups actual linked equipment and keeps filters, results and
counts on one surface. Shared list rules also cover fleet equipment,
plant records, alerts, users, vendor accounts and report archives.
Signed-in visual acceptance remains open. [Checkpoint](vendor-feature-backlog-2026-10-05.md#ui-workspace-07).

# Surface depth and flow states · 28 November 2026

Top-level cards and menus use bounded edge highlights and distinct shadows.
The monitoring canvas, controls and nested groups stay flat. Flow nodes use
a local highlight for accepted moving readings and a neutral face for idle
readings. Missing and expired readings retain quiet borders. Both themes
share the same state and keyboard behavior. [Evidence](evidence/ui-sems-reference-2026-11-28.md#độ-sáng-ở-mép-và-chiều-sâu-của-bề-mặt).

# Shared surfaces and red accent · 28 November 2026

The plant title and tabs share one header surface. The energy diagram has a
continuous matte surface and readings use separators within their own surface.
Shared navigation, actions, raised surfaces, inputs and tabs use Light and
Dark theme tokens. The isolated contrast audit covers enabled controls at the
15 sidebar entry points in both themes. Signed-in visual acceptance remains
open. [Delivery and color measurements](vendor-feature-backlog-2026-10-05.md#ui-workspace-05).

# From Fleet to plant operations · 28 November 2026

Fleet owns search and the plant shortcuts. Plant Overview owns the energy
flow, current readings and daily history. Plant Equipment and global Devices
share the equipment detail and the vendor alarm reader. Reports owns report
periods and exports. Opening a report from a monitoring screen carries the
plant or inverter context into that workspace. The existing adapter contracts
still determine available measurements and history. Isolated acceptance
covers both themes and the fleet-to-plant workflow. Signed-in acceptance
against the active vendor accounts and physical control remain open.
Shared inputs and active filters use matte surfaces with measured text and
border contrast. The dark theme uses deeper red for primary actions and
neutral vendor labels. Energy distribution uses solid fills, and the energy
history table pins the date and right-aligns measurements.
[Delivery and limits](vendor-feature-backlog-2026-10-05.md#ui-workspace-04).

# Shared appearance and task layout · 28 November 2026

Light uses white and charcoal. Dark uses black, graphite and red.
The same shell and theme preference cover all 15 sidebar owners. Fleet
monitoring, plant and device filters, saved schedules, report launch and
export, maintenance selection and account diagnostics have structural
updates. Isolated UI checks include role, language, keyboard and viewport
coverage. Live browser acceptance for this revision remains open. The
controller, SVE aggregation and Deye discovery are separately tested.
Vendor contracts for missing telemetry and physical control acceptance
remain open. [Delivery and limits](implementation-status.md#giao-diện-sángtối-và-dữ-liệu-hãng--28112026).

# Plant history and device workbook revision · 27 November 2026

Station comparison shows retry controls next to the affected plant in the
coverage panel. A targeted retry retains the current calendar window when a
report is unavailable and leaves other plant results in place.

Report schedules open a route keyed to the schedule and closed period. Reloading
rechecks the owner and plants. The period view supports marking the loaded
period reviewed. Station comparison exports a workbook with a sheet per plant
with data, preserving date bounds and missing cells. Scheduled export checks the
current schedule revision. Live signed-in report acceptance remains open.

The history chart opens the inverter report with its scoped inverter, source
day and measurement group. Multi-inverter statistics test the common periods
against the selected equipment catalogues. A supported annual report displays
source-calendar months, fits the table to the viewport and exports all covered
months. Missing buckets prevent a period total. Live collection receipts and
browser visualization are separate verification steps.

Plant Overview and Data show one responsive history block with Power, Energy
and Heatmap tabs. The power view uses a station curve when available and the
authorized inverter catalogue where appropriate. Selection keeps the plant,
device, measurement group and day across both screens. The shared device chart
can display observed extrema and sample counts in monitoring and diagnostics.
The inverter report downloads an XLSX from the selected result, with one sheet
per inverter. The native SVE workbook still has its separate portal path.
Acceptance remains open for additional live models, vendor file contracts,
electrical allocation and physical control.

# Split-view layout revision · 20 November 2026

Plant directory, alarm history, vendor accounts and access management adapt to
their content width. Dashboard and diagnostics charts get the full content
width when adjacent controls would squeeze them. Report pages use a top
selector and the station day matrix pages within the sheet. The in-app pass
covered all 15 sidebar owners at 860 px with live SVE and GoodWe inventory.
This verifies that pass, with broader fixture coverage in the layout suites.

# Workspace and vendor reporting revision · 20 November 2026

The shared shell uses a common light and dark palette, keyboard search and a scoped plant bar. Fleet overview opens a sortable directory with a selectable card view, equipment count and vendor account. User administration paginates and guards asynchronous filters. Vendor accounts move unlinked vendors out of the active table. Data and connections groups destinations inside one keyboard-navigable tab list. Maintenance has in-place equipment search. Energy flow uses compact circuit views on wider screens.

The report centre tracks private weekly and monthly comparison schedules for two to four plants. Attention inbox lists due schedules. It opens the exact closed period and lets the owner record a review. Delivery and durable report runs remain open. Device operation reports accept SVE's native five-minute grid through the existing interface and preserve timestamps in per-inverter CSV files. The shared alarm detail can prepare an internal incident. Battery inspection updates inverter port readings on scoped collector events while preserving the filter and the chart for the current device. Remote settings, write verification and electrical commissioning remain open.

# Plant readings and operations workspace · 20 November 2026

Fleet and plant overviews display attributed inverter values when a single eligible device supplies them. Backup load has its own label alongside the load port. The inverter diagram expires displayed readings at their receipt deadlines. An authorized operator can open device history from the plant Overview or Data view and read the native chart on its calendar. Account diagnostics show fields in the latest collection. Maps keep their selected plant and applied filter context, System Diagram has a compact equipment grid, Schedules can focus a single day, and comparison shows production and daily data coverage for its current period.

# Equipment, alarms, reporting and command readiness · 20 November 2026

The Equipment inventory defaults to cards on narrow screens and shows plant context in both unscoped views. Table columns keep their widths by field when optional columns are hidden. Vendor alarms group query inputs, show plant and vendor, and support local text and acknowledgement filtering with the same rows exported. Failed reads offer a retry for the exact page. Revoked access clears results and removes the retry.

Station comparison lists the daily generation coverage and report state of each eligible plant. Inverter report results show site/vendor scope and the selected day or period. Control screens expose each prerequisite from the existing scoped API in one disclosure. The shared command engine and its acceptance gates continue to own control decisions.

# Shared workspace appearance and report setup · 20 November 2026

All 15 sidebar destinations use grouped navigation, a compact canvas heading and a shared Light/Dark preference. Logged-in users can switch appearance in the account dialog without resetting an active filter. Mobile keeps search and notifications in that dialog. Generic overflowing tables are keyboard-scrollable. Alert filters share a panel with the applied plant and vendor visible, and maintenance statuses reserve space for one-line Details links. The overview shows the plant directory before setup when a plant is present. The existing 26-screen responsibility mapping still covers the routes.

Station report comparison stores one private setup per account. A setup contains two to four distinct authorized plant IDs, a weekly or monthly interval, and a summary column preference. Restore rechecks every plant and waits for an explicit load before reading the latest available period. Final reports, scheduled dispatch and vendor artifacts have separate contracts.

# Plant overview and reported flow directions · 19 November 2026

Fleet overview summarizes each reporting plant in a compact card. Plant
workspace exposes Overview, Data, Equipment and vendor Alarms directly.
More opens scoped operations, internal alerts, reports, connections and
records. The alarm tab reuses the same bounded per-plant interface and
per-equipment scope checks as the main alarm workspace.

The SEMS+ HK response feeds optional source/target directions to the shared
flow component. Power flow and Perspective model use these directions when
provided. Plant diagram shows the signed measurement ports through the plant
boundary. Inverter diagram keeps its selected device and never reuses plant
totals. SVE can show the received device PV input, with no attributed arrows
until the corresponding direction/clock is qualified. Weather can expand to
show up to four available hourly temperatures from the existing forecast.
The System diagram retires a changed equipment identity and its old associations
on a mounted refresh. The operator can reload inventory from the inline action.
See [vendor observations](vendor-source-audit.md#sems-hk-live-directions-and-plant-controls--19-november-2026).

The station comparison also exports a single ZIP with per-plant CSVs using the
selected calendar range, summary choice, source scope and data on the table.
ZIP entries are local and do not create a saved report or scheduled delivery.
[ZIP APPNOTE](https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT).

# Live station comparison · 19 November 2026

After an initial comparison load, the same panel refreshes its selected plant
reports from the local collector. An invalidation for an unrelated plant leaves
the comparison untouched. The selected period, focused table and horizontal
position survive a data update. A site whose local report read is denied leaves
the table and CSV. The comparison keeps its common-date rule. The regression
uses two synthetic plant reports and a scoped access-denied response.

# Station exports and SVE native download handoff · 19 November 2026

Single-station CSV includes the selected plant name, vendor and plant ID.
Its dates match the visible matrix. The matrix only uses a vendor total whose
range matches the visible dates. Device selectors retain the complete serial
without repeating it when the displayed device name already ends with it.

The single SVE inverter statistical report links to its official portal. In
Codex the authorized portal downloaded a real month workbook on the HB-SVE
1P/6K Plus. Closed-day production agreed with SolarOne. The application link
does not contain plant, device or session identifiers. The server-to-server
file contract and other models remain unverified.

# Common dates for plant comparison · 19 November 2026

The existing station comparison picker, table and CSV use one comparison date
window. A vendor total needs matching start and end dates. A calculated total
needs a reading for each date. The last reporting day can still be partial.
The in-app browser confirmed both live GoodWe and SVE reports in the same
November 1–19 window. Vietnamese and English fixture coverage at 390 and
1,440 pixels also checks unequal reference dates, missing readings, explicit
zero and CSV parity. Independent linguistic review is pending.

# Station energy reports and plant identity · 18 November 2026

The station reports, overview and energy calendar use the report query's date.
The telemetry source clock continues to indicate measurement freshness. SVE
month-to-date totals sum complete daily buckets per metric and preserve reported
zero. Collection leaves unverified shared-meter load and grid values empty on
multi-inverter plants. A single-inverter station displays charge and discharge
when both corresponding battery ports are measured. The station matrix shows
per-metric calendar coverage.
Plant comparison keeps separate sections and CSV identifiers for same-name plants.
Fixture coverage includes a lagging source clock and an actual zero, a missing
day, a missing metric and two plants with the same vendor and name.
The signed-in Codex view updated without a report refresh and displayed all
six metrics through 18 November. The same four site and inverter metrics
matched the overview. Charge and discharge matched the inverter chart.
Browser tests use Vietnamese and English layouts at 390 and 1,440 pixels.
A shared integration regression keeps SmartESS device status unknown when
the vendor omits it. The map has independent measurement availability and
operating state. The station report dates use the browser region while labels
follow the selected UI language.
Independent linguistic review is pending.

# Current alarms and annual device energy · 18 November 2026

Device monitoring and report views use the shared year selector and calendar
month buckets. The chart follows a scoped collection event if it was opened
while the controller was restoring the device inventory. Missing values stay
empty, measured zero remains visible and CSV labels monthly buckets as months.
The device detail and vendor alarm panels use one view for the current device
read. Date filters and history results remain independent of that read.
Current alerts distinguish a reported row, an explicit empty list and a
transport or schema failure. Source time and receipt time are labelled separately.

# Shared vendor synchronization · 18 November 2026

The global plant selector and Plant Portfolio share the local fleet request
when a new plant appears. Devices, System Diagram and Map update within their
current scope. The equipment endpoint includes the authorized plant labels
needed by its inventory. Collector success and failure invalidate subscribed
screens by plant for both SVE and GoodWe. Local reads preserve search, focus
and the selected map camera during a routine reading update.

The initial shared-update verification passed 170 backend and 111 browser
cases. It covered discovery in an open portfolio, scoped events, revoked
access, focus retention, and the map in Vietnamese and English at 390/1440 px.
The later regression batch passed 418 backend and 123 browser cases. On the live Codex tab,
SVE updated without a manual reload. SEMS+ displayed its known authentication
rejection while SVE remained connected. The link/relink form reports the
same code with both Vietnamese and English strings. The later HK recovery
restored sign-in and read access. The live Codex check returned one plant,
ten equipment entries and 98 sample fields. The final change passed 1,112
backend and 27 browser cases. Independent linguistic review
and full visual acceptance remain open.

# SVE monitoring summary and channel review · 12 November 2026

Header energy units were corrected to Wh with explicit kWh conversion in the
per-device report. The shared device summary displays reviewed native PV input
and temperature while the receipt is current, keeping unknown AC output and
measurement clocks unknown. Hybrid MPPT `data` arrays and alternate `ACDCInfo`
arrays retain native paths. Named energy, BMS and frequency readings share
VI/EN resources and channel groups; technical codes are optional.
Monthly device charts carry calendar coverage bounds and preserve missing days.

192 backend and 52 distinct UI cases passed after correcting stale test actions.
VI/EN interaction/layout covers 390/1440 px; 380 catalog pairs passed structural
checks. Native-speaker review is outstanding. Live pre-change comparison found
the unit/MPPT/summary gaps; post-change live verification confirmed the current receipt, 81 grouped readings,
six MPPT V/A/W curves and 12 monthly buckets. The monitor updated after the
scheduled collector read while mounted. Long native identities and duplicated
refresh actions remain UX work; full mockup acceptance is open. Existing
26-screen inventory and unbuilt vendor features below remain applicable.

# Vendor account synchronization · 11 November 2026

The open Connections screen updates the account status, plant count and last
read time from the local controller. It preserves the focused account action.
The real SVE collector synchronized one plant and one inverter on two successive
cycles. The VI/EN browser regression tests cover the in-place update. Live
comparison of displayed SVE values and source times remains open.

# Alert and report review · 11 November 2026

| Screen | Implemented | Open |
|---|---|---|
| Internal alerts | Compact empty state, pinned identity in the scrollable list, and matching applied filters for counts, paging and CSV. | Vendor acknowledgement remains in vendor alarms. |
| Vendor alarm history | Occurrence and recovery filters for occurrence history. Event-date scope for transition logs. | Live SVE account comparison and current alerts. |
| Device charts and inverter reports | Advertised reporting periods, date-only energy buckets, explicit plant/vendor context and connection-scoped device selection. | Live SVE chart comparison and vendor reports outside the observed contracts. |
| Shared plant selector | Plant and vendor in the closed selector. Duplicate labels have a local ordinal. | Independent review of the complete mobile navigation flow. |

Verified 88 UI cases including Vietnamese and English at 390–1,440 px. The live
tab was opened before the fixes and was unavailable to browser automation after
restart. Independent translation review and full mockup acceptance remain open.

# GoodWe saved report retry and SVE research · 11 November 2026

Saved-report paging preserves the current results on transient failure. A retry
targets the requested page. Access failures clear the results and download links
check their active scope before navigation. Eight report UI cases passed across
VI/EN and 390/1440 px. Live SolarOne displayed the existing native report and XLSX
link. Native-speaker translation review remains open.

SVE Monitoring is researched across the available screens and documented in the
[screen inventory and integration plan](sve-monitoring-integration-plan-vi.md).
Native Remote Setting exists. The first SolarOne SVE read connector is implemented.
The connector still needs verification with an authorized account in SolarOne.
Additional reads, physical control and integration permissions remain in the vendor backlog.
GoodWe physical acceptance is deferred at the user's request. Shared sidebar,
stylesheet and current monitoring interfaces remain the implementation baseline.

# GW78 Directory, alarm and PV diagnosis · 11 November 2026

| Screen | Implemented | Open |
|---|---|---|
| Plant portfolio | Filter and badge for GoodWe HK operating status with independent expiry. Live browser checked Working and Offline filters. | Fault mapping and non-HK accounts. |
| Vendor alarm centre | Occurrence/recovery calendar control, acknowledgement filter and CSV for the visible records. Live recovery lookup and filtering verified. | Vendor acknowledgement action and additional guidance coverage. |
| PV diagnosis | Read configuration status beside the selected inverter. One live inverter displayed Not configured. | I–V results, module library and configuration workflow. |
| Service and equipment documentation | Shared plugin documentation links, platform filtering, localized link cards and retry. Both live entry points reached the native SEMS+ user manual. | Native news, notices and after-sales case workflows. |
| Station report saved files | Explicit paged native report list, exact single-plant filtering and vendor XLSX links. Downloaded one real 8,161-byte XLSX through SolarOne. | Report creation, scheduling, editing/deletion and multi-plant saved reports. |

Verification passed 511 relevant backend cases, 52 UI cases and 5 Node cases.
VI/EN interaction and layout were exercised at 390/1,440 px. Translation
quality has not received independent native-speaker review. Full mockup pixel
comparison and physical control acceptance remain open.

# GW77 Alarm drawer and event chart · 11 November 2026

| Screen | Implemented | Remaining |
|---|---|---|
| Vendor alarms | Responsive detail drawer, paired incident facts, active power chart with event marker and point inspector, separate cause and follow-up cards. Acknowledgement status comes from SEMS+. | Acknowledge at vendor, more alarm-code guidance, other regions and independent translation review. |

# GW76 Control and command journal · 11 November 2026

| Screen | Implemented | Remaining |
|---|---|---|
| Control | Visible sending status, compact device and shortcut panel, two-column mobile task grid, and direct view of the enabled reported mode after a read. Reviewed with live GoodWe data in Codex. | Production command result, device acquisition and bounded recovery for the current GoodWe connection. |
| Command journal | Three evidence stages for the trial and a separate state while awaiting restoration. Verified with isolated fixtures. | Live trial evidence and automatic restoration. |

# GW75 Reports, alarms and directory scope · 11 November 2026

| Screen | Added | Remaining |
|---|---|---|
| Inverter report | Minute interval picker, bounded device selection, sticky time matrix and CSV. Shared read contract and scoped HK adapter. | Live history coverage by interval and other regions. |
| Inverter statistics | Day/week/month across up to four inverters, explicit gaps and totals only when daily coverage is complete. | More models, periods and native batch export. |
| Station reports | Compare received weekly/monthly data across up to four plants. Daily values, qualified totals and observed averages. | Scheduled delivery, native batch jobs and sourced income. |
| Vendor alarms | Plant and inverter-group scope, merged visible pages with per-device coverage and retry. | Vendor cause, guidance and acknowledgement. |
| Plants and devices | Status facets with scoped counts and retained column preferences. | Verified vendor plant operational states and vendor management actions. |

# GW74 Multiple inverter reports and visible columns · 10 November 2026

The inverter operation report groups devices over shared source timestamps
and provides time range jumps and CSV. Plant and device tables let users
choose visible columns and preserve access to identity and actions.
The [vendor backlog](vendor-feature-backlog-2026-10-05.md#resume-checkpoint)
tracks native report intervals and the remaining functional gaps.

# GW73 SEMS+ coverage and new workspaces · 10 November 2026

Five new destinations reuse existing scoped readers: PV/MPPT, individual battery
inspection, warranty and maintenance access, report launcher, and full-width
vendor alarm history. [Live coverage and remaining gaps](evidence/sems-ui-coverage-2026-11-10.md).

# GW72 Dedicated station and inverter reports · 10 November 2026

Reports now opens the station sheet. Both sheets use a scoped selector, a
statistics/operation switch and the shared horizontally scrolling metric
matrix. Station totals come from vendor buckets or complete received days;
the table and CSV preserve absent values. The inverter operation sheet uses
the validated chart interface and displays its observed sample spacing.
Verified in Codex with the authorized GoodWe account. SEMS+ 1-minute rows
were observed separately. Interval selection through SolarOne, multi-device
time alignment and full native report parity remain open.

# GW70 SEMS+ monitoring layout · 10 November 2026

| Reference | SolarOne | Open |
|---|---|---|
| Plant and equipment directories | Native horizontal scroll with pinned identity and actions when space permits. Plant power and today's generation come from fresh vendor receipts. | Native column configuration, status-filter parity and live visual acceptance. |
| Alarm center | Equipment and plant context, quick ranges, paging and adjacent detail at wide widths. | Native reason, guidance, event trace and acknowledgement. |
| Station and inverter report | Station statistics/activity picker, raw source-timestamp table and CSV over existing validated charts. Device groups keep distinct series and units. | Official 1/5/10/30/60-minute selection, native report delivery and full field coverage. |
| Comparison | Sticky metric labels in the scoped result matrix. | Historical shared-time comparison. |
| Energy flow | Signed branch animation, idle lines suppressed in compass and perspective, unknown clocks stay unanimated. | Verified pairwise real-time source/destination allocation. |
| IV and battery consistency | Existing maintenance/data ownership is unchanged. | Verified vendor diagnosis, module configuration and consistency workflows. |

# GW69 Work modes and vendor alarms · 10 November 2026

The Control drawer now uses a wider card layout, visible mode status and
responsive work-group rows. Successive reads in the same panel show reported
changes with before and after receipt times. Vendor alarms can open the
selected record with status, severity, equipment, plant and vendor times.
Vendor cause, guidance and acknowledgement are still outside the read
contract. Live change and restoration remain open.

# GW67 GoodWe equipment identity and configuration · 10 November 2026

Shared equipment selectors prefer the validated SEMS+ inventory alias when an
operator name or a verified information-view alias is unavailable. The shared
configuration inspector shows identity on battery ports whose adapter directs
settings reads through their parent. The inverter still offers the battery
read. Native Refresh was verified to call the vendor cache endpoint. The
SolarOne requested read returned settings without a device acquisition time.
Physical writes and restoration remain open. [GW67 live evidence](evidence/goodwe-gw67-control-path-2026-11-10.md)

# GW63 battery settings scope · 10 November 2026

The existing ambiguous state now also covers one address/function pair shared
by multiple returned battery catalogues. The backend tests cover requested and
cached reads. Ten isolated browser cases passed with the existing Vietnamese
and English interface and mobile/desktop layouts. Native GW63 display and
independent translation quality review are outstanding.

# GW62 live battery configuration · 10 November 2026

The existing configuration view displayed both groups and eight reported
values after the adapter isolated duplicate setting keys. Both upper SOC rows
show an unknown value. The verification covers the existing Control path and
10 isolated UI tests. Native UI was checked in Vietnamese. The existing
Vietnamese and English strings cover the returned states. Translation review
and physical command acceptance remain open.
[GW62 evidence](evidence/goodwe-gw62-live-read-2026-11-10.md)

# GW61 /29Oct — shared trial evidence, physical outcome still open

[Scoped implementation/evidence](evidence/goodwe-gw61-integration-2026-10-28.md).
The existing Journal now distinguishes correlated cloud confirmation from direct
protocol confirmation, and requires independent readback plus explicit restoration
before showing a restored trial. Same26reference groups/15sidebar owners and
single global stylesheet; no new simulated operational screen or capture replaces
native QA. Journal16 and settings10 isolated UI tests passed in separate scopes.
Native target checking exposed and corrected a wrong interpretation of SEMS+'s
route names; final actual read and physical acceptance are not claimed. Software
counts below are inventory, not vendor completeness or deployment readiness.

# GW60 /28Oct — shared native metadata, callback and alarm pages

[Integration and scoped verification](evidence/semsplus-gw60-integration-2026-10-28.md)
records the336-action/14-group audit, explicit warranty and current device/component
metadata, catalogue descriptors, historical callback diagnostics and the optional
selected-device alarm reader. Existing Incidents and device tabs reuse that reader
and global stylesheet; same26reference groups/15sidebar owners. Main1015affectedBE
and40alarm/callbackUI passed; earlier119UI scope had one incorrect new test label,
corrected in the affected rerun. Scopes overlap; no full/pixel/vendor acceptance.

Supported IAB resumed. Actual SolarOne warranty, qualified firmware label and15
historical callback records were compared with native SEMS+; four selected-device
alarms exposed a raw resource key, repaired before final recapture. New actual
images are separate from the frozen185-image ZIP. They do not silently replace
old images or prove every conditional view. Focused inventory refresh passed isolated/browser checks and actual97s focus/query-retained observation. Final151integratedUI/162.03s passed;321wheel/823sdist/317source/private0 checked. Zero real commands/trials; production acquisition/result
and whole vendor parity stay open. The matrix below retains unbuilt scope and
completion criteria; LOC and test counts are not a parity percentage.

# GW59 current continuation — 28/10/2026

[Native SOC/UI and collection repair](evidence/goodwe-soc-observations-2026-10-27.md).
Shared DTO/adapter/FE display the additional SOC limits without serial-specific
branches or write promotion. Actual nested QA found Collection500 at SEMS+60s;
the common policy DTO now follows the adapter/platform floor and preserves
revision, minimum and scheduling guards.49affectedBE/7UI passed;46control/settings/
maintenanceUI and42native/report/refreshUI passed in overlapping affected scopes,
not a new full suite. Maintenance distinguishes missing data from alerts; Control
serials and card heights are compact; native monitor parameters start collapsed
with working focus/filter/live update. Same26reference groups/15sidebar owners,
no new stylesheet. Actual IAB captures now include main/nested/dialog states;
the final manifest lists coverage and omissions. No physical command/trial or
whole-vendor/pixel acceptance is claimed. Optional LAN/HA guide is informational,
while the current work remains SEMS+.

# Current continuation — 27/10/2026

GW-58 in progress: [First control trial and application evidence](evidence/first-control-trial-2026-10-27.md).
A separate internal commissioning purpose now uses the shared command engine,
explicit baseline/forward/restoration and exact small-delta readback without
promoting ordinary acceptance. Journal shows three compact proof stages only
for an actual trial, with a scoped sanitized JSON download. Indexed audit reads
avoid scanning unrelated history. 784affectedBE/3warnings46.88s and54relatedUI91.57s passed;
Ruff91JS/build315wheel800sdist311source/privacy verified. LoadedoneREADONLY13524;
0realcommands/trials/history. Exact receipts are recorded in the checkpoint; no production GoodWe acquisition/result/compiler or physical command
is implied. Same26reference groups/15sidebar owners; no new sidebar or stylesheet.
Actual Codex IAB readings succeeded, were intermittently tool-blocked, and have
resumed; native immediate-charge cache and requested values0 are not proven
current settings. Model/firmware re-observed on the actual vendor info panel.
GW58 follow-through: internal administrative cancellation now releases only a
proven-unclaimed trial after expiry/restart; claimed/unknown outcomes remain
reserved. Preview errors give concise Journal guidance without raw codes or an
invitation to resend.440affectedBE/2warnings16.90s and26relatedUI59.19s passed;
the scopes overlap earlier receipts. Final IAB attempts again hit the local
tool gate before content, so no new native screenshot or physical result is claimed.

GW-57: [Control, local plant sharing and protocol repair](evidence/control-sharing-protocol-2026-10-27.md).
Shared function-group grid/right settings drawer and compact identity replace
long control pickers; existing schema/preview/confirmation and strict scope gates
remain. A compact multivendor portfolio and local user/organization sharing UI
sit over real audited VIEW/CONTROL/expiry/revoke/member backend, not an upstream
vendor ACL imitation.81 local mutator routes/background owners are separately
protected; customer labels do not become ownership.158 consolidated UI passed
before final minor icon/style, then41final affected and11mobile filter UI passed.
Full4034BE/11historical upstreamxfail/18warnings passed before repair follow-through;
final287affectedBE passed/noXF. Scopes overlap. Production-bound GoodWe local
framing/cancellation repair, Ruff91JS/diff/2registry,313wheel793sdist/309source
bytes/privatepath0 checked. Reloaded oneREADONLY84003 with actual5/10rotating
collection and0commands/durable history/local sharing grants. Same26 reference groups/15sidebar owners;
whole/pixel/nested or physical-control acceptance is not claimed. Actual native
IAB briefly showed new Control and authenticatedSEMS; final recapture is blocked
again by the tool, not shown as a vendor permission denial. No new fixture ZIP
substitutes for native screenshots. Local sharing currently global-admin managed;
owner delegation/invitations/upstream vendor sharing remain open.

GW-56: [Shared acquired-configuration evidence and compact Journal](evidence/configuration-acquisition-2026-10-27.md).
Optional reviewed acquisition policy and complete field transactions now flow
through guarded reads, preview/pre-send/readback/reconciliation and ownership.
Device clocks stay distinct from process-local transaction generations; proof
cannot be restored from JSON/copied values or reused across bindings. Final
readback audit identifies the observation kind. No production GoodWe acquisition
producer, result/compiler acceptance or hardware write is enabled. Journal tabs,
empty list width and activity/verification hierarchy are compact; unknown audit
linkage and unknown command outcomes stay explicit. Full3961BE/18warnings passed
before final audit additions, followed by341affectedBE/2warnings. Initial affected
UI75pass/7test failures, then21affectedUI passed after locale/relative-locator and
changed-empty-state expectations were corrected; scopes overlap. Same26reference
groups/15sidebar owners. IAB still blocked at opening; no new native UI/physical
acceptance or fixture screenshot archive is claimed. GW55actual archive frozen.

GW-55: [Actual-account reads, realtime and UI follow-through](evidence/goodwe-native-acceptance-2026-10-26.md).
Fifteen primary sidebar views and actual device/SEMS+ details captured, including
operation/MPPT and a focused live monitor before/after.25JPEG in a verified
28-member native review ZIP+MD/gallery/manifest; no fixture images and no claim
that all nested screens were captured. Shared15s fallback preserves focus and
periods; related-battery count/chevron spacing and Maintenance catalogue names,
family filters/order/copy corrected. Shared Google/OSM waiting/slow explicit retry
and expanded-view helper corrected27Oct.46mountedUI/6maintenanceUI/65BE and
23map/expansionUI passed in scoped runs; Ruff90JS/source/build/privacy checked.
Actual collection remains5/10rotating,0durable history/commands,VENDOR_ON_DEMAND.
IAB worked then failed again: final Maintenance/map native render, allnested,
pixel/role/theme and physical-control acceptance still open. Same26reference
groups/15sidebar owners; no new per-serial logic, backend write grant or style owner.

GW-54: [Collector fairness and mounted battery updates](evidence/collector-rotation-related-live-2026-10-26.md).
Repeated preferred reads no longer starve displaced devices; duplicate replies
are rejected atomically. Related battery rows receive their own updated values
while a disclosure/link stays active, including additions/removals and invalid
relationship clearing. Shared interfaces/components only; no new sidebar/style
owner or device-specific branch.150 scoped BE/58 scoped UI and3 overlapping
arrival/update UI passed, Ruff90JS/diff/build/source/privacy checked. Actual
GoodWe collection succeeded twice after one read-only reload with unchanged
VENDOR_ON_DEMAND/zero durable history and commands. The user requires actual
account screenshots; no new fixture archive is substituted. IAB tool still
reports disabled after user enablement and clean reconnection; native UI and
physical-control acceptance remain open. Same26 reference groups/15sidebar owners.

GW-53: [Actual control boundary, compact operations and battery port context](evidence/control-readiness-battery-context-2026-10-26.md).
Shared per-function acceptance and read-only single/bulk/API gates; EMS/Journal
copy hierarchy; mobile heading actions; qualified battery parent/port labels and
small-power precision across existing DTOs/catalogues. Inventory cards no longer
squeeze serial/power or fill gaps with unavailable temperature/health fields.
213controlBE/116rolloutBE/127relationshipBE/52indexedBE/114finalBE and36controlUI/
45batteryUI/48formatUI/40powerUI/39cardUI passed in overlapping scoped runs;
final strict101control/schema/overview/detailUI passed; failed/intermediate receipts remain in evidence.22currentfixtureimages/11states
in a separate ZIP+MD/gallery; GW52full catalogue remains frozen. Native names,
ports/rawvalues and read-only state verified, final card recapture tool-blocked.
Same26 reference groups/15sidebar owners; actual GoodWe configuration/order
result/compiler/hardware acceptance remain unfinished, not missing permissions.

GW-52: [Shared workspace format and current capture catalogue](evidence/ui-format-system-2026-10-26.md).
One shared visual system now applies across both tab owners and all15sidebar
owners: neutral tiers, readable headers/fields, consistent right disclosure
chevrons and concise page descriptions. Comparison follows the latest three-step
reference; Reports/Schedules/Overview reduce always-visible technical copy and
vacant columns; Device inventory and weekly cell density corrected. A real
comparison-kind loading race is fixed through the existing catalogue owner.
Full UI758pass/8fail is retained; all eight findings have affected corrections,
108pass/2transitionfail then38formatpass,122forms/detailpass,117shared BEpass,
30comparison/formatpass and final2delayed/resize/clockpass (overlapping scopes).
The refreshed fixture archive has346states/874images/85routes/182scrollparts,
covering every prior336state plus10.16native account viewport images are separate
and predate final edits; CUA became disabled again. No new sidebar/style owner,
backend capability, physical write or pixel/whole-GoodWe acceptance. Same26-screen
reference inventory and estimate→existing→unbuilt→acceptance table below.

GW-51: [Mounted realtime data and shared command review](evidence/goodwe-realtime-mounted-ui-2026-10-26.md).
Scoped source invalidations now update mounted flow/energy/device/native values
without losing filters or waiting for a whole-page render. Optional shared chart
cadence supports current day/week/month updates after explicit load, policy-aware
pacing, current-period 60-second cache, preserved selection and old-response
fences. No per-serial UI or new sidebar/style owner. Shared preview/rollout
captions, expiry and context fences plus atomic malformed-wave rejection are
implemented. 126 scoped BE and 152 authority/privacy BE passed; consolidated
164 UI and overlapping18 chart/recoveryUI passed; follow-through60 socket/shell/reviewUI,41 stream/policyBE and42 station/systemUI passed. Mobile rollout targets now use compact cards/reason disclosure; optional event-driven plant power/SOC updates and connection generation/cursor fences are verified. Added8fixture images/MD/gallery in a separate supplement; the336-state archive stays unchanged. Same26 reference
screen groups and15 sidebar owners, with the prior336-state capture baseline
kept frozen. Source-clock/receipt distinction, zero durable history and existing
control gates remain. Native/pixel/subsecond vendor/physical acceptance is open.

GW-50: [UI catalogue and shared dialog/preview fixes](evidence/ui-review-catalog-2026-10-25.md).
336 isolated UI states/850 images cover15 sidebar owners plus nested tabs,
detail/forms/wizards/chart modes and role/error states, with178 dialog scroll
parts, offline gallery, per-screen Markdown critique and validated ZIP outside
Git. This expands the review inventory beyond26reference groups; it does not
replace the26-screen acceptance matrix or establish native/pixel/hardware parity.
Shared type captions/opaque-chart reason repaired; actual API-key receipt race
fixed. Continued after the first archive with shared schema/preview captions,
exact-key units and closed original field names.31relatedUI,10receipt/forms,
75schema/control/receiptUI and2finalunitUI passed as separate overlapping scopes.
Native browser policy still blocks customer screenshots; all850are fixture data.
No physical command, vendor probe, new retention or production backend change.

GW-49: [TOU candidate compiler, explicit forms, status dial and DONGLE links](evidence/goodwe-tou-control-forms-status-2026-10-25.md).
Common command forms now start blank, preserve restored zero/false/empty values,
use readable captions and numbered compact bounded rows. Numeric JSON-schema
multiples and legacy relative steps stay distinct. A reusable exact V3 TOU-switch
compiler joins the existing definition-pinned interface; no production definition
or fresh-result acceptance is installed. Status rings separate reported duration,
elapsed missing time and future time, with keyboard/clock inspection and safe
calendar handling. Explicit DONGLE subordinate trees reuse atomic discovery and
the same scoped hierarchy; no logger relationship or electrical power is inferred.
FullBE3887passed; fullUI654pass/11fail retained with57affected corrections.
Own-battery comparison85BE and subsequent shared123UI passed. Family-aware
comparison shortcuts, own battery inventory/diagram values and nested friendly
captions use common owners. Inventory actions are compact in card/table layouts;
model inspection retains exact target context. Final37inventoryUI/70.27s plus build/source-byte/privacy checks passed; visual
proof and all intermediate failures remain in the GW49 receipt. Runtime31192/8765/READONLY/HTTP200, no commands or
durable vendor history. Same26screens and
15sidebar owners. Native account/control/pixel acceptance remains open while the
browser tool is disabled; fixture screenshots are not live-account evidence.

GW-48: [configured modes, structural hierarchy and comparison exports](evidence/goodwe-mode-hierarchy-exports-2026-10-25.md).
Optional common mode-settings interface/read/display now separates configured
Backup/TOU/demand slots from actual current mode, with exact V3 units/calendar/
target gates, unknown instead of default values, no writes or persistence. System
diagram gains a qualified reported-equipment forest, separate from declared
electrical edges, with unlinked logger/meter kept visible. After user feedback,
tree cards use shared equipment illustrations, single-line names/full inspector,
secondary SN/port chips, responsive sibling columns and right chevrons. Source
details are closed below the tree; light muted and dark summary contrast repaired.
Comparison result
CSV/Excel exports reuse exact scoped local-query/authorization/provenance and
shared safe serializers. Same26-screen/15-sidebar owners. 404scopedBE plus261guard
BE (separate/overlapping), final100UI/165.26s after visual fixes, lint/build/archive
source-byte/privacy and isolated visual checks passed; runtime92600/HTTP200. Live new account
QA unavailable because local browser use is disabled; no full native/pixel claim.

GW-47: [operating mode and native tasks](evidence/goodwe-operating-mode-tasks-2026-10-25.md).
Optional shared named-current-mode reader/report and explicit UI strip now show a
recognized reported mode separately from editable settings, with own expiry,
unknown rather than default self-use, scoped request and no persistence/control
promotion. Advanced Config uses grouped tasks and closed requirements, preserving
its original command gate/form. Selected-card theme contrast repaired. Scoped
BE/UI and one actual mode read verified; full compound write/readback and reference
acceptance remain open. Same26-screen/15-sidebar owners.

GW-46: [explicit related equipment and own battery readings](evidence/goodwe-related-equipment-2026-10-25.md).
Common optional relationship DTO and atomic discovery preserve existing/nested
children and qualify current primary site/account/binding/credential contexts.
Inverter → bank → port monitoring is now explicit: direct port disclosure, bank
caption, secondary serial, independent SOC/reported power and expiry, shared
child workspace from both dialog and Journal. Battery detail has battery metrics;
known operating labels are localized and technical codes optional. Light/dark
contrast and keyboard/narrow checks passed; actual two-inverter trees/navigation
were checked. G03 monitoring association portion is implemented; G04 logger/
electrical topology, native compound controls and full reference acceptance remain
open. No direction/state, aggregate allocation, electrical/control authority or
source acquisition time is inferred. Same26-screen/15-sidebar owners.

GW-45: [reported tariff/SOC/power panels](evidence/goodwe-tariff-panels-2026-10-25.md).
One vendor-neutral TariffReport/StationTariffReader composes the existing station
owner and guarded transport. Explicit Administrator read, site/session/binding/
credential fences, RAM-only8day/5minute cache and exact independent price/unit/
clock semantics; no billing/history mirror or hardware write. The chart has
tariff+SOC above signed power/phase, shared cursor/table, independent expiry,
theme tokens and readable expanded geometry. Main checked actual VND/kWh curves
and same-instant power/SOC in one authorized read. G01 monitoring panels are
implemented; tariff configuration/tax/billing are separate unfinished scope.
Receipt expiry and a second explicit read were also checked. Overview readiness
counts are compact facts; general status/connection explanations are closed,
while action restrictions remain beside controls. No online/control state is
invented to improve appearance.
The 26-screen/15-sidebar owners remain unchanged. Verification details and prior
fixture failures/corrections are in the receipt; whole-reference parity remains open.

GW-44: [native function audit and shared comparison](evidence/sems-function-comparison-2026-10-25.md).
All six SEMS+ root menus/three Analysis entries inspected at the visible authorized
account level; no physical action or subscription submitted. Main revalidated/viewed
77 known reference originals (35 repository +42 supplied October files); sidecar99
remains provisional. Reports now owns a shared plant/equipment selection → grouped
metric basket → result matrix, reached by plant/device shortcuts. Bounded DTOs,
per-cell units/clocks/expiry, Viewer scope and current context fences apply; no new
vendor request or local history mirror. Shared labels, type groups and natural order
keep SN secondary; the generated label remains presentation, not reported identity.
Historical time-cursor/Total/Average/trends, tariff configuration, qualified battery relations,
full compound forms/result/fresh readback and whole-reference acceptance remain open.
Current verification and runtime details are in the linked receipt; GW43 below is
historical, not a replacement final full-suite receipt.

GW-43: [equipment detail and alarm hierarchy](evidence/goodwe-detail-alarm-hierarchy-2026-10-24.md).
Device owners now use a physical kW dial, original type SVG, compact heading/
cadence/navigation and allowlisted right metadata preserving the monitoring
period. Main/detail control share one guarded task card. Alarm table/summary/CSV
share equipment-state/date/search scope; explicit details open in the same right
panel, with source/analytics/SLA closed. Physical recovery stays independent of
workflow acknowledgement. No new sidebar, stylesheet, write profile or model
photograph claim. Same26-screen/15-sidebar owners; current row25/26 and the
separate estimate → existing → unbuilt → completion-criteria delta are updated.
FullBE3556pass/2fixturefail; final214affectedBE/56.62s passed after JSON fixture
correction. Full504UI executed as two disjoint252case JUnit groups:501pass/3fail;
final62affectedUI/97.19s passed after metadata-only serial CSS scope and obsolete
parameter-owner assertion corrections. All3 failed nodes are in the final62.
Earlier47/19UI overlap, not additive; no all-green replacement full run claimed.
Ruff/84JS/registry/diff/inventory/finalbuild/privacy passed. Native15sidebar main
views rendered; metadata/dial/Month persistence/locked control were checked.
Whole-reference parity, vendor alarm completeness and physical control remain
open; neither generic illustration nor source inspection establishes acceptance.

GW-42: [shared control and operational hierarchy](evidence/goodwe-control-integration-2026-10-24.md).
User's seven additional24October SEMS+ screenshots guide card/action/metadata
hierarchy; they do not prove full pixel parity. Settings now use a compact
toolbar, tinted group headings, clear value hierarchy and closed technical
coverage/range/readback details. Vendor clocks are labelled facts; general
policy lives in shared Help, including mobile account-menu access. Native
parameter groups share one record action and omit unrelated inventory KPIs.
The control owner adds4function-selection tiles using the existing preview form,
not operational-mode toggles or a second dispatch path. Displaying cached
qualified model/name does not initiate another vendor read or refresh its clock.
Fleet, inventory, control and topology naming use the same optional observation;
operator names and exact command targets are preserved. Shared UI uses app.css,
no new sidebar/route/stylesheet. The26-screen/15-sidebar ownership inventory and
estimate → existing → unbuilt → acceptance table remain unchanged. Whole-vendor
physical control and whole-reference visual acceptance remain incomplete.
Full3494BE and post-fleet186BE passed; final100UI and later17/13/23/12UI passed with
overlap, not additive. Do not label100 as a new full-UI suite. Syntax checking
covers81JS assets; inventory counts80first-party JS, excluding bundled library.
The final12 check includes4.5:1 table-header contrast in both themes, following
an actual dark-mode visual finding. Final build/privacy/source-asset checks pass.

GW-41 software batch verified: [failure diagnosis and refinement](evidence/goodwe-failure-diagnostics-2026-10-24.md).
The earlier history rejection is resolved: actual P0214 means Missing Parameter;
the request builder omitted the official caller's vendor timespan. Corrected
scoped requests returned15/129 and15/163 for two discovered inverters through
the same optional interface. Display-only translations use shared i18n; original
keys remain collapsed, no control/unit inference. Typed safe diagnostics do not
retain native bodies/headers/identity or infer permissions from unknown codes.
Existing topology/map owners now patch scoped readings without replacing active
filters, selection, disclosures or provider iframe/camera. Existing energy blocks
have separate nonoverlapping number/ring tracks, theme-aware per-side backgrounds,
readable labels and aligned history controls; period boundary buttons stay disabled.
Synthetic390px light consumption and dark history previews inspected.
Full3336BE/567.24s after timespan passed; final263BE checks the last history-only
P0214 scope change. Final35affectedUI passed; replacement fullUI12401 completed
471passed/981.67s with durable JUnit work/qa-gw41-ui-final.xml. Interrupted27163
remains unknown, never counted as passed. Receipts overlap, not additive. Ruff/80JS,
final wheel/sdist and package privacy audit passed; inventory regenerated.
Native both inverter reported models survive page reload, and configured OSM
street tiles/marker plus topology grouping/inspector were inspected. Actual
topology updates retained selected equipment, search value and focus. All15
sidebar main views loaded without role=alert errors; this does not accept every
nested workflow. These
checks are not whole-GoodWe, physical wiring, Google tiles or whole-reference
acceptance; unreported models remain missing.
Same26-screen/15-sidebar ownership and estimate → existing → unbuilt → acceptance
table. No additional sidebar, stylesheet, retention or hardware-write authority.

GW-40: topology now shares equipment names/order/exact targets, and
normalized power/SOC receive measurement-derived display expiry. OSM map help
matches the online provider. A closed vendor-history reader is connected
to the existing Journal through an optional shared read interface; not another
sidebar or source of engine commands. Mobile history uses labelled cells in one
semantic table; long topology names clamp on cards without losing their full
accessible/inspector identity. Scoped467BE/77.98s and full405UI/728.86s passed;
post-polish affected62UI/101.47s passed (overlapping runs, not additive).
Ruff/80JS/registry/diff/wheel+sdist passed and inventory regenerated.
Actual history read was rejected by GoodWe, not accepted as a vendor page or
command result. No whole-reference or hardware acceptance. Same26-screen/
15-sidebar ownership and estimate → existing → unbuilt → acceptance table.
[Evidence and remaining gates](evidence/goodwe-operation-history-2026-10-23.md).

GW-39: [integrated continuation](evidence/goodwe-continuation-2026-10-23.md).
Report export adds an explicit shared StationReport source (no canonical/billing
fallback), CSV/Excel/HTML, immediate Recent downloads and empty-RAM recovery.
Journal serial/redacted-notes search and truthful outcomes share list/export
scope. Global topbar reflows at intermediate widths. Planning-form conflicts
use machine error code, not masked human copy. Same26-screen/15-sidebar ownership
and estimate → existing → unbuilt → acceptance table. Full3161BE passed; initial
UI360/373 then focused repairs passed, final full376/632.63s passed. Live15-entry render
sweep and3 vendor export formats succeeded with0durable history/reports/commands.
Not whole-GoodWe control, physical topology, Google tile or whole-reference
visual acceptance; no new route/sidebar/stylesheet.

CTL-38: [dispatch outcome distinction](evidence/dispatch-boundary-2026-10-23.md).
Existing journal drawer/list/timeline now distinguish a proven unsent/cancelled
attempt from unknown delivery, with concise VI/EN copy and cancel/timeout filters.
Journal selectors/table/drawer reuse equipmentCatalog for stable role/name/serial
labels; exact IDs and historical fallbacks remain, Clear retains global scope.
No new sidebar/route/styles or enabled GoodWe action. Full3090BE passed;
final17UI/52.98s passed including global-scope/Clear assertions; earlier control
layout14 also passed (31 unique scoped UI total, not full browser acceptance).
Same26-screen/15-sidebar ownership and estimate
→ existing → unbuilt → acceptance table. ProductionGoodWecontrol/pixel acceptance
remain incomplete; storage policy DATA-37 unchanged.

DATA-37: [vendor-on-demand and scoped cleanup](evidence/vendor-on-demand-2026-10-23.md).
Existing storage/analytics/history/report owners explain disabled local recording,
temporary vendor days and expiring report copies. No new route/sidebar/style.
Shared bounded RAM replaces collected-data mirroring; explicit offline purge and
VACUUM reclaimed502 MiB while preserving authentication/configuration/audit.
Actual vendor charts returned after restart with zero archived observations.
Final3072 BE/38 scoped UI, lint/JS/build passed; synthetic390 VI/light and EN/dark
previews inspected. Live temporary21 October day, separate Latest23 October,
no refetch on view switch,0 local archive and policy UI observed. Do not infer
whole-GoodWe or pixel acceptance. Same26-screen/15-sidebar ownership and estimate → existing
→ unbuilt → acceptance table; historical-only analyses truthfully unavailable.

GW-36: [explicit station-day history](evidence/station-history-fetch-2026-10-23.md).
Existing chart owner gains one collapsed date/button for explicit one-day vendor
reads, retaining mode/date/open/focus over remounts and clear unsaved storage
state. No automatic POST or extra route/sidebar/stylesheet. Overview quick
actions, equipment table and plant-device search reuse the shared catalogue;
reported model stays labelled and no identifier/control target changes.
Final3038 full BE/64 unique scoped UI pass; Ruff/JS/build/registry/diff pass.
One real HK day returned, not stored because of ArchiveBackpressure; Latest
remains separate. Synthetic VI/EN/light/dark390px previews reviewed. The same
26-screen/15-sidebar responsibility and estimate → existing → unbuilt → acceptance
table remain: no full GoodWe, long-range backfill, storage or pixel acceptance.

GW-35 / REUSE-23: [source adoption + UI corrections](evidence/before-project-adoption-2026-10-23.md).
Shared device naming separates friendly ordinal/serial; lower diagnostics are
closed by default and navigation opens them, retaining refresh state. Consumption
donuts reserve central space and allocate rounded shares within each separate
denominator. No new route, sidebar or stylesheet. Existing EMS owner gains one
unchecked optional current-load feedback input; pure EMHASS kernel stays advisory.
Predbat source-ledger integration is backend diagnostics, not an additional UI
panel or permission to control devices. Valid model receipts now survive routine
rediscovery without refreshing their observation time or reviving invalid data.
Final **2882 full BE /125 unique scoped UI** passed; Ruff/JS/build/registry/diff
passed. Live one-inverter retention across restart/collection, inventory/detail
and default-closed diagnostics observed; synthetic light390/dark1440 consumption
previews reviewed. 26-screen/15-sidebar owners and estimate → existing → unbuilt
→ acceptance table remain unchanged. Full GoodWe command/result/fresh readback,
canonical history, additional inverter power mappings and whole-reference pixel
parity are still unaccepted. Source size is not a completion percentage.

CTL-34: [configuration read contract](evidence/configuration-read-contract-2026-10-19.md).
Shared execution/reconciliation preserve dynamic read mode without runtime
TypeError fallback. Existing i18n exposes concise VI/EN errors, no extra UI panel
or per-serial code. 292 scoped BE pass; recovered full2780 BE and26 UI pass. No new live
acceptance, sidebar ownership change or change to the estimate → existing →
unbuilt → acceptance table. GoodWe control and pixel parity remain incomplete.

CTL-33: [reported identity](evidence/reported-device-identity-2026-10-19.md).
Control and Device detail reuse one compact vendor-model line and collapsed
firmware disclosure, backed by a context-fenced last-read observation. No extra
sidebar, per-serial logic, automatic vendor poll or profile promotion. Two live
inverter reads, reload retention and detail projection observed. Inventory
table/cards/search reuse labelled reported model without changing accepted
identity. 194 affected and 153 adjacent/final BE pass with overlap; final
metadata38 and UI24 pass. Inventory live check blocked by browser setting;
no full-suite or live inventory acceptance claim. Build receipt in checkpoint.
26-screen/15-sidebar ownership and estimate → existing → unbuilt → acceptance
table unchanged; full GoodWe control and pixel parity remain incomplete.

CTL-32: [bounded feedback wait](evidence/control-feedback-wait-2026-10-19.md).
Existing journal/list/detail retains shared styles and compact VI/EN pending
device-verification copy; no new panels or enabled GoodWe command. Shared
engine handles propagation with at most four guarded fresh-readback attempts,
no resend. Final 2744 full BE and 27 scoped UI passed; build/lint/JS/diff passed.
Initial UI fixture route/pagination corrected. Shared skip-link visually hidden
unless focused; keyboard regression passed, synthetic390px screenshot viewed.
One READ ONLY controller78830 reloaded; HTTP200/static verified, not live QA.
Same 26-screen/15-sidebar owners and scope/acceptance table;
GoodWe maps/result/configuration and actual visual acceptance still incomplete.

CTL-31: [shared numeric compiler](evidence/goodwe-numeric-compiler-2026-10-19.md).
Control owner retains one task picker; distinct VI/EN immediate-charge labels,
no extra cards or exposed native fields. Backend wire-map digest is pinned to
accepted definition through a vendor-neutral compiler extension. 327 core BE
and 201 adjacent BE (overlapping), 24 isolated UI passed; synthetic mobile
screenshot inspected. Shipping GoodWe maps remain empty; result/freshness and
real UI acceptance remain unfinished. 26-screen/15-sidebar ownership and
estimate → existing → unbuilt → acceptance table unchanged. Reuse entire legacy
collection is now standing instruction; user-reported Predbat purchased rights
replace earlier public-license-only exclusion, not engineering verification.

CTL-30: [bounded SEMS+ sender](evidence/goodwe-dispatch-2026-10-19.md).
Existing shared Control owner now displays partial implementation without
extra cards, internal addresses or a newly enabled command button. Backend
single-request transport enforces guarded I/O and unknown-outcome quarantine;
production mapping/configuration/order remain unbuilt. 418 affected BE/22 UI
passed, lint/JS/build passed. Live ordinary autofill login succeeded, browser
tool disabled again before final QA; no physical write. 26-screen/15-sidebar
inventory and estimate → existing → unbuilt → acceptance criteria unchanged:
partial transport is not complete GoodWe control, fleet or mockup acceptance.

CTL-29: [reusable control definitions](evidence/reusable-control-contracts-2026-10-19.md).
Shared BE definition/binding split, indexed lookup and atomic plugin registration;
legacy contracts and existing Control/Device/Schedule owners retained. No new
UI or per-device controls. 246 affected BE/13 existing UI contracts passed;
Ruff/build passed. Synthetic 10,000-binding regression is not fleet acceptance.
26-screen/15-sidebar inventory and estimate → existing → unbuilt → acceptance
criteria unchanged: this removes duplicated contract engineering, not the
unbuilt GoodWe cloud send/result/fresh-readback or incomplete visual parity.
Inventory below is source size, not product completion.

CTL-28: [legacy GoodWe reuse audit and corrections](evidence/goodwe-legacy-reuse-2026-10-18.md).
Downloads access resolved; optional pinned library behind shared local-read
interface, no malformed UDP fallback/false realtime. Withdrawn incorrect
brand-wide command packets, strict frame bounds, human UI errors. 440 affected
BE/27 UI passed; lint/JS passed. Existing Data/Control owners remain, no sidebar
or per-device UI additions. Original estimate → existing → unbuilt → acceptance
criteria remain unchanged: cloud command/result/fresh readback and full visual
parity are unfinished, not merely awaiting user permission. Source inventory
below regenerated; counts do not imply commissioning or scale readiness.

CTL-27: [task-first control and honest implementation state](evidence/control-task-ui-2026-10-18.md).
Existing Control owner now shows one grouped function picker and shared preview
workflow; diagnostic settings/readings are collapsed by default. No extra sidebar
or stylesheet. Plugin/API software coverage distinguishes missing GoodWe control
implementation from user permission. Current counts: 279 affected BE/26 UI passed;
final contrast follow-up in checkpoint. Device/Control metadata read tests included,
but no real metadata receipt or hardware command. 26-screen/15-sidebar inventory
and estimates unchanged: implemented task layout/read contract is not completed
cloud control, scalable acceptance or full mockup parity. Those remain engineering
work with command/result/fresh-readback and visual acceptance criteria.


GW-CTL-24: [vendor-declared ranges](evidence/settings-declared-ranges-2026-10-18.md).
Shared Device/Control inspector adds typed finite ranges and out-of-range warning;
one semantic table reflows to labeled mobile rows in global CSS. No response
rescaling or automatic correction. 256 affected BE/11 final UI passed, lint/build
passed. Live inverter 1 cache/requested scopes each returned 2/2 groups; ranges
and warning verified, desktop fullscreen visually inspected. Mobile remains
fixture-tested; no whole-UI visual acceptance or commissioned safe limits.
Existing 26-screen/15-sidebar ownership and completion criteria unchanged.
Browser access recovered; live metadata on inverter 2 and exact typed/fresh
control applicability remain open. Runtime pointer is in vendor backlog.

EMS-23: [shared input gates and live reads](evidence/ems-input-gates-2026-10-18.md).
Existing EMS/schedule owners now use binding-scoped current SOC and same-device
hourly history; no missing-as-zero or receipt-as-source substitutions. Fleet
allocations respect duration/energy and expose excluded coverage. Shared UI
clarifies missing inputs, unknown power and zero profit. Forecast/balance share
equipmentCatalog order/names, no invented vendor or raw forecast codes, and
clear obsolete results. Full 2441 BE and final 19 scoped UI passed; changed JS,
Ruff/build passed. Live reload of the final labels was blocked by browser-tool
settings; fixture-only visual verification. 26-screen/15-sidebar inventory and original scope
estimates unchanged. Implemented correctness gates are not completed calibrated
forecast/financial/physical dispatch. Live GoodWe catalogue/read-request paths
now verified on both inverters; typed full settings/fresh readback/control and
whole visual parity still open. Counts below are source size, not acceptance.

GW-CTL-22: [requested settings read](evidence/requested-settings-read-2026-10-16.md)
adds an optional shared reader and explicit parameter-request UI scope to existing
Control/Device owners. Cache versus requested response provenance is enforced
at API/DTO and rendered distinctly. Shared command verification rejects invalid
numeric/TOU/unknown-field false positives. Full BE 2398 passed (330.81s), selected
UI 16 passed; scoped counts overlap. Existing 26-screen/15-sidebar ownership unchanged. Implemented: read
plumbing and verification guards; unbuilt/unverified: live response, typed exact
profile, fresh device proof, command/result transport and reversible hardware
trial. No scope completion/physical acceptance inferred from tests or LOC.

GW-CTL-21: [inverter catalogue](evidence/inverter-settings-catalogue-2026-10-16.md)
adds an optional vendor-neutral reader/DTO/API and scope selector to existing
Device/Control owners; 26-screen/15-sidebar inventory unchanged. Implemented:
bounded catalogue counts/outcomes, identity guards and readable scope/partial
states. Final 159 BE/16 UI passed, synthetic mobile inspected. Unbuilt/unverified:
full parameter values, fresh readback, physical control and live catalogue (browser
tool unavailable). Completion requires target-matched live response, not another
grant of login/control permission. Original whole-product estimates/acceptance
criteria remain open; updated counts below are size only, not completion.

GW-CTL-20: [partial settings](evidence/settings-partial-read-2026-10-16.md) extends
the shared Control/Device inspector, no new sidebar or screen owner. Implemented:
per-group outcome, coverage, unavailable/empty states and bounded read recovery.
138 BE/16 UI passed; synthetic mobile visual check complete. Unbuilt/unverified:
full inverter catalogue, fresh readback, physical control and live partial-result
acceptance. Completion of this slice requires authenticated live inspection;
whole-device acceptance remains separate. No completion percentage from code size.

GW-DATA-19: [monitoring clock](evidence/vendor-clock-status-2026-10-16.md) fixes
future-source reactivation and separates receipt/source status through shared
backend assessment and timed UI badges in existing source/network disclosures.
70 BE/17 UI passed; one live station observation verified. Existing 26-screen/
15-sidebar inventory unchanged. Implemented: status/expiry display and safety
regressions. Still unverified/unbuilt: individual inverter source-clock contract,
three simultaneous vendor/local comparisons, fresh control readback and complete
visual parity. No new device capability or completion percentage inferred.

ARC-18: [archive recovery](evidence/archive-capacity-2026-10-16.md) adds a shared,
global-admin capacity policy/confirmation form under existing Data → History &
analytics. Approved 512 MiB applied live; recording resumed, all old records
fingerprint-identical, no purge or device write. Final 95 BE/15 UI passed; naming
in this selector/table now uses the shared catalog. 26-screen/15-sidebar ownership
unchanged. Existing implementation: bounded policy, revision/audit/disk checks;
unbuilt/unverified: historical backfill, long-running soak, semantic labels for
all diagnostic channels and full GoodWe acceptance. Completion of this slice is
verified separately from those open scope items; code counts are not acceptance.

CTL-17: official cache schema discrimination and single whole-address value-row
parsing implemented through the existing adapter/DTO. 129 scoped BE / 11 final UI
passed; both live inverters returned two battery groups with cached numeric observations.
Shared inspector now counts unmapped catalogue entries instead of repeated
anonymous rows, and distinguishes rate-limit/backoff/vendor rejection. No new
sidebar, guessed unit, fresh readback or physical acceptance. Archive byte budget
saturation observed independently; no purge/quota change. Latest receipts in
[settings evidence](evidence/goodwe-settings-inspection-2026-10-15.md).

[Equipment naming/order](evidence/equipment-labels-2026-10-16.md): one shared UI
catalog now labels and orders existing rollout, inventory, control, schedule, EMS
and realtime selectors. Search preserves names/checks/IDs. 26-screen/15-sidebar
inventory unchanged; no new BE endpoint or claimed hardware function. This slice
implements presentation only: persisted vendor names/parent relationships and
GoodWe control contracts remain separate unfinished scope. Acceptance criteria:
stable order for unchanged inventory, clear name/serial, correct target IDs,
VI/EN and theme/mobile readability; final combined 37 UI passed. This is not LOC
or whole-GoodWe acceptance. CTL-16 additionally corrects read-only battery selector,
recursive menu and cache schema; 108 BE/15 UI passed, then 45 affected BE passed
after null-field handling. Live response remains unverified; final session expired
and empty login fields were confirmed. No control/write or new sidebar is claimed
by these fixture results.

[Settings inspection](evidence/goodwe-settings-inspection-2026-10-15.md): shared
read-only DTO/API and control/device UI now inspect advertised SEMS+ battery
settings with dynamic IDs, scoped reads and explicit cache/missing/ambiguous
states. 81 BE and 11 UI passed before final hover regression; physical commands
still unimplemented/unaccepted. 26-screen/15-sidebar inventory unchanged: this
extends existing control/device owners, not a new route. Estimate versus actual
scope remains: read catalogue implemented, full configuration/send/result/fresh
readback/physical acceptance unbuilt or unverified; completion requires those
contracts plus a bounded device test, not a connected account or passing fixture.

[Station history recovery](evidence/station-history-recovery-2026-10-15.md): pending/
failed day selection clears old chart/table, Retry and late-response fences,
focus/inert recovery and theme/mobile controls. Device acceptance KPI explicitly
means control capability, not monitoring; account guidance no longer hardcodes
unaccepted status. Corrected 28 UI and 52 BE passed; initial UI selection overlaps.
26-screen/15-sidebar inventory unchanged. GoodWe cloud control is unimplemented,
not merely awaiting permission: user now authorizes safely bounded physical tests,
but no such test has run. Exact contract/readback and whole-product acceptance open.

[Shared expansion](evidence/in-app-expansion-2026-10-15.md): in-app layer replaces
native fullscreen, viewport coverage and sticky close verified; diagram typography
tracks stage width and compass nodes stay circular. Corrected 28 UI, final 16 flow
UI and 3 BE passed, overlapping selections not additive. Live persistence through
receipt refresh observed. 26-screen/15-sidebar inventory unchanged; vendor
source-clock, field contracts, full visual parity and hardware gates remain open.

[History toolbar](evidence/energy-history-toolbar-2026-10-15.md): user-prioritized
selected labels/period alignment fixed, metric only on heatmap, equal mobile tabs,
theme-aware fields and >=4.5:1 selected contrast. 32 UI passed; final toolbar rerun
4 passed, not additive. Live selected week checked. Existing 26-screen/15-sidebar
inventory unchanged; this does not establish whole-page pixel or vendor acceptance.
The native fullscreen exit observed during UI-04 is addressed by UI-05 above;
cross-browser soak and whole-product acceptance remain open.

[Monitoring hierarchy](evidence/goodwe-monitoring-hierarchy-2026-10-15.md): shared
backend flow availability now includes valid AC/PV fallback; attributed charts
precede totals, device charts precede native diagnostics, dark ink/header layering
and rounded axes are fixed. Calendar coverage excludes dates after the report date.
97 scoped BE and 3 flow tests passed; final affected UI 38 passed, separate corrected
energy UI selection 11 passed (overlapping coverage is not added). Synthetic light/
dark 1440/390px and actual local read views checked. The 26-screen inventory and
15-sidebar responsibilities remain unchanged; this is not whole-product acceptance.

| Scope | Intended result | Existing code / verified slice | Unbuilt / completion criteria |
|---|---|---|---|
| Overview energy | Reference chart hierarchy, truthful totals | Attributed donuts first, totals disclosure, theme tokens, small-sector geometry | Whole-page measured visual parity and unified chart navigation |
| Device monitoring | Useful charts before diagnostics | Stable chart slot, header-safe navigation, source/cadence disclosure, fallback summary metadata | Exact instantaneous source clock and battery/grid/EPS contract; populated diagnostics hierarchy |
| Energy history | Coverage against elapsed reporting dates | Vendor-calendar date denominator, missing reference/future-period states, zero retained | Full-day source coverage and canonical backfill; do not infer completeness from day counts |

[GoodWe acceptance audit](evidence/goodwe-acceptance-audit-2026-10-14.md):
**whole-integration and visual acceptance rejected/pending**. Real operation/MPPT
charts load, but overview/device hierarchy, chart grouping, typography and reference
proportions are not accepted. 363 scoped BE and 59 UI tests do not establish pixel
parity. Source-clock/inverter-scope mappings and physical control remain open.
This audit changed one stale privacy assertion, not production UI or backend code.

[Incident and maintenance workflows](evidence/incident-maintenance-workflows-2026-10-14.md):
shared scoped exports, response masking, plan enable/pause without overwriting
masked instructions, create-refresh and firmware request fixes; 86 scoped backend
and 21 browser tests passed. Mobile populated table/KPI checked. Policies/playbooks,
other serializers and live authenticated acceptance remain open; no device delivery.

[Privacy and journal workflow](evidence/sidebar-privacy-journal-2026-10-14.md):
legacy/native/text masking, shared list/CSV filters, truthful command lifecycle,
out-of-order response protection and populated desktop/mobile drawer fixes. These
are fixture-backed workflows, not only navigation; physical control remains unaccepted.

[Sidebar audit](evidence/sidebar-acceptance-audit-2026-10-14.md) inventories all 15
sidebar owners and primary subtabs. Shared privacy/error boundaries, settings/report
navigation, technical hover labels and responsive/expansion defects were repaired.
The 26-screen inventory below is unchanged: render coverage is not workflow or
pixel acceptance. Open per-sidebar work is recorded in SIDEBAR-AUDIT-14 in the vendor
backlog; physical control, realtime source-clock and actual map tiles remain open.

[Device energy/status](evidence/goodwe-device-energy-2026-10-14.md): shared backend
contract and UI now include daily/weekly/monthly energy columns and daily operating
intervals, keyboard inspection, tables and explicit missing coverage. Scoped tests
are recorded in that evidence; no control or whole-product acceptance is implied.

[Device charts](evidence/goodwe-device-chart-2026-10-13.md) now provide a shared
optional vendor interface, guarded API, operation/MPPT history, native parameter
cards and unit-specific plots with date, series filters, table and fullscreen.
Actual HK inverter operation and 24 MPPT channels were loaded in SolarOne.
213 scoped BE and 59 scoped UI tests passed; wheel/sdist built. These are not
full-suite counts or full GoodWe acceptance. Energy/status history is extended by
the 14 October batch above; other regions and exact visual acceptance remain open.

[Map-provider choice](evidence/map-provider-choice-2026-10-14.md) adds user-requested
OpenStreetMap beside Google in admin settings. This supersedes the Google-only
direction below; saved Google keys remain encrypted and are withheld in OSM mode.
Map and device-history responsibilities remain with their existing sidebar owners.
Map-choice verification: 73 scoped backend and 22 scoped browser tests passed,
Ruff/JS syntax/diff checks and wheel/sdist build passed. Authenticated live admin
selector verified without saving a provider change. External tile delivery and
Google real-key validation are separate from isolated embed tests.

| Scope | Intended result | Existing code | Remaining acceptance |
|---|---|---|---|
| Device charts | Inverter operation and MPPT by day | Shared reader, HK adapter, guarded API, unit plots/table/filters | Energy histogram/status history; other identities/regions; complete pixel parity |
| Map provider | Admin chooses Google or OSM | Saved preference, optional Google key, same selected-plant interface | Google real-key verification; fleet clustering not implemented |

# Map, topology and overview follow-up — 13/10/2026

[Current evidence](evidence/map-topology-ui-2026-10-13.md): Google Maps admin
configuration, encrypted browser-key storage and a vendor-neutral selected-plant
embed replace the rejected OSM direction. Street/satellite selection has isolated
browser coverage; actual Google acceptance requires the user's key. No multi-site
marker clustering claim. Topology inventory and saved connection diagrams now
share one truthful lane renderer. Overview removes duplicate energy splits,
double disclosure spacing and a cramped power-chart column. All 26-screen and
15-sidebar responsibilities below remain in scope; this is not full GoodWe,
pixel-reference or physical-write acceptance. Backend scoped run: 50 passed.
Browser regression: 40 passed; after the live-scroll correction, 34 affected tests
passed (overlapping runs). Background refresh now retains the old shell until its
replacement is ready and keeps the viewing position. Visual/live limits remain
in the linked evidence, not inferred from previous full-suite counts.

| Scope | Estimate / intended result | Existing implementation | Unbuilt / acceptance remaining |
|---|---|---|---|
| Map | Usable street/satellite location view | Admin vault config, provider interface, selected plant, filters, detail, error/missing-GPS states | Real-key/referrer verification; fleet multi-marker clustering |
| System diagram | Readable equipment and declared connections | Grouped inventory, inspector, independent lanes reused across owners | Commissioned electrical topology, not inferred from cloud inventory |
| GoodWe overview | Balanced, non-repetitive monitoring | Single period-selectable split view, full-width power plot, compact source rows | Exact visual acceptance and remaining device-history contracts |

# Current station-history integration — 12/10/2026

[GoodWe station-history evidence](evidence/goodwe-station-history-2026-10-11.md)
records explicit source timezone, bounded current-day power/SOC collection and
fresh directional monitoring. Overview, plant Data and Reports use the same
five core plus six optional phase-series inspector/table; Data no longer defaults to a blank canonical-only
chart when scoped vendor history exists. Cloud metadata supplies the missing
address/weather coordinates, map and regional views without rewriting operator
profiles. Topology no longer displays invented verified/active hardware blocks;
inventory counters recognize vendor battery/meter/logger types. Plant flow uses a
labelled scope boundary, not a claimed physical aggregate converter, and slow
travelling arrows rather than fixed arrowheads.
Four choices separate perspective/circular plant monitoring, the plant diagram
and device-specific inverter diagram; no balance-based pairwise allocation is
inferred. Theme tokens apply to diagrams and charts. Per-inverter AC is not load.
Quick actions inspect capabilities inline, without
navigation or a command side effect. Cloud-only connection pages collapse optional
on-site configuration. Native device clocks and physical controls remain separate.

Estimate → implemented → remaining → acceptance: new/corrected station minutes
are immutable native deltas with a bounded recovery checkpoint, **not** a completed
warehouse/lakehouse. Logical archive saturation no longer rolls back live cloud
projections; a scoped, durable history-gap warning remains. Physical disk guards
still block ingestion. Lossless bounded payload compression restored new history
within the same quota; all pre-existing receipts/rows and original payload hashes
were compared against a private backup. Old gaps remain visible, and long-term
retention/cold storage and historical backfill remain unfinished.
The latest full backend run passed **2,060 tests**; the affected history backend
suite subsequently passed **49**. The subsequent full UI run passed **182**;
after the last refresh/legend/receipt-label changes, affected UI suites passed
**27**. These overlapping runs are distinguished in the linked evidence.
Archived station minutes can now be inspected by station-local day in Overview,
Data and Reports without replacing live power elsewhere. The bounded reader
preserves newest corrections and reports truncation; it does not backfill missing
vendor history. Chart selections survive renders, expanded latest charts read
new collector snapshots, and theme-aware grids/tooltips remain legible in light UI.
Vendor rate gauges have now been replaced by explicit consumption splits; see
[12 October allocation interface](evidence/goodwe-allocation-contract-2026-10-12.md).
Both donut pairs use their own denominators; vendor-native directed energy edges
feed a reusable Sankey view. Missing edges and totals are not fabricated.
Calendar-week summaries explicitly
count received daily buckets rather than fabricating complete-week coverage.
Refresh lifecycle now rejects old-scope responses and catches up after visibility,
focus and expansion changes without discarding active input. Live automatic cloud
refresh was observed across multiple successive receipts, including expanded flow.
Details and limitations are recorded in the linked evidence. These counts are not
a completion percentage.

All 26 screen / 15 sidebar responsibilities below remain applicable. Detailed
workflow acceptance, MPPT history/cross-region phase acceptance and reference pixel
parity remain open. Four diagram choices include projected SVG equipment, not
photorealistic 3D. Provider-disabled internal rules are not completed LLM/Applied AI.
The sections below retain their dates and must not supersede this assessment.

12 October follow-up: shared EnergyDistribution/EnergyAllocation interfaces now
connect the GoodWe adapter, persisted report and reusable frontend. Consumption
labels, block gradients and locally hosted Poppins follow the supplied reference;
theme remains inherited. Scoped live HK reads returned explicit splits and six
directed edges. A kWh scale error in the initial consumption implementation and
strict tuple-vs-JSON-array validation were corrected; archive receipts were not
rewritten. Full regression: **2,143 backend / 196 UI passed** before the final
database round-trip regression and visual polish. Subsequent affected checks are
recorded separately in the energy-interface evidence. No claim of pixel parity,
all-GoodWe completion, commissioned writes or completed external LLM integration.

# Historical assessment and energy-flow slice — 09/10/2026

10 October update: [system UI and data-history evidence](evidence/system-ui-data-2026-10-10.md)
supersedes historical completion claims. Shared six-total cards, bar/heatmap/table
history in Overview and Reports, all-sidebar style primitives, correct quick-action
device selection, and the internal archive/analytics workflow are implemented.
Consolidated verification: **1,993 backend and 127 UI passed** before the final
native-channel-filter presentation repair; its result is recorded in that evidence
report. These are working-tree results, not release or hardware acceptance.

Estimate → implemented → remaining → acceptance: DE now has bounded local receipt
and revision storage plus scoped read-only queries; cold storage, retention/rollup,
backfill and analytical marts remain. AI has fixed internal question groups and a
disabled provider boundary, not an LLM or forecasting. All 26-screen and 15-sidebar
responsibilities below remain open to detailed visual/functional review. Native
SEMS+ history, verified source-time and hardware-control acceptance are not closed.

E09.7 software slice: overview now has a shared energy-history panel with full-month
heatmap, four existing energy metrics, missing/zero distinction, reporting-day notice,
hover/focus/click inspector, month filter, bar legend and shared expansion. Daily bucket
validation added to StationReport. Does not fetch other months or establish timezone/
full-day coverage; expanded history remains explicitly labelled snapshot. Live visual
inspection used received real rows; fresh-account QA awaits local re-login. Details and
actual verification in [calendar evidence](evidence/energy-calendar-ui-2026-10-09.md).
All 26-screen owners and unbuilt acceptance rows below remain in scope, not closed by
this extra card. Device native AC receipt-expiry parity remains a correctness follow-up.

SESSION-06: backend now exports a fixed receipt deadline. Shared vendor freshness
gates flow values/SOC and summary instant-power fallbacks; historical totals remain.
Diagram ticks expire while open and repeated local reads do not renew receipt life.
Tooltip separates raw vendor clock, receipt time and receipt deadline. **No source
clock verification or real-motion acceptance**. Scoped BE+UI 49 passed/2 warnings;
full UI 114 passed/206.33s, Ruff/64 static JS/build/diff passed; see dated evidence.

SESSION-04/05 follow-up: shared expanded flow refreshes local receipts every 15s (not
extra vendor collection), with explicit read button, error clearing and preserved view.
Fallback isolates background, traps keyboard focus and restores it on Escape/removal.
Dashed links now use readable contrast and explain why motion is withheld. Live three
modes observed; no accepted GoodWe clock, no real-flow animation acceptance or pixel parity.
New verification: full 112 UI before final contrast/status patch; affected 12 UI after it;
39 backend report/overview tests, 2 deprecation warnings. No backend runtime changed.
The 26-screen/15-owner and estimate/unbuilt-scope tables below remain unchanged;
this closes neither all-chart expansion nor vendor/core/warehouse/AI acceptance.

**All 26 screens / 15 sidebar owners remain in scope; user explicitly rejects current
UI as unfinished.** Three flow modes, illustrative projected SVG equipment, freshness-gated
direction, shared titled-card expansion and daily-chart inspector are implemented;
not full pixel parity, all-chart coverage or a production certificate.
[Previous published baseline](evidence/energy-flow-ui-2026-10-09.md): **1,894 backend / 107 browser
passed**, 13 backend deprecation warnings; Ruff, 63 JS syntax checks and package build passed.
Final live visual re-acceptance and the unfinished workflows remain open.

[Assessment](project-assessment-2026-10-09.md): estimated core completion 35–40%, or about
30% including planned DE/AI; explicitly subjective acceptance-weighted estimates, not LOC.
[Reference manifest](evidence/ui-reference-manifest-2026-10-09.md): 12 user images kept
outside Git; quick-control E09.11 added to the backlog. Continue through SESSION-06 checkpoint.

# GoodWe live native reads and UI correction — 08/10/2026 (historical)

Freshness follow-up: shared device dialog/monitor receipt GET every 15s; SEMS+ account
collection minimum 60s, slower policies/rotation/quotas preserved, no sub-second SLA.
Manual vendor-read button in common shell and device monitoring; plant scope includes
vendor/account label (login identity restricted to org admins). Verification and known
limits are in the dated evidence; no assertion of complete sidebar data/pixel parity.
Resume through the [current backlog checkpoint](vendor-feature-backlog-2026-10-05.md#resume-checkpoint).
Latest software slice: 1,894 backend / 104 browser passed; latest-client live QA and
BUG-LIVE-02 (lower readings table retains a different snapshot) remain open.

**Follow-up after the user's blank-overview complaint and 11 GoodWe screenshots:**
station flow/statistics plus per-inverter telecounting now have separate optional
shared report contracts and explicit vendor-reported UI. Live site: 6 populated KPI,
8 dated energy rows. Live both inverters: own serial/AC/DC/rated power and five energy
periods; shared detail/realtime panel and scoped equipment table. These are monitoring
snapshots, not GOOD telemetry, billing, commissioning or all-screen pixel parity.
See [latest evidence](evidence/goodwe-live-read-ui-2026-10-08.md) for test sequence and
the live statistics-decoder correction. The 26-screen/15-owner inventory still applies.

Screens 06/21/26 now separate native-read availability from verified measurements and
physical connectivity. Shared searchable/grouped inspector, VI/EN aliases, optional
technical codes, typed inventory filters, unknown connectivity, honest alarm/sync states
and account action hierarchy: [actual verification](evidence/goodwe-live-read-ui-2026-10-08.md).
Earlier native-inspector slice: BE 1,860 passed / UI 100 passed. Live inverter/meter readings visible; logger no-data
explained. All 15 sidebar owners manually opened with empty and real-account state.
All 26 screens remain in scope; **not** blanket pixel or full workflow acceptance.

## Previous SEMS+ read-only connection slice — 07/10/2026

The existing account screen now has a separate SEMS+ email/password/server form,
consent, encrypted persistence and auth/check/sync workflow through the same GoodWe
plugin. Unknown connectivity survives the shared data path. [Verification and limits](evidence/goodwe-semsplus-connector-2026-10-07.md):
1,843 backend and 98 browser tests passed. Ready for a user-entered controlled read
trial, not live acceptance or full mock pixel completion. All 26 screens/15 owners remain.

## Previous GoodWe portal QA and connection guidance — 07/10/2026

[Sanitized baseline](evidence/goodwe-portal-qa-2026-10-07.md): official portal sign-in
was observed, not a SolarOne connector acceptance. Screen 21 now separates portal
review from connector readiness; SEMS+ never opens the legacy credential form.
Classic adapter no longer invents positive connectivity. All 26 screens / 15 owners
remain unchanged; full pixel acceptance and the unfinished engineering below remain open.

## Deep EMS/network/observation UI — 07/10/2026

Capability-shaped draft actions, three-column rule inspection/dry-run results, detailed
declared-network layout, four explicitly assigned specialist observation panels and offline
map layers now extend the existing owners. [Evidence and boundaries](evidence/ui-deep-workspaces-2026-10-07.md).
No production seed data or new physical capability. Full pixel acceptance, nested rules,
automatic model mapping and live integration are not inferred from this UI work.

## Prior observation inspector UI — 07/10/2026

Device history and realtime monitoring now share a same-unit two-channel comparison,
loaded-history time filter, primary-channel min/max/count/time summary and source/quality table.
Device ID is part of channel identity. Unverified native observations require explicit opt-in
and hollow markers; this is display-only, not a profile/quality upgrade. Canonical metric labels
are translated; unknown native fields are not guessed into phase/MPPT names.
See [verification and limits](evidence/ui-observation-inspector-2026-10-07.md).
All 26 screens / 15 sidebar owners remain in scope; no full pixel acceptance or live-account readiness claim.

## Prior vendor audit and record-based onboarding — 05/10/2026

New: [vendor feature backlog](vendor-feature-backlog-2026-10-05.md),
[actual interface audit](vendor-interface-audit-2026-10-05.md), and
[UI evidence](evidence/ui-onboarding-audit-2026-10-05.md).
Onboarding now includes all registered platforms and declared OEM brands, inventory search,
actual record inspection with late-response fencing, collapsed technical bindings and responsive
left-column steps. Empty details stay visible without fictional connection results or electrical wiring.
Row 13 and the device-management estimate below are updated; all 26 screens / 15 sidebar owners
remain in scope. No claim of full pixel acceptance, complete integration or production readiness.

## Prior account readiness, EMS editor and TOU interactions — 04/10/2026

Latest slice: shared three-column EMS draft editor with blank values and observed metric selection;
TOU pointer/keyboard resize, cancel and touch-friendly destination selection;
account preflight without password collection, GoodWe platform warning and explicit global-sync scope.
[Evidence and remaining gates](evidence/ui-account-readiness-2026-10-04.md).
[Vendor API setup guides](vendor-api-access-guide-vi.md) distinguish credentials from customer grants.
No seed data added to production; no vendor login or hardware command. The 26-screen inventory
remains partly implemented: this does not assert all screens match their mockups pixel-for-pixel.

## Prior whole-workspace UI review — 04/10/2026

Current checkpoint: shared spacing, empty tables, mobile navigation and persistent plant scope;
geographic land map using actual GPS; three-column bulk editor; source/model field editors;
device monitoring and empty mini-charts; all 15 protocol panels now avoid fabricated readings.
**78 browser tests passed**, including a genuinely empty in-memory installation across 31 routes.
The visual sweep covered 32 primary/site views and 29 deeper desktop + 5 mobile states.
See [verification, changes and remaining gaps](evidence/ui-whole-workspace-2026-10-04.md).
This is a whole-workspace implementation/review pass, **not pixel-perfect acceptance or a claim
that all product workflows are implemented**. No production seed data, vendor login or hardware write.
Rows and ownership below supersede older historical checkpoints where they differ.

## Prior explicit calculation fields, multichannel history and network UI — 04/10/2026

Latest slice: seven blank schema-driven calculator forms replace JSON/presets; site history offers seven channels on shared time and separate kW/% axes; network keeps collectors/profiles/observed metadata visible when empty. Shared card headings/spacing and chart-local mobile scrolling refined. See [actual checks and limitations](evidence/ui-completion-pass-2026-10-04.md). No operational seed data or new hardware capability. Rows 06/08/17/24 and the estimate table below are updated; all 26 screens remain in scope, not accepted as pixel-perfect. [Deye setup guide](deye-developer-setup-vi.md) separates verified registration steps from unconfirmed cross-customer application grants.

## Managed Deye connection + UI — 04/10/2026

Latest authorized slice: separate administrator application setup from end-user-facing Deye email/password entry, actual authentication before persistence, revision/session fences and safe reconnection. Account dialogs use the shared shell/styles; mobile table retains readable columns with local horizontal scroll. See [evidence and limitations](evidence/deye-managed-connection-2026-10-04.md). This is not general customer self-service: linking remains organization-admin-only, and live Deye application grants are unverified. No production seed data or hardware commands added.

## Prior UI-first interactions

Latest: [Visual TOU, reports and explicit market fields](evidence/ui-interactions-2026-10-04.md). Added draft calendar click/keyboard/drag/copy/undo, mixed report charts and four mini-panels, compact archive/download rows, and a non-JSON market scenario editor. Existing 15-sidebar/26-screen responsibilities remain unchanged. This updates rows 09/12 and the TOU/Reports estimates below; it does not close overall pixel or production acceptance.

## UI-first reference pass — 03/10/2026

Latest: [UI refinement and authorized VND rounding correction](evidence/ui-refinement-2026-10-03.md) supersedes the older failed-rounding checkpoint. Added blank weekly matrix, non-JSON hourly prices, compact controls, alert tables/charts and deeper empty-state fixes. Shared styling does not close the 26-screen feature inventory or the estimate → code → unbuilt → acceptance matrix below. The simple SolarHub collage remains excluded as a style target.

Current user priority overrides the older backend-first sequence: finish UI before further core/adapter work. See [actual UI evidence and remaining gaps](evidence/ui-reference-pass-2026-10-03.md). Detailed mockups define the style and full feature scope; the simple SolarHub collage is conceptual only.

Shared shell/icons, site overview, portfolio/onboarding, vendor-account guidance, grouped control capabilities and saved weekly timeline have been revised against actual data paths. Three local plant illustrations now map only to declared installation type with a visible illustration label; unknown devices/types keep SVG fallbacks. No random model pictures or mock customer data were introduced.

This is **not closure of R10, all 26 screens or production readiness**. All current site tabs and capability groups remain discoverable, but basemaps, advanced chart/editor parity, long technical screens and live integrations still have unfinished work. Email/password-only Deye support is not implemented by changing form labels. UI/browser tests and visual QA are recorded separately from backend/hardware acceptance in the evidence file. Older dated conclusions below are historical and are not evidence for the current tree.

# R03/R06/R08 follow-up — declared import rates

Settings → Site configuration owns the append-only effective VND rate editor;
EMS owns observed import cost/coverage and declared sources. Both reuse the shared
shell and global styles, with VI/EN labels. API provides bounded interval provenance;
optional report/export snapshots now freeze source rows, rates and revisions in
CSV/XLSX/HTML ([evidence](evidence/report-cost-snapshot-2026-09-28.md)). This adds no sidebar/screen: the existing
15-sidebar/26-screen matrix remains applicable. Estimate → implementation: versioned
declared rates and interval estimates now exist; utility billing, correction workflow,
rate supersession, archive retention and full visual/mobile acceptance remain open. Completion requires
those workflows and release/hardware gates, not LOC. Counts regenerated with
`scripts/measure_code.py --update-doc`; [actual verification](evidence/import-rates-2026-09-28.md).

# Đợt rộng R04/R06/R09/R10/R11 — 28/09/2026

Settings planning now uses labeled device/battery fields and explicit USD hourly-price JSON,
not a whole-configuration JSON editor. BE requires the revision returned by GET; stale save
returns 409, session authority is rechecked inside the write transaction, and audit remains atomic.
FE preserves inputs and stops blind retry after conflicts. Advisory only: no command or billing
acceptance. Added API and browser contracts; consolidated evidence is recorded in
[wide-batch evidence](evidence/remediation-wide-2026-09-28.md).

R04: 30 local projects reconciled, 43 locked source files match; OpenEMS inventory differs and
Solis license remains unresolved. R11: separate browser CI job added (hosted execution pending).
R02: alerts revalidates after acquiring persistence lock; four second-connection ABA regressions.
The existing 15-sidebar/26-screen matrix and estimate → code → unbuilt → acceptance table remain
applicable: effective billing, optimizer, operational recovery and full visual acceptance are still
unbuilt/unverified, not merely waiting for credentials. No new screen or commissioned profile.

# R01/R02 selected-object read fences

Poll baseline follow-up: capture Device models, provenance and revisions in one synchronous transaction, released before latest I/O. Two regressions reproduced before fix; focused controller/authority 104 passed, browser 33 passed, Ruff/JS/build/diff passed. Backend pending at `/tmp/solar-poll-capture-backend.{log,exit}`. Alerts persistence lock-boundary remains a source-inspected next task; no FE or multiprocess acceptance claimed.

Poll lock-boundary follow-up: repeat full context validation inside the persistence transaction. Four regressions cover selected heartbeat conflicts and second-connection ABA for returned/omitted devices. Focused 68 passed; browser 33 passed; backend independently verified 1644 passed/12 warnings, exit 0 in `/tmp/solar-poll-lock-backend.{log,exit}`. Full-body heartbeat fences remain; no FE/protocol changes or multiprocess acceptance.

Command continuation: new scope-versioned plans fence selected device/site/integration/primary binding; legacy plans retain kind-wide digest semantics and non-sending replay. Full-device heartbeat invalidation remains. Eleven new synthetic cases; focused 211 passed. Browser initially 32 passed/1 maintenance timeout, unchanged full rerun 33 passed; cause unresolved. Final backend 1640 passed/12 warnings, exit 0 at `/tmp/solar-command-scope-backend.{log,exit}`. No FE/protocol or commissioned capability change; R01/R02 remain open.

Discovery follow-up: selected transport integration revision replaces the integration-wide fence; shared/unknown inventory remains kind-wide. Six extra paused-network cases cover unrelated integration and selected delete/restore versus inventory ABA. No UI/protocol/control change. Browser 33 passed; final backend 1629 passed/12 warnings, exit 0 in `/tmp/solar-discovery-backend.{log,exit}`. Command revision semantics and legacy plan compatibility remain open.

Follow-up storage correction: entity primary-key UPDATE now revises both old/new identity even with unchanged body; legacy trigger migration and rollback have two regressions. Final source: 1623 backend passed/12 warnings, 33 browser passed; focused 154 passed. No FE/protocol/commissioning changes; command/discovery dependency and heartbeat refinements remain open. See leading findings for artifacts and scope limits.

Poll and shared HTTP vendor history/configuration/alerts now capture only selected identity revisions, preserving full-body snapshots and tombstone ABA detection. Eight new synthetic cases cover unrelated writes and storage absence/ABA/rollback/second-connection/reopen. Focused 123 passed; Ruff/JS/build/diff check passed; full-suite evidence pending in the leading findings section. No screen, FE, adapter or commissioned capability changes; the existing 26-screen inventory remains applicable. Discovery/command kind-wide fences and selected-device heartbeat invalidation remain unbuilt refinements, not closed acceptance items.

# R01/R02 user/session authority batch

Durable per-user/per-session SQLite revisions now fence captured principals across shared read/command/rollout/reconciliation owners; command plans retain operator revision and WebSocket closes on changed authority, including ABA. No new screen, sidebar, stylesheet, protocol mapping or commissioned control. Synthetic tests cover storage migration/rollback/reopen/second connection, unrelated identities, HTTP boundaries, post-ACK quarantine, atomic rollout preview and WebSocket. Final evidence is in the leading findings section; inventory regenerated separately from tests. Existing 26-screen estimate → code → unbuilt → acceptance tables remain applicable.

Still unbuilt: exact-object entity fencing and fleet-scale availability (kind-wide heartbeat invalidation persists), complete transport/history/report/security-surface matrices, remaining background authority, restart/multiprocess/crash recovery and visual/hardware acceptance. Session snapshot reads now use a write-reserving transaction; contention is unmeasured. R01/R02 remain open.

# R01/R02 consolidated authority/telemetry batch

Backend now has persistent entity ABA fences for command preview/confirm/send and guarded read owners, shared ReadCloud budget/response authority checks, and cloud latest per-sample validation. Existing device/overview/EMS consumers use the same latest owner; no new FE workflow, stylesheet, sidebar or 26-screen responsibility was added. Simulator regressions cover rollback/reopen/tombstones, post-ACK quarantine, HTTP boundary counts, malformed cloud siblings and route/poll/discovery/reconciliation ABA. Final consolidated verification is recorded in remediation findings; until final artifacts are verified this batch is not a passed full-tree attestation.

Verification completed: 1542 backend passed / 12 warnings, 33 browser passed, exit 0. Full runs precede the final idempotent-replay-only refinement, which passed a subsequent 185-case command-family rerun; not an exact-final-tree full-suite claim. Final Ruff/build/inventory/whitespace checks passed; 33-module JS linkage passed. No manual visual or hardware acceptance. See findings for artifact paths and initial failures.

Unbuilt scope remains engineering work, not credential-only blockers: exact-object revisions (current kind-wide fences may invalidate on unrelated heartbeat), user/session ABA, remaining transports/owners and history/report consumer matrix, restart/multiprocess safety, security surface audit and hardware acceptance. Existing estimate → code → unbuilt → acceptance tables remain applicable; no LOC-based completion claim. R01/R02 stay open.

# R01.20 malformed agent observation checkpoint

Stored agent telemetry can no longer break device reads through malformed envelopes or invalid Sample fields; valid authorized siblings remain visible. No screen/sidebar/tab responsibility or FE code changed; no new visual/hardware acceptance claimed. Fourteen synthetic route cases; reproducer 9 failed/5 passed (one fixture corrected afterwards, no pre-fix claim), focused 43 passed/1 warning, exit 0. Ruff/JS/build passed, inventory regenerated; final backend 1501 passed/12 warnings and browser 33 passed, both exit 0 (`/tmp/solar-r0120-{backend,browser}.{log,exit}`). Cloud data and other consumers, general revision/ABA and remaining read transports are still unbuilt audit/remediation scope, not credential-only blockers. R01/R02 remain open.

# R01.19 internal read/order guard checkpoint

Final backend verification supersedes pending wording below: **1487 passed / 12 warnings**, exit 0 (`/tmp/solar-r0119-backend.log`, `/tmp/solar-r0119-backend.exit`), including all final additions.

Task-local guards now connect preview/execution/reconciliation/configuration reads to Deye auth-lock/budget/HTTP boundaries. No FE behavior or 26-screen responsibility changed. Synthetic pre-fix 7 failed/4 passed; focused 206 passed/1 warning, browser 33 passed, exit 0. Ruff/whitespace/JS linkage/build passed; inventory regenerated. Full backend pending in `/tmp/solar-r0119-backend.log`. Other adapters/read owners, general ABA, malformed telemetry and hardware acceptance remain open; R01/R02 not closed. Findings document exact evidence and scope.

# R01.18 partial checkpoint

Credential replacement now updates an opaque integration revision atomically and rejects stale cached authentication. Initial backend log verified: 1455 passed / 12 warnings (no separate exit artifact). After 19 additional queued/wave/credential cases, focused suite 144 passed / 1 warning and browser 33 passed, both exit 0; no final expanded full-tree run claimed. Initial pre-fix cases: 3 failed / 1 passed; no pre-fix claim for the expansion. Ruff/whitespace/build and JS syntax/linkage passed; inventory regenerated. No FE behavior or 26-screen responsibility changed. No hardware acceptance; general ABA, internal read/order transport awaits and malformed telemetry remain open. R01/R02 not closed.

## R01.17 command-origin / whole-wave context — 28/09/2026

Direct confirm routes now retain originating sessions; queued rollouts recheck live context of all targets. Net 28 added cases, including two-step order-wait quarantine and real device-lock contention. Corrected pre-fix 7 failed/45 passed; focused 151 passed/1 warning, browser 33 passed; final backend 1451 passed/12 warnings, exit 0. Ruff/JS/build passed, inventory regenerated. No frontend behavior or hardware acceptance added; 26-screen responsibilities and unfinished workflow criteria unchanged. ABA/credentials/internal read transport/malformed telemetry remain open; R01/R02 not closed. See findings for exact scope.

## R01.16 queued rollout safety — 28/09/2026

Final backend: **1420 passed / 12 warnings**, exit 0; supersedes pending status below. Collected before the final three cases, separately passed in the 99-case focused run; not a 1423-case full-tree attestation.

Queued rollout tasks now inherit origin-session/source/cancellation guards across device lock, configuration and transport/readback boundaries. Added 19 synthetic cases; focused 99 passed/1 warning, browser 33 passed; full backend pending. Ruff/JS/build passed and inventory regenerated. No new FE behavior or hardware acceptance; existing 26-screen responsibilities, estimates and unfinished-work criteria unchanged. Snapshot/ABA, credential revisions, exhaustive owner and transport-race coverage remain open. R01/R02 are not closed. See findings for artifact and fixture limitations.

## R01.15 rollout request/wave safety — 28/09/2026

Rollout preview now rechecks session, source and all target contexts and persists the wave atomically; confirm/cancel recheck authority after runtime.lock. Added 20 synthetic regression cases (pre-fix 15 failures / 5 controls); focused 113 passed, browser 33 passed. Final backend **1404 passed / 12 warnings**, exit 0; final-tree targeted rerun 20 passed. See findings for artifact scope and local-only limitations. No UI runtime or hardware acceptance added; 26-screen responsibilities and unfinished workflow criteria unchanged. Queued execution session/source fencing, ABA/credentials and malformed telemetry remain release-blocking; R01/R02 remain open.

## R01.14 preview safety verification — 28/09/2026

Final local verification: backend **1384 passed/12 warnings**, browser **33 passed**, both exit 0. Source/test/static hash check verified 264 unchanged files. These results supersede the pending-run status below; see findings for commands/artifacts and evidence limits.

Preview engine now revalidates live authority/context after lock and configuration awaits; both direct HTTP preview entry points recheck the originating session before plan persistence/disclosure. Added 24 synthetic cases: pre-fix 20 failed/4 controls passed; focused post-fix control/preview/reconciliation suite 80 passed/1 warning. Ruff, JS linkage and build passed; full backend/browser results pending. No frontend runtime feature or hardware acceptance added; 26-screen responsibilities and unfinished workflow criteria remain unchanged. Rollout session/revisions, credential/ABA and malformed telemetry remain release-blocking gates. R01/R02 remain open.

## R01.13 safety verification — 27/09/2026

Final local results: backend **1360 passed/12 warnings**, separate browser **33 passed**, mapping **18 passed/1 warning**, all exit 0. Ruff, JS syntax/linkage and no-isolation build passed; inventory updated. Evidence limits, including an unsuccessful durable hash-manifest verification command, are recorded in findings. Python 3.14 local results do not establish CI 3.12 matrix acceptance.

Account diagnostics (including admin alias), command reconciliation and weather/site overview now revalidate authority/context after vendor awaits. Failed account checks discard their adapter cache; denied reconciliation retains TIMEOUT quarantine. Latest reads reject stale caller Device before cloud/agent fallback. Synthetic regressions reproduce four confirmed gaps (RF-014–017); focused suites: 131 passed/12 warnings and 16 passed/1 warning. Final full-suite evidence is recorded in remediation-findings.md. No new frontend feature or hardware acceptance; unchanged 26-screen ownership/incomplete-workflow tables remain applicable. Preview/rollout authority, credential/ABA revisions, malformed samples and complete owner audit remain open release gates, not merely a need for credentials.

## R01.12 safety verification — 27/09/2026

Cloud latest read rejects inconsistent envelope/sample provenance and disabled current integration/binding, including native payload. Ingest stores site/binding; legacy snapshots remain NO_DATA until valid poll. Eleven failing reproducers now pass; focused 82 passed/1 warning. Final backend 1305 passed/12 warnings; browser 33 passed; Ruff, JS linkage, build, inventory and diff checks passed. Explicit synthetic cloud fixtures replace provenance-less test snapshots, without production bypass. No FE runtime capability or hardware acceptance added. Evidence in remediation-findings.md; access-check and direct store consumers remain open.

## R01.11 safety verification — 27/09/2026

Poll now validates device vendor and site id/vendor/source before transport and rejects selected-site changes across latest await. Five failing reproducers now pass; controller 41 passed, browser 33 passed. Ruff, JS syntax/linkage, build and inventory update passed. No FE or hardware capability added; cloud latest read provenance and access-check context/session/cache remain open. Backend full-suite result is recorded in remediation-findings.md.

## R01.10 safety verification — 27/09/2026

History/configuration now share alerts' pre-read context validation and post-await live session/scope/provenance revalidation (RF-013). Event barriers reproduced 14 failures before fix; unchanged controls pass. Three access-check barrier controls verify poll/disable route exclusion at stations/devices/latest, not complete DessMonitor cache correctness. Final focused 51 passed/1 warning, backend 1288 passed/12 warnings, browser separately 33 passed; Ruff, JS syntax/linkage, build, inventory and diff checks passed. No FE/commissioned capability changes or visual/hardware acceptance. R01.11 retains poll site/vendor identity, cloud latest and access-check context/session/cache audit.

# R01.9 safety verification — 27/09/2026

Alerts now reject changed authorization/integration/device/binding context after transport await; raw alerts and incident correlation persist atomically. Agent latest filters current device allowlist, snapshot site, sample device/binding/source. Synthetic regressions: 10 pre-fix failures plus two unchanged controls; final focused 49 passed, backend 1268 passed (12 warnings), browser separately 33 passed. Ruff/JS syntax/build/inventory/diff checks passed. No FE workflow or hardware capability added. Access-check/cache concurrency, poll site/vendor identity and cloud latest/history/configuration provenance remain open (R01.10); see remediation-findings.md RF-011/012. No production or visual acceptance implied.

# Control safety remediation — 27/09/2026

R01.8 rejects pre-existing cloud binding identity mismatches before latest requests and rolls back the entire latest persistence batch on decode/storage failure. Added 17 regression cases, including real DessMonitor with synthetic HTTP proving rejected discovery requires cache refresh before poll. Final backend 1256 passed (12 warnings), browser separately 33 passed, focused 45 passed (1 warning); Ruff/JS/build/inventory/diff verified. Covers final R01.7 refinements; no new UI/hardware acceptance. Alarm/agent/latest-read provenance, concurrent access-check and site-row/vendor identity remain audit work.

R01.7 stages discovery reads, revalidates context after each await and commits inventory atomically. Rediscovery preserves telemetry disable; poll excludes disabled/missing bindings and skips empty latest calls. Eleven regression cases added; final controller suite 20 passed. No FE screen or hardware capability added. Adapter internal cache, pre-existing binding identity mismatch and latest batch atomicity remain open; full-suite snapshot limitations are recorded in the findings register.

R01.6 guards poll persistence against integration/adapter/device/binding changes during latest await, including missing-device responses. Six poll and three existing-session report scope tests added. Backend 1228 passed (12 warnings); browser separately 33 passed; Ruff/JS/build/inventory verified. No UI screens or hardware capabilities added. Discovery awaits, pre-disabled telemetry bindings and full batch atomicity remain outside this acceptance.

R01.5 adds two real integration-disable route/controller tests with Deye MockTransport (authentication and budget barriers): no control request, adapter cache removed, TIMEOUT/quarantine retained. Focused backend validation: 99 passed, 1 warning; no runtime/UI changes or new full-suite/browser acceptance in this batch.

R01.4 extends the engine guard through Deye authentication/budget awaits to the HTTP request boundary; eight transport-barrier cases pass, full backend 1217 and browser 33 passed. Browser simulator follows the callback contract; no FE screen, vendor mapping or hardware capability added. Route-level integration-disable concurrency and HTTP-client internal awaits remain outside this slice's acceptance.

R01.3 adds a persisted preview binding fingerprint and five simulator regressions; no new FE screen or commissioned capability. Transport auth/budget-await revocation remains open as RF-006 in the remediation findings. The 26-screen feature inventory and unbuilt scope are unchanged.

RF-002 engine slice: revalidate current authority/binding immediately before each send; six simulator regressions, 1204 backend and 33 browser tests passed. No screen, FE workflow or hardware capability added. Existing 26-screen inventory and unbuilt acceptance scope remain unchanged. See [remediation findings](remediation-findings.md) for evidence and remaining transport/preview boundaries.

# Verified continuation — shared observation time and EMS VI/EN

Account-form follow-up: [VI/EN vendor forms](vendor-form-localization-2026-09-27.md)
adds meaningful credential labels, explicit GoodWe/Sungrow selection guidance
and browser checks across eight existing provider forms in both languages.
No new sidebar responsibility, client or commissioned capability is introduced;
broader submission/error/permission and visual acceptance remain open.

See [continuation evidence](continuation-observations-2026-09-27.md): shared
observed-energy arithmetic now uses UTC elapsed time across DST; the existing
EMS billing-meter card localizes known statuses/explanations and prevents
overlapping button submissions. No sidebar responsibilities changed. Bills
remain unknown without effective tariffs and aligned measurements. Verified:
1198 Python and 31 isolated browser tests; not live/hardware acceptance.
Additional legacy reuse and full vendor-form/visual coverage remain unbuilt.

# Consolidated sidebar continuation — 27 September 2026

Post-merge safety review: see [default-branch and legacy-source review](master-merge-review-2026-09-27.md).
The 15 sidebar destinations remain unchanged. Eight incoming simulated read
routes and seven uncommissioned standalone command routes are explicitly locked;
the seven affected device subtabs display a shared VI/EN warning. Live transport,
native field validation and full translation remain unbuilt/unverified for those
new paths. Existing scoped adapters are not replaced by these tools.

Growatt follow-up: removed an unused, incorrect global error table in the newly
merged client; reviewed errors are now scoped to `/v1/plant/details`, with unknown
pairs left unknown. This is a pure lookup, not live response handling or token
renewal. Sidebar, UI warnings and 503/409 gates are unchanged; full form VI/EN
translation and live wiring remain open. Verification is recorded in the
default-branch review linked above.

Confirmed BE/FE contract fixes: site-scoped devices/firmware, correct firmware
response fields and retry errors, truthful commissioning navigation, viewer report
permissions and alert filter labels. Backend notification configuration now uses
validated partial updates, Vault secrets and global-admin scope; an end-to-end
notification editor/delivery service is still unbuilt. Catalogue billing scenarios
validate full explicit inputs and remain advisory, not effective-version billing.

The 15-entry / 26-screen inventory and estimate-versus-completion boundaries below
remain unchanged. Full Python rerun: 1080 passed, 12 dependency warnings. Full
browser rerun after maintenance visual correction: 29 passed. Ruff, JavaScript
syntax, whitespace and package build passed.
see `sidebar-followup-2026-09-27.md` for the first-run finding, verification logs,
visual sampling and unresolved engineering. No hardware capability was enabled.

# EV advisory follow-up — 27 September 2026

EMS coordination now distinguishes unknown observation freshness from recent
user-declared timestamps, rejects supplied stale/future or timezone-naive inputs,
and shows actual vehicle identity in allocation results. BE/FE and API/browser
regressions are implemented; this remains a non-persistent advisory calculator,
not trusted telemetry or commissioned EV control. The 15-sidebar/26-screen scope
is unchanged. Effective billing, device-specific freshness/provenance and cumulative
visual acceptance remain unbuilt/unverified as detailed in
`docs/sidebar-followup-2026-09-27.md`. This batch: 56 targeted Python and 3 browser
tests passed; full suites were not rerun. No dispatch capability was enabled.

# Plant declaration follow-up — 27 September 2026

Wizard technical fields now persist as inventory-only `declared_specs`; no
controller limits or billing rates are applied. Benchmarking removes arbitrary
ranking and unknown-as-inspection labels, formats missing metrics and fixes site
navigation. Verified: 1054 Python tests (12 warnings), 25 browser tests, Ruff,
JS syntax, whitespace and build. See `sidebar-followup-2026-09-27.md` for scope;
this is not completion of all 15 sidebar workflows or hardware commissioning.

# Sidebar metadata follow-up (27 September 2026)

See [the 15-entry follow-up checklist](sidebar-followup-2026-09-27.md) for canonical
routes, the verified plant metadata/chart changes and explicitly unfinished
wizard persistence work. This increment does not mark any whole screen complete.

# Đối chiếu 26 mockup và phạm vi sản phẩm

Cập nhật **27/09/2026**, trên snapshot mã được rà soát trước commit. Báo cáo này thay thế các nhận định “hoàn chỉnh luồng mã” trước đó: nhiều nhận định dựa trên số route, nút khóa và dữ liệu dựng sẵn, chưa chứng minh workflow hoạt động. Kết quả hiện tại là **pilot một controller**, không phải nền tảng O&M/EMS trưởng thành và chưa nghiệm thu thiết bị khách hàng. Xem [README dự án](../README.md), [mục lục tài liệu](README.md) và [validation theo ngày](validation.md).

## Kết luận sau đọc mã và kiểm tra

**Đính chính batch 1 sau audit:** [Real-data remediation](real-data-remediation-2026-09-27.md) thay thế các tuyên bố seed-free/verified ở các phần cũ khi có mâu thuẫn. Giữ nguyên 15 sidebar và ma trận 26 ảnh; chưa hoàn thành rà seed toàn hệ thống.

| Phạm vi / ảnh | Mã hiện có batch 1 | Chưa xây / còn phải sửa | Điều kiện hoàn thành |
|---|---|---|---|
| Health — 07, 26 | BE đọc SOH/BMS thật, tích phân theo timestamp/coverage; FE bỏ chỉ số dựng sẵn | Lifetime model với nameplate và lịch sử đủ; cell diagnostics | Không thiếu/sai nguồn, unit, timestamp; hardware acceptance |
| EMS / lịch — 08, 24 | BE lịch sử EWMA → engine advisory; FE dùng chung kết quả, không giả tạo lịch | Config editor, tariff currency/expiry workflow, dispatch control | Regression dữ liệu thật/cold-start và commissioning trước ghi |
| Meter/tariff — 14, 23 | Meter boundary và điện nhập quan sát, không đoán phản kháng/tiết kiệm | Billing engine với biểu giá site hiệu lực, reactive interval alignment | Đối chiếu hóa đơn và meter thật |
| GW49 — 03, 05, 07, 11, 16, 26 | Shared V3 TOU-switch candidate, explicit/nested readable forms, reported-only clock dial/gaps, exact DONGLE relationships, own-battery comparison/display, scoped compact inventory tasks | Production control/result/fresh acquisition; native DONGLE account observation, electrical/parallel topology; historical comparison/full reference parity | FullBE3887 and affected85BE; fullUI654pass/11fail with57affected corrections, shared123UI and later inventory receipts recorded separately; no hardware acceptance |
| GW48 — 02, 05, 07, 11, 13, 16, 26 | Optional typed configured-mode report/read and explicit mode cards/TOU slots; one qualified structural forest in System diagram; comparison CSV/Excel exports via same scoped local query and safe serializers | Native compound writes/fresh readback/result; true logger/parallel/electrical topology; historical comparison cursor/Total/Average/trends and full reference parity | Type/calendar/unit/target/visibility/expiry/scope/ABA/CSRF tests, keyboard/filter/mounted tree/no inferred edges, formula-safe export/provenance/no archive; native new account QA remains unverified while browser tool is disabled |
| GW47 G02 — 05, 13, 16, 26 | Optional shared current-mode read/report, explicit main/detail display/expiry, scoped named GoodWe read; grouped native task UI/closed engineering details and preserved exact command gate | Complete native compound forms, configured mode switches, correlated command result and independent fresh configuration; whole-reference parity | Unknown/duplicate/type/scope/ABA/CSRF/expiry tests, role/permission matrix, actual reported mode read; no source-clock/control inference |
| GW46 G03 — 07, 26 | Optional typed explicit parent/port observations, atomic qualified tree, own finite/unit-bearing battery values; shared direct-port disclosure and navigation, battery detail and readable native labels | G04 logger/parallel and electrical topology; BMS/local port semantics, charge-state/sign proof, native compound control/result/fresh readback | Current scope/ABA/expiry/cycle/duplicate/unit/zero tests and actual two-inverter tree navigation; no aggregate allocation or hardware/pixel acceptance |
| GW45 G01 — 03, 04, 06 | Typed reported-tariff reader, bounded RAM and guarded explicit fetch; dual price/SOC + signed-power/phase chart, exact shared cursor/table and independent expiry | Tariff editing, tax/billing; comparison history cursor/Total/Average/trends; DST-changing station days | Separate price currency/clock/source and missing/zero semantics; scope/ABA/quota/expiry regressions and actual account response, without promoting monitoring to hardware proof |
| Vendor/native — 13, 16 | Chặn auth/readback giả, cờ bypass; registry review riêng | Toàn bộ seed trong technical tools, local transport, revalidation protocol | Exact evidence/identity + acceptance; không suy từ test fixture |

- Có BE + FE hoạt động cho quản lý dữ liệu nội bộ, tài khoản, một số đường đọc đa hãng, lập lịch nháp/biên dịch, xử lý sự cố và bảo trì. Các phép đo, báo cáo và điều khiển cần profile, quyền và dữ liệu phù hợp.
- Không có ảnh nào đã được chấp nhận đầy đủ toàn bộ chức năng, hành vi phần cứng và độ khớp UI. Chín ecosystem trong phạm vi không tương đương chín integration hoàn chỉnh.
- Đã sửa đường báo cáo/tổng quan đọc dữ liệu lưu thật; không dựng đường cong, SOC, uptime, sức khỏe, tiền tiết kiệm, CO₂ hay kết quả nghiệm thu. Dữ liệu không đủ được trả `null`/UNKNOWN, không đổi thành 0 hoặc thành công.
- Đã bỏ các compiler ghi phỏng đoán ngoài Deye. Đây là thu hồi tuyên bố hỗ trợ sai, không phải hoàn thành phần integration còn thiếu. Deye cũng chưa có hồ sơ phần cứng khách hàng được nghiệm thu trong đợt này.
- Test fixture, simulator và screenshot QA chỉ nằm trong thư mục kiểm thử/work; không là bằng chứng kết nối hãng hay thiết bị thật. Test qua được không thay nghiệm thu tại công trình.

Quy ước: **BE+FE một phần** = có luồng nối API nhưng thiếu chức năng trong ảnh; **BE riêng** = engine/API chưa nối đầy đủ vào màn hình; **khung** = catalog/form/read-only/khóa, chưa có hành vi vận hành. “Đạt test cục bộ” chỉ áp dụng đúng ca đã chạy.

## Tái sử dụng before_project — 27/09/2026

[Audit 30 dự án](legacy-project-audit.md) ghi rõ inventory khác với đọc sâu toàn bộ code; [hướng dẫn](model-library-and-home-assistant.md) mô tả luồng. File `legacy-validation-2026-09-27.md` từng được dẫn ở đây nhưng không có trong checkout hiện tại, nên chưa thể dùng làm bằng chứng xác minh.

| Phạm vi dự toán / ảnh | Mã hiện có sau đợt này | Phần chưa xây | Điều kiện hoàn thành |
|---|---|---|---|
| GoodWe detail/control/alarm — cập nhật GW-43/24Oct, giữ owner hiện có | BE menu ambiguity guard và scoped alarm projection/filters; FE shared task card/dial/type SVG/right drawers, compact headers và closed diagnostics; software receipts ở đầu tài liệu | Actual exact photo/firmware/warranty, vendor alarm completeness, stable command result/fresh config, toàn bộ responsive/pixel parity | Full software regressions + native observations riêng; physical commissioning và đối chiếu đầy đủ ảnh, không suy từ illustration hoặc fixture |
| Model-aware device/native — 07, 13, 16, 26 | BE: importer, catalog 41 profile, 913 decoder trong 3.145 field, plan/validate/decode. FE: tìm/chọn field, source/digest, config/download | 2.232 field bị chặn; dynamic MPPT/pack/lookup/sentinel/derived; model-native write/readback | Đối chiếu từng field/variant, fixtures và exact hardware; không nghiệm thu chỉ vì decode được |
| Local Agent/home energy — 14, 17 | BE: TCP/V5 collector, HA sensor bridge, cùng outbox→inbox→native/mapping; FE chuẩn bị/validate config agent/site | Service/RTU/discovery/reconnect policy/mTLS/managed update; activation mapping còn thiếu | Pilot collection dài hạn, timestamp/unit/source đúng, replay/revoke/recovery và commissioning |
| EMS — 24 | BE hourly EWMA adapt từ SEM; FE baseline 24h hoặc lý do cold-start, không phát lệnh | EMHASS/OpenEMS optimizer, forecast dispatch, EV/load/generator arbitration, offline control | Forecast đánh giá trên holdout + constraints, command engine và acceptance phần cứng |
| Tổng quan/thiết bị — 02–04, 26 | BE quality/freshness/source-pair gating; FE cùng sơ đồ điện có motion, bảng/fullscreen/pause/reduced-motion, route chi tiết | Topology điện được nghiệm thu, nguồn cấp từng tải, chart hoàn chỉnh, mọi responsive state | So với meter/topology thật; QA các chiều và thiếu/cũ/conflict; usability đủ 26 ảnh |
| GW53–54 Điều khiển/EMS/Nhật ký/Thiết bị — existing groups | Perfunction acceptance, readonly gates, compact help/outcomes, parent/port labels, precision/card layout; fair collector rotation and mounted child updates | GoodWe fresh configuration/correlated result/actual safe write+rollback; remaining full-reference/native recapture | GW53 and GW54 scoped software receipts; actual collection health distinct from tool-blocked UI; no hardware or whole-vendor acceptance |
| GW52 UI chung — tất cả26 nhóm /15sidebar | Một app.css/shell; neutral tiers, headings/description, field/table, hai chủ tab underline, native chevrons; So sánh3bước/khóa input cũ khi tải, Report/Schedule/Overview gọn, Device KPI/model/action/weekgrid | Whole-reference pixel/usability, biểu đồ/sơ đồ/map thật và mọi capability/control theo dữ liệu thật | Full UI758pass/8fail được sửa/affected kiểm;38format,122forms/detail,117BE,30comparison+2overlap đạt;346fixture states/874images và16native viewport riêng; không fullsuite-green/hardware claim |
| Core Physics & EMS Engine (Đợt 2) — 24, 08, 16 | BE: `load_predictor.py` (5 mô hình dự báo tải), `tariff_catalogue.py` (catalogue biểu giá đa quốc gia, spot feed, carbon tracker, bill calculator), `thermal_load_manager.py` (bơm nhiệt Carnot COP, bồn nước nóng DHW, mô hình 2R2C tòa nhà, SG-Ready 4 trạng thái, deferrable load scheduler), `phase_balancer.py` (thành phần đối xứng Fortescue, VUF/CUF IEC 61000-4-30, dispatch bất đối xứng 3 pha, zero-export PID, rolling peak demand shaver), `predbat_planner.py` (mô phỏng tiến 24-48h, hurdle rate khấu hao pin, arbitrage biểu giá động, lịch inverter), `genset_controller.py` (state machine máy phát diesel/gas, mô hình tiêu thụ nhiên liệu, chống wet stacking, black-start), `vendor_device_translator.py` (chuyển đổi lệnh EMS neutral sang Modbus FC06/FC16 cho GoodWe, Sungrow, Deye, Huawei, Solis, Growatt), `phase_d_api.py` (REST endpoints). | Tích hợp giao diện trực quan hóa unbalance 3 pha, thermal buffer view và timeline predbat | Thử nghiệm phần cứng thực tế, xác nhận đồng hồ đo công tơ 3 pha và máy phát vật lý |
| Grid Code, Industrial Meters, EV Fleet & Market (Đợt 3) — 24, 02, 14, 08 | BE: `grid_code_regulator.py` (Volt-Watt P(V), Volt-Var Q(V), Freq-Watt P(f), anti-islanding NA003), `smart_meter_driver.py` (driver 6 dòng công tơ 3 pha Eastron SDM630, Chint DTSU666, Carlo Gavazzi EM24, Janitza UMG96, Schneider iEM3000, ABB B23), `ev_fleet_coordinator.py` (Dynamic Load Management DLM, chuyển mạch 1p3p tự động, ngắt pin xe 80% SOC), `market_trader.py` (đấu thầu thị trường điện bán buôn DAM/IDM, phản ứng điều tần FCR sơ cấp). | Widget điều khiển trạm sạc đa cổng, giao diện giám sát 4 góc phần tư công tơ và bidding market | Thử nghiệm kết nối công tơ Modbus thực tế và trạm sạc OCPP |
| Tích hợp sâu Core Engine vào 14 Tab Sidebar (Đợt 4) — 27/09/2026 | BE: Bổ sung endpoints máy phát `/api/genset/evaluate-dispatch`, `/api/genset/black-start-sequence`, mô phỏng nhiệt 2R2C `/api/thermal/building-simulation`, tra cứu 30 hãng Modbus `/api/vendor-translator/supported-brands`. FE: Tích hợp đầy đủ vào 14 tab sidebar: Tab 1 Tổng quan (Grid code & VUF), Tab 3 SLD (phân định 4 ranh giới điện), Tab 6 Điều khiển (biên dịch Modbus FC06/FC16 30 hãng & máy phát Black-Start), Tab 7 Lịch (Predbat 24h & hurdle rate khấu hao), Tab 8 EMS (Quy chuẩn Volt-Watt/Var/Freq/NA003, Fortescue cân bằng pha, SG-Ready nhiệt & EV DLM 1p3p), Tab 9 Dữ liệu (6 công tơ 3 pha & 4 góc phần tư), Tab 11 Báo cáo (Thị trường bán buôn & FCR điều tần), Tab 12 Bảo trì (Chẩn đoán suy giảm cell pin SOH/ΔV). | Mọi chức năng đã nối trực tiếp vào giao diện 14 tab sidebar và kiểm tra cú pháp JS | Nghiệm thu thực tế trên phần cứng hiện trường |

**Sắp xếp sidebar:** Model inspector thuộc Thiết bị; link trong Tổng quan mở cùng module. Config HA/local thuộc Dữ liệu / Local Agent và dẫn tới Mapping, không tạo menu HA riêng. Baseline thuộc Điều phối EMS. Site overview và device monitoring dùng chung energy-flow component. Không nhân bản flow, policy hoặc credential UI theo nguồn dữ liệu.

## Bổ sung Eybond/SmartESS — 24/09/2026

| Ảnh / nhóm | Mã BE mới hoặc sửa | Mã FE và liên kết | Chưa hoàn thành |
|---|---|---|---|
| 13, 21 / Accounts, Bluesun onboarding | DessMonitor/ShineMonitor auth/session, vault, bounded plant→collector→device discovery, native latest; brand tách platform | Bluesun→SmartESS form VI/EN, nền tảng/company key, username trong account table; cùng sidebar/app.css | Live account acceptance, mọi model/OEM, complete onboarding/QR |
| 14 / Sources, collection, sync | Chu kỳ tối thiểu 300 s tại backend/controller; source CONNECTED/STALE/AUTH_REQUIRED; khám phá lại khi restart/check làm mất route | Collection editor cùng giới hạn 300 s, trạng thái đồng bộ lấy đúng field, kỳ polling theo nguồn thật | Source-time contract, model mappings, failover rộng, inventory lớn vượt call budget |
| 07, 26 / Device readings | Giữ title/string value/unit; stable native keys; không đặt timestamp nhận thành timestamp đo | Detail & native readings từ inventory; filter theo brand/platform; bỏ 38°C/0 kW giả và phân biệt Unknown | Phase/MPPT/latency charts, canonical profile/physical acceptance |
| 08, 16, 18 / Control | Không thêm compiler hoặc quyền ghi suy đoán từ đọc cloud thành công | Cùng capability/native groups và lý do chưa hỗ trợ | Native schemas, model controls, order/readback và hardware trial |

Đây là phạm vi code mới có thể kiểm tra, không thay thế các gap trong 26 hàng phía dưới. [Chi tiết contract](eybond-read-integration.md), [kết quả kiểm thử đợt này](eybond-validation-2026-09-24.md).

## Bổ sung Mapping workspace — 25/09/2026

| Phạm vi dự toán / ảnh | Mã hiện có | Phần chưa xây | Điều kiện hoàn thành |
|---|---|---|---|
| Sources/integrations; ảnh 14, liên quan 06/13/17/26 | `data_workspace.py`: context chọn device/binding/agent theo scope, giữ native key/unit/value/time/quality, không trả credentials; kiểm tra dimension/sign; draft/version/digest, mô phỏng không ghi canonical, independent review. `mapping-workspace.js`: một editor VI/EN dùng shared primitives/app.css; create/edit/evidence/simulate/history/review nối API thật | Canonical profiles theo model, trình nghiệm thu/đưa profile vào sử dụng, lifecycle/deployment của profile, đối chiếu native metadata mọi hãng | Hợp đồng source-time/unit/sign theo đúng OEM/model/FW, reviewer độc lập + nghiệm thu vật lý và hồi quy downstream KPI/report/EMS, invalidation khi nguồn/profile đổi |
| Liên kết tài khoản/thiết bị → ánh xạ → dữ liệu; ảnh 14/21 | Context chỉ liệt kê kết nối còn hiệu lực. Duyệt và mô phỏng kiểm tra lại identity, site binding, tài khoản enabled hoặc agent/device membership. Sửa draft sau review tạo phiên bản mới không giữ trạng thái đã duyệt | Tự động migration profile khi đổi firmware; ảnh hưởng trên fleet và báo cáo commissioning | Không dùng bản cũ nếu identity/source khác, lịch sử review truy vết được, không nâng UNVERIFIED thành GOOD chỉ vì bấm duyệt |
| Test/QA đợt này | Test BE nguồn quá hạn/không hợp lệ, đơn vị đổi, duplicate source, nonfinite, revoke account/binding/agent, revision race. Browser create→edit→simulate→history→review→Viewer, VI/EN và dùng một stylesheet | Tài khoản/model thật, load/soak, accessibility và usability toàn 26 ảnh | Kết quả thực thi và lỗi/rerun phải ghi tại [mapping-validation-2026-09-25.md](mapping-validation-2026-09-25.md), không suy hoàn thành từ test được viết |

Luồng editor đã qua 450 test BE trong toàn suite và 13 test browser trong toàn suite trước sửa navigation. QA phát hiện hai hàng tab Data trùng nhau, đã gộp lại và chạy hồi quy navigation riêng; xem kết quả cuối ở báo cáo validation. Phần này không tự kích hoạt profile, không đổi telemetry/KPI/control và không chứng nhận tương thích hãng.

## Ma trận 26 ảnh

Số thứ tự theo 26 ảnh gốc. Ảnh gửi sau `Screenshot 2026-09-13 192858.png` là chuẩn bố cục cập nhật của **ảnh 21**. Các ảnh tổng quan lặp được quy về cùng trang nhà máy; không nhân bản sidebar hoặc command engine.

| Ảnh | Chức năng bắt buộc từ ảnh | BE hiện có và bằng chứng mã | FE hiện có | Thiếu / điều kiện hoàn thành |
|---|---|---|---|---|
| 01 | Fleet, list, site, nhanh, lịch, map, alert, report | `workspaces.py`, `operational_views.py`, management/control/report APIs | Các workspace chung và link chi tiết | **BE+FE một phần**; fleet energy/preset đa hãng còn thiếu. Map nền địa lý đã có ở owner #22; không dùng collage này làm chuẩn style. |
| 02 | Site flow PV/inverter/grid/battery/load/EPS, nhanh, status, weather, equipment, log | Overview có nguồn/scope/null; counter theo kỳ; weather Open-Meteo khi có GPS | 11 khối, flow component dùng chung site/device, bảng/toàn màn hình/motion/reduced-motion, route chi tiết | **Một phần**; đã có motion theo chiều công suất và freshness; chưa topology điện/source-to-load được nghiệm thu, dashboard đa biểu đồ chưa đủ, quick preset chưa triển khai theo model |
| 03 | Site chart, ưu tiên local/cloud, vị trí, trạng thái, cấu hình | Telemetry quality/source, profile, inventory, command engine; shared reported tariff interface with independent currency/clock | Site tabs/data/nguồn/control; tariff/SOC above power/phase, shared cursor and table | **Một phần**; không suy luận flow từ cloud fields chưa xác minh; chưa hợp nhất topology và tất cả KPI |
| 04 | Site 6 KPI, flow, biểu đồ, tổng năng lượng, kết nối | Counter delta và kênh StationReport riêng từ hãng; exact scope, signed units, dated kWh buckets; guarded explicit tariff read, bounded RAM only | 6 KPI fallback có nhãn; two price/SOC and power/phase panels, full day axis and exact-timestamp tooltip/table; missing tariff/expiry states | **Một phần**; actual tariff/power/zone observed; savings/billing, presets, whole-reference/pixel and hardware acceptance remain open |
| 05 | Portfolio/filter/customer/region/source, table/card, map/statistics | Site CRUD/profile, scoped inventory, tọa độ thật | Portfolio/table/card, tìm/lọc, khách hàng; không dựng benchmark | **Một phần**; map đất liền/GPS/zoom đã có ở owner #22; PR/yield benchmarking và nhóm vùng cần bằng chứng/cấu hình hợp lệ. |
| 06 | History ngày/tháng/năm/tổng, nhiều metric/trục, bảng, CSV/XLSX/PDF | Stored samples, time bounds, source ambiguity, export limits  Shared snapshot comparison catalog/query with exact target, metric, period and receipt semantics; | Bảy kênh site kW/%; device/realtime có so sánh hai kênh cùng đơn vị, lọc thời gian/chất lượng, min/max và bảng nguồn; native chưa xác minh opt-in dấu rỗng, không tự gán pha/MPPT  Reports comparison builder/basket/grouped matrix and source-aware unavailable cells; | **Một phần**; thiếu rollup dài hạn, mapping pha/MPPT/latency, zoom/drill-down, PDF riêng, backfill hãng; chưa đủ pixel parity |
| 07 | Device inventory/topology/link/discover/reboot/firmware | Device/binding/integration; capability/native descriptors; catalogue 41 model/913 decoder có provenance | Qualified reported inverter/bank/port relations in shared detail and scoped System diagram hierarchy;  inventory/detail + thư viện model hai cột, nhập thanh ghi theo dòng và cấu hình collector theo field; 15 mục giao thức dẫn tới công cụ thật/thiết bị đã đồng bộ, không còn panel dựng telemetry/session mẫu | **Một phần**; không có universal Modbus scanner; sức khỏe 96/100 và uptime giả đã bỏ; discovery vật lý/OTA chưa xây đủ |
| 08 | Remote control mode/export/SOC/charge/EPS/CT/BMS/generator/grid/raw, readback | Shared preview→confirm→order→readback; scope/idempotency/locks | Thẻ nhóm chức năng gọn, đủ 34 intent theo API, số đo bên phải và shared preview; calculator máy phát/black-start có field trống thay JSON, tách khỏi lệnh thực | **Khung + engine**; chưa nhóm model-specific vận hành đầy đủ; nút khóa hay calculator không chứng minh hỗ trợ |
| 09 | TOU tuần, tariff, reserve, backup/generator/load-priority, simulate/deploy | Schedule CRUD/revision/copy, timezone/DST, compile artifact và rollout preparation | Ma trận trống/đã lưu; click/keyboard/desktop drag, resize bằng pointer/phím 15 phút, hủy kéo bằng Esc; chuyển bằng chọn ô đích trên mobile; copy/undo/revision conflict | **Một phần**; chưa vẽ tự do, kiểm thao tác trên điện thoại vật lý, ROI đã nghiệm thu hoặc universal register translator; không tự triển khai |
| 10 | Alert trend/severity/category/device/filter, diagnostic/playbook | Incident correlation, dedup/order/recovery, trend API, SLA snapshot | 3 chart số đếm thật, bảng 8 cột, detail/filter/assign/triage/note/playbook | **Một phần**; chưa đủ drill-down/group chart như ảnh; decoder alarm/SOP theo model, external notifications chưa nghiệm thu |
| 11 | Command timeline, old/new, ack/readback/verify, filter/export | Journal nối command/audit thật, VERIFIED tách ACK | Bảng 12 cột + detail kể cả trống; loại actor/vendor/source mẫu, giữ số 0 và trạng thái phân trang | **Một phần**; cần nghiệm thu pagination/tìm kiếm toàn lịch sử, export lớn; chưa physical verification |
| 12 | Energy reports, self-use/cost/CO₂/cycles/uptime, PDF/XLSX/email | Actual scoped counter report, immutable CSV/XLSX/HTML artifacts  GW44 scoped plant/device comparison over existing qualified DTOs; | Mixed chart có bật/tắt kênh + bảng, 4 mini-panels kể cả trống, xuất/tải tệp ở cột phải; form kịch bản thị trường thay JSON; Báo cáo trạm/biến tần có phạm vi riêng, ma trận theo ngày/giờ và CSV; Selection, grouped metrics/basket/result, edit/refresh and common chart/detail shortcuts; | **Một phần**; PDF/email và các loại báo cáo bổ sung chưa có; savings/CO₂/cycles/uptime để unknown nếu thiếu mô hình/bằng chứng  Native historical cursor/Total/Average/trend comparison remains open. |
| 13 | Link wizard brand/type/cloud/local, scan, topology, kiểm tra | Chỉ hoàn tất với binding đã quan sát; không tạo SN giả; scan thiếu transport trả lỗi rõ | Bốn bước ở cột trái; platform từ registry + OEM khai báo, tìm thiết bị, panel chi tiết hồ sơ/API thật, source bindings thu gọn, empty/error/late-response fence; không giả sơ đồ điện/online | **Một phần**; QR, physical discovery, topology acceptance, complete guided onboarding còn thiếu; UI chưa nghiệm thu pixel toàn bộ |
| 14 | Data sources/cloud/agent/collection/mapping/diagnostic/sync | Integration state, source policy, collection revisions; scoped mapping-context, version/digest/review; recheck identity + binding/account/agent | Bảng nguồn/agent inbox; model/HA collector editor dùng field trống, register editor theo dòng; mapping author/simulate/version/review giữ owner hiện tại | **BE+FE một phần**; editor mapping đã nối, vẫn chưa có quy trình đưa profile vào production từ UI; health/freshness/failover chưa mọi đường |
| 15 | Site general/tariff/ownership/notification/sources/automation | Merge site config, finite GPS/IANA validation, versioned local drafts; sửa bất nhất làm tròn VND optimizer | Forms chia card; bảng giá 24h thay JSON, hiệu suất %, thời gian Việt Nam → UTC; giữ revision/conflict | **Một phần**; lưu tư vấn không ghi máy; chưa email/SMS/Zalo/push, tariff billing đầy đủ, owner policy granular |
| 16 | Advanced CT/BMS/export/grid/generator/raw/vendor-native + diff | Intent/capability/constraints, evidence and write guards | Nhóm native theo adapter + lý do khóa | **Khung**; model-specific read/edit schemas, enum/unit conversions/readback còn thiếu, không gọi register đoán |
| 17 | Logger/agent/network, IP/RSSI/SIM, Wi-Fi/DHCP, discovery/mTLS/firmware | Enrollment, scoped ingest, sequence/replay, outbox; đọc FC03/04 TCP/V5 theo digest, HA sensor bridge; network metadata quan sát | Bố cục list/configuration/diagram/diagnostics theo ảnh 133208; chọn hồ sơ mạng, hiển thị địa chỉ/baud/parity/DHCP khai báo riêng khỏi số đo; đường nét đứt chỉ nối thiết bị–hồ sơ đã lưu; chứng chỉ/ping/RS485 thiếu dữ liệu giữ unknown | **Một phần**; chưa topology truyền thông được quan sát đầy đủ, agent service, Wi-Fi changes, RTU scan, mTLS, OTA/update/recovery. Không suy online từ enrollment. |
| 18 | Bulk wizard, model compatibility Exact/Partial/Review, dry-run, canary/readback | Shared policy compilation, digest revalidation, rollout/canary/outcomes | Năm bước + ba cột chọn thiết bị/cấu hình/xem bản nháp, không chọn giá trị hộ người dùng; lưu/review/compile/canary theo API thật | **Engine + FE một phần**; kết quả phụ thuộc actual profile; chưa multi-vendor production rollout/scheduler |
| 19 | User/role/site scope, 2FA, vendor accounts, security log | Local users/session revoke, RBAC, vault, scoped keys; five roles | User/filter/role matrix/account/log; shared scope giữ qua reload theo user, mobile drawer + Escape/focus; không mở thêm quyền | **Một phần**; đã sửa role filter/Admin control claim; MFA/SSO/multitenancy chưa xây; Raw Command là permission, không thêm role thứ sáu |
| 20 | Commissioning topology/CT/direction/BMS/control/alarm, evidence/signatures/handover | Six manual check records, handover gate; không unlock hardware | Khung hai cột chọn nhà máy + sáu mục nghiệm thu kể cả chưa chọn nhà máy, nhập bằng chứng và lịch sử chung | **Một phần**; không tự PASS điện trở/điện áp/tần số; thiếu electrical tests, signature/file storage, physical acceptance |
| 21 | Vendor accounts + diagnostic inspector + cert/key/vault, mẫu UI bắt buộc | Accounts/check/sync/vault/keys; Deye managed app; SEMS+ auth/typed discovery/native read cùng GoodWe plugin, unknown connectivity, revision/session/CSRF guards | Table/inspector; separate Deye/SEMS+ dialogs, consent/server selection/password clearing/autofill separation; preflight, check and global-sync scope confirmation | **BE+FE một phần**; Q1 read-only connector trial ready, live acceptance pending; org-admin-only; Deye customer grants, SEMS+ source timestamps/unit/sign/history/alarms, pixel/usability, cert mTLS still open |
| 22 | Fleet geographic map/satellite/cluster/filter/site summary/maintenance links | Finite GPS, regional groups, haversine; global-admin map config and encrypted key | Google selected-plant street/satellite embed through provider interface; offline optional; responsive list/detail/filter; missing GPS explicit | **Một phần**; Google real-key/referrer verification pending; no fleet multi-marker UX or province boundaries. |
| 23 | Health/work orders/firmware/calendar | Observation health, work plan versions, execution/evidence/time, independent review | Work orders/plans/service calendar/health; linked incident | **Luồng nội bộ đã kiểm tra, vẫn thiếu sản phẩm**; vật tư/SLA dịch vụ/file attachments/real OTA/compatibility/rollback chưa đủ |
| 24 | EMS trigger/condition/action, bounds, simulate/activate/log | Deterministic evaluation, quality/unit/freshness, monitor hold/notify, saved drafts; hourly baseline từ lịch sử đủ điều kiện | Danh sách–chi tiết–chạy thử ba cột; editor chọn metric thật và schema hành động từ đúng thiết bị; ngưỡng trống, enum/nested fields, fence response cũ, giữ nguyên tham số cũ không render được; giải thích dry-run thay JSON | **Một phần**; physical dispatch disabled; OR/nested conditions khác nested parameter fields và chưa triển khai; forecast dispatch, conflict/hysteresis/offline, pixel acceptance còn mở. |
| 25 | Incident detail/assignment/ack/workorder/note/timeline/SLA/escalation | Persisted correlation/revision/history, SLA snapshot, playbook versions, jobs; physical equipment-state/date/search/list/summary/CSV cùng scope | Create→respond→note→timeline→workorder qua shared right drawer; table primary, source/filters/analytics/SLA đóng sẵn; workflow không giả recovery | **Luồng nội bộ đã kiểm tra**; thiếu channels escalation thật, vendor-specific causes, evidence attachments and service SLA |
| 26 | Device realtime energy/phase/string/battery/latency charts, status/native params | Latest source-aware metrics, DeviceReport riêng inverter AC/DC/rated/temperature + 5 kỳ điện năng; native fields; shared collector manual refresh | Original type SVG + physical kW dial, compact header/cadence, allowlisted metadata right panel; monitor/dialog nhận scoped stream ngay khi có bản nhận, có fallback 15s và giữ nguyên kỳ/bộ lọc; current-period chart dùng optional shared cadence và cache 60s, past period manual; nút đọc mới; bảng gốc/flow/chart có kiểm chất lượng  Common comparison shortcut preserves exact selected equipment; explicit nested battery disclosure, own SOC/reported kW, shared child detail and localized battery labels; common explicit operating-mode and configured-mode/TOU readers in Control/detail; | **Một phần**; SEMS+ thu thập tối thiểu 60s không phải realtime từng giây; history/MPPT/runtime, local/BMS and electrical battery mapping, native controls và pixel/hardware acceptance còn mở. |

Tên module là bằng chứng vị trí mã, không là bằng chứng hoàn thành. Regression tests nằm trong `tests/test_*workspace*.py`, các test adapter, `tests/test_incident_center.py`, `tests/test_maintenance_execution.py`, `tests/test_schedule_planning.py`, `ui_tests/`.

## Kết luận cấu trúc sidebar: 15 mục, một nơi sở hữu mỗi chức năng

Hash hiện tại có dạng `#page/section/tab`. Label giao diện tách khỏi tên kỹ thuật. Một site được chọn là **phạm vi**, không tạo một bộ sidebar khác. `Nhà máy` quản lý tài sản/khách hàng; `Hệ thống` chỉ topology/SLD, không lặp site CRUD. Các subtab dưới đây là hợp đồng bố trí đích; cột trạng thái phân biệt phần đã nối và phần còn thiếu.

| Sidebar / route chuẩn | Phải hiển thị / subtab sở hữu | Liên kết chung và tình trạng |
|---|---|---|
| Tổng quan `#overview/main` | Fleet summary; theo site: Overview, Data, Equipment, Control, Schedule/TOU, Alerts, Journal, Diagnostics, Reports, Network | API scoped/unknown; calculator grid-code là tư vấn, không là chứng nhận tuân thủ. |
| Nhà máy `#plants/main` | Portfolio list/card, khách hàng, vùng, thêm nhà máy, benchmarking, tài sản khai báo | Danh sách/API thật; thiếu bằng chứng không dựng PR/yield hoặc nguồn điện. |
| Hệ thống / SLD `#topology/main` | Quan hệ inverter–meter–battery–load–logger; ranh giới đo và tài sản | Graph/bảng theo record, tên/nhóm chung và exact targets; power/SOC hết hạn theo source clock. Chỉ cạnh được khai báo, không suy dây điện/hướng công suất; electrical topology chưa nghiệm thu. |
| Bản đồ `#plants/map` | Bộ lọc, bản đồ đất liền/GPS, pan/zoom/fit, list/detail, deep links | Admin chọn Google/OSM; fallback ngoại tuyến được ghi đúng nguồn, không tự geocode. Số đo hết hạn không reset filter/camera. Google tiles thật và clustering nhiều trạm vẫn chưa nghiệm thu. |
| Thiết bị `#devices/main` | Inventory, detail/monitoring/type illustration/kW dial, metadata side panel, model inspection, native parameters, health, firmware, protocol tools | 41 model catalogue là bằng chứng cộng đồng, không universal support; 15 protocol mục dẫn công cụ thật, không fake telemetry. |
| Điều khiển `#operations/main/control` | Site/device, nhóm intent, BMS/TOU/CT/export/generator/grid/native, preview/confirm/readback; rollout | Main/detail dùng chung task card và preview path, exact/hardware capability gates; không tuyên bố FC06/FC16 mọi hãng hoặc điều độ máy phát đã hoạt động thực. |
| Lịch / TOU `#operations/main/schedules` | Weekly editor/resize/move/copy/undo, tariff reference, compile, prepare rollout | Lịch trống vẫn có ma trận; pointer/keyboard resize và chọn ô đích dùng chung editor; simulation/compile không tự triển khai hay chứng minh scheduler thực địa. |
| Điều phối EMS `#operations/main/rules` | Rules/conditions/actions, simulation, monitoring; calculators grid/phase/thermal/EV/generator | Shared rule-editor.js cho các nút tạo/sửa; điều kiện AND/metric thật/ngưỡng trống; physical dispatch, nested rules và parity đầy đủ còn mở. |
| Dữ liệu & kết nối `#reports/main` | Overview, Sources, Cloud accounts, Local Agent, Collection, Mapping, Diagnostics, Sync, Telemetry, Meters | Collection/model/HA theo field, mapping review; meter decoder không là live scan/commissioned meter. |
| Cảnh báo `#incidents/main` | Lọc nhà máy và hãng dùng chung cho danh sách, thống kê và CSV. Physical-state/date/search/filter/list; explicit shared detail drawer, assign/triage, notes/timeline, playbook, closed analytics/SLA, linked jobs | Workflow nội bộ tách trạng thái thiết bị; danh mục lỗi/SOP không chứng minh vendor alarms đã được ingest. |
| Báo cáo `#reports/center`, `#reports/station-report`, `#reports/inverter-report`, `#reports/analytics`, `#reports/comparison` | Station and inverter sheets, pinned metrics, source-time CSV and ZIP per inverter, native SVE 5-minute report, private schedules for closed periods, verified analysis/export and grouped snapshot comparison | Shared DTOs, per-cell units/time/expiry, Viewer scope; CSV/XLSX/HTML. Historical cursor/totals/averages, PDF/email and actual market transactions remain open. |
| Bảo trì `#incidents/health`, `#incidents/pv-review`, `#incidents/battery-review`, `#incidents/service` | Health, work orders, plans, firmware, MPPT history, per-battery readings and vendor warranty lookup | I–V scan and module configuration, battery cell consistency, vendor after-sales and hardware OTA remain open. |
| Nhật ký `#operations/main/journal` | Commands/readback, sync, hash audit; realtime device monitoring | Nhật ký engine từ record; optional vendor-history nằm trong một disclosure, chỉ đọc khi yêu cầu, không giữ payload/suy thành công. Scoped first-page vendor history đã đọc được sau sửa missing timespan (GW-41); không tương đương command result. Pha/MPPT/latency mapping và command-result acceptance vẫn mở. |
| Người dùng `#settings/main/users` | Danh sách và bảng quyền xếp dọc toàn chiều rộng. Có tìm kiếm, bộ lọc, cuộn bảng và nhãn trợ năng cho quyền | Local RBAC năm vai trò; chưa MFA/SSO/customer tenancy. Giữ scope qua reload theo user. |
| Cài đặt & Hãng `#settings/main/connections` | Vendor accounts, Site/general/tariff/ownership, notification/source policy, linking, API keys/evidence | Bố cục ảnh 21; Deye managed app/user dialogs; preflight, platform guide, diagnostics và global-sync confirmation cùng owner; live/customer grants và GoodWe SEMS+ chưa nghiệm thu. |

Các routes tắt trong card phải giữ site scope và dẫn đến cùng chức năng sở hữu. Không thêm CSS riêng theo route; shared primitives và `static/app.css` sở hữu mọi layout/typography/semantic state. Account route tuân bố cục ảnh 21. VI/EN đã có cơ chế chung nhưng còn nhãn kỹ thuật/translation cần trau chuốt.

## Site → Tổng quan: 11 khối phải bao phủ

| Khối | Trạng thái hiện tại | Còn thiếu |
|---|---|---|
| Sơ đồ realtime | Scoped plant and inverter hubs for PV, battery, grid, load and EPS. GoodWe HK reported edges. Current SVE port readings and same-device chart with native calendar. | SVE source-to-destination edges, meter allocation and exact hardware topology. Validate more devices and variants. |
| Điều khiển nhanh | Preset names và route tới shared device control | Chuyển preset thành exact model intents, preview/diff và apply sau acceptance |
| Trạng thái nhà máy | Today/month/year counters; lifetime unknown khi không có nguồn | Kỳ tùy chọn/tổng/bộ chart ngay trong khối; current data không chứng minh toàn site khỏe |
| Sản lượng & tiêu thụ | Bảng kỳ từ counter; link actual timeseries chart | Multi-series chart đồng kỳ, coverage và nhiều meter boundary |
| Tỉ lệ tự dùng | Trường nullable; không mặc định 78%/65% | Energy accounting xác minh battery/grid/meter, không suy từ PV đơn lẻ |
| Thời tiết & dự báo | GPS→Open-Meteo/cache/stale metadata; chart forecast có nguồn | Vendor weather priority, malformed response tests sâu, commercial deployment terms/config |
| Thiết bị hệ thống | Actual scoped devices, status/detail links | Model-specific icons/topology/phase strings và stale freshness nhất quán |
| Kết nối & nguồn | Enrollment phân biệt online; integration metadata/unknown | Agent heartbeat, measurements latency, authority/failover ở tất cả view |
| Cảnh báo gần đây | Persisted incidents→center | Trend/widgets và live vendor decoder completeness |
| Nhật ký điều khiển | Persisted commands→journal, không suy ACK thành verified | Actor/readback diff/large history ngay card và trạng thái nhất quán |
| Vị trí & thông tin | GPS/address/customer/timezone/capacity thật; links map/edit/diagnostics | Mini-basemap, ảnh site uploads, owner metadata |

## Phạm vi dự toán → mã hiện có → phần chưa xây → điều kiện hoàn thành

Các khoảng kLOC dưới đây là **dự toán tham khảo do chủ dự án đưa ra**, không là target phải viết đủ dòng. Các khối overlap, không cộng lại để báo tổng. BE/FE thực đo ở mục inventory bên dưới. Một module có một file không tương đương đạt toàn bộ dự toán.

| Phạm vi dự toán (BE / FE kLOC) | Mã hiện có | Phần chưa xây hoặc chưa nối | Điều kiện hoàn thành có thể kiểm chứng |
|---|---|---|---|
| Domain/API/site/device 10–18 / 4–7 | Domain models, SQLite entities, scoped CRUD, topology records | Schema migrations dài hạn, tenant/org/customer lifecycle sâu, electrical topology | Migration/recovery, isolation, referential integrity, CRUD+link E2E và topology acceptance |
| Auth/RBAC/secrets 7–12 / 5–8 | Local password/session/CSRF, 5 roles, vault, scoped API keys, revoke | MFA/SSO/tenant boundary, key rotation/backup UI, trusted external audit | Auth failure/revoke/concurrent reads passed; tenant/adversarial tests; restore/rotation diễn tập |
| Dashboard/site 4–7 / 8–14 | Operational read model, 11 site blocks, period counter, weather service, shared flow có motion/freshness | Full energy accounting, verified topology/source-to-load attribution, multi-axis charts, preset acceptance | Reconcile with site meter/counter and all missing states; 26 reference visual/usability acceptance |
| Telemetry/WS 8–14 / 5–9 | Poll clients, normalized samples/provenance, quality/source policy, scoped WS/invalidation | Production fanout/storage/backfill, broad exact profiles, clock/failover acceptance | Long-running ingest/reconnect/load tests and live profile comparison with vendor UI |
| History/analytics 6–10 / 7–12 | Bounded stored points, seven-channel power/SOC chart, device-aware same-unit comparison, time/quality filters, native opt-in, source table, four empty/observed mini-charts, counter/reset/coverage analysis, export | Durable years of rollup, query/downsample, exact phase/MPPT/latency mapping, zoom/drill-down, cloud backfill | No mixed unit/source/device series; unknown/native labels remain honest; known energy baselines, gaps/reset/rollover, timezone periods and scalable export; visual and accessibility acceptance |
| Device management 5–9 / 6–11 | Discovered IDs/bindings/inventory; shared DeviceReport with per-inverter AC/DC/rated/temperature, power at native ports, battery 1 and period energy panel; scoped unit/identity checks | QR/scan, identity reconciliation, battery topology, MPPT/runtime history, guided connection and pixel acceptance | Each report matches its own serial, no station/device mixing; scoped read/revoke, unit/null/zero and responsive checks plus live observation |
| Remote engine 10–18 / 8–14 | Intent/capability/preview/confirm/locks/idempotency/readback/quarantine | Most model write mappings/translators, hardware commissioning | Exact account/model/logger/FW identity + accepted range/unit + physical readback + failure recovery |
| Advanced/native 5–10 / 8–15 | Native groups/evidence/catalog, unknown reasons; blank typed generator/black-start advisory forms | Real field read/write schemas for CT/BMS/grid/ATS/generator, per-model screens; advisory forms are not device read/write editors | Compare each field/enum/scale with native API and device; reviewed independent sensitive gates |
| TOU 5–9 / 5–9 | Versioned schedules, empty/saved matrix, click/keyboard/desktop drag/copy/undo; pointer/keyboard resize and mobile-friendly choose-destination move; validation/compile/source digest/prepare rollout | Freehand painting, physical touch-device acceptance, per-vendor semantics/slot limits, unattended job execution | Resize/cancel/overlap/undo roundtrip; full week/DST/concurrent revisions pass; hardware schedule readback matches intent |
| EMS 8–16 / 7–12 | Conditions/actions evaluator, monitor hold/notify; three-column directory/inspector/dry-run; observed conditions, device capability schemas, blank targets, stale-response fences and lossless unchanged legacy parameters | Nested/OR conditions and full mock parity, production optimizer, hysteresis/conflict arbitration, weather/tariff dispatch, offline policy | Real draft create/edit, exact field schema and unchanged legacy preservation; explicit zero/boolean; scenario failovers and field acceptance; no preset/JSON-input dependency |
| Bulk 6–12 / 4–8 | Five-stage guide, blank three-column equipment/settings/review editor, actual draft persistence, canary/compatibility/cancel/outcomes | Complete multi-vendor profiles, distributed rollout worker/rate budget; complex action bundles in one editor | Blank/invalid/zero-value draft tested without commands; partial/unknown outcomes isolated; per-device authority; recover interrupted rollout |
| Sources/integrations 6–10 / 7–12 | Account/grants/check/sync; Deye managed app; experimental SEMS+ auth/typed discovery/native read and tri-state connectivity; separate credential form with consent; collection/source/mapping policies | SEMS+ live regional/time/unit/sign contract and partial-read recovery; Solis OAuth reconciliation, customer self-service/tenancy, Deye cross-customer grants; canonical profiles/history/alarm/failover; visual density | Credential→discovery→binding→telemetry→incident/report verified per ecosystem; synthetic checks do not prove live acceptance; UI error/reconnect/mobile, pixel and actual grants separately recorded |
| Commissioning 5–9 / 6–10 | Manual check/evidence text, six-check handover gate; two-column chooser/checklist visible before selecting a site | Electrical procedures, measurements integration, uploads/signatures | Recorded real test procedure/outcome reviewed; never auto-unlock from self-attested PASS |
| Incidents 6–11 / 7–12 | Dedup/out-of-order/recovery, 3 actual-count charts, full-width list, triage/assign/notes/history, SLA, versioned playbook/jobs | Remaining chart/drill-down parity, actual vendor alarm decoders/playbooks, external escalation channels/files | Alarm fixture→incident→assignment→job→recovery→close; channels independently observed |
| Maintenance/OTA 5–10 / 6–10 | Work plans, execution/results/time/void/review, health from observations | Parts/service contracts/uploads; firmware package verification/compatibility/transfer/rollback | Independent review plus actual OTA lab fail/recovery trials on exact hardware |
| Reports 5–9 / 5–9 | Scoped CSV/XLSX/HTML artifacts, main/mini charts from API, legend/table interactions, archive downloads, explicit non-JSON advisory market inputs  GW44 shared bounded comparison catalog/query + builder/basket/result and chart/detail shortcuts. | PDF/email, scheduled report runs and delivery, tariffs/CO₂ assumptions, signed customer reports  Native interval cursor/Total/Average/trends remain unbuilt. | Reproduce report from source set; correct scope and saved bytes; actual delivery receipt |
| Audit/journal 5–8 / 4–7 | Hash-linked append-only local DB audit, command state history | External anchoring, retention/search/export at scale | Tamper/recovery check and immutable external checkpoint; all commands traced to authorization |
| Map/fleet 3–6 / 5–9 | Public-domain Natural Earth land geometry, Mercator projection, actual finite GPS, pan/zoom/fit, keyboard markers, filters/list/detail; provenance recorded | Detailed street/satellite maps, boundary data, marker-cluster interaction; antimeridian/polar UX | No invented pins; invalid GPS, zoom persistence, filter and retry browser checks; geography/attribution review at supported zoom levels |
| Settings 5–8 / 7–11 | Local settings/ownership/source/notification drafts and adapters forms | Granular ownership, delivery integrations, versioned tariff rules | Configuration produces real downstream effect or explicitly remains draft, with audit/revert |
| Shared UI 1–3 / 10–18 | Single shell/sidebar/app.css, reusable forms/tables/dialogs, VI/EN; scope persistence, mobile drawer/Escape/focus, empty tables, preserve drafts against live refresh, retry; shared rule/platform guides | Component cleanup, comprehensive assistive-technology/contrast/translation review and pixel/usability acceptance | 84 isolated browser contracts; 31 empty-installation routes; previous wide sweep plus 12 new VI/EN states and 430px checks; not exhaustive action or pixel acceptance |
| 8 vendor platforms 65–115 / 35–68; Bluesun profile extra | Eight cloud read paths of different depth, including Eybond platform/session/collector/native read; profile/registry; Deye-only guarded compiler | Eybond source time/canonical mapping/history/alarm/control, incremental inventory; complete vendor-native maps and OEM acceptance | Contract + field evidence + live account/device acceptance per variant; cannot certify by logo |
| Site Agent 20–35 BE | Token enrollment/ingest, sequence/replay, SQLite outbox, model FC03/04 TCP/V5 và HA bridge; 41 community profile | Service install/discovery, RTU và full model TCP suite, mTLS/rotations, reconnect/backfill/update/diagnostics | Prolonged offline→reconnect/replay/load test, cert/revoke/update drills and site hardware trial |
| Tests/simulator/E2E 175–315 combined | BE contracts/workflows and isolated browser simulator; inventory below | Large model/error fixture corpus, HIL, soak/load/security/accessibility/visual acceptance | Trace each acceptance criterion to executable check and actual observed evidence |
| Infra/migrations/scripts 15–25 | Package/build, controller CLI, dev scripts, source inventory | Production deploy/HA/tenant observability/backup restore/migrations/oncall | Install/upgrade/restore/runbook and workload SLO verified in target environment |

### Vì sao code nhỏ hơn dự toán nhiều lần?

**Vì hiện còn thiếu phần lớn độ sâu của sản phẩm trưởng thành.** Reuse có giảm trùng lặp, nhưng không giải thích được toàn bộ chênh lệch. Frontend hiện là JavaScript ES modules, không phải React/TypeScript theo giả định dự toán. Storage/controller đơn tiến trình và tập workflow hẹp cũng nhỏ hơn kiến trúc SaaS/SCADA dài hạn.

Bảng dự toán 400k–630k production bao gồm nhiều model/hãng, native-control, đầy đủ agent, vận hành offline, optimizer, OTA, tenancy, long-term telemetry, reports/delivery, và UI 55–75 screen/state. Repo chưa có phần lớn các lớp đó. Có catalog/nút/form/API alias không đồng nghĩa triển khai chúng. Xóa code dựng dữ liệu hoặc compiler đoán có thể làm LOC giảm nhưng làm kết luận đúng hơn.

Không thể dùng `LOC hiện có / LOC dự toán` làm % hoàn thành; cũng không thể dùng “kiến trúc sạch” để kết luận đã làm xong. Chỉ đóng một mục khi đủ điều kiện ở cột cuối, có BE/FE liên kết, test tương ứng và bằng chứng cần thiết.

## Liên kết chức năng đã kiểm tra và ranh giới

1. Cloud account → adapter → discovery → device binding → telemetry/native provenance → mapping/quality/source → chart/report. Discovery/latest có contract theo từng hãng; shipping canonical profiles/backfill chưa đầy đủ. Editor mapping đã nối tới native observations và version/review service; approved draft vẫn không phải commissioned profile và không thay dữ liệu vận hành.
2. Device intent → capability → preview/diff → confirmation → serialize/idempotency → send/order → readback → journal. ACK không phải VERIFIED; UNKNOWN_OUTCOME không tự retry ghi. Chưa chứng minh hardware acceptance.
3. Schedule revision → compile/capability report → source digest recheck → rollout/canary → per-device outcomes. Lịch đổi hoặc profile bị thu hồi phải vô hiệu kế hoạch cũ. Không có universal slot/register mapping.
4. Native alarm → normalized alarm observation → correlation/dedup/order → incident → response/note/playbook → work order → execution/time → independent review → close. Core có test; vendor alarm decoding/delivery còn thiếu.
5. Site/profile/source policy → all relevant views. Đã bỏ các alias ghi không gắn engine và dữ liệu hardcode; topology reconciliation/source selection mọi metric vẫn cần mở rộng.

## Kiểm thử và QA

Baseline 27/09 từng tham chiếu `legacy-validation-2026-09-27.md` cho browser/CSS/flow desktop/mobile; file hiện không có trong checkout nên cần đối chiếu lại bằng chứng. Các bản dưới đây giữ số liệu snapshot cũ; checkpoint hiện tại ở đầu tài liệu.

Kết quả tổng hợp cuối được ghi trong [audit-validation-2026-09-23.md](audit-validation-2026-09-23.md). Các lỗi phát hiện được sửa rồi chỉ chạy lại kiểm tra bị ảnh hưởng; không coi lần chạy trước sửa là kiểm thử bản cuối. Không dùng tài khoản/thiết bị thật trong suite này.

Đợt Eybond bổ sung: full BE 429 pass/3 fail; sau sửa, 73 ca thuộc nhóm bị ảnh hưởng đều pass. Full browser 10 pass/1 fail; sửa selector test rồi ca đó pass. Ruff/28 module JS qua. Chi tiết, log và giới hạn QA nằm tại [eybond-validation-2026-09-24.md](eybond-validation-2026-09-24.md), không cộng số ca rerun vào tổng suite.

Đợt Mapping 25/09: xem [mapping-validation-2026-09-25.md](mapping-validation-2026-09-25.md). Full BE **450 passed**; full browser **13 passed** trước sửa tab theo QA. Gộp điều hướng Data về một hàng tab dùng chung; hồi quy riêng ghi trong validation. Số test không được cộng qua các lần chạy.

Screenshots local QA: `work/qa-audit/accounts-vi.png`, `site-overview.png`, ảnh alert mobile và work-order workflow. Đã xem trực tiếp các ảnh đại diện: chung sidebar/styles; account layout theo cấu trúc ảnh 21, có Bluesun/Eybond; các trường unknown không tô thành thành công. Còn khoảng cách UI: tổng quan quá dọc, topology điện/phân bổ nguồn→tải chưa đầy đủ, một số bảng ở độ rộng nhỏ chưa tối ưu. Đợt 27/09 đã bổ sung flow có motion và sửa CSS toàn cục; ảnh mới được ghi trong validation mới. Không kết luận khớp 100% 26 ảnh.


<!-- actual-code-inventory:start -->
## Số dòng thực tế có thể đo lại

Đo lúc **2026-11-29T10:01:28.689979+00:00** trên working tree, gồm code chưa commit.

| Nhóm | Số file | Dòng vật lý | Dòng không trống |
|---|---:|---:|---:|
| Backend Python | 202 | 67,977 | 59,880 |
| Frontend JavaScript | 114 | 31,579 | 30,695 |
| Frontend CSS / HTML | 2 | 13,213 | 12,410 |
| Test BE / simulator / fixture | 215 | 52,364 | 44,984 |
| Test UI / browser fixture | 140 | 27,555 | 25,101 |
| Scripts tự viết | 5 | 693 | 631 |
| **Tổng FE (JS + CSS/HTML)** | **116** | **44,792** | **43,105** |
| **Tổng code ứng dụng BE + FE** | **318** | **112,769** | **102,985** |
| **Tổng test / simulator / fixture** | **355** | **79,919** | **70,085** |
| **Tổng code ứng dụng + test + scripts** | **678** | **193,381** | **173,701** |

Phương pháp: đếm dòng vật lý (gồm comment và dòng trống), đồng thời công bố số dòng không trống. Không phải semantic SLOC. Không tính dependency, môi trường ảo, lock, generated, assets/ảnh, JSON hợp đồng, tài liệu, build output hoặc cache. Nhóm simulator/fixture không được tính vào production. Không cộng các dòng tổng lần nữa.

Đo lại bằng `python scripts/measure_code.py --update-doc`; lệnh chỉ đọc source và cập nhật báo cáo, không chạy test, build, QA hoặc gọi thiết bị.

Danh sách từng file và số dòng nằm trong [code-inventory.json](evidence/code-inventory.json). LOC phản ánh kích thước mã, không chứng minh workflow đúng, hoàn thiện UI hoặc nghiệm thu phần cứng.
<!-- actual-code-inventory:end -->
