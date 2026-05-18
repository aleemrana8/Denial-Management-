"""
Multi-Agent AI System — orchestrates specialized AI agents for complex 
claim analysis workflows using a graph-based execution model.

Agents:
1. Validator Agent — validates claim data integrity
2. Predictor Agent — runs ML denial prediction
3. Coder Agent — analyzes coding accuracy
4. Payer Agent — applies payer-specific intelligence
5. Fix Agent — generates auto-fix suggestions
6. Copilot Agent — generates human-readable explanations
7. Workflow Agent — determines next actions
"""
import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class AgentRole(str, Enum):
    VALIDATOR = "validator"
    PREDICTOR = "predictor"
    CODER = "coder"
    PAYER = "payer"
    FIX = "fix"
    COPILOT = "copilot"
    WORKFLOW = "workflow"
    ORCHESTRATOR = "orchestrator"


class AgentStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class AgentMessage:
    """Message passed between agents."""
    sender: AgentRole
    content: Dict[str, Any]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentState:
    """Shared state across agent graph execution."""
    claim_data: Dict[str, Any]
    messages: List[AgentMessage] = field(default_factory=list)
    validation_result: Optional[Dict[str, Any]] = None
    prediction_result: Optional[Dict[str, Any]] = None
    coding_analysis: Optional[Dict[str, Any]] = None
    payer_intelligence: Optional[Dict[str, Any]] = None
    auto_fixes: Optional[Dict[str, Any]] = None
    copilot_explanation: Optional[Dict[str, Any]] = None
    workflow_decision: Optional[Dict[str, Any]] = None
    errors: List[Dict[str, Any]] = field(default_factory=list)
    agent_statuses: Dict[str, AgentStatus] = field(default_factory=dict)
    execution_time_ms: int = 0


class BaseAgent:
    """Base class for all agents."""

    role: AgentRole = AgentRole.ORCHESTRATOR

    async def execute(self, state: AgentState) -> AgentState:
        raise NotImplementedError

    def _emit_message(self, state: AgentState, content: Dict[str, Any]):
        state.messages.append(AgentMessage(sender=self.role, content=content))


class ValidatorAgent(BaseAgent):
    """Validates claim data completeness and integrity."""

    role = AgentRole.VALIDATOR

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            from app.services.validation_engine import ClaimValidationEngine
            engine = ClaimValidationEngine()
            result = engine.validate_claim(state.claim_data)
            state.validation_result = result
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "validation_complete",
                "is_valid": result.get("is_valid", False),
                "error_count": len(result.get("errors", [])),
                "warning_count": len(result.get("warnings", [])),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
            logger.error(f"ValidatorAgent failed: {e}")
        return state


class PredictorAgent(BaseAgent):
    """Runs ML prediction pipeline (parent → child → sub-child)."""

    role = AgentRole.PREDICTOR

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            from app.ml.inference import predictor
            result = await predictor.predict(state.claim_data)
            state.prediction_result = result
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "prediction_complete",
                "outcome": result.get("predicted_outcome"),
                "denial_probability": result.get("denial_probability"),
                "denial_category": result.get("denial_category"),
                "denial_code": result.get("denial_code"),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
            logger.error(f"PredictorAgent failed: {e}")
        return state


class CoderAgent(BaseAgent):
    """Analyzes coding accuracy and suggests corrections."""

    role = AgentRole.CODER

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            claim = state.claim_data
            analysis = {
                "icd10_valid": self._validate_icd10(claim.get("primary_icd10", "")),
                "cpt_valid": self._validate_cpt(claim.get("cpt_code", "")),
                "modifier_appropriate": self._check_modifiers(claim),
                "pos_cpt_match": self._check_pos_cpt(claim),
                "coding_risk_score": 0.0,
                "suggestions": [],
            }

            # Calculate coding risk
            risks = []
            if not analysis["icd10_valid"]:
                risks.append(0.3)
                analysis["suggestions"].append("ICD-10 code format appears invalid")
            if not analysis["cpt_valid"]:
                risks.append(0.3)
                analysis["suggestions"].append("CPT code format appears invalid")
            if not analysis["modifier_appropriate"]:
                risks.append(0.2)
                analysis["suggestions"].append("Modifier usage may be incorrect")
            if not analysis["pos_cpt_match"]:
                risks.append(0.2)
                analysis["suggestions"].append("Place of service may not match CPT code")

            analysis["coding_risk_score"] = round(sum(risks), 3)
            state.coding_analysis = analysis
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "coding_analysis_complete",
                "risk_score": analysis["coding_risk_score"],
                "issues_found": len(analysis["suggestions"]),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
        return state

    def _validate_icd10(self, code: str) -> bool:
        if not code:
            return False
        import re
        return bool(re.match(r'^[A-Z]\d{2}\.?\d{0,4}[A-Z]?$', code, re.IGNORECASE))

    def _validate_cpt(self, code: str) -> bool:
        if not code:
            return False
        return len(code) == 5 and code.isdigit()

    def _check_modifiers(self, claim: Dict) -> bool:
        mod = claim.get("modifier_1", "")
        if not mod:
            return True  # No modifier is fine
        valid_mods = {"25", "26", "50", "51", "52", "59", "76", "77", "XE", "XS", "XP", "XU"}
        return mod in valid_mods

    def _check_pos_cpt(self, claim: Dict) -> bool:
        return True  # Simplified — real impl would check NCCI rules


class PayerAgent(BaseAgent):
    """Applies payer-specific intelligence and rules."""

    role = AgentRole.PAYER

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            from app.services.payer_intelligence import payer_intelligence
            payer_id = state.claim_data.get("payer_id", "")

            if payer_id:
                # Note: This would need a DB session in production
                behavior = {
                    "payer_id": payer_id,
                    "risk_level": "medium",
                    "known_rules": [],
                    "recommendation": "Standard submission — monitor for response",
                }
                state.payer_intelligence = behavior
                state.agent_statuses[self.role] = AgentStatus.COMPLETED
            else:
                state.agent_statuses[self.role] = AgentStatus.SKIPPED

            self._emit_message(state, {
                "action": "payer_analysis_complete",
                "payer_id": payer_id,
                "risk_level": state.payer_intelligence.get("risk_level") if state.payer_intelligence else None,
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
        return state


class FixAgent(BaseAgent):
    """Generates auto-fix suggestions based on all agent findings."""

    role = AgentRole.FIX

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            from app.services.auto_fix_engine import auto_fix_engine

            prediction = state.prediction_result or {}
            denial_category = prediction.get("denial_category")
            denial_code = prediction.get("denial_code")

            fixes = auto_fix_engine.generate_fixes(
                claim_data=state.claim_data,
                prediction=prediction,
                denial_category=denial_category,
                denial_code=denial_code,
            )
            state.auto_fixes = fixes
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "fixes_generated",
                "total_fixes": fixes.get("total_fixes", 0),
                "auto_applicable": fixes.get("auto_applicable_count", 0),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
        return state


class CopilotAgent(BaseAgent):
    """Generates human-readable explanations and guidance."""

    role = AgentRole.COPILOT

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            explanation = self._generate_explanation(state)
            state.copilot_explanation = explanation
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "explanation_generated",
                "summary_length": len(explanation.get("summary", "")),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
        return state

    def _generate_explanation(self, state: AgentState) -> Dict[str, Any]:
        """Generate comprehensive explanation from all agent outputs."""
        prediction = state.prediction_result or {}
        validation = state.validation_result or {}
        fixes = state.auto_fixes or {}

        outcome = prediction.get("predicted_outcome", "unknown")
        prob = prediction.get("denial_probability", 0)
        category = prediction.get("denial_category", "unknown")

        # Build narrative
        if outcome == "deny" and prob > 0.7:
            summary = (
                f"HIGH RISK: This claim has a {prob*100:.0f}% probability of denial "
                f"due to {category}. {fixes.get('total_fixes', 0)} corrective actions identified."
            )
            urgency = "critical"
        elif outcome == "deny":
            summary = (
                f"MODERATE RISK: Denial probability is {prob*100:.0f}% "
                f"({category}). Review recommended before submission."
            )
            urgency = "high"
        else:
            summary = "LOW RISK: Claim appears ready for submission with minor suggestions."
            urgency = "low"

        # Compile action items
        actions = []
        if fixes.get("fixes"):
            for fix in fixes["fixes"][:5]:
                actions.append({
                    "action": fix.get("reason", ""),
                    "field": fix.get("field"),
                    "priority": fix.get("priority"),
                })

        return {
            "summary": summary,
            "urgency": urgency,
            "denial_probability": prob,
            "denial_category": category,
            "validation_passed": validation.get("is_valid", True),
            "action_items": actions,
            "recommendation": fixes.get("recommendation", "Submit as-is"),
        }


class WorkflowAgent(BaseAgent):
    """Determines the optimal workflow action based on agent results."""

    role = AgentRole.WORKFLOW

    async def execute(self, state: AgentState) -> AgentState:
        state.agent_statuses[self.role] = AgentStatus.RUNNING
        try:
            decision = self._decide_workflow(state)
            state.workflow_decision = decision
            state.agent_statuses[self.role] = AgentStatus.COMPLETED
            self._emit_message(state, {
                "action": "workflow_decided",
                "decision": decision.get("action"),
            })
        except Exception as e:
            state.agent_statuses[self.role] = AgentStatus.FAILED
            state.errors.append({"agent": self.role, "error": str(e)})
        return state

    def _decide_workflow(self, state: AgentState) -> Dict[str, Any]:
        """Decide next workflow action based on all analysis."""
        prediction = state.prediction_result or {}
        validation = state.validation_result or {}
        fixes = state.auto_fixes or {}

        prob = prediction.get("denial_probability", 0)
        is_valid = validation.get("is_valid", True)
        auto_fixable = fixes.get("auto_applicable_count", 0)
        total_fixes = fixes.get("total_fixes", 0)

        # Decision logic
        if not is_valid:
            return {
                "action": "hold",
                "reason": "Claim validation failed — must fix errors before submission",
                "requires_human_review": True,
                "auto_actions": [],
                "priority": "critical",
            }
        elif prob > 0.8:
            if auto_fixable > 0:
                return {
                    "action": "auto_fix_and_review",
                    "reason": f"High denial risk ({prob*100:.0f}%) — {auto_fixable} auto-fixes available",
                    "requires_human_review": True,
                    "auto_actions": ["apply_fixes", "flag_for_review"],
                    "priority": "high",
                }
            else:
                return {
                    "action": "escalate",
                    "reason": f"High denial risk ({prob*100:.0f}%) — needs manual intervention",
                    "requires_human_review": True,
                    "auto_actions": ["flag_for_review", "notify_supervisor"],
                    "priority": "critical",
                }
        elif prob > 0.5:
            return {
                "action": "review",
                "reason": f"Moderate denial risk ({prob*100:.0f}%) — review recommended",
                "requires_human_review": True,
                "auto_actions": ["apply_fixes"] if auto_fixable > 0 else [],
                "priority": "medium",
            }
        else:
            if auto_fixable > 0:
                return {
                    "action": "auto_fix_and_submit",
                    "reason": "Low risk — applying fixes and submitting",
                    "requires_human_review": False,
                    "auto_actions": ["apply_fixes", "submit"],
                    "priority": "low",
                }
            return {
                "action": "submit",
                "reason": "Low denial risk — ready for submission",
                "requires_human_review": False,
                "auto_actions": ["submit"],
                "priority": "low",
            }


class AgentOrchestrator:
    """
    Orchestrates multi-agent execution in a DAG pattern.
    
    Execution Graph:
    
    [Validator] ──→ [Predictor] ──→ [Coder] ──→ [Payer] ──→ [Fix] ──→ [Copilot] ──→ [Workflow]
         │              │              │            │           │           │              │
         └──────────────┴──────────────┴────────────┴───────────┴───────────┴──────────────┘
                                              ↓
                                       [Final Output]
    """

    def __init__(self):
        self.agents = {
            AgentRole.VALIDATOR: ValidatorAgent(),
            AgentRole.PREDICTOR: PredictorAgent(),
            AgentRole.CODER: CoderAgent(),
            AgentRole.PAYER: PayerAgent(),
            AgentRole.FIX: FixAgent(),
            AgentRole.COPILOT: CopilotAgent(),
            AgentRole.WORKFLOW: WorkflowAgent(),
        }
        self._execution_count = 0

    async def process_claim(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        """Process a claim through the full agent pipeline."""
        import time
        start = time.time()
        self._execution_count += 1

        state = AgentState(claim_data=claim_data)

        # Execute agents in order (DAG linearized)
        execution_order = [
            AgentRole.VALIDATOR,
            AgentRole.PREDICTOR,
            AgentRole.CODER,
            AgentRole.PAYER,
            AgentRole.FIX,
            AgentRole.COPILOT,
            AgentRole.WORKFLOW,
        ]

        for role in execution_order:
            agent = self.agents[role]
            state = await agent.execute(state)

            # Short-circuit on critical validation failure
            if role == AgentRole.VALIDATOR and state.validation_result:
                if not state.validation_result.get("is_valid", True):
                    critical_errors = [
                        e for e in state.validation_result.get("errors", [])
                        if e.get("severity") == "critical"
                    ]
                    if len(critical_errors) > 3:
                        # Skip prediction for severely invalid claims
                        logger.warning("Claim too invalid for prediction — skipping ML agents")
                        state.agent_statuses[AgentRole.PREDICTOR] = AgentStatus.SKIPPED

        state.execution_time_ms = int((time.time() - start) * 1000)

        return self._compile_output(state)

    def _compile_output(self, state: AgentState) -> Dict[str, Any]:
        """Compile all agent outputs into final response."""
        return {
            "claim_id": state.claim_data.get("claim_id"),
            "execution_time_ms": state.execution_time_ms,
            "agent_statuses": {k.value: v.value for k, v in state.agent_statuses.items()},
            "validation": state.validation_result,
            "prediction": state.prediction_result,
            "coding_analysis": state.coding_analysis,
            "payer_intelligence": state.payer_intelligence,
            "auto_fixes": state.auto_fixes,
            "explanation": state.copilot_explanation,
            "workflow_decision": state.workflow_decision,
            "messages": [
                {
                    "agent": m.sender.value,
                    "content": m.content,
                    "timestamp": m.timestamp.isoformat(),
                }
                for m in state.messages
            ],
            "errors": state.errors,
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }

    async def process_batch(self, claims: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Process multiple claims through the agent pipeline."""
        results = []
        for claim in claims:
            result = await self.process_claim(claim)
            results.append(result)

        # Aggregate statistics
        total = len(results)
        denied = sum(1 for r in results if r.get("prediction", {}).get("predicted_outcome") == "deny")
        auto_fixable = sum(1 for r in results if (r.get("auto_fixes", {}).get("auto_applicable_count", 0) > 0))

        return {
            "total_claims": total,
            "predicted_denials": denied,
            "auto_fixable": auto_fixable,
            "denial_rate": round(denied / max(total, 1) * 100, 1),
            "avg_execution_time_ms": round(
                sum(r["execution_time_ms"] for r in results) / max(total, 1), 1
            ),
            "results": results,
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get orchestrator execution statistics."""
        return {
            "total_executions": self._execution_count,
            "agents_available": list(self.agents.keys()),
        }


# Singleton
agent_orchestrator = AgentOrchestrator()
