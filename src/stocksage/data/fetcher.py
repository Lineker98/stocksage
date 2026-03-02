"""Data fetcher orchestrator - runs all fetches concurrently."""

from __future__ import annotations

import asyncio
from datetime import date

from loguru import logger

from stocksage.config.models import (
    FinancialData,
    MacroData,
    Market,
    StockInput,
)
from stocksage.data.cvm_api import fetch_cvm_statements
from stocksage.data.macro import fetch_macro_data
from stocksage.data.market_data import (
    fetch_company_info,
    fetch_dividend_history,
    fetch_price_history,
)
from stocksage.data.sec_edgar import fetch_sec_company_info, fetch_sec_statements


async def fetch_all(stock: StockInput, years_back: int = 5) -> FinancialData:
    """Fetch all available data for a stock concurrently."""
    logger.info(f"Fetching data for {stock.ticker} ({stock.market.value})")

    tasks = {}

    # Always fetch market data
    tasks["info"] = fetch_company_info(stock.ticker, stock.market)
    tasks["prices"] = fetch_price_history(stock.ticker, stock.market)
    tasks["dividends"] = fetch_dividend_history(stock.ticker, stock.market)

    # Fetch filings based on market
    if stock.market == Market.BR and stock.cvm_code:
        current_year = date.today().year
        years = list(range(current_year - years_back, current_year + 1))
        tasks["statements"] = fetch_cvm_statements(stock.cvm_code, years=years)
    elif stock.market == Market.US and stock.sec_cik:
        tasks["statements"] = fetch_sec_statements(stock.sec_cik, years_back=years_back)
        tasks["sec_info"] = fetch_sec_company_info(stock.sec_cik)

    results = {}
    gathered = await asyncio.gather(
        *[tasks[k] for k in tasks],
        return_exceptions=True,
    )
    for key, result in zip(tasks.keys(), gathered):
        if isinstance(result, Exception):
            logger.warning(f"Failed to fetch {key} for {stock.ticker}: {result}")
            results[key] = [] if key in ("statements", "prices", "dividends") else {}
        else:
            results[key] = result

    info = results.get("info", {}) or {}
    sec_info = results.get("sec_info", {}) or {}

    company_name = stock.name or info.get("name", "") or sec_info.get("name", "")
    currency = "BRL" if stock.market == Market.BR else "USD"

    return FinancialData(
        ticker=stock.ticker,
        market=stock.market,
        company_name=company_name,
        sector=stock.sector or info.get("sector", ""),
        industry=info.get("industry", ""),
        currency=info.get("currency", currency),
        statements=results.get("statements", []),
        price_history=results.get("prices", []),
        current_price=info.get("current_price"),
        shares_outstanding=info.get("shares_outstanding"),
        market_cap=info.get("market_cap"),
        dividend_history=results.get("dividends", []),
        extra_info=info,
    )


async def fetch_macro(market: str = "US") -> MacroData:
    """Fetch macroeconomic data."""
    return await fetch_macro_data(market)
