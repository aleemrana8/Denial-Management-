"""Admin & model management endpoints."""
import logging
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.db.models.user import User
from app.db.models.enterprise import Practice, Notification
from app.core.security import require_role
from app.core.config import settings

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/users")
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """List all users (admin only)."""
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    users = result.scalars().all()
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "organization": u.organization,
            "created_at": str(u.created_at),
        }
        for u in users
    ]


@router.put("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    role: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Change a user's role."""
    if role not in ("admin", "analyst", "reviewer", "viewer"):
        raise HTTPException(status_code=400, detail="Invalid role")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.role = role
    await db.commit()
    return {"id": user_id, "role": role}


@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Deactivate a user account."""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    await db.commit()
    return {"id": user_id, "is_active": False}


@router.get("/stats")
async def admin_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Admin dashboard stats."""
    user_count = await db.scalar(select(func.count(User.id)))
    active_count = await db.scalar(select(func.count(User.id)).where(User.is_active == True))
    practice_count = await db.scalar(select(func.count(Practice.id)))

    return {
        "total_users": user_count or 0,
        "active_users": active_count or 0,
        "total_practices": practice_count or 0,
    }


# --- Model Management ---

@router.get("/models")
async def list_models(
    current_user: User = Depends(require_role("admin")),
):
    """List available ML models and their status."""
    model_dir = settings.MODEL_DIR
    models = []
    model_files = [
        ("parent_catboost", "parent_catboost.cbm", "Binary denial/accepted"),
        ("parent_xgboost", "parent_xgboost.joblib", "Binary denial/accepted"),
        ("parent_lightgbm", "parent_lightgbm.joblib", "Binary denial/accepted"),
        ("child_catboost", "child_catboost.cbm", "Denial category (8-class)"),
        ("child_xgboost", "child_xgboost.joblib", "Denial category (8-class)"),
        ("child_lightgbm", "child_lightgbm.joblib", "Denial category (8-class)"),
        ("subchild_catboost", "subchild_catboost.cbm", "Denial code (16-class)"),
        ("subchild_xgboost", "subchild_xgboost.joblib", "Denial code (16-class)"),
        ("ptl_lightgbm", "ptl_lightgbm.joblib", "PTL type classifier"),
    ]

    for name, filename, description in model_files:
        path = os.path.join(model_dir, filename)
        exists = os.path.exists(path)
        size = os.path.getsize(path) if exists else 0
        metrics_path = os.path.join(model_dir, f"{name.rsplit('_', 1)[0]}_ensemble_metrics.json")
        models.append({
            "name": name,
            "filename": filename,
            "description": description,
            "exists": exists,
            "size_bytes": size,
            "has_metrics": os.path.exists(metrics_path),
        })

    return {"models": models, "model_dir": model_dir}


@router.post("/models/reload")
async def reload_models(
    current_user: User = Depends(require_role("admin")),
):
    """Reload all ML models from disk."""
    try:
        from app.ml.inference import predictor
        predictor.load_models()
        return {"status": "models_reloaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to reload models: {e}")


@router.get("/models/experiments")
async def list_experiments(
    model_type: Optional[str] = None,
    current_user: User = Depends(require_role("admin")),
):
    """List model training experiments."""
    from app.ml.mlops import experiment_tracker
    experiments = experiment_tracker.list_experiments(model_type=model_type)
    return {"experiments": experiments}


@router.get("/models/drift")
async def get_drift_status(
    current_user: User = Depends(require_role("admin")),
):
    """Get current drift detection status."""
    from app.ml.mlops import drift_detector
    if drift_detector.reference_stats:
        meta = drift_detector.reference_stats.get("_meta", {})
        return {
            "has_reference": True,
            "reference_samples": meta.get("n_samples", 0),
            "reference_features": meta.get("n_features", 0),
            "reference_created": meta.get("created_at"),
        }
    return {"has_reference": False}


@router.get("/models/versions")
async def list_model_versions(
    model_name: Optional[str] = None,
    current_user: User = Depends(require_role("admin")),
):
    """List model versions."""
    from app.ml.mlops import version_manager
    if model_name:
        versions = version_manager.list_versions(model_name)
        active = version_manager.get_active_version(model_name)
        return {"model_name": model_name, "versions": versions, "active_version": active}
    return {"versions": version_manager.versions}
