# SEMS+ UI coverage review · 10 November 2026

Reviewed the existing authenticated SEMS+ session through the ordinary UI.
This pass checked the three Analysis menu entries, inspected
all three tabs of I–V diagnosis, the battery-consistency landing, the Service
Center and the Report Center. The [earlier root-menu review](sems-function-comparison-2026-10-25.md)
covers the plant/device screens and their drawers; those were not all reopened
on this pass. No customer identifiers, payloads or telemetry values are recorded here.

| SEMS+ screen | SolarOne entry | Still open |
|---|---|---|
| Plant list and plant dashboard | `#plants/main`, `#overview/main/overview`, topology and maps | SolarOne visible columns available. Native status presets and further chart and allocation comparisons remain open |
| Equipment list, inverter/logger/meter detail | `#devices/main` and device details | SolarOne visible columns available. Vendor-specific fields, eligible management operations and verified electrical topology remain open |
| Alarm center | `#incidents/vendor-alarms` for history with its own date/device/status and details; `#incidents/main` for internal incident handling | Vendor-level acknowledgement, cause/guidance, monitoring across all devices in a single native-style list |
| Report Center, station and inverter report | `#reports/center` links to both reports, Comparison and Analysis & export; file history remains in Analysis & export | Scheduled delivery/subscriptions, saved report templates, native batch, income reporting and minute intervals |
| Comparison | `#reports/comparison` | The inverter activity report aligns source times for up to four inverters. General historical comparison and totals/averages remain open |
| I–V diagnosis / inverter / library / configuration | `#incidents/pv-review` offers scoped inverter selection and real MPPT history | I–V sweep/results, module library, configuration and bulk actions. Native inverter rows showed unconfigured; library/configuration lists were empty. MPPT history is a different observation. |
| Battery consistency | `#incidents/battery-review` lists individual ports and banks, with receipt-aware SOC/power and a comparison shortcut | Cell-level BMS evidence and analysis/results history. SEMS+ showed no available plant/analysis record in this view. |
| Service Center | `#incidents/service` offers explicit per-device vendor warranty lookup and internal work order/plan access | Vendor notices/news, documentation, after-sales cases, feedback and vendor AI remain external workflows. |

SolarOne live checks in Codex: the MPPT view rendered 24 series for one
inverter, the battery selector separated two banks and four ports, one
explicit warranty lookup returned a period, the report hub exposed four
working destinations, and a bounded alarm read returned a row whose detail
opened. These are UI and read checks only; no hardware or vendor-side
mutations were performed. English interactions were checked in the isolated
suite. Vietnamese UI was checked live; independent translation review and
full pixel comparison were not performed.
