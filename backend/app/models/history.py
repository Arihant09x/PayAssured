"""History tracking ORM models for asset assignments and subscription renewals."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, Text, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.mixins import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.employee import Employee
    from app.models.subscription import Subscription
    from app.models.user import User


class AssetAssignmentHistory(UUIDPrimaryKeyMixin, Base):
    """Immutable-style timeline of asset custody changes."""

    __tablename__ = "asset_assignment_history"

    asset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("assets.id", ondelete="CASCADE"),
        nullable=False,
    )
    employee_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("employees.id", ondelete="RESTRICT"),
        nullable=False,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    unassigned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    performed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    asset: Mapped["Asset"] = relationship("Asset", back_populates="assignment_history")
    employee: Mapped["Employee"] = relationship("Employee", back_populates="assignment_history")
    performed_by_user: Mapped["User | None"] = relationship("User")

    __table_args__ = (
        Index("ix_asset_assign_hist_asset_id", "asset_id"),
        Index("ix_asset_assign_hist_employee_id", "employee_id"),
        Index("ix_asset_assign_hist_assigned_at", "assigned_at"),
    )


class SubscriptionRenewalHistory(UUIDPrimaryKeyMixin, Base):
    """Historical record of subscription renewals and cost changes."""

    __tablename__ = "subscription_renewal_history"

    subscription_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("subscriptions.id", ondelete="CASCADE"),
        nullable=False,
    )
    previous_renewal_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    new_renewal_date: Mapped[date] = mapped_column(Date, nullable=False)
    previous_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    new_cost: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    renewed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    performed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    subscription: Mapped["Subscription"] = relationship("Subscription", back_populates="renewal_history")
    performed_by_user: Mapped["User | None"] = relationship("User")

    __table_args__ = (
        CheckConstraint("previous_cost >= 0", name="ck_sub_renewal_prev_cost_non_negative"),
        CheckConstraint("new_cost >= 0", name="ck_sub_renewal_new_cost_non_negative"),
        Index("ix_sub_renewal_hist_subscription_id", "subscription_id"),
        Index("ix_sub_renewal_hist_renewed_at", "renewed_at"),
    )
