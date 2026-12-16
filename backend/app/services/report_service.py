"""Executive reporting and RFC-4180 CSV export service."""

import csv
import io
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.asset import Asset
from app.models.employee import Employee
from app.repositories.asset_repository import AssetRepository
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.schemas.report import (
    DepartmentAssetReportRow,
    ReportsOverviewResponse,
    SubscriptionEfficiencyRow,
)
from app.services.expense_service import ExpenseService
from app.services.settings_service import SettingsService
from app.utils.finance import quantize_money


class ExcelSafeCsvWriter:
    """Write UTF-8 Excel-friendly CSV while neutralizing formula-like text cells."""

    def __init__(self, buffer: io.StringIO) -> None:
        self._writer = csv.writer(buffer)
        self._buffer = buffer

    def writerow(self, row) -> None:
        safe = [
            ("'" + value if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")) else value)
            for value in row
        ]
        self._writer.writerow(safe)

    def getvalue(self) -> str:
        return "\ufeff" + self._buffer.getvalue()


class ReportService:
    """Produces department asset allocation, SaaS efficiency, and CSV exports."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.assets = AssetRepository(db)
        self.employees = EmployeeRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.expense_service = ExpenseService(db)
        self.settings_service = SettingsService(db)

    def get_overview(self) -> ReportsOverviewResponse:
        org_settings = self.settings_service.get_or_initialize_settings()

        dept_rows = self.db.execute(
            select(
                Employee.department,
                func.count(func.distinct(Employee.id)),
                func.count(Asset.id),
                func.coalesce(func.sum(Asset.purchase_price), 0),
            )
            .outerjoin(Asset, Asset.assigned_employee_id == Employee.id)
            .group_by(Employee.department)
            .order_by(Employee.department.asc())
        ).all()

        department_allocations = [
            DepartmentAssetReportRow(
                department=dept,
                employee_count=int(emp_cnt),
                assigned_asset_count=int(asset_cnt),
                assigned_asset_value=quantize_money(Decimal(str(val_sum))),
            )
            for dept, emp_cnt, asset_cnt, val_sum in dept_rows
        ]

        efficiency_rows: list[SubscriptionEfficiencyRow] = []
        total_waste = Decimal("0.00")

        for sub in self.subscriptions.list_all():
            metrics = self.expense_service.build_subscription_metrics(
                sub, org_settings.low_utilization_threshold_pct
            )
            total_waste += metrics.estimated_monthly_unused_cost
            efficiency_rows.append(
                SubscriptionEfficiencyRow(
                    subscription_name=sub.subscription_name,
                    service_provider=sub.service_provider,
                    subscription_category=sub.subscription_category.value,
                    billing_cycle=sub.billing_cycle.value,
                    status=sub.subscription_status.value,
                    total_licenses=sub.total_licenses,
                    used_licenses=sub.used_licenses,
                    unused_licenses=metrics.unused_licenses,
                    utilization_percentage=metrics.utilization_percentage,
                    is_low_utilization=metrics.is_low_utilization,
                    monthly_cost=metrics.monthly_equivalent_cost,
                    annual_cost=metrics.annual_equivalent_cost,
                    estimated_wasted_monthly_cost=metrics.estimated_monthly_unused_cost,
                    next_renewal_date=sub.next_renewal_date,
                )
            )

        return ReportsOverviewResponse(
            currency_code=org_settings.currency_code,
            department_allocations=department_allocations,
            subscription_efficiency=efficiency_rows,
            total_monthly_unused_license_cost_estimate=quantize_money(total_waste),
        )

    def export_assets_csv(self) -> str:
        buffer = io.StringIO()
        writer = ExcelSafeCsvWriter(buffer)
        writer.writerow(
            [
                "Asset Code",
                "Asset Name",
                "Category",
                "Brand",
                "Model",
                "Serial Number",
                "Purchase Date",
                "Purchase Price",
                "Warranty Expiry Date",
                "Status",
                "Assigned Employee ID",
                "Assigned Employee Name",
            ]
        )
        for asset in self.assets.list_all_with_employee():
            writer.writerow(
                [
                    asset.asset_code,
                    asset.asset_name,
                    asset.asset_category.value,
                    asset.brand,
                    asset.model,
                    asset.serial_number,
                    asset.purchase_date.isoformat(),
                    str(asset.purchase_price),
                    asset.warranty_expiry_date.isoformat() if asset.warranty_expiry_date else "",
                    asset.asset_status.value,
                    asset.assigned_employee.employee_id if asset.assigned_employee else "",
                    asset.assigned_employee.employee_name if asset.assigned_employee else "",
                ]
            )
        return writer.getvalue()

    def export_employees_csv(self) -> str:
        buffer = io.StringIO()
        writer = ExcelSafeCsvWriter(buffer)
        writer.writerow(["Employee ID", "Name", "Email", "Department", "Employment Status"])
        for emp in self.employees.list_all():
            writer.writerow(
                [
                    emp.employee_id,
                    emp.employee_name,
                    emp.email,
                    emp.department,
                    emp.employment_status.value,
                ]
            )
        return writer.getvalue()

    def export_subscriptions_csv(self) -> str:
        overview = self.get_overview()
        buffer = io.StringIO()
        writer = ExcelSafeCsvWriter(buffer)
        writer.writerow(
            [
                "Subscription",
                "Provider",
                "Category",
                "Billing Cycle",
                "Status",
                "Total Licenses",
                "Used Licenses",
                "Unused Licenses",
                "Utilization %",
                f"Monthly Cost ({overview.currency_code})",
                f"Annual Cost ({overview.currency_code})",
                f"Est. Monthly Unused Cost ({overview.currency_code})",
                "Next Renewal Date",
            ]
        )
        for row in overview.subscription_efficiency:
            writer.writerow(
                [
                    row.subscription_name,
                    row.service_provider,
                    row.subscription_category,
                    row.billing_cycle,
                    row.status,
                    row.total_licenses,
                    row.used_licenses,
                    row.unused_licenses,
                    str(row.utilization_percentage),
                    str(row.monthly_cost),
                    str(row.annual_cost),
                    str(row.estimated_wasted_monthly_cost),
                    row.next_renewal_date.isoformat() if row.next_renewal_date else "",
                ]
            )
        return writer.getvalue()

    def export_expenses_csv(self) -> str:
        expenses = self.expense_service.get_expenses_breakdown()
        buffer = io.StringIO()
        writer = ExcelSafeCsvWriter(buffer)
        writer.writerow(
            [
                "Group Type",
                "Name",
                "Subscription Count",
                f"Monthly Spend ({expenses.currency_code})",
                f"Annual Spend ({expenses.currency_code})",
            ]
        )
        for cat in expenses.expenses_by_category:
            writer.writerow(["Category", cat.category, cat.count, str(cat.monthly_spend), str(cat.annual_spend)])
        for prov in expenses.expenses_by_provider:
            writer.writerow(["Provider", prov.provider, prov.subscription_count, str(prov.monthly_spend), str(prov.annual_spend)])
        writer.writerow(["Total Active", "All Active Subscriptions", expenses.active_subscription_count, str(expenses.monthly_expense_total), str(expenses.annual_expense_total)])
        writer.writerow(["Budget", "Monthly Tech Budget", "", str(expenses.budget_status.monthly_budget), ""])
        writer.writerow(["Budget", "Remaining Budget", "", str(expenses.budget_status.remaining_budget), ""])
        return writer.getvalue()
