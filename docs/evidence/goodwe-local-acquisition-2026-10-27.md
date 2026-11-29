> Superseded for repair status later27October: [production protocol repair](goodwe-protocol-repair-2026-10-27.md).
> This prerequisite note records the earlier unchanged production snapshot.
> The main follow-through now binds repaired transport before discovery. The11
> original strict xfails were converted to direct upstream-defect characterization;
> separate repaired-path tests have no xfails. Uncached route proof, configuration
> acquisition producer, cloud results and physical control remain unresolved.

# GoodWe local acquisition prerequisite — 27 October 2026

## Decision and bounded handoff

**No production acquisition producer is justified by the inspected contracts.**
Neither `adapters/goodwe_local.py` nor `goodwe_local_client.py` was changed.
A wrapper around `read_setting()`, a library name, or a locally generated
transaction label would not supply the missing evidence. Actual SEMS+ cloud
control remains incomplete; local telemetry does not complete or replace it.

This slice adds only this note and `tests/test_goodwe_local_acquisition.py`.
Main retains cloud/UI/browser/runtime and integration; Euclid retains sharing BE.
The explicit four-file write restriction takes precedence over the repository's
usual checkpoint/roadmap updates: those shared documents were read, not edited.
Existing dirty files were preserved. Repository inspection: branch
`fix/real-data-engine-integration`, HEAD
`2e6b893d13aeeb92a7370625546d7e652770c6c1`; HEAD is not the dirty-source snapshot.

Read `AGENTS.md`, the current vendor-backlog checkpoint,
`research-architecture-report.md`, `implementation-status.md`, the scoped
[26 October result follow-up](goodwe-result-contract-followup-2026-10-26.md),
and relevant local-protocol sections of the existing
[reuse assessment](goodwe-control-reuse-2026-10-24.md). This is an executable
follow-up to those findings, not another survey of cloud bundles or projects.

## Actual production path and shared contracts

| Inspected owner | Current behavior / missing connection |
| --- | --- |
| `adapters/local_daemon.py:LocalDevicePoller._build_adapter` | `goodwe_udp` calls `create_goodwe_local_adapter`; `modbus_tcp` still selects the generic `ModbusTcpPoller`. The factory's TCP option is not a registered GoodWe configuration/control route. |
| `goodwe_local_client.py:create_goodwe_local_adapter` | Validates selected transport/port and constructs the existing reader without I/O. It supplies neither a reviewed field policy nor exact hardware identity. The old parameter compilers still raise `GOODWE_LOCAL_CONTROL_CONTRACT_UNAVAILABLE`; the legacy client remains an offline simulator. |
| `adapters/goodwe_local.py:GoodWeLocalAdapter` | Caches a **driver**, serializes reads, calls `read_runtime_data()` and returns `TelemetrySnapshot`. `discover()` returns model/serial/family but drops available protocol/firmware details. `device_sn` is an application binding label, not an expected hardware serial. There is no `configuration()`, `configuration_acquisition_policy()` or `send()` producer. `LOCAL_REALTIME` telemetry does not admit a configuration read. |
| `configuration_read.py:read_configuration` | Guards the call, opens the optional acquisition scope, validates a `Configuration` and seals matching proof. It does not turn a library scalar into proof. |
| `configuration_acquisition.py` | Requires a reviewed policy tied to the complete device binding and exact field addresses; every returned field needs actual request/response digests, correlation and bounded monotonic timing. Admission is object/process/scope specific. A plain configuration, controller receipt time or fake device clock is insufficient. |
| `control_receipts.py` and `tests/test_synchronous_control_receipts.py` | A typed synchronous confirmation can replace an invented cloud order ID, but still requires independent fresh readback. The receipt DTO validates context/time; the native producer must first validate a real device reply. No GoodWe local writer currently does that. |

The common acquisition and synchronous receipt contracts now exist. The missing
work is the native evidence producer, reviewed applicability and actual routing,
not another change to domain/security/core freshness rules.

## Concrete reuse result and newly executed evidence

The MIT `goodwe==0.4.10` dependency, pinned upstream revision
`66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6`, packaged license and existing notices
remain intact. No dependency upgrade, fork or copied third-party subsystem was
introduced. The authorized `before_project/goodwe-master` source was imported
only for isolated tests, with bytecode disabled and all network blocked.

| Exact implementation inspected | Result |
| --- | --- |
| `goodwe/et.py:936–1000`, `ET.read_setting/_read_sensor/read_settings_data` | Selected settings issue a register read each time and reuse the active descriptor/decoder. Two synthetic reads of `work_mode` at 47000 return **0 then 2**, confirming useful decoder reuse and no Python value-cache reuse on that selected path. Scalar results discard the raw exchange; bulk reads can return `None` for failed fields. This proves no logger/device cache semantics. |
| `goodwe/protocol.py:665–700`, `goodwe/modbus.py:212–264` | TCP injects an ID on send but its validator lacks the expected ID/unit. Six independent cases pass validation: wrong transaction, wrong unit, wrong protocol ID, malformed MBAP length, trailing byte and coalesced second frame. A wrong-ID reply also reaches the actual ET scalar decoder. |
| `goodwe/protocol.py:ModbusRtuReadCommand`, `goodwe/modbus.py:validate_modbus_rtu_response` | Valid-CRC replies with wrong unit or wrong AA55 prefix pass. A delayed same-width reply for 47510 cannot be distinguished from a 47000 reply by this read-response shape. A controller nonce does not add an echoed address/transaction ID to the wire. |
| `goodwe/protocol.py:UdpInverterProtocol.send_request`, `TcpInverterProtocol.send_request`, `ProtocolCommand.execute` | At the real protocol methods, cancelling a pending read causes a second in-memory send in **both** transports with retries=1; the operation then completes instead of propagating cancellation. Adapter-level fake-driver cancellation tests do not exercise this defect. No write command was sent, including in these tests. |
| `goodwe/es.py:291–296`, `ES.read_setting("time")` | Returns naive host `datetime.now()` without calling the device reader. The test confirms zero exchanges. This must not become a source timestamp. |

The new tests include **11 strict expected failures** expressing the required
protocol behavior (six TCP, three UDP, two cancellation cases). They intentionally
record unmet prerequisites. Three passing new tests establish selected ET reuse,
the wrong-ID decoder exposure with shared freshness rejection, and the ES host
clock boundary. They do not certify a producer or change production behavior.
Source-pin mismatch fails the fixture rather than being accepted as an expected
assertion failure. With the optional package absent, these 14 cases skip; no
test fetches or installs it automatically.

## Exact prerequisite before a production producer

1. **Establish the uncached route contract.** Identify the selected local
   inverter/logger/firmware/protocol/unit route and evidence that the requested
   configuration registers are read from that inverter during the exchange.
   ET's Python path has no value cache; that does not prove a dongle/gateway
   performs an uncached downstream read. The inspected sources provide no such
   guarantee for an actual selected production route. Do not infer it from TCP,
   an IP address, an ET class, SEMS inventory or equality with a requested value.
2. **Repair the actual transaction boundary before returning proof.** A reviewed
   TCP command/protocol implementation must capture the bytes actually sent
   *after* ID injection, associate the full reply with that attempt/connection,
   and validate transaction ID, protocol ID, applicable unit, function, byte
   count and complete frame boundaries. Handle fragmentation and coalescing
   explicitly; reject unbound/trailing frames. A second call to
   `request_bytes()` changes the ID and is not a capture of the prior send.
   Any length quirk needs independently reviewed applicability, not the current
   blanket bypass. UDP/AA55 remain ineligible for this strict TCP policy until
   an equivalent evidenced correlation mechanism exists.
3. **Fix cancellation at both protocol layers.** Propagate external cancellation
   through `send_request()` and `ProtocolCommand.execute()`, close the transport
   and cancel timers. A future writer must make one guarded physical attempt;
   hidden library retries cannot bypass `before_send`. Setting retries=0 alone
   does not repair `execute()` converting cancellation into a request failure.
4. **Add the native reader in `GoodWeLocalAdapter`, not a value wrapper.** Only
   after 1–3, supply `configuration_acquisition_policy(device)` and
   `configuration(device, *, dynamic_read=True)` through the existing adapter
   lock. Bind a reviewed immutable field map to exact hardware/protocol/firmware
   and routing metadata; validate hardware serial separately from `device_sn`.
   Reuse selected active library descriptors, widths and decoders, not arbitrary
   `modbus_N` escape hatches or bulk dictionaries with missing values. Capture
   per-field send/validated-receive monotonic bounds and hash actual request and
   response bytes in memory. Reject partial/error/identity-changed reads before
   calling `record_configuration_acquisition()`. Leave `device_timestamp=None`
   and `freshness_verified=False`; let the shared guarded scope seal completion.
   Preserve legitimate zero. No serial-specific acceptance branch is needed.
5. **Route it explicitly before claiming production use.** The factory currently
   constructs only a telemetry reader; the local daemon does not register a
   configuration/control adapter for the shared engine. Preserve explicit
   transport/port selection and the existing generic TCP route. Wiring that
   engine binding involves owners outside this four-file slice; do not claim
   that adding a method here would make the actual cloud control path work.
6. **Keep write receipt/readback separate.** The library's write methods discard
   the protocol reply and return `None`; a 0x06 echo or 0x10 address/count reply
   cannot serve as fresh configuration. A later reviewed writer must validate
   the exact planned native call before producing `SynchronousReceipt`, retain
   unknown-outcome quarantine, then perform the independent read in 4. The
   production compiler mappings, shared authorization and commissioning gates
   remain mandatory. This slice enables none of them.

The next work can start at these specific protocol methods and selected route
evidence. There is no reason to repeat the full SEMS/public-source audit or run
another settings probe to rediscover this boundary.

## Primary-source delta and pins

The available web reader reopened the maintainer's
[release listing](https://github.com/marcelblijleven/goodwe/releases),
[pinned protocol source](https://github.com/marcelblijleven/goodwe/blob/66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6/goodwe/protocol.py),
and [pinned validator source](https://github.com/marcelblijleven/goodwe/blob/66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6/goodwe/modbus.py).
The listing returned v0.4.10 as latest; no upgrade was selected. The
[Modbus Organization implementation guide](https://www.modbus.org/docs/Modbus_Messaging_Implementation_Guide_V1_0b.pdf),
§§3.1.3 and 4.4, establishes transaction pairing/header semantics; it does not
establish GoodWe logger acquisition/cache behavior. That missing route guarantee
remains distinct from the now-executed validator defects. No account endpoints
or official SEMS bundles were re-probed. A separate shell attempt to compare
public whole-file bytes failed DNS resolution; no new public byte-equivalence
claim is made from that attempt. Local source hashes were checked by the tests
against the existing release-matched pins below.

| `before_project/goodwe-master/goodwe/` file | SHA-256 |
| --- | --- |
| `protocol.py` | `4ddbe39da84eb87fbdad75949d674a4f8f5557bc6aebb146c3812f07d4872bd4` |
| `modbus.py` | `a96928c5f767087be4743d7976ddde9b3a533efda5890fe37d30eaad4ac131c5` |
| `et.py` | `02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc` |
| `es.py` | `e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96` |

Production files unchanged by this slice, SHA-256 at inspection:

- `src/solar_fleet/adapters/goodwe_local.py`:
  `5d5e273fec0d68a3f35812cd1baf3e80eb95352623ad70de04d5264503ceb60c`.
- `src/solar_fleet/goodwe_local_client.py`:
  `2a91497050734dee9c91f2bec1b7a0a24b1432935cfb0f69a49cf098d742298e`.

## Verification receipt

Existing Python 3.14 runtime; no package/runtime installation. Reproducible
scoped command (all identities/frames are synthetic; network is denied):

```sh
PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=src:~/Downloads/before_project/goodwe-master \
/opt/homebrew/opt/python@3.14/bin/python3.14 -m pytest -q -p no:cacheprovider \
  tests/test_goodwe_local_acquisition.py tests/test_goodwe_local_adapter.py \
  tests/test_goodwe_local_client.py tests/test_goodwe_library_integration.py \
  tests/test_configuration_acquisition.py tests/test_synchronous_control_receipts.py
```

Result: **181 passed, 11 xfailed, one existing Starlette/httpx deprecation
warning, 15.18 seconds**. Expected failures are upstream prerequisites, not
accepted correlation/acquisition behavior. An initial Ruff check found one
multiline-import formatting issue; corrected without changing test behavior.
Final verification:

- Final affected rerun after the import-format correction: **3 passed,
  11 xfailed in 0.15 seconds**; overlaps the consolidated result above.
- Ruff on the new test and both authorized production files: **all checks
  passed**. Both new-file whitespace checks emitted no diagnostics
  (`git diff --no-index --check`, exit 1 for the new-file differences).
- Both production SHA-256 values were rechecked and still match the inspection
  values above. Files are stable for main's full BE integration run.

No full BE suite, package build, application restart, browser/account/LAN/hardware
access, physical command, retention/auth change, commit or push was performed.
No raw device payloads were retained. This is source and memory-transport test
evidence only; no new physical or cloud control acceptance is claimed.
