"""Rule-based transparent cost and operational optimization recommendation engine."""

from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.enums import AssetStatus
from app.repositories.asset_repository import AssetRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.report import CostRecommendationItem, RecommendationPriority
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService
from app.utils.finance import current_local_date, quantize_money


class RecommendationService:
    """Produces evidence-backed recommendations without inventing guaranteed savings."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.assets = AssetRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.expense_service = ExpenseService(db)
        self.settings_service = SettingsService(db)

    def generate(self) -> list[CostRecommendationItem]:
        org_settings = self.settings_service.get_or_initialize_settings()
        expenses = self.expense_service.get_expenses_breakdown()
        active_subs = self.subscriptions.list_all_active()
        today = current_local_date()
        recommendations: list[CostRecommendationItem] = []

        # 1. Zero-used and low-utilization (< threshold) subscriptions
        for detail in expenses.license_utilization_details:
            if detail.used_licenses == 0:
                recommendations.append(
                    CostRecommendationItem(
                        rule_code="UNUSED_SUBSCRIPTION",
                        title=f"Zero assigned seats on {detail.subscription_name}",
                        description=(
                            f"{detail.subscription_name} ({detail.service_provider}) has 0 of "
                            f"{detail.total_licenses} licenses assigned. Confirm if onboarding is pending "
                            "or consider cancelling before renewal."
                        ),
                        evidence={
                            "subscription_id": str(detail.id),
                            "used_licenses": detail.used_licenses,
                            "total_licenses": detail.total_licenses,
                            "utilization_percentage": str(detail.utilization_percentage),
                        },
                        estimated_monthly_cost_impact=detail.estimated_monthly_unused_cost,
                        priority=RecommendationPriority.HIGH,
                    )
                )
            elif detail.is_low_utilization:
                recommendations.append(
                    CostRecommendationItem(
                        rule_code="LOW_LICENSE_UTILIZATION",
                        title=f"Underutilized seats on {detail.subscription_name}",
                        description=(
                            f"Only {detail.used_licenses} of {detail.total_licenses} seats "
                            f"({detail.utilization_percentage}%) are assigned, below the "
                            f"{org_settings.low_utilization_threshold_pct}% threshold."
                        ),
                        evidence={
                            "subscription_id": str(detail.id),
                            "used_licenses": detail.used_licenses,
                            "total_licenses": detail.total_licenses,
                            "unused_licenses": detail.unused_licenses,
                            "utilization_percentage": str(detail.utilization_percentage),
                        },
                        estimated_monthly_cost_impact=detail.estimated_monthly_unused_cost,
                        priority=RecommendationPriority.MEDIUM,
                    )
                )

        # 2. Multiple active subscriptions from the same provider
        subs_by_provider: dict[str, list[str]] = defaultdict(list)
        for sub in active_subs:
            subs_by_provider[sub.service_provider].append(sub.subscription_name)
        for provider, names in subs_by_provider.items():
            if len(names) > 1:
                recommendations.append(
                    CostRecommendationItem(
                        rule_code="CONSOLIDATE_PROVIDER",
                        title=f"Multiple active subscriptions with {provider}",
                        description=(
                            f"{len(names)} active subscriptions share provider '{provider}'. "
                            "Evaluate enterprise bundle consolidation during vendor negotiations."
                        ),
                        evidence={"service_provider": provider, "subscriptions": names},
                        estimated_monthly_cost_impact=None,
                        priority=RecommendationPriority.LOW,
                    )
                )

        # 3. High recurring expense categories (>= 30% of active monthly spend)
        if expenses.monthly_expense_total > Decimal("0.00"):
            for cat in expenses.expenses_by_category:
                share_pct = quantize_money((cat.monthly_spend / expenses.monthly_expense_total) * Decimal("100"))
                if share_pct >= Decimal("30.00"):
                    recommendations.append(
                        CostRecommendationItem(
                            rule_code="HIGH_EXPENSE_CATEGORY",
                            title=f"High spend concentration in {cat.category}",
                            description=(
                                f"'{cat.category}' accounts for {share_pct}% of monthly recurring SaaS spend "
                                f"({expenses.currency_code} {cat.monthly_spend}/month across {cat.count} subscription(s))."
                            ),
                            evidence={
                                "category": cat.category,
                                "monthly_spend": str(cat.monthly_spend),
                                "share_percentage": str(share_pct),
                            },
                            estimated_monthly_cost_impact=None,
                            priority=RecommendationPriority.MEDIUM,
                        )
                    )

        # 4. Expiring hardware warranties within alert window
        expiring_assets = self.assets.list_expiring_warranties(
            today, today + timedelta(days=org_settings.warranty_alert_days)
        )
        if expiring_assets:
            recommendations.append(
                CostRecommendationItem(
                    rule_code="EXPIRING_WARRANTIES",
                    title=f"{len(expiring_assets)} hardware asset warranty(s) expiring soon",
                    description=(
                        f"{len(expiring_assets)} active asset(s) reach warranty expiration within "
                        f"{org_settings.warranty_alert_days} days. Review AMC extension vs replacement."
                    ),
                    evidence={
                        "asset_codes": [a.asset_code for a in expiring_assets],
                    },
                    estimated_monthly_cost_impact=None,
                    priority=RecommendationPriority.MEDIUM,
                )
            )

        # 5. Unassigned / idle available hardware assets
        available_assets = self.assets.list_by_status(AssetStatus.AVAILABLE)
        if available_assets:
            total_idle_value = sum((a.purchase_price for a in available_assets), Decimal("0.00"))
            recommendations.append(
                CostRecommendationItem(
                    rule_code="UNASSIGNED_ASSETS",
                    title=f"{len(available_assets)} unassigned asset(s) in inventory",
                    description=(
                        f"{len(available_assets)} available asset(s) representing {org_settings.currency_code} "
                        f"{quantize_money(total_idle_value)} in hardware value can fulfill new onboarding requests "
                        "before procuring new equipment."
                    ),
                    evidence={
                        "asset_codes": [a.asset_code for a in available_assets],
                        "total_available_value": str(quantize_money(total_idle_value)),
                    },
                    estimated_monthly_cost_impact=None,
                    priority=RecommendationPriority.LOW,
                )
            )

        return recommendations
