"""Auto-Fix & Multi-Agent API — AI-powered claim correction and agent orchestration."""
import logging
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.user import User
from app.core.security import require_permission
from app.services.auto_fix_engine import auto_fix_engine
from app.services.agent_orchestrator import agent_orchestrator

logger = logging.getLogger(__name__)
router = APIRouter()


class ClaimInput(BaseModel):
    claim_id: str = ""
    cpt_code: str = ""
    primary_icd10: str = ""
    provider_npi: str = ""
    payer_id: str = ""
    billed_amount: float = 0
    place_of_service: str = ""
    modifier_1: str = ""
    modifier_2: str = ""
    authorization_number: str = ""
    subscriber_id: str = ""
    group_number: str = ""
    patient_dob: str = ""
    service_date: str = ""


class BatchClaimInput(BaseModel):
    claims: List[ClaimInput]


# ─── Auto-Fix Endpoints ──────────────────────────────────────────

@router.post("/auto-fix")
async def generate_auto_fixes(
    claim: ClaimInput,
    current_user: User = Depends(require_permission("write:claims")),
):
    """Generate auto-fix suggestions for a single claim."""
    claim_data = claim.model_dump()
    fixes = auto_fix_engine.generate_fixes(
        claim_data=claim_data,
        prediction={"denial_category": "unknown"},
    )
    return fixes


@router.post("/auto-fix/with-prediction")
async def auto_fix_with_prediction(
    claim: ClaimInput,
    current_user: User = Depends(require_permission("write:claims")),
):
    """Run prediction then generate targeted auto-fixes."""
    result = await agent_orchestrator.process_claim(claim.model_dump())
    return {
        "prediction": result.get("prediction"),
        "auto_fixes": result.get("auto_fixes"),
        "workflow_decision": result.get("workflow_decision"),
    }


@router.get("/auto-fix/stats")
async def auto_fix_stats(
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get auto-fix engine statistics."""
    return auto_fix_engine.get_fix_stats()


# ─── Multi-Agent Endpoints ────────────────────────────────────────

@router.post("/agent/process")
async def agent_process_claim(
    claim: ClaimInput,
    current_user: User = Depends(require_permission("write:predictions")),
):
    """Process a claim through the full multi-agent pipeline."""
    result = await agent_orchestrator.process_claim(claim.model_dump())
    return result


@router.post("/agent/batch")
async def agent_batch_process(
    batch: BatchClaimInput,
    current_user: User = Depends(require_permission("write:predictions")),
):
    """Process multiple claims through the multi-agent pipeline."""
    claims = [c.model_dump() for c in batch.claims]
    result = await agent_orchestrator.process_batch(claims)
    return result


@router.get("/agent/stats")
async def agent_stats(
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get multi-agent orchestrator statistics."""
    return agent_orchestrator.get_stats()
