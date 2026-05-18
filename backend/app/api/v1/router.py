"""API v1 Router — aggregates all endpoint modules."""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth, claims, predictions, dashboard, edi, health,
    denials, practices, notifications, ai_suggestions,
    admin, validation, reports, payer_intelligence,
    revenue, autofix, tenants, workflow, mlops,
    explainability,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(claims.router, prefix="/claims", tags=["Claims"])
api_router.include_router(predictions.router, prefix="/predictions", tags=["Predictions"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(edi.router, prefix="/edi", tags=["EDI Parsing"])
api_router.include_router(health.router, prefix="/system", tags=["System"])
api_router.include_router(denials.router, prefix="/denials", tags=["Denial Management"])
api_router.include_router(practices.router, prefix="/practices", tags=["Practice Management"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["Notifications"])
api_router.include_router(ai_suggestions.router, prefix="/ai-suggestions", tags=["AI Suggestions"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin & Models"])
api_router.include_router(validation.router, prefix="/validation", tags=["Claim Validation"])
api_router.include_router(reports.router, prefix="/reports", tags=["Reports & Exports"])
api_router.include_router(payer_intelligence.router, prefix="/payer-intelligence", tags=["Payer Intelligence"])
api_router.include_router(revenue.router, prefix="/revenue", tags=["Revenue & Forecasting"])
api_router.include_router(autofix.router, prefix="/ai", tags=["Auto-Fix & Multi-Agent"])
api_router.include_router(tenants.router, prefix="/tenants", tags=["Tenant Management"])
api_router.include_router(workflow.router, prefix="/workflow", tags=["Workflow Automation"])
api_router.include_router(mlops.router, prefix="/mlops", tags=["MLOps & Retraining"])
api_router.include_router(explainability.router, prefix="/explainability", tags=["Explainability"])
