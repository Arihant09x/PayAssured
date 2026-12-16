"""Notification management and live alert synchronization service."""

from datetime import timedelta
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.enums import AssetStatus, NotificationType
from app.models.notification import Notification
from app.repositories.asset_repository import AssetRepository
from app.repositories.governance_repository import NotificationRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.notification import NotificationResponse, NotificationSyncResponse
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService
from app.utils.exceptions import NotFoundError
from app.utils.finance import calculate_total_pages, current_local_date


class NotificationService:
    """Generates and manages deduplicated actionable alerts from live database state."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotificationRepository(db)
        self.assets = AssetRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.expense_service = ExpenseService(db)
        self.settings_service = SettingsService(db)

    def list_notifications(
        self,
        *,
        unread_only: bool = False,
        notification_type: NotificationType | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> PaginatedResponse[NotificationResponse]:
        items, total = self.repo.list_notifications(
            unread_only=unread_only,
            notification_type=notification_type,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse(
            items=[NotificationResponse.model_validate(item) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=calculate_total_pages(total, page_size),
        )

    def mark_read(self, notification_id: UUID) -> NotificationResponse:
        notification = self.repo.get_by_id(notification_id)
        if not notification:
            raise NotFoundError("Notification not found", error_code="NOTIFICATION_NOT_FOUND")
        notification.is_read = True
        self.db.commit()
        self.db.refresh(notification)
        return NotificationResponse.model_validate(notification)

    def mark_all_read(self) -> int:
        updated = self.repo.mark_all_read()
        self.db.commit()
        return updated

    def sync_alerts(self) -> NotificationSyncResponse:
        """Scan assets, subscriptions, maintenance, and budget to emit deduplicated alerts."""
        org_settings = self.settings_service.get_or_initialize_settings()
        today = current_local_date()
        created_count = 0

        # 1. Expiring warranties within window
        warranty_cutoff = today + timedelta(days=org_settings.warranty_alert_days)
        for asset in self.assets.list_expiring_warranties(today, warranty_cutoff):
            if not self.repo.exists_unread_for_entity(
                notification_type=NotificationType.WARRANTY_EXPIRING,
                related_asset_id=asset.id,
                due_date=asset.warranty_expiry_date,
            ):
                self.repo.add(
                    Notification(
                        notification_type=NotificationType.WARRANTY_EXPIRING,
                        title=f"Warranty expiring: {asset.asset_code}",
                        description=(
                            f"{asset.asset_name} ({asset.brand} {asset.model}) warranty expires on "
                            f"{asset.warranty_expiry_date.isoformat()}."
                        ),
                        related_asset_id=asset.id,
                        due_date=asset.warranty_expiry_date,
                    )
                )
                created_count += 1

        # 2. Assets currently under maintenance
        for asset in self.assets.list_by_status(AssetStatus.UNDER_MAINTENANCE):
            if not self.repo.exists_unread_for_entity(
                notification_type=NotificationType.ASSET_UNDER_MAINTENANCE,
                related_asset_id=asset.id,
            ):
                self.repo.add(
                    Notification(
                        notification_type=NotificationType.ASSET_UNDER_MAINTENANCE,
                        title=f"Asset under maintenance: {asset.asset_code}",
                        description=f"{asset.asset_name} ({asset.brand} {asset.model}) is marked Under Maintenance.",
                        related_asset_id=asset.id,
                    )
                )
                created_count += 1

        # 3. Upcoming subscription renewals within window
        renewal_cutoff = today + timedelta(days=org_settings.renewal_alert_days)
        for sub in self.subscriptions.list_upcoming_renewals(today, renewal_cutoff):
            if not self.repo.exists_unread_for_entity(
                notification_type=NotificationType.SUBSCRIPTION_RENEWAL,
                related_subscription_id=sub.id,
                due_date=sub.next_renewal_date,
            ):
                self.repo.add(
                    Notification(
                        notification_type=NotificationType.SUBSCRIPTION_RENEWAL,
                        title=f"Upcoming renewal: {sub.subscription_name}",
                        description=(
                            f"{sub.subscription_name} ({sub.service_provider}) renews on "
                            f"{sub.next_renewal_date.isoformat()} for {org_settings.currency_code} {sub.subscription_cost}."
                        ),
                        related_subscription_id=sub.id,
                        due_date=sub.next_renewal_date,
                    )
                )
                created_count += 1

        # 4. License utilization & budget threshold checks
        expenses = self.expense_service.get_expenses_breakdown()
        for detail in expenses.license_utilization_details:
            if detail.used_licenses == 0:
                if not self.repo.exists_unread_for_entity(
                    notification_type=NotificationType.UNUSED_LICENSES,
                    related_subscription_id=detail.id,
                ):
                    self.repo.add(
                        Notification(
                            notification_type=NotificationType.UNUSED_LICENSES,
                            title=f"Unused licenses: {detail.subscription_name}",
                            description=(
                                f"{detail.subscription_name} has 0 of {detail.total_licenses} licenses assigned."
                            ),
                            related_subscription_id=detail.id,
                        )
                    )
                    created_count += 1
            elif detail.is_low_utilization:
                if not self.repo.exists_unread_for_entity(
                    notification_type=NotificationType.LOW_LICENSE_UTILIZATION,
                    related_subscription_id=detail.id,
                ):
                    self.repo.add(
                        Notification(
                            notification_type=NotificationType.LOW_LICENSE_UTILIZATION,
                            title=f"Low utilization: {detail.subscription_name}",
                            description=(
                                f"Only {detail.used_licenses} of {detail.total_licenses} seats "
                                f"({detail.utilization_percentage}%) are utilized, below the "
                                f"{org_settings.low_utilization_threshold_pct}% threshold."
                            ),
                            related_subscription_id=detail.id,
                        )
                    )
                    created_count += 1

        if (
            org_settings.monthly_tech_budget > Decimal("0.00")
            and expenses.monthly_expense_total >= org_settings.monthly_tech_budget * Decimal("0.90")
            and not self.repo.exists_unread_for_entity(
                notification_type=NotificationType.BUDGET_THRESHOLD,
                due_date=today.replace(day=1),
            )
        ):
            self.repo.add(
                Notification(
                    notification_type=NotificationType.BUDGET_THRESHOLD,
                    title="Monthly IT budget threshold reached",
                    description=(
                        f"Active recurring subscription spend ({org_settings.currency_code} "
                        f"{expenses.monthly_expense_total}) has reached >=90% of the "
                        f"{org_settings.currency_code} {org_settings.monthly_tech_budget} budget."
                    ),
                    due_date=today.replace(day=1),
                )
            )
            created_count += 1

        self.db.commit()
        return NotificationSyncResponse(
            created_count=created_count,
            unread_count=self.repo.count_unread(),
        )
