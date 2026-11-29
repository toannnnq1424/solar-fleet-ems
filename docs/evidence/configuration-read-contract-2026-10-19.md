# CTL-34 — preserve requested read mode across execution and reconciliation

19 October 2026. Shared implementation, isolated fixtures; no physical write.

## Defects and implementation

`CommandEngine._read_config` previously caught any `TypeError` from a guarded
dynamic read and executed configuration again without `dynamic_read`. An
adapter parser or post-I/O authority failure could therefore issue another
request and downgrade to an adapter's default cached read. This is distinct
from legacy Python readers that genuinely do not accept the keyword.

`configuration_read.read_configuration` now binds the callable signature before
I/O. Legacy readers execute once without the keyword; modern readers receive
the requested mode once. Invalid/opaque signatures fail without a read. A
runtime TypeError never triggers another call and is returned as a sanitized
error, not vendor payload/exception text. Existing guard composition,
cancellation, freshness validation and command quarantine remain in force.

Reconciliation previously called the default configuration reader directly.
It now uses the same shared helper with dynamic_read=True, so a modern adapter
does not use cached/default mode when resolving an unknown command. Freshness,
terminal order, exact profile, authority and audit checks remain mandatory.
The ordinary read-only configuration display endpoint is unchanged.

VI/EN errors use compact plain-language copy through the existing i18n layer;
no new panel, per-route style, serial branch or control permission was added.

## Source review and limits

Re-read authorized before_project Predbat `inverter.py` `_poll_after_write` and
`write_and_poll_value`: the former refreshes feedback, while the latter also
contains retries, numeric coercion and HA sensor-state writes. These do not
supply a SEMS+ durable result or independent hardware-time contract. Existing
CTL-32 bounded feedback reuse remains; no new upstream code/dependency copied.

Focused public searches for GoodWe `waitingForDevice`/`getDeviceFunctionParameters`
and SEMS `setDeviceFunctionParameters` result returned no indexed matches in
this turn. This is not evidence that no contract exists. Existing pinned
official-client and MIT-client evidence remains applicable; no new source
mapping, synthetic receipt, freshness claim or capability was introduced.

GoodWe cloud result/configuration/mappings remain incomplete. These changes
repair the common execution boundary; they do not commission GoodWe or open
production control. Live browser inventory still reports browser use disabled
in Work settings; no workaround, new login request or real command was used.

## Verification (completed before interrupted runtime reload)

- 292 scoped BE tests passed / 12.38s (two dependency deprecation warnings):
  configuration_read, control, control_readback_polling, reconciliation_safety,
  transport_guard, deye, goodwe_control_transport, goodwe_numeric_compiler,
  control_integration_disable, security_revision_fences, legacy_reconciliation.
- Initial UI: 25 passed, one new VI copy test failed because hash navigation
  did not execute its language init script. Fixture now reloads after navigation;
  the app's language implementation was not weakened. Final consolidated UI:
  **26 passed / 42.42s**.
- Full BE suite: **2780 passed / 356.14s**, 15 warnings (dependency deprecations
  and deliberate malformed-timestamp serialization fixtures). A mistyped filename in the
  first scoped invocation produced no test run and is not counted.
- Scoped Ruff, JavaScript syntax, diff check and wheel/sdist build passed before
  final documentation. Wheel/sdist build also passed. Runtime reload interrupted
  after stopping the confirmed old listener85884 and verifying port vacant.
  Recovery on 23 October started one READ ONLY listener70213/session12561 with
  the same data directory; ordinary existing autofill login succeeded.
- Tests exercise legacy/keyword/callable readers, invalid signatures, runtime
  parser failures, post-I/O authority failure/cancellation, preview/pre-send/
  post-send failure, no resend, quarantine and dynamic reconciliation. All
  devices, accounts and orders are synthetic.

Next: continue the actual GoodWe result/configuration contract and transport reuse.
No quota, credential, acceptance, database cleanup, commit, push or deployment.
