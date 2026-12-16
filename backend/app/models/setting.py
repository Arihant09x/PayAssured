"""Organization-wide configuration and budget settings ORM model."""

import uuid
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class OrganizationSetting(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Singleton organization settings including monthly IT budget and alert thresholds."""

    __tablename__ = "settings"

    organization_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        default="PayAssured",
        server_default="PayAssured",
    )
    currency_code: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        default="INR",
        server_default="INR",
    )
    monthly_tech_budget: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("500000.00"),
        server_default="500000.00",
    )
    warranty_alert_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        server_default="30",
    )
    renewal_alert_days: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=30,
        server_default="30",
    )
    low_utilization_threshold_pct: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=50,
        server_default="50",
    )
    updated_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint("monthly_tech_budget >= 0", name="ck_settings_budget_non_negative"),
        CheckConstraint("warranty_alert_days >= 1", name="ck_settings_warranty_days_positive"),
        CheckConstraint("renewal_alert_days >= 1", name="ck_settings_renewal_days_positive"),
        CheckConstraint(
            "low_utilization_threshold_pct BETWEEN 1 AND 100",
            name="ck_settings_low_util_pct_range",
        ),
    )
