"""IT Asset lifecycle, QR generation, and locked transactional assignment service."""

import io
import hashlib
import secrets
from datetime import UTC, datetime
from uuid import UUID

import segno
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.asset import Asset
from app.models.enums import AssetCategory, AssetStatus, EmploymentStatus
from app.models.history import AssetAssignmentHistory
from app.repositories.asset_repository import AssetRepository
from app.repositories.employee_repository import EmployeeRepository
from app.schemas.asset import (
    AssetAssignmentHistoryResponse,
    AssetAssignRequest,
    AssetCreate,
    AssetResponse,
    AssetUnassignRequest,
    AssetUpdate,
)
from app.schemas.common import PaginatedResponse
from app.services.audit_service import AuditService
from app.utils.exceptions import ConflictError, DomainError, NotFoundError
from app.utils.finance import calculate_total_pages


class AssetService:
    """Manages IT assets, row-locked custody assignments, QR codes, and assignment history."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.assets = AssetRepository(db)
        self.employees = EmployeeRepository(db)
        self.audit = AuditService(db)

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
    ) -> PaginatedResponse[AssetResponse]:
        items, total = self.assets.list_assets(
            search=search,
            category=category,
            status=status,
            assigned_employee_id=assigned_employee_id,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse(
            items=[AssetResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=calculate_total_pages(total, page_size),
        )

    def get_asset(self, asset_id: UUID) -> AssetResponse:
        asset = self.assets.get_by_id_with_employee(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")
        return AssetResponse.model_validate(asset)

    def create_asset(self, payload: AssetCreate, actor_user_id: UUID | None) -> AssetResponse:
        code = payload.asset_code.strip()
        serial = payload.serial_number.strip()
        if self.assets.get_by_code(code):
            raise ConflictError(f"Asset code '{code}' already exists", error_code="DUPLICATE_ASSET_CODE")
        if self.assets.get_by_serial(serial):
            raise ConflictError(
                f"Serial number '{serial}' already exists",
                error_code="DUPLICATE_SERIAL_NUMBER",
            )
        if payload.asset_status != AssetStatus.AVAILABLE:
            raise DomainError(
                "Newly created assets must start in 'available' status",
                status_code=400,
                error_code="INVALID_INITIAL_ASSET_STATUS",
            )

        asset = Asset(
            asset_code=code,
            asset_name=payload.asset_name.strip(),
            asset_category=payload.asset_category,
            brand=payload.brand.strip(),
            model=payload.model.strip(),
            serial_number=serial,
            purchase_date=payload.purchase_date,
            purchase_price=payload.purchase_price,
            warranty_expiry_date=payload.warranty_expiry_date,
            asset_status=AssetStatus.AVAILABLE,
            assigned_employee_id=None,
            notes=payload.notes,
        )
        self.assets.add(asset)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="create",
            entity_type="asset",
            entity_id=asset.id,
            summary=f"Registered asset {asset.asset_code} ({asset.asset_name})",
        )
        self.db.commit()
        return self.get_asset(asset.id)

    def update_asset(
        self,
        asset_id: UUID,
        payload: AssetUpdate,
        actor_user_id: UUID | None,
    ) -> AssetResponse:
        asset = self.assets.get_by_id_for_update(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")

        updates = payload.model_dump(exclude_unset=True)
        effective_purchase = updates.get("purchase_date", asset.purchase_date)
        effective_warranty = updates.get("warranty_expiry_date", asset.warranty_expiry_date)
        if effective_warranty is not None and effective_warranty < effective_purchase:
            raise DomainError(
                "warranty_expiry_date cannot precede purchase_date",
                status_code=422,
                error_code="INVALID_WARRANTY_DATE",
            )

        new_status = updates.get("asset_status")
        if new_status is not None and new_status != asset.asset_status:
            if new_status == AssetStatus.ASSIGNED and not asset.assigned_employee_id:
                raise DomainError(
                    "Use POST /assets/{id}/assign to assign an asset to an employee",
                    status_code=400,
                    error_code="INVALID_STATUS_TRANSITION",
                )
            if new_status != AssetStatus.ASSIGNED and asset.assigned_employee_id:
                raise DomainError(
                    "Unassign the asset before changing status away from 'assigned'",
                    status_code=400,
                    error_code="ASSET_CURRENTLY_ASSIGNED",
                )

        for field, value in updates.items():
            setattr(asset, field, value.strip() if isinstance(value, str) else value)

        self.audit.record(
            actor_user_id=actor_user_id,
            action="update",
            entity_type="asset",
            entity_id=asset.id,
            summary=f"Updated asset {asset.asset_code}",
            details={"updated_fields": list(updates.keys())},
        )
        self.db.commit()
        return self.get_asset(asset.id)

    def assign_asset(
        self,
        asset_id: UUID,
        payload: AssetAssignRequest,
        actor_user_id: UUID | None,
    ) -> AssetResponse:
        """Atomically assign an available asset using SELECT ... FOR UPDATE row locking."""
        asset = self.assets.get_by_id_for_update(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")
        if asset.assigned_employee_id is not None or asset.asset_status == AssetStatus.ASSIGNED:
            raise ConflictError("Asset is already assigned", error_code="ASSET_ALREADY_ASSIGNED")
        if asset.asset_status == AssetStatus.RETIRED:
            raise ConflictError("Retired assets cannot be assigned", error_code="ASSET_RETIRED")
        if asset.asset_status == AssetStatus.UNDER_MAINTENANCE:
            raise ConflictError(
                "Assets under maintenance cannot be assigned",
                error_code="ASSET_UNDER_MAINTENANCE",
            )
        if asset.asset_status != AssetStatus.AVAILABLE:
            raise ConflictError(
                "Only available assets can be assigned",
                error_code="ASSET_NOT_AVAILABLE",
            )

        employee = self.employees.get_by_id(payload.employee_id)
        if not employee:
            raise NotFoundError("Employee not found", error_code="EMPLOYEE_NOT_FOUND")
        if employee.employment_status != EmploymentStatus.ACTIVE:
            raise DomainError(
                f"Cannot assign asset to employee with status '{employee.employment_status.value}'",
                status_code=400,
                error_code="EMPLOYEE_INACTIVE",
            )

        asset.assigned_employee_id = employee.id
        asset.asset_status = AssetStatus.ASSIGNED

        history = AssetAssignmentHistory(
            asset_id=asset.id,
            employee_id=employee.id,
            assigned_at=datetime.now(UTC),
            notes=payload.notes,
            performed_by_user_id=actor_user_id,
        )
        self.db.add(history)

        self.audit.record(
            actor_user_id=actor_user_id,
            action="assign",
            entity_type="asset",
            entity_id=asset.id,
            summary=f"Assigned asset {asset.asset_code} to {employee.employee_id} ({employee.employee_name})",
            details={"employee_id": str(employee.id), "employee_code": employee.employee_id},
        )
        self.db.commit()
        return self.get_asset(asset.id)

    def unassign_asset(
        self,
        asset_id: UUID,
        payload: AssetUnassignRequest,
        actor_user_id: UUID | None,
    ) -> AssetResponse:
        """Atomically unassign an asset using row locking and close open history."""
        asset = self.assets.get_by_id_for_update(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")
        if asset.assigned_employee_id is None:
            raise ConflictError("Asset is not currently assigned", error_code="ASSET_NOT_ASSIGNED")
        if payload.target_status == AssetStatus.ASSIGNED:
            raise DomainError(
                "target_status cannot be 'assigned' when unassigning",
                status_code=400,
                error_code="INVALID_STATUS_TRANSITION",
            )

        previous_employee_id = asset.assigned_employee_id
        asset.assigned_employee_id = None
        asset.asset_status = payload.target_status

        open_history = self.assets.get_open_assignment(asset.id)
        if open_history:
            open_history.unassigned_at = datetime.now(UTC)
            if payload.notes:
                open_history.notes = (
                    f"{open_history.notes} | Return: {payload.notes}"
                    if open_history.notes
                    else payload.notes
                )

        self.audit.record(
            actor_user_id=actor_user_id,
            action="unassign",
            entity_type="asset",
            entity_id=asset.id,
            summary=f"Unassigned asset {asset.asset_code}; new status '{payload.target_status.value}'",
            details={
                "previous_employee_id": str(previous_employee_id),
                "target_status": payload.target_status.value,
            },
        )
        self.db.commit()
        return self.get_asset(asset.id)

    def get_assignment_history(self, asset_id: UUID) -> list[AssetAssignmentHistoryResponse]:
        asset = self.assets.get_by_id(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")

        rows = self.assets.list_assignment_history(asset_id)
        return [
            AssetAssignmentHistoryResponse(
                id=row.id,
                asset_id=row.asset_id,
                employee_id=row.employee_id,
                employee_name=row.employee.employee_name if row.employee else None,
                employee_code=row.employee.employee_id if row.employee else None,
                assigned_at=row.assigned_at,
                unassigned_at=row.unassigned_at,
                notes=row.notes,
                performed_by_user_id=row.performed_by_user_id,
                performed_by_name=row.performed_by_user.full_name if row.performed_by_user else None,
                created_at=row.created_at,
            )
            for row in rows
        ]

    def create_public_access(self, asset_id: UUID) -> tuple[str, bytes]:
        asset = self.assets.get_by_id_for_update(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")
        settings = get_settings()
        if settings.app_env.lower() == "production" and not settings.frontend_url.lower().startswith("https://"):
            raise DomainError("Public QR access requires an HTTPS frontend URL in production", status_code=503, error_code="HTTPS_REQUIRED")
        token = secrets.token_urlsafe(32)
        asset.public_token_hash = hashlib.sha256(token.encode()).hexdigest()
        asset.public_access_enabled = True
        asset.public_token_created_at = datetime.now(UTC)
        asset.public_token_revoked_at = None
        self.db.commit()
        url = f"{settings.frontend_url.rstrip('/')}/public/assets/{token}"
        qr = segno.make(url, error="m")
        buffer = io.BytesIO()
        qr.save(buffer, kind="png", scale=6, border=2)
        return url, buffer.getvalue()

    def revoke_public_access(self, asset_id: UUID) -> None:
        asset = self.assets.get_by_id_for_update(asset_id)
        if not asset:
            raise NotFoundError("Asset not found", error_code="ASSET_NOT_FOUND")
        asset.public_access_enabled = False
        asset.public_token_hash = None
        asset.public_token_revoked_at = datetime.now(UTC)
        self.db.commit()

    def get_public_asset(self, token: str):
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        asset = self.db.query(Asset).filter(
            Asset.public_token_hash == token_hash,
            Asset.public_access_enabled.is_(True),
        ).first()
        if not asset:
            raise NotFoundError("Public asset information is unavailable", error_code="PUBLIC_ASSET_NOT_FOUND")
        from app.schemas.asset import PublicAssetResponse
        expose_asset_code = get_settings().public_asset_code_enabled
        return PublicAssetResponse(
            asset_name=asset.asset_name,
            asset_category=asset.asset_category,
            asset_code=asset.asset_code if expose_asset_code else None,
            brand=asset.brand,
            model=asset.model,
            asset_status=asset.asset_status,
            warranty_expiry_date=asset.warranty_expiry_date,
            updated_at=asset.updated_at,
        )
