"""AI Suggestions endpoints — corrective actions from GPT/ML."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.db.session import get_db
from app.db.models.enterprise import AISuggestion
from app.db.models.claim import Claim
from app.db.models.user import User
from app.core.security import require_permission
from app.services.gpt_engine import gpt_engine

logger = logging.getLogger(__name__)
router = APIRouter()


class SuggestionFeedbackRequest(BaseModel):
    status: str  # accepted, rejected, modified
    user_notes: Optional[str] = None


@router.get("/")
async def list_suggestions(
    claim_id: Optional[str] = None,
    status: Optional[str] = None,
    suggestion_type: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:predictions")),
):
    """List AI suggestions."""
    filters = []
    if claim_id:
        filters.append(AISuggestion.claim_id == claim_id)
    if status:
        filters.append(AISuggestion.status == status)
    if suggestion_type:
        filters.append(AISuggestion.suggestion_type == suggestion_type)

    query = select(AISuggestion).where(and_(*filters) if filters else True)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(AISuggestion.created_at.desc()).offset((page - 1) * per_page).limit(per_page)

    result = await db.execute(query)
    suggestions = result.scalars().all()

    return {
        "items": [
            {
                "id": s.id,
                "claim_id": s.claim_id,
                "suggestion_type": s.suggestion_type,
                "summary": s.explanation,
                "corrective_steps": s.corrective_steps,
                "corrected_fields": s.corrected_fields,
                "confidence": float(s.confidence or 0),
                "status": s.status,
                "created_at": str(s.created_at),
            }
            for s in suggestions
        ],
        "total": total,
    }


@router.post("/generate/{claim_id}")
async def generate_suggestion(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:predictions")),
):
    """Generate AI suggestion for a claim."""
    result = await db.execute(select(Claim).where(Claim.claim_id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    claim_dict = {col.name: getattr(claim, col.name) for col in Claim.__table__.columns}

    try:
        recommendation = await gpt_engine.generate_recommendation(
            claim_dict,
            {"predicted_outcome": claim.predicted_outcome or "unknown", "denial_probability": claim.prediction_confidence or 0},
            {},
        )

        suggestion = AISuggestion(
            claim_id=claim_id,
            suggestion_type="denial_prevention",
            explanation=recommendation.get("summary", "No recommendation available"),
            corrective_steps=recommendation.get("corrective_steps"),
            corrected_fields=recommendation.get("corrected_fields"),
            confidence=recommendation.get("confidence", 0),
            llm_model="gpt-4",
            status="pending",
        )
        db.add(suggestion)
        await db.commit()
        await db.refresh(suggestion)

        return {"id": suggestion.id, "recommendation": recommendation}
    except Exception as e:
        logger.error(f"Failed to generate suggestion for {claim_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{suggestion_id}/feedback")
async def submit_feedback(
    suggestion_id: int,
    req: SuggestionFeedbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:predictions")),
):
    """Submit feedback on an AI suggestion."""
    result = await db.execute(select(AISuggestion).where(AISuggestion.id == suggestion_id))
    suggestion = result.scalar_one_or_none()
    if not suggestion:
        raise HTTPException(status_code=404, detail="Suggestion not found")

    suggestion.status = req.status
    await db.commit()
    return {"id": suggestion_id, "status": req.status}
