"""Shared schema mixins, standard API response envelopes, and pagination."""

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORMBaseSchema(BaseModel):
    """Base schema configured for SQLAlchemy 2.0 attribute loading."""

    model_config = ConfigDict(from_attributes=True)


class ApiResponse(BaseModel, Generic[T]):
    """Standardized JSON envelope for all successful API responses."""

    success: bool = True
    message: str
    data: T


class ErrorResponse(BaseModel):
    """Standardized JSON envelope for all API error responses."""

    success: bool = False
    message: str
    error_code: str


class PaginatedResponse(BaseModel, Generic[T]):
    """Standard paginated payload."""

    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class MessagePayload(BaseModel):
    """Lightweight detail payload for operational actions."""

    detail: str
