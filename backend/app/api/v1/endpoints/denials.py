"""Denial management endpoints — CRUD, appeals, assignment, resolution."""
import logging
from typing import Optional, List
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, and_

from app.db.session import get_db
from app.db.models.enterprise import Denial, DenialCode
from app.db.models.user import User
from app.core.security import require_permission

logger = logging.getLogger(__name__)
router = APIRouter()


class DenialCreateRequest(BaseModel):
    claim_id: str
    denial_code: str
    denial_category: str
    denial_reason: str = ""
    billed_amount: float = 0.0
    payer_id: str = ""


class DenialUpdateRequest(BaseModel):
    resolution_status: Optional[str] = None
    assigned_to: Optional[int] = None
    resolution_notes: Optional[str] = None
    priority: Optional[str] = None


@router.get("/")
async def list_denials(
    status: Optional[str] = None,
    category: Optional[str] = None,
    payer_id: Optional[str] = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """List denials with filtering and pagination."""
    filters = []
    if status:
        filters.append(Denial.resolution_status == status)
    if category:
        filters.append(Denial.denial_category == category)
    if payer_id:
        filters.append(Denial.payer_id == payer_id)

    query = select(Denial).where(and_(*filters) if filters else True)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))

    query = query.order_by(Denial.created_at.desc()).offset((page - 1) * per_page).limit(per_page)
    result = await db.execute(query)
    denials = result.scalars().all()

    return {
        "items": [
            {
                "id": d.id,
                "claim_id": d.claim_id,
                "denial_code": d.denial_code,
                "denial_category": d.denial_category,
                "denial_reason": d.denial_reason,
                "billed_amount": float(d.billed_amount or 0),
                "status": d.resolution_status,
                "assigned_to": d.assigned_to,
                "priority": d.priority,
                "resolution_date": str(d.resolution_date) if d.resolution_date else None,
                "created_at": str(d.created_at),
            }
            for d in denials
        ],
        "total": total,
        "page": page,
        "per_page": per_page,
    }


@router.post("/")
async def create_denial(
    req: DenialCreateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    """Create a denial record."""
    denial = Denial(
        claim_id=req.claim_id,
        denial_code=req.denial_code,
        denial_category=req.denial_category,
        denial_reason=req.denial_reason,
        billed_amount=req.billed_amount,
        payer_id=req.payer_id,
        resolution_status="open",
    )
    db.add(denial)
    await db.commit()
    await db.refresh(denial)
    return {"id": denial.id, "status": "created"}


@router.put("/{denial_id}")
async def update_denial(
    denial_id: int,
    req: DenialUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("write:claims")),
):
    """Update denial status, assignment, or resolution."""
    result = await db.execute(select(Denial).where(Denial.id == denial_id))
    denial = result.scalar_one_or_none()
    if not denial:
        raise HTTPException(status_code=404, detail="Denial not found")

    if req.resolution_status:
        denial.resolution_status = req.resolution_status
        if req.resolution_status == "resolved":
            denial.resolution_date = datetime.utcnow()
    if req.assigned_to is not None:
        denial.assigned_to = req.assigned_to
    if req.resolution_notes:
        denial.resolution_notes = req.resolution_notes
    if req.priority:
        denial.priority = req.priority

    await db.commit()
    return {"id": denial_id, "status": denial.resolution_status}


@router.get("/codes")
async def list_denial_codes(
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """List known denial codes."""
    query = select(DenialCode)
    if category:
        query = query.where(DenialCode.category == category)
    result = await db.execute(query.order_by(DenialCode.code))
    codes = result.scalars().all()
    return [
        {
            "code": c.code,
            "category": c.category,
            "description": c.description,
            "common_fix": c.common_fix,
            "severity": c.severity,
        }
        for c in codes
    ]


@router.get("/summary")
async def denial_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Denial management summary metrics."""
    query = select(
        func.count(Denial.id).label("total"),
        func.sum(case((Denial.resolution_status == "open", 1), else_=0)).label("open"),
        func.sum(case((Denial.resolution_status == "in_appeal", 1), else_=0)).label("in_appeal"),
        func.sum(case((Denial.resolution_status == "resolved", 1), else_=0)).label("resolved"),
        func.sum(Denial.billed_amount).label("total_billed"),
    )
    result = await db.execute(query)
    row = result.one()

    return {
        "total_denials": row.total or 0,
        "open": row.open or 0,
        "in_appeal": row.in_appeal or 0,
        "resolved": row.resolved or 0,
        "total_denied_amount": float(row.total_billed or 0),
    }
