"""API v1 router aggregating all feature endpoints."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    assets,
    audit_logs,
    auth,
    dashboard,
    employees,
    health,
    notifications,
    reports,
    settings,
    subscriptions,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(employees.router)
api_v1_router.include_router(assets.public_router)
api_v1_router.include_router(assets.router)
api_v1_router.include_router(subscriptions.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(audit_logs.router)
api_v1_router.include_router(settings.router)
