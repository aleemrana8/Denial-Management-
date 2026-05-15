"""
GPT-4 Suggestion Engine with LangChain
Converts denial predictions into actionable, human-readable recommendations.
"""
import logging
from typing import Dict, Any, List, Optional

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from pydantic import BaseModel, Field

from app.core.config import settings

logger = logging.getLogger(__name__)


class DenialRecommendation(BaseModel):
    summary: str = Field(description="One-line summary of the denial prediction")
    root_cause: str = Field(description="Likely root cause of the predicted denial")
    corrective_actions: List[str] = Field(description="Ordered list of corrective actions")
    resubmission_notes: str = Field(description="Specific instructions for resubmission")
    prevention_tips: List[str] = Field(description="Tips to prevent similar denials")
    urgency: str = Field(description="low, medium, high, or critical")
    estimated_recovery_chance: str = Field(description="Percentage likelihood of recovery on resubmission")


DENIAL_SUGGESTION_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert healthcare Revenue Cycle Management (RCM) advisor.
Analyze the claim denial prediction and provide actionable recommendations.
Be specific, concise, and reference actual claim data provided.
Focus on practical steps that billing staff can immediately execute.
Always consider HIPAA compliance in your recommendations."""),
    ("human", """Analyze this claim denial prediction and provide corrective recommendations:

**Claim Details:**
- Claim ID: {claim_id}
- CPT Code: {cpt_code}
- ICD-10: {primary_icd10}
- Provider NPI: {provider_npi}
- Payer: {payer_name} ({payer_id})
- Billed Amount: ${billed_amount}
- Place of Service: {place_of_service}
- Modifiers: {modifiers}
- Authorization: {authorization_number}

**ML Prediction:**
- Predicted Outcome: {predicted_outcome}
- Denial Probability: {denial_probability}%
- Denial Category: {denial_category}
- Predicted Denial Code: {denial_code}
- Confidence: {confidence}%

**Risk Factors:**
{risk_factors}

**Rule Violations:**
{rule_flags}

{format_instructions}"""),
])

BATCH_SUMMARY_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a healthcare RCM analytics expert.
Provide executive-level summaries of batch claim analysis results.
Focus on patterns, trends, and actionable insights."""),
    ("human", """Summarize these batch claim analysis results:

Total Claims: {total_claims}
Predicted Denials: {denied_count} ({denial_rate}%)
Top Denial Categories: {top_categories}
Top Denial Codes: {top_codes}
Total Revenue at Risk: ${revenue_at_risk}
Critical Priority Claims: {critical_count}

Provide:
1. Executive summary (2-3 sentences)
2. Top 3 systemic issues identified
3. Recommended process improvements
4. Expected revenue impact of improvements"""),
])


class GPTSuggestionEngine:
    """Generates AI-powered recommendations for denial prevention."""

    def __init__(self):
        self.llm = ChatOpenAI(
            model=settings.GPT_MODEL,
            temperature=settings.GPT_TEMPERATURE,
            max_tokens=settings.GPT_MAX_TOKENS,
            api_key=settings.OPENAI_API_KEY,
        )
        self.parser = PydanticOutputParser(pydantic_object=DenialRecommendation)
        self.suggestion_chain = DENIAL_SUGGESTION_PROMPT | self.llm | StrOutputParser()

    async def generate_recommendation(
        self,
        claim_data: Dict[str, Any],
        prediction: Dict[str, Any],
        ptl_result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Generate GPT-4 recommendation for a single claim."""
        try:
            risk_factors_str = ""
            if ptl_result and ptl_result.get("risk_factors"):
                risk_factors_str = "\n".join(
                    f"- {rf['factor']}: {rf['value']} (Impact: {rf['impact']})"
                    for rf in ptl_result["risk_factors"]
                )

            rule_flags_str = ", ".join(claim_data.get("rule_flags", [])) or "None"
            modifiers = ", ".join(
                filter(None, [
                    claim_data.get("modifier_1"),
                    claim_data.get("modifier_2"),
                    claim_data.get("modifier_3"),
                    claim_data.get("modifier_4"),
                ])
            ) or "None"

            response = await self.suggestion_chain.ainvoke({
                "claim_id": claim_data.get("claim_id", "N/A"),
                "cpt_code": claim_data.get("cpt_code", "N/A"),
                "primary_icd10": claim_data.get("primary_icd10", "N/A"),
                "provider_npi": claim_data.get("provider_npi", "N/A"),
                "payer_name": claim_data.get("payer_name", "N/A"),
                "payer_id": claim_data.get("payer_id", "N/A"),
                "billed_amount": claim_data.get("billed_amount", 0),
                "place_of_service": claim_data.get("place_of_service", "N/A"),
                "modifiers": modifiers,
                "authorization_number": claim_data.get("authorization_number", "None"),
                "predicted_outcome": prediction.get("predicted_outcome", "unknown"),
                "denial_probability": round(prediction.get("denial_probability", 0) * 100, 1),
                "denial_category": prediction.get("denial_category", "N/A"),
                "denial_code": prediction.get("denial_code", "N/A"),
                "confidence": round(prediction.get("confidence", 0) * 100, 1),
                "risk_factors": risk_factors_str or "None identified",
                "rule_flags": rule_flags_str,
                "format_instructions": self.parser.get_format_instructions(),
            })

            try:
                parsed = self.parser.parse(response)
                return parsed.model_dump()
            except Exception:
                return {
                    "summary": response[:500],
                    "root_cause": "See full analysis",
                    "corrective_actions": [response],
                    "resubmission_notes": "",
                    "prevention_tips": [],
                    "urgency": prediction.get("denial_category", "medium"),
                    "estimated_recovery_chance": "N/A",
                }

        except Exception as e:
            logger.error(f"GPT suggestion failed: {e}")
            return self._fallback_recommendation(claim_data, prediction)

    async def generate_batch_summary(
        self,
        total_claims: int,
        denied_count: int,
        top_categories: Dict[str, int],
        top_codes: Dict[str, int],
        revenue_at_risk: float,
        critical_count: int,
    ) -> Dict[str, Any]:
        """Generate executive summary for batch analysis."""
        try:
            chain = BATCH_SUMMARY_PROMPT | self.llm | StrOutputParser()
            response = await chain.ainvoke({
                "total_claims": total_claims,
                "denied_count": denied_count,
                "denial_rate": round(denied_count / max(total_claims, 1) * 100, 1),
                "top_categories": str(top_categories),
                "top_codes": str(top_codes),
                "revenue_at_risk": round(revenue_at_risk, 2),
                "critical_count": critical_count,
            })
            return {"summary": response}
        except Exception as e:
            logger.error(f"Batch summary failed: {e}")
            return {"summary": f"Analyzed {total_claims} claims. {denied_count} predicted denials. ${revenue_at_risk:,.2f} revenue at risk."}

    def _fallback_recommendation(self, claim_data: Dict, prediction: Dict) -> Dict[str, Any]:
        """Rule-based fallback when GPT is unavailable."""
        category = prediction.get("denial_category", "unknown")
        actions = {
            "authorization": [
                "Verify prior authorization was obtained before service date",
                "Check authorization number matches the payer records",
                "Confirm CPT code is covered under the authorization",
            ],
            "modifier": [
                "Review modifier requirements for the CPT code",
                "Add appropriate modifier (25, 59, 76, etc.)",
                "Verify modifier-diagnosis code linkage",
            ],
            "eligibility": [
                "Verify patient eligibility on the date of service",
                "Check subscriber ID and group number accuracy",
                "Confirm the plan covers the service rendered",
            ],
            "documentation": [
                "Ensure all required clinical documentation is attached",
                "Verify medical records support medical necessity",
                "Check that provider notes are complete and signed",
            ],
            "timely_filing": [
                "Submit claim immediately — filing deadline approaching",
                "Check payer-specific timely filing limits",
                "Prepare appeal with proof of timely submission if needed",
            ],
            "medical_necessity": [
                "Review diagnosis-procedure code medical necessity",
                "Attach supporting clinical documentation",
                "Consider peer-to-peer review if available",
            ],
        }

        return {
            "summary": f"Predicted {category} denial for claim {claim_data.get('claim_id', 'N/A')}",
            "root_cause": f"Likely {category}-related issue",
            "corrective_actions": actions.get(category, ["Review claim details manually"]),
            "resubmission_notes": "Address identified issues before resubmission",
            "prevention_tips": ["Implement pre-submission checks for this denial type"],
            "urgency": "high" if prediction.get("denial_probability", 0) > 0.7 else "medium",
            "estimated_recovery_chance": "70-85% with corrections",
        }


# Module singleton
gpt_engine = GPTSuggestionEngine()
