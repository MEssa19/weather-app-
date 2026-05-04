import logging
import uuid
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database import engine
from app.models import Base
from app.routers import weather, locations, enrichment, export as export_router
from app.config import get_settings

settings = get_settings()
logging.basicConfig(level=settings.LOG_LEVEL)
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup (Alembic handles production migrations)
    Base.metadata.create_all(bind=engine)
    log.info("Database tables ensured.")
    yield
    log.info("Shutting down.")


app = FastAPI(
    title="Weather App API",
    description=(
        "RESTful weather data API powered by Open-Meteo. "
        "Supports full CRUD, export to JSON/CSV/XML/PDF/Markdown, "
        "and enrichment via YouTube and OpenStreetMap."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# ─── CORS ────────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Request ID + Logging middleware ─────────────────────────────────────────

@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())[:8]
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    log.info(
        "[%s] %s %s → %d  %.1fms",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        elapsed,
    )
    response.headers["X-Request-ID"] = request_id
    return response


# ─── Global exception handler ─────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    log.exception("Unhandled exception on %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again later."},
    )


# ─── Routers ─────────────────────────────────────────────────────────────────

app.include_router(weather.router)
app.include_router(locations.router)
app.include_router(enrichment.router)
app.include_router(export_router.router)


# ─── Health check ─────────────────────────────────────────────────────────────

@app.get("/health", tags=["Meta"])
def health():
    return {"status": "ok", "version": app.version}


@app.get("/", tags=["Meta"])
def root():
    return {
        "message": "Weather App API",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
    }
