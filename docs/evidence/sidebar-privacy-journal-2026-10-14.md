# Sidebar privacy and journal workflow — 14 October 2026

## Implemented scope

Continuation of SA14-09/10, not whole-product or whole-GoodWe acceptance.
All tests use synthetic fixtures and block vendor/hardware network requests.

- Shared redaction now handles recognizable credential assignments in free text,
  Bearer/Basic headers, Cookie/Set-Cookie header lines, PEM private keys, credential
  URL query parameters (including encoded names), URL userinfo, nested JSON strings,
  and native `{key/name/parameter/field, value}` records. Ordinary measurement
  values, native precision, serials and public links are preserved.
- Read boundaries re-mask legacy native snapshots and discovery metadata; fleet,
  device configuration, command list/detail, audit diagnostics and shared CSV paths
  protect display copies. Configuration is serialized before masking, including
  typed Configuration objects. Stored snapshots, original command plans/readback,
  vault inputs and audit hash chains are not rewritten.
- Journal list and export share server-side scope and filters: site, device,
  status, operator, source, command type and search. Browser CSV includes the active
  site/device/status/search. Site-denial and formula-injection protection remain.
- Only VERIFIED is shown as verified/successful. Legacy COMPLETED is explicitly
  unverified; ACCEPTED is awaiting readback; TIMEOUT retains unknown outcome.
  The successful-status filter now selects VERIFIED, not COMPLETED.
- Command labels are bilingual. Raw intent/event/error fields are inside a closed,
  explicitly technical disclosure, not the drawer title or timeline. Out-of-order
  list/detail requests cannot replace the current selection; failed filter loads
  clear old details. No physical command is issued by these views.
- Populated drawer QA found fused title/device/time and dark fallback background.
  Fixed with shared CSS tokens, separated metadata, readable table columns with
  local horizontal scroll and two-column mobile KPIs. No per-route stylesheet.

## Verification

- Initial scoped backend: 94 passed (13 dependency deprecation warnings).
- Full backend before final typed-configuration boundary patch: 2,235 passed,
  13 warnings, 322.27 seconds (`/tmp/solar-sa14-09-full-be.log`).
- Initial scoped browser: 25 passed. Added stale-response test initially failed
  on an ambiguous test locator; corrected. Post-layout run: 16 passed in 50s,
  including sidebar/expansion tests; final journal-only run passed. Results overlap,
  so they must not be added together.
- Added configuration fixture initially lacked its `close` method and errored at
  teardown despite assertions passing; repaired. Affected tests were rerun.
- Final typed-configuration/authority test receipt: 86 passed, 2 dependency
  deprecation warnings, 7.02s (`/tmp/solar-sa14-09-typed-final.log`).
- Ruff, all 74 JavaScript syntax checks, diff checks and wheel/sdist packaging
  passed; final Ruff and wheel/sdist packaging rerun also passed after the
  typed-configuration patch (`/tmp/solar-sa14-09-build-final.log`).
- Screenshots inspected at 1600/390px: ignored files
  `work/qa-audit/journal-workflow-{1600,390}.png` and
  `work/qa-audit/journal-detail-{1600,390}.png`. These contain only simulator data.
- Signed-in real SolarOne journal reloaded successfully and exposed the corrected
  Vietnamese filters. It contains no real command history, so populated lifecycle
  and export workflows were verified with fixtures, not fabricated real commands.
- After the final typed-configuration patch, restarted the single local server
  with `SOLAR_WRITES_ENABLED=false`; verified one listener on port 8765 and HTTP
  200 for the application shell. This readiness check is not device-write QA.

## Limits / next work

This is syntax-based masking, not a guarantee of finding arbitrary unlabelled or
encoded secrets. Retained data was not searched for credentials. No actual leak
incident is asserted. Remaining serializer/export families, notification delivery,
all-role form journeys, whole UI pixel matching and physical readback acceptance
remain separate. Next: incident/maintenance form and export workflow, shared scope,
native note serialization and populated responsive states. Keep LLM data internal.
