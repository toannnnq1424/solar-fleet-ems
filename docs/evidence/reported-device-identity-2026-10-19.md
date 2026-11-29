# CTL-33 — remembered vendor identity, not control acceptance

## Observed defect and implementation

An authorized live read on 19 October returned a model and eight firmware
component positions (one without a value), while the control identity card
still showed only vendor/serial. The optional information reader existed but
discarded its result after leaving the inspector. Both inverter selections
were subsequently read through the same implementation; no serial-specific
code, customer payload or identifiers were added to fixtures/evidence.

The shared controller now retains one bounded `DeviceInformation` observation
per device, separately from `DeviceIdentity`. Device detail and operational
equipment/control projections expose `reported_information` only within their
existing authorized scope. No new adapter endpoint, parameter map, accepted
profile, telemetry timestamp or writable capability was introduced.

- Context pins site, integration, serial, equipment type, accepted identity and
  integration/binding/site revisions. Disabled or changed context, including
  disable/re-enable ABA, hides the old observation. Routine device telemetry
  updates do not alone invalidate identity metadata.
- Payload is validated again on retrieval. Secret-like/invalid values, future
  or timezone-less receipt times and contradictory control claims are hidden.
- A new partial read replaces the whole observation; older fields are not
  carried forward under the new receipt. A failed request does not refresh an
  earlier receipt. This is explicitly **last-read identity**, not live telemetry.
- UI shows a short model line and collapsed firmware versions in Control and
  Device detail using one shared component and the global stylesheet. Successful
  inspection updates the card in place; reload consumes stored data without
  spending another vendor request. No names for ARM/DSP/BMS are guessed.
- Inventory table/cards show the reported model with an explicit source label
  when no accepted model exists. Search includes the observed model without
  modifying equipment names, ordinal sorting or accepted identity. Inventory
  projection retains the existing site ACL; browsing does not call the vendor.

## Verification

- Affected BE: 194 passed / 32.96s. Additional controller/security/stream and
  final information tests: 153 passed / 17.16s. These overlap; do not sum them.
- Initial UI run: 20 passed, two new tests failed because their locator also
  selected the panel expansion button. Fixed the test selector; two new tests
  then passed / 4.21s. Final consolidated UI: **24 passed / 42.97s**, including
  the added VI/EN inventory search/table/card cases. Final information/ACL BE:
  **38 passed / 10.53s** (included in earlier selections, not additional unique tests).
- Adjacent equipment labels/sidebar-device-data-network UI: **16 passed / 25.95s**.
  No full BE or full UI suite run this slice; CTL-32 full-suite receipt is historical.
- Ruff, changed JavaScript syntax and diff checks passed. Wheel/sdist build
  passed; final artifact rebuilt after the last stylesheet/document changes.
- Fixtures use synthetic identity only, no real credentials/hardware. Tests
  cover cross-site denial, pending-read authority changes, persisted read after
  controller recreation, context invalidation, malicious cache, partial results,
  no control promotion, reload without read and VI/EN mobile/dark presentation.

## Live QA, narrowly scoped

Browser available; existing SolarOne session reused. Previous controller was
absent at recovery. Started one READ ONLY process, then replaced its verified
listener to load this batch (final PID85884/session94538). Initial read after
restart returned discovery-required; refresh reported collector already running.
After collection, both selected inverters returned model/version information;
their cards updated. Reload retained the first device's model and switching to
the other retained its own result. Device detail showed the same stored model.
Browser access was subsequently disabled by Work settings during the final
inventory check; live inventory acceptance is therefore not claimed. Synthetic
mobile identity screenshot was visually inspected; no customer screenshot saved.

No physical command, parameter change, credential change, quota adjustment,
acceptance promotion, production seed, commit/push or external deployment.
GoodWe control still lacks commissioned result/fresh-readback mappings. This
slice resolves metadata visibility/persistence, not full GoodWe acceptance.

Source contract remains `GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016` and CTL-26's
existing public-client inspection. No third-party code newly copied. Next:
resolve actual command/result/configuration proof through the shared interfaces,
then a bounded accepted trial; metadata observations alone cannot open control.
