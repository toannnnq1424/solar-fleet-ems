# GW-42 — shared control boundaries and operational UI

24 October 2026. Independent implementation; no physical command was sent.
This is a software/live-read receipt, not whole-GoodWe or pixel-parity acceptance.

## Implemented

- `control_receipts.py` adds a typed synchronous protocol reply, distinct from a
  cloud order ID. Canonical call digests, dispatch bounds, strict online/type
  validation and immutable plan/binding scope are checked. Only small command
  audit metadata is durable. Independent fresh configuration is still mandatory.
- The shared engine keeps actual asynchronous orders and supports mixed steps.
  It never invents a cloud order or polls a fake one for synchronous replies.
  Readback must be later than completion of the last send. A later unsent step
  cannot erase an earlier dispatch when no asynchronous order IDs exist.
- Reconciliation requires evidence covering every call, an aware nonfuture
  TIMEOUT boundary, unchanged authority/binding and fresh typed configuration.
  The same semantic/tolerance comparison is used by execution and reconciliation.
  Preview-time observations, bool-as-number, missing/nonfinite values and partial
  dispatch evidence cannot release unknown-outcome quarantine. Extra configuration
  fields are not persisted as command readback.
- Journal optionally displays confirmation counts in its existing detail drawer.
  Legacy plans remain readable without coercing them into accepted command proof.
- GoodWe local telemetry construction now preserves an omitted port through API,
  persisted startup and actual daemon factory. UDP defaults to8899, TCP to502;
  explicit ports are retained and conflicts rejected before construction. The
  effective port is visible in the existing collector view. No LAN discovery or
  local device was registered during live QA.
- `DeviceInformation.reported_name` is an optional bounded display observation
  from the exact native `deviceName` row. Shared equipment naming prefers operator
  names, then reported aliases, then generated labels. Natural ordering/search
  never mutate the original serial, target ID, identity or capability. No serial
  branches or one-compiler-per-inverter logic were added.

## User-directed UI correction in this same batch

The user rejected deployment/debug prose on operational pages and supplied seven
additional SEMS+ references. Technical coverage counters, cache/readback policy,
firmware internals and interpretation notes now live under closed Technical
details. Existing source-time/error/unknown semantics remain enforced in code.
The main view uses a compact source/update strip, an aligned settings toolbar,
Poppins typography, tinted battery-group headings and distinct value hierarchy.
Vendor metadata uses four labelled facts instead of a paragraph wall. Nine
parameter groups share one equipment-record action; warnings/buttons are not
repeated nine times. A shared Data & control policy is reachable from Help,
including the mobile account menu. No new route/sidebar/stylesheet was created.
Action-specific errors and unavailable editing remain visible; styling does not
enable unsupported control. The images are guidance, not fabricated live data.

## Sources and reuse

[Local GoodWe/Predbat assessment](goodwe-control-reuse-2026-10-24.md) pins actual
source files and describes TCP correlation, UDP limitations and hidden retry
behavior. [Current SEMS upstream assessment](goodwe-sems-result-research-2026-10-24.md)
compares stable11.13.0 and prerelease11.13.1-beta.1 with the earlier pin. Setter
and getter result limitations remain; upgrading alone does not fix them.
No new source transplant/dependency was introduced. Existing MIT notices and
the user-reported purchased Predbat entitlement remain unchanged.

The official public files were fetched as text, not executed or copied:

| File | SHA-256 |
|---|---|
| index.24a8e985.js | 802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6 |
| index.module.6ad0f92a.js | 28e5b1b8d7fb1fb06546e005c1d5bd2fceebfa53d7171ec56faf861591214a64 |
| index.2f47e142.js | bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb |

The public setter uses waitingForDevice but its UI ignores returned data and
echoes the selected input optimistically. This is not sufficient evidence for
SolarOne command verification. `traceId` is not promoted to an order ID.

## Authorized live reads

Normal SEMS+ and SolarOne sessions were available; no credentials were extracted,
reset or entered in test fixtures. The native control/battery menu was inspected
without editing switches/fields or saving. Live reported model/name information
was read using the existing SolarOne action. Inventory reload showed native
inverter aliases associated with the correct serials; generated serial order
previously disagreed with native numbering. This changes presentation only.

A temporary READ ONLY wrapper observed at most four existing getter responses,
with no additional vendor endpoint/request. Only bounded key/type trees and
RAM aliases were retained in ignored work output, never scalar settings, headers,
identifiers or raw payloads. Two initial cache records lacked request projection
because the probe initially accepted string JSON while the caller supplied bytes.
The decoder was corrected; the total-four budget survived restart. Those reads
were not replayed to manufacture a complete cache request record.

One explicit requested-settings action then returned two groups. Actual shape:

```text
request: sn=device_A, addresses=[address_A,address_B],
         addrFuncMap={address_A:function_A,address_B:function_B},bitAddresses=[]
response: code="00000", description=STRING, traceId=STRING,
  data: {sn:device_A, data:{address_A:ZERO_NUMBER,address_B:ZERO_NUMBER},
         resultValues:{device_A:{address_A:[{value:ZERO_NUMBER}],
                                 address_B:[{value:ZERO_NUMBER}]}}}
```

The other group reused addresses with distinct function aliases. The returned
end-charge SOC zero was outside its declared1–100% interval. No device acquisition
timestamp, application timestamp, stable command-result ID or documented uncached
transaction proof was present. Both requests remain inspection observations,
not fresh `Configuration` proof. No GoodWe production receipt producer, mapping,
commissioned identity or control grant was enabled on this evidence.

## Verification and recovery

- Initial scoped BE445pass/1fail was a startup-fixture ordering assumption;
  exact device-to-port assertions corrected it. Local API/poller39pass/7.23s.
- Initial full BE3475pass/17fail/516.63s exposed the journal legacy-plan regression.
  The optional receipt projection was corrected; affected113pass/37.33s, including
  legacy-plan/canary preservation. A replacement full run is being collected.
- Initial scoped UI70pass/115.53s covers receipt journal, reported names, local
  ports, control and selector contracts. Later UI hierarchy code has a separate
  receipt and must not be described as covered by those70 cases.
- Replacement full BE3494pass/620.94s,17warnings; durable
  `work/qa-gw42-be-full-final.xml`. After the last fleet-only display projection,
  final metadata/ACL/workspace186pass/29.56s,2warnings. No claim that the3494 run
  included that subsequent GET projection; no new control path followed it.
- Final scoped UI100pass/172.99s, `work/qa-gw42-ui-final.xml`; prior-information
  display17pass/31.73s; compact groups/mobile Help13pass/21.51s. Overlap is not
  additive. An initial hierarchy run53pass/1fail found mobile Help hidden by
  the compact header; the account menu now provides the same Help action.
  Final identity/control copy23pass/36.41s after moving the last identity caveat
  into its existing disclosure; no overlapping counts are added.
- The probe process was stopped after its four-slot budget, port vacancy was
  checked, and the controller restored to vanilla READ ONLY. A later fleet GET
  projection required one final verified restart: PID88285,HTTP200. Ordinary
  session reuse worked; native parameter view now immediately shows the qualified
  prior name/model at its original13:57 receipt time, with no new vendor request.
  Shared control picker names match the native aliases; clicking a function tile
  selects the existing form and does not send a command.
- Counts-only after live reads: commands/samples/observation receipts/rows/payloads,
  local devices/protocol receipts and durable latest/station/report snapshots0.
  Policy remains VENDOR_ON_DEMAND. No purge/quota increase or new hardware write.

Ruff,81JS syntax, registry comparison and code-inventory regeneration passed.
Final contrast/configuration12UI passed24.70s after visual QA found a legacy
table header overriding dark-theme tokens. Scoped header specificity and ink
tokens now meet4.5:1 in both tested themes (earlier measured1.82dark/4.487light
failed; thresholds were not weakened). Empty-firmware notes are technical-only.
Final wheel/sdist build and package privacy audit passed; required module/assets
match current source byte-for-byte and the packaged registry matches docs.
No runtime DB/work/probe/HAR/cookie files are packaged. Source size is not an
acceptance percentage. Native screenshots remain outside Git/package,
in this chat's artifacts; no live identifiers are copied into evidence.

Runtime is one vanilla READ ONLY controller on8765, not the temporary probe.
Preserve existing data policy and command audit;
do not replay purge/quota/history/settings actions. Full GoodWe physical control,
direct endpoint/profile proof and full reference parity remain open engineering
and acceptance work, not missing user permission.
