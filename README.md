# PayAssured – Smart IT Asset & Subscription Management System

Enterprise-grade internal platform for tracking corporate IT hardware inventory, employee custody assignments, software subscription renewals, license utilization, and monthly IT budget governance.

## Technology Stack

- **Backend**: Python 3.12+, FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, Psycopg 3 (with pure-Python `pg8000` fallback), Argon2id (`argon2-cffi`), JWT (`PyJWT`), Pytest.
- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, shadcn/ui + Radix UI, Lucide React, React Router, TanStack Query, Axios, React Hook Form, Zod, Recharts, TanStack Table, Sonner, Framer Motion.
- **Database**: Neon PostgreSQL (serverless PostgreSQL over TLS).

## Documentation

- [Architecture Guide](docs/architecture.md)
- [Database Design & ER Diagram](docs/database-design.md)
- [API Reference Guide](docs/api-guide.md)
- [Final Production Audit](docs/final-production-audit.md)
- [Public QR Access](docs/qr-code-public-access.md)
- [Testing Report](docs/testing-report.md)

## Public asset QR codes

Administrators can issue a public QR link from an asset detail. The backend stores a SHA-256 token hash and serves only the explicitly approved public asset fields. Configure `FRONTEND_URL` to the deployed HTTPS origin before generating labels. A localhost origin is only suitable for local demonstrations and is not publicly reachable. Apply Alembic migrations through head before using this feature. See [QR access and deployment notes](docs/qr-code-public-access.md).

## Deployment readiness

The repository includes Docker configuration for local/container use. A live Vercel/Render/Neon deployment still requires deployment-specific environment variables, production CORS origins, HTTPS, applying migrations, external QR verification, rotating the previously shared Neon credential, and checking Git history for exposed secrets. Do not deploy with placeholder credentials from `.env.example`.

## Environment Variables

Copy `.env.example` to `.env` (and optionally `backend/.env` / `frontend/.env`):

| Variable | Purpose |
| :--- | :--- |
| `DATABASE_URL` | Neon pooled PostgreSQL connection string (`postgresql+psycopg://...`) |
| `DIRECT_DATABASE_URL` | Optional direct Neon connection string used by Alembic migrations |
| `TEST_DATABASE_URL` | Optional separate PostgreSQL URL for Pytest (defaults to isolated `test_payassured` schema) |
| `SECRET_KEY` | Random cryptographic secret for JWT signing (min 32 chars) |
| `JWT_ALGORITHM` | Token signing algorithm (`HS256`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL (default `30`) |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token TTL (default `7`) |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins |
| `ADMIN_NAME` / `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Initial administrator credentials consumed by `init_admin` |
| `TIMEZONE` | Local timezone for alert date calculations (`Asia/Kolkata`) |
| `SMTP_*` | Optional email relay settings (not required to run locally) |

## Database Setup & Migrations

1. Ensure `.env` has a valid `DATABASE_URL` pointing to Neon PostgreSQL.
2. Run Alembic migrations from `backend/`:
   ```bash
   cd backend
   alembic upgrade head
   ```
3. Bootstrap the default administrator account (Argon2id hashed):
   ```bash
   python -m app.cli.init_admin
   ```
4. Seed idempotent sample data:
   ```bash
   python -m app.cli.seed_data
   ```
   Standalone SQL equivalents are also provided in `db/schema.sql` and `db/seed.sql`.

## Local Development Commands

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m app.cli.init_admin
python -m app.cli.seed_data
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Backend Tests
```bash
cd backend
pytest
```

## Docker Deployment

The `docker-compose.yml` runs the FastAPI backend and Nginx-served React frontend directly against your Neon PostgreSQL instance (no redundant local database container):

```bash
docker compose up --build -d
```

- Frontend UI: `http://localhost:5173`
- Backend API & OpenAPI docs: `http://localhost:8000/docs`
- Health probes: `GET /api/v1/health` and `GET /api/v1/health/db`
