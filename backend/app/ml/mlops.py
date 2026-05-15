"""
MLOps Pipeline — Model Retraining, Drift Detection, Experiment Tracking.
Scheduled via APScheduler for automated retraining.
"""
import logging
import os
import json
import hashlib
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from scipy import stats

from app.core.config import settings

logger = logging.getLogger(__name__)


class DriftDetector:
    """Detects data and model drift using statistical tests."""

    def __init__(self, reference_path: str = None):
        self.reference_path = reference_path or os.path.join(settings.MODEL_DIR, "reference_stats.json")
        self.reference_stats: Optional[Dict] = None
        self._load_reference()

    def _load_reference(self):
        if os.path.exists(self.reference_path):
            with open(self.reference_path, "r") as f:
                self.reference_stats = json.load(f)

    def save_reference(self, X: np.ndarray, feature_names: List[str]):
        """Save reference distribution stats from training data."""
        stats_dict = {}
        for i, name in enumerate(feature_names):
            col = X[:, i]
            stats_dict[name] = {
                "mean": float(np.mean(col)),
                "std": float(np.std(col)),
                "min": float(np.min(col)),
                "max": float(np.max(col)),
                "median": float(np.median(col)),
                "q25": float(np.percentile(col, 25)),
                "q75": float(np.percentile(col, 75)),
            }
        stats_dict["_meta"] = {
            "n_samples": len(X),
            "n_features": len(feature_names),
            "created_at": datetime.utcnow().isoformat(),
        }
        with open(self.reference_path, "w") as f:
            json.dump(stats_dict, f, indent=2)
        self.reference_stats = stats_dict
        logger.info(f"Saved reference stats for {len(feature_names)} features")

    def detect_drift(self, X_new: np.ndarray, feature_names: List[str], threshold: float = 0.05) -> Dict[str, Any]:
        """Detect feature drift using KS test against reference distribution."""
        if not self.reference_stats:
            return {"drift_detected": False, "reason": "No reference stats available"}

        drifted_features = []
        drift_scores = {}
        for i, name in enumerate(feature_names):
            if name not in self.reference_stats or name == "_meta":
                continue

            ref = self.reference_stats[name]
            new_col = X_new[:, i]

            # Reconstruct approximate reference distribution from stats
            ref_mean, ref_std = ref["mean"], ref["std"]
            if ref_std == 0:
                continue

            # KS test against normal with reference params
            _, p_value = stats.kstest(new_col, "norm", args=(ref_mean, ref_std))
            drift_scores[name] = round(float(p_value), 6)

            if p_value < threshold:
                drifted_features.append({
                    "feature": name,
                    "p_value": round(float(p_value), 6),
                    "ref_mean": ref_mean,
                    "new_mean": float(np.mean(new_col)),
                    "shift": abs(float(np.mean(new_col)) - ref_mean) / max(ref_std, 1e-9),
                })

        drift_detected = len(drifted_features) > len(feature_names) * 0.2  # >20% features drifted
        return {
            "drift_detected": drift_detected,
            "drifted_features": drifted_features,
            "total_features": len(feature_names),
            "drifted_count": len(drifted_features),
            "drift_ratio": round(len(drifted_features) / max(len(feature_names), 1), 3),
            "checked_at": datetime.utcnow().isoformat(),
        }

    def detect_prediction_drift(self, recent_predictions: List[float], historical_avg: float, threshold: float = 0.1) -> Dict:
        """Detect if prediction distribution has shifted significantly."""
        if not recent_predictions:
            return {"drift_detected": False}
        recent_avg = np.mean(recent_predictions)
        shift = abs(recent_avg - historical_avg)
        return {
            "drift_detected": shift > threshold,
            "recent_avg": round(float(recent_avg), 4),
            "historical_avg": round(float(historical_avg), 4),
            "absolute_shift": round(float(shift), 4),
        }


class ExperimentTracker:
    """Track model training experiments with metrics and artifacts."""

    def __init__(self, tracker_dir: str = None):
        self.tracker_dir = tracker_dir or os.path.join(settings.MODEL_DIR, "experiments")
        os.makedirs(self.tracker_dir, exist_ok=True)

    def log_experiment(
        self,
        experiment_name: str,
        params: Dict[str, Any],
        metrics: Dict[str, float],
        model_type: str,
        notes: str = "",
    ) -> str:
        """Log a training experiment."""
        experiment_id = hashlib.md5(
            f"{experiment_name}_{datetime.utcnow().isoformat()}".encode()
        ).hexdigest()[:12]

        record = {
            "experiment_id": experiment_id,
            "name": experiment_name,
            "model_type": model_type,
            "params": params,
            "metrics": metrics,
            "notes": notes,
            "timestamp": datetime.utcnow().isoformat(),
        }
        path = os.path.join(self.tracker_dir, f"{experiment_id}.json")
        with open(path, "w") as f:
            json.dump(record, f, indent=2, default=str)

        logger.info(f"Logged experiment {experiment_id}: {experiment_name}")
        return experiment_id

    def get_best_experiment(self, model_type: str, metric: str = "f1") -> Optional[Dict]:
        """Get the best experiment for a model type by metric."""
        best = None
        best_score = -1
        for fname in os.listdir(self.tracker_dir):
            if not fname.endswith(".json"):
                continue
            with open(os.path.join(self.tracker_dir, fname), "r") as f:
                record = json.load(f)
            if record.get("model_type") != model_type:
                continue
            score = record.get("metrics", {}).get(metric, 0)
            if score > best_score:
                best_score = score
                best = record
        return best

    def list_experiments(self, model_type: str = None, limit: int = 20) -> List[Dict]:
        """List recent experiments."""
        experiments = []
        for fname in sorted(os.listdir(self.tracker_dir), reverse=True):
            if not fname.endswith(".json"):
                continue
            with open(os.path.join(self.tracker_dir, fname), "r") as f:
                record = json.load(f)
            if model_type and record.get("model_type") != model_type:
                continue
            experiments.append(record)
            if len(experiments) >= limit:
                break
        return experiments


class ModelVersionManager:
    """Manage model versions and deployments."""

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or settings.MODEL_DIR
        self.versions_file = os.path.join(self.model_dir, "versions.json")
        self.versions = self._load_versions()

    def _load_versions(self) -> Dict:
        if os.path.exists(self.versions_file):
            with open(self.versions_file, "r") as f:
                return json.load(f)
        return {"models": {}, "active": {}}

    def _save_versions(self):
        with open(self.versions_file, "w") as f:
            json.dump(self.versions, f, indent=2)

    def register_version(self, model_name: str, version: str, metrics: Dict, path: str):
        if model_name not in self.versions["models"]:
            self.versions["models"][model_name] = []
        self.versions["models"][model_name].append({
            "version": version,
            "metrics": metrics,
            "path": path,
            "registered_at": datetime.utcnow().isoformat(),
            "status": "staged",
        })
        self._save_versions()

    def promote_version(self, model_name: str, version: str):
        """Promote a staged version to active."""
        self.versions["active"][model_name] = version
        for v in self.versions["models"].get(model_name, []):
            if v["version"] == version:
                v["status"] = "active"
            elif v["status"] == "active":
                v["status"] = "archived"
        self._save_versions()
        logger.info(f"Promoted {model_name} version {version} to active")

    def get_active_version(self, model_name: str) -> Optional[str]:
        return self.versions.get("active", {}).get(model_name)

    def list_versions(self, model_name: str) -> List[Dict]:
        return self.versions.get("models", {}).get(model_name, [])


class RetrainingScheduler:
    """Manages retraining triggers and scheduling."""

    def __init__(self):
        self.drift_detector = DriftDetector()
        self.experiment_tracker = ExperimentTracker()
        self.version_manager = ModelVersionManager()

    def should_retrain(
        self,
        X_new: np.ndarray,
        feature_names: List[str],
        recent_accuracy: float = None,
        min_accuracy: float = 0.85,
        days_since_training: int = None,
        max_days: int = 30,
    ) -> Dict[str, Any]:
        """Determine if retraining is needed based on multiple criteria."""
        reasons = []
        should = False

        # Drift check
        drift = self.drift_detector.detect_drift(X_new, feature_names)
        if drift.get("drift_detected"):
            reasons.append(f"Data drift detected — {drift['drifted_count']}/{drift['total_features']} features shifted")
            should = True

        # Accuracy degradation
        if recent_accuracy is not None and recent_accuracy < min_accuracy:
            reasons.append(f"Accuracy {recent_accuracy:.3f} below threshold {min_accuracy}")
            should = True

        # Staleness
        if days_since_training is not None and days_since_training > max_days:
            reasons.append(f"Model is {days_since_training} days old (max {max_days})")
            should = True

        return {
            "should_retrain": should,
            "reasons": reasons,
            "drift_report": drift,
            "checked_at": datetime.utcnow().isoformat(),
        }


# Module singletons
drift_detector = DriftDetector()
experiment_tracker = ExperimentTracker()
version_manager = ModelVersionManager()
retraining_scheduler = RetrainingScheduler()
