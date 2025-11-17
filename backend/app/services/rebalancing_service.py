"""
Portfolio Rebalancing Service
Implements various rebalancing strategies
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class RebalancingService:
    """
    Portfolio Rebalancing Service

    Strategies:
    1. Periodic: Rebalance at fixed intervals (monthly, quarterly, annually)
    2. Threshold-Based: Rebalance when any asset deviates beyond threshold
    3. Drift-Based: Rebalance when overall drift exceeds tolerance
    4. Tax-Loss Harvesting: Opportunistic rebalancing to realize losses
    """

    def __init__(self, transaction_cost: float = 0.001):
        """
        Initialize Rebalancing Service

        Args:
            transaction_cost: Transaction cost as percentage (0.001 = 0.1%)
        """
        self.transaction_cost = transaction_cost

    def calculate_drift(
        self,
        current_weights: Dict[str, float],
        target_weights: Dict[str, float],
    ) -> Dict[str, float]:
        """
        Calculate drift from target allocation

        Args:
            current_weights: Current portfolio weights
            target_weights: Target portfolio weights

        Returns:
            Dictionary of drift for each asset
        """
        drift = {}

        for asset in target_weights:
            current = current_weights.get(asset, 0.0)
            target = target_weights.get(asset, 0.0)
            drift[asset] = current - target

        return drift

    def needs_rebalancing_threshold(
        self,
        current_weights: Dict[str, float],
        target_weights: Dict[str, float],
        threshold: float = 0.05,
    ) -> Tuple[bool, Dict[str, float]]:
        """
        Check if rebalancing needed based on threshold

        Args:
            current_weights: Current weights
            target_weights: Target weights
            threshold: Maximum allowed deviation (default 5%)

        Returns:
            (needs_rebalancing, drift_dict)
        """
        drift = self.calculate_drift(current_weights, target_weights)

        # Check if any asset exceeds threshold
        needs_rebalancing = any(abs(d) > threshold for d in drift.values())

        return needs_rebalancing, drift

    def needs_rebalancing_drift(
        self,
        current_weights: Dict[str, float],
        target_weights: Dict[str, float],
        max_total_drift: float = 0.10,
    ) -> Tuple[bool, float]:
        """
        Check if rebalancing needed based on total drift

        Args:
            current_weights: Current weights
            target_weights: Target weights
            max_total_drift: Maximum total drift (default 10%)

        Returns:
            (needs_rebalancing, total_drift)
        """
        drift = self.calculate_drift(current_weights, target_weights)

        # Calculate total absolute drift
        total_drift = sum(abs(d) for d in drift.values()) / 2  # Divide by 2 to avoid double counting

        needs_rebalancing = total_drift > max_total_drift

        return needs_rebalancing, total_drift

    def calculate_rebalancing_trades(
        self,
        current_holdings: Dict[str, float],  # symbol -> quantity
        current_prices: Dict[str, float],  # symbol -> price
        target_weights: Dict[str, float],  # symbol -> weight
        cash_available: float = 0.0,
    ) -> Dict[str, Dict]:
        """
        Calculate trades needed to rebalance portfolio

        Args:
            current_holdings: Current holdings (shares/units)
            current_prices: Current prices
            target_weights: Target weights
            cash_available: Available cash

        Returns:
            Dictionary of trades: symbol -> {action, quantity, value}
        """
        # Calculate current portfolio value
        portfolio_value = sum(
            current_holdings.get(symbol, 0) * current_prices[symbol]
            for symbol in current_prices
        )
        portfolio_value += cash_available

        # Calculate target values
        target_values = {
            symbol: weight * portfolio_value for symbol, weight in target_weights.items()
        }

        # Calculate current values
        current_values = {
            symbol: current_holdings.get(symbol, 0) * current_prices[symbol]
            for symbol in current_prices
        }

        # Calculate trades
        trades = {}

        for symbol in target_weights:
            current_value = current_values.get(symbol, 0)
            target_value = target_values[symbol]
            difference = target_value - current_value

            # Account for transaction costs
            if abs(difference) > portfolio_value * self.transaction_cost:
                price = current_prices[symbol]
                quantity = difference / price

                if quantity > 0:
                    action = "buy"
                else:
                    action = "sell"
                    quantity = abs(quantity)

                trades[symbol] = {
                    "action": action,
                    "quantity": round(quantity, 6),
                    "value": abs(difference),
                    "price": price,
                    "target_value": target_value,
                    "current_value": current_value,
                }

        # Calculate total transaction costs
        total_trade_value = sum(trade["value"] for trade in trades.values())
        total_cost = total_trade_value * self.transaction_cost

        return {
            "trades": trades,
            "total_cost": total_cost,
            "portfolio_value": portfolio_value,
        }

    def periodic_rebalancing(
        self,
        last_rebalance_date: datetime,
        frequency: str = "quarterly",
    ) -> bool:
        """
        Check if periodic rebalancing is due

        Args:
            last_rebalance_date: Date of last rebalancing
            frequency: 'monthly', 'quarterly', 'annually'

        Returns:
            True if rebalancing is due
        """
        now = datetime.now()
        days_since_rebalance = (now - last_rebalance_date).days

        if frequency == "monthly":
            return days_since_rebalance >= 30
        elif frequency == "quarterly":
            return days_since_rebalance >= 90
        elif frequency == "annually":
            return days_since_rebalance >= 365
        else:
            raise ValueError(f"Unknown frequency: {frequency}")

    def tax_loss_harvesting_opportunities(
        self,
        holdings: Dict[str, Dict],  # symbol -> {quantity, avg_cost, current_price}
        min_loss_threshold: float = 0.05,  # Minimum 5% loss
        min_holding_period_days: int = 31,  # Avoid wash sale rule
    ) -> List[Dict]:
        """
        Identify tax-loss harvesting opportunities

        Args:
            holdings: Current holdings with cost basis
            min_loss_threshold: Minimum loss percentage to consider
            min_holding_period_days: Minimum holding period (wash sale rule)

        Returns:
            List of opportunities with potential tax savings
        """
        opportunities = []

        for symbol, holding in holdings.items():
            quantity = holding["quantity"]
            avg_cost = holding["avg_cost"]
            current_price = holding["current_price"]
            holding_days = holding.get("holding_days", 0)

            # Calculate loss
            cost_basis = quantity * avg_cost
            current_value = quantity * current_price
            loss = cost_basis - current_value
            loss_pct = loss / cost_basis if cost_basis > 0 else 0

            # Check if opportunity exists
            if (
                loss_pct >= min_loss_threshold
                and holding_days >= min_holding_period_days
            ):
                opportunities.append(
                    {
                        "symbol": symbol,
                        "quantity": quantity,
                        "cost_basis": cost_basis,
                        "current_value": current_value,
                        "loss": loss,
                        "loss_pct": loss_pct,
                        "tax_benefit": loss * 0.24,  # Assume 24% tax rate
                    }
                )

        # Sort by potential tax benefit
        opportunities.sort(key=lambda x: x["tax_benefit"], reverse=True)

        return opportunities

    def smart_rebalancing(
        self,
        current_holdings: Dict[str, float],
        current_prices: Dict[str, float],
        target_weights: Dict[str, float],
        cash_available: float,
        cost_basis: Optional[Dict[str, float]] = None,
        capital_gains_rate: float = 0.20,
    ) -> Dict:
        """
        Smart rebalancing that considers tax implications

        Args:
            current_holdings: Current holdings
            current_prices: Current prices
            target_weights: Target weights
            cash_available: Available cash
            cost_basis: Cost basis for each holding
            capital_gains_rate: Capital gains tax rate

        Returns:
            Rebalancing plan with trades and tax implications
        """
        # Calculate basic trades
        rebalance_plan = self.calculate_rebalancing_trades(
            current_holdings, current_prices, target_weights, cash_available
        )

        # If cost basis provided, calculate tax implications
        if cost_basis:
            for symbol, trade in rebalance_plan["trades"].items():
                if trade["action"] == "sell":
                    # Calculate capital gain/loss
                    avg_cost = cost_basis.get(symbol, trade["price"])
                    quantity_sold = trade["quantity"]

                    proceeds = quantity_sold * trade["price"]
                    cost = quantity_sold * avg_cost
                    capital_gain = proceeds - cost

                    if capital_gain > 0:
                        tax = capital_gain * capital_gains_rate
                        trade["capital_gain"] = capital_gain
                        trade["tax_impact"] = tax
                    else:
                        trade["capital_loss"] = abs(capital_gain)
                        trade["tax_benefit"] = abs(capital_gain) * capital_gains_rate

            # Calculate total tax impact
            total_tax_impact = sum(
                trade.get("tax_impact", 0) - trade.get("tax_benefit", 0)
                for trade in rebalance_plan["trades"].values()
            )

            rebalance_plan["total_tax_impact"] = total_tax_impact

        return rebalance_plan

    def recommend_rebalancing_strategy(
        self,
        portfolio_value: float,
        risk_profile: str,
        time_horizon_years: int,
    ) -> Dict[str, any]:
        """
        Recommend appropriate rebalancing strategy

        Args:
            portfolio_value: Portfolio value
            risk_profile: conservative, balanced, aggressive
            time_horizon_years: Investment time horizon

        Returns:
            Recommended strategy parameters
        """
        recommendations = {}

        # Frequency based on risk profile
        if risk_profile == "conservative":
            recommendations["frequency"] = "annually"
            recommendations["threshold"] = 0.10  # 10%
        elif risk_profile == "balanced":
            recommendations["frequency"] = "quarterly"
            recommendations["threshold"] = 0.07  # 7%
        else:  # aggressive
            recommendations["frequency"] = "quarterly"
            recommendations["threshold"] = 0.05  # 5%

        # Adjust for portfolio size
        if portfolio_value < 10000:
            recommendations["frequency"] = "annually"  # Minimize costs

        # Adjust for time horizon
        if time_horizon_years > 20:
            recommendations["enable_tax_loss_harvesting"] = True
        else:
            recommendations["enable_tax_loss_harvesting"] = False

        return recommendations


# Singleton instance
rebalancing_service = RebalancingService()
