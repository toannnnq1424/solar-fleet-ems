# GW-CTL-22 — requested parameter reads and readback verification safety

16 October 2026. User permission for safe bounded parameter changes already
exists; it was reaffirmed before this work. This slice implements missing read
plumbing and fixes verification defects, not a claimed completed control path.

## Contract research

Official [index.2fc714af.js](https://semsplus.goodwe.com/assets/js/index.2fc714af.js)
and [index.module.1256c523.js](https://semsplus.goodwe.com/assets/js/index.module.1256c523.js)
re-fetched unchanged (hashes in CTL-21 evidence and both source registries).
Explicit `getDeviceFunctionParameters` request uses sn, addresses, bitAddresses,
addrFuncMap; caller selects resultValues[sn]. This differs from the cache route.
No timestamp/freshness proof is inferred from the endpoint name or request time.

The same official client's parameter-write wrapper sets waitingForDevice=true,
but then feeds the requested addressMap/bitAddresses into client state after
success. That is an optimistic echo, not independent device readback. No orderId/
taskId/requestId was found in the inspected settings asset; this is not proof no
other vendor service has receipts. Do not invent an order endpoint or return a
local-generated ID as a vendor acknowledgement.

The pinned [MIT maintainer source](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py)
was rechecked: setDeviceFunctionParameters returns a boolean based on non-null
response and exposes renewal/retry. Neither behavior establishes durable command
outcome/fresh readback, and automatic write retries were not adopted. Official
OpenAPI/public-source searches did not supply the missing receipt contract.
Proprietary client inspected only; no copied/executed vendor JavaScript.

## Implemented through reusable interfaces

- Optional `RequestedSettingsReader.request_configuration_read` shares the
  strict observation DTO, not the engine's `Configuration`. Source is explicitly
  `VENDOR_REQUEST`, numeric values `reported`, source timestamp absent, control
  eligibility false. Cache/results cannot be relabelled across API routes.
- POST `/api/devices/{id}/configuration-read`: auth/CSRF/site/binding/session
  revalidation, exact target and strict result validation; no commands/profiles.
- GoodWe reads known numeric whole-address battery settings from advertised
  dynamic menus/IDs. Ambiguous/indexed fields and unknown functions are not
  queried. Explicit read includes empty bitAddresses; response must have exact
  resultValues[sn], with no legacy/cache fallback, retry or optimistic echo.
- Existing per-group partial outcomes, rate-limit stop, single-use read permit,
  adapter lock and identity checks apply. Cancellation clears permit/releases
  lock. No separate write escape hatch or commissioned capability added.
- Shared Device/Control UI offers battery cache / battery parameter request /
  inverter catalogue. Scope change clears results; pending disables selection;
  requested response has distinct labels and warns it cannot yet verify commands.
  No route stylesheet or duplicated sidebar. Mobile/VI/EN/light/dark use shared
  design system; synthetic requested-read screenshot inspected at 390px.

## Shared verification defects fixed

Review of the command verifier found cases that could falsely accept readback:
TOU numeric NaN comparisons, ignored unrecognized requested schedule fields,
conflicting aliases selected by precedence, bool equalling numeric 1/0, and
empty expectations/equal null or infinite values. Verification now rejects
these, compares unknown requested slot fields exactly, and requires unambiguous
known aliases. Existing allowed finite tolerances/explicit boolean aliases remain.
This is a stricter verifier, not a new physical-control mapping.

An engine simulator regression submits once, receives a boolean where numeric
current was expected, retains TIMEOUT/reconcile-required and verifies that
idempotent confirm does not send again. No automatic rollback or retransmission.

## Verification receipts

- First requested-read batch: one test reused a CSRF header after logging into
  another fixture account; access was correctly denied. Test reauthenticated the
  intended fixture viewer. No production auth change. Then 180 scoped BE passed.
- Final expanded selection including engine tests: **251 passed in 16.40s**,
  four warnings (two dependency deprecations, two intentionally invalid model
  timestamp serialization warnings). Command:
  `python -m pytest tests/test_control.py tests/test_control_integration_disable.py tests/test_requested_settings.py tests/test_configuration_inspection.py tests/test_configuration_catalogue.py tests/test_goodwe_plus.py tests/test_device_charts.py tests/test_control_workspace.py -q`.
- UI **16 passed in 25.87s**: configuration_inspection, equipment_labels,
  clear_ui_contract. Synthetic fixture screenshots only under ignored work/.
- Ruff, 78 static JS syntax checks and wheel/sdist build passed. Registry copies
  identical. Counts from overlapping selections are not added together.
- Full backend `python -m pytest tests -q`: **2398 passed in 330.81s**,
  15 warnings (dependency deprecations, intentional invalid-result serializers,
  fixture per-request cookie deprecations). This supersedes overlapping scoped
  counts, not 2398 additional tests. No hardware or live account used.

## Live QA and recovery

CUA inventory in this turn again reports “Local browser use is disabled in Work
settings”. User was asked asynchronously to enable the tool, not to re-grant
login or safe-control permission. No browser-session extraction or alternative
route around disabled browser access. No new successful live parameter request.

User then authorized handling it if safe and inside SolarOne. Official OpenAI
Docs (`learn.chatgpt.com/docs/enterprise/chatgpt-work-local-security`, administrator
access section, fetched 16 October) confirms Browser Use is a separate host-app
capability; the condition "inside SolarOne" does not hold. No host security
settings were changed. Actual local policy source remains unknown; the observed
tool error does not establish that an administrator enforced the restriction.

Stopped prior owned READ ONLY process gracefully; started exactly one updated
loopback controller, session99443/PID58105 on 8765. Check process before resume.
Quota remains 512 MiB, no mutation replay, purge, fake history, physical parameter
write, commit/push or deployment. New UI/read route is loaded locally.

## Remaining engineering, not missing user authority

Live scope-matched read response; exact parameter units/ranges/model/firmware;
source-fresh configuration proof; engine-backed compiler/send/result contract
and durable outcome reconciliation. Then bounded safe parameter trial and
verified restoration, without protection/mode/shutdown changes or blind retry
when outcome is unknown. Whole GoodWe and visual parity remain unaccepted.
