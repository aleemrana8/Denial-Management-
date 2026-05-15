"""System health and monitoring endpoints."""
import logging
import os
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.db.session import get_db
from app.db.models.user import User
from app.core.security import require_role
from app.core.config import settings
from app.ml.inference import predictor

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health():
    return {
        "status": "healthy",
        "version": settings.VERSION,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/detailed")
async def detailed_health(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    checks = {}

    # Database
    try:
        await db.execute(text("SELECT 1"))
        checks["database"] = {"status": "healthy"}
    except Exception as e:
        checks["database"] = {"status": "unhealthy", "error": str(e)}

    # ML Models
    checks["ml_models"] = {
        "parent_loaded": predictor.parent_model is not None,
        "child_loaded": predictor.child_model is not None,
        "subchild_loaded": predictor.subchild_model is not None,
    }

    # Disk
    try:
        model_dir = settings.MODEL_DIR
        if os.path.exists(model_dir):
            files = os.listdir(model_dir)
            checks["model_files"] = files
    except Exception:
        checks["model_files"] = []

    overall = "healthy" if checks["database"]["status"] == "healthy" else "degraded"

    return {
        "status": overall,
        "version": settings.VERSION,
        "checks": checks,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.post("/models/reload")
async def reload_models(
    current_user: User = Depends(require_role("admin")),
):
    """Hot-reload ML models from disk."""
    try:
        predictor.load_models()
        return {"message": "Models reloaded successfully"}
    except Exception as e:
        return {"message": f"Model reload failed: {str(e)}", "status": "error"}
