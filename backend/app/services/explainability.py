"""AI Explainability service — SHAP-based prediction explanations."""
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, field

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class PredictionExplanation:
    """Full explanation for a single prediction."""
    claim_id: str
    predicted_outcome: str
    confidence: float
    top_risk_factors: List[Dict[str, Any]]
    top_protective_factors: List[Dict[str, Any]]
    feature_contributions: Dict[str, float]
    explanation_text: str
    risk_level: str  # critical, high, medium, low
    actionable_insights: List[str]


# Feature display names and descriptions
FEATURE_DESCRIPTIONS = {
    "payer_denial_rate": ("Payer Denial Rate", "Historical denial rate for this payer"),
    "provider_denial_rate": ("Provider Denial Rate", "This provider's past denial rate"),
    "cpt_risk_score": ("CPT Risk Score", "Risk level associated with this CPT code"),
    "icd_complexity": ("ICD-10 Complexity", "Complexity/specificity of diagnosis code"),
    "modifier_risk": ("Modifier Risk", "Risk from modifier usage patterns"),
    "authorization_missing": ("Authorization Status", "Whether prior auth is present"),
    "billed_amount": ("Billed Amount", "Charge amount vs typical for this code"),
    "days_since_service": ("Days Since Service", "Time between service and submission"),
    "historical_claim_count": ("Claim History", "Provider's claim volume with this payer"),
    "place_of_service_risk": ("POS Risk", "Risk level of place of service"),
    "patient_age_risk": ("Patient Age Factor", "Age-related claim complexity"),
    "timely_filing_risk": ("Timely Filing Risk", "Proximity to filing deadline"),
    "coding_specificity": ("Coding Specificity", "ICD-10 code specificity level"),
    "bundling_risk": ("Bundling Risk", "Potential unbundling/bundling issues"),
    "frequency_risk": ("Service Frequency", "Unusual frequency of this service"),
}


class ExplainabilityEngine:
    """
    SHAP-based explainability engine for claim predictions.
    Generates human-readable explanations for AI decisions.
    """

    def __init__(self):
        self._explanation_cache: Dict[str, PredictionExplanation] = {}

    def explain_prediction(
        self,
        claim_id: str,
        features: Dict[str, float],
        prediction: str,
        confidence: float,
        shap_values: Optional[Dict[str, float]] = None,
    ) -> PredictionExplanation:
        """Generate a full explanation for a prediction."""
        # Use provided SHAP values or simulate them from features
        contributions = shap_values or self._simulate_shap_values(features)

        # Separate risk and protective factors
        sorted_factors = sorted(contributions.items(), key=lambda x: x[1], reverse=True)

        risk_factors = [
            {
                "feature": self._get_display_name(f),
                "contribution": round(v, 4),
                "description": self._get_description(f),
                "value": features.get(f, 0),
                "impact": "high" if abs(v) > 0.15 else "medium" if abs(v) > 0.05 else "low",
            }
            for f, v in sorted_factors if v > 0
        ][:5]

        protective_factors = [
            {
                "feature": self._get_display_name(f),
                "contribution": round(abs(v), 4),
                "description": self._get_description(f),
                "value": features.get(f, 0),
                "impact": "high" if abs(v) > 0.15 else "medium" if abs(v) > 0.05 else "low",
            }
            for f, v in sorted_factors if v < 0
        ][:5]

        # Determine risk level
        if confidence >= 0.85:
            risk_level = "critical"
        elif confidence >= 0.65:
            risk_level = "high"
        elif confidence >= 0.4:
            risk_level = "medium"
        else:
            risk_level = "low"

        # Generate text explanation
        explanation_text = self._generate_explanation_text(
            prediction, confidence, risk_factors, protective_factors
        )

        # Generate actionable insights
        insights = self._generate_insights(risk_factors, features, prediction)

        explanation = PredictionExplanation(
            claim_id=claim_id,
            predicted_outcome=prediction,
            confidence=confidence,
            top_risk_factors=risk_factors,
            top_protective_factors=protective_factors,
            feature_contributions=contributions,
            explanation_text=explanation_text,
            risk_level=risk_level,
            actionable_insights=insights,
        )

        self._explanation_cache[claim_id] = explanation
        return explanation

    def get_feature_importance(self, model_type: str = "parent") -> List[Dict[str, Any]]:
        """Get global feature importance rankings."""
        # Simulated global importance — in production from actual model
        importance = {
            "payer_denial_rate": 0.18,
            "authorization_missing": 0.15,
            "modifier_risk": 0.12,
            "cpt_risk_score": 0.11,
            "provider_denial_rate": 0.09,
            "icd_complexity": 0.08,
            "billed_amount": 0.07,
            "timely_filing_risk": 0.06,
            "coding_specificity": 0.05,
            "bundling_risk": 0.04,
            "days_since_service": 0.03,
            "place_of_service_risk": 0.02,
        }
        return [
            {
                "feature": self._get_display_name(f),
                "feature_key": f,
                "importance": round(v, 4),
                "description": self._get_description(f),
            }
            for f, v in sorted(importance.items(), key=lambda x: x[1], reverse=True)
        ]

    def compare_predictions(
        self,
        explanations: List[PredictionExplanation],
    ) -> Dict[str, Any]:
        """Compare multiple predictions to find common risk patterns."""
        if not explanations:
            return {"patterns": [], "common_risks": []}

        # Find common risk factors
        risk_counts: Dict[str, int] = {}
        for exp in explanations:
            for rf in exp.top_risk_factors:
                name = rf["feature"]
                risk_counts[name] = risk_counts.get(name, 0) + 1

        common = sorted(risk_counts.items(), key=lambda x: x[1], reverse=True)

        return {
            "total_claims": len(explanations),
            "high_risk_count": sum(1 for e in explanations if e.risk_level in ("critical", "high")),
            "common_risk_factors": [
                {"feature": f, "frequency": c, "pct": round(c / len(explanations) * 100, 1)}
                for f, c in common[:5]
            ],
            "avg_confidence": round(
                sum(e.confidence for e in explanations) / len(explanations), 3
            ),
        }

    def _simulate_shap_values(self, features: Dict[str, float]) -> Dict[str, float]:
        """Simulate SHAP values from features (for demo/fallback)."""
        shap_weights = {
            "payer_denial_rate": 0.35,
            "provider_denial_rate": 0.25,
            "cpt_risk_score": 0.30,
            "modifier_risk": 0.28,
            "authorization_missing": 0.40,
            "billed_amount": 0.08,
            "icd_complexity": 0.20,
            "timely_filing_risk": 0.32,
            "coding_specificity": -0.15,
            "historical_claim_count": -0.10,
            "place_of_service_risk": 0.12,
            "days_since_service": 0.15,
        }
        return {
            k: round(features.get(k, 0) * shap_weights.get(k, 0.1), 4)
            for k in features.keys()
            if k in shap_weights
        }

    def _get_display_name(self, feature: str) -> str:
        return FEATURE_DESCRIPTIONS.get(feature, (feature.replace("_", " ").title(), ""))[0]

    def _get_description(self, feature: str) -> str:
        return FEATURE_DESCRIPTIONS.get(feature, ("", "No description available"))[1]

    def _generate_explanation_text(
        self, prediction: str, confidence: float,
        risk_factors: List[Dict], protective_factors: List[Dict],
    ) -> str:
        conf_pct = round(confidence * 100)
        if prediction == "denied":
            text = f"This claim has a {conf_pct}% probability of denial. "
            if risk_factors:
                top = risk_factors[0]["feature"]
                text += f"The primary risk factor is {top}. "
            if len(risk_factors) > 1:
                text += f"Additional concerns include {risk_factors[1]['feature']}. "
            if protective_factors:
                text += f"Positive factors include {protective_factors[0]['feature']}."
        else:
            text = f"This claim has a {100 - conf_pct}% pass probability. "
            if protective_factors:
                text += f"Key strengths: {protective_factors[0]['feature']}."
        return text

    def _generate_insights(
        self, risk_factors: List[Dict], features: Dict[str, float], prediction: str
    ) -> List[str]:
        insights = []
        for rf in risk_factors[:3]:
            feature = rf["feature"]
            if "Authorization" in feature:
                insights.append("Verify prior authorization is obtained and documented before submission")
            elif "Modifier" in feature:
                insights.append("Review modifier usage against payer-specific guidelines")
            elif "Payer" in feature:
                insights.append("Consider this payer's historical denial patterns for similar claims")
            elif "Timely" in feature:
                insights.append("Submit claim immediately — approaching filing deadline")
            elif "Coding" in feature:
                insights.append("Review ICD-10 code specificity — use most specific code available")
            elif "CPT" in feature:
                insights.append("Verify CPT code is appropriate for documented service level")
            elif "Bundling" in feature:
                insights.append("Check for potential unbundling issues with related procedures")
            else:
                insights.append(f"Review {feature.lower()} to reduce denial risk")

        if not insights:
            insights.append("No high-impact corrective actions identified")
        return insights


# Singleton
explainability_engine = ExplainabilityEngine()
