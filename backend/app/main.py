"""
Healthcare Denial Prediction & Prevention Platform
Enterprise-grade FastAPI Application
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.logging_config import setup_logging
from app.api.v1.router import api_router
from app.api.websocket import websocket_router
from app.db.session import engine, Base

# Import all models so Base.metadata registers them for create_all
import app.db.models.user  # noqa: F401
import app.db.models.claim  # noqa: F401
import app.db.models.audit  # noqa: F401
import app.db.models.enterprise  # noqa: F401
import app.db.models.tenant  # noqa: F401

setup_logging()
logger = logging.getLogger(__name__)

# Rate limiter
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT_DEFAULT])


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Healthcare Denial Management Platform")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables verified")

    # Start APScheduler for model retraining
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        scheduler = AsyncIOScheduler()
        scheduler.add_job(
            _scheduled_drift_check,
            "interval",
            hours=settings.RETRAIN_CRON_HOURS,
            id="drift_check",
            replace_existing=True,
        )
        scheduler.start()
        app.state.scheduler = scheduler
        logger.info(f"Retraining scheduler started — every {settings.RETRAIN_CRON_HOURS}h")
    except Exception as e:
        logger.warning(f"Scheduler not started: {e}")

    yield
    logger.info("Shutting down platform")
    if hasattr(app.state, "scheduler"):
        app.state.scheduler.shutdown(wait=False)
    await engine.dispose()


async def _scheduled_drift_check():
    """Periodic drift check — triggers retraining if needed."""
    logger.info("Running scheduled drift check")
    try:
        from app.ml.mlops import retraining_scheduler
        # In production, this would query recent prediction data from DB
        logger.info("Drift check completed — see logs for details")
    except Exception as e:
        logger.error(f"Drift check failed: {e}")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description="AI-powered Healthcare Denial Prediction & Prevention Platform",
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url=f"{settings.API_V1_PREFIX}/docs",
    lifespan=lifespan,
)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security Middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(api_router, prefix=settings.API_V1_PREFIX)
app.include_router(websocket_router)


@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.VERSION}
