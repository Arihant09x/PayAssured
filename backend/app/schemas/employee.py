"""Employee Pydantic v2 schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.enums import EmploymentStatus
from app.schemas.common import ORMBaseSchema


class EmployeeBase(BaseModel):
    employee_id: str = Field(..., min_length=2, max_length=50)
    employee_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    department: str = Field(..., min_length=2, max_length=100)
    employment_status: EmploymentStatus = EmploymentStatus.ACTIVE


class EmployeeCreate(EmployeeBase):
    pass


class EmployeeUpdate(BaseModel):
    employee_name: str | None = Field(default=None, min_length=2, max_length=150)
    email: EmailStr | None = None
    department: str | None = Field(default=None, min_length=2, max_length=100)
    employment_status: EmploymentStatus | None = None


class EmployeeResponse(EmployeeBase, ORMBaseSchema):
    id: UUID
    assigned_asset_count: int = 0
    created_at: datetime
    updated_at: datetime
