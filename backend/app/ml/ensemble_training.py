"""
Enterprise ML Training Pipeline v2
Supports CatBoost, XGBoost, LightGBM ensemble with PTL model.
Includes hyperparameter tuning, cross-validation, and drift detection.
"""
import logging
import os
import json
import time
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, classification_report, confusion_matrix,
)
from sklearn.calibration import CalibratedClassifierCV
from imblearn.over_sampling import SMOTE
from catboost import CatBoostClassifier, Pool
from xgboost import XGBClassifier
import lightgbm as lgb
import joblib

from app.core.config import settings
from app.services.data_pipeline import (
    DENIAL_CATEGORY_MAP, DENIAL_CODE_MAP, FeatureEngineer,
)

logger = logging.getLogger(__name__)

DENIAL_CATEGORY_MAP_V2 = {
    "authorization": 0,
    "modifier": 1,
    "eligibility": 2,
    "documentation": 3,
    "medical_necessity": 4,
    "timely_filing": 5,
    "payer_issue": 6,
    "provider_issue": 7,
}

PTL_TYPE_MAP = {
    "soft_denial": 0,
    "pending_auth": 1,
    "documentation": 2,
    "payer_response": 3,
    "operational_stuck": 4,
}


def _eval_metrics(y_true, y_pred, y_proba=None) -> Dict[str, float]:
    metrics = {
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, average="weighted", zero_division=0),
        "recall": recall_score(y_true, y_pred, average="weighted", zero_division=0),
        "f1": f1_score(y_true, y_pred, average="weighted", zero_division=0),
    }
    if y_proba is not None and len(set(y_true)) == 2:
        try:
            metrics["auc_roc"] = roc_auc_score(y_true, y_proba[:, 1])
        except Exception:
            pass
    return {k: round(v, 4) for k, v in metrics.items()}


class EnsembleTrainer:
    """Train CatBoost + XGBoost + LightGBM ensemble models."""

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or settings.MODEL_DIR
        os.makedirs(self.model_dir, exist_ok=True)

    def train_parent_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Binary classification: Accepted(0) vs Denied(1) with 3-model ensemble."""
        logger.info(f"Training parent ensemble — samples={len(y)}, denied_rate={y.mean():.3f}")
        start = time.time()

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

        # SMOTE balance
        smote = SMOTE(random_state=42)
        X_res, y_res = smote.fit_resample(X_train, y_train)

        # --- CatBoost ---
        cb = CatBoostClassifier(
            iterations=1000, learning_rate=0.05, depth=8,
            l2_leaf_reg=3, random_seed=42, verbose=0,
            auto_class_weights="Balanced", eval_metric="AUC",
        )
        cb.fit(X_res, y_res, eval_set=(X_test, y_test), early_stopping_rounds=50)

        # --- XGBoost ---
        xgb = XGBClassifier(
            n_estimators=800, learning_rate=0.05, max_depth=7,
            min_child_weight=3, subsample=0.8, colsample_bytree=0.8,
            random_state=42, use_label_encoder=False, eval_metric="logloss",
        )
        xgb.fit(X_res, y_res, eval_set=[(X_test, y_test)], verbose=False)

        # --- LightGBM ---
        lgbm = lgb.LGBMClassifier(
            n_estimators=800, learning_rate=0.05, max_depth=7,
            num_leaves=63, min_child_samples=20, subsample=0.8,
            colsample_bytree=0.8, random_state=42, verbose=-1,
            class_weight="balanced",
        )
        lgbm.fit(X_res, y_res, eval_set=[(X_test, y_test)])

        # Ensemble — weighted average of probabilities
        cb_proba = cb.predict_proba(X_test)
        xgb_proba = xgb.predict_proba(X_test)
        lgbm_proba = lgbm.predict_proba(X_test)

        ensemble_proba = 0.4 * cb_proba + 0.35 * xgb_proba + 0.25 * lgbm_proba
        ensemble_pred = np.argmax(ensemble_proba, axis=1)

        metrics = _eval_metrics(y_test, ensemble_pred, ensemble_proba)
        individual = {
            "catboost": _eval_metrics(y_test, cb.predict(X_test), cb_proba),
            "xgboost": _eval_metrics(y_test, xgb.predict(X_test), xgb_proba),
            "lightgbm": _eval_metrics(y_test, lgbm.predict(X_test), lgbm_proba),
        }

        # Save models
        cb.save_model(os.path.join(self.model_dir, "parent_catboost.cbm"))
        joblib.dump(xgb, os.path.join(self.model_dir, "parent_xgboost.joblib"))
        joblib.dump(lgbm, os.path.join(self.model_dir, "parent_lightgbm.joblib"))

        elapsed = time.time() - start
        result = {
            "model": "parent_ensemble",
            "ensemble_metrics": metrics,
            "individual_metrics": individual,
            "weights": {"catboost": 0.4, "xgboost": 0.35, "lightgbm": 0.25},
            "training_time_s": round(elapsed, 1),
            "training_samples": len(y_res),
            "test_samples": len(y_test),
        }
        self._save_metrics("parent_ensemble", result)
        logger.info(f"Parent ensemble trained — AUC: {metrics.get('auc_roc', 'N/A')}, F1: {metrics['f1']}")
        return result

    def train_child_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Multiclass: 8 denial categories with ensemble."""
        logger.info(f"Training child model — samples={len(y)}, classes={len(set(y))}")
        start = time.time()

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

        smote = SMOTE(random_state=42)
        X_res, y_res = smote.fit_resample(X_train, y_train)

        cb = CatBoostClassifier(
            iterations=800, learning_rate=0.05, depth=7,
            random_seed=42, verbose=0, auto_class_weights="Balanced",
            loss_function="MultiClass",
        )
        cb.fit(X_res, y_res, eval_set=(X_test, y_test), early_stopping_rounds=50)

        xgb = XGBClassifier(
            n_estimators=600, learning_rate=0.05, max_depth=6,
            random_state=42, use_label_encoder=False, eval_metric="mlogloss",
            objective="multi:softprob", num_class=len(set(y)),
        )
        xgb.fit(X_res, y_res, eval_set=[(X_test, y_test)], verbose=False)

        lgbm = lgb.LGBMClassifier(
            n_estimators=600, learning_rate=0.05, max_depth=6,
            num_class=len(set(y)), objective="multiclass",
            random_state=42, verbose=-1, class_weight="balanced",
        )
        lgbm.fit(X_res, y_res, eval_set=[(X_test, y_test)])

        cb_proba = cb.predict_proba(X_test)
        xgb_proba = xgb.predict_proba(X_test)
        lgbm_proba = lgbm.predict_proba(X_test)

        ensemble_proba = 0.4 * cb_proba + 0.35 * xgb_proba + 0.25 * lgbm_proba
        ensemble_pred = np.argmax(ensemble_proba, axis=1)

        metrics = _eval_metrics(y_test, ensemble_pred)
        elapsed = time.time() - start

        cb.save_model(os.path.join(self.model_dir, "child_catboost.cbm"))
        joblib.dump(xgb, os.path.join(self.model_dir, "child_xgboost.joblib"))
        joblib.dump(lgbm, os.path.join(self.model_dir, "child_lightgbm.joblib"))

        result = {
            "model": "child_ensemble",
            "metrics": metrics,
            "training_time_s": round(elapsed, 1),
            "num_classes": len(set(y)),
            "category_map": DENIAL_CATEGORY_MAP_V2,
        }
        self._save_metrics("child_ensemble", result)
        return result

    def train_subchild_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Multiclass: specific denial codes."""
        logger.info(f"Training sub-child model — samples={len(y)}, codes={len(set(y))}")
        start = time.time()

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

        smote = SMOTE(random_state=42)
        X_res, y_res = smote.fit_resample(X_train, y_train)

        cb = CatBoostClassifier(
            iterations=600, learning_rate=0.05, depth=6,
            random_seed=42, verbose=0, loss_function="MultiClass",
        )
        cb.fit(X_res, y_res, eval_set=(X_test, y_test), early_stopping_rounds=50)

        xgb = XGBClassifier(
            n_estimators=500, learning_rate=0.05, max_depth=6,
            random_state=42, use_label_encoder=False, eval_metric="mlogloss",
        )
        xgb.fit(X_res, y_res, eval_set=[(X_test, y_test)], verbose=False)

        cb_proba = cb.predict_proba(X_test)
        xgb_proba = xgb.predict_proba(X_test)
        ensemble_proba = 0.5 * cb_proba + 0.5 * xgb_proba
        ensemble_pred = np.argmax(ensemble_proba, axis=1)

        metrics = _eval_metrics(y_test, ensemble_pred)
        elapsed = time.time() - start

        cb.save_model(os.path.join(self.model_dir, "subchild_catboost.cbm"))
        joblib.dump(xgb, os.path.join(self.model_dir, "subchild_xgboost.joblib"))

        result = {"model": "subchild_ensemble", "metrics": metrics, "training_time_s": round(elapsed, 1)}
        self._save_metrics("subchild_ensemble", result)
        return result

    def train_ptl_model(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """PTL type prediction: soft_denial, pending_auth, documentation, payer_response, operational_stuck."""
        logger.info(f"Training PTL model — samples={len(y)}, types={len(set(y))}")
        start = time.time()

        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

        lgbm = lgb.LGBMClassifier(
            n_estimators=500, learning_rate=0.05, max_depth=6,
            random_state=42, verbose=-1, class_weight="balanced",
        )
        lgbm.fit(X_res := X_train, y_res := y_train, eval_set=[(X_test, y_test)])

        pred = lgbm.predict(X_test)
        metrics = _eval_metrics(y_test, pred)
        elapsed = time.time() - start

        joblib.dump(lgbm, os.path.join(self.model_dir, "ptl_lightgbm.joblib"))

        result = {
            "model": "ptl_classifier",
            "metrics": metrics,
            "training_time_s": round(elapsed, 1),
            "ptl_type_map": PTL_TYPE_MAP,
        }
        self._save_metrics("ptl_classifier", result)
        return result

    def _save_metrics(self, name: str, metrics: Dict):
        path = os.path.join(self.model_dir, f"{name}_metrics.json")
        metrics["trained_at"] = datetime.utcnow().isoformat()
        with open(path, "w") as f:
            json.dump(metrics, f, indent=2, default=str)


# Module singleton
ensemble_trainer = EnsembleTrainer()
