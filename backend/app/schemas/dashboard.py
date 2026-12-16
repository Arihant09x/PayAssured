"""Dashboard analytics Pydantic v2 schemas derived from live PostgreSQL queries."""

from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class AssetStatusBreakdown(BaseModel):
    status: str
    count: int
    total_value: Decimal


class CategorySpendBreakdown(BaseModel):
    category: str
    count: int
    monthly_spend: Decimal
    annual_spend: Decimal
    total_value: Decimal


class ProviderSpendBreakdown(BaseModel):
    provider: str
    subscription_count: int
    monthly_spend: Decimal
    annual_spend: Decimal


class LicenseUtilizationDetail(BaseModel):
    id: UUID
    subscription_name: str
    service_provider: str
    subscription_category: str
    billing_cycle: str
    total_licenses: int
    used_licenses: int
    unused_licenses: int
    utilization_percentage: Decimal
    is_low_utilization: bool
    monthly_equivalent_cost: Decimal
    annual_equivalent_cost: Decimal
    estimated_monthly_unused_cost: Decimal


class UpcomingRenewalItem(BaseModel):
    id: UUID
    subscription_name: str
    service_provider: str
    subscription_category: str
    next_renewal_date: date
    days_remaining: int
    subscription_cost: Decimal
    billing_cycle: str
    auto_renewal: bool


class ExpiringWarrantyItem(BaseModel):
    id: UUID
    asset_code: str
    asset_name: str
    asset_category: str
    warranty_expiry_date: date
    days_remaining: int
    asset_status: str
    assigned_employee_name: str | None


class BudgetStatusSummary(BaseModel):
    currency_code: str
    monthly_budget: Decimal
    monthly_recurring_expenses: Decimal
    remaining_budget: Decimal
    budget_utilization_percentage: Decimal
    is_over_budget: bool


class DashboardSummaryResponse(BaseModel):
    currency_code: str
    total_employees: int
    active_employees: int
    total_assets: int
    assigned_assets_count: int
    available_assets_count: int
    maintenance_assets_count: int
    retired_assets_count: int
    total_asset_value: Decimal
    total_subscriptions: int
    active_subscriptions: int
    monthly_subscription_spend: Decimal
    annualized_subscription_spend: Decimal
    renewing_within_30_days_count: int
    warranties_expiring_within_30_days_count: int
    total_unused_licenses: int
    estimated_monthly_unused_license_cost: Decimal
    monthly_tech_budget: Decimal
    remaining_budget: Decimal
    budget_utilization_pct: Decimal
    is_over_budget: bool
    unread_notifications_count: int
    asset_status_breakdown: list[AssetStatusBreakdown]
    asset_category_breakdown: list[CategorySpendBreakdown]
    subscription_category_breakdown: list[CategorySpendBreakdown]
    upcoming_renewals: list[UpcomingRenewalItem]
    expiring_warranties: list[ExpiringWarrantyItem]
    underutilized_subscriptions: list[LicenseUtilizationDetail]


class DashboardExpensesResponse(BaseModel):
    currency_code: str
    active_subscription_count: int
    monthly_expense_total: Decimal
    annual_expense_total: Decimal
    total_unused_licenses: int
    estimated_monthly_unused_license_cost: Decimal
    expenses_by_category: list[CategorySpendBreakdown]
    expenses_by_provider: list[ProviderSpendBreakdown]
    license_utilization_details: list[LicenseUtilizationDetail]
    budget_status: BudgetStatusSummary
