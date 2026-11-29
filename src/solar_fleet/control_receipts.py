"""Correlated protocol receipts, distinct from unconfirmed cloud order IDs.

Only a reviewed adapter may produce these after validating a device reply.
HTTP success, write echoes used as readback, and UI input are not producers.
An independent fresh configuration read remains mandatory in the engine.
"""

import asyncio
import hashlib
import json
import re
import weakref
from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .configuration_acquisition import ReadbackBound, readback_bound
from .domain import Ack, CommandPlan, OrderResult, SafetyError, VendorCall


def call_digest(call: VendorCall) -> str:
    frozen = VendorCall.model_validate(call.model_dump(mode="json"))
    data = json.dumps(frozen.model_dump(mode="json"), sort_keys=True,
                      separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


class SynchronousReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["PROTOCOL_CONFIRMED"] = "PROTOCOL_CONFIRMED"
    request_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    confirmed_at: datetime
    online: bool

    @field_validator("confirmed_at")
    @classmethod
    def aware_clock(cls, stamp):
        if stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError("protocol_confirmation_clock_invalid")
        return stamp


def validate_receipt(receipt, call, started_at, now):
    try:
        owned = SynchronousReceipt.model_validate(receipt.model_dump())
        if (owned.request_digest != call_digest(call) or not owned.online
                or not started_at <= owned.confirmed_at <= now):
            raise ValueError
        return owned
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("protocol_receipt_invalid_outcome_unknown") from None


def validate_cloud_ack(value):
    """Own the returned order reference before awaits can mutate its source.

    This is reply validation, not a result producer or commissioning grant.
    The adapter remains responsible for binding the reference to its dispatch.
    """
    try:
        if not isinstance(value, Ack):
            raise ValueError
        # Invalid model_copy/model_construct values can contain native data.
        # Pydantic serializer warnings include those values; validate silently
        # and expose only the static failure below.
        owned = Ack.model_validate(value.model_dump(warnings=False), strict=True)
        reference = owned.order_id
        if (not 1 <= len(reference) <= 256 or reference != reference.strip()
                or not all(character.isprintable() for character in reference)):
            raise ValueError
        return owned
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("vendor_ack_invalid_outcome_unknown") from None


def validate_cloud_result(value):
    """Reject malformed/duck replies instead of treating them as success/pending."""
    try:
        if not isinstance(value, OrderResult):
            raise ValueError
        owned = OrderResult.model_validate(value.model_dump(warnings=False), strict=True)
        if (not 1 <= len(owned.vendor_status) <= 200
                or not all(character.isprintable() for character in owned.vendor_status)):
            raise ValueError
        return owned
    except (ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("vendor_order_result_invalid_outcome_unknown") from None


@dataclass(frozen=True, kw_only=True)
class CloudOrderReceipt:
    """One native terminal success, produced in the engine's guarded poll task.

    Use record_cloud_order_confirmation only after the reviewed parser checks
    the actual native order/request/device/account correlation and terminal
    semantics. This contains controller observation time, never device time or
    an inferred online flag. Construction/copying/JSON cannot create admission.
    """

    contract_id: str
    order_id: str
    request_digest: str
    binding_digest: str
    bound: ReadbackBound
    kind: Literal["CLOUD_ORDER_CONFIRMED"] = field(default="CLOUD_ORDER_CONFIRMED", init=False)
    state: Literal["SUCCEEDED"] = field(default="SUCCEEDED", init=False)
    _proof: object = field(default=None, repr=False, compare=False)


@dataclass
class _CloudProof:
    owner: object
    task: object
    signature: tuple
    consumed: bool = False

    def __deepcopy__(self, memo):
        return self  # Copies retain the original weak owner, not new admission.


def _cloud_signature(receipt):
    return (receipt.kind, receipt.state, receipt.contract_id, receipt.order_id,
            receipt.request_digest, receipt.binding_digest, receipt.bound)


def record_cloud_order_confirmation(*, contract_id, order_id, request_digest, binding_digest):
    """Reviewed native parser's opt-in terminal producer; no vendor semantics here.

    Supply the native-correlated dispatch context, not values copied blindly
    from the engine. The engine separately requires the reviewed contract and
    validates this receipt against its exact dispatch and guarded poll window.
    """
    try:
        if (type(contract_id) is not str or re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,127}", contract_id) is None
                or type(order_id) is not str or not 1 <= len(order_id) <= 256
                or order_id != order_id.strip() or not all(c.isprintable() for c in order_id)
                or any(type(v) is not str or re.fullmatch(r"[0-9a-f]{64}", v) is None
                       for v in (request_digest, binding_digest))):
            raise ValueError
        task = asyncio.current_task()
        if task is None:
            raise ValueError
        receipt = CloudOrderReceipt(contract_id=contract_id, order_id=order_id,
            request_digest=request_digest, binding_digest=binding_digest, bound=readback_bound())
        object.__setattr__(receipt, "_proof", _CloudProof(weakref.ref(receipt), weakref.ref(task),
                                                       _cloud_signature(receipt)))
        return receipt
    except (ValueError, TypeError, RuntimeError):
        raise SafetyError("cloud_order_confirmation_context_invalid") from None


def validate_cloud_confirmation(value, *, call, binding_digest, contract_id, order_id,
                                dispatch_started, poll_started, completed):
    """Consume a same-object/task proof exactly once, inside this dispatch/poll.

    Both clocks are controller clocks. Regressions, a different process epoch,
    pre-poll receipts and receipt copies fail closed. No persisted row is read.
    """
    try:
        if type(value) is not CloudOrderReceipt:
            raise ValueError
        proof = value._proof
        if (type(proof) is not _CloudProof or proof.owner() is not value or proof.consumed
                or proof.task() is not asyncio.current_task() or proof.signature != _cloud_signature(value)
                or value.kind != "CLOUD_ORDER_CONFIRMED" or value.state != "SUCCEEDED"
                or value.contract_id != contract_id or value.order_id != order_id
                or value.request_digest != call_digest(call) or value.binding_digest != binding_digest):
            raise ValueError
        bounds = (dispatch_started, poll_started, value.bound, completed)
        if (any(type(b) is not ReadbackBound or b.epoch is not completed.epoch
                or type(b.monotonic_ns) is not int or b.monotonic_ns < 0 for b in bounds)
                or any(a.monotonic_ns > b.monotonic_ns or a.at > b.at for a, b in zip(bounds, bounds[1:]))):
            raise ValueError
        proof.consumed = True
        proof.task = None
        return value
    except (ValueError, TypeError, AttributeError, RuntimeError, OverflowError):
        raise SafetyError("cloud_order_receipt_invalid_outcome_unknown") from None


def remember_receipt(store, plan: CommandPlan, index: int, receipt: SynchronousReceipt):
    """Durable command audit metadata only; never an authorization or retry token."""
    with store.transaction():
        row = store.get("command_protocol_receipts", plan.id)
        if row is None:
            row = {"site_id": plan.site_id, "plan_digest": plan.digest,
                   "binding_digest": plan.binding_digest, "receipts": []}
        else:
            recorded_receipts(store, plan)
        if (row.get("plan_digest") != plan.digest or row.get("binding_digest") != plan.binding_digest
                or any(r.get("index") == index for r in row.get("receipts", []))):
            raise SafetyError("protocol_receipt_context_changed")
        row["receipts"].append({"index": index, **receipt.model_dump(mode="json")})
        store.put("command_protocol_receipts", plan.id, row)


def recorded_receipts(store, plan: CommandPlan):
    row = store.get("command_protocol_receipts", plan.id)
    if row is None:
        return []
    try:
        if (set(row) != {"site_id", "plan_digest", "binding_digest", "receipts"}
                or row["site_id"] != plan.site_id or row["plan_digest"] != plan.digest
                or row["binding_digest"] != plan.binding_digest
                or not isinstance(row["receipts"], list) or not 1 <= len(row["receipts"]) <= len(plan.calls)):
            raise ValueError
        result, seen = [], set()
        for item in row["receipts"]:
            index = item.get("index")
            if type(index) is not int or not 0 <= index < len(plan.calls) or index in seen:
                raise ValueError
            seen.add(index)
            value = {key: v for key, v in item.items() if key != "index"}
            value["confirmed_at"] = datetime.fromisoformat(value["confirmed_at"])
            receipt = SynchronousReceipt.model_validate(value)
            if (not receipt.online or receipt.request_digest != call_digest(plan.calls[index])
                    or receipt.confirmed_at < plan.created_at):
                raise ValueError
            result.append(receipt)
        return result
    except (KeyError, ValueError, TypeError, AttributeError, OverflowError):
        raise SafetyError("protocol_receipt_context_changed") from None


def delivery_summary(store, plan: CommandPlan | None):
    """Counts for the existing journal; no native payload, ID or digest projection."""
    if plan is None or store.get("command_protocol_receipts", plan.id) is None:
        return None
    try:
        count = len(recorded_receipts(store, plan))
    except SafetyError:
        count = 0
    return {"protocol_confirmations": count, "steps": len(plan.calls)}


def plan_delivery_summary(store, plan_id: str | None):
    """Optional journal decoration must not break display of legacy plans.

    Never coerce an old/invalid plan into control evidence. The control and
    reconciliation paths still require a fully validated CommandPlan.
    """
    if not plan_id or store.get("command_protocol_receipts", plan_id) is None:
        return None
    try:
        plan = store.plan(plan_id)
    except (ValueError, TypeError):
        return None
    return delivery_summary(store, plan)
