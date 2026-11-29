# GW56 — shared acquired-configuration interface and compact Journal

27 October2026. Working branch `fix/real-data-engine-integration`; existing dirty
work preserved. No release, commit/push, physical command or new vendor probe.
Executed software and runtime receipts are finalized below. Previous native
observations remain the GW55 record; this is not physical-control acceptance.

## Concrete engine gap

A synchronous dispatch receipt already existed, but configuration verification
still required a device clock at every call. Consequently a reviewed direct
transaction without a device acquisition clock could never be used honestly.
Relabelling controller receipt time as device time would not fix that gap.
The GW42 reuse review recommended a separate transaction-observation path;
this batch implements that shared path, not a SEMS+ acquisition guarantee.

## Implemented boundary

- `ConfigurationAcquisitionReader` is optional beside the existing control
  interface. Its synchronous policy selects an exact binding and complete
  field/native-address set with explicit uncached-device semantics. A policy is
  an internal reviewed adapter contract, never discovered from a cache response,
  a brand, profile wildcard or an HTTP success code.
- A guarded dynamic configuration read owns a task-local scope. A reviewed
  producer must provide actual per-field request/response digests, native field,
  correlation and monotonic transaction bounds after validating the protocol.
  Scope completion occurs only after the authority guard succeeds. Cached mode,
  missing/partial/duplicate fields, cross-task or older-read proof fails closed.
- Admission is private to the exact Configuration object/process/binding and
  digests all returned values. JSON restoration, copied objects, mutations,
  process-epoch mismatch and expired transactions cannot inherit it. No device
  timestamp is fabricated; the public Configuration schema stays unchanged.
- The existing source-clock path remains. Preview, pre-send, readback and
  reconciliation now use a typed observation stamp. Readback after the last
  completed dispatch has both wall and process-monotonic bounds. Acquisition
  generation and device-clock generation do not mix in the existing pinned
  Predbat ownership ledger; the vendor module itself is unchanged.
- This does not produce terminal vendor results, commission capabilities,
  bypass device locks, authorize writes, replay sends or restore ownership after
  restart. A small audit reference records kind/controller-observed versus
  source-clock time and the reviewed contract ID; raw field/transport proof is
  not persisted as reusable admission. There is no production GoodWe acquisition-policy/parser producer in
  this batch. Real GoodWe configuration/order/compiler and hardware acceptance
  remain open. The existing SEMS+ cache/requested inspections cannot call this
  interface merely by asserting a local timestamp or successful response.

## Journal follow-through

Primary labels become Commands/Equipment/Activity/Sync in VI/EN. An empty scoped
command list uses full width instead of an empty detail column; filtered-empty
and no-commands states differ. Activity shows tasks, actors and actual outcomes,
with hash linkage details in a native disclosure. Valid/invalid/unknown linkage
is distinct; linkage does not claim tamper immunity or physical command success.
An audit-read failure retains navigation and retry. Sync empty state says only
that no recent errors were recorded. Unknown command outcomes remain visible.

A delegated Journal slice returned an agent usage-limit error after writing
changes. The main agent closed it, reviewed against the GW55 packaged source,
kept the bounded UI edits, and replaced its added mock-DOM harness with real
isolated browser coverage. No extra worker or live account was used for tests.

## Verification and runtime

Full BE:3961passed/18warnings/520.38s before the last audit-metadata addition.
Final affected configuration/engine/ownership/dispatch/reconciliation/journal/
authority/privacy BE:341passed/2warnings/37.35s. Initial affected UI:
75pass/7fail/291.94s; six failures were new test locale/relative-locator mistakes
and one expected the old empty drawer. Corrected21affected UI passed in37.99s.
Scopes overlap and are not added into a full-suite percentage. Dependency and
adversarial-fixture serialization warnings remain in the logs; no real-account
payload was used. Ruff90JS/diff passed. Final build/reload and native recapture
are finalized below rather than inferred from software checks.
Supported Codex IAB again returned the disabled-setting error at opening; prior
login/read/safe-test permission persists. The native JPEG archive stays frozen;
these edits are not represented as new native screenshots. Runtime at recovery
was the existing single readonly25323/8765 instance with VENDOR_ON_DEMAND.

## Final build and runtime receipt

Build succeeded (`work/gw56/build.log`):310-file wheel and781-file sdist,
306 application source files byte-identical,86 synchronized source records,
checked private runtime/archive/database paths absent. Package hashes and
comparison details are in `work/gw56/package-check.json`. These are validation
builds, not a release/deployment claim. Ruff90JS syntax/import/export linkage and
whitespace checks passed; syntax checks do not execute the application.

The exact previous25323 process/command was verified, stopped with SIGINT, and
port8765 confirmed vacant. After a91s+ gap, one new readonly52746/session79521
started against the same data directory. Checked2026-10-27T01:26:49.962696+00:00 (08:26UTC+07):
actual collector success08:26:41local,5receipts/10rotating targets, no station
report error;0commands and durable measurement/history/payload rows,6structural
links, DB2641920bytes,VENDOR_ON_DEMAND. Existing and modified static assets
byte-matched served responses. This is actual collector/runtime health, not
source freshness, a real setting write or vendor control acceptance.

Supported IAB again returned disabled after reload. No alternate browser, token
extraction, source-clock invention, native screenshot replacement or permission
bypass was used. Actual final Journal/Maintenance/map/nested render and GoodWe
production configuration/order/compiler/parser acceptance remain open. The new
contract does not promote telemetry to canonical GOOD or complete DE/AI.

Receipts: `work/gw56/be-full.log`, `be-acquisition-final.log`, `ui-related.log`,
`ui-journal-final.log`, `ruff-final.log`, `js-final.log`, `diff-final.log`,
`runtime-restart.json`, and `work/gw53/gw56-runtime-after-reload.json`.
