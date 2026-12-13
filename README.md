# AI Security SaaS Platform

A production-oriented enterprise AI Security SaaS boilerplate engineered with **FastAPI**, **Python 3.12**, **Next.js 14**, **TypeScript**, **PostgreSQL**, and **SQLAlchemy 2.0**.

This project provides an enterprise-ready architecture for building LLM guardrails, prompt injection detection, data leakage prevention (PII/secrets), model vulnerability scanning, and compliance auditing.

---

## 🏗 System Architecture & Directory Structure

```text
.
├── docker-compose.yml              # Multi-container orchestration (PostgreSQL, Backend, Frontend)
├── .env.example                    # Global environment variable templates
├── .gitignore                      # Monorepo git ignore rules
├── README.md                       # Comprehensive setup and architecture guide
│
├── backend/                        # FastAPI Python 3.12 + SQLAlchemy 2.0
│   ├── alembic/                    # Database migrations management (async SQLAlchemy)
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions/
│   ├── app/
│   │   ├── api/                    # Versioned modular API endpoints
│   │   │   └── v1/
│   │   │       ├── router.py       # Master V1 router registry
│   │   │       └── endpoints/      # Individual feature router skeletons
│   │   │           ├── audit_logs.py
│   │   │           ├── auth.py
│   │   │           ├── health.py
│   │   │           ├── organizations.py
│   │   │           ├── scans.py
│   │   │           └── security_rules.py
│   │   ├── core/                   # Infrastructure, settings, DB engine, security
│   │   │   ├── config.py           # Pydantic Settings with CORS, DB, & JWT validation
│   │   │   ├── database.py         # Async SQLAlchemy engine & AsyncSessionLocal
│   │   │   ├── dependencies.py     # FastAPI dependency injection helpers
│   │   │   ├── logging.py          # Structured JSON / dev console logging
│   │   │   └── security.py         # Passlib bcrypt hashing & JWT token handling
│   │   ├── models/                 # Declarative SQLAlchemy ORM models
│   │   │   ├── base.py             # Base, UUIDMixin, TimestampMixin
│   │   │   ├── security.py         # SecurityRule, ThreatScan, AuditLog
│   │   │   └── user.py             # User, Organization, ApiKey
│   │   ├── schemas/                # Strict Pydantic v2 schemas
│   │   │   ├── auth.py
│   │   │   ├── common.py           # HealthCheckResponse, PaginatedResponse
│   │   │   ├── organization.py
│   │   │   └── security.py         # ScanRequest, ScanResponse, Rule schemas
│   │   ├── services/               # Modular business logic services (skeletons)
│   │   │   ├── audit_service.py
│   │   │   ├── auth_service.py
│   │   │   └── security_engine.py
│   │   └── main.py                 # FastAPI application factory and lifespan
│   ├── tests/                      # Pytest async test suite
│   │   ├── conftest.py
│   │   └── test_health.py
│   ├── alembic.ini                 # Alembic configuration
│   ├── Dockerfile                  # Production slim Python container
│   ├── pyproject.toml              # Tooling configuration (Ruff, Pytest)
│   ├── requirements.txt            # Production dependencies
│   └── requirements-dev.txt        # Development and testing tools
│
└── frontend/                       # Next.js 14 App Router + TypeScript + Tailwind
    ├── src/
    │   ├── app/                    # Next.js App Router pages
    │   │   ├── (auth)/             # Route group: /login, /register
    │   │   ├── (dashboard)/        # Route group: /dashboard, /rules, /scans, /settings
    │   │   ├── globals.css         # Dark theme Tailwind styling
    │   │   ├── layout.tsx          # Root layout
    │   │   └── page.tsx            # Modern landing page skeleton
    │   ├── components/             # Reusable UI & Layout components
    │   │   ├── layout/
    │   │   │   ├── header.tsx
    │   │   │   └── sidebar.tsx
    │   │   └── ui/                 # Atomic UI primitives
    │   ├── lib/                    # Client libraries and configurations
    │   │   ├── api.ts              # Axios instance with auth interceptors
    │   │   ├── constants.ts        # App constants and navigation links
    │   │   └── utils.ts            # Tailwind clsx/twMerge utilities
    │   └── types/                  # Domain TypeScript interfaces & types
    │       ├── api.ts
    │       ├── index.ts
    │       └── security.ts         # AI Threat & Guardrail type contracts
    ├── Dockerfile                  # Multi-stage Next.js production build
    ├── next.config.mjs             # Next.js configuration
    ├── package.json                # Frontend dependencies and scripts
    ├── postcss.config.mjs          # PostCSS configuration
    ├── tailwind.config.ts          # Tailwind theme configuration
    └── tsconfig.json               # TypeScript strict configuration
```

---

## 🚀 Quick Start with Docker Compose

The fastest way to spin up the entire stack (PostgreSQL, FastAPI Backend, and Next.js Frontend):

1. **Clone & enter workspace**:
   ```bash
   cd sv1
   ```

2. **Configure environment variables**:
   ```bash
   cp .env.example .env
   ```

3. **Start services**:
   ```bash
   docker compose up --build
   ```

4. **Access the services**:
   - **Frontend Application**: [http://localhost:3000](http://localhost:3000)
   - **Backend API Docs (Swagger UI)**: [http://localhost:8000/api/v1/docs](http://localhost:8000/api/v1/docs)
   - **Backend API Docs (ReDoc)**: [http://localhost:8000/api/v1/redoc](http://localhost:8000/api/v1/redoc)
   - **Health Check Endpoint**: [http://localhost:8000/api/v1/health](http://localhost:8000/api/v1/health)
   - **PostgreSQL Database**: `localhost:5432` (database: `ai_security_db`)

---

## 💻 Manual Local Development Setup

If you prefer to run the backend and frontend directly on your host machine:

### Prerequisites

- **Python**: `>= 3.11` (Python 3.12 recommended)
- **Node.js**: `>= 18.18.0` (Node 20+ recommended)
- **PostgreSQL**: `>= 15.0` (or run a standalone postgres container via `docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=ai_security_db postgres:16-alpine`)

---

### 1. Backend Setup (FastAPI & SQLAlchemy)

1. **Navigate to backend directory**:
   ```bash
   cd backend
   ```

2. **Create and activate a virtual environment**:
   - On Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   - On macOS/Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements-dev.txt
   ```

4. **Configure environment**:
   ```bash
   cp .env.example .env
   ```
   *(Update `DATABASE_URL` in `.env` if your local Postgres credentials differ).*

5. **Run database migrations (when database is reachable)**:
   ```bash
   alembic upgrade head
   ```

6. **Start FastAPI development server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

7. **Run tests**:
   ```bash
   pytest
   ```

---

### 2. Frontend Setup (Next.js & TypeScript)

1. **Navigate to frontend directory**:
   ```bash
   cd frontend
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env.local
   ```

3. **Install dependencies**:
   ```bash
   npm install
   ```

4. **Run development server**:
   ```bash
   npm run dev
   ```

5. **Type check & build validation**:
   ```bash
   npm run typecheck
   npm run build
   ```

---

## 🔒 Security & Architectural Highlights

- **Separation of Concerns**: Complete decoupling of client rendering (`frontend/`) and high-throughput security evaluation (`backend/`).
- **Modern Async SQLAlchemy 2.0**: Utilizing `asyncpg` drivers and `AsyncSession` for high-concurrency async operations.
- **Strict Typing**: Full end-to-end type safety with Pydantic v2 schemas on the backend and TypeScript contracts on the frontend.
- **Enterprise Multi-tenancy Ready**: Built-in support for Organizations, API keys, and scoped security policies.
- **Structured Logging**: `structlog` integration designed for cloud monitoring (Datadog, CloudWatch, Loki).
- **Extensible Security Engine**: Ready for integration with prompt injection classifiers (e.g. DeBERTa, Llama-Guard, heuristics), regex PII detectors, and DLP masking rules.

---

## 🧭 Next Implementation Steps

1. **Authentication**: Implement JWT token issuance and password verification in `backend/app/services/auth_service.py`.
2. **AI Guardrail Engine**: Connect heuristic or ML-based prompt injection detection in `backend/app/services/security_engine.py`.
3. **Database Migrations**: Generate initial Alembic revision (`alembic revision --autogenerate -m "initial schema"`).
4. **Dashboard Integration**: Connect React Query hooks in `frontend/src/` to live `/api/v1/` endpoints.
