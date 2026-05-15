"""Claims CRUD endpoints with filtering, pagination, and batch operations."""
import logging
from typing import Optional, List
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_

from app.db.session import get_db
from app.db.models.claim import Claim
from app.db.models.user import User
from app.core.security import get_current_user, require_permission

logger = logging.getLogger(__name__)
router = APIRouter()


class ClaimCreate(BaseModel):
    claim_id: str
    patient_id: str
    provider_npi: str
    payer_id: str
    payer_name: str = ""
    primary_icd10: str
    cpt_code: str
    billed_amount: float
    service_date: date
    modifier_1: Optional[str] = None
    modifier_2: Optional[str] = None
    authorization_number: Optional[str] = None
    place_of_service: Optional[str] = "11"
    units: int = 1
    claim_type: str = "professional"


class ClaimUpdate(BaseModel):
    claim_status: Optional[str] = None
    denial_code: Optional[str] = None
    denial_category: Optional[str] = None
    denial_reason: Optional[str] = None
    ai_recommendation: Optional[str] = None


class ClaimResponse(BaseModel):
    id: int
    claim_id: str
    patient_id: str
    provider_npi: str
    payer_id: str
    payer_name: Optional[str]
    primary_icd10: str
    cpt_code: str
    billed_amount: float
    service_date: date
    claim_status: Optional[str]
    is_denied: Optional[bool]
    denial_code: Optional[str]
    denial_category: Optional[str]
    predicted_outcome: Optional[str]
    prediction_confidence: Optional[float]
    ptl_risk_score: Optional[float]
    ai_recommendation: Optional[str]

    class Config:
        from_attributes = True


class PaginatedResponse(BaseModel):
    items: List[ClaimResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


@router.get("/", response_model=PaginatedResponse)
async def list_claims(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=500),
    status: Optional[str] = None,
    payer_id: Optional[str] = None,
    provider_npi: Optional[str] = None,
    is_denied: Optional[bool] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    search: Optional[str] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    query = select(Claim)
    count_query = select(func.count(Claim.id))

    filters = []
    if status:
        filters.append(Claim.claim_status == status)
    if payer_id:
        filters.append(Claim.payer_id == payer_id)
    if provider_npi:
        filters.append(Claim.provider_npi == provider_npi)
    if is_denied is not None:
        filters.append(Claim.is_denied == is_denied)
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)
    if search:
        filters.append(or_(
            Claim.claim_id.contains(search),
            Claim.patient_id.contains(search),
            Claim.cpt_code.contains(search),
        ))

    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))

    # Count
    total_result = await db.execute(count_query)
    total = total_result.scalar()

    # Sort
    sort_col = getattr(Claim, sort_by, Claim.created_at)
    query = query.order_by(sort_col.desc() if sort_order == "desc" else sort_col.asc())

    # Paginate
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)

    result = await db.execute(query)
    claims = result.scalars().all()

    return PaginatedResponse(
        items=[ClaimResponse.model_validate(c) for c in claims],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    result = await db.execute(select(Claim).where(Claim.claim_id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    return ClaimResponse.model_validate(claim)


@router.post("/", response_model=ClaimResponse, status_code=201)
async def create_claim(
    req: ClaimCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    claim = Claim(**req.model_dump(), created_by=current_user.id)
    db.add(claim)
    await db.flush()
    await db.refresh(claim)
    return ClaimResponse.model_validate(claim)


@router.put("/{claim_id}", response_model=ClaimResponse)
async def update_claim(
    claim_id: str,
    req: ClaimUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    result = await db.execute(select(Claim).where(Claim.claim_id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    update_data = req.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(claim, field, value)
    claim.updated_by = current_user.id

    await db.flush()
    await db.refresh(claim)
    return ClaimResponse.model_validate(claim)


@router.post("/batch", response_model=dict)
async def create_claims_batch(
    claims: List[ClaimCreate],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    created = 0
    errors = []
    for i, req in enumerate(claims):
        try:
            claim = Claim(**req.model_dump(), created_by=current_user.id)
            db.add(claim)
            created += 1
        except Exception as e:
            errors.append({"index": i, "error": str(e)})

    await db.flush()
    return {"created": created, "errors": errors, "total": len(claims)}


@router.post("/{claim_id}/resubmit")
async def resubmit_claim(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    result = await db.execute(select(Claim).where(Claim.claim_id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")

    claim.claim_status = "resubmitted"
    claim.updated_by = current_user.id
    await db.flush()

    return {"message": f"Claim {claim_id} marked for resubmission", "status": "resubmitted"}
