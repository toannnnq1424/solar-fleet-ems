# ARC-18 — approved archive capacity recovery

## Scope and authority

User explicitly approved increasing only the historical byte budget from 256 to
512 MiB. No purge, history rewrite, physical device command, credential change,
external AI transfer or broader quota relaxation was authorized or performed.
The implementation is vendor-neutral shared storage/API/UI, not a GoodWe branch.

## Diagnosis and implementation

- Read-only inspection found 268,435,036 / 268,435,456 accounted bytes, 5,403
  receipts and 160,232 observations. Payload compression was already working;
  indexes/row accounting and payloads consumed the finite budget. This was genuine
  capacity exhaustion, not a reason to discard data or reset accounting.
- `archive_capacity.py` persists the global byte policy and revision. Updates use
  the ingestion lock, an atomic policy/audit transaction, explicit confirmation
  and expected revision. In-memory limits change only after commit. Row/receipt,
  physical database/WAL and free-disk guards remain unchanged.
- `/api/archive/capacity` requires a current global-admin session; POST keeps the
  existing CSRF guard and rejects extra/coerced fields. A stale revision cannot
  silently overwrite another administrator's decision. Disk/audit failure does
  not leave a half-applied policy.
- The existing History & analytics owner gains a shared confirmation form, not
  a new sidebar. It does not retry a failed mutation automatically. The same
  page now uses `equipmentCatalog` for clear name + serial and stable type/order,
  preserving exact query IDs. Unknown inventory entries do not display raw IDs.

## Verification

Final consolidated scoped runs (overlapping earlier runs are not added):

```text
python -m pytest tests/test_archive_capacity.py tests/test_archive_compression.py
  tests/test_observation_archive.py tests/test_monitoring_archive_pressure.py
  tests/test_station_archive_history.py tests/test_security_revision_fences.py
  tests/test_security_app.py -q
95 passed, 2 existing dependency deprecation warnings, 8.01 s

python -m pytest ui_tests/test_archive_capacity.py ui_tests/test_system_workspace.py
  ui_tests/test_equipment_labels.py -q
15 passed, 22.67 s
```

Ruff, syntax checks for all 77 frontend JS files, `python -m build`, inventory
measurement and `git diff --check` passed. UI fixtures cover VI/EN, light/dark,
390/1440px, confirmation/reset/pending/failure behavior and exact selected device
IDs. The first added naming test retained the pre-route fleet on hash navigation;
it was corrected to reload the isolated routed fixture, then the combined run
above passed. Synthetic screenshots stay in ignored `work/qa-archive-capacity/`.

## Live receipt

- The prior recorded controller was no longer listening. Started one controller
  on loopback 8765 with the existing data directory and
  `SOLAR_WRITES_ENABLED=false`; PID 38579 / exec session 16810 at handoff.
- Existing authorized admin session was valid. Opened History & analytics,
  selected **512 MiB**, checked confirmation, saved once. UI confirmed 512 MiB;
  persisted policy is 536,870,912 bytes, revision 1. No direct DB policy edit.
- At the first recovery check: 5,410 receipts / 160,452 observations /
  268,832,348 accounted bytes. The prior gap is retained with `active=false`;
  UI states recording resumed but earlier gaps are not fully recovered. The
  manual refresh was coalesced with the collector, not repeatedly retried.
- Read-only, transaction-consistent SHA-256 fingerprints over every pre-existing
  row (rowid cutoffs) matched before/after: **160,232 observations, 5,403 receipts,
  3,191 stored payloads unchanged**. No raw payloads or identity copies were saved
  in this evidence. A later `verify_observation_archive.py` run passed SQLite
  integrity/foreign-key checks and decoded/hash-checked all 3,199 then-current
  payloads (3,195 compressed).
- Live selector after reload: two named inverters, two battery banks, logger,
  meter in the shared order; both display labels and exact serials are visible.
  No device renaming, identity mutation or physical setting change occurred.

## Remaining acceptance

This closes this approved capacity-recovery slice only. It does not backfill
the missed historical interval, prove vendor measurement timestamps, complete a
long-running capacity soak, or commission GoodWe control. The generic analytics
channel column still exposes technical channel IDs; a separately verified
presentation mapping is needed before replacing them with semantic labels.
The next priority remains exact source-clock/full settings/fresh readback and
the open GoodWe acceptance matrix, without replaying this quota mutation.
