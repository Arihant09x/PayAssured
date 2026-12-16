"""Shared financial, renewal calendar, date, and pagination utilities."""

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from app.core.config import get_settings
from app.models.enums import BillingCycle

TWO_DP = Decimal("0.01")


def quantize_money(amount: Decimal) -> Decimal:
    """Round a Decimal monetary amount to 2 decimal places using HALF_UP."""
    return amount.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def normalize_monthly_cost(cost: Decimal, billing_cycle: BillingCycle) -> Decimal:
    """Convert a subscription's recurring cost into its monthly equivalent."""
    if billing_cycle == BillingCycle.MONTHLY:
        return quantize_money(cost)
    if billing_cycle == BillingCycle.QUARTERLY:
        return quantize_money(cost / Decimal("3"))
    if billing_cycle == BillingCycle.HALF_YEARLY:
        return quantize_money(cost / Decimal("6"))
    if billing_cycle == BillingCycle.YEARLY:
        return quantize_money(cost / Decimal("12"))
    return Decimal("0.00")


def normalize_annual_cost(cost: Decimal, billing_cycle: BillingCycle) -> Decimal:
    """Convert a subscription's recurring cost into its annual equivalent."""
    if billing_cycle == BillingCycle.MONTHLY:
        return quantize_money(cost * Decimal("12"))
    if billing_cycle == BillingCycle.QUARTERLY:
        return quantize_money(cost * Decimal("4"))
    if billing_cycle == BillingCycle.HALF_YEARLY:
        return quantize_money(cost * Decimal("2"))
    if billing_cycle == BillingCycle.YEARLY:
        return quantize_money(cost)
    return Decimal("0.00")


def calculate_next_renewal_date(base_date: date, billing_cycle: BillingCycle) -> date:
    """Compute the next calendar renewal date using dateutil.relativedelta."""
    if billing_cycle == BillingCycle.MONTHLY:
        return base_date + relativedelta(months=1)
    if billing_cycle == BillingCycle.QUARTERLY:
        return base_date + relativedelta(months=3)
    if billing_cycle == BillingCycle.HALF_YEARLY:
        return base_date + relativedelta(months=6)
    if billing_cycle == BillingCycle.YEARLY:
        return base_date + relativedelta(years=1)
    raise ValueError(f"Unsupported billing cycle: {billing_cycle}")


def compute_utilization_pct(used: int, total: int) -> Decimal:
    """Calculate license utilization percentage (0.00 to 100.00)."""
    if total <= 0:
        return Decimal("0.00")
    pct = (Decimal(used) / Decimal(total)) * Decimal("100")
    return quantize_money(pct)


def current_local_date() -> date:
    """Return today's date in the configured application timezone (Asia/Kolkata)."""
    tz = ZoneInfo(get_settings().timezone)
    return datetime.now(tz).date()


def calculate_total_pages(total: int, page_size: int) -> int:
    """Return ceiling page count (minimum 1 for consistent UI pagination)."""
    if total <= 0:
        return 1
    return (total + page_size - 1) // page_size
