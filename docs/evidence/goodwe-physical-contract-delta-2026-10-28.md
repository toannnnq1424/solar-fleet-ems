# GW61 — current SEMS+ physical-contract source delta

28 October 2026. Bounded SOURCE sidecar; public source inspection only.

## Concrete findings

1. **A native category refresh can still be a cache read.** The section-header
   refresh icon, category-refresh callback and category expansion use
   `fetchDeviceCachedValue`, not `getDeviceFunctionParameters`. The grouped item
   refresh uses the latter. This distinction matters to the parent's next native
   acquisition observation.
2. **The overlooked scene execution log has a real result consumer and status
   vocabulary.** It consumes `/v1/ems/execute/log/list`, including task and
   recovery-task results. Its statuses belong to the EMS scene workflow; this
   caller supplies no equality join to the direct numeric/named setter.
3. **The actual device MQTT hook does not supply the missing direct-command
   result consumer.** The inspected device subscriptions serve second-data
   telemetry, charger events and embedded-web tunnel setup. The connection
   pool's publish Promise resolves from the MQTT library callback, without
   waiting for a correlated device application result.
4. The original `haids3/sems-plus-client` supplies a concrete `P0215` error
   branch and claims device confirmation for writes. Its implementation and
   fixtures still accept envelope success with null data; its named getter
   strips response scope/metadata, and its numeric getter explicitly uses cache.
   These are useful parser/error leads, not a validated acceptance producer.

**No true current-dispatch terminal-result plus uncached-acquisition producer
was established in these exact paths.** This conclusion concerns the inspected
consumers, not all SEMS+ server capabilities. Historical callback fields remain
positive evidence, as recorded in the [GW60 addendum](goodwe-cloud-control-delta-2026-10-28.md#follow-through-addendum-28-october-2026).

## Scope and applicability

Read `AGENTS.md`, the scoped architecture/status material, the GW60 cloud-control
delta and integration note, the 26 October result follow-up, and the
[configuration-acquisition contract](configuration-acquisition-2026-10-27.md).
The parent already owns the GW61 opening handoff, native reads and integration.
This sidecar writes only this file. Repository HEAD is
`2e6b893d13aeeb92a7370625546d7e652770c6c1`; the shared tree is dirty.

Public GET inspection ran at 13:11–13:12 UTC and, after the interruption, resumed
at 14:13–14:15 UTC. Tools worked after resumption; source-memory bindings had
been lost and were reconstructed from the existing pins and a targeted refetch.
No agents/chats were spawned. No customer browser/session, credentials, vendor
account endpoint, MQTT connection/publication, application runtime, database,
test/build or hardware action was used. Public source remained inert text in
memory; none was executed, copied into application code or saved as another
source artifact. No protocol, registry, capability or control gate changed.

The public root still selects `semsV2.5e067317.js`; `/configure/` still selects
`configure.786fdf76.js`. The control, device-detail and shared-module bodies
refetched at 14:15:44 UTC equal the existing `work/gw45-source` / `work/gw60-source`
copies byte for byte. Asset Last-Modified remains 22 October 2026 08:12:13 GMT.
This identifies this public frontend build, not a backend revision, another
region or an accepted inverter/logger/firmware profile.

## Exact getter and refresh behavior

Locators below are **zero-based UTF-8 byte offsets in the complete pinned
assets**, not line numbers or JavaScript character indices. Minified symbols
apply only to these bodies. Endpoint suffixes were read from source, never
invoked. Preserve the existing account/region transport binding: the
[namespace module](https://semsplus.goodwe.com/assets/js/user.e67670c1.js) derives
the remote namespaces from `semsAdminPrefix`.

| Supported source observation | Practical implication; inference explicitly limited |
| --- | --- |
| [Control chunk](https://semsplus.goodwe.com/assets/js/index.24a8e985.js), `ys` cache helper, suffix at byte 22437: POSTs `sn` plus `bs(...)`'s `addresses`/`addrFuncMap`, unwraps `data`, selects `resultValues[sn]`. | This is the named cache path even when a refresh icon initiated it. No source acquisition follows from the icon or HTTP completion. |
| Same chunk: header click at 87328, category callbacks at 87680/87961, expansion at 88932; `H` is the cache helper selected at 84528. Nested-category header/expansion uses the same helper around 78818 onward. | Identify the actual action and request body during native inspection; “clicked Refresh” alone is ambiguous. Initial drawer loading also calls the cache helper, around 89468 onward. |
| Same chunk: `_n` at 9414; grouped requested read at 42298 sends `sn`, `addresses`, `bitAddresses`, `addrFuncMap`; per-item `useApi(_n)` at 62173 builds the requested item/relation set. Both select `data.resultValues[requested_sn]` after helper unwrapping. | A distinct explicit requested-read transport exists. These inspected builders add no `waitingForDevice`, no-cache or device-wait option. That does **not** establish the backend default or prove that other options are unsupported. Do not invent an option. |
| Same chunk: named `yn` helper at 10118 POSTs `/v1/remote/get`. Its mode/Backup/delay/SOC/TOU consumers supply `sn` plus a `functionName` array and select `data.items[].value`, sometimes by array position. | Named and numeric replies require separate parsers. The inspected named consumers do not validate an echoed device identity, requested-name completeness, acquisition time or terminal callback. The caller shape does not establish fresh device acquisition. |

The grouped and per-item requested reads are the already-evidenced executable
paths; this delta adds their **action-level distinction from category cache
refresh**. The existing optimistic setter/reducer analysis is not repeated.
Absence of parsed clocks or callback fields in a consumer does not establish
that the server never returns extra fields.

## Overlooked result route: station scene execution log

The [menu](https://semsplus.goodwe.com/assets/js/menu_sems.70745fe3.js) exports
`scene_log`; the shell maps
`/station_monitor/station_detail/scene_log` to
[index.3eb353c8.js](https://semsplus.goodwe.com/assets/js/index.3eb353c8.js)
(shell lazy declaration at byte 81809; route at 85195).

- [workshop.24cada9a.js](https://semsplus.goodwe.com/assets/js/workshop.24cada9a.js),
  byte 925, defines POST `/v1/ems/execute/log/list` and unwraps `data`.
  The log page filters the plant and optional scene name/status/time, keys rows
  by `id`, and displays `recordStatus`, `startDate`, `durationSeconds`,
  `taskSuccess` and `taskFail`.
- Its detail click retains the loaded row (byte 7290); the drawer consumes
  `taskResults` and `recoveryTaskResults`, with each task's `status`, `taskType`
  and `taskConfig`. A separate device-name lookup is display enrichment, not a
  result lookup by dispatch ID.
- [common.4055cd36.js](https://semsplus.goodwe.com/assets/js/common.4055cd36.js),
  byte 14963, defines `SUCCESS`, `FAIL`, `ISSUED_IN_PROGRESS`, `NOT_STARTED`,
  `SKIPPED`; its mapper at byte 15618 supplies success, failure,
  processing, not-started, skipped and unknown display labels. These are
  **frontend scene status mappings**, not a complete server transition/error
  contract or the numeric `rspCodes` vocabulary.
- [Scene editor/execution consumer](https://semsplus.goodwe.com/assets/js/index.60a474de.js),
  byte 69757, awaits the workshop manual-execution helper with `sceneCode` and
  optional `confirm`, discards its data and shows a success message. Its log
  navigation filters by reusable `sceneCode`, not a returned unique execution
  ID. The helper's source suffix is `/v1/ems/execute/manual`.

**Applicability:** this supplies a concrete separate result surface worth
recognizing, including recovery tasks. No inspected scene consumer joins a
direct `/remote/set` or `setDeviceFunctionParameters` reply's `requestId`/`batchId`
to a scene row. Do not transplant its uppercase statuses into the historical
operator-log parser or create a scene to work around the direct-command
contract. No scene/log endpoint, export, creation or execution was requested.

## Actual MQTT consumers and the SSE boundary

The device-detail source imports
[useMqtt.f4aa6708.js](https://semsplus.goodwe.com/assets/js/useMqtt.f4aa6708.js),
which imports the actual
[connection pool](https://semsplus.goodwe.com/assets/js/useMqttConnectionPool.5e7b7cf1.js).
These were inspected rather than treating the root's debug monitor as a
protocol consumer.

| Source / locator | Supported behavior and limit |
| --- | --- |
| Device detail at 38778 and 366660 | Subscribes to `/goodwe/second-data/device/{sn}`; EV charger also receives `/sems/event/chargingPile/{sn}`. The latter schedules a charger-info refresh. These callers supply no setting request-ID/result join. |
| Device detail at 50630 | Subscribes to `frpset` / `frpsetresult` for an embedded-web tunnel. Its `message.Data.Result` branch opens the tunnel URL. This is connection setup, not inverter parameter application. No tunnel was opened here. |
| Hook's message callback (`C`) | Parses outer JSON, then a JSON string in `message`/`msg`, stores `{title, topic, message}`, and indexes the message map by `sn` by default. A serial-indexed latest message is not a durable command result. |
| Connection pool at 309320 / 311102 | Forwards incoming topic/payload to subscription callbacks; publish resolves from the MQTT library's publish callback. There is no `requestId`, `rspCode` or `callbackReq` parser in this application wrapper. A successful publish is not a device application acknowledgement. |

No `EventSource` consumer was found in the selected shell, control, device,
shared-state, MQTT-hook/pool or scene-result paths. This is the exact **SSE
inspection scope**, not an assertion that no SEMS+ module/service uses SSE.
The prior HEMS HTTP-transfer helper remains a separate gateway context; it does
not establish BAT1 direct-setter applicability. No topic, broker or result
route was guessed or probed.

## Original maintained client: error branch and parser semantics

Public `git ls-remote` still pins `haids3/sems-plus-client` main to
`ac7560ee4c629c8ec010afe04129c020cf0fccd5`. Reused the existing pinned
`client.py`/README and inspected its previously overlooked `live.py`,
`errors.py`, `tests/test_client.py` and `tests/test_live.py` at that commit.
No TimSoethout/PyGoodwe/ioBroker broad audit was repeated.

The [client](https://github.com/haids3/sems-plus-client/blob/ac7560ee4c629c8ec010afe04129c020cf0fccd5/src/sems_plus_client/client.py)
defines `P0215` at line 54 and raises `SemsPlusCommandError` at 226–227. It uses
30-second read / 90-second write HTTP timeouts. Its
[error description](https://github.com/haids3/sems-plus-client/blob/ac7560ee4c629c8ec010afe04129c020cf0fccd5/src/sems_plus_client/errors.py)
groups rejection and absent confirmation together. The README's device-confirmation
claim is maintainer evidence; the parser checks envelope codes and returns
`data`, without a device-terminal payload validator.

Its [mocked tests](https://github.com/haids3/sems-plus-client/blob/ac7560ee4c629c8ec010afe04129c020cf0fccd5/tests/test_client.py)
make both setters succeed with null `data`, assert a longer timeout, and test
`P0215`/`op_fail`. The named-get test deliberately retains an unrequested name
and an empty value object while dropping a null value. Thus the helper is a
convenience projection, not strict exact-field acquisition validation. The
numeric-value test exercises the **cache** endpoint. None of these fixtures
establishes an actual server/device result. No upstream tests were executed.

The [live module](https://github.com/haids3/sems-plus-client/blob/ac7560ee4c629c8ec010afe04129c020cf0fccd5/src/sems_plus_client/live.py)
subscribes only to station/device second-data topics. Its parser returns no
message for other topic families; the [test](https://github.com/haids3/sems-plus-client/blob/ac7560ee4c629c8ec010afe04129c020cf0fccd5/tests/test_live.py)
specifically excludes a tunnel-command topic. Its generic callback is telemetry
delivery, not a command callback consumer. No code/dependency was adopted.

## Implementation recommendations for the parent

These are recommendations, **not implemented changes or permission to make an
additional vendor request**.

1. **Qualify the native action precisely.** Attribute every prospective baseline
   to its actual endpoint, exact top/related serial, selected category/item and
   complete field/bit/data-index set. Exclude category cache refresh from
   requested-read evidence. For named reads, retain the complete envelope and
   echoed scope in the guarded parser long enough to validate the exact requested
   names; do not reuse the upstream convenience dictionary as acquisition proof.
   Additional names, duplicates, omissions and malformed values need explicit
   handling instead of first-item selection or defaulting missing bits to zero.
2. **Use historical joins as the current-correlation target.** Named history
   supports equality of row/response/callback `requestId`, row/callback `batchId`
   and exact device/plant. It is a candidate design only until the current
   dispatch supplies the response reference and a current result with those same
   keys. Numeric historical `resp` lacks `requestId`; do not synthesize one or
   correlate by issue time, scene code, row position or matching settings.
3. **Keep error meanings at their evidenced level.** `P0215` is a concrete
   maintained-client business-error lead; neither it nor scene `FAIL` proves a
   write never applied or authorizes resend. Observed historical zero/success
   literals do not define numeric partial-item/timeout behavior. Preserve unknown
   outcomes where the exact current contract is unvalidated.
4. **Only install a producer when its protocol semantics are supported.** The
   existing `AcquisitionPolicy`/`FieldAcquisition` path needs an exact reviewed
   uncached-device contract plus actual per-field request/response correlation
   and transaction bounds. A clock measured around a cache/requested HTTP call
   cannot supply that contract. A `SynchronousReceipt` separately needs a
   validated device result bound to the dispatched call; an asynchronous
   `Ack.order_id`/`OrderResult` needs the current returned equality key and a
   defined terminal vocabulary. No source inspected here justifies installing
   either producer. Independent acquisition after dispatch/restoration remains
   necessary even if a receipt becomes available.

The most actionable new evidence for native work is therefore the **cache versus
requested-refresh action map**, and the most concrete overlooked result route is
the **scene log with explicitly separate applicability**. The unresolved piece
is now narrowly defined: current direct-setter result semantics and whether the
specific explicit getter performs an uncached, exact-device read during its
exchange. No claim of global impossibility or physical acceptance follows.

## Reproducibility pins

SHA-256 covers each complete delivered body. JavaScript locators above refer
to these bytes. All official asset URLs use
`https://semsplus.goodwe.com/assets/js/` plus the filename.

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| `/` (13:11:36 UTC) | 4815 | `557198967ac0d204a0ca55b683b3296dff70a098efa55660b90fe0869847bcd9` |
| `/configure/` (13:11:36 UTC) | 3609 | `85400fea8972a10eee8e6c71b09c69ff42a5edbf3a2fdad889015ca1907676a1` |
| `semsV2.5e067317.js` | 93631 | `5133a8d19ff3d079769d967c1c03fecbf6468f6b80a3d27a6636662c7f5196c9` |
| `configure.786fdf76.js` | 10781 | `b940742235662024afd093ec6440bcf4828d4bc2901d48bf554c33845b396cc3` |
| `menu_sems.70745fe3.js` (existing local artifact) | 19929 | `4646c2de32c6030a5572964bd213974e15e90e6e7bf0e8b5c81264647ef39a86` |
| `index.24a8e985.js` | 242816 | `802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6` |
| `index.2f47e142.js` | 370466 | `bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb` |
| `index.module.6ad0f92a.js` | 286524 | `28e5b1b8d7fb1fb06546e005c1d5bd2fceebfa53d7171ec56faf861591214a64` |
| `user.e67670c1.js` | 7977 | `183a0cde2a3bd70abdd15105a00347f7ec1e87d66d935b3ad8bd2959328386f2` |
| `useMqtt.f4aa6708.js` | 2127 | `9c8e45d62cf240d5b7dc4c56f4f22868ab97ff4f13e0b4f90e0cb6e2c19151c0` |
| `useMqttConnectionPool.5e7b7cf1.js` | 315327 | `6ccf1c67a5541d4da8067731b789f2270a3b33599e4ea203158fb74fca5ec8be` |
| `index.3eb353c8.js` | 11599 | `bf2b8cc7d7e09393980aa61922767caf0e494a5b28f040f58fc1fdba8b769efc` |
| `workshop.24cada9a.js` | 2527 | `2ff20a4fbf0b311b0bca221a6dbe289ab1abdda6c059f5f49792209a003bc380` |
| `common.4055cd36.js` | 18772 | `690a321bd951e77935ece53785e161f4a0b7acb67fdf7bfac20601d96a64abdf` |
| `index.60a474de.js` | 86354 | `293d80ee08c3abe42a714bff310fc7c6dc7ed6ead958ee8fe99fa3f77dbbbab4` |
| haids3 pinned `client.py` (existing local artifact) | 26773 | `a68d608c8a8b4a3d3003218f6f5cab3c2b7be23815769d81d3ff484e1dfefb8e` |
| haids3 pinned `README.md` (existing local artifact) | 3711 | `7f23b3afce72f8c4b61ba72ae2cea6ab99b42a45cdb9b5410cc7354b288507cf` |
| haids3 pinned `src/sems_plus_client/live.py` | 4783 | `ccd98b958e15524a8d19ce61d49e2d847a75e8faacb0c8032ad4c6c32fdcdff7` |
| haids3 pinned `src/sems_plus_client/errors.py` | 1085 | `aec03b488e646329c612f650e207251ea3a9a63697601a85453c53ecf12c3ee7` |
| haids3 pinned `tests/test_client.py` | 17118 | `2689371f107183617d8216066ed3ef7bd15e5b14ac739a536d81a365162c2fc7` |
| haids3 pinned `tests/test_live.py` | 3873 | `3ee683b5369bb1bd510265ac7441a2850cf744dc21fc18b9711a11473a09bab7` |

New scene assets fetched at 14:14:50–14:15:08 UTC; original-client extra files at
14:13:47 UTC; final getter/device/shared/namespace/hook verification at 14:15:44
UTC. The pool was refetched at 14:13:11 UTC with the same pre-interruption hash.
The reused client/README Git blob hashes also match their entries in the pinned
repository tree. Documentation checks found valid SHA-256 lengths, no missing
local evidence links and no trailing whitespace. Static documentation/source QA
only; no software test or native/physical acceptance receipt is claimed.
