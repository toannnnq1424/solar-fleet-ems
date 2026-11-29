# Equipment naming and ordering — 16 October 2026

## Request and implemented scope

The rollout selector showed bare serials in discovery order, mixing inverters,
battery banks, the logger and meter. The new vendor-neutral `equipmentCatalog`
presentation module groups by plant and explicit device type, applies natural
ordering (2 before 10), retains supplied names, and supplies localized numbered
labels for unnamed devices. Serial numbers remain visible separately.

The module is used by rollout selection/review, inventory cards/table and
inspectors, control selection, schedule targets, EMS rule targets and realtime
journal selection. Search uses the full precomputed catalog so it cannot renumber
results. Checkbox instances survive filtering; submitted target IDs are unchanged.
No stored device names, serials, bindings, capabilities or hardware settings change.

Fallback ordinals are display labels within a plant/type, **not confirmed SEMS+
device numbers**. They are stable for an unchanged inventory, not persistent asset
identifiers. Adding/removing/renaming devices can change fallback numbering. No
battery-to-inverter relationship is inferred from a serial prefix/suffix. Explicit
parent association and vendor-assigned names still need their own validated data
projection; this change does not claim to implement them.

Selected rows use theme-aware surface mixing. Shared form label/input colors use
global tokens. No route stylesheet, inline styles, new sidebar or physical command.

## Verification

- Backend: `tests/test_control_workspace.py tests/test_control_integration_disable.py
  tests/test_device_workspace.py tests/test_configuration_inspection.py`: 36 passed,
  3 warnings (two dependency deprecations and the intentional malformed timestamp
  fixture warning), 10.28 s.
- Initial UI batch: 16 passed, one harness failure because English login locators
  were used after switching the fixture to Vietnamese. Fixed language setup after
  login; corrected batch 17 passed, 27.94 s. Includes new label tests, existing
  rollout no-command test, configuration inspector and schedule editor contracts.
- Separate inventory/data/network/EMS readiness regression: 16 passed, 25.66 s.
- Visual review found insufficient contrast in selected dark-theme rows, despite
  functional tests passing. Corrected the colors and added minimum 4.5 contrast
  assertions for name, serial and secondary text. Light secondary text then
  measured 4.23 and was corrected too. **Final combined UI: 37 passed, 61.63 s**
  (`test_equipment_labels`, existing rollout test, configuration inspection,
  visual schedule editor, sidebar_device_data_network, ui_readiness and
  energy_history_toolbar). Earlier runs are superseded, not additive.
- Synthetic screenshots only: `work/qa-equipment-labels/`. Customer screenshot or
  payload has not been committed to evidence.

## Live verification

Existing authenticated SolarOne tab reloaded with the current code. Six devices
render as two inverters, two battery banks, one data logger and one meter, in that
order, with separate serial lines. The two already-checked targets were captured
from the old DOM and restored by exact serial in the new DOM. No draft was saved,
no preview/dispatch was requested. The controller is READ ONLY; last observed
listener at that observation was PID 24923. Subsequent reader QA restarted it;
final listener is PID 27705 on loopback port 8765, terminal session 36145
(recheck on resume). The session later expired; reloading the temporary control
tab showed empty login fields. This does not undo the earlier naming verification.

## Continuing GoodWe work

This display fix is not whole-GoodWe acceptance. Settings-selector/cache decoding
was subsequently corrected in CTL-16 (see settings evidence); cloud write
compilation/send/order and fresh readback remain open. User authority
for safely bounded tests exists; that does not make unimplemented contracts work.

Public SEMS+ client inspection before this display priority found these candidate
contracts subsequently implemented and fixture-tested, not yet validated by live settings values:

- Related devices use the actual parent device type; battery-bank children can be
  nested under `relatedDevices`, with connected BAT_SYS/BATTERY_RACK children and
  an explicit `no` selector. Never derive that selector from a serial.
- The menu can contain recursive `children`, `functions` and `relationFuncs`.
- Cache values can be under `resultValues[sn]`; the reader now supports that and
  the earlier community `{sn,data}` shape. Cache is not fresh command readback.
- Public source inspection is protocol research, not a license to copy vendor JS.

Inspected asset receipts (public assets, 16 October; independently implement only):

| URL under https://semsplus.goodwe.com/assets/js/ | SHA-256 |
|---|---|
| index.8033c0b5.js | 98cfbebc8d74086cb0b697dd36678b95066e42d9327a51135c276e36c6da85f9 |
| index.2fc714af.js | 95ae5e6556ccc14bcd7594094f982c1ac6e6039efc2d438fd912032b7e5b989a |
| index.module.1256c523.js | 64fe63316c7a98d00d5e02527956aab83a18133d07771b156a0fcb8e9e0a9e14 |
| device.2347e389.js | ae228805a245ea239f4e8029b12ae535b4a2c4f7079816cedc056db07cfdd2e7 |

Both source registries now contain GOODWE_SEMSPLUS_SETTINGS_CLIENT_20261016.
Bounded recursive parsing, explicit identity and group limits have fixtures;
live catalogue verification is recorded separately in settings evidence.
Do not mark missing configuration or cached equality as commissioned.
