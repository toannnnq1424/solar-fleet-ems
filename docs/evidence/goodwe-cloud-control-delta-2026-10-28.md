# GoodWe cloud control: bounded public-source delta, 28 October 2026

> Temporal qualification, 28 October 2026: the public-source audit below is preserved as originally scoped. The [follow-through addendum](#follow-through-addendum-28-october-2026) records later authorized SEMS+ observations of historical request/response/callback fields and exact joins; statements about missing evidence in the original audit must not be read as server-wide field absence.

## Finding

**No executable, independently correlated terminal-result plus true configuration-acquisition contract was established for the SEMS+ numeric parameter actions.** Current public callers, the linked current manuals, and the maintained cloud clients inspected below do not close either requirement. This is a negative result for this bounded scope, not a claim that GoodWe's backend lacks those capabilities.

The useful new lead is the **separate backend activity-log drawer**: its table consumes a row `id` and its drawer consumes `operatorDetail`, with server-supplied dictionaries. The drawer does not fetch a result by that ID, and the inspected setter callback does not return/consume a matching ID. Consequently this is a concrete field-inspection lead, **not** an asynchronous receipt contract.

Read `AGENTS.md`, `goodwe-result-contract-followup-2026-10-26.md`, `first-control-trial-2026-10-27.md`, and `configuration-acquisition-2026-10-27.md` first. The shared synchronous receipt/acquisition interfaces already described there remain distinct from an evidenced SEMS+ producer. No implementation change is proposed on the strength of this audit.

Public-source work began at 08:36 UTC; manual/source follow-through continued through 08:53 UTC on 28 October (UTC+07 locally). Repository HEAD was `2e6b893d13aeeb92a7370625546d7e652770c6c1`; the shared working tree was already dirty. Only this evidence file is written by this slice. Main owns native tabs, private data, per-action feature mapping and implementation. No vendor account API request, private browser access, MQTT connection/publication, hardware command, rights change, tests, build or application runtime operation was performed. Public GETs and public Git ref discovery were read-only; downloaded application source was inspected as inert text, never executed.

## Current result/error consumers and the overlooked log detail

The [public SEMS+ root](https://semsplus.goodwe.com/) still references `semsV2.5e067317.js`. The root, loader, numeric-control, device-detail, request-wrapper, reducer and shared-module hashes checked here match the 26 October note. Their JavaScript Last-Modified metadata remains 22 October 2026 08:12:13 UTC. This identifies fetched public assets, not a backend revision or all regions.

The following locators are zero-based UTF-8 byte offsets in the complete hashed assets. Minified symbol names are valid only for these bytes. Endpoint suffixes are source observations; they were not called.

| Current source observation | Concrete implication / missing semantics |
| --- | --- |
| [Request wrapper](https://semsplus.goodwe.com/assets/js/requestSemsPlus.7fa87ba5.js), `x=[...]` at byte 1157, accepts business codes `"00000"`, `"0"`, numeric `0`. For other HTTP-200 business replies it constructs an Error and attaches `code`, `data`, `translationCode`, `rawResponse` (bytes 5297–5335). | Failed business responses can carry structured details that UI messages hide. Those fields are a diagnostic lead; no inspected consumer defines a device-terminal enum inside them. Do not infer that successful replies lack additional ignored fields. |
| Same wrapper, byte 5037 onward: `C0602`, `C0607`, numeric `100002` trigger the logout/cancellation path except cross-login; `A0301` also cancels. HTTP-400 handling uses `translationCode`/`description` to construct a message, rather than preserving the same enriched HTTP-200 error object. | These are client branches, not an official complete server business-error enum. Authentication/cancellation or a translated error message does not prove a setting was never applied. No safe write replay rule follows. |
| [Numeric control](https://semsplus.goodwe.com/assets/js/index.24a8e985.js), setter suffix at byte 85108, sends `waitingForDevice:true` (84999), awaits the helper, discards returned `data`, then dispatches values built from the **submitted request** and shows success. Its catch displays the message and returns false. | No parsed success result, device acknowledgement, order ID, terminal-status validation or independently acquired readback is present in this callback. The flag's name and completed HTTP exchange do not define its backend wait/failure semantics. |
| [Device control history](https://semsplus.goodwe.com/assets/js/index.2f47e142.js), `recordStatus` column at byte 166620, row key at 168103; [helper](https://semsplus.goodwe.com/assets/js/device.c39cb337.js) calls `/address/remote/operator-log/page`. | The history consumer translates `recordStatus`, displays `controlItemLog`/`operatorTime`, and keys rows by device SN plus row index. This component has no row-detail action or setter-ID join. It defines no terminal vocabulary. Unknown extra server fields remain unknown. |
| **Newly followed path:** public [configuration root](https://semsplus.goodwe.com/configure/) → [configure loader](https://semsplus.goodwe.com/assets/js/configure.786fdf76.js) → `log_management` route from [menu](https://semsplus.goodwe.com/assets/js/menu_config_center.0ac9a39e.js) → [activity-log chunk](https://semsplus.goodwe.com/assets/js/index.8c52510b.js). | This is a separate activity log, not the device control-history table above. The current monitoring shell links to `/configure/#/...`; the linked manual's backend log screenshot is consistent with this surface. |
| Activity-log chunk: `/user-log/page` at byte 931; `/user-log/get-log-dictionary` at 4189; `rowKey:"id"` at 6158; detail click uses `V(t)` at 3986 to retain the already-loaded row. Drawer consumes `operatorDetail` at 2519, plus `operatorModel`, `operatorType`, `operatorName`, `operatorTime`. | **There is no separate detail GET in this consumer.** `operatorDetail` is parsed as JSON if possible; keys use `operatorLogKeyMap`, and module/type names use `operatorModelMap`/`operatorTypeMap`. No exact terminal-status or command-correlation field is selected. A stable-looking row `id` is not shown to equal a setter result ID or to support restart-safe lookup by that ID. The dictionaries and account rows were not requested. |

The inspected wrapper does not promote `traceId` or request `traceparent` to a command key. The activity drawer also does not join them. Do not correlate either log by issue time, operator, value similarity or table position.

The adjacent [HEMS transfer helper](https://semsplus.goodwe.com/assets/js/useHemsMqttTransfer.71ead335.js) exposes `Device.Get/GetV2`, `Device.Set/SetV2`, and `Device.GetRealTime/GetRealTimeV2`, but delegates to the shared `/v2/hems/mqtt` HTTP helper (byte 234518 in [shared module](https://semsplus.goodwe.com/assets/js/index.module.6ad0f92a.js)), which unwraps `data`. The inspected helpers do not validate device correlation, a device result, or acquisition provenance. They require the separate HEMS gateway context; no applicability to main's BAT1 numeric setter is established. Likewise the already-documented `frpsetresult` consumer remains an embedded logger-web connection result, not a numeric-setting receipt. No tunnel or transfer was attempted.

## Per-action acquisition boundary

In the numeric-control chunk, the explicit getter suffix occurs at byte 9448. Grouped refresh awaits this getter and selects the exact requested SN under `resultValues`; the group renders separate execute and refresh controls (icons around bytes 47727–47909). The per-item refresh predicate at byte 65647 is narrower: `(RO or control 21/22) and not control 16/31/36`. Numeric RW item renderers expose execute. Thus **a generic claim that every RW item has a device-refresh button would be wrong**, and a grouped refresh must be distinguished from that per-item action. These numeric constants describe frontend branches, not inferred hardware fields.

Both explicit and cache getters feed the reducer that merges values into existing state. The setter feeds that same state optimistically. The public source establishes executable request/value-selection paths; it does not establish that a particular getter reply contains newly acquired device values. The existing 26 October reducer analysis remains applicable without repeating it here.

| Action needed by the control trial | What is concretely missing in this source scope |
| --- | --- |
| Establish a restoration baseline for one exact field/context | A validated requested-read response plus explicit backend semantics guaranteeing an uncached read of that device/field during the exchange, or a bound source acquisition clock. Initial drawer cache values do not supply it. |
| Dispatch one reviewed setter | Defined successful-device and terminal-error payload semantics for that action, or an asynchronous result channel with an exact durable command/result join. `waitingForDevice` is not defined by these sources. |
| Verify after dispatch and after restoration | Independent acquisition after the completed dispatch, with exact field/device/context binding. An optimistic reducer value, a reread without acquisition semantics, or a matching issue-log value cannot satisfy this. |

Main's latest report of the BAT1 SOC drawer is explicitly **initial cache only**: outer `code/description/traceId/data`, with `sn/data/resultValues` inside and five numeric companion address values, without timestamps/status/terminal fields. This is main-reported scope, not a second private inspection by this sidecar, not an independent proof path and not evidence about every endpoint. No hardware address or baseline was guessed from it.

## What the current official manuals actually establish

The [download page](https://en.goodwe.com/download-sems-plus-series) lists the Web manual with date 2025-12-22 and App 2.0 with date 2026-01-14. The linked IDs currently serve **Web V1.2, 2026-09-20, 124 PDF pages**, and **App V1.6, 2026-09-20, 160 PDF pages**. Listing dates are not the served PDF revision. The Web product-page link and download-page link returned identical PDF bytes.

Read both current text extractions supplied by main at `work/gw60-source/semsplus-web-manual.txt` and `semsplus-app-manual.txt`; verified their PDF hashes against the prior public GETs and main's `manual-receipts.json`. After the interrupted REPL lost its source-memory bindings, reused these shared files instead of downloading the large manuals again. Relevant figures were rendered to memory for visual inspection; no screenshot/source artifact was written by this slice.

- [Web manual](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-WEB_User-Manual-EN.pdf): PDF pages 43–45, sections 4.2–4.3, explain device details, control-record access and parameter-setting navigation. PDF pages 68–69, section 9.4, show backend activity-log navigation and a detail icon. PDF page 27 describes a plant scheduling timeline, a different scope from a numeric parameter receipt. None of these sections defines a cache/refresh distinction, wire result schema, command-ID join or terminal-application guarantee.
- [App manual](https://admin.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-APP_User-Manual-EN.pdf): PDF pages 52–59, section 2.2.3, explain remote controls. Figures 19 and 22 (PDF pages 53/56, printed pages 52/55) show the inverter and inverter → BAT1 navigation respectively. They do not define initial-cache versus device-refresh behavior or acknowledgement semantics. Local commissioning is separately introduced in section 3; its behavior is not transferred to cloud actions. The generic communication-failure FAQ (PDF page 102) supplies no protocol result enum.

Full-text searches covered cache, refresh, readback/acquisition, result/record, success/failure, command, timeout and log terms. Refresh hits concern the data wall or device discovery, not a normative configuration-acquisition promise. Parameter-behavior descriptions in the appendices do not specify when a cloud HTTP response proves application. This conclusion is limited to text plus the relevant rendered figures; it does not claim complete OCR of all image-only manual content. The [product page](https://en.goodwe.com/semsplus-series-smart-energy-management-system)'s rapid-remote-command advertising is not a machine-readable receipt or timeout contract.

## Maintained-source cross-check, without repeating the historical client audit

Current public Git refs still resolve HA `master` and stable `11.13.0` to `b728dedbfeb003953b3a74aff63fc44fd40f1a1b`, and `11.13.1-beta.1` to `bb68dae9f2444f1bb582ec97a3c54fc7c479a957`. The current [release feed](https://github.com/TimSoethout/goodwe-sems-home-assistant/releases.atom) still begins with those releases. REST metadata requests returned HTTP 403; source revisions came from successful public Git ref discovery, not inference from that failure.

The overlooked [HA observed OpenAPI file](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/api_examples/openapi.yaml#L273) models setter success only as a generic envelope and explicitly disclaims an official complete contract at its beginning. Its [start/stop sample](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/api_examples/device_start_stop.json) has only `code`/`description` in the two setter response objects. Both files are byte-identical in the prerelease. They supply no terminal device payload, acquisition contract or BAT1 applicability. `hasError` in that schema belongs to a **legacy monitoring response**, not the SEMS+ setter.

The [HA request code](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L314) classifies `GY0429` as rate limit and `100025` as permission denial; its error-message selection also checks `errorMsg`/`translationCode`. This is maintained-client error handling, not an official terminal control enum. The setter still reduces its call to `is not None` (lines 2453–2488). The inspected immediate-charge test at lines 2453–2483 in `tests/test_sems_api.py` checks the mocked outgoing request; it does not validate a device result. These tests were read, never run.

Pinned current [PyGoodwe](https://github.com/yaleman/pygoodwe/blob/dfdb158fca0a254e74ff802f765b84ca9fdbbc37/pygoodwe/sems_plus.py) `dfdb158fca0a254e74ff802f765b84ca9fdbbc37` and [ioBroker](https://github.com/bueste/ioBroker.goodwe-sems/blob/dce125220d15e4cb4d96d25f027b4fb318bb4589/lib/semsApi.js) `dce125220d15e4cb4d96d25f027b4fb318bb4589` source archives were searched for the exact getter/setter, `operator-log`, `recordStatus`, `resultValues` and `waitingForDevice` tokens across their Python/JavaScript/Markdown/JSON files; no matching new consumer was found. Their request/error code supplies no missing result parser. The local `before_project` cloud implementations read here were `pygoodwe-main/pygoodwe/__init__.py` and `ioBroker.goodwe-sems-main/{lib/semsApi.js,lib/errors.js,main.js}`; ioBroker request/main bytes remain equal to the current pin. No LAN client, new integration, installation or project adoption was undertaken.

## Exact negative scope and one next evidence action

This pass covered the current public monitoring/configuration roots and the named caller chains, adjacent HEMS/MQTT helpers, the maintained cloud-client revisions and selected local collection files, both current manuals' complete text and the relevant control/log figures. Searches targeted exact endpoint/result/log terms on GoodWe and original repository sources. It did not inspect authenticated responses, invoke the log dictionaries, click native controls, inspect mobile binaries, probe documentation endpoints, enumerate regional builds or read backend implementation. Lack of a consumed field is not proof of server-side absence.

**One concrete next action:** obtain a written, versioned SEMS+ web contract from GoodWe's SEMS service team through its [official support route](https://en.goodwe.com/semsplus-series-smart-energy-management-system), scoped to the existing cloud account/region and these exact numeric getter/setter actions. Prepared request substance: define whether `waitingForDevice:true` completes only after the addressed device acknowledges application; give terminal-success/error payload fields and partial/timeout behavior; define whether `getDeviceFunctionParameters` reads those fields from that exact device during the request and can return cache; and, if completion is asynchronous, identify the equality mapping between the setter's returned key and queryable result/log ID with the complete terminal vocabulary. This is one narrowly scoped contract request, not a request to adopt another product. No support message was sent and no additional permission is requested here.

Until that evidence or an equivalent independently reviewable contract exists, retain unknown outcomes and unverified acquisition. There is no newly justified `Ack.order_id`, terminal `OrderResult` mapping, synchronous device-reply producer or acquisition policy to install.

## Reproducibility pins

Public asset bodies were fetched without account authorization/cookies. SHA-256 covers the complete delivered body bytes. Existing 26 October pins cover the unchanged base caller chain; the decisive extra/current receipts are below.

| Source | UTC fetch / size | SHA-256 |
| --- | --- | --- |
| `index.24a8e985.js` | 08:36:57 / 242816 | `802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6` |
| `requestSemsPlus.7fa87ba5.js` | 08:36:57 / 6160 | `fa48cf9163f46fa46813f5540c43ac0b4c918b6e22e3c916f4a26f8ed432c9c5` |
| `/configure/` | 08:41:46 / 3609 | `85400fea8972a10eee8e6c71b09c69ff42a5edbf3a2fdad889015ca1907676a1` |
| `configure.786fdf76.js` | 08:41:53 / 10781 | `b940742235662024afd093ec6440bcf4828d4bc2901d48bf554c33845b396cc3` |
| `menu_config_center.0ac9a39e.js` | 08:41:53 / 1141 | `584914d27871cbd234e85eb2c2516c2269c63281248747740ba9e7379c4756d2` |
| `index.8c52510b.js` | 08:42:02 / 6573 | `b94a4ee5c86eac6286ad474733dd811ac446c4d642666e135110d35aa65682a0` |
| `useHemsMqttTransfer.71ead335.js` | 08:38:42 / 2404 | `f7bf3d0e0c5e39db5ea8ddfe103ed94d651f7eb9a26156d70f0fa8251a833d3b` |
| Web manual ID3907, download-page preview link | 08:50:15 / 14856803 | `f5a1c69531538b4cf30c1175238cac6e302c4cceab231e268ab9cd40cbf00332` |
| App manual ID3908, download-page preview link | 08:50:40 / 21041516 | `ecfbbf18dd498bbcd45f9bbca53fa9c529e398f8f26e9281ea0e3e2535e91279` |
| HA stable `api_examples/openapi.yaml` | 22521 | `e1f4d168e1e46c122fdc7fc216197df492b79884ed05342b8abda600a523ce75` |
| HA stable `api_examples/device_start_stop.json` | 2260 | `032784428e772b6491aa67e5508d5bf9c753c7da84817e03b731b0d12d15ac31` |

The local collection file hashes are unchanged from the 26 October note except that `ioBroker.goodwe-sems-main/lib/errors.js` is additionally pinned here: 1276 bytes, `68ae1167070c65ed9fb25af6073aafc3a045b1c6886ad02f4ccdd53038ca833f`. Static inspection/document QA only; no software test, native-account verification or physical acceptance is claimed.

## Follow-through addendum, 28 October 2026

**Historical SEMS+ control-log rows do contain result and correlation fields.** The parent subsequently observed them through the authorized Codex in-app browser (IAB). This documentation sidecar records that supplied observation; it did not repeat browser/account access or make a vendor request. The earlier public-source audit and its negative result remain a record of that earlier, narrower inspection, not the final inventory of authenticated response fields.

### Observed historical row and callback contract

The device `/address/remote/operator-log/page` response included row fields `id`, `operatorTime`, `recordStatus`, `channel`, `requestId`, `batchId`, `req`, `resp`, `callbackReq` and `controlItemLog`. In the observed rows, `req` was a JSON **string**, while `resp` and `callbackReq` were already-decoded **objects**. A subsequent type-only inspection of five retained in-memory rows confirmed this distinction; no customer values were exported. This evidence comes from the device control history, independently of the separate backend activity-log drawer discussed above.

| Historical action family | Observed fields and exact correlation | Limit of the observation |
| --- | --- | --- |
| Named controls | Decoded `req` included `function_name`, `data`, `sn`, `plant_id`, `device_name`, `control_item_logs`, `control_item_log`, `waiting_for_device`. Decoded `resp` contained `code:0`, `msg:"SUCCESS"`, `requestId`; decoded `callbackReq` contained `batchId`, `requestId`, `rspCode:0`, `rspMsg:"Success"`, `sn`. Equality was observed for `row.requestId == resp.requestId == callbackReq.requestId` and `row.batchId == callbackReq.batchId`; the available serial and plant-scope fields matched the exact selected device/plant binding. | A historical response/callback association is evidenced. No current SolarOne dispatch was correlated by this observation, and the success strings alone do not define physical application or all terminal outcomes. |
| Numeric controls | Decoded `req` included numeric-map fields such as `addr_func_map`, `address_map`, `bit_addresses`. Decoded `resp` had `code:0`, `msg:"op_success"` and **no `requestId`**. Decoded `callbackReq` included `requestId`, `batchId`, `sn`, `rspCode:0`, `rspCodes`, `data`, `resultValues`. The row/callback request and batch joins matched, with exact selected serial/plant scope matching. | The numeric response does not supply the named-response request-ID join. Its callback fields are observable diagnostics, not an inferred fresh configuration read or complete per-field success/error contract. |

Only field names, fixed protocol literals and equality relationships are recorded here. Customer serials, request/batch/row IDs, plant/site IDs, register addresses, submitted settings and returned customer values are omitted. No join is inferred from issue time, operator, row position or similar values.

### Correction and remaining control gates

Any earlier reading of “no result fields,” “no identifiers” or “no correlation” as a statement about all SEMS+ responses is superseded by the concrete historical rows above. The original statements that the inspected public setter callback discards data and that its UI consumer does not perform these joins remain valid observations of that consumer. The separate activity-log drawer is no longer the only concrete field-inspection lead.

The following requirements remain unestablished by this follow-through:

- A **current named dispatch** and its returned identifier/result correlated to the exact new command. These were historical commands; no SolarOne command dispatch or first-control trial was performed.
- An independent fresh read/acquisition contract for the exact device, field and context after dispatch and restoration. `operatorTime`, callback presence and `resultValues` do not establish an acquisition clock or uncached-read semantics.
- Reviewed terminal error/timeout/partial-result enums and the meaning of `recordStatus`, `rspCode` and per-item `rspCodes` beyond the captured literals. Observed zero/success cases do not establish every outcome or a safe replay rule.
- Commissioned capability, verified physical application and restoration, or GoodWe hardware acceptance. None is claimed.

### Implementation follow-through being consolidated

The coordinated implementation is being consolidated around an optional `VendorCallbackEvidence` in `vendor_control_history.py` and a qualified GoodWe adapter **diagnostic projection only**. This records the evidenced historical callback relationships without promoting them to `Ack.order_id`, a terminal `OrderResult`, an independent acquisition producer or control eligibility. The schema is not permission to expose raw `req`/`resp`/`callbackReq` or customer identifiers/values.

This is the supplied implementation status, not an independently verified code/test receipt from this sidecar. No tests, build, SolarOne runtime/API/FE QA, new vendor request or physical trial were run here; no pass count or operational acceptance is asserted. The remaining contract request should now target current-dispatch correlation, acquisition and terminal/error semantics using these historical fields as evidence, rather than asserting that the fields do not exist.
