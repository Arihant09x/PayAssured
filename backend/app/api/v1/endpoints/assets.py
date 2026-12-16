"""IT Asset inventory, QR code, and row-locked assignment API endpoints."""

import base64
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import UserRole
from app.dependencies.auth import get_current_user, require_roles
from app.models.enums import AssetCategory, AssetStatus
from app.models.user import User
from app.schemas.asset import (
    AssetAssignmentHistoryResponse,
    AssetAssignRequest,
    AssetCreate,
    AssetResponse,
    AssetUnassignRequest,
    AssetUpdate,
    PublicAssetResponse,
)
from app.schemas.common import ApiResponse, PaginatedResponse
from app.services.asset_service import AssetService

router = APIRouter(prefix="/assets", tags=["Assets"])
public_router = APIRouter(prefix="/public/assets", tags=["Public assets"])


@public_router.get("/{token}", response_model=ApiResponse[PublicAssetResponse])
def get_public_asset(token: str, db: Session = Depends(get_db)) -> Response:
    from fastapi.responses import JSONResponse

    result = AssetService(db).get_public_asset(token)
    return JSONResponse(
        content={"message": "Public asset information retrieved", "data": result.model_dump(mode="json")},
        headers={"Cache-Control": "no-store, max-age=0", "X-Robots-Tag": "noindex, nofollow"},
    )


@router.post("/{asset_id}/public-access")
def create_public_asset_access(
    asset_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[dict[str, str]]:
    public_url, qr_png = AssetService(db).create_public_access(asset_id)
    return ApiResponse(message="Public QR access enabled", data={
        "public_url": public_url,
        "qr_png_base64": base64.b64encode(qr_png).decode("ascii"),
    })


@router.delete("/{asset_id}/public-access", status_code=status.HTTP_204_NO_CONTENT)
def revoke_public_asset_access(
    asset_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.ADMIN)),
) -> Response:
    AssetService(db).revoke_public_access(asset_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=ApiResponse[PaginatedResponse[AssetResponse]])
def list_assets(
    search: str | None = Query(default=None, max_length=100),
    category: AssetCategory | None = Query(default=None),
    status_filter: AssetStatus | None = Query(default=None, alias="status"),
    assigned_employee_id: UUID | None = Query(default=None),
    sort_by: Literal["purchase_price", "purchase_date", "asset_code", "created_at"] = Query(
        default="created_at"
    ),
    sort_order: Literal["asc", "desc"] = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[PaginatedResponse[AssetResponse]]:
    result = AssetService(db).list_assets(
        search=search,
        category=category,
        status=status_filter,
        assigned_employee_id=assigned_employee_id,
        sort_by=sort_by,
        sort_order=sort_order,
        page=page,
        page_size=page_size,
    )
    return ApiResponse(message="Assets retrieved successfully", data=result)


@router.get("/{asset_id}", response_model=ApiResponse[AssetResponse])
def get_asset(
    asset_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[AssetResponse]:
    return ApiResponse(
        message="Asset retrieved successfully",
        data=AssetService(db).get_asset(asset_id),
    )


@router.post("", response_model=ApiResponse[AssetResponse], status_code=status.HTTP_201_CREATED)
def create_asset(
    payload: AssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[AssetResponse]:
    asset = AssetService(db).create_asset(payload, actor_user_id=current_user.id)
    return ApiResponse(message="Asset created successfully", data=asset)


@router.patch("/{asset_id}", response_model=ApiResponse[AssetResponse])
def update_asset(
    asset_id: UUID,
    payload: AssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
) -> ApiResponse[AssetResponse]:
    asset = AssetService(db).update_asset(asset_id, payload, actor_user_id=current_user.id)
    return ApiResponse(message="Asset updated successfully", data=asset)


@router.post("/{asset_id}/assign", response_model=ApiResponse[AssetResponse])
def assign_asset(
    asset_id: UUID,
    payload: AssetAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> ApiResponse[AssetResponse]:
    asset = AssetService(db).assign_asset(asset_id, payload, actor_user_id=current_user.id)
    return ApiResponse(message="Asset assigned successfully", data=asset)


@router.post("/{asset_id}/unassign", response_model=ApiResponse[AssetResponse])
def unassign_asset(
    asset_id: UUID,
    payload: AssetUnassignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> ApiResponse[AssetResponse]:
    asset = AssetService(db).unassign_asset(asset_id, payload, actor_user_id=current_user.id)
    return ApiResponse(message="Asset unassigned successfully", data=asset)


@router.get("/{asset_id}/history", response_model=ApiResponse[list[AssetAssignmentHistoryResponse]])
def get_asset_assignment_history(
    asset_id: UUID,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ApiResponse[list[AssetAssignmentHistoryResponse]]:
    return ApiResponse(
        message="Asset assignment history retrieved successfully",
        data=AssetService(db).get_assignment_history(asset_id),
    )


