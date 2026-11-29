# GW53 — control readiness, compact operations and battery port identity

26 October 2026. Working tree on `fix/real-data-engine-integration`, HEAD
`2e6b893`; existing changes preserved. No commit, push or release deployment.

## Actual control is not accepted

The user asked whether real control had been confirmed. **No physical command
was sent or accepted in this batch.** The current production GoodWe connection
is partial: `GoodWePlus.configuration` and `order` inherit unimplemented base
contracts; the production `GoodWeCompiler` has no commissioned numeric/TOU
mapping. A guarded sender exists, but a successful HTTP envelope is deliberately
an unknown device outcome. This is unfinished implementation, not another
request for user permission or merely a missing test run.

The static assessment constructed no account/controller/device connection and
performed zero vendor requests. Existing source inspections and the four earlier
bounded read observations remain in their original receipts; they were not
replayed. Missing source acquisition time, correlated device result, before/after
and rollback proof cannot be replaced by catalogue values, trace IDs, simulated
receipts, wildcard profiles or echoed requests.

## Implemented through shared interfaces

- `Capability.validate_acceptance` shares the existing identity, evidence,
  hardware, semantic and expiry checks with parameter validation. Control state
  evaluates each function separately and exposes `acceptance_valid`; only the
  literal boolean true can enable preview. Missing/null/string/numeric flags
  remain unavailable; a selected
  invalid function cannot borrow another function's accepted state. Inventory's
  control-verified count uses the same acceptance checks. No control grant is
  installed by this display projection.
- Single-device preview remains possible with a genuinely accepted capability
  while the controller is read-only. Its acknowledgement and deadline timer
  cannot enable send; the handler also checks mode before posting. Bulk canary
  and remaining-target release have the same presentation checks. The rollout
  API checks read-only mode after its authority/lock wait and returns409 without
  changing the reviewed wave, plans, commands or audit. Existing engine checks
  remain authoritative.
- EMS presents its draft action and advisory state before its task cards.
  Calculation/forecast/compatibility explanations use native closed disclosures.
  `dispatchPlanCard` owns optional compact help; no post-render DOM rewriting.
  Existing inputs, calculation semantics and no-auto-dispatch behavior remain.
- Journal keeps the actual outcome visible and consolidates verbose protocol,
  masked data and interpretation in one keyboard-operable disclosure. Only
  VERIFIED is green/readback-confirmed. A sent request with TIMEOUT remains
  unknown; stale “not dispatched” text or a protocol reply cannot clear it.
  Journal update time is not device application time. Missing duration stays—,
  measured zero remains0.
- Shared mobile heading actions use two equally sized cells after visual QA
  reproduced unequal button widths. All routes retain the same shell/app.css;
  VI/EN labels remain visible rather than clipping a narrow primary button.

## Battery complaint: distinguish ports from duplicate records

Counts-only inspection of the actual existing database found10 distinct vendor
targets:2 inverters,2 battery-bank containers,4 BAT_SYS branches,1 logger and1
meter. Six reported structural links associate each inverter with a bank and
that bank with ports1/2. This does not establish four independently counted
physical battery packs. No record was deleted or merged on the basis of equal
power/SOC or a similar serial.

`EquipmentRelationships.display_links` reuses scoped forest qualification,
current bindings, credential revisions, cycle/depth limits and source context.
It scans relationship records once for the supplied sites. Public DTOs contain
only parent ID, port, VENDOR_REPORTED quality and `control_eligible:false`.
Raw discovery, private context/revisions and foreign devices are not exported.
Fleet, inventory, plant overview and diagram use that shared projection.

The shared catalogue now uses names such as “Pin cổng1 · Biến tần1”, sorts two
ports together under the original inverter and keeps operator aliases. Names,
SNs, target IDs and telemetry authority are unchanged. No serial arithmetic,
per-inverter branch, electrical link or sum is inferred. Missing/foreign/cyclic
relationships retain the ordinary non-contextual fallback.

Native SolarOne checks after the READ ONLY reload confirmed both port pairs and
their own raw readings. At inspected receipts, one inverter's two ports showed
0.52839 versus0.52704kW, with different voltages; the former two-decimal table
rounded both to0.53kW. The other inverter's two inspected receipts were also
different. These were asynchronous receipts, not a simultaneous physical
measurement. Small powers now retain up to five decimal places in inventory,
battery detail and related-battery cards, preserving sign/unit/missing values.
Formatting does not improve source-time evidence or authorize commands.

## Executed verification

All automated checks use isolated simulators and outbound-blocked fixtures.
Counts overlap and must not be added into a claimed full-suite pass.

| Scope | Actual result |
|---|---|
| Shared control/profile/reconciliation/GoodWe sender/workspace |213 passed /28.22s |
| Rollout authority/preview validity/control projection |116 passed /52.36s |
| Shared relationship/workspace/privacy/display metadata |127 passed /36.16s |
| Final bounded relationship index/battery comparison/metadata |52 passed /18.99s |
| EMS/Journal/read-only affected UI |20 passed /35.72s |
| Selected-function acceptance UI |4 passed /6.79s |
| Control/overview/single+bulk review UI |36 passed /60.13s |
| Battery names/related cards/diagram/comparison UI |45 passed /84.06s |
| Mobile header/shared format/control/shell UI |48 passed /76.71s |

Initial UI116pass/1failure was a new test's wrong canonical journal route.
The later123pass/2failures used the first unknown capability as a supposedly
accepted simulator template; selecting the actual accepted fixture fixed both.
Receipts are retained. A command naming a nonexistent battery UI module ran
zero tests; the corrected45-case command above ran the actual modules. The
mobile width failure is retained separately and led to the real CSS correction.
One delegated mobile worker failed at model capacity without changes; main
implemented and tested that correction. Two prior EMS/Journal workers' changes
were reviewed by main; no active agents remain.

Follow-through verification:

- Small-power/detail/receipt-expiry/related-card/diagram UI:40 passed /172.68s.
- Final inventory-card/actions/family/expiry/network/names UI:39 passed /94.53s.
  It checks the formerly squeezed serial/power layout at390,1067and1440pixels,
  unchanged exact targets, aliases, zero, negative and near-equal powers.
- Final acceptance/relationship/rollout/display/privacy BE:114 passed /89.17s.
  A raw VERIFIED flag with invalid evidence cannot inflate the inventory's
  control-verified count. Scope and old-context links remain rejected.
- Final capture:12 cases /39.56s,22current fixture images for11states. Finite
  transitions are completed for screenshots, and the selected mode is enabled;
  intermediate disabled/hover frames are not packaged as a stable interface.
- Final strict acceptance/control/schema/overview/detail contracts:101 passed
  /299.10s. Missing/null/string/numeric acceptance flags never enable preview;
  only literal true from the server evaluation can do so. This overlaps earlier
  control runs and is not a full-suite result.
- Ruff,90JS syntax/link and whitespace checks passed. Current wheel309members
  and sdist774members contain all305 source/static/data files byte-for-byte;
  86source records match. No runtime DB, secrets, probe files, work, screenshot,
  HAR or before_project tree is packaged. Final package hashes remain in
  `work/gw53/package-final.json`.

Native UI became available again for ordinary authenticated inspection. Existing
session was reused; no login grant or password reset was needed. Four port
details, their raw values, inventory names/order and control's actual disabled
send state were verified. Four native viewport PNGs are outside Git/source
packages and separate from the fixture archive. Browser access was disabled
again before final native card-layout recapture; current final cards were
visually inspected in isolated captures. This is a tool boundary, not absent
user authority.

## Current review supplement and runtime

Outside Git, `SolarOne-UI-operations-battery-2026-10-26.zip` has11states/22JPEGs,
Markdown critique, offline filterable gallery and manifest:25members,
2,459,511bytes, SHA-256
`e03c291473cefdd2bb190dfd12717be827ad1a1f835f2239dec76404e6e01ce5`.
All images decode/hash-match; gallery22cards/11perfilter/thumbnail/mobile
no-overflow/zeroexternal/zeroJS passed. This supplements the frozen GW52
346-state/874-image archive; its original SHA remains unchanged. The supplement
is fixture-only; its VERIFIED example is explicitly simulator evidence.

Final cards were changed after native QA showed long serials squeezing power
and status text. The current card has a type icon/name header, power and optional
SOC cells, a separate ellipsized serial with full detail/title, and the same two
primary inspection actions. It does not reserve empty temperature/health boxes.
The final39-case UI batch and22-image fixture supplement include that change.

A separate [primary-source follow-up](goodwe-result-contract-followup-2026-10-26.md)
rechecked the actual official caller chain and selected before_project/upstream
clients. It found no new durable device-result or acquisition-freshness contract:
cache/explicit consumers share resultValues, the UI merges old values and setters
optimistically update request values. The source investigation performed no
account/device calls and changed no adapter. Exact pins/limits are in that note;
it cannot be used to mark physical control accepted.

One graceful reload stopped63658, verified port vacancy and started one
READ ONLY6317/session88757 on8765, same data directory. Counts-only runtime
check26October16:59:59UTC+07 found DB2,641,920bytes; commands, samples, durable
latest/station reports/payloads/observation history/mode settings/report archives
all0; six structural relationships; VENDOR_ON_DEMAND unchanged. Collector
last success16:59:40local, bounded5/10rotation, no station-report error.
PILOT_CAPACITY_EXCEEDED describes capacity/rotation and does not mean collection
has stopped. No quota/purge/credential/role/history or hardware-write change.

Remaining work is the exact fresh configuration and correlated GoodWe device
result contract, actual safe reversible command/readback/rollback acceptance,
native final card recapture and remaining full-reference usability gaps. No full-suite-green, pixel-parity, whole-GoodWe or hardware
acceptance claim follows from these scoped checks.
