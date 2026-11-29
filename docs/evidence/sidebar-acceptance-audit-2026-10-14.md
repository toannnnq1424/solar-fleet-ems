# Sidebar acceptance and privacy audit — 14 October 2026

## Scope and provenance

User explicitly requested all sidebar acceptance gaps, exposed data/technical fields,
visual defects, backlog recording and fixes. Both delegated agents stopped at usage
limits without deliverables; no agent work is counted. Main agent inspected sources,
the authenticated SolarOne UI and isolated simulator pages. No hardware commands,
real account changes, external LLM requests, production seed or secret extraction.

The authoritative per-sidebar matrix and open work are in
[SIDEBAR-AUDIT-14](../vendor-feature-backlog-2026-10-05.md#resume-checkpoint).

## Implemented fixes

- Shared unknown-error rendering never echoes untrusted backend detail, including
  structured validation input and prototype-property names. Known discovery errors
  have actionable human wording. Error codes remain available to internal logic.
- Shared redactor normalizes separators and recognizes API/private/signing keys,
  cookies, sessions and credentials in nested mappings/lists/tuples. Audit reads
  also apply current masking to legacy rows, without rewriting signed history.
- Vendor accounts and admin pages share the same role-filtered settings navigation.
  Report navigation retains report/tariff rather than data-source tabs; map no
  longer mixes plant-management navigation into the map view.
- Chart/flow hover UI no longer displays raw source identifiers; chart legends
  retain MPPT/phase identity without register suffixes. Explicit engineering
  disclosures remain available; authorized serial numbers are not treated as passwords.
- Active tabs scroll within their strip, not the page. Mid-width account header
  no longer fragments text. Mobile device KPI grid and search are compact.
- Expansion buttons no longer cover report headers or control identity actions.
  Journal count stays in the pagination bar instead of being concatenated to title.

## Coverage and limits

- Live read-only: all 15 sidebar entries rendered, no page-level load failure or
  horizontal overflow at the current desktop size. Google provider was selected
  but no key configured. This is not proof that Google tiles work with a real key.
- Fixture sweep: 81 entry/tab visits at each of 1600/390px; repeated shared tabs
  count as visits, not unique workflows. Eleven plant overview subtabs additionally
  retain selected scope. No mutation buttons are exercised by this sweep.
- Screenshots of all sidebar entries generated under ignored `work/qa-audit/`.
  Visual inspection includes all sidebar families across desktop/mobile. This is
  not pixel-diff approval against every mockup/state or a full accessibility audit.
- Security tests use synthetic canaries, encrypted vault checks, role/site denial,
  session/CSRF controls, audit integrity and no-secret rendering. They do not prove
  absence of every leak. Free-text vendor payloads and legacy native serializer
  paths need separate coverage; no real secret was sought or printed.
- Physical controls, OTA, vendor alarm lifecycle, long-range backfill, instant
  GoodWe source-clock semantics and real map-provider acceptance remain open.
  Two-factor login remains visibly unimplemented. No capability gate was bypassed.

## Verification receipts

Initial 41-case audit passed. An intermediate expanded run failed on a missing
local redactor import and stale chart label expectations; both were repaired.
Subsequent backend run: 102 passed; subsequent UI run: 35 passed. These overlapping
historical results are not summed. Final verification:

| Check | Result | Scope / receipt |
|---|---|---|
| Backend | 103 passed, 13 dependency deprecation warnings, 29.44s | Shared privacy/security/settings regression; `solar-sidebar-be-verified.log` |
| Browser regression | 41 passed, 88.98s | Sidebar audit, system workspace, vendor chart, energy flow states, clear UI contract, panel expansion; `solar-sidebar-final-ui.log` |
| Final affected browser rerun | 15 passed, 48.43s | Sidebar audit and panel expansion after report/journal polish; overlaps the 41, not additive; `solar-sidebar-layout-verified.log` |
| Static checks | Passed | Ruff across src/tests/ui_tests, all 74 JavaScript syntax checks, `git diff --check` |
| Packaging | Passed | Wheel and sdist, `solar-sidebar-build-final.log` |

Final fixture screenshots were inspected for report expansion, journal heading and
pagination, control action spacing, and the mobile device KPI/search layout.
Authenticated live recheck confirmed seven settings tabs, two report tabs, 32×32px
report expansion icons, and separate journal heading/count. Runtime was restored
as one read-only controller (PID 37779, port 8765 at verification time); recheck the
listener on continuation rather than trusting this PID. No real mutation was used.

Commands use `work/ui-venv/bin/python -m pytest`, fixture-only browser processes,
blocked external browser/vendor requests, and zero fixture command assertions.
Artifacts: `/tmp/solar-sidebar-be-verified.log`,
`/tmp/solar-sidebar-final-ui.log`, `/tmp/solar-sidebar-layout-verified.log`;
route receipts: `work/qa-audit/sidebar-audit-{1600,390}.json`.
