# Shared in-app expansion and diagram sizing — 15 October 2026

GW-UI-05 addresses the reproduced GW-A14-08 native-fullscreen exit and visible
diagram label overflow. Scope is the shared presentation layer, not new vendor
support, a source-time contract, or hardware commissioning.

## Implementation

- Shared expand now uses the existing in-app modal layer directly. It never calls
  requestFullscreen, so a browser revoking native fullscreen no longer collapses
  the application's card. Existing native-exit handling remains defensive only.
- Keeps the same card/flow mounted, local snapshot refresh, scope selection,
  keyboard focus containment, Esc, inert background restoration and removal
  cleanup. No polling rate increase or new request to a vendor was introduced.
- Expanded cards explicitly fill the viewport, overriding the dashboard grid's
  start alignment. The close button lives in the sticky title and remains
  reachable while scrolling. Heading accessible names remain unchanged.
- Diagram contents size against the actual stage rather than the window/card.
  Small expanded diagrams no longer overflow labels/SOC. Compass nodes retain
  a square aspect ratio, avoiding oval circles; the expanded stage has more space.
- No energy values, signs, paths, source metadata, receipt gates or control
  capability changed. Uses shared app.css and panel-expand.js for all vendors.

## Verification

- First broad UI run: 49 passed, 1 failed (81.42s). Moving the close button into
  the sticky title changed the accessible heading name. Fixed by explicitly
  labeling the heading; did not weaken the existing exact-heading test.
- Corrected expansion/legacy/sidebar/hierarchy/history-toolbar selection:
  28 passed in 73.98s.
- Final after stage/circle sizing: panel_expansion, energy_flow_states,
  flow_scopes, legacy_reuse_screens: 16 passed in 41.31s. Do not add overlapping
  selections as unique counts. Intermediate stage run 13 passed before final sizing.
- Backend flow snapshot checks: 3 passed in 0.01s; no backend code changed.
- Ruff src/tests/ui_tests, 74 JavaScript syntax checks, wheel/sdist build and
  whitespace diff passed; source inventory regenerated.
- New tests assert no native fullscreen request, persistence through fullscreen
  events, unchanged mounted node, full viewport geometry, close hit-target after
  scrolling, native-independent viewport resize, no label overflow, circular
  compass nodes, Esc cleanup. Existing tests cover nested device dialog/journal,
  expired/revoked readings, read refresh, keyboard trapping and removal cleanup.
- Synthetic desktop/mobile images under work/qa-in-app-expansion inspected; no
  customer screenshots or raw observations were saved in the repository.

## Actual local UI

Authorized existing session used, one READ ONLY listener. Expanded flow stayed
open through observed receipt refreshes with expansionVersion=1; deliberate
collapse worked. Final layer height matched the 757px viewport; labels/SOC fit
inside circular nodes. This verifies the replacement UI path, not the precise
internal cause of the earlier browser-native exit or every browser/device.

## Remaining

GW-A14-08's native dependency is removed with scoped fixture/live evidence; wider
browser soak remains. Whole GoodWe acceptance stays open for source-clock,
inverter field contracts, chart grouping/tariffs, backfill and hardware gates.
Do not convert this UI result into realtime or hardware certification.
