"""Shared read transport. Only explicit endpoints in each adapter can reach the network."""

from __future__ import annotations

import hashlib
import json
import time

import httpx

from ..budgets import Budgets
from ..dispatch_attempt import mark_dispatch_started
from ..domain import VendorError
from ..transport_guard import check_transport_guard
from ..vendor_errors import VendorRequestError


class ReadCloud:
    version = "0.2.0"
    per_poll = 10

    def __init__(self, integration, credentials, *, client=None, budgets=None, http2=False):
        self.integration, self.credentials = integration, credentials
        self.client = client or httpx.AsyncClient(
            timeout=20, follow_redirects=False, trust_env=False, http2=http2
        )
        self.budgets = budgets or Budgets()
        # Credentials never enter logs; duplicate accounts share a conservative budget.
        identity = {
            k: v
            for k, v in credentials.items()
            if k in {"key_id", "identity_value", "org_id", "account", "user_name", "user_account", "token"}
        }
        self.account_key = hashlib.sha256(
            json.dumps([self.host, identity], sort_keys=True).encode()
        ).hexdigest()
        self.cooldown_until = 0.0

    async def close(self):
        await self.client.aclose()

    def validate_response(self, payload):
        if payload.get("success") is not True:
            raise VendorError("vendor_request_rejected")

    def invalidate_auth(self):
        for name in ("access_token", "xsrf_token"):
            if hasattr(self, name):
                setattr(self, name, None)
        if hasattr(self, "expires_at"):
            self.expires_at = 0

    async def http(self, path, body=None, *, headers=None, params=None, serial=None, method="POST",
                   _control_dispatch=False, serials=(), accept_array=False):
        check_transport_guard()
        if time.monotonic() < self.cooldown_until:
            raise VendorError("vendor_backoff_active")
        await self.budgets.acquire(self.account_key, [serial] if serial else list(serials))
        check_transport_guard()
        try:
            if _control_dispatch:
                mark_dispatch_started()
            response = await self.client.request(
                method, self.host + path, content=body, headers=headers, params=params
            )
        except httpx.HTTPError:
            raise VendorRequestError("vendor_network_outcome_unknown", stage="TRANSPORT") from None
        check_transport_guard()
        if response.status_code == 429:
            try:
                delay = min(3600, max(60, int(response.headers.get("Retry-After", "60"))))
            except ValueError:
                delay = 60
            self.cooldown_until = time.monotonic() + delay
            raise VendorRequestError("vendor_rate_limited", stage="HTTP_RESPONSE", http_status=429)
        if response.status_code in (401, 403):
            self.invalidate_auth()
            raise VendorRequestError("vendor_auth_or_permission_denied", stage="HTTP_RESPONSE",
                                     http_status=response.status_code)
        if response.status_code != 200:
            raise VendorRequestError("vendor_http_error", stage="HTTP_RESPONSE",
                                     http_status=response.status_code)
        if len(response.content) > 10_000_000:
            raise VendorRequestError("vendor_response_too_large", stage="HTTP_RESPONSE", http_status=200)
        try:
            payload = response.json()
        except ValueError:
            raise VendorRequestError("vendor_invalid_json", stage="HTTP_RESPONSE", http_status=200) from None
        if accept_array and isinstance(payload, list):
            payload = {"data": payload}
        if not isinstance(payload, dict):
            raise VendorRequestError("vendor_request_rejected", stage="HTTP_RESPONSE", http_status=200)
        try:
            self.validate_response(payload)
        except VendorRequestError as exc:
            raise exc.contextualized(http_status=response.status_code) from None
        self.response_headers = response.headers
        return payload

    async def configuration(self, device):
        raise VendorError("configuration_contract_not_commissioned")

    async def history(self, *args):
        raise VendorError("vendor_history_contract_not_implemented")

    async def alerts(self, *args):
        raise VendorError("vendor_alarm_contract_not_implemented")

    async def send(self, *args):
        raise VendorError("read_only_adapter")

    async def order(self, *args):
        raise VendorError("read_only_adapter")


def records(value):
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise VendorError("vendor_invalid_list")
    return value


def compact(body):
    return json.dumps(body, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
