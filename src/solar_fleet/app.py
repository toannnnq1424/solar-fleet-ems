from __future__ import annotations

import hashlib
import hmac
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, SecretStr, StringConstraints, ValidationError

from .accounts import install_accounts
from .administration import install_administration
from .agent import install_agent
from .analytics import install_analytics
from .budgets import LocalRateBudgetExhausted
from .catalog import data, native_catalog
from .configuration_acquisition import configuration_binding_digest, digest
from .configuration_inspection import ConfigurationCatalogue, ConfigurationInspection
from .controller import Controller, entity_id
from .device_charts import (
    DeviceChart,
    DeviceChartCatalog,
    DeviceChartQuery,
    DeviceOperationReport,
    OperationReportQuery,
)
from .device_information import DeviceInformation
from .device_warranty import DeviceWarranty
from .deye_connection import install_deye_connection
from .domain import Device, Model, Principal, Role, SafetyError, utcnow
from .equipment_relationships import EquipmentRelationships
from .fleet_operations import MAX_TREND_SITES, FleetOperations
from .goodwe_connection import install_goodwe_connection
from .incident_api import install_incidents
from .integration import (
    InverterWiringStatus,
    SavedVendorReportPage,
    SavedVendorReportQuery,
    configuration_read_scopes,
)
from .management import install_management
from .mode_settings import ModeSettingsReport
from .operating_mode import OperatingModeReport
from .operational_views import OperationalViews
from .runtime import install_runtime
from .security import new_session, redact, require_session_principal, session_user, verify_password
from .transport_guard import guarded_read
from .vendor_alarm_history import (
    StationAlarmRead,
    VendorAlarmCurve,
    VendorAlarmCurveQuery,
    VendorAlarmHistory,
    VendorAlarmHistoryQuery,
    VendorCurrentAlarms,
)
from .vendor_control_history import VendorControlHistory, VendorControlHistoryQuery
from .workspaces import install_workspaces


class Login(Model):
    username: str = Field(min_length=1, max_length=100)
    password: SecretStr


class Preview(Model):
    device_id: str
    intent: str
    parameters: dict = Field(default_factory=dict)


class Confirmation(Model):
    plan_id: str
    digest: str
    idempotency_key: str


class HistoryQuery(Model):
    start: int
    end: int
    points: list[str] = Field(min_length=1, max_length=100)


class RefreshReadings(Model):
    site_id: str | None = Field(default=None, max_length=200)
    device_id: str | None = Field(default=None, max_length=200)
    integration_id: str | None = Field(default=None, min_length=1, max_length=200)


class FleetTrendRead(Model):
    reuse: bool = Field(default=False, strict=True)


class FleetAlarmRead(StationAlarmRead):
    reuse: bool = False


def create_app(controller: Controller, *, port=8765, poll=True) -> FastAPI:
    store = controller.store
    assets = Path(__file__).with_name("static")
    fleet_operations = FleetOperations(controller)

    @asynccontextmanager
    async def lifespan(app):
        if poll:
            await controller.start()
            await runtime.start()
            if hasattr(app.state, "local_daemon") and app.state.local_daemon:
                await app.state.local_daemon.start()
        yield
        if hasattr(app.state, "local_daemon") and app.state.local_daemon:
            await app.state.local_daemon.stop()
        await runtime.close()
        await controller.close()

    app = FastAPI(
        title="Solar Fleet EMS",
        version="0.2.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    app.add_middleware(GZipMiddleware, minimum_size=2048, compresslevel=3)
    origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    failures = defaultdict(deque)

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        if request.headers.get("host") not in hosts:
            return JSONResponse({"error": "host_not_allowed"}, status_code=400)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            machine = request.url.path == "/api/agent/inbox"
            if (machine and request.headers.get("origin")) or (
                not machine and request.headers.get("origin") not in origins
            ):
                return JSONResponse({"error": "origin_not_allowed"}, status_code=403)
            if len(await request.body()) > 2_000_000:
                return JSONResponse({"error": "request_too_large"}, status_code=413)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                return JSONResponse({"error": "json_required"}, status_code=415)
            if request.url.path != "/api/login" and not machine:
                session = session_user(store, request.cookies.get("solar_session"))
                if session is None or not hmac.compare_digest(
                    session[1], request.headers.get("x-csrf-token", "")
                ):
                    return JSONResponse({"error": "session_or_csrf_invalid"}, status_code=403)
        response = await call_next(request)
        response.headers.update(
            {
                "Content-Security-Policy": "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-src https://www.google.com/maps/embed/ https://www.openstreetmap.org/export/embed.html; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "X-Frame-Options": "DENY",
                "Cache-Control": "no-store",
                "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
            }
        )
        return response

    @app.exception_handler(SafetyError)
    async def safety_error(request, exc):
        from .vendor_errors import VendorRequestError

        result = {"error": str(exc)}
        if isinstance(exc, VendorRequestError):
            result["diagnostic"] = exc.diagnostic.model_dump()
        headers = {"Retry-After": str(exc.retry_after)} if isinstance(exc, LocalRateBudgetExhausted) else None
        return JSONResponse(result, status_code=409, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        # FastAPI's normal error includes rejected input; never echo a login password.
        return JSONResponse({"error": "request_validation_failed"}, status_code=422)

    async def user(request: Request) -> Principal:
        session = session_user(store, request.cookies.get("solar_session"))
        if not session:
            raise HTTPException(401, "authentication_required")
        return session[0]

    async def admin(who: Principal = Depends(user)) -> Principal:
        if who.role != Role.ADMIN:
            raise HTTPException(403, "administrator_required")
        if "*" not in who.site_ids:
            raise HTTPException(403, "organization_administrator_required")
        return who

    async def operator(who: Principal = Depends(user)) -> Principal:
        if who.role not in (Role.OPERATOR, Role.ADMIN, Role.INSTALLER, Role.ENGINEER):
            raise HTTPException(403, "operator_required")
        return who

    def authorized_device(id: str, who: Principal):
        device = controller.device(id)
        if not who.can_access(device.site_id):
            raise HTTPException(403, "site_access_denied")
        return device

    @app.post("/api/login")
    async def login(body: Login, request: Request, response: Response):
        # A single loopback origin gets a shared limiter; changing the submitted username cannot evade it.
        key = request.client.host if request.client else "local"
        now = time.monotonic()
        queue = failures[key]
        while queue and queue[0] <= now - 300:
            queue.popleft()
        if len(queue) >= 8:
            raise HTTPException(429, "login_rate_limited")
        row = store.db.execute("SELECT * FROM users WHERE id=? AND active=1", (body.username,)).fetchone()
        if row is None or not verify_password(body.password.get_secret_value(), row["password_hash"]):
            queue.append(now)
            store.audit("security", {"event": "login_failed", "operator": body.username})
            raise HTTPException(401, "invalid_credentials")
        token, csrf = new_session(store, body.username)
        response.set_cookie(
            "solar_session", token, httponly=True, samesite="strict", secure=False, max_age=8 * 3600
        )
        store.audit("security", {"event": "login", "operator": body.username})
        return {"csrf": csrf}

    @app.post("/api/logout")
    async def logout(request: Request, response: Response, who=Depends(user)):
        token_hash = hashlib.sha256(request.cookies["solar_session"].encode()).hexdigest()
        store.db.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))
        response.delete_cookie("solar_session")
        store.audit("security", {"event": "logout", "operator": who.id})
        return {"ok": True}

    @app.get("/api/me")
    async def me(request: Request, who=Depends(user)):
        session = session_user(store, request.cookies.get("solar_session"))
        return {
            "user": who,
            "csrf": session[1],
            "writes_enabled": controller.engine.writes_enabled,
            "hardware_profiles": 0,
            "version": "0.2.0",
        }

    @app.get("/api/fleet")
    async def fleet(who=Depends(user)):
        views = OperationalViews(controller)
        now = utcnow()
        sites = [
            {**s, **(store.get("site_profile", s["id"]) or {})}
            for s in store.list("site")
            if who.can_access(s["id"])
        ]
        devices = [d for d in store.list("device") if who.can_access(d["site_id"])]
        models = [Device.model_validate(d) for d in devices]
        relationships = EquipmentRelationships(controller).display_links(models)
        by_site = defaultdict(list)
        snapshots_by_site = defaultdict(list)
        inverter_reports_by_site = defaultdict(list)
        for d, device in zip(devices, models, strict=True):
            by_site[device.site_id].append(device)
            snapshots_by_site[device.site_id].append(d)
            seen = device.last_seen
            d["stale"] = seen is None or not -5 <= (now - seen).total_seconds() <= 300
            # Same scope/context-qualified display metadata as inventory and
            # detail. Shared selectors must not revert to generated ordinals.
            d["reported_information"] = controller.reported_information(device)
            d["reported_relationship"] = relationships.get(device.id)
            d["collection_receipt"] = controller.collection_receipt(device)
            if (inventory := controller.inventory_observation(device)) is not None:
                d["inventory_observation"] = inventory
            if device.type == "INVERTER":
                latest = controller.latest(device)
                report = latest.get("reported") or {}
                d["vendor_report"] = {key: report[key] for key in ("received_ports", "received_pv_input_w") if key in report}
                d["vendor_receipt"] = {key: latest.get(key) for key in ("received_at", "receipt_valid_until", "receipt_expired")}
                if device.identity.vendor == "Deye":
                    inverter_reports_by_site[device.site_id].append({**d, "vendor_report": report})
        for site in sites:
            scoped = by_site[site["id"]]
            site["vendor_report"] = fleet_operations.monitoring_station_report(
                site["id"], now, devices=scoped, inventory=snapshots_by_site[site["id"]],
            )
            if power := controller.reported_station_power(site["id"], scoped):
                site["vendor_power_report"] = power
            inverter_energy = views.inverter_energy(site, inverter_reports_by_site[site["id"]], now)
            if inverter_energy is not None and inverter_energy["inverter_count"] == 1:
                site["inverter_energy"] = inverter_energy
            site["display_metadata"] = views.display_site(site["id"], site["vendor_report"] or {})
            site["collection_coverage"] = views.site_collection_coverage(site["id"], scoped)
        account_labels = {}
        for site in sites:
            config = store.get("integration", site.get("integration_id")) or {}
            label = config.get("name", "")
            if who.role == Role.ADMIN and "*" in who.site_ids and config:
                if config["id"] not in account_labels:
                    try:
                        plugin = controller.registry.find(config.get("vendor"))
                        identity_field = plugin.registration.get("account_identity_field", "identity_value") if plugin else "identity_value"
                        identity = controller.vault.get(config["id"]).get(identity_field)
                        account_labels[config["id"]] = identity if isinstance(identity, str) else label
                    except SafetyError:
                        account_labels[config["id"]] = label
                label = account_labels[config["id"]]
            site["account_label"] = label
        fleet_operations.attach_site_facts(sites, devices, now)
        return {
            "sites": redact(sites),
            "devices": redact(devices),
            "generated_at": now.isoformat(),
            "state": "NO_INTEGRATION" if not store.list("integration") else "CONFIGURED",
        }

    @app.get("/api/fleet/overview-trends")
    async def fleet_overview_trends(
        site_id: Annotated[list[Annotated[str, StringConstraints(min_length=1, max_length=200)]],
                           Query(min_length=1, max_length=MAX_TREND_SITES)],
        who=Depends(user),
    ):
        ids = tuple(dict.fromkeys(site_id))
        if any(not who.can_access(id) for id in ids):
            raise HTTPException(403, "site_access_denied")
        sites = [store.get("site", id) for id in ids]
        if any(site is None for site in sites):
            raise HTTPException(404, "site_not_found")
        return {"trends": fleet_operations.trends(sites, utcnow())}

    @app.post("/api/fleet/overview-trends/{site_id}/read")
    async def fleet_read_trend(
        site_id: str, request: Request, query: FleetTrendRead | None = None, who=Depends(user),
    ):
        def authorize():
            require_session_principal(store, request.cookies.get("solar_session"), who)
            if not who.can_access(site_id):
                raise HTTPException(403, "site_access_denied")

        return await fleet_operations.read_trend(site_id, utcnow(), authorize, reuse=query.reuse if query else False)

    @app.post("/api/fleet/overview-alarms/{site_id}/read")
    async def fleet_read_open_alarms(
        site_id: str, request: Request, query: FleetAlarmRead | None = None, who=Depends(user),
    ):
        def authorize():
            require_session_principal(store, request.cookies.get("solar_session"), who)
            if not who.can_access(site_id):
                raise HTTPException(403, "site_access_denied")

        return await fleet_operations.read_open_alarms(
            site_id, utcnow(), authorize, query.window if query else None,
            reuse=query.reuse if query else False,
        )

    @app.get("/api/integrations")
    async def integrations(who=Depends(admin)):
        return [
            {
                "id": row["id"],
                "vendor": row["vendor"],
                "name": row["name"],
                "region": row["region"],
                "enabled": row["enabled"],
                "status": store.get("integration_state", row["id"]),
            }
            for row in store.list("integration")
        ]

    @app.post("/api/sync")
    async def sync(who=Depends(admin)):
        await controller.poll()
        return {"ok": True}

    @app.post("/api/readings/refresh")
    async def refresh_readings(body: RefreshReadings, request: Request, who=Depends(admin)):
        # Same shared collector/budgets as automatic reads. Never a hardware write.
        configs = [c for c in store.list("integration") if c.get("enabled")]
        preferred_site = body.site_id
        if body.integration_id is not None:
            if body.site_id is not None or body.device_id is not None:
                raise HTTPException(422, "invalid_refresh_scope")
            configs = [c for c in configs if c["id"] == body.integration_id]
        elif body.device_id:
            device = authorized_device(body.device_id, who)
            preferred_site = device.site_id
            if body.site_id and body.site_id != device.site_id:
                raise HTTPException(422, "device_site_mismatch")
            configs = [c for c in configs if c["id"] == device.integration_id]
        elif body.site_id:
            site = store.get("site", body.site_id)
            if not site or not who.can_access(body.site_id):
                raise HTTPException(404, "site_not_found")
            configs = [c for c in configs if c["id"] == site.get("integration_id")]
        if not configs:
            return {"state": "NO_SOURCE", "updated": 0, "retry_after_seconds": None}
        try:
            results = await controller.poll(integration_ids={c["id"] for c in configs},
                                            preferred_device_id=body.device_id, preferred_site_id=preferred_site)
        except SafetyError as exc:
            if str(exc) not in ("poll_already_running", "poll_cooldown"):
                raise
            return {"state": "BUSY", "updated": 0, "retry_after_seconds": 15}
        require_session_principal(store, request.cookies.get("solar_session"), who)
        updated = sum(r.get("state") != "ERROR" for r in results)
        failed = sum(r.get("state") == "ERROR" or bool(r.get("station_report_error")) for r in results)
        waits = []
        for config in configs:
            last = (store.get("integration_state", config["id"]) or {}).get("last_attempt")
            if last:
                waits.append(max(0, controller.collection_cadence(config) -
                                 int((utcnow() - datetime.fromisoformat(last)).total_seconds())))
        history_paused = any(r.get("archive_state") == "BACKPRESSURE" for r in results)
        outcome = {"state": "PARTIAL" if failed and updated else "FAILED" if failed else "UPDATED_HISTORY_PAUSED" if updated and history_paused else "UPDATED" if updated else "WAITING",
                   "updated": updated, "retry_after_seconds": min(waits) if waits else None}
        if body.device_id and results and results[0].get("target_read"):
            outcome["target_read"] = results[0]["target_read"]
        return outcome

    @app.get("/api/devices/{id}/documentation")
    async def device_documentation(id: str, who=Depends(user)):
        device = authorized_device(id, who)
        return {"device_id": id, "documents": OperationalViews(controller).device_documentation(device)}

    @app.get("/api/devices/{id}")
    async def detail(id: str, who=Depends(user)):
        from .model_library import collection_model_profile, model_readings

        device = authorized_device(id, who)
        latest = controller.latest(device)
        local_profile = collection_model_profile(device)
        agent_bound = local_profile is not None and any(
            agent.get("enabled") and agent.get("token_hash") and agent.get("site_id") == device.site_id
            and id in agent.get("device_ids", ())
            for agent in store.list("agent")
        )
        return {
            "device": device.model_copy(update={"metadata": redact(device.metadata)}),
            "reported_information": controller.reported_information(device),
            "can_refresh": who.role == Role.ADMIN and "*" in who.site_ids,
            "adapter": controller.registry.describe(device.identity.vendor),
            "latest": latest,
            "local_model_readings": model_readings(device, latest["samples"]),
            "local_model_profile": local_profile,
            "local_model_agent_bound": agent_bound,
            "collection_receipt": controller.collection_receipt(device),
            "inventory_observation": controller.inventory_observation(device),
            "related_equipment": EquipmentRelationships(controller).children(device),
            "capabilities": controller.capabilities(device),
            "control_profiles": controller.registry.profiles.explain(device),
            "bindings": [b for b in store.list("binding") if b["device_id"] == id],
        }

    @app.get("/api/devices/{id}/history")
    async def history(id: str, who=Depends(user)):
        authorized_device(id, who)
        return {"samples": store.history(id), "scope": "LOCAL_RETENTION_7_DAYS"}

    @app.post("/api/devices/{id}/history")
    async def vendor_history(id: str, body: HistoryQuery, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        if "history" not in controller.registry.describe(device.identity.vendor)["features"]:
            raise SafetyError("adapter_feature_not_implemented")
        adapter, revalidate = vendor_read_context(device, request, who)
        payload = await guarded_read(
            revalidate, adapter.history, device.vendor_id, body.start, body.end, body.points
        )
        revalidate()
        return {"source": "VENDOR_CLOUD", "quality": "UNVERIFIED", "native": redact(payload)}

    @app.get("/api/devices/{id}/configuration-options")
    async def configuration_options(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        try:
            adapter, revalidate = vendor_read_context(device, request, who)
        except SafetyError:
            return {"scopes": [], "reason": "vendor_connection_unavailable"}
        revalidate()
        scopes = configuration_read_scopes(adapter, device)
        return {"scopes": scopes, "reason": None if scopes else "adapter_feature_not_implemented"}

    @app.post("/api/devices/{id}/configuration")
    async def configuration(id: str, request: Request, group: str | None = None, who=Depends(user)):
        device = authorized_device(id, who)
        if "configuration" not in controller.registry.describe(device.identity.vendor)["features"]:
            raise SafetyError("adapter_feature_not_implemented")
        adapter, revalidate = vendor_read_context(device, request, who, allow_heartbeat=group == "device")
        if group == "device":
            if "requested-device" not in configuration_read_scopes(adapter, device):
                raise SafetyError("adapter_feature_not_implemented")
            payload = await guarded_read(revalidate, adapter.configuration_by_request, device)
            revalidate()
            return redact(jsonable_encoder(payload))
        options = {}
        if group is not None:
            if f"cloud-{group}" not in configuration_read_scopes(adapter, device):
                raise SafetyError("adapter_feature_not_implemented")
            options["group"] = group
        payload = await guarded_read(revalidate, adapter.configuration, device, **options)
        revalidate()
        return redact(jsonable_encoder(payload))

    @app.post("/api/devices/{id}/information-inspection")
    async def information_inspection(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "device_information", None)
        if not callable(reader):
            return {"available": False, "reason": "adapter_feature_not_implemented"}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        if isinstance(payload, DeviceInformation):
            payload = payload.model_dump()
        try:
            result = DeviceInformation.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_device_information") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        # Receipt time belongs to SolarOne, not the equipment measurement clock.
        result.received_at = utcnow()
        controller.remember_information(device, result)
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": result.information_read or result.firmware_read}

    @app.post("/api/devices/{id}/warranty-inspection")
    async def warranty_inspection(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "device_warranty", None)
        if not callable(reader):
            revalidate()
            return {"device_id": id, "available": False,
                    "reason": "adapter_feature_not_implemented", "periods": []}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        if isinstance(payload, DeviceWarranty):
            payload = payload.model_dump()
        try:
            result = DeviceWarranty.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_device_warranty") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        # Explicit metadata lookup only: no raw payload/history persistence,
        # inferred coverage status, identity promotion or command authority.
        result.received_at = utcnow()
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": result.warranty_read}

    @app.post("/api/devices/{id}/inverter-wiring-status")
    async def inverter_wiring_status(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "inverter_wiring_status", None)
        unavailable = {"device_id": id, "available": False}
        revalidate()
        if device.type != "INVERTER" or not callable(reader):
            return unavailable
        try:
            payload = await guarded_read(revalidate, reader, device.vendor_id)
        except SafetyError as error:
            if str(error) == "adapter_feature_not_implemented":
                revalidate()
                return unavailable
            raise
        try:
            result = InverterWiringStatus.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_inverter_wiring_status") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        return {"device_id": id, "available": True, "state": result.state}

    @app.post("/api/devices/{id}/station-saved-reports")
    async def station_saved_reports(id: str, body: SavedVendorReportQuery, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "station_saved_reports", None)
        unavailable = {"device_id": id, "available": False}
        revalidate()
        if device.type != "INVERTER" or not callable(reader):
            return unavailable
        try:
            payload = await guarded_read(revalidate, reader, device.vendor_id, body.page)
        except SafetyError as error:
            if str(error) == "adapter_feature_not_implemented":
                revalidate()
                return unavailable
            raise
        try:
            result = SavedVendorReportPage.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_saved_reports") from None
        revalidate()
        site = store.get("site", device.site_id) or {}
        if result.station_id != site.get("vendor_id") or result.page != body.page:
            raise SafetyError("vendor_device_identity_invalid")
        return {**result.model_dump(exclude={"station_id"}), "device_id": id, "available": True}

    @app.get("/api/devices/{id}/vendor-current-alarms")
    async def vendor_current_alarms(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "vendor_current_alarms", None)
        if not callable(reader):
            revalidate()
            return {"device_id": id, "available": False}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        try:
            result = VendorCurrentAlarms.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_alarm_history") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        result.received_at = utcnow()
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id, "available": True}

    @app.post("/api/devices/{id}/vendor-alarm-history")
    async def vendor_alarm_history(
        id: str, body: VendorAlarmHistoryQuery, request: Request, who=Depends(user),
    ):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "vendor_alarm_history", None)
        unavailable = {"device_id": id, "available": False,
                       "reason": "adapter_feature_not_implemented", "entries": []}
        if not callable(reader):
            revalidate()
            return unavailable
        try:
            payload = await guarded_read(revalidate, reader, device.vendor_id, body)
        except SafetyError as error:
            revalidate()
            if str(error) == "adapter_feature_not_implemented":
                return unavailable
            raise
        try:
            result = VendorAlarmHistory.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_alarm_history") from None
        revalidate()
        if result.serial != device.vendor_id or result.query != body:
            raise SafetyError("vendor_device_identity_invalid")
        # Native page inspection has no incident, alert-ingestion, archive or
        # recovery side effect. Empty pages are not a canonical recovery event.
        result.received_at = utcnow()
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": True}

    @app.post("/api/devices/{id}/vendor-alarm-curve")
    async def vendor_alarm_curve(id: str, body: VendorAlarmCurveQuery, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "vendor_alarm_curve", None)
        if not callable(reader):
            revalidate()
            return {"device_id": id, "available": False}
        payload = await guarded_read(revalidate, reader, device.vendor_id, body)
        try:
            result = VendorAlarmCurve.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_alarm_curve") from None
        revalidate()
        if result.serial != device.vendor_id or result.reference != body.reference:
            raise SafetyError("vendor_device_identity_invalid")
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id, "available": True}

    @app.post("/api/devices/{id}/vendor-control-history")
    async def vendor_control_history(
        id: str, body: VendorControlHistoryQuery, request: Request, who=Depends(operator),
    ):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "vendor_control_history", None)
        if not callable(reader):
            revalidate()
            return {"device_id": id, "available": False,
                    "reason": "adapter_feature_not_implemented", "entries": []}
        payload = await guarded_read(revalidate, reader, device.vendor_id, body.page)
        try:
            result = VendorControlHistory.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_control_history") from None
        revalidate()
        if result.serial != device.vendor_id or result.page != body.page:
            raise SafetyError("vendor_device_identity_invalid")
        # No command correlation, raw payload persistence or history cache.
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "received_at": utcnow().isoformat()}

    @app.post("/api/devices/{id}/configuration-inspection")
    async def configuration_inspection(id: str, request: Request, who=Depends(user)):
        return await inspect_settings(id, request, who, requested=False)

    @app.post("/api/devices/{id}/configuration-read")
    async def configuration_read(id: str, request: Request, who=Depends(user)):
        return await inspect_settings(id, request, who, requested=True)

    async def inspect_settings(id, request, who, *, requested):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "request_configuration_read" if requested else "inspect_configuration", None)
        if not callable(reader):
            return {"available": False, "reason": "adapter_feature_not_implemented", "sections": []}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        # Validate even model instances again; model_copy(update=...) skips validation.
        if isinstance(payload, ConfigurationInspection):
            # Malformed native fields must not be copied into serializer warnings.
            payload = payload.model_dump(warnings=False)
        try:
            result = ConfigurationInspection.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_configuration_inspection") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        if result.source != ("VENDOR_REQUEST" if requested else "VENDOR_CACHE"):
            raise SafetyError("vendor_invalid_configuration_inspection")
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": any(section.state == "read" and section.settings for section in result.sections)}

    @app.post("/api/devices/{id}/operating-mode")
    async def operating_mode(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "operating_mode", None)
        if not callable(reader) or device.type not in getattr(adapter, "operating_mode_types", ()):
            return {"available": False, "reason": "adapter_feature_not_implemented"}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        try:
            result = OperatingModeReport.model_validate(
                payload.model_dump() if isinstance(payload, OperatingModeReport) else payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_operating_mode") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        if result.received_at > utcnow():
            raise SafetyError("vendor_invalid_operating_mode")
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": result.mode is not None,
                "receipt_valid_until": (result.received_at + timedelta(seconds=120)).isoformat()}

    @app.post("/api/devices/{id}/mode-settings")
    async def mode_settings(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "mode_settings", None)
        if not callable(reader) or device.type not in getattr(adapter, "mode_settings_types", ()):
            return {"available": False, "reason": "adapter_feature_not_implemented"}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        try:
            result = ModeSettingsReport.model_validate(
                payload.model_dump(warnings=False) if isinstance(payload, ModeSettingsReport) else payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_mode_settings") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        if result.received_at > utcnow():
            raise SafetyError("vendor_invalid_mode_settings")
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": bool(result.modes),
                "receipt_valid_until": (result.received_at + timedelta(seconds=120)).isoformat()}

    @app.post("/api/devices/{id}/configuration-catalogue")
    async def configuration_catalogue(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "configuration_catalogue", None)
        if not callable(reader):
            return {"available": False, "reason": "adapter_feature_not_implemented", "categories": []}
        payload = await guarded_read(revalidate, reader, device.vendor_id)
        if isinstance(payload, ConfigurationCatalogue):
            payload = payload.model_dump()
        try:
            result = ConfigurationCatalogue.model_validate(payload)
        except ValidationError:
            raise SafetyError("vendor_invalid_configuration_inspection") from None
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        return {**result.model_dump(mode="json", exclude={"serial"}), "device_id": id,
                "available": any(category.state == "read" for category in result.categories)}

    @app.get("/api/devices/{id}/report-context")
    async def read_device_report_context(id: str, request: Request, who=Depends(user)):
        with store.transaction():
            require_session_principal(store, request.cookies.get("solar_session"), who)
            return {"context": device_report_context(authorized_device(id, who))}

    @app.get("/api/devices/{id}/charts")
    async def device_charts(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "device_chart_catalog", None)
        if not callable(reader):
            return {"available": False, "groups": [], "reason": "adapter_feature_not_implemented"}
        result = DeviceChartCatalog.model_validate(await guarded_read(revalidate, reader, device.vendor_id))
        revalidate()
        if result.serial != device.vendor_id:
            raise SafetyError("vendor_device_identity_invalid")
        if result.refresh_interval_seconds is not None:
            config = store.get("integration", device.integration_id) or {}
            result.refresh_interval_seconds = max(
                result.refresh_interval_seconds, controller.collection_cadence(config)
            )
        return {**result.model_dump(exclude={"serial"}), "device_id": id, "available": bool(result.groups)}

    @app.post("/api/devices/{id}/charts")
    async def device_chart(id: str, body: DeviceChartQuery, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        adapter, revalidate = vendor_read_context(device, request, who)
        reader = getattr(adapter, "device_chart", None)
        if not callable(reader):
            raise SafetyError("adapter_feature_not_implemented")
        args = (device.vendor_id, body.group, body.day)
        if body.period != "day":
            args += (body.period,)
        payload = await guarded_read(revalidate, reader, *args)
        try:
            result = DeviceChart.model_validate(
                payload.model_dump(warnings=False) if isinstance(payload, DeviceChart) else payload
            )
        except ValidationError:
            raise SafetyError("vendor_invalid_device_chart") from None
        revalidate()
        if (result.serial != device.vendor_id or result.group != body.group
                or result.day != body.day or result.period != body.period):
            raise SafetyError("vendor_device_identity_invalid")
        return {**result.read_response(id), "source": "VENDOR_CLOUD", "context": device_report_context(device)}

    @app.post("/api/reports/device-operation")
    async def device_operation_report(body: OperationReportQuery, request: Request, who=Depends(user)):
        devices = [authorized_device(id, who) for id in body.device_ids]
        if (len({(device.site_id, device.integration_id) for device in devices}) != 1
                or len({device.vendor_id for device in devices}) != len(devices)):
            raise SafetyError("operation_report_same_plant_required")
        contexts = [vendor_read_context(device, request, who) for device in devices]
        adapter = contexts[0][0]
        reader = getattr(adapter, "device_operation_report", None)
        if not callable(reader) or any(other is not adapter for other, _ in contexts):
            raise SafetyError("adapter_feature_not_implemented")

        def check():
            for _, revalidate in contexts:
                revalidate()

        by_serial = {device.vendor_id: device for device in devices}
        payload = await guarded_read(check, reader, tuple(by_serial), body.day, body.interval_minutes)
        try:
            result = DeviceOperationReport.model_validate(
                payload.model_dump(warnings=False) if isinstance(payload, DeviceOperationReport) else payload
            )
        except ValidationError:
            raise SafetyError("vendor_invalid_device_chart") from None
        if ((body.day is not None and result.day != body.day) or result.interval_minutes != body.interval_minutes
                or any(chart.serial not in by_serial for chart in result.charts)):
            raise SafetyError("vendor_device_identity_invalid")
        check()
        return {
            "day": result.day, "interval_minutes": result.interval_minutes, "source": "VENDOR_CLOUD",
            "sample_policy": result.sample_policy,
            "charts": [
                {**chart.read_response(by_serial[chart.serial].id),
                 "context": device_report_context(by_serial[chart.serial])}
                for chart in result.charts
            ],
        }

    def vendor_binding(device):
        config = store.get("integration", device.integration_id)
        site = store.get("site", device.site_id)
        binding_id = entity_id(device.integration_id, "binding", device.vendor_id)
        binding = store.get("binding", binding_id)
        expected = {
            "id": binding_id,
            "device_id": device.id,
            "site_id": device.site_id,
            "integration_id": device.integration_id,
            "vendor_device_sn": device.vendor_id,
            "source": "VENDOR_CLOUD",
        }
        if (
            not binding
            or not binding.get("telemetry_enabled")
            or any(binding.get(key) != value for key, value in expected.items())
            or not config
            or not config.get("enabled")
            or config.get("vendor") != device.identity.vendor
            or not site
        ):
            raise SafetyError("vendor_read_binding_identity_mismatch")
        return binding_id, binding, config, site

    def device_report_context(device):
        with store.transaction():
            if device.metadata.get("discovery_missing"):
                raise SafetyError("vendor_read_binding_identity_mismatch")
            binding_id, _, _, _ = vendor_binding(device)
            revisions = store.object_revisions({
                "integration": [device.integration_id], "site": [device.site_id], "binding": [binding_id],
            })
            return digest([configuration_binding_digest(device), revisions])

    def vendor_read_context(device, request, who, *, allow_heartbeat=False):
        def device_scope(record):
            return record.model_dump(exclude={"last_seen", "online"}) if allow_heartbeat else record

        # An accepted read order can span a poll of this device. The scoped
        # revision still detects every identity/binding transition, including ABA.
        device_scope_before = device_scope(device)
        with store.transaction():
            if device_scope(authorized_device(device.id, who)) != device_scope_before:
                raise SafetyError("vendor_read_context_changed")
            binding_id, binding, config, site = vendor_binding(device)
            adapter = controller.adapter(device)
            device_revision = "device_read_identity" if allow_heartbeat else "device"
            revisions = store.object_revisions({
                "integration": [device.integration_id], "site": [device.site_id],
                "binding": [binding_id], device_revision: [device.id],
            })

        def revalidate():
            session = session_user(store, request.cookies.get("solar_session"))
            if not session:
                raise HTTPException(401, "authentication_required")
            current_user = session[0]
            current_device = authorized_device(device.id, current_user)
            if (
                current_user != who
                or store.object_revisions(revisions) != revisions
                or device_scope(current_device) != device_scope_before
                or store.get("integration", device.integration_id) != config
                or controller.adapters.get(device.integration_id) is not adapter
                or store.get("binding", binding_id) != binding
                or store.get("site", device.site_id) != site
            ):
                raise SafetyError("vendor_read_context_changed")

        return adapter, revalidate

    @app.post("/api/devices/{id}/alerts")
    async def alerts(id: str, request: Request, who=Depends(user)):
        device = authorized_device(id, who)
        if "alarms" not in controller.registry.describe(device.identity.vendor)["features"]:
            raise SafetyError("adapter_feature_not_implemented")
        adapter, revalidate = vendor_read_context(device, request, who)
        end = int(utcnow().timestamp())
        rows = await guarded_read(revalidate, adapter.alerts, device.vendor_id, end - 86400, end)
        revalidate()
        payload = {"source": "VENDOR_CLOUD", "received_at": utcnow().isoformat(), "native": redact(rows)}
        with store.transaction():
            revalidate()
            store.put("alerts", id, payload)
            payload["correlation"] = controller.collect_alarms(device, rows)
        return payload

    @app.get("/api/research")
    async def research(who=Depends(user)):
        return {
            "sources": data("source-registry.json"),
            "vendors": data("vendor-matrix.json"),
            "native": native_catalog(),
            "observed_ui": data("deye-observed-ui.json"),
        }

    @app.post("/api/plans")
    async def preview(body: Preview, request: Request, who=Depends(user)):
        return await controller.engine.preview(
            who, body.device_id, body.intent, body.parameters,
            revalidate=lambda: require_session_principal(store, request.cookies.get("solar_session"), who),
        )

    @app.post("/api/commands", status_code=202)
    async def confirm(body: Confirmation, request: Request, who=Depends(user)):
        token = request.cookies.get("solar_session")
        return await controller.engine.confirm(
            who, body.plan_id, body.digest, body.idempotency_key,
            execution_guard=lambda: require_session_principal(store, token, who),
        )

    @app.get("/api/commands")
    async def commands(who=Depends(user)):
        return redact([row for row in store.commands() if who.can_access(row["site_id"])])

    @app.get("/api/audit/{category}")
    async def audit(category: str, who=Depends(user)):
        if category not in ("control", "security"):
            raise HTTPException(404)
        if category == "security":
            await admin(who)
        rows = [
            row
            for row in store.audit_rows(category)
            if (category == "security" or (row["site_id"] and who.can_access(row["site_id"])))
        ]
        return {"entries": rows, "hash_chain_valid": store.verify_audit()}

    @app.get("/")
    async def index():
        return FileResponse(assets / "index.html")

    from .data_workspace import install_data_workspace

    install_data_workspace(app, controller, user, admin)
    from .streams import install_stream

    install_stream(app, controller, origins, hosts)
    install_workspaces(app, controller, user, admin, fleet_operations)
    install_deye_connection(app, controller, user, admin)
    install_goodwe_connection(app, controller, admin)
    install_incidents(app, controller, user)
    from .maintenance import install_maintenance

    install_maintenance(app, controller, user)
    from .schedule_planning import install_schedule_planning

    install_schedule_planning(app, controller, user)
    account_services = install_accounts(app, controller, admin)
    from .site_sharing import install_site_sharing

    install_site_sharing(app, controller, admin)
    install_management(app, controller, user, admin)
    install_agent(app, controller, user, admin)
    from .model_api import install_model_library

    install_model_library(app, controller, user)
    from .forecast_baseline import install_forecast_baseline

    install_forecast_baseline(app, controller, user)
    from .planning_configuration import install_planning_configuration

    install_planning_configuration(app, controller, user, admin)
    from .battery_health import install_battery_health
    install_battery_health(app, controller, user)
    from .tariff_engine import install_tariff_engine
    install_tariff_engine(app, controller, user)
    from .ems_optimizer import install_ems_optimizer
    install_ems_optimizer(app, controller, user)
    install_analytics(app, controller, user)
    from .analytics_api import install_semantic_analytics

    install_semantic_analytics(app, controller, user, fleet_operations)
    from .reports_api import install_reports

    install_reports(app, controller, operator, user)
    from .comparison_api import install_comparison

    install_comparison(app, controller, user)
    from .journal_api import install_journal_api

    install_journal_api(app, controller, user, admin)
    install_administration(app, controller, user, admin)
    from .map_settings import install_map_settings

    install_map_settings(app, controller, user, admin)
    from .admin_api import install_admin_api

    install_admin_api(app, controller, user, admin, account_services)
    from .phase_d_api import install_phase_d_apis

    install_phase_d_apis(app, controller, user, admin)
    runtime = install_runtime(app, controller, user)
    app.state.operations_runtime = runtime
    app.mount("/static", StaticFiles(directory=assets), name="static")
    return app
