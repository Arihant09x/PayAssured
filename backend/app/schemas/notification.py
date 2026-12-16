"""Notification Pydantic v2 schemas."""

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel

from app.models.enums import NotificationType
from app.schemas.common import ORMBaseSchema


class NotificationResponse(ORMBaseSchema):
    id: UUID
    notification_type: NotificationType
    title: str
    description: str
    related_asset_id: UUID | None
    related_subscription_id: UUID | None
    due_date: date | None
    is_read: bool
    created_at: datetime


class NotificationSyncResponse(BaseModel):
    created_count: int
    unread_count: int
