"""IT hardware/infrastructure asset ORM model."""

import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, Date, DateTime, Enum as SAEnum, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import AssetCategory, AssetStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.employee import Employee
    from app.models.history import AssetAssignmentHistory


class Asset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Tracked enterprise IT asset with warranty, cost, and employee assignment."""

    __tablename__ = "assets"

    asset_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    asset_name: Mapped[str] = mapped_column(String(200), nullable=False)
    asset_category: Mapped[AssetCategory] = mapped_column(
        SAEnum(
            AssetCategory,
            name="asset_category_check",
            native_enum=False,
            create_constraint=True,
            length=50,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(150), nullable=False)
    serial_number: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    purchase_date: Mapped[date] = mapped_column(Date, nullable=False)
    purchase_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    warranty_expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    asset_status: Mapped[AssetStatus] = mapped_column(
        SAEnum(
            AssetStatus,
            name="asset_status_check",
            native_enum=False,
            create_constraint=True,
            length=30,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=AssetStatus.AVAILABLE,
        server_default=AssetStatus.AVAILABLE.value,
    )
    assigned_employee_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("employees.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    public_token_hash: Mapped[str | None] = mapped_column(String(64), nullable=True, unique=True)
    public_access_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    public_token_created_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    public_token_revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assigned_employee: Mapped["Employee | None"] = relationship(
        "Employee",
        back_populates="assigned_assets",
    )
    assignment_history: Mapped[list["AssetAssignmentHistory"]] = relationship(
        "AssetAssignmentHistory",
        back_populates="asset",
        cascade="all, delete-orphan",
        order_by="desc(AssetAssignmentHistory.assigned_at)",
    )

    __table_args__ = (
        CheckConstraint("purchase_price > 0", name="ck_assets_purchase_price_positive"),
        CheckConstraint(
            "(warranty_expiry_date IS NULL OR warranty_expiry_date >= purchase_date)",
            name="ck_assets_warranty_after_purchase",
        ),
        CheckConstraint(
            "(asset_status != 'assigned' OR assigned_employee_id IS NOT NULL)",
            name="ck_assets_assigned_requires_employee",
        ),
        Index("ix_assets_asset_code", "asset_code"),
        Index("ix_assets_category", "asset_category"),
        Index("ix_assets_status", "asset_status"),
        Index("ix_assets_warranty_expiry", "warranty_expiry_date"),
        Index("ix_assets_assigned_employee", "assigned_employee_id"),
    )
