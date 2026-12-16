"""Audit trail query endpoint."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import require_roles
from app.models.user import User
from app.schemas.audit_log import AuditLogResponse
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services.audit_service import AuditService

router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])


@router.get("", response_model=ApiResponse[PaginatedResponse[AuditLogResponse]])
def list_audit_logs(
    entity_type: str | None = Query(default=None, max_length=100),
    action: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> ApiResponse[PaginatedResponse[AuditLogResponse]]:
    logs = AuditService(db).list_logs(
        entity_type=entity_type,
        action=action,
        page=page,
        page_size=page_size,
    )
    return ApiResponse(message="Audit logs retrieved successfully", data=logs)
