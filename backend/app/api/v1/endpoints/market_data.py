"""
Market data endpoints
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional

from app.integrations.market_data_service import market_data_service

router = APIRouter()


@router.get("/quote/{symbol}")
async def get_quote(symbol: str, asset_class: str = "stock"):
    """
    Get real-time quote for a symbol

    **Asset Classes:**
    - stock: Stocks and ETFs
    - crypto: Cryptocurrencies
    - forex: Foreign exchange
    """
    try:
        quote = await market_data_service.get_quote(symbol, asset_class)
        return quote
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Quote not found: {str(e)}")


@router.get("/historical/{symbol}")
async def get_historical(
    symbol: str,
    period: str = "1y",
    interval: str = "1d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
):
    """
    Get historical price data

    **Periods:** 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max

    **Intervals:** 1m, 5m, 15m, 30m, 1h, 1d, 1wk, 1mo
    """
    try:
        data = market_data_service.get_historical_data(
            symbol,
            start_date=start_date,
            end_date=end_date,
            period=period,
            interval=interval,
        )

        if data.empty:
            raise HTTPException(status_code=404, detail="No data found")

        return {
            "symbol": symbol,
            "data": data.reset_index().to_dict(orient="records"),
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data fetch failed: {str(e)}")


@router.get("/search")
async def search_symbols(query: str = Query(..., min_length=1), limit: int = 10):
    """
    Search for symbols by name or ticker
    """
    try:
        results = await market_data_service.search_symbol(query, limit)
        return {"results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@router.get("/fundamentals/{symbol}")
async def get_fundamentals(symbol: str):
    """
    Get fundamental data for a stock

    Includes P/E ratio, market cap, dividend yield, ROE, etc.
    """
    try:
        fundamentals = market_data_service.get_fundamentals(symbol)
        return fundamentals
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Fundamentals not found: {str(e)}")


@router.get("/indices")
async def get_market_indices():
    """
    Get major market indices (S&P 500, Dow Jones, NASDAQ, etc.)
    """
    try:
        indices = market_data_service.get_market_indices()
        return indices
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data fetch failed: {str(e)}")
