"""
TripCraft — FastAPI application entry point.

Sets up CORS, routers, startup/shutdown events, and structured logging middleware.
"""

import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from app.core.config import settings
from app.core.database import engine
from app.core.redis import init_redis, close_redis
from app.core.logging import setup_logging, get_logger
from app.api.geocode import router as geocode_router
from app.api.itinerary import router as itinerary_router
from app.api.health import router as health_router

logger = get_logger("main")

# Resolve dist/ path relative to project root (parent of app/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_DIST_DIR = _PROJECT_ROOT / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown events."""
    # Startup
    setup_logging()
    logger.info("starting_tripcraft", version="1.0.0")

    # Initialize cache
    await init_redis()
    logger.info("cache_initialized")

    yield

    # Shutdown
    logger.info("shutting_down_tripcraft")
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title="TripCraft API",
    description="AI-assisted travel itinerary recommendation system using free, open APIs.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS — locked to frontend origin
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.cors_origin],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging middleware
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Log every request with ID, latency, and status."""
    request_id = str(uuid.uuid4())[:8]
    start = time.monotonic()

    # Bind request context for structured logging
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)

    try:
        response = await call_next(request)
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        logger.info(
            "request_completed",
            method=request.method,
            path=str(request.url.path),
            status=response.status_code,
            latency_ms=latency_ms,
        )
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as e:
        latency_ms = round((time.monotonic() - start) * 1000, 2)
        logger.error(
            "request_failed",
            method=request.method,
            path=str(request.url.path),
            error=str(e),
            latency_ms=latency_ms,
        )
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "INTERNAL_ERROR", "message": "An unexpected error occurred."}},
        )


# Include routers
app.include_router(geocode_router)
app.include_router(itinerary_router)
app.include_router(health_router)


# Serve static assets and handle client-side routing for the React SPA
@app.get("/{full_path:path}")
async def serve_react_app(full_path: str):
    """Serve the React SPA. API docs and routes are handled above by routers."""
    # Don't intercept API documentation or unhandled API routes
    if full_path.startswith(("api/", "docs", "redoc")) or full_path == "openapi.json":
        return JSONResponse(status_code=404, content={"detail": "Not Found"})

    # Serve the exact file if it exists (e.g. /assets/index.js)
    file_path = _DIST_DIR / full_path
    if full_path and file_path.is_file():
        return FileResponse(file_path)

    # Fallback to index.html for React Router
    index_path = _DIST_DIR / "index.html"
    if index_path.is_file():
        return FileResponse(index_path)

    return JSONResponse(
        status_code=404,
        content={"error": "Frontend build not found in dist/. Run 'npm run build' first."},
    )
