"""
PTL (Potential-to-Lose) Soft Denial Detection Engine
Identifies claims at risk of denial before submission.
Generates operational risk scores and priority queues.
"""
import logging
from typing import Dict, List, Any
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class PTLResult:
    claim_id: str
    risk_score: float  # 0-100
    risk_level: str  # low, medium, high, critical
    risk_factors: List[Dict[str, Any]]
    recommended_action: str
    queue_priority: int  # 1=highest
    estimated_revenue_at_risk: float

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class PTLEngine:
    """
    Detects soft denials and operational risks before they become hard denials.
    Combines ML predictions with rule-based heuristics.
    """

    RISK_WEIGHTS = {
        "high_denial_probability": 30,
        "missing_authorization": 20,
        "invalid_codes": 15,
        "high_provider_denial_rate": 10,
        "high_payer_denial_rate": 10,
        "timely_filing_risk": 15,
        "modifier_issue": 10,
        "high_value_claim": 5,
        "missing_documentation_flag": 15,
    }

    def analyze(
        self,
        claim_data: Dict[str, Any],
        prediction: Dict[str, Any],
    ) -> PTLResult:
        """Analyze a single claim for PTL risk."""
        risk_factors = []
        total_score = 0.0

        # Factor 1: ML denial probability
        denial_prob = prediction.get("denial_probability", 0)
        if denial_prob > 0.3:
            weight = self.RISK_WEIGHTS["high_denial_probability"]
            score = denial_prob * weight
            total_score += score
            risk_factors.append({
                "factor": "ML Denial Probability",
                "value": f"{denial_prob:.1%}",
                "impact": round(score, 1),
                "detail": f"Model predicts {denial_prob:.1%} chance of denial",
            })

        # Factor 2: Missing authorization
        if not claim_data.get("authorization_number") or claim_data.get("authorization_number") == "NONE":
            if claim_data.get("billed_amount", 0) > 1000:
                weight = self.RISK_WEIGHTS["missing_authorization"]
                total_score += weight
                risk_factors.append({
                    "factor": "Missing Authorization",
                    "value": "No auth number",
                    "impact": weight,
                    "detail": "High-value claim without prior authorization",
                })

        # Factor 3: Invalid codes
        code_issues = []
        if claim_data.get("icd10_valid") is False:
            code_issues.append("ICD-10")
        if claim_data.get("cpt_valid") is False:
            code_issues.append("CPT")
        if claim_data.get("npi_valid") is False:
            code_issues.append("NPI")
        if code_issues:
            weight = self.RISK_WEIGHTS["invalid_codes"]
            total_score += weight
            risk_factors.append({
                "factor": "Invalid Codes",
                "value": ", ".join(code_issues),
                "impact": weight,
                "detail": f"Invalid codes detected: {', '.join(code_issues)}",
            })

        # Factor 4: High provider denial rate
        pdr = claim_data.get("provider_denial_rate", 0)
        if pdr > 0.2:
            weight = self.RISK_WEIGHTS["high_provider_denial_rate"]
            score = pdr * weight
            total_score += score
            risk_factors.append({
                "factor": "High Provider Denial Rate",
                "value": f"{pdr:.1%}",
                "impact": round(score, 1),
                "detail": f"Provider has {pdr:.1%} historical denial rate",
            })

        # Factor 5: High payer denial rate
        payr = claim_data.get("payer_denial_rate", 0)
        if payr > 0.15:
            weight = self.RISK_WEIGHTS["high_payer_denial_rate"]
            score = payr * weight
            total_score += score
            risk_factors.append({
                "factor": "High Payer Denial Rate",
                "value": f"{payr:.1%}",
                "impact": round(score, 1),
                "detail": f"Payer has {payr:.1%} historical denial rate",
            })

        # Factor 6: Timely filing risk
        days = claim_data.get("days_since_last_claim", 0)
        if days > 60:
            weight = self.RISK_WEIGHTS["timely_filing_risk"]
            score = min(days / 180, 1.0) * weight
            total_score += score
            risk_factors.append({
                "factor": "Timely Filing Risk",
                "value": f"{days} days",
                "impact": round(score, 1),
                "detail": f"Claim is {days} days old — timely filing deadline approaching",
            })

        # Factor 7: Modifier issues
        rule_flags = claim_data.get("rule_flags", [])
        if "HIGH_RISK_NO_MODIFIER" in rule_flags:
            weight = self.RISK_WEIGHTS["modifier_issue"]
            total_score += weight
            risk_factors.append({
                "factor": "Missing Modifier",
                "value": "High-risk CPT without modifier",
                "impact": weight,
                "detail": "Procedure code typically requires modifier",
            })

        # Normalize to 0-100
        total_score = min(total_score, 100)

        # Determine risk level
        if total_score >= 75:
            risk_level = "critical"
            queue_priority = 1
        elif total_score >= 50:
            risk_level = "high"
            queue_priority = 2
        elif total_score >= 25:
            risk_level = "medium"
            queue_priority = 3
        else:
            risk_level = "low"
            queue_priority = 4

        # Recommended action
        action = self._get_recommended_action(risk_level, risk_factors, prediction)

        # Revenue at risk
        billed = claim_data.get("billed_amount", 0)
        revenue_at_risk = round(float(billed) * (total_score / 100), 2)

        return PTLResult(
            claim_id=claim_data.get("claim_id", ""),
            risk_score=round(total_score, 1),
            risk_level=risk_level,
            risk_factors=risk_factors,
            recommended_action=action,
            queue_priority=queue_priority,
            estimated_revenue_at_risk=revenue_at_risk,
        )

    def analyze_batch(
        self,
        claims: List[Dict[str, Any]],
        predictions: List[Dict[str, Any]],
    ) -> List[PTLResult]:
        """Analyze multiple claims and return sorted by priority."""
        results = []
        for claim, pred in zip(claims, predictions):
            results.append(self.analyze(claim, pred))
        results.sort(key=lambda r: (r.queue_priority, -r.risk_score))
        return results

    def generate_queue(self, results: List[PTLResult]) -> Dict[str, List[PTLResult]]:
        """Organize PTL results into operational queues."""
        queues = {
            "critical": [],
            "high": [],
            "medium": [],
            "low": [],
        }
        for r in results:
            queues[r.risk_level].append(r)
        return queues

    def _get_recommended_action(
        self,
        risk_level: str,
        risk_factors: List[Dict],
        prediction: Dict,
    ) -> str:
        if risk_level == "critical":
            category = prediction.get("denial_category", "unknown")
            return f"URGENT: Hold claim for manual review. Predicted denial category: {category}. Address all risk factors before submission."
        elif risk_level == "high":
            factors = [f["factor"] for f in risk_factors[:3]]
            return f"Review required: Address {', '.join(factors)} before submission."
        elif risk_level == "medium":
            return "Verify claim details and documentation completeness before submission."
        else:
            return "Low risk — proceed with standard submission workflow."


# Module singleton
ptl_engine = PTLEngine()
