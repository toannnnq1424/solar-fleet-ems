# GW54 — collector fairness and mounted battery updates

26 October 2026. Working tree `fix/real-data-engine-integration`, HEAD
`2e6b893`; existing dirty files preserved. No commit, push or release deployment.

## User direction and live verification boundary

The user rejected simulator screenshots as live acceptance and requires the
actual authorized SolarOne/GoodWe account in the Codex in-app browser. No new
fixture screenshot catalogue or ZIP was produced for delivery. Existing isolated
test transports remain internal software tests; they are not operational data
and do not establish vendor, visual or physical acceptance.

The existing IAB tab read returned `Local browser use is disabled in Work
settings`. Opening SolarOne with `open_in_codex` returned `queued`, which is not
proof of a displayed or accessible page. Native access to the Codex application
was independently rejected by its safety policy. The user subsequently reported
enabling browser access and reaffirmed tab-read permission. Both a subsequent
tab read and one clean REPL reconnection still returned the same Browser Use
error. This establishes the observed tool failure only, not that the user's
visible browser is disabled or that their authorization is missing. No alternate
browser, session extraction, authentication bypass or feature-policy edit was
used to circumvent it. Final native UI verification remains open.

## Concrete fixes

1. **Repeated priority reads could starve other devices.** The collector replaced
   the last rotating member with the requested device but advanced the cursor by
   the entire batch. Repeatedly preferring the same device could therefore skip
   the same displaced targets indefinitely. A regression reproduced this for
   batches of1,2 and5; a full10-device batch was unaffected.

   The shared collector now advances only past rotating devices actually
   selected. With one slot, it alternates a priority request with the displaced
   rotation member. The rotation offset is normalized to current inventory
   length. Limits, account cadence, vendor budgets, atomic persistence and
   binding checks are unchanged. No vendor/serial-specific scheduling branch or
   extra call is introduced. This guarantees scheduling opportunity under
   repeated preference; it does not guarantee a successful vendor response.

2. **Duplicate vendor rows were ambiguous.** Two replies for the same requested
   device could previously overwrite each other in one batch. The collector now
   rejects the complete duplicate batch atomically. It does not keep the last
   row or advance the cursor. Foreign-device and malformed-response checks remain.

3. **Open battery disclosures could retain old child readings.** A scoped live
   event updated the parent report in place during focus/fullscreen interaction,
   but omitted the new related-equipment data. The common device monitor now
   passes both. Related battery rows update their own receipt, SOC and power in
   place, preserving an unchanged focused link and open disclosure. Identity,
   membership and parent/port context remain explicit; removed children are
   removed, invalid/foreign relationships clear the old rows, and new children
   can appear on an existing report. Missing, zero, sign and small-power
   precision remain distinct. Child receipts never inherit parent/sibling
   timestamps or values. No summed, copied or inferred battery data is added.

These changes use the existing collector/related-equipment interfaces and shared
components, so other adapters can reuse them. They add no sidebar, stylesheet,
control profile, mapping or command authority.

## Executed checks

| Scope | Result |
| --- | --- |
| Initial collector reproduction |3 failed /1 passed; repeated-priority starvation reproduced |
| Related direct/nested battery update regression |2 passed in3.83s |
| New-child arrival and repeated direct/nested update follow-through |3 passed in5.39s;2 overlap the preceding UI scope |
| Collector/controller/cache/archive pressure/relationships/deadlines/plugin tests |150 passed in20.38s |
| Related battery/scoped events/recovery/expiry/port context/device report UI contracts |58 passed in74.08s |
| Ruff over src/tests/ui_tests |Passed |
|90 JS module syntax/import/export checks |Passed; does not execute the app |
| Git diff whitespace check |Passed |

Receipts: `work/gw53/gw54-collector-final.log`,
`gw54-realtime-ui-final.log`, `gw54-battery-live-ui.log`. All automated tests
use owned isolated test servers/transports and block external vendor access.
No actual account or hardware was used by those tests. Counts are scoped and
overlap earlier runs; this is not a full-suite or live-acceptance claim.

Before reload, counts-only inspection of the actual runtime found10 device
targets,5 received in its last rotation,6 structural relationships, a successful
collector cycle and zero commands, samples or durable vendor-history rows.
`VENDOR_ON_DEMAND` and23 current served static file checks were retained. No
private payload, credentials or session data was exported. Runtime reload and
post-reload collection evidence are recorded in the final checkpoint below.

## Runtime and package follow-through

After these checks, the verified existing controller6317 received one graceful
shutdown. Port8765 was verified vacant and the ordinary account read gap was
preserved (87seconds after stop before reopening). One replacement controller
19158/session75804 serves the same data directory with
`SOLAR_WRITES_ENABLED=false`. It loaded the shared collector changes;23 served
static files matched current source bytes. No additional controller, account
budget increase, control probe or settings read was introduced.

Counts-only health checks observed successful actual GoodWe collector cycles at
20:16:04 and20:17:07 UTC+07:00, each5 received from10 targets, without a station
report error. After the second cycle the rotation offset was0 and the new
`priority_deferred` flag was false. These are collection/rotation receipts, not
proof that every source measurement advanced or a native UI rendered it.
Database size remained2,641,920bytes with6 structural links and zero commands,
durable samples, latest/station reports, vendor payloads, observation receipts,
rows or mode/report archives. The existing VENDOR_ON_DEMAND policy remains.
Final health receipt at20:20 UTC+07:00 again found a successful actual cycle
(last_success20:20:18),5/10 received, no station report error, all23 static files
current, zero commands/durable samples and the same policy. Receipt:
`work/gw53/gw54-runtime-final.json`. Native rendering remains unverified.

An obsolete project-owned `tests/ui_fixture.py --port8767` listener, running
since an earlier session, was separately verified by command, repository cwd and
listening PID, then gracefully stopped. No fixture data was installed in actual
SolarOne and no files were removed. Current owned automated test servers had
already terminated. This cleanup prevents confusing that stale test listener
with the actual8765 instance; it does not remove the internal test suite.

Build succeeded:309-member wheel and775-member sdist. All305 application/source
files matched package bytes; source registry86 records matched, and the package
privacy scan found no runtime database, credentials, cookies/HAR, local work,
before_project collection or customer screenshots. Receipt:
`work/gw53/gw54-package-final.json`. This is a software package check, not a
release or acceptance. No additional screenshots/ZIP were delivered.

## Still unfinished

GoodWe cloud fresh configuration, a correlated terminal result/uncached
acquisition contract and a commissioned production compiler remain incomplete.
No physical control was attempted or accepted. Earlier bounded settings reads
were not replayed. Native visual verification and a changing real-data display
must be checked after the browser tool is usable; internal tests are not a
substitute. The remaining broader UI/vendor backlog is not marked complete.
