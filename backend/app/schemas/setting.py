"""Organization settings Pydantic v2 schemas."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.common import ORMBaseSchema


class SettingsResponse(ORMBaseSchema):
    id: UUID
    organization_name: str
    currency_code: str
    monthly_tech_budget: Decimal
    warranty_alert_days: int
    renewal_alert_days: int
    low_utilization_threshold_pct: int
    updated_by_user_id: UUID | None
    updated_at: datetime


class SettingsUpdate(BaseModel):
    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    currency_code: str | None = Field(default=None, min_length=3, max_length=10)
    monthly_tech_budget: Decimal | None = Field(default=None, ge=Decimal("0.00"), max_digits=14, decimal_places=2)
    warranty_alert_days: int | None = Field(default=None, ge=1, le=365)
    renewal_alert_days: int | None = Field(default=None, ge=1, le=365)
    low_utilization_threshold_pct: int | None = Field(default=None, ge=1, le=100)
