"""Guarded, process-local configuration acquisition, separate from device time.

An adapter must opt into a reviewed uncached-device contract and validate actual
request/response correlation before recording each field. This module does not
make HTTP success, library return values, cached settings or a local nonce into
such a contract. No production GoodWe producer is enabled by these types.
"""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import re
import time
import weakref
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime

from .domain import Configuration, Device, SafetyError, utcnow

_EPOCH = object()
_ACTIVE = ContextVar("configuration_acquisition_scope", default=None)
_HASH = re.compile(r"[0-9a-f]{64}")


def digest(value):
    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(body.encode()).hexdigest()


def configuration_binding_digest(device: Device):
    return digest(device.model_dump(mode="json", exclude={"last_seen", "online", "name"}))


@dataclass(frozen=True)
class AcquisitionPolicy:
    """Internal reviewed adapter policy, never inferred from a vendor response.

    Addresses identify the exact native fields covered by this contract. Its
    binding includes device/profile/firmware/account/region/routing metadata.
    This read contract does not grant a command capability or hardware approval.
    """

    device_id: str
    binding_digest: str
    contract_id: str
    field_addresses: tuple[tuple[str, str], ...]
    semantics: str = "UNCACHED_DEVICE_TRANSACTION_V1"


@dataclass(frozen=True)
class FieldAcquisition:
    field: str
    address: str
    request_digest: str
    response_digest: str
    correlation: str
    started_ns: int
    completed_ns: int


@dataclass(frozen=True)
class ReadbackBound:
    at: datetime
    monotonic_ns: int
    epoch: object


def readback_bound():
    return ReadbackBound(utcnow(), time.monotonic_ns(), _EPOCH)


@dataclass(frozen=True)
class ConfigurationStamp:
    # `observed_at` is device time ONLY for DEVICE_CLOCK. For acquisitions it is
    # the controller's guarded completion time; monotonic generation orders it.
    observed_at: datetime
    generation: float
    clock_key: object
    kind: str
    contract_id: str | None = None


def observation_audit(stamp: ConfigurationStamp):
    """Small audit reference; never persist/restore transaction admission."""
    return {"kind": stamp.kind, "observed_at": stamp.observed_at.isoformat(),
            **({"contract_id": stamp.contract_id} if stamp.contract_id else {})}


@dataclass
class _ReadScope:
    policy: AcquisitionPolicy
    device_id: str
    binding: str
    task: object
    started_at: datetime
    started_ns: int
    epoch: object = _EPOCH
    completed_at: datetime | None = None
    completed_ns: int | None = None
    closed: bool = False


@dataclass(frozen=True)
class _Acquisition:
    scope: _ReadScope
    owner: object
    values_digest: str
    fields: tuple[FieldAcquisition, ...]

    def __deepcopy__(self, memo):
        # A copied Configuration must not inherit admission. Retain the original
        # weak owner, rather than copying the task/scope or minting new proof.
        return self


def _invalid():
    raise SafetyError("configuration_acquisition_unverified")


def _policy(adapter, device):
    factory = getattr(adapter, "configuration_acquisition_policy", None)
    if factory is None:
        return None
    if (not callable(factory) or inspect.iscoroutinefunction(factory)
            or inspect.iscoroutinefunction(getattr(factory, '__call__', None))):
        _invalid()
    try:
        policy = factory(device)
    except (TypeError, ValueError, AttributeError, OverflowError):
        _invalid()
    if not isinstance(policy, AcquisitionPolicy):
        _invalid()
    try:
        fields = policy.field_addresses
        if (policy.device_id != device.id or policy.binding_digest != configuration_binding_digest(device)
                or policy.semantics != "UNCACHED_DEVICE_TRANSACTION_V1"
                or not isinstance(policy.contract_id, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}", policy.contract_id)
                or type(fields) is not tuple or not 1 <= len(fields) <= 128
                or any(type(row) is not tuple or len(row) != 2
                       or any(not isinstance(v, str) or not 1 <= len(v) <= 256 for v in row)
                       for row in fields)
                or len(dict(fields)) != len(fields)):
            _invalid()
    except (TypeError, ValueError, AttributeError, OverflowError):
        _invalid()
    return policy


@contextmanager
def acquisition_scope(adapter, device, dynamic_read):
    policy = _policy(adapter, device)
    if policy is not None and dynamic_read is not True:
        _invalid()
    scope = (_ReadScope(policy, device.id, configuration_binding_digest(device),
                        asyncio.current_task(), utcnow(), time.monotonic_ns()) if policy else None)
    token = _ACTIVE.set(scope)
    try:
        yield scope
    finally:
        if scope:
            scope.closed = True
            scope.task = None
        _ACTIVE.reset(token)


def record_configuration_acquisition(config, fields):
    """Called only by a reviewed native parser after its real reply validation.

    Field timing and digests describe actual transactions. A setter echo cannot
    be used here. The enclosing guarded read, not this caller, seals completion.
    """
    scope = _ACTIVE.get()
    if (scope is None or scope.closed or scope.task is not asyncio.current_task()
            or not isinstance(config, Configuration) or config._acquisition is not None
            or config.device_timestamp is not None or config.freshness_verified):
        _invalid()
    try:
        fields = tuple(fields)
        addresses = dict(scope.policy.field_addresses)
        now = time.monotonic_ns()
        if (len(fields) != len(config.values) or not fields or set(config.values) != set(addresses)
                or {f.field for f in fields} != set(config.values)
                or any(not isinstance(f, FieldAcquisition) or addresses.get(f.field) != f.address
                       or type(f.started_ns) is not int or type(f.completed_ns) is not int
                       or not scope.started_ns <= f.started_ns <= f.completed_ns <= now
                       or not isinstance(f.correlation, str) or not 1 <= len(f.correlation) <= 256
                       or not isinstance(f.request_digest, str) or not _HASH.fullmatch(f.request_digest)
                       or not isinstance(f.response_digest, str) or not _HASH.fullmatch(f.response_digest)
                       for f in fields)):
            _invalid()
        config._acquisition = _Acquisition(scope, weakref.ref(config), digest(config.values), fields)
    except (TypeError, ValueError, AttributeError, OverflowError):
        _invalid()
    return config


def finish_acquisition(scope, config, adapter, device):
    if scope is None:
        # An older read's evidence must not be returned through an unreviewed
        # reader, a cached mode or another adapter without an active acquisition.
        if isinstance(config, Configuration) and config._acquisition is not None:
            _invalid()
        return
    proof = getattr(config, "_acquisition", None)
    if (not isinstance(proof, _Acquisition) or proof.scope is not scope or proof.owner() is not config
            or _policy(adapter, device) != scope.policy
            or configuration_binding_digest(device) != scope.binding):
        _invalid()
    scope.completed_at, scope.completed_ns = utcnow(), time.monotonic_ns()


def verified_configuration(config, *, device_id=None, binding=None, after=None, now=None, max_age=60):
    """Return a typed observation stamp; never fabricate a device timestamp."""
    now = now or utcnow()
    bound = after.at if isinstance(after, ReadbackBound) else after
    proof = config._acquisition
    if proof is None:
        stamp = config.device_timestamp
        if not config.freshness_verified or stamp is None or stamp.tzinfo is None:
            raise SafetyError("device_readback_freshness_unverified")
        age = (now - stamp).total_seconds()
        if age >= max_age or age < -5 or (bound is not None and stamp < bound):
            raise SafetyError("device_readback_stale")
        return ConfigurationStamp(stamp, stamp.timestamp(), "DEVICE_CLOCK", "DEVICE_CLOCK")
    try:
        if not isinstance(proof, _Acquisition):
            _invalid()
        scope = proof.scope
        if (scope.epoch is not _EPOCH or not scope.closed or scope.completed_ns is None
                or scope.completed_at is None or proof.owner() is not config
                or device_id != scope.device_id or binding != scope.binding
                or config.device_timestamp is not None or config.freshness_verified
                or digest(config.values) != proof.values_digest):
            _invalid()
        current = time.monotonic_ns()
        if not 0 <= current - scope.started_ns < max_age * 1_000_000_000:
            raise SafetyError("device_readback_stale")
        if (scope.completed_ns > current or scope.completed_at < scope.started_at
                or (now - scope.completed_at).total_seconds() < -5):
            _invalid()
        if isinstance(after, ReadbackBound):
            if after.epoch is not _EPOCH:
                _invalid()
            if any(f.started_ns < after.monotonic_ns for f in proof.fields):
                raise SafetyError("device_readback_stale")
        if bound is not None and scope.started_at < bound:
            raise SafetyError("device_readback_stale")
        return ConfigurationStamp(scope.completed_at, scope.completed_ns / 1_000_000_000,
                                  _EPOCH, "ACQUIRED_TRANSACTION", scope.policy.contract_id)
    except (TypeError, ValueError, AttributeError, OverflowError):
        _invalid()
