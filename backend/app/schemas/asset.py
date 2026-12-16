"""IT Asset and assignment history Pydantic v2 schemas."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.enums import AssetCategory, AssetStatus
from app.schemas.common import ORMBaseSchema

_ASSET_CATEGORY_ALIASES: dict[str, AssetCategory] = {
    "laptop": AssetCategory.LAPTOP,
    "desktop": AssetCategory.DESKTOP,
    "mobile phone": AssetCategory.MOBILE_PHONE,
    "mobile_phone": AssetCategory.MOBILE_PHONE,
    "mobile": AssetCategory.MOBILE_PHONE,
    "monitor": AssetCategory.MONITOR,
    "networking equipment": AssetCategory.NETWORKING_EQUIPMENT,
    "networking_equipment": AssetCategory.NETWORKING_EQUIPMENT,
    "networking": AssetCategory.NETWORKING_EQUIPMENT,
    "accessories": AssetCategory.ACCESSORIES,
    "other": AssetCategory.OTHER,
}

_ASSET_STATUS_ALIASES: dict[str, AssetStatus] = {
    "available": AssetStatus.AVAILABLE,
    "assigned": AssetStatus.ASSIGNED,
    "under maintenance": AssetStatus.UNDER_MAINTENANCE,
    "under_maintenance": AssetStatus.UNDER_MAINTENANCE,
    "retired": AssetStatus.RETIRED,
}


def _normalize_asset_category(value: AssetCategory | str | None) -> AssetCategory | None:
    if value is None or isinstance(value, AssetCategory):
        return value
    key = value.strip().lower()
    if key in _ASSET_CATEGORY_ALIASES:
        return _ASSET_CATEGORY_ALIASES[key]
    raise ValueError(
        "asset_category must be one of: Laptop, Desktop, Mobile Phone, Monitor, Networking Equipment, Accessories, Other"
    )


def _normalize_asset_status(value: AssetStatus | str | None) -> AssetStatus | None:
    if value is None or isinstance(value, AssetStatus):
        return value
    key = value.strip().lower()
    if key in _ASSET_STATUS_ALIASES:
        return _ASSET_STATUS_ALIASES[key]
    raise ValueError("asset_status must be one of: Available, Assigned, Under Maintenance, Retired")


class AssetBase(BaseModel):
    asset_code: str = Field(..., min_length=2, max_length=50)
    asset_name: str = Field(..., min_length=2, max_length=200)
    asset_category: AssetCategory
    brand: str = Field(..., min_length=1, max_length=100)
    model: str = Field(..., min_length=1, max_length=150)
    serial_number: str = Field(..., min_length=2, max_length=150)
    purchase_date: date
    purchase_price: Decimal = Field(..., gt=Decimal("0.00"), max_digits=12, decimal_places=2)
    warranty_expiry_date: date | None = None
    asset_status: AssetStatus = AssetStatus.AVAILABLE
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("asset_category", mode="before")
    @classmethod
    def validate_category(cls, value: AssetCategory | str) -> AssetCategory:
        res = _normalize_asset_category(value)
        assert res is not None
        return res

    @field_validator("asset_status", mode="before")
    @classmethod
    def validate_status(cls, value: AssetStatus | str) -> AssetStatus:
        res = _normalize_asset_status(value)
        assert res is not None
        return res

    @model_validator(mode="after")
    def validate_warranty_after_purchase(self) -> "AssetBase":
        if self.warranty_expiry_date is not None and self.warranty_expiry_date < self.purchase_date:
            raise ValueError("warranty_expiry_date cannot precede purchase_date")
        return self


class AssetCreate(AssetBase):
    # New assets must start as Available (assignment happens via /assign).
    asset_status: AssetStatus = AssetStatus.AVAILABLE


class AssetUpdate(BaseModel):
    asset_name: str | None = Field(default=None, min_length=2, max_length=200)
    asset_category: AssetCategory | None = None
    brand: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, min_length=1, max_length=150)
    purchase_date: date | None = None
    purchase_price: Decimal | None = Field(default=None, gt=Decimal("0.00"), max_digits=12, decimal_places=2)
    warranty_expiry_date: date | None = None
    asset_status: AssetStatus | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("asset_category", mode="before")
    @classmethod
    def validate_category(cls, value: AssetCategory | str | None) -> AssetCategory | None:
        return _normalize_asset_category(value)

    @field_validator("asset_status", mode="before")
    @classmethod
    def validate_status(cls, value: AssetStatus | str | None) -> AssetStatus | None:
        return _normalize_asset_status(value)


class AssetAssignRequest(BaseModel):
    employee_id: UUID
    notes: str | None = Field(default=None, max_length=1000)


class AssetUnassignRequest(BaseModel):
    target_status: AssetStatus = AssetStatus.AVAILABLE
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("target_status", mode="before")
    @classmethod
    def validate_status(cls, value: AssetStatus | str) -> AssetStatus:
        res = _normalize_asset_status(value)
        assert res is not None
        return res


class AssignedEmployeeSummary(ORMBaseSchema):
    id: UUID
    employee_id: str
    employee_name: str
    email: str
    department: str


class AssetResponse(AssetBase, ORMBaseSchema):
    id: UUID
    assigned_employee_id: UUID | None
    assigned_employee: AssignedEmployeeSummary | None = None
    public_access_enabled: bool
    public_token_created_at: datetime | None
    created_at: datetime
    updated_at: datetime


class AssetAssignmentHistoryResponse(ORMBaseSchema):
    id: UUID
    asset_id: UUID
    employee_id: UUID
    employee_name: str | None = None
    employee_code: str | None = None
    assigned_at: datetime
    unassigned_at: datetime | None
    notes: str | None
    performed_by_user_id: UUID | None
    performed_by_name: str | None = None
    created_at: datetime


class PublicAssetResponse(BaseModel):
    asset_name: str
    asset_category: AssetCategory
    asset_code: str | None = None
    brand: str
    model: str
    asset_status: AssetStatus
    warranty_expiry_date: date | None = None
    updated_at: datetime


class PublicAssetTokenResponse(BaseModel):
    public_url: str
    qr_png_base64: str
