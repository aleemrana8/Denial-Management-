"""
ML Inference Engine
Loads trained models and runs async predictions through the 3-tier hierarchy.
"""
import logging
import os
import time
from typing import Dict, Any, Optional, List, Tuple

import numpy as np
from catboost import CatBoostClassifier
import shap

from app.core.config import settings
from app.services.data_pipeline import (
    FeatureEngineer, DENIAL_CATEGORY_MAP, DENIAL_CODE_MAP,
)

logger = logging.getLogger(__name__)

# Reverse maps
CATEGORY_REVERSE = {v: k for k, v in DENIAL_CATEGORY_MAP.items()}
CODE_REVERSE = {v: k for k, v in DENIAL_CODE_MAP.items()}


class DenialPredictor:
    """
    Three-tier hierarchical prediction:
      1. Parent: Accepted vs Denied
      2. Child: Denial Category (if denied)
      3. Sub-Child: Exact Denial Code (if denied)
    """

    def __init__(self):
        self.parent_model: Optional[CatBoostClassifier] = None
        self.child_model: Optional[CatBoostClassifier] = None
        self.subchild_model: Optional[CatBoostClassifier] = None
        self.fe = FeatureEngineer()
        self._loaded = False

    def load_models(self):
        """Load all trained models from disk."""
        try:
            if os.path.exists(settings.PARENT_MODEL_PATH):
                self.parent_model = CatBoostClassifier()
                self.parent_model.load_model(settings.PARENT_MODEL_PATH)
                logger.info("Parent model loaded")

            if os.path.exists(settings.CHILD_MODEL_PATH):
                self.child_model = CatBoostClassifier()
                self.child_model.load_model(settings.CHILD_MODEL_PATH)
                logger.info("Child model loaded")

            if os.path.exists(settings.SUBCHILD_MODEL_PATH):
                self.subchild_model = CatBoostClassifier()
                self.subchild_model.load_model(settings.SUBCHILD_MODEL_PATH)
                logger.info("Sub-child model loaded")

            self._loaded = True
        except Exception as e:
            logger.error(f"Failed to load models: {e}")
            raise

    def predict(self, features: np.ndarray) -> Dict[str, Any]:
        """Run hierarchical prediction on a single claim feature vector."""
        start = time.time()
        result = {
            "predicted_outcome": "accepted",
            "denial_probability": 0.0,
            "confidence": 0.0,
            "denial_category": None,
            "denial_category_probabilities": {},
            "denial_code": None,
            "denial_code_probabilities": {},
            "ptl_risk_score": 0.0,
            "latency_ms": 0,
        }

        if features.ndim == 1:
            features = features.reshape(1, -1)

        # --- Parent Model ---
        if self.parent_model:
            proba = self.parent_model.predict_proba(features)[0]
            denial_prob = float(proba[1]) if len(proba) > 1 else float(proba[0])
            result["denial_probability"] = round(denial_prob, 4)
            result["confidence"] = round(max(proba), 4)

            if denial_prob >= settings.CONFIDENCE_THRESHOLD:
                result["predicted_outcome"] = "denied"

                # --- Child Model ---
                if self.child_model:
                    cat_proba = self.child_model.predict_proba(features)[0]
                    cat_idx = int(np.argmax(cat_proba))
                    result["denial_category"] = CATEGORY_REVERSE.get(cat_idx, "unknown")
                    result["denial_category_probabilities"] = {
                        CATEGORY_REVERSE.get(i, f"cat_{i}"): round(float(p), 4)
                        for i, p in enumerate(cat_proba)
                    }

                    # --- Sub-Child Model ---
                    if self.subchild_model:
                        code_proba = self.subchild_model.predict_proba(features)[0]
                        code_idx = int(np.argmax(code_proba))
                        result["denial_code"] = CODE_REVERSE.get(code_idx, "unknown")
                        result["denial_code_probabilities"] = {
                            CODE_REVERSE.get(i, f"code_{i}"): round(float(p), 4)
                            for i, p in enumerate(code_proba)
                        }

            # PTL risk score: high probability but below threshold
            result["ptl_risk_score"] = round(
                denial_prob * (1 - result["confidence"]) * 100, 2
            )
        else:
            logger.warning("Parent model not loaded — returning default prediction")

        result["latency_ms"] = int((time.time() - start) * 1000)
        return result

    def predict_batch(self, features: np.ndarray) -> List[Dict[str, Any]]:
        """Run predictions on multiple claims."""
        results = []
        for i in range(features.shape[0]):
            results.append(self.predict(features[i]))
        return results

    def explain_prediction(self, features: np.ndarray, feature_names: List[str] = None) -> Dict[str, Any]:
        """Generate SHAP explanation for a prediction."""
        if not self.parent_model:
            return {"error": "Model not loaded"}

        if features.ndim == 1:
            features = features.reshape(1, -1)

        explainer = shap.TreeExplainer(self.parent_model)
        shap_values = explainer.shap_values(features)

        if feature_names is None:
            feature_names = self.fe.FEATURE_COLUMNS

        if isinstance(shap_values, list):
            vals = shap_values[1][0] if len(shap_values) > 1 else shap_values[0][0]
        else:
            vals = shap_values[0]

        importance = sorted(
            zip(feature_names[:len(vals)], vals.tolist()),
            key=lambda x: abs(x[1]),
            reverse=True,
        )

        return {
            "top_features": [
                {"feature": name, "impact": round(val, 4)}
                for name, val in importance[:10]
            ],
            "base_value": float(explainer.expected_value[1])
            if isinstance(explainer.expected_value, (list, np.ndarray))
            else float(explainer.expected_value),
        }


# Module singleton
predictor = DenialPredictor()
