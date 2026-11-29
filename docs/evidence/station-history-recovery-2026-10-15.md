# Station history correctness and acceptance wording — 15 October 2026

## Implemented scope

- The shared `vendorPowerHistory` clears the previous chart/table immediately when
  loading another archive day, including restored preferences. Busy state, a
  selected-date error and Retry distinguish pending/failed reads from actual data.
- Separate archive/live revisions prevent stale replies overwriting selection;
  expansion does not cancel an archive read. Returning to Latest during an old
  in-flight read queues recovery without waiting for the next 15-second interval.
- Inert/hidden charts do not poll; focus-out and visibility/expansion events recover
  local reads. Unmount retires replies/listeners. Phase/table/channel preferences
  remain scoped. No vendor cadence, timestamps, values or write gates changed.
- Shared segmented tokens fix selected contrast in both themes, equal mobile
  controls and theme-aware date fields. Source wording is vendor-neutral.
- Device KPI now says Control verified, with an explanation that it counts devices
  having at least one verified control capability, not whole-device acceptance or
  monitoring. GoodWe setup guidance no longer statically asserts that all real
  accounts are unaccepted; account-specific results and control are separate.

## Verification

- Initial selected browser run: 35 passed / 1 failed, 76.12 s. The new pending-live
  test installed its fake clock after the timer was created; moving installation
  before mounting fixes the harness without changing production timing.
- Corrected selection: **28 passed, 55.94 s**:
  `test_station_history_recovery`, `test_station_history_picker`,
  `test_vendor_power_chart`, `test_ui_readiness`, `test_goodwe_connection`.
  Selections overlap and are not additive.
- Backend history/clock/power-curve regression: **52 passed**, two dependency
  warnings, 2.01 s. No backend code was changed in this slice.
- Ruff, shipped JavaScript syntax, build without isolation and diff checks passed;
  source inventory regenerated. Synthetic light/dark VI/EN 1280/390 captures are
  ignored under `work/qa-station-history/`; the narrow light capture was inspected.
- Previous localhost listener was absent. Started one READ ONLY controller using
  the existing data directory, listener PID 10313 at verification. Browser opened
  the login screen with empty fields, so this slice has **no new authenticated live
  data acceptance**. No credentials read from storage, fixture production seed,
  physical commands, commit, push or deployment.

## Actual control gap (not a missing-user-permission claim)

User authorized GoodWe physical control tests on 15 October, then explicitly
delegated selection of timing/ranges provided tests avoid significant adverse
effects and abrupt changes. Do not ask for that general permission again.

Code inspection: GoodWe's plugin has `compile_intent=None`;
`adapters/goodwe_control.py` has empty `CONTROL_PATHS` and always raises
`intent_mapping_unknown`. `GoodWePlus` inherits read-only transport; generic
configuration/send/order methods reject rather than perform SEMS+ control.
Local GoodWe packet compilers are a different transport and are not evidence of
a commissioned SEMS+ write/readback implementation. Thus this is missing
engineering, not merely a profile checkbox or lack of the user's authorization.

Next: establish actual SEMS+ per-device configuration, permission, unit/range and
command/result/readback contracts, then implement through the shared command
planner. Choose test values only from reviewed contracts and fresh baseline;
exclude shutdown/restart/grid-code/protection changes and sudden dispatch. One
device and one parameter at a time. An uncertain result stops further writes;
never blind-retry or restore over another operator's newer setting. No physical
write was attempted in this slice; the current controller stays READ ONLY until
an exact bounded plan and its execution prerequisites are ready.

Public research lead, not an accepted device contract: the maintainer's
[SEMS+ integration README](https://github.com/TimSoethout/goodwe-sems-home-assistant)
describes remote-permission-dependent control and downtime (production pause).
Downtime is **not** selected as a harmless first test. This newly inspected live
README is not a pinned implementation input; before reuse inspect its exact
revision, source, license and tests. The official
[SEMS+ manual](https://br.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-APP_User-Manual-EN.pdf)
was located by search but could not be opened in this pass; no detailed parameter
contract is claimed from it. Existing MIT attributions remain unchanged.

Whole GoodWe acceptance, instantaneous device clock/mapping, synchronized chart
grouping, complete UI parity, historical backfill and physical acceptance remain
open. Neither successful login nor fixture tests close these items.
