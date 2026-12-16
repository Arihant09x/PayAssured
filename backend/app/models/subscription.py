"""Software/SaaS subscription ORM model."""

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    Enum as SAEnum,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.history import SubscriptionRenewalHistory


class Subscription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracked SaaS / software subscription with license utilization and renewal cycle."""

    __tablename__ = "subscriptions"

    subscription_name: Mapped[str] = mapped_column(String(200), nullable=False)
    service_provider: Mapped[str] = mapped_column(String(150), nullable=False)
    subscription_category: Mapped[SubscriptionCategory] = mapped_column(
        SAEnum(
            SubscriptionCategory,
            name="subscription_category_check",
            native_enum=False,
            create_constraint=True,
            length=100,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    subscription_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    billing_cycle: Mapped[BillingCycle] = mapped_column(
        SAEnum(
            BillingCycle,
            name="billing_cycle_check",
            native_enum=False,
            create_constraint=True,
            length=30,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    subscription_start_date: Mapped[date] = mapped_column(Date, nullable=False)
    next_renewal_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    total_licenses: Mapped[int] = mapped_column(Integer, nullable=False)
    used_licenses: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    subscription_status: Mapped[SubscriptionStatus] = mapped_column(
        SAEnum(
            SubscriptionStatus,
            name="subscription_status_check",
            native_enum=False,
            create_constraint=True,
            length=30,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=SubscriptionStatus.ACTIVE,
        server_default=SubscriptionStatus.ACTIVE.value,
    )
    auto_renewal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    renewal_history: Mapped[list["SubscriptionRenewalHistory"]] = relationship(
        "SubscriptionRenewalHistory",
        back_populates="subscription",
        cascade="all, delete-orphan",
        order_by="desc(SubscriptionRenewalHistory.renewed_at)",
    )

    __table_args__ = (
        UniqueConstraint("subscription_name", "service_provider", name="uq_subscription_name_provider"),
        CheckConstraint("subscription_cost > 0", name="ck_subscriptions_cost_positive"),
        CheckConstraint("total_licenses > 0", name="ck_subscriptions_total_licenses_positive"),
        CheckConstraint("used_licenses >= 0", name="ck_subscriptions_used_licenses_non_negative"),
        CheckConstraint("used_licenses <= total_licenses", name="ck_subscriptions_used_lte_total"),
        CheckConstraint(
            "(next_renewal_date IS NULL OR next_renewal_date >= subscription_start_date)",
            name="ck_subscriptions_renewal_after_start",
        ),
        Index("ix_subscriptions_category", "subscription_category"),
        Index("ix_subscriptions_billing_cycle", "billing_cycle"),
        Index("ix_subscriptions_status", "subscription_status"),
        Index("ix_subscriptions_next_renewal", "next_renewal_date"),
    )
