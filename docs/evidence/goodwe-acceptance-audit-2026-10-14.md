# GoodWe acceptance audit — 14 October 2026

## Decision

**NOT ACCEPTED as a complete GoodWe integration or reference-matched UI.**
Some read-only paths work with real data; passing fixture tests does not close the
source-clock, mapping, control or visual acceptance requirements.

Scope: existing authenticated local UI, station overview, consumption panels,
power chart and one inverter's operation/MPPT history. No device commands, account
changes, deployment or new production records. Customer identifiers, credentials,
raw responses and screenshots containing them are deliberately not stored here.
SEMS+ comparisons use the user-supplied images, not a simultaneous vendor session.

## Fresh regression evidence

- Backend: **363 passed, 2 dependency warnings, 15.92 s**.
- Initial browser run: **58 passed, 1 failed, 78.42 s**. The archive-error test
  required the raw `fixture_archive_busy` string to be displayed. This conflicts
  with the shared error-privacy boundary; the UI did show a safe failure message.
- Updated that test to require the safe failure and forbid the raw detail, while
  retaining the archive-access/navigation assertions. No production behavior was
  changed to satisfy the test.
- Final identical browser selection: **59 passed, 74.51 s**. These overlap the
  initial run and must not be added together. Ruff on the changed test and
  `git diff --check` passed. No application build was rerun: only test/docs changed.
- Temporary receipts: `/tmp/solar-goodwe-acceptance-be.log`,
  `/tmp/solar-goodwe-acceptance-ui.log`, `/tmp/solar-goodwe-acceptance-ui-final.log`.

Reproduce from the repository with `work/ui-venv/bin/python -m pytest`:

```text
tests/test_goodwe_plus.py tests/test_goodwe_adapter.py
tests/test_goodwe_connection.py tests/test_goodwe_sems_client.py
tests/test_goodwe_local_client.py tests/test_goodwe_power_curve.py
tests/test_goodwe_station_energy.py tests/test_goodwe_energy_allocation.py
tests/test_device_charts.py tests/test_device_period_charts.py
tests/test_device_reports.py tests/test_station_reports.py
tests/test_station_archive_history.py tests/test_vendor_station_clock.py
tests/test_energy_distribution.py tests/test_vendor_display_metadata.py -q
```

```text
ui_tests/test_goodwe_connection.py ui_tests/test_device_vendor_chart.py
ui_tests/test_vendor_station_report.py ui_tests/test_vendor_power_chart.py
ui_tests/test_vendor_energy_refresh.py ui_tests/test_energy_allocation.py
ui_tests/test_energy_distribution.py ui_tests/test_flow_scopes.py
ui_tests/test_station_history_picker.py ui_tests/test_live_refresh_recovery.py
ui_tests/test_live_scroll_position.py ui_tests/test_reference_style.py -q
```

## Live and visual findings

| ID | Priority / result | Evidence and acceptance requirement |
|---|---|---|
| GW-A14-01 | P1 / OPEN | Station power/SOC and receipt times changed during observation, but status remained unknown and the station showed zero fresh verified device measurements. The inverter explicitly lacked a verified measurement timestamp. This proves polling receives data, not end-to-end realtime freshness. Close with source timestamps/repeated-source detection and three same-scope vendor/local comparisons; never promote receipt time to measurement time. |
| GW-A14-02 | P1 / OPEN | The chosen inverter had AC/PV readings but its flow lacked grid, battery/SOC and EPS. Inventory included six linked records, only three with received native parameters. Complete exact scoped mappings where evidenced; retain unknown where unsupported. Do not borrow station values for inverter nodes. |
| GW-A14-03 | P2 / VISUAL FAIL | Overview's KPI/status/disclosure stack puts the main charts below the initial viewport. The seven energy tiles form a tall partial row above the consumption donuts even in expanded view. Reference consumption panels give prominence to the two distribution charts. Rework grouping/spacing and avoid repeated explanatory text; preserve provenance in an accessible disclosure. |
| GW-A14-04 | P2 / PARTIAL | Consumption labels now match “Tới Tải”, “Tới Lưới”, “Từ PV và pin”, “Từ Lưới”. Each observed donut's two percentages sums to 100%; the two different donuts are not one shared denominator. Gradient cards/rings exist, but panel proportions, typography, hierarchy and expansion arrangement do not match the supplied design. No pixel-difference acceptance was run. Theme independence remains required. |
| GW-A14-05 | P2 / OPEN | Station power shows one combined power/SOC plot, not the reference's synchronized tariff/SOC and power panels. PV/load colors and labels differ from the reference; axis ticks are irregular rather than rounded. Energy bars/heatmap live in a separate distant card. Unify navigation and visual tokens through shared interfaces; never invent tariff data. This audit does not establish that tariff data is available for this station. |
| GW-A14-06 | P2 / VISUAL FAIL | Inverter monitoring renders native fields and multiple empty local-history/diagnostic cards ahead of the useful vendor chart. Vendor navigation scrolls to a toolbar partially hidden under the dialog header. Operation and MPPT history do load successfully, but the default information hierarchy is not the reference device page. Prioritize supported monitoring groups and correct scroll offsets; retain unavailable groups as concise discoverable states. |
| GW-A14-07 | PARTIAL | Operation has six series and MPPT has three unit groups with eight channels each in the real UI. Existing evidence covers energy/status too, but those two were not freshly exercised live in this audit. Local verified-history panels still have no usable timed series. On-demand vendor history must not be described as a completed canonical warehouse/backfill. |
| GW-A14-08 | NEEDS REPRO | Expanded consumption returned to the normal page before the subsequent collapse action; no collapse/navigation was sent between observations. Expanded power remained available on the next inspection. Cause is not established: isolate native-browser fullscreen vs background updates before claiming a refresh regression. |
| GW-A14-09 | OPEN / SAFETY GATE | Control readiness remains unverified; no exact commissioned model/logger/firmware/range/readback acceptance was established. No physical command was sent. Correct gate behavior is not successful control acceptance and is not permission to bypass it. |

The displayed monthly history had days 1–14 of the current month. Future days are
not historical outages; the UI's “14/31” coverage phrasing needs elapsed-day-aware
review. A receipt's generic gap message alone does not establish which elapsed
intervals are actually missing. Same-period reconciliation of summary/import vs
allocation totals was not completed; different quantities must not be equated by
name alone.

## Next bounded work

1. Trace instantaneous GoodWe time and inverter-scope fields through adapter →
   shared report interfaces → UI. Obtain exact evidence before canonical promotion.
2. Repair overview/device hierarchy and chart grouping with synthetic populated
   fixtures matching the reference dimensions. Exercise desktop, narrow layouts,
   dark/light tokens, expansion and refresh. No copied vendor data is needed.
3. Reproduce GW-A14-08 separately; do not label a single observation a proven cause.
4. Re-audit functionality and visual output separately. Keep full GoodWe acceptance
   open until the required live, data and UI criteria are met.
