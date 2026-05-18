"""Explainability endpoints — SHAP-based AI prediction explanations."""
import logging
from typing import Dict, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.security import get_current_user
from app.db.models.user import User
from app.services.explainability import explainability_engine

logger = logging.getLogger(__name__)
router = APIRouter()


class ExplainRequest(BaseModel):
    claim_id: str
    features: Dict[str, float]
    prediction: str = "denied"
    confidence: float = 0.75
    shap_values: Optional[Dict[str, float]] = None


@router.post("/explain")
async def explain_prediction(
    req: ExplainRequest,
    _: User = Depends(get_current_user),
):
    """Get SHAP-based explanation for a prediction."""
    explanation = explainability_engine.explain_prediction(
        claim_id=req.claim_id,
        features=req.features,
        prediction=req.prediction,
        confidence=req.confidence,
        shap_values=req.shap_values,
    )
    return {
        "claim_id": explanation.claim_id,
        "predicted_outcome": explanation.predicted_outcome,
        "confidence": explanation.confidence,
        "risk_level": explanation.risk_level,
        "explanation_text": explanation.explanation_text,
        "top_risk_factors": explanation.top_risk_factors,
        "top_protective_factors": explanation.top_protective_factors,
        "actionable_insights": explanation.actionable_insights,
        "feature_contributions": explanation.feature_contributions,
    }


@router.get("/feature-importance")
async def get_feature_importance(
    model_type: str = "parent",
    _: User = Depends(get_current_user),
):
    """Get global feature importance rankings."""
    return {
        "model_type": model_type,
        "features": explainability_engine.get_feature_importance(model_type),
    }
