"""Multi-tenant middleware and dependencies for SaaS isolation."""
import logging
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.db.models.tenant import Tenant
from app.db.models.user import User
from app.core.security import get_current_user

logger = logging.getLogger(__name__)


async def get_current_tenant(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Tenant:
    """Resolve tenant from user's organization or X-Tenant-ID header."""
    # Priority 1: Explicit header (for admin cross-tenant access)
    tenant_header = request.headers.get("X-Tenant-ID")

    if tenant_header and current_user.role == "admin":
        result = await db.execute(
            select(Tenant).where(Tenant.slug == tenant_header, Tenant.is_active == True)
        )
        tenant = result.scalar_one_or_none()
        if tenant:
            return tenant

    # Priority 2: User's organization field maps to tenant slug
    if current_user.organization:
        result = await db.execute(
            select(Tenant).where(
                Tenant.slug == current_user.organization,
                Tenant.is_active == True,
            )
        )
        tenant = result.scalar_one_or_none()
        if tenant:
            return tenant

    # Priority 3: Domain-based resolution from request host
    host = request.headers.get("host", "")
    if host:
        result = await db.execute(
            select(Tenant).where(Tenant.domain == host, Tenant.is_active == True)
        )
        tenant = result.scalar_one_or_none()
        if tenant:
            return tenant

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Could not resolve tenant. Set organization on user or provide X-Tenant-ID header.",
    )


def require_plan(*plans: str):
    """Dependency that checks tenant subscription plan."""
    async def plan_checker(tenant: Tenant = Depends(get_current_tenant)):
        if tenant.plan not in plans:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Feature requires plan: {', '.join(plans)}. Current: {tenant.plan}",
            )
        return tenant
    return plan_checker


async def check_usage_limit(
    tenant: Tenant = Depends(get_current_tenant),
):
    """Check if tenant has exceeded monthly claim limit."""
    if tenant.claims_this_month >= tenant.max_claims_per_month:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly claim limit ({tenant.max_claims_per_month}) exceeded. Upgrade plan.",
        )
    return tenant
