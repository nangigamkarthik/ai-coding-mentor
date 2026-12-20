from fastapi import APIRouter, Depends, Response
import httpx
from sqlalchemy import text

from database.runtime import session_factory
from apps.api.app.core.config import Settings, get_settings
from apps.api.app.schemas.common import HealthResponse, HealthServiceStatus

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Service Health Check")
def get_health(response: Response, settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return health status of the CodeMentor AI API and core infrastructure dependencies."""
    services = HealthServiceStatus(database="in-memory", redis="disabled", qdrant="disabled")
    if settings.PERSISTENCE_ENABLED:
        try:
            with session_factory()() as session:
                session.execute(text("SELECT 1"))
            services.database = "operational"
        except Exception:
            services.database = "unavailable"
            response.status_code = 503
        if settings.REDIS_URL:
            try:
                from redis import Redis
                with Redis.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2) as redis:
                    redis.ping()
                services.redis = "operational"
            except Exception:
                services.redis = "unavailable"
        if settings.QDRANT_URL:
            try:
                httpx.get(settings.QDRANT_URL.rstrip("/") + "/readyz", timeout=2).raise_for_status()
                services.qdrant = "operational"
            except httpx.HTTPError:
                services.qdrant = "unavailable"
    return HealthResponse(
        status="degraded" if "unavailable" in services.model_dump().values() else "ok",
        version=settings.VERSION,
        environment=settings.ENVIRONMENT,
        services=services,
    )
