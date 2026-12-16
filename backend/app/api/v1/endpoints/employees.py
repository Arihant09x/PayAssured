"""Employee directory API endpoints."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import EmploymentStatus
from app.models.user import User
from app.schemas.asset import AssetResponse
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.employee import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.services.employee_service import EmployeeService

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.get("", response_model=ApiResponse[PaginatedResponse[EmployeeResponse]])
def list_employees(
    search: str | None = Query(default=None, max_length=100),
    department: str | None = Query(default=None, max_length=100),
    status_filter: EmploymentStatus | None = Query(default=None, alias="status"),
    sort_by: Literal["employee_name", "employee_id", "department", "created_at"] = Query(
        default="employee_name"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[PaginatedResponse[EmployeeResponse]]:
    result = EmployeeService(db).list_employees(
        search=search,
        department=department,
        status=status_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return ApiResponse(message="Employees retrieved successfully", data=result)


@router.get("/{employee_id}", response_model=ApiResponse[EmployeeResponse])
def get_employee(
    employee_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[EmployeeResponse]:
    return ApiResponse(
        message="Employee retrieved successfully",
        data=EmployeeService(db).get_employee(employee_id),
    )


@router.get("/{employee_id}/assets", response_model=ApiResponse[list[AssetResponse]])
def get_employee_assets(
    employee_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[AssetResponse]]:
    return ApiResponse(
        message="Employee assigned assets retrieved successfully",
        data=EmployeeService(db).get_employee_assets(employee_id),
    )


@router.post("", response_model=ApiResponse[EmployeeResponse], status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[EmployeeResponse]:
    employee = EmployeeService(db).create_employee(payload, actor_user_id=current_user.id)
    return ApiResponse(message="Employee created successfully", data=employee)


@router.patch("/{employee_id}", response_model=ApiResponse[EmployeeResponse])
def update_employee(
    employee_id: UUID,
    payload: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[EmployeeResponse]:
    employee = EmployeeService(db).update_employee(employee_id, payload, actor_user_id=current_user.id)
    return ApiResponse(message="Employee updated successfully", data=employee)
