"""Audit logging service for enterprise change traceability."""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.repositories.governance_repository import AuditLogRepository
from app.schemas.audit_log import AuditLogResponse
from app.schemas.common import PaginatedResponse
from app.utils.finance import calculate_total_pages


class AuditService:
    """Records and queries immutable audit trail entries."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditLogRepository(db)

    def record(
        self,
        *,
        actor_user_id: UUID | None,
        action: str,
        entity_type: str,
        entity_id: str | UUID,
        summary: str,
        details: dict[str, Any] | None = None,
    ) -> AuditLog:
        """Append an audit log record inside the caller's active transaction."""
        entry = AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id),
            summary=summary,
            details=details,
        )
        return self.repo.add(entry)

    def list_logs(
        self,
        *,
        entity_type: str | None = None,
        action: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> PaginatedResponse[AuditLogResponse]:
        rows, total = self.repo.list_logs(
            entity_type=entity_type,
            action=action,
            page=page,
            page_size=page_size,
        )
        items = [
            AuditLogResponse(
                id=log.id,
                actor_user_id=log.actor_user_id,
                actor_name=actor_name,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                summary=log.summary,
                details=log.details,
                created_at=log.created_at,
            )
            for log, actor_name in rows
        ]
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=calculate_total_pages(total, page_size),
        )
