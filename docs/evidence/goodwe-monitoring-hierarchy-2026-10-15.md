# GoodWe monitoring hierarchy — 15 October 2026

Scope: complete the interrupted GW-UI-02 implementation, not whole-GoodWe
acceptance. Shared components remain vendor-neutral. No protocol mapping,
commissioning gate, physical command, external LLM, deployment or push was added.

## Implemented

- Backend `device_monitoring_flow` now recalculates display availability after
  device-specific AC/PV report fallback. Zero counts as an observation. Channel
  quality, source timestamp, receipt expiry and control eligibility are unchanged.
  This fixes a populated flow incorrectly describing itself as missing; it does
  not make vendor-reported readings verified realtime measurements.
- The two attributed consumption charts precede the seven independent energy
  totals. Totals remain keyboard-accessible in a disclosure; periods without
  attribution show them directly without changing the reader's disclosure choice.
- Donut panels use the supplied labels, colored background gradients and shared
  Poppins typography. Expanded desktop shows both panels side by side; mobile
  stacks them. Rounded caps remain within each sector even for tiny shares;
  reported zero has no colored arc and a full 100% ring has no seam.
- Fixed dark text inheriting a literal navy color instead of the theme ink.
  Shared buttons/dialog surfaces now consume theme tokens; no theme is forced.
- Device charts occupy a stable slot immediately after the device summary and
  before native fields/diagnostics. Refresh does not remount the chart or discard
  chart selection. Navigation accounts for the dialog header; the header now
  paints above scrolled expansion buttons. Authentication failure clears readings.
- Source/time and cadence explanations moved to accessible disclosures. Receipt
  age, expired-reading warnings, separate device scope and missing values remain.
- Station power colors follow PV yellow, load purple, battery green, grid blue,
  SOC teal. Rounded power bounds include zero and negative readings without
  modifying samples or sign conventions. SOC retains its separate 0–100 axis.
- Calendar coverage counts only dates through the vendor report date, not future
  days in the month/week. Unknown report dates have no invented denominator.
  Future-period and beyond-report observations are explicit; raw observations
  and independent sums are not rewritten. Current reporting day remains partial.

## Verification receipts

Run from repository root with `work/ui-venv/bin/python -m pytest`:

- **97 backend passed**, 2 dependency warnings, 10.07s:
  `tests/test_device_reports.py tests/test_device_workspace.py
  tests/test_station_reports.py tests/test_energy_distribution.py
  tests/test_device_charts.py -q`.
- **3 backend flow tests passed**, 0.01s:
  `tests/test_energy_flow_snapshot.py -q`.
- Initial hierarchy UI batch: 80 passed / 1 failed. Chromium refused viewport
  resizing while native fullscreen was active. Responsive fixtures now explicitly
  use the supported fallback; native fullscreen remains covered separately.
- Subsequent broad UI batch: **83 passed / 3 failed**, 152.75s. The three failures
  were old coverage assertions already collected before their test edits. The
  corrected complete `ui_tests/test_energy_views_extended.py` rerun was **11
  passed**, 13.84s. Do not sum overlapping runs as unique tests.
- Final affected UI after disclosure/state/header fixes: **38 passed**, 43.18s:
  `ui_tests/test_monitoring_hierarchy.py ui_tests/test_device_report.py
  ui_tests/test_live_refresh_recovery.py ui_tests/test_vendor_energy_refresh.py -q`.
- The broad batch also includes device vendor charts, reference style, energy
  distribution/allocation, station-history picker, vendor power chart, scroll
  preservation, expansion and calendar tests. No customer session is used by
  automated tests; fixture traffic is isolated and outbound-blocked.
- Ruff (`src tests ui_tests`), syntax of all 74 static JS files, wheel/sdist build
  and diff whitespace checks passed. Source inventory regenerated; counts are
  inventory, not a completion percentage.

## Visual and live-read check

Inspected synthetic screenshots in `work/qa-goodwe-hierarchy/` at 1440 and 390px,
light and dark. This found the inherited dark-ink bug, which was fixed and covered
by a computed-color regression. Desktop/mobile placement and horizontal overflow
are asserted. Screenshot references contain synthetic values only.

Authorized local browser login used existing autofill without reading or saving
credentials. Actual overview showed both attributed charts before totals. Expanded
consumption remained open through the observed refresh interval, then collapsed
normally. The previously intermittent fullscreen issue is not proven resolved.
Actual inverter operation chart loaded and appears ahead of native readings;
chart navigation no longer hides its heading. Reloaded history displayed 15/15
through the report date instead of 15/31. No customer screenshots or raw payloads
were saved into the repository.

## Acceptance remains bounded

- GW-A14-03/06: hierarchy/navigation defects repaired with fixture and live-read
  observations; this is not exact mockup/pixel acceptance of the whole page.
- GW-A14-04/05: visual progress only. No measured pixel-diff acceptance. The station
  still lacks the reference's tariff/SOC + power synchronized two-panel contract;
  tariffs were not invented. Other sidebar visual acceptance remains open.
- GW-A14-01/02/07/09 remain open: instantaneous source clock, exact inverter-scope
  battery/grid/EPS mapping, canonical long-history coverage and hardware control.
- GW-A14-08 remains an intermittent issue needing repeatable reproduction; one
  successful live expansion interval is not proof the earlier observation cannot recur.

Next: obtain an exact read-only source-time/field contract through the adapter
interface; independently consolidate station power/energy/heatmap navigation and
the remaining device diagnostics hierarchy, with populated reference QA. Never
promote collection receipt time or station totals into inverter measurements.
