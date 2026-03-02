"""Market data fetcher using yfinance."""

from __future__ import annotations

import asyncio
from typing import Any

import yfinance as yf
from loguru import logger

from stocksage.config.models import Market
from stocksage.utils.cache import TTL_MARKET, cached


def _get_yf_ticker(ticker: str, market: Market) -> str:
    """Convert ticker to yfinance format."""
    if market == Market.BR and not ticker.endswith(".SA"):
        return f"{ticker}.SA"
    return ticker


@cached(ttl=TTL_MARKET)
async def fetch_price_history(
    ticker: str, market: Market, period: str = "5y"
) -> list[dict[str, Any]]:
    """Fetch historical price data."""
    yf_ticker = _get_yf_ticker(ticker, market)

    def _fetch():
        try:
            t = yf.Ticker(yf_ticker)
            hist = t.history(period=period)
            if hist.empty:
                return []
            hist = hist.reset_index()
            records = []
            for _, row in hist.iterrows():
                records.append({
                    "date": row["Date"].strftime("%Y-%m-%d") if hasattr(row["Date"], "strftime") else str(row["Date"]),
                    "open": float(row.get("Open", 0)),
                    "high": float(row.get("High", 0)),
                    "low": float(row.get("Low", 0)),
                    "close": float(row.get("Close", 0)),
                    "volume": int(row.get("Volume", 0)),
                })
            return records
        except Exception as e:
            logger.warning(f"Failed to fetch price history for {yf_ticker}: {e}")
            return []

    return await asyncio.to_thread(_fetch)


@cached(ttl=TTL_MARKET)
async def fetch_company_info(ticker: str, market: Market) -> dict[str, Any]:
    """Fetch company info from yfinance."""
    yf_ticker = _get_yf_ticker(ticker, market)

    def _fetch():
        try:
            t = yf.Ticker(yf_ticker)
            info = t.info or {}
            return {
                "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
                "market_cap": info.get("marketCap"),
                "shares_outstanding": info.get("sharesOutstanding"),
                "sector": info.get("sector", ""),
                "industry": info.get("industry", ""),
                "beta": info.get("beta"),
                "pe_ratio": info.get("trailingPE"),
                "forward_pe": info.get("forwardPE"),
                "ev_ebitda": info.get("enterpriseToEbitda"),
                "dividend_yield": info.get("dividendYield"),
                "payout_ratio": info.get("payoutRatio"),
                "profit_margin": info.get("profitMargins"),
                "revenue_growth": info.get("revenueGrowth"),
                "earnings_growth": info.get("earningsGrowth"),
                "book_value": info.get("bookValue"),
                "price_to_book": info.get("priceToBook"),
                "currency": info.get("currency", "USD" if market == Market.US else "BRL"),
                "name": info.get("longName") or info.get("shortName", ""),
                "exchange": info.get("exchange", ""),
            }
        except Exception as e:
            logger.warning(f"Failed to fetch company info for {yf_ticker}: {e}")
            return {}

    return await asyncio.to_thread(_fetch)


@cached(ttl=TTL_MARKET)
async def fetch_dividend_history(ticker: str, market: Market) -> list[dict[str, Any]]:
    """Fetch dividend history."""
    yf_ticker = _get_yf_ticker(ticker, market)

    def _fetch():
        try:
            t = yf.Ticker(yf_ticker)
            divs = t.dividends
            if divs is None or divs.empty:
                return []
            records = []
            for dt, val in divs.items():
                records.append({
                    "date": dt.strftime("%Y-%m-%d") if hasattr(dt, "strftime") else str(dt),
                    "dividend": float(val),
                })
            return records
        except Exception as e:
            logger.warning(f"Failed to fetch dividends for {yf_ticker}: {e}")
            return []

    return await asyncio.to_thread(_fetch)


@cached(ttl=TTL_MARKET)
async def fetch_forex_rate(base: str = "USD", quote: str = "BRL") -> float | None:
    """Fetch forex rate."""

    def _fetch():
        try:
            pair = f"{base}{quote}=X"
            t = yf.Ticker(pair)
            info = t.info or {}
            return info.get("regularMarketPrice") or info.get("previousClose")
        except Exception as e:
            logger.warning(f"Failed to fetch forex {base}/{quote}: {e}")
            return None

    return await asyncio.to_thread(_fetch)
