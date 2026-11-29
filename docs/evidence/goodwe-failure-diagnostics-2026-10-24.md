# GW-41 — diagnosable reads, mounted refresh and reference refinement

Implementation and software verification completed; whole-GoodWe/control and
whole-reference acceptance remain open. GW-40 receipts are baseline, not evidence for this code. No hardware writes, credential changes, retention
changes, new background vendor fetch or repeat cleanup.

## Recovered defect and source findings

`goodwe_plus_request_rejected` formerly erased the native code and operation.
It could originate during authentication or the requested history read. Earlier
wording implying a proven account-permission cause was too strong. Prior two
failed reads cannot retrospectively establish the missing code; they are not
evidence that GoodWe forbids this function for the account.

Current official [request wrapper](https://semsplus.goodwe.com/assets/js/requestSemsPlus.7fa87ba5.js)
was inspected as text: SHA256
`fa48cf9163f46fa46813f5540c43ac0b4c918b6e22e3c916f4a26f8ed432c9c5`.
It accepts numeric0/string0/00000, separates HTTP errors, and requests sign-in
for C0602/C0607/numeric100002 (except cross-login) or A0301. This is evidence
for the client's sign-in handling, not a universal explanation of every code.
Independent implementation invalidates only these exact codes, never replays
the failed request, and leaves unknown business failures unclassified.

The [device helper](https://semsplus.goodwe.com/assets/js/device.c39cb337.js)
imports the `C` export of [user.e67670c1.js](https://semsplus.goodwe.com/assets/js/user.e67670c1.js).
That export is `j`, the remote-v1 base, not the similarly named non-v1 base `A`.
Re-fetched hashes match the prior pins. The existing history prefix, scope
filters and bounded pagination remain consistent; no alternate route was tried.
The pagination consumer's dataList/total/current/size contract also still matches.
Public assets were not executed or copied into production.

Authorized before_project ioBroker `lib/semsApi.js` signing/error implementation
was reopened. Its raw response debug logging and message-regex login/retry are
not adopted: they risk leaking payloads and retrying ambiguous business errors.
Existing signed transport is reused; this is not another vendor client.

## Implemented changes

- Shared immutable diagnostic contains only fixed operation/stage, HTTP status
  and a bounded inspected native-code grammar. No URL, device/account identity,
  headers, free-form message or payload. Stable error strings remain compatible.
  Per-exception context avoids shared last-error races; no audit/cache storage.
- History error UI distinguishes authentication before history from history
  response failure; main copy does not claim missing permission. A closed
  diagnostic disclosure shows the safe fields, never native raw text. Unknown
  codes cannot authorize control, reset credentials or switch data centres.
- Mounted topology/map refresh patches reading/status slots through existing
  scoped ready/changes/reset packets. Burst coalescing, visibility/route/authority
  fences and teardown retain inputs, selection, disclosures and map iframe/camera.
  The shared latest-read action avoids remounting these owners. No automatic
  vendor POST, independent socket, recurring local poll or new sidebar/styles.
- Existing energy sections use separate number/ring grid tracks, theme-aware
  warm/green/blue block backgrounds and readable typography. Invalid allocation
  values do not reappear in tooltips; zero/missing remain different. Calendar
  boundary arrows retain their disabled state under the real async button owner.
- History labels use existing shared display-only i18n. Delimited native keys
  are localized independently; unknown keys and original values remain in the
  existing verification disclosure. No unit/control semantics are inferred.

## Verification and live findings

First scoped136BE/12.51s passed, then142BE/12.80s after code-shape diagnostics.
Full3310BE/420.14s/17warnings passed for the earlier diagnostic snapshot, before
the final code-shape/timespan changes; it is not a full-suite receipt for them.
New energy-history assertions initially
flagged an empty style attribute left by Chromium month-input interaction;
no inline CSS existed. The test now rejects nonempty styles and stylesheet
elements, preserving the actual design-system constraint. Affected35UI/65.72s
passed after that adjustment. The full initial UI run was455pass/14fail/875.42s:
12 empty-style fixture assertions and2 substring5kW assertions matching another
device's2.5kW. Exact-value assertions corrected; no source deadline was renewed.
Affected120-case rerun was119pass/1fail: an old expiry-only test received a
legitimate stream READY. Those fixtures now explicitly isolate deadline timers
from source events; the new27-case suite separately exercises actual bridge
ready/changes/reset, focus, scope, visibility, teardown and provider retention.
Final35UI/75.26s covers history labels/diagnostics and isolated expiry consumers.
Full3336BE/567.24s/17warnings passed after the timespan fix. The final restriction
of P0214 classification to the history operation and its new non-history
regression were verified by the expanded263BE/19.07s run; the earlier full3336
receipt is not relabelled as a full3337-case run. Warnings were dependency and
legacy test-cookie deprecations plus deliberate malformed-model fixtures.
FullUI27163 was interrupted by a tools/client update without a terminal receipt;
its status is unknown. The replacement fullUI12401 writes a durable JUnit
artifact to work/qa-gw41-ui-final.xml and completed **471passed/981.67s**. No UI
failure or skip was reported. These receipts overlap scoped runs and must not
be summed. No test process remains running.

The first instrumented live read established CONTROL_HISTORY/BUSINESS_RESPONSE/
HTTP200 but its native-code grammar was too narrow. Added absent/null/unknown
code-shape distinction and bounded alpha-numeric code support; no native message
or payload retention. A post-restart attempt stopped at the discovery gate,
before the history endpoint. One normal latest-read action returned WAITING;
after the source had synchronized, a second actual history request established
HTTP200/P0214. No auth renewal, region switch or automatic history retry occurred.

The official public translation metadata route was established by
`admin.82c1965a.js` and `useEnsureTranslation.1b2fd2f0.js`: GET
`/web/sems/sems-admin/api/translation/query` with langCode=en, langVersion=0,
env=prod, systemName=semsplus. No account/credentials were sent. Its public CDN
[English dictionary](https://oversea-gops-hk.oss-cn-hongkong.aliyuncs.com/goodwe-translation-server/semsplus_V434_en.json)
maps P0214 to **Missing Parameter**. Dictionary SHA256:
`09b45e84ef6603d46ade67774f8154728b3f8e8855dc768e8ef2f68604e63d9a`.
This establishes the failure category, not an authorization denial.

Comparing the actual request builder with the inspected official caller exposed
the missing `timespan` field. It now comes from explicit same-station vendor
metadata or one scoped existing station-information read, preserving zero and
fractional offsets, not the host timezone. Missing/invalid metadata fails before
the history POST. Scope and timespan are fenced across waits; a single-use
permit pins the exact body. Scoped162BE/16.14s and final expanded263BE/19.07s
passed (overlapping receipts; not additive).

Corrected first-page reads succeeded on two discovered inverters:15/129 and
15/163 records. The same interface/reader handled both; no serial/model branch.
The second view confirmed localized switch/time-of-use/time labels. Native
day/month repetition keys and remaining common setting names were checked
against the public dictionary and independently labelled in shared i18n; no
full dictionary or proprietary code was copied. Source statuses remain separate
from SolarOne command results, even when the vendor reports success.

Counts-only checks after those reads found0commands,0samples,0observation rows,
payloads and receipts, and0durable report artifacts. VENDOR_ON_DEMAND unchanged.
The tools/client update stopped48945 and its managed session. After confirming
no controller/listener remained, one detached READ ONLY58840 was started on8765
with the existing data-dir and final backend; HTTP200 and ordinary authenticated
SolarOne session reuse verified. No startup service or credential change added.
Both temporary agents completed
and were closed. Synthetic390px light consumption/dark history and embedded
1440px consumption previews were inspected; no customer screenshots/payloads
were written to repository evidence.

One explicit UI model/version read for the second inverter returned a reported
model through the existing shared information-inspection endpoint. Both inverter
rows then showed their reported model, including after an ordinary page reload;
there is no accepted-model override or serial-specific logic. Battery/logger/
meter models remain missing where unreported rather than inheriting an inverter
model. Native map QA showed the configured OpenStreetMap street layer, directory,
GPS marker and current plant metrics; this does not accept Google tiles or
physical connectivity, and no provider setting was changed.

With the second inverter selected in the topology, a typed search retained its
value and keyboard focus while the displayed AC value changed on an actual
source update. Selection and reported model stayed intact, establishing a live
mounted-refresh observation in addition to isolated regression coverage. No
physical connection was inferred from the inventory: recorded wiring remains0.
All15 canonical sidebar entries were subsequently opened under the ordinary
admin session; their main headings loaded without role=alert errors. This is
a read-only rendering sweep, not acceptance of every nested workflow or writes.
Expanded native consumption charts were visually inspected with independent
100% splits and nonoverlapping numbers/rings; the native allocation view also
remains available in the same section. No customer identifiers were saved to
repository screenshots; an identifier-free energy UI proof is in the chat's
artifact directory outside the repository.

Final Ruff,80 JavaScript syntax checks and wheel/sdist build passed. The packaged
registry matches source, and package members contain no runtime data-dir, work
directory, databases, HAR or cookie files. An initial filename audit falsely
flagged18 legitimate packaged contract/license assets because its path predicate
required a leading slash; correcting that audit produced0 private candidates.
Source inventory regenerated24 October:174BE,79JS,2CSS/HTML,166BE-test,76UI-test
and5script files. These are inventory counts, not completion percentages.

No physical write or whole-GoodWe/UI acceptance has occurred.

## Recovery and next engineering gate

Keep the existing one READ ONLY58840 on8765 and the dirty working tree; do not
replay DATA-37 cleanup, quota changes, vendor history pages or physical commands.
The current model observations are not commissioned firmware profiles. The
next missing contract is stable setter/result correlation and terminal status
application semantics plus transaction-bound configuration source time/cache
guarantees. The inspected settings consumer's optimistic submitted-value update
does not establish them; operatorTime in history remains issue time. Continue
with verified shared capability/profile contracts, never serial-specific logic,
fake timestamps or vendor history statuses promoted into engine results.

Read-only sidebar rendering and reference refinement do not close all nested
workflows, physical topology or Google tile acceptance. OSM was observed with
the admin's existing setting; no provider/key setting was changed. The ordinary
local session and energy view are left open as the browser deliverable.
