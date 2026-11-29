# GoodWe device chart continuation — 13 October 2026

## Opening handoff / RSM-00

The requested vendor backlog/checkpoint and scoped roadmap were read. The user
previously asked not to write the vendor backlog; this evidence records the current
handoff instead. Branch `fix/real-data-engine-integration`, base `2e6b893`, existing
dirty changes preserved. No commit, push, hardware writes or external LLM transfer.

The preceding map/topology/overview batch is recorded in
[its evidence](map-topology-ui-2026-10-13.md). Its final wheel/sdist build completed
successfully, including the scroll-preserving refresh change. The live follow-up
scroll cycle was **not** verified: the old server and browser tab no longer existed
at recovery. One read-only controller was restarted on the existing data directory.
The new browser tab requires login; no password is requested in chat.

Current step: GW-02 device chart contract inspection, plus the shared native
parameter presentation. New code and tests remain unverified until the consolidated
run. Live inspection uses one manual reader under the same controller instance
lock, while the server is stopped; it never coexists with another collector.

## Public contract research

Official HK web client inspected on 13 October 2026:

- `https://hk-semsplus.goodwe.com/assets/js/semsV2.d2084814.js`
- `https://hk-semsplus.goodwe.com/assets/js/index.c4cc38dd.js`
- `https://hk-semsplus.goodwe.com/assets/js/index.module.7fffb0c5.js`

The client requests device `getMetricConfig` with `sn`, `deviceType`, `pwId` and
`module=chart`. Its `portal/equipments/{sn}/timeSeriesData` POST carries the station,
device type, advertised group, calendar start/end and `timeGranularity`. Response
consumers use `xAxis[].xAxi` and `yAxis[].code/alias/unit/data`. Endpoint names alone
do not establish clock, unit or account support. No proprietary code/artwork copied.
The official API introduction describes a different organization API and does not
establish a SEMS+ per-device history contract. A focused community-source search
found SEMS+ live telemetry projects, but no accepted history contract was imported.

## Implemented and verified continuation

Scoped authorized HK inverter reads confirmed operation and MPPT contracts:
six operation series (`pAc/pDc/pBat1/pBat2` kW, `soc1/soc2` %), plus 24 series
for eight MPPT inputs (power kW, voltage V, current A). Initial diagnostic observed
245 source timestamps at five-minute cadence with missing values retained.
Explicit station `timeZone` qualifies these chart timestamps, not the separate
instantaneous device collection clock. Native battery signs are not remapped.

Optional `DeviceChartReader` in the integration interface and strict models in
`device_charts.py` are vendor-neutral. The HK adapter advertises only supported
groups and checks discovered station/device identity, source clock, units, bounds,
finite values, ordered timestamps and requested local day. API revalidates session,
scope, binding and integration revision before/after awaited reads. On-demand
cache is bounded to 16 chart entries/300 seconds and 32 catalogues/900 seconds;
it is not a persistent historical warehouse or background backfill.

Shared frontend is mounted in device details and journal monitoring, outside the
15-second local snapshot replacement. Explicit load/refresh, date range, group,
per-unit plots, compact MPPT unit filters, series toggles, data table, gap-aware
tooltip, keyboard inspection and fullscreen are implemented. Missing readings
are not connected or converted to zero. Source details are collapsed. Native
parameters now have grouped cards and a table/filter view. Display translations
do not change metric semantics; special prototype-like labels are handled safely.

Live SolarOne QA on 13 October loaded operation and all 24 MPPT channels for one
authorized inverter. Native fullscreen inside the modal exited during live updates;
the shared panel now uses its existing modal-safe fallback for nested panels.
The fallback was visually verified to fill the viewport. No physical writes.

Verification receipts: 213 scoped backend tests passed (two dependency deprecation
warnings), then 59 scoped browser tests passed after final chart/translation/modal
changes. Ruff over src/tests/ui_tests passed. JavaScript syntax and diff whitespace
checks passed; wheel and sdist built successfully. Earlier runs overlap; do not
sum them. Automated browser tests are isolated/outbound-blocked with synthetic
data. They include request races, removal, denied scope, malformed clocks, signed
values, gaps, responsive sizing, dense MPPT filters, refresh and modal Escape.

Remaining: per-device energy histogram and work-status history, other regions and
device types, longer-range/backfill coverage, complete reference visual acceptance,
commissioned live device clocks/control/readback. This is not full GoodWe acceptance.
