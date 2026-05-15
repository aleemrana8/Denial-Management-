"""Prediction endpoints: single claim, batch, and explainability."""
import logging
from typing import List, Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.claim import Claim
from app.db.models.user import User
from app.core.security import require_permission
from app.ml.inference import predictor
from app.services.data_pipeline import data_cleaner, feature_engineer, rule_engine
from app.services.ptl_engine import ptl_engine
from app.services.gpt_engine import gpt_engine

logger = logging.getLogger(__name__)
router = APIRouter()


class PredictionRequest(BaseModel):
    claim_id: str
    patient_id: str = ""
    provider_npi: str = ""
    payer_id: str = ""
    payer_name: str = ""
    primary_icd10: str = ""
    cpt_code: str = ""
    billed_amount: float = 0.0
    service_date: str = ""
    modifier_1: Optional[str] = None
    modifier_2: Optional[str] = None
    authorization_number: Optional[str] = None
    place_of_service: str = "11"
    units: int = 1


class PredictionResponse(BaseModel):
    claim_id: str
    predicted_outcome: str
    denial_probability: float
    confidence: float
    denial_category: Optional[str]
    denial_code: Optional[str]
    ptl_risk_score: float
    ptl_risk_level: str
    risk_factors: list
    ai_recommendation: Optional[dict]
    explanation: Optional[dict]


class BatchPredictionRequest(BaseModel):
    claims: List[PredictionRequest]
    include_recommendations: bool = False


@router.post("/predict", response_model=PredictionResponse)
async def predict_single(
    req: PredictionRequest,
    include_explanation: bool = False,
    include_recommendation: bool = True,
    current_user: User = Depends(require_permission("read:predictions")),
):
    """Run hierarchical denial prediction on a single claim."""
    try:
        # Clean and engineer features
        claim_dict = req.model_dump()
        df = data_cleaner.clean([claim_dict])
        df = feature_engineer.transform(df)
        df = rule_engine.validate(df)

        features = feature_engineer.get_feature_vector(df)

        # Run ML prediction
        prediction = predictor.predict(features[0])

        # PTL analysis
        claim_with_features = {**claim_dict, **df.iloc[0].to_dict()}
        ptl_result = ptl_engine.analyze(claim_with_features, prediction)

        # Explanation
        explanation = None
        if include_explanation:
            explanation = predictor.explain_prediction(features[0])

        # GPT recommendation
        recommendation = None
        if include_recommendation and prediction["predicted_outcome"] == "denied":
            recommendation = await gpt_engine.generate_recommendation(
                claim_with_features, prediction, ptl_result.to_dict()
            )

        return PredictionResponse(
            claim_id=req.claim_id,
            predicted_outcome=prediction["predicted_outcome"],
            denial_probability=prediction["denial_probability"],
            confidence=prediction["confidence"],
            denial_category=prediction.get("denial_category"),
            denial_code=prediction.get("denial_code"),
            ptl_risk_score=ptl_result.risk_score,
            ptl_risk_level=ptl_result.risk_level,
            risk_factors=[rf for rf in ptl_result.risk_factors],
            ai_recommendation=recommendation,
            explanation=explanation,
        )

    except Exception as e:
        logger.error(f"Prediction failed for claim {req.claim_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/predict/batch")
async def predict_batch(
    req: BatchPredictionRequest,
    current_user: User = Depends(require_permission("read:predictions")),
):
    """Run predictions on multiple claims."""
    results = []
    errors = []

    claim_dicts = [c.model_dump() for c in req.claims]
    df = data_cleaner.clean(claim_dicts)
    df = feature_engineer.transform(df)
    df = rule_engine.validate(df)
    features = feature_engineer.get_feature_vector(df)

    predictions = predictor.predict_batch(features)

    for i, (claim_dict, prediction) in enumerate(zip(claim_dicts, predictions)):
        try:
            claim_with_features = {**claim_dict, **df.iloc[i].to_dict()}
            ptl_result = ptl_engine.analyze(claim_with_features, prediction)

            recommendation = None
            if req.include_recommendations and prediction["predicted_outcome"] == "denied":
                recommendation = await gpt_engine.generate_recommendation(
                    claim_with_features, prediction, ptl_result.to_dict()
                )

            results.append({
                "claim_id": claim_dict["claim_id"],
                "predicted_outcome": prediction["predicted_outcome"],
                "denial_probability": prediction["denial_probability"],
                "denial_category": prediction.get("denial_category"),
                "denial_code": prediction.get("denial_code"),
                "ptl_risk_score": ptl_result.risk_score,
                "ptl_risk_level": ptl_result.risk_level,
                "ai_recommendation": recommendation,
            })
        except Exception as e:
            errors.append({"index": i, "claim_id": claim_dict.get("claim_id"), "error": str(e)})

    # Batch summary stats
    denied_count = sum(1 for r in results if r["predicted_outcome"] == "denied")
    total_risk = sum(r.get("ptl_risk_score", 0) for r in results)

    return {
        "results": results,
        "errors": errors,
        "summary": {
            "total": len(req.claims),
            "predicted_denied": denied_count,
            "predicted_accepted": len(results) - denied_count,
            "average_risk_score": round(total_risk / max(len(results), 1), 1),
        },
    }


@router.get("/explain/{claim_id}")
async def explain_prediction(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:predictions")),
):
    """Get SHAP explanation for an existing claim's prediction."""
    result = await db.execute(select(Claim).where(Claim.claim_id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    claim_dict = {col.name: getattr(claim, col.name) for col in Claim.__table__.columns}
    df = data_cleaner.clean([claim_dict])
    df = feature_engineer.transform(df)
    features = feature_engineer.get_feature_vector(df)

    explanation = predictor.explain_prediction(features[0])
    return {"claim_id": claim_id, "explanation": explanation}
