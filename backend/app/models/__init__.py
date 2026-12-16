"""ORM model registry exported for SQLAlchemy metadata and Alembic migrations."""

from app.core.database import Base
from app.models.asset import Asset
from app.models.audit_log import AuditLog
from app.models.employee import Employee
from app.models.enums import (
    AssetCategory,
    AssetStatus,
    BillingCycle,
    EmploymentStatus,
    NotificationType,
    SubscriptionCategory,
    SubscriptionStatus,
)
from app.models.history import AssetAssignmentHistory, SubscriptionRenewalHistory
from app.models.notification import Notification
from app.models.setting import OrganizationSetting
from app.models.subscription import Subscription
from app.models.user import RevokedToken, User

__all__ = [
    "Base",
    "User",
    "RevokedToken",
    "Employee",
    "Asset",
    "Subscription",
    "AssetAssignmentHistory",
    "SubscriptionRenewalHistory",
    "Notification",
    "AuditLog",
    "OrganizationSetting",
    "EmploymentStatus",
    "AssetStatus",
    "AssetCategory",
    "SubscriptionCategory",
    "BillingCycle",
    "SubscriptionStatus",
    "NotificationType",
]
