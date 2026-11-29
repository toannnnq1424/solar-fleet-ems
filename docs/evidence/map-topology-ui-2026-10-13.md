# Google Maps, topology and overview layout — 13 October 2026

Working-tree evidence, not a release or full GoodWe acceptance. The user corrected
the earlier OpenStreetMap choice to **Google Maps**, with their browser API key
entered by the administrator. No OSM integration is shipped. No backlog edits,
commit, push or physical command in this batch.

## Recovery and implementation

The requested vendor backlog checkpoint and RSM-00 runbook were read. Its 10 October
status is historical: newer station-history/allocation evidence and current source
take precedence. Branch `fix/real-data-engine-integration`, base `2e6b893`; existing
dirty work preserved. One controller serves the existing data directory on 8765.

- `map_settings.py`: organization-admin GET/POST configuration, authenticated
  browser config, encrypted vault storage, masked administrative response and
  secret-free audit. Missing/invalid key, role/site scope and CSRF are tested.
  Saving config and replacing the vault record are transactional. No schema
  migration is required for the existing key/value and vault tables.
- `map-provider.js`: vendor-neutral selected-plant map interface. Google Maps
  Embed supports street/satellite and recenter; selection comes from the shared
  plant directory. Only coordinates, browser key and display parameters go into
  the embed URL; no energy values, equipment serials or plant name. Missing GPS
  does not trigger address geocoding. An explicitly selected offline provider
  retains Natural Earth. Google errors are not hidden by a fake offline map.
- Admin settings are at `#settings/main/maps`; no default real API key. Key is
  browser-visible by design and must be restricted to the app's HTTP referrers
  and Maps Embed API. Do not use an unrestricted or server-side key. Parent CSP
  permits only the Google Maps embed path for frames; script/connect policies
  remain self-only. Admin guide explains billing, restrictions and data transfer.
- Map directory, filters, GPS counts and selected-plant inspector share one
  responsive layout. Readings available is distinct from online connectivity;
  missing values remain distinct from zero.
- Topology uses grouped equipment cards, search/type filters and a detail
  inspector. Each declared connection has a separate lane ending at device
  borders. The same renderer is reused in saved-record dialogs and energy
  topology; no static arrows, assumed AC, animated power or inferred wiring.
  Read model rejects foreign, removed and self-loop endpoints. Unknown records
  are reported, not rewritten. The device-detail action is wired to its owner.
- Shared shell omits empty tab strips and the duplicate outer tab strip on map
  settings. Overview removes duplicated consumption donuts, retains the existing
  period selector, removes double disclosure padding and gives the power chart
  a full-width row instead of squeezing it above the entire energy summary.
- Live QA exposed a scroll jump on collector updates. Shared `render` now keeps
  the previous shell mounted while asynchronous reads finish, swaps it only for
  the same render epoch and restores the latest scroll coordinates. Hidden tabs,
  opened dialogs/panels and active fields defer the swap. A failed refresh retains
  the previous view with an error toast instead of collapsing its content.

## Verification

Backend command (isolated fixtures):

```sh
work/ui-venv/bin/python -m pytest tests/test_map_settings.py tests/test_topology_read_model.py tests/test_gis_and_topology.py tests/test_vendor_display_metadata.py tests/test_workspaces.py tests/test_device_workspace.py -q
```

Result: **50 passed**, two dependency deprecation warnings. A preceding invocation
used a nonexistent test filename and executed no tests; the command above is the
corrected completed run.

Browser command (synthetic fixture server; outbound requests blocked except the
explicitly intercepted synthetic Google embed):

```sh
work/ui-venv/bin/python -m pytest ui_tests/test_google_map_settings.py ui_tests/test_topology_workspace_polish.py ui_tests/test_map_workspace_polish.py ui_tests/test_system_workspace.py ui_tests/test_reference_style.py ui_tests/test_ui_whole_workspace.py ui_tests/test_overview_actions.py ui_tests/test_energy_distribution.py ui_tests/test_energy_allocation.py -q
```

Result: **40 passed** after correcting the fixture's `View details` locator and
the old assertion that forced the power chart into the right-hand column. After
the live scroll fix, `test_live_scroll_position.py`, `test_live_refresh_recovery.py`,
`test_overview_actions.py` and `test_system_workspace.py` passed **34 tests**.
The new scroll test observes that the page never collapses during replacement,
retains its position after a new DOM is mounted and does not issue commands.
These are overlapping runs, not additive coverage. Ruff, changed-JavaScript
syntax and diff checks passed. The wheel/sdist build passed after the overview
layout change; final packaging also includes the subsequent scroll fix.

Live read-only QA observed the authenticated admin settings and existing GoodWe
equipment/overview. Native readings changed across receipts; this does not replace
the same-clock SEMS+ comparison acceptance. The live plant has no declared wiring,
so its connection view correctly does not invent links. Private screenshots remain
under ignored `work/qa-audit/`, never checked into source.

## Still open

- No real Google API key was entered by the agent. Street/satellite loading with
  the user's configured key and referrer restrictions requires live verification.
  Embed displays one selected plant; multi-marker fleet clustering is not built.
- This is not pixel parity or acceptance of all 26 screens. Exact model artwork,
  broader device MPPT/runtime/history, vendor config/readback and commissioning
  remain open per the newer feature evidence. No physical controls were unlocked.
- Preserve one controller, data/vault and all existing changes on continuation.
  Next: validate the real Google embed after admin setup; continue GoodWe device
  history/MPPT contracts through the existing optional read interfaces, never
  station values substituted for device values.

## Primary documentation

- [Maps Embed parameters](https://developers.google.com/maps/documentation/embed/embedding-map)
- [Create and restrict an Embed API key](https://developers.google.com/maps/documentation/embed/get-api-key)
- [API security guidance](https://developers.google.com/maps/api-security-best-practices)
- [Usage and billing](https://developers.google.com/maps/documentation/embed/usage-and-billing)

Read 13 October 2026. No Google source/assets are copied into the repository.
