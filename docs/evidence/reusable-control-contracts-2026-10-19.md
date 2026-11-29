# CTL-29 — reusable control definitions and indexed device bindings

19 October 2026. Core engineering and isolated simulation only; no real device
write, acceptance promotion, production credential access or vendor control trial.

## Implemented

- Existing ProfileRegistry now separates shared versioned ControlDefinition
  from per-device ControlBinding/AcceptanceRecord. No new parallel engine.
- Plugin composition accepts reusable definitions/bindings atomically alongside
  the legacy ControlProfile API. Equal legacy contracts are interned without
  changing returned profile IDs/versions. No serial-specific branches/compiler.
- Binding pins definition ID, version and canonical content digest. A version
  update cannot silently change the meaning of an existing accepted binding.
- Exact device/connection/vendor-ID index replaces full-fleet candidate scans;
  complete compatibility identity, independent review, expiry, role, semantics,
  ambiguity and readback requirements remain enforced.
- Per-binding and shared-definition revocation are separate. Existing command
  engine revalidates capability after preview and before execution.
- Revalidated owned input snapshots and defensive returned copies prevent
  callers from mutating constraints, evidence or acceptance after registration.
- No new UI card, route, stylesheet, grant endpoint or hardware capability.

## Verification

Consolidated backend selection: **246 passed in 18.28s**, two dependency
deprecation warnings. Files: test_reusable_control_profiles,
test_capability_profiles, test_control, test_control_integration_disable,
test_extension_data_stream, test_schedule_planning, test_control_workspace,
test_device_workspace, test_controller (all under tests/, via pytest -q).

New cases include all compatibility identity fields, device/connection scope,
digest/version mismatch, atomic plugin failure, mutation isolation, expiry,
ambiguity and revocation. A synthetic registry containing **10,000 bindings and
one definition** rejects any whole-dictionary iteration during target lookup;
resolve/candidates/explain succeed using indexed access. This is a structural
lookup regression, not a throughput/memory benchmark or a fleet SLA.

The command-engine simulator verifies both successful preview → send → fresh
readback and definition revocation after preview blocking all sends. The first
run failed because that test's declared readback field did not match its
simulator; the fixture was corrected, not the engine's readback safety check.
The negative case asserts the specific capability rejection, not any exception.

Existing browser contracts: **13 passed in 20.50s** using isolated fixtures:
ui_tests/test_control_task_layout.py and ui_tests/test_clear_ui_contract.py.
Ruff scoped to the changed Python implementation/test passed. Wheel and sdist
build passed. Current runtime/JS/whitespace receipts are in the backlog checkpoint.
No full backend suite or new live UI/hardware verification in this batch.

## GoodWe boundary and next work

Rechecked the pinned public SEMS client at
[sems_api.py](https://github.com/TimSoethout/goodwe-sems-home-assistant/blob/72c06c72caf0600272ca2ac17db6474af60d59ae/custom_components/sems/sems_api.py).
Its setter posts address/function/value maps with waitingForDevice and treats
a non-null response as success. That behavior does not establish a durable
device application receipt or fresh configuration readback. No retry behavior
or new vendor implementation was copied from it in this batch.

GoodWe compiler/send/result/fresh-readback still need a verified transport
contract. The local library work from CTL-28 does not fill that cloud gap.
User authorization already exists; it is not the missing piece. Reusable
definitions reduce duplicated engineering, but do not automatically accept
every serial, firmware or account. Safe physical acceptance remains separate.
