"""Health check endpoints for container orchestration and database monitoring."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import check_database_connectivity, get_db
from app.schemas.common import ApiResponse
from app.utils.exceptions import DomainError

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("", response_model=ApiResponse[dict[str, str]])
def health_check() -> ApiResponse[dict[str, str]]:
    settings = get_settings()
    return ApiResponse(
        message="Service is healthy",
        data={
            "status": "ok",
            "service": settings.app_name,
            "environment": settings.app_env,
        },
    )


@router.get("/db", response_model=ApiResponse[dict[str, str]])
def database_health_check(db: Session = Depends(get_db)) -> ApiResponse[dict[str, str]]:
    try:
        ok = check_database_connectivity(db)
    except Exception as exc:
        raise DomainError(
            "Database connectivity check failed",
            status_code=503,
            error_code="DATABASE_UNAVAILABLE",
        ) from exc
    if not ok:
        raise DomainError(
            "Database returned unexpected probe result",
            status_code=503,
            error_code="DATABASE_UNAVAILABLE",
        )
    return ApiResponse(
        message="Database connection verified",
        data={"status": "ok", "database": "connected"},
    )
