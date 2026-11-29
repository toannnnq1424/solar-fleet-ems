# CTL-28 — original GoodWe source reuse and incorrect local packets

18 October 2026. No live LAN probe, hardware write or GoodWe acceptance.

## Source actually read

`~/Downloads/before_project` is now readable after the user
changed permissions. It contains 30 project directories. This batch inspected
goodwe-master LICENSE, README, connect/discover, inverter/protocol lifecycle,
ET settings and mode sequence, and ES/DT settings differences. This is not a new
complete audit of every project. The local VERSION says 0.0.0-dev, not a release.

Public PyPI identifies goodwe 0.4.10. GitHub tag v0.4.10 resolves to
`66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6`; local ET source bytes exactly match
that revision. SHA256:

- ET: `02d64f46e238b29559acb5978e02bb16e07c2b596e2e261969ad7b9d2047e2dc`
- local DT: `075eafd89fa67ca7edbc571eef52dda720b7076b6d948785a156fa801012ccfd`
- local ES: `e325aac49822f0062192db87a2672389e46345c8732276d9980d0c6f1f3f5b96`

MIT Copyright 2021 Marcel Blijleven; complete notice packaged. No OpenEMS,
batpred or other copyleft/unclear-license source copied. Public sources:
[pinned driver](https://github.com/marcelblijleven/goodwe/tree/66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6),
[PyPI](https://pypi.org/project/goodwe/0.4.10/),
[GoodWe transport guide (2021)](https://community.goodwe.com/resources/goodwe/2021-07-1392020.pdf).
That manufacturer guide is historical transport guidance, not current cloud
write authorization or a substitute for a model-specific command contract.

## Confirmed defects and changes

1. Brand translator used ET battery charge/discharge voltage addresses 45352
   and 45354 for mode/export. Removed the incorrect mapping: explicit failure,
   no write packets, no fallback mode or silently clamped power.
2. Offline helper encoded SOC percent at 47500, an ET protection setting, not
   threshold. Its mode change omitted family-specific multi-step work and its
   schedule helper omitted generation-specific semantics. These helpers now
   fail without packets. No guessed replacement register map.
3. Export helper accepted 100000 W then encoded only 16 bits. Independent frame
   codec now rejects invalid types, fields, functions and read counts instead
   of silently truncating. It remains a codec, not an accepted control path.
4. Existing local adapter attempted library use but fell back to malformed AA55
   packets and could mark online without decoded measurements. Also expanded
   `read_device_info()` as a dict although upstream returns None. Delegate
   protocol/family selection to pinned optional library; no hand-built fallback.
   All devices use the shared local-read interface, not serial-specific code.
5. Legacy packet-generator UI failures use plain-language text, never raw
   backend exception strings. Operator controls still use the shared engine.

## Boundaries

`local-goodwe` is optional, not installed automatically or connected to a plant
by this batch. Read adapter tests inject synthetic drivers; no production
credentials, IP discovery or physical writes. A local read implementation does
not implement SEMS+ cloud compile/send/order/fresh readback. Those gaps remain
engineering work, not missing user authorization. No change to capability
commissioning, write flags, identity promotion or requested 512 MiB archive quota.

## Verification

- Final affected backend run: **440 passed / 22.34s**, including local driver,
  retired compilers, shared daemon/model decoders, registry, control/profile,
  configuration and metadata tests. Three warnings: two dependency deprecations
  and one intentional malformed-DTO serializer warning.
- UI selection: **27 passed / 45.57s**, including task layout, settings inspector,
  shared UI contracts and error-canary masking. No new hardware command.
- Ruff and changed JavaScript syntax passed; final wheel/sdist passed after
  sensor-alias updates. Wheel metadata contains optional goodwe==0.4.10 and
  the packaged MIT license. Registries match and git diff whitespace check passed.
- Real library `e_day/e_total`, `vgrid/vgrid1` and `fgrid/fgrid1` aliases now map
  to shared metrics. Tests cover ET/ES/DT without merging battery ports or
  guessing site-level power flows.
- Mobile dark fixture visually checked: readable plant picker, one task form,
  collapsed diagnostics, no horizontal overflow. No full mockup acceptance.
- Live browser inventory again reports `Local browser use is disabled in Work
  settings`. No credential extraction or bypass attempted. Local HTTP root
  returned 200; this does not prove authenticated/live equipment QA.
- Final single READ ONLY controller: PID52124/session73115, root HTTP200 and
  new static UI verified. Recheck process state on continuation; do not replay
  commands or raise the already approved archive quota again.

One agent implemented the local-read slice, reviewed and extended by the main
agent; no overlapping writes. No full backend suite or real device tests run.
