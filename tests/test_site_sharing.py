"""Local sharing contracts with isolated synthetic users/sites and no vendor I/O."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from test_control import Simulator, settle
from test_workspaces import login as workspace_login

from solar_fleet import site_sharing
from solar_fleet.domain import Role, SafetyError, VendorCall, utcnow
from solar_fleet.security import (
    authorize_control,
    create_user,
    new_session,
    principal,
    require_session_principal,
    session_user,
)
from solar_fleet.site_sharing import MEMBERSHIP, SHARE, SHARING_KINDS
from solar_fleet.storage import Store

SHARES = "/api/sites/sim-site/shares"
ORGANIZATIONS = "/api/access/organizations"


def login(local, name="admin"):
    return {**workspace_login(local, name), "Content-Type": "application/json"}


def share(local, headers, recipient="other", permission="VIEW", site="sim-site", **extra):
    response = local[0].post(f"/api/sites/{site}/shares", headers=headers, json={
        "recipient_type": "user", "recipient_id": recipient, "permission": permission,
        "expires_at": None, **extra,
    })
    assert response.status_code == 201, response.text
    return response.json()


def organization(local, headers, name="SIMULATOR organization"):
    response = local[0].post(ORGANIZATIONS, headers=headers, json={"name": name})
    assert response.status_code == 201, response.text
    return next(row for row in response.json()["organizations"] if row["name"] == name)


def member(local, headers, org, user="other"):
    response = local[0].post(f"{ORGANIZATIONS}/{org['id']}/members", headers=headers, json={"user_id": user})
    assert response.status_code == 201, response.text
    return response.json()


def simulated_control(local, capability, monkeypatch, *, writes=True):
    client, ctl = local
    sim = Simulator()

    async def close():
        pass

    sim.close = close
    ctl.store.put("integration", "sim-account", {"id": "sim-account", "vendor": "SIMULATOR", "enabled": True})
    ctl.adapters["sim-account"] = sim
    monkeypatch.setattr(ctl.engine, "capability", lambda device, intent: capability)
    monkeypatch.setattr(ctl.engine, "compiler", lambda device, intent, parameters: (
        [VendorCall(path="/simulator", body=parameters)], {"maxChargeCurrent": parameters["value"]},
    ))
    ctl.engine.writes_enabled = writes
    return sim


def preview(local, headers):
    return local[0].post("/api/plans", headers=headers, json={
        "device_id": "sim-device", "intent": "SET_MAX_CHARGE_CURRENT", "parameters": {"value": 20},
    })


def confirm(local, headers, plan):
    return local[0].post("/api/commands", headers=headers, json={
        "plan_id": plan["id"], "digest": plan["digest"], "idempotency_key": "SIM-sharing-contract-001",
    })


def test_user_share_read_revoke_preserves_base_and_private_identity(local):
    client, ctl = local
    before = principal(ctl.store, "other")
    assert before.site_ids == ["other-site"]
    headers = login(local)
    grant = share(local, headers)
    assert str(UUID(grant["id"])) == grant["id"]
    assert set(grant) == set(site_sharing.GRANT_FIELDS)
    assert grant["expires_at"] is None and grant["revoked_at"] is None
    result = client.get(SHARES, headers=headers).json()
    assert set(result) == {"site_id", "grants", "recipients"}
    assert result["grants"] == [grant]
    assert all(set(row) == {"id"} for row in result["recipients"]["users"])
    assert result["recipients"]["organizations"] == []
    headers = login(local, "other")
    after = principal(ctl.store, "other")
    assert after.site_ids == ["other-site", "sim-site"]
    assert after.can_access("sim-site") and not after.can_control("sim-site")
    assert after.can_control("other-site")
    fleet = client.get("/api/fleet", headers=headers).json()
    assert {site["id"] for site in fleet["sites"]} == {"sim-site", "other-site"}
    assert client.get("/api/devices/sim-device", headers=headers).status_code == 200
    me = client.get("/api/me", headers=headers).json()["user"]
    assert set(me) == {"id", "role", "site_ids", "permissions"}
    assert json.loads(after.model_dump_json()) == me
    assert not any(key in json.dumps(fleet) for key in (grant["id"], "recipient_id", "_control_site_ids"))
    assert json.loads(ctl.store.db.execute("SELECT sites FROM users WHERE id='other'").fetchone()[0]) == ["other-site"]
    headers = login(local)
    response = client.request("DELETE", f"{SHARES}/{grant['id']}", headers=headers)
    assert response.status_code == 200 and response.json()["revoked_at"]
    headers = login(local, "other")
    assert client.get("/api/devices/sim-device", headers=headers).status_code == 403
    assert principal(ctl.store, "other").site_ids == before.site_ids
    assert ctl.store.verify_audit() and not ctl.store.commands() and not ctl.adapters


@pytest.mark.parametrize("name", ["operator", "engineer", "scoped-admin"])
def test_view_grant_never_supplies_control_to_an_existing_role(local, capability, monkeypatch, name):
    client, ctl = local
    share(local, login(local), recipient=name, site="other-site")
    who = principal(ctl.store, name)
    cap = capability.model_copy(update={"required_role": Role.OPERATOR})
    assert who.can_access("other-site") and not who.can_control("other-site")
    with pytest.raises(SafetyError, match="site_control_denied"):
        authorize_control(who, "other-site", cap)
    monkeypatch.setattr(ctl.engine, "capability", lambda device, intent: cap)
    response = client.post("/api/plans", headers=login(local, name), json={
        "device_id": "other-device", "intent": cap.intent, "parameters": {"value": 20},
    })
    assert response.status_code == 409 and response.json()["error"] == "site_control_denied"
    assert not ctl.store.commands() and not ctl.adapters


@pytest.mark.parametrize("case,error", [
    ("viewer", "control_role_denied"), ("scoped-admin", "control_role_denied"),
    ("permission", "additional_permission_required"), ("hardware", "capability_or_parameter_unverified"),
])
def test_control_share_cannot_override_role_permission_or_hardware(local, capability, monkeypatch, case, error):
    client, ctl = local
    name = case if case in ("viewer", "scoped-admin") else "engineer"
    share(local, login(local), recipient=name, site="other-site", permission="CONTROL")
    updates = {"required_role": Role.OPERATOR}
    if case == "permission":
        updates["required_permission"] = "GRID_UNLOCK"
    if case == "hardware":
        updates["hardware_verified"] = False
    monkeypatch.setattr(ctl.engine, "capability", lambda device, intent: capability.model_copy(update=updates))
    response = client.post("/api/plans", headers=login(local, name), json={
        "device_id": "other-device", "intent": capability.intent, "parameters": {"value": 20},
    })
    assert principal(ctl.store, name).can_control("other-site")
    assert response.status_code == 409 and response.json()["error"] == error
    assert not ctl.store.commands() and not ctl.adapters


@pytest.mark.parametrize("writes", [False, True])
def test_control_share_uses_existing_preview_confirm_engine_and_write_flag(local, capability, monkeypatch, writes):
    client, ctl = local
    share(local, login(local), permission="CONTROL")
    cap = capability.model_copy(update={"required_role": Role.OPERATOR})
    sim = simulated_control(local, cap, monkeypatch, writes=writes)
    headers = login(local, "other")
    response = preview(local, headers)
    assert response.status_code == 200, response.text
    plan = response.json()
    response = confirm(local, headers, plan)
    if writes:
        assert response.status_code == 202, response.text
        client.portal.call(settle, ctl.engine)
        assert ctl.store.command(plan["id"])["status"] == "VERIFIED"
        assert sim.sent == 1
    else:
        assert response.status_code == 409 and response.json()["error"] == "controller_is_read_only"
        assert sim.sent == 0 and not ctl.store.commands()


def test_organization_contract_membership_access_and_cross_organization(local):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    assert set(org) == {"id", "name", "member_ids"} and org["member_ids"] == []
    inventory = client.get(ORGANIZATIONS, headers=headers).json()
    assert set(inventory) == {"organizations", "users"}
    assert all(set(row) == {"id"} for row in inventory["users"])
    grant = share(local, headers, recipient=org["id"], recipient_type="organization", permission="CONTROL")
    assert not principal(ctl.store, "other").can_access("sim-site")
    membership = member(local, headers, org)
    assert str(UUID(membership["id"])) == membership["id"]
    assert principal(ctl.store, "other").can_control("sim-site")
    assert client.get(ORGANIZATIONS, headers=headers).json()["organizations"][0]["member_ids"] == ["other"]
    assert client.get(f"{ORGANIZATIONS}/{org['id']}/members", headers=headers).json()["members"] == [membership]
    assert client.get(SHARES, headers=headers).json()["recipients"]["organizations"] == [
        {"id": org["id"], "name": org["name"]},
    ]
    duplicate = client.post(f"{ORGANIZATIONS}/{org['id']}/members", headers=headers, json={"user_id": "other"})
    assert duplicate.status_code == 409
    org2 = organization(local, headers, "SIMULATOR organization two")
    assert client.request("DELETE", f"{ORGANIZATIONS}/{org2['id']}/members/other", headers=headers).status_code == 404
    before = principal(ctl.store, "other")
    deleted = client.request("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", headers=headers)
    assert deleted.status_code == 200 and deleted.json()["revoked_at"]
    after = principal(ctl.store, "other")
    assert not after.can_access("sim-site") and after != before
    revisions = ctl.store.revisions(*SHARING_KINDS)
    assert client.request("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", headers=headers).json() == deleted.json()
    assert ctl.store.revisions(*SHARING_KINDS) == revisions
    replacement = member(local, headers, org)
    assert replacement["id"] != membership["id"] and principal(ctl.store, "other").can_control("sim-site")
    removed_again = client.request("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", headers=headers)
    assert removed_again.json()["id"] == replacement["id"]
    assert client.request("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", headers=headers).json() == removed_again.json()
    member(local, headers, org)
    client.request("DELETE", f"{SHARES}/{grant['id']}", headers=headers)
    assert not principal(ctl.store, "other").can_access("sim-site")
    assert ctl.store.verify_audit() and not ctl.store.commands() and not ctl.adapters


def test_expiry_utc_read_recheck_never_mutates_grants_and_preserves_base(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    now = utcnow()
    expires = (now + timedelta(hours=1)).astimezone(timezone(timedelta(hours=7)))
    grant = share(local, headers, expires_at=expires.isoformat())
    assert datetime.fromisoformat(grant["expires_at"]).utcoffset() == timedelta(0)
    assert datetime.fromisoformat(grant["expires_at"]) == expires
    token = client.cookies.get("solar_session")
    before = principal(ctl.store, "other")
    data = ctl.store.list(SHARE)
    revisions = ctl.store.revisions(*SHARING_KINDS)
    monkeypatch.setattr(site_sharing, "utcnow", lambda: expires + timedelta(seconds=1))
    assert principal(ctl.store, "other").site_ids == ["other-site"]
    assert principal(ctl.store, "other") != before
    assert ctl.store.list(SHARE) == data and ctl.store.revisions(*SHARING_KINDS) == revisions
    assert session_user(ctl.store, token)  # Expiry does not revoke the admin's login.
    assert client.get(SHARES, headers=headers).json()["grants"] == [grant]


@pytest.mark.parametrize("change", ["revoke", "expiry", "grant_aba", "membership", "membership_aba"])
def test_pending_plan_invalidated_even_when_base_or_restored_authority_looks_identical(
    local, capability, monkeypatch, change,
):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    membership = member(local, headers, org, "engineer")
    grant = share(local, headers, recipient=org["id"], recipient_type="organization", permission="CONTROL",
                  expires_at=(utcnow() + timedelta(seconds=30)).isoformat())
    # Engineer already has base sim-site access: loss of redundant sharing must
    # still invalidate the frozen plan, including expiry without an SQL write.
    sim = simulated_control(local, capability, monkeypatch)
    user_headers = login(local, "engineer")
    response = preview(local, user_headers)
    assert response.status_code == 200, response.text
    plan = response.json()
    before = principal(ctl.store, "engineer")
    token = client.cookies.get("solar_session")
    if change == "expiry":
        monkeypatch.setattr(site_sharing, "utcnow", lambda: datetime.fromisoformat(grant["expires_at"]) + timedelta(seconds=1))
    elif change in ("revoke", "grant_aba"):
        row = ctl.store.get(SHARE, grant["id"])
        ctl.store.put(SHARE, row["id"], row | {"revoked_at": utcnow().isoformat()})
        if change == "grant_aba":
            ctl.store.put(SHARE, row["id"], row)
    else:
        row = ctl.store.get(MEMBERSHIP, membership["id"])
        ctl.store.db.execute("DELETE FROM entities WHERE kind=? AND id=?", (MEMBERSHIP, row["id"]))
        if change == "membership_aba":
            ctl.store.put(MEMBERSHIP, row["id"], row)
    after = principal(ctl.store, "engineer")
    assert after.can_control("sim-site") and after.model_dump() == before.model_dump()
    assert after != before
    with pytest.raises(SafetyError, match="session_authority_changed"):
        require_session_principal(ctl.store, token, before)
    result = confirm(local, user_headers, plan)
    assert result.status_code == 409 and result.json()["error"] == "operator_authority_changed"
    assert sim.sent == 0 and not ctl.store.commands()


@pytest.mark.parametrize("account", ["viewer", "operator", "engineer", "scoped-admin", "other"])
def test_all_management_and_recipient_pickers_are_global_admin_only(local, account):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    grant = share(local, headers)
    member(local, headers, org)
    headers = login(local, account)
    requests = [
        ("GET", SHARES, None), ("POST", SHARES, {"recipient_type": "user", "recipient_id": "viewer", "permission": "VIEW"}),
        ("DELETE", f"{SHARES}/{grant['id']}", None),
        ("GET", ORGANIZATIONS, None), ("POST", ORGANIZATIONS, {"name": "Forbidden"}),
        ("GET", f"{ORGANIZATIONS}/{org['id']}/members", None),
        ("POST", f"{ORGANIZATIONS}/{org['id']}/members", {"user_id": "viewer"}),
        ("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", None),
    ]
    before = ctl.store.revisions(*SHARING_KINDS)
    for method, url, payload in requests:
        response = client.request(method, url, headers=headers, json=payload)
        assert response.status_code == 403, (url, response.text)
        assert org["id"] not in response.text and grant["id"] not in response.text
    assert ctl.store.revisions(*SHARING_KINDS) == before


@pytest.mark.parametrize("payload", [
    {"recipient_id": "*"}, {"recipient_id": "missing"}, {"recipient_id": ""}, {"recipient_id": "x" * 101},
    {"recipient_type": "customer"}, {"recipient_type": "organization", "recipient_id": "customer-string"},
    {"recipient_type": "organization", "recipient_id": str(uuid4())},
    {"permission": "ADMIN"}, {"permission": "control"}, {"site_ids": ["*"]}, {"site_id": "other-site"},
    {"expires_at": "2000-01-01T00:00:00+00:00"}, {"expires_at": "2999-01-01T00:00:00"},
    {"expires_at": 9999999999}, {"expires_at": "not-a-time"}, {"expires_at": True},
    {"expires_at": "9999-12-31T23:59:59-12:00"},
])
def test_invalid_grants_are_rejected_without_writes(local, payload):
    client, ctl = local
    headers = login(local)
    before = ctl.store.revisions(*SHARING_KINDS)
    response = client.post(SHARES, headers=headers, json={
        "recipient_type": "user", "recipient_id": "other", "permission": "VIEW", **payload,
    })
    assert response.status_code in (422, 404), response.text
    assert ctl.store.revisions(*SHARING_KINDS) == before and not ctl.store.list(SHARE)


def test_duplicates_idempotent_revocation_cross_site_and_no_implicit_customer_access(local):
    client, ctl = local
    headers = login(local)
    ctl.store.put("customer", "other", {"id": "other", "site_id": "sim-site", "name": "other"})
    ctl.store.put("site_profile", "sim-site", {"customer": "other", "organization": "other"})
    assert not principal(ctl.store, "other").can_access("sim-site")
    grant = share(local, headers)
    before = ctl.store.revisions(*SHARING_KINDS)
    duplicate = client.post(SHARES, headers=headers, json={
        "recipient_type": "user", "recipient_id": "other", "permission": "CONTROL", "expires_at": None,
    })
    assert duplicate.status_code == 409 and ctl.store.revisions(*SHARING_KINDS) == before
    assert client.get("/api/sites/other-site/shares", headers=headers).json()["grants"] == []
    wrong_site = client.request("DELETE", f"/api/sites/other-site/shares/{grant['id']}", headers=headers)
    assert wrong_site.status_code == 404 and ctl.store.revisions(*SHARING_KINDS) == before
    for target in ("*", "missing"):
        assert client.get(f"/api/sites/{target}/shares", headers=headers).status_code == 404
        assert client.post(f"/api/sites/{target}/shares", headers=headers, json={
            "recipient_type": "user", "recipient_id": "other", "permission": "VIEW",
        }).status_code == 404
    revoked = client.request("DELETE", f"{SHARES}/{grant['id']}", headers=headers)
    before = ctl.store.revisions(*SHARING_KINDS)
    assert client.request("DELETE", f"{SHARES}/{grant['id']}", headers=headers).json() == revoked.json()
    assert ctl.store.revisions(*SHARING_KINDS) == before
    replacement = share(local, headers, permission="CONTROL")
    assert replacement["id"] != grant["id"]
    assert principal(ctl.store, "other").can_control("sim-site")
    assert ctl.store.verify_audit()


def test_active_users_uuid_paths_and_organization_name_duplicates(local):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    assert client.post(ORGANIZATIONS, headers=headers, json={"name": " simulator ORGANIZATION "}).status_code == 409
    assert client.post(ORGANIZATIONS, headers=headers, json={"name": "   "}).status_code == 422
    for user in ("*", "missing"):
        assert client.post(f"{ORGANIZATIONS}/{org['id']}/members", headers=headers, json={"user_id": user}).status_code == 422
    member(local, headers, org)
    share(local, headers)
    ctl.store.db.execute("UPDATE users SET active=0 WHERE id='other'")
    assert principal(ctl.store, "other") is None
    assert "other" not in {row["id"] for row in client.get(SHARES, headers=headers).json()["recipients"]["users"]}
    assert client.get(ORGANIZATIONS, headers=headers).json()["organizations"][0]["member_ids"] == []
    assert client.post(f"{ORGANIZATIONS}/{org['id']}/members", headers=headers, json={"user_id": "other"}).status_code == 422
    assert client.post(SHARES, headers=headers, json={
        "recipient_type": "user", "recipient_id": "other", "permission": "CONTROL",
    }).status_code == 422
    assert client.request("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", headers=headers).status_code == 200
    for path in (f"{ORGANIZATIONS}/not-a-uuid/members", f"{SHARES}/not-a-uuid"):
        method = "GET" if path.endswith("members") else "DELETE"
        assert client.request(method, path, headers=headers).status_code == 422


@pytest.mark.parametrize("operation", ["share", "revoke", "organization", "member", "remove_member"])
def test_sharing_mutations_and_audit_are_one_transaction(local, monkeypatch, operation):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    grant = share(local, headers)
    member(local, headers, org)
    before = {kind: ctl.store.list(kind) for kind in SHARING_KINDS}
    revisions = ctl.store.revisions(*SHARING_KINDS)
    count = ctl.store.db.execute("SELECT count(*) FROM audit").fetchone()[0]

    def failed_audit(*args, **kwargs):
        raise RuntimeError("SIMULATOR audit unavailable")

    monkeypatch.setattr(ctl.store, "audit", failed_audit)
    requests = {
        "share": ("POST", SHARES, {"recipient_type": "user", "recipient_id": "viewer", "permission": "VIEW"}),
        "revoke": ("DELETE", f"{SHARES}/{grant['id']}", None),
        "organization": ("POST", ORGANIZATIONS, {"name": "SIMULATOR rollback"}),
        "member": ("POST", f"{ORGANIZATIONS}/{org['id']}/members", {"user_id": "viewer"}),
        "remove_member": ("DELETE", f"{ORGANIZATIONS}/{org['id']}/members/other", None),
    }
    method, path, payload = requests[operation]
    with pytest.raises(RuntimeError, match="SIMULATOR audit unavailable"):
        client.request(method, path, headers=headers, json=payload)
    assert {kind: ctl.store.list(kind) for kind in SHARING_KINDS} == before
    assert ctl.store.revisions(*SHARING_KINDS) == revisions
    assert ctl.store.db.execute("SELECT count(*) FROM audit").fetchone()[0] == count
    assert ctl.store.verify_audit()


def test_concurrent_duplicate_share_serializes_and_audits_once(local):
    client, ctl = local
    headers = login(local)

    def submit(_):
        return client.post(SHARES, headers=headers, json={
            "recipient_type": "user", "recipient_id": "other", "permission": "VIEW",
        }).status_code

    with ThreadPoolExecutor(max_workers=2) as workers:
        assert sorted(workers.map(submit, range(2))) == [201, 409]
    assert len(ctl.store.list(SHARE)) == 1
    assert len([row for row in ctl.store.audit_rows("security") if row["body"]["event"] == "site_share_created"]) == 1
    assert ctl.store.verify_audit()


def test_sharing_authority_second_connection_rollback_and_reopen(tmp_path):
    path = tmp_path / "SIMULATOR-sharing.sqlite"
    first, second = Store(path), Store(path)
    try:
        create_user(first, "SIM-user", "SIMULATOR-password-only", Role.ENGINEER, ["base-site"])
        first.put("site", "shared-site", {"id": "shared-site"})
        grant = {"id": str(uuid4()), "site_id": "shared-site", "recipient_type": "user", "recipient_id": "SIM-user",
                 "permission": "CONTROL", "expires_at": None, "created_at": utcnow().isoformat(), "revoked_at": None}
        first.put(SHARE, grant["id"], grant)
        token, _ = new_session(first, "SIM-user")
        before = session_user(first, token)[0]
        with pytest.raises(RuntimeError), second.transaction():
            second.put(SHARE, grant["id"], grant | {"revoked_at": utcnow().isoformat()})
            raise RuntimeError("rollback")
        assert session_user(first, token)[0] == before
        second.db.execute("DELETE FROM entities WHERE kind=? AND id=?", (SHARE, grant["id"]))
        second.put(SHARE, grant["id"], grant)
        after = session_user(first, token)[0]
        assert after.can_control("shared-site") and after.model_dump() == before.model_dump() and after != before
    finally:
        first.close()
        second.close()
    reopened = Store(path)
    try:
        assert session_user(reopened, token)[0] == after
    finally:
        reopened.close()


def test_sharing_routes_require_normal_session_origin_and_csrf(local):
    client, ctl = local
    assert client.get(SHARES).status_code == 401
    assert client.get(ORGANIZATIONS).status_code == 401
    headers = login(local)
    payload = {"recipient_type": "user", "recipient_id": "other", "permission": "VIEW"}
    assert client.post(SHARES, headers={"Origin": headers["Origin"]}, json=payload).status_code == 403
    assert client.post(SHARES, headers={**headers, "Origin": "https://untrusted.example"}, json=payload).status_code == 403
    assert not ctl.store.list(SHARE)


def test_expired_grant_can_be_replaced_and_control_wins_only_while_effective(local, monkeypatch):
    client, ctl = local
    headers = login(local)
    org = organization(local, headers)
    member(local, headers, org)
    view = share(local, headers)
    expires = utcnow() + timedelta(seconds=30)
    control = share(local, headers, recipient_type="organization", recipient=org["id"],
                    permission="CONTROL", expires_at=expires.isoformat())
    assert principal(ctl.store, "other").can_control("sim-site")
    monkeypatch.setattr(site_sharing, "utcnow", lambda: expires)
    who = principal(ctl.store, "other")
    assert who.can_access("sim-site") and not who.can_control("sim-site")
    replacement = share(local, headers, recipient_type="organization", recipient=org["id"], permission="CONTROL")
    assert replacement["id"] != control["id"] and principal(ctl.store, "other").can_control("sim-site")
    assert len(client.get(SHARES, headers=headers).json()["grants"]) == 3
    assert ctl.store.get(SHARE, view["id"])["revoked_at"] is None
    assert ctl.store.get(SHARE, control["id"])["revoked_at"] is None
