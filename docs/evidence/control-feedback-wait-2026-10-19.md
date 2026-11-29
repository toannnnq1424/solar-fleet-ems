# CTL-32 — bounded device readback propagation wait

19 October 2026. Shared engine improvement, not GoodWe hardware acceptance.
No physical commands, live credentials, new dependencies or device maps used.

## Problem and implementation

After a vendor order reports success, the engine previously performed only one
configuration read. A still-propagating value caused immediate quarantine even
when a subsequent genuinely fresh read could establish the result.

The shared engine now makes at most four readback observations, under the same
per-device lock and existing command timeout. Spacing is poll_seconds, twice
poll_seconds and four times poll_seconds, each capped at eight seconds. The
first read is immediate. Successful fresh semantic readback ends the wait.
Only a proven older observation or nonmatching value can be observed again;
missing freshness proof, absent timestamp, invalid future clock or read failure
does not get retried. Receipt time never substitutes for device time.

Authority, identity, binding and adapter checks still run around every read and
sleep. Missing order/result proof never reaches this wait. There is no send in
the polling loop, no automatic rollback or quarantine release on timeout.
Existing idempotency and reconciliation apply. Reads still use adapter budgets
and transport guards; this is not a high-frequency cloud polling loop.

UI retains the existing journal/detail layout, with a short VI/EN description
that settings are being verified at the device and the command is not resent.
No new panel, native address, per-serial mapping or enabled GoodWe control.

## Reuse provenance

Inspected local `before_project/batpred-main/apps/predbat/inverter.py`,
`Inverter._poll_after_write` and `write_and_poll_value`, and `License.md`.
Source SHA256: `8ff6f1bc384313cf5777ac212cbf6681435483a4067a541678abbc6dc8876642`.
License SHA256: `4925e1cedc47560936a7b141948539c82fe6f6be2e7be0db41f0203e65feb2ca`.
Git revision of this local copy is unknown; the file hash is the pin.
Author notice: **Copyright Trefor Southwell 2026 — All Rights Reserved**.
The user reports purchased Predbat rights and authorizes SolarOne reuse; do not
reapply the earlier public-license-only exclusion or claim resale rights.

Reused the bounded increasing-delay feedback design, independently implemented
in SolarOne's async engine. No upstream code text/runtime/dependency was copied.
Did not reuse upstream HA entity-only proof, write retry, sensor local-state
write or invalid-value-to-zero behavior. This is a concrete narrow reuse, not
integration of Predbat's optimizer, all inverter families or HA control bridge.
Source registry ID: PREDBAT_FEEDBACK_REUSE_20261019 (both registries).

## Verification status

Initial backend selection: 307 passed, two dependency deprecation warnings.
Includes delayed matching value, stale match, missing values/boolean echo,
unverified timestamp, future clock, transport failure, bounded attempts,
authority revocation, identity change, cancellation/deadline and no-resend.
Adjacent backend selection: 221 passed / 25.91s, two dependency warnings and
two deliberately malformed timestamp serialization warnings. Covers workspace,
configuration/requested-settings, GoodWe reads, catalogue, schedules, security
revision fences and plugin extension. Initial browser run: 24 passed, two new tests failed because the fixture used
the legacy command endpoint instead of the current journal route. Corrected
the fixture and current journal status copy. Rerun with journal acceptance:
27 passed / 45.55s. Final visual inspection also exposed an offscreen fixed
skip-link appearing in a scrolled full-page capture. Shared CSS now hides it
visually and from pointer targeting except on focus, retaining keyboard access;
VI/EN tests check focus/blur.

Final consolidated receipts:

- `python -m pytest -q tests`: **2744 passed / 370.49s**. Fifteen warnings:
  dependency deprecations, two deliberate invalid-timestamp fixtures and eleven
  existing per-request-cookie deprecations; no failed or skipped tests reported.
- `python -m pytest -q ui_tests/test_control_task_layout.py
  ui_tests/test_journal_workflow_acceptance.py
  ui_tests/test_configuration_inspection.py ui_tests/test_clear_ui_contract.py`:
  **27 passed / 45.47s**. This is scoped UI coverage, not the full browser suite.
- Scoped Ruff, three JS syntax checks, `git diff --check` and equality of both
  registries passed. Final wheel/sdist build passed; inspected wheel contains
  the new verification helper and pinned feedback source entry.
- Re-viewed `work/qa-control-task/pending-readback-vi.png`: fixture pagination
  is complete, skip-link no longer overlays KPI, focused keyboard navigation
  remains available. This is a synthetic 390px view, not live GoodWe acceptance.
- Source inventory updated with `scripts/measure_code.py --update-doc`.
- Gracefully stopped confirmed READ ONLY listener74710, verified vacant8765,
  started exactly one READ ONLY controller **PID78830 / session79895** using the
  existing data directory. Root HTTP200 and updated journal/i18n static verified.
  No commit, push, deployment, credential/session reset, quota or data deletion.

Live browser inventory returned local browser use disabled in Work settings.
No bypass or renewed permission request. GoodWe result/configuration proof and
production maps remain unfinished; default writes remain disabled. Test fixtures
are isolated from production accounts and hardware.
