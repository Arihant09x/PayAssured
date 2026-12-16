"""Software subscription management and calendar-based renewal service."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.models.history import SubscriptionRenewalHistory
from app.models.subscription import Subscription
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.common import PaginatedResponse
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionRenewalHistoryResponse,
    SubscriptionRenewRequest,
    SubscriptionResponse,
    SubscriptionUpdate,
)
from app.services.audit_service import AuditService
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService
from app.utils.exceptions import ConflictError, DomainError, NotFoundError
from app.utils.finance import calculate_next_renewal_date, calculate_total_pages


class SubscriptionService:
    """Handles SaaS subscriptions, calendar-based renewals, and utilization metrics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SubscriptionRepository(db)
        self.audit = AuditService(db)
        self.expense_service = ExpenseService(db)
        self.settings_service = SettingsService(db)

    def list_subscriptions(
        self,
        *,
        search: str | None = None,
        category: SubscriptionCategory | None = None,
        billing_cycle: BillingCycle | None = None,
        status: SubscriptionStatus | None = None,
        sort_by: str = "next_renewal_date",
        sort_order: str = "asc",
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[SubscriptionResponse]:
        threshold = self.settings_service.get_or_initialize_settings().low_utilization_threshold_pct
        items, total = self.repo.list_subscriptions(
            search=search,
            category=category,
            billing_cycle=billing_cycle,
            status=status,
            sort_by=sort_by,
            sort_order=sort_order,
            page=page,
            page_size=page_size,
        )
        return PaginatedResponse(
            items=[self._to_response(item, threshold) for item in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=calculate_total_pages(total, page_size),
        )

    def get_subscription(self, subscription_id: UUID) -> SubscriptionResponse:
        subscription = self.repo.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found", error_code="SUBSCRIPTION_NOT_FOUND")
        threshold = self.settings_service.get_or_initialize_settings().low_utilization_threshold_pct
        return self._to_response(subscription, threshold)

    def create_subscription(
        self,
        payload: SubscriptionCreate,
        actor_user_id: UUID | None,
    ) -> SubscriptionResponse:
        name = payload.subscription_name.strip()
        provider = payload.service_provider.strip()
        if self.repo.get_by_name_and_provider(name, provider):
            raise ConflictError(
                f"Subscription '{name}' from '{provider}' already exists",
                error_code="DUPLICATE_SUBSCRIPTION",
            )

        next_renewal = payload.next_renewal_date or calculate_next_renewal_date(
            payload.subscription_start_date,
            payload.billing_cycle,
        )

        subscription = Subscription(
            subscription_name=name,
            service_provider=provider,
            subscription_category=payload.subscription_category,
            subscription_cost=payload.subscription_cost,
            billing_cycle=payload.billing_cycle,
            subscription_start_date=payload.subscription_start_date,
            next_renewal_date=next_renewal,
            total_licenses=payload.total_licenses,
            used_licenses=payload.used_licenses,
            subscription_status=payload.subscription_status,
            auto_renewal=payload.auto_renewal,
            notes=payload.notes,
        )
        self.repo.add(subscription)
        self.audit.record(
            actor_user_id=actor_user_id,
            action="create",
            entity_type="subscription",
            entity_id=subscription.id,
            summary=f"Added subscription {subscription.subscription_name} ({subscription.service_provider})",
        )
        self.db.commit()
        self.db.refresh(subscription)
        threshold = self.settings_service.get_or_initialize_settings().low_utilization_threshold_pct
        return self._to_response(subscription, threshold)

    def update_subscription(
        self,
        subscription_id: UUID,
        payload: SubscriptionUpdate,
        actor_user_id: UUID | None,
    ) -> SubscriptionResponse:
        subscription = self.repo.get_by_id_for_update(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found", error_code="SUBSCRIPTION_NOT_FOUND")

        updates = payload.model_dump(exclude_unset=True)
        new_total = updates.get("total_licenses", subscription.total_licenses)
        new_used = updates.get("used_licenses", subscription.used_licenses)
        if new_used > new_total:
            raise DomainError(
                "used_licenses cannot exceed total_licenses",
                status_code=422,
                error_code="INVALID_LICENSE_COUNT",
            )

        eff_start = updates.get("subscription_start_date", subscription.subscription_start_date)
        eff_renewal = updates.get("next_renewal_date", subscription.next_renewal_date)
        if eff_renewal is not None and eff_renewal < eff_start:
            raise DomainError(
                "next_renewal_date cannot precede subscription_start_date",
                status_code=422,
                error_code="INVALID_RENEWAL_DATE",
            )

        for field, value in updates.items():
            setattr(subscription, field, value.strip() if isinstance(value, str) else value)

        self.audit.record(
            actor_user_id=actor_user_id,
            action="update",
            entity_type="subscription",
            entity_id=subscription.id,
            summary=f"Updated subscription {subscription.subscription_name}",
            details={"updated_fields": list(updates.keys())},
        )
        self.db.commit()
        self.db.refresh(subscription)
        threshold = self.settings_service.get_or_initialize_settings().low_utilization_threshold_pct
        return self._to_response(subscription, threshold)

    def renew_subscription(
        self,
        subscription_id: UUID,
        payload: SubscriptionRenewRequest,
        actor_user_id: UUID | None,
    ) -> SubscriptionResponse:
        """Atomically renew an Active subscription using calendar relativedelta rules."""
        subscription = self.repo.get_by_id_for_update(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found", error_code="SUBSCRIPTION_NOT_FOUND")
        if subscription.subscription_status != SubscriptionStatus.ACTIVE:
            raise ConflictError(
                f"Only active subscriptions can be renewed (current status: '{subscription.subscription_status.value}')",
                error_code="SUBSCRIPTION_NOT_ACTIVE",
            )

        previous_renewal_date = subscription.next_renewal_date
        base_date = subscription.next_renewal_date or subscription.subscription_start_date
        calculated_next_date = calculate_next_renewal_date(base_date, subscription.billing_cycle)

        previous_cost = subscription.subscription_cost
        new_cost = payload.new_cost if payload.new_cost is not None else previous_cost

        subscription.next_renewal_date = calculated_next_date
        subscription.subscription_cost = new_cost

        renewal_entry = SubscriptionRenewalHistory(
            subscription_id=subscription.id,
            previous_renewal_date=previous_renewal_date,
            new_renewal_date=calculated_next_date,
            previous_cost=previous_cost,
            new_cost=new_cost,
            renewed_at=datetime.now(UTC),
            performed_by_user_id=actor_user_id,
            notes=payload.notes,
        )
        self.db.add(renewal_entry)

        self.audit.record(
            actor_user_id=actor_user_id,
            action="renew",
            entity_type="subscription",
            entity_id=subscription.id,
            summary=f"Renewed {subscription.subscription_name} until {calculated_next_date.isoformat()}",
            details={
                "billing_cycle": subscription.billing_cycle.value,
                "previous_renewal_date": previous_renewal_date.isoformat() if previous_renewal_date else None,
                "new_renewal_date": calculated_next_date.isoformat(),
                "previous_cost": str(previous_cost),
                "new_cost": str(new_cost),
            },
        )
        self.db.commit()
        self.db.refresh(subscription)
        threshold = self.settings_service.get_or_initialize_settings().low_utilization_threshold_pct
        return self._to_response(subscription, threshold)

    def get_renewal_history(self, subscription_id: UUID) -> list[SubscriptionRenewalHistoryResponse]:
        subscription = self.repo.get_by_id(subscription_id)
        if not subscription:
            raise NotFoundError("Subscription not found", error_code="SUBSCRIPTION_NOT_FOUND")

        rows = self.repo.list_renewal_history(subscription_id)
        return [
            SubscriptionRenewalHistoryResponse(
                id=row.id,
                subscription_id=row.subscription_id,
                previous_renewal_date=row.previous_renewal_date,
                new_renewal_date=row.new_renewal_date,
                previous_cost=row.previous_cost,
                new_cost=row.new_cost,
                renewed_at=row.renewed_at,
                performed_by_user_id=row.performed_by_user_id,
                performed_by_name=row.performed_by_user.full_name if row.performed_by_user else None,
                notes=row.notes,
            )
            for row in rows
        ]

    def _to_response(self, sub: Subscription, low_threshold_pct: int) -> SubscriptionResponse:
        metrics = self.expense_service.build_subscription_metrics(sub, low_threshold_pct)
        return SubscriptionResponse(
            id=sub.id,
            subscription_name=sub.subscription_name,
            service_provider=sub.service_provider,
            subscription_category=sub.subscription_category,
            subscription_cost=sub.subscription_cost,
            billing_cycle=sub.billing_cycle,
            subscription_start_date=sub.subscription_start_date,
            next_renewal_date=sub.next_renewal_date,
            total_licenses=sub.total_licenses,
            used_licenses=sub.used_licenses,
            subscription_status=sub.subscription_status,
            auto_renewal=sub.auto_renewal,
            notes=sub.notes,
            utilization_percentage=metrics.utilization_percentage,
            unused_licenses=metrics.unused_licenses,
            is_low_utilization=metrics.is_low_utilization,
            monthly_equivalent_cost=metrics.monthly_equivalent_cost,
            annual_equivalent_cost=metrics.annual_equivalent_cost,
            estimated_monthly_unused_cost=metrics.estimated_monthly_unused_cost,
            created_at=sub.created_at,
            updated_at=sub.updated_at,
        )
