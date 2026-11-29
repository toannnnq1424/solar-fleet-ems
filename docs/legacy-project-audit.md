## EVCC Senergy hybrid source review · 11 November 2026

Inspected before_project/evcc-master/templates/definition/meter/senergy-hybrid.yaml,
including grid/PV/battery reads and the complete normal/hold/charge sequence.
Local file SHA-256 228dd1f16b61d90324ff14becc547f20900b2c975e426280993dac7432578046
matches upstream commit 879639555808d6b001617f3d7403f9560087daa1. Inspected the
MIT base license. No template source was copied or run in SolarOne.

Reuse disposition is a protocol and sequencing reference until SVE confirms
HB-SVE 1P/6K Plus register/firmware compatibility. The template lists Senergy
Hybrid and Strong Energy Alfred 10. Its multi-write mode transitions require
baseline/rollback treatment in SolarOne's existing command engine. The SVE cloud
portal is a separate integration transport. [Plan and source](sve-monitoring-integration-plan-vi.md).

## GW75 minute report reuse check · 11 November 2026

Reopened the installed `pygoodwe-main/pygoodwe/__init__.py` power export and
monthly report methods and `ioBroker.goodwe-sems-main/lib/semsApi.js` Classic
SEMS transport. Both are previously recorded MIT projects. The export
follows the Classic asynchronous file path and the monthly reader returns
station aggregates. Neither supplies the observed HK SEMS+ inverter minute
report contract. No source or runtime dependency was adopted in GW75.
[Scoped SEMS+ evidence](evidence/goodwe-gw75-operation-report-2026-11-11.md)

## GW60 /28Oct — focused cloud-control cross-check

[Inspected paths, current pins and negative scope](evidence/goodwe-cloud-control-delta-2026-10-28.md)
cover the existing before_project pygoodwe/ioBroker cloud request/error code and
the maintained upstream SEMS+ samples. The action audit additionally reopened
local GoodWe read_setting/write_setting/set_operation_mode implementations and
existing integration dispositions. No new compatible acquisition/result producer
was found in that bounded scope; no local-register-to-cloud semantics were
transferred and no new project was executed or integrated by this pass. This is
not completion of the whole before_project collection audit.

## 27 October — GW56 acquisition-generation consumer

> Historical internal build. Public SolarOne uses the independent ownership
> tracker and excludes the local Predbat source copy. [Current notices](../THIRD_PARTY_NOTICES.md).

The existing pinned Predbat ControlLedger remains byte-identical. SolarOne's
wrapper now separates reviewed process-local acquisition generations from device
clock generations, retaining strict current-read/ownership gates. This completes
shared-engine work recommended by the GW42 reuse review; no GoodWe native proof
producer, new transport/library/source fork, physical write, source entitlement
or whole-collection adoption is asserted. Full3961BE then341affectedBE passed;
[GW56 receipt](evidence/configuration-acquisition-2026-10-27.md).

## 25 October — GW49 mode-control reuse check

Reopened goodwe-master/goodwe/et.py set_operation_mode and batpred-main/apps/
predbat/inverter.py _poll_after_write/write_and_poll_value. ET register mode
changes have additional family-specific writes; Predbat HA feedback/retry/coercion
is not a SEMS+ named-switch result/fresh acquisition contract. Existing adopted
driver, ledger and shared polling owners remain; this batch composes the existing
reviewed compiler/transport/form instead of adding another client. Candidate TOU
switch and UI test sources have fullBE3887 plus affected85BE/123UI receipts; fullUI findings/corrections are retained in GW49 evidence. No new fork/dependency,
production mapping or blanket before_project integration claim.

GW48/25Oct: ioBroker SEMS telemetry/local ET mode blocks reopened against the
existing cloud client composition. Local codes, serial suffixes and vendor port
numbers do not prove cloud batIndex/virtual-target or correlated control results.
Existing signed transport/guards, relationship qualification, CSV/workbook helpers
and equipment labels reused. Independent V3 named-mode projection; no duplicate
runtime/new dependency/source transplant. Existing adopted modules and user-reported
Predbat rights remain. [Receipt](evidence/goodwe-mode-hierarchy-exports-2026-10-25.md).

GW47/25Oct: reopened ioBroker SEMS telemetry and local ET mode sensors at35187.
Those contracts do not identify cloud named INVCurrentWorkMode or command result.
Reused the existing signed transport/auth/budgets/serialization/read-context;
independent bounded decoder +optional common report/UI, no duplicate runtime or
new source transplant. [Receipt](evidence/goodwe-operating-mode-tasks-2026-10-25.md).
Existing whole-collection adoption assessment and Predbat entitlement remain.

# Rà soát và tái sử dụng before_project — 27/09/2026

GW46/25Oct reopened ioBroker `lib/semsApi.js` relatedDevices/own BAT_SYS telemetry
and goodwe-master `goodwe/et.py` separate battery/battery2 sensor blocks. Reused
the existing signed cloud transport and common discovery/receipt interfaces;
no new runtime/client or source fork. Local register offsets cannot establish
cloud ports or batIndex, and discovery soc/pbat lacks the own unit-bearing
telemetry contract. The new independent explicit relationship decoder and
per-child reported projection are documented in
[GW46](evidence/goodwe-related-equipment-2026-10-25.md). Existing whole-collection
adoption dispositions, notices and user-reported Predbat entitlement remain.

GW-45 /25/10: reviewed VPP tariff/component composition (including export-to-import
fallback), Predbat rate replication candidates and ioBroker SEMS transport against
the existing collection assessment. Billing/generated rates cannot be labelled
independent vendor price observations. Reused SolarOne's shared transport/scope/
history guards; independently mapped the official price-chart contract behind
TariffReport/StationTariffReader. No new fork/runtime/dependency; earlier adopted
driver/ControlLedger/EMHASS modules remain. Current SDK success/auth-replay and
getter-unwrapping limits were reviewed, without granting hardware confirmation.
[Scoped findings and pins](evidence/goodwe-tariff-panels-2026-10-25.md).

GW-42 /24/10: reopened actual GoodWe ET selected-setting/protocol/write methods,
Predbat feedback/cancellation boundaries and current SEMS stable/prerelease
getter/setter fixtures. Two [local](evidence/goodwe-control-reuse-2026-10-24.md) /
[cloud](evidence/goodwe-sems-result-research-2026-10-24.md) assessments preserve
file hashes and limitations. Shared synchronous receipt support and corrected
UDP API/startup/poller routing are implemented independently behind existing
interfaces. No new fork or dependency; existing driver/Predbat/EMHASS adoption
remains. Cloud success/optimistic input echo and unchanged upstream validators
are not hardware proof. Whole-collection dispositions below remain scoped to
their recorded inspected paths, not an assertion every module is integrated.

GW-41 /24/10: reopened ioBroker.goodwe-sems-main/lib/semsApi.js signing and
failure handling. Reused the existing signed transport; did not adopt raw
response logging or message-regex login/retry. The actual missing-timespan
history defect was corrected against the current official caller/dictionary,
not by adding a second client or serial-specific branches. No new source fork
or dependency in this batch; [receipt](evidence/goodwe-failure-diagnostics-2026-10-24.md).

## Tích hợp source/library và rà lại toàn collection — 23/10/2026

User cho phép fork source và dùng như thư viện nội bộ, đồng thời yêu cầu khai
thác toàn collection. Quyền này đã ghi AGENTS.md. Đã quét đủ **30/30 dự án,
24.226 file**, đối chiếu **43/43 selected source pins** khớp; receipt
[30-project scan](evidence/before-project-reuse-2026-10-23.json). Đây là đối chiếu
byte/provenance, không phải đã nghiệm thu ngữ nghĩa mọi file.

- **Predbat:** đã adopt nguyên module `ControlLedger` làm thư viện source nội bộ,
  ghim SHA256 và giữ header/license. Shared command engine chỉ cấp ownership sau
  VERIFIED readback, so với cấu hình mới hơn cùng binding, ghi audit khi thay đổi.
  Không nhập HA runtime, sensor-state write hoặc vòng retry của inverter.py.
- **GoodWe:** dependency `goodwe==0.4.10` đã cài trong môi trường hiện tại; kiểm
  adapter với decoder ET thật và protocol frame synthetic, chặn mọi socket.
  SEMS+ cloud và local library là hai transport riêng.
- **EMHASS:** đã tách kernel hiệu chỉnh slot dự báo đầu tiên từ get_mix_forecast
  thành module MIT, nối vào forecast-baseline và checkbox EMS hiện có. Chỉ áp
  dụng tải W mới, cùng thiết bị/binding/giờ; phần solver lớn vẫn đang mở.
- **SEM community / ha-solarman / Glance register catalogue / Sungrow HA:** đã
  có reuse thuật toán forecast và candidate definitions từ các đợt trước; không
  nhập trùng hoặc tính thành thành quả mới của 23/10.
- [Driver assessment](evidence/before-project-drivers-assessment-2026-10-23.md)
  nêu module cụ thể của Growatt/Eybond/Deye, độ phù hợp dependency/fork và điểm
  cần sửa trước khi nối. [EMS assessment](evidence/before-project-ems-assessment-2026-10-23.md)
  rà sâu EMHASS/OpenEMS. [Actual adoption](evidence/before-project-adoption-2026-10-23.md)
  phân biệt module đã nhập với ứng viên chưa tích hợp.

`scripts/reconcile_legacy.py` đã bỏ kết luận cứng “no new import authorized”.
Authorization, actual adoption và khả năng thiết bị được ghi riêng. Đã sửa nhãn
license esp-eybond-collector: file local là **MPL-2.0**, không phải GPL-3.0.
Source thư viện giữ ngoài số LOC ứng dụng tự viết trong measure_code.py.

## Chỉ đạo hiện tại và đối chiếu control — 19/10/2026

CTL-38/23/10: đọc lại Predbat inverter.py phần acceptance/hash của service call.
Không nhập cơ chế returnTrue/fallback hoặc retry-next-cycle của HA vào SEMS+.
Thay vào đó sharedengine dùng marker task-local tại ranh giới gửi HTTP thật để
không cách ly nhầm một lệnh chưa gửi, vẫn giữ unknownquarantine sau network hoặc
partialwrite. Khôngcopycode mới; [dispatch boundary](evidence/dispatch-boundary-2026-10-23.md).

CTL-32: đã áp dụng pattern chờ feedback hữu hạn của Predbat vào CommandEngine
chung (implementation async độc lập): tối đa bốn lần đọc, giãn nhịp, giữ timestamp
thiết bị và quyền trước/sau I/O. Không copy runtime/code upstream, không gửi lại
lệnh, không lấy state HA làm proof. Hash nguồn giữ như dưới; đây là một lát cắt
reuse cụ thể, chưa phải nhập optimizer hoặc HA control. Chi tiết/receipts:
[control-feedback-wait](evidence/control-feedback-wait-2026-10-19.md).

User yêu cầu tận dụng toàn bộ collection, không chỉ GoodWe; AGENTS.md đã ghi
quy tắc này. User tiếp tục xác nhận **đã mua Predbat và có quyền sử dụng**, cho
phép tái sử dụng cho SolarOne. Gỡ exclusion Predbat dựa riêng trên public license;
đây là entitlement do user cung cấp, không phải chứng nhận đã audit hợp đồng.
Giữ notice tác giả; không tự suy quyền phân phối/sublicense không giới hạn.
Không xin lại cùng quyền ở các phiên sau. GoodWe vẫn là ưu tiên hiện tại.

| Nguồn / đường dẫn đã đọc lại | Phát hiện control thực tế | Disposition hiện tại |
|---|---|---|
| batpred-main/apps/predbat/inverter.py: `_poll_after_write`, `write_and_poll_value`, các `adjust_*`; License.md | Điều phối charge/export/reserve qua entity/service HA; numeric write có retry và nhánh sensor chỉ đổi state HA, không phải hardware receipt. Chưa thấy mapping GoodWe trong docs/templates/config đã tìm | Được nghiên cứu và tái sử dụng theo quyền user đã mua; chọn module/pin/dependency và bọc adapter trước nhập. Không chuyển optimistic entity state hoặc coercion unknown→0 thành VERIFIED |
| goodwe-master/goodwe/et.py: read_setting, write_setting, set_grid_export_limit, set_operation_mode; protocol.py | Thư viện có read/write local thật. Một mode change ghi nhiều setting và có thể vô hiệu các slot ECO khác; transport có retry | MIT; `goodwe==0.4.10` đã ghim cho local reader. Ưu tiên tái sử dụng driver cho local control qua engine, không viết lại packet/family. Không thay thế cloud SEMS+ hoặc tự bật LAN |
| ha-solarman-main/custom_components/solarman/services.py, manifest.json, LICENSE | HA services có read holding/input, write single/multiple registers qua coordinator; không phải bộ điều khiển SEMS+ | MIT; 30 definitions đã tái sử dụng trước. Có thể tái sử dụng transport/setting logic theo OEM/profile; chưa nhập service runtime HA hoặc mở generic raw write |
| SolarOne home_assistant_bridge.py | Hiện chỉ GET sensor/entity, kiểm unit/time và đưa vào outbox | Chưa có control bridge. Không mô tả bridge sensor hiện tại là đã tận dụng toàn bộ khả năng điều khiển HA |

Hash local đã đọc: Predbat License.md
`4925e1cedc47560936a7b141948539c82fe6f6be2e7be0db41f0203e65feb2ca`,
inverter.py `8ff6f1bc384313cf5777ac212cbf6681435483a4067a541678abbc6dc8876642`;
ha-solarman services.py
`26eb2624d498f4924c7e4b9b7ec1423237c5922ab5cd029bdac37576d6f4b272`;
GoodWe et.py `02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc`
khớp pin v0.4.10 đã ghi ở CTL-28. Chưa nhận diện commit toàn bộ bản Predbat;
không suy revision từ tên thư mục. Không chạy những project này hoặc copy
secrets/customer data. Chưa port code Predbat trong CTL-31.

Đối chiếu nguồn primary: [Predbat](https://github.com/springfall2008/batpred),
[license công khai](https://github.com/springfall2008/batpred/blob/main/License.md),
[GoodWe library](https://github.com/marcelblijleven/goodwe/tree/v0.4.10),
[HA GoodWe](https://www.home-assistant.io/integrations/goodwe/).
HA integration chính thức mô tả local polling; không tự chứng minh SEMS+ writes.
Next GoodWe: đánh giá đường local driver/readback và HA control bridge như hai
transport lựa chọn qua shared interface; tiếp cloud result/freshness riêng.
Không yêu cầu user đổi topology hoặc cài HA chỉ vì có source thư viện.

## Đối chiếu lại trên macOS — 28/09/2026

Đã kiểm tra thực tế `~/Downloads/before_project` bằng
`scripts/reconcile_legacy.py`. [Bằng chứng từng dự án](evidence/legacy-reconciliation-2026-09-28.json)
ghi đủ 30/30 thư mục, hash license và disposition **reference-only cho mọi import mới**;
không thay đổi quyết định reuse đã được ghim bên dưới. Cả **43 file nguồn được ghim** trong
model-source-lock khớp SHA-256 hiện tại. Không tải/chạy code upstream hoặc thêm dependency.

29/30 dự án có số file khớp inventory cũ; OpenEMS có 17.011 thay vì 9.161 file theo bộ loại trừ
đã ghi. Không suy ra cùng revision chỉ từ số file: original per-file manifest và thuật toán
tree hash lịch sử không có trong checkout này. Script công bố thuật toán mới riêng, không so
hai loại tree hash như thể tương đương. `solis-modbus-ha-main` vẫn không tìm thấy license file;
không cho phép sao chép. Hash license không thay cho rà nghĩa vụ từng file/dependency.

R04 đã có đối chiếu local tái lập; vẫn mở deep license/owner review trước reuse mới và đối chiếu
phần OpenEMS khác biệt. Không gọi toàn bộ 30 dự án READY hoặc release sạch license.

[README dự án](../README.md) · [Mục lục](README.md) · [26 mockup và LOC](mockup-coverage.md) · [Hướng dẫn kết nối](model-library-and-home-assistant.md) · [Kiểm thử đợt này](legacy-validation-2026-09-27.md)

## Phạm vi thực sự đã đọc

Thư mục tìm thấy là `D:\Downloads\before_project`. Đã lập inventory 30 dự án, 16.348 file và 4.052.594 dòng UTF-8, bỏ thư mục dependency/build/cache/Git. Số này bao gồm CSV, JSON, YAML và tài liệu, **không phải LOC sản phẩm**. [Manifest dự án](evidence/legacy-project-inventory.json) giữ số file/dòng, hash cây, license và quyết định từng dự án; manifest từng file đầy đủ nằm local tại `work/legacy/file-manifest.json`.

Đã đọc README/tổng quan của cả 30 dự án, tìm protocol/profile/forecast/UI, rồi đọc sâu các file được chọn bên dưới cùng một số implementation thay thế. Đây **không phải xác nhận đã phân tích ngữ nghĩa mọi dòng trong hơn bốn triệu dòng**. Các mục chưa đọc sâu được giữ là nghiên cứu tiếp; không gọi toàn bộ code cũ đã được nghiệm thu.

Ưu tiên là mục đích 26 mockup, dùng chung sidebar, quyền và nguồn dữ liệu. Không thêm một dashboard Home Assistant riêng cạnh dashboard fleet. Những chức năng chỉ có thể chạy trong HA, Go, Java/OSGi hoặc firmware không được chuyển nguyên thư mục rồi coi là chạy được trong Python controller.

## Quyết định theo toàn bộ 30 dự án

License dưới đây là kết quả kiểm tra bản local; trước khi tái sử dụng thêm phải ghim đúng revision và kiểm tra nghĩa vụ từng file/dependency. GPL/AGPL/MPL không bị coi là cấm sử dụng: chúng cần một quyết định phân phối/tích hợp phù hợp, chưa được nhập tùy tiện trong đợt này.

| Dự án local | License đã thấy | Chức năng đáng lấy / quyết định hiện tại |
|---|---|---|
| batpred-main | Public License.md giới hạn; user xác nhận đã mua quyền sử dụng 19/10 | Được tái sử dụng trong công việc SolarOne theo quyền user cung cấp; chọn/pin module, giữ notice, kiểm dependency và engineering. Gỡ exclusion cũ; chưa port code trong CTL-31 |
| deye-inverter-mqtt-main | Apache-2.0 | MQTT, AT/TCP/Modbus cho logger cụ thể; nghiên cứu LSE3, chưa nhập driver hoặc auto-write |
| deye-modbus-ha-main | MIT | SG04LP3/SG05LP3, nguồn đối chiếu; chưa giả định cổng 8899 là Modbus TCP thông thường |
| emhass-master | MIT | Tối ưu năng lượng/forecast; hiện có thể nhận sensor HA của cài đặt độc lập, chưa nhúng optimizer/cvxpy/dispatch |
| esp-eybond-collector-main | MPL-2.0 (sửa nhãn theo LICENSE local, 23/10) | Firmware collector PI30/SMG; cần thiết bị và flashing workflow, chưa tích hợp firmware |
| evcc-master | MIT base, điều kiện thành phần sponsor riêng | Đọc EnergyflowVisualization.vue và senergy-hybrid.yaml, ghim hash template tại phần 11/11. Có đọc/ghi RS485 trong template cho sản phẩm liệt kê, cần xác minh HB-SVE. Chưa nhập daemon Go hoặc driver SVE. |
| goodwe-master | MIT | ET/EH và các giao thức UDP/TCP theo model; đối chiếu protocol, chưa thay cloud SEMS bằng thư viện local |
| growatt_modbus-main | GPL-3.0 | Tách model/register; tránh logic chỉnh thời gian tự động khi port collector; chưa nhập runtime |
| Growatt_ModbusTCP-main | MIT | Bộ model local khác; cần đối chiếu revision/word/sign trước khi nhập |
| ha-dessmonitor-3b530bf34d91eef43ec2474d971019fa48c5ae16 | MIT | Wire contract đã dùng trong Eybond/DessMonitor ở đợt trước; không tạo adapter trùng |
| ha-eybond-local-main | MPL-2.0 | Catalogue 17 model/19 biến thể PI17/18/30/SMG/SRNE; chưa chuyển protocol engine thành driver được nghiệm thu |
| ha-growatt-modbus-main | MIT | Model/phase detection; chưa tự bật profile từ một thanh ghi nhận diện |
| ha-smartess-local-master | MIT | PI17 iGrid SV IV, UDP redirect; chưa bật broadcast hoặc đổi server logger |
| ha-solarman-main | MIT | **Đã nhập 30 bộ định nghĩa**; đọc parser/common/const, chuyển phần decode đủ ngữ nghĩa sang engine riêng |
| home_assistant_solarman-main | Apache-2.0 | Profile đời khác/trùng nguồn; giữ nghiên cứu, không nhập trùng cùng tên |
| homeassistant-growatt-modbus-main | Apache-2.0 | Driver TCP/UDP/RTU; chưa hợp nhất các model không tương đương |
| huawei-solar-lib-develop | AGPL-3.0 | Không chép library vào core; cầu HA độc lập nhận sensor, chưa có full local Huawei driver |
| huawei_solar-main | AGPL-3.0 | HA integration; cùng ranh giới cầu sensor, không chuyển quyền HA thành quyền điều khiển fleet |
| ioBroker.goodwe-sems-main | MIT | Đối chiếu Classic SEMS đang có; không nhập runtime ioBroker |
| openems-develop | Edge/Backend EPL-2.0; UI AGPL-3.0 | Dispatch/edge architecture; chưa port runtime Java/OSGi hay thuật toán điều khiển |
| pygoodwe-main | MIT | Contract Classic SEMS đã tham khảo; không phải SEMS+ toàn bộ |
| PyPi_GrowattServer-6469d881462eaa4a3b3c6e3cfa6f17082e86eaf5 | MIT | Nguồn OpenAPI v1 MIN/SPH hiện có; chưa thêm toàn bộ Shine/OSS |
| pysolarmanv5-8cfe84650f48f0803c32b3c4ca061364abd9cf49 | MIT | **Dùng dependency ghim 3.0.6** cho collector SOLARMAN V5 chọn rõ logger |
| sem-community-main | MIT | **Adapt hourly EWMA**, nghiên cứu HA sensor bridge và flow card; không gọi HA services hoặc chép mọi policy |
| solar-inverter-modbus-registers-main | MIT | **Nhập cả 10 profile**, giữ FC/address offset/scale/word semantics |
| solis-modbus-ha-main | Chưa thấy license đủ rõ | Không sao chép; dùng nguồn MIT thay thế trong catalogue |
| solis2mqtt-main | GPL-3.0 | Nguồn đối chiếu Solis local, chưa nhập whole MQTT service |
| Sungrow-SHx-Inverter-Modbus-Home-Assistant-main | MIT | **Nhập 99 field trong 1 profile**, 79 field có decoder; cấu hình HA không được thực thi |
| virtual-power-plant-main | MIT | Đọc Modbus/UI/architecture; không nhập mặc định số đo giả hoặc float32 đọc một register |
| vpplib-dev | GPL-3.0 | Mô phỏng năng lượng/offline scenarios; chưa tích hợp optimizer hoặc live controller |

## Những mảng chức năng đã chuyển thành code chạy trong dự án

| Mảng / ảnh mục tiêu | Nguồn và mã mới | Liên kết thực tế | Giới hạn |
|---|---|---|---|
| Model-aware device inspection — 07, 13, 16, 26 | [Importer](../scripts/import_model_library.py), [model library](../src/solar_fleet/model_library.py), [UI](../src/solar_fleet/static/model-workspace.js) | Chọn model → chọn field → kế hoạch FC03/04 → decode dữ liệu nhập → config collector | 41 profile cộng đồng, không phải 41 máy được nghiệm thu; không write |
| Agent/local logger — 14, 17 | [Local transport](../src/solar_fleet/local_models.py), [agent](../src/solar_fleet/agent.py) | Đọc TCP/V5 → outbox bền vững → agent inbox cùng sequence/replay → native telemetry → mapping workspace | Chạy CLI từng lần; chưa RTU/service/discovery/mTLS/managed update |
| Home Assistant / home energy — 13, 14, 17 | [HA bridge](../src/solar_fleet/home_assistant_bridge.py) | GET sensor đã chọn, kiểm tra unit/time/entity → cùng outbox/ingest; có thể nhận sensor do EMHASS/SEM/HA cung cấp | Không dịch vụ điều khiển HA, không import automation YAML, chưa lập lịch polling service |
| EMS forecast baseline — 24 | [Baseline](../src/solar_fleet/forecast_baseline.py), [EMS UI](../src/solar_fleet/static/ems-workspace.js) | Lịch sử canonical đã xác minh → hourly EWMA → dự báo tham khảo 24h trong EMS | Cần dữ liệu đủ ngày/giờ; không phải optimizer, accuracy chưa nghiệm thu, không dispatch |
| Energy flow — 02–04, 26 | [Shared flow](../src/solar_fleet/static/energy-flow.js), [flow snapshot](../src/solar_fleet/operational_views.py) | Cùng component site/device; PV/grid/battery/load/EPS, generator khi có số đo; hướng theo dấu, nguồn/thời hạn, route chi tiết | Chưa topology điện được nghiệm thu hoặc phân bổ nguồn→từng tải; không giả dữ liệu thiếu |
| UI/global styles — toàn bộ | [app.css](../src/solar_fleet/static/app.css) | Một stylesheet/sidebar; chế độ bảng, toàn màn hình, dừng chuyển động, reduced motion, VI/EN | Đã sửa 2 dấu đóng CSS thiếu; chưa full usability/accessibility acceptance 26 màn hình |
| Device maintenance truthfulness — 07, 23, 26 | [Device workspace](../src/solar_fleet/static/device-workspace.js) | Bỏ giờ chạy/chu kỳ/SOH/bảo hành mẫu; firmware chuyển đến luồng bảo trì thật | Không tạo trạng thái OTA thành công giả; vẫn chưa firmware executor |

## Nguồn được ghim và mức chuyển đổi

[Lockfile](../src/solar_fleet/data/model-source-lock.json) lưu commit, đường dẫn nguồn, SHA-256 và Git blob SHA-1. Những file được chọn khớp revision công khai kiểm tra, không phải khẳng định cả working tree local khớp upstream.

| Nguồn | Commit | Kết quả |
|---|---|---|
| [ha-solarman](https://github.com/davidrapan/ha-solarman/tree/ac1d88b83268beeb0511b8a1b7fc8e17deddc044) | ac1d88b83268beeb0511b8a1b7fc8e17deddc044 | 30 profile, 2.843 field; 769 decoder, 2.074 field giữ lý do chưa hỗ trợ |
| [Glance registers](https://github.com/szlaskidaniel/solar-inverter-modbus-registers/tree/9fa04b0d4a8e8ed2e578302469a445938a0f34f0) | 9fa04b0d4a8e8ed2e578302469a445938a0f34f0 | 10 profile, 203 field; 65 decoder, 138 chưa đủ ngữ nghĩa |
| [Sungrow HA](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/310635c6e2c1122f5adb54fba7fdf33a7cb85142) | 310635c6e2c1122f5adb54fba7fdf33a7cb85142 | 1 profile, 99 field; 79 decoder, 20 chưa đủ ngữ nghĩa |
| [SEM community](https://github.com/traktore-org/sem-community/tree/45438efcb382f065927713ae44f4878b62b694f7) | 45438efcb382f065927713ae44f4878b62b694f7 | Adapt predictor hourly EWMA; flow-card/shared UI đọc để thiết kế component độc lập |

Tổng **41 profile / 3.145 field / 913 decoder**. 2.232 field còn lại vẫn hiện trong inspector với lý do; không âm thầm coi đã hỗ trợ. Conditional MPPT/pack, derived/stateful values, sentinel/custom formats và write controls cần xử lý riêng. Catalogue JSON là dữ liệu sinh từ nguồn mở, không cộng vào LOC code sản phẩm tự viết. Notices và MIT licenses nằm trong [THIRD_PARTY_NOTICES](../THIRD_PARTY_NOTICES.md) và gói wheel.

Transport TCP triển khai theo [Modbus TCP guide](https://www.modbus.org/file/secure/messagingimplementationguide.pdf) và [Application Protocol](https://www.modbus.org/docs/Modbus_Application_Protocol_V1_1b3.pdf); HA theo [REST API](https://developers.home-assistant.io/docs/api/rest/). Không suy protocol từ logo Bluesun/Deye hoặc số cổng.

## Vì sao không kéo nguyên tất cả

Code cũ chứa sản phẩm khác phạm vi và cả logic cần sửa. Ví dụ helper float32 của virtual-power-plant đọc một register dù cần hai; UI có giá trị mặc định khi thiếu sensor. Một số flow card cũng đổi thiếu dữ liệu thành 0. Bản mới giữ unknown và kiểm tra độ mới. Baseline mới đếm ngày thực tế, deduplicate theo timestamp, không lấy số ô weekday/hour làm số ngày dữ liệu, không bù zero vào khoảng trống.

Các chức năng hấp dẫn nhưng **chưa xây**: tối ưu giá/PV/battery degradation, forecast thời tiết kết hợp dispatch, EV/phase switching, priority load shedding, PI17/18/30/SRNE engine, managed MQTT/Home Assistant discovery, OpenEMS edge policies, inverter-native writes và offline recovery. Chúng cần được bổ sung dưới EMS, Thiết bị, Dữ liệu, Bảo trì hiện có với cùng RBAC/command engine. Việc loại license không phù hợp chỉ giải thích một phần; phần lớn còn là engineering chưa hoàn thành.


27 October GW57: the MIT pinned GoodWe local library remains the family decoder.
Its reproduced TCP association/framing and cancellation/retry defects now have a
bounded production transport override, bound before discovery without changing
installed globals. The prior strict upstream expected failures remain a separate
characterization, not evidence that the repaired path fails or that hardware is
accepted. See [protocol repair](evidence/goodwe-protocol-repair-2026-10-27.md).
UDP read replies still lack a wire transaction/register identity. No local
configuration-acquisition producer, writer or SEMS+ physical acceptance is inferred.
