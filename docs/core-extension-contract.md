# Core extension contract — updated 25 October 2026

GW49 composes reviewed GoodWe numeric and V3 TOU-switch compiler families through
the same DefinitionPinnedCompiler contract. A pinned candidate definition is
reusable across serials; it is not active acceptance or a fresh-readback producer.
New command forms require explicit input rather than implicit defaults; restored
drafts preserve actual values. The shared status dial separates reported duration,
elapsed gaps and future calendar time without introducing another vendor reader.
Explicit DONGLE downlinks now reuse the same RelationshipObservation, atomic
discovery and qualified forest; source type groups are not devices. Duplicate
same-parent battery relations preserve their original port; conflicting identity
or parent rolls back. No electrical topology/control grant is inferred.

Own battery comparison/catalog/export and inventory/diagram displays now consume
existing qualified DeviceReport battery fields with per-child expiry; no parent
fallback, interpolation or new vendor reader. Family-aware shortcuts and compact
inventory actions share one UI owner across vendors. Nested schema captions change
presentation only; exact native JSON keys/types and command gates are preserved.

GW48 adds optional ModeSettingsReader/ModeSettingsReport: finite configured mode
flags and independent typed TOU/demand slots, separate from actual operating mode,
firmware scheme and engine Configuration. A provider owns its field/code/unit/
calendar mapping. Shared request/context/CSRF/output fences and local display
expiry apply; no command authority or history persistence. EquipmentRelationships
also projects one bounded scoped forest through existing System diagram. Shared
comparison exports rerun the same qualified local query and revalidate after
serialization, using existing CSV/Excel helpers without a new vendor transport.

GW47 adds optional OperatingModeReader/OperatingModeReport for a finite reported
operating state, separate from firmware scheme, editable mode flags and accepted
Configuration. Providers declare supported equipment types and map source codes
inside their adapter. Shared POST/context guards, explicit UI reads and a bounded
display receipt never promote it to canonical telemetry or command readback.

GW46 adds optional `DeviceObservation.relationship: RelationshipObservation`:
an explicit parent serial, optional reported port and evidence IDs. Adapters
translate their native relation contract; core atomically qualifies same-site,
primary-account, acyclic associations after the complete discovery. It does not
infer links from serial/alias/ordinal or turn them into electrical topology.
`EquipmentRelationships` projects only matching current binding/credential/
identity contexts through the existing authorized device detail. Optional
DeviceReport battery SOC/signed reported kW remain monitoring-only and retain
each child's own receipt. Qualified descendants are bounded to200 visited nodes/
depth3 using one structural index per read; UI only flattens explicit battery-bank
children, without aggregating or allocating bank readings. Other adapters can emit the same DTO without adding
vendor branches to the controller or UI. No relation or port grants a command
capability, control batIndex, accepted model or verified source acquisition time.

[Documentation index](README.md) · [Implementation status](implementation-status.md) · [Multi-vendor contracts](multivendor-contracts.md)

Controller and command engine dispatch through `IntegrationRegistry`. Integration names, HTTP paths, credential transformations and response dialects belong to `adapters/`. Core accepts `PlantObservation`, `DeviceObservation`, `MeasurementObservation` and universal intents. `adapters/plugins.py` is the composition root.

## Adding an ecosystem

1. Implement a bounded authenticated transport and synthetic contract tests. The transport must allowlist network addresses; the application API is not a proxy.
2. Register an `IntegrationPlugin` with factory, observation decoders, namespace, provenance, credential contract and registration manifest. Common onboarding and provider discovery consume this manifest.
3. Supply feature declarations and translated native groups. Device UI checks these declarations without branching on vendor names. Empty groups are visibly unavailable, not fabricated support.
4. Supply a compiler only for reviewed intent semantics. The engine still checks commissioned capability, identity, ranges, role, fresh pre-read, preview digest, idempotency and post-write readback. Registration never unlocks control.
5. Supply code-reviewed `CommissionedTelemetryProfile` instances after hardware acceptance. Exact identity includes inverter, logger, firmware, protocol, account, privilege and region. Duplicate matches fail closed; native readings remain alongside canonical copies.

`tests/test_extension_data_stream.py` registers a synthetic tenth ecosystem with a different response shape, discovers and polls it, and exercises onboarding without changing core. That fixture is not a shipping adapter. Candidate Deye mappings now live in `adapters/deye_control.py`; shared budgets live in `budgets.py`.

Eight cloud read integrations are now registered, including GoodWe Classic SEMS, Sungrow, Huawei, Growatt and Eybond/SmartESS. Their exact supported contracts and outstanding work differ; see the [adapter audit](vendor-adapter-audit-2026-09-23.md) and subsequent [Eybond connector](eybond-read-integration.md). Deye has candidate intent mappings. GoodWe now registers a numeric compiler with an empty production mapping set; it requires a reviewed definition/address digest and separate active device acceptance, and does not yet provide commissioned configuration/result/readback. A read integration does not supply these contracts. Bluesun remains a brand with model-specific transport profiles.

`DefinitionPinnedCompiler` is an optional vendor-neutral compiler extension. Its
definition digest must equal the exact active definition resolved for the device
and intent before compilation. `ControlDefinition.compilation_digest` pins an
adapter's wire map inside the acceptance digest; changing an address/function
invalidates that pin. Legacy compiler callables remain compatible. GoodWe uses
this for separate immediate-charge end-SOC and power-percent semantics, never
reserve SOC, charge current or general power limits. No UI request supplies
native addresses or installs a mapping. Inventory routing is a composition-time
callback; the sender independently rechecks the discovered route. This code is
not a fresh-readback proof or authorization to dispatch.

## Reusable control contracts

The engine's post-result verification allows up to four bounded readback
observations for propagation delay, without repeating `send`. All reads retain
device freshness, authority and transport-budget gates; unknown freshness and
transport errors fail closed. The existing overall execution timeout includes
these reads and their increasing delays. Each dispatched call requires either a
real successful vendor order or a strictly validated `SynchronousReceipt` from a
reviewed protocol adapter. A synchronous receipt pins the call digest, online
reply and dispatch/confirmation interval; its controller `confirmed_at` is not a
device measurement clock. It skips fake cloud-order polling, never independent
fresh readback. Mixed steps retain actual order IDs. Persisted per-call receipts
are command audit, not authorization or retry tokens. GoodWe cloud currently has
no accepted receipt producer; HTTP success and `waitingForDevice` do not supply
one. See [GW-42](evidence/goodwe-control-integration-2026-10-24.md).

Execution checks readback after completion of the last send. Reconciliation of
TIMEOUT requires complete dispatch evidence and configuration newer than the
recorded unknown-outcome boundary, never merely the earlier preview time. Both
paths use typed, finite observations and the same semantic/tolerance comparison.
Partial or altered receipts retain quarantine. Optional journal counts must not
break display of legacy plans or coerce those plans into accepted proof. A direct
transaction-acquisition proof without device time remains a future separately
reviewed configuration contract; this synchronous dispatch type does not add it.

`IntegrationPlugin.control_definitions` registers versioned `ControlDefinition`
objects once per exact compatibility identity. These contain intent semantics,
ranges, units, roles and readback fields, not a serial number or device grant.
`control_bindings` contains `ControlBinding` records pointing to a definition ID,
version and SHA-256 content digest plus the independently reviewed acceptance
for the exact device/connection/vendor ID. Binding is data, not a new compiler
or adapter implementation for each inverter. A definition alone grants nothing.

Registration is atomic with the existing plugin registry. Legacy
`control_profiles` remain supported and identical contracts are interned;
public profile IDs/versions remain stable. Lookup uses the exact device tuple
index, then compares all identity fields; it does not scan the whole fleet.
No wildcard matching or automatic acceptance migration is introduced.

Use `profiles.revoke(binding_id)` to revoke one acceptance and
`profiles.revoke_definition(definition_id, version)` to disable a defective
shared contract for all its bindings. Existing engine revalidation rejects
revoked definitions even after a preview has been issued. Definition changes
require a new version and matching digest; old bindings remain pinned. Input
snapshots and returned compatibility views cannot mutate registered contracts.
These are composition-time APIs, not a new administrative HTTP grant endpoint.

See [CTL-29 evidence](evidence/reusable-control-contracts-2026-10-19.md).
The 10,000-binding synthetic lookup check is not production fleet acceptance,
nor does this architecture implement the missing GoodWe cloud write transport.

## Data workspace

Collection policies have optimistic revisions, versions, bounded intervals and per-cycle caps. The controller checks due work every 15 seconds; the configured account interval and stricter adapter minimum still apply. They do not change equipment sample configuration.

Mapping drafts pin identity and binding. UI supports observed-channel selection, units, direction, canonical target, evidence IDs, edits, simulation, versions and independent engineering review. Simulation never stores canonical samples or sends commands. Review does not install a profile. Firmware changes and revoked bindings reject simulation. Directional power, units, SOC bounds and signed temperatures are explicit. See the [mapping workflow and validation](mapping-validation-2026-09-25.md).

UI separates fresh channels from verified channels. Fresh native telemetry does not become EMS input merely because it arrived recently.

## Realtime delivery

`/api/stream` is a read-only WebSocket with Host/Origin checks, existing session cookie, site filtering, four connections per user / 64 per process, and session/scope revalidation. Revocation closes the stream. It accepts no device commands.

SQLite retains up to 20,000 invalidations atomically with entity updates. Cursor gaps/excessive catch-up request a reset. Events contain only topic/site identifiers. A five-second send deadline disconnects slow consumers; clients reconnect with capped backoff. UI refreshes fleet/device monitoring while preserving open forms; management workspaces refresh explicitly.

This feed reduces ingestion-to-UI delay. It does not change cloud freshness, stream every detailed chart, increase equipment polling speed or establish a production fleet SLA. Clustering and production time-series storage remain outstanding.

Mounted device summaries, native parameters, plant energy cards and power-flow
views consume scoped reading invalidations even while their read-only filters
have focus. They keep the control nodes and selected scope mounted; telemetry
events never refresh command inputs or extend a preview deadline. A reconnect
or reset re-reads the authorized local snapshot. Source measurement time,
SolarOne receipt time and display refresh time remain distinct.

WebSocket callbacks are fenced by both connection instance and lifecycle
generation. Late callbacks cannot update a restarted feed or its cursor. Backoff
is capped at30 seconds, with a single online/visibility wakeup and no automatic
retry after a session-policy rejection. Packet/cursor validation preserves an
explicit server reset; login/logout retires the old feed. The ready handshake
also refreshes the local fleet through the existing form-aware render guard.

The optional vendor-neutral `DeviceChartCatalog.refresh_interval_seconds`
advertises a **local read cadence**, with a minimum of 60 seconds and the account
collection policy applied by the API. Missing metadata means manual chart
refresh. Once explicitly opened, a current day/week/month chart refreshes within
that cadence, coalesces in-flight updates, preserves filters/hidden series/table
mode, and retires on unmount or loss of authority. Past periods stay manual.
The SEMS+ adapter caches current-period chart reads for 60 seconds and completed
periods for 300 seconds; discovery identity fences and vendor request budgets
remain in effect. This is neither a manufacturer acquisition SLA nor permission
to interpolate missing points, relabel repeated source times, archive history,
or use monitoring charts for control.

## Explicit first commissioning trial

`ControlTrials` is an opt-in internal service passed to `CommandEngine` at
composition time. Ordinary `preview`/`confirm` still require accepted capability
profiles and cannot execute a commissioning plan. No HTTP trial-grant endpoint
or production GoodWe trial contract is installed by default.

A reviewed `TrialContract` supplies one exact `ControlDefinition`, a
`DefinitionPinnedCompiler`, the actual adapter and reviewed uncached-acquisition
policy shape, and a bounded numeric delta no larger than its reviewed step.
Definitions and protocol implementations are reusable; the issued short-lived
grant binds the actual equipment, account authority, scope/revisions, baseline,
target and both compiled calls. It is authority for a bounded experiment, not
an `AcceptanceRecord` or a VERIFIED capability.

Trusted callers use `issue_trial` after a fresh independent baseline read,
`preview_trial(... purpose=COMMISSIONING_FORWARD)` and `confirm_trial` with the
existing plan digest/idempotency key. A separately previewed and confirmed
`COMMISSIONING_RESTORE` is eligible only after verified forward application and
a new read matching the changed configuration. Callers with a login session
must pass the same session revalidation/execution guard as ordinary commands;
account authority excludes the session revision but retains the private CONTROL
scope. Failed session guards run before command/phase claim as well as in the
execution path. Decimal bounds preserve valid small steps without epsilon.

Both phases use the shared per-device lock, guarded dispatch, a validated
synchronous protocol receipt and independent post-dispatch acquired readback.
The full baseline context must match except for the exact intended delta;
ordinary tolerances cannot erase it. No HTTP success, echoed value, cloud Ack,
normal reconciliation hook or persisted closed flag produces trial success.
No automatic retry/rollback occurs. Claimed failed/expired/restarted trials keep
the device reserved; their physical reconciliation remains unimplemented.

`ControlTrials.cancel_unclaimed` is a separate, internal administrative closure
for an unused grant, including after expiry/restart. It requires a current
Administrator, CONTROL access to the explicitly selected site/device, a bounded
reason and 1–8 review references; session callers supply revalidation. Within one
transaction it checks reservation ownership, both phase budgets, all-history
command/claim evidence and unresolved commands, then audits its decision. Only a
proven-unclaimed grant can release its own reservation. A claimed, ambiguous or
incomplete state returns `RECOVERY_REQUIRED` without releasing it. References
are attestations, not device proof; closure does not mean restoration, revive
authority, change command status or register acceptance. No HTTP recovery route
is installed. The issuing-process `revoke` path applies the same durable-claim
checks.

`commissioning_evidence.trial_evidence` projects a scoped, sanitized audit summary
for the existing Journal. It checks command/plan/trial linkage, receipts,
acquisition summaries, ordering and restoration. The live window is bounded;
unknown or older records remain unknown. The explicit JSON download at
`GET /api/journal/commands/{id}/trial-evidence` first verifies the full audit chain
and then reads bounded matching historical events. It exposes no native values,
identities, raw calls or reusable acquisition authority. A valid chain and a
completed trial do not automatically create physical acceptance. See
[GW58 evidence](evidence/first-control-trial-2026-10-27.md).

## Read-only SOC setting observations

`SettingObservation` includes `charge_soc_upper`, `ongrid_soc_lower` and
`offgrid_soc_lower` alongside the immediate-charge observations. They are finite
numeric display values with explicit units/source states; they are not reserve
SOC aliases, engine Configuration or writable capability constraints.
`range_dependency` is `unknown`, `none` or `other_setting`, defaulting to unknown.
A dependent outer `declared_range` remains display metadata; references are not
resolved or converted into a safe write range. Providers own their metadata
mapping; the shared UI never derives a capability from it. GoodWe discovers the
exact selected menu addresses/IDs and reads only unambiguous whole-address
values. No new network call per field, serial-specific branches or write mapping
is introduced. See [GW59 evidence](evidence/goodwe-soc-observations-2026-10-27.md).
