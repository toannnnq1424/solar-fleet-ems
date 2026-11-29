# GW60 — SEMS+ action audit and shared metadata/catalogue integration

28 October 2026. Code and isolated verification are separate from account and
hardware acceptance. No customer identifiers or private payloads are recorded.

## Implemented slice

- [Action inventory](../semsplus-feature-gap-audit-2026-10-28.md):336indexed actions
  across14groups using current official WebV1.2/AppV1.6 manuals, public caller
  inspection and explicitly historical account observations. Conditional appendix
  fields, unseen roles/regions and submission outcomes remain open. This is not
  exhaustive SEMS+ parity or an acceptance percentage.
- Optional `DeviceWarrantyReader`/strict DTO, independent GoodWe projection and
  scoped `/api/devices/{id}/warranty-inspection`. The single explicit lookup accepts
  the discovered exact serial and existing route, task-bound one-use permit,
  no redirects, session/CSRF/binding/revision revalidation and existing budgets.
  Output contains period ordinals and exact ISO calendar dates only. Unsupported
  epochs/formats remain unknown; aliases, PDFs, raw payloads and URLs are excluded.
  No history/cache retention, background lookup or capability promotion.
- Shared metadata panel offers Check warranty for all adapters; unsupported,
  empty, rejected and malformed outcomes remain distinct from legal coverage.
  Dates use UTC calendar formatting rather than a local-timezone day shift.
  Firmware component versions already read are available in a closed disclosure,
  without guessing ARM/DSP/BMS or replacing commissioned identity.
- Catalogue categories preserve bounded presentation-only entries, currently the
  seven already-reviewed semantic kinds, with unknown entries counted separately.
  Legacy count-only `None` differs from an explicitly empty `[]`. Limits are200per
  category/1200total. API revalidates nested DTO instances; UI validates before
  rendering card/disclosure contents. No extra vendor calls, values, editor or
  setter arise from listing. A changed scope invalidates late catalogue replies.
- Independent review found Basic information captured an older dialog snapshot
  while Equipment information used the refreshed monitor. Both now share the
  current receipt; qualified identity updates with it. Access revocation clears
  the information and disables the entry rather than retaining old details.

## Verification actually executed

| Scope | Outcome | Durable local receipt |
|---|---|---|
| Agent warranty/adjacent consolidated |407passed,4warnings; before final redirect guard | Agent report; overlaps later scope |
| Agent final warranty |103passed; after redirect guard | Agent report; not added to407 |
| Main metadata BE initial |216passed,1failed,1teardown error,2warnings/15.58s | `work/qa-gw60-metadata-be.xml` |
| Corrected API fixture |12passed,2warnings/5.07s | `work/qa-gw60-warranty-api-final.xml` |
| Main final catalogue/inspection/read/API |214passed,3warnings/15.07s | `work/qa-gw60-catalogue-be.xml` |
| Initial UI scope |Interrupted test harness, then38passed/15teardown errors | `work/qa-gw60-metadata-ui-final.xml` records latter; not a pass |
| Fixed component-only harness |17passed/20.65s | `work/qa-gw60-warranty-ui-final.xml` |
| Final combined UI/lifecycle |91passed/116.58s | `work/qa-gw60-final-ui.xml` |

Initial BE defects were in new fixtures: assumed serial versus current fixture
identity, and a replaced adapter not restored before teardown. Initial UI harness
returned an unresolved Promise to evaluate, then removed workspace DOM during
async login boot. The final harness loads an isolated static document; it still
imports shipped modules/styles. Existing full-workspace metadata tests and the new
V1→V2/revocation regression pass in the final combined scope. These are overlapping
affected scopes, not a new full suite or real hardware exercise.

Ruff over src/tests/ui_tests,92module syntax/import linking,89-entry synchronized
source registries and diff whitespace checks passed. Build succeeded:318wheel/814sdist/314source
byte matches and private paths0 (`work/gw60-package-check.json`). Graceful75725stop,
portvacant and168.6s accountgap preceded one READONLY84719/8765. At16:32:21UTC+07,
collector lastsuccess16:32:13 with5/10rotation/PILOT_CAPACITY_EXCEEDED; DB2650112,
0commands/trials/history/warrantyrows,6relationships,VENDOR_ON_DEMAND unchanged.
Seven changed static assets match served bytes. OPTIONS405/AllowPOST confirms the
route without invoking a lookup; OpenAPI remains disabled404 as configured.
`work/gw60-runtime-verification.json` is the sanitized receipt. Inventory regeneration is a
source measurement, not a test or completion percentage.

## Native and physical boundary

Supported IAB2 was retried through its documented API and returned
`Local browser use is disabled in Work settings` before tab contents. It is not
proof the user's browser or SEMS+ account is disabled. No browser policy was
changed or bypassed; no additional permission was requested. New UI screenshots
or real warranty/catalogue replies were not produced by isolated tests. The prior
185-image actual-account ZIP remains unchanged; new views need native recapture.

Earlier GW60 BAT1 navigation opened protection/configuration drawers and read
cache structure only. No toggle, save or setter was used. Before reload there
were0commands and0trial entities. Cache100/15/40 is not an uncached restoration
baseline, and no terminal application result was established. Current production
GoodWe definitions remain empty; no account role or write gate was changed.

[Cloud-control research delta](goodwe-cloud-control-delta-2026-10-28.md) documents
why user-log IDs, HTTP business success, waitingForDevice, optimistic UI updates,
source telemetry clocks and cached configuration are not substituted for a
correlated device result. Public manuals expose navigation, not a normative
acquisition/result schema. SEMS+ stays the active path; LAN/HA is not required.

The actionable external contract question has been prepared but not sent: whether
this exact setter waits for addressed-device application acknowledgement; which
terminal success/error/partial/timeout fields it returns; whether the explicit
parameter getter reads the device during that exchange; and, if asynchronous,
which equality key joins dispatch to independently queryable terminal results.
No support message was sent without authorization. Until an independently
reviewable answer or equivalent evidence exists, hardware acceptance stays open.

## Remaining priorities

1. Actual native metadata/warranty/catalogue and changed-monitor recapture when
   the supported browser tool is available; retain the same authorized session.
2. Establish the exact SEMS+ acquisition/result contract, implement only the
   evidenced producer/mapping through existing interfaces, then one bounded
   baseline→forward→readback→explicit restoration trial using existing authority.
3. Qualify alarm page/detail schemas and date basis, then a bounded vendor-neutral
   observation reader inside the existing Incidents owner. Native acknowledgment,
   favorites, exports and canonical incident promotion are separate contracts.
4. Continue other action gaps from the matrix, including upstream sharing,
   reports/subscriptions, upgrade history, dispatch/workflow and conditional
   diagnosis. The current slice does not complete those workflows.


## Follow-through: native pages and shared integration, 28 October

The later authorized IAB2 session recovered through the supported API. Existing
SolarOne and SEMS+ authentication was reused; no browser setting, credential,
account role or vendor ACL was changed. A dedicated QA tab avoids navigating the
user's active SolarOne view. Earlier tool-gate statements above describe their
recorded time, not the current browser state.

### Native observations and corrections

- One explicit warranty lookup from the actual SolarOne device card returned a
  vendor calendar end date matching the native information panel. No PDF was
  followed and no warranty payload was persisted. Two actual native screenshots
  were saved outside Git; their customer data is excluded from packages.
- The native device-level firmware label comes from information-row
  `safetyVersion.data`, separately from component versions. The optional shared
  `reported_device_version` field now preserves this qualified display version;
  it does not set commissioned `DeviceIdentity.firmware` or a capability.
- Historical operation rows actually expose `req` (JSON string), `resp` and
  `callbackReq` (objects), request/batch references and exact device/plant joins.
  A type-only check of five retained in-memory rows confirmed these types without
  exporting their values. The new `VendorCallbackEvidence` projection reports
  qualified vendor history diagnostics only. Named and numeric reply shapes
  differ: the numeric initial response omits the request reference. The evidence
  addendum corrects the prior broad field-absence conclusion; it does not promote
  old vendor commands to a new SolarOne result or fresh configuration.
- The native inverter alarm icon qualified the selected-SN alarm-page request,
  status and vendor calendar encoder. One recovered page returned four exact
  device/station-scoped rows. No confirm/star/delete/export was invoked. The
  optional reader permits one explicit page of fifteen records and at most31
  inclusive calendar days, not the native90-day default or a retention claim.
  Event time strings remain native calendar text; singular thirteen-digit time
  fields, durations and timezone are not inferred.

### Shared implementation

`VendorAlarmHistoryReader`, query/DTO and GoodWe adapter sit behind the existing
scope/session/revision/budget/transport fences. The new device-scoped POST is a
non-persisting observation. It does not call canonical alarm collection, create
or recover an internal incident, or change a device/control state. Unknown
classification stays unknown; current native fault token is presentation only.
Missing/duplicate/cross-device/page/status/calendar data fail validation. Known
unsupported equipment returns an unavailable result before I/O.

The existing Incidents toolbar and device Journal & Alarms tab use one shared
reader and global stylesheet. Reads and next/previous pages require explicit
clicks; changing device/date/status clears old rows. Detached or changed-scope
replies are ignored. The vendor catalogue is also reachable directly from the
existing advanced configuration tab through the shared configuration panel.
Closing that panel prevents late responses from changing discarded content.
Technical callback facts and read provenance remain in disclosures.

Two code workers handled callback/alarm backend and qualified display version.
The realtime diagnostic did not establish a cause for readings observed at
*different* times in a fresh tab: inventory/detail use the same latest report.
It did confirm the shell defers inventory rendering while a filter is focused;
a separate in-place-refresh repair is in progress, with no change to freshness,
online or control eligibility semantics.

### Consolidated checks in this continuation

- Main affected backend:1015passed/3warnings/39.81s,
  `work/qa-gw60-followthrough-be.xml`. Includes native alarm API/DTO/adapter,
  callback parsing, metadata, GoodWe transport and acquisition/trial/receipt
  safeguards. Two dependency deprecations and the deliberately malformed DTO
  serialization warning were reported. This is an affected scope, not a full
  suite or hardware test.
- First combined UI:119passed/1failed/190.12s. The failure was an incorrect new
  test label (`Logs & Alarms` versus the actual `Journal & Alarms`); corrected.
- Final affected alarm/callback UI:38passed/54.57s,
  `work/qa-gw60-alarm-callback-ui-final.xml`. The other new metadata/catalogue
  cases passed in the119 scope; scopes overlap and are not added into a full
  suite count.
- Ruff src/tests/ui_tests passed.93JavaScript modules and local import/export
  linking passed with Node's required `--experimental-vm-modules` option; the
  earlier invocation without this option failed in the checker environment,
  before application execution. New runtime/build/native receipts follow below.

Production GoodWe definitions remain empty. No new SolarOne physical command or
trial has been dispatched. The remaining acquisition, current-dispatch result,
reviewed mapping and technical operator context cannot be supplied by historical
callbacks, cache values or HTTP success. SEMS+ remains the active integration;
optional LAN/HA instructions are not a prerequisite or repeated user question.


### Actual follow-through and final runtime

Authorized SolarOne QA read the selected-device alarm page twice (initial defect
and corrected UI), one information/component-version lookup and one operation-log
page. Four alarm rows and their occurrence/recovery calendar strings matched the
native view; the repaired primary title is localized rather than the resource
key. Version010101 propagated from the explicit read into Basic information.
The operation log showed fifteen rows, qualified named callback matches and
separate insufficient/unrecognized numeric cases; none is a SolarOne command.
No next-page crawl, vendor mutation or automatic retained-history flow ran.

The focused inventory patch uses the existing mounted local-snapshot owner and
stream events, replacing display readings in place while preserving filters,
view/action elements and valid chooser state. Complete observation replacement
clears omitted/expired values; scope/revision/lifecycle fences remain. The shell
yields to that owner instead of adding a second GET/full rerender. It adds no
vendor collector, polling timer, per-serial branch or control/online promotion.
Worker checks:47VM/lifecycle passed/2.62s; later43passed/34.11s includes27VM,
2real isolated browser cases and14existing browser checks. Scopes overlap.
Main's integrated final UI receipt is recorded below after completion.

Actual IAB comparison at12:52:31.922Z and12:54:08.903Z showed different inventory
readings with the search input still focused and its value unchanged, without a
manual collect/read button. This establishes mounted updating for the observed
account, not subsecond vendor freshness, all widths or physical-control effect.
The final native card layout was also inspected. The repetitive implementation
claim in the global footer was removed; source/freshness qualifications remain
where they help interpret the relevant data.

Graceful84719SIGINT, vacant8765 and69.5s account gap preceded oneREADONLY93889.
At12:55:09Z /19:55:09UTC+07, collector lastsuccess12:54:38Z with5/10rotation and
PILOT_CAPACITY_EXCEEDED. DB2650112bytes,6relationships,0commands/trials/measurement
archives/vendor-alarm-history/control-history/warranty rows; VENDOR_ON_DEMAND
unchanged. Nine changed served statics matched local source at that observation.
`work/gw60-followthrough-reload.json` and runtime verification contain counts and
hashes only. No auth/retention/quota or profile gate was changed.

Final build after the footer edit succeeded:321wheel/823sdist members and317
source byte matches, private paths0; final inventory browser test bytes also
match the sdist.90source records are synchronized;56additional registry/history
checks passed/5warnings/12.12s (dependency and deliberately malformed-fixture
warnings). These overlap other scopes, not an added full-suite total. Known
customer-identifier fragment checks found0matching files in src/tests/ui_tests/docs;
this is a focused check, not a universal DLP/security claim.

Eleven actual IAB JPEGs plusUI-REVIEW.md, offline gallery andmanifest are delivered
as a separate501737-byte/14-member supplement, SHA-256
`cb1ad99cbbbeff37e9bdb34bc9def777b510202caf4eeb8ffed1925bd7ab34bc`.
The previous185-image archive is frozen; no fixture screenshot was substituted.
The supplement labels the pre-fix finding, final repaired view and UI weaknesses,
and does not claim every conditional screen or whole UI parity. Customer images
remain outside Git and software packages.


### Final integrated check

`work/qa-gw60-integrated-final-ui.xml`:151passed/162.03s after all functional
integration and the corrected label. Includes the real isolated browser inventory
cases plus its27deterministic VM cases; no customer browser or device is used in
that suite. The footer-only copy removal does not change workflow behavior.
Final Ruff93JS/import/diff and source inventory are recorded separately. All
three workers were reviewed and closed. No test process remains intentionally
running; runtime93889 continues its existing read-only collection policy.
