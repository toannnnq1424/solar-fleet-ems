# GoodWe result-contract follow-up — 26 October 2026

## Finding and scope

**No new durable device-result correlation or configuration-acquisition freshness contract was found in the specific public sources inspected below.** The official current getter has an executable value-selection path, but its client does not establish that a returned value was acquired from the device during that request. The setter's UI success path does not establish a terminal device result. Neither supplies a new mapping into a verified shared-engine configuration or receipt.

Research window: 2026-10-26T09:40–09:45Z (Asia/Ho_Chi_Minh: 16:40–16:45). Public responses were fetched as inert text into memory, hashed and inspected; downloaded code was never imported, evaluated or executed. The public Git ref lookup below was read-only. No vendor account requests, credentials, cookies, private payloads, browser session, LAN, controller, hardware writes or tests were used. No additional agents were started. Main retains UI, tests, runtime and integration. Only this new file is written; existing dirty files, production, registries and shared checkpoints are outside this slice.

Read repository AGENTS.md and the three requested scoped notes: goodwe-sems-result-research-2026-10-24.md, goodwe-dispatch-2026-10-19.md and goodwe-control-reuse-2026-10-24.md. This is a delta-focused source investigation, not a repetition of their audit/acceptance pages. Repository HEAD at inspection: 2e6b893d13aeeb92a7370625546d7e652770c6c1; local files were dirty, so HEAD alone does not identify their bytes. Local inspection hashes appear below.

## Current official caller chain

The public [root](https://semsplus.goodwe.com/) references semsV2.5e067317.js. That loader's device-page dependency list includes index.2f47e142.js and index.24a8e985.js; the former directly imports the latter. Root, loader, menu, shared module and control chunk match the corresponding existing work/gw45-source bytes where present. This establishes the build served by this public root at fetch time, not every regional build, deployed backend revision or branch. There is no asserted product semantic version or source Git commit for these proprietary assets. The fetched JavaScript Last-Modified headers say 2026-10-22T08:12:13Z; that is asset metadata, not a device clock.

All byte locators below are zero-based offsets in complete UTF-8 response bytes, not minified line columns. Minified local symbols apply only to these hashed files. Endpoint strings are source observations only: none were requested.

| Caller / locator | Literal behavior | Result-contract status |
| --- | --- | --- |
| index.24a8e985.js: _n, byte 9414 | POSTs to the v1 remote namespace plus /address/remote/getDeviceFunctionParameters; returns outer JSON data. | Getter exists; no additional status/clock validation in this helper. |
| Same file: grouped U callback, await at byte 42298 | Builds sn, addresses, bitAddresses and addrFuncMap; awaits _n; selects returned resultValues[sn] and dispatches the shared reducer. | Exact target-map selection, not an acquisition-time guarantee. |
| Same file: cr per-item ke callback, execute:je at byte 62174 and await at 62614 | useApi(_n) receives one declared item/relation group; selects resultValues[topSn]. useApi only wraps loading/state/error/success callbacks. | No new clock, no-cache guarantee, durable result key or independent freshness check from useApi. |
| Same file: ys.fetchDeviceCachedValue, endpoint at byte 22416 | POSTs sn plus selected address/bit/function metadata to /address/remote/get-cache-device-function-parameters and also selects resultValues[sn]. | **The resultValues property occurs on the cache path too.** Its name cannot prove freshness. |
| pageTracking.2ca7e797.js: changeSingleResultAction, byte 67372 | Iterates address rows; retains bitAddress, value and dataIndex; keys values by address_bit_index; merges them into the existing singleResult object. | Drops any other row metadata and the selected-device key. Omitted addresses retain prior state. A displayed/store match can be an older or optimistic value. |
| index.24a8e985.js: wr.Y callback, waitingForDevice at byte 84999 / setter name at 85124 | Sends sn, supplied address/bit maps, waitingForDevice:true, plantId, deviceName and computed virtualSn. Awaits setter data, discards it, then builds rows from the **request** and dispatches the same reducer; shows success and returns true. | Business-envelope success plus optimistic UI update. No emitted order/result identifier or parsed terminal result in this caller. |
| Same file: yn/Cn helpers, bytes 10118/10211 | /v1/remote/get returns data; mode callers select items by functionName/value. /v1/remote/set returns data; inspected Backup/TOU/mode callers await it and update local state or reread. | These adjacent literal mode paths do not add a durable command-to-result link or configuration-acquisition clock. No new acceptance inferred from rereading. |
| device.c39cb337.js: p, byte 1082; index.2f47e142.js: Gh, byte 165699 | History POST /address/remote/operator-log/page; Gh filters plantId/deviceSn and optional operatorTime/operator/channel; renders recordStatus and operatorTime. Row key is deviceSn plus row index. | History display exists, but this caller has no setter-returned key to join it to a command. recordStatus enum/terminal semantics are not defined here. operatorTime is labelled issue_time, not measurement/application time. |

The v1 namespace comes from user.e67670c1.js export C: configured semsAdminPrefix + /sems/sems-remote/api/v1; export n supplies the unversioned remote namespace for /v1/remote/get and /set. These configuration-derived paths must retain the existing regional transport binding; no alternate host or endpoint is inferred here.

[Control and getter source](https://semsplus.goodwe.com/assets/js/index.24a8e985.js), [reducer source](https://semsplus.goodwe.com/assets/js/pageTracking.2ca7e797.js), [device/history caller](https://semsplus.goodwe.com/assets/js/index.2f47e142.js), [history helper](https://semsplus.goodwe.com/assets/js/device.c39cb337.js), [request wrapper](https://semsplus.goodwe.com/assets/js/requestSemsPlus.7fa87ba5.js), [useApi wrapper](https://semsplus.goodwe.com/assets/js/useApi.f575b7be.js), [namespace definitions](https://semsplus.goodwe.com/assets/js/user.e67670c1.js).

The request wrapper accepts HTTP 200 with business codes 00000, string 0 or numeric 0 and resolves the whole business JSON. The endpoint helper then unwraps data, before the UI selects resultValues[sn]. Thus the literal wire **selection** is outer.data.resultValues[requested_sn], not outer.resultValues or a generic legacy sn/data fallback. This source shows what the caller consumes; it is not a captured vendor response schema. It does not prove every reply contains that map, forbid extra fields, establish every row's scalar type or prove the server omits timestamps/identifiers ignored by the client.

Request-wrapper U() at byte 1592 makes a new random traceparent using crypto.getRandomValues; the interceptor adds it per request. This is client tracing, with no observed result/history join. Token timestamp and X-Signature are authentication/request material. HTTP completion, UI refresh completion, setTimeout delays and asset Last-Modified are not device acquisition. Even successful transport-level association of an HTTP response with this POST cannot alone prove that the backend fetched the configuration from the intended inverter after that request began.

## Three separate missing contracts

| Requirement | Observed fact | Exact unresolved part |
| --- | --- | --- |
| Durable command/result correlation | A setter success envelope reaches the UI; history has recordStatus. | No evidenced setter field and result query/row key with equality, exact device/item binding, terminal status vocabulary and restart-safe lookup. No order parser can be implemented from a guessed orderId/traceId or the UI row index. |
| Device/source acquisition clock | Requested and cached value consumers select the same resultValues structure; history renders operatorTime. | No consumed timestamp with defined measurement provenance, timezone/unit and binding to the selected returned configuration fields. An issue timestamp or an unrelated telemetry refreshTime cannot fill it. |
| Equivalent synchronous freshness | An explicit getter POST is awaited before displaying its values. | No public server/device implementation or normative guarantee that it performs an uncached, correlated read of those fields on that exact device during the request. The name getDeviceFunctionParameters and waitingForDevice flag do not supply that guarantee. |

A durable asynchronous order is not the only possible receipt design. A correctly bound synchronous device result could feed a reviewed synchronous dispatch contract, and an exact uncached configuration exchange could prove acquisition without a device wall clock. However, these inspected cloud callers establish neither condition. Preserve device_timestamp=None where absent; a local send/receive clock belongs to observation ordering/age, not to the device timestamp. A source timestamp would not itself create a missing command receipt, and a valid receipt would still require independent configuration readback.

## Refreshed upstream and before_project findings

The [HA release listing](https://api.github.com/repos/TimSoethout/goodwe-sems-home-assistant/releases?per_page=3) still has stable 11.13.0 (2026-10-22) and newest published prerelease 11.13.1-beta.1 (2026-10-23). Public git ls-remote against https://github.com/TimSoethout/goodwe-sems-home-assistant.git resolved only the requested refs: master = b728dedbfeb003953b3a74aff63fc44fd40f1a1b and refs/tags/11.13.1-beta.1 = bb68dae9f2444f1bb582ec97a3c54fc7c479a957. The tag REST lookup returned HTTP 403; no tag revision was inferred from that failure. The public Git ref result supplies the resolution.

At both exact revisions, inspected sems_api.py has no literal explicit getter implementation or resultValues consumer. getBatteryImmediateChargingStates still calls the cache endpoint; setDeviceFunctionParameters still reduces _make_api_call to is-not-None. Static function-body comparison found unchanged _make_api_call, getBatteryImmediateChargingStates and setDeviceFunctionParameters between these stable/prerelease files. Their complete file hashes match the prior scoped note. No new receipt or freshness contract is obtained by this upgrade. [Stable source](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2335), [prerelease source](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/bb68dae9f2444f1bb582ec97a3c54fc7c479a957/custom_components/sems/sems_api.py#L2339).

[PyGoodwe main metadata](https://api.github.com/repos/yaleman/pygoodwe/commits/main) resolved dfdb158fca0a254e74ff802f765b84ca9fdbbc37 (2026-10-23T21:28:53Z). Its immutable sems_plus.py bytes match the prior public pin. SemsPlusClient.request (line 94) unwraps body.data and can repeat after HTTP 401 / C0602; readings (line 182) builds telemetry/Classic compatibility data and synthesizes info.time with host datetime.now at line 191. No settings/device-result producer was found in that inspected module. The local before_project/pygoodwe-main/pygoodwe/__init__.py is an older different implementation: get_current_readings at line 88 uses Classic monitoring, and API.call at 277 retries/relogs in and returns data. Neither is a command freshness/result source. [Current source](https://github.com/yaleman/pygoodwe/blob/dfdb158fca0a254e74ff802f765b84ca9fdbbc37/pygoodwe/sems_plus.py#L182).

[ioBroker main metadata](https://api.github.com/repos/bueste/ioBroker.goodwe-sems/commits/main) resolved dce125220d15e4cb4d96d25f027b4fb318bb4589 (2026-10-25T18:18:50Z). Despite the newer repository head, lib/semsApi.js and main.js are byte-identical to the relevant before_project copies and prior scoped pins. _gatewayRequest (565) returns json.data and retries once after business failure; _getMonitorDetailGateway (632) assembles monitoring. main.js (240/247) stores host Date.now as info.lastSuccess. No inspected setting/result parser supplies the gap. [Client](https://github.com/bueste/ioBroker.goodwe-sems/blob/dce125220d15e4cb4d96d25f027b4fb318bb4589/lib/semsApi.js#L565), [receipt clock](https://github.com/bueste/ioBroker.goodwe-sems/blob/dce125220d15e4cb4d96d25f027b4fb318bb4589/main.js#L240).

The selected local goodwe-master source bytes also match the earlier reuse note. ET.read_setting -> _read_sensor (et.py:936/947) really issues a register read and decodes the reply; it supplies no configuration-acquisition timestamp. ES.read_setting('time') (es.py:291) returns host datetime.now without reading a device. ModbusTcpProtocolCommand.request_bytes (protocol.py:678) inserts a transaction ID, but its constructor validator passes no expected ID/unit; validate_modbus_tcp_response (modbus.py:212) does not compare them. UDP/TCP send_request cancellation retry paths (protocol.py:180/325) remain present. Therefore unchanged selected library source does not establish the strict synchronous proof either. A direct-read candidate remains available after the already documented proof-boundary work; this research does not select a LAN endpoint, family or installed hardware profile. [Upstream origin/version previously matched by the scoped reuse note](https://github.com/marcelblijleven/goodwe/tree/v0.4.10); local archives are identified by hashes, not an invented Git revision. No new public GoodWe-library release comparison is claimed here.

Only the three named GoodWe/SEMS-related before_project directories and selected implementation files below were checked for this follow-up. No claim is made about all collection projects, all upstream branches, all dynamic chunks, source maps, mobile applications, regional builds, service implementations or undocumented response fields. Public searches were limited to official SEMS+ availability and literal getter/result terms; no normative device-freshness/result specification was found. Search snippets and third-party retellings are not protocol evidence here. Proprietary JavaScript was inspected for interoperability facts, not copied as implementation. No new dependency/source adoption or license grant is asserted.

## Actual mapping recommendation to main

1. Retain the literal requested-reader projection already used by goodwe_settings: validated outer data -> resultValues -> exact requested SN -> exact declared whole address. Retain request address/function/bit/index scope and distinguish a missing key, null, numeric zero and string zero. Use only independently evidenced types/semantics. Reject malformed/wrong-device/partial required-field responses; never repair them by merging a previous UI value or falling back to the cache endpoint. The official reducer is specifically unsuitable for shared-engine readback.
2. Treat code success / HTTP completion as transport/business acceptance information. Keep any sanctioned structured outcome propagation distinct from a verified device receipt. There is **no newly evidenced executable Ack.order_id, OrderResult state mapping or synchronous terminal-result parser** to recommend. Preserve the existing unknown-outcome behavior on dispatched writes without that evidence; never resend to fill the gap or correlate history by time/value/operator heuristics.
3. There is **no newly evidenced executable source-clock or transaction-freshness producer** to recommend. Requested native inspections remain inspections. In the inspected local snapshot, Configuration has device_timestamp/received_at/freshness_verified, fresh() requires a proven aware device timestamp, and GoodWePlus.send raises vendor_missing_order_outcome_unknown after dispatch. Do not promote received_at, traceparent, token time, operatorTime, PyGoodwe info.time, ioBroker info.lastSuccess or optimistic values into those contracts.
4. If main supplies a separately reviewed synchronous contract, bind proof to the exact device/profile/region and field set, the actual correlated request/response, explicit no-cache/acquisition semantics, a process epoch and bounded send/receive ordering after the last completed dispatch. Do not fabricate device time or a vendor order ID. This is the evidence threshold for a future implementation, not a discovered SEMS+ guarantee, implementation change, test receipt or acceptance assertion.

## Complete-byte provenance

SHA-256 below covers decoded HTTP body bytes as delivered to the source reader, without newline normalization. All public fetches used GET without account authorization/cookies. URLs stayed unchanged through redirects. All successful source responses were HTTP 200; the one HTTP 403 metadata failure is retained separately. Static source was kept in memory only. No response bodies or private data were added to the repository.

### Official public source receipts

| Exact public URL | UTC fetch time | HTTP | Bytes | SHA-256 |
| --- | --- | ---: | ---: | --- |
| [/](https://semsplus.goodwe.com/) | 2026-10-26T09:40:09.187Z | 200 | 4815 | 557198967ac0d204a0ca55b683b3296dff70a098efa55660b90fe0869847bcd9 |
| [/assets/js/semsV2.5e067317.js](https://semsplus.goodwe.com/assets/js/semsV2.5e067317.js) | 2026-10-26T09:40:20.675Z | 200 | 93631 | 5133a8d19ff3d079769d967c1c03fecbf6468f6b80a3d27a6636662c7f5196c9 |
| [/assets/js/menu_sems.70745fe3.js](https://semsplus.goodwe.com/assets/js/menu_sems.70745fe3.js) | 2026-10-26T09:40:31.339Z | 200 | 19929 | 4646c2de32c6030a5572964bd213974e15e90e6e7bf0e8b5c81264647ef39a86 |
| [/assets/js/index.24a8e985.js](https://semsplus.goodwe.com/assets/js/index.24a8e985.js) | 2026-10-26T09:40:31.470Z | 200 | 242816 | 802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6 |
| [/assets/js/user.e67670c1.js](https://semsplus.goodwe.com/assets/js/user.e67670c1.js) | 2026-10-26T09:40:44.259Z | 200 | 7977 | 183a0cde2a3bd70abdd15105a00347f7ec1e87d66d935b3ad8bd2959328386f2 |
| [/assets/js/requestSemsPlus.7fa87ba5.js](https://semsplus.goodwe.com/assets/js/requestSemsPlus.7fa87ba5.js) | 2026-10-26T09:40:44.375Z | 200 | 6160 | fa48cf9163f46fa46813f5540c43ac0b4c918b6e22e3c916f4a26f8ed432c9c5 |
| [/assets/js/index.module.6ad0f92a.js](https://semsplus.goodwe.com/assets/js/index.module.6ad0f92a.js) | 2026-10-26T09:40:44.433Z | 200 | 286524 | 28e5b1b8d7fb1fb06546e005c1d5bd2fceebfa53d7171ec56faf861591214a64 |
| [/assets/js/index.2f47e142.js](https://semsplus.goodwe.com/assets/js/index.2f47e142.js) | 2026-10-26T09:40:44.560Z | 200 | 370466 | bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb |
| [/assets/js/device.c39cb337.js](https://semsplus.goodwe.com/assets/js/device.c39cb337.js) | 2026-10-26T09:42:01.816Z | 200 | 4386 | 8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d |
| [/assets/js/useApi.f575b7be.js](https://semsplus.goodwe.com/assets/js/useApi.f575b7be.js) | 2026-10-26T09:42:01.845Z | 200 | 898 | 22b2e48c793555dbc6c9f7a217733b684c72ba526c12ec8c16b9827e2a95e694 |
| [/assets/js/pageTracking.2ca7e797.js](https://semsplus.goodwe.com/assets/js/pageTracking.2ca7e797.js) | 2026-10-26T09:42:43.546Z | 200 | 616253 | dbe0600dfaa535190a2c5587089b216b7566137634e95c0662ea2db69279d734 |

### Immutable upstream source receipts

| Exact raw URL / revision | HTTP | Bytes | SHA-256 |
| --- | ---: | ---: | --- |
| [TimSoethout/goodwe-sems-home-assistant/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py](https://raw.githubusercontent.com/TimSoethout/goodwe-sems-home-assistant/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py) | 200 | 104103 | f2cac2569153a2ab7adc31287c1b27467840d0430e77e8e93bd0ffb7ac3a1b06 |
| [TimSoethout/goodwe-sems-home-assistant/bb68dae9f2444f1bb582ec97a3c54fc7c479a957/custom_components/sems/sems_api.py](https://raw.githubusercontent.com/TimSoethout/goodwe-sems-home-assistant/bb68dae9f2444f1bb582ec97a3c54fc7c479a957/custom_components/sems/sems_api.py) | 200 | 104201 | 1aec931a1dc2e841c251a1a56c1ebdcd4938810da4e8f4dc05f18067f7a10b60 |
| [yaleman/pygoodwe/dfdb158fca0a254e74ff802f765b84ca9fdbbc37/pygoodwe/sems_plus.py](https://raw.githubusercontent.com/yaleman/pygoodwe/dfdb158fca0a254e74ff802f765b84ca9fdbbc37/pygoodwe/sems_plus.py) | 200 | 12449 | b1b58b8fca4a84200fe10240fbca093effd14ce744d218714001309ef0cdefdf |
| [bueste/ioBroker.goodwe-sems/dce125220d15e4cb4d96d25f027b4fb318bb4589/lib/semsApi.js](https://raw.githubusercontent.com/bueste/ioBroker.goodwe-sems/dce125220d15e4cb4d96d25f027b4fb318bb4589/lib/semsApi.js) | 200 | 34867 | 9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2 |
| [bueste/ioBroker.goodwe-sems/dce125220d15e4cb4d96d25f027b4fb318bb4589/main.js](https://raw.githubusercontent.com/bueste/ioBroker.goodwe-sems/dce125220d15e4cb4d96d25f027b4fb318bb4589/main.js) | 200 | 23848 | a4d015b6225e36d3ea96bdbfa9c4b9d0ee8028661d77d62244bd7ea06afc4d54 |

These five immutable sources were fetched at 2026-10-26T09:42:18Z. Revision-discovery receipts (mutable metadata, not source code):

| Exact URL | UTC fetch time | HTTP | SHA-256 |
| --- | --- | ---: | --- |
| [repos/TimSoethout/goodwe-sems-home-assistant/commits/master](https://api.github.com/repos/TimSoethout/goodwe-sems-home-assistant/commits/master) | 2026-10-26T09:42:02.292Z | 200 | f07b8a881a29bea3b24995f9a97f731d7f7945a88498b69311aa0866aa82d7c6 |
| [repos/TimSoethout/goodwe-sems-home-assistant/releases?per_page=3](https://api.github.com/repos/TimSoethout/goodwe-sems-home-assistant/releases?per_page=3) | 2026-10-26T09:42:02.355Z | 200 | ed42016142456127142589d4f4fb6c2a40718f38e1cc3649d560a109a4a1583f |
| [repos/yaleman/pygoodwe/commits/main](https://api.github.com/repos/yaleman/pygoodwe/commits/main) | 2026-10-26T09:42:02.370Z | 200 | f5117a5d6912123b5223b02e468060521f4e45901cd511e7107559372b075975 |
| [repos/bueste/ioBroker.goodwe-sems/commits/main](https://api.github.com/repos/bueste/ioBroker.goodwe-sems/commits/main) | 2026-10-26T09:42:02.402Z | 200 | 1d814110e438808ff65a38758f1a3bf86ed46ffc3715df6d6c62cb7d0c520eaf |
| [repos/TimSoethout/goodwe-sems-home-assistant/commits/11.13.1-beta.1](https://api.github.com/repos/TimSoethout/goodwe-sems-home-assistant/commits/11.13.1-beta.1) | 2026-10-26T09:44:09.939Z | 403 | 573b084a888830cf84b8971751fae3b2d10c319102bdfd649049ba22d30ab311 |

### Local before_project source pins

Paths are relative to ~/Downloads/before_project/. Archives do not prove a Git revision; public exact revisions are recorded above where fetched. Hashing/reading source is not executing or testing it.

| Local implementation path | Bytes | SHA-256 |
| --- | ---: | --- |
| goodwe-master/goodwe/et.py | 52734 | 02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc |
| goodwe-master/goodwe/es.py | 24463 | e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96 |
| goodwe-master/goodwe/protocol.py | 30035 | 4ddbe39da84eb87fbdad75949d674a4f8f5557bc6aebb146c3812f07d4872bd4 |
| goodwe-master/goodwe/modbus.py | 8440 | a96928c5f767087be4743d7976ddde9b3a533efda5890fe37d30eaad4ac131c5 |
| pygoodwe-main/pygoodwe/__init__.py | 21853 | 7c79908a61e3f21f6d9d4fbc9994325e22c803fda1f4724c3d3f869332106be3 |
| ioBroker.goodwe-sems-main/lib/semsApi.js | 34867 | 9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2 |
| ioBroker.goodwe-sems-main/main.js | 23848 | a4d015b6225e36d3ea96bdbfa9c4b9d0ee8028661d77d62244bd7ea06afc4d54 |

### SolarOne inspected dirty-source snapshot

Paths are relative to ~/Desktop/solar-fleet-ems/. Pins identify inspection bytes at approximately 2026-10-26T09:44Z, not subsequent main changes. No changes to these files were made by this slice.

| Inspected path | SHA-256 |
| --- | --- |
| AGENTS.md | 4debaa8eff51959b4e66601632b419254c4952602ac799db87ec5ac80f9cbb3a |
| docs/evidence/goodwe-sems-result-research-2026-10-24.md | 96940803366dba53d4d3e002dd795b2578fdef4b14a97af1f7794d9babfa2b53 |
| docs/evidence/goodwe-dispatch-2026-10-19.md | f523e6271a12caf78f044c2496638eb79f5bebc9c3ef3437f44a4c13238b7e04 |
| docs/evidence/goodwe-control-reuse-2026-10-24.md | a56d05ddd23d2b6a4c302233d7b0649a37fdda1f12aec52cf2ed024485b92e95 |
| src/solar_fleet/domain.py | cdff9ef5df2e773d57699c32e94cf4d946d4c16884c294a10da90262247ffa4b |
| src/solar_fleet/control.py | 8e70821aec465b86bcb25e95d5ed94def5c2a59016728a32f284e63b9f4e01cb |
| src/solar_fleet/adapters/goodwe_settings.py | cdb41c3d09fbfc36271a581dfb98f7bfe3de5720f311f2623c512e042526d580 |
| src/solar_fleet/adapters/goodwe_plus.py | 96b8467dc3d9a9739007c7329e8195e4efe8a60a963c4f797516b49eb6a6ef42 |

Verification level: static primary-source/caller inspection and byte comparison only. No tests/builds/runtime verification or physical-control acceptance. The unresolved result and acquisition contracts remain explicitly missing.
