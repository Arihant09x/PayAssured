"""Reporting, rule-based cost recommendations, and CSV export endpoints."""

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.common import ApiResponse
from app.schemas.report import CostRecommendationItem, ReportsOverviewResponse
from app.services.recommendation_service import RecommendationService
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/overview", response_model=ApiResponse[ReportsOverviewResponse])
def get_reports_overview(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[ReportsOverviewResponse]:
    return ApiResponse(
        message="Reports overview retrieved successfully",
        data=ReportService(db).get_overview(),
    )


@router.get("/recommendations", response_model=ApiResponse[list[CostRecommendationItem]])
def get_cost_recommendations(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[CostRecommendationItem]]:
    return ApiResponse(
        message="Cost optimization recommendations generated successfully",
        data=RecommendationService(db).generate(),
    )


@router.get("/export/assets")
def export_assets_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    csv_payload = ReportService(db).export_assets_csv()
    return Response(
        content=csv_payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="payassured-assets-report.csv"'},
    )


@router.get("/export/employees")
def export_employees_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    csv_payload = ReportService(db).export_employees_csv()
    return Response(
        content=csv_payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="payassured-employees-report.csv"'},
    )


@router.get("/export/subscriptions")
@router.get("/subscriptions/export", include_in_schema=False)
def export_subscriptions_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    csv_payload = ReportService(db).export_subscriptions_csv()
    return Response(
        content=csv_payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="payassured-subscriptions-report.csv"'},
    )


@router.get("/export/expenses")
def export_expenses_csv(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    csv_payload = ReportService(db).export_expenses_csv()
    return Response(
        content=csv_payload,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="payassured-expenses-report.csv"'},
    )
