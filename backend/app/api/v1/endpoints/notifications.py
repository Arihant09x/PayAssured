"""Notifications and alert synchronization endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import NotificationType
from app.models.user import User
from app.schemas.common import ApiResponse, MessagePayload, PaginatedResponse
from app.schemas.notification import NotificationResponse, NotificationSyncResponse
from app.services.notification_service import NotificationService

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=ApiResponse[PaginatedResponse[NotificationResponse]])
def list_notifications(
    unread_only: bool = Query(default=False),
    notification_type: NotificationType | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[PaginatedResponse[NotificationResponse]]:
    result = NotificationService(db).list_notifications(
        unread_only=unread_only,
        notification_type=notification_type,
        page=page,
        page_size=page_size,
    )
    return ApiResponse(message="Notifications retrieved successfully", data=result)


@router.post("/sync", response_model=ApiResponse[NotificationSyncResponse])
def sync_notifications(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> ApiResponse[NotificationSyncResponse]:
    result = NotificationService(db).sync_alerts()
    return ApiResponse(message="Notifications synchronized successfully", data=result)


@router.patch("/{notification_id}/read", response_model=ApiResponse[NotificationResponse])
def mark_notification_read(
    notification_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[NotificationResponse]:
    notification = NotificationService(db).mark_read(notification_id)
    return ApiResponse(message="Notification marked as read", data=notification)


@router.post("/read-all", response_model=ApiResponse[MessagePayload])
def mark_all_notifications_read(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[MessagePayload]:
    updated = NotificationService(db).mark_all_read()
    return ApiResponse(
        message="All notifications marked as read",
        data=MessagePayload(detail=f"Marked {updated} notification(s) as read"),
    )
