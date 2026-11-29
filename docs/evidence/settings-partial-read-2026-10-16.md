# Settings inspection partial outcomes — 16 October 2026 (GW-CTL-20)

## Implemented scope

Existing shared ConfigurationInspection/SettingsSection, the GoodWe reader and
the existing Control/Device inspector now preserve successful groups from the
same inspection when another group receives a vendor business rejection. Each
group has a validated read/unavailable outcome and an implementation-owned reason.
Missing selectors and unconfirmed connections are visible independently, not
hidden behind a single top-level reason. Response ordinals include unavailable
groups and are explicitly not physical battery identifiers.

Rate limits/backoff stop the remaining requests without retries. A failed group
never receives old values or another group's cache. Identity, malformed data,
authentication and unknown exceptions still reject the entire result. All
selectors are checked before menu/cache I/O; the exact device route is checked
before and after every group request. Single-use permits are cleared even after
exceptions. API availability requires a readable nonempty group, not just an
error section. DTO validation rejects failed groups carrying values.

UI shows coverage, separate group cards, empty catalogue states and human-readable
reasons in VI/EN; no native addresses/function IDs or arbitrary vendor errors.
Uses existing app.css and sidebar owners. No command, profile or physical test
was added. Cache remains ineligible for fresh command readback.

## Research and limitations

Re-fetched the three assets under GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016;
SHA256 values still match the existing source registry. Inspected pinned upstream
72c06c72caf0600272ca2ac17db6474af60d59ae, sems_api.py battery functions,
test_immediate_charging_entities.py and release notes. Original maintainer issue
[262](https://github.com/TimSoethout/goodwe-sems-home-assistant/issues/262)
describes battery lookup rejection preventing broader setup; this is supporting
community context, not proof of a failure on the user's hardware.

Public official-client inspection also established the separate catalogue path:
getAllDeviceFunctionTabs → advertised menuId → getDeviceFunctionTabMenus, with
get-related-sn resolution and a device-type-specific menuCode. Battery general
settings cannot be relabelled as full inverter configuration. These additional
endpoints were not added to the transport allowlist or called against the account.
Exact remote identity applicability, translated catalogue semantics, full
configuration, order/result and fresh readback remain unimplemented/unverified.
The [manufacturer API overview](https://community.goodwe.com/static/images/2024-08-20597794.pdf)
does not establish this private web-client write/readback contract. Proprietary
client bytes were inspected only, not copied or executed.

## Verification

- 138 BE passed, 10.05 s, three known warnings (two dependency deprecations and
  the deliberate invalid-Pydantic-model fixture). Selection: configuration_inspection,
  goodwe_plus, device_charts, control_integration_disable, control_workspace.
- 16 UI passed, 25.37 s: configuration_inspection, equipment_labels,
  clear_ui_contract. Includes partial/all-failed reads, cleared previous values,
  no automatic retry, VI/EN/light/dark at 390/1440 px.
- Ruff src/tests/ui_tests, all 77 JS syntax checks, wheel/sdist build and
  git diff --check passed. Source inventory regenerated; counts are not acceptance.
- Synthetic mobile partial-result screenshot visually reviewed at
  work/qa-configuration-inspection/partial-vi-light-390.png (ignored, no customer data).
- Live session before interruption was authenticated; initial QA tab and process
  disappeared across the subsequent continuation. Recovered one READ ONLY server,
  PID51804/session33024; new QA browser2/tab1 has empty login fields. Current
  partial-outcome behavior has NOT yet been verified against live vendor responses.
  No credentials were extracted/reset, no quota mutation, no physical command.

Next: after authentication, one bounded inspection per inverter and confirm
coverage/errors; do not induce vendor limits or disconnected batteries on live
hardware. Then implement the independently verified full catalogue identity path
and fresh readback contract. Do not claim whole GoodWe acceptance from this slice.
