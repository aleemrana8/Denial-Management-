"""Validation endpoints — pre-submission claim validation."""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.db.models.user import User
from app.core.security import require_permission
from app.services.validation_engine import validation_engine

logger = logging.getLogger(__name__)
router = APIRouter()


class ValidationRequest(BaseModel):
    claim_id: str = ""
    patient_id: str = ""
    patient_gender: str = ""
    patient_dob: str = ""
    provider_npi: str = ""
    billing_provider_npi: str = ""
    rendering_provider_npi: str = ""
    provider_taxonomy: str = ""
    payer_id: str = ""
    payer_name: str = ""
    primary_icd10: str = ""
    secondary_icd10: str = ""
    cpt_code: str = ""
    modifier_1: str = ""
    modifier_2: str = ""
    modifier_3: str = ""
    modifier_4: str = ""
    billed_amount: float = 0.0
    allowed_amount: float = 0.0
    units: int = 1
    place_of_service: str = ""
    service_date: str = ""
    admission_date: str = ""
    discharge_date: str = ""
    authorization_number: str = ""
    prior_auth_required: bool = False
    claim_type: str = "professional"
    revenue_code: str = ""
    drg_code: str = ""
    facility_code: str = ""


class BatchValidationRequest(BaseModel):
    claims: List[ValidationRequest]


@router.post("/validate")
async def validate_claim(
    req: ValidationRequest,
    current_user: User = Depends(require_permission("read:claims")),
):
    """Validate a single claim against all business rules."""
    result = validation_engine.validate(req.model_dump())
    return result.to_dict()


@router.post("/validate/batch")
async def validate_batch(
    req: BatchValidationRequest,
    current_user: User = Depends(require_permission("read:claims")),
):
    """Validate multiple claims."""
    results = validation_engine.validate_batch([c.model_dump() for c in req.claims])
    return {
        "results": [r.to_dict() for r in results],
        "summary": {
            "total": len(results),
            "valid": sum(1 for r in results if r.is_valid),
            "invalid": sum(1 for r in results if not r.is_valid),
            "total_errors": sum(len(r.errors) for r in results),
            "total_warnings": sum(len(r.warnings) for r in results),
        },
    }
