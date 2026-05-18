"""
Payer Intelligence System — learns payer-specific denial patterns, rules, 
reimbursement behaviors, and optimal submission strategies.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, timezone
from collections import defaultdict

import numpy as np
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, case, and_

from app.db.models.enterprise import Denial, DenialCode
from app.db.models.claim import Claim

logger = logging.getLogger(__name__)


class PayerProfile:
    """Learned profile for a specific payer."""

    def __init__(self, payer_id: str):
        self.payer_id = payer_id
        self.denial_rate: float = 0.0
        self.avg_processing_days: float = 0.0
        self.top_denial_codes: List[Dict[str, Any]] = []
        self.top_denial_categories: List[Dict[str, Any]] = []
        self.modifier_requirements: Dict[str, List[str]] = {}
        self.authorization_strictness: str = "medium"
        self.timely_filing_days: int = 90
        self.appeal_success_rate: float = 0.0
        self.preferred_submission_format: str = "EDI_837P"
        self.reimbursement_speed_days: float = 30.0
        self.denial_trend: str = "stable"  # increasing, decreasing, stable
        self.risk_score: float = 0.5
        self.rules: List[Dict[str, Any]] = []
        self.last_updated: Optional[datetime] = None


class PayerIntelligenceEngine:
    """Builds and maintains payer-specific intelligence profiles."""

    def __init__(self):
        self._profiles: Dict[str, PayerProfile] = {}
        self._global_stats: Dict[str, Any] = {}

    async def build_payer_profile(self, payer_id: str, db: AsyncSession) -> PayerProfile:
        """Build comprehensive payer profile from historical data."""
        profile = PayerProfile(payer_id)

        # Denial rate
        total_claims = await db.scalar(
            select(func.count(Claim.id)).where(Claim.payer_id == payer_id)
        ) or 0
        denied_claims = await db.scalar(
            select(func.count(Denial.id)).where(Denial.payer_id == payer_id)
        ) or 0

        profile.denial_rate = round(denied_claims / max(total_claims, 1) * 100, 2)

        # Top denial codes for this payer
        result = await db.execute(
            select(Denial.denial_code, func.count(Denial.id).label("cnt"))
            .where(Denial.payer_id == payer_id)
            .group_by(Denial.denial_code)
            .order_by(func.count(Denial.id).desc())
            .limit(10)
        )
        profile.top_denial_codes = [
            {"code": row.denial_code, "count": row.cnt}
            for row in result.all()
        ]

        # Top denial categories
        result = await db.execute(
            select(Denial.denial_category, func.count(Denial.id).label("cnt"))
            .where(Denial.payer_id == payer_id)
            .group_by(Denial.denial_category)
            .order_by(func.count(Denial.id).desc())
            .limit(5)
        )
        profile.top_denial_categories = [
            {"category": row.denial_category, "count": row.cnt}
            for row in result.all()
        ]

        # Appeal success rate
        total_appeals = await db.scalar(
            select(func.count(Denial.id)).where(
                Denial.payer_id == payer_id,
                Denial.resolution_status.in_(["resolved", "in_appeal"])
            )
        ) or 0
        successful_appeals = await db.scalar(
            select(func.count(Denial.id)).where(
                Denial.payer_id == payer_id,
                Denial.resolution_status == "resolved"
            )
        ) or 0
        profile.appeal_success_rate = round(
            successful_appeals / max(total_appeals, 1) * 100, 2
        )

        # Risk score calculation
        profile.risk_score = self._calculate_payer_risk(profile)
        profile.last_updated = datetime.now(timezone.utc)

        # Infer payer rules from denial patterns
        profile.rules = self._infer_payer_rules(profile)

        self._profiles[payer_id] = profile
        return profile

    def _calculate_payer_risk(self, profile: PayerProfile) -> float:
        """Calculate payer risk score (0-1) based on profile data."""
        risk = 0.0
        # High denial rate increases risk
        risk += min(profile.denial_rate / 100, 0.4) * 0.4
        # Low appeal success rate increases risk
        risk += (1 - profile.appeal_success_rate / 100) * 0.3
        # Authorization strictness
        strictness_map = {"low": 0.1, "medium": 0.2, "high": 0.3}
        risk += strictness_map.get(profile.authorization_strictness, 0.2)
        return round(min(risk, 1.0), 3)

    def _infer_payer_rules(self, profile: PayerProfile) -> List[Dict[str, Any]]:
        """Infer payer-specific rules from denial patterns."""
        rules = []
        for dc in profile.top_denial_codes[:5]:
            code = dc["code"]
            if code.startswith("CO"):
                rules.append({
                    "rule_type": "contractual",
                    "code": code,
                    "description": f"Payer frequently denies with {code} — verify contract terms",
                    "severity": "high" if dc["count"] > 10 else "medium",
                    "recommendation": "Review contract fee schedule and filing requirements",
                })
            elif code.startswith("PR"):
                rules.append({
                    "rule_type": "patient_responsibility",
                    "code": code,
                    "description": f"Patient responsibility code {code} common — verify benefits",
                    "severity": "medium",
                    "recommendation": "Verify patient eligibility and benefits before submission",
                })
            elif code.startswith("OA"):
                rules.append({
                    "rule_type": "other_adjustment",
                    "code": code,
                    "description": f"Other adjustment {code} — may indicate coordination issues",
                    "severity": "medium",
                    "recommendation": "Check for coordination of benefits and other payer payments",
                })
        return rules

    async def get_submission_strategy(
        self, payer_id: str, claim_data: Dict[str, Any], db: AsyncSession
    ) -> Dict[str, Any]:
        """Get optimal submission strategy for a claim to a specific payer."""
        profile = self._profiles.get(payer_id)
        if not profile or (
            profile.last_updated
            and (datetime.now(timezone.utc) - profile.last_updated).days > 1
        ):
            profile = await self.build_payer_profile(payer_id, db)

        strategy = {
            "payer_id": payer_id,
            "risk_score": profile.risk_score,
            "denial_rate": profile.denial_rate,
            "recommendations": [],
            "required_attachments": [],
            "timing_advice": None,
            "modifier_suggestions": [],
        }

        # Authorization check
        if profile.authorization_strictness == "high":
            strategy["recommendations"].append({
                "priority": "critical",
                "action": "Verify prior authorization is on file and active",
                "reason": "This payer has strict authorization requirements",
            })

        # Common denial prevention
        for rule in profile.rules[:3]:
            strategy["recommendations"].append({
                "priority": rule["severity"],
                "action": rule["recommendation"],
                "reason": rule["description"],
            })

        # Timely filing warning
        strategy["timing_advice"] = {
            "max_days": profile.timely_filing_days,
            "recommended_submit_by": (
                datetime.now(timezone.utc) + timedelta(days=max(profile.timely_filing_days - 14, 7))
            ).isoformat(),
            "urgency": "high" if profile.timely_filing_days < 60 else "normal",
        }

        return strategy

    async def get_payer_comparison(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """Compare all payers by performance metrics."""
        result = await db.execute(
            select(
                Denial.payer_id,
                func.count(Denial.id).label("total_denials"),
                func.sum(Denial.billed_amount).label("total_denied_amount"),
                func.sum(case(
                    (Denial.resolution_status == "resolved", 1), else_=0
                )).label("resolved_count"),
            )
            .group_by(Denial.payer_id)
            .order_by(func.count(Denial.id).desc())
        )

        comparisons = []
        for row in result.all():
            comparisons.append({
                "payer_id": row.payer_id,
                "total_denials": row.total_denials,
                "total_denied_amount": float(row.total_denied_amount or 0),
                "resolved_count": row.resolved_count or 0,
                "resolution_rate": round(
                    (row.resolved_count or 0) / max(row.total_denials, 1) * 100, 1
                ),
                "risk_level": "high" if row.total_denials > 50 else "medium" if row.total_denials > 20 else "low",
            })
        return comparisons

    async def predict_payer_behavior(
        self, payer_id: str, claim_data: Dict[str, Any], db: AsyncSession
    ) -> Dict[str, Any]:
        """Predict how a payer will respond to a specific claim."""
        profile = self._profiles.get(payer_id)
        if not profile:
            profile = await self.build_payer_profile(payer_id, db)

        cpt_code = claim_data.get("cpt_code", "")
        icd_code = claim_data.get("primary_icd10", "")
        billed_amount = claim_data.get("billed_amount", 0)

        # Base prediction from denial rate
        denial_probability = profile.denial_rate / 100

        # Adjust based on known problematic codes
        problematic_codes = {dc["code"] for dc in profile.top_denial_codes[:5]}
        if any(code in str(claim_data) for code in problematic_codes):
            denial_probability = min(denial_probability * 1.5, 0.95)

        # High-value claims tend to get more scrutiny
        if billed_amount > 5000:
            denial_probability = min(denial_probability * 1.2, 0.95)

        predicted_outcome = "deny" if denial_probability > 0.5 else "accept"
        likely_denial_code = (
            profile.top_denial_codes[0]["code"] if profile.top_denial_codes else None
        )

        return {
            "payer_id": payer_id,
            "predicted_outcome": predicted_outcome,
            "denial_probability": round(denial_probability, 3),
            "likely_denial_code": likely_denial_code,
            "likely_category": (
                profile.top_denial_categories[0]["category"]
                if profile.top_denial_categories else None
            ),
            "confidence": round(0.6 + (profile.denial_rate / 200), 3),
            "appeal_success_likelihood": profile.appeal_success_rate,
            "estimated_processing_days": profile.avg_processing_days or 30,
        }


# Singleton
payer_intelligence = PayerIntelligenceEngine()
