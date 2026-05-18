"""Tenant management endpoints for multi-tenant SaaS."""
import logging
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.db.models.tenant import Tenant, TenantUsage
from app.db.models.user import User
from app.core.security import get_current_user, require_role

logger = logging.getLogger(__name__)
router = APIRouter()


class TenantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    slug: str = Field(min_length=2, max_length=100, pattern=r"^[a-z0-9\-]+$")
    admin_email: str
    plan: str = "starter"
    domain: Optional[str] = None


class TenantUpdate(BaseModel):
    name: Optional[str] = None
    plan: Optional[str] = None
    max_users: Optional[int] = None
    max_claims_per_month: Optional[int] = None
    features: Optional[dict] = None
    settings: Optional[dict] = None
    is_active: Optional[bool] = None


class TenantResponse(BaseModel):
    id: int
    name: str
    slug: str
    plan: str
    max_users: int
    max_claims_per_month: int
    claims_this_month: int
    is_active: bool
    baa_signed: bool
    created_at: Optional[str] = None


@router.post("/", response_model=TenantResponse, status_code=201)
async def create_tenant(
    req: TenantCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """Create a new tenant (admin only)."""
    existing = await db.execute(select(Tenant).where(Tenant.slug == req.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Tenant slug already exists")

    tenant = Tenant(
        name=req.name,
        slug=req.slug,
        admin_email=req.admin_email,
        plan=req.plan,
        domain=req.domain,
        max_users={"starter": 5, "professional": 25, "enterprise": 999}.get(req.plan, 5),
        max_claims_per_month={"starter": 1000, "professional": 10000, "enterprise": 999999}.get(req.plan, 1000),
    )
    db.add(tenant)
    await db.flush()

    return TenantResponse(
        id=tenant.id, name=tenant.name, slug=tenant.slug, plan=tenant.plan,
        max_users=tenant.max_users, max_claims_per_month=tenant.max_claims_per_month,
        claims_this_month=0, is_active=True, baa_signed=False,
        created_at=tenant.created_at.isoformat() if tenant.created_at else None,
    )


@router.get("/", response_model=List[TenantResponse])
async def list_tenants(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """List all tenants (admin only)."""
    result = await db.execute(select(Tenant).order_by(Tenant.created_at.desc()))
    tenants = result.scalars().all()
    return [
        TenantResponse(
            id=t.id, name=t.name, slug=t.slug, plan=t.plan,
            max_users=t.max_users, max_claims_per_month=t.max_claims_per_month,
            claims_this_month=t.claims_this_month or 0, is_active=t.is_active,
            baa_signed=t.baa_signed,
            created_at=t.created_at.isoformat() if t.created_at else None,
        )
        for t in tenants
    ]


@router.get("/{tenant_slug}", response_model=TenantResponse)
async def get_tenant(
    tenant_slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get tenant details."""
    result = await db.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Non-admins can only see their own tenant
    if current_user.role != "admin" and current_user.organization != tenant_slug:
        raise HTTPException(status_code=403, detail="Access denied")

    return TenantResponse(
        id=tenant.id, name=tenant.name, slug=tenant.slug, plan=tenant.plan,
        max_users=tenant.max_users, max_claims_per_month=tenant.max_claims_per_month,
        claims_this_month=tenant.claims_this_month or 0, is_active=tenant.is_active,
        baa_signed=tenant.baa_signed,
        created_at=tenant.created_at.isoformat() if tenant.created_at else None,
    )


@router.patch("/{tenant_slug}", response_model=TenantResponse)
async def update_tenant(
    tenant_slug: str,
    req: TenantUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    """Update tenant (admin only)."""
    result = await db.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    for field, value in req.model_dump(exclude_unset=True).items():
        setattr(tenant, field, value)

    await db.flush()
    return TenantResponse(
        id=tenant.id, name=tenant.name, slug=tenant.slug, plan=tenant.plan,
        max_users=tenant.max_users, max_claims_per_month=tenant.max_claims_per_month,
        claims_this_month=tenant.claims_this_month or 0, is_active=tenant.is_active,
        baa_signed=tenant.baa_signed,
        created_at=tenant.created_at.isoformat() if tenant.created_at else None,
    )


@router.get("/{tenant_slug}/usage")
async def get_tenant_usage(
    tenant_slug: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get tenant usage statistics."""
    result = await db.execute(select(Tenant).where(Tenant.slug == tenant_slug))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    if current_user.role != "admin" and current_user.organization != tenant_slug:
        raise HTTPException(status_code=403, detail="Access denied")

    usage_result = await db.execute(
        select(TenantUsage)
        .where(TenantUsage.tenant_id == tenant.id)
        .order_by(TenantUsage.month.desc())
        .limit(12)
    )
    usage_records = usage_result.scalars().all()

    return {
        "tenant": tenant_slug,
        "plan": tenant.plan,
        "current_month_claims": tenant.claims_this_month,
        "monthly_limit": tenant.max_claims_per_month,
        "utilization_pct": round((tenant.claims_this_month / max(tenant.max_claims_per_month, 1)) * 100, 1),
        "history": [
            {
                "month": u.month,
                "claims": u.claims_submitted,
                "predictions": u.predictions_made,
                "gpt_calls": u.gpt_calls,
                "api_calls": u.api_calls,
            }
            for u in usage_records
        ],
    }
