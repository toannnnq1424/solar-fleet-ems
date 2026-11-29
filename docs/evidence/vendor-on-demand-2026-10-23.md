# DATA-37 — vendor-on-demand and collected-data cleanup

23 October 2026. Working tree, not a release or GoodWe control acceptance.

## Authorization and scope

The user rejected increasing the 512 MiB archive budget, requested deletion of
stored collected data and asked to use vendor data instead. After explaining
the distinction between background archival and bounded temporary vendor reads,
the user directed implementation. Preserve accounts/sessions/secrets, vendor
connections, plant/device configuration, reported device information, plans,
commands and the append-only audit. No quota increase or hardware write.

## Implementation

- Shared Store policy, independent of vendor/serial/model. CLI-new installations
  explicitly select VENDOR_ON_DEMAND; legacy embedded Store callers retain their
  archival contract. Existing installations require an explicit offline migration,
  never an implicit deletion on startup.
- Latest device/agent snapshots, station reports and generated report artifacts
  use process-local immutable JSON snapshots: combined 16 MiB /256 entries /
  600-second monotonic TTL. Reads do not extend expiry. Oldest entries are evicted;
  oversized snapshots are unavailable, not spilled to disk. Source time/quality
  and all control/identity fences remain unchanged. SQL/savepoint failures roll
  RAM snapshots back with the database transaction.
- No observation receipts/payloads/rows or sample projection are appended in
  on-demand mode. Physical disk guards remain; disabled archival is not a false
  BACKPRESSURE gap. Configuration and scoped UI invalidations remain durable;
  invalidations are bounded and contain no native telemetry values.
- The existing optional station-history interface fetches one explicitly chosen
  completed day. It returns temporary VENDOR_REPORTED data, never GOOD/control
  evidence. No automatic range backfill, retry, extra cloud scan or LLM transfer.
  Current monitoring still uses existing vendor collection cadence and budgets.
- Existing administration/analytics/chart owners explain the mode and temporary
  history; no additional route/sidebar/stylesheet. Canonical local analytics
  cannot reconstruct deleted history: it must not claim full vendor coverage.
- Offline `use-vendor-data --confirm-delete-collected-data` uses the same exclusive
  controller lock. Allowlisted collected tables/entities only; reset archive
  accounting, save policy and count-only audit transactionally. Check protected
  rows and audit prefix without exposing their contents. Checkpoint/VACUUM/
  checkpoint reclaims physical files; integrity/FK and preservation verified.
  No unsolicited full-size backup that would retain the deleted archive.

## Reuse assessment

Reopened authorized before_project Predbat `apps/predbat/db_manager.py` and
`db_engine.py`: its local state/history database and pruning are appropriate for
retained-history deployments, not this user's no-mirroring choice. No source from
these modules was copied. Existing adopted Predbat ledger/EMHASS kernels remain
behind their shared interfaces. Reusing an entire recorder here would recreate
the disk-growth problem. This is a narrow policy/cache addition to the existing
Store, not a competing controller/database stack.

## Verification and runtime

Initial full BE:3071 passed/367.82s,15 pre-existing dependency/deprecation or
malformed-fixture warnings. Final report temporary metadata and reported-history
flag were then added; affected68 BE passed and final full **3072 BE passed /
372.60s**,15 pre-existing warnings.
Initial affected61 and finalcore/maintenance33 overlap these runs, not additional
unique totals. Offline maintenance agent contributed22 fixture cases and main
reviewed the exact allowlists, transaction, fingerprints and compaction sequence.

Final scoped UI:38 passed/53.20s across data_policy, station_backfill,
archive_capacity and report_cost_snapshot. Initial run had33 pass/5 fail:
three fixture assertions treated JavaScript undefined as absent rather than
Playwright's None, two exposed label refresh depending unnecessarily on fetch
capability metadata. Fixed both, added explicit temporary picker suffix and
monotonic browser TTL. Browser cache is capped at8 views/1500 points per view,
expires after10 minutes, never writes samples to browser storage, never POSTs
again on expiry/remount/eviction. Synthetic390px VI/light and EN/dark module
previews were inspected; this is not full-page mockup/pixel acceptance.

Ruff, all79 JS syntax checks, registry equality and whitespace checks passed;
final wheel/sdist built. Inventory regenerated, not a readiness percentage.
Final runtime reload and authenticated read-only UI checks also completed below.

## Actual authorized cleanup

Verified the old READ ONLY82124/data-dir/port, stopped it and verified8765 empty.
Ran the offline CLI once under the exclusive lock. Deleted320172 observation
rows,10833 receipts,6431 payloads,220 projected samples,6 latest entities,
1 station_report and1 archive_gap. No agent_latest/report_archive rows existed.
Archive accounting and maintenance cursor reset. Policy VENDOR_ON_DEMAND is
durable. DB+WAL+SHM physical bytes **529741608 →3334144**, approximately502 MiB
reclaimed. This was permanent local cleanup without a full archive backup;
vendor-side data was not deleted and can be fetched within vendor availability.

Protected-row comparison returned true:22 configuration/identity entities,
1 secret,1 user,1 session,28 security revisions and42 prior audit rows were
unchanged (commands/plans both0). One count-only maintenance audit was appended.
Full database integrity, foreign keys and audit-chain/prefix checks passed.
No quota change, credential change or physical device command occurred.

Started one READ ONLY86009/session95510. Ordinary authenticated browser session
survived; fresh vendor today/month charts displayed. Read-only SQL confirmed
0 receipts/observations/payload budget,0 samples and0 durable latest/report
snapshots after new collection. That verifies no local mirror regrowth from that
read, not a long-duration disk soak or all-device freshness proof. Runtime then
stopped for the final metadata reload; do not replay the completed purge.

Final runtime: verified86009, stopped it, confirmed port empty, then started one
READ ONLY **PID876/session62605** on the same data directory/8765; HTTP200.
The browser backend changed; reused its existing SolarOne tab and normal browser
autofill, signed in without extracting credentials or bypassing authentication.
Reload showed “Lịch sử từ hãng” before opening history. One explicit21 October
vendor read returned the curve with “bản tạm”, no-local-history and expiry copy.
Latest still showed23 October; returning to21 October reused the temporary view.
The explicit-read audit count stayed2 across that view switch (one earlierGW-36
read plus this DATA-37 read), not a repeat cloud fetch. Archive budget/rows,
sample projection and durable snapshot entities all remained0; commands remained0.
“Dữ liệu & kết nối → Kho dữ liệu & phân tích” visibly showed vendor-on-demand,
cache limits, no offline history,0 archived receipts and why local analyses are
unavailable. No quota/purge control or imaginary successful analytics appeared.

After live collection the main DB was2535424 bytes and WAL4161232 bytes: normal
small metadata/UI-event/WAL activity remains. The3334144-byte figure is the
immediate post-VACUUM footprint, not a promise that all application disk use stays
exactly at that number. No long-duration/large-fleet soak was performed.

## Limitations

Vendor outage/rate limits, vendor history retention and supported date windows
still apply. RAM is lost on restart/expiry/eviction; no offline historical copy.
Identity/configuration and command audit still consume a small amount of disk,
so this is not a zero-byte application. Whole-GoodWe control/readback acceptance,
all model/firmware profiles and wider vendor rollout remain separate open work.
