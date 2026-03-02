"""Macroeconomic data fetcher using FRED API."""

from __future__ import annotations

import asyncio

from loguru import logger

from stocksage.config.models import MacroData
from stocksage.config.settings import get_settings
from stocksage.utils.cache import TTL_MACRO, cached


def _get_fred_client():
    """Get FRED API client, returns None if no API key."""
    settings = get_settings()
    if not settings.fred_api_key:
        return None
    from fredapi import Fred

    return Fred(api_key=settings.fred_api_key)


def _fetch_series(fred, series_id: str) -> float | None:
    """Fetch the latest value of a FRED series."""
    try:
        data = fred.get_series(series_id)
        if data is not None and not data.empty:
            return float(data.dropna().iloc[-1])
    except Exception as e:
        logger.warning(f"Failed to fetch FRED series {series_id}: {e}")
    return None


@cached(ttl=TTL_MACRO)
async def fetch_macro_data(market: str = "US") -> MacroData:
    """Fetch macroeconomic data from FRED."""

    def _fetch():
        fred = _get_fred_client()
        if fred is None:
            logger.warning("No FRED API key configured, returning empty macro data")
            return MacroData()

        data = MacroData()

        data.fed_funds_rate = _fetch_series(fred, "FEDFUNDS")
        data.risk_free_rate = _fetch_series(fred, "DGS10")

        cpi = _fetch_series(fred, "CPIAUCSL")
        if cpi is not None:
            cpi_prev = None
            try:
                series = fred.get_series("CPIAUCSL")
                if len(series.dropna()) >= 13:
                    cpi_prev = float(series.dropna().iloc[-13])
                    data.cpi_yoy = (cpi - cpi_prev) / cpi_prev * 100
            except Exception:
                pass

        data.gdp_growth = _fetch_series(fred, "A191RL1Q225SBEA")
        data.unemployment_rate = _fetch_series(fred, "UNRATE")

        if market == "BR":
            data.selic_rate = _fetch_series(fred, "INTDSRBRM193N")

        if data.risk_free_rate is not None:
            data.risk_free_rate = data.risk_free_rate / 100.0

        if data.fed_funds_rate is not None:
            data.fed_funds_rate = data.fed_funds_rate / 100.0

        if data.selic_rate is not None:
            data.selic_rate = data.selic_rate / 100.0

        return data

    return await asyncio.to_thread(_fetch)
