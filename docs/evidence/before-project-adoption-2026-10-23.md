# Source-library adoption and GoodWe corrections — 23 October 2026

> Historical internal evaluation. The public packages dated 29 November use
> SolarOne's independent ownership tracker. The local Predbat source and license
> copy are excluded. [Current notices](../../THIRD_PARTY_NOTICES.md).

## Implemented, not just candidates

The user authorized source forks/internal libraries for the whole before_project
collection, reaffirmed scope beyond GoodWe and reported purchased Predbat rights.
AGENTS records the standing instruction; no repeated license-only exclusion.

1. **Predbat ControlLedger:** adopted the standalone 616-line source module
   byte-for-byte under vendor/predbat, SHA256
   ac5632f1971cf9a6e9fb7b6c9637ec8a0ff4590b5ec8804f69e84ce96dc5d3ee.
   Original notice/license retained. The shared CommandEngine calls a SolarOne
   wrapper: only VERIFIED readback and its actual device timestamp confer
   session-local ownership. A later fresh configuration from the same device/
   binding can produce a scoped change-detection audit. Unknown outcomes clear
   ownership; missing/nonfinite/stale values cannot contradict it. Readback
   tolerance is retained. No extra reads or writes are issued by the ledger.
   The upstream HA event buffer is cleared after use; owned values are not
   restored across controller restart. This is diagnostics, not attribution of
   who changed a setting or automatic permission to overwrite it.
2. **EMHASS forecast feedback:** extracted/adapted get_mix_forecast's first-slot
   blend into a small MIT numerical module, removing pandas/HA dependencies.
   Existing forecast-baseline endpoint has opt-in feedback=true; the EMS form has
   one unchecked-by-default option. Only current-hour load W from a fresh GOOD
   sample, the same training binding and the same device may blend. Conflicts,
   absent/old/future readings and insufficient forecast history leave the
   baseline unchanged. PV is unchanged because curtailment feedback is not known.
   Arrays are copied and subsequent hours are untouched. No optimizer or device
   dispatch is implied; the result remains advisory and accuracy unmeasured.
3. **GoodWe library:** installed the existing pinned optional goodwe==0.4.10 in
   work/ui-venv. A new test runs the actual ET decoder through GoodWeLocalAdapter
   using synthetic protocol frames and socket denial. This adds real dependency
   integration evidence to earlier fake-driver tests; no local device was probed.
4. **Existing reuse:** SEM community hourly EWMA, HA Solarman's 30 candidate
   definitions, Glance's 10 candidate profiles and Sungrow HA's 99 fields remain
   integrated from prior batches. They are not counted as new work on 23 October.

Source notices and both registries identify the actual modules and their limits.
measure_code excludes vendor source from handwritten application LOC. The local
fork and adapted kernel are packaged, with licenses, in the ordinary wheel.

## Full collection assessment

The read-only scan found **30/30 projects, 24,226 files and 43/43 matching selected
source pins**. See [machine receipt](before-project-reuse-2026-10-23.json),
[driver assessment](before-project-drivers-assessment-2026-10-23.md) and
[EMS assessment](before-project-ems-assessment-2026-10-23.md). The latter two give
paths, source hashes, dependencies, transports and per-project reuse decisions.
The scan does not establish correctness of all source or whole-tree Git revision.

EMHASS has a real CVXPY/HiGHS battery/grid optimizer and PV/load forecasts, but
the local package restricts Python to <3.13 while this environment is 3.14.
The small feedback kernel above is integrated; full numerical-backend extraction
is still open. OpenEMS contains real ESS constraint, scheduler and tree-allocation
implementations, with Java/OSGi dependencies. Its v2 addConstraintAndValidate is
not implemented validation; a source port needs explicit feasibility checking.
No wholesale optimizer, second controller, HA lifecycle, firmware or daemon was
installed. Candidate driver forks include Growatt and Eybond surface modules.
Their exact next modules and reasons are in the assessment, not silently omitted.

The older esp-eybond-collector GPL label was wrong: its unchanged local LICENSE
is MPL-2.0. The audit table is corrected. The old ioBroker Classic-only description
is incomplete: inspected lib/semsApi.js also has SEMS+ support. None of this
establishes a durable GoodWe command result or fresh readback contract.

## GoodWe BE/FE corrections

- Routine atomic rediscovery rewrites site/binding revisions and used to hide a
  valid last-read model/firmware receipt. Preserve it only when it was valid
  immediately before that transaction and the post-discovery identity/context
  still matches. Never re-stamp it or revive data invalidated by a previous ABA,
  credential/scope change, corruption, missing device or model replacement.
- Device detail uses the shared equipment name/ordinal with serial separately.
  Empty local-history/diagnostic regions are collapsed behind an explicit
  navigation action; expansion choice survives read-only refresh. Existing vendor
  chart remains ahead of native fields and no chart request is automatically sent.
- Device chart caches pin exact station/inventory context, include calendar range
  endpoints across midnight and return isolated copies. Invalid dates/timezones,
  overflow, range/group mismatches, duplicate clocks and unproved MPPT channels
  are rejected with fixed errors. Status on DST days remains unsupported because
  the native HH:mm grid cannot disambiguate its intervals.
- Consumption cards retain reference labels/gradients and responsive spacing.
  Rounded displayed shares are allocated within each donut, preventing 100.01%.
  The independent donut denominators and original energy values remain intact.

## Verification and live scope

Final consolidated receipts:

- Full BE: **2882 passed, 15 warnings / 399.28s**. Dependency deprecations and
  deliberate malformed-input serializer warnings remain visible; no failed test.
- Selected UI: **125 unique tests across 21 files passed** over the final scoped
  runs below and the seven-file adjacent selection. The latter initially had
  30 passed / one outdated control-root selector; corrected that test locator
  and reran all three reference-style tests: 3 passed / 7.06s. Collection-only
  confirmed 125 unique node IDs; it is not counted as execution.
- Global Ruff, JavaScript syntax, registry equality and whitespace checks passed.
- Wheel and sdist built; wheel contains both adopted modules and both licenses.

- 156 controller/information/config-read/reconciliation BE passed / 17.05s.
- 105 ownership/library/control/readback BE passed / 1.18s.
- Agent final chart/period tests: 108 passed / 2.96s.
- Final hierarchy/report/refresh/identity UI: 36 passed / 43.87s.
- Broad charts/history/control UI: 47 passed / 89.29s.
- EMS/labels UI after feedback: 11 passed / 25.92s.
- Feedback/EMS/backend advisory selection: 117 passed / 13.74s.
  These selections overlap and are not unique totals.
- First broad full BE run: 2863 passed, one new registry entry lacked
  access_status. This metadata defect is corrected and covered by the final full
  run above. Scoped BE receipts overlap it and must not be summed.
- Initial hierarchy regressions exposed missing-device access in a test harness
  and ambiguous disclosure selectors; production null handling and test locators
  corrected. Initial feedback fixture left Sample.stale at its default True;
  fixed the fixture, preserving the stale-reading gate.

Recovered one READ ONLY controller with the existing data directory. Normal
autofill login succeeded. Real inventory has six records; metadata previously
disappeared after rediscovery. Read one inverter's identity through the existing
scoped UI; model and firmware returned. Stopped only the verified prior listener,
then loaded **one READ ONLY PID75106/session91001** with the same data directory.
HTTP200 and the single port8765 listener were verified. After restart and another
collection, inventory and detail retained that inverter's model with its original
last-read timestamp; changing AC readings and a new collection receipt were
observed separately. This verifies one device's retention, not six complete
identity receipts or a device-source measurement clock. Detail title reads
“Biến tần 1”; serial is separate and diagnostics are closed by default. The EMS
feedback option is visible and remains unchecked; no real-data calculation was
requested. One collection-busy response was not replayed.

Synthetic consumption previews at 390px/light and 1440px/dark were visually
reviewed: reference labels/gradients, central ring spacing and no label overlap.
No customer payload/screenshots added to evidence; all automated traffic uses
isolated fixtures. No physical command, quota/credential change, commit, push or
deployment occurred.

GoodWe remains **not fully accepted**: per-device measurement clock, additional
inverter-scope power mappings, canonical historical backfill, commissioned cloud
command/result/fresh-readback and whole-reference visual acceptance are open.
These are engineering/evidence gaps, not a request to grant the same permissions.
