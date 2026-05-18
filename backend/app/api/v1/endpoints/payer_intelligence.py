"""Payer Intelligence API — payer profiles, strategies, comparisons, behavior prediction."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.user import User
from app.core.security import require_permission
from app.services.payer_intelligence import payer_intelligence

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/profile/{payer_id}")
async def get_payer_profile(
    payer_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get comprehensive payer intelligence profile."""
    profile = await payer_intelligence.build_payer_profile(payer_id, db)
    return {
        "payer_id": profile.payer_id,
        "denial_rate": profile.denial_rate,
        "risk_score": profile.risk_score,
        "appeal_success_rate": profile.appeal_success_rate,
        "top_denial_codes": profile.top_denial_codes,
        "top_denial_categories": profile.top_denial_categories,
        "authorization_strictness": profile.authorization_strictness,
        "timely_filing_days": profile.timely_filing_days,
        "rules": profile.rules,
        "last_updated": profile.last_updated.isoformat() if profile.last_updated else None,
    }


@router.get("/strategy/{payer_id}")
async def get_submission_strategy(
    payer_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """Get optimal submission strategy for a payer."""
    strategy = await payer_intelligence.get_submission_strategy(
        payer_id, {}, db
    )
    return strategy


@router.get("/comparison")
async def payer_comparison(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Compare all payers by denial performance."""
    comparisons = await payer_intelligence.get_payer_comparison(db)
    return {"payers": comparisons, "total": len(comparisons)}


@router.post("/predict-behavior/{payer_id}")
async def predict_payer_behavior(
    payer_id: str,
    claim_data: dict,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:predictions")),
):
    """Predict how a payer will respond to a claim."""
    prediction = await payer_intelligence.predict_payer_behavior(
        payer_id, claim_data, db
    )
    return prediction
