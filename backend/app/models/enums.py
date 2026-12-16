"""Domain enumerations shared across ORM models and schemas."""

from enum import StrEnum


class EmploymentStatus(StrEnum):
    ACTIVE = "active"
    ON_LEAVE = "on_leave"
    OFFBOARDED = "offboarded"


class AssetStatus(StrEnum):
    AVAILABLE = "available"
    ASSIGNED = "assigned"
    UNDER_MAINTENANCE = "under_maintenance"
    RETIRED = "retired"


class AssetCategory(StrEnum):
    LAPTOP = "laptop"
    DESKTOP = "desktop"
    MOBILE_PHONE = "mobile_phone"
    MONITOR = "monitor"
    NETWORKING_EQUIPMENT = "networking_equipment"
    ACCESSORIES = "accessories"
    OTHER = "other"


class SubscriptionCategory(StrEnum):
    PRODUCTIVITY_SOFTWARE = "Productivity Software"
    CLOUD_INFRASTRUCTURE = "Cloud Infrastructure"
    ARTIFICIAL_INTELLIGENCE = "Artificial Intelligence"
    DEVELOPER_TOOLS = "Developer Tools"
    SECURITY = "Security"
    DOMAIN_AND_HOSTING = "Domain and Hosting"
    COMMUNICATION = "Communication"
    OTHER = "Other"


class BillingCycle(StrEnum):
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    HALF_YEARLY = "half_yearly"
    YEARLY = "yearly"


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class NotificationType(StrEnum):
    WARRANTY_EXPIRING = "warranty_expiring"
    SUBSCRIPTION_RENEWAL = "subscription_renewal"
    LOW_LICENSE_UTILIZATION = "low_license_utilization"
    UNUSED_LICENSES = "unused_licenses"
    ASSET_UNDER_MAINTENANCE = "asset_under_maintenance"
    BUDGET_THRESHOLD = "budget_threshold"
    SYSTEM = "system"
