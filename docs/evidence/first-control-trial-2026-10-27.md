# GW58 — first control trial and application evidence

27 October 2026. Working tree retained on `fix/real-data-engine-integration`.
The user explicitly prioritizes a real, small, reversible GoodWe command and
confirmation that the equipment applied it. Existing login and safe-test
permission persists. This record separates native observations, implementation,
isolated checks and physical results.

## Actual-account observations before the interruption

Supported Codex in-app browser access worked against the existing authenticated
SEMS+ account and local SolarOne. No alternate browser, cookie extraction or
copied credentials were used. The native inverter detail and its explicitly
linked BAT1 page were inspected, including work modes, additional control,
energy-management, battery and immediate-charge settings. No switch, execute,
save, restart, protection or grid setting was submitted.

The native general battery menu declared numeric percentage bounds for
immediate-charge end SOC and power. The scoped SolarOne parameter inspection
completed. A cached SOC reading fell outside its declared bounds and was
flagged in the UI. The exact settings are omitted from the public receipt.
The cache does not establish an uncached restoration baseline or write permission.

Observed native envelopes had `code`, `description`, `traceId`, `data`.
The firmware-scheme read returned descriptors rather than an operating mode
observation. Named work-mode reads returned an exact requested SN and
`items[].functionName/value`; cached numeric reads returned exact-SN
`data.resultValues` plus companion `data`. No ignored field is claimed to be a
terminal device receipt, independent acquisition clock or durable command ID.
Only the inspected fields are recorded here; no raw customer response, browser
headers, token or network archive is retained in the repository.

A current primary-source search also found GoodWe's already-registered
[2024 API overview](https://community.goodwe.com/static/images/2024-08-20597794.pdf)
and [2022 introduction](https://community.goodwe.com/static/images/2022-11-08281223.pdf).
They describe separate official OpenAPI/realtime/batch-control offerings. They do
not define the terminal response or uncached semantics of the observed SEMS+ web
setter/getter. They cannot be transplanted into this account as an order contract.
Existing source records `GOODWE_API_001/002` remain the provenance entries.

## Concrete software defect and the bounded correction

The ordinary command path previously required already-verified physical
acceptance before even previewing the first test. Its per-device acceptance in
turn required a tested write and readback. There was no separate trial workflow.
This is an implementation gap, not an absent user permission.

GW58 adds an explicit commissioning purpose within the existing shared engine;
it does not mark an untested capability VERIFIED. A trusted installed contract
must already supply a reviewed exact definition/compiler, independent correlated
configuration reader and device-reply producer. The bounded trial pins equipment,
connection, identity, operator, scope/revisions, baseline, target, exact compiled
calls and expiry. It allows one small numeric forward attempt and one separately
previewed/confirmed restoration. The normal role, write flag, current authority,
serialization, idempotency, freshness and unknown-outcome gates remain.

A synchronous protocol confirmation and an independent post-dispatch acquisition
must both succeed. Trial readback compares the complete baseline context and the
small changed field exactly; ordinary numeric tolerances cannot mask the delta.
Restoration is available only after verified forward application, a new read
matching the changed state and a new explicit confirmation. No automatic rollback,
write retry, fabricated order ID or physical acceptance promotion is implemented.
Restart does not restore process-local trial authority. An unresolved or claimed
failed trial retains its reservation; physical recovery of claimed trials is
not implemented by this slice and cannot be inferred from a closed flag. The
later unclaimed-only administrative closure is described below.

`hardware-acceptance.md` was corrected: the six electrical tests are a field-test
outline, not implemented automatic certification. Existing forms are manual
attestations; they do not verify instrument logs or digital signatures. Current
execution timeout is90s, and unknown outcomes do not trigger blind30s rollback.

## Verification status

Consolidated engine/configuration/compiler/authority/journal checks initially
produced767passed/3failed/3warnings in48.09s. All three failures were in new test
setup/assertions: two reused the first trial's idempotency key, and the query-plan
assertion required the old primary-key path after the new category+sequence
index was installed. Corrected evidence/journal checks passed91tests/2warnings
in4.06s. The initial failed receipt is retained.54related browser contracts
passed in91.57s. Scoped agent trial checks passed113tests before the final
multi-device policy-reuse follow-through. Do not add overlapping counts or call
these physical acceptance. Final policy-reuse/build/runtime results follow.

## Final software verification

Main completed the policy-reuse follow-through after the delegated worker hit a
usage limit. One reviewed policy shape/compiler/adapter can serve distinct
explicit devices of the same exact identity. Each dynamic policy must bind its
selected device; per-device grants, baselines, dispatch budgets and proofs remain
separate. Cross-device policy/proof borrowing is rejected. No serial-specific
branch or per-serial source definition was introduced.

Final consolidated20-file BE scope: **784passed,3warnings,46.88s**
(`work/gw58/be-final.log`). Configuration inspection includes an intentionally
invalid DTO serializer warning; the two other warnings are dependency
deprecations. Final related UI: **54passed,91.57s**
(`work/gw58/ui-related.log`). New trial Journal API checks also exercise actual
in-memory login, site isolation, readonly projection, explicit downloads, unknown
outcomes and borrowing another trial's evidence. The earlier failures remain in
`be-related.log`/`be-journal-initial.log`, not relabelled as product passes.

Independent review exposed and patches fixed: session revision versus account
revision comparison, rejected session guard consuming a phase before claim,
float rounding rejecting a valid decimal step, command-to-trial evidence
misattribution and scanning unrelated audit categories. The audit category/seq
index preserves existing detail history bounds. Evidence live reads stay bounded;
explicit exports verify the full chain and retrieve bounded matching historical
records, including older trials. No closed flag alone proves restoration.

Ruff,91ES module syntax/import linkage, whitespace and two synchronized
source-registry checks passed. Internal wheel/sdist builds succeeded:
315wheel/800sdist members, all311application source files byte-identical and
zero private runtime/artifact/database paths (`work/gw58/package-check.json`).
No release, deployment, commit or push was performed.

## Native access resumed

The supported IAB became available again on continuation without configuration
changes. Actual inverter detail, the explicitly linked BAT1 page, its immediate
charge menu and the basic-information panel were re-read. ModelGW99.99K-ET-G10
and firmware010101 were directly shown. Native immediate-charge fields advertised
RW and numeric ranges. Cache rows had only the `value` field. There
was no hidden timestamp, terminal status or device transaction key in those
rows. This is an observed response shape, not a guarantee about every endpoint.
The public client renders the per-item refresh control only for RO (and two
special control types), while RW numeric fields expose an execute control.
No execute click was used merely to see whether a write would happen.

Read-only runtime inventory confirmed oneGoodWe/sems_plus connection and no
LAN/HomeAssistant connection, with0commands/0trials. A direct connection is an
optional additional route for independent verification, not a requirement that
the user install HomeAssistant, nor a GoodWe-owned product. Cloud-control
research remains in scope if the installation only has SEMS+.

## Physical result and remaining boundary

**No physical command was sent and no GoodWe acceptance was created.**
Production GoodWe cloud still needs an evidenced independent acquisition/result
producer and reviewed compiler contract. The observed out-of-range baseline
cannot be repaired by guessing. Default runtime remains readonly with no real
trial, role change, sharing grant, telemetry retention change or payload archive.

After the read succeeded, the tool again returned “Local browser use is disabled
in Work settings” before accessing a page. On the user's request, direct Codex
IAB binding, a supported REPL reset and direct current-tab binding were attempted;
all were rejected by the same gate. Opening the Codex app for settings returned
“Computer Use is not allowed to use the app 'com.openai.codex' for safety reasons.”
The purpose-built `open_in_codex` call returned queued, not proof of opening.
User config has none of the three queried browser/computer feature keys set; no
config or protection was altered. This does not establish that SEMS+ rejected the
account or that the user has not already allowed access.

Official [Browser documentation](https://learn.chatgpt.com/docs/browser#browser-use)
locates browser permissions at Settings > Browser > Agent permissions. The docs
and available tools do not establish this intermittent gate's root cause or
provide an agent-callable setting repair. Preserve the existing session and
resume the exact baseline/result inspection when supported access works; do not
repeat unknown writes or bypass the gate with browser profile extraction.

## Loaded runtime and exact next action

Verified the previous84003 listener/command,0commands and0trials, then stopped it
with SIGINT. Port8765 was vacant; a77.5s+ collection gap was checked before
starting one readonly13524/session7241 against the same data directory. No
competing controller was started. Actual check at27Oct19:45:38UTC+07 recorded
collection success19:45:30,5receipts/10rotating devices, no station report error,
0commands/trials/history/payload/report archives and6equipment links. The
2641920-byte main DB and VENDOR_ON_DEMAND policy were retained; the audit index
exists and all23checked static assets match source bytes. These are runtime
health facts, not proof that a command was applied. Raw sample/history storage
was not enabled.

Supported IAB again returned its disabled-setting gate on final native QA. No
new native screenshot is claimed, and no fixture screenshot is substituted.
The25-image GW55 native archive remains unchanged. Existing credentials,
physical-test authorization and sessions are not revoked by this observation.

The next actual control work is to establish an independently reviewable
GoodWe configuration/result contract for one exact safe setter, then install
that reviewed mapping and an actual technical operator context through supported
administrative flows. Do not install fake acceptance or treat the current
Administrator as a physical operator. If only SEMS+ is available, continue with
its actual requested-read/terminal-result contract; an optional LAN/HA route is
not compulsory. Native rows inspected so far do not supply that contract.
Once available, use the shared internal trial API for one explicit baseline →
forward → independent readback → restoration → independent readback, and export
the resulting evidence. Until then the current physical objective remains open.

## Follow-through after final build

The continuation rechecked the final build receipt, byte-matched package source,
Ruff/diff receipt and the single PID13524 listener. Two supported IAB attempts
(tab inventory and the existing native page handle) again failed at the local
browser-use gate before page content; neither is a vendor authentication or
control rejection. No physical command was replayed.

Further inspection of the already-pinned official `index.2f47e142.js` found the
`frpset` / `frpsetresult` MQTT consumer. Its surrounding component starts an
embedded logger web connection using server/HTTP access material and opens that
web page on `Data.Result == "0"`. It does not confirm a numeric inverter setter,
and its status must not be transplanted into the parameter dispatch producer.
No tunnel was opened or MQTT message published. This is a caller-scope finding,
not a claim about every GoodWe result channel.

The current official [SEMS+ product page](https://en.goodwe.com/semsplus-series-smart-energy-management-system)
and [launch article](https://en.goodwe.com/goodwe-unveils-next-generation-sems-see-your-energy-in-a-new-light)
advertise fast monitoring and remote control, but do not define the exact
configuration acquisition or setter terminal-result fields. They establish
product functionality, not the missing machine-readable contract. The download
currently served by [this search result](https://es.goodwe.com/Skippower/downloadFileF?id=3263&mid=60)
is an ESA residential-system manual; the [SEMS+ Classic manual](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS_User-Manual-EN.pdf)
is also a different product surface. Neither is used to infer the observed
ET-G10/SEMS+ web setter's semantics. No new production mapping is enabled.

### Unclaimed trial recovery

The shared internal `cancel_unclaimed` API now handles an unused trial after
expiry/restart without calling any adapter. It checks current administrative
authority, CONTROL scope, exact selected device/site, reservation ownership,
phase flags, complete command/claim history and unresolved device commands in
one transaction. A bounded reason and review references are audited atomically;
they are administrative attestations, not physical evidence. A failed audit
rolls back closure. Repeating cancellation cannot close a replacement trial's
reservation. The older `revoke` path now also checks durable claims.

Any claimed/dispatched/ambiguous state returns `RECOVERY_REQUIRED` and retains
its reservation, including timeout or failed claimed phases. No restoration,
replay, new control authority, acceptance or HTTP endpoint is added. Native
physical recovery for those cases remains open. UI errors for unfinished,
expired, consumed or unconfirmed trials direct the user to the Journal and do
not recommend resending an unknown command; internal error codes are not shown.

Follow-through verification: **440 affected BE tests passed,2 dependency
warnings,16.90s** (`work/gw58/be-recovery.log`), and **26 related UI tests passed,
59.19s** (`work/gw58/ui-recovery.log`). The delegated279-test focused scope
overlaps these receipts and is not added to the total. Coverage includes a real
isolated database close/reopen, stale/revoked/session/VIEW-only authority,
reservation replacement, old claim evidence outside recent history windows,
atomic audit failure, claimed/unknown outcomes retaining locks, and a mounted
blocked preview with no send action. No real account/hardware was used by tests.
Ruff,91 module syntax/linkage and whitespace checks passed. These are software
receipts; the physical objective is still unverified.

The follow-through was loaded after verifying PID13524 and zero actual commands/
trials, graceful SIGINT, a vacant port and a74.8s+ vendor gap. One readonly
PID18949/session94000 serves8765 against the same data directory. The actual
20:08:15UTC+07 check recorded collection success20:08:03,5/10rotating devices,
no report error, zero commands/trials/history/payload/report archives and six
equipment links. Main DB size was2650112bytes; VENDOR_ON_DEMAND remained selected.
All24checked static assets, including the revised error captions, match source.
This reload does not install a GoodWe trial contract, grant or production write
producer. The native IAB gate prevented actual post-reload UI inspection.

The follow-through wheel/sdist build succeeded (`work/gw58/build-recovery.log`):
315/800members,311application source files byte-matched and zero private paths
(`work/gw58/package-check-recovery.json`). It is an internal build, not a release
or deployment. A further user continuation retried the already-authorized native
handle; the same local gate returned before content. Available plugin-permission
tools manage ChatGPT plugin permissions, not this browser-use setting; none was
changed. No physical command, role grant or acceptance was created. The actual
GoodWe objective remains open for the configuration/result contract stated above.
