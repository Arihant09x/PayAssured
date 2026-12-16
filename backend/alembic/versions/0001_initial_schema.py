"""Initial PayAssured IT Asset & Subscription Management schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-14 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "role",
            sa.Enum("admin", "it_manager", "viewer", name="user_role_check", native_enum=False, create_constraint=True),
            server_default="it_manager",
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=False)
    op.create_index("ix_users_role_active", "users", ["role", "is_active"], unique=False)

    op.create_table(
        "employees",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("employee_id", sa.String(length=50), nullable=False),
        sa.Column("employee_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("department", sa.String(length=100), nullable=False),
        sa.Column(
            "employment_status",
            sa.Enum(
                "active",
                "on_leave",
                "offboarded",
                name="employment_status_check",
                native_enum=False,
                create_constraint=True,
            ),
            server_default="active",
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
        sa.UniqueConstraint("employee_id"),
    )
    op.create_index("ix_employees_department", "employees", ["department"], unique=False)
    op.create_index("ix_employees_email", "employees", ["email"], unique=False)
    op.create_index("ix_employees_employee_id", "employees", ["employee_id"], unique=False)
    op.create_index("ix_employees_status", "employees", ["employment_status"], unique=False)

    op.create_table(
        "assets",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("asset_code", sa.String(length=50), nullable=False),
        sa.Column("asset_name", sa.String(length=200), nullable=False),
        sa.Column(
            "asset_category",
            sa.Enum(
                "laptop",
                "desktop",
                "monitor",
                "mobile",
                "networking",
                "peripheral",
                "server",
                "other",
                name="asset_category_check",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("brand", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=150), nullable=False),
        sa.Column("serial_number", sa.String(length=150), nullable=False),
        sa.Column("purchase_date", sa.Date(), nullable=False),
        sa.Column("purchase_price", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("warranty_expiry_date", sa.Date(), nullable=True),
        sa.Column(
            "asset_status",
            sa.Enum(
                "available",
                "assigned",
                "under_maintenance",
                "retired",
                name="asset_status_check",
                native_enum=False,
                create_constraint=True,
            ),
            server_default="available",
            nullable=False,
        ),
        sa.Column("assigned_employee_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("purchase_price >= 0", name="ck_assets_purchase_price_non_negative"),
        sa.CheckConstraint(
            "(asset_status != 'assigned' OR assigned_employee_id IS NOT NULL)",
            name="ck_assets_assigned_requires_employee",
        ),
        sa.ForeignKeyConstraint(["assigned_employee_id"], ["employees.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asset_code"),
        sa.UniqueConstraint("serial_number"),
    )
    op.create_index("ix_assets_asset_code", "assets", ["asset_code"], unique=False)
    op.create_index("ix_assets_assigned_employee", "assets", ["assigned_employee_id"], unique=False)
    op.create_index("ix_assets_category", "assets", ["asset_category"], unique=False)
    op.create_index("ix_assets_status", "assets", ["asset_status"], unique=False)
    op.create_index("ix_assets_warranty_expiry", "assets", ["warranty_expiry_date"], unique=False)

    op.create_table(
        "subscriptions",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("subscription_name", sa.String(length=200), nullable=False),
        sa.Column("service_provider", sa.String(length=150), nullable=False),
        sa.Column("subscription_category", sa.String(length=100), nullable=False),
        sa.Column("subscription_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column(
            "billing_cycle",
            sa.Enum(
                "monthly",
                "quarterly",
                "annual",
                "one_time",
                name="billing_cycle_check",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("subscription_start_date", sa.Date(), nullable=False),
        sa.Column("next_renewal_date", sa.Date(), nullable=True),
        sa.Column("total_licenses", sa.Integer(), nullable=False),
        sa.Column("used_licenses", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "subscription_status",
            sa.Enum(
                "active",
                "expired",
                "cancelled",
                name="subscription_status_check",
                native_enum=False,
                create_constraint=True,
            ),
            server_default="active",
            nullable=False,
        ),
        sa.Column("auto_renewal", sa.Boolean(), server_default="true", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("subscription_cost >= 0", name="ck_subscriptions_cost_non_negative"),
        sa.CheckConstraint("total_licenses >= 1", name="ck_subscriptions_total_licenses_positive"),
        sa.CheckConstraint("used_licenses >= 0", name="ck_subscriptions_used_licenses_non_negative"),
        sa.CheckConstraint("used_licenses <= total_licenses", name="ck_subscriptions_used_lte_total"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subscription_name", "service_provider", name="uq_subscription_name_provider"),
    )
    op.create_index("ix_subscriptions_billing_cycle", "subscriptions", ["billing_cycle"], unique=False)
    op.create_index("ix_subscriptions_category", "subscriptions", ["subscription_category"], unique=False)
    op.create_index("ix_subscriptions_next_renewal", "subscriptions", ["next_renewal_date"], unique=False)
    op.create_index("ix_subscriptions_status", "subscriptions", ["subscription_status"], unique=False)

    op.create_table(
        "asset_assignment_history",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("employee_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("unassigned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("performed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["employee_id"], ["employees.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["performed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_asset_assign_hist_asset_id", "asset_assignment_history", ["asset_id"], unique=False)
    op.create_index("ix_asset_assign_hist_assigned_at", "asset_assignment_history", ["assigned_at"], unique=False)
    op.create_index("ix_asset_assign_hist_employee_id", "asset_assignment_history", ["employee_id"], unique=False)

    op.create_table(
        "subscription_renewal_history",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("subscription_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("previous_renewal_date", sa.Date(), nullable=True),
        sa.Column("new_renewal_date", sa.Date(), nullable=False),
        sa.Column("previous_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("new_cost", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("renewed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("performed_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint("new_cost >= 0", name="ck_sub_renewal_new_cost_non_negative"),
        sa.CheckConstraint("previous_cost >= 0", name="ck_sub_renewal_prev_cost_non_negative"),
        sa.ForeignKeyConstraint(["performed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subscription_id"], ["subscriptions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sub_renewal_hist_renewed_at", "subscription_renewal_history", ["renewed_at"], unique=False)
    op.create_index(
        "ix_sub_renewal_hist_subscription_id",
        "subscription_renewal_history",
        ["subscription_id"],
        unique=False,
    )

    op.create_table(
        "notifications",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "notification_type",
            sa.Enum(
                "warranty_expiring",
                "subscription_renewal",
                "low_license_utilization",
                "unused_licenses",
                "budget_threshold",
                "system",
                name="notification_type_check",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("related_asset_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("related_subscription_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("is_read", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["related_asset_id"], ["assets.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["related_subscription_id"], ["subscriptions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_notifications_asset_id", "notifications", ["related_asset_id"], unique=False)
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"], unique=False)
    op.create_index("ix_notifications_due_date", "notifications", ["due_date"], unique=False)
    op.create_index("ix_notifications_is_read", "notifications", ["is_read"], unique=False)
    op.create_index("ix_notifications_subscription_id", "notifications", ["related_subscription_id"], unique=False)
    op.create_index("ix_notifications_type", "notifications", ["notification_type"], unique=False)

    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("actor_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("action", sa.String(length=100), nullable=False),
        sa.Column("entity_type", sa.String(length=100), nullable=False),
        sa.Column("entity_id", sa.String(length=100), nullable=False),
        sa.Column("summary", sa.String(length=500), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_action", "audit_logs", ["action"], unique=False)
    op.create_index("ix_audit_logs_actor_user_id", "audit_logs", ["actor_user_id"], unique=False)
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"], unique=False)
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"], unique=False)

    op.create_table(
        "settings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("organization_name", sa.String(length=200), server_default="PayAssured", nullable=False),
        sa.Column("currency_code", sa.String(length=10), server_default="INR", nullable=False),
        sa.Column(
            "monthly_tech_budget",
            sa.Numeric(precision=14, scale=2),
            server_default="500000.00",
            nullable=False,
        ),
        sa.Column("warranty_alert_days", sa.Integer(), server_default="30", nullable=False),
        sa.Column("renewal_alert_days", sa.Integer(), server_default="30", nullable=False),
        sa.Column("low_utilization_threshold_pct", sa.Integer(), server_default="50", nullable=False),
        sa.Column("updated_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("monthly_tech_budget >= 0", name="ck_settings_budget_non_negative"),
        sa.CheckConstraint("renewal_alert_days >= 1", name="ck_settings_renewal_days_positive"),
        sa.CheckConstraint("warranty_alert_days >= 1", name="ck_settings_warranty_days_positive"),
        sa.CheckConstraint(
            "low_utilization_threshold_pct BETWEEN 1 AND 100",
            name="ck_settings_low_util_pct_range",
        ),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("settings")
    op.drop_index("ix_audit_logs_entity", table_name="audit_logs")
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_index("ix_audit_logs_actor_user_id", table_name="audit_logs")
    op.drop_index("ix_audit_logs_action", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("ix_notifications_type", table_name="notifications")
    op.drop_index("ix_notifications_subscription_id", table_name="notifications")
    op.drop_index("ix_notifications_is_read", table_name="notifications")
    op.drop_index("ix_notifications_due_date", table_name="notifications")
    op.drop_index("ix_notifications_created_at", table_name="notifications")
    op.drop_index("ix_notifications_asset_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("ix_sub_renewal_hist_subscription_id", table_name="subscription_renewal_history")
    op.drop_index("ix_sub_renewal_hist_renewed_at", table_name="subscription_renewal_history")
    op.drop_table("subscription_renewal_history")
    op.drop_index("ix_asset_assign_hist_employee_id", table_name="asset_assignment_history")
    op.drop_index("ix_asset_assign_hist_assigned_at", table_name="asset_assignment_history")
    op.drop_index("ix_asset_assign_hist_asset_id", table_name="asset_assignment_history")
    op.drop_table("asset_assignment_history")
    op.drop_index("ix_subscriptions_status", table_name="subscriptions")
    op.drop_index("ix_subscriptions_next_renewal", table_name="subscriptions")
    op.drop_index("ix_subscriptions_category", table_name="subscriptions")
    op.drop_index("ix_subscriptions_billing_cycle", table_name="subscriptions")
    op.drop_table("subscriptions")
    op.drop_index("ix_assets_warranty_expiry", table_name="assets")
    op.drop_index("ix_assets_status", table_name="assets")
    op.drop_index("ix_assets_category", table_name="assets")
    op.drop_index("ix_assets_assigned_employee", table_name="assets")
    op.drop_index("ix_assets_asset_code", table_name="assets")
    op.drop_table("assets")
    op.drop_index("ix_employees_status", table_name="employees")
    op.drop_index("ix_employees_employee_id", table_name="employees")
    op.drop_index("ix_employees_email", table_name="employees")
    op.drop_index("ix_employees_department", table_name="employees")
    op.drop_table("employees")
    op.drop_index("ix_users_role_active", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
