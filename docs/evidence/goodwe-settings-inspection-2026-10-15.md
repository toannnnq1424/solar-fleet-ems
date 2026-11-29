# SEMS+ settings inspection — 15 October 2026

## CTL-17 follow-up — 16 October 2026

- User restored login; authenticated UI verified, no longer blocked on login.
- Live cache failed the previous blanket companion-data rejection. Safe boolean
  diagnostics established a nonempty companion dict that was not the query echo
  or the result map. No raw response or customer identity was persisted.
- Re-fetched official client hashes still match CTL-16. Its reader explicitly
  consumes `resultValues[sn]`. The adapter now uses that schema when the key is
  present, ignores unrelated companion fields, and never merges/falls back to
  legacy data on malformed/foreign/extra-serial maps. Legacy sn/data is used only
  when resultValues is absent. This supersedes CTL-16's mixed-field rejection.
- New synthetic tests cover companion canaries/conflicting numbers, absent
  selected values, no mutation, foreign identities and invalid-map no-fallback;
  cache remains ineligible for command verification. Intermediate query-echo
  hypothesis was rejected by live diagnostics, and that provisional code removed.
- Official reducer inspection additionally identified per-address lists of
  value records. Single unindexed numeric rows are supported; empty/null stays
  unknown; bit/index/multirow responses cannot be selected by guessing. Source
  hash and scope recorded in the synchronized registries/vendor-source-audit.
- Final scoped backend **129 passed, 9.40 s**, three known warnings; shared
  inspection/clear-UI contracts final **11 passed, 17.58 s**. Ruff, 77 static JS syntax
  checks, wheel/sdist, synchronized registries and whitespace checks passed.
- Final live verification succeeded on both existing inverters: each returned
  two battery-setting sections with numeric cached observations and vendor units.
  One second-inverter request failed at the cache transport stage; a bounded
  retry after waiting succeeded. It is not proven which transport cause occurred.
  No physical command or fresh device readback. UI groups unmapped catalogue
  entries into counts instead of repeated anonymous rows and reports known
  rate-limit/backoff/rejection reasons without arbitrary vendor text.
- Current runtime: one READ ONLY listener PID 30903/session 50528, loopback 8765.
  User tab Devices was left untouched. Temporary control QA tab preserved for
  continuation; last selected second inverter with successful cached read.
- Independent observed issue: latest-reading UI reports historical archiving
  paused because its budget is full. No purge, quota increase or timestamp change
  was performed. Read-only budget query: 268435036 / 268435456 logical bytes,
  5403 receipts and 160232 observations. Byte cap, not receipt/row cap, is full;
  these are budget counters, not the physical database file size. Investigate
  retention/capacity without deleting history or mislabeling receipts as source time.

## CTL-16 follow-up — 16 October 2026

- Independently rechecked official public-client assets and pinned hashes in
  `GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016` in both source registries.
- Corrected parent `deviceType` to the discovered INVERTER, one explicit nested
  BATTERY_BANK layer, connected BAT_SYS/BATTERY_RACK selection and advertised
  `no` only. `translateCode` is no longer mistaken for identity. Disconnected/
  unknown-connection groups have an explicit UI reason and are not queried.
- Recursive menus/functions/relationFuncs are bounded by depth 8, 50 menu nodes
  plus root and 200 function rows. Battery group limit remains eight. Native
  addresses/IDs stay adapter-local; collisions are never queried.
- Supports official `resultValues[sn]` and legacy `{sn,data}` separately with exact
  identity, rejects populated mixed/foreign representations. A redundant equal
  `sn` and null legacy `data` are accepted, not competing value maps. Strict plain finite decimal
  strings can be displayed as numbers; never guesses scale/unit/freshness.
- Related-device transport validates exact serial/type/station query before I/O.
  Settings reads retain the single-use permit, serialized inspector and route
  revalidation; no new write endpoint or engine Configuration path.
- Expanded **108 BE passed, 9.47 s**, three previously documented warnings. Selection:
  configuration_inspection, goodwe_plus, device_charts,
  control_integration_disable, control_workspace. **15 UI passed, 23.28 s**:
  configuration_inspection, equipment_labels, clear_ui_contract. Ruff (after one
  import-format fix), all JS syntax, synchronized registries and build passed.
  These overlap earlier results; do not sum them as unique coverage.
- After allowing null legacy `data`, affected inspection tests: **45 passed,
  2.88 s**. This is an overlapping regression selection, not 45 additional tests.
- Final expanded regression after that correction: **108 passed, 9.20 s** with
  the same three warnings. Ruff and whitespace checks passed again.
- Live reads reached cache parsing but rejected simultaneous response fields;
  sanitized internal diagnostics contain stage/reason codes only. The final
  null-field correction has not yet been verified against the live response.
  Subsequently the UI reported reauthentication; reload confirmed empty login
  fields. No credentials were available to complete authorized self-login.
  Current single READ ONLY listener: PID 27705, session 36145, loopback 8765.
  Next authenticate, load discovery once, then one bounded inspection; inspect
  the safe reason code if still rejected, not raw payloads or repeated retries.
  No physical command, usable live configuration or fresh readback is claimed.

The sections below preserve the preceding batch and its limitations.

Scope: GW-CTL-15.2, read-only inspection through a reusable interface. This is
not completion or commissioning of GoodWe cloud control. User permission for a
safely bounded physical test exists; the missing pieces are implementation and
device evidence, not repeated user approval.

## Implementation

- `ConfigurationInspection` / `SettingsInspector` is separate from engine
  `Configuration`; vendor cache can never be supplied as fresh command readback.
- GoodWe reader resolves related battery groups and their advertised index,
  then function menus and dynamic address/function IDs. No default index or
  hardcoded register map. Unknown parameters are not read; colliding addresses
  are not queried. Only known numeric settings and allowlisted units leave the
  adapter, never native IDs, free text, addresses or raw payloads.
- Calls are bounded (eight groups, 50 menu children, 200 functions per group),
  serialized per adapter with single-use exact-body read permits and existing
  HTTP scope/budget/backoff protections. The write endpoint remains forbidden.
- Shared POST inspection route uses session/CSRF/site/binding guards before,
  during and after I/O; validates DTO and serial; no command or profile is created.
  Unsupported adapters return an explicit unimplemented result, not fake support.
- Existing control workspace and device control dialog share one read-only UI.
  Cached, action-only, unavailable and ambiguous states are distinct. Unknown
  units stay unknown; missing values stay missing. Pending/error clears prior
  values, duplicate click is blocked, errors cannot expose vendor text.
- An integration test caught shared `btn` disabling before callback; the reader
  now uses its own pending flag. Dark screenshot QA caught a global hover color
  that painted pale background under white text; it now uses the canvas token.

## Source and limits

`GOODWE_SEMSPLUS_SETTINGS_20261015` in both synchronized source registries pins
MIT upstream `72c06c72caf0600272ca2ac17db6474af60d59ae`. Source paths, license and
limitations are in vendor-source-audit and THIRD_PARTY_NOTICES. No upstream code
was executed, no customer fixtures were copied, no new dependency was installed.
The community write example returns a success envelope without a durable order
receipt or fresh device timestamp. Its retry/legacy fallback was not adopted.

## Verification

- Initial BE: 71 pass / one incorrect unauthenticated-status assertion; CSRF
  correctly precedes login, assertion corrected. Then 79 passed. Final expanded
  BE selection: **81 passed**, 9.71s, two dependency deprecations plus one expected
  Pydantic warning from deliberately invalid model-copy fixture.
  Command: `work/ui-venv/bin/python -m pytest tests/test_configuration_inspection.py
  tests/test_goodwe_plus.py tests/test_device_charts.py
  tests/test_control_integration_disable.py tests/test_control_workspace.py -q`.
- Initial UI: four component cases passed, one real-workspace callback failed.
  Corrected UI + clear-ui-contract: **11 passed**, 16.40s. Light/dark VI/EN at
  390/1440px; no horizontal page overflow, zero/unknown/partial/error/retry states.
  Final hover contrast/history-toolbar rerun is recorded in the checkpoint.
- Ruff all source/tests passed; all 75 static JS files passed syntax checks;
  wheel/sdist built with `python -m build --no-isolation`. Inventory regenerated.
  Selections overlap; do not add runs as unique test totals.
- Synthetic screenshots only in `work/qa-configuration-inspection/`; light and
  dark mobile reviewed. No actual customer screenshot stored in tracked files.

## Authorized live read and remaining work

Existing SolarOne session was authenticated on inspection (do not repeat the old
login-blocker claim). Restarted one controller READ ONLY, retaining existing
data-dir; no seed, write flag, profile override, commit/push or deployment.
The new UI mounted and completed its first actual read with no readable battery
configuration catalogue for the selected inverter. That establishes UI/route
operation, not successful configuration readback or absence of hardware support.

Still open: live battery selector/function-menu applicability, exact identity,
model/logger/firmware, write permission discovery, vendor order/result semantics,
fresh device readback, reviewed ranges/units and one reversible bounded test plan.
No physical change, shutdown, restart, force charge/discharge, protection change
or blind retry was sent. Full GoodWe and visual parity are not accepted.
