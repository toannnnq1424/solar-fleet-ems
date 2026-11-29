# GW-43 — equipment detail and alarm presentation

24 October 2026. Continuation of GW-42 using the user's seven additional SEMS+
references. This is a software/UI slice; whole-reference and physical GoodWe
control acceptance remain open. Final verification receipts are recorded below
only after completion.

## Shared implementation

- The main control workspace and equipment dialog now call the same
  `controlTaskCard`. Both require an exact VERIFIED capability with
  `hardware_verified === true` and a complete implementation before exposing
  preview. The existing command/preview path remains authoritative; no direct
  setter, per-serial branch or new write profile was added.
- Original vendor-neutral cabinet SVG and a physical-unit AC power dial replace
  the former percentage-only presentation. A needle needs a finite current value
  and positive rating within the display scale. Zero is a real zero; missing,
  expired, negative or above-scale readings never receive an invented/clamped
  needle. The actual signed/out-of-scale value remains visible. The illustration
  is not a model photograph or an online-state indicator.
- An allowlisted equipment-information panel opens at the right of the existing
  dialog/workspace and closes with Escape or its labelled close button. It keeps
  the monitoring period and underlying dialog. Model/name may use the existing
  context-qualified vendor observation without another vendor request. Firmware
  component1 is not promoted to a universal firmware version; warranty and
  missing fields are not guessed. Raw metadata/profile data is not rendered.
- The device header and receipt toolbar are compact; repeated native identity
  and cadence explanation start closed. Both light/dark themes use shared
  `app.css` tokens. No route stylesheet, inline style, sidebar or dependency was
  added. Equipment section navigation and existing controls remain available.

## Alarm BE/FE semantics

The existing incident API now presents ACTIVE/RECOVERED/UNKNOWN equipment state
separately from acknowledgement/assignment/closure. A manual closure never proves
physical recovery. Occurrence uses the recorded first observation, with creation
time as a legacy fallback; notes and assignment updates do not move it. UTC date,
equipment-state, search and existing workflow filters are shared by list,
summary and CSV. Search reuses qualified native aliases from the existing local
controller projection, without calling a vendor. Foreign-site device links,
affected devices and alarm-source IDs are filtered from presented records.

The table gives alert, equipment name/SN, fault state, severity, occurrence,
plant and response distinct columns. Details open explicitly in the same shared
right-side panel, rather than automatically expanding forms below the table.
Escape/Cancel return to the list; successful response/note/work-order edits reload
the selected panel. Route/scope/login transitions close it, while background
screen refresh does not discard an active panel or form. Code-only titles receive a neutral
human label; the original code stays in closed Source details. More filters,
analytics/SLA and source explanation start closed. Recovery and workflow labels
remain distinct; pending requests are fenced, and a failed reload clears old
rows/counts/actions instead of leaving stale success UI.

## Parameter integrity and source reuse

[The separate parameter receipt](goodwe-parameter-integrity-2026-10-24.md)
records the current primary getter's authoritative `resultValues[sn]` contract,
source hashes and the concrete duplicate-function ambiguity guard. Duplicate
function IDs within one complete menu no longer become independently named
numeric observations merely because their addresses differ. Other valid menu
rows remain readable. The 55 authored synthetic cases cover this defect,
malformed values, per-group maps and post-await scope loss. No upstream runtime,
proprietary source, new dependency, acquisition clock or GoodWe receipt producer
was imported.

## Verification journal

- Initial full browser run was interrupted after repeated initialization failures;
  it is not a pass receipt. Chromium identified a missing closing parenthesis in
  the new alarm-filter disclosure. The production syntax defect was corrected.
  Node26 `--check` alone did not expose that browser failure, so browser execution
  remains required. The diagnostic fixture retained the failure evidence.
- Subsequent focused checks found a test timing assumption, a fixture that used
  the same string for internal ID and displayed serial, and a duplicate Refresh
  locator; these fixtures/selectors were corrected without weakening the actual
  guards. A desktop geometry assertion then exposed remaining header height;
  the production toolbar/navigation were compacted instead of relaxing it.
- Full BE run `work/qa-gw43-be-full.xml`: **3556 passed, 2 failed**,17warnings,
  953.47s. Both new failures were JSON-less acknowledge fixtures rejected415 by
  the existing request middleware. Adding the required synthetic JSON body did
  not change production permissions. Final affected **214 passed**,4warnings,
  56.62s, `work/qa-gw43-be-affected.xml`, covers alarm/state/role/source boundaries,
  requested settings, observation integrity, inspection and source registry.
  Do not relabel the initial full run as all-green or add overlapping counts.
- Final19 focused UI cases passed63.89s before the alarm drawer. Native/synthetic
  visual review then found the automatically expanded incident details still
  made the list too long. The replacement full run was deliberately interrupted
  at145pass/432.84s to implement the shared drawer; it is not full acceptance.
  Final affected **47 passed/77.73s**, `work/qa-gw43-ui-drawer.xml`, includes actual
  incident creation/response/note/work-order workflow, Viewer restrictions,
  filter/export scope, empty/error handling, metadata/dial and refresh recovery.
- Final full UI collection is **504 cases/81 files**. The recorded manifest
  splits files into two nonoverlapping252-case groups with no artifact-name
  collisions; each test still owns a temporary simulator DB/server/port and blocks
  external requests. Exact JUnit/collection union: group0 **251pass/1fail**,836.67s;
  group1 **250pass/2fail**,748.07s. All504 cases executed exactly once across
  these two groups, with501pass/3fail before the final scoped correction.
- Verified the exact prior listener88285, terminated it, checked8765 vacant, then
  started one vanilla READ ONLY controller **9022**,HTTP200,same data directory.
  Ordinary browser session reused; no credentials copied or auth bypass.
- Native equipment metadata shows qualified name/model/rating and its original
  observation time. Opening/closing it kept Month selected; later local receipt
  updates also retained Month. The actual AC dial rendered physical kW; expansion
  and return worked. No new explicit vendor getter or command was requested.
- Native remote-control detail shows the shared task card and existing disabled
  preview for uncommissioned capabilities. Native alarm table renders an empty
  scoped list with distinct equipment-state tabs and closed additional filters;
  no vendor alarm ingestion is inferred from that empty list. All15 sidebar main
  headings/content loaded without the page-load error view in an agent-owned QA
  tab. This is a render sweep, not acceptance of every nested workflow.
- Full UI exposed a newly over-broad metadata serial-color rule that reduced
  selected rollout serial contrast to4.228:1 in light mode. The4.5threshold is
  preserved; the final correction scopes that rule to metadata only. A separate
  older deep-screen check required an inventory KPI intentionally removed in
  GW-42; it now checks the actual parameter picker, heading and nonempty groups.
  Final **62affectedUI/97.19s passed**, including all3 failing nodes, both light
  contrast cases, dark mode, device metadata, control layout, shared naming,
  reference/deep-screen, incident workflow and drawer cases. The threshold was
  not relaxed. The coverage manifest verifies all504 full-suite nodes and that
  all3 failures are covered by the final62; this is a full run plus scoped
  correction, not a claim of another all-green full run. The83JS/BE production
  sources stayed unchanged during the two full groups; only app.css changed
  afterwards for this narrow selector correction.
- Read-only count queries: commands, samples, observation receipts/rows/payloads,
  alarm receipts, local-device/protocol-receipt and durable latest/station/report
  entities are0. Policy is VENDOR_ON_DEMAND. DB/WAL/SHM aggregate was6,799,056bytes
  at the check; this is not a promise that audit/auth storage never grows.
- Final Ruff, explicit-module syntax for84JS assets, whitespace and source-registry
  byte equality passed. Final wheel/sdist build and package privacy passed, with
  12 required implementation/asset entries byte-identical to current source.
  No DB/work/probe/HAR/cookie/customer screenshots are packaged. Inventory was
  regenerated:175BE Python files,83first-partyJS,2CSS/HTML,168BEtest/fixture files,
  82browser-test/fixture files and5scripts. These are inventory counts, not an
  acceptance percentage. Screenshots stay in this chat artifacts outside Git.
- No test process remains running. Runtime remains one vanilla READ ONLY9022 on
  8765. Browser2/tab5 is the new equipment QA deliverable; the user tab4 was not
  repurposed. No physical command, purge, quota, credential or release action.

## Remaining acceptance

No physical command was dispatched. An optimistic setter response, trace ID,
cached zero, source inspection, generic illustration or passing synthetic suite
does not establish commissioned hardware, fresh configuration acquisition,
stable command-result correlation, exact device photo/firmware/warranty, Google
tile acceptance or full pixel parity. Existing interfaces/proofs and bounded
vendor-on-demand RAM policy remain in force. No telemetry mirroring, deletion,
quota change, credential change, commit, push or release was performed.
