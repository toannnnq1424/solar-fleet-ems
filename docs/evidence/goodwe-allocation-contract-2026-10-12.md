# SEMS+ explicit energy-allocation contract — 12 October 2026

## Scope and evidence level

Read-only interoperability inspection of GoodWe's current public HK web client.
Public JavaScript was inspected in memory; the implementation and synthetic tests
are independently authored. The parent subsequently integrated scoped reads via
the existing authorized vault-backed connector. No hardware writes or browser
credential extraction. No proprietary implementation or artwork is redistributed.

The initial sidecar supplied parser tests only. Subsequent parent integration
observed a successful authorized HK receipt at 13:05 UTC: six explicit directed
edges and three source / three destination totals, with REPORTED status. This
accepts that station/account's read schema only, not other regions or hardware
control. Raw customer values and identifiers are not included in this document.

## Official public sources and reproducibility

Fetched on 2026-10-12 from [HK SEMS+](https://hk-semsplus.goodwe.com/).
Asset SHA-256 values below cover the fetched UTF-8 text. Minified symbol names
are build-specific navigation anchors, not stable API names.

| Public source | SHA-256 | Relevant anchor |
|---|---|---|
| [config.js](https://hk-semsplus.goodwe.com/config.js) | `b0d87f3eec3625464db0e172c581a0a2cb151193ff67ca156e7b76bc8bbbd0d2` | `semsPlantPrefix` is `/web` |
| [semsV2.bbf69e91.js](https://hk-semsplus.goodwe.com/assets/js/semsV2.bbf69e91.js) | `49232252b11e1d25bd7ded8cb61ac28aeb25650a14cb29605f2cd4bc449e5a57` | Current HTML entry; station asset references |
| [index.module.02741afb.js](https://hk-semsplus.goodwe.com/assets/js/index.module.02741afb.js) | `0f04dcdb24f6c3f69137e39d64866989922dc36cbabcbc502e203686dfbacef0` | `dl`, exported as `eb`; `Fc`, exported as `ea` |
| [index.00c1b743.js](https://hk-semsplus.goodwe.com/assets/js/index.00c1b743.js) | `959e23db5af72910da1bd2d89d826b996d19937fd26d3f2b06ead1ba71160e0d` | Imports `eb` as `U`; `fr` Sankey component; `tr` node definitions |
| [user.13af17e2.js](https://hk-semsplus.goodwe.com/assets/js/user.13af17e2.js) | `6109776cf53984d4db2088491f53f2f7b358277b6bf97008efa0c5a91c0bf49c` | Plant prefix exported as `m`, imported as `Ie` by API module |

These are authoritative observations of the vendor's shipped client, not a
published third-party API support agreement, release guarantee, billing contract
or cross-region acceptance record.

## Request and response

- Method/path: `POST /web/sems/sems-plant/api/stations/sanki`. Keep the vendor's
  `sanki` spelling. This is distinct from `/stations/statistics` and `/stations/flow`.
- Station metadata advertises comma-separated node items under
  `chartMap.generate_flow_snaki`. Keep the separate `snaki` spelling here.
  `generate_flow_column` belongs to the consumption/generation statistics view
  and is not an allocation advertisement.
- The component passes chart parameters plus `stationId` and the advertised
  `items`. Initial chart parameters include `chartType`, `dimension`, `dateType`,
  `startTime`, `endTime`. Calendar boundaries are formatted as
  `YYYY-MM-DD HH:mm:ss` using the station-time helper. This inspection does not
  establish which extra chart parameters the server requires or ignores.
- API helper unwraps response `data`. The pure parser takes that unwrapped
  successful object; it is not an envelope or vendor-error parser.
- Top-level named node totals accompany `links`, an object whose keys encode
  `sourceItem:targetItem` and whose values are explicit edge energies. The client
  splits the key at `:`, checks both endpoints against advertised nodes and
  uses the value for that edge. It does not derive pairings from the node totals.
- **Unit correction:** native values are **kWh**, not Wh. The client passes the
  base label `Wh` but `convertWithNoSpace` defaults to prefix `k`; it divides by
  1,000 only when displaying MWh. The initial sidecar's Wh interpretation was
  incorrect and was corrected before live allocation activation. Rechecked
  [pageTracking.3f1c6075.js](https://hk-semsplus.goodwe.com/assets/js/pageTracking.3f1c6075.js)
  and `useNumberFormat.982d6ff6.js` after the public build changed during inspection.
  Both flat consumption components and Sankey values retain their native kWh
  scale in the neutral interface. No factor-of-1,000 conversion is applied.
- The client coerces numeric strings, rounds for display and applies absolute
  values to links. Those presentation choices do not prove a negative-value
  protocol. This parser retains precision and rejects negative or invalid values.
- Vendor error `P0360` is displayed as `current_energy_flow_not_displayed`; the
  UI's fallback zero objects are presentation state, not measured zero energy.
  The caller must retain that error as unavailable, never feed fallback zeros
  into the parser as a successful response.

## Exact node mapping

| Native item | Role | Neutral node |
|---|---|---|
| `proPvStats` | Source | `solar` |
| `proDischarStats` | Source | `battery` |
| `proPurchaseStats` | Source | `grid` |
| `proThirdStats` | Source | `third_party` |
| `proDieselStats` | Source | `generator` |
| `proCharStats` | Target | `battery` |
| `proConsumStats` | Target | `load` |
| `proGridStats` | Target | `grid` |

Native battery discharge/charge and grid purchase/export retain distinct roles
even though each pair shares a neutral node label. Only present wire edges are
returned. No assumption that all 15 source/target pairs occur, nor that matching
totals determine any missing pair. These are interval energy allocations, not
instantaneous power, wiring topology, efficiency or source provenance inside a
battery. No loss/balance correction or synthetic reconciliation is performed.

## Pure interface and absence policy

`src/solar_fleet/goodwe_energy_allocation.py` exposes:

- `advertised_allocation_items(metadata) -> list[str]`: reads the exact metadata
  key, intersects with the eight known items, deduplicates in stable source/target
  order, and requires at least one source and target. Missing/malformed/oversized
  metadata yields `[]`, never the full list. Unknown future items are not requested.
- `parse_energy_allocation(data, *, items) -> EnergyAllocation`: requires the
  exact allowlisted request items. No I/O, credentials, defaults from other
  metrics, or mutation of the caller's data.
- Neutral `EnergyAllocationEdge(source, target, energy_kwh)` and
  `EnergyAllocation(status, edges, sources_kwh, targets_kwh)` live in
  `energy_allocation.py`; the vendor parser only translates advertised fields.
  Numeric validation stays strict; only JSON list-to-tuple container conversion
  is allowed for persisted edges. Containing report owns station identity,
  requested interval, timezone and provenance; none is invented here.

| Status | Meaning | Edges |
|---|---|---|
| `REPORTED` | At least one valid explicitly reported edge, including numeric zero | Sparse tuple |
| `EMPTY` | Successful data explicitly contains `links: {}` | Empty |
| `UNAVAILABLE` | No usable advertisement, no payload, or absent/null `links` | Empty |
| `INVALID` | Malformed payload/items/links, unknown/reversed/unadvertised edge, or invalid energy | Empty |

One invalid edge rejects the complete allocation to avoid a plausible partial
diagram. Numeric strings use decimal/exponent syntax; booleans, blanks, nested
values, nonfinite numbers and negatives are invalid. Missing edges never become
zero. Empty does not establish that the plant used no energy. `REPORTED` describes
successful parsing only; one authorized HK station now has live schema acceptance.

## Verification and untouched scope

Tests cover sparse explicit edges, all source/target labels, kWh without rounding,
explicit zero, missing versus empty data, no totals inference, invalid values,
reversed/unknown/unadvertised links, advertisement gating, strict persisted-model
validation and JSON round-trip. All fixtures are synthetic under `tests/`.
Focused execution: **59 passed** with
`PYTHONDONTWRITEBYTECODE=1 work/ui-venv/bin/python -m pytest tests/test_goodwe_energy_allocation.py -q -p no:cacheprovider`.
Ruff passed for the two new Python files with `--no-cache`. No full suite ran.

Parent integration adds the optional contract to ReportedEnergy, three advertised
calendar-period requests cached for 300 seconds, and shared UI consumption/flow
tabs. Rediscovery clears the bounded per-station cache. Quota/authentication errors
stop reads; unsupported requests remain UNAVAILABLE, never zero. Period and view
selection survive mounted refresh. Node shares appear only if explicit node
totals match all returned edges; missing edges are never synthesized. The diagram
is interval energy, not instantaneous power or battery origin tracing.

## Consumption interface

`energy_distribution.py` defines two independent splits in kWh. AC generation
uses `proSelfConsum` (Tới Tải), `proGrid` (Tới Lưới), `proAcTotal`. Consumption
uses `proPvStoreContribution` (Từ PV và pin), `proPurchaseLoad` (Từ Lưới), and
`proDieselLoad` when supplied. Each split uses its own denominator. Exception
flags, missing channels or inconsistent totals suppress percentages and arcs.
Standalone `self_use_percent` and `contribution_percent` are not these splits.
Fields are requested only from `chartMap.generate_flow_column` advertisement.

Both components use the shared stylesheet, Poppins (self-hosted OFL with notice),
orange/green/blue gradients and theme tokens. No forced dark theme or external
font requests. The interface and frontend do not depend on GoodWe field names.
Full reference parity, MPPT, tariff overlays and broader device feature acceptance
remain separate work; no blanket GoodWe-complete claim. No backlog/checkpoint,
commit or push in this batch.

## Parent verification record

- Full backend: `python -m pytest tests -q`: **2,143 passed**, 13 existing
  dependency deprecation warnings, 337.65 s.
- Full isolated browser suite: `python -m pytest ui_tests -q`: **196 passed**,
  327.65 s. These runs preceded final JSON-container regression and layout polish.
- After those changes: affected backend **179 passed**, 2 dependency warnings;
  affected UI **24 passed**. Includes persisted JSON round-trip through the
  authenticated report endpoint, scope/credential revocation, unit preservation,
  quota stop, unsupported allocation, missing versus zero, tab/period preservation,
  responsive light/dark layouts and keyboard accessibility.
- One combined BE+UI command stopped during collection because the suites share
  a test basename; separate suite invocations above completed. No failed test
  was hidden or counted as passed.
- Ruff on src/tests/ui_tests and JS syntax checks passed. Wheel/sdist build passed;
  self-hosted font license and assets are packaged. Final ring orientation was
  aligned with the reference (orange left / blue right); final visual QA is separate
  from the earlier full-suite result.
- Live UI now renders both distribution pairs, real explicit links and native
  node totals. Successive natural collector receipts changed consumption values
  without manual vendor requests. Initial post-restart page had no vendor cards
  due to strict tuple/list deserialization; allowing only the JSON container
  conversion and adding the real storage-path regression corrected this. No
  credentials, customer values or screenshot identifiers enter the repository.
