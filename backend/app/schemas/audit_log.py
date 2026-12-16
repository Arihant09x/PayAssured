"""Audit log Pydantic v2 schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from app.schemas.common import ORMBaseSchema


class AuditLogResponse(ORMBaseSchema):
    id: UUID
    actor_user_id: UUID | None
    actor_name: str | None = None
    action: str
    entity_type: str
    entity_id: str
    summary: str
    details: dict[str, Any] | None
    created_at: datetime
