"""
Factor-Based Strategy Engine
Multi-factor models for systematic portfolio construction
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class FactorBasedEngine:
    """
    Factor-Based Portfolio Construction Engine

    Implements multi-factor models for systematic investing based on:
    - Value: Price-to-book, earnings yield
    - Momentum: Price momentum, earnings momentum
    - Quality: ROE, debt-to-equity, earnings stability
    - Size: Market capitalization
    - Low Volatility: Historical volatility, beta

    Mathematical Foundation:
    ------------------------
    Factor Model:
        R_i = α + β₁F₁ + β₂F₂ + ... + βₙFₙ + ε

    Portfolio Construction:
        1. Calculate factor exposures for each asset
        2. Score assets based on factor values
        3. Optimize weights to maximize factor exposure
        4. Apply constraints and risk controls
    """

    def __init__(
        self,
        factor_weights: Optional[Dict[str, float]] = None,
        risk_free_rate: float = 0.02,
        max_weight: float = 0.15,
        min_weight: float = 0.0,
    ):
        """
        Initialize Factor-Based Engine

        Args:
            factor_weights: Weights for each factor (default: equal)
            risk_free_rate: Annual risk-free rate
            max_weight: Maximum weight for any single asset
            min_weight: Minimum weight for any single asset
        """
        # Default factor weights: equal
        self.factor_weights = factor_weights or {
            "value": 0.20,
            "momentum": 0.20,
            "quality": 0.20,
            "size": 0.20,
            "low_volatility": 0.20,
        }

        self.risk_free_rate = risk_free_rate
        self.max_weight = max_weight
        self.min_weight = min_weight

    def calculate_value_factor(self, fundamentals: pd.DataFrame) -> pd.Series:
        """
        Calculate value factor scores

        Metrics:
        - Price-to-Book ratio (lower is better)
        - Price-to-Earnings ratio (lower is better)
        - Dividend Yield (higher is better)

        Args:
            fundamentals: DataFrame with columns ['price_to_book', 'pe_ratio', 'dividend_yield']

        Returns:
            Value factor scores (higher = more value)
        """
        scores = pd.Series(0.0, index=fundamentals.index)

        # Inverse P/B (higher score for lower P/B)
        if "price_to_book" in fundamentals.columns:
            pb_scores = 1.0 / fundamentals["price_to_book"]
            pb_scores = (pb_scores - pb_scores.mean()) / pb_scores.std()
            scores += pb_scores

        # Inverse P/E (higher score for lower P/E)
        if "pe_ratio" in fundamentals.columns:
            pe_scores = 1.0 / fundamentals["pe_ratio"]
            pe_scores = (pe_scores - pe_scores.mean()) / pe_scores.std()
            scores += pe_scores

        # Dividend yield (higher is better)
        if "dividend_yield" in fundamentals.columns:
            div_scores = fundamentals["dividend_yield"]
            div_scores = (div_scores - div_scores.mean()) / div_scores.std()
            scores += div_scores

        # Normalize
        scores = (scores - scores.mean()) / scores.std()

        return scores

    def calculate_momentum_factor(
        self,
        prices: pd.DataFrame,
        lookback_periods: List[int] = [60, 120, 252],
    ) -> pd.Series:
        """
        Calculate momentum factor scores

        Uses multiple lookback periods to measure price momentum

        Args:
            prices: Historical prices DataFrame
            lookback_periods: List of lookback periods in days

        Returns:
            Momentum factor scores (higher = stronger momentum)
        """
        scores = pd.Series(0.0, index=prices.columns)

        for period in lookback_periods:
            if len(prices) >= period:
                # Calculate returns over period
                period_returns = (prices.iloc[-1] / prices.iloc[-period] - 1)

                # Standardize
                period_scores = (period_returns - period_returns.mean()) / period_returns.std()
                scores += period_scores

        # Average across periods
        scores /= len(lookback_periods)

        # Normalize
        scores = (scores - scores.mean()) / scores.std()

        return scores

    def calculate_quality_factor(self, fundamentals: pd.DataFrame) -> pd.Series:
        """
        Calculate quality factor scores

        Metrics:
        - Return on Equity (ROE) - higher is better
        - Debt-to-Equity - lower is better
        - Earnings stability - lower volatility is better

        Args:
            fundamentals: DataFrame with quality metrics

        Returns:
            Quality factor scores (higher = better quality)
        """
        scores = pd.Series(0.0, index=fundamentals.index)

        # ROE (higher is better)
        if "roe" in fundamentals.columns:
            roe_scores = fundamentals["roe"]
            roe_scores = (roe_scores - roe_scores.mean()) / roe_scores.std()
            scores += roe_scores

        # Inverse debt-to-equity (lower debt is better)
        if "debt_to_equity" in fundamentals.columns:
            debt_scores = 1.0 / (1.0 + fundamentals["debt_to_equity"])
            debt_scores = (debt_scores - debt_scores.mean()) / debt_scores.std()
            scores += debt_scores

        # Earnings stability (inverse of earnings volatility)
        if "earnings_volatility" in fundamentals.columns:
            stability_scores = 1.0 / (1.0 + fundamentals["earnings_volatility"])
            stability_scores = (stability_scores - stability_scores.mean()) / stability_scores.std()
            scores += stability_scores

        # Normalize
        scores = (scores - scores.mean()) / scores.std()

        return scores

    def calculate_size_factor(self, fundamentals: pd.DataFrame) -> pd.Series:
        """
        Calculate size factor scores

        Small-cap stocks typically have higher expected returns (size premium)

        Args:
            fundamentals: DataFrame with market_cap column

        Returns:
            Size factor scores (higher = smaller cap = higher expected return)
        """
        if "market_cap" not in fundamentals.columns:
            return pd.Series(0.0, index=fundamentals.index)

        # Inverse market cap (smaller = higher score)
        size_scores = 1.0 / fundamentals["market_cap"]

        # Normalize
        scores = (size_scores - size_scores.mean()) / size_scores.std()

        return scores

    def calculate_low_volatility_factor(self, prices: pd.DataFrame) -> pd.Series:
        """
        Calculate low volatility factor scores

        Lower volatility stocks have historically provided better risk-adjusted returns

        Args:
            prices: Historical prices DataFrame

        Returns:
            Low volatility factor scores (higher = lower volatility)
        """
        returns = prices.pct_change().dropna()

        # Calculate volatility
        volatility = returns.std() * np.sqrt(252)  # Annualized

        # Inverse volatility (lower vol = higher score)
        vol_scores = 1.0 / volatility

        # Normalize
        scores = (vol_scores - vol_scores.mean()) / vol_scores.std()

        return scores

    def calculate_composite_score(
        self,
        prices: pd.DataFrame,
        fundamentals: Optional[pd.DataFrame] = None,
    ) -> pd.Series:
        """
        Calculate composite factor score for each asset

        Args:
            prices: Historical prices DataFrame
            fundamentals: Fundamental data DataFrame (optional)

        Returns:
            Composite factor scores for each asset
        """
        composite_scores = pd.Series(0.0, index=prices.columns)

        # Momentum (always available from prices)
        momentum_scores = self.calculate_momentum_factor(prices)
        composite_scores += self.factor_weights.get("momentum", 0.0) * momentum_scores

        # Low volatility (always available from prices)
        vol_scores = self.calculate_low_volatility_factor(prices)
        composite_scores += self.factor_weights.get("low_volatility", 0.0) * vol_scores

        # Fundamental factors (if data available)
        if fundamentals is not None:
            # Value
            value_scores = self.calculate_value_factor(fundamentals)
            composite_scores += self.factor_weights.get("value", 0.0) * value_scores

            # Quality
            quality_scores = self.calculate_quality_factor(fundamentals)
            composite_scores += self.factor_weights.get("quality", 0.0) * quality_scores

            # Size
            size_scores = self.calculate_size_factor(fundamentals)
            composite_scores += self.factor_weights.get("size", 0.0) * size_scores

        return composite_scores

    def optimize_factor_portfolio(
        self,
        factor_scores: pd.Series,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Optimize portfolio to maximize factor exposure while controlling risk

        Args:
            factor_scores: Composite factor scores
            expected_returns: Expected returns
            cov_matrix: Covariance matrix

        Returns:
            Optimal portfolio weights
        """
        n_assets = len(factor_scores)

        # Objective: maximize factor score exposure with risk penalty
        def objective(weights):
            # Factor exposure (higher is better)
            factor_exposure = np.dot(weights, factor_scores.values)

            # Risk penalty
            portfolio_variance = np.dot(weights, np.dot(cov_matrix.values, weights))

            # Maximize factor exposure, minimize variance
            return -factor_exposure + 0.5 * portfolio_variance

        # Initial guess: proportional to factor scores
        positive_scores = factor_scores - factor_scores.min() + 0.01
        initial_weights = positive_scores / positive_scores.sum()

        # Constraints
        constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]

        # Bounds
        bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

        # Optimize
        result = minimize(
            objective,
            initial_weights.values,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000},
        )

        if not result.success:
            logger.warning(f"Optimization did not converge: {result.message}")

        # Calculate portfolio statistics
        optimal_weights = result.x
        port_return = np.dot(optimal_weights, expected_returns.values)
        port_variance = np.dot(optimal_weights, np.dot(cov_matrix.values, optimal_weights))
        port_std = np.sqrt(port_variance)
        sharpe = (port_return - self.risk_free_rate) / port_std
        factor_exposure = np.dot(optimal_weights, factor_scores.values)

        weights_dict = {
            asset: float(weight)
            for asset, weight in zip(factor_scores.index, optimal_weights)
        }

        return {
            "weights": weights_dict,
            "expected_return": float(port_return),
            "volatility": float(port_std),
            "sharpe_ratio": float(sharpe),
            "factor_exposure": float(factor_exposure),
            "success": result.success,
        }

    def optimize(
        self,
        prices: pd.DataFrame,
        fundamentals: Optional[pd.DataFrame] = None,
    ) -> Dict[str, any]:
        """
        Main factor-based optimization method

        Args:
            prices: Historical prices DataFrame
            fundamentals: Fundamental data DataFrame (optional)

        Returns:
            Optimal factor-based portfolio
        """
        logger.info("Running Factor-Based optimization")

        # Calculate returns and covariance
        returns = prices.pct_change().dropna()
        expected_returns = returns.mean() * 252  # Annualized
        cov_matrix = returns.cov() * 252  # Annualized

        # Calculate composite factor scores
        factor_scores = self.calculate_composite_score(prices, fundamentals)

        # Optimize portfolio
        result = self.optimize_factor_portfolio(factor_scores, expected_returns, cov_matrix)

        result["method"] = "Factor-Based"
        result["factor_weights"] = self.factor_weights
        result["factor_scores"] = factor_scores.to_dict()

        logger.info(
            f"Factor-Based optimization complete. "
            f"Sharpe ratio: {result['sharpe_ratio']:.4f}, "
            f"Factor exposure: {result['factor_exposure']:.4f}"
        )

        return result
