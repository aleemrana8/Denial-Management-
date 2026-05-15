"""
ML Training Pipeline
Trains Parent (Accept/Deny), Child (Denial Category), Sub-Child (Denial Code) models.
Supports CatBoost, XGBoost, and AutoGluon with class balancing.
"""
import logging
import os
import json
from typing import Dict, Any, Optional, Tuple
from datetime import datetime

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, StratifiedKFold
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, classification_report, confusion_matrix,
)
from imblearn.over_sampling import SMOTE
from catboost import CatBoostClassifier, Pool
from xgboost import XGBClassifier
import joblib

from app.core.config import settings
from app.services.data_pipeline import (
    DENIAL_CATEGORY_MAP, DENIAL_CODE_MAP, FeatureEngineer,
)

logger = logging.getLogger(__name__)


class ModelTrainer:
    """Unified training pipeline for all denial prediction models."""

    def __init__(self, model_dir: str = None):
        self.model_dir = model_dir or settings.MODEL_DIR
        os.makedirs(self.model_dir, exist_ok=True)
        self.fe = FeatureEngineer()

    def train_parent_model(
        self,
        df: pd.DataFrame,
        target_col: str = "is_denied",
        algorithm: str = "catboost",
    ) -> Dict[str, Any]:
        """Train binary classifier: Accepted vs Denied."""
        logger.info("Training Parent Model (Accepted vs Denied)")

        X = self.fe.get_feature_vector(df)
        y = df[target_col].astype(int).values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # Class balancing with SMOTE
        smote = SMOTE(random_state=42)
        X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)

        if algorithm == "catboost":
            model = CatBoostClassifier(
                iterations=1000,
                depth=8,
                learning_rate=0.05,
                l2_leaf_reg=3,
                eval_metric="AUC",
                random_seed=42,
                verbose=100,
                early_stopping_rounds=50,
                auto_class_weights="Balanced",
            )
            model.fit(
                X_train_balanced, y_train_balanced,
                eval_set=(X_test, y_test),
            )
            model_path = os.path.join(self.model_dir, "parent_model.cbm")
            model.save_model(model_path)
        elif algorithm == "xgboost":
            model = XGBClassifier(
                n_estimators=1000,
                max_depth=8,
                learning_rate=0.05,
                eval_metric="auc",
                random_state=42,
                early_stopping_rounds=50,
                scale_pos_weight=sum(y_train == 0) / max(sum(y_train == 1), 1),
            )
            model.fit(
                X_train_balanced, y_train_balanced,
                eval_set=[(X_test, y_test)],
                verbose=100,
            )
            model_path = os.path.join(self.model_dir, "parent_model.xgb")
            model.save_model(model_path)
        else:
            raise ValueError(f"Unsupported algorithm: {algorithm}")

        metrics = self._evaluate(model, X_test, y_test, "parent")
        metrics["model_path"] = model_path
        metrics["algorithm"] = algorithm
        metrics["training_samples"] = len(X_train_balanced)

        self._save_metrics(metrics, "parent_model")
        logger.info(f"Parent Model trained: AUC={metrics['auc_roc']:.4f}")
        return metrics

    def train_child_model(
        self,
        df: pd.DataFrame,
        target_col: str = "denial_category",
        algorithm: str = "catboost",
    ) -> Dict[str, Any]:
        """Train multi-class classifier for denial category prediction."""
        logger.info("Training Child Model (Denial Category)")

        # Filter to denied claims only
        denied = df[df["is_denied"] == 1].copy()
        if len(denied) < 50:
            raise ValueError(f"Insufficient denied claims for training: {len(denied)}")

        denied["category_encoded"] = denied[target_col].map(DENIAL_CATEGORY_MAP).fillna(-1).astype(int)
        denied = denied[denied["category_encoded"] >= 0]

        X = self.fe.get_feature_vector(denied)
        y = denied["category_encoded"].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        smote = SMOTE(random_state=42, k_neighbors=min(3, min(np.bincount(y_train)) - 1))
        X_train_balanced, y_train_balanced = smote.fit_resample(X_train, y_train)

        if algorithm == "catboost":
            model = CatBoostClassifier(
                iterations=800,
                depth=6,
                learning_rate=0.05,
                loss_function="MultiClass",
                eval_metric="TotalF1",
                random_seed=42,
                verbose=100,
                early_stopping_rounds=50,
                auto_class_weights="Balanced",
            )
            model.fit(X_train_balanced, y_train_balanced, eval_set=(X_test, y_test))
            model_path = os.path.join(self.model_dir, "child_model.cbm")
            model.save_model(model_path)
        else:
            model = XGBClassifier(
                n_estimators=800,
                max_depth=6,
                learning_rate=0.05,
                objective="multi:softprob",
                num_class=len(DENIAL_CATEGORY_MAP),
                random_state=42,
                early_stopping_rounds=50,
            )
            model.fit(
                X_train_balanced, y_train_balanced,
                eval_set=[(X_test, y_test)],
                verbose=100,
            )
            model_path = os.path.join(self.model_dir, "child_model.xgb")
            model.save_model(model_path)

        metrics = self._evaluate(model, X_test, y_test, "child", multiclass=True)
        metrics["model_path"] = model_path
        metrics["algorithm"] = algorithm
        metrics["classes"] = list(DENIAL_CATEGORY_MAP.keys())

        self._save_metrics(metrics, "child_model")
        logger.info(f"Child Model trained: F1={metrics['f1']:.4f}")
        return metrics

    def train_subchild_model(
        self,
        df: pd.DataFrame,
        target_col: str = "denial_code",
        algorithm: str = "catboost",
    ) -> Dict[str, Any]:
        """Train multi-class classifier for exact denial code prediction."""
        logger.info("Training Sub-Child Model (Denial Code)")

        denied = df[df["is_denied"] == 1].copy()
        denied["code_encoded"] = denied[target_col].map(DENIAL_CODE_MAP).fillna(-1).astype(int)
        denied = denied[denied["code_encoded"] >= 0]

        if len(denied) < 30:
            raise ValueError(f"Insufficient samples for sub-child training: {len(denied)}")

        X = self.fe.get_feature_vector(denied)
        y = denied["code_encoded"].values

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        min_samples = min(np.bincount(y_train))
        if min_samples > 1:
            k = min(3, min_samples - 1)
            smote = SMOTE(random_state=42, k_neighbors=k)
            X_train, y_train = smote.fit_resample(X_train, y_train)

        if algorithm == "catboost":
            model = CatBoostClassifier(
                iterations=600,
                depth=6,
                learning_rate=0.03,
                loss_function="MultiClass",
                eval_metric="TotalF1",
                random_seed=42,
                verbose=100,
                early_stopping_rounds=50,
                auto_class_weights="Balanced",
            )
            model.fit(X_train, y_train, eval_set=(X_test, y_test))
            model_path = os.path.join(self.model_dir, "subchild_model.cbm")
            model.save_model(model_path)
        else:
            model = XGBClassifier(
                n_estimators=600,
                max_depth=6,
                learning_rate=0.03,
                objective="multi:softprob",
                num_class=len(DENIAL_CODE_MAP),
                random_state=42,
            )
            model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=100)
            model_path = os.path.join(self.model_dir, "subchild_model.xgb")
            model.save_model(model_path)

        metrics = self._evaluate(model, X_test, y_test, "subchild", multiclass=True)
        metrics["model_path"] = model_path
        metrics["algorithm"] = algorithm
        metrics["classes"] = list(DENIAL_CODE_MAP.keys())

        self._save_metrics(metrics, "subchild_model")
        logger.info(f"Sub-Child Model trained: F1={metrics['f1']:.4f}")
        return metrics

    def _evaluate(
        self, model, X_test, y_test, model_name: str, multiclass: bool = False
    ) -> Dict[str, Any]:
        y_pred = model.predict(X_test)
        if hasattr(y_pred, "flatten"):
            y_pred = y_pred.flatten()

        avg = "weighted" if multiclass else "binary"
        metrics = {
            "model_name": model_name,
            "accuracy": float(accuracy_score(y_test, y_pred)),
            "precision": float(precision_score(y_test, y_pred, average=avg, zero_division=0)),
            "recall": float(recall_score(y_test, y_pred, average=avg, zero_division=0)),
            "f1": float(f1_score(y_test, y_pred, average=avg, zero_division=0)),
            "test_samples": len(y_test),
            "trained_at": datetime.utcnow().isoformat(),
        }

        if not multiclass:
            try:
                y_prob = model.predict_proba(X_test)[:, 1]
                metrics["auc_roc"] = float(roc_auc_score(y_test, y_prob))
            except Exception:
                metrics["auc_roc"] = 0.0
        else:
            metrics["auc_roc"] = 0.0

        return metrics

    def _save_metrics(self, metrics: Dict, name: str):
        path = os.path.join(self.model_dir, f"{name}_metrics.json")
        with open(path, "w") as f:
            json.dump(metrics, f, indent=2)
