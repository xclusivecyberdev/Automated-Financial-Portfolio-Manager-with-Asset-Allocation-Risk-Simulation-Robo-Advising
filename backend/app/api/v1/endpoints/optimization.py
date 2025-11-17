"""
Portfolio optimization endpoints
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import pandas as pd

from app.engines.mpt_engine import MPTEngine
from app.engines.black_litterman_engine import BlackLittermanEngine
from app.engines.risk_parity_engine import RiskParityEngine, HierarchicalRiskParityEngine
from app.engines.factor_based_engine import FactorBasedEngine
from app.integrations.market_data_service import market_data_service

router = APIRouter()


# Pydantic models
class OptimizationRequest(BaseModel):
    symbols: List[str] = Field(..., min_items=2, description="List of asset symbols")
    period: str = Field("1y", description="Historical period for data")
    method: str = Field("mpt", description="Optimization method: mpt, black_litterman, risk_parity, factor_based")


class MPTOptimizationRequest(OptimizationRequest):
    optimization_type: str = Field("max_sharpe", description="max_sharpe or min_variance")
    risk_free_rate: float = Field(0.02, ge=0, le=0.10)
    max_weight: float = Field(0.40, ge=0, le=1)
    min_weight: float = Field(0.0, ge=0, le=1)


class BlackLittermanRequest(OptimizationRequest):
    market_weights: Optional[Dict[str, float]] = None
    views: Optional[List[Dict]] = Field(
        None,
        description="Investor views: [{type: 'absolute', asset: 'AAPL', view: 0.15, confidence: 0.8}]"
    )
    risk_aversion: float = Field(2.5, ge=1, le=10)
    tau: float = Field(0.025, ge=0.01, le=0.10)


class RiskParityRequest(OptimizationRequest):
    include_returns: bool = Field(True, description="Include returns for Sharpe calculation")
    hierarchical: bool = Field(False, description="Use Hierarchical Risk Parity")


class FactorBasedRequest(OptimizationRequest):
    factor_weights: Optional[Dict[str, float]] = Field(
        None,
        description="Factor weights: {value: 0.2, momentum: 0.2, quality: 0.2, size: 0.2, low_volatility: 0.2}"
    )
    fundamentals: Optional[Dict[str, Dict]] = Field(
        None,
        description="Fundamental data for each symbol"
    )


class OptimizationResponse(BaseModel):
    method: str
    weights: Dict[str, float]
    expected_return: Optional[float] = None
    volatility: Optional[float] = None
    sharpe_ratio: Optional[float] = None
    success: bool
    metadata: Optional[Dict] = None


@router.post("/mpt", response_model=OptimizationResponse)
async def optimize_mpt(request: MPTOptimizationRequest):
    """
    Modern Portfolio Theory (MPT) optimization

    Markowitz mean-variance optimization to find optimal portfolio weights.

    **Methods:**
    - `max_sharpe`: Maximize Sharpe ratio (risk-adjusted return)
    - `min_variance`: Minimize portfolio variance

    **Mathematical Foundation:**
    ```
    Minimize: σ²ₚ = wᵀΣw
    Subject to: wᵀμ = μₚ, wᵀ1 = 1, w ≥ 0
    ```
    """
    try:
        # Fetch historical data
        prices = market_data_service.get_multiple_historical_data(
            request.symbols,
            period=request.period
        )

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        # Initialize MPT engine
        engine = MPTEngine(
            risk_free_rate=request.risk_free_rate,
            max_weight=request.max_weight,
            min_weight=request.min_weight,
        )

        # Optimize
        result = engine.optimize(prices, optimization_type=request.optimization_type)

        return OptimizationResponse(
            method=result["method"],
            weights=result["weights"],
            expected_return=result.get("expected_return"),
            volatility=result.get("volatility"),
            sharpe_ratio=result.get("sharpe_ratio"),
            success=result["success"],
            metadata={"optimization_type": request.optimization_type},
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/black-litterman", response_model=OptimizationResponse)
async def optimize_black_litterman(request: BlackLittermanRequest):
    """
    Black-Litterman model optimization

    Combines market equilibrium with investor views for robust allocation.

    **Steps:**
    1. Calculate implied equilibrium returns: Π = λΣw_mkt
    2. Incorporate views: E[R] = [(τΣ)⁻¹ + PᵀΩ⁻¹P]⁻¹[(τΣ)⁻¹Π + PᵀΩ⁻¹Q]
    3. Optimize portfolio with adjusted returns

    **View Format:**
    ```json
    {
        "type": "absolute",
        "asset": "AAPL",
        "view": 0.15,
        "confidence": 0.8
    }
    ```
    """
    try:
        # Fetch historical data
        prices = market_data_service.get_multiple_historical_data(
            request.symbols,
            period=request.period
        )

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        # Convert market weights to Series if provided
        market_weights = None
        if request.market_weights:
            market_weights = pd.Series(request.market_weights)

        # Initialize Black-Litterman engine
        engine = BlackLittermanEngine(
            risk_aversion=request.risk_aversion,
            tau=request.tau,
        )

        # Optimize
        result = engine.optimize(
            prices,
            market_weights=market_weights,
            views=request.views,
        )

        return OptimizationResponse(
            method=result["method"],
            weights=result["weights"],
            expected_return=result.get("expected_return"),
            volatility=result.get("volatility"),
            sharpe_ratio=result.get("sharpe_ratio"),
            success=result["success"],
            metadata={
                "views_applied": result.get("views_applied"),
                "implied_returns": result.get("implied_returns"),
            },
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/risk-parity", response_model=OptimizationResponse)
async def optimize_risk_parity(request: RiskParityRequest):
    """
    Risk Parity optimization

    Equal risk contribution from each asset for balanced portfolio construction.

    **Objective:**
    Each asset contributes equally to total portfolio risk:
    ```
    RC_i = w_i × (Σw)_i / σ_p = 1/N
    ```

    **Methods:**
    - Standard Risk Parity
    - Hierarchical Risk Parity (HRP) - uses clustering
    """
    try:
        # Fetch historical data
        prices = market_data_service.get_multiple_historical_data(
            request.symbols,
            period=request.period
        )

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        # Initialize engine
        if request.hierarchical:
            engine = HierarchicalRiskParityEngine()
        else:
            engine = RiskParityEngine()

        # Optimize
        result = engine.optimize(prices, include_returns=request.include_returns)

        return OptimizationResponse(
            method=result["method"],
            weights=result["weights"],
            expected_return=result.get("expected_return"),
            volatility=result.get("volatility"),
            sharpe_ratio=result.get("sharpe_ratio"),
            success=result["success"],
            metadata={"risk_contributions": result.get("risk_contributions")},
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/factor-based", response_model=OptimizationResponse)
async def optimize_factor_based(request: FactorBasedRequest):
    """
    Factor-based optimization

    Multi-factor model for systematic investing based on:
    - **Value**: Price-to-book, earnings yield
    - **Momentum**: Price momentum
    - **Quality**: ROE, debt-to-equity
    - **Size**: Market capitalization
    - **Low Volatility**: Historical volatility

    **Model:**
    ```
    R_i = α + β₁F₁ + β₂F₂ + ... + βₙFₙ + ε
    ```
    """
    try:
        # Fetch historical data
        prices = market_data_service.get_multiple_historical_data(
            request.symbols,
            period=request.period
        )

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        # Convert fundamentals to DataFrame if provided
        fundamentals_df = None
        if request.fundamentals:
            fundamentals_df = pd.DataFrame(request.fundamentals).T

        # Initialize engine
        engine = FactorBasedEngine(factor_weights=request.factor_weights)

        # Optimize
        result = engine.optimize(prices, fundamentals=fundamentals_df)

        return OptimizationResponse(
            method=result["method"],
            weights=result["weights"],
            expected_return=result.get("expected_return"),
            volatility=result.get("volatility"),
            sharpe_ratio=result.get("sharpe_ratio"),
            success=result["success"],
            metadata={
                "factor_weights": result.get("factor_weights"),
                "factor_exposure": result.get("factor_exposure"),
            },
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Optimization failed: {str(e)}")


@router.post("/compare")
async def compare_strategies(
    symbols: List[str],
    period: str = "1y",
):
    """
    Compare all optimization strategies side-by-side

    Returns results from MPT, Black-Litterman, Risk Parity, and Factor-Based methods.
    """
    try:
        # Fetch data once
        prices = market_data_service.get_multiple_historical_data(symbols, period=period)

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        results = {}

        # MPT
        try:
            mpt = MPTEngine()
            results["mpt"] = mpt.optimize(prices, "max_sharpe")
        except Exception as e:
            results["mpt"] = {"error": str(e)}

        # Black-Litterman
        try:
            bl = BlackLittermanEngine()
            results["black_litterman"] = bl.optimize(prices)
        except Exception as e:
            results["black_litterman"] = {"error": str(e)}

        # Risk Parity
        try:
            rp = RiskParityEngine()
            results["risk_parity"] = rp.optimize(prices)
        except Exception as e:
            results["risk_parity"] = {"error": str(e)}

        # Factor-Based
        try:
            fb = FactorBasedEngine()
            results["factor_based"] = fb.optimize(prices)
        except Exception as e:
            results["factor_based"] = {"error": str(e)}

        return results

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Comparison failed: {str(e)}")
