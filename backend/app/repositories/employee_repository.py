"""Employee repository with filtering, sorting, and asset lookups."""

from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.asset import Asset
from app.models.employee import Employee
from app.models.enums import EmploymentStatus
from app.repositories.base import BaseRepository

_EMPLOYEE_SORT_COLUMNS = {
    "employee_name": Employee.employee_name,
    "employee_id": Employee.employee_id,
    "department": Employee.department,
    "created_at": Employee.created_at,
}


class EmployeeRepository(BaseRepository[Employee]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Employee)

    def get_by_employee_code(self, employee_id: str) -> Employee | None:
        stmt = select(Employee).where(Employee.employee_id == employee_id.strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_email(self, email: str) -> Employee | None:
        stmt = select(Employee).where(Employee.email == email.lower().strip())
        return self.db.execute(stmt).scalar_one_or_none()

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
    ) -> tuple[list[tuple[Employee, int]], int]:
        asset_count_subq = (
            select(
                Asset.assigned_employee_id.label("emp_id"),
                func.count(Asset.id).label("asset_count"),
            )
            .where(Asset.assigned_employee_id.is_not(None))
            .group_by(Asset.assigned_employee_id)
            .subquery()
        )

        stmt = (
            select(Employee, func.coalesce(asset_count_subq.c.asset_count, 0))
            .outerjoin(asset_count_subq, Employee.id == asset_count_subq.c.emp_id)
        )
        count_stmt = select(func.count(Employee.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Employee.employee_id.ilike(term),
                    Employee.employee_name.ilike(term),
                    Employee.email.ilike(term),
                )
            )
        if department:
            filters.append(Employee.department == department)
        if status:
            filters.append(Employee.employment_status == status)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_col = _EMPLOYEE_SORT_COLUMNS.get(sort_by, Employee.employee_name)
        order_expr = desc(sort_col) if sort_order.lower() == "desc" else asc(sort_col)

        total = int(self.db.execute(count_stmt).scalar_one())
        rows = self.db.execute(
            stmt.order_by(order_expr)
            .offset((page - 1) * page_size)
            .limit(page_size)
        ).all()
        return [(row[0], int(row[1])) for row in rows], total

    def list_all(self) -> list[Employee]:
        stmt = select(Employee).order_by(Employee.employee_id.asc())
        return list(self.db.execute(stmt).scalars().all())

    def get_assigned_asset_count(self, employee_uuid: UUID) -> int:
        stmt = select(func.count(Asset.id)).where(Asset.assigned_employee_id == employee_uuid)
        return int(self.db.execute(stmt).scalar_one())

    def list_assigned_assets(self, employee_uuid: UUID) -> list[Asset]:
        stmt = (
            select(Asset)
            .options(joinedload(Asset.assigned_employee))
            .where(Asset.assigned_employee_id == employee_uuid)
            .order_by(Asset.asset_code.asc())
        )
        return list(self.db.execute(stmt).scalars().all())
