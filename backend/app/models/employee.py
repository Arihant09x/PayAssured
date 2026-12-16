"""Employee directory ORM model."""

from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import EmploymentStatus
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.asset import Asset
    from app.models.history import AssetAssignmentHistory


class Employee(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Internal employee record eligible for IT asset assignment."""

    __tablename__ = "employees"

    employee_id: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    employee_name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    employment_status: Mapped[EmploymentStatus] = mapped_column(
        SAEnum(
            EmploymentStatus,
            name="employment_status_check",
            native_enum=False,
            create_constraint=True,
            length=30,
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=EmploymentStatus.ACTIVE,
        server_default=EmploymentStatus.ACTIVE.value,
    )

    assigned_assets: Mapped[list["Asset"]] = relationship(
        "Asset",
        back_populates="assigned_employee",
    )
    assignment_history: Mapped[list["AssetAssignmentHistory"]] = relationship(
        "AssetAssignmentHistory",
        back_populates="employee",
    )

    __table_args__ = (
        Index("ix_employees_employee_id", "employee_id"),
        Index("ix_employees_email", "email"),
        Index("ix_employees_department", "department"),
        Index("ix_employees_status", "employment_status"),
    )
