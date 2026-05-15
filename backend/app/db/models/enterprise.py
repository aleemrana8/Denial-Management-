"""
Expanded database models for enterprise denial management.
Includes: Provider, Payer, ClaimLine, Denial, DenialCode, PTLRecord,
Prediction, AISuggestion, RetrainingData, Practice, Notification.
"""
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, DateTime, Text, Date,
    Numeric, Index, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship
from app.db.session import Base


class Provider(Base):
    __tablename__ = "providers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    npi = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    taxonomy = Column(String(20), nullable=True)
    specialty = Column(String(100), nullable=True)
    organization = Column(String(255), nullable=True)
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(10), nullable=True)
    zip_code = Column(String(20), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)

    # Performance metrics (computed)
    total_claims = Column(Integer, default=0)
    denial_count = Column(Integer, default=0)
    denial_rate = Column(Float, default=0.0)
    avg_billed_amount = Column(Numeric(12, 2), default=0)
    ftpr = Column(Float, default=0.0)  # first time pass rate

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class Payer(Base):
    __tablename__ = "payers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    payer_id = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    payer_type = Column(String(50), nullable=True)  # commercial, medicare, medicaid, tricare
    address = Column(String(500), nullable=True)
    phone = Column(String(20), nullable=True)
    portal_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)

    # Performance metrics
    total_claims = Column(Integer, default=0)
    denial_count = Column(Integer, default=0)
    denial_rate = Column(Float, default=0.0)
    avg_processing_days = Column(Float, default=0.0)
    avg_payment_amount = Column(Numeric(12, 2), default=0)

    # Auth requirements (JSON list of CPT codes requiring auth)
    auth_required_cpts = Column(JSON, nullable=True)
    timely_filing_days = Column(Integer, default=365)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class ClaimLine(Base):
    __tablename__ = "claim_lines"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    line_number = Column(Integer, nullable=False)
    cpt_code = Column(String(10), nullable=False)
    modifier_1 = Column(String(5), nullable=True)
    modifier_2 = Column(String(5), nullable=True)
    modifier_3 = Column(String(5), nullable=True)
    modifier_4 = Column(String(5), nullable=True)
    revenue_code = Column(String(10), nullable=True)
    diagnosis_pointer = Column(String(20), nullable=True)
    billed_amount = Column(Numeric(12, 2), nullable=False)
    allowed_amount = Column(Numeric(12, 2), nullable=True)
    paid_amount = Column(Numeric(12, 2), nullable=True)
    units = Column(Integer, default=1)
    place_of_service = Column(String(5), nullable=True)
    service_date_from = Column(Date, nullable=True)
    service_date_to = Column(Date, nullable=True)
    ndc_code = Column(String(20), nullable=True)
    description = Column(String(500), nullable=True)
    is_denied = Column(Boolean, default=False)
    denial_code = Column(String(20), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class DenialCode(Base):
    __tablename__ = "denial_codes"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    category = Column(String(50), nullable=False, index=True)
    description = Column(String(500), nullable=False)
    payer_specific = Column(Boolean, default=False)
    payer_id = Column(String(50), nullable=True)
    common_fix = Column(Text, nullable=True)
    severity = Column(String(20), default="medium")  # low, medium, high, critical
    is_active = Column(Boolean, default=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Denial(Base):
    __tablename__ = "denials"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    denial_code = Column(String(20), nullable=False, index=True)
    denial_category = Column(String(50), nullable=False, index=True)
    denial_reason = Column(Text, nullable=True)
    remark_codes = Column(String(255), nullable=True)
    payer_id = Column(String(50), nullable=True)
    billed_amount = Column(Numeric(12, 2), nullable=True)

    # Resolution
    resolution_status = Column(String(30), default="open")  # open, appealed, corrected, resubmitted, resolved, written_off
    resolution_date = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    appeal_number = Column(String(50), nullable=True)
    corrected_claim_id = Column(String(50), nullable=True)

    # Tracking
    assigned_to = Column(Integer, nullable=True)
    priority = Column(String(20), default="medium")
    follow_up_date = Column(Date, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_denials_status_category", "resolution_status", "denial_category"),
    )


class PTLRecord(Base):
    __tablename__ = "ptl_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    ptl_type = Column(String(50), nullable=False)  # soft_denial, pending_auth, documentation, payer_response, operational_stuck
    risk_score = Column(Float, nullable=False)
    risk_level = Column(String(20), nullable=False)  # low, medium, high, critical
    risk_factors = Column(JSON, nullable=True)
    recommended_action = Column(Text, nullable=True)
    queue_priority = Column(Integer, default=5)

    # Status tracking
    status = Column(String(30), default="open")  # open, in_progress, resolved, escalated
    assigned_to = Column(Integer, nullable=True)
    follow_up_date = Column(Date, nullable=True)
    resolution_notes = Column(Text, nullable=True)
    resolved_at = Column(DateTime, nullable=True)

    # Context
    payer_id = Column(String(50), nullable=True)
    billed_amount = Column(Numeric(12, 2), nullable=True)
    days_pending = Column(Integer, default=0)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_ptl_status_risk", "status", "risk_level"),
        Index("ix_ptl_type_priority", "ptl_type", "queue_priority"),
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    model_version = Column(String(50), nullable=True)

    # Parent model
    parent_prediction = Column(String(20), nullable=False)  # accepted, denied
    parent_confidence = Column(Float, nullable=True)

    # Child model
    child_prediction = Column(String(50), nullable=True)  # denial category
    child_confidence = Column(Float, nullable=True)

    # Sub-child model
    subchild_prediction = Column(String(20), nullable=True)  # denial code
    subchild_confidence = Column(Float, nullable=True)

    # PTL
    ptl_risk_score = Column(Float, nullable=True)
    ptl_risk_level = Column(String(20), nullable=True)

    # Explainability
    shap_values = Column(JSON, nullable=True)
    feature_importance = Column(JSON, nullable=True)
    top_risk_factors = Column(JSON, nullable=True)

    # Performance
    inference_latency_ms = Column(Integer, nullable=True)
    model_ensemble = Column(String(100), nullable=True)  # which models were used

    # Feedback
    actual_outcome = Column(String(20), nullable=True)
    is_correct = Column(Boolean, nullable=True)
    feedback_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_pred_claim_date", "claim_id", "created_at"),
    )


class AISuggestion(Base):
    __tablename__ = "ai_suggestions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    prediction_id = Column(Integer, nullable=True)

    # Suggestion content
    suggestion_type = Column(String(50), nullable=False)  # correction, appeal, resubmission, documentation, payer_communication
    denial_code = Column(String(20), nullable=True)
    denial_category = Column(String(50), nullable=True)
    explanation = Column(Text, nullable=False)
    corrective_steps = Column(JSON, nullable=True)  # list of steps
    corrected_fields = Column(JSON, nullable=True)  # field → corrected value
    resubmission_notes = Column(Text, nullable=True)
    payer_communication = Column(Text, nullable=True)
    priority = Column(String(20), default="medium")
    confidence = Column(Float, nullable=True)

    # Status
    status = Column(String(30), default="pending")  # pending, accepted, rejected, applied
    applied_by = Column(Integer, nullable=True)
    applied_at = Column(DateTime, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # LLM metadata
    llm_model = Column(String(50), default="gpt-4")
    prompt_tokens = Column(Integer, nullable=True)
    completion_tokens = Column(Integer, nullable=True)
    latency_ms = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class RetrainingData(Base):
    __tablename__ = "retraining_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    feature_vector = Column(JSON, nullable=False)
    actual_outcome = Column(String(20), nullable=False)
    actual_denial_category = Column(String(50), nullable=True)
    actual_denial_code = Column(String(20), nullable=True)
    predicted_outcome = Column(String(20), nullable=True)
    predicted_denial_category = Column(String(50), nullable=True)
    predicted_denial_code = Column(String(20), nullable=True)
    was_correct = Column(Boolean, nullable=True)
    data_source = Column(String(50), default="production")  # production, manual, feedback
    included_in_training = Column(Boolean, default=False)
    training_batch_id = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Practice(Base):
    __tablename__ = "practices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    npi = Column(String(20), nullable=True, index=True)
    tax_id = Column(String(20), nullable=True)
    specialty = Column(String(100), nullable=True)
    address = Column(String(500), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(10), nullable=True)
    zip_code = Column(String(20), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(255), nullable=True)
    contact_name = Column(String(255), nullable=True)

    # Onboarding
    onboarding_status = Column(String(30), default="pending")  # pending, in_progress, active, inactive
    onboarded_at = Column(DateTime, nullable=True)
    edi_setup_complete = Column(Boolean, default=False)
    payer_enrollment_complete = Column(Boolean, default=False)

    # Settings
    default_payers = Column(JSON, nullable=True)
    notification_preferences = Column(JSON, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True, index=True)
    type = Column(String(50), nullable=False)  # denial_alert, ptl_alert, model_drift, system_alert, batch_complete
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(20), default="info")  # info, warning, error, critical
    extra_data = Column("metadata", JSON, nullable=True)
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        Index("ix_notif_user_read", "user_id", "is_read"),
    )
