# GW45 — reported tariff/SOC/power panels, 25 October 2026

Status: related backend/browser verification, native monitoring checks and final
package receipt completed below. Open scopes remain listed separately.
This is not whole GoodWe, physical-control or pixel acceptance. GW44 receipts
remain in sems-function-comparison-2026-10-25.md; no prior failed full run is
relabelled as clean.

## Source and reuse review

Official public SEMS+ root was inspected as text. Its current loader points to
`semsV2.5e067317.js`; the still available official PriceChart asset
`https://semsplus.goodwe.com/assets/js/index.24a8e985.js` has SHA256
`802358425a12db348c1be1fb07fcb7f759940758bcf3991644647b04e06832b6`.
Its imported `cI` request resolves to `Cl` in
`https://semsplus.goodwe.com/assets/js/index.module.6ad0f92a.js`, SHA256
`28e5b1b8d7fb1fb06546e005c1d5bd2fceebfa53d7171ec56faf861591214a64`.

The exact read is POST
`/web/sems/sems-plant/api/elec_price/station/statistics`, with stationId,
startTime `day 00:00:00`, endTime `day 23:59:59`, timeScale `5`. No timezone
body key is inferred. PriceChart consumes `dataList` series `buy`/`sell`,
each with its own `currency`, `powerData[]`, `tp` and `price`. It labels
currency/kWh. The selector `5` does **not** establish a five-minute holding
interval; no current rate is copied across a historical day, missing price
filled, currency converted, bill calculated or plan written.

Official manual context: [SEMS+ App manual](https://en.goodwe.com/Ftp/EN/Downloads/User%20Manual/GW_SEMS-PLUS-APP_User-Manual-EN.pdf).
Search text describes TOU/dynamic tariffs and import/export plans; this is UI
context, not a protocol or hardware commissioning receipt. Public assets were
read, not executed or transplanted. No dependency or source fork was added.

Current maintainer comparison: haids3/sems-plus-client commit
`ac7560ee4c629c8ec010afe04129c020cf0fccd5`, `client.py` SHA256
`a68d608c8a8b4a3d3003218f6f5cab3c2b7be23815769d81d3ff484e1dfefb8e`,
`models.py` `ef57af21d3e789a550c141d503f6a646c11a815cd0f6eff2d9cc986afd13773d`.
Its README claims confirmation, but the inspected write path accepts a business
success data envelope and can replay a write after auth expiry. Named getters
do not supply an acquisition clock, and the function getter unwrap differs
from the already pinned official `resultValues[sn]` contract. These are source
findings, not evidence that a physical setting changed. No replay/cache rule
was adopted. Existing result correlation and fresh configuration gaps stay
open; no new control probe, budget reset, physical command or write unlock.
TimSoethout integration current master still resolves to
`b728dedbfeb003953b3a74aff63fc44fd40f1a1b`.

The authorized before_project review included VPP `tariffs/tariff.py` and
`components.py`, Predbat rate-loading/replication candidates and ioBroker
`lib/semsApi.js`, against the existing collection assessment. VPP's billing
composition and export-to-import fallback cannot represent independently
reported, possibly missing export observations. Predbat generated/replicated
rates cannot be claimed as vendor-observed historical prices. ioBroker has no
matching tariff/result contract. This slice reuses SolarOne's existing station
scope/discovery/transport/budget/history guards and shared chart primitives,
with an independent official-contract decoder. It does not start an upstream
runtime or replace the separately recorded whole-collection adoption work.

## Interface, behavior and scope

`TariffReport` and `StationTariffReader` are vendor-neutral. GoodWe maps only
the evidenced price read. Strict scope/day/timezone/currency, finite values,
duplicate detection and independent missing/zero/negative semantics apply.
The shared service adds its actual receipt/deadline, guards role/session/
site/credential/binding revisions and adapter/routing changes across awaits.
Only an explicit global-Administrator action may contact the vendor. Existing
transport budgets, one active read per site/two global slots and five-minute
failure cooldown apply. GET is local only, returns no station identifier and
does not refresh receipt. Cache is at most eight days across sites, five
minutes, RAM only. Audit stores counts/owner/day, not price payload. No durable
history mirror, quota change, telemetry sample, command or billing artifact.
Monitoring prices do not make control eligible.

The existing overview/data/report power owner renders tariff/SOC above signed
power/phase curves, one day axis and shared keyboard/pointer cursor. Each cell
requires its exact own timestamp; no nearby power or price is substituted.
Missing points and gaps break traces. Future full-day tariff observations are
allowed inside the requested day; future power measurements remain rejected.
Tariff expiry removes prices independently from historical power. Existing
table/phase/legend preferences remain. Technical source explanation is in a
closed disclosure; all styling stays in global app.css, themes remain global.
Changing day/scope/principal invalidates pending price replies; a late reply
cannot restore old live power beneath a newly selected history day.

The overview status card now presents equipment counts in three small facts
(linked, with received data, recent verified). Counts remain equipment counts,
not numbers of measurements or control readiness. General readiness/connection
explanations are closed disclosures with keyboard access and retained state;
the redundant control introduction and journal-empty policy paragraph are
removed. Actual control restrictions remain at the action. No status is changed
to online/accepted merely to match a native screenshot. VI chart legends/peak
labels follow the supplied SEMS+ references; normalized power signs remain
available in a tooltip/source disclosure instead of long legend names.

No new sidebar or per-device branch. Historical comparison cursor/Total/
Average/trends, qualified battery topology, native compound settings and
actual result/fresh readback, full MPPT/runtime and whole-reference/pixel
acceptance remain incomplete. Static price charts do not close these gaps.

## Verification and live receipt

- Related BE:279 passed/24.93s across the new tariff contract and existing
  historical fetch, GoodWe backfill/power, station reporting and sidebar privacy.
  Separate provenance/source/privacy:51 passed/20.92s. Two dependency
  deprecation warnings, no hardware/network fixtures. Initial8new-fixture
  failures lacked the fixture source timezone; after qualification was supplied,
  real read/cache/context/cooldown assertions executed and passed.
- Related UI initially33passed/15failed: optional GET/fetch route stubs and
  pending-history fixture request indices were corrected. Then48passed/63.32s;
 51passed/67.97s after visual size/currency checks; final11label/tariff cases
  passed/21.96s. These overlap and are not additive or a new full-suite claim.
  Expanded native QA found a real inherited max-height shrinking the new dual
  chart; the scoped aspect-ratio fix and wide/narrow assertions address it.
- A subsequent overview cleanup introduced a duplicate local `statusCard`
  declaration, caught by syntax/native checks. Fixed immediately; interrupted
  first run3failed/4passed/3errors is not accepted. Next23UI had22pass/1strict
  selector failure because general notes shared the provenance class; notes
  now use the existing semantic reading-details primitive. Final combined
  regression59UI/80.79s passed across all seven affected files (tariffs, power,
  picker/recovery, live recovery, hierarchy, overview actions). It supersedes
  the failed/interrupted dashboard runs; earlier subsets overlap, not additive.
- Native ordinary login session reused, no credential/session extraction. Old
  controller34935 stopped and vacant port verified before the single new
  READONLY58648/session86978/8765/same-data-dir instance started. Two **explicit**
  tariff reads succeeded, the second only after the first receipt expired;
  expiry cleared prices while power remained. No automatic tariff request,
  cooldown/budget reset or retry loop. Actual VND/kWh and same-instant PV/load/
  battery/grid/SOC verified using keyboard cursor; zero PV and independent
  units preserved. Native status card showed6linked/3withdata/0recentverified,
  with general notes closed. This is display monitoring, not physical control
  or tariff/billing configuration acceptance.
- Native chart proof is outside Git in the chat artifacts directory,
  `gw45-tariff-power-live.png`, without equipment/customer identifiers. Isolated
  light EN/dark VI narrow screenshots were also visually inspected; no pixel
  parity claim. User control4/equipment5/comparison9 tabs preserved;10 is the
  current deliverable. No new vendor native/control probe was opened.
- Durable DB2,621,440bytes; commands0/samples0/latest0/station_report0/
  observation_receipt0/vendor_payload0/tariff_curve0, VENDOR_ON_DEMAND. Tariff
  audit counts carry no price payload. Earlier static identity observations
  are retained; no purge/quota/retention action.
- Final Ruff,86JS module syntax/link checks, synchronized81source records,
  inventory and diff checks passed. Wheel299members/sdist711members built;
  current JS/CSS/new DTO/decoder bytes and packaged registry match source.
  Work/artifacts/customer DB/private source paths and real env files absent.
  The initial overly broad package path check flagged the sanitized
  `.env.example`; inspected as documentation-only without secrets, then the
  real-env check was corrected. No secret/configuration was removed to pass.
  No tests/agents remain running; no commit/push/deploy or physical action.
