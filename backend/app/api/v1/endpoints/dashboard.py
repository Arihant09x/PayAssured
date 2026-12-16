"""Executive dashboard analytics endpoints."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import (
    DashboardExpensesResponse,
    DashboardSummaryResponse,
    ExpiringWarrantyItem,
    UpcomingRenewalItem,
)
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=ApiResponse[DashboardSummaryResponse])
def get_dashboard_summary(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[DashboardSummaryResponse]:
    return ApiResponse(
        message="Dashboard summary retrieved successfully",
        data=DashboardService(db).get_summary(),
    )


@router.get("/expenses", response_model=ApiResponse[DashboardExpensesResponse])
def get_dashboard_expenses(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[DashboardExpensesResponse]:
    return ApiResponse(
        message="Subscription expense breakdown retrieved successfully",
        data=DashboardService(db).get_expenses(),
    )


@router.get("/upcoming-renewals", response_model=ApiResponse[list[UpcomingRenewalItem]])
def get_upcoming_renewals(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[UpcomingRenewalItem]]:
    return ApiResponse(
        message="Upcoming renewals retrieved successfully",
        data=DashboardService(db).get_upcoming_renewals(days=days),
    )


@router.get("/warranty-expiry", response_model=ApiResponse[list[ExpiringWarrantyItem]])
def get_warranty_expiry(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[ExpiringWarrantyItem]]:
    return ApiResponse(
        message="Expiring asset warranties retrieved successfully",
        data=DashboardService(db).get_warranty_expiry(days=days),
    )
