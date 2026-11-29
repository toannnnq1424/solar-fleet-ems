# Vendor alarm page/detail observation: interface readiness, 28 October 2026

> Temporal qualification, 28 October 2026: this repository-only plan is preserved as originally scoped. The [follow-through addendum](#follow-through-addendum-28-october-2026) records the later authorized selected-device SEMS+ page observation and implementation consolidation; the original wire-readiness blockers are qualified by that narrower evidence.

## Decision and immediate blockers

**A shared, optional, device-bound observation reader is feasible with existing transport/scope machinery. The existing `/alerts` ingestion route is unsuitable for it.** Start with one explicitly selected device, one bounded date window and one page. Plant/fleet aggregation and export remain separate extensions; a device page must not be advertised as complete fleet alarm coverage.

This is a repository-only architecture audit. Read `AGENTS.md`, the current [action matrix](../semsplus-feature-gap-audit-2026-10-28.md), the [alarm-presentation boundary](goodwe-detail-alarm-hierarchy-2026-10-24.md), and the modules cited below. Main's shared working tree was dirty; inspected HEAD was `2e6b893d13aeeb92a7370625546d7e652770c6c1`. Only this note is written. No code changes, tests, runtime, vendor/account requests or customer data inspection. Darwin separately qualifies the current public wire contract; no findings from that parallel work are assumed here.

Concrete readiness blockers:

1. **Wrong existing execution path.** [`app.py:608`](../../src/solar_fleet/app.py) checks the canonical `alarms` feature, invokes `adapter.alerts(serial, last_24h_start, end)`, stores a redacted native body, then calls `collect_alarms`. That is ingestion with side effects, not a page/detail observation. Do not add the `alarms` feature to GoodWe merely to reach this route. GoodWe currently declares discovery/latest and has no implemented alarm reader in `goodwe_plus.py`; inherited `ReadCloud.alerts` raises `vendor_alarm_contract_not_implemented`.
2. **Retention is not automatically safe.** `alerts` is absent from [`data_policy.py:14`](../../src/solar_fleet/data_policy.py)'s `VOLATILE_KINDS`. [`storage.py:173`](../../src/solar_fleet/storage.py) consequently writes `store.put("alerts", ...)` to SQLite even under `VENDOR_ON_DEMAND`. A new observation must return its bounded projection directly without that put, audit-body copies or incident calls. Do not change the existing retention policy or delete legacy data as part of implementing this reader.
3. **Canonical DTO semantics are stronger than the available native contract.** [`AlarmObservation`](../../src/solar_fleet/incident_models.py:22) requires canonical severity, explicit active/recovered meaning, source event identity, a timezone-aware source clock, namespace and evidence. Native table labels or nullable timestamps cannot honestly supply all of these. [`controller.collect_alarms`](../../src/solar_fleet/controller.py:789) enforces namespace/evidence and invokes durable correlation; it is not a display serializer.
4. **Detail selection is an authority boundary.** A browser-supplied warning ID alone is insufficient. Before a detail request, prove that the selected native record came from a correctly bound device page, then validate detail identity against that same selection. Missing detail device/station identity requires an independently evidenced alternative binding contract or an unavailable result; a matching warning ID alone cannot invent device ownership.
5. **Wire qualification still gates the production adapter.** The action matrix identifies public page/detail helpers and caller field names, but explicitly leaves detail request shape, scalar/null types, exact date serialization/timezone and real-account completeness/error behavior unresolved. Darwin must settle the implementable subset. A generic DTO can be designed now; unknown request fields must not be filled experimentally.

## Action-matrix boundary

| Matrix actions | First observation slice | Concrete exclusion / remaining evidence |
| --- | --- | --- |
| H12, F01: device history/native listing | One device-bound page; explicit request only | No account-wide query, automatic all-page crawl or claim of complete native inventory. Plant/fleet entry points can choose a device initially. |
| F02/F03: occurring/recovered | Separate vendor-observed state, with `unknown` available | Exact adapter mapping required; never use local workflow open/acknowledged/closed as a substitute. Missing/empty rows never recover another event. |
| F04/F05: occurrence/recovery date filters | Explicit date basis and bounded calendar window | Reviewed wire encoding, endpoint inclusion rules and source timezone required. A native 90-day UI default is not guaranteed vendor retention. |
| F06: severity/component/classification | Initial severity/component remain unknown; reviewed opaque codes may be projected | No invented critical/high/medium/low mapping, component name, root cause or remedy. Unsupported filters are rejected/locked rather than silently ignored. |
| F09: detail | Explicit selected-row detail after ownership verification | No arbitrary warning ID, detail URL, source name or vendor request body from the browser. |
| F07/F08/F10–F14 | Outside this read slice | Saved native views, acknowledgement, favorites, deletion and vendor export jobs are independent vendor mutations/contracts. Local incident actions are not equivalents. |

The exact public helper paths/status/date-basis observations remain attributed to the action matrix's current source section, not newly qualified by this note. No interpretation of an alarm implies a numeric setting result, command receipt, configuration acquisition, equipment compatibility or control authority.

## Minimal shared contract to implement after qualification

These are proposed local constraints, **not asserted vendor limits**. Keep them adapter-neutral in a new `vendor_alarm_observation.py` rather than modifying `AlarmObservation` or `Sample` to accept weak native events.

### Query and optional reader

- `VendorAlarmPageQuery`: `page` integer 1–100, fixed `page_size=15`, required `start_day`/`end_day` as exact ISO calendar dates, inclusive local window no longer than 31 calendar days (`end-start <= 30`), `date_basis: occurrence|recovery`, `state: all|occurring|recovered`. Strict types, forbidden extras; no search text, arbitrary field lists, device SN, station ID, timezone, host, URL or raw vendor filters in the body. Source-supported query capabilities must be explicit; unsupported status/basis combinations fail before I/O.
- Optional `vendor_alarm_page(serial, query) -> VendorAlarmPage` and `vendor_alarm_detail(serial, selection) -> VendorAlarmDetail`. `serial` is supplied internally by the route from the authorized Device; it is not accepted as an alternate browser selector. Availability of this optional method does not declare canonical `alarms` ingestion support.
- Proposed first HTTP owners: `POST /api/devices/{id}/vendor-alarm-page` and `/vendor-alarm-detail`. Use existing user/session/CSRF and `vendor_read_context`, with an unavailable response when the optional reader/qualified query is absent. Do not overload `/alerts`, `/incidents`, a raw adapter proxy or a control endpoint.

### Page/row/detail projection

All models should follow the existing strict optional-observation pattern: `extra="forbid"`, strict booleans/integers, revalidate model instances at the HTTP boundary, bounded lists and fixed implementation-owned failure reasons. The API strips internal serial/station/native record IDs and returns the local `device_id`.

| DTO | Minimal fields / invariants |
| --- | --- |
| Common observation envelope | Internal `serial`; `source:"VENDOR_ALARM_OBSERVATION"`; aware SolarOne `received_at`; `source_timestamp:null`; literal `control_eligible:false`; `state:read|unavailable`; fixed `reason|null`; echoed validated query identity. A page receipt is not an event/source measurement clock. |
| `VendorAlarmPage` | Validated page/basis/date/state echo, fixed page size, at most 15 entries, `total:int|null` (safe integer 0…2^53−1 when reviewed), `completeness:"page_only"`. `total=null` means unknown, not zero. Reject inconsistent totals/page lengths or duplicate native event identities in one page. No derived fleet counts. |
| Row observation | `number` 1–15, opaque `reference`, optional bounded **reviewed identifier-shaped** alarm `code`, `vendor_state:occurring|recovered|unknown`, `severity:unknown` initially, optional aware `occurred_at`/`recovered_at` and explicit `clock_state:parsed|absent|unqualified`. No arbitrary vendor labels, device/person/plant names, free text, raw dictionary, URLs, HTML or attachments. Render a local neutral title such as “Vendor alarm 1”. |
| `VendorAlarmDetail` | Same bound selection/reference and source-only observation fields. Extra cause/remedy fields remain absent or null until a reviewed code→local catalogue entry supplies safe identifiers/text. Do not pass through vendor possible-cause/advice paragraphs merely because they are bounded/redacted. No canonical incident status, SLA, assignments, clearing/acknowledgement control or actionable repair instructions. |

Suggested bounded identifier ceiling is 160 characters, mirroring the existing source-event ID ceiling; actual allowed syntax/type must come from qualification. Arbitrary free text is not made acceptable by truncating to that length. For unavailable results, entries/detail values must be empty and the reason fixed (for example `not_supported`, `contract_unqualified`, `timezone_required`, `request_rejected`, `rate_limited`, `backoff`, `selection_changed`). Malformed/cross-device responses fail closed rather than returning a successful empty page. Local budget exhaustion is distinct from a vendor rate-limit code.

This deliberately omits the complete native column/detail vocabulary. It supports an honest bounded observation without fabricating descriptions or severity semantics; additional fields require their own reviewed projection.

### Detail ownership with no private retention

Choose a concrete first design that needs no event-ID database or durable private cache:

1. A successful page retains native warning IDs only inside its parser/transport scope. Return a non-secret row reference digest bound to exact device/plant binding, normalized page query and stable native event identity; do not include receipt time in the stable comparison. Return only the response ordinal/reference to the browser.
2. A detail selection contains the same page query, row ordinal and reference, **not** a native warning ID. An explicit detail action rereads that one scoped page, validates every returned row, recomputes the selected reference and rejects a changed/moved selection. Extract the detail warning ID only from that new authorized response.
3. Only then call the reviewed detail helper and validate the returned record against native identity plus exact selected device/station. Do not transplant an ID from another account/region/page. If the vendor response lacks the needed identity binding and no equivalent contract is evidenced, detail stays unavailable even if page reads can ship.

This first design costs **one vendor page request for list; one page verification plus one detail request for detail**, excluding ordinary authentication. It is bounded and has no all-page lookup. Pagination movement can cause `selection_changed`; refresh/reselect instead of opening a different event. A later signed, expiring page-selection capability could avoid the second page request, but that would need its own revocation/revision design; it is not prerequisite infrastructure to invent now. A plain browser-supplied hash is not treated as authorization—the fresh scoped page is authoritative.

## Binding, dates and late-response requirements

**BE scope:** reuse [`app.py:560`](../../src/solar_fleet/app.py)'s selected integration/site/binding/device revision snapshot and post-await session/adapter identity checks. A device is discoverable only through its current authorized route; exact region/account/plant/device-kind binding must be stable before authentication, after budget waits, immediately before I/O and after the reply. Reuse `guarded_read` and the task-bound single-use permit/body-snapshot patterns in `goodwe_warranty.py` and `goodwe_control_history.py`. A detail/page permit must fix operation, serial, query and internal native ID, and reject changed bodies, extra params, sibling-task reuse and redirect-enabled/replaced transports. Neither path can expose a generic `.read(path, body)` escape hatch.

**Rows:** a page filter does not itself establish response ownership. Require each row's device identity, and station identity when present, to match the internally selected binding. If the qualified service guarantees an equivalent enclosing identity, implement precisely that reviewed alternative. An unbound fleet row must not be assigned to the selected device by UI context. A selected ID is opaque transport correlation, not an incident fingerprint or globally durable event identity by assumption.

**Date encoding:** resolve the selected station's explicit vendor timezone through `vendor_clock.monitoring_zone`, capture its metadata/revision in the read guard, and use only the qualified endpoint encoder. Validate calendar days before conversion; for an inclusive day range prefer a reviewed `[start, next-day-start)` formulation only if that matches the vendor contract. Do not assume inclusive end milliseconds/seconds, host timezone, token timestamp, epoch units or browser `Date` parsing. `monitoring_instant` can parse a reviewed event clock with explicit zone/offset and reject DST overlap/gap; it cannot prove that `happentimes`/`recoverytimes` has those semantics. Unqualified event clocks stay null. Missing/reversed recovery timestamps do not manufacture recovery/duration; if both normalized instants are retained, enforce their reviewed ordering. A clockless display row is never sent to canonical ingestion.

**FE ownership:** start with the explicit-page owner pattern in `vendor-control-history.js`: increment request generation and clear old rows/counts/detail on device, plant scope, query/basis/status or page change; bind every request to the complete query digest and current local device ID. Validate response discriminator/flags/page echo/row bounds before rendering. After every await—including errors—require generation equality, connected/open owner and unchanged selection/session context. Closing a detail drawer invalidates its detail generation. Changing the parent query closes/clears the drawer. Old `finally` blocks must not re-enable a newer owner's controls. On access/session revocation clear both list and shared side panel; preserving a background monitor must not preserve revoked private metadata. No localStorage/sessionStorage/IndexedDB page cache, automatic polling, fallback retry or history crawl.

`incident-center.js` already has list/detail request counters and uses the shared side panel, but its canonical severity, workflow, SLA, UTC occurrence filters and mutations cannot serve as native enum/date mappings. Reuse layout components and owner techniques, not those semantics. Warranty's fixed-device `root.isConnected` check alone is insufficient for a filterable page/detail owner.

## Reuse versus required new work

| Existing module | Reuse / boundary |
| --- | --- |
| `integration.py` optional reader Protocol pattern; `IntegrationPlugin.namespace/evidence_ids`; `domain.py` `Source` | Existing provenance and optional-reader conventions. No `source_model.py` or `source_model` symbol was found in the inspected source/docs search. The concrete source abstractions are these models, `Sample` and namespace/evidence/binding fields. A new observation discriminator should not be forced into canonical `Sample` or its `Source` quality/selection logic. |
| `app.py` `vendor_read_context`; `security.py`; `transport_guard.py`; `storage.py` object revisions | Reuse current session/CSRF/site/device/integration/credential/binding and ABA fences. Extract/share the read context if adding a separate route installer; do not implement a weaker second scope checker. |
| `adapters/cloud.py`, `GoodWePlus.read/http`, `budgets.py`, warranty/history permit pattern | Reuse allowed-host transport, authentication owner, no retry-on-unknown, bounded response size, cooldown and account/device budgets. Needs new exact **read-only page/detail** allowlist and operation-specific single-use permits after Darwin's contract is reviewed. No confirm/star/delete/export siblings. |
| `vendor_clock.py`, `device_charts.py`, `vendor_control_history.py` | Reuse strict bounds, calendar validation, safe aware-clock utilities and page consistency patterns. Do not reuse verbatim issue-time/native status strings, chart units, or assumed alarm clock meanings. |
| `data_policy.py` `DisplayCache` | Existing bounded RAM implementation could support a separately scoped future cache. Minimal design returns directly and needs no Store cache kind. Adding a new arbitrary Store kind would persist it; even adding a volatile kind would persist under LOCAL_ARCHIVE. Neither is compatible with an unconditional no-private-retention contract. |
| `incident-center.js`, `side-panel.js`, `vendor-control-history.js`, `equipment-labels.js`, shared `app.css` | Reuse navigation/layout, local context-qualified device names, side-panel lifecycle and page generations. Needs a distinct native observation owner and controls; no incident action buttons or unreviewed vendor text. |
| `AlarmObservation`, `collect_alarms`, `IncidentService.apply_alarm`, `incident_api.py` | Leave canonical ingestion/workflow unchanged. `apply_alarm` writes alarm receipts, alarm-source state, correlation and append-only incident events/SLA consequences. Its 30-day receipt compaction is not a retention exemption for a raw observation. Empty pages cannot call recovery. |

Required new implementation seams: shared observation DTO/query/optional Protocol; qualified adapter parser plus page/detail permit paths; separate non-persisting API projections; one shared native page/detail UI owner. Future contract checks should cover bad/duplicate/cross-device rows, identity/session/ABA loss around awaits, query/date/DST boundaries, page/detail selection movement, no retries after rate/backoff, malformed/error/empty distinctions, stale UI replies and **zero durable writes**. These are required checks for the future coding slice, not tests executed by this audit.

## Readiness handoff to main and Darwin

- **Ready now:** existing guard/budget/optional-reader/UI-component foundations and the direct-response no-retention architecture. Scope this first reader to a discovered, authorized device.
- **Darwin must return before production I/O:** exact page/detail request keys and scalar types, committed regional alarm namespace, page-size/pagination shape, null/duplicate/error shapes, row/detail device identity binding, date-basis encoding/timezone and any supported status mapping. If detail binding remains unproved, ship no detail call; a qualified page can remain a separate partial capability.
- **Main must choose before coding:** accept the conservative first-query bounds and two-request detail verification design, or supply an equally reviewable page-selection authority design. Plant/fleet fan-out and private text projection are not implied by this first slice. Reusing `/alerts` or adding native rows to incidents would change the approved semantics/retention and is not a shortcut.

No new alarm wire contract, canonical decoder, mutation, field acceptance or runtime readiness is claimed. This note identifies implementation seams and hard evidence gates; Darwin's separate result can narrow them without converting unknown fields into guessed semantics.

## Follow-through addendum, 28 October 2026

**A selected-device native alarm page is now evidenced.** The parent observed SEMS+ source and the authorized in-app browser UI, including the page response obtained through that UI. This sidecar records the supplied observation without new browser/network/account access. The earlier repository-only audit remains temporally accurate; its statements that all real-account page fields/date serialization were unresolved no longer describe this selected-device sample. Source/UI observation does not establish SolarOne API/FE operational acceptance.

### Qualified native page request and observed response

The actual native endpoint was `/web/sems/sems-alarm/api/v2/alarm/page`. The selected-device UI supplied the following request shape; this is an observation within the existing account/region, not an alternate-host or generic vendor-proxy contract.

| Request field | Observed selected-device behavior |
| --- | --- |
| `sn` | Exact internally selected inverter serial. No customer serial is recorded here. |
| `timeType` | Numeric `1` in this observed path. The existing action-matrix source maps occurrence/recovery to `1`/`2`; this follow-through does not claim a live `timeType:2` response. |
| `status` | Numeric `0` or `1` for the respective UI selections; the all selection **omits** the field. The action-matrix source maps occurring to `0` and recovered to `1`; these are vendor display states, independent of local incident workflow. |
| `startTime`, `endTime` | Calendar strings `YYYY-MM-DD 00:00:00` and `YYYY-MM-DD 23:59:59` respectively. This qualifies the observed wire spelling/boundaries, not a timezone or backend inclusivity guarantee. |
| `pageIndex`, `pageSize` | Explicit page selection and fixed `pageSize:15`. No all-page crawl is implied. |

One selected-inverter page returned **four rows with `total:4`**. Each recovered row's `devicesn` and `stationId` matched the exact selected device/station binding. This supports row-identity validation for that scoped response; a page filter alone is still insufficient ownership evidence.

| Response observation | Safe interpretation / remaining limit |
| --- | --- |
| Envelope `code:"00000"`, `data:{dataList,size,current,total,extras}` | A successful native page envelope was observed. One page and its reported total do not prove complete fleet inventory, vendor retention, every pagination/error/null shape or detail readiness. `extras` is not a raw public projection. |
| `warningname`, `warningNameEn` | Native label fields are present. Their presence does not approve arbitrary customer/vendor text passthrough or establish a canonical alarm catalogue. |
| `status` was integer `1` in the recovered rows | Consistent with the source/UI recovered selection; preserve the distinction from acknowledged/closed local workflow. This is not a complete vendor status/error enum. |
| `alarmLevel:"Total_FaultLevel_Fault"` | Observed native classification token only; no critical/high/medium/low or canonical severity mapping is established. |
| `happentimes`, `recoverytimes` were 19-character native calendar strings | Preserve the native calendar/timezone qualification boundary. Their shape alone does not supply timezone-aware event instants, acquisition provenance or a proven duration. |
| Singular `happentime`/`recoverytime` fields were 13 digits | **Not interpreted.** No epoch unit, timezone, event meaning, freshness or acquisition clock is inferred from its length. |

No customer device/station/site IDs, native event IDs, labels, event-time values or raw response bodies are copied into this note. Only schema, fixed protocol literals, row count and scope-equality facts are recorded.

### Narrowed evidence gates and implementation consolidation

The selected-device page contract now narrows original blocker 5 and the “Darwin must return” handoff: the endpoint, selected-device filter, observed status/date encoding, page size, successful envelope and this sample's row binding are no longer wholly unknown. Detail schema/ownership, unobserved errors/nulls, broader pagination behavior and source timezone remain separate open contracts. No alarm-detail call is claimed or enabled by this observation.

**Selected-device is the only evidenced live filter in this follow-through.** Public source references to plant queries do not establish a tested station-wide request here. Do not invent a station-wide query, omit the selected `sn`, fan out across devices or describe these four rows as plant/fleet coverage. The response's `stationId` is a binding check, not authorization to broaden the request.

The optional `VendorAlarmHistoryReader`, shared observation DTO and qualified GoodWe adapter are being consolidated by Cicero; the parent owns the newly authorized scoped API and FE work. These are coordinated implementation responsibilities and work in progress, not a claim that this documentation sidecar inspected or verified completed code. For the first reader, retain:

- One selected authorized device, one explicit page of at most 15 rows and an inclusive window of at most **31 calendar days** (`end_day - start_day <= 30 days`). This is a local bound, not an observed vendor history limit; a 90-day UI default is not a retention promise.
- The observed calendar-string request encoder for the qualified path. Do not substitute next-day boundaries, epoch milliseconds or host/browser timezone by assumption. Native event clocks remain unqualified until an explicit source-zone contract supports normalization.
- Shared scope/session/revision/transport/budget fences and late-response ownership; exact row device/station matching; a direct bounded observation response with unknown canonical severity and `control_eligible:false`.
- No history persistence, raw payload copies, canonical incident ingestion/correlation, star/favorite, confirm/acknowledge or delete. Native detail/export and other unqualified operations remain outside this page slice. Empty/error pages do not recover or clear an incident.

No new software tests, build, SolarOne API/FE runtime QA or physical acceptance were run by this sidecar. Parent evidence here is SEMS+ source/UI observation only. Implementation and validation are being consolidated; no unrun pass count, completed operational acceptance, physical control result or independent configuration-acquisition proof is asserted. Historical control callback evidence is recorded separately in the [control follow-through](goodwe-cloud-control-delta-2026-10-28.md#follow-through-addendum-28-october-2026) and does not change this alarm reader's authority.
