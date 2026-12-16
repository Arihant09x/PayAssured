# Architecture Overview — PayAssured IT Asset & Subscription Manager

## Architectural Pattern
The system follows a **modular monolith** architecture with strict separation between transport (FastAPI routers), domain orchestration (Services), persistence (Repositories + SQLAlchemy 2.0 ORM), and client presentation (React + TypeScript + TanStack Query).

```mermaid
flowchart LR
    UI["React + Vite SPA\n(TanStack Query / Axios)"] -->|HTTPS + Bearer JWT| API["FastAPI v1 Routers\n(Pydantic v2 Validation)"]
    API --> DEPS["Auth & RBAC Dependencies\n(Argon2 + JWT)"]
    API --> SVC["Domain Services\n(Transactions & Business Rules)"]
    SVC --> REPO["Repositories\n(SQLAlchemy 2.0 Queries)"]
    REPO --> DB[("Neon PostgreSQL\n(Pooled Connection)")]
    ALEMBIC["Alembic Migrations"] -->|Direct or Pooled URL| DB
```

## Backend Layering
1. **API Layer (`app/api/v1/endpoints/`)**: Thin HTTP handlers validating input via Pydantic v2 schemas, enforcing RBAC (`admin`, `manager`, `viewer`), and delegating to services.
2. **Service Layer (`app/services/`)**: Encapsulates all business rules and multi-table ACID transactions (e.g., assigning an asset updates `assets`, appends `asset_assignment_history`, and records an `audit_logs` entry in one commit).
3. **Repository Layer (`app/repositories/`)**: Isolates SQLAlchemy 2.0 queries, eager loading, and filtering.
4. **Core Infrastructure (`app/core/`)**: Pydantic Settings configuration, Argon2id password hashing, JWT access/refresh tokens, and pooled SQLAlchemy engine management (with pure-Python `pg8000` fallback if OS Application Control restricts native `psycopg` DLLs).
5. **Financial Precision**: All currency amounts use PostgreSQL `NUMERIC` and Python `Decimal` with `ROUND_HALF_UP`. Monthly SaaS run-rate normalizes `monthly`, `quarterly` (/3), `annual` (/12), and `one_time` (0 recurring) billing cycles.

## Frontend Layering
- **Feature-first organization (`src/features/`)**: `auth`, `dashboard`, `employees`, `assets`, `subscriptions`, `reports`, `notifications`, `settings`.
- **Server state (`@tanstack/react-query`)**: Caching, invalidation on mutations, and live backend synchronization.
- **API transport (`src/services/api.ts`)**: Axios instance with automatic Bearer token injection and refresh-token retry interceptor.
- **Forms & Tables**: React Hook Form + Zod schema validation, TanStack Table for sortable inventory grids, Recharts for live spend and status visualizations.
# Production audit additions

Public asset QR access uses a token hash on the asset row, separate API response schema, and a standalone public React route. Details and deployment requirements are documented in [qr-code-public-access.md](qr-code-public-access.md).

