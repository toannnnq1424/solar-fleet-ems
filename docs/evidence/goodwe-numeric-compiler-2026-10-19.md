# CTL-31 — shared numeric compiler and reuse follow-up

19 October 2026. Partial implementation, not GoodWe commissioning. No physical
write, customer fixture, new permission, quota change, commit or deployment.

## Implemented

- Replaced the standalone GoodWe compiler stub with a callable numeric compiler
  behind `IntegrationPlugin.compile_intent`. Its shipping map remains empty.
- Two distinct semantics: immediate-charge end SOC and immediate-charge power
  percent. No alias to reserve SOC, charge current, generic power or force-charge.
- Explicit reviewed identity, unit/range/step, expected readback and one numeric
  address/function binding. No addresses/ranges/models inferred or shipped.
- One immutable-at-installation snapshot indexed by complete identity + intent,
  shared across serials; no per-inverter/name branches. One thousand synthetic
  serials exercise one mapping; this is not a throughput benchmark.
- Routing is an integration-owned inventory callback, not input from UI. The
  guarded sender retains independent route/authority checks and no retries.
- Adapter wire-map digest included in `ControlDefinition`; generic registry
  requires a matching active accepted definition through optional
  `DefinitionPinnedCompiler`. Missing, malformed, revoked or mismatched pins
  stop before compilation. Existing callables stay compatible.
- Shared function picker gains translated labels and one conditional group.
  No extra cards, exposed addresses or enabled production preview.

## Verification

- Final core selection: **327 passed / 14.46s**, two dependency warnings.
  `test_goodwe_numeric_compiler`, `test_goodwe_control_transport`,
  `test_reusable_control_profiles`, `test_capability_profiles`, `test_control`,
  `test_control_integration_disable`, `test_control_workspace`, `test_controller`,
  `test_schedule_planning`, `test_extension_data_stream`.
- Adjacent selection: **201 passed / 26.43s**, two dependency warnings and two
  deliberate malformed timestamp warnings. `test_extension_data_stream`,
  `test_reconciliation_safety`, `test_legacy_reconciliation`,
  `test_requested_settings`, `test_goodwe_plus`, `test_configuration_catalogue`,
  `test_configuration_inspection`, `test_schedule_workspace`.
  These selections overlap; do not add them as distinct test counts.
- **24 isolated UI tests passed / 40.45s**: control_task_layout,
  configuration_inspection, clear_ui_contract. New VI/EN mobile picker tests
  preserve distinct semantics, disabled partial-state preview, collapsed
  engineering sections, no overflow and no command creation.
- First UI run had a test setup error: hash-only navigation did not execute the
  language init script. Fixed fixture reload; no production language patch.
  An initial misspelled test filename ran no tests and is not counted.
- Ruff/JS syntax/diff checks passed. Wheel/sdist built; final packaging/runtime
  receipt is recorded at the backlog checkpoint after documentation updates.
- Viewed synthetic Vietnamese 390px screenshot at
  `work/qa-control-task/numeric-vi-390.png`; not real-account or whole-UI acceptance.
- Synthetic engine test now uses the reviewed numeric compiler and profile
  registry end-to-end to sender. Envelope success remains TIMEOUT/quarantine;
  re-confirmation does not resend. No fabricated order or fresh readback.

## Source and actual limits

Rechecked pinned MIT upstream
[sems_api.py](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py),
methods setImmediateChargingEndSoC / setImmediateChargingChargingPower /
setDeviceFunctionParameters. The distinct log keys and envelope are confirmed,
not universal model addresses, percent applicability, safe ranges or a durable
result. Implementation is independent; no upstream retry/optimistic success
copied. Existing notices/source registries updated.

Browser inventory still reports local browser use disabled in Work settings;
no attempt to bypass that policy or extract sessions. The user already granted
login and safe testing authority. Production result/configuration/freshness and
actual commissioned maps remain engineering work, not missing user permission.

User additionally directed reuse of the **entire** before_project collection,
with GoodWe first. AGENTS.md now records this; scoped local source/license
findings and concrete reuse decisions are in `docs/legacy-project-audit.md`.
The user then stated purchased Predbat usage rights and authorized SolarOne
reuse. The earlier public-license-only exclusion is superseded; keep original
notices and do not misrepresent user-supplied rights as an audited contract.

Final wheel/sdist, diff and registry equality checks passed. One owned controller
PID68361 stopped gracefully, port confirmed vacant, then exactly one READ ONLY
PID74710/session50953 started with the existing data directory. Root HTTP200 and
the new translated static labels verified; not authenticated live UI acceptance.
