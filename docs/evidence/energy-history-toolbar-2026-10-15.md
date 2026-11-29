# Energy history toolbar — 15 October 2026

User-prioritized scope: the two supplied screenshots of selected labels disappearing
and the misaligned period controls. This is a UI repair, not GoodWe acceptance.

## Changes

- Removed conflicting history selected-button colors. The shared segmented control
  now sets foreground and background together. A theme token keeps selected text
  readable in dark mode; selected-label contrast is tested at >=4.5:1.
- History controls use a dedicated grid: interval, previous, period, next.
  Arrows align with the inputs, not their labels; inputs/arrows are 40px high.
- Narrow cards place interval above the date navigator. Three view buttons occupy
  equal columns with 44px touch height; no clipping at 390px.
- Metric selector appears only in Heatmap, where it actually filters the values.
  Bar/table series, totals, coverage and missing/zero semantics are unchanged.
- History labels/fields consume shared surface/ink/muted tokens in both themes.
  No per-route stylesheet, inline production styles or vendor-specific UI fork.

## Verification

- 32 UI passed in 46.53s: energy_history_toolbar, energy_calendar,
  energy_views_extended, vendor_energy_refresh, reference_style, monitoring_hierarchy.
- After final mobile specificity and dark field/label repair, complete toolbar
  suite rerun: 4 passed in 8.21s. Selections overlap; do not add them.
- New tests cover VI/EN, light/dark, 1280/680/390px, all three selected views,
  contrast, equal mobile tabs, period preservation across view changes,
  disabled boundary arrows, aligned input geometry and horizontal overflow.
- Ruff src/tests/ui_tests, all 74 JS syntax, wheel/sdist build and diff whitespace
  passed. Inventory regenerated. No backend behavior changed in this repair.
- Synthetic screenshots inspected under work/qa-energy-history-toolbar; images
  use fixtures only. Light desktop/mobile and dark desktop inspected after fixes.
- Actual authorized local UI checked: week 28 September–4 October, bar/table
  selected labels visible, arrows aligned, existing 4/7 day coverage unchanged;
  Heatmap shows month/metric, returning to bars restores period controls.

## Adjacent work retained, not conflated

GW-UI-03 balanced the four flow choices into 2x2/4 columns and removed the duplicate
Fullscreen text button in favor of the shared expand icon. 16 UI and 3 BE flow tests
passed; final language/layout rerun 2 passed. No arrow semantics changed.

GW-A14-08 remains OPEN: during actual QA native fullscreen exited without an agent
collapse action, while the card still had expansionVersion=2. panel-expand.js was
not changed by UI-03/04. Do not claim this or whole GoodWe is fixed. Source-clock,
device mappings, synchronized chart grouping and wider visual acceptance remain
as recorded in the acceptance audit. No physical commands, deployment or push.
