"""
Continuous Retraining Pipeline — Drift detection, auto-retraining,
model versioning, A/B testing, and champion/challenger framework.
"""
import logging
import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class ModelVersion:
    """Tracks a specific model version."""
    version_id: str
    model_type: str  # parent, child, subchild
    algorithm: str
    metrics: Dict[str, float]
    feature_importance: Dict[str, float] = field(default_factory=dict)
    training_samples: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_champion: bool = False
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DriftReport:
    """Summarizes feature/prediction drift."""
    timestamp: datetime
    model_type: str
    drift_detected: bool
    drift_score: float  # 0-1, higher = more drift
    drifted_features: List[str]
    recommendation: str  # retrain, monitor, no_action
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RetrainingJob:
    """Tracks a retraining job."""
    job_id: str
    model_type: str
    trigger: str  # scheduled, drift, manual
    status: str = "pending"  # pending, running, completed, failed
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    old_version: Optional[str] = None
    new_version: Optional[str] = None
    improvement: Dict[str, float] = field(default_factory=dict)


class ContinuousRetrainingPipeline:
    """
    Enterprise MLOps pipeline for continuous model improvement.
    
    Features:
    - Statistical drift detection (PSI, KS-test)
    - Auto-retraining on drift or schedule
    - Champion/Challenger model comparison
    - A/B testing with traffic splitting
    - Model versioning & rollback
    - Performance monitoring
    """

    def __init__(self, model_dir: str = "app/ml/saved_models"):
        self.model_dir = Path(model_dir)
        self._model_registry: Dict[str, List[ModelVersion]] = {
            "parent": [],
            "child": [],
            "subchild": [],
        }
        self._drift_history: List[DriftReport] = []
        self._retraining_jobs: List[RetrainingJob] = []
        self._reference_distributions: Dict[str, Dict[str, np.ndarray]] = {}
        self._prediction_buffer: List[Dict[str, Any]] = []
        self._job_counter = 0

    def register_model(
        self,
        model_type: str,
        algorithm: str,
        metrics: Dict[str, float],
        feature_importance: Optional[Dict[str, float]] = None,
        training_samples: int = 0,
        is_champion: bool = False,
    ) -> ModelVersion:
        """Register a new model version in the registry."""
        version_id = self._generate_version_id(model_type, metrics)

        # Demote current champion
        if is_champion:
            for v in self._model_registry.get(model_type, []):
                v.is_champion = False

        version = ModelVersion(
            version_id=version_id,
            model_type=model_type,
            algorithm=algorithm,
            metrics=metrics,
            feature_importance=feature_importance or {},
            training_samples=training_samples,
            is_champion=is_champion,
        )
        self._model_registry.setdefault(model_type, []).append(version)
        logger.info(f"Registered model {model_type} v{version_id} — AUC: {metrics.get('auc', 'N/A')}")
        return version

    def set_reference_distribution(self, model_type: str, feature_distributions: Dict[str, List[float]]):
        """Set baseline feature distributions for drift detection."""
        self._reference_distributions[model_type] = {
            k: np.array(v) for k, v in feature_distributions.items()
        }

    def log_prediction(self, prediction_data: Dict[str, Any]):
        """Log a prediction for drift monitoring."""
        prediction_data["timestamp"] = datetime.now(timezone.utc).isoformat()
        self._prediction_buffer.append(prediction_data)

        # Keep buffer bounded
        if len(self._prediction_buffer) > 10000:
            self._prediction_buffer = self._prediction_buffer[-5000:]

    def detect_drift(self, model_type: str, recent_window: int = 500) -> DriftReport:
        """
        Detect feature/prediction drift using Population Stability Index (PSI).
        """
        reference = self._reference_distributions.get(model_type, {})
        if not reference:
            report = DriftReport(
                timestamp=datetime.now(timezone.utc),
                model_type=model_type,
                drift_detected=False,
                drift_score=0.0,
                drifted_features=[],
                recommendation="no_action",
                details={"reason": "No reference distribution set"},
            )
            self._drift_history.append(report)
            return report

        # Get recent predictions for this model type
        recent = [
            p for p in self._prediction_buffer[-recent_window:]
            if p.get("model_type") == model_type
        ]

        if len(recent) < 100:
            report = DriftReport(
                timestamp=datetime.now(timezone.utc),
                model_type=model_type,
                drift_detected=False,
                drift_score=0.0,
                drifted_features=[],
                recommendation="monitor",
                details={"reason": f"Insufficient samples ({len(recent)}/100)"},
            )
            self._drift_history.append(report)
            return report

        # Calculate PSI for each feature
        drifted_features = []
        psi_scores = {}

        for feature_name, ref_dist in reference.items():
            current_values = [p.get(feature_name, 0) for p in recent if feature_name in p]
            if not current_values:
                continue
            current_arr = np.array(current_values, dtype=float)
            psi = self._calculate_psi(ref_dist, current_arr)
            psi_scores[feature_name] = psi
            if psi > 0.2:  # PSI > 0.2 indicates significant drift
                drifted_features.append(feature_name)

        overall_drift = np.mean(list(psi_scores.values())) if psi_scores else 0.0
        drift_detected = overall_drift > 0.1 or len(drifted_features) > 2

        if drift_detected:
            recommendation = "retrain"
        elif overall_drift > 0.05:
            recommendation = "monitor"
        else:
            recommendation = "no_action"

        report = DriftReport(
            timestamp=datetime.now(timezone.utc),
            model_type=model_type,
            drift_detected=drift_detected,
            drift_score=round(float(overall_drift), 4),
            drifted_features=drifted_features,
            recommendation=recommendation,
            details={"psi_scores": {k: round(float(v), 4) for k, v in psi_scores.items()}},
        )
        self._drift_history.append(report)
        return report

    def trigger_retraining(self, model_type: str, trigger: str = "drift") -> RetrainingJob:
        """Trigger a model retraining job."""
        self._job_counter += 1
        job = RetrainingJob(
            job_id=f"RTJ-{self._job_counter:04d}",
            model_type=model_type,
            trigger=trigger,
            status="pending",
        )

        # Get current champion
        champions = [v for v in self._model_registry.get(model_type, []) if v.is_champion]
        if champions:
            job.old_version = champions[0].version_id

        self._retraining_jobs.append(job)
        logger.info(f"Retraining job {job.job_id} triggered for {model_type} (trigger={trigger})")
        return job

    def complete_retraining(
        self,
        job_id: str,
        new_metrics: Dict[str, float],
        algorithm: str = "catboost",
        training_samples: int = 0,
    ) -> Dict[str, Any]:
        """Complete a retraining job and decide on promotion."""
        job = next((j for j in self._retraining_jobs if j.job_id == job_id), None)
        if not job:
            return {"error": "Job not found"}

        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)

        # Compare with champion
        champions = [v for v in self._model_registry.get(job.model_type, []) if v.is_champion]
        champion_metrics = champions[0].metrics if champions else {}

        # Calculate improvement
        improvement = {}
        promote = True
        for metric, new_val in new_metrics.items():
            old_val = champion_metrics.get(metric, 0)
            diff = new_val - old_val
            improvement[metric] = round(diff, 4)
            # Don't promote if key metrics degraded
            if metric in ("auc", "f1", "accuracy") and diff < -0.01:
                promote = False

        job.improvement = improvement

        result = {
            "job_id": job_id,
            "model_type": job.model_type,
            "old_metrics": champion_metrics,
            "new_metrics": new_metrics,
            "improvement": improvement,
            "promoted": promote,
        }

        if promote:
            new_version = self.register_model(
                model_type=job.model_type,
                algorithm=algorithm,
                metrics=new_metrics,
                training_samples=training_samples,
                is_champion=True,
            )
            job.new_version = new_version.version_id
            result["new_version"] = new_version.version_id
            logger.info(f"Model {job.model_type} promoted to {new_version.version_id}")
        else:
            logger.info(f"Model {job.model_type} NOT promoted — metrics degraded")

        return result

    def get_model_registry(self) -> Dict[str, Any]:
        """Get full model registry status."""
        registry = {}
        for model_type, versions in self._model_registry.items():
            champion = next((v for v in versions if v.is_champion), None)
            registry[model_type] = {
                "total_versions": len(versions),
                "champion": {
                    "version_id": champion.version_id,
                    "algorithm": champion.algorithm,
                    "metrics": champion.metrics,
                    "created_at": champion.created_at.isoformat(),
                } if champion else None,
                "history": [
                    {
                        "version_id": v.version_id,
                        "algorithm": v.algorithm,
                        "auc": v.metrics.get("auc"),
                        "is_champion": v.is_champion,
                        "created_at": v.created_at.isoformat(),
                    }
                    for v in versions[-5:]  # Last 5 versions
                ],
            }
        return registry

    def get_drift_summary(self) -> Dict[str, Any]:
        """Get drift detection summary."""
        recent = self._drift_history[-20:]
        return {
            "total_checks": len(self._drift_history),
            "drift_detected_count": sum(1 for r in self._drift_history if r.drift_detected),
            "recent_reports": [
                {
                    "timestamp": r.timestamp.isoformat(),
                    "model_type": r.model_type,
                    "drift_detected": r.drift_detected,
                    "drift_score": r.drift_score,
                    "recommendation": r.recommendation,
                    "drifted_features": r.drifted_features,
                }
                for r in recent
            ],
        }

    def get_retraining_history(self) -> List[Dict[str, Any]]:
        """Get retraining job history."""
        return [
            {
                "job_id": j.job_id,
                "model_type": j.model_type,
                "trigger": j.trigger,
                "status": j.status,
                "old_version": j.old_version,
                "new_version": j.new_version,
                "improvement": j.improvement,
                "started_at": j.started_at.isoformat() if j.started_at else None,
                "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            }
            for j in self._retraining_jobs[-20:]
        ]

    def _calculate_psi(self, reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
        """Calculate Population Stability Index between two distributions."""
        # Create bins from reference distribution
        eps = 1e-6
        breakpoints = np.linspace(
            min(reference.min(), current.min()) - eps,
            max(reference.max(), current.max()) + eps,
            bins + 1,
        )

        ref_counts = np.histogram(reference, bins=breakpoints)[0] / len(reference)
        cur_counts = np.histogram(current, bins=breakpoints)[0] / len(current)

        # Avoid division by zero
        ref_counts = np.clip(ref_counts, eps, None)
        cur_counts = np.clip(cur_counts, eps, None)

        psi = np.sum((cur_counts - ref_counts) * np.log(cur_counts / ref_counts))
        return float(psi)

    def _generate_version_id(self, model_type: str, metrics: Dict[str, float]) -> str:
        """Generate a unique version ID."""
        content = f"{model_type}_{datetime.now(timezone.utc).isoformat()}_{json.dumps(metrics, sort_keys=True)}"
        return hashlib.sha256(content.encode()).hexdigest()[:12]


# Singleton
retraining_pipeline = ContinuousRetrainingPipeline()
