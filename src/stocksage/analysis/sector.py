"""Sector comparison analysis."""

from __future__ import annotations

import asyncio
from typing import Any

import yfinance as yf
from loguru import logger

from stocksage.config.models import FinancialData


def _fetch_peer_data(ticker: str) -> dict[str, Any] | None:
    """Fetch peer company metrics from yfinance."""
    try:
        t = yf.Ticker(ticker)
        info = t.info or {}
        return {
            "ticker": ticker,
            "name": info.get("shortName", ticker),
            "pe_ratio": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "ev_ebitda": info.get("enterpriseToEbitda"),
            "profit_margin": info.get("profitMargins"),
            "roe": info.get("returnOnEquity"),
            "revenue_growth": info.get("revenueGrowth"),
            "market_cap": info.get("marketCap"),
            "dividend_yield": info.get("dividendYield"),
            "price_to_book": info.get("priceToBook"),
        }
    except Exception as e:
        logger.warning(f"Failed to fetch peer data for {ticker}: {e}")
        return None


async def analyze_sector(data: FinancialData) -> dict[str, Any]:
    """Compare stock against sector peers."""
    results: dict[str, Any] = {
        "sector": data.sector,
        "industry": data.industry,
        "peers": [],
        "rankings": {},
    }

    # Company's own metrics from extra_info
    company_metrics = {
        "ticker": data.ticker,
        "name": data.company_name,
        "pe_ratio": data.extra_info.get("trailingPE"),
        "forward_pe": data.extra_info.get("forwardPE"),
        "ev_ebitda": data.extra_info.get("enterpriseToEbitda"),
        "profit_margin": data.extra_info.get("profitMargins"),
        "roe": data.extra_info.get("returnOnEquity"),
        "revenue_growth": data.extra_info.get("revenueGrowth"),
        "market_cap": data.market_cap,
        "dividend_yield": data.extra_info.get("dividendYield"),
        "price_to_book": data.extra_info.get("priceToBook"),
    }

    # Try to get peers from yfinance
    peers: list[dict] = [company_metrics]

    def _get_peers():
        try:
            yf_ticker = (
                f"{data.ticker}.SA"
                if data.market.value == "BR" and not data.ticker.endswith(".SA")
                else data.ticker
            )
            t = yf.Ticker(yf_ticker)
            # Use recommendations or similar tickers if available
            peer_tickers = []
            try:
                if hasattr(t, "recommendations") and t.recommendations is not None:
                    pass  # recommendations don't give peer tickers
            except Exception:
                pass

            # Fallback: use sector to find well-known peers
            sector_peers = _get_sector_peers(data.ticker, data.sector, data.market.value)
            for pt in sector_peers[:4]:
                peer_data = _fetch_peer_data(pt)
                if peer_data:
                    peer_tickers.append(peer_data)
            return peer_tickers
        except Exception as e:
            logger.warning(f"Failed to get peers: {e}")
            return []

    peer_results = await asyncio.to_thread(_get_peers)
    peers.extend(peer_results)
    results["peers"] = peers

    # Rank on key metrics (lower rank = better for most metrics)
    for metric in ["pe_ratio", "ev_ebitda", "profit_margin", "roe"]:
        values = [(p["ticker"], p.get(metric)) for p in peers if p.get(metric) is not None]
        if values:
            if metric in ("profit_margin", "roe"):
                values.sort(key=lambda x: x[1], reverse=True)
            else:
                values.sort(key=lambda x: x[1])

            rank = next(
                (i + 1 for i, (t, _) in enumerate(values) if t == data.ticker),
                None,
            )
            results["rankings"][metric] = {
                "rank": rank,
                "total": len(values),
                "values": values,
            }

    logger.info(f"Sector analysis complete for {data.ticker}: {len(peers)} peers")
    return results


def _get_sector_peers(ticker: str, sector: str, market: str) -> list[str]:
    """Get well-known sector peers."""
    BR_PEERS = {
        "Energy": ["PETR4.SA", "PRIO3.SA", "CSAN3.SA", "UGPA3.SA", "VBBR3.SA"],
        "Materials": ["VALE3.SA", "CSNA3.SA", "GGBR4.SA", "SUZB3.SA", "KLBN11.SA"],
        "Financials": ["ITUB4.SA", "BBDC4.SA", "BBAS3.SA", "SANB11.SA", "BPAC11.SA"],
        "Utilities": ["ELET3.SA", "SBSP3.SA", "CMIG4.SA", "CPFE3.SA", "ENGI11.SA"],
        "Consumer Staples": ["ABEV3.SA", "JBSS3.SA", "BRFS3.SA", "MRFG3.SA", "NTCO3.SA"],
    }
    US_PEERS = {
        "Technology": ["AAPL", "MSFT", "GOOGL", "META", "NVDA"],
        "Communication Services": ["GOOGL", "META", "DIS", "NFLX", "CMCSA"],
        "Consumer Discretionary": ["AMZN", "TSLA", "HD", "NKE", "MCD"],
        "Financials": ["JPM", "BAC", "GS", "MS", "WFC"],
        "Healthcare": ["JNJ", "UNH", "PFE", "ABBV", "MRK"],
        "Energy": ["XOM", "CVX", "COP", "SLB", "EOG"],
    }

    peers_map = BR_PEERS if market == "BR" else US_PEERS
    candidates = peers_map.get(sector, [])

    # Remove the target ticker itself
    yf_ticker = f"{ticker}.SA" if market == "BR" else ticker
    return [p for p in candidates if p != yf_ticker][:4]
