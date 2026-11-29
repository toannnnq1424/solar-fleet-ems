# Global UI contract

User requirement, 19 September 2026: every route shares one visual system and the same sidebar. The latest vendor-account mockup (original #21) is the layout reference for that page. This supersedes earlier freedom concerning its layout.

SolarOne uses white surfaces, near-black text and charcoal controls in Light. Dark uses black and graphite surfaces with red for selected navigation and primary actions. Both distinguish warnings, faults and operating status with semantic colors and labels. The shared shell shows the active plant near the
title. Search opens with `/` and uses grouped route and entity results. Cards
prioritize scope, readings and the next action. Keep secondary forms and
filters close to the lists they change. At narrow widths, reorganize logical
groups and preserve the source and action labels. Confirm English and
Vietnamese labels separately.

The page canvas, chrome, navigation rail, reading cards, monitoring surface
and overlays each use their shared surface token. Keep the plant heading and
its tabs on one chrome surface and the flow canvas flush with its monitoring
surface. Use a narrow inset highlight and a shallow shadow on the main cards,
with a wider highlight and separate shadow for floating panels. Keep controls
and nested groups flat. In Dark, use red on selected navigation and the
selected flow icon. Filled actions with labels use the contrast-safe action
fill. Utility links and icons use neutral ink. Faults and destructive actions
use semantic danger ink. Color the inner rim of a flow node when the same
data state allows its direction to animate. An idle node uses a neutral rim
and an unavailable node has a quiet border.

The UI uses one bundled Plus Jakarta Sans family for text, forms, tables and charts. Calendar and number formatting follow the user’s region. Form borders use equal contrast on every side and keyboard focus uses the shared outline. Status and notification colors follow the meaning of each state.

## Ownership

- `static/app.css` is the single stylesheet for the application and exported HTML reports. No route-specific CSS files, CSS injected by routes, or separate sidebar implementations.
- `:root` owns colors, typography, spacing, radii, shadows, sidebar width and semantic states. New components consume these tokens instead of defining competing palettes.
- `workspace.js` renders the shared shell, navigation, topbar, page heading, dialogs, notifications and scope selector once for every route. Route modules provide content only.
- Shared primitives include button, field, table, badge, card, notice, tabs, dialog, empty/loading/error states. Shared compositions include list + detail panel, two-column content and three-card summary rows. A route may compose these; it must not restyle their meaning.
- Shared dialog close events may arrive after a form has opened a replacement
  receipt. An old close event must not clear a currently open dialog; a real
  close still clears sensitive content. Command input/preview captions share
  the schema caption helper. A plan's readback key may differ from input keys:
  do not infer its unit or meaning from a similar name or from the single input.
- VI/EN share structure and spacing. Text wraps naturally; controls do not rely on fixed Vietnamese label widths.
- Rollout review uses one card per target with secondary serial and a full-width
  before/after table. Reasons remain in a disclosure; a narrow table column must
  not squeeze a diagnostic sentence into a vertical strip on mobile. Live
  connection states use localized labels instead of internal enum names.
- Source-of-truth navigation keeps duplicated mockup functions in one place. Shortcuts route to the same workflow and authorization, rather than duplicating screens and command execution.

## Consistency and responsiveness

The shared sidebar groups 15 destinations under Monitoring, Operations and Administration. The brand and collapse button share one header. The collapsed rail uses separators. Workspace headings sit on the canvas with their actions and the selected tab stays identifiable through fill and weight. **Account → Appearance** changes the palette without remounting the current screen. The same control is available on sign-in. Light is the initial appearance and the browser remembers an explicit selection. Both palettes use the same shared surfaces and layout.

Generic data tables have scoped column headers and a keyboard focus target while they overflow. Named matrix and wide-table viewports retain their own scrolling behavior. The alert search, common filters and advanced filters share a panel. Applied plant and vendor filters remain visible when the advanced section closes. Maintenance disclosures reserve space for one-line action labels.

Use `workspace-list` for a directory surface with a header, controls, results
and count. `directory-filter-panel` separates controls from results with a
single line. `workspace-segments` shows related choices on one track and uses
`aria-pressed` for the active filter. Keep the plant equipment type choices
derived from the authorized inventory. On the plant Overview, reuse the same
column ratio for monitoring and analysis. If the current power view has no
eligible samples, give the energy view the full row.

Page tabs align at the start and wrap within the content. Dense plant, alarm,
access and account lists switch to labeled records based on the available
content width. Numeric plant columns align the heading and values at the end
and use tabular figures. In plant reports, the date matrix displays a fitted
window while exports preserve the complete selected period. Device-history
plots measure their own container for the axis labels and preserve keyboard
inspection on resize. Test both a narrow viewport and a normal viewport with
an expanded sidebar. Page overflow checks alone miss clipped cells and plots.

The fleet overview starts with a sortable plant list, followed by activity and fleet counts. The list scrolls horizontally. The plant and actions columns stay visible where space allows. Use one small outline icon per state or action, with a semantic color on the state only. Setup steps open by default on a fresh installation. Display language chooses labels. Browser locale chooses number and date presentation. Vendor-calendar boundaries, timestamps and raw exported numbers retain their source formats.

The equipment directory defaults to cards in a narrow viewport and to a table in a wide viewport, keeping a user's explicit choice. Each fleet-wide entry shows the plant. Vendor alarm queries use one surface with local search and acknowledgement filtering next to the results. A failed page read exposes a retry for that page and a revoked scope clears the result. Report coverage lives beside the results. Control readiness keeps a compact headline with the independent integration, commissioning, scope and server states in a disclosure.

Plant Overview and Data use the same history tab strip with a full-width active
panel and keyboard navigation. Keep the selected chart group and date with the
current plant and device. Present the graph before energy totals in this block.
Group unavailable metrics in a short line and retain their blank cells in the
table. Draw axes to the plot's measured width and keep the legend swatches
consistent with the plotted series.

The inverter report opened from plant history keeps the current inverter,
source day and measurement group. Let the user request the data from the
report. Comparison offers the periods supported by the selected catalogues
and fits the month or day columns to the table width. Exports include the
full visible reporting period, independent of the table's paging.

Station comparison keeps the selected period visible when a report fails to
load. Place retry beside the affected plant in the coverage panel and preserve
the results already received for other plants.

Do not reproduce example account emails, plant counts, successful diagnostics, token expiry, certificates or savings as production data. Empty and unavailable states keep the reference layout while telling the truth about configured data and available features.

Printed reports reuse `app.css` with `.report-document` content and the global `@media print` rules. Print is an output mode of the shared design system, not a separately branded route.

## Shared energy flow

Site overview and device monitoring both use [energy-flow.js](../src/solar_fleet/static/energy-flow.js). SVG geometry is defined in code and presentation stays in global app.css. Fresh vendor directions can be displayed with the matching vendor readings. The plant diagram shows signed readings at the plant boundary, and the inverter diagram follows the selected device. Stale/unknown readings stop motion. Table view, pause, expand and reduced-motion preference use the same component. Allocated watts and electrical wiring require their own evidence.

Plant workspaces prioritize Overview, Data, Equipment and Alarms in the tab row. More groups scoped operations and records. The fleet cards show plant name and vendor before readings. Hourly weather details sit behind a disclosure.

## Workspace format — 26 October reference

The latest comparison reference establishes shared structure across all15sidebar
owners: a single page title and short task description, one clear primary action,
white cards over a neutral canvas, quieter inset groups and readable table headers.
Active tabs use the current appearance’s accent underline. Local mode pickers use compact selected surfaces.
`--surface-quiet` and `--surface-strong` distinguish secondary groups in either
existing theme. The theme itself is not forced by a vendor screenshot.

Every native `details > summary` has a consistently positioned right chevron,
hover/focus/open state and keyboard semantics. It does not use a browser-default
triangle, render technical reasons as a narrow column, or replace native details
state with a second custom toggle. Important statuses remain visible; detailed
source/calculation/retention explanations stay available in disclosures.

Numbered task headings, target-type illustrations, selected-item baskets and
explicit empty-result guidance serve multi-step workflows. A table/filter owner
keeps its appropriate structure; applying this format is not copying three
columns into every page. Device identifiers must not wrap into one-character
columns, and weekly grid cells must not inherit generic table padding.

Inventory cards keep a separate single-line serial row with the complete value
available in its title/detail; a long serial must not squeeze power into a thin
column. The reading area prioritizes power and battery SOC. Missing temperature
or unassessed health need not occupy permanent card cells; their existing detail
workflows remain available. Generated battery names may use only qualified
reported parent/port links, never serial parsing or equal readings. Small branch
powers retain additional decimals consistently across list and detail views.
On narrow screens, the two shared page actions use equal-width cells so long
VI/EN labels wrap naturally without crowding their neighbour.

Read-only monitor fallback updates use the in-place path while a period/filter,
battery link or expanded panel is active; preserve focus and selections. Do not
describe every expanded card as a frozen snapshot. Its shared helper gives only
the Escape/Collapse instruction; individual live/snapshot owners retain their
actual behavior. Related-battery summaries reserve right chevron space while
keeping the title, icon and count in one flexible header. Maintenance labels and
sorting use the same authorized equipment catalogue as inventory/control.

Both online map providers use the shared embedded-map waiting status. A slow
frame offers an explicit retry; do not automatically reload or infer tile/key
success from iframe load. Keep provider-specific help and preserve the selected
plant/camera on local reading updates. Native recapture is separate from isolated
map/load/keyboard regression checks.

Journal primary tabs use short task labels; keep cryptographic linkage and
record hashes in the existing verification disclosure. Valid, inconsistent and
unknown linkage must remain distinguishable; valid links do not establish device
outcomes or tamper immunity. An empty scoped command list uses the full content
width instead of a vacant inspector, with a separate filtered-empty message.
Unmapped internal event codes stay in redacted details; use a generic activity
label on the primary table. Existing command ambiguity/readback states remain.

Journal trial summaries distinguish synchronous protocol confirmation and
correlated cloud confirmation. Either delivery proof still needs an independent
acquired readback; restored status additionally requires explicit restoration and
its own readback. Keep the compact three-fact presentation and evidence download;
never render a cloud acknowledgement alone as a restored or physically accepted
trial. Detailed contract distinctions stay in the existing disclosure/export.

## Change process

Implement reusable styles in `app.css`; reuse an existing primitive before introducing another. New pages must not add `<style>`, stylesheet links or `element.style` declarations. Geometry of plots may use SVG attributes; styling still belongs to the global system. Final QA checks multiple routes and viewport widths in one consolidated pass.


## Control groups and local plant sharing — 27 October

Main Control and device Remote Control reuse the same group grid and native side
panel. All declared functions remain discoverable; there is no arbitrary four-card
limit or global intent dropdown. Choosing a group/function never sends a command.
The panel releases expanded-card keyboard capture, restores focus on close, and
closes when its originating equipment/scope disappears. Existing schema input,
preview/confirmation, read-only and exact acceptance gates remain shared.

The selected equipment occupies a compact side column at wide widths and stacks
above the function grid on narrow screens. Full serial/model/versions remain in
labelled identity details. Mode flags come from explicit reads, expire to unknown,
and are not styled as writable switches when the contract is read-only.

Plant portfolio uses one directory/table and compact toolbar, with a combined
thumbnail/name/address/capacity cell. Manufacturer/platform and customer remain
separate; the customer label is not verified platform ownership. Optional grouping
uses returned vendors only. Mobile records retain a full-width identity cell.
Local sharing uses the shared right drawer, a recipient/permission/expiry form,
explicit revoke confirmation and an organization member editor. No upstream vendor
sharing or account invitation is implied. Management actions appear only for the
existing organization-wide administrator; VIEW does not unlock command previews.


## 28 October observation and monitor refinement

Missing verified observations use a neutral Awaiting data state; actual open
alerts remain visible and cannot be hidden by a data gap. Observable must not
be translated as Normal or imply electrical health. Long native-parameter
blocks start collapsed behind the existing named navigation action; opening,
focus, filter values and receipt updates retain their existing semantics. A
control serial occupies a full row with a one-line presentation and complete
title; compact function tiles retain the global touch-target minimum.

## Shared metadata and catalogue — 28 October GW60

Firmware component ordinals stay separate from a universal firmware identity and
start in a closed disclosure. Both metadata entry points use the current monitor
snapshot; revoked access clears it. Optional warranty uses one explicit lookup
inside the common information panel, a quiet surface and calendar-date values.
Unknown dates/period kinds are not rendered as inferred coverage or brand-specific
labels. Catalogue groups expose localized reviewed functions in disclosures;
unmapped rows remain counted without addresses, internal keys or fake editors.
All styling remains in app.css and follows current theme tokens.


## Explicit vendor alarm pages and callback details — 28 October

Incidents and device Journal & Alarms share one bounded reader, current equipment
catalogue, vendor-calendar fields, explicit paging and responsive records. A native
resource key is translated only when its label is reviewed; unknown keys stay in
a disclosure with a generic primary title. Never show a technical resource key as
the main alarm name, or silently translate a display label into canonical severity.
Historical callback matching stays inside the row disclosure; the visible status
says the vendor reported success rather than claiming SolarOne physical verification.


Inventory uses the shared mounted snapshot lifecycle for list/card readings while
search or filters have focus. Update noninteractive nodes in place; keep actions,
view selection and valid open task chooser stable, but retire changed authority.
Missing receipt/fields clear previous values. This is UI projection of the local
latest snapshot, not a new vendor collector. The global footer carries branding
only; avoid repeating implementation or simulation-policy declarations on every
product page.
