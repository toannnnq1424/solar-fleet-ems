"""Vendor-reported identity metadata, separate from commissioned DeviceIdentity."""

import re
import unicodedata
from datetime import datetime
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .domain import utcnow
from .security import redact_text, secret_key


def identity_text(value):
    # Bounded model/version syntax, not a general vendor-text display channel.
    # Unknown/translated/dictionary payloads remain unknown, never inferred.
    return (isinstance(value, str) and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._()/+\-]{0,79}", value))
            and any(c.isdigit() for c in value) and not secret_key(value) and redact_text(value) == value)


def reported_name_text(value):
    # Human aliases may have no digits and may use Unicode. Keep them bounded
    # and reject free-form payloads, contact/link text and credential syntax.
    return (isinstance(value, str) and 1 <= len(value) <= 80 and value == value.strip()
            and any(c.isalnum() for c in value)
            and all(unicodedata.category(c)[0] in "LMN" or c in " ._()/+-" for c in value)
            and not re.search(r"(?:www\.|[\w-]+\.[^\W\d_]{2,63})", value, re.IGNORECASE)
            and not secret_key(value) and redact_text(value) == value)


class FirmwareObservation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    number: int = Field(ge=1, le=32)
    version: str | None = None

    @field_validator("version")
    @classmethod
    def bounded_version(cls, value):
        if value is not None and not identity_text(value):
            raise ValueError("invalid_reported_version")
        return value


class DeviceInformation(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    serial: str
    source: Literal["VENDOR_REPORTED"] = "VENDOR_REPORTED"
    received_at: datetime = Field(default_factory=utcnow)
    source_timestamp: None = None
    control_eligible: Literal[False] = False
    reported_model: str | None = None
    reported_name: str | None = None
    reported_device_version: str | None = Field(default=None, description=(
        "Vendor's native display version only; not commissioned DeviceIdentity firmware or control evidence."))
    information_read: bool = False
    firmware_read: bool = False
    firmware: list[FirmwareObservation] = Field(default_factory=list, max_length=32)
    information_reason: Literal["request_rejected", "rate_limited", "backoff"] | None = None
    firmware_reason: Literal["request_rejected", "rate_limited", "backoff", "not_attempted"] | None = None

    @field_validator("reported_model")
    @classmethod
    def bounded_model(cls, value):
        if value is not None and not identity_text(value):
            raise ValueError("invalid_reported_model")
        return value

    @field_validator("reported_name")
    @classmethod
    def bounded_name(cls, value):
        if value is not None and not reported_name_text(value):
            raise ValueError("invalid_reported_name")
        return value

    @field_validator("reported_device_version")
    @classmethod
    def bounded_device_version(cls, value):
        if value is not None and not identity_text(value):
            raise ValueError("invalid_reported_device_version")
        return value

    @model_validator(mode="after")
    def consistent_information(self):
        for read, reason in [(self.information_read, self.information_reason), (self.firmware_read, self.firmware_reason)]:
            if read == (reason is not None):
                raise ValueError("inconsistent_information_outcome")
        if (not self.information_read and any(value is not None for value in
                (self.reported_model, self.reported_name, self.reported_device_version))
                or not self.firmware_read and self.firmware):
            raise ValueError("unread_information_has_values")
        if len({row.number for row in self.firmware}) != len(self.firmware):
            raise ValueError("duplicate_firmware_component")
        return self


class DeviceInformationReader(Protocol):
    async def device_information(self, serial: str) -> DeviceInformation: ...
