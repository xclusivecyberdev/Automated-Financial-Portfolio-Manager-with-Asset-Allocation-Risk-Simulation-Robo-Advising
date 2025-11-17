"""
Modern Portfolio Theory (MPT) Engine
Implements Markowitz mean-variance optimization for efficient frontier construction
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class MPTEngine:
    """
    Modern Portfolio Theory Engine

    Implements Markowitz mean-variance optimization to find optimal portfolio weights
    that maximize the Sharpe ratio or minimize variance for a given expected return.

    Mathematical Foundation:
    ------------------------
    Minimize: σ²ₚ = wᵀΣw (portfolio variance)
    Subject to:
        - wᵀμ = μₚ (target return constraint)
        - wᵀ1 = 1 (weights sum to 1)
        - w ≥ 0 (no short selling)
        - wᵢ ≤ max_weight (position limits)

    where:
        w = weight vector
        Σ = covariance matrix
        μ = expected returns vector
        μₚ = target portfolio return
    """

    def __init__(
        self,
        risk_free_rate: float = 0.02,
        max_weight: float = 0.40,
        min_weight: float = 0.0,
        target_return: Optional[float] = None,
    ):
        """
        Initialize MPT Engine

        Args:
            risk_free_rate: Annual risk-free rate for Sharpe ratio calculation
            max_weight: Maximum weight for any single asset
            min_weight: Minimum weight for any single asset
            target_return: Target portfolio return (if None, maximize Sharpe ratio)
        """
        self.risk_free_rate = risk_free_rate
        self.max_weight = max_weight
        self.min_weight = min_weight
        self.target_return = target_return

    def calculate_returns(self, prices: pd.DataFrame) -> pd.Series:
        """Calculate expected returns from historical prices"""
        returns = prices.pct_change().dropna()
        expected_returns = returns.mean() * 252  # Annualized
        return expected_returns

    def calculate_covariance(self, prices: pd.DataFrame) -> pd.DataFrame:
        """Calculate covariance matrix from historical prices"""
        returns = prices.pct_change().dropna()
        cov_matrix = returns.cov() * 252  # Annualized
        return cov_matrix

    def portfolio_stats(
        self,
        weights: np.ndarray,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
    ) -> Tuple[float, float, float]:
        """
        Calculate portfolio statistics

        Returns:
            (return, volatility, sharpe_ratio)
        """
        portfolio_return = np.dot(weights, expected_returns)
        portfolio_std = np.sqrt(np.dot(weights.T, np.dot(cov_matrix, weights)))
        sharpe_ratio = (portfolio_return - self.risk_free_rate) / portfolio_std

        return portfolio_return, portfolio_std, sharpe_ratio

    def negative_sharpe(
        self,
        weights: np.ndarray,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
    ) -> float:
        """Negative Sharpe ratio for minimization"""
        _, _, sharpe = self.portfolio_stats(weights, expected_returns, cov_matrix)
        return -sharpe

    def portfolio_variance(
        self,
        weights: np.ndarray,
        cov_matrix: np.ndarray,
    ) -> float:
        """Calculate portfolio variance"""
        return np.dot(weights.T, np.dot(cov_matrix, weights))

    def optimize_sharpe(
        self,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Optimize portfolio to maximize Sharpe ratio

        Args:
            expected_returns: Expected returns for each asset
            cov_matrix: Covariance matrix of returns

        Returns:
            Dictionary with optimal weights and portfolio statistics
        """
        n_assets = len(expected_returns)

        # Initial guess: equal weights
        initial_weights = np.array([1.0 / n_assets] * n_assets)

        # Constraints
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1}  # Weights sum to 1
        ]

        # Bounds: min_weight <= w <= max_weight
        bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

        # Optimize
        result = minimize(
            self.negative_sharpe,
            initial_weights,
            args=(expected_returns.values, cov_matrix.values),
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000},
        )

        if not result.success:
            logger.warning(f"Optimization did not converge: {result.message}")

        # Calculate final portfolio statistics
        optimal_weights = result.x
        port_return, port_std, sharpe = self.portfolio_stats(
            optimal_weights, expected_returns.values, cov_matrix.values
        )

        # Create weights dictionary
        weights_dict = {
            asset: float(weight)
            for asset, weight in zip(expected_returns.index, optimal_weights)
        }

        return {
            "weights": weights_dict,
            "expected_return": float(port_return),
            "volatility": float(port_std),
            "sharpe_ratio": float(sharpe),
            "success": result.success,
        }

    def optimize_min_variance(
        self,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Optimize portfolio to minimize variance (minimum variance portfolio)

        Args:
            cov_matrix: Covariance matrix of returns

        Returns:
            Dictionary with optimal weights and portfolio statistics
        """
        n_assets = len(cov_matrix)

        # Initial guess: equal weights
        initial_weights = np.array([1.0 / n_assets] * n_assets)

        # Constraints
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1}  # Weights sum to 1
        ]

        # Bounds
        bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

        # Optimize
        result = minimize(
            self.portfolio_variance,
            initial_weights,
            args=(cov_matrix.values,),
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000},
        )

        if not result.success:
            logger.warning(f"Optimization did not converge: {result.message}")

        optimal_weights = result.x
        port_variance = self.portfolio_variance(optimal_weights, cov_matrix.values)
        port_std = np.sqrt(port_variance)

        # Create weights dictionary
        weights_dict = {
            asset: float(weight)
            for asset, weight in zip(cov_matrix.index, optimal_weights)
        }

        return {
            "weights": weights_dict,
            "volatility": float(port_std),
            "success": result.success,
        }

    def efficient_frontier(
        self,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
        num_points: int = 50,
    ) -> List[Dict]:
        """
        Generate efficient frontier

        Args:
            expected_returns: Expected returns for each asset
            cov_matrix: Covariance matrix of returns
            num_points: Number of points on the frontier

        Returns:
            List of portfolio configurations on the efficient frontier
        """
        n_assets = len(expected_returns)

        # Find min and max return portfolios
        min_return = expected_returns.min()
        max_return = expected_returns.max()

        # Generate target returns
        target_returns = np.linspace(min_return, max_return, num_points)

        frontier = []

        for target_ret in target_returns:
            # Initial guess
            initial_weights = np.array([1.0 / n_assets] * n_assets)

            # Constraints
            constraints = [
                {"type": "eq", "fun": lambda w: np.sum(w) - 1},
                {
                    "type": "eq",
                    "fun": lambda w: np.dot(w, expected_returns.values) - target_ret,
                },
            ]

            # Bounds
            bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

            # Optimize
            result = minimize(
                self.portfolio_variance,
                initial_weights,
                args=(cov_matrix.values,),
                method="SLSQP",
                bounds=bounds,
                constraints=constraints,
                options={"maxiter": 1000},
            )

            if result.success:
                weights = result.x
                port_return = np.dot(weights, expected_returns.values)
                port_std = np.sqrt(self.portfolio_variance(weights, cov_matrix.values))
                sharpe = (port_return - self.risk_free_rate) / port_std

                weights_dict = {
                    asset: float(weight)
                    for asset, weight in zip(expected_returns.index, weights)
                }

                frontier.append(
                    {
                        "weights": weights_dict,
                        "expected_return": float(port_return),
                        "volatility": float(port_std),
                        "sharpe_ratio": float(sharpe),
                    }
                )

        return frontier

    def optimize(
        self,
        prices: pd.DataFrame,
        optimization_type: str = "max_sharpe",
    ) -> Dict[str, any]:
        """
        Main optimization method

        Args:
            prices: DataFrame with historical prices (columns = assets, index = dates)
            optimization_type: 'max_sharpe' or 'min_variance'

        Returns:
            Optimal portfolio configuration
        """
        logger.info(f"Running MPT optimization: {optimization_type}")

        # Calculate statistics
        expected_returns = self.calculate_returns(prices)
        cov_matrix = self.calculate_covariance(prices)

        # Optimize based on type
        if optimization_type == "max_sharpe":
            result = self.optimize_sharpe(expected_returns, cov_matrix)
        elif optimization_type == "min_variance":
            result = self.optimize_min_variance(cov_matrix)
        else:
            raise ValueError(f"Unknown optimization type: {optimization_type}")

        result["method"] = "MPT"
        result["optimization_type"] = optimization_type

        logger.info(f"MPT optimization complete. Sharpe ratio: {result.get('sharpe_ratio', 'N/A')}")

        return result
