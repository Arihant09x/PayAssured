# Database Design — PayAssured IT Asset & Subscription Manager

## Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ revoked_tokens : "invalidates"
    users ||--o{ asset_assignment_history : "performs"
    users ||--o{ subscription_renewal_history : "performs"
    users ||--o{ audit_logs : "actors"
    users ||--o{ settings : "updates"

    employees ||--o{ assets : "assigned_to"
    employees ||--o{ asset_assignment_history : "receives"

    assets ||--o{ asset_assignment_history : "tracks"
    assets ||--o{ notifications : "triggers"

    subscriptions ||--o{ subscription_renewal_history : "tracks"
    subscriptions ||--o{ notifications : "triggers"

    users {
        uuid id PK
        varchar full_name
        varchar email UK
        varchar hashed_password
        varchar role
        boolean is_active
        timestamptz last_login_at
    }

    revoked_tokens {
        uuid id PK
        varchar jti UK
        varchar token_type
        uuid user_id FK
        timestamptz expires_at
        timestamptz revoked_at
    }

    employees {
        uuid id PK
        varchar employee_id UK
        varchar employee_name
        varchar email UK
        varchar department
        varchar employment_status
    }

    assets {
        uuid id PK
        varchar asset_code UK
        varchar asset_name
        varchar asset_category
        varchar brand
        varchar model
        varchar serial_number UK
        date purchase_date
        numeric purchase_price
        date warranty_expiry_date
        varchar asset_status
        uuid assigned_employee_id FK
    }

    subscriptions {
        uuid id PK
        varchar subscription_name
        varchar service_provider
        varchar subscription_category
        numeric subscription_cost
        varchar billing_cycle
        date subscription_start_date
        date next_renewal_date
        int total_licenses
        int used_licenses
        varchar subscription_status
        boolean auto_renewal
    }

    asset_assignment_history {
        uuid id PK
        uuid asset_id FK
        uuid employee_id FK
        timestamptz assigned_at
        timestamptz unassigned_at
        uuid performed_by_user_id FK
    }

    subscription_renewal_history {
        uuid id PK
        uuid subscription_id FK
        date previous_renewal_date
        date new_renewal_date
        numeric previous_cost
        numeric new_cost
        timestamptz renewed_at
        uuid performed_by_user_id FK
    }

    notifications {
        uuid id PK
        varchar notification_type
        varchar title
        uuid related_asset_id FK
        uuid related_subscription_id FK
        date due_date
        boolean is_read
    }

    audit_logs {
        uuid id PK
        uuid actor_user_id FK
        varchar action
        varchar entity_type
        varchar entity_id
        varchar summary
        jsonb details
    }

    settings {
        uuid id PK
        varchar organization_name
        varchar currency_code
        numeric monthly_tech_budget
        int warranty_alert_days
        int renewal_alert_days
        int low_utilization_threshold_pct
    }
```

## Integrity Constraints & Indexing Highlights
- **Monetary Precision**: `purchase_price`, `subscription_cost`, `previous_cost`, `new_cost`, and `monthly_tech_budget` all use `NUMERIC(12, 2)` or `NUMERIC(14, 2)` with `>= 0` `CHECK` constraints.
- **Asset Custody Consistency**: `ck_assets_assigned_requires_employee` guarantees at the PostgreSQL level that an asset in `assigned` status always references a valid `employees.id`.
- **License Bounds**: `subscriptions` enforces `total_licenses >= 1`, `used_licenses >= 0`, `used_licenses <= total_licenses`, and `UNIQUE (subscription_name, service_provider)`.
- **Indexes**: Indexed on foreign keys, status/category columns, `warranty_expiry_date`, `next_renewal_date`, `notifications.is_read`, and `audit_logs (entity_type, entity_id)`.
