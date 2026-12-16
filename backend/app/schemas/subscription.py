"""Subscription and renewal history Pydantic v2 schemas."""

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, field_validator, model_validator

from app.models.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.schemas.common import ORMBaseSchema

_SUB_CATEGORY_ALIASES: dict[str, SubscriptionCategory] = {
    e.value.lower(): e for e in SubscriptionCategory
}

_BILLING_CYCLE_ALIASES: dict[str, BillingCycle] = {
    "monthly": BillingCycle.MONTHLY,
    "quarterly": BillingCycle.QUARTERLY,
    "half-yearly": BillingCycle.HALF_YEARLY,
    "half_yearly": BillingCycle.HALF_YEARLY,
    "half yearly": BillingCycle.HALF_YEARLY,
    "yearly": BillingCycle.YEARLY,
}

_SUB_STATUS_ALIASES: dict[str, SubscriptionStatus] = {
    "active": SubscriptionStatus.ACTIVE,
    "expired": SubscriptionStatus.EXPIRED,
    "cancelled": SubscriptionStatus.CANCELLED,
}


def _normalize_sub_category(value: SubscriptionCategory | str | None) -> SubscriptionCategory | None:
    if value is None or isinstance(value, SubscriptionCategory):
        return value
    key = value.strip().lower()
    if key in _SUB_CATEGORY_ALIASES:
        return _SUB_CATEGORY_ALIASES[key]
    raise ValueError(
        "subscription_category must be one of: Productivity Software, Cloud Infrastructure, "
        "Artificial Intelligence, Developer Tools, Security, Domain and Hosting, Communication, Other"
    )


def _normalize_billing_cycle(value: BillingCycle | str | None) -> BillingCycle | None:
    if value is None or isinstance(value, BillingCycle):
        return value
    key = value.strip().lower()
    if key in _BILLING_CYCLE_ALIASES:
        return _BILLING_CYCLE_ALIASES[key]
    raise ValueError("billing_cycle must be one of: Monthly, Quarterly, Half-Yearly, Yearly")


def _normalize_sub_status(value: SubscriptionStatus | str | None) -> SubscriptionStatus | None:
    if value is None or isinstance(value, SubscriptionStatus):
        return value
    key = value.strip().lower()
    if key in _SUB_STATUS_ALIASES:
        return _SUB_STATUS_ALIASES[key]
    raise ValueError("subscription_status must be one of: Active, Expired, Cancelled")


class SubscriptionBase(BaseModel):
    subscription_name: str = Field(..., min_length=2, max_length=200)
    service_provider: str = Field(..., min_length=2, max_length=150)
    subscription_category: SubscriptionCategory
    subscription_cost: Decimal = Field(..., gt=Decimal("0.00"), max_digits=12, decimal_places=2)
    billing_cycle: BillingCycle
    subscription_start_date: date
    next_renewal_date: date | None = None
    total_licenses: int = Field(..., gt=0, le=100000)
    used_licenses: int = Field(default=0, ge=0, le=100000)
    subscription_status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    auto_renewal: StrictBool = True
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("subscription_category", mode="before")
    @classmethod
    def validate_category(cls, value: SubscriptionCategory | str) -> SubscriptionCategory:
        res = _normalize_sub_category(value)
        assert res is not None
        return res

    @field_validator("billing_cycle", mode="before")
    @classmethod
    def validate_cycle(cls, value: BillingCycle | str) -> BillingCycle:
        res = _normalize_billing_cycle(value)
        assert res is not None
        return res

    @field_validator("subscription_status", mode="before")
    @classmethod
    def validate_status(cls, value: SubscriptionStatus | str) -> SubscriptionStatus:
        res = _normalize_sub_status(value)
        assert res is not None
        return res

    @model_validator(mode="after")
    def validate_business_bounds(self) -> "SubscriptionBase":
        if self.used_licenses > self.total_licenses:
            raise ValueError("used_licenses cannot exceed total_licenses")
        if self.next_renewal_date is not None and self.next_renewal_date < self.subscription_start_date:
            raise ValueError("next_renewal_date cannot precede subscription_start_date")
        return self


class SubscriptionCreate(SubscriptionBase):
    pass


class SubscriptionUpdate(BaseModel):
    subscription_name: str | None = Field(default=None, min_length=2, max_length=200)
    service_provider: str | None = Field(default=None, min_length=2, max_length=150)
    subscription_category: SubscriptionCategory | None = None
    subscription_cost: Decimal | None = Field(default=None, gt=Decimal("0.00"), max_digits=12, decimal_places=2)
    billing_cycle: BillingCycle | None = None
    subscription_start_date: date | None = None
    next_renewal_date: date | None = None
    total_licenses: int | None = Field(default=None, gt=0, le=100000)
    used_licenses: int | None = Field(default=None, ge=0, le=100000)
    subscription_status: SubscriptionStatus | None = None
    auto_renewal: StrictBool | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("subscription_category", mode="before")
    @classmethod
    def validate_category(cls, value: SubscriptionCategory | str | None) -> SubscriptionCategory | None:
        return _normalize_sub_category(value)

    @field_validator("billing_cycle", mode="before")
    @classmethod
    def validate_cycle(cls, value: BillingCycle | str | None) -> BillingCycle | None:
        return _normalize_billing_cycle(value)

    @field_validator("subscription_status", mode="before")
    @classmethod
    def validate_status(cls, value: SubscriptionStatus | str | None) -> SubscriptionStatus | None:
        return _normalize_sub_status(value)


class SubscriptionRenewRequest(BaseModel):
    """Optional overrides when renewing; next_renewal_date is computed via relativedelta."""

    new_cost: Decimal | None = Field(default=None, gt=Decimal("0.00"), max_digits=12, decimal_places=2)
    notes: str | None = Field(default=None, max_length=1000)


class SubscriptionResponse(SubscriptionBase, ORMBaseSchema):
    id: UUID
    utilization_percentage: Decimal = Decimal("0.00")
    unused_licenses: int = 0
    is_low_utilization: bool = False
    monthly_equivalent_cost: Decimal = Decimal("0.00")
    annual_equivalent_cost: Decimal = Decimal("0.00")
    estimated_monthly_unused_cost: Decimal = Decimal("0.00")
    created_at: datetime
    updated_at: datetime


class SubscriptionRenewalHistoryResponse(ORMBaseSchema):
    id: UUID
    subscription_id: UUID
    previous_renewal_date: date | None
    new_renewal_date: date
    previous_cost: Decimal
    new_cost: Decimal
    renewed_at: datetime
    performed_by_user_id: UUID | None
    performed_by_name: str | None = None
    notes: str | None
