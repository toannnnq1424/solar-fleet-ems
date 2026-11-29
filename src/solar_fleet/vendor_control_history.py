"""Bounded vendor log observations, never command results or fresh configuration.

``issued_at`` is vendor issue-time text with unverified timezone/clock semantics.
Only SolarOne's local receipt has a datetime. Vendor diagnostic identifiers
remain row-local observations and never identify a SolarOne command/order.
"""

from datetime import datetime
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_serializer, model_validator

from .domain import utcnow
from .security import redact_text, secret_key

PAGE_SIZE = 15
MAX_PAGE = 100
MAX_ITEMS = 16
MAX_LABEL = 200
MAX_VALUE = 500
MAX_STATUS = 200
MAX_ISSUED_AT = 128


class HistoryModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, revalidate_instances="always")


class VendorControlHistoryQuery(HistoryModel):
    page: int = Field(ge=1, le=MAX_PAGE)


class VendorControlHistoryItem(HistoryModel):
    label: str = Field(min_length=1, max_length=MAX_LABEL)
    value: str | None = Field(default=None, max_length=MAX_VALUE)

    @field_validator("label", "value")
    @classmethod
    def redact_display_text(cls, value, info):
        value = redact_text(value) if value is not None else None
        maximum = MAX_LABEL if info.field_name == "label" else MAX_VALUE
        if value is not None and len(value) > maximum:
            raise ValueError("control_history_text_too_long")
        return value

    @model_validator(mode="after")
    def redact_secret_value(self):
        if secret_key(self.label) and self.value is not None:
            self.value = "[REDACTED]"
        return self


class VendorCallbackEvidence(HistoryModel):
    """Row-local vendor observations, never a dispatch receipt or device readback.

    Missing/malformed callbacks are unknown, not evidence of their absence.
    ``reported_success`` describes the vendor's historical report only; even
    matched identifiers do not establish terminal application or a local order.
    """

    callback_observed: Literal[True] | None = None
    scope_correlation: Literal["matched", "conflict", "unavailable"] = "unavailable"
    response_correlation: Literal["matched", "conflict", "unavailable"] = "unavailable"
    callback_correlation: Literal["matched", "conflict", "unavailable"] = "unavailable"
    vendor_result: Literal["reported_success", "unknown"] = "unknown"

    @field_validator("callback_observed", mode="before")
    @classmethod
    def strict_observation(cls, value):
        if value is not None and value is not True:
            raise ValueError("invalid_vendor_callback_observation")
        return value

    @model_validator(mode="after")
    def consistent_report(self):
        if self.vendor_result == "reported_success" and (
            self.callback_observed is not True or self.scope_correlation != "matched"
            or self.callback_correlation != "matched" or self.response_correlation == "conflict"
        ):
            raise ValueError("inconsistent_vendor_callback_evidence")
        return self


class VendorControlHistoryEntry(HistoryModel):
    issued_at: str | None = Field(default=None, max_length=MAX_ISSUED_AT)
    channel: Literal["WEB", "APP"] | None = None
    vendor_status: str | None = Field(default=None, max_length=MAX_STATUS)
    items: list[VendorControlHistoryItem] = Field(default_factory=list, max_length=MAX_ITEMS)
    callback_evidence: VendorCallbackEvidence | None = None

    @model_serializer(mode="wrap")
    def optional_callback_evidence(self, handler):
        # Preserve the original wire shape for readers with no callback evidence.
        result = handler(self)
        if self.callback_evidence is None:
            result.pop("callback_evidence", None)
        return result

    @field_validator("issued_at", "vendor_status")
    @classmethod
    def redact_display_text(cls, value, info):
        value = redact_text(value) if value is not None else None
        maximum = MAX_ISSUED_AT if info.field_name == "issued_at" else MAX_STATUS
        if value is not None and len(value) > maximum:
            raise ValueError("control_history_text_too_long")
        return value


class VendorControlHistory(HistoryModel):
    # Model-only scope identity, always excluded by the HTTP endpoint.
    serial: str = Field(min_length=1, max_length=200)
    available: Literal[True] = True
    source: Literal["VENDOR_CONTROL_HISTORY"] = "VENDOR_CONTROL_HISTORY"
    control_eligible: Literal[False] = False
    source_timestamp: None = None
    received_at: datetime = Field(default_factory=utcnow)
    page: int = Field(ge=1, le=MAX_PAGE)
    page_size: Annotated[int, Field(ge=PAGE_SIZE, le=PAGE_SIZE)] = PAGE_SIZE
    total: int = Field(ge=0, le=2**53 - 1)
    entries: list[VendorControlHistoryEntry] = Field(default_factory=list, max_length=PAGE_SIZE)

    @field_validator("available", "control_eligible", mode="before")
    @classmethod
    def strict_flags(cls, value, info):
        expected = info.field_name == "available"
        if value is not expected:
            raise ValueError("invalid_control_history_flag")
        return value

    @field_validator("received_at")
    @classmethod
    def receipt_timezone(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("control_history_receipt_timezone_required")
        return value

    @model_validator(mode="after")
    def bounded_page(self):
        if len(self.entries) > max(0, self.total - (self.page - 1) * PAGE_SIZE):
            raise ValueError("inconsistent_control_history_page")
        return self


class VendorControlHistoryReader(Protocol):
    """Optional display-only reader; implementations must never match orders."""

    async def vendor_control_history(self, serial: str, page: int) -> VendorControlHistory: ...
