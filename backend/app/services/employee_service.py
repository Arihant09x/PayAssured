"""Employee directory business service."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.models.employee import Employee
from app.models.enums import EmploymentStatus
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.asset import AssetResponse
from app.schemas.common import PaginatedResponse
from app.schemas.employee import EmployeeCreate, EmployeeResponse, EmployeeUpdate
from app.services.audit_service import AuditService
from app.utils.exceptions import ConflictError, NotFoundError
from app.utils.finance import calculate_total_pages


class EmployeeService:
    """Manages employee records, sorting, assigned asset lookups, and offboarding integrity."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = EmployeeRepository(db)
        self.audit = AuditService(db)

    def list_employees(
        self,
        *,
        search: str | None = None,
        department: str | None = None,
        status: EmploymentStatus | None = None,
        sort_by: str = "employee_name",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[EmployeeResponse]:
        rows, total = self.repo.list_employees(
            search=search,
            department=department,
            status=status,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        items = [
            EmployeeResponse(
                id=emp.id,
                employee_id=emp.employee_id,
                employee_name=emp.employee_name,
                email=emp.email,
                department=emp.department,
                employment_status=emp.employment_status,
                assigned_asset_count=asset_count,
                created_at=emp.created_at,
                updated_at=emp.updated_at,
            )
            for emp, asset_count in rows
        ]
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=calculate_total_pages(total, page_size),
        )

    def get_employee(self, employee_uuid: UUID) -> EmployeeResponse:
        employee = self.repo.get_by_id(employee_uuid)
        if not employee:
            raise NotFoundError("Employee not found", error_code="EMPLOYEE_NOT_FOUND")
        asset_count = self.repo.get_assigned_asset_count(employee.id)
        return EmployeeResponse(
            id=employee.id,
            employee_id=employee.employee_id,
            employee_name=employee.employee_name,
            email=employee.email,
            department=employee.department,
            employment_status=employee.employment_status,
            assigned_asset_count=asset_count,
            created_at=employee.created_at,
            updated_at=employee.updated_at,
        )

    def get_employee_assets(self, employee_uuid: UUID) -> list[AssetResponse]:
        employee = self.repo.get_by_id(employee_uuid)
        if not employee:
            raise NotFoundError("Employee not found", error_code="EMPLOYEE_NOT_FOUND")
        assets = self.repo.list_assigned_assets(employee.id)
        return [AssetResponse.model_validate(asset) for asset in assets]

    def create_employee(self, payload: EmployeeCreate, actor_user_id: UUID | None) -> EmployeeResponse:
        code = payload.employee_id.strip()
        email = payload.email.lower().strip()
        if self.repo.get_by_employee_code(code):
            raise ConflictError(f"Employee ID '{code}' already exists", error_code="DUPLICATE_EMPLOYEE_ID")
        if self.repo.get_by_email(email):
            raise ConflictError(f"Employee email '{email}' already exists", error_code="DUPLICATE_EMAIL")

        employee = Employee(
            employee_id=code,
            employee_name=payload.employee_name.strip(),
            email=email,
            department=payload.department.strip(),
            employment_status=payload.employment_status,
        )
        self.repo.add(employee)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="create",
            entity_type="employee",
            entity_id=employee.id,
            summary=f"Created employee {employee.employee_id} ({employee.employee_name})",
        )
        self.db.commit()
        self.db.refresh(employee)
        return self.get_employee(employee.id)

    def update_employee(
        self,
        employee_uuid: UUID,
        payload: EmployeeUpdate,
        actor_user_id: UUID | None,
    ) -> EmployeeResponse:
        employee = self.repo.get_by_id(employee_uuid)
        if not employee:
            raise NotFoundError("Employee not found", error_code="EMPLOYEE_NOT_FOUND")

        updates = payload.model_dump(exclude_unset=True)
        if "email" in updates and updates["email"]:
            normalized_email = updates["email"].lower().strip()
            existing = self.repo.get_by_email(normalized_email)
            if existing and existing.id != employee.id:
                raise ConflictError(
                    f"Employee email '{normalized_email}' already exists",
                    error_code="DUPLICATE_EMAIL",
                )
            updates["email"] = normalized_email

        if updates.get("employment_status") == EmploymentStatus.OFFBOARDED:
            assigned_count = self.repo.get_assigned_asset_count(employee.id)
            if assigned_count > 0:
                raise ConflictError(
                    f"Cannot offboard employee while {assigned_count} asset(s) remain assigned",
                    error_code="EMPLOYEE_HAS_ASSIGNED_ASSETS",
                )

        for field, value in updates.items():
            setattr(employee, field, value.strip() if isinstance(value, str) else value)

        self.audit.record(
            actor_user_id=actor_user_id,
            action="update",
            entity_type="employee",
            entity_id=employee.id,
            summary=f"Updated employee {employee.employee_id}",
            details={"updated_fields": list(updates.keys())},
        )
        self.db.commit()
        return self.get_employee(employee.id)
