# Incident and maintenance workflow acceptance — 14 October 2026

Scope: SESSION-2026-10-14-SIDEBAR-07, SA14-09/10 and SA14-14…17.
All mutation tests use isolated synthetic stores, identities and equipment. No
customer incident, maintenance plan or firmware request was created or modified.

## Confirmed fixes

- Incident list and CSV share site authorization, search, severity/status, vendor,
  assignee/unassigned, source and breached-SLA filters and ordering. CSV uses the
  shared masking and spreadsheet formula guard. Unknown vendor stays unknown;
  a scoped device identity can supply vendor, never an invented Deye fallback.
- Incident details/history/response notes and linked records, generic operations
  and record responses, work execution/time/history, plan/calendar and firmware
  responses mask recognized secret syntax. Stored source text, checklist review
  digests and execution inputs are not replaced by display copies. Generic
  workbench masking in this batch is limited to maintenance and firmware records.
- Work-order CSV now shares the exact list scope/filters; explicit unauthorized
  site requests are denied. Both list views invalidate stale detail requests and
  clear old actions when reloading. Failures have retry guidance.
- Preventive plan creation refreshes the mounted workspace. Enable/pause uses a
  revision-checked, site-scoped operator endpoint that changes only enabled state
  and audit metadata, not masked instructions. KPIs refresh with the list.
- Rebuilding equipment options explicitly resets to whole-plant/no selection;
  moving options from a temporary select previously selected a device implicitly.
- Firmware staging fixes the duplicated `/api/api` URL and refreshes the mounted
  view. Labels distinguish saved requests from firmware delivery; no claim of
  signature validation, immutable audit or automatic device upgrade is made.
- Mobile maintenance tables retain readable title widths in their own horizontal
  scroller. Shared stylesheet and shell remain the only UI system.

## Verification receipts

- Scoped backend: **86 passed**, 2 dependency deprecation warnings, 38.54s;
  `/tmp/solar-sa14-07-be-verified.log`.
- Final combined browser run: **21 passed**, 49.71s;
  `/tmp/solar-sa14-07-ui-verified.log`. Includes the five new workflow cases,
  existing incident/independent-maintenance-review workflows and sidebar regression.
  Separate new-workflow run: 5 passed, 9.29s; do not add overlapping counts.
- Initial new privacy assertion expected HTTP 403/detail but the existing incident
  service denies with SafetyError 409/error; corrected to assert denial and the
  site-access error, without changing authorization. Initial race test tried a
  second submission while the shared form intentionally locked controls; replaced
  with a genuinely concurrent detail response arriving after filtering.
- Ruff passed; all static JS syntax checks, diff check and wheel/sdist build ran.
  Build receipt: `/tmp/solar-sa14-07-build-final.log`.
- Inspected synthetic screenshots at 1600/390px under ignored `work/qa-audit/`:
  `maintenance-plan-{1600,390}.png`, `maintenance-firmware-request.png`.
  Visual QA found stale enabled KPI and crushed mobile title; both corrected and
  the new browser assertions verify whole-plant selection and enabled count.
- Restarted the single local server with writes disabled and the existing data
  directory; verified HTTP 200 and one listener on 8765. Browser reload showed an
  expired session with blank login fields, so no authenticated live acceptance is
  claimed for this batch. Did not search for passwords or seed customer records.

## Boundaries and remaining acceptance

This is not whole-sidebar or whole-GoodWe acceptance. Syntax masking cannot detect
all arbitrary unlabelled/encoded secrets. Incident policies/playbooks and other
management edit/serializer families remain to audit. Physical upgrade delivery,
signature checking and commissioned hardware readback are not implemented or
authorized by a saved firmware request. Notifications, all-role edge cases,
long-range data and full pixel-reference parity remain open. No commit, push,
production seed, external LLM transfer or device command was performed.
