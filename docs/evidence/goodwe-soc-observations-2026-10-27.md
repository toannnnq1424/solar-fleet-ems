# GW59 — native access and SOC observation coverage

27 October 2026. This continues GW58; it does not claim physical acceptance.

## Actual browser and runtime recovery

The supported Codex in-app browser became usable again without a settings or
permission change. The existing SolarOne tab was a connection-refused error page
because the local server had stopped. Its internal data URL was rejected by the
browser URL policy; a new ordinary HTTP tab opened correctly after runtime
recovery. No error-page policy, authentication or browser protection was bypassed.

There was no controller process/listener. The last recorded collection attempt
was over5621seconds earlier. One readonly controller was started against the
same data directory (PID44178/session34814/port8765). The normal SolarOne form
autofilled existing credentials on focus and was submitted by the agent. SEMS+
retained its authenticated session. No password, cookie, token or account session
was extracted, copied or added to source/tests/evidence.

## Scoped native observations

The native inverter backup menu, energy/battery tabs and the explicitly linked
BAT1 page were opened. No switch, execute, save, restart, protection setting or
embedded logger tunnel was activated. The BAT1 SOC limits appeared as100%,15%
and40%. Network inspection showed the cache getter returning whole-address
`resultValues` rows for these fields, with no independent acquisition timestamp
or terminal command receipt in those rows.

| Native translateKey | Shared read-only kind | Display meaning |
|---|---|---|
| soc_upper_limit | charge_soc_upper | SOC upper limit |
| on_soc_lower | ongrid_soc_lower | On-grid SOC lower limit |
| off_grid_soc_lower_limit | offgrid_soc_lower | Off-grid SOC lower limit |

These three fields were control3, percent, gain1, U16 in the observed catalogue.
Their outer declared interval was[0,100]. The lower limits carried rangeType2
and an opaque upperLimit reference; the immediate-charge end SOC also carried
rangeType2 with outer[1,100]. Immediate-charge power carried rangeType0 with
outer[0,100]. The references are not resolved or treated as literal numeric
limits. A declared interval alone does not establish a permissible write.

The inspection adapter discovers addresses/function IDs from the selected
catalogue; this change does not put serial-specific IDs, register constants,
customer values or firmware-specific write profiles in source. The shared DTO
adds the three finite numeric observation kinds and an explicit range-dependency
classification. Unknown metadata stays unknown. Values0, missing values,
ambiguous selection and response source remain distinct. Frontend values retain
their cache/request source and remain non-editable; dependency details stay in
the existing reading disclosure. Verification results follow after execution.

## Evidence boundary

Existing source provenance remains
`GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016`; the native observation supplements
the independently implemented catalogue/cache reader. Proprietary client code
was not copied. Screenshots are saved outside Git/packages in the current task's
artifact directory. No raw network archive or customer response is retained.

GoodWe physical control still needs an independently reviewed configuration/
terminal-result producer and appropriate technical operator context. Cache
values100/15/40 are useful display observations, not a restoration baseline or
permission to send a command. Default runtime stays readonly; no command, trial,
role grant or acceptance has been created by this work.

## Software verification and native follow-through

Main's consolidated affected backend scope passed223tests/3warnings in14.84s;
the warnings are two dependency deprecations and an intentionally invalid
source-timestamp DTO serializer fixture. The related mounted UI scope passed
41tests in71.64s, including both languages, light/dark, narrow/wide layouts,
cache/request source distinction, linked bounds, no native key exposure and no
command creation. The delegated267-test scope overlaps other files and is not
added to these counts. Ruff,91module syntax/import linkage, whitespace and the
two synchronized source-registry checks passed. No real account/hardware was
used in automated tests.

Native OSM QA displayed actual street tiles and the plant marker, rather than
inferring success from iframe load. The current Maintenance page was also read;
it still distinguishes missing verified observations from electrical health.
The current small viewport stacks panels; these captures are not pixel-parity
or complete nested-screen acceptance. Post-reload SOC reads and captures follow.

## 28 October continuation — native verification and a discovered collection failure

The user confirmed that only SEMS+ is available now. Cloud remains the active
path; [optional site access](../optional-site-access-vi.md) documents LAN,
Modbus/gateway and the existing read-only Home Assistant bridge without making
them prerequisites or claiming local control support.

Session72683 from the preceding handoff no longer existed on recovery. After
verifying no controller/listener and a14012s+ account gap, one detached readonly
PID72940 was started against the same data. Ordinary SolarOne autofill login and
the retained SEMS+ session worked. Supported browser handles briefly failed
with `browser.user is unavailable`; a documented REPL reset recovered the same
IAB browser/tabs. No browser security setting or authentication was bypassed.

A single explicit SolarOne battery-cache inspection on inverter2 displayed the
upper/on-grid/off-grid limits100/15/40 for group1. Group2 returned15/40 and no
upper-limit entry; the missing entry was not copied from group1. Immediate
charge endSOC0 remained outside its declared interval; it was not clamped.
These are display observations, not a verified restore baseline. No command,
trial, role grant, native setter or acceptance was created.

During the actual nested-tab sweep, Collection returned500. The traceback
identified `CollectionPolicy(interval_seconds=60)` conflicting with the DTO's
hardcoded120s floor. The DTO now admits positive bounded intervals; the existing
POST path continues to enforce each adapter/platform's actual minimum and
revision. Defaults stay120 except where the registered platform supplies another
floor. GET does not create a stored policy. Synthetic contracts cover SEMS+60,
legacy GoodWe300 and a generic120s registration, rejection below each floor,
revision conflicts and scheduling boundaries. Collection statuses use localized
allowlisted labels instead of raw internal enums.

The actual Collection page now displays60seconds and rotating collection without
saving a policy or changing quotas. PID72940 was gracefully stopped and the port
verified vacant; after111s since the previous account attempt, one readonly
PID75725 started. A later counts-only check at08:11:57Z showed a successful
08:11:07Z collection,5/10rotation,0commands/durable history,6relationships and
VENDOR_ON_DEMAND. A transient startup ERROR snapshot is retained separately,
not misrepresented as continuous success. The existing2650112-byte DB remains.

Maintenance now presents missing observations as Awaiting data, separate from
open alerts and stale verified observations. Observable is not labelled Normal;
unknown internal reasons are not printed. Reasons and battery assessment limits
are folded into shared native disclosures. Actual Maintenance displayed10awaiting
data instead of10fault-like warnings; no vendor cache became verified health.

Native screenshot review also found a wrapped serial and oversized control cards.
The shared identity gives the serial its own single line/title, and the global
stylesheet reduces group-card height without reducing touch targets. The shared
live device monitor now keeps the large vendor-parameter block collapsed by
default. Its existing navigation opens/focuses it, and receipt updates preserve
its open state, filters and in-place refresh. No route-specific stylesheet or
new sidebar was added.

Additional software receipts:49collection/backend tests passed/2dependency
warnings8.74s; first UI cadence run had2test failures from a wrong route in the
new fixture, corrected to the existing Reports-owned route; final7relatedUI
passed12.90s. Final46control/configuration/maintenanceUI passed82.62s, and42native
parameter/report/refreshUI passed42.36s. The earlier5maintenanceUI and41UI/223BE
scopes overlap later verification; do not add them into a full-suite count.
Build/source/privacy/native-capture receipts and final checkpoint follow below.

## Final native, package and recovery receipts — 28 October

With the same open device monitor, actual displayed AC changed44.39to42.39kW
between08:13:07Zand08:14:38Z. The MPPT filter remained24/98fields and its native
parameter disclosure stayed open; no explicit vendor-read button was pressed.
The raw value was read from the SVG text content, not its unsupported innerText.
This verifies mounted periodic cloud display, not a per-second inverter stream
or physical command acceptance.

Final native archive:185JPEG/191members/18453617bytes, SHA256
`13d8117034c9f1a652f2b445aec4bd66f774867acdef0c34447572852f018c73`.157captures are from28October and28prior actual captures are
preserved from26–27October. It includes UI review MD, optional access guide,
manifest, offline gallery and a minimal live-update UI check. The earlier GW55
ZIP is byte-identical. Three early capture/readiness cases were rechecked;
Control/Maintenance were recaptured after visible content and the attention tab
was recaptured with its loaded empty state. Local OCR is only a supplementary
loading-text check, not acceptance. The earlier Collection500 picture is labelled
before-fix-error; its repaired60s view is separate. No fixture screenshot is used.
Conditional workflow states requiring records/commands, allroles/themes/widths,
every wizard/disclosure and pixel parity remain unfinished as listed in manifest.

Final wheel315members and sdist804members both byte-match311source files;
private paths0. Ruff,91JS syntax/import linkage,2registry tests and whitespace
checks pass. Final counts-only runtime check08:20:28Z: one readonlyPID75725,
actual collection success08:19:32Z,5/10rotation,0commands/trials/durable history,
6relationships,VENDOR_ON_DEMAND,DB2650112bytes;27served static files byte-match.
No test runner is left running. Source inventory/checkpoint/roadmap are updated.
The implemented software and screenshot evidence do not close the production
GoodWe acquisition/result/compiler or physical readback/restore boundary.

Final presentation guard: an explicit `online:false` remains a visible connection
review warning even when verified channels are absent; only unknown connectivity
with missing observations is neutral Awaiting data. Final5maintenanceUI passed
9.85s after this guard, including mixed unknown/observable/alert/stale/disconnected
rows, filters and closed reasons in VI/EN. Ruff/91JS/diff/final build/package bytes
were rerun after the source change; all passed. No physical side effect.
