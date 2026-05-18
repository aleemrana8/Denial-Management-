"""Workflow automation endpoints — task routing, SLA tracking, escalation."""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.security import get_current_user, require_role
from app.db.models.user import User
from app.services.workflow_engine import workflow_engine, WorkflowAction, Priority

logger = logging.getLogger(__name__)
router = APIRouter()


class ClaimWorkflowInput(BaseModel):
    claim_id: str
    denial_probability: float = 0.0
    billed_amount: float = 0.0
    authorization_number: str = ""
    auto_fix_confidence: float = 0.0
    denial_count: int = 0
    days_in_ar: int = 0
    payer_id: str = ""


class BatchWorkflowInput(BaseModel):
    claims: List[ClaimWorkflowInput]


class WorkflowRuleInput(BaseModel):
    rule_id: str
    name: str
    condition: dict
    action: str
    priority: str = "medium"
    assign_to_role: Optional[str] = None
    sla_hours: int = 24


@router.post("/evaluate")
async def evaluate_claim_workflow(
    req: ClaimWorkflowInput,
    _: User = Depends(get_current_user),
):
    """Evaluate a single claim through the workflow engine."""
    tasks = workflow_engine.evaluate_claim(req.model_dump())
    return {
        "claim_id": req.claim_id,
        "tasks_generated": len(tasks),
        "tasks": [
            {
                "task_id": t.task_id,
                "action": t.action.value,
                "priority": t.priority.value,
                "assigned_role": t.assigned_role,
                "reason": t.reason,
                "sla_deadline": t.sla_deadline.isoformat() if t.sla_deadline else None,
            }
            for t in tasks
        ],
    }


@router.post("/evaluate-batch")
async def evaluate_batch_workflow(
    req: BatchWorkflowInput,
    _: User = Depends(get_current_user),
):
    """Evaluate a batch of claims through the workflow engine."""
    claims_data = [c.model_dump() for c in req.claims]
    results = workflow_engine.evaluate_batch(claims_data)
    return {
        "total_claims": len(claims_data),
        "total_tasks": sum(len(tasks) for tasks in results.values()),
        "results": {
            claim_id: [
                {"task_id": t.task_id, "action": t.action.value, "priority": t.priority.value}
                for t in tasks
            ]
            for claim_id, tasks in results.items()
        },
    }


@router.get("/queue")
async def get_workflow_queue(
    role: Optional[str] = None,
    status: str = "pending",
    _: User = Depends(get_current_user),
):
    """Get the current workflow task queue."""
    tasks = workflow_engine.get_queue(role=role, status=status)
    return {
        "total": len(tasks),
        "tasks": [
            {
                "task_id": t.task_id,
                "claim_id": t.claim_id,
                "action": t.action.value,
                "priority": t.priority.value,
                "assigned_role": t.assigned_role,
                "reason": t.reason,
                "sla_deadline": t.sla_deadline.isoformat() if t.sla_deadline else None,
                "created_at": t.created_at.isoformat(),
                "status": t.status,
            }
            for t in tasks
        ],
    }


@router.post("/tasks/{task_id}/complete")
async def complete_task(
    task_id: str,
    _: User = Depends(get_current_user),
):
    """Mark a workflow task as completed."""
    task = workflow_engine.complete_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"task_id": task_id, "status": "completed"}


@router.post("/tasks/{task_id}/escalate")
async def escalate_task(
    task_id: str,
    _: User = Depends(get_current_user),
):
    """Escalate a workflow task to the next level."""
    task = workflow_engine.escalate_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return {
        "task_id": task_id,
        "escalated_to": task.assigned_role,
        "new_priority": task.priority.value,
        "new_sla": task.sla_deadline.isoformat() if task.sla_deadline else None,
    }


@router.get("/sla-report")
async def get_sla_report(
    _: User = Depends(get_current_user),
):
    """Get SLA compliance report."""
    return workflow_engine.get_sla_report()


@router.post("/rules")
async def add_workflow_rule(
    req: WorkflowRuleInput,
    _: User = Depends(require_role("admin")),
):
    """Add a custom workflow rule (admin only)."""
    from app.services.workflow_engine import WorkflowRule
    rule = WorkflowRule(
        rule_id=req.rule_id,
        name=req.name,
        condition=req.condition,
        action=WorkflowAction(req.action),
        priority=Priority(req.priority),
        assign_to_role=req.assign_to_role,
        sla_hours=req.sla_hours,
    )
    workflow_engine.add_rule(rule)
    return {"status": "created", "rule_id": req.rule_id}
