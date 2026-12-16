"""Idempotent database seed script for PayAssured IT Asset & Subscription Manager."""

import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select

from app.core.database import db_session_scope
from app.models.asset import Asset
from app.models.employee import Employee
from app.models.enums import (
    AssetCategory,
    AssetStatus,
    BillingCycle,
    EmploymentStatus,
    SubscriptionCategory,
    SubscriptionStatus,
)
from app.models.history import AssetAssignmentHistory, SubscriptionRenewalHistory
from app.models.setting import OrganizationSetting
from app.models.subscription import Subscription
from app.models.user import User
from app.repositories.asset_repository import AssetRepository
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.governance_repository import SettingsRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.utils.finance import current_local_date

logger = logging.getLogger(__name__)


def seed_database() -> None:
    """Populate realistic fictional IT assets, employees, and SaaS subscriptions idempotently."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    today = current_local_date()
    now = datetime.now(UTC)

    with db_session_scope() as db:
        emp_repo = EmployeeRepository(db)
        asset_repo = AssetRepository(db)
        sub_repo = SubscriptionRepository(db)
        settings_repo = SettingsRepository(db)
        audit = AuditService(db)

        admin_user = db.execute(select(User).limit(1)).scalar_one_or_none()
        actor_id = admin_user.id if admin_user else None

        # 1. Organization settings (idempotent singleton)
        if settings_repo.get_singleton() is None:
            settings_repo.add(
                OrganizationSetting(
                    organization_name="PayAssured Technologies Pvt. Ltd.",
                    currency_code="INR",
                    monthly_tech_budget=Decimal("450000.00"),
                    warranty_alert_days=30,
                    renewal_alert_days=30,
                    low_utilization_threshold_pct=50,
                    updated_by_user_id=actor_id,
                )
            )
            logger.info("Seeded organization settings.")

        # 2. Employees (7 fictional employees across diverse departments)
        employee_specs = [
            ("EMP-1001", "Aarav Kulkarni", "aarav.kulkarni@payassured.example", "Engineering", EmploymentStatus.ACTIVE),
            ("EMP-1002", "Meera Nair", "meera.nair@payassured.example", "Finance", EmploymentStatus.ACTIVE),
            ("EMP-1003", "Rohan Deshmukh", "rohan.deshmukh@payassured.example", "Security & Compliance", EmploymentStatus.ACTIVE),
            ("EMP-1004", "Ananya Iyer", "ananya.iyer@payassured.example", "Product Design", EmploymentStatus.ACTIVE),
            ("EMP-1005", "Vikram Malhotra", "vikram.malhotra@payassured.example", "Operations", EmploymentStatus.ACTIVE),
            ("EMP-1006", "Sneha Chatterjee", "sneha.chatterjee@payassured.example", "People Operations", EmploymentStatus.ON_LEAVE),
            ("EMP-1007", "Kabir Verma", "kabir.verma@payassured.example", "Engineering", EmploymentStatus.ACTIVE),
        ]

        employees_by_code: dict[str, Employee] = {}
        created_emps = 0
        for emp_code, name, email, dept, emp_status in employee_specs:
            existing_emp = emp_repo.get_by_employee_code(emp_code)
            if existing_emp is None:
                existing_emp = Employee(
                    employee_id=emp_code,
                    employee_name=name,
                    email=email,
                    department=dept,
                    employment_status=emp_status,
                )
                emp_repo.add(existing_emp)
                created_emps += 1
            employees_by_code[emp_code] = existing_emp

        # 3. IT Assets (12 assets across all 7 categories, all 4 statuses, and upcoming warranty expiries)
        asset_specs = [
            {
                "asset_code": "AST-2026-001",
                "asset_name": "MacBook Pro 14 M3 Pro",
                "asset_category": AssetCategory.LAPTOP,
                "brand": "Apple",
                "model": "MacBook Pro 14 (M3 Pro, 36GB)",
                "serial_number": "SN-APL-MBP14-9001",
                "purchase_date": today - timedelta(days=340),
                "purchase_price": Decimal("219000.00"),
                "warranty_expiry_date": today + timedelta(days=14),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1001",
                "notes": "Primary engineering workstation",
            },
            {
                "asset_code": "AST-2026-002",
                "asset_name": "ThinkPad X1 Carbon Gen 11",
                "asset_category": AssetCategory.LAPTOP,
                "brand": "Lenovo",
                "model": "ThinkPad X1 Carbon G11",
                "serial_number": "SN-LNV-X1C-9002",
                "purchase_date": today - timedelta(days=355),
                "purchase_price": Decimal("148500.00"),
                "warranty_expiry_date": today + timedelta(days=9),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1002",
                "notes": "Finance ERP & audit workstation",
            },
            {
                "asset_code": "AST-2026-003",
                "asset_name": "Dell UltraSharp 27 4K",
                "asset_category": AssetCategory.MONITOR,
                "brand": "Dell",
                "model": "U2723QE",
                "serial_number": "SN-DEL-U27-9003",
                "purchase_date": today - timedelta(days=200),
                "purchase_price": Decimal("54900.00"),
                "warranty_expiry_date": today + timedelta(days=165),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1004",
                "notes": "Color-calibrated UI/UX display",
            },
            {
                "asset_code": "AST-2026-004",
                "asset_name": "Dell Latitude 7440",
                "asset_category": AssetCategory.LAPTOP,
                "brand": "Dell",
                "model": "Latitude 7440 i7",
                "serial_number": "SN-DEL-7440-9004",
                "purchase_date": today - timedelta(days=90),
                "purchase_price": Decimal("128000.00"),
                "warranty_expiry_date": today + timedelta(days=640),
                "asset_status": AssetStatus.AVAILABLE,
                "assigned_emp_code": None,
                "notes": "Ready in Bengaluru IT stockroom",
            },
            {
                "asset_code": "AST-2026-005",
                "asset_name": "iPhone 15 Pro 256GB",
                "asset_category": AssetCategory.MOBILE_PHONE,
                "brand": "Apple",
                "model": "iPhone 15 Pro",
                "serial_number": "SN-APL-IP15-9005",
                "purchase_date": today - timedelta(days=150),
                "purchase_price": Decimal("134900.00"),
                "warranty_expiry_date": today + timedelta(days=215),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1003",
                "notes": "Security on-call & hardware MFA device",
            },
            {
                "asset_code": "AST-2026-006",
                "asset_name": "Cisco Meraki MX68 Firewall",
                "asset_category": AssetCategory.NETWORKING_EQUIPMENT,
                "brand": "Cisco",
                "model": "Meraki MX68",
                "serial_number": "SN-CSC-MX68-9006",
                "purchase_date": today - timedelta(days=345),
                "purchase_price": Decimal("89500.00"),
                "warranty_expiry_date": today + timedelta(days=20),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1005",
                "notes": "Core branch office security appliance",
            },
            {
                "asset_code": "AST-2026-007",
                "asset_name": "Mac Studio M2 Max",
                "asset_category": AssetCategory.DESKTOP,
                "brand": "Apple",
                "model": "Mac Studio M2 Max",
                "serial_number": "SN-APL-MST-9007",
                "purchase_date": today - timedelta(days=120),
                "purchase_price": Decimal("209000.00"),
                "warranty_expiry_date": today + timedelta(days=245),
                "asset_status": AssetStatus.ASSIGNED,
                "assigned_emp_code": "EMP-1007",
                "notes": "CI/CD local build & ML inference node",
            },
            {
                "asset_code": "AST-2026-008",
                "asset_name": "Dell PowerEdge R350",
                "asset_category": AssetCategory.OTHER,
                "brand": "Dell",
                "model": "PowerEdge R350",
                "serial_number": "SN-DEL-R350-9008",
                "purchase_date": today - timedelta(days=400),
                "purchase_price": Decimal("315000.00"),
                "warranty_expiry_date": today + timedelta(days=695),
                "asset_status": AssetStatus.UNDER_MAINTENANCE,
                "assigned_emp_code": None,
                "notes": "RAID controller firmware replacement scheduled",
            },
            {
                "asset_code": "AST-2026-009",
                "asset_name": "Logitech Rally Bar Mini",
                "asset_category": AssetCategory.ACCESSORIES,
                "brand": "Logitech",
                "model": "Rally Bar Mini",
                "serial_number": "SN-LOG-RBM-9009",
                "purchase_date": today - timedelta(days=60),
                "purchase_price": Decimal("112000.00"),
                "warranty_expiry_date": today + timedelta(days=670),
                "asset_status": AssetStatus.AVAILABLE,
                "assigned_emp_code": None,
                "notes": "Spare conference room AV kit",
            },
            {
                "asset_code": "AST-2026-010",
                "asset_name": "ThinkPad T14 Gen 1",
                "asset_category": AssetCategory.LAPTOP,
                "brand": "Lenovo",
                "model": "ThinkPad T14 G1",
                "serial_number": "SN-LNV-T14-9010",
                "purchase_date": today - timedelta(days=1460),
                "purchase_price": Decimal("98000.00"),
                "warranty_expiry_date": today - timedelta(days=365),
                "asset_status": AssetStatus.RETIRED,
                "assigned_emp_code": None,
                "notes": "Decommissioned after 4-year depreciation cycle",
            },
            {
                "asset_code": "AST-2026-011",
                "asset_name": "LG DualUp Ergo 28",
                "asset_category": AssetCategory.MONITOR,
                "brand": "LG",
                "model": "28MQ780-B",
                "serial_number": "SN-LG-28MQ-9011",
                "purchase_date": today - timedelta(days=45),
                "purchase_price": Decimal("58500.00"),
                "warranty_expiry_date": today + timedelta(days=685),
                "asset_status": AssetStatus.AVAILABLE,
                "assigned_emp_code": None,
                "notes": "Available for engineering onboarding",
            },
            {
                "asset_code": "AST-2026-012",
                "asset_name": "Ubiquiti UniFi U6 Pro",
                "asset_category": AssetCategory.NETWORKING_EQUIPMENT,
                "brand": "Ubiquiti",
                "model": "U6-Pro",
                "serial_number": "SN-UBQ-U6P-9012",
                "purchase_date": today - timedelta(days=280),
                "purchase_price": Decimal("18900.00"),
                "warranty_expiry_date": today + timedelta(days=85),
                "asset_status": AssetStatus.UNDER_MAINTENANCE,
                "assigned_emp_code": None,
                "notes": "PoE port diagnostics underway",
            },
        ]

        created_assets = 0
        for spec in asset_specs:
            if asset_repo.get_by_code(spec["asset_code"]) is not None:
                continue
            emp_code = spec.pop("assigned_emp_code")
            assigned_emp = employees_by_code.get(emp_code) if emp_code else None
            asset = Asset(
                **spec,
                assigned_employee_id=assigned_emp.id if assigned_emp else None,
            )
            asset_repo.add(asset)
            created_assets += 1

            if assigned_emp:
                db.add(
                    AssetAssignmentHistory(
                        asset_id=asset.id,
                        employee_id=assigned_emp.id,
                        assigned_at=now - timedelta(days=30),
                        notes="Seeded initial employee allocation",
                        performed_by_user_id=actor_id,
                    )
                )

        # 4. Subscriptions (10 entries covering all 4 billing cycles, all 3 statuses, and utilization edge cases)
        subscription_specs = [
            {
                "subscription_name": "Microsoft 365 Business Premium",
                "service_provider": "Microsoft",
                "subscription_category": SubscriptionCategory.PRODUCTIVITY_SOFTWARE,
                "subscription_cost": Decimal("92000.00"),
                "billing_cycle": BillingCycle.MONTHLY,
                "subscription_start_date": today - timedelta(days=400),
                "next_renewal_date": today + timedelta(days=12),
                "total_licenses": 60,
                "used_licenses": 56,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Core email, Teams, and endpoint security suite",
            },
            {
                "subscription_name": "GitHub Enterprise Cloud",
                "service_provider": "GitHub",
                "subscription_category": SubscriptionCategory.DEVELOPER_TOOLS,
                "subscription_cost": Decimal("780000.00"),
                "billing_cycle": BillingCycle.YEARLY,
                "subscription_start_date": today - timedelta(days=345),
                "next_renewal_date": today + timedelta(days=20),
                "total_licenses": 40,
                "used_licenses": 36,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Source control and GitHub Advanced Security",
            },
            {
                "subscription_name": "Figma Organization",
                "service_provider": "Figma",
                "subscription_category": SubscriptionCategory.OTHER,
                "subscription_cost": Decimal("108000.00"),
                "billing_cycle": BillingCycle.QUARTERLY,
                "subscription_start_date": today - timedelta(days=82),
                "next_renewal_date": today + timedelta(days=8),
                "total_licenses": 25,
                "used_licenses": 7,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Review viewer vs editor seat upgrades before renewal",
            },
            {
                "subscription_name": "Slack Business+",
                "service_provider": "Salesforce / Slack",
                "subscription_category": SubscriptionCategory.COMMUNICATION,
                "subscription_cost": Decimal("48000.00"),
                "billing_cycle": BillingCycle.MONTHLY,
                "subscription_start_date": today - timedelta(days=250),
                "next_renewal_date": today + timedelta(days=25),
                "total_licenses": 65,
                "used_licenses": 61,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Company-wide messaging and incident channels",
            },
            {
                "subscription_name": "Jira & Confluence Cloud",
                "service_provider": "Atlassian",
                "subscription_category": SubscriptionCategory.PRODUCTIVITY_SOFTWARE,
                "subscription_cost": Decimal("135000.00"),
                "billing_cycle": BillingCycle.QUARTERLY,
                "subscription_start_date": today - timedelta(days=45),
                "next_renewal_date": today + timedelta(days=45),
                "total_licenses": 50,
                "used_licenses": 16,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Sprint tracking and internal runbooks",
            },
            {
                "subscription_name": "Tableau Creator Pack",
                "service_provider": "Salesforce",
                "subscription_category": SubscriptionCategory.OTHER,
                "subscription_cost": Decimal("42000.00"),
                "billing_cycle": BillingCycle.MONTHLY,
                "subscription_start_date": today - timedelta(days=60),
                "next_renewal_date": today + timedelta(days=19),
                "total_licenses": 12,
                "used_licenses": 0,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": False,
                "notes": "Provisioned for analytics migration; pending team onboarding",
            },
            {
                "subscription_name": "CrowdStrike Falcon Pro",
                "service_provider": "CrowdStrike",
                "subscription_category": SubscriptionCategory.SECURITY,
                "subscription_cost": Decimal("540000.00"),
                "billing_cycle": BillingCycle.YEARLY,
                "subscription_start_date": today - timedelta(days=180),
                "next_renewal_date": today + timedelta(days=185),
                "total_licenses": 80,
                "used_licenses": 72,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Managed EDR across corporate laptops",
            },
            {
                "subscription_name": "OpenAI ChatGPT Enterprise",
                "service_provider": "OpenAI",
                "subscription_category": SubscriptionCategory.ARTIFICIAL_INTELLIGENCE,
                "subscription_cost": Decimal("240000.00"),
                "billing_cycle": BillingCycle.HALF_YEARLY,
                "subscription_start_date": today - timedelta(days=150),
                "next_renewal_date": today + timedelta(days=28),
                "total_licenses": 30,
                "used_licenses": 26,
                "subscription_status": SubscriptionStatus.ACTIVE,
                "auto_renewal": True,
                "notes": "Enterprise AI workspace for engineering and product teams",
            },
            {
                "subscription_name": "Zoom Workplace Pro",
                "service_provider": "Zoom",
                "subscription_category": SubscriptionCategory.COMMUNICATION,
                "subscription_cost": Decimal("24000.00"),
                "billing_cycle": BillingCycle.MONTHLY,
                "subscription_start_date": today - timedelta(days=395),
                "next_renewal_date": today - timedelta(days=10),
                "total_licenses": 20,
                "used_licenses": 4,
                "subscription_status": SubscriptionStatus.EXPIRED,
                "auto_renewal": False,
                "notes": "Pending renewal approval or consolidation into Teams",
            },
            {
                "subscription_name": "Miro Starter Team",
                "service_provider": "Miro",
                "subscription_category": SubscriptionCategory.OTHER,
                "subscription_cost": Decimal("15000.00"),
                "billing_cycle": BillingCycle.MONTHLY,
                "subscription_start_date": today - timedelta(days=300),
                "next_renewal_date": None,
                "total_licenses": 15,
                "used_licenses": 0,
                "subscription_status": SubscriptionStatus.CANCELLED,
                "auto_renewal": False,
                "notes": "Replaced by FigJam whiteboarding",
            },
        ]

        created_subs = 0
        for spec in subscription_specs:
            existing_sub = sub_repo.get_by_name_and_provider(
                spec["subscription_name"],
                spec["service_provider"],
            )
            if existing_sub is not None:
                continue
            sub = Subscription(**spec)
            sub_repo.add(sub)
            created_subs += 1

            if sub.subscription_status == SubscriptionStatus.ACTIVE and sub.next_renewal_date is not None:
                db.add(
                    SubscriptionRenewalHistory(
                        subscription_id=sub.id,
                        previous_renewal_date=sub.subscription_start_date,
                        new_renewal_date=sub.next_renewal_date,
                        previous_cost=sub.subscription_cost,
                        new_cost=sub.subscription_cost,
                        renewed_at=now - timedelta(days=30),
                        performed_by_user_id=actor_id,
                        notes="Initial baseline subscription cycle",
                    )
                )

        if created_emps or created_assets or created_subs:
            audit.record(
                actor_user_id=actor_id,
                action="seed",
                entity_type="system",
                entity_id="seed_data",
                summary=(
                    f"Seeded {created_emps} employees, {created_assets} assets, "
                    f"and {created_subs} subscriptions"
                ),
            )

        db.commit()

        sync_result = NotificationService(db).sync_alerts()
        logger.info(
            "Seed complete: +%d employees, +%d assets, +%d subscriptions, +%d notifications (%d unread).",
            created_emps,
            created_assets,
            created_subs,
            sync_result.created_count,
            sync_result.unread_count,
        )


if __name__ == "__main__":
    seed_database()
