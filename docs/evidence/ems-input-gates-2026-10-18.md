# EMS-23 — observation gates and bounded advisory allocation

18 October 2026. Independent correctness slice from ASSESS-EMS-01; no new
vendor mappings, commissioned profiles or physical commands.

## Confirmed defects and changes

The legacy site optimizer accepted latest SOC without checking quality/unit or
age, then searched history using source_timestamp **or receipt time**. It could
borrow SOC from a different inverter while using the first inverter's battery
capacity. Fleet balancing had the same historical fallback. History curves
also averaged devices together, accepted raw aliases/unknown units, converted
missing values/hours to zero, and ignored the plant timezone.

- Shared `ems_inputs.py` validates canonical observations and selects current
  SOC only from `Controller.latest`'s current authorized binding snapshot. Same
  device, GOOD, percent, finite 0–100, non-stale, measurement and receipt age at
  most 300 seconds, no future clock or conflicting same-source observation.
  There is no history fallback after a disabled/reassigned integration/binding.
- Existing `site.dispatch_device_id` is reused for multi-inverter plants. With
  exactly one inverter it can be selected unambiguously; no first-device guess
  or cross-site selection. SOC, ratings and history use that same device.
- Hourly profiles use same source/binding and validated W observations within
  seven days, grouped in plant timezone. All 24 hours of both PV and load are
  required. Known zero is valid; missing/null/raw ppv/pload cannot fill a gap.
  Conflicting duplicate values reject the profile. This is a bounded observed
  hourly mean, NOT a forecast-accuracy or continuous-coverage certification.
- Invalid/nonpositive/nonfinite/bool ratings rejected, offline/unknown members
  excluded; fleet response reports eligible/excluded counts and source times.
  Allocation is capped by available energy divided by duration, not just rated
  kW and a cosmetically clamped SOC. Power is rounded down; zero allocation does
  not invent a higher SOC when the battery is below its configured floor.
- Shared EMS/schedule UI explains blocked inputs in VI/EN, shows input source
  time, freezes inputs during calculation, clears old output on input changes,
  preserves zero after-wear profit, renders unknown slot power as a dash and
  identifies the six-slot schedule as illustrative, not hardware-ready.

## Verification

- Initial BE: 56 passed, including new source/receipt/quality/unit/identity,
  binding revocation, explicit boundary, rating and duration regressions.
- Expanded affected selection: **169 passed / 15.48s** (EMS, requested read,
  catalogue and command engine). No live account/hardware in automated tests.
- UI: **10 passed / 20.57s**, VI mobile / EN desktop input states plus existing
  settings and reuse screens. First attempts had test-harness errors (nonexistent
  ui.js import, then wrong main locator); corrected to exercise the mounted
  workspace at #content. No product/auth relaxation to make those tests pass.
- Ruff, changed JS syntax, wheel/sdist build and diff whitespace passed.
- Full backend regression: **2441 passed / 366.58s**, 15 warnings (dependency
  deprecations and deliberate invalid-provenance serializer fixtures).
  Synthetic screenshot under ignored work/qa-audit inspected;
  readable at 390px with no horizontal page overflow, not whole-UI acceptance.

## Follow-up — shared equipment labels and baseline presentation

The live EMS page exposed a remaining forecast selector using serial-only names,
discovery order and an invented `Solar` vendor fallback. Balance output had the
same label fallback and followed response-object order.

- Both now consume the existing vendor-neutral `equipmentCatalog`, built from
  the full authorized inventory before scope filtering. Forecast options show
  type/name + serial + plant and vendor only when supplied. Balance rows follow
  that same order; unknown IDs are not exposed as equipment names. Compatibility
  target names also use the catalog. Backend IDs and authority are unchanged.
- Forecast results clear on device change and before requests; pending controls
  are disabled. Canonical PV/load headings and status/method messages are VI/EN,
  with an explicit empty state and safe unknown-code fallback. Unknown vendor
  metric fields are not rendered as labels; zero and missing remain distinct.
- Final consolidated UI selection **19 passed / 35.60s**: equipment labels,
  EMS inputs/observation contract, legacy reuse and configuration inspection.
  Regressions cover reversed allocation order, exact request ID, absent vendor,
  pending/cleared/empty output, unknown method, and 390/1440px VI/EN layouts.
  First pass had two test failures: an English case-insensitive row matcher also
  selected the Inverter header, and a legacy test expected the intentionally
  removed raw status code. Fixed the selectors/expected accessible message;
  no production behavior relaxed to satisfy tests.
- Ruff, both changed JS syntax checks and wheel/sdist build passed. Inventory
  regenerated; no additional backend mutation after the full-suite run.
- Browser tool became disabled in Work settings during final live reload. This
  does not invalidate the earlier read receipts, but **new labels are fixture-
  verified, not yet rechecked in the authenticated live page**. No permission
  workaround, auth change, live calculation or hardware write was attempted.
- Requested independent agent review was unavailable due to usage limit; no
  independent review is claimed.

## Live GoodWe read receipts (separate from EMS fixtures)

17 October: ordinary self-login via existing autofill succeeded. First inverter
returned **6/6** catalogue groups and **2/2** battery-request groups.
18 October: ordinary self-login succeeded again; second inverter returned **7/7**
catalogue groups and **2/2** battery-request groups. Requests used the shared UI
and guarded configured adapter, no cookie extraction, alternate authentication,
CLI or host permission change. No serials/customer payloads/screenshots stored
in this evidence. Both reads include numeric returned parameters; neither supplies
proof of device measurement time. Category labels remain generic where mapping
is unverified. This verifies the bounded read path, not whole GoodWe support.

## Still open

GoodWe typed full parameter mapping, category naming, exact profile applicability,
fresh readback and durable command/result semantics; no physical write trial yet.
EMS tariff currency/effectivity review, calibrated forecast/efficiency/dispatch,
derived rather than illustrative TOU, and cross-source battery topology remain
open. A finite advisory calculation is not operational safety certification.
Existing control gates and 512 MiB history policy were not changed.
