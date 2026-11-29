# GW-CTL-21 — separate inverter configuration catalogue

Date: 16 October 2026. Scope: optional shared read-only interface, not full
configuration or physical-control acceptance. User authority for safe bounded
parameter tests already exists and was reaffirmed during this slice. Missing
implementation/readback evidence must not be described as missing permission.

## Implemented

- `ConfigurationCatalogueReader` / strict DTO, guarded POST device catalogue
  API, GoodWe adapter and existing shared Device/Control inspector. No new
  sidebar, per-route stylesheet, vendor-specific core engine or write bypass.
- Explicit inverter scope versus battery cached-values scope; switching clears
  previous results, pending requests disable scope, errors clear old values.
- Same discovered/authorized inverter SN required after remote resolution;
  different/empty remote SN stops, no virtual-ID guessing or fallback.
- Dynamic advertised menu IDs; maximum 24 tabs, 200 functions/category and
  1200 total. Explicit integer visible=0 only; quick-access skipped. General
  functions included as a catalogue category (vendor More-tabs presents it
  separately). Unverified category names display as generic categories.
- Counts/outcomes only, no native IDs/vendor error payloads or parameter values.
  Business rejection preserves other categories; rate limit/backoff stops
  remaining reads without retry. Integrity/auth/unknown errors reject results.
  Cancellation clears one-use read permit and releases the inspection lock.
- No cache read, engine Configuration, write capability, command or device
  source timestamp is inferred from the catalogue.

## Public evidence

Official public client independently inspected, not executed/copied:

- [index.8033c0b5.js](https://semsplus.goodwe.com/assets/js/index.8033c0b5.js),
  SHA256 `98cfbebc8d74086cb0b697dd36678b95066e42d9327a51135c276e36c6da85f9`.
- [index.2fc714af.js](https://semsplus.goodwe.com/assets/js/index.2fc714af.js),
  SHA256 `95ae5e6556ccc14bcd7594094f982c1ac6e6039efc2d438fd912032b7e5b989a`.
- [index.module.1256c523.js](https://semsplus.goodwe.com/assets/js/index.module.1256c523.js),
  SHA256 `64fe63316c7a98d00d5e02527956aab83a18133d07771b156a0fcb8e9e0a9e14`.

Enum export aG is INVERTER; main client maps it to menuCode 0, unlike battery
settings menuCode 1. Read sequence is get-related-sn → getAllDeviceFunctionTabs
→ getDeviceFunctionTabMenus with advertised menuId. Our no-fallback identity
policy is stricter than the vendor client's behavior.

Research also checked [official OpenAPI](https://openapi.goodwe.com), manufacturer
[protocol reference](https://community.goodwe.com/static/images/2024-08-20597794.pdf)
and the already pinned [maintainer project](https://github.com/TimSoethout/goodwe-sems-home-assistant/tree/72c06c72caf0600272ca2ac17db6474af60d59ae).
These are not evidence of commissioned SEMS+ physical command/readback support.
Both source registries and THIRD_PARTY_NOTICES retain the separate provenance.

## Final isolated verification

Commands run with `work/ui-venv/bin/python`; no customer sessions/credentials or
hardware used in automated tests:

```
python -m pytest tests/test_configuration_catalogue.py tests/test_configuration_inspection.py tests/test_goodwe_plus.py tests/test_device_charts.py tests/test_control_integration_disable.py tests/test_control_workspace.py -q
python -m pytest ui_tests/test_configuration_inspection.py ui_tests/test_equipment_labels.py ui_tests/test_clear_ui_contract.py -q
```

- 159 BE passed in 12.70s, three known dependency/intentional invalid-result
  serializer warnings. Earlier 156-pass run superseded, not added.
- 16 UI passed in 25.72s: VI/EN, light/dark, desktop/mobile; synthetic pending,
  partial, empty, remote identity and scope-clear contracts.
- Ruff passed after import-order correction; 78 static JS syntax checks passed;
  wheel/sdist build and git diff whitespace checks passed; registries identical.
- Synthetic `work/qa-configuration-inspection/catalogue-vi-light-390.png` viewed:
  readable controls/coverage/table, no horizontal overflow. Not full mock parity.

## Live QA and recovery

Authorized self-login succeeded by focusing account field, allowing existing
autofill, and submitting the normal form. No credential extraction/reset. Both
actual inverters returned 2/2 battery groups in CTL-20 verification. Those are
cached observations, not fresh physical configuration or catalogue acceptance.

After controller restart, first inverter catalogue read correctly stopped at
discovery-required; refresh was subject to the account cooldown. On continuation,
prior listener was absent; one READ ONLY server was restored, session62148,
PID56536 observed on loopback 8765. Browser tool then returned “Local browser use
is disabled in Work settings”. No new successful live catalogue result exists.
Check listener/session before recovery, never start two controllers. No quota
mutation replay, archive purge, seed/backfill or hardware command occurred.

## Still required

1. Bounded authorized live catalogue read after discovery; compare target/scope.
2. Verified parameter types, units, ranges/enums, exact model/firmware/account
   applicability and actual fresh configuration reads, not cached values.
3. Complete engine-backed compile/send/order/result/readback implementation.
4. Safe test: capture fresh original state, validated small change, fresh
   verification, guarded restoration and verification. Unknown command outcome
   must be quarantined, not blindly retried or overwritten by rollback.

Safe-test user authorization is already granted. Its existence does not make
missing transport/readback code work. Whole GoodWe/UI/control acceptance remains
open; this receipt closes only the isolated catalogue implementation/testing slice.
