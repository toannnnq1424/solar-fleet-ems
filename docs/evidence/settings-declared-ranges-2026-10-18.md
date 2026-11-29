# GW-CTL-24 — typed vendor-declared display ranges

18 October 2026. This closes a read-presentation gap; it is not commissioned
control, a safe operating envelope or fresh readback. User safe-test authority
already exists; missing verified transport/applicability is not missing permission.

## Research and corrected inference

Re-fetched original public GoodWe assets, inspected as text only:

- [Settings client](https://semsplus.goodwe.com/assets/js/index.2fc714af.js), SHA256
  `95ae5e6556ccc14bcd7594094f982c1ac6e6039efc2d438fd912032b7e5b989a`.
- [Result reducer](https://semsplus.goodwe.com/assets/js/pageTracking.3f1c6075.js), SHA256
  `f115eb9c5ba5161e7b6b312f35bfcac411419fdc3a2c452c92fd9c393174ed0c`.
- Shared enum/control asset `index.module.1256c523.js` hash remains
  `64fe63316c7a98d00d5e02527956aab83a18133d07771b156a0fcb8e9e0a9e14`.

Numeric control 3 uses range/gain metadata for its input interval. Endpoint
inclusion/exclusion and multiple intervals are represented explicitly. The
result reducer stores each per-address value directly, and the numeric display
consumes it without gain division. Initial suspicion that response values needed
rescaling was therefore **not implemented**. No evidence of wrong historical
SOC/power values is claimed from this finding. No proprietary code was copied,
executed or bundled; no new dependency.

Public searches also revisited official OpenAPI and the original maintainer
[pinned SEMS API client](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py).
The inspected immediate-charge wrappers do not establish an independent fresh
readback/receipt contract. No retry/write behavior was adopted.

## Implemented slice

- Vendor adapter independently parses numeric control 3 metadata into at most
  eight finite intervals, bounded text length and decimal grammar. Explicit
  numeric positive finite gain required; missing/unsupported/invalid metadata
  stays unknown, not an invented default interval. Raw metadata is not exposed.
- Shared `SettingInterval` and `SettingObservation.declared_range` DTO validates
  finite ordered endpoints, boundary booleans, size and appropriate numeric
  setting kind. API revalidates even mutated adapter model instances.
- Both cache and requested-read paths attach the same metadata. Values are
  unchanged, unclamped, and not divided by gain. No unit is invented. Existing
  identity, scope, read permit, rate-limit and no-command gates are retained.
- Shared Device/Control inspector shows declared range, unknown metadata and
  out-of-range warning. It explicitly distinguishes vendor declarations from
  safe commissioned limits; no automatic corrections or extra write buttons.
- First mobile screenshot exposed cramped four-column rows. The same semantic
  table now reflows to labeled values below 700px via global `app.css`; no
  route stylesheet or duplicated data. Desktop table is unchanged.

## Verification and limits

- **256 affected backend tests passed / 10.97s**, four existing warnings.
  Selection: setting_ranges, configuration_inspection, configuration_catalogue,
  requested_settings, goodwe_plus and control. New tests cover interval unions,
  open/closed bounds, zero, missing/invalid gain, malformed/oversized metadata,
  cache/request consistency, no value rescaling/clamping, API revalidation and
  no hardware command. Full 2441 BE from EMS-23 preceded this batch; not rerun
  or presented as full coverage of these new changes.
- Final UI selection: **11 passed / 18.90s**, after mobile layout refinement
  (configuration_inspection and clear_ui_contract). VI/EN, light/dark and
  390/1440px fixtures checked; final mobile screenshot inspected under ignored
  `work/qa-configuration-inspection/vi-light-390.png`.
- Ruff, JavaScript syntax, wheel/sdist build, registry equality and diff checks
  passed. One READ ONLY controller PID31346/session68657 loaded the new version;
  localhost root returned HTTP200. Prior PID20696 no longer existed; no second
  controller was started alongside it.
- Browser access recovered later in this batch without changing host permissions;
  existing SolarOne login was retained. Live inverter 1 cache and requested-read
  scopes each returned 2/2 groups. Both displayed SOC endpoint range [1,100] %
  and immediate-charge power range [0,100] %. Both responses returned SOC 0 %,
  correctly flagged outside the declaration, with no adjustment. This is a
  scoped live display receipt, not proof of device freshness or valid operating
  settings. Fullscreen desktop layout inspected visually; mobile QA is fixture.
- No account/session extraction or hardware write. Inverter 2 metadata was not
  re-read in this batch; earlier receipts remain limited to their original scope.

## Next acceptance work

Continue metadata verification on the second inverter; unsupported shapes remain
unknown. Continue typed parameter
applicability and source-fresh configuration/command-result contract before a
bounded physical trial. Do not treat numeric ranges or successful HTTP reads as
write permission, firmware compatibility, safe changes or device acknowledgement.
