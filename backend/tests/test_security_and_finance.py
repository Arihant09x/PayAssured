"""Unit tests for Argon2id hashing, JWT lifecycle, Decimal math, and relativedelta renewals."""

from datetime import date
from decimal import Decimal

from app.core.permissions import UserRole
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.enums import BillingCycle
from app.utils.finance import (
    calculate_next_renewal_date,
    compute_utilization_pct,
    normalize_annual_cost,
    normalize_monthly_cost,
)


def test_argon2_password_hashing_and_verification() -> None:
    raw = "S3cure!Pass#2026"
    hashed = hash_password(raw)
    assert hashed.startswith("$argon2")
    assert verify_password(raw, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_access_and_refresh_tokens_include_jti() -> None:
    access = create_access_token("user-123", UserRole.ADMIN.value)
    refresh = create_refresh_token("user-123", UserRole.ADMIN.value)

    access_payload = decode_token(access, expected_type="access")
    refresh_payload = decode_token(refresh, expected_type="refresh")

    assert access_payload["sub"] == "user-123"
    assert access_payload["role"] == "admin"
    assert "jti" in access_payload
    assert refresh_payload["sub"] == "user-123"
    assert "jti" in refresh_payload


def test_monthly_and_annual_cost_normalization() -> None:
    assert normalize_monthly_cost(Decimal("9000.00"), BillingCycle.MONTHLY) == Decimal("9000.00")
    assert normalize_monthly_cost(Decimal("9000.00"), BillingCycle.QUARTERLY) == Decimal("3000.00")
    assert normalize_monthly_cost(Decimal("12000.00"), BillingCycle.HALF_YEARLY) == Decimal("2000.00")
    assert normalize_monthly_cost(Decimal("12000.00"), BillingCycle.YEARLY) == Decimal("1000.00")

    assert normalize_annual_cost(Decimal("1000.00"), BillingCycle.MONTHLY) == Decimal("12000.00")
    assert normalize_annual_cost(Decimal("3000.00"), BillingCycle.QUARTERLY) == Decimal("12000.00")
    assert normalize_annual_cost(Decimal("6000.00"), BillingCycle.HALF_YEARLY) == Decimal("12000.00")
    assert normalize_annual_cost(Decimal("12000.00"), BillingCycle.YEARLY) == Decimal("12000.00")


def test_relativedelta_renewal_cycles_and_month_end_dates() -> None:
    assert calculate_next_renewal_date(date(2027, 1, 15), BillingCycle.MONTHLY) == date(2027, 2, 15)
    assert calculate_next_renewal_date(date(2027, 1, 31), BillingCycle.MONTHLY) == date(2027, 2, 28)
    assert calculate_next_renewal_date(date(2024, 1, 31), BillingCycle.MONTHLY) == date(2024, 2, 29)
    assert calculate_next_renewal_date(date(2027, 1, 31), BillingCycle.QUARTERLY) == date(2027, 4, 30)
    assert calculate_next_renewal_date(date(2027, 1, 15), BillingCycle.HALF_YEARLY) == date(2027, 7, 15)
    assert calculate_next_renewal_date(date(2024, 2, 29), BillingCycle.YEARLY) == date(2025, 2, 28)


def test_license_utilization_percentage() -> None:
    assert compute_utilization_pct(0, 12) == Decimal("0.00")
    assert compute_utilization_pct(7, 25) == Decimal("28.00")
    assert compute_utilization_pct(10, 0) == Decimal("0.00")
