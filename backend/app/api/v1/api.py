"""
Main API router
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    portfolios,
    optimization,
    market_data,
    analytics,
    risk_assessment,
    rebalancing,
)

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(portfolios.router, prefix="/portfolios", tags=["Portfolios"])
api_router.include_router(optimization.router, prefix="/optimize", tags=["Optimization"])
api_router.include_router(market_data.router, prefix="/market", tags=["Market Data"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(risk_assessment.router, prefix="/risk", tags=["Risk Assessment"])
api_router.include_router(rebalancing.router, prefix="/rebalance", tags=["Rebalancing"])
