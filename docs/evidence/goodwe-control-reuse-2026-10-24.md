# GW-42 sidecar — GoodWe transaction proof and concrete reuse

Main integration follow-up: the evidence-only limits below describe the initial
inspection. Main subsequently integrated the factory through the actual API,
persisted startup and daemon, including effective-port display, no-network
regressions and cancellation coverage. Shared typed synchronous dispatch,
late readback/reconciliation/type checks and legacy journal preservation were
also implemented. Full3494BE and later fleet-only186BE passed. These are main
receipts, not tests run by the original sidecar. No local control producer or
transaction-acquisition proof was enabled; protocol limitations below remain.
See [GW-42 integration](goodwe-control-integration-2026-10-24.md).

24 October 2026. Initial evidence-only inspection. Main owns the SEMS+ public
setter and result/configuration contract. The initial sidecar changed only this
file; the subsequently authorized routing-factory slice is recorded at the end.
No credentials, account traffic, LAN discovery, hardware access,
controller execution, dependency installation or test execution. Existing dirty
work was preserved. No additional agents were created.

## Decision for main

**ET settings have an executable direct-read implementation, but pinned
`goodwe==0.4.10` does not, unchanged, establish strict transaction correlation.**
`ET.read_setting()` issues a register read on every invocation; it does not
return a cached setting value. The driver caches its connection, setting
descriptors and feature support. Its validators omit important correlation
checks, and its transport can retry after cancellation. A fresh response from a
configured logger also does not independently establish that logger's cache
policy or its binding to the intended inverter.

**A verified configuration observation can use transaction provenance without a
device clock**, once the exact accepted transport proves an uncached read from
that device and binds its response to the request. Keep `device_timestamp=None`
when no source clock exists. Store controller observation time under its own
name. A controller-generated nonce, HTTP 200, signature timestamp, matching
value, write echo, requested-read label or repeated observation is insufficient
by itself. This is an integration proposal; no new proof type is implemented or
accepted by this document.

**Synchronous dispatch is a real shared-interface gap.** The local library's
write methods return `None` after protocol reply validation; they do not return a
vendor order ID. A typed synchronous protocol receipt followed by independently
proven configuration readback can avoid inventing an order or polling a fake
`order()` implementation. A protocol ACK confirms a write exchange; it is not
independent proof that the requested configuration is now held or of its
physical effect.

## Inspected authority and source pins

Read root `AGENTS.md`, the GW-42 checkpoint/RSM-00 recovery guidance, architecture
and implementation status, and scoped evidence for CTL-28/29/32/34, requested
configuration, reported identity and GW-41 diagnostics. The user's disjoint
write scope overrides the usual instruction to edit the shared checkpoint and
registries. Predbat's own `AGENTS.md` was read; no Predbat source was modified or
run.

Byte hashes below identify the actual local snapshots. Archives do not establish
a Git commit. GoodWe's local `VERSION` is `0.0.0-dev`; do not use that string as
the dependency pin. On 24 October, public raw files at
[GoodWe v0.4.10](https://github.com/marcelblijleven/goodwe/tree/v0.4.10) matched
the local bytes for `__init__.py`, `inverter.py`, `model.py`, `protocol.py`,
`modbus.py`, `et.py`, `es.py`, `dt.py`, and all five `test_{protocol,modbus,et,es,dt}.py`
files. SolarOne already declares the optional `goodwe==0.4.10` dependency.

Public-source refresh also checked
[PyGoodwe SEMS+](https://github.com/yaleman/pygoodwe/blob/main/pygoodwe/sems_plus.py),
[ioBroker SEMS client](https://github.com/bueste/ioBroker.goodwe-sems/blob/main/lib/semsApi.js)
and [Predbat inverter](https://github.com/springfall2008/batpred/blob/main/apps/predbat/inverter.py).
Public `main` is mutable: the downloaded PyGoodwe archive and current public
PyGoodwe differ; ioBroker's inspected client bytes match; current public
Predbat inverter bytes differ from the pinned local file. Findings about local
Predbat refer to the local hash, not to an assumed latest revision.

## Callable mechanisms and precise limits

### GoodWe ET: reuse the driver, repair the proof boundary

`goodwe/et.py:ET.read_setting(setting_id)` resolves a reviewed descriptor from
`self._settings`, calls `_read_sensor()`, calculates the register count from its
byte size, calls `_read_from_socket(self._read_command(offset, count))`, then
decodes the returned `ProtocolResponse`. The chain continues through
`Inverter._read_from_socket()` → `ProtocolCommand.execute()` →
`protocol.send_request()`. It performs I/O each time. `read_settings_data()`
iterates all settings and converts some failures to `None`; it is neither an
atomic snapshot nor the smallest readback. Reuse **selected** `read_setting()`
calls for the fields declared by the accepted intent, with per-field proof and
coverage. Missing/unsupported values must fail verification.

`ET.write_setting()` uses the descriptor's `encode_value()`, then single-register
function `0x06` or multi-register `0x10`. A one-byte setting performs a preceding
register read to preserve its other byte: this read/modify/write must remain
inside the same device serialization and authority checks. High-level operations
such as `set_operation_mode()` perform several writes, including mode, offline
state, backup/cold-start and clearing other mode parameters. They cannot be
represented honestly by a single unreviewed register call.

Concrete ET contracts already present in the source/tests:

| Operation | Callable/protocol evidence | Reuse constraint |
|---|---|---|
| Work-mode read | `read_setting("work_mode")`, register 47000 (`0xb798`); test expects `f703b798000136c7` | Configuration mode is distinct from runtime work-status labels. |
| Export-limit read/write | `get_grid_export_limit()` / `set_grid_export_limit()`, `grid_export_limit` 47510 (`0xb996`); tests expect read `f703b996000155ec`, write 100 `f706b996006459c7` | Source descriptor unit is W; setter only checks nonnegative, so reviewed range/step/profile validation still belongs to SolarOne. |
| Battery discharge depth | `get_ongrid_battery_dod()` / `set_ongrid_battery_dod()` use `battery_discharge_depth` 45356 (`0xb12c`) with the source's `100 - value` conversion | Do not substitute `battery_soc_protection` or treat DOD and reserve SOC as the same native setting. Test `set_ongrid_battery_dod(80)` expects a write of 20. |
| Inverter clock | ET `read_setting("time")`, three registers from 45200 (`0xb090`) | A separate RTC read is not the acquisition timestamp of a different settings read. Timezone/clock acceptance remains separate. |
| Identity | `read_device_info()` reads model, hardware serial, protocol and DSP/ARM revisions from 35000–35032 | Preserve exact identity and setting-descriptor generation; do not infer it from the supplied driver class. |

`ET.read_device_info()` additionally probes 47547 and 47589 to decide EcoModeV2
and peak-shaving support. A timeout falls back to fewer features; a successful
probe is a driver feature observation, not official acceptance of the whole
family or firmware. Arbitrary `modbus_N` read/write escape hatches exist in the
library; do not expose these through the bounded SolarOne compiler.

### Transport defects that block an unchanged proof claim

1. **TCP transaction ID is sent but not checked.**
   `ModbusTcpProtocolCommand.request_bytes()` applies `_next_tx()` to request
   bytes 0–1. Its validator calls `validate_modbus_tcp_response(data, cmd,
   offset, value)` without the expected transaction ID or unit. The latter
   checks function, read byte count or write offset/value; it does not compare
   response bytes 0–1, protocol ID 2–3 or unit 6. MBAP length checking is
   explicitly disabled for a GoodWe workaround. A valid same-size response for
   another transaction can therefore pass this validator. `first_address` on
   `ProtocolResponse` comes from the local command, not an echoed read address.
   Concrete offline regression input: the existing read fixture
   `000100000007b4030445565345` for unit 180/register 310/count 2 can be changed
   to `000200000007b5030445565345` (different transaction ID and unit). The
   inspected validator has no branch that rejects those changes; this predicted
   acceptance was established by code inspection, not by a test run here.
2. **UDP/RTU has no wire transaction ID or echoed address on a read.**
   The read response is `AA55 | unit | 03 | byte-count | data | CRC16`. The
   library validator checks count, function and CRC but has no expected-unit
   argument and does not validate the `AA55` prefix. A connected UDP socket and
   one outstanding request narrow provenance; they do not create a wire nonce
   or distinguish a delayed same-length read. Default `keep_alive=False` closes
   a UDP transport between requests, which reduces reuse but is not equivalent
   to validated transaction IDs. Do not silently grade this as TCP correlation.
3. **Write echoes are protocol receipts.** RTU and TCP validate echoed register
   address and value for `0x06`, or starting address/register count for `0x10`.
   TCP still lacks ID/unit matching. `0x10` does not echo every applied value.
   An independent settings read is needed; never reuse the request or echoed
   payload as readback.
4. **Cancellation may resend.** Both `UdpInverterProtocol.send_request()` and
   `TcpInverterProtocol.send_request()` catch `asyncio.CancelledError` and retry
   while `_retry < retries`; TCP also retries connection errors. The same path
   handles reads and writes. `ProtocolCommand.execute()` converts cancellation
   to `RequestFailedException`. SolarOne's adapter default is three retries.
   An outer `before_send` guard cannot protect these hidden attempts. Setting
   retries to zero prevents those retries but still does not restore cancellation
   propagation. Repair both layers and recheck authority before the actual
   socket send; keep physical writes single-attempt and quarantine ambiguity.

These are source-level findings, not newly executed tests. Existing upstream
`test_modbus_tcp_read_command()` checks initial request bytes, not incremented
ID matching. `test_validate_modbus_tcp_read_response()` deliberately accepts a
malformed MBAP-length fixture. `test_validate_modbus_rtu_write_response()` tests
CRC/value mismatch. No inspected test establishes rejection of wrong TCP ID/unit
or cancellation preventing a resend. Several retry tests in `test_protocol.py`
are commented out. Tests for library decoders generally override
`_read_from_socket`, so decoder coverage must not be described as socket-proof
coverage. Keep the documented length workaround scoped to an exact accepted
logger/firmware; do not disable all correlation checks to accommodate it.

### ES and DT: avoid family and clock shortcuts

ES `read_setting("time")` explicitly returns `datetime.now()` without a device
read. It must never feed `Configuration.device_timestamp` or freshness proof.
ES `read_settings_data()` sends the AA55 settings request `010900`, expects
response type `0189`, and decodes a new response; selected ES setting reads can
use AA55 read commands. AA55 type/length/checksum matching has no unique
transaction ID. Reuse its decoder only behind an explicit accepted provenance
policy, without asserting a nonexistent source clock.

DT `grid_export_limit` is not a uniform watts field: single-phase descriptors
use a two-register W value at 40328, while three-phase descriptors use a percent
value at 40336. Tests establish different read/write widths and addresses for
these cases. The generic base-method docstring saying W cannot override the
active sensor descriptor. This is another reason not to infer a control mapping
from a familiar method name.

The library's `connect(family=...)` directly chooses a class, then reads identity;
its auto-discovery uses serial tags or protocol probes at the supplied host.
Class choice alone is not identity acceptance. `model.py` includes ES-generation
serial tags in the ET protocol group, and `test_et.py` includes
`test_GW6000_ES_20_device_info`. A model suffix containing ES does not prove the
legacy ES protocol. No `search_inverters()` broadcast was invoked.

### PyGoodwe and ioBroker: useful transport references, no new command result

Local PyGoodwe metadata says 0.1.11. `API.get_current_readings()` calls Classic
`v2/PowerStation/GetMonitorDetailByPowerstationId`. `API.call()` accepts success
message text, returns `data`, and can log in/repeat a call after a business
failure. `test_call_relogin_then_success` explicitly verifies that behavior.
This is monitoring transport, not a safe write/result implementation. Its
`tests/test_pygoodwe.py` can use real config/environment credentials; it was
only read, never run.

Current public PyGoodwe now has `SemsPlusClient.request()` and `readings()` in
`pygoodwe/sems_plus.py`; neither defines a setting write, command result or
uncached configuration contract. `request()` can replay after 401/C0602.
`readings()` manufactures compatibility `info.time` with host
`datetime.now().astimezone()`. That field cannot establish vendor measurement
time or control freshness. Public refresh therefore does not turn PyGoodwe into
a solution for this gap. Do not import the generated timestamp or replay policy.

ioBroker 1.0.11's `_gatewayRequest()`/`_gatewaySignature()` are concrete signed
SEMS+ monitoring implementations. `_getMonitorDetailGateway()` calls basic info,
device list, telemetry and telecounting; its `test/unit/semsApi.test.js` verifies
signature calculation, factor conversion and one re-login/retry. It has no
inspected setting setter/device-application result parser. `main.js` assigns
`info.lastSuccess = Date.now()` after a successful poll: receipt time, not source
freshness. `_gatewayRequest()` retries on any business failure once, and raw
response debug logging is present. Reuse the existing SolarOne signed transport;
do not transplant those retry/logging behaviors into control. BAT_SYS examples
in this source are not identity evidence for the current installation.

### Predbat: reuse polling and ownership discipline, not its proof threshold

The local `_poll_after_write(entity_id, matched, refresh=True, required_unit=None)`
performs an immediate read, then bounded exponential waits (0.25 seconds up to
2 seconds) inside `inv_write_and_poll_sleep`. SolarOne already adopted the
bounded feedback-wait design; no second control loop is needed.

`write_and_poll_value()` compares an initial value, writes via HA service or
directly updates a sensor entity, polls feedback and may retry the write. It can
coerce invalid numeric states to zero; `ignore_fail=True` returns success without
polling and clears ownership. These are not suitable proofs for SolarOne.
`test_discharge_target_control_signal` deliberately accepts GivTCP's synchronous
Control cache before raw inverter data refreshes. This establishes that project's
acceptance semantics, not an independent GoodWe device read.

`control_ledger.generation_from_state()` extracts HA `last_changed`, falling back
to `last_updated`. Its tests cover the engine's actual record shape. The ledger
can fall back to distinct cycles plus an elapsed-time threshold when generation
is absent. That fallback reduces spurious external-change reports; repetition
does not prove uncached readback. Reuse only with SolarOne-supplied, verified
observation generations; never convert HA time or cycle count into device time.

GoodWe/PyGoodwe/ioBroker retain their MIT copyright/license notices. Predbat
retains Trefor Southwell's 2026 copyright and `License.md`. The user-reported
purchased usage rights and explicit reuse authorization remain in force; they
were not independently audited and do not imply unrestricted sublicensing.
No source code was copied by this document, and no licensing reapproval is needed.

## Concrete SolarOne gaps and smallest implementation slice

The current `GoodWeLocalAdapter` is a `LocalReadAdapterProtocol` telemetry reader,
not the command engine's `ControlAdapter`: it has no configuration/send/order
methods. It caches a driver under `_lock`, calls `read_runtime_data()` and exposes
model/serial/class in `discover()`. Its `device_sn` is explicitly a caller binding
label, not a checked hardware serial. Discovery drops available DSP/ARM/protocol
versions. `LOCAL_REALTIME` is not a command freshness proof. The separate
`GoodWeLocalClient` is an offline simulator with withdrawn compilers, not a real
control path; its synthetic ET identity/timestamp must not select a device family.

There is also a **read-only transport contract defect implementable now**:
`LocalDeviceCreate.port` defaults to 502; `_build_adapter()` forwards this to
`GoodWeLocalAdapter` for `transport="goodwe_udp"`. Upstream `_create_protocol()`
uses UDP only on 8899 and TCP for every other port, while SolarOne continues to
label the adapter `goodwe_udp`. An omitted port can therefore select TCP under a
UDP label. Validate/default transport and port together and expose the actual
transport. Do not silently try another protocol. The daemon also does not
forward `cfg.unit_id` as `comm_addr`; introduce an explicit GoodWe address
contract rather than blindly replacing the family's default 0xF7/0x7F with the
generic `unit_id=1` default.

Recommended main-owned slices, in dependency order:

1. **Repair shared evidence types before adding a setter.** Keep the existing
   source-clock path. Add a separate validated transaction-observation variant
   containing exact device/binding/profile digests, selected fields/native
   addresses, request/response correlation, documented no-cache semantics,
   observation generation and request/response bounds. Controller wall time is
   receipt time; same-process monotonic time establishes ordering/TTL and needs
   a boot/session epoch. Do not accept restored monotonic evidence after restart.
   Require read start after the last dispatched write completed, not merely after
   plan creation. `fresh()` returns a normalized proof/observation reference;
   callers must not assume `device_timestamp` exists.
2. **Add a typed synchronous dispatch variant.** Preserve real order receipts
   and their existing `order()` flow. A synchronous variant carries actual
   correlated protocol/terminal-result evidence and skips order polling only
   under its reviewed contract, then still enters independent readback. A local
   audit command ID is distinct from a vendor order ID; do not synthesize one.
   Missing/ambiguous reply remains unknown. Do not treat library `None`, online
   telemetry or setter request echoes as a typed receipt.
3. **Prepare the local read boundary now.** Reuse this pinned driver's
   descriptors/encoders; add exact identity/firmware capture, expected hardware
   identity validation, selected-setting reads, complete field coverage and
   correct transport/address metadata. Preserve `_lock`, close-on-failure and
   guards. This can ship read-only before control acceptance. To produce proof,
   retain actual `ProtocolResponse`/sent-request metadata through a small pinned
   protocol subclass/fork: public decoded `read_setting()`/`write_setting()`
   return values alone discard the necessary receipt. Do not rewrite ET decoders
   or use request objects as fabricated response evidence.
4. **Repair/fence the pinned transport before enabling proof.** Validate TCP
   ID/protocol/unit and exact function/length/echo, retain an explicit narrowly
   reviewed length quirk if required, distinguish timeout from task cancellation,
   propagate cancellation through `execute()` and stop write retries. A UDP
   proof policy needs its own accepted direct-endpoint/session semantics; a
   random controller ID alone cannot fix missing wire correlation. No source
   evidence inspected here establishes that the current installation has a
   compatible direct TCP/UDP endpoint, so this proposal does not switch it to LAN.
5. **Thread proof through execution, reconciliation and ownership together.**
   Current `fresh()`, `_verify_readback()` and `ControlOwnership.observe()` all
   assume a source clock; `_verify_readback()` returns `after.device_timestamp`
   to ownership. Reconciliation requires nonempty vendor orders. Add the same
   proof path to these owners, scoped to actual dispatch evidence and exact
   observed fields. Never release quarantine merely because a repeated value
   matches. Keep one device lock, budgets, authority/revision checks, immutable
   preview, no resend and no automatic rollback.

An adjacent existing defect deserves a main-owned regression while touching
reconciliation: `administration.py` currently uses
`fresh(config, after=plan.created_at)` and raw `==`, whereas normal execution
checks against dispatch and uses `verify_semantic_readback()`. Preview creation
is an earlier bound than the write. A source-time observation taken between
preview and dispatch must not reconcile a command as VERIFIED. Persist/use a
dispatch/result bound and share the semantic/field validation; unknown dispatch
time cannot be repaired by relabeling the preview time. This is a source finding,
not a claimed live exploit or a change made by the sidecar.

The cloud requested-read inspector already distinguishes cache versus requested
reads and requires `resultValues` on the requested path. It returns
`ConfigurationInspection`, not `Configuration` freshness proof. Preserve this
separation until main's actual SEMS+ contract establishes response correlation
and device acquisition/no-cache semantics. The current cloud sender deliberately
raises `vendor_missing_order_outcome_unknown` after dispatch; neither ioBroker
nor PyGoodwe provides missing evidence that would justify removing that guard.

## Exact identity and immediate offline verification work

Existing sanitized live evidence says both inverters reported models and
firmware rows; it does not record an exact locally validated hardware/profile
tuple. This inspection did not open runtime databases or customer payloads.
**No family is established for the current devices by this sidecar.** Use exact
reported model/serial plus protocol, firmware and logger evidence to select a
reviewed candidate; preserve cloud region/account scope for cloud controls.
Missing or contradictory identity stays UNKNOWN. Library family tags, ES/ET
suffixes, brand, a battery menu, synthetic tests and caller-supplied family do
not commission a capability. Cloud firmware rows currently preserve ordinals,
so do not invent ARM/DSP component labels from their positions.

Smallest meaningful test additions for main (offline, no real credentials):

- Extend actual pinned protocol tests with wrong TCP ID/unit/protocol/function,
  wrong echo, same-size unrelated read, delayed UDP response and truncated/
  concatenated frames; distinguish an explicitly allowed MBAP quirk. Test
  cancellation at the real `send_request()`/`execute()` layers and assert zero
  subsequent sends, including after guard revocation. Current SolarOne fake
  driver cancellation tests cannot cover swallowed cancellation inside goodwe.
- Extend `test_goodwe_library_integration.py` with selected ET setting reads and
  provenance capture. Its current synthetic test patches `_read_from_socket`
  and validates runtime decoding, not the socket transaction path. Assert no
  use of ES fake time, caller binding as hardware serial or missing values as
  zero. Check firmware/serial mismatch, changed descriptor and transport/port.
- Add shared contract fixtures where `device_timestamp=None` plus a valid exact
  transaction proof succeeds; naked `freshness_verified=True`, receipt time,
  synthetic nonce, cached equality, another device/field/request/epoch, expired
  proof or read begun before dispatch fails. A synchronous receipt causes one
  send, zero `order()` calls and still requires independent readback. Legacy
  order adapters retain their original polling and quarantine behavior.
- Exercise timeout/restart reconciliation with synchronous evidence, no receipt,
  partial multi-write and pre-dispatch source time; use the same typed semantic
  comparison as normal verification. Ownership generations follow verified
  observations without fabricating timestamps.

These cases are proposed, not authored or executed here. No previous GW-41
test receipt is relabelled as verification of this proposal.

## Byte provenance

Hashes are SHA-256 of complete file bytes, without newline normalization. Prefixes
below expand to absolute local paths; the SolarOne hashes are an inspection
snapshot of a concurrently owned dirty tree, not a claim about subsequent main
changes.

- `G` = `~/Downloads/before_project/goodwe-master/`
- `P` = `~/Downloads/before_project/pygoodwe-main/`
- `I` = `~/Downloads/before_project/ioBroker.goodwe-sems-main/`
- `B` = `~/Downloads/before_project/batpred-main/`
- `S` = `~/Desktop/solar-fleet-ems/`

Snapshot UTC: 2026-10-24T01:30:39.687973+00:00.

| Source path | Bytes | SHA-256 |
|---|---:|---|
| `G/VERSION` | 10 | `fe4d33c8c2c76a67725ea7d54dafb79c485bd2819a317d7235a6910157ef76f4` |
| `G/LICENSE` | 1073 | `6990219379517584f561957e20a44721211c73f28d52681fb8d3b742145a98d3` |
| `G/goodwe/__init__.py` | 6348 | `368c6fd3036b45a7644913cc437e69a0cd7d850442d68a22b486d02616a04e2e` |
| `G/goodwe/inverter.py` | 16394 | `fc1463a959f3e9dc12d0e2db6ffdc8cb212657d1ae4094256ac360882a1ee023` |
| `G/goodwe/model.py` | 2540 | `550faac7b6e5f28b43d03cface8297dad632b542bc3b2667d3ae5c98416c21a5` |
| `G/goodwe/protocol.py` | 30035 | `4ddbe39da84eb87fbdad75949d674a4f8f5557bc6aebb146c3812f07d4872bd4` |
| `G/goodwe/modbus.py` | 8440 | `a96928c5f767087be4743d7976ddde9b3a533efda5890fe37d30eaad4ac131c5` |
| `G/goodwe/et.py` | 52734 | `02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc` |
| `G/goodwe/es.py` | 24463 | `e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96` |
| `G/goodwe/dt.py` | 18914 | `075eafd89fa67ca7edbc571eef52dda720b7076b6d948785a156fa801012ccfd` |
| `G/tests/test_protocol.py` | 5858 | `b481a5f1bac8ff44b8c3dcdb402df7f9f3024208cafe2d7e1dd228f6fb423029` |
| `G/tests/test_modbus.py` | 6690 | `f6a2a5092d40a37d621de11a48288623d995f68dfad21e61977ae722b0090139` |
| `G/tests/test_et.py` | 90188 | `a3d86d5dec80aec4acc87f59cdcae868781f672caebfdb436e54ddc78c93b887` |
| `G/tests/test_es.py` | 29995 | `700fc9511f762595226902db5dad106a1d2a62f20551f0ede0fef9533e11c243` |
| `G/tests/test_dt.py` | 38784 | `8010b568b28c9619532c4858ee8b25867ac2b118bea90cbf16ac3e5e65083300` |
| `P/LICENSE` | 1073 | `e9942cdf6a23348a8a17433a04179998824eb9b40efb03765bb4c984f4fd485e` |
| `P/pyproject.toml` | 1649 | `d24c73fa1ec0dfda1cc8d84df61f10b1c0a0a03714a53fa75fd5a011abf0b3b2` |
| `P/pygoodwe/__init__.py` | 21853 | `7c79908a61e3f21f6d9d4fbc9994325e22c803fda1f4724c3d3f869332106be3` |
| `P/tests/test_mocked.py` | 9050 | `3c90d4053d3781531d031ecfb0e7b0209073e96172f978a3248c3d773dccd5c7` |
| `P/tests/test_pygoodwe.py` | 7426 | `d66844c8e33867e4bf77b9d0f8bc194ee363556c8e520012ca9684c8dc2bfa34` |
| `I/LICENSE` | 1097 | `75bf759cd81b633ea2282066a0e9498795beefdd86871ad044acf0d8036235bd` |
| `I/package.json` | 2178 | `379af5e21fa0cd7b9e04de1d80b2e48128c52dac7529c418d482e7e172e0461a` |
| `I/lib/semsApi.js` | 34867 | `9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2` |
| `I/main.js` | 23848 | `a4d015b6225e36d3ea96bdbfa9c4b9d0ee8028661d77d62244bd7ea06afc4d54` |
| `I/test/unit/semsApi.test.js` | 20454 | `60c5559c362572e6c95b0cb98b93efb94a4f3e0c6311d98487808580602939f8` |
| `B/License.md` | 2155 | `4925e1cedc47560936a7b141948539c82fe6f6be2e7be0db41f0203e65feb2ca` |
| `B/apps/predbat/inverter.py` | 198414 | `8ff6f1bc384313cf5777ac212cbf6681435483a4067a541678abbc6dc8876642` |
| `B/apps/predbat/const.py` | 9147 | `93c987616d59decaefe5a78eaf41159315c4a7454f38208f8e0063189642fd1b` |
| `B/apps/predbat/control_ledger.py` | 31051 | `ac5632f1971cf9a6e9fb7b6c9637ec8a0ff4590b5ec8804f69e84ce96dc5d3ee` |
| `B/apps/predbat/tests/test_inverter.py` | 231889 | `19ad3b4eaad515ad12b57ebd304f11f9aa6773b375389ea11c1a0f8c6141c0f1` |
| `B/apps/predbat/tests/test_control_ledger.py` | 105029 | `5b0d20a554b606d203c1ae0ab8c154714c829791a030ff8a676018a683107eb1` |
| `S/AGENTS.md` | 13457 | `740a58917ee8005ed29bd0164e827980bc69275822b3235be15a71bdbb6d869a` |
| `S/pyproject.toml` | 1196 | `fd1877f765b09e9575a1c4c5abef3cf5cf18acf4f1c90c21d642cb5ee41bb457` |
| `S/src/solar_fleet/domain.py` | 8705 | `95be29846d02d4e2ee1b05040d85b3ef85dbcc797ddb74270dcd77d02e2dd3fc` |
| `S/src/solar_fleet/control.py` | 31671 | `b07fed3d7e6f3edf0b6be8f6988229fe8f8648c51299a1190565e3cc088e1535` |
| `S/src/solar_fleet/configuration_read.py` | 1621 | `edd27ebe9abecc7741c0c79021e970d7cb391fd03e7ab4deb2dcac500eb71e86` |
| `S/src/solar_fleet/control_ownership.py` | 2625 | `3c345c4058e7f01a7773741a9afede5152d48507f97eb6ccaaae9001cdfae80c` |
| `S/src/solar_fleet/administration.py` | 8055 | `e5e67db482adbed5322983076e3460e3a544d5cbd3a97fb718f5a59946b37dd6` |
| `S/src/solar_fleet/adapters/base.py` | 535 | `8b160d69f36ca6c8dbe0ad81edea8321f85135a25ef4b35e10068453401df159` |
| `S/src/solar_fleet/adapters/goodwe_local.py` | 9400 | `5d5e273fec0d68a3f35812cd1baf3e80eb95352623ad70de04d5264503ceb60c` |
| `S/src/solar_fleet/adapters/local_daemon.py` | 20174 | `ce7374b32d0ab5e192a45c6795b562a6d174145dadd32cdd8cb46a0f1b700424` |
| `S/src/solar_fleet/agent.py` | 25165 | `8f884076d8bc75e3df96828402188f946863b305e5b09279b75e98da0c10e963` |
| `S/src/solar_fleet/goodwe_local_client.py` | 20307 | `f1eff33974ad0bf93978cb1228014746bd36b331ad3242e6a16790929be7aa46` |
| `S/src/solar_fleet/adapters/goodwe_control.py` | 8986 | `a903abfdf91530cde58f15379fd132bf0fb2f63cfb8930f70c98e8b3d79ce893` |
| `S/src/solar_fleet/adapters/goodwe_plus.py` | 44460 | `b54bdef83760ae43f8cc23999ee3e4181c8849deef56e0d0b8c90d6540f24d76` |
| `S/src/solar_fleet/adapters/goodwe_settings.py` | 13613 | `b354b01f5428a74fcb701740b996cad5e76104ca0aefe8e58f1fe93fd7f7af27` |
| `S/src/solar_fleet/adapters/goodwe_information.py` | 3010 | `742c95531fbea89027d15a77fde9090b60e328486655c625fbd4013885de87df` |
| `S/tests/test_goodwe_local_adapter.py` | 14233 | `cf558980d5f0fee4fcf25c87a3147fbbea621c32165b35aab9a1e1e24d7da5c0` |
| `S/tests/test_goodwe_library_integration.py` | 1872 | `112780bb56f868bfdfe2fa749ac20fbe4c1f27e2c5c3ce959bd38d7a91919a85` |
| `S/tests/test_goodwe_control_transport.py` | 11246 | `0efbc9483cf00a72a141c969192880838cf4a04e7ce681da326130ce8e4a1274` |
| `S/tests/test_control_readback_polling.py` | 7850 | `18370f64d9214191d5a8fa0bb8e2997187dd33f1d8755be5585e9da28d5c5ce0` |

Public raw-response pins, fetched 24 October 2026 without account credentials:

| Public path | Bytes | SHA-256 |
|---|---:|---|
| `yaleman/pygoodwe/main/pygoodwe/sems_plus.py` | 12449 | `b1b58b8fca4a84200fe10240fbca093effd14ce744d218714001309ef0cdefdf` |
| `bueste/ioBroker.goodwe-sems/main/lib/semsApi.js` | 34867 | `9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2` |
| `springfall2008/batpred/main/apps/predbat/inverter.py` | 232994 | `58e1b081d69f204d85a7eb3ca50f8a80b9677b0a4be889ae7c007a6b440ec652` |

GoodWe public v0.4.10 raw-response hashes equal the corresponding local rows above; no network source was executed. Current public main hashes are content pins, not inferred Git commits.

## Authorized routing-factory slice — implemented, verification pending

The follow-up user scope allows only `src/solar_fleet/goodwe_local_client.py`,
`tests/test_goodwe_local_client.py` and this evidence note. Exact current code
was reread before editing. The owned source module contained only codecs and an
offline simulator; the live constructor call is in
`adapters/local_daemon.py:LocalDevicePoller._build_adapter()` and the generic default
port is in `agent.py:LocalDeviceCreate`. Those caller/configuration files were
not in the authorized write set. **The new factory is ready for main to wire;
the existing live constructor has not been replaced, so the live routing defect
is not claimed fully fixed.** No monkey patch or import-time side effect was
introduced to get around ownership.

Added `create_goodwe_local_adapter(address, *, transport, port=None, timeout=2.0,
retries=3, family=None, comm_addr=0, device_sn=None)` to the owned module. It
constructs the existing read-only `GoodWeLocalAdapter` without network I/O and
uses the current transport vocabulary (`goodwe_udp` / `modbus_tcp`):

| Binding | Omitted port | Explicit port behavior |
|---|---:|---|
| `goodwe_udp` | 8899 | Only 8899 is accepted; 502 or custom UDP ports are rejected because the pinned library would choose TCP. |
| `modbus_tcp` | 502 | Valid custom TCP ports are retained; 8899 is rejected because the pinned library would choose UDP. |

Ports must be actual integers in 1–65535: booleans, strings and floats are
rejected before constructing a reader. Unknown transports are rejected rather
than guessed. The factory sets the returned adapter's instance transport label
to the explicit selection. It passes timeout, retries, family, address and
binding label through unchanged; `comm_addr=0` preserves the family's upstream
default instead of substituting the generic `unit_id=1`. Timeout must be finite
and positive, retries an integer at least zero. Constructor exceptions propagate
without retries or alternate transport construction. This does not repair the
upstream async cancellation/retry defects described above or extend control.

`tests/test_goodwe_local_client.py` now contains 33 additional parameterized
cases: UDP/TCP omitted and explicit ports, custom TCP port preservation,
transport/port conflicts, invalid port types/ranges, unknown transport, option
validation, family/address/binding/timeout forwarding, preserving the family
address default and propagating constructor timeout/cancellation without a
fallback. Its new fixture records constructor arguments and blocks stream
connections/datagram sends; all new addresses are documentation-only
`192.0.2.42`. Tests have **not been executed**. No build, linter or hardware
verification was run; main owns consolidated verification.

The pre-existing source body starting at `OPERATION_MODES` and the entire
pre-existing test body starting at `test_modbus_crc16_and_frame_codec` were
compared with the start-of-slice in-memory snapshots and are byte-for-byte
unchanged. This preserves the earlier dirty compiler withdrawal, simulator and
API regression work. Only the module description/imports/new constant/factory,
new test imports/cases and this note were edited by this slice.

Main's exact remaining integration is to call this factory for the existing
GoodWe reader path and preserve port omission until transport-specific default
resolution. Do not convert an explicit UDP port 502 to 8899: reject it. The
current API already fills omitted ports with 502, so that value alone cannot
distinguish omission from an explicit conflicting value. Correct that at the
caller/configuration owner. Keep the generic `modbus_tcp` poller route intact;
this factory does not redirect every Modbus binding to a GoodWe driver. Exercise
the actual caller's omitted-port and explicit-port paths during integration.

Before/after SHA-256 pins for this slice (complete bytes):

| Path under SolarOne root | Before | After |
|---|---|---|
| `src/solar_fleet/goodwe_local_client.py` | `f1eff33974ad0bf93978cb1228014746bd36b331ad3242e6a16790929be7aa46` | `2a91497050734dee9c91f2bec1b7a0a24b1432935cfb0f69a49cf098d742298e` |
| `tests/test_goodwe_local_client.py` | `a23e7b2ce95bf9261b20c804f335a096d0a7a52ef5da27db2e6e459aec5b6880` | `936f30d1449e5933dcecf597c4378680ab2fba5a3139a2913f425bce164ac4a9` |
