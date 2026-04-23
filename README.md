# MedSync FastAPI 🏥🐍

**Healthcare clinic management API — Python · FastAPI · PostgreSQL · SQLAlchemy · JWT**

A production-grade REST API for managing clinic patients and appointments. Demonstrates async Python, Pydantic v2 validation, SQLAlchemy 2.0 async ORM, JWT authentication with RBAC, and pytest testing.

---

## Quick Start

```bash
git clone https://github.com/shalinpanchal/medsync-fastapi
cd medsync-fastapi
docker-compose up --build
```

| Service      | URL                              |
|--------------|----------------------------------|
| Frontend     | http://localhost:3005             |
| API          | http://localhost:8000             |
| Swagger Docs | http://localhost:8000/docs        |
| ReDoc        | http://localhost:8000/redoc       |

---

## API Usage

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@demo.com","password":"demo1234","full_name":"Admin","role":"admin"}'

# Set token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@demo.com","password":"demo1234"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# Create a clinic
curl -X POST http://localhost:8000/api/v1/clinics \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"Ottawa Clinic","timezone":"America/Toronto"}'

# Create a patient
curl -X POST http://localhost:8000/api/v1/patients \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"mrn":"MRN-001","full_name":"Jane Doe","clinic_id":"<clinic-id>"}'

# List patients with search
curl "http://localhost:8000/api/v1/patients?search=Jane" \
  -H "Authorization: Bearer $TOKEN"

# Dashboard stats
curl http://localhost:8000/api/v1/stats -H "Authorization: Bearer $TOKEN"
```

---

## Project Structure

```
06-medsync-fastapi/
├── app/
│   ├── main.py                  # FastAPI app, CORS, lifespan, router mount
│   ├── config.py                # Pydantic Settings (env vars)
│   ├── database.py              # Async SQLAlchemy engine + session
│   ├── models/models.py         # SQLAlchemy ORM models
│   ├── schemas/schemas.py       # Pydantic v2 request/response schemas
│   ├── routers/routes.py        # All API routes (auth, patients, appointments)
│   └── services/auth.py         # JWT sign/verify, RBAC dependency
├── tests/
│   └── test_api.py              # pytest-asyncio tests
├── frontend/src/App.tsx         # React dashboard
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
└── pytest.ini
```

---

## System Requirements

| Tool           | Version |
|----------------|---------|
| Docker         | 24+     |
| Docker Compose | 2.20+   |
| Python         | 3.12+ (dev) |

---

## Development (without Docker)

```bash
# Infrastructure
docker-compose up postgres redis -d

# Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

cp .env.example .env

# Run
uvicorn app.main:app --reload --port 8000
```

---

## Run Tests

```bash
source venv/bin/activate
pytest tests/ -v
pytest tests/ -v --tb=short   # short tracebacks
```

---

## Key Engineering Decisions

**Async all the way** — FastAPI + SQLAlchemy 2.0 async + asyncpg driver. Every DB call is non-blocking; the event loop handles thousands of concurrent connections on a single thread.

**Pydantic v2 validation** — `field_validator` with strict enum checks on `role` and `status` fields. Invalid values raise validation errors before hitting the DB — not after.

**RBAC as FastAPI dependency** — `require_role("admin", "nurse")` is a dependency factory that plugs into any route with zero boilerplate. Cleanly separates auth logic from business logic.

**SQLAlchemy 2.0 mapped columns** — Type-annotated `Mapped[str]` columns provide IDE autocompletion and runtime type safety without separate type stubs.

**Lifespan context manager** — DB table creation runs in `@asynccontextmanager lifespan` (the modern FastAPI pattern, replacing deprecated `on_event`).

---

## License
MIT
