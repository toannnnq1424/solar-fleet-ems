# Admin map-provider choice — 14 October 2026

User now explicitly requests both Google Maps and OpenStreetMap, selected by the
administrator. This supersedes the Google-only direction in the 13 October map
evidence. Existing configuration is not switched automatically. Vendor backlog is
not edited, per the user's instruction. Prior dirty work is preserved.

## Implementation

- Existing admin GET/POST and authenticated map configuration support `osm` in
  addition to `google`. The prior offline value remains backward compatible; only
  installations already using it see that legacy choice in settings.
- Google requires its stored/new browser key. OSM requires none. Switching away
  preserves the encrypted key; OSM browser configuration never includes that key.
  Non-Google updates cannot replace the key. Existing RBAC/CSRF/auditing remain.
- The shared provider interface renders the selected plant using the OSM embed,
  pan/zoom/marker/recenter and visible attribution. Google retains street/satellite.
  No satellite claim for OSM, no automatic fallback or address geocoding, and no
  fleet marker-clustering claim. Missing GPS prevents any embed request.
- Only selected coordinates and map display parameters enter the OSM URL. No
  serial, plant name, energy readings or Google key. Admin help discloses coordinate,
  IP and origin transfer. CSP adds the specific OSM embed path; parent script and
  connection restrictions stay self-only. No tile proxy, bulk download or prefetch.

## Sources

Reviewed the official [OSM export/share guide](https://wiki.openstreetmap.org/wiki/Export)
and [attribution/licensing](https://www.openstreetmap.org/copyright) on 14 October
2026. Use the supported iframe embed; retain attribution. No upstream code or map
tiles bundled. External service availability is not guaranteed by SolarOne.

## Verification

Final scoped backend run: **73 passed**, two dependency deprecation warnings.
Final scoped browser run: **22 passed** (map configuration/layout, device charts,
panel expansion). The initial browser run found an inconsistent fixture: browser
config mocked Google while admin config still returned legacy offline. The test
now mocks the matching admin state. No production behavior was weakened.

Ruff over src/tests/ui_tests, all static JavaScript syntax checks and diff whitespace
checks passed. Wheel and sdist build passed. Source inventory regenerated; its
counts are not completion percentages. Tests use isolated synthetic keys,
coordinates and intercepted embeds, never real customer credentials.

Live authenticated admin page was checked on 14 October: both options present;
OSM hides the key/Google guide and displays privacy/attribution guidance. Google
shows its existing key entry. Screenshot kept privately under ignored qa-audit.
No provider preference or real key was saved during QA. Real external OSM tile
delivery and Google restricted-key acceptance are not established by intercepted
browser tests; neither is presented as a guaranteed external service.

One read-only controller serves the existing data directory on port 8765. Continue
by checking listener/browser state before starting another process. GoodWe device
chart evidence remains in the 13 October document; no complete-vendor acceptance
or physical-write permission follows from this map change.
