# GW47 — operating mode and native task UI, 25 October 2026

Status: scoped software checks and actual display/navigation verified below.
This is not whole-GoodWe or physical-write acceptance.

## Source contract and reuse

The official public client asset
[index.24a8e985.js](https://semsplus.goodwe.com/assets/js/index.24a8e985.js),
242816bytes, SHA256
`802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6`,
was inspected as text, not executed/transplanted. Its named-current-mode reader
POSTs `/web/sems/sems-remote/api/v1/remote/get` with exact `sn` and
`functionName:["INVCurrentWorkMode"]`, then reads
`items[].functionName` and `value.INVCurrentWorkMode`. Its mode-to-label table
includes -1,1–12,100–107 and255, with duplicate TOU/delayed/peak variants.
The vendor client's fallback to self_use for an unknown value is deliberately
not adopted. Missing/unknown values remain unknown in SolarOne.

`get-work-mode` returns a firmware work-mode **scheme**, not the current operating
mode; it is not substituted or opened by this reader. The current
[maintainer client](https://github.com/haids3/sems-plus-client/tree/ac7560ee4c629c8ec010afe04129c020cf0fccd5)
client.py and models.py at the existing pin corroborate the separate APIs. Its
cache truthiness/default conversions and setter success do not establish fresh
hardware configuration or a correlated application result. The official setter
also updates displayed address values from the submitted request. That optimistic
echo is not independent readback. Previous four structural probe slots are not
replayed and no new physical command or parameter getter probe was sent.

Additional public modules read as text during this focused contract trace:

| Asset | SHA256 |
|---|---|
| device.c39cb337.js | 8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d |
| useEmsWorkMode.e71b6085.js | ed3efe094ea35754a970f1229728dde896d8c96b4fbf356997c57185f16107e1 |
| index.599e933e.js | 9f87c9af0f8d8473b079f812203d62be030bb6acd83b9f106c1449e0277482f2 |
| index.75433f01.js | c4b8cfc34c4b66482f4a1be1b9a1ec9cc18cda9e72893a0230b5fadb35201bc0 |

The HEMS hook is a separate gateway contract and was not used as an inverter
mode mapping. The already pinned index.module.6ad0f92a.js hash still matches.
Registry `GOODWE_OPERATING_MODE_20261025` records the applicable observation;
reviewed and packaged registries now have83records.

before_project ioBroker lib/semsApi.js and local goodwe/et.py were reopened.
Their hashes remain those in GW46. ioBroker's telemetry transport and local ET
work_mode/work_mode_label at35187 are different read contracts; local register
codes are not substituted for cloud INVCurrentWorkMode. Existing shared signed
transport, authentication, budgets, per-integration serialization and core read
context are reused. No duplicate HTTP client/runtime/dependency/source fork is
needed for this bounded named read. Existing adopted GoodWe/Predbat/EMHASS modules,
notices and user-reported Predbat entitlement remain unchanged.

## Shared implementation

- Optional vendor-neutral OperatingModeReader/OperatingModeReport, with a finite
  semantic mode enum, original target identity, aware local receipt, unknown
  source acquisition time and fixed control_eligible=false. Other vendors can
  implement the same interface; core/UI have no GoodWe or serial branch.
- GoodWe allows only the exact named read for a committed/discovered inverter
  on its current station. Settings inspection lock and single-use scope permit
  serialize it with existing inspection. Arbitrary names, extra request fields,
  foreign targets, non-inverter kinds, cold/disappeared inventory and remote/set
  remain blocked. Cancellation/route change clears the permit. No retry/fallback.
- Existing session/CSRF/site/primary-binding/adapter/credential/revision fences
  qualify the common explicit POST. Output is revalidated after await and omits
  the vendor serial. Duplicate/wrong function, cross-target, boolean/noninteger/
  nonfinite or malformed values cannot masquerade as a mode. Unknown numeric
  modes do not default to self-use. There is no operating-mode persistence.
- Display receipt has a conservative two-minute deadline, independent of source
  acquisition freshness. It is never fed to canonical telemetry.work_mode,
  Configuration, commissioning, motion, command eligibility or billing.
- One compact current-mode read strip is shared by main Control and device
  Remote Control. Read is explicit, with no automatic vendor poll. Busy/error,
  foreign response, unknown and expiry clear the value; no optimistic change or
  switch is shown for this observation. Available-reader indication follows the
  current adapter instance; immediately after a cold restart an internal refresh
  may be required once the collector has constructed it.
- Native Advanced Config now offers grouped task cards, one selected action,
  concise lock reason and closed setup requirements/adapter/profile details.
  Shared keyboard tabs, VI/EN, global app.css and the original controlForm path
  remain. Exact hardware/semantic/role/permission predicate, including no new
  Administrator bypass, is preserved. Selection itself never sends a command.
- Visual QA found the existing selected-task background stayed pale under dark
  theme while its text became pale. Selected tasks now use surface/selected-ink
  tokens. New current-mode small text is readable on the canvas; contrast tests
  retain the4.5threshold instead of weakening it.

## Verification and live receipt

- BE initial242passed/2failed/28.58s: the new fixture marked inventory read but
  omitted the controller's commit-ready flag, and an unauthenticated POST met
  CSRF middleware before route authentication. Corrected the isolated fixture
  and asserted GET401/POST403 separately, without changing production gates.
  Final **244passed/26.72s**, three warnings (two dependency deprecations and an
  intentional malformed-Pydantic-output fixture warning). Covers mode adapter/
  decoder/common API, inspection/read/catalogue, transport/connection, shared
  workspace/readback and source registry contracts.
- UI **36passed/59.24s** before visual fixes, across current-mode/native-task/
  control-layout/inspection files. After global selected-theme repair and adding
  contrast checks,35passed/1failed/59.23s: light small text measured4.487.
  Targeted final **4passed/7.08s** after correcting that color. Other35cases
  already passed after the selected-task fix; runs overlap, not a full-suite
  claim or a sum. Native task tests include a28-combination eligibility matrix
  in each language and shared-form integration without physical sends.
- Main reviewed the agent's disjoint native-device.js/new browser test changes;
  agent did not run tests or use live sources. It was closed before final QA.
- Light EN1440px/dark VI390px current-mode screenshots inspected. Real native
  device Advanced Config and Pin/BMS task switching inspected, with engineering
  details closed. No pixel-parity claim.
- Prior controller77886 was verified, terminated and vacant8765 confirmed before
  one vanilla READONLY83142/session16430 started with the same data-dir. Ordinary
  SolarOne and SEMS+ authenticated browser sessions reused, no token/cookie/
  credential extraction or new permission request.
- SEMS+ inverter working-mode drawer observed through its normal UI without
  changing fields/switches or saving. SolarOne made two explicit named-current-
  mode reads for the selected inverter, the second only after actual display
  expiry cleared the first result, and displayed a recognized PV-export-
  priority mode. This is a separate new display contract, not a replay of the
  prior four settings/cache structural probes. No getDeviceFunctionParameters/cache read, setter or physical command was sent. Cold start initially lacked an adapter instance;
  one internal Refresh after ordinary collector initialization exposed the read.
- Native proof outside Git: chat artifacts `gw47-operating-mode-live.png` and
  `gw47-native-tasks-live.png`. Customer identifiers/values are not in this file.
- Final counts-only DB2641920bytes, commands0/samples0/latest0/station_report0/
  vendor_payload0/observation_receipt0/operating_mode0. VENDOR_ON_DEMAND unchanged;
  no background history, purge, quota/retention or credential changes.
- Final Ruff/88JS module syntax+link/83matching registry records/inventory/diff
  passed. Wheel304members and sdist723members built;287current source/asset/
  registry files match bytes in both. Private work/artifacts/customer DB/real env/
  before_project paths absent; known actual identifier fragments have no matches
  in src/tests/ui_tests/docs. No pytest/agents pending, no commit/push/deploy.
- SEMS+ temporary tab5 closed without saving or changing any setting; SolarOne
  tab6 is the current deliverable. Proof files remain outside Git.

## Remaining engineering

Correlated cloud command-result and independent source-fresh configuration proof
remain unavailable from the reviewed contracts; no order/ACK or command grant is
invented. Current mode is not the set of configured Backup/TOU/Peak Shaving flags.
Full native compound forms and qualified write/readback, G04 logger/parallel/
electrical topology, comparison history cursor/Total/Average/trends and remaining
MPPT/runtime/reference acceptance remain open. Existing authorization is retained;
these are contract/implementation gaps, not a request for permission again.
