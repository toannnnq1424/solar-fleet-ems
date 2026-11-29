# GW55 — actual-browser verification and remaining control boundary

26–27 October 2026; native captures26 October, software follow-through27 October. Branch `fix/real-data-engine-integration`, HEAD `2e6b893`;
existing working changes preserved. No commit, push or release deployment.

## Browser access was recovered, then failed again

The Codex in-app browser actually returned its tab list and rendered SolarOne
and SEMS+ state in this run. Existing SolarOne authentication was reused. One
older SolarOne tab was signed in through its normal already-filled login form;
credentials were not read, extracted, printed or placed in tests. The user
signed into the expired SEMS+ session themselves. Successful reads/clicks and
screenshots establish that browser access worked, superseding the earlier claim
that native verification was unavailable throughout.

Later, before final Maintenance recapture, the same supported browser tool again
returned `Local browser use is disabled in Work settings`. One later observation
after independent verification still returned that error. No policy bypass,
alternative browser automation, private session extraction or config edit was
used. Only allowlisted boolean feature keys in the normal local config and
application preference paths were inspected: no explicit browser/computer-use
flag was found there; the two checked user/system requirements files were
absent. This does not rule out another client/workspace policy source or explain
the intermittent effective setting. Root cause remains unverified; it is not a
SolarOne application setting or missing user authorization. Official guidance
distinguishes effective feature/policy access from a website being open:
[check effective policy](https://learn.chatgpt.com/docs/enterprise/managed-configuration#check-the-effective-policy).

## Actual runtime recovery

The previously recorded controller19158 was no longer running and port8765 had
no listener at recovery. Its last exit cause was not established. After checking
process/port and the ordinary account-read gap, exactly one replacement
READ ONLY controller25323/session35643 was started against the same data
directory. No credentials/roles, archive quota or vendor budgets were changed.
No second controller or simulator was used as the operational server.

The actual collector resumed successful5/10 rotating receipts. Counts-only
checks retained VENDOR_ON_DEMAND, six structural links and zero commands and
durable telemetry/history/payload rows. Customer readings stay in bounded RAM.
This is actual collection health, not a device-source freshness or SLA claim.

## What was checked with real data

| Area | Actual observation | Limit |
| --- | --- | --- |
| SolarOne shell | Fifteen primary sidebar destinations were opened, their headings/content read and viewport JPEGs saved | Main destinations only, not every nested tab/form or a complete visual acceptance |
| Equipment naming | Two inverters, two bank containers and four port targets show the shared inverter/port context | Four targets are not proof of four independent physical packs |
| Operating-mode reads | Existing read action returned PV-export priority for inverter1 and battery charging for inverter2 | Monitoring observation only; not fresh command configuration |
| Native SEMS+ comparison | The inverter2 working-mode drawer showed battery charging, matching SolarOne; identity and daily generation/charge/discharge counters were inspected | Separate observation times; no simultaneous accuracy or calibration claim |
| Live update after fix | On an unchanged open device dialog, displayed AC changed from −0.78 to−0.80kW and temperature40.4 to40.2°C; month selection, open battery disclosure and focused port2 link remained | No injected event/data or manual refresh between the saved final before/after observations. Child values stayed16%/0kW; no claim they physically changed |
| Device history | Actual operation and MPPT charts loaded through the existing vendor-history UI; MPPT groups had8 power/voltage/current channels each | These inspected device/day/group paths only, not every history period or account |
| Map | OpenStreetMap street background and selected location loaded; the initial blank background was a pending-load image | Google Maps key path was not exercised or changed |
| Reports | Actual vendor energy split/distribution rendered, including load/grid and PV+battery/grid labels | Not verified billing/canonical-energy analytics |

Native files are outside Git/source packages in the task's
`artifacts/gw55-native` directory. They include15 main-screen JPEGs, device and
SEMS+ detail observations, and an actual before/after comparison. The screenshot
set is an intermediate native review, not a claim to have captured every UI.
The first Maintenance screenshot predates the naming fix below; final native
recapture was tool-blocked. Screenshots/DOM receipts contain the user's authorized
account data and are retained only in that local requested artifact area.

## Defects fixed during actual review

1. **Focused read-only monitor fallback.** Its15-second local snapshot tick used
   the same interaction guard as a destructive redraw. An interrupted stream
   could leave focused filter/period/battery views waiting indefinitely. The tick
   now takes the existing in-place update path, preserving focus, choices and
   expanded state. Hidden views, stale-response fencing, revoked access, local
   read scope and unmount cleanup remain. This is not faster vendor polling and
   does not touch editable control forms. Actual AC/temperature changes above
   were observed after reloading the shipped fix.
2. **Battery summary count/chevron overlap.** The global native-details rule and
   an older component rule left the count crowded against the chevron in a real
   device dialog. One shared CSS override now keeps the header flex layout with
   dedicated chevron space. Final before/after screenshots visibly separate the
   count and arrow. No inline or per-route stylesheet was introduced.
3. **Maintenance equipment names and types.** Actual review found raw serials
   and inconsistent ordering where inventory/control already used the shared
   catalogue. Health, firmware, work-order and plan selectors now use the same
   qualified equipment labels/order; identifiers remain secondary and target IDs
   unchanged. The Battery filter includes BAT_SYS/banks/racks through the shared
   family mapping. A source-specific UI sentence about SQLite was replaced with
   task wording, and unknown freshness is not labelled an actual offline state.
   This slice passed software checks but its final native render is still open.

4. **Map loading and expansion wording,27 October.** Both online providers now
   share a waiting status and an explicit retry after a slow frame. There is no
   automatic network loop or tile/key success assertion from a cross-origin
   iframe load. Narrow status text wraps inside the map. The global expansion
   note now gives Escape/Collapse guidance rather than claiming every expanded
   panel freezes data. Isolated software checks passed; native recapture of these
   two later changes is still unavailable and not represented by the26Oct images.

## Executed verification

| Scope | Result |
| --- | --- |
| Mounted monitor/battery/events/recovery/shared format UI |46 passed in58.63s |
| Maintenance naming/forms/navigation/battery-context UI |6 passed in11.01s |
| Maintenance API/execution/privacy/relationships/data-policy BE |65 passed in36.94s |
| Google/OSM waiting, privacy/configuration, map layout and expansion UI |23 passed in45.11s |
| Ruff,90 JS syntax/import/export checks, diff whitespace |Passed |
| Final27Oct build and package verification |309-file wheel,778-file sdist;305 application files byte-match,86 source records agree, checked private runtime paths absent |
| Current served modified assets |5 source/static files byte-match actual8765 responses |

These automated tests are isolated software regressions with real account/vendor
access blocked. They supplement, never replace, the native observations above.
Counts overlap older runs and are not a full-suite completion percentage.
Receipts are `work/gw53/gw55-{mounted-ui,maintenance-ui,maintenance-be,build}.log`,
`gw55-package-final.json`, `gw55-served-static.json` and runtime receipts.27Oct
follow-through adds `gw55-map-expansion-ui.log`, `gw55-served-static-27.json`,
`gw55-runtime-27.json` `gw55-build-27.log` and `gw55-package-final-27.json`. The27Oct build
supersedes the earlier package hashes, not the native26Oct observations.

## Physical control is still NOT accepted

No physical write was sent. No switch, power/SOC value, mode or firmware setting
was changed on SEMS+ or SolarOne. The existing authorized live operating-mode
reads were the only new settings-related actions; the previous four bounded
parameter probes were not replayed.

The production GoodWe cloud adapter still inherits the unimplemented engine
configuration/order contracts and has no commissioned production compiler
mapping. Its guarded sender has no independently established terminal-result
producer. Earlier requested settings observations lacked acquisition proof and
included an out-of-range zero; public callers' optimistic display updates are
not a reliable baseline/readback/rollback contract. The shown native modes do
not resolve that gap. A dormant switch cannot be assumed harmless without its
schedule/operating impact and reliable original value. No wildcard profile,
invented clock/order, direct browser write or safety-gate bypass was used to
make this appear accepted.

Remaining: establish an actual uncached/acquired configuration contract, exact
function semantics and correlated terminal result or synchronous proof; implement
the producer/compiler through the shared interfaces; then perform one bounded
reversible change with before/readback/rollback evidence under the existing user
authorization. The login/browser permission is not the missing authorization.

Other open acceptance items include full nested-screen/native parity, Google
key validation, native final Maintenance render, station/device online-state
evidence, alarm history reconciliation and broader history/EMS input coverage.
The DE/AI plan's current partial implementations and the no-mirroring policy are
reconciled in the backlog; neither internal analytics nor these screenshots
establish whole-GoodWe, physical or release readiness.

## Deliverable and27 October recovery

The local native review archive is `SolarOne-native-UI-review-2026-10-26.zip`
under the calling task's `artifacts/` directory:25actual JPEG images,15primary
sidebar destinations,28members including `UI-REVIEW.md`, offline `index.html`
and the SHA-256 manifest. All images decoded and their archive bytes matched;
ZIP CRC verification passed. No DOM/session/raw vendor payload files were added
to the ZIP or source package. The review explicitly labels old Maintenance and
pending initial map captures; later source changes are not faked in these images.

Archive bytes: 1428421; SHA-256:
`e06e391e075aaa6c982b980fdc51ecf029b9bcbbb53ea7227476258258ecc330`.

At27Oct00:34:56UTC+07 the same25323 process still listened on8765; actual
collector success00:34:50,5receipts/10rotating targets. Counts remained0commands,
0durable telemetry/history/payload,6structural links and DB2641920bytes under
VENDOR_ON_DEMAND. This is collection/retention evidence, not physical control.
The supported native tool again returned the same disabled error at continuation;
no bypass or inference that the user had not authorized access was used.
