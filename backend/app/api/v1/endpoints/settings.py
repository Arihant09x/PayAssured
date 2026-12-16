"""Organization settings and monthly technology budget endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_current_user, require_roles
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.dashboard import BudgetStatusSummary
from app.schemas.setting import SettingsResponse, SettingsUpdate
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService

router = APIRouter(prefix="/settings", tags=["Settings"])


@router.get("", response_model=ApiResponse[SettingsResponse])
def get_settings(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[SettingsResponse]:
    return ApiResponse(
        message="Organization settings retrieved successfully",
        data=SettingsService(db).get_settings(),
    )


@router.patch("", response_model=ApiResponse[SettingsResponse])
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[SettingsResponse]:
    updated = SettingsService(db).update_settings(payload, actor_user_id=current_user.id)
    return ApiResponse(message="Organization settings updated successfully", data=updated)


@router.get("/budget", response_model=ApiResponse[BudgetStatusSummary])
def get_budget_status(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[BudgetStatusSummary]:
    expenses = ExpenseService(db).get_expenses_breakdown()
    return ApiResponse(
        message="Monthly technology budget status retrieved successfully",
        data=expenses.budget_status,
    )
