# CTL-27 — task-first control UI and implementation audit

18 October 2026. Not GoodWe control acceptance. No physical writes, new write
permissions, device profile promotion or model/firmware inference.

## Verified implementation gap

- Shared `CommandEngine` has preview, immutable confirmation, serialization,
  idempotency, send/order/readback handling. The existing UI uses `/plans` then
  `/commands`; this slice keeps that path rather than adding another executor.
- GoodWe plugin has no compiler registered. `goodwe_control.compile_goodwe`
  also always raises. Both Classic and Plus inherit `ReadCloud` configuration,
  send and order methods that refuse operations. GoodWe physical control is
  **unfinished implementation**, not simply missing user authorization.
- The local GoodWe helper/brand translator produces reference packets, not
  device execution. Different mode-register mappings in those helpers do not
  establish equivalent applicability. Removed UI claims of exact/safe generic
  vendor packets and the arbitrary Sungrow default for an unknown vendor.
- `ControlProfile` currently bundles a contract with device-specific acceptance.
  It should evolve toward reusable, versioned compatibility contracts referenced
  by device binding/acceptance records. No per-serial code copies are required.
  This architectural separation has **not** been implemented in this slice.
  No claim of 10,000-device load readiness or automatic commissioning.

## Implemented

- Optional vendor-neutral `control_implementation` metadata in plugin description
  and the scoped control-state API. GoodWe explicitly reports `not_implemented`;
  unspecified plugins stay `unverified`. This describes software, never grants
  a capability or write permission. Tests prove even an `implemented` declaration
  does not unlock unverified commands. Non-exact capabilities no longer count as
  accepted in the control-state summary.
- One grouped function picker, one selected-action state and the existing
  preview form replace the grid of many unavailable cards. All intents remain
  discoverable once; no new control or automatic parameter read on selection.
- Settings inspector and current-readings table live under keyboard-accessible
  Diagnostics, closed by default. Explicit Advanced route opens diagnostics.
  Schedule, multi-device and journal shortcuts retain their existing owners.
- No opaque capability reasons or server exception strings in the main task UI.
  Missing implementation is explained separately from operator permissions.
- Shared global CSS only; existing theme tokens govern surfaces/borders. Visual
  QA found white-on-white plant scope in dark mode: corrected shared select
  foreground/background and added a 4.5:1 contrast assertion.

## CTL-25/26 continuation checked in this slice

The previously interrupted shared setting-integrity and device-information
changes were included in affected backend tests. Optional model/version reader
uses discovered device scope, two bounded GETs, identity revalidation and explicit
partial outcomes. It returns vendor-reported metadata separately from accepted
DeviceIdentity, does not persist/promote identity or unlock control. Firmware
component numbers are response positions, not guessed ARM/DSP/BMS names. Invalid
or unsupported version syntax remains unknown. Shared inspector identity-scope
fixture checks values, scope clearing, partial failure and no commands.

The original public-client inspection identified GET equipment/{sn}/information
and equipment/{sn}/version/firmware with deviceType/pwId. `modelType.data` is the
model observation. Source assets remain independently observed, not executed or
copied: index.2fc714af.js, index.module.1256c523.js and index.8033c0b5.js, with
hashes retained in the source registries. No live metadata receipt this slice.

## before_project reuse: evidence, not completion claims

- Existing packaged model catalogue and read/decode pipeline, plus SEM-derived
  hourly EWMA forecast code, are actual reuse already present in the repo.
- The prior legacy audit records 30 projects, not one already-integrated EMS.
  Import manifests/third-party notices do not prove cloud or local control works.
- Direct read of `~/Downloads/before_project` returned
  `Operation not permitted`, including after the user explicitly authorized
  Downloads access. The filesystem permission request returned no added access.
  No workaround, credential extraction or modification of OS protections.
  User was told how to grant OS folder access or supply a copy under work/.
  This initial blocker is now resolved: subsequent user permission allowed
  reading the 30 directories and original GoodWe source. See CTL-28 evidence;
  do not continue asking for Downloads permission.

## Verification

- Final affected backend selection: **279 passed / 17.03s**, three warnings
  (two dependency deprecations and intentional invalid-DTO serializer warning).
  Selection: control_workspace, device_information, setting_observation_integrity,
  configuration_inspection, configuration_catalogue, goodwe_plus, control,
  capability_profiles, control_integration_disable.
- UI selection: **26 passed / 42.73s**: control_task_layout,
  configuration_inspection, clear_ui_contract, ui_completion_pass,
  explicit_calculations. Covers VI/EN, 390/1440px, light/dark, retained preview,
  unavailable controls, optional diagnostics and no-command observations.
- Initial failures were test-fixture errors (required fields missing from a
  synthetic Capability and selection of a nonexistent fixture intent), corrected
  before final runs. No claims based on the unsuccessful runs.
- Desktop and mobile synthetic screenshots inspected in ignored
  `work/qa-control-task/`; no customer identifiers or screenshots committed.
  Final post-contrast verification/build/runtime receipt recorded in checkpoint.
- No full-suite rerun, real hardware trial or whole mockup visual acceptance.
- Final post-contrast control UI selection: **6 passed / 9.92s**. Later CTL-28
  adds packet-error coverage; its receipt is recorded separately.

## Next engineering work

Complete GoodWe native compile/send/result/fresh configuration contract through
the existing engine; reuse original local GoodWe/OpenEMS/other relevant sources
only after reading their implementation and license/applicability. Do not replace
missing command/result/readback with optimistic UI success. Separate reusable
compatibility definitions from per-device acceptance without removing safety
checks. Keep the task UI compact while these engineering gaps are closed.
