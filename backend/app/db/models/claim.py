"""Healthcare Claim database model — full EDI 837 field mapping."""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, Date, Numeric, Index
)
from app.db.session import Base


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), unique=True, nullable=False, index=True)
    patient_id = Column(String(50), nullable=False, index=True)
    patient_name = Column(String(255), nullable=True)
    patient_dob = Column(Date, nullable=True)
    patient_gender = Column(String(10), nullable=True)

    # Provider
    provider_npi = Column(String(20), nullable=False, index=True)
    provider_name = Column(String(255), nullable=True)
    provider_taxonomy = Column(String(20), nullable=True)
    billing_provider_npi = Column(String(20), nullable=True)
    rendering_provider_npi = Column(String(20), nullable=True)
    facility_code = Column(String(10), nullable=True)

    # Payer
    payer_id = Column(String(50), nullable=False, index=True)
    payer_name = Column(String(255), nullable=True)
    plan_type = Column(String(50), nullable=True)
    subscriber_id = Column(String(50), nullable=True)
    group_number = Column(String(50), nullable=True)

    # Clinical
    primary_icd10 = Column(String(10), nullable=False, index=True)
    secondary_icd10 = Column(String(255), nullable=True)  # comma-separated
    cpt_code = Column(String(10), nullable=False, index=True)
    cpt_description = Column(String(500), nullable=True)
    modifier_1 = Column(String(5), nullable=True)
    modifier_2 = Column(String(5), nullable=True)
    modifier_3 = Column(String(5), nullable=True)
    modifier_4 = Column(String(5), nullable=True)
    revenue_code = Column(String(10), nullable=True)
    drg_code = Column(String(10), nullable=True)
    place_of_service = Column(String(5), nullable=True)
    type_of_service = Column(String(5), nullable=True)

    # Authorization
    authorization_number = Column(String(50), nullable=True)
    referral_number = Column(String(50), nullable=True)
    prior_auth_required = Column(Boolean, default=False)

    # Financial
    billed_amount = Column(Numeric(12, 2), nullable=False)
    allowed_amount = Column(Numeric(12, 2), nullable=True)
    paid_amount = Column(Numeric(12, 2), nullable=True)
    copay = Column(Numeric(12, 2), nullable=True)
    deductible = Column(Numeric(12, 2), nullable=True)
    coinsurance = Column(Numeric(12, 2), nullable=True)
    units = Column(Integer, default=1)

    # Dates
    service_date = Column(Date, nullable=False)
    admission_date = Column(Date, nullable=True)
    discharge_date = Column(Date, nullable=True)
    submission_date = Column(DateTime, nullable=True)
    adjudication_date = Column(DateTime, nullable=True)

    # Claim Metadata
    claim_type = Column(String(20), nullable=True)  # professional, institutional
    claim_frequency = Column(String(5), nullable=True)
    filing_indicator = Column(String(10), nullable=True)
    claim_status = Column(String(30), default="submitted", index=True)  # submitted, accepted, denied, pending, resubmitted

    # Denial Info
    is_denied = Column(Boolean, default=False, index=True)
    denial_code = Column(String(20), nullable=True, index=True)
    denial_category = Column(String(50), nullable=True)
    denial_reason = Column(Text, nullable=True)
    remark_codes = Column(String(255), nullable=True)

    # ML Predictions
    predicted_outcome = Column(String(20), nullable=True)  # accepted, denied
    prediction_confidence = Column(Float, nullable=True)
    predicted_denial_category = Column(String(50), nullable=True)
    predicted_denial_code = Column(String(20), nullable=True)
    ptl_risk_score = Column(Float, nullable=True)
    ai_recommendation = Column(Text, nullable=True)

    # Feature Engineering
    provider_denial_rate = Column(Float, nullable=True)
    payer_denial_rate = Column(Float, nullable=True)
    cpt_denial_rate = Column(Float, nullable=True)
    icd_denial_rate = Column(Float, nullable=True)
    historical_claim_count = Column(Integer, nullable=True)
    days_since_last_claim = Column(Integer, nullable=True)

    # Audit
    raw_edi = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)

    __table_args__ = (
        Index("ix_claims_service_payer", "service_date", "payer_id"),
        Index("ix_claims_status_date", "claim_status", "submission_date"),
        Index("ix_claims_denial", "is_denied", "denial_code"),
    )

    def __repr__(self):
        return f"<Claim {self.claim_id} status={self.claim_status}>"
