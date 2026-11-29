# SEMS+ action-level feature gaps against SolarOne — 28 October 2026

This is a scoped research and static-code audit for GW60. A screen or tab is not a completed feature: selection, inspection, editing, submission, completion, download and device readback are distinct actions. The tables below deliberately identify those actions separately.

The permitted write scope for this audit is this document only. The GW60 opening/checkpoint was already persisted by main. No private account/browser, local application endpoint, hardware endpoint, test, controller, database, production implementation, registry or backlog was operated or modified by this audit. Public documentation and public static client assets were read without credentials and never executed. Runtime and physical-control investigation belong to main.

The inventory contains **336 indexed action rows in 14 screen/function groups**. This is an inventory of evidenced actions and gaps, not a completion percentage. During drafting, main began implementing warranty separately: a closing static read found new warranty DTO/adapter code and GoodWe adapter wiring. The warranty rows below reflect that in-progress delta; they do not certify API/UI/test/native acceptance. Catalogue/firmware gaps describe the source state inspected here and must be reconciled with main's later implementation receipt.

## Evidence and scope

| Key | Source and observation level | Applicability and limit |
|---|---|---|
| W | [Official SEMS+ Web manual, download 3907](https://en.goodwe.com/Skippower/downloadFileF?id=3907&mid=60), **V1.2, 2026-09-20**, 124 PDF pages | Manufacturer documentation, not an observed account entitlement or API specification. PDF page numbers below are one-based; the printed page is generally one less. |
| A | [Official SEMS+ App manual, download 3908](https://en.goodwe.com/Skippower/downloadFileF?id=3908&mid=60), **V1.6, 2026-09-20**, 160 PDF pages; interface baseline App V2.6.0 | Manufacturer documentation. Remote App actions and local commissioning are separate transports; account, region and product conditions apply. |
| P | [Current official product page](https://en.goodwe.com/semsplus-series-smart-energy-management-system), accessed 28 October | Marketing-level scope and official manual links only. Claims about integrations, security or AI do not establish a usable contract. |
| O44 | [GW44 native function receipt](evidence/sems-function-comparison-2026-10-25.md) | Prior authorized, sanitized read-only UI observations recorded by main. Reused as historical observations; this audit did not repeat the private browser inspection. No submitted control, diagnostic, subscription or export outcome was established there. |
| O60 | Main's explicit GW60 findings supplied during this audit | BAT1 nested action names and two concrete static-code gaps, described below. Main owns the private observations and any later implementation. This document is not an independent live reproduction. |
| C | Static source paths in the owner table and action rows | Code existence and specific behavior were inspected. No tests or runtime acceptance were performed here; old test receipts retain their original scopes. |
| J | Current public official JavaScript, fetched as text on 28 October | Client-helper/caller evidence only. Exact URLs/hashes and request facts are below. No authenticated request/response, customer payload, rights or successful device operation follows from a helper. |

Main's complete local extractions are `work/gw60-source/semsplus-web-manual.txt` and `work/gw60-source/semsplus-app-manual.txt`; public-file receipts are in `work/gw60-source/manual-receipts.json`. Those local receipts match the bytes independently inspected earlier in this audit:

| Manual | Bytes | SHA-256 |
|---|---:|---|
| W | 14,856,803 | `f5a1c69531538b4cf30c1175238cac6e302c4cceab231e268ab9cd40cbf00332` |
| A | 21,041,516 | `ecfbbf18dd498bbcd45f9bbca53fa9c529e398f8f26e9281ea0e3e2535e91279` |

The [official download listing](https://en.goodwe.com/au/download-sems-plus-series) still displays older listing dates for these manuals. The actual PDF cover/version and content take precedence over the listing date. Text was inspected across the relevant chapters; W PDF pages 17/44 and A PDF page 40 were also rendered in memory to verify icons and the sharing form. The manuals were not copied into Git. Subsequent work reused main's local extractions rather than downloading them again.

No claim is made that every portal branch, country, server, role, device, firmware, mobile interaction or destructive workflow has been researched. Owner/installer differences documented in A, administrator-only organization pages in W, C&I-only diagnostics and EU/AU-only authorization/VPP features remain explicit applicability boundaries.

## Shared owners: interface, backend and frontend paths

Each action row's **Owner** references this table: it supplies the interface/model plus actual backend and frontend paths for that row. An absent vendor interface is identified explicitly. A proposed contract is a recommendation, not existing code or an invented endpoint. All paths are repository-relative.

| Owner | Interface / model | Backend / adapter | Frontend / shared route owner |
|---|---|---|---|
| PLANT | `Site`, `IntegrationBinding` in [domain.py](../src/solar_fleet/domain.py); [management.py](../src/solar_fleet/management.py) | [app.py](../src/solar_fleet/app.py), [workspaces.py](../src/solar_fleet/workspaces.py), [goodwe_plus.py](../src/solar_fleet/adapters/goodwe_plus.py) discovery | [plant-workspace.js](../src/solar_fleet/static/plant-workspace.js), [site-overview-workspace.js](../src/solar_fleet/static/site-overview-workspace.js); Plants / Overview |
| SHARE | `ShareForm`, `OrganizationForm`, `MemberForm`; local ACL only | [site_sharing.py](../src/solar_fleet/site_sharing.py), shared security principal rechecks | [site-sharing.js](../src/solar_fleet/static/site-sharing.js), plant actions and Settings organization editor |
| LIVE | qualified station/device observations and reported identity | [controller.py](../src/solar_fleet/controller.py), [adapters/goodwe_plus.py](../src/solar_fleet/adapters/goodwe_plus.py) | [site-overview-workspace.js](../src/solar_fleet/static/site-overview-workspace.js), [device-live-monitor.js](../src/solar_fleet/static/device-live-monitor.js), [native-readings.js](../src/solar_fleet/static/native-readings.js) |
| INFO | `DeviceInformation`, `FirmwareObservation`, `DeviceInformationReader` in [device_information.py](../src/solar_fleet/device_information.py) | [adapters/goodwe_information.py](../src/solar_fleet/adapters/goodwe_information.py), `app.py` information-inspection route | [equipment-metadata.js](../src/solar_fleet/static/equipment-metadata.js), [configuration-inspection.js](../src/solar_fleet/static/configuration-inspection.js), [reported-identity.js](../src/solar_fleet/static/reported-identity.js) |
| WARRANTY | **Main's concurrent draft:** `DeviceWarrantyReader`, `DeviceWarranty`, `WarrantyPeriod` in [device_warranty.py](../src/solar_fleet/device_warranty.py) | [adapters/goodwe_warranty.py](../src/solar_fleet/adapters/goodwe_warranty.py), `goodwe_plus.py` guarded `device_warranty` wiring seen in closing static read; route completion not certified here | Existing metadata/Maintenance owners; dedicated API/UI integration is main's in-progress work, not accepted by this audit |
| CFG | `ConfigurationCatalogueReader`, `SettingsInspector`, `RequestedSettingsReader` and observation DTOs in [configuration_inspection.py](../src/solar_fleet/configuration_inspection.py) | [adapters/goodwe_settings_catalogue.py](../src/solar_fleet/adapters/goodwe_settings_catalogue.py), [adapters/goodwe_settings.py](../src/solar_fleet/adapters/goodwe_settings.py), `app.py` inspection/catalogue routes | [configuration-inspection.js](../src/solar_fleet/static/configuration-inspection.js), [control-workspace.js](../src/solar_fleet/static/control-workspace.js) |
| MODE | `ModeSettingsReader` / report in [mode_settings.py](../src/solar_fleet/mode_settings.py), actual-mode reader separate | [adapters/goodwe_mode_settings.py](../src/solar_fleet/adapters/goodwe_mode_settings.py), `app.py` operating-mode and mode-settings routes | [mode-settings.js](../src/solar_fleet/static/mode-settings.js), [operating-mode.js](../src/solar_fleet/static/operating-mode.js), Control |
| CONTROL | `Configuration`, `VendorCall`, `Ack` / results; `ConfigurationAcquisitionReader` in [adapters/base.py](../src/solar_fleet/adapters/base.py) | [control.py](../src/solar_fleet/control.py), [control_trials.py](../src/solar_fleet/control_trials.py), [configuration_acquisition.py](../src/solar_fleet/configuration_acquisition.py), [adapters/goodwe_control.py](../src/solar_fleet/adapters/goodwe_control.py) | [control-workspace.js](../src/solar_fleet/static/control-workspace.js), [command-review.js](../src/solar_fleet/static/command-review.js), [side-panel.js](../src/solar_fleet/static/side-panel.js) |
| CHART | `DeviceChartCatalog`, `DeviceChartQuery`, `DeviceChart` in [device_charts.py](../src/solar_fleet/device_charts.py) | `goodwe_plus.py` device chart readers, `app.py` `/api/devices/{id}/charts` GET/POST | [device-vendor-chart.js](../src/solar_fleet/static/device-vendor-chart.js), [device-period-chart.js](../src/solar_fleet/static/device-period-chart.js), [chart-inspector.js](../src/solar_fleet/static/chart-inspector.js) |
| ENERGY | `StationHistoryReader` in [station_history_contract.py](../src/solar_fleet/station_history_contract.py), allocation and tariff reports | [station_history_fetch.py](../src/solar_fleet/station_history_fetch.py), [analytics_api.py](../src/solar_fleet/analytics_api.py), [adapters/goodwe_station_history.py](../src/solar_fleet/adapters/goodwe_station_history.py), [adapters/goodwe_tariffs.py](../src/solar_fleet/adapters/goodwe_tariffs.py) | [energy-calendar.js](../src/solar_fleet/static/energy-calendar.js), [station-power-panels.js](../src/solar_fleet/static/station-power-panels.js), [energy-allocation.js](../src/solar_fleet/static/energy-allocation.js), [energy-flow.js](../src/solar_fleet/static/energy-flow.js) |
| REL | qualified relationship projection in [equipment_relationships.py](../src/solar_fleet/equipment_relationships.py) | `controller.py`, `goodwe_plus.py` reported relationships | [related-batteries.js](../src/solar_fleet/static/related-batteries.js), [topology-view.js](../src/solar_fleet/static/topology-view.js), [network-workspace.js](../src/solar_fleet/static/network-workspace.js) |
| LOG | `VendorControlHistoryReader` / DTOs in [vendor_control_history.py](../src/solar_fleet/vendor_control_history.py) | [adapters/goodwe_control_history.py](../src/solar_fleet/adapters/goodwe_control_history.py), `app.py` vendor-control-history route; [journal_api.py](../src/solar_fleet/journal_api.py) for local audit | [vendor-control-history.js](../src/solar_fleet/static/vendor-control-history.js), [journal-workspace.js](../src/solar_fleet/static/journal-workspace.js) |
| ALARM | `AlarmObservation` in [incident_models.py](../src/solar_fleet/incident_models.py); **no implemented GoodWe alarm reader** | [incident_api.py](../src/solar_fleet/incident_api.py), [incidents.py](../src/solar_fleet/incidents.py), `controller.py` `collect_alarms`; [adapters/cloud.py](../src/solar_fleet/adapters/cloud.py) default alerts rejects as unimplemented | [incident-center.js](../src/solar_fleet/static/incident-center.js), [incident-workspace.js](../src/solar_fleet/static/incident-workspace.js) |
| REPORT | bounded comparison query/export and existing report forms | [comparison_api.py](../src/solar_fleet/comparison_api.py), [reports_api.py](../src/solar_fleet/reports_api.py), [vendor_report_snapshot.py](../src/solar_fleet/vendor_report_snapshot.py) | [comparison-workspace.js](../src/solar_fleet/static/comparison-workspace.js), [report-workspace.js](../src/solar_fleet/static/report-workspace.js), [vendor-report.js](../src/solar_fleet/static/vendor-report.js) |
| AUTO | `RuleForm`, `RuleAction` in [rules.py](../src/solar_fleet/rules.py), local planning/schedules; **no SEMS+ workflow/timeline contract** | [management.py](../src/solar_fleet/management.py), [planning_configuration.py](../src/solar_fleet/planning_configuration.py), `control.py` safety/ownership | [rule-editor.js](../src/solar_fleet/static/rule-editor.js), [schedule-workspace.js](../src/solar_fleet/static/schedule-workspace.js), [schedule-timeline.js](../src/solar_fleet/static/schedule-timeline.js), [dispatch-plan.js](../src/solar_fleet/static/dispatch-plan.js) |
| MAINT | maintenance job/plan/stage models; **no accepted GoodWe IV, consistency or OTA result DTO**; warranty draft has its own owner above | [maintenance.py](../src/solar_fleet/maintenance.py), [battery_health.py](../src/solar_fleet/battery_health.py), [management.py](../src/solar_fleet/management.py) documents/assets | [maintenance-workspace.js](../src/solar_fleet/static/maintenance-workspace.js), [firmware-workspace.js](../src/solar_fleet/static/firmware-workspace.js), device documents |
| ACCOUNT | local access/user/notification models, not vendor account authority | [accounts.py](../src/solar_fleet/accounts.py), [administration.py](../src/solar_fleet/administration.py), [admin_api.py](../src/solar_fleet/admin_api.py), `management.py` `NotificationPolicy` | [accounts.js](../src/solar_fleet/static/accounts.js), [settings-workspace.js](../src/solar_fleet/static/settings-workspace.js), [i18n.js](../src/solar_fleet/static/i18n.js) |
| HELP | local documents, work orders, assistant status; **no GoodWe service-submission/AI connector** | `management.py`, `maintenance.py`, [analytics_assistant.py](../src/solar_fleet/analytics_assistant.py) | Settings/help owner in [workspace.js](../src/solar_fleet/static/workspace.js), Maintenance and [analytics-workspace.js](../src/solar_fleet/static/analytics-workspace.js) |

Status shorthand: **LOCAL** = corresponding SolarOne action exists but is not a vendor mutation; **PARTIAL** = bounded implemented slice; **MISSING** = required action/contract not implemented in inspected paths; **UNVERIFIED** = completion/applicability not established. `R` is display/read, `L` a local setting/write, `V` vendor account/configuration mutation, `H` physical-device-affecting action. These distinctions are not permissions granted by this audit.

## 1. Portfolio dashboard and plant list

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| P01 Search by plant/device/account-related text | O44; W §3.2; C | PLANT | R; local inventory scope only | PARTIAL. Filters exist; not every native field/filter combination is accepted against current account inventory. |
| P02 Switch operating-state list | O44; W §3.2; C | PLANT | R; online receipt is not physical running state | PARTIAL. Preserve offline/unknown/no-data distinctions; verify native state correspondence. |
| P03 Select visible columns | O44; W §3.2 | PLANT | L presentation preference | Native configurable-column behavior and saved account preference remain unverified; a fixed table is not parity. |
| P04 Page through the plant list | O44; C | PLANT | R; discovered inventory must be complete before local sorting/paging | Local pagination is not evidence that all vendor pages/account plant types were discovered. |
| P05 Favorite a plant | W PDF17/19 | PLANT | V if synchronized with SEMS+; L if explicitly local | No inspected shared favorite DTO/vendor sync. Choose local-only semantics explicitly before implementation. |
| P06 Remove plant from favorites | W PDF17/19 | PLANT | V/L as above | Separate action and state transition; no native favorite lifecycle accepted. |
| P07 Create plant using address/map wizard | W §3.1; C | PLANT | LOCAL creation differs from vendor provisioning | Local wizard exists. No reviewed SEMS+ create contract, vendor owner invitation or completion receipt. |
| P08 Set owner email during creation | W PDF14; C | PLANT, ACCOUNT | V, potentially invitation/account creation | Local customer association is not a vendor owner/email invitation workflow. |
| P09 Delete plant through ellipsis | W PDF17, icon visually checked | PLANT | V destructive vendor action | No vendor deletion contract or associated-device/history consequences established. Local record deletion is not parity. |
| P10 Open account fleet KPI/dashboard | W §2; O44; C | PLANT, LIVE | R; sums require compatible units/periods and permitted scope | Existing fleet overview is bounded. No whole-portfolio revenue/health/availability equivalence established. |
| P11 Select managed versus shared plants | W §3.4 | PLANT, SHARE | R; vendor sharing scope differs from local sharing scope | No vendor managed/shared classification DTO accepted. Do not relabel local grants as SEMS+ grants. |

## 2. Plant dashboard, charts and energy drawers

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| D01 Switch plant from dashboard selector | W PDF18; C | PLANT | R; invalidate late old-site replies | Existing shared selection; all nested panels still need scope/late-response acceptance. |
| D02 Open sharer information for a shared plant | W PDF18 | SHARE | R vendor grant metadata | Local recipient picker is not vendor sharer identity. Missing qualified upstream sharing projection. |
| D03 Expand device-type quantity/status summary | W PDF18; O44 | LIVE, REL | R; type/relationship provenance required | Counts/type filters exist; native popover breakdown and unknown-state parity unverified. |
| D04 Toggle 2D/3D flow presentation | W PDF19 | ENERGY | L; manual describes same-type account-wide preference | Existing flow visualization is not this synchronized preference. No need to copy vendor artwork. |
| D05 Inspect weather and update time | O44; W §3.3.1; C | LIVE | R; weather time, vendor measurement and local receipt are distinct | Preserve source/availability; do not use refreshed UI time as device acquisition proof. |
| D06 Select power-curve chart | O44; W PDF20; C | ENERGY | R vendor history; bounded RAM, on demand | PARTIAL. Daily station history exists; full native series/model variants not accepted. |
| D07 Select energy-monitoring chart | O44; W PDF20; C | ENERGY | R; calendar counters are not power integration | PARTIAL. Shared period/calendar exists; per-metric coverage still governs each result. |
| D08 Select heatmap chart | O44; W PDF20; C | ENERGY | R; missing days remain missing | Calendar/heatmap exists; no inference of zero production from absent buckets. Full native comparison unverified. |
| D09 Move chart date or period | O44; C | ENERGY | R; timezone/day bounds must be vendor-qualified | Existing bounded controls do not establish arbitrary historic access or complete year history. |
| D10 Enable split-phase metrics | W PDF20; O44 phase control | ENERGY, CHART | R/L; only explicitly supported split-phase systems | Do not equate split phase with generic three-phase readings. Native account-wide propagation and applicable series remain unverified. |
| D11 Open year-on-year comparison | W PDF20 | ENERGY, REPORT | R; matched calendar/coverage required | No accepted common historical comparison contract; current snapshot comparison cannot substitute. |
| D12 Open tariff/SOC upper plot synchronized to signed power lower plot | O44 identified gap; C | ENERGY | R; independently sourced curves need compatible timestamps | Partial station/tariff panel owners exist. Complete synchronized native behavior and cursor/coverage acceptance remain open. |
| D13 Select consumption-monitoring date independently | O44 | ENERGY | R; independent selection, no silent date coupling | Existing allocation owner; native independent toolbar behavior not fully accepted. |
| D14 Inspect PV/load/grid/battery flow allocation | O44; C | ENERGY | R; each split needs its own denominator and provenance | PARTIAL. Unknown attribution remains unavailable, especially grid-charged battery provenance. |
| D15 Open AI health report | W §3.3.9; O44 | MAINT | R; C&I applicability; vendor result required | Local maintenance health is not the vendor AI score/report. Missing vendor diagnostic report DTO. |
| D16 Start AI health diagnosis | W PDF32 | MAINT, CONTROL | H/V diagnostic task, not ordinary page read | Missing task creation/progress/result contract and actual acceptance. No scan/diagnosis was started by this audit. |
| D17 Open generation revenue | W PDF20; O44 | ENERGY, REPORT | R; vendor generation revenue uses declared tariff semantics | Keep generation-based revenue distinct from actual export revenue/bill savings. Local billing analysis is not native revenue parity. |
| D18 Open feed-in revenue | W PDF20 | ENERGY, REPORT | R; needs exported-energy counter and export tariff basis | Missing accepted historical revenue/tariff version alignment; generation multiplied by tariff is not this metric. |
| D19 Inspect environmental contribution cards | W PDF20; O44 | PLANT, ACCOUNT | R; conversion policy must be declared | Do not fabricate CO2/coal/tree factors or inherit organization policy without evidence. |

## 3. Plant settings, tariff and sharing sheets

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| S01 Open basic plant information sheet | W §3.3.7; C | PLANT | R | Existing local plant profile; full vendor basic-info projection, provenance and fields are partial. |
| S02 Save plant name/type/capacity edits | W §3.3.7; C | PLANT | L locally; V for SEMS+ changes | Local edits exist; upstream edit/sync/conflict contract is missing. Never claim a local save changed the portal. |
| S03 Select import tariff | W §3.3.8; C | ENERGY | R/L local tariff versus V upstream tariff | Local import-tariff editor exists; imported vendor tariff curve is a separate observation. |
| S04 Select export tariff | W §3.3.8; C | ENERGY | R/L/V as above | No accepted two-way SEMS+ tariff save contract. Preserve separate import/export prices. |
| S05 Configure fixed-price tariff | W PDF31; C | ENERGY | L or V depending on explicit destination | Local calculation configuration is not SEMS+ tariff deployment. |
| S06 Configure multiple TOU tariff groups | W PDF31; C | ENERGY | L/V; timezone, overlap, seasonal rules matter | Local editors are partial; native tariff grouping/validity and round-trip behavior unverified. |
| S07 Select dynamic retailer and surcharge | W PDF31; A §2.1.6 | ENERGY | R/V; region/product restricted | No verified SEMS+ utility lookup, surcharge model or tariff enrollment contract. Do not extrapolate local rates. |
| S08 Confirm tariff changes | W PDF31 | ENERGY | V submission | Separate from preview/read; no upstream accepted save/read-after-save outcome. |
| S09 Open sharing list with user/organization selector | A PDF39/40 visually checked; O60 prior supplied sharing context; C | SHARE | R vendor ACL versus local ACL | LOCAL user/org sharing exists; no upstream SEMS+ sharing list reader. |
| S10 Add sharing to an existing user | A §2.1.8; W PDF17; C | SHARE | L local grant; V vendor grant | Existing local `POST /api/sites/{site_id}/shares` does not modify the vendor account. |
| S11 Add sharing to organization | A PDF39/40; C | SHARE | L/V as above | Local organization recipients exist; no upstream org lookup or grant mutation contract. |
| S12 Select sharing permission | A PDF40; O60 sharing context; C | SHARE | L `VIEW`/`CONTROL`; vendor values need independent contract | Local CONTROL scope does not grant vendor rights, commissioned capability or a physical write. |
| S13 Set sharing validity/expiry | A PDF39/40; C | SHARE | L timezone-aware expiry; V upstream expiry | Local expiry enforcement exists. Vendor format/timezone/expiry synchronization unverified. |
| S14 Revoke sharing | A PDF39; C | SHARE | L local revoke; V upstream revoke | Local DELETE exists with authority fences; no vendor cancellation request/result accepted. |
| S15 Share with an unregistered email | W PDF17; A PDF39 | SHARE, ACCOUNT | V includes automatic vendor registration per manual | Missing invitation/registration lifecycle. Never auto-create an external account from a local picker. |
| S16 Edit recorded PV module layout | A §2.1.7, PDF38/39 | PLANT, REL | L/V layout metadata; no physical rewiring | Missing row/column, azimuth, tilt and pattern editor with qualified persistence. Electrical topology is a different model. |

## 4. Device inventory, action menus and basic-information drawer

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| E01 Switch inverter/logger/meter/battery type | O44; W §4.1; A §2.2.1; C | LIVE, PLANT | R; actual discovered types only | Existing grouped catalogue; full product families and role-specific cards are not all accepted. |
| E02 Search/filter devices by plant and state | O44; W §4.1; C | LIVE | R scoped inventory | Existing filters; unknown and no-data state must remain separate from offline. |
| E03 Configure device columns | O44; W PDF42 | LIVE | L preference | No complete native saved-column lifecycle accepted. |
| E04 Rename device | W PDF21/42; A PDF50 | PLANT, INFO | L operator alias versus V vendor device name | Local naming must retain priority/provenance; no vendor rename read-after-save contract. |
| E05 Add device remark | W PDF21/42 | PLANT | L/V metadata | Missing explicit upstream remarks projection/save contract; local notes are not a vendor update. |
| E06 Delete device from ellipsis/long press | W PDF21/42; A PDF50 | PLANT, REL | V destructive inventory association | Missing contract for ownership, dependent objects and history effects. |
| E07 Choose retain/delete associated devices | A PDF50 | REL, PLANT | V, conditional deletion scope | No accepted dependency-selection or deletion-result workflow. Never infer cascade from the local tree. |
| E08 Start one-click device discovery | W PDF21; A §2.2.1 | PLANT, REL | V/H discovery operation, not a passive list | Existing cloud inventory sync is not the native scan/add workflow; no local network scan authorized here. |
| E09 Enter/upload one device SN | W PDF22 | PLANT | V onboarding | Local discovered binding is not native add-and-discover; ownership/check-code requirements remain unknown. |
| E10 Download batch-device template | W PDF22 | PLANT | R/download | No reviewed template/version or shared vendor import DTO. |
| E11 Upload batch-device list | W PDF22 | PLANT | V bulk provisioning | Missing validation, row outcomes, partial failure and ownership checks for vendor import. |
| E12 Confirm discovered devices and add | W PDF22 | PLANT | V submission | Inventory discovery alone does not implement this confirmation/association lifecycle. |
| E13 Switch sibling device in detail view | W PDF43; C | LIVE, REL | R; retain same-site scope | Shared picker exists; all linked equipment/detail contexts need acceptance without inferred parentage. |
| E14 Copy device serial | W PDF43 | INFO | R local clipboard | Small UI action; native parity unverified. No reason to expose hidden identifiers beyond authorized device context. |
| E15 Open basic-information drawer | W PDF43; O60; C | INFO | R | Existing shared drawer. Main confirmed it uses canonical firmware only and may show a dash despite a reported firmware observation. |
| E16 Inspect model/rated power/add-time fields | W PDF43; C | INFO | R; reported metadata is not commissioned identity | Model/rated output have qualified projections. Vendor-added time and other unmodeled fields remain missing/unknown. |
| E17 Display all reported firmware observations | W §4.2; O60; C | INFO | R only, no identity/profile mutation | **Concrete FE gap:** `FirmwareObservation(number, version)` exists but basic drawer reads `identity.firmware`. Reuse ordered reported versions without invented ARM/DSP/BMS labels. |
| E18 Refresh reported information explicitly | C `POST /api/devices/{id}/information-inspection` | INFO | R; no firmware action | Existing separate reader supports partial information/firmware outcomes. Main must verify drawer update, expiry and missing values after integration. |
| E19 Open connected battery details | A PDF51; O44; C | REL, LIVE | R; exact reported child/port relation | Related-battery disclosure now exists. Older O44 missing claim is partly superseded; physical batIndex/control identity still unverified. |
| E20 Open PCS/battery shortcut in cabinet | W PDF44 | REL, INFO, CONTROL | R for detail; H for subsequent controls | Missing full cabinet subtype/detail/control coverage. A structural child link does not authorize a setter target. |

## 5. Inverter controls and the BAT1 nested drawer

O60 supplied the BAT1 menu inspection during this audit. These are separate actions within one device screen. They must not be summarized as merely one Battery tab. Static CFG code at inspection recognizes **five numeric kinds plus two action kinds**; the other entries are not exposed as equivalent supported actions. Main is implementing catalogue/metadata follow-through separately; this document records the inspected gap, not a claim that main's pending patch has passed.

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| B01 Search all device parameters | W §4.3; A PDF52; C | CFG, CONTROL | R discovery/search, not control authorization | Existing task choices are not a searchable complete vendor function catalogue. Counts cannot answer whether one action was researched. |
| B02 Open a general inverter function category | C; [catalogue evidence](evidence/inverter-settings-catalogue-2026-10-16.md) | CFG | R; visible tab/function metadata only | **Concrete BE gap:** `functions(result)` is already called, then category retains only `parameter_count`. Detailed function descriptors are discarded. |
| B03 Open More Control / full function list | W PDF44; A PDF52; O44 | CFG, CONTROL | R listing; H only through reviewed command engine | Missing per-function discovery/unsupported reasons. A count or generic locked button is insufficient. |
| B04 Customize common-control shortcuts | A PDF52 | CFG, CONTROL | L/V presentation preference | No complete shared favorite/quick-access configuration accepted. Keep shortcuts separate from native categories. |
| B05 Inspect current operating mode | O44; C | MODE | R telemetry observation | Existing actual-mode report is distinct from configured switches; no default Self-use assertion when unknown. |
| B06 Inspect configured mode flags/slots | O44; [GW48](evidence/goodwe-mode-hierarchy-exports-2026-10-25.md); C | MODE | R; cached flags do not prove actual execution | Implemented bounded V3 observation slice; V1/V2/unknown contexts and full compound forms remain unavailable. |
| B07 Set Self-use | W §3.3.10; O44 | MODE, CONTROL | H mode operation | Shared control owner exists; exact cloud result/fresh configuration/identity acceptance is still main's unresolved work. |
| B08 Set Backup mode | W §3.3.10; O44 | MODE, CONTROL | H | Backup flag, grid-charge permission/power and reserve settings remain independent; no universal reserve-SOC substitution. |
| B09 Edit/enable a TOU slot | W §3.3.10; O44; C | MODE, CONTROL | H compound schedule | Read-only V3 slots exist. Complete mutation, boundary days/months, conflict handling and readback not accepted. |
| B10 Set demand/peak-shaving control | W §3.3.10; O44 | MODE, CONTROL | H | Need exact kW/percent meanings and counterpart flags. Observed category is not a commissioned peak-control mapping. |
| B11 Set intelligent charging | W §3.3.10; O44 | MODE, CONTROL | H | Separate delayed-charge versus peak modes; exact applicability/result/restore remain open. |
| B12 Set Off-grid mode | W §3.3.10 | MODE, CONTROL | H high-impact mode | Manual priority differs from HEMS. No generalized cloud setter/profile accepted. |
| B13 Select plant-level working mode | W PDF33 | MODE, CONTROL | H; cloud EMS only on some single-storage plants | Device mode cannot stand in for plant-level EMS mode. No reviewed plant EMS capability/contract. |
| B14 Toggle remote shutdown | O44 separate remote-dispatch drawer | CONTROL | H, independent shutdown action | Do not merge with export or battery control. Native visibility gives no proof of command support/result. |
| B15 Configuration information → choose battery model | O60; A §2.2.3.2 | CFG, CONTROL | R enum display versus H save | **Missing inspection kind/enum contract.** Numeric-only DTO cannot represent model choices; no option→write mapping may be guessed. |
| B16 Immediate charge → start | O60; C | CFG, CONTROL | H action | `charge_start` is an observation/action descriptor, not a verified Start command or applied outcome. |
| B17 Immediate charge → stop | O60; C | CFG, CONTROL | H action | `charge_stop` must remain separate. Stop is not automatic rollback and does not prove previous configuration restored. |
| B18 Immediate charge → end SOC | O60; C | CFG, CONTROL | R cached/requested number; H edit | `charge_end_soc` observed. Declared display range is not commissioned safe range or independent fresh readback. |
| B19 Immediate charge → power | O60; W PDF113; C | CFG, CONTROL | R number; H edit | `charge_power` observed. Manual describes percentage of inverter rated power, but exact native field/unit/scale applicability still needs qualification; do not substitute W/kW or a local ET parameter. |
| B20 Protection → SOC upper limit | O60; C | CFG, CONTROL | R number; H edit | `charge_soc_upper` observed. Dependencies remain declared metadata, not resolved safety limits. |
| B21 Protection → on-grid SOC lower limit | O60; C | CFG, CONTROL | R number; H edit | `ongrid_soc_lower` observed. Distinct from backup reserve, stop-charge SOC and off-grid threshold. |
| B22 Protection → off-grid SOC lower limit | O60; C | CFG, CONTROL | R number; H edit | `offgrid_soc_lower` observed. Do not copy the on-grid value or clamp a returned zero. |
| B23 Protection → first switch | O60 | CFG, CONTROL | R boolean/enum observation versus H toggle | **Missing typed observation.** Exact native meaning/name/encoding remains to be recorded by main; do not invent it from position. |
| B24 Protection → second switch | O60 | CFG, CONTROL | R/H as above | Separate missing switch contract; cannot infer first switch's encoding or rights. |
| B25 Wake battery | O60 | CFG, CONTROL | H action | Missing dedicated descriptor/semantics/acceptance. Wake is neither immediate-charge start nor a harmless query. |
| B26 Request configuration from vendor | C `configuration-read`; [acquisition evidence](evidence/configuration-acquisition-2026-10-27.md) | CFG, CONTROL | R request may initiate acquisition; result is not necessarily source-fresh | Existing requested-read DTO has `source_timestamp=None`, `control_eligible=False`. Missing GoodWe independent acquired-configuration producer remains main's priority. |
| B27 Save a changed numeric/enum/switch value | W/A control chapters; C | CONTROL | H actual setter | Preview/compiler/result/readback are separate milestones. Catalogue expansion must not enable generic address writes. |
| B28 Verify application and restore prior setting | C control engine/trials; current checkpoint | CONTROL, LOG | H + independent R | Physical outcome/result producer and exact fresh configuration remain unaccepted. Operator history, HTTP success or cache equality cannot close this gap. |

## 6. Device charts, history and logger/meter detail

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| H01 Expand all operating readings | W PDF44; A PDF52; C | LIVE | R; no implied canonical promotion | Native readings/disclosure exists; complete factor/model coverage and per-field provenance remain partial. |
| H02 Open a single reading's parameter curve | W PDF44 | CHART | R; explicit catalogue metric/group needed | Existing charts are bounded groups. Every arbitrary parameter does not automatically have a reviewed historic series. |
| H03 Select operating-power curve | W PDF44; O44; C | CHART | R vendor-reported | Implemented catalogue/day slice, with model-specific group availability. |
| H04 Select MPPT curve | W PDF44; O44; C | CHART | R per-string/MPPT metadata | Partial group support. Do not promote raw labels into verified physical string wiring. |
| H05 Select device energy chart | W PDF44; O44; C | CHART | R counters/period bounds | Day/week/month declared by catalogue; not universal year/total history support. |
| H06 Select status timeline | O44 inverter/logger/meter tabs; C | CHART | R explicit status segments | Current status DTO supports a bounded daily segment view; missing intervals are not uptime. |
| H07 Switch week/month period | O44; C | CHART | R; only advertised periods | Shared DTO permits day/week/month; no arbitrary range or cross-device substitution. |
| H08 Inspect annual/total generation counter | W PDF44 | LIVE, REPORT | R current counter | Separate from annual historic chart; supported counters do not establish year-long series availability. |
| H09 Zoom/expand chart | W PDF44; C | CHART | L presentation | Shared inspector exists; all native controls/series and preserved cursor state need acceptance. |
| H10 Open vendor control history | W PDF44; C | LOG | R operator route; no command matching | Existing 15-row pages, maximum page100, display-only statuses/time strings. It is not missing wholesale and is not command-result proof. |
| H11 Turn vendor-history page | C | LOG | R one explicit bounded request | Existing page action; native completeness/retention and device types beyond discovered INVERTER not accepted. BAT_SYS requires a distinct target contract. |
| H12 Open device alarm history | W PDF44; A PDF51; O44 | ALARM | R separate from control history | Missing GoodWe alarm history/detail reader despite local incident center. Highest-value next monitoring subsystem after catalogue/metadata. |
| H13 Open device upgrade history | W PDF44; A PDF51 | MAINT, INFO | R separate from firmware version list | Missing vendor upgrade-event reader and task outcomes; current version observations are not an upgrade history. |
| H14 Open logger dependent inverter/meter groups | O44; C | REL | R reported associations | Forest/tree now partly closes older gap; no electrical parallel topology or device write identity inferred. |
| H15 Inspect logger network/signal chart | O44; C | REL, CHART | R source-owned timestamp/unit | Available native chart catalogue is partial; missing LAN/signal history must not borrow inverter receipt. |
| H16 Inspect meter per-phase power/PF/frequency | O44; C | LIVE, CHART | R meter-owned samples | Preserve active/reactive/apparent/signed totals and independent timestamps; no universal canonical mapping accepted. |
| H17 Inspect meter CT ratio/energy counters | O44; C | INFO, LIVE | R current state; H for any edit | Display coverage partial; a CT-ratio reading is not a reviewed CT write or billing calibration. |
| H18 Inspect stored local device history | C `GET /api/devices/{id}/history` | CHART | R local archive policy | Local-history panel is distinct from vendor chart history. With VENDOR_ON_DEMAND, empty local archive is expected; do not re-enable mirroring. |

## 7. Alarm center, filter sheets and detail actions

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| F01 List all native alarms | W §5; O44; J alarm page caller | ALARM | R scoped vendor page | **MISSING GoodWe reader.** Local incidents do not demonstrate complete vendor alarm inventory. |
| F02 Select occurring alarms | O44; J common constants | ALARM | R vendor status0 documented by client | Need bounded native observation DTO; don't equate local `open`/`acknowledged` with vendor active status. |
| F03 Select recovered alarms | O44; J common constants | ALARM | R vendor status1 documented by client | Recovery must be explicit; absent rows/empty response do not close incidents. |
| F04 Filter by occurrence date | W §5; J `timeType:1` | ALARM | R source clock/calendar required | Native date wire format/timezone still needs qualification. Client's 90-day UI window is not guaranteed server retention. |
| F05 Filter by recovery date | W §3.3.4; J `timeType:2` | ALARM | R | Separate time basis; do not filter local acknowledgment time as recovery time. |
| F06 Filter severity/device/component/classification | W §5; O44; J filter helpers | ALARM | R native enums retained | No reviewed native→canonical severity/component mapping. Local severity choices are not a vendor enum contract. |
| F07 Save a filter view | W §5; J template helpers | ALARM | V vendor preference or L explicit local view | Missing shared saved-view persistence/native sync. No vendor template mutation performed. |
| F08 Select alarm columns | W §5; O44; J caller | ALARM | L/V preference | Local incident table lacks accepted native-column configuration parity. |
| F09 Open alarm detail by alarm name | W §5; A installer alarm view; J detail helper | ALARM | R exact warning ID/identity validation | Missing qualified detail DTO: occurrence/recovery, native severity, device/component, possible cause/remedy must not be fabricated. |
| F10 Acknowledge one alarm | W §5; J confirm helper | ALARM | V vendor acknowledgment versus L incident acknowledgment | Local `acknowledge` endpoint exists. It does not invoke SEMS+ confirm and does not physically recover the device. |
| F11 Batch acknowledge selected alarms | J caller; W §5 | ALARM | V multiple explicit warning IDs | Missing vendor result/partial outcome/permission contract; no account-wide implicit selection. |
| F12 Favorite an alarm | W §5; J star helper | ALARM | V preference | Missing native favorite lifecycle. Local incident tag is not equivalent. |
| F13 Delete an eligible recovered alarm | J caller conditional ellipsis | ALARM | V destructive vendor record action | Helper/caller only; model/account permission and deletion consequences unverified. Not general permission to delete alarms. |
| F14 Export native alarm selection | W §5; J export helper | ALARM, REPORT | R/task creation/download, potentially vendor export job | Local incident CSV exists but lacks vendor history completeness. Missing bounded export-task/download contract. |
| F15 Open local triage/work order | C incident API | ALARM, MAINT | LOCAL workflow | Existing notes/triage/SLA/playbook/work-order actions are separate SolarOne value, not proof of upstream alarm parity. |

## 8. Report center and comparison result actions

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| R01 Select stations for station report | W §7.1; O44; C | REPORT | R same-scope targets | Shared report generation exists; complete native multi-station report families not implemented. |
| R02 Change report type/time range | W §7.1/7.2; O44 | REPORT | R source-specific period bounds | Snapshot/local telemetry/vendor calendar sources must stay explicit; missing native operation/income/other report contracts. |
| R03 Configure report metrics and sorting | W §7.1/7.2 | REPORT | L/V report definition | Comparison metric basket is not arbitrary native report customization. |
| R04 Save report definition/result | W §7.1/7.2 | REPORT | L/V persistent artifact | Local recent/download reports exist; upstream My Reports save lifecycle missing. |
| R05 Download one plant report | W §7.1; C | REPORT | R generated file | CSV/Excel/printable HTML local exports exist. They do not establish native PDF or signed vendor report acceptance. |
| R06 Generate batch plant reports | W §7.1 | REPORT | V export-task creation then R downloads | Missing vendor batch task/item result contract; one local multi-site file is not a native batch job. |
| R07 Select inverter operation/comparison report | W §7.2; O44 | REPORT | R | Shared telemetry/snapshot and comparison cover a slice; native inverter report catalogue/time statistics incomplete. |
| R08 Generate batch device reports | W §7.2 | REPORT | V task / R file | Missing native batching, progress, expiry and per-device result contract. |
| R09 Set report subscription organization/type | W §7.3; O44 entry only | REPORT, ACCOUNT | V subscription configuration | No SEMS+ subscription DTO/reader/writer; local generation form is not an upstream subscription. |
| R10 Set report push node/channel/recipients | W §7.3/9.3 | REPORT, ACCOUNT | V external delivery configuration | No configured email delivery. `reports_api.py` rejects requested email as `email_delivery_not_configured`; no messages sent here. |
| R11 Filter My Reports | W §7.4; O44 entry only | REPORT | R vendor artifact list | Local recent reports are a different archive. Missing vendor report list/status projection. |
| R12 View My Report | W §7.4 | REPORT | R exact authorized artifact | Missing vendor artifact/detail viewer contract. |
| R13 Download My Report | W §7.4 | REPORT | R authorized download | No vendor URL/expiry/host validation contract; do not follow arbitrary returned file links. |
| R14 Delete My Report | W §7.4 | REPORT | V destructive artifact deletion | Missing reviewed deletion contract and rights; local archive management is not upstream deletion. |
| R15 View export/download task progress | W §8 personal center | REPORT | R job state | Missing shared vendor task reader. Synchronous local download buttons do not implement queued vendor exports. |
| R16 Select comparison target/metric basket | O44; W §6.2; C | REPORT | R bounded local qualified projections | Existing 1–5 targets/1–24 metrics, site/device kinds. Not unrestricted rack/historic comparisons. |
| R17 Generate comparison matrix | O44; C | REPORT | R current bounded projection | Implemented snapshot matrix; source clocks stay per cell, zero distinct from unavailable. |
| R18 Move comparison five-minute cursor | O44 | REPORT, CHART | R common historic interval required | Missing reviewed common-grid query. No nearest-time substitution or interpolation to imitate native UI. |
| R19 Select Total aggregation | O44 | REPORT | R compatible target/time/counter semantics | Missing historical aggregation contract; no synthetic total switch. |
| R20 Select Average aggregation | O44 | REPORT | R declared denominator/coverage | Distinct missing action; mean of available heterogeneous snapshots is not native average parity. |
| R21 Plot selected comparison trend | O44 | REPORT, CHART | R bounded aligned historical series | Missing historical trend contract; matrix values are not a time series. |
| R22 Download comparison CSV/Excel | C; [GW48 export receipt](evidence/goodwe-mode-hierarchy-exports-2026-10-25.md) | REPORT | R requalified local export, no vendor calls | Implemented bounded exports; no need to list them as missing. Native history/time cursor remains separate. |

## 9. Intelligent management: Workflow and Scheduling Timeline

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| I01 Create a scenario draft | W §3.3.5.1; A §4.2 | AUTO | L local rule versus V cloud scenario | Existing local RuleForm is not a SEMS+ Workflow object/identity. No vendor workflow contract accepted. |
| I02 Select ALL condition combination | W PDF24 | AUTO | L/V authoring | Need explicit condition-tree semantics; do not flatten nested workflow into one local condition. |
| I03 Select ANY condition combination | W PDF24 | AUTO | L/V authoring | Separate OR semantics and missing round-trip contract. |
| I04 Choose one-click manual trigger | W PDF24 | AUTO, CONTROL | V/H execution when activated | Manual trigger is distinct from scheduled evaluation; no hidden cloud execution. |
| I05 Configure schedule point/interval/repetition | W PDF24 | AUTO | L/V authoring | Local schedule exists; vendor repeat/calendar and post-interval semantics not implemented. |
| I06 Configure a device trigger | W PDF24 | AUTO | R observed metric + L/V rule | Need exact selected device/metric/unit and freshness. Raw menu fields cannot become trusted triggers. |
| I07 Configure tariff-threshold trigger | W PDF24/25 | AUTO, ENERGY | L/V, not fixed tariffs | Missing cloud trigger model; local rate conditions do not prove vendor deployment. |
| I08 Configure peak/valley-ranked tariff periods | W PDF25 | AUTO, ENERGY | L/V; selected periods may be non-contiguous | Missing ranked-window condition and tariff/timezone/coverage contract. |
| I09 Configure meteorological trigger | W PDF25 | AUTO | R external weather + L/V rule | Missing qualified provider/freshness/units and cloud weather-rule contract. |
| I10 Trigger after scene success/failure/completion | W PDF25 | AUTO | V cloud orchestration | No accepted scene lifecycle/result correlation or dependency DAG. |
| I11 Add single-device control task | W PDF25 | AUTO, CONTROL | H upon execution | Must compile through existing safety/ownership engine; no generic native payload passthrough. |
| I12 Add batch-device control task | W PDF25 | AUTO, CONTROL | H multiple outcomes | Missing per-target applicability/results; not an atomic fleet transaction. |
| I13 Invoke an existing scenario | W PDF25 | AUTO | V/H potentially recursive | Missing scope, cycle/depth checks and selected-scene identity/result semantics. |
| I14 Add delay before next task | W PDF25 | AUTO | V scheduler | Missing durable cloud task/cancellation semantics; a client sleep is not a workflow. |
| I15 Add notification task | W PDF25 | AUTO, ACCOUNT | V external message dispatch | Missing provider/recipient/permission/delivery contract. No notification sent by this audit. |
| I16 Select next task after interval/tariff expiry | W PDF26 | AUTO | V/H continuation semantics | Must distinguish continue-current versus switch-task behavior; existing schedule endpoint alone is insufficient. |
| I17 Save scenario without enabling | W PDF27 | AUTO | V configuration only | Separate unimplemented draft/save lifecycle; not equivalent to immediate execution. |
| I18 Save and enable scenario | W PDF27 | AUTO, CONTROL | V/H persistent active automation | Missing priority/conflict/disable/result contract. Manual says workflow outranks device/plant modes; do not enable a competing controller. |
| I19 View today's dispatch plan | W §3.3.5.2; A §4.1 | AUTO, LOG | R cloud dispatch projection | Local dispatch planner is not vendor plan retrieval. Missing source-qualified timeline DTO. |
| I20 Inspect historical dispatch initiator/action/time | W PDF27 | AUTO, LOG | R; Grid/VPP/AI/Workflow context | Missing vendor events/task correlation. Operator control log is a different dataset, not a complete dispatch timeline. |
| I21 Inspect Grid/VPP/AI/Workflow dispatch category | W PDF27; A PDF85 | AUTO | R; VPP only EU/AU per manual | Do not infer enrollment or actual ownership from a category. No vendor integration rights established. |

## 10. IV diagnosis and battery consistency screens

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| V01 Configure one inverter's wired PV ports | W §6.1.1; O44 entry | MAINT, REL | V configuration; actual wiring evidence needed | Missing IV-specific wiring model. Reported topology and MPPT telemetry do not identify wired strings. |
| V02 Download IV wiring template | W PDF47 | MAINT, REPORT | R file | Missing official schema/version contract. |
| V03 Batch upload wiring configuration | W PDF47 | MAINT, REL | V bulk configuration | Missing row validation, target scope and partial outcomes. |
| V04 Add module model to module library | W §6.1.2; O44 library entry | MAINT | V catalog metadata | Missing brand/type/model/electrical-spec record lifecycle. Generic asset/document metadata is not this module library. |
| V05 Download module-library template | W PDF48 | MAINT, REPORT | R | Missing reviewed template/version. |
| V06 Batch import module models | W PDF48 | MAINT | V | Missing typed electrical fields/units and duplicate/conflict outcomes. |
| V07 Delete selected module model | W PDF48 | MAINT | V destructive reference data | Missing dependency checks for channels already using the module. |
| V08 Download module library | W PDF48 | MAINT, REPORT | R | Missing qualified library export; do not export raw account payload. |
| V09 Assign module to an inverter PV channel | W §6.1.2 PDF49; O44 module-config entry | MAINT, REL | V | Missing library prerequisite, selected port identity and save/read-after-save. |
| V10 Create/start IV diagnosis task | W §6.1.3; O44 view only | MAINT, CONTROL | H diagnostic operation | Missing preconditions, task receipt/progress/result. Manual restricts IV diagnosis to HT225K/UT320K/GT G1; do not extend by brand. |
| V11 Create/start IV scan task | W §6.1.4; O44 view only | MAINT, CONTROL | H separate scan operation | Separate missing contract/acceptance; diagnosis and scan are not one universal action. |
| V12 View IV task progress | W PDF50/51 | MAINT | R task state | No GoodWe diagnostic task reader; local maintenance job status is not vendor progress. |
| V13 View IV diagnostic report | W PDF50/51 | MAINT, REPORT | R | Missing report schema, fault findings and source attribution. |
| V14 Export/download IV report | W PDF50/51 | MAINT, REPORT | R vendor artifact | Missing task/download contract and access validation. |
| V15 Delete IV report through ellipsis | W PDF50/51 | MAINT, REPORT | V destructive artifact action | Missing delete semantics/rights; not authorized by viewing task list. |
| V16 Select batteries for consistency analysis | W §6.3; O44 unavailable/entry state | MAINT, REL | R selection, not analysis | Missing qualified per-battery temperature/voltage history and target eligibility. |
| V17 Start battery consistency analysis | W PDF53 | MAINT, CONTROL | V/H vendor analysis task; precise side effects unverified | No submission/result accepted; do not compute an invented consistency score from latest SOC. |
| V18 View/download battery consistency report | W PDF53 | MAINT, REPORT | R | Missing accepted task/result/report contract; local battery-health calculations are different. |

## 11. Firmware, service, warranty and help actions

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| U01 Filter firmware upgrade inventory | W §3.3.6; C | MAINT, INFO | R; native upgrade eligibility differs from online state | Local firmware inventory exists, but no vendor available-release/eligibility reader accepted. |
| U02 Start upgrade of one device | W PDF28; A installer detail | MAINT, CONTROL | H firmware change | Local stage endpoint records `applied_to_device=False`; it is not a working GoodWe OTA sender/result loop. |
| U03 Select devices and start batch upgrade | W PDF28 | MAINT, CONTROL | H multiple firmware outcomes | Missing vendor batch/task/target/version contract, accepted prerequisites and completion evidence. |
| U04 Resume interrupted upgrade | W §3.3.6 | MAINT, CONTROL | H vendor lifecycle | Manual describes vendor resumption; no SolarOne resume behavior or permission follows. Never replay a possibly sent OTA request. |
| U05 Open warranty overview | W §10.1; O44 entry only; C closing delta | WARRANTY, MAINT | R vendor-reported facts | Initially missing; main now has draft DTO/reader and adapter wiring. API/UI/native acceptance remains unestablished here. Local battery-health estimates are a different basis. |
| U06 Search warranty by device SN | W PDF70; A PDF92; C closing delta | WARRANTY | R exact authorized discovered target | Main's draft scopes reader to discovered route and single-use permit. No arbitrary-SN service-center search or real-account acceptance was established by this audit. |
| U07 Open warranty detail | W PDF70; C closing delta | WARRANTY, INFO | R, no coverage/control authority | Draft projects numbered unknown-kind periods and exact ISO expiry dates only; unsupported date units stay unknown. Policy, component meaning and full native display remain unaccepted. |
| U08 Download warranty information | W PDF70; C closing delta | WARRANTY, REPORT | R artifact | Missing qualified document/download contract; draft explicitly does not follow PDF/share/redirect links. Display reader does not complete download. |
| U09 Inspect battery performance-guarantee values | A PDF92; C closing delta | WARRANTY, MAINT | R manufacturer product-specific facts | Draft expiry periods do not cover guarantee parameters. SOH/remaining cycle estimates are not official capacity-guarantee facts. |
| U10 Open news/announcements | A §5; O44 | HELP | R external service content | Local help may link official service; no news ingestion or personal message state equivalence established. |
| U11 Open pre-sales/after-sales support | A §5; O44 | HELP, MAINT | R navigation; V when submitting case | Local work orders are not vendor support cases; no GoodWe service submission/status contract. |
| U12 Submit issue/product feedback | A PDF92; O44 entry only | HELP | V external message/data submission | Missing explicit recipient/content/attachment/status contract; nothing submitted here. |
| U13 Open official operation manual | W §10.2; A §5 | HELP | R link/download | Reusable source-qualified manual links are available; full in-product model/version-aware manual discovery is incomplete. |
| U14 Ask vendor AI assistant | W §8.2; A §5.2; O44 entry only | HELP | V external question, possibly account business data | Local assistant declares no free-form provider configured; no vendor AI transport or data-transfer contract accepted. |
| U15 Give feedback on AI answer | W PDF61 | HELP | V | Separate missing feedback action, not implied by a chat box. |
| U16 Escalate AI answer to human work order | W PDF61 | HELP, MAINT | V vendor case creation | Missing external escalation/case correlation. Local incident work order remains separate. |
| U17 Enable AI floating assistant window | A PDF92 | HELP | L preference, V only when querying | Missing UI preference/workflow; cannot claim an operational assistant from a floating button. |
| U18 Register an Australian plant for DNSP | A §5.1 | CONTROL, ACCOUNT | V/H utility remote-control enrollment | Region-specific, not relevant proof for another server. No registration or manufacturer authorization performed. |
| U19 Run DNSP diagnostic check | A PDF93/94 | MAINT, CONTROL | R/task with installer applicability | Missing NMI/device/clock/version/power-range diagnostic contract. No guess at regional IDs or data. |
| U20 Enter local commissioning / network link | A §3; §5 | REL, CONTROL | Local-device transport; potentially H network/settings | Explicitly separate from current SEMS+ cloud connection. Not a new blocker or request for LAN/IP/HA access. |

## 12. Personal center, notifications and account security

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| A01 Switch light/dark appearance | W §8; C | ACCOUNT | L presentation | SolarOne themes exist. Per-screen/theme/width acceptance remains separate from native parity. |
| A02 Edit avatar | W §8.1; A §6.1 | ACCOUNT | L local profile versus V vendor profile | No accepted SEMS+ avatar upload/save contract. |
| A03 Edit username/country-region | W §8.1; A §6.1 | ACCOUNT | L/V profile | Local admin/account records do not mutate vendor profile. Server selection is not equivalent to country preference. |
| A04 Change number format | W §8.3 | ACCOUNT | L/V preference | Shared localization exists; independent persisted numeric-format selection not established. |
| A05 Change date format | W §8.3 | ACCOUNT | L/V preference | Locale-based display is not full date-format selector/persistence parity. |
| A06 Change temperature format | W §8.3 | ACCOUNT | L/V preference | Missing explicit Celsius/Fahrenheit preference with correct display conversion and unchanged raw unit provenance. |
| A07 Configure event notification channel | W §8.4; A §6.2 | ACCOUNT, ALARM | V subscription versus L local policy | Local NotificationPolicy is not upstream SEMS+ subscription or proven external delivery. |
| A08 Configure event notification time window | W §8.4; A PDF97 | ACCOUNT, ALARM | V/L policy | Missing native push/silence/quiet-window contract and timezone behavior. |
| A09 Exclude selected alarm types/windows | A PDF97 | ACCOUNT, ALARM | V/L policy | Distinct filtering action; do not equate disabled sound with server-side unsubscribe. |
| A10 Configure new-shared-plant notification | W §8.4; A PDF97 | ACCOUNT, SHARE | V subscription | Missing upstream event/channel state; local sharing completion is a different event. |
| A11 Enable tariff-expiry reminder | W PDF63; A PDF97 | ACCOUNT, ENERGY | V subscription | Missing preference, expiry source and delivery contract; manual default is disabled, not permission to enable. |
| A12 Change bound vendor email | W §8.5; A §6.3 | ACCOUNT | V security-sensitive account mutation | Local credential management is not vendor email change. Missing verification/relogin/account-recovery contract. |
| A13 Change vendor login password | W §8.5; A §6.3 | ACCOUNT | V security mutation | No accepted upstream flow; local password reset APIs must not be presented as vendor password changes. |
| A14 Deactivate eligible App account | A PDF98 | ACCOUNT | V destructive, account without plants per manual | No vendor deactivation contract or workflow acceptance. |
| A15 Set owner monitoring authorization | W §8.6; A §6.4 | ACCOUNT, SHARE | V owner/EU-AU-only scope | Different from plant sharing and local site ACL. No authorization-management reader/writer; do not infer current account rights. |
| A16 Set remote O&M authorization | W §8.6; A §6.4 | ACCOUNT, CONTROL | V authorization, not device command | Separate remote O&M setting. Manual says third-party remote control needs manufacturer authorization; it does not assert this account lacks or has it. |
| A17 Log out | A §6.1; C | ACCOUNT | L SolarOne session versus V vendor session | SolarOne logout exists; vendor-session revocation semantics remain independent. |

## 13. Organization backend and Data Wall

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| O01 Create child organization | W §9.1, administrator only | SHARE, ACCOUNT | V hierarchy, up to five levels in manual | Local flat sharing organizations do not implement the vendor organization tree. |
| O02 Edit organization information | W §9.1 | SHARE, ACCOUNT | V | Missing upstream org information projection/save/result contract. |
| O03 Delete organization via ellipsis | W PDF66/67 | SHARE, ACCOUNT | V destructive hierarchy operation | Missing dependent users/plants/shares consequences and acceptance. |
| O04 Create organization user | W PDF67 | ACCOUNT | V invitation/account creation | Local user administration is separate. No native role provisioning or invitation result contract. |
| O05 Reset organization user's password | W PDF67 | ACCOUNT | V account-security mutation | Local reset endpoint is not vendor reset; no native admin privilege inferred. |
| O06 Edit organization user's information | W PDF67 | ACCOUNT | V | Missing vendor user/role schema, scope and save result. |
| O07 Delete organization user | W PDF67 | ACCOUNT | V destructive account operation | Missing upstream revocation/session/dependency behavior. |
| O08 Edit environmental display factors | W §9.2 | ACCOUNT, ENERGY | V organization display policy | Missing explicit organization factor DTO/version. Branding beyond documented display policy needs further evidence; do not invent logo-upload capability. |
| O09 Create organization report-subscription scheme | W §9.3 | ACCOUNT, REPORT | V external delivery policy | Missing scheme/push-user/node/channel lifecycle; local report exports do not cover it. |
| O10 Create organization alarm-subscription scheme | W §9.3 | ACCOUNT, ALARM | V external delivery policy | Manual prioritizes organization alarm scheme over personal scheme. Missing priority/effective-policy projection. |
| O11 Open organization logs | W §9.4 | ACCOUNT, LOG | R vendor admin logs | Local audit journal is implemented but not native organization-log retrieval. Filter/export/details beyond manual text remain unverified. |
| O12 Open Data Wall | W §3.4 | PLANT, LIVE | R; manual requires at least two plants | Existing overview/map is not a dedicated accepted large-screen wall. No new sidebar needed to host it. |
| O13 Configure Data Wall panels | W PDF41 | PLANT | L/V presentation | Missing shared wall layout/preference model. |
| O14 Enter full-screen Data Wall | W PDF41 | PLANT | L browser presentation | Distinct UI action; no full-screen wall workflow accepted. |
| O15 Select region on 3D plant distribution | W PDF41 | PLANT | R navigation/geo data | Existing map is partial; no need to copy 3D vendor assets or invent site positions. |
| O16 Switch residential versus C&I wall view | W PDF41 | PLANT | R scenario classification | Need qualified plant type and scoped aggregates; not a theme switch. |

## 14. Conditional parameter drawers: individual actions from the manual appendix

These manufacturer-documented actions demonstrate why inverter/Battery/HEMS tabs and parameter counts cannot establish complete coverage. Their presence in the manual does **not** establish that they are visible or applicable in the current account/device. A reviewed catalogue descriptor is a discoverability result; a corresponding value reader/compiler/result/readback is a separate implementation. The rows below reference W by one-based PDF page, not a guessed register or cloud endpoint. They are a finite action inventory, not every protection-curve coordinate or every model's entire parameter catalogue.

For these rows CFG is the shared read-only descriptor owner; CONTROL is the owner of any eventual physical action. Specific per-action GoodWe mapping is **unaccepted** unless a row says otherwise. Existing generic intents/forms must not be reported as working GoodWe support. Region- and wiring-dependent settings need their own exact profile; this audit neither attempts them nor requests extra access.

| ID / individual action | Source / observation | Owner | Read/write and acceptance boundary | Concrete gap / disposition |
|---|---|---|---|---|
| X01 Change RS485 address | W PDF78 | CFG, CONTROL | H communication configuration | Missing exposed reviewed function/value/enum contract; network profile metadata is not a device address write. |
| X02 Configure PLC connection | W PDF78 | CFG, CONTROL | H; PLC-equipped products only | No exact transformer/device-specific descriptor/compiler accepted. |
| X03 Start inverter | W PDF78 | CFG, CONTROL | H explicit action | Separate from mode selection and remote-shutdown switch; no physical Start acceptance. |
| X04 Stop inverter | W PDF78 | CFG, CONTROL | H explicit action | Separate operation/result; not the same as stopping immediate battery charging. |
| X05 Restart inverter | W PDF78 | CFG, CONTROL | H explicit action | Missing accepted restart lifecycle/result; HTTP success is not restarted equipment. |
| X06 Enable fan reverse dust cleaning | W PDF79 | CFG, CONTROL | H; supported fan systems only | Missing optional function descriptor/value/mapping; not a maintenance-job completion. |
| X07 Set external fan start temperature | W PDF79 | CFG, CONTROL | H numeric setpoint | Missing qualified temperature/unit/range/readback contract. |
| X08 Run fan detection | W PDF79 | CFG, CONTROL, MAINT | H diagnostic | Missing task/preconditions/result observation; not an ordinary telemetry read. |
| X09 Configure Silent Mode time period | W PDF79 | CFG, CONTROL | H compound mode/time settings | Missing exact mode schedule/limits and device result; a generic schedule is insufficient. |
| X10 Select AC-port connection type | W PDF80 | CFG, REL, CONTROL | H load/generator/microgrid configuration | Missing port type/physical wiring evidence and reviewed enum. Structural relationships do not determine AC function. |
| X11 Enable backup supply function | W PDF81 | CFG, CONTROL | H | Backup supply enable is distinct from B08 Backup operating mode; exact mapping/result unaccepted. |
| X12 Select UPS/EPS detection mode | W PDF81 | CFG, CONTROL | H enum | Missing reviewed detection choices/applicability. Do not merge into a universal backup toggle. |
| X13 Invoke first off-grid cold start | W PDF81 | CFG, CONTROL | H one-time action | Missing action identity/semantics/result; different from a persistent holding setting. |
| X14 Enable off-grid cold-start holding | W PDF81 | CFG, CONTROL | H persistent setting | Separate missing function from X13; no guessed boolean encoding. |
| X15 Clear backup overload restart interval | W PDF81 | CFG, CONTROL | H action that may restart equipment | Missing exact clear-action/result contract; clearing a local incident is not this operation. |
| X16 Set parallel master/slave configuration | W PDF82 | CFG, REL, CONTROL | H compound network setting | Missing reviewed role/address/association contract; tree display cannot establish controller role. |
| X17 Start parallel self-networking | W PDF82 | CFG, REL, CONTROL | H topology-changing operation | Different from passive related-device discovery; no native self-networking acceptance. |
| X18 Set Ezlink parallel-unit count | W PDF82 | CFG, REL, CONTROL | H logger-specific setting | Missing exact logger identity/count semantics; do not use number of discovered inverters as configuration. |
| X19 Select electrical supply phase type | W PDF82 | CFG, CONTROL | H wiring-dependent enum | Missing per-model phase applicability/readback; do not infer from chart phase count. |
| X20 Select three-wire/four-wire output | W PDF82 | CFG, CONTROL | H wiring-dependent enum | Missing exact output-connection contract and physical profile. |
| X21 Enable three-phase unbalanced output | W PDF82 | CFG, CONTROL | H | Separate function from split-phase chart visibility or per-phase export limit. |
| X22 Enable unbalanced-phase-voltage function | W PDF82 | CFG, CONTROL | H grid-response function | Distinct from X21; missing exact response semantics/ranges and result. |
| X23 Select PV access mode | W PDF83 | CFG, REL, CONTROL | H wiring-dependent enum | Missing qualified independent/parallel port configuration; MPPT curves are not wiring proof. |
| X24 Configure PID function | W PDF83 | CFG, CONTROL | H module-dependent function | No reviewed module compatibility/control mapping. Model branding cannot establish applicability. |
| X25 Enable shadow scanning | W PDF84 | CFG, CONTROL | H inverter optimization function | Different from IV scan V11; missing per-model action/value and result. |
| X26 Activate battery using activation code | W PDF84 | CFG, CONTROL | V/H activation | Missing activation contract/entitlement/secret handling; not a warranty query or battery wake. |
| X27 Select battery connection configuration | W PDF84 | CFG, REL, CONTROL | H connection-mode enum | Separate from battery model B15 and reported parent relationships; no inferred target or enum. |
| X28 Enable lightning-protection alarm function | W PDF84 | CFG, CONTROL, ALARM | H protection configuration | Missing exact native setting semantics; subscribing to alarms does not enable device detection. |
| X29 Enable AFCI detection | W PDF84 | CFG, CONTROL | H protection setting | Missing exact product/profile and device result; not a generic safety checkbox. |
| X30 Run arc-failure self-test | W PDF84 | CFG, CONTROL, MAINT | H diagnostic task | Missing start/result contract. A menu or local test record is not a device self-test outcome. |
| X31 Clear arc alarm | W PDF84 | CFG, CONTROL, ALARM | H protection reset | Different from alarm acknowledgment; no reset compiler/result accepted. |
| X32 Configure backup N-PE relay | W PDF85 | CFG, CONTROL | H wiring/grid-dependent setting | Missing exact reviewed relay/profile semantics and device result. |
| X33 Enable DC tripping detection | W PDF85 | CFG, CONTROL | H protection setting | Missing model-specific function/value/result contract. |
| X34 Set on-grid rated-current protection | W PDF85 | CFG, CONTROL | H current limit | Not export-power limit; missing independent unit, scope and readback. |
| X35 Configure anti-islanding protection | W PDF85 | CFG, CONTROL | H grid protection | Manual entry is not permission or acceptance for current device; exact reviewed profile remains absent. |
| X36 Configure NS protection | W PDF85 | CFG, CONTROL | H region-dependent protection | Separate native function/contract from X35; no generalized brand mapping. |
| X37 Select grid-standard country/code | W PDF85; appendix §11.1 | CFG, CONTROL | H grid configuration | Missing accepted country-code/profile mapping; country preferences/account server are not grid-standard settings. |
| X38 Edit voltage/frequency protection curve | W §11.2.1 PDF86–99 | CFG, CONTROL | H compound protection configuration | No generic curve editor may infer coordinates, units, stage timing or authority from catalogue names. Full field-level schemas remain unreviewed. |
| X39 Run device self-test | W PDF85 | CFG, CONTROL, MAINT | H diagnostic | Missing test-specific request/task/result; distinct from isolated SolarOne software checks. |
| X40 Restore inverter factory settings | W PDF85 | CFG, CONTROL | H destructive configuration action | Missing exact affected settings/result/restoration contract. No reset performed or proposed for trial. |
| X41 Enable software on-grid power limit | W PDF100 | CFG, CONTROL | H model/region-dependent | Missing per-action accepted mapping; keep software limit distinct from hardware disconnect protection. |
| X42 Set on-grid power-limit value | W PDF100 | CFG, CONTROL | H fixed power or rated-power percent where documented | Need exact units, rating basis, scope and meter-failure behavior. Generic zero-export intent does not prove this implementation. |
| X43 Enable hardware power-limit protection | W PDF100 | CFG, CONTROL | H protective disconnection behavior | Independent function, not a stronger checkbox for X41. No exact accepted cloud mapping. |
| X44 Select per-phase/total current-limit mode | W PDF101 | CFG, CONTROL | H model/region-dependent enum | Separate from power-limited-type mode and phase charts; exact current scope unaccepted. |
| X45 Set current-limit value | W PDF101 | CFG, CONTROL | H amperes under qualified mode | Requires its own range/readback; do not convert a power setting by assumed voltage. |
| X46 Upload time-of-use power-limit template | W PDF101 | CFG, CONTROL | H region-specific bulk schedule | Missing template schema, validation, device/application outcome; tariff schedule is a different object. |
| X47 Select active-power dispatch mode/value | W PDF101 | CFG, CONTROL | H W versus rated-power percent | Missing exact enum/unit/mode/payload/result; no arbitrary generic setter. |
| X48 Select reactive dispatch or PF compensation | W PDF102 | CFG, CONTROL | H var/percent/PF-dependent function | Missing independent semantics, sign convention and target mapping. Not interchangeable with active dispatch. |
| X49 Enable nighttime reactive power | W PDF102 | CFG, CONTROL | H optional function | Separate on/off state and applicability; no day-mode inference. |
| X50 Set nighttime reactive dispatch | W PDF102 | CFG, CONTROL | H nighttime mode/value | Separate missing value/mode contract from X49 and daytime reactive dispatch. |
| X51 Set active dispatch response curve | W PDF103 | CFG, CONTROL | H time-constant/slope settings | Missing exact units and firmware response contract; not the command engine's transport timeout. |
| X52 Set reactive dispatch response curve | W PDF103 | CFG, CONTROL | H time-constant/slope settings | Separate native fields and readback from X51. |
| X53 Configure DRED signal response | W PDF103 | CFG, CONTROL | H region/wiring-dependent dispatch | No enrollment/DI wiring/profile inferred from a menu. Missing exact shared descriptor/compiler/result. |
| X54 Configure RCR signal response | W PDF104,118/119 | CFG, CONTROL | H DI combinations and dispatch mapping | Missing exact DI state/function table; 16-level HEMS mapping is not universal inverter behavior. |
| X55 Configure EnWG14a import control | W PDF104,119/120 | CFG, CONTROL | H region/wiring-dependent | Import power control is independent of export limiting. No generic current-account applicability or write rights inferred. |
| X56 Toggle controlled-load dry contact | W PDF104 | CFG, CONTROL | H physical load control; STS condition for some ET models | Missing exact port/relay target and state/result. A local topology edge is insufficient. |
| X57 Set controlled-load time window | W PDF104 | CFG, CONTROL | H schedule | Separate native relay/time/repetition contract; no implication from an EMS rule form. |
| X58 Set surplus-based Smart Load condition | W PDF104/105 | CFG, CONTROL | H load rating/minimum runtime logic | Missing reviewed surplus metric/rating/dwell semantics and compound result. |
| X59 Set SOC-based load control | W PDF105 | CFG, CONTROL | H off-grid protection/load function | Distinct from smart load, backup reserve and battery SOC lower-limit edit. |
| X60 Select generator control connection mode | W PDF105 | CFG, REL, CONTROL | H wiring/STS-dependent configuration | Manual distinguishes manual versus dry-contact automatic control. No direct generator control implied by device presence. |
| X61 Invoke microgrid forced charging start | W PDF108 | CFG, CONTROL | H one-time operation | Missing exact model/system prerequisites, action and device result; not immediate grid charging B16. |
| X62 Enable recurring microgrid start trigger | W PDF108 | CFG, CONTROL | H scheduled persistent function | Separate from X61, with independent schedule/restore semantics. |
| X63 Set lithium-battery maximum charge current | W PDF110 | CFG, CONTROL | H amperes; some models | Outside the five numeric inspection kinds. No invented current cap or local-register substitution. |
| X64 Set lithium-battery maximum discharge current | W PDF110 | CFG, CONTROL | H amperes; some models | Independent limit and missing value/range/result contract. |
| X65 Configure battery heating | W PDF110 | CFG, CONTROL | H product/BMS-dependent mode/window | Missing conditional availability, heating-mode units/schedule/result. Not proof that BMS will heat on command. |
| X66 Set off-grid recovery SOC | W PDF112 | CFG, CONTROL | H recovery threshold | Different from off-grid minimum SOC B22. Missing independent read/write kind and dependency semantics. |
| X67 Configure balcony energy-saving mode | W PDF112 | CFG, CONTROL | H restricted product family | Missing conditional descriptor/result; temporary App monitoring loss is not necessarily device failure. |
| X68 Configure preparation-for-trip charging | W PDF113 | CFG, CONTROL | H ESA ATHENA S2-specific function | Not a universal charge boost; missing target/product mapping and result. |
| X69 Set JA12 certification capacity | W PDF108/113 | CFG, CONTROL | V/H California-specific configuration | Separate from current installed battery capacity; missing entitlement/schema/readback, no guessed region applicability. |
| X70 Bind a meter | W PDF114 | CFG, REL, CONTROL | H system association; GoodWe meters | Missing exact dual-meter/coupling association setter/readback; reported topology is read-only. |
| X71 Run meter/CT auxiliary detection | W PDF114 | CFG, CONTROL, MAINT | H diagnostic | Missing task/outcome contract; existing CT-ratio display is not a test. |
| X72 Set external CT ratio | W PDF114 | CFG, CONTROL | H numeric calibration/configuration | Separate from X71, with exact meter/model/unit and accepted result needed. |
| X73 Enable WLAN control | W PDF114 | CFG, CONTROL, REL | H connectivity; local-network applicability | Missing accepted configuration transport/result. Does not create a current cloud-control prerequisite. |
| X74 Enable Modbus TCP monitoring | W PDF114 | CFG, CONTROL, REL | H connection configuration | Manual describes monitoring access; it does not prove Modbus write support, cloud setter mapping or current account rights. |
| X75 Configure WLAN network | W PDF115 | CFG, CONTROL, REL | H connectivity/secrets | No generic network credentials in chat/logs or raw metadata; exact supported flow unaccepted. |
| X76 Configure 4G APN | W PDF115 | CFG, CONTROL, REL | H communication/SIM settings | Missing kit-specific transport/applicability; cloud network profile record is not APN configuration. |
| X77 Keep Bluetooth enabled | W PDF115 | CFG, CONTROL, REL | H communications behavior | Missing exact model/setting semantics and readback; do not toggle as a research probe. |
| X78 Change local-access/hotspot password | W PDF115 | CFG, CONTROL, ACCOUNT | H device security | Distinct from SolarOne/vendor account passwords; no password extraction or reset in this audit. |
| X79 Configure FTP data upload | W PDF116 | CFG, CONTROL, ACCOUNT | H external data destination | Missing accepted destination/auth/data-transfer contract. Existing storage policy does not authorize another archive. |
| X80 Enable remote maintenance on logger | W PDF116 | CFG, CONTROL | H/V service enablement | Separate from owner remote O&M authorization A16; neither implies the other. |
| X81 Restore communication-stick factory settings | W PDF116 | CFG, CONTROL, REL | H destructive connectivity reset | Different from inverter reset X40; no exact affected network/password/result contract. |
| X82 Select HEMS total/per-phase power limiting | W PDF117 | CFG, CONTROL | H HEMS-specific control scope | Missing independent HEMS settings reader/compiler; inverter limit semantics cannot substitute. |
| X83 Set HEMS meter-communication-failure response | W PDF117/118 | CFG, CONTROL | H protection policy | Missing complete mode/action/limit fields; no assumption that failed telemetry safely means zero export. |
| X84 Request immediate on-grid recovery | W PDF121 | CFG, CONTROL | H action after documented manual power-on condition | Separate from remote shutdown and restart; no accepted cloud action/result. |
| X85 Set HEMS meter wiring mode | W PDF121 | CFG, REL, CONTROL | H physical wiring enum | Missing exact HEMS/meter context and readback; not chart phase selection. |
| X86 Configure time-sync server | W PDF121/122 | CFG, CONTROL | H device time settings | Missing source-clock/write/readback contract; never fix evidence timestamps by changing a device clock. |
| X87 Enable EV charger Plug and Play | W PDF122 | CFG, CONTROL | H EV product setting | No accepted SEMS+ EV configuration contract; existing EV engine classes do not prove native integration. |
| X88 Configure EV charging schedule | W PDF122 | CFG, AUTO, CONTROL | H device-native charging schedule | Missing single-session/recurring slot semantics, exact EV target and result. |
| X89 Set EV distance-per-kWh conversion | W PDF122 | CFG, REPORT | L/V presentation conversion | Missing native setting/unit contract; not charging efficiency or metered energy. |
| X90 Upgrade one firmware component | W PDF123 | MAINT, CONTROL, INFO | H component-specific upgrade | Distinct from U02 whole-device upgrade; version list ordinals cannot identify DSP/ARM/BMS components. |
| X91 Import firmware manually | W PDF123 | MAINT, CONTROL | H device-dependent binary upgrade | Missing file/version/signature/target/task/result contract. Local staged SHA is not applied firmware. |
| X92 Export inverter/device operation log | W PDF123 | MAINT, REPORT | R/task, potentially local-device transport | Different from operator history H10 and organization audit O11. Missing qualified log-export task/download/type contract. |
| X93 Export communication-module log | W PDF123 | MAINT, REL, REPORT | R/task | Separate log source/target and transport. HEMS export in W PDF122 requires same-router phone/HEMS; not universal cloud download. |
| X94 Export safety parameter file | W PDF123 | MAINT, REPORT, CFG | R device-specific export | Missing safety-country/context/file contract; metadata catalogue is not this export. |
| X95 Configure grid auto-test | W PDF123 | CFG, MAINT, CONTROL | H region-dependent test | Missing exact test preconditions, task/result and accepted device profile; no test run here. |

Battery Appendix W PDF111 names SOC Protection and Backup SOC Maintenance, which are candidate meanings for the two O60 protection switches. This audit deliberately does not assign them to first/second position or invent their wire encoding: main must correlate exact native descriptors and labels. The same page describes battery wake with product-specific electrical behavior; that reinforces that B25 is a physical action, not a read or a generic wake across all batteries.

Lead-acid configuration in W PDF108/109, the remaining grid-protection curve fields in W PDF86–99, detailed generator/microgrid fields in W PDF106/107 and conditional heat-pump App controls are documented but not fully modeled per field here. They remain explicitly open; no all-parameter or all-product completion is claimed.

## Immediate recommendations for main

### First: preserve action descriptors in the existing shared catalogue

This has the strongest immediate benefit with an already evidenced production read contract. It addresses the user's complaint that many functions within one screen disappear behind counts. It also avoids expanding the network surface merely to inventory visible functions.

Static facts at inspection:

- `ConfigurationCatalogueReader.configuration_catalogue(serial)` already exists and the local endpoint is `POST /api/devices/{id}/configuration-catalogue` in `app.py`.
- `adapters/goodwe_settings_catalogue.py` first resolves `get-related-sn` with discovered inverter SN and `menuCode:0`, accepts only exact self-resolution, then reads `getAllDeviceFunctionTabs` and `getDeviceFunctionTabMenus` for explicitly visible tabs. `quick_access` is excluded as a shortcut. These are existing source-evidenced paths, not proposed new endpoints.
- `functions(result)` in `adapters/goodwe_settings.py` already walks bounded `functionMenus` / `children` / `functions` / `relationFuncs`. The catalogue then discards the returned descriptors and keeps `parameter_count`.
- Battery settings inspection is a separate `menuCode:1` workflow. It recognizes `immediate_charge`, `stop_charging`, `end_charge_soc`, `bat_immediate_charge_power`, `soc_upper_limit`, `on_soc_lower`, and `off_grid_soc_lower_limit`. It does not model BAT1 battery-model options, two native protection switches or wake action.

Concrete implementation shape, **proposed extension**, not an already implemented contract:

| Concern | Required behavior |
|---|---|
| Shared output | Add a bounded presentation-only function descriptor collection to each category, retaining category/parent context and a stable response-scoped reference. Preserve count/partial/unavailable outcomes. Keep `source=VENDOR_CATALOGUE`, `source_timestamp=None`, `control_eligible=False`. |
| Native metadata | Independently project only reviewed fields/types. Present known labels through the shared VI/EN label map. If control type, label, unit, range dependency or enum choices are unreviewed, mark the descriptor unknown/unmapped instead of fabricating an editor. Do not pass raw vendor trees, addresses, scripts, permissions or arbitrary labels directly to HTML. |
| Value semantics | Catalogue visibility and declared display limits are not current values, supported writes or model safety bounds. Do not apply gain twice; existing numeric parser divides range endpoints by gain but does not rescale returned values by assumption. |
| Battery handling | Keep exact reported parent/port/index identity. A displayed child name, list position or SN suffix cannot become a writable battery target. Add enum/switch/action observation kinds only after their independent source contract is established. |
| Frontend | Make category contents inspectable/searchable in `configuration-inspection.js` and the existing Control side panel. Show unsupported action and reason instead of dropping it. Read-only inspection must not call control preview/execute or enable vendor actions. |
| Acceptance | Later isolated contracts should cover nested relations, duplicate/malformed IDs, bounded descriptors, unknown metadata, partial reads, changed binding/account during await and late UI replies. Main owns implementation/testing/native acceptance; none was run here. |

The small related FE repair is to display qualified reported firmware observations in the basic-information drawer using the existing INFO DTO. Retain numbered versions in source order and unknown component names; do not rewrite `device.identity.firmware`, commissioned profiles or canonical model identity. These facts remain valid even if main subsequently fixes the inspected gap; the implementation receipt must establish the later state.

### Next reusable read subsystem: vendor alarm page/detail observations

This fills four entry points with one shared reader: plant alarms, device alarm history, fleet alarm center and report/export inputs. A new display-only reader should precede canonical alarm ingestion when timezone/severity/recovery semantics are not yet established. It must not be misrepresented as the missing physical command-result producer.

The following current **public-client facts** were inspected without authenticating or calling the helpers:

| Public source | SHA-256 | Established fact / unresolved boundary |
|---|---|---|
| [Entry semsV2.5e067317.js](https://semsplus.goodwe.com/assets/js/semsV2.5e067317.js), 93,503 bytes | `5133a8d19ff3d079769d967c1c03fecbf6468f6b80a3d27a6636662c7f5196c9` | References the alarm helper and current callers. Does not establish account access. |
| [alarm.f658e9b5.js](https://semsplus.goodwe.com/assets/js/alarm.f658e9b5.js), 3,662 bytes | `2f6550c38ec343b6ca2c46d19be7be0022cb14b0ef35167ca206782dab057e75` | POST page/detail helpers use the alarm-service base with `/v2/alarm/page` and `/v2/alarm/detail`, returning envelope `data`. Separate confirm/star/delete/export/template/subscription helpers exist; their presence does not authorize mutation. |
| [user.e67670c1.js](https://semsplus.goodwe.com/assets/js/user.e67670c1.js), 7,977 bytes | `183a0cde2a3bd70abdd15105a00347f7ec1e87d66d935b3ad8bd2959328386f2` | Alarm base derives from configuration `semsAlarmPrefix` plus `/sems/sems-alarm/api`; region/host must remain validated. Do not hardcode a host from another account. |
| [Alarm page caller index.d875f0f3.js](https://semsplus.goodwe.com/assets/js/index.d875f0f3.js), 41,134 bytes | `ea7ccce698219931fdc308c64246a80ba865743d2d6bbefb361bd20c1c57d062` | Table uses `pageIndex`, `pageSize`, `dataList`, `total`, row key `warningid`. Plant queries include `stationId`; device queries include `sn`. Seen output fields include `stationId`, `devicesn`, `warningname`, `alarmLevel`, `faultClassification`, `happentimes`, `recoverytimes`, `duration`, `confirmed`, `starStatus`. Types, completeness and real-account response remain unverified. |
| [Alarm constants common.8d67b698.js](https://semsplus.goodwe.com/assets/js/common.8d67b698.js), 2,927 bytes | `e913911826e46bc785536beae6bc28c1d1dc5171bfdb3cdc39497ac9bb8b2d80` | Current caller maps occurring→0, recovered→1, all→omitted status; occurrence/recovery date selection maps `timeType`1/2. UI initializes a 90-calendar-day window. This is UI behavior, not a retention guarantee, source-clock proof or canonical severity mapping. |
| [Device helper device.c39cb337.js](https://semsplus.goodwe.com/assets/js/device.c39cb337.js), 4,386 bytes | `8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d` | Includes separate replacement-support/check helpers and reported-device relations. Request schemas/outcomes/rights for replacement were not established; never expose them as a generic replacement workflow. |

The web tool fetched the product/listing pages but rejected the large manual bodies and these JS asset URLs. Public Python HTTPS reads supplied the source bytes, without account/session material. One separate public `config.js` refresh timed out; no new successful regional-prefix observation is claimed from that attempt. No endpoint shown in the table was invoked. The exact date wire-format/timezone, alarm-detail request schema, response scalar/null shapes, per-account completeness and real error/authorization behavior remain open. They must be qualified before production calls/normalization.

Suggested shared contract, explicitly **not yet implemented**: bounded query with local site/device selection, explicit date basis, page and status; a vendor observation page/detail DTO carrying native display text/status, independent receipt, unknown source clock where appropriate, `control_eligible=False`, and completeness/partial/error reasons. The adapter must supply the committed plant/device identity rather than accept arbitrary serials, warning IDs, hosts or request bodies from the browser. Validate each row's scope before returning it; an absent plant/device identity requires a proven scoped alternative or rejection.

Reuse `app.py` vendor-read context, `guarded_read`, account budgets, session/CSRF/binding/credential/revision fences and bounded RAM policy. Keep one explicit page read; no automatic all-history crawl, background mirroring, raw-payload retention or opportunistic retries. Use the existing Incidents owner and shared side panel for display. Native acknowledgment/favorites/export are separate future actions with separate evidence and authorization.

Only promote events to existing `AlarmObservation` / `collect_alarms` after namespace/code/source-event ID, severity, active/recovered meaning and timezone-aware source timestamp are reviewed. `collect_alarms` already rejects unsupported provenance and does not treat an empty list as recovery. Preserve that boundary rather than forcing weak native display observations into canonical incidents.

## before_project reuse assessment for this slice

The existing [legacy-project audit](legacy-project-audit.md) and [vendor source audit](vendor-source-audit.md) were read first. Relevant implementation files, not just READMEs, were then reopened. No library was installed, imported as a controller, executed, copied or newly integrated here.

| Reference inspected | Concrete scope and pin/hash | Reusable finding and disposition |
|---|---|---|
| `ioBroker.goodwe-sems-main/lib/semsApi.js` | Local package1.0.11; MIT license inspected. Source SHA-256 `9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2`; [upstream](https://github.com/bueste/ioBroker.goodwe-sems) | Contains SEMS+ signing, telemetry, telecounting and related-device battery reads. Existing SolarOne transport/relationship reuse is preferable to another runtime. It does not supply the missing detailed function DTO, alarm lifecycle, warranty, cloud result or independent fresh configuration contract. Do not copy its host fallback, retry-on-error or debug-payload logging into the stricter shared reader. |
| `ioBroker.goodwe-sems-main/lib/notify.js` | MIT; SHA-256 `f652fb4077d84d5209829a0d627bdd04a48db259a628497003ce2d78a08050dd` | Actual adapter-event dedupe and Pushover delivery implementation; useful pattern for future local delivery. Categories include login/rate-limit/offline/adapter error, not a SEMS+ device alarm history or native subscription API. No provider was enabled/message sent. |
| `pygoodwe-main/pygoodwe/__init__.py` | SHA-256 `7c79908a61e3f21f6d9d4fbc9994325e22c803fda1f4724c3d3f869332106be3`; [upstream](https://github.com/yaleman/pygoodwe); existing audit records MIT | Inspected daily Excel export's job→file-path flow and monthly power-report method. They use legacy SEMS paths; no transplant to SEMS+ report/subscription/Download Tasks without current contract. Existing SolarOne formula-safe CSV/workbook generation is the appropriate reusable local owner. No example/customer data read. |
| `goodwe-master/goodwe/et.py` | MIT license inspected; SHA-256 `02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc`; local VERSION says `0.0.0-dev`, not a release pin; [upstream](https://github.com/marcelblijleven/goodwe) | Actual local `read_setting`, `write_setting`, `set_operation_mode` inspected. Some mode changes write several settings and ECO mode disables other slots. Retain existing pinned local driver integration; do not infer cloud named-switch/battery-model/wake encoding or BAT1 identity from local ET registers. No LAN access or competing controller requested. |

This is a relevant-source subset, not a claim that all before_project projects or every upstream revision were inspected. Predbat/EMHASS and other adopted shared modules retain their prior provenance/entitlement boundaries; no new adoption claim is made here.

## Unclosed evidence and acceptance work

1. Main should attach sanitized per-action native receipts for pending BAT1 meanings, catalogue descriptors and Basic metadata behavior. Preserve local menu visibility versus readable state versus actual rights as separate facts. Do not replace unavailable browser observations with claims about the user's account.
2. Main's catalogue/metadata changes need their own later code/test/native receipt. This audit did not touch those files or certify any pending patch. It identifies concrete deficiencies in the inspected state.
3. Physical control stays separate: exact target identity, reviewed compiler, uncached configuration acquisition, device-correlated result, bounded application/readback and explicit restoration remain main's work. No new public manual or action count supplies those missing proofs.
4. Native vendor alarm reads, complete warranty/download/guarantee workflows, upgrade history, reports/subscriptions, Workflow/dispatch, IV/consistency and upstream sharing each need scoped request/response and acceptance evidence. Main's concurrently added warranty reader is an implementation delta, not completion of every warranty action. Documented buttons remain discoverable gaps; they are not implementable writes merely because their labels exist.
5. Role/product/region variants, unseen ellipsis items, conditional drawers, hidden options and successful submission paths are not exhaustively covered. Replacement helpers were observed in public code, but a current SEMS+ replacement history/lifecycle was not established by this audit; older Classic manuals are not substituted as proof.

The deliverable is this action map and the concrete read-only extension recommendations. No tests, runtime change, physical operation, external message, rights bypass, deployment, registry edit or backlog edit was performed.

## Main implementation follow-through

After this static audit, main integrated the bounded catalogue descriptors, shared
firmware display, optional warranty API/UI and consistent live metadata owner.
[GW60 integration receipt](evidence/semsplus-gw60-integration-2026-10-28.md) records
actual affected tests and preserves native/hardware gaps. The matrix above remains
a time-scoped inspection; these changes close only the named software substeps,
not every action in a group or the336-row inventory.


### Later native/software delta, same date

The alarm owner row and missing-reader statements above describe the earlier
static audit. Later native inspection qualified the selected-device page, and
`VendorAlarmHistoryReader`/DTO/GoodWe adapter/scoped API/shared UI are implemented.
They observe one bounded page without persistence, canonical incident ingestion,
confirmation, favorites, detail, export or deletion. That does not complete the
Alarm group. Qualified native firmware-label display and historical callback
joins were also added; current physical application remains unaccepted. The
[integration receipt](evidence/semsplus-gw60-integration-2026-10-28.md#follow-through-native-pages-and-shared-integration-28-october)
records checks, actual QA and remaining scope.
