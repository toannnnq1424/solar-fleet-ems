"""Explicit global-admin archive budget changes, never deletion or device control."""
from dataclasses import replace

from pydantic import BaseModel, ConfigDict, Field

from .data_policy import policy_status
from .domain import SafetyError
from .observation_history import check_disk_headroom

MIB = 1024 * 1024
CHOICES = (256 * MIB, 512 * MIB, 768 * MIB)


class CapacityChange(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    limit_bytes: int
    expected_revision: int = Field(ge=0)
    confirmed: bool


def load_capacity(store):
    saved = store.get('archive_policy', 'global')
    if saved is None:
        return
    if (type(saved.get('bytes')) is not int or saved['bytes'] not in CHOICES
            or type(saved.get('revision')) is not int or saved['revision'] < 1
            or saved['bytes'] >= store.archive_limits.database_bytes):
        raise SafetyError('archive_policy_invalid')
    store.archive_limits = replace(store.archive_limits, bytes=saved['bytes'])


def capacity_status(store):
    with store.lock:
        usage = dict(store.db.execute('SELECT * FROM observation_budget WHERE id=1').fetchone())
        policy = store.get('archive_policy', 'global') or {}
        limits = store.archive_limits
        return {'limit_bytes': limits.bytes, 'used_bytes': usage['bytes'],
                'revision': policy.get('revision', 0),
                'choices': [value for value in CHOICES if value < limits.database_bytes],
                'receipt_limit': limits.receipts, 'observation_limit': limits.observations,
                'database_limit_bytes': limits.database_bytes,
                'minimum_free_disk_bytes': limits.free_disk_bytes,
                'automatic_purge': False, 'data_policy': policy_status(store)}


def change_capacity(store, request, actor):
    # Hold the same lock as ingestion until memory and persisted policy agree.
    with store.lock:
        if store.db.in_transaction:
            raise SafetyError('archive_policy_nested_transaction')
        with store.transaction():
            current = capacity_status(store)
            if not request.confirmed:
                raise SafetyError('archive_capacity_confirmation_required')
            if current['revision'] != request.expected_revision:
                raise SafetyError('archive_capacity_changed')
            if request.limit_bytes not in current['choices']:
                raise SafetyError('archive_capacity_invalid')
            if request.limit_bytes < current['used_bytes']:
                raise SafetyError('archive_capacity_below_usage')
            if request.limit_bytes == current['limit_bytes']:
                return current
            # No bypass of physical DB/WAL/free-space guards. This check is not
            # a reservation: ingest continues checking disk on every receipt.
            check_disk_headroom(store, max(0, request.limit_bytes - current['limit_bytes']))
            policy = {'bytes': request.limit_bytes, 'revision': current['revision'] + 1}
            store.put('archive_policy', 'global', policy)
            store.audit('archive_capacity_changed', {'actor': actor,
                        'previous_bytes': current['limit_bytes'], 'limit_bytes': request.limit_bytes,
                        'revision': policy['revision'], 'purged': False})
        store.archive_limits = replace(store.archive_limits, bytes=request.limit_bytes)
        return capacity_status(store)
