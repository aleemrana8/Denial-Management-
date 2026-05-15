"""Audit log model for HIPAA compliance tracking."""
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, JSON
from app.db.session import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True)
    user_email = Column(String(255), nullable=True)
    action = Column(String(100), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False)
    resource_id = Column(String(100), nullable=True)
    details = Column(JSON, nullable=True)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(500), nullable=True)
    status = Column(String(20), default="success")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)


class PredictionLog(Base):
    __tablename__ = "prediction_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    claim_id = Column(String(50), nullable=False, index=True)
    model_name = Column(String(100), nullable=False)
    model_version = Column(String(50), nullable=True)
    input_features = Column(JSON, nullable=True)
    prediction = Column(String(100), nullable=False)
    confidence = Column(String(20), nullable=True)
    latency_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ModelMetrics(Base):
    __tablename__ = "model_metrics"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(100), nullable=False, index=True)
    model_version = Column(String(50), nullable=False)
    accuracy = Column(String(20), nullable=True)
    precision_score = Column(String(20), nullable=True)
    recall = Column(String(20), nullable=True)
    f1_score = Column(String(20), nullable=True)
    auc_roc = Column(String(20), nullable=True)
    training_samples = Column(Integer, nullable=True)
    feature_importance = Column(JSON, nullable=True)
    trained_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_active = Column(String(5), default="true")
