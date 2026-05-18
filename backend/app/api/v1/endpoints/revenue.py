"""Revenue Forecasting & Analytics API — revenue predictions, FTPR, AR aging, risk assessment."""
import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.db.models.user import User
from app.core.security import require_permission
from app.services.revenue_forecast import revenue_forecast_engine

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/forecast")
async def revenue_forecast(
    horizon_days: int = Query(90, ge=30, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get revenue forecast for specified horizon."""
    return await revenue_forecast_engine.forecast_revenue(db, horizon_days)


@router.get("/ftpr")
async def ftpr_prediction(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get First-Time Pass Rate prediction and trends."""
    return await revenue_forecast_engine.predict_ftpr(db)


@router.get("/ar-aging-prediction")
async def ar_aging_prediction(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get AR aging trajectory and collection probability prediction."""
    return await revenue_forecast_engine.predict_ar_aging(db)


@router.get("/risk-assessment")
async def revenue_risk_assessment(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("read:dashboard")),
):
    """Get comprehensive revenue risk assessment."""
    return await revenue_forecast_engine.get_revenue_risk_assessment(db)
