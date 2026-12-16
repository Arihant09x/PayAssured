# API Guide — PayAssured IT Asset & Subscription Manager

Base prefix: `/api/v1` (Swagger UI at `/docs`, ReDoc at `/redoc`).

## Response & Error Standards
All JSON endpoints return a consistent envelope:
- **Success**:
  ```json
  { "success": true, "message": "Asset created successfully", "data": {} }
  ```
- **Error**:
  ```json
  { "success": false, "message": "Asset is already assigned", "error_code": "ASSET_ALREADY_ASSIGNED" }
  ```

## Authentication & RBAC
- `POST /api/v1/auth/login` — Exchange email & password for Argon2-verified JWT `access_token` (30m) and `refresh_token` (7d).
- `POST /api/v1/auth/refresh` — Rotate refresh token (revokes consumed token JTI).
- `POST /api/v1/auth/logout` — Revoke active access and refresh tokens in `revoked_tokens`.
- `GET /api/v1/auth/me` — Return the authenticated user's profile.
- `GET /api/v1/auth/users` / `POST /api/v1/auth/users` — List or create users (`admin` only).

Roles:
- `admin`: Full access (employees, assets, subscriptions, renewals, users, reports, budget & settings).
- `manager`: View employees, inventory, subscriptions, analytics, reports, audit logs; manage asset assignments/unassignments and alert sync.
- `viewer`: Read-only access to authorized modules.

## Endpoints Overview
| Domain | Endpoints |
| :--- | :--- |
| **Health** | `GET /health`, `GET /health/db` |
| **Employees** | `GET /employees`, `GET /employees/{id}`, `GET /employees/{id}/assets`, `POST /employees`, `PATCH /employees/{id}` |
| **Assets** | `GET /assets`, `GET /assets/{id}`, `POST /assets`, `PATCH /assets/{id}`, `POST /assets/{id}/assign`, `POST /assets/{id}/unassign`, `GET /assets/{id}/history`, `POST/DELETE /assets/{id}/public-access` |
| **Public asset QR** | `GET /public/assets/{token}` (unauthenticated, allowlisted fields, no-store) |
| **Subscriptions** | `GET /subscriptions`, `GET /subscriptions/{id}`, `POST /subscriptions`, `PATCH /subscriptions/{id}`, `POST /subscriptions/{id}/renew` (`relativedelta`), `GET /subscriptions/{id}/history` |
| **Dashboard** | `GET /dashboard/summary`, `GET /dashboard/expenses`, `GET /dashboard/upcoming-renewals`, `GET /dashboard/warranty-expiry` |
| **Reports & Exports** | `GET /reports/overview`, `GET /reports/recommendations`, `GET /reports/export/assets`, `GET /reports/export/employees`, `GET /reports/export/subscriptions`, `GET /reports/export/expenses` |
| **Notifications** | `GET /notifications`, `POST /notifications/sync`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all` |
| **Audit Logs** | `GET /audit-logs` |
| **Settings & Budget** | `GET /settings`, `PATCH /settings` (`admin`), `GET /settings/budget` |
