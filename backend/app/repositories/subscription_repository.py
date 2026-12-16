"""Subscription and renewal history repository with sorting and locking."""

from datetime import date
from uuid import UUID

from sqlalchemy import asc, desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.models.history import SubscriptionRenewalHistory
from app.models.subscription import Subscription
from app.repositories.base import BaseRepository

_SUBSCRIPTION_SORT_COLUMNS = {
    "next_renewal_date": Subscription.next_renewal_date,
    "subscription_cost": Subscription.subscription_cost,
    "subscription_name": Subscription.subscription_name,
    "created_at": Subscription.created_at,
}


class SubscriptionRepository(BaseRepository[Subscription]):
    def __init__(self, db: Session) -> None:
        super().__init__(db, Subscription)

    def get_by_id_for_update(self, subscription_id: UUID) -> Subscription | None:
        """Acquire a row-level lock on the subscription before renewal mutation."""
        stmt = select(Subscription).where(Subscription.id == subscription_id).with_for_update()
        return self.db.execute(stmt).scalar_one_or_none()

    def get_by_name_and_provider(self, name: str, provider: str) -> Subscription | None:
        stmt = select(Subscription).where(
            Subscription.subscription_name == name.strip(),
            Subscription.service_provider == provider.strip(),
        )
        return self.db.execute(stmt).scalar_one_or_none()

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
    ) -> tuple[list[Subscription], int]:
        stmt = select(Subscription)
        count_stmt = select(func.count(Subscription.id))

        filters = []
        if search:
            term = f"%{search.strip()}%"
            filters.append(
                or_(
                    Subscription.subscription_name.ilike(term),
                    Subscription.service_provider.ilike(term),
                )
            )
        if category:
            filters.append(Subscription.subscription_category == category)
        if billing_cycle:
            filters.append(Subscription.billing_cycle == billing_cycle)
        if status:
            filters.append(Subscription.subscription_status == status)

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        sort_col = _SUBSCRIPTION_SORT_COLUMNS.get(sort_by, Subscription.next_renewal_date)
        order_expr = desc(sort_col).nulls_last() if sort_order.lower() == "desc" else asc(sort_col).nulls_last()

        total = int(self.db.execute(count_stmt).scalar_one())
        items = list(
            self.db.execute(
                stmt.order_by(order_expr, Subscription.subscription_name.asc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
            .scalars()
            .all()
        )
        return items, total

    def list_all_active(self) -> list[Subscription]:
        stmt = select(Subscription).where(Subscription.subscription_status == SubscriptionStatus.ACTIVE)
        return list(self.db.execute(stmt).scalars().all())

    def list_all(self) -> list[Subscription]:
        stmt = select(Subscription).order_by(Subscription.subscription_name.asc())
        return list(self.db.execute(stmt).scalars().all())

    def list_upcoming_renewals(self, from_date: date, to_date: date) -> list[Subscription]:
        stmt = (
            select(Subscription)
            .where(
                Subscription.subscription_status == SubscriptionStatus.ACTIVE,
                Subscription.next_renewal_date.is_not(None),
                Subscription.next_renewal_date >= from_date,
                Subscription.next_renewal_date <= to_date,
            )
            .order_by(Subscription.next_renewal_date.asc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_renewal_history(self, subscription_id: UUID) -> list[SubscriptionRenewalHistory]:
        stmt = (
            select(SubscriptionRenewalHistory)
            .options(joinedload(SubscriptionRenewalHistory.performed_by_user))
            .where(SubscriptionRenewalHistory.subscription_id == subscription_id)
            .order_by(SubscriptionRenewalHistory.renewed_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())
