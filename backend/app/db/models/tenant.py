"""Multi-tenant SaaS models for organization-level isolation."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, JSON, Text, Float
)
from app.db.session import Base


class Tenant(Base):
    """Represents an organization/practice in the multi-tenant system."""
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    domain = Column(String(255), nullable=True)

    # Subscription
    plan = Column(String(50), default="starter")  # starter, professional, enterprise
    max_users = Column(Integer, default=5)
    max_claims_per_month = Column(Integer, default=1000)
    features = Column(JSON, default=dict)

    # Contact
    admin_email = Column(String(255), nullable=False)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)

    # HIPAA
    baa_signed = Column(Boolean, default=False)
    baa_signed_date = Column(DateTime, nullable=True)
    hipaa_contact = Column(String(255), nullable=True)

    # Config
    settings = Column(JSON, default=dict)  # payer configs, thresholds, etc.
    npi_numbers = Column(JSON, default=list)  # list of NPI numbers for this org
    payer_ids = Column(JSON, default=list)  # enrolled payer IDs

    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Usage tracking
    claims_this_month = Column(Integer, default=0)
    last_claim_at = Column(DateTime, nullable=True)

    def __repr__(self):
        return f"<Tenant {self.slug} plan={self.plan}>"


class TenantUsage(Base):
    """Monthly usage tracking per tenant for billing."""
    __tablename__ = "tenant_usage"

    id = Column(Integer, primary_key=True, autoincrement=True)
    tenant_id = Column(Integer, nullable=False, index=True)
    month = Column(String(7), nullable=False)  # YYYY-MM
    claims_submitted = Column(Integer, default=0)
    predictions_made = Column(Integer, default=0)
    gpt_calls = Column(Integer, default=0)
    api_calls = Column(Integer, default=0)
    storage_mb = Column(Float, default=0.0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    def __repr__(self):
        return f"<TenantUsage tenant={self.tenant_id} month={self.month}>"
