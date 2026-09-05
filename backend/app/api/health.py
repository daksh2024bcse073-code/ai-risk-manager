"""Health check endpoint.

Used by the frontend, load balancers, and Docker healthchecks to verify
the API process is up and reachable. In later phases this can be
extended to also check DB connectivity and model-load status.
"""

from datetime import datetime, timezone

from fastapi import APIRouter

from app import __version__
from app.core.config import get_settings

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": __version__,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
