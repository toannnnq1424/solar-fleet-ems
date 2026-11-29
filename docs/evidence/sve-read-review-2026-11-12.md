# SVE read review · 12 November 2026

Scope: the existing authorized Monitoring account and SolarOne connector. Read
operations only. GoodWe physical testing remains deferred. No hardware setter,
remote-setting upload, asset edit or account modification was submitted.

## Findings and correction

- SolarOne's connection screen showed a successful automatic SVE read and one
  discovered plant/inverter. An earlier network error recovered on the next
  scheduled collection. No faster vendor polling or parallel controller was used.
- Native Device Chart formatted accumulated generation using Wh-based prefixes;
  its header response held Wh. Information held the equivalent kWh counter.
  Corrected the header decoder and the per-device kWh report. Native observations
  retain source values/units. The previous decoder's thousandfold unit error is
  not accepted as valid historical data; local background history is disabled.
- The Information response lacks a measurement clock. Its temperature and PV
  total were present in native SolarOne readings but missing from the summary.
  Added a vendor-neutral, display-only fallback for reviewed labels/units while
  the receipt is current, preserving absent source clocks and unknown AC output.
- The hybrid page reads MPPTs from its `data` block. Added this bounded decoder
  and chart channel discovery alongside the existing alternate `ACDCInfo` shape.
- Named energy/frequency/BMS readings use VI/EN resources and the appropriate
  battery/grid/load/backup/generator groups. Unknown codes stay behind the
  technical-code option; source paths remain searchable.
- Monthly energy charts now carry explicit calendar start/end bounds, including
  current-month clipping to the source timezone. Missing days stay missing.

## Verification completed for this read-side slice

- 192 isolated backend cases passed; 52 distinct UI cases passed after correcting
  an outdated test action sequence and the new test event envelope. The final
  one-column temperature-card adjustment was rechecked with the two changed
  VI/EN summary cases. The catalog contains 380 nonempty VI/EN pairs with no
  detected duplicate keys or missing new labels. Layout/interaction covered
  390/1440 px. Independent native-speaker review remains outstanding.
- Ruff, JavaScript syntax and wheel/sdist builds passed. Seven changed runtime
  modules match the wheel; four static assets served by SolarOne match source.
- Native SolarOne was reloaded after deployment. Its mounted monitor changed
  from no receipt to a current SVE receipt through the normal scheduled read,
  without a document reload or resetting its selected equipment. The summary
  displayed reviewed native PV/temperature values and the corrected accumulated
  kWh counter. The native Information inspector now shows 81 named/grouped
  readings, including six PV V/A/kW readings for two MPPT channels.
- Live operation history returned 82 source timestamps at five-minute spacing.
  MPPT history returned six curves across V/A/W. Monthly energy displayed the
  1–12 November calendar range, 12 actual buckets and available channel totals.
  This verifies the current account/day, not every date, firmware or SVE model.
- One read-only controller remains at port 8765 (PID 76064). SVE is CONNECTED;
  GoodWe resumed its normal rotating read after transient session renewal.
  SQLite still contains zero commands and zero stored measurement samples.
  Vendor history remains on demand in bounded RAM.
- A local, ignored screenshot of the real SolarOne summary is saved at
  `work/sve-read-review-live.jpg`. No raw vendor response or credential was saved.

Current alarms, native energy allocation, annual charts, remote configuration
reading/writing, vendor asset operations and physical commissioning remain open.
The monitoring summary still has long native identities and duplicated page/local
refresh actions to refine; this batch does not claim full mockup acceptance.
