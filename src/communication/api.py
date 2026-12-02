"""FastAPI APIRouter exposing centralized AMG-DM Communication Layer HTTP endpoints."""

from functools import lru_cache
from typing import Any, Dict, Optional

from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from src.communication.communication_manager import CommunicationManager
from src.communication.message_models import CommunicationRequest, ResponseStatus


@lru_cache(maxsize=1)
def get_communication_manager() -> CommunicationManager:
    """Singleton shared CommunicationManager bound to repository FastAPI server."""
    return CommunicationManager()


def create_communication_router(manager: Optional[CommunicationManager] = None) -> APIRouter:
    """Create FastAPI router reusing the main AMG-DM server without launching a second backend."""
    router = APIRouter(tags=["Communication Layer"])

    def _mgr() -> CommunicationManager:
        return manager if manager is not None else get_communication_manager()

    @router.get("/api/health")
    def api_health() -> JSONResponse:
        m = _mgr()
        mods = m.registry.list_modules()
        return JSONResponse(
            {
                "status": "ok",
                "registered_modules": len(mods),
                "available_modules": sum(1 for x in mods if x.available),
                "schemas_loaded": len(m.validator.loaded_schema_names),
            }
        )

    @router.get("/api/modules")
    def api_modules() -> JSONResponse:
        m = _mgr()
        return JSONResponse({"modules": [mod.model_dump(mode="json") for mod in m.registry.list_modules()]})

    @router.post("/api/communication/request")
    def api_communication_request(payload: Dict[str, Any]) -> JSONResponse:
        m = _mgr()
        resp = m.send_request(payload)
        code = 200
        if resp.status == ResponseStatus.VALIDATION_ERROR:
            code = 422
        elif resp.status == ResponseStatus.UNAVAILABLE:
            code = 503
        elif resp.status == ResponseStatus.TIMEOUT:
            code = 504
        elif resp.status == ResponseStatus.ERROR:
            code = 404 if (resp.error and resp.error.code == "ERR_UNKNOWN_MODULE") else 500
        return JSONResponse(content=resp.model_dump(mode="json"), status_code=code)

    @router.get("/api/communication/events")
    def api_communication_events(
        event_type: Optional[str] = Query(None),
        limit: int = Query(100, ge=1, le=500),
    ) -> JSONResponse:
        m = _mgr()
        evts = m.event_bus.list_events(event_type=event_type, limit=limit)
        return JSONResponse({"count": len(evts), "events": [e.model_dump(mode="json") for e in evts]})

    @router.get("/api/communication/logs")
    def api_communication_logs(limit: int = Query(100, ge=1, le=500)) -> JSONResponse:
        m = _mgr()
        req_logs = m.logger.get_recent_request_logs(limit=limit)
        evt_logs = m.logger.get_recent_event_logs(limit=limit)
        return JSONResponse({"request_logs": req_logs, "event_logs": evt_logs})

    return router
