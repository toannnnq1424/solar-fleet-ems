# CTL-30 — bounded SEMS+ dispatch through shared engine boundaries

19 October 2026. Partial implementation, not GoodWe control acceptance.
No physical write, new grant, quota change, deployment or customer fixture.

## Evidence used

Re-fetched official public
[index.2fc714af.js](https://semsplus.goodwe.com/assets/js/index.2fc714af.js).
SHA256 remains `95ae5e6556ccc14bcd7594094f982c1ac6e6039efc2d438fd912032b7e5b989a`.
Inspected the setter and its caller, not executed or copied vendor JavaScript.
The request includes waitingForDevice; successful UI code then stores requested
addressMap/bit values optimistically. That is not independent readback.

The pinned MIT
[sems_api.py](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py)
confirms the whole-address numeric envelope and log keys for immediate-charge
end SOC/power. Its non-null-return success/retry behavior is not adopted.
before_project ioBroker/pygoodwe copies were searched; they do not supply the
setter/result contract needed here. Existing source IDs/notices updated in both
registries. No new dependency or upstream source tree imported.

## Implemented

- `GoodWePlus.send(call, before_send=...)` now has a bounded one-request path
  to the inspected setter, using existing authenticated regional transport,
  discovered inverter/plant identity and per-device/account budget.
- Whole-address numeric shape validation only: one address/function/log value,
  frozen before await; no virtual-SN, bit, bulk, action, mode or raw endpoint
  escape hatch. These excluded forms need separate reviewed contracts.
- Engine authority callback is mandatory. Task-local `guarded_call` shares the
  existing guarded-read mechanism, checks after auth/lock/budget waits and after
  response, and restores context on failure/cancellation. No mutable callback
  is stored on the adapter. Existing read entry points still reject writes.
- No automatic reauthentication/retry/fallback after dispatch errors. A success
  envelope (including an undocumented orderId or echoed values) raises
  `vendor_missing_order_outcome_unknown`; no vendor receipt is fabricated.
- Existing engine persists TIMEOUT/quarantine, empty order IDs and audit;
  idempotent confirmation retrieves the same result without resending. A new
  preview remains blocked until proper reconciliation. No engine safety guard
  was loosened to accommodate the missing vendor result contract.
- Plugin coverage is `partial`, informational only. Existing compact UI says
  device-result verification is incomplete and disables preview even if a
  contradictory fixture supplies a VERIFIED capability. No new UI region.

The numeric envelope validator does **not** establish units, safe ranges,
universal intent meaning, model applicability or write authorization. The
production `compile_goodwe` remains fail-closed; no commissioned profile or
configuration freshness proof was added. This sender is not yet reachable as
an operational GoodWe UI command. `order` and engine `configuration` remain
unimplemented for GoodWe; native cache/requested reads are not substituted.

## Verification

- **418 backend tests passed in 25.56s**, four warnings (two dependency
  deprecations and two deliberate malformed timestamp fixture warnings).
  Selection: test_goodwe_control_transport, test_goodwe_plus, test_control,
  test_control_integration_disable, test_transport_guard, test_requested_settings,
  test_control_workspace, test_reusable_control_profiles,
  test_configuration_inspection, test_configuration_catalogue, test_controller,
  test_schedule_planning, test_reconciliation_safety, test_legacy_reconciliation.
- **22 isolated UI tests passed in 36.43s**: control_task_layout,
  configuration_inspection, clear_ui_contract. Compact mobile dark fixture
  inspected; not whole-mockup acceptance. New partial-state contract checks
  no command creation, disabled preview and no internal canary disclosure.
- Tests cover exact request, guard/discovery rejection before network, authority
  changes during auth/budget/lock, cancellation, frozen payload, post-response
  revocation, malformed shapes, missing/unverified receipts, timeout/auth/rate/
  business/JSON/redirect failures, engine quarantine and no retransmission.
- First run exposed test expecting a decoded order_ids list where storage uses
  JSON text; corrected assertion, not storage. Existing read-only test now
  expects the stronger missing-guard rejection and still checks zero writes.
  One mistyped test filename produced no run; excluded from success receipts.
- Scoped Ruff, changed JS syntax, whitespace check, matching source registries,
  wheel/sdist build passed. Not a full-suite or real equipment result.

## Live access and remaining work

Browser access briefly recovered. Normal SolarOne login completed using existing
autofill without reading/logging credentials; overview and control navigation
were observed. The next inspection returned browser-use disabled again. No
vendor command/settings request or browser-policy bypass was performed.
The sidecar audit agent hit its usage limit before returning work; no independent
agent review is claimed. Main agent completed implementation and checks.

Next: establish actual device-result/fresh-readback semantics and reviewed
intent/address mapping, then integrate configuration/compiler and perform a
bounded reversible trial under the existing authorization. Do not generate
receipt IDs, infer freshness from request time or label this complete. Runtime
reload and current checkpoint are recorded in the vendor backlog.

Final runtime: previous owned PID66326 stopped gracefully, exactly one READ ONLY
controller PID68361/session22062 started. Root HTTP200 and updated static control
module verified. This is runtime availability, not authenticated final UI QA.
