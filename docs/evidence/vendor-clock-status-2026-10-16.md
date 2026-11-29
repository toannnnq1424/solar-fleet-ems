# GW-DATA-19 — monitoring source-clock assessment

## Result and boundaries

Shared monitoring now distinguishes CURRENT, STALE, FUTURE, RECEIPT_STALE and
UNAVAILABLE source-clock states. No vendor-specific UI branch, new canonical
sample, accepted profile, command readback or physical write was introduced.
The live station has an explicit source clock and UTC offset; individual
inverter telemetry still lacks a verified measurement clock. Station time is
not borrowed for device observations.

## Defect and correction

Previously `Controller.reported_station` compared source time only against the
current clock. A source timestamp originally ahead of its receipt could become
fresh when wall time caught up, without a new stored report. Assessment now also
compares against that report's original receipt with the existing five-second
tolerance. The frontend independently enforces this constraint before motion.

Repeated source time keeps the source deadline fixed even if a newer receipt
arrives. Receipt freshness is assessed separately. Explicit offsets outside
±14:00 or with invalid minute components are rejected; overflow stays unavailable.
Existing 300-second/configured-cadence windows are unchanged, not vendor SLAs.

The shared source disclosure and network view display vendor update time,
SolarOne receipt time and a dedicated status badge separately. The badge updates
while mounted, without requests, and releases its timer when disconnected.
The network label no longer describes the station aggregate update clock as an
individual-device measurement time. Native instantaneous values remain reported
data, not verified control inputs.

## Research limits

Revisited the [maintainer repository](https://github.com/TimSoethout/goodwe-sems-home-assistant)
and release/issue search on 16 October. Read the already pinned MIT checkout
`72c06c72caf0600272ca2ac17db6474af60d59ae`, specifically
`custom_components/sems/sems_api.py:getWebInverterTelemetry` (1955–2038).
That reader flattens numeric telemetry; it does not establish device measurement
timestamps. No upstream code copied or executed, no new adapter mapping/profile,
and no change to existing source-registry claims. Public polling descriptions
do not establish a per-device real-time SLA. No new credential or portal access
was needed or inferred for this correction.

## Verification

```text
python -m pytest tests/test_vendor_station_clock.py
  tests/test_vendor_display_metadata.py tests/test_goodwe_plus.py
  tests/test_device_reports.py -q
70 passed, 3.44 s; two existing dependency deprecation warnings

python -m pytest ui_tests/test_vendor_clock_status.py
  ui_tests/test_energy_flow_states.py ui_tests/test_vendor_station_report.py
  ui_tests/test_sidebar_device_data_network.py -q
17 passed, 32.55 s
```

Coverage includes future clocks that must not recover merely by waiting,
repeated source timestamps, expiry boundaries, unknown timezone, malformed
offsets, overflow, receipt expiry, preservation of history/zero values and no
control promotion. Synthetic mobile VI/dark and EN/light screenshot inspection
passed; artifacts are ignored under `work/qa-vendor-clock/`. Ruff, all 77 JS
syntax checks, final wheel/sdist build, inventory and whitespace checks passed.
The earlier 69-test run overlaps the final 70 and is not additive.

## Live QA

Stopped only the previously verified controller and started one replacement with
the same data directory and `SOLAR_WRITES_ENABLED=false`: PID40580/session15144,
loopback8765 at handoff. Existing admin session remained valid. Source disclosure
in the real Overview visibly showed vendor update 11:39 and SolarOne receipt
11:40 (16 October), explicit UTC+07:00, and the new current-clock badge. This is
one live source/receipt observation, not three vendor-versus-local comparisons.
No customer screenshot/raw payload committed. Archive policy remains revision1,
512 MiB; 5,522 receipts/163,752 observations at the read-only recovery check.

Remaining: verified device clock contract, full settings/fresh readback and
control transport, historical backfill, technical channel presentation and
whole-GoodWe/reference-style acceptance. These are not closed by this slice.
