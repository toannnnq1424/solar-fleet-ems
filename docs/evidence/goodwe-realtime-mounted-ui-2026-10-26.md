# GW51 — mounted realtime views and shared command review, 26 October 2026

## Result and boundary

New source receipts now reach mounted plant flow/energy cards, device summaries
and native parameters without waiting for a whole-page render or losing an
active filter. Open current-period device charts refresh through the optional
shared chart contract. The user-selected period, hidden series, table mode and
input nodes survive refresh. An active chart inspector paints its new data after
focus leaves it. No values, source timestamps or electrical routes are invented.

This is a software/fixture verification plus allowlisted local collector-health
check. It is **not** native-account, pixel, subsecond vendor freshness or physical
GoodWe acceptance. Local browser use is still disabled by the tool setting;
ordinary login authorization is already recorded and is not missing. No setting
API is available, and no alternate session extraction/browser bypass was used.

## Findings and implementation

1. Local collection was running. Before reload, at 23:47:30 UTC on 25 October
   (06:47:30 on 26 October in the user's timezone), last success was 23:47:01 UTC,
   with five of ten devices received in the bounded rotation and no station
   report error. `PILOT_CAPACITY_EXCEEDED` describes that five-device cycle cap;
   it does not mean the collector stopped. Quotas/cadence were not raised.
2. Mounted device views previously depended on a 15-second timer; focused
   filters could defer the entire update. They now consume scoped reading
   invalidations and update values in place. Unrelated sites/topics are ignored;
   busy updates coalesce, obsolete responses are discarded, and unmount removes
   listeners. Whole-page form protection is retained.
3. Normal overview energy cards previously skipped their own refresh. The same
   shared snapshot reader now serves normal and expanded cards. Concurrent
   requests for a site's overview share only their in-flight local GET. Flow
   selection also recovers the latest view preference when an async mount arrives
   after a user changes the old view.
4. Device chart reads cached all periods for 300 seconds and never updated an
   already opened chart automatically. SEMS+ now caches current periods for 60
   seconds and completed periods for 300. The optional vendor-neutral catalogue
   field `refresh_interval_seconds` is raised to the configured account cadence
   by the API. Other adapters can omit it and remain manual. These are **local
   pacing/cache choices, not a manufacturer's acquisition SLA**.
5. Open current day/week/month charts follow that cadence, with a five-second
   local due-work check and scoped stream wakeups. Historical selections stay
   manual. In-flight storms, slower collection policy, station midnight,
   selection changes, transient failure, authority revocation and unmount have
   explicit paths. Failed refresh keeps the previous chart and shows a compact
   retry status; revoked authority clears it. Request budgets and exact discovery
   identity revalidation remain in effect. No chart history is persisted.
6. Command forms, journal and rollout review share friendly exact-key captions
   and units, collapsed original field names, expiry watchers and context fences.
   Unknown rollout states/reasons are bounded/localized instead of raw provider
   codes. Every pending preview is validated before dispatching a wave; a malformed
   later target rejects the wave before the first command. Hardware authorization,
   digest/idempotency/readback rules are unchanged. No physical command was tested.
7. Visual review then found the rollout reason column becoming a tall narrow
   strip on mobile. Target review now uses compact per-device cards, secondary
   serial, full-width change table and a closed reason disclosure. VI390/EN1440
   screenshots were inspected; source/unknown fields remain collapsed.
8. Reconnecting WebSocket callbacks were not tied to their owning connection:
   delayed close/message/error callbacks from an old socket could overwrite a
   newly started feed. Generation/socket fences now discard them. Retry remains
   bounded, online/visibility wakeups coalesce, a rejected session stops automatic
   retries, and unmount/logout removes timers/listeners. Packet shape/cursor
   validation preserves an explicit server reset but rejects malformed/backward
   updates. A ready handshake also re-reads the local fleet, so a reconnect with
   no new retained invalidation does not leave stale list totals. Login stops
   the old feed. Connection labels are localized rather than raw state codes.
9. Plant power/SOC charts still skipped their own refresh on the normal overview
   and did not consume reading events. They now use the same scoped receipt
   notifications and in-flight snapshot deduplication as the other views, while
   keeping history selection and active chart inspection. No new vendor polling
   owner, interval, payload persistence or source-clock mapping was added.

The source clock is retained even when the value changes without a new clock.
Receipt time and browser refresh time never replace it. Monitoring data does
not become accepted control/billing input because it is recently received.

## Verification receipts

Logs are local under `work/gw51`, outside the shipped package. Scopes below
overlap where stated; these are not new full-suite or hardware-pass counts.

| Receipt | Actual result |
|---|---|
| Initial rollout/management/reading BE | 106 passed, 9 failed; new assertions expected `detail`, actual SafetyError uses `error`; corrected affected ten passed |
| Source→RAM→stream fixture | Initial budget-window fixture failed; advanced only its monotonic clock without clearing limits; final one passed, also included below |
| Chart contracts/cache/cadence + malformed-preview + changing-source BE | **126 passed / 7.88 s**, two existing deprecation warnings |
| Authorization/management/manual-refresh/realtime/registry/privacy BE | **152 passed / 90.05 s**, two existing deprecation warnings |
| Initial consolidated UI | 143 passed, 3 failed; late flow mount fixed, Meter caption expectation corrected, normal-overview refresh expectation updated |
| Affected lifecycle checks | 26 passed, 1 failed (collapse completion timing); subsequent flow run 11 passed, 1 harness failure (invalid badge tag); corrected final six realtime cases passed |
| First chart/live UI batch | 45 passed, 4 failed; one fixed-zone date expectation and three due-check deadline expectations corrected; affected six passed |
| Consolidated final UI (15 modules) | **164 passed / 308.52 s** |
| Follow-up transient catalogue failure and chart regressions | **18 passed / 38.39 s**, overlaps the chart cases in the preceding UI batch |
| Mobile rollout review follow-up | Initial 16 passed / 2 failed due to an ambiguous test disclosure selector; exact-selector affected two passed / 3.46 s; included in the following 60-case batch |
| Socket lifecycle / shared recovery / shell / review / preview UI | **60 passed / 43.27 s**; offline fake sockets and isolated browser fixtures, overlapping previous scopes |
| Stream authority / data-policy BE | **41 passed / 7.18 s**, two existing deprecation warnings |
| Plant power/SOC event and history/export/scroll regressions | Initial **27 passed / 2 failed**; fixture changed route after mount, correctly invalidating its own scope. Rebuilt fixture in intended route before mounting; affected plant/history/system tests **42 passed / 63.87 s** |
| Static validation | Ruff passed; all **90** shipped JS modules parsed and imports/exports linked |

The source→RAM fixture proves 1.25→2.5→0 with repeated then changed source clock,
scoped telemetry invalidations, no promoted control eligibility and zero durable
history/commands. Browser fixtures exercise zero values, date/period/search focus,
same mounted nodes, source-event updates, table/legend choices, stale responses,
expiry, unknown labels, authority loss, reconnect/focus recovery and mobile width.
Synthetic data stays isolated from production accounts and vendor transports.

## Runtime, artifacts and remaining work

Gracefully replaced the previous READONLY PID31192 after verifying its listener
closed. One replacement READONLY PID63658 / exec session12838 listens on
127.0.0.1:8765 with the same data directory. This loads the backend guards and
chart metadata; no credential, role, profile, retention or write-enable change.
Allowlisted post-restart check at 23:48:54 UTC found last collection success
23:48:18 UTC, five of ten devices and no station report error. Static assets match
source bytes. Durable DB remains 2,641,920 bytes; commands/samples/observation
payloads/receipts/rows/latest/station reports/vendor payloads/configuration-mode
observations/report archives are all zero; six structural configuration
relationships remain. Policy stays `VENDOR_ON_DEMAND`.

The final allowlisted check at **09:44:22 on 26 October (UTC+07:00)** confirmed a
successful collector receipt at09:43:34, still5/10 devices/no station report error,
unchanged DB/history counts and matching served static files. This health receipt
does not contain source power values or prove the missing native comparisons.

The prior review ZIP is deliberately unchanged: 336 UI states / 850 images,
offline gallery, CSV/manifest and Markdown weaknesses. It remains a fixture
review baseline, not a new live-account capture or a claim of pixel parity.
Additional GW51 proof images are stored separately outside Git. The supplement
contains **8 PNGs + critique/manifest/offline gallery**,11ZIP members,
**1,219,164 bytes**, SHA-256
`ea50d5878297dcecf55924a3df07d6476444a85da1c8d17be0673967d0ce031a`.
Every PNG decodes with verified dimensions/hash; ZIPCRC/member/path checks pass.
Both mobile chart and VI rollout review screenshots were visually inspected.
The original58.6MiB/850-image ZIP is byte/hash unchanged.

Final build produced wheel309members/sdist763members. All305 shipped source
files, including fonts/data/assets, byte-match both archives;86 source records
match the packaged registry. Runtime data/DB/keys/work/screenshots/HAR/logs are
absent. The inventory excludes generated map-land.js from handwritten JS count
(89handwritten modules versus90parsed shipped modules); source size is not a
completion percentage. Final Ruff/JS/link/diff-whitespace checks passed.

Open acceptance work includes three simultaneous vendor/local changing-source
comparisons, individual inverter acquisition clocks, rotated-device latency,
native chart/control behavior, actual correlated cloud command results and
source-fresh configuration/readback. Compound control contracts, unsupported
source history/comparison semantics and remaining visual/reference gaps stay
separate engineering items. No vendor-wide, model-wide or hardware acceptance
is inferred from these tests, screenshots or a successful collector cycle.
