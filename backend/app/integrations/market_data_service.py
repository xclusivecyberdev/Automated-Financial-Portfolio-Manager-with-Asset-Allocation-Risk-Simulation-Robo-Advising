"""
Market Data Service
Integrates multiple data sources for stocks, bonds, crypto, ETFs, forex, and commodities
"""
import aiohttp
import yfinance as yf
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union
from datetime import datetime, timedelta
import logging
from functools import lru_cache
import asyncio

from app.core.config import settings

logger = logging.getLogger(__name__)


class MarketDataService:
    """
    Unified market data service supporting multiple asset classes

    Data Sources:
    - Yahoo Finance: Stocks, ETFs, Indices, Forex
    - Alpha Vantage: Stocks, Forex, Crypto
    - CoinGecko: Cryptocurrency
    """

    def __init__(self):
        self.alpha_vantage_key = settings.ALPHA_VANTAGE_API_KEY
        self.polygon_key = settings.POLYGON_API_KEY
        self.coingecko_key = settings.COINGECKO_API_KEY

    async def get_quote(self, symbol: str, asset_class: str = "stock") -> Dict:
        """
        Get real-time quote for a symbol

        Args:
            symbol: Asset symbol
            asset_class: Type of asset (stock, crypto, forex, etc.)

        Returns:
            Quote data with price, change, volume, etc.
        """
        try:
            if asset_class == "crypto":
                return await self._get_crypto_quote(symbol)
            else:
                return await self._get_yfinance_quote(symbol)

        except Exception as e:
            logger.error(f"Error fetching quote for {symbol}: {e}")
            raise

    async def _get_yfinance_quote(self, symbol: str) -> Dict:
        """Get quote from Yahoo Finance"""
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info

            return {
                "symbol": symbol,
                "price": info.get("currentPrice") or info.get("regularMarketPrice", 0),
                "previous_close": info.get("previousClose", 0),
                "change": info.get("regularMarketChange", 0),
                "change_percent": info.get("regularMarketChangePercent", 0),
                "volume": info.get("volume", 0),
                "market_cap": info.get("marketCap"),
                "name": info.get("longName") or info.get("shortName"),
                "currency": info.get("currency", "USD"),
                "timestamp": datetime.now().isoformat(),
            }

        except Exception as e:
            logger.error(f"Error fetching Yahoo Finance quote for {symbol}: {e}")
            raise

    async def _get_crypto_quote(self, symbol: str) -> Dict:
        """Get cryptocurrency quote from CoinGecko"""
        try:
            # Remove common crypto suffixes
            symbol = symbol.replace("-USD", "").replace("USDT", "").lower()

            url = f"https://api.coingecko.com/api/v3/simple/price"
            params = {
                "ids": symbol,
                "vs_currencies": "usd",
                "include_24hr_change": "true",
                "include_market_cap": "true",
                "include_24hr_vol": "true",
            }

            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    data = await response.json()

                    if symbol in data:
                        crypto_data = data[symbol]
                        return {
                            "symbol": symbol.upper(),
                            "price": crypto_data.get("usd", 0),
                            "change_percent": crypto_data.get("usd_24h_change", 0),
                            "market_cap": crypto_data.get("usd_market_cap"),
                            "volume": crypto_data.get("usd_24h_vol"),
                            "currency": "USD",
                            "timestamp": datetime.now().isoformat(),
                        }
                    else:
                        raise ValueError(f"Crypto symbol {symbol} not found")

        except Exception as e:
            logger.error(f"Error fetching crypto quote for {symbol}: {e}")
            raise

    def get_historical_data(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "1y",
        interval: str = "1d",
    ) -> pd.DataFrame:
        """
        Get historical price data

        Args:
            symbol: Asset symbol
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            period: Period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo)

        Returns:
            DataFrame with OHLCV data
        """
        try:
            ticker = yf.Ticker(symbol)

            if start_date and end_date:
                data = ticker.history(start=start_date, end=end_date, interval=interval)
            else:
                data = ticker.history(period=period, interval=interval)

            if data.empty:
                logger.warning(f"No historical data found for {symbol}")

            return data

        except Exception as e:
            logger.error(f"Error fetching historical data for {symbol}: {e}")
            raise

    def get_multiple_historical_data(
        self,
        symbols: List[str],
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "1y",
    ) -> pd.DataFrame:
        """
        Get historical data for multiple symbols

        Args:
            symbols: List of symbols
            start_date: Start date
            end_date: End date
            period: Period

        Returns:
            DataFrame with close prices for all symbols
        """
        try:
            prices = {}

            for symbol in symbols:
                data = self.get_historical_data(
                    symbol,
                    start_date=start_date,
                    end_date=end_date,
                    period=period,
                )

                if not data.empty:
                    prices[symbol] = data["Close"]

            return pd.DataFrame(prices)

        except Exception as e:
            logger.error(f"Error fetching multiple historical data: {e}")
            raise

    async def search_symbol(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search for symbols

        Args:
            query: Search query
            limit: Maximum results

        Returns:
            List of matching symbols
        """
        try:
            # Using Yahoo Finance search
            import yfinance as yf

            # yfinance doesn't have built-in search, so we'll do a simple lookup
            # In production, use a proper search API like Alpha Vantage or Polygon

            results = []

            # Try direct lookup
            try:
                ticker = yf.Ticker(query.upper())
                info = ticker.info

                if info:
                    results.append(
                        {
                            "symbol": query.upper(),
                            "name": info.get("longName") or info.get("shortName", ""),
                            "type": info.get("quoteType", "EQUITY"),
                            "exchange": info.get("exchange", ""),
                        }
                    )
            except:
                pass

            return results[:limit]

        except Exception as e:
            logger.error(f"Error searching symbol {query}: {e}")
            return []

    def get_fundamentals(self, symbol: str) -> Dict:
        """
        Get fundamental data for a stock

        Args:
            symbol: Stock symbol

        Returns:
            Fundamental data dictionary
        """
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info

            return {
                "symbol": symbol,
                "market_cap": info.get("marketCap"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "price_to_book": info.get("priceToBook"),
                "dividend_yield": info.get("dividendYield"),
                "roe": info.get("returnOnEquity"),
                "debt_to_equity": info.get("debtToEquity"),
                "beta": info.get("beta"),
                "52_week_high": info.get("fiftyTwoWeekHigh"),
                "52_week_low": info.get("fiftyTwoWeekLow"),
                "earnings_growth": info.get("earningsGrowth"),
                "revenue_growth": info.get("revenueGrowth"),
                "profit_margin": info.get("profitMargins"),
                "operating_margin": info.get("operatingMargins"),
            }

        except Exception as e:
            logger.error(f"Error fetching fundamentals for {symbol}: {e}")
            raise

    def get_market_indices(self) -> Dict[str, float]:
        """
        Get major market indices

        Returns:
            Dictionary of index symbols and prices
        """
        indices = {
            "^GSPC": "S&P 500",
            "^DJI": "Dow Jones",
            "^IXIC": "NASDAQ",
            "^RUT": "Russell 2000",
            "^VIX": "VIX",
        }

        results = {}

        for symbol, name in indices.items():
            try:
                ticker = yf.Ticker(symbol)
                info = ticker.info
                results[name] = {
                    "symbol": symbol,
                    "price": info.get("regularMarketPrice", 0),
                    "change_percent": info.get("regularMarketChangePercent", 0),
                }
            except Exception as e:
                logger.error(f"Error fetching index {symbol}: {e}")

        return results

    def calculate_correlation_matrix(
        self,
        symbols: List[str],
        period: str = "1y",
    ) -> pd.DataFrame:
        """
        Calculate correlation matrix for symbols

        Args:
            symbols: List of symbols
            period: Historical period

        Returns:
            Correlation matrix
        """
        try:
            prices = self.get_multiple_historical_data(symbols, period=period)
            returns = prices.pct_change().dropna()
            correlation = returns.corr()

            return correlation

        except Exception as e:
            logger.error(f"Error calculating correlation matrix: {e}")
            raise

    @lru_cache(maxsize=128)
    def get_risk_free_rate(self) -> float:
        """
        Get current risk-free rate (10-year Treasury yield)

        Returns:
            Risk-free rate as decimal
        """
        try:
            ticker = yf.Ticker("^TNX")  # 10-year Treasury
            info = ticker.info
            rate = info.get("regularMarketPrice", 2.0) / 100  # Convert to decimal

            return rate

        except Exception as e:
            logger.warning(f"Error fetching risk-free rate: {e}. Using default 2%")
            return 0.02


# Singleton instance
market_data_service = MarketDataService()
