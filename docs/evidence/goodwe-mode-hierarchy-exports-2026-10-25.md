# GW48 — configured modes, equipment hierarchy and comparison exports

25 October 2026. Status: scoped backend/UI, visual checks, runtime and packaging verified below.
New live vendor-account workflows remain unverified while browser access is disabled.
The three changes share existing vendor-neutral owners/interfaces. Neither a
reported setting nor a structural association is physical-control acceptance.

## Scope and provenance

Current continuation resumed GW47 without replaying physical commands, the four
older getter/cache structural probes, retention cleanup or quota changes. The
main implementation covered configured modes/target guards; two user-authorized
agents worked on disjoint hierarchy and export files. Export agent completed its
patch. Hierarchy agent hit a usage limit after partial implementation/test work;
main reviewed, completed the styles/tests and consolidated verification. Both
agents are closed. Agent work was not claimed tested before main's test receipts.

The official public assets were refetched as text, not executed or copied:

| Asset | Bytes | SHA256 |
|---|---:|---|
| index.24a8e985.js | 242816 | 802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6 |
| index.2f47e142.js | 370466 | bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb |

Primary source: [official shared mode client](https://semsplus.goodwe.com/assets/js/index.24a8e985.js)
and [device composition](https://semsplus.goodwe.com/assets/js/index.2f47e142.js).
Current primary-maintainer source cross-check remains
[haids3 client/models at ac7560ee](https://github.com/haids3/sems-plus-client/tree/ac7560ee4c629c8ec010afe04129c020cf0fccd5).
No source transplant or new dependency. Existing notices/pins remain.
`GOODWE_CONFIGURED_MODES_20261025` adds the applicable evidence record; reviewed
and packaged registries contain84matching entries.

before_project ioBroker SEMS telemetry and goodwe/et.py mode blocks were reopened
alongside their prior audit. Cloud configured-mode codes/units are not inferred
from local ET work_mode/operation_mode registers. Shared signed transport, auth,
account budgets, serialization and exact scope/read guards were reused rather
than a second client/runtime. Existing CSV/workbook helpers and equipment
catalog/relationship qualification were reused. Earlier adopted GoodWe driver,
Predbat ControlLedger/EMS modules and user-reported purchased rights remain;
this batch does not claim every before_project project integrated.

## 1. Configured mode observations

The official client distinguishes current INVCurrentWorkMode, firmware scheme
`get-work-mode`, configured Backup/TOU/OffGrid flags and compound TOU/Demand slots.
It also uses separate original device/remote target/virtualSn/battery index
contexts. A reported battery port or ordinal cannot establish a control batIndex.
The existing inverter catalogue resolves get-related-sn(menuCode0). The new
reader follows only an exact self-resolving discovered inverter; different remote
identities remain unverified and no virtual target/serial-suffix fallback occurs.
No new battery-target write mapping is inferred from structural relationships.

The explicit configured-mode read uses, in order:

1. POST get-related-sn, exact inverter sn/menuCode0.
2. GET get-work-mode, exact sn; only literal workMode3.0 is interpreted.
3. POST getDeviceFunctionTabMenus, exact sn/moduleWORK_MODE/menuCode0.
4. One finite named remote/get for known, explicitly visible categories.

Only menu visibility integer0, known unique categories, finite authorized names
and current committed inventory are accepted. V1/V2/unknown schemes stop with a
plain unavailable result; no hard-coded menu ID, register or version scaling
fallback. Raw names/addresses/unknown payload fields do not leave the adapter.
Current route/station checks bracket reads, with settings lock/single-use permits
and task-local shared request guards. Errors/cancellation clear permits; no
retry/fallback/setter path is added. Existing account quotas remain in force.

Optional shared ModeSettingsReader/ModeSettingsReport separate reported mode flags
from actual operating mode and engine Configuration. Missing/unknown bits stay
unknown, not OFF. Explicitly advertised self-use is labelled the base/default
mode, never asserted to be the presently operating mode. Backup grid-charge
flag/power percent are separate from BackupModeEnable; no reserve SOC is invented.

V3 TOU has explicit fields for start/end (24:00 retained at end), Sunday-based
weekdays and January-based months, known enable codes249/6, signed per-mille power
converted to magnitude percent, cutoff SOC and explicit export-limit month
sentinel12. Missing slots are not fabricated. Complete, unused (00:00/empty days)
and incomplete slots remain distinct. DemandOrDelayed1/2 are classified only by
explicit252/3 peak or250/5 delayed codes; peak limit uses kW, delayed limit uses
per-mille→percent. Missing counterpart codes do not imply the other mode OFF.
No settings or time schedules are written or used for dispatch by this reader.

Existing common POST owner applies user/CSRF/site/primary binding/adapter/
credential/revision/ABA fences before and after await; output omits vendor serial,
unknown source acquisition time and false control eligibility are fixed. The
two-minute local receipt deadline is presentation only. No report or payload is
persisted and no automatic vendor settings poll is created.

Control main/detail share a closed Work modes disclosure, explicit read button,
mode cards and selected configuration/slots. Field labels are VI/EN; known
technical keys are not default UI labels. Source/unsupported/error/unknown states
are concise. Per-slot units/months/weekday labels stay separate. Incomplete slots
are under a closed disclosure. Scope/authority changes during an in-flight read
cannot restore old results. Selection and inspection do not call controlForm,
create a command, or enable unsupported writes.

## 2. Scoped equipment hierarchy

Existing EquipmentRelationships qualification now also projects a site-scoped
forest with one structural index per read, at most200rendered linked nodes and
four explicit levels. Current same-site/primary account, enabled bindings,
identity and revision/credential ABA context are checked. The same qualification
serves detail and forest; poll receipt/online changes do not manufacture or retire
membership. No per-device fleet scan, child readings, vendor call or write occurs.
Cycles, invalid ports, duplicate parents and over-depth relations do not create
accepted links. Omitted/unlinked equipment remains in inventory.

The existing System diagram owner gains a separate Reported hierarchy view.
Its keyboard tree uses equipmentCatalog names/order, secondary SN, explicit port
labels and parent context under filters. Expansion/selection/focus survive local
read updates; revoked/changed scope cannot restore old trees. Unassociated logger,
meter and inverter stay explicitly unlinked. The existing declared electrical
connection view is unchanged: structural parent lines have no arrows, energy
flow, electrical claims or command authority. Source explanation is closed;
there is no invented logger parallel relationship or second sidebar.

The user's subsequent image identified a real presentation problem: the tree
still consisted of text cards with a two-line stress alias. The shared original
equipment illustration now identifies inverters/battery types; existing logger
and meter icons identify those types without pretending to be model photographs.
Each header has one-line ellipsis, secondary type/SN and a short explicit port
chip. Full operator names remain in the accessible tree label, tooltip, search
and selected inspector. Expansion uses a right-side chevron; leaf siblings share
columns when space permits and stack on narrow screens. Source details are
closed below the tree. No readings, status, connections or authority are invented
to decorate these cards.

## 3. Comparison CSV and Excel exports

The shared comparison owner now handles bounded POST exports by rerunning its
qualified query, not accepting browser-supplied values as vendor proof. It reuses
existing target/metric limits, CSRF/session/site/all-or-nothing access, primary
binding/context revisions/ABA validation, current local projections and final
checks after serialization. No vendor I/O, disk report archive, history copy,
download bearer URL or second authorization path is introduced.

CSV UTF-8 BOM and Excel use the existing formula-safe CSV/workbook helpers.
Operator labels keep generated equipment ordinals from the complete authorized
inventory, while exact serial remains a separate field. Rows retain selected
order, per-cell availability/zero/unknown, units, source, independent receipt/
measurement clocks and exact energy period. Missing/expired values are blank
with explicit status. A source clock without its timezone remains verbatim;
receipt/export time never substitutes for acquisition. File time/basis clearly
says it reads current local data and may differ from visible results.

The existing result toolbar offers Download CSV/Excel and explicit errors/retry.
Both buttons disable during export. Changing selection, period, kind, scope,
query, route or owner invalidates obsolete downloads. Result selection survives
failure and retry. Internal binding/device IDs are not operator column labels.
No new dependency/style sheet/sidebar or hidden physical side effect.

## Verification receipt

- Consolidated scoped BE: **404passed/76.47s**, four warnings (two dependency
  deprecations plus intentional malformed-output serialization fixtures).
  Mode-setting, operating-mode, inspection/read/catalogue, GoodWe transport/
  connection, hierarchy/relationship/read model, comparison/export/privacy and
  source-registry contracts were exercised. This is not a full-suite run.
- Additional command/readback/dispatch/profile/ownership/auth/session/revision
  and shared SEMS transport guard regressions: **261passed/19.37s**, two dependency
  warnings. This is another scoped receipt, not added to the404or called a full
  suite. No physical commands were used by these isolated tests.
- Initial scoped UI: **94passed/4failed/184.46s**,98cases across ten files.
  Two export retry assertions used a role lookup for an empty alert intentionally
  hidden by global CSS; corrected to inspect the existing hidden empty DOM node.
  Two hierarchy assertions expected default engineering prose that main moved
  into closed source details; corrected to inspect its closed details. These
  failures are not relabelled as passing.
- Main visual inspection additionally found clipped configured-mode content at
  390px despite no document-level overflow. Added actual component/card bounds
  assertions, zero-min-width grid tracks/local table scroll, theme-aware header/
  details inks and contrast>=4.5 checks. No threshold weakening.
- Affected modes/export/tree **25passed/45.75s** after these fixes. Two new
  scope/authority late-response cases and months labels added; final broader
  **100UIpassed/189.04s** across the same ten files. Earlier runs overlap and
  are not added together. Keyboard tree interactions and all four original failed
  nodes executed successfully in the final run.
- After the user's text-heavy-card feedback, the first four-file hierarchy pass
  had **49passed/2failed/94.41s**: new tooltip assertions included a fixture's
  trailing space, while the shared catalog intentionally trims operator names.
  Corrected the expected trimmed attribute; two affected cases then passed in
  4.00s and the whole tree file12passed/18.01s after source-position/dark images.
  Additional measured contrast checks found small light text at4.487 on canvas
  and a hard-coded global summary ink on the dark source disclosure. Retained
  the>=4.5 requirement, darkened the shared light muted token and made System
  summary ink theme-aware. The later16-case check before the muted-token repair
  had14passed/2failed/23.63s; failures are preserved rather than counted as pass.
  Final broader run of the same ten UI files after all visual/token fixes:
  **100passed/165.26s**. This supersedes the pre-visual100UIreceipt for current
  UI changes; the runs overlap and are not added. Name/serial/port/source text
  contrast is measured>=4.5 in both themes; long-name header height/ellipsis,
  card bounds, type illustrations, full inspector names and keyboard behavior
  are asserted. Main inspected the final four1440/390/light/dark tree images.
- Local browser tools reported “Local browser use is disabled in Work settings”
  during this batch. No alternate transport was used to extract browser sessions
  or bypass that setting. New configured-mode/native hierarchy/export account QA
  is unverified; isolated outbound-blocked browser tests are explicitly separate.
  Existing login and safe-test permissions remain; no permission re-request.
- Main visually inspected EN1440 and VI390 hierarchy screenshots, known-long
  aliases/secondary serials/unlinked equipment, and EN light/VI dark configured
  modes after the width/header corrections. Synthetic proof files outside Git in
  chat artifacts: `gw48-hierarchy-fixture.png` and `gw48-mode-settings-fixture.png`.
  They are isolated fixture data, not live vendor-account screenshots.
- Verified old83142 process/arguments, TERM then vacant8765 before starting one
  vanilla READONLY92600/session86825 with the existing data-dir; public root
  health HTTP200. No authenticated vendor API request or physical write was made
  in this batch. Browser tool disabled does not grant alternate cookie/session
  extraction or prove live settings responses.
- Final counts-only DB2641920bytes unchanged; commands0/samples0/latest0/
  station_report0/vendor_payload0/observation_receipt0/mode_settings0/
  operating_mode0/report_archive0, equipment_relationship6(config only).
  VENDOR_ON_DEMAND unchanged; no purge/quota/history/credential changes.
- Final Ruff/89JS syntax+imports/84matching registry/inventory/diff passed after
  the visual patch. Rebuilt wheel307/sdist733:290current source/asset files have
  byte equality in both archives, private work/data/secrets/screenshots absent.
  Public static responses for app.css/topology-view.js/equipment-visuals.js are
  HTTP200and byte-identical to current files from the single92600controller.
  No authenticated API/hardware access was needed for this static check.
  No pytest/agents pending; no commit/push/deploy.

## Open scopes

Configured-setting read/display is not a complete compound form or physical
write/readback implementation. Actual correlated cloud application results,
independent source-fresh Configuration and precise accepted control mapping
remain open; current mode, cached zero, traceId or optimistic setter echo are not
proof. G04 logger/parallel/electrical topology is not inferred by the new tree.
Historical comparison cursor/Total/Average/trends, complete MPPT/runtime behavior
and whole-reference/pixel/vendor acceptance remain open. These are concrete
engineering gaps, not missing user permission or a reason to stop independent
work on qualified UI/data features.
