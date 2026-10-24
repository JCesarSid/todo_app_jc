import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import get_logger, setup_logging

# ---------------------------------------------------------------------------
# Logging — must be configured before any other module emits a log record
# ---------------------------------------------------------------------------
import logging

setup_logging(level=logging.DEBUG if settings.DEBUG else logging.INFO)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup and shutdown events."""
    logger.info("🚀  %s v%s starting up", settings.APP_NAME, settings.APP_VERSION)
    yield
    logger.info("🛑  %s shutting down", settings.APP_NAME)
    from app.core.database import engine
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Professional TODO REST API for personal task tracking.\n\n"
        "## Features\n"
        "- **JWT Authentication** — register, login, refresh tokens\n"
        "- **Task Management** — create, read, update (PUT/PATCH), delete\n"
        "- **Filtering** — by module, priority, status\n"
        "- **Pagination** — page / page_size query params\n"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# Middleware — CORS
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Middleware — HTTP request / response logger
# ---------------------------------------------------------------------------
@app.middleware("http")
async def http_logging_middleware(request: Request, call_next) -> Response:
    """
    Log every incoming request and its response.

    Request log includes:
      - HTTP method, path, query string
      - Client IP
      - Content-Type

    Response log includes:
      - HTTP status code
      - Processing time in ms
    """
    start = time.perf_counter()

    # Build a clean query string for the log (empty string if none)
    qs = f"?{request.url.query}" if request.url.query else ""
    client_ip = request.client.host if request.client else "unknown"

    logger.info(
        "REQUEST  | %s %s%s | client=%s | content-type=%s",
        request.method,
        request.url.path,
        qs,
        client_ip,
        request.headers.get("content-type", "-"),
    )

    try:
        response: Response = await call_next(request)
    except Exception as exc:
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.error(
            "RESPONSE | %s %s%s | status=500 | %.1f ms | ERROR: %s",
            request.method,
            request.url.path,
            qs,
            elapsed_ms,
            exc,
            exc_info=True,
        )
        raise

    elapsed_ms = (time.perf_counter() - start) * 1000
    level = logging.WARNING if response.status_code >= 400 else logging.INFO
    logger.log(
        level,
        "RESPONSE | %s %s%s | status=%d | %.1f ms",
        request.method,
        request.url.path,
        qs,
        response.status_code,
        elapsed_ms,
    )

    return response


# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(api_router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"], summary="Health check")
async def health_check():
    """Returns 200 OK when the service is running."""
    return JSONResponse({"status": "ok", "version": settings.APP_VERSION})
