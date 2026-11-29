# GW46 — explicit related equipment, 25 October 2026

Status: scoped backend/browser checks, actual monitoring/navigation and final
package/source verification completed below.
Whole GoodWe/control/pixel acceptance is not established by this slice.

## Sources, reuse and actual defect

The official public device client
`https://semsplus.goodwe.com/assets/js/index.2f47e142.js` was read as text,
370466bytes, SHA256
`bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb`.
Its related-equipment caller, BatteryInfo/RackStatus and nested child rendering
preserve child sn/type/no, nested relatedDevices and independent display values.
Its optional MQTT path is not implemented or subscribed to by this work.
Proprietary source was not copied or executed. The existing signed request
allowlist and discovered-parent GET relatedDevices route remain the transport.
Registry record `GOODWE_RELATED_EQUIPMENT_20261025` pins this observation.

The existing adapter attached `parentDeviceSn` only to children absent from the
station inventory; existing children lost the relationship. The plugin/common
discovery contract then discarded even the attached field. A duplicate child
under another parent was silently skipped. This was a concrete data defect,
not absence of user permission. No serial-suffix/ordinal/alias inference fixes it.

before_project review reopened ioBroker.goodwe-sems-main/lib/semsApi.js
relatedDevices→own BAT_SYS telemetry (soc/pBat/unit-bearing factors) and
goodwe-master/goodwe/et.py distinct battery/battery2 sensor blocks. The local
register blocks are not a cloud no/port mapping or a firmware acceptance record.
The compatible signed SEMS transport and previously adopted driver remain
shared; no duplicate client/dependency/source fork is added for this slice.
Current haids3/sems-plus-client BatterySystem uses no and unitless soc/pbat
in related-device discovery. Its truthiness/default conversion is not adopted.
Independent typed discovery is used instead of persisting transient discovery
SOC/power or importing HA/ioBroker runtime/logging.

The GW45 result-proof review still applies: SDK write success/optimistic echo,
auth replay, cache zero and missing acquisition clocks do not establish a
correlated command result or fresh hardware configuration. No new control
getter probe, setter or physical test is replayed; remaining native compound
forms/result/fresh configuration contracts stay open. Existing user login,
read and separately bounded safe-control authorizations are retained.

## Common interface and behavior

`RelationshipObservation` extends the vendor-neutral DeviceObservation. Atomic
discovery validates complete same-site parents, primary integrations, unique
relations and acyclic ancestry. The GoodWe decoder preserves explicit children
even when already in inventory; nested lists/depth/count and duplicate parent/
port/cycle conflicts fail without retaining partial routes. The no value is
only a reported port label; it is not inferred as a control batIndex or BAT1
arithmetic. New related discovery metadata stores identity only, not raw child
SOC/pbat/unknown fields.

Structural `equipment_relationship` records are configuration, independent of
electrical topology or monitoring samples. Removed associations are inactive.
Qualification requires both current primary devices, same site/vendor/account,
enabled bindings and captured site/integration/binding revisions including ABA
and credential changes. Last_seen/online polling alone does not change physical
membership. Current successful adapter inventory is required. Only existing
authorized device-detail reads project children; no new vendor call is made
when opening a chip. No global relationship-edit route/control authority.

Optional typed per-device battery SOC and signed **reported** kW use exact own
unit-bearing soc/% and pBat/kW factors, finite values and unique codes. No
station total, unitless discovery pbat, inferred allocation or new GOOD sample
is substituted. Source acquisition time remains unknown; no direction/state is
invented from an unevidenced sign convention. Each child's own receipt/expiry
controls its displayed numbers independently of parent and siblings. Empty
telemetry stays unknown; zero is retained. Readiness/control is never promoted.

The existing inverter summary gains a keyboard disclosure for related batteries
with names, explicit ports, serial secondary, SOC/power and shared detail links.
Labels use the complete authorized inventory before filtering, preserving global
ordinals. Explicit nested bank children are shown directly from the inverter,
with the bank caption and port, avoiding another drill-down step. Only an
explicit BATTERY_BANK hierarchy is flattened; the bank total is never allocated
to its children. Structural rows are indexed once per projection, bounded to
200 visited nodes and depth3. Rows sort reported ports naturally. Generated
port labels remain display labels, not reported aliases. No aggregate SOC/power
is invented.
Battery detail uses only battery metrics, not an inverter AC gauge or inherited
AC/PV/rated/temperature fields from another namespace. The Journal monitor now
passes the common device-detail callback and catalog title, matching the dialog.
Known battery operating/SOC/SOH/temperature/current-limit labels are localized
in the shared dictionary; original keys remain available behind technical mode.
This changes presentation only, not units, sign, permissions or control bounds. Common local
refresh preserves an open disclosure and focus; per-child receipt timers still
expire numbers. Session-authority409 now uses the existing shared revocation
predicate to clear private readings, matching401/403. Global app.css only;
VI/EN and themes stay shared. No new sidebar or per-serial branch.

## Verification/live receipt

- Final scoped BE: **216passed/42.47s**, two dependency deprecations, across
  test_equipment_relationships, test_goodwe_plus, test_goodwe_connection,
  test_device_reports, test_extension_data_stream, test_read_provenance,
  test_sidebar_data_privacy, test_source_registry and test_control_readback_polling.
  Coverage includes existing-inventory children, atomic failure, cycle/parent/port
  conflicts, foreign scope, source identity/revision/ABA/credentials, missing
  discovery, cold inventory, independent child expiry, exact unique units/zero,
  nested projection, corrupt persisted identifier and no cross-namespace AC/PV.
- Related UI: **40passed/88.00s** across six related report/labels/identity/topology
  files. After the Journal callback/name and contrast findings, the final affected
  related-battery + device-report pair: **16passed/49.92s**. Battery native-label
  and existing native-inspector contracts: **9passed/15.72s**. These are overlapping
  scoped runs, not a new full-suite receipt or a sum of unique cases.
- Failure receipts retained: initial BE213passed/1cyclefailure; explicit adapter
  ancestor checking fixed it (214passed/40.30s, then final216). Initial UI36pass/
  2fail exposed the missing dialog callback; after repair39passed/87.42s.
  Nested39pass/1fail was a strict test selector matching two value containers;
  assertion corrected without changing product behavior. The first new Journal
  navigation fixture lacked its synthetic child realtime response (15pass/1fail);
  its own response was added without weakening product access checks. Final
  native labels also exposed an import ordering lint finding, corrected by Ruff.
- Light EN1440px/dark VI390px screenshots were inspected. A dark disclosure
  heading/link contrast defect was corrected using global ink/selected-ink
  tokens. Authored checks require at least4.5 contrast for labels/readings and
  no page overflow, preserve aliases/ports/zero and keep technical codes optional.
- Interrupted controller63239 was no longer alive on continuation; ps/lsof
  confirmed a vacant8765 before **one vanilla READONLY77886/session9740** started
  with the existing data-dir. This runtime contains the final BE; later changes
  were static UI/labels only. The existing normal SolarOne login session remained
  authenticated; no credentials, cookies or session values were extracted.
- Actual authorized inventory contains10devices and6 explicit structural links:
  two inverter→bank→two-port trees. Both inverter disclosures showed the correct
  separate bank/ports and each port's own nonempty SOC/reported signed kW.
  Child navigation opened the common battery panel without an inverter gauge.
  Journal→Realtime→port navigation and the same human inverter title were also
  checked. Known battery native labels rendered in Vietnamese; codes stayed
  optional. No manual vendor refresh, settings probe or hardware write was sent;
  ordinary collection warmed bounded RAM under the existing budget.
- Actual proof is outside Git in the chat artifacts directory,
  `gw46-related-batteries-live.png`. The current new tab4 is a deliverable.
  Prior tabs4/5/9/10 from the old browser session no longer existed after the
  interruption; the three currently inventoried user tabs were preserved.
- Counts-only read: DB2641920bytes, commands0/samples0/latest0/station_report0/
  observation_receipt0/vendor_payload0/tariff_curve0. The6 relationship rows are
  structural configuration, not retained telemetry. VENDOR_ON_DEMAND remains;
  no background history mirror, purge, quota/retention or credential changes.
- Final Ruff and87JavaScript module syntax/import/export checks passed. Both
  reviewed/packaged registries contain82matching records. Inventory and diff
  checks passed. Final wheel301members/sdist716members built;284current source/
  asset/registry files match byte-for-byte in each package. Private work/artifacts/
  databases/real env/before_project paths absent. The first overly broad image
  exclusion check flagged the existing public static plant_commercial.jpg asset;
  the final check distinguishes shipped source assets from private screenshots.
  Known actual customer identifier fragments have no matches in src/tests/
  ui_tests/docs. No commit/push/deploy or full-suite claim.

## Still open

This closes the explicit monitoring association/disclosure portion of G03.
It does not prove electrical wiring or logger parallel topology (G04), local BMS
port semantics, reported power sign-to-charge-state, model/firmware acceptance,
source acquisition clocks, native compound control forms, correlated command
results/fresh hardware configuration, historical comparison cursor/Total/Average/
trends, all MPPT/runtime behavior or whole-reference/pixel acceptance. Existing
safe-control authorization is retained; the remaining limitation is engineering
proof, not missing user permission. No cached bank aggregate or unitless
relatedDevices value is promoted to an individual port observation.
