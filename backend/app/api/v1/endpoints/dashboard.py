"""Dashboard analytics endpoints."""
import logging
from typing import Optional
from datetime import date, timedelta, datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, and_

from app.db.session import get_db
from app.db.models.claim import Claim
from app.db.models.user import User
from app.core.security import require_permission

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/kpi")
async def get_kpi_metrics(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Executive KPI Dashboard."""
    filters = []
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)

    base = select(
        func.count(Claim.id).label("total_claims"),
        func.sum(case((Claim.is_denied == True, 1), else_=0)).label("denied_count"),
        func.sum(case((Claim.is_denied == False, 1), else_=0)).label("accepted_count"),
        func.sum(Claim.billed_amount).label("total_billed"),
        func.sum(case((Claim.is_denied == True, Claim.billed_amount), else_=0)).label("denied_amount"),
        func.sum(Claim.paid_amount).label("total_paid"),
        func.avg(Claim.prediction_confidence).label("avg_confidence"),
        func.avg(Claim.ptl_risk_score).label("avg_risk_score"),
    )
    if filters:
        base = base.where(and_(*filters))

    result = await db.execute(base)
    row = result.one()

    total = row.total_claims or 0
    denied = row.denied_count or 0
    total_billed = float(row.total_billed or 0)
    denied_amount = float(row.denied_amount or 0)
    total_paid = float(row.total_paid or 0)

    return {
        "total_claims": total,
        "denied_claims": denied,
        "accepted_claims": row.accepted_count or 0,
        "denial_rate": round(denied / max(total, 1) * 100, 2),
        "total_billed": round(total_billed, 2),
        "total_denied_amount": round(denied_amount, 2),
        "total_paid": round(total_paid, 2),
        "collection_rate": round(total_paid / max(total_billed, 1) * 100, 2),
        "avg_confidence": round(float(row.avg_confidence or 0), 4),
        "avg_risk_score": round(float(row.avg_risk_score or 0), 2),
    }


@router.get("/denial-trends")
async def get_denial_trends(
    period: str = "monthly",
    months: int = 12,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Denial trends over time."""
    cutoff = date.today() - timedelta(days=months * 30)

    if period == "daily":
        date_trunc = func.cast(Claim.service_date, type_=date)
    elif period == "weekly":
        date_trunc = func.datepart("week", Claim.service_date)
    else:
        date_trunc = func.format(Claim.service_date, "yyyy-MM")

    query = (
        select(
            date_trunc.label("period"),
            func.count(Claim.id).label("total"),
            func.sum(case((Claim.is_denied == True, 1), else_=0)).label("denied"),
            func.sum(Claim.billed_amount).label("billed"),
            func.sum(case((Claim.is_denied == True, Claim.billed_amount), else_=0)).label("denied_amount"),
        )
        .where(Claim.service_date >= cutoff)
        .group_by(date_trunc)
        .order_by(date_trunc)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        {
            "period": str(r.period),
            "total_claims": r.total,
            "denied_claims": r.denied,
            "denial_rate": round(r.denied / max(r.total, 1) * 100, 2),
            "total_billed": float(r.billed or 0),
            "denied_amount": float(r.denied_amount or 0),
        }
        for r in rows
    ]


@router.get("/denial-categories")
async def get_denial_by_category(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Denial breakdown by category."""
    filters = [Claim.is_denied == True]
    if date_from:
        filters.append(Claim.service_date >= date_from)
    if date_to:
        filters.append(Claim.service_date <= date_to)

    query = (
        select(
            Claim.denial_category,
            func.count(Claim.id).label("count"),
            func.sum(Claim.billed_amount).label("amount"),
        )
        .where(and_(*filters))
        .group_by(Claim.denial_category)
        .order_by(func.count(Claim.id).desc())
    )

    result = await db.execute(query)
    return [
        {
            "category": r.denial_category or "unknown",
            "count": r.count,
            "amount": float(r.amount or 0),
        }
        for r in result.all()
    ]


@router.get("/ar-aging")
async def get_ar_aging(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Accounts Receivable aging buckets."""
    today = date.today()

    buckets = [
        ("0-30", 0, 30),
        ("31-60", 31, 60),
        ("61-90", 61, 90),
        ("91-120", 91, 120),
        ("120+", 121, 9999),
    ]

    result = []
    for label, low, high in buckets:
        date_high = today - timedelta(days=low)
        date_low = today - timedelta(days=high)

        filters = [
            Claim.claim_status.in_(["submitted", "pending", "denied"]),
            Claim.service_date <= date_high,
            Claim.service_date >= date_low,
        ]

        query = select(
            func.count(Claim.id).label("count"),
            func.sum(Claim.billed_amount).label("amount"),
        ).where(and_(*filters))

        row = (await db.execute(query)).one()
        result.append({
            "bucket": label,
            "count": row.count or 0,
            "amount": float(row.amount or 0),
        })

    return result


@router.get("/top-payers")
async def get_top_payers(
    limit: int = 10,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Top payers by denial rate."""
    query = (
        select(
            Claim.payer_id,
            Claim.payer_name,
            func.count(Claim.id).label("total"),
            func.sum(case((Claim.is_denied == True, 1), else_=0)).label("denied"),
            func.sum(Claim.billed_amount).label("billed"),
        )
        .group_by(Claim.payer_id, Claim.payer_name)
        .having(func.count(Claim.id) >= 10)
        .order_by(
            (func.sum(case((Claim.is_denied == True, 1), else_=0)).cast(float) /
             func.count(Claim.id).cast(float)).desc()
        )
        .limit(limit)
    )

    result = await db.execute(query)
    return [
        {
            "payer_id": r.payer_id,
            "payer_name": r.payer_name or r.payer_id,
            "total_claims": r.total,
            "denied_claims": r.denied,
            "denial_rate": round(r.denied / max(r.total, 1) * 100, 2),
            "total_billed": float(r.billed or 0),
        }
        for r in result.all()
    ]


@router.get("/ptl-queue")
async def get_ptl_queue(
    risk_level: Optional[str] = None,
    limit: int = 50,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """PTL operational queue — claims at risk."""
    filters = [Claim.ptl_risk_score > 0]
    if risk_level:
        score_ranges = {
            "critical": (75, 100),
            "high": (50, 75),
            "medium": (25, 50),
            "low": (0, 25),
        }
        if risk_level in score_ranges:
            low, high = score_ranges[risk_level]
            filters.append(Claim.ptl_risk_score >= low)
            filters.append(Claim.ptl_risk_score < high)

    query = (
        select(Claim)
        .where(and_(*filters))
        .order_by(Claim.ptl_risk_score.desc())
        .limit(limit)
    )

    result = await db.execute(query)
    claims = result.scalars().all()

    return [
        {
            "claim_id": c.claim_id,
            "patient_id": c.patient_id,
            "payer_name": c.payer_name,
            "billed_amount": float(c.billed_amount),
            "ptl_risk_score": c.ptl_risk_score,
            "predicted_outcome": c.predicted_outcome,
            "predicted_denial_category": c.predicted_denial_category,
            "ai_recommendation": c.ai_recommendation,
        }
        for c in claims
    ]
