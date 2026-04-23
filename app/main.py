from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import create_tables
from app.routers.routes import (
    auth_router, patients_router,
    appointments_router, clinics_router, stats_router,
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Create DB tables on startup (dev mode)."""
    await create_tables()
    print(f"✅ {settings.app_name} v{settings.version} ready")
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description="Healthcare clinic management API — FastAPI · PostgreSQL · Async Python",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3005", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount all routers under /api/v1
PREFIX = "/api/v1"
app.include_router(auth_router,         prefix=PREFIX)
app.include_router(patients_router,     prefix=PREFIX)
app.include_router(appointments_router, prefix=PREFIX)
app.include_router(clinics_router,      prefix=PREFIX)
app.include_router(stats_router,        prefix=PREFIX)


@app.get("/health")
async def health():
    return {"status": "ok", "version": settings.version}


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )
