"""Asset and assignment history repository with row-level locking."""

from datetime import date
from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.asset import Asset
from app.models.enums import AssetCategory, AssetStatus
from app.models.history import AssetAssignmentHistory
from app.repositories.base import BaseRepository

_ASSET_SORT_COLUMNS = {
    "purchase_price": Asset.purchase_price,
    "purchase_date": Asset.purchase_date,
    "asset_code": Asset.asset_code,
    "created_at": Asset.created_at,
}


class AssetRepository(BaseRepository[Asset]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Asset)

    def get_by_id_with_employee(self, asset_id: UUID) -> Asset | None:
        stmt = select(Asset).options(joinedload(Asset.assigned_employee)).where(Asset.id == asset_id)
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_id_for_update(self, asset_id: UUID) -> Asset | None:
        """Acquire a PostgreSQL row-level lock (SELECT ... FOR UPDATE) on the asset."""
        stmt = select(Asset).where(Asset.id == asset_id).with_for_update()
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_code(self, asset_code: str) -> Asset | None:
        stmt = select(Asset).where(Asset.asset_code == asset_code.strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_serial(self, serial_number: str) -> Asset | None:
        stmt = select(Asset).where(Asset.serial_number == serial_number.strip())
        return self.db.execute(stmt).scalar_one_or_none()

    def list_assets(
        self,
        *,
        search: str | None = None,
        category: AssetCategory | None = None,
        status: AssetStatus | None = None,
        assigned_employee_id: UUID | None = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Asset], int]:
        stmt = select(Asset).options(joinedload(Asset.assigned_employee))
        count_stmt = select(func.count(Asset.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Asset.asset_code.ilike(term),
                    Asset.asset_name.ilike(term),
                    Asset.brand.ilike(term),
                    Asset.model.ilike(term),
                    Asset.serial_number.ilike(term),
                )
            )
        if category:
            filters.append(Asset.asset_category == category)
        if status:
            filters.append(Asset.asset_status == status)
        if assigned_employee_id:
            filters.append(Asset.assigned_employee_id == assigned_employee_id)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_col = _ASSET_SORT_COLUMNS.get(sort_by, Asset.created_at)
        order_expr = desc(sort_col) if sort_order.lower() == "desc" else asc(sort_col)

        total = int(self.db.execute(count_stmt).scalar_one())
        items = list(
            self.db.execute(
                stmt.order_by(order_expr)
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def list_all_with_employee(self) -> list[Asset]:
        stmt = (
            select(Asset)
            .options(joinedload(Asset.assigned_employee))
            .order_by(Asset.asset_code.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_by_status(self, status: AssetStatus) -> list[Asset]:
        stmt = (
            select(Asset)
            .options(joinedload(Asset.assigned_employee))
            .where(Asset.asset_status == status)
            .order_by(Asset.asset_code.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_open_assignment(self, asset_id: UUID) -> AssetAssignmentHistory | None:
        stmt = (
            select(AssetAssignmentHistory)
            .where(
                AssetAssignmentHistory.asset_id == asset_id,
                AssetAssignmentHistory.unassigned_at.is_(None),
            )
            .order_by(AssetAssignmentHistory.assigned_at.desc())
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def list_assignment_history(self, asset_id: UUID) -> list[AssetAssignmentHistory]:
        stmt = (
            select(AssetAssignmentHistory)
            .options(
                joinedload(AssetAssignmentHistory.employee),
                joinedload(AssetAssignmentHistory.performed_by_user),
            )
            .where(AssetAssignmentHistory.asset_id == asset_id)
            .order_by(AssetAssignmentHistory.assigned_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_expiring_warranties(self, from_date: date, to_date: date) -> list[Asset]:
        stmt = (
            select(Asset)
            .options(joinedload(Asset.assigned_employee))
            .where(
                Asset.warranty_expiry_date.is_not(None),
                Asset.warranty_expiry_date >= from_date,
                Asset.warranty_expiry_date <= to_date,
                Asset.asset_status != AssetStatus.RETIRED,
            )
            .order_by(Asset.warranty_expiry_date.asc())
        )
        return list(self.db.execute(stmt).scalars().all())
