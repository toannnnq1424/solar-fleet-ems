# GoodWe station history and UI verification — 11 October 2026

Working-tree evidence for the authorized HK SEMS+ account only. This is not a
release, device commissioning record, or claim of complete SEMS+ feature parity.
No customer identifiers, raw payloads, credentials or screenshots are included.
No vendor-backlog/checkpoint edit is part of this continuation.

## 12 October: mounted refresh and analysis execution

Energy summary and calendar cards now read the local collector projection every
15 seconds while visible, including expanded cards in Overview, plant Data and
Reports. Concurrent consumers share only an in-flight request, not a persistent
customer-data cache. Focused controls, hidden pages, expansion changes and removed
cards fence late responses. Selected period/view/metric settings and the mounted
card survive refresh; missing values replace old values rather than retaining them.
Transport errors retain the snapshot with an error status; access revocation
clears it. This cadence is a UI read, not a faster vendor collection promise.

The three internal analytics routes now execute synchronous SQLite/rule work in
FastAPI's worker pool. All four analytics/history routes recheck session authority
and site access after the operation as well as before it. The local assistant is
still deterministic internal analysis, with no configured external LLM provider.

Reports with no eligible metered analysis default to a compact, expandable
requirements section. Available vendor totals/history, exports and report archive
remain directly accessible. Actual measured analysis opens by default; users can
expand the empty analysis and inspect its periods, charts and requirements.

Read-only inspection of the current stored device payload keys found no accepted
device measurement timestamp. The public HK client entry and its equipment
metric/time-series exports were inspected for interoperability; station
`time`/`refreshTime` usage does not establish a device clock. No endpoint name was
promoted to a verified live contract, and no station timestamp was assigned to a
device reading. Device-clock acceptance remains unresolved.

Focused execution: 36 backend tests passed (including eight worker/authority
cases); 29 UI tests passed before the final overview/report additions, then six
mounted-energy refresh tests passed. Full-suite results are recorded after the
consolidated run below; these focused counts overlap and must not be summed.

## Source contract

Source ID `GOODWE_SEMSPLUS_HK_HISTORY_20261010` is synchronized in the documentation
and packaged registries. Public official web-client contract inspection on
10 October plus a scoped read-only account trial established:

- `POST /web/sems/sems-plant/api/portal/stations/basic/info` uses the `stationId`
  **query parameter**, with an empty JSON body. An earlier body-only request was
  wrong; its rejection did not establish that timezone metadata was unavailable.
- Explicit station `timeZone` and zone identity accompany coordinates and address.
  Neither the gateway region nor the computer timezone substitutes for this data.
- `POST /web/sems/sems-plant/api/v1/hems/power/statisticsAndPreV2` uses stationId,
  timeScale 1, start/end station-local day, and the vendor's signed timezone value.
  Response `dataList[].powerData[]` contains `tp` and `power`, not statisticsList.
- The five inspected items are pSystem, pConsum, pBat, pGrid (kW) and soc (%).
  SolarOne stores W and uses positive battery charge / positive grid import;
  GoodWe's battery/grid signs are reversed at this adapter boundary only.

Observed official assets on `https://hk-semsplus.goodwe.com/`:
`semsV2.bbf69e91.js`, `index.8d6f4b40.js`, `index.00c1b743.js`,
`index.module.02741afb.js`, `useConvertTimezone.1af80011.js`.
Inspection was for interoperability. No proprietary implementation or artwork
was copied. Prior MIT community-source attribution remains in THIRD_PARTY_NOTICES.

## Backend and storage behavior

Metadata is cached for 900 seconds; the current-day curve for 300 seconds.
Account cadence, transport budgets, discovery/scope checks and backoff still apply.
Manual refresh does not bypass these guards or promise millisecond sensor data.

Full station timestamps resolve only with explicit offset/IANA timezone. Partial
or date-only clocks and ambiguous/nonexistent DST times are rejected. Monitoring
freshness and receipt freshness both gate flow motion. Station readings remain
VENDOR_REPORTED and control_eligible=false; device-native readings do not inherit
the station clock and are not promoted to GOOD.

Station history is archived as immutable new/corrected-minute payload deltas.
Unchanged minutes are not re-appended; ordinary station receipts omit the curve.
A bounded 1,500-entry hash checkpoint survives a temporarily missing curve, so
recovery does not re-archive the same day. It is reset across credential/integration
identity changes. The missing current curve stays unavailable in the API; this
checkpoint must never be rendered as fresh telemetry. Prior corrections remain
in immutable receipts. Archive budgets/backpressure remain in force.

These deltas are native payload history, not yet station observation rows in an
analytical mart. This does not complete a warehouse, retention system or lakehouse.

## UI behavior and live read-only checks

- Overview, the plant Data tab and Reports share five-series power/SOC monitoring,
  missing-interval gaps, keyboard/pointer tooltips, legend switches, table and
  expanded inspection. The Data tab no longer appears empty when only vendor
  station history is available; verified device measurements remain separate.
- Daily bars, calendar heatmap and table show received energy history; summary
  tiles show generation, consumption, charge, discharge, import, export and
  optional vendor self-use separately. They are not a made-up Sankey allocation.
- Station address falls back to scoped vendor metadata; weather uses actual
  authorized coordinates. Live inspection confirmed address, weather, five
  power/SOC series and vendor-clock-gated directional motion.
- Optional on-site connections are collapsed on a cloud-only plant. Source and
  coverage details remain available without repeating long notices above totals.
- Quick actions inspect selected-device capabilities inline, with retry and
  stale-response suppression. Changing selection only reads state. Any eligible
  change still uses the existing shared preview/confirmation workflow.

### Three-phase history and sidebar corrections

On 11 October the authorized HK station's metadata advertised six optional phase
items in `chartMap.power_chart`: `pConsumPhA/B/C` and
`pPhAGrid/pPhBGrid/pPhCGrid`. The official `common.409a9446.js` web client also
exposes these item names. A scoped read-only request returned kW series with the
same minute-clock contract. Across 804 comparable samples, all grid-phase sums
were within 0.02 kW of total grid (800 nonzero comparisons, no opposite signs);
792 load-phase sums were within 0.02 kW of load. No equality or reconstructed
total is assumed in production.

The adapter requests only advertised allowlisted phases, validates their units
and timestamps independently, and preserves core history when a phase response
is malformed. The UI phase switch shows six additional series, shared tooltip,
legend selection and data table. It sends no vendor settings change. Live QA
confirmed the eleven-series inspector against actual received history.

Flow arrows now travel along the path rather than remaining fixed over rapidly
moving dashes. Traversal takes at least seven seconds, with one short pulse in
the perspective view; pause, reduced motion, stale data and hidden-page behavior
remain enforced. The fictitious central "Summary" node has been removed. The
initial balance-based single-load routing was rejected during review and removed:
matching totals cannot prove source-to-load paths. Each branch now ends at a
separate port of an explicitly labelled measurement boundary. No pairwise flow
allocation is drawn. These are monitoring diagrams, not verified electrical drawings.

Four selectable presentations now distinguish perspective, circular flow, plant
diagram and individual inverter diagram. The inverter selector loads only that
device's authorized realtime endpoint, clears old values before a switch, rejects
late responses after scope changes and clears readings on read failures. AC output
is distinct from load and solar input. Reviewed native PV/AC reports retain their
device receipt expiry and unverified measurement clock; they never inherit the
station clock or animate as verified telemetry. All plots use theme surface/ink
tokens rather than a forced dark palette. Missing EPS remains visible in the
equipment diagrams without inventing a value or backup acceptance.

Plant lists, map details and regional grouping now use scoped vendor address/GPS
only as display fallback. Operator profiles and control configuration remain
unchanged. Vendor current power and today's generation are shown only when their
source/receipt/date gates pass. Benchmarking exposes the generation source and
does not invent capacity or performance ratio. Inventory summaries recognize
BATTERY_BANK, SMART_METER and DATA_LOGGER aliases without changing capabilities.

Removed an erroneous static topology illustration that claimed VERIFIED PCC,
active ESS, a 50 kW generator and optimizing EV/heat-pump state without evidence.
The topology page now uses actual saved connection records and equipment. Unknown
electrical checks remain unknown and have readable labels.

The four flow presentations remain code-native projected/electrical diagrams. The
perspective view is not photorealistic 3D and has not achieved pixel acceptance
against the reference. No device controls were unlocked or executed.

## Verification scope

Before the bounded recovery cursor and inline-control inspector additions:

- Backend full suite: 2,015 passed, 13 warnings, 315.82 seconds.
- UI full suite after history/Data-tab fixes: 147 passed, 255.51 seconds.

Final backend run after the recovery cursor: **2,019 passed**, 13 dependency
deprecation warnings, 305.54 seconds. Targeted history/clock/archive suite:
**67 passed**, 2 warnings. A synthetic repeated-poll test initially hit the local
one-minute transport budget; its simulated elapsed interval now expires fixture
budget events too. Production budgets were not weakened.

The inline-control/Data/system/sidebar affected UI suite passed **18 tests** in
27.39 seconds. An additional flow/expansion suite verifies compact status copy,
unchanged freshness gates and non-wrapping units; its final result is recorded
with the completed checks below. Full UI count above predates these additions.

## Monitoring recovery under archive pressure — 11 October

Read-only inspection found `archive_capacity_exceeded`: the logical observation
budget had reached 268,197,589 of 268,435,456 bytes (3,984 receipts / 119,338
observations). History append was part of the same transaction as the latest
station/device projection, so its rejection rolled back otherwise successful
cloud reads. This was a local ingestion bug, not evidence of failed credentials.

The controller now degrades only logical history capacity failures: latest
station/device projections still commit, and a bounded, site-scoped `archive_gap`
record preserves the missing-history warning. Disk high-water/free-space, identity,
payload and other failures remain blocking. No records were deleted, quotas raised,
or source timestamps substituted. An explicit empty curve checkpoint remains empty
across subsequent polls; unarchived live minutes are not marked archived.

The running read-only server was restarted with this fix. Live browser observations
showed receipts at 18:56, 18:57, 18:58 and 18:59 (Asia/Ho_Chi_Minh), including automatic
refresh while expanded. The 18:59:51 receipt retained the vendor's 18:58:00 clock.
This verifies periodic cloud ingestion and display, not instantaneous device streaming
or native device-clock acceptance. Per-inverter readings remain separate from plant
totals. Exactly one server listened on localhost:8765; physical writes stayed disabled.

Verification: full backend **2,036 passed / 13 dependency deprecation warnings**
(310.51s); archive/controller/report targeted suite **45 passed**; strengthened
controller regression **2 passed**. UI storage-warning regression **1 passed**
(1.76s), after correcting a test's button label. Ruff, JavaScript syntax and diff
checks passed. Isolated build could not resolve PyPI; build with the already-installed
backend (`python -m build --no-isolation`) successfully produced sdist and wheel.

Full UI suite: **151 passed** (272.96s), collected before the additional standalone
storage-warning test. Live expanded diagram proof is stored outside Git at
`work/qa-audit/2026-10-11/cloud-monitoring-recovered.png`. This is evidence of restored
monitoring, not approval of visual pixel parity or complete vendor support.

The monitoring-only fix above did not restore historical recording. The following
lossless storage change supersedes that specific limitation, not the backfill or
long-term retention boundaries.

## Lossless archive recovery and refresh lifecycle

The archive now stores smaller JSON payloads as zlib BLOBs, with legacy TEXT still
readable. SHA-256 always covers the original UTF-8 JSON. Decode is bounded and
rejects corrupt streams, trailing bytes, oversized output and hash mismatches.
Above 80% of the logical byte allowance, legacy payloads are compacted inside the
ingest transaction in batches capped at 128 records / 8 MiB raw input. The exact
payload byte saving is subtracted; row/index allowances and all capacity and
physical-disk limits remain. No deletion, VACUUM, timestamp substitution or quota
increase occurs. The migration cursor and savings counter are transactional.

A consistent SQLite backup was made under ignored `work/private-backup/` before
applying the migration to the local database. `scripts/verify_observation_archive.py`
opens read-only snapshots, verifies SQLite integrity, foreign keys and every
original payload hash, and can compare every pre-existing receipt/observation
against `--baseline`. Live comparison passed for **4,004 receipts / 119,410 rows**;
2,367 payloads decoded successfully, including 900 compressed payloads at that
snapshot. Subsequent normal collection reached 4,035 receipts / 120,290 rows, with
55,984,426 bytes saved and logical usage 213,932,870 / 268,435,456 bytes. Thus new
history really resumed; this is not just a UI refresh or raised storage quota.

An inactive gap with `resumed_at` preserves the earlier skipped receipts. Resuming
recording does not mean those gaps were fully backfilled. The analytics UI exposes
global capacity only to an admin with wildcard site scope, not scoped admins or
viewers. Overview and analytics distinguish active recording pauses from resumed
recording with unrecovered gaps. All of these are local storage changes, not
vendor control operations.

The representation is additive migration version 2. New readers accept both
formats; any external SQL consumer must use `unpack_payload` instead of assuming
TEXT. Do not run an older reader against compressed payloads. A rollback requiring
the pre-migration backup must first stop the sole collector and preserve all
post-backup records; restoring that snapshot directly would lose newer history.
No automatic rollback or retention deletion is provided.

Frontend refresh now discards responses from obsolete route/scope/load revisions,
queues updates arriving during a pending read, and catches up after visibility,
input-focus and panel-expansion changes without rebuilding an active form.
Device filters and native/fallback expanded panels retain their own lifecycle.
Nineteen deterministic Node/DOM lifecycle regressions passed; these are offline
tests, not claims of real-browser coverage. Live browser QA observed successive
plant receipts at 23:13 and 23:14, with the available vendor curve ending at 23:09.
Cloud polling and vendor measurement clocks remain distinct from true streaming.

Consolidated checks: **2,045 backend tests** passed (13 dependency warnings,
333.18s); **171 UI tests** passed (273.31s). After the final resumed-gap copy and
capacity cases, the affected browser suites passed **12 tests** (22.09s), and the
compression/verifier suite passed **10 tests** (2 dependency warnings, 0.19s).
The added verifier regression checks that immutable-record tampering is detected
and its connection cannot write. Build with the installed backend successfully
produced the sdist and wheel. These checks do not grant physical-write acceptance.
Final Ruff, all shipped JavaScript syntax checks and `git diff --check` passed.
Live analytics showed recorded native channels received at 23:16 and the explicit
resumed-recording notice. Its ignored screenshot is
`work/qa-audit/2026-10-11/history-recording-resumed.jpg`; the backup is mode 0600.

## Archived-day navigation and chart lifecycle — 12 October 2026

The authenticated, site-scoped `/api/sites/{site_id}/station-history` reader now
reconstructs archived station-minute deltas. It uses a separate read-only SQLite
connection and a covering receipt index; payload access is allowed only for this
fixed reader, not arbitrary assistant SQL. Current integration, station identity
and explicit source timezone must match. Newer received corrections supersede
older values, including explicit nulls. Original payload hashes are verified.
Dates are grouped in station time, not browser/server time. Limits are explicit:
two concurrent queries, 512 receipts, 16 MiB decoded payloads, 50,000 examined
points and 1,500 returned points. A truncated result is labelled; this is not an
unbounded warehouse or vendor backfill. The synchronous read/decompression runs
in FastAPI's worker pool rather than blocking the live-feed event loop.

Overview, plant Data and Reports share the saved-day selector. Scope-specific
preferences preserve date, phase breakdown, visible channels and table mode
across workspace renders. Requests start on component mount, including Reports
whose cards are constructed before other async requests complete. Unmounted or
superseded responses cannot replace the active selection. Expanded latest charts
poll local collector snapshots every 15 seconds; visible, unexpanded charts in
Data and Reports do the same without rebuilding their surrounding forms.
Archived-day views remain fixed.
This does not increase GoodWe API cadence. Source failures stay visible and do
not turn old values into fresh ones.

Charts use the full station-day axis (including 23/25-hour DST days), leave gaps,
show isolated samples and selected-series markers, and convert pointer positions
through the SVG transform when an expanded chart is letterboxed. A pointer more
than 150 seconds from a sample shows a missing-reading tooltip, not a distant
reading assigned to that time. Grid and tooltip colors use shared theme tokens.

The initial independent vendor-rate gauges were superseded on 12 October by
explicit energy splits, not renamed rates. See
[allocation contract](goodwe-allocation-contract-2026-10-12.md). Two percentages
within one split share its denominator; rates from different splits do not.
Calendar-week tiles sum only unambiguous received daily buckets, keep per-metric
day counts, exclude future/invalid/conflicting days, and do not average rates or
fill missing days. Reports' rolling-seven-day verified-measurement analysis is
separate from the vendor calendar-week/month selectors; it no longer silently
substitutes a month for a week.

Energy-bar legends now toggle individual series and their tooltip entries while
preserving totals and the full data table. These choices survive view changes.
Device monitoring's last-received fact now uses the receipt timestamp, not the
unrelated last verified observation; live QA confirmed a 06:49 receipt. The
unverified device measurement clock is still explicitly separate.

Live read-only QA opened archived 10/11 October after rollover to 12 October,
including the eleven-channel inspector. Successive current-day receipts and
changing power were visible at 06:27 and 06:35 local time. The session-expiry
screen was resolved with the already populated login action, not new credentials.
No device commands, credential changes, external LLM calls, archive deletion or
vendor-backlog edits were made.

Verification before the final UI lifecycle/presentation corrections: **2,060
backend tests** passed (13 dependency warnings, 328.78s) and **177 UI tests**
passed (282.82s). After the history endpoint worker-pool change, the affected
backend suites passed **49 tests** (2 dependency warnings, 1.91s). The full browser
suite subsequently passed **182 tests** (305.75s). After the final normal-tab
refresh, legend and receipt-label changes, affected browser suites passed **27
tests** (66.97s); do not add overlapping counts together. The last two failures
were corrected test fixtures: series-toggle locators changed as buttons were
unselected, and a history-only API mock failed to distinguish live snapshot reads.
Build, shipped JavaScript syntax, Ruff and diff checks passed. Live archived-day
fullscreen proof is ignored at
`work/qa-audit/2026-10-12/archived-day-chart.png`.

## Remaining product acceptance boundaries

MPPT curve contracts, cross-region phase acceptance, prior-day power backfill, verified allocation/Sankey,
device-native clock acceptance, commissioned physical write/readback and every
secondary sidebar workflow are not complete. Navigation coverage is not full
workflow acceptance. No external LLM is configured or called; the internal rules
assistant is not a completed LLM integration. No completion percentage is inferred
from test counts. Live screenshots remain ignored under `work/qa-audit/`.
