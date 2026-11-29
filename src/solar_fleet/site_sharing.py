"""Explicit SolarOne site access; never modifies a vendor account's sharing ACL."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Literal
from uuid import UUID, uuid4

from fastapi import Depends, HTTPException, Path
from pydantic import Field, field_validator, model_validator

from .domain import Model, Principal, utcnow

SHARE = "site_share"
ORGANIZATION = "access_organization"
MEMBERSHIP = "access_membership"
SHARING_KINDS = (SHARE, ORGANIZATION, MEMBERSHIP)
GRANT_FIELDS = (
    "id", "recipient_type", "recipient_id", "permission", "expires_at", "created_at", "revoked_at",
)


class ShareForm(Model):
    recipient_type: Literal["user", "organization"]
    recipient_id: str = Field(min_length=1, max_length=100)
    permission: Literal["VIEW", "CONTROL"]
    expires_at: datetime | None = None

    @field_validator("expires_at", mode="before")
    @classmethod
    def expiry_timestamp(cls, value):
        if value is None:
            return None
        if isinstance(value, str) and len(value) <= 80:
            value = datetime.fromisoformat(value)
        if not isinstance(value, datetime) or value.utcoffset() is None:
            raise ValueError("timezone-aware ISO expiry required")
        try:
            return value.astimezone(UTC)
        except OverflowError:
            raise ValueError("expiry outside UTC datetime range") from None

    @model_validator(mode="after")
    def explicit_recipient(self):
        if self.recipient_id == "*" or self.recipient_id.strip() != self.recipient_id:
            raise ValueError("explicit recipient required")
        if self.recipient_type == "organization" and str(UUID(self.recipient_id)) != self.recipient_id:
            raise ValueError("canonical organization UUID required")
        return self


class OrganizationForm(Model):
    name: str = Field(min_length=1, max_length=160)

    @field_validator("name")
    @classmethod
    def nonblank(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("organization name required")
        return value


class MemberForm(Model):
    user_id: str = Field(min_length=1, max_length=100)


def _active(row: dict, now: datetime) -> bool:
    if row.get("revoked_at") is not None:
        return False
    expiry = row.get("expires_at")
    if expiry is None:
        return True
    try:
        parsed = datetime.fromisoformat(expiry)
        return parsed.utcoffset() is not None and parsed > now
    except (TypeError, ValueError):
        return False


def compose_site_access(store, user: Principal):
    """Called inside security.principal's transaction, including on every recheck.

    Existing entity revision tombstones fence sharing ABA, rollback and reopen.
    Kind-wide fences intentionally also invalidate unrelated sharing edits. The
    active grant set adds expiry to that fence without a timer or grant mutation.
    Fold the snapshot into the existing opaque integer operator_revision because
    persisted command plans compare that field as well as Principal equality.
    """
    revisions = store.revisions(*SHARING_KINDS)
    if not any(revisions.values()):
        return
    organizations = {row["id"] for row in store.list(ORGANIZATION)}
    memberships = {
        row["organization_id"] for row in store.list(MEMBERSHIP)
        if row.get("user_id") == user.id and row.get("revoked_at") is None
        and row.get("organization_id") in organizations
    }
    now = utcnow()
    sites = {row["id"] for row in store.list("site") if row["id"] != "*"}
    grants = [
        row for row in store.list(SHARE)
        if row.get("site_id") in sites and row.get("permission") in ("VIEW", "CONTROL")
        and _active(row, now)
        and ((row.get("recipient_type") == "user" and row.get("recipient_id") == user.id)
             or (row.get("recipient_type") == "organization" and row.get("recipient_id") in memberships))
    ]
    control = set(user.site_ids)
    control.update(row["site_id"] for row in grants if row["permission"] == "CONTROL")
    user._control_site_ids = frozenset(control)
    # Preserve the explicit base list (and its order); only grants add scope.
    user.site_ids = [*user.site_ids, *sorted({row["site_id"] for row in grants} - set(user.site_ids))]
    snapshot = json.dumps(
        [user._authority_revision, revisions, sorted(row["id"] for row in grants)],
        sort_keys=True, separators=(",", ":"),
    )
    user._authority_revision = int.from_bytes(hashlib.sha256(snapshot.encode()).digest(), "big")


def install_site_sharing(app, controller, admin):
    """All management, including identity pickers, uses the existing global admin dependency."""
    store = controller.store

    def site(site_id):
        if site_id == "*" or store.get("site", site_id) is None:
            raise HTTPException(404, "site_not_found")

    def organization(organization_id):
        row = store.get(ORGANIZATION, str(organization_id))
        if row is None:
            raise HTTPException(404, "organization_not_found")
        return row

    def active_user(user_id):
        if user_id == "*" or store.db.execute(
            "SELECT 1 FROM users WHERE id=? AND active=1", (user_id,),
        ).fetchone() is None:
            raise HTTPException(422, "active_user_required")

    def users():
        return [dict(row) for row in store.db.execute("SELECT id FROM users WHERE active=1 AND id!='*' ORDER BY id")]

    def organization_inventory():
        available_users = users()
        active_ids = {row["id"] for row in available_users}
        memberships = store.list(MEMBERSHIP)
        return {
            "organizations": [
                {"id": row["id"], "name": row["name"], "member_ids": sorted({
                    member["user_id"] for member in memberships
                    if member["organization_id"] == row["id"] and member["revoked_at"] is None
                    and member["user_id"] in active_ids
                })} for row in store.list(ORGANIZATION)
            ],
            "users": available_users,
        }

    def public_grant(row):
        return {key: row[key] for key in GRANT_FIELDS}

    def audit(event, who, *, site_id=None, **details):
        store.audit("security", {"event": event, "operator": who.id, **details}, site_id)

    @app.get("/api/sites/{site_id}/shares")
    async def shares(site_id: str = Path(min_length=1, max_length=200), who=Depends(admin)):
        with store.transaction():
            site(site_id)
            return {
                "site_id": site_id,
                "grants": [public_grant(row) for row in store.list(SHARE) if row["site_id"] == site_id],
                "recipients": {
                    "users": users(),
                    "organizations": [{"id": row["id"], "name": row["name"]}
                                      for row in store.list(ORGANIZATION)],
                },
            }

    @app.post("/api/sites/{site_id}/shares", status_code=201)
    async def share(body: ShareForm, site_id: str = Path(min_length=1, max_length=200), who=Depends(admin)):
        with store.transaction():
            site(site_id)
            if body.recipient_type == "user":
                active_user(body.recipient_id)
            else:
                organization(body.recipient_id)
            now = utcnow()
            if body.expires_at is not None and body.expires_at <= now:
                raise HTTPException(422, "future_expiry_required")
            existing = [row for row in store.list(SHARE) if row["site_id"] == site_id]
            if any(row["recipient_type"] == body.recipient_type and row["recipient_id"] == body.recipient_id
                   and _active(row, now) for row in existing):
                raise HTTPException(409, "active_share_already_exists")
            if len(existing) >= 10000:
                raise HTTPException(409, "site_share_capacity_reached")
            row = {
                **body.model_dump(mode="json"), "id": str(uuid4()), "site_id": site_id,
                "created_at": now.isoformat(), "revoked_at": None,
            }
            store.put(SHARE, row["id"], row)
            audit("site_share_created", who, site_id=site_id, grant_id=row["id"],
                  recipient_type=row["recipient_type"], recipient_id=row["recipient_id"],
                  permission=row["permission"], expires_at=row["expires_at"])
            return public_grant(row)

    @app.delete("/api/sites/{site_id}/shares/{grant_id}")
    async def revoke_share(grant_id: UUID, site_id: str = Path(min_length=1, max_length=200), who=Depends(admin)):
        with store.transaction():
            site(site_id)
            row = store.get(SHARE, str(grant_id))
            if row is None or row["site_id"] != site_id:
                raise HTTPException(404, "share_not_found")
            if row["revoked_at"] is None:
                row["revoked_at"] = utcnow().isoformat()
                store.put(SHARE, row["id"], row)
                audit("site_share_revoked", who, site_id=site_id, grant_id=row["id"])
            return public_grant(row)

    @app.get("/api/access/organizations")
    async def organizations(who=Depends(admin)):
        with store.transaction():
            return organization_inventory()

    @app.post("/api/access/organizations", status_code=201)
    async def create_organization(body: OrganizationForm, who=Depends(admin)):
        with store.transaction():
            existing = store.list(ORGANIZATION)
            if any(row["name"].casefold() == body.name.casefold() for row in existing):
                raise HTTPException(409, "organization_already_exists")
            if len(existing) >= 1000:
                raise HTTPException(409, "organization_capacity_reached")
            row = {"id": str(uuid4()), "name": body.name, "created_at": utcnow().isoformat()}
            store.put(ORGANIZATION, row["id"], row)
            audit("access_organization_created", who, organization_id=row["id"])
            return organization_inventory()

    @app.get("/api/access/organizations/{organization_id}/members")
    async def members(organization_id: UUID, who=Depends(admin)):
        with store.transaction():
            organization(organization_id)
            return {
                "organization_id": str(organization_id),
                "members": [row for row in store.list(MEMBERSHIP)
                            if row["organization_id"] == str(organization_id)],
                "users": users(),
            }

    @app.post("/api/access/organizations/{organization_id}/members", status_code=201)
    async def add_member(organization_id: UUID, body: MemberForm, who=Depends(admin)):
        with store.transaction():
            organization(organization_id)
            active_user(body.user_id)
            existing = [row for row in store.list(MEMBERSHIP) if row["organization_id"] == str(organization_id)]
            if any(row["user_id"] == body.user_id and row["revoked_at"] is None for row in existing):
                raise HTTPException(409, "active_membership_already_exists")
            if len(existing) >= 10000:
                raise HTTPException(409, "organization_membership_capacity_reached")
            row = {"id": str(uuid4()), "organization_id": str(organization_id), "user_id": body.user_id,
                   "created_at": utcnow().isoformat(), "revoked_at": None}
            store.put(MEMBERSHIP, row["id"], row)
            audit("access_membership_created", who, organization_id=str(organization_id),
                  membership_id=row["id"], user_id=body.user_id)
            return row

    @app.delete("/api/access/organizations/{organization_id}/members/{user_id}")
    async def remove_member(organization_id: UUID, user_id: str = Path(min_length=1, max_length=100),
                            who=Depends(admin)):
        with store.transaction():
            organization(organization_id)
            rows = [row for row in store.list(MEMBERSHIP)
                    if row["organization_id"] == str(organization_id) and row["user_id"] == user_id]
            latest = max(rows, key=lambda row: (row["created_at"], row["id"]), default=None)
            row = next((row for row in rows if row["revoked_at"] is None), latest)
            if row is None:
                raise HTTPException(404, "membership_not_found")
            if row["revoked_at"] is None:
                row["revoked_at"] = utcnow().isoformat()
                store.put(MEMBERSHIP, row["id"], row)
                audit("access_membership_revoked", who, organization_id=str(organization_id),
                      membership_id=row["id"], user_id=row["user_id"])
            return row
