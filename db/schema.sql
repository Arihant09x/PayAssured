-- PayAssured – Smart IT Asset & Subscription Management System
-- Standalone PostgreSQL DDL matching Alembic revisions 0001 and 0002.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL DEFAULT 'manager'
        CHECK (role IN ('admin', 'manager', 'viewer')),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at TIMESTAMPTZ NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_users_email ON users (email);
CREATE INDEX IF NOT EXISTS ix_users_role_active ON users (role, is_active);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    jti VARCHAR(64) NOT NULL UNIQUE,
    token_type VARCHAR(20) NOT NULL,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_revoked_tokens_jti ON revoked_tokens (jti);
CREATE INDEX IF NOT EXISTS ix_revoked_tokens_expires_at ON revoked_tokens (expires_at);

CREATE TABLE IF NOT EXISTS employees (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    employee_id VARCHAR(50) NOT NULL UNIQUE,
    employee_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    department VARCHAR(100) NOT NULL,
    employment_status VARCHAR(30) NOT NULL DEFAULT 'active'
        CHECK (employment_status IN ('active', 'on_leave', 'offboarded')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_employees_employee_id ON employees (employee_id);
CREATE INDEX IF NOT EXISTS ix_employees_email ON employees (email);
CREATE INDEX IF NOT EXISTS ix_employees_department ON employees (department);
CREATE INDEX IF NOT EXISTS ix_employees_status ON employees (employment_status);

CREATE TABLE IF NOT EXISTS assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_code VARCHAR(50) NOT NULL UNIQUE,
    asset_name VARCHAR(200) NOT NULL,
    asset_category VARCHAR(50) NOT NULL
        CHECK (asset_category IN ('laptop', 'desktop', 'mobile_phone', 'monitor', 'networking_equipment', 'accessories', 'other')),
    brand VARCHAR(100) NOT NULL,
    model VARCHAR(150) NOT NULL,
    serial_number VARCHAR(150) NOT NULL UNIQUE,
    purchase_date DATE NOT NULL,
    purchase_price NUMERIC(12, 2) NOT NULL CHECK (purchase_price > 0),
    warranty_expiry_date DATE NULL,
    asset_status VARCHAR(30) NOT NULL DEFAULT 'available'
        CHECK (asset_status IN ('available', 'assigned', 'under_maintenance', 'retired')),
    assigned_employee_id UUID NULL REFERENCES employees(id) ON DELETE SET NULL,
    notes TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_assets_warranty_after_purchase
        CHECK (warranty_expiry_date IS NULL OR warranty_expiry_date >= purchase_date),
    CONSTRAINT ck_assets_assigned_requires_employee
        CHECK (asset_status != 'assigned' OR assigned_employee_id IS NOT NULL)
);
CREATE INDEX IF NOT EXISTS ix_assets_asset_code ON assets (asset_code);
CREATE INDEX IF NOT EXISTS ix_assets_category ON assets (asset_category);
CREATE INDEX IF NOT EXISTS ix_assets_status ON assets (asset_status);
CREATE INDEX IF NOT EXISTS ix_assets_warranty_expiry ON assets (warranty_expiry_date);
CREATE INDEX IF NOT EXISTS ix_assets_assigned_employee ON assets (assigned_employee_id);

CREATE TABLE IF NOT EXISTS subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subscription_name VARCHAR(200) NOT NULL,
    service_provider VARCHAR(150) NOT NULL,
    subscription_category VARCHAR(100) NOT NULL
        CHECK (subscription_category IN (
            'Productivity Software', 'Cloud Infrastructure', 'Artificial Intelligence',
            'Developer Tools', 'Security', 'Domain and Hosting', 'Communication', 'Other'
        )),
    subscription_cost NUMERIC(12, 2) NOT NULL CHECK (subscription_cost > 0),
    billing_cycle VARCHAR(30) NOT NULL
        CHECK (billing_cycle IN ('monthly', 'quarterly', 'half_yearly', 'yearly')),
    subscription_start_date DATE NOT NULL,
    next_renewal_date DATE NULL,
    total_licenses INTEGER NOT NULL CHECK (total_licenses > 0),
    used_licenses INTEGER NOT NULL DEFAULT 0 CHECK (used_licenses >= 0),
    subscription_status VARCHAR(30) NOT NULL DEFAULT 'active'
        CHECK (subscription_status IN ('active', 'expired', 'cancelled')),
    auto_renewal BOOLEAN NOT NULL DEFAULT TRUE,
    notes TEXT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_subscription_name_provider UNIQUE (subscription_name, service_provider),
    CONSTRAINT ck_subscriptions_used_lte_total CHECK (used_licenses <= total_licenses),
    CONSTRAINT ck_subscriptions_renewal_after_start
        CHECK (next_renewal_date IS NULL OR next_renewal_date >= subscription_start_date)
);
CREATE INDEX IF NOT EXISTS ix_subscriptions_category ON subscriptions (subscription_category);
CREATE INDEX IF NOT EXISTS ix_subscriptions_billing_cycle ON subscriptions (billing_cycle);
CREATE INDEX IF NOT EXISTS ix_subscriptions_status ON subscriptions (subscription_status);
CREATE INDEX IF NOT EXISTS ix_subscriptions_next_renewal ON subscriptions (next_renewal_date);

CREATE TABLE IF NOT EXISTS asset_assignment_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    asset_id UUID NOT NULL REFERENCES assets(id) ON DELETE CASCADE,
    employee_id UUID NOT NULL REFERENCES employees(id) ON DELETE RESTRICT,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    unassigned_at TIMESTAMPTZ NULL,
    notes TEXT NULL,
    performed_by_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_asset_assign_hist_asset_id ON asset_assignment_history (asset_id);
CREATE INDEX IF NOT EXISTS ix_asset_assign_hist_employee_id ON asset_assignment_history (employee_id);
CREATE INDEX IF NOT EXISTS ix_asset_assign_hist_assigned_at ON asset_assignment_history (assigned_at);

CREATE TABLE IF NOT EXISTS subscription_renewal_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subscription_id UUID NOT NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    previous_renewal_date DATE NULL,
    new_renewal_date DATE NOT NULL,
    previous_cost NUMERIC(12, 2) NOT NULL CHECK (previous_cost >= 0),
    new_cost NUMERIC(12, 2) NOT NULL CHECK (new_cost >= 0),
    renewed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    performed_by_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    notes TEXT NULL
);
CREATE INDEX IF NOT EXISTS ix_sub_renewal_hist_subscription_id ON subscription_renewal_history (subscription_id);
CREATE INDEX IF NOT EXISTS ix_sub_renewal_hist_renewed_at ON subscription_renewal_history (renewed_at);

CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    notification_type VARCHAR(50) NOT NULL
        CHECK (notification_type IN (
            'warranty_expiring',
            'subscription_renewal',
            'low_license_utilization',
            'unused_licenses',
            'asset_under_maintenance',
            'budget_threshold',
            'system'
        )),
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    related_asset_id UUID NULL REFERENCES assets(id) ON DELETE CASCADE,
    related_subscription_id UUID NULL REFERENCES subscriptions(id) ON DELETE CASCADE,
    due_date DATE NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_notifications_type ON notifications (notification_type);
CREATE INDEX IF NOT EXISTS ix_notifications_is_read ON notifications (is_read);
CREATE INDEX IF NOT EXISTS ix_notifications_due_date ON notifications (due_date);
CREATE INDEX IF NOT EXISTS ix_notifications_created_at ON notifications (created_at);
CREATE INDEX IF NOT EXISTS ix_notifications_asset_id ON notifications (related_asset_id);
CREATE INDEX IF NOT EXISTS ix_notifications_subscription_id ON notifications (related_subscription_id);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    action VARCHAR(100) NOT NULL,
    entity_type VARCHAR(100) NOT NULL,
    entity_id VARCHAR(100) NOT NULL,
    summary VARCHAR(500) NOT NULL,
    details JSONB NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_audit_logs_actor_user_id ON audit_logs (actor_user_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_action ON audit_logs (action);
CREATE INDEX IF NOT EXISTS ix_audit_logs_entity ON audit_logs (entity_type, entity_id);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created_at ON audit_logs (created_at);

CREATE TABLE IF NOT EXISTS settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_name VARCHAR(200) NOT NULL DEFAULT 'PayAssured',
    currency_code VARCHAR(10) NOT NULL DEFAULT 'INR',
    monthly_tech_budget NUMERIC(14, 2) NOT NULL DEFAULT 500000.00 CHECK (monthly_tech_budget >= 0),
    warranty_alert_days INTEGER NOT NULL DEFAULT 30 CHECK (warranty_alert_days >= 1),
    renewal_alert_days INTEGER NOT NULL DEFAULT 30 CHECK (renewal_alert_days >= 1),
    low_utilization_threshold_pct INTEGER NOT NULL DEFAULT 50
        CHECK (low_utilization_threshold_pct BETWEEN 1 AND 100),
    updated_by_user_id UUID NULL REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
