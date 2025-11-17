"""
Black-Litterman Model Engine
Combines market equilibrium returns with investor views for robust portfolio allocation
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class BlackLittermanEngine:
    """
    Black-Litterman Portfolio Optimization Engine

    The Black-Litterman model combines:
    1. Market equilibrium (CAPM-implied returns)
    2. Investor views on specific assets or asset pairs
    3. Confidence levels in those views

    Mathematical Foundation:
    ------------------------
    1. Implied Equilibrium Returns:
       Π = λ * Σ * w_mkt

       where:
       - Π = implied excess returns
       - λ = risk aversion coefficient
       - Σ = covariance matrix
       - w_mkt = market cap weights

    2. Combined Returns (posterior):
       E[R] = [(τΣ)⁻¹ + P'Ω⁻¹P]⁻¹ * [(τΣ)⁻¹Π + P'Ω⁻¹Q]

       where:
       - τ = scalar (typically 0.025-0.05)
       - P = picking matrix (links views to assets)
       - Ω = diagonal uncertainty matrix of views
       - Q = views vector

    3. Posterior Covariance:
       Σ_post = Σ + [(τΣ)⁻¹ + P'Ω⁻¹P]⁻¹
    """

    def __init__(
        self,
        risk_aversion: float = 2.5,
        tau: float = 0.025,
        risk_free_rate: float = 0.02,
        max_weight: float = 0.40,
        min_weight: float = 0.0,
    ):
        """
        Initialize Black-Litterman Engine

        Args:
            risk_aversion: Market risk aversion coefficient (typically 2.5)
            tau: Uncertainty in prior (typically 0.025)
            risk_free_rate: Annual risk-free rate
            max_weight: Maximum weight for any single asset
            min_weight: Minimum weight for any single asset
        """
        self.risk_aversion = risk_aversion
        self.tau = tau
        self.risk_free_rate = risk_free_rate
        self.max_weight = max_weight
        self.min_weight = min_weight

    def calculate_market_implied_returns(
        self,
        market_weights: pd.Series,
        cov_matrix: pd.DataFrame,
    ) -> pd.Series:
        """
        Calculate implied equilibrium returns from market weights (reverse optimization)

        Π = λ * Σ * w_mkt

        Args:
            market_weights: Market capitalization weights
            cov_matrix: Covariance matrix of returns

        Returns:
            Implied equilibrium excess returns
        """
        implied_returns = self.risk_aversion * cov_matrix.dot(market_weights)
        return implied_returns

    def apply_views(
        self,
        implied_returns: pd.Series,
        cov_matrix: pd.DataFrame,
        views: List[Dict],
    ) -> Tuple[pd.Series, pd.DataFrame]:
        """
        Apply investor views to get posterior returns and covariance

        Args:
            implied_returns: Market-implied equilibrium returns
            cov_matrix: Covariance matrix
            views: List of view dictionaries with structure:
                {
                    'type': 'absolute' or 'relative',
                    'asset': 'AAPL' (for absolute) or ['AAPL', 'GOOGL'] (for relative),
                    'view': 0.15 (expected return or relative outperformance),
                    'confidence': 0.8 (0 to 1)
                }

        Returns:
            (posterior_returns, posterior_covariance)
        """
        n_assets = len(implied_returns)
        n_views = len(views)

        # Build picking matrix P (n_views x n_assets)
        P = np.zeros((n_views, n_assets))

        # Build views vector Q (n_views x 1)
        Q = np.zeros(n_views)

        # Build uncertainty matrix Ω (n_views x n_views)
        # Ω is diagonal with elements proportional to confidence
        Omega = np.zeros((n_views, n_views))

        assets = implied_returns.index.tolist()

        for i, view in enumerate(views):
            view_type = view.get("type", "absolute")
            confidence = view.get("confidence", 0.5)

            if view_type == "absolute":
                # Absolute view: asset will return X%
                asset = view["asset"]
                asset_idx = assets.index(asset)
                P[i, asset_idx] = 1.0
                Q[i] = view["view"]

            elif view_type == "relative":
                # Relative view: asset1 will outperform asset2 by X%
                asset_pair = view["asset"]
                asset1_idx = assets.index(asset_pair[0])
                asset2_idx = assets.index(asset_pair[1])
                P[i, asset1_idx] = 1.0
                P[i, asset2_idx] = -1.0
                Q[i] = view["view"]

            # Uncertainty proportional to (1 - confidence)
            # Higher confidence = lower uncertainty
            view_variance = (1.0 - confidence) * np.dot(
                P[i, :], np.dot(cov_matrix.values, P[i, :])
            )
            Omega[i, i] = view_variance

        # Calculate posterior returns
        # E[R] = [(τΣ)⁻¹ + P'Ω⁻¹P]⁻¹ * [(τΣ)⁻¹Π + P'Ω⁻¹Q]

        tau_sigma = self.tau * cov_matrix.values
        tau_sigma_inv = np.linalg.inv(tau_sigma)

        # Middle matrix
        Omega_inv = np.linalg.inv(Omega)
        middle = np.linalg.inv(tau_sigma_inv + P.T @ Omega_inv @ P)

        # Posterior returns
        posterior_returns = middle @ (
            tau_sigma_inv @ implied_returns.values + P.T @ Omega_inv @ Q
        )

        # Posterior covariance
        posterior_cov = cov_matrix.values + middle

        posterior_returns_series = pd.Series(posterior_returns, index=implied_returns.index)
        posterior_cov_df = pd.DataFrame(
            posterior_cov, index=cov_matrix.index, columns=cov_matrix.columns
        )

        return posterior_returns_series, posterior_cov_df

    def optimize_portfolio(
        self,
        expected_returns: pd.Series,
        cov_matrix: pd.DataFrame,
    ) -> Dict[str, any]:
        """
        Optimize portfolio using posterior returns

        Args:
            expected_returns: Posterior expected returns
            cov_matrix: Posterior covariance matrix

        Returns:
            Optimal portfolio weights and statistics
        """
        n_assets = len(expected_returns)

        # Initial guess: equal weights
        initial_weights = np.array([1.0 / n_assets] * n_assets)

        # Objective: maximize Sharpe ratio (minimize negative Sharpe)
        def negative_sharpe(weights):
            port_return = np.dot(weights, expected_returns.values)
            port_std = np.sqrt(np.dot(weights.T, np.dot(cov_matrix.values, weights)))
            sharpe = (port_return - self.risk_free_rate) / port_std
            return -sharpe

        # Constraints
        constraints = [{"type": "eq", "fun": lambda w: np.sum(w) - 1}]

        # Bounds
        bounds = tuple((self.min_weight, self.max_weight) for _ in range(n_assets))

        # Optimize
        result = minimize(
            negative_sharpe,
            initial_weights,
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
        port_std = np.sqrt(
            np.dot(optimal_weights.T, np.dot(cov_matrix.values, optimal_weights))
        )
        sharpe = (port_return - self.risk_free_rate) / port_std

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

    def optimize(
        self,
        prices: pd.DataFrame,
        market_weights: Optional[pd.Series] = None,
        views: Optional[List[Dict]] = None,
    ) -> Dict[str, any]:
        """
        Main Black-Litterman optimization method

        Args:
            prices: Historical prices DataFrame
            market_weights: Market cap weights (if None, use equal weights)
            views: List of investor views (if None, use only market equilibrium)

        Returns:
            Optimal portfolio configuration
        """
        logger.info("Running Black-Litterman optimization")

        # Calculate statistics
        returns = prices.pct_change().dropna()
        cov_matrix = returns.cov() * 252  # Annualized

        # Default market weights: equal
        if market_weights is None:
            market_weights = pd.Series(
                [1.0 / len(prices.columns)] * len(prices.columns),
                index=prices.columns,
            )

        # Step 1: Calculate implied equilibrium returns
        implied_returns = self.calculate_market_implied_returns(market_weights, cov_matrix)

        # Step 2: Apply views (if provided)
        if views and len(views) > 0:
            logger.info(f"Applying {len(views)} investor views")
            posterior_returns, posterior_cov = self.apply_views(
                implied_returns, cov_matrix, views
            )
        else:
            logger.info("No views provided, using equilibrium returns")
            posterior_returns = implied_returns
            posterior_cov = cov_matrix

        # Step 3: Optimize portfolio
        result = self.optimize_portfolio(posterior_returns, posterior_cov)

        result["method"] = "Black-Litterman"
        result["implied_returns"] = implied_returns.to_dict()
        result["posterior_returns"] = posterior_returns.to_dict()
        result["views_applied"] = len(views) if views else 0

        logger.info(f"Black-Litterman optimization complete. Sharpe ratio: {result['sharpe_ratio']:.4f}")

        return result
