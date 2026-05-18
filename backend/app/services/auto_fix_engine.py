"""
Auto-Fix Engine — automatically generates corrective actions for claims
predicted to be denied, including field corrections, modifier additions,
code swaps, and documentation suggestions.
"""
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class AutoFixSuggestion:
    """A single auto-fix suggestion."""

    def __init__(
        self,
        fix_type: str,
        field: str,
        current_value: Any,
        suggested_value: Any,
        confidence: float,
        reason: str,
        priority: str = "medium",
    ):
        self.fix_type = fix_type
        self.field = field
        self.current_value = current_value
        self.suggested_value = suggested_value
        self.confidence = confidence
        self.reason = reason
        self.priority = priority
        self.auto_applicable = confidence > 0.85

    def to_dict(self) -> Dict[str, Any]:
        return {
            "fix_type": self.fix_type,
            "field": self.field,
            "current_value": self.current_value,
            "suggested_value": self.suggested_value,
            "confidence": round(self.confidence, 3),
            "reason": self.reason,
            "priority": self.priority,
            "auto_applicable": self.auto_applicable,
        }


class AutoFixEngine:
    """Generates automatic corrections for claims predicted to be denied."""

    # Common modifier rules
    MODIFIER_RULES = {
        "25": {
            "description": "Significant, separately identifiable E/M service",
            "applies_when": ["multiple_procedures", "same_day_em"],
            "cpt_prefixes": ["992"],
        },
        "59": {
            "description": "Distinct procedural service",
            "applies_when": ["bundling_risk", "separate_encounter"],
            "cpt_prefixes": [],
        },
        "76": {
            "description": "Repeat procedure by same physician",
            "applies_when": ["repeat_procedure"],
            "cpt_prefixes": [],
        },
        "XE": {
            "description": "Separate encounter",
            "applies_when": ["separate_encounter"],
            "cpt_prefixes": [],
        },
        "XS": {
            "description": "Separate structure",
            "applies_when": ["separate_structure", "bilateral"],
            "cpt_prefixes": [],
        },
    }

    # ICD-10 code specificity requirements
    ICD10_SPECIFICITY = {
        3: "category",
        4: "etiology/site",
        5: "severity/type",
        6: "detailed",
        7: "extension",
    }

    # Place of service code validations
    POS_CPT_RULES = {
        "11": ["99201", "99202", "99203", "99204", "99205", "99211", "99212", "99213", "99214", "99215"],
        "21": ["99221", "99222", "99223", "99231", "99232", "99233"],
        "23": ["99281", "99282", "99283", "99284", "99285"],
    }

    def __init__(self):
        self._fix_history: List[Dict[str, Any]] = []

    def generate_fixes(
        self,
        claim_data: Dict[str, Any],
        prediction: Dict[str, Any],
        denial_category: Optional[str] = None,
        denial_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate auto-fix suggestions for a claim."""
        fixes: List[AutoFixSuggestion] = []
        category = denial_category or prediction.get("denial_category", "")

        # Run category-specific fix generators
        if category == "modifier" or "modifier" in str(denial_code).lower():
            fixes.extend(self._fix_modifier_issues(claim_data, prediction))

        if category == "authorization" or "auth" in str(denial_code).lower():
            fixes.extend(self._fix_authorization_issues(claim_data))

        if category == "coding" or "coding" in str(denial_code).lower():
            fixes.extend(self._fix_coding_issues(claim_data))

        if category == "eligibility":
            fixes.extend(self._fix_eligibility_issues(claim_data))

        if category == "bundling":
            fixes.extend(self._fix_bundling_issues(claim_data))

        if category == "documentation":
            fixes.extend(self._fix_documentation_issues(claim_data))

        # Always run general validation fixes
        fixes.extend(self._fix_general_issues(claim_data))

        # Deduplicate and sort by priority
        unique_fixes = self._deduplicate_fixes(fixes)
        sorted_fixes = sorted(unique_fixes, key=lambda f: (
            {"critical": 0, "high": 1, "medium": 2, "low": 3}.get(f.priority, 2),
            -f.confidence,
        ))

        # Calculate overall fix confidence
        auto_applicable = [f for f in sorted_fixes if f.auto_applicable]

        result = {
            "claim_id": claim_data.get("claim_id"),
            "total_fixes": len(sorted_fixes),
            "auto_applicable_count": len(auto_applicable),
            "fixes": [f.to_dict() for f in sorted_fixes],
            "corrected_fields": {
                f.field: f.suggested_value for f in auto_applicable
            },
            "fix_confidence": round(
                np.mean([f.confidence for f in sorted_fixes]) if sorted_fixes else 0, 3
            ),
            "recommendation": self._get_overall_recommendation(sorted_fixes),
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

        self._fix_history.append(result)
        return result

    def _fix_modifier_issues(
        self, claim_data: Dict[str, Any], prediction: Dict[str, Any]
    ) -> List[AutoFixSuggestion]:
        """Fix modifier-related denial causes."""
        fixes = []
        cpt_code = claim_data.get("cpt_code", "")
        modifiers = [
            claim_data.get("modifier_1"),
            claim_data.get("modifier_2"),
            claim_data.get("modifier_3"),
            claim_data.get("modifier_4"),
        ]
        existing_modifiers = [m for m in modifiers if m]

        # Check if E/M code needs modifier 25
        if cpt_code.startswith("992") and "25" not in existing_modifiers:
            if claim_data.get("total_charge", 0) > 200:  # Likely multiple services
                fixes.append(AutoFixSuggestion(
                    fix_type="add_modifier",
                    field="modifier_1" if not modifiers[0] else "modifier_2",
                    current_value=None,
                    suggested_value="25",
                    confidence=0.82,
                    reason="E/M service with additional procedures may require modifier 25",
                    priority="high",
                ))

        # Check for missing modifier 59 on bundled codes
        if "59" not in existing_modifiers and "XE" not in existing_modifiers:
            if prediction.get("denial_category") == "bundling":
                fixes.append(AutoFixSuggestion(
                    fix_type="add_modifier",
                    field="modifier_1" if not modifiers[0] else "modifier_2",
                    current_value=None,
                    suggested_value="59",
                    confidence=0.78,
                    reason="Bundled procedure may need modifier 59 or XE/XS/XP/XU",
                    priority="high",
                ))

        return fixes

    def _fix_authorization_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """Fix authorization-related denial causes."""
        fixes = []
        auth_number = claim_data.get("authorization_number")

        if not auth_number or auth_number == "None":
            fixes.append(AutoFixSuggestion(
                fix_type="add_field",
                field="authorization_number",
                current_value=None,
                suggested_value="[REQUIRED - Obtain from payer]",
                confidence=0.9,
                reason="Prior authorization number is missing — required by payer",
                priority="critical",
            ))

        # Check if auth might be expired
        auth_date = claim_data.get("authorization_date")
        service_date = claim_data.get("service_date")
        if auth_date and service_date:
            try:
                auth_dt = datetime.fromisoformat(str(auth_date))
                svc_dt = datetime.fromisoformat(str(service_date))
                if (svc_dt - auth_dt).days > 90:
                    fixes.append(AutoFixSuggestion(
                        fix_type="flag",
                        field="authorization_number",
                        current_value=auth_number,
                        suggested_value="[RENEW - May be expired]",
                        confidence=0.85,
                        reason="Authorization may be expired (>90 days since issue)",
                        priority="high",
                    ))
            except (ValueError, TypeError):
                pass

        return fixes

    def _fix_coding_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """Fix coding-related denial causes."""
        fixes = []
        icd_code = claim_data.get("primary_icd10", "")
        cpt_code = claim_data.get("cpt_code", "")

        # Check ICD-10 specificity
        clean_icd = icd_code.replace(".", "")
        if len(clean_icd) < 4 and clean_icd:
            fixes.append(AutoFixSuggestion(
                fix_type="update_field",
                field="primary_icd10",
                current_value=icd_code,
                suggested_value=f"{icd_code}[NEED MORE SPECIFIC CODE]",
                confidence=0.88,
                reason=f"ICD-10 code '{icd_code}' lacks specificity — needs at least 4 characters",
                priority="high",
            ))

        # Check for unspecified codes that may cause denials
        if icd_code.endswith("9") or icd_code.endswith(".9"):
            fixes.append(AutoFixSuggestion(
                fix_type="update_field",
                field="primary_icd10",
                current_value=icd_code,
                suggested_value=f"[SPECIFY - {icd_code} is unspecified]",
                confidence=0.75,
                reason="Unspecified ICD-10 codes ending in .9 often trigger denials",
                priority="medium",
            ))

        # Place of service validation
        pos = claim_data.get("place_of_service", "")
        if pos in self.POS_CPT_RULES:
            valid_cpts = self.POS_CPT_RULES[pos]
            if cpt_code and not any(cpt_code.startswith(v[:4]) for v in valid_cpts):
                fixes.append(AutoFixSuggestion(
                    fix_type="flag",
                    field="place_of_service",
                    current_value=pos,
                    suggested_value=f"[VERIFY POS {pos} matches CPT {cpt_code}]",
                    confidence=0.7,
                    reason=f"CPT {cpt_code} may not be appropriate for place of service {pos}",
                    priority="medium",
                ))

        return fixes

    def _fix_eligibility_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """Fix eligibility-related denial causes."""
        fixes = []

        if not claim_data.get("subscriber_id"):
            fixes.append(AutoFixSuggestion(
                fix_type="add_field",
                field="subscriber_id",
                current_value=None,
                suggested_value="[REQUIRED]",
                confidence=0.95,
                reason="Subscriber ID is missing — required for eligibility verification",
                priority="critical",
            ))

        if not claim_data.get("group_number"):
            fixes.append(AutoFixSuggestion(
                fix_type="add_field",
                field="group_number",
                current_value=None,
                suggested_value="[VERIFY WITH PATIENT]",
                confidence=0.8,
                reason="Group number missing — may cause eligibility denial",
                priority="high",
            ))

        return fixes

    def _fix_bundling_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """Fix bundling/NCCI-related denial causes."""
        fixes = []
        cpt_code = claim_data.get("cpt_code", "")

        # Suggest unbundling modifiers
        fixes.append(AutoFixSuggestion(
            fix_type="add_modifier",
            field="modifier_1",
            current_value=claim_data.get("modifier_1"),
            suggested_value="59",
            confidence=0.72,
            reason=f"CPT {cpt_code} may be bundled — consider modifier 59 if distinct service",
            priority="high",
        ))

        # Suggest separate claim submission
        fixes.append(AutoFixSuggestion(
            fix_type="workflow",
            field="submission_strategy",
            current_value="single_claim",
            suggested_value="separate_claims",
            confidence=0.65,
            reason="Consider submitting bundled services on separate claims with distinct dates",
            priority="medium",
        ))

        return fixes

    def _fix_documentation_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """Fix documentation-related denial causes."""
        fixes = []

        fixes.append(AutoFixSuggestion(
            fix_type="workflow",
            field="documentation",
            current_value="missing",
            suggested_value="[ATTACH: Clinical notes, medical necessity letter]",
            confidence=0.85,
            reason="Documentation insufficient — attach clinical notes and medical necessity justification",
            priority="critical",
        ))

        if claim_data.get("billed_amount", 0) > 5000:
            fixes.append(AutoFixSuggestion(
                fix_type="workflow",
                field="documentation",
                current_value=None,
                suggested_value="[ATTACH: Operative report, detailed procedure notes]",
                confidence=0.8,
                reason="High-value claim requires detailed operative/procedure documentation",
                priority="high",
            ))

        return fixes

    def _fix_general_issues(self, claim_data: Dict[str, Any]) -> List[AutoFixSuggestion]:
        """General validation fixes applicable to all claims."""
        fixes = []

        # NPI validation
        npi = claim_data.get("provider_npi", "")
        if npi and len(str(npi)) != 10:
            fixes.append(AutoFixSuggestion(
                fix_type="update_field",
                field="provider_npi",
                current_value=npi,
                suggested_value="[INVALID - Must be 10 digits]",
                confidence=0.95,
                reason="NPI must be exactly 10 digits",
                priority="critical",
            ))

        # Patient DOB check
        if not claim_data.get("patient_dob"):
            fixes.append(AutoFixSuggestion(
                fix_type="add_field",
                field="patient_dob",
                current_value=None,
                suggested_value="[REQUIRED]",
                confidence=0.9,
                reason="Patient date of birth is required for claim processing",
                priority="high",
            ))

        return fixes

    def _deduplicate_fixes(self, fixes: List[AutoFixSuggestion]) -> List[AutoFixSuggestion]:
        """Remove duplicate fix suggestions."""
        seen = set()
        unique = []
        for fix in fixes:
            key = (fix.fix_type, fix.field, str(fix.suggested_value))
            if key not in seen:
                seen.add(key)
                unique.append(fix)
        return unique

    def _get_overall_recommendation(self, fixes: List[AutoFixSuggestion]) -> str:
        """Generate overall recommendation based on fixes."""
        if not fixes:
            return "No issues detected — claim appears ready for submission."

        critical = sum(1 for f in fixes if f.priority == "critical")
        high = sum(1 for f in fixes if f.priority == "high")
        auto = sum(1 for f in fixes if f.auto_applicable)

        if critical > 0:
            return f"HOLD SUBMISSION: {critical} critical issue(s) require immediate attention."
        elif high > 0:
            return f"REVIEW BEFORE SUBMISSION: {high} high-priority fix(es) recommended."
        elif auto > 0:
            return f"Auto-fixable: {auto} correction(s) can be applied automatically."
        else:
            return f"{len(fixes)} minor suggestion(s) — claim can proceed with review."

    def get_fix_stats(self) -> Dict[str, Any]:
        """Get statistics on fix generation."""
        if not self._fix_history:
            return {"total_claims_fixed": 0}

        total_fixes = sum(r["total_fixes"] for r in self._fix_history)
        auto_fixes = sum(r["auto_applicable_count"] for r in self._fix_history)

        return {
            "total_claims_analyzed": len(self._fix_history),
            "total_fixes_generated": total_fixes,
            "auto_applicable_fixes": auto_fixes,
            "avg_fixes_per_claim": round(total_fixes / len(self._fix_history), 2),
            "auto_fix_rate": round(auto_fixes / max(total_fixes, 1) * 100, 1),
        }


# Need numpy for mean calculation
try:
    import numpy as np
except ImportError:
    class _NpFallback:
        @staticmethod
        def mean(arr):
            return sum(arr) / len(arr) if arr else 0
    np = _NpFallback()

# Singleton
auto_fix_engine = AutoFixEngine()
