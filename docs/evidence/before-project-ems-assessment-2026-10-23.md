# before_project EMS source assessment — 23 October 2026

> This receipt describes the agent's assessment/chart scope. Main subsequently
> adopted the EMHASS first-slot feedback kernel and Predbat ledger in this same
> workstream; see [actual adoption and final receipts](before-project-adoption-2026-10-23.md).
> The full numerical optimizer and OpenEMS runtime remain unintegrated.

## Scope, authority and verification

The user authorized using all 30 `before_project` projects as source forks or
internal libraries, including their purchased Predbat usage rights. This assessment
does not reinstate the older blanket `reference-only; no new import authorized`
disposition. Predbat `control_ledger`, library/fork documentation, controller
metadata persistence and frontend hierarchy are owned by the main workstream.

Source root: `~/Downloads/before_project`. All **30/30** local
project directories were scanned again for implementation, license declarations
and dependency/transport boundaries. The table identifies actual implementation
files inspected, not just READMEs. Depth is **triage for 28 projects**, plus deeper
inspection of EMHASS optimization/forecast and OpenEMS scheduler/ESS, including
selected upstream test bodies. This is not a semantic review of every file.
The existing `docs/legacy-project-audit.md` and September inventory/reconciliation
were read as historical context, not treated as proof that local code is unchanged.

No upstream application, solver, firmware, vendor request or hardware was run.
No source was imported into production or dependency installed. License labels
below report local root/bundle declarations; they are not a completed dependency
license inventory. Retain the applicable source notices when making the proposed
internal forks. No upstream Git commit was established for the EMHASS/OpenEMS
archives; their local content hashes below identify the inspected files.

This batch also completed the previously assigned GoodWe charts patch, writing
only `src/solar_fleet/adapters/goodwe_device_charts.py`,
`tests/test_device_charts.py`, and `tests/test_device_period_charts.py`, plus this
separately authorized evidence file. Existing dirty changes were preserved. No
shared DTO, runtime/controller, main documentation, or frontend was changed here.

## GoodWe device chart result

- Catalogue and result caches now include exact station/device context and the
  inventory containers that produced them. Reads revalidate the captured inventory
  and route after awaited calls. A replaced inventory invalidates old cached
  results even if serial/station are unchanged; a route change during a read
  prevents caching its result. Returned catalogue models are deep copies.
- Energy cache keys include the actual start/end dates, so a week/month request
  expands immediately after station-local midnight instead of returning yesterday's
  cached end date for up to five minutes.
- Status requires an explicit valid station timezone. Oversized timezone strings
  are rejected before `ZoneInfo`; filesystem resolution errors become a fixed
  `VendorError` rather than exposing input/path details. Invalid dates, serials,
  incomplete/reversed/oversized ranges and period/group mismatches also produce
  controlled errors before DTO construction.
- Huge integers are rejected as invalid values rather than escaping through
  `math.isfinite` as `OverflowError`. Existing native units/signs, `None` versus
  zero, strict series lengths, duplicate/ordered clocks, energy nonnegativity,
  percent bounds and nonoverlapping status intervals remain enforced.
- The series parser no longer accepts the status group as an MPPT-like grid.
  MPPT semantics are limited to the evidenced inputs 1–8; aliases and channels
  9–32 do not establish new mappings. Unknown metrics remain unpromoted.
- The HH:mm status contract cannot disambiguate a DST fold or encode a 23/25-hour
  day on the shared 1,440-minute grid. Such days are rejected; no DST interval
  mapping was invented. Missing intervals and unknown state codes remain unknown.

Verification, final source state:

```text
work/ui-venv/bin/python -m pytest -q tests/test_device_charts.py tests/test_device_period_charts.py
108 passed, 2 dependency deprecation warnings in 4.02s
work/ui-venv/bin/ruff check src/solar_fleet/adapters/goodwe_device_charts.py tests/test_device_charts.py tests/test_device_period_charts.py
All checks passed!
```

Tests exercise numeric overflow, source clocks/duplicate instants, native signed
power/SOC, missing energy buckets, malformed range/privacy, exact scope, mutation
of returned cache models, rebinding/discovery during all four read stages, midnight
range rollover, source timezone, client state enums and DST rejection. Existing
API auth/CSRF/session/binding checks are included in those two files. Tests use
synthetic identities and MockTransport; the repository outbound blocker is active.
Initial regression runs exposed the oversized timezone exception and a cache-key
variable collision introduced in this patch; both were corrected before the final
receipt. No full suite, build, browser QA or live acceptance was performed.

Evidence limits remain those of `goodwe-device-chart-2026-10-13.md` and
`goodwe-device-energy-2026-10-14.md`: one HK INVERTER observation, not other regions,
firmware/models, additional MPPT channels, long-range history or commissioned
control. Status codes besides observed type 5 are public-client evidence only.

## Current disposition of all 30 sources

Paths in the source column are relative to the named local project. Dependency
lists are the relevant boundary, not an exhaustive transitive lockfile. Existing
integration claims below are attributed to the repository's prior audit; this
read-only assessment did not re-run those integrations.

| # | Local project | Inspected implementation / concrete reuse | Declared license; dependencies and transport | Disposition |
|---|---|---|---|---|
| 1 | `batpred-main` | `apps/predbat/prediction.py`: `Prediction`, simulation inputs and nominal/P90 branches | Local personal-use license plus user-reported purchased rights; NumPy/aiohttp and Predbat state/config | Main owns control ledger. Keep simulation/rate kernel as a separate internal source-fork candidate; do not import HA application lifecycle. |
| 2 | `deye-inverter-mqtt-main` | `src/deye_active_power_regulation.py`: factor → sensor write mapping → Modbus call | Apache-2.0; Python **3.13 only**, paho-mqtt 1.6.1; MQTT plus Deye Modbus/logger | Reuse model-specific mapping/connector components behind an adapter. Do not start its MQTT control daemon or copy factor defaults as accepted ranges. |
| 3 | `deye-modbus-ha-main` | `custom_components/deye_modbus/mapping.py`: model-selected YAML sensor/control catalogue | MIT; PyYAML, HA and pymodbus; selected local Modbus | Reuse catalogue loader/model map with explicit model selection. Its catch-all empty-map fallback must not become a successful capability claim. |
| 4 | `emhass-master` | `src/emhass/optimization.py`, `forecast.py`, `utils.py`; selected optimization/forecast tests | MIT; local **0.18.3**, Python >=3.10,<3.13, CVXPY/HiGHS/NumPy/pandas; computation, optional weather/HA HTTP | Priority internal solver/forecast fork; detailed extraction below. Not a drop-in dependency for the current Python 3.14 test environment. |
| 5 | `esp-eybond-collector-main` | `components/eybond_collector/stream_splitter.cpp`: bounded AT-line/frame splitting and error callback | **MPL-2.0 in current local LICENSE**, C++/ESPHome firmware | Useful packet framing kernel and host-test vectors for a future exact Eybond adapter. No firmware flashing/runtime import. Prior audit labels this GPL; main should reconcile that label. |
| 6 | `evcc-master` | `core/optimizer_schedule.go`: timestamp + per-slot duration, original slot indexes after expiry | MIT root; Go module declares **1.27.0**; pure scheduling helper, surrounding EV/charger runtime | Reuse interval-expiry/index semantics in shared schedule handling. Do not start the Go daemon or enable charger/phase switching. |
| 7 | `goodwe-master` | `goodwe/protocol.py`: async protocol ownership, request cancellation and transport lifecycle | MIT; local GoodWe UDP/TCP by exact family; existing project pin 0.4.10 per audit | Continue existing library reuse. It is not a SEMS+ chart/history transport and does not establish cloud signs or command acceptance. |
| 8 | `growatt_modbus-main` | `growatt/client.py`: shared holding/input reads reject truncated register responses | GPL-3.0; pymodbus/paho-mqtt/PyYAML; local SPH Modbus | Candidate internal driver fork with its license retained; adapt explicit failure semantics to shared errors. Do not adopt polling/control process wholesale. |
| 9 | `Growatt_ModbusTCP-main` | `custom_components/growatt_modbus/growatt_modbus.py`: distinguishes broken-link versus optional-register no-response | MIT; HA manifest 2.0.5-b8, pymodbus/pyserial; TCP or serial RTU | Useful optional-read retry/cache policy and exact MIN-family decoder candidate; no automatic family/transport inference. |
| 10 | `ha-dessmonitor-3b530bf34d91eef43ec2474d971019fa48c5ae16` | `custom_components/dessmonitor/api.py`: request-signature and session ownership helpers | MIT; manifest 2.4.0, aiohttp; DessMonitor HTTP | Existing Eybond/DessMonitor source according to audit. Extend that adapter from selected helpers, not a duplicate HA integration. |
| 11 | `ha-eybond-local-main` | `custom_components/eybond_local/runtime/poll_scheduler.py`: observed-duration percentile/safety-factor interval policy | MPL-2.0; pure policy imports dataclasses/math/local constants; HA shell also has bleak | Small source-fork candidate for transport polling budgets; preserve policy limits and diagnostics. This is polling cadence, not energy dispatch. |
| 12 | `ha-growatt-modbus-main` | `custom_components/growatt_modbus_lufi/modbus_client.py`: async connection/read/write wrapper | MIT; manifest 0.10.0, pymodbus>=3.6; serial RTU/TCP | Reuse transport wrapper behind exact model profiles. Avoid a parallel HA coordinator or implicitly authorized writes. |
| 13 | `ha-smartess-local-master` | `custom_components/smartess_local/inverter/poller.py`: command state, intervals and minimum command gap | MIT; manifest 0.1.0, HA/async shell, no extra manifest packages; SmartESS local send callback | Reuse bounded command-poll scheduling for an exact protocol; no UDP redirect/discovery activation. |
| 14 | `ha-solarman-main` | `custom_components/solarman/parser.py`: enabled/valid parameter selection and decoder result state | MIT; aiofiles/HA and protocol modules; local SOLARMAN | Existing 30 imported definitions per audit. Expand exact decoder support through the existing catalogue rather than duplicate native telemetry engines. |
| 15 | `home_assistant_solarman-main` | `custom_components/solarman/parser.py`: signed/scaled decode and validation | Apache-2.0; PyYAML/pysolarmanv5/HA; SOLARMAN V5 | Comparator and selected decoder candidate; resolve overlapping profiles explicitly and preserve scale/word semantics. |
| 16 | `homeassistant-growatt-modbus-main` | `custom_components/growatt_modbus/emhass_client.py`: thin optimization trigger client | Apache-2.0; aiohttp, HA, manifest pymodbus>=3.10; EMHASS REST separate from inverter Modbus | Reuse request timeout/action separation if a remote optimizer is later configured. HTTP action returns a status string, **not a plan or hardware readback**. |
| 17 | `huawei-solar-lib-develop` | `src/huawei_solar/register_client.py`: register-aware multi-read/decode | AGPL-3.0; Python>=3.12, tmodbus[async-serial]>=0.5; Modbus | Concrete library candidate behind optional Huawei adapter with upstream licensing retained. Not a GoodWe transport or a reason to import HA runtime. |
| 18 | `huawei_solar-main` | `__init__.py`: shared primary/sub-device setup and interrupted-connection handling | AGPL-3.0; manifest 2.1.5, huawei-solar>=3.0.7/HA; local Modbus | Reuse lifecycle/connection-ownership lessons with the lower-level library. Source warns about competing connections; no extra reader was started. |
| 19 | `ioBroker.goodwe-sems-main` | `lib/semsApi.js`: gateway-factor flattening, regional SEMS+ login constants and errors | MIT root; package 1.0.11, Node crypto/ioBroker shell; SEMS/SEMS+ HTTPS | Current source includes SEMS+ support, unlike the prior audit's Classic-only description. Candidate cross-check for adapter errors/shape only; EU source does not prove HK history/control. |
| 20 | `openems-develop` | FixedOrder, CycleWorker, ManagedSymmetricEss, ESS core v1/v2, balancing and energy schedulers | Edge/Backend bundles EPL-2.0; UI AGPL-3.0; Java 21/OSGi, math/Guava/Jenetics depending on module | Priority narrow scheduler/ESS source-port candidate; detailed boundary below. No Java/OSGi runtime imported. |
| 21 | `pygoodwe-main` | `pygoodwe/__init__.py`: API/local-data/current-reading interface | MIT; 0.1.11, Python>=3.12,<4, requests; Classic SEMS HTTP | Retain Classic adapter reference/library option; does not establish SEMS+ per-device history. |
| 22 | `PyPi_GrowattServer-6469d881462eaa4a3b3c6e3cfa6f17082e86eaf5` | `growattServer/open_api_v1/devices/sph.py`: detail, energy and dated history methods | MIT; requests-style cloud client; Growatt OpenAPI v1 | Expand exact SPH/MIN adapter calls where evidence exists; override host-local date defaults with explicit site dates. |
| 23 | `pysolarmanv5-8cfe84650f48f0803c32b3c4ca061364abd9cf49` | `pysolarmanv5/pysolarmanv5.py`: V5 frame/connection and Modbus RTU request boundary | MIT; version 3.0.6, umodbus; V5 TCP tunnel | Continue existing pinned dependency. Select exact logger/profile; do not invoke bundled discovery/scan/proxy utilities. |
| 24 | `sem-community-main` | `analytics/consumption_predictor.py`: HourlyProfile EWMA and state persistence | MIT; HA shell manifest 2.0.0, no extra manifest requirements; predictor is computational | Existing EWMA adaptation per audit. Reuse forecast-bin persistence/coverage in that implementation, not another HA automation loop. |
| 25 | `solar-inverter-modbus-registers-main` | `supported_inverters.json`: FC/address/count/sign/scale, explicit computed/unsupported presence | MIT; JSON catalogue only; model-specific Modbus, no daemon | Continue existing 10-profile catalogue reuse; preserve unsupported/computed distinctions rather than synthesizing sensors. |
| 26 | `solis-modbus-ha-main` | `solis2mqtt.py`: sensor definitions and Modbus helpers | No root license found in this scan, matching prior audit; pymodbus>=3.6,<3.7, aiomqtt; TCP/MQTT | Concrete provenance gap for copying this source. Use the separately licensed alternatives already present while main resolves this project's license. |
| 27 | `solis2mqtt-main` | `solis2mqtt.py`: register-composed dates and MQTT set-topic subscriptions | GPL-3.0; MQTT and inverter register wrapper | Candidate exact-model driver/decoder fork under its license. Do not import subscriptions or a second command executor automatically. |
| 28 | `Sungrow-SHx-Inverter-Modbus-Home-Assistant-main` | `modbus_sungrow.yaml`: input/holding register declarations, datatype/count/cadence | MIT; HA Modbus/YAML profile; local device address selected by config | Existing 99-field profile per audit. Reuse profile data, not HA automations or `!secret` values. No secret file was read. |
| 29 | `virtual-power-plant-main` | `src/vpp/optimization/mpc.py`: rolling plan step records, fresh external SOC and fallback diagnostics | MIT; local package 2.0.0, NumPy/PuLP/Pydantic; optimization is computational | Current MPC deserves separate assessment beyond the old prototype warning. Candidate optimizer backend/test harness; do not import API/trading/device runtime wholesale. |
| 30 | `vpplib-dev` | `vpplib/electrical_energy_storage.py`: residual-load storage simulation | GPL-3.0; NumPy/pandas and broad scientific requirements (pvlib, pandapower, simses, etc.); offline model | Use selected battery simulation scenarios as an internal offline fork/test oracle, not a production telemetry source or full scientific runtime. |

## EMHASS: concrete modules and extraction boundary

Inspected implementation spans include constructor/config normalization, grid
variables and power balance, hybrid/battery constraints, result extraction and
solve/status paths in `optimization.py`; external PV/load lists, pvlib conversion,
weather-provider paths and live-feedback mixing in `forecast.py`. Selected bodies
in `tests/test_multi_battery_optimization.py` cover pinned one-battery results and
asymmetric battery limits; `tests/test_forecast.py` includes a frozen forecast-grid
start. These tests were read, **not executed**.

1. **Optimization kernel:** `Optimization.perform_optimization`,
   `_add_main_power_balance_constraints`, `_add_battery_constraints`,
   `_add_hybrid_inverter_constraints`, `_battery_conf_as_lists`, and
   `_build_results_dataframe`. These contain useful time-varying import/export
   limits, separate charge/discharge branches, SOC evolution, per-battery limits,
   ramp constraints and tariff objectives. Power is W in result/publication
   interfaces; capacity is Wh and energy integration is W × hours, with SOC
   fraction 0–1 at the kernel boundary. The capacity and SOC units are explicit in
   `src/emhass/static/data/param_definitions.json`. Some internal comments say kWh,
   so comments alone are not a conversion contract. Positive `P_grid`
   means import and positive `P_batt` discharge in the inspected equations.
2. **Forecast feedback:** `Forecast.get_mix_forecast` is a particularly small
   extraction: blend only the first forecast slot with the latest observation;
   skip when a sensor is absent/NaN or PV feedback is disabled during curtailment.
   Reuse with explicit source age, timestamp alignment and configuration revision
   checks supplied by SolarOne. It currently mutates the supplied forecast series;
   an internal wrapper should copy before applying it.
3. **External forecast/PV model:** `_get_weather_list` and `_get_load_forecast_list`
   accept supplied forecasts, enabling compute-only use without HA credentials.
   `_get_weather_list` also validates an optional P10 companion and blends with
   P50 using configured bias. `_calculate_pvlib_power`/`get_power_from_weather`
   provide a useful optional pvlib backend for explicit module/inverter/orientation
   metadata. Their bundled CEC database loader uses pickle; keep any copied
   database pinned/trusted, not a user-uploaded pickle. Weather HTTP and trained
   model persistence are separate dependencies, not needed for the first fork.

The existing package cannot simply be imported as a lightweight solver:
`optimization.py` imports `emhass.utils`, which imports Plotly, aiohttp, pandas,
sklearn, YAML and other helpers at module load; `forecast.py` imports the ML and
HA retrieval classes. `pyproject.toml` additionally pulls Quart/Uvicorn, HDF5,
tables, skforecast, InfluxDB, etc. Its Python constraint is `<3.13`, while this
checkout's scoped tests use Python 3.14.6. No dependency installation was attempted.

Concrete implementation proposal for the main workstream: make a **small internal
MIT source fork** containing only the numerical model and explicit configuration
normalizers, with a separate optional solver extra (CVXPY >=1.6,<1.8, HiGHS,
NumPy/pandas within tested pins). Expose an optimizer backend that takes validated
timezone-aware forecast arrays, tariffs, fresh device SOC and explicit constraints,
and returns the existing shared plan shape. Reuse `ems_inputs.py` validation and
the existing optimizer entry points, rather than add another application server.
Python 3.14 support for the extracted numerical dependency set is unverified;
qualify it before selecting in-process execution. The source-fork proposal is
concrete, but no module has been ported in this batch.

Important output distinctions for that wrapper:

- The solve-success extraction path accepts `OPTIMAL_INACCURATE` and a relaxed
  fallback as well as `OPTIMAL`. Preserve the raw solver status, relaxation and
  MIP gap/time budget; do not label all outputs exact or dispatch-ready.
- `_build_results_dataframe.get_val` fills missing solver variable values with
  zeros. SolarOne must verify required solver values and residuals before accepting
  an output; these are optimizer variables, not measurements. A missing telemetry
  input must never reach this conversion as a synthetic zero.
- Multi-battery output has `P_batt_k`/`SOC_opt_k`; total `P_batt` is a sum, while
  there is no meaningful bare fleet SOC in that branch. Bind every battery result
  to its exact input identity/revision. Do not assign fleet SOC to one inverter.
- `homeassistant-growatt-modbus/.../emhass_client.py` proves why triggering
  `/action/dayahead-optim` is not result retrieval: it returns a text action status.
  `publish-data` posts HA sensor state; that is neither an inverter command receipt
  nor fresh physical readback. Avoid these publishing paths in the internal fork.

## OpenEMS: scheduler and ESS modules

The inspected Edge/Backend bundles declare EPL-2.0. `README.md` separates their
license from UI AGPL-3.0; no UI code is proposed for this slice. `cnf/build.bnd`
targets Java 21. Bundle metadata shows ESS core depends on OpenEMS APIs and Commons
Math, while Energy depends on predictor/tariff/scheduler APIs, Jenetics/JFreeChart
wrappers and multiple controller bundles. Importing complete bundles would bring
the OSGi component/channel/event lifecycle into this Python controller.

| Source module | Observed behavior | Concrete small reuse proposal |
|---|---|---|
| `scheduler.fixedorder/.../SchedulerFixedOrderImpl.java` plus `core/.../cycle/CycleWorker.java` | Configured controller IDs retain insertion order/deduplication; cycle advances the process image, invokes enabled controllers, then emits the before-write event. | Source-port deterministic policy ordering and one frozen observation context per planning tick. Ordering is not authorization or a distributed lease. Keep the existing single command engine as the executor. |
| `ess.api/.../ManagedSymmetricEss.java` and `ess.core/.../power/EssPowerImpl.java` | Typed W/var constraints; negative charge/positive discharge, allowed-power bounds; collection/solve lifecycle around process-image and write events. | A pure constraint envelope keyed by device, phase, unit and observation revision; refresh limits for each plan. Do not reuse these signs for GoodWe native `pBat` without evidence. |
| `ess.core/.../power/v1/solver/ConstraintSolver.java` | Converts the accumulated constraints to a Commons Math linear problem; infeasible/unbounded are explicit solver outcomes. | Reuse constraint construction/conflict diagnostics behind shared optimizer validation, without importing a Java solver into the Python path. |
| `ess.core/.../power/v2/TreeSolver.java` and `PowerDistributionHandlerV2.java` | Bottom-up achievable cluster bounds, then top-down allocation; pins fixed entries before proportional distribution, tightens reactive bounds by apparent power. Solver can clamp targets and use best effort when bounds conflict. | An internal EPL source-port kernel for shared fleet allocation, with requested/achievable power and residuals returned explicitly. A clamped result is approximate, not exact. Do not copy zero-target defaults into missing-input handling. |
| `controller.ess.balancing/.../ControllerEssBalancingImpl.java` | Required ESS power = grid power + current ESS power − target grid setpoint; upstream permits undefined grid mode in its guard. | Reuse the calculation only with verified signs, aligned fresh grid/ESS samples and known grid mode. Return a proposed target through the existing capability/preview path. |
| `energy/.../EnergySchedulerImpl.java`, `controller.ess.timeofusetariff/.../EnergyScheduler.java` | Shared optimization context orders schedulables with the scheduler, combines predictions/tariffs, and models charge/discharge/delay modes and target-time energy. | Later source-port the schedule-handler contract to shared tariff/forecast proposals. Keep reserve/export constraints independent. The 0.081 minimum-power heuristic and mode catalogue are not universal device settings. |

One concrete limitation in the current v2 code: `addConstraintAndValidate` contains
`TODO validate if required` and only calls `addConstraint`; `removeConstraint` is
also unimplemented. The method names do not prove validation or rollback. A
SolarOne source port needs explicit feasibility checking, constraint ownership and
removal/rebuild semantics before it can be used for executable plans.

Selected FixedOrder JUnit and TreeSolver tests were inspected: configured order,
proportional allocation, pinned entries, clamped infeasible targets and nested
clusters. Reuse those scenario designs as regression cases for a Python port;
upstream tests were not run. The current port proposal is an optional internal
module with upstream notices/license retained, not a Java/OSGi sidecar or a second
running controller. It does not overlap main's Predbat control ledger work.

## Proposed integration order and unresolved evidence

1. Fork the small forecast feedback function and deterministic schedule/constraint
   helpers first. Verify timestamp gaps, expiry, mutation isolation, fixed entries,
   conflicting limits and residual reporting against explicit synthetic inputs.
2. Add an optional EMHASS numerical backend to the existing EMS plan workflow;
   qualify dependencies/Python version and compare battery balance, SOC, tariff
   costs and failure/relaxation outcomes with the currently selected backend.
   Keep Predbat and EMHASS as selectable sources of a shared plan, not simultaneous
   command owners. Main owns the Predbat side of this decision.
3. Extend the fleet balancer with the OpenEMS tree-allocation kernel where useful,
   retaining requested-versus-achievable detail. Only then consider the larger TOU
   handler/model reuse; no OSGi/web runtime is required for those pure modules.

These are implementation proposals, not newly implemented features. No vendor
mapping or physical transport is supplied by an optimizer. The GoodWe chart DTOs
remain native monitoring output: daily kWh buckets are not an instantaneous power
forecast, and native signed battery series cannot be promoted into canonical EMS
inputs without an evidenced sign/identity/time contract. Device writes still need
the existing exact capability, preview, scope and readback path.

Outstanding: exact archive commits, dependency compatibility after extraction,
complete notices/locks for files actually copied, solver feasibility/quality and
runtime benchmarks, source-clock/transport acceptance for any newly selected
device profile, and the missing license provenance for `solis-modbus-ha-main`.
No claim is made that the 30 projects are all integrated or hardware-accepted.
Main can update the library/fork docs and old audit labels from this evidence.

## Reproducible local content receipts

SHA-256 identifies selected local files, not an entire upstream checkout. The
following were computed read-only on 23 October; source was not executed.

| Root / file | SHA-256 |
|---|---|
| EMHASS `LICENSE` | `64273ae3bc20885fb3b09805e1d10ece652b7a7616438d0492ca33b81e13aa96` |
| EMHASS `pyproject.toml` | `095f8fa43a5cce01aae3e3640daebbf274e5447d257e1e4af6c31baf4eb4b3f8` |
| EMHASS `src/emhass/optimization.py` | `67dc353f6ff5d6bff76a18519ed7e5083374d25d4159a72998f4590e5aec0ee9` |
| EMHASS `src/emhass/forecast.py` | `8cf557d241b7b9f77380a50dd3b1716afcd18d685690a17ca564f34b2406d071` |
| EMHASS `src/emhass/utils.py` | `f3fe8fdbf71cc3961c67fcfcc94a7b6f2df047a515e9f2d4ce2bc484295bc7c6` |
| EMHASS `tests/test_multi_battery_optimization.py` | `95b3a18ef6babd287b4eb934d592985e1d615237defd7a30db80fdf5c9a6f622` |
| OpenEMS `LICENSE-EPL-2.0` | `22b203a3f2bfa35ff272ed57702d154aed8966ea0978c44ceca6658f2c60bc51` |
| OpenEMS `cnf/build.bnd` | `9672e492e5d1e3b3d1d7ed26b95036688c2c9ca22c953a5ae3caaeb70ecf4ad6` |
| OpenEMS `io.openems.edge.energy/bnd.bnd` | `d5ad3b42a03cf35305ae538ed53cb717ec17b2f21f60d79086174b8aad88b4dc` |
| OpenEMS FixedOrder implementation named above | `2e5c470527e7a7b7906521e9e793bf18d4526cfcdeb9fa113816fa5bb4d2af71` |
| OpenEMS ManagedSymmetricEss interface named above | `e9f5d3d3fb86122adfef3cbfdbd6abe4849dacf3c0052cfa339c90734a20a372` |
| OpenEMS ESS TreeSolver implementation named above | `c7d9f38f3ade92ddf99b049fb95f44679a9466e980151c5ce1ebed22b425f212` |
| OpenEMS balancing implementation named above | `a938c2196db2d9e567f9b6c2a8f522b85af4cbbf8c9d144d4cb45724e8f70efe` |
| OpenEMS EnergySchedulerImpl named above | `108936e5ace93ca10734a8983b15c204ea9c716270f77b6b217f41c2539186b1` |
| OpenEMS timeofusetariff EnergyScheduler named above | `de99824510744059fe88d1240cf033e4330d5bd896c30f4a2559c48f4554c707` |
| ESP Eybond `LICENSE` (MPL text) | `3f3d9e0024b1921b067d6f7f88deb4a60cbe7a78e76c64e3f1d7fc3b779b9d04` |
| ioBroker GoodWe `lib/semsApi.js` | `9ab61f6d947f288c5fc8ca8dbfb6a893d47a081cfe91185f596bc1aa926342c2` |

Recovery: chart code/tests are complete at the receipt above; source reuse remains
assessment-only. Next action belongs to main: choose the internal kernel fork
boundary and synchronize library/audit documentation from the explicit proposals,
without starting any upstream runtime or replaying vendor requests.
