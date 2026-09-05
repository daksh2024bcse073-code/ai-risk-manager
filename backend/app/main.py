"""
AI Risk Manager — FastAPI application entrypoint.

Phase 1 added app bootstrap, CORS, and a working `/health` endpoint.
Phase 2 adds the database-backed CRUD routers: customers, transactions,
and alerts.

Later phases will register additional routers here:
    - app.api.analytics
    - app.api.model
    - app.api.fraud_rings
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.alerts import router as alerts_router
from app.api.customers import router as customers_router
from app.api.health import router as health_router
from app.api.transactions import router as transactions_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="Fraud & chargeback risk detection platform for merchants.",
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check is unprefixed (`/health`) for simple infra probing.
app.include_router(health_router)

app.include_router(customers_router, prefix=settings.api_v1_prefix)
app.include_router(transactions_router, prefix=settings.api_v1_prefix)
app.include_router(alerts_router, prefix=settings.api_v1_prefix)


@app.get("/")
def root() -> dict:
    return {
        "message": f"{settings.app_name} API",
        "docs": "/docs",
        "health": "/health",
    }
