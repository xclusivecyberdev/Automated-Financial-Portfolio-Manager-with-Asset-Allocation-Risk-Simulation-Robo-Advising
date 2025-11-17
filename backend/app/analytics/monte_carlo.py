"""
Monte Carlo Simulation Engine
Forecasts portfolio performance under different market scenarios
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging
from concurrent.futures import ProcessPoolExecutor
import multiprocessing

logger = logging.getLogger(__name__)


@dataclass
class MonteCarloResult:
    """Monte Carlo simulation results"""

    simulations: np.ndarray  # Array of simulated paths
    percentiles: Dict[int, np.ndarray]  # Percentile paths (5th, 50th, 95th)
    final_values: np.ndarray  # Final portfolio values
    statistics: Dict[str, float]  # Summary statistics
    probability_of_success: float  # P(final value > target)
    max_drawdowns: np.ndarray  # Maximum drawdown for each simulation


class MonteCarloEngine:
    """
    Monte Carlo Simulation Engine for Portfolio Forecasting

    Simulates thousands of possible future paths for a portfolio based on:
    - Expected returns
    - Volatility
    - Correlations between assets
    - Contribution schedules
    - Withdrawal schedules

    Methods:
    1. Geometric Brownian Motion (GBM) for asset prices
    2. Cholesky decomposition for correlated returns
    3. Bootstrap resampling from historical returns
    """

    def __init__(
        self,
        num_simulations: int = 10000,
        num_years: int = 30,
        periods_per_year: int = 252,  # Trading days
        confidence_levels: List[int] = [5, 25, 50, 75, 95],
    ):
        """
        Initialize Monte Carlo Engine

        Args:
            num_simulations: Number of simulation paths
            num_years: Forecast horizon in years
            periods_per_year: Number of periods per year (252 for daily, 12 for monthly)
            confidence_levels: Percentiles to calculate
        """
        self.num_simulations = num_simulations
        self.num_years = num_years
        self.periods_per_year = periods_per_year
        self.num_periods = num_years * periods_per_year
        self.confidence_levels = confidence_levels

    def simulate_gbm(
        self,
        initial_value: float,
        expected_return: float,
        volatility: float,
        dt: float = 1 / 252,
    ) -> np.ndarray:
        """
        Simulate portfolio using Geometric Brownian Motion

        dS/S = μdt + σdW

        where:
        - S = portfolio value
        - μ = expected return (drift)
        - σ = volatility
        - dW = Wiener process (random walk)

        Args:
            initial_value: Starting portfolio value
            expected_return: Annual expected return
            volatility: Annual volatility
            dt: Time step (1/252 for daily)

        Returns:
            Array of simulated paths (num_simulations x num_periods)
        """
        # Generate random returns
        random_returns = np.random.normal(
            loc=(expected_return - 0.5 * volatility**2) * dt,
            scale=volatility * np.sqrt(dt),
            size=(self.num_simulations, self.num_periods),
        )

        # Calculate cumulative returns
        cumulative_returns = np.cumsum(random_returns, axis=1)

        # Apply to initial value
        simulated_paths = initial_value * np.exp(cumulative_returns)

        # Add initial value as first column
        simulated_paths = np.column_stack(
            [np.full(self.num_simulations, initial_value), simulated_paths]
        )

        return simulated_paths

    def simulate_correlated_assets(
        self,
        initial_values: np.ndarray,
        expected_returns: np.ndarray,
        cov_matrix: np.ndarray,
        weights: np.ndarray,
        dt: float = 1 / 252,
    ) -> np.ndarray:
        """
        Simulate correlated multi-asset portfolio

        Uses Cholesky decomposition to generate correlated returns

        Args:
            initial_values: Initial values for each asset
            expected_returns: Expected returns for each asset
            cov_matrix: Covariance matrix of returns
            weights: Portfolio weights
            dt: Time step

        Returns:
            Simulated portfolio value paths
        """
        n_assets = len(initial_values)

        # Cholesky decomposition of covariance matrix
        try:
            L = np.linalg.cholesky(cov_matrix)
        except np.linalg.LinAlgError:
            # If matrix is not positive definite, use eigenvalue decomposition
            eigenvalues, eigenvectors = np.linalg.eig(cov_matrix)
            eigenvalues = np.maximum(eigenvalues, 0)  # Ensure non-negative
            L = eigenvectors @ np.diag(np.sqrt(eigenvalues))

        # Generate uncorrelated random returns
        uncorrelated_returns = np.random.normal(
            0, np.sqrt(dt), size=(self.num_simulations, self.num_periods, n_assets)
        )

        # Apply correlation structure
        correlated_returns = uncorrelated_returns @ L.T

        # Add drift
        drift = (expected_returns - 0.5 * np.diag(cov_matrix)) * dt
        correlated_returns += drift

        # Calculate asset paths
        cumulative_returns = np.cumsum(correlated_returns, axis=1)
        asset_paths = initial_values * np.exp(cumulative_returns)

        # Calculate portfolio value
        portfolio_paths = np.sum(asset_paths * weights, axis=2)

        # Add initial value
        initial_portfolio_value = np.sum(initial_values * weights)
        portfolio_paths = np.column_stack(
            [
                np.full(self.num_simulations, initial_portfolio_value),
                portfolio_paths,
            ]
        )

        return portfolio_paths

    def simulate_bootstrap(
        self,
        initial_value: float,
        historical_returns: np.ndarray,
        block_size: int = 20,
    ) -> np.ndarray:
        """
        Bootstrap simulation from historical returns

        Uses block bootstrap to preserve autocorrelation

        Args:
            initial_value: Starting portfolio value
            historical_returns: Historical return series
            block_size: Size of blocks for block bootstrap

        Returns:
            Simulated portfolio paths
        """
        n_returns = len(historical_returns)
        n_blocks = self.num_periods // block_size

        simulated_paths = np.zeros((self.num_simulations, self.num_periods + 1))
        simulated_paths[:, 0] = initial_value

        for sim in range(self.num_simulations):
            # Sample random blocks
            block_starts = np.random.randint(
                0, n_returns - block_size, size=n_blocks + 1
            )

            returns = []
            for start in block_starts:
                block = historical_returns[start : start + block_size]
                returns.extend(block)

            # Trim to exact size
            returns = returns[: self.num_periods]

            # Calculate cumulative returns
            cumulative = np.cumprod(1 + np.array(returns))
            simulated_paths[sim, 1:] = initial_value * cumulative

        return simulated_paths

    def simulate_with_contributions(
        self,
        initial_value: float,
        expected_return: float,
        volatility: float,
        monthly_contribution: float = 0.0,
        contribution_growth_rate: float = 0.0,
    ) -> np.ndarray:
        """
        Simulate portfolio with regular contributions

        Args:
            initial_value: Starting value
            expected_return: Annual expected return
            volatility: Annual volatility
            monthly_contribution: Monthly contribution amount
            contribution_growth_rate: Annual growth rate of contributions

        Returns:
            Simulated paths with contributions
        """
        dt = 1 / self.periods_per_year

        # Generate returns
        random_returns = np.random.normal(
            loc=(expected_return - 0.5 * volatility**2) * dt,
            scale=volatility * np.sqrt(dt),
            size=(self.num_simulations, self.num_periods),
        )

        # Initialize paths
        paths = np.zeros((self.num_simulations, self.num_periods + 1))
        paths[:, 0] = initial_value

        # Simulate with contributions
        for t in range(self.num_periods):
            # Add contribution (convert monthly to per-period)
            if self.periods_per_year == 252:  # Daily
                contribution = monthly_contribution / 21  # ~21 trading days per month
            else:
                contribution = monthly_contribution

            # Grow contribution
            year = t / self.periods_per_year
            current_contribution = contribution * (
                (1 + contribution_growth_rate) ** year
            )

            # Update portfolio value
            paths[:, t + 1] = (paths[:, t] + current_contribution) * np.exp(
                random_returns[:, t]
            )

        return paths

    def calculate_drawdowns(self, paths: np.ndarray) -> np.ndarray:
        """
        Calculate maximum drawdown for each simulation path

        Args:
            paths: Simulated paths

        Returns:
            Maximum drawdown for each path
        """
        # Calculate running maximum
        running_max = np.maximum.accumulate(paths, axis=1)

        # Calculate drawdown at each point
        drawdowns = (paths - running_max) / running_max

        # Get maximum drawdown for each path
        max_drawdowns = np.min(drawdowns, axis=1)

        return max_drawdowns

    def calculate_percentiles(
        self, paths: np.ndarray
    ) -> Dict[int, np.ndarray]:
        """
        Calculate percentile paths

        Args:
            paths: Simulated paths

        Returns:
            Dictionary of percentile paths
        """
        percentiles = {}

        for level in self.confidence_levels:
            percentiles[level] = np.percentile(paths, level, axis=0)

        return percentiles

    def simulate(
        self,
        initial_value: float,
        expected_return: float,
        volatility: float,
        monthly_contribution: float = 0.0,
        contribution_growth_rate: float = 0.0,
        target_value: Optional[float] = None,
        method: str = "gbm",
        **kwargs,
    ) -> MonteCarloResult:
        """
        Run Monte Carlo simulation

        Args:
            initial_value: Starting portfolio value
            expected_return: Annual expected return
            volatility: Annual volatility
            monthly_contribution: Monthly contribution
            contribution_growth_rate: Annual growth rate of contributions
            target_value: Target value for probability of success calculation
            method: Simulation method ('gbm', 'bootstrap')
            **kwargs: Additional method-specific arguments

        Returns:
            MonteCarloResult object
        """
        logger.info(
            f"Running Monte Carlo simulation: {self.num_simulations} simulations, "
            f"{self.num_years} years"
        )

        # Run simulation based on method
        if method == "gbm":
            if monthly_contribution > 0:
                paths = self.simulate_with_contributions(
                    initial_value,
                    expected_return,
                    volatility,
                    monthly_contribution,
                    contribution_growth_rate,
                )
            else:
                paths = self.simulate_gbm(
                    initial_value, expected_return, volatility
                )

        elif method == "bootstrap":
            historical_returns = kwargs.get("historical_returns")
            if historical_returns is None:
                raise ValueError("historical_returns required for bootstrap method")

            paths = self.simulate_bootstrap(initial_value, historical_returns)

        else:
            raise ValueError(f"Unknown simulation method: {method}")

        # Calculate statistics
        final_values = paths[:, -1]
        percentiles = self.calculate_percentiles(paths)
        max_drawdowns = self.calculate_drawdowns(paths)

        # Calculate probability of success
        if target_value:
            probability_of_success = np.mean(final_values >= target_value)
        else:
            probability_of_success = None

        statistics = {
            "mean_final_value": float(np.mean(final_values)),
            "median_final_value": float(np.median(final_values)),
            "std_final_value": float(np.std(final_values)),
            "min_final_value": float(np.min(final_values)),
            "max_final_value": float(np.max(final_values)),
            "mean_drawdown": float(np.mean(max_drawdowns)),
            "worst_drawdown": float(np.min(max_drawdowns)),
        }

        logger.info(
            f"Simulation complete. Mean final value: ${statistics['mean_final_value']:,.2f}"
        )

        return MonteCarloResult(
            simulations=paths,
            percentiles=percentiles,
            final_values=final_values,
            statistics=statistics,
            probability_of_success=probability_of_success,
            max_drawdowns=max_drawdowns,
        )
