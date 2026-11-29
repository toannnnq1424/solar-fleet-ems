# GW52 — shared workspace format across the existing UI

26 October 2026. HEAD `2e6b893`, branch `fix/real-data-engine-integration`.
Pre-existing dirty work is preserved. No commit, push or deployment.

The user's 10:24 reference requests a consistent product format across every
sidebar and child screen. The preceding five SolarOne screenshots identify the
bad current state; they are not the target. Existing SEMS+ references inform
component spacing, labels and groups, without forcing a theme.

## Implemented scope

- `app.css` remains the only stylesheet. Shared canvas/card/inset/table-header
  tiers, field surfaces, headings, concise page descriptions, focus and theme
  tokens apply to all fifteen sidebar owners. Both actual tab owners (`.tabs`
  and `.overview-subtabs`) now use the reference underline format. Local mode
  selectors retain their compact selected surface.
- Every native details/summary gets a right chevron, hover/open/focus state and
  native keyboard semantics. Technical reasons remain reachable in collapsed
  details. Removed a background transition that briefly left light backgrounds
  under dark text tokens during theme changes; chevron motion respects reduced
  motion. Dark and light remain user's choices.
- Comparison uses three numbered task cards, target-type symbols, grouped
  metrics, an empty/selected basket, Clear all and result guidance. Clearing
  metrics preserves target selection. Same scoped catalogue/query/export
  interfaces and5-target/24-metric limits; no per-device/vendor branch.
  A late finding reproduced a real kind-switch race: previous-kind inputs could
  still be selected while the replacement catalogue loaded. Old inputs are now
  removed before awaiting, generation/choices wait for the current request and
  its existing context fences. Same-kind selection is a no-op. No stale ID is
  silently migrated to the new kind.
- Reports remove a duplicate page heading and place source/retention/calculation
  explanations in details. Export source, format, estimate choice and action
  stay visible. A closed empty analysis no longer leaves a large vacant column.
- Schedules expose a primary draft action and short draft status, with deployment
  prerequisites in details. Weekly cells do not inherit generic table padding.
  Composition lives directly in `schedule-workspace.js`, not a post-render DOM
  wrapper. The original editor, slot limits, previews and deployment gates stay.
- Overview collapses setup instructions when reports already exist. Attention
  uses a compact status and optional monitoring coverage. Device inventory has
  five compact summary cards, readable model/serial widths and shorter visible
  Details/Monitor actions with the original descriptive accessible names.
- System diagram keeps the source-qualified structural hierarchy, a quieter
  canvas and a clear inspector. These UI changes do not infer electrical links
  or source-to-load attribution.

No backend adapter, controller, profile acceptance, parameter semantics or
physical write is added by this UI slice. Previously verified GW51 mounted-data,
clock, focus, expiry, reconnection and command review behavior is preserved.

## Verification and corrections

Receipts remain under `work/gw52/`, including failed/intermediate runs. Counts
below overlap; do not add them or claim a clean full rerun.

| Run | Actual result |
|---|---|
| Initial consolidated format/report/schedule/comparison/topology/shell/editor |72 passed /130.64s after correcting a new test's multiline JS literal |
| Whole UI regression |758 passed,8 failed /1326.82s; retained, not called green |
| Findings plus final schedule owner/device changes |108 passed,2 dark-transition failures /164.33s |
| Final tree/format/report/schedule/equipment label checks |38 passed /66.52s |
| Final forms/native configuration/actions/details/shell/schema/secret receipts |122 passed /233.80s |
| Follow-through comparison/export/shared format |30 passed /57.04s; final two delayed-catalogue/theme/resize/local-clock cases passed /4.03s (overlapping) |
| Shared BE navigation/privacy/accounts/reports/schedules |117 passed /36.28s; two dependency deprecation warnings |
| Ruff, JS syntax/link, diff |passed;90 local JS modules, including worker; no application execution in link check |

The eight full-run findings were reconciled as follows:

1. A schema-fixture click stalled while scrolling. The unchanged product editor
   passed the full affected module and subsequent122-form batch; no invented
   production fix is attributed to this non-reproducing fixture failure.
2. A monitor test depended on wall-clock polling and focus recovery. It now uses
   the fixture clock to exercise the15-second local receipt fallback and confirms
   period retention, manual refresh and no further reads after close. Production
   polling cadence was not increased.
3. Local calendar navigation counted a late font load as a data request. The
   test now rejects API requests, preserving its actual no-vendor/data-read
   contract without making font timing part of that contract.
4. Two tests asserted old literal RGB values. They now compare the stage to the
   shared surface and the label to shared ink, plus theme change/layout checks.
5. Real table/selected-tree light contrast failed4.5:1. Darkened the shared muted
   token; the threshold was retained. A new dark-tree failure exposed the
   summary transition; removed the background animation and reran the tree in
   both themes and widths successfully.

One attempted final test command referenced a nonexistent inventory module;
zero tests ran. It was immediately corrected to the actual equipment module.
The added follow-through comparison test initially used the wrong English
manufacturer label. After correcting that test label it reproduced lost selection
under a kind switch; the production catalogue lifecycle was corrected and both
new regressions passed. It was not merely dismissed as a capture issue.
Capture repair also had an ambiguous sidebar/content button selector; it was
scoped to content. Neither is counted as a product pass.

## Current UI review deliverable

Outside Git:

`~/Documents/Codex/2026-09-30/users-toanlamsaoduocc-desktop/artifacts/SolarOne-UI-format-2026-10-26.zip`

-346 UI states,874 JPEGs,85 distinct routes,182 overlapping dialog scroll parts.
  Fifteen sidebar owners plus common shell/login; desktop1440×1000/light and
  mobile390×844/dark. Every prior336-state owner/label/route has a current match;
  ten additional states. These are UI states, not346 independent product pages.
- Offline searchable/filterable gallery, Markdown critique with per-screen index,
  CSV and sanitized SHA-256 manifest. Critique distinguishes repaired format from
  remaining icon similarity, technical density, empty/read-only feel, chart/
  diagram proportions, long forms, navigation density and mobile usability.
- All874 images decoded and hashes verified. No page overflow in recorded
  captures. Six transient capture attempts were reconciled with completed
  topology/comparison views; no unresolved capture or JS error. The late kind-switch
  race is separately corrected and tested; the comparison result capture is refreshed
  and a loading-state capture is added. One interrupted
  duplicate topology view is an alias rather than an additional state.
-65,212,783 bytes,878 ZIP members; CRC/path/privacy checks passed. SHA-256:
  `0e9b06fac2764c06ab03bce3cb66603845f425f0eced79e869afee67266d97d0`.
- Gallery346 cards, exact UI-ID search, nine-view diagram filter, decoded visible
  thumbnail,390px page bounds and no external requests/JS errors verified.

All874 images are **ISOLATED_SIMULATOR**, without a customer session, raw vendor
payload or production database. Conditional records/one-time-key examples are
synthetic and invalid outside the owned fixture. Every capture phase checks zero
commands and blocks outbound access. No screenshot is committed to the repo.
The prior336-state archive and GW51 eight-image supplement stay byte-identical.

## Native account evidence and boundary

Native Codex IAB tab4 was opened and ordinary autofill login succeeded. Actual
one-plant/ten-device views were inspected across all15 sidebar owners plus
comparison. Sixteen viewport PNGs are local only in sibling `gw52-ui-format/`,
with a separate source/readme/hash manifest. They predate the last shared-tab/
contrast edits; the device image includes compact row/model changes.

After these successes, CUA again returned **Local browser use is disabled in
Work settings**. The final native recapture could not run. This is not missing
login authorization or a reason to request it again. No cookie extraction,
credential change or alternate automation bypass was used. Final format checks
and the complete refreshed catalogue therefore use isolated fixtures. Neither
static photos nor fixture passes establish complete GoodWe, pixel, online map,
source-fresh configuration, compound control or physical acceptance.

## Runtime, storage and source provenance

One READONLY controller PID63658 on8765 and the existing data directory remains;
no backend restart or device probe. Served static bytes match source. Counts-only
check13:30local26Oct: collector last success13:29:57,5of10 rotation, no station
report error. PILOT_CAPACITY_EXCEEDED reflects bounded rotation, not a stopped
collector. DB2,641,920bytes,0commands/samples/durable observations/vendor payloads/
reports; six structural configuration relationships. VENDOR_ON_DEMAND remains.
No quota, purge, background history, credentials, roles or control authority change.

The shared source registry remains86records with identical packaged/docs bytes;
no new source fork or dependency was needed for this presentation work. Build,
source-byte/privacy proof and measured inventory are recorded with this batch's
final checkpoint; code size is not a completion or acceptance percentage.
Final wheel309members/sdist767members contain all305 shipped source files
byte-identically; private runtime/artifact paths are absent. Handwritten source
inventory:184BE files/57,899physical lines,89JS/21,637lines,2CSS/HTML/10,396lines;
181BE test files/37,096lines and112browser test files/18,053lines. These include
pre-existing uncommitted work and are not this batch's delta.
