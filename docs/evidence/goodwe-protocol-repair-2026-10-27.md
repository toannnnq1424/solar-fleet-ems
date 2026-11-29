# GoodWe local transport repair — 27 October 2026

## Production integration

`goodwe_transport.py` is a bounded SolarOne override around the pinned optional
MIT goodwe0.4.10 library. `GoodWeLocalAdapter._get_inverter()` binds the connector
before the first discovery I/O. Upstream family selection, request encoding and
ET/ES/DT sensor decoders remain reused. The cloned connector/discovery functions
share a private namespace containing the reviewed driver subclasses; installed
module globals/classes/functions are unchanged. Callable dependency-injection
objects retain their existing contract. No whole source fork or dependency
upgrade was needed.

This is a concrete production path change, not another prerequisite-only note.
The separate upstream characterization in test_goodwe_local_acquisition.py stays
separate: its11 original expected failures were converted to explicit passing
characterization assertions for the unchanged dependency; these tests prove
the upstream defects, not repair or hardware acceptance.
`test_goodwe_protocol_repair.py` has no expected failures and exercises the
transport actually used by the SolarOne factory, with every socket blocked.

## Repaired behavior

- Capture the exact TCP request bytes after transaction-ID injection once per
  attempt. Validate transaction/protocol/unit/function, byte count, MBAP size,
  total frame bounds and correlated exceptions. No generic bad-length allowance.
- Accumulate arbitrary TCP fragments within one original response deadline and
  a260-byte bound. Reject oversized/coalesced/trailing data in the received ADU.
  Each completed attempt closes its connection; later data/callbacks from that
  generation cannot affect the next exchange. This does not claim to inspect
  bytes arriving after connection close or infer gateway cache behavior.
- Validate complete UDP headers/unit/CRC/function/length and AA55 reply type and
  checksum. Never splice independent datagrams into a synthetic frame.
- Propagate cancellation at protocol and command layers during connect, response
  wait or lock wait. Cancel timers/close the owned transport without retrying or
  releasing another task's lock. Configured read timeouts/refusals remain bounded
  explicit retries, using a new connection and TCP ID per attempt.
- Admit only register reads1–125 and the known AA55 info/runtime/settings reads
  before connecting. Local write commands are rejected before I/O, regardless
  of library retry settings. This telemetry adapter does not bypass the shared
  command engine. Legacy failure counters remain compatible.
- Keep real zero values, driver metadata and existing optional-dependency
  unavailable behavior. Family probe arguments include the missing comm_addr
  slot so timeout/retry settings reach the intended parameters.

## Unresolved boundaries

UDP register read replies have no register/transaction identifier. A same-width
late reply cannot be made distinguishable by software: it remains ineligible as
configuration-acquisition proof. Strict TCP framing establishes association of a
reply to an exchange; it does not establish uncached downstream acquisition on an
unverified logger route. No local configuration-acquisition producer, setting
compiler, write receipt or physical capability is enabled. The current SEMS+
cloud result/compiler gap remains independent.

## Provenance and licensing

Derived from Marcel Blijleven's MIT goodwe transport interfaces at pinned release
0.4.10, revision66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6. Packaged full notice:
`src/solar_fleet/data/licenses/goodwe-MIT.txt`; THIRD_PARTY_NOTICES and both source
registries updated. Source inspected from the user-authorized before_project
collection. Local release-matched SHA256 pins:

| File under goodwe-master/goodwe | SHA256 |
|---|---|
| protocol.py |4ddbe39da84eb87fbdad75949d674a4f8f5557bc6aebb146c3812f07d4872bd4|
| modbus.py |a96928c5f767087be4743d7976ddde9b3a533efda5890fe37d30eaad4ac131c5|
| et.py |02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc|
| es.py |e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96|

A current web re-open of the exact GitHub protocol/connector URLs returned cache
miss in this main pass. No new public-byte/version claim follows from that failed
fetch; existing pinned source and executed memory-only tests are the basis.

Receipts: work/gw57/be-protocol-initial.log and be-protocol-final.log, final
follow-up checks/checkpoint. No physical request, LAN scan, vendor credentials,
payload export, upstream install mutation or hardware acceptance.


Final verification:287 affected BE cases passed/2existing dependency warnings
in203.24s, including the production-bound repair, optional driver reuse, original
upstream characterizations, sharing/mutators and control workspace. All use
synthetic identities and denied network. This scope has no xfails. Ruff passed;
new module bytes and MIT notice are present in the validated wheel/sdist. Current
runtime is READONLY; no configured local endpoint/hardware request was exercised.
