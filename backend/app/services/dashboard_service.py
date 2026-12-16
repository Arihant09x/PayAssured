"""Live PostgreSQL dashboard aggregation service."""

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.employee import Employee
from app.models.enums import AssetStatus, EmploymentStatus
from app.repositories.asset_repository import AssetRepository
from app.repositories.governance_repository import NotificationRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.dashboard import (
    AssetStatusBreakdown,
    CategorySpendBreakdown,
    DashboardExpensesResponse,
    DashboardSummaryResponse,
    ExpiringWarrantyItem,
    UpcomingRenewalItem,
)
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService
from app.utils.finance import current_local_date, quantize_money


class DashboardService:
    """Computes real-time IT asset, SaaS spend, and compliance metrics from PostgreSQL."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.assets = AssetRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.notifications = NotificationRepository(db)
        self.expense_service = ExpenseService(db)
        self.settings_service = SettingsService(db)

    def get_upcoming_renewals(self, days: int = 30) -> list[UpcomingRenewalItem]:
        """Return active subscriptions renewing from current IST date through next N days."""
        today = current_local_date()
        cutoff = today + timedelta(days=days)
        return [
            UpcomingRenewalItem(
                id=sub.id,
                subscription_name=sub.subscription_name,
                service_provider=sub.service_provider,
                subscription_category=sub.subscription_category.value,
                next_renewal_date=sub.next_renewal_date,
                days_remaining=(sub.next_renewal_date - today).days,
                subscription_cost=sub.subscription_cost,
                billing_cycle=sub.billing_cycle.value,
                auto_renewal=sub.auto_renewal,
            )
            for sub in self.subscriptions.list_upcoming_renewals(today, cutoff)
            if sub.next_renewal_date is not None
        ]

    def get_warranty_expiry(self, days: int = 30) -> list[ExpiringWarrantyItem]:
        """Return non-retired assets whose warranty expires from current IST date through next N days."""
        today = current_local_date()
        cutoff = today + timedelta(days=days)
        return [
            ExpiringWarrantyItem(
                id=asset.id,
                asset_code=asset.asset_code,
                asset_name=asset.asset_name,
                asset_category=asset.asset_category.value,
                warranty_expiry_date=asset.warranty_expiry_date,
                days_remaining=(asset.warranty_expiry_date - today).days,
                asset_status=asset.asset_status.value,
                assigned_employee_name=(
                    asset.assigned_employee.employee_name if asset.assigned_employee else None
                ),
            )
            for asset in self.assets.list_expiring_warranties(today, cutoff)
            if asset.warranty_expiry_date is not None
        ]

    def get_expenses(self) -> DashboardExpensesResponse:
        return self.expense_service.get_expenses_breakdown()

    def get_summary(self) -> DashboardSummaryResponse:
        org_settings = self.settings_service.get_or_initialize_settings()
        expenses = self.expense_service.get_expenses_breakdown()

        total_employees = int(self.db.execute(select(func.count(Employee.id))).scalar_one())
        active_employees = int(
            self.db.execute(
                select(func.count(Employee.id)).where(
                    Employee.employment_status == EmploymentStatus.ACTIVE
                )
            ).scalar_one()
        )

        # Asset aggregates grouped by status
        status_rows = self.db.execute(
            select(
                Asset.asset_status,
                func.count(Asset.id),
                func.coalesce(func.sum(Asset.purchase_price), 0),
            ).group_by(Asset.asset_status)
        ).all()

        status_counts: dict[str, int] = defaultdict(int)
        asset_status_breakdown: list[AssetStatusBreakdown] = []
        total_assets = 0
        total_asset_value = Decimal("0.00")

        for status_enum, count_val, value_sum in status_rows:
            status_str = status_enum.value if hasattr(status_enum, "value") else str(status_enum)
            count_int = int(count_val)
            dec_val = quantize_money(Decimal(str(value_sum)))
            status_counts[status_str] = count_int
            total_assets += count_int
            total_asset_value += dec_val
            asset_status_breakdown.append(
                AssetStatusBreakdown(status=status_str, count=count_int, total_value=dec_val)
            )

        # Asset aggregates grouped by category
        cat_rows = self.db.execute(
            select(
                Asset.asset_category,
                func.count(Asset.id),
                func.coalesce(func.sum(Asset.purchase_price), 0),
            ).group_by(Asset.asset_category)
        ).all()
        asset_category_breakdown = [
            CategorySpendBreakdown(
                category=cat.value if hasattr(cat, "value") else str(cat),
                count=int(cnt),
                monthly_spend=Decimal("0.00"),
                annual_spend=Decimal("0.00"),
                total_value=quantize_money(Decimal(str(val_sum))),
            )
            for cat, cnt, val_sum in cat_rows
        ]

        total_subscriptions = self.subscriptions.count_all()
        upcoming_renewals = self.get_upcoming_renewals(days=org_settings.renewal_alert_days)
        expiring_warranties = self.get_warranty_expiry(days=org_settings.warranty_alert_days)
        underutilized = [
            detail
            for detail in expenses.license_utilization_details
            if detail.is_low_utilization or detail.used_licenses == 0
        ]

        return DashboardSummaryResponse(
            currency_code=org_settings.currency_code,
            total_employees=total_employees,
            active_employees=active_employees,
            total_assets=total_assets,
            assigned_assets_count=status_counts[AssetStatus.ASSIGNED.value],
            available_assets_count=status_counts[AssetStatus.AVAILABLE.value],
            maintenance_assets_count=status_counts[AssetStatus.UNDER_MAINTENANCE.value],
            retired_assets_count=status_counts[AssetStatus.RETIRED.value],
            total_asset_value=quantize_money(total_asset_value),
            total_subscriptions=total_subscriptions,
            active_subscriptions=expenses.active_subscription_count,
            monthly_subscription_spend=expenses.monthly_expense_total,
            annualized_subscription_spend=expenses.annual_expense_total,
            renewing_within_30_days_count=len(upcoming_renewals),
            warranties_expiring_within_30_days_count=len(expiring_warranties),
            total_unused_licenses=expenses.total_unused_licenses,
            estimated_monthly_unused_license_cost=expenses.estimated_monthly_unused_license_cost,
            monthly_tech_budget=expenses.budget_status.monthly_budget,
            remaining_budget=expenses.budget_status.remaining_budget,
            budget_utilization_pct=expenses.budget_status.budget_utilization_percentage,
            is_over_budget=expenses.budget_status.is_over_budget,
            unread_notifications_count=self.notifications.count_unread(),
            asset_status_breakdown=asset_status_breakdown,
            asset_category_breakdown=asset_category_breakdown,
            subscription_category_breakdown=expenses.expenses_by_category,
            upcoming_renewals=upcoming_renewals,
            expiring_warranties=expiring_warranties,
            underutilized_subscriptions=underutilized,
        )
