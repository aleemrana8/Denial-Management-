"""MLOps endpoints — model registry, drift detection, retraining."""
import logging
from typing import Dict, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.security import get_current_user, require_role
from app.db.models.user import User
from app.ml.retraining_pipeline import retraining_pipeline

logger = logging.getLogger(__name__)
router = APIRouter()


class RegisterModelInput(BaseModel):
    model_type: str  # parent, child, subchild
    algorithm: str = "catboost"
    metrics: Dict[str, float]
    training_samples: int = 0
    is_champion: bool = False


class RetrainingTriggerInput(BaseModel):
    model_type: str
    trigger: str = "manual"


class RetrainingCompleteInput(BaseModel):
    job_id: str
    new_metrics: Dict[str, float]
    algorithm: str = "catboost"
    training_samples: int = 0


@router.get("/registry")
async def get_model_registry(_: User = Depends(get_current_user)):
    """Get full model registry — versions, champions, history."""
    return retraining_pipeline.get_model_registry()


@router.post("/register")
async def register_model(
    req: RegisterModelInput,
    _: User = Depends(require_role("admin", "analyst")),
):
    """Register a new model version."""
    version = retraining_pipeline.register_model(
        model_type=req.model_type,
        algorithm=req.algorithm,
        metrics=req.metrics,
        training_samples=req.training_samples,
        is_champion=req.is_champion,
    )
    return {
        "version_id": version.version_id,
        "model_type": version.model_type,
        "is_champion": version.is_champion,
    }


@router.get("/drift")
async def get_drift_summary(_: User = Depends(get_current_user)):
    """Get drift detection summary across all models."""
    return retraining_pipeline.get_drift_summary()


@router.post("/drift/check/{model_type}")
async def check_drift(
    model_type: str,
    _: User = Depends(get_current_user),
):
    """Run drift detection on a specific model type."""
    report = retraining_pipeline.detect_drift(model_type)
    return {
        "model_type": model_type,
        "drift_detected": report.drift_detected,
        "drift_score": report.drift_score,
        "drifted_features": report.drifted_features,
        "recommendation": report.recommendation,
        "details": report.details,
    }


@router.post("/retrain")
async def trigger_retraining(
    req: RetrainingTriggerInput,
    _: User = Depends(require_role("admin", "analyst")),
):
    """Trigger a model retraining job."""
    job = retraining_pipeline.trigger_retraining(
        model_type=req.model_type,
        trigger=req.trigger,
    )
    return {
        "job_id": job.job_id,
        "model_type": job.model_type,
        "trigger": job.trigger,
        "status": job.status,
    }


@router.post("/retrain/complete")
async def complete_retraining(
    req: RetrainingCompleteInput,
    _: User = Depends(require_role("admin")),
):
    """Complete a retraining job — auto-promotes if metrics improve."""
    result = retraining_pipeline.complete_retraining(
        job_id=req.job_id,
        new_metrics=req.new_metrics,
        algorithm=req.algorithm,
        training_samples=req.training_samples,
    )
    return result


@router.get("/retrain/history")
async def get_retraining_history(_: User = Depends(get_current_user)):
    """Get retraining job history."""
    return retraining_pipeline.get_retraining_history()
