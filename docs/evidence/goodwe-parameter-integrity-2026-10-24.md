# GW-43 sidecar 2 — GoodWe parameter observation integrity

Main consolidation receipt: initial fullBE3556pass/2fixture failures included
this slice; after correcting the two alarm fixtures, final affected214BE passed
56.62s, including both parameter files and all55 new parameterized cases. The
sidecar's original authored/not-run journal below is preserved as history.
[Main verification and remaining acceptance](goodwe-detail-alarm-hierarchy-2026-10-24.md).

24 October 2026. Bounded independent source/implementation slice; **tests
authored, not run**. Main owns consolidated verification, shared core/UI,
runtime recovery and global checkpoints/registries. This sidecar did not touch
those owners or start another agent.

## Evidence boundary and current primary caller

Read root AGENTS, the architecture/status caveats, the current backlog pointer,
GW-42 control integration, control-reuse and SEMS result-research notes, the
production inspector/observation types, GoodWe single-use read permit and API
regressions. GW-42's sanitized live projection is prior evidence, not a live
request made in this slice. It has two requested groups with the same addresses
but distinct function aliases; a response contains both `data[address]` and
`resultValues[sn][address]`.

Re-fetched the public official caller as source text only:

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| [Official index.24a8e985.js](https://semsplus.goodwe.com/assets/js/index.24a8e985.js) | 242816 | `802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6` |
| [Pinned HA sems_api.py](https://raw.githubusercontent.com/TimSoethout/goodwe-sems-home-assistant/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py) | 103748 | `b7a7feebef4969ecfad1deb878c1d545e28002935b60c37265f08f486bf2d034` |

The official cache and explicit getters both select `resultValues[sn]` after
unwrapping the HTTP outer `data`. The companion inner `data` is not consumed.
Explicit whole-address requests carry `sn`, `addresses`, `addrFuncMap` and an
empty `bitAddresses`. Menu traversal populates each address-to-function
association from the same row's `address` and `id`. The caller also dispatches a
single-item refresh by the item's ID. No new endpoint, address or function
constant was introduced, and no proprietary JavaScript was copied or executed.

The local before_project collection does not contain this HA project. The pinned
public file above was therefore inspected directly rather than claiming a local
HA checkout existed. Also inspected the relevant monitoring-client source in:

| Local before_project source | SHA-256 | Applicability |
| --- | --- | --- |
| `ioBroker.goodwe-sems-main/lib/semsApi.js` | `9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2` | Legacy/SEMS+ monitoring transport; no implemented parameter getter/`resultValues` decoder in this file. |
| `pygoodwe-main/pygoodwe/__init__.py` | `7c79908a61e3f21f6d9d4fbc9994325e22c803fda1f4724c3d3f869332106be3` | Legacy monitoring/readings; no battery function/parameter decoder in this file. |

No upstream runtime was imported or run. Existing notices/pins stay unchanged;
this is an independent small decoder change, not a source transplant. Main may
link this receipt in its global source registries during consolidation.

## Concrete defect fixed

`inspect_group()` previously counted address collisions, but not reused
function identities. Consider two supported numeric menu rows:

```text
end_charge_soc:             address_A, function_A
bat_immediate_charge_power: address_B, function_A
```

Their different addresses passed the existing uniqueness test. Production code
then constructed both address entries with the same function ID and could
publish two independently labelled numeric observations from the response.
This is an unhandled contradictory association in SolarOne's supported
one-function/whole-address projection. The existing address-collision guard
does not cover it. It is a synthetic counterexample derived from the actual
production path; no claim is made that the current customer menu contained it.

The decoder now counts function IDs in the complete menu scope, including
unknown, action and indexed rows. A supported numeric row whose ID is reused
becomes `ambiguous`, as with an address collision, and is omitted from the
parameter request. An unsolicited response value cannot resurrect it. An
unaffected numeric row remains readable; a wholly ambiguous menu makes no
parameter request. Counts are local to each group inspection, not global
device/family rules. Duplicate known numeric keys retain their existing hard
rejection. No new semantics for multi-address functions are invented.

This fixes an actual missing ambiguity check; it does not add general control
support, alter the engine's Configuration proof or grant write authority.

## Audited behavior intentionally preserved

- `resultValues` must identify exactly the requested serial; an optional `sn`
  must agree. A malformed/foreign/extra-device result does not fall back to the
  companion `data`. Values from the two representations are **not** merged or
  required to compare equal: the current primary caller selects only one.
- Missing address, null, empty row list and a missing/null row value remain
  individually unavailable. Numeric zero and plain decimal string zero remain
  zero. Booleans, nonfinite/overflow values and unsupported strings raise an
  integrity error, rather than turning into zero or becoming missing. One
  unindexed row is supported; duplicate rows and bit/index selections keep
  their existing rejection.
- Each battery group retains its advertised index/menu and its own
  address/function map. The regression uses the GW-42 same-address/different-ID
  shape and ensures a later group's missing value cannot borrow a prior group
  value or companion `data`.
- Cache inspection remains `VENDOR_CACHE`/`cached`; an explicit request remains
  `VENDOR_REQUEST`/`reported`, requires `resultValues`, and never falls back to
  the cache endpoint. Neither yields device time, command acknowledgement,
  fresh engine readback or `control_eligible=True`.
- Existing route/plant checks run after reads as well as before subsequent
  reads. Scope loss after discovery, the second menu or the second value
  response must reject the whole inspection rather than return a seemingly
  successful partial observation. Permit cleanup and lock release remain
  mandatory. API binding/session/adapter revalidation is unchanged.
- Existing eight-group, menu-depth/node and 200-function bounds remain. The
  change adds only bounded local counting. It adds no I/O, retry, polling,
  automatic fallback, serial branch, control or persistence.

## Files changed and authored regressions

1. `src/solar_fleet/adapters/goodwe_settings.py`: function-identity ambiguity
   checking alongside existing address ambiguity.
2. `tests/test_setting_observation_integrity.py`: cache/requested collisions
   against another numeric, unknown, action or indexed row; authoritative
   nested result values with absent/null/empty/string/numeric zero cases;
   scalar/row boolean, nonfinite, overflow and unsupported-string rejection.
3. `tests/test_requested_settings.py`: dynamic per-group function maps with
   reused addresses; plant authority loss at three read boundaries; conflicting
   nested serial/result shapes without cache/companion fallback.
4. This evidence note.

Six new test functions expand to **55 authored parameterized cases**. Synthetic
HTTP uses MockTransport and existing fixture identities only. The nonfinite
cases directly call the production decoder because httpx's JSON encoder rejects
nonfinite JSON before the adapter could receive it. Existing test bodies are
preserved, apart from imports/module description required by these additions.

**No tests, lint, syntax check or build were run by this sidecar**, as requested.
The production change and the regressions are unverified until main's
consolidated run. Suggested affected coverage includes both edited test files,
`tests/test_configuration_inspection.py` and the existing declared-range and
configuration API boundary tests; main chooses its consolidated command.

No runtime database/process, secret, browser, vendor account, LAN or physical
device was accessed. No raw vendor payload or live identifier was retained.

## Remaining contract

No inspected source or GW-42 projection establishes device acquisition time,
no-cache measurement or correlated command-result evidence. The requested
endpoint name, equality of companion values and `traceId` cannot supply those.
Keep observations outside engine Configuration/ACK acceptance. Likewise,
multi-address or bit/index functions require an explicit descriptor/result
contract before relaxing ambiguity; repeated IDs are not guessed into a model
profile. This slice does not claim whole-GoodWe/hardware acceptance.
