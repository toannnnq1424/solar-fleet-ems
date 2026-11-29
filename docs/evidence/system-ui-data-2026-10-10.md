# System UI and local data history — 10 October 2026

Working-tree evidence, not release acceptance. This report contains no customer
identifiers, payloads, credentials or screenshots. The user explicitly requested
no vendor-backlog edits for this continuation; that file is not updated here.

## Implemented and inspected

- Shared UI: card, table, tab, badge and responsive primitives in `static/app.css`;
  all 15 sidebar owners retain the single shared shell. This is not a claim that
  every secondary workflow has been completed or visually accepted.
- Overview and Reports share six independent energy totals: generation,
  consumption, charge, discharge, grid purchase and grid export. Zero and missing
  remain distinct. Source details are collapsed rather than repeated as prose.
  Independent totals are not misrepresented as a measured energy allocation.
- Received daily history supports bars, calendar heatmap and a data table, with
  inspection and panel expansion. No invented samples, future-day zeros or
  unrequested vendor backfill. Only received calendar windows are available.
- Three existing flow layouts remain; perspective is projected SVG equipment,
  not a photorealistic 3D scene. Dark flow styling and compact source details do
  not establish pixel parity with SEMS+. Freshness and direction gates remain.
- Quick actions default to an inverter where one exists; device shortcuts carry
  the same selected-device state as the Control screen. No live write sent.
- GoodWe station statistics request the seven maintained energy items, including
  charge/discharge/self-use. Optional malformed statistics no longer invalidate
  an otherwise usable flow response; authentication/quota failures are retained.
  An incomplete/date-only vendor clock is not promoted to a verified timestamp.
- Data & connections now exposes History & analytics. It shows internal receipt
  counts, bounded read-only queries, device/window/channel filters, source versus
  receipt time, quality and observed-change type. Local-agent load failure has an
  explicit retry state instead of masquerading as an empty inventory.

## Local archive and analytical boundary

The existing controller transaction persists content-addressed, site-isolated
payloads, receipt envelopes and immutable observation revisions before updating
the latest-value projection. A later receipt is distinct from an exact replay.
Corrections preserve prior observation IDs. Historical imports are chunked into
at most 2,000 observations per receipt within their original atomic transaction.

Current default guards: 256 MiB logical archive budget, 100,000 receipts,
1,000,000 rows, 2 MiB per receipt, 1 GiB database/WAL guard and 64 MiB minimum
free disk. Capacity backpressure aborts the ingest transaction and surfaces an
integration error; it does **not** silently purge history. Operators must monitor
capacity. There is no automatic archive compaction, cold export, retention job,
lakehouse or legacy-history recovery in this implementation. These are material
remaining Data Engineering requirements, not completed by adding these tables.

Semantic queries use a separate SQLite read-only connection, table/function
authorizer, current site/device/integration scope, parameterized filters, a
31-day maximum window, 200 returned rows, 5,000 scanned rows and CPU/concurrency
budgets. Receipt counts are not complete measurement coverage; an observation
revision is not proof of the physical transition time or a configuration write.

The internal assistant recognizes fixed question groups only. The LLM provider
is unconfigured and disabled: no external inference, free-form Text-to-SQL,
forecasting or automatic hardware actions. Do not describe this as completed
Applied AI or a production warehouse.

## Verification

Consolidated isolated suite, before the final channel-filter/presentation repair:

- `python -m pytest -q tests`: **1,993 passed**, 13 warnings, 317.40 s.
- `python -m pytest -q ui_tests`: **127 passed**, 235.42 s.
- The UI suite includes all 15 sidebar destinations at desktop/mobile widths,
  a single shell, load-error handling and no command side effects. Fixture-only
  browser sessions never use the authenticated account or real devices.
- The earlier large-history batch failure and obsolete report-wrapper assertion
  were fixed; the consolidated rerun above includes both repairs.
- The package wheel and sdist built successfully. See the final verification
  addendum below for checks after the channel-filter/presentation repair.

Manual read-only QA used the existing local authenticated session. After a
consistent database backup and a single-controller restart with writes disabled,
the real GoodWe station returned all six displayed energy totals, including
charge/discharge. The history page showed newly collected native observations
and distinguished their missing source clock from their recent receipt time.
The quick-action selector selected an inverter rather than a virtual meter.
Customer screenshots remain local/ignored and are not publication artifacts.

## Remaining acceptance gaps

1. Superseded in part by [11 October station-history evidence](goodwe-station-history-2026-10-11.md):
   explicit station timezone and current-day power/SOC history now support scoped
   monitoring and fresh directional flow. Device-native clock/canonical measurement
   acceptance remains unresolved. Receipt refresh is not sensor realtime.
2. Phase/MPPT curves, prior-day power backfill, verified source-to-destination
   Sankey allocation, calendar backfill and full SEMS+ parity remain incomplete.
3. Each sidebar's detailed forms, error/empty states and field-level workflows
   still require visual/functional acceptance; navigation tests are not that proof.
4. No commissioned GoodWe write/readback acceptance; physical controls stay
   locked. No generic unlock, device setting change, deployment or push occurred.
5. Archive capacity management, long-term analytical marts and real optional LLM
   integration are unfinished. No project-completion percentage is inferred from
   passing tests, code volume, or successful account linking.

## Final verification addendum

The final repair accepts exact native channel identifiers (including `:`) through
parameterized semantic filters, retains canonical-only power-query constraints,
uses vendor serial/name rather than internal IDs in the result table, and exposes
quality/change type. Data tabs wrap so the selected analytics tab is not hidden
offscreen; tables have a bounded scroll area with sticky headings.

- Affected suite: `pytest -q tests/test_observation_archive.py ui_tests/test_system_workspace.py`
  **15 passed**, 2 dependency deprecation warnings, 7.04 s; includes the two new
  native-filter and UI-column regression tests. The earlier full suite numbers
  are not silently increased to claim another full run.
- `ruff check src tests ui_tests`, syntax checks for all **66** static JS files,
  `python -m build`, and `git diff --check` passed after that repair.
- Live read-only native MPPT filter returned repeated historical revisions, with
  source time still unknown rather than relabelled as receipt time. Expanded
  results were visually inspected and a screenshot kept under ignored `work/`.
- Inventory regenerated with `scripts/measure_code.py --update-doc`; counts are
  implementation inventory only, not completion percentages.

## Public evidence for added energy fields

Existing maintainer source `TimSoethout/goodwe-sems-home-assistant`, pinned commit
`72c06c72caf0600272ca2ac17db6474af60d59ae`,
`custom_components/sems/sems_api.py` and the sanitized example
`api_examples/station_statistics_richaaldo_eu_schema.json`, inspected 10 October
2026. Covered by existing source record `GOODWE_SEMSPLUS_STATION_001` and MIT
notice. Community read evidence does not establish a commissioned write profile
or complete regional/firmware applicability.
