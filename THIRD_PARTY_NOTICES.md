# Third-party integration notices

23 October — **EMHASS**, Copyright (c) 2021-2026 David HERNANDEZ TORRES, MIT.
`Forecast.get_mix_forecast` from the user-supplied 0.18.3 source was adapted into
`vendor/emhass/forecast_feedback.py`: immutable scalar/sequence input and strict
finite-value handling, with pandas/HA imports removed. Original forecast.py
SHA256 `8cf557d241b7b9f77380a50dd3b1716afcd18d685690a17ca564f34b2406d071`.
[MIT notice](src/solar_fleet/data/licenses/emhass-MIT.txt) is packaged. SolarOne
adds current source/binding/hour validation. No EMHASS solver or server imported.

29 November — **Predbat ControlLedger local reference**. Copyright Trefor
Southwell 2026, All Rights Reserved. The 23 October internal evaluation used a
local source copy under user-reported usage rights. Public SolarOne source and
packages use the independently implemented `control_ownership.py`. The local
reference and its license copy are excluded from distribution. SolarOne tracks
verified readback, binding and source time in memory.

19 October CTL-32 — **Predbat**, Copyright Trefor Southwell 2026 — All Rights
Reserved. Local `apps/predbat/inverter.py`, SHA256
`8ff6f1bc384313cf5777ac212cbf6681435483a4067a541678abbc6dc8876642`,
was inspected for the bounded post-write polling design. SolarOne implements
that design independently in its async command engine; no upstream source text,
HA runtime, retry loop or dependency is copied. User-reported purchased rights
authorize reuse for this work, not an independently verified unrestricted
redistribution grant. See docs/evidence/control-feedback-wait-2026-10-19.md.

19 October SEMS+ dispatch follow-up: the existing pinned MIT SEMS client setter
and official public `index.2fc714af.js` were inspected for the numeric request
envelope. The bounded guarded sender is independently implemented; no vendor
JavaScript copied/executed, no upstream retries or optimistic success reused.
Existing MIT attribution below remains applicable. No new dependency, accepted
intent mapping, device-result parser or physical acceptance is implied.

- **goodwe 0.4.10** — Copyright (c) 2021 Marcel Blijleven, MIT. Optional `local-goodwe` dependency for the shared local read adapter, pinned to 0.4.10; [release source](https://github.com/marcelblijleven/goodwe/tree/66dfcdd9cd947bfd799f2bddb40b4e05ba9db6f6). `goodwe/__init__.py`, `inverter.py`, `protocol.py`, ET/ES/DT drivers inspected against the user-provided before_project copy; ET source SHA256 matches the release. Family/protocol discovery and decoding are delegated to the library, not copied per serial. [MIT notice](src/solar_fleet/data/licenses/goodwe-MIT.txt) is packaged. This does not enable local writes or replace SEMS+ cloud commands; no plant connection was made in these tests.

18 October SEMS+ metadata follow-up: official public client assets
`index.2fc714af.js`, `index.module.1256c523.js`, `index.8033c0b5.js` independently
inspected for equipment information/firmware GET contracts. No proprietary code
copied or executed; optional observation does not promote accepted identity.
Hashes and applicability are retained in both source registries.

- **Plus Jakarta Sans** — Copyright 2020 The Plus Jakarta Sans Project Authors. SolarOne bundles the upright variable font from [Google Fonts at 8cd7d0de](https://github.com/google/fonts/tree/8cd7d0de/ofl/plusjakartasans) under the [SIL Open Font License 1.1](src/solar_fleet/static/fonts/OFL-PlusJakartaSans.txt). It covers the Vietnamese and English UI without a second text family.
- **Poppins** — Copyright 2020 The Poppins Project Authors (https://github.com/itfoundry/Poppins), SIL Open Font License 1.1. Unmodified Regular/SemiBold fonts from [google/fonts at bd8f81ddb5c74d5c8897b36ad88b440266245103](https://github.com/google/fonts/tree/bd8f81ddb5c74d5c8897b36ad88b440266245103/ofl/poppins) are retained under `static/fonts/` for compatibility with earlier reports. [Full OFL notice](src/solar_fleet/static/fonts/OFL-Poppins.txt) is bundled. No proprietary SEMS+ artwork or implementation was copied.

- **goodwe-sems-home-assistant** — Copyright (c) 2026 Tim Soethout, MIT. [Pinned source](https://github.com/TimSoethout/goodwe-sems-home-assistant/tree/72c06c72caf0600272ca2ac17db6474af60d59ae), `custom_components/sems/sems_api.py`, `api_examples/station_flow*.json`, `api_examples/semsplus_hybrid`, tests and release notes informed the independently structured station-report contract in `goodwe_plus.py`. No Home Assistant runtime or customer fixtures copied. [Full MIT notice](src/solar_fleet/data/licenses/goodwe-sems-home-assistant-LICENSE.txt). Reports remain monitoring-only, not canonical/control/billing observations.

- **ioBroker.goodwe-sems** — Copyright (c) 2026 Stefan Bühler, MIT. [Pinned revision](https://github.com/bueste/ioBroker.goodwe-sems/tree/5d6b4796e60a022a97b38fdb0f551304cf518033), `lib/semsApi.js`, `lib/mapping.js`, `test/unit/semsApi.test.js`: authentication/signature and native read contracts adapted into independently structured `adapters/goodwe_plus.py`. No upstream source tree or dependency installed. [Full MIT notice](src/solar_fleet/data/licenses/iobroker-goodwe-sems-LICENSE.txt) is packaged. Explicit consent, strict regional routes and shared scope guards replace automatic agreement/fallback/retry behavior. This is experimental read interoperability, not official API approval or live acceptance.

- **Natural Earth 1:110m land** — public-domain physical coastline data, downloaded 2026-10-04 from [ne_110m_land.geojson at ca96624a56bd078437bca8184e78163e5039ad19](https://github.com/nvkelso/natural-earth-vector/blob/ca96624a56bd078437bca8184e78163e5039ad19/geojson/ne_110m_land.geojson). Geometry independently projected to Mercator and rounded to two decimals in `static/map-land.js`; no country boundaries or operational data are included. [Public-domain terms](https://www.naturalearthdata.com/about/terms-of-use/). This is a low-detail overview, not street navigation.

No complete community source trees are vendored. Normalized MIT model definitions and an adapted MIT forecasting algorithm are included; their scope and licenses are listed below. Independently implemented contracts and read compatibility research must not be presented as manufacturer certification.

- **pysolarmanv5 3.0.6** — Jonathan McCrohan, MIT. Optional dependency for explicitly configured SOLARMAN V5 reads. [Source/license at inspected revision](https://github.com/jmccrohan/pysolarmanv5/tree/8cfe84650f48f0803c32b3c4ca061364abd9cf49). Distribution retains upstream notices; no generic register maps copied.
- **ha-solarman** — David Rapan and contributors, MIT. [Pinned revision](https://github.com/davidrapan/ha-solarman/tree/ac1d88b83268beeb0511b8a1b7fc8e17deddc044). 30 definition files converted to inert model-library JSON with source hashes; only supported decode semantics implemented, no HA YAML executed. [Full MIT notice](src/solar_fleet/data/licenses/ha-solarman-MIT.txt).
- **solar-inverter-modbus-registers** — Daniel Szlaski, MIT. [Pinned revision](https://github.com/szlaskidaniel/solar-inverter-modbus-registers/tree/9fa04b0d4a8e8ed2e578302469a445938a0f34f0). All 10 profiles normalized; unsupported semantics retained as blocked fields. [Full MIT notice](src/solar_fleet/data/licenses/glance-registers-MIT.txt).
- **Sungrow SHx Home Assistant** — mkaiser and contributors, MIT. [Pinned revision](https://github.com/mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant/tree/310635c6e2c1122f5adb54fba7fdf33a7cb85142). 99 sensor definitions normalized into one candidate; no automation/secrets YAML executed. [Full MIT notice](src/solar_fleet/data/licenses/sungrow-ha-MIT.txt).
- **SEM community** — Copyright (c) 2025 belinea4071, MIT. [Pinned revision](https://github.com/traktore-org/sem-community/tree/45438efcb382f065927713ae44f4878b62b694f7). HourlyProfile EWMA adapted in forecast_baseline.py with date/coverage/dedup/source gates. Flow card and shared rendering read as design references; Solar Fleet flow component implemented independently. [Full MIT notice](src/solar_fleet/data/licenses/sem-community-MIT.txt).

[Source lock with per-file hashes](src/solar_fleet/data/model-source-lock.json), [full 30-project review](docs/legacy-project-audit.md) and [operating boundaries](docs/model-library-and-home-assistant.md) describe changes and exclusions. No Predbat code has been copied in this batch. On 19 October the user stated purchased Predbat usage rights and authorized SolarOne reuse; the earlier public-license-only exclusion is superseded for this work. Preserve author notices and record actual adapted modules when imported; this is user-reported entitlement, not an assertion of unrestricted redistribution. Unclear-license solis-modbus-ha remains unimported; copyleft projects remain research/independent installations in this batch.
- **FusionSolar** — EnergieID cvba-so, MIT (copyright 2020). [Inspected revision/source/license](https://github.com/EnergieID/FusionSolar/tree/0ffcb7db3a47c466f85354536b45d03de8338087). client.py used to cross-check Northbound read behavior; no dependency/vendor copy.
- **PyPi_GrowattServer** — indykoning and contributors, MIT. [Inspected revision/source/license](https://github.com/indykoning/PyPi_GrowattServer/tree/6469d881462eaa4a3b3c6e3cfa6f17082e86eaf5). base_api.py and OpenAPI v1 device files researched; no dependency/vendor copy.
- **pygoodwe** — yaleman and contributors, MIT. [Inspected revision/source/license](https://github.com/yaleman/pygoodwe/tree/a8f636d23c9921681d9e0fb8c7e0f3e5943f37c6). Classic SEMS contracts researched; no dependency/vendor copy.
- **ha-dessmonitor** — Copyright (c) 2025 Andreas Christoph Glaser <andreas.glaser@pm.me>, MIT. [Inspected revision/source/license](https://github.com/andreas-glaser/ha-dessmonitor/tree/3b530bf34d91eef43ec2474d971019fa48c5ae16). API, platform profiles, security tests and synthetic last-data fixtures informed the read-only `adapters/dessmonitor.py` wire contract and platform constants. No HA source tree or dependency is installed. The [complete MIT notice](src/solar_fleet/data/licenses/ha-dessmonitor-LICENSE.txt) is included in the wheel. See [applicability and limitations](docs/eybond-read-integration.md); no maintainer/manufacturer endorsement or live acceptance is claimed.

The former dwdobservatory notice was incorrect: that dependency was not installed or used by this project and the notice has been removed. Open-Meteo weather uses an HTTP service, not that library. Its data attribution is retained in weather metadata; deployment must account for the actual service plan/terms.

See [current contract index](docs/multivendor-contracts.md), [23 September adapter audit](docs/vendor-adapter-audit-2026-09-23.md), [later Eybond implementation](docs/eybond-read-integration.md) and [Bluesun boundaries](docs/bluesun-integration.md) for exact applicability. Installed dependencies retain their own licenses. Return to the [project README](README.md) or [documentation index](docs/README.md).

## SEMS+ settings inspection follow-up (15 October 2026)

19 October CTL-31: the same pinned MIT `sems_api.py` immediate-charge setter
methods were rechecked for distinct end-SOC and power log keys. Numeric compiler,
definition digest pinning and registry checks are independently implemented;
no upstream addresses, model ranges, optimistic success or retry behavior copied.
No new dependency or physical control acceptance. Predbat's local `License.md`
was rechecked: no Predbat implementation is copied into this product.

18 October: the same public-client settings asset and `pageTracking.3f1c6075.js`
were independently inspected for numeric display intervals and unchanged response
values. The bounded range parser is original code, not copied/executed vendor
JavaScript. No additional third-party dependency or control mapping introduced;
see `docs/evidence/settings-declared-ranges-2026-10-18.md`.

16 October follow-up: official public client assets `index.8033c0b5.js`,
`index.2fc714af.js` and `index.module.1256c523.js` were inspected for the separate
inverter catalogue route/menuCode contract. `goodwe_settings_catalogue.py` is an
independent interoperability implementation; proprietary JavaScript/artwork is
not copied, bundled or executed. Hashes and limitations are recorded in the
source registries and `docs/evidence/inverter-settings-catalogue-2026-10-16.md`.

CTL-22 reinspection of the same pinned assets and upstream MIT method informed
the independent requested-parameter read path. No vendor write implementation,
optimistic value echo, retry behavior or proprietary source was copied. Request
response is not device readback; see `docs/evidence/requested-settings-read-2026-10-16.md`.

The same pinned MIT goodwe-sems-home-assistant revision above informed
`adapters/goodwe_settings.py`. Inspected `sems_api.py` cabinet/function/cache
methods, `__init__.py` battery selection, immediate-charging/API tests and
`api_examples/device_start_stop.json`. SolarOne uses discovered IDs and numeric
read-only observations; it does not reuse upstream write/retry/fallback behavior
or execute Home Assistant code. The complete Tim Soethout MIT notice is packaged.

## OpenStreetMap embed (14 October 2026)

Optional map provider uses the hosted OpenStreetMap iframe, not bundled tiles or
upstream JavaScript. Map data © OpenStreetMap contributors under ODbL. Attribution
is visible in SolarOne and the embedded map. See https://www.openstreetmap.org/copyright
and https://wiki.openstreetmap.org/wiki/Export. No bulk/offline tile download or
geocoding service is implemented.


### GoodWe transport repair · 27 October 2026

`src/solar_fleet/goodwe_transport.py` adapts the MIT goodwe0.4.10 interfaces above
using bounded SolarOne transport/driver subclasses. The existing full Marcel
Blijleven MIT notice is retained and packaged. The optional upstream dependency
continues to own family discovery, command encoding and sensor decoding; installed
library globals are not patched. A private connector namespace binds the reviewed
protocols before the first discovery exchange. TCP transaction/header/frame checks,
per-attempt callbacks and propagated cancellation replace the affected transport
behavior; configured telemetry-read retries remain bounded. This repair does not
provide a hardware write path, cloud receipt or uncached configuration proof.
Source files, local release-matched hashes, tests and limitations are recorded in
[repair evidence](docs/evidence/goodwe-protocol-repair-2026-10-27.md).
