"""Align roles, categories, billing cycles, constraints, and add revoked_tokens.

Revision ID: 0002_backend_completion
Revises: 0001_initial_schema
Create Date: 2026-12-14 22:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_backend_completion"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Revoked JWT tokens table for logout invalidation
    op.create_table(
        "revoked_tokens",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("jti", sa.String(length=64), nullable=False),
        sa.Column("token_type", sa.String(length=20), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("jti"),
    )
    op.create_index("ix_revoked_tokens_expires_at", "revoked_tokens", ["expires_at"], unique=False)
    op.create_index("ix_revoked_tokens_jti", "revoked_tokens", ["jti"], unique=False)

    # 2. Users role alignment: admin / manager / viewer
    op.drop_constraint("user_role_check", "users", type_="check")
    op.alter_column("users", "role", type_=sa.String(length=30), existing_nullable=False)
    op.execute("UPDATE users SET role = 'manager' WHERE role = 'it_manager'")
    op.alter_column("users", "role", server_default="manager")
    op.create_check_constraint(
        "user_role_check",
        "users",
        "role IN ('admin', 'manager', 'viewer')",
    )

    # 3. Assets category + positive price + warranty date alignment
    op.drop_constraint("asset_category_check", "assets", type_="check")
    op.drop_constraint("ck_assets_purchase_price_non_negative", "assets", type_="check")
    op.alter_column("assets", "asset_category", type_=sa.String(length=50), existing_nullable=False)
    op.alter_column("assets", "asset_status", type_=sa.String(length=30), existing_nullable=False)
    op.execute("UPDATE assets SET asset_category = 'mobile_phone' WHERE asset_category = 'mobile'")
    op.execute("UPDATE assets SET asset_category = 'networking_equipment' WHERE asset_category = 'networking'")
    op.execute("UPDATE assets SET asset_category = 'accessories' WHERE asset_category = 'peripheral'")
    op.execute("UPDATE assets SET asset_category = 'other' WHERE asset_category = 'server'")
    op.create_check_constraint(
        "asset_category_check",
        "assets",
        "asset_category IN ('laptop', 'desktop', 'mobile_phone', 'monitor', 'networking_equipment', 'accessories', 'other')",
    )
    op.create_check_constraint("ck_assets_purchase_price_positive", "assets", "purchase_price > 0")
    op.create_check_constraint(
        "ck_assets_warranty_after_purchase",
        "assets",
        "warranty_expiry_date IS NULL OR warranty_expiry_date >= purchase_date",
    )

    # 4. Subscriptions category, billing_cycle, positive cost, renewal date alignment
    op.drop_constraint("billing_cycle_check", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_cost_non_negative", "subscriptions", type_="check")
    op.alter_column("subscriptions", "subscription_category", type_=sa.String(length=100), existing_nullable=False)
    op.alter_column("subscriptions", "billing_cycle", type_=sa.String(length=30), existing_nullable=False)
    op.alter_column("subscriptions", "subscription_status", type_=sa.String(length=30), existing_nullable=False)
    op.execute(
        """
        UPDATE subscriptions SET subscription_category = CASE subscription_category
            WHEN 'Productivity' THEN 'Productivity Software'
            WHEN 'Project Management' THEN 'Productivity Software'
            WHEN 'Collaboration' THEN 'Communication'
            WHEN 'Design' THEN 'Other'
            WHEN 'BI & Analytics' THEN 'Other'
            ELSE subscription_category
        END
        """
    )
    op.execute(
        """
        UPDATE subscriptions SET billing_cycle = CASE billing_cycle
            WHEN 'annual' THEN 'yearly'
            WHEN 'one_time' THEN 'yearly'
            ELSE billing_cycle
        END
        """
    )
    op.create_check_constraint(
        "subscription_category_check",
        "subscriptions",
        "subscription_category IN ('Productivity Software', 'Cloud Infrastructure', 'Artificial Intelligence', 'Developer Tools', 'Security', 'Domain and Hosting', 'Communication', 'Other')",
    )
    op.create_check_constraint(
        "billing_cycle_check",
        "subscriptions",
        "billing_cycle IN ('monthly', 'quarterly', 'half_yearly', 'yearly')",
    )
    op.create_check_constraint("ck_subscriptions_cost_positive", "subscriptions", "subscription_cost > 0")
    op.create_check_constraint(
        "ck_subscriptions_renewal_after_start",
        "subscriptions",
        "next_renewal_date IS NULL OR next_renewal_date >= subscription_start_date",
    )

    # 5. Notifications check constraint update for asset_under_maintenance
    op.drop_constraint("notification_type_check", "notifications", type_="check")
    op.alter_column("notifications", "notification_type", type_=sa.String(length=50), existing_nullable=False)
    op.create_check_constraint(
        "notification_type_check",
        "notifications",
        "notification_type IN ('warranty_expiring', 'subscription_renewal', 'low_license_utilization', 'unused_licenses', 'asset_under_maintenance', 'budget_threshold', 'system')",
    )


def downgrade() -> None:
    op.drop_constraint("notification_type_check", "notifications", type_="check")
    op.create_check_constraint(
        "notification_type_check",
        "notifications",
        "notification_type IN ('warranty_expiring', 'subscription_renewal', 'low_license_utilization', 'unused_licenses', 'budget_threshold', 'system')",
    )

    op.drop_constraint("ck_subscriptions_renewal_after_start", "subscriptions", type_="check")
    op.drop_constraint("ck_subscriptions_cost_positive", "subscriptions", type_="check")
    op.drop_constraint("billing_cycle_check", "subscriptions", type_="check")
    op.drop_constraint("subscription_category_check", "subscriptions", type_="check")
    op.create_check_constraint("ck_subscriptions_cost_non_negative", "subscriptions", "subscription_cost >= 0")
    op.create_check_constraint(
        "billing_cycle_check",
        "subscriptions",
        "billing_cycle IN ('monthly', 'quarterly', 'annual', 'one_time')",
    )

    op.drop_constraint("ck_assets_warranty_after_purchase", "assets", type_="check")
    op.drop_constraint("ck_assets_purchase_price_positive", "assets", type_="check")
    op.drop_constraint("asset_category_check", "assets", type_="check")
    op.create_check_constraint("ck_assets_purchase_price_non_negative", "assets", "purchase_price >= 0")
    op.create_check_constraint(
        "asset_category_check",
        "assets",
        "asset_category IN ('laptop', 'desktop', 'monitor', 'mobile', 'networking', 'peripheral', 'server', 'other')",
    )

    op.drop_constraint("user_role_check", "users", type_="check")
    op.execute("UPDATE users SET role = 'it_manager' WHERE role = 'manager'")
    op.alter_column("users", "role", server_default="it_manager")
    op.create_check_constraint(
        "user_role_check",
        "users",
        "role IN ('admin', 'it_manager', 'viewer')",
    )

    op.drop_index("ix_revoked_tokens_jti", table_name="revoked_tokens")
    op.drop_index("ix_revoked_tokens_expires_at", table_name="revoked_tokens")
    op.drop_table("revoked_tokens")
