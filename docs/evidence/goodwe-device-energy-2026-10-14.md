# Device energy/status continuation — 14 October 2026

## Opening handoff

User requested continued GoodWe implementation. Prior batch completed operation/
MPPT device history and admin Google/OSM selection. Evidence: device-chart document
(213 BE/59 UI scoped) and map-provider-choice document (73 BE/22 UI scoped).
Overlapping counts are not summed. Whole-vendor acceptance remains open.

Current dirty branch is preserved. The user previously requested no vendor-backlog
edits, so this document records the continuation instead. No commit, push, physical
command, production configuration switch or external AI data transfer is planned.

Next: inspect advertised device energy/status read contracts, confirm source clock,
units and bounded response on the authorized HK inverter before extending the
optional shared interface. Then implement BE/FE/tests together and run consolidated
verification. Unsupported semantics remain unknown, not guessed from SEMS labels.

## Contract and implementation

- Inspected official `index.c4cc38dd.js`, `index.module.7fffb0c5.js` and
  `common.85c4ae01.js` on 14 October. No vendor source/artwork copied. A scoped
  search of the existing community snapshot did not establish these routes.
- Single-controller diagnostic under the existing lock confirmed the advertised
  `electricity_histogram` and `work_status_pie` groups on one HK INVERTER.
  Energy uses `timeSeriesData`, granularity `2`, station-local start/end. Observed
  14 date-only buckets, `proPvStats/proCharStats/proDischarStats` in kWh.
- Status GET `equipments/{sn}/work-status-chart` takes stationId/date; observed
  `{start: HH:mm, end: HH:mm, type: 5}` intervals. Official client maps integer
  0–9 to offline/online/fault/standby/shutdown/running/charging/discharging/idle/
  maintenance, and end `00:00` to midnight. Other states are client evidence,
  not live-accepted. Unknown codes/gaps remain unknown, never inferred offline.
- Shared optional DeviceChartReader extended with periods and neutral intervals.
  Native mappings remain adapter-only. Day/week/month energy uses daily buckets,
  31-day selection window, <=31-day request, explicit station clock and bounded
  cache. Strict finite values, units, ordered dates and nonoverlapping intervals.
- UI adds grouped energy bars, complete-coverage totals, date/period navigation,
  keyboard inspection/table, and 24-hour status ring with interval durations.
  No canonical/control promotion, warehouse backfill, map-provider switch or
  external AI transmission. No vendor-backlog edit.

## Verification

- Initial consolidated BE run exposed one uncaught response-day mismatch; fixed
  API to reject malformed adapter responses with a controlled safety error.
- Final scoped BE: **82 passed**, two dependency deprecation warnings,
  `/tmp/solar-device-period-be-final.log`.
- Expanded UI: **28 passed**, `/tmp/solar-device-period-ui-final.log`; after final
  toolbar polish, **10 device-chart UI tests passed** again
  (`/tmp/solar-device-period-ui-polish.log`). Counts overlap; do not sum.
- Ruff, all 74 JavaScript syntax checks, diff whitespace check and wheel/sdist
  build passed (`/tmp/solar-device-period-build-final.log`). Inventory regenerated.

## Live QA and recovery

- Logged in using prefilled credentials through the normal UI under the user's
  prior authorization. No password read/output/extraction or authentication bypass.
- Actual inverter loaded all four advertised groups. Daily and 1–14 October
  energy columns showed separate generation/charge/discharge totals; daily zero
  discharge was preserved. Month date ticks and compact controls visually checked.
- Actual status returned 00:00–06:21 running; the remainder was gray/unreported,
  not extrapolated to running/offline. Status ring/table are native history, not
  commissioned uptime or a guarantee of streaming real-time telemetry.
- One controller restarted after final BE changes; PID 28615 listens on 8765,
  `SOLAR_WRITES_ENABLED=false`. An immediate first read before discovery returned
  `device_discovery_required`; normal Retry succeeded after discovery completed.
- Private screenshots stay under ignored `work/qa-audit/`; no customer identifiers
  or raw telemetry are added to tracked evidence. No commit/push/deployment.

## Remaining scope / next action

This completes the bounded device energy/status slice, not all GoodWe. Long-range
history/warehouse backfill, other regions/models, source-clock validation for
instantaneous telemetry, licensed hardware write/readback acceptance and full
mockup/pixel acceptance remain open. Next inspect startup/discovery readiness UX
and remaining GoodWe sidebar read workflows against actual advertised capability;
reuse the shared interface, do not remove safety locks to claim completion.
