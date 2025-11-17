"""
Analytics endpoints for risk metrics and Monte Carlo simulations
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Optional
import pandas as pd
import numpy as np

from app.analytics.monte_carlo import MonteCarloEngine
from app.analytics.risk_metrics import risk_calculator
from app.integrations.market_data_service import market_data_service

router = APIRouter()


class MonteCarloRequest(BaseModel):
    initial_value: float = Field(..., gt=0)
    expected_return: float = Field(0.08, ge=-0.50, le=0.50)
    volatility: float = Field(0.15, gt=0, le=1.0)
    num_years: int = Field(30, ge=1, le=50)
    num_simulations: int = Field(10000, ge=100, le=50000)
    monthly_contribution: float = Field(0, ge=0)
    contribution_growth_rate: float = Field(0, ge=0, le=0.10)
    target_value: Optional[float] = None


class RiskMetricsRequest(BaseModel):
    symbols: List[str]
    weights: Dict[str, float]
    period: str = "1y"
    benchmark_symbol: Optional[str] = "^GSPC"


@router.post("/monte-carlo")
async def run_monte_carlo(request: MonteCarloRequest):
    """
    Run Monte Carlo simulation for portfolio forecasting

    Simulates thousands of possible future paths based on expected return and volatility.

    **Returns:**
    - Percentile paths (5th, 25th, 50th, 75th, 95th)
    - Final value statistics
    - Maximum drawdowns
    - Probability of reaching target value
    """
    try:
        engine = MonteCarloEngine(
            num_simulations=request.num_simulations,
            num_years=request.num_years,
        )

        result = engine.simulate(
            initial_value=request.initial_value,
            expected_return=request.expected_return,
            volatility=request.volatility,
            monthly_contribution=request.monthly_contribution,
            contribution_growth_rate=request.contribution_growth_rate,
            target_value=request.target_value,
        )

        # Convert numpy arrays to lists for JSON serialization
        return {
            "statistics": result.statistics,
            "probability_of_success": result.probability_of_success,
            "percentiles": {
                k: v.tolist() for k, v in result.percentiles.items()
            },
            "final_values_distribution": {
                "min": float(np.min(result.final_values)),
                "5th": float(np.percentile(result.final_values, 5)),
                "25th": float(np.percentile(result.final_values, 25)),
                "median": float(np.median(result.final_values)),
                "75th": float(np.percentile(result.final_values, 75)),
                "95th": float(np.percentile(result.final_values, 95)),
                "max": float(np.max(result.final_values)),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@router.post("/risk-metrics")
async def calculate_risk_metrics(request: RiskMetricsRequest):
    """
    Calculate comprehensive risk metrics for a portfolio

    **Metrics:**
    - Sharpe Ratio: Risk-adjusted return
    - Sortino Ratio: Downside risk-adjusted return
    - Beta: Market sensitivity
    - Alpha: Excess return vs benchmark
    - VaR (95%, 99%): Value at Risk
    - CVaR: Conditional Value at Risk
    - Max Drawdown: Largest peak-to-trough decline
    - Calmar Ratio: Return / Max Drawdown
    """
    try:
        # Fetch historical data
        prices = market_data_service.get_multiple_historical_data(
            request.symbols,
            period=request.period
        )

        if prices.empty:
            raise HTTPException(status_code=404, detail="No price data available")

        # Calculate portfolio returns
        returns = prices.pct_change().dropna()

        # Apply weights
        weights_array = np.array([request.weights.get(sym, 0) for sym in prices.columns])
        portfolio_returns = (returns * weights_array).sum(axis=1)

        # Calculate portfolio value
        portfolio_prices = (1 + portfolio_returns).cumprod() * 100

        # Fetch benchmark if provided
        benchmark_returns = None
        if request.benchmark_symbol:
            try:
                benchmark_data = market_data_service.get_historical_data(
                    request.benchmark_symbol,
                    period=request.period
                )
                benchmark_returns = benchmark_data["Close"].pct_change().dropna()
            except:
                pass

        # Calculate all metrics
        metrics = risk_calculator.calculate_all_metrics(
            portfolio_returns,
            portfolio_prices,
            benchmark_returns,
        )

        return {
            "metrics": metrics,
            "portfolio_stats": {
                "current_value": float(portfolio_prices.iloc[-1]),
                "total_return_pct": float(metrics["total_return"] * 100),
                "annualized_return_pct": float(metrics["annualized_return"] * 100),
                "volatility_pct": float(metrics["volatility"] * 100),
            },
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")


@router.get("/correlation/{symbols}")
async def get_correlation_matrix(symbols: str, period: str = "1y"):
    """
    Get correlation matrix for multiple symbols

    Useful for understanding asset relationships and diversification.
    """
    try:
        symbol_list = symbols.split(",")
        correlation = market_data_service.calculate_correlation_matrix(
            symbol_list,
            period=period
        )

        return {
            "correlation_matrix": correlation.to_dict(),
            "symbols": symbol_list,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Calculation failed: {str(e)}")
