"""Bounded transport diagnostics, separate from vendor messages and payloads.

The stable exception string remains the existing machine code. No response body,
headers, URL, account/device identity, or free-form vendor message is retained.
Unknown business codes do not establish an expired session or missing privilege.
"""

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .domain import VendorError

_MISSING = object()
_CODE = re.compile(r"(?:-?[0-9]{1,9}|[A-Z]{1,8}[0-9]{1,12})")


class VendorRequestDiagnostic(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    operation: Literal["VENDOR_REQUEST", "AUTHENTICATION", "CONTROL_HISTORY"] = "VENDOR_REQUEST"
    stage: Literal["TRANSPORT", "HTTP_RESPONSE", "BUSINESS_RESPONSE"]
    http_status: int | None = Field(default=None, ge=100, le=599)
    vendor_code: str | None = None
    code_state: Literal["ABSENT", "NULL", "PRESENT", "UNRECOGNIZED"] = "ABSENT"

    @field_validator("vendor_code", mode="before")
    @classmethod
    def bounded_business_code(cls, value):
        # Only bounded numeric/alpha-numeric machine codes are displayable;
        # their syntax alone never establishes the code's meaning.
        # Never stringify containers, booleans, arbitrary text or long numbers.
        if type(value) is int and -999_999_999 <= value <= 999_999_999:
            return str(value)
        if isinstance(value, str) and _CODE.fullmatch(value):
            return value
        return None


class VendorRequestError(VendorError):
    def __init__(self, code, *, stage, http_status=None, vendor_code=_MISSING,
                 operation="VENDOR_REQUEST", code_state=None):
        # Constructor inputs are fixed internal codes, not native messages.
        if not isinstance(code, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,95}", code):
            code = "vendor_request_failed"
        super().__init__(code)
        diagnostic = VendorRequestDiagnostic(
            operation=operation, stage=stage, http_status=http_status,
            vendor_code=None if vendor_code is _MISSING else vendor_code,
        )
        state = code_state or ("ABSENT" if vendor_code is _MISSING else
            "NULL" if vendor_code is None else
            "PRESENT" if diagnostic.vendor_code is not None else "UNRECOGNIZED")
        self.diagnostic = VendorRequestDiagnostic(**{**diagnostic.model_dump(), "code_state": state})

    def contextualized(self, **fields):
        return VendorRequestError(str(self), **{**self.diagnostic.model_dump(), **fields})
