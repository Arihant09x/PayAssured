"""Reusable Decimal-based SaaS expense, license utilization, and budget service."""

from collections import defaultdict
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import SubscriptionStatus
from app.models.subscription import Subscription
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.dashboard import (
    BudgetStatusSummary,
    CategorySpendBreakdown,
    DashboardExpensesResponse,
    LicenseUtilizationDetail,
    ProviderSpendBreakdown,
)
from app.services.settings_service import SettingsService
from app.utils.finance import (
    compute_utilization_pct,
    normalize_annual_cost,
    normalize_monthly_cost,
    quantize_money,
)


class ExpenseService:
    """Computes normalized monthly/annual SaaS expenses, utilization, and budget metrics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.subscriptions = SubscriptionRepository(db)
        self.settings_service = SettingsService(db)

    def build_subscription_metrics(
        self,
        sub: Subscription,
        low_threshold_pct: int = 50,
    ) -> LicenseUtilizationDetail:
        """Compute monthly/annual equivalents and license utilization for one subscription."""
        is_active = sub.subscription_status == SubscriptionStatus.ACTIVE
        monthly_cost = (
            normalize_monthly_cost(sub.subscription_cost, sub.billing_cycle)
            if is_active
            else Decimal("0.00")
        )
        annual_cost = (
            normalize_annual_cost(sub.subscription_cost, sub.billing_cycle)
            if is_active
            else Decimal("0.00")
        )
        unused = max(sub.total_licenses - sub.used_licenses, 0)
        util_pct = compute_utilization_pct(sub.used_licenses, sub.total_licenses)
        unused_cost = (
            quantize_money(monthly_cost * (Decimal(unused) / Decimal(sub.total_licenses)))
            if is_active and sub.total_licenses > 0 and monthly_cost > Decimal("0.00")
            else Decimal("0.00")
        )
        return LicenseUtilizationDetail(
            id=sub.id,
            subscription_name=sub.subscription_name,
            service_provider=sub.service_provider,
            subscription_category=sub.subscription_category.value,
            billing_cycle=sub.billing_cycle.value,
            total_licenses=sub.total_licenses,
            used_licenses=sub.used_licenses,
            unused_licenses=unused,
            utilization_percentage=util_pct,
            is_low_utilization=util_pct < Decimal(low_threshold_pct),
            monthly_equivalent_cost=monthly_cost,
            annual_equivalent_cost=annual_cost,
            estimated_monthly_unused_cost=unused_cost,
        )

    def get_expenses_breakdown(self) -> DashboardExpensesResponse:
        """Aggregate active subscription expenses by category, provider, utilization, and budget."""
        org_settings = self.settings_service.get_or_initialize_settings()
        active_subs = self.subscriptions.list_all_active()

        monthly_total = Decimal("0.00")
        annual_total = Decimal("0.00")
        total_unused = 0
        total_unused_cost = Decimal("0.00")

        cat_buckets: dict[str, dict[str, Decimal | int]] = defaultdict(
            lambda: {"count": 0, "monthly": Decimal("0.00"), "annual": Decimal("0.00"), "raw": Decimal("0.00")}
        )
        provider_buckets: dict[str, dict[str, Decimal | int]] = defaultdict(
            lambda: {"count": 0, "monthly": Decimal("0.00"), "annual": Decimal("0.00")}
        )
        utilization_details: list[LicenseUtilizationDetail] = []

        for sub in active_subs:
            detail = self.build_subscription_metrics(sub, org_settings.low_utilization_threshold_pct)
            utilization_details.append(detail)

            monthly_total += detail.monthly_equivalent_cost
            annual_total += detail.annual_equivalent_cost
            total_unused += detail.unused_licenses
            total_unused_cost += detail.estimated_monthly_unused_cost

            c_bucket = cat_buckets[sub.subscription_category.value]
            c_bucket["count"] = int(c_bucket["count"]) + 1
            c_bucket["monthly"] = Decimal(c_bucket["monthly"]) + detail.monthly_equivalent_cost
            c_bucket["annual"] = Decimal(c_bucket["annual"]) + detail.annual_equivalent_cost
            c_bucket["raw"] = Decimal(c_bucket["raw"]) + sub.subscription_cost

            p_bucket = provider_buckets[sub.service_provider]
            p_bucket["count"] = int(p_bucket["count"]) + 1
            p_bucket["monthly"] = Decimal(p_bucket["monthly"]) + detail.monthly_equivalent_cost
            p_bucket["annual"] = Decimal(p_bucket["annual"]) + detail.annual_equivalent_cost

        monthly_total = quantize_money(monthly_total)
        annual_total = quantize_money(annual_total)
        total_unused_cost = quantize_money(total_unused_cost)

        budget = quantize_money(org_settings.monthly_tech_budget)
        remaining = quantize_money(budget - monthly_total)
        budget_util_pct = (
            quantize_money((monthly_total / budget) * Decimal("100"))
            if budget > Decimal("0.00")
            else Decimal("0.00")
        )

        expenses_by_category = [
            CategorySpendBreakdown(
                category=cat,
                count=int(data["count"]),
                monthly_spend=quantize_money(Decimal(data["monthly"])),
                annual_spend=quantize_money(Decimal(data["annual"])),
                total_value=quantize_money(Decimal(data["raw"])),
            )
            for cat, data in sorted(cat_buckets.items())
        ]

        expenses_by_provider = [
            ProviderSpendBreakdown(
                provider=provider,
                subscription_count=int(data["count"]),
                monthly_spend=quantize_money(Decimal(data["monthly"])),
                annual_spend=quantize_money(Decimal(data["annual"])),
            )
            for provider, data in sorted(provider_buckets.items())
        ]

        return DashboardExpensesResponse(
            currency_code=org_settings.currency_code,
            active_subscription_count=len(active_subs),
            monthly_expense_total=monthly_total,
            annual_expense_total=annual_total,
            total_unused_licenses=total_unused,
            estimated_monthly_unused_license_cost=total_unused_cost,
            expenses_by_category=expenses_by_category,
            expenses_by_provider=expenses_by_provider,
            license_utilization_details=utilization_details,
            budget_status=BudgetStatusSummary(
                currency_code=org_settings.currency_code,
                monthly_budget=budget,
                monthly_recurring_expenses=monthly_total,
                remaining_budget=remaining,
                budget_utilization_percentage=budget_util_pct,
                is_over_budget=monthly_total > budget,
            ),
        )
