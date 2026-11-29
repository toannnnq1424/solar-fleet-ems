# GW57 — control workspace, plant sharing and GoodWe protocol repair

## Scope and actual acceptance boundary

The user prioritised both a clearer SEMS+-informed Control UI and usable real
control, then added local user/organization plant sharing and compact multivendor
lists. This batch implements the shared UI and sharing core. It also repairs
specific GoodWe local transport defects; it does not pretend that local telemetry
completes the SEMS+ cloud command path. No real grant, membership, vendor write,
physical command, mode/SOC edit or retention change was made.

Current production cloud control remains partial: the reviewed compiler mapping
set is empty, independently acquired configuration is not established, and no
terminal device-result contract is parsed. Existing authorization to test a safe
change persists. It does not make a cached response or optimistic portal success
into an independently verified result.

## Shared UI and sharing implementation

- Main Control and device Remote Control use the same group grid/native right
  drawer. Every declared function is accessible; arbitrary four-card limit and
  global intent dropdown removed. Concise group titles, secondary descriptions,
  equipment side column and technical disclosures replace the previous long page.
- The existing schema input → plan → confirmation engine is still the command
  owner. Selection alone creates no plan or command. Exact acceptance, role,
  VIEW-only share and controller-readonly gates remain distinct. Opening settings
  releases expanded-card keyboard capture; Escape restores the originating card.
  Route/scope/equipment replacement closes the panel.
- Plant portfolio is one filtered table with combined thumbnail/name/address/
  declared capacity, separate manufacturer/platform/customer/equipment, optional
  grouping by returned vendor, and exact-target Share. Customer is a label, not
  authenticated ownership. Long names and narrow screens remain usable.
- `site_sharing.py` provides local grants to existing active users or explicit
  organizations: VIEW/CONTROL, aware UTC expiry, revoke and audited membership.
  Management and recipient pickers require the existing global administrator.
  Organization IDs/grant IDs are UUIDs, duplicate active grants rejected, revoke
  idempotent and cross-site IDs rejected. There are no email invitations or
  upstream SEMS+ ACL changes.
- Each session/plan recheck composes current grants/memberships and revision
  tombstones. Expiry/revoke/membership ABA invalidate authority snapshots. VIEW
  adds read scope without adding control scope. CONTROL still cannot override
  role, extra permissions, reviewed capability, commissioning or readback.
- Shared `authorize_site_write` protects the 81 enumerated local mutators as
  well as command authorization. Schedule/planning, data mapping, incident,
  maintenance, report persistence and background owners retain their original
  role checks. Maintenance assignee pickers exclude monitor-only recipients.
  Pure metadata-read POSTs retain read access.

Remaining sharing scope: authenticated owner/delegated-admin management beyond
current global admin, invitation workflow, editing an active grant, upstream
vendor sharing adapters and actual-account mutation acceptance. No existing
customer field automatically creates ownership or sharing.

## Native observation versus isolated tests

The supported Codex IAB worked temporarily during GW57. SolarOne reused its
existing authenticated actual account and displayed the new control grid and
work-mode drawer; SEMS+ reused its authenticated account and showed the actual
plant list. A separate SolarOne QA tab selected the second inverter and invoked
its explicit mode read. The immediate observed state was Reading; no later mode
value or physical change is claimed from that call. Native screenshots were
viewed in the tool. The tool subsequently returned exactly `Local browser use is
disabled in Work settings`, including documentation/troubleshooting reads. Root
cause is unknown; this is not evidence that SEMS+ denied the account or that the
user withheld authorization. No bypass or repeated login request was attempted.

Internal screenshots under work/qa-gw57 are isolated fixture visual checks. They
are not delivered as native acceptance images. The frozen GW55 actual-account
ZIP remains unchanged; this batch does not claim every nested screen captured.

## Verification receipts

- Initial control batch:121 UI passed/5 old timing expectations failed; corrected
  wait and reran126 UI successfully (186.97s).
- Extended sharing/expansion batch:48 passed/2 findings; fixed expanded-panel
  focus restoration and removed a stale function-dropdown assertion.43 affected
  UI passed (94.68s), then54 portfolio/sharing/control UI passed (93.80s).
- Consolidated15-file UI run:158 passed (816.31s), before the final minor grid
  icon/text-alignment update. Final affected results below supersede where noted.
- Shared control/mode DTOs:94 BE passed/3 warnings (27.20s).
- Sharing agent:316 initial BE and50 final overlapping sharing tests; expanded
 81-mutator/role/background pass477 BE. Main consolidation is authoritative.
- Protocol first repair:174 passed/2 warnings (16.41s). Extended protocol +
  sharing-mutator/assignee pass204 passed/2 warnings (105.97s), before the final
  legacy failure-counter compatibility adjustment.

Final full/affected BE, UI, Ruff, JS, build/source-byte and runtime counts are
recorded in the final checkpoint. Do not sum overlapping runs.
Runtime recovery must use one READONLY controller on the same data, no history
mirroring, and no synthetic account/grant/acceptance records.


Final affected receipts:287 BE passed/2warnings (203.24s), including the repaired
protocol, optional library, unchanged-upstream characterization, sharing,81-route
mutator matrix, two assignee cases and control workspace. No expected failures in
this final affected batch.41 final affected UI passed (266.61s) after final
alignment/grid icon changes. Full BE was started before the protocol follow-through
and does not replace these final affected receipts. Build/source and runtime final
receipts are recorded in the checkpoint. All scopes overlap, not additive.


Final consolidated BE receipt:4034passed,11xfail,18warnings,2170.46s. That run
started before protocol repair and the conversion of11 original upstream xfails
to explicit defect-characterization assertions; the287final affected cases are
separate and passed without xfails. Two registry tests passed0.04s. Final mobile
portfolio specificity fix prevents a generic min-width from overlapping the two
selects;11 affected UI passed29.05s with an explicit non-overlap assertion and
visual review. No test process remains running.

Final source checks: Ruff all src/tests/ui_tests/scripts,91 syntax/import/export
module checks and git diff --check passed. Build313wheel/793sdist members,
309application files match exact current bytes and no private paths; full MIT
notice and synchronized86-entry source registry packaged. The inventory command
is source measurement, not a completion percentage or test result.

Runtime: old59555 verified/graceful SIGINT, vacant port and133second gap, then
oneREADONLY84003/session4746 on8765/same data. Count-only check27October12:26:29
UTC+07 showed collection success12:25:41,5/10rotation,0commands/history/payload/
report archive/local sharing entities,6equipment links,DB2641920bytes and
VENDOR_ON_DEMAND. Served assets match source. Opening the Control tab through
open_in_codex returned queued; final supported IAB read remains tool-disabled.
No physical/write/share acceptance is inferred from counts or software tests.
