# GW50 — full navigation capture catalogue and concrete UI fixes

Session: 25 October 2026. Repository HEAD `2e6b893`, branch
`fix/real-data-engine-integration`; pre-existing dirty changes preserved.

## Deliverable

Outside Git:

`~/Documents/Codex/2026-09-30/users-toanlamsaoduocc-desktop/artifacts/SolarOne-UI-review-2026-10-25.zip`

- **336 UI states, 850 JPEGs**, 15 sidebar owners plus common shell/login,
  **85 distinct routes**, 21 navigation aliases. These are states/forms/tabs,
  not 336 independent product pages or a finite count of every possible data value.
- Desktop 1440×1000/light and mobile 390×844/dark for every state; full-page
  heights vary. **178 overlapping dialog scroll parts** reveal clipped content
  without stretching or restyling the UI. Themes are test coverage, not a demand
  that production use a dark theme.
- `index.html`: offline searchable/filterable gallery; `DANH-GIA-UI.md`:
  concrete visual/workflow weaknesses and per-screen index; `screen-index.csv`;
  sanitized `manifest.json` with file hashes, actual image dimensions and source.
- Archive **61,453,449 bytes**, 854 members, SHA-256
  `16cd7281209c3e07e637d639780eef438cd99ce50b3c5ea769a3497339adffdb`.
  All images decoded and SHA-256 matched; ZIP CRC/path/member checks passed.
- Gallery QA:336 cards, exact UI-ID search, sidebar filtering to7 system views,
  visible thumbnail decoding, mobile page bounds, no external network or JS
  error. Preview outside Git beside the archive.

All images are **ISOLATED_SIMULATOR**. No customer credentials/session, raw
vendor payloads, production database, physical command or live-account
screenshot is included. One-time-token views contain an intentionally invalid
sample, not a generated usable credential. Stored/reviewed records exist only
in the owned in-memory fixture. Generated artifacts do not re-enable history.

Capture tools:
`ui_tests/capture_all_ui.py`, `capture_ui_extra.py`, `capture_ui_deep.py`,
`capture_ui_remaining.py`, `capture_ui_audit.py`, `capture_ui_conditional.py`;
archive validator `ui_tests/build_ui_review_bundle.py`. Browser requests are
restricted to the randomly allocated owned fixture origin, the run marker is
checked, fixture HTTP transports deny external calls, and every phase asserts
zero commands. Process teardown targets only the fixture created by that run.

Source-led review covered existing sidebar/nested tabs, plant scopes, device
tabs/native groups, four chart groups/table modes, energy-flow/history views,
onboarding/wizards, settings/provider forms, work order/checklist/time/review/
firmware staging, incident detail/actions, mapping simulation/history/review,
account/key/Agent receipts and revocation confirmations, role restrictions,
common errors/empty filters and mobile navigation. Conditional forms were
opened with disposable fixture records. Obsolete un-routed source functions are
not counted as product screens; actual Google/OSM tiles remain unverified.

## Findings corrected, including work after the first archive

1. Device type filter/table captions now use the shared equipment type owner.
   Exact query codes remain unchanged. No per-serial or vendor-specific UI branch.
2. Unsupported vendor-chart replies no longer display an opaque provider reason.
3. Confirmed actual product race: API-key creation returned201 and opened its
   one-time receipt, but a queued close event from the old form erased the new
   dialog. Shared `workspace.js` now clears a close event only while the dialog
   remains closed. Actual closing still clears token content. Agent and API-key
   receipts are tested against the isolated backend with invalid display strings.
4. After packaging the first331-state review, continued implementation as the
   user requested. Exported the existing schema caption helper for the actual
   command form and preview. Preview uses the plan capability when present,
   attaches an input unit only to an exact matching readback key, and places
   original field names in closed engineering details. It preserves JSON value
   precision/type, zero/false/empty strings, acknowledgement and dispatch gates.
   An unrelated native readback key is not silently assigned amperes or a guessed
   semantic equivalent. Final five captures include the updated preview and
   mobile sidebar, bringing the archive to336 states.

The critique records excessive monochrome surfaces, weak typography/hierarchy,
similar icons (without claiming AI authorship), long forms/tab duplication,
technical density, table/empty-state/read-only feel, diagram/arrow readability,
chart toolbar consistency, feedback and mobile touch/focus limitations. It does
not claim semantic failures merely because a fixture contains empty data, nor
claim visual parity from a no-overflow assertion.

## Executed verification

- Initial family captions/equipment labels: **19passed /37.01s**.
- Related chart/family/actions/sidebar selection: **31passed /70.94s**.
- New receipt regression initially **1failed,1passed /9.07s**. Failure reproduced
  a blank API-key dialog; Agent receipt passed. Corrected shared implementation.
- Receipt/mapping/operational-form regression: **10passed /18.64s**.
- Schema/nested captions/control-layout/receipt regression after preview change:
  **75passed /101.41s**.
- Exact-key/authoritative-plan-unit regression after final refinement:
  **2passed /3.66s**. No command dispatched.
- These scopes overlap and are not added into a full-suite count. No new BE
  implementation in this batch; prior GW49 fullBE3887 is a separate receipt.
- Capture audit retained **14 failed automation attempts** (old labels, unloaded
  subtab, wrong inner group, missing fixture prerequisites). Every one is
  reconciled to explicit replacement screenshot IDs; none is deleted or called a
  product pass. Final manifest has0 unresolved capture attempts and0 JS errors.
- Ruff passed;89 shipped JS modules parsed/linked with
  `node --experimental-vm-modules scripts/check-ui.cjs`; diff whitespace passed.
  An initial check without the VM flag failed because the Node API was disabled;
  corrected invocation passed. One Ruff lambda finding in the bundle tool was
  corrected. Package/source-byte/privacy verification is recorded in the final
  checkpoint after rebuilding the last static/doc changes.
- Final wheel308members/sdist753members built; all304 source files (including
  bundled font/data/notice assets) byte-match both archives and packaged registry
  matches the source registry. Runtime DB/work/screenshots/HAR/logs absent. The
  first privacy assertion incorrectly rejected the legitimate packaged
  `solar_fleet/data` source asset directory; narrowed it to runtime data roots,
  then verified successfully. This is a verifier correction, not removed assets.
- Superseded258-state simulator staging from this task was removed only after
  the final336-state archive passed validation, reclaiming59,914,851bytes. Final
  screenshots, ZIP and proof logs remain; no production/user history deleted.

## Live boundary and recovery

Native ordinary autofill login was successful once (one GoodWe plant/ten
devices); immediately before capture, local browser use became disabled again.
User explicitly authorized enabling it. No setting API was available, and CUA
refused access to the host app for safety. No config patch, alternate live
browser, cookie extraction or authentication bypass was attempted. Therefore
there are **zero live customer screenshots**; the catalogue is a real running
UI with fixture data, not native GoodWe acceptance.

One existing READONLY controller remains PID31192/session13373/8765 using the
same data directory; no restart was needed for static-only changes. Four changed
served JS assets byte-match source. Counts-only DB check:2,641,920bytes,
commands/samples/latest/station_report/vendor_payload/observation_payloads/
receipts/rows/mode observations/report archive0;6 configuration-only equipment
relationships. VENDOR_ON_DEMAND remains; no history persistence/quota increase,
purge, vendor probe, physical command, credential/role change, commit/push/deploy.

Actual correlated cloud application results, independent source-fresh
Configuration, accepted compound controls, qualified historical cursor/Total/
Average/trends and reference/native/pixel checks remain open. Existing
before_project adopted modules remain in use; no new fork, dependency or new
whole-collection acceptance is claimed. Capture completion is not GoodWe
hardware or whole-vendor completion.
