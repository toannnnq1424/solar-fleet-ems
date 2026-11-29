# GW-36 — explicit station-day history retrieval

23 October 2026 / Asia Ho Chi Minh. Working tree, not release or commissioning.

## Scope and evidence

Continuation after GW-35/REUSE-23. GoodWe remains the current priority. The
scoped HK monitoring contract from `goodwe-station-history-2026-10-11.md`
establishes STATION_INFO query shape, explicit timezone/timespan, unit-bearing
POWER_CURVE rows and advertised phase channels. This slice extends that bounded
read to an explicitly selected completed day; it does not invent a device clock,
setting result or command readback. The existing pinned community source was
reopened on23 October; a public official asset open failed in web tooling, which
does not prove that endpoint or contract is absent. The adapter agent inspected
the current official HK entry `semsV2.5e067317.js` and
`index.module.6ad0f92a.js`: same metadata query/empty body and POWER_CURVE request
construction. No content SHA was retained; asset suffixes are not content-hash
receipts. Response/unit/sign evidence remains the earlier scoped observation.
No proprietary code copied.

## Implemented boundary

- New optional `StationHistoryReader`/strict DTO, independent of vendor serials.
  One ordered, aware station-local day, at most1500 points; quality remains
  VENDOR_REPORTED and control_eligible is literally false. Values keep their
  existing monitoring units/signs, explicit nulls and source timestamps.
- `/sites/{id}/station-history` advertises local-only fetch availability/date
  bounds. It opens no connection or secret to draw the picker. The optional
  method is discovered on the existing adapter, not by a vendor-name UI branch.
- Explicit POST `/sites/{id}/station-history/fetch` uses normal session/CSRF,
  global-admin manual-refresh authority, source identity and before/after-I/O
  revision/adapter/session guards. One station at a time, two simultaneous reads
  maximum; five-minute same-day cooldown including failed/cancelled attempts.
  Existing account budgets/backoff/transport guard remain in force.
- Last31 completed station-local days only. Today's incomplete day stays in
  Latest. No automatic scan, date-range loop, fallback or retransmission.
- Immutable native archive receipt is separate from station_report/latest,
  device samples and analytical GOOD data. Full storage returns the fetched
  data as unsaved; quota, prior history and live projection remain unchanged.
  Failed authority/identity/parser validation saves no payload. Empty reads do
  not manufacture observations or a successfully stored day.
- Existing chart owner gets a collapsed date/button region under saved history,
  not a new route/sidebar/style sheet. No POST on mount, restore, background
  refresh or navigation. Pending/stale responses cannot replace Latest.
- Live QA exposed remaining raw-serial ordering in overview quick actions and
  the plant equipment table. Both now use equipmentCatalog, with serial on a
  separate line and the existing labelled reported-model projection. Filtering
  uses the complete catalogue, so generated ordinals do not shift with search.
  This changes labels/order only, not IDs, profiles or command targets.

## Verification

Final full BE: **3038 passed,15 warnings /461.62s**. Selected UI:
**64 unique tests in8 files passed**:27 new backfill cases/60.63s and37 adjacent
history/power/refresh/hierarchy/equipment/overview/identity cases/72.02s. No new
hardware or full UI/reference acceptance follows from these fixture results.
Global Ruff, all79 static JS syntax checks, registry equality and whitespace
checks passed. Wheel/sdist built; source size is regenerated separately and
excludes adopted vendor source from handwritten application LOC.

Initial affected BE selection:236 test assertions passed, with34 teardown
errors in the new fake adapter because it lacked async close. The fixture was
corrected, not controller safety: final API38 passed/13.81s, overlapping the full
run above. Initial UI selection:26 passed/19 failed, mainly because the new
mock route did not match the /fetch suffix, plus36px button height. Fixture
route and global CSS were corrected. Existing overview tests also expected
private raw failure codes; updated assertions require human messages and absence
of those codes. Final adjacent selection above supersedes these failed receipts.

Exactly one READ ONLY runtime PID82124/session16728 replaced the verified
PID75106. Port was empty before launch; HTTP200/single listener confirmed.
Normal authenticated browser session retained. GET saved-history shows fetch
availability and the collapsed date control. Live remount initially closed the
new disclosure; open state, draft date and input focus now survive remounts,
with a no-POST regression. Native browser AX IDs also changed as the overview
refreshed; stale controls were re-resolved, not used to guess a target.

## Authorized live read

Exactly one fetch action was submitted for22 October through the normal Data-tab
UI. GoodWe returned a nonempty daily power/SOC chart. ArchiveBackpressure prevented
durable archival; UI correctly displayed “chưa lưu” and did not add the day as
an archived success. No quota increase or deletion was attempted.

Subsequent **read-only aggregate SQLite diagnostics** identified the guard:
`archive_capacity_exceeded`,536,870,552/536,870,912 logical bytes (512MiB policy
revision1),10,833 receipts/320,172 observations at that snapshot. Physical DB
520,962,048 bytes plus approximately8.7MB WAL remained below the separate1GiB
guard. Of6,431 unique payloads,6,427 were compressed BLOBs and four small TEXT
payloads totalled1,264 bytes; no large TEXT payload remained awaiting compression.
The existing lossless maintenance had already saved68,375,769 bytes. Therefore
replaying that migration or raising a budget silently is not a remedy. Only
counts/codes/size aggregates were read, not customer payloads or credentials.
An asynchronous question requested **new** authority for768MiB, distinct from
the earlier512MiB grant. The user did not select an increase: they asked to
remove stored data/reduce disk consumption, then asked about vendor-only
processing instead of background storage. After a scope-confirmation question,
they are still clarifying this architecture; **no purge, policy change or quota
increase has occurred**. Vendor-on-demand with a bounded ephemeral cache is the
proposed next direction, not a feature already switched on by GW-36.

Returning to Latest visibly restored23 October; returning to Saved history kept
the fetched22 October chart, date and open disclosure in this view session,
without another vendor fetch. Source timestamps were not replaced with receipt
time and station_report remained the live projection. This establishes one HK
historical read, not all31 days, other regions, durable-storage success or control.
Automated tests used isolated fixtures and an outbound blocker. No customer
payload/screenshot was added to evidence; visual previews are synthetic.
No physical setting change, credential change, commit, push or deployment.

## Remaining

Subsequent DATA-37 user direction supersedes the GW-36 storage decision above:
[vendor-on-demand and explicit collected-data cleanup](vendor-on-demand-2026-10-23.md)
was authorized and performed. The no-purge statement describes the GW-36 cutoff,
not current runtime policy. Never replay the completed deletion from this file.

This is one-day monitoring history, not a canonical observation mart, long-range
backfill scheduler or complete vendor history export. Device measurement clocks,
additional inverter power mappings and commissioned command/result/fresh readback
remain open. User authority is already present; do not repeatedly request it or
replace the missing engineering contract with an optimistic UI echo.
