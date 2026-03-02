"""Macroeconomic data fetcher using FRED API and BCB (Brazil)."""

from __future__ import annotations

import asyncio

import httpx
from loguru import logger

from stocksage.config.models import MacroData
from stocksage.config.settings import get_settings
from stocksage.utils.cache import TTL_MACRO, cached

# BCB SGS series 432 = Selic Meta (target rate set by COPOM), no API key required
_BCB_SELIC_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"


def _fetch_selic_bcb() -> float | None:
    """Fetch the current Selic target rate from BCB (Banco Central do Brasil).

    Returns the rate as a decimal (e.g. 0.1375 for 13.75%).
    Series 432 is updated after each COPOM meeting — always current.
    """
    try:
        response = httpx.get(_BCB_SELIC_URL, timeout=10)
        response.raise_for_status()
        records = response.json()
        if records:
            raw = float(records[-1]["valor"])
            date = records[-1]["data"]
            logger.debug(f"BCB Selic Meta: {raw}% (date={date})")
            return raw / 100.0
    except Exception as e:
        logger.warning(f"Failed to fetch Selic from BCB API: {e}")
    return None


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
            # BCB API gives the real Selic Meta (COPOM target) — always up to date.
            # INTDSRBRM193N on FRED is the rediscount (penalty) rate, NOT the Selic.
            selic = _fetch_selic_bcb()
            if selic is not None:
                data.selic_rate = selic  # already a decimal from _fetch_selic_bcb
            else:
                logger.warning("BCB Selic unavailable; Selic rate will be N/A in report")

        if data.risk_free_rate is not None:
            data.risk_free_rate = data.risk_free_rate / 100.0

        if data.fed_funds_rate is not None:
            data.fed_funds_rate = data.fed_funds_rate / 100.0

        return data

    return await asyncio.to_thread(_fetch)
