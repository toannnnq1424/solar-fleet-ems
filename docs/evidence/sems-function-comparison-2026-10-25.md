# GW-44 — SEMS+ function audit and shared comparison

25 October 2026, continuing the batch opened 24 October. Working tree on
`fix/real-data-engine-integration`, HEAD `2e6b893`; substantial preceding changes
preserved. This is a software/UI receipt, not whole-GoodWe commissioning.

## What was actually inspected

The existing authorized SEMS+ session was used through the ordinary browser UI.
All six root menus and all three Analysis entries were opened. Plant dashboard,
comparison builder/result, inverter and logger detail, alarm All/recovered states,
station report selection, IV tabs and battery-consistency/service entry pages were
observed. Selection and view changes only: no control switch, save, subscription,
IV scan, consistency analysis, export, account/plant creation or deletion was
submitted. Menus, form controls and returned readings do not prove command support.
No raw page dump, encoded customer URL, customer readings or screenshot enters Git.

| Native surface observed | Visible workflow | SolarOne owner / disposition |
|---|---|---|
| Plant list | Name/SN/address/email filters, operating-state tabs, grouped table, pagination, column options, new-plant entry | `#plants/main`; actual discovery/filtering exists; full portfolio/pixel and physical provisioning remain open |
| Plant dashboard | Dashboard/Equipment/Alarm, weather/update, flow variants, parallel topology, health, generation/income/environment cards | Overview shared owners; no artificial health/income or inferred wiring; source authority and pixel parity remain open |
| Plant chart | Power curve/Energy monitoring/Heatmap, phase toggle, date and peak cards, comparison shortcut | Existing shared chart/history/calendar; synchronized tariff + SOC upper plot and signed lower plot still missing |
| Consumption/flow | Independent date/period; `Phát điện AC`, `Tới Tải`, `Tới Lưới`, `Lượng điện năng tiêu thụ`, `Từ PV và pin`, `Từ Lưới`; Sankey source/destination | Existing energy attribution owner; each split has its own denominator, unavailable allocation remains unknown |
| Inverter inventory | Inverter/logger/meter type tabs, state filters, plant grouping, names and SN secondary, configurable columns | Devices and shared equipment catalogue; no serial-specific branches |
| Inverter detail | Illustration, signed current AC dial, rated output, energy periods, operating data, MPPT/energy/status tabs | Existing monitor/dial/metadata/native chart owners; connected-battery popover and qualified port relationships still incomplete |
| Inverter working mode drawer | Current operating mode; Self use/default, Backup, TOU, Peak Shaving, Smart charging | Shared Control owner; current mode is distinct from editable switches. Compound native forms and actual result/fresh configuration acceptance remain open |
| Remote dispatch drawer | Independent remote shutdown switch | Inspected without toggling; not merged with export, battery or mode commands |
| Logger detail | LAN/online, explicit dependent inverter/meter groups; power/signal/status chart tabs; SOC/peak/mode/run/demand entries | Devices/Network/Topology owners; source-qualified parent relations needed, no suffix-based pairing or aggregate copies per inverter |
| Meter inventory/detail | Separate meter type/status, energy counters, signed total active/reactive/apparent power, PF/frequency/CT ratio and phase table; power/energy/status chart tabs | Devices/Data owner; meter readings must not inherit inverter or plant timestamps |
| Alarm center | All/occurring/recovered; occurrence range; severity, start/end/duration, confirmation, device/component, pagination | Existing Incidents owner; internal acknowledgement is independent of physical recovery. Native historical completeness and code semantics are not yet accepted |
| Reports center | Station statistics/operation, income/generation, multiple stations, inverter operation/comparison, My reports/subscription entry | Reports owner; station selection and month statistics were viewed. No subscription/export submitted; PDF/email and full native report coverage remain open |
| Comparison builder | Plant/equipment modes, inverter/rack category, target tree, grouped metrics, selected basket, Create results | **Implemented this batch** under `#reports/comparison`; bounded shared snapshot contract, not a full native historical report clone |
| Comparison result | Grouped matrix, day/period, 5-minute time selector, Total/Average switches and trend targets | Grouped selected-metric matrix implemented. Historical cursor, totals/averages/trends remain absent until a qualified common interval contract exists; no fake switches |
| IV diagnosis | Wiring/inverter configuration, module library (brand/type/model/electrical parameters), module configuration and bulk entry | Maintenance/Data responsibility; actual IV scanning and module configuration lifecycle are unbuilt, not accepted from a menu |
| Battery consistency | Last analysis, plant/device choice and analysis entry; unavailable/disabled state | Maintenance responsibility; no analysis was launched and no successful diagnosis invented |
| Service center | Notifications/news, after-sales/contact, warranty, AI helper, manual, feedback, About | Help/Maintenance responsibility; entries observed, external submission/support/AI services not exercised or copied into product claims |

The audit covers visible account-accessible surfaces, not every hidden role,
firmware-dependent branch, destructive action or successful hardware outcome.

## Reference images

Main revalidated all 35 repository files and all 42 explicitly supplied originals
from 9/11/12/15/16/24 October: **77 files**, dimensions and SHA-256. The 15 private
9 October duplicates are byte-identical and match the old digest manifest.
[Per-file main receipt](mock-reference-digests-2026-10-25.md).
Main also viewed all seven contact sheets made from those exact originals; the
full-size images already embedded in the conversation informed detailed review.
Contact sheets and QA images remain outside Git. This checks composition and
functional requirements; it is not a matched-viewport pixel-diff certification.

The interrupted sidecar's [draft](mock-reference-audit-2026-10-24.md) supplies a
26-screen owner/gap map and claims 22 additional older references. Its final
per-file table was not delivered, so its 99-file count remains provisional.
Neither failed sidecar is an active agent or a completed independent acceptance.

## Implementation

- New vendor-neutral `comparison_api.py` catalog/query over existing qualified
  station/device/information DTOs. No vendor request, command, historical storage
  or register/profile semantics added. Viewer access is allowed within site scope.
- Exact selected targets (1–5), metrics (1–24), period and request fields are
  validated. Foreign or missing target rejects the whole request. Principal,
  site/device/integration/binding and identity context are rechecked before output.
- Latest power and selected day/month/year counters are separate. Watt values
  become kW once; signed AC/battery/grid retain sign; zero remains zero; missing or
  expired values show a dash. Each cell retains its independent source, receipt,
  original vendor clock and available energy date bounds. No cross-device totals,
  interpolation, nearest-time substitution or borrowed station values.
- Shared equipment labels/type families/numeric ordering and qualified reported
  aliases make inverter 1/2 clear; SN stays secondary. Operator naming wins.
  Search includes a qualified alias; ordering occurs before pagination. Identity
  observations never mutate the commissioned device or confer write authority.
- One Reports subtab, three compact selection blocks, selected-metric basket,
  editable choices and grouped result matrix. Plant chart and device monitor
  shortcuts use this same owner. Stale async replies are discarded; visible
  receipt expiry and failed refresh clear values. Fixed UI labels are restored
  from an allowlist after dynamic-value redaction, preserving privacy filtering.
- `app.css` is still the only stylesheet. VI/EN and light/dark use shared tokens;
  one-target mobile results fit locally, multi-target tables scroll inside their
  block. Technical/source information is collapsed or attached to a value.

The before_project assessments/adopted modules remain available behind their
existing interfaces. This task composes current SolarOne DTO/catalogue/receipt
primitives; no new upstream runtime, protocol fork or proprietary UI code was
transplanted for comparison.

## Verification and live receipt

Final related BE run: **249 passed / 42.92s / two existing dependency deprecation warnings**, eight files including comparison, information, device/station reports, privacy, reports, security and registry. Final UI identity/layout run: **30 passed / 55.56s**, five files including all six new comparison cases and shared naming/topology/reference style. Earlier **50 passed /104.01s** covered the broader eight-file UI set (chart/detail/sidebar/copy/history); final30 overlaps that run and is not additive. Post-dark/mobile correction9 and intermediate6/30 also overlap. No replacement full BE/UI suite was run in GW44; GW43 full-suite receipts retain their original failures/corrections.

Initial new comparison UI fixtures incorrectly counted a mobile-hidden navigation role; its assertion was corrected without forcing the mobile menu open. A real missing device-shortcut context, false redaction of a fixed Basic heading, mobile horizontal sizing and dark row-header background were corrected and verified. Native QA then caught unknown names sorting before an identified inverter; generated presentation labels now sort/search separately, do not become reported identity and are grouped by plant. Two new BE fixtures initially omitted a required firmware outcome / assumed unrelated device names sorted later; another alias search needed explicit site scope because the same generated name may exist at several plants. Corrected fixtures are in the final249; earlier failed receipts remain in local logs.

Ruff, linked JS syntax, package/privacy and runtime receipt are finalized below. This is still a bounded comparison software workflow, not whole-GoodWe or whole-reference acceptance.


Final integrity: Ruff over src/tests/ui_tests, linked syntax for **85 JS assets**,
**80** identical source/packaged registry records, inventory and diff check passed.
Wheel and sdist build/privacy checks exclude work, screenshots/reference images,
logs, databases and private reference storage; every shipped static asset and the
new comparison module match current source bytes. Exact package hashes are retained
in the local packaging receipt; documentation updates do not certify deployment.

Live QA used an ordinary authorized autofill login, not a copied cookie/database
session. New comparison catalog, type grouping, inverter order, generated-name
search, two selected targets/four metrics and grouped result were checked. After
restart the matrix first showed unavailable dynamic data; three explicit read
attempts correctly deferred (account budget/busy collector), without bypass or
reset. After the background collector completed, a local query showed both
inverters' own reported model/rated output, negative AC and known zero generation.
No customer readings/identifiers are transcribed here. Screenshot
`gw44-comparison-live.png` stays in the chat artifacts outside Git; the tab is a
user-facing deliverable. The temporary native audit tabs were closed.

Final runtime is one vanilla READ ONLY controller **34935**, session3410, localhost
8765, same data directory. Earlier9022/33113/34143 were replaced during QA; transient
TERM shutdown was resolved by the existing instance lock, with only one final
listener. No test/agent remains active. No physical command, getter probe-slot
reset, historical retention change/purge, quota increase, credential change,
commit/push or deployment occurred. Post-live readonly SQLite counts:
commands/samples/durable latest/station reports/vendor snapshots/observation
receipts/vendor payloads/alarm reports **0**; mode **VENDOR_ON_DEMAND**; DB
**2,621,440 bytes**. Two prior static identity observations are preserved. New
comparison queries do not create archive or command records.

Still open: the native historical time cursor/Total/Average/trends and synchronized
tariff panel; qualified connected-battery/parent/port relationships; full native
compound forms, stable actual result and genuinely fresh configuration readback;
complete native alarm history, other model/firmware evidence and matched-viewport
whole-reference acceptance. These are implementation/acceptance gaps, not missing
login permission or proof supplied by mock data.
