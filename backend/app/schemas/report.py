"""Reporting and rule-based cost optimization recommendation Pydantic v2 schemas."""

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel


class RecommendationPriority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class CostRecommendationItem(BaseModel):
    rule_code: str
    title: str
    description: str
    evidence: dict[str, object]
    estimated_monthly_cost_impact: Decimal | None = None
    priority: RecommendationPriority


class DepartmentAssetReportRow(BaseModel):
    department: str
    employee_count: int
    assigned_asset_count: int
    assigned_asset_value: Decimal


class SubscriptionEfficiencyRow(BaseModel):
    subscription_name: str
    service_provider: str
    subscription_category: str
    billing_cycle: str
    status: str
    total_licenses: int
    used_licenses: int
    unused_licenses: int
    utilization_percentage: Decimal
    is_low_utilization: bool
    monthly_cost: Decimal
    annual_cost: Decimal
    estimated_wasted_monthly_cost: Decimal
    next_renewal_date: date | None


class ReportsOverviewResponse(BaseModel):
    currency_code: str
    department_allocations: list[DepartmentAssetReportRow]
    subscription_efficiency: list[SubscriptionEfficiencyRow]
    total_monthly_unused_license_cost_estimate: Decimal
