"""Reporting & export endpoints."""
import logging
import io
import csv
from typing import Optional
from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, and_

from app.db.session import get_db
from app.db.models.claim import Claim
from app.db.models.enterprise import Denial
from app.db.models.user import User
from app.core.security import require_permission

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/executive-summary")
async def executive_summary(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Executive-level summary report."""
    filters = []
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)

    base_where = and_(*filters) if filters else True

    total = await db.scalar(select(func.count(Claim.id)).where(base_where))
    denied = await db.scalar(
        select(func.count(Claim.id)).where(and_(Claim.is_denied == True, base_where) if filters else Claim.is_denied == True)
    )
    total_billed = await db.scalar(select(func.sum(Claim.billed_amount)).where(base_where)) or 0
    total_paid = await db.scalar(select(func.sum(Claim.paid_amount)).where(base_where)) or 0
    denied_amount = await db.scalar(
        select(func.sum(Claim.billed_amount)).where(
            and_(Claim.is_denied == True, base_where) if filters else Claim.is_denied == True
        )
    ) or 0

    return {
        "period": {"from": str(date_from) if date_from else "all", "to": str(date_to) if date_to else "all"},
        "claims": {"total": total or 0, "denied": denied or 0, "denial_rate": round((denied or 0) / max(total or 1, 1) * 100, 2)},
        "financials": {
            "total_billed": float(total_billed),
            "total_paid": float(total_paid),
            "denied_amount": float(denied_amount),
            "collection_rate": round(float(total_paid) / max(float(total_billed), 1) * 100, 2),
            "net_loss": float(denied_amount) - float(total_paid),
        },
    }


@router.get("/denial-by-payer")
async def denial_by_payer(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Denial breakdown by payer."""
    filters = [Claim.is_denied == True]
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)

    query = (
        select(
            Claim.payer_id,
            Claim.payer_name,
            func.count(Claim.id).label("denied_count"),
            func.sum(Claim.billed_amount).label("denied_amount"),
        )
        .where(and_(*filters))
        .group_by(Claim.payer_id, Claim.payer_name)
        .order_by(func.count(Claim.id).desc())
        .limit(20)
    )
    result = await db.execute(query)
    return [
        {
            "payer_id": r.payer_id,
            "payer_name": r.payer_name or r.payer_id,
            "denied_count": r.denied_count,
            "denied_amount": float(r.denied_amount or 0),
        }
        for r in result.all()
    ]


@router.get("/denial-by-provider")
async def denial_by_provider(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Denial breakdown by provider."""
    query = (
        select(
            Claim.provider_npi,
            func.count(Claim.id).label("total"),
            func.sum(case((Claim.is_denied == True, 1), else_=0)).label("denied"),
            func.sum(Claim.billed_amount).label("billed"),
        )
        .group_by(Claim.provider_npi)
        .having(func.count(Claim.id) >= 5)
        .order_by(
            (func.sum(case((Claim.is_denied == True, 1), else_=0)).cast(float) /
             func.count(Claim.id).cast(float)).desc()
        )
        .limit(limit)
    )
    result = await db.execute(query)
    return [
        {
            "provider_npi": r.provider_npi,
            "total_claims": r.total,
            "denied_claims": r.denied,
            "denial_rate": round(r.denied / max(r.total, 1) * 100, 2),
            "total_billed": float(r.billed or 0),
        }
        for r in result.all()
    ]


@router.get("/export/claims")
async def export_claims_csv(
    status: Optional[str] = None,
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:claims")),
):
    """Export claims data as CSV."""
    filters = []
    if status:
        filters.append(Claim.claim_status == status)
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)

    query = select(Claim).where(and_(*filters) if filters else True).limit(10000)
    result = await db.execute(query)
    claims = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    headers = ["claim_id", "patient_id", "payer_name", "cpt_code", "primary_icd10",
               "billed_amount", "paid_amount", "claim_status", "is_denied",
               "denial_category", "service_date"]
    writer.writerow(headers)

    for c in claims:
        writer.writerow([
            c.claim_id, c.patient_id, c.payer_name, c.cpt_code, c.primary_icd10,
            c.billed_amount, c.paid_amount, c.claim_status, c.is_denied,
            c.predicted_denial_category, str(c.service_date) if c.service_date else "",
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=claims_export.csv"},
    )
