# GW49 — TOU switch compiler, explicit control inputs and status clock

25 October 2026. Consolidated and affected verification receipts are recorded
below. No physical command or production acceptance.

## Execution and scope

The user reaffirmed sustained execution rather than ending at each small milestone.
AGENTS now explicitly requires continuing the next actionable authorized item.
Opening GW48 handoff and RSM00 were persisted: HEAD2e6b893/dirty355, one READONLY
controller92600/8765/same data-dir. A fresh browser inventory again reported local
browser use disabled in Work settings. No session extraction or alternate account
transport was used. Main continued qualified code and isolated test work; two
previously authorized agents had disjoint form/status files. Both are now closed;
main reviewed/refined their work and owns global CSS and verification.

## Primary contract and reuse

The [official mode client](https://semsplus.goodwe.com/assets/js/index.24a8e985.js)
was refetched as text:242816bytes, SHA256
802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6, unchanged from GW48.
The V3 toggle caller sends one named TOUModeEnable bit1/0 to remote/set, with
waitingForDevice and a separate self/virtual target. Other operating modes and
schedule/demand payloads have different fields and dependencies. Their semantics
are not collapsed into this switch. The official setter wrapper returns data;
UI success/optimistic state update does not independently supply a correlated
application result or source-fresh configuration. No new physical probe was sent.

The pinned [maintainer client](https://github.com/haids3/sems-plus-client/tree/ac7560ee4c629c8ec010afe04129c020cf0fccd5)
was reopened at async_remote_set; its None result and docstring are not new wire
proof. Public web index searches returned no applicable additional result contract;
the official asset was accessible through a normal public-source fetch when the
web reader could not open it. No proprietary code was copied or executed.
Registry GOODWE_TOU_SWITCH_20261025 records the limited applicability. The later
DONGLE discovery addition brings the matching registries to86records.

The official device caller JC/ZC uses the downlinked tree only for Pe, exported
as DONGLE. Kt resolves to module function gr:
GET /portal/equipments/{sn}/downlinked/{stationId}. Response data groups have
type/children; actual nodes carry sn/type/children. Group counts and aliases do
not establish membership. Refetched complete official text assets:

| Asset | Bytes | SHA256 |
|---|---:|---|
| index.module.6ad0f92a.js | 286524 | 28e5b1b8d7fb1fb06546e005c1d5bd2fceebfa53d7171ec56faf861591214a64 |
| index.2f47e142.js | 370466 | bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb |
| device.c39cb337.js | 4386 | 8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d |

GOODWE_DONGLE_DOWNLINKS_20261025 records the scope. No source was copied/executed.

Reopened authorized before_project goodwe-master/goodwe/et.py set_operation_mode
and batpred-main/apps/predbat/inverter.py _poll_after_write/write_and_poll_value.
Local ET work_mode writes include additional family-specific steps. Predbat polls
Home Assistant state and may retry/coerce numeric failures. Neither is a SEMS+
named-switch result or freshness contract. Existing shared transport, compiler
pinning, profile/binding acceptance, async control form, structured schema editor,
clock/period DTO and serializer owners are reused. No source fork, dependency,
per-serial branch or competing controller is introduced in this batch.

## Implemented through shared owners

1. TouSwitchMapping/TouSwitchCompiler independently compile only ENABLE_TOU and
   DISABLE_TOU for an exact reviewed SEMS_PLUS V3 definition. Definition digest
   pins the fixed wire operation; enabled parameter must be the intent's actual
   boolean, not numeric/string coercion. No schedule, Backup, off-grid, peak or
   delayed-charge field is changed. Inventory callback must resolve the same
   inverter and V3 scheme; body virtualSn must equal sn. GoodWeCompiler composes
   this with the existing NumericCompiler through DefinitionPinnedCompiler.
   One definition serves many serials; active per-device acceptance remains data.
   Production definitions are still empty. Catalogue/scheme reads install none.
2. The sender snapshots either reviewed envelope, retaining exact scope checks
   before/after authentication/budget/lock waits and one physical dispatch. Missing
   correlated application result remains unknown/quarantined; HTTP success,
   orderId/traceId or echoed requested values never manufacture success. Existing
   command engine preview/idempotency/readback/role/revision protections remain.
3. New command forms require explicit values instead of silently selecting a
   numeric minimum, first enum or unchecked false. Restored drafts preserve zero,
   false, omitted optional values and explicitly empty strings/lists. Boolean
   enums show On/Off with real boolean values. Array rows have numbered headings,
   bounded add/remove actions, compact counts and retained focus; invalid bounds
   do not pad forever or silently truncate. Main removed duplicate default
   engineering notices and raw top-level parameter keys in favor of reviewed
   titles/shared captions. Parameter values/keys sent to the engine are unchanged.
   Main's follow-on review found JSON Schema multipleOf is zero-based while the
   legacy Constraint.step is relative to its minimum. Both form callers now pass
   the correct base; conflicting HTML step anchoring cannot reject valid values
   or accept another grid. Bounds and actual type checks remain authoritative.
4. The common status dial partitions only unreported time into elapsed No data
   and future Not yet using the report's calendar/timezone. All state durations
   still come from explicit vendor intervals; receipt time never becomes uptime.
   A local clock marker, keyboard interval inspection, explicit reported label,
   minute updates and cleanup improve the dial. Historical days retain full-day
   gaps. Invalid clocks, unsupported DST/skipped days and future intervals fail
   safely. A current-day source interval ahead of the browser clock is not clipped
   or relabelled: UI rejects it even within the adapter's five-minute tolerance.
   Table rows remain exact source intervals. No vendor request or history mirror.
5. Existing atomic discovery now requests the official downlinked tree for
   explicitly discovered DONGLE devices. DATA_LOGGER and other aliases do not
   trigger this path. Group containers are omitted; exact child sn/type/nesting
   feed existing RelationshipObservation and the shared qualified forest. The
   same child relation reported by battery and gateway views may merge only if
   parent/type match, preserving the battery source's port. Duplicate children,
   conflicting parents/types/cycles/depth/count failures roll back the temporary
   route map; no half tree is published. Request path/current station/type and
   inventory identities are checked again after authentication/lock/network waits.
   Shared equipment/comparison catalogs label DONGLE as Data logger. It carries
   no electrical/parallel power claim, readings, battery index or write authority.

6. Shared device comparison adds own battery SOC and signed power from existing
   qualified DeviceReport fields, including genuine zero and independent expiry.
   Query/CSV/Excel never borrow station/parent values or acquire vendor data.
   Battery bank/port/rack shortcuts select those channels; logger/meter shortcuts
   select identity, rather than pretending to have inverter AC/energy counters.
   Equipment list, overview and diagram use the same own-reported power/SOC
   display and deadline components. Battery AC/PV cannot fill a missing power.
7. Nested schema captions now use reviewed titles, fixed shared translations or
   localized numbered captions, not native codes. Own-property handling protects
   constructor/__proto__ draft keys while preserving exact JSON keys/types, zero,
   false and explicit empties. Wrapped text inputs retain their caption and label
   focus. New nested tests and main's fixes cover keyboard, mobile and scope.
8. Inventory cards and table reuse one compact action factory: two main tasks and
   a labelled more-actions chooser with shared icons/tones. Parameters, engineering,
   health and controls retain exact selected target and existing guarded owners.
   Opening/closing the chooser is local-only; main dialog now has an accessible
   name. Model-library inspection preserves an explicit equipment context and
   limits later collection setup choices to it without auto-selecting a binding.
   Changing context clears obsolete setup and fences its late download callback.
   Long export semantics are in the closed shared technical disclosure.

## Verification receipt

- Initial scoped control/backend:543passed/30.73s,3warnings (dependency plus
  intentional invalid output fixtures). This predates the separate downlink patch.
- Initial scoped UI:141passed/1failed/7errors/260.55s. One new assertion still
  expected verbose array summary after main compacted it. Seven IANA-zone cases
  passed their assertions but fixture proof filenames treated `/` in test names
  as a directory. Corrected summary expectation and sanitized shared local proof
  filenames; no product threshold weakened. Affected form/status92passed/110.76s.
- Downlink/relationship/comparison/source-registry scoped BE201passed/59.84s,
  two dependency warnings. Shared hierarchy/label/comparison UI27passed/46.65s.
- Main inspected isolated status-ring, numbered-row and light1440/dark390
  inventory-action screenshots. These are simulator proofs, not customer UI QA.
- Full backend **3887passed/735.41s**,18warnings (dependency deprecations and
  intentional malformed DTO fixtures). This predates the battery comparison
  catalog addition; its affected BE **85passed/38.20s** covers query/export/own
  child zero/signed values, expiry and no parent fallback. No new BE changes
  followed that receipt; overlapping subsets are not added together.
- Full UI **654passed/11failed/1406.39s**. All11 findings were corrected, then the
  four affected files **57passed/71.15s**. Old assertions expected a removed-card
  DOM rather than retained —, hardcoded a superseded muted color, lacked an
  existing readingAccessRevoked mock export, or ambiguously matched two status
  nodes. Contrast>=4.5 and no-refetch/zero/authority checks remain. The full-run
  failures remain recorded; affected passes do not retroactively make it green.
- Numeric-grid/schema/deep-profile affected **60passed/150.84s**; later actual
  form/constructor **2passed/9.15s**. Initial battery UI16pass/2fail used an
  inverter with no battery values yet expected units; explicit synthetic own
  readings fixed that fixture, then **18passed/37.69s**.
- Subsequent nested forms initially **57passed/2failed/111.69s** because two old
  assertions still expected raw optional/value captions. Corrected to the new
  readable names. Final shared comparison/battery expiry/related detail/overview/
  explicit and nested forms **123passed/254.60s**. This includes zero/false/exact
  native JSON keys, real entered values, multipleOf grid and own-source expiry.
- Inventory chooser initial8fail/17pass/interrupted78.63s found the main dialog
  unnamed; fixed the actual shell. A further8fail/28pass107.20s used the wrong
  `.icon` selector while the shared vocabulary is `.ui-icon`; corrected CSS and
  assertion, then8affected/17.34s passed. Extended scoped collection/context then36passed/75.38s. Latest colored task
  cards plus late-download test initially8pass/1fail47.63s: the test tried to
  change a selector intentionally disabled by the shared submit guard. It now
  exercises real browser navigation while that request is pending. Final full
  five affected files **37passed/70.27s**, including exact target scoping and no
  obsolete download. No full-UI claim; overlapping subsets are not summed.
- Native account workflows remain unverified while local browser use is disabled.
  The two initial agents were closed; an additional bounded helper could not
  continue due to model capacity. Main owns review/refinement and the receipts.
  Login authority is retained; no bypass, physical command or account API probe.
- Runtime16660 was absent at recovery. After confirming vacant8765, started one
  READONLY31192/session13373/same data-dir; HTTP200 and3static files byte-match.
  Counts-only DB2641920bytes unchanged; commands/samples/durable vendor snapshots/
  mode observations/report archive0 and6structuralrelations(config only).
  VENDOR_ON_DEMAND preserved. Ruff all checks passed;89shipped JS modules parsed
  and linked; git diff --check passed. Source inventory updated. Wheel308members
  and sdist742members built; all291current source/static/data files byte-match
  in both packages,86registry records match, private paths absent. Counts/static
  byte checks and single listener were rechecked after code completion. Fixture
  screenshots copied outside Git for review; no customer identity or data.

## Remaining critical boundary

Actual correlated cloud application result, independent fresh Configuration and
precise accepted compound controls still need evidence/integration. The new TOU
switch is executable candidate code, not commissioned product support. A saved
mode observation, local receipt or explicit-read label does not fill those gaps.
No new hardware command, credential/role change, quota/history recording, cleanup,
commit, push or deployment is authorized by a passing fixture.
