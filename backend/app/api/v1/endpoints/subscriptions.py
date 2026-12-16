"""Subscription management and calendar-based renewal API endpoints."""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import BillingCycle, SubscriptionCategory, SubscriptionStatus
from app.models.user import User
from app.schemas.common import ApiResponse, PaginatedResponse
from app.schemas.subscription import (
    SubscriptionCreate,
    SubscriptionRenewalHistoryResponse,
    SubscriptionRenewRequest,
    SubscriptionResponse,
    SubscriptionUpdate,
)
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.get("", response_model=ApiResponse[PaginatedResponse[SubscriptionResponse]])
def list_subscriptions(
    search: str | None = Query(default=None, max_length=100),
    category: SubscriptionCategory | None = Query(default=None),
    billing_cycle: BillingCycle | None = Query(default=None),
    status_filter: SubscriptionStatus | None = Query(default=None, alias="status"),
    sort_by: Literal["next_renewal_date", "subscription_cost", "subscription_name", "created_at"] = Query(
        default="next_renewal_date"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="asc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[PaginatedResponse[SubscriptionResponse]]:
    result = SubscriptionService(db).list_subscriptions(
        search=search,
        category=category,
        billing_cycle=billing_cycle,
        status=status_filter,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return ApiResponse(message="Subscriptions retrieved successfully", data=result)


@router.get("/{subscription_id}", response_model=ApiResponse[SubscriptionResponse])
def get_subscription(
    subscription_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[SubscriptionResponse]:
    return ApiResponse(
        message="Subscription retrieved successfully",
        data=SubscriptionService(db).get_subscription(subscription_id),
    )


@router.post("", response_model=ApiResponse[SubscriptionResponse], status_code=status.HTTP_201_CREATED)
def create_subscription(
    payload: SubscriptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[SubscriptionResponse]:
    subscription = SubscriptionService(db).create_subscription(payload, actor_user_id=current_user.id)
    return ApiResponse(message="Subscription created successfully", data=subscription)


@router.patch("/{subscription_id}", response_model=ApiResponse[SubscriptionResponse])
def update_subscription(
    subscription_id: UUID,
    payload: SubscriptionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[SubscriptionResponse]:
    subscription = SubscriptionService(db).update_subscription(
        subscription_id,
        payload,
        actor_user_id=current_user.id,
    )
    return ApiResponse(message="Subscription updated successfully", data=subscription)


@router.post("/{subscription_id}/renew", response_model=ApiResponse[SubscriptionResponse])
def renew_subscription(
    subscription_id: UUID,
    payload: SubscriptionRenewRequest | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[SubscriptionResponse]:
    subscription = SubscriptionService(db).renew_subscription(
        subscription_id,
        payload or SubscriptionRenewRequest(),
        actor_user_id=current_user.id,
    )
    return ApiResponse(message="Subscription renewed successfully", data=subscription)


@router.get(
    "/{subscription_id}/history",
    response_model=ApiResponse[list[SubscriptionRenewalHistoryResponse]],
)
def get_subscription_renewal_history(
    subscription_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[SubscriptionRenewalHistoryResponse]]:
    return ApiResponse(
        message="Subscription renewal history retrieved successfully",
        data=SubscriptionService(db).get_renewal_history(subscription_id),
    )
