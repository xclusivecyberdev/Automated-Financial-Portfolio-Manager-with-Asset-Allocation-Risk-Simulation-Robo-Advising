"""
Risk Parity Engine
Equal risk contribution from each asset for balanced portfolio construction
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)


class RiskParityEngine:
    """
    Risk Parity Portfolio Optimization Engine

    Risk parity allocates capital such that each asset contributes equally
    to the total portfolio risk, rather than equal capital allocation.

    Mathematical Foundation:
    ------------------------
    Risk Contribution of asset i:
        RC_i = w_i * (Σw)_i / σ_p

    where:
        - w_i = weight of asset i
        - (Σw)_i = i-th element of covariance-weighted portfolio
        - σ_p = portfolio volatility

    Objective:
        Minimize: Σ(RC_i - target_i)²

    For equal risk contribution:
        RC_i = 1/N for all i

    Alternative formulation (used here):
        Minimize: Σ(RC_i - RC_j)² for all pairs i,j
    """

    def __init__(
        self,
        risk_free_rate: float = 0.02,
        max_weight: float = 0.50,
        min_weight: float = 0.01,
        target_contributions: Optional[np.ndarray] = None,
    ):
        """
        Initialize Risk Parity Engine

        Args:
            risk_free_rate: Annual risk-free rate
            max_weight: Maximum weight for any single asset
            min_weight: Minimum weight for any single asset
            target_contributions: Target risk contributions (default: equal)
        """
        self.risk_free_rate = risk_free_rate
        self.max_weight = max_weight
        self.min_weight = min_weight
        self.target_contributions = target_contributions

    def calculate_risk_contribution(
        self,
        weights: np.ndarray,
        cov_matrix: np.ndarray,
    ) -> np.ndarray:
        """
        Calculate risk contribution of each asset

        RC_i = w_i * (Σw)_i / σ_p

        Args:
            weights: Portfolio weights
            cov_matrix: Covariance matrix

        Returns:
            Risk contribution array
        """
        # Portfolio variance
        portfolio_variance = np.dot(weights, np.dot(cov_matrix, weights))
        portfolio_volatility = np.sqrt(portfolio_variance)

        # Marginal contribution to risk: (Σw)_i
        marginal_contrib = np.dot(cov_matrix, weights)

        # Risk contribution: w_i * (Σw)_i / σ_p
        risk_contrib = weights * marginal_contrib / portfolio_volatility

        return risk_contrib

    def risk_parity_objective(
        self,
        weights: np.ndarray,
        cov_matrix: np.ndarray,
        target_contrib: np.ndarray,
    ) -> float:
        """
        Objective function: minimize variance of risk contributions

        Args:
            weights: Portfolio weights
            cov_matrix: Covariance matrix
            target_contrib: Target risk contributions

        Returns:
            Objective value (sum of squared deviations)
        """
        risk_contrib = self.calculate_risk_contribution(weights, cov_matrix)

        # Minimize squared deviations from target
        deviations = risk_contrib - target_contrib
        objective = np.sum(deviations ** 2)

        return objective

    def optimize_risk_parity(
        self,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Optimize portfolio for equal risk contribution

        Args:
            cov_matrix: Covariance matrix of returns

        Returns:
            Optimal portfolio with equal risk contributions
        """
        n_assets = len(cov_matrix)

        # Target: equal risk contribution from each asset
        if self.target_contributions is None:
            target_contrib = np.array([1.0 / n_assets] * n_assets)
        else:
            target_contrib = self.target_contributions

        # Initial guess: inverse volatility weights
        asset_volatilities = np.sqrt(np.diag(cov_matrix.values))
        inv_vol = 1.0 / asset_volatilities
        initial_weights = inv_vol / inv_vol.sum()

        # Constraints
        constraints = [
            {"type": "eq", "fun": lambda w: np.sum(w) - 1}  # Weights sum to 1
        ]

        # Bounds
        bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

        # Optimize
        result = minimize(
            self.risk_parity_objective,
            initial_weights,
            args=(cov_matrix.values, target_contrib),
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000, "ftol": 1e-9},
        )

        if not result.success:
            logger.warning(f"Optimization did not converge: {result.message}")

        optimal_weights = result.x

        # Calculate portfolio statistics
        portfolio_variance = np.dot(
            optimal_weights, np.dot(cov_matrix.values, optimal_weights)
        )
        portfolio_volatility = np.sqrt(portfolio_variance)

        # Calculate risk contributions
        risk_contrib = self.calculate_risk_contribution(
            optimal_weights, cov_matrix.values
        )

        # Create results dictionary
        weights_dict = {
            asset: float(weight)
            for asset, weight in zip(cov_matrix.index, optimal_weights)
        }

        risk_contrib_dict = {
            asset: float(contrib)
            for asset, contrib in zip(cov_matrix.index, risk_contrib)
        }

        return {
            "weights": weights_dict,
            "volatility": float(portfolio_volatility),
            "risk_contributions": risk_contrib_dict,
            "target_contributions": target_contrib.tolist(),
            "success": result.success,
        }

    def optimize_risk_parity_with_returns(
        self,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Risk parity with expected returns for Sharpe calculation

        Args:
            expected_returns: Expected returns for each asset
            cov_matrix: Covariance matrix

        Returns:
            Optimal portfolio with risk parity and performance metrics
        """
        result = self.optimize_risk_parity(cov_matrix)

        # Calculate return and Sharpe ratio
        weights = np.array([result["weights"][asset] for asset in expected_returns.index])
        portfolio_return = np.dot(weights, expected_returns.values)
        portfolio_volatility = result["volatility"]
        sharpe_ratio = (portfolio_return - self.risk_free_rate) / portfolio_volatility

        result["expected_return"] = float(portfolio_return)
        result["sharpe_ratio"] = float(sharpe_ratio)

        return result

    def optimize(
        self,
        prices: pd.DataFrame,
        include_returns: bool = True,
    ) -> Dict[str, any]:
        """
        Main risk parity optimization method

        Args:
            prices: Historical prices DataFrame
            include_returns: Whether to include return calculations

        Returns:
            Optimal risk parity portfolio
        """
        logger.info("Running Risk Parity optimization")

        # Calculate statistics
        returns = prices.pct_change().dropna()
        cov_matrix = returns.cov() * 252  # Annualized

        if include_returns:
            expected_returns = returns.mean() * 252  # Annualized
            result = self.optimize_risk_parity_with_returns(expected_returns, cov_matrix)
        else:
            result = self.optimize_risk_parity(cov_matrix)

        result["method"] = "Risk-Parity"

        logger.info(f"Risk Parity optimization complete. Portfolio volatility: {result['volatility']:.4f}")

        return result


class HierarchicalRiskParityEngine:
    """
    Hierarchical Risk Parity (HRP)

    Uses hierarchical clustering to build a diversified portfolio
    that doesn't rely on the covariance matrix inversion.

    Steps:
    1. Compute distance matrix from correlation
    2. Hierarchical clustering
    3. Quasi-diagonalization
    4. Recursive bisection for weight allocation
    """

    def __init__(self, risk_free_rate: float = 0.02):
        self.risk_free_rate = risk_free_rate

    def get_quasi_diag(self, link):
        """Reorganize covariance matrix for quasi-diagonalization"""
        from scipy.cluster.hierarchy import dendrogram

        link = link.astype(int)
        sort_ix = dendrogram(link, no_plot=True)["leaves"]
        return sort_ix

    def get_cluster_var(self, cov, cluster_items):
        """Calculate variance of a cluster"""
        cov_slice = cov.loc[cluster_items, cluster_items]
        weights = 1.0 / np.diag(cov_slice)
        weights /= weights.sum()
        cluster_var = np.dot(weights, np.dot(cov_slice, weights))
        return cluster_var

    def optimize(self, prices: pd.DataFrame) -> Dict[str, any]:
        """
        Hierarchical Risk Parity optimization

        Args:
            prices: Historical prices DataFrame

        Returns:
            HRP portfolio weights
        """
        from scipy.cluster.hierarchy import linkage
        from scipy.spatial.distance import squareform

        logger.info("Running Hierarchical Risk Parity optimization")

        # Calculate returns and covariance
        returns = prices.pct_change().dropna()
        cov_matrix = returns.cov() * 252
        corr_matrix = returns.corr()

        # Step 1: Distance matrix
        dist = np.sqrt((1 - corr_matrix) / 2)
        dist_matrix = squareform(dist.values)

        # Step 2: Hierarchical clustering
        link = linkage(dist_matrix, method="single")

        # Step 3: Quasi-diagonalization
        sort_ix = self.get_quasi_diag(link)
        sorted_columns = corr_matrix.columns[sort_ix].tolist()

        # Step 4: Recursive bisection
        weights = pd.Series(1.0, index=sorted_columns)
        cluster_items = [sorted_columns]

        while len(cluster_items) > 0:
            # Bisection
            cluster_items = [
                i[j:k]
                for i in cluster_items
                for j, k in ((0, len(i) // 2), (len(i) // 2, len(i)))
                if len(i) > 1
            ]

            for i in range(0, len(cluster_items), 2):
                cluster0 = cluster_items[i]
                cluster1 = cluster_items[i + 1]

                var0 = self.get_cluster_var(cov_matrix, cluster0)
                var1 = self.get_cluster_var(cov_matrix, cluster1)

                alpha = 1 - var0 / (var0 + var1)

                weights[cluster0] *= alpha
                weights[cluster1] *= 1 - alpha

        # Normalize weights
        weights /= weights.sum()

        # Calculate portfolio statistics
        weights_array = weights.values
        portfolio_variance = np.dot(weights_array, np.dot(cov_matrix.values, weights_array))
        portfolio_volatility = np.sqrt(portfolio_variance)

        expected_returns = returns.mean() * 252
        portfolio_return = np.dot(weights_array, expected_returns.values)
        sharpe_ratio = (portfolio_return - self.risk_free_rate) / portfolio_volatility

        logger.info(f"HRP optimization complete. Sharpe ratio: {sharpe_ratio:.4f}")

        return {
            "weights": weights.to_dict(),
            "expected_return": float(portfolio_return),
            "volatility": float(portfolio_volatility),
            "sharpe_ratio": float(sharpe_ratio),
            "method": "Hierarchical-Risk-Parity",
            "success": True,
        }
