# GW61 — battery selector guards and correlated cloud trials

28–29 October 2026. This separates implemented software, native observations and
physical acceptance. No physical setter has been dispatched in this batch.

## Native routing correction and remaining baseline boundary

28–29 October authenticated native observations expose misleading route names:
`deviceSn` on the BAT1 page is the virtual BAT_SYS child, while `batterySn` is
its parent inverter. Exact whole-token equality against SolarOne's selected
inventory entries established this; substring comparison was misleading because
virtual serials contain the parent's serial. MENU.sn and CACHE.sn equal the
parent (`batterySn`), and menu selection also supplies the child's advertised
`batIndex`. Their result scope echoes that same parent. No raw identities are
recorded here.

**The parent's earlier interpretation was wrong.** It described batterySn as the
child, delegated a child-wire patch and reported a presumed routing defect.
The first native SolarOne read after that patch returned409/menu_root, exposing
the mistake. Isolated tests had reproduced the mistaken premise; their pass
never established native correctness. The correction restores the evidenced
parent-plus-explicit-index wire, not a fallback from a failed child request.
Earlier parent-wire zeros cannot be attributed to a routing bug on this evidence.

The retained hardening validates the complete related BAT_SYS selection before
menu I/O: exact discovered same-plant child routes, distinct serials/indices,
connection flags and stable parent/account/transport/selector context around
awaits. It neither parses serials nor infers a child from a rack/ordinal/matching
readings. Parent authorization and result scope remain. A separate single-use,
task-bound battery inspection permit owns the parent-target request bytes;
menu replies must echo that parent. Arbitrary child reads, unrelated settings
features and writes remain inadmissible. Missing values remain unavailable.

Native limit cache displayed upper100, on-grid lower15, off-grid lower40;
immediate-charge fields were unavailable. Telemetry showed waiting/SOC16/power0,
without those configuration fields or their acquisition clock. None establishes
a fresh accepted configuration baseline. Upper99 was staged only in the UI to
distinguish the execute icon, then restored100 and closed without executing.
No toggle, charge/stop/wake, mode, grid/protection or setter was dispatched.

Requested inspection still projects vendor-reported values only. It does not
produce an acquired engine Configuration or establish physical application.

## Shared engine changes

Cloud ACKs/results are validated and owned before awaits, duplicate order IDs
are rejected, and independent readback is fenced after terminal completion.
Malformed replies cannot become success or an endless pending result. Errors
remain literal and do not serialize native values through validation warnings.

`TrialContract` preserves the synchronous default and adds explicit trusted-code
`CORRELATED_CLOUD_ORDER_V1` with a pinned reviewed contract and producer methods.
Its distinct CloudOrderReceipt binds current native terminal success to request,
order, configuration binding, process epoch, task and guarded poll window. The
one-use proof cannot be reconstructed from copies, JSON or durable audit rows.
Bare ACK/HTTP/OrderResult success is insufficient. Independent exact acquired
configuration is still required for baseline, forward verification and explicit
restoration. Failed/unknown/cancelled/restarted trials retain reservations.
Audit-only cloud dispatch evidence also blocks mistaken unclaimed cancellation.

The read-only commissioning projection validates the distinct cloud audit joins,
status sequence and post-completion acquisition. It exposes cloud confirmation
separately from a synchronous protocol receipt, without identifiers/native data.
Journal accepts either legitimate delivery proof only alongside independent
readback; a confirmation alone never renders restored. Projection/export does
not reconstruct trial authority or commission hardware.

No production GoodWe definition or acquisition/result producer is installed by
these generic changes. Native source limits remain in the
[contract delta](goodwe-physical-contract-delta-2026-10-28.md).


A confirmed late-success defect was reproduced independently: a callback could
swallow cancellation or block the loop past an asyncio timeout and then return
success. The engine now checks its monotonic deadline, task cancellation and
permanent shutdown fence after guarded callbacks and immediately before delivery
confirmation and VERIFIED. Shutdown also blocks a new command claim while keeping
authorized idempotent retrieval of existing results. Sent unknown outcomes retain
TIMEOUT/quarantine and trial reservations; proven-unsent outcomes stay distinct.
No retry or automatic restoration is introduced.

Settings/mode DTO revalidation now disables serializer warnings that could embed
invalid native field values. Validation still rejects those fields; the API does
not echo them. Three synthetic privacy cases verify409, no canary in response,
warning or logs, and no command creation.

## Verification and recovery

- Settings/target/catalogue/mode/transport affected tests:403 passed,5 warnings,
  19.30s, `work/qa-gw61-settings.xml`. Three warnings are pre-existing adversarial
  DTO serialization warnings; two are dependencies.
- Core/trials/acquisition/evidence affected tests:512 passed,2 dependency
  warnings,8.31s, `work/qa-gw61-control.xml`.
- Synchronous receipts/ownership/reconciliation:70 passed,2 dependency warnings,
  15.73s, `work/qa-gw61-reconciliation.xml`.
- Evidence-only99/1.29s and Journal UI16/27.20s also passed; these scopes overlap
  the related integration receipts and are not additive full-suite results.
- Two mistaken test-path invocations collected no tests; corrected invocations
  are the receipts above. No failed test result was presented as a pass.
- Settings UI10/21.54s passed. First package321wheel/828sdist/317source
  byte-match/private0 passed. An initial privacy assertion mistakenly matched
  the public `.env.example`; exact path-segment checking corrected that check.
- First reload: soleREADONLY93889 stopped gracefully, port vacant,81.3s account
  gap, then soleREADONLY12905. Native wrong-child request409 exposed the routing
  premise error; no physical write occurred. The corrected parent-wire226test
  scope passed10.60s/4warnings. Final corrected integration/reload/native result
  is pending;12905 has been gracefully stopped for that correction.

Physical acceptance remains open until actual current-command application and
independent configuration readback/restoration are established. Do not promote
the historical callback associations or the new isolated tests as that proof.

## Consolidated follow-through — 29 October

- Final integrated1032backend cases passed64.05s,2dependency warnings only,
  `work/qa-gw61-integrated-final.xml`/`.log`. This includes the corrected
  parent-wire selection, late-deadline/shutdown/cancellation, sync/cloud trials,
  acquisition, evidence, reconciliation, API privacy and registry cases. Earlier
  scoped totals are overlapping receipts, not additional full-suite results.
- Corrected routing403/19.38s passed before the privacy change; related privacy
  follow-through197/13.47s passed with the3 serializer warnings removed. Ruff,
  whitespace and93JavaScript syntax checks passed. Journal16/27.20s and
  settings10/21.54s UI receipts remain separate isolated presentation checks.
- Final build verified321wheel/830sdist members,317source files byte-identical
  in both packages, private paths0. `work/gw61-package-verified.json` records the
  exact hashes. No release/commit/push was made.
- SoleREADONLY12905 stopped gracefully, vacancy verified,522.6s account gap,
  then soleREADONLY32674/same data. RootHTTP200 and4servedstatics byte-match.
  DB2650112bytes,0commands/trials/durable histories,6equipment relationships,
  VENDOR_ON_DEMAND; no account/role/quota/retention changes. Collector current
  receipt is `work/gw61-runtime-verification.json`; initial query used the wrong
  entity kind and was corrected to integration_state without exposing IDs.
- The native tool subsequently returned `Local browser use is disabled in Work
  settings`; inventory returned no browser handles with that error. It prevented
  the final corrected requested-read, screenshot and physical test. Existing
  authorization remains. A plugin permission inspection returned no usable
  browser setting; no setting change or restored access is claimed.
- Opening the Control page through open_in_codex returned queued, not a verified
  visible page. Existing actual screenshot archives remain frozen; no synthetic
  image or earlier image was relabeled as this final native check.

**Physical result:**0setters/0trials/0acceptance records were created. The
production GoodWe dispatch-result/acquisition producers and reviewed mappings
are still absent; this is an implementation/protocol boundary, not missing user
permission. The next native step is one corrected parent-plus-index requested
read, inspect its exact result correlation/acquisition semantics, and install a
producer only when evidenced. Then execute one small reviewed forward change,
independent readback, explicit restore and independent restore readback through
the engine. No cache/HTTP/historical callback promotion or manual gate bypass.
