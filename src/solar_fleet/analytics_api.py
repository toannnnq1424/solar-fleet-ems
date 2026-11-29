"""Authenticated site-scoped API for local data history and semantic assistance."""
from fastapi import Depends, HTTPException, Request
from pydantic import ValidationError

from .analytics_assistant import AssistantQuery, answer
from .archive_capacity import CapacityChange, capacity_status, change_capacity
from .domain import Role, utcnow
from .security import require_session_principal
from .semantic_analytics import AnalyticsQuery, AnalyticsService
from .station_history import StationHistory
from .station_history_contract import StationEnergyPeriod, StationHistoryQuery


def install_semantic_analytics(app, controller, user, fleet_operations):
    service = AnalyticsService(controller.store)
    station_history = StationHistory(controller.store)
    history_fetch = controller.station_reads

    def capacity_admin(request, who):
        require_session_principal(controller.store, request.cookies.get('solar_session'), who)
        if who.role != Role.ADMIN or '*' not in who.site_ids:
            raise HTTPException(403, 'global_admin_required')

    @app.get('/api/archive/capacity')
    def archive_capacity(request: Request, who=Depends(user)):
        with controller.store.lock:
            capacity_admin(request, who)
            return capacity_status(controller.store)

    @app.post('/api/archive/capacity')
    def update_archive_capacity(body: CapacityChange, request: Request, who=Depends(user)):
        with controller.store.lock:
            capacity_admin(request, who)
            return change_capacity(controller.store, body, who.id)

    def check(site_id, who, request):
        require_session_principal(controller.store, request.cookies.get("solar_session"), who)
        if not who.can_access(site_id):
            raise HTTPException(403, "site_access_denied")
        if not controller.store.get("site", site_id):
            raise HTTPException(404, "site_not_found")

    @app.get("/api/sites/{site_id}/analytics/status")
    def status(site_id: str, request: Request, who=Depends(user)):
        check(site_id, who, request)
        result = service.status(site_id, who)
        check(site_id, who, request)
        return result

    @app.get('/api/sites/{site_id}/station-history')
    def history(site_id: str, request: Request, day: str | None = None, who=Depends(user)):
        # SQLite reads and bounded payload decompression are synchronous work.
        # Run in FastAPI's worker pool, not on the live-feed event loop.
        check(site_id, who, request)
        result = station_history.read(site_id, who, day)
        check(site_id, who, request)
        return {**result, **history_fetch.capability(site_id, who)}

    @app.post('/api/sites/{site_id}/station-history/fetch')
    async def fetch_station_history(site_id: str, body: StationHistoryQuery, request: Request, who=Depends(user)):
        check(site_id, who, request)
        return await history_fetch.fetch(site_id, body.day, who, request)

    @app.get("/api/sites/{site_id}/station-energy-period")
    def station_energy_report(site_id: str, request: Request, who=Depends(user)):
        check(site_id, who, request)
        report = fleet_operations.monitoring_station_report(site_id, utcnow())
        context = history_fetch.energy_context(site_id, report, who)
        check(site_id, who, request)
        if report:
            report = {field: report[field] for field in ("daily_energy", "periods", "calendar_day", "source_clock",
                       "source_timezone", "received_at") if field in report}
        return {"vendor_report": report, "context": context.signature if context else None,
                "fetch_available": bool(context and context.available)}

    @app.post("/api/sites/{site_id}/station-energy-period")
    async def fetch_station_energy_period(
        site_id: str, body: StationEnergyPeriod, request: Request, monitoring: bool = False, who=Depends(user),
    ):
        check(site_id, who, request)
        return await history_fetch.fetch_energy(site_id, body, who, request, monitoring=monitoring)

    @app.get('/api/sites/{site_id}/tariff-curve')
    def tariff_curve(site_id: str, request: Request, day: str | None = None, who=Depends(user)):
        check(site_id, who, request)
        try:
            result = history_fetch.tariffs(site_id, day, who)
        except ValidationError:
            raise HTTPException(422, 'request_validation_failed') from None
        check(site_id, who, request)
        return result

    @app.post('/api/sites/{site_id}/tariff-curve/fetch')
    async def fetch_tariff_curve(site_id: str, body: StationHistoryQuery, request: Request, who=Depends(user)):
        check(site_id, who, request)
        return await history_fetch.fetch(site_id, body.day, who, request, tariffs=True)

    @app.post("/api/sites/{site_id}/analytics/query")
    def query(site_id: str, body: AnalyticsQuery, request: Request, who=Depends(user)):
        check(site_id, who, request)
        result = service.query(site_id, who, body)
        check(site_id, who, request)
        return result

    @app.post("/api/sites/{site_id}/analytics/assistant")
    def assistant(site_id: str, body: AssistantQuery, request: Request, who=Depends(user)):
        check(site_id, who, request)
        try:
            result = answer(service, site_id, who, body)
            check(site_id, who, request)
            return result
        except ValidationError:
            raise HTTPException(422, "request_validation_failed") from None
