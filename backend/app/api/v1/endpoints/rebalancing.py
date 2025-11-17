"""
Portfolio rebalancing endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, Optional

from app.services.rebalancing_service import rebalancing_service

router = APIRouter()


class RebalanceRequest(BaseModel):
    current_holdings: Dict[str, float]
    current_prices: Dict[str, float]
    target_weights: Dict[str, float]
    cash_available: float = 0.0
    cost_basis: Optional[Dict[str, float]] = None


class ThresholdCheckRequest(BaseModel):
    current_weights: Dict[str, float]
    target_weights: Dict[str, float]
    threshold: float = Field(0.05, ge=0, le=1)


@router.post("/calculate-trades")
async def calculate_rebalancing_trades(request: RebalanceRequest):
    """
    Calculate trades needed to rebalance portfolio

    Returns specific buy/sell orders to achieve target allocation.
    """
    try:
        result = rebalancing_service.calculate_rebalancing_trades(
            request.current_holdings,
            request.current_prices,
            request.target_weights,
            request.cash_available,
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")


@router.post("/check-threshold")
async def check_threshold_rebalancing(request: ThresholdCheckRequest):
    """
    Check if rebalancing is needed based on threshold

    Returns True if any asset deviates more than the threshold from target.
    """
    try:
        needs_rebalancing, drift = rebalancing_service.needs_rebalancing_threshold(
            request.current_weights,
            request.target_weights,
            request.threshold,
        )

        return {
            "needs_rebalancing": needs_rebalancing,
            "drift": drift,
            "threshold": request.threshold,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Check failed: {str(e)}")


@router.post("/smart-rebalance")
async def smart_rebalancing(request: RebalanceRequest):
    """
    Smart rebalancing with tax optimization

    Considers capital gains tax implications when rebalancing.
    """
    try:
        result = rebalancing_service.smart_rebalancing(
            request.current_holdings,
            request.current_prices,
            request.target_weights,
            request.cash_available,
            request.cost_basis,
        )

        return result

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Rebalancing failed: {str(e)}")


@router.get("/recommend-strategy")
async def recommend_strategy(
    portfolio_value: float,
    risk_profile: str,
    time_horizon_years: int,
):
    """
    Get recommended rebalancing strategy

    Returns personalized rebalancing frequency and parameters.
    """
    try:
        recommendation = rebalancing_service.recommend_rebalancing_strategy(
            portfolio_value,
            risk_profile,
            time_horizon_years,
        )

        return recommendation

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Recommendation failed: {str(e)}")
