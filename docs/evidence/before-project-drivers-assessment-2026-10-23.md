# before_project: đánh giá driver cloud/local — 23/10/2026

> Phạm vi receipt này là nhánh đánh giá driver. Main đã tích hợp Predbat,
> EMHASS và kiểm thư viện GoodWe thật trong cùng lượt; xem
> [actual adoption](before-project-adoption-2026-10-23.md). Các câu “chưa nhập”
> bên dưới nói về những driver được đề xuất ở đây, không phủ nhận phần main.

## Kết quả và phạm vi

Ưu tiên đề xuất: **fork module đọc Growatt**, **tách driver/catalog Eybond theo surface**, rồi **bổ sung transport Deye khi có logger tương ứng**. `pysolarmanv5==3.0.6` đã được khai báo optional dependency, chưa chứng minh đường SolarOne hiện tại gọi runtime thư viện đó. GrowattServer/DessMonitor có giá trị mở rộng contract cloud nhưng không nên nhập lại nguyên runtime HA hoặc tạo adapter trùng. Đây là đề xuất kỹ thuật từ source inspection; chưa có driver fork mới trong scope assessment này.

Nguồn local: `~/Downloads/before_project`. Đã đối chiếu:

- **30/30 thư mục**, không thiếu/thừa so với `docs/evidence/legacy-project-inventory.json`.
- **33/33 file license** trong `legacy-reconciliation-2026-09-28.json` vẫn khớp SHA-256.
- **43/43 file nguồn** trong `src/solar_fleet/data/model-source-lock.json` vẫn khớp SHA-256.
- Audit/disposition cũ trong `docs/legacy-project-audit.md`; contract registry trong `docs/evidence/source-registry.json`; dependency hiện tại trong `pyproject.toml`; các đường SolarOne liên quan được chỉ rõ bên dưới.

Không tính các kiểm tra trên thành 30 dự án đã được phân tích mọi dòng hoặc đã tích hợp. Không tái tính tree hash toàn bộ; tên nhánh `main/develop`, version trong manifest và tên thư mục có SHA không tự chứng minh revision của mọi file. Hash các module vừa đọc được ghi riêng ở cuối.

Chỉ ghi evidence này. Không sửa main docs/checkpoint, source registry, dependency hay adapter; không chạy upstream project/test/firmware, cài gói, scan LAN, gọi cloud có tài khoản, truy cập credentials hoặc chạm controller/live. Predbat thuộc main; EMHASS/OpenEMS thuộc agent BE; ba dự án GoodWe giữ theo evidence hiện hữu, không mở rộng trong assessment này.

## Hai điểm cần sửa trong cách hiểu audit cũ

1. **`esp-eybond-collector-main/LICENSE` là MPL-2.0**, không phải GPL-3.0 như hàng tương ứng trong `legacy-project-audit.md`. SHA vẫn khớp reconciliation cũ: đây là sai lệch nhãn trong tài liệu, không có bằng chứng license vừa thay đổi. Chưa chỉnh tài liệu gốc theo giới hạn scope.
2. “Reference-only; no new import authorized” trong receipt 28/09 là disposition của lần đó, không phủ nhận chỉ đạo reuse toàn bộ bộ sưu tập ngày 19/10. Đồng thời chỉ đạo reuse không biến mọi repo thành dependency phù hợp: cần chọn đúng module và giữ notice/license tương ứng. Predbat giữ quyền sử dụng do user cung cấp; không đánh giá lại entitlement ở đây.

## Đối chiếu đủ 30 dự án

Mức **Code**: đọc implementation được nêu, không chỉ README. **Pin**: kiểm tra nguồn đã ghim/metadata và disposition cũ, không có deep review mới. **Owner**: chỉ đối chiếu inventory/license, để luồng đang phụ trách xử lý. License là nhãn quan sát ở bản local, không phải clearance cho toàn bộ dependency tree.

| # | Thư mục local | Mức / license local | Disposition trong đợt này |
|---|---|---|---|
| 1 | `batpred-main` | Owner / License.md + quyền user đã cung cấp | Main đang xử lý; không fork/port trùng. |
| 2 | `deye-inverter-mqtt-main` | Code / Apache-2.0 | `src/deye_connector_factory.py`, hai `deye_modbus_tcp*.py`: fork transport chọn rõ `tcp` proprietary / `mbtcp` / `at`; không chạy daemon MQTT. |
| 3 | `deye-modbus-ha-main` | Code / MIT | `custom_components/deye_modbus/coordinator.py`: nguồn decoder/batching/word order và TCP/RTU; HA coordinator không phải dependency độc lập. |
| 4 | `emhass-master` | Owner / MIT | Agent BE đang xử lý; không audit/nhập optimizer song song. |
| 5 | `esp-eybond-collector-main` | Code / **MPL-2.0** | `components/eybond_collector/stream_splitter.cpp`: framing/giới hạn buffer đáng dùng cho gateway riêng; không phải driver Python cài trực tiếp, không flash firmware. |
| 6 | `evcc-master` | Code / MIT ở root | Đã đọc `plugin/solarman.go`, template `meter/growatt-hybrid.yaml`: dùng template/decoder làm nguồn đối chiếu, không kéo daemon Go hoặc vòng điều khiển EV. Các thành phần sponsor/dependency cần xét riêng khi chọn. |
| 7 | `goodwe-master` | Owner / MIT | Giữ dependency `goodwe==0.4.10` hiện có; ngoài trọng tâm assessment. |
| 8 | `growatt_modbus-main` | Code / GPL-3.0 | `growatt/client.py`, `growatt_modbus.py`: nguồn tham khảo clock/read planning; startup có nhánh sync RTC nếu bật cấu hình. Không dùng nguyên entry point làm reader. |
| 9 | `Growatt_ModbusTCP-main` | Code / MIT | `custom_components/growatt_modbus/auto_detection.py`, catalogue `profiles/`: lấy profile theo model, không coi substring match là acceptance; manifest local `2.0.5-b8`. |
| 10 | `ha-dessmonitor-3b530bf34d91eef43ec2474d971019fa48c5ae16` | Code / MIT | `custom_components/dessmonitor/api.py`: đã có auth/discovery/latest contract trong SolarOne; đáng bổ sung summary/read-setting riêng khi cần, không tạo connector trùng. Manifest `2.4.0`. |
| 11 | `ha-eybond-local-main` | Code / MPL-2.0 | `drivers/registry.py`, `catalog_identity.py`, `capability_codec.py`, `link_transport.py`, `payload/register_decode.py`: ứng viên fork package theo surface; không import toàn HA runtime. Manifest `0.3.0-beta.5`. |
| 12 | `ha-growatt-modbus-main` | Code / MIT | `custom_components/growatt_modbus_lufi/modbus_client.py`, `registers.py`: ứng viên module fork đọc SPH, lock theo bus, schema bất biến; manifest `0.10.0`. |
| 13 | `ha-smartess-local-master` | Code / MIT | Đọc setup và rà coordinator/config flow: local callback/discovery đi kèm UDP broadcast/redirect workflow. Chỉ xem decoder độc lập; không gọi onboarding để lấy telemetry. Manifest `0.1.0`. |
| 14 | `ha-solarman-main` | Code + Pin / MIT | `parser.py`, `common.py`: 30 profile đã nhập theo lock; tiếp tục mở decoder được chứng minh, không nhập HA entities/services hay parser cùng HA dependencies vào core. |
| 15 | `home_assistant_solarman-main` | Code / Apache-2.0 | `custom_components/solarman/solarman.py`: cũng dùng `PySolarmanV5`, lock/thread, retry; không thêm một transport V5 trùng. Catalogue chỉ lấy phần chênh đã đối chiếu. |
| 16 | `homeassistant-growatt-modbus-main` | Code / Apache-2.0 | `api/client.py`, `api/detection.py`: nguồn tốt cho protocol v1.24/v3.15, serial storage tại holding 3001, lỗi probe và clock invalid; manifest `0.23.0`, yêu cầu `pymodbus>=3.10.0`. |
| 17 | `huawei-solar-lib-develop` | Code / AGPL-3.0 | `src/huawei_solar/register_client.py`, `pyproject.toml`: thư viện local thật, batch/readability/typed decode; snapshot develop dùng `tmodbus[async-serial]>=0.5`, không tự đồng nhất với bản ổn định HA đang dùng. |
| 18 | `huawei_solar-main` | Pin / AGPL-3.0 | Manifest `2.1.5`, `huawei-solar>=3.0.7`: có thể nhận sensor qua HA bridge đã có; chưa deep-review mới integration, không phải cloud FusionSolar SDK. |
| 19 | `ioBroker.goodwe-sems-main` | Owner / MIT | Main/assessment EMS đã đọc `lib/semsApi.js`: có cả SEMS+, mô tả Classic-only cũ chưa đủ; không chạy ioBroker. |
| 20 | `openems-develop` | Owner / EPL-2.0 + AGPL-3.0 UI | Agent BE đang xử lý; không nhập Java/OSGi/UI song song. |
| 21 | `pygoodwe-main` | Owner / MIT | Giữ evidence Classic SEMS; không dùng làm bằng chứng SEMS+ đầy đủ. |
| 22 | `PyPi_GrowattServer-6469d881462eaa4a3b3c6e3cfa6f17082e86eaf5` | Code / MIT | `base_api.py`, `open_api_v1/__init__.py`, `setup.py`: local package `2.2.0`, có Shine session và OpenAPI token; lấy contract theo endpoint, chưa đề xuất thay async adapter bằng package sync. |
| 23 | `pysolarmanv5-8cfe84650f48f0803c32b3c4ca061364abd9cf49` | Code / MIT | `pyproject.toml`, `pysolarmanv5.py`: optional dependency đã pin `3.0.6`; chưa chứng minh runtime adapter sử dụng package, không tính khai báo dependency thành integration acceptance. |
| 24 | `sem-community-main` | Pin / MIT | Giữ reuse hourly EWMA theo audit/lock; metadata HA hiện hữu. Không có driver cloud/local mới được xác minh trong lượt này. |
| 25 | `solar-inverter-modbus-registers-main` | Pin / MIT | 10 profile đã nhập; selected source locks khớp. Mở decoder còn thiếu có bằng chứng, không nhập lại catalogue như tính năng mới. |
| 26 | `solis-modbus-ha-main` | Code / **chưa thấy license file** | Rà `solis_greengrid.py`: có command TTL/read/control; chỉ tham khảo cấu trúc, chưa đề xuất copy khi thiếu grant rõ cho snapshot này. |
| 27 | `solis2mqtt-main` | Code / GPL-3.0 | `inverter.py`, read loop trong `solis2mqtt.py`: wrapper `minimalmodbus` + YAML/MQTT; chưa có lợi ích đủ rõ để thêm daemon cạnh profile reader hiện tại. |
| 28 | `Sungrow-SHx-Inverter-Modbus-Home-Assistant-main` | Code + Pin / MIT | Đọc cấu trúc `modbus_sungrow.yaml`; 99 field của profile đã nhập là số liệu audit cũ, source pin hiện khớp; không coi YAML HA là executor hoặc hardware acceptance. |
| 29 | `virtual-power-plant-main` | Code / MIT | `src/vpp/protocols/modbus.py`: không chọn làm base driver; có định nghĩa `float32` với count 1 trong profile Fronius, cần sửa/kiểm chứng trước reuse. |
| 30 | `vpplib-dev` | Pin / GPL-3.0 | Metadata mô phỏng distributed energy; chưa xác minh driver live mới. Giữ dùng nghiên cứu/offline, không trùng optimizer agent BE. |

## Các module đáng adopt hoặc fork

### 1. Growatt local: fork module đọc nhỏ, ưu tiên SPH trước

`ha-growatt-modbus-main/custom_components/growatt_modbus_lufi/modbus_client.py` có client async, lock giao dịch và delay giữa frame, thích nghi keyword `device_id/slave/unit`. `registers.py` tách `SensorDef`, `EnumDef`, `FaultDef`, `NumberDef`; có schema đọc có thể tách khỏi HA. Đây là ứng viên **fork source module**, chưa phải một package độc lập có thể thêm nguyên tên repo vào dependency.

Dùng `homeassistant-growatt-modbus-main/.../api/detection.py` làm nguồn kiểm tra chéo: phân biệt v1.24/v3.15, probe lỗi được giữ là không khớp protocol, storage identity dùng vùng serial khác, chính module ghi rõ không phân biệt chắc chắn inverter thường với hybrid chỉ bằng detection. `api/client.py` cũng từ chối ngày RTC bằng zero thay vì bịa ngày. Catalogue 0xAHA bổ sung family rộng hơn nhưng `detect_profile_from_model_name` dùng substring theo pattern dài nhất; chỉ tạo candidate, không tự chấp thuận profile.

Slice đề xuất: package đọc theo profile + lựa chọn transport/unit rõ ràng; tái dùng interface `local_models.py`/`TelemetrySnapshot`, kiểm tra frame ngắn, word order, unit, missing/zero và identity từ fixture. Chưa thêm `pymodbus` vào `pyproject.toml`; cần pin phiên bản cho module được chọn thay vì nhập cả các dải version khác nhau của ba integration.

### 2. Eybond: tận dụng catalogue/driver thật, giữ unknown trước decoder

`ha-eybond-local` đăng ký **chín driver** riêng, có SMG/SRNE/MUST/catalog, PI30/PI18 và các ASCII surface. `link_transport.py` có payload route rõ, `catalog_identity.py` giữ evidence/contradiction/missing fields. Đáng tách package gồm model/schema/driver/transport contract, sau đó bọc bằng adapter chung. Không cần nhập onboarding, cloud proxy capture, BLE provisioning hoặc runtime HA để lấy phần này.

Đối chiếu SolarOne hiện tại: `adapters/local_daemon.py` có đường `eybond_local` tới `EybondLocalAdapter`; `adapters/eybond_local.py:read_telemetry` vẫn lặp một `EYBOND_CORE_TELEMETRY` cố định sau identify. **Code hiện tại chưa đủ chứng minh đã dùng đủ catalogue/surface upstream.** Đây là khoảng cách source-level, chưa kiểm thử packet hay kết luận trên thiết bị thật; không sửa adapter trong đợt này.

Không nhập decoder mù: `payload/register_decode.py:decode_raw_value` dùng `registers.get(..., 0)` cho cả word cao/thấp và ASCII. Nếu caller đưa block thiếu word, helper có thể tạo số từ zero. SolarOne cần kiểm đủ register theo spec trước khi gọi hoặc giữ unknown ở boundary; chưa đánh giá rằng upstream caller hiện thực sự vi phạm precondition này. `capability_codec.py` có pre-write read / post-write read error riêng, đáng tham khảo về contract, không phải quyền bật write.

### 3. Deye: chỉ fork connector còn thiếu cho đúng loại logger

`deye-inverter-mqtt` local `2026.08.1` tách proprietary A5 framing, standard MBAP và AT. Đây là khác biệt thực trong factory, không thể suy “port 8899 = standard Modbus TCP”. Các file test tương ứng `tests/deye_modbus_tcp_test.py`, `deye_modbus_tcp_custom_test.py`, `deye_at_connector_test.py` có sẵn để review/replay sau; chưa chạy chúng.

Hạn chế cụ thể: package yêu cầu Python **`==3.13.*`**, còn SolarOne công bố `>=3.12`; thêm dependency nguyên gói sẽ thu hẹp compatibility. `deye_modbus_tcp.py` hardcode MBAP unit ID `01`; không thể đưa thẳng vào shared multi-unit driver. Fork connector nhỏ + fixture unit/transaction/short frame trước; SOLARMAN V5 có optional pin nhưng phải kiểm đường runtime thực sự trước khi reuse, không fork thêm V5 chỉ vì tên Deye.

### 4. Cloud Growatt/DessMonitor: mở rộng contract, tránh adapter trùng

`growattServer` local `2.2.0` chứa `GrowattApi` với `requests.Session`/Shine login và `OpenApiV1` với token. `base_api.py:login` gọi POST không truyền timeout tại call site; không phù hợp đưa trực tiếp vào vòng async collector. SolarOne `adapters/growatt.py` đã dùng contract OpenAPI v1, endpoint allowlist và dispatch hai family MIX/TLX. Không coi library hỗ trợ nhiều method là SolarOne đã hỗ trợ chúng. Khi cần thêm history/OSS/family, chọn riêng method/endpoint và fixture, giữ region/quota/time semantics tại shared boundary.

`ha-dessmonitor/.../api.py` có summary, control fields/parameters/value reads và setter; đã tách method, nhưng vẫn gắn session/HA state. SolarOne `adapters/dessmonitor.py` đã có ký request, paging và che signed query khỏi URL logs với read-action allowlist. Nên bổ sung contract đọc còn thiếu vào connector đó sau evidence, không kéo thêm `DessMonitorAPI` session/token persistence hoặc setter. Cả hai là ưu tiên sau slice local nêu trên, chưa phải dependency mới được chấp thuận.

### 5. Huawei và nguồn phụ: giữ lựa chọn có ranh giới rõ

`huawei-solar-lib` là thư viện local thực, có typed register decode và kiểm readable/batch spacing trong `register_client.py`. Snapshot develop đã dùng `tmodbus`, trong khi HA manifest chỉ ghi `huawei-solar>=3.0.7`: không được suy cùng API/runtime từ hai version string. Nếu cần full local Huawei, đây là ứng viên đánh giá dependency/fork với đúng revision và license AGPL của bản được chọn. Hiện chưa có quyết định tích hợp; HA sensor bridge là đường đã có. `adapters/huawei.py` là **cloud Northbound**, không chứng minh local SUN2000 support.

EVCC cung cấp nhiều meter template đáng đối chiếu. `plugin/solarman.go` chỉ chấp nhận FC03/04 và dùng Go V5 library; hữu ích làm oracle fixture, không phải lý do thêm daemon Go. `esp-eybond-collector` có bộ tách AT line/binary frame và giới hạn buffer cụ thể, hợp hướng gateway riêng nếu cần; không phải dependency Python. `virtual-power-plant` chưa thích hợp làm base: profile Fronius trong `modbus.py` khai `float32` nhưng count 1, mâu thuẫn độ rộng kiểu; phát hiện bằng source, chưa chạy hay xác thực bản đồ địa chỉ.

## Pin các file implementation vừa rà sâu

Đường dẫn dưới đây tương đối với root `before_project`. Hash dùng byte gốc, không sửa source. Version/commit toàn cây chưa xác minh nếu không có lock riêng.

| File | SHA-256 |
|---|---|
| `ha-growatt-modbus-main/custom_components/growatt_modbus_lufi/modbus_client.py` | `73ad9d92ca68edb8a4710b7ba7ba81ed71828b796239d0d52f3580441cce7dde` |
| `homeassistant-growatt-modbus-main/custom_components/growatt_modbus/api/detection.py` | `8a6db75d7803ae62164f7b144d5db2c3ce0a184ec12faf194f872f3e2f2028d9` |
| `Growatt_ModbusTCP-main/custom_components/growatt_modbus/auto_detection.py` | `51c0cff948e0e07ed6ce5f89c8cd3277792dc6d20cf89e5ec4f91ecccd0f993d` |
| `deye-inverter-mqtt-main/src/deye_connector_factory.py` | `1972f51a3df8a6a47eeac036ca5d860a87705893fb85eed609d15f6d7ad4506c` |
| `ha-eybond-local-main/custom_components/eybond_local/drivers/registry.py` | `25902e62a63b719c97c52f47c2235f3151ea07080df1820e9a895ac3c6518ad7` |
| `ha-eybond-local-main/custom_components/eybond_local/drivers/capability_codec.py` | `5a3bafa290a2e842aa47174427580c81b3d50fa456bd8318f18fd48de2ece6ee` |
| `ha-dessmonitor-3b530bf34d91eef43ec2474d971019fa48c5ae16/custom_components/dessmonitor/api.py` | `f0bdf818669cf67664a46c0aa395952352d5091153c5ebef33482e0b92e03ce1` |
| `PyPi_GrowattServer-6469d881462eaa4a3b3c6e3cfa6f17082e86eaf5/growattServer/base_api.py` | `c6c068e26a2665903ec335a6c71f3eb2d44cbec618f0802207ef871d8af5b09b` |
| `esp-eybond-collector-main/LICENSE` | `3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04` |

## Nguồn primary và giới hạn xác minh

Đã mở trang maintainer ngày 23/10: [pysolarmanv5](https://github.com/jmccrohan/pysolarmanv5), [PyPi_GrowattServer](https://github.com/indykoning/PyPi_GrowattServer), [Lu-Fi Growatt](https://github.com/Lu-Fi/ha-growatt-modbus), [ha-eybond-local](https://github.com/groove-max/ha-eybond-local). Trang primary xác nhận danh tính/phạm vi dự án; phân tích module và version ở trên dựa trên **byte local**. Không suy latest release, mức bảo trì hoặc local=remote HEAD từ việc repo còn truy cập được. Không dùng số stars làm acceptance.

Các phép đối chiếu 30/33/43 chỉ đọc metadata và hash: load inventory, so tên thư mục; load từng `license_files` của reconciliation cũ và SHA-256 byte hiện tại; load từng `files` trong model-source-lock và so hash. Không thực thi source upstream. Có thể tái lập đầy đủ reconciliation bằng script read-only có sẵn `scripts/reconcile_legacy.py --root ~/Downloads/before_project`; script in JSON ra stdout, không dùng chế độ ghi evidence hay cập nhật registry trong đợt này.

Assessment này không chạy test cho các driver được đề xuất, không tuyên bố hardware/model/control acceptance và không thay thế audit ngữ nghĩa phần chưa đọc. Bước triển khai cụ thể tiếp theo khi main chọn slice: trích module đọc SPH nhỏ nhất hoặc một Eybond surface đã xác định, pin source/dependency/notice và fixture offline trước khi nối vào adapter. Main và agent BE tiếp tục Predbat/EMHASS/OpenEMS theo phân công hiện tại.
