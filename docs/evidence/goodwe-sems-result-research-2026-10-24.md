# GW-42: current upstream SEMS+ result and configuration contracts

Main follow-up, separate from the source-only research below: optional reported
name now flows through the qualified shared fleet/inventory/detail data, and
natural-order selectors retain the exact original targets. An authorized bounded
structural observation of two requested getter groups confirmed identity/address
maps and numeric zeros but no device acquisition time/result proof. Two earlier
cache records are response-shape-only because the temporary probe initially did
not decode byte bodies; the reads were not replayed. Full3494BE, later fleet-only
186BE and scoped UI receipts are recorded in [main integration](goodwe-control-integration-2026-10-24.md).
These tests/live reads were performed by main, not the original research sidecar.
No proprietary source was copied or GoodWe physical control commissioned.

Research date: 2026-10-24, Asia/Ho_Chi_Minh. Scope: independent public-source
inspection of TimSoethout/goodwe-sems-home-assistant. The initial research wrote
only this note; the later authorized reported-name implementation is recorded
below. No upstream implementation was imported or executed. Initial research
did not read local tests; follow-on regression sources were read and edited but
not run. Upstream test files were inspected as source text. No browser,
credentials, database, controller, LAN, hardware or vendor account requests were
used. No additional agents were started.

## Revision and license receipts

Public `git ls-remote` resolved `HEAD` and `refs/heads/master` to
`b728dedbfeb003953b3a74aff63fc44fd40f1a1b`, also stable **11.13.0**, released
2026-10-22. The newest published prerelease is **11.13.1-beta.1**, released
2026-10-23, at `bb68dae9f2444f1bb582ec97a3c54fc7c479a957`. It addresses battery
lifetime counters. Both snapshots were inspected, rather than treating master
as the newest prerelease. Sources: [stable release](https://github.com/TimSoethout/goodwe-sems-home-assistant/releases/tag/11.13.0),
[prerelease](https://github.com/TimSoethout/goodwe-sems-home-assistant/releases/tag/11.13.1-beta.1),
[prerelease notes](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/bb68dae9f2444f1bb582ec97a3c54fc7c479a957/RELEASE_NOTES.md).

Comparison baseline is the existing pin
`72c06c72caf0600272ca2ac17db6474af60d59ae`. SHA-256 of the exact downloaded
`custom_components/sems/sems_api.py` bytes:

| Revision | SHA-256 |
| --- | --- |
| Existing pin | `b7a7feebef4969ecfad1deb878c1d545e28002935b60c37265f08f486bf2d034` |
| Current master/stable | `f2cac2569153a2ab7adc31287c1b27467840d0430e77e8e93bd0ffb7ac3a1b06` |
| Newest prerelease | `1aec931a1dc2e841c251a1a56c1ebdcd4938810da4e8f4dc05f18067f7a10b60` |

AST comparison, without executing the modules, found identical implementations
across all three revisions for `_make_http_request`, `_make_api_call`,
`getBatteryGeneralFunctions`, `getBatteryImmediateChargingStates`,
`setDeviceFunctionParameters` and all four immediate-charging setter wrappers.
Between the pin and stable, the only changed existing function in `sems_api.py`
is `getWebInverterTelecounting`; none were added. Stable does add disconnected
battery-slot/permission handling in the coordinator, which is useful discovery
recovery but does not supply a new read/result contract.
Sources: [pinned API](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py#L2328),
[stable API](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2335),
[prerelease API](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/bb68dae9f2444f1bb582ec97a3c54fc7c479a957/custom_components/sems/sems_api.py#L2339),
[stable discovery](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/__init__.py#L470).

Upstream remains MIT, copyright (c) 2026 Tim Soethout. Its LICENSE SHA-256 is
`a551cc8e7a0c9e512c87c826ce3a24c89f9de6ecd86ad12a303129a9490c970e`;
copies/substantial portions require preservation of the copyright and permission
notice. This note contains independent observations and small protocol shapes,
not a source transplant. Existing user-reported Predbat entitlement is unchanged;
Predbat was outside this sidecar's scope.
[Primary license](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/LICENSE).

## 1. Exact getter boundary: two incompatible upstream fixture shapes

The current stable and prerelease source/example/test snapshots contain no
literal `getDeviceFunctionParameters` implementation, request, or response
fixture. Their implemented battery getter calls
`POST /sems-remote/api/v1/address/remote/get-cache-device-function-parameters`.
This finding applies to the inspected snapshots, not every upstream branch or
the official SEMS+ application.

The implemented envelope helper returns HTTP JSON **outer `data`**, using an
empty dictionary when that field is absent. The battery getter then accepts any
dictionary. Its consumers disagree about the next layer:

| Upstream source | Shape at the getter's return boundary |
| --- | --- |
| `tests/test_sems_api.py:2244` | Flat address map, e.g. address → numeric value; `_make_api_call` is mocked |
| `tests/test_immediate_charging_entities.py:75` | Object containing `sn` and another `data` address map; the getter itself is mocked |
| Coordinator `__init__.py:558` | Requires that second `data` dictionary; a flat map is discarded |

Consequently, the entity fixture implies HTTP nesting
`outer.data.data[address]`, while the API fixture implies
`outer.data[address]`. These are hand-built contracts at different mocking
boundaries, not two demonstrated vendor response variants. Neither establishes
the explicit getter's actual wire shape. Do not use the flat mock to flatten a
real explicit response, or add an extra `data` layer merely to satisfy the entity
mock. Sources: [envelope return](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L913),
[API fixture](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/tests/test_sems_api.py#L2244),
[entity fixture](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/tests/test_immediate_charging_entities.py#L75),
[consumer](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/__init__.py#L558).

## 2. Concrete decoding defects, independent of hardware acceptance

Once an inner dictionary exists, the coordinator uses default zero for all
three expected addresses and Python truthiness for the charging flag. Direct
consequences of the inspected expressions:

| Synthetic inner state map | Current upstream interpretation |
| --- | --- |
| Empty dictionary | Charging disabled, end SoC zero, charging power zero |
| Only SoC supplied | Charging disabled and charging power zero |
| Charging flag supplied as string `"0"` | Charging enabled |
| Charging flag supplied as numeric `0` | Charging disabled |

These are static decoder findings; no claim is made that SEMS returned any of
the synthetic cases on this fleet. The existing unavailable-state tests cover
`None`, `data: null`, and an exception, but do not settle partial maps or string
flags. This gives the main implementation a concrete action now: preserve
missing values individually, decode only evidenced scalar types/enums, and
reject ambiguous values rather than carrying over these default/truthiness
expressions. Sources: [decoder](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/__init__.py#L571),
[existing unavailable cases](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/tests/test_immediate_charging_entities.py#L189).

There is also a concrete routing limitation: functions are discovered separately
for each battery group/index, but cached state is fetched once per inverter with
fixed addresses/function IDs. The request repeats `47545` in `addresses` while
its map associates that address only with the stop function. Entity reads are
keyed by inverter serial, although entity identities include a battery ID. Thus
this implementation cannot demonstrate separate state for two battery groups
or dynamically discovered alternate addresses. A repeated address in a list
does not encode two different function IDs. This is a source limitation, not
proof of a multi-battery vendor failure. Retain the discovered group and exact
address/function pairing through the main adapter's request and result routing.
Sources: [fixed request](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2343),
[group discovery](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/__init__.py#L477),
[number entity routing](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/number.py#L40).

## 3. Setter correlation is discarded twice

`setDeviceFunctionParameters` posts `sn`, `addressMap`, `addrFuncMap`,
`controlItemLogs`, `waitingForDevice: true`, `plantId`, `deviceName`, and optional
`virtualSn`. The HTTP helper validates success codes `{0, "0", "00000"}` before
the envelope helper unwraps `data`; the setter reduces that payload to
`is not None`. Exact static outcomes for a valid success envelope:

| HTTP JSON `data` | Setter boolean |
| --- | --- |
| Absent | `true`, because the envelope helper substitutes an empty dictionary |
| `false`, numeric `0`, empty string/list/dictionary | `true` |
| `null` | `false` |
| Object containing an eventual receipt/result | `true`; the object is discarded |

The public start/stop captures actually contain only `code: "00000"` and a
success description, with no `data`, command ID, or device/application clock.
Those captures are byte-identical between the pin, stable and prerelease
(SHA-256 `032784428e772b6491aa67e5508d5bf9c753c7da84817e03b731b0d12d15ac31`).
The `false`/zero rows above are counterexamples derived from code, not captured
vendor responses. Sources: [setter](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2453),
[success validation](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L348),
[captures](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/api_examples/device_start_stop.json).

All four immediate-charging wrappers then discard even that boolean; coordinator
`async_control` also ignores the callable's return. A non-throwing transport
failure can therefore become setter `false`, wrapper `None`, and a completed
coordinator call. The parameter tests assert request construction, not negative
result propagation, a correlated device result, or application time. Main can
fix this loss without inventing vendor facts: preserve a structured transport
outcome/envelope through every layer; keep an envelope-only success as
unverified acceptance; retain unknown outcome on a sent request with no usable
result. Do not transplant the upstream boolean or its legacy fallback as a
receipt contract. Sources: [wrappers](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2367),
[coordinator](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/__init__.py#L376),
[request-only assertions](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/tests/test_sems_api.py#L2453).

## 4. Current issues support caution about action and time semantics

Issue **#191** contains public menu/request observations, including distinct
start/stop function IDs sharing address `47545`; the inspected issue bodies and
comments did not contain an explicit `getDeviceFunctionParameters` response.
A menu response's `traceId` is present in the discussion, but no evidence there
establishes it as a durable command/result key. A comment's speculative timestamp
decoding of function IDs does not establish device application time.
[Issue #191](https://github.com/TimSoethout/goodwe-sems-home-assistant/issues/191),
[menu response comment](https://github.com/TimSoethout/goodwe-sems-home-assistant/issues/191#issuecomment-4777425943).

Open issue **#265**, updated 2026-10-19, reports that Start up (`4`) did not wake
a GW5000-DT from standby, while a local patch sending Restart (`1`) did. The
report describes two trials, delayed cloud status, and a read timeout despite
the command taking effect. These are that reporter's observations, not acceptance
for this fleet. Current `change_status` still routes only `2`/`4` through SEMS+
and lets `1` use the legacy path. Thus Start up/Restart are independently reviewed
actions; the issue does not justify silently replacing one with the other or
retrying a timed-out write. Sources: [issue #265](https://github.com/TimSoethout/goodwe-sems-home-assistant/issues/265),
[dated trial report](https://github.com/TimSoethout/goodwe-sems-home-assistant/issues/265#issuecomment-6267532361),
[current routing](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/b728dedbfeb003953b3a74aff63fc44fd40f1a1b/custom_components/sems/sems_api.py#L2557).

Neither the settings getter/decoder nor the setter capture establishes a
configuration measurement or application timestamp. Function-menu cache age,
HTTP receipt time, HA refresh completion, authentication `timestamp`, trace ID,
and a numeric function ID must not supply that clock. No new result polling
or explicit configuration-read clock was found in the inspected implementation.

## Next integration action and exact missing projection

Main can implement the outcome propagation and strict missing/type handling
above now, using synthetic cases, while keeping the explicit getter decoder
specific to its own verified response. Upgrading this upstream pin alone does
not repair these contracts. This sidecar does not edit or run those checks.

To settle the remaining wire contract, the main agent's already scoped official
caller investigation needs the following **sanitized projection of one actual
explicit read and its cache counterpart**, before a generic helper unwraps or
coerces anything. This is a projection specification, not a request made here:

1. Literal method and endpoint path; request key/type tree; battery-group/index
   discriminator; stable aliases `device_A`, `group_A`, `address_A`, `function_A`
   preserving equality across requests. Preserve whether the same address has
   two different function aliases. No serials, names, station IDs or headers.
2. HTTP status and native business code with its original JSON type. For every
   layer, record key presence and JSON type: outer `data`, any inner `data`,
   arrays/item objects, address keys and values. Preserve missing versus `null`,
   numeric zero versus string `"0"`, booleans, and per-address errors. Scalar
   setting values may be replaced with type-preserving synthetic equivalents.
3. Every candidate time field's **JSON path**, presence, type, unit/format and
   explicit timezone/offset or absence. Use a fixed common offset to anonymize
   absolute times while preserving differences; record local send/receive
   offsets separately. Compare two bounded reads, without a write, to determine
   whether a clock belongs to device measurement, cloud cache, or request time.
   A changing clock alone does not prove its device provenance.
4. If the main workflow already has an authorized setter/result observation,
   project its envelope in the same manner; alias any candidate correlation ID
   consistently across setter and result/history response, retaining its exact
   JSON path. Preserve per-item status and time fields and show whether the
   returned scope/address/function/value matches the submitted item. Do not
   create a physical command solely to fill this evidence note.

This distinguishes flat versus nested versus list response shapes, cached versus
explicit values, partial errors, transport acceptance versus a correlated device
result, and device/application time versus receipt time. Until projected primary
evidence supplies those facts, the exact explicit wire shape and freshness/result
claims remain unverified; the concrete decoder and propagation fixes need not
wait for them.

## GW-42 follow-on: reported equipment names and target selection

Main supplied new authorized live findings: the ordinary SEMS+ session is
authenticated; the selected commercial inverter exposes its own general control
menu, which does not establish applicability of the two immediate-charge numeric
keys. The official explicit reader selects `resultValues[sn]`; its setter's
optimistic updates do not establish a device result. These are main-reported
observations, not a browser or account inspection by this sidecar.

Read-only local source inspection also located a concrete pre-request limitation:
the then-current `goodwe_settings.inspect` entered through related battery
groups, and `inspect_group` populated readable values only for the two
immediate-charge numeric keys. A commercial menu lacking those keys sent no
parameter request. Main owns changes to that path. The proposed smallest shape
probe remains one actually advertised readable numeric field from the native
inverter menu, with envelope/resultValues nesting, original scalar types,
requested-device membership and observed presence/absence of `virtualSn`
projected before coercion. No setter is needed for that read.

The user then assigned this sidecar a separate, concrete label defect: native
inverter aliases and SolarOne's generated ordinals can associate the same visible
number with different serials. Main supplied the current public
[index.2f47e142.js](https://semsplus.goodwe.com/assets/js/index.2f47e142.js)
observation: `Bo.deviceName` uses alias `name_1`, data type `STRING`, usage
`DEVICE_INFO`. Only the SHA-256 prefix `bec6457...` was supplied; no complete
digest is asserted here and this sidecar did not refetch the asset.

Implemented within the assigned files:

- Shared `DeviceInformation.reported_name` is optional, bounded to 80 Unicode
  characters and requires a successful information read. It rejects raw
  collections, control characters, contact/link text, markup and recognizable
  credential syntax. It needs no digits; model/version validation is unchanged.
- The existing GoodWe information request retains only exact `code=deviceName`
  string `data` passing that validation. Aliases or other field names cannot
  substitute for the field; unsafe values remain absent. No additional request,
  endpoint or raw vendor metadata is retained.
- The shared catalog prefers meaningful supplied `device.name`, then a valid
  reported alias, then its existing generated label. Serial and device ID stay
  separate from aliases; natural sorting and serial/ID tie-breakers remain.
  Search also includes the reported alias when an operator name takes precedence.
- The reported-identity helper applies the same provenance/read guards as the
  reported model, validates reported name text defensively, and presents a
  labelled name line using existing shared elements. Clearing information also
  clears that line.
- Existing controller receipt-context and retrieval validation automatically
  cover the new DTO field. No controller/app changes were made; site,
  integration/binding revisions, serial, type, accepted identity, receipt time,
  control flags and permission/commissioning behavior are unchanged.

Regression sources cover exact extraction, no added requests, unsafe/missing
names, duplicate fields, serial conflict, unread values, persisted corrupt names,
scope invalidation and replacement by a partial read. UI regression sources
cover operator precedence, Unicode aliases, natural ordering, duplicate aliases,
generated fallback, unchanged inputs, name search, provenance/type rejection,
clearing, and a control selector where native alias 1 belongs to the serial that
would otherwise receive generated ordinal 2. The selector assertions retain the
exact target ID and serial, with preview still disabled and no command POST.

Changed files: `src/solar_fleet/device_information.py`,
`src/solar_fleet/adapters/goodwe_information.py`,
`src/solar_fleet/static/equipment-labels.js`,
`src/solar_fleet/static/reported-identity.js`, `tests/test_device_information.py`,
`ui_tests/test_reported_identity.py`,
`ui_tests/test_reported_equipment_names.py`, and this note.

**UNVERIFIED:** no tests, build, browser QA or hardware operation were run for
these edits, as requested for main's consolidated verification. Existing passing
receipts do not validate this new snapshot. This fixes display/target-selection
context; a reported name is not a commissioned identity or control approval.
