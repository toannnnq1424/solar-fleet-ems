# CTL-38 — distinguish pre-dispatch failure from unknown delivery

23 October2026. Shared engine/transport correction; no physical hardware write.
The DATA-37 vendor-on-demand/no-background-archive policy remains in force.

## Concrete defect and implementation

The engine set `sent=True` before awaiting adapter.send. GoodWe can still be
waiting for authentication, the I/O lock or the account/device budget at that
point. A failure/cancellation there was conservatively but incorrectly recorded
as TIMEOUT, locking a device that had not received any control request.

New task-local DispatchAttempt knowledge starts UNKNOWN for legacy adapters.
GoodWe explicitly opts in before its guarded preparation. Its shared HTTP
transport marks MAY_HAVE_SENT immediately before the control client.request,
after budget and authority checks. Authentication/monitoring requests are not
physical dispatch. The marker is monotonic, scoped/restored with ContextVar,
and contains no serial, credential, vendor response or timestamp claim.

Only an opt-in attempt proven not to have crossed that boundary, with no earlier
order in the plan, becomes FAILED/CANCELLED rather than unknown TIMEOUT. No
automatic retry, resend, fallback or successful receipt is introduced. A new
explicit preview is possible after a proven unsent failure. Confirmation of the
old approval remains idempotent. Legacy adapters, any network-started failure,
any returned receipt (even malformed), and partial multi-step writes retain the
conservative unknown-outcome quarantine. Crash recovery remains conservative:
in-memory knowledge is not reconstructed to clear durable SENDING rows.

The existing journal drawer shows concise VI/EN no-dispatch/cancelled-before-send
copy only for consistent status/error pairs. Contradictory TIMEOUT rows never
claim unsent. CANCELLED is labelled consistently in API/list/drawer/timeline;
Cancelled and unknown Timeout are filterable. Internal errors remain in the
existing closed technical disclosure, not normal-facing text. No extra sidebar,
route, stylesheet or capability permission.

Live QA also found a remaining journal-only raw-ID selector. It now consumes
the existing equipmentCatalog over the complete authorized fleet, then groups
by plant/type and filters by the chosen plant. Names/numbers/serials match the
existing device picker, table and drawer; changing plant clears an incompatible
selection. Missing historical devices retain their recorded label. Distinct
IDs (including virtual battery/meter IDs) are not silently merged or rewritten.
List parameters are URI-encoded; CSV retains the same exact device ID. Added
accessible labels, not an extra control or stylesheet.
The global plant scope also bounds the local selector and Clear action, rather
than silently widening the journal while its summary still represents one plant.

## Source review and reuse

Reopened the pinned MIT upstream sems_api.py at
[72c06c72caf0600272ca2ac17db6474af60d59ae](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py).
It still uses waitingForDevice and
whole-address maps but treats a non-null response as success; that behavior and
its retries were not adopted. Authorized before_project Predbat inverter.py
service/hash handling around lines3030–3070 was read: it distinguishes service
acceptance for dedupe yet deliberately returns true to avoid a fallback, and may
retry next cycle. Those HA-specific outcomes do not prove whether a SEMS request
was physically dispatched. No new upstream code was copied or dependency added.

Current public official SEMS entry is semsV2.5e067317.js, SHA256
5133a8d19ff3d079769d967c1c03fecbf6468f6b80a3d27a6636662c7f5196c9.
Its station-detail index.b3aba8b6.js SHA256 is
16e7a29cf17fab52f7222b0b3372e2111b90472ed87f8c38765cf4103dc5f59a.
The former remote-client index.2fc714af.js now returned404; its old recorded hash
is historical evidence, not a current fetch. Public device.c39cb337.js exposes
an operator-log page helper, but no request/record schema was established for
safe result correlation. A linked chunk timed out once then returned on one
read retry; no device/account request or write was made from that inspection.
No fresh result or configuration measurement clock was discovered or invented.
The presence of a log endpoint alone is not a commissioned readback contract.

## Verification

Affected172 backend tests passed/31.90s, including18 new marker/outcome/journal
cases. Two existing test-client warnings. Coverage includes auth/budget/lock
failure and cancellation, binding revocation, network/HTTP/business errors,
missing receipt, same-key replay, new-preview recovery, concurrency/context
restoration, legacy fallback and partial multi-call quarantine.

Scoped21 UI passed/87.11s before the live selector finding; final6 outcome/filter
cases passed/19.90s. After the catalogue fix,17 UI passed/62.29s across four files:
new catalogue2 + outcome6 + workflow1 + existing equipment labels8. Final rerun
including global-scope/Clear assertions passed17/52.98s. These overlap
the earlier runs and must not be added as independent cases. Synthetic390 VI
and1440 EN screenshots were visually inspected; fixture-only identities.
Initial3 backend failures were a new
fixture's too-short idempotency key; fixed the fixture, not the key guard.
Initial6 UI failures were hash navigation not executing the language init script
and assertions inspecting a closed technical disclosure; corrected to check
visible/operator-facing content. No production security/layout rule loosened.

Ruff,79 JavaScript syntax checks, synchronized registries, diff check and final
wheel/sdist passed. Inventory was recomputed (source counts are not acceptance).
Full backend suite passed3090/876.76s with15 existing dependency/fixture warnings.
No backend source changed after the full suite began. Earlier control-layout14
also passed in the21-case run;31 unique scoped UI cases across the combined
five files, not a full browser-suite or whole-GoodWe acceptance claim.

Runtime: verified/stopped the exact old PID876 and empty port, then launched one
READ ONLY PID7659/session85621 at the same data-dir/8765. HTTP200 and the existing
ordinary authenticated session were verified. Live journal shows grouped
inverters/banks/logger/meter and cancelled/unknown-timeout filter choices, with
zero actual commands (no synthetic command inserted into the live database).
Policy remains VENDOR_ON_DEMAND; archive observations/receipts/payloads, samples
and command counts stayed0 after fresh vendor reads. No cleanup/quota replay.

All tests are isolated fixtures with no live credentials or hardware traffic.
Production GoodWe maps, fresh configuration and durable command-result semantics
remain incomplete. This does not enable or accept production GoodWe control.
