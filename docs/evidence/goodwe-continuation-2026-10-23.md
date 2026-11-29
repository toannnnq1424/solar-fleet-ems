# GW-39 — integrated reports, journal and shared shell

23 October2026. Not whole-GoodWe or hardware acceptance. No physical control,
cleanup replay, quota increase, external LLM transfer, commit/push/deployment.

## Implemented across existing interfaces

- Report generation now explicitly chooses VERIFIED_MEASUREMENTS or
  VENDOR_REPORTED. Default legacy API behavior remains metered; no automatic
  fallback between channels. Vendor generation consumes the controller's
  existing revalidated StationReport projection, not raw payloads or new cloud
  endpoints. One plant/calendar period only, no import estimate or custom range.
- Day/month/year preserve vendor totals and actual inclusive date labels. The
  existing "7 days" report picker sums available daily buckets, per metric,
  anchored to the vendor calendar day. Missing days/values remain missing;
  coverage is never claimed complete. No averaged rates, inferred PV allocation,
  savings, uptime, carbon or command eligibility.
- CSV/Excel/printable HTML use the existing artifact/download/RBAC pipeline,
  with source/receipt/calendar/coverage disclaimers. CSV formula prefixes are
  neutralized; Excel retains inline strings; HTML is escaped. No copied vendor
  source or extra dependency. Vendor-on-demand reports remain bounded temporary
  RAM artifacts, not a new local history archive.
- Existing report export card adds one labelled source picker. Price-estimate
  fields hide for vendor data; generating disables controls; switching plant
  during generation cannot download the previous scope's response. Successful
  downloads populate Recent downloads immediately, without another refresh.
- A mounted report owner survives an initially empty RAM cache after restart,
  then shows/clears/recovers local snapshots without a sync/parameter request.
  Existing refresh/history/chart owners are reused, no second collector or
  automatic historical backfill.
- Journal common list/export search now covers actual serial/vendor IDs and
  redacted notes. Cancelled/unsent/timeout notes no longer incorrectly demand
  register reads or imply a successful device change. Scope/roles unchanged.
- Shared topbar reflows at intermediate widths rather than crushing connection
  text vertically. Only global app.css changes; no duplicate sidebar or route
  stylesheet. Four widths, VI/EN and long labels have isolated geometry tests.

## Actual GoodWe inspection and limits

One explicit requested battery read through SolarOne returned2/2 groups and4/4
numeric fields. End-charge SOC is0 while advertised range is[1,100]%; charging
power is0 within[0,100]%. Response still lacks device measurement-clock proof.
This is not safe baseline/readback evidence for a physical parameter trial. No
setter, protection/mode change or fabricated receipt was used.

Current official entry semsV2.5e067317.js and station-detail index.b3aba8b6.js
were re-fetched unchanged from the CTL-38 SHA256 pins. Public device.c39cb337.js
still exposes only a generic operator-log/page helper, not an established
request/result-correlation schema. Selected linked modules were read as text,
not executed/copied. The public SEMS+ manual search found a25 April2026 edition,
but full web retrieval failed because of its21MB size; do not claim its unseen
pages establish a contract. Official Kafka batch API documentation remains a
separate partner/whitelist product, not this account's SEMS+ result endpoint.
The newly opened SEMS+ browser tab was at login, not authenticated account proof.

Primary references: [official API introduction](https://community.goodwe.com/static/images/2022-11-08281223.pdf),
[public SEMS+ client](https://semsplus.goodwe.com/), and the
[manual search target](https://emea.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-APP_User-Manual-EN.pdf).
No new request/result schema was inferred from those references.

The relevant before_project client and adoption findings remain documented in
legacy-project-audit/CTL-38. Report writing reuses SolarOne's existing scoped
CSV/workbook/HTML pipeline instead of importing another controller/database.
No upstream acceptance/retry pattern is treated as hardware success.

## Verification status

Scoped BE111 passed/89.43s (two existing dependency warnings). Includes vendor
snapshot20, shared report/cost/data-policy and journal/search contracts.
Agent journal selection58 passed/49.60s under its reported interpreter; main's
venv consolidated run above is authoritative for integrated code. Agent topbar
16 passed/48.39s; main consolidated UI38 passed/129.14s before the final hiding
of vendor-inapplicable price fields. These overlap, not additive case counts.

Full backend3161 passed/933.11s,15 existing warnings. No backend source changed
after that run began. Initial UI373 produced360pass/13fail in1159.68s.
Debugging found a real planning-form conflict bug: branching on the masked human
error message failed to lock resubmission; it now uses error.code. New VI/EN
conflict regressions retain input, disable stale save and keep errors masked.
Map provider selectors were ambiguous (card/control same label); other old
assertions bypassed collapsed diagnostics, expected raw error strings or an
obsolete composition/language. Corrected without exposing private codes or
moving diagnostics back into the primary UI. One initial expanded-flow variant
did not reproduce on the focused rerun; no unsupported root cause claim.

Repair receipts: maps/market/planning12/20.60s; observation/refinement12/18.09s;
expansion/whole-workspace15/33.65s. Report/cache-refresh/reference20/79.94s passed
after recovery implementation. These overlap original/full checks.
Final full UI376 passed/632.63s after all repairs, including the new VI/EN
conflict regressions and RAM-empty recovery. No production source changed after
this final run began. Ruff/79JS/registry/diff and final wheel/sdist passed;
inventory recomputed. Tests are isolated without live accounts/devices.
Synthetic840px shared-shell and390px Vietnamese report previews were inspected;
this is scoped visual QA, not whole-reference pixel acceptance.

## Live QA

Stopped exact PID7659, verified empty port, then one READ ONLY11487/session29360
started at the same data-dir/8765. HTTP200, ordinary session/new picker verified.
No extra controller or write flag change.

All15 canonical sidebar entries were opened with the existing plant scope.
They rendered without the page-error screen, object-string leakage or remaining
loading indicator at observation. This is a render/navigation sweep, not proof
that every mutation, role or external integration is accepted.

Vendor CSV, Excel and printable HTML generated/downloaded successfully via the
actual UI. HTML immediately appeared above Excel in Recent downloads with the
vendor-data/temporary-copy labels. Fixtures verify bytes, CSV/XML/HTML safety and
scope revocation; real customer files/screenshots were not copied into the repo.
Aggregate read-only SQLite checks still found0commands,0samples,0observation rows/
payloads and0durable report_archive rows. Only report audit metadata increased.
DATA-37 vendor-on-demand, bounded RAM and all guards remain.

Remaining gates: real GoodWe result correlation/fresh configuration and reviewed
intent mappings/commissioning, exact physical topology, Google key-dependent
tile acceptance, and whole-mockup visual/user acceptance. Passing fixtures or
these report/layout changes cannot close those gates.
