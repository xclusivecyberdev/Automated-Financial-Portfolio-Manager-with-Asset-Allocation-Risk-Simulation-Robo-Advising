"""
Risk Metrics Calculator
Comprehensive risk analytics including Sharpe, Beta, VaR, drawdowns, and more
"""
import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class RiskMetricsCalculator:
    """
    Calculate comprehensive risk metrics for portfolios

    Metrics:
    - Sharpe Ratio: Risk-adjusted return
    - Sortino Ratio: Downside risk-adjusted return
    - Beta: Market sensitivity
    - Alpha: Excess return vs benchmark
    - Value at Risk (VaR): Maximum loss at confidence level
    - Conditional VaR (CVaR): Expected loss beyond VaR
    - Maximum Drawdown: Largest peak-to-trough decline
    - Calmar Ratio: Return / Max Drawdown
    - Information Ratio: Active return / tracking error
    - Treynor Ratio: Excess return / Beta
    """

    def __init__(self, risk_free_rate: float = 0.02):
        """
        Initialize Risk Metrics Calculator

        Args:
            risk_free_rate: Annual risk-free rate
        """
        self.risk_free_rate = risk_free_rate

    def sharpe_ratio(
        self,
        returns: pd.Series,
        risk_free_rate: Optional[float] = None,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Sharpe Ratio

        SR = (R_p - R_f) / σ_p

        Args:
            returns: Return series
            risk_free_rate: Risk-free rate (annual)
            periods_per_year: Number of periods per year for annualization

        Returns:
            Sharpe ratio
        """
        rf = risk_free_rate if risk_free_rate is not None else self.risk_free_rate

        # Annualized excess return
        excess_returns = returns - rf / periods_per_year
        annualized_excess_return = excess_returns.mean() * periods_per_year

        # Annualized volatility
        annualized_volatility = returns.std() * np.sqrt(periods_per_year)

        if annualized_volatility == 0:
            return 0.0

        sharpe = annualized_excess_return / annualized_volatility

        return float(sharpe)

    def sortino_ratio(
        self,
        returns: pd.Series,
        risk_free_rate: Optional[float] = None,
        target_return: float = 0.0,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Sortino Ratio (uses downside deviation instead of total volatility)

        SR = (R_p - R_f) / σ_downside

        Args:
            returns: Return series
            risk_free_rate: Risk-free rate
            target_return: Target return (default 0)
            periods_per_year: Periods per year

        Returns:
            Sortino ratio
        """
        rf = risk_free_rate if risk_free_rate is not None else self.risk_free_rate

        # Excess return
        excess_return = (returns.mean() - rf / periods_per_year) * periods_per_year

        # Downside deviation
        downside_returns = returns[returns < target_return]
        downside_deviation = downside_returns.std() * np.sqrt(periods_per_year)

        if downside_deviation == 0:
            return 0.0

        sortino = excess_return / downside_deviation

        return float(sortino)

    def beta(
        self,
        portfolio_returns: pd.Series,
        benchmark_returns: pd.Series,
    ) -> float:
        """
        Calculate Beta (market sensitivity)

        β = Cov(R_p, R_m) / Var(R_m)

        Args:
            portfolio_returns: Portfolio return series
            benchmark_returns: Benchmark return series

        Returns:
            Beta coefficient
        """
        # Align series
        aligned = pd.DataFrame(
            {"portfolio": portfolio_returns, "benchmark": benchmark_returns}
        ).dropna()

        if len(aligned) < 2:
            return 1.0

        # Calculate covariance and variance
        covariance = aligned["portfolio"].cov(aligned["benchmark"])
        benchmark_variance = aligned["benchmark"].var()

        if benchmark_variance == 0:
            return 0.0

        beta_value = covariance / benchmark_variance

        return float(beta_value)

    def alpha(
        self,
        portfolio_returns: pd.Series,
        benchmark_returns: pd.Series,
        risk_free_rate: Optional[float] = None,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Alpha (Jensen's Alpha)

        α = R_p - [R_f + β(R_m - R_f)]

        Args:
            portfolio_returns: Portfolio return series
            benchmark_returns: Benchmark return series
            risk_free_rate: Risk-free rate
            periods_per_year: Periods per year

        Returns:
            Alpha (annualized)
        """
        rf = risk_free_rate if risk_free_rate is not None else self.risk_free_rate

        # Calculate beta
        beta_value = self.beta(portfolio_returns, benchmark_returns)

        # Annualized returns
        portfolio_return = portfolio_returns.mean() * periods_per_year
        benchmark_return = benchmark_returns.mean() * periods_per_year

        # Alpha = actual return - expected return (CAPM)
        expected_return = rf + beta_value * (benchmark_return - rf)
        alpha_value = portfolio_return - expected_return

        return float(alpha_value)

    def value_at_risk(
        self,
        returns: pd.Series,
        confidence_level: float = 0.95,
        method: str = "historical",
    ) -> float:
        """
        Calculate Value at Risk (VaR)

        VaR = -Percentile(returns, 1 - confidence_level)

        Args:
            returns: Return series
            confidence_level: Confidence level (0.95 = 95%)
            method: 'historical' or 'parametric'

        Returns:
            VaR value (positive number representing maximum loss)
        """
        if method == "historical":
            # Historical VaR
            var = -np.percentile(returns, (1 - confidence_level) * 100)

        elif method == "parametric":
            # Parametric VaR (assuming normal distribution)
            mean = returns.mean()
            std = returns.std()
            z_score = stats.norm.ppf(1 - confidence_level)
            var = -(mean + z_score * std)

        else:
            raise ValueError(f"Unknown VaR method: {method}")

        return float(var)

    def conditional_var(
        self,
        returns: pd.Series,
        confidence_level: float = 0.95,
    ) -> float:
        """
        Calculate Conditional Value at Risk (CVaR / Expected Shortfall)

        CVaR = E[returns | returns < -VaR]

        Args:
            returns: Return series
            confidence_level: Confidence level

        Returns:
            CVaR value
        """
        var = self.value_at_risk(returns, confidence_level, method="historical")
        cvar = -returns[returns < -var].mean()

        return float(cvar)

    def maximum_drawdown(
        self,
        prices: pd.Series,
        return_series: bool = False,
    ) -> Union[float, Tuple[float, pd.Series]]:
        """
        Calculate Maximum Drawdown

        MDD = max(Peak - Trough) / Peak

        Args:
            prices: Price series
            return_series: If True, return drawdown series

        Returns:
            Maximum drawdown (and optionally drawdown series)
        """
        # Calculate running maximum
        running_max = prices.expanding().max()

        # Calculate drawdown at each point
        drawdown = (prices - running_max) / running_max

        # Maximum drawdown
        max_dd = drawdown.min()

        if return_series:
            return float(max_dd), drawdown
        else:
            return float(max_dd)

    def calmar_ratio(
        self,
        returns: pd.Series,
        prices: pd.Series,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Calmar Ratio

        Calmar = Annualized Return / |Maximum Drawdown|

        Args:
            returns: Return series
            prices: Price series
            periods_per_year: Periods per year

        Returns:
            Calmar ratio
        """
        annualized_return = returns.mean() * periods_per_year
        max_dd = abs(self.maximum_drawdown(prices))

        if max_dd == 0:
            return 0.0

        calmar = annualized_return / max_dd

        return float(calmar)

    def information_ratio(
        self,
        portfolio_returns: pd.Series,
        benchmark_returns: pd.Series,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Information Ratio

        IR = Active Return / Tracking Error
        where Active Return = R_p - R_b

        Args:
            portfolio_returns: Portfolio return series
            benchmark_returns: Benchmark return series
            periods_per_year: Periods per year

        Returns:
            Information ratio
        """
        # Active returns
        active_returns = portfolio_returns - benchmark_returns

        # Annualized active return
        annualized_active_return = active_returns.mean() * periods_per_year

        # Tracking error (annualized std of active returns)
        tracking_error = active_returns.std() * np.sqrt(periods_per_year)

        if tracking_error == 0:
            return 0.0

        ir = annualized_active_return / tracking_error

        return float(ir)

    def treynor_ratio(
        self,
        portfolio_returns: pd.Series,
        benchmark_returns: pd.Series,
        risk_free_rate: Optional[float] = None,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate Treynor Ratio

        TR = (R_p - R_f) / β

        Args:
            portfolio_returns: Portfolio return series
            benchmark_returns: Benchmark return series
            risk_free_rate: Risk-free rate
            periods_per_year: Periods per year

        Returns:
            Treynor ratio
        """
        rf = risk_free_rate if risk_free_rate is not None else self.risk_free_rate

        # Annualized excess return
        excess_return = (portfolio_returns.mean() - rf / periods_per_year) * periods_per_year

        # Beta
        beta_value = self.beta(portfolio_returns, benchmark_returns)

        if beta_value == 0:
            return 0.0

        treynor = excess_return / beta_value

        return float(treynor)

    def volatility(
        self,
        returns: pd.Series,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate annualized volatility

        Args:
            returns: Return series
            periods_per_year: Periods per year

        Returns:
            Annualized volatility
        """
        vol = returns.std() * np.sqrt(periods_per_year)
        return float(vol)

    def downside_volatility(
        self,
        returns: pd.Series,
        target_return: float = 0.0,
        periods_per_year: int = 252,
    ) -> float:
        """
        Calculate downside volatility (semi-deviation)

        Args:
            returns: Return series
            target_return: Target/minimum acceptable return
            periods_per_year: Periods per year

        Returns:
            Annualized downside volatility
        """
        downside_returns = returns[returns < target_return]
        downside_vol = downside_returns.std() * np.sqrt(periods_per_year)
        return float(downside_vol)

    def calculate_all_metrics(
        self,
        portfolio_returns: pd.Series,
        portfolio_prices: pd.Series,
        benchmark_returns: Optional[pd.Series] = None,
        periods_per_year: int = 252,
    ) -> Dict[str, float]:
        """
        Calculate all risk metrics

        Args:
            portfolio_returns: Portfolio return series
            portfolio_prices: Portfolio price/value series
            benchmark_returns: Benchmark return series (optional)
            periods_per_year: Periods per year

        Returns:
            Dictionary of all risk metrics
        """
        metrics = {
            # Return metrics
            "total_return": float((portfolio_prices.iloc[-1] / portfolio_prices.iloc[0] - 1)),
            "annualized_return": float(portfolio_returns.mean() * periods_per_year),

            # Risk metrics
            "volatility": self.volatility(portfolio_returns, periods_per_year),
            "downside_volatility": self.downside_volatility(
                portfolio_returns, 0.0, periods_per_year
            ),

            # Risk-adjusted metrics
            "sharpe_ratio": self.sharpe_ratio(
                portfolio_returns, periods_per_year=periods_per_year
            ),
            "sortino_ratio": self.sortino_ratio(
                portfolio_returns, periods_per_year=periods_per_year
            ),

            # Drawdown metrics
            "max_drawdown": self.maximum_drawdown(portfolio_prices),
            "calmar_ratio": self.calmar_ratio(
                portfolio_returns, portfolio_prices, periods_per_year
            ),

            # VaR metrics
            "var_95": self.value_at_risk(portfolio_returns, 0.95),
            "cvar_95": self.conditional_var(portfolio_returns, 0.95),
            "var_99": self.value_at_risk(portfolio_returns, 0.99),
            "cvar_99": self.conditional_var(portfolio_returns, 0.99),
        }

        # Benchmark-relative metrics
        if benchmark_returns is not None:
            metrics.update(
                {
                    "beta": self.beta(portfolio_returns, benchmark_returns),
                    "alpha": self.alpha(
                        portfolio_returns,
                        benchmark_returns,
                        periods_per_year=periods_per_year,
                    ),
                    "information_ratio": self.information_ratio(
                        portfolio_returns, benchmark_returns, periods_per_year
                    ),
                    "treynor_ratio": self.treynor_ratio(
                        portfolio_returns,
                        benchmark_returns,
                        periods_per_year=periods_per_year,
                    ),
                }
            )

        return metrics


# Singleton instance
risk_calculator = RiskMetricsCalculator()
