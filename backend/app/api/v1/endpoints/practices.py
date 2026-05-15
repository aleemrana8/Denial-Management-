"""Practice management endpoints — onboarding, configuration, reporting."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.db.session import get_db
from app.db.models.enterprise import Practice
from app.db.models.user import User
from app.core.security import require_permission

logger = logging.getLogger(__name__)
router = APIRouter()


class PracticeCreateRequest(BaseModel):
    name: str
    npi: str
    tax_id: str = ""
    address: str = ""
    email: str = ""
    contact_name: str = ""
    phone: str = ""
    specialty: str = ""
    edi_setup_complete: bool = False


class PracticeUpdateRequest(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    email: Optional[str] = None
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    specialty: Optional[str] = None
    onboarding_status: Optional[str] = None
    edi_setup_complete: Optional[bool] = None
    payer_enrollment_complete: Optional[bool] = None


@router.get("/")
async def list_practices(
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """List all practices."""
    query = select(Practice)
    if status:
        query = query.where(Practice.onboarding_status == status)

    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    query = query.order_by(Practice.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    practices = result.scalars().all()

    return {
        "items": [
            {
                "id": p.id,
                "name": p.name,
                "npi": p.npi,
                "tax_id": p.tax_id,
                "specialty": p.specialty,
                "onboarding_status": p.onboarding_status,
                "edi_setup": p.edi_setup_complete,
                "contact_email": p.email,
                "created_at": str(p.created_at),
            }
            for p in practices
        ],
        "total": total,
        "page": page,
    }


@router.post("/")
async def create_practice(
    req: PracticeCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("admin:manage")),
):
    """Onboard a new practice."""
    practice = Practice(
        name=req.name,
        npi=req.npi,
        tax_id=req.tax_id,
        address=req.address,
        email=req.email,
        contact_name=req.contact_name,
        phone=req.phone,
        specialty=req.specialty,
        edi_setup_complete=req.edi_setup_complete,
        onboarding_status="pending",
    )
    db.add(practice)
    await db.commit()
    await db.refresh(practice)
    return {"id": practice.id, "status": "created"}


@router.put("/{practice_id}")
async def update_practice(
    practice_id: int,
    req: PracticeUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("admin:manage")),
):
    """Update practice details."""
    result = await db.execute(select(Practice).where(Practice.id == practice_id))
    practice = result.scalar_one_or_none()
    if not practice:
        raise HTTPException(status_code=404, detail="Practice not found")

    for field, value in req.model_dump(exclude_none=True).items():
        setattr(practice, field, value)

    await db.commit()
    return {"id": practice_id, "status": "updated"}


@router.get("/{practice_id}")
async def get_practice(
    practice_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """Get practice details."""
    result = await db.execute(select(Practice).where(Practice.id == practice_id))
    practice = result.scalar_one_or_none()
    if not practice:
        raise HTTPException(status_code=404, detail="Practice not found")
    return {
        "id": practice.id,
        "name": practice.name,
        "npi": practice.npi,
        "tax_id": practice.tax_id,
        "address": practice.address,
        "contact_email": practice.email,
        "contact_phone": practice.phone,
        "specialty": practice.specialty,
        "onboarding_status": practice.onboarding_status,
        "edi_setup": practice.edi_setup_complete,
        "payer_enrollment": practice.payer_enrollment_complete,
        "created_at": str(practice.created_at),
    }
