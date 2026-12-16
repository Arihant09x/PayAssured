"""Repositories for notifications, audit logs, and organization settings."""

from datetime import date
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.enums import NotificationType
from app.models.notification import Notification
from app.models.setting import OrganizationSetting
from app.models.user import User
from app.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Notification)

    def list_notifications(
        self,
        *,
        unread_only: bool = False,
        notification_type: NotificationType | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[Notification], int]:
        stmt = select(Notification)
        count_stmt = select(func.count(Notification.id))

        filters = []
        if unread_only:
            filters.append(Notification.is_read.is_(False))
        if notification_type:
            filters.append(Notification.notification_type == notification_type)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        items = list(
            self.db.execute(
                stmt.order_by(Notification.is_read.asc(), Notification.created_at.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def count_unread(self) -> int:
        stmt = select(func.count(Notification.id)).where(Notification.is_read.is_(False))
        return int(self.db.execute(stmt).scalar_one())

    def mark_all_read(self) -> int:
        result = self.db.execute(
            update(Notification).where(Notification.is_read.is_(False)).values(is_read=True)
        )
        return int(result.rowcount or 0)

    def exists_unread_for_entity(
        self,
        *,
        notification_type: NotificationType,
        related_asset_id: UUID | None = None,
        related_subscription_id: UUID | None = None,
        due_date: date | None = None,
    ) -> bool:
        stmt = select(Notification.id).where(
            Notification.notification_type == notification_type,
            Notification.is_read.is_(False),
        )
        if related_asset_id is not None:
            stmt = stmt.where(Notification.related_asset_id == related_asset_id)
        if related_subscription_id is not None:
            stmt = stmt.where(Notification.related_subscription_id == related_subscription_id)
        if due_date is not None:
            stmt = stmt.where(Notification.due_date == due_date)
        return self.db.execute(stmt.limit(1)).scalar_one_or_none() is not None


class AuditLogRepository(BaseRepository[AuditLog]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, AuditLog)

    def list_logs(
        self,
        *,
        entity_type: str | None = None,
        action: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[tuple[AuditLog, str | None]], int]:
        stmt = select(AuditLog, User.full_name).outerjoin(User, AuditLog.actor_user_id == User.id)
        count_stmt = select(func.count(AuditLog.id))

        filters = []
        if entity_type:
            filters.append(AuditLog.entity_type == entity_type)
        if action:
            filters.append(AuditLog.action == action)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        rows = self.db.execute(
            stmt.order_by(AuditLog.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [(row[0], row[1]) for row in rows], total


class SettingsRepository(BaseRepository[OrganizationSetting]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, OrganizationSetting)

    def get_singleton(self) -> OrganizationSetting | None:
        stmt = select(OrganizationSetting).order_by(OrganizationSetting.created_at.asc()).limit(1)
        return self.db.execute(stmt).scalar_one_or_none()
