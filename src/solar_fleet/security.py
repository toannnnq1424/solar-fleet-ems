from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
from datetime import timedelta
from pathlib import Path
from typing import Any
from urllib.parse import unquote_plus, urlsplit, urlunsplit

import keyring
from cryptography.fernet import Fernet, InvalidToken

from .domain import Capability, Principal, Role, SafetyError, utcnow

SECRET_KEYS = {
    "password",
    "passwd",
    "appsecret",
    "accesstoken",
    "refreshtoken",
    "authorization",
    "token",
    "secret",
    "systemcode",
    "companykey",
    "apikey",
    "privatekey",
    "signingkey",
    "clientsecret",
    "cookie",
    "sessionid",
    "credential",
}


def secret_key(value: Any) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", str(value).lower())
    return any(key in normalized for key in SECRET_KEYS)


_SECRET_NAME = (
    r"(?:password|passwd|(?:access|refresh)[_. -]*token|token|"
    r"(?:api|private|signing|company)[_. -]*key|(?:app|client)[_. -]*secret|"
    r"secret|system[_. -]*code|session[_. -]*id|credentials?)"
)
_ASSIGNMENT = re.compile(
    rf'''(?i)(?<![\w])(["']?{_SECRET_NAME}["']?\s*[:=]\s*)'''
    r'''(?!\[REDACTED\])(?:"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;&}\]]+)'''
)
_AUTH = re.compile(r"(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+")
_COOKIE = re.compile(r"(?im)^([ \t]*(?:set-cookie|cookie)\s*:\s*)[^\r\n]+")
_URL = re.compile(r'''https?://[^\s<>"']+''', re.IGNORECASE)
_PRIVATE_KEY = re.compile(
    r"-----BEGIN ([A-Z0-9 ]*PRIVATE KEY)-----.*?-----END \1-----", re.DOTALL
)


def redact_text(value: str) -> str:
    """Mask recognizable credential syntax, not arbitrary unlabelled secrets.

    Used only on display/audit/export copies, never vault or command inputs.
    Preserve non-secret URL bytes, identifiers, measurements and signed history.
    """
    def safe_url(match):
        try:
            url = urlsplit(match.group())
            query = []
            for part in url.query.split("&"):
                key, sep, _ = part.partition("=")
                decoded = unquote_plus(key)
                hidden = secret_key(decoded) or decoded.lower() in {"key", "sig", "signature"} or decoded.lower().endswith("-signature")
                query.append(key + "=[REDACTED]" if sep and hidden else part)
            authority = url.netloc
            if "@" in authority:
                authority = "REDACTED@" + authority.rsplit("@", 1)[1]
            return urlunsplit((url.scheme, authority, url.path, "&".join(query), url.fragment))
        except ValueError:
            return "[REDACTED URL]"

    # Some legacy SQLite fields contain JSON strings rather than objects.
    if value.lstrip().startswith(("{", "[")):
        try:
            parsed = json.loads(value)
            safe = redact(parsed)
            if safe != parsed:
                return json.dumps(safe, ensure_ascii=False)
            return value
        except (ValueError, RecursionError):
            pass
    value = _PRIVATE_KEY.sub("[REDACTED PRIVATE KEY]", value)
    value = _URL.sub(safe_url, value)
    value = _COOKIE.sub(lambda m: m[1] + "[REDACTED]", value)
    value = _AUTH.sub(lambda m: m[1] + " [REDACTED]", value)
    return _ASSIGNMENT.sub(lambda m: m[1] + "[REDACTED]", value)


def redact(value: Any) -> Any:
    if isinstance(value, dict):
        # Vendor native records may encode a secret as {key: 'apiKey', value: ...}.
        secret_record = any(secret_key(value.get(key, "")) for key in ("key", "name", "parameter", "field"))
        return {
            k: "[REDACTED]"
            if secret_key(k) or (secret_record and k in {"value", "val", "current_value", "default_value"})
            else redact(v)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        return redact_text(value)
    return value


def password_hash(password: str) -> str:
    if len(password) < 12 or len(password) > 256:
        raise ValueError("password must contain 12–256 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024)
    return base64.b64encode(salt + digest).decode()


def verify_password(password: str, stored: str) -> bool:
    if len(password) > 256:
        return False
    try:
        data = base64.b64decode(stored, validate=True)
        salt, expected = data[:16], data[16:]
        actual = hashlib.scrypt(password.encode(), salt=salt, n=2**15, r=8, p=1, maxmem=64 * 1024 * 1024)
        return hmac.compare_digest(expected, actual)
    except (ValueError, TypeError):
        return False


class Vault:
    def __init__(self, store, master_key: str | bytes):
        self.store = store
        self.fernet = Fernet(master_key)

    def put(self, id: str, value: dict):
        ciphertext = self.fernet.encrypt(json.dumps(value).encode())
        with self.store.transaction():
            self.store.db.execute(
                "INSERT INTO secrets VALUES(?,?) ON CONFLICT(id) DO UPDATE SET ciphertext=excluded.ciphertext",
                (id, ciphertext),
            )
            integration = self.store.get("integration", id)
            if integration is not None:
                # Opaque generation, never a digest of credentials. Even A→B→A
                # replacements invalidate captured contexts; rollback is atomic.
                integration["credential_revision"] = secrets.token_hex(16)
                self.store.put("integration", id, integration)

    def get(self, id: str) -> dict:
        row = self.store.db.execute("SELECT ciphertext FROM secrets WHERE id=?", (id,)).fetchone()
        if not row:
            raise SafetyError("credentials_missing")
        try:
            return json.loads(self.fernet.decrypt(row[0]))
        except (InvalidToken, ValueError):
            raise SafetyError("credentials_unavailable") from None


def master_key(data_dir: Path, *, create: bool = False) -> str:
    value = os.getenv("SOLAR_MASTER_KEY")
    if value:
        Fernet(value)
        return value
    identity = hashlib.sha256(str(data_dir.resolve()).encode()).hexdigest()
    try:
        value = keyring.get_password("solar-fleet-ems", identity)
        if value is None and create:
            value = Fernet.generate_key().decode()
            keyring.set_password("solar-fleet-ems", identity, value)
    except keyring.errors.KeyringError:
        raise SafetyError("OS keyring unavailable; supply SOLAR_MASTER_KEY externally") from None
    if value is None:
        raise SafetyError("run solar-fleet init first")
    return value


def create_user(
    store, id: str, password: str, role: Role, sites: list[str], permissions: list[str] | None = None
):
    if not id or len(id) > 100:
        raise ValueError("invalid user name")
    store.db.execute(
        "INSERT INTO users(id,password_hash,role,sites,permissions) VALUES(?,?,?,?,?)",
        (id, password_hash(password), role, json.dumps(sites), json.dumps(permissions or [])),
    )
    store.audit("security", {"event": "user_created", "operator": id, "role": role})


def reset_user_password(store, id: str, password: str):
    encoded = password_hash(password)
    with store.transaction() as db:
        changed = db.execute("UPDATE users SET password_hash=? WHERE id=? AND active=1", (encoded, id))
        if not changed.rowcount:
            raise SafetyError("password_reset_user_unavailable")
        revoked = db.execute("DELETE FROM sessions WHERE user_id=?", (id,)).rowcount
        store.audit("security", {"event": "local_password_reset", "user_id": id, "sessions_revoked": revoked})


def principal(store, id: str) -> Principal | None:
    from .site_sharing import compose_site_access

    # Capture base authority and local sharing in the same SQLite snapshot.
    with store.transaction():
        row = store.db.execute(
            "SELECT users.*, COALESCE(r.revision,0) AS authority_revision FROM users "
            "LEFT JOIN security_revisions r ON r.kind='user' AND r.id=users.id "
            "WHERE users.id=? AND active=1", (id,),
        ).fetchone()
        user = (
            Principal(
                id=row["id"],
                role=row["role"],
                site_ids=json.loads(row["sites"]),
                permissions=json.loads(row["permissions"]),
            )
            if row
            else None
        )
        if user is not None:
            user._authority_revision = row["authority_revision"]
            compose_site_access(store, user)
    return user


def new_session(store, id: str) -> tuple[str, str]:
    token = secrets.token_urlsafe(32)
    csrf = secrets.token_urlsafe(32)
    store.db.execute("DELETE FROM sessions WHERE expires < ?", (utcnow().isoformat(),))
    store.db.execute(
        "INSERT INTO sessions VALUES(?,?,?,?)",
        (hashlib.sha256(token.encode()).hexdigest(), id, csrf, (utcnow() + timedelta(hours=8)).isoformat()),
    )
    return token, csrf


def session_user(store, token: str | None) -> tuple[Principal, str] | None:
    if not token:
        return None
    # One read transaction captures session and user authority consistently, also
    # when a separate SQLite connection changes permissions concurrently.
    with store.transaction():
        row = store.db.execute(
            "SELECT sessions.*, COALESCE(r.revision,0) AS session_revision FROM sessions "
            "LEFT JOIN security_revisions r ON r.kind='session' AND r.id=sessions.token_hash "
            "WHERE token_hash=? AND expires>?",
            (hashlib.sha256(token.encode()).hexdigest(), utcnow().isoformat()),
        ).fetchone()
        user = principal(store, row["user_id"]) if row else None
        if user is not None:
            user._session_revision = row["session_revision"]
    return (user, row["csrf"]) if user else None


def require_session_principal(store, token: str | None, expected: Principal):
    """Recheck the originating session at synchronous post-await boundaries."""
    session = session_user(store, token)
    if session is None or session[0] != expected:
        raise SafetyError("session_authority_changed")


def authorize_site_write(user: Principal, site_id: str):
    """Scope gate for local mutations; callers retain their existing role gates."""
    if not user.can_access(site_id):
        raise SafetyError("site_access_denied")
    if not user.can_control(site_id):
        raise SafetyError("site_control_denied")


def authorize_control(user: Principal, site_id: str, capability: Capability):
    authorize_site_write(user, site_id)
    rank = {Role.VIEWER: 0, Role.OPERATOR: 1, Role.INSTALLER: 2, Role.ENGINEER: 3, Role.ADMIN: 0}
    if user.role in (Role.VIEWER, Role.ADMIN) or capability.required_role not in (
        Role.OPERATOR,
        Role.INSTALLER,
        Role.ENGINEER,
    ):
        raise SafetyError("control_role_denied")
    if rank[user.role] < rank[capability.required_role]:
        raise SafetyError("control_role_denied")
    if capability.required_permission and capability.required_permission not in user.permissions:
        raise SafetyError("additional_permission_required")
