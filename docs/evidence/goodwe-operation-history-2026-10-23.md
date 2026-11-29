# GW-40 — vendor operation history and truthful equipment presentation

Started23 October2026; final verification continues24 October local time.
GW-39's3161BE/376UI receipts are historical baseline, not validation of this code.
No physical write, quota/retention change, cleanup replay or new credentials.

## New primary-source findings

The official [device-detail caller](https://semsplus.goodwe.com/assets/js/index.2f47e142.js)
component Gh calls the operation-log helper from
[device.c39cb337.js](https://semsplus.goodwe.com/assets/js/device.c39cb337.js).
Unlike the earlier helper-only observation, the caller establishes current/size
pagination and queryConditions with plantId/deviceSn EQ filters. Its station
route can supply timespan; SolarOne does not fabricate one. The table consumer
[index.0154b875.js](https://semsplus.goodwe.com/assets/js/index.0154b875.js) consumes
dataList and total. Rows use controlItemLog label/value pairs, recordStatus,
channel (WEB/APP), deviceSn, operatorTime labelled issue_time and operator.
These are client-consumed shapes, not an authenticated response capture.

Current settings asset [index.24a8e985.js](https://semsplus.goodwe.com/assets/js/index.24a8e985.js)
still reads resultValues[sn] without a configuration capture timestamp. The
setter waits with waitingForDevice but updates local state from the submitted
values; its success path discards returned data. Neither issue time, request
traceparent, signing clock nor local receipt proves device application/freshness.

Main independently re-fetched the four assets as text (HTTP200), without
execution, source copying, account traffic or credentials. SHA256:

- index.2f47e142.js: bec6457ebfd9e40b7445a3258e88b6d64c2352ad8263cd990e50c4ac1fab4deb
- device.c39cb337.js: 8ab657b3d1d0569ad0ae85daca4d5c098ef6f032f0a644c9a500df849fe74f8d
- index.0154b875.js: 0d435634d19b76f028c1b0ef41d765bc6d5fc0a68abc4ab30e45e4d2bd4995b3
- index.24a8e985.js: 802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6

GOODWE_SEMSPLUS_CONTROL_HISTORY_20261023 records this read-only observation in
both registries. No new upstream dependency or source fork is needed. The
authorized before_project ioBroker client still supplies signing time, not
configuration time. Current upstream SEMS setter remains identical to the
earlier inspected method; its optimistic acceptance/retry is not adopted.

## Implemented scope

- Optional shared vendor-control-history DTO/protocol, strict scoped adapter
  read, operator-only API through the existing vendor_read_context and guards.
  Explicit bounded page only; no guessed endpoint/filter, polling, log persistence,
  operator/contact projection, engine-order matching, Ack or successful result.
- One closed disclosure in the existing Journal owner, shared equipment picker,
  explicit read/pagination, masked errors and target/remount response fences.
  Uninterpreted vendor status stays in a labelled disclosure, never a green
  success badge or the engine's command history.
- Topology cards/diagram/selector/inspector/connection records reuse the shared
  equipment catalogue and exact IDs, stable names/ordinals and model provenance.
  Search/filter does not renumber devices or invent connectivity/power direction.
- Normalized inventory/topology power/SOC carry their selected measurement's
  deadline; client values expire while editing/focused, without an extra request.
  Map power uses its own normalized source deadline or explicit vendor clock,
  preserving map position/filter focus. Invalid negative PV or out-of-range SOC
  are missing/invalid, never clipped or relabelled as zero.
  Device-only vendor AC retains its separate receipt/source-time limits. No
  station totals or battery SOC are substituted for missing equipment readings.
- Map help now distinguishes actual Google/OSM/offline providers. OSM no longer
  falsely describes its online street map as offline Natural Earth.

## Verification / runtime

Final scoped BE467 passed/77.98s across16 files (five warnings: two dependency
deprecations and three deliberate malformed-model fixtures). The initial run
had465pass/2fail: new assertions compared UTCZ and+00:00 strings rather than the
same instant. Corrected the assertions without changing source clocks. A121-case
new-contract rerun also passed/18.49s before the final unsupported-kind copy;
it overlaps467 and must not be added to it.

Full UI405 passed/728.86s. Final affected54 passed/122.75s included two additional
human-error regressions not collected by that full run. Visual inspection then
found vendor-history columns awkward on mobile: existing shared responsive table
rules were extended to the same single semantic table, with labels on each
cell; topology card names clamp to two lines while full titles/accessibility
and inspector names stay intact. Post-polish affected UI62 passed/101.47s;
the updated390px history preview was inspected. These runs overlap and must
not be added together. Full405 is a pre-polish receipt, not a claim that all
current UI was rerun. Scoped467 is not a full-backend-suite receipt.

Runtime was absent at recovery; verified empty8765 then started one READ ONLY
21727/session14948 in the existing data-dir. After backend checks, stopped that
exact process, verified empty port and loaded one READ ONLY24917/session33033.
HTTP200; ordinary SolarOne session reused without resetting credentials. Actual
topology names/order/AC source labels were inspected after reload.
At final UI reload the local session had expired. Normal browser autofill
supplied the existing login fields; submitted under the standing authorization
and verified Journal/zero commands, then the final topology view. That tab is
marked as the deliverable. No credentials were extracted, recorded or reset.
The temporary SEMS+ login tab was closed without further vendor requests.

Two explicit requests for one discovered inverter's first history page were
made through the UI: the first showed a generic failure; after adding safe
known-error translations, one diagnostic read confirmed GoodWe rejected the
request. No further retry, pagination, alternative filter/region or setter was
used. This establishes rejection, not which account/parameter condition caused
it; no vendor history page is live-accepted. A fresh SEMS+ browser tab was at
login with empty fields and no offered autofill; no password extraction,
authentication bypass, terms acceptance or account-permission change occurred.

Counts-only SQLite checks after the read found0commands,0samples,0observation
rows/payloads and0durable report artifacts. VENDOR_ON_DEMAND remains active.
No history payload/operator identity was copied into evidence or repo images.
Final Ruff,80 JavaScript syntax checks, synchronized source registries,
git diff whitespace checks, wheel and sdist builds passed. Source inventory
was regenerated:173 backend files,79 frontend JavaScript files,2 CSS/HTML
files,165 backend-test files,73 browser-test files and5 scripts. Counts are
reproducible inventory, not completion percentages or acceptance evidence.

Remaining control gates: stable setter/result correlation, terminal status
application semantics and transaction-bound configuration source time/cache
guarantees. Source inspection alone does not close them or commission a model.
